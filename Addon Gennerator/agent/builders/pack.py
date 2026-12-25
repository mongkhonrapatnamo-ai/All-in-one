# -*- coding: utf-8 -*-
"""ตัวสร้างแพ็ก — แปลงสเปก + ไฟล์ที่ผู้ใช้โยนมา เป็น BP/RP ที่ถูกกฎทุกไฟล์

ไม่มี AI ในไฟล์นี้เลย: สเปกเดิม + ไฟล์เดิม = ผลลัพธ์เดิมทุกครั้ง
รูปแบบไฟล์ยึดตามของที่ใช้งานได้จริงในเกมของผู้ใช้ (EpicFight-Wardrobe / งานใน Project moon)
"""
from __future__ import annotations

import copy
import json
import shutil
import zipfile
from pathlib import Path

from core import jsonc
from core.assets import PLAYER_BONES, slug
from core.config import RUNTIME, TEMPLATES
from core.spec import STEP_KEYS, TRIGGERS

GROUPS = {"weapon": "minecraft:itemGroup.name.sword", "tool": "minecraft:itemGroup.name.pickaxe"}
SLOT_GROUP = {"head": "minecraft:itemGroup.name.helmet", "chest": "minecraft:itemGroup.name.chestplate",
              "legs": "minecraft:itemGroup.name.leggings", "feet": "minecraft:itemGroup.name.boots"}
SLOT_ID = {"head": "slot.armor.head", "chest": "slot.armor.chest", "legs": "slot.armor.legs",
           "feet": "slot.armor.feet", "offhand": "slot.weapon.offhand"}
SLOT_LAYER = {"head": "helmet", "chest": "chest", "legs": "leg", "feet": "boot"}
SLOT_BONE = {"head": ("head", [0, 24, 0]), "chest": ("body", [0, 24, 0]), "legs": ("body", [0, 12, 0]),
             "feet": ("rightLeg", [-1.9, 12, 0])}


class BuildError(RuntimeError):
    pass


def _w(path: Path, obj) -> None:
    jsonc.dump(obj, path)


