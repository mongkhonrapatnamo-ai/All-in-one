# -*- coding: utf-8 -*-
"""
weapons5_models.py — ตำแหน่งเมชอาวุธชุด 8 ต.ค. (5 ชิ้น) ในมือ / ตอนเก็บ (มือซ้าย) / ไอคอน  (8 ต.ค. 2026)
  ผู้ใช้: "อัน 1 ดาบ เอาอนิเมชั่นเหมือนเคียว / อัน 2 กีต้า เอาอนิเมชั่นขวาน / อัน 3 ดาบ ใช้อนิเมชั่น katana ชุดแรก /
          อัน 4 โล่ ... กางโล่กันได้ใช้โล่ตีได้ / อัน 5 หอกที่ไว้แทง เอาอนิเมชั่นของหอก" + "โล่อยู่มือขวา แต่เวลาใส่มือซ้ายจะเป็นการเก็บโล่"
  ต้นทาง (อ่านอย่างเดียว): weapons5 + prompt/1..5 (สำเนาจาก Downloads\\New folder (2) — zip แตกไว้แล้ว)

  วิธีวาง (ไม่ต้องคำนวณมุม bone — ทำในพิกัด "ก่อนหมุน bone" ของไฟล์ที่ใช้ร่วมกับอาวุธต้นแบบ):
    ตระกูลคาตานะ (bone3 rot [90,0,-90] pivot [-6,14,1] -> bone): แกนยาว +y = ทิศใบ (ท่ายืนชี้ไปข้างหน้า) / x = แนวกว้างของใบ / z = หนา
      ท่ายืนในเกม: +y -> หน้า / -x -> ลง / +z -> ด้านนอกแขนขวา (ตรวจด้วย pose_preview.pose_vals)
    ขวาน (mb_hand_r rot [90,0,0] pivot [-5.4,14,0]): หัวขวาน -y / ใบยื่น -z / หนา x
    จุดจับ = pivot ของ bone มือ / สัดส่วนจุดจับเทียบอาวุธต้นแบบ (หอก 27% จากโคน / ขวาน 37% จากโคน)
  ตอนเก็บ: เมชในมือเลื่อน (ไม่หมุน) ให้ศูนย์กลางตรงกับอาวุธต้นแบบตอนเก็บ (แบบ yume_models.scythe_meshes)
    ของยาว = mb_spear_attach (สะพายหลัง) / กีตาร์ = mb_axe_attach / ดาบ Gothic = mb_ykatana_back (เหน็บเอวซ้าย — docx "เก็บไว้ข้างลำตัว")
    โล่ = แปะกลางหลัง หน้าโล่หันหลัง (binding 'offhand-back': พิกัดไฟล์ = ในเกม + 12 แกน y)
"""
import io
import math
from pathlib import Path

import numpy as np

import bb_weapon as bw
import jsonc
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)

WORK = Path(__file__).resolve().parent.parent
PACK = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
MODELS = PACK / "RP" / "models" / "entity"
SRC = WORK / "weapons5 + prompt"

HAND_PIVOT = [-6.0, 14.0, 1.0]          # bone3 / bone ของตระกูลคาตานะ
AXE_PIVOT = [-5.4, 14.0, 0.0]           # mb_hand_r ของขวาน

SOURCES = {
    "reigirisu": {"geo": SRC / "1/Reigirisu/RP/models/entity/reigirisu.geo.json",
                  "tex": SRC / "1/Reigirisu/RP/textures/attachables/reigirisu.png",
                  "icon": SRC / "1/Reigirisu/RP/textures/items/reigirisu.png"},
    "guitar": {"bb": SRC / "2/drive-download-20261008T150015Z-1-001/Guitasyckle-1.bbmodel"},
    "gothic": {"bb": SRC / "3/drive-download-20261008T143612Z-1-001/Gothic sword ⚔️.bbmodel", "skip_cubes": True},
    "shield": {"bb": SRC / "4/drive-download-20261008T143312Z-1-001/heycwhd.bbmodel"},
    "lance": {"bb": SRC / "5/หอกครับ.bbmodel"},
}


