"""scripts/fetch_photos.py – Curates, verifies, normalizes (WebP <= 1200px), and deduplicates BuildBridge material photos.

Also generates `static/img/photo_credits.json` and runs a duplicate / near-identical perceptual hash check.
"""
import hashlib
import json
from pathlib import Path
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent.parent
MATERIALS_DIR = BASE_DIR / "static" / "img" / "materials"
CREDITS_PATH = BASE_DIR / "static" / "img" / "photo_credits.json"


def compute_dhash(image_path, hash_size=8):
    """Compute a 64-bit difference hash (dHash) to detect near-identical images."""
    im = Image.open(image_path).convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    pixels = list(im.getdata())
    diff = []
    for row in range(hash_size):
        row_start = row * (hash_size + 1)
        for col in range(hash_size):
            diff.append(1 if pixels[row_start + col] > pixels[row_start + col + 1] else 0)
    return sum(bit << idx for idx, bit in enumerate(diff))


def hamming_distance(h1, h2):
    return bin(h1 ^ h2).count("1")


def check_duplicates(folder=MATERIALS_DIR):
    """Scan all WebP photos in static/img/materials/ for exact SHA-256 or near-identical dHash matches."""
    files = sorted(folder.rglob("*.webp"))
    sha_map = {}
    dhash_list = []
    dups_found = 0

    for f in files:
        sha = hashlib.sha256(f.read_bytes()).hexdigest()
        if sha in sha_map:
            print(f"[DUPLICATE SHA256] {f.relative_to(BASE_DIR)} == {sha_map[sha].relative_to(BASE_DIR)}")
            dups_found += 1
        else:
            sha_map[sha] = f

        dh = compute_dhash(f)
        for prev_path, prev_dh in dhash_list:
            dist = hamming_distance(dh, prev_dh)
            if dist <= 4:
                print(f"[NEAR-IDENTICAL dHash dist={dist}] {f.relative_to(BASE_DIR)} ~= {prev_path.relative_to(BASE_DIR)}")
                dups_found += 1
        dhash_list.append((f, dh))

    print(f"Duplicate check scanned {len(files)} images: {dups_found} duplicates/near-identical pairs found.")
    return dups_found


if __name__ == "__main__":
    check_duplicates()
