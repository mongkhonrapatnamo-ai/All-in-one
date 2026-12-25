"""
vanilla.py — เอาไฟล์ player ของเกม (vanilla) จากเกมที่ติดตั้งในเครื่องนี้
================================================================
ตู้เสื้อผ้าต้องแก้ไฟล์ player ของเกม (เพิ่มชุดเข้าไป) -> ต้องเริ่มจากไฟล์ของเกมเวอร์ชันที่ใช้อยู่จริง
  [1] หาเกม: <ไดรฟ์>:\\XboxGames\\Minecraft for Windows\\Content\\data  (หรือที่ตั้งใน config: minecraft_install)
  [2] อ่าน __brarchive (ไฟล์รวมของเกม) -> player.json / player.entity.json / player.render_controllers.json
      เลือกเวอร์ชันใหม่สุดที่มีไฟล์นั้น
  [3] เก็บสำรองไว้ที่ data/vanilla/ — เกมหาไม่เจอก็ยังใช้ของที่เก็บไว้ได้
      (ถ้าไม่เคยเจอเลย ใช้ไฟล์ที่แนบมากับโปรแกรม app/templates/vanilla)
"""
import json
import re
import string
import struct
from pathlib import Path

from common import APP, DATA, load_json_safe, log, write_json

CACHE = DATA / "vanilla"
BUNDLED = APP / "templates" / "vanilla"
WANT = {  # ชื่อไฟล์ที่เก็บ: (bp/rp, ไฟล์ archive, ชื่อในนั้น)
    "player.bp.json": ("behavior_packs", "entities.brarchive", "player.json"),
    "player.entity.json": ("resource_packs", "entity.brarchive", "player.entity.json"),
    "player.render_controllers.json": ("resource_packs", "render_controllers.brarchive",
                                       "player.render_controllers.json"),
}


def find_install(conf=None):
    if conf and conf.get("minecraft_install"):
        p = Path(conf["minecraft_install"])
        for c in (p, p / "Content", p / "Content" / "data", p / "data"):
            if (c / "behavior_packs").is_dir() and (c / "resource_packs").is_dir():
                return c
    last = (load_json_safe(CACHE / "VERSION.json", {}) or {}).get("game")   # ที่เคยเจอครั้งก่อน (เร็ว)
    if last and (Path(last) / "behavior_packs").is_dir():
        return Path(last)
    for letter in string.ascii_uppercase:
        for name in ("Minecraft for Windows", "Minecraft"):
            c = Path(f"{letter}:\\XboxGames\\{name}\\Content\\data")
            try:
                if (c / "behavior_packs").is_dir():
                    return c
            except OSError:
                continue
    return None


def read_brarchive(path):
    """ไฟล์ .brarchive -> {ชื่อ: bytes}"""
    b = Path(path).read_bytes()
    if len(b) < 16:
        return {}
    count, _ver = struct.unpack_from("<II", b, 8)
    base = 16 + 256 * count
    out = {}
    for i in range(count):
        o = 16 + 256 * i
        n = b[o]
        name = b[o + 1:o + 1 + n].decode("utf-8", errors="replace")
        off, size = struct.unpack_from("<II", b, o + 248)
        out[name] = b[base + off: base + off + size]
    return out


def _ver_key(name):
    m = re.fullmatch(r"vanilla_(\d+(?:\.\d+)*)", name)
    return tuple(int(x) for x in m.group(1).split(".")) if m else None


def sync_from_game(conf=None):
    """อ่านไฟล์จากเกม -> data/vanilla (คืนข้อความสรุป หรือ None ถ้าหาเกมไม่เจอ)"""
    data = find_install(conf)
    if not data:
        return None
    got = {}
    for out_name, (side, arc, inner) in WANT.items():
        folders = []
        for p in (data / side).iterdir():
            k = _ver_key(p.name)
            if k:
                folders.append((k, p))
        folders.sort(reverse=True)
        folders.append(((0,), data / side / "vanilla"))
        for k, folder in folders:
            a = folder / "__brarchive" / arc
            if not a.exists():
                continue
            try:
                files = read_brarchive(a)
            except (OSError, struct.error):
                continue
            if inner in files:
                try:
                    obj = json.loads(files[inner].decode("utf-8-sig"))
                except ValueError:
                    continue
                write_json(CACHE / out_name, obj)
                got[out_name] = folder.name
                break
    if got:
        write_json(CACHE / "VERSION.json", {"game": str(data), "files": got})
        log.info("อ่านไฟล์ player ของเกมแล้ว: %s", ", ".join(f"{k}<-{v}" for k, v in got.items()))
    return got


def load(conf=None):
    """คืน dict {ชื่อไฟล์: object} — ลองจากเกมก่อน ไม่ได้ก็ใช้ที่เก็บไว้"""
    try:
        sync_from_game(conf)
    except Exception as e:                       # เกมเปลี่ยนรูปแบบไฟล์ -> ใช้ของเดิม
        log.warning("อ่านไฟล์จากเกมไม่สำเร็จ (%s) — ใช้ไฟล์ที่เก็บไว้", e)
    out = {}
    for name in WANT:
        obj = load_json_safe(CACHE / name, None) or load_json_safe(BUNDLED / name, None)
        if obj is None:
            raise RuntimeError(f"ไม่มีไฟล์ {name} ของเกม — ตู้เสื้อผ้าใช้ไม่ได้")
        out[name] = obj
    return out
