# -*- coding: utf-8 -*-
"""
ykatana_skill_proto.py — ท่าต้นแบบสกิลคาตานะ Yume 3 ท่า  (ผู้ใช้สั่ง 5 ต.ค.: "ขอแนะคิดทำอนิเมชั่นของดาบ ykatana หน่อย แค่สกิลนะ")
=====================================================================================================
  python tools/ykatana_skill_proto.py            สร้างท่า + รูปตรวจ (ยังไม่เขียนไฟล์)  [--out โฟลเดอร์รูป]
  python tools/ykatana_skill_proto.py --write    + เขียนลงแพ็ก (Skill-EpicFight: Skill-YKatana-1..3)
                                                   และ rig (EpicFight - YKatana - Scythe/ykatana-model.bbmodel)

วิธีเดียวกับ spear_skill_proto.py: กำหนดแค่ "ทิศใบดาบ / จุดมือ / เท้า / ทิศมอง" ทีละคีย์ แล้ว IK (Nelder–Mead บน pose_preview)
หามุมแขน/ขา/หัว — โครง = mb_player_ykatana (ใบ+ด้าม = bone ใต้มือขวา / ฝัก = bone2 ใต้มือซ้าย ตำแหน่งตามที่ผู้ใช้จัดใน rig)
คีย์แรก/คีย์สุดท้าย = ท่ายืน Stand-YKatana frame 0 เป๊ะ (เข้า-ออกสกิลไม่สะบัด) / ความยาว + จังหวะ = CFG ใน skill_ykatana.js เดิม
(จังหวะในสคริปต์ตั้งตามจุดดังของไฟล์เสียง — ท่าทำให้ตรงจังหวะนั้น ไม่ต้องแก้สคริปต์)
  ท่า 7  (2.1 วิ): ง้างดาบเหนือไหล่ขวา ย่อรวมพลัง -> 1.4 ก้าวพุ่งฟันลงตรงหน้า (5 แฉกพุ่งไปข้างหน้า) -> ค้างท่าต่ำ -> ยืน
  ท่า 14 (3.0 วิ): บิดตัวง้าง -> 0.45-0.75 หมุนฟันรอบตัว 1 รอบ (0.6 วงฟันแผ่) -> ฟันรัวต่อ 4 ครั้งถึง 2.3 -> สะบัดดาบ -> ยืน
  อัลติ จันทร์ร่วง (5.5 วิ): ย่อจับด้ามที่ฝัก (ชักดาบ) -> 0.6 ชักฟันแนวนอน -> 1.1..5.1 ฟันรอบตัวอีก 9 ครั้ง (ทุก 0.5 วิ
     หมุนรอบตัว 2 รอบ เปลี่ยนแนวฟันทุกครั้ง) -> 5.1 ฟันลงปิดท้าย -> ยืน
หมุนรอบตัวเต็มรอบ = มุม PRoot ต่อเนื่องแล้ว "ตัด" 360° ที่คีย์หนึ่ง (pre/post ต่างกัน 360 = ท่าเดียวกันเป๊ะ ไม่กระตุก)
  -> คีย์สุดท้ายมุมเท่าท่ายืน (blend ออกจากสกิลไม่หมุนย้อน — ปัญหาเดียวกับรอยต่อ 360° ไม้ 3 ของหอก)
แกนโลก (Blockbench): หน้า = -Z / ขวามือตัวละคร = +X / บน = +Y / มุม root_yaw = ค่า PRoot y แบบ Bedrock (บวก = หันไปทางขวา)
"""
import copy
import json
import math
import shutil
import sys
import time
from pathlib import Path

import numpy as np

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import jsonc  # noqa: E402
import pose_preview as pp  # noqa: E402

pp.SPEAR = pp.RP / "models" / "entity" / "mb_player_ykatana.geo.json"     # โครงคาตานะ Yume (ใบ bone / ฝัก bone2)
pp.RIG = None
import spear_skill_proto as ssp  # noqa: E402
from spear_skill_proto import B, DN, F, L, R, U, foot, unit, world, yaw_dir  # noqa: E402,F401

PACK = pp.RP.parent
RIG_PATH = PACK / "ykatana-model.bbmodel"
SKILL_FILE = pp.RP / "animations" / "Skill-EpicFight.animation.json"
STAND = "Stand-YKatana"
ssp.BONES = list(dict.fromkeys(ssp.BONES + ["bone2", "bone3"]))   # ท่ายืนคาตานะคีย์ bone2/bone3 ด้วย (ไม่ใส่ = ตกกลับ bind pose)

GEO = {b["name"]: b for b in jsonc.load(str(pp.SPEAR))["minecraft:geometry"][0]["bones"]}


def _axis(name):
    P = np.array(GEO[name]["poly_mesh"]["positions"], float)
    P[:, 0] *= -1                                     # -> แกน Blockbench
    c = (P.min(0) + P.max(0)) / 2
    return c, float(P[:, 1].min()), float(P[:, 1].max())


SH_C, SH_Y0, SH_Y1 = _axis("bone2")                   # ฝัก: ปากฝัก = y ต่ำสุด (เมชเรียงตามแกน y ของ bone2)
BL_C, BL_Y0, BL_Y1 = _axis("bone")                    # ใบ+ด้าม: ปลายดาบ = y สูงสุด
SH_LEN = SH_Y1 - SH_Y0


def stand_vals():
    clip = pp.find_clip(STAND)
    v = pp.clip_values(clip, 0.0)
    for b in ssp.BONES:
        v.setdefault(b, ([0.0] * 3, [0.0] * 3))
    v["PHead"] = (v["PHead"][0], [0.0, 0.0, 0.0])
    return v


ssp.stand_vals = stand_vals


def sheath(W):
    """ปากฝัก (จุดโลก) + ทิศจากปากไปก้นฝัก"""
    M, O = W["bone2"]
    piv = pp.RIG["bone2"]["pivot"]
    mouth = O + M @ (np.array([SH_C[0], SH_Y0, SH_C[2]]) - piv)
    end = O + M @ (np.array([SH_C[0], SH_Y1, SH_C[2]]) - piv)
    return mouth, unit(end - mouth)


def tip_dist():
    """ระยะจากจุดจับ (pivot bone3) ถึงปลายดาบ ตามแกนใบ"""
    return BL_Y1 - pp.RIG["bone3"]["pivot"][1]


def rel(yaw, fwd=0.0, right=0.0, up=0.0):
    """เวกเตอร์ตามทิศตัว: หน้า/ขวา/บน ของตัวที่หันไปทาง yaw"""
    return yaw_dir(yaw) * fwd + yaw_dir(yaw + 90) * right + U * up


def bdir(yaw, elev=0.0):
    """ทิศแนวราบ yaw เงยขึ้น elev องศา"""
    e = math.radians(elev)
    return unit(yaw_dir(yaw) * math.cos(e) + U * math.sin(e))


# ท่ายืน: มือซ้าย (ถือฝัก) อยู่หน้า 2.4 ซ้าย 3.2 ต่ำ 7.6 จากไหล่ซ้าย (คิดตามตัวที่หัน 35°)
LEFT_HOLD = (2.4, -3.2, -7.6)
R_PARAMS = [("PRightArm1", "rot", 0), ("PRightArm1", "rot", 1), ("PRightArm1", "rot", 2),
            ("PRightArm2", "rot", 0), ("bone", "rot", 2)]
L_PARAMS = [("PLeftArm1", "rot", 0), ("PLeftArm1", "rot", 1), ("PLeftArm1", "rot", 2), ("PLeftArm2", "rot", 0)]
_RNG = np.random.default_rng(7)


def _get(vals, params):
    return [vals[b][0 if ch == "rot" else 1][ax] for b, ch, ax in params]


def yaw_rot(delta):
    """หมุนเวกเตอร์ตามการหันตัว delta องศา (yaw_dir(a) -> yaw_dir(a + delta))"""
    c, s = math.cos(math.radians(delta)), math.sin(math.radians(delta))
    return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])


def _multi_solve(vals, params, cost, xp, xr, step, tries=6, spread=45.0):
    """IK หลายจุดเริ่ม (คีย์ก่อน / ท่ายืน / สุ่มรอบคีย์ก่อน) เลือกที่ cost ต่ำสุด — spear_skill_proto เริ่มจุดเดียวแล้วติดหลุม"""
    starts = [list(xp), list(xr)] + [list(np.asarray(xp) + _RNG.normal(0, spread, len(xp))) for _ in range(tries)]
    best = None
    for x0 in starts:
        v, c = ssp.solve(vals, params, cost, x0, step=step, rounds=3)
        if best is None or c < best[1]:
            best = (v, c)
    return best


# (6 ต.ค.) ผู้ใช้: สกิล 3 "มีทั้ง arm 1 arm 2 แล้วเวลาเล่นสกิลมันดูแปลก ๆ" — วัดแล้วศอก (PRightArm2 x) งอ -100..-143 ตลอดท่า
#   (เริ่มงอตอนจับด้ามที่ฝัก แล้ว IK ติดท่างอต่อทุกคีย์) ส่วนท่าตีของผู้ใช้เองศอกแทบตรง -3..-45 / ข้อมือ (bone z) -35..-60 / เหวี่ยงจากไหล่
#   -> IK ใช้ "คลังท่าของผู้ใช้" (ทุก 0.02 วิ ของท่าตีคาตานะ Yume ที่ผู้ใช้แก้เอง) เป็นจุดเริ่ม + ดึงเข้าหาท่าที่ทิศดาบใกล้สุด
#      + ศอกงอได้ไม่เกิน elbow_lim (ปกติ -60) + ข้อมืออยู่ช่วง -75..0
STYLE_CLIPS = ("Normal-Attack-YKatana-1", "Normal-Attack-YKatana-End-1", "Normal-Attack-YKatana-2",
               "Normal-Attack-YKatana-End-2", "Normal-Attack-YKatana-3", "Normal-Attack-YKatana-End-3", STAND)
