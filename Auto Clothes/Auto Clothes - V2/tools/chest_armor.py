# -*- coding: utf-8 -*-
"""
chest_armor.py — เกราะนูนตามอก อัตโนมัติ  (8 ต.ค. 2026)
=====================================================================================================
ผู้ใช้: "ตรงเกราะทำให้มันนูนตามอกได้ไหม ทำให้หน่อยแบบอัตโนมัติ เวลามีอีกอย่างอื่นแล้วระบุอันนั้นเป็นอก ก็จะไปอยู่หมวดหมู่อก
         แล้วก็เวลาใส่เกราะ เกราะก็จะมีนูนคุมอกไว้ จะได้ไม่เห็นมันทะลุ"

ปัญหา: โมเดลอกยื่นออกจากตัว ~4 px แต่เกราะอกของเกมเป็นกล่องแบน (พองจากตัว 1 px) -> อกทะลุเกราะ
ทำ: ทุกชุดที่เป็น "อก" ได้ "เปลือกเกราะ" อัตโนมัติตอน build
  - ชุดที่เป็นอก = อยู่ในหมวดชื่อ อก / หน้าอก / Chest  หรือโมเดลเป็นอก (geometry.mb_chest* / geometry.wd_chest* / ชื่อมี chest)
                   หรือทะเบียนโมเดล/ชุดตั้ง "chest": true — ตั้ง "armor": false = ไม่ทำเปลือก
  - เปลือก = ผิวชั้นนอกสุดของอก (ตัดชั้นในที่อยู่ข้างในชั้นอื่นทิ้ง) ดันออกตามทิศผิว ARMOR_PAD px
             ลาย = ฉายภาพจากด้านหน้าลงช่วงลำตัวของลายเกราะ (textures/models/armor/<ชนิด>_1 ผัง 64x32 ตัว = (20,20) 8x12)
             สองหน้า (กันหน้าหาย) / โครง bone เดียวกับชุดอก (ขยับตามตัวเหมือนกัน)
  - วาดเฉพาะตอนใส่ชุดอกนั้น + ใส่เกราะอกของเกม (เลือกลายตามชนิดที่ใส่: หนัง/โซ่/เหล็ก/ทอง/เพชร/เนเธอไรต์/ทองแดง)
  - เกราะหนังใช้ลายหนังไม่ย้อมสี (ยังไม่ตามสีย้อม) / เกราะจากแอดออนอื่นไม่มีเปลือก (ไม่รู้ลาย)
(8 ต.ค. รอบ 2) ผู้ใช้: "ลดขนาดของอกหน่อย แบบเหมือนเปลี่ยน texture ตามชุดเกราะ อกจะได้ไม่ใหญ่เกินไป"
  - เดิมเปลือกห่อนอกอกจริง (ดันออก 0.75) -> ใส่เกราะแล้วอกดูใหญ่กว่าตอนไม่ใส่
  - ตอนนี้: ใส่เกราะ = ซ่อนอกจริง (hide_suffix ต่อท้ายเงื่อนไข render controller ของชุดอก) แล้ววาดเปลือกที่นูน ARMOR_SCALE
    ของอกจริง (วัดจากผิวตัว) แทน — เหมือนสลับเป็นอกอีกขนาดตามเกราะ / ตั้งต่อชุดได้ "armor_scale": 0.6 (ชุด หรือทะเบียนโมเดล)
  - (รอบ 3) 0.75 "เล็กเกินไป ไม่ตรงกับขนาดจริง" -> 1.0 = ผิวเกราะทับผิวอกจริงพอดี (ไม่ดันออก / ไม่ย่อ)
(8 ต.ค. รอบ 4) ผู้ใช้ (ยืนยันในเกมว่าได้แล้ว — backup V2\\_backup_WORKING_chest_100_*): เหลือ 2 อย่าง
  - หนัง "ใส่แล้วไม่เหมือนเกราะหนัง": leather_1 เป็นลายเทา เกมย้อมสีตอนวาด -> material ย้อมสี (DYE_MAT แบบ armor_leather ของเกม)
    + "color" = q.armor_color_slot(1, ช่องสี) (สีที่ย้อมจริง / ไม่ย้อม = น้ำตาลหนัง — แบบเกราะม้า vanilla)
  - โซ่ "เห็นข้างในแล้วโปร่งใส ไม่เห็นอกนูน ๆ ข้างใน": ลายตาข่าย -> ไม่ซ่อนอกจริง + เปลือกแบบครอบนอกอก (COVER_PAD, ตรวจไม่ให้อกโผล่)
    geometry.wd_ac{k}_{i} (Clothes: <alias>_ac) — มองทะลุตาข่ายเห็นอก
"""
import copy
import re

