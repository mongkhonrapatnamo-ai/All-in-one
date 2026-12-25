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
import copy
import os
import shutil
import threading
import time
import uuid
import zipfile
from pathlib import Path

import anims as A
import armorfollow as AF
import armorhide as AH
import neckfollow as NF
import backup
import bbmodel
import chainphys as CP
import chestbounce as CB
import chestfit as CF
import codelock
import geometry as G
import hairv2 as HV2
import hideparts as HP
import settings
import vanilla
import smoothhead as SH
import wardrobe
from common import (APP, DATA, SANDBOX, blank_texture, fallback_icon, load_config, load_json_safe, log, make_png, models_dir,
                    output_dir, png_size, write_bytes, write_json, write_text)
from items import KINDS, ensure_config, load_item_config, scan_items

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


def _blank_skin_parts(tex_bytes):
    """ชุดแบบสกิน: ส่วนไหนของรูปใสทั้งหมด (ไม่ได้วาด) -> {"head", "arms", ...}"""
    try:
        import imaging
        if not imaging.OK or not tex_bytes:
            return set()
        cov = imaging.skin_coverage(imaging.load(tex_bytes))
    except Exception:
        return set()
    out = set()
    if cov.get("head", 1) < 0.02:
        out.add("head")
    if cov.get("body", 1) < 0.02:
        out.add("body")
    if max(cov.get("rightArm", 1), cov.get("leftArm", 1)) < 0.02:
        out.add("arms")
    if max(cov.get("rightLeg", 1), cov.get("leftLeg", 1)) < 0.02:
        out.add("legs")
    return out


# ส่วนของตัว -> bone หลักของผู้เล่น (ใช้ตอน "ตู้เสื้อผ้าชนะ": ใส่ชุดในตู้ส่วนไหน ซ่อนส่วนนั้นของไอเทม)
PART_BONES = {"head": ("head",), "body": ("body",), "arms": ("rightArm", "leftArm"), "legs": ("rightLeg", "leftLeg")}


def part_subtrees(bones):
    """{"head": [bone ทุกตัวในส่วนหัว], ...}  ส่วนตัว (body) ไม่รวมหัว/แขนที่เป็นลูกของมัน"""
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b)
    roots = {n: p for p, ns in PART_BONES.items() for n in ns}
    out = {}
    for b in bones:
        part = roots.get(b["name"])
        if not part:
            continue
        stack = [b]
        while stack:
            x = stack.pop()
            out.setdefault(part, []).append(x["name"])
            stack.extend(k for k in kids.get(x["name"], []) if k["name"] not in roots)
    return out


def parts_with_content(bones):
    """ส่วนของตัวที่โมเดลนี้มีชิ้นอยู่จริง (ลูกบาศก์/mesh/ชิ้นที่ใช้สกิน)"""
    by = {b["name"]: b for b in bones}

    def has(n):
        b = by[n]
        return bool(b.get("cubes") or b.get("poly_mesh") or b.get("skin_cubes") or b.get("skin_poly_mesh"))
    return {p for p, names in part_subtrees(bones).items() if any(has(n) for n in names)}


def _apply_wardrobe_priority(ready, wd_results, ns, st, cover_rcs):
    """ตู้เสื้อผ้าชนะ: ใส่ชุดในตู้ (หมวดชนิดหัว/ชุด) ส่วนไหน -> ไอเทมเกราะซ่อนส่วนนั้น (ไม่วาดทับกัน)
    ทำที่ตัวควบคุมการวาดของ attachable (part_visibility) เช็กเลขชุดที่ใส่อยู่จาก property ของผู้เล่น
    (เจอในคลิป 6 พ.ย. 2026: แขนบานในตู้ + ชุดขาวของไอเทม วาดทับกันเละ)"""
    idx = st.get("wardrobe_index", {})
    conds = {}
    for w in wd_results.values():
        if w.get("status") not in ("ok", "warn") or not w.get("render"):
            continue
        n = idx.get(w["cat"], {}).get(w["id"])
        if not n:
            continue
        c = f"c.owning_entity->q.property('{wardrobe._prop(ns, w['cat'])}') == {n}"
        for p in w.get("covers") or []:
            conds.setdefault(p, []).append(c)
    if not conds:
        return []
    done = []
    for r in ready:
        if r.get("group") != "armor" or not r.get("render_controller") or not (r.get("preview") or {}).get("bones"):
            continue
        vis = []
        hidden_parts = []
        pre_lines = []
        for p, names in part_subtrees(r["preview"]["bones"]).items():
            if p in conds:
                # ตัวควบคุมการวาดอ่าน c.owning_entity ไม่ได้ (เกมฟ้อง error: unknown variable context.owning_entity — ทดสอบแล้ว)
                #   -> คำนวณใน pre_animation ของ attachable เก็บไว้ในตัวแปร แล้วให้ part_visibility อ่านตัวแปร
                var = f"v.aw_wdh_{p}"
                pre_lines.append(f"{var} = {' || '.join(conds[p])};")
                vis += [{n: f"!{var}"} for n in names]
                hidden_parts.append(p)
        if not vis:
            continue
        att = r["files"].get(f"RP/attachables/{ns}_{r['id']}.json")
        if not att:
            continue
        sc = att["minecraft:attachable"]["description"].setdefault("scripts", {})
        pre = sc.setdefault("pre_animation", [])
        if isinstance(pre, str):
            pre = sc["pre_animation"] = [pre]
        pre[:] = [x for x in pre if not x.startswith("v.aw_wdh_")] + pre_lines
        r.setdefault("_rewrite", []).append(f"RP/attachables/{ns}_{r['id']}.json")   # เขียนไฟล์นี้ใหม่ (เขียนไปแล้วรอบแรก)
        r["render_controller"][1]["part_visibility"] = merge_vis(r["render_controller"][1].get("part_visibility"), vis)
        prefix = f"controller.render.{ns}.{r['id']}.cv_"
        for k, v in cover_rcs.items():                  # ชิ้นนูนนอกเกราะของไอเทมเดียวกัน ก็ซ่อนตาม
            if k.startswith(prefix):
                v["part_visibility"] = merge_vis(v.get("part_visibility"), vis)
        r["report"].append({"level": "fix", "msg": "👗 ใส่ชุดในตู้เสื้อผ้าทับส่วน" + " / ".join(HP.PARTS[p][0] for p in hidden_parts)
                                                    + " -> ส่วนนั้นของไอเทมนี้ซ่อนเอง (ไม่วาดทับกัน · ค่าป้องกันยังอยู่)"})
        done.append(r["id"])
    return done


def _first_person_arm_bones(bones):
    """{"rightArm": [bone ในแขนขวาทั้งหมด], "leftArm": [...]} เฉพาะแขนที่มีชิ้นส่วนจริง (ลูกบาศก์/mesh) — ไม่มี = {}"""
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b)
    out = {}
    for arm in ("rightArm", "leftArm"):
        root = next((b for b in bones if b["name"] == arm), None)
        if not root:
            continue
        names, solid, stack = [], False, [root]
        while stack:
            b = stack.pop()
            names.append(b["name"])
            solid = solid or bool(b.get("cubes") or b.get("poly_mesh"))
            stack.extend(kids.get(b["name"], []))
        if solid:
            out[arm] = names
    return out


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
    if k["group"] == "armor":
        comps["minecraft:wearable"] = {"slot": k["slot"], "protection": cfg["protection"]}
        if k["slot"] == "slot.weapon.offhand":            # ชุดใส่ช่องโล่ (มือรอง)
            comps["minecraft:allow_off_hand"] = True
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
    if cfg["durability"] > 0 and cfg["repair_items"]:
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


def _script_entry(item, cfg, owners=None):
    """ข้อมูลสำหรับสคริปต์ (บัพ/ตอนตี/ตอนโดนตี) — None ถ้าไม่ได้ใช้อะไรเลย"""
    if item.info["group"] == "armor":
        h = cfg["when_hurt"]
        hurt = None
        if h["effects_to_self"] or h["effects_to_attacker"] or h["commands"]:
            hurt = {"chance": h["chance"], "self": h["effects_to_self"], "attacker": h["effects_to_attacker"],
                    "commands": h["commands"]}
        entry = {"offhand": False, "held": [], "worn": cfg["effects_while_worn"], "hit": None, "hurt": hurt}
        if item.kind == "offhand":                    # ชุดใส่ช่องโล่: บัพ/ตอนโดนตี นับช่องโล่ด้วย
            entry["wear_offhand"] = True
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
    if owners and item.info["group"] == "armor":        # 🎮 ล็อกเจ้าของ: คนอื่นใส่แล้วสคริปต์ถอดออก
        entry["owners"] = owners
    if not (entry["held"] or entry["worn"] or entry["hit"] or entry["hurt"] or entry["block"] or entry.get("owners")):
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


def _face_rects(w, h):
    """พื้นที่หน้าในรูปแบบสกิน: หน้าชั้นใน (8-16, 8-16) + หน้าชั้นหมวก (40-48, 8-16) หน่วย 64"""
    kx, ky = w / 64, h / 64
    return [(int(x0 * kx), int(8 * ky), int((x0 + 8) * kx), int(16 * ky)) for x0 in (8, 40)]


def _face_glow_count(png_bytes):
    """จำนวนพิกเซลในหน้าที่ลดความทึบไว้ (alpha 1-240 = ลบด้วยยางลบ opacity ~239) = ตั้งใจให้ตาเรืองแสง"""
    try:
        import imaging
        a = imaging.load(png_bytes)
        if a is None:
            return 0
        h, w = a.shape[:2]
        n = 0
        for x0, y0, x1, y1 in _face_rects(w, h):
            r = a[y0:y1, x0:x1, 3]
            n += int(((r > 0) & (r <= 240)).sum())
        return n
    except Exception:
        return 0


