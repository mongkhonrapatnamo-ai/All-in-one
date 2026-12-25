# -*- coding: utf-8 -*-
"""
make_portable.py — ทำ "ชุดแจก" ของระบบตู้เสื้อผ้าทั้งระบบ (8 ต.ค. 2026)
  ผู้ใช้: "อยากจะส่งต่อให้คนอื่นใช้ต่อ ... ผมจะแพ็คเป็นไฟล์ zip ไปให้เขา แล้วแค่แตกไฟล์เปิดใช้งานก็ใช้งานได้เลย"
  -> E:\\Auto Clothes\\Wardrobe Studio (แจก)\\  (แตก zip แล้วดับเบิลคลิก «เปิดโปรแกรม.vbs» ได้เลย)
  มี: runtime\\ (Python พกพา + เฉพาะไลบรารีที่ใช้) / tools\\ / EpicFight-Wardrobe\\ / Clothes\\ / World\\ (โลกแม่แบบ) / ตัวเปิด
  ไม่เอา: config.json (path เครื่องนี้) / CLAUDE.md / _backup* / .mcaddon เก่าในแพ็ก / แพ็กที่ยัดค้างในโลก
  python tools/make_portable.py [--out "D:/ที่อื่น"]
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
PY = Path(sys.base_prefix)
SITE_KEEP = ("PIL", "pillow-", "numpy", "customtkinter", "darkdetect", "tkinterdnd2", "nbtlib",
             "packaging", "typing_extensions")
LIB_SKIP = {"site-packages", "test", "idlelib", "ensurepip", "__pycache__", "turtledemo", "venv"}

VBS = '''' Wardrobe Studio - open (no console window)
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh  = CreateObject("WScript.Shell")
here = fso.GetParentFolderName(WScript.ScriptFullName)
script = here & "\\tools\\{script}"
py = here & "\\runtime\\pythonw.exe"
If Not fso.FileExists(py) Then py = "pythonw.exe"
If Not fso.FileExists(script) Then
    MsgBox "Missing file: tools\\{script}" & vbCrLf & script, 16, "Wardrobe Studio"
    WScript.Quit
End If
sh.CurrentDirectory = here
sh.Run """" & py & """ -E -s """ & script & """", 0, False
'''

BAT = '''@echo off
chcp 65001 >nul
title Wardrobe Studio
cd /d "%~dp0"
set "PY=%~dp0runtime\\python.exe"
if not exist "%PY%" set "PY=python"
echo   กำลังเปิด Wardrobe Studio ... (ปิดหน้าต่างนี้ = ปิดโปรแกรม)
"%PY%" -E -s "%~dp0tools\\wardrobe_web.py"
if errorlevel 1 (
    echo.
    echo   โปรแกรมปิดเพราะมีข้อผิดพลาด - ถ่ายรูปข้อความด้านบนส่งให้คนที่ให้โปรแกรมมาได้เลย
    pause
)
'''

README = '''Wardrobe Studio — ตู้เสื้อผ้า Minecraft Bedrock (Epic Fight)
=====================================================================
วิธีใช้
  1) แตกไฟล์ zip ทั้งโฟลเดอร์ไว้ที่ไหนก็ได้ (อย่าเปิดจากในไฟล์ zip ตรง ๆ)
  2) ดับเบิลคลิก «เปิดโปรแกรม.vbs» -> หน้าโปรแกรมเด้งขึ้นในเบราว์เซอร์
     (ไม่ต้องติดตั้ง Python — มีให้ในโฟลเดอร์ runtime แล้ว / ไม่ต้องต่อเน็ต)
     ถ้าเปิดแล้วเงียบ ไม่มีอะไรขึ้น: ใช้ «เปิดโปรแกรม (มีหน้าต่างดำ).bat» จะเห็นข้อความ error
  3) ปิดโปรแกรม: ปุ่ม «⏻ ปิดโปรแกรม» ในแท็บ สร้าง/ส่งออก

ในโฟลเดอร์
  EpicFight-Wardrobe\\   Epic Fight + ตู้เสื้อผ้า (แอดออนเดียว) — ตัวหลัก ในเกมเปิดแค่ BP + RP ของตัวนี้
  Clothes\\              ตู้เสื้อผ้าแบบธรรมดา (ไม่มี Epic Fight)
  World\\                โลกแม่แบบของปุ่ม «เข้าเกม» (โปรแกรมยัดแพ็กให้เองแล้วเปิด Minecraft)
  tools\\                ตัวโปรแกรม / runtime\\ = Python พกพา (ห้ามลบ)
  คู่มือ.txt             คู่มือฉบับเต็มของผู้ทำ (path ในคู่มือเป็นของเครื่องผู้ทำ)

