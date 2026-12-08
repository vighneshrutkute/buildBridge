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
