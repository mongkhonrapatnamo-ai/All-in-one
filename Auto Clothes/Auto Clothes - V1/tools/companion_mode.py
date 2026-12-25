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
    KIND_OVERLAY, KIND_SKIN, PLAYER_OUTFIT, PLAYER_SKIN, GENERATED_HEADER, jdump, strip_mc, owners_js,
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


# ── (24-25 ก.ย. 2026) โหมด "แอดออนเดียว" ─────────────────────────────────────
# ตู้เสื้อผ้าอยู่ "ในแพ็ก Epic Fight เอง" (เช่น EpicFight-Wardrobe) ไม่ใช่แพ็กแยกที่วางทับ
#   - ห้ามลบไฟล์ผู้เล่น (เป็นของ Epic Fight เอง)
#   - ช่องที่ไม่ได้ใช้ต้องมี "ของว่าง" (รูปโปร่งใส + geometry เปล่า) ห้ามลบทิ้ง
#     และ geometry จริงกับของว่างต้องไม่ใช้ identifier ซ้ำกันในแพ็กเดียว
#   - main.js / item_texture.json / en_US.lang เป็นไฟล์ร่วมกับ Epic Fight -> เติมเฉพาะส่วนของตู้ ไม่เขียนทับ
#   - โครง bone สำหรับแขวนโมเดลซ้อน อ่านจากโมเดลตัวคนของ Epic Fight จริงทุกครั้ง (กันโครงในโปรโตคอลเก่า)
EF_SIGNATURE = "controller.animation.mb_root"          # มีใน player.entity.json ของ Epic Fight เท่านั้น
PLACEHOLDER_GEO_FILE = "models/entity/wardrobe_placeholders.geo.json"
BODY_GEO_FILE = "models/entity/EpicFight_body.geo.json"
BODY_GEO_ID = "geometry.mb_player_body"
MAIN_IMPORT = 'import "./menu_ui";'
LANG_BEGIN = "## >>> ตู้เสื้อผ้า (Auto Clothes โหมดแอดออนเดียว) — สร้างอัตโนมัติทุกครั้งที่ build ห้ามแก้ในช่วงนี้"
LANG_END = "## <<< ตู้เสื้อผ้า"
HEAD_BOX = ((-4.0, 24.0, -4.0), (4.0, 32.0, 4.0))      # หัวผู้เล่น (โมเดลตัวคนมาตรฐาน)
# ไฟล์ที่ build สร้าง/ลบเองทุกครั้ง (ช่องเสียบของ Epic Fight) — ปุ่ม 🧹 ห้ามนับว่าเป็น "ไฟล์ค้าง"
#   (25 ก.ย.) + โหมดปกติ: models/entity/wardrobe_overlays.geo.json (โมเดลซ้อนที่แขวนบนโครงผู้เล่น vanilla)
BUILD_OUTPUT_PREFIXES = ("textures/wardrobe/", "models/entity/wardrobe_c", PLACEHOLDER_GEO_FILE,
                         "models/entity/wardrobe_overlays")


def is_build_output(rp_path):
    return str(rp_path).replace("\\", "/").startswith(BUILD_OUTPUT_PREFIXES)


def is_single(paths, cfg=None):
    """แพ็กนี้คือ Epic Fight ที่มีตู้เสื้อผ้าในตัว (โหมดแอดออนเดียว) ไหม

    ถือว่าใช่ถ้า: ตั้ง companion.single ไว้ / companion.epicfight ชี้โฟลเดอร์ตัวเอง /
    หรือ (กันพลาด) โฟลเดอร์มี wardrobe_protocol.json + player.entity.json ของ Epic Fight
    ข้อสุดท้ายสำคัญ: กันไม่ให้ build แบบปกติ/แบบแทรก ไปเขียนทับไฟล์ผู้เล่นของ Epic Fight
    """
    cfg = cfg or {}
    if cfg.get("single"):
        return True
    ef = cfg.get("epicfight")
    if ef:
        try:
            if Path(ef).resolve() == Path(paths.root).resolve():
                return True
        except OSError:
            pass
    ent = Path(paths.rp) / "entity" / "player.entity.json"
    if (Path(paths.root) / PROTO_NAME).exists() and ent.exists():
        try:
            return EF_SIGNATURE in ent.read_text(encoding="utf-8-sig", errors="ignore")
        except OSError:
            return False
    return False


