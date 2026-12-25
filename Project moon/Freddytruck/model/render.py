# -*- coding: utf-8 -*-
"""Quick painter's-algorithm preview of a .bbmodel so the geometry can be eyeballed."""
import json, math, sys
from PIL import Image, ImageDraw

SRC = sys.argv[1] if len(sys.argv) > 1 else r"D:\Project moon\Freddytruck\model\VAN.bbmodel"
OUT = sys.argv[2] if len(sys.argv) > 2 else r"D:\Project moon\Freddytruck\model\preview.png"

PAL = {0: (176, 172, 190), 1: (240, 190, 40), 2: (230, 130, 40), 3: (200, 45, 45),
       4: (48, 48, 54), 5: (150, 175, 195), 6: (120, 190, 120), 7: (238, 238, 240)}

model = json.load(open(SRC, encoding="utf-8"))
CORNERS = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
FACES = {"down": (0, 1, 5, 4), "up": (3, 7, 6, 2), "north": (0, 3, 2, 1),
         "south": (4, 5, 6, 7), "west": (0, 4, 7, 3), "east": (1, 2, 6, 5)}


def rot(p, o, r):
    x, y, z = p[0] - o[0], p[1] - o[1], p[2] - o[2]
    a, b, c = (math.radians(v) for v in r)
    y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
    x, z = x * math.cos(b) + z * math.sin(b), -x * math.sin(b) + z * math.cos(b)
    x, y = x * math.cos(c) - y * math.sin(c), x * math.sin(c) + y * math.cos(c)
    return (x + o[0], y + o[1], z + o[2])


polys = []
for e in model["elements"]:
    f, t, o = e["from"], e["to"], e["origin"]
    r = e.get("rotation")
    pts = []
    for cx, cy, cz in CORNERS:
        p = (f[0] + (t[0] - f[0]) * cx, f[1] + (t[1] - f[1]) * cy, f[2] + (t[2] - f[2]) * cz)
        pts.append(rot(p, o, r) if r else p)
    col = PAL.get(e.get("color", 0), PAL[0])
    for name, idx in FACES.items():
        polys.append(([pts[i] for i in idx], col))


def render(path, yaw, pitch, w=1100, h=680, zoom=None):
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    LIGHT = (-0.35, 0.82, -0.45)

    def view(p):
        x, y, z = p[0], p[1] - 15, p[2]
        x, z = x * cy + z * sy, -x * sy + z * cy
        y, z = y * cp - z * sp, y * sp + z * cp
        return x, y, z

    tris = []
    for pts, col in polys:
        v = [view(p) for p in pts]
        ax, ay, az = (v[1][i] - v[0][i] for i in range(3))
        bx, by, bz = (v[2][i] - v[0][i] for i in range(3))
        nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
        L = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
        if nz / L <= 0.001:                      # back-face cull (screen space)
            continue
        wn = [rot_n for rot_n in ()]
        # world-space normal for lighting
        wa = [pts[1][i] - pts[0][i] for i in range(3)]
        wb = [pts[2][i] - pts[0][i] for i in range(3)]
        n = (wa[1] * wb[2] - wa[2] * wb[1], wa[2] * wb[0] - wa[0] * wb[2], wa[0] * wb[1] - wa[1] * wb[0])
        ln = math.sqrt(sum(c * c for c in n)) or 1
        lam = max(0.0, sum(n[i] * LIGHT[i] for i in range(3)) / ln)
        sh = 0.58 + 0.52 * lam
        tris.append((sum(p[2] for p in v) / 4, v, tuple(min(255, int(c * sh)) for c in col)))

    tris.sort(key=lambda t: t[0])
    sx = [p[0] for _, v, _ in tris for p in v]
    sy_ = [p[1] for _, v, _ in tris for p in v]
    s = zoom or min(w * 0.86 / (max(sx) - min(sx)), h * 0.86 / (max(sy_) - min(sy_)))
    ox, oy = w / 2 - (max(sx) + min(sx)) / 2 * s, h / 2 + (max(sy_) + min(sy_)) / 2 * s

    img = Image.new("RGB", (w, h), (232, 232, 234))
    d = ImageDraw.Draw(img)
    for _, v, col in tris:
        d.polygon([(p[0] * s + ox, -p[1] * s + oy) for p in v], fill=col,
                  outline=tuple(int(c * 0.88) for c in col))
    img.save(path)
    print("wrote", path)


render(OUT, yaw=143, pitch=17)   # front three-quarter, matching the reference
render(OUT.replace(".png", "_side.png"), yaw=-90, pitch=0)
render(OUT.replace(".png", "_rear.png"), yaw=0, pitch=6)
render(OUT.replace(".png", "_front.png"), yaw=180, pitch=10)