_LIB = None


def style_lib():
    """[(ทิศดาบเทียบอก, จุดมือเทียบไหล่ในกรอบอก, ค่าแขนขวา R_PARAMS)] จากท่าของผู้ใช้"""
    global _LIB
    if _LIB is None:
        rows = []
        for n in STYLE_CLIPS:
            try:
                clip = pp.find_clip(n)
            except SystemExit:
                continue
            L = float(clip.get("animation_length") or max(pp.key_times(clip)) or 0.0)
            for t in np.arange(0.0, L + 1e-6, 0.02):
                v = pp.clip_values(clip, float(t))
                for b in ssp.BONES:
                    v.setdefault(b, ([0.0] * 3, [0.0] * 3))
                W = world(v, ["bone", "bone3", "PRightArm1", "PBody2"])
                Mc = W["PBody2"][0]
                rows.append((Mc.T @ ssp.spear_dir(W), Mc.T @ (W["bone3"][1] - W["PRightArm1"][1]), _get(v, R_PARAMS)))
        _LIB = rows
    return _LIB


def ik_right_old(vals, d, hand, ref, w_hand=1.0):
    """IK รุ่น 5 ต.ค. (ท่า 7 / ท่า 14 ใช้ตัวนี้ — ผู้ใช้โอเคแล้ว ไม่เปลี่ยนผล)"""
    xp, xr = _get(vals, R_PARAMS), _get(ref, R_PARAMS)

    def cost(v, x):
        W = world(v, ["bone", "bone3"])
        e = 60.0 * (1.0 - float(np.dot(ssp.spear_dir(W), d)))
        if hand is not None:
            e += w_hand * float(np.sum((W["bone3"][1] - hand) ** 2)) / 4.0
        return e + 0.3 * ssp.continuity(x, xp, xr) + ssp.box(x, ssp.ARM_R_BOX)
    return _multi_solve(vals, R_PARAMS, cost, xp, xr, [40, 40, 40, 30, 30])


NATURAL = {"on": False}       # skill3() เปิด: IK แบบท่าของผู้ใช้ (ด้านล่าง)


def ik_right2(vals, d, hand, ref, w_hand=1.0, elbow_lim=-60.0, style=0.25):
    if not NATURAL["on"]:
        return ik_right_old(vals, d, hand, ref, w_hand)
    xp, xr = _get(vals, R_PARAMS), _get(ref, R_PARAMS)
    Wc = world(vals, ["PBody2", "PRightArm1"])
    Mc = Wc["PBody2"][0]
    dc = Mc.T @ d
    hc = Mc.T @ (hand - Wc["PRightArm1"][1]) if hand is not None else None
    lib = style_lib()
    score = [2.0 * (1.0 - float(np.dot(dc, ld))) + (float(np.sum((hc - lh) ** 2)) / 30.0 if hc is not None else 0.0)
             for ld, lh, _x in lib]
    near = [lib[i][2] for i in np.argsort(score)[:3]]
    xs = near[0]

    def cost(v, x):
        W = world(v, ["bone", "bone3"])
        e = 60.0 * (1.0 - float(np.dot(ssp.spear_dir(W), d)))
        if hand is not None:
            e += w_hand * float(np.sum((W["bone3"][1] - hand) ** 2)) / 4.0
        st = style * sum(((a - b) / 60.0) ** 2 for a, b in zip(x, xs))
        el = 0.03 * (max(0.0, elbow_lim - x[3]) ** 2 + max(0.0, x[3] + 2.0) ** 2)
        wr = 0.01 * (max(0.0, -75.0 - x[4]) ** 2 + max(0.0, x[4]) ** 2)
        return e + 0.3 * ssp.continuity(x, xp, xr) + st + el + wr + ssp.box(x, ssp.ARM_R_BOX)
    starts = [list(xp)] + [list(x) for x in near] + [list(xr)]
    best = None
    for x0 in starts:
        v, c = ssp.solve(vals, R_PARAMS, cost, x0, step=[40, 40, 40, 30, 30], rounds=3)
        if best is None or c < best[1]:
            best = (v, c)
    return best


def ik_left2(vals, hand, sdir, ref):
    """มือซ้าย (ถือฝัก): จุดมือ + ทิศฝัก (ฝักอยู่ข้างสะโพก ปลายชี้หลัง — ไม่คุมทิศ = ฝักเหวี่ยงไปตามแขน)"""
    xp, xr = _get(vals, L_PARAMS), _get(ref, L_PARAMS)

    def cost(v, x):
        W = world(v, ["mb_hand_l3", "bone2"])
        e = float(np.sum((W["mb_hand_l3"][1] - hand) ** 2)) / 4.0
        if sdir is not None:
            e += 25.0 * (1.0 - float(np.dot(sheath(W)[1], sdir)))
        return e + 0.3 * ssp.continuity(x, xp, xr) + ssp.box(x, ssp.ARM_L_BOX)
    return _multi_solve(vals, L_PARAMS, cost, xp, xr, [40, 40, 40, 30], tries=3)


STAND_SHEATH = None


def stand_sheath_dir():
    global STAND_SHEATH
    if STAND_SHEATH is None:
        STAND_SHEATH = sheath(world(stand_vals(), ["bone2"]))[1]
    return STAND_SHEATH


def build_key(prev, spec, stand):
    """เหมือน spear_skill_proto.build_key แต่ทำมือซ้าย (ถือฝัก) ก่อนมือขวา + รองรับ
    blade (ทิศใบ) / hand (จุดมือขวาเทียบไหล่) / iai (มือขวาจับด้ามที่ปากฝัก ใบอยู่ในฝัก) / sheath_rot (มุม bone2)"""
    v = copy.deepcopy(prev)
    s = stand
    v["PRoot"] = ([0.0, spec.get("root_yaw", s["PRoot"][0][1]), 0.0], list(spec.get("root_pos", [0.0, 0.0, 0.0])))
    for k, b in (("body1", "PBody1"), ("body2", "PBody2")):
        if k in spec:
            v[b] = (list(spec[k]), [0.0, 0.0, 0.0])
    v["bone2"] = (list(spec.get("sheath_rot", s["bone2"][0])), list(s["bone2"][1]))
    if "feet" in spec:
        Ws = world(s, ["PRightLeg2", "PLeftLeg2"])
        feet = {}
        for side, off in spec["feet"].items():
            tgt = foot(Ws, side) + np.asarray(off, float)
            if spec.get("feet_follow"):
                yaw = spec.get("root_yaw", 0.0) - s["PRoot"][0][1]
                c, sn = math.cos(math.radians(-yaw)), math.sin(math.radians(-yaw))
                tgt = np.array([[c, 0, sn], [0, 1, 0], [-sn, 0, c]]) @ tgt
            tgt[1] = spec.get("lift", {}).get(side, 0.0)
            feet[side] = tgt
        v = ssp.ik_legs(v, feet, s)
    if "left" in spec:
        W = world(v, ["PLeftArm1"])
        sdir = spec.get("sheath_dir")
        if sdir is None:                              # ฝักชี้หลังแบบท่ายืน หมุนตามตัว
            sdir = yaw_rot(spec.get("root_yaw", STAND_YAW) - STAND_YAW) @ stand_sheath_dir()
        v, _ = ik_left2(v, W["PLeftArm1"][1] + np.asarray(spec["left"], float), unit(sdir), s)
    if spec.get("iai"):
        W = world(v, ["bone2"])
        mouth, sd = sheath(W)
        out = spec.get("iai_out", 0.0)               # ดึงดาบออกจากฝักไปแล้วกี่ pixel
        hand = mouth + sd * (SH_LEN - tip_dist()) - sd * out
        v, _ = ik_right2(v, sd, hand, s, spec.get("w_hand", 2.0), spec.get("elbow_lim", -60.0))
    elif "blade" in spec:
        W = world(v, ["PRightArm1"])
        hand = W["PRightArm1"][1] + np.asarray(spec["hand"], float) if "hand" in spec else None
        v, _ = ik_right2(v, unit(spec["blade"]), hand, s, spec.get("w_hand", 1.0), spec.get("elbow_lim", -60.0))
    if spec.get("iai") or "blade" in spec:
        W = world(v, ["bone", "bone3"])
        want = sd if spec.get("iai") else unit(spec["blade"])
        ang = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(ssp.spear_dir(W), want))))))
        herr = float(np.linalg.norm(W["bone3"][1] - hand)) if hand is not None else 0.0
        REPORT.append((ang, herr))
    if "look" in spec:
        v, _ = ssp.ik_head(v, unit(spec["look"]), s)
    return v


ssp.build_key = build_key
REPORT = []


