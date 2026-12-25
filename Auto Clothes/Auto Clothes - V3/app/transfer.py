"""
transfer.py — (V3 28 ต.ค.) ย้ายชิ้นงานสลับกันระหว่าง 🗡 ไอเทม <-> 👗 ตู้เสื้อผ้า
================================================================
  ไอเทม -> ตู้:  โมเดล + รูป + อนิเมชั่น + ไอคอน -> models/wardrobe/<หมวด>/<ชื่อ>/
                 (ไฟล์ค่าไอเทม .item.json ย้ายไปด้วย — ตู้ไม่อ่านไฟล์นี้ ย้ายกลับมาเป็นไอเทมได้ค่าเดิม)
  ตู้ -> ไอเทม:  -> models/<ชนิด>/<ชื่อ>/ (ไฟล์ .wardrobe.json ไปด้วยเหมือนกัน)
                 สกินที่เป็นรูปอย่างเดียว (ไม่มีโมเดล) ทำเป็นไอเทมไม่ได้
  ชิ้นที่อยู่โฟลเดอร์ของตัวเองคนเดียว = ย้ายทั้งโฟลเดอร์ (ไฟล์อื่นในนั้น เช่น _mer.png / .lua ไปด้วย)
  รูป/ไอคอนที่ชื่อไม่ตรงกับโมเดล -> เปลี่ยนชื่อให้ตรง (ทั้งสองระบบจับคู่ไฟล์ด้วยชื่อ)
"""
import shutil
from pathlib import Path

import wardrobe
from common import log
from items import TOP_FOLDERS, classify_json
from library import disk_name, uniq_dir

# หมวดเริ่มต้นเวลาย้ายไปตู้ / ชนิดเริ่มต้นเวลาย้ายมาเป็นไอเทม (เปลี่ยนได้ในเว็บ)
ITEM_TO_CAT = {"helmet": "head", "chestplate": "body", "leggings": "body", "boots": "extra"}
CAT_TO_TARGET = {"head": "hat", "body": "chest", "back": "chest", "extra": "hat"}


def _is_model(p):
    low = p.name.lower()
    return low.endswith(".bbmodel") or (low.endswith(".json") and classify_json(p) == "geo")


def _stem_of(model):
    n = model.name
    for suf in (".geo.json", ".json", ".bbmodel"):
        if n.lower().endswith(suf):
            return n[: -len(suf)]
    return model.stem


def _root(md, folder):
    """โฟลเดอร์หมวดของชิ้นนี้ (hat / weapon/sword / wardrobe/head) — ห้ามย้ายทั้งโฟลเดอร์หมวด"""
    parts = folder.relative_to(md).parts
    if not parts:
        return md
    if parts[0].lower() in ("wardrobe", "ตู้เสื้อผ้า") or TOP_FOLDERS.get(parts[0].lower()) == "sword":
        return md.joinpath(*parts[:2])
    return md / parts[0]


def _move(md, folder, files, dest_parent, name, stem, figura=False):
    folder = Path(folder)
    root = _root(md, folder)
    models_here = [p for p in folder.rglob("*") if p.is_file() and _is_model(p)]
    dest_parent.mkdir(parents=True, exist_ok=True)
    if folder != root and (figura or len(models_here) <= 1):
        dest = uniq_dir(dest_parent, disk_name(folder.name))
        shutil.move(str(folder), str(dest))
        moved = {f.name for f in files}
    else:
        dest = uniq_dir(dest_parent, disk_name(name))
        dest.mkdir(parents=True)
        moved = set()
        for f in files:
            if f.exists():
                shutil.move(str(f), str(dest / f.name))
                moved.add(f.name)
        try:                                       # โฟลเดอร์เดิมว่างแล้ว -> ลบโฟลเดอร์เปล่าทิ้ง
            if folder != root and not any(folder.iterdir()):
                folder.rmdir()
        except OSError:
            pass
    return dest, moved


def _fix_names(dest, stem, texture, icon):
    """รูป/ไอคอนชื่อไม่ตรงกับโมเดล -> เปลี่ยนเป็น <stem>.png / <stem>.icon.png"""
    for src, want in ((texture, f"{stem}.png"), (icon, f"{stem}.icon.png")):
        if src is None:
            continue
        p = dest / Path(src).name
        if p.exists() and p.name != want and not (dest / want).exists():
            p.rename(dest / want)


def item_to_wardrobe(md, item, cat):
    if cat not in wardrobe.CATS or cat == "skin":
        raise ValueError("เลือกหมวดของตู้เสื้อผ้า: head / body / back / extra")
    stem = item.config_path.name[: -len(".item.json")]
    files = [item.geo, item.texture, *item.anims, item.icon, item.config_path]
    for mer in (f"{stem}_mer.png", f"{stem}.mer.png"):
        files.append(item.folder / mer)
    files = [Path(f) for f in dict.fromkeys(f for f in files if f) if Path(f).exists()]
    dest, _ = _move(md, item.folder, files, md / "wardrobe" / cat, stem, stem)
    _fix_names(dest, stem, item.texture, item.icon)
    log.info("ย้ายไอเทม %s -> ตู้เสื้อผ้า (%s): %s", item.id, cat, dest)
    return dest


def wardrobe_to_item(md, it, target_dir):
    if it.model is None:
        raise ValueError("ชุดนี้เป็นรูปสกินอย่างเดียว (ไม่มีโมเดล) — ทำเป็นไอเทมไม่ได้")
    stem = _stem_of(Path(it.model)) if not it.figura else it.stem
    files = [it.model, it.texture, *it.anims, it.icon, it.settings, Path(it.model).with_name(stem + ".item.json")]
    files = [Path(f) for f in dict.fromkeys(f for f in files if f) if Path(f).exists()]
    dest, _ = _move(md, it.folder, files, Path(target_dir), stem, stem, figura=it.figura)
    if not it.figura:
        _fix_names(dest, stem, it.texture, it.icon)
    log.info("ย้ายชุด %s จากตู้เสื้อผ้า -> ไอเทม: %s", it.id, dest)
    return dest