ARMOR_PAD = 0.75          # (เลิกใช้กับเปลือกแล้ว — เหลือให้ _shell_mesh/_shell_cube เดิม)
ARMOR_SCALE = 1.0         # ใส่เกราะแล้วอกนูนกี่ส่วนของอกจริง (1.0 = เท่าอกจริงพอดี — ผู้ใช้: 0.75 "เล็กเกินไป ไม่ตรงกับขนาดจริง")
BODY_Z = -2.0             # ผิวหน้าลำตัว (ความนูนวัดจากตรงนี้)
TORSO_CENTER = (0.0, 18.0, 0.0)
ARMORS = [   # (ชื่อ alias, ไอเทม, ลาย)
    ("netherite", "minecraft:netherite_chestplate", "textures/models/armor/netherite_1"),
    ("diamond", "minecraft:diamond_chestplate", "textures/models/armor/diamond_1"),
    ("iron", "minecraft:iron_chestplate", "textures/models/armor/iron_1"),
    ("gold", "minecraft:golden_chestplate", "textures/models/armor/gold_1"),
    ("chain", "minecraft:chainmail_chestplate", "textures/models/armor/chain_1"),
    ("copper", "minecraft:copper_chestplate", "textures/models/armor/copper_1"),
    ("leather", "minecraft:leather_chestplate", "textures/models/armor/leather_1"),
]
TEX_ALIAS = "wd_armor_{m}"
NONE_GEO = "geometry.wd_a_none"
NONE_ALIAS = "wd_a_none"
CHEST_CAT_WORDS = ("หน้าอก", "อก", "chest")
SEE_THROUGH = ("chain",)  # ลายโปร่ง (ตาข่าย) -> ไม่ซ่อนอกจริง + เปลือกครอบนอกอก
COVER_PAD = 0.3           # px เปลือกครอบนอกผิวอก (เกราะโปร่ง) — พอไม่ให้ผิวทับกันกระพริบ
COVER_SIDE = 1.0          # px เปลือกครอบยื่นเลยข้างเกราะได้ (อกกว้างถึงขอบเกราะ ลาดลงไม่ทัน = อกโผล่ข้าง)
COVER_V_MIN = 23.0        # แถวบนสุดของลายที่ใช้ (ลายโซ่แถว 20-22 = คอเสื้อทึบ ไม่มีรู -> ใช้แค่แถวตาข่าย 23-28)
COVER_V_OFF = 3.0         # เลื่อนลายลง 3 แถว = ส่วนนูนของอก (y 18-24) ได้ตาข่ายครบ 6 แถว ไม่ใช่แถวเดียวซ้ำเป็นเส้น
DYED = ("leather",)       # ลายเทา เกมย้อมสีตอนวาด
DYE_MAT_ALIAS = "wd_armor_dye"
DYE_MAT = "entity_alphatest_change_color"     # = armor_leather ของเกม (USE_COLOR_MASK)
LEATHER_RGB = (0.627, 0.396, 0.251)           # #A06540 สีหนังไม่ย้อม (กันพลาดถ้าเกมคืนสี 0)


def worn_expr(only=None, exclude=()):
    """ใส่เกราะอกของเกมอยู่ (ชนิดที่มีลายให้) — only / exclude = ชื่อชนิด (chain, leather …)"""
    items = ", ".join(f"'{i}'" for a, i, _t in ARMORS if (only is None or a in only) and a not in exclude)
    return f"q.is_item_name_any('slot.armor.chest', 0, {items})"


def solid_expr():
    """ใส่เกราะทึบ (ซ่อนอกจริงได้)"""
    return worn_expr(exclude=SEE_THROUGH)


def see_through_expr():
    return worn_expr(only=SEE_THROUGH)


def material_expr(default="Material.default"):
    return f"({worn_expr(only=DYED)} ? Material.{DYE_MAT_ALIAS} : {default})"


def color_json():
    """สีย้อม (ใช้กับ DYE_MAT เท่านั้น — material อื่นไม่อ่านค่านี้) แบบเกราะม้าของเกม: q.armor_color_slot(ช่องอก 1, สี)"""
    ch = [f"q.armor_color_slot(1, {c})" for c in range(3)]
    ok = f"({ch[0]} + {ch[1]} + {ch[2]} > 0.0)"
    return {"r": f"{ok} ? {ch[0]} : {LEATHER_RGB[0]}", "g": f"{ok} ? {ch[1]} : {LEATHER_RGB[1]}",
            "b": f"{ok} ? {ch[2]} : {LEATHER_RGB[2]}", "a": "1.0"}


def cover_alias(alias):
    """alias เปลือกแบบครอบ (เกราะโปร่ง): wd_a2_1 -> wd_ac2_1 / Clothes: x_a -> x_ac"""
    if alias.startswith("wd_a") and not alias.startswith("wd_ac"):
        return "wd_ac" + alias[len("wd_a"):]
    return alias + "c"