def build_clip(keys, length):
    """keys = [(t, spec | 'stand')] -> คลิป / spec "unwrap": N = มุม PRoot y หลังคีย์นี้บวก N (pre/post = ท่าเดียวกัน)"""
    REPORT.clear()
    clip, frames = ssp.build_clip([(t, k) for t, k in keys], length)
    ts = [t for t, k in keys if isinstance(k, dict) and (k.get("iai") or "blade" in k)]
    bad = [(t, a, h) for t, (a, h) in zip(ts, REPORT) if a > 8 or h > 1.5]
    print(f"  IK: ใบคลาดสูงสุด {max(a for a, _ in REPORT):.1f}° / มือคลาดสูงสุด {max(h for _, h in REPORT):.2f}"
          + (f"  คีย์ที่คลาดมาก: {[(t, round(a), round(h, 1)) for t, a, h in bad]}" if bad else ""))
    rot = clip["bones"]["PRoot"]["rotation"]
    for t, spec in keys:                              # มุมของคีย์หลัง unwrap เขียนเป็นค่าหลังตัดแล้วใน spec เอง
        tk = ssp._t(t)
        if isinstance(spec, dict) and spec.get("unwrap"):
            pre = list(rot[tk])
            rot[tk] = {"pre": pre, "post": [pre[0], ssp._r(pre[1] + spec["unwrap"]), pre[2]]}
    st = stand_vals()["PRoot"][0][1]
    last = rot[ssp._t(keys[-1][0])]
    last = last["post"] if isinstance(last, dict) else last
    if abs(last[1] - st) > 1e-6:
        raise SystemExit(f"✘ มุม PRoot คีย์สุดท้าย {last[1]} ไม่เท่าท่ายืน {st} — blend ออกจะหมุนย้อน")
    return clip, frames


# ---------------------------------------------------------------- ชิ้นส่วนท่า
STAND_YAW = 35.0
WIDE = {"r": B * 3.0 + R * 1.5, "l": F * 3.0 + L * 0.5}       # ยืนกว้าง ขวาถอยหลัง ซ้ายนำ
LUNGE = {"r": B * 4.5 + R * 1.5, "l": F * 5.0 + L * 0.5}
LOW = {"r": B * 3.5 + R * 2.0, "l": F * 3.5 + L * 1.5}


MIN_ELEV = -12.0      # ดาบยาว ~2.4 บล็อก มือสูง ~12 px: ใบก้มเกิน ~15° ปลายจมดิน -> ฟันลงสุดแค่ -12°


def floor_clamp(d, lo=MIN_ELEV):
    """ใบก้มเกิน lo องศา -> ยกขึ้นเหลือ lo (คงทิศแนวราบ) กันปลายดาบจมดิน"""
    d = unit(d)
    if d[1] >= math.sin(math.radians(lo)):
        return d
    h = np.array([d[0], 0.0, d[2]])
    h = unit(h) if np.linalg.norm(h) > 1e-6 else F
    return unit(h * math.cos(math.radians(lo)) + U * math.sin(math.radians(lo)))


def arc(f, e2, a):
    r = math.radians(a)
    return unit(f * math.cos(r) + e2 * math.sin(r))


def swing(times, yaws, face, tilt, a0, a1, pos, feet=WIDE, follow=False, lean=(10, 0), reach=8.2, drop=0.25,
          left=None, look_dn=0.15, extra=None, front=0.35, twist=0.0, w_hand=1.0):
    """ฟัน 1 ครั้ง: ใบกวาดในระนาบ (หน้า f ของทิศ face, แกนกวาด e2 = ขวา·cos(tilt) + บน·sin(tilt)) จากมุม a0 -> a1
    times/yaws = คีย์ (มุมตัวทีละคีย์ ตัวหมุนตามแรงฟัน) / a บวก = ฝั่ง e2 (ขวา/บน) / มือยื่นตามใบ (เลยหน้านิด ๆ)"""
    n = len(times)
    out = []
    for i, (t, yaw) in enumerate(zip(times, yaws)):
        u = i / (n - 1) if n > 1 else 0.0
        fc = face + (yaw - yaws[0]) if follow else face
        f = yaw_dir(fc)
        e2 = yaw_dir(fc + 90) * math.cos(math.radians(tilt)) + U * math.sin(math.radians(tilt))
        d = floor_clamp(arc(f, e2, a0 + (a1 - a0) * u))
        r = reach(u) if callable(reach) else reach
        hand = unit(d * 0.8 + f * front + DN * drop) * r
        p = pos(u) if callable(pos) else pos
        # อกบิดตามดาบ (twist = สัดส่วนของมุมดาบเทียบหน้าตัว, จำกัด ±22°) — ฟันแล้วตัวไปด้วย ไม่ใช่แขนเหวี่ยงอย่างเดียว
        az = math.degrees(math.atan2(float(np.dot(d, yaw_dir(fc + 90))), float(np.dot(d, f))))
        ty = max(-22.0, min(22.0, twist * az))
        spec = {"root_yaw": yaw, "root_pos": p, "body1": [lean[0] * 0.5, lean[1] + ty * 0.6, 0],
                "body2": [lean[0], lean[1] * 0.4 + ty * 0.4, 0],
                "feet": feet, "feet_follow": follow, "blade": d, "hand": hand, "w_hand": w_hand,
                "left": left if left is not None else rel(yaw, *LEFT_HOLD), "look": unit(yaw_dir(fc) + DN * look_dn)}
        if extra:
            spec.update(extra(u) if callable(extra) else extra)
        out.append((t, spec))
    return out


# ---------------------------------------------------------------- ท่า 7 (คลิป 2.1 / ฟัน 5 แฉกที่ 1.4)
def skill1():
    """0.25 ถอยตัว ยกดาบขึ้นเหนือไหล่ขวา (ปลายชี้หลัง) / 0.6-1.2 ย่อลึก ง้างค้างรวมพลัง (เสียงไต่ขึ้น) /
    1.28-1.5 ก้าวพุ่งฟันลงตรงหน้า (1.4 ใบผ่านแนวราบตรงหน้า = จังหวะ 5 แฉกพุ่ง) / 1.6-1.85 ค้างปลายดาบต่ำ / 2.1 ยืน"""
    up_back = unit(U * 0.75 + B * 0.55 + R * 0.25)
    keys = [
        (0.0, "stand"),
        # ยกดาบผ่านข้างหน้าขึ้นไป (ไม่ให้แขนเหวี่ยงออกข้างตอน interpolate)
        (0.12, {"root_yaw": 40, "root_pos": [0, -0.4, 0.3], "body1": [-4, 7, 0], "body2": [-3, 2, 0], "feet": WIDE,
                "blade": unit(F * 0.55 + U * 0.6 + R * 0.35), "hand": rel(40, 4.0, 2.5, 3.0), "left": rel(40, *LEFT_HOLD),
                "look": F}),
        (0.25, {"root_yaw": 45, "root_pos": [0, -0.8, 0.6], "body1": [-4, 10, 0], "body2": [-6, 4, 0], "feet": WIDE,
                "blade": up_back, "hand": rel(45, 1.5, 2.5, 6.5), "left": rel(45, *LEFT_HOLD), "look": unit(F + DN * 0.05)}),
        (0.6, {"root_yaw": 55, "root_pos": [0, -2.0, 1.0], "body1": [-2, 14, 0], "body2": [-4, 6, 0], "feet": WIDE,
               "blade": unit(U * 0.55 + B * 0.8 + R * 0.2), "hand": rel(55, 0.5, 3.0, 6.0), "left": rel(55, *LEFT_HOLD),
               "look": unit(F + DN * 0.1)}),
        (1.2, {"root_yaw": 58, "root_pos": [0, -2.4, 1.0], "body1": [0, 15, 0], "body2": [-3, 7, 0], "feet": WIDE,
               "blade": unit(U * 0.5 + B * 0.85 + R * 0.15), "hand": rel(58, 0.3, 3.0, 5.6), "left": rel(58, *LEFT_HOLD),
               "look": unit(F + DN * 0.1)}),
    ]
    # ฟันลง: ใบกวาดในระนาบตั้ง (หน้า-บน) จากชี้หลังบน -> ชี้ลงหน้า / ตัวพุ่งไปหน้า (root z -) + หันเข้าหน้าตรง
    #   1.4 = คีย์ที่ 5 จาก 6 (u 0.8) -> มุม 150 + (-22 - 150) * 0.8 = 12 = ใบผ่านแนวราบตรงหน้าพอดี
    #   (ดาบยาว ~2.4 บล็อก: ฟันเลยลงต่ำกว่า -30° ปลายดาบจมดิน)
    keys += swing([1.25, 1.3, 1.34, 1.37, 1.4, 1.46], [52, 42, 32, 24, 16, 10], 0, 90, 150, -22,
                  lambda u: [0, -2.4 - 0.8 * u, 1.0 - 4.0 * u], feet=LUNGE, lean=(16, 0), reach=8.8, drop=0.1,
                  look_dn=0.25)
    low = unit(F * 0.85 + DN * 0.32 + R * 0.15)
    keys += [
        (1.6, {"root_yaw": 8, "root_pos": [0, -3.3, -3.0], "body1": [10, -2, 0], "body2": [18, -1, 0], "feet": LUNGE,
               "blade": low, "hand": rel(8, 5.5, 1.0, -5.0), "left": rel(8, *LEFT_HOLD), "look": unit(F + DN * 0.2)}),
        (1.85, {"root_yaw": 10, "root_pos": [0, -3.1, -2.8], "body1": [9, -2, 0], "body2": [16, -1, 0], "feet": LUNGE,
                "blade": low, "hand": rel(10, 5.5, 1.0, -5.2), "left": rel(10, *LEFT_HOLD), "look": unit(F + DN * 0.15)}),
        # ลุกขึ้น ดาบกลับมาต่ำขวาหน้าแบบท่ายืน (ไม่ให้แขนเหวี่ยงตอน blend เข้าท่ายืน)
        (1.98, {"root_yaw": 25, "root_pos": [0, -1.2, -1.0], "body1": [-2, 3, 0], "body2": [4, 0, 0],
                "feet": {"r": B * 1.5 + R * 1.0, "l": F * 1.5 + L * 0.3},
                "blade": unit(F * 0.55 + R * 0.75 + DN * 0.3), "hand": rel(25, 3.5, 3.5, -6.0), "left": rel(25, *LEFT_HOLD),
                "look": F}),
        (2.1, "stand"),
    ]
    return build_clip(keys, 2.1)


