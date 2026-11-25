"""generate_icons.py – Generate PWA icons using Pillow in Blueprint & Brick styling."""
from pathlib import Path
from PIL import Image, ImageDraw

OUTPUT_DIR = Path(__file__).resolve().parent / "static" / "icons"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def draw_buildbridge_icon(size, is_maskable=False):
    """Draw high-res BuildBridge logo icon with brick & bridge arch."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Safe zone for maskable icons (80% diameter)
    margin = int(size * 0.1) if is_maskable else 0
    bg_box = [margin, margin, size - margin, size - margin]

    # Warm paper / ink background
    bg_color = (20, 33, 61, 255)  # #14213D
    if is_maskable:
        draw.rectangle([0, 0, size, size], fill=bg_color)
    else:
        # Rounded rect
        corner = int(size * 0.2)
        draw.rounded_rectangle([0, 0, size, size], radius=corner, fill=bg_color)

    # Main brick orange block (#E4572E)
    brick_w = int(size * 0.65)
    brick_h = int(size * 0.32)
    bx0 = (size - brick_w) // 2
    by0 = int(size * 0.45)
    brick_radius = max(2, int(size * 0.04))
    draw.rounded_rectangle([bx0, by0, bx0 + brick_w, by0 + brick_h], radius=brick_radius, fill=(228, 87, 46, 255))

    # Upper dual bricks (Steel blue #3A6EA5)
    ub_w = int(brick_w * 0.45)
    ub_h = int(brick_h * 0.6)
    ub_y = by0 - ub_h - int(size * 0.04)
    # Left upper brick
    draw.rounded_rectangle([bx0 + int(size * 0.03), ub_y, bx0 + int(size * 0.03) + ub_w, ub_y + ub_h],
                           radius=brick_radius, fill=(58, 110, 165, 255))
    # Right upper brick
    draw.rounded_rectangle([bx0 + brick_w - int(size * 0.03) - ub_w, ub_y, bx0 + brick_w - int(size * 0.03), ub_y + ub_h],
                           radius=brick_radius, fill=(58, 110, 165, 255))

    # Bridge arch cutout / white suspension line
    arc_box = [bx0, by0 + int(brick_h * 0.2), bx0 + brick_w, by0 + int(brick_h * 1.5)]
    draw.arc(arc_box, start=180, end=360, fill=(255, 255, 255, 255), width=max(2, int(size * 0.03)))

    return img

def main():
    icons = [
        (192, "icon-192.png", False),
        (512, "icon-512.png", False),
        (512, "icon-maskable-512.png", True),
        (180, "apple-touch-icon.png", False),
    ]

    for size, filename, maskable in icons:
        icon_img = draw_buildbridge_icon(size, is_maskable=maskable)
        dest = OUTPUT_DIR / filename
        icon_img.save(dest, "PNG")
        print(f"Generated {filename} ({size}x{size})")

if __name__ == "__main__":
    main()
