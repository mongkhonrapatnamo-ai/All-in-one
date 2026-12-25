# -*- coding: utf-8 -*-
"""สเปกแอดออน — สิ่งเดียวที่ AI ต้องเขียน

AI ไม่เขียนไฟล์ Bedrock เอง (วัดแล้ว มันแต่งชื่อคอมโพเนนต์ที่ไม่มีจริง)
AI เขียนแค่ "สเปก" ข้างล่าง → ตัวสร้าง (builders) แปลงเป็นไฟล์ BP/RP ที่ถูกกฎทุกไฟล์
แล้ว validate() ตรวจสเปกก่อนสร้าง: คำสั่งมีจริงไหม เสียง/พาร์ติเคิล/เอฟเฟกต์มีจริงไหม ค่าเกินช่วงไหม
"""
from __future__ import annotations

import copy
import re

from . import knowledge
from .assets import slug

ITEM_KINDS = ["weapon", "skill", "wearable", "menu", "tool", "misc"]
SLOTS = ["head", "chest", "legs", "feet", "offhand"]
HOLDS = ["auto", "sword", "spear", "book", "none"]
COLORS = ["§c", "§6", "§e", "§a", "§b", "§9", "§d", "§5", "§f", "§7", "§4", "§2", "§3", "§1"]

# ตัวเริ่มพลังของไอเทม ("เมื่อไหร่") — ชื่อช่องในไอเทม = ชื่อตัวเริ่ม, คูลดาวน์ = <ชื่อ>_cooldown
#   target  = มี "ตัวที่โดน" ให้ใช้ target='target' ได้ไหม   cooldown = ค่าเริ่ม (None = ไม่มีคูลดาวน์ ทำทุก 1 วิ)
TRIGGERS = {
    "use":        {"th": "กดใช้แล้ว…", "target": False, "cooldown": 1},
    "on_hit":     {"th": "ตีโดนแล้ว…", "target": True, "cooldown": 0},
    "charge":     {"th": "กดค้างชาร์จแล้วปล่อย… (แรงตามเวลาชาร์จ)", "target": False, "cooldown": 0},
    "while_held": {"th": "ถือไว้ (ทำซ้ำทุก X วิ)…", "target": False, "cooldown": None},
    "while_worn": {"th": "ใส่ไว้ (ทำซ้ำทุก X วิ)…", "target": False, "cooldown": None},
    "on_kill":    {"th": "ฆ่าศัตรูได้แล้ว…", "target": False, "cooldown": 0},
    "on_hurt":    {"th": "ตัวเองโดนตีแล้ว… (ตัวที่ตีเรา = เป้าหมาย)", "target": True, "cooldown": 1},
    "on_jump":    {"th": "กดกระโดดแล้ว…", "target": False, "cooldown": 1},
    "on_sneak":   {"th": "กดย่อแล้ว…", "target": False, "cooldown": 1},
    "low_hp":     {"th": "เลือดต่ำกว่า X% แล้ว…", "target": False, "cooldown": 20},
}
STEP_KEYS = tuple(TRIGGERS)
CHARGE_ANIMS = ["bow", "spear", "crossbow", "block", "brush", "spyglass", "none"]
EVENT_WHEN = {"join": "เข้าเกมครั้งแรก", "respawn": "เกิดใหม่หลังตาย", "every": "ทุก X วินาที (ทุกคน)"}

# สำคัญ: ต้อง additionalProperties = true — Ollama แปลง schema เป็น grammar แล้วถ้าไม่เปิดไว้
# AI จะพิมพ์ได้แค่ {"do": "..."} ช่องอื่นหายหมด (เจอจริงรอบทดสอบแรก: แก้ 3 รอบก็ไม่ผ่านเพราะพิมพ์ไม่ได้)
STEP = {"type": "object", "properties": {"do": {"type": "string"}}, "required": ["do"], "additionalProperties": True}

# schema ที่ส่งให้ Ollama บังคับรูป JSON (ไม่ลึกเกิน — ข้างใน steps ปล่อยเป็น object ทั่วไป)
SCHEMA = {
    "type": "object",
    "properties": {
        "pack_name": {"type": "string"},
        "summary": {"type": "string"},
        "items": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"}, "name": {"type": "string"}, "kind": {"type": "string", "enum": ITEM_KINDS},
            "icon": {"type": ["string", "null"]}, "model": {"type": ["string", "null"]}, "texture": {"type": ["string", "null"]},
            "hold": {"type": "string", "enum": HOLDS}, "slot": {"type": ["string", "null"]},
            "damage": {"type": "number"}, "durability": {"type": "integer"}, "stack": {"type": "integer"},
            "glint": {"type": "boolean"}, "skills": {"type": "array", "items": {"type": "string"}},
            "use": {"type": "array", "items": STEP}, "use_cooldown": {"type": "number"},
            "on_hit": {"type": "array", "items": STEP}, "on_hit_cooldown": {"type": "number"},
            "while_held": {"type": "array", "items": STEP}, "while_worn": {"type": "array", "items": STEP},
            "on_kill": {"type": "array", "items": STEP}, "on_hurt": {"type": "array", "items": STEP},
            "on_jump": {"type": "array", "items": STEP}, "on_sneak": {"type": "array", "items": STEP},
            "low_hp": {"type": "array", "items": STEP}, "charge": {"type": "array", "items": STEP},
            "menu": {"type": ["string", "null"]},
            "animations": {"type": "object", "additionalProperties": True},
            "hold_offset": {"type": "object", "additionalProperties": True},
        }, "required": ["id", "name", "kind"], "additionalProperties": True}},
        "skills": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"}, "name": {"type": "string"}, "thai": {"type": "string"}, "color": {"type": "string"},
            "cooldown": {"type": "number"}, "mana": {"type": "number"},
            "steps": {"type": "array", "items": STEP},
        }, "required": ["id", "name", "steps"]}},
        "menus": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"}, "title": {"type": "string"}, "body": {"type": "string"},
            "buttons": {"type": "array", "items": {"type": "object", "properties": {
                "text": {"type": "string"}, "steps": {"type": "array", "items": STEP}}, "required": ["text", "steps"]}},
        }, "required": ["id", "buttons"]}},
        "mana": {"type": "object", "properties": {"enabled": {"type": "boolean"}, "max": {"type": "number"}, "regen": {"type": "number"}},
                 "additionalProperties": True},
        "wardrobe": {"type": "object", "properties": {
            "title": {"type": "string"},
            "categories": {"type": "array", "items": {"type": "object", "properties": {
                "id": {"type": "string"}, "name": {"type": "string"}, "attach": {"type": "string"},
                "options": {"type": "array", "items": {"type": "object", "properties": {
                    "name": {"type": "string"}, "model": {"type": "string"}, "texture": {"type": "string"},
                    "icon": {"type": ["string", "null"]}}, "required": ["name", "model", "texture"], "additionalProperties": True}},
            }, "required": ["id", "name", "options"], "additionalProperties": True}},
        }, "additionalProperties": True},
        "not_supported": {"type": "array", "items": {"type": "string"}},
        "research": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["pack_name", "summary", "items"],
}
WARDROBE_ATTACH = ["head", "body", "rightArm", "leftArm", "rightLeg", "leftLeg"]