def _placeholder_icon(path: Path, text: str, color=(120, 90, 200)) -> None:
    """ไม่มีไอคอน → ทำรูป 16x16 ให้ก่อน จะได้ไม่เป็นช่องว่าง/ม่วงดำ"""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([1, 1, 14, 14], radius=3, fill=tuple(color) + (255,), outline=(255, 255, 255, 255))
    d.text((5, 2), (text or "?")[:1].upper(), fill=(255, 255, 255, 255))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def _pack_icon(dst: Path, src_icon: Path | None, name: str) -> None:
    from PIL import Image, ImageDraw
    if src_icon and src_icon.is_file():
        with Image.open(src_icon) as im:
            im = im.convert("RGBA")
            if max(im.size) < 128:
                im = im.resize((128, 128), Image.NEAREST)
            im.save(dst)
        return
    im = Image.new("RGBA", (128, 128), (40, 30, 70, 255))
    d = ImageDraw.Draw(im)
    for i in range(128):
        d.line([(0, i), (128, i)], fill=(40 + i // 3, 30 + i // 5, 90 + i // 2, 255))
    d.text((10, 54), name[:16], fill=(255, 255, 255, 255))
    im.save(dst)


def _geo_docs(data) -> list[tuple[str, dict]]:
    """[(identifier, geometry dict)] รองรับทั้งแบบใหม่ (minecraft:geometry) และแบบเก่า"""
    if isinstance(data, dict) and isinstance(data.get("minecraft:geometry"), list):
        return [((g.get("description") or {}).get("identifier"), g) for g in data["minecraft:geometry"]]
    out = []
    for k, v in (data or {}).items():
        if isinstance(k, str) and k.startswith("geometry.") and isinstance(v, dict):
            out.append((k.split(":")[0], v))
    return out


def _to_new_format(gid: str, g: dict) -> dict:
    """แปลง geometry แบบเก่า (1.8/1.10) → 1.12 ขึ้นไป จะได้ใส่ binding ได้"""
    if "description" in g:
        return copy.deepcopy(g)
    ng = {"description": {"identifier": gid, "texture_width": g.get("texturewidth", 64),
                          "texture_height": g.get("textureheight", 64)}, "bones": copy.deepcopy(g.get("bones", []))}
    for k in ("visible_bounds_width", "visible_bounds_height", "visible_bounds_offset"):
        if k in g:
            ng["description"][k] = g[k]
    return ng


def prepare_geometry(src: Path, new_id: str, item: dict, warnings: list) -> dict:
    data = jsonc.load(src)
    docs = _geo_docs(data)
    if not docs:
        raise BuildError(f"{src.name} ไม่มี geometry ข้างใน")
    gid, g = docs[0]
    g = _to_new_format(gid, g)
    g["description"]["identifier"] = new_id
    adapt_skeleton(g, warnings, item["id"])
    bones = g.get("bones") or []
    names = {b.get("name") for b in bones}
    roots = [b for b in bones if not b.get("parent")]
    rigged = bool(names & PLAYER_BONES)
    kind = item["kind"]
    if kind == "wearable" and item.get("slot") != "offhand":
        if not rigged:
            bone, pivot = SLOT_BONE.get(item.get("slot"), ("body", [0, 24, 0]))
            wrapper = {"name": bone, "pivot": pivot}
            for r in roots:
                r["parent"] = bone
            g["bones"] = [wrapper] + bones
            warnings.append(f"{item['id']}: โมเดลไม่มี bone ของตัวผู้เล่น — ผูกไว้กับ '{bone}' ให้แล้ว ตำแหน่งอาจต้องขยับใน Blockbench")
    elif not rigged:
        # ของถือ: ให้ติดมือด้วย binding แบบที่ Blockbench ส่งออก attachable
        for r in roots:
            r["binding"] = "q.item_slot_to_bone_name(c.item_slot)"
        warnings.append(f"{item['id']}: ผูกโมเดลเข้ามือด้วย binding แล้ว — ถ้าตำแหน่ง/มุมถือไม่พอดี ตั้งค่า hold_offset ในสเปก")
    return {"format_version": "1.16.0", "minecraft:geometry": [g]}, g["description"]


def _hold_animation(ns: str, iid: str, geo_desc_bones: list[str], offset: dict) -> dict:
    anims = {}
    for view in ("third_person", "first_person"):
        o = offset.get(view) or offset
        if not o:
            continue
        bones = {}
        for b in geo_desc_bones:
            entry = {}
            if o.get("position"):
                entry["position"] = o["position"]
            if o.get("rotation"):
                entry["rotation"] = o["rotation"]
            if o.get("scale") not in (None, 1):
                entry["scale"] = o["scale"]
            if entry:
                bones[b] = entry
        if bones:
            anims[f"animation.{ns}_{iid}.hold_{view}"] = {"loop": True, "bones": bones}
    return {"format_version": "1.8.0", "animations": anims}


ATTACH_PIVOT = {"head": [0, 24, 0], "body": [0, 24, 0], "rightArm": [-5, 22, 0], "leftArm": [5, 22, 0],
                "rightLeg": [-1.9, 12, 0], "leftLeg": [1.9, 12, 0]}

# โครง Epic Fight (P*) → โครงผู้เล่น vanilla: เปลี่ยนชื่อ "ท่อนแรก" ให้เป็นชื่อ vanilla
# ท่อนลูก (PRightArm2 ฯลฯ) ติดตามพ่อไปเอง → ท่าของ vanilla ขยับโมเดลได้ทั้งตัว
EF_TO_VANILLA = {"PRoot": "root", "PWaist": "waist", "PBody1": "body", "PHead": "head",
                 "PRightArm1": "rightArm", "PLeftArm1": "leftArm", "PRightLeg1": "rightLeg", "PLeftLeg1": "leftLeg"}


def adapt_skeleton(g: dict, warnings: list, label: str) -> bool:
    """โมเดลที่ทำบนโครง Epic Fight → เปลี่ยนชื่อ bone ให้ตามท่าผู้เล่นปกติได้ คืน True ถ้าแปลง"""
    bones = g.get("bones") or []
    names = {b.get("name") for b in bones}
    if names & PLAYER_BONES or not ({"PRoot", "PHead", "PBody1"} & names):
        return False
    for b in bones:
        if b.get("name") in EF_TO_VANILLA:
            b["name"] = EF_TO_VANILLA[b["name"]]
        if b.get("parent") in EF_TO_VANILLA:
            b["parent"] = EF_TO_VANILLA[b["parent"]]
    warnings.append(f"{label}: โมเดลใช้โครง Epic Fight (P*) — แปลงชื่อ bone เป็นโครงผู้เล่นปกติให้แล้ว (ท่าเดิน/ท่าถือของเกมจะขยับได้)")
    return True


def build_wardrobe(spec: dict, bp: Path, rp: Path, src, note, warnings: list) -> dict:
    """ตู้เสื้อผ้า: property ของผู้เล่น + render controller ต่อหมวด (หลักเดียวกับ Auto Clothes)

    เปลี่ยนไฟล์ player (BP player.json + RP player.entity.json) จากแม่แบบทางการของ Mojang
    → ถ้าใช้คู่กับแอดออนอื่นที่แก้ player ด้วย ตัวที่อยู่บนสุดจะชนะ (ต้องรวมไฟล์)
    """
    ns = spec["namespace"]
    wd = spec["wardrobe"]
    player = jsonc.load(TEMPLATES / "vanilla" / "player.json")
    client = jsonc.load(TEMPLATES / "vanilla" / "player.entity.json")
    desc = player["minecraft:entity"]["description"]
    props = desc.setdefault("properties", {})
    cdesc = client["minecraft:client_entity"]["description"]
    geos, texs = cdesc.setdefault("geometry", {}), cdesc.setdefault("textures", {})
    rcs = cdesc.setdefault("render_controllers", [])
    geos["wd_empty"] = f"geometry.{ns}_wd_empty"
    _w(rp / "models" / "entity" / f"{ns}_wd_empty.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [
        {"description": {"identifier": f"geometry.{ns}_wd_empty", "texture_width": 16, "texture_height": 16},
         "bones": [{"name": "wd_empty", "pivot": [0, 0, 0]}]}]})
    rc_file = {"format_version": "1.8.0", "render_controllers": {}}
    runtime_cats = []
    for c in wd["categories"]:
        prop = f"{ns}:wd_{c['id']}"
        props[prop] = {"type": "int", "range": [0, max(1, len(c["options"]))], "default": 0, "client_sync": True}
        geo_arr, tex_arr, opts = ["Geometry.wd_empty"], ["Texture.default"], []
        for i, o in enumerate(c["options"], 1):
            key = f"wd_{c['id']}_{i}"
            gsrc, tsrc = src(o.get("model")), src(o.get("texture"))
            if not gsrc or not tsrc:
                warnings.append(f"ตู้เสื้อผ้า {c['id']}#{i}: ไม่มีไฟล์โมเดล/เท็กซ์เจอร์ ข้าม")
                continue
            data = jsonc.load(gsrc)
            docs = _geo_docs(data)
            if not docs:
                warnings.append(f"ตู้เสื้อผ้า {o['name']}: {gsrc.name} ไม่มี geometry")
                continue
            gid, g = docs[0]
            g = _to_new_format(gid, g)
            g["description"]["identifier"] = f"geometry.{ns}_{key}"
            adapt_skeleton(g, warnings, f"ตู้เสื้อผ้า {o['name']}")
            bones = g.get("bones") or []
            if not ({b.get("name") for b in bones} & PLAYER_BONES):
                att = c.get("attach", "body")
                for r in bones:
                    if not r.get("parent"):
                        r["parent"] = att
                g["bones"] = [{"name": att, "pivot": ATTACH_PIVOT.get(att, [0, 24, 0])}] + bones
                warnings.append(f"ตู้เสื้อผ้า {o['name']}: โมเดลไม่มี bone ของตัวผู้เล่น — ผูกกับ '{att}' ให้ (ตำแหน่งอาจต้องปรับ)")
            gp = rp / "models" / "entity" / f"{ns}_{key}.geo.json"
            _w(gp, {"format_version": "1.16.0", "minecraft:geometry": [g]})
            note(gp)
            tp = rp / "textures" / ns / "wd" / f"{key}.png"
            tp.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(tsrc, tp)
            note(tp)
            icon = None
            isrc = src(o.get("icon"))
            if isrc:
                ip = rp / "textures" / ns / "wd" / f"{key}_icon.png"
                shutil.copyfile(isrc, ip)
                note(ip)
                icon = f"textures/{ns}/wd/{key}_icon"
            geos[key] = f"geometry.{ns}_{key}"
            texs[key] = f"textures/{ns}/wd/{key}"
            geo_arr.append(f"Geometry.{key}")
            tex_arr.append(f"Texture.{key}")
            opts.append({"name": o["name"], "icon": icon})
        rc = f"controller.render.{ns}_wd_{c['id']}"
        q = f"q.property('{prop}')"
        rc_file["render_controllers"][rc] = {
            "arrays": {"geometries": {f"Array.{c['id']}_geo": geo_arr}, "textures": {f"Array.{c['id']}_tex": tex_arr}},
            "geometry": f"Array.{c['id']}_geo[{q}]",
            "materials": [{"*": "Material.default"}],
            "textures": [f"Array.{c['id']}_tex[{q}]"],
        }
        rcs.append({rc: f"!variable.is_first_person && !variable.map_face_icon && {q} > 0"})
        runtime_cats.append({"id": c["id"], "name": c["name"], "prop": prop, "options": opts})
    p = bp / "entities" / "player.json"
    _w(p, player)
    note(p)
    p = rp / "entity" / "player.entity.json"
    _w(p, client)
    note(p)
    p = rp / "render_controllers" / f"{ns}_wardrobe.render_controllers.json"
    _w(p, rc_file)
    note(p)
    warnings.append("ตู้เสื้อผ้าแก้ไฟล์ player — ถ้าเปิดคู่กับแอดออนอื่นที่แก้ player ด้วย (เช่น Epic Fight) ตัวที่อยู่บนสุดจะชนะ ต้องรวมไฟล์กันก่อน")
    return {"title": wd.get("title", "ตู้เสื้อผ้า"), "categories": runtime_cats}


