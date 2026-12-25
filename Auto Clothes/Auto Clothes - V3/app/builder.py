"""
builder.py — สร้างแอดออน (Behavior Pack + Resource Pack + .mcaddon)
================================================================
  [1] state        UUID ของแพ็ก (สร้างครั้งเดียว) + เลขเวอร์ชันที่เพิ่มทุกครั้งที่ build
  [2] analyze_item()  โมเดล 1 ชิ้น -> ไฟล์ทั้งหมดที่ต้องใช้ (ยังไม่เขียนลงดิสก์)
        - BP/items/<id>.json                 ไอเทม: ดาเมจ ความทน ป้องกัน ฯลฯ
        - RP/attachables/<id>.json           บอกเกมว่าถือ/ใส่แล้วให้โชว์โมเดล 3D
        - RP/models/entity/<ns>/<id>.geo.json  โมเดลที่ซ่อมแล้ว (+ แบบกลับซ้ายขวา)
        - RP/animations/<id>.animation.json  อนิเมชั่น
        - RP/textures/<ns>/...               texture + ไอคอน
  [3] build()      สร้างทุกชิ้นลงโฟลเดอร์ชั่วคราว -> ตรวจความถูกต้อง -> ค่อยแทนที่ของเดิม
                   (ถ้าตรวจไม่ผ่าน ของเดิมยังอยู่ครบ แอดออนไม่พัง)
  [4] verify()     ตรวจว่าทุกไฟล์ที่อ้างถึงกันมีอยู่จริง
  [5] ติดตั้งลงเกม (โฟลเดอร์ development ของ Minecraft) — ถ้าเปิดใน config
"""
import json
import math
import os
import re
import shutil
import threading
import time
import uuid
import zipfile
from pathlib import Path

import anims as A
import armorfollow as AF
import backup
import bbmodel
import chainphys as CP
import geometry as G
import hideparts as HP
import settings
import vanilla
import smoothhead as SH
import wardrobe
from common import (APP, DATA, blank_texture, fallback_icon, load_config, load_json_safe, log, models_dir, output_dir,
                    png_size, write_bytes, write_json, write_text)
from items import FREE_SLOTS, KINDS, WEAR_MODES, ensure_config, load_item_config, scan_items

BUILD_LOCK = threading.Lock()
STATE_FILE = DATA / "state.json"
LAST_BUILD_FILE = DATA / "last_build.json"
LAST = {"results": {}, "wardrobe": {}, "summary": None}       # ผล build ล่าสุด (เว็บใช้แสดงผล)


# ─────────────────────────────────────────────────────────────
# [1] state
# ─────────────────────────────────────────────────────────────
def load_state():
    st = load_json_safe(STATE_FILE, {}) or {}
    changed = False
    for k in ("bp_header", "bp_data", "bp_script", "rp_header", "rp_module"):
        if not isinstance(st.get(k), str) or len(st[k]) != 36:
            st[k] = str(uuid.uuid4())
            changed = True
    if not isinstance(st.get("build"), int):
        st["build"] = 0
        changed = True
    if changed:
        write_json(STATE_FILE, st)
    return st


def pack_folder_name(cfg, side):
    bad = '<>:"/\\|?*'
    name = "".join("_" if ch in bad else ch for ch in cfg["addon_name"]).strip(" .") or "Addon"
    return f"{name} {side}"


# ─────────────────────────────────────────────────────────────
# [2] วิเคราะห์ + เตรียมไฟล์ของไอเทม 1 ชิ้น
# ─────────────────────────────────────────────────────────────
def _geo_file(identifier, bones, tw, th, fmt):
    w, h, off = G.bounds(bones)
    return {
        "format_version": fmt,
        "minecraft:geometry": [{
            "description": {"identifier": identifier, "texture_width": tw, "texture_height": th,
                            "visible_bounds_width": w, "visible_bounds_height": h,
                            "visible_bounds_offset": off},
            "bones": bones,
        }],
    }


def _root_item_bones(bones, hand):
    """bone ที่ติดกับแขนโดยตรง (ใช้ปรับตำแหน่งมุมกล้อง)"""
    return [b["name"] for b in bones if b.get("parent") == hand and b["name"] not in G.STD_BONES]


def _item_json(item, cfg, conf, full_id, icon_key):
    k = item.info
    comps = {
        "minecraft:icon": icon_key,
        "minecraft:display_name": {"value": cfg["name"]},
        "minecraft:max_stack_size": 1,
    }
    if cfg["glint"]:
        comps["minecraft:glint"] = True
    if cfg["name_color"]:
        comps["minecraft:hover_text_color"] = cfg["name_color"]
    tags = list(k.get("tags", []))
    free = k["group"] == "armor" and cfg.get("wear") == "use"
    if free:
        # (V3) กดใช้แล้วใส่เลย: ไม่ใช่ของสวมใส่ของเกม (ไม่เปลืองช่องเกราะ) — main.js สลับ property {ns}:fw_<ช่อง> ตอนกดใช้
        comps["minecraft:use_modifiers"] = {"use_duration": 0.1, "movement_modifier": 1.0}
        comps[f"{conf['namespace']}:free_wear"] = {}
    elif k["group"] == "armor":
        comps["minecraft:wearable"] = {"slot": k["slot"], "protection": cfg["protection"]}
        tags.append("minecraft:is_armor")
        tags += [HP.tag(conf["namespace"], p) for p in cfg.get("hide_parts", [])]   # ตัวผู้เล่นเช็ค tag นี้เพื่อซ่อนส่วน
        if cfg["durability"] > 0:
            comps["minecraft:durability"] = {"max_durability": cfg["durability"],
                                             "damage_chance": {"min": 60, "max": 100}}
    else:
        if cfg["damage"] > 0:
            comps["minecraft:damage"] = cfg["damage"]
        comps["minecraft:hand_equipped"] = item.kind != "shield"
        if cfg["offhand"]:
            comps["minecraft:allow_off_hand"] = True
        if item.kind not in ("pickaxe", "shovel", "axe", "hoe"):
            comps["minecraft:can_destroy_in_creative"] = False
        if cfg["durability"] > 0:
            comps["minecraft:durability"] = {"max_durability": cfg["durability"]}
        if "shoot" in cfg:
            comps["minecraft:shooter"] = {
                "ammunition": [{"item": cfg["shoot"]["ammo"], "use_offhand": True, "search_inventory": True,
                                "use_in_creative": True}],
                "max_draw_duration": cfg["shoot"]["draw_seconds"],
                "scale_power_by_draw_duration": True,
                "charge_on_draw": bool(k.get("charge")),
            }
            comps["minecraft:use_modifiers"] = {"use_duration": 3600, "movement_modifier": 0.35}
        elif cfg["block"]["enabled"] and cfg["block"]["when"] in ("use", "both"):
            # ให้กดคลิกขวาค้างได้ (ยกโล่) — เดินช้าลงเหมือนโล่ของเกม
            comps["minecraft:use_modifiers"] = {"use_duration": 3600, "movement_modifier": 0.3}
    if cfg["enchantable"]:
        comps["minecraft:enchantable"] = {"slot": k["enchant"], "value": 10}
    if cfg["durability"] > 0 and cfg["repair_items"] and not free:
        comps["minecraft:repairable"] = {"repair_items": [
            {"items": [x.strip() for x in cfg["repair_items"]], "repair_amount": "q.max_durability * 0.25"}]}
    if tags:
        comps["minecraft:tags"] = {"tags": tags}
    comps.update(cfg["components"])                      # ของที่ผู้ใช้ใส่เอง (ทับค่าเดิมได้)
    desc = {"identifier": full_id, "menu_category": {"category": "equipment"}}
    if k.get("menu"):
        desc["menu_category"]["group"] = k["menu"]
    return {"format_version": conf["item_format_version"], "minecraft:item": {"description": desc,
                                                                              "components": comps}}


def _script_entry(item, cfg):
    """ข้อมูลสำหรับสคริปต์ (บัพ/ตอนตี/ตอนโดนตี) — None ถ้าไม่ได้ใช้อะไรเลย"""
    if item.info["group"] == "armor":
        h = cfg["when_hurt"]
        hurt = None
        if h["effects_to_self"] or h["effects_to_attacker"] or h["commands"]:
            hurt = {"chance": h["chance"], "self": h["effects_to_self"], "attacker": h["effects_to_attacker"],
                    "commands": h["commands"]}
        entry = {"offhand": False, "held": [], "worn": cfg["effects_while_worn"], "hit": None, "hurt": hurt}
    else:
        o = cfg["on_hit"]
        hit = None
        if (o["effects"] or o["set_fire_seconds"] or o["heal_attacker"] or o["lightning"] or o["commands"]
                or o["commands_on_target"]):
            hit = {"chance": o["chance"], "effects": o["effects"], "fire": o["set_fire_seconds"],
                   "heal": o["heal_attacker"], "lightning": o["lightning"], "commands": o["commands"],
                   "target_commands": o["commands_on_target"]}
        b = cfg["block"]
        block = None
        if b["enabled"]:
            block = {"when": b["when"], "cos": round(math.cos(math.radians(b["angle"])), 4),
                     "percent": b["block_percent"], "cost": b["durability_cost"], "sound": b["sound"],
                     "push": b["push_attacker"]}
        entry = {"offhand": cfg["offhand"], "held": cfg["effects_while_held"], "worn": [], "hit": hit,
                 "hurt": None, "block": block}
    entry.setdefault("block", None)
    if not (entry["held"] or entry["worn"] or entry["hit"] or entry["hurt"] or entry["block"]):
        return None
    return entry


