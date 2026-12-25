# -*- coding: utf-8 -*-
"""
weapons5_anims.py — ท่าอาวุธชุด 8 ต.ค. แบบ "ท่าหลักไม่กี่ท่า" (pose-to-pose)  (10 ต.ค. 2026)
  ผู้ใช้: "ทำอนิเมชั่นให้เข้ากับไอเท็มที่เพิ่มมาให้หน่อย ... ระวังเรื่องแขนหรืออนิเมชั่นที่ออกมาแบบผิดรูปด้วย ให้มีความ smooth
          ลดการใช้ keyframe ที่เยอะเกินไป เพราะจะแก้ไขมันแก้ยาก ทำแบบที่ผมทำ จะเป็นการทำ keyframe เพื่อขยับจุดนึงไปจุดนึงได้เลย"
  -> ทุกคลิป = ท่าหลัก 2-4 ท่า (คีย์ linear ทุก bone ที่เวลาเดียวกัน แบบคลิปดาบ Gothic ของผู้ใช้) / คีย์ที่ไม่ขยับถูกตัดทิ้ง
  ท่าหลักกำหนดเป็น "ตำแหน่ง" แล้วให้ IK หามุม (ไม่ต้องเดามุม Euler):
    อาวุธ  = จุดจับ + ทิศอาวุธ (+ ทิศด้านข้าง) เทียบลำตัว (PBody2) หรือโลก -> มุมไหล่ / ศอก / ข้อมือ (bone หรือ mb_hand_r)
    มือซ้าย = จุดบนด้ามอาวุธ (จับสองมือ) หรือจุดในอวกาศ / มุมตรง ๆ
    เท้า   = ตำแหน่งบนพื้น (โลก) -> มุมสะโพก / เข่า (เท้าไม่จมดิน ไม่ลอย)
    หัว    = มองไปทางไหน (โลก) -> มุมคอ (หักลบการบิดตัวให้เอง)
  กันผิดรูป: ศอก/เข่างอได้ทางเดียว (ศอก -140..-3 / เข่า 2..140) / ข้อมือเบี่ยงน้อย / แขนไม่ทะลุลำตัว / แก้ต่อเนื่องจากท่าก่อนหน้า
    (มุมไม่กระโดด 360 -> ไม่เหวี่ยงอ้อม) / ตรวจทุกเฟรมระหว่างคีย์: อาวุธทะลุตัว-หัว-พื้น, มุมเปลี่ยนเร็วผิดปกติ
  ท่าเดิน/วิ่ง/ย่อเดิน/ว่าย = จังหวะขาจากคลิปดาบ Gothic ของผู้ใช้ (ที่ผู้ใช้เพิ่งแก้) + ท่าถืออาวุธของแต่ละชิ้น

  ใช้: python tools/weapons5_anims.py preview [key ...]   (รูปตรวจ -> _backup/_weapons5_anims/)
       python tools/weapons5_anims.py write [key ...]     (เขียนคลิปลงแพ็ก + สำรอง + rig --refresh + attack_timing.json)
  ⚠ write ทับคลิปท่าเดิน/ท่าตีของชิ้นนั้นทั้งไฟล์ (สำรองไว้ใน _backup/weapons5_anims_<เวลา>/) — ท่าสกิลไม่แตะ
"""
import copy
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jsonc  # noqa: E402
import pose_preview as pp  # noqa: E402
import weapons5_models as wm  # noqa: E402

PACK = wm.PACK
RP = PACK / "RP"
ANIM = RP / "animations"
MODELS = wm.MODELS
WORK = wm.WORK
CLIP = "animation.player_Epic_Fight."
ZERO = ([0.0, 0.0, 0.0], [0.0, 0.0, 0.0])

BODY_BONES = ["PRoot", "PBody1", "PBody2", "PHead", "PRightArm1", "PRightArm2", "PLeftArm1", "PLeftArm2",
              "PRightLeg1", "PRightLeg2", "PLeftLeg1", "PLeftLeg2"]

# ทิศของอาวุธใน bone มือ (แกน Blockbench = พิกัดไฟล์กลับแกน x) — ตรวจจาก weapons5_models (เมชวางในพิกัดไฟล์ก่อนหมุน bone)
#   ตระกูลคาตานะ (bone): ไฟล์ +y = ทิศใบ/ปลาย -> (0,1,0) / ไฟล์ -x -> (1,0,0) / ไฟล์ +z -> (0,0,1)
#   กีตาร์ (mb_hand_r): ไฟล์ -y = หัวกีตาร์+ใบเคียว -> (0,-1,0) / ไฟล์ -z = ใบเคียวยื่น -> (0,0,-1)
#   โล่ (bone): ไฟล์ +x = บนโล่ -> (-1,0,0) / ไฟล์ +z = หน้าโล่ -> (0,0,1) / ด้ามจับ = pivot + (0,0,2.2)
WEAPON = {
    "reigirisu": dict(hand="bone", axis=(0, 1, 0), side=(1, 0, 0), grip=(0, 0, 0), tip=46.5, butt=-5.6),
    "gothic": dict(hand="bone", axis=(0, 1, 0), side=(1, 0, 0), grip=(0, 0, 0), tip=28.2, butt=-3.8),
    "lance": dict(hand="bone", axis=(0, 1, 0), side=(1, 0, 0), grip=(0, 0, 0), tip=28.4, butt=-10.5),
    "shield": dict(hand="bone", axis=(-1, 0, 0), side=(0, 0, 1), grip=(0, 0, 2.2), tip=17.3, butt=-17.3, sw=400),
    # flex0: มุมข้อมือ "ปกติ" — bone ขวาน (mb_hand_r) ตอน bind pose หัวชี้หลัง -> จับปกติ = งอ 180 (หัวชี้หน้า)
    #   ให้ค่าข้อมือของกีตาร์อยู่ช่วง 30..330 ทั้งชุด (ไม่ข้ามรอยต่อ ±180 -> ไม่หมุนอ้อมตอนเปลี่ยนท่า)
    "guitar": dict(hand="mb_hand_r", axis=(0, -1, 0), side=(0, 0, -1), grip=(0, 0, 0), tip=23.2, butt=-19.0, flex0=180),
    # (11 ต.ค.) เคียว Yume Shirokane (แพ็กสำเนาแยก): เมชจาก mb_player_scythe.geo.json ตรง ๆ / ด้าม +y / ใบเคียวยื่นไฟล์ -x
    "scythe": dict(hand="bone", axis=(0, 1, 0), side=(1, 0, 0), grip=(0, 0, 0), tip=30.1, butt=-9.0,
                   tex="yume_shirokane", legs_from="Scythe"),
}
# ลำดับแกนข้อมือใน rotation ของ bone มือ (ตรวจด้วย fk): (หมุนรอบแกนแขน, งอขึ้นลง, บิดอาวุธในมือ)
WRIST = {"bone": (0, 2, 1), "mb_hand_r": (1, 0, 2)}
HAND_L = np.array([-5.5, 12.8, -0.3])           # ฝ่ามือซ้าย (แกน Blockbench ตอน bind pose — ปลายแขนท่อนล่าง)
FOOT = {"R": ("PRightLeg1", "PRightLeg2", np.array([2.0, 0.0, -0.2])),
        "L": ("PLeftLeg1", "PLeftLeg2", np.array([-2.0, 0.0, -0.2]))}


def rot(deg):
    return pp.rot_matrix(deg)


def euler_of(M):
    """เมทริกซ์ (แกน Blockbench, ลำดับ Rz·Ry·Rx แบบ pose_preview) -> ค่า rotation แบบ Bedrock ของ bone ที่ไม่มีมุมตั้งต้น"""
    b = math.asin(max(-1.0, min(1.0, -M[2, 0])))
    a = math.atan2(M[2, 1], M[2, 2])
    c = math.atan2(M[1, 0], M[0, 0])
    return [-math.degrees(a), -math.degrees(b), math.degrees(c)]


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


# ═════════════════════════════ โครงตัว (ตัวคน EpicFight_body + bone อาวุธของชิ้นนั้น) ═════════════════════════════

class Rig:
    def __init__(self, key):
        self.key = key
        self.w = WEAPON[key]
        self.b = {}
        body = jsonc.load(str(MODELS / "EpicFight_body.geo.json"))["minecraft:geometry"][0]["bones"]
        weap = jsonc.load(str(MODELS / f"mb_player_{key}.geo.json"))["minecraft:geometry"][0]["bones"]
        for b in body:
            self._add(b)
        for b in weap:
            if b["name"] in ("bone3", "bone", "bone2", "mb_hand_r"):
                self._add(b)
        self.hand = self.w["hand"]
        self.hand_bones = ["bone3", "bone", "bone2"] if self.hand == "bone" else ["mb_hand_r"]
        self.bones = BODY_BONES + self.hand_bones
        self.mesh = None

    def _add(self, b):
        px, py, pz = b.get("pivot", [0, 0, 0])
        r = b.get("rotation", [0, 0, 0])
        cubes = []
        for c in b.get("cubes", [])[:1]:
            (ox, oy, oz), (sx, sy, sz) = c["origin"], c["size"]
            cubes.append(((-(ox + sx), oy, oz), (-ox, oy + sy, oz + sz)))
        self.b[b["name"]] = {"parent": b.get("parent"), "pivot": np.array([-px, py, pz], float),
                             "rot": [-r[0], -r[1], r[2]], "cubes": cubes}

    def fk(self, vals, need=None):
        out = {}

        def world(n):
            if n in out:
                return out[n]
            b = self.b[n]
            r, p = vals.get(n, ZERO)
            M = rot([b["rot"][0] - r[0], b["rot"][1] - r[1], b["rot"][2] + r[2]])
            off = np.array([-p[0], p[1], p[2]], float)
            if b["parent"]:
                PM, PO = world(b["parent"])
                out[n] = (PM @ M, PO + PM @ (b["pivot"] - self.b[b["parent"]]["pivot"] + off))
            else:
                out[n] = (M, b["pivot"] + off)
            return out[n]

        for n in (need or self.b):
            world(n)
        return out

    def point(self, W, bone, p):
        M, O = W[bone]
        return O + M @ (np.asarray(p, float) - self.b[bone]["pivot"])

    def weapon_frame(self, W):
        """(จุดจับ, ทิศอาวุธ, ทิศด้านข้าง) ในโลก"""
        M, O = W[self.hand]
        g = O + M @ np.asarray(self.w["grip"], float)
        return g, M @ np.asarray(self.w["axis"], float), M @ np.asarray(self.w["side"], float)

    def torso(self, W, p=None, d=None):
        """จุด/ทิศในกรอบลำตัว (PBody2 ตอน bind pose) -> โลก"""
        M, O = W["PBody2"]
        if p is not None:
            return O + M @ (np.asarray(p, float) - self.b["PBody2"]["pivot"])
        return M @ np.asarray(d, float)

    def load_mesh(self):
        if self.mesh is None and self.key not in wm.SOURCES:      # อาวุธเดิมในแพ็ก (เคียว): เมชจาก geometry ในเกม
            import bb_weapon as bw
            from PIL import Image
            g = jsonc.load(str(MODELS / f"mb_player_{self.key}.geo.json"))["minecraft:geometry"][0]
            pm = next(b for b in g["bones"] if b["name"] == self.hand)["poly_mesh"]
            m = bw.Mesh()
            m.positions = [list(p) for p in pm["positions"]]
            m.uvs = [list(u) for u in pm["uvs"]]
            for poly in pm["polys"]:
                f = []
                for pi, _ni, ui in poly:
                    if not f or f[-1] != (pi, ui):
                        f.append((pi, ui))
                if len(f) > 3 and f[-1] == f[0]:
                    f.pop()
                m.faces.append(f)
            m.texture = Image.open(RP / "textures" / "attachables" / f"{self.w['tex']}.png").convert("RGBA")
            self.mesh = m
            P = np.array(m.positions, float)
            self.mesh_bb = np.c_[-P[:, 0], P[:, 1], P[:, 2]]
        if self.mesh is None:
            self.mesh, _ = wm.hand_mesh(self.key)
            P = np.array(self.mesh.positions, float)
            self.mesh_bb = np.c_[-P[:, 0], P[:, 1], P[:, 2]]
        return self.mesh

    def weapon_points(self, W, n=9):
        """จุดตัวแทนของอาวุธในโลก (ไว้ตรวจชนตัว/พื้น): ตามแกนจากโคนถึงปลาย + ขอบเมช"""
        self.load_mesh()
        M, O = W[self.hand]
        piv = self.b[self.hand]["pivot"]
        P = self.mesh_bb
        if not hasattr(self, "_sample"):
            idx = np.linspace(0, len(P) - 1, min(len(P), 160)).astype(int)
            self._sample = P[idx]
        return (self._sample - piv) @ M.T + O