def _glow_only_face(png_bytes):
    """นอกพื้นที่หน้า: พิกเซลกึ่งใส -> ทึบ (alpha >= 128) หรือใสหมด (< 128) แบบที่เกมวาดปกติ -> (png, จำนวนที่แก้)"""
    try:
        import imaging
        a = imaging.load(png_bytes)
        if a is None:
            return png_bytes, 0
        h, w = a.shape[:2]
        al = a[:, :, 3]
        keep = al < 0                                    # mask ว่าง
        (fx0, fy0, fx1, fy1), (hx0, hy0, hx1, hy1) = _face_rects(w, h)
        keep[fy0:fy1, fx0:fx1] = True                    # หน้าชั้นใน: เก็บทุกจุด (ตาที่ลบด้วยยางลบ)
        keep[hy0:hy1, hx0:hx1] = al[hy0:hy1, hx0:hx1] <= 64   # ชั้นหมวก: เก็บเฉพาะที่ลบแรงจริง ๆ (ขอบผมจาง ๆ ไม่เรืองแสง)
        semi = (al > 0) & (al < 255) & ~keep
        n = int(semi.sum())
        if not n:
            return png_bytes, 0
        hi = semi & (al >= 128)
        lo = semi & (al < 128)
        a[hi, 3] = 255
        a[lo] = 0
        return imaging.png(a), n
    except Exception:
        return png_bytes, 0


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
            # ไม่มีหัวในโมเดล (เช่นเสื้อ/กางเกง/รองเท้า) -> หมุน "หัวของตัวละคร" ทั้งหัวแทน (ตัวผู้เล่น ตอนใส่ชิ้นนี้)
            res["smooth"] = False
            res["smooth_entity"] = {"id": item.id, "sh": sh, "slot": item.info["slot"],
                                    "tag": f"{ns}:sh_{item.id}"}
            res["preview"]["smooth_whole"] = True
            rep.append({"level": "fix", "msg": f"หัวสมูท (ทั้งหัวของตัวละคร — โมเดลนี้ไม่มี bone head): "
                                               f"หันตาม {round(sh['strength'] * 100)}% · หน่วง {sh['delay']:g}"})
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


def _hair_roots(bones, name_map):
    """ราก (ชื่อใหม่) ของโซ่ผมทุกแบบ: เทมเพลต V1 (capessrtk81/812) / group hair... / f_h_l (V2)"""
    rev = {v: k for k, v in name_map.items()}
    orig_of = lambda n: rev.get(n, n)  # noqa: E731
    roots = []
    for short, names in CP.template_parts(name_map).items():
        if short in ("cape", "cape2"):
            roots += [name_map[n] for n in names if n.endswith(("capessrtk81", "capessrtk812")) and n in name_map]
    roots += [c["root"] for c in CP.find_chains(bones, orig_of) if c["links"]]
    roots += [r for r, links in HV2.find_front(bones, orig_of) if links]
    return list(dict.fromkeys(roots))


