# -*- coding: utf-8 -*-
"""
bow_moves.py — ธนู: ท่าเคลื่อนไหว + สกิลแบบ "ปาว ๆ"  (19 ต.ค. 2026 — ต่อจาก tools/bow_anims.py)
  ผู้ใช้: "ทำอันนี้ การเคลื่อนไหวให้หน่อย ส่วนตีธรรมดา ก็เอาตีของที่เป็นตีแบบไม่มีของที่มือ กับสกิลปาว ๆ ให้หน่อย อนิเมชั่นนะของธนู"

  ตีธรรมดา = ท่าต่อยมือเปล่าของระบบ: ธนูนับเป็น "มือเปล่า" (v.mb_global ไม่นับธนู -> ท่าตี / เวลาตี / โดนตี = ชุด _n) — tools/build_bow.py
  ท่าเคลื่อนไหว = สำเนาชุดมือเปล่า (_n) ทุกท่า (ยืน / เดิน / วิ่ง / ย่อ / กระโดด / ว่าย + ท่าเริ่ม-จบ):
    ขา / ลำตัว / หัว / แขนซ้าย / เวลาคีย์ = ของเดิมทุกตัว — เปลี่ยนแค่แขนขวาให้ถือธนู:
      ไหล่ = CARRY_R1 + (ค่าเดิม - ท่ายืนเดิม) x CARRY_K (แกว่งน้อยลงครึ่งหนึ่ง) / ศอก = CARRY_R2 + ส่วนต่าง x CARRY_K
      แขนยื่นหน้า ~25° -> ธนูเฉียง ปีกบนชี้หน้า-ขึ้น (ทิศธนูตามมือ ไม่คีย์ bow_grip = ไม่กระตุกตอนสลับไปท่าตี/โดนตีมือเปล่า)
    ว่ายน้ำ = แขนเดิม (เหนือหัว)
  สกิล 1 ธนูระเบิด: ย่อรวบแรง 0.15 -> กระโดดลอยง้างเงย 0.35 -> ปล่อย 0.45 (แขนดีดขึ้น ตัวเอนหลัง ยังลอย) -> ลงย่อรับแรง 0.65 -> ยืน 0.85
  สกิล 2 ธนูสายฟ้า: ไถลคุกเข่า คันธนูนอนแนวราบ 0.2 -> ง้างสุด 0.4 -> ปล่อย 0.45 (ไถลถอยหลัง แขนดีด) -> ยืน 0.85
  เวลาปล่อยลูก 0.45 = CFG.s1.at / s2.at ใน BP/scripts/bow.js
"""
import copy

import jsonc
import pose_preview as pp
import weapons5_anims as wa
from bow_anims import (CLIP, LEGS, RP, _with, aim_pose, all_clips, arrow_scale, base_vals, bow_rest, clip)

CARRY_R1 = [-25.0, 0.0, 14.0]
CARRY_R2 = -28.0
CARRY_K = 0.5
CARRY_K_RUN = 0.2                  # วิ่ง: แขนแกว่งกว้าง -> แกว่งน้อยลงอีก (ไม่งั้นปีกล่างจิ้มพื้น)
REF_R1 = [12.5, 0.0, 7.5]          # แขนขวาท่ายืนมือเปล่า (Stand-Normal)
REF_R2 = -20.0
NO_CARRY = ("swim-",)               # คลิปที่คงแขนเดิม
MOVE_FILE = RP / "animations" / "Bow-Move-EpicFight.animation.json"


# (21 ต.ค. 18:00) ผู้ใช้: "ของธนู ทำท่าเดินให้หน่อย ใช้เดินปกติเลย แล้วก็เอาที่เป็น start end ออก" -> ถือธนูเดิน = ท่าเดินมือเปล่า (ไม่มีคู่ _bw)
#   (เช็กแล้ว: ธนูไม่ชนขา/ตัว/พื้นตลอดท่าเดินปกติ — check_move)
#   -> (21 ต.ค. 18:15) ผู้ใช้: "ไม่ใช่ท่าเดินถือธนู แต่เป็นตอนง้างธนูแล้วเดิน" = คืน Walk-Bow ชุดเดิม (ว่าง = ทุกช่องมีคู่ _bw เหมือนเดิม)
#      ง้างแล้วเดิน = patch_bow_aim ข้อ 6 (Bow-Aim-Walk-Bob) / ใส่ชื่อ alias _n ตรงนี้ = ถือธนูช่องนั้นใช้ท่ามือเปล่า
NORMAL_FOR_BOW = ()


