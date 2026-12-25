# -*- coding: utf-8 -*-
"""
host_mode.py - แทรกตู้เสื้อผ้าเข้าแอดออนที่มีระบบผู้เล่นของตัวเองอยู่แล้ว (เช่น Epic Fight)
================================================================================
ปกติ build จะสร้าง player.entity.json / player.json ใหม่จากฐาน vanilla
แต่แอดออนอย่าง Epic Fight เขียนไฟล์ผู้เล่นเองทั้งระบบ (โมเดลตัวใหม่, state machine, ตัวแปร v.mb_*)
ถ้าไปทับ = ระบบเขาพัง  →  โหมดนี้จะ "แทรก" เฉพาะส่วนของตู้เสื้อผ้า:

  BP/entities/player.json         ลบ component group/event เก่าของตู้ (bunny:*) แล้วใส่ของเรา ที่เหลือคงเดิม
  BP/scripts/{cosmetics,wardrobe,menu_ui}.js   เขียนของเราทับ (สำรองของเดิมไว้ที่ _wardrobe_backup/)
  RP/entity/player.entity.json    เพิ่ม texture/geometry alias ของเรา + สลับ render controller ของตู้เสื้อผ้า
  RP/render_controllers/*.json    ทุกตัวที่ใช้ Array.skins จะถูกเปลี่ยนเป็นรายการสกินของเรา
                                  (ตัวคน steve / โมเดลตัวใหม่ / ทรงตัว ฯลฯ ของเขาได้สกินจากตู้เราหมด)
  RP/render_controllers/bunny_player.render_controllers.json   เฉพาะ overlay ของเรา (ไม่แตะ first/third person ของเขา)

และตอนเปิดครั้งแรก จะอ่านตู้เสื้อผ้าเดิมของเขา (cosmetics.js แบบ Clothes-Ex) มาใส่ wardrobe.json ให้
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from wardrobe_core import (
    KIND_OVERLAY, KIND_SKIN, PLAYER_SKIN, SLOT_IDS, jdump, read_geometry_ids, slugify,
    unique_slug,
)

TOOLS_DIR = Path(__file__).resolve().parent
TEMPLATE_ADDON = TOOLS_DIR.parent / "Clothes"          # แม่แบบสคริปต์/ไอเท็มของตู้เสื้อผ้า
BACKUP_DIR_NAME = "_wardrobe_backup"
SLOT_QUERY_RE = re.compile(r"\b(?:query|q)\.(variant|mark_variant|skin_id)\b")


# ── อ่าน json ที่มีคอมเมนต์ (แอดออนคนอื่นชอบใส่) ────────────────────────────

def load_json_tolerant(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r'(?m)^\s*//.*$', "", text)
    # คอมเมนต์ท้ายบรรทัด - ตัดเฉพาะที่ไม่ได้อยู่ในสตริง (ประมาณ: "//" ที่ไม่มี " ตามหลัง)
    text = re.sub(r'(?m)(?<=[,{\[\d"e])\s*//[^"\n]*$', "", text)
    text = re.sub(r",(\s*[}\]])", r"\1", text)
    return json.loads(text)


# ── ตรวจว่าเป็นแอดออนที่มีระบบผู้เล่นเอง ────────────────────────────────────

def detect_host(addon_dir):
    """คืน dict อธิบายเหตุผล ถ้าแอดออนนี้มี player.entity.json ที่ไม่ใช่ของ vanilla/ของเรา"""
    addon_dir = Path(addon_dir)
    ent = addon_dir / "RP" / "entity" / "player.entity.json"
    if not ent.exists():
        return None
    try:
        desc = load_json_tolerant(ent)["minecraft:client_entity"]["description"]
    except Exception:
        return None
    reasons = []
    geo = desc.get("geometry", {})
    if geo.get("default") not in (None, "geometry.humanoid.custom"):
        reasons.append(f"โมเดลตัวผู้เล่นเป็นของเขาเอง ({geo.get('default')})")
    animate = desc.get("scripts", {}).get("animate", [])
    custom_animate = [a for a in animate if a != "root"]
    if custom_animate:
        reasons.append(f"มี animation controller ของตัวเอง ({', '.join(str(a) if isinstance(a, str) else list(a)[0] for a in custom_animate[:3])})")
    ns_prefix = "controller.render.player."
    foreign_rc = []
    for rc in desc.get("render_controllers", []):
        key = list(rc)[0] if isinstance(rc, dict) else rc
        cond = list(rc.values())[0] if isinstance(rc, dict) else ""
        if key.startswith(ns_prefix):
            continue
        if SLOT_QUERY_RE.search(str(cond)) or key.startswith("controller.render.bunny."):
            continue      # ของตู้เสื้อผ้า (ของเราหรือของ Clothes-Ex เดิม)
        foreign_rc.append(key)
    if foreign_rc:
        reasons.append(f"มี render controller ของตัวเอง ({', '.join(foreign_rc[:3])})")
    if not reasons:
        return None
    scripts = addon_dir / "BP" / "scripts"
    has_old_wardrobe = (scripts / "cosmetics.js").exists()
    return {"reasons": reasons, "entity": str(ent), "has_old_wardrobe": has_old_wardrobe}


# ── นำเข้าตู้เสื้อผ้าเดิม (cosmetics.js แบบ Clothes-Ex) ───────────────────────

def _js_categories(js_text):
    """ดึง CATEGORIES ออกจาก cosmetics.js (ไฟล์ที่ build.py รุ่นเก่าสร้าง + ที่คนแก้มือ)"""
    text = re.sub(r"/\*.*?\*/", "", js_text, flags=re.S)
    text = re.sub(r"(?m)^\s*//.*$", "", text)
    text = re.sub(r"(?m)\s+//[^\"\n]*$", "", text)
    m = re.search(r"CATEGORIES\s*=\s*\[", text)
    if not m:
        return []
    start = m.end() - 1
    depth, i = 0, start
    while i < len(text):
        c = text[i]
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                break
        i += 1
    body = text[start:i + 1]
    body = re.sub(r"([{,]\s*)([A-Za-z_]\w*)\s*:", r'\1"\2":', body)
    body = re.sub(r",(\s*[}\]])", r"\1", body)
    return json.loads(body)


def _resolve_slot(cat):
    ep = str(cat.get("eventPrefix", ""))
    if "clothe" in ep or cat.get("id") == "clothes":
        return "variant", None
    if "head" in ep:
        return "mark_variant", None
    if cat.get("bit"):
        return "skin_id", int(cat["bit"])
    if cat.get("slot") in SLOT_IDS:
        return cat["slot"], None
    return None, None


def _bit_pattern(bit):
    """เงื่อนไขที่ Clothes-Ex/Epic Fight ใช้เช็กบิตของ skin_id"""
    if bit == 1:
        return [re.compile(r"math\.mod\(\s*(?:query|q)\.skin_id\s*,\s*2\s*\)"),
                re.compile(r"(?:query|q)\.skin_id\s*(?:>\s*0|==\s*1)")]
    return [re.compile(r"math\.floor\(\s*(?:query|q)\.skin_id\s*/\s*%d\s*\)" % bit)]


def _find_entity_rc(desc, slot, bit):
    """หา render controller ในไฟล์ entity ที่รับผิดชอบหมวดนี้ (ตามเงื่อนไข query)"""
    for rc in desc.get("render_controllers", []):
        if not isinstance(rc, dict):
            continue
        key, cond = list(rc.items())[0]
        if key.startswith("controller.render.player."):
            continue
        cond = str(cond)
        if slot == "skin_id" and bit:
            if any(p.search(cond) for p in _bit_pattern(bit)):
                return key
        elif f"query.{slot}" in cond or f"q.{slot}" in cond:
            if slot == "skin_id" and "math.floor" in cond:
                continue
            return key
    return None


def _load_all_rcs(rp_dir):
    out = {}
    for f in sorted((rp_dir / "render_controllers").glob("*.json")):
        try:
            for name, rc in load_json_tolerant(f).get("render_controllers", {}).items():
                out[name] = (rc, f)
        except Exception:
            pass
    return out


def _geo_files(rp_dir):
    """geometry id -> ไฟล์ (relative ต่อ RP)"""
    out = {}
    for f in (rp_dir / "models").rglob("*.json"):
        try:
            for gid in read_geometry_ids(f):
                out.setdefault(gid, f.relative_to(rp_dir).as_posix())
        except Exception:
            pass
    return out


def _strip(ref, prefix):
    ref = str(ref).strip()
    return ref[len(prefix):] if ref.lower().startswith(prefix.lower()) else ref


def import_host_wardrobe(addon_dir, w):
    """อ่านตู้เสื้อผ้าเดิมของแอดออน (cosmetics.js + render controller) มาใส่ wardrobe.json"""
    addon_dir = Path(addon_dir)
    rp, bp = addon_dir / "RP", addon_dir / "BP"
    cos = bp / "scripts" / "cosmetics.js"
    summary = {"categories": 0, "options": 0, "warnings": []}
    if not cos.exists():
        return summary
    try:
        cats = _js_categories(cos.read_text(encoding="utf-8-sig"))
    except Exception as err:
        summary["warnings"].append(f"อ่าน cosmetics.js เดิมไม่ได้: {err}")
        return summary
    if not cats:
        return summary

    desc = load_json_tolerant(rp / "entity" / "player.entity.json")["minecraft:client_entity"]["description"]
    tex_map = desc.get("textures", {})
    geo_map = desc.get("geometry", {})
    rcs = _load_all_rcs(rp)
    geo_files = _geo_files(rp)

    def tex_of(ref):
        alias = _strip(ref, "Texture.")
        return tex_map.get(alias, alias if "/" in alias else "")

    def geo_of(ref):
        alias = _strip(ref, "Geometry.")
        return geo_map.get(alias, alias if alias.startswith("geometry.") else "")

    new_cats = []
    for cat in cats:
        slot, bit = _resolve_slot(cat)
        if slot is None:
            summary["warnings"].append(f"หมวด {cat.get('id')} ไม่รู้ว่าใช้ช่องไหน - ข้าม")
            continue
        options = [o for o in cat.get("options", []) if int(o.get("value", 0)) != 0]
        none = next((o for o in cat.get("options", []) if int(o.get("value", 0)) == 0), {})
        kind = KIND_SKIN if slot == "variant" and not cat.get("bit") and (
            "clothe" in str(cat.get("eventPrefix", "")) or cat.get("id") == "clothes") else KIND_OVERLAY
        entry = {
            "id": cat.get("id") or slugify(cat.get("name", ""), "cat"),
            "name": cat.get("name", cat.get("id", "")),
            "kind": kind,
            "slot": slot,
            "icon": cat.get("icon", ""),
            "none_name": none.get("name", "§4§lไม่ใส่ (None)"),
            "none_icon": none.get("icon", "textures/ui/bunny/none"),
            "options": [],
        }

        if kind == KIND_SKIN:
            fp = rcs.get("controller.render.player.first_person") or rcs.get("controller.render.player.third_person")
            skins = []
            if fp:
                skins = (fp[0].get("arrays", {}).get("textures", {}) or {}).get("Array.skins", [])
            for i, o in enumerate(options, start=1):
                tex = tex_of(skins[i]) if i < len(skins) else ""
                if not tex:
                    summary["warnings"].append(f"ชุด {o.get('name')}: หา texture ไม่เจอ - ข้าม")
                    continue
                entry["options"].append({"id": unique_slug(slugify(o.get("name", ""), "outfit"),
                                                            {x["id"] for x in entry["options"]}),
                                         "name": o.get("name", ""), "texture": tex, "model": None,
                                         "icon": o.get("icon", "")})
        else:
            rc_name = _find_entity_rc(desc, slot, bit)
            rc = rcs.get(rc_name, (None, None))[0] if rc_name else None
            if rc is None:
                summary["warnings"].append(f"หมวด {entry['id']}: หา render controller เดิมไม่เจอ - ข้าม")
                continue
            arrays = rc.get("arrays", {})
            geo_expr = str(rc.get("geometry", ""))
            tex_expr = str((rc.get("textures") or [""])[0])
            geo_list = None
            m = re.match(r"Array\.(\w+)\[", geo_expr)
            if m:
                geo_list = arrays.get("geometries", {}).get(f"Array.{m.group(1)}")
            tex_list, outfit = None, False
            m = re.match(r"Array\.(\w+)\[", tex_expr)
            if m:
                if m.group(1) == "skins":
                    outfit = True
                else:
                    tex_list = arrays.get("textures", {}).get(f"Array.{m.group(1)}")
            for i, o in enumerate(options, start=1):
                geo = geo_of(geo_list[i] if geo_list and i < len(geo_list) else geo_expr)
                if outfit:
                    tex = "@outfit"
                elif tex_list and i < len(tex_list):
                    tex = tex_of(tex_list[i])
                else:
                    tex = tex_of(tex_expr) if tex_expr.lower().startswith("texture.") else ""
                if not geo:
                    summary["warnings"].append(f"{o.get('name')}: หาโมเดลไม่เจอ - ข้าม")
                    continue
                if tex == "" :
                    tex = PLAYER_SKIN
                gfile = geo_files.get(geo)
                if not gfile:
                    summary["warnings"].append(f"{o.get('name')}: ไม่มีไฟล์ของ {geo} ใน RP/models - ข้าม")
                    continue
                w.register_model(geo, gfile, [tex] if tex not in (PLAYER_SKIN, "@outfit") else None)
                entry["options"].append({"id": unique_slug(slugify(o.get("name", ""), entry["id"]),
                                                            {x["id"] for x in entry["options"]} | w.option_ids()),
                                         "name": o.get("name", ""), "texture": tex, "model": geo,
                                         "icon": o.get("icon", "")})
        if bit:
            entry["_bit"] = bit
        new_cats.append(entry)

    # หมวดที่ใช้บิตของ skin_id ต้องเรียงตามบิต (bit 1 = stride 1, bit 2 = stride 2 ...)
    new_cats.sort(key=lambda c: (SLOT_IDS.index(c["slot"]), c.pop("_bit", 0)))
    ids = set()
    for c in new_cats:
        c["id"] = unique_slug(c["id"], ids)
        ids.add(c["id"])
    w.data["categories"] = new_cats
    summary["categories"] = len(new_cats)
    summary["options"] = sum(len(c["options"]) for c in new_cats)
    return summary


# ── build แบบแทรก ────────────────────────────────────────────────────────────

def build_host(builder, res):
    """ทำแทน Builder.build() เมื่อแอดออนเป็น host (ดู docstring ด้านบน)"""
    from wardrobe_core import SLOT_COMPONENT
    w = builder.w
    ns = builder.ns
    bp, rp = builder.paths.bp, builder.paths.rp
    warn = res.warnings.append

    # 1) BP/entities/player.json - เปลี่ยนเฉพาะ group/event ของตู้
    path = bp / "entities" / "player.json"
    data = load_json_tolerant(path) if path.exists() else {"format_version": "1.26.30",
                                                            "minecraft:entity": {"description": {"identifier": "minecraft:player"}}}
    ent = data["minecraft:entity"]
    groups = {k: v for k, v in ent.get("component_groups", {}).items() if not k.startswith(f"{ns}:")}
    events = {k: v for k, v in ent.get("events", {}).items() if not k.startswith(f"{ns}:")}
    for slot in w.used_slots():
        total = w.slot_total(slot)
        names = [f"{ns}:{slot}_{i}" for i in range(total)]
        for i, name in enumerate(names):
            groups[name] = {SLOT_COMPONENT[slot]: {"value": i}}
        for i, name in enumerate(names):
            ev = {"add": {"component_groups": [name]}}
            others = [n for n in names if n != name]
            if others:
                ev["remove"] = {"component_groups": others}
            events[name] = ev
    ent["component_groups"] = groups
    ent["events"] = events
    jdump(path, data)
    res.written.append("BP/entities/player.json  (แทรกเฉพาะ group/event ของตู้)")

    # 2) สคริปต์ + ไอเท็ม
    builder._build_cosmetics_js(res)
    scripts = bp / "scripts"
    backup = scripts / BACKUP_DIR_NAME
    for name in ("wardrobe.js", "menu_ui.js"):
        # (25 ก.ย.) รุ่นมีระบบล็อกชุดเฉพาะคน (tools/templates/standalone) ก่อน ไม่มีค่อยใช้ของแม่แบบ Clothes
        src = TOOLS_DIR / "templates" / "standalone" / name
        if not src.exists():
            src = TEMPLATE_ADDON / "BP" / "scripts" / name
        dst = scripts / name
        if not src.exists():
            warn(f"ไม่มีแม่แบบ {name} ใน {TEMPLATE_ADDON}")
            continue
        if dst.exists() and dst.read_text(encoding="utf-8", errors="ignore") != src.read_text(encoding="utf-8"):
            backup.mkdir(exist_ok=True)
            if not (backup / name).exists():
                shutil.copy2(dst, backup / name)
        shutil.copy2(src, dst)
        res.written.append(f"BP/scripts/{name}  (ของเดิมสำรองไว้ที่ scripts/{BACKUP_DIR_NAME}/)")
    main_js = scripts / "main.js"
    if main_js.exists():
        text = main_js.read_text(encoding="utf-8", errors="ignore")
        if "menu_ui" not in text:
            main_js.write_text('import "./menu_ui";\n' + text, encoding="utf-8")
            res.written.append("BP/scripts/main.js  (เพิ่ม import menu_ui)")
    else:
        main_js.write_text('import "./menu_ui";\n', encoding="utf-8")
        res.written.append("BP/scripts/main.js")
    item = bp / "items" / "cosmetic_menu.json"
    if not item.exists() and (TEMPLATE_ADDON / "BP/items/cosmetic_menu.json").exists():
        item.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(TEMPLATE_ADDON / "BP/items/cosmetic_menu.json", item)
        res.written.append("BP/items/cosmetic_menu.json")

    # 3) RP/entity/player.entity.json - เพิ่ม alias + สลับ render controller ของตู้
    ent_path = rp / "entity" / "player.entity.json"
    edata = load_json_tolerant(ent_path)
    desc = edata["minecraft:client_entity"]["description"]
    desc.setdefault("textures", {})
    desc.setdefault("geometry", {})
    for tex, alias in builder.texture_aliases().items():
        if tex in (PLAYER_SKIN, "@outfit"):
            continue
        desc["textures"][alias] = tex
    for geo, alias in builder.geometry_aliases().items():
        desc["geometry"][alias] = geo
    kept = []
    for rc in desc.get("render_controllers", []):
        key = list(rc)[0] if isinstance(rc, dict) else rc
        cond = str(list(rc.values())[0]) if isinstance(rc, dict) else ""
        if key.startswith("controller.render.player."):
            kept.append(rc)
            continue
        if key.startswith(f"controller.render.{ns}.") or SLOT_QUERY_RE.search(cond):
            continue          # ของตู้เสื้อผ้า (เก่า/ของเรา) - จะใส่ใหม่
        kept.append(rc)
    ours = []
    for cat in w.categories:
        if cat["kind"] != KIND_OVERLAY or not cat["options"]:
            continue
        ours.append({builder.overlay_controller_name(cat):
                     "!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && "
                     f"{builder.decode_expr(cat)} > 0"})
    insert_at = next((i for i, rc in enumerate(kept) if isinstance(rc, dict) and "controller.render.player.map" in rc), len(kept))
    desc["render_controllers"] = kept[:insert_at] + ours + kept[insert_at:]
    desc["enable_attachables"] = True
    jdump(ent_path, edata)
    res.written.append("RP/entity/player.entity.json  (แทรก alias + render controller ของตู้)")

    # 4) render controller: overlay ของเรา + patch Array.skins ของเขา
    overlay, skins, skin_index = builder.overlay_controllers()
    jdump(rp / "render_controllers" / "bunny_player.render_controllers.json",
          {"format_version": "1.8.0", "render_controllers": overlay})
    res.written.append("RP/render_controllers/bunny_player.render_controllers.json")
    patched = 0
    for f in sorted((rp / "render_controllers").glob("*.json")):
        if f.name == "bunny_player.render_controllers.json":
            continue
        try:
            rdata = load_json_tolerant(f)
        except Exception as err:
            warn(f"อ่าน {f.name} ไม่ได้ ({err}) - ข้าม")
            continue
        changed = False
        for name, rc in rdata.get("render_controllers", {}).items():
            arrays = rc.get("arrays", {}).get("textures", {})
            if "Array.skins" in arrays:
                rc["arrays"]["textures"]["Array.skins"] = list(skins)
                changed = True
            texs = rc.get("textures")
            if isinstance(texs, list):
                new = [skin_index if "Array.skins[" in str(t) else t for t in texs]
                if new != texs:
                    rc["textures"] = new
                    changed = True
        if changed:
            jdump(f, rdata)
            patched += 1
            res.written.append(f"RP/render_controllers/{f.name}  (สลับรายการสกินเป็นของตู้เรา)")
    if patched == 0 and any(c["kind"] == KIND_SKIN and c["options"] for c in w.categories):
        warn("ไม่เจอ render controller ของเขาที่ใช้ Array.skins - ชุดแบบเปลี่ยนลายทั้งตัวจะไม่โชว์ "
             "(ต้องให้ controller ตัวคนของเขาใช้ Array.skins[...] ก่อน)")

    # 5) ของประกอบเล็ก ๆ
    for rel in ("RP/textures/ui/bunny/none.png", "RP/textures/items/wardrobe.png"):
        src, dst = TEMPLATE_ADDON / rel, builder.paths.root / rel
        if not dst.exists() and src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            res.written.append(rel)
    itex = rp / "textures" / "item_texture.json"
    try:
        itd = load_json_tolerant(itex) if itex.exists() else {"resource_pack_name": "vanilla", "texture_name": "atlas.items", "texture_data": {}}
        if "bunny_wardrobe" not in itd.setdefault("texture_data", {}):
            itd["texture_data"]["bunny_wardrobe"] = {"textures": "textures/items/wardrobe"}
            jdump(itex, itd)
            res.written.append("RP/textures/item_texture.json  (เพิ่มไอคอนไอเท็มตู้)")
    except Exception as err:
        warn(f"แก้ item_texture.json ไม่ได้: {err}")
    lang = rp / "texts" / "en_US.lang"
    line = f"item.{ns}:cosmetic_menu.name={_strip_mc(w.data.get('menu_title', 'Wardrobe'))}"
    if lang.exists():
        txt = lang.read_text(encoding="utf-8", errors="ignore")
        if f"item.{ns}:cosmetic_menu.name" not in txt:
            lang.write_text(txt.rstrip("\n") + "\n" + line + "\n", encoding="utf-8")
            res.written.append("RP/texts/en_US.lang  (เพิ่มชื่อไอเท็ม)")
    else:
        lang.parent.mkdir(parents=True, exist_ok=True)
        lang.write_text(line + "\n", encoding="utf-8")
        res.written.append("RP/texts/en_US.lang")
    warn("โหมดแทรก (host): ไฟล์ json ที่ถูกแก้จะเสียคอมเมนต์ที่เคยมี (เกมไม่สนใจคอมเมนต์อยู่แล้ว)")
    return res


def _strip_mc(text):
    return re.sub(r"§.", "", str(text or ""))
