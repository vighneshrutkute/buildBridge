"""generate_icons.py – Generates clean minimalist geometric BuildBridge PWA icons and favicons."""
from pathlib import Path
from PIL import Image, ImageDraw

ICONS_DIR = Path(__file__).resolve().parent / "static" / "icons"
STATIC_DIR = Path(__file__).resolve().parent / "static"

NAVY = (20, 33, 61, 255)        # #14213D
IVORY = (246, 241, 233, 255)    # #F6F1E9
ORANGE = (228, 87, 46, 255)     # #E4572E


def _cubic_bezier(p0, p1, p2, p3, steps=96):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = (mt ** 3) * p0[0] + 3 * (mt ** 2) * t * p1[0] + 3 * mt * (t ** 2) * p2[0] + (t ** 3) * p3[0]
        y = (mt ** 3) * p0[1] + 3 * (mt ** 2) * t * p1[1] + 3 * mt * (t ** 2) * p2[1] + (t ** 3) * p3[1]
        pts.append((x, y))
    return pts


def _draw_thick_curve(draw, pts, width, color):
    r = width / 2.0
    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i + 1]], fill=color, width=int(round(width)))
    for px, py in (pts[0], pts[-1]):
        draw.ellipse([px - r, py - r, px + r, py + r], fill=color)
    for px, py in pts[1:-1:2]:
        draw.ellipse([px - r * 0.96, py - r * 0.96, px + r * 0.96, py + r * 0.96], fill=color)


def draw_minimal_mark(img, size, padding_ratio=0.0):
    draw = ImageDraw.Draw(img)
    cx = size / 2.0
    cy = size / 2.0
    scale = (size * (1.0 - 2.0 * padding_ratio)) / 512.0

    def P(x, y):
        return (cx + (x - 256.0) * scale, cy + (y - 256.0) * scale)

    # Terracotta parabolic bridge arch
    arch_pts = _cubic_bezier(
        P(122, 308),
        P(160, 162),
        P(352, 162),
        P(390, 308),
        steps=96,
    )
    _draw_thick_curve(draw, arch_pts, max(3.5, 28 * scale), ORANGE)

    # Twin clean vertical ivory piers
    pier_w = max(3.0, 26 * scale)
    _draw_thick_curve(draw, [P(158, 176), P(158, 352)], pier_w, IVORY)
    _draw_thick_curve(draw, [P(354, 176), P(354, 352)], pier_w, IVORY)

    # Crisp horizontal ivory road span deck
    _draw_thick_curve(draw, [P(92, 308), P(420, 308)], max(3.5, 28 * scale), IVORY)


def make_icon(size, out_path, padding=0.0, rounded_alpha=False):
    up = size * 4
    if rounded_alpha:
        img = Image.new("RGBA", (up, up), (0, 0, 0, 0))
        mask_draw = ImageDraw.Draw(img)
        radius = int(up * 0.22)
        mask_draw.rounded_rectangle([0, 0, up, up], radius=radius, fill=NAVY)
    else:
        img = Image.new("RGBA", (up, up), NAVY)

    draw_minimal_mark(img, up, padding_ratio=padding)
    img = img.resize((size, size), Image.Resampling.LANCZOS)
    img.save(out_path, "PNG")
    print(f"Saved {out_path.name} ({size}x{size})")


def make_ios_startup(w, h, out_path):
    img = Image.new("RGBA", (w, h), NAVY)
    s = int(min(w, h) * 0.40)
    tile = Image.new("RGBA", (s * 2, s * 2), NAVY)
    draw_minimal_mark(tile, s * 2, padding_ratio=0.06)
    tile = tile.resize((s, s), Image.Resampling.LANCZOS)
    img.paste(tile, ((w - s) // 2, (h - s) // 2))
    img.save(out_path, "PNG")
    print(f"Saved iOS startup {out_path.name} ({w}x{h})")


def main():
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    make_icon(192, ICONS_DIR / "icon-192.png", padding=0.02, rounded_alpha=True)
    make_icon(512, ICONS_DIR / "icon-512.png", padding=0.02, rounded_alpha=True)
    make_icon(512, ICONS_DIR / "icon-maskable-512.png", padding=0.14, rounded_alpha=False)
    make_icon(180, ICONS_DIR / "apple-touch-icon.png", padding=0.04, rounded_alpha=False)
    make_icon(32, ICONS_DIR / "favicon-32.png", padding=0.0, rounded_alpha=True)

    ico32 = Image.open(ICONS_DIR / "favicon-32.png")
    ico32.save(STATIC_DIR / "favicon.ico", format="ICO", sizes=[(32, 32), (16, 16)])

    make_ios_startup(1170, 2532, ICONS_DIR / "apple-touch-startup-iphone12.png")
    make_ios_startup(1290, 2796, ICONS_DIR / "apple-touch-startup-iphone14pro.png")
    make_ios_startup(1668, 2388, ICONS_DIR / "apple-touch-startup-ipad11.png")


if __name__ == "__main__":
    main()
