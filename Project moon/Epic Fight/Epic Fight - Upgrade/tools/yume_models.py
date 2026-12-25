# -*- coding: utf-8 -*-
"""
yume_models.py — โมเดลอาวุธ 2 ชิ้นของ Yume Shirokane สำหรับ Epic Fight  (4 ต.ค. 2026)
=====================================================================================
ใช้ร่วมกันโดย build_yume.py (ลงแพ็ก) และ build_yume_rigs.py (rig Blockbench) — ตำแหน่งเมชชุดเดียวกันทุกที่

  คาตานะ Yume (mb:yume_katana)  ต้นทาง: yume + prompt/nolin_kdz - Converted.bbmodel (zip ที่ผู้ใช้ส่ง 4 ต.ค.)
    ผู้ใช้: "ใน zip มันเป็น katana อีกอัน ก็ใช้อนิเมชั่นอันเดียวกันได้ [กับคาตานะเดิม Onimaru] แต่คนละโมเดล ขนาดอันเดียวกันเลย"
    -> วางทับตำแหน่งคาตานะเดิมใน geometry.mb_player_sword:  ใบ+กระบัง+ด้าม (group bone2 ของต้นทาง) -> bone (มือขวา)
                                                               ฝัก (group bone ของต้นทาง)            -> bone2 (มือซ้าย)
       ต้นทางเป็นดาบในฝัก ปลายชี้ลง (-y) ใบแบนระนาบ y-z / คาตานะเดิมปลายชี้ขึ้น (+y) ใบแบนระนาบ x-y
       -> หมุน (x, y, z) -> (z, -y, x)  (หมุนจริง ไม่สะท้อน — ลายไม่กลับด้าน) + ย่อเท่ากันทุกแกนให้ "ยาวเท่าคาตานะเดิม"
          ใบ: โคนด้าม/ปลายตรงคาตานะเดิม (7.84 / 50.82) / ฝัก: ปากฝักตรงปากฝักเดิม (ฝั่งมือซ้าย) ย่อด้วยตัวคูณเดียวกับใบ
    มือซ้าย (สะพาย): geometry.mb_ykatana_back = โครงเดียวกับ geometry.mb_katana_back (bone ชื่อเดิม -> ใช้ท่า katana-t-off-hand ได้)
       ตำแหน่งเมช = ย้ายด้วยการเลื่อน/หมุนแบบเดียวกับที่ mb_katana_back ย้ายเมชคาตานะเดิม (Kabsch จากจุดคู่กัน)

  เคียว Yume Shirokane (mb:yume_shirokane)  ต้นทาง: E:\\Project moon\\Addon general\\Yume Shirokane\\m_mamoji.bbmodel (อ่านอย่างเดียว)
    group bone (binding rightArm = ในมือ) / bone2 (binding body = บนหลัง) เมชเดียวกัน
    -> ในมือ: แขวนใต้ bone3 แบบคาตานะ (geometry.mb_player_scythe) ให้ "ตำแหน่งเทียบมือ" เท่าในแอดออนต้นทางตอนยืนเฉย
       q = R(bone3)^T · R(bone ต้นทาง) · (p − pivot ต้นทาง) + pivot bone3   (ท่ายืนเฉยของ Epic Fight = ท่ายืนเฉยของ vanilla)
    -> บนหลัง (มือซ้าย): geometry.mb_scythe_attach วางแบบหอก mb_spear_attach (ตำแหน่งที่ผู้ใช้ปรับเองในเกมแล้ว 2 ต.ค.)
       bone pivot/rotation เดียวกับหอก + ศูนย์กลางเมชตรงศูนย์กลางเมชหอก
"""
import copy
import json
import math
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc  # noqa: E402
import export_rig_geo  # noqa: E402

WORK = Path(__file__).resolve().parent.parent
RP = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe") / "RP"
PROMPT = WORK / "yume + prompt"
KATANA_BB = PROMPT / "nolin_kdz - Converted.bbmodel"
YUME = Path(r"E:\Project moon\Addon general\Yume Shirokane")
SCYTHE_BB = YUME / "m_mamoji.bbmodel"
SCYTHE_TEX = YUME / "RP/textures/attachables/m_mamoji.png"
SCYTHE_ICON = YUME / "RP/textures/items/m_mamoji.png"

