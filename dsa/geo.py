# geo.py – Haversine distance calculation
"""Geodesic utilities for BuildBridge.
The ``haversine`` function returns the great‑circle distance between two
latitude/longitude points in kilometres.
No external libraries are used – only ``math``.
Complexity: O(1).
"""
import math

def haversine(lat1, lon1, lat2, lon2):
    """Return distance in km between two (lat, lon) points.
    All arguments are decimal degrees.
    """
    # Convert degrees to radians
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    # Earth radius in kilometres (average)
    R = 6371.0
    return R * c
