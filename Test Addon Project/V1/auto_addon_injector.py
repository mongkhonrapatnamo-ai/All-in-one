# -*- coding: utf-8 -*-
"""
Auto Addon Injector for Minecraft Bedrock  v5.0
================================================
PORTABLE -- copy just this ONE file anywhere and run it.
On first run it creates all folders and helper files automatically.

Features:
  - GUI window with drag & drop
  - Start / Stop / Reset / Clean controls
  - Profile system (save & load addon sets)
  - Conflict detection (UUID duplicates)
  - Addon validation before inject
  - Version update detection
  - Auto-backup, Creative mode, All Experiments

Usage:
  python auto_addon_injector.py            # launch GUI
  python auto_addon_injector.py --nogui    # command-line watcher
  python auto_addon_injector.py --reset    # re-inject all from done/
  python auto_addon_injector.py --clean    # wipe ALL addons
  python auto_addon_injector.py --setup    # re-create helper files only
"""

import sys
import io
import os
import json
import time
import stat
import base64
import struct
import shutil
import zipfile
import logging
import hashlib
import argparse
import threading
import subprocess
import configparser
from queue import Queue, Empty
from datetime import datetime
from pathlib import Path
import tempfile

# ── NO CONSOLE WINDOW (Windows) ───────────────────────────────────────────────
# ทุก subprocess ต้องไม่เด้งหน้าต่างดำ ไม่งั้นตอน obfuscate หลายไฟล์
# จะมี cmd กระพริบรัวๆ ทีละไฟล์

_CREATE_NO_WINDOW   = 0x08000000
_DETACHED_PROCESS   = 0x00000008
_IS_WIN             = os.name == "nt"


def _quiet(kw):
    """ใส่ flag ไม่ให้ subprocess เปิดหน้าต่าง console"""
    if _IS_WIN:
        kw["creationflags"] = kw.get("creationflags", 0) | _CREATE_NO_WINDOW
        if kw.pop("_hide_startup", True):
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = 0                      # SW_HIDE
            kw.setdefault("startupinfo", si)
    return kw


def run_quiet(cmd, **kw):
    """subprocess.run ที่ไม่เด้งหน้าต่าง console"""
    return subprocess.run(cmd, **_quiet(kw))


def popen_quiet(cmd, **kw):
    """subprocess.Popen ที่ไม่เด้งหน้าต่าง console"""
    return subprocess.Popen(cmd, **_quiet(kw))


def _pythonw_path():
    """หา pythonw.exe (ตัวรันแบบไม่มี console) คู่กับ python.exe ที่ใช้อยู่"""
    if not _IS_WIN:
        return None
    exe = Path(sys.executable)
    if exe.name.lower().startswith("pythonw"):
        return exe                       # ไม่มี console อยู่แล้ว
    for cand in (exe.with_name("pythonw.exe"),
                 exe.parent / "Scripts" / "pythonw.exe"):
        if cand.exists():
            return cand
    return None


_CLI_FLAGS = ("--nogui", "--reset", "--clean", "--setup", "-h", "--help")


def _relaunch_windowless():
    """เปิดใหม่ด้วย pythonw.exe เพื่อไม่ให้มีหน้าต่าง cmd ค้างอยู่หลังโปรแกรม

    ข้ามถ้า: ไม่ใช่ Windows / รัน pythonw อยู่แล้ว / เป็นโหมด command-line /
    ถูก build เป็น .exe แล้ว / ตั้ง AAI_NO_RELAUNCH=1 ไว้
    """
    if not _IS_WIN or getattr(sys, "frozen", False):
        return
    if os.environ.get("AAI_NO_RELAUNCH") == "1":
        return
    if any(a in _CLI_FLAGS for a in sys.argv[1:]):
        return                            # โหมด CLI ต้องเห็น output
    exe = Path(sys.executable)
    if exe.name.lower().startswith("pythonw"):
        return                            # ไม่มี console อยู่แล้ว
    pyw = _pythonw_path()
    if pyw is None:
        return                            # ไม่มี pythonw — ปล่อยให้รันแบบเดิม

    try:
        env = dict(os.environ)
        env["AAI_NO_RELAUNCH"] = "1"      # กันวนซ้ำ
        popen_quiet(
            [str(pyw), str(Path(__file__).resolve()), *sys.argv[1:]],
            cwd=str(Path(__file__).resolve().parent),
            env=env,
            creationflags=_DETACHED_PROCESS,
            close_fds=True)
    except Exception:
        return                            # เปิดไม่ได้ก็รันต่อแบบมี console
    sys.exit(0)


# เรียกเฉพาะตอนถูกรันตรงๆ — ถ้าถูก import เป็น module ห้าม relaunch/exit
if __name__ == "__main__":
    _relaunch_windowless()


# ── AUTO-INSTALL DEPENDENCIES ─────────────────────────────────────────────────

def _dep_splash(total):
    """หน้าต่างเล็กๆ บอกความคืบหน้าตอนติดตั้ง dependency ครั้งแรก

    ใช้ tkinter ล้วน (มากับ Python) เพราะตอนนี้ customtkinter อาจยังไม่ถูกติดตั้ง
    คืน (window, label) หรือ (None, None) ถ้าสร้างไม่ได้
    """
    try:
        import tkinter as tk
        w = tk.Tk()
        w.title("Auto Addon Injector")
        w.geometry("400x130")
        w.resizable(False, False)
        w.configure(bg="#0d1117")
        try:
            w.attributes("-topmost", True)
        except Exception:
            pass
        tk.Label(w, text="Auto Addon Injector", bg="#0d1117", fg="#1f6feb",
                 font=("Segoe UI", 13, "bold")).pack(pady=(20, 2))
        tk.Label(w, text=f"กำลังติดตั้งส่วนเสริมที่จำเป็น {total} รายการ",
                 bg="#0d1117", fg="#8b949e",
                 font=("Segoe UI", 9)).pack()
        lbl = tk.Label(w, text="...", bg="#0d1117", fg="#c9d1d9",
                       font=("Consolas", 9))
        lbl.pack(pady=(8, 0))
        w.update()
        return w, lbl
    except Exception:
        return None, None


def _ensure_deps():
    """ติดตั้ง dependencies ที่ขาดอยู่อัตโนมัติ"""
    required = [
        ("nbtlib",         "nbtlib"),
        ("tkinterdnd2",    "tkinterdnd2"),
        ("customtkinter",  "customtkinter"),
        ("PIL",            "pillow"),
    ]
    missing = []
    for import_name, pip_name in required:
        try:
            __import__(import_name)
        except ImportError:
            missing.append((import_name, pip_name))

    if not missing:
        return

    # ถ้ารันแบบไม่มี console ต้องมีหน้าต่างบอก ไม่งั้นผู้ใช้เห็นจอว่างเปล่าเป็นนาที
    windowless = _IS_WIN and Path(sys.executable).name.lower().startswith("pythonw")
    win, lbl = _dep_splash(len(missing)) if windowless else (None, None)

    def say(msg, end="\n"):
        if lbl is not None:
            try:
                lbl.config(text=msg)
                win.update()
                return
            except Exception:
                pass
        print(msg, end=end, flush=True)

    say(f"[SETUP] กำลังติดตั้ง {len(missing)} package(s): "
        f"{', '.join(p for _, p in missing)} ...")
    for import_name, pip_name in missing:
        say(f"  pip install {pip_name} ...", end=" ")
        result = run_quiet(
            [sys.executable, "-m", "pip", "install", pip_name, "-q"],
            capture_output=True)
        if result.returncode == 0:
            say(f"  {pip_name}  ✓")
        else:
            say(f"  {pip_name}  ✗ ล้มเหลว")
            if lbl is None:
                print(result.stderr.decode(errors="replace"))

    if win is not None:
        try:
            win.destroy()
        except Exception:
            pass

_ensure_deps()

# ─────────────────────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).parent
# ลำดับแอดออนที่ผู้ใช้ลากจัดไว้ในแท็บ Addon Manager (แยกตามโลก)
ADDON_ORDER_FILE = BASE_DIR / ".addon_order.json"

# ── SETUP FILES ───────────────────────────────────────────────────────────────

SETUP_FILES = {
    "config.ini": """\
[paths]
addon_dir = addon
world_dir = World
map_dir = Map

[settings]
poll_seconds = 3
move_to_done = true
auto_export_mcworld = true
windows_notification = true
auto_backup = true
max_backups = 5
auto_start_watcher = false

[ui]
theme = Blue Dark
""",
    "README.txt": """\
Auto Addon Injector v5.0 - Minecraft Bedrock
============================================

QUICK START
-----------
Double-click START.vbs  <-- opens the app with NO console window.
(START_WATCHER.bat also works; START_CONSOLE.bat keeps the console
 open so you can read errors if the app fails to start.)

Drag .mcpack / .mcaddon / .zip files onto the Drop Zone in the GUI.

TIP: to make the app open with no console when you double-click the
.py file itself, rename it to auto_addon_injector.pyw

PROFILES
--------
Save the current set of addons as a named profile.
Switch between profiles with one click.

MOVING TO ANOTHER COMPUTER
---------------------------
Copy ONLY auto_addon_injector.py to any folder.
Run it -- everything is created automatically.
""",
    # ตัวเปิดหลัก — ไม่มีหน้าต่าง cmd โผล่เลยแม้แต่แวบเดียว
    "START.vbs": """\
' Auto Addon Injector - silent launcher (no console window at all)
Option Explicit
Dim sh, fso, base, script, q, target
Set sh  = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

q      = Chr(34)
base   = fso.GetParentFolderName(WScript.ScriptFullName)
script = fso.BuildPath(base, "auto_addon_injector.py")
sh.CurrentDirectory = base

If Not fso.FileExists(script) Then
    MsgBox "auto_addon_injector.py not found in:" & vbCrLf & base, 16, _
           "Auto Addon Injector"
    WScript.Quit 1
End If

target = q & script & q

On Error Resume Next

' pythonw.exe = Python with no console window
sh.Run "pythonw.exe " & target, 0, False
If Err.Number = 0 Then WScript.Quit 0
Err.Clear

' fallback: py launcher in windowed mode
sh.Run "py.exe -w " & target, 0, False
If Err.Number = 0 Then WScript.Quit 0
Err.Clear

' last resort: python.exe with the window hidden
sh.Run "python.exe " & target, 0, False
If Err.Number = 0 Then WScript.Quit 0

MsgBox "Python not found on this computer." & vbCrLf & vbCrLf & _
       "Install it from https://python.org and tick the" & vbCrLf & _
       "Add Python to PATH  checkbox during setup.", 16, "Auto Addon Injector"
""",
    "START_WATCHER.bat": """\
@echo off
rem เปิดโปรแกรมแบบไม่มีหน้าต่าง cmd ค้าง
rem (ถ้าอยากให้ไม่มีแม้แต่แวบเดียว ให้ดับเบิลคลิก START.vbs แทน)
cd /d "%~dp0"

where pythonw >nul 2>&1
if not errorlevel 1 (
    start "" pythonw "auto_addon_injector.py"
    exit /b
)

where python >nul 2>&1
if errorlevel 1 (
    echo.
    echo ERROR: ไม่พบ Python -- ดาวน์โหลดได้ที่ https://python.org
    echo        ตอนติดตั้งอย่าลืมติ๊ก "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

start "" python "auto_addon_injector.py"
exit /b
""",
    "START_CONSOLE.bat": """\
@echo off
rem โหมดมี console -- ไว้ดู error ตอนโปรแกรมเปิดไม่ขึ้น
title Auto Addon Injector - console mode
cd /d "%~dp0"
set AAI_NO_RELAUNCH=1
python "auto_addon_injector.py"
echo.
echo ---- โปรแกรมปิดแล้ว (exit code %errorlevel%) ----
pause
""",
}

SETUP_DIRS = ["addon", "addon/done", "World", "Map", "profiles"]


def setup_first_run(force=False):
    created = []
    for d in SETUP_DIRS:
        p = BASE_DIR / d
        if not p.exists():
            p.mkdir(parents=True, exist_ok=True)
            created.append(f"[DIR]  {d}/")
    for filename, content in SETUP_FILES.items():
        p = BASE_DIR / filename
        # ตัวเปิด (.bat/.vbs) อัปเดตทับเสมอ เพื่อให้ได้เวอร์ชันล่าสุด
        # ไฟล์อื่นเขียนเฉพาะตอนยังไม่มี หรือสั่ง --setup
        always_update = filename.endswith((".bat", ".vbs"))
        if not p.exists() or force or always_update:
            p.write_text(content, encoding="utf-8")
            created.append(f"[FILE] {filename}")
    if created:
        print("=" * 48)
        print("Setup -- created:")
        for item in created:
            print(" ", item)
        print("=" * 48)
    return len(created) > 0


# ── CONFIG ────────────────────────────────────────────────────────────────────

def load_config():
    cfg = configparser.ConfigParser()
    cfg.read(BASE_DIR / "config.ini", encoding="utf-8")
    return cfg

def _p(cfg, key, fallback): return BASE_DIR / cfg.get("paths", key, fallback=fallback)
def _b(cfg, key, fallback): return cfg.getboolean("settings", key, fallback=fallback)
def _i(cfg, key, fallback): return cfg.getint("settings", key, fallback=fallback)


# ── HELPERS ───────────────────────────────────────────────────────────────────

def file_hash(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def load_processed(path):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}

def save_processed(path, data):
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")

def ensure_json_list(path):
    if path.exists():
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(d, list):
                return d
        except Exception:
            pass
    return []

def write_json(path, data):
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")

def read_manifest(pack_dir):
    mp = pack_dir / "manifest.json"
    if not mp.exists():
        return None
    try:
        return json.loads(mp.read_text(encoding="utf-8"))
    except Exception:
        return None

def get_pack_type(manifest):
    for m in manifest.get("modules", []):
        t = m.get("type", "").lower()
        if t in ("data", "script"):
            return "data"
        if t == "resources":
            return "resources"
    return "data"

def force_rmtree(path, attempts=6, delay=0.4):
    """ลบโฟลเดอร์แบบทนทานบน Windows

    shutil.rmtree ธรรมดามักพังเพราะ:
      - ไฟล์ติดแอตทริบิวต์ read-only (ลบไม่ได้จนกว่าจะปลดก่อน)
      - ไฟล์ถูกล็อกชั่วคราวโดย OneDrive / antivirus / ตัว indexer
    ตัวนี้ปลด read-only ให้อัตโนมัติ แล้ว retry หลายรอบเผื่อ lock หลุด
    คืน True ถ้าลบสำเร็จ (หรือโฟลเดอร์ไม่มีอยู่แล้ว)
    """
    path = Path(path)
    if not path.exists():
        return True

    def _onerror(func, p, exc_info):
        # ปลด read-only แล้วลองใหม่ (เคสที่พบบ่อยสุดบน Windows)
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except Exception:
            pass

    for i in range(attempts):
        try:
            shutil.rmtree(path, onerror=_onerror)
        except Exception:
            pass
        if not path.exists():
            return True
        if i < attempts - 1:
            time.sleep(delay)      # ให้ AV/OneDrive ปล่อย lock
    return not path.exists()


def copy_tree_overwrite(src, dst):
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.rglob("*"):
        rel = item.relative_to(src)
        target = dst / rel
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)


# ── VALIDATE ADDON ────────────────────────────────────────────────────────────

def validate_addon(zip_path):
    """
    Returns (ok: bool, warnings: list[str], packs: list[dict])
    packs = [{"name", "uuid", "version", "type"}, ...]
    """
    warnings = []
    packs = []

    if not zipfile.is_zipfile(zip_path):
        return False, ["Not a valid zip/mcaddon file"], []

    extract_dir = Path(tempfile.mkdtemp(prefix="mcaddon_v_"))
    try:
        with zipfile.ZipFile(zip_path, "r") as z:
            z.extractall(extract_dir)

        # Find all manifest.json files
        manifests = list(extract_dir.rglob("manifest.json"))
        if not manifests:
            return False, ["No manifest.json found inside the addon"], []

        seen_uuids = {}
        for mp in manifests:
            try:
                m = json.loads(mp.read_text(encoding="utf-8"))
            except Exception:
                warnings.append(f"Could not parse {mp.name}")
                continue

            header = m.get("header", {})
            uuid    = header.get("uuid", "")
            version = header.get("version", [0, 0, 0])
            name    = header.get("name", "Unknown")
            min_eng = header.get("min_engine_version", [0, 0, 0])
            pack_type = get_pack_type(m)

            if not uuid:
                warnings.append(f"'{name}' has no UUID in manifest")
            else:
                if uuid in seen_uuids:
                    warnings.append(f"UUID conflict: '{name}' and '{seen_uuids[uuid]}' share the same UUID!")
                else:
                    seen_uuids[uuid] = name

            if not header.get("name"):
                warnings.append(f"Pack at {mp.parent.name} has no name in manifest")

            packs.append({
                "name": name,
                "uuid": uuid,
                "version": version,
                "type": pack_type,
                "min_engine": min_eng,
            })

        return True, warnings, packs

    finally:
        shutil.rmtree(extract_dir, ignore_errors=True)


# ── PATCH WORLD ───────────────────────────────────────────────────────────────

def patch_world_settings(log, world_dir):
    level_dat = world_dir / "level.dat"
    if not level_dat.exists():
        return
    try:
        import nbtlib
    except ImportError:
        log("[PATCH] nbtlib not installed")
        return
    try:
        with open(level_dat, "rb") as f:
            header = f.read(8)
            ver, _ = struct.unpack_from("<II", header)
            nbt = nbtlib.File.parse(io.BytesIO(f.read()), byteorder="little")

        nbt["GameType"]        = nbtlib.Int(1)
        nbt["commandsEnabled"] = nbtlib.Byte(1)

        # Enable ALL known Minecraft Bedrock experiments
        existing = dict(nbt.get("experiments", nbtlib.Compound({})))
        existing.update({
            # Script / API
            "beta_apis":                      nbtlib.Byte(1),
            # Creator features
            "upcoming_creator_features":      nbtlib.Byte(1),
            "holiday_creator_features":       nbtlib.Byte(1),
            "data_driven_items":              nbtlib.Byte(1),
            "data_driven_biomes":             nbtlib.Byte(1),
            "experimental_molang_features":   nbtlib.Byte(1),
            # GameTest / Cameras
            "gametest":                       nbtlib.Byte(1),
            "cameras":                        nbtlib.Byte(1),
            # Vanilla experiments (1.21+)
            "vanilla_experiments":            nbtlib.Byte(1),
            # Markers — ต้องมีเพื่อให้ Minecraft ยอมรับ
            "experiments_ever_used":          nbtlib.Byte(1),
            "saved_with_toggled_experiments": nbtlib.Byte(1),
        })
        nbt["experiments"] = nbtlib.Compound(existing)

        buf = io.BytesIO()
        nbt.write(buf, byteorder="little")
        payload = buf.getvalue()
        with open(level_dat, "wb") as f:
            f.write(struct.pack("<II", ver, len(payload)))
            f.write(payload)

        log("[PATCH] Creative | Cheats ON | All Experiments ON")
    except Exception as e:
        log(f"[PATCH] Failed: {e}")


# ── OBFUSCATION ───────────────────────────────────────────────────────────────

import re as _re

# ── JS Obfuscator runtime detection (Node.js หรือ Deno) ──────────────────────
_JS_RUNTIME_CHECKED = False
_JS_RUNTIME         = None   # "node" | "deno" | None

_OBF_OPTIONS = {           # javascript-obfuscator options
    "compact":                    "true",
    "stringArray":                "true",
    "stringArrayEncoding":        "['rc4']",
    "stringArrayThreshold":       "1",
    "renameGlobals":              "false",
    "identifierNamesGenerator":   "'hexadecimal'",
    "selfDefending":              "false",
}


def _detect_js_runtime() -> "str | None":
    """ตรวจหา Node.js หรือ Deno — คืน 'node', 'deno' หรือ None (ตรวจครั้งเดียว)"""
    global _JS_RUNTIME_CHECKED, _JS_RUNTIME
    if _JS_RUNTIME_CHECKED:
        return _JS_RUNTIME
    _JS_RUNTIME_CHECKED = True

    # ── ลอง Node.js ─────────────────────────────────────────────────────
    try:
        r = run_quiet(["node", "--version"], capture_output=True, timeout=5,
                           encoding="utf-8", errors="replace")
        if r.returncode == 0:
            chk = run_quiet(["node", "-e", "require('javascript-obfuscator')"],
                                 capture_output=True, timeout=10,
                                 encoding="utf-8", errors="replace")
            if chk.returncode != 0:
                run_quiet(["npm", "install", "-g", "javascript-obfuscator"],
                               capture_output=True, timeout=120,
                               encoding="utf-8", errors="replace")
                chk = run_quiet(["node", "-e", "require('javascript-obfuscator')"],
                                     capture_output=True, timeout=10,
                                     encoding="utf-8", errors="replace")
            if chk.returncode == 0:
                _JS_RUNTIME = "node"
                return "node"
    except Exception:
        pass

    # ── ลอง Deno (ปลอดภัยกว่า Node — sandbox by default) ────────────────
    try:
        r = run_quiet(["deno", "--version"], capture_output=True, timeout=5,
                           encoding="utf-8", errors="replace")
        if r.returncode == 0:
            _JS_RUNTIME = "deno"
            return "deno"
    except Exception:
        pass

    _JS_RUNTIME = None
    return None


def _check_node_obfuscator() -> bool:
    return _detect_js_runtime() is not None


def _obfuscate_js_node(f: Path) -> bool:
    """Obfuscate ไฟล์ JS ผ่าน Node.js หรือ Deno — คืน True ถ้าสำเร็จ"""
    runtime = _detect_js_runtime()
    if runtime is None:
        return False

    fp = json.dumps(str(f))
    opts = ",".join(f"{k}:{v}" for k, v in _OBF_OPTIONS.items())

    if runtime == "node":
        script = (
            f"const o=require('javascript-obfuscator'),"
            f"fs=require('fs'),"
            f"src=fs.readFileSync({fp},'utf8'),"
            f"res=o.obfuscate(src,{{{opts}}});"
            f"fs.writeFileSync({fp},res.getObfuscatedCode(),'utf8');"
        )
        try:
            r = run_quiet(["node", "-e", script],
                               capture_output=True, timeout=60,
                               encoding="utf-8", errors="replace")
            return r.returncode == 0
        except Exception:
            return False

    else:  # deno
        err_log = Path(tempfile.gettempdir()) / "deno_obf_error.txt"
        tmp_clean  = Path(tempfile.mktemp(suffix="_clean.js"))
        tmp_out    = Path(tempfile.mktemp(suffix="_obf.js"))
        tmp_script = Path(tempfile.mktemp(suffix=".mjs"))
        try:
            # ── Python อ่านไฟล์ + strip BOM ทุกรูปแบบ ──────────────────
            raw = f.read_bytes()
            if raw[:3] == b'\xef\xbb\xbf':               # UTF-8 BOM
                src = raw[3:].decode("utf-8", errors="ignore")
            elif raw[:2] in (b'\xff\xfe', b'\xfe\xff'):  # UTF-16 (auto LE/BE)
                src = raw.decode("utf-16", errors="ignore")
            else:
                try:
                    src = raw.decode("utf-8", errors="ignore")
                except Exception:
                    src = raw.decode("latin-1", errors="ignore")
            # ลบ null byte และ replacement char ที่ทำให้ JS parser พัง
            src = src.replace('\x00', '').replace('�', '')
            # เขียน temp ที่สะอาด (UTF-8 ล้วน ไม่มี BOM)
            tmp_clean.write_text(src, encoding="utf-8")

            # ── Deno script อ่าน clean file → obfuscate → เขียน out ─────
            fc = json.dumps(str(tmp_clean))
            fo = json.dumps(str(tmp_out))
            deno_script = (
                "try {\n"
                "  const mod = await import('npm:javascript-obfuscator');\n"
                "  const obfuscator = mod.default || mod;\n"
                f"  const src = await Deno.readTextFile({fc});\n"
                f"  const res = obfuscator.obfuscate(src, {{{opts}}});\n"
                f"  await Deno.writeTextFile({fo}, res.getObfuscatedCode());\n"
                "} catch(e) {\n"
                "  console.error('DENO_OBF_ERROR:', e.message || e);\n"
                "  Deno.exit(1);\n"
                "}\n"
            )
            tmp_script.write_text(deno_script, encoding="utf-8")

            r = run_quiet(
                ["deno", "run",
                 "--allow-read", "--allow-write", "--allow-net", "--allow-env",
                 "--no-check", str(tmp_script)],
                capture_output=True, timeout=180,
                encoding="utf-8", errors="replace")

            if r.returncode == 0 and tmp_out.exists():
                # เขียนผลลัพธ์กลับไปยังไฟล์ต้นฉบับ (UTF-8 ไม่มี BOM)
                f.write_text(tmp_out.read_text(encoding="utf-8"), encoding="utf-8")
                return True
            else:
                err_log.write_text(
                    (r.stdout + "\n" + r.stderr).strip(),
                    encoding="utf-8", errors="replace")
                return False
        except Exception as e:
            err_log.write_text(str(e), encoding="utf-8", errors="replace")
            return False
        finally:
            for t in (tmp_clean, tmp_out, tmp_script):
                t.unlink(missing_ok=True)


def _obfuscate_js(src: str) -> str:
    """
    Fallback Python: ลบ comment + minify + hex-encode string literals
    ข้าม import/export เพราะ Minecraft resolve module path แบบ static
    (hex-escape ใน import path ทำให้เกมโหลด script ไม่ได้)
    """
    # ── Phase 1: ลบ comments ─────────────────────────────────────────────
    buf = []
    i, n = 0, len(src)
    in_sl = in_dl = in_tl = in_blk = False

    while i < n:
        c = src[i]; nx = src[i + 1] if i + 1 < n else ""
        if not (in_sl or in_dl or in_tl):
            if not in_blk and c == '/' and nx == '*':
                in_blk = True; i += 2; continue
            if in_blk:
                if c == '*' and nx == '/':
                    in_blk = False; i += 2; buf.append(' ')
                else:
                    i += 1
                continue
            if c == '/' and nx == '/':
                while i < n and src[i] != '\n': i += 1
                continue
        if not in_blk:
            if   c == "'" and not in_dl and not in_tl: in_sl = not in_sl
            elif c == '"' and not in_sl and not in_tl: in_dl = not in_dl
            elif c == '`' and not in_sl and not in_dl: in_tl = not in_tl
            elif c == '\\' and (in_sl or in_dl or in_tl):
                buf.append(c + nx); i += 2; continue
        buf.append(c); i += 1
    no_comments = "".join(buf)

    # ── Phase 2: encode strings ทีละบรรทัด (ข้าม import/export) ──────────
    out = []
    in_import_block = False   # สำหรับ multi-line import { ... } from "..."
    for raw in no_comments.splitlines():
        line = raw.strip()
        if not line:
            continue

        # ตรวจ import/export (รวม multi-line)
        is_import = bool(_re.match(r'(import|export)(\s|\s*{|\s*\*|\s*\()', line))
        is_from   = bool(_re.search(r'\bfrom\s+[\'"]', line))

        if is_import or in_import_block:
            out.append(line)
            # เปิด/ปิด multi-line block
            if is_import and '{' in line and '}' not in line and not is_from:
                in_import_block = True
            if in_import_block and is_from:
                in_import_block = False
            continue

        # encode string literals ในบรรทัดนี้
        res = []
        j, m = 0, len(line)
        while j < m:
            ch = line[j]
            if ch == '`':                           # template literal → pass-through
                res.append(ch); j += 1; continue
            if ch in ('"', "'"):
                quote = ch; res.append(quote); j += 1
                while j < m:
                    sc = line[j]
                    if sc == '\\' and j + 1 < m:
                        res.append(line[j] + line[j + 1]); j += 2; continue
                    if sc == quote:
                        res.append(quote); j += 1; break
                    res.append(f'\\x{ord(sc):02x}'); j += 1
                continue
            res.append(ch); j += 1
        out.append("".join(res))

    return "\n".join(out)


