# -*- coding: utf-8 -*-
"""
bow_models.py — โมเดลธนู (bow + prompt/bow-fixed.bbmodel) -> geometry ของแพ็ก  (18 ต.ค. 2026)
  ผู้ใช้ส่ง Downloads/subncx_layers (1).bbmodel: "อันนี้ธนู" + "แยกส่วนกันแล้ว arrow กับ bow" + "ทำให้ตำแหน่ง sec 1 ตรงกันกับ sec2"
  -> tools/bow_mirror_fix.py ทำ bow-fixed.bbmodel (sec1 = ภาพสะท้อน sec2) แล้วไฟล์นี้อ่านตัวนั้น

  โครงในไฟล์ของผู้ใช้คงไว้ทั้งหมด (กลุ่ม = bone / origin = pivot / มุมของกลุ่มเท่าเดิม) แค่ตั้งชื่อใหม่ไม่ให้ซ้ำ:
    bow-main -> bow / main -> bow_main / main2 -> bow_riser (ด้าม + ใบมีดกลาง)
    sec1 -> bow_up (ปีกบน): bone -> bow_up_limb / bone -> bow_up_limb2 / bone(ชิ้นประดับ) -> bow_up_deco /
                            bone(ปลายปีก) -> bow_up_tip / สายตรงนี้(วงกลม) -> bow_up_string / bone(ตัวสาย) -> bow_up_cord
    sec2 -> bow_dn (ปีกล่าง): ชั้นเดียวกัน -> bow_dn_limb / _limb2 / _deco / _tip / _string / _cord
    arrow -> bow_arrow (ลูกที่พาดสาย — ลูกที่ยิงออกไปใช้เมชเดียวกัน)
  ขนาด: ไฟล์ของผู้ใช้สูง ~89 หน่วย (ตัวคน 32) -> ย่อ SCALE (0.375 = สูง ~33 px) ลายเดิม 2048 ไม่แตะ
  วางในมือ: จุดจับ (กลางด้าม) = จุดมือขวา HAND / ทิศ = bone bow_hand (ตั้งด้วยมุม — ไม่หมุนเมช มุมของผู้ใช้เลยเท่าเดิม)
  แกนธนูในไฟล์ (พิกัดเกม = Blockbench กลับแกน x): +x = ทางลูกพุ่ง (หน้า) / -x = ฝั่งสาย / +y = ปีกบน / z = หนา
"""
import base64
import io
import json
import math
from pathlib import Path

import numpy as np

import bb_weapon as bw

WORK = Path(__file__).resolve().parent.parent
SRC = WORK / "bow + prompt" / "bow-fixed.bbmodel"
SCALE = 0.375         # สูง ~33 px (ตัวคน 32) — (18 ต.ค. ค่ำ) ผู้ใช้ขยายใน rig ~2 เท่า แล้วเลือก "กลาง ๆ 1.5 เท่า" (เดิม 0.25)
HAND = np.array([-6.0, 13.0, -1.0])     # จุดมือขวา (พิกัดเกม) — ผู้ใช้ย้ายใน rig จาก [-6, 14, 1] (pivot bone3 ของตระกูลคาตานะ)

TOP = {"arrow": "bow_arrow", "bow-main": "bow", "main": "bow_main", "main2": "bow_riser"}
WING = {"sec1": "bow_up", "sec2": "bow_dn"}


def _load():
    d = json.loads(SRC.read_text(encoding="utf-8"))
    G = {g["uuid"]: g for g in d["groups"]}
    E = {e["uuid"]: e for e in d["elements"]}
    return d, G, E


def texture():
    from PIL import Image
    d, _G, _E = _load()
    t = d["textures"][0]
    return Image.open(io.BytesIO(base64.b64decode(t["source"].split(",", 1)[1]))).convert("RGBA"), t


def _has_elements(n):
    """กลุ่มว่าง (ไม่มีชิ้นงานทั้งกิ่ง) ไม่นับเป็น bone — ผู้ใช้เพิ่มกลุ่มว่างใน bbmodel ได้"""
    return any(isinstance(c, str) or _has_elements(c) for c in n.get("children", []))


