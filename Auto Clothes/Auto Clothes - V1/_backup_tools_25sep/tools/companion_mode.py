# -*- coding: utf-8 -*-
"""
companion_mode.py - ตู้เสื้อผ้าแบบ "แพ็กแยก" ที่ใช้คู่กับ Epic Fight (19 ก.ย. 2026)
================================================================================
เกมยอมให้มี player.entity.json / player.json ได้ไฟล์เดียว  ->  แพ็กตู้เสื้อผ้าโหมดนี้ *ไม่มี* ไฟล์ผู้เล่นเลย
Epic Fight เปิด "ช่องเสียบ" ไว้ให้ (EpicFight/tools/build_wardrobe_host.py):
    - entity property  mb:wd_skin (สกินทั้งตัว) / mb:wd_1..3 (โมเดลซ้อน 3 หมวด) / mb:wd_1m..3m (โหมดลาย)
    - texture path     textures/wardrobe/skin_{i}.png   textures/wardrobe/c{k}_{i}.png     (Epic Fight ใส่รูปโปร่งใสไว้)
    - geometry id      geometry.wd_c{k}_{i}                                                 (Epic Fight ใส่ geometry เปล่าไว้)
แพ็กเราแค่วางไฟล์ชื่อ/path เดียวกันทับ (ต้องอยู่ "เหนือ" Epic Fight ในลิสต์ RP ของโลก)
และสคริปต์ของเราสั่ง player.setProperty(...) เอง (property นิยามอยู่ใน BP ของ Epic Fight -> ต้องเปิด BP นั้นด้วย)

สเปกอยู่ใน  <EpicFight>/wardrobe_protocol.json  (จำนวนช่อง / ชื่อ property / โครง bone สำหรับแขวนโมเดลซ้อน)
เปิดโหมด:   python tools/build.py --companion "E:/Project moon/Epic Fight/Epic Fight/EpicFight - 4 Axe"
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from wardrobe_core import (
    KIND_OVERLAY, KIND_SKIN, PLAYER_OUTFIT, PLAYER_SKIN, GENERATED_HEADER, jdump, strip_mc,
)

TOOLS_DIR = Path(__file__).resolve().parent
TEMPLATE_ADDON = TOOLS_DIR.parent / "Clothes"       # แม่แบบสคริปต์/ไอเท็ม/ไอคอน
TEMPLATE_DIR = TOOLS_DIR / "templates" / "companion"
PROTO_NAME = "wardrobe_protocol.json"
OUT_TEX_DIR = "textures/wardrobe"
OUT_GEO_FILE = "models/entity/wardrobe_c{k}.geo.json"
# ไฟล์ผู้เล่นที่แพ็กโหมดนี้ "ห้ามมี" (ถ้ามีจะไปทับของ Epic Fight)
FORBIDDEN = ["RP/entity/player.entity.json", "BP/entities/player.json",
             "RP/render_controllers/bunny_player.render_controllers.json"]


def load_json_tolerant(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r'(?m)^\s*//.*$', "", text)
    text = re.sub(r'(?m)(?<=[,{\[\d"e])\s*//[^"\n]*$', "", text)
    text = re.sub(r",(\s*[}\]])", r"\1", text)
    return json.loads(text)


# ── โปรโตคอล ─────────────────────────────────────────────────────────────────

def load_protocol(addon_dir, epicfight_dir):
    """อ่านสเปกจาก Epic Fight (ถ้าเจอ) แล้วเก็บสำเนาไว้ในโฟลเดอร์แอดออน; ไม่เจอ Epic Fight ก็ใช้สำเนาเดิม"""
    addon_dir = Path(addon_dir)
    cache = addon_dir / PROTO_NAME
    src = Path(epicfight_dir) / PROTO_NAME if epicfight_dir else None
    if src and src.exists():
        proto = load_json_tolerant(src)
        jdump(cache, proto)
        return proto, str(src)
    if cache.exists():
        return load_json_tolerant(cache), str(cache) + " (สำเนาเก่า - หา Epic Fight ไม่เจอ)"
    raise FileNotFoundError(
        "ไม่เจอ wardrobe_protocol.json ของ Epic Fight - รัน python tools/build_wardrobe_host.py ในโปรเจกต์ Epic Fight ก่อน "
        "แล้วชี้โฟลเดอร์ EpicFight ด้วย --companion PATH")


# ── โมเดลซ้อน: แขวนบนโครง Epic Fight ─────────────────────────────────────────

def _geometry_blocks(data):
    if "minecraft:geometry" in data:
        return list(data["minecraft:geometry"])
    out = []
    for key, val in data.items():   # ฟอร์แมตเก่า 1.8.0
        if str(key).startswith("geometry."):
            blk = dict(val)
            blk["description"] = {"identifier": str(key).split(":")[0],
                                  "texture_width": val.get("texturewidth", 64), "texture_height": val.get("textureheight", 64)}
            out.append(blk)
    return out


def _has_shape(b):
    return bool(b.get("cubes")) or "poly_mesh" in b or bool(b.get("locators"))


def rehang_on_skeleton(block, new_id, proto, attach_hint=None, prefix="wd_"):
    """เอา geometry ชิ้นซ้อน (bone ชื่อ vanilla เช่น head/body) มาแขวนใต้โครง P* ของ Epic Fight

    - bone ชื่อ vanilla/โครง ที่ "ไม่มี cube" -> ตัดทิ้ง ลูกย้ายไปแขวน P* ที่ตรงกัน (head -> PHead, body -> PBody2 …)
    - ที่ "มี cube"                          -> เปลี่ยนชื่อเป็น wd_<ชื่อ> แล้วแขวน P* ที่ตรงกัน
    - bone ราก (ไม่มีแม่) ที่เป็นชื่ออื่น     -> แขวนตาม attach_hint / เดาจากความสูง pivot (>= 24 = หัว)
    - bone ทุกตัวของชิ้นถูกเติม prefix (เช่น wd1_6_bone) กันชนกับ bone ชื่อโหล ๆ (bone/bone2/bone3) ของดาบ Epic Fight
      ซึ่งอนิเมชั่นตีคาตานะคีย์ไว้ — Bedrock ใส่คีย์ตามชื่อลงทุก geometry ของเอนทิตี ถ้าชื่อซ้ำหูจะหมุนตามดาบ
    คืน block ใหม่ (identifier = new_id) ที่มีโครง Epic Fight นำหน้า
    """
    skeleton = proto["skeleton"]
    attach = {k.lower(): v for k, v in proto["attach"].items()}
    sk_names = {b["name"] for b in skeleton}
    sk_lower = {n.lower(): n for n in sk_names}

    def target_for(name):
        n = name.lower()
        if n in attach: return attach[n]
        if n in sk_lower: return sk_lower[n]          # ชื่อ P* ตรง ๆ -> ใช้ตัวนั้น
        return None

    bones = [dict(b) for b in block.get("bones", [])]
    by = {b["name"]: b for b in bones}
    # แม่ของแต่ละ bone ตามชื่อจริง (ไม่สนตัวพิมพ์)
    lower_map = {b["name"].lower(): b["name"] for b in bones}

    def resolve_parent(name):
        if not name: return None
        return lower_map.get(name.lower(), name)

    dropped, renamed = {}, {}
    out = []
    for b in bones:
        tgt = target_for(b["name"])
        if tgt is not None:
            if _has_shape(b):
                new_name = prefix + b["name"]
                renamed[b["name"]] = new_name
                nb = dict(b); nb["name"] = new_name; nb["parent"] = tgt
                out.append(nb)
            else:
                dropped[b["name"]] = tgt
    for b in bones:
        if target_for(b["name"]) is not None:
            continue
        nb = dict(b)
        nb["name"] = prefix + b["name"]
        renamed.setdefault(b["name"], nb["name"])
        par = resolve_parent(b.get("parent"))
        if par is None:
            # bone ราก
            hint = (attach_hint or "").lower()
            if hint in attach:
                nb["parent"] = attach[hint]
            else:
                y = (b.get("pivot") or [0, 0, 0])[1]
                nb["parent"] = "PHead" if y >= 23 else "PBody2"
        elif par in dropped:
            nb["parent"] = dropped[par]
        elif par in renamed:
            nb["parent"] = renamed[par]
        else:
            nb["parent"] = prefix + par     # แม่เป็น bone ธรรมดาของชิ้นเดียวกัน (ถูกเติม prefix เหมือนกัน)
        out.append(nb)
    # ชื่อชนโครง? (bone ที่ชื่อตรงโครงถูกจัดการไปแล้ว) ตรวจซ้ำ
    names = sk_names | {b["name"] for b in out}
    for b in out:
        assert b.get("parent") in names, f"{new_id}: bone {b['name']} แม่ {b.get('parent')} ไม่มี"
    desc = dict(block.get("description", {}))
    desc["identifier"] = new_id
    desc.setdefault("texture_width", 64)
    desc.setdefault("texture_height", 64)
    desc["visible_bounds_width"] = max(desc.get("visible_bounds_width", 4), 4)
    desc["visible_bounds_height"] = max(desc.get("visible_bounds_height", 4), 4)
    desc["visible_bounds_offset"] = desc.get("visible_bounds_offset", [0, 1.5, 0])
    return {"description": desc, "bones": [dict(b) for b in skeleton] + out}


# ── build ─────────────────────────────────────────────────────────────────────

def build_companion(builder, res):
    w, paths = builder.w, builder.paths
    cfg = w.data.get("companion") or {}
    try:
        proto, where = load_protocol(paths.root, cfg.get("epicfight"))
    except FileNotFoundError as e:
        res.errors.append(str(e)); return
    res.warnings.append(f"โปรโตคอล Epic Fight: {where}")
    hide = hide_spec(proto)
    if hide is None:
        res.warnings.append("โปรโตคอลรุ่นเก่า (ไม่มี \"hide\") — ยังไม่มีปุ่ม \"แทนที่ส่วนของตัว\" "
                            "ให้รัน tools/build_wardrobe_host.py ในโปรเจกต์ Epic Fight ใหม่")

    skin_cat = builder.skin_category()
    overlay_cats = [c for c in w.categories if c["kind"] == KIND_OVERLAY and c["options"]]
    n_over = len(proto["overlays"])
    if len(overlay_cats) > n_over:
        res.errors.append(f"หมวดโมเดล 3D มีได้ไม่เกิน {n_over} หมวดในโหมดคู่ Epic Fight (ตอนนี้ {len(overlay_cats)})")
    if skin_cat and len(skin_cat["options"]) > proto["skin"]["max"]:
        res.errors.append(f"[{strip_mc(skin_cat['name'])}] ชุดเกิน {proto['skin']['max']} แบบ (Epic Fight เปิดช่องไว้เท่านี้)")
    for cat, slot in zip(overlay_cats, proto["overlays"]):
        if len(cat["options"]) > slot["max"]:
            res.errors.append(f"[{strip_mc(cat['name'])}] เกิน {slot['max']} แบบ (Epic Fight เปิดช่องไว้เท่านี้)")
    if res.errors:
        return

    # ---- 0) ห้ามมีไฟล์ผู้เล่นในแพ็กนี้ ----
    for rel in FORBIDDEN:
        p = paths.root / rel
        if p.exists():
            p.unlink(); res.warnings.append(f"ลบ {rel} (โหมดคู่ Epic Fight ห้ามมีไฟล์ผู้เล่น)")

    # ---- 1) texture ตาม path โปรโตคอล ----
    tex_dir = paths.rp / OUT_TEX_DIR
    tex_dir.mkdir(parents=True, exist_ok=True)
    wanted = set()

    def put_tex(src_rp, out_name):
        src = None
        for ext in (".png", ".tga"):
            cand = paths.rp / (src_rp + ext)
            if cand.exists(): src = cand; break
        if src is None:
            res.errors.append(f"หา texture ไม่เจอ: RP/{src_rp}.png"); return
        dst = tex_dir / (out_name + ".png")
        shutil.copy2(src, dst)
        wanted.add(dst.name)
        w.own(f"{OUT_TEX_DIR}/{out_name}.png")

    if skin_cat:
        for i, opt in enumerate(skin_cat["options"], start=1):
            put_tex(opt["texture"], proto["skin"]["texture"].format(i=i).split("/")[-1])

    # ---- 2) โมเดลซ้อน ----
    cat_slots = []
    for k, (cat, slot) in enumerate(zip(overlay_cats, proto["overlays"]), start=1):
        blocks = []
        for i, opt in enumerate(cat["options"], start=1):
            entry = w.models.get(opt["model"])
            if not entry:
                res.errors.append(f"[{strip_mc(cat['name'])}] {strip_mc(opt['name'])}: โมเดล {opt['model']} ไม่อยู่ในทะเบียน"); continue
            data = load_json_tolerant(paths.rp / entry["file"])
            blk = next((b for b in _geometry_blocks(data) if b.get("description", {}).get("identifier") == opt["model"]), None)
            if blk is None:
                res.errors.append(f"[{strip_mc(cat['name'])}] {strip_mc(opt['name'])}: ไม่เจอ {opt['model']} ใน RP/{entry['file']}"); continue
            new_id = slot["geometry"].format(i=i)
            try:
                blocks.append(rehang_on_skeleton(blk, new_id, proto, entry.get("attach"), prefix=f"wd{k}_{i}_"))
            except AssertionError as e:
                res.errors.append(str(e)); continue
            tex = opt.get("texture")
            if tex == PLAYER_OUTFIT: mode = 1
            elif tex == PLAYER_SKIN: mode = 2
            else:
                mode = 0
                put_tex(tex, slot["texture"].format(i=i).split("/")[-1])
            opt["_mode"] = mode
            # "แทนที่ส่วนของตัว": เอาค่าจากตัวเลือกก่อน ไม่มีก็เอาของโมเดล (ทะเบียน wardrobe.json)
            if hide:
                raw = opt.get("hide", entry.get("hide"))
                opt["_hide"] = hide_bits(raw, hide["bits"])
        geo_path = paths.rp / OUT_GEO_FILE.format(k=k)
        geo_path.parent.mkdir(parents=True, exist_ok=True)
        jdump(geo_path, {"format_version": "1.12.0", "minecraft:geometry": blocks})
        w.own(OUT_GEO_FILE.format(k=k))
        res.written.append(f"RP/{OUT_GEO_FILE.format(k=k)} ({len(blocks)} โมเดล)")
        cat_slots.append((cat, slot))
    # ลบไฟล์โมเดลซ้อนของหมวดที่ไม่มีแล้ว
    for k in range(len(overlay_cats) + 1, n_over + 1):
        p = paths.rp / OUT_GEO_FILE.format(k=k)
        if p.exists(): p.unlink()
    # ลบรูปในโฟลเดอร์โปรโตคอลที่ไม่ได้ใช้แล้ว (ไม่งั้นทับรูปเปล่าของ Epic Fight ทั้งที่ไม่มีชุด)
    for f in tex_dir.glob("*.png"):
        if f.name not in wanted:
            f.unlink()
    if res.errors:
        return
    res.written.append(f"RP/{OUT_TEX_DIR}/ ({len(wanted)} รูป)")

    # ---- 3) สคริปต์ BP ----
    _write_cosmetics_js(builder, res, proto, skin_cat, cat_slots)
    for name in ("main.js", "menu_ui.js"):
        dst = paths.bp / "scripts" / name
        src = TEMPLATE_DIR / name if (TEMPLATE_DIR / name).exists() else TEMPLATE_ADDON / "BP/scripts" / name
        if not dst.exists() or dst.read_bytes() != src.read_bytes():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst); res.written.append(f"BP/scripts/{name}")
    src = TEMPLATE_DIR / "wardrobe.js"
    dst = paths.bp / "scripts/wardrobe.js"
    if not dst.exists() or dst.read_bytes() != src.read_bytes():
        shutil.copy2(src, dst); res.written.append("BP/scripts/wardrobe.js")
    # ไอเท็ม/ไอคอนเมนู ถ้ายังไม่มี
    for rel in ("BP/items/cosmetic_menu.json", "RP/textures/item_texture.json", "RP/textures/items/wardrobe.png",
                "RP/textures/ui/bunny/none.png", "BP/pack_icon.png", "RP/pack_icon.png"):
        dst = paths.root / rel
        src = TEMPLATE_ADDON / rel
        if not dst.exists() and src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst); res.written.append(rel)
    builder._build_lang(res)
    res.warnings.append("ในเกม: วาง RP ของตู้เสื้อผ้า 'เหนือ' Epic Fight และเปิด BP ทั้งสอง (property อยู่ใน BP Epic Fight)")


HIDE_DEFAULT_BITS = {"head": 1, "body": 2, "arms": 4, "legs": 8}


def hide_spec(proto):
    """สเปก "แทนที่ส่วนของตัว" จาก wardrobe_protocol.json (โปรโตคอลรุ่น 1 ไม่มี = คืน None)"""
    spec = proto.get("hide")
    if not spec or not spec.get("property"):
        return None
    bits = spec.get("bits") or HIDE_DEFAULT_BITS
    return {"property": spec["property"], "bits": {str(k).lower(): int(v) for k, v in bits.items()}}


def hide_bits(value, bits):
    """รับได้ทั้ง 5 / "head" / ["head","body"] / true (= หัว) — คืนเลขบิตรวม"""
    if value is None or value is False:
        return 0
    if value is True:
        return bits.get("head", 1)
    if isinstance(value, (int, float)):
        return int(value) & 15
    if isinstance(value, str):
        value = [p for p in value.replace(",", " ").split() if p]
    out = 0
    for v in value:
        key = str(v).strip().lower()
        if key in bits:
            out |= bits[key]
    return out


def _write_cosmetics_js(builder, res, proto, skin_cat, cat_slots):
    w, paths = builder.w, builder.paths
    j = lambda v: json.dumps(v, ensure_ascii=False)
    hide = hide_spec(proto)
    lines = ["/**", " * ทะเบียนเครื่องแต่งกาย (โหมดคู่ Epic Fight) - " + GENERATED_HEADER.replace("\n", "\n * "),
             " * ค่าถูกส่งเป็น entity property ของ Epic Fight ผ่าน player.setProperty() - แพ็กนี้ไม่มี player.json ของตัวเอง",
             " */", "",
             'export const MODE = "epicfight";',
             f"export const MENU_TITLE = {j(w.data.get('menu_title', 'ตู้เสื้อผ้า (Wardrobe)'))};",
             f"export const REQUIRED = {j([proto['skin']['property']] + [s['property'] for s in proto['overlays']])};",
             "",
             "// \"แทนที่ส่วนของตัว\": โมเดลที่ทำมาใส่แทนหัว/ตัวจริง -> สั่ง Epic Fight ซ่อน bone ส่วนนั้น",
             "// ตั้งค่าเริ่มต้นของแต่ละชิ้นได้ในทะเบียนโมเดล (wardrobe.json -> models -> \"hide\": [\"head\"])",
             f"export const HIDE_PROP = {j(hide['property']) if hide else 'null'};",
             f"export const HIDE_BITS = {j(hide['bits'] if hide else HIDE_DEFAULT_BITS)};",
             "", "export const CATEGORIES = ["]

    def cat_block(cat, prop, mode_prop):
        icon = cat.get("icon") or (cat["options"][0].get("icon") if cat["options"] else "") or cat.get("none_icon", "")
        none_icon = cat.get("none_icon", "")
        lines.append("    {")
        lines.append(f"        id: {j(cat['id'])},")
        lines.append(f"        name: {j(cat['name'])},")
        lines.append(f"        icon: {j(icon)},")
        lines.append(f"        prop: {j(prop)},")
        lines.append(f"        modeProp: {j(mode_prop)},")
        lines.append(f"        save: {j(builder.ns + ':' + cat['id'])},")
        lines.append("        options: [")
        lines.append(f"            {{ name: {j(cat.get('none_name', 'None'))}, value: 0, icon: {j(none_icon)}, mode: 0, hide: 0 }},")
        for i, opt in enumerate(cat["options"], start=1):
            lines.append(f"            {{ name: {j(opt['name'])}, value: {i}, icon: {j(opt.get('icon') or none_icon)}, "
                         f"mode: {opt.get('_mode', 0)}, hide: {opt.get('_hide', 0)} }},")
        lines.append("        ],")
        lines.append("    },")

    for cat in w.categories:
        if cat is skin_cat:
            cat_block(cat, proto["skin"]["property"], None)
        else:
            hit = next(((c, s) for c, s in cat_slots if c is cat), None)
            if hit:
                cat_block(cat, hit[1]["property"], hit[1]["mode_property"])
    lines += ["];", "", "export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));", ""]
    for cat in w.categories:
        for opt in cat["options"]:
            opt.pop("_mode", None)
            opt.pop("_hide", None)
    path = paths.bp / "scripts/cosmetics.js"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    res.written.append("BP/scripts/cosmetics.js")