def texture_expr(alias=TEX_ALIAS):
    """ลายตามชนิดเกราะที่ใส่ (ternary — แพ็ก Epic Fight ห้ามใช้ arrays ใน render controller)"""
    expr = f"Texture.{alias.format(m=ARMORS[-1][0])}"
    for m, item, _t in reversed(ARMORS[:-1]):
        expr = f"(q.is_item_name_any('slot.armor.chest', 0, '{item}') ? Texture.{alias.format(m=m)} : {expr})"
    return expr


def texture_aliases(alias=TEX_ALIAS):
    return {alias.format(m=m): tex for m, _i, tex in ARMORS}


def _norm_name(s):
    s = re.sub(r"§.", "", str(s or ""))
    return re.sub(r"[^0-9A-Za-zก-๙]", "", s).lower()


def is_chest_category(cat):
    n = _norm_name(cat.get("name"))
    return any(n == w or n.startswith(w) for w in CHEST_CAT_WORDS) and not n.startswith("ออก")


def is_chest_option(cat, opt, entry=None):
    """ชุดนี้เป็นอกไหม (ตั้ง "armor": false ที่ชุด/ทะเบียน = ไม่ทำเปลือก / "chest": true = ใช่)"""
    entry = entry or {}
    if opt.get("armor") is False or entry.get("armor") is False:
        return False
    if opt.get("chest") or entry.get("chest"):
        return True
    if is_chest_category(cat):
        return True
    m = str(opt.get("model") or "").lower()
    return m.startswith("geometry.mb_chest") or m.startswith("geometry.wd_chest") or "chest" in m


# ═════════════════════════════ เปลือกเกราะ ═════════════════════════════

def _sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _unit(a):
    n = (a[0] ** 2 + a[1] ** 2 + a[2] ** 2) ** 0.5
    return [a[0] / n, a[1] / n, a[2] / n] if n > 1e-9 else [0.0, 0.0, -1.0]


def _bbox(b):
    pts = []
    pm = b.get("poly_mesh")
    if pm:
        pts += [list(map(float, p)) for p in pm.get("positions", [])]
    for c in b.get("cubes", []) or []:
        o, s, inf = c.get("origin", [0, 0, 0]), c.get("size", [0, 0, 0]), float(c.get("inflate", 0))
        pts.append([o[0] - inf, o[1] - inf, o[2] - inf])
        pts.append([o[0] + s[0] + inf, o[1] + s[1] + inf, o[2] + s[2] + inf])
    if not pts:
        return None
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]


def _inside(a, b, tol=0.05):
    return all(a[0][i] >= b[0][i] - tol and a[1][i] <= b[1][i] + tol for i in range(3))


def _armor_uv_px(x, y, v_min=22.0, v_off=0.0):
    """ฉายจากด้านหน้า: ลำตัวด้านหน้าของลายเกราะ (20,20) 8x12 — x -4 (ขวาของตัว) = u 20 / y 24 = v 20"""
    u = min(27.9, max(20.1, 24.0 + x))      # อยู่ในช่วงหน้าอกของลาย (ข้างลำตัวในลายมีช่องโปร่ง = มองทะลุ)
    v = min(28.9, max(v_min, 44.0 + v_off - y))      # แถว 20-21 = ช่องคอตัว V / 29-31 = ท้องโปร่ง (เกราะสั้นกว่าลำตัว) -> ไม่ใช้ = เปลือกทึบทั้งแผ่น
    return u, v


def _shell_mesh(pm, pad):
    P = [list(map(float, p)) for p in pm["positions"]]
    polys = []
    for poly in pm["polys"]:
        idx = []
        for v in poly:
            pi = v[0] if isinstance(v, (list, tuple)) else v
            if pi not in idx:
                idx.append(pi)
        if len(idx) >= 3:
            polys.append(idx)
    vn = [[0.0, 0.0, 0.0] for _ in P]
    c = TORSO_CENTER
    for idx in polys:
        a, b, d = P[idx[0]], P[idx[1]], P[idx[2]]
        n = _unit(_cross(_sub(b, a), _sub(d, a)))
        mid = [sum(P[i][k] for i in idx) / len(idx) for k in range(3)]
        if _dot(n, _sub(mid, c)) < 0:
            n = [-n[0], -n[1], -n[2]]
        for i in idx:
            vn[i] = [vn[i][k] + n[k] for k in range(3)]
    vn = [_unit(n) for n in vn]
    pos = [[round(P[i][k] + vn[i][k] * pad, 4) for k in range(3)] for i in range(len(P))]
    uvs = []
    for p in pos:
        u, v = _armor_uv_px(p[0], p[1])
        uvs.append([round(u / 64.0, 5), round(1.0 - v / 32.0, 5)])
    out_polys = []
    for idx in polys:
        q = idx + [idx[-1]] * (4 - len(idx)) if len(idx) < 4 else idx[:4]
        if len(idx) > 4:     # หน้าเกิน 4 จุด -> แตกเป็นพัด
            for j in range(1, len(idx) - 1):
                t = [idx[0], idx[j], idx[j + 1], idx[j + 1]]
                out_polys.append([[i, i, i] for i in t])
                out_polys.append([[i, i, i] for i in [t[0], t[2], t[1], t[1]]])
            continue
        out_polys.append([[i, i, i] for i in q])
        r = [q[0], q[3], q[2], q[1]] if q[3] != q[2] else [q[0], q[2], q[1], q[1]]
        out_polys.append([[i, i, i] for i in r])                        # หน้ากลับ = เห็นสองด้าน
    return {"normalized_uvs": True, "positions": pos, "normals": [[round(x, 4) for x in n] for n in vn],
            "uvs": uvs, "polys": out_polys}