def _semi_alpha_count(png_bytes):
    """จำนวนพิกเซลกึ่งใส (alpha 1-254) = จุดที่จะเรืองแสงด้วยวัสดุ entity_emissive_alpha"""
    try:
        import imaging
        if not imaging.OK:
            return 0
        a = imaging.load(png_bytes)
        al = a[:, :, 3]
        return int(((al > 0) & (al < 255)).sum())
    except Exception:            # รูปแปลก ๆ -> ไม่นับ (ไม่ทำให้ build พัง)
        return 0


def _erased_holes(a):
    """รูที่ถูกลบหมด (alpha 0) ในหน้า เช่นตาดำที่ลบด้วยยางลบ opacity 255 -> mask (numpy) หรือ None
    ดูเฉพาะ "หน้า" ของหัวตามแบบสกิน (ด้านหน้าชั้นใน 8-16,8-16 และชั้นหมวก 40-48,8-16 หน่วย 64)
    และต้องเป็นรูที่ล้อมด้วยลายทึบ — ช่องว่างระหว่างปอยผม/ส่วนอื่นของรูปไม่โดนเติม"""
    import cv2
    import numpy as np
    h, w = a.shape[:2]
    k64 = w / 64
    allow = np.zeros((h, w), bool)
    for x0 in (8, 40):
        allow[int(8 * k64):int(16 * k64), int(x0 * k64):int((x0 + 8) * k64)] = True
    empty = ((a[:, :, 3] == 0) & allow).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(empty, connectivity=4)
    out = np.zeros((h, w), bool)
    k = np.ones((3, 3), np.uint8)
    for i in range(1, n):
        area = stats[i][4]
        if area > (8 * k64) ** 2 * 0.25:                # ใหญ่เกินหน้า 1/4 = ตั้งใจเว้นว่าง ไม่ใช่ตา
            continue
        comp = (lab == i).astype(np.uint8)
        ring = cv2.dilate(comp, k) & (1 - comp)
        if ring.sum() and (a[:, :, 3][ring > 0] >= 200).mean() >= 0.9:     # ล้อมด้วยลายทึบเกือบหมด = รู
            out |= comp > 0
    return out if out.any() else None


def _clear_transparent(png_bytes):
    """พิกเซลที่ใสหมด (alpha 0) -> สีดำ (0,0,0,0) แบบรูปเทมเพลต — กันสีค้างโผล่ตอนใช้ entity_emissive_alpha"""
    try:
        import imaging
        a = imaging.load(png_bytes)
        if a is None:
            return png_bytes
        a[a[:, :, 3] == 0] = 0
        return imaging.png(a)
    except Exception:                 # ทำไม่ได้ -> ใช้รูปเดิม (build ไม่พัง)
        return png_bytes


def _head_motion(item, cfg, name_map, valid, ns, rep, res):
    """หัวสมูท / ผมแกว่ง ของหมวก -> [(ชื่อสั้น, ชื่อเต็ม, อนิเมชั่น)] ตามลำดับที่ต้องเล่น"""
    out = []
    sh = cfg.get("smooth_head") or {}
    res["preview"]["smooth_head"] = sh if sh.get("enabled") else None
    res["smooth"] = bool(sh.get("enabled"))
    if sh.get("enabled"):
        if "head" not in valid:
            rep.append({"level": "warn", "msg": "หัวสมูท: โมเดลไม่มี bone 'head' (หัวตามโครงตัวละคร) — ปิดหัวสมูทไว้"})
            res["preview"]["smooth_head"] = None
            res["smooth"] = False
        else:
            head = SH.SmoothHead("head", sh["tilt"], sh["strength"], sh["delay"], P=f"v.aw_{item.id}_sh_")
            for k, a in head.animations().items():
                out.append((f"aw_sh_{k}", f"animation.{ns}.{item.id}.aw_sh_{k}", a))
            rep.append({"level": "fix", "msg": f"หัวสมูท: หันตาม {round(sh['strength'] * 100)}% · หน่วง {sh['delay']:g} "
                                               f"(ดูในเว็บ: ท่า 'หันหัว' หรือ 'มองตามเมาส์')"})
    swing = [(e["bone"], e["dir"], e["limits"]) for e in cfg.get("swing") or []]
    why = "ผมแกว่งที่ตั้งเอง"
    if not swing:                                       # ไม่ได้ตั้ง -> อ่านจาก Figura .lua ข้าง ๆ (swingOnHead)
        swing = [(e["bone"], e["dir"], e["limits"] or [-15, 5, -12, 12, -12, 12])
                 for e in bbmodel.figura_physics(item.folder) if e["on"] == "head"]
        why = "ผมแกว่งจากไฟล์ Figura (.lua)"
    if swing and "head" in valid:
        mapped, missing = [], []
        for b, d, lim in swing:
            nb = name_map.get(str(b).lower())
            if nb is None and b in valid:
                nb = b
            (mapped if nb in valid and nb != "head" else missing).append((nb or b, d, lim))
        if missing:
            rep.append({"level": "warn", "msg": "ผมแกว่ง: ไม่พบ bone " + ", ".join(str(m[0]) for m in missing)})
        if mapped:
            sw = SH.SwingHead(mapped, P=f"v.aw_{item.id}_sw_")
            for k, a in sw.animations().items():
                out.append((f"aw_sw_{k}", f"animation.{ns}.{item.id}.aw_sw_{k}", a))
            rep.append({"level": "fix", "msg": f"{why}: {len(mapped)} ชิ้น"})
    return out


def _chain_motion(cfg, bones, name_map, ns, item, rep, res):
    """ผมฟิสิกส์ (โซ่ bone) + ตากระพริบ ตามชื่อ group ใน Blockbench -> [(ชื่อสั้น, ชื่อเต็ม, อนิเมชั่น)]"""
    rev = {v: k for k, v in name_map.items()}
    orig_of = lambda n: rev.get(n, n)  # noqa: E731
    out, info = [], {"hair": 0, "links": 0, "blink": 0}
    hair, blink = cfg["hair_physics"], cfg["blink"]
    # โมเดลมีโครงของเทมเพลตเป๊ะ (capessrtk81 / capessrtk812 / eye) -> ใช้อนิเมชั่นตัวจริงของเทมเพลต
    default_blink = {k: v for k, v in blink.items() if k != "enabled"} == {
        k: v for k, v in CP.clean_blink(True).items() if k != "enabled"}
    sb = "head" if any(b["name"] == "head" for b in bones) else bones[0]["name"]
    tpl, handled = CP.template_anims(name_map, hair["enabled"], blink["enabled"], default_blink,
                                     vp=f"v.aw_{item.id}_hs_", state_bone=sb, skip=set(res.get("tpl_skip") or ()))
    for short, data in tpl:
        out.append((f"aw_{short}", f"animation.{ns}.{item.id}.aw_{short}", data))
    if tpl:
        rep.append({"level": "fix", "msg": "ผมฟิสิกส์/ตากระพริบ จากอนิเมชั่นของเทมเพลตแอดออน (ssr_tk81) ตัวจริง: "
                                           + ", ".join(s for s, _ in tpl if not s.startswith("hs_"))
                                           + " (ค่าที่ขับผมหน่วงให้นุ่ม ไม่กระตุก)"})
    skipped = set()
    if res.get("tpl_skip"):
        parts = CP.template_parts(name_map)
        for s in res["tpl_skip"]:
            skipped |= parts.get(s, set())
    handled_new = {name_map[h] for h in (set(handled) | skipped) if h in name_map}      # ส่วนที่ผู้ใช้ทำเองก็ไม่ให้ตัวหาผมทั่วไปไปแตะ
    info["template"] = sorted(handled)
    all_chains = [c for c in CP.find_chains(bones, orig_of) if c["root"] not in handled_new]
    chains = [c for c in all_chains if c["links"]]
    for c in all_chains:
        if not c["links"]:
            rep.append({"level": "info", "msg": f"group '{orig_of(c['root'])}' ชื่อเหมือนผม แต่ไม่มีปล้องซ้อนข้างใน -> ไม่ขยับ "
                                                "(อยากให้ปลิว: ใน Blockbench ลากปล้อง part1, part2 ... ไปซ้อนไว้ใน group นี้)"})
    if chains:
        info["hair"], info["links"] = len(chains), sum(len(c["links"]) for c in chains)
        if hair["enabled"]:
            anim = CP.hair_animation(chains, hair)
            out.append(("aw_hair", f"animation.{ns}.{item.id}.aw_hair", anim))
            rep.append({"level": "fix", "msg": f"ผมฟิสิกส์ (โซ่ bone): {len(chains)} กลุ่ม {info['links']} ปล้อง — "
                                               f"{', '.join(orig_of(c['root']) for c in chains)}"})
        else:
            rep.append({"level": "info", "msg": "พบกลุ่มผม (hair/physics/cape/tail) แต่ปิดผมฟิสิกส์ไว้"})
    names = [n for n in CP.find_blink(bones, orig_of) if n not in handled_new]
    if names:
        info["blink"] = len(names)
        if blink["enabled"]:
            out.append(("aw_blink", f"animation.{ns}.{item.id}.aw_blink", CP.blink_animation(names, blink)))
            rep.append({"level": "fix", "msg": f"ตากระพริบ: {len(names)} ชิ้น ({', '.join(orig_of(n) for n in names)}) — "
                                               f"ทุก {blink['every']:g} วิ เลื่อน {blink['move']}"})
        else:
            rep.append({"level": "info", "msg": "พบ bone ตา (blink/eyelid/eye) แต่ปิดตากระพริบไว้"})
    res["chain"] = info
    return out


