# -*- coding: utf-8 -*-
"""ข้อความสั่งงาน AI สองตัว

ใช้ภาษาอังกฤษในคำสั่ง (โมเดลทำตามได้แม่นกว่า) แต่ให้ตอบชื่อ/คำอธิบายเป็นภาษาไทยได้
ทุกอย่างที่ AI เห็นมาจากของจริง: คำสั่งที่มีใน actions.json, เสียง/พาร์ติเคิลที่มีในเกม, ไฟล์ที่ผู้ใช้โยนมา
"""
from __future__ import annotations

import json

from . import knowledge

CATEGORY_HINT = {
    "weapon": "The user wants a WEAPON (sword/axe/spear...). Usually kind=weapon with damage, maybe on_hit effects, maybe skills.",
    "skill": "The user wants a SKILL/POWER item (magic book, skill doll, staff). kind=skill with 2-4 skills cycled by sneak+use. Usually uses mana.",
    "wearable": "The user wants something to WEAR (hat, shirt, shoes, wings, necklace). kind=wearable with slot; while_worn gives passive effects.",
    "menu": "The user wants an item that OPENS A MENU with buttons (emotes, heal, teleport...). kind=menu + menus.",
    "animation": "The user wants to LINK ANIMATIONS: play uploaded animation files from skills/menus (do=animation) or as hold animations of an item (item.animations).",
    "wardrobe": "The user wants a WARDROBE: fill spec.wardrobe.categories with options made from the uploaded model/texture/icon files, plus one item {kind: menu, wardrobe: true} that opens it.",
    "misc": "Build whatever the request describes.",
}

EXAMPLE = {
    "pack_name": "Frost Staff",
    "summary": "คทาน้ำแข็ง 2 สกิล ใช้มานา ตีแล้วศัตรูช้า",
    "items": [{"id": "frost_staff", "name": "§bคทาน้ำแข็ง", "kind": "skill", "icon": "staff.png",
               "skills": ["ice_shard", "blizzard"], "on_hit": [{"do": "preset", "preset": "slow", "seconds": 2}]}],
    "skills": [
        {"id": "ice_shard", "name": "Ice Shard", "thai": "เศษน้ำแข็ง", "color": "§b", "cooldown": 4, "mana": 20, "steps": [
            {"do": "preset", "preset": "ice_shot", "damage": 7}]},
        {"id": "blizzard", "name": "Blizzard", "thai": "พายุหิมะ", "color": "§f", "cooldown": 12, "mana": 40, "steps": [
            {"do": "sound", "id": "random.glass"},
            {"do": "repeat", "times": 6, "interval": 20, "steps": [
                {"do": "aoe", "center": "origin", "radius": 6, "on_each": [
                    {"do": "damage", "amount": 3, "cause": "freezing"},
                    {"do": "effect", "effect": "slowness", "target": "target", "seconds": 2, "level": 3}]},
                {"do": "particle", "id": "minecraft:snowflake_particle", "at": "origin", "pattern": "ring", "radius": 6}]}]},
    ],
    "menus": [],
    "mana": {"enabled": True, "max": 100, "regen": 3},
}


def action_reference() -> str:
    a = knowledge.actions()
    lines = ["ACTIONS (the only allowed values of \"do\"):"]
    for name, spec in a["actions"].items():
        fields = []
        for f, d in spec["fields"].items():
            t = d["type"]
            s = f
            if d.get("required"):
                s += "*"
            if t == "enum":
                s += "=" + "|".join(d["enum"])
            elif t in ("number", "int"):
                s += f"({d.get('min')}-{d.get('max')}" + (f", def {d['default']}" if "default" in d else "") + ")"
            elif t == "steps":
                s += "=[steps]"
            elif "default" in d:
                s += f"(def {d['default']})"
            fields.append(s)
        lines.append(f"- {name}: {', '.join(fields)}   # {spec['th']}")
    lines.append("TARGETS: " + ", ".join(f"{k} ({v})" for k, v in a["targets"].items()))
    lines.append("POINTS: " + ", ".join(f"{k} ({v})" for k, v in a["points"].items()))
    lines.append("Inside projectile.on_hit / aoe.on_each / beam.on_each / item.on_hit the hit entity is 'target' "
                 "(in item.on_hurt 'target' is whoever hurt the player). "
                 "Outside those, never use target='target' — use 'look' (entity in crosshair) or 'enemies' (all around center).")
    return "\n".join(lines)