def _shell_cube(c, pad):
    """cube: พองออก pad + uv ทีละหน้าบนผังลำตัวของลายเกราะ (หน้า 20-28 / หลัง 32-40 / ข้าง 16-20, 28-32 / บน-ล่าง v 16-20)"""
    c = copy.deepcopy(c)
    c["inflate"] = round(float(c.get("inflate", 0)) + pad, 4)
    o, s = c.get("origin", [0, 0, 0]), c.get("size", [0, 0, 0])
    u0, vt = _armor_uv_px(o[0], o[1] + s[1])
    u1, vb = _armor_uv_px(o[0] + s[0], o[1])
    w, h = max(0.5, u1 - u0), max(0.5, vb - vt)
    d = max(0.5, min(4.0, float(s[2])))

    def face(u, v, fw, fh):
        return {"uv": [round(u, 3), round(v, 3)], "uv_size": [round(fw, 3), round(fh, 3)]}
    c["uv"] = {"north": face(u0, vt, w, h), "south": face(32 + (28 - u1), vt, w, h),
               "east": face(28, vt, d, h), "west": face(16, vt, d, h),
               "up": face(u0, 16, w, d), "down": face(u0 + 8, 16, w, d)}
    c.pop("mirror", None)
    return c


GRID = 0.5            # ระยะห่างจุดของเปลือก (px)
PLATE_Z = -2.9        # หลังผิวหน้าเกราะอกของเกม (-3.0) นิดหน่อย = ส่วนที่ไม่นูนซ่อนอยู่ในเกราะ ไม่วาดทับกัน
PLATE_HALF_W = 5.0    # เกราะอกของเกมกว้าง x -5..5 (ลำตัว 8 + พอง 1 ทั้งสองข้าง)