SWORD_GEO = RP / "models/entity/EpicFight_sword.geo.json"
KATANA_BACK_GEO = RP / "models/entity/mb_katana_back.geo.json"
SPEAR_ATTACH_GEO = RP / "models/entity/mb_spear_attach.geo.json"


# ───────────────────────────── คณิต ─────────────────────────────

def mat_rot(rx, ry, rz):
    """หมุนแบบ bone ของ Bedrock (เครื่องหมาย/ลำดับเดียวกับ geo_render ของโปรแกรมตู้ = ตรงกับในเกม): Rz·Ry·Rx, x/y กลับเครื่องหมาย"""
    ax, ay, az = math.radians(-rx), math.radians(-ry), math.radians(rz)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    return ((cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx),
            (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx),
            (-sy, cy * sx, cy * cx))


def mul(m, p):
    return [sum(m[i][k] * p[k] for k in range(3)) for i in range(3)]


def transpose(m):
    return tuple(tuple(m[j][i] for j in range(3)) for i in range(3))


def mmul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def box(P):
    return [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]


def kabsch(A, B):
    """การหมุน R + เลื่อน t ที่ R·a + t ≈ b (จุดคู่กันตามลำดับ) — numpy svd"""
    import numpy as np
    A = np.array(A, float)
    B = np.array(B, float)
    ca, cb = A.mean(0), B.mean(0)
    H = (A - ca).T @ (B - cb)
    U, _S, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    D = np.diag([1, 1, d])
    R = Vt.T @ D @ U.T
    t = cb - R @ ca
    err = float(np.abs((A @ R.T + t) - B).max())
    return R.tolist(), t.tolist(), err


def rigid_fit(A, B, iters=40, scale=False):
    """หมุน+เลื่อน (+ย่อขยายเท่ากันถ้า scale) ที่ทำให้ชุดจุด A ทับชุดจุด B (ลำดับจุดไม่ต้องตรงกัน — ICP จุดใกล้สุด)
    เริ่มจากการหมุนตามแกน 24 แบบ (ไม่สะท้อน) แล้วเลือกที่คลาดน้อยสุด -> (R, t, คลาดมากสุด)"""
    import itertools
    import numpy as np
    A = np.array(A, float)
    B = np.array(B, float)
    best = None
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            R0 = np.zeros((3, 3))
            for i, (j, sg) in enumerate(zip(perm, signs)):
                R0[i, j] = sg
            if np.linalg.det(R0) < 0:
                continue
            R, t = R0, B.mean(0) - R0 @ A.mean(0)
            for _ in range(iters):
                X = A @ R.T + t
                d2 = ((X[:, None, :] - B[None, :, :]) ** 2).sum(-1)
                nb = B[d2.argmin(1)]
                ca, cb = A.mean(0), nb.mean(0)
                U, S, Vt = np.linalg.svd((A - ca).T @ (nb - cb))
                D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
                R = Vt.T @ D @ U.T
                if scale:                                   # Umeyama: ย่อ/ขยายเท่ากันทุกแกนด้วย
                    R = R * (np.trace(np.diag(S) @ D) / ((A - ca) ** 2).sum())
                t = cb - R @ ca
            X = A @ R.T + t
            d2 = ((X[:, None, :] - B[None, :, :]) ** 2).sum(-1)
            err_ab = float(np.sqrt(d2.min(1)).max())      # ทุกจุดของ A มีจุด B ใกล้ ๆ
            err_ba = float(np.sqrt(d2.min(0)).max())      # และกลับกัน (กันกรณีทับแค่บางส่วน)
            err = max(err_ab, err_ba)
            if best is None or err < best[2]:
                best = (R.tolist(), t.tolist(), err)
    return best


def r5(x):
    return round(x + 0.0, 5) + 0.0


