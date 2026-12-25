# -*- coding: utf-8 -*-
"""
bb_render.py — วาดรูป .bbmodel (กล่อง + เมช สีจากลายจริง) ทั้งท่ายืน หรือท่าจากอนิเมชั่นในไฟล์ — ไว้เช็กโมเดลโดยไม่ต้องเปิด Blockbench  (22 ต.ค. 2026)
  python tools/bb_render.py <ไฟล์.bbmodel> <รูป.png> [--anim ชื่อท่า(บางส่วนก็ได้)] [--t วินาที,...] [--focus ชื่อกลุ่ม] [--hide ชื่อกลุ่ม,...]
    --focus  วาดเฉพาะกลุ่มนั้น (รวมกลุ่มลูก) / --zoom กรอบพอดีกลุ่มนั้นแต่วาดทุกชิ้น / --hide ไม่วาดกลุ่มนั้น (รวมลูก)
    --views front,right,3/4,back,left,top / --cell ขนาดช่อง (px)
  แกน/การหมุน = แบบที่ Blockbench แสดง (ค่าในไฟล์ .bbmodel): หมุนกลุ่มรอบ origin ลำดับ ZYX (Rz·Ry·Rx) / ท่า: rotation บวกกับค่าตั้งต้น,
    position เลื่อนก่อนหมุน (ค่าในคีย์เฟรมของ bbmodel = แกน Blockbench อยู่แล้ว)
  มุมกล้อง: หน้า / ข้างขวา / เฉียงหน้าขวา (ตัวละครหันไป -Z)
"""
import base64
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pose_preview as pp  # noqa: E402  (sample = อ่านค่าคีย์เฟรม linear / step / catmullrom)
import bb_anim  # noqa: E402

FONT = "C:/Windows/Fonts/tahoma.ttf"


def R(rot):
    x, y, z = (math.radians(float(v)) for v in rot)
    rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return rz @ ry @ rx


def textures(d):
    out = []
    for t in d["textures"]:
        src = t.get("source", "")
        img = Image.open(io.BytesIO(base64.b64decode(src.split(",", 1)[1]))).convert("RGBA") if src.startswith("data:") else None
        uw = t.get("uv_width") or d["resolution"]["width"]
        uh = t.get("uv_height") or d["resolution"]["height"]
        out.append((img, uw, uh))
    return out


def tex_color(tex, ti, uvs):
    """สีเฉลี่ยของลายในกรอบ UV ของหน้า (สุ่มจุดในกรอบ — พอให้เห็นสีชิ้น)"""
    if ti is None or ti >= len(tex) or tex[ti][0] is None or not uvs:
        return (180, 180, 180, 255)
    img, uw, uh = tex[ti]
    us = [u for u, _ in uvs]
    vs = [v for _, v in uvs]
    cu, cv = sum(us) / len(us), sum(vs) / len(vs)
    pts = [(cu, cv)] + [((u + cu) / 2, (v + cv) / 2) for u, v in uvs]
    cols = []
    for u, v in pts:
        px = min(img.width - 1, max(0, int(u / uw * img.width)))
        py = min(img.height - 1, max(0, int(v / uh * img.height)))
        c = img.getpixel((px, py))
        if c[3] > 20:
            cols.append(c)
    if not cols:
        return None                                      # โปร่งใสหมด = ไม่วาด
    return tuple(int(sum(c[k] for c in cols) / len(cols)) for k in range(4))


def anim_vals(d, name, t):
    """{ชื่อกลุ่ม: (rot, pos, scale)} แกน Blockbench ที่เวลา t"""
    if not name:
        return {}
    a = next((x for x in d.get("animations", []) if x["name"] == name), None) \
        or next(x for x in d.get("animations", []) if name.lower() in x["name"].lower())
    clip = bb_anim.clip_from_bb(a)
    out = {}
    for bone, ch in clip["bones"].items():
        r = pp.sample(ch.get("rotation"), t)
        p = pp.sample(ch.get("position"), t)
        s = pp.sample(ch.get("scale"), t) if "scale" in ch else [1.0, 1.0, 1.0]
        out[bone] = ([-r[0], -r[1], r[2]], [-p[0], p[1], p[2]], s)    # Bedrock -> แกน Blockbench
    return out, a["name"]


