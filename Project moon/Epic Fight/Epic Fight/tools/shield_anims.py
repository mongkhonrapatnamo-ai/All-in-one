# -*- coding: utf-8 -*-
"""
shield_anims.py — ท่าโล่ Aegis (mb:aegis_shield) ของ Claude  (8 ต.ค. 2026)
  ผู้ใช้: "อัน 4 จะเป็นโล่ ซึ่งอันนี้ทำยากหน่อย แต่อนิเมชั่นก็ปกติเลย แค่กางโล่กันได้ ใช้โล่ตีได้ อะไรได้ อนิเมชั่นก็จัดมาให้หน่อย"
          + "โล่อยู่มือขวา แต่เวลาใส่มือซ้ายจะเป็นการเก็บโล่"
  ชุดท่า = ท่าเดิน/ตัว/ขาจากคาตานะ Yume (สำเนา) + แขนสองข้างของโล่เอง (IK: กำหนดตำแหน่ง/ทิศโล่ -> หามุมไหล่ ศอก ข้อมือ)
    ถือ (ท่าเดิน/ยืน/ย่อ/ว่าย/โดนตี): โล่ข้างตัวขวา หน้าโล่หันออกเฉียงหน้า ขอบล่างลอยจากพื้น / มือซ้ายกำหมัดข้างตัว
    Shield-Block / Shield-Block-End: ยกโล่บังหน้าตัว (เลเยอร์แขน mb_arm_layer — override แขน) / ลดกลับท่าถือ 0.25 วิ
    Normal-Attack-Shield-1..3 (+ End): 1 กระแทกตรง / 2 ปัดจากขวาไปซ้าย / 3 ยกเหนือหัวทุบลง (ความยาวเท่าคาตานะ Yume — ตารางเวลาเดิมใช้ได้)
    Skill-Shield-1..3: 1 ชูโล่ปฏิญาณ / 2 ทุบโล่ลงพื้น / 3 ตั้งโล่ชาร์จ 5 วิ แล้วดันระเบิด
  ทิศ (แกน Blockbench ของ pose_preview): ตัวละครหันไป -Z / +X = มือขวา / +Y ขึ้น
  โล่ในพิกัดไฟล์ (weapons5_models.hand_mesh): บนโล่ = +x / กว้าง = +y / หน้าโล่ = +z (ด้านนอกแขนตอนท่ายืนเปล่า) / ด้ามจับ = pivot + (0,0,2.2)
"""
import copy
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jsonc  # noqa: E402
import pose_preview as pp  # noqa: E402
import weapons5_models as wm  # noqa: E402

ARM_R = ("PRightArm1", "PRightArm2", "bone3", "bone")
ARM_L = ("PLeftArm1", "PLeftArm2", "bone2")
GRIP_BB = np.array([6.0, 14.0, 3.2])            # ด้ามจับ (กลางหลังโล่) ในแกน Blockbench
UP_L = np.array([-1.0, 0.0, 0.0])               # บนโล่ (ไฟล์ +x -> Blockbench -x)
FACE_L = np.array([0.0, 0.0, 1.0])              # หน้าโล่ (ไฟล์ +z)
LEFT_GUARD = {"PLeftArm1": [-25, 8, -12], "PLeftArm2": [-55, 0, 0], "bone2": [0, 0, 0]}   # มือซ้ายกำหมัดหน้าท้อง


def _rig():
    pp.pose_vals({})
    g = jsonc.load(str(wm.MODELS / "mb_player_scythe.geo.json"))["minecraft:geometry"][0]
    for b in g["bones"]:
        if b["name"] in ("bone3", "bone", "bone2"):
            px, py, pz = b["pivot"]
            r = b.get("rotation", [0, 0, 0])
            pp.RIG.setdefault(b["name"], {"cubes": []}).update(
                {"parent": b["parent"], "pivot": np.array([-px, py, pz], float), "rot": [-r[0], -r[1], r[2]]})


