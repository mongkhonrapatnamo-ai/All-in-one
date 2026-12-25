# -*- coding: utf-8 -*-
"""
offhand_rig.py — โปรเจกต์ Blockbench ไว้จัดตำแหน่งอาวุธ "สะพายหลัง" (ใส่มือซ้าย) ทุกชิ้น แล้วเขียนกลับลงแพ็ก  (7 ต.ค. 2026)
=====================================================================================================
ผู้ใช้: "อยากจะปรับแก้ตำแหน่งของโมเดลที่ใส่ offhand หน่อย" -> จัดเองใน Blockbench / "ทุกอันที่เป็น epicfight
         พอเสร็จแล้วก็จะให้ไปแก้ในตู้เสื้อผ้าด้วย"

  python tools/offhand_rig.py                  สร้าง EpicFight - YKatana - Scythe/offhand-back.bbmodel (+ offhand-back.map.json)
                                               มีอยู่แล้วไม่ทับ (ผู้ใช้อาจจัดค้างไว้) — สร้างใหม่จริง ๆ: --force
  python tools/offhand_rig.py --apply          อ่าน rig ที่ผู้ใช้เซฟ -> บอกว่าอาวุธไหนขยับไปเท่าไหร่ (ไม่เขียน)
  python tools/offhand_rig.py --apply --write  เขียนตำแหน่งใหม่ลงไฟล์ geo ในแพ็กทำงาน (สำรอง _backup/offhand-rig_<เวลา>/)
     แล้วรวมเข้าตู้: python tools/merge_into_wardrobe.py --write
  กดทีเดียว (ผู้ใช้ขอ 7 ต.ค. "ทำเป็นเครื่องมือกดแปลงให้เลย"): ดับเบิลคลิก EpicFight - YKatana - Scythe/แปลงตำแหน่งสะพายหลัง.bat
     = --apply --write -> merge_into_wardrobe --write -> export_wardrobe.py (.mcaddon ตู้) -> pack_mcaddon.py (.mcaddon แพ็ก)

ใน rig:
  ตัวคน = EpicFight_body.geo.json ในเกมเป๊ะ (ล็อกไว้ ลากไม่ได้) / ลายตัวคนเป็นแค่ตัวอย่าง
  จุดเชื่อม mb_back_body1 (ลูก PBody1) / mb_back_body2 (ลูก PBody2) / offhand-back (ลูก PBody2) = group เปล่า
  อาวุธ 6 ชิ้น = group "<อาวุธ> | <bone>" ใต้จุดเชื่อมของมัน ตำแหน่ง = ที่เห็นในเกมตอนมุมมองที่ 3
    (คาตานะ 2 เล่ม: รวมท่า katana-t-off-hand ของ attachable ไว้แล้ว — เขียนกลับก็หักออกให้)
    คาตานะ Onimaru / คาตานะ Yume / มีดคู่ ซ้อนกันอยู่ที่ PBody1 (ในเกมใส่มือซ้ายได้ทีละชิ้น) -> ปิดตาอันที่ไม่ได้จัด
  จัดได้ทุกแบบในโหมด Edit: ลาก/หมุน group, ลาก/หมุนเมช, แก้จุดของเมช — เขียนกลับเอาแค่ "ตำแหน่ง" (pivot/rotation/จุด/normal)
    ลาย/uv/หน้าของเมช ใช้ของเดิมในแพ็ก (แก้ uv ใน rig ไม่มีผล) / ห้ามลบ-เพิ่ม group หรือจุดของเมช
  ถ้าเผลอลากจุดเชื่อม/ตัวคน -> หักออกให้ (ของจะอยู่ตรงที่เห็นเทียบกับตัวคน)

(7 ต.ค. 15:15) ⚠ binding ของ attachable ไม่ใช่ "ลูกในพิกัดโมเดล" — เกมวางรากของ bone ที่ผูกไว้ที่ pivot ของจุดเชื่อม แล้วลบ y 24
  = ในเกม จุด p ในไฟล์ไปอยู่ที่ p + (pivot จุดเชื่อม - [0,24,0]) (ตรวจกับแอดออนเคียวต้นฉบับ m_mamoji: ด้ามลงมือพอดี คลาด 0.4)
  จุดเชื่อมของเรา offhand-back / mb_back_body1 (pivot y 12) = ต่ำลง 12 / mb_back_body2 (y 18) = ต่ำลง 6 / body ของตัวเกม (y 24) = 0
  rig แสดงตำแหน่งจริงในเกม (บวก offset นี้ให้) และเขียนกลับก็หักออก -> ที่เห็นใน rig = ที่เห็นในเกม
  (ก่อน 15:15 rig ไม่ได้บวก -> ในเกมต่ำกว่า rig 12 / ขวาน 6 = เหตุที่ผู้ใช้จัดแล้วไม่ตรง)
สูตรแกน (ตรงกับ export_rig_geo.py / build_weapon_rig.py): ตำแหน่ง bb = (-x, y, z) / rotation bb = (-rx, -ry, rz) / หมุน ZYX
  ท่าของ attachable บวกเข้า bone แบบ Euler (rest + ท่า) / position ของท่าเลื่อนทั้ง bone (ในกรอบแม่ = จุดเชื่อม ไม่หมุน)
"""
import base64
import copy
import json
import math
import random
import shutil
import sys
import time
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import bbjson  # noqa: E402
import jsonc  # noqa: E402

