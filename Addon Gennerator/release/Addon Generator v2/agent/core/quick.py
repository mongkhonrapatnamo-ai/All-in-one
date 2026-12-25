# -*- coding: utf-8 -*-
"""โหมดสร้างเร็ว — ไม่ใช้ AI เลย (เสร็จในไม่กี่วินาที)

  auto_draft(project)   โยนไฟล์มา → จับคู่ โมเดล + เท็กซ์เจอร์ + ไอคอน + ท่าถือ เป็นไอเทมให้เอง
                        (เดาชนิดจากโครงโมเดล: ของถือ = อาวุธ, หัว/ตัว/เท้า = ของสวมใส่, ทั้งตัว = ตู้เสื้อผ้า)
  compile_quick(q)      แบบฟอร์ม (ชื่อ ดาเมจ ความสามารถสำเร็จรูป) → สเปก → ใช้ตัวสร้าง/ตัวตรวจเดียวกับโหมด AI

ส่วนที่ต้องคิดจริง ๆ (สกิลแปลก ๆ ที่ไม่มีในสำเร็จรูป) ค่อยให้ AI ช่วยทีหลังได้
"""
from __future__ import annotations

import copy
import json
import re
from functools import lru_cache
from pathlib import Path

from .assets import slug
from .config import AGENT

SUFFIXES = ("_texture", "_tex", "-texture", "_icon", "-icon", "icon_", "items_", "_item", "_model", "_geo", "_skin",
            "_attachable", "attachables_", "entity_", "item_", "_hold", ".hold")


@lru_cache(maxsize=1)
def presets() -> dict:
    return json.loads((AGENT / "runtime" / "presets.json").read_text(encoding="utf-8"))


def _key(name: str) -> str:
    """ชื่อกลุ่มของไฟล์: mysword.geo.json / mysword_icon.png / items_mysword.png → mysword"""
    s = name.lower()
    for ext in (".geo.json", ".animation.json", ".particle.json", ".entity.json", ".json", ".png", ".tga", ".jpg", ".ogg", ".wav"):
        if s.endswith(ext):
            s = s[: -len(ext)]
            break
    for suf in SUFFIXES:
        s = s.replace(suf, "")
    return re.sub(r"[^a-z0-9ก-๙]+", "_", s).strip("_") or s


def _pretty(key: str) -> str:
    return " ".join(w.capitalize() for w in key.split("_") if w) or key


def _match(key: str, candidates: list[dict], used: set) -> dict | None:
    """หาไฟล์ที่ชื่อกลุ่มตรงกัน ก่อน แล้วค่อยหาที่ชื่อขึ้นต้นเหมือนกัน"""
    free = [c for c in candidates if c["name"] not in used]
    for c in free:
        if _key(c["name"]) == key:
            return c
    for c in free:
        k = _key(c["name"])
        if k.startswith(key) or key.startswith(k):
            return c
    return None


