"""
build_once.py — สร้างแอดออนครั้งเดียวแล้วจบ (ไม่เปิดเว็บ)  ใช้ผ่าน BUILD.bat
พิมพ์สรุปผลของทุกไอเทม: พร้อมใช้ / เตือน / พัง
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import builder  # noqa: E402

MARK = {"ok": "[OK]   ", "warn": "[เตือน]", "error": "[พัง]  ", "disabled": "[ปิด]  "}


def main():
    s = builder.build("manual")
    print()
    for r in sorted(builder.LAST["results"].values(), key=lambda r: r["rel"]):
        print(f"{MARK.get(r['status'], r['status'])} {r['rel']}  ->  {r['full_id']}")
        for x in r["report"]:
            if x["level"] in ("error", "warn"):
                print(f"          - {x['msg']}")
    for r in sorted(builder.LAST["wardrobe"].values(), key=lambda r: r["rel"]):
        print(f"{MARK.get(r['status'], r['status'])} ตู้เสื้อผ้า/{r['rel']}  ->  {r['name']} ({r['cat_label']})")
        for x in r["report"]:
            if x["level"] in ("error", "warn") or "-v" in sys.argv:
                print(f"          - {x['msg']}")
    print()
    if s["ok"]:
        print(f"เสร็จ: {s['mcaddon']}  (ดับเบิลคลิกไฟล์นี้เพื่อนำเข้า Minecraft)")
    else:
        print("สร้างไม่สำเร็จ (แอดออนเดิมยังอยู่):")
        for e in s["errors"]:
            print("  -", e)
    return 0 if s["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
