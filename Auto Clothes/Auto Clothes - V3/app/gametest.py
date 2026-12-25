"""
gametest.py — ปุ่ม "ทดสอบในเกม": สร้างโลกใหม่ที่มีแอดออนล่าสุดอยู่ข้างใน แล้วเปิด Minecraft
================================================================
  [1] หาโฟลเดอร์ของเกม (com.mojang) อัตโนมัติ — ทำใหม่ทุกครั้ง ย้ายเครื่อง/ย้ายโฟลเดอร์ก็ยังเจอ
  [2] ปิด Minecraft (ถ้าเปิดอยู่) — ให้เกมโหลดแอดออนใหม่จริง ๆ ไม่ใช้ของเก่าที่จำไว้
  [3] ลบของเก่า: โลกทดสอบเก่าที่โปรแกรมนี้สร้าง + แอดออนตัวเดียวกันที่ติดตั้งไว้ (เทียบ UUID)
      (ไม่แตะโลกอื่น/แอดออนอื่นของคุณเลย)
  [4] สร้างโลกใหม่: แบนราบ, Creative, เปิด cheats, กลางวันตลอด, ไม่มี experiments
      + ใส่แอดออนไว้ในโลก -> ไฟล์ .mcworld -> เปิดไฟล์ = เกม import เอง
  [5] เครื่องมือ NBT เล็ก ๆ (แก้ไฟล์ level.dat ของโลก)
"""
import io
import json
import os
import random
import shutil
import struct
import subprocess
import time
import zipfile
from pathlib import Path

from common import APP, load_json_safe, log, output_dir
import builder

MARKER = "addonweb_test.json"          # ไฟล์ป้ายในโลกทดสอบ -> รู้ว่าลบได้
MC_PROCS = ("Minecraft.Windows.exe",)


# ─────────────────────────────────────────────────────────────
# [1] หาโฟลเดอร์เกม
# ─────────────────────────────────────────────────────────────
def mojang_roots(conf):
    """ทุกโฟลเดอร์ com.mojang ที่มีในเครื่อง (Shared + ของแต่ละบัญชี + เวอร์ชันเก่า UWP)"""
    roots = []
    if conf.get("minecraft_folder"):
        p = Path(conf["minecraft_folder"])
        if p.is_dir():
            roots.append(p)
    base = Path(os.environ.get("APPDATA", "")) / "Minecraft Bedrock" / "Users"
    if base.is_dir():
        for u in base.iterdir():
            p = u / "games" / "com.mojang"
            if p.is_dir():
                roots.append(p)
    uwp = (Path(os.environ.get("LOCALAPPDATA", "")) / "Packages" / "Microsoft.MinecraftUWP_8wekyb3d8bbwe" /
           "LocalState" / "games" / "com.mojang")
    if uwp.is_dir():
        roots.append(uwp)
    seen, out = set(), []
    for r in roots:
        k = str(r.resolve()).lower()
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def paths_info(conf):
    roots = mojang_roots(conf)
    worlds = [str(r / "minecraftWorlds") for r in roots if (r / "minecraftWorlds").is_dir()]
    return {"com_mojang": [str(r) for r in roots], "worlds": worlds, "running": minecraft_running(),
            "found": bool(roots)}


# ─────────────────────────────────────────────────────────────
# [2] Minecraft เปิดอยู่ไหม / ปิดเกม
# ─────────────────────────────────────────────────────────────
def _quiet():
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    return {"startupinfo": si, "creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}


def minecraft_running():
    try:
        r = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, encoding="utf-8",
                           errors="replace", timeout=10, **_quiet())
        out = (r.stdout or "").lower()
        return any(n.lower() in out for n in MC_PROCS)
    except Exception:
        return False


def close_minecraft():
    for n in MC_PROCS:
        try:
            subprocess.run(["taskkill", "/IM", n, "/F", "/T"], capture_output=True, timeout=15, **_quiet())
        except Exception:
            pass
    for _ in range(40):
        if not minecraft_running():
            time.sleep(1.0)                    # รอเกมปล่อยไฟล์
            log.info("ปิด Minecraft แล้ว")
            return True
        time.sleep(0.25)
    return False


# ─────────────────────────────────────────────────────────────
# [3] ลบของเก่า
# ─────────────────────────────────────────────────────────────
def _our_uuids():
    st = builder.load_state()
    return {st["bp_header"], st["rp_header"]}


def _is_our_test_world(w, uuids):
    if (w / MARKER).exists():
        return True
    try:
        name = (w / "levelname.txt").read_text("utf-8", errors="replace").strip()
    except OSError:
        return False
    if not name.startswith("AutoClothes V3 Test"):
        return False
    packs = load_json_safe(w / "world_behavior_packs.json", []) or []
    return any(isinstance(p, dict) and p.get("pack_id") in uuids for p in packs)


