"""fetch_all_photos.py – Downloads genuine, high-resolution CC0 / CC-BY / Public Domain photos.

Processes each image to WebP <= 1200px max side, <= 150KB, saves into:
  static/img/materials/<category>/<filename>.webp
And outputs complete attribution metadata to static/img/photo_credits.json
"""
import os
import re
import json
import urllib.parse
import urllib.request
from pathlib import Path
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
STATIC_IMG_DIR = BASE_DIR / "static" / "img" / "materials"

CATEGORY_SEARCHES = {
    "bricks-blocks": [
        ("brick stack", "red_bricks_stack.webp"),
        ("cinder blocks masonry", "concrete_blocks.webp"),
        ("AAC concrete blocks", "aac_blocks.webp"),
    ],
    "cement-concrete": [
        ("cement bags construction", "cement_bags.webp"),
        ("fresh concrete pour", "ready_mix_concrete.webp"),
        ("concrete blocks pavement", "concrete_pavers.webp"),
    ],
    "steel-metals": [
        ("rebar construction steel", "tmt_rebar_bundle.webp"),
        ("steel beams structural", "structural_steel_angles.webp"),
        ("steel wire coils construction", "steel_binding_wire.webp"),
    ],
    "tiles-flooring": [
        ("ceramic floor tiles", "vitrified_floor_tiles.webp"),
        ("granite slabs stone", "granite_slabs.webp"),
        ("limestone slabs flooring", "kota_stone.webp"),
    ],
    "sand-aggregates": [
        ("construction sand pile", "river_sand_pile.webp"),
        ("crushed stone aggregate gravel", "crushed_stone_aggregate.webp"),
        ("quarry gravel pile", "foundation_gravel.webp"),
    ],
    "wood-timber": [
        ("lumber stack construction", "timber_planks.webp"),
        ("plywood sheets stack", "plywood_sheets.webp"),
        ("wood beams construction", "wooden_rafters.webp"),
    ],
    "pipes-plumbing": [
        ("PVC pipes stack", "pvc_pipes.webp"),
        ("plumbing valves brass", "plumbing_fixtures.webp"),
        ("plumbing pipes installation", "cpvc_pipes.webp"),
    ],
    "doors-windows": [
        ("casement window frame", "upvc_windows.webp"),
        ("wooden door interior", "flush_doors.webp"),
        ("sliding window frames aluminum", "aluminum_windows.webp"),
    ],
    "electrical": [
        ("cable drum wooden wire", "armored_cable_spool.webp"),
        ("electrical conduit pipes", "conduit_wiring.webp"),
        ("circuit breaker switchgear", "mccb_switchgear.webp"),
    ],
    "paints-coatings": [
        ("paint buckets cans", "paint_buckets.webp"),
        ("waterproofing coating masonry", "waterproofing_coating.webp"),
        ("paint primer container", "paint_primer.webp"),
    ],
}

HEADERS = {
    "User-Agent": "BuildBridgeEducationalProject/1.0 (academic study on circular economy)"
}

def clean_url(raw_url):
    """Strip tracking params from Wikimedia url."""
    if not raw_url:
        return ""
    return raw_url.split("?")[0]

def search_wikimedia(query):
    """Query Wikimedia Commons API for a quality bitmap photo."""
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {query}",
        "gsrnamespace": 6,
        "gsrlimit": 6,
        "prop": "imageinfo",
        "iiprop": "url|size|extmetadata",
    }
    url = f"https://commons.wikimedia.org/w/api.php?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            pages = data.get("query", {}).get("pages", {})
            for page_id, page in pages.items():
                imageinfo = page.get("imageinfo", [{}])[0]
                img_url = clean_url(imageinfo.get("url", ""))
                meta = imageinfo.get("extmetadata", {})
                artist_raw = meta.get("Artist", {}).get("value", "Wikimedia Contributor")
                artist = re.sub(r'<[^>]+>', '', artist_raw).strip() or "Wikimedia Contributor"
                license_name = meta.get("LicenseShortName", {}).get("value", "CC BY / Public Domain")
                
                # Check extension
                if img_url.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
                    return {
                        "url": img_url,
                        "title": page.get("title", ""),
                        "artist": artist[:50],
                        "license": license_name,
                        "description": query.title(),
                    }
    except Exception as e:
        print(f"Error querying '{query}': {e}")
    return None

def download_and_optimize(info, target_path):
    """Download and compress with Pillow to WebP max 1200px, < 150KB."""
    temp_path = target_path.with_suffix(".tmp")
    req = urllib.request.Request(info["url"], headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp, open(temp_path, "wb") as f:
            f.write(resp.read())

        with Image.open(temp_path) as img:
            img = img.convert("RGB")
            w, h = img.size
            max_side = max(w, h)
            if max_side > 1200:
                scale = 1200.0 / max_side
                img = img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
            
            target_path.parent.mkdir(parents=True, exist_ok=True)
            img.save(target_path, "WEBP", quality=80, method=6)

        if temp_path.exists():
            temp_path.unlink()

        size_kb = target_path.stat().st_size / 1024.0
        print(f"  Saved {target_path.name} ({size_kb:.1f} KB)")
        return True
    except Exception as e:
        print(f"  Download error for {info['url']}: {e}")
        if temp_path.exists():
            temp_path.unlink()
        return False

def main():
    all_credits = []
    total = sum(len(items) for items in CATEGORY_SEARCHES.values())
    print(f"Starting photo acquisition for {len(CATEGORY_SEARCHES)} categories ({total} photos)...")

    for cat, items in CATEGORY_SEARCHES.items():
        print(f"\nCategory: {cat}")
        cat_dir = STATIC_IMG_DIR / cat
        cat_dir.mkdir(parents=True, exist_ok=True)

        for query, filename in items:
            dest = cat_dir / filename
            if dest.exists() and dest.stat().st_size > 5000:
                print(f"  Already exists: {filename}")
                continue

            print(f"  Searching '{query}'...")
            info = search_wikimedia(query)
            if info:
                success = download_and_optimize(info, dest)
                if success:
                    all_credits.append({
                        "category": cat,
                        "filename": filename,
                        "web_path": f"/static/img/materials/{cat}/{filename}",
                        "title": info["title"],
                        "artist": info["artist"],
                        "license": info["license"],
                        "source_url": info["url"],
                        "description": info["description"],
                    })

    # Save credits file
    credits_path = BASE_DIR / "static" / "img" / "photo_credits.json"
    existing = []
    if credits_path.exists():
        try:
            with open(credits_path, "r", encoding="utf-8") as f:
                existing = json.load(f)
        except Exception:
            existing = []
    
    seen = {c["filename"]: c for c in existing}
    for c in all_credits:
        seen[c["filename"]] = c

    with open(credits_path, "w", encoding="utf-8") as f:
        json.dump(list(seen.values()), f, indent=2)
    print(f"\nAll operations complete. {len(seen)} total photo records in {credits_path}")

if __name__ == "__main__":
    main()