@__import__("functools").lru_cache(maxsize=1)
def strict_schema() -> dict:
    """schema แบบเข้ม สร้างจาก actions.json — AI พิมพ์ได้เฉพาะชื่อช่อง/ชื่อคำสั่งที่มีจริง

    ทำไม: schema หลวม (additionalProperties: true) ให้ grammar ยอมชื่อช่องอะไรก็ได้ แล้ว ornith เพี้ยนเป็น
    "use_cooldown\\": 0.5, ":" (รอบทดสอบสุดท้าย) — แบบเข้มพิมพ์ชื่อผิดไม่ได้ตั้งแต่ต้น
    """
    from . import quick
    acts = knowledge.actions()["actions"]
    pre = quick.presets()["presets"]
    step_props: dict = {"do": {"type": "string", "enum": sorted(acts) + ["preset"]},
                        "preset": {"type": "string", "enum": sorted(pre)}}
    tmap = {"number": {"type": "number"}, "int": {"type": "integer"}, "bool": {"type": "boolean"}}
    for p in pre.values():               # ช่องปรับค่าของทางลัด (damage, sound …) ต้องพิมพ์ได้ด้วย
        for k, d in p["params"].items():
            if k not in step_props:
                step_props[k] = tmap.get(d["type"], {"type": "string"})
    for a in acts.values():
        for fname, f in a["fields"].items():
            if fname in step_props:
                continue
            if f["type"] == "steps":
                step_props[fname] = {"$ref": "#/$defs/steps"}
            elif f["type"] in tmap:
                step_props[fname] = tmap[f["type"]]
            else:
                step_props[fname] = {"type": "string"}
    steps_ref = {"$ref": "#/$defs/steps"}
    item = {"type": "object", "additionalProperties": False, "required": ["id", "name", "kind"], "properties": {
        "id": {"type": "string"}, "name": {"type": "string"}, "kind": {"type": "string", "enum": ITEM_KINDS},
        "icon": {"type": ["string", "null"]}, "model": {"type": ["string", "null"]}, "texture": {"type": ["string", "null"]},
        "slot": {"type": ["string", "null"]}, "damage": {"type": "number"}, "durability": {"type": "integer"},
        "glint": {"type": "boolean"}, "skills": {"type": "array", "items": {"type": "string"}},
        "use": steps_ref, "use_cooldown": {"type": "number"}, "on_hit": steps_ref, "on_hit_cooldown": {"type": "number"},
        "while_held": steps_ref, "while_worn": steps_ref, "menu": {"type": ["string", "null"]},
        **{k: steps_ref for k in ("on_kill", "on_hurt", "on_jump", "on_sneak", "low_hp", "charge")},
        **{f"{k}_cooldown": {"type": "number"} for k in ("on_kill", "on_hurt", "on_jump", "on_sneak", "low_hp", "charge")},
        "low_hp_percent": {"type": "number"}, "charge_min": {"type": "number"}, "charge_full": {"type": "number"},
        "wardrobe": {"type": "boolean"},
        "animations": {"type": "object", "additionalProperties": False,
                       "properties": {"third_person": {"type": "string"}, "first_person": {"type": "string"}}}}}
    skill = {"type": "object", "additionalProperties": False, "required": ["id", "name", "steps"], "properties": {
        "id": {"type": "string"}, "name": {"type": "string"}, "thai": {"type": "string"}, "color": {"type": "string"},
        "cooldown": {"type": "number"}, "mana": {"type": "number"}, "steps": steps_ref}}
    menu = {"type": "object", "additionalProperties": False, "required": ["id", "title", "buttons"], "properties": {
        "id": {"type": "string"}, "title": {"type": "string"}, "body": {"type": "string"},
        "buttons": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["text", "steps"],
                                                "properties": {"text": {"type": "string"}, "steps": steps_ref}}}}}
    option = {"type": "object", "additionalProperties": False, "required": ["name", "model", "texture"], "properties": {
        "name": {"type": "string"}, "model": {"type": "string"}, "texture": {"type": "string"}, "icon": {"type": ["string", "null"]}}}
    wardrobe = {"type": "object", "additionalProperties": False, "properties": {
        "title": {"type": "string"},
        "categories": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["id", "name", "options"],
                                                   "properties": {"id": {"type": "string"}, "name": {"type": "string"},
                                                                  "attach": {"type": "string", "enum": WARDROBE_ATTACH},
                                                                  "options": {"type": "array", "items": option}}}}}}
    return {
        "type": "object", "additionalProperties": False, "required": ["pack_name", "summary", "items"],
        "$defs": {"step": {"type": "object", "additionalProperties": False, "required": ["do"], "properties": step_props},
                  "steps": {"type": "array", "items": {"$ref": "#/$defs/step"}}},
        "properties": {
            "pack_name": {"type": "string"}, "summary": {"type": "string"},
            "items": {"type": "array", "items": item}, "skills": {"type": "array", "items": skill},
            "menus": {"type": "array", "items": menu},
            "mana": {"type": "object", "additionalProperties": False,
                     "properties": {"enabled": {"type": "boolean"}, "max": {"type": "number"}, "regen": {"type": "number"}}},
            "wardrobe": wardrobe,
            "not_supported": {"type": "array", "items": {"type": "string"}},
            "research": {"type": "array", "items": {"type": "string"}},
        },
    }

REVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "checklist": {"type": "array", "items": {"type": "object", "properties": {
            "requirement": {"type": "string"}, "present": {"type": "boolean"}, "where": {"type": "string"}},
            "required": ["requirement", "present"], "additionalProperties": True}},
        "ok": {"type": "boolean"},
        "score": {"type": "integer"},
        "problems": {"type": "array", "items": {"type": "string"}},
        "suggestions": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["checklist", "ok", "problems"],
}


# ------------------------------------------------------------------ #
# ทำความสะอาด — แก้ที่ AI ชอบพลาดแบบเดาได้ ก่อนจะไปตรวจจริง
# ------------------------------------------------------------------ #
def _num(v, default, lo=None, hi=None):
    try:
        x = float(v)
    except Exception:
        return default
    if lo is not None:
        x = max(lo, x)
    if hi is not None:
        x = min(hi, x)
    return int(x) if x == int(x) else round(x, 3)