def _player_ctx(text):
    """molang ของ attachable -> ของตัวผู้เล่น (โหมดกดแล้วใส่เลย: อนิเมชั่นเล่นในตัวผู้เล่นเอง)"""
    for a, b in (("context.owning_entity->", ""), ("c.owning_entity->", ""),
                 ("context.is_first_person", "variable.is_first_person"), ("c.is_first_person", "variable.is_first_person")):
        text = text.replace(a, b)
    return text


def _free_wear(item, cfg, res, ns, full_id, geo_id, tex_path, anim_map, animate, blend_bones, conf):
    """(V3) "wear": "use" — กดใช้แล้วใส่เลย ไม่เปลืองช่องเกราะ
    ไม่มี attachable (ถือในมือ = เห็นไอคอนตามปกติ) / โมเดลวาดบนตัวผู้เล่นเมื่อ property {ns}:fw_<ช่อง> == เลขของชิ้นนี้
    (wardrobe.build ใส่ให้ใน player.entity.json) / อนิเมชั่นของชิ้นนี้เล่นในตัวผู้เล่น"""
    files, rep = res["files"], res["report"]
    for rel in [r for r in files if r.startswith("RP/animations/")]:
        files[rel] = json.loads(_player_ctx(json.dumps(files[rel], ensure_ascii=False)))
    anims = []
    for a in animate:
        short, cond = (a, None) if isinstance(a, str) else next(iter(a.items()))
        if short in anim_map:
            anims.append((f"fw_{item.id}_{short}", anim_map[short], _player_ctx(cond) if cond else None))
    res["free"] = {"slot": FREE_SLOTS[item.kind], "geo": geo_id, "tex": tex_path, "blend": list(blend_bones),
                   "material": "entity_emissive_alpha" if cfg["glow_alpha"] else "entity_alphatest",
                   "layer": item.info["layer"] if cfg["hide_skin_layer"] else None, "anims": anims}
    res["render_controller"] = None
    files[f"BP/items/{ns}_{item.id}.json"] = _item_json(item, cfg, conf, full_id, res["icon_key"])
    res["script"] = _script_entry(item, cfg)
    rep.append({"level": "info", "msg": f"วิธีใส่: {WEAR_MODES['use']} — คลิกขวาที่ไอเทม = ใส่ / กดอีกที = ถอด "
                                        "(ใส่ทับเกราะจริงได้ · ไม่มีค่าป้องกัน · ทิ้ง/เสียไอเทมไป = ถอดเอง)"})
    return res


