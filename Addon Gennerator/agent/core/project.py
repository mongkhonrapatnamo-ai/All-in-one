# -*- coding: utf-8 -*-
"""โปรเจกต์ = 1 โฟลเดอร์ใน workspace (แบบ cowork: AI ทำงานในโฟลเดอร์นี้เท่านั้น)

workspace/<slug>/
  project.json   ชื่อ หมวด คำขอ ไฟล์+หน้าที่ สเปก ประวัติแชท uuid ผลตรวจล่าสุด
  input/         ไฟล์ที่ผู้ใช้โยนเข้ามา (ของเดิม ไม่แก้)
  build/BP, RP   แพ็กที่สร้างล่าสุด
  <ชื่อ>.mcaddon ไฟล์พร้อมนำเข้าเกม
  log.txt        ทุกอย่างที่ AI คิด/ทำ
"""
from __future__ import annotations

import json
import re
import shutil
import threading
import time
import uuid
from pathlib import Path

from . import assets, log
from .config import WORKSPACE

_lock = threading.RLock()

CATEGORIES = {
    "weapon": {"th": "อาวุธ", "icon": "⚔️", "desc": "ดาบ ขวาน หอก — ดาเมจ + เอฟเฟกต์ตอนฟัน + สกิลได้"},
    "skill": {"th": "ไอเทมสกิล / พลัง", "icon": "✨", "desc": "หนังสือเวท ตุ๊กตาสกิล คทา — หลายสกิล สลับด้วยย่อ+กด มีมานา/คูลดาวน์"},
    "wearable": {"th": "ของสวมใส่", "icon": "👒", "desc": "หมวก เสื้อ รองเท้า ปีก สร้อย — ใส่แล้วได้บัฟ"},
    "menu": {"th": "เมนู / ท่าทาง", "icon": "📜", "desc": "ไอเทมเปิดเมนู — ปุ่มเล่นท่า วาร์ป ฮีล บัฟ"},
    "animation": {"th": "เชื่อมอนิเมชัน", "icon": "🎞️", "desc": "เอาไฟล์อนิเมชันมาผูกกับไอเทม สกิล หรือเมนู"},
    "wardrobe": {"th": "ตู้เสื้อผ้า", "icon": "👗", "desc": "ชุด/ทรงผม/เครื่องประดับ เลือกจากเมนู เปลี่ยนที่ตัว ไม่กินช่องเกราะ"},
    "misc": {"th": "อื่น ๆ", "icon": "🧩", "desc": "อธิบายเอาเองว่าอยากได้อะไร"},
}


def _slug(name: str) -> str:
    import unicodedata
    # เก็บตัวอักษร + สระ/วรรณยุกต์ไทย (หมวด M) + ตัวเลข — \w ของ Python ไม่นับสระบน/ล่าง เลยเคยได้ "ดาบน_ำแข_ง"
    chars = [c if (unicodedata.category(c)[0] in "LMN" or c in "-_") else "_" for c in name.strip()]
    s = re.sub(r"_+", "_", "".join(chars)).strip("_")[:40]
    if name.startswith("_"):
        s = "_" + s          # โปรเจกต์ทดสอบขึ้นต้นด้วย _ → ซ่อนจากรายการในหน้าเว็บ
    return s or f"project_{int(time.time())}"


# นามสกุลหลายชั้นของไฟล์แอดออน: sword.geo.json → sword_2.geo.json (ไม่ใช่ sword.geo_2.json)
_EXT = re.compile(r"(\.(geo|animation|animation_controllers?|controller|render_controllers?|entity|attachable|particle|material|player))?\.[A-Za-z0-9]+$", re.I)


def free_name(folder: Path, name: str, content: bytes | None = None, hint: str = "") -> tuple[str, bool]:
    """ชื่อไฟล์ใน folder ที่ไม่ทับของเดิม → (ชื่อ, เนื้อเหมือนของเดิมเป๊ะไหม)
    ลองตามลำดับ: ชื่อเดิม → <hint>_ชื่อ (ชื่อโฟลเดอร์ต้นทาง) → ชื่อ_2, _3 …  เจอไฟล์ที่เนื้อเหมือนกันเป๊ะ = ใช้ตัวนั้น (ไม่ทำสำเนาซ้ำ)"""
    def same(n):
        f = folder / n
        return content is not None and f.is_file() and f.stat().st_size == len(content) and f.read_bytes() == content

    m = _EXT.search(name)
    stem, ext = (name[: m.start()], m.group(0)) if m and m.start() > 0 else (name, "")
    import unicodedata
    hint = re.sub(r"_+", "_", "".join(c if unicodedata.category(c)[0] in "LMN" or c in "-_" else "_" for c in (hint or ""))).strip("_")
    cands = [name] + ([f"{hint}_{name}"] if hint and not name.startswith(hint + "_") else []) + [f"{stem}_{i}{ext}" for i in range(2, 10000)]
    for c in cands:
        if same(c):
            return c, True
        if not (folder / c).exists():
            return c, False
    return f"{stem}_{uuid.uuid4().hex[:6]}{ext}", False