def sync_skeleton_from_body(proto, rp_dir, res=None):
    """เอาโครง bone ของโมเดลตัวคน Epic Fight "ตัวจริง" มาใช้แทนโครงในโปรโตคอล

    เหตุผล (24 ก.ย.): โปรโตคอลเดิมจดโครงไว้เป็น body > head > PHead แต่โมเดลตัวคนตอนนี้เป็น
    body > PHead > head (head = ตัวที่หันตามสายตา / PHead = ตัวที่ท่าตีโยก)
    ถ้าโมเดลซ้อนใช้โครงเก่า ลำดับการหมุนจะไม่ตรงกับหัวจริง -> ตอนท่าโยกหัว + หันมอง หัวจริงโผล่ทะลุโมเดลหัว
    และชิ้นที่แขวนบน PHead จะไม่หันตามสายตา -> แขวนหัว/หมวกบน bone ที่ถือกล่องหัวจริงแทน
    """
    body = Path(rp_dir) / BODY_GEO_FILE
    if not body.exists():
        return proto
    blocks = _geometry_blocks(load_json_tolerant(body))
    blk = next((b for b in blocks if b.get("description", {}).get("identifier") == BODY_GEO_ID),
               blocks[0] if blocks else None)
    if not blk:
        return proto
    by = {b["name"]: b for b in blk.get("bones", [])}
    wanted = [e["name"] for e in proto.get("skeleton", [])]
    keep = set()
    for name in wanted:                         # bone ในโปรโตคอล + แม่ทุกชั้นจากโมเดลจริง
        cur = by.get(name)
        while cur is not None and cur["name"] not in keep:
            keep.add(cur["name"])
            cur = by.get(cur.get("parent"))
    order = []
    for b in blk["bones"]:                      # คงลำดับตามไฟล์จริง (แม่มาก่อนลูก)
        if b["name"] in keep:
            e = {"name": b["name"], "pivot": list(b.get("pivot", [0, 0, 0]))}
            if b.get("parent"):
                e["parent"] = b["parent"]
            if b.get("rotation"):
                e["rotation"] = list(b["rotation"])
            order.append(e)
    missing = [n for n in wanted if n not in keep]
    if missing:
        if res is not None:
            res.warnings.append(f"โมเดลตัวคนไม่มี bone {', '.join(missing)} — ใช้ค่าจากโปรโตคอลเดิมแทน")
        order += [e for e in proto["skeleton"] if e["name"] in missing]
    proto = dict(proto)
    proto["skeleton"] = order
    attach = dict(proto.get("attach", {}))
    head = by.get("head")
    if head and head.get("parent") == "PHead" and head.get("cubes"):
        attach["head"] = attach["hat"] = "head"     # หัวจริงอยู่บน head (ลูกของ PHead) และหันตามสายตา
    proto["attach"] = attach
    return proto


def _rotate(p, pivot, rot):
    import math
    x, y, z = (p[i] - pivot[i] for i in range(3))
    rx, ry, rz = (math.radians(a) for a in rot)
    y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
    x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
    x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
    return (x + pivot[0], y + pivot[1], z + pivot[2])


def auto_hide_bits(block, bits):
    """ชิ้นที่ "ครอบหัวผู้เล่นมิด" ทุกด้าน (หน้า/หลัง/ซ้าย/ขวา/บน) = โมเดลหัวทั้งหัว -> ซ่อนหัวจริง

    ถ้าไม่ซ่อน หัวจริงกับกล่องหัวของโมเดล (ขนาด/ตำแหน่งเดียวกัน) วาดทับที่เดียวกัน -> กระพริบซ้อนกัน
    ใช้เมื่อทะเบียนไม่ได้ตั้ง "hide" ไว้เท่านั้น / ตรวจเฉพาะแบบกล่อง (cubes) ที่ bone ไม่หมุน — เมชไม่เดา
    """
    cubes = []
    for b in block.get("bones", []):
        if b.get("poly_mesh"):
            return 0
        if b.get("cubes") and b.get("rotation") and any(abs(a) > 1e-6 for a in b["rotation"]):
            return 0
        for c in b.get("cubes", []):
            o, s, inf = c["origin"], c["size"], c.get("inflate", 0) or 0
            cubes.append(([o[k] - inf for k in range(3)], [o[k] + s[k] + inf for k in range(3)],
                          c.get("pivot"), c.get("rotation")))
    if not cubes:
        return 0
    (lo, hi), eps = HEAD_BOX, 0.15
    faces = [(2, lo[2] - eps), (2, hi[2] + eps), (0, lo[0] - eps), (0, hi[0] + eps), (1, hi[1] + eps)]
    for ax, v in faces:
        o1, o2 = [k for k in range(3) if k != ax]
        for i in range(9):
            for j in range(9):
                p = [0.0, 0.0, 0.0]
                p[ax] = v
                p[o1] = lo[o1] + (hi[o1] - lo[o1]) * (i + .5) / 9
                p[o2] = lo[o2] + (hi[o2] - lo[o2]) * (j + .5) / 9
                inside = False
                for a, b, piv, rot in cubes:
                    q = _rotate(p, piv, [-r for r in rot]) if (rot and piv) else p
                    if all(a[k] - 1e-6 <= q[k] <= b[k] + 1e-6 for k in range(3)):
                        inside = True
                        break
                if not inside:
                    return 0
    return bits.get("head", 1)


