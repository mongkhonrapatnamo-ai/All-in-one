# -*- coding: utf-8 -*-
"""
wardrobe_attach.py - ผูกโมเดลเข้ากับส่วนของร่างกาย + ซ่อนส่วนเดิมของผู้เล่น
================================================================================
ปัญหาที่แก้: โมเดลซ้อน (ทรงผม/หมวก/ปีก) ถูกวาดทับตัวผู้เล่น แต่หัว/ตัวของสกิน
มายคราฟยังอยู่ข้างใต้ → เห็นซ้อนกันสองชั้น

ที่นี่ทำ 2 อย่าง
  1) "เชื่อม" (attach)  - รู้ว่าโมเดลเกาะกับกระดูกไหน
       - ถ้าไฟล์ .geo.json บอกไว้แล้ว (มี "binding" หรือ cube อยู่ในกระดูกชื่อ vanilla)
         → อ่านมาใช้เลย
       - ถ้าไม่บอก → ให้ผู้ใช้เลือกส่วนของร่างกาย แล้วเรา "สานโครง" ให้
         (ยัดโครงกระดูกของผู้เล่นลงไปในไฟล์โมเดล แล้วแขวนกระดูกของโมเดลไว้ใต้ส่วนนั้น
          อนิเมชั่นของเกม/ของแอดออน host จะขยับตามชื่อกระดูกให้เอง)
  2) "แทนที่" (replace) - ซ่อนกระดูกของส่วนนั้นบนตัวผู้เล่นตอนที่ใส่ชุดนี้อยู่
       ทำผ่าน part_visibility ของ render controller ที่วาดตัวผู้เล่น
       (part_visibility คุมทีละกระดูก ไม่ลามไปลูก - ยืนยันจาก controller ของเกมเอง
        ที่ปิด "*" แล้วเปิดเฉพาะ rightArm ซึ่งเป็นลูกของ body)

ไฟล์โมเดลต้นฉบับจะถูกสำรองไว้ที่ <แอดออน>/_wardrobe_src/ (นอก RP) ก่อนสาน
เปลี่ยนส่วนที่เชื่อมทีหลังได้เรื่อย ๆ เพราะเราสานจากต้นฉบับใหม่ทุกครั้ง
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

# ที่เก็บไฟล์โมเดลต้นฉบับก่อนสานโครง - ต้องอยู่ "นอก" RP
# ถ้าเก็บใน RP/models/entity เกมจะเจอ geometry id ซ้ำสองไฟล์ = content error ทั้งแพ็ค
SRC_DIR = "_wardrobe_src"

# ── ส่วนของร่างกายที่เลือกได้ ────────────────────────────────────────────────
# bones = ชื่อกระดูก vanilla ของส่วนนั้น (ตัวแรก = จุดที่เอาโมเดลไปแขวน)

PARTS = [
    {"id": "head",     "label": "หัว (Head)",          "bones": ["head", "hat"]},
    {"id": "body",     "label": "ลำตัว (Body)",         "bones": ["body", "jacket"]},
    {"id": "rightArm", "label": "แขนขวา (Right arm)",   "bones": ["rightArm", "rightSleeve"]},
    {"id": "leftArm",  "label": "แขนซ้าย (Left arm)",   "bones": ["leftArm", "leftSleeve"]},
    {"id": "rightLeg", "label": "ขาขวา (Right leg)",    "bones": ["rightLeg", "rightPants"]},
    {"id": "leftLeg",  "label": "ขาซ้าย (Left leg)",    "bones": ["leftLeg", "leftPants"]},
    {"id": "waist",    "label": "สะโพก/เอว (Waist)",    "bones": ["waist"]},
    {"id": "root",     "label": "ทั้งตัว (Root)",       "bones": ["root"]},
]
PART_IDS = [p["id"] for p in PARTS]
PART_BY_ID = {p["id"]: p for p in PARTS}
# ชื่อกระดูก (พิมพ์เล็ก) -> part id
BONE_TO_PART = {b.lower(): p["id"] for p in PARTS for b in p["bones"]}

# ส่วนที่ "ซ่อนแล้วพัง" - root/waist ไม่มี cube อยู่แล้ว ซ่อนไปก็ไม่ได้อะไร
NO_HIDE_PARTS = {"root", "waist"}

# บทบาทของโมเดลที่ส่วนนั้น - ต่างกันตรง "ซ่อนอะไร / โดนซ่อนไหม"
#   main      = ชิ้นหลักของส่วนนั้น (ทรงผม/หัว/ทรงตัว) -> ซ่อนส่วนเดิมของผู้เล่น
#               และซ่อนชิ้นหลักของหมวดอื่นที่เกาะส่วนเดียวกัน (เห็นแค่ชิ้นนี้ชิ้นเดียว)
#   accessory = ของตกแต่ง (ที่คาดผม/หมวก/ต่างหู) -> ซ้อนทับเฉย ๆ ไม่ซ่อนใคร ไม่โดนใครซ่อน
ROLES = [
    {"id": "main",      "label": "ชิ้นหลัก — แทนที่ส่วนนั้น (เห็นแค่โมเดลนี้)"},
    {"id": "accessory", "label": "ของตกแต่ง — ซ้อนทับ ไม่ซ่อนอะไร"},
]
ROLE_IDS = [r["id"] for r in ROLES]
ROLE_BY_ID = {r["id"]: r for r in ROLES}
DEFAULT_ROLE = "accessory"


def role_of(entry):
    """บทบาทของโมเดล - รองรับข้อมูลเก่าที่ยังเป็น replace: true/false"""
    role = (entry or {}).get("role")
    if role in ROLE_BY_ID:
        return role
    return "main" if (entry or {}).get("replace") else DEFAULT_ROLE


def is_main(entry):
    return role_of(entry) == "main" and (entry or {}).get("attach") not in (None, "", *NO_HIDE_PARTS)

# โครงกระดูก geometry.humanoid.custom ของเกม (ก๊อปค่า pivot มาจากไฟล์เกมจริง)
VANILLA_SKELETON = [
    {"name": "root",        "parent": None,       "pivot": [0.0, 0.0, 0.0]},
    {"name": "waist",       "parent": "root",     "pivot": [0.0, 12.0, 0.0]},
    {"name": "body",        "parent": "waist",    "pivot": [0.0, 24.0, 0.0]},
    {"name": "head",        "parent": "body",     "pivot": [0.0, 24.0, 0.0]},
    {"name": "hat",         "parent": "head",     "pivot": [0.0, 24.0, 0.0]},
    {"name": "jacket",      "parent": "body",     "pivot": [0.0, 24.0, 0.0]},
    {"name": "cape",        "parent": "body",     "pivot": [0.0, 24.0, 3.0]},
    {"name": "rightArm",    "parent": "body",     "pivot": [-5.0, 22.0, 0.0]},
    {"name": "rightSleeve", "parent": "rightArm", "pivot": [-5.0, 22.0, 0.0]},
    {"name": "leftArm",     "parent": "body",     "pivot": [5.0, 22.0, 0.0]},
    {"name": "leftSleeve",  "parent": "leftArm",  "pivot": [5.0, 22.0, 0.0]},
    {"name": "rightLeg",    "parent": "root",     "pivot": [-1.9, 12.0, 0.0]},
    {"name": "rightPants",  "parent": "rightLeg", "pivot": [-1.9, 12.0, 0.0]},
    {"name": "leftLeg",     "parent": "root",     "pivot": [1.9, 12.0, 0.0]},
    {"name": "leftPants",   "parent": "leftLeg",  "pivot": [1.9, 12.0, 0.0]},
]


# ── อ่าน .geo.json ที่มีคอมเมนต์ // หรือ /* */ ───────────────────────────────

def strip_jsonc(text):
    """ตัดคอมเมนต์ออกจาก json โดยไม่แตะข้อความในสตริง"""
    out = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            out.append(c)
            i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(c)
        i += 1
    text = "".join(out)
    return re.sub(r",(\s*[}\]])", r"\1", text)


def load_geo(path):
    """อ่านไฟล์ .geo.json (ทนคอมเมนต์) - คืน dict"""
    text = Path(path).read_text(encoding="utf-8-sig")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return json.loads(strip_jsonc(text))


def geo_blocks(data):
    """คืน [(identifier, block)] รองรับทั้ง format 1.12 และแบบเก่า 1.8"""
    out = []
    if isinstance(data, dict) and "minecraft:geometry" in data:
        for block in data["minecraft:geometry"]:
            ident = (block.get("description") or {}).get("identifier") or ""
            out.append((ident, block))
    elif isinstance(data, dict):
        for key, block in data.items():
            if str(key).startswith("geometry."):
                out.append((str(key).split(":")[0], block))
    return out


def geo_block(data, geometry=None):
    """block ของ geometry ที่ต้องการ (ไม่ระบุ = อันแรก)"""
    blocks = geo_blocks(data)
    if not blocks:
        return None
    if geometry:
        for ident, block in blocks:
            if ident == geometry:
                return block
    return blocks[0][1]


def bones_of(block):
    return list((block or {}).get("bones") or [])


def has_cubes(bone):
    return bool(bone.get("cubes")) or bool(bone.get("poly_mesh")) or bool(bone.get("texture_meshes"))


# ── ตรวจว่าโมเดลบอก "เชื่อมกับอะไร" ไว้แล้วหรือยัง ──────────────────────────

_BINDING_NAME = re.compile(r"'([^']+)'")


def binding_bone(bone):
    """ชื่อกระดูกที่ field "binding" ระบุไว้ (ถ้าเป็นสตริงตรง ๆ)"""
    raw = bone.get("binding")
    if not isinstance(raw, str):
        return None
    m = _BINDING_NAME.search(raw)
    return m.group(1) if m else None


def detect_attach(bones):
    """เดาว่าโมเดลนี้เกาะส่วนไหน

    คืน (part_id | None, source, detail)
      source = "file"   ไฟล์บอกไว้เอง (มี binding)
               "auto"   cube อยู่ในกระดูกชื่อ vanilla อยู่แล้ว
               ""       ไม่รู้ - ต้องให้ผู้ใช้เลือก
    """
    for bone in bones:
        name = binding_bone(bone)
        if name and name.lower() in BONE_TO_PART:
            return BONE_TO_PART[name.lower()], "file", f'binding: "{name}"'

    # cube แขวนอยู่ใต้กระดูกชื่อ vanilla อยู่แล้ว → อนิเมชั่นขยับให้อยู่แล้ว
    # (ไล่ขึ้นหาพ่อตัวแรกที่ชื่อตรงกับ vanilla เช่น mb_band -> head)
    parent_of = {str(b.get("name", "")).lower():
                 (str(b["parent"]).lower() if b.get("parent") else None) for b in bones}
    score, hit = {}, {}
    for bone in bones:
        if not has_cubes(bone):
            continue
        weight = max(len(bone.get("cubes") or []), 1)
        node, seen = str(bone.get("name", "")).lower(), set()
        while node and node not in seen:
            seen.add(node)
            part = BONE_TO_PART.get(node)
            if part:
                score[part] = score.get(part, 0) + weight
                hit.setdefault(part, set()).add(node)
                break
            node = parent_of.get(node)
    if score:
        best = max(PART_IDS, key=lambda p: (score.get(p, 0), -PART_IDS.index(p)))
        names = ", ".join(sorted(hit.get(best, {best})))
        return best, "auto", f"cube แขวนอยู่ใต้กระดูก {names}"
    return None, "", ""


def loose_mesh_bones(bones):
    """กระดูกที่มีเมช แต่ไล่ขึ้นไปแล้วไม่เจอกระดูกชื่อ vanilla เลย = ไม่เกาะอะไร ไม่ขยับตามตัว"""
    parent_of = {str(b.get("name", "")).lower():
                 (str(b["parent"]).lower() if b.get("parent") else None) for b in bones}
    out = []
    for bone in bones:
        if not has_cubes(bone) or binding_bone(bone):
            continue
        node, seen, bound = str(bone.get("name", "")).lower(), set(), False
        while node and node not in seen:
            seen.add(node)
            if node in BONE_TO_PART:
                bound = True
                break
            node = parent_of.get(node)
        if not bound:
            out.append(bone.get("name", ""))
    return out


# ── กระดูกที่ต้องซ่อน เมื่อ "แทนที่" ส่วนนั้น ────────────────────────────────

_NORM_TRAIL = re.compile(r"\d+$")


def _norm_bone(name):
    """ทำชื่อกระดูกให้เทียบกันได้: พิมพ์เล็ก, ตัด P นำหน้า (PHead→head), ตัดเลขท้าย (PBody2→body)"""
    low = str(name or "").lower()
    cand = {low, _NORM_TRAIL.sub("", low)}
    if low.startswith("p") and len(low) > 1:
        cut = low[1:]
        cand.add(cut)
        cand.add(_NORM_TRAIL.sub("", cut))
    return cand


def hide_bones_for(bones, part):
    """ชื่อกระดูก (ที่มี cube จริง) ในโครงนี้ ที่นับเป็นส่วน `part`

    จับทั้งชื่อ vanilla ตรง ๆ (head, hat) และชื่อแบบ host ที่ใส่ P นำหน้า/เลขต่อท้าย
    (PHead, PBody1, PBody2, PRightArm2 …) ซึ่งเป็นแพตเทิร์นที่ Epic Fight ใช้
    """
    want = {b.lower() for b in PART_BY_ID.get(part, {}).get("bones", [])}
    if not want:
        return []
    out = []
    for bone in bones:
        if not has_cubes(bone):
            continue
        name = str(bone.get("name", ""))
        if _norm_bone(name) & want:
            out.append(name)
    return out


# ── โครงกระดูกที่จะเอาไปสานให้โมเดล ─────────────────────────────────────────

def _dedupe(bones):
    seen, out = set(), []
    for b in bones:
        name = str(b.get("name", ""))
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())
        out.append(b)
    return out


def skeleton_bones(paths, w):
    """โครงกระดูกของ "ตัวผู้เล่นที่จะเอาโมเดลไปเกาะ"

    host mode → ใช้โครงของแอดออนเขาเอง (ตัด cube ออก) เพราะชื่อ/pivot ต้องตรงของเขา
                (Epic Fight ใส่กระดูกชื่อ vanilla ไว้ในโครงตัวเองอยู่แล้ว
                 โมเดลที่สานด้วยโครงนี้จึงตามได้ทั้งโหมดปกติและโหมด combat)
    ไม่ใช่ host → โครง humanoid.custom ของเกม
    """
    bones = None
    if w.host:
        for geo_path in _host_player_geo_files(paths):
            try:
                data = load_geo(geo_path)
            except Exception:
                continue
            block = geo_block(data)
            got = bones_of(block)
            if got:
                bones = got
                break
    if not bones:
        return [dict(b) for b in VANILLA_SKELETON]
    out = []
    for b in _dedupe(bones):
        item = {"name": b["name"], "pivot": list(b.get("pivot") or [0, 0, 0])}
        if b.get("parent"):
            item["parent"] = b["parent"]
        if b.get("rotation"):
            item["rotation"] = list(b["rotation"])
        out.append(item)
    # กระดูก vanilla ที่โครงเขาไม่มี - เติมให้ ไม่งั้นเลือกส่วนนั้นแล้วโมเดลไม่ตาม
    have = {str(b["name"]).lower() for b in out}
    for v in VANILLA_SKELETON:
        if v["name"].lower() in have:
            continue
        parent = v.get("parent")
        if parent and parent.lower() not in have:
            parent = out[0]["name"] if out else None
        item = {"name": v["name"], "pivot": list(v["pivot"])}
        if parent:
            item["parent"] = parent
        out.append(item)
        have.add(v["name"].lower())
    return out


def _host_player_geo_files(paths):
    """ไฟล์ .geo.json ที่น่าจะเป็นโมเดลตัวผู้เล่นของ host (เรียงตัวที่น่าจะใช่ก่อน)"""
    ent = paths.rp / "entity" / "player.entity.json"
    want = []
    try:
        desc = load_geo(ent)["minecraft:client_entity"]["description"]
        default = (desc.get("geometry") or {}).get("default")
        if default and default != "geometry.humanoid.custom":
            want.append(default)
    except Exception:
        pass
    models = sorted((paths.rp / "models" / "entity").glob("*.geo.json"))
    hit, rest = [], []
    for f in models:
        try:
            ids = [i for i, _ in geo_blocks(load_geo(f))]
        except Exception:
            continue
        (hit if any(i in want for i in ids) else rest).append(f)
    return hit


def player_body_geometries(paths, w):
    """โครงตัวผู้เล่นทุกอันที่อาจถูกวาด -> {geometry id: [bones]}

    ไม่ใช่ host = มีแค่ humanoid.custom (ของเกม เราไม่มีไฟล์ - ใช้โครงมาตรฐาน)
    """
    out = {"geometry.humanoid.custom": [dict(b, cubes=[{}]) for b in VANILLA_SKELETON
                                        if b["name"].lower() in BONE_TO_PART]}
    if not w.host:
        return out
    for f in sorted((paths.rp / "models" / "entity").glob("*.geo.json")):
        try:
            data = load_geo(f)
        except Exception:
            continue
        for ident, block in geo_blocks(data):
            bones = bones_of(block)
            if ident and bones and any(has_cubes(b) for b in bones):
                out[ident] = bones
    return out


# ── สานโครงเข้าไฟล์โมเดล ────────────────────────────────────────────────────

def source_copy(paths, rp_file):
    """สำเนาต้นฉบับของไฟล์โมเดล (สร้างครั้งแรกที่เรียก) - คืน Path"""
    rel = Path(rp_file).name
    backup = paths.root / SRC_DIR / rel
    live = paths.rp / rp_file
    if not backup.exists():
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(live, backup)
    return backup


def weave(paths, rp_file, geometry, part, skeleton):
    """เขียนไฟล์โมเดลใหม่ ให้กระดูกของโมเดลแขวนอยู่ใต้ส่วน `part` ของโครงผู้เล่น

    - อ่านจากต้นฉบับเสมอ → เปลี่ยนส่วนที่เชื่อมทีหลังได้ ไม่สานซ้อนกันเอง
    - กระดูกของโมเดลที่ชื่อชนกับโครง จะถูกเปลี่ยนชื่อ (กันโดนอนิเมชั่นขยับซ้ำสองรอบ)
    คืน dict สรุปสิ่งที่ทำ
    """
    anchor = PART_BY_ID[part]["bones"][0]
    src = source_copy(paths, rp_file)
    data = load_geo(src)
    blocks = geo_blocks(data)
    if not blocks:
        raise ValueError(f"ไฟล์ {rp_file} ไม่มี geometry")

    skel_names = {str(b["name"]).lower() for b in skeleton}
    if anchor.lower() not in skel_names:
        raise ValueError(f"โครงกระดูกของแอดออนนี้ไม่มีกระดูกชื่อ {anchor}")

    renamed, dropped_all, touched = {}, set(), 0
    for ident, block in blocks:
        if geometry and ident != geometry:
            continue
        bones = bones_of(block)
        if not bones:
            continue
        prefix = "wd_" + re.sub(r"[^a-z0-9_]+", "_", str(ident).lower().replace("geometry.", "")) + "_"
        # กระดูกเปล่าที่ชื่อตรงกับโครง = โครงเก่า (เคยสานไว้ / ผู้ใช้ทำเอง) - ตัดทิ้ง
        # ไม่งั้นสานซ้ำแล้วกระดูกซ้อนกันสองชุด
        drop = {str(b.get("name", "")).lower() for b in bones
                if not has_cubes(b) and str(b.get("name", "")).lower() in skel_names}
        keep = [b for b in bones if str(b.get("name", "")).lower() not in drop]
        clash = {str(b.get("name", "")).lower() for b in keep} & skel_names
        new_bones = []
        for b in keep:
            b = dict(b)
            name = str(b.get("name", ""))
            if name.lower() in clash:
                b["name"] = prefix + name
                renamed[name] = b["name"]
            parent = str(b.get("parent") or "")
            if not parent or parent.lower() in drop:
                b["parent"] = anchor          # กระดูกราก / ลูกของโครงเก่า -> ใต้ส่วนที่เลือก
            elif parent.lower() in clash:
                b["parent"] = prefix + parent
            new_bones.append(b)
        block["bones"] = [dict(s) for s in skeleton] + new_bones
        dropped_all |= drop
        touched += 1
    if not touched:
        raise ValueError(f"ไม่เจอ geometry {geometry} ในไฟล์ {rp_file}")

    out = paths.rp / rp_file
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"anchor": anchor, "renamed": renamed, "dropped": sorted(dropped_all), "geometries": touched}


def unweave(paths, rp_file):
    """คืนไฟล์โมเดลกลับเป็นต้นฉบับ (ถ้ามีสำเนา)"""
    backup = paths.root / SRC_DIR / Path(rp_file).name
    if not backup.exists():
        return False
    shutil.copy2(backup, paths.rp / rp_file)
    return True


# ── สรุปสถานะของโมเดลหนึ่งตัว (ให้หน้า UI ใช้) ───────────────────────────────

def model_info(paths, w, geometry):
    """ข้อมูลการเชื่อม/แทนที่ของโมเดลตัวหนึ่ง"""
    entry = (w.models or {}).get(geometry) or {}
    info = {
        "geometry": geometry,
        "file": entry.get("file", ""),
        "attach": entry.get("attach", ""),
        "attach_source": entry.get("attach_source", ""),
        "role": role_of(entry),
        "replace": role_of(entry) == "main",      # ชื่อเก่า - เผื่อของที่ยังอ่านคีย์นี้อยู่
        "woven": bool(entry.get("woven")),
        "detected": "", "detected_source": "", "detected_detail": "",
        "bones": [], "loose": [], "error": "",
    }
    path = paths.rp / entry.get("file", "")
    if not entry.get("file") or not path.exists():
        info["error"] = "หาไฟล์โมเดลไม่เจอ"
        return info
    try:
        bones = bones_of(geo_block(load_geo(path), geometry))
    except Exception as err:
        info["error"] = f"อ่านไฟล์โมเดลไม่ได้: {err}"
        return info
    info["bones"] = [b.get("name", "") for b in bones if has_cubes(b)]
    src = paths.root / SRC_DIR / Path(entry["file"]).name
    detect_from = bones
    if entry.get("woven") and src.exists():
        try:
            detect_from = bones_of(geo_block(load_geo(src), geometry))
        except Exception:
            pass
    part, source, detail = detect_attach(detect_from)
    info["detected"] = part or ""
    info["detected_source"] = source
    info["detected_detail"] = detail
    info["loose"] = loose_mesh_bones(bones)
    return info


def apply_attach(paths, w, geometry, part, role):
    """ตั้งค่าเชื่อม + บทบาทให้โมเดล แล้วสานโครงถ้าจำเป็น - คืนข้อความสรุป

    role = "main" (แทนที่ส่วนนั้น) | "accessory" (ซ้อนทับเฉย ๆ)
    รับ True/False แบบเก่าได้ด้วย
    """
    if isinstance(role, bool):
        role = "main" if role else "accessory"
    if role not in ROLE_BY_ID:
        role = DEFAULT_ROLE
    entry = (w.models or {}).get(geometry)
    if not entry:
        raise ValueError(f"ไม่เจอโมเดล {geometry} ในทะเบียน")
    part = part or ""
    if part and part not in PART_BY_ID:
        raise ValueError(f"ส่วนของร่างกายไม่ถูกต้อง: {part}")

    lines = []
    if not part:
        if entry.get("woven"):
            unweave(paths, entry["file"])
            lines.append("คืนไฟล์โมเดลเป็นต้นฉบับแล้ว")
        entry["attach"] = ""
        entry["attach_source"] = ""
        entry["woven"] = False
        entry["role"] = DEFAULT_ROLE
        entry.pop("replace", None)
        lines.append("ไม่เชื่อมกับส่วนไหน (โมเดลลอยอิสระตามเดิม)")
        return " · ".join(lines)

    src_path = paths.root / SRC_DIR / Path(entry["file"]).name
    base = src_path if (entry.get("woven") and src_path.exists()) else paths.rp / entry["file"]
    base_bones = bones_of(geo_block(load_geo(base), geometry))
    detected, source, _detail = detect_attach(base_bones)
    loose = loose_mesh_bones(base_bones)

    if detected == part and not loose:
        # ไฟล์เกาะส่วนนี้อยู่แล้ว - ไม่ต้องแตะไฟล์
        if entry.get("woven"):
            unweave(paths, entry["file"])
            entry["woven"] = False
        entry["attach_source"] = source
        lines.append(f"ไฟล์โมเดลเกาะ «{PART_BY_ID[part]['label']}» อยู่แล้ว ไม่ต้องแก้ไฟล์")
    else:
        res = weave(paths, entry["file"], geometry, part, skeleton_bones(paths, w))
        entry["woven"] = True
        entry["attach_source"] = "manual"
        lines.append(f"สานโครงให้เกาะ «{PART_BY_ID[part]['label']}» (กระดูก {res['anchor']}) แล้ว")
        if res["renamed"]:
            lines.append("เปลี่ยนชื่อกระดูกที่ชนกับโครง: " + ", ".join(sorted(res["renamed"])))
        if loose and detected == part:
            lines.append("กระดูกที่ยังไม่เกาะอะไร: " + ", ".join(loose) + " - สานให้แล้ว")
    entry["attach"] = part
    if part in NO_HIDE_PARTS:
        role = DEFAULT_ROLE
    entry["role"] = role
    entry.pop("replace", None)
    lines.append("ชิ้นหลัก - ซ่อนส่วนเดิมของผู้เล่นและชิ้นหลักของหมวดอื่นที่ส่วนเดียวกัน"
                 if role == "main" else "ของตกแต่ง - ซ้อนทับเฉย ๆ ไม่ซ่อนอะไร")
    return " · ".join(lines)


# ── แขนเล็ก (slim) / แขนใหญ่ (classic) ──────────────────────────────────────
#
# มายคราฟมีตัวผู้เล่น 2 ทรง: แขนหนา 4px (Steve/Classic) กับแขนบาง 3px (Alex/Slim)
# เกมสลับ geometry.humanoid.custom <-> customSlim ให้เองตามสกินของผู้เล่น
# แต่ **ไม่มี Molang query ให้แพ็คอ่านว่าผู้เล่นใช้ทรงไหน** (ตรวจในไฟล์เกม 1.26.40 แล้ว)
# ตู้เสื้อผ้าเลยทำเป็น "โหมด" ให้ผู้เล่นเลือกเองในเมนู แล้วสลับโมเดลตามที่เลือก
#
# สูตรแปลง classic -> slim ก๊อปมาจากส่วนต่างจริงของ humanoid.custom กับ customSlim:
#   pivot ของกระดูกแขน      y -= 0.5
#   cube กว้าง >= 4         size.x -= 1  (แขนขวา origin.x += 1 - ขอบด้านนอกเข้ามา 1px)
#   cube ทุกอัน             origin.y -= 0.5
#   cube เล็กกว่า 4 (ของตกแต่ง) เลื่อนเข้าหาตัว 0.5 ให้เกาะแขนที่บางลง

SLIM_DROP = 0.5            # แขน slim ห้อยต่ำกว่า classic เท่านี้
ARM_PARTS = ("rightArm", "leftArm")


def _arm_bone_side(bones):
    """{ชื่อกระดูก (พิมพ์เล็ก): 'right' | 'left'} - กระดูกแขนและลูกหลานทั้งหมด"""
    side_of, parent_of = {}, {}
    for b in bones:
        name = str(b.get("name", "")).lower()
        parent_of[name] = str(b["parent"]).lower() if b.get("parent") else None
        for part in ARM_PARTS:
            if _norm_bone(name) & {x.lower() for x in PART_BY_ID[part]["bones"]}:
                side_of[name] = "right" if part == "rightArm" else "left"
    out = dict(side_of)
    for name in parent_of:
        node, seen = name, set()
        while node and node not in seen:
            seen.add(node)
            if node in side_of:
                out[name] = side_of[node]
                break
            node = parent_of.get(node)
    return out


def has_arms(bones):
    """โมเดลนี้มีเมชอยู่บนแขนไหม (ถ้าไม่มี ทำรุ่นแขนเล็กไปก็ไม่ต่าง)"""
    side = _arm_bone_side(bones)
    return any(has_cubes(b) and str(b.get("name", "")).lower() in side for b in bones)


def slim_bones(bones):
    """คืน (bones ฉบับแขนเล็ก, รายการกระดูกที่ถูกแก้)"""
    side = _arm_bone_side(bones)
    out, touched = [], []
    for b in bones:
        b = json.loads(json.dumps(b))          # ก๊อปลึก ไม่แตะของเดิม
        name = str(b.get("name", "")).lower()
        arm = side.get(name)
        if not arm:
            out.append(b)
            continue
        changed = False
        pivot = b.get("pivot")
        if isinstance(pivot, list) and len(pivot) == 3:
            pivot[1] = round(pivot[1] - SLIM_DROP, 4)
            changed = True
        for cube in b.get("cubes") or []:
            origin, size = cube.get("origin"), cube.get("size")
            if not (isinstance(origin, list) and isinstance(size, list) and len(origin) == 3):
                continue
            origin[1] = round(origin[1] - SLIM_DROP, 4)
            if size[0] >= 4:                   # กล่องแขนจริง - บางลง 1px จากขอบด้านนอก
                size[0] = round(size[0] - 1, 4)
                if arm == "right":
                    origin[0] = round(origin[0] + 1, 4)
            else:                              # ของตกแต่งบนแขน - ขยับเข้าหาตัวครึ่งพิกเซล
                origin[0] = round(origin[0] + (SLIM_DROP if arm == "right" else -SLIM_DROP), 4)
            changed = True
        if changed:
            touched.append(b.get("name", ""))
        out.append(b)
    return out, touched


def slim_geometry_id(geometry):
    return f"{geometry}_slim"


def make_slim(paths, w, geometry):
    """สร้างไฟล์โมเดลรุ่นแขนเล็กจากรุ่นแขนใหญ่ - คืน dict สรุป (หรือ error)

    เขียนเป็นไฟล์แยก <ชื่อเดิม>_slim.geo.json เพื่อให้ผู้ใช้เปิดแก้เองใน Blockbench ได้
    """
    entry = (w.models or {}).get(geometry)
    if not entry or not entry.get("file"):
        raise ValueError(f"ไม่เจอโมเดล {geometry} ในทะเบียน")
    src = paths.rp / entry["file"]
    if not src.exists():
        raise ValueError(f"หาไฟล์โมเดลไม่เจอ: RP/{entry['file']}")
    data = load_geo(src)
    block = geo_block(data, geometry)
    bones = bones_of(block)
    if not has_arms(bones):
        raise ValueError("โมเดลนี้ไม่มีเมชอยู่บนแขน - ไม่ต้องทำรุ่นแขนเล็ก")

    new_bones, touched = slim_bones(bones)
    new_id = slim_geometry_id(geometry)
    rel = entry["file"]
    out_rel = rel[:-len(".geo.json")] + "_slim.geo.json" if rel.endswith(".geo.json") else rel + "_slim"
    desc = dict((block.get("description") or {}))
    desc["identifier"] = new_id
    out = {"format_version": data.get("format_version", "1.12.0"),
           "minecraft:geometry": [{"description": desc, "bones": new_bones}]}
    dst = paths.rp / out_rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    entry["slim"] = {"geometry": new_id, "file": out_rel, "auto": True}
    return {"geometry": new_id, "file": out_rel, "bones": touched}


def drop_slim(paths, w, geometry):
    """เลิกใช้รุ่นแขนเล็ก (ลบไฟล์ที่เราสร้างให้ ถ้าเป็นของ auto)"""
    entry = (w.models or {}).get(geometry) or {}
    slim = entry.pop("slim", None)
    if not slim:
        return False
    if slim.get("auto"):
        try:
            (paths.rp / slim["file"]).unlink(missing_ok=True)
        except Exception:
            pass
    return True


def fill_missing_attach(paths, w):
    """เติมค่า «เกาะกับ» ให้โมเดลที่ยังไม่ได้ตั้ง โดยดูจากไฟล์ (ไม่แตะไฟล์ ไม่ตั้งเป็นชิ้นหลักให้เอง)

    คืนจำนวนที่เติม - ผู้เรียกต้อง w.save() เอง
    """
    n = 0
    for geometry, entry in (w.models or {}).items():
        if "replace" in entry:                 # ข้อมูลรุ่นเก่า - ย้ายมาเป็น role
            entry["role"] = role_of(entry)
            entry.pop("replace", None)
            n += 1
        if entry.get("attach") or "attach" in entry:
            continue
        if autodetect_new_model(paths, w, geometry):
            n += 1
        else:
            entry.setdefault("attach", "")
            entry.setdefault("attach_source", "")
    return n


def autodetect_new_model(paths, w, geometry):
    """ตั้งค่าเริ่มต้นให้โมเดลที่เพิ่งนำเข้า - คืนข้อความบอกผล (หรือ None ถ้าเดาไม่ได้)"""
    entry = (w.models or {}).get(geometry)
    if not entry or entry.get("attach"):
        return None
    path = paths.rp / entry.get("file", "")
    if not path.exists():
        return None
    try:
        part, source, detail = detect_attach(bones_of(geo_block(load_geo(path), geometry)))
    except Exception:
        return None
    if not part:
        entry.setdefault("attach", "")
        entry.setdefault("attach_source", "")
        return None
    entry["attach"] = part
    entry["attach_source"] = source
    entry.setdefault("replace", False)
    return f"{geometry}: โมเดลบอกว่าเกาะ «{PART_BY_ID[part]['label']}» ({detail})"
