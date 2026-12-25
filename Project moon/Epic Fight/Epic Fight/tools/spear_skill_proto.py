# -*- coding: utf-8 -*-
"""
spear_skill_proto.py — ท่าต้นแบบสกิลหอก 1/2 (ผู้ใช้สั่ง 2 ต.ค.: "ทำยากไปหน่อย ทำต้นแบบมาให้หน่อย")
=====================================================================================================
  python tools/spear_skill_proto.py            สร้างท่า + เรนเดอร์รูปตรวจ (ยังไม่เขียนไฟล์)
  python tools/spear_skill_proto.py --write    + เขียนลงแพ็ก (Skill-EpicFight) และ rig (spear-model.bbmodel)

วิธีจัดท่า: กำหนดแค่ "ทิศหอก / จุดมือ / จุดเท้า / ทิศมอง" ทีละคีย์ แล้วให้ IK (Nelder–Mead บนตัวเรนเดอร์
pose_preview.py ที่ตรงกับ Blockbench) หามุมแขน/ขา/หัวให้ — ตัว/เอว/สะโพกตั้งมือ
คีย์แรกและคีย์สุดท้าย = ท่ายืน Stand-Spear-1 frame 0 เป๊ะ (เข้า-ออกสกิลไม่สะบัด)
แกนโลก (Blockbench): หน้า = -Z / ขวามือตัวละคร = +X / บน = +Y  — ค่าที่เขียนลงคลิปเป็นค่าแบบ Bedrock
"""
import copy
import json
import math
import shutil
import sys
import time
import uuid
from pathlib import Path

import numpy as np

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pose_preview as pp  # noqa: E402

F = np.array([0.0, 0.0, -1.0])
B = -F
R = np.array([1.0, 0.0, 0.0])
L = -R
U = np.array([0.0, 1.0, 0.0])
DN = -U

BONES = ["PRoot", "PBody1", "PBody2", "PHead", "PRightArm1", "PRightArm2", "PLeftArm1", "PLeftArm2",
         "PRightLeg1", "PRightLeg2", "PLeftLeg1", "PLeftLeg2", "bone"]
FOOT_LOCAL = np.array([0.0, -6.0, 0.5])      # ก้นขาท่อนล่าง เทียบ pivot ของ PRightLeg2/PLeftLeg2 (แกน Blockbench)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def yaw_dir(deg):
    """ทิศแนวราบ: 0 = หน้า, +90 = ขวามือ, 180 = หลัง, -90 = ซ้าย"""
    a = math.radians(deg)
    return np.array([math.sin(a), 0.0, -math.cos(a)])


