"""
v2_host.py — (V3 28 ต.ค.) ตัวเปิด Auto Clothes V2 ให้โหมด 👕 ตู้ Epic Fight (modes.py เรียก)
================================================================
    python app/v2_host.py <pid ของ V3> <โฟลเดอร์ V2> [อาร์กิวเมนต์ของ wardrobe_web.py ...]
  รัน tools/wardrobe_web.py ของ V2 ตามเดิมทุกอย่าง (ไม่ก๊อป/ไม่แก้โค้ด V2)
  + เฝ้า V3: หน้าต่าง V3 ปิด (กดกากบาท = ไม่มีโอกาสสั่งปิด) -> V2 ปิดตาม ไม่ค้างเป็นโปรแกรมผีจองพอร์ต
"""
import ctypes
import os
import runpy
import sys
import threading
from pathlib import Path


def _watch_parent(pid):
    k32 = ctypes.WinDLL("kernel32")
    k32.OpenProcess.restype = ctypes.c_void_p
    k32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    h = k32.OpenProcess(0x00100000, False, pid)          # SYNCHRONIZE
    if not h:
        os._exit(0)                                       # V3 ปิดไปแล้ว
    k32.WaitForSingleObject(h, 0xFFFFFFFF)
    os._exit(0)


def main():
    pid, v2 = int(sys.argv[1]), Path(sys.argv[2])
    script = v2 / "tools" / "wardrobe_web.py"
    if os.name == "nt":
        threading.Thread(target=_watch_parent, args=(pid,), daemon=True, name="watch-v3").start()
    sys.path[0] = str(script.parent)       # import ของ V2 ต้องเจอโมดูลของ V2 (V3 มีชื่อซ้ำ เช่น backup/settings)
    sys.argv = [str(script)] + sys.argv[3:]
    runpy.run_path(str(script), run_name="__main__")


if __name__ == "__main__":
    main()
