# -*- coding: utf-8 -*-
"""
model_tools.py - เครื่องมือโมเดล/สกินสำหรับการนำเข้า (25 ก.ย. 2026)
=====================================================================
  convert_bbmodel()   ไฟล์โปรเจกต์ Blockbench (.bbmodel) -> geometry แบบ Bedrock + รูปที่ฝังในไฟล์
  extract_head()      โมเดลที่ทำมาเป็นตัวทั้งตัว (ซ้อนหัว/ตัว/แขน/ขา) -> เหลือเฉพาะหัว
  std_head_geo()      โมเดลหัวมาตรฐาน (หัว + ชั้นหมวก) สำหรับ "สกินหัว" ที่ไม่มีโมเดล — ซ้อนบนหัวจริงได้
  classify_skin()     รูปสกิน 64x64 เป็น "หัวอย่างเดียว" หรือ "สกินเต็มตัว"
  read_profile_docx() ข้อมูลในไฟล์ .docx ของผู้เล่น (ชื่อ Xbox / ชื่อตัวโรล / เอาอกไหม)

แปลง .bbmodel ตามวิธีเดียวกับ Blockbench ตอน export Bedrock:
  ลูกบาศก์: origin = [-to.x, from.y, from.z], size = to - from, pivot.x กลับด้าน, rotation x/y กลับเครื่องหมาย
  UV ใช้แบบรายหน้าเสมอ (Blockbench เก็บ uv ของทุกหน้าไว้แล้วแม้เป็น box uv) — หน้า up/down กลับด้านแบบ Blockbench
  รูปหลายรูป: ถ้าทุกลูกบาศก์ใช้รูปเดียว = "หลายลาย" ของโมเดลเดียวกัน / ถ้าใช้หลายรูปพร้อมกัน = รวมเป็นรูปเดียว (atlas)
"""

from __future__ import annotations

import base64
import io
import json
import re
import zipfile
from pathlib import Path

from PIL import Image

FACES = ("north", "east", "south", "west", "up", "down")


# ── .bbmodel ─────────────────────────────────────────────────────────────────

def _decode_image(src):
    if not src or not str(src).startswith("data:image"):
        return None
    try:
        return Image.open(io.BytesIO(base64.b64decode(src.split(",", 1)[1]))).convert("RGBA")
    except Exception:
        return None


def _free_spot(img, w, h, step):
    """หาที่ว่าง (โปร่งใสหมด) ขนาด w x h พิกเซลในรูป (ชิดตาราง step) — ไม่มีคืน None"""
    a = img.getchannel("A")
    for y in range(0, img.height - h + 1, step):
        for x in range(0, img.width - w + 1, step):
            if a.crop((x, y, x + w, y + h)).getbbox() is None:
                return x, y
    return None


