# -*- coding: utf-8 -*-
"""ทดสอบตัวสร้าง + runtime + ตัวตรวจ โดยไม่ใช้ AI (สเปกเขียนมือ)

    python tests\\manual_spec_test.py
ต้องได้ error = 0 และทุกสกิลต้อง "ทำอะไรบางอย่าง" ในตัวจำลอง
"""
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))
sys.stdout.reconfigure(encoding="utf-8")

from builders import pack  # noqa: E402
from core import config, spec as specmod  # noqa: E402
from validators import checks  # noqa: E402

cfg = config.load()

# ประกอบข้อความสั่งงาน AI ทุกแบบ (กันพลาดแบบ f-string ที่เคยทำให้ชุดทดสอบพังทั้งรอบ)
from core import prompts  # noqa: E402
for fn, args in ((prompts.planner_system, (cfg,)), (prompts.reviewer_system, ()), (prompts.preset_reference, ()),
                 (prompts.research_queries_system, ()), (prompts.research_summary_system, ())):
    assert len(fn(*args)) > 50, fn.__name__
prompts.planner_user("ทดสอบ", "skill", [], {}, "mb")
prompts.reviewer_user("ทดสอบ", {"items": []}, "", [])
print("ประกอบข้อความสั่งงาน AI ได้ครบ")

raw = {
    "pack_name": "Thunder Book Test",
    "summary": "หนังสือสายฟ้า 3 สกิล + ดาบไฟ + หมวกวิ่งเร็ว + เมนูท่าทาง",
    "items": [
        {"id": "thunder_book", "name": "§eหนังสือสายฟ้า", "kind": "skill", "skills": ["bolt", "storm", "judgement"]},
        {"id": "flame_sword", "name": "ดาบเพลิง", "kind": "weapon", "damage": 9,
         "on_hit": [{"do": "fire", "seconds": 3}, {"do": "particle", "id": "minecraft:basic_flame_particle", "at": "target"}]},
        {"id": "wind_hat", "name": "หมวกสายลม", "kind": "wearable", "slot": "head",
         "while_worn": [{"do": "effect", "effect": "speed", "seconds": 2, "level": 2}]},
        {"id": "emote_stick", "name": "ไม้ท่าทาง", "kind": "menu", "menu": "emotes"},
    ],
    "skills": [
        {"id": "bolt", "name": "Lightning Bolt", "thai": "สายฟ้าฟาด", "cooldown": 4, "mana": 20, "steps": [
            {"do": "sound", "id": "ambient.weather.thunder", "volume": 0.6},
            {"do": "projectile", "speed": 1.5, "range": 20, "trail": "minecraft:electric_spark_particle",
             "on_hit": [{"do": "damage", "amount": 8, "cause": "lightning"}, {"do": "lightning", "at": "target"}]}]},
        {"id": "storm", "name": "Thunder Storm", "thai": "พายุสายฟ้า", "cooldown": 10, "mana": 40, "steps": [
            {"do": "repeat", "times": 5, "interval": 10, "steps": [
                {"do": "aoe", "center": "origin", "radius": 6, "on_each": [
                    {"do": "damage", "amount": 3, "cause": "magic"}, {"do": "effect", "effect": "slowness", "target": "target", "seconds": 2}]},
                {"do": "particle", "id": "minecraft:electric_spark_particle", "at": "origin", "pattern": "ring", "radius": 6}]}]},
        {"id": "judgement", "name": "Judgement", "thai": "พิพากษา", "cooldown": 20, "mana": 80, "steps": [
            {"do": "title", "text": "§e⚡ พิพากษา ⚡"},
            {"do": "shake", "intensity": 0.4, "seconds": 1},
            {"do": "place_blocks", "block": "minecraft:glass", "shape": "cage", "at": "look", "radius": 2, "seconds": 4},
            {"do": "delay", "ticks": 20, "steps": [
                {"do": "damage", "target": "enemies", "center": "look", "radius": 8, "amount": 15, "cause": "lightning"},
                {"do": "knockback", "target": "enemies", "center": "look", "radius": 8, "strength": 2, "from": "look"}]}]},
    ],
    "menus": [{"id": "emotes", "title": "ท่าทาง", "buttons": [
        {"text": "โบกมือ", "steps": [{"do": "animation", "name": "animation.player.wave"}]},
        {"text": "ฮีล", "steps": [{"do": "heal", "amount": 6}, {"do": "sound", "id": "random.levelup"}]}]}],
}
spec, fixes = specmod.normalize(raw, cfg)
print("แก้ให้:", fixes)
custom = pack.custom_ids([], spec["namespace"])
errs = specmod.validate(spec, [], custom)
print("ตรวจสเปก:", errs or "ผ่าน")
print(specmod.summary_th(spec))
meta = {k: str(uuid.uuid4()) for k in ("uuid_bp", "uuid_bp_data", "uuid_bp_script", "uuid_rp", "uuid_rp_res")}
meta["build"] = 1
out = ROOT / "workspace" / "_manual_test" / "build"
res = pack.build(spec, [], out, meta, cfg)
print("เขียน", len(res["files"]), "ไฟล์ | เตือน:", res["warnings"])
issues = checks.run(res["bp"], res["rp"])
for i in issues:
    print(" ", i)
print("error:", sum(i.level == "error" for i in issues))
pt = checks.LAST_PLAYTEST or {}
for sid, d in (pt.get("skills") or {}).items():
    print("  สกิล", sid, "→", d)