def shield_frame(vals):
    """ท่า (ค่า Bedrock ของ bone) -> (ด้ามจับ, บนโล่, หน้าโล่) ในโลก"""
    W = pp.pose_vals(vals, need=["bone"])
    M, O = W["bone"]
    piv = pp.RIG["bone"]["pivot"]
    return O + M @ (GRIP_BB - piv), M @ UP_L, M @ FACE_L


def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def solve(target, up, face, base=None, start=None, elbow=(-110, -6), prev=None):
    """IK แขนขวา: ด้ามจับไปที่ target / บนโล่ชี้ up / หน้าโล่ชี้ face -> ค่า rotation ของ PRightArm1/2 + bone3"""
    from scipy.optimize import minimize
    base = dict(base or {})
    up, face = _unit(up), _unit(face)
    target = np.asarray(target, float)

    def vals_of(x):
        v = dict(base)
        v["PRightArm1"] = ([x[0], x[1], x[2]], [0, 0, 0])
        v["PRightArm2"] = ([x[3], 0, 0], [0, 0, 0])
        v["bone3"] = ([x[4], x[5], x[6]], [0, 0, 0])
        v["bone"] = ([0, 0, 0], [0, 0, 0])
        return v

    def cost(x):
        g, u, f = shield_frame(vals_of(x))
        c = np.sum((g - target) ** 2) + 250 * (1 - u @ up) + 250 * (1 - f @ face)
        c += 0.0004 * (x[0] ** 2 + x[1] ** 2 + x[2] ** 2) + 0.002 * (x[4] ** 2 + x[5] ** 2 + x[6] ** 2)
        if prev is not None:                 # ต่อเนื่องจากท่าก่อนหน้า (กันมุม Euler กระโดด -> แขนเหวี่ยงอ้อมตอน interpolate)
            c += 0.0015 * float(np.sum((np.asarray(x) - prev) ** 2))
        lo, hi = elbow
        c += 0.05 * (max(0, lo - x[3]) ** 2 + max(0, x[3] - hi) ** 2)
        for i in (4, 5, 6):                  # ข้อมือ ±75
            c += 0.05 * max(0, abs(x[i]) - 75) ** 2
        return c
    starts = [start] if start is not None else []
    starts += [list(prev)] if prev is not None else []
    starts += [[-60, 0, 0, -30, 0, 0, 0], [-80, -30, 20, -40, 0, 60, 0], [-40, 30, -30, -60, 0, -60, 0],
               [-100, 0, 40, -20, 30, 0, 60], [-20, 20, 60, -50, -40, 30, 0], [0, 0, 0, -10, 0, 0, 0]]
    best = None
    for s in starts:
        r = minimize(cost, np.array(s, float), method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-3, "fatol": 1e-6})
        r = minimize(cost, r.x, method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-4, "fatol": 1e-8})
        if best is None or r.fun < best.fun:
            best = r
    x = best.x
    g, u, f = shield_frame(vals_of(x))
    err = (float(np.linalg.norm(g - target)), float(np.degrees(np.arccos(np.clip(u @ up, -1, 1)))),
           float(np.degrees(np.arccos(np.clip(f @ face, -1, 1)))))
    keys = {"PRightArm1": [round(x[0], 3), round(x[1], 3), round(x[2], 3)], "PRightArm2": [round(x[3], 3), 0, 0],
            "bone3": [round(x[4], 3), round(x[5], 3), round(x[6], 3)], "bone": [0, 0, 0]}
    return keys, err, list(x)