_PLACEHOLDER_PNG = None


def _write_placeholder_png(dst):
    """รูปโปร่งใส 1x1 = ช่องว่างของตู้ (แบบเดียวกับที่ Epic Fight ใส่ไว้)"""
    global _PLACEHOLDER_PNG
    if _PLACEHOLDER_PNG is None:
        import io
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGBA", (1, 1), (0, 0, 0, 0)).save(buf, "PNG")
        _PLACEHOLDER_PNG = buf.getvalue()
    if not dst.exists() or dst.read_bytes() != _PLACEHOLDER_PNG:
        dst.write_bytes(_PLACEHOLDER_PNG)


def _write_placeholder_geos(paths, proto, provided, res):
    """geometry เปล่าของช่องที่ยังไม่มีโมเดลจริง (identifier ต้องไม่ซ้ำกับ wardrobe_cK.geo.json ในแพ็กเดียวกัน)"""
    blocks = []
    for slot in proto["overlays"]:
        for i in range(0, slot["max"] + 1):
            gid = slot["geometry"].format(i=i)
            if gid not in provided:
                blocks.append({"description": {"identifier": gid, "texture_width": 64, "texture_height": 64},
                               "bones": [{"name": "PRoot", "pivot": [0, 0, 0]}]})
    path = Path(paths.rp) / PLACEHOLDER_GEO_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    text = ("// ช่องว่างของโมเดลซ้อนตู้เสื้อผ้า — สร้างโดย Auto Clothes (โหมดแอดออนเดียว) ห้ามแก้มือ\n"
            "// มีเฉพาะช่องที่ยังไม่มีโมเดลจริง (ช่องที่มีโมเดลอยู่ใน wardrobe_cK.geo.json — ห้าม identifier ซ้ำกัน)\n"
            + json.dumps({"format_version": "1.12.0", "minecraft:geometry": blocks}, ensure_ascii=False,
                         separators=(",", ":")) + "\n")
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")
    res.written.append(f"RP/{PLACEHOLDER_GEO_FILE} ({len(blocks)} ช่องว่าง)")


def _ensure_main_import(paths, res):
    main = Path(paths.bp) / "scripts" / "main.js"
    text = main.read_text(encoding="utf-8") if main.exists() else ""
    if re.search(r'import\s+["\']\./menu_ui(\.js)?["\']', text):
        return
    if text and not text.endswith("\n"):
        text += "\n"
    text += "// ---- ตู้เสื้อผ้าในตัว (Auto Clothes โหมดแอดออนเดียว) — เมนู: ไอเทม Cosmetic Menu / !menu / /bunny:menu ----\n"
    text += MAIN_IMPORT + "\n"
    main.parent.mkdir(parents=True, exist_ok=True)
    main.write_text(text, encoding="utf-8")
    res.written.append("BP/scripts/main.js (เติม import เมนูตู้เสื้อผ้า)")


def _merge_item_texture(paths, res):
    """เติม bunny_wardrobe เข้า item_texture.json ของ Epic Fight โดยไม่เขียนทับไฟล์ (คงคอมเมนต์เดิม)"""
    dst = Path(paths.rp) / "textures" / "item_texture.json"
    src = TEMPLATE_ADDON / "RP/textures/item_texture.json"
    if not dst.exists():
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            res.written.append("RP/textures/item_texture.json")
        return
    text = dst.read_text(encoding="utf-8-sig")
    if '"bunny_wardrobe"' in text:
        return
    m = re.search(r'"texture_data"\s*:\s*\{', text)
    if not m:
        res.errors.append("RP/textures/item_texture.json ไม่มี texture_data — เติมไอคอนตู้เสื้อผ้าไม่ได้")
        return
    ins = '\n    "bunny_wardrobe": { "textures": "textures/items/wardrobe" },   // ตู้เสื้อผ้าในตัว (Auto Clothes)'
    dst.write_text(text[:m.end()] + ins + text[m.end():], encoding="utf-8")
    res.written.append("RP/textures/item_texture.json (เติม bunny_wardrobe)")


