"""generate_round3_icons.py – Renders the high-craft 'buildBridge' architectural emblem & wordmark PNG icons."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ICONS_DIR = Path(__file__).resolve().parent / "static" / "icons"
STATIC_DIR = Path(__file__).resolve().parent / "static"

NAVY = (20, 33, 61, 255)        # #14213D
OFF_WHITE = (246, 241, 233, 255) # #F6F1E9
ORANGE = (228, 87, 46, 255)      # #E4572E
STEEL = (58, 110, 165, 255)      # #3A6EA5
LIGHT_BLUE = (91, 153, 219, 255) # #5B99DB

FONT_PATH = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

def draw_buildbridge_icon(img, size, padding_ratio=0.06, include_text=True, show_frame=True):
    draw = ImageDraw.Draw(img)
    s = size
    cx = s / 2.0
    cy = s / 2.0
    scale = (s * (1.0 - 2 * padding_ratio)) / 512.0

    def P(x, y):
        return (cx + (x - 256.0) * scale, cy + (y - 256.0) * scale)

    def R(x1, y1, x2, y2):
        p1 = P(x1, y1)
        p2 = P(x2, y2)
        return [p1[0], p1[1], p2[0], p2[1]]

    # Subtle framing border & orange corner ticks
    if show_frame and size >= 128:
        bw = max(2, int(3 * scale))
        draw.rounded_rectangle(R(28, 28, 484, 484), radius=max(4, int(28 * scale)), outline=(58, 110, 165, 130), width=bw)
        tw = max(2, int(5 * scale))
        # Corner orange L-ticks
        for (px, py, dx, dy) in [(44, 44, 20, 20), (468, 44, -20, 20), (44, 468, 20, -20), (468, 468, -20, -20)]:
            draw.line([P(px, py + dy), P(px, py), P(px + dx, py)], fill=ORANGE, width=tw)

    y_off = -14 if include_text else 42

    if size >= 96:
        # Twin structural piers
        draw.rectangle(R(92, 138 + y_off, 120, 316 + y_off), fill=STEEL)
        draw.rectangle(R(86, 130 + y_off, 126, 144 + y_off), fill=OFF_WHITE)
        draw.rectangle(R(392, 138 + y_off, 420, 316 + y_off), fill=STEEL)
        draw.rectangle(R(386, 130 + y_off, 426, 144 + y_off), fill=OFF_WHITE)

        # Truss tension lines
        lw = max(2, int(4 * scale))
        draw.line([P(120, 144 + y_off), P(232, 164 + y_off)], fill=LIGHT_BLUE, width=lw)
        draw.line([P(392, 144 + y_off), P(280, 164 + y_off)], fill=LIGHT_BLUE, width=lw)

        # 4 off-white voussoirs forming smooth arch
        draw.polygon([P(126, 306 + y_off), P(168, 306 + y_off), P(178, 240 + y_off), P(138, 236 + y_off)], fill=OFF_WHITE)
        draw.polygon([P(176, 230 + y_off), P(212, 246 + y_off), P(230, 198 + y_off), P(196, 180 + y_off)], fill=OFF_WHITE)
        draw.polygon([P(300, 246 + y_off), P(336, 230 + y_off), P(316, 180 + y_off), P(282, 198 + y_off)], fill=OFF_WHITE)
        draw.polygon([P(344, 306 + y_off), P(386, 306 + y_off), P(374, 236 + y_off), P(334, 240 + y_off)], fill=OFF_WHITE)

        # Central prominent terracotta Keystone
        draw.polygon([P(230, 198 + y_off), P(282, 198 + y_off), P(294, 126 + y_off), P(218, 126 + y_off)], fill=ORANGE)
        draw.rectangle(R(240, 138 + y_off, 272, 145 + y_off), fill=OFF_WHITE)

        # Bridge horizontal deck & orange accent tie
        draw.rectangle(R(74, 314 + y_off, 438, 330 + y_off), fill=OFF_WHITE)
        draw.rectangle(R(74, 330 + y_off, 438, 338 + y_off), fill=ORANGE)
    else:
        # Simplified high-contrast glyph for 32px favicon
        fy = 16
        draw.polygon([P(80, 340 + fy), P(140, 340 + fy), P(158, 248 + fy), P(98, 248 + fy)], fill=OFF_WHITE)
        draw.polygon([P(156, 234 + fy), P(210, 254 + fy), P(228, 178 + fy), P(174, 158 + fy)], fill=OFF_WHITE)
        draw.polygon([P(302, 254 + fy), P(356, 234 + fy), P(338, 158 + fy), P(284, 178 + fy)], fill=OFF_WHITE)
        draw.polygon([P(372, 340 + fy), P(432, 340 + fy), P(414, 248 + fy), P(354, 248 + fy)], fill=OFF_WHITE)
        draw.polygon([P(228, 178 + fy), P(284, 178 + fy), P(298, 92 + fy), P(214, 92 + fy)], fill=ORANGE)
        draw.rectangle(R(64, 348 + fy, 448, 374 + fy), fill=OFF_WHITE)

    # Bold "buildBridge" wordmark underneath
    if include_text:
        font_sz = max(14, int(62 * scale))
        try:
            font = ImageFont.truetype(FONT_PATH, font_sz)
        except Exception:
            font = ImageFont.load_default()
        t1 = "build"
        t2 = "Bridge"
        b1 = draw.textbbox((0, 0), t1, font=font)
        b2 = draw.textbbox((0, 0), t2, font=font)
        w1 = b1[2] - b1[0]
        w2 = b2[2] - b2[0]
        total_w = w1 + w2
        start_x = cx - total_w / 2.0
        text_y = P(0, 352)[1]
        draw.text((start_x, text_y), t1, font=font, fill=OFF_WHITE)
        draw.text((start_x + w1, text_y), t2, font=font, fill=ORANGE)
        draw.rectangle(R(148, 434, 364, 439), fill=(58, 110, 165, 210))

def make_icon(size, out_path, padding=0.05, include_text=True, show_frame=True):
    # Render 2x supersampled then downsample with LANCZOS for crisp anti-aliasing
    up = size * 2
    img = Image.new("RGBA", (up, up), NAVY)
    draw_buildbridge_icon(img, up, padding_ratio=padding, include_text=include_text, show_frame=show_frame)
    img = img.resize((size, size), Image.Resampling.LANCZOS)
    img.save(out_path, "PNG")
    print(f"Saved {out_path.name} ({size}x{size})")

def make_ios_startup(w, h, out_path):
    img = Image.new("RGBA", (w, h), NAVY)
    s = int(min(w, h) * 0.62)
    tile = Image.new("RGBA", (s * 2, s * 2), NAVY)
    draw_buildbridge_icon(tile, s * 2, padding_ratio=0.08, include_text=True, show_frame=True)
    tile = tile.resize((s, s), Image.Resampling.LANCZOS)
    img.paste(tile, ((w - s) // 2, (h - s) // 2))
    img.save(out_path, "PNG")
    print(f"Saved iOS startup {out_path.name} ({w}x{h})")

def main():
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    make_icon(192, ICONS_DIR / "icon-192.png", padding=0.04, include_text=True)
    make_icon(512, ICONS_DIR / "icon-512.png", padding=0.04, include_text=True)
    make_icon(512, ICONS_DIR / "icon-maskable-512.png", padding=0.14, include_text=True, show_frame=False)
    make_icon(180, ICONS_DIR / "apple-touch-icon.png", padding=0.05, include_text=True, show_frame=False)
    make_icon(32, ICONS_DIR / "favicon-32.png", padding=0.06, include_text=False, show_frame=False)

    # Proper multi-res favicon.ico
    ico32 = Image.open(ICONS_DIR / "favicon-32.png")
    ico32.save(STATIC_DIR / "favicon.ico", format="ICO", sizes=[(32, 32), (16, 16)])

    make_ios_startup(1170, 2532, ICONS_DIR / "apple-touch-startup-iphone12.png")
    make_ios_startup(1290, 2796, ICONS_DIR / "apple-touch-startup-iphone14pro.png")
    make_ios_startup(1668, 2388, ICONS_DIR / "apple-touch-startup-ipad11.png")

if __name__ == "__main__":
    main()