# ── ท่าหลัก (ตำแหน่งด้ามจับ / บน / หน้าโล่) ──
POSES = {
    # ทุกเป้าเทียบลำตัว (แขนเป็นลูกของ PBody2 -> ตัวเอน/บิดตามคลิปเท่าไรโล่ก็อยู่ที่เดิมเทียบลำตัว)
    # ไหล่ขวา (5, 22, 0) แขนเอื้อมด้ามจับได้ ~8.5 px -> เป้าทุกตัวอยู่ในระยะนั้น
    # ถือข้างตัว: ด้ามข้างสะโพกขวา หน้าโล่หันออกเฉียงหน้า ขอบล่างลอยพ้นพื้นนิดหน่อย
    "carry": ([8.5, 18.5, -3.0], [0, 1, 0.05], [1, 0, -0.55]),
    # ยกโล่บังหน้าตัว (ขอบบนเหนือหัว ขอบล่างถึงเข่า)
    "block": ([3.5, 18.5, -7.0], [0, 1, 0.08], [0.1, 0, -1]),
    # ไม้ 1: ง้าง (ดึงกลับ) -> กระแทกตรง
    "bash1_wind": ([7.0, 17.5, -2.0], [0, 1, 0.1], [0.5, 0, -1]),
    "bash1_hit": ([3.0, 19.5, -7.5], [0, 1, -0.05], [0, 0, -1]),
    # ไม้ 2: ปัดจากขวา (ง้างขวาหลัง) -> ซ้าย
    "bash2_wind": ([11.0, 18.5, 1.0], [0, 1, 0], [1, 0, 0.2]),
    "bash2_mid": ([3.5, 18.5, -7.0], [0, 1, 0], [0.3, 0, -1]),
    "bash2_hit": ([-1.0, 20.0, -5.0], [0, 1, 0], [-0.9, 0, -0.6]),
    # ไม้ 3: ยกเหนือหัว -> ทุบลงหน้าตัว
    "bash3_up": ([4.0, 29.0, -4.0], [0, 0.3, 1], [0, 1, -0.3]),
    "bash3_hit": ([3.0, 16.0, -5.5], [0, 0.6, -0.8], [0, -0.8, -0.6]),
    # สกิล: ชูโล่ (หน้าโล่หันฟ้า) / ทุบพื้น / ตั้งโล่ชาร์จ
    "raise": ([4.0, 30.0, -2.0], [0, 0.25, -1], [0, 1, 0.2]),
    "slam_up": ([4.0, 29.0, -4.0], [0, 0.4, 1], [0, 1, -0.4]),
    "slam": ([3.0, 16.0, -5.5], [0, 0.2, -1], [0, -1, -0.2]),
    "charge": ([3.5, 17.5, -6.5], [0, 1, 0.1], [0.05, 0, -1]),
    "burst": ([3.0, 19.5, -7.5], [0, 1, 0], [0, 0, -1]),
}
_SOLVED = {}
_CHAIN = {}
REST_X = [-25.0, -10.0, 15.0, -15.0, 0.0, 10.0, -10.0]     # ท่าถือเริ่มต้น (ไว้เป็นจุดตั้งต้นของ "carry")


def pose(name, prev=None):
    """ท่าโล่ชื่อ name -> (keys, คลาด, x) / prev = x ของท่าก่อนหน้าในลำดับ (แก้ต่อเนื่อง)"""
    key = (name, None if prev is None else tuple(np.round(prev, 3)))
    if key not in _SOLVED:
        _rig()
        t, u, f = POSES[name]
        keys, err, x = solve(t, u, f, prev=None if prev is None else np.asarray(prev, float),
                             start=REST_X if prev is None else None)
        _SOLVED[key] = (keys, err, x)
    return _SOLVED[key]


def chain(names):
    """ลำดับท่า -> [(keys, err)] แก้ต่อกันทีละท่า (เริ่มจาก carry แบบไม่มีท่าก่อนหน้า)"""
    key = tuple(names)
    if key not in _CHAIN:
        out, prev = [], None
        for n in names:
            keys, err, x = pose(n, prev)
            out.append((keys, err))
            prev = x
        _CHAIN[key] = out
    return _CHAIN[key]


def report():
    out = []
    seqs = [["carry", "block"], ["carry", "bash1_wind", "bash1_hit"], ["carry", "bash2_wind", "bash2_mid", "bash2_hit"],
            ["carry", "bash3_up", "bash3_hit"], ["carry", "raise"], ["carry", "slam_up", "slam"], ["carry", "charge", "burst"]]
    for s in seqs:
        for n, (keys, (dp, du, df)) in zip(s, chain(s)):
            out.append(f"{'>'.join(s)[:34]:34} {n:11} คลาด ด้าม {dp:5.2f} px / บน {du:5.1f}° / หน้า {df:5.1f}°  "
                       + str({k: [round(float(x), 1) for x in v] for k, v in keys.items()}))
    return out