# ---------------------------------------------------------------- ท่า 14 (คลิป 3.0 / วงฟันรอบตัวที่ 0.6)
def skill2():
    """0.2-0.4 บิดตัวไปขวา ง้างดาบไว้หลังซ้ายต่ำ / 0.45-0.75 หมุนซ้ายฟันรอบตัว 1 รอบ ใบกวาดแนวราบ (0.6 วงแผ่) /
    0.95 ฟันเฉียงลง ขวา->ซ้าย / 1.3 ฟันขึ้น ซ้าย->ขวา / 1.65 ฟันแนวราบหมุนครึ่งรอบ / 2.0 ฟันลงจากเหนือหัว /
    2.35 สะบัดดาบ (ชิบุริ) ค้าง / 3.0 ยืน"""
    keys = [
        (0.0, "stand"),
        (0.2, {"root_yaw": 85, "root_pos": [0, -1.4, 0], "body1": [4, 12, 0], "body2": [6, 6, 0], "feet": LOW,
               "blade": bdir(85 - 150, -8), "hand": rel(85, 1.0, -4.5, -3.0),
               "left": rel(85, *LEFT_HOLD), "look": unit(F + DN * 0.1)}),
        (0.4, {"root_yaw": 95, "root_pos": [0, -1.8, 0], "body1": [6, 14, 0], "body2": [8, 7, 0], "feet": LOW,
               "blade": bdir(95 - 160, -6), "hand": rel(95, 0.5, -5.0, -2.5),
               "left": rel(95, *LEFT_HOLD), "look": unit(F + DN * 0.1)}),
    ]
    # หมุนซ้าย 1 รอบ (95 -> -265) ใบยื่นแนวราบไปข้างหน้า-ซ้ายของอก / ตัด 360 ที่คีย์สุดท้ายของรอบ (-265 -> 95)
    spin = swing([0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75], [95, 35, -25, -85, -145, -205, -265], 95, 0, 25, -35,
                 [0, -2.0, 0], feet=LOW, follow=True, lean=(8, 0), reach=8.8, drop=0.2)
    spin[-1][1]["unwrap"] = 360
    keys += spin
    keys += swing([0.85, 0.92, 0.97, 1.03], [110, 85, 60, 45], 60, 45, 120, -60, [0, -1.8, -0.5], feet=LOW, lean=(12, 0))
    keys += swing([1.18, 1.25, 1.3, 1.36], [10, 30, 50, 65], 40, -40, -110, 70, [0, -1.4, -0.5], feet=LOW, lean=(4, 0))
    keys += swing([1.52, 1.58, 1.65, 1.72], [100, 60, 20, -20], 60, 0, 90, -80, [0, -2.0, -0.6], feet=LOW, follow=True,
                  lean=(10, 0))
    keys += swing([1.86, 1.93, 2.0, 2.06], [-10, 0, 10, 15], 5, 90, 140, -50, [0, -1.6, -0.8], feet=LOW, lean=(14, 0),
                  look_dn=0.25)
    keys += [
        (2.35, {"root_yaw": 25, "root_pos": [0, -1.0, -0.4], "body1": [4, 6, 0], "body2": [6, 3, 0], "feet": LOW,
                "blade": bdir(25 + 70, -10), "hand": rel(25, 2.0, 6.0, -4.0),
                "left": rel(25, *LEFT_HOLD), "look": unit(F + DN * 0.05)}),
        (2.65, {"root_yaw": 30, "root_pos": [0, -0.6, -0.2], "body1": [0, 3, 0], "body2": [2, 1, 0],
                "feet": {"r": B * 1.5 + R * 1.0, "l": F * 1.5 + L * 0.5},
                "blade": bdir(30 + 65, -10), "hand": rel(30, 2.5, 5.0, -4.5),
                "left": rel(30, *LEFT_HOLD), "look": F}),
        (3.0, "stand"),
    ]
    return build_clip(keys, 3.0)


# ---------------------------------------------------------------- อัลติรุ่น 2 (6 ต.ค. บ่าย — เก็บไว้ดูเฉย ๆ ไม่ใช้แล้ว ใช้ skill3_v3)
def skill3_v2():
    """0.15-0.45 ย่อลึก มือขวาจับด้ามที่ปากฝัก (ดาบอยู่ในฝัก — "ชักดาบออกมา") / 0.55-0.68 ชักฟันแนวนอน ซ้าย->ขวา (0.6) /
    ฟันรอบตัว 9 ครั้ง ทุก 0.5 วิ (1.1 .. 5.1) แนวฟันเปลี่ยนทุกครั้ง หมุนรอบตัวที่ 2.6 และ 4.6 (ตัด 360 ให้มุมกลับที่เดิม) /
    5.1 ฟันลงปิดท้าย ย่อค้าง / 5.5 ยืน (บัพเบอร์เซิร์กติดตอนจบท่า)"""
    keys = [(0.0, "stand")]
    # ชักดาบ: ฝักเอียงไปหน้า-ต่ำ (หมุน bone2) มือขวาไขว้มาจับด้าม
    #   แขนยาวไม่ถึงสะโพกซ้ายถ้าตัวตรง -> บิดอกไปทางซ้าย + มือซ้ายดันฝักมาหน้าท้อง (ปากฝักหน้า-กลาง ปลายฝักชี้หลังซ้ายต่ำ)
    iai_pose = {"root_yaw": 50, "root_pos": [0, -2.6, 0.6], "body1": [14, -18, 0], "body2": [12, -14, 0], "feet": LUNGE,
                "left": rel(50, 5.0, -1.2, -6.0), "sheath_dir": rel(50, -0.8, -0.45, -0.3), "iai": True,
                "look": unit(F + DN * 0.15)}
    #   (6 ต.ค.) ตอนจับด้ามที่ฝักศอกต้องงอ (แขนไขว้มาสะโพกซ้าย) -> ยอมงอถึง -115 เฉพาะช่วงนี้ แล้วกลับมาแขนตรงตอนชักฟัน
    iai_pose = dict(iai_pose, elbow_lim=-115.0)
    # 0.08 ยกดาบขึ้นหน้าอกก่อน แล้วค่อยลงไปที่ปากฝัก (ตรงจากท่ายืนไปฝัก = ใบหมุน 145° ใน 0.15 วิ เหวี่ยงอ้อม)
    keys += [(0.08, {"root_yaw": 45, "root_pos": [0, -0.8, 0.2], "body1": [6, -6, 0], "body2": [5, -5, 0], "feet": LUNGE,
                     "blade": unit(F * 0.25 + U * 0.9 + L * 0.3), "hand": rel(45, 4.0, -1.0, -2.5), "w_hand": 0.8,
                     "elbow_lim": -100.0, "left": rel(45, 4.0, -1.5, -6.5), "sheath_dir": rel(45, -0.8, -0.45, -0.3),
                     "look": F})]
    keys += [(0.15, dict(iai_pose, root_pos=[0, -1.6, 0.4])), (0.45, iai_pose),
             (0.53, dict(iai_pose, root_yaw=48, iai_out=5.0))]

    # ฟันทุกครั้ง: 5 คีย์ t0-0.12 .. t0+0.1 / จุดฟันโดน (t0 = จังหวะดาเมจใน CFG) = กลางวง ใบผ่านหน้าตัวพอดี
    #   แขนยืดสุดกลางวง (8.8) งอนิด ๆ ต้น-ปลายวง (7.8) / มือวิ่งเป็นวงหน้าอก (front 0.6) / อกบิดตามดาบ (twist)
    #   ปลายวงของครั้งก่อน = ต้นวงของครั้งถัดไป -> ฟันต่อเนื่องเป็นจังหวะ ไม่สะบัดกลับไปตั้งท่าใหม่ทุกครั้ง
    def reach(u):
        return 7.8 + 1.0 * math.sin(math.pi * u)

    def strike(t0, yaws, face, tilt, a0, a1, pos=(0, -1.9, -0.4), follow=False, lean=(10, 0), feet=LOW, look_dn=0.12,
               hit=0.55):
        """hit = ส่วนของวงที่ผ่านไปแล้วตอน t0 (ฟันแนวราบ 0.55 = ใบผ่านหน้าตัว / ฟันลงจากเหนือหัว 0.85 = ใบลงถึงแนวราบ)"""
        n = len(yaws)
        span = 0.22 if n <= 5 else 0.32
        times = [round(t0 - span * hit + i * span / (n - 1), 4) for i in range(n)]
        return swing(times, list(yaws), face, tilt, a0, a1, list(pos) if not callable(pos) else pos, feet=feet,
                     follow=follow, lean=lean, reach=reach, drop=0.15, front=0.6, twist=0.25, w_hand=0.6,
                     look_dn=look_dn, extra={"elbow_lim": -60.0})

    def raise_up(t, yaw, face, pos=(0, -1.2, 0.2)):
        """ง้างดาบขึ้นเหนือหัว (ใบชี้หลัง-บน มือเหนือหน้าผาก ศอกงอได้) ก่อนฟันลง"""
        return (t, {"root_yaw": yaw, "root_pos": list(pos), "body1": [-6, 0, 0], "body2": [-8, 0, 0], "feet": LOW,
                    "blade": unit(yaw_dir(face + 180) * 0.55 + U * 0.8), "hand": rel(yaw, 2.0, 1.0, 6.5), "w_hand": 0.8,
                    "elbow_lim": -95.0, "left": rel(yaw, *LEFT_HOLD), "look": unit(yaw_dir(face) + U * 0.05)})

    # 0.6 ชักฟันแนวราบ ซ้าย -> ขวา (ใบออกจากฝักไปขวา)
    keys += strike(0.6, (42, 30, 18, 8, 0), 15, 0, -80, 80, pos=(0, -2.4, -0.6), feet=LUNGE, lean=(14, -6))
    # 1.1 ฟันกลับ ขวา -> ซ้าย (ต่อจากปลายวงชัก)
    keys += strike(1.1, (5, -5, -15, -22, -28), -12, 5, 85, -80)
    # 1.6 ฟันเฉียงขึ้น ซ้ายล่าง -> ขวาบน
    keys += strike(1.6, (-25, -15, -2, 10, 18), 0, 40, -80, 85, lean=(6, 0))
    # 2.1 ฟันเฉียงลง ขวาบน -> ซ้ายล่าง
    keys += strike(2.1, (20, 12, 2, -8, -15), 5, 40, 95, -75, lean=(14, 0))
    # 2.6 หมุนซ้ายเต็มรอบ ใบแนวราบนำไปทางซ้าย (ตัด 360 ที่คีย์สุดท้าย -> มุมเท่าต้นรอบ)
    spin = strike(2.6, (-15, -75, -135, -195, -255, -315, -375), -15, 0, -35, -50, follow=True, lean=(8, 0))
    spin[-1][1]["unwrap"] = 360
    keys += spin
    # 3.1 ฟันลงจากเหนือหัว (ง้าง 2.85)
    keys += [raise_up(2.85, -8, 0)]
    keys += strike(3.1, (-5, 0, 5, 8, 10), 0, 90, 140, -10, pos=(0, -2.2, -0.8), lean=(16, 0), look_dn=0.25, hit=0.85)
    # 3.6 ฟันเสยขึ้น ซ้ายล่าง -> ขวาบน (ต่อจากปลายดาบต่ำหน้า)
    keys += strike(3.6, (5, 15, 25, 32, 38), 20, 60, -70, 90, lean=(4, 0))
    # 4.1 ฟันเฉียงลง ขวาบน -> ซ้ายล่าง
    keys += strike(4.1, (40, 30, 20, 10, 2), 20, 45, 100, -70, lean=(14, 0))
    # 4.6 หมุนขวาเต็มรอบ ใบแนวราบนำไปทางขวา (ตัด -360)
    spin = strike(4.6, (0, 60, 120, 180, 240, 300, 360), 0, 0, 35, 50, follow=True, lean=(8, 0))
    spin[-1][1]["unwrap"] = -360
    keys += spin
    # 5.1 ฟันลงปิดท้ายเต็มแรง ย่อลึก (ง้าง 4.88)
    keys += [raise_up(4.82, 10, 15, pos=(0, -0.8, 0.3))]
    keys += strike(5.1, (12, 15, 18, 20, 22), 15, 90, 150, -10,
                   pos=lambda u: [0, -1.4 - 1.8 * u, -0.2 - 1.2 * u], lean=(18, 0), look_dn=0.25, hit=0.85)
    keys += [
        (5.32, {"root_yaw": 25, "root_pos": [0, -3.0, -1.3], "body1": [10, -2, 0], "body2": [16, -1, 0], "feet": LOW,
                "blade": bdir(25 - 15, -10), "hand": rel(25, 5.5, 0.5, -4.5), "elbow_lim": -60.0,
                "left": rel(25, *LEFT_HOLD), "look": unit(F + DN * 0.15)}),
        (5.5, "stand"),
    ]
    NATURAL["on"] = True
    try:
        return build_clip(keys, 5.5)
    finally:
        NATURAL["on"] = False


