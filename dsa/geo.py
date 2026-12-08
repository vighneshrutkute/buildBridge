# geo.py – Haversine city-to-city distance calculation
"""Geodesic utilities for BuildBridge.

Calculates approximate distance between two cities from their latitude and
longitude using the Haversine formula (rounded to the nearest kilometre).
No external libraries are used – only ``math``.
Complexity: O(1).
"""
import math


def haversine(lat1, lon1, lat2, lon2):
    """Return distance in km between two (lat, lon) points.
    All arguments are decimal degrees.
    """
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    R = 6371.0
    return R * c


def city_distance_km(lat1, lon1, lat2, lon2):
    """Return city-to-city Haversine distance rounded to the nearest integer km."""
    return int(round(haversine(float(lat1), float(lon1), float(lat2), float(lon2))))


def format_city_distance(dist_km):
    """Return 'Same city' for 0 km, else '≈ N km (city to city)'."""
    if dist_km is None:
        return ""
    d = int(round(float(dist_km)))
    if d == 0:
        return "Same city"
    return f"≈ {d} km (city to city)"