def auto_draft(files: list[dict], project_name: str, category: str) -> dict:
    """คืนแบบฟอร์มเริ่มต้น (ผู้ใช้แก้ต่อในหน้าเว็บได้)"""
    models = [f for f in files if f.get("role") == "model"]
    textures = [f for f in files if f.get("role") == "texture"]
    icons = [f for f in files if f.get("role") == "icon"]
    anims = [f for f in files if f.get("role") == "animation"]
    used: set = set()
    items, wardrobe_opts = [], {}

    for m in models:
        key = _key(m["name"])
        geo = ((m.get("info") or {}).get("geometries") or [{}])[0]
        tex = _match(key, textures, used)
        if not tex:   # ไม่มีชื่อตรง → เอาเท็กซ์เจอร์ที่ยังไม่ถูกใช้ ที่สัดส่วนตรงกับโมเดล
            want = (geo.get("texture_width", 64), geo.get("texture_height", 64))
            for t in textures:
                size = (t.get("info") or {}).get("size")
                if t["name"] not in used and size and want[1] and abs(size[0] / size[1] - want[0] / want[1]) < 0.01:
                    tex = t
                    break
        if not tex and len(textures) == 1 and len(models) == 1:
            tex = textures[0]
        icon = _match(key, icons, used)
        for f in (tex, icon):
            if f:
                used.add(f["name"])
        used.add(m["name"])
        attach = geo.get("attach_guess", "hand_or_unknown")
        if category == "wardrobe" or attach == "full_body":
            cat_id = "hair" if attach == "head" else "outfit"
            wardrobe_opts.setdefault(cat_id, []).append({"name": _pretty(key), "model": m["name"],
                                                         "texture": tex["name"] if tex else "", "icon": icon["name"] if icon else None})
            continue
        item = {"name": _pretty(key), "icon": icon["name"] if icon else None, "model": m["name"],
                "texture": tex["name"] if tex else None, "abilities": [], "skills": [], "buttons": []}
        if attach in ("head", "chest", "feet_or_legs") or category == "wearable":
            item.update(kind="wearable", slot={"head": "head", "chest": "chest", "feet_or_legs": "feet"}.get(attach, "head"))
        else:
            item.update(kind="weapon" if category in ("weapon", "misc", "animation") else
                        "skill" if category == "skill" else "misc", damage=7)
        # ท่าถือ: ไฟล์อนิเมชันกลุ่มเดียวกัน ที่มีชื่อ first/third person
        for a in anims:
            if _key(a["name"]) != key and not _key(a["name"]).startswith(key):
                continue
            names = [x["name"] for x in (a.get("info") or {}).get("animations", [])]
            third = next((n for n in names if "third" in n), None) or next((n for n in names if "hold" in n and "first" not in n), None)
            first = next((n for n in names if "first" in n), None)
            item["animations"] = {k: v for k, v in (("third_person", third), ("first_person", first)) if v}
            used.add(a["name"])
        items.append(item)

    # ไอคอนที่เหลือ (ไม่มีโมเดล) → ไอเทมรูปแบน
    for ic in icons:
        if ic["name"] in used:
            continue
        kind = {"skill": "skill", "menu": "menu", "animation": "menu", "wearable": "wearable", "weapon": "weapon"}.get(category, "misc")
        item = {"name": _pretty(_key(ic["name"])), "kind": kind, "icon": ic["name"], "model": None, "texture": None,
                "abilities": [], "skills": [], "buttons": []}
        if kind == "weapon":
            item["damage"] = 7
        if kind == "wearable":
            item["slot"] = "head"
        items.append(item)
        used.add(ic["name"])

    # อนิเมชันท่าทางที่เหลือ → ไม้เมนูเล่นท่า
    emotes = [(x["name"], a["name"]) for a in anims if a["name"] not in used
              for x in (a.get("info") or {}).get("animations", []) if x.get("player_bones")]
    if emotes:
        items.append({"name": "ไม้ท่าทาง", "kind": "menu", "icon": None, "model": None, "texture": None, "abilities": [], "skills": [],
                      "buttons": [{"text": n.split(".")[-1], "preset": "emote", "params": {"name": n}} for n, _ in emotes[:12]]})

    # หมวดสกิลแต่ไม่มีไฟล์เลย → ตั้งต้นให้ 1 ชิ้น
    if not items and category in ("skill", "weapon", "wearable", "menu", "misc", "animation"):
        base = {"skill": ("หนังสือเวท", "skill"), "weapon": ("ดาบ", "weapon"), "wearable": ("หมวก", "wearable"),
                "menu": ("ไม้เมนู", "menu"), "animation": ("ไม้ท่าทาง", "menu")}.get(category, ("ไอเทม", "misc"))
        items.append({"name": base[0], "kind": base[1], "icon": None, "model": None, "texture": None, "damage": 7 if base[1] == "weapon" else 0,
                      "slot": "head" if base[1] == "wearable" else None, "abilities": [], "skills": [], "buttons": []})
    for it in items:
        if it["kind"] == "skill" and not it["skills"]:
            it["skills"] = [{"name": "ลูกไฟ", "preset": "fireball", "params": {}, "cooldown": 4, "mana": 0}]
        if it["kind"] == "menu" and not it["buttons"]:
            it["buttons"] = [{"text": "ฮีล", "preset": "heal", "params": {}}]

    q = {"pack_name": project_name, "items": items, "mana": {"enabled": False, "max": 100, "regen": 2}}
    if wardrobe_opts:
        q["wardrobe"] = {"title": "ตู้เสื้อผ้า", "categories": [
            {"id": cid, "name": {"hair": "ทรงผม", "outfit": "ชุด"}.get(cid, cid), "options": opts} for cid, opts in wardrobe_opts.items()]}
        if not any(i.get("kind") == "menu" for i in items):
            items.append({"name": "ตู้เสื้อผ้า", "kind": "menu", "wardrobe": True, "icon": None, "model": None, "texture": None,
                          "abilities": [], "skills": [], "buttons": []})
    return q