# ---------------------------------------------------------------- อัลติรุ่น 3 (6 ต.ค. ดึก)
# ผู้ใช้: "ลองทำมาใหม่หน่อยเซ็ตอนิเมชั่น ให้ดี ๆ ... ตอนแรกมันเป็นแบบแขนพับ ดาบจับดูไม่เหมือนฟิสิกส์
#          ให้มีความเป็นคนที่ใช้อาวุธดาบหน่อย" (ผู้ใช้ล้างท่า Skill-YKatana-3 ในแพ็กเป็นท่ายืนนิ่งรอไว้แล้ว)
#  - จับสองมือตอนฟันหลัก: มือซ้ายจับด้ามใต้มือขวา (GRIP2 ตามแนวด้าม) / ชักดาบ + สะบัดดาบ (ชิบุริ) = มือเดียว มือซ้ายจับฝัก
#  - ฝักเหน็บเอว: bone2 หมุน+เลื่อนชดเชยแขนซ้ายทุกคีย์ ให้ฝักอยู่ที่เอว (PWaist) เท่าท่ายืนเสมอ -> มือซ้ายไปจับด้ามได้ ฝักไม่ลอยตามมือ
#  - คมดาบหันไปทางที่ฟัน: คม = แกน +x ของใบ (ท่ายืนคมชี้พื้น) / ข้อมือจริง: bone x ±25 (กระดก) bone z -75..0 (เอียง) ไม่หมุนรอบแกนใบ
#  - เท้าวางคงที่ระหว่างฟัน ตัว (PRoot) พุ่งไปข้างหน้า + ย่อ = ถ่ายน้ำหนักลงเท้าหน้า / เปลี่ยนทิศ = ก้าว (ยกเท้า) / หัวมองทิศที่ฟัน
#  - ฟันทีละทิศรอบตัว (หน้า -> ขวา -> หลัง -> หมุน -> ...) ระหว่างครั้งมีคีย์ "ตั้งดาบ" กลางทาง (ไม่ให้ interpolate ผ่านตัว)
GRIP2 = 3.4               # มือซ้ายห่างมือขวาตามด้าม (pivot มือขวาถึงปลายด้าม 4.2)
R6_PARAMS = R_PARAMS + [("bone", "rot", 0)]
_BELT = None


def euler_near(M, near):
    """M = Rz·Ry·Rx -> (x, y, z) องศา เลือกคำตอบ (2 แบบ + บวกลบ 360) ที่ใกล้ near สุด — กันมุมกระโดดระหว่างคีย์"""
    yv = math.asin(max(-1.0, min(1.0, -M[2, 0])))
    xv, zv = math.atan2(M[2, 1], M[2, 2]), math.atan2(M[1, 0], M[0, 0])
    best = None
    for sol in ((xv, yv, zv), (xv + math.pi, math.pi - yv, zv + math.pi)):
        d = [math.degrees(a) for a in sol]
        d = [a + 360.0 * round((n - a) / 360.0) for a, n in zip(d, near)]
        c = sum((a - n) ** 2 for a, n in zip(d, near))
        if best is None or c < best[0]:
            best = (c, d)
    return best[1]


def belt_rel():
    """ท่ายืน: ฝัก (bone2) + มือซ้ายที่จับฝัก เทียบเอว PWaist"""
    global _BELT
    if _BELT is None:
        W = world(stand_vals(), ["bone2", "PWaist", "mb_hand_l3"])
        Mw, Ow = W["PWaist"]
        M2, O2 = W["bone2"]
        _BELT = (Mw.T @ M2, Mw.T @ (O2 - Ow), Mw.T @ (W["mb_hand_l3"][1] - Ow))
    return _BELT


def belt_world(W):
    """ฝักที่เอว (ตามเอวตอนนี้): (M ของ bone2, pivot, จุดมือซ้ายจับฝัก, ปากฝัก, ทิศฝัก)"""
    Mw, Ow = W["PWaist"]
    Mr, Or, Lr = belt_rel()
    M2, O2 = Mw @ Mr, Ow + Mw @ Or
    piv = pp.RIG["bone2"]["pivot"]
    mouth = O2 + M2 @ (np.array([SH_C[0], SH_Y0, SH_C[2]]) - piv)
    return M2, O2, Ow + Mw @ Lr, mouth, unit(M2 @ np.array([0.0, 1.0, 0.0]))


def hold_belt(v):
    """bone2 = ฝักอยู่ที่เอวเท่าท่ายืน ไม่ว่าแขนซ้ายจะอยู่ไหน (คำนวณตรง ไม่ต้อง IK)"""
    W = world(v, ["PLeftArm2", "PWaist"])
    Mp, Op = W["PLeftArm2"]
    Md, Od, _l, _m, _d = belt_world(W)
    b = pp.RIG["bone2"]
    r0, _p0 = v["bone2"]
    E = euler_near(Mp.T @ Md, [b["rot"][0] - r0[0], b["rot"][1] - r0[1], b["rot"][2] + r0[2]])
    r = [b["rot"][0] - E[0], b["rot"][1] - E[1], E[2] - b["rot"][2]]
    local = Mp.T @ (Od - Op) - (b["pivot"] - pp.RIG[b["parent"]]["pivot"])
    v["bone2"] = ([float(x) for x in r], [float(-local[0]), float(local[1]), float(local[2])])
    return v