def cleanup_old(conf):
    """ลบโลกทดสอบเก่า + แอดออนนี้ที่ติดตั้งค้างไว้ — คืนรายการที่ลบ"""
    uuids = _our_uuids()
    removed = []
    for root in mojang_roots(conf):
        wd = root / "minecraftWorlds"
        if wd.is_dir():
            for w in wd.iterdir():
                if w.is_dir() and _is_our_test_world(w, uuids):
                    shutil.rmtree(w, ignore_errors=True)
                    removed.append(f"โลกทดสอบเก่า: {w.name}")
        for sub in ("behavior_packs", "resource_packs", "development_behavior_packs", "development_resource_packs"):
            d = root / sub
            if not d.is_dir():
                continue
            for p in d.iterdir():
                m = load_json_safe(p / "manifest.json", None) if p.is_dir() else None
                if isinstance(m, dict) and isinstance(m.get("header"), dict) and m["header"].get("uuid") in uuids:
                    shutil.rmtree(p, ignore_errors=True)
                    removed.append(f"แอดออนเก่า: {sub}/{p.name}")
    for r in removed:
        log.info("ลบ %s", r)
    return removed


# ─────────────────────────────────────────────────────────────
# [5] NBT (little-endian) — พอสำหรับแก้ level.dat
# ─────────────────────────────────────────────────────────────
def _r(f, t):
    if t == 1: return struct.unpack("<b", f.read(1))[0]
    if t == 2: return struct.unpack("<h", f.read(2))[0]
    if t == 3: return struct.unpack("<i", f.read(4))[0]
    if t == 4: return struct.unpack("<q", f.read(8))[0]
    if t == 5: return struct.unpack("<f", f.read(4))[0]
    if t == 6: return struct.unpack("<d", f.read(8))[0]
    if t == 7:
        n = struct.unpack("<i", f.read(4))[0]
        return f.read(n)
    if t == 8:
        n = struct.unpack("<H", f.read(2))[0]
        return f.read(n).decode("utf-8")
    if t == 9:
        et = f.read(1)[0]
        n = struct.unpack("<i", f.read(4))[0]
        return ["list", et, [_r(f, et) for _ in range(n)]]
    if t == 10:
        d = []
        while True:
            tt = f.read(1)[0]
            if tt == 0:
                return d
            nl = struct.unpack("<H", f.read(2))[0]
            d.append([tt, f.read(nl).decode("utf-8"), _r(f, tt)])
    if t == 11:
        n = struct.unpack("<i", f.read(4))[0]
        return ["ia", list(struct.unpack(f"<{n}i", f.read(4 * n)))]
    if t == 12:
        n = struct.unpack("<i", f.read(4))[0]
        return ["la", list(struct.unpack(f"<{n}q", f.read(8 * n)))]
    raise ValueError(f"NBT tag {t}")


def _w(f, t, v):
    if t == 1: f.write(struct.pack("<b", v))
    elif t == 2: f.write(struct.pack("<h", v))
    elif t == 3: f.write(struct.pack("<i", v))
    elif t == 4: f.write(struct.pack("<q", v))
    elif t == 5: f.write(struct.pack("<f", v))
    elif t == 6: f.write(struct.pack("<d", v))
    elif t == 7:
        f.write(struct.pack("<i", len(v)))
        f.write(v)
    elif t == 8:
        b = v.encode("utf-8")
        f.write(struct.pack("<H", len(b)))
        f.write(b)
    elif t == 9:
        _, et, items = v
        f.write(bytes([et]))
        f.write(struct.pack("<i", len(items)))
        for it in items:
            _w(f, et, it)
    elif t == 10:
        for tt, name, val in v:
            f.write(bytes([tt]))
            nb = name.encode("utf-8")
            f.write(struct.pack("<H", len(nb)))
            f.write(nb)
            _w(f, tt, val)
        f.write(b"\x00")
    elif t == 11:
        f.write(struct.pack("<i", len(v[1])))
        f.write(struct.pack(f"<{len(v[1])}i", *v[1]))
    elif t == 12:
        f.write(struct.pack("<i", len(v[1])))
        f.write(struct.pack(f"<{len(v[1])}q", *v[1]))


def _set(comp, name, t, val):
    for e in comp:
        if e[1] == name:
            e[0], e[2] = t, val
            return
    comp.append([t, name, val])


