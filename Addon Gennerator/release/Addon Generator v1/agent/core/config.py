# -*- coding: utf-8 -*-
"""ค่าตั้งของโปรแกรม + ที่อยู่โฟลเดอร์หลัก"""
from __future__ import annotations

import json
from pathlib import Path

AGENT = Path(__file__).resolve().parents[1]      # E:\Addon Gennerator\agent
ROOT = AGENT.parent                              # E:\Addon Gennerator
WORKSPACE = ROOT / "workspace"
OUT = ROOT / "out"
KNOWLEDGE = AGENT / "knowledge"
TEMPLATES = AGENT / "templates"
RUNTIME = AGENT / "runtime"
WEB = AGENT / "web"
CONFIG_FILE = AGENT / "config.json"

DEFAULTS = {
    "port": 1560,
    # both = มีทั้ง v1 และ v2 (โฟลเดอร์พัฒนา) · v1 / v2 = ชุดแยกเวอร์ชันที่ release.py สร้าง (ซ่อนปุ่มสลับไปอีกเวอร์ชัน)
    "edition": "both",
    "ollama": "http://127.0.0.1:11434",
    "planner": "qwen3.6:35b-a3b",
    "reviewer": "ornith:35b",
    "num_ctx": 16384,
    "keep_alive": "15m",
    "review_rounds": 2,
    "fix_rounds": 3,
    # schema แบบเข้มบังคับ "ลำดับช่อง" ด้วย (grammar ของ llama.cpp) → AI เขียนช่องสลับลำดับแล้วช่องหายเงียบ ๆ
    # (on_hit หาย, delay ไม่มี steps) วัดแล้วแบบหลวมดีกว่ากับ qwen — ปิดไว้เป็นค่าเริ่มต้น
    "strict_schema": False,
    "allow_web": True,
    "examples_root": r"E:\Project moon",
    "namespace": "mb",
    "author": "Moonveil bunny",
    "pack_description": "Moonveil bunny",
    "script_server": "2.7.0",
    "script_ui": "2.0.0",
    "min_engine": [1, 21, 80],
    "item_format": "1.21.120",
    # v2: AI ช่วยเขียนในตัวแก้โค้ด (เปิด/ปิดได้ในหน้าเว็บ) — เดาโค้ดต่อขณะพิมพ์ต้องใช้โมเดลเล็กที่เร็ว, แชทใช้ตัววางแผน
    "assist_model": "qwen2.5-coder:1.5b",
    "chat_model": "",           # ว่าง = ใช้ planner
    "edit_model": "",           # Ctrl+I สั่งแก้ในไฟล์ — ว่าง = ใช้ assist_model (เร็ว)
}


def load() -> dict:
    cfg = dict(DEFAULTS)
    try:
        cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8-sig")))   # -sig: เผื่อไฟล์ถูกเซฟแบบมี BOM
    except Exception:
        pass
    return cfg


def home(cfg: dict | None = None) -> str:
    """หน้าแรกของโปรแกรม: ชุด v1 → /v1/ · นอกนั้น → /v2/ (ถ้ามีไฟล์)"""
    ed = (cfg or load()).get("edition", "both")
    return "/v1/" if ed == "v1" or not (WEB / "v2" / "index.html").is_file() else "/v2/"


def save(updates: dict) -> dict:
    cfg = load()
    cfg.update({k: v for k, v in updates.items() if k in DEFAULTS})
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return cfg


for d in (WORKSPACE, OUT, KNOWLEDGE, TEMPLATES, RUNTIME, WEB):
    d.mkdir(parents=True, exist_ok=True)
