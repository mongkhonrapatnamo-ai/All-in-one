"""
projects.py — หลายตู้ (หลายโปรเจกต์) แต่ละตู้ = แอดออนแยกกัน  (เพิ่ม 8 พ.ย. 2026 แบบ workspace ของ Wardrobe Studio)
================================================================
  ตู้หลัก ("main")  = โฟลเดอร์ AddonWeb เอง (config.json / Moonveil Bunny / output / data เดิมทั้งหมด)
  ตู้อื่น            = AddonWeb/projects/<id>/  (มี config.json / โฟลเดอร์โมเดล / output / data / backups ของตัวเอง)
  รายชื่อตู้ + ตู้ที่เปิดอยู่ = AddonWeb/projects.json

  สลับตู้: เว็บเรียก /api/projects {"action": "switch"} -> บันทึกตู้ที่เลือก -> โปรแกรมปิดตัวเองด้วยรหัส 3
           ตัวคุม (server.py ส่วนบนสุด) เปิดโปรแกรมใหม่ให้เองทันที (ทุกไฟล์อ่านที่อยู่ตู้ตอนเริ่ม จึงต้องเริ่มใหม่)
  ทำไมแยกเป็นแอดออน: ID ไอเทม/ตัวแปรผู้เล่นใช้ namespace ของตู้นั้น -> แต่ละตู้ไม่ชนกัน
  ข้อจำกัดของเกม: 2 ตู้ใส่ในโลกเดียวกันพร้อมกันไม่ได้ (ทั้งคู่แก้ไฟล์ตัวผู้เล่น player.entity.json — เกมใช้แค่ของแพ็กบนสุด)
"""
import json
import re
import shutil
import time
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent          # โฟลเดอร์ AddonWeb (ไม่ขึ้นกับตู้ที่เปิดอยู่)
REG = HOME / "projects.json"
DIR = HOME / "projects"
TRASH = HOME / "projects_trash"
COLORS = ["#ff5470", "#22c55e", "#f59e0b", "#38bdf8", "#a855f7", "#f472b6", "#14b8a6", "#eab308"]   # ตู้หลัก = แดงธีมเดิม
MAX_PROJECTS = 30


def _read():
    try:
        d = json.loads(REG.read_text("utf-8"))
        if isinstance(d, dict) and isinstance(d.get("list"), list):
            return d
    except (OSError, ValueError):
        pass
    return {"active": "main", "list": []}


def _write(d):
    tmp = REG.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(REG)


def _conf(root):
    try:
        c = json.loads((root / "config.json").read_text("utf-8-sig"))
        return c if isinstance(c, dict) else {}
    except (OSError, ValueError):
        return {}


def root_of(pid):
    return HOME if pid in (None, "", "main") else DIR / pid


def active_root():
    """ที่อยู่ตู้ที่เปิดอยู่ (ใช้ตอนเริ่มโปรแกรม ก่อนอ่านไฟล์อื่น) — ตู้หายไปแล้ว = กลับตู้หลัก"""
    pid = _read().get("active") or "main"
    r = root_of(pid)
    return r if r.is_dir() else HOME


def listing():
    d = _read()
    main = _conf(HOME)
    out = [{"id": "main", "name": main.get("addon_name") or "ตู้หลัก", "namespace": main.get("namespace", ""),
            "color": COLORS[0], "root": str(HOME)}]
    for i, p in enumerate(d["list"], 1):
        r = root_of(p["id"])
        if not r.is_dir():
            continue
        c = _conf(r)
        out.append({"id": p["id"], "name": p.get("name") or c.get("addon_name") or p["id"],
                    "namespace": c.get("namespace", ""), "color": p.get("color") or COLORS[i % len(COLORS)],
                    "root": str(r)})
    act = d.get("active") or "main"
    if not any(x["id"] == act for x in out):
        act = "main"
    return {"active": act, "list": out}


