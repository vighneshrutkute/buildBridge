"""generate_round2_icons.py – Generates crisp PWA icons and startup images from the arch bridge SVG glyph.

Generates:
  - icon-192.png
  - icon-512.png
  - icon-maskable-512.png (80% safe zone centered)
  - apple-touch-icon.png (180x180 square full-bleed)
  - favicon-32.png
  - favicon.ico
  - apple-touch-startup-image.png (1170x2532 for iOS)
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw

ICONS_DIR = Path(__file__).resolve().parent / "static" / "icons"
STATIC_DIR = Path(__file__).resolve().parent / "static"

NAVY = (20, 33, 61, 255)       # #14213D
OFF_WHITE = (246, 241, 233, 255) # #F6F1E9
ORANGE = (228, 87, 46, 255)    # #E4572E

def draw_arch_bridge(draw, size, margin=0.15):
    """Draw the 5-segment arch bridge glyph with geometry scaled to canvas."""
    s = size
    cx = s / 2.0
    cy = s / 2.0 + s * 0.05
    scale = (s * (1.0 - 2 * margin)) / 512.0

    # Transformation helper
    def T(x, y):
        # coordinate from SVG (512x512 space) mapped to canvas
        px = cx + (x - 256.0) * scale
        py = cy + (y - 256.0) * scale
        return (px, py)

    # 1. Left Abutment
    p1 = [T(86, 360), T(140, 360), T(152, 284), T(98, 284)]
    draw.polygon(p1, fill=OFF_WHITE)

    # 2. Left Haunch
    p2 = [T(160, 274), T(210, 292), T(230, 220), T(180, 202)]
    draw.polygon(p2, fill=OFF_WHITE)

    # 3. Orange Keystone
    p3 = [T(234, 190), T(278, 190), T(288, 120), T(224, 120)]
    draw.polygon(p3, fill=ORANGE)

    # 4. Right Haunch
    p4 = [T(302, 292), T(352, 274), T(332, 202), T(282, 220)]
    draw.polygon(p4, fill=OFF_WHITE)

    # 5. Right Abutment
    p5 = [T(372, 360), T(426, 360), T(414, 284), T(360, 284)]
    draw.polygon(p5, fill=OFF_WHITE)

    # Deck line
    x1, y1 = T(70, 364)
    x2, y2 = T(442, 376)
    draw.rectangle([x1, y1, x2, y2], fill=OFF_WHITE)

def generate_icon(size, output_path, maskable=False):
    img = Image.new("RGBA", (size, size), NAVY)
    draw = ImageDraw.Draw(img)
    # 20% margin for maskable (safe zone 80%), 12% for normal icon
    margin = 0.22 if maskable else 0.14
    draw_arch_bridge(draw, size, margin=margin)
    img.save(output_path, "PNG")
    print(f"Generated {output_path.name} ({size}x{size})")

def generate_ios_startup(width, height, output_path):
    img = Image.new("RGBA", (width, height), NAVY)
    draw = ImageDraw.Draw(img)
    # Centered glyph scaled to width
    s = min(width, height)
    draw_arch_bridge(draw, s, margin=0.25)
    img.save(output_path, "PNG")
    print(f"Generated iOS startup {output_path.name} ({width}x{height})")

def main():
    ICONS_DIR.mkdir(parents=True, exist_ok=True)

    generate_icon(192, ICONS_DIR / "icon-192.png")
    generate_icon(512, ICONS_DIR / "icon-512.png")
    generate_icon(512, ICONS_DIR / "icon-maskable-512.png", maskable=True)
    generate_icon(180, ICONS_DIR / "apple-touch-icon.png")
    generate_icon(32, ICONS_DIR / "favicon-32.png")
    generate_icon(32, STATIC_DIR / "favicon.ico")

    # Common iOS startup sizes
    generate_ios_startup(1170, 2532, ICONS_DIR / "apple-touch-startup-iphone12.png")
    generate_ios_startup(1290, 2796, ICONS_DIR / "apple-touch-startup-iphone14pro.png")

    # Clean up old unused icons if present
    for old in ["bridge_192.png"]:
        p = ICONS_DIR / old
        if p.exists():
            p.unlink()

if __name__ == "__main__":
    main()