def convert_bbmodel(data, identifier=None):
    """bytes/str/Path ของ .bbmodel -> {"geometry": {...}, "textures": [(ชื่อ, Image)], "variants": bool, "warnings": [...]}

    geometry = ไฟล์ .geo.json ทั้งไฟล์ (format 1.16.0) ที่มี geometry เดียว
    variants = True  -> รูปแต่ละรูปคือ "อีกลาย" ของโมเดลเดียวกัน (ทำเป็นชุดละลาย)
               False -> textures มีรูปเดียว (หรือรวมหลายรูปเป็นรูปเดียวแล้ว)
    """
    if isinstance(data, (str, Path)) and Path(str(data)).exists():
        data = Path(data).read_bytes()
    if isinstance(data, bytes):
        data = data.decode("utf-8-sig", errors="replace")
    j = json.loads(data)
    warnings = []
    meta = j.get("meta", {})
    res = j.get("resolution") or {}
    elements = {e["uuid"]: e for e in j.get("elements", []) if e.get("uuid")}
    groups_top = {g["uuid"]: g for g in j.get("groups", [])} if isinstance(j.get("groups"), list) else {}

    # รูป + ขนาด uv ของแต่ละรูป
    texs = []
    for t in j.get("textures", []):
        img = _decode_image(t.get("source"))
        if img is None and t.get("path") and Path(t["path"]).exists():
            try:
                img = Image.open(t["path"]).convert("RGBA")
            except Exception:
                img = None
        uw = t.get("uv_width") or res.get("width") or 16
        uh = t.get("uv_height") or res.get("height") or 16
        texs.append({"name": t.get("name") or f"texture{len(texs)}", "img": img, "uw": uw, "uh": uh})
    used = set()
    for e in elements.values():
        if e.get("type", "cube") != "cube":
            continue
        for f in (e.get("faces") or {}).values():
            if isinstance(f, dict) and f.get("texture") is not None:
                used.add(f["texture"])
    types = {e.get("type", "cube") for e in elements.values()}
    if types - {"cube"}:
        warnings.append(f"ข้ามชิ้นที่ไม่ใช่ลูกบาศก์ ({', '.join(sorted(types - {'cube'}))}) — ใช้ได้แต่ cube")

    # รูปที่ใช้: 1 รูป / หลายลาย / รวมเป็น atlas
    main = None
    remap = {}                          # index รูป -> (offset_u, offset_v) ในรูปหลัก (หน่วย uv ของรูปหลัก)
    variants = False
    usable = [i for i, t in enumerate(texs) if t["img"] is not None]
    if not usable:
        raise ValueError("ไฟล์ .bbmodel ไม่มีรูปฝังอยู่ (ต้อง save แบบฝังรูปใน Blockbench)")
    if len(used) <= 1:
        main = next(iter(used)) if used else usable[0]
        if main not in usable:
            main = usable[0]
        same = [i for i in usable if (texs[i]["uw"], texs[i]["uh"]) == (texs[main]["uw"], texs[main]["uh"])]
        variants = len(same) > 1
        out_tex = [(texs[i]["name"], texs[i]["img"]) for i in (same if variants else [main])]
        remap = {i: (0, 0) for i in same}
    else:
        # ใช้หลายรูปพร้อมกัน -> วางรูปรองลงที่ว่างของรูปหลัก แล้วเลื่อน uv ของหน้าที่ใช้รูปรอง
        count = {}
        for e in elements.values():
            for f in (e.get("faces") or {}).values():
                if isinstance(f, dict) and f.get("texture") is not None:
                    count[f["texture"]] = count.get(f["texture"], 0) + 1
        main = max((i for i in used if i in usable), key=lambda i: count.get(i, 0))
        atlas = texs[main]["img"].copy()
        ppu = atlas.width / texs[main]["uw"]                 # พิกเซลต่อหน่วย uv ของรูปหลัก
        remap[main] = (0, 0)
        for i in sorted(used - {main}):
            t = texs[i]
            if t["img"] is None:
                warnings.append(f"รูป {t['name']} ไม่ได้ฝังในไฟล์ — หน้าที่ใช้รูปนี้จะว่าง")
                continue
            w, h = max(1, round(t["uw"] * ppu)), max(1, round(t["uh"] * ppu))
            spot = _free_spot(atlas, w, h, max(1, int(ppu)))
            if spot is None:
                grow = atlas.height + h
                bigger = Image.new("RGBA", (atlas.width, grow), (0, 0, 0, 0))
                bigger.paste(atlas, (0, 0))
                atlas, spot = bigger, (0, grow - h)
                texs[main]["uh"] = atlas.height / ppu
                warnings.append(f"รูปหลักไม่มีที่ว่างพอ — ต่อรูปลงด้านล่างสำหรับ {t['name']}")
            atlas.paste(t["img"].resize((w, h), Image.NEAREST), spot)
            remap[i] = (spot[0] / ppu, spot[1] / ppu)
        out_tex = [(texs[main]["name"], atlas)]
        warnings.append(f"รวมรูป {len(used)} รูปเป็นรูปเดียว ({', '.join(texs[i]['name'] for i in sorted(used))})")
    tw, th = texs[main]["uw"], texs[main]["uh"]

    def face_uv(f, tex_i):
        """uv ของหน้า (หน่วย uv ของรูปนั้น) -> หน่วย uv ของรูปผลลัพธ์
        รูปเดียว/หลายลาย: หน่วยเดียวกันอยู่แล้ว / atlas: รูปรองถูกย่อขยายให้ 1 หน่วยเท่ารูปหลัก -> แค่เลื่อน"""
        u1, v1, u2, v2 = f["uv"]
        ou, ov = (0.0, 0.0)
        if not variants and tex_i != main and tex_i in remap:
            ou, ov = remap[tex_i]
        return [u1 + ou, v1 + ov, u2 + ou, v2 + ov]

    def cube(e):
        fr, to = e["from"], e["to"]
        size = [to[k] - fr[k] for k in range(3)]
        c = {"origin": [-to[0], fr[1], fr[2]], "size": size}
        if e.get("inflate"):
            c["inflate"] = e["inflate"]
        rot = e.get("rotation") or [0, 0, 0]
        org = e.get("origin") or [0, 0, 0]
        if any(abs(r) > 1e-9 for r in rot):
            c["pivot"] = [-org[0], org[1], org[2]]
            c["rotation"] = [-rot[0], -rot[1], rot[2]]
        if e.get("box_uv"):
            # box uv: ส่งออกแบบเดียวกับ Blockbench (uv = จุดเริ่ม + mirror) — ตรงกับไฟล์ที่ผู้ทำ export เองทุกพิกเซล
            tex_i = next((f.get("texture") for f in (e.get("faces") or {}).values()
                          if isinstance(f, dict) and f.get("texture") is not None), None)
            if tex_i is None:
                return None
            ou, ov = remap[tex_i] if (not variants and tex_i != main and tex_i in remap) else (0.0, 0.0)
            off = e.get("uv_offset") or [0, 0]            # Blockbench ไม่เขียนลงไฟล์ถ้าเป็น [0, 0]
            c["uv"] = [off[0] + ou, off[1] + ov]
            if e.get("mirror_uv"):
                c["mirror"] = True
            return c
        uv = {}
        for key in FACES:
            f = (e.get("faces") or {}).get(key)
            if not isinstance(f, dict) or f.get("texture") is None or "uv" not in f:
                continue
            u1, v1, u2, v2 = face_uv(f, f.get("texture"))
            one = {"uv": [u1, v1], "uv_size": [u2 - u1, v2 - v1]}
            if key in ("up", "down"):
                one = {"uv": [u2, v2], "uv_size": [u1 - u2, v1 - v2]}
            if f.get("rotation"):
                one["uv_rotation"] = f["rotation"]
            uv[key] = one
        if not uv:
            return None
        c["uv"] = uv
        return c

    bones, names = [], set()

    def uniq(name):
        base = re.sub(r"[^A-Za-z0-9_]+", "_", str(name or "bone")).strip("_") or "bone"
        n, i = base, 2
        while n in names:
            n, i = f"{base}{i}", i + 1
        names.add(n)
        return n

    root_cubes = []

    def walk(nodes, parent):
        for n in nodes:
            if isinstance(n, str):
                e = elements.get(n)
                if e is None or e.get("type", "cube") != "cube" or e.get("export") is False:
                    continue
                if e.get("visibility") is False:
                    continue                  # ซ่อนไว้ใน Blockbench = ผู้ทำไม่ได้ตั้งใจให้เห็น
                c = cube(e)
                if c is None:
                    continue
                (bones_by[parent]["cubes"] if parent else root_cubes).append(c)
                continue
            g = groups_top.get(n.get("uuid"), n) if n.get("uuid") in groups_top else n
            if g.get("export") is False:
                continue
            name = uniq(g.get("name"))
            org = g.get("origin") or [0, 0, 0]
            b = {"name": name, "pivot": [-org[0], org[1], org[2]]}
            if parent:
                b["parent"] = parent
            rot = g.get("rotation") or [0, 0, 0]
            if any(abs(r) > 1e-9 for r in rot):
                b["rotation"] = [-rot[0], -rot[1], rot[2]]
            if g.get("bedrock_binding"):
                # (3 ต.ค.) ช่อง Binding ของ group (แบบ attachable) — ตู้ใช้บอกว่าชิ้นนี้เชื่อมส่วนไหนของตัว (companion_mode.attach_plan)
                b["binding"] = str(g["bedrock_binding"])
            b["cubes"] = []
            bones.append(b)
            bones_by[name] = b
            walk(n.get("children", []), name)

    bones_by = {}
    walk(j.get("outliner", []), None)
    if root_cubes:
        bones.insert(0, {"name": uniq("bb_root"), "pivot": [0, 0, 0], "cubes": root_cubes})
    for b in bones:
        if not b["cubes"]:
            b.pop("cubes")
    ident = identifier or ("geometry." + (re.sub(r"[^a-z0-9_.]+", "_", (j.get("model_identifier") or "").lower()).strip("_") or "bbmodel"))
    geo = {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": ident, "texture_width": tw, "texture_height": th,
                        "visible_bounds_width": 4, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": bones}]}
    return {"geometry": geo, "textures": out_tex, "variants": variants, "warnings": warnings,
            "format": meta.get("model_format"), "name": j.get("name")}


def normalize_block(blk):
    """geometry จากไฟล์รุ่นเก่า (1.8/1.10: "geometry.x": {texturewidth, bones}) -> รูปแบบใหม่ที่มีแค่ description + bones"""
    desc = dict(blk.get("description", {}))
    for old, new in (("texturewidth", "texture_width"), ("textureheight", "texture_height"),
                     ("visible_bounds_width", "visible_bounds_width"), ("visible_bounds_height", "visible_bounds_height"),
                     ("visible_bounds_offset", "visible_bounds_offset")):
        if old in blk and new not in desc:
            desc[new] = blk[old]
    desc.setdefault("texture_width", 64)
    desc.setdefault("texture_height", 64)
    return {"description": desc, "bones": [dict(b) for b in blk.get("bones", [])]}


# ── เหลือเฉพาะหัว ─────────────────────────────────────────────────────────────

_BODY_PARTS = {"body", "bodylayer", "jacket", "cape", "belt", "waistlayer",
               "rightarm", "leftarm", "rightarmlayer", "leftarmlayer", "rightsleeve", "leftsleeve",
               "rightleg", "leftleg", "rightleglayer", "leftleglayer", "rightpants", "leftpants",
               "rightitem", "leftitem"}
_HEAD_NAMES = {"head", "hat", "headlayer", "hatlayer", "helmet"}


def _norm(name):
    return re.sub(r"[\s_\-]+", "", str(name or "")).lower()


def _cube_center_y(c):
    return c["origin"][1] + c["size"][1] / 2


def extract_head(block):
    """geometry ที่มีทั้งตัว (หัว/ตัว/แขน/ขา ซ้อนกัน) -> เหลือเฉพาะหัว คืน (block ใหม่, รายงาน)

    - ตัด bone ส่วนตัว (Body/Right Arm/Left Leg/... รวมชั้น Layer) พร้อมลูกทั้งหมด
    - ลูกบาศก์ที่อยู่นอก bone หัวแต่ "สูงระดับหัว" (กลางลูกบาศก์ >= 22 เช่นปอยผมหน้าผาก) ย้ายเข้าไปอยู่ในหัว
      (เฉพาะเมื่อ bone ต้นทางไม่ได้หมุน ไม่งั้นตำแหน่งจะเพี้ยน) ต่ำกว่านั้น = ส่วนตัว ตัดทิ้ง
    - ไม่มี bone หัวเลย = คืนเหมือนเดิม
    """
    bones = [dict(b) for b in block.get("bones", [])]
    by = {b["name"]: b for b in bones}
    head = next((b for b in bones if _norm(b["name"]) == "head"), None)
    if head is None:
        return block, "ไม่มี bone หัว — ใช้ทั้งโมเดล"

    def ancestors(b):
        seen = []
        cur = by.get(b.get("parent"))
        while cur is not None and cur["name"] not in seen:
            seen.append(cur["name"])
            cur = by.get(cur.get("parent"))
        return seen

    def rotated(b):
        chain = [b] + [by[n] for n in ancestors(b)]
        return any(any(abs(a) > 1e-9 for a in (x.get("rotation") or [0, 0, 0])) for x in chain)

    drop = {b["name"] for b in bones if _norm(b["name"]) in _BODY_PARTS}
    drop |= {b["name"] for b in bones if any(a in drop for a in ancestors(b))}
    in_head = {b["name"] for b in bones if b is head or head["name"] in ancestors(b)}
    moved, cut = 0, 0
    extra = []
    for b in bones:
        if b["name"] in drop:
            cut += len(b.get("cubes", []))
            continue
        if b["name"] in in_head or not b.get("cubes"):
            continue
        keep = []
        for c in b["cubes"]:
            if _cube_center_y(c) >= 22 and not rotated(b):
                extra.append(c)
                moved += 1
            elif _cube_center_y(c) >= 22:
                keep.append(c)                        # หมุนอยู่ ย้ายไม่ได้ — ปล่อยไว้ที่เดิม
            else:
                cut += 1
        b["cubes"] = keep
    out = []
    for b in bones:
        if b["name"] in drop:
            continue
        if not b.get("cubes"):
            b.pop("cubes", None)
        out.append(b)
    if extra:
        name = "head_extra"
        while name in by:
            name += "_"
        hp = head.get("pivot", [0, 24, 0])
        nb = {"name": name, "parent": head["name"], "pivot": list(hp), "cubes": extra}
        if head.get("rotation"):
            # หัวหมุนอยู่ แต่ลูกบาศก์ที่ย้ายมาเป็นพิกัดเดิม (ไม่หมุน) -> หมุนกลับเท่าหัว
            nb["rotation"] = [-a for a in head["rotation"]]
        out.append(nb)
    new = dict(block)
    new["bones"] = out
    note = []
    if cut:
        note.append(f"ตัดส่วนตัว/แขน/ขา {cut} ชิ้น")
    if moved:
        note.append(f"ย้ายปอยผมที่อยู่นอกหัวเข้าหัว {moved} ชิ้น")
    return new, (" / ".join(note) or "มีแต่หัวอยู่แล้ว")


# ── หัวมาตรฐาน (สกินหัวที่ไม่มีโมเดล) ─────────────────────────────────────────

STD_HEAD_ID = "geometry.wd_std_head"
# ใหญ่กว่าหัวจริงนิดเดียว -> วางซ้อนบนหัวของสกินผู้เล่น/สกินตู้ได้โดยไม่กระพริบ (ตรงที่โปร่งใสเห็นหน้าเดิม)
STD_HEAD_INFLATE = 0.05
STD_HAT_INFLATE = 0.55


# ── ปอยผม (ลายอยู่ที่ "ชั้นนอกของตัว" ในรูปสกิน) ──────────────────────────────
# สกินหัวหลายตัววาดปอยผมที่สยายลงมาไว้ที่ชั้นนอกของตัว (jacket) ของผัง 64x64
# โมเดลที่มีแต่หัวไม่มีอะไรวาดตรงนั้นให้ -> ปอยผมหายตอนใส่ (ผู้ใช้ 25 ก.ย.)
# แผ่นสองแผ่นข้างล่างยกมาจากโมเดลที่ผู้ใช้ให้มาเอง (`tools/templates/hair_head.geo.json`
# = geometry.rl_ryuzaki_head) เปลี่ยนที่เดียว: แผ่นหน้า z -2.25 -> -2.3
# (-2.25 = ระนาบเดียวกับชั้นนอกของตัวเป๊ะ ๆ สองชั้นวาดทับกัน = กระพริบ; เลื่อนออก 0.05 เท่าหัว/หมวก)
JACKET_FRONT_UV = (20, 36, 8, 12)      # ชั้นนอกของตัว ด้านหน้า (north)
JACKET_BACK_UV = (32, 36, 8, 12)       # ชั้นนอกของตัว ด้านหลัง (south)
HAIR_FRONT_Z = -2.3                    # แนบอก (ต้นฉบับ -2.25)
HAIR_BACK_Z = 3.5                      # สยายห่างหลัง 1.5


def _hair_cube(origin, size, u, v):
    """แผ่นแบน (หนา 0) ที่เอาลายมาจากช่อง uv เดียว — หน้าอื่นกว้าง 0 แบบที่ Blockbench ส่งออก"""
    return {"origin": list(origin), "size": list(size), "uv": {
        "north": {"uv": [u, v], "uv_size": [8, 12]},
        "east": {"uv": [u, v], "uv_size": [0, 12]},
        "south": {"uv": [64, 64], "uv_size": [0, 0]},
        "west": {"uv": [u + 8, v], "uv_size": [0, 12]},
        "up": {"uv": [u, v], "uv_size": [8, 0]},
        "down": {"uv": [64, 64], "uv_size": [0, 0]}}}


def hair_cubes(front=False, back=False):
    """ลูกบาศก์ปอยผมที่ต้องเติมเข้า bone หัว (ลำดับ: หลังก่อน แบบโมเดลต้นฉบับ)"""
    out = []
    if back:
        out.append(_hair_cube([-4, 12, HAIR_BACK_Z], [8, 12, 0], *JACKET_BACK_UV[:2]))
    if front:
        out.append(_hair_cube([-4, 11.75, HAIR_FRONT_Z], [8, 12.5, 0], *JACKET_FRONT_UV[:2]))
    return out


def _uv_cover(img, rect):
    """สัดส่วนพิกเซลที่ไม่โปร่งใสในช่อง uv (หน่วย uv ของผัง 64x64)"""
    x, y, w, h = rect
    s = img.width / 64.0
    box = img.convert("RGBA").getchannel("A").crop(
        (int(x * s), int(y * s), max(int(x * s) + 1, int((x + w) * s)), max(int(y * s) + 1, int((y + h) * s))))
    return sum(box.histogram()[16:]) / max(1, box.width * box.height)


def jacket_hair(img, floor=0.02):
    """รูปสกินนี้มีปอยผมวาดไว้ที่ชั้นนอกของตัวด้านหน้า/ด้านหลังไหม -> (หน้า, หลัง)"""
    return _uv_cover(img, JACKET_FRONT_UV) >= floor, _uv_cover(img, JACKET_BACK_UV) >= floor


def uses_uv(block, rect, share=0.15):
    """โมเดลนี้มีลูกบาศก์ที่กินพื้นที่ uv ช่องนี้อยู่แล้วไหม (เกิน share ของช่อง = ใช้อยู่)"""
    x, y, w, h = (v / 64.0 for v in rect)
    for u, v, rw, rh in _uv_rects(block):
        ov = max(0.0, min(u + rw, x + w) - max(u, x)) * max(0.0, min(v + rh, y + h) - max(v, y))
        if ov > share * w * h:
            return True
    return False


def hair_needed(block, img, floor=0.02):
    """ต้องเติมแผ่นปอยผมด้านไหนให้โมเดลนี้ -> (หน้า, หลัง)

    มีลายที่ชั้นนอกของตัว แต่โมเดลไม่ได้ใช้ช่อง uv นั้นอยู่แล้ว = ต้องเติม
    (โมเดลที่ผู้ทำวาดปอยผมเองด้วยแผ่นของตัวเอง เช่น perinwza007 -> ไม่เติมซ้ำ)
    """
    front, back = jacket_hair(img, floor)
    return (front and not uses_uv(block, JACKET_FRONT_UV),
            back and not uses_uv(block, JACKET_BACK_UV))


def add_hair_planes(block, front=False, back=False):
    """เติมแผ่นปอยผมเข้า bone หัวของ geometry -> (block ใหม่, ข้อความรายงาน)

    ไม่ใช่ผัง 64x64 = คูณ uv ตามขนาดผังจริง / ไม่มี bone หัว = ใส่ bone ที่มีลูกบาศก์ตัวแรก
    """
    cubes = hair_cubes(front, back)
    if not cubes:
        return block, ""
    desc = dict(block.get("description", {}))
    tw, th = desc.get("texture_width", 64) or 64, desc.get("texture_height", 64) or 64
    if (tw, th) != (64, 64):
        sx, sy = tw / 64.0, th / 64.0
        for c in cubes:
            for f in c["uv"].values():
                f["uv"] = [f["uv"][0] * sx, f["uv"][1] * sy]
                f["uv_size"] = [f["uv_size"][0] * sx, f["uv_size"][1] * sy]
    bones = [dict(b) for b in block.get("bones", [])]
    head = next((b for b in bones if _norm(b["name"]) == "head"), None)
    if head is None:
        head = next((b for b in bones if b.get("cubes")), None)
    if head is None:
        return block, ""
    head["cubes"] = list(head.get("cubes") or []) + cubes
    desc["visible_bounds_width"] = max(desc.get("visible_bounds_width") or 0, 4)
    desc["visible_bounds_height"] = max(desc.get("visible_bounds_height") or 0, 4.5)
    desc["visible_bounds_offset"] = [0, 1.75, 0]
    side = " + ".join(s for s, on in (("หน้า", front), ("หลัง", back)) if on)
    return dict(block, description=desc, bones=bones), f"เติมแผ่นปอยผม{side} (ลายชั้นนอกของตัว) บน bone {head['name']}"


def std_head_id(front=False, back=False):
    s = ("f" if front else "") + ("b" if back else "")
    return STD_HEAD_ID + ("_" + s if s else "")


def std_head_geo(identifier=None, front=False, back=False):
    """โมเดลหัวมาตรฐาน (หัว + ชั้นหมวก) + แผ่นปอยผมหน้า/หลังถ้าสกินมีลายตรงนั้น"""
    block = {
        "description": {"identifier": identifier or std_head_id(front, back),
                        "texture_width": 64, "texture_height": 64,
                        "visible_bounds_width": 2, "visible_bounds_height": 3.5, "visible_bounds_offset": [0, 1.25, 0]},
        "bones": [
            {"name": "root", "pivot": [0, 0, 0]},
            {"name": "waist", "parent": "root", "pivot": [0, 12, 0]},
            {"name": "body", "parent": "waist", "pivot": [0, 24, 0]},
            {"name": "head", "parent": "body", "pivot": [0, 24, 0]},
            {"name": "skin_head", "parent": "head", "pivot": [0, 24, 0],
             "cubes": [{"origin": [-4, 24, -4], "size": [8, 8, 8], "uv": [0, 0], "inflate": STD_HEAD_INFLATE}]},
            {"name": "skin_hat", "parent": "head", "pivot": [0, 24, 0],
             "cubes": [{"origin": [-4, 24, -4], "size": [8, 8, 8], "uv": [32, 0], "inflate": STD_HAT_INFLATE}]},
        ]}
    cubes = hair_cubes(front, back)
    if cubes:
        desc = dict(block["description"])
        desc.update(visible_bounds_width=4, visible_bounds_height=4.5, visible_bounds_offset=[0, 1.75, 0])
        block = dict(block, description=desc,
                     bones=block["bones"] + [{"name": "skin_hair", "parent": "head", "pivot": [0, 24, 0],
                                              "cubes": cubes}])
    return {"format_version": "1.12.0", "minecraft:geometry": [block]}


def _uv_rects(block):
    """พื้นที่ uv (หน่วย uv) ที่ลูกบาศก์ทุกตัวใช้ — box uv คิดตามผังมาตรฐาน / แบบรายหน้าตามที่เขียน"""
    tw = block.get("description", {}).get("texture_width", 64)
    th = block.get("description", {}).get("texture_height", 64)
    out = []
    for b in block.get("bones", []):
        for c in b.get("cubes", []):
            uv = c.get("uv")
            w, h, d = (abs(x) for x in c.get("size", [0, 0, 0]))
            if isinstance(uv, list):
                u, v = uv
                out += [(u + d, v, w, d), (u + d + w, v, w, d), (u, v + d, d, h), (u + d, v + d, w, h),
                        (u + d + w, v + d, d, h), (u + 2 * d + w, v + d, w, h)]
            elif isinstance(uv, dict):
                for f in uv.values():
                    (u, v), (sw, sh) = f.get("uv", [0, 0]), f.get("uv_size", [0, 0])
                    out.append((min(u, u + sw), min(v, v + sh), abs(sw), abs(sh)))
    return [(u / tw, v / th, w / tw, h / th) for u, v, w, h in out if w > 0 and h > 0]


def uv_fit(block, img):
    """รูปนี้ "เข้ากับ" โมเดลนี้แค่ไหน (0..1) = สัดส่วนพื้นที่ uv ที่โมเดลใช้แล้วรูปมีลาย (ไม่โปร่งใส)
    ใช้จับคู่โมเดลกับรูปเมื่อชื่อไฟล์ไม่เกี่ยวกัน (ลูกบาศก์หัวมาตรฐานมีลายทุกรูป ตัวที่แยกคือปอยผม/ของประดับ)"""
    a = img.convert("RGBA").getchannel("A")
    W, H = a.size
    hit = tot = 0
    for u, v, w, h in _uv_rects(block):
        box = a.crop((int(u * W), int(v * H), max(int(u * W) + 1, int((u + w) * W)), max(int(v * H) + 1, int((v + h) * H))))
        hist = box.histogram()
        n = box.width * box.height
        hit += sum(hist[16:])
        tot += n
    return hit / tot if tot else 0.0


# ── รูปสกิน: หัวอย่างเดียว / เต็มตัว ───────────────────────────────────────────

_REGIONS = {"head": (0, 0, 32, 16), "body": (16, 16, 24, 16), "rarm": (40, 16, 16, 16),
            "rleg": (0, 16, 16, 16), "larm": (32, 48, 16, 16), "lleg": (16, 48, 16, 16)}


def classify_skin(img):
    """"head" = มีลายแค่หัว (+หมวก/ปอยผมตรงไหนก็ได้) / "full" = สกินเต็มตัว / "?" ไม่ใช่ผังสกิน"""
    im = img.convert("RGBA")
    if abs(im.width - im.height) > 1:            # 64x32 แบบเก่า = สกินเต็มตัว
        return "full" if im.width == im.height * 2 else "?"
    s = im.width / 64.0
    a = im.getchannel("A")
    cov = {}
    for k, (x, y, w, h) in _REGIONS.items():
        box = a.crop((int(x * s), int(y * s), int((x + w) * s), int((y + h) * s)))
        hist = box.histogram()
        cov[k] = sum(hist[16:]) / max(1, box.width * box.height)
    limbs = max(cov["rarm"], cov["rleg"], cov["larm"], cov["lleg"])
    if cov["body"] >= 0.5 and limbs >= 0.5:
        return "full"
    if cov["head"] >= 0.5:
        return "head"
    return "?"


def skin_arms(img):
    """(29 ก.ย.) สกินเต็มตัวนี้วาดมาให้แขนแบบไหน -> "slim" (แขนเล็ก 3 ช่อง แบบ Alex) / "classic" (แขนใหญ่ 4 ช่อง แบบ Steve)

    แขนเล็กกว้าง 3 ช่อง เลยไม่ใช้สองคอลัมน์ท้ายของผังแขน (ลายด้านหลังแขนสิ้นสุดก่อน)
      แขนขวา x 54-55 แถว 20-31 / แขนซ้าย x 46-47 แถว 52-63 -> โปร่งใสทั้งสองจุด = แขนเล็ก
    รูป 64x32 แบบเก่ามีแต่แขนใหญ่ / ไม่ใช่ผังสกิน = None
    """
    im = img.convert("RGBA")
    if im.width == im.height * 2:
        return "classic"
    if abs(im.width - im.height) > 1:
        return None
    s = im.width / 64.0
    a = im.getchannel("A")

    def empty(x, y, w, h):
        box = a.crop((int(x * s), int(y * s), int((x + w) * s), int((y + h) * s)))
        return sum(box.histogram()[16:]) == 0

    return "slim" if empty(54, 20, 2, 12) and empty(46, 52, 2, 12) else "classic"


# ── .docx ของผู้เล่น ──────────────────────────────────────────────────────────

def docx_paragraphs(data):
    with zipfile.ZipFile(io.BytesIO(data) if isinstance(data, bytes) else data) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    out = []
    for para in re.findall(r"<w:p(?:\s[^>]*)?>.*?</w:p>", xml, flags=re.S):
        t = "".join(re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", para, flags=re.S))
        for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'")):
            t = t.replace(a, b)
        if t.strip():
            out.append(t.strip())
    return out


def read_profile_docx(data):
    """-> {"xbox": ชื่อ Xbox หรือ None, "role": ชื่อตัวโรล, "discord": ..., "chest": True/False/None, "chest_text": ..., "lines": [...]}"""
    lines = docx_paragraphs(data)
    info = {"xbox": None, "role": None, "discord": None, "chest": None, "chest_text": None, "lines": lines}

    for line in lines:
        low = line.lower()
        if info["xbox"] is None and "xbox" in low:
            m = re.search(r"xbox\s*[:：]?\s*(.+)$", line, flags=re.I)     # "Xbox : a" / "Xbox: a" / "Xbox a"
            if m and m.group(1).strip():
                info["xbox"] = m.group(1).strip()
        elif info["role"] is None and "ชื่อตัวโรล" in line:
            v = re.split(r"[:：]", line, 1)[1].strip() if re.search(r"[:：]", line) else ""
            v = re.split(r"\s+ชื่อ", v)[0].strip()             # "Fiona ชื่อ" (ข้อความถูกตัดข้ามบรรทัด)
            if v:
                info["role"] = v
        elif info["discord"] is None and "discord" in low:
            v = re.split(r"[:：]", line, 1)[1].strip() if re.search(r"[:：]", line) else ""
            if v:
                info["discord"] = v
        elif "หน้าอก" in line:
            v = line.split(":", 1)[1].strip() if ":" in line else ""
            info["chest_text"] = v
            vv = v.replace(" ", "")
            if not vv or vv in ("-", "–"):
                info["chest"] = None
            elif "ไม่" in vv or vv.lower().startswith("no"):
                info["chest"] = False
            elif any(k in vv for k in ("ต้องการ", "เอา", "ใส่")) or vv.lower().startswith("yes"):
                info["chest"] = True
            else:
                info["chest"] = None
    if info["xbox"] is None:
        # ไม่มีคำว่า Xbox: เอาบรรทัดสุดท้ายที่ไม่มี ":" (บางคนพิมพ์แค่ชื่อไว้ท้ายไฟล์)
        plain = [ln for ln in lines if ":" not in ln and "：" not in ln and len(ln) <= 32]
        if plain:
            info["xbox"] = plain[-1].strip()
    if info["xbox"]:
        info["xbox"] = info["xbox"].strip().strip(".,;").strip()
    return info


def strip_numbering(name):
    """'12) fushinoel' -> 'fushinoel' / '3. abc' -> 'abc' (เลขนำหน้าเป็นแค่ลำดับ ไม่ใช่ชื่อ)"""
    return re.sub(r"^\s*\d+\s*[\)\].:\-–]\s*", "", str(name)).strip() or str(name).strip()
