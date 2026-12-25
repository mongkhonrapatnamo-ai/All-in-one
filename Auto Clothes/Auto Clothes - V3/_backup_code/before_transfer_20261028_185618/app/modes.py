"""
modes.py — (V3 28 ต.ค.) โปรแกรมเดียว หลายโหมด
================================================================
  🎩 ไอเทม/ชุด (AddonWeb)   = หน้าเว็บนี้เอง (server.py)
  👕 ตู้ Epic Fight (V2)     = เปิด Auto Clothes V2 (tools/wardrobe_web.py) จากโฟลเดอร์ของมันเองแบบไม่มีหน้าต่าง
                               แล้วหน้าเว็บ V3 ฝังหน้าของ V2 ไว้ (iframe) — ไม่ก๊อป/ไม่แก้โค้ด V2 (V2 ยังใช้งานจริงอยู่ แก้ที่เดียวพอ)
  ที่อยู่ V2 = config.json "v2_folder" / พอร์ตเริ่ม "v2_port" (V2 หาพอร์ตว่างต่อจากนี้เอง -> เช็กช่วง SCAN พอร์ต)
  V3 เปิด V2 ให้ -> ปิด V3 แล้ว V2 ปิดตาม (v2_host.py เฝ้าไว้) / ถ้าเปิด V2 เองไว้ก่อน (เปิดเว็บ.bat) V3 แค่ฝังหน้าให้ ไม่ไปปิด
"""
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from common import APP, LOGS, load_config, log

V2 = {"proc": None, "port": None}
SCAN = 12
_NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def v2_dir(conf=None):
    return Path((conf or load_config()).get("v2_folder") or "").expanduser()


def _in_use(port):
    """มีโปรแกรมจองพอร์ตนี้อยู่ไหม (ลอง bind แบบ free_port ของ V2 — เร็ว ไม่ต้องรอ timeout ของพอร์ตที่ว่าง)"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", port))
            return False
        except OSError:
            return True


def _is_v2(port):
    try:
        with _NO_PROXY.open(f"http://127.0.0.1:{port}/", timeout=1.5) as r:
            return str(r.headers.get("Server", "")).startswith("WardrobeStudio")
    except Exception:
        return False


def find_v2(conf=None):
    """พอร์ตที่ V2 เปิดอยู่ (หรือ None)"""
    conf = conf or load_config()
    start = int(conf.get("v2_port") or 8765)
    ports = [V2["port"]] if V2["port"] else []
    ports += [p for p in range(start, start + SCAN) if p not in ports]
    for p in ports:
        if _in_use(p) and _is_v2(p):
            V2["port"] = p
            return p
    V2["port"] = None
    return None


def _own_alive():
    return V2["proc"] is not None and V2["proc"].poll() is None


def v2_status(q=None):
    conf = load_config()
    d = v2_dir(conf)
    port = find_v2(conf)
    return {"folder": str(d), "found": (d / "tools" / "wardrobe_web.py").is_file(), "running": bool(port),
            "url": f"http://127.0.0.1:{port}/" if port else None, "started_by_v3": bool(port) and _own_alive()}


def v2_start(body=None):
    conf = load_config()
    st = v2_status()
    if st["running"]:
        return st
    if not st["found"]:
        raise RuntimeError(f'ไม่เจอ Auto Clothes V2 ที่ {st["folder"]} — แก้ "v2_folder" ใน config.json')
    d = v2_dir(conf)
    LOGS.mkdir(parents=True, exist_ok=True)
    with open(LOGS / "v2_wardrobe.log", "ab") as out:
        out.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} V3 เปิด V2 =====\n".encode("utf-8"))
        out.flush()
        V2["proc"] = subprocess.Popen(
            [sys.executable, "-u", str(APP / "v2_host.py"), str(os.getpid()), str(d),
             "--port", str(int(conf.get("v2_port") or 8765)), "--no-browser"],
            cwd=str(d), stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log.info("เปิดตู้ V2: %s", d)
    time.sleep(0.8)
    for _ in range(60):                                  # รอ V2 พร้อม (~15 วินาที)
        if V2["proc"].poll() is not None:
            raise RuntimeError("V2 ปิดตัวเองทันที — ดูสาเหตุใน logs\\v2_wardrobe.log")
        if find_v2(conf):
            return v2_status()
        time.sleep(0.25)
    raise RuntimeError("รอ V2 นานเกินไป — ดู logs\\v2_wardrobe.log")


def v2_stop(body=None):
    port = find_v2()
    if port:
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/shutdown", data=b"", method="POST")
            _NO_PROXY.open(req, timeout=3).read()
        except Exception:
            pass
    p = V2["proc"]
    if p is not None and p.poll() is None:
        try:
            p.wait(timeout=4)
        except subprocess.TimeoutExpired:
            p.terminate()
    V2["proc"] = None
    for _ in range(20):                                  # รอพอร์ตว่างจริง
        if not find_v2():
            break
        time.sleep(0.2)
    log.info("ปิดตู้ V2 แล้ว")
    return v2_status()


def shutdown_own():
    """ตอน V3 ปิดเอง (Ctrl+C) — ปิด V2 ที่ V3 เปิดให้ (ปิดหน้าต่างดำทิ้ง: v2_host.py เห็น V3 หายแล้วปิดตามเอง)"""
    if _own_alive():
        try:
            v2_stop()
        except Exception:
            pass