def _role_names(node, G, prefix):
    """ชื่อ bone ในปีก (sec1/sec2) ตามตำแหน่งในโครง: limb / limb2 / deco / tip / string / cord"""
    out = {}

    def walk(n, depth):
        kids = [c for c in n.get("children", []) if isinstance(c, dict) and _has_elements(c)]
        for c in kids:
            sub = [x for x in c.get("children", []) if isinstance(x, dict) and _has_elements(x)]
            if depth == 1:
                role = "limb"
            elif depth == 2:
                role = "limb2"
            elif depth == 3:
                role = "tip" if sub else "deco"
            elif depth == 4:
                role = "string"          # กลุ่ม "สายตรงนี้": วงกลม (cylinder) ที่ปลายปีก — pivot ปลายปีก
            elif depth == 5:
                role = "cord"            # (19 ต.ค.) ตัวสาย (cuboid) แยกเป็นกลุ่มลูก หมุน/ยืดเองได้ ผู้ใช้: "ต้องแยกสายกับวงกลม ทั้งสองข้าง"
            else:
                raise SystemExit(f"✘ bow-fixed.bbmodel: โครงปีก {prefix} ลึกเกินที่รู้จัก")
            name = f"{prefix}_{role}"
            if name in out.values():
                raise SystemExit(f"✘ bow-fixed.bbmodel: ชื่อซ้ำ {name} — โครงปีกเปลี่ยนไป ดูไฟล์ก่อน")
            out[c["uuid"]] = name
            walk(c, depth + 1)
    walk(node, 1)
    return out


def bones_raw():
    """โครงธนูในพิกัดเกม (ยังไม่ย่อ/ย้าย): [{name, parent, pivot, rotation, mesh(Mesh|None)}] แม่มาก่อนลูก + ลาย"""
    d, G, E = _load()
    res = d["resolution"]
    rw, rh = float(res["width"]), float(res["height"])
    names = {}

    def name_tree(nodes):
        for n in nodes:
            if not isinstance(n, dict):
                continue
            gname = G[n["uuid"]]["name"]
            if gname in TOP:
                names[n["uuid"]] = TOP[gname]
                name_tree(n.get("children", []))
            elif gname in WING:
                names[n["uuid"]] = WING[gname]
                names.update(_role_names(n, G, WING[gname]))
            else:
                raise SystemExit(f"✘ bow-fixed.bbmodel: กลุ่ม {gname} ไม่รู้จัก")
    name_tree(d["outliner"])
    out = []

    def mesh_of(e):
        """element mesh -> Mesh (พิกัดเกม ในกรอบของกลุ่ม = ก่อนหมุนกลุ่ม)"""
        O = e.get("origin", [0, 0, 0])
        M = bw.rot_matrix(*(e.get("rotation") or [0, 0, 0]))
        W = {vid: [O[i] + bw._ap(M, v)[i] for i in range(3)] for vid, v in e["vertices"].items()}
        m = bw.Mesh()
        for f in e["faces"].values():
            vs = list(f.get("vertices", []))
            if len(vs) < 3 or f.get("texture") is None:
                continue
            if len(vs) == 4:
                vs = bw._quad_order(vs, W)
            m.add_face([([-W[v][0], W[v][1], W[v][2]], (f["uv"][v][0] / rw, 1 - f["uv"][v][1] / rh)) for v in vs])
        return m

    def walk(nodes, parent):
        for n in nodes:
            if not isinstance(n, dict) or not _has_elements(n):
                continue
            g = G[n["uuid"]]
            o, r = g.get("origin", [0, 0, 0]), g.get("rotation") or [0, 0, 0]
            meshes = [mesh_of(E[c]) for c in n.get("children", []) if isinstance(c, str) and E[c].get("visibility", True) is not False]
            m = None
            for mm in meshes:
                if m is None:
                    m = mm
                else:
                    for f in mm.faces:
                        m.add_face([(mm.positions[pi], mm.uvs[ui]) for pi, ui in f])
            out.append({"name": names[n["uuid"]], "parent": parent, "pivot": [-o[0], o[1], o[2]],
                        "rotation": [-r[0] + 0.0, -r[1] + 0.0, r[2] + 0.0], "mesh": m})
            walk(n.get("children", []), names[n["uuid"]])
    walk(d["outliner"], None)
    return out


