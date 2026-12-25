# -*- coding: utf-8 -*-
"""
R2_P_icons.py — (R2-P, 13 Nov 2026) draws the hotbar "button" icons of BP/scripts/upgrade/buttons.js
  python -X utf8 _notes/R2_P_icons.py            -> RP/textures/items/upgrade/mbu_btn_*.png (32x32 RGBA) + _notes/R2_P_icons_preview.png
Shapes are drawn 8x bigger and scaled down (smooth edges). The stack count (cooldown seconds) is drawn by the game
in the bottom-right corner of the slot, so every glyph sits a little up-left.
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

U = Path(__file__).resolve().parent.parent
OUT = U / "EpicFight - YKatana - Scythe" / "RP" / "textures" / "items" / "upgrade"
S, K = 32, 8                      # final size, supersample factor
N = S * K


def base(top, bottom, rim, glow=None):
    """rounded button: vertical gradient + dark rim + light top edge (+ optional outer glow)"""
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    grad = Image.new("RGBA", (N, N))
    gd = ImageDraw.Draw(grad)
    for y in range(N):
        t = y / (N - 1)
        gd.line([(0, y), (N, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,))
    mask = Image.new("L", (N, N), 0)
    m = 2 * K
    ImageDraw.Draw(mask).rounded_rectangle([m, m, N - m - 1, N - m - 1], radius=6 * K, fill=255)
    if glow:
        g = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        ImageDraw.Draw(g).rounded_rectangle([K // 2, K // 2, N - K // 2 - 1, N - K // 2 - 1], radius=7 * K, fill=glow)
        img = Image.alpha_composite(img, g.filter(ImageFilter.GaussianBlur(K * 0.9)))
    rimimg = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    ImageDraw.Draw(rimimg).rounded_rectangle([m - K, m - K, N - m + K - 1, N - m + K - 1], radius=7 * K, fill=rim)
    img = Image.alpha_composite(img, rimimg)
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([m + K, m + K, N - m - K - 1, m + 3 * K], radius=K, fill=(255, 255, 255, 70))   # top shine
    return img


def glyph(img, polys, fill=(255, 255, 255, 255), shadow=(0, 0, 0, 150), off=(1, 1)):
    """polys: list of point lists in 32-px units; drawn with a soft drop shadow"""
    sh = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    for p in polys:
        sd.polygon([((x + off[0]) * K, (y + off[1]) * K) for x, y in p], fill=shadow)
    img = Image.alpha_composite(img, sh)
    d = ImageDraw.Draw(img)
    for p in polys:
        d.polygon([(x * K, y * K) for x, y in p], fill=fill)
    return img


def star(cx, cy, r1, r2, n=5, rot=-90):
    import math
    pts = []
    for i in range(n * 2):
        r = r1 if i % 2 == 0 else r2
        a = math.radians(rot + i * 180 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


ONE = [[(11, 9.5), (15.5, 5.5), (18, 5.5), (18, 21), (21, 21), (21, 24), (11, 24), (11, 21), (14.5, 21), (14.5, 10.5), (12.6, 12.2)]]
TWO = [[(10, 10.2), (11.2, 7.4), (14, 5.6), (17.4, 5.6), (20.2, 7.2), (21.4, 10), (20.6, 13.2), (15.4, 20.8), (21.6, 20.8), (21.6, 24),
        (10, 24), (10, 21.2), (17.2, 12.6), (17.8, 10.4), (16.8, 9), (15, 8.8), (13.6, 9.6), (13, 11.4)]]
CHEV = [[(7, 7), (11.5, 7), (17, 15), (11.5, 23), (7, 23), (12.5, 15)], [(15, 7), (19.5, 7), (25, 15), (19.5, 23), (15, 23), (20.5, 15)]]

ICONS = {
    "mbu_btn_s1": lambda: glyph(base((86, 160, 255), (26, 84, 190), (8, 28, 70, 255)), ONE),
    "mbu_btn_s2": lambda: glyph(base((92, 214, 128), (22, 128, 66), (6, 48, 24, 255)), TWO),
    "mbu_btn_ult": lambda: glyph(base((150, 70, 66), (86, 30, 34), (40, 10, 12, 255)), [star(15, 14.5, 10, 4.2)], fill=(255, 196, 120, 255)),
    "mbu_btn_ult_ready": lambda: glyph(base((255, 232, 120), (255, 150, 30), (120, 50, 0, 255), glow=(255, 220, 90, 230)),
                                       [star(15, 14.5, 10.5, 4.4)], fill=(255, 255, 255, 255), shadow=(150, 60, 0, 200)),
    "mbu_btn_dodge": lambda: glyph(base((178, 138, 255), (96, 62, 190), (34, 16, 80, 255)), CHEV),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGBA", (len(ICONS) * 140 + 20, 260), (60, 60, 60, 255))
    for i, (name, make) in enumerate(ICONS.items()):
        img = make().resize((S, S), Image.LANCZOS)
        img.save(OUT / f"{name}.png")
        # preview: real size on a hotbar-grey tile, x2 and x4 (nearest, like the game)
        for j, z in enumerate((1, 2, 4)):
            tile = Image.new("RGBA", (S * z + 8, S * z + 8), (139, 139, 139, 255))
            tile.alpha_composite(img.resize((S * z, S * z), Image.NEAREST), (4, 4))
            sheet.alpha_composite(tile, (20 + i * 140, [10, 50, 120][j]))
    sheet.save(Path(__file__).resolve().parent / "R2_P_icons_preview.png")
    print("icons:", ", ".join(ICONS), "->", OUT)


if __name__ == "__main__":
    sys.exit(main())
