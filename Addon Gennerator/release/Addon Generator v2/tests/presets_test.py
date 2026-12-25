# -*- coding: utf-8 -*-
"""ตรวจความสามารถสำเร็จรูปทุกอัน (ไม่ใช้ AI): แปลงเป็น steps → ตรวจสเปก → สร้างแพ็ก → ทดลองกดในเกมจำลอง

    python tests\\presets_test.py
ทุกอันต้องผ่านตัวตรวจ และต้อง "ทำอะไรได้จริง" ในเกมจำลอง
"""
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))
sys.stdout.reconfigure(encoding="utf-8")

from builders import pack  # noqa: E402
from core import config, quick, spec as specmod  # noqa: E402
from validators import checks  # noqa: E402

cfg = config.load()
P = quick.presets()["presets"]
items, errors = [], []

# อาวุธ 1 ชิ้นต่อความสามารถ "ตีโดน" / ของใส่ต่อ "ใส่ไว้" (และตัวเริ่มอื่นของของใส่) / หนังสือสกิลรวมทุกสกิล
WEAR_TRIGGERS = {"while_worn": "head", "on_hurt": "chest", "on_jump": "feet", "low_hp": "head"}
for pid, p in P.items():
    if "on_hit" in p["where"]:
        items.append({"name": f"ดาบ {p['th']}", "kind": "weapon", "damage": 5, "abilities": [{"where": "on_hit", "preset": pid}]})
    for where, slot in WEAR_TRIGGERS.items():
        if where in p["where"]:
            items.append({"name": f"ของใส่ {p['th']}", "kind": "wearable", "slot": slot,
                          "abilities": [{"where": where, "preset": pid, "cooldown": p.get("cooldown")}]})
NO_EFFECT = ("emote", "play_sound", "welcome")      # ไม่มีผลกับใครโดยตั้งใจ (ท่า / เสียง / ข้อความ)
skill_ids = [pid for pid, p in P.items() if "skill" in p["where"] and pid not in NO_EFFECT]
items.append({"name": "หนังสือรวมสกิล", "kind": "skill",
              "skills": [{"name": P[pid]["th"], "preset": pid, "cooldown": 1} for pid in skill_ids]})
items.append({"name": "ไม้เมนู", "kind": "menu", "buttons": [{"text": "ฮีล", "preset": "heal"}, {"text": "วาร์ป", "preset": "blink"}]})
events = [{"when": "join", "preset": pid} for pid, p in P.items() if "event" in p["where"] and pid not in NO_EFFECT]

q = {"pack_name": "Preset Test", "items": items, "events": events}
raw = quick.compile_quick(q, cfg["namespace"])
spec, fixes = specmod.normalize(raw, cfg)
errs = specmod.validate(spec, [], pack.custom_ids([], spec["namespace"]))
print(f"ความสามารถ {len(P)} แบบ → ไอเทม {len(spec['items'])} · สกิล {len(spec['skills'])}")
print("ตรวจสเปก:", errs or "ผ่าน")
meta = {k: str(uuid.uuid4()) for k in ("uuid_bp", "uuid_bp_data", "uuid_bp_script", "uuid_rp", "uuid_rp_res")}
meta["build"] = 1
res = pack.build(spec, [], ROOT / "workspace" / "_presets_test" / "build", meta, cfg)
issues = checks.run(res["bp"], res["rp"])
bad = [i for i in issues if i.level == "error"]
for i in bad:
    print("  ", i)
pt = checks.LAST_PLAYTEST or {}
dead = []
names = {s["id"]: s["name"] for s in spec["skills"]}
for sid, d in (pt.get("skills") or {}).items():
    useful = [k for k in d if k not in ("errors", "sounds", "particles", "titles")]
    print(f"  สกิล {names.get(sid, sid):<24} → " + (", ".join(f"{k}={v}" for k, v in d.items() if k != "errors") or "ไม่เกิดอะไร"))
    if not useful:
        dead.append(sid)
for iid, d in (pt.get("items") or {}).items():
    for part in dict.fromkeys(("on_hit", *WEAR_TRIGGERS)):
        if part in d and not any(k for k in d[part] if k not in ("errors", "sounds", "particles")):
            dead.append(f"{iid}.{part}")
for i, d in (pt.get("events") or {}).items():
    if not any(k for k in d if k not in ("errors", "sounds", "particles", "titles")):
        dead.append(f"event[{i}]")
print("error:", len(bad), "| ไม่เกิดผล:", dead or "ไม่มี")
sys.exit(1 if (bad or errs or dead) else 0)
