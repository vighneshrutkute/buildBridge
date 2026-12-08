"""scripts/build_city_list.py – Build compact data/india_cities.json from GeoNames (CC BY 4.0).

Includes:
  - All populated places in India (feature class 'P') with population >= 50,000
  - All Indian State and Union Territory capitals (even if < 50,000 or mapped from admin1)
Compact JSON format: [{"name": str, "state": str, "lat": float, "lng": float}, ...]
"""
import csv
import io
import json
import urllib.request
import zipfile
from pathlib import Path

GEONAMES_IN_ZIP = "https://download.geonames.org/export/dump/IN.zip"
GEONAMES_ADMIN1_URL = "https://download.geonames.org/export/dump/admin1CodesASCII.txt"

OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "india_cities.json"

# Clean canonical Indian State / Union Territory names keyed by GeoNames admin1 code
ADMIN1_STATE_NORMALIZE = {
    "01": "Andaman and Nicobar Islands",
    "02": "Andhra Pradesh",
    "03": "Assam",
    "05": "Chandigarh",
    "07": "Delhi",
    "09": "Gujarat",
    "10": "Haryana",
    "11": "Himachal Pradesh",
    "12": "Jammu and Kashmir",
    "13": "Kerala",
    "14": "Lakshadweep",
    "16": "Maharashtra",
    "17": "Manipur",
    "18": "Meghalaya",
    "19": "Karnataka",
    "20": "Nagaland",
    "21": "Odisha",
    "22": "Puducherry",
    "23": "Punjab",
    "24": "Rajasthan",
    "25": "Tamil Nadu",
    "26": "Tripura",
    "28": "West Bengal",
    "29": "Sikkim",
    "30": "Arunachal Pradesh",
    "31": "Mizoram",
    "32": "Daman and Diu",
    "33": "Goa",
    "34": "Bihar",
    "35": "Madhya Pradesh",
    "36": "Uttar Pradesh",
    "37": "Chhattisgarh",
    "38": "Jharkhand",
    "39": "Uttarakhand",
    "40": "Telangana",
    "41": "Ladakh",
    "52": "Dadra and Nagar Haveli and Daman and Diu",
}

STATE_RENAMES = {
    "Orissa": "Odisha",
    "Pondicherry": "Puducherry",
    "National Capital Territory of Delhi": "Delhi",
    "NCT of Delhi": "Delhi",
    "Andaman and Nicobar": "Andaman and Nicobar Islands",
    "Union Territory of Chandigarh": "Chandigarh",
    "Dadra and Nagar Haveli": "Dadra and Nagar Haveli and Daman and Diu",
    "Daman and Diu": "Dadra and Nagar Haveli and Daman and Diu",
    "The Government of NCT of Delhi": "Delhi",
}

# Guaranteed State & UT Capitals + key names in India
ENSURE_CAPITALS = [
    ("Amaravati", "Andhra Pradesh", 16.5062, 80.6480),
    ("Itanagar", "Arunachal Pradesh", 27.0844, 93.6053),
    ("Dispur", "Assam", 26.1433, 91.7898),
    ("Patna", "Bihar", 25.5941, 85.1376),
    ("Raipur", "Chhattisgarh", 21.2514, 81.6296),
    ("Panaji", "Goa", 15.4909, 73.8278),
    ("Gandhinagar", "Gujarat", 23.2156, 72.6369),
    ("Chandigarh", "Chandigarh", 30.7333, 76.7794),
    ("Shimla", "Himachal Pradesh", 31.1048, 77.1734),
    ("Ranchi", "Jharkhand", 23.3441, 85.3096),
    ("Bengaluru", "Karnataka", 12.9716, 77.5946),
    ("Thiruvananthapuram", "Kerala", 8.5241, 76.9366),
    ("Bhopal", "Madhya Pradesh", 23.2599, 77.4126),
    ("Mumbai", "Maharashtra", 19.0760, 72.8777),
    ("Imphal", "Manipur", 24.8170, 93.9368),
    ("Shillong", "Meghalaya", 25.5788, 91.8933),
    ("Aizawl", "Mizoram", 23.7271, 92.7176),
    ("Kohima", "Nagaland", 25.6751, 94.1086),
    ("Bhubaneswar", "Odisha", 20.2961, 85.8245),
    ("Jaipur", "Rajasthan", 26.9124, 75.7873),
    ("Gangtok", "Sikkim", 27.3389, 88.6065),
    ("Chennai", "Tamil Nadu", 13.0827, 80.2707),
    ("Hyderabad", "Telangana", 17.3850, 78.4867),
    ("Agartala", "Tripura", 23.8315, 91.2868),
    ("Lucknow", "Uttar Pradesh", 26.8467, 80.9462),
    ("Dehradun", "Uttarakhand", 30.3165, 78.0322),
    ("Kolkata", "West Bengal", 22.5726, 88.3639),
    ("New Delhi", "Delhi", 28.6139, 77.2090),
    ("Srinagar", "Jammu and Kashmir", 34.0837, 74.7973),
    ("Jammu", "Jammu and Kashmir", 32.7266, 74.8570),
    ("Leh", "Ladakh", 34.1526, 77.5771),
    ("Port Blair", "Andaman and Nicobar Islands", 11.6234, 92.7265),
    ("Silvassa", "Dadra and Nagar Haveli and Daman and Diu", 20.2766, 73.0169),
    ("Daman", "Dadra and Nagar Haveli and Daman and Diu", 20.3974, 72.8328),
    ("Kavaratti", "Lakshadweep", 10.5669, 72.6420),
    ("Puducherry", "Puducherry", 11.9416, 79.8083),
]