def analyze_item(item, conf):
    """คืน dict ผลลัพธ์ของไอเทม: status, report, files (ที่จะเขียน), preview (ให้เว็บวาด 3D)"""
    ns = conf["namespace"]
    full_id = f"{ns}:{item.id}"
    res = {"id": item.id, "full_id": full_id, "kind": item.kind, "kind_label": item.info["label"],
           "type_label": item.type_label, "group": item.info["group"], "rel": item.rel,
           "config": str(item.config_path), "report": [], "files": {}, "status": "ok", "preview": None,
           "name": item.id, "script": None, "icon_key": f"{ns}_{item.id}", "render_controller": None,
           "texture_path": str(item.texture) if item.texture else None,
           "icon_path": str(item.icon) if item.icon else None,
           "anim_files": [str(p.name) for p in item.anims]}
    rep = res["report"]

    cfg, warns, err = load_item_config(item)
    res["name"] = cfg["name"]
    free = item.info["group"] == "armor" and cfg.get("wear") == "use"      # (V3) กดแล้วใส่เลย ไม่เปลืองช่อง
    res["wear"] = cfg.get("wear") if item.info["group"] == "armor" else None
    res["settings"] = {k: v for k, v in cfg.items() if k not in ("components",)}
    for w in warns:
        rep.append({"level": "warn", "msg": f"ไฟล์ตั้งค่า: {w}"})
    if err:
        rep.append({"level": "error", "msg": err + " — แก้ไฟล์แล้วเซฟใหม่ (ระหว่างนี้ใช้ค่าเริ่มต้น)"})
        res["status"] = "warn"            # ยังสร้างไอเทมด้วยค่าเริ่มต้นได้
    if not cfg["enabled"]:
        res["status"] = "disabled"
        rep.append({"level": "fix", "msg": "ปิดไว้ (enabled = false) — ไม่ใส่ในแอดออน"})

    # --- ไฟล์ .bbmodel (Blockbench / Figura) -> แปลงก่อน (มีรูป + อนิเมชั่นฝังในไฟล์) ---
    bb = None
    if item.geo.suffix.lower() == ".bbmodel":
        try:
            bb = bbmodel.convert(item.geo)
        except (ValueError, OSError, KeyError, TypeError, IndexError) as e:
            rep.append({"level": "error", "msg": f"อ่านไฟล์ .bbmodel ไม่ได้: {e}"})
            res["status"] = "error"
            return res
        rep.append({"level": "info", "msg": "แปลงจาก .bbmodel ให้เอง (ไม่ต้อง Export ใน Blockbench)"})
        for w in bb["warnings"]:
            rep.append({"level": "warn", "msg": w})

    # --- texture ---
    tex_bytes, tex_size = None, None
    no_tex_err = None
    if item.texture is None and bb and bb["texture"]:
        tex_bytes = bb["texture"]                     # รูปที่ฝังอยู่ใน .bbmodel
        tex_size = png_size(tex_bytes)
        res["embedded_texture"] = True
    elif item.texture is None:
        # ยังไม่รู้ว่าเป็นโมเดลที่ใช้สกินผู้เล่นล้วน ๆ (ไม่ต้องมีรูป) หรือลืมวางรูป -> ตัดสินหลังอ่านโมเดล
        no_tex_err = {"level": "error", "msg": f"ไม่พบรูป texture — วางไฟล์ {item.geo.stem}.png ไว้ข้างโมเดล"}
        rep.append(no_tex_err)
    else:
        try:
            tex_bytes = item.texture.read_bytes()
            tex_size = png_size(tex_bytes)
        except OSError as e:
            rep.append({"level": "error", "msg": f"อ่านรูปไม่ได้: {e}"})
        if tex_bytes is not None and tex_size is None:
            rep.append({"level": "error", "msg": f"{item.texture.name} ไม่ใช่ไฟล์ PNG จริง"})
            tex_bytes = None

    # --- โมเดล ---
    if bb:
        geo = {"bones": bb["bones"], "texture_width": bb["texture_width"], "texture_height": bb["texture_height"],
               "source_format": "bbmodel", "extra_count": 0}
    else:
        try:
            geo = G.load_geometry(item.geo)
        except (ValueError, OSError) as e:
            rep.append({"level": "error", "msg": f"อ่านโมเดลไม่ได้: {e}"})
            res["status"] = "error"
            return res
    if item.info["group"] == "weapon":
        kind_bone = G.designed_hand(geo)
        res["designed_hand"] = kind_bone
    else:
        kind_bone = item.info["bone"]
        res["designed_hand"] = None
    prefix = f"{item.id}_"
    # .bbmodel ที่มีรูปของตัวเอง: ลูกบาศก์หัว/ตัวขนาดเท่าผู้เล่น = ลายของโมเดลเอง (ไม่ใช่ template ที่ลืมลบ) -> เก็บไว้
    keep_cubes = cfg["keep_player_cubes"] or bool(bb and bb["texture"] and item.texture is None)
    bones, name_map, grep = G.fix_geometry(geo, kind_bone, prefix, keep_cubes, tex_size)
    rep.extend(grep)
    bones, skin_bones = G.split_skin_parts(bones)          # ชิ้นที่ไม่มีรูป -> วาดบนตัวผู้เล่นด้วยสกินของเขาเอง
    skin_only = False
    if no_tex_err is not None and item.info["group"] == "armor":
        # ไม่มีรูปเลย: ถ้าโมเดล .json มีของข้างใน (เช่นชิ้นหน้าอก mesh ที่ทำ UV ไว้ตามสกิน 64x64) = ใช้สกินผู้เล่นล้วน ๆ
        if skin_bones is None and G.has_content(bones):
            bones, skin_bones = G.all_to_skin(bones)
            rep.append({"level": "fix", "msg": "โมเดลนี้ไม่มีรูปของตัวเอง -> ใช้สกินของผู้เล่นทั้งชิ้น "
                                               "(UV ในโมเดลต้องทำไว้ตามสกิน 64x64) สีตามสกินที่ใส่อยู่"})
        if skin_bones:
            skin_only = True
            rep.remove(no_tex_err)
            tex_bytes, tex_size = blank_texture(), (1, 1)
            res["embedded_texture"] = True
    if bb:
        rep.extend({"level": "info", "msg": m} for m in bb.get("info", []))
    # ชิ้นกึ่งใส (.bbmodel) -> ชื่อ bone หลังซ่อมแล้ว
    names = {b["name"] for b in bones}
    blend_bones = [n for n in (name_map.get(o.lower()) for o in (bb or {}).get("blend_bones", [])) if n in names]
    if blend_bones and cfg["glow_alpha"]:
        rep.append({"level": "warn", "msg": "เปิด ✨ เรืองแสงอยู่ -> ชิ้นกึ่งใสจะเรืองแสงแทนการโปร่งแสง"})
        blend_bones = []
    full_head = False
    if item.kind == "helmet":
        # ลูกบาศก์หัวขนาดเท่าหัวผู้เล่นพอดี -> ซ้อนทับกับหัวสกินแล้วภาพกระพริบ (z-fighting) -> พองออก 0.05
        n = 0
        for b in bones:
            for c in b.get("cubes") or []:
                if (c.get("size") == [8, 8, 8] and [round(x, 3) for x in c.get("origin", [])] == [-4, 24, -4]
                        and not c.get("rotation")):
                    c["inflate"] = round((c.get("inflate") or 0) + 0.05, 4)
                    n += 1
        if n:
            full_head = True
            rep.append({"level": "fix", "msg": f"ลูกบาศก์หัว {n} ชิ้นทับหัวผู้เล่นพอดี -> พองออก 0.05 กันภาพกระพริบ"})
    if cfg.get("hide_parts") == "auto":
        # หัวโมเดลเต็มหัว: ชั้นหมวกของสกินผู้เล่น (พองออก 0.5) จะบังหน้าโมเดล -> ซ่อนหัวจริงไว้
        cfg["hide_parts"] = ["head"] if full_head else []
        if full_head:
            rep.append({"level": "fix", "msg": "หัวโมเดลเต็มหัว -> ซ่อนหัวจริงตอนใส่ให้เอง (\"hide_parts\": \"auto\" — ปิดได้ในแท็บ ค่าไอเทม)"})
    res["settings"]["hide_parts"] = cfg.get("hide_parts", [])
    tw, th = geo["texture_width"], geo["texture_height"]
    fmt = "1.16.0" if any(("binding" in b or "poly_mesh" in b) for b in bones) else "1.12.0"
    mirror = None
    if item.info["group"] == "weapon":
        mirror = G.mirror_geometry(bones)
        if mirror is None:
            rep.append({"level": "warn", "msg": "โมเดลแบบ mesh กลับซ้าย-ขวาไม่ได้ — ถือสลับมือจะอยู่แขนเดิม"})

    # --- อนิเมชั่น ---
    raw, arep = A.load_animations(item.anims)
    rep.extend(arep)
    if bb:
        raw += list(bb["animations"].items())
    # ส่วนของเทมเพลต (ผมหน้า cape / ผมหลัง cape2 / ตา eye): ถ้าใน Blockbench (หรือไฟล์ .animation.json) ทำอนิเมชั่นของ bone พวกนั้นไว้เองแล้ว
    #   -> ใช้ของผู้ใช้ ไม่สร้างของเทมเพลตให้ส่วนนั้น (ไม่ทับ) / ส่วนที่ยังไม่มี -> สร้างจากอนิเมชั่นเทมเพลตตัวจริง
    user_bones = {b.lower() for _, adata in raw for b in (adata.get("bones") or {})}
    tpl_skip = {short for short, bset in CP.template_parts(name_map).items() if bset & user_bones}
    res["tpl_skip"] = sorted(tpl_skip)
    for short in sorted(tpl_skip):
        label = {"cape": "ผมหน้า", "cape2": "ผมหลัง", "eye": "ตา"}.get(short, short)
        rep.append({"level": "info", "msg": f"{label}: ในโมเดลมีอนิเมชั่นของตัวเองอยู่แล้ว -> ใช้ของคุณ ไม่สร้างของเทมเพลตทับ"})
    valid = {b["name"] for b in bones}
    fixed, frep = A.fix_animations(raw, name_map, valid, ns, item.id)
    rep.extend(frep)
    unknown_cfg = [n for n in cfg["animations"] if n not in fixed]
    for n in unknown_cfg:
        rep.append({"level": "warn", "msg": f"ไฟล์ตั้งค่า: animations มีชื่อ '{n}' แต่ไม่มีอนิเมชั่นนี้ "
                                            f"(ที่มี: {', '.join(fixed) or '-'})"})

    errors = [r for r in rep if r["level"] == "error"]
    fatal = tex_bytes is None or any("ว่างเปล่า" in r["msg"] for r in errors)
    if fatal:
        res["status"] = "error"
    elif res["status"] == "ok" and any(r["level"] in ("warn", "error") for r in rep):
        res["status"] = "warn"

    # ข้อมูลให้เว็บวาด (ส่งไปแม้มี error เพื่อให้เห็นว่าพังตรงไหน)
    res["preview"] = {"bones": bones, "mirror": mirror, "texture_width": tw, "texture_height": th,
                      "texture": tex_bytes is not None,          # รวมรูปที่ฝังใน .bbmodel
                      "animations": {k: v[1] for k, v in fixed.items()},
                      "anim_modes": {k: cfg["animations"].get(k, "always") for k in fixed},
                      "cubes": G.count_cubes(bones), "bones_count": len(bones),
                      "hide_parts": cfg.get("hide_parts", []), "skin_bones": skin_bones,
                      "emissive": cfg["glow_alpha"]}
    res["hide_parts"] = cfg.get("hide_parts", [])
    if res["hide_parts"]:
        rep.append({"level": "fix", "msg": "ตอนใส่: ซ่อน" + " / ".join(HP.PARTS[p][0] for p in res["hide_parts"])
                                           + "ของตัวผู้เล่น (ถอดแล้วกลับมาเอง)"})
    if fatal or res["status"] == "disabled":
        return res

    # ===== เตรียมไฟล์ =====
    files = res["files"]
    geo_id = f"geometry.{ns}.{item.id}"
    geo_doc = _geo_file(geo_id, bones, tw, th, fmt)
    if mirror:
        geo_doc["minecraft:geometry"].append(_geo_file(geo_id + ".mirror", mirror, tw, th, fmt)
                                             ["minecraft:geometry"][0])
    files[f"RP/models/entity/{ns}/{item.id}.geo.json"] = geo_doc
    tex_path = f"textures/{ns}/models/{item.id}"
    files[f"RP/{tex_path}.png"] = tex_bytes
    # ✨ เรืองแสงแบบเทมเพลต (แกะจากแอดออนตัวอย่าง ssr_tk81): วัสดุ "entity_emissive_alpha"
    #    ตรงที่ลดความทึบในรูป (alpha 1-254) = เรืองแสง ยิ่งใสมากยิ่งสว่าง / ทึบเต็ม = ปกติ / ใสหมด = มองไม่เห็น
    #    ต้องระวัง: พิกเซลที่ใสหมดต้องเป็นสีดำ (0,0,0) แบบในรูปเทมเพลต — ถ้ามีสีค้าง (เช่นเทา) จะโผล่เป็นสีเทาบังโมเดล
    #    (ทดสอบในเกมแล้ว) -> ในแพ็กโปรแกรมทำพิกเซลใสหมดให้เป็นสีดำให้ (ไฟล์รูปของผู้ใช้ไม่ถูกแก้)
    #    มีไฟล์ <ชื่อ>_mer.png ด้วย -> ใส่ texture_set ให้ (เรืองแสงใน RTX / Vibrant Visuals) แบบเทมเพลต
    if cfg["glow_alpha"]:
        semi = _semi_alpha_count(tex_bytes)
        files[f"RP/{tex_path}.png"] = _clear_transparent(tex_bytes)
        rep.append({"level": "fix", "msg": f"✨ เรืองแสง (entity_emissive_alpha แบบเทมเพลต): พิกเซลกึ่งใส {semi} จุดจะเรืองแสง"
                                           + ("" if semi else " (ยังไม่มี: ใน Blockbench ใช้ยางลบ opacity ~239 ตรงตา แบบในคลิป)")})
        try:
            import imaging
            holes = _erased_holes(imaging.load(tex_bytes))
        except Exception:
            holes = None
        if holes is not None:                             # บอกให้รู้เฉย ๆ ไม่แก้รูปให้
            rep.append({"level": "warn", "msg": f"พบรูในหน้าที่ลบหมด {int(holes.sum())} จุด (เช่นตาที่ลบด้วย opacity 255) — "
                                                "ตรงนั้นสีหายแล้ว จะไม่เรืองแสง: วาดสีกลับแล้วลบใหม่ด้วย opacity ~239"})
        mer = item.texture and next((p for p in (item.texture.with_name(item.texture.stem + "_mer.png"),
                                                 item.texture.with_name(item.texture.stem + ".mer.png")) if p.exists()), None)
        if mer:
            files[f"RP/{tex_path}_mer.png"] = mer.read_bytes()
            files[f"RP/{tex_path}.texture_set.json"] = {"format_version": "1.16.100", "minecraft:texture_set": {
                "color": item.id, "metalness_emissive_roughness": f"{item.id}_mer"}}
            rep.append({"level": "info", "msg": f"พบ {mer.name} -> ใส่ texture_set (เรืองแสงในโหมดกราฟิกสวย)"})
    elif _semi_alpha_count(tex_bytes) > 20:
        rep.append({"level": "info", "msg": "รูปมีพิกเซลกึ่งใส — ถ้าตั้งใจให้ตรงนั้นเรืองแสง เปิด ✨ เรืองแสง (แท็บ ค่าไอเทม)"})
    # ชิ้นที่ไม่มีรูป -> โมเดลแยก วาดบนตัวผู้เล่นด้วยสกินของเขา ตอนใส่ไอเทมนี้
    if skin_bones and item.info["group"] == "armor":
        sid = f"geometry.{ns}.{item.id}.skin"
        res["skin_part"] = {"key": f"aw_sk_{item.id}", "geo": sid, "tag": f"{ns}:skin_{item.id}",
                            "slot": item.info["slot"], "groups": None}
        if cfg["skin_follow_armor"]:
            # ชิ้นสกิน "เปลี่ยนตามเกราะที่ใส่": แยกกลุ่มตามส่วนของตัว + ทำชุดที่ UV ตรงกับรูปเกราะของเกม (ดู armorfollow.py)
            docs, groups = AF.make(sid, skin_bones, lambda i, b, w, h: _geo_file(i, b, w, h, "1.16.0"))
            files[f"RP/models/entity/{ns}/{item.id}.skin.geo.json"] = {"format_version": "1.16.0",
                                                                      "minecraft:geometry": docs}
            res["skin_part"]["groups"] = groups
            rep.append({"level": "fix", "msg": "ชิ้นที่ไม่มีรูป -> ใช้สกินของผู้เล่นเอง (สีตามสกินที่ใส่อยู่) · "
                                               "ตอนใส่เกราะของเกมทับ จะเปลี่ยนเป็นลายเกราะนั้นเอง "
                                               f"({', '.join(groups)}) — ปิดได้ที่ skin_follow_armor"})
        else:
            files[f"RP/models/entity/{ns}/{item.id}.skin.geo.json"] = _geo_file(sid, skin_bones, 64, 64, "1.16.0")
            rep.append({"level": "fix", "msg": "ชิ้นที่ไม่มีรูป -> ใช้สกินของผู้เล่นเอง (สีตามสกินที่ใส่อยู่) ตอนใส่ชิ้นนี้"})
    elif skin_bones:
        rep.append({"level": "warn", "msg": "ชิ้นที่ไม่มีรูปใช้ได้กับของที่ใส่ (หมวก/เสื้อ/กางเกง/รองเท้า) และตู้เสื้อผ้า — อาวุธจะไม่เห็นชิ้นนี้"})

    # ไอคอน: ไฟล์ของผู้ใช้ > ไอคอนที่เว็บถ่ายให้ > รูปสำรอง
    icon_bytes = None
    for src, cand in (("file", item.icon), ("auto", DATA / "icons" / f"{ns}_{item.id}.png")):
        if cand and Path(cand).exists():
            b = Path(cand).read_bytes()
            if png_size(b):
                icon_bytes = b
                res["icon_source"] = src
                break
            rep.append({"level": "warn", "msg": f"ไอคอน {Path(cand).name} ไม่ใช่ PNG — ใช้รูปสำรอง"})
    if icon_bytes is None:
        res["icon_source"] = "fallback"
        icon_bytes = fallback_icon(item.info["icon"])
        rep.append({"level": "info", "msg": "ยังไม่มีไอคอน -> ใช้รูปสำรองไปก่อน (เปิดดูโมเดลในเว็บ แล้วกด "
                                           "'ใช้มุมนี้เป็นไอคอน' หรือวางไฟล์ " + item.geo.stem + ".icon.png)"})
    icon_path = f"textures/{ns}/icons/{item.id}"
    files[f"RP/{icon_path}.png"] = icon_bytes
    res["icon_texture"] = icon_path

    # --- อนิเมชั่น + เงื่อนไข ---
    anim_doc = {}
    anim_map = {}
    animate = []
    mirror_var = "v.aw_mirror"
    for short, (full, data) in fixed.items():
        use, cond = A.play_condition(cfg["animations"].get(short, "always"))
        mode = cfg["animations"].get(short, "always")
        if use and cond is None and mode.lower() not in A.PLAY_MODES:
            rep.append({"level": "warn", "msg": f"animations.{short}: molang '{mode}' มีเครื่องหมายต้องห้าม "
                                                f"(\" \\ {{ }}) -> เล่นตลอดแทน"})
        if not use:
            continue
        anim_doc[full] = data
        anim_map[short] = full
        if mirror:
            anim_doc[full + "_m"] = A.mirror_animation(data)
            anim_map[short + "_m"] = full + "_m"
            animate.append({short: f"!{mirror_var}" + (f" && ({cond})" if cond else "")})
            animate.append({short + "_m": mirror_var + (f" && ({cond})" if cond else "")})
        else:
            animate.append({short: cond} if cond else short)
    pre_anim = []
    if item.info["group"] == "weapon":
        hand = kind_bone
        roots = _root_item_bones(bones, hand)
        generated = []
        for view, cond in (("first_person", "c.is_first_person"), ("third_person", "!c.is_first_person")):
            generated.append(("aw_" + view, A.adjust_animation(roots, cfg[view]["position"],
                                                               cfg[view]["rotation"]), cond, view))
        blk = cfg["block"]
        if blk["enabled"]:
            # ท่ายกโล่: เล่นตอนย่อตัว / ตอนกดคลิกขวาค้าง (มือหลัก)
            conds = []
            if blk["when"] in ("sneak", "both"):
                conds.append("c.owning_entity->q.is_sneaking")
            if blk["when"] in ("use", "both"):
                conds.append("(c.item_slot == 'main_hand' && c.owning_entity->q.is_using_item)")
            pre_anim.append(f"v.aw_block = {' || '.join(conds)};")
            pose = A.adjust_animation(roots, blk["pose"]["position"], blk["pose"]["rotation"])
            generated.append(("aw_block", pose, "v.aw_block", "ย่อตัว/ยกโล่"))
        for name, adj, cond, label in generated:
            if not adj:
                continue
            res["preview"]["animations"][name] = adj
            res["preview"]["anim_modes"][name] = f"อัตโนมัติ ({label})"
            full = f"animation.{ns}.{item.id}.{name}"
            anim_doc[full] = adj
            anim_map[name] = full
            if mirror:
                anim_doc[full + "_m"] = A.mirror_animation(adj)
                anim_map[name + "_m"] = full + "_m"
                animate.append({name: f"!{mirror_var} && {cond}"})
                animate.append({name + "_m": f"{mirror_var} && {cond}"})
            else:
                animate.append({name: cond})
    # --- หัวสมูท + ผมแกว่ง (หมวก) — ลำดับใน animate สำคัญ: ตัวเก็บค่าก่อน แล้วค่อยตัวหมุน ---
    if item.kind == "helmet":
        for short, full, data in _head_motion(item, cfg, name_map, valid, ns, rep, res):
            anim_doc[full] = data
            anim_map[short] = full
            animate.append(short)
    for short, full, data in _chain_motion(cfg, bones, name_map, ns, item, rep, res):
        anim_doc[full] = data
        anim_map[short] = full
        animate.append(short)
        if short.startswith("aw_hs_"):           # ตัวเก็บค่าหน่วง: ไม่ใช่ท่าให้ดู
            continue
        res["preview"]["animations"][short] = data
        res["preview"]["anim_modes"][short] = ("อัตโนมัติ (ตากระพริบ)" if short in ("aw_blink", "aw_eye")
                                               else "อัตโนมัติ (ผมฟิสิกส์)")
    if anim_doc:
        # อนิเมชั่นที่สร้างจากเทมเพลต แยกไฟล์เหมือนแอดออนเทมเพลต (ssrskin = ตา / หน้าskin = ผมหน้า / หลังskin = ผมหลัง)
        split_files = {"aw_eye": "eye", "aw_cape": "hair_front", "aw_cape2": "hair_back",
                       "aw_hs_flap": "hair_state", "aw_hs_lat": "hair_state"}
        parts = {}
        for short, suffix in split_files.items():
            full = anim_map.get(short)
            if full and full in anim_doc and short.startswith("aw_") and res.get("chain", {}).get("template"):
                parts.setdefault(suffix, {})[full] = anim_doc.pop(full)
        for suffix, doc in parts.items():
            files[f"RP/animations/{ns}_{item.id}.{suffix}.animation.json"] = {"format_version": "1.8.0", "animations": doc}
        if parts:
            rep.append({"level": "info", "msg": "อนิเมชั่นจากเทมเพลตแยกไฟล์ใน RP/animations: "
                                                + ", ".join(f"{ns}_{item.id}.{s}.animation.json" for s in parts)})
        if anim_doc:
            files[f"RP/animations/{ns}_{item.id}.animation.json"] = {"format_version": "1.8.0",
                                                                      "animations": anim_doc}

    if free:
        return _free_wear(item, cfg, res, ns, full_id, geo_id, tex_path, anim_map, animate, blend_bones, conf)

    # --- attachable + render controller ---
    rc_id = f"controller.render.{ns}.{item.id}"
    geometry = {"default": geo_id}
    scripts = {}
    if item.info["group"] == "armor":
        if not cfg["show_in_hand"]:
            geometry["hidden"] = f"geometry.{ns}.empty"
            scripts["pre_animation"] = ["v.aw_in_hand = c.item_slot == 'main_hand' || c.item_slot == 'off_hand';"]
            rc_geo = "v.aw_in_hand ? Geometry.hidden : Geometry.default"
        else:
            rc_geo = "Geometry.default"
        if cfg["hide_skin_layer"]:
            scripts["parent_setup"] = f"v.{item.info['layer']} = 0.0;"
    else:
        if mirror:
            geometry["mirror"] = geo_id + ".mirror"
            other = "off_hand" if kind_bone == "rightArm" else "main_hand"
            scripts["pre_animation"] = [f"{mirror_var} = c.item_slot == '{other}';"] + pre_anim
            rc_geo = f"{mirror_var} ? Geometry.mirror : Geometry.default"
        else:
            rc_geo = "Geometry.default"
            if pre_anim:
                scripts["pre_animation"] = pre_anim
    if animate:
        scripts["animate"] = animate
    desc = {
        "identifier": full_id,
        # ✨ เรืองแสง = วัสดุเดียวกับเทมเพลต
        "materials": {"default": "entity_emissive_alpha" if cfg["glow_alpha"] else "entity_alphatest",
                      "enchanted": "entity_alphatest_glint",
                      **({"blend": "entity_alphablend"} if blend_bones else {})},
        "textures": {"default": tex_path, "enchanted": "textures/misc/enchanted_item_glint"},
        "geometry": geometry,
        "render_controllers": [rc_id],
    }
    if anim_map:
        desc["animations"] = anim_map
    if scripts:
        desc["scripts"] = scripts
    files[f"RP/attachables/{ns}_{item.id}.json"] = {"format_version": "1.10.0", "minecraft:attachable":
                                                    {"description": desc}}
    res["render_controller"] = (rc_id, {
        "geometry": rc_geo,
        # ตัวหลังชนะตัวหน้า: bone กึ่งใสใช้วัสดุโปร่งแสง (ไม่งั้นเกมทิ้งพิกเซลที่ใสเกินครึ่ง = ล่องหน)
        "materials": [{"*": "variable.is_enchanted ? Material.enchanted : Material.default"}]
                     + [{n: "Material.blend"} for n in blend_bones],
        "textures": ["Texture.default", "Texture.enchanted"],
    })
    files[f"BP/items/{ns}_{item.id}.json"] = _item_json(item, cfg, conf, full_id, res["icon_key"])
    if res.get("skin_part"):                              # tag ให้ตัวผู้เล่นรู้ว่าใส่ชิ้นนี้อยู่
        comps = files[f"BP/items/{ns}_{item.id}.json"]["minecraft:item"]["components"]
        comps.setdefault("minecraft:tags", {"tags": []})["tags"].append(res["skin_part"]["tag"])
    res["script"] = _script_entry(item, cfg)
    return res


