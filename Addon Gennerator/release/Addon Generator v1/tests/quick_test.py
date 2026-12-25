# -*- coding: utf-8 -*-
"""โหมดสร้างเร็ว (ไม่ใช้ AI): โยนไฟล์ → จับคู่เป็นไอเทมเอง → สร้าง → ต้องผ่านตัวตรวจ

    python tests\\quick_test.py
"""
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))
sys.stdout.reconfigure(encoding="utf-8")

from core import config, quick  # noqa: E402
from core.pipeline import Pipeline  # noqa: E402
from core.project import Project  # noqa: E402

FX = ROOT / "tests" / "fixtures"
CASES = [
    ("sword", "weapon", ["sword"], lambda q: q["items"][0]["model"] == "mysword.geo.json" and q["items"][0]["texture"] == "mysword_texture.png"
     and q["items"][0]["icon"] == "mysword_icon.png" and q["items"][0].get("animations", {}).get("third_person") == "animation.mysword.hold_third_person"),
    ("catboot", "wearable", ["catboot"], lambda q: q["items"][0]["kind"] == "wearable" and q["items"][0]["texture"] == "cat_shoe_texture.png"),
    ("wardrobe", "wardrobe", ["wardrobe"], lambda q: len(q["wardrobe"]["categories"][0]["options"]) >= 1 and any(i.get("wardrobe") for i in q["items"])),
    ("emote", "animation", ["emote"], lambda q: any(len(i.get("buttons", [])) == 2 for i in q["items"])),
    ("mix", "misc", ["sword", "catboot", "ink"], lambda q: len(q["items"]) >= 2),
]
cfg = config.load()
ok_all = True
for name, cat, groups, check in CASES:
    for old in config.WORKSPACE.glob(f"_quick_{name}*"):
        shutil.rmtree(old, ignore_errors=True)
    p = Project.create(f"_quick_{name}", cat)
    for g in groups:
        p.import_path(FX / g)
    t0 = time.time()
    q = quick.auto_draft(p.files(), p.data["name"], cat)
    good = bool(check(q))
    # ใส่ความสามารถให้ไอเทมแรกแบบที่ผู้ใช้จะกดในหน้าเว็บ
    it = q["items"][0]
    if it["kind"] == "weapon":
        it["abilities"] = [{"where": "on_hit", "preset": "fire", "params": {"seconds": 5}}]
    elif it["kind"] == "wearable":
        it["abilities"] = [{"where": "while_worn", "preset": "speed", "params": {"level": 2}}]
    p.data["quick"] = q
    p.data["spec"] = quick.compile_quick(q, cfg["namespace"])
    p.save()
    res = Pipeline(p, cfg).run("", skip_ai=True)
    took = time.time() - t0
    ok = good and res.get("ok")
    ok_all &= bool(ok)
    print(f"{'✓' if ok else '✗'} {name:<9} จับคู่ถูก={good} สร้างผ่าน={res.get('ok')} {took:.1f} วิ | "
          + " · ".join(f"{i['name']}({i['kind']}{', ' + i['model'] if i.get('model') else ''})" for i in q["items"])
          + (f" | ตู้: {[o['name'] for c in q['wardrobe']['categories'] for o in c['options']]}" if q.get("wardrobe") else ""))
    if not ok:
        print("   ", json.dumps(q, ensure_ascii=False)[:600], res.get("error", ""))
sys.exit(0 if ok_all else 1)