def _clean_steps(steps, fixes: list, where: str):
    acts = knowledge.actions()["actions"]
    out = []
    for s in steps or []:
        if not isinstance(s, dict):
            continue
        s = dict(s)
        do = str(s.get("do", "")).strip().lower()
        if do == "preset":
            # ทางลัดของ AI: {"do":"preset","preset":"fireball","damage":10} → ขยายเป็นขั้นตอนเต็ม (ชุดเดียวกับโหมดสร้างเร็ว)
            from . import quick
            pid = str(s.get("preset") or "")
            p = quick.presets()["presets"].get(pid)
            if not p:
                out.append({"do": "preset", "preset": pid})       # ปล่อยให้ validate แจ้ง error พร้อมรายชื่อที่มี
                continue
            params = {k: s[k] for k in p["params"] if k in s and s[k] not in (None, "")}
            out.extend(_clean_steps(quick.expand(pid, params), fixes, where))
            continue
        alias = {"damage_area": "aoe", "area": "aoe", "shoot": "projectile", "sfx": "sound", "play_sound": "sound",
                 "spawn_particle": "particle", "particles": "particle", "wait": "delay", "loop": "repeat",
                 "teleport": "blink", "potion": "effect", "buff": "effect", "debuff": "effect", "strike": "lightning",
                 "thunder": "lightning", "explode": "explosion", "heal_self": "heal", "summon_entity": "summon",
                 "play_animation": "animation", "run_command": "command", "knock": "knockback", "push": "knockback"}.get(do, do)
        if alias != do:
            fixes.append(f"{where}: เปลี่ยนคำสั่ง '{do}' เป็น '{alias}'")
        s["do"] = alias
        # ชื่อช่องที่ AI ชอบสลับกัน (เจอในรอบทดสอบ: aoe ใส่ "steps" แทน "on_each")
        field_alias = {"aoe": {"steps": "on_each", "on_hit": "on_each", "each": "on_each", "actions": "on_each"},
                       "beam": {"steps": "on_each", "on_hit": "on_each", "each": "on_each"},
                       "projectile": {"steps": "on_hit", "on_each": "on_hit", "hit": "on_hit", "particle": "trail"},
                       "repeat": {"on_each": "steps", "actions": "steps", "count": "times", "every": "interval"},
                       "delay": {"on_each": "steps", "actions": "steps", "seconds": None},
                       "chance": {"on_each": "steps", "actions": "steps", "chance": "percent"},
                       "effect": {"id": "effect", "duration": "seconds"},
                       "damage": {"damage": "amount", "value": "amount"},
                       "heal": {"value": "amount", "hp": "amount"}}.get(alias, {})
        for wrong, right in field_alias.items():
            if wrong in s and right and right not in s:
                s[right] = s.pop(wrong)
                fixes.append(f"{where}: {alias}.{wrong} → {right}")
        if alias == "delay" and "ticks" not in s and "seconds" in s:
            s["ticks"] = int(_num(s.pop("seconds"), 1) * 20)
        if alias == "effect" and "level" not in s and "amplifier" in s:       # amplifier นับจาก 0, level นับจาก 1
            s["level"] = int(_num(s.pop("amplifier"), 0)) + 1
        # ชื่อ id ที่ AI เอาไปใส่ช่องอื่น (ต้องทำก่อนตัดช่องที่ไม่ใช้)
        if alias == "particle" and "id" not in s:
            s["id"] = s.pop("particle", None) or s.pop("name", None)
        if alias == "sound" and "id" not in s:
            s["id"] = s.pop("sound", None) or s.pop("name", None)
        if alias == "animation" and "name" not in s:
            s["name"] = s.pop("animation", None) or s.pop("id", None)
        if alias == "give_item":
            if "item" not in s:
                s["item"] = s.pop("id", None) or s.pop("name", None)
            if isinstance(s.get("item"), str) and s["item"] and ":" not in s["item"]:
                s["item"] = "minecraft:" + s["item"].strip().lower().replace(" ", "_")
        spec = acts.get(alias)
        if spec:
            # ช่องของคำสั่งอื่นที่หลงมา (schema แบบเข้มรวมทุกช่องไว้ในที่เดียว เช่น particle มี volume/shape)
            # ตัวแปลในเกมไม่อ่านอยู่แล้ว ตัดทิ้งก่อนให้ผู้ตรวจเห็น จะได้ไม่เถียงกันเรื่องที่ไม่มีผล
            stray = [k for k in s if k != "do" and k not in spec["fields"]]
            for k in stray:
                s.pop(k)
            if stray:
                fixes.append(f"{where}: ตัดช่องที่ {alias} ไม่ใช้ ({', '.join(stray)})")
            for fname, f in spec["fields"].items():
                v = s.get(fname)
                # {"id": "minecraft:flame…"} ในช่องที่ต้องเป็นชื่อ → เอาแค่ชื่อ
                if isinstance(v, dict) and f["type"] in ("sound", "particle", "animation", "entity", "block", "effect"):
                    inner = v.get("id") or v.get("name") or v.get(f["type"])
                    if isinstance(inner, str):
                        s[fname] = inner
                        fixes.append(f"{where}: {alias}.{fname} เป็นก้อน {{…}} → ใช้ '{inner}'")
                if f["type"] == "steps" and isinstance(s.get(fname), dict):
                    s[fname] = [s[fname]]
                if f["type"] == "steps" and fname in s:
                    s[fname] = _clean_steps(s[fname], fixes, f"{where}>{alias}.{fname}")
                elif f["type"] == "effect" and isinstance(s.get(fname), str):
                    s[fname] = s[fname].replace("minecraft:", "").strip().lower().replace(" ", "_")
                elif f["type"] == "int" and fname in s:
                    s[fname] = int(_num(s[fname], f.get("default", 1), f.get("min"), f.get("max")))
                elif f["type"] == "number" and fname in s:
                    s[fname] = _num(s[fname], f.get("default", 1), f.get("min"), f.get("max"))
            if alias == "effect" and "level" in s and s["level"] == 0:
                s["level"] = 1
        out.append(s)
    return _wrap_delays(out, fixes, where)


def _wrap_delays(steps: list, fixes: list, where: str) -> list:
    """AI มักเขียน delay แบบสคริปต์ ["ทำ A", "รอ 10 tick", "ทำ B"] (เจอในรอบทดสอบ: แก้ 3 รอบก็ไม่เข้าใจ)
    ความหมายชัดอยู่แล้ว → ห่อขั้นที่ตามหลังเข้าไปใน delay ให้ (ซ้อนกี่ชั้นก็ได้)"""
    for i, s in enumerate(steps):
        if s.get("do") == "delay" and not s.get("steps") and i + 1 < len(steps):
            rest = steps[i + 1:]
            fixes.append(f"{where}: ห่อ {len(rest)} ขั้นที่ตามหลังเข้าไปใน delay")
            s["steps"] = _wrap_delays(rest, fixes, where)
            return steps[: i + 1]
    return steps


ITEM_FIELDS = {"id", "name", "kind", "icon", "model", "texture", "hold", "slot", "damage", "durability", "stack", "glint",
               "skills", "menu", "animations", "hold_offset", "wardrobe", "protection", "lore",
               "low_hp_percent", "charge_min", "charge_full", "charge_animation", "charge_slow",
               *STEP_KEYS, *(f"{k}_cooldown" for k in STEP_KEYS)}