def preset_reference() -> str:
    from . import quick
    P = quick.presets()["presets"]
    groups = {"on_hit": [], "while": [], "use": [], "other": []}
    for pid, p in P.items():
        params = ", ".join(f"{k}={d.get('default')}" for k, d in p["params"].items())
        line = f"- {pid}: {p['th']}" + (f" ({params})" if params else "")
        if "on_hit" in p["where"]:
            groups["on_hit"].append(line)
        elif "while_worn" in p["where"] or "while_held" in p["where"]:
            groups["while"].append(line)
        elif "use" in p["where"] or "skill" in p["where"]:
            groups["use"].append(line)
        else:       # ใช้ได้เฉพาะตัวเริ่มของมันเอง (on_hurt / on_jump / low_hp …)
            groups["other"].append(line + f"   ONLY in item.{' / item.'.join(p['where'])}")
    return ("PRESETS = ready-made correct abilities. PREFER THEM whenever one fits (much shorter, always valid):\n"
            '  {"do": "preset", "preset": "<id>", <param>: <value>, ...}   e.g. {"do": "preset", "preset": "fireball", "damage": 10, "sound": "mb.boom"}\n'
            "  Params you leave out use the default shown. You can mix presets with normal steps in the same list.\n"
            "For item.on_hit (the hit entity is the target):\n" + "\n".join(groups["on_hit"]) +
            "\nFor item.while_held / item.while_worn (repeat every second):\n" + "\n".join(groups["while"]) +
            "\nFor skills, item.use and menu buttons:\n" + "\n".join(groups["use"]) +
            ("\nOnly for their own trigger:\n" + "\n".join(groups["other"]) if groups["other"] else ""))


def planner_system(cfg: dict) -> str:
    effects = sorted(knowledge.vanilla().get("effects", set()) or set(knowledge.actions()["effects"]))
    return f"""You are the PLANNER of a Minecraft Bedrock add-on generator used by a Thai creator ("Moonveil Bunny").
You do NOT write Bedrock files. You write a SPEC as JSON. A deterministic builder turns the spec into a working add-on
(items, attachables, scripts for @minecraft/server 2.x). Your job: understand the request (often Thai) and design the spec.

SPEC FORMAT
{{
 "pack_name": str, "summary": "short Thai description of what you built",
 "items": [{{ "id": snake_case, "name": display name (Thai OK, § colors OK),
   "kind": "weapon|skill|wearable|menu|tool|misc",
   "icon": uploaded image file name or null, "model": uploaded .geo.json name or null, "texture": uploaded texture name or null,
   "slot": "head|chest|legs|feet|offhand" (wearable only), "damage": number (weapon), "durability": int, "glint": bool,
   "skills": [skill ids]  (kind=skill: use = cast selected skill, sneak+use = switch skill),
   "use": [steps], "use_cooldown": seconds   (single action when used, for items without skills),
   "on_hit": [steps], "on_hit_cooldown": seconds   (when a weapon hits an entity; the hit entity is 'target'),
   "while_held": [steps], "while_worn": [steps]   (run every 1 second — effects of ~2 seconds),
   "on_kill" / "on_hurt" / "on_jump" / "on_sneak": [steps] (+ "<name>_cooldown")   (while this item is held or worn:
       killed something / got hurt (the attacker is 'target') / pressed jump / pressed sneak),
   "low_hp": [steps], "low_hp_percent": 30   (health fell below that %), "charge": [steps], "charge_full": seconds
       (hold use then release; damage/heal scale with how long it was held),
   "menu": menu id (kind=menu),
   "animations": {{"third_person": name, "first_person": name}}  (only uploaded animation names, hold pose of a model item)
 }}],
 "skills": [{{"id", "name", "thai": Thai name, "color": "§e", "cooldown": seconds, "mana": cost, "steps": [steps]}}],
 "menus": [{{"id", "title", "body", "buttons": [{{"text", "steps": [steps]}}]}}],
 "mana": {{"enabled": bool, "max": number, "regen": per second}},
 "wardrobe": {{"title": str, "categories": [{{"id": snake_case, "name": Thai name, "attach": "head|body|rightArm|leftArm|rightLeg|leftLeg",
     "options": [{{"name": str, "model": uploaded .geo.json, "texture": uploaded texture, "icon": uploaded icon or null}}]}}]}}
   (WARDROBE = outfits/hair/accessories changed from a menu, worn on the body without armor slots. Add an item with
    "kind": "menu", "wardrobe": true to open it. Several options may share one model with different textures.),
 "events": [{{"when": "join|respawn|every", "seconds": N (every only), "steps": [steps]}}]   (pack-wide, for every player),
 "sets": [{{"name": str, "items": [item ids], "steps": [steps]}}]   (runs every second while ALL those items are held/worn),
 "not_supported": ["parts of the request that the actions below cannot do (be honest)"],
 "research": ["web search query"]  (ONLY if you truly need facts you don't have; usually empty)
}}
A step is {{"do": action, ...fields}}.

{preset_reference()}

{action_reference()}

EFFECTS: {", ".join(effects)}

RULES
1. Use ONLY actions/fields listed above. Use ONLY sounds/particles/animations from the lists given in the user message or uploaded files.
2. Use uploaded files by their exact file names. Never invent file names. Items without an icon file get icon=null.
3. Every skill must be listed in some item's "skills". kind=skill needs skills. kind=menu needs a menu.
4. Balance like a real addon: normal hit 4-12 damage, big ultimate 15-40; cooldowns 3-30 s; mana 10-100 of max 100-200.
5. Make skills feel good: add a sound and a particle to each skill; projectiles should have a trail particle.
6. Keep it to what was asked. One pack. ids in snake_case English. Names/summary/thai may be Thai.
7. NAMES: use the user's own words exactly (user says "รองเท้าแมว" → name "รองเท้าแมว", never invent other words
   into it). Copy Thai text character by character; do not add animals/colors/words the user did not write.
8. Use a PRESET whenever one matches what the user asked (fire on hit, speed while worn, fireball, heal, blink...).
   Write your own steps only for things no preset covers.
9. Output ONLY the JSON object.

EXAMPLE SPEC
{json.dumps(EXAMPLE, ensure_ascii=False)}
"""


