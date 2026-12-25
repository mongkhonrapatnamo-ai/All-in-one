# -*- coding: utf-8 -*-
# stick/box previews: original vs full vs smooth_only, side + front view, 8 evenly spaced frames per clip
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
U = HERE.parent.parent
sys.path.insert(0, str(U / "tools"))
import pose_preview as pp
NAME = "1-Nomal-Attack-EpicFight.animation.json"
VAR = {"original": HERE / "original" / NAME, "full": HERE / "full" / NAME, "smooth_only": HERE / "smooth_only" / NAME}
CLIPS = ["Normal-Attack-Sword-1", "Normal-Attack-Sword-End-1", "Normal-Attack-Sword-2", "Normal-Attack-Sword-End-2",
         "Normal-Attack-Sword-3", "Normal-Attack-Sword-End-3"]
data = {k: json.loads(v.read_text(encoding="utf-8"))["animations"] for k, v in VAR.items()}
FRONT, SIDE = pp.VIEWS["หน้า"], pp.VIEWS["ข้างขวา"]

def miny(clip, ts):
    m = 1e9
    for t in ts:
        W = pp.pose_vals(pp.clip_values(clip, t))
        for n, b in pp.RIG.items():
            if n in pp.COLORS:
                M, O = W[n]
                for lo, hi in b["cubes"]:
                    for x in (lo[0], hi[0]):
                        for y in (lo[1], hi[1]):
                            for z in (lo[2], hi[2]):
                                m = min(m, (O + M @ (np.array([x, y, z]) - b["pivot"]))[1])
    return m

def sheet(clipname, n=8, cw=170, ch=215):
    L = data["original"][pp.CLIP + clipname]["animation_length"]
    ts = [L * i / (n - 1) for i in range(n)]
    rows = [(v, vn) for vn in ("front", "side") for v in ("original", "full", "smooth_only")]
    img = Image.new("RGB", (cw * n + 80, ch * len(rows) + 24), (245, 245, 240))
    d = ImageDraw.Draw(img)
    d.text((6, 6), f"{clipname}  len {L}   rows: original / full sample / smooth_only  (front view, then side view; body only, katana not drawn)", fill=(0, 0, 0))
    for r, (v, vn) in enumerate(rows):
        clip = data[v][pp.CLIP + clipname]
        d.text((4, 24 + r * ch + ch // 2), f"{vn}\n{v}", fill=(0, 0, 0))
        for i, t in enumerate(ts):
            polys, _ = pp.geometry(clip, t)
            box = (80 + i * cw, 24 + r * ch, 80 + (i + 1) * cw, 24 + (r + 1) * ch)
            d.rectangle(box, outline=(205, 205, 205))
            pp.draw_view(img, box, polys, [], FRONT if vn == "front" else SIDE, scale=3.0)
            d.text((box[0] + 4, box[1] + 3), f"{t:.2f}", fill=(0, 0, 0))
    out = HERE / f"preview_{clipname}.png"
    img.save(out)
    dense = [L * i / 60 for i in range(61)]
    return out, {v: round(miny(data[v][pp.CLIP + clipname], dense), 2) for v in VAR}

if __name__ == "__main__":
    for c in CLIPS:
        out, m = sheet(c)
        print(out.name, "lowest body point (model units):", m)