# จุดจับ (พิกัดเกม ก่อนย่อ): กลางด้ามระหว่างโคนปีกบน/ล่าง (ชิ้นแรกของ sec1/sec2 อยู่ x -7..+2.5) ความสูงกลาง y 61
#   (ใบมีดกลาง bow_riser ยื่นไปข้างหน้าถึง x +10 / ช่องระหว่างใบ y 59.5..62.5 = ทางลูกธนู)
GRIP = np.array([-3.0, 61.0, 0.0])
NOCK_Y = 61.0


def grip_point(bones):
    return GRIP.copy()


def string_x(bones):
    """แนวสายตอนพัก (x, z — พิกัดเกม ก่อนย่อ)"""
    keep = ("bow_up_string", "bow_dn_string", "bow_up_cord", "bow_dn_cord")    # (19 ต.ค.) ตัวสายแยกเป็น _cord แล้ว
    m = rest_world([dict(b, mesh=(b["mesh"] if b["name"] in keep else None)) for b in bones])
    P = np.array(m.positions, float)
    near = P[np.abs(P[:, 1] - NOCK_Y) < 3]
    return float(near[:, 0].mean()), float(near[:, 2].mean())


def placed(bones, scale=SCALE, at=HAND):
    """ย่อรอบจุดจับแล้วย้ายจุดจับไปที่ at (มุมของกลุ่มคงเดิม)"""
    G = grip_point(bones)

    def tf(p):
        return [round(float(x), 5) + 0.0 for x in (np.asarray(p, float) - G) * scale + at]
    out = []
    for b in bones:
        nb = dict(b, pivot=tf(b["pivot"]))
        if b["mesh"] is not None:
            nb["mesh"] = b["mesh"].transformed(tf)
        out.append(nb)
    return out, G


def arrow_split(bones):
    """แยกลูกธนู (bow_arrow) ออกจากตัวธนู"""
    return [b for b in bones if b["name"] != "bow_arrow"], next(b for b in bones if b["name"] == "bow_arrow")


def rest_world(bones):
    """เมชทั้งคันในท่าพัก (ใส่มุมของกลุ่มทุกชั้นแล้ว) — ไว้ทำไอคอน / ตอนเก็บหลัง / รูปตรวจ
    มุมของ bone (ค่าแบบ Bedrock) -> หมุนในพิกัดเกม: แปลงกลับเป็นแกน Blockbench แล้วใช้สูตรของ bbmodel (Rx·Ry·Rz)"""
    by = {b["name"]: b for b in bones}

    def chain(n):
        c = []
        while n:
            c.append(by[n])
            n = by[n]["parent"]
        return c

    m = bw.Mesh()
    for b in bones:
        if b["mesh"] is None:
            continue
        ch = chain(b["name"])

        def fn(p, ch=ch):
            q = [-p[0], p[1], p[2]]                       # -> แกน Blockbench
            for g in ch:                                  # ในสุดก่อน
                r = g["rotation"]
                o = [-g["pivot"][0], g["pivot"][1], g["pivot"][2]]
                if any(abs(x) > 1e-9 for x in r):
                    M = bw.rot_matrix(-r[0], -r[1], r[2])  # ค่า Bedrock -> ค่า Blockbench
                    v = bw._ap(M, [q[i] - o[i] for i in range(3)])
                    q = [v[i] + o[i] for i in range(3)]
            return [-q[0], q[1], q[2]]
        mm = b["mesh"].transformed(fn)
        for f in mm.faces:
            m.add_face([(mm.positions[pi], mm.uvs[ui]) for pi, ui in f])
    return m


RIG = WORK / "EpicFight - YKatana - Scythe" / "bow-model.bbmodel"
SRC_TEX = 2048          # ลายธนูต้นฉบับ (attachables/bow.png) — rig วางลายนี้ไว้ครึ่งขวาของ atlas (u 128..256 / v 0..128 ของ rig)


def _rig_find(d, name):
    G = {g["uuid"]: g for g in d["groups"]}

    def walk(nodes, par):
        for n in nodes:
            if isinstance(n, dict):
                if G[n["uuid"]]["name"] == name:
                    return n, par
                r = walk(n.get("children", []), n)
                if r:
                    return r
        return None
    return G, walk(d["outliner"], None)


