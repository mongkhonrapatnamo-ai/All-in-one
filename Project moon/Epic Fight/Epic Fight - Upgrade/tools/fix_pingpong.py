# -*- coding: utf-8 -*-
r"""
fix_pingpong.py — ท่าค้าง: state สองตัวสลับกันทุกเฟรม (ทางเข้าไม่มีเงื่อนไขที่ทางออกใช้)  (23 ต.ค. 2026 21:50)
  ผู้ใช้: "บางครั้งเวลากระโดดตี กดกระโดดค้าง แล้วก็วิ่งไปด้วย อนิเมชั่นจะค้าง แล้วเสียงก็ค้างด้วย ... เจอบัคนี้นานแล้วแต่ลืมบอก"
  เจอด้วย tools/live_sim.js (รัน pre_animation จริง เฟรมละ 1 transition แบบเกม):
  1) mb_player_body: mine <-> jump (ตัวที่ผู้ใช้เจอ)
     ถือของที่ไม่ใช่อาวุธ Epic Fight (มือเปล่า / ธนู / ของ vanilla / DEMON Spell) คลิกห่างกันไม่เกิน 0.35 วิ ครบ 3 ครั้ง = v.mb_mine (นับว่าขุดบล็อก)
     -> ทุก state เข้า mine ก่อนอย่างอื่น ("mine": "v.mb_mine") แต่ mine ออกไป jump ทันทีที่ลอย ("jump": "v.mb_air")
     -> ลอย + คลิกรัว (กดกระโดดค้าง + วิ่ง = ลอยเกือบตลอด) = jump -> mine -> jump ... ทุกเฟรม: ท่าเริ่มใหม่ทุกเฟรม (ค้างเฟรมแรก)
     แก้: เข้า mine ได้เฉพาะตอนไม่ลอย — ลอย = ท่าตีในอากาศตามปกติ / ลงพื้นแล้วยังคลิกรัว = ท่าขุดเหมือนเดิม
  2) mb_arm_layer: off <-> eat / off <-> spyglass — กิน (หรือส่องกล้อง) ค้างไว้แล้วคลิกตี:
     eat/spyglass ออกเมื่ออยู่ในท่าตี/สกิล แต่ off เข้า eat/spyglass ได้ทันที -> สลับทุกเฟรมจนท่าตีจบ
     + hold_bw / hold_ln (ง้างธนู / ง้างหอก): v.mb_bow_aim กันท่าตีไว้แล้ว แต่คิดใน pre_animation ก่อนตัวคุมท่าหลักเข้าท่าตีในเฟรมนั้น
       -> ถ้าเกมไล่ transition หลายทอดในเฟรมเดียว = hold_bw -> off -> hold_bw (HOPS=20 node tools/live_sim.js)
     แก้: ทุกทางเข้าท่าแขน (hold_* / spyglass / eat) ต้องไม่ได้ตี/ใช้สกิล = เงื่อนไขเดียวกับทางออกแรกของทุกท่าแขน
  mb_*.ac.json สร้างโดย build_player.py (ไม่มีแล้ว + ห้ามรันกับแพ็กนี้) -> แก้ด้วยสคริปต์นี้ (รันซ้ำได้)
  python tools/fix_pingpong.py [แพ็ก] [--dry]   แล้วตรวจ: node tools/live_sim.js
"""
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
FREE = "!v.mb_in_skill && v.mb_skill <= 0.0 && !v.mb_in_attack"
FIXES = {
    "RP/animation_controllers/mb_player_body.ac.json": [
        ('"mine": "v.mb_mine"', '"mine": "v.mb_mine && !v.mb_air"'),
    ],
}
ARM = "RP/animation_controllers/mb_arm_layer.ac.json"
ARM_IN = re.compile(r'"(hold_\w+|spyglass|eat)": "([^"]*)"')   # ทางเข้าท่าแขน (ไม่ใช่ชื่อ state — ชื่อ state ตามด้วย {)


def fix_arm(t):
    n = 0

    def rep(m):
        nonlocal n
        if "!v.mb_in_attack" in m.group(2):
            return m.group(0)
        n += 1
        return f'"{m.group(1)}": "{m.group(2)} && {FREE}"'
    return ARM_IN.sub(rep, t), n


def main():
    bk = WORK / "_backup" / f"fix_pingpong_{time.strftime('%Y%m%d-%H%M%S')}"
    for rel, reps in list(FIXES.items()) + [(ARM, None)]:
        p = PACK / rel
        t = p.read_bytes().decode("utf-8")
        new, msg = t, []
        if reps is None:
            new, n = fix_arm(t)
            msg = [f"ทางเข้าท่าแขน {n} จุด"] if n else []
            reps = []
        for old, rep in reps:
            n = new.count(old)
            if n:
                new = new.replace(old, rep)
                msg.append(f"{old.split(':')[0]} {n} จุด")
            elif rep not in new:
                raise SystemExit(f"✘ {p.name}: หา {old} ไม่เจอ")
        if new == t:
            print(f"{PACK.name} / {p.name}: ครบแล้ว (ข้าม)")
            continue
        if "--dry" in sys.argv:
            print(f"{PACK.name} / {p.name}: จะแก้ {', '.join(msg)} (dry)")
            continue
        dst = bk / p.resolve().relative_to(WORK) if str(p.resolve()).startswith(str(WORK)) else bk / p.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)
        p.write_bytes(new.encode("utf-8"))
        jsonc.load(str(p))
        print(f"{PACK.name} / {p.name}: แก้ {', '.join(msg)}")
    if bk.exists():
        print("สำรอง", bk)


if __name__ == "__main__":
    main()
