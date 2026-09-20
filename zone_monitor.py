"""
Restricted Zone Monitoring Module.
Checks whether a worker's current position falls inside a zone's
rectangular boundary, and whether that constitutes an unauthorized
entry into a restricted zone.
"""


def is_inside_zone(pos_x, pos_y, zone):
    return zone["x_min"] <= pos_x <= zone["x_max"] and zone["y_min"] <= pos_y <= zone["y_max"]


def check_zone_violation(worker, zone):
    """
    Returns a dict describing whether the worker is committing a
    restricted-zone violation.
    """
    inside = is_inside_zone(worker["pos_x"], worker["pos_y"], zone)
    violation = bool(inside and zone["is_restricted"] and not worker["authorized_restricted"])
    return {
        "inside_zone": inside,
        "is_restricted_zone": bool(zone["is_restricted"]),
        "violation": violation,
    }