# ═════════════════════════════ กล่องลำตัว (ตรวจชน) ═════════════════════════════

BODY_BOX = {"PBody1": ((-4, 12, -2), (4, 18, 2)), "PBody2": ((-4, 17.5, -2), (4, 24, 2)), "head": ((-4, 24, -4), (4, 32, 4)),
            "PRightLeg1": ((0, 6, -2), (4, 12, 2)), "PLeftLeg1": ((-4, 6, -2), (0, 12, 2)),
            "PRightLeg2": ((0, 0, -2), (4, 6, 2)), "PLeftLeg2": ((-4, 0, -2), (0, 6, 2))}


def depth_in_box(rig, W, bone, pts, shrink=0.4):
    """ความลึกที่จุดจมในกล่องของ bone (px, 0 = ไม่ชน)"""
    lo, hi = BODY_BOX[bone]
    lo, hi = np.array(lo, float) + shrink, np.array(hi, float) - shrink
    M, O = W[bone]
    loc = (np.asarray(pts) - O) @ M + rig.b[bone]["pivot"]
    d = np.minimum(loc - lo, hi - loc).min(axis=1)
    return float(max(0.0, d.max())) if len(d) else 0.0


# ═════════════════════════════ IK ═════════════════════════════

def _vals_set(vals, bone, r):
    v = dict(vals)
    v[bone] = (list(r), list(vals.get(bone, ZERO)[1]))
    return v


def solve_right(rig, vals, g, a, s=None, prev=None, side_w=60, extra=None):
    """แขนขวา + ข้อมือ: จุดจับ -> g / ทิศอาวุธ -> a / ด้านข้าง -> s (ทั้งหมดในโลก) -> vals ใหม่ + คลาด"""
    a = unit(a)
    s = None if s is None else unit(np.asarray(s, float) - np.dot(s, a) * a)
    need = ["PRightArm1", "PRightArm2", rig.hand] + (["bone3"] if rig.hand == "bone" else [])
    flex0 = float(rig.w.get("flex0", 0))

    def put(x):
        v = _vals_set(vals, "PRightArm1", x[0:3])
        v = _vals_set(v, "PRightArm2", [x[3], 0, 0])
        v = _vals_set(v, rig.hand, x[4:7])
        if rig.hand == "bone":
            v = _vals_set(v, "bone3", [0, 0, 0])
        return v

    def cost(x):
        v = put(x)
        W = rig.fk(v, need=need + ["PBody2"])
        G, A, S = rig.weapon_frame(W)
        c = 10 * float(np.sum((G - g) ** 2)) + 600 * (1 - A @ a)
        if s is not None:
            c += side_w * (1 - S @ s)
        c += 0.0003 * float(x[0] ** 2) + 0.0006 * float(x[1] ** 2 + x[2] ** 2)     # มุมไหล่เรียบ ๆ แก้ใน Blockbench ง่าย
        # ข้อมือแบบที่ผู้ใช้ทำ (bone หมุนแกนเดียว = งออาวุธขึ้นลง): flex ได้กว้าง / หมุนรอบแขน (roll) + บิด (twist) นิดเดียว
        for i, (wt, lim), c0 in zip(WRIST[rig.hand], ((0.012, 30), (0.0004, 150), (0.012, 25)), (0, flex0, 0)):
            c += wt * float((x[4 + i] - c0) ** 2) + 1.0 * max(0.0, abs(x[4 + i] - c0) - lim) ** 2
        c += 1.0 * (max(0.0, -145 - x[3]) ** 2 + max(0.0, x[3] + 2) ** 2)      # ศอกงอทางเดียว (บวก = หักกลับ)
        elbow = W["PRightArm2"][1]
        c += 8 * depth_in_box(rig, W, "PBody2", [elbow, G], shrink=-0.6) ** 2
        if prev is not None:
            c += 0.003 * float(np.sum((np.asarray(x) - prev) ** 2))
        if extra:
            c += extra(W, x)
        return c

    fi = WRIST[rig.hand][1]
    base = [[-60, 0, 0, -30], [-90, -20, 20, -40], [-40, 30, -20, -60], [-130, 0, 30, -20], [-20, 0, 40, -50],
            [10, 0, 10, -20], [-80, 40, -40, -70], [-150, -30, 0, -40], [30, 20, 10, -90], [-110, 60, -20, -100]]
    starts = ([list(prev)] if prev is not None else [])
    for k, b4 in enumerate(base):
        for fl in ((0, -90) if k % 2 == 0 else (60, -40)):
            w3 = [0.0, 0.0, 0.0]
            w3[fi] = fl + flex0
            starts.append(b4 + w3)
    best = None
    for st in starts:
        r = minimize(cost, np.array(st, float), method="Powell", options={"maxiter": 6000, "xtol": 1e-3, "ftol": 1e-7})
        if best is None or r.fun < best.fun:
            best = r
    r = minimize(cost, best.x, method="Nelder-Mead", options={"maxiter": 6000, "xatol": 1e-4, "fatol": 1e-9})
    x = r.x if r.fun <= best.fun else best.x
    v = put(x)
    W = rig.fk(v)
    G, A, S = rig.weapon_frame(W)
    err = (float(np.linalg.norm(G - g)), float(np.degrees(np.arccos(np.clip(A @ a, -1, 1)))),
           0.0 if s is None else float(np.degrees(np.arccos(np.clip(S @ s, -1, 1)))))
    return v, err, np.asarray(x)


def solve_left(rig, vals, h, prev=None):
    """แขนซ้าย: ฝ่ามือ -> h (โลก)"""
    need = ["PLeftArm1", "PLeftArm2", "PBody2"]

    def put(x):
        v = _vals_set(vals, "PLeftArm1", x[0:3])
        return _vals_set(v, "PLeftArm2", [x[3], 0, 0])

    def cost(x):
        W = rig.fk(put(x), need=need)
        H = rig.point(W, "PLeftArm2", HAND_L)
        c = 4 * float(np.sum((H - h) ** 2))
        c += 0.0004 * float(np.sum(np.square(x[0:3])))
        c += 1.0 * (max(0.0, -145 - x[3]) ** 2 + max(0.0, x[3] + 2) ** 2)
        c += 8 * depth_in_box(rig, W, "PBody2", [W["PLeftArm2"][1], H], shrink=-0.6) ** 2
        if prev is not None:
            c += 0.003 * float(np.sum((np.asarray(x) - prev) ** 2))
        return c

    starts = ([list(prev)] if prev is not None else []) + [[-60, 0, 0, -30], [-90, 30, -20, -40], [-40, -30, 20, -60],
                                                           [-120, 0, -30, -20], [0, 0, -20, -20], [-70, -40, 40, -80]]
    best = None
    for st in starts:
        r = minimize(cost, np.array(st, float), method="Powell", options={"maxiter": 4000, "xtol": 1e-3, "ftol": 1e-7})
        if best is None or r.fun < best.fun:
            best = r
    x = best.x
    v = put(x)
    W = rig.fk(v)
    return v, float(np.linalg.norm(rig.point(W, "PLeftArm2", HAND_L) - h)), np.asarray(x)


def solve_leg(rig, vals, side, f, prev=None, yaw=None):
    """ขา: ฝ่าเท้า -> f (โลก, y = 0 = พื้น) / yaw = ทิศปลายเท้า (องศา โลก, None = ตามตัว)"""
    up, low, foot = FOOT[side]

    def put(x):
        v = _vals_set(vals, up, x[0:3])
        return _vals_set(v, low, [x[3], 0, 0])

    def cost(x):
        W = rig.fk(put(x), need=[up, low])
        F = rig.point(W, low, foot)
        c = 4 * float(np.sum((F - f) ** 2))
        c += 0.0015 * float(x[1] ** 2 + x[2] ** 2) + 0.0002 * float(x[0] ** 2)
        c += 1.0 * (max(0.0, 2 - x[3]) ** 2 + max(0.0, x[3] - 140) ** 2)        # เข่างอทางเดียว
        if yaw is not None:                    # ทิศหัวเข่า/ปลายเท้า (แกน -z ของขาท่อนล่าง) ตามที่สั่ง
            M = W[low][0]
            fw = M @ np.array([0, 0, -1.0])
            want = np.array([math.sin(math.radians(yaw)), 0, -math.cos(math.radians(yaw))])
            fw[1] = 0
            c += 30 * (1 - unit(fw) @ want)
        if prev is not None:
            c += 0.003 * float(np.sum((np.asarray(x) - prev) ** 2))
        return c

    starts = ([list(prev)] if prev is not None else []) + [[-20, 0, 0, 30], [10, 0, 0, 10], [-50, 0, 0, 60], [30, 0, 0, 40]]
    best = None
    for st in starts:
        r = minimize(cost, np.array(st, float), method="Powell", options={"maxiter": 4000, "xtol": 1e-3, "ftol": 1e-8})
        if best is None or r.fun < best.fun:
            best = r
    x = best.x
    v = put(x)
    W = rig.fk(v)
    return v, float(np.linalg.norm(rig.point(W, low, foot) - f)), np.asarray(x)


def look(rig, vals, yaw=0.0, pitch=0.0, limit=70):
    """หัวมองไปทาง yaw (+ = ขวา) / pitch (+ = ก้ม) ในโลก -> rotation ของ PHead (หักลบลำตัวให้)"""
    W = rig.fk(vals, need=["PBody2"])
    Mp = W["PBody2"][0]
    # ทิศที่ต้องการ: หมุนรอบ y แบบ PRoot (+yaw = หันขวา) แล้วก้ม/เงย
    Md = rot([0, -yaw, 0]) @ rot([-pitch, 0, 0])
    e = euler_of(Mp.T @ Md)
    e = [max(-limit, min(limit, e[0])), max(-limit, min(limit, e[1])), max(-25, min(25, e[2]))]
    return _vals_set(vals, "PHead", e)


# ═════════════════════════════ ท่าหลัก ═════════════════════════════

class Pose:
    """ท่าหลัก 1 ท่า
    root=(yaw, x, y, z)  (yaw + = หันขวา / y - = ย่อ / z - = ไปข้างหน้า — ค่าแบบ Bedrock ของ PRoot)
    b1/b2 = rotation ของ PBody1/PBody2 (x + = ก้ม / y + = บิดไปทางขวา แบบ PRoot / z)
    feet = {"R": (x, z[, yaw]), "L": ...} ตำแหน่งเท้าบนพื้น (โลก)  หรือ legs = {bone: rotation}
    w = dict(g=(x,y,z), a=(...), s=(...), frame="torso"|"world")  อาวุธ
    l = dict(on=ระยะตามแกนอาวุธ) | dict(h=(x,y,z), frame=...) | dict(ang={bone: rot})  มือซ้าย
    look = (yaw, pitch) หัว (โลก) / head = rotation ตรง ๆ
    """

    def __init__(self, root=(0, 0, 0, 0), b1=(0, 0, 0), b2=(0, 0, 0), feet=None, legs=None, w=None, l=None,
                 look=(0, 0), head=None, extra=None, fixed=False):
        self.root, self.b1, self.b2 = root, b1, b2
        self.feet, self.legs, self.w, self.l = feet, legs, w, l
        self.lk, self.head, self.extra = look, head, extra or {}
        self.fixed = fixed          # ท่าตั้งต้น (ท่ายืน ฯลฯ): แก้ไม่ขึ้นกับท่าก่อนหน้า -> ทุกคลิปได้ค่าเดียวกัน

    def but(self, **kw):
        p = copy.copy(self)
        for k, v in kw.items():
            setattr(p, "lk" if k == "look" else k, v)
        return p


SOLVER_VERSION = 3         # เปลี่ยนสูตร IK -> เพิ่มเลขนี้ (ผลในแคชเก่าไม่ใช้)
_CACHE = {}
CACHE_DIR = WORK / "_backup" / "_weapons5_anims"


def _cache(key):
    if key not in _CACHE:
        try:
            _CACHE[key] = json.loads((CACHE_DIR / f"ik_cache_{key}.json").read_text(encoding="utf-8"))
        except Exception:
            _CACHE[key] = {}
    return _CACHE[key]


def save_cache():
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for key, c in _CACHE.items():
        (CACHE_DIR / f"ik_cache_{key}.json").write_text(json.dumps(c), encoding="utf-8")


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in sorted(o.items())}
    if isinstance(o, (list, tuple, np.ndarray)):
        return [_jsonable(x) for x in o]
    if isinstance(o, (float, np.floating, np.integer)):
        return round(float(o), 3)
    return o