def source_mesh(key):
    """เมชต้นทาง (พิกัดเกม) + ลาย (PIL)"""
    from PIL import Image
    s = SOURCES[key]
    if "geo" in s:
        m, _g = bw.load_geometry_bone(s["geo"])
        m.texture = Image.open(s["tex"]).convert("RGBA")
        return m
    m, info = bw.load_bbmodel(s["bb"], skip_cubes=s.get("skip_cubes", False))
    if m.texture is None:
        raise SystemExit(f"✘ {s['bb'].name}: ไม่มีลายในไฟล์")
    return m


def _axes(P):
    c = P - P.mean(0)
    w, v = np.linalg.eigh(c.T @ c)
    return v[:, 2], v[:, 1], v[:, 0]


def _rigid(P, grip, frm, to, target):
    """จุด P: แกน frm (3 แกนตั้งฉาก ต้นทาง) -> to (ปลายทาง) หมุนรอบ grip แล้วย้าย grip ไป target"""
    A = np.array(frm, float).T            # คอลัมน์ = แกนต้นทาง
    B = np.array(to, float).T
    R = B @ A.T
    if np.linalg.det(R) < 0:              # กันกระจก: กลับแกนที่สาม
        B[:, 2] *= -1
        R = B @ A.T
    return (np.asarray(P, float) - grip) @ R.T + np.asarray(target, float), R


def _profile_guard(P, a1, a2, bins=40):
    """ดาบ: ความกว้าง (แกน a2) ตามแนวยาว a1 -> ตำแหน่งกระบัง (กว้างสุดฝั่งด้าม) / ปลายด้าม / ปลายใบ (ค่า t ตามแกน a1)"""
    t = P @ a1
    s = P @ a2
    lo, hi = t.min(), t.max()
    edges = np.linspace(lo, hi, bins + 1)
    width = np.zeros(bins)
    for i in range(bins):
        sel = (t >= edges[i]) & (t <= edges[i + 1])
        if sel.any():
            width[i] = np.ptp(s[sel])
    i = int(width.argmax())
    mid = (edges[i] + edges[i + 1]) / 2
    # กระบังอยู่ใกล้ปลายไหน = ฝั่งนั้นคือด้าม
    if mid - lo < hi - mid:
        return mid, lo, hi           # (กระบัง, ปลายด้าม, ปลายใบ)
    return mid, hi, lo


