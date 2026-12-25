# -*- coding: utf-8 -*-
r"""
bow_aim_look.py — ง้างธนู: ตัวหันตามจุดที่เล็ง (ก้ม-เงย + ซ้าย-ขวา)  (23 ต.ค. 2026 20:50)
  ผู้ใช้: "อนิเมชั่น epicfight ตรงธนูอะ มันไม่หันตาม ตอนง้างธนูเล็งตามเป้า ตัวไม่ตามไป"
  เดิม: ท่าง้าง (Bow-Aim / -Walk / -Crouch / -Crouch-Walk) override ลำตัวเป็นท่าเดียว — มีแค่หัวที่หันตามกล้อง (mb.head_look คีย์ bone head)
  ใหม่: คลิปเสริม animation.mb.bow_aim_look เล่นต่อท้ายท่าง้างใน state hold_bw (เลเยอร์แขน):
    PRoot  หมุนรอบแกนตั้ง += q.target_y_rotation (ทั้งตัวหันซ้าย-ขวาตามกล้อง)
    PWaist ก้ม-เงยตามกล้อง (q.target_x_rotation) รอบแกนที่ตั้งฉากกับทิศเล็ง — ท่ายืนเล็ง PRoot หันข้าง -52.5° อยู่แล้ว
           -> มุมออยเลอร์ของ "หมุนรอบแกน (cos 52.5, 0, sin 52.5)" (สูตรตรง ตรวจกับ rig: ลูกธนูชี้ทิศกล้องคลาด 0° ทุกมุม ±60°) /
           ท่าเดิน-ย่อ (PRoot ไม่หมุน) = ก้มตรง ๆ
    head   ลบ q.target_x/y_rotation = หักล้าง mb.head_look (ตัวพาหัวไปแล้ว ไม่งั้นหัวหมุนสองเท่า)
    ค่อย ๆ เข้า 0.3 วิหลังเริ่มง้าง (v.mb_sh = ตอนเข้า state) / ออก = blend_transition ของ state เดิม
  python tools/bow_aim_look.py [แพ็ก]
"""
import json
import math
import re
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
NAME, ALIAS = "animation.mb.bow_aim_look", "mb.bow_aim_look"
STAND_YAW = 52.5          # ท่ายืนเล็ง PRoot y -52.5 (Bedrock) = หมุนแกน Blockbench +52.5
RAMP = 0.3

K = f"math.clamp((q.life_time - v.mb_sh) / {RAMP}, 0, 1)"
TX = f"(q.target_x_rotation * {K})"
TY = f"(q.target_y_rotation * {K})"
c, s = math.cos(math.radians(STAND_YAW)), math.sin(math.radians(STAND_YAW))
POSE0 = "v.mb_bw_pose == 0.0"
WAIST = [
    f"{POSE0} ? -math.atan2(-math.sin({TX}) * {c:.5f}, math.cos({TX}) + (1 - math.cos({TX})) * {s * s:.5f}) : {TX}",
    f"{POSE0} ? math.asin((1 - math.cos({TX})) * {s * c:.5f}) : 0",
    f"{POSE0} ? math.atan2(-math.sin({TX}) * {s:.5f}, math.cos({TX}) + (1 - math.cos({TX})) * {c * c:.5f}) : 0",
]
CLIP = {"loop": True, "bones": {
    "PRoot": {"rotation": [0, TY, 0]},
    "PWaist": {"rotation": WAIST},
    "head": {"rotation": [f"-{TX}", f"-{TY}", 0]},
}}
HEAD = ("// สร้างโดย tools/bow_aim_look.py — ง้างธนู: ตัวหันตามกล้อง (PRoot ซ้าย-ขวา / PWaist ก้ม-เงยรอบแกนตั้งฉากทิศเล็ง / head หักล้าง mb.head_look)\n"
        "// เล่นต่อท้ายท่าง้างใน mb_arm_layer.ac.json state hold_bw — แก้ท่าง้างแล้วถ้า PRoot ท่ายืนไม่ใช่ -52.5 ให้แก้ STAND_YAW ในสคริปต์\n")


def main():
    bk = WORK / "_backup" / f"bow_aim_look_{time.strftime('%Y%m%d-%H%M%S')}"
    done = []

    def save(p, text):
        if p.exists():
            if p.read_bytes() == text.encode("utf-8"):
                return
            dst = bk / p.resolve().relative_to(WORK) if str(p.resolve()).startswith(str(WORK)) else bk / p.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
        done.append(p.name)
    # 1) คลิป
    ap = RP / "animations/mb_bow_look.animation.json"
    save(ap, HEAD + json.dumps({"format_version": "1.8.0", "animations": {NAME: CLIP}}, ensure_ascii=False, indent="\t") + "\n")
    # 2) ชื่อย่อใน player.entity.json
    ep = RP / "entity/player.entity.json"
    t = ep.read_bytes().decode("utf-8")
    if f'"{ALIAS}"' not in t:
        anchor = '        "mb.bow_aim_end": "animation.player_Epic_Fight.Bow-Aim-End",'
        if t.count(anchor) != 1:
            raise SystemExit("✘ player.entity.json: หา mb.bow_aim_end ไม่เจอ")
        nl = "\r\n" if "\r\n" in t else "\n"
        t = t.replace(anchor, anchor + nl + f'        "{ALIAS}": "{NAME}",')
        save(ep, t)
    # 3) state hold_bw: เล่นต่อท้ายท่าง้าง
    cp = RP / "animation_controllers/mb_arm_layer.ac.json"
    t = cp.read_bytes().decode("utf-8")
    if f'"{ALIAS}"' not in t:
        old = '{ "mb.bow_aim_walk_bob": "v.mb_bw_pose == 1.0 && v.mb_walk" } ],'
        if t.count(old) != 1:
            raise SystemExit("✘ mb_arm_layer.ac.json: หาท้ายลิสต์ hold_bw ไม่เจอ")
        t = t.replace(old, '{ "mb.bow_aim_walk_bob": "v.mb_bw_pose == 1.0 && v.mb_walk" }, { "' + ALIAS + '": "1.0" } ],')
        save(cp, t)
    for p in (ap, ep, cp):
        jsonc.load(str(p))
    print(f"{PACK.name}: " + (", ".join(done) if done else "ครบแล้ว (ข้าม)") + (f" / สำรอง {bk}" if bk.exists() else ""))


if __name__ == "__main__":
    main()
