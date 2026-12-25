# -*- coding: utf-8 -*-
"""ทดสอบว่า Ollama รับ schema แบบเข้ม ($defs + $ref วนซ้ำ) ได้ไหม และ AI ยังตอบได้ครบ

    python bench\\strict_schema_test.py [โมเดล]
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent"))
sys.stdout.reconfigure(encoding="utf-8")
from core import prompts, spec as specmod  # noqa: E402
from core.llm import Ollama  # noqa: E402
from core.config import load  # noqa: E402

model = sys.argv[1] if len(sys.argv) > 1 else "ornith:35b"
cfg = load()
llm = Ollama(cfg)
files = [{"name": "emotes.animation.json", "role": "animation", "note": "ท่าทางผู้เล่น",
          "summary": "emotes.animation.json: อนิเมชั่น animation.gen.wave; animation.gen.bow"}]
custom = {"animations": {"animation.gen.wave", "animation.gen.bow"}}
req = "ไม้ท่าทาง กดแล้วเปิดเมนูเลือกท่า: โบกมือ (animation.gen.wave) กับ โค้งคำนับ (animation.gen.bow) และปุ่มที่ 3 ฮีล 6"
msgs = [{"role": "system", "content": prompts.planner_system(cfg)},
        {"role": "user", "content": prompts.planner_user(req, "animation", files, custom, "mb")}]
t0 = time.time()
text = llm.chat(model, msgs, schema=specmod.strict_schema(), num_predict=3000, temperature=0.35, show_tokens=False)
print(f"{model}: {time.time() - t0:.0f} วิ, {len(text)} ตัวอักษร")
try:
    d = json.loads(text)
    s, fixes = specmod.normalize(d, cfg)
    print("JSON ✓ | แก้ให้:", fixes)
    print("ตรวจสเปก:", specmod.validate(s, files, {**custom, "files": {"emotes.animation.json"}}) or "ผ่าน")
    print(specmod.summary_th(s))
except Exception as e:
    print("JSON ✗", e, text[:600])
