# -*- coding: utf-8 -*-
"""อ่าน ContentLog ของเกมจริง — หลังผู้ใช้เข้าเกมทดสอบแล้ว จะได้รู้ว่าเกมบ่นอะไร (ห้ามเดา อ่านของจริง)

รูปแบบบรรทัด:  13:53:23[Scripting][error]-ข้อความ
"""
from __future__ import annotations

import os
import re
from pathlib import Path

LOG_DIR = Path(os.environ.get("APPDATA", "")) / "Minecraft Bedrock" / "logs"
RX = re.compile(r"^(\d\d:\d\d:\d\d)\[([^\]]+)\]\[(\w+)\]-(.*)$")


def latest_file() -> Path | None:
    files = sorted(LOG_DIR.glob("ContentLog*.txt"), key=lambda p: p.stat().st_mtime, reverse=True) if LOG_DIR.is_dir() else []
    return files[0] if files else None


def read(keywords: list[str], limit: int = 120) -> dict:
    f = latest_file()
    if not f:
        return {"file": None, "lines": [], "note": "ไม่เจอ ContentLog — เปิด Content Log ใน Settings > Creator ของเกมก่อน"}
    raw = f.read_text(encoding="utf-8", errors="replace").splitlines()
    out, seen = [], set()
    kws = [k.lower() for k in keywords if k]
    cur = None
    for line in raw:
        m = RX.match(line.strip())
        if m:
            cur = {"t": m.group(1), "cat": m.group(2), "level": m.group(3).lower(), "msg": m.group(4)}
            if cur["level"] in ("error", "warning") and cur["msg"] not in seen:
                seen.add(cur["msg"])
                low = cur["msg"].lower()
                cur["mine"] = any(k in low for k in kws)
                out.append(cur)
        elif cur and line.strip() and out and out[-1] is cur:
            cur["msg"] += "\n" + line.strip()          # stack trace ต่อบรรทัด
    out.sort(key=lambda x: (not x.get("mine"), 0))
    return {"file": str(f), "modified": f.stat().st_mtime, "lines": out[:limit]}