# ── สร้างคลิป ──

def _ch(keys_by_time, bone):
    return {f"{round(t, 4):g}": [round(float(x), 3) for x in k[bone]] for t, k in keys_by_time}


def arm_track(seq):
    """seq = [(เวลา, ชื่อท่า)] -> {bone: {"rotation": {...}}} แขนขวา (แก้ IK ต่อเนื่องตามลำดับ) + มือซ้ายกำหมัด"""
    names = [p for _t, p in seq]
    solved = chain(names)
    kt = [(t, keys) for (t, _p), (keys, _e) in zip(seq, solved)]
    bones = {b: {"rotation": _ch(kt, b), "position": [0, 0, 0]} for b in ARM_R}
    for b, r in LEFT_GUARD.items():
        bones[b] = {"rotation": list(r), "position": [0, 0, 0]}
    return bones


def with_arms(clip, seq, length=None):
    """คลิปตัว/ขา (สำเนาคาตานะ Yume) + แขนของโล่ (แทนคีย์แขนทั้งหมด)"""
    c = copy.deepcopy(clip)
    bones = c.setdefault("bones", {})
    for b in ARM_R + ARM_L:
        bones.pop(b, None)
    bones.update(arm_track(seq))
    if length is not None:
        c["animation_length"] = length
    return c


def block_clips():
    """ยกโล่ (เลเยอร์แขน override): แขน + จัดลำตัวหันตรง (ท่ายืนของคาตานะ Yume หมุนตัว 35° — ไม่จัด = โล่หันเฉียงตามตัว)"""
    body = {"PRoot": {"rotation": {"0": [0, 0, 0], "0.2": [0, 0, 0]}},
            "PBody1": {"rotation": {"0": [-4, 0, 0], "0.2": [6, 0, 0]}},
            "PHead": {"rotation": {"0": [0, 0, 0], "0.2": [-6, 0, 0]}}}
    blk = {"loop": "hold_on_last_frame", "override_previous_animation": True, "animation_length": 0.2,
           "bones": dict(arm_track([(0.0, "carry"), (0.2, "block")]), **body)}
    body_end = {"PRoot": {"rotation": {"0": [0, 0, 0], "0.25": [0, 0, 0]}},
                "PBody1": {"rotation": {"0": [6, 0, 0], "0.25": [-4, 0, 0]}},
                "PHead": {"rotation": {"0": [-6, 0, 0], "0.25": [0, 0, 0]}}}
    end = {"loop": "hold_on_last_frame", "override_previous_animation": True, "animation_length": 0.25,
           "bones": dict(arm_track([(0.0, "block"), (0.25, "carry")]), **body_end)}
    return {"Shield-Block": blk, "Shield-Block-End": end}


# ── การเคลื่อนตัวของท่าตี/สกิลโล่ (ของตัวเอง — ท่าฟันของคาตานะบิดตัวแรง โล่เลยพลิกแบน) ──
#   (เวลา, ท่าแขน, ตัว) ตัว = (หัน yaw, เอนหน้า lean, บิดอก twist, ย่อ crouch px, พุ่งหน้า fwd px)
N = (8, 0, 0, 0, 0)          # ยืนตั้งโล่ปกติ (หันขวานิดหน่อยให้โล่อยู่หน้า)


