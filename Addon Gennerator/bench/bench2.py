# -*- coding: utf-8 -*-
"""รอบสอง: ปิดโหมดคิด (think) + บังคับ JSON + prompt ยาวแบบงานจริง

ผลรอบแรก: ทั้งสองตัวเป็นโมเดล "คิดก่อนตอบ" — 220 token หมดไปกับการคิด เลยตอบว่างเปล่า
รอบนี้ลอง 2 แบบ  think=false  กับ  think=true แต่ให้ token เยอะพอ
และวัดความเร็วอ่าน prompt ยาว ๆ (~2,000 token) ซึ่งงานจริงจะเจอ (แนบตัวอย่างไฟล์ไปด้วย)
"""
from __future__ import annotations
import json, sys, time, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HOST = "http://127.0.0.1:11434"

SCHEMA = {
    "type": "object",
    "properties": {
        "format_version": {"type": "string"},
        "minecraft:item": {"type": "object"},
    },
    "required": ["format_version", "minecraft:item"],
}

PROMPT = (
    "You write Minecraft Bedrock add-on files. Reply with ONLY one JSON object.\n"
    "Make a behaviour-pack item definition for a sword named 'Moon Blade' in namespace 'mb',\n"
    "format_version 1.21.120, 14 damage, max stack 1, held in hand, allowed in the off hand.\n"
)


def api(path, payload):
    req = urllib.request.Request(HOST + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.loads(r.read().decode("utf-8"))


def run(model, think, fmt, prompt, n=600):
    t0 = time.time()
    body = {"model": model, "prompt": prompt, "stream": False, "think": think,
            "options": {"num_predict": n, "temperature": 0, "num_ctx": 8192}}
    if fmt:
        body["format"] = SCHEMA
    r = api("/api/generate", body)
    ns = lambda k: r.get(k, 0) / 1e9
    pn, pe, en, ev = r.get("prompt_eval_count", 0), ns("prompt_eval_duration"), r.get("eval_count", 0), ns("eval_duration")
    txt = (r.get("response") or "").strip()
    ok = True
    try:
        json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
    except Exception:
        ok = False
    print(f"  think={think!s:5} format={'schema' if fmt else 'none':6} | prompt {pn:5d} tok {pn/pe if pe else 0:6.1f} t/s"
          f" | out {en:4d} tok {en/ev if ev else 0:5.1f} t/s | thinking {len(r.get('thinking') or ''):5d} ch"
          f" | {time.time()-t0:5.1f}s | JSON {'OK' if ok else 'FAIL'}")
    if ok:
        print("    ", txt[:300].replace("\n", " "))
    else:
        print("    ", repr(txt[:200]))


if __name__ == "__main__":
    models = sys.argv[1:2] or ["qwen3.6:35b-a3b", "ornith:35b"]
    long = ("Reference file (for style only):\n" + ("{\"format_version\":\"1.20.80\",\"minecraft:item\":{\"description\":{\"identifier\":\"mb:x\"},\"components\":{\"minecraft:max_stack_size\":1}}}\n" * 60)) + PROMPT
    for m in models:
        print(f"\n=== {m} ===")
        run(m, False, False, PROMPT)
        run(m, False, True, PROMPT)
        run(m, True, True, PROMPT, n=2500)
        run(m, False, True, long)