def hand_mesh(key):
    """เมชในมือ (พิกัดไฟล์ก่อนหมุน bone) -> (Mesh, รายละเอียดไว้รายงาน)"""
    m = source_mesh(key)
    P = np.array(m.positions, float)
    if key == "reigirisu":
        # ไฟล์ต้นทาง bone rot [90,0,-90] pivot [0,16,0] = แบบเดียวกับ bone3 -> เลื่อนอย่างเดียว
        d = np.array(HAND_PIVOT) - np.array([0.0, 16.0, 0.0])
        Q = P + d
        note = f"เลื่อน {d.tolist()} (โครงเดียวกับต้นทาง)"
    elif key == "lance":
        lo, hi = P[:, 1].min(), P[:, 1].max()
        grip = np.array([0.0, lo + 0.27 * (hi - lo), 0.0])      # หอก Dark Spear จับที่ 27% จากโคน
        Q = P - grip + np.array(HAND_PIVOT)
        note = f"ยาว {hi - lo:.1f} จับที่ {grip[1]:.1f} (27% จากโคน)"
    elif key == "gothic":
        a1, a2, a3 = _axes(P)
        g, butt, tip = _profile_guard(P, a1, a2)
        if tip < butt:
            a1 = -a1
            g, butt, tip = -g, -butt, -tip
        grip_t = (g + butt) / 2
        cen = P.mean(0)
        grip = cen + a1 * (grip_t - cen @ a1)
        Q, _R = _rigid(P, grip, [a1, a2, a3], [[0, 1, 0], [1, 0, 0], [0, 0, 1]], HAND_PIVOT)
        note = f"ใบ {tip - g:.1f} ด้าม {g - butt:.1f} จับกลางด้าม"
    elif key == "guitar":
        a1, a2, a3 = _axes(P)
        t = P @ a1
        # +a1 = ทางหัวกีตาร์ (headstock) / ตัวกีตาร์ + ใบเคียว = ฝั่งตรงข้าม (หัวอาวุธแบบหัวขวาน)
        cen = P.mean(0)
        far = P[np.argmax(np.abs(P @ a2 - cen @ a2))]
        if (far - cen) @ a1 > 0:          # ฝั่งที่ใบยื่นออกมาไกลสุด = ฝั่งหัวอาวุธ
            a1 = -a1
            t = -t
        head_dir = -a1                     # ไปทางตัวกีตาร์
        s = (P - cen) @ a2
        blade = a2 if s.max() > -s.min() else -a2
        top = t.max()                      # ปลายหัวกีตาร์ (ด้ามจับ)
        L = t.max() - t.min()
        grip = cen + a1 * (top - 0.45 * L - cen @ a1)            # (ขวานจับที่ 37% จากโคน — กีตาร์ยาวกว่า ใบเคียวจมดินตอนยืน -> 45%)
        Q, _R = _rigid(P, grip, [head_dir, blade, np.cross(head_dir, blade)],
                       [[0, -1, 0], [0, 0, -1], np.cross([0, -1, 0], [0, 0, -1])], AXE_PIVOT)
        note = f"ยาว {L:.1f} จับที่ 45% จากหัวกีตาร์"
    elif key == "shield":
        lo, hi = P.min(0), P.max(0)
        grip = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2]])      # กลางด้านหลังโล่ (ด้ามจับ)
        # ต้นทาง: สูง +y / กว้าง x / หน้าโล่ -z -> มือขวา: บน +x / กว้าง +y / หน้าโล่ +z (ด้านนอกแขน) ห่างแกนแขน 2.2
        Q, _R = _rigid(P, grip, [[0, 1, 0], [1, 0, 0], [0, 0, -1]], [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
                       np.array(HAND_PIVOT) + np.array([0, 0, 2.2]))
        note = f"สูง {hi[1] - lo[1]:.1f} กว้าง {hi[0] - lo[0]:.1f} ด้ามกลางหลังโล่"
    else:
        raise KeyError(key)
    out = m.transformed(lambda p, _it=iter(Q.tolist()): next(_it))
    return out, note


def back_mesh(key, hand):
    """เมชตอนเก็บ (มือซ้าย) + bone ของ attachable -> (Mesh, bone dict ไม่มี poly_mesh)"""
    P = np.array(hand.positions, float)
    if key in ("reigirisu", "lance", "guitar", "gothic"):
        src, bname = {"reigirisu": ("mb_spear_attach", "spear-offhand"), "lance": ("mb_spear_attach", "spear-offhand"),
                      "guitar": ("mb_axe_attach", "axe-offhand"), "gothic": ("mb_ykatana_back", "katana-offhand-2")}[key]
        g = jsonc.load(str(MODELS / f"{src}.geo.json"))["minecraft:geometry"][0]
        by = {b["name"]: b for b in g["bones"]}
        tb = by[bname]
        tc = np.array(tb["poly_mesh"]["positions"], float).mean(0)
        d = tc - P.mean(0)
        mesh = hand.transformed(lambda p: [p[0] + d[0], p[1] + d[1], p[2] + d[2]])
        bones = []
        if key == "gothic":            # โครงสองชั้นแบบ mb_ykatana_back (ท่า katana-t-off-hand ขยับ bone ชื่อเดียวกัน)
            body = by["katana-offhand-body"]
            bones.append({k: v for k, v in body.items() if k != "poly_mesh"})
            bones.append({k: v for k, v in tb.items() if k != "poly_mesh"})
        else:
            bones.append({k: v for k, v in tb.items() if k != "poly_mesh"})
        return mesh, bones
    if key == "shield":
        # ในมือ: บน +x / กว้าง +y / หน้าโล่ +z -> บนหลัง: บน +y / กว้าง x (กลับซ้ายขวา) / หน้าโล่ +z (หันไปข้างหลัง)
        grip = np.array(HAND_PIVOT) + np.array([0, 0, 2.2])
        Q, _R = _rigid(P, grip, [[1, 0, 0], [0, 1, 0], [0, 0, 1]], [[0, 1, 0], [-1, 0, 0], [0, 0, 1]],
                       [0.0, 18.0 + 12.0, 2.3])
        mesh = hand.transformed(lambda p, _it=iter(Q.tolist()): next(_it))
        return mesh, [{"name": "shield-offhand", "pivot": [0, 30, 2.3], "binding": "'offhand-back'"}]
    raise KeyError(key)


def render_icon_png(key, mesh, size=64, rot=(0, 0, -45)):
    """ไอคอน 64x64 จากโมเดล (geo_render ของโปรแกรมตู้) — ดาบ/หอกเฉียง 45° เต็มกรอบ + ขอบสว่าง"""
    import json
    import sys
    import tempfile
    from PIL import Image, ImageFilter
    sys.path.insert(0, r"E:\Auto Clothes\Auto Clothes - V2\tools")
    import geo_render as gr
    tex = mesh.texture
    geo = {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.icon", "texture_width": tex.width, "texture_height": tex.height},
        "bones": [{"name": "b", "pivot": [0, 0, 0], "rotation": list(rot), "poly_mesh": mesh.to_poly_mesh()}]}]}
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "icon.geo.json"
        p.write_text(json.dumps(geo), encoding="utf-8")
        art = gr.render_icon(gr.load_model(str(p)), tex, size=256, yaw=0.0, pitch=0.0)
    bbox = art.getbbox()
    if bbox:
        art = art.crop(bbox)
    k = (size - 6) / max(art.size)
    art = art.resize((max(1, round(art.width * k)), max(1, round(art.height * k))), Image.LANCZOS)
    icon = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    icon.paste(art, ((size - art.width) // 2, (size - art.height) // 2), art)
    a = icon.getchannel("A").point(lambda v: 255 if v > 40 else 0)
    ring = a.filter(ImageFilter.MaxFilter(3))
    edge = Image.new("RGBA", icon.size, (235, 225, 255, 255))
    out = Image.new("RGBA", icon.size, (0, 0, 0, 0))
    out.paste(edge, (0, 0), ring)
    out.alpha_composite(icon)
    return out


def icon_mesh(key):
    """เมชสำหรับไอคอน: แกนยาวตั้งขึ้น (+y) ในระนาบภาพ"""
    m = source_mesh(key)
    P = np.array(m.positions, float)
    if key == "shield":
        return m, (0, 0, 0)
    a1, a2, a3 = _axes(P)
    if key == "reigirisu":                   # ต้นทางแกนยาว +y อยู่แล้ว (เมชก่อนหมุน bone)
        a1 = np.array([0, 1, 0.0]) if a1[1] >= 0 else np.array([0, -1, 0.0])
    cen = P.mean(0)
    # แกนยาว -> +y / แกนกว้าง -> x / หนา -> z (หันหน้ากว้างเข้ากล้อง)
    Q, _R = _rigid(P, cen, [a1, a2, a3], [[0, 1, 0], [1, 0, 0], [0, 0, 1]], [0, 0, 0])
    return m.transformed(lambda p, _it=iter(Q.tolist()): next(_it)), (0, 0, -45)
