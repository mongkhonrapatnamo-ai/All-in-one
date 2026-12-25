# -*- coding: utf-8 -*-
"""คลังความรู้ที่ระบบใช้ — โหลดครั้งเดียวแล้วแชร์กันทั้งโปรแกรม

  vanilla.json      ของที่มีจริงในเกมเวอร์ชันที่ติดตั้ง (เสียง/พาร์ติเคิล/รูป/มอบ/บล็อก)
  actions.json      คำสั่งที่สกิลใช้ได้ (สเปก ↔ ตัวแปลในเกม)
  index.json        สิ่งที่เรียนจาก Project moon
  rules.md          กฎที่เจอมากับมือ (ป้อนให้ AI ทุกครั้ง)
  notes/*.md        สิ่งที่ค้นจากเว็บแล้วสรุปเก็บไว้
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from .config import AGENT, KNOWLEDGE


def _load(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


@lru_cache(maxsize=1)
def vanilla() -> dict:
    d = _load(KNOWLEDGE / "vanilla.json", {})
    return {k: set(v) if isinstance(v, list) else v for k, v in d.items()}


@lru_cache(maxsize=1)
def actions() -> dict:
    return _load(AGENT / "runtime" / "actions.json", {"actions": {}})


@lru_cache(maxsize=1)
def index() -> dict:
    return _load(KNOWLEDGE / "index.json", {})


@lru_cache(maxsize=1)
def commands() -> dict:
    """ชื่อคำสั่ง (+ชื่อเล่น) → ข้อมูล จาก bedrock-samples"""
    raw = _load(KNOWLEDGE / "commands.json", {})
    out = dict(raw)
    for name, info in raw.items():
        for a in info.get("aliases") or []:
            if a:
                out[a] = info
    return out


def search_docs(query: str, limit: int = 4, width: int = 900) -> list[tuple[str, str]]:
    """ค้นเอกสารทางการแบบออฟไลน์ (knowledge/docs/*.txt) — คืนย่อหน้าที่ตรงคำค้นมากสุด"""
    import math
    ddir = KNOWLEDGE / "docs"
    words = list(dict.fromkeys(w.lower().strip(".") for w in re.findall(r"[A-Za-z_:.]{3,}", query or "")))
    if not ddir.is_dir() or not words:
        return []
    docs = {f.stem: f.read_text(encoding="utf-8", errors="replace") for f in ddir.glob("*.txt")}
    lows = {k: v.lower() for k, v in docs.items()}
    # คำที่เจอน้อย (เช่น minecraft:wearable) มีน้ำหนักมากกว่าคำทั่วไป (slot, item)
    weight = {w: 1.0 / math.log(2 + sum(t.count(w) for t in lows.values())) for w in words}
    anchors = sorted(words, key=lambda w: -weight[w])[:3]
    hits = []
    for name, low in lows.items():
        for w in anchors:
            start = 0
            for _ in range(40):
                i = low.find(w, start)
                if i < 0:
                    break
                seg = low[max(0, i - width // 2): i + width // 2]
                score = sum(weight[x] * min(3, seg.count(x)) for x in words)
                hits.append((score, name, max(0, i - width // 2)))
                start = i + len(w)
    hits.sort(reverse=True)
    out, seen = [], set()
    for score, name, pos in hits:
        key = (name, pos // width)
        if key in seen:
            continue
        seen.add(key)
        out.append((name, docs[name][pos: pos + width].strip()))
        if len(out) >= limit:
            break
    return out


def rules_text() -> str:
    try:
        return (KNOWLEDGE / "rules.md").read_text(encoding="utf-8")
    except Exception:
        return ""


def vanilla_sounds() -> set:
    return vanilla().get("sounds", set()) | set(actions().get("vanilla_sounds", []))


def vanilla_particles() -> set:
    return vanilla().get("particles", set()) | set(actions().get("vanilla_particles", []))


def vanilla_entities() -> set:
    return vanilla().get("entities", set())


def vanilla_blocks() -> set:
    return {b if ":" in b else f"minecraft:{b}" for b in vanilla().get("blocks", set())}


def vanilla_texture(path: str) -> bool:
    return path in vanilla().get("textures", set())


def notes_for(text: str, limit: int = 3) -> list[tuple[str, str]]:
    """โน้ตที่เคยค้นเว็บไว้ ที่เกี่ยวกับคำขอนี้ (จับคำซ้ำง่าย ๆ)"""
    ndir = KNOWLEDGE / "notes"
    if not ndir.is_dir():
        return []
    words = {w for w in re.findall(r"[a-zA-Z_]{4,}|[฀-๿]{2,}", (text or "").lower())}
    scored = []
    for f in ndir.glob("*.md"):
        t = f.read_text(encoding="utf-8", errors="replace")
        score = sum(1 for w in words if w in t.lower())
        if score:
            scored.append((score, f.stem, t))
    scored.sort(reverse=True)
    return [(n, t[:2500]) for _, n, t in scored[:limit]]


def popular_vanilla_sounds(n: int = 60) -> list[str]:
    """เสียงที่งานใน Project moon ใช้บ่อย + รายการแนะนำ (ให้ AI เลือกจากของที่มีจริง)"""
    ix = index()
    used = [s for s, _ in (ix.get("stats", {}).get("sounds") or []) if s in vanilla_sounds()]
    base = [s for s in actions().get("vanilla_sounds", []) if s in vanilla_sounds() or not vanilla_sounds()]
    seen, out = set(), []
    for s in used + base:
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out[:n]


def popular_vanilla_particles(n: int = 45) -> list[str]:
    ix = index()
    used = [p for p, _ in (ix.get("stats", {}).get("particles") or []) if p in vanilla_particles()]
    base = [p for p in actions().get("vanilla_particles", []) if p in vanilla_particles() or not vanilla_particles()]
    seen, out = set(), []
    for p in used + base:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out[:n]
