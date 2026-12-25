# -*- coding: utf-8 -*-
"""วัดความเร็วจริงของโมเดลในเครื่องนี้ ก่อนตัดสินใจว่าจะใช้ตัวไหน

    python bench\bench.py                 วัดทุกตัวที่โหลดไว้แล้ว
    python bench\bench.py qwen2.5-coder:7b   วัดเฉพาะตัวที่ระบุ

วัด 3 อย่างที่มีผลกับงานจริง
  โหลดเข้าเครื่อง (load)  - รอกี่วินาทีกว่าจะเริ่มตอบ (สลับโมเดลไปมาจะเจอทุกครั้ง)
  คิด (prompt eval)       - อ่านคำสั่ง/ไฟล์ที่ยาว ๆ เร็วแค่ไหน
  พิมพ์ (eval)            - tok/s ที่เห็นเป็นตัวหนังสือไหลออกมา
แล้วดูด้วยว่ารันบน GPU กี่ % (ollama ตอบมาใน /api/ps)
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request

HOST = "http://127.0.0.1:11434"

# งานจริงที่เราจะใช้: ให้แต่งไฟล์ไอเทมของแอดออน Bedrock ออกมาเป็น JSON
PROMPT = (
    "You write Minecraft Bedrock add-on files. Reply with ONLY one JSON object, no prose.\n"
    "Make a behaviour-pack item definition for a sword named 'Moon Blade' in namespace 'mb',\n"
    "format_version 1.21.120, 14 damage, max stack 1, held in hand, allowed in the off hand.\n"
)


def api(path: str, payload: dict | None = None, timeout: int = 600):
    url = f"{HOST}{path}"
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data,
                                 headers={"Content-Type": "application/json"} if data else {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def models() -> list[str]:
    return [m["name"] for m in api("/api/tags").get("models", [])]


def where(name: str) -> str:
    """ollama บอกว่าโมเดลนี้อยู่บน GPU กี่ % (ดูจาก size vs size_vram)"""
    for m in api("/api/ps").get("models", []):
        if m["name"] == name:
            total, vram = m.get("size", 0), m.get("size_vram", 0)
            if not total:
                return "?"
            pct = round(vram * 100 / total)
            return f"GPU {pct}% / CPU {100 - pct}%  ({vram/1e9:.1f} GB ใน VRAM)"
    return "?"


def bench(name: str):
    print(f"\n=== {name} ===")
    t0 = time.time()
    try:
        r = api("/api/generate", {"model": name, "prompt": PROMPT, "stream": False,
                                  "options": {"num_predict": 220, "temperature": 0}})
    except urllib.error.URLError as e:
        print("  รันไม่ได้:", e)
        return
    wall = time.time() - t0
    ns = lambda k: r.get(k, 0) / 1e9
    load, pe, pn, ev, en = ns("load_duration"), ns("prompt_eval_duration"), \
        r.get("prompt_eval_count", 0), ns("eval_duration"), r.get("eval_count", 0)
    print(f"  ที่อยู่      : {where(name)}")
    print(f"  โหลดเข้าเครื่อง: {load:6.1f} วิ")
    print(f"  อ่านคำสั่ง   : {pn:4d} tok / {pe:5.1f} วิ = {pn/pe if pe else 0:6.1f} tok/s")
    print(f"  พิมพ์ตอบ     : {en:4d} tok / {ev:5.1f} วิ = {en/ev if ev else 0:6.1f} tok/s")
    print(f"  รวมทั้งหมด   : {wall:6.1f} วิ")
    body = (r.get("response") or "").strip()
    try:
        s, e = body.index("{"), body.rindex("}") + 1
        json.loads(body[s:e])
        print("  JSON ที่ตอบ  : ใช้ได้ (parse ผ่าน)")
    except Exception:
        print("  JSON ที่ตอบ  : พัง/ไม่ใช่ JSON  ->", body[:120].replace("\n", " "))


if __name__ == "__main__":
    try:
        have = models()
    except Exception as e:
        print("ต่อ ollama ไม่ได้ — เปิดโปรแกรม Ollama ก่อน แล้วค่อยรันใหม่")
        print(" ", e)
        raise SystemExit(1)
    want = sys.argv[1:] or have
    print("โมเดลในเครื่อง:", ", ".join(have) or "(ไม่มี)")
    for n in want:
        bench(n)
    print("\nเทียบเกณฑ์: ~20 tok/s ขึ้นไป = ใช้ทำงานโต้ตอบไหว / ต่ำกว่า ~8 tok/s = เอาไว้คิดงานยาว ๆ แบบปล่อยทิ้งไว้")