def world(d, vals):
    """{uuid กลุ่ม: (M 4x4)} + {uuid ชิ้น: (M ของกลุ่มแม่, ชื่อกลุ่มทั้งสาย)}"""
    groups = {g["uuid"]: g for g in d["groups"]}
    G, E = {}, {}

    def walk(node, M, names):
        g = groups[node["uuid"]]
        rot, pos, sc = vals.get(g["name"], ([0, 0, 0], [0, 0, 0], [1, 1, 1]))
        o = np.array(g["origin"], float)
        L = np.eye(4)
        L[:3, :3] = R(np.array(g.get("rotation", [0, 0, 0]), float) + np.array(rot, float)) @ np.diag(sc)
        L[:3, 3] = o + np.array(pos, float) - L[:3, :3] @ o
        W = M @ L
        G[g["uuid"]] = W
        here = names + [g["name"]]                       # (23 ต.ค.) ซ่อนกลุ่มใน Blockbench ไม่ซ่อนชิ้นข้างใน (ดูที่ชิ้นเอง)
        for k in node["children"]:
            if isinstance(k, str):
                E[k] = (W, here)
            else:
                walk(k, W, here)
    for n in d["outliner"]:
        if isinstance(n, str):
            E[n] = (np.eye(4), [])
        else:
            walk(n, np.eye(4), [])
    return G, E


def faces_of(d, tex, vals, focus=None, hide=(), hidden=True):
    """hidden = วาดชิ้นที่ผู้ใช้ซ่อนใน Blockbench ด้วย (ซ่อนไว้ตอนทำงาน — รูปตรวจต้องเห็นครบ)"""
    G, E = world(d, vals)
    polys = []
    for e in d["elements"]:
        if e["uuid"] not in E or (e.get("visibility") is False and not hidden):
            continue
        M, names = E[e["uuid"]]
        if any(h in names for h in hide) or (focus and focus not in names):
            continue
        o = np.array(e.get("origin", [0, 0, 0]), float)
        Re = R(e.get("rotation", [0, 0, 0]))

        def tw(p):
            q = Re @ (np.array(p, float) - o) + o if e.get("type") != "mesh" else Re @ np.array(p, float) + o
            return (M @ np.append(q, 1.0))[:3]
        if e.get("type") == "mesh":
            for f in e["faces"].values():
                vs = f["vertices"]
                if len(vs) < 3:
                    continue
                pts = [tw(e["vertices"][v]) for v in vs]
                if len(pts) == 4:                         # ลำดับจุดใน Blockbench ไม่วนรอบเสมอ -> เรียงตามมุมรอบจุดกลาง
                    c = sum(pts) / 4
                    n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
                    if np.linalg.norm(n) < 1e-9:
                        n = np.cross(pts[2] - pts[0], pts[3] - pts[0])
                    n = n / (np.linalg.norm(n) or 1)
                    ax = pts[0] - c
                    ax = ax / (np.linalg.norm(ax) or 1)
                    ay = np.cross(n, ax)
                    order = sorted(range(4), key=lambda i: math.atan2((pts[i] - c) @ ay, (pts[i] - c) @ ax))
                    pts = [pts[i] for i in order]
                col = tex_color(tex, f.get("texture"), [f["uv"][v] for v in vs if v in f.get("uv", {})])
                if col:
                    polys.append((col, pts))
        else:
            a = np.array(e["from"], float) - e.get("inflate", 0)
            b = np.array(e["to"], float) + e.get("inflate", 0)
            c = {k: tw([(a, b)[k >> 2 & 1][0], (a, b)[k >> 1 & 1][1], (a, b)[k & 1][2]]) for k in range(8)}
            sides = {"north": (0, 2, 6, 4), "south": (1, 5, 7, 3), "east": (4, 6, 7, 5), "west": (0, 1, 3, 2),
                     "up": (2, 3, 7, 6), "down": (0, 4, 5, 1)}
            for sn, idx in sides.items():
                f = e.get("faces", {}).get(sn)
                if not f or f.get("texture") is None:
                    continue
                u1, v1, u2, v2 = f.get("uv", [0, 0, 0, 0])
                col = tex_color(tex, f.get("texture"), [(u1, v1), (u2, v1), (u2, v2), (u1, v2)])
                if col:
                    polys.append((col, [c[i] for i in idx]))
    return polys


# (23 ต.ค.) หน้าโมเดล Bedrock = -Z / ขวามือตัวละคร = +X (แกน Blockbench) — เดิมสลับหน้า-หลัง / ซ้าย-ขวา
VIEWS = {"front": (0.0, 8.0), "right": (270.0, 8.0), "3/4": (315.0, 18.0), "back": (180.0, 8.0), "left": (90.0, 8.0),
         "top": (0.0, 80.0)}