def ik_right3(vals, d, hand, edge, ref, w_hand=1.0, elbow_lim=-60.0):
    """แขนขวา + ข้อมือ 6 ค่า: ทิศใบ / จุดมือ / ทิศคม + ท่าแบบผู้ใช้ (style_lib) + ศอก/ข้อมืออยู่ในช่วงที่คนจริงทำได้"""
    xp, xr = _get(vals, R6_PARAMS), _get(ref, R6_PARAMS)
    Wc = world(vals, ["PBody2"])
    Mc = Wc["PBody2"][0]
    dc = Mc.T @ d
    lib = style_lib()
    score = [2.0 * (1.0 - float(np.dot(dc, ld))) for ld, _lh, _x in lib]
    near = [list(lib[i][2]) + [0.0] for i in np.argsort(score)[:3]]
    xs = near[0]

    def cost(v, x):
        W = world(v, ["bone", "bone3"])
        M = W["bone"][0]
        bd = unit(M @ np.array([0.0, 1.0, 0.0]))
        e = 60.0 * (1.0 - float(np.dot(bd, d)))
        if hand is not None:
            e += w_hand * float(np.sum((W["bone3"][1] - hand) ** 2)) / 4.0
        if edge is not None:
            ew = M @ np.array([1.0, 0.0, 0.0])
            e += 14.0 * (1.0 - float(np.dot(unit(ew - bd * float(np.dot(ew, bd))), edge)))
        st = 0.2 * sum(((a - b) / 60.0) ** 2 for a, b in zip(x[:5], xs[:5]))
        el = 0.03 * (max(0.0, elbow_lim - x[3]) ** 2 + max(0.0, x[3] + 2.0) ** 2)
        wr = 0.01 * (max(0.0, -75.0 - x[4]) ** 2 + max(0.0, x[4]) ** 2) + 0.03 * max(0.0, abs(x[5]) - 25.0) ** 2
        return e + 0.3 * ssp.continuity(x, xp, xr) + st + el + wr + ssp.box(x, ssp.ARM_R_BOX)
    best = None
    for x0 in [list(xp)] + near + [list(xr)]:
        v, c = ssp.solve(vals, R6_PARAMS, cost, x0, step=[40, 40, 40, 30, 30, 20], rounds=3)
        if best is None or c < best[1]:
            best = (v, c)
    return best


STANCE_READY = (2.5, 1.8, -2.5, -1.6)     # (เท้าขวา หน้า, ขวา, เท้าซ้าย หน้า, ขวา) เทียบทิศที่ฟัน — เท้าขวานำแบบเคนโด้
STANCE_LUNGE = (4.5, 1.8, -4.0, -1.6)
REPORT3 = []


def build_key3(prev, spec, stand):
    """คีย์อัลติรุ่น 3: face (ทิศที่ฟัน) / yaw (สะโพก) / move (ตัวพุ่ง หน้า, ขวา, ย่อ) / stance + lift (เท้า) /
    body1, body2 / blade + hand_c (มือขวาเทียบกลางอก) / edge (ทิศคม) / grip two|saya / iai / look"""
    v = copy.deepcopy(prev)
    s = stand
    face = spec["face"]
    yaw = spec.get("yaw", face)
    mf, mr, my = spec.get("move", (0.0, 0.0, 0.0))
    w = rel(face, mf, mr, 0.0)
    v["PRoot"] = ([0.0, yaw, 0.0], [float(-w[0]), float(my), float(w[2])])
    v["PBody1"] = (list(spec.get("body1", [0.0, 0.0, 0.0])), [0.0, 0.0, 0.0])
    v["PBody2"] = (list(spec.get("body2", [0.0, 0.0, 0.0])), [0.0, 0.0, 0.0])
    st = spec.get("stance", STANCE_READY)
    feet = {"r": rel(face, st[0], st[1], 0.0), "l": rel(face, st[2], st[3], 0.0)}
    for k, h in spec.get("lift", {}).items():
        feet[k][1] = h
    v = ssp.ik_legs(v, feet, s)
    W = world(v, ["PRightArm1", "PLeftArm1", "PWaist"])
    chest = (W["PRightArm1"][1] + W["PLeftArm1"][1]) / 2
    if spec.get("iai"):
        _m2, _o2, _lh, mouth, sd = belt_world(W)
        d = sd
        hand = mouth + sd * (SH_LEN - tip_dist()) - sd * spec.get("iai_out", 0.0)
        edge = None
    else:
        d = floor_clamp(spec["blade"])
        hand = chest + np.asarray(spec["hand_c"], float)
        edge = spec.get("edge")
    v, _ = ik_right3(v, d, hand, edge, s, spec.get("w_hand", 1.0), spec.get("elbow_lim", -60.0))
    W = world(v, ["bone", "bone3", "PLeftArm1", "PWaist", "PRightArm1"])
    if spec.get("grip", "two") == "two":
        lt = W["bone3"][1] - ssp.spear_dir(W) * GRIP2
    else:
        lt = belt_world(W)[2]
    v, _ = ik_left2(v, lt, None, s)
    v = hold_belt(v)
    W = world(v, ["bone", "bone3", "mb_hand_l3"])
    REPORT3.append((math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(ssp.spear_dir(W), d)))))),
                    float(np.linalg.norm(W["bone3"][1] - hand)), float(np.linalg.norm(W["mb_hand_l3"][1] - lt))))
    v, _ = ssp.ik_head(v, unit(spec.get("look", yaw_dir(face) + DN * 0.15)), s)
    return v


def _plane(face, tilt):
    f = yaw_dir(face)
    return f, unit(yaw_dir(face + 90) * math.cos(math.radians(tilt)) + U * math.sin(math.radians(tilt)))


def cut(t_hit, face, tilt, a0, a1, hit=0.55, span=0.26, n=6, yaw_lead=12.0, grip="two", one_hand=False,
        move=((0.5, 0.0, -1.4), (2.0, 0.0, -2.6)), lean=(4.0, 16.0), twist=0.3, spin=0.0, look_dn=0.15):
    """ฟัน 1 ครั้ง: ใบกวาดจากมุม a0 -> a1 ในระนาบ (หน้า, ขวา·cos tilt + บน·sin tilt) ของทิศ face
    t_hit = จังหวะดาเมจ (ส่วน hit ของวง) / สองมือ: มืออยู่หน้าอกตามใบ (ยืดสุดตอนโดน) / มือเดียว: แขนเหยียดตามใบ
    สะโพกนำ (yaw_lead: หมุนจาก +lead ไป -lead ตามทางฟัน) / ตัวพุ่ง + ย่อ ตาม move / spin = หมุนตัวเพิ่มทั้งวง (องศา)"""
    keys = []
    sign = 1.0 if a1 < a0 else -1.0                    # ฟันจากขวาไปซ้าย (a ลด) สะโพกหมุนซ้าย
    dirs = []
    for i in range(n):
        u = i / (n - 1)
        fc = face + spin * u
        f, e2 = _plane(fc, tilt)
        dirs.append((u, fc, f, e2, arc(f, e2, a0 + (a1 - a0) * u)))
    for i, (u, fc, f, e2, d) in enumerate(dirs):
        t = round(t_hit - span * hit + span * u, 4)
        dprev, dnext = dirs[max(0, i - 1)][4], dirs[min(n - 1, i + 1)][4]
        tg = dnext - dprev
        tg = tg - d * float(np.dot(tg, d))
        edge = unit(tg) if np.linalg.norm(tg) > 1e-4 else None
        dc = floor_clamp(d)
        if one_hand:
            hand_c = rel(fc, 0.0, 4.5, -1.0) + unit(dc * 0.8 + f * 0.4) * (7.5 + 1.0 * math.sin(math.pi * u))
        else:
            hand_c = unit(dc * 0.75 + f * 0.7) * (5.0 + 2.6 * math.sin(math.pi * min(1.0, u / max(hit, 1e-3) * 0.5)))
        az = math.degrees(math.atan2(float(np.dot(dc, yaw_dir(fc + 90))), float(np.dot(dc, f))))
        ty = max(-22.0, min(22.0, twist * az))
        k = min(1.0, u / max(hit, 1e-3))              # 0 -> 1 จนถึงจังหวะโดน (ตัวพุ่ง/ย่อ/เท้าก้าว เสร็จตอนโดน)
        mv = tuple(a + (b - a) * k for a, b in zip(*move))
        stc = tuple(a + (b - a) * k for a, b in zip(STANCE_READY, STANCE_LUNGE))
        lean_x = lean[0] + (lean[1] - lean[0]) * k
        keys.append((t, {"face": fc, "yaw": fc + sign * yaw_lead * (1.0 - 2.0 * u), "move": mv, "stance": stc,
                         "body1": [lean_x * 0.5, ty * 0.6, 0.0], "body2": [lean_x, ty * 0.4, 0.0],
                         "blade": dc, "hand_c": hand_c, "edge": edge, "grip": grip, "w_hand": 0.8,
                         "elbow_lim": -95.0 if u < 0.2 else -60.0,
                         "look": unit(yaw_dir(fc) + DN * look_dn)}))
    return keys


def bridge(k0, k1, t, lift=None):
    """คีย์กลางระหว่างฟันสองครั้ง: ทิศ/ใบ/มือ กึ่งกลาง (ใบผ่านด้านบน ไม่ลอดผ่านตัว) + ก้าวเท้า (ยกเท้าที่ย้ายมากสุด)"""
    a, b = k0[1], k1[1]
    ua = a.get("unwrap", 0.0)                          # หลังหมุนครบรอบ: ใช้ทิศหลังตัด 360 แล้ว
    face = (a["face"] + ua + b["face"]) / 2
    d = unit(unit(a["blade"]) + unit(b["blade"]) + U * 0.8)
    hand_c = (np.asarray(a["hand_c"]) + np.asarray(b["hand_c"])) / 2 + U * 1.5
    spec = {"face": face, "yaw": (a["yaw"] + ua + b["yaw"]) / 2, "move": tuple((x + y) / 2 for x, y in zip(a["move"], b["move"])),
            "stance": STANCE_READY, "body1": [2.0, 0.0, 0.0], "body2": [4.0, 0.0, 0.0], "blade": d, "hand_c": hand_c,
            "edge": None, "grip": b["grip"], "w_hand": 0.6, "elbow_lim": -95.0, "look": unit(yaw_dir(b["face"]) + DN * 0.1)}
    if lift:
        spec["lift"] = lift
    return (round(t, 4), spec)