# ─────────────────────────────────────────────────────────────
# [3] build ทั้งหมด
# ─────────────────────────────────────────────────────────────
def _manifests(conf, st, version, use_script, use_ui=False):
    name = conf["addon_name"]
    desc = conf["description"] or "Made with Auto Clothes V3"
    meta = {"authors": [conf["author"]]} if conf["author"] else None
    bp = {
        "format_version": 2,
        "header": {"name": f"{name} BP", "description": desc, "uuid": st["bp_header"], "version": version,
                   "min_engine_version": conf["min_engine_version"]},
        "modules": [{"type": "data", "uuid": st["bp_data"], "version": version}],
        "dependencies": [{"uuid": st["rp_header"], "version": version}],
    }
    if use_script:
        bp["modules"].append({"type": "script", "language": "javascript", "uuid": st["bp_script"],
                              "version": version, "entry": "scripts/index.js"})
        bp["dependencies"].append({"module_name": "@minecraft/server", "version": conf["script_api_version"]})
        if use_ui:                                   # เมนูตู้เสื้อผ้า
            bp["dependencies"].append({"module_name": "@minecraft/server-ui",
                                       "version": conf.get("script_ui_version") or "2.0.0"})
    rp = {
        "format_version": 2,
        "header": {"name": f"{name} RP", "description": desc, "uuid": st["rp_header"], "version": version,
                   "min_engine_version": conf["min_engine_version"]},
        "modules": [{"type": "resources", "uuid": st["rp_module"], "version": version}],
        "dependencies": [{"uuid": st["bp_header"], "version": version}],
    }
    if meta:
        bp["metadata"] = meta
        rp["metadata"] = dict(meta)
    return bp, rp