SKILL_FIELDS = {"id", "name", "thai", "color", "cooldown", "mana", "steps", "description"}
# ชื่อช่องที่ AI ใช้ผิด → ชื่อที่ถูก (เจอจริง: ornith เขียน on_hit_steps แล้วเอฟเฟกต์ติดไฟหายเงียบ ๆ)
ITEM_ALIAS = {"on_hit_steps": "on_hit", "onhit": "on_hit", "hit": "on_hit", "on_attack": "on_hit", "on_hit_actions": "on_hit",
              "use_steps": "use", "on_use": "use", "use_actions": "use", "on_use_steps": "use",
              "while_held_steps": "while_held", "held": "while_held", "passive": "while_held", "on_hold": "while_held",
              "while_worn_steps": "while_worn", "worn": "while_worn", "on_wear": "while_worn", "wear": "while_worn",
              "on_hit_cooldown_seconds": "on_hit_cooldown", "use_cooldown_seconds": "use_cooldown", "cooldown": "use_cooldown",
              "skill_ids": "skills", "skill_list": "skills", "stack_size": "stack", "max_stack": "stack",
              "icon_file": "icon", "model_file": "model", "texture_file": "texture", "display_name": "name",
              "menu_id": "menu", "hold_animations": "animations", "attack_damage": "damage", "armor_slot": "slot"}
SKILL_ALIAS = {"actions": "steps", "effects": "steps", "on_cast": "steps", "cast": "steps", "cooldown_seconds": "cooldown",
               "mana_cost": "mana", "cost": "mana", "name_th": "thai", "thai_name": "thai"}


def _apply_alias(d: dict, alias: dict, fixes: list, where: str) -> None:
    for wrong, right in alias.items():
        if wrong in d and (right not in d or d.get(right) in (None, [], "", 0)):
            if d[wrong] not in (None, [], ""):
                d[right] = d.pop(wrong)
                fixes.append(f"{where}: ช่อง '{wrong}' → '{right}'")
            else:
                d.pop(wrong)


