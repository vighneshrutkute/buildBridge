"""fetch_thumbs.py – Downloads Wikimedia Commons thumbnails at 800px width.

Complies strictly with Wikimedia rate policies (uses thumburl at iiurlwidth=800, respectful delays,
and custom User-Agent).
"""
import os
import re
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
STATIC_IMG_DIR = BASE_DIR / "static" / "img" / "materials"

CATEGORY_SEARCHES = {
    "bricks-blocks": [
        ("red brick wall pallet", "red_bricks_stack.webp", "Red clay kiln masonry bricks"),
        ("concrete masonry blocks", "concrete_blocks.webp", "Concrete loadbearing blocks"),
        ("AAC lightweight block", "aac_blocks.webp", "Autoclaved aerated concrete blocks"),
    ],
    "cement-concrete": [
        ("cement bags", "cement_bags.webp", "Portland cement bags"),
        ("wet concrete mixture", "ready_mix_concrete.webp", "Fresh site-mixed concrete"),
        ("concrete paving stones", "concrete_pavers.webp", "Interlocking concrete pavers"),
    ],
    "steel-metals": [
        ("steel rebar bundle", "tmt_rebar_bundle.webp", "TMT steel reinforcement bars"),
        ("steel angle beam", "structural_steel_angles.webp", "Structural mild steel angles"),
        ("steel binding wire", "steel_binding_wire.webp", "Galvanized steel binding wire"),
    ],
    "tiles-flooring": [
        ("ceramic tile floor", "vitrified_floor_tiles.webp", "Glazed vitrified porcelain tiles"),
        ("granite slabs", "granite_slabs.webp", "Polished granite building slabs"),
        ("stone floor slabs", "kota_stone.webp", "Natural limestone floor slabs"),
    ],
    "sand-aggregates": [
        ("river sand pile", "river_sand_pile.webp", "Clean riverbed construction sand"),
        ("crushed stone gravel", "crushed_stone_aggregate.webp", "20mm blue metal aggregate"),
        ("gravel quarry pile", "foundation_gravel.webp", "40mm stone ballast aggregate"),
    ],
    "wood-timber": [
        ("lumber planks stack", "timber_planks.webp", "Structural timber lumber planks"),
        ("plywood stack", "plywood_sheets.webp", "Marine grade shuttering plywood"),
        ("wood beams rafters", "wooden_rafters.webp", "Seasoned timber battens and rafters"),
    ],
    "pipes-plumbing": [
        ("pvc pipe stack", "pvc_pipes.webp", "Rigid PVC drainage pipes"),
        ("brass ball valve", "plumbing_fixtures.webp", "Brass and bronze plumbing valves"),
        ("water pipes plumbing", "cpvc_pipes.webp", "Chlorinated polyvinyl water pipes"),
    ],
    "doors-windows": [
        ("upvc casement window", "upvc_windows.webp", "Double-glazed UPVC window frame"),
        ("wooden flush door", "flush_doors.webp", "Laminated wooden interior door"),
        ("aluminum window frame", "aluminum_windows.webp", "Sliding aluminum window sections"),
    ],
    "electrical": [
        ("cable drum wooden", "armored_cable_spool.webp", "Armored copper cable wooden drum"),
        ("electrical conduit pipe", "conduit_wiring.webp", "Heavy duty electrical conduit pipes"),
        ("circuit breaker switchgear", "mccb_switchgear.webp", "Molded case circuit breaker switchgear"),
    ],
    "paints-coatings": [
        ("paint cans bucket", "paint_buckets.webp", "Exterior weather emulsion paint drums"),
        ("waterproof coating slurry", "waterproofing_coating.webp", "Polymer waterproofing slurry coat"),
        ("paint primer bucket", "paint_primer.webp", "Alkali-resistant exterior paint primer"),
    ],
}

HEADERS = {
    "User-Agent": "BuildBridgeEducationalApp/1.0 (academic surplus exchange; contact: info@buildbridge.in)"
}

def search_wikimedia_thumb(query):
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {query}",
        "gsrnamespace": 6,
        "gsrlimit": 4,
        "prop": "imageinfo",
        "iiprop": "url|size|extmetadata",
        "iiurlwidth": 800,
    }
    url = f"https://commons.wikimedia.org/w/api.php?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            pages = data.get("query", {}).get("pages", {})
            for page_id, page in pages.items():
                imageinfo = page.get("imageinfo", [{}])[0]
                thumb_url = imageinfo.get("thumburl") or imageinfo.get("url")
                meta = imageinfo.get("extmetadata", {})
                artist_raw = meta.get("Artist", {}).get("value", "Wikimedia Commons")
                artist = re.sub(r'<[^>]+>', '', artist_raw).strip() or "Wikimedia Commons"
                license_name = meta.get("LicenseShortName", {}).get("value", "CC BY / Public Domain")
                if thumb_url:
                    return {
                        "thumb_url": thumb_url,
                        "source_url": imageinfo.get("descriptionurl", thumb_url),
                        "artist": artist[:50],
                        "license": license_name,
                    }
    except Exception as e:
        print(f"Error querying '{query}': {e}")
    return None

def download_and_save(thumb_url, dest_path):
    temp = dest_path.with_suffix(".tmp")
    req = urllib.request.Request(thumb_url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp, open(temp, "wb") as f:
            f.write(resp.read())
        
        with Image.open(temp) as img:
            img = img.convert("RGB")
            w, h = img.size
            if max(w, h) > 1200:
                scale = 1200.0 / max(w, h)
                img = img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
            
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            img.save(dest_path, "WEBP", quality=78, method=6)

        if temp.exists():
            temp.unlink()
        size_kb = dest_path.stat().st_size / 1024.0
        print(f"  Saved {dest_path.name} ({size_kb:.1f} KB)")
        return True
    except Exception as e:
        print(f"  Failed download: {e}")
        if temp.exists():
            temp.unlink()
        return False

def main():
    credits_list = []
    credits_file = BASE_DIR / "static" / "img" / "photo_credits.json"
    if credits_file.exists():
        try:
            with open(credits_file, "r") as f:
                credits_list = json.load(f)
        except Exception:
            credits_list = []
    
    seen = {c["filename"]: c for c in credits_list}

    for cat, items in CATEGORY_SEARCHES.items():
        cat_dir = STATIC_IMG_DIR / cat
        cat_dir.mkdir(parents=True, exist_ok=True)
        for query, filename, desc in items:
            dest = cat_dir / filename
            if dest.exists() and dest.stat().st_size > 5000:
                print(f"Already exists: {cat}/{filename}")
                continue
            
            print(f"Fetching {cat}/{filename} ('{query}')...")
            info = search_wikimedia_thumb(query)
            if info:
                success = download_and_save(info["thumb_url"], dest)
                if success:
                    seen[filename] = {
                        "category": cat,
                        "filename": filename,
                        "web_path": f"/static/img/materials/{cat}/{filename}",
                        "artist": info["artist"],
                        "license": info["license"],
                        "source_url": info["source_url"],
                        "description": desc,
                    }
            time.sleep(1.0)  # Respectful 1s delay to avoid 429

    with open(credits_file, "w") as f:
        json.dump(list(seen.values()), f, indent=2)
    print(f"\nDone. {len(seen)} photo records written to {credits_file}")

if __name__ == "__main__":
    main()