def _write(base, rel, content):
    path = base / rel
    if isinstance(content, (bytes, bytearray)):
        write_bytes(path, content)
    elif isinstance(content, str):
        write_text(path, content)
    else:
        write_json(path, content)


def verify(bp, rp, no_attachable=()):
    """[4] ตรวจแพ็กที่สร้างเสร็จ: JSON อ่านได้ / ไฟล์ที่อ้างถึงมีจริง — คืนรายการ error"""
    errs = []
    no_attachable = set(no_attachable)
    geos, anims_ids, rcs = set(), set(), set()
    for f in list(bp.rglob("*.json")) + list(rp.rglob("*.json")):
        try:
            json.loads(f.read_text("utf-8"))
        except (OSError, ValueError) as e:
            errs.append(f"{f.name}: JSON เสีย ({e})")
    for f in (rp / "models").rglob("*.json"):
        for g in json.loads(f.read_text("utf-8")).get("minecraft:geometry", []):
            geos.add(g["description"]["identifier"])
    for f in (rp / "animations").rglob("*.json") if (rp / "animations").exists() else []:
        anims_ids.update(json.loads(f.read_text("utf-8")).get("animations", {}).keys())
    for f in (rp / "render_controllers").rglob("*.json") if (rp / "render_controllers").exists() else []:
        rcs.update(json.loads(f.read_text("utf-8")).get("render_controllers", {}).keys())
    tex_data = {}
    itf = rp / "textures" / "item_texture.json"
    if itf.exists():
        tex_data = json.loads(itf.read_text("utf-8")).get("texture_data", {})
    attach_ids = set()
    for f in (rp / "attachables").rglob("*.json") if (rp / "attachables").exists() else []:
        d = json.loads(f.read_text("utf-8"))["minecraft:attachable"]["description"]
        attach_ids.add(d["identifier"])
        for gid in d["geometry"].values():
            if gid not in geos:
                errs.append(f"{f.name}: ไม่พบโมเดล {gid}")
        tex = d["textures"]["default"]
        if not (rp / (tex + ".png")).exists():
            errs.append(f"{f.name}: ไม่พบรูป {tex}.png")
        for aid in d.get("animations", {}).values():
            if aid not in anims_ids:
                errs.append(f"{f.name}: ไม่พบอนิเมชั่น {aid}")
        for rc in d["render_controllers"]:
            if rc not in rcs:
                errs.append(f"{f.name}: ไม่พบ render controller {rc}")
    item_ids = set()
    for f in (bp / "items").rglob("*.json") if (bp / "items").exists() else []:
        it = json.loads(f.read_text("utf-8"))["minecraft:item"]
        iid = it["description"]["identifier"]
        if iid in item_ids:
            errs.append(f"ไอเทม ID ซ้ำ: {iid}")
        item_ids.add(iid)
        icon = it["components"].get("minecraft:icon")
        if isinstance(icon, str):
            if icon not in tex_data:
                errs.append(f"{f.name}: ไอคอน '{icon}' ไม่มีใน item_texture.json")
            elif not (rp / (tex_data[icon]["textures"] + ".png")).exists():
                errs.append(f"{f.name}: ไม่พบรูปไอคอน")
        if iid not in attach_ids and iid not in no_attachable:
            errs.append(f"{f.name}: ไม่มี attachable ของ {iid} (โมเดลจะไม่โชว์)")
    man = json.loads((bp / "manifest.json").read_text("utf-8"))
    if any(m["type"] == "script" for m in man["modules"]):
        for js in ("index.js", "main.js", "items_data.js"):
            if not (bp / "scripts" / js).exists():
                errs.append(f"ไม่พบ scripts/{js}")
    # ตู้เสื้อผ้า: ทุกอย่างที่ player.entity.json อ้างถึงต้องมีจริง
    pe = rp / "entity" / "player.entity.json"
    if pe.exists():
        d = json.loads(pe.read_text("utf-8"))["minecraft:client_entity"]["description"]
        for k, gid in d.get("geometry", {}).items():
            if k.startswith(("wd_", "aw_sk_", "aw_wsk_", "fw_")) and gid not in geos:
                errs.append(f"ตู้เสื้อผ้า: ไม่พบโมเดล {gid}")
        for k, tex in d.get("textures", {}).items():
            if k.startswith(("wd_", "fw_")) and not (rp / (tex + ".png")).exists():
                errs.append(f"ตู้เสื้อผ้า: ไม่พบรูป {tex}.png")
        for k, aid in d.get("animations", {}).items():
            if k.startswith(("wd_", "fw_")) and aid not in anims_ids:
                errs.append(f"ตู้เสื้อผ้า: ไม่พบอนิเมชั่น {aid}")
        for e in d.get("render_controllers", []):
            for rc in (e if isinstance(e, dict) else {e: 1}):
                if (".wd_" in rc or ".aw_sk_" in rc or ".aw_wsk_" in rc or ".fw_" in rc) and rc not in rcs:
                    errs.append(f"ตู้เสื้อผ้า: ไม่พบ render controller {rc}")
        # มีชุดในตู้ (ใช้ property) -> ต้องมี player ฝั่ง BP ที่ประกาศ property ด้วย
        if "q.property(" in pe.read_text("utf-8") and not (bp / "entities" / "player.json").exists():
            errs.append("ตู้เสื้อผ้า: ไม่มี BP/entities/player.json")
        elif (bp / "entities" / "player.json").exists():
            # (V3) property ทุกตัวที่ฝั่ง RP อ่าน ต้องประกาศไว้ใน BP player (ไม่งั้นค่าเป็น 0 ตลอด / content log ฟ้อง)
            declared = json.loads((bp / "entities" / "player.json").read_text("utf-8"))["minecraft:entity"][
                "description"].get("properties", {})
            for prop in sorted(set(re.findall(r"q\.property\('([^']+)'\)", pe.read_text("utf-8")))):
                if prop not in declared:
                    errs.append(f"ไม่ได้ประกาศ property {prop} ใน BP/entities/player.json")
    return errs


