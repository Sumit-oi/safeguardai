"""
Environmental Sensor Simulator.

In production this module would be replaced by real IoT sensor
ingestion (MQTT/HTTP push from gas, temperature, and vibration
sensors). For this prototype it generates realistic readings per
zone, with an occasional random spike so the AI risk engine and
alerting pipeline have real anomalies to react to.
"""

import random


def simulate_reading(zone):
    """Generate one simulated sensor reading for a zone, biased around
    its configured thresholds with a small chance of a hazardous spike."""
    spike = random.random() < 0.18  # ~18% chance of an anomalous reading

    gas_base = zone["gas_threshold"] * (0.9 if not spike else random.uniform(1.1, 1.6))
    temp_base = zone["temp_threshold"] * (0.85 if not spike else random.uniform(1.05, 1.4))
    vib_base = zone["vib_threshold"] * (0.8 if not spike else random.uniform(1.1, 1.5))

    gas_level = round(max(0, gas_base + random.uniform(-3, 3)), 2)
    temperature = round(max(0, temp_base + random.uniform(-2, 2)), 2)
    vibration = round(max(0, vib_base + random.uniform(-0.5, 0.5)), 2)

    return {"gas_level": gas_level, "temperature": temperature, "vibration": vibration}