def _chain_motion(cfg, bones, name_map, ns, item, rep, res):
    """ผมฟิสิกส์ (โซ่ bone) + ตากระพริบ ตามชื่อ group ใน Blockbench -> [(ชื่อสั้น, ชื่อเต็ม, อนิเมชั่น)]"""
    rev = {v: k for k, v in name_map.items()}
    orig_of = lambda n: rev.get(n, n)  # noqa: E731
    out, info = [], {"hair": 0, "links": 0, "blink": 0}
    hair, blink = cfg["hair_physics"], cfg["blink"]
    v2 = hair["enabled"] and hair.get("version") == "v2"
    P2 = f"v.aw_{item.id}_v2_"
    by = {b["name"]: b for b in bones}
    kids = {}
    for b in bones:
        kids.setdefault(b.get("parent"), []).append(b["name"])
    v2_bones, v2_done = {}, set()
    if v2:
        # ผมหลังของเทมเพลต V1 (capessrtk812 > part8..) -> ใช้สูตร V2 แทน หลังskin (ผมหน้า/ตา ยังเป็นของเทมเพลต)
        parts = CP.template_parts(name_map)
        if "cape2" in parts and "cape2" not in (res.get("tpl_skip") or []):
            root = next((name_map[n] for n in parts["cape2"] if n.endswith("capessrtk812") and n in name_map), None)
            if root:
                links = HV2._chain(by, kids, root)
                v2_bones.update(HV2.back_animation(root, links, P2, root_y=180, flare_on_container=True))
                v2_done |= {name_map[n] for n in parts["cape2"] if n in name_map}
                res["tpl_skip"] = sorted(set(res.get("tpl_skip") or []) | {"cape2"})
    # โมเดลมีโครงของเทมเพลตเป๊ะ (capessrtk81 / capessrtk812 / eye) -> ใช้อนิเมชั่นตัวจริงของเทมเพลต
    default_blink = {k: v for k, v in blink.items() if k != "enabled"} == {
        k: v for k, v in CP.clean_blink(True).items() if k != "enabled"}
    sb = "head" if any(b["name"] == "head" for b in bones) else bones[0]["name"]
    tpl, handled = CP.template_anims(name_map, hair["enabled"], blink["enabled"], default_blink,
                                     vp=f"v.aw_{item.id}_hs_", state_bone=sb, skip=set(res.get("tpl_skip") or ()))
    tpl = CP.world_fix(tpl, bones, name_map)              # รากพลิก 180° -> แกว่งทางเดียวกับผมเส้นอื่น (ไม่สวนกัน)
    for short, data in tpl:
        out.append((f"aw_{short}", f"animation.{ns}.{item.id}.aw_{short}", data))
    if tpl:
        rep.append({"level": "fix", "msg": "ผมฟิสิกส์/ตากระพริบ จากอนิเมชั่นของเทมเพลตแอดออน (ssr_tk81) ตัวจริง: "
                                           + ", ".join(s for s, _ in tpl if not s.startswith("hs_"))
                                           + ("" if CP.EXACT_TEMPLATE else " (ค่าที่ขับผมหน่วงให้นุ่ม ไม่กระตุก)")})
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
    # ผมฟิสิกส์ V2/V3 คิดจากการหันหัว -> โซ่ที่ย้ายไปตามตัวแล้ว (ผ้าพันคอ/ริบบิ้น) ใช้แบบ V1 (แกว่งตามเดิน) แทน
    neck_chains = [c for c in chains if c["root"] in set(res.get("_neck_moved") or [])]
    if neck_chains and hair["enabled"] and hair.get("version") in ("v2", "v3"):
        chains = [c for c in chains if c not in neck_chains]
        out.append(("aw_hair_neck", f"animation.{ns}.{item.id}.aw_hair_neck", CP.hair_animation(neck_chains, hair)))
    if v2:
        # V2: group hair (ผมหลัง, ปล้อง back/back2..) + โซ่ f_h_l (ผมหน้า) แบบแพ็ก Dragonnixshop
        for c in chains:          # ผมหน้า (group hair ที่อยู่หน้าหน้าอก) กางไปข้างหน้าแทน ไม่ทะลุตัว
            v2_bones.update(HV2.back_animation(c["root"], c["links"], P2, flare_on_container=False,
                                               front=bool(c.get("front"))))
        for root, links in HV2.find_front(bones, orig_of):
            if root not in handled_new and links:
                v2_bones.update(HV2.front_animation(root, links, P2))
        if v2_bones:
            out.append(("aw_hair_v2", f"animation.{ns}.{item.id}.aw_hair_v2", {"loop": True, "bones": v2_bones}))
            sh = cfg.get("smooth_head") or {}
            res["v2_scripts"] = HV2.scripts(P2, sh.get("strength", 1.0) if sh.get("enabled") and "head" in by else 1.0)
            rep.append({"level": "fix", "msg": f"ผมฟิสิกส์ V2 (สปริงแบบ Dragonnixshop): {len(v2_bones)} bone — "
                                               "หันหัวแล้วผมเหวี่ยงแล้วค่อย ๆ แกว่งกลับ, ก้ม/เงยผมตาม, เดินแล้วกาง"})
        chains = []                                   # V2 ดูแลแล้ว ไม่ต้องสร้างแบบ V1 ทั่วไปซ้ำ
    if chains and hair["enabled"] and hair.get("version") == "v3":
        import hairv3 as HV3
        info["hair"], info["links"] = len(chains), sum(len(c["links"]) for c in chains)
        # หมวกที่เปิดหัวสมูท: หัวที่เห็นหันแค่ strength ส่วน -> ชดเชยก้ม/เงยแค่นั้น (เดิมไม่ได้ส่ง = ชดเชยเต็ม ผมทะลุตัวตอนก้ม)
        sh = cfg.get("smooth_head") or {}
        follow = sh.get("strength", 1.0) if sh.get("enabled") and "head" in by else 1.0
        anims, scr = HV3.hair_animation(chains, hair, f"v.aw_{item.id}_h3_", sb, follow)
        for short, data in anims:
            out.append((f"aw_{short}", f"animation.{ns}.{item.id}.aw_{short}", data))
        if scr:
            res["v2_scripts"] = scr                   # สูตร V2: ตัวแปรสปริงใน attachable (แบบเดียวกับ V2)
        rep.append({"level": "fix", "msg": f"ผมฟิสิกส์ V3 (ผมสไลซ์) สูตร {hair.get('style', 'v3').upper()}: {len(chains)} กลุ่ม "
                                           f"{info['links']} ปล้อง · ย่อแล้วผมกางหลบตัว"})
        chains = []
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
    look = SH.find_look(bones, orig_of)
    info["look"] = len(look)
    if look:
        lk = cfg.get("eye_look") or SH.DEFAULT_LOOK
        if lk["enabled"]:
            out.append(("aw_look", f"animation.{ns}.{item.id}.aw_look", SH.look_animation(look, lk)))
            rep.append({"level": "fix", "msg": f"ตามองตาม (แบบ Figura squapi.eye): {', '.join(orig_of(n) for n in look)} — "
                                               f"หันหัวแล้วตาดำเลื่อนตาม (ซ้าย {lk['left']:g} / ขวา {lk['right']:g})"})
        else:
            rep.append({"level": "info", "msg": "พบตาดำ (pupil/iris/eye2) แต่ปิดตามองตามไว้"})
    res["chain"] = info
    return out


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
            bb = bbmodel.convert(item.geo, cfg.get("include_hidden"), cfg.get("keep_hidden"))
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
    if not skin_bones and not G.has_content(bones):        # โมเดลเปล่า: เก็บไว้ในรายการ ยังไม่ใส่แอดออน (ไม่นับว่าพัง)
        rep[:] = [r for r in rep if r["level"] != "error" and "ไม่มีรูป" not in r["msg"]]
        rep.append({"level": "warn", "msg": "โมเดลเปล่า ยังไม่มีชิ้นส่วน -> ยังไม่ใส่แอดออน · "
                                            "เปิดใน Blockbench ใส่ชิ้นแล้วเซฟ จะเข้าแอดออนเอง หรือกด 🗑 ลบได้"})
        res["status"] = "warn"
        return res
    # 🧣 ผ้าพันคอ/ริบบิ้นยาวที่อยู่ใน group หัว -> ตามตัว ไม่หันตามหัว (neckfollow.py — ผู้ใช้ 19 พ.ย. 2026)
    _rev = {v: k for k, v in name_map.items()}
    _orig = lambda n: _rev.get(n, n)  # noqa: E731
    res["neck"] = {"hanging": [h[1] for h in NF.hanging(bones, _orig)], "moved": []}
    if item.info["group"] == "armor":
        res["_neck_moved"], res["neck"]["moved"], _msg = NF.apply(bones, cfg.get("neck_follow", "auto"), _orig)
        if _msg:
            rep.append({"level": "fix", "msg": _msg})
    skin_only = False
    if no_tex_err is not None and item.info["group"] == "armor":
        # ไม่มีรูปเลย: ถ้าโมเดล .json มีของข้างใน (เช่นชิ้นหน้าอก mesh ที่ทำ UV ไว้ตามสกิน 64x64) = ใช้สกินผู้เล่นล้วน ๆ
        if skin_bones is None and G.has_content(bones):
            bones, skin_bones = G.all_to_skin(bones)
            rep.append({"level": "fix", "msg": "โมเดลนี้ไม่มีรูปของตัวเอง -> ใช้สกินของผู้เล่นทั้งชิ้น "
                                               "(UV ในโมเดลต้องทำไว้ตามสกิน 64x64) สีตามสกินที่ใส่อยู่"})
        elif skin_bones:
            bones, skin_bones = G.rest_to_skin(bones, skin_bones, cfg.get("hide_parts"))
        if skin_bones:
            skin_only = True
            rep.remove(no_tex_err)
            # โมเดลเปล่าตั้งใจใช้สกินผู้เล่น -> ไม่ต้องเตือนว่า "ไม่มีรูป"
            rep[:] = [r for r in rep if "ไม่มีรูปฝัง" not in r["msg"]]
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
    if item.kind in ("helmet", "offhand"):        # ชุดช่องโล่ที่เป็นหัว ใช้ของหมวกได้ทุกอย่าง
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
        raw = A.merge_model_anims(raw, list(bb["animations"].items()), rep)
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
                      "anim_modes": {k: cfg["animations"].get(k, A.default_mode(v[1], k)) for k, v in fixed.items()},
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
    # ซ่อมแผ่นผมให้ซ้อนปล้องแบบเทมเพลต (ไม่ขาดตอนงอ) — เฉพาะในแพ็ก ไฟล์ Blockbench ไม่ถูกแก้
    if cfg["hair_physics"]["enabled"]:
        n_ov = HV2.overlap_slices(bones, _hair_roots(bones, name_map))
        if n_ov:
            rep.append({"level": "fix", "msg": f"ผมฟิสิกส์: ยืดแผ่นผม {n_ov} ปล้องให้ซ้อนกันแบบเทมเพลต "
                                               "(งอแล้วไม่เห็นรอยขาด — ลายยังตรงทุกพิกเซล)"})
    # ชุดแบบสกิน? ดูจากลูกบาศก์ที่วาง UV ตามตำแหน่งสกิน "ก่อน" ดันตามอก (ลูกบาศก์ที่ถูกดันกลายเป็น mesh แล้วดูไม่ได้)
    og_pre = AF.outfit_groups(bones, tw, th) if item.info["group"] == "armor" and tex_bytes is not None else []
    # 🍒 ช่องโมเดลอก (chestfit.py): ชิ้นที่อยู่หน้าอกดันออกไปอยู่บนผิวอก / ชิ้นที่มีอกของตัวเอง = ไม่ดัน + ซ่อนโมเดลอกตอนใส่
    bones_nc = copy.deepcopy(bones) if conf.get("_chest") and item.info["group"] == "armor" and not mirror else None
    # 🍒 ไอเทมที่เป็นโมเดลอก (ผู้ใช้อัปโหลดอกเป็นไอเทม 19 พ.ย. 2026) -> แนะนำย้ายไปช่อง 🍒 (ได้ทั้งตู้เสื้อผ้าและไอเทมอก)
    res["looks_chest"] = item.info["group"] == "armor" and CF.looks_like_chest([*bones, *(skin_bones or [])], _orig)
    if res["looks_chest"]:
        rep.append({"level": "info", "msg": "🍒 ไฟล์นี้หน้าตาเป็นโมเดลอก — ถ้าจะใช้เป็นอก ให้ย้ายไปช่อง 🍒 โมเดลอก (กดปุ่มด้านล่าง): ได้ทั้งในตู้เสื้อผ้า หมวด อก และเป็นไอเทม \"อก ...\" ใส่ช่องเสื้อ · accessories ฟิตตามอกตอนใส่อกอยู่"})
    _chest_fit_item(item, cfg, conf, bones, skin_bones, name_map, tw, th, rep, res)
    if any("poly_mesh" in b for b in bones):          # ลูกบาศก์ที่งอตามอกกลายเป็น mesh -> ต้องใช้ geometry 1.16.0
        fmt = "1.16.0"
    # 🍒 หน้าอกเด้งของไอเทมชุด (แบบ Figura squapi.bewb เหมือนตู้เสื้อผ้า) — เพิ่ม 8 พ.ย. 2026 (ผู้ใช้ขอ: ไอเทมไม่มีอกเด้ง)
    #   ใส่ช่องไหนก็ได้ (หมวก/เสื้อ/กางเกง/รองเท้า) ขอแค่โมเดลมีหน้าอก
    #   หา bone หน้าอก (ทั้งชิ้นที่มีรูป และชิ้นที่ใช้สกินผู้เล่น/ลายชุด) + ย้ายจุดหมุนมาโคนอก "ก่อน" เขียนไฟล์โมเดล
    #   สปริงคิดที่ตัวผู้เล่น (wardrobe.build bounce=) -> ชิ้นที่มีรูป (attachable) กับชิ้นสกิน (ตัวผู้เล่น) เด้งพร้อมกันเป๊ะ
    chest_names = []
    res["chest"] = {"names": [], "why": ""}
    cbc = cfg.get("chest_bounce") or {}
    if (res.get("chest_fit") or {}).get("mode") == "wrap" and cbc.get("enabled"):
        # ชิ้นที่ถูกดันไปอยู่บนผิวอก (ช่องโมเดลอก) นูนหน้าอกแล้ว ตัวหาอกอัตโนมัติจะนึกว่าเป็นอก -> ไม่ใส่อกเด้ง
        cbc = {**cbc, "enabled": False}
    if item.info["group"] == "armor" and cbc.get("enabled"):
        rev = {v: k for k, v in name_map.items()}
        orig_of = lambda n: rev.get(n, n)  # noqa: E731
        fig = CB.figura_calls(item.geo.parent)
        found, why = CB.find([bones, skin_bones or []], orig_of, [n for n, _ in fig])
        animated = {b for _, d in fixed.values() for b in (d.get("bones") or {})}
        chest_names = [n for n in found if n not in animated]     # มีอนิเมชั่นของตัวเองแล้ว -> ไม่ทับ
        if chest_names:
            for _, vals in fig:
                cbc = CB.clean({**cbc, **vals})
            moved = CB.fix_pivots([bones, skin_bones or []], chest_names)
            res["chest_bounce"] = {"id": item.id, "P": f"v.aw_cbi_{item.id}_", "cfg": cbc, "slot": item.info["slot"],
                                   "tag": f"{ns}:cb_{item.id}",
                                   # ชิ้นสกิน: bone ที่เป็นอก (หรืออยู่ใต้อก) ในโมเดลสกิน — หมุนบนตัวผู้เล่น
                                   "skin_names": [n for n in chest_names if any(b["name"] == n for b in skin_bones or [])],
                                   "tex_names": [n for n in chest_names if any(b["name"] == n for b in bones)]}
            res["chest"] = {"names": [orig_of(n) for n in chest_names], "why": why}
            rep.append({"level": "fix", "msg": f"🍒 หน้าอกเด้ง ({why}): {', '.join(orig_of(n) for n in chest_names)} · "
                                               f"แรง {cbc['bend']:g} แข็ง {cbc['stiff']:g} เด้ง {cbc['bounce']:g}"
                                               + (" · หายใจ" if cbc["idle"] else "")
                                               + (f" · ย้ายจุดหมุนมาโคนอก {len(moved)} ชิ้น" if moved else "")
                                               + (" · ชิ้นอกที่ใช้สกิน/ลายชุดเด้งด้วย" if res["chest_bounce"]["skin_names"] else "")
                                               + " — ปิดได้ในแท็บ ค่าไอเทม"})
        elif found:
            rep.append({"level": "info", "msg": "🍒 หน้าอกมีอนิเมชั่นของตัวเองใน Blockbench แล้ว -> ไม่ใส่อกเด้งทับ"})
    if res.get("chest_fit") and res["chest_fit"]["mode"] != "own":   # เว็บวาดโมเดลอกบนหุ่นด้วย (ดูว่าชุดอยู่บนอกพอดี)
        res["preview"]["chest_mesh"] = conf["_chest"].get("preview")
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
    face_glow = _face_glow_count(tex_bytes)
    if cfg["glow_alpha"] == "auto":                    # อัตโนมัติ: ตา/หน้า ถูกลบด้วยยางลบ opacity ~239 -> เปิดเรืองแสงให้เอง
        cfg["glow_alpha"] = face_glow >= 8
        if cfg["glow_alpha"]:
            rep.append({"level": "fix", "msg": f"✨ พบตา/หน้าที่ลดความทึบ {face_glow} จุด -> เปิดเรืองแสงให้เอง "
                                               "(\"glow_alpha\": \"auto\" — ปิดได้ในแท็บ ค่าไอเทม)"})
    res["settings"]["glow_alpha"] = cfg["glow_alpha"]
    res["preview"]["emissive"] = cfg["glow_alpha"]
    if cfg["glow_alpha"]:
        semi = _semi_alpha_count(tex_bytes)
        out_png = _clear_transparent(tex_bytes)
        if face_glow >= 8:
            # เรืองแสงเฉพาะหน้า: พิกเซลขอบที่กึ่งใสในส่วนอื่น (ขอบผม ฯลฯ) จะกลายเป็นจุดสว่างตอนกลางคืน -> ทำให้ทึบ/ใสหมด
            out_png, snapped = _glow_only_face(out_png)
            if snapped:
                rep.append({"level": "fix", "msg": f"✨ เรืองแสงเฉพาะหน้า/ตา: ขอบกึ่งใสส่วนอื่น {snapped} จุด ทำให้ไม่เรืองแสง "
                                                   "(กันจุดสว่างเป็นเส้นประตามขอบผมตอนกลางคืน)"})
        files[f"RP/{tex_path}.png"] = out_png
        semi = _semi_alpha_count(out_png)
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
        if cfg["fit_body"]:                                # 🧩 หน้าอกไม่โผล่ทะลุ + ลายไม่ซ้อน
            pieces, moved = AF.fit_body(skin_bones)
            if pieces:
                rep.append({"level": "fix", "msg": f"🧩 หน้าอกพอดีตัว: {pieces} ชิ้น · ดึงจุดที่โผล่กลับเข้าตัว {moved} จุด · "
                                                   "ใช้ลายที่อยู่ข้างหลังหน้าอก (ไม่ซ้อน) — ปิดได้ที่ fit_body"})
        sid = f"geometry.{ns}.{item.id}.skin"
        res["skin_part"] = {"key": f"aw_sk_{item.id}", "geo": sid, "tag": f"{ns}:skin_{item.id}",
                            "slot": item.info["slot"], "groups": None}
        res["body_shape"] = AF.is_body_shape(skin_bones)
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
    # 🖐 มุมบุคคลที่ 1: เกมไม่วาดแขนของชุด (attachable) ในมุมนี้ เห็นแต่แขนสกิน -> ให้ตัวผู้เล่นวาดแขนของโมเดลเอง
    #   (ทดสอบในเกม 11/2026: ชุด MP แขนเสื้อสีขาว มุม 1 เห็นแขนสกินสีเทาแทน)
    if item.info["group"] == "armor" and cfg.get("first_person_arms", True):
        arms = _first_person_arm_bones(bones)
        if arms:
            res["fp_arm"] = {"key": f"aw_fp_{item.id}", "geo": geo_id, "tex": tex_path, "tag": f"{ns}:fp_{item.id}",
                             "slot": item.info["slot"], "bones": arms,
                             "hide_skin": "arms" in (cfg.get("hide_parts") or [])}
            rep.append({"level": "fix", "msg": "🖐 มุมบุคคลที่ 1: เห็นแขนของโมเดลแทนแขนสกิน" if res["fp_arm"]["hide_skin"]
                        else "🖐 มุมบุคคลที่ 1: วาดแขนของโมเดลทับแขนสกิน (ตั้ง hide_parts: arms ถ้าอยากให้เหลือแต่แขนโมเดล)"})
    # ชุดที่วาดแบบสกิน (ลายวางตามตำแหน่งสกิน เช่นเสื้อ V1) -> ชิ้นที่ใช้สกินผู้เล่น (หน้าอก ฯลฯ) ใช้ลายชุดนี้ตอนใส่
    og = []
    if item.info["group"] == "armor" and tex_bytes is not None:
        og = og_pre                                    # (ดูก่อนดันตามอก)
        if og:
            res["outfit"] = {"item": full_id, "slot": item.info["slot"], "tex": tex_path, "groups": og}
            rep.append({"level": "fix", "msg": "ชุดนี้วาดแบบสกิน -> ตอนใส่ ชิ้นที่ใช้สกินผู้เล่น (เช่นหน้าอก) จะเปลี่ยนเป็นลายชุดนี้ "
                                               f"({', '.join(og)})"})
            # ส่วนที่ "ไม่ได้วาด" ในชุดแบบสกิน (ใสทั้งช่อง) ห้ามซ่อนส่วนนั้นของตัวผู้เล่น ไม่งั้นหายเป็นรู
            #   (เจอในคลิป 6 พ.ย. 2026: ชุด "5 - Converted" วาดแค่ตัว หัวใส + ตั้งซ่อนหัว -> ใส่แล้วหัวหาย)
            blank = _blank_skin_parts(tex_bytes)
            drop = [p for p in (cfg.get("hide_parts") or []) if p in blank]
            if drop:
                cfg["hide_parts"] = [p for p in cfg["hide_parts"] if p not in drop]
                res["hide_parts"] = res["settings"]["hide_parts"] = res["preview"]["hide_parts"] = list(cfg["hide_parts"])
                if res.get("fp_arm") and "arms" in drop:
                    res["fp_arm"]["hide_skin"] = False
                rep.append({"level": "fix", "msg": "ชุดนี้ไม่ได้วาด" + " / ".join(HP.PARTS[p][0] for p in drop)
                                                   + " (ใสทั้งช่องในรูป) -> ไม่ซ่อนส่วนนั้นของตัวผู้เล่น (ไม่งั้นหายเป็นรู)"})
    # ชิ้นที่นูนออกนอกเกราะ (เช่นหน้าอกในชุด V3 ช่องรองเท้า) -> แยกโมเดล ตอนมีเกราะ/ชุดใส่ทับช่องนั้น ใช้ลายของที่ทับ
    #   (attachable + ตัวควบคุมการวาด ต่อให้ตอนรวมแพ็ก เพราะต้องรู้ชุดทุกชิ้นก่อน — ดู _apply_cover)
    pokes = AF.poke_bones(bones, item.info["slot"]) if og else {}
    res["preview"]["cover"] = sorted(pokes)                # เว็บโชว์ช่องติ๊ก 🛡 (ปิดอยู่ก็ต้องเห็น จะได้เปิดกลับได้)
    if pokes and cfg["skin_follow_armor"]:
        gdocs = geo_doc["minecraft:geometry"]
        gdocs[0]["bones"] = AF.split_cover(bones, [n for lst in pokes.values() for n in lst])[0]
        groups = {}
        for g, names in pokes.items():
            only = AF.split_cover(bones, names)[1]
            pid = f"{geo_id}.cover_{g}"
            gdocs.append(_geo_file(pid, only, tw, th, fmt)["minecraft:geometry"][0])
            gdocs.append(_geo_file(pid + "_a", AF.armor_copy(only, tw, th), 64, 32, fmt)["minecraft:geometry"][0])
            groups[g] = {"plain": pid, "armor": pid + "_a"}
        res["cover"] = {"groups": groups}
        label = {"chest": "ช่องเสื้อ", "legs": "ช่องกางเกง", "head": "ช่องหมวก"}
        rep.append({"level": "fix", "msg": "ชิ้นที่นูนออกนอกเกราะ (" + ", ".join(
            f"{len(n)} ชิ้น ทับด้วย{label[g]}" for g, n in pokes.items())
            + ") -> ตอนใส่เกราะ/ชุดอื่นทับ ชิ้นนั้นเปลี่ยนเป็นลายของที่ใส่ทับ (ไม่โผล่ทะลุ) — ปิดได้ที่ skin_follow_armor"})
    # ชุดจากแอดออนอื่น (ระบุเอง): ชิ้นสกิน/ชิ้นนูนของไอเทมนี้ใช้ลายชุดนั้นตอนใส่
    res["outfit_ext"] = cfg.get("skin_follow_items") or []
    if res["outfit_ext"] and (res.get("skin_part") or res.get("cover")):
        rep.append({"level": "fix", "msg": "ชุดจากแอดออนอื่นที่ตั้งไว้: " + ", ".join(o["item"] for o in res["outfit_ext"])
                                           + " -> ใส่แล้วชิ้นสกินเปลี่ยนเป็นลายชุดนั้น (แอดออนนั้นต้องเปิดอยู่ในโลกด้วย)"})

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
        mode = cfg["animations"].get(short, A.default_mode(data, short))
        use, cond = A.play_condition(mode)
        if short not in cfg["animations"] and mode == "never":
            why = "ชื่อแบบท่าหลับ/ปิด" if data.get("loop") is True else "เล่นครั้งเดียว/ค้างท่า (ไม่วน)"
            rep.append({"level": "info", "msg": f"อนิเมชั่น '{short}' {why} -> ยังไม่เล่นเอง "
                                                "(ท่าแบบนี้มักใช้เปิด-ปิดตาม/สลับท่า — ตั้งเวลาเล่นได้ในแท็บ อนิเมชั่น)"})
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
    # --- หัวสมูท + ผมแกว่ง (ทุกช่องที่ใส่) — ลำดับใน animate สำคัญ: ตัวเก็บค่าก่อน แล้วค่อยตัวหมุน ---
    if item.info["group"] == "armor":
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
                                               else "อัตโนมัติ (ตามองตาม)" if short == "aw_look"
                                               else "อัตโนมัติ (ผมฟิสิกส์)")
    cb = res.get("chest_bounce")
    if cb and cb["tex_names"]:                       # 🍒 ชิ้นอกที่มีรูป: หมุนตามค่าสปริงของตัวผู้เล่น
        full = f"animation.{ns}.{item.id}.aw_bewb"
        anim_doc[full] = CB.animation(cb["tex_names"], "v.aw_cbr_")
        anim_map["aw_bewb"] = full
        animate.append("aw_bewb")
        # เว็บจำลองตัวแปรสปริงไม่ได้ -> พรีวิวเป็นท่าหายใจ/เด้งเบา ๆ ให้เห็นว่าชิ้นไหนขยับ
        amp = max(1.5, 2 * cb["cfg"]["bend"])
        res["preview"]["animations"]["aw_bewb"] = {"loop": True, "bones": {
            n: {"rotation": [f"math.sin(q.life_time * 220) * {amp:g}", 0, 0]} for n in cb["tex_names"]}}
        res["preview"]["anim_modes"]["aw_bewb"] = "อัตโนมัติ (🍒 หน้าอกเด้ง — ในเกมเด้งตามการเดิน/กระโดด/ย่อ)"
    if anim_doc:
        # อนิเมชั่นที่สร้างจากเทมเพลต แยกไฟล์เหมือนแอดออนเทมเพลต (ssrskin = ตา / หน้าskin = ผมหน้า / หลังskin = ผมหลัง)
        split_files = {"aw_eye": "eye", "aw_cape": "hair_front", "aw_cape2": "hair_back",
                       "aw_hs_flap": "hair_state", "aw_hs_lat": "hair_state", "aw_hair_v2": "hair_v2"}
        parts = {}
        for short, suffix in split_files.items():
            full = anim_map.get(short)
            if full and full in anim_doc:
                parts.setdefault(suffix, {})[full] = anim_doc.pop(full)
        for suffix, doc in parts.items():
            files[f"RP/animations/{ns}_{item.id}.{suffix}.animation.json"] = {"format_version": "1.8.0", "animations": doc}
        if parts:
            rep.append({"level": "info", "msg": "อนิเมชั่นจากเทมเพลตแยกไฟล์ใน RP/animations: "
                                                + ", ".join(f"{ns}_{item.id}.{s}.animation.json" for s in parts)})
        if anim_doc:
            files[f"RP/animations/{ns}_{item.id}.animation.json"] = {"format_version": "1.8.0",
                                                                      "animations": anim_doc}

    # --- attachable + render controller ---
    rc_id = f"controller.render.{ns}.{item.id}"
    geometry = {"default": geo_id}
    scripts = {}
    if item.info["group"] == "armor":
        if not cfg["show_in_hand"]:
            geometry["hidden"] = f"geometry.{ns}.empty"
            # ชุดใส่ช่องโล่: อยู่ช่องโล่ = ใส่บนตัว (ไม่ซ่อน) · ถือมือหลัก = ซ่อน
            scripts["pre_animation"] = ["v.aw_in_hand = c.item_slot == 'main_hand';" if item.kind == "offhand" else
                                        "v.aw_in_hand = c.item_slot == 'main_hand' || c.item_slot == 'off_hand';"]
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
    if res.get("v2_scripts"):                         # ผมฟิสิกส์ V2: ตัวแปรสปริง (แบบแพ็กต้นฉบับ)
        init, pre = res["v2_scripts"]
        scripts["initialize"] = scripts.get("initialize", []) + init
        scripts["pre_animation"] = scripts.get("pre_animation", []) + pre
    if cb and cb["tex_names"]:                        # 🍒 อ่านค่าสปริงจากตัวผู้เล่น (ตัวแปร public)
        # ห้ามใช้ "?? 0" หลัง c.owning_entity-> (เกมฟ้อง error: left-hand-side of ?? isn't a direct-variable reference)
        scripts["pre_animation"] = scripts.get("pre_animation", []) + [
            f"v.aw_cbr_pos = c.owning_entity->{cb['P']}pos;"]
    # 🛡 ซ่อนเมื่อใส่เกราะ (armorhide.py): group ที่เกราะทับ -> part_visibility ตอนสร้างแอดออน (รู้เกราะแอดออนอื่นตอนนั้น)
    res["armor_hide"], _ah_shown = ({}, [])
    if item.info["group"] == "armor":
        res["armor_hide"], _ah_shown = AH.plan(bones, cfg.get("hide_under_armor", "auto"), _orig)
        if _ah_shown:
            rep.append({"level": "fix", "msg": "🛡 ใส่เกราะทับแล้วซ่อน (อยู่ข้างในเกราะ): " + ", ".join(_ah_shown) + " — ตั้งได้ที่ \"ซ่อนเมื่อใส่เกราะ\" (อัตโนมัติ / ซ่อน / แสดงเสมอ)"})
    res["armor_hide_info"] = {"hidden": _ah_shown}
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
    # 🍒 ไม่ได้ใส่อก (ตู้เสื้อผ้า หมวดอก = ไม่ใส่ และไม่ได้ใส่ไอเทมอก) -> ใช้แบบไม่ดันตามอก (ตำแหน่งเดิมในไฟล์)
    #    ผู้ใช้ 19 พ.ย. 2026: "accessories ฟิตตามอกเฉพาะตอนใส่อกอยู่จริง"
    cf = res.get("chest_fit") or {}
    if bones_nc is not None and cf.get("mode") == "wrap" and not res.get("cover") and \
            any((cf.get("stat") or {}).get(k) for k in ("cubes", "moved", "points", "hair", "rigid")):
        gdocs = files[f"RP/models/entity/{ns}/{item.id}.geo.json"]["minecraft:geometry"]
        gdocs.append(_geo_file(geo_id + ".nc", bones_nc, tw, th, fmt)["minecraft:geometry"][0])
        geometry["nc"] = geo_id + ".nc"
        sel = "Geometry.default"
        for v, bv in sorted((res.get("_chest_variants") or {}).items(), reverse=True):   # แบบละอก
            gdocs.append(_geo_file(f"{geo_id}.c{v}", bv, tw, th, "1.16.0")["minecraft:geometry"][0])
            geometry[f"c{v}"] = f"{geo_id}.c{v}"
            sel = f"(v.aw_cv == {v} ? Geometry.c{v} : {sel})"
        if any("poly_mesh" in b for g in gdocs for b in g.get("bones") or []):
            files[f"RP/models/entity/{ns}/{item.id}.geo.json"]["format_version"] = "1.16.0"   # แบบที่งอตามอกเป็น mesh
        rc_geo = rc_geo.replace("Geometry.default", f"(v.aw_cv == 0 ? Geometry.nc : {sel})")
        pa = scripts.get("pre_animation", [])
        scripts["pre_animation"] = ([pa] if isinstance(pa, str) else list(pa)) + [
            "v.aw_cv = " + chest_value_expr(ns, conf["_chest"].get("values") or [],
                                            f"c.owning_entity->q.property('{ns}:wd_chest')") + ";"]
        desc["scripts"] = scripts
    res.pop("_chest_variants", None)
    res["render_controller"] = (rc_id, {
        "geometry": rc_geo,
        # ตัวหลังชนะตัวหน้า: bone กึ่งใสใช้วัสดุโปร่งแสง (ไม่งั้นเกมทิ้งพิกเซลที่ใสเกินครึ่ง = ล่องหน)
        "materials": [{"*": "variable.is_enchanted ? Material.enchanted : Material.default"}]
                     + [{n: "Material.blend"} for n in blend_bones],
        "textures": ["Texture.default", "Texture.enchanted"],
    })
    if res.get("cover"):
        res["cover"]["att"] = f"RP/attachables/{ns}_{item.id}.json"
        res["cover"]["hand"] = "v.aw_in_hand" if "hidden" in geometry else None
    files[f"BP/items/{ns}_{item.id}.json"] = _item_json(item, cfg, conf, full_id, res["icon_key"])
    for key in ("skin_part", "fp_arm", "chest_bounce", "smooth_entity", "chest_fit"):   # tag ให้ตัวผู้เล่นรู้ว่าใส่ชิ้นนี้อยู่
        if res.get(key) and res[key].get("tag"):
            comps = files[f"BP/items/{ns}_{item.id}.json"]["minecraft:item"]["components"]
            comps.setdefault("minecraft:tags", {"tags": []})["tags"].append(res[key]["tag"])
    import ownerlock as OL
    owners = OL.item_owners(cfg, conf)
    res["script"] = _script_entry(item, cfg, owners)
    if owners and item.info["group"] == "armor":
        rep.append({"level": "info", "msg": "🎮 ล็อกเจ้าของ: ใส่ได้เฉพาะ " + ", ".join(owners) + " (คนอื่นใส่แล้วถอดออกเอง)"})
    return res