def find_com_mojang(conf):
    if conf.get("minecraft_folder"):
        p = Path(conf["minecraft_folder"])
        return p if p.is_dir() else None
    for p in (Path(os.environ.get("APPDATA", "")) / "Minecraft Bedrock" / "Users" / "Shared" / "games" / "com.mojang",
              Path(os.environ.get("LOCALAPPDATA", "")) / "Packages" / "Microsoft.MinecraftUWP_8wekyb3d8bbwe" /
              "LocalState" / "games" / "com.mojang"):
        if p.is_dir():
            return p
    return None


def install_dev(conf):
    """ก๊อปแพ็กไปโฟลเดอร์ development ของเกม (เปิดโลกใหม่/ออกเข้าโลกแล้วเห็นของใหม่ทันที)"""
    cm = find_com_mojang(conf)
    if not cm:
        raise RuntimeError("หาโฟลเดอร์ com.mojang ของเกมไม่เจอ — ใส่ที่อยู่ใน config.json ช่อง minecraft_folder")
    out = output_dir(conf)
    done = []
    for side, sub in (("BP", "development_behavior_packs"), ("RP", "development_resource_packs")):
        src = out / pack_folder_name(conf, side)
        if not src.is_dir():
            raise RuntimeError("ยังไม่มีแอดออน — กด build ก่อน")
        dst = cm / sub / pack_folder_name(conf, side)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst)
        done.append(str(dst))
    log.info("ติดตั้งลงเกมแล้ว: %s", " | ".join(done))
    return done


def _remove_stale_outputs(out, keep_dirs, mcaddon, uuids):
    """เปลี่ยนชื่อแอดออนแล้ว -> ลบโฟลเดอร์/ไฟล์ .mcaddon ชื่อเก่าใน output (เฉพาะของแอดออนนี้)"""
    for p in out.iterdir():
        if p.is_dir() and p.name not in keep_dirs:
            m = load_json_safe(p / "manifest.json", None)
            if isinstance(m, dict) and isinstance(m.get("header"), dict) and m["header"].get("uuid") in uuids:
                shutil.rmtree(p, ignore_errors=True)
                log.info("ลบแพ็กชื่อเก่าใน output: %s", p.name)
        elif p.is_file() and p.suffix == ".mcaddon" and p.name != mcaddon.name:
            try:
                p.unlink()
                log.info("ลบไฟล์ชื่อเก่าใน output: %s", p.name)
            except OSError:
                pass


