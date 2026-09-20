"""
AI Risk Prediction Engine.

Combines PPE compliance, restricted-zone status, and environmental
sensor readings into a single 0-100 risk score per worker, and decides
whether an emergency alert should be triggered.

The scoring is a transparent weighted rule-based model (easy to explain
and justify in a safety-critical context). It could be swapped for a
trained ML classifier later without changing the rest of the pipeline -
compute_risk() is the single integration point.
"""

import zone_monitor

SEVERITY_THRESHOLDS = [
    (85, "critical"),
    (60, "high"),
    (30, "medium"),
    (0, "low"),
]


def _severity_for(score):
    for threshold, label in SEVERITY_THRESHOLDS:
        if score >= threshold:
            return label
    return "low"


def compute_risk(worker, zone, sensor_reading):
    """
    worker: dict from db.get_worker()
    zone: dict from db.get_zone()
    sensor_reading: dict from db.get_latest_sensor_reading() (or None)

    Returns: (score: float, severity: str, factors: list[str])
    """
    score = 0.0
    factors = []

    # --- PPE compliance ---
    if not worker["helmet_detected"]:
        score += 25
        factors.append("Helmet not detected (+25)")
    if not worker["vest_detected"]:
        score += 15
        factors.append("Safety vest not detected (+15)")

    # --- Restricted zone ---
    zone_status = zone_monitor.check_zone_violation(worker, zone)
    if zone_status["violation"]:
        score += 30
        factors.append(f"Unauthorized entry into restricted zone '{zone['name']}' (+30)")

    # --- Environmental sensors ---
    if sensor_reading:
        if sensor_reading["gas_level"] > zone["gas_threshold"]:
            excess = (sensor_reading["gas_level"] - zone["gas_threshold"]) / zone["gas_threshold"]
            contrib = min(30, 15 + excess * 30)
            score += contrib
            factors.append(f"Gas level {sensor_reading['gas_level']} ppm exceeds threshold "
                            f"{zone['gas_threshold']} ppm (+{contrib:.0f})")
        if sensor_reading["temperature"] > zone["temp_threshold"]:
            excess = (sensor_reading["temperature"] - zone["temp_threshold"]) / zone["temp_threshold"]
            contrib = min(20, 10 + excess * 20)
            score += contrib
            factors.append(f"Temperature {sensor_reading['temperature']}°C exceeds threshold "
                            f"{zone['temp_threshold']}°C (+{contrib:.0f})")
        if sensor_reading["vibration"] > zone["vib_threshold"]:
            excess = (sensor_reading["vibration"] - zone["vib_threshold"]) / zone["vib_threshold"]
            contrib = min(15, 8 + excess * 15)
            score += contrib
            factors.append(f"Vibration {sensor_reading['vibration']} exceeds threshold "
                            f"{zone['vib_threshold']} (+{contrib:.0f})")

    score = round(min(100, score), 1)
    severity = _severity_for(score)
    if not factors:
        factors.append("All PPE, zone, and sensor readings within safe limits")

    return score, severity, factors


def should_alert(severity):
    return severity in ("high", "critical")
