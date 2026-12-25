"""
backup.py — สำรองไฟล์โมเดลไว้ กันหาย/กันแก้พัง แล้วย้อนกลับได้
================================================================
  [1] snapshot()   ก๊อปโฟลเดอร์โมเดลทั้งหมด (+ แอดออน .mcaddon ล่าสุด) ไป backups/<เวลา>__<เหตุผล>/
                   ถ้าไฟล์ไม่เปลี่ยนจาก backup ล่าสุด จะไม่สำรองซ้ำ (ประหยัดที่)
  [2] prune()      เก็บแค่ N ชุดล่าสุด (ตั้งใน config.json -> keep_backups)
  [3] list_backups() / restore()  ย้อนกลับ (ก่อนย้อน จะสำรองของปัจจุบันไว้ให้ก่อนเสมอ)
"""
import hashlib
import json
import os
import shutil
import time
from pathlib import Path

from common import BACKUPS, log, write_json


def folder_signature(folder):
    """ลายนิ้วมือของโฟลเดอร์ (ชื่อไฟล์ + ขนาด + เวลาแก้) — ใช้ดูว่ามีอะไรเปลี่ยนไหม"""
    h = hashlib.sha1()
    folder = Path(folder)
    if not folder.is_dir():
        return "missing"
    for root, dirs, files in os.walk(folder):
        dirs.sort()
        for fn in sorted(files):
            if fn.endswith(".tmp"):
                continue
            p = Path(root) / fn
            try:
                st = p.stat()
            except OSError:
                continue
            h.update(f"{p.relative_to(folder)}|{st.st_size}|{st.st_mtime_ns}\n".encode("utf-8", "replace"))
    return h.hexdigest()


def content_hash(folder):
    """แฮชจากเนื้อไฟล์จริง (ใช้เทียบกับ backup ล่าสุด)"""
    h = hashlib.sha1()
    folder = Path(folder)
    if not folder.is_dir():
        return "missing"
    for root, dirs, files in os.walk(folder):
        dirs.sort()
        for fn in sorted(files):
            if fn.endswith(".tmp"):
                continue
            p = Path(root) / fn
            h.update(str(p.relative_to(folder)).encode("utf-8", "replace"))
            try:
                with open(p, "rb") as f:
                    for block in iter(lambda: f.read(65536), b""):
                        h.update(block)
            except OSError:
                pass
    return h.hexdigest()


def _entries():
    out = []
    for d in BACKUPS.iterdir() if BACKUPS.is_dir() else []:
        meta = d / "backup.json"
        if d.is_dir() and meta.exists():
            try:
                m = json.loads(meta.read_text("utf-8"))
            except (OSError, ValueError):
                continue
            m["name"] = d.name
            out.append(m)
    out.sort(key=lambda m: m.get("time", 0), reverse=True)
    return out


def list_backups():
    return _entries()


def snapshot(models, reason, mcaddon=None, force=False, keep=30):
    """สำรองโฟลเดอร์โมเดล — คืนชื่อ backup หรือ None ถ้าไม่ได้สำรอง (ไม่มีอะไรเปลี่ยน)"""
    models = Path(models)
    if not models.is_dir():
        return None
    digest = content_hash(models)
    latest = _entries()
    if not force and latest and latest[0].get("hash") == digest:
        return None
    stamp = time.strftime("%Y%m%d_%H%M%S")
    safe_reason = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in reason)[:30] or "backup"
    name = f"{stamp}__{safe_reason}"
    dest = BACKUPS / name
    n = 2
    while dest.exists():
        dest = BACKUPS / f"{name}_{n}"
        n += 1
    try:
        shutil.copytree(models, dest / "models", ignore=shutil.ignore_patterns("*.tmp"))
        files = sum(len(f) for _, _, f in os.walk(dest / "models"))
        if mcaddon and Path(mcaddon).exists():
            shutil.copy2(mcaddon, dest / Path(mcaddon).name)
        write_json(dest / "backup.json", {"time": time.time(), "reason": reason, "hash": digest,
                                          "files": files, "source": str(models)})
    except OSError as e:
        log.error("สำรองไฟล์ไม่สำเร็จ: %s", e)
        shutil.rmtree(dest, ignore_errors=True)
        return None
    log.info("สำรองไฟล์แล้ว: backups/%s (%d ไฟล์)", dest.name, files)
    prune(keep)
    return dest.name


PROTECTED = ("before_clear", "before_delete", "before_restore", "before_rename", "before_template")   # จุดสำรองก่อนลบ/ล้าง
KEEP_PROTECTED = 20


def prune(keep):
    """เก็บ backup ปกติ N ชุดล่าสุด + จุดสำรองก่อนลบ/ล้าง อีก 20 ชุด (แยกกัน — กดบันทึกบ่อย ๆ ก็ไม่ดันของสำคัญหลุด)"""
    entries = _entries()
    normal = [m for m in entries if m.get("reason") not in PROTECTED]
    important = [m for m in entries if m.get("reason") in PROTECTED]
    for m in normal[keep:] + important[KEEP_PROTECTED:]:
        shutil.rmtree(BACKUPS / m["name"], ignore_errors=True)
        log.info("ลบ backup เก่า: %s", m["name"])


def restore(models, name, keep=30):
    """ย้อนโฟลเดอร์โมเดลกลับไปเป็นแบบใน backup ชื่อ name"""
    models = Path(models)
    src = BACKUPS / name / "models"
    if "/" in name or "\\" in name or ".." in name or not src.is_dir():
        raise ValueError("ไม่พบ backup นี้")
    snapshot(models, "before_restore", force=True, keep=keep + 1)     # ของปัจจุบันเก็บไว้ก่อน
    tmp = models.with_name(models.name + "__restoring")
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(src, tmp)
    old = models.with_name(models.name + "__old")
    shutil.rmtree(old, ignore_errors=True)
    try:
        if models.exists():
            os.replace(models, old)
        os.replace(tmp, models)
    except OSError:
        # Windows บางทีล็อกโฟลเดอร์ (เปิดใน Explorer อยู่) -> ก๊อปทับทีละไฟล์แทน
        if not models.exists() and old.exists():
            os.replace(old, models)
        for root, dirs, files in os.walk(models, topdown=False):
            for fn in files:
                try:
                    os.remove(os.path.join(root, fn))
                except OSError:
                    pass
            for d in dirs:
                try:
                    os.rmdir(os.path.join(root, d))
                except OSError:
                    pass
        shutil.copytree(tmp, models, dirs_exist_ok=True)
        shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(old, ignore_errors=True)
    log.info("ย้อนกลับโฟลเดอร์โมเดลเป็น backup: %s", name)