def build(spec: dict, files: list[dict], out_dir: Path, meta: dict, cfg: dict, log=None) -> dict:
    """คืน {"bp", "rp", "warnings", "files": [...ที่เขียน], "custom": {...ของที่แพ็กประกาศ}}"""
    ns = spec["namespace"]
    out_dir = Path(out_dir)
    bp, rp = out_dir / "BP", out_dir / "RP"
    for d in (bp, rp):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    by_name = {f["name"]: f for f in files if f.get("role") != "ignore"}
    warnings: list[str] = []
    written: list[str] = []

    def note(p: Path):
        written.append(p.relative_to(out_dir).as_posix())
        if log:
            log.file(f"เขียน {p.relative_to(out_dir).as_posix()}")

    def src(name) -> Path | None:
        f = by_name.get(name)
        return Path(f["path"]) if f and Path(f["path"]).is_file() else None

    # ---------------- เสียง ----------------
    sound_defs = {}
    custom_sounds = set()
    for f in files:
        if f.get("role") != "sound":
            continue
        stem = slug(Path(f["name"]).stem)
        dst = rp / "sounds" / ns / (stem + Path(f["name"]).suffix.lower())
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f["path"], dst)
        sid = f"{ns}.{stem}"
        sound_defs[sid] = {"category": "player", "sounds": [{"name": f"sounds/{ns}/{stem}", "volume": 1.0}]}
        custom_sounds.add(sid)
        note(dst)
    if sound_defs:
        p = rp / "sounds" / "sound_definitions.json"
        _w(p, {"format_version": "1.20.20", "sound_definitions": sound_defs})
        note(p)

    # ---------------- พาร์ติเคิล ----------------
    ptex = {}
    for f in files:
        if f.get("role") == "particle_texture":
            stem = slug(Path(f["name"]).stem)
            dst = rp / "textures" / "particle" / ns / f"{stem}.png"
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f["path"], dst)
            ptex[stem] = f"textures/particle/{ns}/{stem}"
            ptex[Path(f["name"]).stem.lower()] = ptex[stem]
            note(dst)
    custom_particles = set()
    images = {slug(Path(f["name"]).stem): f for f in files
              if f.get("role") != "ignore" and Path(f["name"]).suffix.lower() in (".png", ".tga", ".jpg")}
    for f in files:
        if f.get("role") != "particle":
            continue
        d = jsonc.load(f["path"])
        desc = ((d.get("particle_effect") or {}).get("description") or {})
        brp = desc.get("basic_render_parameters") or {}
        tex = brp.get("texture") or ""
        base = slug(Path(tex).name) if tex else ""
        if base and base not in ptex and base in images:
            # รูปที่ไฟล์พาร์ติเคิลอ้างชื่อไว้ แต่ผู้ใช้/ระบบตั้งหน้าที่เป็นอย่างอื่น (เช่น mb_ring.png ถูกเดาเป็นเท็กซ์เจอร์) → ใช้ให้เลย
            dst = rp / "textures" / "particle" / ns / f"{base}.png"
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(images[base]["path"], dst)
            ptex[base] = f"textures/particle/{ns}/{base}"
            note(dst)
        if tex and not tex.startswith("textures/particle/particles") and base in ptex:
            brp["texture"] = ptex[base]
        elif tex and not tex.startswith("textures/") and ptex:
            brp["texture"] = next(iter(ptex.values()))
        pid = desc.get("identifier")
        if pid:
            custom_particles.add(pid)
        dst = rp / "particles" / (slug(Path(f["name"]).stem.replace(".particle", "")) + ".particle.json")
        _w(dst, d)
        note(dst)

    # ---------------- อนิเมชัน ----------------
    custom_anims = set()
    for f in files:
        if f.get("role") != "animation":
            continue
        d = jsonc.load(f["path"])
        custom_anims |= set((d.get("animations") or {}).keys())
        dst = rp / "animations" / (slug(Path(f["name"]).name.replace(".json", "")) + ".json")
        _w(dst, d)
        note(dst)

    # ---------------- ไอเทม ----------------
    item_tex = {}
    items_js = {}
    uses_script = bool(spec.get("skills") or spec.get("menus"))
    for idx, it in enumerate(spec["items"]):
        iid = it["id"]
        full = f"{ns}:{iid}"
        key = f"{ns}_{iid}"
        icon_src = src(it.get("icon"))
        icon_dst = rp / "textures" / "items" / f"{key}.png"
        if icon_src:
            icon_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(icon_src, icon_dst)
        else:
            _placeholder_icon(icon_dst, it["name"], [(200, 70, 70), (70, 140, 220), (90, 180, 90), (200, 150, 50)][idx % 4])
            warnings.append(f"{iid}: ไม่มีไฟล์ไอคอน ทำไอคอนชั่วคราวให้แล้ว")
        note(icon_dst)
        item_tex[key] = {"textures": f"textures/items/{key}"}

        kind = it["kind"]
        comps = {
            "minecraft:icon": key,
            "minecraft:display_name": {"value": it["name"]},
            "minecraft:max_stack_size": 1 if kind in ("weapon", "skill", "wearable", "menu", "tool") else it.get("stack", 64),
        }
        if kind in ("weapon", "tool"):
            comps["minecraft:hand_equipped"] = True
            comps["minecraft:can_destroy_in_creative"] = False
            if it.get("damage"):
                comps["minecraft:damage"] = {"value": int(round(it["damage"]))}
            comps["minecraft:enchantable"] = {"value": 14, "slot": "sword" if kind == "weapon" else "pickaxe"}
        if kind in ("weapon", "skill", "tool", "menu", "misc"):
            comps["minecraft:allow_off_hand"] = True
        if kind == "wearable":
            comps["minecraft:wearable"] = {"slot": SLOT_ID.get(it.get("slot"), "slot.armor.head"),
                                           "protection": int(it.get("protection", 0) or 0)}
            if it.get("slot") == "offhand":
                comps["minecraft:allow_off_hand"] = True
        if it.get("durability"):
            comps["minecraft:durability"] = {"max_durability": int(it["durability"])}
        if it.get("glint"):
            comps["minecraft:glint"] = True
        has_logic = bool(it.get("skills") or it.get("use") or it.get("menu"))
        if has_logic:
            comps["minecraft:hand_equipped"] = True
            # ให้คลิกขวา = "ใช้ไอเทม" เสมอ (รูปแบบเดียวกับ mb:ryuzaki_lunaria ที่ใช้งานได้ในเกม)
            comps["minecraft:use_modifiers"] = {"use_duration": 0.1, "movement_modifier": 1.0}
        if it.get("charge"):
            # กดค้างได้ไม่รู้จบ = use_duration ยาวมาก + food กินได้ตลอด (สูตรเดียวกับโล่ mb:mb_shield ที่ใช้ได้ในเกม)
            # ตอนปล่อยเกมยิง itemReleaseUse → ตัวแปลในเกมคิดแรงตามเวลาที่กดค้าง
            comps["minecraft:hand_equipped"] = True
            comps["minecraft:use_modifiers"] = {"use_duration": 99999, "movement_modifier": float(it.get("charge_slow", 0.5))}
            comps["minecraft:use_animation"] = it.get("charge_animation") or "bow"
            comps["minecraft:food"] = {"can_always_eat": True}
        if it.get("damage") and kind not in ("weapon", "tool"):
            comps["minecraft:damage"] = {"value": int(round(it["damage"]))}

        desc = {"identifier": full, "menu_category": {"category": "equipment"}}
        grp = SLOT_GROUP.get(it.get("slot")) if kind == "wearable" else GROUPS.get(kind)
        if grp:
            desc["menu_category"]["group"] = grp
        p = bp / "items" / f"{iid}.json"
        _w(p, {"format_version": cfg.get("item_format", "1.21.120"), "minecraft:item": {"description": desc, "components": comps}})
        note(p)

        # ---- โมเดล + attachable ----
        model_src = src(it.get("model"))
        if model_src:
            tex_src = src(it.get("texture"))
            gid = f"geometry.{key}"
            geo, gdesc = prepare_geometry(model_src, gid, it, warnings)
            gp = rp / "models" / "entity" / f"{key}.geo.json"
            _w(gp, geo)
            note(gp)
            tex_path = f"textures/{ns}/{iid}"
            if tex_src:
                tp = rp / f"{tex_path}.png"
                tp.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(tex_src, tp)
                note(tp)
                try:
                    from PIL import Image
                    with Image.open(tp) as im:
                        w, h = im.size
                    gw, gh = gdesc.get("texture_width", 64), gdesc.get("texture_height", 64)
                    if gw and gh and abs(w / gw - h / gh) > 0.01:
                        warnings.append(f"{iid}: รูป {w}x{h} สัดส่วนไม่ตรงกับโมเดล {gw}x{gh} — ลายอาจเพี้ยน")
                except Exception:
                    pass
            if kind == "wearable" and it.get("slot") != "offhand":
                att = {"identifier": full,
                       "materials": {"default": "armor", "enchanted": "armor_enchanted"},
                       "textures": {"default": tex_path, "enchanted": "textures/misc/enchanted_item_glint"},
                       "geometry": {"default": gid},
                       "scripts": {"parent_setup": f"variable.{SLOT_LAYER.get(it.get('slot'), 'helmet')}_layer_visible = 0.0;"},
                       "render_controllers": ["controller.render.armor"]}
            else:
                att = {"identifier": full,
                       "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
                       "textures": {"default": tex_path, "enchanted": "textures/misc/enchanted_item_glint"},
                       "geometry": {"default": gid},
                       "render_controllers": ["controller.render.item_default"]}
                anims, animate = {}, []
                user = it.get("animations") or {}
                # เงื่อนไขเดียวกับ mb:mysword ของผู้ใช้: ท่าถือใช้เฉพาะมือหลัก (มือรองจะได้ไม่เอาท่ามือขวาไปใช้)
                if user.get("third_person"):
                    anims["hold_third_person"] = user["third_person"]
                    animate.append({"hold_third_person": "c.item_slot == 'main_hand' && !c.is_first_person"})
                if user.get("first_person"):
                    anims["hold_first_person"] = user["first_person"]
                    animate.append({"hold_first_person": "c.item_slot == 'main_hand' && c.is_first_person"})
                if not anims and it.get("hold_offset"):
                    roots = [b.get("name") for b in geo["minecraft:geometry"][0]["bones"] if not b.get("parent")]
                    hold = _hold_animation(ns, iid, roots, it["hold_offset"])
                    if hold["animations"]:
                        ap = rp / "animations" / f"{key}.hold.animation.json"
                        _w(ap, hold)
                        note(ap)
                        for name in hold["animations"]:
                            view = "first" if name.endswith("first_person") else "third"
                            anims[f"hold_{view}_person"] = name
                            animate.append({f"hold_{view}_person": "c.item_slot == 'main_hand' && " +
                                            ("c.is_first_person" if view == "first" else "!c.is_first_person")})
                if anims:
                    att["animations"] = anims
                    att["scripts"] = {"animate": animate}
            ap = rp / "attachables" / f"{key}.attachable.json"
            _w(ap, {"format_version": "1.10.0", "minecraft:attachable": {"description": att}})
            note(ap)
        elif it.get("texture") and kind == "wearable":
            warnings.append(f"{iid}: มีเท็กซ์เจอร์แต่ไม่มีโมเดล — ใส่แล้วจะมองไม่เห็นบนตัว")

        entry = {"name": it["name"], "kind": kind}
        for k in ("skills", *STEP_KEYS):
            if it.get(k):
                entry[k] = it[k]
        for k in STEP_KEYS:
            if it.get(k) and TRIGGERS[k]["cooldown"] is not None:
                entry[f"{k}_cooldown"] = it.get(f"{k}_cooldown", TRIGGERS[k]["cooldown"])
        if it.get("low_hp"):
            entry["low_hp_percent"] = it.get("low_hp_percent", 30)
        if it.get("charge"):
            entry["charge_min"] = it.get("charge_min", 0.2)
            entry["charge_full"] = it.get("charge_full", 1.5)
        if it.get("menu"):
            entry["menu"] = it["menu"]
        if it.get("wardrobe"):
            entry["wardrobe"] = True
        if len(entry) > 2:
            uses_script = True
        items_js[full] = entry

    p = rp / "textures" / "item_texture.json"
    _w(p, {"resource_pack_name": ns, "texture_name": "atlas.items", "texture_data": item_tex})
    note(p)

    wardrobe_js = None
    if (spec.get("wardrobe") or {}).get("categories"):
        wardrobe_js = build_wardrobe(spec, bp, rp, src, note, warnings)
        uses_script = True
    if spec.get("events") or spec.get("sets"):
        uses_script = True

    # ---------------- สคริปต์ ----------------
    if uses_script:
        sdir = bp / "scripts"
        (sdir / "gen").mkdir(parents=True, exist_ok=True)
        for js in ("gen_core.js", "gen_fx.js"):
            shutil.copyfile(RUNTIME / js, sdir / "gen" / js)
            note(sdir / "gen" / js)
        pack = {
            "namespace": ns,
            "mana": spec.get("mana") or {"enabled": False},
            "items": items_js,
            "skills": {s["id"]: {k: s[k] for k in ("name", "thai", "color", "cooldown", "mana", "steps") if k in s}
                       for s in spec.get("skills", [])},
            "menus": {m["id"]: {"title": m["title"], "body": m.get("body", ""), "buttons": m["buttons"]}
                      for m in spec.get("menus", [])},
        }
        if wardrobe_js:
            pack["wardrobe"] = wardrobe_js
        if spec.get("events"):
            pack["events"] = spec["events"]
        if spec.get("sets"):
            pack["sets"] = [{"name": s["name"], "items": [f"{ns}:{i}" for i in s["items"]], "steps": s["steps"]} for s in spec["sets"]]
        (sdir / "pack_data.js").write_text(
            "// สร้างโดย Addon Generator จากสเปกของโปรเจกต์ — แก้ที่หน้าเว็บแล้วกดสร้างใหม่ (แก้มือจะโดนทับ)\n"
            "export const PACK = " + json.dumps(pack, ensure_ascii=False, indent=2) + ";\n", encoding="utf-8")
        note(sdir / "pack_data.js")
        (sdir / "main.js").write_text('// จุดเริ่มของสคริปต์ — ระบบสกิล/ไอเทมทั้งหมดอยู่ใน gen/\nimport "./gen/gen_core";\n', encoding="utf-8")
        note(sdir / "main.js")

    # ---------------- manifest + ไอคอนแพ็ก ----------------
    # รูปแบบ manifest ตามที่ผู้ใช้กำหนด:  name = "(ชื่อแอดออน) BP/RP" · description = "Moonveil bunny BP/RP"
    ver = [1, 0, int(meta.get("build", 1))]
    name = spec["pack_name"]
    brand = cfg.get("pack_description", "Moonveil bunny")
    author = cfg.get("author", "Moonveil bunny")
    bp_man = {
        "format_version": 2,
        "header": {"name": f"{name} BP", "description": f"{brand} BP",
                   "uuid": meta["uuid_bp"], "version": ver, "min_engine_version": cfg.get("min_engine", [1, 21, 80])},
        "modules": [{"description": f"{brand} BP", "type": "data", "uuid": meta["uuid_bp_data"], "version": ver}],
        "dependencies": [{"uuid": meta["uuid_rp"], "version": ver}],
        "metadata": {"authors": [author]},
    }
    if uses_script:
        bp_man["modules"].append({"description": f"{brand} BP", "type": "script", "language": "javascript",
                                  "uuid": meta["uuid_bp_script"], "version": ver, "entry": "scripts/main.js"})
        bp_man["dependencies"] += [{"module_name": "@minecraft/server", "version": cfg.get("script_server", "2.7.0")},
                                   {"module_name": "@minecraft/server-ui", "version": cfg.get("script_ui", "2.0.0")}]
    rp_man = {
        "format_version": 2,
        "header": {"name": f"{name} RP", "description": f"{brand} RP", "uuid": meta["uuid_rp"], "version": ver,
                   "min_engine_version": cfg.get("min_engine", [1, 21, 80])},
        "modules": [{"description": f"{brand} RP", "type": "resources", "uuid": meta["uuid_rp_res"], "version": ver}],
        "metadata": {"authors": [author]},
    }
    _w(bp / "manifest.json", bp_man)
    _w(rp / "manifest.json", rp_man)
    note(bp / "manifest.json")
    note(rp / "manifest.json")
    # รูปแพ็ก: ไฟล์ที่ผู้ใช้โยนมาเป็น "รูปหน้าแพ็ก" > โลโก้ Moonveil Bunny (templates/pack_icon.png) > ทำให้ใหม่
    icon_file = next((Path(f["path"]) for f in files if f.get("role") == "pack_icon"), None)
    brand_icon = TEMPLATES / "pack_icon.png"
    if icon_file:
        _pack_icon(bp / "pack_icon.png", icon_file, name)
    elif brand_icon.is_file():
        shutil.copyfile(brand_icon, bp / "pack_icon.png")
    else:
        _pack_icon(bp / "pack_icon.png", None, name)
    shutil.copyfile(bp / "pack_icon.png", rp / "pack_icon.png")

    return {"bp": bp, "rp": rp, "warnings": warnings, "files": written, "scripts": uses_script,
            "custom": {"sounds": custom_sounds, "particles": custom_particles, "animations": custom_anims}}