def _merge_lang(builder, res):
    """en_US.lang เป็นของ Epic Fight ด้วย -> แทนที่เฉพาะช่วงของตู้ระหว่างเครื่องหมาย"""
    w = builder.w
    title = strip_mc(w.data.get("menu_title", "Wardrobe"))
    block = [LANG_BEGIN, f"item.{builder.ns}:cosmetic_menu.name={title}"]
    for cat in w.categories:
        block.append(f"## {strip_mc(cat['name'])} ({len(cat['options'])} แบบ)")
    block.append(LANG_END)
    path = Path(builder.paths.rp) / "texts" / "en_US.lang"
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text(encoding="utf-8-sig") if path.exists() else ""
    pat = re.compile(re.escape(LANG_BEGIN) + r".*?" + re.escape(LANG_END) + r"\n?", re.S)
    new_block = "\n".join(block) + "\n"
    if pat.search(text):
        new_text = pat.sub(lambda _m: new_block, text)
    else:
        new_text = text + ("" if not text or text.endswith("\n") else "\n") + new_block
    if new_text != text:
        path.write_text(new_text, encoding="utf-8")
    res.written.append("RP/texts/en_US.lang (ช่วงของตู้เสื้อผ้า)")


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


def prune_skeleton(block, skeleton_names):
    """ตัด bone โครงที่ไม่มีชิ้นไหนแขวนอยู่ (เหลือเฉพาะสายแม่ของชิ้นจริง) — ลดชื่อ bone ซ้ำกับตัวคนให้น้อยที่สุด"""
    bones = block["bones"]
    by = {b["name"]: b for b in bones}
    keep = set()
    for b in bones:
        if b["name"] in skeleton_names:
            continue
        cur = by.get(b.get("parent"))
        while cur is not None and cur["name"] not in keep:
            keep.add(cur["name"])
            cur = by.get(cur.get("parent"))
    block["bones"] = [b for b in bones if b["name"] not in skeleton_names or b["name"] in keep]
    return block


def rehang_on_skeleton(block, new_id, proto, attach_hint=None, prefix="wd_", head_bone="PHead", body_bone="PBody2"):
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
                nb["parent"] = head_bone if y >= 23 else body_bone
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

