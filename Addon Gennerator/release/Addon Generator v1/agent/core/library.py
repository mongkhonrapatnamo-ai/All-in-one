# -*- coding: utf-8 -*-
"""คลังพลังของฉัน — พลังที่ต่อเองแล้วกด 💾 เก็บไว้ ใช้ซ้ำได้ทุกโปรเจกต์

เก็บไฟล์เดียว: library/powers.json  (ส่งต่อให้คนอื่นได้ด้วยปุ่มส่งออก/นำเข้าในหน้าเว็บ)
แต่ละอัน: {"id", "name", "group", "where": ตัวเริ่มที่ใช้ได้, "steps": [...], "created"}
"""
from __future__ import annotations

import json
import re
import threading
import time

from .config import ROOT
from .quick import _strip_ui

FILE = ROOT / "library" / "powers.json"
_lock = threading.Lock()


def load() -> list[dict]:
    try:
        data = json.loads(FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else data.get("powers", [])
    except Exception:
        return []


def _save(powers: list[dict]) -> None:
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(powers, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(FILE)


def _clean(p: dict) -> dict | None:
    steps = _strip_ui(p.get("steps") or [])
    if not isinstance(steps, list) or not steps:
        return None
    name = str(p.get("name") or "พลังของฉัน").strip()[:60]
    where = [w for w in (p.get("where") or []) if isinstance(w, str)][:12]
    pid = str(p.get("id") or "") or f"my_{int(time.time() * 1000)}"
    return {"id": re.sub(r"[^\w-]", "_", pid)[:40], "name": name, "group": str(p.get("group") or "mine")[:20],
            "where": where, "steps": steps, "created": p.get("created") or time.time()}


def add(p: dict) -> dict:
    entry = _clean(p)
    if not entry:
        raise ValueError("พลังนี้ยังไม่มีขั้นตอนเลย — ต่อบล็อกก่อนแล้วค่อยเก็บ")
    with _lock:
        powers = [x for x in load() if x.get("id") != entry["id"]]
        powers.append(entry)
        _save(powers)
    return entry


def remove(pid: str) -> None:
    with _lock:
        _save([x for x in load() if x.get("id") != pid])


def import_many(data) -> int:
    """นำเข้าจากไฟล์ที่ส่งออก (ชื่อซ้ำ = ทับของเดิม)"""
    items = data if isinstance(data, list) else (data or {}).get("powers", [])
    n = 0
    with _lock:
        powers = {x["id"]: x for x in load()}
        for p in items if isinstance(items, list) else []:
            entry = _clean(p) if isinstance(p, dict) else None
            if entry:
                powers[entry["id"]] = entry
                n += 1
        _save(list(powers.values()))
    return n