def solve_pose(rig, P, prev=None):
    """Pose -> (vals, รายงาน, ผลดิบ) / prev = ผลดิบของท่าก่อนหน้า (แก้ต่อเนื่อง) — จำผลไว้ (ik_cache.json)"""
    key = json.dumps(_jsonable([SOLVER_VERSION, rig.key, P.root, P.b1, P.b2, P.feet, P.legs, P.w, P.l, P.lk, P.head, P.extra,
                                {k: v for k, v in (prev or {}).items()}]))
    c = _cache(rig.key)
    if key in c:
        vals, rep, xs = c[key]
        return ({b: (v[0], v[1]) for b, v in vals.items()}, rep, {k: np.asarray(v) for k, v in xs.items()})
    vals, rep, xs = _solve_pose(rig, P, prev)
    c[key] = [{b: [r3(v[0]), r3(v[1])] for b, v in vals.items()}, rep, {k: [float(x) for x in v] for k, v in xs.items()}]
    return vals, rep, xs


def _solve_pose(rig, P, prev=None):
    prev = prev or {}
    yaw, rx, ry, rz = P.root
    vals = {"PRoot": ([0, yaw, 0], [rx, ry, rz]), "PBody1": (list(P.b1), [0, 0, 0]), "PBody2": (list(P.b2), [0, 0, 0])}
    for b in BODY_BONES:
        vals.setdefault(b, ([0, 0, 0], [0, 0, 0]))
    for hb in rig.hand_bones:
        vals[hb] = ([0, 0, 0], [0, 0, 0])
    if rig.hand == "bone":
        vals["bone2"] = ([0, 0, 0], [0, 0, 0])
    for b, r in P.extra.items():
        vals[b] = (list(r), [0, 0, 0])
    rep = {}
    xs = {}
    # ขา
    if P.legs:
        for b, r in P.legs.items():
            vals[b] = (list(r), [0, 0, 0])
    if P.feet:
        for side, f in P.feet.items():
            fy = f[2] if len(f) > 2 else None
            vals, e, x = solve_leg(rig, vals, side, np.array([f[0], 0.0, f[1]]), prev.get("leg" + side), yaw=fy)
            xs["leg" + side] = x
            rep["foot" + side] = round(e, 2)
    W = rig.fk(vals)
    # อาวุธ
    if P.w:
        fr = P.w.get("frame", "torso")
        afr = P.w.get("aframe", fr)                   # ทิศอาวุธแยกกรอบได้ (จุดจับเทียบลำตัว + ทิศเทียบโลก)
        g = rig.torso(W, p=P.w["g"]) if fr == "torso" else np.asarray(P.w["g"], float)
        a = rig.torso(W, d=P.w["a"]) if afr == "torso" else np.asarray(P.w["a"], float)
        s = P.w.get("s")
        if s is not None:
            s = rig.torso(W, d=s) if afr == "torso" else np.asarray(s, float)
        vals, err, x = solve_right(rig, vals, g, a, s, prev.get("R"), side_w=P.w.get("sw", rig.w.get("sw", 60)))
        xs["R"] = x
        rep["weapon"] = tuple(round(e, 2) for e in err)
        W = rig.fk(vals)
    # มือซ้าย
    if P.l:
        if "ang" in P.l:
            for b, r in P.l["ang"].items():
                vals[b] = (list(r), [0, 0, 0])
        else:
            if "on" in P.l:
                G, A, _S = rig.weapon_frame(W)
                h = G + A * P.l["on"] + np.asarray(P.l.get("off", (0, 0, 0)), float)
            else:
                fr = P.l.get("frame", "torso")
                h = rig.torso(W, p=P.l["h"]) if fr == "torso" else np.asarray(P.l["h"], float)
            vals, e, x = solve_left(rig, vals, h, prev.get("L"))
            xs["L"] = x
            rep["left"] = round(e, 2)
    # หัว
    if P.head is not None:
        vals["PHead"] = (list(P.head), [0, 0, 0])
    else:
        vals = look(rig, vals, *P.lk)
    return vals, rep, xs


# ═════════════════════════════ คลิป ═════════════════════════════

def r3(v):
    return [round(float(x), 2) + 0.0 for x in v]


def tkey(t):
    s = f"{round(t, 4):.4f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def make_clip(rig, keys, length, loop=False, extra_bones=None, prune=True):
    """keys = [(เวลา, vals)] -> คลิป Bedrock (linear) — ช่องที่คงที่ = ค่าเดียว (คลิปวน) / 2 คีย์ (คลิปเล่นครั้งเดียว)
    prune: ตัดคีย์กลางที่อยู่บนเส้นตรงระหว่างคีย์ข้าง ๆ (คลาด < 0.6°) ออก -> คีย์น้อยที่สุดที่ได้ท่าเดิม"""
    bones = {}
    names = rig.bones + list(extra_bones or [])
    for b in names:
        ch = {}
        for idx, kind in ((0, "rotation"), (1, "position")):
            seq = [(t, r3(v.get(b, ZERO)[idx])) for t, v in keys]
            if kind == "position" and b not in ("PRoot",) and all(max(abs(x) for x in s) < 1e-6 for _t, s in seq):
                continue
            if prune and len(seq) > 2:
                keep = [seq[0]]
                for i in range(1, len(seq) - 1):
                    t0, v0 = keep[-1]
                    t1, v1 = seq[i]
                    t2, v2 = seq[i + 1]
                    u = (t1 - t0) / (t2 - t0) if t2 > t0 else 0
                    lin = [a + (c - a) * u for a, c in zip(v0, v2)]
                    if max(abs(x - y) for x, y in zip(lin, v1)) > (0.6 if kind == "rotation" else 0.05):
                        keep.append(seq[i])
                keep.append(seq[-1])
                seq = keep
            const = all(s == seq[0][1] for _t, s in seq)
            if const and loop:
                ch[kind] = seq[0][1]
            elif const:
                ch[kind] = {tkey(0): seq[0][1], tkey(length): seq[0][1]} if length > 0 else seq[0][1]
            else:
                ch[kind] = {tkey(t): s for t, s in seq}
        if ch:
            bones[b] = ch
    c = {"loop": True} if loop is True else ({"loop": "hold_on_last_frame"} if loop == "hold" else {})
    if length > 0:
        c["animation_length"] = round(length, 4)
    c["bones"] = bones
    return c


MEMO = {}       # id(Pose) -> ผล: Pose ตัวเดียวกันในหลายคลิป = ค่าเดียวกันเป๊ะ (ท่าจบไม้ 1 = ท่าเริ่มไม้ 2 / ท่ายืน)
ANCHOR = {}     # key -> ผลดิบของท่ายืน: ท่าตั้งต้นทุกท่า (fixed) แก้ต่อจากท่ายืน -> ทรงแขนชุดเดียวกัน (ไม่สลับข้างตอนเปลี่ยนท่า)


def solve_memo(rig, P, prev=None):
    k = (rig.key, id(P))
    if k not in MEMO:
        if getattr(P, "fixed", False):
            prev = ANCHOR.get(rig.key)
        MEMO[k] = (solve_pose(rig, P, prev), P)
        if getattr(P, "fixed", False) and rig.key not in ANCHOR:
            ANCHOR[rig.key] = MEMO[k][0][2]
    return MEMO[k][0]


def _unwrap(pv, vals, bones):
    """มุมเท่าเดิมแต่เลือกค่า ±360 ที่ใกล้คีย์ก่อนหน้า (กันหมุนอ้อมรอบ)"""
    out = dict(vals)
    for b in bones:
        if b in vals and b in pv:
            r = [x + 360.0 * round((q - x) / 360.0) for x, q in zip(vals[b][0], pv[b][0])]
            out[b] = (r, vals[b][1])
    return out


def lerp_vals(v0, v1, u):
    out = {}
    for b in set(v0) | set(v1):
        a, c = v0.get(b, ZERO), v1.get(b, ZERO)
        out[b] = ([x + (y - x) * u for x, y in zip(a[0], c[0])], [x + (y - x) * u for x, y in zip(a[1], c[1])])
    return out


def _arm_x(rig, v):
    return np.array(list(v["PRightArm1"][0]) + [v["PRightArm2"][0][0]] + list(v[rig.hand][0]), float)


def _slerp(a, b, u):
    a, b = unit(a), unit(b)
    om = math.acos(max(-1.0, min(1.0, float(a @ b))))
    if om < 1e-4:
        return a
    return unit((math.sin((1 - u) * om) * a + math.sin(u * om) * b) / math.sin(om))


def refine(rig, keys, metas=None, max_dev=30.0, depth=1):
    """เช็กช่วงระหว่างคีย์: ถ้ามุม linear ทำให้อาวุธเบี้ยวออกจากทางหมุนตรง (slerp) เกิน max_dev องศา
    -> แทรกคีย์กลาง (แก้ IK ให้ทิศอาวุธอยู่บนทางหมุน) — แทรกเฉพาะช่วงที่จำเป็น"""
    metas = metas or [None] * len(keys)
    out = [(keys[0], metas[0])]
    for i in range(1, len(keys)):
        out += _seg(rig, out[-1], (keys[i], metas[i]), depth, max_dev)
    return [k for k, _m in out]


def _seg(rig, km0, km1, depth, max_dev):
    ((t0, v0), m0), ((t1, v1), m1) = km0, km1
    if depth <= 0 or t1 - t0 < 0.04:
        return [km1]
    vm = lerp_vals(v0, v1, 0.5)
    _G0, A0, _S0 = rig.weapon_frame(rig.fk(v0))
    _G1, A1, _S1 = rig.weapon_frame(rig.fk(v1))
    Gm, Am, _Sm = rig.weapon_frame(rig.fk(vm))
    Ai = _slerp(A0, A1, 0.5)
    dev = math.degrees(math.acos(max(-1.0, min(1.0, float(Am @ Ai)))))
    if dev <= max_dev:
        return [km1]
    x0, x1 = _arm_x(rig, v0), _arm_x(rig, v1)
    prev = (x0 + x1) / 2
    vals, _err, xm = solve_right(rig, vm, Gm, Ai, None, prev=prev)
    vals = _unwrap(v0, vals, rig.bones)
    xm = _arm_x(rig, vals)
    lo, hi = np.minimum(x0, x1) - 25, np.maximum(x0, x1) + 25
    if np.any(xm < lo) or np.any(xm > hi):        # คีย์กลางต้องอยู่ "ระหว่าง" สองข้าง ไม่งั้นแขนแกว่งไปมา -> ไม่แทรก
        return [km1]
    if m0 is not None and m1 is not None and m0.l and m1.l and "on" in m0.l and "on" in m1.l:
        G, A, _S = rig.weapon_frame(rig.fk(vals))
        h = G + A * (m0.l["on"] + m1.l["on"]) / 2
        lp = np.array(list(v0["PLeftArm1"][0]) + [v0["PLeftArm2"][0][0]], float)
        vals, _e, _x = solve_left(rig, vals, h, lp)
    kmm = (((t0 + t1) / 2, vals), None)
    return _seg(rig, km0, kmm, depth - 1, max_dev) + _seg(rig, kmm, km1, depth - 1, max_dev)


def clip_from_poses(rig, seq, length, loop=False, prev=None, smooth=True):
    """seq = [(เวลา, Pose)] -> (คลิป, รายงาน, ผลท่าสุดท้าย)"""
    keys, reps, metas = [], [], []
    for t, P in seq:
        vals, rep, xs = solve_memo(rig, P, prev)
        prev = xs
        if keys and not getattr(P, "fixed", False):
            vals = _unwrap(keys[-1][1], vals, rig.bones)
            MEMO[(rig.key, id(P))] = ((vals, rep, xs), P)          # ใช้ค่าที่คลี่แล้วทุกคลิป (ท่าจบไม้ n = ท่าเริ่มไม้ n+1)
        keys.append((t, vals))
        metas.append(P)
        reps.append((t, rep))
    if smooth and len(keys) > 1:
        keys = refine(rig, keys, metas)
    return make_clip(rig, keys, length, loop), reps, prev


def sample_vals(clip, t):
    return pp.clip_values(clip, t)


def overlay(base, top):
    """คลิป base แล้วเอาช่องของ top ทับ (ไว้เอาขาจากคลิปผู้ใช้ + ตัวบนของเรา)"""
    c = copy.deepcopy(base)
    for b, ch in top.get("bones", {}).items():
        c.setdefault("bones", {})[b] = copy.deepcopy(ch)
    return c