def _rot_bb(r):
    """มุมแบบ Bedrock -> เมทริกซ์ในแกนเกม (Blockbench ZYX + กลับแกน x)"""
    import math
    rx, ry, rz = (math.radians(v) for v in (-r[0], -r[1], r[2]))
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    Ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    Rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]

    def mul(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    M = mul(Rz, mul(Ry, Rx))
    F = [[-1, 0, 0], [0, 1, 0], [0, 0, 1]]
    return mul(F, mul(M, F))


def _world_tris(bones, shape_names):
    """สามเหลี่ยมของชิ้นอกทุกชั้น ในพิกัดโมเดลท่ายืน (ผ่าน pivot/rotation ของ bone ทุกชั้น)"""
    import numpy as np
    by = {b["name"]: b for b in bones}

    def to_world(name, P):
        b = by.get(name)
        while b is not None:
            r = b.get("rotation")
            if r and any(abs(x) > 1e-9 for x in r):
                pv = np.array(b.get("pivot", [0, 0, 0]), float)
                P = (P - pv) @ np.array(_rot_bb(r)).T + pv
            b = by.get(b.get("parent"))
        return P
    tris = []
    for n in shape_names:
        b = by[n]
        pm = b.get("poly_mesh")
        if pm:
            P = to_world(n, np.array(pm["positions"], float))
            for poly in pm["polys"]:
                idx = []
                for v in poly:
                    pi = v[0] if isinstance(v, (list, tuple)) else v
                    if pi not in idx:
                        idx.append(pi)
                for j in range(1, len(idx) - 1):
                    tris.append(P[[idx[0], idx[j], idx[j + 1]]])
        for c in b.get("cubes", []) or []:
            o, s, inf = c.get("origin", [0, 0, 0]), c.get("size", [0, 0, 0]), float(c.get("inflate", 0))
            x0, y0, z0 = o[0] - inf, o[1] - inf, o[2] - inf
            x1, y1, z1 = o[0] + s[0] + inf, o[1] + s[1] + inf, o[2] + s[2] + inf
            corners = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
            if c.get("rotation"):
                pv = np.array(c.get("pivot", [0, 0, 0]), float)
                corners = (corners - pv) @ np.array(_rot_bb(c["rotation"])).T + pv
            corners = to_world(n, corners)
            for f in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
                q = corners[list(f)]
                tris += [q[[0, 1, 2]], q[[0, 2, 3]]]
    return np.array(tris) if tris else None


def _front_depth(T, xs, ys):
    """ยิงเส้นขนานแกน z จากด้านหน้า (z ลบ) -> z ที่ยื่นออกมาที่สุดของผิวอกทุกชั้น ต่อจุดตาราง (ไม่โดน = nan)"""
    import numpy as np
    X, Y = np.meshgrid(xs, ys)
    px, py = X.ravel(), Y.ravel()
    out = np.full(px.shape, np.nan)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    # พิกัดแบริเซนตริกบนระนาบ xy ของแต่ละสามเหลี่ยม
    d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    ok = np.abs(d) > 1e-9
    a, b, c, d = a[ok], b[ok], c[ok], d[ok]
    for k in range(0, len(px), 256):
        qx, qy = px[k:k + 256, None], py[k:k + 256, None]
        l1 = ((b[:, 1] - c[:, 1]) * (qx - c[:, 0]) + (c[:, 0] - b[:, 0]) * (qy - c[:, 1])) / d
        l2 = ((c[:, 1] - a[:, 1]) * (qx - c[:, 0]) + (a[:, 0] - c[:, 0]) * (qy - c[:, 1])) / d
        l3 = 1 - l1 - l2
        inside = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        z = l1 * a[:, 2] + l2 * b[:, 2] + l3 * c[:, 2]
        z = np.where(inside, z, np.inf)
        zmin = z.min(axis=1)
        out[k:k + 256] = np.where(np.isfinite(zmin), zmin, np.nan)
    return out.reshape(X.shape)


def armor_scale_of(opt=None, entry=None):
    """ความนูนของเกราะ (ส่วนของอกจริง) — "armor_scale" ที่ชุด > ทะเบียนโมเดล > ARMOR_SCALE"""
    for src in (opt or {}, entry or {}):
        v = src.get("armor_scale")
        if isinstance(v, (int, float)) and 0.1 <= float(v) <= 1.5:
            return float(v)
    return ARMOR_SCALE


def make_shell(block, new_id, scale=None, skeleton_names=(), cover_pad=None):
    """geometry เปลือกเกราะ: ผิวอก "จากด้านหน้า" (ทุกชั้นรวมกัน) แล้วย่อความนูนเหลือ scale ส่วน (วัดจากผิวตัว)
    อกจริงถูกซ่อนตอนใส่เกราะ (hide_suffix) -> เปลือกเล็กกว่าอกได้ ไม่ทะลุ
    cover_pad = แบบครอบ (เกราะโปร่ง — อกจริงไม่ถูกซ่อน): ดันออกนอกผิวอก cover_pad + ขยายขอบจนไม่มีจุดอกโผล่ (ตรวจเอง)
    ส่วนที่ไม่นูนพ้นเกราะ = อยู่หลังผิวเกราะของเกม (PLATE_Z) ไม่ทับกัน / แขวนบน bone โครงตัวเดียวกับชุดอก
    คืน None ถ้าไม่มีอะไรนูนพ้นเกราะ"""
    scale = ARMOR_SCALE if scale is None else float(scale)
    import numpy as np
    bones = copy.deepcopy(block.get("bones", []))
    by = {b["name"]: b for b in bones}
    shapes = [b["name"] for b in bones if b["name"] not in skeleton_names and (b.get("poly_mesh") or b.get("cubes"))]
    if not shapes:
        return None
    T = _world_tris(bones, shapes)
    if T is None or not len(T):
        return None
    lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
    m = 2.5               # ขอบตารางกว้างกว่าที่ขยายได้สูงสุด (4 ช่อง = 2 px) -> ขอบนอกสุดแนบเกราะเสมอ = มีผนังข้างปิด
    xs = np.arange(np.floor((lo[0] - m) / GRID) * GRID, hi[0] + m + 1e-6, GRID)
    ys = np.arange(np.floor((lo[1] - m) / GRID) * GRID, min(hi[1] + m, 25.0) + 1e-6, GRID)   # บนสุดถึงขอบบนเกราะ (y 25)
    Z = _front_depth(T, xs, ys)
    side = np.abs(xs)[None, :]                        # เกราะอกของเกมกว้าง x -5..5 -> เลยข้างเกราะ = แนบเกราะ

    def smooth(g):
        pad_s = np.pad(g, 1, mode="edge")
        return sum(pad_s[1 + dy:1 + dy + g.shape[0], 1 + dx:1 + dx + g.shape[1]]
                   for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.0

    lim = PLATE_HALF_W - 0.1 if cover_pad is None else PLATE_HALF_W + COVER_SIDE   # (โซ่: อกกว้างถึงขอบเกราะ ต้องยื่นเลยได้)

    def finish(g):
        g = np.where(side > lim, PLATE_Z, np.minimum(g, PLATE_Z))   # (ไม่งั้นขอบหยักยื่นพ้นข้างเกราะ)
        g[0, :] = g[-1, :] = PLATE_Z             # ขอบนอกสุดแนบเกราะ (ปิดข้าง/บน/ล่าง ไม่มีช่องให้มองเข้าไปใต้เปลือก)
        g[:, 0] = g[:, -1] = PLATE_Z
        return g

    if cover_pad is None:
        # ย่อความนูน: z ใหม่ = ผิวตัว + (z อก - ผิวตัว) * scale / ไม่โดนอก หรือไม่นูนพ้นเกราะ = แนบเกราะ (PLATE_Z)
        base = np.where(np.isnan(Z), PLATE_Z, np.minimum(BODY_Z + (Z - BODY_Z) * scale, PLATE_Z))
        shell = smooth(smooth(base))                  # เนียน 2 รอบ = ขอบลาดลงหาเกราะ ไม่เป็นหน้าผา
        # (รอบ 3) ห้ามเล็กกว่าผิวอก (ที่ย่อแล้ว) — ผู้ใช้: "เล็กเกินไป ไม่ตรงกับขนาดจริง" / ความเนียนแค่เติมขอบลาดออกนอกนิดเดียว
        shell = finish(np.minimum(shell, base))
        make_shell.last_leak = 0                     # อกจริงถูกซ่อนตอนวาดเปลือก -> ไม่มีอะไรทะลุ (ไม่ต้องตรวจ)
    else:
        # (รอบ 4) แบบครอบ — เกราะโปร่ง อกจริงยังวาดอยู่ข้างใน -> เปลือกต้องอยู่นอกผิวอกทุกจุด (แบบรอบแรก แต่ดันออกน้อยกว่า)
        base = np.where(np.isnan(Z), PLATE_Z, np.minimum(Z - float(cover_pad), PLATE_Z))
        probe = np.concatenate([T.reshape(-1, 3), (T[:, 0] + T[:, 1]) / 2, (T[:, 1] + T[:, 2]) / 2,
                                (T[:, 2] + T[:, 0]) / 2, T.mean(axis=1)])
        probe = probe[(probe[:, 2] < PLATE_Z - 0.1) & (np.abs(probe[:, 0]) < lim)]

        def grow(g, r):
            """ค่าที่ยื่นที่สุดในรัศมี r ช่อง = ขอบเปลือกเริ่มลาดนอกขอบอก (ส่วนโค้งใต้/ข้างอกไม่โผล่พ้นเส้นลาด)"""
            if r <= 0:
                return g
            pd = np.pad(g, r, mode="edge")
            return np.min([pd[r + dy:r + dy + g.shape[0], r + dx:r + dx + g.shape[1]]
                           for dy in range(-r, r + 1) for dx in range(-r, r + 1)], axis=0)

        def surface_z(g, x, y):
            """z ของเปลือก (bilinear ใกล้เคียงที่วาดจริง) ที่จุด x,y"""
            fx = np.clip((x - xs[0]) / GRID, 0, len(xs) - 1.001)
            fy = np.clip((y - ys[0]) / GRID, 0, len(ys) - 1.001)
            ix, iy = fx.astype(int), fy.astype(int)
            tx, ty = fx - ix, fy - iy
            return ((g[iy, ix] * (1 - tx) + g[iy, ix + 1] * tx) * (1 - ty)
                    + (g[iy + 1, ix] * (1 - tx) + g[iy + 1, ix + 1] * tx) * ty)

        leak = np.zeros(0, bool)
        for r in (0, 1, 2, 3, 4):
            g = grow(base, r)
            shell = finish(np.minimum(smooth(g), g))     # เนียนขึ้น แต่ห้ามบางกว่าเดิม
            leak = probe[:, 2] < surface_z(shell, probe[:, 0], probe[:, 1]) - 0.02 if len(probe) else np.zeros(0, bool)
            if not leak.any():
                break
        make_shell.last_leak = int(leak.sum())
        make_shell.last_leak_pts = probe[leak] if len(probe) else probe     # (ไว้ดูว่าโผล่ตรงไหน)
    if not (shell < PLATE_Z - 0.05).any():
        return None
    # bone ที่ชุดอกแขวนอยู่ (โครงตัว)
    def anchor(n):
        b = by.get(n)
        while b is not None and b["name"] not in skeleton_names:
            b = by.get(b.get("parent"))
        return b["name"] if b is not None else None
    anchors = [anchor(n) for n in shapes]
    parent = max(set(a for a in anchors if a), key=anchors.count) if any(anchors) else None
    ny, nx = shell.shape
    pos, uvs, polys = [], [], []
    for iy in range(ny):
        for ix in range(nx):
            x, y, z = float(xs[ix]), float(ys[iy]), float(shell[iy, ix])
            pos.append([round(x, 4), round(y, 4), round(z, 4)])
            u, v = (_armor_uv_px(x, y) if cover_pad is None else _armor_uv_px(x, y, COVER_V_MIN, COVER_V_OFF))
            uvs.append([round(u / 64.0, 5), round(1.0 - v / 32.0, 5)])
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            a, b, c, d = iy * nx + ix, iy * nx + ix + 1, (iy + 1) * nx + ix + 1, (iy + 1) * nx + ix
            if all(shell[j // nx, j % nx] >= PLATE_Z - 1e-6 for j in (a, b, c, d)):
                continue                                    # ทั้งช่องอยู่หลังเกราะ ไม่ต้องวาด
            polys.append([[a, 0, a], [b, 0, b], [c, 0, c], [d, 0, d]])
            polys.append([[a, 0, a], [d, 0, d], [c, 0, c], [b, 0, b]])     # สองหน้า
    keep = [b for b in bones if b["name"] in skeleton_names]
    pb = by.get(parent) if parent else None
    sb = {"name": "wd_armor_shell", "pivot": list(pb.get("pivot", [0, 0, 0])) if pb else [0, 24, 0],
          "poly_mesh": {"normalized_uvs": True, "positions": pos, "normals": [[0, 0, -1]], "uvs": uvs, "polys": polys}}
    if parent:
        sb["parent"] = parent
    desc = dict(block.get("description", {}))
    desc.update({"identifier": new_id, "texture_width": 64, "texture_height": 32})
    return {"description": desc, "bones": keep + [sb]}


def none_block():
    return {"description": {"identifier": NONE_GEO, "texture_width": 64, "texture_height": 32,
                            "visible_bounds_width": 1, "visible_bounds_height": 1, "visible_bounds_offset": [0, 0, 0]},
            "bones": [{"name": "wd_a_none", "pivot": [0, 0, 0]}]}


# ═════════════════════════════ แพ็ก Epic Fight (โหมดแอดออนเดียว): แก้ entity แบบแทรกบรรทัด ═════════════════════════════

ARMOR_RC_FILE = "render_controllers/mb_wardrobe_armor.rc.json"
ARMOR_GEO_FILE = "models/entity/wardrobe_armor.geo.json"
_LINE_RE = re.compile(r'^[ \t]*"(wd_armor_[a-z]+|wd_a_none|wd_ac?\d+_\d+)"\s*:\s*"[^"]*"\s*,?[ \t]*\r?\n', re.M)
_RC_RE = re.compile(r'[ \t]*\{\s*"controller\.render\.mb_wd_armor_\d+"\s*:\s*"[^"]*"\s*\}\s*,?[ \t]*\r?\n')


def rc_condition(k):
    return (f"!variable.is_first_person && !variable.map_face_icon && (variable.mb_wd_{k} ?? 0.0) > 0.0 && {worn_expr()}")


HIDE_MARK = " && !(q.is_item_name_any('slot.armor.chest'"     # ต้นท่อนที่ hide_suffix ต่อท้าย (ไว้ล้างของเก่า)


def index_test(var, idx):
    """molang: var เป็นเลขหนึ่งใน idx (เลขติดกันรวมเป็นช่วง)"""
    idx = sorted(set(int(i) for i in idx))
    runs, parts = [], []
    for i in idx:
        if runs and i == runs[-1][1] + 1:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    for a, b in runs:
        parts.append(f"{var} == {a}" if a == b else f"({var} >= {a} && {var} <= {b})")
    return " || ".join(parts) if parts else "false"


def hide_suffix(var, idx):
    """(8 ต.ค. รอบ 2) ต่อท้ายเงื่อนไข render controller ของชุดอก: ใส่เกราะ + ใส่ชุดอกที่มีเปลือก -> ไม่วาดอกจริง (เปลือกวาดแทน)
    (รอบ 4) เฉพาะเกราะทึบ — เกราะโปร่ง (โซ่) ยังวาดอกจริง ให้มองทะลุตาข่ายเห็นอก"""
    s = f" && !({solid_expr()} && ({index_test(var, idx)}))"
    assert s.startswith(HIDE_MARK)
    return s


_WD_RC_COND_RE = re.compile(r'("controller\.render\.mb_wd_(\d+)"\s*:\s*")([^"]*)"')


def set_hide_conditions(text, hide):
    """player.entity.json (ข้อความ): ล้าง hide_suffix เก่าของทุก mb_wd_K แล้วเติมใหม่ให้ช่องใน hide = {k: {เลขชุดที่มีเปลือก}}"""
    def rep(m):
        k, val = int(m.group(2)), m.group(3)
        cut = val.find(HIDE_MARK)
        if cut >= 0:
            val = val[:cut]
        if hide.get(k):
            val += hide_suffix(f"(variable.mb_wd_{k} ?? 0.0)", hide[k])
        return m.group(1) + val + '"'
    return _WD_RC_COND_RE.sub(rep, text)


def patch_entity(text, geo_aliases, slots, hide=None):
    """player.entity.json (ข้อความ): ลบของเก่า แล้วเติม texture ลายเกราะ / geometry เปลือก / render controller ช่องที่มีอก
    geo_aliases = {alias: geometry id}  slots = [k ...] ช่องที่มีชุดอก  hide = {k: {i ...}} ชุดอกที่ซ่อนตอนใส่เกราะ"""
    t = _LINE_RE.sub("", text)
    t = _RC_RE.sub("", t)
    t = set_hide_conditions(t, hide or {})

    def insert_after_last(t, pattern, lines):
        ms = list(re.finditer(pattern, t, re.M))
        if not ms:
            raise ValueError(f"หาแนวแทรกไม่เจอ: {pattern}")
        m = ms[-1]
        # (24 ต.ค. 2026) ท้ายบรรทัดที่ match "เริ่ม" — เดิมใช้ m.end() แต่ \s*,? กินขึ้นบรรทัดใหม่ได้ถ้าบรรทัดสุดท้ายของก้อนไม่มีจุลภาค
        #   (ขยายช่องเป็น 96 แล้ว wd_c3_32 อยู่ท้ายก้อน "geometry") -> แทรกหลัง "}," = ชื่อโมเดลเกราะหลุดนอกก้อน ตัวผู้เล่นหายทั้งตัว
        line_end = t.index("\n", m.start()) + 1
        indent = re.match(r"[ \t]*", t[m.start():]).group(0)
        cur = t[m.start():line_end]
        if not cur.rstrip().endswith(","):
            t = t[:m.start()] + cur.rstrip() + ",\n" + t[line_end:]
            line_end = m.start() + len(cur.rstrip()) + 2
            add = ",\n".join(indent + x for x in lines) + "\n"
        else:
            add = "".join(indent + x + ",\n" for x in lines)
        return t[:line_end] + add + t[line_end:]

    if slots:
        # (รอบ 4) material ย้อมสี (เกราะหนัง) — ต่อท้าย "{" ของ "materials"
        ms = list(re.finditer(r'^([ \t]*)"materials"\s*:\s*\{[ \t]*\r?\n', t, re.M))
        if not ms:
            raise ValueError('หา "materials" ใน player.entity.json ไม่เจอ')
        m = ms[0]
        t = t[:m.end()] + f'{m.group(1)}  "{DYE_MAT_ALIAS}": "{DYE_MAT}",\n' + t[m.end():]
        tex = [f'"{a}": "{p}"' for a, p in texture_aliases().items()]
        t = insert_after_last(t, r'^[ \t]*"wd_c\d+_\d+"\s*:\s*"textures/[^"]*"\s*,?', tex)
        geo = [f'"{a}": "{g}"' for a, g in geo_aliases.items()]
        t = insert_after_last(t, r'^[ \t]*"wd_c\d+_\d+"\s*:\s*"geometry\.[^"]*"\s*,?', geo)
        ms = list(re.finditer(r'[ \t]*\{\s*"controller\.render\.mb_wd_\d+"\s*:\s*"[^"]*"\s*\}', t))
        if not ms:
            raise ValueError("หา render controller mb_wd_K ใน player.entity.json ไม่เจอ")
        m = ms[-1]
        indent = re.match(r"[ \t]*", m.group(0)).group(0)
        after = t[m.end():]
        comma = after.lstrip().startswith(",")
        entries = [indent + "{\n" + indent + f'  "controller.render.mb_wd_armor_{k}": "{rc_condition(k)}"\n' + indent + "}"
                   for k in slots]
        if comma:
            j = m.end() + after.index(",") + 1
            t = t[:j] + "\n" + ",\n".join(entries) + "," + t[j:]
        else:
            t = t[:m.end()] + ",\n" + ",\n".join(entries) + t[m.end():]
    t = re.sub(r",(\s*[\]\}])", r"\1", t)      # จุลภาคค้างท้ายลิสต์ (ถ้าลบของเก่าที่อยู่ท้าย)
    return t


def rc_json(slot_options, var_fmt="v.mb_wd_{k}", covers=None):
    """render controller เปลือกเกราะ (ternary) — slot_options = {k: (n ช่อง, {i: alias เปลือก})}
    covers = {k: {i: alias เปลือกแบบครอบ}} (เกราะโปร่ง) / หนัง = material ย้อมสี + color"""
    from companion_mode import _tern
    covers = covers or {}
    rcs = {}
    for k, (n, shells) in slot_options.items():
        var = var_fmt.format(k=k)
        cov = covers.get(k, {})

        def leaf(i, s=shells, c=cov):
            if i not in s:
                return f"Geometry.{NONE_ALIAS}"
            if i in c:
                return f"({see_through_expr()} ? Geometry.{c[i]} : Geometry.{s[i]})"
            return f"Geometry.{s[i]}"
        geo = _tern(var, 0, n, leaf)
        rcs[f"controller.render.mb_wd_armor_{k}"] = {"geometry": geo, "materials": [{"*": material_expr()}],
                                                     "textures": [texture_expr()], "color": color_json(),
                                                     "is_hurt_color": {}}
    return rcs