def make_level_dat(level_name):
    raw = (APP / "templates" / "world" / "level.dat").read_bytes()
    ver, ln = struct.unpack_from("<II", raw)
    f = io.BytesIO(raw[8:8 + ln])
    rt = f.read(1)[0]
    nl = struct.unpack("<H", f.read(2))[0]
    rname = f.read(nl).decode("utf-8")
    root = _r(f, rt)
    _set(root, "LevelName", 8, level_name)
    _set(root, "GameType", 3, 1)              # Creative
    _set(root, "Generator", 3, 2)             # โลกแบนราบ
    _set(root, "commandsEnabled", 1, 1)
    _set(root, "cheatsEnabled", 1, 1)
    _set(root, "Time", 4, 6000)               # เที่ยงวัน
    _set(root, "dodaylightcycle", 1, 0)
    _set(root, "doweathercycle", 1, 0)
    _set(root, "domobspawning", 1, 0)         # ไม่มีมอนเกิดเอง (เสกเองได้)
    _set(root, "LastPlayed", 4, int(time.time()))
    _set(root, "RandomSeed", 4, random.randint(1, 2 ** 62))
    _set(root, "currentTick", 4, 0)
    _set(root, "SpawnX", 3, 0)
    _set(root, "SpawnY", 3, 32767)
    _set(root, "SpawnZ", 3, 0)
    for e in root:                            # ปิด experiments ทั้งหมด (ไม่ขึ้นเตือน "experimental")
        if e[1] == "experiments" and e[0] == 10:
            for x in e[2]:
                if x[0] == 1:
                    x[2] = 0
    out = io.BytesIO()
    out.write(bytes([rt]))
    nb = rname.encode("utf-8")
    out.write(struct.pack("<H", len(nb)))
    out.write(nb)
    _w(out, rt, root)
    payload = out.getvalue()
    return struct.pack("<II", ver, len(payload)) + payload


# ─────────────────────────────────────────────────────────────
# [4] สร้างโลก + เปิดเกม
# ─────────────────────────────────────────────────────────────
def make_world(conf):
    """สร้าง output/test_world/*.mcworld จากแอดออนล่าสุด — คืน Path"""
    out = output_dir(conf)
    bp = out / builder.pack_folder_name(conf, "BP")
    rp = out / builder.pack_folder_name(conf, "RP")
    if not (bp / "manifest.json").exists() or not (rp / "manifest.json").exists():
        raise RuntimeError("ยังไม่มีแอดออน — กดสร้างแอดออนก่อน")
    bph = json.loads((bp / "manifest.json").read_text("utf-8"))["header"]
    rph = json.loads((rp / "manifest.json").read_text("utf-8"))["header"]
    ver = ".".join(map(str, bph["version"]))
    name = f"AutoClothes V3 Test {conf['addon_name']} v{ver}"
    dest_dir = out / "test_world"
    dest_dir.mkdir(parents=True, exist_ok=True)
    for old in dest_dir.glob("*.mcworld"):     # เก็บแค่อันล่าสุด
        try:
            old.unlink()
        except OSError:
            pass
    dest = dest_dir / f"AutoClothesV3_Test_v{ver}.mcworld"
    tmp = dest.with_name(dest.name + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("level.dat", make_level_dat(name))
        z.writestr("levelname.txt", name)
        z.writestr("world_behavior_packs.json", json.dumps([{"pack_id": bph["uuid"], "version": bph["version"]}]))
        z.writestr("world_resource_packs.json", json.dumps([{"pack_id": rph["uuid"], "version": rph["version"]}]))
        z.writestr(MARKER, json.dumps({"made_by": "AutoClothesV3", "version": ver, "time": time.time()}))
        import settings
        if settings.WORLD_ICON.exists():                       # รูปหน้าปกโลก = ไอคอนแอดออนที่ตั้งในเว็บ
            z.write(settings.WORLD_ICON, "world_icon.jpeg")
        for src, sub in ((bp, "behavior_packs"), (rp, "resource_packs")):
            for f in sorted(src.rglob("*")):
                if f.is_file():
                    z.write(f, f"{sub}/{src.name}/{f.relative_to(src).as_posix()}")
    os.replace(tmp, dest)
    log.info("สร้างโลกทดสอบ: %s", dest.name)
    return dest, name


def play(conf, close_game=True):
    """ทั้งหมดในปุ่มเดียว — คืน dict สรุป"""
    running = minecraft_running()
    if running:
        if not close_game:
            raise RuntimeError("Minecraft เปิดอยู่ — ต้องปิดก่อน (เซฟงานในเกมก่อนนะ)")
        if not close_minecraft():
            raise RuntimeError("ปิด Minecraft ไม่สำเร็จ — ปิดเองแล้วกดใหม่")
    removed = cleanup_old(conf)
    world, name = make_world(conf)
    os.startfile(str(world))                   # เปิดเกม + import โลก
    log.info("เปิด Minecraft พร้อมโลก '%s' — ในเกมกด Play แล้วเลือกโลกนี้ (อยู่บนสุด)", name)
    return {"world": name, "removed": removed, "closed_game": running}