def files_block(files: list[dict], custom: dict, ns: str) -> str:
    lines = []
    for f in files:
        if f.get("role") == "ignore":
            continue
        note = f" — user says: {f['note']}" if f.get("note") else ""
        lines.append(f"- {f['name']} [role: {f.get('role')}] {f.get('summary', '')}{note}")
    out = "UPLOADED FILES:\n" + ("\n".join(lines) if lines else "(none — use icon=null, model=null)")
    if custom.get("sounds"):
        out += "\nCUSTOM SOUNDS (from uploaded files): " + ", ".join(sorted(custom["sounds"]))
    if custom.get("particles"):
        out += "\nCUSTOM PARTICLES: " + ", ".join(sorted(custom["particles"]))
    if custom.get("animations"):
        out += "\nANIMATIONS (from uploaded files, usable in do=animation / item.animations): " + ", ".join(sorted(custom["animations"]))
    return out


def planner_user(request: str, category: str, files: list[dict], custom: dict, ns: str,
                 notes: list[tuple[str, str]] | None = None, current_spec: dict | None = None) -> str:
    parts = [f"CATEGORY: {category} — {CATEGORY_HINT.get(category, CATEGORY_HINT['misc'])}",
             files_block(files, custom, ns),
             "VANILLA SOUNDS you may use: " + ", ".join(knowledge.popular_vanilla_sounds()),
             "VANILLA PARTICLES you may use: " + ", ".join(knowledge.popular_vanilla_particles())]
    for name, text in notes or []:
        parts.append(f"RESEARCH NOTE ({name}):\n{text}")
    if current_spec:
        parts.append("CURRENT SPEC (modify it according to the request; keep everything the user did not ask to change):\n"
                     + json.dumps(current_spec, ensure_ascii=False))
        parts.append(f"CHANGE REQUEST (Thai): {request}")
    else:
        parts.append(f"REQUEST (Thai): {request}")
    parts.append("Reply with the complete spec JSON only.")
    return "\n\n".join(parts)


def fix_message(errors: list[str]) -> str:
    return ("The spec has these problems found by the validator. Fix ALL of them and reply with the complete corrected spec JSON only:\n- "
            + "\n- ".join(errors[:25]))


def review_message(problems: list[str], suggestions: list[str], keep: list[str] | None = None) -> str:
    msg = "The REVIEWER (a second AI) checked your spec against the request and found:\n- " + "\n- ".join(problems[:15])
    if suggestions:
        msg += "\nSuggestions:\n- " + "\n- ".join(suggestions[:8])
    if keep:
        # เจอในรอบทดสอบ: แก้ข้อที่ขาดแล้วทำข้อที่ถูกอยู่แล้วหาย (เช่น ใส่ pierce แล้วตาบอด/พิษหาย)
        msg += ("\nThese requirements are ALREADY CORRECT in your spec — keep every one of them exactly as they are:\n- "
                + "\n- ".join(keep[:20]))
    return msg + "\nFix what is correct (ignore anything that contradicts the RULES), then reply with the complete spec JSON only."


