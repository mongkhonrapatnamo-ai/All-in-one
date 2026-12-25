# -*- coding: utf-8 -*-
r"""
face_follow.py — ตีแล้วตัวหันตรงไปทางกล้อง (ทุกอาวุธ) + ง้างหอก Lance ตัวหันตามจุดที่เล็ง (แบบธนู)  (24 ต.ค. 2026)
  ผู้ใช้: "ถ้าทำธนูให้ง้างตรงได้แล้ว งั้นทำพวกอาวุธอื่นได้ไหม ให้เวลาตีมันจะได้ตรง ๆ ส่วนหอก ตอนง้างก็ด้วย ให้หันหน้าตรง เหมือนธนูเลย"
  เดิม: ตัวผู้เล่นของเกมหันตามหัวช้า ๆ (หันเกินมุมหนึ่งหรือเดินถึงตาม) -> ตีตอนหันกล้องไปแล้ว = ฟันเฉียงไปทางที่ตัวยังหันอยู่ / มีแค่หัวที่หัน (mb.head_look)
  1) ตี: คลิป animation.mb.atk_face เล่นตลอดใน mb_root (บวกบนท่าทุกชั้น):
       PRoot หมุนรอบแกนตั้ง += q.target_y_rotation (มุมหัวเทียบตัว) x v.mb_face_w / head หักล้างเท่ากัน (ไม่งั้นหัวหันสองเท่า)
       v.mb_face_w (pre_animation) = 0 -> 1 ใน 0.1 วิ ตอนอยู่ในท่าตี (v.mb_in_attack = ท่าตี + ท่าเก็บท่าทุกไม้ ตั้งใน mb_player_body) / ออก 0.25 วิ
       ก้ม-เงยไม่ตาม (ฟันระดับเดิม) / สกิลไม่ตาม (สกิลมีทิศของตัวเอง)
  2) ง้างหอก Lance: คลิป animation.mb.ln_aim_look ต่อท้ายท่าแขน hold_ln (แบบ bow_aim_look.py ของธนู)
       PRoot += มุมหัวซ้าย-ขวา / PWaist ก้ม-เงยรอบแกนตั้งฉากทิศที่ตัวหัน (ท่ายืน/ลอย PRoot หอก +22.5 / เดิน วิ่ง ย่อ = 0) / head หักล้าง
       ค่อย ๆ เข้า 0.3 วิหลังเริ่มง้าง (v.mb_sh = ตอนเข้า hold_ln)
  แพ็กหลัก: player.entity.json (initialize + pre_animation + ชื่อย่อ) / mb_root.ac.json / mb_arm_layer.ac.json — รันซ้ำได้ (ข้ามถ้าทำแล้ว)
  python tools/face_follow.py [แพ็ก] [--dry]   แล้วตรวจ: node tools/live_sim.js / node tools/sim.js
"""
import json
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import jsonc  # noqa: E402
import packpaths as _pp  # noqa: E402

WORK = TOOLS.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
PACK = _pp.pack_path(Path(args[0])) if args else _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
RP = PACK / "RP"
FACE_IN, FACE_OUT = 0.1, 0.25          # วินาที: หันเข้าตอนเริ่มตี / คืนตอนจบท่า
LANCE_YAW = -22.5                      # ท่ายืน/ลอยถือหอก PRoot y +22.5 (Bedrock) = หมุนแกน Blockbench -22.5 (สูตรเดียวกับ bow_aim_look STAND_YAW)
RAMP = 0.3

TYF = "(q.target_y_rotation * v.mb_face_w)"
ATK = {"loop": True, "bones": {"PRoot": {"rotation": [0, TYF, 0]}, "head": {"rotation": [0, f"-{TYF}", 0]}}}
K = f"math.clamp((q.life_time - v.mb_sh) / {RAMP}, 0, 1)"
TX, TY = f"(q.target_x_rotation * {K})", f"(q.target_y_rotation * {K})"
A = f"((v.mb_walk || v.mb_run || v.mb_sneak) ? 0 : {LANCE_YAW})"
C, S = f"math.cos({A})", f"math.sin({A})"
LANCE = {"loop": True, "bones": {
    "PRoot": {"rotation": [0, TY, 0]},
    # หมุน -tx รอบแกน (cos a, 0, sin a) เป็นมุมออยเลอร์ (สูตรตรงของ bow_aim_look — a = 0: ก้มตรง ๆ ได้ [tx, 0, 0])
    "PWaist": {"rotation": [f"-math.atan2(-math.sin({TX}) * {C}, math.cos({TX}) + (1 - math.cos({TX})) * {S} * {S})",
                            f"math.asin((1 - math.cos({TX})) * {S} * {C})",
                            f"math.atan2(-math.sin({TX}) * {S}, math.cos({TX}) + (1 - math.cos({TX})) * {C} * {C})"]},
    "head": {"rotation": [f"-{TX}", f"-{TY}", 0]},
}}
HEAD = ("// สร้างโดย tools/face_follow.py — atk_face: ตีแล้วตัวหันตามกล้อง (mb_root) / ln_aim_look: ง้างหอก Lance ตัวหันตามจุดที่เล็ง (hold_ln)\n"
        "// แก้ท่าถือหอกแล้วถ้า PRoot ท่ายืนไม่ใช่ +22.5 ให้แก้ LANCE_YAW ในสคริปต์\n")
