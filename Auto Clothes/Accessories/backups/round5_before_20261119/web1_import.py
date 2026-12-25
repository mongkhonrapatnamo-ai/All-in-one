"""📥 ดึงตู้จากเว็บ 1 (E:\\Auto Clothes\\Accessories) มาไว้ในเว็บ 2 — เฉพาะเว็บ 2
================================================================
 ผู้ใช้ 18 พ.ย. 2026: ทำสองเว็บ — เว็บ 1 หน้าตาเดิม / เว็บ 2 จัดระเบียบใหม่ใช้ง่าย
 -> งานที่ทำต่อในเว็บ 1 ทีหลัง ดึงมาเว็บ 2 ได้ทีละตู้ (ปุ่ม 📥 ในหน้า "ตู้")

 กติกา:
  • อ่านอย่างเดียวจากเว็บ 1 — ไม่แก้ ไม่ลบ ไม่ย้ายอะไรที่นั่น
  • ตู้เดียวกัน (id เดียวกัน) มีอยู่แล้วในเว็บ 2 -> ของเดิมในเว็บ 2 ถูก "ย้าย" ไปเก็บที่ backups/import_<ตู้>_<เวลา>/ ก่อน
    (ไม่ลบทิ้ง — กู้คืนได้ด้วยการก๊อปกลับ) แล้วค่อยก๊อปของจากเว็บ 1 มาแทน
  • ตู้ที่เว็บ 2 ยังไม่มี -> เพิ่มเป็นตู้ใหม่ (ชื่อ/สี/namespace ตามเว็บ 1)
  • ที่ก๊อป: config.json (พอร์ตยังเป็นของเว็บ 2) + โฟลเดอร์โมเดล + data/ ของตู้ (ยกเว้น vanilla ที่เหมือนกันอยู่แล้ว)
    ไม่ก๊อป: backups / output / logs (เว็บ 2 สร้างแอดออนใหม่เอง)
"""
import json
import shutil
import time
from pathlib import Path

import projects

SKIP_DIRS = {"backups", "output", "logs", "__pycache__", "projects_trash"}
DATA_SKIP = {"vanilla", "public", "web1_path.txt"}   # vanilla = ไฟล์เกมชุดเดียวกัน / public = บัญชีเว็บสาธารณะ / ที่อยู่เว็บ 1


def source():
    """ที่อยู่เว็บ 1: data/web1_path.txt (แก้ได้) -> ไม่มีก็ใช้โฟลเดอร์ Accessories ข้าง ๆ"""
    try:
        t = (projects.HOME / "data" / "web1_path.txt").read_text("utf-8-sig").strip()
        if t:
            return Path(t)
    except OSError:
        pass
    return projects.HOME.parent / "Accessories"


def _conf(root):
    try:
        c = json.loads((Path(root) / "config.json").read_text("utf-8-sig"))
        return c if isinstance(c, dict) else {}
    except (OSError, ValueError):
        return {}


def _models(root):
    c = _conf(root)
    md = Path(c.get("models_folder") or "Moonveil Bunny")
    return md if md.is_absolute() else Path(root) / md


def _count(root):
    md = _models(root)
    if not md.is_dir():
        return 0
    return sum(1 for p in md.rglob("*") if p.suffix.lower() in (".bbmodel", ".json", ".png")
               and p.name.lower() not in ("categories.json", "chest_model.json", "item.json"))


def _mtime(root):
    """แก้ล่าสุดเมื่อไหร่ (ไฟล์โมเดล/ตั้งค่า) — ให้ผู้ใช้เห็นว่าเว็บไหนใหม่กว่า"""
    best = 0.0
    for p in [Path(root) / "config.json", *(_models(root).rglob("*") if _models(root).is_dir() else [])]:
        try:
            if p.is_file():                          # เฉพาะไฟล์ (ก๊อปแล้วเวลาไฟล์เท่าเดิม — โฟลเดอร์เป็นเวลาที่ก๊อป)
                best = max(best, p.stat().st_mtime)
        except OSError:
            pass
    return best


def _src_root(src, pid):
    return src if pid == "main" else src / "projects" / pid