def _chest_fit_item(item, cfg, conf, bones, skin_bones, name_map, tw, th, rep, res):
    """🍒 ช่องโมเดลอก: ไอเทมชุดนี้ทำยังไงกับอก -> res["chest_fit"] = {"mode": "wrap"/"own"/"off", ...} (ไม่มีโมเดลอก = None)
    wrap = ดันชิ้นที่มีรูปซึ่งอยู่หน้าอกออกไปอยู่บนผิวอก (แก้ bones ในที่ — ไฟล์ Blockbench ไม่ถูกแตะ)
    own  = ชิ้นนี้มีอกของตัวเอง (หน้าอกที่ใช้สกินผู้เล่น / group ชื่อ breast... / squapi.bewb) -> ไม่ดัน + ซ่อนโมเดลอกตอนใส่"""
    ch = conf.get("_chest")
    res["chest_fit"] = None
    if not ch or item.info["group"] != "armor":
        return
    ns = conf["namespace"]
    mode = cfg.get("chest_fit", "auto")
    if mode == "off":
        res["chest_fit"] = {"mode": "off"}
        rep.append({"level": "info", "msg": "🍒 ชิ้นนี้ตั้งไม่ยุ่งกับโมเดลอก (chest_fit: off)"})
        return
    rev = {v: k for k, v in name_map.items()}
    orig_of = lambda n: rev.get(n, n)  # noqa: E731
    own, why = mode == "own", "ตั้งไว้ chest_fit: own"
    if mode == "auto":
        own, why = CF.own_chest(bones, skin_bones, orig_of, [n for n, _ in CB.figura_calls(item.geo.parent)],
                                ch.get("field"))
    if own:
        res["chest_fit"] = {"mode": "own", "tag": f"{ns}:oc_{item.id}", "slot": item.info["slot"]}
        rep.append({"level": "fix", "msg": f"🍒 ชิ้นนี้มีอกของตัวเอง ({why}) -> ไม่ดันตามโมเดลอก และซ่อนโมเดลอกตอนใส่ "
                                           "(ไม่ซ้อนสองชั้น) — เปลี่ยนได้ที่ ค่าไอเทม > 🍒 ฟิกกับโมเดลอก"})
        return
    field = ch.get("field")
    res["chest_fit"] = {"mode": "wrap", "stat": None}
    if not field:
        return
    # ผม = ชิ้นที่ติดหัว + โซ่ผมฟิสิกส์/ผมเทมเพลต -> ยกส่วนที่จมในอกขึ้นมาวางบนผิวอก (ไม่ดันทั้งเส้น ผมไม่ลอย)
    #   จุดหมุนของปล้องไม่ย้าย -> อนิเมชั่นผมเดิมใช้ได้ (ตัวหาโซ่ผมดูจากชื่อ/ตำแหน่ง z ซึ่งยังเป็นด้านหน้าเหมือนเดิม)
    roots = _hair_roots(bones, name_map)
    for names in CP.template_parts(name_map).values():
        roots += [name_map[n] for n in names if n in name_map]
    if any(b["name"] == "head" for b in bones):
        roots.append("head")
    pre_wrap = copy.deepcopy(bones) if ch.get("alt_fields") else None
    stat = CF.wrap(bones, field, ch["settings"]["gap"], tw, th, rest=CF.descendants(bones, roots),
                   rigid={"rigid": "all", "wrap": "none"}.get(mode, "auto"))
    res["chest_fit"]["stat"] = stat
    res["_chest_variants"] = {}
    for v, f in (ch.get("alt_fields") or {}).items():     # อกแบบอื่น: ดันตามทรงอกนั้นเอง (ไม่ใช่ทรงรวม)
        bv = copy.deepcopy(pre_wrap)
        CF.wrap(bv, f, ch["settings"]["gap"], tw, th, rest=CF.descendants(bv, roots),
                rigid={"rigid": "all", "wrap": "none"}.get(mode, "auto"))
        res["_chest_variants"][v] = bv
    if stat["cubes"] or stat["moved"] or stat["points"] or stat.get("rigid") or stat.get("solid"):
        parts = [t for t in (f"ดันทั้งชิ้นไม่ยืด {stat['rigid']} ชิ้น" + (f" เอียงตามความลาดของอก {stat['tilt']} ชิ้น" if stat.get("tilt") else "") if stat.get("rigid") else "",
                             f"ผมวางบนอก {stat['hair']} ชิ้น" if stat.get("hair") else "",
                             f"สร้อย/ของห้อยตกตรงลงจากยอดอก {stat['hang']} ชิ้น" if stat.get("hang") else "",
                             f"จี้/ชิ้นแข็งเลื่อนทั้งก้อน (ไม่ยืด) {stat['solid']} ชิ้น" if stat.get("solid") else "",
                             f"ลูกบาศก์งอตามอก {stat['cubes']}" if stat["cubes"] else "",
                             f"เลื่อนทั้งก้อน {stat['moved']}" if stat["moved"] else "",
                             f"จุด mesh {stat['points']}" if stat["points"] else "") if t]
        rep.append({"level": "fix", "msg": "🍒 ฟิกกับโมเดลอก: ชิ้นที่อยู่หน้าอกถูกดันออกไปอยู่บนผิวอก ไม่โดนอกทับ ("
                                           + ", ".join(parts) + ") — ไฟล์ Blockbench ไม่ถูกแก้"})
    else:
        rep.append({"level": "info", "msg": "🍒 ไม่มีชิ้นไหนอยู่ตรงหน้าอก — ไม่ต้องดัน"})


