# -*- coding: utf-8 -*-
"""
rig_sync.py — ดึงท่าจาก rig Blockbench (.bbmodel) ลงไฟล์ท่าในแพ็ก ตาม path ที่ฝังในแต่ละท่า  (2 ต.ค. 2026)
=====================================================================================================
  python tools/rig_sync.py axe-model.bbmodel            ดูว่าท่าไหนต่าง (ไม่เขียน)
  python tools/rig_sync.py axe-model.bbmodel --write    เขียนท่าที่ต่างลงไฟล์ (แทนเฉพาะคลิปนั้น ส่วนอื่นของไฟล์เหมือนเดิมทุกตัวอักษร)

  ใช้กับ rig ที่ทุกท่ามี path ชี้ไฟล์ในแพ็ก (axe-model.bbmodel จาก build_axe_rig.py)
  rig หอกใช้ spear_sync.py (มีกติกาหอกเพิ่ม: ไม่มีชุด 2 / ตัด position หัว / ความยาว state)
  อ่านท่าด้วย bb_anim (กติกา step ตรง Blockbench แล้ว) / ต่างแค่ปัดเศษ (< 0.002) = ถือว่าเหมือน ไม่เขียน
  สำรองไฟล์ที่จะแก้ไว้ใน _backup/rig-sync_<เวลา>/ ทุกครั้ง
"""
import json
import shutil
import sys
import time
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bb_anim  # noqa: E402
import jsonc  # noqa: E402
import spear_sync as ss  # noqa: E402

WORK = Path(__file__).resolve().parent.parent


def comparable(c):
    n = ss.norm(c)
    if not c.get("animation_length"):
        n.pop("len", None)
    for k, v in list(n.items()):
        if isinstance(v, (int, float)) and not isinstance(v, bool) and isinstance(k, tuple):
            n[k] = (v, v, v)
    return n


def close(a, b, tol=2e-3):
    if isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b):
        return all(close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= tol
    return a == b


def same(a, b):
    x, y = comparable(a), comparable(b)
    return all(close(x.get(k), y.get(k)) for k in set(x) | set(y))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rig_path = Path(args[0]) if args else WORK / "axe-model.bbmodel"
    if not rig_path.is_absolute():
        rig_path = WORK / rig_path
    write = "--write" in sys.argv
    if write and ss.rig_open_unsaved():
        raise SystemExit("✘ Blockbench มีโปรเจกต์ค้างแบบยังไม่เซฟ (●) — เซฟก่อน (File > Save Project) แล้วรันใหม่")
    rig = json.loads(rig_path.read_text(encoding="utf-8"))
    by_file = {}
    for a in rig.get("animations", []):
        if not a.get("path"):
            print(f"  ข้าม {a['name']} (ไม่มี path)")
            continue
        by_file.setdefault(a["path"], []).append(a)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bk = WORK / "_backup" / f"rig-sync_{stamp}"
    total = []
    for rel, anims in by_file.items():
        p = (rig_path.parent / rel).resolve()
        text = p.read_text(encoding="utf-8")
        pack = jsonc.load(str(p))["animations"]
        changed = []
        for a in anims:
            new = bb_anim.clip_from_bb(a)
            cur = pack.get(a["name"])
            if cur is not None and same(new, cur):
                continue
            changed.append(a["name"].split(".")[-1] + (" (ใหม่)" if cur is None else ""))
            if write:
                if cur is None:
                    raise SystemExit(f"✘ {a['name']} ไม่มีในไฟล์ {p.name} — ยังไม่รองรับเพิ่มท่าใหม่ (บอก Claude)")
                text = ss.replace_clip_text(text, a["name"], new)
        print(f"{p.name}: ต่าง {len(changed)} ท่า {changed}")
        if write and changed:
            bk.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, bk / p.name)
            json.loads(text)
            p.write_text(text, encoding="utf-8")
        total += changed
    if write and total:
        print(f"เขียนแล้ว {len(total)} ท่า / สำรอง -> {bk}")


if __name__ == "__main__":
    main()