def _slug(text):
    s = re.sub(r"[^a-z0-9_]+", "_", str(text).lower()).strip("_")
    return s or "wardrobe"


def create(name):
    name = str(name or "").strip()[:40]
    if not name:
        raise ValueError("ตั้งชื่อตู้ก่อน")
    d = _read()
    cur = listing()
    if len(cur["list"]) >= MAX_PROJECTS:
        raise ValueError(f"มีตู้ได้สูงสุด {MAX_PROJECTS} ตู้")
    if any(x["name"].strip().lower() == name.lower() for x in cur["list"]):
        raise ValueError("มีตู้ชื่อนี้แล้ว")
    base = _slug(name)
    if base[0].isdigit():
        base = "w" + base
    used_ns = {x["namespace"] for x in cur["list"]}
    used_id = {x["id"] for x in cur["list"]} | {p.name for p in DIR.glob("*")} if DIR.exists() else {x["id"] for x in cur["list"]}
    pid, ns, n = base, base, 2
    while pid in used_id or pid == "main" or ns in used_ns:     # namespace ห้ามซ้ำตู้อื่น (ID ไอเทม/ตัวแปรผู้เล่นจะชนกัน)
        pid = ns = f"{base}{n}"
        n += 1
    root = DIR / pid
    root.mkdir(parents=True, exist_ok=False)
    main = _conf(HOME)
    conf = {"addon_name": name, "namespace": ns, "author": main.get("author", ""),
            "description": main.get("description", "Made with AddonWeb"), "port": main.get("port", 8780),
            "open_browser": False, "auto_build": True}
    (root / "config.json").write_text(json.dumps(conf, ensure_ascii=False, indent=2), "utf-8")
    color = COLORS[(len(d["list"]) + 1) % len(COLORS)]
    d["list"].append({"id": pid, "name": name, "color": color, "created": time.strftime("%Y-%m-%d %H:%M")})
    _write(d)
    return pid


def rename(pid, name):
    name = str(name or "").strip()[:40]
    if not name:
        raise ValueError("ชื่อว่างไม่ได้")
    if pid == "main":                                  # ตู้หลัก: ชื่อ = ชื่อแอดออนใน config.json
        c = _conf(HOME)
        c["addon_name"] = name
        (HOME / "config.json").write_text(json.dumps(c, ensure_ascii=False, indent=2), "utf-8")
        return
    d = _read()
    for p in d["list"]:
        if p["id"] == pid:
            p["name"] = name
            _write(d)
            r = root_of(pid)                           # ชื่อแอดออนในเกมเปลี่ยนตามด้วย
            c = _conf(r)
            c["addon_name"] = name
            (r / "config.json").write_text(json.dumps(c, ensure_ascii=False, indent=2), "utf-8")
            return
    raise LookupError("ไม่พบตู้นี้")


def delete(pid):
    """ลบตู้ = ย้ายทั้งโฟลเดอร์ไปไว้ที่ projects_trash (กู้คืนได้ ไม่ลบทิ้งถาวร)"""
    if pid == "main":
        raise ValueError("ตู้หลักลบไม่ได้")
    d = _read()
    if (d.get("active") or "main") == pid:
        raise ValueError("ตู้นี้เปิดอยู่ — สลับไปตู้อื่นก่อนแล้วค่อยลบ")
    if not any(p["id"] == pid for p in d["list"]):
        raise LookupError("ไม่พบตู้นี้")
    src = root_of(pid)
    if src.is_dir():
        TRASH.mkdir(exist_ok=True)
        shutil.move(str(src), str(TRASH / f"{pid}_{time.strftime('%Y%m%d_%H%M%S')}"))
    d["list"] = [p for p in d["list"] if p["id"] != pid]
    _write(d)


def set_active(pid):
    if pid != "main" and not root_of(pid).is_dir():
        raise LookupError("ไม่พบตู้นี้")
    d = _read()
    d["active"] = pid
    _write(d)
