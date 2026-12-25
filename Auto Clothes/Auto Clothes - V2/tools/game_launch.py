# -*- coding: utf-8 -*-
"""
game_launch.py - เอาแอดออนเข้าโลกทดสอบอัตโนมัติ + export .mcworld + เข้าเกม (19 ก.ย. 2026)
================================================================================
ยกวิธีมาจาก Auto Addon Injector v5 (D:\\Test Addon Project\\auto_addon_injector.py):
  1) โลกแม่แบบ  <Auto Clothes>\\World\\   (level.dat + db  — ก๊อปมาจาก Test Addon Project ครั้งแรก)
  2) ล้าง behavior_packs/ resource_packs/ ในโลก แล้วก๊อปแพ็กที่ต้องใช้เข้าไป
     + เขียน world_behavior_packs.json / world_resource_packs.json  (ตัวแรกในลิสต์ = อยู่ "บนสุด" ในเกม)
  3) บวมเลข version ของแพ็กต้นฉบับ +1 ทุกครั้ง (กันเกมใช้สำเนาเก่าที่ cache ไว้ตาม uuid+version)
  4) เปิด Creative / cheats / experiments ใน level.dat (ถ้ามี nbtlib)
  5) แพ็กโลกเป็น  <Auto Clothes>\\Map\\World.mcworld  (เก็บสำรอง 5 ไฟล์)
  6) เข้าเกม = ปิด Minecraft ที่เปิดค้าง (ถ้าสั่ง) แล้ว os.startfile(World.mcworld) -> เกม import โลกให้เอง

ใช้จาก Wardrobe Studio (ปุ่มขวาบน) หรือพิมพ์เอง:
    python tools\\game_launch.py --addon "D:\\Auto Clothes\\Wardrobe-EpicFight" [--with "D:\\...\\EpicFight"] [--play]
"""

from __future__ import annotations

import io
import json
import os
import shutil
import struct
import subprocess
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TOOLS_DIR.parent
DEFAULT_TEMPLATE_SRC = Path(r"D:\Test Addon Project\World")   # ที่มาของโลกแม่แบบ (ก๊อปครั้งแรก)
MAX_BACKUPS = 5
MC_PROCS = ("Minecraft.Windows.exe",)

# ── (25 ก.ย. 2026) ไฟล์ต้นทางของตู้เสื้อผ้า ไม่ต้องเข้าเกม ──────────────────────
# โหมดคู่ / แอดออนเดียว: build ก๊อปรูป/โมเดลต้นทางของชุดไปเป็น "ไฟล์ช่องเสียบ" แล้ว
#   (textures/wardrobe/*.png, models/entity/wardrobe_cK.geo.json) ในเกมไม่มีอะไรอ้างถึงตัวต้นทางเลย
#   ตัวต้นทางมีไว้ให้โปรแกรม build ใหม่เท่านั้น -> ไม่ต้องแพ็กเข้าโลก/.mcaddon
#   (ลดขนาดแพ็ก ~3 MB + ไม่มี geometry ลอย ๆ ที่มี bone ชื่อ head/body/root อยู่ในเกม)
# โหมดปกติ/โหมดแทรก ใช้ตัวต้นทางตรง ๆ ใน render controller -> ต้องแพ็กเหมือนเดิม
WARDROBE_SOURCE_PREFIXES = ("textures/entity/", "models/entity/")
# (8 ต.ค.) + wardrobe_armor (เกราะนูนตามอก) — ลืมใส่ = ไฟล์ไม่เข้าโลก/.mcaddon แต่ player.entity.json อ้างถึง -> เกมซ่อนตัวผู้เล่นทั้งตัว
#   ของที่ build สร้างใน models/entity/ ต้องอยู่ในลิสต์นี้เสมอ (companion_mode._check_shipped_geometry ตรวจให้ตอน build)
WARDROBE_OUTPUT_PREFIXES = ("textures/wardrobe/", "models/entity/wardrobe_c", "models/entity/wardrobe_placeholders",
                            "models/entity/wardrobe_armor")


def wardrobe_source_files(addon_dir):
    """ไฟล์ต้นทางของชุดที่ไม่ต้องเข้าเกม — คืน set ของ path ใน RP (แบบ a/b.png) ว่างถ้าไม่ใช่โหมดคู่/แอดออนเดียว"""
    try:
        data = json.loads((Path(addon_dir) / "wardrobe.json").read_text(encoding="utf-8-sig"))
    except Exception:
        return set()
    if not data.get("companion"):
        return set()
    out = set()
    for f in data.get("owned_files") or []:
        f = str(f).replace("\\", "/")
        if f.startswith(WARDROBE_SOURCE_PREFIXES) and not f.startswith(WARDROBE_OUTPUT_PREFIXES):
            out.add(f)
    return out


