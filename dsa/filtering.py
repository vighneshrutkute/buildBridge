"""filtering.py – Linear scan filtering for BuildBridge listings.

Filters listings by material name, condition, active status, user exclusion,
and optional distance radius. Runs in O(n) time using plain loops.
Adheres strictly to DSA constraints: no built-in shortcuts.
"""
from .geo import haversine

def _get_val(d, *keys, default=None):
    """Retrieve the first matching key from dictionary d."""
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return default

def filter_listings(listings, material_name=None, condition=None,
                    requester_user_id=None, requester_site_id=None,
                    max_distance_km=None,
                    requester_lat=None, requester_lon=None,
                    status_active_only=True):
    """Filter listings by multiple criteria using a single linear scan O(n).

    Parameters:
        listings (list): List of listing dictionaries.
        material_name (str): Material to filter by (case-insensitive).
        condition (str): Preferred condition ('NEW', 'GOOD', 'FAIR', 'SALVAGED', or 'ANY').
        requester_user_id (int): Exclude the requester's own listings.
        max_distance_km (float): Maximum radius from requester coordinates.
        requester_lat (float): Requester latitude.
        requester_lon (float): Requester longitude.
        status_active_only (bool): If True, exclude paused or sold out items.

    Returns:
        list: Filtered candidate listings.
    """
    mat_filter = material_name.strip().lower() if material_name else None
    cond_filter = condition.strip().upper() if condition else None
    if cond_filter in ("", "ANY", "ALL"):
        cond_filter = None

    filtered = []
    for item in listings:
        # 1. Active status check
        status = _get_val(item, "status", "Status", default="Active")
        if status_active_only and str(status).strip().lower() != "active":
            continue

        # 2. Exclude own listings
        owner_id = _get_val(item, "user_id", "User_ID")
        if requester_user_id is not None and owner_id is not None and owner_id == requester_user_id:
            continue
        site_id = _get_val(item, "site_id", "Site_ID")
        if requester_site_id is not None and site_id is not None and site_id == requester_site_id:
            continue

        # 3. Material Name match (case-insensitive)
        mat = _get_val(item, "material_name", "Material_Name", "title", "Title", default="")
        if mat_filter is not None and mat_filter not in str(mat).strip().lower():
            continue

        # 4. Condition match
        cond = _get_val(item, "condition", "Condition", default="")
        if cond_filter is not None and str(cond).strip().upper() != cond_filter:
            continue

        # 5. Distance filter (if max distance and coordinates supplied)
        if max_distance_km is not None and requester_lat is not None and requester_lon is not None:
            lat = _get_val(item, "latitude", "Latitude", default=0.0)
            lon = _get_val(item, "longitude", "Longitude", default=0.0)
            dist = haversine(requester_lat, requester_lon, lat, lon)
            if dist > max_distance_km:
                continue

        filtered.append(item)

    return filtered