def map_mesh(pm, fn, normal_rot=None):
    """poly_mesh ใหม่: positions ผ่าน fn / normals หมุนตาม normal_rot (ถ้ามี) / uv + polys เหมือนเดิม"""
    out = copy.deepcopy(pm)
    out["positions"] = [[r5(v) for v in fn(p)] for p in pm["positions"]]
    if normal_rot is not None and "normals" in pm:
        out["normals"] = []
        for n in pm["normals"]:
            m = mul(normal_rot, n)
            ln = math.sqrt(sum(x * x for x in m)) or 1.0
            out["normals"].append([r5(x / ln) for x in m])
    return out


def double_sided(pm):
    """poly_mesh สองหน้า: ทุก poly มีคู่ลำดับจุดกลับด้าน + normal กลับ (เกมตัดหน้าหลังทิ้ง — หน้าที่หันผิดทางจะหาย)
    มีคู่กลับด้านครบแล้ว (รันซ้ำ) = คืนเดิม"""
    out = copy.deepcopy(pm)
    polys = out["polys"]
    keys = {tuple((v[0], v[2]) for v in pl) for pl in polys}          # (จุด, uv) — normal ของคู่กลับด้านเป็นตัวใหม่
    if polys and all(tuple((v[0], v[2]) for v in reversed(pl)) in keys for pl in polys):
        return out
    normals = out.get("normals") or []
    base = len(normals)
    out["normals"] = normals + [[-x for x in n] for n in normals]
    out["polys"] = polys + [[[p, n + base, u] for p, n, u in reversed(pl)] for pl in polys]
    return out


def bb_bones(bb_path):
    """.bbmodel -> bone ของ Bedrock (สูตรเดียวกับ Blockbench export — export_rig_geo.py ตรวจกับไฟล์จริงแล้ว)"""
    fd, tmp = tempfile.mkstemp(suffix=".geo.json")
    os.close(fd)
    try:
        geo = export_rig_geo.export(str(bb_path), tmp)
    finally:
        os.unlink(tmp)
    blk = geo["minecraft:geometry"][0]
    return {b["name"]: b for b in blk["bones"]}, blk["description"]


def sword_bones():
    return {b["name"]: b for b in jsonc.load(str(SWORD_GEO))["minecraft:geometry"][0]["bones"]}


# ───────────────────────────── คาตานะ Yume ─────────────────────────────

ROT_K = ((0, 0, 1), (0, -1, 0), (1, 0, 0))      # (x, y, z) -> (z, -y, x)


