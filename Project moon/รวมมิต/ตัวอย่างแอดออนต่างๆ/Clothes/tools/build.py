# -*- coding: utf-8 -*-
"""
build.py - สร้างไฟล์แอดออนตู้เสื้อผ้าใหม่ทั้งหมดจาก tools/wardrobe.json

    python tools/build.py              สร้างไฟล์ใหม่
    python tools/build.py --check      ตรวจอย่างเดียว ไม่เขียนไฟล์
    python tools/build.py --prune      ลบไฟล์ texture/โมเดล ที่ไม่มีชุดไหนใช้แล้ว
    python tools/build.py --list       ดูว่าในตู้มีอะไรอยู่บ้าง
    python tools/build.py --addon PATH ระบุโฟลเดอร์แอดออนเอง (ปกติหาให้อัตโนมัติ)
"""

import argparse
import sys
from pathlib import Path

# คอนโซล Windows ต้องบอกให้เป็น UTF-8 ก่อน ไม่งั้นภาษาไทยพัง
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

from wardrobe_core import (  # noqa: E402
    AddonPaths, Builder, WardrobeData, prune_unused_assets, strip_mc,
    SLOT_LABEL,
)

TOOLS_DIR = Path(__file__).resolve().parent
DATA_FILE = TOOLS_DIR / "wardrobe.json"


def find_addon_dir(explicit=None):
    """หาโฟลเดอร์แอดออน (โฟลเดอร์ที่มี BP/ และ RP/)"""
    if explicit:
        return Path(explicit).resolve()
    candidates = [
        TOOLS_DIR.parent / "Clothes",   # ...\Clothes\Clothes
        TOOLS_DIR / "Clothes",
        TOOLS_DIR.parent,
    ]
    for c in candidates:
        if (c / "BP" / "manifest.json").exists() and (c / "RP" / "manifest.json").exists():
            return c.resolve()
    raise SystemExit("หาโฟลเดอร์แอดออนไม่เจอ - ใส่ --addon PATH ด้วยนะคะ")


def print_list(w):
    print(f"ตู้เสื้อผ้า: {strip_mc(w.data.get('menu_title'))}")
    for cat in w.categories:
        kind = "สกิน" if cat["kind"] == "skin" else "โมเดลซ้อน"
        print(f"\n  [{cat['id']}] {strip_mc(cat['name'])}  "
              f"({kind}, {SLOT_LABEL[cat['slot']]}, {len(cat['options'])} แบบ)")
        for i, opt in enumerate(cat["options"], start=1):
            model = opt.get("model") or "-"
            print(f"      {i:>2}. {strip_mc(opt['name'])}")
            print(f"          texture: {opt.get('texture')}")
            print(f"          model  : {model}")
            print(f"          icon   : {opt.get('icon') or '-'}")


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--addon", default=None)
    ap.add_argument("--data", default=None)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--prune", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    addon_dir = find_addon_dir(args.addon)
    data_file = Path(args.data) if args.data else DATA_FILE
    w = WardrobeData.load(data_file)

    print(f"แอดออน : {addon_dir}")
    print(f"ข้อมูล  : {data_file}")

    if args.list:
        print_list(w)
        return 0

    if args.prune:
        paths = AddonPaths(addon_dir)
        removed = prune_unused_assets(paths, w, dry_run=False)
        w.save()
        print(f"\nลบไฟล์ที่ไม่ได้ใช้ {len(removed)} ไฟล์")
        for r in removed:
            print("  -", r)

    builder = Builder(addon_dir, w)
    if args.check:
        from wardrobe_core import BuildResult
        res = BuildResult()
        builder.validate(res)
    else:
        res = builder.build()

    print()
    for line in res.written:
        print("  เขียน  ", line)
    for line in res.warnings:
        print("  เตือน  ", line)
    for line in res.errors:
        print("  ผิดพลาด", line)

    print("\n" + ("ผ่าน - " if res.ok else "ไม่ผ่าน - ") + res.summary())
    return 0 if res.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