def _obfuscate_json(src: str) -> str:
    """
    Minify + unicode-escape ทุก character ใน JSON strings (keys + values)
    เช่น  "format_version" → "format..."
    Minecraft parse ได้ปกติตาม JSON spec แต่คนอ่านไม่ออก
    """
    try:
        data = json.loads(src)
    except Exception:
        return src

    # serialize compact ก่อน
    compact = json.dumps(data, ensure_ascii=False, separators=(",", ":"))

    # unicode-encode ทุก char ภายใน string literal
    result = []
    i, n = 0, len(compact)
    while i < n:
        c = compact[i]
        if c == '"':
            result.append('"')
            i += 1
            while i < n:
                sc = compact[i]
                if sc == '\\' and i + 1 < n:   # escape sequence → คงไว้
                    result.append(compact[i] + compact[i + 1])
                    i += 2
                    continue
                if sc == '"':                   # ปิด string
                    result.append('"')
                    i += 1
                    break
                result.append(f'\\u{ord(sc):04x}')
                i += 1
        else:
            result.append(c)
            i += 1

    return ''.join(result)   # ถ้า parse ไม่ได้ให้คืนค่าเดิม


# ไฟล์ที่ข้ามไม่ obfuscate
_OBF_SKIP = {"manifest.json", "contents.json", "pack_icon.png"}
_OBF_JS   = {".js", ".ts"}
_OBF_JSON = {".json"}

# โฟลเดอร์ที่ Minecraft ใช้ parser ของตัวเอง ไม่รองรับ \uXXXX ใน JSON ได้ครบ
# → ข้าม JSON unicode-escape แต่ยัง minify (ลบ whitespace) ปกติ
_OBF_JSON_SKIP_FOLDERS = {
    "particles", "render_controllers", "materials", "shaders",
}