ต้องมี: Windows 10/11 + Minecraft Bedrock (Windows) สำหรับปุ่มเข้าเกม / ส่งออก .mcaddon ใช้ได้เลย
หมายเหตุ: การล็อกโค้ด JS ตอนส่งออกต้องมี Deno ในเครื่อง (ไม่มีก็ส่งออกได้ปกติ แค่ JS ไม่ถูกเข้ารหัส)
'''


def copytree(src, dst, skip=()):
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", *skip), dirs_exist_ok=True)


def make_runtime(out):
    rt = out / "runtime"
    rt.mkdir(parents=True)
    for f in PY.iterdir():
        if f.is_file() and f.suffix.lower() in (".exe", ".dll", ".txt"):
            shutil.copy2(f, rt / f.name)
    for d in ("DLLs", "tcl"):
        if (PY / d).exists():
            copytree(PY / d, rt / d)
    (rt / "Lib").mkdir()
    for item in (PY / "Lib").iterdir():
        if item.name in LIB_SKIP:
            continue
        if item.is_dir():
            copytree(item, rt / "Lib" / item.name, skip=("test", "tests"))
        else:
            shutil.copy2(item, rt / "Lib" / item.name)
    sp_src, sp = PY / "Lib" / "site-packages", rt / "Lib" / "site-packages"
    sp.mkdir()
    for item in sp_src.iterdir():
        if item.name.startswith(SITE_KEEP):
            (copytree(item, sp / item.name) if item.is_dir() else shutil.copy2(item, sp / item.name))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT.parent / "Wardrobe Studio (แจก)"))
    out = Path(ap.parse_args().out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    print("runtime (Python พกพา) ...")
    make_runtime(out)
    print("tools ...")
    copytree(TOOLS, out / "tools", skip=("_inbox",))
    (out / "tools" / "_inbox").mkdir(exist_ok=True)
    print("แพ็ก ...")
    for name in ("EpicFight-Wardrobe", "Clothes"):
        if (ROOT / name).exists():
            copytree(ROOT / name, out / name, skip=("CLAUDE.md", "*.mcaddon", "_backup*"))
    wj = out / "EpicFight-Wardrobe" / "wardrobe.json"
    if wj.exists():
        d = json.loads(wj.read_text(encoding="utf-8-sig"))
        if (d.get("companion") or {}).get("single"):
            d["companion"] = {"single": True}            # ไม่พก path ของเครื่องนี้ไป
        wj.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("โลกแม่แบบ ...")
    w_src, w = ROOT / "World", out / "World"
    if w_src.exists():
        w.mkdir()
        for item in w_src.iterdir():
            if item.name in ("behavior_packs", "resource_packs"):
                (w / item.name).mkdir()
            elif item.name in ("world_behavior_packs.json", "world_resource_packs.json"):
                (w / item.name).write_text("[]\n", encoding="utf-8")
            elif item.is_dir():
                copytree(item, w / item.name)
            else:
                shutil.copy2(item, w / item.name)
    for f in ("คู่มือ.txt",):
        if (ROOT / f).exists():
            shutil.copy2(ROOT / f, out / f)
    (out / "เปิดโปรแกรม.vbs").write_text(VBS.replace("{script}", "wardrobe_web.py"), encoding="ascii")
    (out / "เปิดโปรแกรม (เดสก์ท็อป).vbs").write_text(VBS.replace("{script}", "wardrobe_studio.py"), encoding="ascii")
    (out / "เปิดโปรแกรม (มีหน้าต่างดำ).bat").write_text(BAT.replace("\n", "\r\n"), encoding="utf-8")
    (out / "อ่านก่อน.txt").write_text(README.replace("\n", "\r\n"), encoding="utf-8-sig")
    print("ตรวจ Python พกพา (ไม่ใช้ไลบรารีของเครื่องนี้) ...")
    r = subprocess.run([str(out / "runtime" / "python.exe"), "-E", "-s", "-c",
                        "import sys; sys.path.insert(0, 'tools'); import PIL, numpy, customtkinter, tkinterdnd2, nbtlib, "
                        "tkinter; import wardrobe_web, chest_armor; print('OK', sys.prefix)"],
                       cwd=str(out), capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((r.stdout + r.stderr).strip()[-1500:])
    for p in out.rglob("__pycache__"):
        shutil.rmtree(p, ignore_errors=True)
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"เสร็จ: {out}  ({size / 1e6:.0f} MB)" + ("" if r.returncode == 0 else "  ✘ ตรวจไม่ผ่าน"))
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