WORK = TOOLS.parent
PACK = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
RP = PACK / "RP"
ENT = RP / "models/entity"
RIG = PACK / "offhand-back.bbmodel"
MAP = PACK / "offhand-back.map.json"
SKIN = Path(r"E:\Auto Clothes\Auto Clothes - V2\EpicFight-Wardrobe\RP\textures\entity\outfit_skin\6.png")   # แค่ให้เห็นตัวคน
CELL_UV = 64          # ช่องละ 64 หน่วย uv (= ลายตัวคน 64x64 ไม่ต้องย่อขยาย uv) / 512 พิกเซล
CELL_PX = 512
GRID = (4, 2)

WEAPONS = [   # (ชื่อใน rig, ไฟล์ geo, bone บนสุดของชุดสะพาย, ไฟล์ attachable, ท่ามุมมอง 3 มือซ้ายของ attachable ที่ขยับ bone บนสุด)
    ("Onimaru", "mb_katana_back.geo.json", "katana-offhand-body", "mb_onimaru_kunitsuna.json", "animation.katana-epicfight.katana-t-off-hand"),
    ("YKatana", "mb_ykatana_back.geo.json", "katana-offhand-body", "mb_yume_katana.json", "animation.katana-epicfight.katana-t-off-hand"),
    ("Dagger", "mb_dagger_attach.geo.json", "dagger-offhand", "mb_dagger.json", None),
    ("Axe", "mb_axe_attach.geo.json", "axe-offhand", "mb_axe.json", None),   # axe-t-off-hand คีย์ axe-main (ชุดในมือ) ไม่ใช่ชุดสะพาย
    ("Spear", "mb_spear_attach.geo.json", "spear-offhand", "mb_dark_spear.json", None),
    ("Scythe", "mb_scythe_attach.geo.json", "scythe-offhand", "mb_yume_shirokane.json", None),
]
BODY_KEEP = {"PRoot", "root", "waist", "PWaist", "body", "PBody1", "PBody2", "offhand-back", "mb_back_body1", "mb_back_body2",
             "rightArm", "PRightArm1", "PRightArm2", "leftArm", "PLeftArm1", "PLeftArm2", "PHead", "head",
             "rightLeg", "PRightLeg1", "PRightLeg2", "leftLeg", "PLeftLeg1", "PLeftLeg2"}
EPS = 1e-4

random.seed(707)


def uid():
    h = "".join(random.choice("0123456789abcdef") for _ in range(32))
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}"