def katana_meshes():
    """คืน {"blade": poly_mesh ใน bone, "sheath": poly_mesh ใน bone2, "scale": s, "info": ...} (พิกัดโมเดลเดียวกับคาตานะเดิม)"""
    src, _desc = bb_bones(KATANA_BB)
    blade_src = src["bone2"]["poly_mesh"]          # ใบ + กระบัง + ด้าม
    sheath_src = src["bone"]["poly_mesh"]          # ฝัก + ปม
    sw = sword_bones()
    kb = sw["bone"]["poly_mesh"]["positions"]
    ks = sw["bone2"]["poly_mesh"]["positions"]

    # ใบคาตานะเดิม: โคนด้าม y ต่ำสุด / ปลาย y สูงสุด / แกนกลางใบ (x, z) วัดจากช่วงใบ (เลยกระบังขึ้นไป)
    k_lo, k_hi = box(kb)
    k_len = k_hi[1] - k_lo[1]
    k_blade = [p for p in kb if p[1] > k_lo[1] + 0.4 * k_len]
    kbl, kbh = box(k_blade)
    k_cx, k_cz = (kbl[0] + kbh[0]) / 2, (kbl[2] + kbh[2]) / 2

    P = blade_src["positions"]
    n_lo, n_hi = box(P)
    n_len = n_hi[1] - n_lo[1]
    s = k_len / n_len                               # "ขนาดอันเดียวกัน" = ยาวทั้งเล่มเท่าคาตานะเดิม
    n_blade = [p for p in P if p[1] < n_lo[1] + 0.6 * n_len]       # ช่วงใบ (ต้นทางปลายชี้ลง)
    nbl, nbh = box(n_blade)
    n_cx, n_cz = (nbl[0] + nbh[0]) / 2, (nbl[2] + nbh[2]) / 2

    def rk(p):
        return mul(ROT_K, [p[0] * s, p[1] * s, p[2] * s])

    # ปลายใบต้นทาง (y ต่ำ) -> หลังหมุน y สูง: ให้ปลายตรง k_hi.y / แกนกลางใบตรงแกนคาตานะเดิม
    tip = rk([n_cx, n_lo[1], n_cz])
    tb = [k_cx - tip[0], k_hi[1] - tip[1], k_cz - tip[2]]

    def fb(p):
        q = rk(p)
        return [q[0] + tb[0], q[1] + tb[1], q[2] + tb[2]]
    blade = map_mesh(blade_src, fb, ROT_K)

    # ฝัก: ปากฝักต้นทาง = y สูงสุด (ฝั่งกระบัง) -> ปากฝักเดิม = y ต่ำสุดของ bone2 (มือซ้ายจับตรงนี้) / แกนตรงแกนฝักเดิม
    S = sheath_src["positions"]
    s_lo, s_hi = box(S)
    main = [p for p in S if abs(p[2]) < 0.5 or True]
    k_s_lo, k_s_hi = box(ks)
    ks_mid = [p for p in ks if k_s_lo[1] + 0.35 * (k_s_hi[1] - k_s_lo[1]) < p[1] < k_s_lo[1] + 0.65 * (k_s_hi[1] - k_s_lo[1])]
    ksl, ksh = box(ks_mid)
    ks_cx, ks_cz = (ksl[0] + ksh[0]) / 2, (ksl[2] + ksh[2]) / 2
    body = [p for p in S if s_lo[1] + 0.2 * (s_hi[1] - s_lo[1]) < p[1] < s_lo[1] + 0.8 * (s_hi[1] - s_lo[1])]
    sbl, sbh = box(body)
    s_cx, s_cz = (sbl[0] + sbh[0]) / 2, (sbl[2] + sbh[2]) / 2
    mouth = rk([s_cx, s_hi[1], s_cz])
    ts = [ks_cx - mouth[0], k_s_lo[1] - mouth[1], ks_cz - mouth[2]]

    def fs(p):
        q = rk(p)
        return [q[0] + ts[0], q[1] + ts[1], q[2] + ts[2]]
    sheath = map_mesh(sheath_src, fs, ROT_K)
    del main
    # (7 ต.ค.) ผู้ใช้: "UV Texture ไม่ตรง แบบมันแปลก ๆ มันมองทะลุได้บางจุด" — วัดแล้ว uv ทับลายทึบหมด (โปร่ง 0.1%)
    #   แต่โมเดลต้นทาง (nolin_kdz - Converted) หันหน้าไม่สม่ำเสมอ (ใบดาบแบนครึ่งหน้าหันกลับ) -> เกมตัดหน้าที่หันหลังทิ้ง = มองทะลุ
    #   -> ทำสองหน้า (ทุกหน้ามีคู่กลับด้าน) เห็นครบไม่ว่าหน้าไหนหันทางไหน
    blade, sheath = double_sided(blade), double_sided(sheath)
    return {"blade": blade, "sheath": sheath, "scale": s,
            "info": {"katana_len": k_len, "src_len": n_len, "sheath_len": (s_hi[1] - s_lo[1]) * s,
                     "old_sheath_len": k_s_hi[1] - k_s_lo[1]}}


