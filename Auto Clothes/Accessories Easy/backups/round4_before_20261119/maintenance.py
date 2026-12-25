"""
maintenance.py — เก็บกวาดไฟล์ที่ไม่ใช้แล้ว (ทำทุกครั้งที่เปิดโปรแกรม)
================================================================
ลบเฉพาะไฟล์ที่โปรแกรมสร้างเองและไม่ต้องใช้แล้ว — ไฟล์โมเดลของคุณไม่โดนลบเด็ดขาด
  - โฟลเดอร์ชั่วคราวตอน build ที่ค้าง (output/_building, output/_old_*)
  - ไฟล์ *.tmp ที่ค้าง (ไฟดับ/ปิดโปรแกรมกลางคัน)
  - โฟลเดอร์ค้างจากการย้อน backup (<โฟลเดอร์โมเดล>__restoring, __old)
  - ไอคอนอัตโนมัติของไอเทมที่ถูกลบไปแล้ว (data/icons)
  - __pycache__ ของ Python
  - backup ที่เกินจำนวนที่ตั้งไว้
"""
import os
import shutil
from pathlib import Path

import backup
from common import APP, DATA, ROOT, load_json_safe, log, models_dir, output_dir


def cleanup(conf, item_ids=None):
    removed = []
    out = output_dir(conf)
    md = models_dir(conf)

    def rm(p, what):
        try:
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
            removed.append(f"{what}: {p.name}")
        except OSError:
            pass

    if out.is_dir():
        for p in out.iterdir():
            if p.name == "_building" or p.name.startswith("_old_"):
                rm(p, "ไฟล์ชั่วคราว build")
    for base in (out, md, DATA):
        if base.is_dir():
            for root, dirs, files in os.walk(base):
                for fn in files:
                    if fn.endswith(".tmp"):
                        rm(Path(root) / fn, "ไฟล์ค้าง")
    for suffix in ("__restoring", "__old"):
        p = md.with_name(md.name + suffix)
        if p.exists():
            rm(p, "โฟลเดอร์ค้างจากการย้อน backup")
    if item_ids is not None:
        prefix = conf["namespace"] + "_"
        for p in (DATA / "icons").glob("*.png"):
            if not p.stem.startswith(prefix) or p.stem[len(prefix):] not in item_ids:
                rm(p, "ไอคอนของไอเทมที่ไม่มีแล้ว")
    for p in APP.rglob("__pycache__"):
        rm(p, "แคช Python")
    # แอดออนที่เคยสร้างค้างไว้ในโฟลเดอร์โปรแกรม (ตอน output เคยถูกตั้งเป็นโฟลเดอร์โปรแกรม)
    if out.resolve() != ROOT.resolve():
        import builder
        st = builder.load_state()
        uuids = {st["bp_header"], st["rp_header"]}
        for p in ROOT.iterdir():
            if p.is_dir() and (p / "manifest.json").exists():
                m = load_json_safe(p / "manifest.json", None)
                if isinstance(m, dict) and isinstance(m.get("header"), dict) and m["header"].get("uuid") in uuids:
                    rm(p, "แพ็กเก่าที่หลงอยู่ในโฟลเดอร์โปรแกรม")
            elif p.is_file() and p.suffix == ".mcaddon":
                rm(p, "ไฟล์ .mcaddon เก่าที่หลงอยู่ในโฟลเดอร์โปรแกรม")
    backup.prune(conf["keep_backups"])
    for r in removed:
        log.info("เก็บกวาด: %s", r)
    return removed
