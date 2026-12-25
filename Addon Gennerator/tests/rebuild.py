# -*- coding: utf-8 -*-
"""สร้างแพ็กใหม่จากสเปกเดิมของโปรเจกต์ (ไม่ใช้ AI) — ใช้เช็คว่าแก้ตัวสร้าง/ตัวตรวจแล้วผ่านไหม

    python tests\\rebuild.py <slug หรือส่วนของชื่อ>
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))
sys.stdout.reconfigure(encoding="utf-8")

from core.config import WORKSPACE  # noqa: E402
from core.pipeline import Pipeline  # noqa: E402
from core.project import Project  # noqa: E402

key = sys.argv[1]
slug = next(d.name for d in WORKSPACE.iterdir() if key in d.name and (d / "project.json").is_file())
p = Project.load(slug)
res = Pipeline(p).run("", skip_ai=True)
p.reload()
print("\nผล:", "ผ่าน" if res.get("ok") else "ไม่ผ่าน", res.get("error", ""))
print("ทดลองเล่น:", json.dumps({k: v for k, v in (p.data.get("playtest") or {}).items() if k in ("skills", "menus", "items")},
                                ensure_ascii=False)[:1200])