def nelder_mead(f, x0, step, iters=500):
    n = len(x0)
    pts = [np.array(x0, float)] + [np.array(x0, float) + np.eye(n)[i] * step[i] for i in range(n)]
    vals = [f(p) for p in pts]
    for _ in range(iters):
        o = np.argsort(vals)
        pts, vals = [pts[i] for i in o], [vals[i] for i in o]
        if vals[-1] - vals[0] < 1e-7:
            break
        c = np.mean(pts[:-1], axis=0)
        xr = c + (c - pts[-1])
        fr = f(xr)
        if fr < vals[0]:
            xe = c + 2 * (c - pts[-1])
            fe = f(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = c + 0.5 * (pts[-1] - c)
            fc = f(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                pts = [pts[0]] + [pts[0] + 0.5 * (p - pts[0]) for p in pts[1:]]
                vals = [vals[0]] + [f(p) for p in pts[1:]]
    i = int(np.argmin(vals))
    return pts[i], vals[i]


def solve(vals, params, cost, x0, step=None, rounds=3):
    """params = [(bone, 'rot'|'pos', แกน)] / cost(W) จาก world pose -> ค่าที่หาได้ใส่กลับใน vals"""
    step = step or [25.0] * len(params)

    def put(x):
        v = {k: (list(r), list(p)) for k, (r, p) in vals.items()}
        for (b, ch, ax), val in zip(params, x):
            r, p = v.setdefault(b, ([0.0] * 3, [0.0] * 3))
            (r if ch == "rot" else p)[ax] = float(val)
        return v

    def f(x):
        return cost(put(x), x)

    x, best = np.array(x0, float), None
    for k in range(rounds):
        x, best = nelder_mead(f, x, [s / (2 ** k) for s in step])
    return put(x), best


def world(vals, need):
    return pp.pose_vals(vals, need)


def foot(W, side):
    M, O = W["PRightLeg2" if side == "r" else "PLeftLeg2"]
    return O + M @ FOOT_LOCAL


# ---------------------------------------------------------------- IK แต่ละส่วน
# ช่วงมุมที่ยอมให้ IK ใช้ (Bedrock): แกนกลาง y ไม่เกิน ±95 = Euler ไม่พันรอบ -> interpolate ระหว่างคีย์ตรงไปตรงมา
ARM_R_BOX = [(-215, 75), (-95, 95), (-120, 150), (-150, 0), (-130, 40)]     # PRightArm1 xyz / PRightArm2 x / bone z
ARM_L_BOX = [(-215, 75), (-95, 95), (-150, 120), (-150, 0)]                # PLeftArm1 xyz / PLeftArm2 x


def box(x, rng):
    return sum((max(0.0, lo - a) ** 2 + max(0.0, a - hi) ** 2) * 0.05 for a, (lo, hi) in zip(x, rng))


def continuity(x, prev, stand):
    """ให้ต่างจากคีย์ก่อนหน้าน้อยที่สุด (กันมุม Euler กระโดดไปอีกทาง = หอกพลิกตอน interpolate) + ไม่หนีท่ายืนเกินเหตุ"""
    return (sum(((a - b) / 90.0) ** 2 for a, b in zip(x, prev)) * 1.3
            + sum(((a - b) / 150.0) ** 2 for a, b in zip(x, stand)) * 0.3)


def ik_legs(vals, feet, ref):
    for side, leg1, leg2 in (("r", "PRightLeg1", "PRightLeg2"), ("l", "PLeftLeg1", "PLeftLeg2")):
        if side not in feet:
            continue
        target = feet[side]
        params = [(leg1, "rot", 0), (leg1, "rot", 1), (leg1, "rot", 2), (leg2, "rot", 0)]
        r0 = [ref[leg1][0][0], ref[leg1][0][1], ref[leg1][0][2], ref[leg2][0][0]]
        x0 = [vals[leg1][0][0], vals[leg1][0][1], vals[leg1][0][2], vals[leg2][0][0]]

        def cost(v, x, target=target, r0=r0, leg2=leg2):
            W = world(v, [leg2])
            e = np.sum((foot(W, side) - target) ** 2)
            reg = sum(((a - b) / 60.0) ** 2 for a, b in zip(x, r0))
            knee = max(0.0, -x[3]) ** 2 * 0.05 + max(0.0, x[3] - 140) ** 2 * 0.05
            return e + 0.6 * reg + knee
        vals, _ = solve(vals, params, cost, x0)
    return vals


def spear_dir(W):
    M, _ = W["bone"]
    return unit(M @ np.array([0.0, 1.0, 0.0]))


def ik_right(vals, d, hand, ref, w_hand=1.0):
    params = [("PRightArm1", "rot", 0), ("PRightArm1", "rot", 1), ("PRightArm1", "rot", 2),
              ("PRightArm2", "rot", 0), ("bone", "rot", 2)]
    x0 = [vals["PRightArm1"][0][0], vals["PRightArm1"][0][1], vals["PRightArm1"][0][2],
          vals["PRightArm2"][0][0], vals["bone"][0][2]]
    r0 = [ref["PRightArm1"][0][0], ref["PRightArm1"][0][1], ref["PRightArm1"][0][2],
          ref["PRightArm2"][0][0], ref["bone"][0][2]]

    def cost(v, x):
        W = world(v, ["bone", "bone3"])
        e = 60.0 * (1.0 - float(np.dot(spear_dir(W), d)))
        if hand is not None:
            e += w_hand * np.sum((W["bone3"][1] - hand) ** 2) / 4.0
        reg = continuity(x, x0, r0)
        lim = box(x, ARM_R_BOX)                         # ศอกงอไปหน้าเท่านั้น / มุมไม่พันรอบ
        return e + 0.3 * reg + lim
    return solve(vals, params, cost, x0, step=[40, 40, 40, 30, 30], rounds=4)


def ik_left(vals, hand, ref):
    params = [("PLeftArm1", "rot", 0), ("PLeftArm1", "rot", 1), ("PLeftArm1", "rot", 2), ("PLeftArm2", "rot", 0)]
    x0 = [vals["PLeftArm1"][0][0], vals["PLeftArm1"][0][1], vals["PLeftArm1"][0][2], vals["PLeftArm2"][0][0]]
    r0 = [ref["PLeftArm1"][0][0], ref["PLeftArm1"][0][1], ref["PLeftArm1"][0][2], ref["PLeftArm2"][0][0]]

    def cost(v, x):
        W = world(v, ["mb_hand_l3"])
        e = np.sum((W["mb_hand_l3"][1] - hand) ** 2) / 4.0
        reg = continuity(x, x0, r0)
        lim = box(x, ARM_L_BOX)
        return e + 0.3 * reg + lim
    return solve(vals, params, cost, x0, step=[40, 40, 40, 30])


def ik_head(vals, look, ref):
    params = [("PHead", "rot", 0), ("PHead", "rot", 1)]
    x0 = [vals["PHead"][0][0], vals["PHead"][0][1]]

    def cost(v, x):
        W = world(v, ["PHead"])
        fwd = unit(W["PHead"][0] @ F)
        return 30.0 * (1.0 - float(np.dot(fwd, look))) + 0.05 * sum(((a - b) / 90.0) ** 2 for a, b in zip(x, x0))
    return solve(vals, params, cost, x0, step=[20, 30])


# ---------------------------------------------------------------- ประกอบคีย์
def stand_vals():
    clip = pp.find_clip("Stand-Spear-1")
    v = pp.clip_values(clip, 0.0)
    for b in BONES:
        v.setdefault(b, ([0.0] * 3, [0.0] * 3))
    v["PHead"] = (v["PHead"][0], [0.0, 0.0, 0.0])
    return v


def build_key(prev, spec, stand):
    """spec: root_yaw / root_pos / body1 / body2 / feet / spear+hand / left / look  -> vals"""
    v = copy.deepcopy(prev)
    s = stand
    v["PRoot"] = ([0.0, spec.get("root_yaw", s["PRoot"][0][1]), 0.0], list(spec.get("root_pos", [0.0, 0.0, 0.0])))
    for k, b in (("body1", "PBody1"), ("body2", "PBody2")):
        if k in spec:
            v[b] = (list(spec[k]), [0.0, 0.0, 0.0])
    # เท้า: จุดเทียบท่ายืน (ตามการหมุนของตัวถ้า feet_follow) + เลื่อน
    if "feet" in spec:
        Ws = world(s, ["PRightLeg2", "PLeftLeg2"])
        feet = {}
        for side, off in spec["feet"].items():
            tgt = foot(Ws, side) + np.asarray(off, float)
            if spec.get("feet_follow"):               # เท้าหมุนตามตัว (ท่าหมุนรอบตัว) — เท่ากับมุมที่หมุนเพิ่มจากท่ายืน
                yaw = spec.get("root_yaw", 0.0) - s["PRoot"][0][1]
                c, sn = math.cos(math.radians(-yaw)), math.sin(math.radians(-yaw))
                tgt = np.array([[c, 0, sn], [0, 1, 0], [-sn, 0, c]]) @ tgt
            tgt[1] = 0.0 if "lift" not in spec else spec["lift"].get(side, 0.0)
            feet[side] = tgt
        v = ik_legs(v, feet, s)
    if "spear" in spec:
        W = world(v, ["PRightArm1"])
        hand = W["PRightArm1"][1] + np.asarray(spec["hand"], float) if "hand" in spec else None
        v, _ = ik_right(v, unit(spec["spear"]), hand, s, spec.get("w_hand", 1.0))
    if "left" in spec:
        W = world(v, ["PLeftArm1", "bone3", "bone"])
        if isinstance(spec["left"], str):      # "shaft" = จับด้าม (ห่างจากมือขวาไปทางก้นหอก)
            hand = W["bone3"][1] - spear_dir(W) * spec.get("shaft", 7.0)
        else:
            hand = W["PLeftArm1"][1] + np.asarray(spec["left"], float)
        v, _ = ik_left(v, hand, s)
    if "look" in spec:
        v, _ = ik_head(v, unit(spec["look"]), s)
    elif "head" in spec:
        v["PHead"] = (list(spec["head"]), [0.0, 0.0, 0.0])
    return v


def build_clip(keys, length):
    """keys = [(t, spec | 'stand')] -> คลิป Bedrock (ทุก bone มีคีย์ทุกเวลา, linear)"""
    stand = stand_vals()
    frames, prev = [], stand
    for t, spec in keys:
        v = copy.deepcopy(stand) if spec == "stand" else build_key(prev, spec, stand)
        frames.append((t, v))
        prev = v
    bones = {}
    for b in BONES:
        rot, pos = {}, {}
        for t, v in frames:
            r, p = v[b]
            rot[_t(t)] = [_r(x) for x in r]
            pos[_t(t)] = [_r(x) for x in p]
        bones[b] = {"rotation": rot}
        if any(any(abs(x) > 1e-6 for x in p) for p in pos.values()):
            bones[b]["position"] = pos
    return {"loop": "hold_on_last_frame", "animation_length": length, "bones": bones}, frames


def _t(t):
    s = f"{round(t, 4):g}"
    return s if "." in s else s + ".0"


def _r(x):
    x = round(float(x), 4)
    return int(x) if x == int(x) else x


# ---------------------------------------------------------------- สกิล 1: คลื่นอเวจี
def skill1():
    """ฟันกวาดแนวนอนขวา->ซ้าย (คลิป 2.1 วิ / สคริปต์: 0.8 เสียงหวือ, 1.0 ปล่อยคลื่น)
    0.25 ถอยหอกไปหลังขวา ย่อ ชี้มือซ้ายไปหน้า / 0.55-0.8 ง้างสุด / 0.85-1.1 กวาด (1.0 หอกชี้หน้า) /
    1.25-1.45 เลยไปซ้ายหลัง ค้าง / 1.8 คืน / 2.1 ท่ายืน"""
    wide = {"r": B * 3.0 + R * 1.0, "l": F * 3.0 + L * 0.5}
    lunge = {"r": B * 4.5 + R * 1.0, "l": F * 4.0 + L * 0.5}

    def sweep(t, th, yaw, b1y, pos, lean=12, left=None, feet=lunge, look_dn=0.25):
        hand = unit(yaw_dir(th) * 0.85 + DN * 0.35) * 7.6
        return (t, {"root_yaw": yaw, "root_pos": pos, "body1": [lean * 0.5, b1y, 0], "body2": [lean, b1y * 0.4, 0],
                    "feet": feet, "spear": unit(yaw_dir(th) + U * 0.04), "hand": hand,
                    "left": left if left is not None else unit(yaw_dir(th + 180) * 0.4 + DN * 0.9 + L * 0.3) * 7.0,
                    "look": unit(F + DN * look_dn)})

    aim = unit(F * 0.95 + DN * 0.15) * 8.0
    keys = [
        (0.0, "stand"),
        (0.25, {"root_yaw": 40, "root_pos": [0, -1.2, 0], "body1": [4, 12, 0], "body2": [8, 6, 0], "feet": wide,
                "spear": unit(B * 0.55 + R * 0.8 + U * 0.05), "hand": unit(R * 0.7 + B * 0.3 + DN * 0.6) * 7.6,
                "left": aim, "look": unit(F + DN * 0.15)}),
        (0.55, {"root_yaw": 55, "root_pos": [0, -2.2, 0], "body1": [6, 18, 0], "body2": [10, 8, 0], "feet": wide,
                "spear": unit(B * 0.9 + R * 0.4 + U * 0.1), "hand": unit(R * 0.55 + B * 0.6 + DN * 0.4) * 7.8,
                "left": aim, "look": unit(F + DN * 0.2)}),
        (0.8, {"root_yaw": 58, "root_pos": [0, -2.5, 0], "body1": [7, 20, 0], "body2": [11, 9, 0], "feet": wide,
               "spear": unit(B * 0.95 + R * 0.32 + U * 0.12), "hand": unit(R * 0.5 + B * 0.65 + DN * 0.4) * 7.8,
               "left": aim, "look": unit(F + DN * 0.2)}),
        sweep(0.85, 125, 42, 12, [0, -2.6, -0.4], feet=wide),
        sweep(0.9, 90, 22, 5, [0, -2.7, -0.8]),
        sweep(0.95, 45, 2, -2, [0, -2.8, -1.2]),
        sweep(1.0, 0, -18, -8, [0, -2.9, -1.5]),
        sweep(1.05, -45, -32, -12, [0, -2.9, -1.6]),
        sweep(1.1, -80, -42, -16, [0, -2.9, -1.6], lean=15),
        sweep(1.25, -112, -48, -20, [0, -2.8, -1.6], lean=18),
        sweep(1.45, -118, -48, -20, [0, -2.6, -1.5], lean=17),
        (1.8, {"root_yaw": 8, "root_pos": [0, -1.0, -0.5], "body1": [-2, 0, 0], "body2": [8, 0, 0],
               "feet": {"r": B * 1.5 + R * 0.5, "l": F * 1.5}, "spear": unit(F * 0.6 + R * 0.5 + DN * 0.3),
               "hand": unit(R * 0.4 + F * 0.4 + DN * 0.8) * 7.6, "left": unit(F * 0.5 + DN * 0.8 + L * 0.3) * 7.5,
               "look": unit(F + DN * 0.2)}),
        (2.1, "stand"),
    ]
    return build_clip(keys, 2.1)


# ---------------------------------------------------------------- สกิล 2: ตาข่ายเงาดาบ
def skill2():
    """ควงหอกรอบตัว (คลิป 2.0 วิ / สคริปต์: ฟัน 0.3 / 0.8 / 1.3 แล้วตาข่ายฟันต่อเอง 1.8 / 2.3)
    0.15 ง้างเหนือหัว / 0.3 ฟันเฉียงลงซ้าย / 0.3-0.8 หมุนซ้าย 1 รอบ หอกกวาดแนวราบ /
    0.8-1.3 หมุนขวากลับ 1 รอบ ยกหอกขึ้น (เด้งตัวนิดหน่อย) / 1.3 ปักหอกลงพื้นข้างหน้า สองมือ / ค้าง / 2.0 ท่ายืน
    หมุนซ้ายแล้วหมุนขวา = มุมตัวจบที่เดิม (ไม่หมุนย้อนตอน blend ออกจากสกิล)"""
    crouch = {"r": B * 2.5 + R * 1.5, "l": F * 2.5 + L * 1.0}

    def spin(t, yaw, sp_off, rise, pos, hand_up=-0.3, b1=(8, 0, 0)):
        d = unit(yaw_dir(yaw + sp_off) * (1.0 - rise) + U * (rise + 0.02))
        hand = unit(yaw_dir(yaw + sp_off * 0.8) * 0.9 + (U * hand_up if hand_up > 0 else DN * -hand_up)) * 7.6
        return (t, {"root_yaw": yaw, "root_pos": pos, "body1": list(b1), "body2": [6, 0, 0], "feet": crouch,
                    "feet_follow": True, "spear": d, "hand": hand,
                    "left": unit(yaw_dir(yaw - sp_off) * 0.5 + DN * 0.85) * 7.0, "look": yaw_dir(yaw) + DN * 0.1})

    keys = [
        (0.0, "stand"),
        (0.15, {"root_yaw": 35, "root_pos": [0, -0.8, 0], "body1": [-6, 10, 0], "body2": [-8, 5, 0],
                "feet": {"r": B * 1.5 + R * 1.0, "l": F * 1.5}, "spear": unit(U * 0.75 + B * 0.45 + R * 0.35),
                "hand": unit(U * 0.95 + R * 0.25) * 7.8, "left": unit(F * 0.7 + L * 0.3 + DN * 0.5) * 7.5,
                "look": unit(F + U * 0.05)}),
        (0.3, {"root_yaw": -15, "root_pos": [0, -2.2, -0.5], "body1": [12, -10, 0], "body2": [15, -5, 0],
               "feet": crouch, "spear": unit(F * 0.6 + L * 0.6 + DN * 0.4), "hand": unit(F * 0.6 + L * 0.45 + DN * 0.6) * 7.6,
               "left": unit(B * 0.3 + L * 0.5 + DN * 0.8) * 7.0, "look": unit(F + DN * 0.3)}),
        spin(0.4, -105, -40, 0.0, [0, -2.0, 0]),
        spin(0.5, -195, -40, 0.0, [0, -2.0, 0]),
        spin(0.6, -285, -40, 0.0, [0, -2.0, 0]),
        spin(0.7, -345, -40, 0.0, [0, -2.0, 0]),
        spin(0.8, -375, -45, 0.0, [0, -2.1, 0]),
        spin(0.9, -300, 50, 0.15, [0, -1.6, 0], hand_up=0.0),
        spin(1.0, -210, 50, 0.35, [0, 0.0, 0], hand_up=0.6, b1=(-4, 0, 0)),
        spin(1.1, -120, 50, 0.6, [0, 1.5, 0], hand_up=0.85, b1=(-8, 0, 0)),
        (1.2, {"root_yaw": -45, "root_pos": [0, 0.8, 0], "body1": [-10, 0, 0], "body2": [-8, 0, 0], "feet": crouch,
               "feet_follow": True, "spear": unit(U * 0.75 + yaw_dir(-45 + 180) * 0.6), "hand": unit(U * 0.95 + F * 0.1) * 7.8,
               "left": "shaft", "shaft": 7.0, "look": unit(yaw_dir(-45) + U * 0.1)}),
        # คีย์กลางตอนฟาด: หอกผ่านเหนือหัวไปข้างหน้า (ไม่ให้ interpolate อ้อมข้างตัว)
        (1.25, {"root_yaw": -28, "root_pos": [0, -0.6, -0.4], "body1": [2, -2, 0], "body2": [4, 0, 0], "feet": crouch,
                "feet_follow": True, "spear": unit(U * 0.75 + yaw_dir(-20) * 0.65), "hand": unit(U * 0.8 + yaw_dir(-20) * 0.55) * 7.8,
                "left": "shaft", "shaft": 7.0, "look": unit(F + DN * 0.1)}),
        (1.3, {"root_yaw": -15, "root_pos": [0, -3.4, -1.0], "body1": [18, -5, 0], "body2": [20, 0, 0],
               "feet": {"r": B * 3.5 + R * 1.5, "l": F * 3.5 + L * 0.5}, "spear": unit(yaw_dir(-15) * 0.8 + DN * 0.6),
               "hand": unit(yaw_dir(-15) * 0.75 + DN * 0.65) * 7.6, "left": "shaft", "shaft": 7.0,
               "look": unit(F + DN * 0.35)}),
        (1.65, {"root_yaw": -12, "root_pos": [0, -3.2, -1.0], "body1": [16, -4, 0], "body2": [18, 0, 0],
                "feet": {"r": B * 3.5 + R * 1.5, "l": F * 3.5 + L * 0.5}, "spear": unit(yaw_dir(-15) * 0.8 + DN * 0.6),
                "hand": unit(yaw_dir(-15) * 0.75 + DN * 0.65) * 7.6, "left": "shaft", "shaft": 7.0,
                "look": unit(F + DN * 0.2)}),
        # ดึงหอกขึ้นจากพื้นก่อนคืนท่า (ไม่ให้ปลายหอกลากจมดิน)
        (1.82, {"root_yaw": 5, "root_pos": [0, -1.2, -0.4], "body1": [2, 0, 0], "body2": [8, 0, 0],
                "feet": {"r": B * 1.5 + R * 0.5, "l": F * 1.5}, "spear": unit(F * 0.55 + R * 0.45 + DN * 0.3),
                "hand": unit(R * 0.4 + F * 0.45 + DN * 0.75) * 7.6, "left": unit(F * 0.5 + DN * 0.8 + L * 0.3) * 7.5,
                "look": unit(F + DN * 0.15)}),
        (2.0, "stand"),
    ]
    return build_clip(keys, 2.0)


# ---------------------------------------------------------------- เขียนไฟล์
def bb_animation(name, clip, template, groups):
    """คลิป Bedrock -> animation ใน bbmodel (Blockbench เก็บ rotation กลับ x,y / position กลับ x — ตรงข้ามกับ bb_anim._vec)"""
    a = {k: copy.deepcopy(v) for k, v in template.items() if k not in ("animators", "uuid", "name", "length")}
    a.update({"uuid": str(uuid.uuid4()), "name": name, "loop": "hold", "length": clip["animation_length"], "animators": {}})
    def dp(ch, val):
        if not isinstance(val, (list, tuple)):          # scale: 1 = ตัวเลขเดียวทุกแกน
            val = [val, val, val]
        x, y, z = val
        d = {"x": -x if ch in ("rotation", "position") else x, "y": -y if ch == "rotation" else y, "z": z}
        return {k: (0 if v == 0 else v) for k, v in d.items()}

    for b, chs in clip["bones"].items():
        kfs = []
        for ch, keys in chs.items():
            if not isinstance(keys, dict):                  # ค่าคงที่ = คีย์เดียวที่ 0
                keys = {"0.0": keys}
            prev = None
            for t in sorted(keys, key=float):
                val = keys[t]
                interp, pts = "linear", None
                if isinstance(val, dict):
                    pre, post = val.get("pre"), val.get("post", val.get("pre"))
                    if pre is not None and post is not None and pre != post:
                        # จุดกระโดด = คีย์ 2 data points เสมอ (ห้ามใช้ step: step ของ Blockbench = ค้างค่าคีย์นี้จนคีย์ถัดไป
                        #  ไม่ใช่กระโดดที่คีย์นี้ — 2 ต.ค. เคยแปลงเป็น step แล้วท่าขวาน 5 จุดเพี้ยน)
                        pts = [dp(ch, pre), dp(ch, post)]
                    else:
                        pts = [dp(ch, post)]
                    if val.get("lerp_mode"):
                        interp = val["lerp_mode"]
                    cur = post
                else:
                    pts, cur = [dp(ch, val)], val
                kfs.append({"channel": ch, "data_points": pts, "uuid": str(uuid.uuid4()), "time": float(t),
                            "color": -1, "interpolation": interp, "bezier_linked": True,
                            "bezier_left_time": [-0.1, -0.1, -0.1], "bezier_left_value": [0, 0, 0],
                            "bezier_right_time": [0.1, 0.1, 0.1], "bezier_right_value": [0, 0, 0]})
                prev = cur
        a["animators"][groups[b]] = {"name": b, "type": "bone", "keyframes": kfs}
    return a


def write_all(clips):
    import bb_anim
    import build_dark_spear as bds
    import spear_sync as ss
    if ss.rig_open_unsaved():
        raise SystemExit("✘ Blockbench เปิด spear-model ค้างไว้แบบยังไม่เซฟ (●) — เซฟก่อน แล้วรันใหม่")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bk = bds.WORK / "_backup" / f"skill-proto_{stamp}"
    bk.mkdir(parents=True, exist_ok=True)
    skill_p = bds.SPEAR_FILES["skill"]
    for p in (skill_p, ss.RIG):
        shutil.copy2(p, bk / p.name)
    print(f"สำรอง -> {bk}")
    # แพ็ก: แทนเฉพาะคลิปนั้นในไฟล์สกิลรวม (ส่วนอื่นเหมือนเดิมทุกตัวอักษร)
    text = skill_p.read_text(encoding="utf-8")
    for n, c in clips.items():
        text = ss.replace_clip_text(text, bds.CLIP + n, c)
    skill_p.write_text(text, encoding="utf-8")
    json.loads(text)
    # rig: แทน animation ชื่อเดียวกัน (ไม่มี = เพิ่ม)
    rig = json.load(open(ss.RIG, encoding="utf-8"))
    groups = {g["name"]: g["uuid"] for g in rig.get("groups", []) if isinstance(g, dict)}

    def walk(g):
        if isinstance(g, dict):
            if "name" in g:
                groups.setdefault(g["name"], g["uuid"])
            for ch in g.get("children", []):
                walk(ch)
    for g in rig.get("outliner", []):
        walk(g)
    missing = [b for c in clips.values() for b in c["bones"] if b not in groups]
    if missing:
        raise SystemExit(f"✘ rig ไม่มี bone {sorted(set(missing))}")
    anims = rig.setdefault("animations", [])
    for n, c in clips.items():
        full = bds.CLIP + n
        idx = next((i for i, a in enumerate(anims) if a["name"] == full), None)
        tpl = anims[idx] if idx is not None else anims[0]
        new = bb_animation(full, c, tpl, groups)
        back = bb_anim.clip_from_bb(new)               # ตรวจไป-กลับ: อ่านจาก rig แล้วต้องได้คลิปเดิม
        if ss.norm(back) != ss.norm(c):
            raise SystemExit(f"✘ {n}: แปลงลง rig แล้วอ่านกลับไม่ตรง")
        if idx is None:
            anims.append(new)
        else:
            anims[idx] = new
    ss.RIG.write_text(json.dumps(rig, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("เขียนแล้ว:", list(clips), "-> แพ็ก (Skill-EpicFight) + rig (spear-model.bbmodel)")


def main():
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else Path(".")
    clips = {}
    for name, fn, step in (("Skill-Spear-1", skill1, 0.05), ("Skill-Spear-2", skill2, 0.05)):
        clip, frames = fn()
        clips[name] = clip
        keys = [t for t, _ in frames]
        for i in range(0, len(keys), 5):
            pp.render_sheet(clip, keys[i:i + 5], str(out / f"{name}_keys{i // 5 + 1}.png"), f"{name} (keys)")
        print(name, "keys", keys)
    if "--write" in sys.argv:
        write_all(clips)
    return clips


if __name__ == "__main__":
    main()
