"""
SafeGuard AI database helper.
Uses SQLite for local development so no PostgreSQL server is required.
"""

import os
import sqlite3
from config import Config

os.makedirs(os.path.dirname(Config.DATABASE_PATH), exist_ok=True)

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'worker',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS login_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    success INTEGER NOT NULL,
    ip_address TEXT,
    attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS zones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    is_restricted INTEGER NOT NULL DEFAULT 0,
    x_min REAL, y_min REAL, x_max REAL, y_max REAL,
    gas_threshold REAL NOT NULL DEFAULT 50,
    temp_threshold REAL NOT NULL DEFAULT 45,
    vib_threshold REAL NOT NULL DEFAULT 7.0
);

CREATE TABLE IF NOT EXISTS workers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'worker',
    zone_id INTEGER REFERENCES zones(id),
    pos_x REAL DEFAULT 0,
    pos_y REAL DEFAULT 0,
    helmet_detected INTEGER DEFAULT 1,
    vest_detected INTEGER DEFAULT 1,
    authorized_restricted INTEGER DEFAULT 0,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sensor_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    zone_id INTEGER NOT NULL REFERENCES zones(id),
    gas_level REAL,
    temperature REAL,
    vibration REAL,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS risk_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    worker_id INTEGER NOT NULL REFERENCES workers(id),
    zone_id INTEGER,
    score REAL NOT NULL,
    severity TEXT NOT NULL,
    factors TEXT,
    computed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    message TEXT NOT NULL,
    worker_id INTEGER,
    zone_id INTEGER,
    resolved INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

def get_connection():
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        # Seed only when tables are empty.
        if conn.execute("SELECT COUNT(*) FROM zones").fetchone()[0] == 0:
            conn.executemany(
                """INSERT INTO zones
                (name,is_restricted,x_min,y_min,x_max,y_max,gas_threshold,temp_threshold,vib_threshold)
                VALUES (?,?,?,?,?,?,?,?,?)""",
                [
                    ("Assembly Line A", 0, 0, 0, 50, 50, 50, 45, 7.0),
                    ("Chemical Storage", 1, 60, 0, 100, 40, 30, 40, 6.0),
                    ("Furnace Bay", 1, 0, 60, 40, 100, 40, 60, 8.0),
                ],
            )
        if conn.execute("SELECT COUNT(*) FROM workers").fetchone()[0] == 0:
            conn.executemany(
                """INSERT INTO workers
                (name,role,zone_id,pos_x,pos_y,helmet_detected,vest_detected,authorized_restricted)
                VALUES (?,?,?,?,?,?,?,?)""",
                [
                    ("Ramesh Kumar", "worker", 1, 20, 20, 1, 1, 0),
                    ("Aisha Khan", "worker", 2, 70, 15, 1, 0, 0),
                    ("John Mathew", "safety_officer", 3, 10, 70, 1, 1, 1),
                ],
            )
        # Demo login: admin / admin123.
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            from werkzeug.security import generate_password_hash
            conn.execute(
                "INSERT INTO users (username,email,password_hash,role) VALUES (?,?,?,?)",
                ("admin", "admin@safeguard.local",
                 generate_password_hash(Config.ADMIN_PASSWORD), "admin"),
            )
        conn.commit()
    finally:
        conn.close()

def _fetchone(sql, params=()):
    conn = get_connection()
    try:
        row = conn.execute(sql, params).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def _fetchall(sql, params=()):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()

def _execute(sql, params=()):
    conn = get_connection()
    try:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

def get_user_by_username(username):
    return _fetchone(
        "SELECT id,username,email,password_hash,role,created_at FROM users WHERE username=?",
        (username,),
    )

def get_user_by_email(email):
    return _fetchone(
        "SELECT id,username,email FROM users WHERE email=?",
        (email,),
    )

def create_user(username, email, password_hash, role="worker"):
    return _execute(
        "INSERT INTO users (username,email,password_hash,role) VALUES (?,?,?,?)",
        (username, email, password_hash, role),
    )

def log_login_attempt(username, success, ip_address):
    return _execute(
        "INSERT INTO login_logs (username,success,ip_address) VALUES (?,?,?)",
        (username, 1 if success else 0, ip_address),
    )

def get_all_zones():
    return _fetchall("SELECT * FROM zones ORDER BY id")

def get_zone(zone_id):
    return _fetchone("SELECT * FROM zones WHERE id=?", (zone_id,))