INIT_ANCHOR = '          "v.mb_swing_t = -100.0;",\n'
INIT_ADD = ('          "v.mb_face_from = 0.0;",\n          "v.mb_face_t = -100.0;",\n'
            '          "v.mb_face_prev = 0.0;",\n          "v.mb_face_w = 0.0;",\n')
PRE_ANCHOR = '          "v.mb_w_2 = v.mb_armed * (1.0 - v.mb_gw) * (1.0 - v.mb_ax) * (1.0 - v.mb_dg) * (1.0 - v.mb_blend);",\n'
PRE_ADD = ('          // (24 ต.ค.) ตีแล้วตัวหันตามกล้อง (animation.mb.atk_face — tools/face_follow.py): น้ำหนัก 0 -> 1 ตอนอยู่ในท่าตี/เก็บท่า\n'
           '          "v.mb_face_on = v.mb_in_attack;",\n'
           '          "v.mb_face_from = (v.mb_face_on != v.mb_face_prev) ? v.mb_face_w : v.mb_face_from;",\n'
           '          "v.mb_face_t = (v.mb_face_on != v.mb_face_prev) ? q.life_time : v.mb_face_t;",\n'
           '          "v.mb_face_prev = v.mb_face_on;",\n'
           f'          "v.mb_face_w = v.mb_face_from + ((v.mb_face_on ? 1.0 : 0.0) - v.mb_face_from) * math.clamp((q.life_time - v.mb_face_t) / (v.mb_face_on ? {FACE_IN} : {FACE_OUT}), 0.0, 1.0);",\n')
ALIAS_ANCHOR = '        "mb.bow_aim_look": "animation.mb.bow_aim_look",\n'
ALIAS_ADD = '        "mb.atk_face": "animation.mb.atk_face",\n        "mb.ln_aim_look": "animation.mb.ln_aim_look",\n'
ROOT_OLD = ('            {\n              "c.mb_fx": "!v.is_paperdoll"\n            },\n')
ROOT_NEW = ROOT_OLD + ('            {\n              "mb.atk_face": "!v.is_first_person && !v.is_paperdoll"\n            },\n')
ARM_OLD = '"animations": [ { "mb.lance_hold_arm": "1.0" } ],'
ARM_NEW = '"animations": [ { "mb.lance_hold_arm": "1.0" }, { "mb.ln_aim_look": "1.0" } ],'


def main():
    bk = WORK / "_backup" / f"face_follow_{time.strftime('%Y%m%d-%H%M%S')}"
    done = []

    def patch(p, reps, mark):
        raw = p.read_bytes().decode("utf-8")
        nl = "\r\n" if "\r\n" in raw else "\n"
        t = raw.replace("\r\n", "\n")
        if mark in t:
            return
        for old, new in reps:
            if t.count(old) != 1:
                raise SystemExit(f"✘ {p.name}: «{old.strip()[:60]}» เจอ {t.count(old)}")
            t = t.replace(old, new)
        if "--dry" in sys.argv:
            done.append(p.name + " (dry)")
            return
        dst = bk / p.resolve().relative_to(WORK) if str(p.resolve()).startswith(str(WORK)) else bk / p.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)
        p.write_bytes(t.replace("\n", nl).encode("utf-8"))
        jsonc.load(str(p))
        done.append(p.name)
    # 1) คลิป
    ap = RP / "animations/mb_face_follow.animation.json"
    text = HEAD + json.dumps({"format_version": "1.8.0", "animations": {"animation.mb.atk_face": ATK, "animation.mb.ln_aim_look": LANCE}},
                             ensure_ascii=False, indent="\t") + "\n"
    if not ap.exists() or ap.read_bytes() != text.encode("utf-8"):
        if "--dry" not in sys.argv:
            if ap.exists():
                dst = bk / ap.resolve().relative_to(WORK)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ap, dst)
            ap.parent.mkdir(parents=True, exist_ok=True)
            ap.write_bytes(text.encode("utf-8"))
            jsonc.load(str(ap))
        done.append(ap.name)
    # 2) player.entity.json / 3) mb_root / 4) hold_ln
    patch(RP / "entity/player.entity.json", [(INIT_ANCHOR, INIT_ANCHOR + INIT_ADD), (PRE_ANCHOR, PRE_ANCHOR + PRE_ADD),
                                             (ALIAS_ANCHOR, ALIAS_ANCHOR + ALIAS_ADD)], '"v.mb_face_w = v.mb_face_from')
    patch(RP / "animation_controllers/mb_root.ac.json", [(ROOT_OLD, ROOT_NEW)], '"mb.atk_face"')
    patch(RP / "animation_controllers/mb_arm_layer.ac.json", [(ARM_OLD, ARM_NEW)], '"mb.ln_aim_look"')
    print(f"{PACK.name}: " + (", ".join(done) if done else "ครบแล้ว (ข้าม)") + (f" / สำรอง {bk}" if bk.exists() else ""))


if __name__ == "__main__":
    main()