def build(reason="manual"):
    """สร้างแอดออนใหม่ทั้งหมด — คืน summary"""
    with BUILD_LOCK:
        t0 = time.time()
        conf = load_config()
        ns = conf["namespace"]
        models = models_dir(conf)
        out = output_dir(conf)
        models.mkdir(parents=True, exist_ok=True)
        items, scan_warns = scan_items(models)
        for it in items:
            try:
                ensure_config(it)
            except OSError as e:
                scan_warns.append(f"สร้างไฟล์ตั้งค่า {it.config_path.name} ไม่ได้: {e}")

        mcaddon = out / (pack_folder_name(conf, "").strip() + ".mcaddon")
        backup.snapshot(models, reason, mcaddon=mcaddon, keep=conf["keep_backups"])

        results = {}
        for it in items:
            try:
                results[it.id] = analyze_item(it, conf)
            except Exception as e:                            # กันโปรแกรมล่มเพราะไฟล์แปลก ๆ
                log.exception("ไอเทม %s พัง", it.id)
                results[it.id] = {"id": it.id, "full_id": f"{ns}:{it.id}", "kind": it.kind, "rel": it.rel,
                                  "kind_label": it.info["label"], "group": it.info["group"],
                                  "type_label": it.type_label, "name": it.id, "config": str(it.config_path),
                                  "status": "error", "files": {}, "preview": None, "script": None,
                                  "report": [{"level": "error", "msg": f"เกิดข้อผิดพลาดภายใน: {e}"}]}

        # ตู้เสื้อผ้า
        wd_items, wd_warns = wardrobe.scan(models)
        scan_warns.extend(wd_warns)
        wd_results = {}
        for it in wd_items:
            try:
                wardrobe.ensure_settings(it)
                wd_results[it.id] = wardrobe.analyze(it, conf)
            except Exception as e:
                log.exception("ตู้เสื้อผ้า %s พัง", it.id)
                wd_results[it.id] = {"id": it.id, "cat": it.cat, "cat_label": wardrobe.CATS[it.cat]["label"],
                                     "rel": it.rel, "name": it.stem, "status": "error", "files": {},
                                     "preview": None, "render": None, "anims": {},
                                     "settings_path": str(it.settings), "folder": str(it.folder),
                                     "report": [{"level": "error", "msg": f"เกิดข้อผิดพลาดภายใน: {e}"}]}

        ready = [r for r in results.values() if r["status"] in ("ok", "warn") and r["files"]]
        st = load_state()
        # (V3) ของที่ "กดแล้วใส่เลย": เลขประจำชิ้นในแต่ละช่อง (คงที่ข้าม build แบบตู้เสื้อผ้า) -> property {ns}:fw_<ช่อง>
        free_idx = st.setdefault("free_index", {})
        free_list = []
        for r in ready:
            fw = r.get("free")
            if not fw:
                continue
            m = free_idx.setdefault(fw["slot"], {})
            if r["id"] not in m:
                m[r["id"]] = max(m.values(), default=0) + 1
            fw.update(id=r["id"], prop=f"{ns}:fw_{fw['slot']}", value=m[r["id"]], name=r["name"])
            fw["cond"] = f"q.is_alive && q.property('{fw['prop']}') == {fw['value']}"
            free_list.append(fw)
        version = [1, 0, st["build"] + 1]
        stage = out / "_building"
        shutil.rmtree(stage, ignore_errors=True)
        bp = stage / pack_folder_name(conf, "BP")
        rp = stage / pack_folder_name(conf, "RP")
        summary = {"time": time.time(), "reason": reason, "ok": False, "items": len(items),
                   "built": len(ready), "errors": [], "scan_warnings": scan_warns, "version": version,
                   "mcaddon": None, "seconds": 0}
        try:
            # ไฟล์ของแต่ละไอเทม
            for r in ready:
                for rel, content in r["files"].items():
                    side, sub = rel.split("/", 1)
                    _write(bp if side == "BP" else rp, sub, content)
            # ซ่อนส่วนของตัวผู้เล่น: ไอเทมที่ใส่อยู่ในช่องเกราะช่องไหนก็ได้ มี tag hide_<ส่วน>
            slots, free_hide = {}, {}
            for r in ready:
                for p in r.get("hide_parts") or []:
                    if r.get("free"):                                  # กดแล้วใส่เลย: เช็ค property แทนช่องเกราะ
                        free_hide.setdefault(p, []).append(r["free"]["cond"])
                    else:
                        slots.setdefault(p, set()).add(KINDS[r["kind"]]["slot"])
            hide = {p: HP.item_condition(ns, p, s) for p, s in slots.items()}
            hide = HP.merge(hide, {p: " || ".join(c) for p, c in free_hide.items()})
            # ตู้เสื้อผ้า -> player ของเกม + ไอเทมเปิดเมนู
            parts = []                                                 # ชิ้นที่ใช้สกินผู้เล่น
            for r in ready:
                if r.get("skin_part"):
                    p = dict(r["skin_part"])
                    if r.get("free"):
                        p["cond"] = r["free"]["cond"]
                    parts.append(p)
            # (V3) ปิดตู้เสื้อผ้า = ไม่ใส่ชุดในตู้ (ไม่มีไอเทมตู้/เมนู) — ชิ้นสกินของไอเทม + ของที่กดแล้วใส่เลย ยังทำ player ให้
            use_wd = conf.get("use_wardrobe", True)
            summary["use_wardrobe"] = use_wd
            if not use_wd and wd_results:
                summary["scan_warnings"].append(f"ปิดตู้เสื้อผ้าอยู่ — ชุด {len(wd_results)} ชุดไม่ได้ใส่ในแอดออน "
                                                "(เปิดได้ที่แท็บ 👗 ตู้เสื้อผ้า)")
            wd_data = wardrobe.build(list(wd_results.values()) if use_wd else [], conf, st, bp, rp, _write, hide=hide,
                                     parts=parts, free=free_list)
            if wd_data:
                hide = wd_data.pop("hide_conds", hide)            # รวมของตู้เสื้อผ้าแล้ว (ไม่ใส่ในสคริปต์)
                if not wd_data["categories"]:                     # แค่ชิ้นสกินของไอเทม ไม่มีชุดในตู้ -> ไม่ต้องมีเมนู
                    wd_data = None
            if hide:
                van = vanilla.load(conf)["player.render_controllers.json"]["render_controllers"]
                write_json(rp / "render_controllers" / "player.render_controllers.json", HP.override(van, hide))
            tex_data = {r["icon_key"]: {"textures": r["icon_texture"]} for r in ready}
            if wd_data:
                write_json(bp / "items" / f"{ns}_wardrobe.json", wardrobe.item_json(conf))
                write_bytes(rp / "textures" / ns / "wardrobe" / "_menu.png", fallback_icon("wardrobe", (190, 30, 45)))
                tex_data[f"{ns}_wardrobe"] = {"textures": f"textures/{ns}/wardrobe/_menu"}
                summary["wardrobe"] = sum(len(c["options"]) for c in wd_data["categories"])
            # ไฟล์รวม
            use_script = any(r.get("script") for r in ready) or bool(wd_data) or bool(free_list)
            summary["free"] = len(free_list)
            bpm, rpm = _manifests(conf, st, version, use_script, use_ui=bool(wd_data))
            write_json(bp / "manifest.json", bpm)
            write_json(rp / "manifest.json", rpm)
            icon = settings.current_pack_icon()          # ไอคอนที่ตั้งในเว็บ (ไม่มี = รูปเริ่มต้น)
            write_bytes(bp / "pack_icon.png", icon)
            write_bytes(rp / "pack_icon.png", icon)
            write_json(rp / "textures" / "item_texture.json", {
                "resource_pack_name": ns, "texture_name": "atlas.items", "texture_data": tex_data})
            write_json(rp / "render_controllers" / f"{ns}.render_controllers.json", {
                "format_version": "1.8.0",
                "render_controllers": {r["render_controller"][0]: r["render_controller"][1] for r in ready
                                       if r.get("render_controller")}})
            write_json(rp / "models" / "entity" / ns / "_empty.geo.json", {
                "format_version": "1.12.0", "minecraft:geometry": [{
                    "description": {"identifier": f"geometry.{ns}.empty", "texture_width": 16,
                                    "texture_height": 16, "visible_bounds_width": 1, "visible_bounds_height": 1,
                                    "visible_bounds_offset": [0, 0, 0]},
                    "bones": [{"name": f"{ns}_empty", "pivot": [0, 0, 0]}]}]})
            write_text(rp / "texts" / "en_US.lang", "\n".join(
                [f"pack.name={conf['addon_name']} RP", f"pack.description={conf['description']}"]) + "\n")
            write_json(rp / "texts" / "languages.json", ["en_US"])
            if use_script:
                data = {r["full_id"]: r["script"] for r in ready if r.get("script")}
                free_js = {f"{ns}:{f['id']}": {"prop": f["prop"], "value": f["value"], "name": f["name"]} for f in free_list}
                write_text(bp / "scripts" / "items_data.js",
                           "// สร้างอัตโนมัติจาก *.item.json — ห้ามแก้ตรงนี้\nexport const ITEMS = "
                           + json.dumps(data, ensure_ascii=False, indent=2) + ";\n"
                           + f"export const NS = {json.dumps(ns)};\n"
                           + "// (V3) ของที่กดแล้วใส่เลย (ไม่เปลืองช่องเกราะ): ID -> property ของช่อง + เลขของชิ้น\n"
                           + "export const FREE = " + json.dumps(free_js, ensure_ascii=False, indent=2) + ";\n")
                shutil.copy2(APP / "templates" / "main.js", bp / "scripts" / "main.js")
                entry = ['import "./main.js";']
                if wd_data:
                    write_text(bp / "scripts" / "wardrobe_data.js",
                               "// สร้างอัตโนมัติจากตู้เสื้อผ้า — ห้ามแก้ตรงนี้\nexport const WD = "
                               + json.dumps(wd_data, ensure_ascii=False, indent=2) + ";\n")
                    shutil.copy2(APP / "templates" / "wardrobe.js", bp / "scripts" / "wardrobe.js")
                    entry.append('import "./wardrobe.js";')
                write_text(bp / "scripts" / "index.js", "// สร้างอัตโนมัติ\n" + "\n".join(entry) + "\n")

            errs = verify(bp, rp, no_attachable={f"{ns}:wardrobe"} | {f"{ns}:{f['id']}" for f in free_list})
            if errs:
                summary["errors"] = errs
                raise RuntimeError("ตรวจแพ็กไม่ผ่าน: " + "; ".join(errs[:5]))

            # ผ่าน -> แทนที่ของเดิม
            out.mkdir(parents=True, exist_ok=True)
            for src in (bp, rp):
                dst = out / src.name
                if dst.exists():
                    old = out / f"_old_{int(time.time())}_{src.name}"
                    try:
                        os.replace(dst, old)
                    except OSError:
                        shutil.rmtree(dst, ignore_errors=True)
                        old = None
                    if old:
                        shutil.rmtree(old, ignore_errors=True)
                if dst.exists():                      # ลบไม่หมด (ไฟล์ถูกล็อก) -> ก๊อปทับ
                    shutil.copytree(src, dst, dirs_exist_ok=True)
                else:
                    os.replace(src, dst)
            tmp_zip = mcaddon.with_name(mcaddon.name + ".tmp")
            with zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as z:
                for side in ("BP", "RP"):
                    base = out / pack_folder_name(conf, side)
                    for f in sorted(base.rglob("*")):
                        if f.is_file():
                            z.write(f, f"{base.name}/{f.relative_to(base).as_posix()}")
            os.replace(tmp_zip, mcaddon)
            _remove_stale_outputs(out, {bp.name, rp.name}, mcaddon, {st["bp_header"], st["rp_header"]})
            st["build"] += 1
            write_json(STATE_FILE, st)
            summary["ok"] = True
            summary["mcaddon"] = str(mcaddon)
            if conf.get("install_dev_packs"):
                try:
                    install_dev(conf)
                    summary["installed"] = True
                except Exception as e:
                    summary["scan_warnings"].append(f"ติดตั้งลงเกมไม่สำเร็จ: {e}")
        except Exception as e:
            if not summary["errors"]:
                summary["errors"] = [str(e)]
            log.error("build ไม่สำเร็จ (แอดออนเดิมยังอยู่ ไม่พัง): %s", e)
        finally:
            shutil.rmtree(stage, ignore_errors=True)

        summary["seconds"] = round(time.time() - t0, 2)
        counts = {s: sum(1 for r in results.values() if r["status"] == s) for s in ("ok", "warn", "error",
                                                                                   "disabled")}
        summary["counts"] = counts
        LAST["results"] = results
        LAST["wardrobe"] = wd_results
        LAST["summary"] = summary
        light = {k: {kk: vv for kk, vv in v.items() if kk not in ("files", "preview")} for k, v in results.items()}
        wlight = {k: {kk: vv for kk, vv in v.items() if kk not in ("files", "preview", "anims", "render",
                                                                   "glow_preview")}
                  for k, v in wd_results.items()}
        write_json(LAST_BUILD_FILE, {"summary": summary, "results": light, "wardrobe": wlight})
        if summary["ok"]:
            log.info("build เสร็จ v%s: ใส่ได้ %d/%d ชิ้น (ok %d, เตือน %d, พัง %d, ปิด %d) ใช้เวลา %.2f วิ [%s]",
                     ".".join(map(str, version)), len(ready), len(items), counts["ok"], counts["warn"],
                     counts["error"], counts["disabled"], summary["seconds"], reason)
        for w in scan_warns:
            log.warning(w)
        for r in results.values():
            for x in r["report"]:
                if x["level"] == "error":
                    log.warning("[%s] %s", r["rel"], x["msg"])
        return summary


def item_kinds_help():
    return {k: v["label"] for k, v in KINDS.items()}