def rig_uv_space(e, d):
    """'src' = uv ของลายต้นฉบับ 2048 (ผู้ใช้วางเมชจากไฟล์ต้นฉบับ) / 'atlas' = uv ของ atlas ใน rig (ครึ่งขวา)"""
    us = [uv[0] for f in e["faces"].values() for uv in f.get("uv", {}).values()]
    vs = [uv[1] for f in e["faces"].values() for uv in f.get("uv", {}).values()]
    return "src" if max(us) > d["resolution"]["width"] or max(vs) > d["resolution"]["height"] else "atlas"


def rig_arrow(bones=None):
    """(19 ต.ค. ดึก) ลูกที่พาดสายจาก rig ของผู้ใช้ (bow-model.bbmodel กลุ่ม bow_arrow) -> {pivot, rotation, mesh} พิกัดเกม (ก่อนย่อ = ย่อแล้ว)
    ผู้ใช้: "ปรับ uv ลูกธนูให้หน่อย ผมไปเปลี่ยนอันให้ ก็ทำโมเดลตรงก้านให้ยาวขึ้น" — ใน rig ผู้ใช้เลื่อนลูกถอย 8 px (ก้นลูกถึงคางตอนง้างสุด)
      + ก้านยาวขึ้น (18.4 -> 21.6 px) + เมชวางจากไฟล์ต้นฉบับ (uv ลาย 2048)
    rig เลื่อนธนูทั้งคัน x -1 (Blockbench) ไว้ -> หักออกด้วยระยะของกลุ่ม bow_riser (rig - เกม) / ไม่มี rig หรือไม่มีเมช = None"""
    if not RIG.exists():
        return None
    d = json.loads(RIG.read_text(encoding="utf-8"))
    G, hit = _rig_find(d, "bow_arrow")
    if not hit:
        return None
    node, _par = hit
    E = {e["uuid"]: e for e in d["elements"]}
    meshes = [E[c] for c in node.get("children", []) if isinstance(c, str) and E.get(c, {}).get("type") == "mesh"]
    if len(meshes) != 1:
        return None
    e = meshes[0]
    g = G[node["uuid"]]
    bones = bones or placed(bones_raw())[0]
    riser = next(b for b in bones if b["name"] == "bow_riser")["pivot"]
    _G, rh = _rig_find(d, "bow_riser")
    ro = np.array(G[rh[0]["uuid"]]["origin"], float)
    delta = ro - np.array([-riser[0], riser[1], riser[2]], float)        # rig - เกม (แกน Blockbench)
    space = rig_uv_space(e, d)
    rw, rh_ = d["resolution"]["width"], d["resolution"]["height"]
    half = rw / 2

    def uv(u, v):
        if space == "src":
            return u / SRC_TEX, 1 - v / SRC_TEX
        return (u - half) / half, 1 - v / rh_

    O = e.get("origin", [0, 0, 0])
    M = bw.rot_matrix(*(e.get("rotation") or [0, 0, 0]))
    W = {vid: [O[i] + bw._ap(M, v)[i] - float(delta[i]) for i in range(3)] for vid, v in e["vertices"].items()}
    m = bw.Mesh()
    for f in e["faces"].values():
        vs = list(f.get("vertices", []))
        if len(vs) < 3 or f.get("texture") is None:
            continue
        if len(vs) == 4:
            vs = bw._quad_order(vs, W)
        m.add_face([([-W[v][0], W[v][1], W[v][2]], uv(*f["uv"][v])) for v in vs])
    o = np.array(g["origin"], float) - delta
    r = g.get("rotation") or [0, 0, 0]
    return {"pivot": [round(-float(o[0]), 5) + 0.0, round(float(o[1]), 5) + 0.0, round(float(o[2]), 5) + 0.0],
            "rotation": [-r[0] + 0.0, -r[1] + 0.0, r[2] + 0.0], "mesh": m, "uv_space": space, "delta": delta.tolist()}


def poly_bone(b, extra=None):
    out = {"name": b["name"], "pivot": [round(x, 5) + 0.0 for x in b["pivot"]]}
    if b.get("parent"):
        out["parent"] = b["parent"]
    if any(abs(x) > 1e-9 for x in b["rotation"]):
        out["rotation"] = [round(x, 5) + 0.0 for x in b["rotation"]]
    if extra:
        out.update(extra)
    if b.get("mesh") is not None:
        out["poly_mesh"] = b["mesh"].to_poly_mesh()
    return out