def sid(n=8):
    return "".join(random.choice("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") for _ in range(n))


# ═════════════════════════════ คณิต (แกน Blockbench) ═════════════════════════════

def rot(r):
    """three.js Euler ZYX (Blockbench): M = Rz * Ry * Rx (องศา)"""
    ax, ay, az = (math.radians(v) for v in r)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def euler(M):
    """ผกผันของ rot() — ใช้แค่ตอนผู้ใช้หมุนตัวคน/จุดเชื่อม (ต้องพับการหมุนนั้นเข้า bone อาวุธ)"""
    ry = math.asin(max(-1.0, min(1.0, -M[2][0])))
    if abs(math.cos(ry)) > 1e-6:
        rx, rz = math.atan2(M[2][1], M[2][2]), math.atan2(M[1][0], M[0][0])
    else:
        rx, rz = math.atan2(-M[1][2], M[1][1]), 0.0
    out = [math.degrees(rx), math.degrees(ry), math.degrees(rz)]
    if not np.allclose(rot(out), M, atol=1e-7):
        raise SystemExit("✘ แปลงมุมหมุนกลับไม่ได้ (บอก Claude)")
    return out


def bb_pos(p):
    return [-p[0], p[1], p[2]]


def bb_rot(r):
    return [-r[0], -r[1], r[2]]


def affine(origin, rotation):
    """group ของ Blockbench: x -> o + R (x - o)  เป็น (A, t)"""
    R = rot(rotation)
    o = np.array(origin, float)
    return R, o - R @ o


def compose(a, b):
    """a หลัง b"""
    return a[0] @ b[0], a[0] @ b[1] + a[1]


def num(x):
    x = round(float(x), 5) + 0.0
    return int(x) if x == int(x) and abs(x) < 1e9 else x


def vec(v):
    return [num(x) for x in v]


# ═════════════════════════════ อ่านไฟล์ในแพ็ก ═════════════════════════════

def geo_bones(fname):
    return jsonc.load(str(ENT / fname))["minecraft:geometry"][0]["bones"]


def subtree(bones, top):
    names, todo = [], [top]
    while todo:
        n = todo.pop(0)
        names.append(n)
        todo += [b["name"] for b in bones if b.get("parent") == n]
    return names


def bind_offset(body, loc):
    """binding ของ attachable: เกมวางรากของ bone ที่ผูกไว้ที่ pivot ของจุดเชื่อม - [0,24,0] (แกน Blockbench)"""
    return np.array(bb_pos(body[loc].get("pivot", [0, 0, 0])), float) - np.array([0.0, 24.0, 0.0])


def offhand_anim(att_file, anim_name, top, names):
    """ท่ามุมมอง 3 มือซ้ายของ attachable -> (rotation, position) ของ bone บนสุด (ค่าคงที่)"""
    if not anim_name:
        return [0, 0, 0], [0, 0, 0]
    att = jsonc.load(str(RP / "attachables" / att_file))["minecraft:attachable"]["description"]
    if anim_name not in att.get("animations", {}).values():
        raise SystemExit(f"✘ {att_file}: ไม่ได้ใช้ท่า {anim_name} แล้ว — แก้ WEAPONS ใน offhand_rig.py")
    for p in (RP / "animations").glob("*.json"):
        try:
            a = jsonc.load(str(p))["animations"].get(anim_name)
        except Exception:
            continue
        if a is None:
            continue
        bones = a.get("bones", {})
        for n in names:
            if n != top and n in bones:
                raise SystemExit(f"✘ {anim_name} คีย์ {n} (ไม่ใช่ bone บนสุด) — offhand_rig ยังไม่รองรับ")
        b = bones.get(top, {})
        r, t = b.get("rotation", [0, 0, 0]), b.get("position", [0, 0, 0])
        if not all(isinstance(x, (int, float)) for x in list(r) + list(t)):
            raise SystemExit(f"✘ {anim_name}: {top} มีคีย์เฟรม/Molang — offhand_rig ยังไม่รองรับ")
        return list(r), list(t)
    raise SystemExit(f"✘ หาท่า {anim_name} ไม่เจอ")