class Project:
    def __init__(self, folder: Path):
        self.dir = Path(folder)
        self.slug = self.dir.name
        self.file = self.dir / "project.json"
        self.data = json.loads(self.file.read_text(encoding="utf-8"))
        log.attach_project(self.slug, self.dir / "log.txt")

    # -------------------------------------------------------------- #
    @classmethod
    def create(cls, name: str, category: str = "misc") -> "Project":
        with _lock:
            base = _slug(name)
            slug, n = base, 2
            while (WORKSPACE / slug).exists():
                slug = f"{base}_{n}"
                n += 1
            d = WORKSPACE / slug
            (d / "input").mkdir(parents=True)
            data = {
                "name": name, "slug": slug, "category": category if category in CATEGORIES else "misc",
                "created": time.time(), "updated": time.time(), "request": "", "files": [], "spec": None,
                "history": [], "issues": [], "warnings": [], "playtest": None, "status": "new", "build": 0,
                "meta": {k: str(uuid.uuid4()) for k in ("uuid_bp", "uuid_bp_data", "uuid_bp_script", "uuid_rp", "uuid_rp_res")},
            }
            (d / "project.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            return cls(d)

    @classmethod
    def load(cls, slug: str) -> "Project":
        d = WORKSPACE / slug
        if not (d / "project.json").is_file() or ".." in slug:
            raise FileNotFoundError(slug)
        return cls(d)

    @staticmethod
    def list_all(include_tests: bool = False) -> list[dict]:
        out = []
        for d in sorted(WORKSPACE.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True) if WORKSPACE.is_dir() else []:
            f = d / "project.json"
            if not f.is_file() or (d.name.startswith("_") and not include_tests):
                continue
            try:
                j = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            out.append({"slug": j["slug"], "name": j["name"], "category": j.get("category"), "status": j.get("status"),
                        "updated": j.get("updated"), "items": len((j.get("spec") or {}).get("items") or []),
                        "files": len(j.get("files") or [])})
        return out

    def save(self) -> None:
        with _lock:
            self.data["updated"] = time.time()
            tmp = self.file.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(self.file)

    def reload(self) -> None:
        self.data = json.loads(self.file.read_text(encoding="utf-8"))

    # -------------------------------------------------------------- #
    @property
    def input_dir(self) -> Path:
        return self.dir / "input"

    @property
    def build_dir(self) -> Path:
        return self.dir / "build"

    def files(self) -> list[dict]:
        """ไฟล์พร้อม path เต็ม (ให้ตัวสร้างใช้)"""
        out = []
        for f in self.data["files"]:
            g = dict(f)
            g["path"] = str(self.input_dir / f["name"])
            out.append(g)
        return out

    def add_archive(self, name: str, content: bytes, limit: int = 300) -> list[dict]:
        """โยนแอดออนทั้งก้อน (.mcaddon/.mcpack/.zip) → แตกเอาเฉพาะของที่ใช้ได้ (รูป โมเดล อนิเมชัน เสียง พาร์ติเคิล ไอเทม)"""
        import io
        import zipfile
        keep = (".png", ".tga", ".geo.json", ".animation.json", ".ogg", ".wav", ".fsb", ".particle.json", ".json", ".js")
        skip = ("manifest.json", "contents.json", "textures_list.json", "languages.json", "item_texture.json",
                "terrain_texture.json", "sound_definitions.json", "sounds.json", "blocks.json", "pack_icon.png")
        got = []
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            for info in z.infolist():
                n = info.filename.replace("\\", "/")
                base = n.rsplit("/", 1)[-1]
                if info.is_dir() or not base.lower().endswith(keep) or base.lower() in skip or info.file_size > 20_000_000:
                    continue
                if base.lower().endswith(".json") and not any(k in n.lower() for k in
                                                             ("/items/", "/attachables/", "/models/", "/animations/", "/particles/", "/entity/", "/entities/")) \
                        and not base.lower().endswith((".geo.json", ".animation.json", ".particle.json")):
                    continue
                data = z.read(info)
                if base.lower().endswith((".mcpack", ".mcaddon", ".zip")):
                    continue
                folder = n.rsplit("/", 2)[-2] if n.count("/") >= 1 else ""
                # ชื่อซ้ำกันคนละโฟลเดอร์ (items/x.json กับ attachables/x.json) → เติมชื่อโฟลเดอร์นำหน้า / _2 (ไม่ทับกัน)
                entry = self.add_file(base, data, save=False, conflict="rename", hint=folder)
                if entry.get("skipped"):
                    continue
                low = n.lower()
                if entry["kind"] == "image":                      # รู้จากโฟลเดอร์ในแพ็กว่าเป็นรูปอะไร (แม่นกว่าเดาจากขนาด)
                    if "/particle" in low:
                        entry["role"] = "particle_texture"
                    elif "/textures/items/" in low or "/textures/item/" in low:
                        entry["role"] = "icon"
                    elif "/textures/ui/" in low:
                        entry["role"] = "reference"
                    elif any(k in low for k in ("/textures/entity/", "/textures/attachables/", "/textures/models/")):
                        entry["role"] = "texture"
                entry["note"] = f"จากในแพ็ก: {n}"[:300]
                got.append(entry)
                if len(got) >= limit:
                    break
        self.save()
        return got

    def add_file(self, name: str, content: bytes, save: bool = True, conflict: str = "replace", hint: str = "") -> dict:
        """conflict: replace = ทับ (แก้ไฟล์ในตัวแก้โค้ด) · rename = ชื่อซ้ำก็ตั้งชื่อใหม่ ไม่ทับ (โยนไฟล์เข้า) · skip = ซ้ำแล้วข้าม
        hint = ชื่อโฟลเดอร์ต้นทาง (โยนทั้งโฟลเดอร์) ใช้ตั้งชื่อใหม่ เช่น sword/texture.png ชนกัน → sword_texture.png"""
        name = Path(name).name
        if name.lower().endswith((".mcaddon", ".mcpack", ".zip")) and save:
            entries = self.add_archive(name, content)
            return {"name": name, "role": "archive", "kind": "archive", "summary": f"แตกได้ {len(entries)} ไฟล์", "archive": entries}
        name = re.sub(r"[<>:\"/\\|?*]", "_", name)
        renamed = ""
        if conflict != "replace" and (self.input_dir / name).exists():
            new, same = free_name(self.input_dir, name, content, hint)
            old = next((f for f in self.data["files"] if f["name"] == (new if same else name)), None)
            if (same or conflict == "skip") and old:
                return {**old, "skipped": "same" if same else "exists"}
            if new != name:
                renamed, name = name, new
        dst = self.input_dir / name
        dst.write_bytes(content)
        info = assets.analyze(dst)
        entry = {"name": name, "role": info["role"], "kind": info["kind"], "info": info["info"],
                 "summary": info["summary"], "note": "", "size": len(content)}
        self.data["files"] = [f for f in self.data["files"] if f["name"] != name] + [entry]
        if save:
            self.save()
        if renamed:
            entry["renamed_from"] = renamed          # (ตัวเดียวกับใน data["files"] — add_archive แก้ role/note ต่อได้)
        return entry

    def import_path(self, path: Path) -> list[dict]:
        """เพิ่มไฟล์จากเครื่อง (ทั้งไฟล์เดียวหรือทั้งโฟลเดอร์ — ใช้ตอนทดสอบ)"""
        path = Path(path)
        got = []
        for f in ([path] if path.is_file() else [p for p in path.rglob("*") if p.is_file()]):
            got.append(self.add_file(f.name, f.read_bytes()))
        return got

    def set_file(self, name: str, role: str | None = None, note: str | None = None) -> None:
        for f in self.data["files"]:
            if f["name"] == name:
                if role is not None and role in assets.ROLES:
                    f["role"] = role
                if note is not None:
                    f["note"] = note[:300]
        self.save()

    def remove_file(self, name: str) -> None:
        self.data["files"] = [f for f in self.data["files"] if f["name"] != name]
        p = self.input_dir / Path(name).name
        if p.is_file():
            p.unlink()
        self.save()

    def add_history(self, role: str, text: str) -> None:
        self.data["history"].append({"t": time.time(), "role": role, "text": text[:4000]})
        self.data["history"] = self.data["history"][-80:]
        self.save()

    def mcaddon(self) -> Path | None:
        found = sorted(self.dir.glob("*.mcaddon"), key=lambda p: p.stat().st_mtime, reverse=True)
        return found[0] if found else None

    def build_tree(self) -> list[str]:
        if not self.build_dir.is_dir():
            return []
        return sorted(p.relative_to(self.build_dir).as_posix() for p in self.build_dir.rglob("*") if p.is_file())

    def delete(self) -> None:
        shutil.rmtree(self.dir, ignore_errors=True)

    def public(self) -> dict:
        d = dict(self.data)
        d["mcaddon"] = self.mcaddon().name if self.mcaddon() else None
        d["tree"] = self.build_tree()
        d["folder"] = str(self.dir)
        return d