def attack_plan(name, L):
    if name == "Normal-Attack-Shield-1":           # กระแทกตรง
        return [(0.0, "carry", N), (L * 0.35, "bash1_wind", (14, -6, 18, -0.5, -0.5)),
                (L * 0.7, "bash1_hit", (2, 16, -12, -1.0, 2.0)), (L, "bash1_hit", (2, 16, -12, -1.0, 2.0))]
    if name == "Normal-Attack-Shield-2":           # ปัดจากขวาไปซ้าย
        return [(0.0, "carry", N), (L * 0.3, "bash2_wind", (18, 2, 32, -0.5, 0.0)),
                (L * 0.55, "bash2_mid", (6, 8, 0, -1.0, 1.0)), (L * 0.75, "bash2_hit", (-8, 10, -34, -1.0, 1.5)),
                (L, "bash2_hit", (-8, 10, -34, -1.0, 1.5))]
    if name == "Normal-Attack-Shield-3":           # ยกเหนือหัว ทุบลง
        return [(0.0, "carry", N), (L * 0.45, "bash3_up", (8, -14, 4, 0.0, -0.5)),
                (L * 0.75, "bash3_hit", (6, 26, -4, -2.5, 2.0)), (L, "bash3_hit", (6, 26, -4, -2.5, 2.0))]
    if name.startswith("Normal-Attack-Shield-End-"):
        last = attack_plan("Normal-Attack-Shield-" + name[-1], 1.0)[-1]
        return [(0.0, last[1], last[2]), (min(0.45, L * 0.6), "carry", N), (L, "carry", N)]
    return None


def skill_plan(i, L):
    if i == 1:       # ชูโล่ปฏิญาณ
        return [(0.0, "carry", N), (0.4, "raise", (4, -10, 0, 0.0, 0.0)), (1.6, "raise", (4, -12, 0, 0.0, 0.0)), (L, "carry", N)]
    if i == 2:       # ทุบโล่ลงพื้น
        return [(0.0, "carry", N), (0.45, "slam_up", (6, -12, 4, 0.0, 0.0)), (0.65, "slam", (4, 30, -4, -3.0, 1.5)),
                (1.5, "slam", (4, 30, -4, -3.0, 1.5)), (L, "carry", N)]
    return [(0.0, "carry", N), (0.4, "charge", (4, 12, 0, -1.5, 0.0)), (4.9, "charge", (4, 14, 0, -2.0, 0.0)),      # ตั้งโล่ชาร์จ 5 วิ
            (5.05, "burst", (2, 18, -6, -1.0, 2.0)), (5.4, "burst", (2, 18, -6, -1.0, 2.0)), (L, "carry", N)]


def plan_clip(plan, length, legs_from, loop=False):
    """แผน (เวลา, ท่าแขน, ตัว) -> คลิป: ตัว/หัวของโล่เอง + ขาจากท่ายืนของคาตานะ Yume (คงที่) + แขน IK"""
    bones = {}
    for b in ("PRightLeg1", "PRightLeg2", "PLeftLeg1", "PLeftLeg2"):
        if b in (legs_from.get("bones") or {}):
            ch = legs_from["bones"][b]
            rot = ch.get("rotation")
            r0 = pp.sample(rot, 0.0)
            bones[b] = {"rotation": [round(x, 3) for x in r0], "position": [0, 0, 0]}
    T = lambda t: f"{round(t, 4):g}"   # noqa: E731
    bones["PRoot"] = {"rotation": {T(t): [0, b[0], 0] for t, _a, b in plan},
                      "position": {T(t): [0, b[3], -b[4]] for t, _a, b in plan}}
    bones["PBody1"] = {"rotation": {T(t): [b[1], b[2], 0] for t, _a, b in plan}, "position": [0, 0, 0]}
    bones["PBody2"] = {"rotation": [0, 0, 0], "position": [0, 0, 0]}
    bones["PHead"] = {"rotation": {T(t): [round(-b[1] * 0.6, 3), round(-(b[0] + b[2]) * 0.8, 3), 0] for t, _a, b in plan},
                      "position": [0, 0, 0]}
    bones.update(arm_track([(t, a) for t, a, _b in plan]))
    c = {"loop": loop, "animation_length": round(length, 4), "bones": bones} if loop else \
        {"animation_length": round(length, 4), "bones": bones}
    return c


def shield_clip(name, yk_clip, length, stand_clip=None):
    """ชื่อคลิปโล่ + คลิปคาตานะ Yume ที่คู่กัน -> คลิปโล่
    ท่าตี = ตัว/แขนของโล่เองทั้งหมด (ขาจากท่ายืน) / ท่าเดิน-ยืน-ย่อ-ว่าย = ตัว/ขาของคาตานะ Yume + แขนถือโล่"""
    plan = attack_plan(name, length)
    if plan is not None:
        return plan_clip(plan, length, stand_clip or yk_clip)
    return with_arms(yk_clip, [(0.0, "carry"), (max(length, 0.05), "carry")])


