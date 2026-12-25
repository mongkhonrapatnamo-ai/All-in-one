# -*- coding: utf-8 -*-
"""
pose_preview.py — เรนเดอร์ท่าจากคลิป Bedrock เป็นรูป (ไว้ดูท่าโดยไม่ต้องเปิด Blockbench/เกม)  (2 ต.ค. 2026)
  python tools/pose_preview.py <ชื่อคลิป> [เวลา ...] [--rig] [--out รูป.png]
    ชื่อคลิป  เช่น Skill-Spear-3 (หาในแพ็ก หรือใน spear-model.bbmodel ถ้าใส่ --rig)
    เวลา      วินาทีที่จะวาด (ไม่ใส่ = ทุกคีย์เฟรม)
  ใช้จาก Python: render_sheet(clip, times, path, title)

แกน (ตามที่ Blockbench แสดง Bedrock): ตำแหน่ง x กลับด้าน / rotation = (-x, -y, z) ลำดับ ZYX บวกกับ rotation ของ bone
ตัวละครหันไปทาง -Z (หน้าตรง = ทิศที่ผู้เล่นมอง) / หอก = เส้นจากด้ามถึงปลาย (ปลายสีแดง)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc  # noqa: E402

WORK = Path(__file__).resolve().parent.parent
RP = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe") / "RP"
BODY = RP / "models" / "entity" / "EpicFight_body.geo.json"
SPEAR = RP / "models" / "entity" / "mb_player_spear.geo.json"
CLIP = "animation.player_Epic_Fight."

COLORS = {
    "PHead": (235, 200, 160), "head": (235, 200, 160),
    "PBody1": (70, 90, 160), "PBody2": (90, 110, 190),
    "PRightArm1": (200, 80, 80), "PRightArm2": (230, 120, 120),
    "PLeftArm1": (80, 170, 90), "PLeftArm2": (120, 210, 130),
    "PRightLeg1": (150, 60, 60), "PRightLeg2": (180, 90, 90),
    "PLeftLeg1": (50, 120, 60), "PLeftLeg2": (80, 150, 90),
}


def _num(v):
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).strip())
    except ValueError:
        return 0.0


def _vec(v):
    if isinstance(v, (int, float, str)):
        return [_num(v)] * 3
    return [_num(x) for x in v]


def sample(channel, t):
    """ค่า channel (array คงที่ / dict ของคีย์เฟรม) ที่เวลา t — linear / step(pre-post) / catmullrom"""
    if channel is None:
        return [0.0, 0.0, 0.0]
    if not isinstance(channel, dict) or not all(_isnum(k) for k in channel):
        return _vec(channel)
    keys = sorted(channel, key=float)
    ts = [float(k) for k in keys]

    def pre(i):
        v = channel[keys[i]]
        return _vec(v.get("pre", v.get("post"))) if isinstance(v, dict) else _vec(v)

    def post(i):
        v = channel[keys[i]]
        return _vec(v.get("post", v.get("pre"))) if isinstance(v, dict) else _vec(v)

    if t <= ts[0]:
        return pre(0) if t < ts[0] else post(0)
    if t >= ts[-1]:
        return post(len(ts) - 1)
    i = max(j for j in range(len(ts)) if ts[j] <= t)
    a, b = post(i), pre(i + 1)
    u = (t - ts[i]) / (ts[i + 1] - ts[i])
    lm = channel[keys[i]].get("lerp_mode") if isinstance(channel[keys[i]], dict) else None
    lm2 = channel[keys[i + 1]].get("lerp_mode") if isinstance(channel[keys[i + 1]], dict) else None
    if "catmullrom" in (lm, lm2):
        p0 = post(i - 1) if i > 0 else a
        p3 = pre(i + 2) if i + 2 < len(ts) else b
        return [0.5 * ((2 * a[k]) + (-p0[k] + b[k]) * u + (2 * p0[k] - 5 * a[k] + 4 * b[k] - p3[k]) * u * u
                       + (-p0[k] + 3 * a[k] - 3 * b[k] + p3[k]) * u ** 3) for k in range(3)]
    return [a[k] + (b[k] - a[k]) * u for k in range(3)]


def _isnum(k):
    try:
        float(k)
        return True
    except ValueError:
        return False


def rot_matrix(deg):
    x, y, z = (math.radians(d) for d in deg)
    rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return rz @ ry @ rx


def load_rig():
    """bone ทั้งหมด (ตัว + หอก) ในแกนของ Blockbench: {name: {parent, pivot, rot, cubes}}"""
    bones = {}
    for f in (BODY, SPEAR):
        for b in jsonc.load(str(f))["minecraft:geometry"][0]["bones"]:
            if b["name"] in bones:
                continue
            px, py, pz = b.get("pivot", [0, 0, 0])
            r = b.get("rotation", [0, 0, 0])
            cubes = []
            for c in b.get("cubes", [])[:1]:
                (ox, oy, oz), (sx, sy, sz) = c["origin"], c["size"]
                cubes.append(((-(ox + sx), oy, oz), (-ox, oy + sy, oz + sz)))
            bones[b["name"]] = {"parent": b.get("parent"), "pivot": np.array([-px, py, pz], float),
                                "rot": [-r[0], -r[1], r[2]], "cubes": cubes}
    # หอก: เส้นตามแกน y ของ bone "bone" (poly_mesh ปลายไป +y) — หาช่วงใบหอกจากความกว้าง
    pm = next(b for b in jsonc.load(str(SPEAR))["minecraft:geometry"][0]["bones"] if b["name"] == "bone")["poly_mesh"]
    ys = [p[1] for p in pm["positions"]]
    bones["bone"]["spear"] = (min(ys), max(ys))
    return bones


RIG = None


def clip_values(clip, t):
    """ค่าของทุก bone ในคลิปที่เวลา t -> {bone: (rotation, position)} (ค่าแบบ Bedrock)"""
    return {n: (sample(a.get("rotation"), t), sample(a.get("position"), t)) for n, a in clip.get("bones", {}).items()}


def pose(clip, t):
    """ตำแหน่งโลกของทุก bone ที่เวลา t -> {name: (M 3x3, origin 3)}"""
    return pose_vals(clip_values(clip, t))


def pose_vals(vals, need=None):
    """vals = {bone: (rotation, position)} แบบ Bedrock -> {name: (M 3x3, origin 3)} (need = เฉพาะ bone ที่ต้องการ + แม่)"""
    global RIG
    if RIG is None:
        RIG = load_rig()
    out = {}
    zero = ([0.0, 0.0, 0.0], [0.0, 0.0, 0.0])

    def world(n):
        if n in out:
            return out[n]
        b = RIG[n]
        r, p = vals.get(n, zero)
        M = rot_matrix([b["rot"][0] - r[0], b["rot"][1] - r[1], b["rot"][2] + r[2]])
        off = np.array([-p[0], p[1], p[2]])
        if b["parent"]:
            PM, PO = world(b["parent"])
            local = b["pivot"] - RIG[b["parent"]]["pivot"] + off
            out[n] = (PM @ M, PO + PM @ local)
        else:
            out[n] = (M, b["pivot"] + off)
        return out[n]

    for n in (need or RIG):
        world(n)
    return out


def geometry(clip, t):
    """รายการ (สี, polygon 3D) ของกล่องทุกชิ้น + เส้นหอก"""
    return geometry_vals(clip_values(clip, t))


def geometry_vals(vals):
    W = pose_vals(vals)
    polys, lines = [], []
    for n, b in RIG.items():
        if n not in COLORS:
            continue
        M, O = W[n]
        for lo, hi in b["cubes"]:
            c = [np.array([x, y, z]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
            v = [O + M @ (p - b["pivot"]) for p in c]
            faces = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
            for f in faces:
                polys.append((COLORS[n], [v[i] for i in f], n))
    M, O = W["bone"]
    y0, y1 = RIG["bone"]["spear"]
    piv = RIG["bone"]["pivot"]
    # poly_mesh เป็นพิกัดโมเดล -> เทียบกับ pivot ของ bone (x/z กลางเมช ~ pivot)
    a = O + M @ np.array([0, y0 - piv[1], 0])
    m = O + M @ np.array([0, (y1 - piv[1]) - 16, 0])
    b = O + M @ np.array([0, y1 - piv[1], 0])
    # แบ่งเป็นท่อนสั้น ๆ ให้ลำดับหน้า-หลังกับตัวละครถูก
    for col, p, q, w, n in (((60, 30, 90), a, m, 5, 6), ((220, 30, 60), m, b, 7, 2)):
        for k in range(n):
            lines.append((col, p + (q - p) * k / n, p + (q - p) * (k + 1) / n, w))
    return polys, lines


#  (u ภาพขวา, v ภาพบน, ความลึก — มากกว่า = ไกลกล้อง)   แกน Blockbench: +X = ขวามือตัวละคร, หน้า = -Z
VIEWS = {
    "หน้า": (lambda p: (-p[0], p[1], p[2])),          # กล้องอยู่ข้างหน้า: ขวามือตัวละคร = ซ้ายภาพ
    "ข้างขวา": (lambda p: (-p[2], p[1], -p[0])),      # กล้องอยู่ด้านขวาของตัวละคร: หน้า = ขวาภาพ
    "บน": (lambda p: (p[0], -p[2], -p[1])),           # มองลงจากบน: หน้า = บนภาพ, ขวามือ = ขวาภาพ
}
VIEW_LABEL = {"หน้า": "front", "ข้างขวา": "right side (face ->)", "บน": "top (face ^)"}


def cam_view(yaw_deg=35.0, pitch_deg=22.0):
    """มุมกล้องเฉียง: กล้องอยู่หน้า-ขวา (yaw) -บน (pitch) ของตัวละคร มองเข้าหาตัว (ortho)"""
    a, b = math.radians(yaw_deg), math.radians(pitch_deg)
    c = np.array([math.sin(a) * math.cos(b), math.sin(b), -math.cos(a) * math.cos(b)])   # ทิศจากตัวไปกล้อง
    d = -c
    right = np.cross(d, [0.0, 1.0, 0.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, d)
    return lambda p: (float(np.dot(p, right)), float(np.dot(p, up)), float(np.dot(p, d)))


def render_strip(clip, times, path, title="", cols=8, view=None):
    """ฟิล์มสตริป: ทีละเฟรมมุมเฉียง 3/4 (หน้า-ขวา-บน) เรียงเป็นตาราง"""
    view = view or cam_view()
    cw, ch = 210, 250
    rows = (len(times) + cols - 1) // cols
    img = Image.new("RGB", (cw * cols, ch * rows + 24), (245, 245, 240))
    d = ImageDraw.Draw(img)
    d.text((8, 6), title + "   (3/4 view: camera front-right-above)", fill=(0, 0, 0))
    for i, t in enumerate(times):
        polys, lines = geometry(clip, t)
        x0, y0 = (i % cols) * cw, 24 + (i // cols) * ch
        box = (x0, y0, x0 + cw, y0 + ch)
        d.rectangle(box, outline=(205, 205, 205))
        draw_view(img, box, polys, lines, view, scale=2.6)
        d.text((x0 + 6, y0 + 4), f"{t:.2f}", fill=(0, 0, 0))
    img.save(path)
    return path


def draw_view(img, box, polys, lines, proj, scale=4.0, ground=True):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, y1 - 40 if ground else (y0 + y1) / 2

    def P(p):
        u, v, _ = proj(p)
        return (cx + u * scale, cy - v * scale)

    if ground:
        d.line([(x0 + 10, cy), (x1 - 10, cy)], fill=(150, 150, 150), width=1)
    items = []
    for col, pts, _n in polys:
        depth = sum(proj(p)[2] for p in pts) / len(pts)
        items.append((depth, "p", col, pts, 0))
    for col, a, b, w in lines:
        items.append(((proj(a)[2] + proj(b)[2]) / 2 - 0.5, "l", col, (a, b), w))
    items.sort(key=lambda it: -it[0])          # ไกลกล้องวาดก่อน
    for depth, kind, col, pts, w in items:
        if kind == "p":
            d.polygon([P(p) for p in pts], fill=col, outline=(30, 30, 30))
        else:
            d.line([P(pts[0]), P(pts[1])], fill=col, width=w)


def render_sheet(clip, times, path, title=""):
    cw, ch = 300, 360
    img = Image.new("RGB", (cw * len(VIEWS) + 90, ch * len(times) + 40), (245, 245, 240))
    d = ImageDraw.Draw(img)
    d.text((10, 10), title, fill=(0, 0, 0))
    for j, v in enumerate(VIEWS):
        d.text((90 + j * cw + 10, 26), VIEW_LABEL[v], fill=(60, 60, 60))
    for i, t in enumerate(times):
        polys, lines = geometry(clip, t)
        top = 40 + i * ch
        d.text((10, top + ch / 2), f"t={t:.2f}", fill=(0, 0, 0))
        for j, v in enumerate(VIEWS):
            box = (90 + j * cw, top, 90 + (j + 1) * cw, top + ch)
            d.rectangle(box, outline=(200, 200, 200))
            draw_view(img, box, polys, lines, VIEWS[v], ground=(v != "บน"))
    img.save(path)
    return path


def key_times(clip):
    ts = {0.0}
    for b in clip.get("bones", {}).values():
        for c in b.values():
            if isinstance(c, dict) and all(_isnum(k) for k in c):
                ts.update(float(k) for k in c)
    return sorted(ts)


def find_clip(name, rig=False):
    if rig:
        import bb_anim
        for a in json.load(open(WORK / "spear-model.bbmodel", encoding="utf-8"))["animations"]:
            if a["name"] in (name, CLIP + name):
                return bb_anim.clip_from_bb(a)
        raise SystemExit(f"ไม่เจอ {name} ใน rig")
    for f in (RP / "animations").glob("*.json"):
        d = jsonc.load(str(f))
        for k, v in d.get("animations", {}).items():
            if k in (name, CLIP + name):
                return v
    raise SystemExit(f"ไม่เจอ {name} ในแพ็ก")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    if out in args:
        args.remove(out)
    clip = find_clip(args[0], "--rig" in sys.argv)
    times = [float(x) for x in args[1:]] or key_times(clip)
    print(render_sheet(clip, times, out or f"{args[0]}.png", args[0]))