def normalize(spec: dict, cfg: dict) -> tuple[dict, list[str]]:
    """เติมค่าเริ่มต้น + แก้ที่พลาดแบบชัด ๆ   คืน (สเปกใหม่, รายการที่แก้ให้)"""
    s = copy.deepcopy(spec or {})
    fixes: list[str] = []
    def looks_like_steps(v):
        return isinstance(v, list) and any(isinstance(x, dict) and "do" in x for x in v)

    for group, alias, allowed in (("items", ITEM_ALIAS, ITEM_FIELDS), ("skills", SKILL_ALIAS, SKILL_FIELDS)):
        for d in s.get(group) or []:
            if not isinstance(d, dict):
                continue
            _apply_alias(d, alias, fixes, str(d.get("id")))
            for k in [k for k in d if k not in allowed]:
                import json as _json
                if '"do"' not in _json.dumps(d[k], ensure_ascii=False):
                    # ช่องแปลกที่ไม่มีคำสั่งข้างใน (hold_by, damage_overrides …) ทิ้งเงียบ ๆ ไม่ต้องเสียรอบให้ AI แก้
                    d.pop(k)
                    if not re.search(r'["\\:,]', k):
                        fixes.append(f"{d.get('id')}: ทิ้งช่องที่ไม่รู้จัก '{k}'")
    s["namespace"] = slug(s.get("namespace") or cfg.get("namespace", "mb"))[:16] or "mb"
    s["pack_name"] = (s.get("pack_name") or "Generated Addon").strip()[:60]
    s.setdefault("summary", "")
    ids = set()
    items = []
    for it in s.get("items") or []:
        if not isinstance(it, dict):
            continue
        it = dict(it)
        raw_id = str(it.get("id") or it.get("name") or "item")
        iid = slug(raw_id.split(":")[-1])
        if iid != raw_id:
            fixes.append(f"id ไอเทม '{raw_id}' → '{iid}'")
        while iid in ids:
            iid += "_2"
        ids.add(iid)
        it["id"] = iid
        it["name"] = str(it.get("name") or iid)
        if it.get("wardrobe"):
            it["kind"] = "menu"
        kind = it.get("kind") if it.get("kind") in ITEM_KINDS else None
        if not kind:
            kind = "skill" if it.get("skills") else "wearable" if it.get("slot") else "menu" if it.get("menu") else "weapon" if it.get("damage") else "misc"
            fixes.append(f"{iid}: kind ไม่ชัด ตั้งเป็น {kind}")
        it["kind"] = kind
        if kind == "wearable":
            slot = str(it.get("slot") or "head").lower().replace("slot.armor.", "")
            it["slot"] = {"helmet": "head", "chestplate": "chest", "leggings": "legs", "boots": "feet", "body": "chest",
                          "hat": "head", "shoes": "feet", "shoe": "feet"}.get(slot, slot)
        it["stack"] = int(_num(it.get("stack", 1), 1, 1, 64))
        it["damage"] = _num(it.get("damage", 0), 0, 0, 200)
        it["durability"] = int(_num(it.get("durability", 0), 0, 0, 10000))
        it["hold"] = it.get("hold") if it.get("hold") in HOLDS else "auto"
        for key in STEP_KEYS:
            it[key] = _clean_steps(it.get(key), fixes, f"{iid}.{key}")
            ck = f"{key}_cooldown"
            if ck in it:
                it[ck] = _num(it[ck], TRIGGERS[key]["cooldown"] or 0, 0, 600)
        if it.get("low_hp"):
            it["low_hp_percent"] = _num(it.get("low_hp_percent", 30), 30, 1, 99)
        if it.get("charge"):
            it["charge_min"] = _num(it.get("charge_min", 0.2), 0.2, 0, 10)
            it["charge_full"] = _num(it.get("charge_full", 1.5), 1.5, 0.1, 20)
            it["charge_slow"] = _num(it.get("charge_slow", 0.5), 0.5, 0, 1)
            if it.get("charge_animation") not in CHARGE_ANIMS:
                it["charge_animation"] = "bow"
        it["skills"] = [slug(x) for x in (it.get("skills") or []) if isinstance(x, str)]
        if kind == "skill" and not it["skills"] and not it.get("wardrobe"):
            # "ไอเทมสกิล" ที่ไม่มีสกิล (ornith ทำซ้ำ 4 รอบ) → ชนิดที่ตรงกับสิ่งที่มันทำจริง
            kind = "menu" if it.get("menu") else "weapon" if it.get("damage") else "misc"
            it["kind"] = kind
            fixes.append(f"{iid}: kind=skill แต่ไม่มีสกิล → เปลี่ยนเป็น {kind}")
        for k in ("icon", "model", "texture", "menu", "slot"):
            v = it.get(k)
            if isinstance(v, dict):          # {"file": "x.png"} / {"id": "menu"} → ชื่อข้างใน
                v = next((x for x in v.values() if isinstance(x, str)), None)
            elif isinstance(v, list):
                v = next((x for x in v if isinstance(x, str)), None)
            if v is not None and not isinstance(v, str):
                v = None
            it[k] = None if v in ("", "none", "null") else v
        if not isinstance(it.get("animations"), dict):
            it["animations"] = {}
        it["animations"] = {k: v for k, v in it["animations"].items() if isinstance(v, str) and v}
        items.append(it)
    s["items"] = items

    sk_ids = set()
    skills = []
    for i, sk in enumerate(s.get("skills") or []):
        if not isinstance(sk, dict):
            continue
        sk = dict(sk)
        sid = slug(str(sk.get("id") or sk.get("name") or f"skill_{i + 1}"))
        while sid in sk_ids:
            sid += "_2"
        sk_ids.add(sid)
        sk["id"] = sid
        sk["name"] = str(sk.get("name") or sid)
        sk["color"] = sk.get("color") if sk.get("color") in COLORS else COLORS[i % 8]
        sk["cooldown"] = _num(sk.get("cooldown", 5), 5, 0, 600)
        sk["mana"] = _num(sk.get("mana", 0), 0, 0, 1000)
        sk["steps"] = _clean_steps(sk.get("steps"), fixes, f"สกิล {sid}")
        skills.append(sk)
    s["skills"] = skills

    menus = []
    for m in s.get("menus") or []:
        if not isinstance(m, dict):
            continue
        m = dict(m)
        m["id"] = slug(str(m.get("id") or "menu"))
        m["title"] = str(m.get("title") or m["id"])
        m["body"] = str(m.get("body") or "")
        m["buttons"] = [{"text": str(b.get("text") or "?"), "steps": _clean_steps(b.get("steps"), fixes, f"เมนู {m['id']}")}
                        for b in (m.get("buttons") or []) if isinstance(b, dict)]
        menus.append(m)
    s["menus"] = menus

    # ---- ทั้งแพ็ก: เหตุการณ์ (เข้าเกม / เกิดใหม่ / ทุก X วิ) + โบนัสใส่ครบเซ็ต ----
    evs = []
    for i, e in enumerate(s.get("events") or []):
        if not isinstance(e, dict):
            continue
        when = e.get("when") if e.get("when") in EVENT_WHEN else "join"
        ev = {"when": when, "steps": _clean_steps(e.get("steps"), fixes, f"เหตุการณ์ {i + 1}")}
        if when == "every":
            ev["seconds"] = _num(e.get("seconds", 10), 10, 1, 3600)
        evs.append(ev)
    sets = []
    for i, st in enumerate(s.get("sets") or []):
        if not isinstance(st, dict):
            continue
        members = [slug(x.split(":")[-1]) for x in (st.get("items") or []) if isinstance(x, str) and x]
        sets.append({"name": str(st.get("name") or f"เซ็ต {i + 1}"), "items": list(dict.fromkeys(members)),
                     "steps": _clean_steps(st.get("steps"), fixes, f"เซ็ต {i + 1}")})
    for key, val in (("events", evs), ("sets", sets)):
        if val:
            s[key] = val
        else:
            s.pop(key, None)

    s["research"] = [str(x) for x in (s.get("research") or []) if x][:3]
    s["not_supported"] = [str(x) for x in (s.get("not_supported") or []) if x][:10]

    # ---- ตู้เสื้อผ้า ----
    wd = s.get("wardrobe") if isinstance(s.get("wardrobe"), dict) else None
    cats = []
    for ci, c in enumerate((wd or {}).get("categories") or []):
        if not isinstance(c, dict):
            continue
        cid = slug(str(c.get("id") or c.get("name") or f"cat{ci + 1}"))[:12]
        while any(x["id"] == cid for x in cats):
            cid += "2"
        guess = "head" if re.search(r"hair|hat|head|ผม|หมวก|หัว|หู|ear", f"{cid} {c.get('name', '')}", re.I) else "body"
        attach = c.get("attach") if c.get("attach") in WARDROBE_ATTACH else guess
        def _s(v):
            return v if isinstance(v, str) and v else None
        opts = [{"name": str(o.get("name") or f"แบบ {i + 1}"), "model": _s(o.get("model")), "texture": _s(o.get("texture")),
                 "icon": _s(o.get("icon"))}
                for i, o in enumerate(c.get("options") or []) if isinstance(o, dict)]
        cats.append({"id": cid, "name": str(c.get("name") or cid), "attach": attach, "options": opts[:30]})
    if cats:
        s["wardrobe"] = {"title": str((wd or {}).get("title") or "ตู้เสื้อผ้า"), "categories": cats}
        if not any(it.get("wardrobe") for it in s["items"]):
            # ต้องมีไอเทมเปิดตู้ — ถ้า AI ลืมก็เติมให้
            host = next((it for it in s["items"] if it["kind"] == "menu" and not it.get("menu")), None)
            if host:
                host["wardrobe"] = True
            else:
                s["items"].append({"id": "wardrobe", "name": s["wardrobe"]["title"], "kind": "menu", "wardrobe": True,
                                   "icon": None, "model": None, "texture": None, "stack": 1, "damage": 0, "durability": 0,
                                   "hold": "none", **{k: [] for k in STEP_KEYS}, "skills": []})
                fixes.append("เพิ่มไอเทม 'wardrobe' สำหรับเปิดตู้เสื้อผ้าให้")
    else:
        s.pop("wardrobe", None)

    # "เปลี่ยนชุด" อ้างหมวดด้วยชื่อ/ไอดีเดิม → ไอดีหลังจัดแล้ว
    for _, steps, _ in step_lists(s):
        for st in iter_steps(steps):
            if st.get("do") == "wardrobe_set" and isinstance(st.get("category"), str):
                want = st["category"]
                cat = next((c for c in cats if want in (c["id"], c["name"]) or slug(want)[:12] == c["id"]), None)
                if cat and cat["id"] != want:
                    st["category"] = cat["id"]

    mana = s.get("mana") if isinstance(s.get("mana"), dict) else {}
    uses_mana = any(sk.get("mana", 0) > 0 for sk in skills) or any(
        st.get("do") == "mana" or (st.get("do") == "if" and st.get("check") == "mana_at_least")
        for _, steps, _ in step_lists(s) for st in iter_steps(steps))
    s["mana"] = {"enabled": bool(mana.get("enabled", uses_mana)) or uses_mana,
                 "max": _num(mana.get("max", 100), 100, 10, 10000), "regen": _num(mana.get("regen", 2), 2, 0, 100)}
    return s, fixes


def iter_steps(steps):
    """ทุกขั้นในรายการ รวมที่ซ้อนอยู่ข้างใน (on_hit / on_each / steps / else …)"""
    for st in steps or []:
        if isinstance(st, dict):
            yield st
            for v in st.values():
                if isinstance(v, list) and v and isinstance(v[0], dict):
                    yield from iter_steps(v)