def _is_text_js(data: bytes) -> bool:
    """คืน True ถ้าไฟล์เป็น JS text (ไม่ใช่ binary/encrypted)

    Logic:
      1. UTF-8 strict decode → ผ่าน = text
      2. Null byte (0x00) → มีเลย = binary (JS ไม่มี null byte)
      3. Control chars (<0x09 หรือ 0x0E-0x1F) >5% → binary
      4. มี JS keyword ใน latin-1 → text
      5. >80% printable ASCII → text
    """
    if not data:
        return False
    check = data
    # strip BOM
    if check[:3] == b'\xef\xbb\xbf':
        check = check[3:]
    elif check[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return True  # UTF-16 text

    # 1. UTF-8 strict
    try:
        check[:512].decode('utf-8', errors='strict')
        return True
    except UnicodeDecodeError:
        pass

    sample = check[:512]

    # 2. null bytes → binary ชัวร์
    if sample.count(0x00) > 0:
        return False

    # 3. control chars (ยกเว้น \t=9, \n=10, \r=13)
    ctrl = sum(1 for b in sample if b < 0x09 or (0x0e <= b <= 0x1f))
    if ctrl / max(len(sample), 1) > 0.05:
        return False

    # 4. มี JS keywords → text (รองรับไฟล์ที่มี comment/string ภาษาไทย encoding อื่น)
    try:
        text = sample.decode('latin-1')
        js_hints = ('function', 'var ', 'let ', 'const ', 'return',
                    '//', '/*', 'import', 'export', '=>', 'class ')
        if any(h in text for h in js_hints):
            return True
    except Exception:
        pass

    # 5. >80% printable ASCII → น่าจะ text
    printable = sum(1 for b in sample if 0x20 <= b <= 0x7e or b in (9, 10, 13))
    return printable / max(len(sample), 1) > 0.80

def obfuscate_pack_files(pack_dest: Path, log_fn=None):
    """Walk ทุกไฟล์ใน pack_dest และ obfuscate ตามนามสกุล

    JS/TS: ต้องใช้ Node.js + javascript-obfuscator (obfuscation จริงๆ)
           ถ้าไม่มี Node.js → ข้ามไฟล์ JS ทั้งหมด (ไม่แตะ เกมไม่พัง)
    JSON:  minify ด้วย Python เสมอ (ปลอดภัย)
    """
    _log = log_fn or (lambda m: None)
    js_count = json_count = js_skip = 0
    runtime = _detect_js_runtime()

    if runtime == "node":
        _log("  [OBF] ✓ ตรวจพบ Node.js — ใช้ javascript-obfuscator")
    elif runtime == "deno":
        _log("  [OBF] ✓ ตรวจพบ Deno — ใช้ javascript-obfuscator ผ่าน npm:")
    else:
        _log("  [OBF] ⚠️  ไม่พบ Node.js / Deno — JS จะไม่ถูก obfuscate")
        _log("  [OBF] ติดตั้ง Deno ที่ https://deno.land แล้วรันใหม่")

    for f in sorted(pack_dest.rglob("*")):
        if not f.is_file():
            continue
        if f.name in _OBF_SKIP:
            continue
        suf = f.suffix.lower()
        try:
            if suf in _OBF_JS:
                raw_data = f.read_bytes()
                if not _is_text_js(raw_data):
                    _log(f"  [OBF] ข้าม {f.name} (binary/encrypted แล้ว — ไม่ต้อง obfuscate)")
                    continue
                if runtime:
                    ok = _obfuscate_js_node(f)
                    if ok:
                        js_count += 1
                    else:
                        _log(f"  [OBF] ⚠️  ล้มเหลว: {f.name} — ดู error ด้านล่าง")
                        js_skip += 1
                else:
                    js_skip += 1
            elif suf in _OBF_JSON:
                orig = f.read_text(encoding="utf-8", errors="replace")
                # ตรวจว่าอยู่ใน folder ที่ Minecraft parser ไม่รองรับ \uXXXX ไหม
                folder_name = f.parent.name.lower()
                if folder_name in _OBF_JSON_SKIP_FOLDERS:
                    # minify อย่างเดียว ไม่ unicode-escape
                    try:
                        minified = json.dumps(json.loads(orig),
                                              ensure_ascii=False, separators=(",", ":"))
                        f.write_text(minified, encoding="utf-8")
                    except Exception:
                        pass  # ถ้า parse ไม่ได้ ปล่อยไฟล์ตามเดิม
                else:
                    f.write_text(_obfuscate_json(orig), encoding="utf-8")
                json_count += 1
        except Exception as ex:
            _log(f"  [OBF] ERROR {f.name}: {ex}")

    if js_count:
        _log(f"  [OBF] ✓ JS obfuscated ({runtime}): {js_count} ไฟล์")
    if js_skip:
        _log(f"  [OBF] ⚠️  JS ที่ล้มเหลว/ข้าม: {js_skip} ไฟล์")
    if json_count:
        _log(f"  [OBF] ✓ JSON minified: {json_count} ไฟล์")


# ── UNLOCK / DEOBFUSCATE ──────────────────────────────────────────────────────

_HEXDIG = "0123456789abcdefABCDEF"

# อักขระที่ถอดออกมาแล้วอาจทำให้โครงสร้างโค้ดพัง → ไม่ถอด เก็บเป็น escape ไว้
_UNSAFE_DECODE = set("'\"`\\\n\r\t\x00")


def decode_js_escapes(text: str, safe_only: bool = True) -> str:
    """ถอด \\uXXXX / \\u{XXXX} / \\xXX ในซอร์สให้กลายเป็นตัวอักษรจริง

    safe_only=True จะไม่ถอดตัวที่ทำให้สตริง/regex พัง (quote, backslash, newline)
    นับ backslash ที่ติดกันด้วย เพื่อไม่ไปถอด \\\\u0041 ซึ่งแปลว่า backslash + 'u0041'
    """
    out = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue

        j = i
        while j < n and text[j] == "\\":
            j += 1
        run = j - i
        pairs = run // 2
        out.append("\\" * (pairs * 2))       # backslash คู่ = literal คงไว้
        i = i + pairs * 2
        if run % 2 == 0:
            continue                         # ไม่มี backslash เดี่ยวเหลือ

        # เหลือ backslash เดี่ยว 1 ตัวที่ตำแหน่ง i → ดูว่าตามด้วย u/x ไหม
        nxt = text[i + 1] if i + 1 < n else ""
        ch = None
        step = 0
        if nxt == "u" and i + 2 < n and text[i + 2] == "{":
            k = text.find("}", i + 3)
            body = text[i + 3:k] if k != -1 else ""
            if k != -1 and body and all(x in _HEXDIG for x in body):
                try:
                    ch = chr(int(body, 16)); step = (k + 1) - i
                except Exception:
                    ch = None
        elif nxt == "u":
            body = text[i + 2:i + 6]
            if len(body) == 4 and all(x in _HEXDIG for x in body):
                try:
                    ch = chr(int(body, 16)); step = 6
                except Exception:
                    ch = None
        elif nxt == "x":
            body = text[i + 2:i + 4]
            if len(body) == 2 and all(x in _HEXDIG for x in body):
                try:
                    ch = chr(int(body, 16)); step = 4
                except Exception:
                    ch = None

        if ch is not None and (not safe_only or
                               (ch not in _UNSAFE_DECODE and ch.isprintable())):
            out.append(ch)
            i += step
        else:
            out.append("\\")
            i += 1
    return "".join(out)


def _printable_ratio(s: str) -> float:
    if not s:
        return 0.0
    good = sum(1 for c in s if c.isprintable() or c in "\n\r\t")
    return good / len(s)


def _try_b64(s: str):
    """ถอด base64 ถ้าดูเป็น base64 จริงและผลลัพธ์เป็นข้อความ — ไม่ใช่คืน None"""
    t = "".join(s.split())
    if len(t) < 32 or len(t) % 4 != 0:
        return None
    if not _re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", t):
        return None
    try:
        raw = base64.b64decode(t, validate=True)
        dec = raw.decode("utf-8")
    except Exception:
        return None
    return dec if _printable_ratio(dec) > 0.9 else None


def _try_hex(s: str):
    """ถอด hex string (เช่น 48656c6c6f) ถ้าผลลัพธ์เป็นข้อความ"""
    t = "".join(s.split())
    t = t[2:] if t[:2].lower() == "0x" else t
    if len(t) < 32 or len(t) % 2 != 0:
        return None
    if not _re.fullmatch(r"[0-9a-fA-F]+", t):
        return None
    try:
        dec = bytes.fromhex(t).decode("utf-8")
    except Exception:
        return None
    return dec if _printable_ratio(dec) > 0.9 else None


def deep_decode_blob(s: str, max_layers: int = 8):
    """ถอดการเข้ารหัสซ้อนชั้น base64 / hex / \\uXXXX จนกว่าจะไม่มีอะไรถอดต่อได้

    คืน (ผลลัพธ์, รายชื่อชั้นที่ถอด) เช่น (text, ['base64', 'hex', 'unicode'])
    """
    cur = s
    layers = []
    for _ in range(max_layers):
        nxt = _try_b64(cur)
        if nxt is not None and nxt != cur:
            cur = nxt; layers.append("base64"); continue
        nxt = _try_hex(cur)
        if nxt is not None and nxt != cur:
            cur = nxt; layers.append("hex"); continue
        if "\\u" in cur or "\\x" in cur:
            nxt = decode_js_escapes(cur, safe_only=False)
            if nxt != cur and _printable_ratio(nxt) > 0.9:
                cur = nxt; layers.append("unicode"); continue
        break
    return cur, layers


def _is_probably_encoded(v: str) -> bool:
    """สตริงนี้ดูเหมือนข้อมูลที่ถูกเข้ารหัสไว้ไหม (ไม่ใช่ข้อความปกติ)"""
    if len(v) < 32 or " " in v:
        return False
    return bool(_re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", v)
                or _re.fullmatch(r"(0[xX])?[0-9a-fA-F]+", v))


def _deep_decode_json_obj(obj, hits):
    """เดินโครงสร้าง JSON แล้วถอดค่าที่ถูกเข้ารหัสซ้อนไว้"""
    if isinstance(obj, dict):
        return {k: _deep_decode_json_obj(v, hits) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_deep_decode_json_obj(v, hits) for v in obj]
    if isinstance(obj, str) and _is_probably_encoded(obj):
        dec, layers = deep_decode_blob(obj)
        if layers and dec != obj:
            hits.append(" → ".join(layers))
            return dec
    return obj


def unlock_json_text(raw: str):
    """คืน (ข้อความ JSON ที่อ่านออก, โน้ตว่าถอดอะไรไปบ้าง)

    ใช้ได้กับ manifest.json ด้วย — json.loads ถอด \\uXXXX ให้เองตาม spec
    """
    raw = raw.lstrip("﻿")
    hits = []
    try:
        data = json.loads(raw)
    except Exception:
        # parse ไม่ได้ → อย่างน้อยถอด escape ให้อ่านออก
        return decode_js_escapes(raw, safe_only=True), ["escapes (JSON เสีย)"]
    data = _deep_decode_json_obj(data, hits)
    return json.dumps(data, ensure_ascii=False, indent=2), hits


_JUNK_PAT = _re.compile(r"if\s*\(\s*false\s*\)\s*\{|=\s*undefined\s*;|=\s*null\s*;")


def looks_like_decoy(code: str) -> bool:
    """เดาว่าไฟล์นี้เป็นโค้ดขยะ/ไฟล์หลอก (ไม่ได้ถูกเรียกใช้จริง)"""
    if len(code) < 40:
        return False
    if "@minecraft/" in code:
        return False
    junk = len(_JUNK_PAT.findall(code))
    return junk >= 8 and junk * 30 > len(code) * 0.25


# ── webcrack (Node) — ตัวถอด obfuscation ระดับจริงจัง ────────────────────────

TOOLS_DIR      = BASE_DIR / ".tools" / "unlocker"
_WEBCRACK_STATE = {"ready": None}      # None=ยังไม่เช็ค, Path=พร้อม, False=ใช้ไม่ได้

_UNLOCK_PKG_JSON = '{\n  "name": "aai-unlocker",\n  "private": true,\n  "type": "module"\n}\n'

# หมายเหตุ: สคริปต์นี้เลี่ยงการใช้ backslash และ backtick ตรงๆ
# (ใช้ String.fromCharCode แทน) เพื่อให้ฝังในไฟล์ Python ได้ปลอดภัย
_UNLOCK_MJS = """import { webcrack } from 'webcrack';
import { parse } from '@babel/parser';
import _traverse from '@babel/traverse';
import _generate from '@babel/generator';
import { readFile, writeFile } from 'node:fs/promises';

const traverse = _traverse.default || _traverse;
const generate = _generate.default || _generate;
const BT = String.fromCharCode(96);
const BS = String.fromCharCode(92);
const HEXNAME = /^_0x[0-9a-f]{3,}$/i;

// รับงานเป็นชุด: argv[2]=jobs.json (รายชื่อไฟล์) argv[3]=results.json
// ทำทั้งหมดใน process เดียว เพราะเปิด node ทีละไฟล์ช้ามากเมื่อมีหลายร้อยไฟล์
const files = JSON.parse(await readFile(process.argv[2], 'utf8'));
const results = [];

for (const file of files) {
  let status = 'none';
  const note = [];
  try {
    const src = await readFile(file, 'utf8');
    let code = src;

    try {
      code = (await webcrack(src)).code;
      note.push('webcrack');
      status = 'webcrack';
    } catch (e) {
      note.push('wc-fail');
    }

    try {
      const ast = parse(code, {
        sourceType: 'unambiguous', allowReturnOutsideFunction: true,
        errorRecovery: true, plugins: ['jsx']
      });

      // template literal -> แสดงตัวอักษรจริงแทน escape
      traverse(ast, {
        TemplateElement(p) {
          const cooked = p.node.value.cooked;
          if (typeof cooked === 'string') {
            let r = cooked.split(BS).join(BS + BS);
            r = r.split(BT).join(BS + BT);
            r = r.split('${').join(BS + '${');
            p.node.value.raw = r;
          }
        }
      });

      // _0xABCDEF -> v1, v2, ... ให้อ่านง่าย
      let n = 0;
      traverse(ast, {
        Scopable(p) {
          for (const name of Object.keys(p.scope.bindings)) {
            if (!HEXNAME.test(name)) continue;
            let cand;
            do { cand = 'v' + (++n); }
            while (p.scope.hasBinding(cand) || p.scope.hasGlobal(cand));
            try { p.scope.rename(name, cand); } catch (e) {}
          }
        }
      });
      if (n) note.push('renamed:' + n);

      code = generate(ast, { jsescOption: { minimal: true }, comments: true }).code;
      status = 'webcrack';
    } catch (e) {
      note.push('parse-fail');
    }

    if (status === 'webcrack' && code && code !== src) {
      await writeFile(file, code, 'utf8');
    } else if (code === src) {
      status = 'none';
    }
  } catch (e) {
    status = 'error';
    note.push(e.message);
  }
  results.push({ p: file, s: status, n: note.join('+') });
}

await writeFile(process.argv[3], JSON.stringify(results), 'utf8');
console.log('DONE ' + results.length);
"""


def _node_available() -> bool:
    try:
        r = run_quiet(["node", "--version"], capture_output=True, timeout=10,
                      encoding="utf-8", errors="replace")
        return r.returncode == 0
    except Exception:
        return False


def ensure_webcrack(log=None, install=True):
    """เตรียมเครื่องมือ webcrack ใน .tools/unlocker — คืน Path ของ unlock.mjs หรือ None

    ติดตั้งครั้งเดียว ครั้งต่อไปใช้ของเดิม (ต้องมี Node.js + อินเทอร์เน็ตตอนติดตั้ง)
    """
    _log = log or (lambda m: None)
    cached = _WEBCRACK_STATE["ready"]
    if cached is not None:
        return cached or None

    if not _node_available():
        _log("  [UNLOCK] ไม่พบ Node.js — ถอดได้เฉพาะระดับพื้นฐาน (Python)")
        _WEBCRACK_STATE["ready"] = False
        return None

    TOOLS_DIR.mkdir(parents=True, exist_ok=True)
    script = TOOLS_DIR / "unlock.mjs"
    script.write_text(_UNLOCK_MJS, encoding="utf-8")
    (TOOLS_DIR / "package.json").write_text(_UNLOCK_PKG_JSON, encoding="utf-8")

    installed = (TOOLS_DIR / "node_modules" / "webcrack").exists()
    if not installed:
        if not install:
            _WEBCRACK_STATE["ready"] = False
            return None
        _log("  [UNLOCK] กำลังติดตั้ง webcrack (ครั้งแรกเท่านั้น ~1 นาที) ...")
        try:
            r = run_quiet(["npm", "install", "webcrack", "--no-audit", "--no-fund"],
                          cwd=str(TOOLS_DIR), capture_output=True, timeout=600,
                          encoding="utf-8", errors="replace", shell=True)
            if r.returncode != 0:
                _log(f"  [UNLOCK] ติดตั้ง webcrack ไม่สำเร็จ: "
                     f"{(r.stderr or '')[:200]}")
                _WEBCRACK_STATE["ready"] = False
                return None
        except Exception as ex:
            _log(f"  [UNLOCK] ติดตั้ง webcrack ไม่สำเร็จ: {ex}")
            _WEBCRACK_STATE["ready"] = False
            return None

        # isolated-vm = sandbox ที่ webcrack ใช้คลาย string-array (rc4)
        # npm รุ่นใหม่บล็อก install script ไว้ ต้องอนุญาตแล้ว build เอง
        for cmd in (["npm", "approve-scripts", "isolated-vm"],
                    ["npm", "rebuild", "isolated-vm"]):
            try:
                run_quiet(cmd, cwd=str(TOOLS_DIR), capture_output=True, timeout=600,
                          encoding="utf-8", errors="replace", shell=True)
            except Exception:
                pass
        _log("  [UNLOCK] ✓ ติดตั้ง webcrack เรียบร้อย")

    has_ivm = (TOOLS_DIR / "node_modules" / "isolated-vm").exists()
    _log("  [UNLOCK] ✓ พร้อมใช้ webcrack" +
         ("  (คลาย string-array ได้)" if has_ivm else
          "  (ไม่มี isolated-vm — คลาย string-array ไม่ได้)"))
    _WEBCRACK_STATE["ready"] = script
    return script


def _looks_minified(code: str) -> bool:
    """โค้ดนี้ยังเป็นบรรทัดเดียว/ยัดกันจนอ่านไม่ออกไหม"""
    if not code:
        return False
    n = len(code)
    longest = max((len(line) for line in code.splitlines()), default=n)
    nl = code.count("\n")
    return longest > 400 or (n > 800 and nl < n / 200)


def pretty_print_js_naive(code: str, indent: str = "  ") -> str:
    """จัดเรียงบรรทัด JS ด้วยการดู { } ; — ทำงานได้แม้ syntax เสีย (ไฟล์หลอก)

    หลักการสำคัญ: ใส่เฉพาะ newline + ช่องว่าง ไม่เคยลบตัวอักษรเดิม
    → ต่อให้ตรวจ string ผิด เนื้อหาก็ยังครบ (แค่หน้าตาอาจเพี้ยน)
    จุดที่ขึ้นบรรทัดใหม่ปลอดภัยกับ ASI: หลัง ; หลัง { ก่อน/หลัง }
    """
    out = []
    depth = 0
    paren = 0                      # กันไม่ให้ ; ใน for(;;) ขึ้นบรรทัด
    i, n = 0, len(code)
    in_sq = in_dq = in_tpl = False
    in_line_c = in_blk_c = False
    in_re = False
    tpl_stack = []                 # ${ } ซ้อนใน template
    line_has_content = False

    def nl():
        # ตัดช่องว่างท้ายบรรทัดออกก่อนขึ้นบรรทัดใหม่
        while out and out[-1] in " \t":
            out.pop()
        if not (out and out[-1] == "\n"):    # กันบรรทัดว่างซ้อน
            out.append("\n")
        out.append(indent * max(depth, 0))

    def last_nonspace():
        for c in reversed(out):
            if c not in " \t":
                return c
        return ""

    while i < n:
        c = code[i]
        nx = code[i + 1] if i + 1 < n else ""

        # ── comments ────────────────────────────────────────────────
        if in_line_c:
            out.append(c)
            if c == "\n":
                in_line_c = False
                out.append(indent * max(depth, 0))
            i += 1
            continue
        if in_blk_c:
            out.append(c)
            if c == "*" and nx == "/":
                out.append(nx); i += 2; in_blk_c = False
                continue
            i += 1
            continue

        # ── strings ─────────────────────────────────────────────────
        if in_sq:
            out.append(c)
            if c == "\\" and nx:
                out.append(nx); i += 2; continue
            if c == "'":
                in_sq = False
            i += 1; continue
        if in_dq:
            out.append(c)
            if c == "\\" and nx:
                out.append(nx); i += 2; continue
            if c == '"':
                in_dq = False
            i += 1; continue
        if in_tpl:
            out.append(c)
            if c == "\\" and nx:
                out.append(nx); i += 2; continue
            if c == "`":
                in_tpl = False
            elif c == "$" and nx == "{":
                out.append(nx); i += 2
                tpl_stack.append(paren); paren = 0; in_tpl = False
                continue
            i += 1; continue
        if in_re:
            out.append(c)
            if c == "\\" and nx:
                out.append(nx); i += 2; continue
            if c == "/":
                in_re = False
            i += 1; continue

        # ── เปิด string/comment/regex ───────────────────────────────
        if c == "/" and nx == "/":
            out.append(c); out.append(nx); i += 2; in_line_c = True; continue
        if c == "/" and nx == "*":
            out.append(c); out.append(nx); i += 2; in_blk_c = True; continue
        if c == "'":
            out.append(c); in_sq = True; line_has_content = True; i += 1; continue
        if c == '"':
            out.append(c); in_dq = True; line_has_content = True; i += 1; continue
        if c == "`":
            out.append(c); in_tpl = True; line_has_content = True; i += 1; continue
        if c == "/":
            prev = last_nonspace()
            if prev in "=([{,;:!&|?+-*%~^<>" or prev == "":
                out.append(c); in_re = True; line_has_content = True; i += 1; continue

        # ── whitespace เดิม: ยุบให้เหลือช่องเดียว (จะจัด indent เอง) ──
        if c in " \t":
            if out and out[-1] not in " \t\n":
                out.append(" ")
            i += 1; continue
        if c == "\n" or c == "\r":
            i += 1; continue        # ทิ้ง newline เดิม แล้วค่อยจัดใหม่

        # ── โครงสร้าง ───────────────────────────────────────────────
        if c == "(":
            paren += 1; out.append(c); i += 1; line_has_content = True; continue
        if c == ")":
            paren = max(0, paren - 1); out.append(c); i += 1; continue
        if c == "{":
            out.append(c); depth += 1; nl(); i += 1; line_has_content = False; continue
        if c == "}":
            if tpl_stack:           # ปิด ${ } กลับเข้า template
                paren = tpl_stack.pop(); out.append(c); in_tpl = True
                i += 1; continue
            depth = max(0, depth - 1)
            nl()
            out.append(c)
            # ดูว่าตามด้วยอะไร: ; , ) → อยู่บรรทัดเดียวกัน; อื่นๆ ขึ้นใหม่
            j = i + 1
            while j < n and code[j] in " \t\r\n":
                j += 1
            follow = code[j] if j < n else ""
            i += 1
            if follow in ";,)]":
                pass
            else:
                nl()
            line_has_content = False
            continue
        if c == ";":
            out.append(c)
            i += 1
            if paren == 0:
                nl()
                line_has_content = False
            continue

        out.append(c)
        line_has_content = True
        i += 1

    text = "".join(out)
    # เก็บกวาด: ลบบรรทัดว่างซ้อน, บรรทัดว่างก่อน }, ช่องว่างท้ายบรรทัด
    lines = [ln.rstrip() for ln in text.split("\n")]
    cleaned = []
    for ln in lines:
        if ln == "":
            if not cleaned or cleaned[-1] == "":
                continue
        elif ln.lstrip().startswith(("}", ")", "]")) and cleaned and cleaned[-1] == "":
            cleaned.pop()                    # ลบบรรทัดว่างก่อนวงเล็บปิด
        cleaned.append(ln)
    return "\n".join(cleaned).strip() + "\n"


def unlock_js_batch(paths, script=None, log=None, timeout=1800):
    """ถอด obfuscation ไฟล์ JS ทั้งชุดในครั้งเดียว (เขียนทับไฟล์เดิม)

    ส่งรายชื่อไฟล์ทั้งหมดเข้า node process เดียว เพราะการเปิด node
    ทีละไฟล์ช้ามากเมื่อแอดออนมีสคริปต์หลายร้อยไฟล์
    ไฟล์ที่ webcrack ทำไม่ได้ (syntax เสีย/โค้ดหลอก) จะตกมาให้ Python
    ถอด escape ให้อย่างน้อยอ่านออก

    คืน dict {path_str: 'webcrack'|'python'|'none'|'error'}
    """
    _log = log or (lambda m: None)
    paths = [Path(p) for p in paths]
    done = {}

    if script is not None and paths:
        jobs = Path(tempfile.mktemp(suffix="_jobs.json"))
        res  = Path(tempfile.mktemp(suffix="_res.json"))
        try:
            jobs.write_text(json.dumps([str(p) for p in paths]), encoding="utf-8")
            r = run_quiet(["node", str(script), str(jobs), str(res)],
                          capture_output=True, timeout=timeout,
                          encoding="utf-8", errors="replace")
            if r.returncode == 0 and res.exists():
                for item in json.loads(res.read_text(encoding="utf-8")):
                    if item.get("s") == "webcrack":
                        done[item["p"]] = "webcrack"
            else:
                _log(f"  [UNLOCK] webcrack ทำงานไม่สำเร็จ: "
                     f"{((r.stderr or '') + (r.stdout or ''))[:160]}")
        except Exception as ex:
            _log(f"  [UNLOCK] webcrack ทำงานไม่สำเร็จ: {ex}")
        finally:
            jobs.unlink(missing_ok=True)
            res.unlink(missing_ok=True)

    # ไฟล์ที่เหลือ → ถอด escape ด้วย Python (ใช้ได้เสมอ)
    for p in paths:
        if done.get(str(p)) == "webcrack":
            continue
        try:
            raw = p.read_text(encoding="utf-8", errors="replace").lstrip("﻿")
            dec = decode_js_escapes(raw, safe_only=True)
            done[str(p)] = "python" if dec != raw else "none"
            if _looks_minified(dec):
                dec = pretty_print_js_naive(dec)
                done[str(p)] = "python"       # ถือว่าจัดให้แล้ว
            if dec != raw:
                p.write_text(dec, encoding="utf-8")
        except Exception:
            done[str(p)] = "error"
    return done


ARCHIVE_EXT = {".mcpack", ".mcaddon", ".zip", ".mcworld", ".mctemplate"}
TEXTISH_EXT = {".lang", ".mcfunction", ".txt", ".md", ".properties", ".material"}
JS_EXT      = {".js", ".mjs", ".cjs", ".ts"}


def unlock_tree(root: Path, log=None, script=None, _depth=0):
    """ปลดล็อคทุกไฟล์ในโฟลเดอร์ (ลงลึกทุกชั้น + แตก archive ที่ซ้อนอยู่ข้างใน)

    - .json รวม manifest.json  → ถอด \\uXXXX + คลายชั้น base64/hex
    - .js/.ts                  → webcrack (ถ้ามี) ไม่งั้นถอด escape
    - .lang/.mcfunction/.txt   → ถอด escape + คลายชั้น
    - .mcpack/.mcaddon/.zip    → แตกเป็นโฟลเดอร์แล้วปลดล็อคต่อ (ซ้ำได้หลายชั้น)

    คืน dict สถิติ
    """
    _log = log or (lambda m: None)
    st = {"json": 0, "js_wc": 0, "js_py": 0, "text": 0,
          "archives": 0, "decoy": 0, "layers": 0, "errors": 0, "skipped": 0}
    if _depth > 6:
        _log("  [UNLOCK] ซ้อนลึกเกิน 6 ชั้น — หยุดที่ชั้นนี้")
        return st

    # ── 1) แตก archive ที่อยู่ข้างใน (ทำก่อน เพื่อให้ไฟล์ข้างในถูกปลดล็อคด้วย) ──
    for f in sorted(root.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in ARCHIVE_EXT:
            continue
        dest = f.parent / (f.stem + "__unpacked")
        try:
            if not zipfile.is_zipfile(f):
                continue
            dest.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(f) as z:
                for member in z.namelist():
                    # กัน zip-slip (ชื่อไฟล์ที่พาออกนอกโฟลเดอร์)
                    target = (dest / member).resolve()
                    if not str(target).startswith(str(dest.resolve())):
                        continue
                    if member.endswith("/"):
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(z.read(member))
            st["archives"] += 1
            _log(f"  📦 แตก {f.name} → {dest.name}/")
            f.unlink(missing_ok=True)        # เอาไฟล์บีบอัดออกจากผลลัพธ์
            sub = unlock_tree(dest, _log, script, _depth + 1)
            for k in st:
                st[k] += sub.get(k, 0)
        except Exception as ex:
            st["errors"] += 1
            _log(f"  ✗ แตก {f.name} ไม่ได้: {ex}")

    # ── 2) ไฟล์ JS ทั้งหมด ทำเป็นชุดเดียว (เร็วกว่าเปิด node ทีละไฟล์มาก) ──
    js_files = [f for f in sorted(root.rglob("*"))
                if f.is_file() and f.suffix.lower() in JS_EXT]
    if js_files:
        _log(f"  🧩 ถอดสคริปต์ {len(js_files)} ไฟล์ ...")
        res = unlock_js_batch(js_files, script, _log)
        for f in js_files:
            method = res.get(str(f), "none")
            if method == "webcrack":
                st["js_wc"] += 1
            elif method == "python":
                st["js_py"] += 1
            elif method == "error":
                st["errors"] += 1
            if method in ("webcrack", "python"):
                try:
                    if looks_like_decoy(f.read_text(encoding="utf-8",
                                                    errors="replace")):
                        st["decoy"] += 1
                except Exception:
                    pass

    # ── 3) ไฟล์อื่นๆ ทีละไฟล์ ───────────────────────────────────────────────
    for f in sorted(root.rglob("*")):
        if not f.is_file():
            continue
        ext = f.suffix.lower()
        if ext in JS_EXT:
            continue
        try:
            if ext == ".json":
                raw = f.read_text(encoding="utf-8", errors="replace")
                new, hits = unlock_json_text(raw)
                if new != raw:
                    f.write_text(new, encoding="utf-8")
                    st["json"] += 1
                    if hits:
                        st["layers"] += len(hits)
                        _log(f"  🔓 {f.name}  [{', '.join(hits[:3])}]")

            elif ext in TEXTISH_EXT:
                raw = f.read_text(encoding="utf-8", errors="replace")
                new, layers = deep_decode_blob(raw)
                if new == raw:
                    new = decode_js_escapes(raw, safe_only=True)
                if new != raw:
                    f.write_text(new, encoding="utf-8")
                    st["text"] += 1
                    if layers:
                        st["layers"] += len(layers)
            else:
                st["skipped"] += 1
        except Exception as ex:
            st["errors"] += 1
            _log(f"  ✗ {f.name}: {ex}")

    return st


# ── PACK INFO / GAME FILE BROWSER ─────────────────────────────────────────────

def strip_mc_format(text) -> str:
    """ลบ §-color code ของ Minecraft ออกจากข้อความ"""
    return _re.sub(r"§.", "", str(text or "")).strip()


def _lang_lookup(pack_dir: Path, key: str):
    """หา key ใน texts/*.lang — ใช้แปลง 'pack.name' เป็นชื่อจริง"""
    texts = pack_dir / "texts"
    if not texts.is_dir():
        return None
    files = []
    for pref in ("en_US.lang", "en_GB.lang"):
        f = texts / pref
        if f.exists():
            files.append(f)
    files += [f for f in sorted(texts.glob("*.lang")) if f not in files]
    for f in files:
        try:
            for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
                line = line.strip()
                if line.startswith(key + "="):
                    val = strip_mc_format(line.split("=", 1)[1].split("##")[0])
                    if val:
                        return val
        except Exception:
            continue
    return None


def resolve_pack_name(pack_dir: Path, raw_name) -> str:
    """แปลงชื่อ pack — ถ้าเป็น key แบบ 'pack.name' ให้ไปหาชื่อจริงใน texts/"""
    name = strip_mc_format(raw_name)
    if not name or name.startswith("pack."):
        looked = _lang_lookup(pack_dir, name or "pack.name")
        return looked or pack_dir.name
    return name


def read_pack_info(pack_dir: Path):
    """อ่านข้อมูล pack จากโฟลเดอร์ — คืน dict หรือ None ถ้าไม่มี manifest"""
    m = read_manifest(pack_dir)
    if not m:
        return None
    h   = m.get("header", {}) or {}
    ver = h.get("version", [0, 0, 0])
    ver_s = ".".join(str(v) for v in ver) if isinstance(ver, list) else str(ver)
    icon  = pack_dir / "pack_icon.png"
    deps  = [d["uuid"] for d in (m.get("dependencies") or [])
             if isinstance(d, dict) and d.get("uuid")]
    return {
        "name":      resolve_pack_name(pack_dir, h.get("name", pack_dir.name)),
        "uuid":      h.get("uuid", ""),
        "version":   ver if isinstance(ver, list) else [0, 0, 0],
        "version_s": ver_s,
        "kind":      "RP" if get_pack_type(m) == "resources" else "BP",
        "path":      pack_dir,
        "folder":    pack_dir.name,
        "icon":      icon if icon.exists() else None,
        "deps":      deps,
        "source":    "",
    }


def strip_pack_suffix(name: str) -> str:
    """ตัดคำห้อยท้ายที่บอกชนิด pack — 'Moonveil bunny BP' → 'Moonveil bunny'"""
    s = strip_mc_format(name)
    for pat in (r"[\s_\-]*[\[\(]?(BP|RP)[\]\)]?$",
                r"[\s_\-]+(Behaviou?r|Resource)[\s_\-]*Packs?$",
                r"[\s_\-]+(Behaviou?rs?|Resources?)$"):
        s = _re.sub(pat, "", s, flags=_re.IGNORECASE).strip()
    return s


def _group_key(name: str) -> str:
    """normalize ชื่อเพื่อใช้จับคู่ pack ที่มาจากแอดออนเดียวกัน"""
    return _re.sub(r"[^a-z0-9]+", "", strip_pack_suffix(name).lower())


# ชื่อที่กลางเกินกว่าจะใช้จับคู่ BP↔RP ได้ (หลายแอดออนใช้ชื่อนี้เหมือนกันหมด)
_GENERIC_PACK_KEYS = {
    "", "pack", "bp", "rp", "behaviorpack", "behaviourpack", "resourcepack",
    "behaviorpacks", "resourcepacks", "untitled", "addon", "myaddon",
    "newpack", "template",
}


def group_addon_packs(packs):
    """รวม BP + RP ที่มาจากแอดออนเดียวกันให้เหลือรายการเดียว

    จับคู่ด้วย dependencies ใน manifest ก่อน (แม่นสุด)
    ที่เหลือค่อย fallback ไปจับคู่ด้วยชื่อที่ตัด suffix BP/RP ออกแล้ว
    """
    by_uuid = {p["uuid"]: p for p in packs if p.get("uuid")}
    used    = set()
    groups  = []

    # 1) จับคู่ผ่าน dependencies
    for p in packs:
        if id(p) in used:
            continue
        partner = None
        for dep_uuid in p.get("deps", []):
            q = by_uuid.get(dep_uuid)
            if q is not None and q is not p and q["kind"] != p["kind"] and id(q) not in used:
                partner = q
                break
        if partner is not None:
            used.add(id(p))
            used.add(id(partner))
            groups.append([p, partner])

    # 2) ที่เหลือจับคู่ด้วยชื่อ
    #    ชื่อกลางๆ อย่าง "behavior_pack" ใช้จับคู่ไม่ได้ (คนละแอดออนก็ชื่อนี้)
    #    → แยกเป็นรายการของใครของมัน
    by_name, order = {}, []
    for p in packs:
        if id(p) in used:
            continue
        k = _group_key(p["name"])
        if not k or k in _GENERIC_PACK_KEYS:
            k = f"\0{id(p)}"          # key เฉพาะตัว ไม่ให้ไปรวมกับใคร
        if k not in by_name:
            by_name[k] = []
            order.append(k)
        by_name[k].append(p)
    groups += [by_name[k] for k in order]

    # 3) สรุปเป็น dict
    result = []
    for g in groups:
        bp = next((x for x in g if x["kind"] == "BP"), None)
        rp = next((x for x in g if x["kind"] == "RP"), None)
        main  = bp or rp or g[0]
        extra = [x for x in g if x is not bp and x is not rp]
        label = "BP+RP" if (bp and rp) else ("BP" if bp else "RP")
        icon  = next((c["icon"] for c in (rp, bp) if c and c["icon"]), None)
        # ถ้าเป็นคู่ BP+RP ให้ตัดคำห้อย 'BP'/'RP' ออกจากชื่อที่แสดง
        disp = strip_mc_format(main["name"])
        if bp and rp:
            disp = strip_pack_suffix(disp) or disp
        result.append({
            "name":      disp,
            "label":     label,
            "version":   main["version"],
            "version_s": main["version_s"],
            "icon":      icon,
            "bp":        bp,
            "rp":        rp,
            "extra":     extra,
            "members":   g,
        })
    return result


def randomize_pack_uuids(manifest_paths):
    """สุ่ม UUID ใหม่ให้ทุก pack พร้อมกัน แล้ว remap dependencies ให้ชี้ถูกตัว

    ต้องทำ 2 รอบ เพราะ BP มักมี dependencies ชี้ไปที่ UUID ของ RP คู่กัน
    ถ้าสุ่มทีละไฟล์ dependency จะค้างอยู่ที่ UUID เก่า → เกมโหลดแอดออนไม่ขึ้น

    คืน (mapping: old_uuid -> new_uuid, จำนวน manifest ที่แก้)
    """
    import uuid as _uuid
    docs, mapping = {}, {}

    # รอบ 1 — สุ่ม uuid ของ header + modules ทุกไฟล์ เก็บ mapping รวมไว้
    for mp in manifest_paths:
        mp = Path(mp)
        try:
            data = json.loads(mp.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            continue
        docs[mp] = data
        h = data.get("header") or {}
        if h.get("uuid"):
            new = str(_uuid.uuid4())
            mapping[h["uuid"]] = new
            h["uuid"] = new
        for mod in data.get("modules") or []:
            if isinstance(mod, dict) and mod.get("uuid"):
                new = str(_uuid.uuid4())
                mapping[mod["uuid"]] = new
                mod["uuid"] = new

    # รอบ 2 — remap dependencies (ข้าม pack ได้) แล้วเขียนกลับ
    for mp, data in docs.items():
        for dep in data.get("dependencies") or []:
            if isinstance(dep, dict) and dep.get("uuid") in mapping:
                dep["uuid"] = mapping[dep["uuid"]]
        try:
            mp.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                          encoding="utf-8")
        except Exception:
            pass

    return mapping, len(docs)


def _parse_version(v):
    """คืน [major, minor, patch] จาก list หรือ string เช่น '1.0.0'"""
    if isinstance(v, list):
        nums = [int(x) for x in v[:3] if isinstance(x, int)]
    elif isinstance(v, str):
        try:
            nums = [int(x) for x in _re.findall(r"\d+", v)[:3]]
        except Exception:
            nums = []
    else:
        nums = []
    while len(nums) < 3:
        nums.append(0)
    return nums[:3]


def bump_pack_versions(manifest_paths, part="patch"):
    """บวมเลข version ในทุก manifest (แก้ไฟล์ต้นฉบับจริง)

    part: 'patch' (1.0.0->1.0.1), 'minor' (1.0.0->1.1.0), 'major' (1.0.0->2.0.0)
    - บวม header.version และ modules[].version ให้ตรงกัน
    - อัปเดต dependencies.version ที่ชี้ไปยัง pack ที่ถูกบวม (ตาม uuid)
    คืน list ของ (name, old_ver, new_ver)
    """
    idx = {"major": 0, "minor": 1, "patch": 2}.get(part, 2)
    docs, uuid_new, changes = {}, {}, []

    for mp in manifest_paths:
        mp = Path(mp)
        try:
            data = json.loads(mp.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            continue
        docs[mp] = data
        h = data.get("header") or {}
        old = _parse_version(h.get("version"))
        new = list(old)
        new[idx] += 1
        for j in range(idx + 1, 3):     # reset ตำแหน่งที่ต่ำกว่าให้เป็น 0
            new[j] = 0
        h["version"] = new
        for mod in data.get("modules") or []:
            if isinstance(mod, dict) and mod.get("version") is not None:
                mod["version"] = list(new)
        if h.get("uuid"):
            uuid_new[h["uuid"]] = new
        changes.append((h.get("name", mp.parent.name), old, new))

    # remap dependency versions ให้ตรงกับ pack ที่บวมแล้ว
    for mp, data in docs.items():
        for dep in data.get("dependencies") or []:
            if isinstance(dep, dict) and dep.get("uuid") in uuid_new:
                dep["version"] = list(uuid_new[dep["uuid"]])
        try:
            mp.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                          encoding="utf-8")
        except Exception:
            pass

    return changes


# ── RANDOM CODE (anti-collision namespacer) ───────────────────────────────────

# นามสกุลไฟล์รูปภาพ texture ที่จะเปลี่ยนชื่อ (ต่อท้ายด้วยโค้ด)
_IMG_EXT   = {".png", ".tga", ".jpg", ".jpeg"}
# ไฟล์ข้อความที่อาจมี reference ให้ต้องแก้ตาม
_CODE_TEXT_EXT = {".json", ".js", ".mjs", ".cjs", ".ts",
                  ".lang", ".mcfunction", ".material", ".txt"}


def _make_token_regex(tokens, texture=False):
    """สร้าง regex แทนที่ token แบบมีขอบเขต (กันไปโดน token อื่นที่ยาวกว่า)

    texture=False : identifier แบบมีจุด (geometry./animation./controller./ns:name)
                    ขอบเขตห้ามต่อด้วย ตัวอักษร/เลข/_/./: เพื่อกัน
                    'animation.foo' ไปโดนใน 'animation.foo.walk'
    texture=True  : path ของไฟล์ texture (textures/items/foo)
                    ขอบเขตห้ามต่อด้วย ตัวอักษร/เลข/_ แต่ยอมให้ตามด้วย '.' ได้
                    (เพื่อจับ 'textures/items/foo.png' ด้วย)
    """
    toks = sorted({t for t in tokens if t}, key=len, reverse=True)
    if not toks:
        return None
    alt = "|".join(_re.escape(t) for t in toks)
    if texture:
        return _re.compile(r"(?<![A-Za-z0-9_])(?:" + alt + r")(?![A-Za-z0-9_])")
    return _re.compile(r"(?<![A-Za-z0-9_.:/])(?:" + alt + r")(?![A-Za-z0-9_.:/])")


def collect_pack_identifiers(pack_dirs):
    """เก็บ identifier ภายในแอดออนที่ปลอดภัยจะเปลี่ยนชื่อ (internal-only)

    คืน (id_map, tex_map, tex_files)
      id_map    : {old_token: new_token} เช่น geometry.foo -> geometry.foo_<code>
      tex_map   : {old_path: new_path}   เช่น textures/items/x -> textures/items/x_<code>
      tex_files : [(old_file, new_file), ...] ไฟล์รูปที่ต้องเปลี่ยนชื่อจริง

    เปลี่ยนเฉพาะสิ่งที่แอดออน "นิยามเอง" (ไม่แตะ vanilla เช่น geometry.humanoid
    ที่แอดออนแค่อ้างถึงแต่ไม่ได้นิยาม) และเฉพาะชนิดที่ไม่มีใครอ้างจากนอกแพ็ก
    (geometry / animation / animation_controller / render_controller / particle)
    จึงปลอดภัย เข้าเกมเล่นได้ปกติ
    """
    pack_dirs = [Path(p) for p in pack_dirs]
    defined = set()          # token ที่ถูก "นิยาม" ในแพ็ก

    for pd in pack_dirs:
        for f in pd.rglob("*.json"):
            try:
                data = json.loads(f.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                continue
            if not isinstance(data, dict):
                continue

            geo = data.get("minecraft:geometry")
            if isinstance(geo, list):
                for g in geo:
                    if isinstance(g, dict):
                        ident = (g.get("description") or {}).get("identifier", "")
                        if isinstance(ident, str) and ident.startswith("geometry."):
                            defined.add(ident)
            for k in data:                       # geometry format เก่า (key ที่ root)
                if isinstance(k, str) and k.startswith("geometry."):
                    defined.add(k)

            for parent, prefix in (("animations", "animation."),
                                   ("animation_controllers", "controller.animation."),
                                   ("render_controllers", "controller.render.")):
                node = data.get(parent)
                if isinstance(node, dict):
                    for k in node:
                        if isinstance(k, str) and k.startswith(prefix):
                            defined.add(k)

            pe = data.get("particle_effect")
            if isinstance(pe, dict):
                ident = (pe.get("description") or {}).get("identifier", "")
                if (isinstance(ident, str) and ":" in ident
                        and not ident.startswith("minecraft:")):
                    defined.add(ident)

    # texture: เก็บ path (ไม่มีนามสกุล) + ไฟล์รูปจริง
    tex_paths, tex_files = set(), []
    for pd in pack_dirs:
        texroot = pd / "textures"
        if not texroot.is_dir():
            continue
        for img in texroot.rglob("*"):
            if img.is_file() and img.suffix.lower() in _IMG_EXT:
                rel = img.relative_to(pd).with_suffix("").as_posix()
                tex_paths.add(rel)
                tex_files.append(img)

    return defined, tex_paths, tex_files


def randomize_pack_identifiers(pack_dirs, code=None, log=None):
    """สุ่มโค้ดต่อท้าย identifier ภายในแอดออน กันชนกับแอดออนอื่น

    - geometry / animation / animation_controller / render_controller / particle
      → ต่อ _<code> ท้ายชื่อ แล้วแก้ทุก reference ให้ตรง
    - ไฟล์ texture → เปลี่ยนชื่อไฟล์ + แก้ path ที่อ้างถึงทุกที่
    ใช้โค้ดเดียวกันทั้งแอดออน (ต่อท้ายชื่อเดิม) เข้าเกมเล่นได้ปกติ

    คืน dict สถิติ
    """
    import uuid as _uuid
    _log = log or (lambda m: None)
    if not code:
        code = _uuid.uuid4().hex[:8]
    pack_dirs = [Path(p) for p in pack_dirs]

    defined, tex_paths, tex_files = collect_pack_identifiers(pack_dirs)
    id_map  = {t: f"{t}_{code}" for t in defined}
    tex_map = {p: f"{p}_{code}" for p in tex_paths}

    id_re  = _make_token_regex(id_map.keys(), texture=False)
    tex_re = _make_token_regex(tex_map.keys(), texture=True)

    changed = 0
    for pd in pack_dirs:
        for f in pd.rglob("*"):
            if not f.is_file() or f.suffix.lower() not in _CODE_TEXT_EXT:
                continue
            try:
                txt = f.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            new = txt
            if id_re:
                new = id_re.sub(lambda mo: id_map[mo.group(0)], new)
            if tex_re:
                new = tex_re.sub(lambda mo: tex_map[mo.group(0)], new)
            if new != txt:
                try:
                    f.write_text(new, encoding="utf-8")
                    changed += 1
                except Exception as ex:
                    _log(f"  ✗ เขียน {f.name} ไม่ได้: {ex}")

    renamed = 0
    for img in tex_files:
        try:
            new_img = img.with_name(img.stem + "_" + code + img.suffix)
            if img.exists() and not new_img.exists():
                img.rename(new_img)
                renamed += 1
        except Exception as ex:
            _log(f"  ✗ เปลี่ยนชื่อ {img.name} ไม่ได้: {ex}")

    return {"code": code, "ids": len(id_map), "textures": len(tex_map),
            "files": changed, "renamed": renamed}


GAME_PACK_DIRS = [
    ("behavior_packs",             "BP"),
    ("development_behavior_packs", "BP"),
    ("resource_packs",             "RP"),
    ("development_resource_packs", "RP"),
]


def find_com_mojang_dirs():
    """หาโฟลเดอร์ com.mojang ของ Minecraft Bedrock ทุกแบบที่เจอบนเครื่อง

    รองรับ 2 รูปแบบการติดตั้ง:
      1. UWP / Microsoft Store (ของเดิม)
         %LOCALAPPDATA%\\Packages\\Microsoft.MinecraftUWP_*\\LocalState\\games\\com.mojang
         (บางเครื่องชื่อโฟลเดอร์เป็นตัวพิมพ์ใหญ่ล้วน จึงเทียบแบบไม่สนตัวพิมพ์)
      2. Minecraft Launcher ตัวใหม่ — แยกโปรไฟล์ตามบัญชี
         %APPDATA%\\Minecraft Bedrock\\Users\\<account|Shared>\\games\\com.mojang
         (โดยปกติ Shared/ เก็บ pack ส่วน <account>/ เก็บโลก)
    """
    out, seen = [], set()

    def _add(p: Path):
        try:
            key = str(p.resolve()).lower()
        except Exception:
            key = str(p).lower()
        if p.is_dir() and key not in seen:
            seen.add(key)
            out.append(p)

    # ── 1) UWP / Microsoft Store ──────────────────────────────────────────
    local = os.environ.get("LOCALAPPDATA", "")
    if local:
        base = Path(local) / "Packages"
        prefixes = ("microsoft.minecraftuwp",
                    "microsoft.minecraftwindowsbeta",
                    "microsoft.minecraftwindows")
        if base.is_dir():
            try:
                entries = sorted(base.iterdir())
            except Exception:
                entries = []
            for pkg in entries:
                if not pkg.is_dir() or not pkg.name.lower().startswith(prefixes):
                    continue
                for mid in ("LocalState", "LocalCache"):
                    _add(pkg / mid / "games" / "com.mojang")

    # ── 2) Minecraft Launcher ตัวใหม่ ─────────────────────────────────────
    roaming = os.environ.get("APPDATA", "")
    if roaming:
        users = Path(roaming) / "Minecraft Bedrock" / "Users"
        if users.is_dir():
            try:
                profiles = sorted(users.iterdir())
            except Exception:
                profiles = []
            for prof in profiles:
                if prof.is_dir():
                    _add(prof / "games" / "com.mojang")

    return out


def scan_game_packs(com_mojang: Path):
    """อ่าน pack ทั้งหมดที่ติดตั้งอยู่ในเกม (global + development)"""
    packs = []
    for sub, _kind in GAME_PACK_DIRS:
        d = com_mojang / sub
        if not d.is_dir():
            continue
        try:
            entries = sorted(d.iterdir())
        except Exception:
            continue
        for p in entries:
            if not p.is_dir():
                continue
            info = read_pack_info(p)
            if info:
                info["source"] = sub
                packs.append(info)
                continue
            # บาง pack ห่ออีกชั้น (folder/folder/manifest.json)
            try:
                for sp in sorted(p.iterdir()):
                    if sp.is_dir():
                        i2 = read_pack_info(sp)
                        if i2:
                            i2["source"] = sub
                            packs.append(i2)
            except Exception:
                pass
    return packs


def list_game_worlds(com_mojang: Path):
    """อ่านรายชื่อโลกในเกม เรียงจากที่เล่นล่าสุด"""
    out = []
    wd = com_mojang / "minecraftWorlds"
    if not wd.is_dir():
        return out
    try:
        entries = sorted(wd.iterdir())
    except Exception:
        return out
    for w in entries:
        if not w.is_dir():
            continue
        name = w.name
        ln = w / "levelname.txt"
        if ln.exists():
            try:
                name = ln.read_text(encoding="utf-8", errors="ignore").strip() or w.name
            except Exception:
                pass
        icon = next((w / c for c in ("world_icon.jpeg", "world_icon.png")
                     if (w / c).exists()), None)
        try:
            mtime = w.stat().st_mtime
        except Exception:
            mtime = 0
        out.append({"name": strip_mc_format(name), "path": w,
                    "icon": icon, "mtime": mtime})
    out.sort(key=lambda x: -x["mtime"])
    return out


def world_addon_list(world_dir: Path, global_index=None):
    """คืนรายการแอดออนที่โลกนี้ใช้ (รวม BP+RP แล้ว)

    รวมทั้ง pack ที่ฝังอยู่ในโฟลเดอร์โลก และ pack global ที่อ้างถึงด้วย UUID
    """
    packs, seen = [], set()

    for sub in ("behavior_packs", "resource_packs"):
        d = world_dir / sub
        if not d.is_dir():
            continue
        try:
            entries = sorted(d.iterdir())
        except Exception:
            continue
        for p in entries:
            if not p.is_dir():
                continue
            info = read_pack_info(p)
            if info:
                info["source"] = "world"
                packs.append(info)
                if info["uuid"]:
                    seen.add(info["uuid"])

    for jname in ("world_behavior_packs.json", "world_resource_packs.json"):
        kind = "BP" if "behavior" in jname else "RP"
        for ref in ensure_json_list(world_dir / jname):
            uid = ref.get("pack_id", "")
            if not uid or uid in seen:
                continue
            seen.add(uid)
            found = (global_index or {}).get(uid)
            if found:
                g = dict(found)
                g["source"] = "global"
                packs.append(g)
            else:
                ver = ref.get("version", [0, 0, 0])
                packs.append({
                    "name": "(หา pack ไม่เจอ — ถูกลบไปแล้ว?)",
                    "uuid": uid,
                    "version": ver if isinstance(ver, list) else [0, 0, 0],
                    "version_s": ".".join(str(v) for v in ver) if isinstance(ver, list) else str(ver),
                    "kind": kind, "path": None, "folder": "", "icon": None,
                    "deps": [], "source": "missing",
                })

    return group_addon_packs(packs)


# ── CORE INJECTOR ─────────────────────────────────────────────────────────────

class Injector:
    def __init__(self, log_fn=None):
        cfg = load_config()
        self.addon_dir  = _p(cfg, "addon_dir", "addon")
        self.world_dir  = _p(cfg, "world_dir", "World")
        self.map_dir    = _p(cfg, "map_dir",   "Map")
        self.done_dir   = self.addon_dir / "done"
        self.processed  = BASE_DIR / ".processed_addons.json"
        self.poll_sec   = _i(cfg, "poll_seconds",        3)
        self.move_done  = _b(cfg, "move_to_done",        True)
        self.auto_exp   = _b(cfg, "auto_export_mcworld", True)
        self.win_notify = _b(cfg, "windows_notification",True)
        self.auto_bk    = _b(cfg, "auto_backup",         True)
        self.max_bk     = _i(cfg, "max_backups",         5)
        self.auto_start = _b(cfg, "auto_start_watcher",  False)
        self.obfuscate  = _b(cfg, "obfuscate_on_inject", False)
        # กัน scan/reset/clean ทำงานพร้อมกันจากหลาย thread
        self._lock = threading.RLock()
        # log_fn accepts a string message
        self._log = log_fn or print

    def log(self, msg):
        self._log(msg)

    def set_log(self, fn):
        self._log = fn

    def _inject_pack_folder(self, pack_dir, world_dir, known_uuids):
        manifest = read_manifest(pack_dir)
        if not manifest:
            self.log(f"  [SKIP] no manifest.json in: {pack_dir.name}")
            return False

        pack_type = get_pack_type(manifest)
        header    = manifest.get("header", {})
        uuid      = header.get("uuid", "")
        version   = header.get("version", [0, 0, 0])
        name      = header.get("name", pack_dir.name)

        # Conflict detection — ถ้า UUID ซ้ำกับ pack อื่น → สุ่ม UUID ใหม่ให้อัตโนมัติ
        if uuid and uuid in known_uuids and known_uuids[uuid] != name:
            import uuid as _uuid_mod
            new_uuid = str(_uuid_mod.uuid4())
            self.log(f"  [AUTO-UUID] '{name}' UUID ซ้ำกับ '{known_uuids[uuid]}'"
                     f" → สุ่มใหม่: {new_uuid[:8]}...")
            manifest["header"]["uuid"] = new_uuid
            try:
                (pack_dir / "manifest.json").write_text(
                    json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            except Exception as ex:
                self.log(f"  [WARN] เขียน manifest ไม่ได้: {ex}")
            uuid = new_uuid
        elif uuid and uuid in known_uuids:
            self.log(f"  [UPDATE] '{name}' — อัพเดต pack เดิม")
        if uuid:
            known_uuids[uuid] = name

        if pack_type == "resources":
            dest_packs = world_dir / "resource_packs"
            packs_json = world_dir / "world_resource_packs.json"
        else:
            dest_packs = world_dir / "behavior_packs"
            packs_json = world_dir / "world_behavior_packs.json"

        dest_packs.mkdir(parents=True, exist_ok=True)
        dest = dest_packs / pack_dir.name

        # ถ้า folder ชื่อเดิมมีอยู่แล้ว ตรวจ UUID
        if dest.exists():
            existing_m    = read_manifest(dest)
            existing_uuid = (existing_m or {}).get("header", {}).get("uuid", "")
            if existing_uuid and existing_uuid != uuid:
                # คนละ pack แต่ชื่อ folder ชนกัน → ต่อท้ายด้วย UUID short
                short = uuid.replace("-", "")[:8] if uuid else str(int(time.time()))
                dest  = dest_packs / f"{pack_dir.name}_{short}"
                self.log(f"  [RENAME] folder ชนกัน → {dest.name}")

        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(pack_dir, dest)

        if self.obfuscate:
            obfuscate_pack_files(dest, self.log)

        self.log(f"  [OK] '{name}' ({pack_type})")

        if uuid:
            # อัพเดต pack เดิม → คงตำแหน่งเดิมไว้ (ไม่ให้ลำดับที่ผู้ใช้จัดไว้หลุด)
            # pack ใหม่ → ต่อท้ายรายการ
            packs_list = ensure_json_list(packs_json)
            old_idx = next((i for i, p in enumerate(packs_list)
                            if isinstance(p, dict) and p.get("pack_id") == uuid), None)
            packs_list = [p for p in packs_list
                          if not (isinstance(p, dict) and p.get("pack_id") == uuid)]
            entry = {"pack_id": uuid, "version": version}
            if old_idx is None:
                packs_list.append(entry)
            else:
                packs_list.insert(old_idx, entry)
            write_json(packs_json, packs_list)

        return True

    def _extract_and_inject(self, zip_path, world_dir, known_uuids):
        extract_dir = Path(tempfile.mkdtemp(prefix="mcaddon_"))
        try:
            self.log(f"[UNZIP] {zip_path.name}")
            with zipfile.ZipFile(zip_path, "r") as z:
                z.extractall(extract_dir)

            injected = 0
            if (extract_dir / "manifest.json").exists():
                if self._inject_pack_folder(extract_dir, world_dir, known_uuids):
                    injected += 1
            else:
                for sub in sorted(extract_dir.iterdir()):
                    if not sub.is_dir():
                        continue
                    if (sub / "manifest.json").exists():
                        if self._inject_pack_folder(sub, world_dir, known_uuids):
                            injected += 1
                    else:
                        for subsub in sorted(sub.iterdir()):
                            if subsub.is_dir() and (subsub / "manifest.json").exists():
                                if self._inject_pack_folder(subsub, world_dir, known_uuids):
                                    injected += 1

            if injected == 0:
                self.log(f"  [WARN] no injectable packs in {zip_path.name}")
                return False

            self.log(f"  [DONE] {injected} pack(s) from {zip_path.name}")
            return True

        except zipfile.BadZipFile:
            self.log(f"  [ERROR] bad zip: {zip_path.name}")
            return False
        finally:
            shutil.rmtree(extract_dir, ignore_errors=True)

    def _remove_pack_by_name(self, addon_name):
        stem = Path(addon_name).stem
        for subdir, jname in [
            ("behavior_packs", "world_behavior_packs.json"),
            ("resource_packs", "world_resource_packs.json"),
        ]:
            packs_dir = self.world_dir / subdir
            if not packs_dir.exists():
                continue
            for pf in list(packs_dir.iterdir()):
                if pf.is_dir() and stem.lower() in pf.name.lower():
                    m = read_manifest(pf)
                    uuid = (m or {}).get("header", {}).get("uuid", "")
                    if force_rmtree(pf):
                        self.log(f"  [REMOVED] {pf.name}")
                    else:
                        self.log(f"  [WARN] ลบโฟลเดอร์ไม่ออก (ไฟล์ถูกเปิดค้างอยู่?): {pf.name}")
                    if uuid:
                        jf = self.world_dir / jname
                        lst = ensure_json_list(jf)
                        write_json(jf, [p for p in lst if p.get("pack_id") != uuid])

    def remove_packs_by_folder_names(self, folder_names):
        """ลบ pack เก่าในโลกที่มาจากโฟลเดอร์ชื่อเดียวกัน

        ใช้ตอน Auto-Inject แพ็คซ้ำ: ถ้าสุ่ม UUID ใหม่ ระบบจะมองว่าเป็นคนละ
        แอดออนแล้วต่อท้ายชื่อโฟลเดอร์ด้วย _<uuid8> ทำให้โลกมีของซ้ำกันหลายชุด
        จึงต้องเก็บกวาดตัวเก่าออกก่อน inject รอบใหม่
        """
        bases = [n for n in folder_names if n]
        if not bases:
            return []
        removed = []
        with self._lock:
            for subdir, jname in (("behavior_packs", "world_behavior_packs.json"),
                                  ("resource_packs", "world_resource_packs.json")):
                d = self.world_dir / subdir
                if not d.is_dir():
                    continue
                for pf in list(d.iterdir()):
                    if not pf.is_dir():
                        continue
                    if not any(pf.name == b or pf.name.startswith(b + "_")
                               for b in bases):
                        continue
                    mf   = read_manifest(pf)
                    uid  = (mf or {}).get("header", {}).get("uuid", "")
                    shutil.rmtree(pf, ignore_errors=True)
                    if uid:
                        self._remove_uuid_from_json(self.world_dir / jname, uid)
                    removed.append(pf.name)
        return removed

    @staticmethod
    def _zip_pack_uuids(zip_path):
        """uuid ของทุก manifest.json ในไฟล์แอดออน (รวม .mcpack ที่ซ้อนข้างใน 1 ชั้น)"""
        uuids = set()

        def scan(z, depth):
            for n in z.namelist():
                low = n.lower()
                try:
                    if low == "manifest.json" or low.endswith("/manifest.json"):
                        m = json.loads(z.read(n).decode("utf-8-sig"))
                        u = (m.get("header") or {}).get("uuid")
                        if u:
                            uuids.add(u)
                    elif depth == 0 and low.endswith((".mcpack", ".zip")):
                        with zipfile.ZipFile(io.BytesIO(z.read(n))) as inner:
                            scan(inner, 1)
                except Exception:
                    pass
        try:
            with zipfile.ZipFile(zip_path) as z:
                scan(z, 0)
        except Exception:
            pass
        return uuids

    def remove_addon(self, entry):
        """ลบแอดออน (จาก get_installed_packs) ออกจากโลกให้หมดจริง

        1. ลบโฟลเดอร์ BP/RP (+ pack ที่อยู่กลุ่มเดียวกัน) ออกจาก World/
        2. เอา uuid ออกจาก world_*_packs.json
        3. ย้ายไฟล์ต้นฉบับใน addon/ และ addon/done/ (จับคู่ด้วย uuid) ไป addon/removed/
           + ลบประวัติใน .processed_addons.json — ไม่งั้นกด Reset แล้วจะกลับมา
           และลากไฟล์เดิมมาใส่ใหม่ก็จะไม่ inject เพราะคิดว่าติดตั้งแล้ว
        ยังไม่ export — เรียก publish_world() ต่อเอง
        """
        rep = {"removed": [], "failed": [], "sources": []}
        with self._lock:
            targets = [(m.get("path"), m.get("uuid", "")) for m in entry.get("members", [])]
            if not targets:
                targets = [(entry.get("bp_path"), entry.get("bp_uuid", "")),
                           (entry.get("rp_path"), entry.get("rp_uuid", ""))]
            uuids = {u for _, u in targets if u}

            for path, uuid in targets:
                if path and Path(path).exists():
                    p = Path(path)
                    label = f"{p.parent.name}/{p.name}"
                    (rep["removed"] if force_rmtree(p) else rep["failed"]).append(label)
                if uuid:
                    for jname in ("world_behavior_packs.json", "world_resource_packs.json"):
                        self._remove_uuid_from_json(self.world_dir / jname, uuid)

            if uuids:
                exts = (".mcpack", ".mcaddon", ".zip")
                data = load_processed(self.processed)
                removed_dir = self.addon_dir / "removed"
                for d in (self.addon_dir, self.done_dir):
                    if not d.is_dir():
                        continue
                    for f in list(d.iterdir()):
                        if not (f.is_file() and f.suffix.lower() in exts):
                            continue
                        if not (self._zip_pack_uuids(f) & uuids):
                            continue
                        removed_dir.mkdir(parents=True, exist_ok=True)
                        dst = removed_dir / f.name
                        if dst.exists():
                            dst.unlink()
                        shutil.move(str(f), str(dst))
                        data.pop(f.name, None)
                        rep["sources"].append(f.name)
                if rep["sources"]:
                    save_processed(self.processed, data)

            self._cleanup_orphaned_refs()
        return rep

    def _remove_uuid_from_json(self, jf: Path, uuid: str):
        """ลบ entry ที่มี pack_id == uuid ออกจาก world_*_packs.json"""
        try:
            lst = ensure_json_list(jf)
            write_json(jf, [p for p in lst if p.get("pack_id") != uuid])
        except Exception as ex:
            self.log(f"  [WARN] _remove_uuid_from_json: {ex}")

    def wipe_packs(self):
        for subdir in ["behavior_packs", "resource_packs"]:
            d = self.world_dir / subdir
            if d.exists():
                shutil.rmtree(d, ignore_errors=True)
                self.log(f"  [WIPED] {subdir}")
        for jname in ["world_behavior_packs.json", "world_resource_packs.json"]:
            write_json(self.world_dir / jname, [])

    def _backup(self):
        src = self.map_dir / "World.mcworld"
        if not src.exists() or not self.auto_bk:
            return
        bd = self.map_dir / "backups"
        bd.mkdir(exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        shutil.copy2(src, bd / f"World_{ts}.mcworld")
        self.log(f"[BACKUP] World_{ts}.mcworld")
        bks = sorted(bd.glob("World_*.mcworld"))
        while len(bks) > self.max_bk:
            bks.pop(0).unlink(missing_ok=True)

    def _export(self):
        if not self.auto_exp:
            return
        self.map_dir.mkdir(exist_ok=True)
        self._backup()
        out = self.map_dir / "World.mcworld"
        self.log("[EXPORT] Packing World.mcworld ...")
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in self.world_dir.rglob("*"):
                if f.is_file():
                    zf.write(f, f.relative_to(self.world_dir))
        self.log(f"  [OK] World.mcworld ({out.stat().st_size//1024} KB)")

    def _sync(self):
        # mirror World/ ไปที่ Map/world_data/ แบบสะอาด
        # (ลบของเก่าก่อน ไม่งั้น pack ที่ถอดออกแล้วจะค้างสะสมจนบวม)
        self.log("[SYNC] World -> Map/world_data/ ...")
        dest = self.map_dir / "world_data"
        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)
        copy_tree_overwrite(self.world_dir, dest)

    def _write_summary(self):
        lines = ["Installed Packs", "=" * 38,
                 f"Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ""]
        for subdir, label in [("behavior_packs", "Behavior Packs"),
                               ("resource_packs", "Resource Packs")]:
            packs_dir = self.world_dir / subdir
            packs = []
            if packs_dir.exists():
                for p in sorted(packs_dir.iterdir()):
                    if p.is_dir():
                        m = read_manifest(p)
                        h = (m or {}).get("header", {})
                        packs.append(f"  - {h.get('name', p.name)}  v{h.get('version', '?')}")
            lines += [f"{label} ({len(packs)}):"] + (packs or ["  (none)"]) + [""]
        self.map_dir.mkdir(exist_ok=True)
        (self.map_dir / "installed_packs.txt").write_text("\n".join(lines), encoding="utf-8")

    def _cleanup_orphaned_refs(self):
        """Remove pack JSON references that have no matching folder."""
        for jname, subdir in [
            ("world_behavior_packs.json", "behavior_packs"),
            ("world_resource_packs.json", "resource_packs"),
        ]:
            packs_dir = self.world_dir / subdir
            valid_uuids = set()
            if packs_dir.exists():
                for pf in packs_dir.iterdir():
                    if pf.is_dir():
                        m = read_manifest(pf)
                        uuid = (m or {}).get("header", {}).get("uuid", "")
                        if uuid:
                            valid_uuids.add(uuid)
            jpath = self.world_dir / jname
            data = ensure_json_list(jpath)
            cleaned = [p for p in data if p.get("pack_id") in valid_uuids]
            if len(cleaned) != len(data):
                write_json(jpath, cleaned)
                self.log(f"  [CLEANUP] {jname}: removed {len(data)-len(cleaned)} orphaned ref(s)")

    def _finish(self, names):
        self._cleanup_orphaned_refs()
        patch_world_settings(self.log, self.world_dir)
        self._sync()
        self._export()
        self._write_summary()
        if self.win_notify:
            self._notify("Addon Injector", ("Injected: " + ", ".join(names) if names else "Packs updated") + " -- .mcworld ready!")
        self.log("[COMPLETE] Map is ready!")

    def _notify(self, title, msg):
        try:
            ps = (
                '[void][System.Reflection.Assembly]::LoadWithPartialName("System.Windows.Forms");'
                '[void][System.Reflection.Assembly]::LoadWithPartialName("System.Drawing");'
                '$n = New-Object System.Windows.Forms.NotifyIcon;'
                '$n.Icon = [System.Drawing.SystemIcons]::Information;'
                '$n.Visible = $true;'
                f'$n.ShowBalloonTip(6000, "{title}", "{msg}", [System.Windows.Forms.ToolTipIcon]::Info);'
                'Start-Sleep -Seconds 7; $n.Dispose()'
            )
            popen_quiet(["powershell", "-WindowStyle", "Hidden", "-Command", ps],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass

    @staticmethod
    def _pack_base_name(name: str) -> str:
        """ตัด suffix BP/RP ออกเพื่อใช้ group — 'My Addon BP' → 'My Addon'"""
        import re
        for pat in (r"[\s_\-]+BP$", r"[\s_\-]+RP$",
                    r"[\s_\-]+Behavior[\s_]Pack$", r"[\s_\-]+Resource[\s_]Pack$",
                    r"\s+\[BP\]$", r"\s+\[RP\]$"):
            name = re.sub(pat, "", name, flags=re.IGNORECASE).strip()
        return name or name

    def get_installed_packs(self):
        """แอดออนที่อยู่ใน World/ — รวม BP+RP ของแอดออนเดียวกันเป็นรายการเดียว

        แต่ละ entry มี icon (Path|None), uuid และ path สำหรับลบโดยตรง
        """
        packs = []
        for sub in ("behavior_packs", "resource_packs"):
            d = self.world_dir / sub
            if not d.is_dir():
                continue
            for p in sorted(d.iterdir()):
                if not p.is_dir():
                    continue
                info = read_pack_info(p)
                if info:
                    info["source"] = sub
                    packs.append(info)

        result = []
        for g in group_addon_packs(packs):
            bp, rp = g["bp"], g["rp"]
            main = bp or rp or g["members"][0]
            result.append({
                # key ใช้จำลำดับที่ผู้ใช้จัดไว้ (.addon_order.json)
                "key":     main["uuid"] or f"dir:{main['source']}/{main['folder']}",
                "name":    g["name"],
                "version": g["version"],
                "label":   g["label"],
                "icon":    g["icon"],
                "bp_path": bp["path"] if bp else None,
                "rp_path": rp["path"] if rp else None,
                "bp_uuid": bp["uuid"] if bp else "",
                "rp_uuid": rp["uuid"] if rp else "",
                "members": g["members"],
            })
        result.sort(key=lambda x: x["name"].lower())
        return self._sort_by_world_order(result)

    # ── ลำดับแอดออน (= ลำดับใน world_*_packs.json = ลำดับ Active ในเกม) ──────

    def _order_store_key(self):
        try:
            return str(self.world_dir.resolve()).lower()
        except Exception:
            return str(self.world_dir).lower()

    def _load_saved_order(self):
        try:
            d = json.loads(ADDON_ORDER_FILE.read_text(encoding="utf-8"))
            lst = d.get(self._order_store_key(), []) if isinstance(d, dict) else []
            return [k for k in lst if isinstance(k, str)]
        except Exception:
            return []

    def _save_saved_order(self, keys):
        try:
            d = json.loads(ADDON_ORDER_FILE.read_text(encoding="utf-8"))
            if not isinstance(d, dict):
                d = {}
        except Exception:
            d = {}
        d[self._order_store_key()] = list(keys)
        ADDON_ORDER_FILE.write_text(json.dumps(d, indent=2, ensure_ascii=False),
                                    encoding="utf-8")

    def _sort_by_world_order(self, entries):
        """เรียงแอดออนตามลำดับจริงใน world_behavior/resource_packs.json

        ลำดับ BP กับ RP แยกไฟล์กัน → ใช้ topological sort ให้ตรงกับทั้งสองไฟล์
        ส่วนตำแหน่งระหว่างแอดออน BP-only กับ RP-only (ซึ่งไฟล์ไม่ได้บอก)
        ใช้ลำดับที่ผู้ใช้จัดไว้ล่าสุดใน .addon_order.json ช่วยตัดสิน
        """
        import heapq
        n = len(entries)
        if n < 2:
            return entries
        owner = {}                      # pack uuid -> index ของแอดออน
        for i, e in enumerate(entries):
            for m in e.get("members", []):
                if m.get("uuid"):
                    owner.setdefault(m["uuid"], i)
        first_pos = {}                  # index -> ตำแหน่งแรกที่เจอใน json
        seqs = []
        for jname in ("world_behavior_packs.json", "world_resource_packs.json"):
            seq = []
            for j, item in enumerate(ensure_json_list(self.world_dir / jname)):
                if not isinstance(item, dict):
                    continue
                i = owner.get(item.get("pack_id"))
                if i is None or i in seq:
                    continue
                seq.append(i)
                first_pos[i] = min(first_pos.get(i, j), j)
            seqs.append(seq)

        saved = {k: r for r, k in enumerate(self._load_saved_order())}
        prio = [(saved.get(e["key"], len(saved)), first_pos.get(i, 1 << 30), i)
                for i, e in enumerate(entries)]

        succ  = [set() for _ in range(n)]
        indeg = [0] * n
        for seq in seqs:
            for a, b in zip(seq, seq[1:]):
                if b not in succ[a]:
                    succ[a].add(b)
                    indeg[b] += 1

        heap = [prio[i] for i in range(n) if indeg[i] == 0]
        heapq.heapify(heap)
        done, out = [False] * n, []
        while len(out) < n:
            if not heap:
                # ลำดับ BP กับ RP ขัดกันเอง (วนเป็นลูป) → เลือกตัวที่ควรมาก่อนสุด
                heap.append(min(prio[k] for k in range(n) if not done[k]))
            i = heapq.heappop(heap)[2]
            if done[i]:
                continue
            done[i] = True
            out.append(i)
            for b in succ[i]:
                indeg[b] -= 1
                if indeg[b] == 0 and not done[b]:
                    heapq.heappush(heap, prio[b])
        return [entries[i] for i in out]

    def set_pack_order(self, ordered):
        """เขียนลำดับแอดออนใหม่ลง world_behavior/resource_packs.json

        ordered = รายการแอดออน (จาก get_installed_packs) ตามลำดับใหม่
        ไม่เปิด/ปิด pack ใด — แค่สลับตำแหน่ง entry ที่มีอยู่แล้วในไฟล์
        คืน True ถ้ามีไฟล์ไหนเปลี่ยน
        """
        changed = False
        with self._lock:
            for jname in ("world_behavior_packs.json", "world_resource_packs.json"):
                jf  = self.world_dir / jname
                cur = ensure_json_list(jf)
                if not cur:
                    continue
                by_id = {}
                for item in cur:
                    if isinstance(item, dict) and item.get("pack_id"):
                        by_id.setdefault(item["pack_id"], item)
                new, used = [], set()
                for e in ordered:
                    for m in e.get("members", []):
                        u = m.get("uuid")
                        if u and u in by_id and u not in used:
                            used.add(u)
                            new.append(by_id[u])
                # entry ที่ไม่ใช่ของแอดออนในรายการ → คงไว้ท้ายสุดตามเดิม
                new += [it for it in cur
                        if not (isinstance(it, dict) and it.get("pack_id") in used)]
                if new != cur:
                    write_json(jf, new)
                    changed = True
            self._save_saved_order([e["key"] for e in ordered])
        return changed

    def publish_world(self):
        """อัพเดต Map/world_data + World.mcworld หลังแก้ลำดับ pack"""
        with self._lock:
            self._sync()
            self._export()
            self._write_summary()

    # ── public API (serialize ด้วย lock กันหลาย thread ชนกัน) ─────────────────

    def scan(self, on_change=None):
        with self._lock:
            return self._scan_impl(on_change)

    def reset(self, on_change=None):
        with self._lock:
            return self._reset_impl(on_change)

    def clean(self, on_change=None):
        with self._lock:
            return self._clean_impl(on_change)

    def _scan_impl(self, on_change=None):
        self.addon_dir.mkdir(exist_ok=True)
        self.done_dir.mkdir(exist_ok=True)
        self.world_dir.mkdir(exist_ok=True)

        data = load_processed(self.processed)
        changed = False
        injected_names = []
        known_uuids = {}

        # Validate & inject new addons
        for addon_file in sorted(
            f for f in self.addon_dir.iterdir()
            if f.is_file() and f.suffix.lower() in (".mcpack", ".mcaddon", ".zip")
        ):
            fhash = file_hash(addon_file)
            key = addon_file.name
            prev = data.get(key, {})

            if isinstance(prev, dict) and prev.get("hash") == fhash:
                continue
            if isinstance(prev, str) and prev == fhash:
                continue

            self.log("=" * 48)

            # Validate first
            ok_v, warns, packs_info = validate_addon(addon_file)
            if not ok_v:
                self.log(f"[INVALID] {addon_file.name}: {'; '.join(warns)}")
                continue

            for w in warns:
                self.log(f"  [WARN] {w}")

            # Version update detection
            old_ver = prev.get("version") if isinstance(prev, dict) else None
            new_ver = packs_info[0]["version"] if packs_info else None
            if old_ver and new_ver and old_ver != new_ver:
                self.log(f"[UPDATE] {addon_file.name}  v{old_ver} -> v{new_ver}")
            else:
                self.log(f"[NEW ADDON] {addon_file.name}")

            ok = self._extract_and_inject(addon_file, self.world_dir, known_uuids)

            if ok:
                data[key] = {
                    "hash": fhash,
                    "version": packs_info[0]["version"] if packs_info else None,
                    "name": packs_info[0]["name"] if packs_info else addon_file.stem,
                    "injected_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }
                changed = True
                injected_names.append(addon_file.stem)
                if self.move_done:
                    dst = self.done_dir / addon_file.name
                    if dst.exists():
                        dst.unlink()
                    shutil.move(str(addon_file), str(dst))
                    self.log(f"  [MOVED] -> addon/done/")
            else:
                self.log(f"[FAILED] {addon_file.name}")

        # Remove deleted addons
        done_names = {
            f.name for f in self.done_dir.iterdir()
            if f.is_file() and f.suffix.lower() in (".mcpack", ".mcaddon", ".zip")
        } if self.done_dir.exists() else set()

        for key in list(data.keys()):
            if not (self.addon_dir / key).exists() and key not in done_names:
                self.log(f"[DELETED] {key}")
                self._remove_pack_by_name(key)
                del data[key]
                changed = True

        if changed:
            save_processed(self.processed, data)
            self._finish(injected_names)
            if on_change:
                on_change()

        return changed

    def _reset_impl(self, on_change=None):
        self.log("=" * 48)
        self.log("[RESET] Wiping packs and re-injecting from done/ ...")
        self.wipe_packs()
        save_processed(self.processed, {})
        self.done_dir.mkdir(exist_ok=True)
        restored = 0
        for f in list(self.done_dir.iterdir()):
            if f.is_file() and f.suffix.lower() in (".mcpack", ".mcaddon", ".zip"):
                dst = self.addon_dir / f.name
                if dst.exists():
                    dst.unlink()
                shutil.move(str(f), str(dst))
                self.log(f"  [RESTORED] {f.name}")
                restored += 1
        if restored == 0:
            self.log("  [WARN] No addons in done/ -- drop addons into addon/ first")
        else:
            self.scan(on_change)
        self.log("[RESET COMPLETE]")

    def _clean_impl(self, on_change=None):
        self.log("=" * 48)
        self.log("[CLEAN] Removing ALL addons ...")
        self.wipe_packs()
        save_processed(self.processed, {})
        self.done_dir.mkdir(exist_ok=True)
        for f in list(self.done_dir.iterdir()):
            if f.is_file() and f.suffix.lower() in (".mcpack", ".mcaddon", ".zip"):
                f.unlink(missing_ok=True)
                self.log(f"  [DELETED] {f.name}")
        self._finish([])
        if on_change:
            on_change()
        self.log("[CLEAN COMPLETE]")


# ── PROFILE MANAGER ───────────────────────────────────────────────────────────

class ProfileManager:
    def __init__(self, inj: Injector):
        self.inj = inj
        self.profiles_dir = BASE_DIR / "profiles"
        self.profiles_dir.mkdir(exist_ok=True)

    def list_profiles(self):
        return sorted(p.stem for p in self.profiles_dir.glob("*.json"))

    def save_profile(self, name):
        """Save current done/ addons as a profile."""
        done_dir = self.inj.done_dir
        addon_dir = self.inj.addon_dir
        profile_dir = self.profiles_dir / name
        profile_dir.mkdir(exist_ok=True)
        count = 0
        for f in list(done_dir.iterdir()) + list(addon_dir.iterdir()):
            if f.is_file() and f.suffix.lower() in (".mcpack", ".mcaddon", ".zip"):
                shutil.copy2(f, profile_dir / f.name)
                count += 1
        meta = {
            "name": name,
            "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "addon_count": count,
        }
        (self.profiles_dir / f"{name}.json").write_text(
            json.dumps(meta, indent=2), encoding="utf-8"
        )
        return count

    def load_profile(self, name, log_fn=None):
        """Load a profile: clean world, inject profile addons."""
        profile_dir = self.profiles_dir / name
        if not profile_dir.exists():
            if log_fn:
                log_fn(f"[PROFILE] Profile '{name}' not found")
            return False
        log_fn = log_fn or self.inj.log
        log_fn(f"[PROFILE] Loading '{name}' ...")
        # Clean first
        self.inj.clean()
        # Copy profile addons to addon/
        count = 0
        for f in profile_dir.iterdir():
            if f.is_file() and f.suffix.lower() in (".mcpack", ".mcaddon", ".zip"):
                shutil.copy2(f, self.inj.addon_dir / f.name)
                count += 1
        log_fn(f"[PROFILE] Copied {count} addon(s) -- injecting ...")
        self.inj.scan()
        return True

    def delete_profile(self, name):
        meta = self.profiles_dir / f"{name}.json"
        pdir = self.profiles_dir / name
        if meta.exists():
            meta.unlink()
        if pdir.exists():
            shutil.rmtree(pdir, ignore_errors=True)

    def get_profile_info(self, name):
        meta = self.profiles_dir / f"{name}.json"
        if meta.exists():
            try:
                return json.loads(meta.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {}


# ── GUI ───────────────────────────────────────────────────────────────────────

def launch_gui():
    TkinterDnD = None
    DND_FILES = None
    USE_DND = False
    try:
        from tkinterdnd2 import TkinterDnD as _TkDnD, DND_FILES as _DND_FILES
        TkinterDnD = _TkDnD
        DND_FILES = _DND_FILES
        USE_DND = True
    except Exception:
        pass

    def _setup_win32_dnd(root_widget, drop_callback):
        return None  # Not used -- see DROP_ADDON_HERE.bat

    import tkinter as tk
    from tkinter import ttk, filedialog, simpledialog, messagebox
    import customtkinter as ctk
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    # ── THEMES ────────────────────────────────────────────────────────────────
    THEMES = {
        "Blue Dark": {
            "bg":       "#0d1117",
            "panel":    "#161b22",
            "panel2":   "#1c2333",
            "accent":   "#1f6feb",
            "accent2":  "#238636",
            "danger":   "#da3633",
            "warn":     "#d29922",
            "text":     "#c9d1d9",
            "muted":    "#484f58",
            "log_bg":   "#090d14",
            "log_ok":   "#3fb950",
            "log_warn": "#d29922",
            "log_err":  "#f85149",
            "log_info": "#58a6ff",
            "border":   "#30363d",
            "hdr":      "#161b22",
            "hdr_accent": "#1f6feb",
        },
        "Dark Purple": {
            "bg":       "#1e1e2e",
            "panel":    "#2a2a3e",
            "panel2":   "#313244",
            "accent":   "#cba6f7",
            "accent2":  "#a6e3a1",
            "danger":   "#f38ba8",
            "warn":     "#fab387",
            "text":     "#cdd6f4",
            "muted":    "#6c7086",
            "log_bg":   "#11111b",
            "log_ok":   "#a6e3a1",
            "log_warn": "#fab387",
            "log_err":  "#f38ba8",
            "log_info": "#89b4fa",
            "border":   "#45475a",
            "hdr":      "#181825",
            "hdr_accent": "#cba6f7",
        },
        "Minecraft": {
            "bg":       "#1a1a1a",
            "panel":    "#242424",
            "panel2":   "#2d2d2d",
            "accent":   "#5aac44",
            "accent2":  "#2196f3",
            "danger":   "#e53935",
            "warn":     "#fb8c00",
            "text":     "#e8e8e8",
            "muted":    "#666666",
            "log_bg":   "#111111",
            "log_ok":   "#5aac44",
            "log_warn": "#fb8c00",
            "log_err":  "#e53935",
            "log_info": "#42a5f5",
            "border":   "#3d3d3d",
            "hdr":      "#1a1a1a",
            "hdr_accent": "#5aac44",
        },
        "Dark HUD": {
            "bg":       "#0a0a0f",
            "panel":    "#12121c",
            "panel2":   "#1a1a2a",
            "accent":   "#00d4ff",
            "accent2":  "#00ff88",
            "danger":   "#ff2244",
            "warn":     "#ffaa00",
            "text":     "#e0e8ff",
            "muted":    "#404060",
            "log_bg":   "#05050a",
            "log_ok":   "#00ff88",
            "log_warn": "#ffaa00",
            "log_err":  "#ff2244",
            "log_info": "#00d4ff",
            "border":   "#202040",
            "hdr":      "#080810",
            "hdr_accent": "#00d4ff",
        },
    }

    # โหลด theme จาก config ถ้ามี
    _cfg_theme = configparser.ConfigParser()
    _cfg_theme.read(BASE_DIR / "config.ini", encoding="utf-8")
    _saved_theme = _cfg_theme.get("ui", "theme", fallback="Blue Dark")
    if _saved_theme not in THEMES:
        _saved_theme = "Blue Dark"

    COLORS = dict(THEMES[_saved_theme])
    CURRENT_THEME = [_saved_theme]   # mutable container for use in closures
    ANIM_ON = [True]                 # animation toggle

    FONT      = "Consolas"          # log / code text
    FONT_UI   = "Segoe UI"          # UI labels / buttons (supports emoji)
    FONT_SM   = (FONT, 8)
    FONT_NORM = (FONT, 9)
    FONT_BOLD = (FONT, 9, "bold")
    FONT_MED  = (FONT, 10)
    FONT_LG   = (FONT, 12, "bold")

    class App:
        def __init__(self):
            self.inj = Injector(log_fn=self._enqueue_log)
            self.pm  = ProfileManager(self.inj)
            self.log_queue = Queue()
            self.running = False
            self.watch_thread = None
            self._icon_cache = {}      # (path, size) -> CTkImage
            self._game_data  = None    # ผลสแกนล่าสุดของแท็บ Game Files
            self._game_mode  = "addons"
            # Addon Manager: ลาก/ย้ายลำดับแอดออน
            self._am_items   = []      # [(entry, row, num_label)] ตามลำดับที่แสดง
            self._drag       = None    # สถานะการลากแถว
            self._am_pending = None    # ลำดับล่าสุดที่รอเขียนลงไฟล์
            self._am_pending_lock = threading.Lock()
            self._am_export_job   = None
            self._am_refresh_pending = False

            # Window — use CTk for modern look
            self.use_dnd = False
            self.root = ctk.CTk()
            # Try DnD (requires tkinterdnd2 to patch CTk root)
            if USE_DND:
                try:
                    TkinterDnD.Tk.__init__(self.root)
                    self.use_dnd = True
                except Exception:
                    pass

            self.root.title("Auto Addon Injector v5.0")
            self.root.geometry("1180x720")
            self.root.minsize(900, 580)
            self.root.resizable(True, True)
            self.root.configure(fg_color=COLORS["bg"])
            self.root.protocol("WM_DELETE_WINDOW", self._on_close)

            self._build_ui()
            self._refresh_packs()
            self._refresh_profiles()
            self._refresh_addon_manager()
            self._poll_log()

            # Enable Windows native drag & drop as fallback when tkinterdnd2 unavailable
            if not self.use_dnd:
                self._win32_dnd_proc = _setup_win32_dnd(self.root, self._on_drop_files)

            # Auto-start watcher always
            self.root.after(500, self._start_watcher)

        # ── BUILD UI ──────────────────────────────────────────────────────────

        def _ctkbtn(self, parent, text, cmd, fg_color, text_color="white",
                    hover_color=None, width=0, height=32, font=None, **kw):
            """Shortcut: create CTkButton with sensible defaults (Segoe UI for emoji support)."""
            C = COLORS
            if hover_color is None:
                hover_color = C["panel2"]
            b = ctk.CTkButton(
                parent, text=text, command=cmd,
                fg_color=fg_color, text_color=text_color,
                hover_color=hover_color,
                font=ctk.CTkFont(FONT_UI, font or 10, "bold"),
                height=height, corner_radius=8, **kw)
            return b

        # ── ICONS ─────────────────────────────────────────────────────────────

        def _load_icon(self, path, size=(40, 40)):
            """โหลด pack_icon.png / world_icon.jpeg เป็น CTkImage (cache ไว้)"""
            if not path:
                return None
            key = (str(path), size)
            if key in self._icon_cache:
                return self._icon_cache[key]
            img = None
            try:
                from PIL import Image
                with Image.open(path) as im:
                    im = im.convert("RGBA")
                    im.load()
                    img = ctk.CTkImage(light_image=im, dark_image=im, size=size)
            except Exception:
                img = None
            self._icon_cache[key] = img
            return img

        def _icon_widget(self, parent, icon_path, fallback="📦", size=40):
            """สร้าง label รูป pack — ถ้าไม่มีรูปจะใช้ emoji/ตัวอักษรแทน"""
            C = COLORS
            img = self._load_icon(icon_path, (size, size))
            if img is not None:
                return ctk.CTkLabel(parent, text="", image=img,
                                    width=size, height=size)
            return ctk.CTkLabel(parent, text=fallback,
                                font=ctk.CTkFont(FONT_UI, max(10, size // 3), "bold"),
                                text_color=C["muted"], fg_color=C["panel"],
                                corner_radius=6, width=size, height=size)

        @staticmethod
        def _short_uuid(u, keep=8):
            u = str(u or "")
            return f"{u[:keep]}…{u[-4:]}" if len(u) > keep + 5 else (u or "—")

        # ── apply theme & restart ──────────────────────────────────────────────
        def _apply_theme(self, theme_name):
            if theme_name not in THEMES:
                return
            cfg_path = BASE_DIR / "config.ini"
            cfg = configparser.ConfigParser()
            cfg.read(cfg_path, encoding="utf-8")
            if not cfg.has_section("ui"):
                cfg.add_section("ui")
            cfg.set("ui", "theme", theme_name)
            with open(cfg_path, "w", encoding="utf-8") as f:
                cfg.write(f)
            # เปิดใหม่ด้วย pythonw เพื่อไม่ให้มีหน้าต่าง cmd โผล่ตอนสลับธีม
            exe = _pythonw_path() or Path(sys.executable)
            env = dict(os.environ)
            env["AAI_NO_RELAUNCH"] = "1"
            popen_quiet([str(exe), str(Path(__file__).resolve())],
                        cwd=str(BASE_DIR), env=env,
                        creationflags=_DETACHED_PROCESS, close_fds=True)
            # ปิดตัวเก่าแบบเด็ดขาด (destroy อย่างเดียวอาจค้าง — ดู _shutdown)
            self._shutdown()

        def _build_ui(self):
            root = self.root
            C = COLORS

            # Root: sidebar | main
            root.grid_columnconfigure(0, weight=0)
            root.grid_columnconfigure(1, weight=1)
            root.grid_rowconfigure(0, weight=1)

            # ── Left sidebar ───────────────────────────────────────────────────
            sb = ctk.CTkFrame(root, width=260, fg_color=C["panel"], corner_radius=0)
            sb.grid(row=0, column=0, sticky="nsew")
            sb.grid_propagate(False)
            sb.grid_rowconfigure(4, weight=1)
            sb.grid_columnconfigure(0, weight=1)
            self._build_left(sb)

            # ── Main area ──────────────────────────────────────────────────────
            # rows: 0=header, 1=accent, 2=worldbar, 3=tabbar, 4=content(weight)
            main = ctk.CTkFrame(root, fg_color=C["bg"], corner_radius=0)
            main.grid(row=0, column=1, sticky="nsew")
            main.grid_columnconfigure(0, weight=1)
            main.grid_rowconfigure(4, weight=1)

            # ── row 0: Header ──────────────────────────────────────────────────
            hdr = ctk.CTkFrame(main, height=54, fg_color=C["hdr"], corner_radius=0)
            hdr.grid(row=0, column=0, sticky="ew")
            hdr.grid_propagate(False)
            hdr.grid_columnconfigure(1, weight=1)

            # left title
            ctk.CTkLabel(hdr, text="⛏  Auto Addon Injector",
                         font=ctk.CTkFont(FONT_UI, 13, "bold"),
                         text_color=C["hdr_accent"]
                         ).grid(row=0, column=0, padx=18, sticky="w")

            # right: theme btn + status
            rgt = ctk.CTkFrame(hdr, fg_color="transparent")
            rgt.grid(row=0, column=2, padx=12, sticky="e")

            theme_names = list(THEMES.keys())
            def _next_theme():
                idx = theme_names.index(CURRENT_THEME[0])
                nxt = theme_names[(idx + 1) % len(theme_names)]
                self._apply_theme(nxt)
            self._btn_theme = ctk.CTkButton(
                rgt, text=f"🎨  {CURRENT_THEME[0]}",
                command=_next_theme,
                fg_color=C["panel2"], text_color=C["hdr_accent"],
                hover_color=C["accent"],
                font=ctk.CTkFont(FONT_UI, 9, "bold"), height=28, corner_radius=6, width=130)
            self._btn_theme.pack(side="left", padx=(0, 10))

            self.status_lbl = ctk.CTkLabel(rgt, text="Stopped",
                                           font=ctk.CTkFont(FONT_UI, 9, "bold"),
                                           text_color=C["text"], width=70, anchor="e")
            self.status_lbl.pack(side="left")
            self.status_dot = ctk.CTkLabel(rgt, text="●",
                                           font=ctk.CTkFont(FONT_UI, 14, "bold"),
                                           text_color="#3fb950")
            self.status_dot.pack(side="left", padx=(2, 0))

            # ── row 1: Accent strip ────────────────────────────────────────────
            ctk.CTkFrame(main, height=2, fg_color=C["accent"],
                         corner_radius=0).grid(row=1, column=0, sticky="ew")

            # ── row 2: World bar ───────────────────────────────────────────────
            wbar = ctk.CTkFrame(main, height=42, fg_color=C["panel2"], corner_radius=0)
            wbar.grid(row=2, column=0, sticky="ew")
            wbar.grid_propagate(False)
            wbar.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(wbar, text="🌍", font=ctk.CTkFont(FONT_UI, 12, "bold"),
                         text_color=C["text"]).grid(row=0, column=0, padx=(12, 2))
            self.world_lbl = ctk.CTkLabel(wbar, text=str(self.inj.world_dir),
                                          font=ctk.CTkFont(FONT_UI, 9, "bold"),
                                          text_color=C["hdr_accent"], anchor="w")
            self.world_lbl.grid(row=0, column=1, sticky="ew", padx=2)

            wbar_btns = ctk.CTkFrame(wbar, fg_color="transparent")
            wbar_btns.grid(row=0, column=2, padx=8)
            self._ctkbtn(wbar_btns, "Select World", self._select_world,
                         C["accent"], height=28, width=100).pack(side="left", padx=2)
            self._ctkbtn(wbar_btns, "Auto-detect", self._autodetect_world,
                         C["accent2"], height=28, width=90).pack(side="left", padx=2)

            self.btn_obf = None  # ไม่แสดงใน world bar แล้ว

            # ── rows 3-4: Tab bar + content ────────────────────────────────────
            self._build_right(main)

        def _build_left(self, parent):
            C = COLORS

            # ── Logo row ──────────────────────────────────────────────────────
            logo = ctk.CTkFrame(parent, fg_color="transparent", height=56)
            logo.grid(row=0, column=0, sticky="ew")
            logo.grid_propagate(False)
            ctk.CTkLabel(logo, text="⛏  Addon Injector",
                         font=ctk.CTkFont(FONT_UI, 12, "bold"),
                         text_color=C["hdr_accent"]).place(relx=0.5, rely=0.5, anchor="center")

            # ── World card ────────────────────────────────────────────────────
            wcard = ctk.CTkFrame(parent, fg_color=C["panel2"], corner_radius=12)
            wcard.grid(row=1, column=0, padx=12, pady=(0, 8), sticky="ew")

            ctk.CTkLabel(wcard, text="🌍  WORLD",
                         font=ctk.CTkFont(FONT_UI, 8, "bold"),
                         text_color=C["text"]).pack(anchor="w", padx=14, pady=(10, 2))
            self.world_lbl_sb = ctk.CTkLabel(wcard,
                                              text=str(self.inj.world_dir),
                                              font=ctk.CTkFont(FONT_UI, 9, "bold"),
                                              text_color=C["text"],
                                              wraplength=200, justify="left")
            self.world_lbl_sb.pack(anchor="w", padx=14, pady=(0, 6))

            wbtns = ctk.CTkFrame(wcard, fg_color="transparent")
            wbtns.pack(fill="x", padx=10, pady=(0, 10))
            self._ctkbtn(wbtns, "Select World", self._select_world,
                         C["accent"], height=28).pack(side="left", padx=(0, 4))
            self._ctkbtn(wbtns, "Auto-detect", self._autodetect_world,
                         C["accent2"], height=28).pack(side="left")

            # ── Profiles card ─────────────────────────────────────────────────
            pcard = ctk.CTkFrame(parent, fg_color=C["panel2"], corner_radius=12)
            pcard.grid(row=2, column=0, padx=12, pady=(0, 8), sticky="ew")

            ctk.CTkLabel(pcard, text="◈  PROFILES",
                         font=ctk.CTkFont(FONT_UI, 8, "bold"),
                         text_color=C["text"]).pack(anchor="w", padx=14, pady=(10, 4))

            self.profile_var = tk.StringVar(value="")
            self.profile_list = tk.Listbox(pcard, bg=C["bg"], fg=C["text"],
                                           selectbackground=C["accent"],
                                           font=(FONT, 9), height=4,
                                           borderwidth=0, highlightthickness=0,
                                           activestyle="none")
            self.profile_list.pack(fill="x", padx=12, pady=(0, 6))

            pbtn = ctk.CTkFrame(pcard, fg_color="transparent")
            pbtn.pack(fill="x", padx=10, pady=(0, 10))
            for text, cmd, col in [
                ("Load",   self._profile_load,   C["accent"]),
                ("Save",   self._profile_save,   C["accent2"]),
                ("Delete", self._profile_delete, C["danger"]),
            ]:
                self._ctkbtn(pbtn, text, cmd, col, height=26,
                             font=9).pack(side="left", padx=2)

            # ── Installed packs ───────────────────────────────────────────────
            ctk.CTkLabel(parent, text="📦  INSTALLED PACKS",
                         font=ctk.CTkFont(FONT_UI, 8, "bold"),
                         text_color=C["text"]).grid(
                             row=3, column=0, sticky="w", padx=14, pady=(4, 2))

            pk_frame = ctk.CTkFrame(parent, fg_color=C["bg"], corner_radius=8)
            pk_frame.grid(row=4, column=0, padx=12, sticky="nsew")
            pk_frame.grid_rowconfigure(0, weight=1)
            pk_frame.grid_columnconfigure(0, weight=1)
            self.packs_list = tk.Listbox(pk_frame, bg=C["bg"], fg=C["text"],
                                         font=(FONT, 9),
                                         borderwidth=0, highlightthickness=0,
                                         selectbackground=C["accent"],
                                         activestyle="none")
            self.packs_list.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)

            self._ctkbtn(parent, "📂  Open Map Folder", self._open_map,
                         C["panel2"], text_color=C["text"], height=28
                         ).grid(row=5, column=0, padx=12, pady=(4, 12), sticky="ew")

        def _show_tab(self, idx):
            C = COLORS
            for i, frame in enumerate(self._tab_frames):
                if i == idx:
                    frame.grid(row=0, column=0, sticky="nsew")
                else:
                    frame.grid_remove()
            for i, btn in enumerate(self._tab_buttons):
                if i == idx:
                    btn.configure(fg_color=C["accent"], text_color="white")
                else:
                    btn.configure(fg_color=C["panel2"], text_color=C["text"])

        def _build_right(self, parent):
            C = COLORS

            # ── row 3: Custom tab bar ─────────────────────────────────────────
            tab_bar = ctk.CTkFrame(parent, height=44, fg_color=C["panel"],
                                   corner_radius=0)
            tab_bar.grid(row=3, column=0, sticky="ew")
            tab_bar.grid_propagate(False)
            tab_bar.grid_columnconfigure(0, weight=1)

            self._tab_buttons = []
            btn_row = ctk.CTkFrame(tab_bar, fg_color="transparent")
            btn_row.grid(row=0, column=0, sticky="w", padx=8)

            for label, idx in [
                ("⬇  Main", 0),
                ("📦  Addon Manager", 1),
                ("🗜  Pack Builder", 2),
                ("🎮  Game Files", 3),
                ("🔓  Unlock", 4),
            ]:
                b = ctk.CTkButton(
                    btn_row, text=label,
                    fg_color=C["panel2"], text_color=C["text"],
                    hover_color=C["panel2"],
                    font=ctk.CTkFont(FONT_UI, 10, "bold"), height=32, corner_radius=6,
                    command=lambda i=idx: self._show_tab(i))
                b.pack(side="left", padx=2)
                self._tab_buttons.append(b)

            # ── row 4: Tab content (weight=1) ─────────────────────────────────
            content = ctk.CTkFrame(parent, fg_color=C["bg"], corner_radius=0)
            content.grid(row=4, column=0, sticky="nsew")
            parent.grid_rowconfigure(4, weight=1)
            content.grid_rowconfigure(0, weight=1)
            content.grid_columnconfigure(0, weight=1)

            self._tab_frames = []
            for build_fn in [self._build_tab_main, self._build_tab_addons,
                              self._build_tab_packer, self._build_tab_game,
                              self._build_tab_unlock]:
                f = ctk.CTkFrame(content, fg_color=C["bg"], corner_radius=0)
                f.grid_columnconfigure(0, weight=1)
                f.grid_rowconfigure(0, weight=1)
                build_fn(f)
                self._tab_frames.append(f)

            self._show_tab(0)

        def _build_tab_main(self, parent):
            C = COLORS

            # Drop zone card
            self.drop_frame = ctk.CTkFrame(parent, fg_color=C["panel2"],
                                           corner_radius=12, height=90)
            self.drop_frame.pack(fill="x", padx=12, pady=(12, 6))
            self.drop_frame.pack_propagate(False)

            dz_inner = ctk.CTkFrame(self.drop_frame, fg_color="transparent")
            dz_inner.place(relx=0.5, rely=0.5, anchor="center")

            ctk.CTkLabel(dz_inner,
                         text="⬇  Drag .mcpack / .mcaddon / .zip onto  DROP_ADDON_HERE.bat",
                         font=ctk.CTkFont(FONT_UI, 10, "bold"), text_color=C["text"]).pack()
            btn_row = ctk.CTkFrame(dz_inner, fg_color="transparent")
            btn_row.pack(pady=6)
            self._ctkbtn(btn_row, "Browse Files", self._browse_files,
                         C["accent"], height=30).pack(side="left", padx=4)
            self._ctkbtn(btn_row, "Open addon/ folder", self._open_addon_folder,
                         C["panel"], text_color=C["text"], height=30
                         ).pack(side="left", padx=4)

            # Enable DnD on drop frame
            if self.use_dnd:
                try:
                    self.drop_frame.drop_target_register(DND_FILES)
                    self.drop_frame.dnd_bind("<<Drop>>", self._on_drop)
                except Exception:
                    self.use_dnd = False

            # Button bar
            btn_bar = ctk.CTkFrame(parent, fg_color="transparent")
            btn_bar.pack(fill="x", padx=12, pady=(0, 6))

            for text, cmd, color in [
                ("▶  เข้าเกม", self._play_world, C["accent2"]),
                ("↺  Reset", self._do_reset, C["warn"]),
                ("✕  Clean", self._do_clean, C["danger"]),
                ("⟳  Refresh", self._refresh_packs, C["panel2"]),
            ]:
                self._ctkbtn(btn_bar, text, cmd, color, height=32
                             ).pack(side="left", padx=2)

            self._ctkbtn(btn_bar, "Clear Log", self._clear_log,
                         C["panel2"], text_color=C["text"], height=32
                         ).pack(side="right")
            self._ctkbtn(btn_bar, "Save Log", self._save_log,
                         C["panel2"], text_color=C["text"], height=32
                         ).pack(side="right", padx=2)

            ctk.CTkLabel(parent, text="  LOG",
                         font=ctk.CTkFont(FONT_UI, 8, "bold"),
                         text_color=C["text"]).pack(anchor="w", padx=12)

            log_frame = ctk.CTkFrame(parent, fg_color=C["log_bg"], corner_radius=8)
            log_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

            self.log_text = tk.Text(log_frame, bg=C["log_bg"], fg=C["text"],
                                    font=("Consolas", 9), wrap="word",
                                    state="disabled", borderwidth=0,
                                    highlightthickness=0)
            self.log_text.pack(side="left", fill="both", expand=True, padx=4, pady=4)

            sb = ctk.CTkScrollbar(log_frame, command=self.log_text.yview)
            sb.pack(side="right", fill="y", pady=4)
            self.log_text.configure(yscrollcommand=sb.set)

            self.log_text.tag_config("ok",   foreground=C["log_ok"])
            self.log_text.tag_config("warn", foreground=C["log_warn"])
            self.log_text.tag_config("err",  foreground=C["log_err"])
            self.log_text.tag_config("info", foreground=C["log_info"])
            self.log_text.tag_config("muted",foreground=C["muted"])

        def _build_tab_addons(self, parent):
            C = COLORS
            ctk.CTkLabel(parent, text="  📦  INSTALLED ADDONS",
                         font=ctk.CTkFont(FONT_UI, 9, "bold"),
                         text_color=C["text"]).pack(anchor="w", padx=12, pady=(12, 2))
            ctk.CTkLabel(parent,
                         text="  ลากที่ ⠿ หรือกด ▲ ▼ เพื่อย้ายตำแหน่ง — ลำดับนี้จะถูกเขียนลง "
                              "world_*_packs.json (เหมือนรายการ Active ในเกม)",
                         font=ctk.CTkFont(FONT_UI, 9),
                         text_color=C["text"]).pack(anchor="w", padx=12, pady=(0, 4))

            hdr = ctk.CTkFrame(parent, fg_color=C["panel2"], corner_radius=6)
            hdr.pack(fill="x", padx=12, pady=(0, 4))
            for txt, w in [("#", 46), ("Icon", 54), ("Name / UUID", 300), ("Type", 70)]:
                ctk.CTkLabel(hdr, text=txt, font=ctk.CTkFont(FONT_UI, 8, "bold"),
                             text_color=C["text"], width=w, anchor="w"
                             ).pack(side="left", padx=6, pady=4)

            scroll_wrap = ctk.CTkScrollableFrame(parent, fg_color=C["bg"],
                                                  corner_radius=8)
            scroll_wrap.pack(fill="both", expand=True, padx=12, pady=(0, 6))
            scroll_wrap.grid_columnconfigure(0, weight=1)
            self.addon_frame = scroll_wrap

            self._ctkbtn(parent, "⟳  Refresh", self._refresh_addon_manager,
                         C["panel2"], height=30).pack(pady=(0, 10))

        def _refresh_addon_manager(self):
            C = COLORS
            # กำลังลากอยู่ → อย่าเพิ่งสร้างแถวใหม่ (แถวที่จับอยู่จะหาย) ไว้ทำตอนปล่อย
            if self._drag and self._drag.get("active"):
                self._am_refresh_pending = True
                return
            self._drag = None
            self._am_items = []
            for w in self.addon_frame.winfo_children():
                w.destroy()
            packs = self._installed_packs()
            if not packs:
                ctk.CTkLabel(self.addon_frame, text="No addons installed",
                             font=ctk.CTkFont(FONT_UI, 10, "bold"),
                             text_color=C["text"]).pack(pady=20)
                return
            for p in packs:
                row = self._build_pack_row(self.addon_frame, p,
                                           on_remove=self._remove_pack,
                                           reorder=True)
                self._am_items.append((p, row, row._am_num))
                self._am_bind_drag(row)
            self._am_renumber()

        # ── Addon Manager: ลาก / ย้ายตำแหน่ง ─────────────────────────────────

        def _am_bind_drag(self, row):
            """ให้กดลากได้ทั้งแถว (ยกเว้นปุ่ม) — ผูก event กับ widget tk จริงทุกตัว"""
            def walk(w):
                if isinstance(w, ctk.CTkButton):
                    return
                for seq, fn in (("<ButtonPress-1>",
                                 lambda e, r=row: self._am_press(e, r)),
                                ("<B1-Motion>",       self._am_motion),
                                ("<ButtonRelease-1>", self._am_release)):
                    try:
                        tk.Misc.bind(w, seq, fn, add="+")
                    except Exception:
                        pass
                for c in w.winfo_children():
                    walk(c)
            walk(row)

        def _am_index(self, row):
            for i, (_, r, _) in enumerate(self._am_items):
                if r is row:
                    return i
            return -1

        def _am_renumber(self):
            for i, (_, _, num) in enumerate(self._am_items):
                try:
                    num.configure(text=str(i + 1))
                except Exception:
                    pass

        def _am_repack(self):
            """เรียงตำแหน่งแถวตามลำดับใน self._am_items

            - ไม่ใช้ pack_forget เพราะจะ unmap แถวที่กำลังลาก → เมาส์หลุด
            - เรียก tk.Pack.pack_configure ตรงๆ (ไม่ผ่าน row.pack ของ customtkinter)
              เพราะ ctk จำคำสั่ง pack ล่าสุดไว้แล้วเรียกซ้ำตอน DPI เปลี่ยน (ย้ายจอ)
              ถ้าจำ after=... ไว้ แถวจะสลับมั่ว
            """
            rows = [r for _, r, _ in self._am_items]
            for prev, r in zip(rows, rows[1:]):
                tk.Pack.pack_configure(r, after=prev)

        def _am_move(self, src, dst):
            items = self._am_items
            if src == dst or not (0 <= src < len(items)) or not (0 <= dst < len(items)):
                return False
            items.insert(dst, items.pop(src))
            self._am_repack()
            self._am_renumber()
            return True

        def _installed_packs(self):
            """get_installed_packs() + ลำดับที่เพิ่งย้ายแต่ thread ยังเขียนไฟล์ไม่เสร็จ"""
            packs = self.inj.get_installed_packs()
            with self._am_pending_lock:
                pend = self._am_pending
            if pend:
                rank = {e["key"]: i for i, e in enumerate(pend)}
                packs.sort(key=lambda p: rank.get(p["key"], len(rank)))
            return packs

        def _am_step(self, entry, delta):
            """ปุ่ม ▲ / ▼"""
            src = next((i for i, (e, _, _) in enumerate(self._am_items)
                        if e is entry), -1)
            if src < 0:
                return
            if self._am_move(src, src + delta):
                self._am_commit()

        def _am_press(self, event, row):
            self._drag = {"row": row, "y0": event.y_root, "y": event.y_root,
                          "active": False}

        def _am_motion(self, event):
            d = self._drag
            if not d:
                return
            d["y"] = event.y_root
            if not d["active"]:
                if abs(event.y_root - d["y0"]) < 6:
                    return        # ยังไม่ถือว่าลาก (กันคลิกธรรมดา)
                d["active"] = True
                d["orig"] = [e["key"] for e, _, _ in self._am_items]
                try:
                    d["row"].configure(border_width=2,
                                       border_color=COLORS["accent"])
                    self.root.configure(cursor="fleur")
                except Exception:
                    pass
                self._am_autoscroll_tick()
            self._am_drag_to(event.y_root)

        def _am_drag_to(self, y):
            d = self._drag
            src = self._am_index(d["row"])
            if src < 0:
                return
            # ตำแหน่งใหม่ = จำนวนแถวอื่นที่จุดกึ่งกลางอยู่เหนือเมาส์
            dst = 0
            for _, r, _ in self._am_items:
                if r is d["row"]:
                    continue
                if r.winfo_rooty() + r.winfo_height() / 2 < y:
                    dst += 1
            if self._am_move(src, dst):
                self.addon_frame.update_idletasks()

        def _am_autoscroll_tick(self):
            """เลื่อน list เองเมื่อลากไปชิดขอบบน/ล่าง"""
            d = self._drag
            if not d or not d.get("active"):
                return
            canvas = getattr(self.addon_frame, "_parent_canvas", None)
            if canvas is not None:
                try:
                    top = canvas.winfo_rooty()
                    bot = top + canvas.winfo_height()
                    step = -1 if d["y"] < top + 28 else (1 if d["y"] > bot - 28 else 0)
                    if step and canvas.yview() != (0.0, 1.0):
                        canvas.yview_scroll(step, "units")
                        self._am_drag_to(d["y"])
                except Exception:
                    pass
            self.root.after(40, self._am_autoscroll_tick)

        def _am_release(self, event):
            d, self._drag = self._drag, None
            if not d or not d.get("active"):
                return
            try:
                d["row"].configure(border_width=0)
                self.root.configure(cursor="")
            except Exception:
                pass
            if [e["key"] for e, _, _ in self._am_items] != d["orig"]:
                self._am_commit()
            if self._am_refresh_pending:
                self._am_refresh_pending = False
                self._do_refresh_packs()

        def _am_commit(self):
            """บันทึกลำดับใหม่: เขียน json ทันที แล้ว export .mcworld หลังหยุดย้ายสักพัก"""
            order = [e for e, _, _ in self._am_items]
            with self._am_pending_lock:
                self._am_pending = order
            self._fill_packs_list(order)
            names = " > ".join(e["name"] for e in order[:6])
            if len(order) > 6:
                names += f" > … (+{len(order) - 6})"
            self._enqueue_log(f"[ORDER] {names}")
            threading.Thread(target=self._am_write, args=(False,),
                             daemon=True).start()
            if self._am_export_job is not None:
                self.root.after_cancel(self._am_export_job)
            self._am_export_job = self.root.after(1500, self._am_export_now)

        def _am_export_now(self):
            self._am_export_job = None
            threading.Thread(target=self._am_write, args=(True,),
                             daemon=True).start()

        def _am_write(self, export):
            """(thread) เขียนลำดับล่าสุดลงไฟล์ — อ่านค่าล่าสุดภายใต้ lock
            ทำให้ต่อให้ thread รันสลับลำดับกัน ผลสุดท้ายก็เป็นลำดับล่าสุดเสมอ"""
            try:
                with self.inj._lock:
                    with self._am_pending_lock:
                        order = self._am_pending
                    if order is None:
                        return
                    self.inj.set_pack_order(order)
                    if export:
                        self.inj.publish_world()
                        self.inj.log("[ORDER] บันทึกลำดับแอดออนแล้ว — World.mcworld อัพเดตแล้ว")
                        with self._am_pending_lock:
                            if self._am_pending is order:
                                self._am_pending = None
            except Exception as ex:
                self.inj.log(f"[ORDER] [ERROR] บันทึกลำดับไม่ได้: {ex}")

        # ── แถวแสดงแอดออน (ใช้ร่วมกันหลายแท็บ) ────────────────────────────────

        def _build_pack_row(self, parent, p, on_remove=None, icon_size=44,
                            reorder=False):
            """แถวเดียวของแอดออน: รูป + ชื่อ + BP/RP badge + version + UUID

            p ต้องมี key: name, label, version, icon, bp_uuid, rp_uuid
            reorder=True → มีที่จับลาก ⠿ + เลขลำดับ + ปุ่ม ▲ ▼ (แท็บ Addon Manager)
            """
            C = COLORS
            label = p.get("label", "BP")
            if label == "BP+RP":
                badge_col, fallback = C["accent"],   "📦"
            elif label == "BP":
                badge_col, fallback = C["log_info"], "BP"
            else:
                badge_col, fallback = C["log_ok"],   "RP"

            ver = p.get("version", [0, 0, 0])
            ver = ".".join(str(v) for v in ver) if isinstance(ver, list) else str(ver)

            row = ctk.CTkFrame(parent, fg_color=C["panel2"], corner_radius=8)
            row.pack(fill="x", pady=3, padx=2)

            if reorder:
                handle = ctk.CTkLabel(row, text="⠿", width=16,
                                      font=ctk.CTkFont(FONT_UI, 16, "bold"),
                                      text_color=C["muted"])
                handle.pack(side="left", padx=(8, 0))
                for w in (handle, *handle.winfo_children()):
                    try:
                        tk.Misc.configure(w, cursor="fleur")
                    except Exception:
                        pass
                row._am_num = ctk.CTkLabel(row, text="", width=26, anchor="e",
                                           font=ctk.CTkFont(FONT_UI, 10, "bold"),
                                           text_color=C["hdr_accent"])
                row._am_num.pack(side="left", padx=(2, 0))

            self._icon_widget(row, p.get("icon"), fallback, icon_size
                              ).pack(side="left", padx=(8, 10), pady=8)

            mid = ctk.CTkFrame(row, fg_color="transparent")
            mid.pack(side="left", fill="x", expand=True, pady=6)

            title = ctk.CTkFrame(mid, fg_color="transparent")
            title.pack(fill="x", anchor="w")
            ctk.CTkLabel(title, text=p.get("name", "?"),
                         font=ctk.CTkFont(FONT_UI, 11, "bold"),
                         text_color=C["text"], anchor="w").pack(side="left")
            ctk.CTkLabel(title, text=f"  {label}",
                         font=ctk.CTkFont(FONT_UI, 9, "bold"),
                         text_color=badge_col).pack(side="left", padx=(6, 0))
            ctk.CTkLabel(title, text=f"v{ver}",
                         font=ctk.CTkFont(FONT_UI, 9, "bold"),
                         text_color=C["muted"]).pack(side="left", padx=(8, 0))

            uuid_bits = []
            if p.get("bp_uuid"):
                uuid_bits.append(f"BP  {p['bp_uuid']}")
            if p.get("rp_uuid"):
                uuid_bits.append(f"RP  {p['rp_uuid']}")
            ctk.CTkLabel(mid, text="\n".join(uuid_bits) or "— ไม่มี UUID —",
                         font=ctk.CTkFont(FONT, 8), text_color=C["muted"],
                         anchor="w", justify="left").pack(fill="x", anchor="w")

            if p.get("source_note"):
                ctk.CTkLabel(mid, text=p["source_note"],
                             font=ctk.CTkFont(FONT, 8), text_color=C["muted"],
                             anchor="w").pack(fill="x", anchor="w")

            btns = ctk.CTkFrame(row, fg_color="transparent")
            btns.pack(side="right", padx=8)

            if reorder:
                for sym, delta in (("▲", -1), ("▼", 1)):
                    ctk.CTkButton(btns, text=sym, width=28, height=26,
                                  fg_color=C["panel"], text_color=C["text"],
                                  hover_color=C["accent"],
                                  font=ctk.CTkFont(FONT_UI, 10), corner_radius=6,
                                  command=lambda e=p, dl=delta: self._am_step(e, dl)
                                  ).pack(side="left", padx=1)

            folder = p.get("bp_path") or p.get("rp_path")
            if folder:
                ctk.CTkButton(btns, text="📂", width=32, height=26,
                              fg_color=C["panel"], text_color=C["text"],
                              hover_color=C["accent"],
                              font=ctk.CTkFont(FONT_UI, 10), corner_radius=6,
                              command=lambda d=folder: self._open_path(d)
                              ).pack(side="left", padx=2)
            if on_remove:
                ctk.CTkButton(btns, text="Remove", width=70, height=26,
                              fg_color=C["danger"], text_color="white",
                              hover_color="#a01010",
                              font=ctk.CTkFont(FONT_UI, 8, "bold"), corner_radius=6,
                              command=lambda e=p: on_remove(e)
                              ).pack(side="left", padx=2)
            return row

        def _open_path(self, path):
            p = Path(path)
            target = p if p.is_dir() else p.parent
            try:
                os.startfile(str(target))
            except Exception:
                try:
                    subprocess.Popen(["explorer", str(target)])
                except Exception as ex:
                    self._enqueue_log(f"[OPEN] เปิดไม่ได้: {ex}")

        def _remove_pack(self, entry):
            from tkinter import messagebox
            pack_name = entry.get("name", "?")
            if not messagebox.askyesno(
                    "Remove Pack",
                    f"เอา '{pack_name}' ออกจากโลกนี้?\n\n"
                    "• ลบโฟลเดอร์ pack ออกจาก World/\n"
                    "• ย้ายไฟล์แอดออนต้นฉบับไปไว้ที่ addon/removed/\n"
                    "   (กด Reset แล้วจะไม่กลับมา — อยากได้คืนก็ลากไฟล์นั้นมาใส่ใหม่)\n"
                    "• อัพเดต World.mcworld ใหม่ให้"):
                return
            self._enqueue_log(f"[REMOVE] กำลังลบ '{pack_name}' ...")

            def _do():
                try:
                    rep = self.inj.remove_addon(entry)
                except Exception as ex:
                    self._enqueue_log(f"[REMOVE] [ERROR] ลบ '{pack_name}' ไม่สำเร็จ: {ex}")
                    self.log_queue.put("__REFRESH__")
                    return
                self._enqueue_log(f"[REMOVED] {pack_name}  "
                                  f"({', '.join(rep['removed']) or 'ไม่มีโฟลเดอร์'})")
                if rep["failed"]:
                    self._enqueue_log(
                        f"  [WARN] ลบโฟลเดอร์ไม่ออก: {', '.join(rep['failed'])} — "
                        "อาจเปิดค้างอยู่ใน Explorer/โปรแกรมอื่น ปิดแล้วกด Remove อีกครั้ง")
                for s in rep["sources"]:
                    self._enqueue_log(f"  [MOVED] {s} -> addon/removed/")
                if not rep["sources"]:
                    self._enqueue_log("  [WARN] ไม่เจอไฟล์ต้นฉบับใน addon/done — "
                                      "ถ้ากด Reset แอดออนนี้อาจกลับมา")
                self.log_queue.put("__REFRESH__")       # ให้แถวหายทันที ไม่ต้องรอ export
                try:
                    self.inj.publish_world()
                    self._enqueue_log(f"[REMOVE] เสร็จ — World.mcworld ไม่มี '{pack_name}' แล้ว")
                except Exception as ex:
                    self._enqueue_log(f"[REMOVE] [ERROR] export World.mcworld ไม่สำเร็จ: {ex}")

            threading.Thread(target=_do, daemon=True).start()

        # ── PACK BUILDER TAB ──────────────────────────────────────────────────

        def _build_tab_packer(self, parent):
            C = COLORS

            ctk.CTkLabel(parent, text="  🗜  FOLDER → .mcaddon PACKER",
                         font=ctk.CTkFont(FONT_UI, 9, "bold"),
                         text_color=C["text"]).pack(anchor="w", padx=12, pady=(12, 2))
            ctk.CTkLabel(parent,
                         text="1) เลือกโฟลเดอร์ที่มี BP / RP อยู่ข้างใน   "
                              "2) เลือกโหมด (ล็อคโค้ด / สุ่ม UUID / Auto-Inject)   "
                              "3) กด Pack — โฟลเดอร์ทำงานชั่วคราวจะถูกลบให้เองหลังแพ็คเสร็จ",
                         font=ctk.CTkFont(FONT_UI, 9, "bold"), text_color=C["text"],
                         wraplength=760, justify="left"
                         ).pack(anchor="w", padx=12, pady=(0, 6))

            # Folder card
            sel_card = ctk.CTkFrame(parent, fg_color=C["panel2"], corner_radius=10)
            sel_card.pack(fill="x", padx=12, pady=(0, 6))
            ctk.CTkLabel(sel_card, text="Folder:", font=ctk.CTkFont(FONT_UI, 9, "bold"),
                         text_color=C["text"]).pack(side="left", padx=(12, 4), pady=8)
            self.packer_folder_lbl = ctk.CTkLabel(sel_card, text="(ยังไม่ได้เลือก)",
                                                   font=ctk.CTkFont(FONT_UI, 9, "bold"),
                                                   text_color=C["text"], anchor="w")
            self.packer_folder_lbl.pack(side="left", fill="x", expand=True)

            # ── Row 1: เลือก + แพ็ค ───────────────────────────────────────────
            btn_row = ctk.CTkFrame(parent, fg_color="transparent")
            btn_row.pack(fill="x", padx=12, pady=4)

            self._ctkbtn(btn_row, "📂  Select Folder", self._packer_select_folder,
                         C["accent"], height=32).pack(side="left", padx=(0, 6))

            self.btn_pack = ctk.CTkButton(
                btn_row, text="📦  Pack to .mcaddon",
                command=self._packer_run, state="disabled",
                fg_color=C["accent2"], text_color="white",
                hover_color="#1a6b2a",
                font=ctk.CTkFont(FONT_UI, 9, "bold"), height=32, corner_radius=8)
            self.btn_pack.pack(side="left", padx=(0, 6))

            self._ctkbtn(btn_row, "▶  เข้าเกม (World.mcworld)", self._play_world,
                         C["accent2"], height=32).pack(side="left", padx=(0, 6))

            self._ctkbtn(btn_row, "🔍 Check Encoding", self._run_check_encoding,
                         C["panel2"], text_color=C["text"], height=32
                         ).pack(side="left")

            # ── Row 2: โหมด ───────────────────────────────────────────────────
            mode_row = ctk.CTkFrame(parent, fg_color="transparent")
            mode_row.pack(fill="x", padx=12, pady=(0, 4))

            ctk.CTkLabel(mode_row, text="โหมด:", font=ctk.CTkFont(FONT_UI, 9, "bold"),
                         text_color=C["muted"]).pack(side="left", padx=(0, 8))

            self._packer_protect = False
            self.btn_protect_toggle = ctk.CTkButton(
                mode_row, text="🔓  ล็อคโค้ด  OFF",
                command=self._packer_protect_toggle_update,
                fg_color=C["panel2"], text_color=C["text"],
                hover_color=C["panel"], font=ctk.CTkFont(FONT_UI, 9, "bold"),
                height=30, width=150, corner_radius=8)
            self.btn_protect_toggle.pack(side="left", padx=(0, 6))

            self._uuid_randomize = False
            self.btn_uuid_toggle = ctk.CTkButton(
                mode_row, text="🎲  สุ่ม UUID  OFF",
                command=self._packer_uuid_toggle_update,
                fg_color=C["panel2"], text_color=C["text"],
                hover_color=C["panel"], font=ctk.CTkFont(FONT_UI, 9, "bold"),
                height=30, width=140, corner_radius=8)
            self.btn_uuid_toggle.pack(side="left", padx=(0, 6))

            self._packer_code = False
            self.btn_code_toggle = ctk.CTkButton(
                mode_row, text="🔢  สุ่มโค้ด  OFF",
                command=self._packer_code_toggle,
                fg_color=C["panel2"], text_color=C["text"],
                hover_color=C["panel"], font=ctk.CTkFont(FONT_UI, 9, "bold"),
                height=30, width=140, corner_radius=8)
            self.btn_code_toggle.pack(side="left", padx=(0, 6))

            self._packer_bump = False
            self.btn_bump_toggle = ctk.CTkButton(
                mode_row, text="🔼  บวมเวอร์ชัน  OFF",
                command=self._packer_bump_toggle,
                fg_color=C["panel2"], text_color=C["text"],
                hover_color=C["panel"], font=ctk.CTkFont(FONT_UI, 9, "bold"),
                height=30, width=160, corner_radius=8)
            self.btn_bump_toggle.pack(side="left", padx=(0, 6))

            self._packer_auto_inject = False
            self.btn_autoinject_toggle = ctk.CTkButton(
                mode_row, text="🌍  Auto-Inject เข้าโลก  OFF",
                command=self._packer_autoinject_toggle,
                fg_color=C["panel2"], text_color=C["text"],
                hover_color=C["panel"], font=ctk.CTkFont(FONT_UI, 9, "bold"),
                height=30, width=200, corner_radius=8)
            self.btn_autoinject_toggle.pack(side="left")

            ctk.CTkLabel(parent, text="  DETECTED PACKS",
                         font=ctk.CTkFont(FONT_UI, 8, "bold"),
                         text_color=C["text"]).pack(anchor="w", padx=12, pady=(8, 2))

            self.packer_preview = ctk.CTkScrollableFrame(
                parent, fg_color=C["bg"], corner_radius=8, height=140)
            self.packer_preview.pack(fill="x", padx=12, pady=(0, 6))
            self.packer_preview.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(parent, text="  OUTPUT",
                         font=ctk.CTkFont(FONT_UI, 8, "bold"),
                         text_color=C["text"]).pack(anchor="w", padx=12, pady=(4, 2))

            plog_frame = ctk.CTkFrame(parent, fg_color=C["log_bg"], corner_radius=8)
            plog_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

            self.packer_log = tk.Text(plog_frame, bg=C["log_bg"], fg=C["text"],
                                      font=("Consolas", 9), height=10,
                                      state="disabled", borderwidth=0,
                                      highlightthickness=0, wrap="word")
            self.packer_log.pack(side="left", fill="both", expand=True, padx=4, pady=4)

            plog_sb = ctk.CTkScrollbar(plog_frame, command=self.packer_log.yview)
            plog_sb.pack(side="right", fill="y", pady=4)
            self.packer_log.configure(yscrollcommand=plog_sb.set)

            self.packer_log.tag_config("ok",    foreground=C["log_ok"])
            self.packer_log.tag_config("err",   foreground=C["log_err"])
            self.packer_log.tag_config("warn",  foreground=C["log_warn"])
            self.packer_log.tag_config("info",  foreground=C["log_info"])
            self.packer_log.tag_config("muted", foreground=C["muted"])

            self._packer_src = None

        def _packer_log_write(self, msg, tag="info"):
            self.packer_log.configure(state="normal")
            self.packer_log.insert("end", msg + "\n", tag)
            self.packer_log.see("end")
            self.packer_log.configure(state="disabled")

        def _packer_select_folder(self):
            from tkinter import filedialog
            folder = filedialog.askdirectory(title="เลือกโฟลเดอร์ที่มี BP / RP อยู่ข้างใน")
            if not folder:
                return
            src = Path(folder)
            self._packer_src = src
            self.packer_folder_lbl.configure(text=str(src), text_color=COLORS["text"])
            self._packer_log_write(f"[SELECT] {src}", "info")
            self._packer_refresh_preview()

        def _packer_refresh_preview(self):
            """แสดง pack ที่เจอในโฟลเดอร์ต้นทาง (รูป + ชื่อ + UUID)"""
            C = COLORS
            for w in self.packer_preview.winfo_children():
                w.destroy()

            src = getattr(self, "_packer_src", None)
            if not src or not Path(src).is_dir():
                self.btn_pack.configure(state="disabled")
                return

            packs = self._detect_packs_in(Path(src))
            if not packs:
                ctk.CTkLabel(self.packer_preview,
                             text="ไม่พบ BP/RP ที่มี manifest.json ในโฟลเดอร์นี้",
                             font=ctk.CTkFont(FONT_UI, 9, "bold"),
                             text_color=C["log_warn"]).pack(anchor="w", pady=8, padx=8)
                self.btn_pack.configure(state="disabled")
                return

            # จัดกลุ่ม BP+RP ของแอดออนเดียวกันให้เหลือแถวเดียว
            infos = [p["info"] for p in packs if p.get("info")]
            groups = group_addon_packs(infos) if infos else []
            for g in groups:
                bp, rp = g["bp"], g["rp"]
                self._build_pack_row(self.packer_preview, {
                    "name":    g["name"],
                    "label":   g["label"],
                    "version": g["version"],
                    "icon":    g["icon"],
                    "bp_uuid": bp["uuid"] if bp else "",
                    "rp_uuid": rp["uuid"] if rp else "",
                    "bp_path": bp["path"] if bp else None,
                    "rp_path": rp["path"] if rp else None,
                    "source_note": "📁 " + "  +  ".join(
                        m["folder"] for m in g["members"]),
                }, icon_size=40)

            # pack ที่ไม่มี manifest (เดาจากชื่อโฟลเดอร์)
            for p in packs:
                if p.get("info"):
                    continue
                ctk.CTkLabel(self.packer_preview,
                             text=f"⚠️  {p['folder']}/  — ไม่มี manifest.json "
                                  f"(เดาว่าเป็น {p['type']})",
                             font=ctk.CTkFont(FONT_UI, 9, "bold"),
                             text_color=C["log_warn"], anchor="w"
                             ).pack(fill="x", padx=8, pady=2)

            self.btn_pack.configure(state="normal")

        @staticmethod
        def _detect_packs_in(src: Path):
            """หา BP/RP pack ในโฟลเดอร์ — คืน list ของ dict

            รองรับทั้งกรณีเลือกโฟลเดอร์แม่ (มี BP/RP เป็น subfolder)
            และเลือกโฟลเดอร์ pack ตรงๆ (มี manifest.json ที่ root)
            """
            def _mk(p: Path):
                info = read_pack_info(p)
                if info:
                    return {"type": info["kind"], "name": info["name"],
                            "version": info["version_s"], "folder": p.name,
                            "path": p, "uuid": info["uuid"],
                            "icon": info["icon"], "info": info}
                nl = p.name.lower()
                if any(x in nl for x in ("bp", "behavior", "behaviour")):
                    t = "BP"
                elif any(x in nl for x in ("rp", "resource")):
                    t = "RP"
                else:
                    return None
                return {"type": t, "name": p.name, "version": "?",
                        "folder": p.name, "path": p, "uuid": "",
                        "icon": None, "info": None}

            results = []
            if not src or not src.is_dir():
                return results

            if read_pack_info(src):                 # เลือกโฟลเดอร์ pack ตรงๆ
                d = _mk(src)
                return [d] if d else []

            try:
                entries = sorted(src.iterdir())
            except Exception:
                return results
            for sub in entries:
                if sub.is_dir():
                    d = _mk(sub)
                    if d:
                        results.append(d)
            return results

        def _packer_protect_toggle_update(self):
            C = COLORS
            turning_on = not self._packer_protect
            if turning_on and _detect_js_runtime() is None:
                from tkinter import messagebox
                ans = messagebox.askyesno(
                    "ไม่พบ Deno",
                    "JS obfuscation ต้องใช้ Deno\n\n"
                    "ติดตั้ง Deno อัตโนมัติเลยไหม?\n"
                    "(ต้องการอินเทอร์เน็ต ~30 MB)"
                )
                if ans:
                    threading.Thread(target=self._install_deno_bg, daemon=True).start()
                    return
            self._packer_protect = not self._packer_protect
            if self._packer_protect:
                self.btn_protect_toggle.configure(
                    text="🔒  ล็อคโค้ด  ON",
                    fg_color=C["accent2"], text_color="white")
            else:
                self.btn_protect_toggle.configure(
                    text="🔓  ล็อคโค้ด  OFF",
                    fg_color=C["panel2"], text_color=C["text"])

        def _install_deno_bg(self):
            """ติดตั้ง Deno ผ่าน PowerShell (background thread)"""
            def plog(msg, tag=""):
                self.packer_log.configure(state="normal")
                self.packer_log.insert("end", msg + "\n", tag)
                self.packer_log.see("end")
                self.packer_log.configure(state="disabled")

            plog("── กำลังติดตั้ง Deno... ──", "info")
            try:
                result = run_quiet(
                    ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                     "-Command",
                     "irm https://deno.land/install.ps1 | iex"],
                    capture_output=True, encoding="utf-8", errors="replace", timeout=120
                )
                if result.returncode == 0:
                    plog("  ✓ ติดตั้ง Deno สำเร็จ", "info")
                    # เพิ่ม %USERPROFILE%\.deno\bin เข้า PATH ของ process นี้
                    deno_bin = Path.home() / ".deno" / "bin"
                    if deno_bin.exists():
                        os.environ["PATH"] = str(deno_bin) + os.pathsep + os.environ.get("PATH", "")
                    # reset cache แล้ว detect ใหม่
                    global _JS_RUNTIME_CHECKED, _JS_RUNTIME
                    _JS_RUNTIME_CHECKED = False
                    _JS_RUNTIME = None
                    runtime = _detect_js_runtime()
                    if runtime:
                        plog(f"  ✓ ตรวจพบ {runtime} พร้อมใช้งานแล้ว", "info")
                        # เปิด Protect ON
                        self.root.after(0, self._packer_protect_toggle_update)
                    else:
                        plog("  ⚠️  ติดตั้งแล้วแต่ยังหา deno ไม่เจอ — ลอง restart โปรแกรม", "err")
                else:
                    plog(f"  ✗ ติดตั้งล้มเหลว:\n{result.stderr}", "err")
            except Exception as ex:
                plog(f"  ✗ ERROR: {ex}", "err")

        def _packer_uuid_toggle_update(self):
            C = COLORS
            self._uuid_randomize = not self._uuid_randomize
            if self._uuid_randomize:
                self.btn_uuid_toggle.configure(
                    text="🎲  สุ่ม UUID  ON",
                    fg_color=C["accent"], text_color="white")
            else:
                self.btn_uuid_toggle.configure(
                    text="🎲  สุ่ม UUID  OFF",
                    fg_color=C["panel2"], text_color=C["text"])

        def _packer_bump_toggle(self):
            """เปิด/ปิด: บวมเลข version ในต้นฉบับอัตโนมัติทุกครั้งที่แพ็ค"""
            C = COLORS
            self._packer_bump = not self._packer_bump
            if self._packer_bump:
                self.btn_bump_toggle.configure(
                    text="🔼  บวมเวอร์ชัน  ON",
                    fg_color=C["accent"], text_color="white")
                self._packer_log_write(
                    "[BUMP] เปิด — จะบวมเลข version (patch +1) ในไฟล์ต้นฉบับ "
                    "ทุกครั้งที่แพ็ค  เช่น 1.0.0 → 1.0.1 → 1.0.2 ...", "ok")
            else:
                self.btn_bump_toggle.configure(
                    text="🔼  บวมเวอร์ชัน  OFF",
                    fg_color=C["panel2"], text_color=C["text"])
                self._packer_log_write("[BUMP] ปิด — ใช้เลข version เดิม", "muted")

        def _packer_code_toggle(self):
            """เปิด/ปิด: สุ่มโค้ดต่อท้าย identifier ภายในแอดออน กันชนกับแอดออนอื่น"""
            C = COLORS
            self._packer_code = not self._packer_code
            if self._packer_code:
                self.btn_code_toggle.configure(
                    text="🔢  สุ่มโค้ด  ON",
                    fg_color=C["accent"], text_color="white")
                self._packer_log_write(
                    "[CODE] เปิด — จะสุ่มโค้ดต่อท้ายชื่อ geometry / animation / "
                    "particle / ไฟล์ texture แล้วแก้ทุก reference ให้ตรง "
                    "กันชนกับแอดออนอื่น (เข้าเกมเล่นได้ปกติ)", "ok")
            else:
                self.btn_code_toggle.configure(
                    text="🔢  สุ่มโค้ด  OFF",
                    fg_color=C["panel2"], text_color=C["text"])
                self._packer_log_write("[CODE] ปิด — ใช้ชื่อเดิม", "muted")

        def _packer_autoinject_toggle(self):
            """เปิด/ปิด: แพ็คเสร็จแล้วยัดเข้าโลกให้อัตโนมัติ (เหมือนหน้า Main)"""
            C = COLORS
            self._packer_auto_inject = not self._packer_auto_inject
            if self._packer_auto_inject:
                self.btn_autoinject_toggle.configure(
                    text="🌍  Auto-Inject เข้าโลก  ON",
                    fg_color=C["accent"], text_color="white")
                self._packer_log_write(
                    "[AUTO-INJECT] เปิด — แพ็คเสร็จจะ inject เข้า World/ "
                    "แล้ว export World.mcworld ให้เลย", "ok")
            else:
                self.btn_autoinject_toggle.configure(
                    text="🌍  Auto-Inject เข้าโลก  OFF",
                    fg_color=C["panel2"], text_color=C["text"])
                self._packer_log_write("[AUTO-INJECT] ปิด — แพ็คอย่างเดียว", "muted")

        @staticmethod
        def _minecraft_procs():
            """คืนชื่อ process ของ Minecraft Bedrock ที่กำลังรันอยู่"""
            names = ("Minecraft.Windows.exe",)
            running = []
            try:
                r = run_quiet(["tasklist", "/FO", "CSV", "/NH"],
                              capture_output=True, encoding="utf-8",
                              errors="replace", timeout=10)
                out = (r.stdout or "").lower()
                for n in names:
                    if n.lower() in out:
                        running.append(n)
            except Exception:
                pass
            return running

        def _close_minecraft(self):
            """สั่งปิด Minecraft Bedrock แล้วรอจน process หายจริง"""
            for n in ("Minecraft.Windows.exe",):
                try:
                    run_quiet(["taskkill", "/IM", n, "/F", "/T"],
                              capture_output=True, timeout=15)
                except Exception:
                    pass
            for _ in range(24):        # รอสูงสุด ~6 วินาที
                if not self._minecraft_procs():
                    return True
                time.sleep(0.25)
            return not self._minecraft_procs()

        def _play_world(self):
            """เปิด Map/World.mcworld → Minecraft จะ import โลกเข้าเกมให้เลย

            ถ้า Minecraft เปิดค้างอยู่ จะถามให้ปิดก่อน (ไม่งั้นบางทีเกม
            ไม่ import โลกใหม่ให้ — แค่สลับหน้ามาเฉยๆ)
            """
            from tkinter import messagebox
            mc = self.inj.map_dir / "World.mcworld"
            if not mc.exists():
                messagebox.showwarning(
                    "ยังไม่มีไฟล์โลก",
                    f"ไม่พบ:\n{mc}\n\n"
                    "ลอง inject แอดออนสักตัวก่อน (หรือกด Reset) "
                    "เพื่อให้ระบบ export World.mcworld ออกมา")
                return

            do_close = False
            if self._minecraft_procs():
                do_close = messagebox.askyesno(
                    "Minecraft เปิดอยู่",
                    "ตอนนี้ Minecraft กำลังเปิดอยู่\n\n"
                    "ปิดก่อนเข้าเกมใหม่ไหม? (แนะนำ — ไม่งั้นบางที "
                    "เกมจะไม่ import โลกใหม่ให้)\n\n"
                    "⚠️ ถ้ามีอะไรยังไม่ได้เซฟในเกม อาจหาย",
                    icon="warning")

            def _go():
                if do_close:
                    self._enqueue_log("[PLAY] กำลังปิด Minecraft ...")
                    ok = self._close_minecraft()
                    self._enqueue_log("[PLAY] ปิด Minecraft แล้ว"
                                      if ok else
                                      "[PLAY] ปิดไม่สำเร็จ — เปิดโลกต่อเลย")
                    time.sleep(0.6)      # เผื่อเวลาให้เกมปล่อยไฟล์
                self._enqueue_log(f"[PLAY] เปิด {mc.name} → Minecraft ...")
                try:
                    os.startfile(str(mc))
                except Exception as ex:
                    self._enqueue_log(f"[PLAY] เปิดไม่ได้: {ex} — เปิดโฟลเดอร์ให้แทน")
                    self._open_path(mc)

            threading.Thread(target=_go, daemon=True).start()

        def _run_check_encoding(self):
            """เปิดไฟล์ .zip/.mcaddon/.mcpack แล้วแสดง encoding ของแต่ละไฟล์ใน packer log"""
            from tkinter import filedialog
            path = filedialog.askopenfilename(
                title="เลือกไฟล์เพื่อ Check Encoding",
                filetypes=[("Addon / Zip", "*.mcaddon *.mcpack *.zip"), ("All files", "*.*")]
            )
            if not path:
                return

            TEXT_EXT = {'.js', '.ts', '.json', '.mcfunction', '.lang', '.txt', '.md'}

            def classify(data: bytes):
                b = data[:16]
                hex_str = ' '.join(f'{x:02X}' for x in b)
                sample = data[:512]
                nulls  = sample.count(0x00)
                ctrl   = sum(1 for x in sample if x < 0x09 or (0x0e <= x <= 0x1f))
                bad_pct = (nulls + ctrl) / max(len(sample), 1)
                if bad_pct > 0.05 or nulls > 0:
                    kind = "BINARY/ENCRYPTED"
                else:
                    # ลอง utf-8
                    try:
                        sample.decode('utf-8', errors='strict')
                        kind = "TEXT (UTF-8)"
                    except UnicodeDecodeError:
                        kind = "TEXT (non-UTF8)"
                return kind, hex_str

            def plog(msg, tag=None):
                self.packer_log.configure(state="normal")
                self.packer_log.insert("end", msg + "\n", tag or "")
                self.packer_log.see("end")
                self.packer_log.configure(state="disabled")

            self.packer_log.configure(state="normal")
            self.packer_log.delete("1.0", "end")
            self.packer_log.configure(state="disabled")

            plog(f"── Check Encoding: {Path(path).name} ──", "info")
            try:
                with zipfile.ZipFile(path) as z:
                    names = sorted(n for n in z.namelist() if not n.endswith('/'))
                    for name in names:
                        ext = Path(name).suffix.lower()
                        if ext not in TEXT_EXT:
                            continue
                        data = z.read(name)
                        kind, hex_str = classify(data)
                        tag = "err" if "BINARY" in kind else ""
                        plog(f"  [{kind}] {name}", tag)
                        plog(f"          {hex_str}", "muted")
            except Exception as ex:
                plog(f"ERROR: {ex}", "err")
            plog("── เสร็จแล้ว ──", "muted")

        # ── GAME FILES TAB ────────────────────────────────────────────────────

        def _build_tab_game(self, parent):
            C = COLORS

            head = ctk.CTkFrame(parent, fg_color="transparent")
            head.pack(fill="x", padx=12, pady=(12, 2))
            ctk.CTkLabel(head, text="🎮  GAME FILES — แอดออน / โลก ที่อยู่ในเกม",
                         font=ctk.CTkFont(FONT_UI, 9, "bold"),
                         text_color=C["text"]).pack(side="left")
            self._ctkbtn(head, "⟳  Refresh", self._refresh_game_view,
                         C["panel2"], text_color=C["text"], height=28, width=90
                         ).pack(side="right")

            # ── แถบสลับโหมด + ค้นหา ────────────────────────────────────────
            bar = ctk.CTkFrame(parent, fg_color="transparent")
            bar.pack(fill="x", padx=12, pady=(4, 4))

            self.btn_game_addons = ctk.CTkButton(
                bar, text="📦  แอดออนในเกม",
                command=lambda: self._set_game_mode("addons"),
                fg_color=C["accent"], text_color="white", hover_color=C["accent"],
                font=ctk.CTkFont(FONT_UI, 9, "bold"), height=30, width=150,
                corner_radius=8)
            self.btn_game_addons.pack(side="left", padx=(0, 6))

            self.btn_game_worlds = ctk.CTkButton(
                bar, text="🌍  โลกในเกม",
                command=lambda: self._set_game_mode("worlds"),
                fg_color=C["panel2"], text_color=C["text"], hover_color=C["panel"],
                font=ctk.CTkFont(FONT_UI, 9, "bold"), height=30, width=130,
                corner_radius=8)
            self.btn_game_worlds.pack(side="left", padx=(0, 12))

            self.game_search = ctk.CTkEntry(
                bar, placeholder_text="🔍  ค้นหาชื่อ / UUID ...",
                font=ctk.CTkFont(FONT_UI, 9), height=30, width=240,
                corner_radius=8, fg_color=C["panel2"], border_width=0)
            self.game_search.pack(side="left")
            self.game_search.bind("<KeyRelease>", lambda e: self._render_game_view())

            self.game_info_lbl = ctk.CTkLabel(
                parent, text="", font=ctk.CTkFont(FONT, 8),
                text_color=C["muted"], anchor="w")
            self.game_info_lbl.pack(fill="x", padx=14, pady=(0, 4))

            self.game_scroll = ctk.CTkScrollableFrame(
                parent, fg_color=C["bg"], corner_radius=8)
            self.game_scroll.pack(fill="both", expand=True, padx=12, pady=(0, 12))
            self.game_scroll.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(self.game_scroll,
                         text="กด ⟳ Refresh เพื่ออ่านข้อมูลจากเกม",
                         font=ctk.CTkFont(FONT_UI, 10, "bold"),
                         text_color=C["muted"]).pack(pady=24)

        def _set_game_mode(self, mode):
            C = COLORS
            self._game_mode = mode
            on  = (C["accent"], "white")
            off = (C["panel2"], C["text"])
            a, w = (on, off) if mode == "addons" else (off, on)
            self.btn_game_addons.configure(fg_color=a[0], text_color=a[1])
            self.btn_game_worlds.configure(fg_color=w[0], text_color=w[1])
            self._refresh_game_view()

        def _game_clear(self, message=None, color=None):
            C = COLORS
            for w in self.game_scroll.winfo_children():
                w.destroy()
            if message:
                ctk.CTkLabel(self.game_scroll, text=message,
                             font=ctk.CTkFont(FONT_UI, 10, "bold"),
                             text_color=color or C["muted"],
                             wraplength=640, justify="left").pack(pady=24, padx=12)

        def _refresh_game_view(self):
            """สแกนไฟล์เกมใน background แล้วค่อยวาด UI"""
            self._game_clear("⏳  กำลังอ่านข้อมูลจากเกม ...")
            threading.Thread(target=self._game_scan_bg, daemon=True).start()

        def _game_scan_bg(self):
            try:
                cms = find_com_mojang_dirs()
                if not cms:
                    self.root.after(0, lambda: self._game_clear(
                        "❌  ไม่พบ Minecraft Bedrock บนเครื่องนี้\n\n"
                        "มองหาที่ %LOCALAPPDATA%\\Packages\\Microsoft.MinecraftUWP_*"
                        "\\LocalState\\games\\com.mojang",
                        COLORS["log_err"]))
                    return

                index, packs, worlds = {}, [], []
                for cm in cms:
                    for p in scan_game_packs(cm):
                        packs.append(p)
                        if p["uuid"]:
                            index.setdefault(p["uuid"], p)
                    worlds.extend(list_game_worlds(cm))

                groups = group_addon_packs(packs)
                groups.sort(key=lambda g: g["name"].lower())

                self._game_data = {"dirs": cms, "addons": groups,
                                   "worlds": worlds, "index": index}
                self.root.after(0, self._render_game_view)
            except Exception as ex:
                self.root.after(0, lambda e=ex: self._game_clear(
                    f"❌  อ่านข้อมูลไม่สำเร็จ: {e}", COLORS["log_err"]))

        def _render_game_view(self):
            C = COLORS
            data = self._game_data
            if not data:
                return
            q = (self.game_search.get() or "").strip().lower()
            self._game_clear()

            if self._game_mode == "addons":
                items = data["addons"]
                if q:
                    def _match(g):
                        blob = g["name"].lower()
                        for m in g["members"]:
                            blob += " " + m["uuid"].lower() + " " + m["folder"].lower()
                        return q in blob
                    items = [g for g in items if _match(g)]

                self.game_info_lbl.configure(
                    text=f"com.mojang: {'   |   '.join(str(d) for d in data['dirs'])}"
                         f"      •  แอดออน {len(items)}/{len(data['addons'])} รายการ")

                if not items:
                    self._game_clear("ไม่พบแอดออนที่ตรงกับคำค้น")
                    return

                for g in items:
                    bp, rp = g["bp"], g["rp"]
                    srcs = sorted({m["source"] for m in g["members"] if m.get("source")})
                    self._build_pack_row(self.game_scroll, {
                        "name":    g["name"],
                        "label":   g["label"],
                        "version": g["version"],
                        "icon":    g["icon"],
                        "bp_uuid": bp["uuid"] if bp else "",
                        "rp_uuid": rp["uuid"] if rp else "",
                        "bp_path": bp["path"] if bp else None,
                        "rp_path": rp["path"] if rp else None,
                        "members": g["members"],
                        "source_note": "📁 " + "  ·  ".join(srcs),
                    }, icon_size=48, on_remove=self._remove_game_pack)
            else:
                worlds = data["worlds"]
                if q:
                    worlds = [w for w in worlds if q in w["name"].lower()]
                self.game_info_lbl.configure(
                    text=f"minecraftWorlds  •  โลก {len(worlds)}/{len(data['worlds'])} รายการ "
                         f"(เรียงตามที่เล่นล่าสุด)")
                if not worlds:
                    self._game_clear("ไม่พบโลกที่ตรงกับคำค้น")
                    return
                for w in worlds:
                    self._build_world_row(w, data["index"])

        def _build_world_row(self, world, index):
            """แถวของโลก 1 อัน — กดเพื่อกางดูว่าใช้แอดออนอะไรบ้าง"""
            C = COLORS
            card = ctk.CTkFrame(self.game_scroll, fg_color=C["panel2"], corner_radius=8)
            card.pack(fill="x", pady=3, padx=2)

            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x")

            self._icon_widget(top, world["icon"], "🌍", 48
                              ).pack(side="left", padx=(8, 10), pady=8)

            mid = ctk.CTkFrame(top, fg_color="transparent")
            mid.pack(side="left", fill="x", expand=True, pady=6)
            ctk.CTkLabel(mid, text=world["name"],
                         font=ctk.CTkFont(FONT_UI, 11, "bold"),
                         text_color=C["text"], anchor="w").pack(fill="x", anchor="w")
            ts = datetime.fromtimestamp(world["mtime"]).strftime("%Y-%m-%d %H:%M") \
                 if world["mtime"] else "?"
            ctk.CTkLabel(mid, text=f"{world['path'].name}   •   แก้ไขล่าสุด {ts}",
                         font=ctk.CTkFont(FONT, 8), text_color=C["muted"],
                         anchor="w").pack(fill="x", anchor="w")

            btns = ctk.CTkFrame(top, fg_color="transparent")
            btns.pack(side="right", padx=8)

            detail = ctk.CTkFrame(card, fg_color=C["bg"], corner_radius=6)
            state = {"open": False, "loaded": False}

            def _toggle():
                if state["open"]:
                    detail.pack_forget()
                    state["open"] = False
                    btn_show.configure(text="แอดออน  ▾")
                    return
                if not state["loaded"]:
                    state["loaded"] = True
                    try:
                        groups = world_addon_list(world["path"], index)
                    except Exception as ex:
                        groups = []
                        ctk.CTkLabel(detail, text=f"อ่านไม่ได้: {ex}",
                                     font=ctk.CTkFont(FONT_UI, 9, "bold"),
                                     text_color=C["log_err"]).pack(anchor="w", padx=8, pady=6)
                    if not groups:
                        ctk.CTkLabel(detail, text="โลกนี้ไม่ได้ใช้แอดออนใดเลย",
                                     font=ctk.CTkFont(FONT_UI, 9, "bold"),
                                     text_color=C["muted"]).pack(anchor="w", padx=10, pady=8)
                    for g in groups:
                        bp, rp = g["bp"], g["rp"]
                        self._build_pack_row(detail, {
                            "name":    g["name"],
                            "label":   g["label"],
                            "version": g["version"],
                            "icon":    g["icon"],
                            "bp_uuid": bp["uuid"] if bp else "",
                            "rp_uuid": rp["uuid"] if rp else "",
                            "bp_path": bp["path"] if bp else None,
                            "rp_path": rp["path"] if rp else None,
                            "members": g["members"],
                            "source_note": "📁 " + "  ·  ".join(
                                sorted({m["source"] for m in g["members"]
                                        if m.get("source")})),
                        }, icon_size=34,
                            on_remove=lambda e, wp=world["path"]:
                                self._remove_world_pack(wp, e))
                detail.pack(fill="x", padx=8, pady=(0, 8))
                state["open"] = True
                btn_show.configure(text="แอดออน  ▴")

            btn_show = ctk.CTkButton(
                btns, text="แอดออน  ▾", width=90, height=26,
                fg_color=C["accent"], text_color="white", hover_color=C["panel"],
                font=ctk.CTkFont(FONT_UI, 8, "bold"), corner_radius=6,
                command=_toggle)
            btn_show.pack(side="left", padx=2)

            ctk.CTkButton(btns, text="📂", width=32, height=26,
                          fg_color=C["panel"], text_color=C["text"],
                          hover_color=C["accent"],
                          font=ctk.CTkFont(FONT_UI, 10), corner_radius=6,
                          command=lambda d=world["path"]: self._open_path(d)
                          ).pack(side="left", padx=2)

        # ── ลบแอดออนในแท็บ Game Files ────────────────────────────────────────

        def _remove_game_pack(self, entry):
            """ลบแอดออนออกจากเกมถาวร (ลบโฟลเดอร์ pack ใน com.mojang)"""
            from tkinter import messagebox
            name    = entry.get("name", "?")
            members = entry.get("members", [])
            paths   = [m.get("path") for m in members if m.get("path")]
            if not paths:
                messagebox.showinfo(
                    "ลบไม่ได้",
                    f"'{name}' ไม่มีไฟล์โฟลเดอร์จริง (อาจเป็นการอ้างอิงที่ค้างอยู่)")
                return
            folder_lines = "\n".join(f"  • {Path(p).parent.name}/{Path(p).name}"
                                     for p in paths)
            if not messagebox.askyesno(
                    "ลบแอดออนออกจากเกม",
                    f"ลบ '{name}' ออกจาก Minecraft ถาวร?\n\n"
                    f"จะลบ {len(paths)} โฟลเดอร์:\n{folder_lines}\n\n"
                    "⚠️ โลกที่ใช้แอดออนนี้อยู่จะหาไฟล์ไม่เจอ\n"
                    "การลบนี้ย้อนกลับไม่ได้",
                    icon="warning"):
                return

            def _do():
                removed = 0
                for p in paths:
                    try:
                        if p and Path(p).exists():
                            shutil.rmtree(p, ignore_errors=True)
                            if not Path(p).exists():
                                removed += 1
                    except Exception:
                        pass
                self.root.after(0, lambda: self._enqueue_log(
                    f"[GAME] ลบ '{name}' ออกจากเกม — {removed}/{len(paths)} โฟลเดอร์"))
                self.root.after(0, self._refresh_game_view)

            threading.Thread(target=_do, daemon=True).start()

        def _remove_world_pack(self, world_path, entry):
            """เอาแอดออนออกจากโลกที่ระบุ

            - แอดออนที่ฝังในโฟลเดอร์โลก → ลบโฟลเดอร์ + ตัดการอ้างอิง
            - แอดออน global ที่โลกอ้างถึง → ตัดการอ้างอิงอย่างเดียว (ไม่ลบไฟล์)
            """
            from tkinter import messagebox
            name    = entry.get("name", "?")
            members = entry.get("members", [])
            wp      = Path(world_path)
            has_embedded = any(m.get("source") == "world" and m.get("path")
                               for m in members)
            detail = ("แอดออนนี้ฝังอยู่ในโฟลเดอร์โลก → จะลบไฟล์ออกด้วย"
                      if has_embedded else
                      "แอดออนนี้เป็นแบบ global → จะตัดการอ้างอิงออกเท่านั้น (ไฟล์ยังอยู่)")
            if not messagebox.askyesno(
                    "เอาแอดออนออกจากโลก",
                    f"เอา '{name}' ออกจากโลก '{wp.name}'?\n\n{detail}",
                    icon="warning"):
                return

            try:
                world_root = str(wp.resolve()).lower()
            except Exception:
                world_root = str(wp).lower()

            def _do():
                removed_refs = removed_dirs = 0
                for mm in members:
                    kind  = mm.get("kind", "BP")
                    jname = ("world_behavior_packs.json" if kind == "BP"
                             else "world_resource_packs.json")
                    jf = wp / jname
                    if mm.get("uuid"):
                        try:
                            lst = ensure_json_list(jf)
                            new = [x for x in lst if x.get("pack_id") != mm["uuid"]]
                            if len(new) != len(lst):
                                write_json(jf, new)
                                removed_refs += 1
                        except Exception:
                            pass
                    # ลบโฟลเดอร์เฉพาะที่อยู่ในโลกนี้จริง (กันลบ global pack)
                    mpath = mm.get("path")
                    if mm.get("source") == "world" and mpath and Path(mpath).exists():
                        try:
                            if str(Path(mpath).resolve()).lower().startswith(world_root):
                                shutil.rmtree(mpath, ignore_errors=True)
                                if not Path(mpath).exists():
                                    removed_dirs += 1
                        except Exception:
                            pass
                self.root.after(0, lambda: self._enqueue_log(
                    f"[WORLD] เอา '{name}' ออกจาก {wp.name} — "
                    f"ตัดอ้างอิง {removed_refs}, ลบโฟลเดอร์ {removed_dirs}"))
                self.root.after(0, self._refresh_game_view)

            threading.Thread(target=_do, daemon=True).start()

        # ── UNLOCK TAB ────────────────────────────────────────────────────────────

        def _build_tab_unlock(self, parent):
            C = COLORS
            ctk.CTkLabel(parent, text="  🔓  UNLOCK — ถอดการล็อคโค้ด",
                         font=ctk.CTkFont(FONT_UI, 9, "bold"),
                         text_color=C["text"]).pack(anchor="w", padx=12, pady=(12, 2))
            ctk.CTkLabel(parent,
                         text="ถอดทุกไฟล์ในโฟลเดอร์/ไฟล์บีบอัด — รวม manifest.json, "
                              "โฟลเดอร์ซ้อนหลายชั้น และ .mcpack ที่ซ้อนอยู่ใน .mcaddon\n"
                              "JS: คลาย _0x…/string-array ด้วย webcrack   "
                              "JSON/ข้อความ: ถอด \\uXXXX และชั้น hex/base64 ที่ซ้อนกัน",
                         font=ctk.CTkFont(FONT_UI, 9, "bold"), text_color=C["text"],
                         wraplength=720, justify="left"
                         ).pack(anchor="w", padx=12, pady=(0, 8))

            btn_row = ctk.CTkFrame(parent, fg_color="transparent")
            btn_row.pack(fill="x", padx=12, pady=(0, 4))

            self._ctkbtn(btn_row, "📂  เลือกโฟลเดอร์",
                         lambda: self._unlock_run(mode="folder"),
                         C["accent"], height=32).pack(side="left", padx=(0, 6))
            self._ctkbtn(btn_row, "📦  เลือกไฟล์ (.zip / .mcaddon / .mcpack)",
                         lambda: self._unlock_run(mode="file"),
                         C["accent"], height=32).pack(side="left", padx=(0, 6))
            self._ctkbtn(btn_row, "⚙  ติดตั้ง/เช็ค webcrack",
                         self._unlock_setup_tools,
                         C["panel2"], text_color=C["text"], height=32
                         ).pack(side="left")

            opt_row = ctk.CTkFrame(parent, fg_color="transparent")
            opt_row.pack(fill="x", padx=12, pady=(0, 8))
            self._unlock_deep = True
            self.btn_unlock_deep = ctk.CTkButton(
                opt_row, text="🧩  ใช้ webcrack (ถอดลึก)  ON",
                command=self._unlock_deep_toggle,
                fg_color=C["accent"], text_color="white",
                hover_color=C["panel"], font=ctk.CTkFont(FONT_UI, 9, "bold"),
                height=28, width=210, corner_radius=8)
            self.btn_unlock_deep.pack(side="left")

            ctk.CTkLabel(parent, text="  OUTPUT",
                         font=ctk.CTkFont(FONT_UI, 8, "bold"),
                         text_color=C["text"]).pack(anchor="w", padx=12, pady=(4, 2))

            ulog_frame = ctk.CTkFrame(parent, fg_color=C["log_bg"], corner_radius=8)
            ulog_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

            self.unlock_log = tk.Text(ulog_frame, bg=C["log_bg"], fg=C["text"],
                                      font=("Consolas", 9),
                                      state="disabled", wrap="word",
                                      relief="flat", bd=0, highlightthickness=0)
            usb = ctk.CTkScrollbar(ulog_frame, command=self.unlock_log.yview)
            self.unlock_log.configure(yscrollcommand=usb.set)
            self.unlock_log.pack(side="left", fill="both", expand=True, padx=4, pady=4)
            usb.pack(side="right", fill="y", pady=4)

            for tag, fg in [("ok", C["log_ok"]), ("err", C["log_err"]),
                            ("info", C["log_info"]), ("muted", C["muted"])]:
                self.unlock_log.tag_config(tag, foreground=fg)

        def _unlock_log_write(self, msg, tag=""):
            self.unlock_log.configure(state="normal")
            self.unlock_log.insert("end", msg + "\n", tag)
            self.unlock_log.see("end")
            self.unlock_log.configure(state="disabled")


        def _ulog(self, msg, tag=""):
            """เขียน unlock log จาก background thread ได้อย่างปลอดภัย"""
            self.root.after(0, lambda m=msg, t=tag: self._unlock_log_write(m, t))

        def _unlock_deep_toggle(self):
            C = COLORS
            self._unlock_deep = not self._unlock_deep
            if self._unlock_deep:
                self.btn_unlock_deep.configure(
                    text="🧩  ใช้ webcrack (ถอดลึก)  ON",
                    fg_color=C["accent"], text_color="white")
            else:
                self.btn_unlock_deep.configure(
                    text="🧩  ใช้ webcrack (ถอดลึก)  OFF",
                    fg_color=C["panel2"], text_color=C["text"])
                self._ulog("[UNLOCK] ปิด webcrack — จะถอดเฉพาะ escape/JSON "
                           "ด้วย Python (เร็วกว่าแต่ไม่คลาย string-array)", "muted")

        def _unlock_setup_tools(self):
            """ติดตั้ง/ตรวจ webcrack (ทำใน background เพราะ npm install ใช้เวลา)"""
            def _do():
                self._ulog("── ตรวจเครื่องมือถอดรหัส ──", "info")
                script = ensure_webcrack(lambda m: self._ulog(m, "ok"))
                if script:
                    self._ulog(f"  พร้อมใช้งานที่ {TOOLS_DIR}", "muted")
                else:
                    self._ulog("  ใช้ไม่ได้ — ต้องติดตั้ง Node.js จาก "
                               "https://nodejs.org แล้วลองใหม่", "err")
            threading.Thread(target=_do, daemon=True).start()

        def _unlock_run(self, mode="folder"):
            from tkinter import filedialog
            if mode == "folder":
                path_str = filedialog.askdirectory(title="เลือกโฟลเดอร์ที่ต้องการ Unlock")
                if not path_str:
                    return
                src = Path(path_str)
                out = src.parent / (src.name + "_unlocked")
            else:
                path_str = filedialog.askopenfilename(
                    title="เลือกไฟล์ที่ต้องการ Unlock",
                    filetypes=[("Addon / Zip", "*.mcaddon *.mcpack *.zip *.mcworld"),
                               ("All files", "*.*")])
                if not path_str:
                    return
                src = Path(path_str)
                out = src.parent / (src.stem + "_unlocked")
            threading.Thread(target=self._unlock_job, args=(src, out),
                             daemon=True).start()

        def _unlock_job(self, src: Path, out: Path):
            """คัดลอกไปที่ out แล้วปลดล็อคทุกไฟล์ (ต้นฉบับไม่ถูกแตะ)"""
            t0 = time.time()
            self.unlock_log.configure(state="normal")
            self.unlock_log.delete("1.0", "end")
            self.unlock_log.configure(state="disabled")
            self._ulog(f"── Unlock: {src.name} → {out.name}/ ──", "info")

            try:
                # ── เตรียมโฟลเดอร์ปลายทาง ──────────────────────────────
                if out.exists():
                    force_rmtree(out)
                if src.is_dir():
                    shutil.copytree(src, out)
                else:
                    if not zipfile.is_zipfile(src):
                        self._ulog("  ✗ ไม่ใช่ไฟล์บีบอัดที่อ่านได้", "err")
                        return
                    out.mkdir(parents=True, exist_ok=True)
                    with zipfile.ZipFile(src) as z:
                        for member in z.namelist():
                            target = (out / member).resolve()
                            if not str(target).startswith(str(out.resolve())):
                                continue          # กัน zip-slip
                            if member.endswith("/"):
                                target.mkdir(parents=True, exist_ok=True)
                            else:
                                target.parent.mkdir(parents=True, exist_ok=True)
                                target.write_bytes(z.read(member))

                # ── เตรียม webcrack ถ้าเปิดโหมดถอดลึก ───────────────────
                script = None
                if self._unlock_deep:
                    script = ensure_webcrack(lambda m: self._ulog(m, "ok"))
                    if script is None:
                        self._ulog("  [UNLOCK] ไปต่อด้วย Python อย่างเดียว", "muted")

                total_js = len(list(out.rglob("*.js"))) + len(list(out.rglob("*.ts")))
                if script and total_js > 30:
                    self._ulog(f"  มีไฟล์ JS {total_js} ไฟล์ — "
                               f"อาจใช้เวลาสักครู่ ...", "muted")

                st = unlock_tree(out, lambda m: self._ulog(m, "ok"), script)

                dt = time.time() - t0
                self._ulog("─" * 46, "muted")
                self._ulog(f"  JSON ถอดแล้ว        : {st['json']}", "ok")
                self._ulog(f"  JS ถอดด้วย webcrack : {st['js_wc']}", "ok")
                self._ulog(f"  JS ถอดด้วย Python   : {st['js_py']}", "ok")
                self._ulog(f"  ไฟล์ข้อความอื่น      : {st['text']}", "ok")
                if st["archives"]:
                    self._ulog(f"  แตกไฟล์ซ้อนข้างใน    : {st['archives']}", "ok")
                if st["layers"]:
                    self._ulog(f"  ชั้นเข้ารหัสที่คลาย   : {st['layers']} "
                               f"(hex/base64/unicode)", "ok")
                if st["decoy"]:
                    self._ulog(f"  ⚠️  ไฟล์ที่ดูเป็นโค้ดหลอก : {st['decoy']} "
                               f"(ใส่ไว้กันคนแกะ ไม่ได้ถูกเรียกใช้จริง)", "muted")
                if st["errors"]:
                    self._ulog(f"  ข้อผิดพลาด          : {st['errors']}", "err")
                self._ulog(f"── เสร็จใน {dt:.1f} วินาที  บันทึกที่:\n   {out} ──", "ok")
            except Exception as ex:
                self._ulog(f"ERROR: {ex}", "err")

        def _plog(self, msg, tag="info"):
            """เขียน packer log จาก background thread ได้อย่างปลอดภัย"""
            self.root.after(0, lambda m=msg, t=tag: self._packer_log_write(m, t))

        def _packer_run(self):
            src = getattr(self, "_packer_src", None)
            if not src or not Path(src).is_dir():
                self._packer_log_write("[ERROR] ยังไม่ได้เลือกโฟลเดอร์", "err")
                return
            src = Path(src)
            if not self._detect_packs_in(src):
                self._packer_log_write("[ERROR] ไม่พบ pack ใดเลยในโฟลเดอร์นี้", "err")
                return

            randomize_uuid = self._uuid_randomize
            do_code        = self._packer_code
            do_protect     = self._packer_protect
            auto_inject    = self._packer_auto_inject
            do_bump        = self._packer_bump

            out_path = src / (src.name + ".mcaddon")
            work     = src.parent / (src.name + "_work")

            flags = " + ".join(filter(None, [
                "บวมเวอร์ชัน" if do_bump        else "",
                "สุ่ม UUID"   if randomize_uuid else "",
                "สุ่มโค้ด"    if do_code       else "",
                "ล็อคโค้ด"    if do_protect    else "",
                "Auto-Inject" if auto_inject   else ""]))
            self._packer_log_write(
                f"[PACK] กำลังสร้าง {out_path.name}"
                f"{f'  ({flags})' if flags else ''} ...", "info")

            def _do():
                created_work = False
                try:
                    # ── 0) บวมเลข version ในต้นฉบับก่อน (เพื่อให้ clone ได้ของใหม่) ──
                    if do_bump:
                        src_mfs = [i["path"] / "manifest.json"
                                   for i in self._detect_packs_in(src)
                                   if (i["path"] / "manifest.json").exists()]
                        for name, old, new in bump_pack_versions(src_mfs, "patch"):
                            self._plog(
                                f"  🔼 {name}: v{'.'.join(map(str, old))} "
                                f"→ v{'.'.join(map(str, new))}", "info")

                    # ── 1) Clone ต้นฉบับเป็น work folder (ไม่แตะไฟล์จริง) ──
                    self._plog(f"[CLONE] copy {src.name}/ → {work.name}/ ...", "info")
                    if work.exists():
                        force_rmtree(work)
                    shutil.copytree(
                        src, work,
                        ignore=shutil.ignore_patterns("*.mcaddon", "*.mcpack", "*.zip"))
                    created_work = True

                    work_packs = self._detect_packs_in(work)
                    if not work_packs:
                        self._plog("[ERROR] clone แล้วหา pack ไม่เจอ", "err")
                        return

                    # ── 2) สุ่ม UUID (ทำพร้อมกันทุก pack เพื่อให้ dependency
                    #        ระหว่าง BP↔RP ยังชี้ถูกตัวหลังสุ่ม) ──────────────
                    if randomize_uuid:
                        mfs = [i["path"] / "manifest.json" for i in work_packs
                               if (i["path"] / "manifest.json").exists()]
                        mapping, n_files = randomize_pack_uuids(mfs)
                        self._plog(f"  🎲 สุ่ม {len(mapping)} UUID ใหม่ "
                                   f"ใน {n_files} manifest — "
                                   f"dependencies ถูก remap ให้แล้ว", "info")

                    # ── 2.5) สุ่มโค้ด (ต่อท้าย identifier ภายใน กันชนแอดออนอื่น)
                    #         ต้องทำก่อนล็อคโค้ด เพราะถ้า obfuscate ไปแล้ว
                    #         identifier จะกลายเป็น \\uXXXX หา reference ไม่เจอ ──
                    if do_code:
                        cst = randomize_pack_identifiers(
                            [i["path"] for i in work_packs],
                            log=lambda m: self._plog(m, "err"))
                        self._plog(
                            f"  🔢 โค้ด _{cst['code']} — "
                            f"เปลี่ยนชื่อ {cst['ids']} identifier + "
                            f"{cst['renamed']} ไฟล์ texture, "
                            f"แก้ reference ใน {cst['files']} ไฟล์", "info")

                    # ── 3) ล็อคโค้ด (obfuscate JS/JSON) ─────────────────────
                    if do_protect:
                        for info in work_packs:
                            obfuscate_pack_files(
                                info["path"],
                                log_fn=lambda m: self._plog(m, "ok"))
                            self._plog(f"  🔒 [{info['type']}] {info['name']} — "
                                       f"JS/JSON obfuscated", "ok")

                    # ── 4) บีบอัดเป็น .mcaddon ──────────────────────────────
                    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
                        for info in work_packs:
                            folder: Path = info["path"]
                            for f in folder.rglob("*"):
                                if f.is_file():
                                    arc = Path(folder.name) / f.relative_to(folder)
                                    zf.write(f, arc)
                            self._plog(f"  ✓ [{info['type']}] {info['name']}  "
                                       f"→ {folder.name}/", "ok")

                    size_kb = out_path.stat().st_size // 1024
                    self._plog(f"[DONE] {out_path.name}  ({size_kb} KB)\n"
                               f"       {out_path}", "ok")

                    # ── 5) Auto-Inject เข้าโลก ──────────────────────────────
                    if auto_inject:
                        self._plog("[AUTO-INJECT] ส่งเข้า addon/ แล้ว inject เข้าโลก ...",
                                   "info")
                        # เก็บกวาดของเก่าจากการแพ็ครอบก่อนออกก่อน
                        # (ถ้าสุ่ม UUID ใหม่ ระบบจะมองเป็นคนละแอดออน → ของซ้ำ)
                        gone = self.inj.remove_packs_by_folder_names(
                            [i["path"].name for i in work_packs])
                        if gone:
                            self._plog(f"  ♻️  ลบตัวเก่าออกก่อน: {', '.join(gone)}",
                                       "muted")
                        dst = self.inj.addon_dir / out_path.name
                        self.inj.addon_dir.mkdir(parents=True, exist_ok=True)
                        if dst.exists():
                            dst.unlink()
                        shutil.copy2(out_path, dst)
                        # ลบ state เก่าของชื่อไฟล์นี้ เพื่อบังคับให้ inject ใหม่เสมอ
                        try:
                            state = load_processed(self.inj.processed)
                            if out_path.name in state:
                                del state[out_path.name]
                                save_processed(self.inj.processed, state)
                        except Exception:
                            pass
                        self.inj.scan()
                        self.log_queue.put("__REFRESH__")
                        self._plog("[AUTO-INJECT] ✓ เสร็จแล้ว — "
                                   "Map/World.mcworld พร้อมเข้าเกม", "ok")

                except Exception as ex:
                    self._plog(f"[ERROR] {ex}", "err")
                finally:
                    # ── 6) ลบ work folder ที่สร้างขึ้นมาเสมอ ────────────────
                    if created_work and work.exists():
                        if force_rmtree(work):
                            self._plog(f"[CLEAN] ✓ ลบ {work.name}/ แล้ว", "muted")
                        else:
                            self._plog(
                                f"[CLEAN] ⚠️ ลบ {work.name}/ ไม่ได้ "
                                f"(อาจถูก OneDrive/แอนตี้ไวรัสจับอยู่) — "
                                f"ลบเองได้ ไม่กระทบไฟล์ .mcaddon\n"
                                f"       {work}", "warn")
                    self.root.after(0, lambda: self.btn_pack.configure(state="normal"))
                    self.root.after(0, self._packer_refresh_preview)

            self.btn_pack.configure(state="disabled")
            threading.Thread(target=_do, daemon=True).start()

        # ── LOG ───────────────────────────────────────────────────────────────

        def _enqueue_log(self, msg):
            self.log_queue.put(msg)

        def _poll_log(self):
            try:
                while True:
                    msg = self.log_queue.get_nowait()
                    if msg == "__REFRESH__":
                        self._do_refresh_packs()
                    else:
                        self._append_log(msg)
            except Empty:
                pass
            self.root.after(100, self._poll_log)

        def _append_log(self, msg):
            t = self.log_text
            t.configure(state="normal")
            ts = datetime.now().strftime("%H:%M:%S")

            tag = "info"
            if "[OK]" in msg or "[DONE]" in msg or "COMPLETE" in msg or "ready" in msg.lower():
                tag = "ok"
            elif "[WARN]" in msg or "WARN" in msg or "CONFLICT" in msg:
                tag = "warn"
            elif "[ERROR]" in msg or "[FAIL]" in msg or "[INVALID]" in msg:
                tag = "err"
            elif "===" in msg or "---" in msg:
                tag = "muted"

            t.insert("end", f"{ts}  ", "muted")
            t.insert("end", msg + "\n", tag)
            t.configure(state="disabled")
            t.see("end")

        def _clear_log(self):
            self.log_text.configure(state="normal")
            self.log_text.delete("1.0", "end")
            self.log_text.configure(state="disabled")

        # ── WATCHER ───────────────────────────────────────────────────────────

        def _toggle_obfuscate(self):
            self.inj.obfuscate = not self.inj.obfuscate
            if self.inj.obfuscate:
                self._enqueue_log("[PROTECT] เปิด — JS/JSON จะถูก obfuscate ตอน inject")
            else:
                self._enqueue_log("[PROTECT] ปิด — inject แบบปกติ")

        def _start_watcher(self):
            self.running = True
            self.status_dot.configure(text_color="#4ade80")
            self.status_lbl.configure(text="Watching...")
            self.watch_thread = threading.Thread(target=self._watch_loop, daemon=True)
            self.watch_thread.start()

        def _stop_watcher(self):
            self.running = False
            self.status_dot.configure(text_color="#f87171")
            self.status_lbl.configure(text="Stopped")

        def _watch_loop(self):
            while self.running:
                try:
                    changed = self.inj.scan()
                    if changed:
                        self.log_queue.put("__REFRESH__")
                except Exception as e:
                    self._enqueue_log(f"[ERROR] {e}")
                time.sleep(self.inj.poll_sec)

        # ── ACTIONS ───────────────────────────────────────────────────────────

        def _do_reset(self):
            if messagebox.askyesno("Reset", "Re-inject all addons from done/?\nThis will re-export the world."):
                threading.Thread(
                    target=lambda: [self.inj.reset(), self.log_queue.put("__REFRESH__")],
                    daemon=True
                ).start()

        def _do_clean(self):
            if messagebox.askyesno("Clean", "Remove ALL addons from the world?\nThis cannot be undone.", icon="warning"):
                threading.Thread(
                    target=lambda: [self.inj.clean(), self.log_queue.put("__REFRESH__")],
                    daemon=True
                ).start()

        def _browse_files(self):
            import tkinter.filedialog as fd
            files = fd.askopenfilenames(
                title="Select Addon Files",
                filetypes=[("Minecraft Addons", "*.mcpack *.mcaddon *.zip"), ("All files", "*.*")]
            )
            for f in files:
                self._copy_and_inject(f)

        def _on_drop(self, event):
            paths = self.root.tk.splitlist(event.data)
            self._on_drop_files(paths)

        def _on_drop_files(self, paths):
            for p in paths:
                if str(p).lower().endswith((".mcpack", ".mcaddon")):
                    self._copy_and_inject(p)
                else:
                    self._enqueue_log(f"[SKIP] Not an addon file: {Path(p).name}")

        def _copy_and_inject(self, src_path):
            src = Path(src_path)
            dst = self.inj.addon_dir / src.name
            if dst.exists():
                dst.unlink()
            shutil.copy2(src, dst)
            self._enqueue_log(f"[ADDED] {src.name} -> addon/")
            # Trigger one scan in background
            threading.Thread(
                target=lambda: [self.inj.scan(), self.log_queue.put("__REFRESH__")],
                daemon=True
            ).start()

        def _open_addon_folder(self):
            d = self.inj.addon_dir
            d.mkdir(exist_ok=True)
            try:
                os.startfile(str(d))
            except Exception:
                subprocess.Popen(["explorer", str(d)])

        def _select_world(self):
            from tkinter import filedialog, messagebox
            folder = filedialog.askdirectory(title="Select Minecraft World Folder")
            if not folder:
                return
            src = Path(folder)
            if not (src / "level.dat").exists():
                messagebox.showwarning("Invalid World",
                    "This folder doesn't look like a Minecraft world.\nMake sure level.dat exists inside.")
                return
            dst = self.inj.world_dir
            if messagebox.askyesno("Copy World",
                f"Copy world from:\n{src}\n\nTo:\n{dst}\n\nExisting World/ will be replaced."):
                def _do():
                    self._enqueue_log(f"[WORLD] Copying from {src.name} ...")
                    if dst.exists():
                        shutil.rmtree(dst, ignore_errors=True)

                    def _safe_copy2(s, d):
                        """Handle files with trailing spaces in names (Windows WinError 2)."""
                        try:
                            shutil.copy2(s, d)
                        except (FileNotFoundError, OSError):
                            s_ext = '\\\\?\\' + str(s) if not str(s).startswith('\\\\?\\') else str(s)
                            try:
                                shutil.copy2(s_ext, d)
                            except Exception as ex:
                                self._enqueue_log(f"[WORLD] Skipped (unreadable): {Path(s).name} — {ex}")

                    try:
                        shutil.copytree(src, dst, copy_function=_safe_copy2)
                    except shutil.Error as e:
                        for _s, _d, _err in e.args[0]:
                            self._enqueue_log(f"[WORLD] Warning: skipped {Path(_s).name}: {_err}")

                    self._enqueue_log("[WORLD] Done! World folder updated.")
                    def _upd_world():
                        t = f"{dst}  [{src.name}]"
                        self.world_lbl.configure(text=t)
                        self.world_lbl_sb.configure(text=t)
                    self.root.after(0, _upd_world)
                    self.root.after(0, self._do_refresh_packs)
                threading.Thread(target=_do, daemon=True).start()

        def _autodetect_world(self):
            from tkinter import messagebox, simpledialog
            # ใช้ตัวค้นหาเดียวกับแท็บ Game Files — รองรับทั้ง UWP เดิม
            # และ Minecraft Launcher ตัวใหม่ (%APPDATA%\Minecraft Bedrock\Users\*)
            found = []
            for cm in find_com_mojang_dirs():
                found.extend(list_game_worlds(cm))

            if not found:
                messagebox.showinfo(
                    "Auto-detect",
                    "หาโลก Minecraft Bedrock ไม่เจอ\n\n"
                    "ตรวจว่าติดตั้งเกมแล้วและเคยเปิดเกมอย่างน้อย 1 ครั้ง")
                return

            # เรียงจากที่เล่นล่าสุด แล้วตัดโลกซ้ำ (path เดียวกัน) ออก
            worlds, seen = [], set()
            for w in found:
                key = str(w["path"]).lower()
                if key in seen:
                    continue
                seen.add(key)
                worlds.append((w["name"], w["path"]))

            top = tk.Toplevel(self.root)
            top.title("Select Minecraft World")
            top.geometry("420x320")
            top.configure(bg=COLORS["bg"])
            top.grab_set()

            tk.Label(top, text="Select a world to use:", font=(FONT, 10),
                     fg=COLORS["text"], bg=COLORS["bg"]).pack(pady=(12,4))

            lb = tk.Listbox(top, bg=COLORS["log_bg"], fg=COLORS["text"],
                            selectbackground=COLORS["accent"], font=(FONT, 10),
                            borderwidth=0, highlightthickness=0)
            lb.pack(fill="both", expand=True, padx=12, pady=4)
            for name, _ in worlds:
                lb.insert("end", name)
            if worlds:
                lb.select_set(0)

            def _confirm():
                sel = lb.curselection()
                if not sel:
                    return
                name, src = worlds[sel[0]]
                top.destroy()
                dst = self.inj.world_dir
                if messagebox.askyesno("Copy World",
                    f"Copy '{name}' to World/ folder?\nExisting World/ will be replaced."):
                    def _do():
                        self._enqueue_log(f"[WORLD] Copying '{name}' ...")
                        if dst.exists():
                            shutil.rmtree(dst, ignore_errors=True)
                        shutil.copytree(src, dst)
                        self._enqueue_log("[WORLD] Done! World folder updated.")
                        self.log_queue.put("__REFRESH__")
                        def _upd2():
                            self.world_lbl.configure(text=str(dst))
                            self.world_lbl_sb.configure(text=str(dst))
                        self.root.after(0, _upd2)
                    threading.Thread(target=_do, daemon=True).start()

            tk.Button(top, text="Select", command=_confirm,
                      bg=COLORS["accent"], fg="white", font=(FONT, 10),
                      relief="flat", padx=16, pady=6, cursor="hand2").pack(pady=8)

        def _save_log(self):
            from tkinter import filedialog
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            f = filedialog.asksaveasfilename(
                defaultextension=".txt",
                initialfile=f"injector_log_{ts}.txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
            if f:
                content = self.log_text.get("1.0", "end")
                Path(f).write_text(content, encoding="utf-8")
                self._enqueue_log(f"[LOG] Saved to {Path(f).name}")

        def _open_map(self):
            map_dir = self.inj.map_dir
            map_dir.mkdir(exist_ok=True)
            try:
                os.startfile(str(map_dir))
            except Exception:
                subprocess.Popen(["explorer", str(map_dir)])

        # ── PACKS LIST ────────────────────────────────────────────────────────

        def _refresh_packs(self):
            self.root.after(0, self._do_refresh_packs)

        def _do_refresh_packs(self):
            self._fill_packs_list(self._installed_packs())
            self._refresh_addon_manager()

        def _fill_packs_list(self, packs):
            """รายการ INSTALLED PACKS ใน sidebar (เรียงตามลำดับเดียวกับ Addon Manager)"""
            self.packs_list.delete(0, "end")
            for p in packs:
                ver   = ".".join(str(v) for v in p["version"])
                label = p["label"]   # "BP+RP" | "BP" | "RP"
                if label == "BP+RP":
                    prefix = "📦"
                elif label == "BP":
                    prefix = "BP"
                else:
                    prefix = "RP"
                self.packs_list.insert("end", f"{prefix}  {p['name']}  v{ver}")

        # ── PROFILES ──────────────────────────────────────────────────────────

        def _refresh_profiles(self):
            self.profile_list.delete(0, "end")
            for name in self.pm.list_profiles():
                info = self.pm.get_profile_info(name)
                count = info.get("addon_count", "?")
                self.profile_list.insert("end", f"{name}  ({count} addons)")

        def _selected_profile(self):
            sel = self.profile_list.curselection()
            if not sel:
                messagebox.showwarning("Profile", "Select a profile first")
                return None
            return self.pm.list_profiles()[sel[0]]

        def _profile_save(self):
            import tkinter.simpledialog as sd
            name = sd.askstring("Save Profile", "Profile name:")
            if not name:
                return
            name = name.strip().replace(" ", "_")
            count = self.pm.save_profile(name)
            self._enqueue_log(f"[PROFILE] Saved '{name}' ({count} addons)")
            self._refresh_profiles()

        def _profile_load(self):
            name = self._selected_profile()
            if not name:
                return
            if messagebox.askyesno("Load Profile",
                                   f"Load profile '{name}'?\nThis will replace current addons."):
                threading.Thread(
                    target=lambda: [self.pm.load_profile(name, log_fn=self._enqueue_log), self.log_queue.put("__REFRESH__")],
                    daemon=True
                ).start()

        def _profile_delete(self):
            name = self._selected_profile()
            if not name:
                return
            if messagebox.askyesno("Delete", f"Delete profile '{name}'?"):
                self.pm.delete_profile(name)
                self._enqueue_log(f"[PROFILE] Deleted '{name}'")
                self._refresh_profiles()

        def _shutdown(self):
            """ปิดโปรแกรมให้ process ตายจริง

            tkinterdnd2 + customtkinter บางเวอร์ชัน destroy() ไม่หมด
            (customtkinter มี timer เช็ค DPI วนไม่หยุด) ทำให้หน้าต่างหาย
            แต่ process ยังค้างใน Task Manager — จึงบังคับปิดด้วย os._exit
            """
            self.running = False
            try:
                self.root.quit()      # ออกจาก mainloop ก่อน
            except Exception:
                pass
            try:
                self.root.destroy()
            except Exception:
                pass
            # flush log ที่ยังค้างในคิว (best-effort) แล้วจบ process แน่นอน
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(0)

        def _on_close(self):
            # ยังมีลำดับแอดออนที่ย้ายแล้วแต่ยังไม่ได้ export → ทำให้เสร็จก่อนปิด
            if self._am_export_job is not None:
                try:
                    self.root.after_cancel(self._am_export_job)
                except Exception:
                    pass
                self._am_export_job = None
                self._am_write(True)
            self._shutdown()

        def run(self):
            try:
                self.root.mainloop()
            finally:
                # เผื่อ mainloop จบเองโดยไม่ผ่าน _on_close ก็ยังปิดสะอาด
                self.running = False

    app = App()
    app.run()
    os._exit(0)


# ── CLI WATCHER (no GUI) ──────────────────────────────────────────────────────

def run_cli(args):
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(BASE_DIR / "injector.log", encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    log = logging.getLogger(__name__)

    inj = Injector(log_fn=lambda m: log.info(m))

    if args.clean:
        inj.clean()
    elif args.reset:
        inj.reset()
    else:
        log.info("=" * 48)
        log.info("Auto Addon Injector v5.0 - CLI mode")
        log.info("Press Ctrl+C to stop")
        inj.scan()
        while True:
            time.sleep(inj.poll_sec)
            try:
                inj.scan()
            except Exception as e:
                log.error("[ERROR] %s", e, exc_info=True)


# ── ENTRY POINT ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Auto Addon Injector v5.0")
    parser.add_argument("--nogui",  action="store_true", help="Run in command-line mode")
    parser.add_argument("--reset",  action="store_true", help="Re-inject all from done/")
    parser.add_argument("--clean",  action="store_true", help="Wipe ALL addons")
    parser.add_argument("--setup",  action="store_true", help="Re-create helper files")
    args = parser.parse_args()

    setup_first_run(force=args.setup)

    if args.setup:
        print("Setup complete.")
        return

    if args.nogui or args.clean or args.reset:
        run_cli(args)
        return

    _ensure_deps()
    launch_gui()


if __name__ == "__main__":
    main()
