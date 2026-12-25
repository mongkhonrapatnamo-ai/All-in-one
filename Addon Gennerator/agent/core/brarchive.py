# -*- coding: utf-8 -*-
"""อ่านไฟล์ .brarchive ของเกม (ที่เก็บ JSON ของ vanilla แบบอัดรวม)

รูปแบบที่แกะได้จากไฟล์จริง:
  8 ไบต์ magic · u32 จำนวนไฟล์ · u32 เวอร์ชัน
  ต่อด้วยรายการละ 256 ไบต์: u8 ความยาวชื่อ · ชื่อ (เติม 0 ถึง 247 ไบต์) · u32 offset · u32 size
  แล้วเป็นเนื้อไฟล์เรียงกัน (offset นับจากท้ายรายการ) — ไม่ได้บีบอัด
"""
from __future__ import annotations

import struct
from pathlib import Path

MAGIC = bytes.fromhex("7d2725b1a0527026")


def read(path) -> dict[str, bytes]:
    b = Path(path).read_bytes()
    if b[:8] != MAGIC:
        raise ValueError(f"{path} ไม่ใช่ brarchive")
    count, _ver = struct.unpack_from("<II", b, 8)
    data_start = 16 + count * 256
    out = {}
    for i in range(count):
        base = 16 + i * 256
        n = b[base]
        name = b[base + 1: base + 1 + n].decode("utf-8", "replace")
        off, size = struct.unpack_from("<II", b, base + 248)
        out[name] = b[data_start + off: data_start + off + size]
    return out


def read_json_files(path) -> dict:
    from . import jsonc
    res = {}
    for name, raw in read(path).items():
        if name.endswith(".json"):
            try:
                res[name] = jsonc.loads(raw.decode("utf-8", "replace"))
            except Exception:
                pass
    return res
