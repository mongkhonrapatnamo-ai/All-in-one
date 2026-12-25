# -*- coding: utf-8 -*-
"""
epicfight_link.py - มิเรอร์แอดออน Epic Fight เข้ามาไว้ใน Auto Clothes (23 ก.ย. 2026)
================================================================================
ทำไมต้องมี
----------
โหมดคู่ Epic Fight ต้องยัด "แพ็ก Epic Fight" เข้าโลกทดสอบด้วย เมื่อก่อน Wardrobe Studio
ชี้ไปที่ตัวโปรเจกต์จริง (E:\\Project moon\\Epic Fight\\...) แล้ว:
  * bump_versions() เขียนทับ manifest.json ของ "โปรเจกต์จริง" ทุกครั้งที่เข้าเกม
  * ทำงานปนกันสองที่ แยกไม่ออกว่าตอนนี้แก้อะไรอยู่ในโฟลเดอร์ไหน

ตอนนี้แยกชัดเจน:
    <โปรเจกต์จริง>              = ต้นฉบับ  อ่านอย่างเดียว  ไม่มีใครเขียนทับ
    E:\\Auto Clothes\\EpicFight\\  = มิเรอร์  สร้าง/ลบอัตโนมัติ  ห้ามแก้มือ (แก้ไปก็โดนทับ)
เข้าเกม = ดึงต้นฉบับมาลงมิเรอร์ก่อน แล้วค่อยบวม version + ยัดเข้าโลก จากมิเรอร์เท่านั้น

เลข version ของมิเรอร์ถูก "จำต่อ" ไว้ (ไม่รีเซ็ตกลับไปเท่าต้นฉบับตอน sync)
ไม่งั้นเกมจะเห็น uuid+version ซ้ำของเดิมแล้วใช้สำเนาที่ cache ไว้

ใช้เอง:
    python tools/epicfight_link.py --src "E:/Project moon/Epic Fight/Epic Fight/EpicFight - 4 Axe"
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TOOLS_DIR.parent
MIRROR_NAME = "EpicFight"
MIRROR_DIR = ROOT_DIR / MIRROR_NAME
STAMP = ".mirror-source.json"

# ไฟล์/โฟลเดอร์ของโปรเจกต์ต้นฉบับที่ไม่ต้องเอาเข้าเกม
SKIP_DIRS = {"__pycache__", "_work", ".git", "source-models", "tools"}
SKIP_SUFFIX = {".bbmodel", ".py", ".pyc", ".md", ".bat", ".vbs", ".psd", ".blend"}
# ของที่อยู่ "ราก" โปรเจกต์แล้วต้องก๊อปตามมาด้วย (companion_mode อ่าน protocol จากตรงนี้)
ROOT_FILES = ["wardrobe_protocol.json"]


def _log(msg):
    print(msg)


def is_epicfight_dir(path):
    path = Path(path)
    return (path / "BP" / "manifest.json").exists() and (path / "RP" / "manifest.json").exists()


def _skip(rel: Path):
    if any(p in SKIP_DIRS for p in rel.parts[:-1]):
        return True
    return rel.suffix.lower() in SKIP_SUFFIX


def _scan(base: Path):
    """{rel path (posix): (size, mtime)} ของไฟล์ที่จะมิเรอร์"""
    out = {}
    if not base.exists():
        return out
    for f in base.rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(base)
        if _skip(rel):
            continue
        st = f.stat()
        out[rel.as_posix()] = (st.st_size, int(st.st_mtime))
    return out


def _parse_version(v):
    if isinstance(v, list) and len(v) >= 3:
        try:
            return [int(v[0]), int(v[1]), int(v[2])]
        except Exception:
            pass
    return [1, 0, 0]


def _read_manifest(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception:
        return None


def _keep_mirror_version(mirror: Path, saved):
    """เอาเลข version เดิมของมิเรอร์กลับคืน ถ้ามันสูงกว่าต้นฉบับ (กันเกมใช้แพ็กที่ cache ไว้)"""
    for pack, old in saved.items():
        mp = mirror / pack / "manifest.json"
        data = _read_manifest(mp)
        if not data or old is None:
            continue
        cur = _parse_version(data.get("header", {}).get("version"))
        if old <= cur:
            continue
        data.setdefault("header", {})["version"] = list(old)
        for mod in data.get("modules") or []:
            if isinstance(mod, dict) and mod.get("version") is not None:
                mod["version"] = list(old)
        mp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def sync(src, mirror=None, log=_log):
    """ดึงไฟล์จากโปรเจกต์ Epic Fight ต้นฉบับมาลงมิเรอร์ (ก๊อปเฉพาะที่เปลี่ยน + ลบที่หายไปแล้ว)

    คืน dict: {"mirror", "src", "copied", "deleted", "total", "skipped_same"}
    """
    src = Path(src).resolve()
    mirror = Path(mirror or MIRROR_DIR).resolve()
    if not is_epicfight_dir(src):
        raise ValueError(f"ไม่ใช่โฟลเดอร์แอดออน Epic Fight (ต้องมี BP/manifest.json + RP/manifest.json): {src}")
    if mirror == src:
        raise ValueError("มิเรอร์กับต้นฉบับเป็นโฟลเดอร์เดียวกันไม่ได้")

    # จำ version เดิมของมิเรอร์ไว้ก่อน
    saved = {}
    for pack in ("BP", "RP"):
        data = _read_manifest(mirror / pack / "manifest.json")
        saved[pack] = _parse_version(data.get("header", {}).get("version")) if data else None

    want = _scan(src)
    for name in ROOT_FILES:
        f = src / name
        if f.exists():
            st = f.stat()
            want[name] = (st.st_size, int(st.st_mtime))
    have = _scan(mirror)
    have.pop(STAMP, None)

    copied, same = 0, 0
    for rel, meta in want.items():
        dst = mirror / rel
        if have.get(rel) == meta and dst.exists():
            same += 1
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / rel, dst)
        copied += 1

    deleted = 0
    for rel in have:
        if rel in want:
            continue
        p = mirror / rel
        if p.exists():
            p.unlink()
            deleted += 1
    # เก็บกวาดโฟลเดอร์ว่าง
    for d in sorted((p for p in mirror.rglob("*") if p.is_dir()), key=lambda p: -len(p.parts)):
        try:
            next(d.iterdir())
        except StopIteration:
            d.rmdir()
        except Exception:
            pass

    _keep_mirror_version(mirror, saved)
    (mirror / STAMP).write_text(json.dumps(
        {"source": str(src), "files": len(want)}, ensure_ascii=False, indent=2), encoding="utf-8")

    log(f"[EPICFIGHT] มิเรอร์ {mirror.name}: ก๊อปใหม่ {copied} / เหมือนเดิม {same} / ลบ {deleted}  (ต้นฉบับ {src})")
    return {"mirror": str(mirror), "src": str(src), "copied": copied,
            "deleted": deleted, "total": len(want), "skipped_same": same}


def status(src=None, mirror=None):
    """ข้อมูลไว้โชว์บนหน้าจอ"""
    mirror = Path(mirror or MIRROR_DIR)
    stamp = mirror / STAMP
    info = {"mirror": str(mirror), "exists": is_epicfight_dir(mirror), "source": "", "files": 0,
            "source_ok": False, "version": None, "in_sync": None}
    if stamp.exists():
        try:
            d = json.loads(stamp.read_text(encoding="utf-8"))
            info["source"] = d.get("source", "")
            info["files"] = d.get("files", 0)
        except Exception:
            pass
    if src:
        info["source"] = str(src)
    info["source_ok"] = bool(info["source"]) and is_epicfight_dir(info["source"])
    data = _read_manifest(mirror / "RP" / "manifest.json")
    if data:
        info["version"] = ".".join(str(x) for x in _parse_version(data.get("header", {}).get("version")))
    if info["exists"] and info["source_ok"]:
        info["in_sync"] = _scan(Path(info["source"])) == {k: v for k, v in _scan(mirror).items() if k != STAMP}
    return info


if __name__ == "__main__":
    import argparse
    import sys
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--mirror", default=None)
    a = ap.parse_args()
    print(json.dumps(sync(a.src, a.mirror), ensure_ascii=False, indent=2))