def katana_back_meshes(km):
    """เมชคาตานะ Yume ในโครง mb_katana_back: ย้ายแบบเดียวกับที่คาตานะเดิมถูกย้ายจาก bone/bone2 ไป katana-offhand-2/-1"""
    sw = sword_bones()
    back = {b["name"]: b for b in jsonc.load(str(KATANA_BACK_GEO))["minecraft:geometry"][0]["bones"]}
    out, errs = {}, {}
    for src_bone, dst_bone, key in (("bone", "katana-offhand-2", "blade"), ("bone2", "katana-offhand-1", "sheath")):
        A = sw[src_bone]["poly_mesh"]["positions"]
        B = back[dst_bone]["poly_mesh"]["positions"]
        if len(A) != len(B):
            raise SystemExit(f"✘ {dst_bone}: จำนวนจุดไม่เท่าคาตานะเดิม ({len(A)} / {len(B)}) — หาวิธีย้ายไม่ได้")
        R, t, err = kabsch(A, B)                     # ลำดับจุดตรงกัน = จบเลย
        if err > 0.05:
            R, t, err = rigid_fit(A, B)              # ลำดับจุดไม่ตรง (ผู้ใช้วางเมชใหม่ใน Blockbench) -> จับคู่จุดใกล้สุด
        if err > 0.05:
            R, t, err = rigid_fit(A, B, scale=True)  # (4 ต.ค.) ชุดสะพายของผู้ใช้ย่อลงนิดหน่อย (~0.98) -> ย่อตามเท่ากัน
        errs[dst_bone] = err
        if err > 0.05:
            raise SystemExit(f"✘ {dst_bone}: ย้ายแบบแข็ง (หมุน+เลื่อน) ไม่ตรง (คลาด {err:.3f}) — ดูไฟล์ก่อน")
        out[key] = map_mesh(km[key], lambda p, R=R, t=t: [sum(R[i][k] * p[k] for k in range(3)) + t[i] for i in range(3)], R)
    return out, errs


# ───────────────────────────── เคียว Yume Shirokane ─────────────────────────────

BONE3_PIVOT = (-6.0, 14.0, 1.0)
BONE3_ROT = (90, 0, -90)
# ในแอดออนต้นทาง ท่ายืนเฉยเคียวชี้ "ไปข้างหลัง" (ใบอยู่หลังตัว ปลายด้ามสั้น 9 อยู่หน้ามือ) / ท่าตั้งต้นของเคียว = สำเนาท่าหอก (หอกชี้ไปข้างหน้า)
#   -> หมุน 180° รอบมือ (แกน x ของ bone): ใบไปข้างหน้าแบบปลายหอก ใบยังห้อยลงเหมือนเดิม จุดจับบนด้ามเดิม (ห่างปลายด้าม 9)
SCYTHE_FLIP = True


def scythe_meshes():
    """คืน {"hand": poly_mesh ในพิกัดโมเดลแบบคาตานะ (ใต้ bone3), "back": poly_mesh สำหรับ mb_scythe_attach, "back_bone": {...}}"""
    src, desc = bb_bones(SCYTHE_BB)
    hb = src["bone"]                                 # ในมือ (binding rightArm)
    Pv = hb["pivot"]
    Rv = mat_rot(*(hb.get("rotation") or [0, 0, 0]))
    Re = mat_rot(*BONE3_ROT)
    M = mmul(transpose(Re), Rv)
    if SCYTHE_FLIP:
        M = mmul(((1, 0, 0), (0, -1, 0), (0, 0, -1)), M)

    def fh(p):
        q = mul(M, [p[i] - Pv[i] for i in range(3)])
        return [q[i] + BONE3_PIVOT[i] for i in range(3)]
    hand = map_mesh(hb["poly_mesh"], fh, M)

    # บนหลัง: แบบหอก (ไฟล์ผู้ใช้ mb_spear_attach.geo.json — ปรับในเกมแล้ว) ศูนย์กลางเมชตรงกัน
    sa = jsonc.load(str(SPEAR_ATTACH_GEO))["minecraft:geometry"][0]["bones"][0]
    alo, ahi = box(sa["poly_mesh"]["positions"])
    hlo, hhi = box(hand["positions"])
    d = [(alo[i] + ahi[i]) / 2 - (hlo[i] + hhi[i]) / 2 for i in range(3)]
    back = map_mesh(hand, lambda p: [p[i] + d[i] for i in range(3)])
    back_bone = {"pivot": list(sa["pivot"]), "rotation": list(sa.get("rotation") or [0, 0, 0]), "binding": sa.get("binding", "'offhand-back'")}
    return {"hand": hand, "back": back, "back_bone": back_bone, "tex_size": (desc["texture_width"], desc["texture_height"])}