def skill_clip(i, length, stand_clip):
    return plan_clip(skill_plan(i, length), length, stand_clip)


def skill_seq(i, length):
    """(ใช้ตอนสร้างครั้งแรกใน build_weapons5 — แขนอย่างเดียว) ลำดับท่าแขนของสกิล i"""
    return [(t, a) for t, a, _b in skill_plan(i, length)]


def regenerate():
    """เขียนท่าตี/เก็บท่า/สกิล/ยกโล่ของโล่ใหม่ทั้งชุด (สำรองก่อน) — ใช้ตอนปรับท่าใน shield_anims.py
    ⚠ ทับท่าที่ผู้ใช้แก้ใน rig/แพ็กแล้ว (ถ้ามี) — ดูวันที่ไฟล์ก่อน"""
    import shutil
    import time
    import bbjson
    import spear_sync as ss
    A = wm.PACK / "RP" / "animations"
    CL = "animation.player_Epic_Fight."
    bk = wm.WORK / "_backup" / f"shield-anims_{time.strftime('%Y%m%d-%H%M%S')}"
    bk.mkdir(parents=True, exist_ok=True)
    files = {"move": A / "Shield-Move-EpicFight.animation.json", "attack": A / "Shield-Attack-EpicFight.animation.json",
             "skill": A / "Skill-EpicFight.animation.json"}
    for p in files.values():
        shutil.copy2(p, bk / p.name)
    yk_stand = jsonc.load(str(A / "YKatana-Move-EpicFight.animation.json"))["animations"][CL + "Stand-YKatana"]
    mv = jsonc.load(str(files["move"]))
    for n, c in block_clips().items():
        mv["animations"][CL + n] = c
    bbjson.dump_file(files["move"], mv)
    at = jsonc.load(str(files["attack"]))
    for k in list(at["animations"]):
        n = k.replace(CL, "")
        L = float(at["animations"][k].get("animation_length") or 0.4)
        at["animations"][k] = shield_clip(n, at["animations"][k], L, yk_stand)
    bbjson.dump_file(files["attack"], at)
    text = files["skill"].read_text(encoding="utf-8")
    lens = {1: 2.0, 2: 2.0, 3: 5.5}
    for i, L in lens.items():
        text = ss.replace_clip_text(text, CL + f"Skill-Shield-{i}", skill_clip(i, L, yk_stand))
    files["skill"].write_text(text, encoding="utf-8")
    import json
    json.loads(text)
    return bk


def preview(path, clips):
    """ฟิล์มสตริปท่าโล่ (ตัวคนกล่อง + เมชโล่จริง) — ไว้ตรวจ"""
    from PIL import Image, ImageDraw
    import weapons5_preview as wp
    _rig()
    hand, _ = wm.hand_mesh("shield")
    rows = []
    for name, clip in clips:
        L = float(clip.get("animation_length") or pp.key_times(clip)[-1] or 0.2)
        times = [round(L * k / 5, 3) for k in range(6)]
        cw, ch = 220, 300
        img = Image.new("RGB", (cw * len(times), ch + 22), (246, 246, 240))
        d = ImageDraw.Draw(img)
        d.text((6, 4), name, fill=(0, 0, 0))
        for j, t in enumerate(times):
            vals = pp.clip_values(clip, t)
            body, _l = pp.geometry_vals(vals)
            tris = wp.weapon_tris(hand, "bone", vals)
            box = (j * cw, 22, (j + 1) * cw, 22 + ch)
            d.rectangle(box, outline=(200, 200, 200))
            d.text((box[0] + 4, box[1] + 3), f"{t:.2f}", fill=(60, 60, 60))
            wp.draw(img, box, body, tris, pp.cam_view(35, 18), 2.9)
        rows.append(img)
    W = max(r.width for r in rows)
    out = Image.new("RGB", (W, sum(r.height for r in rows)), (255, 255, 255))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height
    out.save(path)
    return path


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for line in report():
        print(line)