def listing():
    src = source()
    if src.resolve() == projects.HOME.resolve():     # เปิดจากเว็บ 1 เอง (ไฟล์นี้มีในเว็บ 1 ด้วย แต่ไม่ได้ใช้)
        return {"ok": False, "path": str(src), "list": [], "error": "นี่คือเว็บ 1 เอง — ปุ่มดึงตู้ใช้ในเว็บ 2"}
    if not (src / "app" / "server.py").is_file():
        return {"ok": False, "path": str(src), "list": [],
                "error": "ไม่เจอเว็บ 1 — แก้ที่อยู่ได้ในไฟล์ data/web1_path.txt ของเว็บ 2"}
    try:
        reg = json.loads((src / "projects.json").read_text("utf-8"))
    except (OSError, ValueError):
        reg = {"list": []}
    mine = {x["id"]: x for x in projects.listing()["list"]}
    rows = [{"id": "main", "name": _conf(src).get("addon_name") or "ตู้หลัก"}]
    rows += [{"id": p["id"], "name": p.get("name") or p["id"], "color": p.get("color")} for p in reg.get("list", [])
             if isinstance(p, dict) and p.get("id") and (src / "projects" / p["id"]).is_dir()]
    for r in rows:
        root = _src_root(src, r["id"])
        r["models"] = _count(root)
        r["namespace"] = _conf(root).get("namespace", "")
        r["changed"] = time.strftime("%d/%m %H:%M", time.localtime(_mtime(root))) if _mtime(root) else ""
        here = mine.get(r["id"])
        r["in_web2"] = bool(here)
        if here:
            r["web2_models"] = _count(Path(here["root"]))
            m2 = _mtime(Path(here["root"]))
            r["web2_changed"] = time.strftime("%d/%m %H:%M", time.localtime(m2)) if m2 else ""
            r["newer_in_web1"] = _mtime(root) > m2 + 1
    return {"ok": True, "path": str(src), "list": rows}


def _move_into(path, dest_dir):
    if path.exists():
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(dest_dir / path.name))


def import_project(pid):
    """ดึงตู้ pid จากเว็บ 1 -> เว็บ 2 · คืน {"id", "new", "backup"}"""
    pid = str(pid or "")
    src = source()
    if not any(r["id"] == pid for r in listing()["list"]):
        raise LookupError("ไม่พบตู้นี้ในเว็บ 1")
    sroot = _src_root(src, pid)
    dst = projects.root_of(pid)
    if dst.resolve() == sroot.resolve():
        raise ValueError("เว็บ 1 กับเว็บ 2 เป็นโฟลเดอร์เดียวกัน — ตั้ง data/web1_path.txt ให้ชี้ไปที่เว็บ 1")
    my_port = _conf(projects.HOME).get("port", 8800)
    sconf = _conf(sroot)
    is_new = pid != "main" and not dst.is_dir()
    stamp = time.strftime("%Y%m%d_%H%M%S")
    bak = projects.HOME / "backups" / f"import_{pid}_{stamp}"

    # 1) ของเดิมในเว็บ 2 -> ย้ายไปเก็บ (ไม่ลบ)
    if not is_new:
        _move_into(_models(dst), bak)
        sd = dst / "data"
        if sd.is_dir():
            for p in list(sd.iterdir()):
                if p.name not in DATA_SKIP:
                    _move_into(p, bak / "data")
        if (dst / "config.json").exists():
            bak.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dst / "config.json", bak / "config.json")

    # 2) ก๊อปจากเว็บ 1
    dst.mkdir(parents=True, exist_ok=True)
    smd = _models(sroot)
    if smd.is_dir():
        name = Path(sconf.get("models_folder") or "Moonveil Bunny")
        target = name if name.is_absolute() else dst / name
        shutil.copytree(smd, target, ignore=shutil.ignore_patterns("__pycache__"))
    sd = sroot / "data"
    if sd.is_dir():
        (dst / "data").mkdir(exist_ok=True)
        for p in sd.iterdir():
            if p.name in DATA_SKIP:
                if p.name == "vanilla" and not (dst / "data" / "vanilla").exists():
                    shutil.copytree(p, dst / "data" / "vanilla")
                continue
            if p.is_dir():
                shutil.copytree(p, dst / "data" / p.name)
            else:
                shutil.copy2(p, dst / "data" / p.name)
    conf = dict(sconf)
    conf["port"] = my_port                               # เว็บ 2 เปิดพร้อมเว็บ 1 ได้
    if pid != "main":
        conf["open_browser"] = False
    (dst / "config.json").write_text(json.dumps(conf, ensure_ascii=False, indent=2), "utf-8")

    # 3) ตู้ใหม่ -> ลงทะเบียน
    if is_new:
        d = projects._read()
        try:
            reg = json.loads((src / "projects.json").read_text("utf-8"))
            info = next((p for p in reg.get("list", []) if p.get("id") == pid), {})
        except (OSError, ValueError):
            info = {}
        d["list"].append({"id": pid, "name": info.get("name") or conf.get("addon_name") or pid,
                          "color": info.get("color") or projects.COLORS[(len(d["list"]) + 1) % len(projects.COLORS)],
                          "created": time.strftime("%Y-%m-%d %H:%M")})
        projects._write(d)
    return {"id": pid, "new": is_new, "backup": str(bak) if bak.exists() else ""}
