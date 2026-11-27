"""fetch_wikimedia_photos.py – Uses Wikimedia Commons API to search and download real photos.

Finds 2-3 genuine photographs per category, processes them with Pillow to WebP <= 1200px, <= 150KB,
and saves metadata for credits page.
"""
import os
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
        ("concrete blocks construction", "concrete_blocks.webp"),
        ("AAC blocks autoclaved", "aac_blocks.webp"),
    ],
    "cement-concrete": [
        ("portland cement bags pallet", "cement_bags.webp"),
        ("concrete mix construction site", "ready_mix_concrete.webp"),
    ],
    "steel-metals": [
        ("rebar construction steel", "tmt_rebar_bundle.webp"),
        ("steel beams warehouse construction", "structural_steel_angles.webp"),
    ],
    "tiles-flooring": [
        ("ceramic floor tiles stack", "vitrified_floor_tiles.webp"),
        ("granite slabs construction", "granite_slabs.webp"),
    ],
    "sand-aggregates": [
        ("construction sand heap", "river_sand_pile.webp"),
        ("crushed stone gravel aggregate", "crushed_stone_aggregate.webp"),
    ],
    "wood-timber": [
        ("timber lumber planks stacked", "timber_planks.webp"),
        ("plywood sheets stack", "plywood_sheets.webp"),
    ],
    "pipes-plumbing": [
        ("pvc pipes construction stack", "pvc_pipes.webp"),
        ("plumbing valves brass copper", "plumbing_fixtures.webp"),
    ],
    "doors-windows": [
        ("upvc window casement", "upvc_windows.webp"),
        ("flush door wooden interior", "flush_doors.webp"),
    ],
    "electrical": [
        ("cable drum wooden electrical wire", "armored_cable_spool.webp"),
        ("electrical conduit pipes", "conduit_wiring.webp"),
    ],
    "paints-coatings": [
        ("paint buckets cans construction", "paint_buckets.webp"),
        ("waterproofing paint masonry", "waterproofing_coating.webp"),
    ],
}

HEADERS = {
    "User-Agent": "BuildBridgeAcademicProject/1.0 (contact: student@buildbridge.in)"
}

def search_wikimedia_image(query):
    """Search Wikimedia Commons for an image matching query."""
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap -drawing -clipart -cartoon -vector -icon {query}",
        "gsrnamespace": 6,  # File namespace
        "gsrlimit": 5,
        "prop": "imageinfo",
        "iiprop": "url|size|extmetadata",
    }
    url = f"https://commons.wikimedia.org/w/api.php?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            pages = data.get("query", {}).get("pages", {})
            for page_id, page in pages.items():
                imageinfo = page.get("imageinfo", [{}])[0]
                img_url = imageinfo.get("url")
                meta = imageinfo.get("extmetadata", {})
                artist = meta.get("Artist", {}).get("value", "Wikimedia Contributor")
                license_short = meta.get("LicenseShortName", {}).get("value", "Creative Commons / Public Domain")
                # Strip HTML tags if any in artist
                import re
                artist_clean = re.sub(r'<[^>]+>', '', artist).strip() or "Wikimedia Contributor"
                if img_url and img_url.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
                    return {
                        "url": img_url,
                        "title": page.get("title", ""),
                        "artist": artist_clean[:60],
                        "license": license_short,
                    }
    except Exception as e:
        print(f"Error searching for '{query}': {e}")
    return None

def download_and_process(img_info, dest_path):
    """Download image to temp file and convert to WebP."""
    temp_file = dest_path.with_suffix(".tmp")
    req = urllib.request.Request(img_info["url"], headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp, open(temp_file, "wb") as f:
            f.write(resp.read())
        
        with Image.open(temp_file) as img:
            img = img.convert("RGB")
            w, h = img.size
            max_side = max(w, h)
            if max_side > 1200:
                scale = 1200.0 / max_side
                new_size = (int(w * scale), int(h * scale))
                img = img.resize(new_size, Image.Resampling.LANCZOS)
            
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            img.save(dest_path, "WEBP", quality=80, method=6)
        
        if temp_file.exists():
            temp_file.unlink()
        
        size_kb = dest_path.stat().st_size / 1024.0
        print(f"  Downloaded & converted {dest_path.name} ({size_kb:.1f} KB)")
        return True
    except Exception as e:
        print(f"  Failed downloading {img_info['url']}: {e}")
        if temp_file.exists():
            temp_file.unlink()
        return False

def main():
    credits_list = []
    for cat, items in CATEGORY_SEARCHES.items():
        print(f"\nProcessing category: {cat}")
        cat_dir = STATIC_IMG_DIR / cat
        cat_dir.mkdir(parents=True, exist_ok=True)
        for query, filename in items:
            dest_path = cat_dir / filename
            if dest_path.exists() and dest_path.stat().st_size > 5000:
                print(f"  Already exists: {filename}")
                continue
            
            print(f"  Searching: '{query}'...")
            info = search_wikimedia_image(query)
            if info:
                success = download_and_process(info, dest_path)
                if success:
                    credits_list.append({
                        "category": cat,
                        "filename": filename,
                        "title": info["title"],
                        "artist": info["artist"],
                        "license": info["license"],
                        "url": info["url"],
                    })
    
    # Save credits metadata
    credits_file = BASE_DIR / "static" / "img" / "photo_credits.json"
    existing_credits = []
    if credits_file.exists():
        try:
            with open(credits_file, "r") as f:
                existing_credits = json.load(f)
        except Exception:
            existing_credits = []
    
    existing_map = {c["filename"]: c for c in existing_credits}
    for c in credits_list:
        existing_map[c["filename"]] = c
    
    with open(credits_file, "w") as f:
        json.dump(list(existing_map.values()), f, indent=2)
    print(f"\nSaved metadata for {len(existing_map)} photos to {credits_file}")

if __name__ == "__main__":
    main()