def custom_ids(files: list[dict], ns: str) -> dict:
    """ของที่แพ็กจะประกาศ (คำนวณก่อน build เพื่อบอก AI/ตรวจสเปก)"""
    out = {"sounds": set(), "particles": set(), "animations": set(), "geometries": set(), "files": set()}
    for f in files:
        if f.get("role") == "ignore":
            continue
        out["files"].add(f["name"])
        info = f.get("info") or {}
        if f.get("role") == "sound":
            out["sounds"].add(f"{ns}.{slug(Path(f['name']).stem)}")
        elif f.get("role") == "particle" and info.get("identifier"):
            out["particles"].add(info["identifier"])
        elif f.get("role") == "animation":
            out["animations"] |= {a["name"] for a in info.get("animations", [])}
        elif f.get("role") == "model":
            out["geometries"] |= {g["identifier"] for g in info.get("geometries", []) if g.get("identifier")}
    return out


def package(out_dir: Path, name: str, dest: Path) -> Path:
    """zip เป็น .mcaddon (ดับเบิลคลิกแล้วเกมนำเข้าให้เอง)"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    safe = "".join(c for c in name if c.isalnum() or c in " _-").strip() or "Addon"
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for tag in ("BP", "RP"):
            base = Path(out_dir) / tag
            for f in base.rglob("*"):
                if f.is_file():
                    z.write(f, f"{safe} {tag}/{f.relative_to(base).as_posix()}")
    return dest
