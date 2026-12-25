# -*- coding: utf-8 -*-
"""pack_mcaddon.py — แพ็ก BP + RP ของ EpicFight - YKatana - Scythe เป็น .mcaddon (ไม่แตะ manifest — ผู้ใช้ขึ้นเวอร์ชันเอง)
(8 ต.ค.) ผู้ใช้: "เวลาแพ็คแอดออนก็มีระบบสุ่ม UUID อัตโนมัติ แล้วก็ล็อคโค้ดอัตโนมัติให้หน่อย เหมือน Test Addon Project"
  -> ใน .mcaddon: สุ่ม UUID + ล็อก JS/JSON (E:/Auto Clothes/Auto Clothes - V2/tools/addon_lock.py) — ไฟล์ในโฟลเดอร์แพ็กไม่ถูกแตะ
  python tools/pack_mcaddon.py [--no-lock]   (--no-lock หรือ MB_NO_LOCK=1 = แพ็กแบบเดิม UUID เดิม อ่านโค้ดได้)"""
import json
import os
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

sys.path.insert(0, str(Path(r"E:\Auto Clothes\Auto Clothes - V2") / "tools"))
import addon_lock  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parent.parent / "EpicFight - YKatana - Scythe"
OUT = ROOT / "EpicFight - YKatana - Scythe.mcaddon"


def main():
    # (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — ไฟล์ที่ tools เขียนไว้ชั้นบน ย้ายเข้าหมวด + แก้ path ก่อนแพ็ก (tools/reorg_pack.py)
    import reorg_pack
    moved, n_tex, n_snd, n_imp, rigs = reorg_pack.normalize()
    if moved or n_tex or n_snd or n_imp or rigs:
        print(f"  จัดเข้าโฟลเดอร์ย่อย: ย้าย {len(moved)} / path ลาย {n_tex} / เสียง {n_snd} / import {n_imp} / rig {rigs}")
    files = {}
    for top in ("BP", "RP"):
        for d, _, fs in os.walk(ROOT / top):
            for f in fs:
                p = Path(d) / f
                files[p.relative_to(ROOT).as_posix()] = p.read_bytes()
    if "--no-lock" not in sys.argv and addon_lock.lock_enabled():
        files = addon_lock.lock_files(files)
    else:
        print("  (ไม่ล็อก — UUID เดิม / โค้ดอ่านได้)")
    addon_lock.write_mcaddon(files, OUT)
    n = len(files)
    vers = []
    for top in ("BP", "RP"):
        m = json.loads((ROOT / top / "manifest.json").read_text(encoding="utf-8-sig"))
        vers.append(f"{top} {'.'.join(map(str, m['header']['version']))}")
    print(f"แพ็กแล้ว {n} ไฟล์ -> {OUT}  ({' / '.join(vers)})")


if __name__ == "__main__":
    main()