def reviewer_system() -> str:
    return f"""You are the REVIEWER in a two-AI team that builds Minecraft Bedrock add-ons. The PLANNER wrote a spec.
You check whether the spec really fulfils the user's (Thai) request. The builder/validator already checks syntax,
so focus on MEANING:
- Is every thing the user asked for present? (count items/skills, requested effects like fire/poison/heal/teleport, requested files used)
- Do the steps actually do what the names say? (e.g. "fireball" should be a projectile with fire/damage, a heal skill should heal)
- Are numbers sensible? (damage, cooldown, mana, radius). Is something useless (a skill that only plays a sound)?
- Are uploaded files used for the right purpose (icon/model/texture/sound/animation)?
- Anything impossible with the available actions should be in not_supported, not silently dropped.
- Item/skill NAMES must use the user's own words (e.g. the user wrote "รองเท้าแมว" but the name says "รองเท้าวัวแมว" → problem).
- If the request contains CHANGE REQUESTS, the latest change wins over the original request. Check that the change
  was applied AND that everything else from before is still there.
- HOW THE RUNTIME WORKS (do not "fix" these): while_held / while_worn steps re-run automatically EVERY 1 SECOND while
  the item is held/worn, so an effect of 2-3 seconds there is continuous and CORRECT (never ask for 600 s).
  kind=skill: use = cast the selected skill, sneak+use = switch skill. on_hit runs each time the weapon hits.
  Damage 2 = 1 heart. Each item is one thing — never ask for duplicate items.
  TIMING: 20 ticks = 1 second. repeat (times N, interval T) runs N times, one every T ticks → lasts N×T/20 seconds
  (times 5, interval 20 = 5 times, once per second, 5 seconds — CORRECT for "every second for 5 seconds").
  delay (ticks T) waits T/20 seconds. The SUMMARY already shows these in seconds.
  Uploaded files with role particle_texture are applied automatically to their particle, and sound files are
  registered automatically — the spec never references image files of particles, so never complain they are "unused".
- Every sound / particle / effect / animation / entity / block id in the spec was ALREADY verified against the real
  Bedrock 1.26 game files by a machine validator. Do NOT question whether they exist, do NOT call them "Java edition",
  and do NOT suggest other ids from memory (your memory of Bedrock ids is often wrong).
Do NOT complain about style otherwise. Do NOT ask for things the user did not request.
{action_reference()}
METHOD: first split the user's request into every separate requirement (each number, effect, file, count, name)
and for each one say whether the spec really contains it and where (e.g. "items[0].on_hit fire seconds=4").
Only count it present if you can point to the exact place in the spec. Then decide.
Reply JSON: {{"checklist": [{{"requirement": "...", "present": true/false, "where": "..."}}],
 "ok": true/false, "score": 0-10, "problems": ["concrete problem"], "suggestions": ["concrete fix"]}}.
ok=true only when every checklist item is present and there are no real problems."""


def reviewer_user(request: str, spec: dict, summary: str, files: list[dict], playtest: str = "") -> str:
    fl = ", ".join(f"{f['name']}({f.get('role')}{': ' + f['note'] if f.get('note') else ''})" for f in files if f.get("role") != "ignore")
    s = f"USER REQUEST (Thai): {request}\nUPLOADED FILES: {fl or 'none'}\n\nSPEC:\n{json.dumps(spec, ensure_ascii=False)}\n\nSUMMARY:\n{summary}"
    if playtest:
        s += f"\n\nSIMULATOR RESULT (what each skill really did when pressed): {playtest}"
    return s + "\n\nReview it. JSON only."


def research_queries_system() -> str:
    return ("You help research Minecraft Bedrock add-on development. Given a topic, output JSON "
            "{\"queries\": [2-3 short English web search queries]} aimed at official docs (learn.microsoft.com/minecraft/creator), "
            "wiki.bedrock.dev, or GitHub examples.")


def research_summary_system() -> str:
    return ("You summarize web pages for a Minecraft Bedrock add-on generator. Extract only concrete, reusable facts "
            "(exact identifiers, component names, JSON fields, script API names, command syntax, version notes). "
            "Write short bullet points in Thai with the technical names kept in English. Say which source each fact came from. "
            "If the pages do not answer the topic, say so. No filler.")
