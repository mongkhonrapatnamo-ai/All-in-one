# -*- coding: utf-8 -*-
"""
weapons5_preview.py — ดูตำแหน่งอาวุธชุด 8 ต.ค. ในมือ/ตอนเก็บ เป็นรูป (ตัวคน = กล่องจาก pose_preview / อาวุธ = เมชจริงลายจริง)
  python tools/weapons5_preview.py [key ...] [--clip ชื่อคลิป เวลา] [--out โฟลเดอร์]
  ไม่ใส่ key = ทุกชิ้น / ค่าเริ่ม: ท่ายืนของชุดท่าต้นแบบ + ท่าตีไม้ 1 กลางท่า
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jsonc  # noqa: E402
import pose_preview as pp  # noqa: E402
import weapons5_models as wm  # noqa: E402

CLIP = "animation.player_Epic_Fight."
ANIM = wm.PACK / "RP" / "animations"
BASE_CLIPS = {"reigirisu": ("Scythe", "Stand-Scythe", "Normal-Attack-Scythe-1"),
              "gothic": ("YKatana", "Stand-YKatana", "Normal-Attack-YKatana-1"),
              "shield": ("YKatana", "Stand-YKatana", "Normal-Attack-YKatana-1"),
              "lance": ("Spear", "Stand-Spear-1", "Normal-Attack-Spear-1"),
              "guitar": ("Axe", "Stand-Axe", "Normal-Attack-Axe-1")}


def all_clips():
    out = {}
    for f in ANIM.glob("*.json"):
        for k, c in (jsonc.load(str(f)).get("animations") or {}).items():
            out.setdefault(k.replace(CLIP, ""), c)
    return out


def ensure_axe_bone():
    pp.pose_vals({})            # โหลด RIG
    if "mb_hand_r" not in pp.RIG:
        g = jsonc.load(str(wm.MODELS / "mb_player_axe.geo.json"))["minecraft:geometry"][0]
        b = next(x for x in g["bones"] if x["name"] == "mb_hand_r")
        px, py, pz = b["pivot"]
        r = b.get("rotation", [0, 0, 0])
        pp.RIG["mb_hand_r"] = {"parent": b["parent"], "pivot": np.array([-px, py, pz], float),
                               "rot": [-r[0], -r[1], r[2]], "cubes": []}


def weapon_tris(mesh, bone, vals):
    """เมช (พิกัดไฟล์ก่อนหมุน bone) -> สามเหลี่ยมโลก (แกน Blockbench) + สีจากลาย"""
    W = pp.pose_vals(vals)
    M, O = W[bone]
    piv = pp.RIG[bone]["pivot"]
    tex = np.asarray(mesh.texture.convert("RGBA"))
    th, tw = tex.shape[:2]
    P = np.array(mesh.positions, float)
    Pb = np.c_[-P[:, 0], P[:, 1], P[:, 2]]
    Wp = (Pb - piv) @ M.T + O
    out = []
    for f in mesh.faces:
        ids = [pi for pi, _ui in f]
        uv = np.array([mesh.uvs[ui] for _pi, ui in f]).mean(0)
        px = tex[min(th - 1, max(0, int((1 - uv[1]) * th))), min(tw - 1, max(0, int(uv[0] * tw)))]
        col = tuple(int(c) for c in px[:3]) if px[3] > 20 else (120, 120, 130)
        for j in range(1, len(ids) - 1):
            out.append((col, [Wp[ids[0]], Wp[ids[j]], Wp[ids[j + 1]]]))
    return out


def draw(img, box, body, tris, proj, scale):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, y1 - 60

    def P(p):
        u, v, _ = proj(p)
        return (cx + u * scale, cy - v * scale)
    d.line([(x0 + 8, cy), (x1 - 8, cy)], fill=(160, 160, 160))
    items = [(sum(proj(p)[2] for p in pts) / len(pts), col, pts) for col, pts, _n in body]
    for col, pts in tris:
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        ln = np.linalg.norm(n)
        shade = 0.65 + 0.35 * abs(n[1] / ln) if ln > 1e-9 else 0.8
        items.append((sum(proj(p)[2] for p in pts) / 3 - 0.01, tuple(int(c * shade) for c in col), pts))
    items.sort(key=lambda it: -it[0])
    for _dp, col, pts in items:
        d.polygon([P(p) for p in pts], fill=col)


def sheet(key, frames, out):
    ensure_axe_bone()
    hand, note = wm.hand_mesh(key)
    bone = "mb_hand_r" if key == "guitar" else "bone"
    views = [("front", pp.VIEWS["หน้า"]), ("right", pp.VIEWS["ข้างขวา"]), ("3/4", pp.cam_view(35, 20)), ("top", pp.VIEWS["บน"])]
    cw, ch = 300, 380
    img = Image.new("RGB", (cw * len(views) + 110, ch * len(frames) + 30), (246, 246, 240))
    d = ImageDraw.Draw(img)
    d.text((8, 8), f"{key}: {note}", fill=(0, 0, 0))
    for i, (label, clip, t) in enumerate(frames):
        vals = pp.clip_values(clip, t) if clip else {}
        body, _lines = pp.geometry_vals(vals)
        tris = weapon_tris(hand, bone, vals)
        top = 30 + i * ch
        d.text((8, top + ch / 2), f"{label}\nt={t:.2f}", fill=(0, 0, 0))
        for j, (vn, proj) in enumerate(views):
            box = (110 + j * cw, top, 110 + (j + 1) * cw, top + ch)
            d.rectangle(box, outline=(200, 200, 200))
            d.text((box[0] + 6, box[1] + 4), vn, fill=(80, 80, 80))
            draw(img, box, body, tris, proj, 3.6 if vn != "top" else 3.0)
    img.save(out)
    return out


def main():
    args = sys.argv[1:]
    outdir = Path(args[args.index("--out") + 1]) if "--out" in args else wm.WORK / "_backup" / "_weapons5_preview"
    outdir.mkdir(parents=True, exist_ok=True)
    keys = [a for a in args if a in wm.SOURCES] or list(wm.SOURCES)
    clips = all_clips()
    for k in keys:
        _tag, stand, atk = BASE_CLIPS[k]
        c_atk = clips.get(atk)
        L = pp.key_times(c_atk)[-1] if c_atk else 0
        frames = [("bind pose", None, 0.0), (stand, clips.get(stand), 0.0), (atk, c_atk, L * 0.5)]
        if "--clip" in args:
            i = args.index("--clip")
            frames = [(args[i + 1], clips[args[i + 1]], float(args[i + 2]))]
        print(sheet(k, frames, outdir / f"{k}.png"))


if __name__ == "__main__":
    main()