def _copy_ignore(base, skip):
    """ignore ของ copytree: ของเดิม (__pycache__ / .bbmodel / _work) + ไฟล์ต้นทางของตู้"""
    pat = shutil.ignore_patterns("__pycache__", "*.bbmodel", "_work")
    base = Path(base)

    def ign(dirpath, names):
        out = set(pat(dirpath, names))
        if skip:
            rel = Path(dirpath).relative_to(base).as_posix()
            for n in names:
                if (n if rel == "." else f"{rel}/{n}") in skip:
                    out.add(n)
        return out
    return ign


def _log_default(msg):
    print(msg)


# ── ตั้งค่า ─────────────────────────────────────────────────────────────────

def game_cfg(cfg):
    """อ่าน/เติมค่าเริ่มต้นของส่วน game ใน config.json (แก้ dict ที่ส่งมาโดยตรง)"""
    g = cfg.setdefault("game", {})
    g.setdefault("world_template", str(ROOT_DIR / "World"))
    g.setdefault("map_dir", str(ROOT_DIR / "Map"))
    g.setdefault("auto_inject", False)      # build เสร็จแล้วยัดเข้าโลก + export ให้เลย (ไม่เปิดเกม)
    g.setdefault("bump_version", True)      # บวม version ของแพ็กต้นฉบับทุกครั้งที่เข้าโลก
    g.setdefault("extra_addons", [])        # แอดออนอื่นที่ให้ยัดเข้าโลกด้วย (นอกจากตู้เสื้อผ้า + Epic Fight ของโหมดคู่)
    g.setdefault("close_minecraft", True)   # เข้าเกม = ปิด Minecraft ที่เปิดค้างก่อน
    return g