CHEST_ITEM_TAG = "{ns}:chest_item"           # ไอเทม "อก ..." ทุกแบบมี tag นี้ (ไว้เช็คว่าใส่อกอยู่)


def chest_value_expr(ns, values, prop_expr):
    """molang: ตอนนี้ใส่อกแบบไหน (เลขอก / 0 = ไม่ใส่) — ไอเทมอกชนะ แล้วค่อยดูตู้เสื้อผ้า หมวด "อก" (prop_expr)"""
    expr = prop_expr
    for v in sorted(values, reverse=True):
        expr = f"(q.equipped_item_any_tag('slot.armor.chest', '{ns}:chest_{v}') ? {v} : {expr})"
    return expr


def _chest_item_json(conf, ci):
    """ไอเทมอก (ใส่ช่องเสื้อ) — ไม่มีโมเดลของตัวเอง ตัวผู้เล่นวาดอกจากช่องโมเดลอกเมื่อเห็น tag นี้"""
    ns = conf["namespace"]
    return {"format_version": conf["item_format_version"], "minecraft:item": {
        "description": {"identifier": f"{ns}:chest_{ci['v']}", "menu_category": {"category": "equipment"}},
        "components": {"minecraft:icon": f"{ns}_chest_icon", "minecraft:display_name": {"value": ci["name"]},
                       "minecraft:max_stack_size": 1,
                       "minecraft:wearable": {"slot": "slot.armor.chest", "protection": 0},
                       "minecraft:tags": {"tags": [CHEST_ITEM_TAG.format(ns=ns), ci["tag"]]}}}}