def step_lists(s: dict):
    """ทุกรายการคำสั่งในสเปก → (ชื่อไว้แจ้ง error, รายการ, มีตัวที่โดนให้ใช้ไหม)"""
    for it in s.get("items") or []:
        for k in STEP_KEYS:
            yield f"item {it.get('id')}.{k}", it.get(k), TRIGGERS[k]["target"]
    for sk in s.get("skills") or []:
        yield f"skill {sk.get('id')}", sk.get("steps"), False
    for m in s.get("menus") or []:
        for bi, b in enumerate(m.get("buttons") or []):
            yield f"menu {m.get('id')}.button[{bi}]", b.get("steps"), False
    for i, e in enumerate(s.get("events") or []):
        yield f"event[{i}] {e.get('when')}", e.get("steps"), False
    for i, st in enumerate(s.get("sets") or []):
        yield f"set[{i}] {st.get('name')}", st.get("steps"), False


# ------------------------------------------------------------------ #
# ตรวจสเปก (ก่อนสร้างไฟล์) — ข้อความเป็นภาษาอังกฤษสั้น ๆ + ไทย เพราะจะส่งกลับให้ AI แก้ด้วย
# ------------------------------------------------------------------ #
def _suggest(value: str, pool: set, custom: set | None = None, n: int = 5) -> str:
    """ข้อความแนะนำชื่อที่ถูก — ตัวตรวจต้องบอกทางแก้ ไม่ใช่แค่บอกว่าผิด (บทเรียนจากโจทย์ emote)"""
    import difflib
    cands = difflib.get_close_matches(str(value), sorted(pool), n=n, cutoff=0.45)
    tail = str(value).replace(":", ".").split(".")[-1]
    cands += [p for p in sorted(pool) if tail and p.split(".")[-1].split(":")[-1] == tail and p not in cands][:3]
    parts = []
    if custom:
        parts.append("from uploaded files: " + ", ".join(sorted(custom)[:12]))
    if cands:
        parts.append("closest: " + ", ".join(cands[:6]))
    return (" — " + "; ".join(parts)) if parts else ""


def autocorrect(spec: dict, custom: dict, fixes: list) -> None:
    """ชื่อเสียง/พาร์ติเคิล/อนิเมชันที่ผิดนิดเดียว (มีตัวเดียวที่ใกล้) → แก้ให้เลย ไม่ต้องเสียรอบถาม AI"""
    pools = {
        "sound": knowledge.vanilla_sounds() | custom.get("sounds", set()),
        "particle": knowledge.vanilla_particles() | custom.get("particles", set()),
        "animation": knowledge.vanilla().get("animations", set()) | custom.get("animations", set()),
    }
    custom_pools = {"sound": custom.get("sounds", set()), "particle": custom.get("particles", set()),
                    "animation": custom.get("animations", set())}
    acts = knowledge.actions()["actions"]

    def fix_value(kind, v, where):
        if not isinstance(v, str) or v in pools[kind]:
            return v
        low = v.lower().strip()
        tail = re.split(r"[:./]", low.replace(".json", ""))[-1]
        # ชื่อท้ายตรงกับของที่ผู้ใช้อัปโหลดตัวเดียว (เช่น "emotes.animation.json:wave" → animation.gen.wave)
        hits = [c for c in custom_pools[kind] if re.split(r"[:.]", c.lower())[-1] == tail]
        if len(hits) != 1:
            hits = [c for c in pools[kind] if c.lower() == low or c.lower().endswith(":" + low) or c.lower() == "minecraft:" + low]
        if len(hits) == 1:
            fixes.append(f"{where}: '{v}' → '{hits[0]}'")
            return hits[0]
        return v

    def walk(steps, where):
        for s in steps or []:
            a = acts.get(s.get("do"))
            if not a:
                continue
            for fname, f in a["fields"].items():
                if f["type"] in pools and fname in s:
                    s[fname] = fix_value(f["type"], s[fname], f"{where}.{s['do']}")
                elif f["type"] == "steps":
                    walk(s.get(fname), where)

    for where, steps, _ in step_lists(spec):
        walk(steps, where)
    for it in spec.get("items", []):
        for k, v in list((it.get("animations") or {}).items()):
            it["animations"][k] = fix_value("animation", v, f"{it['id']}.animations")