# ------------------------------------------------------------------ #
def expand(preset_id: str, params: dict | None) -> list[dict]:
    """ความสามารถสำเร็จรูป + ค่าที่ผู้ใช้ตั้ง → steps"""
    p = presets()["presets"].get(preset_id)
    if not p:
        raise ValueError(f"ไม่รู้จักความสามารถ '{preset_id}'")
    vals = {k: d.get("default") for k, d in p["params"].items()}
    for k, v in (params or {}).items():
        if k in vals and v not in (None, ""):
            d = p["params"][k]
            if d["type"] in ("number", "int"):
                try:
                    v = float(v)
                    v = max(d.get("min", v), min(d.get("max", v), v))
                    v = int(round(v)) if d["type"] == "int" or v == int(v) else round(v, 2)
                except (TypeError, ValueError):
                    continue
            vals[k] = v

    def sub(x):
        if isinstance(x, str) and x.startswith("$") and x[1:] in vals:
            return vals[x[1:]]
        if isinstance(x, list):
            return [sub(i) for i in x]
        if isinstance(x, dict):
            return {k: sub(v) for k, v in x.items()}
        return x
    return sub(copy.deepcopy(p["steps"]))


CUSTOM = "__custom"      # ความสามารถที่ต่อเองจากตัวต่อพลัง (ไม่ใช่สำเร็จรูป)


def _strip_ui(x):
    """ตัดค่าที่หน้าเว็บใช้เอง (_ขึ้นต้น เช่น _open) + ขั้นที่ยังไม่ได้เลือกคำสั่ง ออกก่อนส่งไปตัวตรวจ"""
    if isinstance(x, list):
        return [_strip_ui(i) for i in x if not (isinstance(i, dict) and not i.get("do"))]
    if isinstance(x, dict):
        return {k: _strip_ui(v) for k, v in x.items() if not str(k).startswith("_") and v not in (None, "")}
    return x


def power_steps(p: dict) -> list[dict]:
    """หนึ่งความสามารถในแบบฟอร์ม (สำเร็จรูป + ค่าที่ปรับ หรือ ต่อเอง) → steps"""
    if p.get("preset") == CUSTOM or (not p.get("preset") and p.get("steps")):
        return _strip_ui(copy.deepcopy(p.get("steps") or []))
    if p.get("preset"):
        return expand(p["preset"], p.get("params"))
    return []


def _power_name(p: dict, fallback: str) -> str:
    pre = presets()["presets"].get(p.get("preset") or "")
    return pre["th"] if pre else fallback