def _bone2_E(r):
    b = pp.RIG["bone2"]["rot"]
    return [b[0] - r[0], b[1] - r[1], b[2] + r[2]]


def _bone2_r(E):
    b = pp.RIG["bone2"]["rot"]
    return [b[0] - E[0], b[1] - E[1], E[2] - b[2]]


def _wrap_near(E, near):
    return [a + 360.0 * round((n - a) / 360.0) for a, n in zip(E, near)]


def finalize_belt(clip, tol_px=1.0, tol_deg=4.0, rounds=4):
    """ฝักเหน็บเอว — เก็บงานหลังสร้างคลิป:
    1) มุม bone2 แต่ละคีย์เลือกได้ 2 แบบ (Euler สองทาง) + บวกลบ 360 — เลือกทางที่ต่อเนื่องสุดแล้วจบที่ค่าท่ายืน
       (เดิมเลือกใกล้คีย์ก่อนทีละคีย์ -> มุมสะสมเป็น -730 แล้วช่วงสุดท้ายฝักหมุนหลายรอบกลับไปท่ายืน)
    2) กลางคีย์ที่ฝักหลุดจากเอวเกิน tol (แขนซ้ายขยับเยอะ) -> แทรกคีย์ (ทุก bone = ค่า interpolate เดิม / bone2 = ค่าที่ฝักอยู่เอวพอดี)"""
    rot = clip["bones"]["bone2"]["rotation"]
    pos = clip["bones"]["bone2"].setdefault("position", {})
    ts = sorted(rot, key=float)
    prev = _bone2_E(rot[ts[0]])
    for t in ts[1:-1]:                                  # ทีละคีย์: ทาง Euler + 360 ที่ใกล้คีย์ก่อนสุด
        E = _bone2_E(rot[t] if isinstance(rot[t], list) else rot[t]["post"])
        cands = [_wrap_near(E, prev), _wrap_near([E[0] + 180.0, 180.0 - E[1], E[2] + 180.0], prev)]
        E = min(cands, key=lambda c: sum((a - b) ** 2 for a, b in zip(c, prev)))
        rot[t] = [ssp._r(x) for x in _bone2_r(E)]
        prev = E
    #   แขนซ้ายขยับรอบตัวทั้งท่า = มุมฝักเทียบแขน "พันรอบ" ไป 1 รอบ (หมุนใน 3 มิติแบบนี้ Euler คลายกลับต่อเนื่องไม่ได้)
    #   -> คีย์ก่อนท่ายืน: pre = ค่าที่ต่อเนื่อง / post = ค่าเดียวกันอีกทาง (ทิศฝักเท่ากันเป๊ะ ไม่กระตุก) ที่ใกล้ท่ายืน
    st = _bone2_E(rot[ts[-1]])
    t = ts[-2]
    cur = _bone2_E(rot[t])
    alt = min([_wrap_near(cur, st), _wrap_near([cur[0] + 180.0, 180.0 - cur[1], cur[2] + 180.0], st)],
              key=lambda c: sum((a - b) ** 2 for a, b in zip(c, st)))
    if sum((a - b) ** 2 for a, b in zip(alt, cur)) > 1.0:
        rot[t] = {"pre": rot[t], "post": [ssp._r(x) for x in _bone2_r(alt)]}
    for _ in range(rounds):
        ts = sorted({float(k) for k in clip["bones"]["PRightArm1"]["rotation"]})
        add = []
        for a, b in zip(ts, ts[1:]):
            m = (a + b) / 2
            W = pp.pose(clip, m)
            _m2, _o2, _l, mouth, sd = belt_world(W)
            mo, dd = sheath(W)
            if np.linalg.norm(mo - mouth) > tol_px or math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(dd, sd)))))) > tol_deg:
                add.append(m)
        if not add:
            break
        for m in add:
            v = pp.clip_values(clip, m)
            near = v["bone2"]
            v = hold_belt(v)
            r, p = v["bone2"]
            r = _bone2_r(_wrap_near(_bone2_E(r), _bone2_E(near[0])))
            tk = ssp._t(m)
            for bn, chs in clip["bones"].items():
                for ch, keys in chs.items():
                    if isinstance(keys, dict) and tk not in keys:
                        keys[tk] = [ssp._r(x) for x in pp.sample(keys, m)]
            rot[tk] = [ssp._r(x) for x in r]
            pos[tk] = [ssp._r(x) for x in p]
    for chs in clip["bones"].values():
        for ch in list(chs):
            if isinstance(chs[ch], dict):
                chs[ch] = dict(sorted(chs[ch].items(), key=lambda kv: float(kv[0])))
    return clip


def skill3_v3():
    """อัลติ จันทร์ร่วง 5.5 วิ — ดาเมจทุก 0.5 วิ 0.6..5.1 (CFG.s3.slashAt) = จังหวะฟันโดนทุกครั้ง
    0.08-0.53 ย่อลง มือขวาข้ามมาจับด้ามที่ปากฝัก (ฝักเหน็บเอว) / 0.6 ชักดาบฟันแนวราบมือเดียว (นุกิสึเกะ) ก้าวเท้าขวา /
    1.1 มือซ้ายมาจับด้าม ฟันลงตรงหน้า / 1.6 หันขวาฟันเฉียงลง (เคซะ) / 2.1 หันหลังฟันเฉียงขึ้น / 2.6 หมุนตัวฟันรอบ 1 รอบ /
    3.1 หันขวาฟันลง / 3.6 หันหน้าฟันเฉียงลงจากซ้าย / 4.1 หันซ้ายฟันเสยขึ้น / 4.6 หมุนกลับอีกรอบ / 5.1 หันหน้าฟันลงปิดเต็มแรง /
    5.25-5.4 สะบัดดาบ (ชิบุริ) มือซ้ายกลับไปจับฝัก / 5.5 ท่ายืน"""
    keys = [(0.0, "stand")]
    iai = {"face": 20, "yaw": 55, "move": (0.4, -0.5, -2.4), "stance": (2.5, 1.8, -2.5, -1.6),
           "body1": [14, -18, 0], "body2": [12, -14, 0], "iai": True, "grip": "saya", "w_hand": 2.0, "elbow_lim": -115.0,
           "look": unit(yaw_dir(10) + DN * 0.1)}
    keys += [(0.08, dict(iai, yaw=45, move=(0.2, 0.0, -0.8), body1=[6, -6, 0], body2=[5, -5, 0], iai=False,
                         blade=unit(F * 0.25 + U * 0.9 + L * 0.3), hand_c=rel(20, 5.0, -1.0, -4.0), w_hand=0.8,
                         elbow_lim=-100.0)),
             (0.15, dict(iai, move=(0.3, -0.3, -1.6))), (0.45, iai), (0.53, dict(iai, yaw=50, iai_out=5.0))]
    plan = [
        cut(0.6, 15, 0, -85, 70, hit=0.5, span=0.22, grip="saya", one_hand=True, yaw_lead=18,
            move=((0.6, 0.0, -2.4), (2.4, 0.0, -2.8)), lean=(10, 14)),           # ชักฟัน (มือเดียว)
        cut(1.1, 0, 90, 140, -12, hit=0.85, span=0.3),                            # ฟันลง
        cut(1.6, 90, 45, 130, -80, hit=0.6),                                      # เฉียงลง หันขวา
        cut(2.1, 180, 45, -85, 70, hit=0.5, move=((0.5, 0.0, -2.2), (1.5, 0.0, -1.6)), lean=(10, 4)),  # เฉียงขึ้น หันหลัง
        cut(2.6, 180, 0, 35, 45, hit=0.5, span=0.34, n=8, spin=360, yaw_lead=0, move=((0.0, 0.0, -2.0), (0.0, 0.0, -2.0)),
            lean=(8, 8), twist=0.0, grip="saya", one_hand=True),                  # หมุนตัวฟันรอบ (ขวา) มือเดียว
        cut(3.1, 90, 90, 140, -12, hit=0.85, span=0.3),                           # ฟันลง หันขวา
        cut(3.6, 0, -45, -130, 55, hit=0.65),                                      # เฉียงลงจากซ้าย หันหน้า
        cut(4.1, -90, -45, 80, -100, hit=0.45, move=((0.5, 0.0, -2.2), (1.5, 0.0, -1.6)), lean=(10, 4)),  # เสยขึ้น หันซ้าย
        cut(4.6, -90, 0, -35, -45, hit=0.5, span=0.34, n=8, spin=-360, yaw_lead=0, move=((0.0, 0.0, -2.0), (0.0, 0.0, -2.0)),
            lean=(8, 8), twist=0.0, grip="saya", one_hand=True),                  # หมุนตัวฟันรอบ (ซ้าย) มือเดียว
        cut(5.1, 0, 90, 145, -12, hit=0.85, span=0.32, move=((0.0, 0.0, -1.2), (2.8, 0.0, -3.4)), lean=(4, 20)),  # ฟันปิด
    ]
    for i, part in enumerate(plan):
        if i > 0:
            prev_end, nxt = keys[-1], part[0]
            gap = nxt[0] - prev_end[0]
            if gap > 0.08:
                moved = abs(nxt[1]["face"] - prev_end[1]["face"] - prev_end[1].get("unwrap", 0.0)) > 30
                keys.append(bridge(prev_end, nxt, prev_end[0] + gap * 0.5, lift={"l": 1.6} if moved else None))
        if abs(part[-1][1]["face"] - part[0][1]["face"]) >= 359:       # หมุนครบรอบ -> ตัด 360 ที่คีย์สุดท้าย
            part[-1][1]["unwrap"] = -360 if part[-1][1]["face"] > part[0][1]["face"] else 360
        keys += part
    # หลังหมุน (unwrap): คีย์ถัดไปเทียบทิศหลังตัดแล้ว -> ปรับ face ของคีย์ที่ตามมาให้ต่อเนื่อง (ทำใน plan แล้ว: หมุนกลับมาทิศเดิม)
    # ชิบุริ: สะบัดดาบลงขวา มือเดียว มือซ้ายกลับไปจับฝัก
    keys += [
        (5.27, {"face": 10, "yaw": 15, "move": (1.8, 0.0, -2.6), "stance": STANCE_LUNGE, "body1": [6, 4, 0], "body2": [10, 2, 0],
                "blade": unit(rel(10, 0.7, 0.6, 0.35)), "hand_c": rel(10, 6.0, 4.0, 1.0), "edge": unit(rel(10, 0.2, 0.3, -1.0)),
                "grip": "saya", "w_hand": 0.8, "look": unit(yaw_dir(10) + DN * 0.15)}),
        (5.36, {"face": 15, "yaw": 25, "move": (1.2, 0.0, -2.0), "stance": STANCE_READY, "body1": [2, 6, 0], "body2": [6, 3, 0],
                "blade": unit(rel(15, 0.55, 0.75, -0.2)), "hand_c": rel(15, 3.0, 8.0, -6.0), "edge": unit(rel(15, 0.1, 0.0, -1.0)),
                "grip": "saya", "w_hand": 0.8, "look": unit(yaw_dir(15) + DN * 0.1)}),
        (5.5, "stand"),
    ]
    old = ssp.build_key
    ssp.build_key = build_key3
    REPORT3.clear()
    try:
        clip, frames = ssp.build_clip([(t, k) for t, k in keys], 5.5)
    finally:
        ssp.build_key = old
    rot = clip["bones"]["PRoot"]["rotation"]
    for t, spec in keys:
        if isinstance(spec, dict) and spec.get("unwrap"):
            tk = ssp._t(t)
            pre = list(rot[tk])
            rot[tk] = {"pre": pre, "post": [pre[0], ssp._r(pre[1] + spec["unwrap"]), pre[2]]}
    finalize_belt(clip)
    a = max(r[0] for r in REPORT3); h = max(r[1] for r in REPORT3); lh = max(r[2] for r in REPORT3)
    print(f"  IK: ใบคลาดสูงสุด {a:.1f}° / มือขวาคลาด {h:.2f} / มือซ้าย (จับด้าม/ฝัก) คลาด {lh:.2f}")
    return clip, frames