def move_aliases():
    """alias ท่าเคลื่อนไหวมือเปล่า (_n) ที่ธนูมีคู่ _bw -> [(alias _n, คลิป _n, ชื่อคลิปธนู)] (ท่าโดนตีใช้ของมือเปล่า)"""
    ent = jsonc.load(str(RP / "entity/player.entity.json"))["minecraft:client_entity"]["description"]["animations"]
    out = []
    for a, clipname in ent.items():
        if not a.endswith("_n") or a.startswith("mb.hurt_") or a in NORMAL_FOR_BOW:
            continue
        n = clipname.replace(CLIP, "")
        if not n.endswith("-Normal"):
            raise SystemExit(f"✘ alias {a} -> {n}: ไม่ใช่คลิปชุด Normal")
        out.append((a, n, n[: -len("Normal")] + "Bow"))
    return out


def _carry_vec(v, ref, base, k):
    return [round(base[i] + (float(v[i]) - ref[i]) * k, 4) + 0.0 for i in range(3)]


def bowify(c, name):
    """คลิปมือเปล่า -> คลิปธนู: แขนขวาถือธนู (ตัด bone อาวุธของชุดอื่นออก)"""
    out = copy.deepcopy(c)
    bones = out.get("bones", {})
    # (21 ต.ค. 19:15) + "head": rig ธนูไม่มี bone head (หัว = PHead) แต่ในเกม head อยู่ใต้ PHead -> คีย์ head ของชุดมือเปล่า
    #   (Run-Normal -50°) ติดมาแล้วผู้ใช้มองไม่เห็นใน Blockbench = หัวเงยเกินตอนวิ่ง/วิ่งง้าง (ผู้ใช้: "หัวมันไม่ตรงที่ทำ หันขึ้นเยอะมาก")
    for b in ("bone", "bone2", "bone3", "head"):
        bones.pop(b, None)
    if name.startswith(NO_CARRY):
        return out
    k = CARRY_K_RUN if "Run" in name else CARRY_K
    for b, ref, base, default in (("PRightArm1", REF_R1, CARRY_R1, [0, 0, 0]),
                                  ("PRightArm2", [REF_R2, 0, 0], [CARRY_R2, 0, 0], [0, 0, 0])):
        ch = bones.setdefault(b, {})
        rot = ch.get("rotation", default)
        if isinstance(rot, dict):
            new = {}
            for t, v in rot.items():
                if isinstance(v, dict):
                    new[t] = {kk: (_carry_vec(vv, ref, base, k) if isinstance(vv, list) else vv) for kk, vv in v.items()}
                else:
                    new[t] = _carry_vec(v, ref, base, k)
            ch["rotation"] = new
        else:
            ch["rotation"] = _carry_vec(rot, ref, base, k)
    return out


def movement_set():
    clips = all_clips()
    return {bow: bowify(clips[n], bow) for _a, n, bow in move_aliases()}


def stand_bow_vals():
    """ท่ายืนถือธนู (Stand-Bow วิ 0) — ท่าเริ่ม/จบของสกิล"""
    c = bowify(all_clips()["Stand-Normal"], "Stand-Bow")
    vals = {b: (list(r), list(p)) for b, (r, p) in pp.clip_values(c, 0.0).items()}
    return bow_rest(_with(base_vals(), vals, wa.BODY_BONES))


def check_move(rig, clips, log=print, fps=20):
    """ท่าเคลื่อนไหว: ธนูชนขา/ตัว/หัว/พื้นไหม (ทุกเฟรม) -> จำนวนท่าที่มีเตือน"""
    bad = 0
    for n, c in clips.items():
        L = float(c.get("animation_length") or 0) or 1.0
        worst = {}
        for i in range(int(L * fps) + 1):
            t = min(L, i / fps)
            W = rig.fk(pp.clip_values(c, t))
            pts = rig.weapon_points(W)
            for bx in ("PRightLeg1", "PLeftLeg1", "PRightLeg2", "PLeftLeg2", "PBody1", "PBody2", "head"):
                d = wa.depth_in_box(rig, W, bx, pts, shrink=0.6)
                if d > 0.4 and d > worst.get(bx, (0, 0))[0]:
                    worst[bx] = (d, t)
            g = float(pts[:, 1].min())
            if g < -0.5 and g < worst.get("ground", (0, 0))[0]:
                worst["ground"] = (g, t)
        if worst:
            bad += 1
            log(f"  ⚠ {n}: " + ", ".join(f"{k} {v:.1f} @{t:.2f}" for k, (v, t) in worst.items()))
    return bad


# ═════════════════════════════ สกิลแบบ "ปาว ๆ" ═════════════════════════════