def ensure_template(world_dir, log=_log_default):
    """โลกแม่แบบต้องมี level.dat — ถ้ายังไม่มีก๊อปจาก Test Addon Project"""
    world_dir = Path(world_dir)
    if (world_dir / "level.dat").exists():
        return True
    if DEFAULT_TEMPLATE_SRC.exists() and (DEFAULT_TEMPLATE_SRC / "level.dat").exists():
        world_dir.mkdir(parents=True, exist_ok=True)
        for item in DEFAULT_TEMPLATE_SRC.iterdir():
            if item.name in ("behavior_packs", "resource_packs"):
                continue
            dst = world_dir / item.name
            if item.is_dir():
                shutil.copytree(item, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(item, dst)
        log(f"[WORLD] ก๊อปโลกแม่แบบจาก {DEFAULT_TEMPLATE_SRC} -> {world_dir}")
        return True
    log(f"[WORLD] ไม่มีโลกแม่แบบ ({world_dir}\\level.dat) — วางโฟลเดอร์โลก Bedrock (level.dat + db) ไว้ที่นั่นก่อน")
    return False


# ── manifest ─────────────────────────────────────────────────────────────────

def read_manifest(pack_dir):
    mp = Path(pack_dir) / "manifest.json"
    if not mp.exists():
        return None
    try:
        return json.loads(mp.read_text(encoding="utf-8-sig"))
    except Exception:
        return None


def pack_type(manifest):
    for m in manifest.get("modules", []):
        t = str(m.get("type", "")).lower()
        if t in ("data", "script"):
            return "data"
        if t == "resources":
            return "resources"
    return "data"


def addon_packs(addon_dir):
    """โฟลเดอร์แอดออน (มี BP/ RP/ หรือเป็นแพ็กเดี่ยวที่มี manifest) -> [(pack_dir, manifest)]"""
    addon_dir = Path(addon_dir)
    out = []
    for cand in (addon_dir / "BP", addon_dir / "RP", addon_dir):
        m = read_manifest(cand)
        if m and cand not in [c for c, _ in out]:
            out.append((cand, m))
    return out


def _parse_version(v):
    if isinstance(v, list) and len(v) >= 3:
        try:
            return [int(v[0]), int(v[1]), int(v[2])]
        except Exception:
            pass
    return [1, 0, 0]


def bump_versions(pack_dirs, log=_log_default):
    """บวม patch version (+1) ใน manifest ต้นฉบับของทุกแพ็กที่ให้มา + แก้ dependencies ที่ชี้หากันให้ตรง"""
    docs, uuid_new, changes = {}, {}, []
    for pd in pack_dirs:
        mp = Path(pd) / "manifest.json"
        data = read_manifest(pd)
        if not data:
            continue
        h = data.setdefault("header", {})
        old = _parse_version(h.get("version"))
        new = [old[0], old[1], old[2] + 1]
        h["version"] = new
        for mod in data.get("modules") or []:
            if isinstance(mod, dict) and mod.get("version") is not None:
                mod["version"] = list(new)
        if h.get("uuid"):
            uuid_new[h["uuid"]] = new
        docs[mp] = data
        changes.append((h.get("name", Path(pd).name), old, new))
    for mp, data in docs.items():
        for dep in data.get("dependencies") or []:
            if isinstance(dep, dict) and dep.get("uuid") in uuid_new:
                dep["version"] = list(uuid_new[dep["uuid"]])
        mp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    for name, old, new in changes:
        log(f"[VERSION] {name}: {'.'.join(map(str, old))} -> {'.'.join(map(str, new))}")
    return changes


# ── โลก ─────────────────────────────────────────────────────────────────────

def _write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")


def inject(addon_dirs, world_dir, log=_log_default, clean=True):
    """ยัดแอดออน (ตามลำดับ: ตัวแรก = อยู่บนสุดในเกม) เข้าโลก แล้วเขียน world_*_packs.json ใหม่ทั้งหมด"""
    world_dir = Path(world_dir)
    bp_dir, rp_dir = world_dir / "behavior_packs", world_dir / "resource_packs"
    if clean:
        for d in (bp_dir, rp_dir):
            if d.exists():
                shutil.rmtree(d, ignore_errors=True)
    bp_dir.mkdir(parents=True, exist_ok=True)
    rp_dir.mkdir(parents=True, exist_ok=True)
    bp_list, rp_list, names = [], [], []
    for ad in addon_dirs:
        ad = Path(ad)
        packs = addon_packs(ad)
        if not packs:
            log(f"[SKIP] ไม่มี manifest.json ใน {ad}")
            continue
        for pd, m in packs:
            kind = pack_type(m)
            h = m.get("header", {})
            uuid, ver = h.get("uuid", ""), _parse_version(h.get("version"))
            dest_root = rp_dir if kind == "resources" else bp_dir
            dest = dest_root / f"{ad.name}_{'RP' if kind == 'resources' else 'BP'}"
            if dest.exists():
                shutil.rmtree(dest, ignore_errors=True)
            skip = wardrobe_source_files(ad) if kind == "resources" else set()
            shutil.copytree(pd, dest, ignore=_copy_ignore(pd, skip))
            if skip:
                log(f"[SKIP] ไม่เอาไฟล์ต้นทางของตู้เข้าโลก {len(skip)} ไฟล์ (build ก๊อปไปเป็นไฟล์ช่องเสียบแล้ว)")
            entry = {"pack_id": uuid, "version": ver}
            (rp_list if kind == "resources" else bp_list).append(entry)
            names.append(f"{h.get('name', ad.name)} ({'RP' if kind == 'resources' else 'BP'} v{'.'.join(map(str, ver))})")
            log(f"[INJECT] {h.get('name', ad.name)} -> {dest.relative_to(world_dir)}")
    _write_json(world_dir / "world_behavior_packs.json", bp_list)
    _write_json(world_dir / "world_resource_packs.json", rp_list)
    rp_names = [n for n in names if "(RP" in n]
    log(f"[LIST] RP บนสุด = {rp_names[0] if rp_names else '-'}  (ลำดับใน world_resource_packs.json: ตัวแรก = บนสุด)")
    return names


def patch_world_settings(world_dir, log=_log_default):
    """Creative + cheats + experiments ทั้งหมด (ต้องมี nbtlib — ไม่มีก็ข้าม)"""
    level = Path(world_dir) / "level.dat"
    if not level.exists():
        return False
    try:
        import nbtlib
    except ImportError:
        log("[PATCH] ไม่มี nbtlib — ข้าม (pip install nbtlib ถ้าอยากให้เปิด cheats/experiments อัตโนมัติ)")
        return False
    try:
        with open(level, "rb") as f:
            ver, _ = struct.unpack_from("<II", f.read(8))
            nbt = nbtlib.File.parse(io.BytesIO(f.read()), byteorder="little")
        nbt["GameType"] = nbtlib.Int(1)
        nbt["commandsEnabled"] = nbtlib.Byte(1)
        exp = dict(nbt.get("experiments", nbtlib.Compound({})))
        for k in ("beta_apis", "upcoming_creator_features", "holiday_creator_features", "data_driven_items",
                  "data_driven_biomes", "experimental_molang_features", "gametest", "cameras",
                  "vanilla_experiments", "experiments_ever_used", "saved_with_toggled_experiments"):
            exp[k] = nbtlib.Byte(1)
        nbt["experiments"] = nbtlib.Compound(exp)
        buf = io.BytesIO()
        nbt.write(buf, byteorder="little")
        payload = buf.getvalue()
        with open(level, "wb") as f:
            f.write(struct.pack("<II", ver, len(payload)))
            f.write(payload)
        log("[PATCH] Creative | cheats | experiments เปิดครบ")
        return True
    except Exception as e:
        log(f"[PATCH] ไม่สำเร็จ: {e}")
        return False


def export_mcworld(world_dir, map_dir, log=_log_default):
    world_dir, map_dir = Path(world_dir), Path(map_dir)
    map_dir.mkdir(parents=True, exist_ok=True)
    out = map_dir / "World.mcworld"
    if out.exists():
        bd = map_dir / "backups"
        bd.mkdir(exist_ok=True)
        shutil.copy2(out, bd / f"World_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mcworld")
        bks = sorted(bd.glob("World_*.mcworld"))
        while len(bks) > MAX_BACKUPS:
            bks.pop(0).unlink(missing_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in world_dir.rglob("*"):
            if f.is_file():
                zf.write(f, f.relative_to(world_dir))
    log(f"[EXPORT] {out} ({out.stat().st_size // 1024} KB)")
    return out


# ── Minecraft ────────────────────────────────────────────────────────────────

def _quiet_kw():
    kw = {}
    if os.name == "nt":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        kw["startupinfo"] = si
        kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return kw


def minecraft_running():
    if os.name != "nt":
        return []
    try:
        r = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, encoding="utf-8",
                           errors="replace", timeout=10, **_quiet_kw())
        out = (r.stdout or "").lower()
        return [n for n in MC_PROCS if n.lower() in out]
    except Exception:
        return []


def close_minecraft(log=_log_default):
    for n in MC_PROCS:
        try:
            subprocess.run(["taskkill", "/IM", n, "/F", "/T"], capture_output=True, timeout=15, **_quiet_kw())
        except Exception:
            pass
    for _ in range(24):
        if not minecraft_running():
            log("[PLAY] ปิด Minecraft แล้ว")
            return True
        time.sleep(0.25)
    log("[PLAY] ปิด Minecraft ไม่สำเร็จ — เปิดโลกต่อเลย")
    return False


def open_mcworld(path, log=_log_default):
    path = Path(path)
    log(f"[PLAY] เปิด {path.name} -> Minecraft (เกมจะ import โลกให้)")
    os.startfile(str(path))  # noqa: S606


# ── รวม ─────────────────────────────────────────────────────────────────────

def prepare_world(addon_dirs, g, log=_log_default):
    """บวม version -> ยัดเข้าโลก -> patch -> export  คืน path ของ .mcworld"""
    world_dir, map_dir = Path(g["world_template"]), Path(g["map_dir"])
    if not ensure_template(world_dir, log):
        raise RuntimeError(f"ไม่มีโลกแม่แบบที่ {world_dir}")
    if g.get("bump_version", True):
        pds = [pd for ad in addon_dirs for pd, _ in addon_packs(ad)]
        bump_versions(pds, log)
    inject(addon_dirs, world_dir, log)
    patch_world_settings(world_dir, log)
    return export_mcworld(world_dir, map_dir, log)


def enter_game(addon_dirs, g, log=_log_default, close=None):
    out = prepare_world(addon_dirs, g, log)
    if close is None:
        close = g.get("close_minecraft", True)
    if close and minecraft_running():
        log("[PLAY] Minecraft เปิดอยู่ — กำลังปิด")
        close_minecraft(log)
        time.sleep(0.6)
    open_mcworld(out, log)
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--addon", required=True)
    ap.add_argument("--with", dest="extra", action="append", default=[])
    ap.add_argument("--play", action="store_true")
    a = ap.parse_args()
    cfg_path = ROOT_DIR / "config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else {}
    g = game_cfg(cfg)
    dirs = [a.addon] + a.extra + list(g.get("extra_addons", []))
    if a.play:
        enter_game(dirs, g)
    else:
        prepare_world(dirs, g)
