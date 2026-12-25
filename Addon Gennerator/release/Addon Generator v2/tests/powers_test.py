# -*- coding: utf-8 -*-
"""ตัวต่อพลัง (ไม่ใช้ AI): ใช้ "ทุกคำสั่ง" + "ทุกตัวเริ่ม" + เหตุการณ์ทั้งแพ็ก + โบนัสเซ็ต ในแพ็กเดียว
แล้วต้องผ่านตัวตรวจ และทุกตัวเริ่มต้อง "เกิดผลจริง" ในเกมจำลอง

    python tests\\powers_test.py
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))
sys.stdout.reconfigure(encoding="utf-8")

from core import config, knowledge, quick, spec as specmod  # noqa: E402
from core.pipeline import Pipeline  # noqa: E402
from core.project import Project  # noqa: E402
from validators import checks  # noqa: E402

cfg = config.load()
FX = ROOT / "tests" / "fixtures"
for old in config.WORKSPACE.glob("_powers_test*"):
    shutil.rmtree(old, ignore_errors=True)
p = Project.create("_powers_test", "wardrobe")
p.import_path(FX / "wardrobe")
q = quick.auto_draft(p.files(), "Powers Test", "wardrobe")
cat_id = q["wardrobe"]["categories"][0]["id"]
anim = next(a for a in sorted(knowledge.vanilla()["animations"]) if a.startswith("animation.player."))
fog = next(f for f in sorted(knowledge.vanilla()["fogs"]) if "hell" in f or "nether" in f)


def custom(where, steps, **kw):
    return {"where": where, "preset": quick.CUSTOM, "steps": steps, **kw}


sword = {"name": "Test Blade", "kind": "weapon", "damage": 6, "durability": 200, "abilities": [
    custom("use", [
        {"do": "sound", "id": "mob.blaze.shoot"},
        {"do": "particle", "id": "minecraft:basic_flame_particle", "pattern": "ring", "radius": 1.5},
        {"do": "projectile", "speed": 1.2, "range": 16, "trail": "minecraft:endrod",
         "on_hit": [{"do": "damage", "amount": 6}, {"do": "effect", "effect": "slowness", "target": "target", "seconds": 3},
                    {"do": "knockback", "target": "target"}],
         "on_end": [{"do": "explosion", "at": "pos", "power": 1}]},
        {"do": "shake"}, {"do": "title", "text": "ยิง!"}, {"do": "actionbar", "text": "ยิงแล้ว"}, {"do": "message", "text": "ok"},
    ], cooldown=1),
    custom("on_hit", [
        {"do": "counter", "name": "hits", "op": "add", "value": 1, "reset_after": 3, "show": True},
        {"do": "if", "check": "counter_at_least", "counter": "hits", "value": 2,
         "steps": [{"do": "dot", "damage_per_second": 1, "target": "target", "seconds": 2}, {"do": "fire", "target": "target"},
                   {"do": "launch", "target": "target"}],
         "else": [{"do": "pull", "target": "target"}]},
        {"do": "chance", "percent": 100, "steps": [{"do": "lightning", "at": "target"}]},
    ]),
    custom("charge", [
        {"do": "beam", "range": 12, "particle": "minecraft:endrod", "on_each": [{"do": "damage", "amount": 5}]},
        {"do": "aoe", "radius": 5, "on_each": [{"do": "effect", "effect": "weakness", "target": "target", "seconds": 3}]},
        {"do": "sequence", "gap": 0.25, "steps": [{"do": "particle", "id": "minecraft:endrod"}, {"do": "particle", "id": "minecraft:heart_particle"}]},
    ], charge_full=1.0, anim="spear"),
    custom("while_held", [{"do": "mana", "amount": 5}, {"do": "if", "check": "day", "steps": [{"do": "effect", "effect": "speed", "seconds": 2}]}], every=2),
    custom("on_kill", [{"do": "give_item", "item": "minecraft:diamond", "count": 2}, {"do": "summon", "entity": "minecraft:wolf", "seconds": 5}]),
    custom("on_hurt", [{"do": "shield", "amount": 4}, {"do": "damage", "target": "target", "amount": 2, "cause": "thorns"}]),
    custom("on_jump", [{"do": "dash", "strength": 1}, {"do": "use_durability", "amount": 3}], cooldown=0),
    custom("on_sneak", [{"do": "blink", "distance": 4}, {"do": "place_blocks", "block": "minecraft:glass", "shape": "wall"},
                        {"do": "command", "command": "say sneak"}]),
    custom("low_hp", [{"do": "heal", "amount": 6}, {"do": "fog", "id": fog, "seconds": 2}, {"do": "animation", "name": anim},
                      {"do": "repeat", "times": 2, "interval": 10, "while_holding": True, "steps": [{"do": "effect", "effect": "regeneration", "seconds": 2}]},
                      {"do": "delay", "ticks": 10, "steps": [{"do": "effect", "effect": "resistance", "seconds": 2}]},
                      {"do": "cooldown", "seconds": 5, "steps": [{"do": "shield", "amount": 2}]}], percent=40),
]}
helmet = {"name": "Test Helmet", "kind": "wearable", "slot": "head",
          "abilities": [custom("while_worn", [{"do": "effect", "effect": "night_vision", "seconds": 12}])]}
q["items"] = [sword, helmet] + q["items"]
q["events"] = [custom("", [{"do": "wardrobe_set", "category": cat_id, "option": 1}, {"do": "open_wardrobe"}], when="join"),
               {"when": "every", "seconds": 3, "preset": "aura_heal"}]
q["sets"] = [{"name": "ชุดทดสอบ", "items": [0, 1], "preset": "strength"}]

ref: dict = {}
raw = quick.compile_quick(q, cfg["namespace"], ref)
spec, fixes = specmod.normalize(raw, cfg)
from builders.pack import custom_ids  # noqa: E402
errs = specmod.validate(spec, p.files(), custom_ids(p.files(), spec["namespace"]))
used = {st["do"] for _, steps, _ in specmod.step_lists(spec) for st in specmod.iter_steps(steps)}
all_actions = set(knowledge.actions()["actions"]) - {"open_menu"}      # เปิดเมนู = ของโหมด AI (แบบฟอร์มมีไอเทมเมนูให้แทน)
print("ตรวจสเปก:", errs or "ผ่าน")
print("คำสั่งที่ยังไม่ได้ลอง:", sorted(all_actions - used) or "ไม่มี (ครบทุกคำสั่ง)")
p.data["quick"] = q
p.data["spec"] = spec
p.save()
res = Pipeline(p, cfg).run("", skip_ai=True)
pt = checks.LAST_PLAYTEST or {}
ns = spec["namespace"]
EFFECT_KEYS = {"damage_total", "heals", "effects", "knockback", "impulse", "teleports", "spawnEntity", "explosions", "fire",
               "animations", "commands", "blocks_set", "titles", "forms", "messages", "properties_set", "items_given", "durability_used"}
bad = []
blade = pt.get("items", {}).get(f"{ns}:{ref['items'][0]}", {})
for trig in specmod.TRIGGERS:
    if trig == "while_worn":
        continue
    d = blade.get(trig)
    ok = bool(d) and bool(EFFECT_KEYS & set(d))
    print(f"  {'✓' if ok else '✗'} ดาบ {trig:<10} → {json.dumps(d, ensure_ascii=False) if d else 'ไม่ได้ทดสอบ'}")
    if not ok:
        bad.append(trig)
hat = pt.get("items", {}).get(f"{ns}:{ref['items'][1]}", {}).get("while_worn") or {}
print(f"  {'✓' if 'effects' in hat else '✗'} หมวก while_worn → {hat}")
if "effects" not in hat:
    bad.append("while_worn")
join = (pt.get("events") or {}).get("0") or {}
print(f"  {'✓' if join.get('properties_set') and join.get('forms') else '✗'} เข้าเกม: เปลี่ยนชุด + เปิดตู้ → {join}")
if not (join.get("properties_set") and join.get("forms")):
    bad.append("event join")
every = (pt.get("events") or {}).get("1") or {}
print(f"  {'✓' if every.get('heals') else '✗'} ทุก 3 วิ ฮีล → {every}")
if not every.get("heals"):
    bad.append("event every")
st = (pt.get("sets") or {}).get("0") or {}
print(f"  {'✓' if st.get('effects') else '✗'} โบนัสเซ็ต → {st}")
if not st.get("effects"):
    bad.append("set")
item = json.loads((p.build_dir / "BP" / "items" / f"{ref['items'][0]}.json").read_text(encoding="utf-8"))
comps = item["minecraft:item"]["components"]
charge_ok = comps.get("minecraft:use_animation") == "spear" and comps.get("minecraft:food", {}).get("can_always_eat")
print(f"  {'✓' if charge_ok else '✗'} ไอเทมชาร์จ: use_animation={comps.get('minecraft:use_animation')} use_modifiers={comps.get('minecraft:use_modifiers')}")
if not charge_ok:
    bad.append("charge item json")
print("สร้างผ่าน:", res.get("ok"), res.get("error", ""), "| ตัวตรวจ error:", [i for i in (p.data.get("issues") or []) if i["level"] == "error"])
ok = not errs and not (all_actions - used) and res.get("ok") and not bad
print("ผล:", "ผ่านทั้งหมด ✓" if ok else f"ไม่ผ่าน: {bad}")
sys.exit(0 if ok else 1)