def compile_quick(q: dict, namespace: str = "mb", ref: dict | None = None) -> dict:
    """แบบฟอร์ม → สเปก (หน้าตาเดียวกับที่ AI เขียน ใช้ตัวสร้าง/ตัวตรวจชุดเดียวกัน)
    ref (ถ้าส่งมา) ได้แผนที่ ลำดับในแบบฟอร์ม → id ในสเปก ไว้ให้หน้าเว็บจับคู่ผลทดลองกลับไปที่แถวของมัน"""
    from .spec import TRIGGERS
    ref = ref if ref is not None else {}
    ref.update(items=[], skills={}, buttons={}, events={}, sets={})
    spec = {"pack_name": (q.get("pack_name") or "Addon").strip(), "summary": "สร้างจากแบบฟอร์ม (ไม่ใช้ AI)",
            "namespace": namespace, "items": [], "skills": [], "menus": [], "not_supported": []}
    ids = set()
    for n, it in enumerate(q.get("items") or [], 1):
        raw_id = it.get("id") or it.get("name") or ""
        # ชื่อไทยล้วน → เอาชื่อไฟล์โมเดล/ไอคอนมาเป็น id (mysword.geo.json → mysword) ไม่งั้น item_ลำดับ
        if not re.search(r"[A-Za-z]", str(raw_id)):
            src = it.get("model") or it.get("icon") or ""
            raw_id = _key(src) if re.search(r"[A-Za-z]", src) else ""
        iid = slug(raw_id) if raw_id else f"item_{n}"
        while iid in ids:
            iid += "_2"
        ids.add(iid)
        ref["items"].append(iid)
        kind = it.get("kind") or "misc"
        out = {"id": iid, "name": it.get("name") or iid, "kind": kind, "icon": it.get("icon") or None,
               "model": it.get("model") or None, "texture": it.get("texture") or None,
               "damage": float(it.get("damage") or 0), **{k: [] for k in TRIGGERS}, "skills": []}
        if kind == "wearable":
            out["slot"] = it.get("slot") or "head"
        if it.get("animations"):
            out["animations"] = {k: v for k, v in it["animations"].items() if v}
        if it.get("glint"):
            out["glint"] = True
        if it.get("durability"):
            out["durability"] = int(it["durability"])
        for ab in it.get("abilities") or []:
            where = ab.get("where")
            steps = power_steps(ab) if where in TRIGGERS else []
            if not steps:
                continue
            if where in ("while_held", "while_worn"):
                every = float(ab.get("every") or 1)
                if every > 1:        # ทำทุก X วิ แทนทุก 1 วิ
                    steps = [{"do": "cooldown", "seconds": every, "steps": steps}]
            out[where] += steps
            default_cd = TRIGGERS[where]["cooldown"]
            if default_cd is not None:
                cd = ab.get("cooldown")
                cd = float(default_cd if cd in (None, "") else cd)
                out[f"{where}_cooldown"] = max(cd, out.get(f"{where}_cooldown", 0))
            if where == "low_hp":
                out["low_hp_percent"] = float(ab.get("percent") or 30)
            if where == "charge":
                out["charge_full"] = float(ab.get("charge_full") or 1.5)
                out["charge_min"] = float(ab.get("charge_min") if ab.get("charge_min") not in (None, "") else 0.2)
                out["charge_animation"] = ab.get("anim") or "bow"
                out["charge_slow"] = float(ab.get("slow") if ab.get("slow") not in (None, "") else 0.5)
        if kind == "skill":
            for sn, sk in enumerate(it.get("skills") or [], 1):
                steps = power_steps(sk)
                if not steps:
                    continue
                sid = f"{iid}_s{sn}"
                ref["skills"][f"{n - 1}.{sn - 1}"] = sid
                spec["skills"].append({"id": sid, "name": sk.get("name") or _power_name(sk, f"สกิล {sn}"),
                                       "cooldown": float(sk.get("cooldown") or 5), "mana": float(sk.get("mana") or 0),
                                       "steps": steps})
                out["skills"].append(sid)
        if kind == "menu":
            if it.get("wardrobe"):
                out["wardrobe"] = True
            elif it.get("buttons"):
                mid = f"{iid}_menu"
                buttons = []
                for bn, b in enumerate(it["buttons"]):
                    steps = power_steps(b)
                    if not steps:
                        continue
                    ref["buttons"][f"{n - 1}.{bn}"] = f"{mid}#{len(buttons)}"
                    buttons.append({"text": b.get("text") or _power_name(b, f"ปุ่ม {bn + 1}"), "steps": steps})
                spec["menus"].append({"id": mid, "title": out["name"], "body": "", "buttons": buttons})
                out["menu"] = mid
        spec["items"].append(out)

    # ---- ทั้งแพ็ก ----
    events = []
    for ei, e in enumerate(q.get("events") or []):
        steps = power_steps(e)
        if steps:
            ref["events"][str(ei)] = len(events)
            events.append({"when": e.get("when") or "join", "seconds": float(e.get("seconds") or 10), "steps": steps})
    if events:
        spec["events"] = events
    sets = []
    for si, s in enumerate(q.get("sets") or []):
        steps = power_steps(s)
        members = [ref["items"][i] for i in (s.get("items") or []) if isinstance(i, int) and 0 <= i < len(ref["items"])]
        every = float(s.get("every") or 1)
        if steps and every > 1:
            steps = [{"do": "cooldown", "seconds": every, "steps": steps}]
        if steps or members:
            ref["sets"][str(si)] = len(sets)
            sets.append({"name": s.get("name") or f"เซ็ต {len(sets) + 1}", "items": members, "steps": steps})
    if sets:
        spec["sets"] = sets

    mana = q.get("mana") or {}
    uses_mana = any(s["mana"] > 0 for s in spec["skills"])
    spec["mana"] = {"enabled": bool(mana.get("enabled")) or uses_mana, "max": mana.get("max", 100), "regen": mana.get("regen", 2)}
    if (q.get("wardrobe") or {}).get("categories"):
        spec["wardrobe"] = q["wardrobe"]
    return spec
