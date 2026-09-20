"""
SafeGuard AI - Local Flask prototype.
Uses SQLite for registration, authentication, and session-based access control.
"""

import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from config import Config
import db
import sensors
import risk_engine
import ppe_detection

app = Flask(__name__)
app.config.from_object(Config)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Create the local SQLite database and demo data if needed.\ndb.init_db()\n

def login_required(view_func):
    """Decorator that redirects to /login if no user is in session."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapped


@app.route("/")
def index():
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not username or not email or not password:
            flash("All fields are required.", "danger")
            return render_template("register.html")

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")

        if db.get_user_by_username(username):
            flash("Username already taken.", "danger")
            return render_template("register.html")

        password_hash = generate_password_hash(password)
        db.create_user(username, email, password_hash, role="worker")
        flash("Account created successfully. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        ip_address = request.remote_addr

        user = db.get_user_by_username(username)

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            db.log_login_attempt(username, True, ip_address)
            flash(f"Welcome back, {user['username']}!", "success")
            return redirect(url_for("dashboard"))
        else:
            db.log_login_attempt(username, False, ip_address)
            flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/dashboard")
@login_required
def dashboard():
    workers = db.get_all_workers()
    zones = {z["id"]: z for z in db.get_all_zones()}
    latest_scores = {r["worker_id"]: r for r in db.get_all_latest_risk_scores()}
    alerts = db.get_alerts(limit=8, only_unresolved=True)

    worker_rows = []
    compliant = 0
    for w in workers:
        rs = latest_scores.get(w["id"])
        if w["helmet_detected"] and w["vest_detected"]:
            compliant += 1
        worker_rows.append({
            "worker": w,
            "zone": zones.get(w["zone_id"]),
            "risk": rs,
        })

    ppe_compliance_pct = round(100 * compliant / len(workers), 1) if workers else 0
    active_alerts_count = len(db.get_alerts(limit=200, only_unresolved=True))
    critical_count = sum(1 for r in latest_scores.values() if r["severity"] in ("high", "critical"))

    return render_template(
        "dashboard.html",
        username=session.get("username"),
        role=session.get("role"),
        worker_rows=worker_rows,
        alerts=alerts,
        ppe_compliance_pct=ppe_compliance_pct,
        worker_count=len(workers),
        active_alerts_count=active_alerts_count,
        critical_count=critical_count,
    )


@app.route("/workers")
@login_required
def workers_list():
    workers = db.get_all_workers()
    zones = {z["id"]: z for z in db.get_all_zones()}
    for w in workers:
        w["zone_name"] = zones.get(w["zone_id"], {}).get("name", "-")
    return render_template("workers.html", workers=workers, zones=db.get_all_zones())


@app.route("/workers/add", methods=["POST"])
@login_required
def add_worker():
    name = request.form.get("name", "").strip()
    role = request.form.get("role", "worker")
    zone_id = request.form.get("zone_id") or None
    pos_x = float(request.form.get("pos_x", 0) or 0)
    pos_y = float(request.form.get("pos_y", 0) or 0)
    authorized = request.form.get("authorized_restricted") == "on"
    if name:
        db.create_worker(name, role, zone_id, pos_x, pos_y, authorized)
        flash(f"Worker '{name}' added.", "success")
    return redirect(url_for("workers_list"))


@app.route("/zones")
@login_required
def zones_list():
    zones = db.get_all_zones()
    for z in zones:
        z["latest"] = db.get_latest_sensor_reading(z["id"])
    return render_template("zones.html", zones=zones)


@app.route("/zones/add", methods=["POST"])
@login_required
def add_zone():
    name = request.form.get("name", "").strip()
    is_restricted = request.form.get("is_restricted") == "on"
    x_min = float(request.form.get("x_min", 0))
    y_min = float(request.form.get("y_min", 0))
    x_max = float(request.form.get("x_max", 0))
    y_max = float(request.form.get("y_max", 0))
    gas_t = float(request.form.get("gas_threshold", 50))
    temp_t = float(request.form.get("temp_threshold", 45))
    vib_t = float(request.form.get("vib_threshold", 7.0))
    if name:
        db.create_zone(name, is_restricted, x_min, y_min, x_max, y_max, gas_t, temp_t, vib_t)
        flash(f"Zone '{name}' added.", "success")
    return redirect(url_for("zones_list"))


@app.route("/ppe-check/<int:worker_id>", methods=["GET", "POST"])
@login_required
def ppe_check(worker_id):
    worker = db.get_worker(worker_id)
    result = None
    if request.method == "POST":
        file = request.files.get("image")
        if file and file.filename:
            filename = secure_filename(f"worker{worker_id}_{file.filename}")
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            file.save(filepath)
            result = ppe_detection.detect_ppe(filepath)
            if result.get("person_detected"):
                db.update_worker_ppe(worker_id, result["helmet_detected"], result["vest_detected"])
                worker = db.get_worker(worker_id)
                flash("PPE detection complete - worker record updated.", "success")
            else:
                flash("No person detected in the uploaded image.", "warning")
        else:
            flash("Please choose an image to analyze.", "danger")
    return render_template("ppe_check.html", worker=worker, result=result)


@app.route("/simulate-cycle", methods=["POST"])
@login_required
def simulate_cycle():
    """Runs one full monitoring cycle: generate sensor data for every zone,
    recompute risk for every worker, and raise alerts where needed."""
    zones = {z["id"]: z for z in db.get_all_zones()}
    readings = {}
    for zone_id, zone in zones.items():
        reading = sensors.simulate_reading(zone)
        db.insert_sensor_reading(zone_id, reading["gas_level"], reading["temperature"], reading["vibration"])
        readings[zone_id] = reading

    alerts_created = 0
    for worker in db.get_all_workers():
        zone = zones.get(worker["zone_id"])
        if not zone:
            continue
        reading = readings.get(zone["id"])
        score, severity, factors = risk_engine.compute_risk(worker, zone, reading)
        db.insert_risk_score(worker["id"], zone["id"], score, severity, "; ".join(factors))
        if risk_engine.should_alert(severity):
            db.create_alert(
                "risk", severity,
                f"{worker['name']} in {zone['name']}: risk {score} ({severity}). " + "; ".join(factors),
                worker_id=worker["id"], zone_id=zone["id"],
            )
            alerts_created += 1

    flash(f"Monitoring cycle complete. {alerts_created} new alert(s) raised.", "info")
    return redirect(url_for("dashboard"))


@app.route("/alerts")
@login_required
def alerts_list():
    return render_template("alerts.html", alerts=db.get_alerts(limit=100))


@app.route("/alerts/<int:alert_id>/resolve", methods=["POST"])
@login_required
def resolve_alert_route(alert_id):
    db.resolve_alert(alert_id)
    flash("Alert marked as resolved.", "success")
    return redirect(url_for("alerts_list"))


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