def validate(spec: dict, files: list[dict], custom: dict) -> list[str]:
    """custom = {"sounds": set, "particles": set, "animations": set, "geometries": set, "files": set}"""
    errs: list[str] = []
    acts = knowledge.actions()
    A = acts["actions"]
    sounds = knowledge.vanilla_sounds() | custom.get("sounds", set())
    particles = knowledge.vanilla_particles() | custom.get("particles", set())
    animations = knowledge.vanilla().get("animations", set()) | custom.get("animations", set())
    entities = knowledge.vanilla_entities()
    blocks = knowledge.vanilla_blocks()
    effects = set(acts.get("effects", [])) | knowledge.vanilla().get("effects", set())
    commands = knowledge.commands()
    menus = {m["id"] for m in spec.get("menus", [])}
    skills = {s["id"] for s in spec.get("skills", [])}
    fnames = custom.get("files", set())
    game_items = knowledge.vanilla().get("items", set())
    pack_items = {f"{spec.get('namespace', 'mb')}:{it['id']}" for it in spec.get("items", [])}
    wd_cats = {c["id"]: c for c in (spec.get("wardrobe") or {}).get("categories", [])}

    def check_steps(steps, where, has_target):
        for i, st in enumerate(steps or []):
            w = f"{where}[{i}] {st.get('do')}"
            a = A.get(st.get("do"))
            if st.get("do") == "preset":
                from . import quick
                errs.append(f"{w}: unknown preset '{st.get('preset')}'. Available presets: {', '.join(quick.presets()['presets'])}")
                continue
            if not a:
                errs.append(f"{w}: unknown action '{st.get('do')}'. Allowed: {', '.join(A)}")
                continue
            for fname, f in a["fields"].items():
                v = st.get(fname)
                if v is None:
                    if f.get("required"):
                        errs.append(f"{w}: missing required field '{fname}'")
                    continue
                t = f["type"]
                # ชนิดข้อมูลผิด (AI ใส่ {…} หรือ […] ในช่องที่ต้องเป็นชื่อ) → แจ้ง error ไม่ใช่ให้ตัวตรวจพังเอง (เจอในรอบทดสอบ)
                if t in ("target", "point", "enum", "effect", "sound", "particle", "animation", "entity", "block", "menu",
                         "command", "text", "item", "wardrobe") and not isinstance(v, str):
                    errs.append(f"{w}: {fname} must be a text value (got {type(v).__name__}: {str(v)[:60]})")
                    continue
                if t in ("number", "int") and not isinstance(v, (int, float)):
                    errs.append(f"{w}: {fname} must be a number (got {str(v)[:40]})")
                    continue
                if t == "steps" and not isinstance(v, list):
                    errs.append(f"{w}: {fname} must be a list of steps")
                    continue
                if t == "target":
                    if v not in acts["targets"]:
                        errs.append(f"{w}: {fname}='{v}' invalid. Use one of {list(acts['targets'])}")
                    elif v == "target" and not has_target:
                        errs.append(f"{w}: target='target' only works inside on_hit/on_each (nothing was hit here). Use 'look' or 'enemies' instead")
                elif t == "point":
                    if v not in acts["points"]:
                        errs.append(f"{w}: {fname}='{v}' invalid. Use one of {list(acts['points'])}")
                    elif v in ("target",) and not has_target:
                        errs.append(f"{w}: {fname}='target' needs something that was hit; use 'look' here")
                elif t == "enum" and v not in f["enum"]:
                    errs.append(f"{w}: {fname}='{v}' must be one of {f['enum']}")
                elif t == "effect" and v not in effects:
                    errs.append(f"{w}: effect '{v}' does not exist" + _suggest(v, effects))
                elif t == "sound" and v not in sounds:
                    errs.append(f"{w}: sound '{v}' does not exist in game or pack" + _suggest(v, sounds, custom.get("sounds")))
                elif t == "particle" and v not in particles:
                    errs.append(f"{w}: particle '{v}' does not exist in game or pack" + _suggest(v, particles, custom.get("particles")))
                elif t == "animation" and v not in animations:
                    errs.append(f"{w}: animation '{v}' not found. Use the exact animation name (starts with 'animation.')"
                                + _suggest(v, animations, custom.get("animations")))
                elif t == "entity" and (not isinstance(v, str) or (v not in entities and ":" not in v)):
                    errs.append(f"{w}: entity '{v}' unknown (use minecraft:zombie style ids)" + _suggest(v, entities))
                elif t == "entity" and v not in entities and not v.startswith("minecraft:"):
                    pass
                elif t == "entity" and v not in entities:
                    errs.append(f"{w}: entity '{v}' does not exist in vanilla" + _suggest(v, entities))
                elif t == "block":
                    b = v if ":" in v else f"minecraft:{v}"
                    if b not in blocks:
                        errs.append(f"{w}: block '{v}' does not exist" + _suggest(b, blocks))
                elif t == "menu" and v not in menus:
                    errs.append(f"{w}: menu '{v}' is not defined in menus")
                elif t == "item":
                    if v not in pack_items and (v.startswith("minecraft:") or ":" not in v) and v not in game_items:
                        errs.append(f"{w}: item '{v}' does not exist" + _suggest(v, game_items | pack_items))
                elif t == "wardrobe":
                    if v not in wd_cats:
                        errs.append(f"{w}: wardrobe category '{v}' does not exist"
                                    + (f". Categories: {', '.join(wd_cats)}" if wd_cats else " (this pack has no wardrobe)"))
                    elif st.get("option", 1) > len(wd_cats[v]["options"]):
                        errs.append(f"{w}: option {st.get('option')} > {len(wd_cats[v]['options'])} options in '{v}'")
                elif t == "command":
                    head = str(v).lstrip("/").split(" ")[0].lower()
                    if head in ("op", "deop", "kick", "stop", "reload", "wsserver", "connect", "allowlist", "permission"):
                        errs.append(f"{w}: command '{head}' is not allowed")
                    elif commands and head not in commands:
                        errs.append(f"{w}: command '/{head}' does not exist in Bedrock")
                elif t == "steps":
                    inner_target = has_target or (st["do"] in ("projectile", "aoe", "beam") and fname in ("on_hit", "on_each"))
                    check_steps(v, f"{w}.{fname}", inner_target)
            if st["do"] in ("repeat",) and st.get("times", 1) * max(1, len(st.get("steps") or [])) > 400:
                errs.append(f"{w}: too many repetitions (times × steps > 400) — will lag the game")
            if st["do"] == "if":
                c = st.get("check")
                if c in ("hp_below", "hp_above", "counter_at_least", "mana_at_least") and st.get("value") is None:
                    errs.append(f"{w}: check '{c}' needs 'value'")
                if c == "has_effect" and not st.get("effect"):
                    errs.append(f"{w}: check 'has_effect' needs 'effect'")
                if c == "is_type" and not st.get("entity"):
                    errs.append(f"{w}: check 'is_type' needs 'entity'")
                if c == "counter_at_least" and not st.get("counter"):
                    errs.append(f"{w}: check 'counter_at_least' needs 'counter' (the counter name)")
                if st.get("who") == "target" and not has_target:
                    errs.append(f"{w}: who='target' only works where something was hit (on_hit / on_hurt / on_each)")

    if not spec.get("items"):
        errs.append("items is empty — an addon needs at least one item")
    import difflib
    for it in spec.get("items", []):
        w = f"item {it['id']}"
        for k, v in it.items():
            if k not in ITEM_FIELDS and v not in (None, [], "", {}, 0, False):
                near = difflib.get_close_matches(k, sorted(ITEM_FIELDS), n=2, cutoff=0.5)
                errs.append(f"{w}: unknown field '{k}' (it would be ignored){' — did you mean ' + ' / '.join(near) + '?' if near else ''} "
                            f"Allowed: {', '.join(sorted(ITEM_FIELDS))}")
        for key in ("icon", "model", "texture"):
            if it.get(key) and it[key] not in fnames:
                errs.append(f"{w}: {key} file '{it[key]}' was not uploaded. Uploaded files: {sorted(fnames) or 'none'}")
        if it.get("model") and not it.get("texture"):
            errs.append(f"{w}: has a model but no texture file")
        if it["kind"] == "wearable" and it.get("slot") not in SLOTS:
            errs.append(f"{w}: slot must be one of {SLOTS}")
        if it["kind"] == "skill" and not it.get("skills"):
            errs.append(f"{w}: kind=skill but no skills listed")
        for sid in it.get("skills", []):
            if sid not in skills:
                errs.append(f"{w}: skill '{sid}' is not defined in skills")
        if it.get("menu") and it["menu"] not in menus:
            errs.append(f"{w}: menu '{it['menu']}' not defined")
        if it["kind"] == "menu" and not it.get("menu") and not it.get("wardrobe"):
            errs.append(f"{w}: kind=menu needs 'menu'")
        if it.get("wardrobe") and not spec.get("wardrobe"):
            errs.append(f"{w}: opens the wardrobe but spec has no 'wardrobe' categories")
        for a_key, a_name in (it.get("animations") or {}).items():
            if a_name and a_name not in animations:
                errs.append(f"{w}: animations.{a_key} '{a_name}' not found in uploaded animation files"
                            + _suggest(a_name, animations, custom.get("animations")))
    for sk in spec.get("skills", []):
        for k, v in sk.items():
            if k not in SKILL_FIELDS and v not in (None, [], "", {}, 0, False):
                near = difflib.get_close_matches(k, sorted(SKILL_FIELDS), n=2, cutoff=0.5)
                errs.append(f"skill {sk['id']}: unknown field '{k}'{' — did you mean ' + ' / '.join(near) + '?' if near else ''} "
                            f"Allowed: {', '.join(sorted(SKILL_FIELDS))}")
        if not sk.get("steps"):
            errs.append(f"skill {sk['id']}: has no steps (does nothing)")
        if not any(sk["id"] in it.get("skills", []) for it in spec.get("items", [])):
            errs.append(f"skill {sk['id']}: no item uses it (add it to an item's skills)")
    for m in spec.get("menus", []):
        if not m.get("buttons"):
            errs.append(f"menu {m['id']}: no buttons")
    item_ids = {it["id"] for it in spec.get("items", [])}
    for i, e in enumerate(spec.get("events", [])):
        if not e.get("steps"):
            errs.append(f"event[{i}] {e.get('when')}: has no steps (does nothing)")
    for i, st in enumerate(spec.get("sets", [])):
        w = f"set[{i}] {st.get('name')}"
        if not st.get("items"):
            errs.append(f"{w}: pick which items make up the set")
        for m in st.get("items", []):
            if m not in item_ids:
                errs.append(f"{w}: item '{m}' is not in this pack. Items: {', '.join(sorted(item_ids))}")
        if not st.get("steps"):
            errs.append(f"{w}: has no steps (does nothing)")
    for where, steps, has_target in step_lists(spec):
        check_steps(steps, where, has_target)
    geo_files = {f["name"] for f in files if f.get("role") == "model"} if files else set()
    for c in (spec.get("wardrobe") or {}).get("categories", []):
        if not c["options"]:
            errs.append(f"wardrobe category {c['id']}: no options")
        for oi, o in enumerate(c["options"]):
            w = f"wardrobe {c['id']}.options[{oi}]"
            for key in ("model", "texture", "icon"):
                if o.get(key) and o[key] not in fnames:
                    errs.append(f"{w}: {key} file '{o[key]}' was not uploaded. Uploaded: {sorted(fnames) or 'none'}")
            if not o.get("model") or not o.get("texture"):
                errs.append(f"{w}: needs both model and texture files")
            elif geo_files and o["model"] not in geo_files:
                errs.append(f"{w}: '{o['model']}' is not a model file")
    return errs