SKILLS = (("Skill-YKatana-1", skill1), ("Skill-YKatana-2", skill2), ("Skill-YKatana-3", skill3_v3))


# ---------------------------------------------------------------- รูปตรวจ (วาดฝักด้วย)
def _geometry_vals(vals, _orig=pp.geometry_vals):
    polys, lines = _orig(vals)
    W = pp.pose_vals(vals)
    mouth, sd = sheath(W)
    for k in range(5):
        a, b = mouth + sd * SH_LEN * k / 5, mouth + sd * SH_LEN * (k + 1) / 5
        lines.append(((40, 40, 40), a, b, 5))
    return polys, lines


pp.geometry_vals = _geometry_vals


def tip_heights(clip, step=0.02):
    """ความสูงปลายดาบ (เทียบพื้น) ทุก step วิ — ต่ำกว่า -1 = ปลายจมดิน"""
    out = []
    t = 0.0
    while t <= float(clip["animation_length"]) + 1e-9:
        W = pp.pose(clip, t)
        M, O = W["bone"]
        piv = pp.RIG["bone"]["pivot"]
        tip = O + M @ (np.array([BL_C[0], BL_Y1, BL_C[2]]) - piv)
        out.append((round(t, 3), float(tip[1])))
        t += step
    return out


def previews(clips, out):
    paths = []
    for name, clip in clips.items():
        th = tip_heights(clip)
        sunk = [t for t, h in th if h < -1.0]
        print(f"  {name}: ปลายดาบต่ำสุด {min(h for _, h in th):.1f}" + (f"  จมดินช่วง {sunk[0]}-{sunk[-1]} ({len(sunk)} จุด)" if sunk else ""))
        L = float(clip["animation_length"])
        times = [round(i * 0.1, 2) for i in range(int(round(L / 0.1)) + 1)]
        p = out / f"{name}_strip.png"
        pp.render_strip(clip, times, str(p), f"{name} ({L:g}s, every 0.1s)", cols=8)
        paths.append(p)
    return paths


# ---------------------------------------------------------------- เขียนไฟล์
def blockbench_open_unsaved():
    try:
        import ctypes
        from ctypes import wintypes
        titles = []
        cb_t = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

        def cb(h, _l):
            if ctypes.windll.user32.IsWindowVisible(h):
                buf = ctypes.create_unicode_buffer(512)
                ctypes.windll.user32.GetWindowTextW(h, buf, 512)
                titles.append(buf.value)
            return True
        ctypes.windll.user32.EnumWindows(cb_t(cb), 0)
        return [t for t in titles if "Blockbench" in t and "ykatana-model" in t]
    except Exception:
        return []


def write_all(clips):
    import bb_anim
    import spear_sync as ss
    open_w = blockbench_open_unsaved()
    if any(t.startswith("●") for t in open_w):
        raise SystemExit("✘ Blockbench เปิด ykatana-model ค้างไว้แบบยังไม่เซฟ (●) — เซฟก่อน แล้วรันใหม่")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bk = TOOLS.parent / "_backup" / f"ykatana-skill_{stamp}"
    bk.mkdir(parents=True, exist_ok=True)
    for p in (SKILL_FILE, RIG_PATH):
        shutil.copy2(p, bk / p.name)
    print(f"สำรอง -> {bk}")
    text = SKILL_FILE.read_text(encoding="utf-8")
    for n, c in clips.items():
        text = ss.replace_clip_text(text, pp.CLIP + n, c)
    json.loads(jsonc.strip(text))
    SKILL_FILE.write_text(text, encoding="utf-8")
    rig = json.loads(RIG_PATH.read_text(encoding="utf-8"))
    groups = {g["name"]: g["uuid"] for g in rig.get("groups", []) if isinstance(g, dict)}
    missing = sorted({b for c in clips.values() for b in c["bones"] if b not in groups})
    if missing:
        raise SystemExit(f"✘ rig ไม่มี bone {missing}")
    anims = rig.setdefault("animations", [])
    for n, c in clips.items():
        full = pp.CLIP + n
        idx = next((i for i, a in enumerate(anims) if a["name"] == full), None)
        tpl = anims[idx] if idx is not None else anims[0]
        new = ssp.bb_animation(full, c, tpl, groups)
        new["path"] = tpl.get("path") if idx is not None else "RP/animations/Skill-EpicFight.animation.json"
        back = bb_anim.clip_from_bb(new)
        if ss.norm(back) != ss.norm(c):
            raise SystemExit(f"✘ {n}: แปลงลง rig แล้วอ่านกลับไม่ตรง")
        if idx is None:
            anims.append(new)
        else:
            anims[idx] = new
    RIG_PATH.write_text(json.dumps(rig, ensure_ascii=False), encoding="utf-8")
    print("เขียนแล้ว:", list(clips), "-> แพ็ก (Skill-EpicFight) + rig (ykatana-model.bbmodel)")
    if open_w:
        print("⚠ Blockbench เปิด ykatana-model อยู่ — ปิดแท็บนั้น (ไม่ต้องเซฟ) แล้วเปิดใหม่ ไม่งั้นเซฟทับท่าใหม่")


def main():
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else Path(".")
    only = [a for a in sys.argv[1:] if a.startswith("Skill-")]
    clips = {}
    if "--clip" in sys.argv:                  # เขียนคลิปที่สร้าง/ตรวจรูปไว้แล้ว (ไฟล์ .json) ตรง ๆ ไม่สร้างใหม่ — ผลตรงกับรูปตัวอย่างเป๊ะ
        if len(only) != 1:
            raise SystemExit("✘ --clip ต้องระบุชื่อท่า 1 ท่า เช่น Skill-YKatana-3 --clip ไฟล์.json")
        clips[only[0]] = json.loads(Path(sys.argv[sys.argv.index("--clip") + 1]).read_text(encoding="utf-8"))
        only = ["-"]
    for name, fn in SKILLS:
        if only and name not in only:
            continue
        t0 = time.time()
        clip, frames = fn()
        clips[name] = clip
        print(f"{name}: {len(frames)} คีย์ ยาว {clip['animation_length']} ({time.time() - t0:.0f} วิ)")
    for p in previews(clips, out):
        print("รูป:", p)
    if "--write" in sys.argv:
        write_all(clips)            # ใส่ชื่อท่า = เขียนเฉพาะท่านั้น (ท่าอื่นในแพ็ก/rig ไม่แตะ)
    return clips


if __name__ == "__main__":
    main()