def build_companion(builder, res, single=None):
    w, paths = builder.w, builder.paths
    cfg = w.data.get("companion") or {}
    if single is None:
        single = is_single(paths, cfg)
    try:
        proto, where = load_protocol(paths.root, cfg.get("epicfight") or (str(paths.root) if single else None))
    except FileNotFoundError as e:
        res.errors.append(str(e)); return
    if single:
        # โครง bone จากโมเดลตัวคนจริง + แขวนหัวบน bone ที่หันตามสายตา แล้วจดกลับลงโปรโตคอลของแพ็กนี้
        proto = sync_skeleton_from_body(proto, paths.rp, res)
        proto.setdefault("hide", {"property": "mb:wd_hide", "bits": dict(HIDE_DEFAULT_BITS)})
        jdump(Path(paths.root) / PROTO_NAME, proto)
        res.warnings.append(f"โหมดแอดออนเดียว: ตู้เสื้อผ้าอยู่ในแพ็ก Epic Fight นี้เอง ({paths.root.name}) "
                            f"— หัว/หมวกแขวนที่ bone '{proto['attach'].get('head')}'")
    else:
        res.warnings.append(f"โปรโตคอล Epic Fight: {where}")
        # (24 ก.ย.) แพ็กแยกก็ใช้โครงจากโมเดลตัวคนจริงด้วย ถ้าหาโฟลเดอร์ Epic Fight เจอ (หัวหันตามสายตาได้ถูก)
        ef_dir = Path(cfg["epicfight"]) if cfg.get("epicfight") else None
        if ef_dir and (ef_dir / "RP" / BODY_GEO_FILE).exists():
            proto = sync_skeleton_from_body(proto, ef_dir / "RP", res)
    hide = hide_spec(proto)
    if hide is None:
        res.warnings.append("โปรโตคอลรุ่นเก่า (ไม่มี \"hide\") — ยังไม่มีปุ่ม \"แทนที่ส่วนของตัว\" "
                            "ให้รัน tools/build_wardrobe_host.py ในโปรเจกต์ Epic Fight ใหม่")

    skin_cat = builder.skin_category()
    overlay_cats = [c for c in w.categories if c["kind"] == KIND_OVERLAY and c["options"]]
    n_over = len(proto["overlays"])
    if single and len(overlay_cats) <= n_over:
        # (25 ก.ย.) หมวดไหนเกินช่อง -> ขยายช่องในแพ็กนี้เอง (BP / entity / render controller) แล้วจดลงโปรโตคอล
        if ensure_capacity(builder, res, proto, overlay_cats):
            jdump(Path(paths.root) / PROTO_NAME, proto)
        if res.errors:
            return
    if len(overlay_cats) > n_over:
        res.errors.append(f"หมวดโมเดล 3D มีได้ไม่เกิน {n_over} หมวดในโหมดคู่ Epic Fight (ตอนนี้ {len(overlay_cats)})")
    if skin_cat and len(skin_cat["options"]) > proto["skin"]["max"]:
        res.errors.append(f"[{strip_mc(skin_cat['name'])}] ชุดเกิน {proto['skin']['max']} แบบ (Epic Fight เปิดช่องไว้เท่านี้)")
    for cat, slot in zip(overlay_cats, proto["overlays"]):
        if len(cat["options"]) > slot["max"]:
            res.errors.append(f"[{strip_mc(cat['name'])}] เกิน {slot['max']} แบบ (Epic Fight เปิดช่องไว้เท่านี้)")
    if res.errors:
        return

    # ---- 0) ห้ามมีไฟล์ผู้เล่นในแพ็กนี้ (โหมดแพ็กแยกเท่านั้น — โหมดแอดออนเดียวไฟล์ผู้เล่นคือของ Epic Fight เอง) ----
    if not single:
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
    provided = set()        # geometry id ที่มีโมเดลจริงแล้ว (โหมดแอดออนเดียว: ของว่างต้องไม่ซ้ำพวกนี้)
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
                provided.add(new_id)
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
                # (24 ก.ย.) ทะเบียนไม่ได้ตั้งไว้ -> เดาเอง: ชิ้นที่ครอบหัวมิดทุกด้าน = หัวทั้งหัว -> ซ่อนหัวจริง
                #  (ไม่งั้นหัวจริงกับกล่องหัวของโมเดลวาดทับที่เดียวกันแล้วกระพริบ) ตั้ง "hide": 0 ในทะเบียน = ห้ามซ่อน
                opt["_hide"] = hide_bits(raw, hide["bits"]) if raw is not None else auto_hide_bits(blk, hide["bits"])
                if opt["_hide"]:
                    res.warnings.append(f"[{strip_mc(cat['name'])}] {strip_mc(opt['name'])}: ใส่แล้วซ่อน "
                                        + ", ".join(n for n, b in hide["bits"].items() if opt["_hide"] & b)
                                        + " ของตัวจริง" + ("" if raw is not None else " (ตรวจเอง: ครอบหัวมิด)"))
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
    if single:
        # แอดออนเดียว: ช่องที่ไม่ได้ใช้ต้องเป็น "ของว่าง" ของ Epic Fight (entity ประกาศ texture/geometry ครบทุกช่อง)
        names = [proto["skin"]["texture"].format(i=i).split("/")[-1] for i in range(1, proto["skin"]["max"] + 1)]
        for slot in proto["overlays"]:
            names += [slot["texture"].format(i=i).split("/")[-1] for i in range(1, slot["max"] + 1)]
        for n in names:
            if n + ".png" not in wanted:
                _write_placeholder_png(tex_dir / (n + ".png"))
        _write_placeholder_geos(paths, proto, provided, res)
    else:
        # ลบรูปในโฟลเดอร์โปรโตคอลที่ไม่ได้ใช้แล้ว (ไม่งั้นทับรูปเปล่าของ Epic Fight ทั้งที่ไม่มีชุด)
        for f in tex_dir.glob("*.png"):
            if f.name not in wanted:
                f.unlink()
    if res.errors:
        return
    res.written.append(f"RP/{OUT_TEX_DIR}/ ({len(wanted)} รูป)")

    # ---- 3) สคริปต์ BP ----
    _write_cosmetics_js(builder, res, proto, skin_cat, cat_slots)
    for name in ("menu_ui.js",) if single else ("main.js", "menu_ui.js"):
        dst = paths.bp / "scripts" / name
        src = TEMPLATE_DIR / name if (TEMPLATE_DIR / name).exists() else TEMPLATE_ADDON / "BP/scripts" / name
        if not dst.exists() or dst.read_bytes() != src.read_bytes():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst); res.written.append(f"BP/scripts/{name}")
    src = TEMPLATE_DIR / "wardrobe.js"
    dst = paths.bp / "scripts/wardrobe.js"
    if not dst.exists() or dst.read_bytes() != src.read_bytes():
        shutil.copy2(src, dst); res.written.append("BP/scripts/wardrobe.js")
    if single:
        # main.js / item_texture.json / en_US.lang เป็นไฟล์ร่วมกับ Epic Fight -> เติมเฉพาะส่วนของตู้
        _ensure_main_import(paths, res)
        _merge_item_texture(paths, res)
    # ไอเท็ม/ไอคอนเมนู ถ้ายังไม่มี
    for rel in ("BP/items/cosmetic_menu.json", "RP/textures/item_texture.json", "RP/textures/items/wardrobe.png",
                "RP/textures/ui/bunny/none.png", "BP/pack_icon.png", "RP/pack_icon.png"):
        dst = paths.root / rel
        src = TEMPLATE_ADDON / rel
        if not dst.exists() and src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst); res.written.append(rel)
    if single:
        _merge_lang(builder, res)
        res.warnings.append("ในเกม: เปิดแค่ BP + RP ของแพ็กนี้ (Epic Fight + ตู้เสื้อผ้าอยู่ในตัวแล้ว) "
                            "— ห้ามเปิดแพ็ก Epic Fight / Wardrobe-EpicFight / Clothes คู่กัน (ไฟล์ผู้เล่นทับกัน + ไอเทมชื่อซ้ำ)")
    else:
        builder._build_lang(res)
        res.warnings.append("ในเกม: วาง RP ของตู้เสื้อผ้า 'เหนือ' Epic Fight และเปิด BP ทั้งสอง (property อยู่ใน BP Epic Fight)")