def _persona_png(models):
    """รูปสำรองของชิ้นที่ใช้สกินผู้เล่น ตอนผู้เล่นใช้สกิน Character Creator / Marketplace (เกมไม่ส่งลายสกินให้แอดออน)
    = 🧍 สกินของฉันที่อัปโหลดในเว็บ (ถ้ามี) ไม่งั้นสีตามตั้งค่า "persona_color" · ปิดได้ที่ "persona_fallback" -> None"""
    try:
        cfg, _ = CF.load_settings(models)
    except Exception:                                      # noqa: BLE001
        cfg = dict(CF.DEFAULTS)
    if not cfg.get("persona_fallback", True):
        return None
    mine = DATA / "preview_skin.png"
    if mine.is_file():
        return mine.read_bytes()
    h = (cfg.get("persona_color") or "#c99d84").lstrip("#")
    rgb = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return make_png(64, 64, [(*rgb, 255)] * (64 * 64))


def merge_vis(old, new):
    """part_visibility จากหลายเรื่อง (ชุดในตู้ทับ / ใส่เกราะทับ) รวมกัน — bone เดียวกันต้องผ่านทุกเงื่อนไข (ไม่เขียนทับกัน)"""
    out = {}
    for e in list(old or []) + list(new or []):
        for b, v in e.items():
            if b == "*":
                continue
            out[b] = v if b not in out else f"({out[b]}) && ({v})"
    return [{"*": True}] + [{b: v} for b, v in out.items()]


def _apply_cover(r, outfits, ext_armor, ns):
    """ชิ้นที่นูนออกนอกเกราะของไอเทม r: ต่อ attachable ให้วาดชิ้นนั้นด้วยลายของที่ใส่ทับ -> {id: ตัวควบคุมการวาด}
    ไม่มีอะไรทับ = ลายตัวเอง / ชุดแบบสกินทับ = รูปชุดนั้น (UV เดิม) / เกราะทับ = รูปเกราะ (โมเดลที่แปลง UV แล้ว)"""
    cv = r["cover"]
    desc = r["files"][cv["att"]]["minecraft:attachable"]["description"]
    main = r["render_controller"][1]
    show = f"!{cv['hand']} && " if cv["hand"] else ""
    pre = desc.setdefault("scripts", {}).setdefault("pre_animation", [])
    lst = desc["render_controllers"]
    desc["materials"]["aw_cover"] = "entity_alphatest"
    rcs = {}
    for g, ids in cv["groups"].items():
        ofs, lines = AF.cover_pre(g, [o for o in outfits if o["item"] != r["full_id"]], ext_armor)
        pre.extend(lines)
        ok, ar = AF.cover_vars(g)
        key = f"aw_cv_{g}"
        desc["geometry"][key] = ids["plain"]
        desc["geometry"][key + "_a"] = ids["armor"]
        base = f"controller.render.{ns}.{r['id']}.cv_{g}"
        rcs[base] = {**main, "geometry": f"Geometry.{key}"}
        lst.append({base: f"{show}{ok} == 0 && {ar} == 0"})
        if ofs:
            for i, o in enumerate(ofs, 1):
                desc["textures"][f"aw_cv_{g}_{i}"] = o["tex"]
            rcs[base + "_ok"] = {
                "arrays": {"textures": {"Array.ok": ["Texture.default"] + [f"Texture.aw_cv_{g}_{i}"
                                                                           for i in range(1, len(ofs) + 1)]}},
                "geometry": f"Geometry.{key}", "materials": [{"*": "Material.aw_cover"}],
                "textures": [f"Array.ok[{ok}]"]}
            lst.append({base + "_ok": f"{show}{ok} > 0"})
        rcs[base + "_ar"] = {
            "arrays": {"textures": {"Array.ar": AF.array_textures(g, ext_armor)}},
            "geometry": f"Geometry.{key}_a", "materials": [{"*": "Material.aw_cover"}],
            "textures": [f"Array.ar[{ar}]"], "color": AF.color_expr(g, ar)}
        lst.append({base + "_ar": f"{show}{ar} > 0"})
    desc["textures"].update(AF.texture_defs(cv["groups"], ext_armor))
    return rcs


