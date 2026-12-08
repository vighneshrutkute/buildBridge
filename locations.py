"""locations.py – Offline Indian State & City registry loaded from data/india_cities.json.

Zero external geocoding calls at runtime. Used to validate registration,
profiles, site creation, and city-to-city Haversine distances.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent / "data" / "india_cities.json"


@lru_cache(maxsize=1)
def load_cities():
    """Load and cache all Indian cities from data/india_cities.json."""
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        cities = json.load(f)
    return tuple(cities)


@lru_cache(maxsize=1)
def get_states():
    """Return sorted list of unique Indian states & union territories."""
    return sorted({c["state"] for c in load_cities()})


def get_cities_for_state(state):
    """Return list of city dicts belonging to the given state (case-insensitive)."""
    st = (state or "").strip().lower()
    if not st:
        return []
    return [c for c in load_cities() if c["state"].lower() == st]


def find_city(state, city_name):
    """Validate and return canonical city dict matching (state, city_name), or None."""
    st = (state or "").strip().lower()
    ct = (city_name or "").strip().lower()
    if not (st and ct):
        return None
    for c in load_cities():
        if c["state"].lower() == st and c["name"].lower() == ct:
            return dict(c)
    return None


def find_city_by_name(city_name):
    """Return canonical city dict by city name (case-insensitive), or None."""
    ct = (city_name or "").strip().lower()
    if not ct:
        return None
    for c in load_cities():
        if c["name"].lower() == ct:
            return dict(c)
    return None


def is_valid_pincode(pincode):
    """Return True if pincode is empty/None or a valid 6-digit Indian pincode."""
    pin = (pincode or "").strip()
    if not pin:
        return True
    return bool(re.match(r"^[1-9][0-9]{5}$", pin))


def resolve_form_site(conn, user_id, form, fallback_phone=""):
    """Validate State/City/Address/Pincode on site-aware forms and return (site_id, error)."""
    raw_site_id = (form.get("site_id") or "").strip()
    has_loc_fields = any(k in form for k in ("state", "city", "address"))

    state = (form.get("state") or "").strip()
    city = (form.get("city") or "").strip()
    address = (form.get("address") or "").strip()
    pincode = (form.get("pincode") or "").strip()

    if not has_loc_fields:
        if raw_site_id.isdigit():
            row = conn.execute("SELECT id FROM Sites WHERE id = ? AND user_id = ?", (int(raw_site_id), user_id)).fetchone()
            if row:
                return row["id"], None
        return None, "Selected site does not exist."

    city_entry = find_city(state, city)
    if not (state and city and address):
        return None, "State, city, and full site address are required."
    if not city_entry:
        return None, "Please select a valid State and matching City from the built-in Indian city list."
    if not is_valid_pincode(pincode):
        return None, "Pincode must be a valid 6-digit Indian postal code (or leave blank)."

    if raw_site_id.isdigit():
        sid = int(raw_site_id)
        existing = conn.execute("SELECT id FROM Sites WHERE id = ? AND user_id = ?", (sid, user_id)).fetchone()
        if not existing:
            return None, "Selected site does not belong to your account."
        conn.execute("""
            UPDATE Sites
            SET state = ?, city = ?, address = ?, pincode = ?, latitude = ?, longitude = ?
            WHERE id = ? AND user_id = ?
        """, (city_entry["state"], city_entry["name"], address, pincode, city_entry["lat"], city_entry["lng"], sid, user_id))
        return sid, None

    site_name = (form.get("new_site_name") or "").strip() or f"{city_entry['name']} Yard"
    cur = conn.execute("""
        INSERT INTO Sites (user_id, name, address, pincode, city, state, latitude, longitude, contact)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (user_id, site_name, address, pincode, city_entry["name"], city_entry["state"], city_entry["lat"], city_entry["lng"], fallback_phone))
    return cur.lastrowid, None