TUCK = {"PRightLeg1": [-50.0, 0.0, 6.0], "PRightLeg2": [75.0, 0.0, 0.0], "PLeftLeg1": [-25.0, 0.0, -6.0], "PLeftLeg2": [55.0, 0.0, 0.0]}
LAND = {"PRightLeg1": [15.0, 0.0, 0.0], "PRightLeg2": [67.5, 0.0, 0.0], "PLeftLeg1": [-62.5, 0.0, 0.0], "PLeftLeg2": [65.0, 0.0, 0.0]}
KNEEL = {"PRightLeg1": [-75.0, 0.0, 8.0], "PRightLeg2": [80.0, 0.0, 0.0], "PLeftLeg1": [20.0, -10.0, 0.0], "PLeftLeg2": [95.0, 0.0, 0.0]}
ANCHOR = (-1.2, 1.0, -4.2)          # มือซ้ายตอนง้างสุด เทียบคอ (เท่าท่า Bow-Aim)


def legs(root_pos, legs_rot, yaw=0.0):
    v = {"PRoot": ([0.0, yaw, 0.0], list(root_pos))}
    for b, r in legs_rot.items():
        v[b] = (list(r), [0.0, 0.0, 0.0])
    return v


def recoil(rig, P, raise_deg=14.0, lean=-8.0, back=(0.0, 0.6, 2.2), root_add=None):
    """ปล่อยลูก: สายดีดกลับ + แขนธนูดีดขึ้น + ตัวเอนหลัง + มือซ้ายเปิดถอยหลัง"""
    v = bow_rest(P)
    r1 = list(v["PRightArm1"][0])
    r1[0] -= raise_deg
    v["PRightArm1"] = (r1, list(v["PRightArm1"][1]))
    b1 = list(v["PBody1"][0])
    b1[0] += lean
    v["PBody1"] = (b1, list(v["PBody1"][1]))
    if root_add:
        r, p = v["PRoot"]
        v["PRoot"] = (list(r), [p[i] + root_add[i] for i in range(3)])
    W = rig.fk(v)
    H = rig.point(W, "PLeftArm2", wa.HAND_L) + rig.torso(W, d=back)
    prev = list(P["PLeftArm1"][0]) + [P["PLeftArm2"][0][0]]          # แก้ต่อจากแขนท่าก่อน (ไม่สลับทรงแขน)
    v, _e, _x = wa.solve_left(rig, v, H, prev=prev)
    return v


def design_skills(rig, log=print, prev=None):
    bow = [b for b in rig.bow_bones if b != "bow_grip"]
    full = wa.BODY_BONES + ["bow_grip"] + bow
    stand = stand_bow_vals()
    out = {}
    # ---- สกิล 1: ย่อ -> กระโดดลอยง้างเงย -> ปล่อย (ดีด) -> ลงย่อ -> ยืน ----
    A1, r, x = aim_pose(rig, draw=0.0, base=legs([0, -3.0, 0], LAND, yaw=10), prev=prev, twist=(-45, -12), A=ANCHOR,
                        f=(0, -0.1, -1.0), up=(0.12, 1, 0))
    log(f"  สกิล 1 ย่อรวบแรง {r}")
    B1, r, x = aim_pose(rig, draw=1.0, base=legs([0, 3.5, 0.5], TUCK), prev=x, twist=(-60, -25), A=ANCHOR,
                        f=(0, 0.3, -0.95), up=(0.12, 1, 0))
    log(f"  สกิล 1 ลอยง้าง {r}")
    C1 = recoil(rig, B1, raise_deg=18, lean=-10, root_add=(0, 0.6, 0.6))
    D1 = _with(stand, legs([0, -2.5, 0.8], LAND, yaw=10), ["PRoot"] + list(LEGS))
    b1 = list(D1["PBody1"][0])
    b1[0] += 10
    D1["PBody1"] = (b1, list(D1["PBody1"][1]))
    out["Skill-Bow-1"] = clip(rig, [(0.0, stand), (0.15, A1), (0.35, B1), (0.45, C1), (0.65, D1), (0.85, stand)], 0.85, full,
                              extra=arrow_scale(0.12, 0.45))
    # ---- สกิล 2: ไถลคุกเข่า คันธนูนอน -> ง้างสุด -> ปล่อย (ไถลถอย) -> ยืน ----
    kneel = legs([0, -4.5, -0.5], KNEEL, yaw=-15)
    A2, r, x = aim_pose(rig, draw=0.35, base=kneel, prev=prev, twist=(-50, -20), A=ANCHOR, f=(0, 0, -1), up=(1.0, 0.3, 0))
    log(f"  สกิล 2 คุกเข่า {r}")
    B2, r, x = aim_pose(rig, draw=1.0, base=kneel, prev=x, twist=(-55, -15), A=ANCHOR, f=(0, 0, -1), up=(1.0, 0.3, 0))
    log(f"  สกิล 2 ง้างสุด {r}")
    C2 = recoil(rig, B2, raise_deg=12, lean=-6, root_add=(0, 0.3, 2.0))
    out["Skill-Bow-2"] = clip(rig, [(0.0, stand), (0.2, A2), (0.4, B2), (0.45, C2), (0.85, stand)], 0.85, full,
                              extra=arrow_scale(0.1, 0.45))
    return out
