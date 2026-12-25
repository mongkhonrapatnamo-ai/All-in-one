# -*- coding: utf-8 -*-
"""
export_wardrobe.py — ตรวจ JSON + อัด .mcaddon ของแพ็กตู้ EpicFight-Wardrobe  (7 ต.ค. 2026)
  ใช้ wardrobe_core.export_mcaddon ตัวเดียวกับปุ่มส่งออกของโปรแกรมตู้ (ห้ามใช้ build_player.py กับแพ็กนี้)
  python tools/export_wardrobe.py   -> E:/Auto Clothes/Auto Clothes - V2/EpicFight-Wardrobe.mcaddon
"""
import json
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
TOOLS = Path(__file__).resolve().parent
V2 = Path(r"E:\Auto Clothes\Auto Clothes - V2")
W = V2 / "EpicFight-Wardrobe"
OUT = V2 / "EpicFight-Wardrobe.mcaddon"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(V2 / "tools"))
import jsonc  # noqa: E402
import wardrobe_core  # noqa: E402


def main():
    bad = []
    for p in sorted(W.rglob("*.json")):
        try:
            jsonc.load(str(p))
        except Exception as e:
            bad.append(f"{p.relative_to(W)}: {e}")
    if bad:
        for b in bad:
            print("✘", b)
        raise SystemExit("✘ JSON พัง — ยังไม่อัด .mcaddon")
    wardrobe_core.export_mcaddon(W, OUT)
    vers = [".".join(map(str, json.loads((W / k / "manifest.json").read_text(encoding="utf-8-sig"))["header"]["version"]))
            for k in ("BP", "RP")]
    print(f"ตู้: {OUT} ({OUT.stat().st_size / 1e6:.1f} MB / BP {vers[0]} RP {vers[1]})")


if __name__ == "__main__":
    raise SystemExit("[Upgrade copy] ปิดไว้: tool นี้เขียนลงตู้เสื้อผ้า V2 จริง — ห้ามรันจากโฟลเดอร์ Upgrade (ใช้ตัวในโฟลเดอร์ Epic Fight เดิมเมื่อผู้ใช้สั่ง)")
if False:
    main()