LIGHT = np.array([0.35, 0.8, -0.5])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def project(yaw, pitch):
    """กล้องหมุนรอบตัวละคร: yaw 0 = กล้องอยู่ฝั่ง -Z มองไป +Z (เห็นหน้า) / 180 = เห็นหลัง / 270 = เห็นด้านขวามือ"""
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    right = np.array([cy, 0, -sy])
    fwd = np.array([sy, 0, cy])                      # ทิศที่กล้องมอง (ก่อนก้ม)
    fwd = fwd * cp + np.array([0, -sp, 0])
    up = np.cross(fwd, right)                        # (23 ต.ค.) เดิม cross(right, fwd) = ชี้ลง -> รูปกลับหัว
    up = up / np.linalg.norm(up)
    return lambda p: (-(p @ right), p @ up, p @ fwd)  # (ภาพขวา, ภาพบน, ลึก)


def draw(img, box, polys, view, title, bounds=None):
    proj = project(*VIEWS[view])
    P = [(col, [proj(p) for p in pts], pts) for col, pts in polys]
    if not P:
        return
    allp = np.array([q[:2] for _, ps, _ in P for q in ps]) if bounds is None else bounds(proj)
    lo, hi = allp.min(0), allp.max(0)
    x0, y0, x1, y1 = box
    sc = min((x1 - x0 - 30) / max(hi[0] - lo[0], 1e-6), (y1 - y0 - 50) / max(hi[1] - lo[1], 1e-6))
    cx, cy = (lo + hi) / 2
    dr = ImageDraw.Draw(img)
    P.sort(key=lambda q: -sum(z for _, _, z in q[1]) / len(q[1]))
    for col, ps, pts in P:
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        nn = np.linalg.norm(n)
        shade = 0.55 + 0.45 * abs(n @ LIGHT / nn) if nn > 1e-9 else 0.8
        c = tuple(int(min(255, col[k] * shade)) for k in range(3))
        xy = [((x0 + x1) / 2 + (u - cx) * sc, (y0 + y1) / 2 + 12 - (v - cy) * sc) for u, v, _ in ps]
        dr.polygon(xy, fill=c, outline=tuple(max(0, k - 40) for k in c))
    dr.text((x0 + 8, y0 + 6), title, fill=(30, 30, 30), font=ImageFont.truetype(FONT, 16))


def render(path_in, path_out, anim=None, times=(0.0,), focus=None, hide=(), views=("front", "right", "3/4"), cell=420, zoom=None):
    """zoom = ชื่อกลุ่ม: กรอบภาพพอดีกลุ่มนั้น แต่ยังวาดทุกชิ้น (เห็นมือกับธนูพร้อมกัน)"""
    d = json.loads(Path(path_in).read_text(encoding="utf-8"))
    tex = textures(d)
    rows = []
    for t in times:
        vals, an = anim_vals(d, anim, t) if anim else ({}, "")
        z = faces_of(d, tex, vals, zoom, hide) if zoom else None
        rows.append((faces_of(d, tex, vals, focus, hide), (an.rsplit(".", 1)[-1] + f" t={t:g}") if an else "rest", z))
    img = Image.new("RGB", (cell * len(views), cell * len(rows)), (238, 238, 232))
    for r, (polys, lab, z) in enumerate(rows):
        for c, v in enumerate(views):
            bounds = (lambda proj, z=z: np.array([proj(p)[:2] for _, pts in z for p in pts])) if z else None
            draw(img, (c * cell, r * cell, (c + 1) * cell, (r + 1) * cell), polys, v, f"{lab} / {v}", bounds)
    img.save(path_out)
    return path_out


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    opt = {}
    rest = []
    i = 0
    while i < len(argv):
        if argv[i].startswith("--"):
            opt[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            rest.append(argv[i])
            i += 1
    times = [float(x) for x in opt.get("t", "0").split(",")]
    hide = tuple(x for x in opt.get("hide", "").split(",") if x)
    views = tuple(opt.get("views", "front,right,3/4").split(","))
    print(render(rest[0], rest[1], opt.get("anim"), times, opt.get("focus"), hide, views, int(opt.get("cell", 420)), opt.get("zoom")))


if __name__ == "__main__":
    main(sys.argv[1:])
