# -*- coding: utf-8 -*-
"""
wardrobe_play.py - แพ็คตู้เสื้อผ้าเป็นแอดออน แล้วเข้าเกมให้เลย
================================================================================
ต่อ Wardrobe Studio เข้ากับ "Auto Addon Injector" (auto_addon_injector.py)
ของผู้ใช้ เพื่อให้ปุ่มเดียวจบ:

    บันทึก → สร้างไฟล์แอดออน → แพ็ค .mcaddon → ยัดเข้าโลก → เปิดเกม

ทำผ่าน CLI ของ injector (โหมดสั่งครั้งเดียว ไม่เปิด GUI ไม่วนลูป):

    python auto_addon_injector.py --add <ไฟล์.mcaddon>     แพ็คเข้าโลก + export World.mcworld
    python auto_addon_injector.py --play [--close-mc]      เปิด World.mcworld เข้าเกม

เรียกเป็น subprocess (ไม่ import) เพราะ injector ผูก BASE_DIR กับโฟลเดอร์ตัวเอง
และมีขั้นตอนติดตั้ง dependency ของมันเองตอน import
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from wardrobe_core import export_mcaddon, slugify

INJECTOR_NAME = "auto_addon_injector.py"
RUN_TIMEOUT = 900          # วินาที - โลกใหญ่ ๆ export นานได้


# ── หาตัว injector ──────────────────────────────────────────────────────────

def _candidates(cfg, root_dir):
    """โฟลเดอร์ที่น่าจะมี auto_addon_injector.py อยู่ (เรียงจากที่น่าจะใช่ก่อน)"""
    seen, out = set(), []

    def add(p):
        try:
            p = Path(p)
        except Exception:
            return
        key = str(p).lower()
        if key not in seen:
            seen.add(key)
            out.append(p)

    for value in ((cfg or {}).get("injector"), (cfg or {}).get("injector_dir")):
        if value:
            add(Path(value).parent if str(value).lower().endswith(".py") else value)
    add(root_dir)
    add(root_dir.parent)
    for r in (cfg or {}).get("roots") or []:
        add(r)
        add(Path(r).parent)
    for r in (cfg or {}).get("library_roots") or []:
        add(r)
    return out


def supports_cli(injector_py):
    """injector ตัวนี้รับคำสั่งโหมดครั้งเดียว (--add/--once/--play) ไหม

    ตัวเก่ามีแต่ GUI กับ --nogui (วนลูปไม่รู้จบ) เรียกจากที่นี่ไม่ได้
    """
    try:
        text = Path(injector_py).read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return False
    return '"--once"' in text and '"--add"' in text and '"--play"' in text


def find_injector(cfg=None, root_dir=None):
    """หาไฟล์ auto_addon_injector.py - คืน Path หรือ None

    ดูตามลำดับ: ค่าที่ตั้งไว้ใน config → โฟลเดอร์แม่ของ Auto Clothes → roots ที่ตั้งไว้
    → ไล่ดูโฟลเดอร์ชั้นเดียวใต้ไดรฟ์เดียวกัน (ที่ที่คนมักวางโปรเจกต์ไว้)
    ถ้าเจอหลายตัว เอาตัวที่รับคำสั่งโหมดครั้งเดียวได้ก่อน (ตัวเก่ามีแต่ GUI)
    """
    root_dir = Path(root_dir or Path(__file__).resolve().parent.parent)
    explicit = (cfg or {}).get("injector")
    if explicit:
        p = Path(explicit)
        if p.is_file():
            return p
        if (p / INJECTOR_NAME).is_file():
            return p / INJECTOR_NAME

    found = []
    for base in _candidates(cfg, root_dir):
        hit = base / INJECTOR_NAME
        if hit.is_file():
            if supports_cli(hit):
                return hit
            found.append(hit)

    drives, seen = [], set()
    for base in _candidates(cfg, root_dir):
        try:
            drive = Path(base).anchor
        except Exception:
            continue
        if drive and drive.lower() not in seen:
            seen.add(drive.lower())
            drives.append(Path(drive))
    for drive in drives:
        try:
            entries = sorted(d for d in drive.iterdir() if d.is_dir())
        except Exception:
            continue
        for d in entries:
            try:
                hit = d / INJECTOR_NAME
            except OSError:
                continue
            if hit.is_file():
                if supports_cli(hit):
                    return hit
                found.append(hit)
    return found[0] if found else None


def injector_info(injector_py):
    """สรุปสถานะของ injector ที่เจอ - ใช้โชว์ใน UI"""
    if not injector_py:
        return {"ok": False, "error": f"หา {INJECTOR_NAME} ไม่เจอ"}
    injector_py = Path(injector_py)
    if not injector_py.is_file():
        return {"ok": False, "error": f"ไม่เจอไฟล์: {injector_py}"}
    base = injector_py.parent
    cfg = _read_ini(base / "config.ini")
    world = base / cfg.get("world_dir", "World")
    mapd = base / cfg.get("map_dir", "Map")
    mcworld = mapd / "World.mcworld"
    if not supports_cli(injector_py):
        return {"ok": False, "path": str(injector_py), "dir": str(base), "old": True,
                "error": f"{injector_py}\nเป็น Auto Addon Injector รุ่นเก่า (ยังไม่มีโหมดสั่งครั้งเดียว "
                         "--add/--once/--play)\nชี้ไปที่ตัวที่อัปเดตแล้ว หรืออัปเดตตัวนี้ก่อน"}
    return {
        "ok": True,
        "path": str(injector_py),
        "dir": str(base),
        "addon_dir": str(base / cfg.get("addon_dir", "addon")),
        "world": str(world),
        "world_ok": world.is_dir() and (world / "level.dat").exists(),
        "mcworld": str(mcworld),
        "mcworld_ok": mcworld.exists(),
        "mcworld_size": mcworld.stat().st_size if mcworld.exists() else 0,
    }


def _read_ini(path):
    """อ่าน [paths] จาก config.ini แบบง่าย ๆ (ไม่พึ่ง configparser เพื่อกัน error แปลก ๆ)"""
    out = {}
    try:
        section = ""
        for line in Path(path).read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1].lower()
            elif section == "paths" and "=" in line and not line.startswith(("#", ";")):
                key, _, val = line.partition("=")
                out[key.strip()] = val.strip()
    except Exception:
        pass
    return out


# ── เรียก injector ──────────────────────────────────────────────────────────

def _run(injector_py, args, log):
    env = dict(os.environ)
    env["AAI_NO_RELAUNCH"] = "1"          # ห้ามแตกหน้าต่างใหม่ - เราต้องรอผล
    env["PYTHONIOENCODING"] = "utf-8"
    cmd = [sys.executable, str(injector_py), *args]
    kw = {}
    if os.name == "nt":                   # ไม่ให้หน้าต่างดำเด้ง
        kw["creationflags"] = 0x08000000
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0
        kw["startupinfo"] = si
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                             errors="replace", cwd=str(Path(injector_py).parent),
                             env=env, timeout=RUN_TIMEOUT, **kw)
    except subprocess.TimeoutExpired:
        log("warn", f"injector ใช้เวลานานเกิน {RUN_TIMEOUT} วินาที - ยกเลิก")
        return None
    for line in (res.stdout or "").splitlines():
        line = line.strip()
        if not line or line.startswith("="):
            continue
        # ตัด prefix ของ logging ออก: "2026-01-01 00:00:00,000 [INFO] ..."
        if "] " in line[:40] and line[:4].isdigit():
            line = line.split("] ", 1)[-1]
        # ข้ามเสียงรบกวนของ injector: ข้อความ setup + บรรทัด path เปล่า ๆ ที่มันพิมพ์ทิ้งท้าย
        if line.startswith(("Setup --", "[FILE]", "[DIR]")) or (":" in line[:3] and "[" not in line):
            continue
        kind = "err" if "[ERROR]" in line or "[FAILED]" in line or "[INVALID]" in line else \
               "warn" if "[WARN]" in line else "info"
        log(kind, line)
    if res.returncode != 0:
        for line in (res.stderr or "").strip().splitlines()[-6:]:
            log("err", line)
    return res


def pack_addon(addon_dir, out_dir, name=None):
    """แพ็คแอดออนเป็น .mcaddon ลงโฟลเดอร์ที่ต้องการ - คืน Path

    ชื่อไฟล์คงที่ทุกครั้ง (slug ของชื่อโฟลเดอร์) injector จะได้รู้ว่าเป็นตัวเดิมที่อัพเดต
    ไม่ใช่แอดออนใหม่คนละตัว
    """
    addon_dir = Path(addon_dir)
    stem = slugify(name or addon_dir.name, "wardrobe")
    out = Path(out_dir) / f"{stem}.mcaddon"
    out.parent.mkdir(parents=True, exist_ok=True)
    return export_mcaddon(addon_dir, out)


def world_conflicts(world_dir, addon_dir, merged=()):
    """หาแพ็คอื่นในโลกที่ชนกับตู้เสื้อผ้าของเรา

    เคสจริงที่เจอ: โลกมีทั้งตู้เสื้อผ้าเดี่ยว ๆ และแอดออนอื่นที่ถูก "แทรก" ตู้เสื้อผ้าไว้ข้างใน
    → สคริปต์ตู้เสื้อผ้าสองชุดแย่งเขียนช่อง variant/mark_variant/skin_id เดียวกัน
      แต่จำนวนชุดไม่เท่ากัน เลขเดียวกันจึงถอดออกมาเป็นคนละชุด = "กดอันนึงได้อีกอันนึง"
    → และ player.entity.json มีได้ชุดเดียว แพ็คบนสุดชนะ อีกตัวเลยไม่ทำงาน
    """
    world_dir, addon_dir = Path(world_dir), Path(addon_dir)
    mine = {f"{addon_dir.name}_BP".lower(), f"{addon_dir.name}_RP".lower()}
    # แอดออนที่ตั้ง «รวมแอดออน» ไว้แล้ว = ตั้งใจให้อยู่ด้วยกัน ไม่ต้องเตือน
    for entry in merged or ():
        base = Path(entry["path"] if isinstance(entry, dict) else entry).name.lower()
        if base:
            mine |= {f"{base}_bp", f"{base}_rp"}
    wardrobes, players = [], []
    for sub, marker, bucket in (("behavior_packs", "scripts/cosmetics.js", wardrobes),
                                ("resource_packs", "entity/player.entity.json", players)):
        base = world_dir / sub
        if not base.is_dir():
            continue
        for pack in sorted(base.iterdir()):
            if not pack.is_dir() or pack.name.lower() in mine:
                continue
            if (pack / marker).exists():
                bucket.append(pack.name)
    return {"wardrobes": wardrobes, "players": players}


def pack_and_play(addon_dir, injector_py, play=True, close_mc=False, log=None):
    """แพ็ค .mcaddon → ยัดเข้าโลกของ injector → (ถ้าขอ) เปิดเกมให้เลย

    log(kind, msg) - kind = ok | info | warn | err
    คืน dict: {"ok", "mcaddon", "mcworld", "played", "error"}
    """
    lines = []
    log = log or (lambda kind, msg: lines.append((kind, msg)))
    info = injector_info(injector_py)
    if not info["ok"]:
        return {"ok": False, "error": info["error"]}
    if not info["world_ok"]:
        return {"ok": False,
                "error": f"โฟลเดอร์โลกของ injector ยังไม่พร้อม (ไม่มี level.dat)\n{info['world']}"}

    mcaddon = pack_addon(addon_dir, info["addon_dir"])
    log("ok", f"แพ็ค {mcaddon.name} ({mcaddon.stat().st_size // 1024} KB) → {info['addon_dir']}")

    args = ["--add", str(mcaddon)]
    if play:
        args.append("--play")
        if close_mc:
            args.append("--close-mc")
    log("info", "ยัดแอดออนเข้าโลก…" + (" แล้วเปิดเกม" if play else ""))
    res = _run(injector_py, args, log)
    if res is None:
        return {"ok": False, "error": "injector ไม่ตอบ (timeout)", "mcaddon": str(mcaddon)}
    if res.returncode != 0:
        return {"ok": False, "mcaddon": str(mcaddon),
                "error": f"injector จบด้วย error (code {res.returncode}) - ดูรายละเอียดในบันทึกการทำงาน"}

    merged = []
    try:
        from wardrobe_core import WardrobeData, data_path_for
        merged = WardrobeData.load(data_path_for(addon_dir)).merge_with
    except Exception:
        pass
    clash = world_conflicts(info["world"], addon_dir, merged)
    if clash["wardrobes"]:
        log("warn", "⚠ โลกนี้มีตู้เสื้อผ้าอีกชุดอยู่ด้วย: " + ", ".join(clash["wardrobes"])
                    + "\n   สองตู้จะแย่งช่อง variant/mark_variant/skin_id กัน → กดชุดนึงแล้วได้อีกชุด"
                    + "\n   ให้เหลือตู้เดียวในโลก (เอาแพ็คนั้นออก หรือเลิกใช้ตู้ของเรา)")
    elif merged:
        log("info", "แพ็คนี้รวมไฟล์ผู้เล่นของ " + ", ".join(Path(str(e)).name for e in merged)
                    + " ไว้แล้ว → ในเกมต้องวางแพ็คตู้เสื้อผ้าไว้ **บนสุด** ของรายการ"
                      " (Resource Packs และ Behavior Packs) ไม่งั้นของเขาจะทับตู้")
    elif clash["players"]:
        log("warn", "⚠ โลกนี้มีแพ็คอื่นที่แทนที่ player.entity.json ด้วย: " + ", ".join(clash["players"])
                    + "\n   มีได้ชุดเดียว แพ็คบนสุดชนะ → ถ้าอยากใช้คู่กัน ให้ตั้ง «รวมแอดออน» "
                      "ในแท็บ «🤝 ใช้ร่วมกับแอดออนอื่น» แล้ววางตู้เสื้อผ้าไว้บนสุด")

    mcworld = Path(info["mcworld"])
    out = {"ok": True, "mcaddon": str(mcaddon), "mcworld": str(mcworld),
           "played": bool(play), "log": lines, "conflicts": clash}
    if mcworld.exists():
        log("ok", f"โลกพร้อมแล้ว: {mcworld}  ({mcworld.stat().st_size // 1024} KB)")
    if play:
        log("ok", "เปิด Minecraft ให้แล้ว - ในเกมกดที่โลกที่เพิ่ง import เข้ามาได้เลย")
    return out