def tex_of(att_file):
    att = jsonc.load(str(RP / "attachables" / att_file))["minecraft:attachable"]["description"]
    return RP / (att["textures"]["default"] + ".png")


# ═════════════════════════════ สร้าง rig ═════════════════════════════

def group(name, origin, rotation, children):
    g = {"name": name, "uuid": uid(), "export": True, "locked": False, "scope": 0, "selected": False, "visibility": True,
         "_static": {"properties": {}, "temp_data": {}}, "origin": vec(origin), "rotation": vec(rotation), "bedrock_binding": "",
         "color": 0, "children": [], "reset": False, "shade": True, "mirror_uv": False, "autouv": 0, "isOpen": True,
         "primary_selected": False}
    return g, {"uuid": g["uuid"], "isOpen": True, "children": children}


def cube_el(c, name, bone_pivot):
    o, s = c["origin"], c["size"]
    faces = {}
    for f, v in c["uv"].items():
        (u, w), (vv, h) = (v["uv"][0], v["uv_size"][0]), (v["uv"][1], v["uv_size"][1])
        faces[f] = {"uv": [u + w, vv + h, u, vv] if f in ("up", "down") else [u, vv, u + w, vv + h], "texture": 0}
    return {"name": name, "box_uv": False, "render_order": "default", "locked": True, "export": True, "scope": 0,
            "allow_mirror_modeling": True, "from": vec([-(o[0] + s[0]), o[1], o[2]]), "to": vec([-o[0], o[1] + s[1], o[2] + s[2]]),
            "autouv": 0, "color": 0, "inflate": c.get("inflate", 0), "origin": vec(bb_pos(c.get("pivot", bone_pivot))),
            "rotation": vec(bb_rot(c.get("rotation", [0, 0, 0]))), "faces": faces, "type": "cube", "uuid": uid()}


def mesh_el(pm, name, cell, shift):
    """poly_mesh -> mesh ของ Blockbench (สูตร build_spear_rig.poly_to_mesh) + uv ไปช่องของอาวุธใน atlas / shift = ท่า attachable ที่รวมไว้"""
    P, UV = pm["positions"], pm["uvs"]
    if not pm.get("normalized_uvs"):
        raise SystemExit(f"✘ {name}: uv ไม่ใช่ normalized_uvs — ยังไม่รองรับ")
    cu, cv = cell
    ids = [sid(4) for _ in P]
    while len(set(ids)) < len(ids):
        ids = [sid(4) for _ in P]
    verts = {ids[i]: vec(np.array(bb_pos(p)) + shift) for i, p in enumerate(P)}
    faces = {}
    for poly in pm["polys"]:
        f = {"uv": {}, "vertices": [], "texture": 0}
        for pi, _ni, ui in poly:
            vid = ids[pi]
            if vid in f["uv"]:
                continue
            u, v = UV[ui]
            f["vertices"].append(vid)
            f["uv"][vid] = [num(cu + u * CELL_UV), num(cv + (1 - v) * CELL_UV)]
        faces[sid()] = f
    el = {"name": name, "color": 0, "origin": [0, 0, 0], "rotation": [0, 0, 0], "shading": True, "export": True,
          "visibility": True, "locked": False, "render_order": "default", "scope": 0, "allow_mirror_modeling": True,
          "vertices": verts, "faces": faces, "type": "mesh", "uuid": uid()}
    return el, ids