HIDE_DEFAULT_BITS = {"head": 1, "body": 2, "arms": 4, "legs": 8}


# ── (25 ก.ย.) ขยายช่องของ Epic Fight (โหมดแอดออนเดียว) ──────────────────────
# เดิมหมวดละ 32 ช่องตายตัว — นำเข้าสกินปรสิต (หัว ~55 ชิ้น) เกิน -> ขยายเองตอน build ทีละ 32
#   ต้องแก้ 4 ที่ให้ตรงกัน: BP property range / alias ใน entity / render controller / ไฟล์ช่องว่าง (build สร้างให้อยู่แล้ว)
#   render controller ห้ามใช้ arrays ในแพ็กนี้ (ตัวละครหาย — ดู CLAUDE.md) -> ternary แบบแบ่งครึ่ง ลึกไม่เกิน ~log2(N)
CAPACITY_STEP = 32
WD_RC_FILE = "render_controllers/mb_wardrobe.rc.json"


def _tern(var, lo, hi, leaf):
    """เลือก leaf(i) ตามค่า var (lo..hi) ด้วย ternary แบ่งครึ่ง — ค่านอกช่วงได้ตัวริมสุด"""
    if lo >= hi:
        return leaf(lo)
    mid = (lo + hi) // 2
    return f"({var} <= {mid} ? {_tern(var, lo, mid, leaf)} : {_tern(var, mid + 1, hi, leaf)})"


def _molvar(prop):
    return "v." + str(prop).replace(":", "_")


def wardrobe_rc_json(proto):
    """mb_wardrobe.rc.json ทั้งไฟล์จากโปรโตคอล (โมเดลซ้อน 3 ช่อง)"""
    smax = proto["skin"]["max"]
    skin_var = _molvar(proto["skin"]["property"])
    skin_tree = _tern(skin_var, 0, smax, lambda i: "Texture.default" if i == 0 else f"Texture.wd_skin_{i}")
    rcs = {}
    for k, slot in enumerate(proto["overlays"], start=1):
        var, mvar, n = _molvar(slot["property"]), _molvar(slot["mode_property"]), slot["max"]
        geo = _tern(var, 0, n, lambda i, k=k: f"Geometry.wd_c{k}_{i}")
        own = _tern(var, 0, n, lambda i, k=k: "Texture.default" if i == 0 else f"Texture.wd_c{k}_{i}")
        tex = f"{mvar} == 1 ? {skin_tree} : ({mvar} == 2 ? Texture.default : {own})"
        rcs[f"controller.render.mb_wd_{k}"] = {"geometry": geo, "materials": [{"*": "Material.default"}],
                                                "textures": [tex], "is_hurt_color": {}}
    head = ("// สร้างโดย Auto Clothes (companion_mode.wardrobe_rc_json) — แก้ที่โปรแกรม ห้ามแก้มือ\n"
            "// ช่องตู้เสื้อผ้า: mb:wd_K = เลขโมเดล (0 = ไม่ใส่) / mb:wd_Km = ลาย 0 ของชิ้น / 1 ตามลายตัว / 2 สกินผู้เล่น\n"
            "// ternary แบบแบ่งครึ่ง (ห้ามใช้ arrays ในแพ็กนี้) — ความจุ: "
            + ", ".join(f"c{k}={s['max']}" for k, s in enumerate(proto["overlays"], start=1)) + f", skin={smax}\n")
    return head + json.dumps({"format_version": "1.10.0", "render_controllers": rcs}, ensure_ascii=False, indent=2) + "\n"