# ═════════════════════════════ ตรวจ ═════════════════════════════

def check_clip(rig, name, clip, ground_ok=False, fps=30):
    """เดินทุกเฟรม: อาวุธทะลุตัว/หัว/ขา/พื้น + มุมกระโดด -> รายการปัญหา"""
    L = float(clip.get("animation_length") or 0) or (pp.key_times(clip)[-1] if pp.key_times(clip) else 0)
    n = max(2, int(L * fps) + 1)
    bad = []
    last = None
    worst = {}
    for i in range(n):
        t = L * i / (n - 1) if n > 1 else 0
        vals = sample_vals(clip, t)
        W = rig.fk(vals)
        pts = rig.weapon_points(W)
        if rig.key != "shield":
            for bx in ("PBody1", "PBody2", "head", "PRightLeg1", "PLeftLeg1"):
                d = depth_in_box(rig, W, bx, pts, shrink=0.6)
                if d > 0.3:
                    worst[bx] = max(worst.get(bx, (0, 0))[0], d), t if d > worst.get(bx, (0, 0))[0] else worst[bx][1]
        g = float(pts[:, 1].min())
        if g < -1.0 and not ground_ok:
            worst["ground"] = (min(worst.get("ground", (0, 0))[0], g), t) if g < worst.get("ground", (0, 0))[0] else worst["ground"]
        # มือ/ศอกทะลุลำตัว
        for arm in ("PRightArm2", "PLeftArm2"):
            d = depth_in_box(rig, W, "PBody2", [W[arm][1]], shrink=0.3)
            if d > 0.3:
                worst["elbow-" + arm] = (d, t)
        # ศอก/เข่าหักกลับ
        for jb, sgn in (("PRightArm2", 1), ("PLeftArm2", 1), ("PRightLeg2", -1), ("PLeftLeg2", -1)):
            v = vals.get(jb, ZERO)[0][0] * sgn
            if v > 1.0:
                worst["bend-" + jb] = (v, t)
        # ฝ่าเท้าจมพื้น
        for side, (up, low, foot) in FOOT.items():
            fy = float(rig.point(W, low, foot)[1])
            if fy < -1.2:
                worst["foot" + side] = (fy, t)
        cur = np.array([x for b in rig.bones for x in vals.get(b, ZERO)[0]], float)
        if last is not None:
            dif = np.abs(cur - last)
            jump = float(dif.max())
            if jump > 40:                       # เกิน 40° ใน 1/30 วิ = เหวี่ยงเร็วผิดปกติ
                worst["fast-" + rig.bones[int(dif.argmax()) // 3]] = (jump, t)
        last = cur
    for k, (v, t) in worst.items():
        bad.append(f"{k} {v:.1f} @{t:.2f}")
    return bad


# ═════════════════════════════ รูปตรวจ ═════════════════════════════

COLORS = dict(pp.COLORS)


def body_polys(rig, W):
    polys = []
    for n, col in COLORS.items():
        b = rig.b.get(n)
        if not b or n not in W:
            continue
        M, O = W[n]
        for lo, hi in b["cubes"]:
            c = [np.array([x, y, z]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
            v = [O + M @ (p - b["pivot"]) for p in c]
            for f in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
                polys.append((col, [v[i] for i in f], n))
    return polys


def weapon_tris(rig, W):
    mesh = rig.load_mesh()
    M, O = W[rig.hand]
    piv = rig.b[rig.hand]["pivot"]
    if not hasattr(rig, "_tris"):
        tex = np.asarray(mesh.texture.convert("RGBA"))
        th, tw = tex.shape[:2]
        tris = []
        for f in mesh.faces:
            ids = [pi for pi, _ui in f]
            uv = np.array([mesh.uvs[ui] for _pi, ui in f]).mean(0)
            px = tex[min(th - 1, max(0, int((1 - uv[1]) * th))), min(tw - 1, max(0, int(uv[0] * tw)))]
            col = tuple(int(c) for c in px[:3]) if px[3] > 20 else (120, 120, 130)
            col = tuple(max(c, 55) for c in col)
            for j in range(1, len(ids) - 1):
                tris.append((col, (ids[0], ids[j], ids[j + 1])))
        rig._tris = tris
    Wp = (rig.mesh_bb - piv) @ M.T + O
    return [(col, [Wp[i] for i in ids]) for col, ids in rig._tris]


def render_strip(rig, clips, path, n=6, views=("3/4",), scale=2.7, times=None, cw=230, ch=300):
    from PIL import Image, ImageDraw
    import weapons5_preview as wp
    V = {"3/4": pp.cam_view(35, 18), "front": pp.VIEWS["หน้า"], "side": pp.VIEWS["ข้างขวา"], "top": pp.VIEWS["บน"],
         "back34": pp.cam_view(150, 18), "left34": pp.cam_view(-45, 18)}
    rows = []
    for name, clip in clips:
        L = float(clip.get("animation_length") or 0) or (pp.key_times(clip)[-1] if pp.key_times(clip) else 0)
        ts = times or ([round(L * k / (n - 1), 3) for k in range(n)] if L > 0 and n > 1 else [0.0])
        for vn in views:
            img = Image.new("RGB", (cw * len(ts), ch + 18), (246, 246, 240))
            d = ImageDraw.Draw(img)
            d.text((5, 3), f"{name} [{vn}] L={L}", fill=(0, 0, 0))
            for j, t in enumerate(ts):
                W = rig.fk(sample_vals(clip, t))
                box = (j * cw, 18, (j + 1) * cw, 18 + ch)
                d.rectangle(box, outline=(205, 205, 205))
                d.text((box[0] + 4, box[1] + 3), f"{t:.2f}", fill=(70, 70, 70))
                wp.draw(img, box, body_polys(rig, W), weapon_tris(rig, W), V[vn], scale)
            rows.append(img)
    Wd = max(r.width for r in rows)
    out = Image.new("RGB", (Wd, sum(r.height for r in rows)), (255, 255, 255))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height
    out.save(path)
    return path


# ═════════════════════════════ ชุดท่าเดิน (ขาจากคลิปดาบ Gothic ของผู้ใช้) ═════════════════════════════

LEG_BONES = ["PRightLeg1", "PRightLeg2", "PLeftLeg1", "PLeftLeg2"]
_USER = {}


def user_move(tag="Gothic"):
    """คลิปท่าเดินของผู้ใช้ (จังหวะขา/ตัวขึ้นลงที่ผู้ใช้ทำเอง) — ค่าเริ่ม = ดาบ Gothic / เคียว = ท่าเดินเคียวของผู้ใช้เอง (แพ็กหลัก)"""
    if tag not in _USER:
        _USER[tag] = {k.replace(CLIP, ""): v for k, v in jsonc.load(str(ANIM / f"{tag}-Move-EpicFight.animation.json"))["animations"].items()}
    return _USER[tag]


def with_user_legs(mine, user_name, root_rot=True):
    """คลิปของเรา + ขาและ PRoot.position (+ PRoot.rotation ถ้ามี) จากคลิปผู้ใช้ (ชื่อ "Walk-Gothic" -> ไฟล์ Gothic-Move)"""
    u = user_move(user_name.rsplit("-", 1)[1])[user_name]
    c = copy.deepcopy(mine)
    for b in LEG_BONES:
        if b in u["bones"]:
            c["bones"][b] = copy.deepcopy(u["bones"][b])
    if "PRoot" in u["bones"]:
        for ch in ("position",) + (("rotation",) if root_rot else ()):
            if ch in u["bones"]["PRoot"]:
                c["bones"].setdefault("PRoot", {})[ch] = copy.deepcopy(u["bones"]["PRoot"][ch])
    c.pop("animation_length", None)
    for k in ("loop", "animation_length"):
        if k in u:
            c[k] = u[k]
    return c


def bridge(rig, a, ta, b, tb, length):
    """คลิปเชื่อม 2 คีย์: ท่าของคลิป a ที่เวลา ta -> ท่าของคลิป b ที่เวลา tb (แบบ Walk-Start / Walk-End ของผู้ใช้)"""
    va, vb = sample_vals(a, ta), sample_vals(b, tb)
    return make_clip(rig, refine(rig, [(0.0, va), (length, vb)]), length, loop="hold")


def hold_clips(rig, D):
    """ชุดท่าเดินทั้งหมดของอาวุธ 1 ชิ้น จากท่าหลักใน D (dict ของ Pose) -> {ชื่อคลิป(ไม่มี tag): คลิป}"""
    out = {}
    S = D["stand"]
    yaw, x, y, z = S.root
    breath = S.but(root=(yaw, x, y - 0.35, z), b1=tuple(np.add(S.b1, (1.2, 0, 0))))      # หายใจ: ตัวลง 0.35 กลางคลิป
    out["Stand"], _r, _p = clip_from_poses(rig, [(0.0, S), (0.7, breath), (1.4, S)], 1.4, loop=True)
    out["Jump"], _r, _p = clip_from_poses(rig, [(0.0, D["jump"])], 0, loop=True)
    src = rig.w.get("legs_from", "Gothic")              # ขาจากคลิปของผู้ใช้ชุดไหน (เคียว = ท่าเดินเคียวที่ผู้ใช้ทำเอง)

    def ulen(n, default):
        c = user_move(src).get(f"{n}-{src}", {})
        return float(c.get("animation_length") or 0) or default

    Wk = D["walk"]                                       # เดิน: ตัวบนคงที่ + มือซ้ายแกว่งตามขา (ขาผู้ใช้: 0 = ขาซ้ายหน้า)
    sw = D.get("walk_swing", 0)
    LW = ulen("Walk", 1.2)
    if sw and Wk.l and "ang" in Wk.l:
        la = Wk.l["ang"]
        A0 = Wk.but(l=dict(ang={**la, "PLeftArm1": list(np.add(la["PLeftArm1"], (sw, 0, 0)))}))
        A1 = Wk.but(l=dict(ang={**la, "PLeftArm1": list(np.add(la["PLeftArm1"], (-sw, 0, 0)))}))
        walk, _r, _p = clip_from_poses(rig, [(0.0, A0), (LW / 2, A1), (LW, A0)], LW, loop=True)
    else:
        walk, _r, _p = clip_from_poses(rig, [(0.0, Wk), (LW, Wk)], LW, loop=True)
    out["Walk"] = with_user_legs(walk, f"Walk-{src}")
    LR = ulen("Run", 0.5833)
    run, _r, _p = clip_from_poses(rig, [(0.0, D["run"]), (LR, D["run"])], LR, loop=True)
    out["Run"] = with_user_legs(run, f"Run-{src}", root_rot=False)
    cr, _r, _p = clip_from_poses(rig, [(0.0, D["crouch"])], 0, loop=True)
    out["Crouch"] = with_user_legs(cr, f"Crouch-{src}", root_rot=False)
    LC = ulen("Crouch-Walk", 1.5)
    cw_, _r, _p = clip_from_poses(rig, [(0.0, D["crouch"]), (LC, D["crouch"])], LC, loop=True)
    out["Crouch-Walk"] = with_user_legs(cw_, f"Crouch-Walk-{src}", root_rot=False)
    LS = ulen("swim", 1.0)
    sm, _r, _p = clip_from_poses(rig, [(0.0, D["swim"]), (LS, D["swim"])], LS, loop=True)
    out["swim"] = with_user_legs(sm, f"swim-{src}")
    for n, (a, b) in {"Walk-Start": ("Stand", "Walk"), "Walk-End": ("Walk", "Stand"), "Run-Start": ("Stand", "Run"),
                      "Run-End": ("Run", "Stand"), "Stand-Crouch": ("Stand", "Crouch"), "Crouch-Stand": ("Crouch", "Stand"),
                      "Crouch-Walk-Start": ("Crouch-Walk", "Crouch"), "Crouch-Walk-End": ("Crouch", "Crouch-Walk"),
                      "swim-Start": ("Stand", "swim"), "swim-End": ("swim", "Stand")}.items():
        out[n] = bridge(rig, out[a], 0.0, out[b], 0.0, 0.2)
    H = {k: D[k] for k in ("hurt1", "hurt2", "hurt3") if k in D} or hurt_poses(rig, S)
    for n, L, k in (("Damaged-first", 0.5, "hurt1"), ("Damaged-Sec", 0.5, "hurt2"), ("Damaged-third", 0.6, "hurt3")):
        out[n], _r, _p = clip_from_poses(rig, [(0.0, S), (0.1, H[k]), (L, S)], L, loop="hold")      # ยืน -> สะดุ้ง -> ยืน
    return out


def hurt_poses(rig, S):
    """ท่าสะดุ้งโดนตี 3 แบบจากท่ายืน (ตัวเอนหลัง / บิด / ถอยหลัง) — จุดจับตามลำตัว / ทิศอาวุธคงตามท่ายืน (โลก)
    (ของยาวไม่จิ้มพื้นตอนตัวเอน)"""
    vals, _rep, _xs = solve_memo(rig, S)
    W = rig.fk(vals)
    _G, A, Sd = rig.weapon_frame(W)
    w = dict(S.w, a=tuple(A), s=tuple(Sd), aframe="world") if S.w else None
    yaw, x, y, z = S.root
    b1 = np.asarray(S.b1, float)
    return {"hurt1": S.but(b1=tuple(b1 + (-14, 0, 0)), b2=(-6, 0, 0), look=(0, -12), w=w, fixed=True),
            "hurt2": S.but(b1=tuple(b1 + (-8, -14, 5)), b2=(-5, 0, 0), look=(12, -8), w=w, fixed=True),
            "hurt3": S.but(root=(yaw, x, y - 0.6, z + 1.6), b1=tuple(b1 + (-20, 6, 0)), b2=(-8, 0, 0), look=(0, -15), w=w,
                           fixed=True)}


def attack_clips(rig, D):
    """ท่าตี: D["atk"] = {n: (ยาว, [(เวลา, Pose)])} / ท่าเก็บท่า End-n = ท่าสุดท้ายของไม้ n -> (ท่ากลาง) -> ท่ายืน"""
    out, reps = {}, {}
    prev = None
    S = D["stand"]
    for n, (L, seq) in D["atk"].items():
        c, rep, prev_n = clip_from_poses(rig, seq, L, loop="hold", prev=prev)
        out[f"Attack-{n}"] = c
        reps[f"Attack-{n}"] = rep
        LE, mid = D["atk_end"][n]
        eseq = [(0.0, seq[-1][1])] + ([(round(LE * 0.55, 3), mid)] if mid is not None else []) + [(LE, S)]
        out[f"Attack-End-{n}"], reps[f"Attack-End-{n}"], _p = clip_from_poses(rig, eseq, LE, loop="hold", prev=prev_n)
        prev = prev_n
    return out, reps


# ═════════════════════════════ ท่าของแต่ละชิ้น ═════════════════════════════
#   พิกัด (แกน Blockbench): +x = ขวามือตัวละคร / +y = ขึ้น / -z = ข้างหน้า / พื้น y = 0 / ไหล่ขวา (5, 22, 0) แขนเอื้อม ~8.5
#   w.g / w.a / l.h = กรอบลำตัว (PBody2 ตอนยืนตรง) ถ้าไม่บอก / aframe="world" = ทิศเทียบโลก (ตัวบิดแล้วอาวุธยังชี้ทางเดิม)
#   l.on = มือซ้ายจับด้ามที่ระยะเท่านี้ตามแกนอาวุธจากมือขวา (ลบ = ฝั่งโคน)

def design_reigirisu():
    """Reigirisu — ดาบยักษ์ใบยาว 46 px (ยาวกว่าตัว): ยืนลากดาบไว้ข้างหลังขวา (waki-gamae) / ฟันกวาดขวา->ซ้าย /
    ตวัดกลับซ้าย->ขวาขึ้นบน / ยกเหนือหัวสองมือฟันลงพร้อมก้าว"""
    FEET = {"R": (3.2, 1.5), "L": (-2.4, -2.2)}
    CARRY = dict(g=(5.5, 21.5, -4.0), a=(0.15, 0.45, 1.0))           # ดาบพาดบ่าขวา ใบชี้หลัง-ขึ้น
    LREL = dict(ang={"PLeftArm1": [-8, 0, -7], "PLeftArm2": [-22, 0, 0]})
    S = Pose(root=(18, 0, -0.8, 0), b1=(4, 0, 0), feet=FEET, w=CARRY, l=LREL, fixed=True)
    D = {"stand": S, "walk_swing": 12,
         "walk": Pose(b1=(3, 6, 0), b2=(3, 0, 0), w=CARRY, l=LREL, fixed=True),
         "run": Pose(b1=(30, 0, 0), b2=(10, 0, 0), w=dict(CARRY, a=(0.15, 0.2, 1.0)),
                     l=dict(ang={"PLeftArm1": [25, 0, -12], "PLeftArm2": [-55, 0, 0]}), fixed=True),
         "crouch": Pose(b1=(8, 0, 0), b2=(12, 0, 0), w=CARRY, l=LREL, fixed=True),
         "swim": Pose(w=dict(g=(5.5, 20.5, -3.0), a=(0.1, 0.1, 1.0)), l=dict(ang={"PLeftArm1": [12, 0, -6], "PLeftArm2": [-10, 0, 0]}),
                      head=(-40, 0, 0), fixed=True),
         "jump": Pose(root=(12, 0, 0, 0), b1=(5, 0, 0), legs={"PRightLeg1": [-28, 0, 0], "PRightLeg2": [50, 0, 0],
                                                            "PLeftLeg1": [-8, 0, 0], "PLeftLeg2": [35, 0, 0]},
                      w=CARRY, l=dict(ang={"PLeftArm1": [-20, 0, -18], "PLeftArm2": [-30, 0, 0]}), fixed=True)}
    # ไม้ 1: ยกดาบเหนือบ่า -> ฟันเฉียงลงจากขวาบนไปซ้ายล่าง (ใบผ่านหน้าตัว)
    a1_end = Pose(root=(-20, 0, -1.8, -0.8), b1=(14, -22, 0), feet=FEET, w=dict(g=(1.0, 16.5, -5.0), a=(-0.8, -0.05, 0.6), aframe="world"),
                  l=dict(ang={"PLeftArm1": [20, 0, -30], "PLeftArm2": [-30, 0, 0]}))
    A1 = [(0.0, S),
          (0.12, Pose(root=(30, 0, -1.0, 0), b1=(-4, 12, 0), feet=FEET, w=dict(g=(5.5, 26.0, -2.5), a=(0.3, 0.75, 0.6)),
                      l=dict(ang={"PLeftArm1": [-30, 0, -20], "PLeftArm2": [-40, 0, 0]}))),
          (0.24, Pose(root=(-5, 0, -1.8, -0.8), b1=(14, -18, 0), feet=FEET, w=dict(g=(2.5, 18.5, -6.8), a=(-0.75, -0.12, -0.6), aframe="world"),
                      l=dict(ang={"PLeftArm1": [15, 0, -45], "PLeftArm2": [-15, 0, 0]}))),
          (0.5, a1_end)]
    # ไม้ 2: ตวัดกลับจากซ้ายล่างขึ้นขวาบน
    a2_end = Pose(root=(25, 0, -0.8, -1.2), b1=(-4, 22, 0), feet=FEET, w=dict(g=(6.0, 26.0, -4.0), a=(0.45, 0.85, 0.3), aframe="world"),
                  l=dict(ang={"PLeftArm1": [-30, 0, -20], "PLeftArm2": [-45, 0, 0]}))
    A2 = [(0.0, a1_end),
          (0.12, Pose(root=(-30, 0, -2.0, -0.8), b1=(16, -26, 0), feet=FEET, w=dict(g=(1.5, 16.5, -4.5), a=(-0.6, -0.08, 0.8), aframe="world"),
                      l=dict(ang={"PLeftArm1": [20, 0, -20], "PLeftArm2": [-40, 0, 0]}))),
          (0.2, Pose(root=(-8, 0, -1.6, -1.0), b1=(10, -4, 0), feet=FEET, w=dict(g=(3.0, 18.0, -7.0), a=(-0.35, 0.0, -0.95), aframe="world"),
                     l=dict(ang={"PLeftArm1": [0, 0, -30], "PLeftArm2": [-35, 0, 0]}))),
          (0.26, Pose(root=(12, 0, -1.2, -1.2), b1=(4, 18, 0), feet=FEET, w=dict(g=(5.0, 21.5, -8.0), a=(0.7, 0.45, -0.55), aframe="world"),
                      l=dict(ang={"PLeftArm1": [-20, 0, -30], "PLeftArm2": [-30, 0, 0]}))),
          (0.5, a2_end)]
    # ไม้ 3: สองมือยกเหนือหัว -> ก้าวเท้าซ้ายฟันลงข้างหน้า
    F3 = {"R": (3.2, 1.5), "L": (-2.4, -6.0)}
    strike3 = Pose(root=(0, 0, -3.0, -2.5), b1=(30, 0, 0), b2=(8, 0, 0), feet=F3,
                   w=dict(g=(1.5, 18.0, -6.5), a=(0, -0.06, -1), aframe="world"), l=dict(on=-2.5))
    a3_end = strike3.but(root=(0, 0, -2.6, -2.5))
    A3 = [(0.0, a2_end),
          (0.32, Pose(root=(5, 0, -0.4, -0.5), b1=(-12, 4, 0), b2=(-4, 0, 0), feet=FEET,
                      w=dict(g=(2.5, 28.0, -5.0), a=(0.15, 0.9, 0.4)), l=dict(on=-2.5), look=(0, -10))),
          (0.46, strike3), (0.75, a3_end)]
    up1 = Pose(root=(5, 0, -1.2, 0), b1=(2, -5, 0), feet=FEET, w=dict(g=(4.0, 22.0, -6.0), a=(0.05, 1.0, -0.1), aframe="world"), l=LREL)
    up3 = Pose(root=(5, 0, -1.4, -1.0), b1=(6, 0, 0), feet=FEET, w=dict(g=(4.5, 21.5, -6.5), a=(0.05, 1.0, 0.1), aframe="world"), l=LREL)
    D["atk"] = {1: (0.5, A1), 2: (0.5, A2), 3: (0.75, A3)}
    D["atk_end"] = {1: (0.4, up1), 2: (0.4, None), 3: (0.45, up3)}
    return D


def design_guitar():
    """Guitasyckle — กีตาร์เคียว (ด้ามยาว + หัวกีตาร์ติดใบเคียวใหญ่): ยืนพาดบ่าขวาสองมือ /
    ไม้ 1 เหวี่ยงใหญ่ขวา->ซ้าย / ไม้ 2 ตวัดกลับ / ไม้ 3 ยกเหนือหัวทุบลงพื้น (ถึงพื้น 0.85 วิ ตรงเอฟเฟกต์ฟาดพื้นของขวาน)"""
    FEET = {"R": (3.0, 1.2), "L": (-2.4, -2.0)}
    # พาดบ่าขวา: มือจับด้ามระดับอก (แขนท่อนล่างชี้หน้า) หัวกีตาร์+ใบเคียวพิงบ่าชี้ขึ้นหลัง
    CARRY = dict(g=(6.0, 17.5, -5.0), a=(0.1, 0.5, 0.86))
    LFREE = dict(ang={"PLeftArm1": [-10, 0, -8], "PLeftArm2": [-25, 0, 0]})
    HOLD2 = LFREE
    S = Pose(root=(10, 0, -0.6, 0), b1=(3, 0, 0), feet=FEET, w=CARRY, l=HOLD2, fixed=True)
    D = {"stand": S, "walk_swing": 12,
         "walk": Pose(b1=(3, 5, 0), b2=(2, 0, 0), w=CARRY, l=HOLD2, fixed=True),
         "run": Pose(b1=(28, 0, 0), b2=(10, 0, 0), w=dict(CARRY, a=(0.1, 0.45, 0.9), aframe="world"),
                     l=dict(ang={"PLeftArm1": [30, 0, -10], "PLeftArm2": [-60, 0, 0]}), fixed=True),
         "crouch": Pose(b1=(8, 0, 0), b2=(12, 0, 0), w=dict(CARRY, g=(6.0, 19.0, -5.0), a=(0.1, 0.5, 0.86), aframe="world"),
                        l=HOLD2, fixed=True),
         "swim": Pose(w=dict(g=(6.0, 14.5, 0.5), a=(0.05, -1.0, 0.2)), l=LFREE, head=(-40, 0, 0), fixed=True),
         "jump": Pose(root=(10, 0, 0, 0), b1=(5, 0, 0), legs={"PRightLeg1": [-28, 0, 0], "PRightLeg2": [50, 0, 0],
                                                            "PLeftLeg1": [-8, 0, 0], "PLeftLeg2": [35, 0, 0]},
                      w=CARRY, l=HOLD2, fixed=True)}
    a1_end = Pose(root=(-35, 0, -1.8, -1.0), b1=(8, -28, 0), feet=FEET, w=dict(g=(1.0, 18.5, -6.0), a=(-0.75, -0.1, 0.65), aframe="world"),
                  l=dict(ang={"PLeftArm1": [25, 0, -30], "PLeftArm2": [-30, 0, 0]}))
    A1 = [(0.0, S),
          (0.35, Pose(root=(42, 0, -1.6, 0), b1=(4, 18, 0), feet=FEET, w=dict(g=(7.5, 22.5, -1.0), a=(0.55, 0.35, 0.75)),
                      l=dict(ang={"PLeftArm1": [-50, 0, -25], "PLeftArm2": [-35, 0, 0]}))),
          # กลางวง: หัวกีตาร์กวาดแนวนอนผ่านขวาหน้า (ไม่ให้มุมข้อมือพาหัวจิกลงพื้นระหว่างคีย์)
          (0.43, Pose(root=(18, 0, -1.8, -0.5), b1=(8, 0, 0), feet=FEET, w=dict(g=(6.0, 20.0, -6.0), a=(0.75, 0.05, -0.65), aframe="world"),
                      l=dict(ang={"PLeftArm1": [-10, 0, -40], "PLeftArm2": [-25, 0, 0]}))),
          (0.5, Pose(root=(-5, 0, -2.0, -1.0), b1=(10, -20, 0), feet=FEET, w=dict(g=(3.0, 19.5, -7.0), a=(-0.8, -0.05, -0.6), aframe="world"),
                     l=dict(ang={"PLeftArm1": [20, 0, -40], "PLeftArm2": [-20, 0, 0]}))),
          (0.8, a1_end)]
    a2_end = Pose(root=(32, 0, -1.6, -1.2), b1=(6, 25, 0), feet=FEET, w=dict(g=(6.5, 20.0, -4.5), a=(0.75, 0.1, 0.65), aframe="world"),
                  l=dict(ang={"PLeftArm1": [-35, 0, -20], "PLeftArm2": [-40, 0, 0]}))
    A2 = [(0.0, a1_end),
          (0.06, Pose(root=(-15, 0, -1.8, -1.1), b1=(8, -5, 0), feet=FEET, w=dict(g=(2.5, 20.0, -7.0), a=(-0.75, 0.05, -0.65), aframe="world"),
                      l=dict(ang={"PLeftArm1": [20, 0, -35], "PLeftArm2": [-25, 0, 0]}))),
          (0.12, Pose(root=(8, 0, -1.8, -1.2), b1=(8, 15, 0), feet=FEET, w=dict(g=(4.5, 19.5, -7.5), a=(0.85, 0.05, -0.5), aframe="world"),
                      l=dict(ang={"PLeftArm1": [10, 0, -35], "PLeftArm2": [-25, 0, 0]}))),
          (0.3, a2_end)]
    F3 = {"R": (3.0, 1.5), "L": (-2.4, -6.5)}
    slam = Pose(root=(0, 0, -3.5, -2.5), b1=(35, 0, 0), b2=(10, 0, 0), feet=F3,
                w=dict(g=(2.0, 18.0, -6.5), a=(0, -0.55, -0.83), aframe="world"),
                l=dict(ang={"PLeftArm1": [-40, 0, -30], "PLeftArm2": [-20, 0, 0]}))
    A3 = [(0.0, a2_end),
          (0.55, Pose(root=(8, 0, -0.4, 0), b1=(-14, 6, 0), b2=(-4, 0, 0), feet=FEET, w=dict(g=(2.5, 28.0, -4.5), a=(0.05, 0.55, 0.85)),
                      l=dict(ang={"PLeftArm1": [-150, 0, -20], "PLeftArm2": [-30, 0, 0]}), look=(0, -10))),
          (0.85, slam), (0.9, slam)]
    up = Pose(root=(5, 0, -1.0, -0.5), b1=(3, 0, 0), feet=FEET, w=dict(g=(5.0, 21.5, -6.0), a=(0.05, 0.95, 0.3), aframe="world"), l=LFREE)
    D["atk"] = {1: (0.8, A1), 2: (0.3, A2), 3: (0.9, A3)}
    D["atk_end"] = {1: (0.4, up), 2: (0.3, up), 3: (0.2917, None)}     # เก็บท่า: ยกหัวกีตาร์ตั้งขึ้นก่อนพาดบ่า (ไม่กวาดพื้น)
    return D


def design_lance():
    """Spear (Lance) — หอกแทง: ยืนตั้งการ์ดสองมือ (มือขวาโคนข้างสะโพก มือซ้ายหน้าบนด้าม ปลายหอกชี้หน้าเฉียงขึ้น) /
    ไม้ 1 แทงตรง / ไม้ 2 แทงสูง / ไม้ 3 ง้างลึกแล้วพุ่งแทงก้าวยาว"""
    # ตัวหันข้าง 55° (ไหล่ซ้ายนำ) -> หอกพาดหน้าตัวจากสะโพกขวาไปซ้ายหน้า มือซ้ายเอื้อมถึงด้าม (สัดส่วนไหล่กว้าง แขนสั้นแบบ Minecraft)
    FEET = {"R": (3.0, 2.5), "L": (-1.0, -3.5)}
    GUARD = dict(g=(4.0, 16.0, -2.0), a=(0, 0.2, -1), aframe="world")
    S = Pose(root=(55, 0, -1.0, 0), b1=(4, 0, 0), feet=FEET, w=GUARD, l=dict(on=6), fixed=True)
    D = {"stand": S,
         "walk": Pose(b1=(3, 35, 0), b2=(2, 0, 0), w=dict(GUARD, a=(0, 0.15, -1)), l=dict(on=6), fixed=True),
         "run": Pose(b1=(28, 0, 0), b2=(10, 0, 0), w=dict(g=(6.0, 15.5, -2.0), a=(0, -0.25, -1), aframe="world"),
                     l=dict(ang={"PLeftArm1": [30, 0, -10], "PLeftArm2": [-60, 0, 0]}), fixed=True),
         "crouch": Pose(b1=(8, 40, 0), b2=(12, 0, 0), w=dict(GUARD, a=(0, 0.1, -1)), l=dict(on=6), fixed=True),
         "swim": Pose(w=dict(g=(6.0, 14.5, 0.5), a=(0.05, -1.0, 0.2)), l=dict(ang={"PLeftArm1": [12, 0, -6], "PLeftArm2": [-10, 0, 0]}),
                      head=(-40, 0, 0), fixed=True),
         "jump": Pose(root=(50, 0, 0, 0), b1=(5, 0, 0), legs={"PRightLeg1": [-10, 0, 0], "PRightLeg2": [40, 0, 0],
                                                            "PLeftLeg1": [-30, 0, 0], "PLeftLeg2": [50, 0, 0]},
                      w=GUARD, l=dict(on=6), fixed=True)}
    FT = {"R": (3.0, 2.5), "L": (-1.0, -5.5)}
    a1_end = Pose(root=(35, 0, -1.8, -2.0), b1=(14, 0, 0), feet=FT, w=dict(g=(2.5, 18.5, -6.5), a=(0, 0.1, -1), aframe="world"),
                  l=dict(on=4.5))
    A1 = [(0.0, S),
          (0.1, Pose(root=(58, 0, -1.4, 0.6), b1=(-4, 4, 0), feet=FEET, w=dict(g=(5.0, 15.5, 0.5), a=(0, 0.15, -1), aframe="world"),
                     l=dict(on=6.5))),
          (0.22, a1_end), (0.5, a1_end.but(root=(37, 0, -1.6, -1.8)))]
    a1_hold = A1[-1][1]
    FT2 = {"R": (3.0, 2.5), "L": (-1.0, -6.0)}
    a2_hit = Pose(root=(30, 0, -1.0, -2.5), b1=(8, 0, 0), feet=FT2, w=dict(g=(2.5, 21.0, -7.0), a=(0, 0.35, -1), aframe="world"),
                  l=dict(on=4.5))
    A2 = [(0.0, a1_hold),
          (0.12, Pose(root=(55, 0, -1.4, -0.8), b1=(-2, 6, 0), feet=FT, w=dict(g=(5.0, 16.5, 0.0), a=(0, 0.3, -1), aframe="world"),
                      l=dict(on=6.5))),
          (0.25, a2_hit), (0.5, a2_hit.but(root=(31, 0, -1.0, -2.3)))]
    a2_hold = A2[-1][1]
    FL = {"R": (3.0, 2.0), "L": (-1.0, -10.5)}
    lunge = Pose(root=(35, 0, -3.5, -6.0), b1=(22, 0, 0), feet=FL, w=dict(g=(2.5, 19.0, -7.0), a=(0, 0.02, -1), aframe="world"),
                 l=dict(on=4.0))
    A3 = [(0.0, a2_hold),
          (0.4, Pose(root=(70, 0, -2.6, 1.0), b1=(-6, 10, 0), feet={"R": (3.0, 3.0), "L": (-1.0, -4.5)},
                     w=dict(g=(5.5, 16.5, 2.5), a=(0, 0.05, -1), aframe="world"), l=dict(on=6.5))),
          (0.55, lunge), (0.85, lunge),
          (1.1, Pose(root=(45, 0, -2.5, -5.0), b1=(12, 0, 0), feet=FL, w=dict(g=(4.0, 17.5, -4.5), a=(0, 0.1, -1), aframe="world"),
                     l=dict(on=6)))]
    D["atk"] = {1: (0.5, A1), 2: (0.5, A2), 3: (1.1, A3)}
    D["atk_end"] = {1: (0.2, None), 2: (0.3, None), 3: (0.4, None)}
    return D


def design_shield():
    """Aegis Shield — โล่ใหญ่ 34.6 px (สูงกว่าตัว): ยืนตั้งโล่หน้าขวา หน้าโล่หันหน้า / มือซ้ายกำหมัดข้างเอว /
    ไม้ 1 กระแทกตรง / ไม้ 2 ปัดขวา->ซ้าย / ไม้ 3 ยกเหนือหัวทุบขอบโล่ลงพื้น / ยกโล่กัน = บังกลางตัว (เลเยอร์แขน)"""
    FEET = {"R": (3.0, 1.0), "L": (-2.4, -2.0)}
    FIST = dict(ang={"PLeftArm1": [-15, 0, -8], "PLeftArm2": [-60, 0, 0]})
    HOLD = dict(g=(8.5, 18.5, -3.0), a=(0, 1, 0.05), s=(0.85, 0, -0.5))       # ถือข้างตัวขวา หน้าโล่หันออกเฉียงหน้า
    S = Pose(root=(0, 0, -0.5, 0), b1=(3, 0, 0), feet=FEET, w=HOLD, l=FIST, fixed=True)
    D = {"stand": S, "walk_swing": 8,
         "walk": Pose(b1=(3, 0, 0), b2=(2, 0, 0), w=HOLD, l=FIST, fixed=True),
         "run": Pose(b1=(28, 0, 0), b2=(10, 0, 0), w=dict(g=(8.0, 24.5, -1.0), a=(0, 1, 0), s=(1, 0, -0.3), aframe="world"),
                     l=dict(ang={"PLeftArm1": [30, 0, -10], "PLeftArm2": [-60, 0, 0]}), fixed=True),
         "crouch": Pose(b1=(8, 0, 0), b2=(12, 0, 0), w=dict(g=(5.5, 24.0, -6.5), a=(0, 1, 0.3), s=(0.2, 0, -1), aframe="world"),
                        l=FIST, fixed=True),
         "swim": Pose(w=dict(g=(7.0, 16.5, 0.5), a=(0, -1, 0.1), s=(1, 0, 0)), l=dict(ang={"PLeftArm1": [12, 0, -6], "PLeftArm2": [-10, 0, 0]}),
                      head=(-40, 0, 0), fixed=True),
         "jump": Pose(root=(0, 0, 0, 0), b1=(5, 0, 0), legs={"PRightLeg1": [-28, 0, 0], "PRightLeg2": [50, 0, 0],
                                                           "PLeftLeg1": [-8, 0, 0], "PLeftLeg2": [35, 0, 0]},
                      w=HOLD, l=FIST, fixed=True)}
    FB = {"R": (3.0, 1.0), "L": (-2.2, -5.0)}
    bash = Pose(root=(5, 0, -1.0, -2.0), b1=(14, -8, 0), feet=FB, w=dict(g=(4.5, 20.5, -8.0), a=(0, 1, 0.1), s=(0, 0, -1), aframe="world"),
                l=dict(ang={"PLeftArm1": [20, 0, -15], "PLeftArm2": [-50, 0, 0]}))
    A1 = [(0.0, S),
          (0.12, Pose(root=(25, 0, -1.2, 0.5), b1=(-4, 12, 0), feet=FEET, w=dict(g=(7.0, 19.0, -2.5), a=(0, 1, 0), s=(0.5, 0, -1)),
                      l=dict(ang={"PLeftArm1": [-20, 0, -10], "PLeftArm2": [-80, 0, 0]}))),
          (0.24, bash), (0.4, bash)]
    swipe_end = Pose(root=(-20, 0, -1.7, -1.5), b1=(8, -25, 0), feet=FB,
                     w=dict(g=(1.5, 19.5, -7.0), a=(0, 1, 0.05), s=(-0.7, 0, -0.7), aframe="world"),
                     l=dict(ang={"PLeftArm1": [25, 0, -25], "PLeftArm2": [-40, 0, 0]}))
    A2 = [(0.0, bash),
          (0.18, Pose(root=(35, 0, -1.4, -1.0), b1=(4, 18, 0), feet=FB, w=dict(g=(8.5, 19.5, -3.0), a=(0, 1, 0), s=(1, 0, -0.3)),
                      l=dict(ang={"PLeftArm1": [-30, 0, -20], "PLeftArm2": [-70, 0, 0]}))),
          (0.32, Pose(root=(-15, 0, -1.8, -1.5), b1=(10, -22, 0), feet=FB,
                      w=dict(g=(1.5, 19.5, -7.0), a=(0, 1, 0.05), s=(-0.7, 0, -0.7), aframe="world"),
                      l=dict(ang={"PLeftArm1": [20, 0, -30], "PLeftArm2": [-40, 0, 0]}))),
          (0.5, swipe_end)]
    F3 = {"R": (3.0, 1.0), "L": (-2.2, -6.0)}
    slam = Pose(root=(0, 0, -3.0, -2.5), b1=(28, 0, 0), b2=(8, 0, 0), feet=F3,
                w=dict(g=(3.0, 19.0, -7.0), a=(0, 1, 0.05), s=(0, 0, -1), aframe="world"),
                l=dict(ang={"PLeftArm1": [-30, 0, -20], "PLeftArm2": [-60, 0, 0]}))
    A3 = [(0.0, swipe_end),
          (0.3, Pose(root=(10, 0, -0.4, -0.5), b1=(-12, 5, 0), feet=FB,
                     w=dict(g=(4.0, 28.5, -3.5), a=(0, 0.8, 0.6), s=(0, 0.6, -0.8), aframe="world"),
                     l=dict(ang={"PLeftArm1": [-40, 0, -25], "PLeftArm2": [-70, 0, 0]}), look=(0, -10))),
          (0.45, slam), (0.6, slam)]
    D["atk"] = {1: (0.4, A1), 2: (0.5, A2), 3: (0.6, A3)}
    D["atk_end"] = {1: (0.4, None), 2: (0.4, None), 3: (0.45, None)}

    def block(rig):
        """ยกโล่กัน (เลเยอร์แขน mb_arm_layer, override): แขน + ลำตัวหันตรง (ไม่แตะขา -> เดินไปยกไปได้)"""
        B = Pose(root=(0, 0, 0, 0), b1=(6, 0, 0), w=dict(g=(2.5, 19.5, -6.5), a=(0, 1, 0.05), s=(0, 0, -1), aframe="world"),
                 l=dict(ang={"PLeftArm1": [-25, 8, -12], "PLeftArm2": [-55, 0, 0]}), look=(0, -6))
        C = Pose(root=(0, 0, 0, 0), b1=S.b1, w=HOLD, l=FIST, look=(0, 0), fixed=True)
        bones = ["PRightArm1", "PRightArm2", "PLeftArm1", "PLeftArm2", "PBody1", "PBody2", "PHead"] + rig.hand_bones
        out = {}
        for nm, seq, L in (("Shield-Block", [(0.0, C), (0.2, B)], 0.2), ("Shield-Block-End", [(0.0, B), (0.25, C)], 0.25)):
            c, _r, _p = clip_from_poses(rig, seq, L, loop="hold")
            rr = {"0.0": [0, 0, 0], tkey(L): [0, 0, 0]}
            c["bones"] = {b: {"rotation": c["bones"][b]["rotation"]} for b in bones}
            c["bones"]["PRoot"] = {"rotation": rr}
            c["override_previous_animation"] = True
            out[nm] = c
        return out
    D["extra_clips"] = block
    return D


def design_scythe():
    """(11 ต.ค.) เคียว Yume Shirokane — แพ็กสำเนาแยก (ผู้ใช้: "เอาแค่เคียว ... ทำเป็นโฟลเดอร์แยกออกมาอีกอัน ไม่ต้องแก้ในนั้น")
    ด้าม +y ยาว ~39 px ใบเคียวที่ปลาย (ไฟล์ y 21..30) ยื่นข้าง 20 px / ขาเดิน-วิ่ง = คลิปเคียวของผู้ใช้เอง
    ยืนแบบยมทูต: ด้ามตั้งข้างตัวขวา ใบชี้หน้าเหนือหัว / ไม้ 1 ยกเคียวขึ้นหลังขวาแล้วเกี่ยวลงซ้ายล่าง /
    ไม้ 2 ตวัดกลับจากซ้ายล่างขึ้นขวา / ไม้ 3 สองมือยกเหนือหัว ก้าวแล้วสับใบเคียวลงพื้นข้างหน้า"""
    FEET = {"R": (3.0, 1.2), "L": (-2.4, -2.0)}
    UPRIGHT = dict(g=(7.0, 16.0, -3.0), a=(0, 1, -0.15), s=(0, 0, -1), aframe="world")       # ด้ามตั้ง ใบชี้หน้า
    LREL = dict(ang={"PLeftArm1": [-8, 0, -7], "PLeftArm2": [-22, 0, 0]})
    S = Pose(root=(10, 0, -0.6, 0), b1=(3, 0, 0), feet=FEET, w=UPRIGHT, l=LREL, fixed=True)
    D = {"stand": S, "walk_swing": 12,
         "walk": Pose(b1=(3, 4, 0), b2=(2, 0, 0), w=dict(UPRIGHT, a=(0, 1, 0.1)), l=LREL, fixed=True),
         "run": Pose(b1=(28, 0, 0), b2=(10, 0, 0), w=dict(g=(7.0, 16.5, -1.0), a=(0.1, 0.5, 0.86), s=(0, 0.86, -0.5), aframe="world"),
                     l=dict(ang={"PLeftArm1": [30, 0, -10], "PLeftArm2": [-60, 0, 0]}), fixed=True),
         "crouch": Pose(b1=(8, 0, 0), b2=(12, 0, 0), w=dict(UPRIGHT, g=(7.0, 18.0, -3.5)), l=LREL, fixed=True),
         "swim": Pose(w=dict(g=(6.0, 14.5, 0.5), a=(0.05, -1.0, 0.2)), l=dict(ang={"PLeftArm1": [12, 0, -6], "PLeftArm2": [-10, 0, 0]}),
                      head=(-40, 0, 0), fixed=True),
         "jump": Pose(root=(10, 0, 0, 0), b1=(5, 0, 0), legs={"PRightLeg1": [-28, 0, 0], "PRightLeg2": [50, 0, 0],
                                                            "PLeftLeg1": [-8, 0, 0], "PLeftLeg2": [35, 0, 0]},
                      w=UPRIGHT, l=dict(ang={"PLeftArm1": [-20, 0, -18], "PLeftArm2": [-30, 0, 0]}), fixed=True)}
    # ไม้ 1: ยกขึ้นหลังขวา -> ใบเคียวกวาดผ่านหน้าลงซ้ายล่าง
    a1_end = Pose(root=(-25, 0, -1.8, -0.8), b1=(12, -22, 0), feet=FEET,
                  w=dict(g=(1.0, 18.5, -5.0), a=(-0.75, 0.05, 0.65), aframe="world"),      # ท่าต่ำ: ยกมือให้ใบเคียวพ้นพื้น
                  l=dict(ang={"PLeftArm1": [20, 0, -30], "PLeftArm2": [-30, 0, 0]}))
    A1 = [(0.0, S),
          (0.14, Pose(root=(32, 0, -1.0, 0), b1=(-6, 12, 0), feet=FEET, w=dict(g=(6.5, 24.0, -2.0), a=(0.3, 0.6, 0.75), aframe="world"),
                      l=dict(ang={"PLeftArm1": [-35, 0, -20], "PLeftArm2": [-40, 0, 0]}))),
          (0.26, Pose(root=(-5, 0, -1.8, -0.8), b1=(12, -15, 0), feet=FEET,
                      w=dict(g=(2.5, 18.5, -6.5), a=(-0.55, 0.3, -0.75), s=(0, -1, 0), aframe="world"),
                      l=dict(ang={"PLeftArm1": [15, 0, -45], "PLeftArm2": [-15, 0, 0]}))),
          (0.5, a1_end)]
    # ไม้ 2: ตวัดกลับจากซ้ายล่างขึ้นขวา
    a2_end = Pose(root=(28, 0, -0.9, -1.2), b1=(-2, 22, 0), feet=FEET,
                  w=dict(g=(6.5, 24.0, -3.5), a=(0.5, 0.75, 0.4), s=(0, 0.5, -0.85), aframe="world"),
                  l=dict(ang={"PLeftArm1": [-30, 0, -20], "PLeftArm2": [-45, 0, 0]}))
    A2 = [(0.0, a1_end),
          (0.12, Pose(root=(-32, 0, -2.0, -0.8), b1=(14, -26, 0), feet=FEET,
                      w=dict(g=(1.5, 18.0, -4.5), a=(-0.6, 0.05, 0.8), aframe="world"),
                      l=dict(ang={"PLeftArm1": [20, 0, -20], "PLeftArm2": [-40, 0, 0]}))),
          (0.2, Pose(root=(-8, 0, -1.6, -1.0), b1=(10, -4, 0), feet=FEET,
                     w=dict(g=(3.0, 18.0, -7.0), a=(-0.35, 0.05, -0.95), aframe="world"),
                     l=dict(ang={"PLeftArm1": [0, 0, -30], "PLeftArm2": [-35, 0, 0]}))),
          (0.27, Pose(root=(12, 0, -1.2, -1.2), b1=(4, 18, 0), feet=FEET,
                      w=dict(g=(5.0, 21.5, -8.0), a=(0.7, 0.45, -0.55), aframe="world"),
                      l=dict(ang={"PLeftArm1": [-20, 0, -30], "PLeftArm2": [-30, 0, 0]}))),
          (0.5, a2_end)]
    # ไม้ 3: สองมือยกเหนือหัว -> ก้าวเท้าซ้าย สับใบเคียวลงพื้นข้างหน้า
    F3 = {"R": (3.0, 1.5), "L": (-2.4, -6.0)}
    chop = Pose(root=(0, 0, -3.0, -2.5), b1=(30, 0, 0), b2=(8, 0, 0), feet=F3,
                w=dict(g=(1.5, 18.0, -6.5), a=(0, 0.15, -1), s=(0, -1, 0), aframe="world"), l=dict(on=-4))
    A3 = [(0.0, a2_end),
          (0.32, Pose(root=(5, 0, -0.4, -0.5), b1=(-12, 4, 0), b2=(-4, 0, 0), feet=FEET,
                      w=dict(g=(2.5, 28.0, -5.0), a=(0.1, 0.55, 0.83), s=(0, 0.8, -0.55), aframe="world"), l=dict(on=-4), look=(0, -10))),
          (0.46, chop), (0.75, chop.but(root=(0, 0, -2.6, -2.5)))]
    up1 = Pose(root=(5, 0, -1.2, 0), b1=(2, -5, 0), feet=FEET, w=dict(g=(5.0, 19.0, -6.0), a=(0.05, 1.0, -0.1), s=(0, 0, -1), aframe="world"), l=LREL)
    up3 = Pose(root=(5, 0, -1.4, -1.0), b1=(6, 0, 0), feet=FEET, w=dict(g=(5.0, 19.0, -6.0), a=(0.05, 1.0, 0.1), s=(0, 0, -1), aframe="world"), l=LREL)
    D["atk"] = {1: (0.5, A1), 2: (0.5, A2), 3: (0.75, A3)}
    D["atk_end"] = {1: (0.4, up1), 2: (0.4, None), 3: (0.45, up3)}
    return D


DESIGNS = {"reigirisu": design_reigirisu, "guitar": design_guitar, "lance": design_lance, "shield": design_shield,
           "scythe": design_scythe}
TAGS = {"reigirisu": "Reigirisu", "guitar": "Guitar", "shield": "Shield", "lance": "Lance", "scythe": "Scythe"}


def build(key):
    """ท่าทั้งชุดของชิ้น key -> ({ชื่อคลิปเต็ม: คลิป}, รายงาน)"""
    rig = Rig(key)
    D = DESIGNS[key]()
    tag = TAGS[key]
    hold = hold_clips(rig, D)
    atk, reps = attack_clips(rig, D)
    save_cache()
    out = {}
    for n, c in hold.items():
        out[f"{n}-{tag}"] = c
    for n, c in atk.items():
        k = n.split("-")[-1]
        out[(f"Normal-Attack-{tag}-End-{k}" if "End" in n else f"Normal-Attack-{tag}-{k}")] = c
    for n, c in D.get("extra_clips", lambda r: {})(rig).items():
        out[n] = c
    return rig, D, out, reps


def preview(key, outdir=None):
    outdir = Path(outdir or (WORK / "_backup" / "_weapons5_anims"))
    outdir.mkdir(parents=True, exist_ok=True)
    rig, D, clips, reps = build(key)
    tag = TAGS[key]
    lines = []
    for n, rep in reps.items():
        bad = [f"{t:.2f} {r}" for t, r in rep if any(
            (k == "weapon" and (v[0] > 0.6 or v[1] > 8 or v[2] > 15)) or (k != "weapon" and v > 0.6) for k, v in r.items())]
        if bad:
            lines.append(f"  IK คลาด {n}: {bad}")
    for n, c in clips.items():
        ground_ok = (key in ("guitar", "shield", "scythe") and n.endswith("-3")) or n.startswith("swim")   # ไม้ 3 ทุบ/สับพื้นตั้งใจ / ว่ายน้ำไม่มีพื้น
        b = check_clip(rig, n, c, ground_ok=ground_ok)
        if b:
            lines.append(f"  ตรวจ {n}: {b}")
    keys = sum(len(ch) if isinstance(ch, dict) else 1 for c in clips.values() for bb in c["bones"].values() for ch in bb.values())
    atk = [f"Normal-Attack-{tag}-{i}" for i in (1, 2, 3)] + [f"Normal-Attack-{tag}-End-{i}" for i in (1, 2, 3)]
    atk = [atk[0], atk[3], atk[1], atk[4], atk[2], atk[5]]
    p1 = render_strip(rig, [(n, clips[n]) for n in atk], outdir / f"{key}_attacks.png", n=7, views=("3/4", "top"))
    mv = ["Stand", "Walk", "Run", "Crouch", "Crouch-Walk", "Jump", "swim", "Damaged-first", "Damaged-third"]
    p2 = render_strip(rig, [(f"{n}-{tag}", clips[f"{n}-{tag}"]) for n in mv], outdir / f"{key}_move.png", n=5, views=("3/4",))
    return clips, lines, keys, (p1, p2)


TIMING_ROWS = {"reigirisu": "Reigirisu", "guitar": "กีตาร์", "shield": "โล่", "lance": "หอก Lance", "gothic": "ดาบ Gothic",
               "scythe": "เคียว"}


def clip_len(c):
    L = float(c.get("animation_length") or 0)
    return L if L > 0 else (pp.key_times(c)[-1] if pp.key_times(c) else 0.0)


def sync_timing(keys):
    """attack_timing.json: ความยาวท่าตี/เก็บท่าของแถวอาวุธ = ความยาวคลิปจริง (skip คงสัดส่วนเดิม) -> คืนรายการที่เปลี่ยน"""
    import apply_attack_timing as aat
    p = WORK / "attack_timing.json"
    t = json.loads(p.read_text(encoding="utf-8-sig"))
    allc = {}
    for f in ANIM.glob("*.json"):
        for k, c in (jsonc.load(str(f)).get("animations") or {}).items():
            allc.setdefault(k.replace(CLIP, ""), c)
    changed = []
    for key in keys:
        row = t.get(TIMING_ROWS[key])
        if not row:
            continue
        for nm, v in row.items():
            c = allc.get(v["clip"])
            if c is None:
                continue
            L = round(clip_len(c), 4)
            if abs(L - float(v["len"])) > 1e-4:
                ratio = float(v["skip"]) / float(v["len"]) if float(v["len"]) else 0.5
                v["skip"] = round(L * ratio, 3)
                changed.append(f"{TIMING_ROWS[key]} {nm}: {v['len']} -> {L}")
                v["len"] = L
    if changed:
        p.write_text(aat.dump_table(t), encoding="utf-8")
    return changed


def write(keys):
    """คลิปท่าเดิน/ท่าตีของชิ้นใน keys ลงแพ็ก (สำรองก่อน) + attack_timing.json (รวมดาบ Gothic ที่ผู้ใช้ทำเอง)"""
    import shutil
    import time
    import bbjson
    bk = WORK / "_backup" / f"weapons5_anims_{time.strftime('%Y%m%d-%H%M%S')}"
    bk.mkdir(parents=True, exist_ok=True)
    for key in keys:
        for kind in ("Move", "Attack"):
            src = ANIM / f"{TAGS[key]}-{kind}-EpicFight.animation.json"
            shutil.copy2(src, bk / src.name)
        shutil.copy2(PACK / f"{key}-model.bbmodel", bk / f"{key}-model.bbmodel")
    shutil.copy2(WORK / "attack_timing.json", bk / "attack_timing.json")
    report = []
    for key in keys:
        rig, D, clips, reps = build(key)
        tag = TAGS[key]
        for kind, pred in (("Move", lambda n: not n.startswith("Normal-Attack")), ("Attack", lambda n: n.startswith("Normal-Attack"))):
            p = ANIM / f"{tag}-{kind}-EpicFight.animation.json"
            old = jsonc.load(str(p))["animations"]
            new, kept = {}, []
            for k, c in old.items():
                n = k.replace(CLIP, "")
                if n in clips:
                    new[k] = clips[n]
                else:
                    new[k] = c
                    kept.append(n)
            added = [n for n, c in clips.items() if pred(n) and CLIP + n not in new]
            for n in added:
                new[CLIP + n] = clips[n]
            bbjson.dump_file(p, {"format_version": "1.8.0", "animations": new})
            jsonc.load(str(p))
            nk = sum(len(ch) if isinstance(ch, dict) else 1 for c in new.values() for bb in c["bones"].values() for ch in bb.values())
            report.append(f"  {p.name}: {len(new) - len(kept)} คลิปใหม่" + (f" / คงของเดิม {kept}" if kept else "")
                          + (f" / เพิ่ม {added}" if added else "") + f" / คีย์รวม {nk}")
    ch = sync_timing(list(keys) + ["gothic"])
    report.append("  attack_timing.json: " + ("; ".join(ch) if ch else "ความยาวตรงอยู่แล้ว"))
    report.append(f"  สำรอง: {bk}")
    return report


COPY_ONLY = {"scythe"}          # อาวุธที่ผู้ใช้ให้ทำ "โฟลเดอร์แยก" เท่านั้น — ห้ามเขียนลงแพ็กหลัก
RIG_FILE = {"scythe": "scythe-model.bbmodel"}
LABEL = {"scythe": "เคียว"}


def write_copy(key, dest_name):
    """(11 ต.ค.) แพ็กสำเนาแยก: BP+RP ของแพ็กหลัก -> โฟลเดอร์ใหม่ แล้วใส่ท่าชุดใหม่ของ key ลงสำเนาเท่านั้น (แพ็กหลักไม่แตะ)
    + rig ของชิ้นนั้น (ฝังท่าใหม่ — Save All เขียนลงสำเนา) + ชื่อแพ็กใน manifest ต่อท้าย + .mcaddon ของสำเนา"""
    import shutil
    import bbjson
    import build_weapons5_rigs as bwr
    NEW = WORK / dest_name
    if NEW.exists():
        raise SystemExit(f"มีโฟลเดอร์ {NEW} อยู่แล้ว — ไม่ทับ")
    rep = []
    rig, D, clips, reps = build(key)
    tag = TAGS[key]
    # ความยาวท่าตีต้องเท่าตารางเดิม (สำเนาใช้ตัวคุมท่าเดิม)
    t = json.loads((WORK / "attack_timing.json").read_text(encoding="utf-8-sig"))
    for nm, v in t[TIMING_ROWS[key]].items():
        L = clip_len(clips[v["clip"]])
        if abs(L - float(v["len"])) > 1e-4:
            raise SystemExit(f"✘ {v['clip']} ยาว {L} แต่ตัวคุมท่าตั้ง {v['len']} — ปรับท่าให้ยาวเท่าเดิมก่อน")
    NEW.mkdir()
    for top in ("BP", "RP"):
        shutil.copytree(PACK / top, NEW / top)
    rep.append(f"  คัดลอก BP + RP จากแพ็กหลัก -> {NEW.name}")
    anim = NEW / "RP" / "animations"
    for kind, pred in (("Move", lambda n: not n.startswith("Normal-Attack")), ("Attack", lambda n: n.startswith("Normal-Attack"))):
        p = anim / f"{tag}-{kind}-EpicFight.animation.json"
        old = jsonc.load(str(p))["animations"]
        new, kept = {}, []
        for k, c in old.items():
            n = k.replace(CLIP, "")
            new[k] = clips.get(n, c)
            if n not in clips:
                kept.append(n)
        for n, c in clips.items():
            if pred(n) and CLIP + n not in new:
                new[CLIP + n] = c
        bbjson.dump_file(p, {"format_version": "1.8.0", "animations": new})
        rep.append(f"  {p.name}: ท่าใหม่ {len(new) - len(kept)} คลิป" + (f" / คงของเดิม {kept}" if kept else ""))
    # rig: สำเนา rig ของแพ็กหลัก -> แทนท่าชุดนี้ด้วยท่าใหม่ (path RP/animations/... = โฟลเดอร์สำเนา)
    rf = RIG_FILE.get(key, f"{key}-model.bbmodel")
    shutil.copy2(PACK / rf, NEW / rf)
    bwr.PACK, bwr.RP = NEW, NEW / "RP"
    d = json.loads((NEW / rf).read_text(encoding="utf-8"))
    fresh = bwr.embed_clips(d, {"sources": [(f"{tag}-Move-EpicFight.animation.json", None),
                                           (f"{tag}-Attack-EpicFight.animation.json", None)]})
    names = {a["name"] for a in fresh}
    d["animations"] = fresh + [a for a in d.get("animations", []) if a["name"] not in names]
    (NEW / rf).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    rep.append(f"  {rf}: ฝังท่าใหม่ {len(fresh)} ท่า (ตรวจไป-กลับตรงทุกท่า)")
    suffix = f" ({LABEL.get(key, tag)} ท่าใหม่)"
    for top in ("BP", "RP"):
        p = NEW / top / "manifest.json"
        s = p.read_text(encoding="utf-8")
        nm = json.loads(s)["header"]["name"]
        q = json.dumps(nm, ensure_ascii=False)
        if s.count(q) != 1:
            raise SystemExit(f"✘ {p}: หาชื่อแพ็กไม่เจอ")
        p.write_text(s.replace(q, json.dumps(nm + suffix, ensure_ascii=False)), encoding="utf-8")
    rep.append(f"  manifest (สำเนา): ชื่อแพ็กต่อท้าย \"{suffix.strip()}\" — เวอร์ชัน/UUID ไม่แตะ")
    bad = 0
    for f in NEW.rglob("*.json"):
        try:
            jsonc.load(str(f))
        except Exception:  # noqa: BLE001
            bad += 1
    rep.append(f"  JSON ในสำเนา เสีย {bad} ไฟล์")
    import pack_mcaddon as pm
    pm.ROOT, pm.OUT = NEW, NEW / (NEW.name + ".mcaddon")
    pm.main()
    return rep


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    cmd = args[0] if args else "preview"
    keys = [a for a in args[1:] if a in DESIGNS] or [k for k in DESIGNS if k not in COPY_ONLY]
    if cmd == "write":
        if set(keys) & COPY_ONLY:
            raise SystemExit(f"✘ {set(keys) & COPY_ONLY}: ทำเป็นโฟลเดอร์แยกเท่านั้น (python tools/weapons5_anims.py copy scythe)")
        for ln in write(keys):
            print(ln)
    if cmd == "copy":
        k = keys[0]
        for ln in write_copy(k, f"{PACK.name} ({LABEL.get(k, TAGS[k])} ท่าใหม่)"):
            print(ln)
    if cmd == "preview":
        for k in keys:
            clips, lines, nkeys, paths = preview(k)
            print(f"{k}: {len(clips)} คลิป คีย์รวม {nkeys}")
            for ln in lines:
                print(ln)
            for p in paths:
                print("  รูป:", p)
