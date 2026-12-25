# -*- coding: utf-8 -*-
"""ตัวเปิดโปรแกรม (start.bat เรียกไฟล์นี้)

ย้ายขั้นตอนมาไว้ใน Python เพราะไฟล์ .bat ที่มีภาษาไทย cmd อ่านเพี้ยน (เคยขึ้น "'Out-Null' is not recognized")
  1) ถ้าเปิดโปรแกรมค้างไว้แล้ว → เปิดหน้าเว็บให้เลย ไม่เปิดซ้ำ
  2) เช็ค/เปิด Ollama (โมเดลอยู่ที่ E:\\Addon Gennerator\\AI)
  3) ลง jsonschema ถ้ายังไม่มี
  4) เปิดเซิร์ฟเวอร์ + หน้าเว็บ — หน้าต่างนี้คือจอดูการทำงานของ AI
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

os.system("")  # เปิดสีใน cmd
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from core import config  # noqa: E402

CFG = config.load()
URL = f"http://127.0.0.1:{CFG['port']}"


def alive(url: str, timeout: float = 2) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def find_ollama() -> str | None:
    exe = shutil.which("ollama")
    if exe:
        return exe
    for p in (Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe",
              Path(r"C:\Program Files\Ollama\ollama.exe")):
        if p.is_file():
            return str(p)
    return None


def main():
    print("\033[95m\033[1m  Addon Generator — Moonveil Bunny\033[0m")

    # 1) เปิดค้างไว้อยู่แล้ว
    page = URL + ("/v1/" if "--v1" in sys.argv else config.home(CFG))
    if alive(URL + "/api/status"):
        print(f"  โปรแกรมเปิดอยู่แล้ว → เปิดหน้าเว็บ {page}")
        webbrowser.open(page)
        return

    # 2) Ollama
    ollama_api = CFG["ollama"].rstrip("/") + "/api/tags"
    if alive(ollama_api):
        print("  ✓ Ollama เปิดอยู่แล้ว")
    else:
        exe = find_ollama()
        if not exe:
            print("  ✗ ไม่เจอโปรแกรม Ollama — ติดตั้งจาก https://ollama.com ก่อน (หน้าเว็บยังเปิดได้ แต่ AI จะไม่ทำงาน)")
        else:
            # โมเดลในโฟลเดอร์ AI\ ข้างโปรแกรม (ถ้ามี) · ไม่มี = ใช้โฟลเดอร์ปกติของ Ollama (เครื่องใหม่ที่ install.bat โหลดโมเดลให้)
            env = dict(os.environ, OLLAMA_MODELS=str(ROOT / "AI")) if (ROOT / "AI" / "manifests").is_dir() else dict(os.environ)
            print("  … กำลังเปิด Ollama")
            subprocess.Popen([exe, "serve"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            for _ in range(30):
                if alive(ollama_api):
                    break
                time.sleep(1)
            print("  ✓ Ollama พร้อม" if alive(ollama_api) else "  ✗ เปิด Ollama ไม่ขึ้น — ลองเปิดโปรแกรม Ollama เองแล้วรันใหม่")
    if alive(ollama_api):
        try:
            with urllib.request.urlopen(ollama_api, timeout=3) as r:
                names = [m["name"] for m in json.loads(r.read().decode()).get("models", [])]
            print("  โมเดล:", ", ".join(names) or "(ไม่มี — โมเดลต้องอยู่ที่ " + str(ROOT / "AI") + ")")
            lib = ROOT / "AI" / "manifests" / "registry.ollama.ai" / "library"
            if CFG["planner"] not in names and (lib / CFG["planner"].replace(":", "/")).is_file():
                print("  ! Ollama ที่เปิดอยู่ใช้โฟลเดอร์โมเดลอื่น (โมเดลอยู่ใน AI\\) — คลิกขวาไอคอน Ollama ที่ถาด → Quit แล้วเปิดใหม่")
        except Exception:
            pass

    # 3) ไลบรารี Python: jsonschema (ตรวจไฟล์กับ schema ทางการ) · Pillow (รูปหน้าแพ็ก/ไอคอน)
    for mod, pkg in (("jsonschema", "jsonschema"), ("PIL", "pillow")):
        try:
            __import__(mod)
        except ImportError:
            print(f"  … ลง {pkg}")
            subprocess.run([sys.executable, "-m", "pip", "install", pkg, "--quiet"])

    # 4) เซิร์ฟเวอร์ (หน้าต่างนี้ = จอดูการทำงานของ AI ปิดหน้าต่าง = ปิดโปรแกรม)
    import server
    server.main()


if __name__ == "__main__":
    main()