def build_rig():
    if RIG.exists() and "--force" not in sys.argv:
        raise SystemExit(f"✘ มี {RIG.name} อยู่แล้ว (อาจจัดค้างไว้) — เขียนกลับ: --apply / สร้างใหม่ทับ: --force")
    body = {b["name"]: b for b in geo_bones("EpicFight_body.geo.json")}
    for n in BODY_KEEP:
        if n not in body:
            raise SystemExit(f"✘ EpicFight_body ไม่มี {n} (รัน tools/fix_back_bindings.py ก่อน)")
    groups, elements = [], []
    nodes = {}
    # ---- atlas ----
    cells_img = [Image.open(SKIN).convert("RGBA") if SKIN.exists() else Image.new("RGBA", (64, 64), (190, 190, 190, 255))]
    cells_img += [Image.open(tex_of(w[3])).convert("RGBA") for w in WEAPONS]
    atlas = Image.new("RGBA", (GRID[0] * CELL_PX, GRID[1] * CELL_PX), (0, 0, 0, 0))
    cell_uv = []
    for i, im in enumerate(cells_img):
        cx, cy = i % GRID[0], i // GRID[0]
        atlas.paste(im.resize((CELL_PX, CELL_PX), Image.NEAREST), (cx * CELL_PX, cy * CELL_PX))
        cell_uv.append((cx * CELL_UV, cy * CELL_UV))
    # ---- ตัวคน ----
    for n in [b["name"] for b in body.values() if b["name"] in BODY_KEEP]:
        b = body[n]
        pv = b.get("pivot", [0, 0, 0])
        kids = []
        for i, c in enumerate(b.get("cubes", [])):
            el = cube_el(c, f"{n}{'' if i == 0 else '_' + str(i)}", pv)
            elements.append(el)
            kids.append(el["uuid"])
        g, node = group(n, bb_pos(pv), bb_rot(b.get("rotation", [0, 0, 0])), kids)
        groups.append(g)
        nodes[n] = node
    roots = []
    for n, node in nodes.items():
        par = body[n].get("parent")
        while par and par not in nodes:
            par = body[par].get("parent")
        (nodes[par]["children"] if par else roots).append(node)
    # ---- อาวุธ ----
    mp = {"rig": RIG.name, "weapons": []}
    report = []
    for wi, (label, fname, top, att, anim) in enumerate(WEAPONS):
        bones = geo_bones(fname)
        bmap = {b["name"]: b for b in bones}
        names = subtree(bones, top)
        loc = bmap[top].get("binding", "").strip("'")
        if loc not in nodes:
            raise SystemExit(f"✘ {fname}: {top} ผูก '{loc}' ซึ่งไม่ใช่ bone ในตัวคน")
        ar, ap = offhand_anim(att, anim, top, names)
        shift = np.array(bb_pos(ap), float) + bind_offset(body, loc)   # ท่ามือซ้าย + เลื่อนของ binding = ตำแหน่งจริงในเกม
        w = {"label": label, "file": fname, "top": top, "locator": loc, "anim_rotation": ar, "anim_position": ap,
             "groups": {}, "meshes": {}}
        gnode = {}
        for n in names:
            b = bmap[n]
            r = list(b.get("rotation", [0, 0, 0]))
            if n == top:
                r = [r[i] + ar[i] for i in range(3)]
            kids = []
            if b.get("cubes"):
                raise SystemExit(f"✘ {fname}: {n} มี cube — offhand_rig รองรับแค่เมช")
            if b.get("poly_mesh"):
                el, ids = mesh_el(b["poly_mesh"], f"{label} mesh {n}", cell_uv[wi + 1], shift)
                elements.append(el)
                kids.append(el["uuid"])
                w["meshes"][el["uuid"]] = {"bone": n, "vids": ids}
            g, node = group(f"{label} | {n}", np.array(bb_pos(b.get("pivot", [0, 0, 0]))) + shift, bb_rot(r), kids)
            groups.append(g)
            gnode[n] = node
            w["groups"][g["uuid"]] = n
            par = b.get("parent")
            (gnode[par]["children"] if n != top else nodes[loc]["children"]).append(node)
        mp["weapons"].append(w)
        report.append(f"{label} ({fname} {top} -> {loc}{' + ท่า ' + anim.split('.')[-1] if anim else ''})")
    buf = BytesIO()
    atlas.save(buf, "PNG")
    d = {"meta": {"format_version": "5.0", "model_format": "bedrock", "box_uv": False},
         "name": RIG.stem, "model_identifier": "mb_offhand_back_rig", "visible_box": [6, 6, 1.25],
         "variable_placeholders": "", "variable_placeholder_buttons": [], "timeline_setups": [], "unhandled_root_fields": {},
         "resolution": {"width": GRID[0] * CELL_UV, "height": GRID[1] * CELL_UV},
         "elements": elements, "groups": groups, "outliner": roots,
         "textures": [{"name": "offhand-back-atlas.png", "path": "", "folder": "", "namespace": "", "id": "0", "group": "",
                       "scope": 0, "width": atlas.width, "height": atlas.height, "uv_width": GRID[0] * CELL_UV,
                       "uv_height": GRID[1] * CELL_UV, "particle": False, "use_as_default": False, "layers_enabled": False,
                       "sync_to_project": "", "file_format": "png", "render_mode": "default", "render_sides": "auto",
                       "wrap_mode": "limited", "pbr_channel": "color", "fps": 7, "frame_time": 1, "frame_order_type": "loop",
                       "frame_order": "", "frame_interpolate": False, "visible": True, "internal": True, "saved": False,
                       "uuid": uid(), "source": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")}],
         "animations": []}
    mp["body"] = {g["uuid"]: g["name"] for g in groups if g["name"] in BODY_KEEP}
    RIG.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    MAP.write_text(json.dumps(mp, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"เขียน {RIG}")
    print(f"  + {MAP.name} (ห้ามลบ — ใช้ตอนเขียนกลับ)")
    for r in report:
        print("  ", r)
    # ตรวจ: rig ที่เพิ่งสร้าง เขียนกลับแล้วต้องได้ไฟล์เดิมเป๊ะ
    bad = [f for f, (_new, moved) in apply_rig(quiet=True).items() if moved > EPS]
    if bad:
        raise SystemExit(f"✘ ตรวจ rig ไม่ผ่าน (เขียนกลับไม่ได้ของเดิม): {bad} — บอก Claude")
    print("  ตรวจแล้ว: เขียนกลับจาก rig ที่ยังไม่แก้ = ไฟล์เดิมทุกจุด")


# ═════════════════════════════ เขียนกลับ ═════════════════════════════

def apply_rig(quiet=False):
    """คืน {ไฟล์: (geo ใหม่ทั้งไฟล์, ขยับ/หมุนมากสุด — 0 = เหมือนเดิม)}"""
    if not RIG.exists() or not MAP.exists():
        raise SystemExit(f"✘ ไม่มี {RIG.name} / {MAP.name} — สร้างก่อน: python tools/offhand_rig.py")
    d = json.loads(RIG.read_text(encoding="utf-8"))
    mp = json.loads(MAP.read_text(encoding="utf-8"))
    groups = {g["uuid"]: g for g in d.get("groups", [])}
    elements = {e["uuid"]: e for e in d.get("elements", [])}
    parent = {}

    def walk(items, par):
        for it in items:
            if isinstance(it, dict):
                parent[it["uuid"]] = par
                walk(it.get("children", []), it["uuid"])
            else:
                parent[it] = par
    walk(d.get("outliner", []), None)

    def chain(u):
        """affine โลกของ group u (รวม group แม่ทั้งหมด)"""
        a = (np.eye(3), np.zeros(3))
        while u is not None:
            g = groups[u]
            a = compose(affine(g["origin"], g["rotation"]), a)
            u = parent.get(u)
        return a

    body = {b["name"]: b for b in geo_bones("EpicFight_body.geo.json")}

    def game_chain(name):
        a = (np.eye(3), np.zeros(3))
        while name:
            b = body[name]
            a = compose(affine(bb_pos(b.get("pivot", [0, 0, 0])), bb_rot(b.get("rotation", [0, 0, 0]))), a)
            name = b.get("parent")
        return a

    out = {}
    for w in mp["weapons"]:
        fname = w["file"]
        missing = [u for u in list(w["groups"]) + list(w["meshes"]) if u not in groups and u not in elements]
        if missing:
            raise SystemExit(f"✘ {w['label']}: group/เมชใน rig หายไป {len(missing)} ชิ้น (ห้ามลบ) — สร้าง rig ใหม่ด้วย --force")
        top_u = next(u for u, n in w["groups"].items() if n == w["top"])
        cfg = next((c for c in WEAPONS if c[0] == w["label"]), None)
        if cfg:   # ท่ามือซ้ายของ attachable ถูกแก้หลังสร้าง rig -> ที่เห็นใน rig ไม่ใช่ที่เกมจะแสดง
            names = subtree(geo_bones(fname), w["top"])
            ar, ap = offhand_anim(cfg[3], cfg[4], w["top"], names)
            if not (np.allclose(ar, w["anim_rotation"]) and np.allclose(ap, w["anim_position"])):
                raise SystemExit(f"✘ {w['label']}: ท่ามือซ้าย {cfg[4]} เปลี่ยนหลังสร้าง rig — จดตำแหน่งไว้ แล้วสร้าง rig ใหม่: "
                                 "python tools/offhand_rig.py --force")
        # จุดเชื่อม/ตัวคนถูกลากไหม -> C = (ตัวคนในเกม)^-1 · (ตัวคนใน rig)
        A_rig = chain(parent.get(top_u))
        A_game = compose(game_chain(w["locator"]), (np.eye(3), bind_offset(body, w["locator"])))   # ไฟล์ -> ในเกม
        Ri = A_game[0].T
        C = (Ri @ A_rig[0], Ri @ (A_rig[1] - A_game[1]))
        c_id = np.allclose(A_rig[0], np.eye(3), atol=1e-9) and np.allclose(A_rig[1], 0, atol=1e-7)   # ตัวคน/จุดเชื่อมใน rig ไม่ถูกลาก
        rot_id = np.allclose(C[0], np.eye(3), atol=1e-9)
        g_top = groups[top_u]
        o_s = np.array(g_top["origin"], float)
        a_rot, a_pos = np.array(w["anim_rotation"], float), np.array(bb_pos(w["anim_position"]), float)
        if rot_id:
            r_top = np.array(g_top["rotation"], float)
            d_shift = C[1] - a_pos
        else:
            r_top = np.array(euler(C[0] @ rot(g_top["rotation"])))
            d_shift = (C[0] @ o_s + C[1]) - o_s - a_pos
        geo_d = jsonc.load(str(ENT / fname))
        bones = {b["name"]: b for b in geo_d["minecraft:geometry"][0]["bones"]}
        moved = 0.0
        for u, n in w["groups"].items():
            g, b = groups[u], bones[n]
            r = np.array(g["rotation"], float) if n != w["top"] else r_top
            r_bed = bb_rot(list(r))
            if n == w["top"]:
                r_bed = [r_bed[i] - w["anim_rotation"][i] for i in range(3)]
            pv = bb_pos(list(np.array(g["origin"], float) + d_shift))
            b["pivot"] = vec(pv)
            if any(abs(x) > 1e-9 for x in r_bed) or "rotation" in b:
                b["rotation"] = vec(r_bed)
        for u, m in w["meshes"].items():
            el, b = elements[u], bones[m["bone"]]
            pm = b["poly_mesh"]
            if parent.get(u) not in w["groups"] or w["groups"][parent[u]] != m["bone"]:
                raise SystemExit(f"✘ {w['label']}: ย้ายเมช {m['bone']} ไปอยู่ group อื่น (ห้าม) — ย้ายกลับก่อน")
            if set(el["vertices"]) != set(m["vids"]):
                raise SystemExit(f"✘ {w['label']}: จุดของเมช {m['bone']} ถูกเพิ่ม/ลบ (ห้าม) — ลากได้อย่างเดียว")
            Re = rot(el.get("rotation", [0, 0, 0]))
            oe = np.array(el.get("origin", [0, 0, 0]), float)
            old = np.array(pm["positions"], float)
            new = []
            for i, vid in enumerate(m["vids"]):
                x = oe + Re @ np.array(el["vertices"][vid], float) + d_shift
                new.append(bb_pos(list(x)))
            new = np.array(new)
            moved = max(moved, float(np.abs(new - old).max()) if len(old) else 0.0)
            pm["positions"] = [vec(p) for p in new]
            if not np.allclose(Re, np.eye(3), atol=1e-12) and pm.get("normals"):
                M = np.diag([-1, 1, 1]) @ Re @ np.diag([-1, 1, 1])   # หมุนในแกนเกม
                pm["normals"] = [vec(M @ np.array(nv, float)) for nv in pm["normals"]]
        old_bones = {b["name"]: b for b in geo_bones(fname)}
        turned = 0.0
        for n in w["groups"].values():
            ob, nb = old_bones[n], bones[n]
            moved = max(moved, float(np.abs(np.array(nb["pivot"]) - np.array(ob["pivot"])).max()))
            turned = max(turned, float(np.abs(np.array(nb.get("rotation", [0, 0, 0])) - np.array(ob.get("rotation", [0, 0, 0]))).max()))
        out[fname] = (geo_d, max(moved, turned))
        if not quiet:
            tb, ob = bones[w["top"]], old_bones[w["top"]]
            print(f"  {w['label']:8} {fname}: " + ("ไม่ขยับ" if max(moved, turned) <= EPS else
                  f"pivot {ob['pivot']} -> {tb['pivot']} / rotation {ob.get('rotation', [0, 0, 0])} -> {tb.get('rotation', [0, 0, 0])}"
                  f" / ขยับมากสุด {moved:.2f} หน่วย หมุน {turned:.1f}°") + ("" if c_id else "  (หักที่ลากตัวคน/จุดเชื่อมออกแล้ว)"))
    return out


def write_back(res):
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bk = WORK / "_backup" / f"offhand-rig_{stamp}"
    done = 0
    for fname, (geo_d, moved) in res.items():
        if moved <= EPS:
            continue
        p = ENT / fname
        text = p.read_text(encoding="utf-8")
        head = []
        for line in text.splitlines():
            if line.lstrip().startswith("//"):
                head.append(line)
            else:
                break
        note = "// (7 ต.ค.~) ตำแหน่งชุดสะพายหลังจัดใน offhand-back.bbmodel -> tools/offhand_rig.py --apply --write"
        if note not in head:
            head.append(note)
        if "build_attach_geo" in "\n".join(head):
            warn = "//   ⚠ รัน build_attach_geo.py ใหม่ = ตำแหน่งกลับเป็นของเดิม -> รัน offhand_rig.py --apply --write ซ้ำ"
            if warn not in head:
                head.append(warn)
        body = bbjson.dumps(geo_d) + "\n"
        json.loads(body)
        bk.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, bk / fname)
        p.write_text("\n".join(head) + "\n" + body if head else body, encoding="utf-8")
        done += 1
        print(f"  เขียน {fname}")
    if done:
        print(f"เขียน {done} ไฟล์ / สำรอง {bk}")
        print("ต่อ: python tools/merge_into_wardrobe.py --write   (รวมเข้าตู้) / python tools/pack_mcaddon.py")
    else:
        print("ไม่มีอะไรขยับ — ไม่เขียน")


def main():
    if "--apply" in sys.argv:
        res = apply_rig()
        if "--write" in sys.argv:
            write_back(res)
        else:
            print("(ดูอย่างเดียว — ใส่ --write เพื่อเขียนลงแพ็ก)")
    else:
        build_rig()


if __name__ == "__main__":
    main()