def summary_th(spec: dict) -> str:
    """สรุปสเปกเป็นภาษาไทยให้คนอ่าน"""
    lines = [f"แพ็ก: {spec.get('pack_name')}  ({spec.get('summary', '')})"]
    kinds = {"weapon": "อาวุธ", "skill": "ไอเทมสกิล", "wearable": "ของสวมใส่", "menu": "ไอเทมเมนู", "tool": "เครื่องมือ", "misc": "ไอเทม"}
    for it in spec.get("items", []):
        bits = [kinds.get(it["kind"], it["kind"])]
        if it.get("damage"):
            bits.append(f"ดาเมจ {it['damage']}")
        if it.get("slot") and it["kind"] == "wearable":
            bits.append(f"ใส่ที่ {it['slot']}")
        if it.get("model"):
            bits.append(f"โมเดล {it['model']}")
        if it.get("skills"):
            bits.append(f"สกิล {len(it['skills'])} อัน")
        for k in STEP_KEYS:
            if it.get(k):
                th = TRIGGERS[k]["th"].split("…")[0].split(" (")[0]
                if k == "low_hp":
                    th = f"เลือดต่ำกว่า {it.get('low_hp_percent', 30)}%"
                bits.append(f"{th}: " + ", ".join(_flat(it[k])))
        lines.append(f"• {it['name']} ({it['id']}) — " + " · ".join(bits))
    for sk in spec.get("skills", []):
        lines.append(f"  ✦ สกิล {sk['name']}{' / ' + sk['thai'] if sk.get('thai') else ''}: คูลดาวน์ {sk['cooldown']} วิ"
                     + (f", มานา {sk['mana']}" if sk.get("mana") else "") + " → " + " → ".join(_flat(sk["steps"])))
    for m in spec.get("menus", []):
        lines.append(f"  ☰ เมนู {m['title']}: " + ", ".join(b["text"] for b in m["buttons"]))
    for c in (spec.get("wardrobe") or {}).get("categories", []):
        lines.append(f"  👗 ตู้เสื้อผ้า หมวด {c['name']} (ติดที่ {c['attach']}): " + ", ".join(o["name"] for o in c["options"]))
    for e in spec.get("events", []):
        when = f"ทุก {e.get('seconds', 10):g} วิ" if e["when"] == "every" else EVENT_WHEN.get(e["when"], e["when"])
        lines.append(f"  ⏱ {when} → " + " → ".join(_flat(e["steps"])))
    for st in spec.get("sets", []):
        lines.append(f"  🛡 เซ็ต {st['name']} (ใส่ครบ {', '.join(st['items'])}) → " + " → ".join(_flat(st["steps"])))
    return "\n".join(lines)


def _flat(steps, depth=0):
    out = []
    for s in steps or []:
        inner = [v for k, v in s.items() if isinstance(v, list) and v and isinstance(v[0], dict)]
        label = s["do"]
        if s["do"] == "damage":
            label += f" {s.get('amount')}"
        elif s["do"] == "effect":
            label += f" {s.get('effect')} {s.get('seconds', 5)}วิ"
        elif s["do"] == "repeat":      # เขียนเป็นวินาทีให้ชัด (ผู้ตรวจเคยคำนวณผิดว่า 5×20 tick = 5 tick)
            t, iv = s.get("times", 1), s.get("interval", 10)
            label += f" {t}ครั้ง ทุก{iv / 20:g}วิ รวม{t * iv / 20:g}วิ"
        elif s["do"] == "delay":
            label += f" รอ{s.get('ticks', 20) / 20:g}วิ"
        elif s["do"] == "cooldown":
            label += f" ทุก{s.get('seconds', 1):g}วิ"
        elif s["do"] == "sequence":
            label += f" ห่างขั้นละ{s.get('gap', 0.5):g}วิ"
        elif s["do"] == "if":
            label += f" {s.get('check')}" + (f" {s['value']:g}" if isinstance(s.get("value"), (int, float)) else "")
        elif s["do"] in ("counter", "mana", "give_item"):
            label += f" {s.get('name') or s.get('item') or ''} {s.get('value', s.get('amount', s.get('count', '')))}".rstrip()
        elif s["do"] in ("aoe", "damage", "heal") and s.get("radius"):
            label += f" รัศมี{s['radius']}"
        elif s["do"] == "projectile" and s.get("pierce"):
            label += " ทะลุ"
        if inner and depth < 2:
            label += "(" + ", ".join(x for lst in inner for x in _flat(lst, depth + 1)) + ")"
        out.append(label)
    return out
