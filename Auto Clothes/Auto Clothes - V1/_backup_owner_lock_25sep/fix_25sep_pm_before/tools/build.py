# -*- coding: utf-8 -*-
"""
build.py - สร้างไฟล์แอดออนตู้เสื้อผ้าใหม่ทั้งหมดจาก tools/wardrobe.json

    python tools/build.py              สร้างไฟล์ใหม่
    python tools/build.py --check      ตรวจอย่างเดียว ไม่เขียนไฟล์
    python tools/build.py --prune      ลบไฟล์ texture/โมเดล ที่ไม่มีชุดไหนใช้แล้ว
    python tools/build.py --list       ดูว่าในตู้มีอะไรอยู่บ้าง
    python tools/build.py --addon PATH ระบุโฟลเดอร์แอดออนเอง (ปกติหาให้อัตโนมัติ)
    python tools/build.py --sync-vanilla    ดาวน์โหลดไฟล์ player ของเกมเวอร์ชันล่าสุดจาก Mojang (ต้องต่อเน็ต)
    python tools/build.py --rebase-vanilla  เอาไฟล์ vanilla ล่าสุดมาเป็นฐาน player.entity.json แล้ว build ใหม่
                                          (ใช้เมื่อเกมอัปเดตแล้วขึ้น error 'unknown variable' ใน log)
    python tools/build.py --addon "...\\EpicFight-Wardrobe" --single
                                          (24 ก.ย.) โหมดแอดออนเดียว: ตู้เสื้อผ้าอยู่ในแพ็ก Epic Fight เอง
                                          (แพ็กที่มี wardrobe_protocol.json + ไฟล์ผู้เล่นของ Epic Fight
                                           เข้าโหมดนี้เองอัตโนมัติ ไม่ต้องใส่ --single ก็ได้)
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
    SLOT_LABEL, data_path_for, rebase_player_entity, sync_vanilla,
)

TOOLS_DIR = Path(__file__).resolve().parent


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
    ap.add_argument("--sync-vanilla", action="store_true")
    ap.add_argument("--merge-list", action="store_true", help="ดูแอดออนที่ตั้งให้รวมด้วย")
    ap.add_argument("--merge-add", action="append", default=[], help="เพิ่มแอดออนที่จะรวม (โฟลเดอร์)")
    ap.add_argument("--merge-remove", action="append", default=[], help="เอาออกจากรายการรวม")
    ap.add_argument("--rebase-vanilla", action="store_true")
    ap.add_argument("--companion", default=None, metavar="EPICFIGHT_DIR",
                    help="โหมดคู่ Epic Fight (แพ็กแยก ไม่มีไฟล์ผู้เล่น): ชี้โฟลเดอร์ EpicFight ที่มี wardrobe_protocol.json")
    ap.add_argument("--companion-off", action="store_true", help="กลับเป็นโหมดปกติ")
    ap.add_argument("--single", action="store_true",
                    help="(24 ก.ย.) โหมดแอดออนเดียว: ตู้เสื้อผ้าอยู่ในแพ็ก Epic Fight เอง (เช่น EpicFight-Wardrobe)")
    args = ap.parse_args()

    addon_dir = find_addon_dir(args.addon)
    # ไฟล์ข้อมูลอยู่ในโฟลเดอร์แอดออน (ของเก่าที่อยู่ใน tools/ ยังอ่านได้)
    legacy = TOOLS_DIR / "wardrobe.json"
    data_file = Path(args.data) if args.data else (
        data_path_for(addon_dir) if data_path_for(addon_dir).exists() or not legacy.exists()
        else legacy)
    w = WardrobeData.load(data_file)

    print(f"แอดออน : {addon_dir}")
    print(f"ข้อมูล  : {data_file}")

    if args.list:
        print_list(w)
        return 0

    if args.merge_list or args.merge_add or args.merge_remove:
        from wardrobe_core import inspect_player_files
        lst = w.merge_with
        for p in args.merge_add:
            p = str(Path(p).resolve())
            if p not in lst:
                lst.append(p)
        for p in args.merge_remove:
            p = str(Path(p).resolve())
            if p in lst:
                lst.remove(p)
        w.save()
        print("รวมกับแอดออน:")
        for p in lst:
            info = inspect_player_files(p)
            flags = [x for x, ok in (("RP entity", info["rp_entity"]), ("BP player", info["bp_player"])) if ok]
            print(f"  - {p}  [{', '.join(flags) or 'ไม่แตะ player'}]"
                  + (f"  ใช้ช่อง {','.join(info['uses_slots'])}" if info["uses_slots"] else ""))
        if not lst:
            print("  (ไม่มี)")
        if args.merge_list:
            return 0

    if args.companion:
        w.data["companion"] = {"epicfight": str(Path(args.companion).resolve())}
        w.save()
        print(f"โหมดคู่ Epic Fight: {w.data['companion']['epicfight']}")
    if args.companion_off:
        w.data.pop("companion", None)
        w.save()
        print("กลับเป็นโหมดปกติ")
    if args.single:
        w.data["companion"] = {"epicfight": str(addon_dir), "single": True}
        w.data["host"] = None
        w.save()
        print(f"โหมดแอดออนเดียว: ตู้เสื้อผ้าอยู่ใน {addon_dir.name}")

    from companion_mode import is_single
    single = is_single(AddonPaths(addon_dir), w.data.get("companion"))
    if single:
        print("โหมด   : แอดออนเดียว (Epic Fight + ตู้เสื้อผ้าในแพ็กเดียว)")

    if args.sync_vanilla:
        ver = sync_vanilla(log=lambda m: print("  ", m))
        print(f"ไฟล์ vanilla เวอร์ชัน {ver} พร้อมแล้ว")
        # โหมดแอดออนเดียว: player.entity.json คือของ Epic Fight ห้ามเอา vanilla ไปทับ
        args.rebase_vanilla = not single
    if args.rebase_vanilla and single:
        print("  ข้าม --rebase-vanilla: แอดออนนี้คือ Epic Fight (โหมดแอดออนเดียว) ห้ามเอา vanilla ไปทับ player.entity.json")
        args.rebase_vanilla = False

    if args.rebase_vanilla:
        dst = rebase_player_entity(addon_dir)
        print(f"  ใช้ไฟล์ vanilla ล่าสุดเป็นฐาน -> {dst}")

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
