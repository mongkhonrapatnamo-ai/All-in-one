# -*- coding: utf-8 -*-
r"""
fix_swing_edge.py — คลิกรัวแล้วท่าตีไม่ออก (ท่าค้าง) + เสียง/ท่าพิเศษไม้ 3 ออกเอง  (23 ต.ค. 2026 23:00)
  ผู้ใช้ (คลิปอัดจอ 22:41): วิ่ง + กดกระโดดค้าง + กดตีรัว ด้วยอาวุธ Epic Fight ทุกชิ้น = ท่าค้างท่าเดียวนาน ๆ + เสียงบัค
    "อาหารปกติไม่เป็นไร ธนูด้วยไม่เป็นไร แต่อันนี้เป็นหมด"
  สาเหตุ: ฝั่ง RP นับ "คลิกใหม่" จาก variable.attack_time ขึ้นจาก 0 เท่านั้น (v.mb_swing && !v.mb_swing_prev)
    คลิกเร็วกว่าท่าเหวี่ยงแขนจบ = เกมเริ่มท่าเหวี่ยงใหม่กลางทาง: attack_time กระโดดกลับไปค่าน้อย ๆ โดยไม่ผ่าน 0
    -> v.mb_swing_t ไม่ขยับ -> ไม่เข้าท่าตีเลย ตัวละครค้างท่ากระโดด/วิ่ง (ท่ากระโดด = ท่านิ่ง) ตลอดที่ยังคลิกรัว
    -> แต่ฝั่ง server (combo.js) นับทุกครั้งที่เหวี่ยง (world.afterEvents.playerSwingStart) = นับไม้ต่อไปเรื่อย ๆ
       -> ไม้ 3 พิเศษ (ขวานฟาดพื้น / กีตาร์หมุน / หอกแทง / โล่พุ่ง) ออกพร้อมเสียงทั้งที่ตัวละครไม่ได้ทำท่า = "เสียงบัค"
    (combo.js เจออาการเดียวกันฝั่ง server ตั้งแต่ 21 ต.ค. แล้วเปลี่ยนไปใช้ event — ฝั่ง RP ยังจับแบบเดิม)
    ตัวจำลอง tools/live_sim.js: คลิกทุก 0.12 วิ = เหวี่ยง 20 ครั้ง เข้าท่าตี 1 ครั้ง (TL="mb:onimaru_kunitsuna,0.12,3")
  แก้ (pre_animation ใน player.entity.json): คลิกใหม่ = attack_time ขึ้นจาก 0 "หรือ" ลดลงกลางท่าเหวี่ยง (เริ่มใหม่) — v.mb_at_prev จำค่าเฟรมก่อน
    pre_animation รันหลายรอบต่อเฟรมได้: รอบหลังค่าเท่าเดิม = ไม่นับซ้ำ
  python tools/fix_swing_edge.py [แพ็ก] [--dry]   แล้วตรวจ: node tools/live_sim.js
"""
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
NEW_EDGE = "v.mb_swing_new"
REPS = [
    # initialize: ค่าเริ่ม (อ่านตัวแปรที่ยังไม่ตั้ง = error)
    ('          "v.mb_swing_prev = 0.0;",\n',
     '          "v.mb_swing_prev = 0.0;",\n'
     '          "v.mb_at_prev = 0.0;",\n'),
    # pre_animation
    ('          "v.mb_swing = (variable.attack_time ?? 0.0) > 0.0;",\n',
     '          "v.mb_at = variable.attack_time ?? 0.0;",\n'
     '          "v.mb_swing = v.mb_at > 0.0;",\n'
     '          // (23 ต.ค. 23:00) คลิกใหม่ = ขึ้นจาก 0 หรือท่าเหวี่ยงเริ่มใหม่กลางทาง (attack_time ลดลง ไม่ผ่าน 0 — คลิกรัว) — tools/fix_swing_edge.py\n'
     '          "v.mb_swing_new = v.mb_swing && (!v.mb_swing_prev || v.mb_at < v.mb_at_prev - 0.1);",\n'),
    ('"v.mb_mine_n = (v.mb_swing && !v.mb_swing_prev) ? ', '"v.mb_mine_n = v.mb_swing_new ? '),
    ('"v.mb_swing_t = (v.mb_swing && !v.mb_swing_prev) ? q.life_time : v.mb_swing_t;",',
     '"v.mb_swing_t = v.mb_swing_new ? q.life_time : v.mb_swing_t;",'),
    ('          "v.mb_swing_prev = v.mb_swing;",\n',
     '          "v.mb_swing_prev = v.mb_swing;",\n'
     '          "v.mb_at_prev = v.mb_at;",\n'),
]


def main():
    p = PACK / "RP/entity/player.entity.json"
    raw = p.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    t = raw.replace("\r\n", "\n")
    if NEW_EDGE in t:
        print(f"{PACK.name}: ครบแล้ว (ข้าม)")
        return
    for old, new in REPS:
        if t.count(old) != 1:
            raise SystemExit(f"✘ player.entity.json: «{old.strip()[:70]}» เจอ {t.count(old)}")
        t = t.replace(old, new)
    if "--dry" in sys.argv:
        print(f"{PACK.name}: จะแก้ {len(REPS)} จุด (dry)")
        return
    bk = WORK / "_backup" / f"fix_swing_edge_{time.strftime('%Y%m%d-%H%M%S')}"
    dst = bk / p.resolve().relative_to(WORK) if str(p.resolve()).startswith(str(WORK)) else bk / p.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p, dst)
    p.write_bytes(t.replace("\n", nl).encode("utf-8"))
    jsonc.load(str(p))
    print(f"{PACK.name}: แก้ {len(REPS)} จุด / สำรอง {bk}")


if __name__ == "__main__":
    main()