def _patch_entity_aliases(text, proto):
    """แทนบรรทัด "wd_cK_i" ใน textures / geometry ของ player.entity.json ด้วยชุดใหม่ตามความจุ (คงคอมเมนต์/บรรทัดอื่น)"""
    lines = text.split("\n")
    pat = re.compile(r'^\s*"wd_c\d+_\d+"\s*:')
    keep = [ln for ln in lines if not pat.match(ln)]
    # textures: ต่อท้ายบรรทัด wd_skin ตัวสุดท้าย
    skin_idx = max((i for i, ln in enumerate(keep) if re.match(r'^\s*"wd_skin_\d+"\s*:', ln)), default=None)
    if skin_idx is None:
        raise ValueError("ไม่เจอ \"wd_skin_N\" ใน textures ของ player.entity.json")
    indent = re.match(r"^(\s*)", keep[skin_idx]).group(1)
    tex_lines = [f'{indent}"wd_c{k}_{i}": "{slot["texture"].format(i=i)}"'
                 for k, slot in enumerate(proto["overlays"], start=1) for i in range(1, slot["max"] + 1)]
    keep[skin_idx] = keep[skin_idx].rstrip().rstrip(",") + ","
    tex_lines = [ln + "," for ln in tex_lines[:-1]] + tex_lines[-1:]
    nxt = keep[skin_idx + 1].strip() if skin_idx + 1 < len(keep) else ""
    if not nxt.startswith("}"):
        tex_lines[-1] += ","
    keep[skin_idx + 1:skin_idx + 1] = tex_lines
    # geometry: ก่อนปีกกาปิดของก้อน "geometry" (ก้อนแรกหลัง textures)
    g_open = next(i for i, ln in enumerate(keep) if i > skin_idx and re.match(r'^\s*"geometry"\s*:\s*\{\s*$', ln))
    g_ind = re.match(r"^(\s*)", keep[g_open]).group(1)
    g_close = next(i for i in range(g_open + 1, len(keep)) if re.match(r"^" + g_ind + r"\}", keep[i]))
    prev = g_close - 1
    while prev > g_open and (not keep[prev].strip() or keep[prev].strip().startswith("//")):
        prev -= 1
    ind = re.match(r"^(\s*)", keep[prev]).group(1) if prev > g_open else g_ind + "  "
    geo_lines = [f'{ind}"wd_c{k}_{i}": "{slot["geometry"].format(i=i)}"'
                 for k, slot in enumerate(proto["overlays"], start=1) for i in range(0, slot["max"] + 1)]
    if prev > g_open:
        keep[prev] = keep[prev].rstrip().rstrip(",") + ","
    geo_lines = [ln + "," for ln in geo_lines[:-1]] + geo_lines[-1:]
    keep[g_close:g_close] = geo_lines
    return "\n".join(keep)


def _entity_capacity(text):
    """ความจุที่ประกาศไว้ใน entity จริง {k: จำนวน texture ช่อง K}"""
    out = {}
    for m in re.finditer(r'"wd_c(\d+)_(\d+)"\s*:\s*"textures/', text):
        k, i = int(m.group(1)), int(m.group(2))
        out[k] = max(out.get(k, 0), i)
    return out