# Normalize common English city spellings when GeoNames ASCII uses alternate spellings
CITY_DISPLAY_OVERRIDES = {
    "Bangalore": "Bengaluru",
    "Bombay": "Mumbai",
    "Calcutta": "Kolkata",
    "Madras": "Chennai",
    "Cochin": "Kochi",
    "Pondicherry": "Puducherry",
    "Trivandrum": "Thiruvananthapuram",
    "Baroda": "Vadodara",
    "Banaras": "Varanasi",
    "Allahabad": "Prayagraj",
    "Gurgaon": "Gurugram",
    "Belgaum": "Belagavi",
    "Mangalore": "Mangaluru",
    "Mysore": "Mysuru",
    "Hubli": "Hubballi",
    "Gauhati": "Guwahati",
    "Panjim": "Panaji",
    "Serilingampalli": "Serilingampally",
    "Kukatpalli": "Kukatpally",
    "Secunderabad": "Secunderabad",
}


def download_bytes(url):
    req = urllib.request.Request(url, headers={"User-Agent": "BuildBridgeCityBuilder/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def main():
    print("Downloading GeoNames admin1CodesASCII.txt ...")
    admin_raw = download_bytes(GEONAMES_ADMIN1_URL).decode("utf-8", errors="replace")
    admin1_map = {}
    for line in admin_raw.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].startswith("IN."):
            code = parts[0].split(".", 1)[1]
            raw_name = STATE_RENAMES.get(parts[1].strip(), parts[1].strip())
            admin1_map[code] = ADMIN1_STATE_NORMALIZE.get(code, raw_name)

    print("Downloading GeoNames IN.zip ...")
    zip_bytes = download_bytes(GEONAMES_IN_ZIP)

    cities_by_key = {}
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        with zf.open("IN.txt") as f:
            reader = csv.reader(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), delimiter="\t")
            for row in reader:
                if len(row) < 15:
                    continue
                fclass = row[6]
                fcode = row[7]
                if fclass != "P":
                    continue
                try:
                    pop = int(row[14] or 0)
                    lat = round(float(row[4]), 4)
                    lng = round(float(row[5]), 4)
                except ValueError:
                    continue

                is_capital = fcode in ("PPLC", "PPLA", "PPLA2")
                if pop < 50000 and fcode not in ("PPLC", "PPLA"):
                    continue

                raw_name = (row[2] or row[1] or "").strip()
                name = CITY_DISPLAY_OVERRIDES.get(raw_name, raw_name)
                if not name:
                    continue

                admin1 = row[10].strip()
                state = ADMIN1_STATE_NORMALIZE.get(admin1) or admin1_map.get(admin1)
                if not state:
                    continue
                state = STATE_RENAMES.get(state, state)

                key = (name.lower(), state.lower())
                existing = cities_by_key.get(key)
                if existing is None or pop > existing["_pop"] or is_capital:
                    cities_by_key[key] = {
                        "name": name,
                        "state": state,
                        "lat": lat,
                        "lng": lng,
                        "_pop": pop,
                    }

    # Ensure every Indian State & UT Capital exists
    for name, state, lat, lng in ENSURE_CAPITALS:
        key = (name.lower(), state.lower())
        if key not in cities_by_key:
            cities_by_key[key] = {
                "name": name,
                "state": state,
                "lat": round(lat, 4),
                "lng": round(lng, 4),
                "_pop": 9999999,
            }

    # Sort deterministically by state, then city name, stripping internal _pop
    result = [
        {"name": v["name"], "state": v["state"], "lat": v["lat"], "lng": v["lng"]}
        for v in sorted(cities_by_key.values(), key=lambda x: (x["state"].lower(), x["name"].lower()))
    ]

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, separators=(",", ":"))

    size_kb = OUT_PATH.stat().st_size / 1024.0
    states_count = len({c["state"] for c in result})
    print(f"Wrote {len(result)} cities across {states_count} states/UTs to {OUT_PATH} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