def create_zone(name, is_restricted, x_min, y_min, x_max, y_max,
                gas_threshold=50, temp_threshold=45, vib_threshold=7.0):
    return _execute(
        """INSERT INTO zones
        (name,is_restricted,x_min,y_min,x_max,y_max,gas_threshold,temp_threshold,vib_threshold)
        VALUES (?,?,?,?,?,?,?,?,?)""",
        (name, 1 if is_restricted else 0, x_min, y_min, x_max, y_max,
         gas_threshold, temp_threshold, vib_threshold),
    )

def get_all_workers():
    return _fetchall("SELECT * FROM workers ORDER BY id")

def get_worker(worker_id):
    return _fetchone("SELECT * FROM workers WHERE id=?", (worker_id,))

def create_worker(name, role, zone_id, pos_x=0, pos_y=0, authorized_restricted=False):
    return _execute(
        """INSERT INTO workers
        (name,role,zone_id,pos_x,pos_y,helmet_detected,vest_detected,authorized_restricted)
        VALUES (?,?,?,?,?,?,?,?)""",
        (name, role, zone_id, pos_x, pos_y, 1, 1, 1 if authorized_restricted else 0),
    )

def update_worker_ppe(worker_id, helmet_detected, vest_detected):
    return _execute(
        """UPDATE workers SET helmet_detected=?,vest_detected=?,
        last_updated=CURRENT_TIMESTAMP WHERE id=?""",
        (1 if helmet_detected else 0, 1 if vest_detected else 0, worker_id),
    )

def update_worker_position(worker_id, zone_id, pos_x, pos_y):
    return _execute(
        """UPDATE workers SET zone_id=?,pos_x=?,pos_y=?,
        last_updated=CURRENT_TIMESTAMP WHERE id=?""",
        (zone_id, pos_x, pos_y, worker_id),
    )

def insert_sensor_reading(zone_id, gas_level, temperature, vibration):
    return _execute(
        """INSERT INTO sensor_readings
        (zone_id,gas_level,temperature,vibration) VALUES (?,?,?,?)""",
        (zone_id, gas_level, temperature, vibration),
    )

def get_latest_sensor_reading(zone_id):
    return _fetchone(
        """SELECT * FROM sensor_readings WHERE zone_id=?
        ORDER BY recorded_at DESC,id DESC LIMIT 1""",
        (zone_id,),
    )

def get_recent_sensor_readings(zone_id, limit=10):
    return _fetchall(
        """SELECT * FROM sensor_readings WHERE zone_id=?
        ORDER BY recorded_at DESC,id DESC LIMIT ?""",
        (zone_id, limit),
    )

def insert_risk_score(worker_id, zone_id, score, severity, factors):
    return _execute(
        """INSERT INTO risk_scores
        (worker_id,zone_id,score,severity,factors) VALUES (?,?,?,?,?)""",
        (worker_id, zone_id, score, severity, factors),
    )

def get_latest_risk_score(worker_id):
    return _fetchone(
        """SELECT * FROM risk_scores WHERE worker_id=?
        ORDER BY computed_at DESC,id DESC LIMIT 1""",
        (worker_id,),
    )

def get_all_latest_risk_scores():
    return _fetchall(
        """SELECT r.* FROM risk_scores r
        INNER JOIN (
            SELECT worker_id, MAX(id) AS max_id
            FROM risk_scores GROUP BY worker_id
        ) t ON r.id=t.max_id"""
    )

def create_alert(alert_type, severity, message, worker_id=None, zone_id=None):
    return _execute(
        """INSERT INTO alerts
        (alert_type,severity,message,worker_id,zone_id) VALUES (?,?,?,?,?)""",
        (alert_type, severity, message, worker_id, zone_id),
    )

def get_alerts(limit=50, only_unresolved=False):
    if only_unresolved:
        return _fetchall(
            """SELECT * FROM alerts WHERE resolved=0
            ORDER BY created_at DESC,id DESC LIMIT ?""",
            (limit,),
        )
    return _fetchall(
        """SELECT * FROM alerts
        ORDER BY created_at DESC,id DESC LIMIT ?""",
        (limit,),
    )

def resolve_alert(alert_id):
    return _execute("UPDATE alerts SET resolved=1 WHERE id=?", (alert_id,))

# Initialize automatically when imported.
init_db()