def _apply_body_shape(r, cond, ns):
    """ชุด r: ตอนใส่โมเดลทรงตัวอยู่ (cond) สลับไปใช้โมเดลที่ไม่มีกล่องลำตัว"""
    doc = r["files"][f"RP/models/entity/{ns}/{r['id']}.geo.json"]
    main = doc["minecraft:geometry"][0]
    bones, removed = AF.without_body(main["bones"])
    if not removed:
        return
    gid = main["description"]["identifier"] + ".no_body"
    doc["minecraft:geometry"].append({"description": {**main["description"], "identifier": gid}, "bones": bones})
    desc = r["files"][f"RP/attachables/{ns}_{r['id']}.json"]["minecraft:attachable"]["description"]
    desc["geometry"]["aw_no_body"] = gid
    desc.setdefault("scripts", {}).setdefault("pre_animation", []).append(f"v.aw_no_body = {cond};")
    rc = r["render_controller"][1]
    rc["geometry"] = rc["geometry"].replace("Geometry.default", "(v.aw_no_body ? Geometry.aw_no_body : Geometry.default)")


# ─────────────────────────────────────────────────────────────
# [3] build ทั้งหมด
# ─────────────────────────────────────────────────────────────
def _manifests(conf, st, version, use_script, use_ui=False):
    name = conf["addon_name"]
    desc = conf["description"] or "Made with AddonWeb"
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
        for e in d["render_controllers"]:
            for rc in (e if isinstance(e, dict) else {e: 1}):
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
            if k.startswith(("wd_", "aw_sk_", "aw_wsk_")) and gid not in geos:
                errs.append(f"ตู้เสื้อผ้า: ไม่พบโมเดล {gid}")
        for k, tex in d.get("textures", {}).items():
            if k.startswith("wd_") and not (rp / (tex + ".png")).exists():
                errs.append(f"ตู้เสื้อผ้า: ไม่พบรูป {tex}.png")
        for k, aid in d.get("animations", {}).items():
            if k.startswith("wd_") and aid not in anims_ids:
                errs.append(f"ตู้เสื้อผ้า: ไม่พบอนิเมชั่น {aid}")
        for e in d.get("render_controllers", []):
            for rc in (e if isinstance(e, dict) else {e: 1}):
                if (".wd_" in rc or ".aw_sk_" in rc or ".aw_wsk_" in rc or ".aw_wcv_" in rc) and rc not in rcs:
                    errs.append(f"ตู้เสื้อผ้า: ไม่พบ render controller {rc}")
        # มีชุดในตู้ (ใช้ property) -> ต้องมี player ฝั่ง BP ที่ประกาศ property ด้วย
        if "q.property(" in pe.read_text("utf-8") and not (bp / "entities" / "player.json").exists():
            errs.append("ตู้เสื้อผ้า: ไม่มี BP/entities/player.json")
    return errs