def ensure_capacity(builder, res, proto, overlay_cats):
    """ขยายช่องโมเดลซ้อนให้พอกับจำนวนชุด (ไม่หดเอง) + ซ่อมถ้า BP/entity/RC ไม่ตรงกับโปรโตคอล คืน True ถ้าแก้ไฟล์"""
    paths = builder.paths
    changed_proto = False
    for cat, slot in zip(overlay_cats, proto["overlays"]):
        need = len(cat["options"])
        if need > slot["max"]:
            new = -(-need // CAPACITY_STEP) * CAPACITY_STEP
            res.warnings.append(f"[{strip_mc(cat['name'])}] {need} ชุด เกิน {slot['max']} ช่อง — ขยายช่อง {slot['property']} เป็น {new}")
            slot["max"] = new
            changed_proto = True
    ent_path = Path(paths.rp) / "entity" / "player.entity.json"
    bp_path = Path(paths.bp) / "entities" / "player.json"
    rc_path = Path(paths.rp) / WD_RC_FILE
    if not (ent_path.exists() and bp_path.exists()):
        res.errors.append("ไม่เจอ player.entity.json / player.json ของ Epic Fight — ขยายช่องไม่ได้")
        return False
    ent_text = ent_path.read_text(encoding="utf-8-sig")
    bp_text = bp_path.read_text(encoding="utf-8-sig")
    rc_text = rc_path.read_text(encoding="utf-8-sig") if rc_path.exists() else ""
    want = {k: s["max"] for k, s in enumerate(proto["overlays"], start=1)}
    ent_ok = _entity_capacity(ent_text) == want
    bp_new = bp_text
    for slot in proto["overlays"]:
        bp_new = re.sub(r'("' + re.escape(slot["property"]) + r'"\s*:\s*\{[^}]*?"range"\s*:\s*\[\s*0\s*,\s*)(\d+)',
                        lambda m, n=slot["max"]: m.group(1) + str(n), bp_new)
    rc_ok = all(f"Geometry.wd_c{k}_{n}" in rc_text and f"Geometry.wd_c{k}_{n + 1}" not in rc_text for k, n in want.items())
    if ent_ok and bp_new == bp_text and rc_ok and not changed_proto:
        return False
    # เขียนใหม่ทั้งชุด (สำรองของเดิมไว้ข้างไฟล์ครั้งแรก)
    try:
        ent_new = ent_text if ent_ok else _patch_entity_aliases(ent_text, proto)
        parsed = load_json_tolerant_text(ent_new)
        desc = parsed["minecraft:client_entity"]["description"]
        for k, n in want.items():
            assert all(f"wd_c{k}_{i}" in desc["textures"] for i in range(1, n + 1)), f"textures ช่อง {k} ไม่ครบ"
            assert all(f"wd_c{k}_{i}" in desc["geometry"] for i in range(0, n + 1)), f"geometry ช่อง {k} ไม่ครบ"
    except Exception as err:
        res.errors.append(f"ขยายช่องใน player.entity.json ไม่สำเร็จ ({err}) — ไม่ได้แก้ไฟล์")
        return False
    import time as _t
    stamp = _t.strftime("%Y%m%d_%H%M%S")
    bak_dir = Path(paths.root) / "_backup_capacity" / stamp          # นอก BP/RP — เกมไม่อ่าน ไม่ถูกแพ็กไปด้วย
    for p, old, new in ((ent_path, ent_text, ent_new), (bp_path, bp_text, bp_new), (rc_path, rc_text, None)):
        if new is not None and new == old or not old:
            continue
        rel = p.relative_to(paths.root)
        (bak_dir / rel).parent.mkdir(parents=True, exist_ok=True)
        (bak_dir / rel).write_text(old, encoding="utf-8")
        if new is not None:
            p.write_text(new, encoding="utf-8")
            res.written.append(f"{rel.as_posix()} (ความจุช่องตู้ — ของเดิมอยู่ที่ _backup_capacity/{stamp}/)")
    rc_path.parent.mkdir(parents=True, exist_ok=True)
    rc_path.write_text(wardrobe_rc_json(proto), encoding="utf-8")
    res.written.append(f"RP/{WD_RC_FILE} (ternary แบ่งครึ่ง " + ", ".join(f"c{k}={n}" for k, n in want.items()) + ")")
    return True


def load_json_tolerant_text(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r'(?m)^\s*//.*$', "", text)
    text = re.sub(r",(\s*[}\]])", r"\1", text)
    return json.loads(text)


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
             "// (25 ก.ย.) property ทุกช่องที่ Epic Fight เปิดไว้ — ช่องที่ไม่มีหมวดใช้ (เช่นลบหมวดไปแล้ว) จะถูกล้างเป็น 0",
             "//  ตอนเข้าเกม/ถอดทั้งหมด ไม่งั้นค่าเก่าที่ค้างในตัวผู้เล่นยังโชว์ชิ้นที่ลบไปแล้ว",
             f"export const SLOT_PROPS = {j([proto['skin']['property']] + [p for s in proto['overlays'] for p in (s['property'], s.get('mode_property')) if p])};",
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
        lines.append(f"            {{ id: \"\", name: {j(cat.get('none_name', 'None'))}, value: 0, icon: {j(none_icon)}, mode: 0, hide: 0 }},")
        for i, opt in enumerate(cat["options"], start=1):
            lines.append(f"            {{ id: {j(opt.get('id') or str(i))}, name: {j(opt['name'])}, value: {i}, "
                         f"icon: {j(opt.get('icon') or none_icon)}, mode: {opt.get('_mode', 0)}, hide: {opt.get('_hide', 0)}"
                         f"{owners_js(opt)} }},")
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