def find_com_mojang(conf):
    if SANDBOX:                                   # บัญชีบนเว็บสาธารณะ: ไม่แตะเกมในเครื่องเจ้าของ
        return None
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

        # 🍒 ช่องโมเดลอก (ก่อนไอเทม/ตู้เสื้อผ้า: ทุกชิ้นต้องรู้ทรงอกก่อน จะได้ดันออกไปอยู่บนผิวอก)
        try:
            chest = CF.analyze_all(models, conf)
        except Exception as e:                            # ช่องโมเดลอกพัง ห้ามทำให้ทั้งแอดออนพัง
            log.exception("ช่องโมเดลอกพัง")
            chest = {"status": "error", "report": [{"level": "error", "msg": f"เกิดข้อผิดพลาดภายใน: {e}"}],
                     "file": None, "settings": dict(CF.DEFAULTS), "field": None, "part": None, "files": {},
                     "preview": None, "summary": None, "ext": [], "all": [], "chests": [], "default_value": 0}
        # อกที่ใช้ได้ทุกแบบ (ในเกมเลือกที่ตู้เสื้อผ้า หมวด "อก") — มีอย่างน้อย 1 แบบ = ชิ้นอื่นดันตามทรงอก
        chest_good = [c for c in chest.get("all") or [] if c["status"] in ("ok", "warn") and c.get("part")]
        if not chest_good and chest["status"] in ("ok", "warn") and chest.get("part"):
            chest_good = [chest]
        conf["_chest"] = chest if chest_good else None
        st = load_state()
        if chest_good:
            # ชิ้นที่ดันตามอก มีแบบละอก (ผู้ใช้ 19 พ.ย. 2026: มี 4 อก แล้วดันตามทรงรวมของทุกอก -> ห่างอกที่ใส่จริง)
            #   แบบหลัก = อกหลัก (ตอนเข้าเกม / ไฟล์ล่าสุด) · อกอื่น = แบบ .c<เลข> · ไม่ใส่อก = .nc
            cidx = st.setdefault("wardrobe_index", {}).setdefault("__chest", {})
            for c in chest_good:
                if c["file"] not in cidx:
                    cidx[c["file"]] = max(cidx.values(), default=0) + 1
                c["value"] = cidx[c["file"]]
            main_c = next((c for c in chest_good if c["file"] == chest.get("file")), chest_good[0])
            chest["field"] = main_c.get("field")
            chest["preview"], chest["preview_tex"] = main_c.get("preview"), main_c.get("preview_tex")
            chest["main_value"] = main_c["value"]
            chest["alt_fields"] = {c["value"]: c["field"] for c in chest_good if c is not main_c and c.get("field")}
            chest["values"] = [c["value"] for c in chest_good]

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
        version = [1, 0, st["build"] + 1]
        stage = out / "_building"
        shutil.rmtree(stage, ignore_errors=True)
        bp = stage / pack_folder_name(conf, "BP")
        rp = stage / pack_folder_name(conf, "RP")
        summary = {"time": time.time(), "reason": reason, "ok": False, "items": len(items),
                   "built": len(ready), "errors": [], "scan_warnings": scan_warns, "version": version,
                   "mcaddon": None, "seconds": 0}
        try:
            # ชุดแบบสกิน (ชิ้นสกิน/ชิ้นนูนใช้ลายชุดนี้ตอนใส่) + เกราะแอดออนอื่นแบบรูปเกราะ (layout armor)
            outfits = [r["outfit"] for r in ready if r.get("outfit")]
            ext_armor = []
            seen = {o["item"] for o in outfits}
            # ตู้เสื้อผ้า / ช่องโมเดลอก ตั้งชุดจากแอดออนอื่นได้เหมือนไอเทม
            for r in [*ready, *wd_results.values(), {"outfit_ext": (conf["_chest"] or {}).get("ext")}]:
                for o in r.get("outfit_ext") or []:
                    if o["item"] not in seen:
                        seen.add(o["item"])
                        (ext_armor if o.get("layout") == "armor" else outfits).append(o)
            cover_rcs = {}
            for r in ready:
                if r.get("cover"):
                    cover_rcs.update(_apply_cover(r, outfits, ext_armor, ns))
            # โมเดลเปลี่ยนทรงลำตัว (เอว): ตอนใส่อยู่ ชุดแบบสกินเอากล่องลำตัวออก ไม่งั้นบังเอวมิด
            shape = [wardrobe.worn_cond(r, ns, st) for r in wd_results.values()
                     if r["status"] in ("ok", "warn") and (r.get("render") or {}).get("body_shape")]
            shape += [f"q.equipped_item_any_tag('{r['skin_part']['slot']}', '{r['skin_part']['tag']}')"
                      for r in ready if r.get("body_shape")]
            if shape:
                for r in ready:
                    if r.get("outfit") and "chest" in r["outfit"]["groups"]:
                        _apply_body_shape(r, " || ".join(f"({c})" for c in shape), ns)
            # 🛡 accessories อยู่ข้างในเกราะ: ใส่เกราะทับส่วนไหน group ตรงนั้นหาย (ก่อนเขียนไฟล์ attachable)
            for r in ready:
                hb = r.get("armor_hide") or {}
                att = f"RP/attachables/{ns}_{r['id']}.json"
                if not hb or att not in r["files"]:
                    continue
                d_ = r["files"][att]["minecraft:attachable"]["description"]
                sc = d_.setdefault("scripts", {})
                pa = sc.get("pre_animation", [])
                sc["pre_animation"] = ([pa] if isinstance(pa, str) else list(pa)) + AH.pre_lines(set(hb.values()), ext_armor)
                rc = r["render_controller"][1]
                rc["part_visibility"] = merge_vis(rc.get("part_visibility"), [{bone: AH.visible(g)} for bone, g in hb.items()])
            # ไฟล์ของแต่ละไอเทม
            for r in ready:
                for rel, content in r["files"].items():
                    side, sub = rel.split("/", 1)
                    _write(bp if side == "BP" else rp, sub, content)
            # ซ่อนส่วนของตัวผู้เล่น: ไอเทมที่ใส่อยู่ในช่องเกราะช่องไหนก็ได้ มี tag hide_<ส่วน>
            slots = {}
            for r in ready:
                for p in r.get("hide_parts") or []:
                    slots.setdefault(p, set()).add(KINDS[r["kind"]]["slot"])
            hide = {p: HP.item_condition(ns, p, s) for p, s in slots.items()}
            # ตู้เสื้อผ้า -> player ของเกม + ไอเทมเปิดเมนู
            parts = [r["skin_part"] for r in ready if r.get("skin_part")]     # ชิ้นที่ใช้สกินผู้เล่น
            chest_cat = None
            chest_items = []
            if conf["_chest"]:
                # 🍒 โมเดลอก: ตัวผู้เล่นวาดตลอด (ลายตามสกิน/ชุด/เกราะ) ยกเว้นตอนใส่ชิ้นที่มีอกของตัวเอง (ไม่ซ้อนสองชั้น)
                own = [f"q.equipped_item_any_tag('{r['chest_fit']['slot']}', '{r['chest_fit']['tag']}')"
                       for r in ready if (r.get("chest_fit") or {}).get("mode") == "own"]
                own += [wardrobe.worn_cond(r, ns, st) for r in wd_results.values()
                        if r["status"] in ("ok", "warn") and r.get("render") and (r.get("chest_fit") or {}).get("mode") == "own"]
                hide_own = own and conf["_chest"]["settings"]["hide_with_own_chest"]
                # ในเกมเปิด/ปิด/เปลี่ยนอกได้: ตู้เสื้อผ้า หมวด "อก" (property ของผู้เล่น — ผู้ใช้ 19 พ.ย. 2026)
                #   เลขของแต่ละไฟล์จำไว้ใน state (เพิ่ม/ลบไฟล์ทีหลัง อกที่ผู้เล่นเลือกไว้ไม่สลับแบบ)
                #   + ไอเทม "อก <ชื่อ>" ใส่ช่องเสื้อ = ใส่อกนั้น (ผู้ใช้ 19 พ.ย. 2026: ใช้ได้ทั้งตู้เสื้อผ้าและไอเทม ไม่ฟิกโชว์ตลอด)
                #   ใส่ไอเทมอกอยู่ = ไอเทมชนะ (ไม่วาดอกสองชั้น)
                cprop = f"{ns}:wd_chest"
                item_on = f"q.equipped_item_any_tag('slot.armor.chest', '{CHEST_ITEM_TAG.format(ns=ns)}')"
                cidx = st.setdefault("wardrobe_index", {}).setdefault("__chest", {})
                chest_opts, chest_default = [], 0
                chest_items.clear()
                for c in chest_good:
                    if c["file"] not in cidx:
                        cidx[c["file"]] = max(cidx.values(), default=0) + 1
                    v = cidx[c["file"]]
                    tag_v = f"{ns}:chest_{v}"
                    worn = (f"q.is_alive && ((q.property('{cprop}') == {v} && !{item_on}) || "
                            f"q.equipped_item_any_tag('slot.armor.chest', '{tag_v}'))")
                    chest_items.append({"v": v, "name": "อก " + Path(c["file"]).stem, "tag": tag_v})
                    parts.append({**c["part"], "cond": worn + (f" && !({' || '.join(own)})" if hide_own else "")})
                    for rel, content in c["files"].items():
                        _write(rp, rel.split("/", 1)[1], content)
                    chest_opts.append({"value": v, "name": "อก " + Path(c["file"]).stem,
                                       "icon": "textures/items/chainmail_chestplate"})
                    if c["file"] == chest.get("default_file"):
                        chest_default = v
                chest_on = f"q.is_alive && (q.property('{cprop}') > 0 || {item_on})"
                cv_pre = f"v.aw_cv = q.is_alive ? {chest_value_expr(ns, [c['value'] for c in chest_good], f'q.property({chr(39)}{cprop}{chr(39)})')} : 0;"
                chest_cat = {"id": "__chest", "prop": cprop, "name": "อก (โมเดลอก)", "options": chest_opts, "on": chest_on,
                             "cv_pre": cv_pre,
                             "icon": "textures/items/chainmail_chestplate", "default": chest_default,
                             "top": max(cidx.values(), default=1)}
            fp_arms = [r["fp_arm"] for r in ready if r.get("fp_arm")]          # แขนโมเดลในมุมบุคคลที่ 1
            bounce = [r["chest_bounce"] for r in ready if r.get("chest_bounce")]   # 🍒 อกเด้งของไอเทม
            smooth = [r["smooth_entity"] for r in ready if r.get("smooth_entity")]  # หัวสมูททั้งหัว (ชุดที่ไม่มีหัว)
            wd_data = wardrobe.build(list(wd_results.values()), conf, st, bp, rp, _write, hide=hide, parts=parts,
                                     outfits=outfits, ext_armor=ext_armor, fp_arms=fp_arms, bounce=bounce,
                                     smooth=smooth, chest_cat=chest_cat if conf["_chest"] else None,
                                     persona=_persona_png(models))
            _apply_wardrobe_priority(ready, wd_results, ns, st, cover_rcs)   # ตู้เสื้อผ้าชนะ: ไม่วาดทับกัน
            for r in ready:
                for rel in r.pop("_rewrite", []):
                    _write(rp, rel.split("/", 1)[1], r["files"][rel])
            if wd_data:
                hide = wd_data.pop("hide_conds", hide)            # รวมของตู้เสื้อผ้าแล้ว (ไม่ใส่ในสคริปต์)
                if not wd_data["categories"]:                     # แค่ชิ้นสกินของไอเทม ไม่มีชุดในตู้ -> ไม่ต้องมีเมนู
                    wd_data = None
                else:
                    import ownerlock as OL
                    wd_data["owners"] = OL.addon_owners(conf) or []   # 🎮 ล็อกเจ้าของ: คนอื่นเปิดตู้ไม่ได้
            if hide:
                van = vanilla.load(conf)["player.render_controllers.json"]["render_controllers"]
                write_json(rp / "render_controllers" / "player.render_controllers.json", HP.override(van, hide))
            tex_data = {r["icon_key"]: {"textures": r["icon_texture"]} for r in ready}
            if wd_data:
                write_json(bp / "items" / f"{ns}_wardrobe.json", wardrobe.item_json(conf))
                write_bytes(rp / "textures" / ns / "wardrobe" / "_menu.png", settings.current_wardrobe_icon())
                tex_data[f"{ns}_wardrobe"] = {"textures": f"textures/{ns}/wardrobe/_menu"}
                summary["wardrobe"] = sum(len(c["options"]) for c in wd_data["categories"] if c["id"] != "__chest")
            if chest_items:                                   # 🍒 ไอเทมอก: ใส่ช่องเสื้อ = ใส่อกแบบนั้น (ตัวผู้เล่นวาดอกเอง)
                write_bytes(rp / "textures" / ns / "chest_icon.png", fallback_icon("chest", (230, 140, 160)))
                tex_data[f"{ns}_chest_icon"] = {"textures": f"textures/{ns}/chest_icon"}
                for ci in chest_items:
                    write_json(bp / "items" / f"{ns}_chest_{ci['v']}.json", _chest_item_json(conf, ci))
            # ไฟล์รวม
            use_script = any(r.get("script") for r in ready) or bool(wd_data)
            bpm, rpm = _manifests(conf, st, version, use_script, use_ui=bool(wd_data))
            write_json(bp / "manifest.json", bpm)
            write_json(rp / "manifest.json", rpm)
            icon = settings.current_pack_icon()          # ไอคอนที่ตั้งในเว็บ (ไม่มี = รูปเริ่มต้น)
            write_bytes(bp / "pack_icon.png", icon)
            write_bytes(rp / "pack_icon.png", icon)
            write_json(rp / "textures" / "item_texture.json", {
                "resource_pack_name": ns, "texture_name": "atlas.items", "texture_data": tex_data})
            item_rcs = {**{r["render_controller"][0]: r["render_controller"][1] for r in ready}, **cover_rcs}
            if item_rcs:          # มีแต่ชุดในตู้ ไม่มีไอเทม -> ห้ามเขียนไฟล์เปล่า (เกมฟ้อง "Required child controller.render... not found")
                write_json(rp / "render_controllers" / f"{ns}.render_controllers.json", {
                    "format_version": "1.8.0", "render_controllers": item_rcs})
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
                write_text(bp / "scripts" / "items_data.js",
                           "// สร้างอัตโนมัติจาก *.item.json — ห้ามแก้ตรงนี้\nexport const ITEMS = "
                           + json.dumps(data, ensure_ascii=False, indent=2) + ";\n")
                shutil.copy2(APP / "templates" / "main.js", bp / "scripts" / "main.js")
                entry = ['import "./main.js";']
                if wd_data:
                    write_text(bp / "scripts" / "wardrobe_data.js",
                               "// สร้างอัตโนมัติจากตู้เสื้อผ้า — ห้ามแก้ตรงนี้\nexport const WD = "
                               + json.dumps(wd_data, ensure_ascii=False, indent=2) + ";\n")
                    shutil.copy2(APP / "templates" / "wardrobe.js", bp / "scripts" / "wardrobe.js")
                    entry.append('import "./wardrobe.js";')
                write_text(bp / "scripts" / "index.js", "// สร้างอัตโนมัติ\n" + "\n".join(entry) + "\n")

            errs = verify(bp, rp, no_attachable={f"{ns}:wardrobe"} | {f"{ns}:chest_{ci['v']}" for ci in chest_items})
            if errs:
                summary["errors"] = errs
                raise RuntimeError("ตรวจแพ็กไม่ผ่าน: " + "; ".join(errs[:5]))
            # 🔒 ล็อกโค้ดทุกครั้ง (บังคับ): สุ่มชื่อทุกอย่างใหม่ทุก build กุญแจเก็บที่ data/lock_keys (บนเซิร์ฟเวอร์เท่านั้น)
            #    -> .mcaddon ที่ export ล็อกอยู่แล้วเสมอ แกะได้แค่ในเว็บ แล้วตรวจซ้ำว่าแพ็กยังครบ
            lock_id, n_names = codelock.lock(bp, rp, ns, DATA / "lock_keys")
            errs = verify(bp, rp, no_attachable={f"{ns}:wardrobe"} | {f"{ns}:chest_{ci['v']}" for ci in chest_items})
            if errs:
                summary["errors"] = ["ล็อกโค้ดแล้วแพ็กไม่ครบ: " + e for e in errs]
                raise RuntimeError("ล็อกโค้ดแล้วตรวจแพ็กไม่ผ่าน: " + "; ".join(errs[:5]))
            summary["locked"] = {"id": lock_id, "names": n_names}
            log.info("🔒 ล็อกโค้ดแล้ว (สุ่มชื่อ %d ชื่อ, กุญแจ %s)", n_names, lock_id)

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
        LAST["chest"] = {k: v for k, v in chest.items() if k not in ("field", "skin_bones", "files", "part", "all")}
        LAST["chest"]["previews"] = {c["file"]: {"preview": c.get("preview"), "preview_tex": c.get("preview_tex"),
                                                 "report": c.get("report"), "status": c["status"]}
                                     for c in chest.get("all") or []}
        summary["chest"] = {"status": chest["status"], "file": chest.get("file")}
        conf.pop("_chest", None)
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
