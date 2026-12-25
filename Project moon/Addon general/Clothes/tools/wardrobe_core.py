# -*- coding: utf-8 -*-
"""
Wardrobe Core - ตัวสร้างไฟล์แอดออนตู้เสื้อผ้า (Minecraft Bedrock)
================================================================
ทุกอย่างในแอดออนถูกสร้างจากไฟล์เดียวคือ  tools/wardrobe.json
เรียกใช้ผ่าน  tools/build.py  หรือหน้าโปรแกรม  tools/wardrobe_studio.py

ไฟล์ที่ถูกสร้างทับทุกครั้งที่ build:
    BP/entities/player.json            (เฉพาะ component group / event ของ bunny:)
    BP/scripts/cosmetics.js
    RP/entity/player.entity.json       (เฉพาะ textures / geometry / render_controllers)
    RP/render_controllers/bunny_player.render_controllers.json
    RP/texts/en_US.lang

หลักการทำงาน
------------
ผู้เล่นใน Bedrock มีตัวเลขให้ยืมใช้ 3 ช่อง (slot) คือ
    minecraft:variant  /  minecraft:mark_variant  /  minecraft:skin_id
ฝั่ง resource pack อ่านค่ากลับได้ด้วย query.variant / query.mark_variant / query.skin_id

หนึ่ง slot ใส่ได้หลายหมวด โดยยัดรวมเป็นเลขเดียวแบบ mixed radix
    ค่ารวม = ผลรวมของ (ค่าในหมวด x stride ของหมวด)
    stride ของหมวดแรก = 1, หมวดถัดไป = คูณสะสมด้วยจำนวนแบบของหมวดก่อนหน้า
แล้วถอดกลับใน molang ด้วย math.mod / math.floor
ถ้าหมวดนั้นอยู่ใน slot ตัวเดียว สูตรจะย่อเหลือ math.clamp(query.x, 0, n) เหมือนเดิม
"""

from __future__ import annotations

import json
import re
import shutil
import unicodedata
from pathlib import Path

# ── ค่าคงที่ ─────────────────────────────────────────────────────────────────

SLOT_IDS = ["variant", "mark_variant", "skin_id"]
SLOT_LABEL = {
    "variant": "variant (ช่องที่ 1)",
    "mark_variant": "mark_variant (ช่องที่ 2)",
    "skin_id": "skin_id (ช่องที่ 3)",
}
SLOT_COMPONENT = {s: f"minecraft:{s}" for s in SLOT_IDS}

KIND_SKIN = "skin"        # เปลี่ยน texture ของตัวผู้เล่นเอง (ชุด/สกิน)
KIND_OVERLAY = "overlay"  # โมเดลชิ้นใหม่ซ้อนบนตัวผู้เล่น (ผม/ที่คาดผม/ปีก ฯลฯ)

MAX_SLOT_VALUE = 255      # เกินนี้เกมเริ่มไม่รับ - เตือนไว้ก่อน

# โฟลเดอร์ปลายทางในรีซอร์สแพ็ค
DIR_MODEL = "models/entity"
DIR_TEXTURE = "textures/entity"
DIR_ICON = "textures/ui/bunny"

GENERATED_HEADER = (
    "ไฟล์นี้ถูกสร้างโดย tools/build.py - อย่าแก้ด้วยมือ\n"
    "ให้แก้ที่ tools/wardrobe.json (หรือใช้โปรแกรม Wardrobe Studio) แล้วสั่ง build ใหม่"
)


# ── helper ทั่วไป ────────────────────────────────────────────────────────────

def jload(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def jdump(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


_SLUG_OK = re.compile(r"[^a-z0-9_]+")


def slugify(text, fallback="item"):
    """ทำชื่อไฟล์ปลอดภัย - ตัด § code, ตัดวรรณยุกต์, เหลือ a-z0-9_"""
    text = re.sub(r"§.", "", str(text or ""))
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.replace(" ", "_").replace("-", "_").lower()
    text = _SLUG_OK.sub("", text).strip("_")
    text = re.sub(r"_+", "_", text)
    return text or fallback


def unique_slug(base, taken):
    """ต่อเลขท้ายจนกว่าจะไม่ซ้ำกับที่มีอยู่"""
    base = base or "item"
    if base not in taken:
        return base
    i = 2
    while f"{base}{i}" in taken:
        i += 1
    return f"{base}{i}"


def strip_mc(text):
    """ตัด § color code ออก - ใช้ตอนโชว์ในโปรแกรม"""
    return re.sub(r"§.", "", str(text or ""))


# ── โครงข้อมูลเริ่มต้น ───────────────────────────────────────────────────────

def default_data():
    """ตู้เสื้อผ้าเปล่า - มีหมวดมาตรฐาน 3 หมวด แต่ยังไม่มีชุดข้างใน"""
    return {
        "namespace": "bunny",
        "menu_title": "ตู้เสื้อผ้า (Wardrobe)",
        "categories": [
            {
                "id": "clothes",
                "name": "§0§lชุด (Outfit)",
                "kind": KIND_SKIN,
                "slot": "variant",
                "icon": "",
                "none_name": "§4§lไม่ใส่ (None)",
                "none_icon": "textures/ui/bunny/none",
                "options": [],
            },
            {
                "id": "head",
                "name": "§0§lทรงผม (Hairstyle)",
                "kind": KIND_OVERLAY,
                "slot": "mark_variant",
                "icon": "",
                "none_name": "§4§lไม่ใส่ (None)",
                "none_icon": "textures/ui/bunny/none",
                "options": [],
            },
            {
                "id": "band",
                "name": "§0§lที่คาดผม (Headband)",
                "kind": KIND_OVERLAY,
                "slot": "skin_id",
                "icon": "",
                "none_name": "§4§lไม่ใส่ (None)",
                "none_icon": "textures/ui/bunny/none",
                "options": [],
            },
        ],
        # ทะเบียนโมเดล: geometry id -> ไฟล์ + texture ที่จับคู่ได้
        "models": {},
        # ทะเบียน texture ที่เคยนำเข้า: rp path (ไม่มีนามสกุล) -> ข้อมูล
        "textures": {},
    }


# ── ชั้นข้อมูล ───────────────────────────────────────────────────────────────

class WardrobeData:
    """อ่าน/เขียน tools/wardrobe.json พร้อมฟังก์ชันแก้ข้อมูลที่ใช้บ่อย"""

    def __init__(self, path, data=None):
        self.path = Path(path)
        self.data = data if data is not None else default_data()

    # -- โหลด/บันทึก ---------------------------------------------------------

    @classmethod
    def load(cls, path):
        path = Path(path)
        if not path.exists():
            obj = cls(path, default_data())
            obj.save()
            return obj
        data = jload(path)
        merged = default_data()
        merged.update(data)
        merged.setdefault("models", {})
        merged.setdefault("textures", {})
        for cat in merged["categories"]:
            cat.setdefault("kind", KIND_OVERLAY)
            cat.setdefault("slot", "variant")
            cat.setdefault("options", [])
            cat.setdefault("none_name", "§4§lไม่ใส่ (None)")
            cat.setdefault("none_icon", "textures/ui/bunny/none")
            cat.setdefault("icon", "")
            for opt in cat["options"]:
                opt.setdefault("model", None)
                opt.setdefault("icon", "")
        return cls(path, merged)

    def save(self):
        jdump(self.path, self.data)

    # -- เข้าถึงส่วนต่าง ๆ ---------------------------------------------------

    @property
    def namespace(self):
        return self.data.get("namespace", "bunny")

    @property
    def categories(self):
        return self.data["categories"]

    @property
    def models(self):
        return self.data["models"]

    @property
    def textures(self):
        return self.data["textures"]

    def category(self, category_id):
        for cat in self.categories:
            if cat["id"] == category_id:
                return cat
        return None

    def category_index(self, category_id):
        for i, cat in enumerate(self.categories):
            if cat["id"] == category_id:
                return i
        return -1

    def slot_categories(self, slot):
        """หมวดทั้งหมดที่ใช้ slot นี้ เรียงตามลำดับในไฟล์"""
        return [c for c in self.categories if c.get("slot") == slot]

    def stride_of(self, category):
        """ตัวคูณของหมวดนี้ใน slot (mixed radix)"""
        stride = 1
        for cat in self.slot_categories(category["slot"]):
            if cat["id"] == category["id"]:
                return stride
            stride *= len(cat["options"]) + 1
        return stride

    def slot_total(self, slot):
        """จำนวนค่ารวมที่เป็นไปได้ทั้งหมดของ slot นี้"""
        total = 1
        for cat in self.slot_categories(slot):
            total *= len(cat["options"]) + 1
        return total

    def used_slots(self):
        return [s for s in SLOT_IDS if self.slot_categories(s)]

    def free_slot(self):
        """slot ที่ยังไม่มีใครใช้ - ไม่มีแล้วคืน None"""
        for s in SLOT_IDS:
            if not self.slot_categories(s):
                return s
        return None

    # -- แก้ไขหมวด -----------------------------------------------------------

    def add_category(self, name, kind, slot=None, category_id=None):
        cid = category_id or unique_slug(slugify(name, "cat"),
                                         {c["id"] for c in self.categories})
        slot = slot or self.free_slot() or "variant"
        cat = {
            "id": cid,
            "name": name,
            "kind": kind,
            "slot": slot,
            "icon": "",
            "none_name": "§4§lไม่ใส่ (None)",
            "none_icon": "textures/ui/bunny/none",
            "options": [],
        }
        self.categories.append(cat)
        return cat

    def remove_category(self, category_id):
        idx = self.category_index(category_id)
        if idx < 0:
            return None
        return self.categories.pop(idx)

    # -- แก้ไขชุด ------------------------------------------------------------

    def option_ids(self):
        return {o["id"] for c in self.categories for o in c["options"]}

    def add_option(self, category_id, name, texture, model=None, icon="", option_id=None):
        cat = self.category(category_id)
        if cat is None:
            raise KeyError(f"ไม่มีหมวด {category_id}")
        oid = option_id or unique_slug(slugify(name, "outfit"), self.option_ids())
        opt = {
            "id": oid,
            "name": name,
            "texture": texture,
            "model": model,
            "icon": icon,
        }
        cat["options"].append(opt)
        return opt

    def remove_option(self, category_id, option_id):
        cat = self.category(category_id)
        if cat is None:
            return None
        for i, opt in enumerate(cat["options"]):
            if opt["id"] == option_id:
                return cat["options"].pop(i)
        return None

    def move_option(self, category_id, option_id, delta):
        cat = self.category(category_id)
        if cat is None:
            return False
        opts = cat["options"]
        for i, opt in enumerate(opts):
            if opt["id"] == option_id:
                j = max(0, min(len(opts) - 1, i + delta))
                if i == j:
                    return False
                opts.insert(j, opts.pop(i))
                return True
        return False

    # -- ทะเบียนโมเดล / texture ----------------------------------------------

    def register_model(self, geometry, rp_file, textures=None, locked=False):
        entry = self.models.setdefault(geometry, {})
        entry["file"] = rp_file
        entry.setdefault("textures", [])
        if textures:
            for t in textures:
                if t not in entry["textures"]:
                    entry["textures"].append(t)
        entry["locked"] = bool(locked or entry.get("locked"))
        return entry

    def register_texture(self, rp_path, kind="entity", source=""):
        entry = self.textures.setdefault(rp_path, {})
        entry["kind"] = kind
        if source:
            entry["source"] = source
        return entry

    def allowed_textures(self, geometry):
        """texture ที่ผูกไว้กับโมเดลนี้ - คืน None ถ้าไม่ได้ล็อก (ใช้ได้ทุกอัน)"""
        entry = self.models.get(geometry)
        if not entry or not entry.get("locked"):
            return None
        return list(entry.get("textures", []))

    def texture_allowed(self, geometry, texture):
        allowed = self.allowed_textures(geometry)
        return allowed is None or texture in allowed

    def used_textures(self):
        used = {}
        for cat in self.categories:
            for opt in cat["options"]:
                used.setdefault(opt.get("texture", ""), []).append((cat["id"], opt["id"]))
        used.pop("", None)
        return used

    def used_models(self):
        used = {}
        for cat in self.categories:
            for opt in cat["options"]:
                if opt.get("model"):
                    used.setdefault(opt["model"], []).append((cat["id"], opt["id"]))
        return used

    def used_icons(self):
        used = {}
        for cat in self.categories:
            for opt in cat["options"]:
                if opt.get("icon"):
                    used.setdefault(opt["icon"], []).append((cat["id"], opt["id"]))
            if cat.get("none_icon"):
                used.setdefault(cat["none_icon"], []).append((cat["id"], "__none__"))
        return used


# ── โมเดล (.geo.json) ────────────────────────────────────────────────────────

def read_geometry_ids(path):
    """คืนรายชื่อ geometry identifier ในไฟล์ .geo.json"""
    data = jload(path)
    ids = []
    if "minecraft:geometry" in data:
        for block in data["minecraft:geometry"]:
            ident = block.get("description", {}).get("identifier")
            if ident:
                ids.append(ident)
    else:  # รูปแบบเก่า 1.8.0: {"geometry.xxx": {...}}
        for key in data:
            if str(key).startswith("geometry."):
                ids.append(str(key).split(":")[0])
    return ids


# ── นำไฟล์เข้าแอดออน ────────────────────────────────────────────────────────

class AddonPaths:
    def __init__(self, addon_dir):
        self.root = Path(addon_dir)
        self.bp = self.root / "BP"
        self.rp = self.root / "RP"

    def rp_file(self, rp_path):
        """rp path (ไม่มีนามสกุล เช่น textures/entity/x) -> Path จริง"""
        return self.rp / rp_path

    def exists_texture(self, rp_path):
        return (self.rp / (rp_path + ".png")).exists() or \
               (self.rp / (rp_path + ".tga")).exists()


def import_model(paths: AddonPaths, src, slug):
    """คัดลอกไฟล์โมเดลเข้า RP/models/entity แล้วคืน (rp_path, [geometry ids])"""
    src = Path(src)
    ids = read_geometry_ids(src)
    if not ids:
        raise ValueError("ไฟล์นี้ไม่มี geometry identifier - ไม่ใช่ .geo.json ที่ถูกต้อง")
    name = f"{slug}.geo.json"
    dst = paths.rp / DIR_MODEL / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return f"{DIR_MODEL}/{name}", ids


def import_texture(paths: AddonPaths, src, folder, slug):
    """คัดลอก texture เข้า RP/textures/entity/<folder> แล้วคืน rp path (ไม่มีนามสกุล)"""
    src = Path(src)
    sub = f"{DIR_TEXTURE}/{folder}" if folder else DIR_TEXTURE
    dst = paths.rp / sub / f"{slug}.png"
    dst.parent.mkdir(parents=True, exist_ok=True)
    _copy_as_png(src, dst)
    return f"{sub}/{slug}"


def import_icon(paths: AddonPaths, src, slug, max_size=256):
    """คัดลอกไอคอนเข้า RP/textures/ui/bunny แล้วคืน rp path (ไม่มีนามสกุล)

    ไอคอนใหญ่เกินจำเป็นจะถูกย่อลง ไม่งั้นแพ็คบวมโดยใช่เหตุ
    """
    from PIL import Image
    src = Path(src)
    dst = paths.rp / DIR_ICON / f"{slug}.png"
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im = im.convert("RGBA")
        if max(im.size) > max_size:
            im.thumbnail((max_size, max_size), Image.LANCZOS)
        im.save(dst, "PNG")
    return f"{DIR_ICON}/{slug}"


def _copy_as_png(src, dst):
    """คัดลอกรูป - ถ้าไม่ใช่ .png จะแปลงให้ (เกมอ่าน png เป็นหลัก)"""
    if src.suffix.lower() == ".png":
        shutil.copy2(src, dst)
        return
    from PIL import Image
    with Image.open(src) as im:
        im.convert("RGBA").save(dst, "PNG")


# ── ตัวสร้างไฟล์แอดออน ──────────────────────────────────────────────────────

class BuildResult:
    def __init__(self):
        self.written = []
        self.warnings = []
        self.errors = []

    @property
    def ok(self):
        return not self.errors

    def summary(self):
        parts = [f"เขียนไฟล์ {len(self.written)} ไฟล์"]
        if self.warnings:
            parts.append(f"เตือน {len(self.warnings)}")
        if self.errors:
            parts.append(f"ผิดพลาด {len(self.errors)}")
        return " / ".join(parts)


class Builder:
    def __init__(self, addon_dir, wardrobe: WardrobeData):
        self.paths = AddonPaths(addon_dir)
        self.w = wardrobe
        self.ns = wardrobe.namespace

    # -- molang --------------------------------------------------------------

    def decode_expr(self, category):
        """สูตร molang ดึงค่าของหมวดนี้ออกจาก slot"""
        slot = category["slot"]
        query = f"query.{slot}"
        radix = len(category["options"]) + 1
        top = radix - 1
        alone = len(self.w.slot_categories(slot)) == 1
        if alone:
            return f"math.clamp({query}, 0, {top})"
        stride = self.w.stride_of(category)
        inner = query if stride == 1 else f"math.floor({query} / {stride})"
        return f"math.clamp(math.mod({inner}, {radix}), 0, {top})"

    def slot_event(self, slot):
        return f"{self.ns}:{slot}_"

    # -- ชื่อ alias ในไฟล์ entity --------------------------------------------

    def texture_aliases(self):
        """rp texture path -> ชื่อ alias ที่ใช้ในไฟล์ entity/render controller"""
        alias = {}
        for cat in self.w.categories:
            for i, opt in enumerate(cat["options"], start=1):
                tex = opt.get("texture")
                if tex and tex not in alias:
                    alias[tex] = f"{cat['id']}{i}"
        return alias

    def geometry_aliases(self):
        """geometry id -> ชื่อ alias"""
        alias = {}
        for cat in self.w.categories:
            if cat["kind"] != KIND_OVERLAY:
                continue
            for i, opt in enumerate(cat["options"], start=1):
                geo = opt.get("model")
                if geo and geo not in alias:
                    alias[geo] = f"{cat['id']}_m{i}"
        return alias

    # -- ตรวจก่อนสร้าง -------------------------------------------------------

    def validate(self, res: BuildResult):
        seen_cat = set()
        skin_cats = [c for c in self.w.categories if c["kind"] == KIND_SKIN]
        if len(skin_cats) > 1:
            res.errors.append(
                "หมวดแบบ 'สกิน (skin)' มีได้หมวดเดียว - ตอนนี้มี "
                + ", ".join(strip_mc(c["name"]) for c in skin_cats))

        for cat in self.w.categories:
            label = strip_mc(cat["name"])
            if cat["id"] in seen_cat:
                res.errors.append(f"หมวด id ซ้ำ: {cat['id']}")
            seen_cat.add(cat["id"])
            if cat["slot"] not in SLOT_IDS:
                res.errors.append(f"[{label}] slot ไม่ถูกต้อง: {cat['slot']}")

            seen_opt = set()
            for opt in cat["options"]:
                name = strip_mc(opt["name"])
                if opt["id"] in seen_opt:
                    res.errors.append(f"[{label}] ชุด id ซ้ำ: {opt['id']}")
                seen_opt.add(opt["id"])

                tex = opt.get("texture")
                if not tex:
                    res.errors.append(f"[{label}] {name}: ยังไม่ได้ใส่ texture")
                elif not self.paths.exists_texture(tex):
                    res.errors.append(f"[{label}] {name}: หา texture ไม่เจอ -> RP/{tex}.png")

                icon = opt.get("icon")
                if not icon:
                    res.warnings.append(f"[{label}] {name}: ยังไม่มีไอคอน (เมนูจะใช้ไอคอนของหมวดแทน)")
                elif not self.paths.exists_texture(icon):
                    res.errors.append(f"[{label}] {name}: หาไอคอนไม่เจอ -> RP/{icon}.png")

                geo = opt.get("model")
                if cat["kind"] == KIND_OVERLAY:
                    if not geo:
                        res.errors.append(f"[{label}] {name}: หมวดนี้ต้องมีโมเดล (.geo.json)")
                    else:
                        entry = self.w.models.get(geo)
                        if not entry:
                            res.errors.append(f"[{label}] {name}: โมเดล {geo} ไม่อยู่ในทะเบียน")
                        elif not (self.paths.rp / entry["file"]).exists():
                            res.errors.append(f"[{label}] {name}: หาไฟล์โมเดลไม่เจอ -> RP/{entry['file']}")
                        elif tex and not self.w.texture_allowed(geo, tex):
                            res.errors.append(
                                f"[{label}] {name}: โมเดล {geo} ถูกล็อกให้ใช้เฉพาะ texture ที่ผูกไว้ "
                                f"แต่ตอนนี้จับคู่กับ {tex}")
                elif geo:
                    res.warnings.append(
                        f"[{label}] {name}: หมวดแบบสกินไม่ใช้โมเดล - ระบบจะข้ามโมเดล {geo}")

        for slot in self.w.used_slots():
            total = self.w.slot_total(slot)
            if total > MAX_SLOT_VALUE:
                res.errors.append(
                    f"{SLOT_LABEL[slot]}: จำนวนค่ารวม {total} เกิน {MAX_SLOT_VALUE} "
                    f"- ลดจำนวนชุด หรือย้ายบางหมวดไป slot อื่น")
            elif total > 64:
                res.warnings.append(
                    f"{SLOT_LABEL[slot]}: ค่ารวม {total} ค่า - ไฟล์ player.json จะใหญ่ขึ้นมาก")

    # -- สร้างไฟล์ -----------------------------------------------------------

    def build(self) -> BuildResult:
        res = BuildResult()
        self.validate(res)
        if res.errors:
            return res
        self._build_bp_entity(res)
        self._build_cosmetics_js(res)
        self._build_rp_entity(res)
        self._build_render_controllers(res)
        self._build_lang(res)
        return res

    # BP/entities/player.json
    def _build_bp_entity(self, res):
        path = self.paths.bp / "entities/player.json"
        data = jload(path)
        ent = data["minecraft:entity"]

        groups = {k: v for k, v in ent.get("component_groups", {}).items()
                  if not k.startswith(f"{self.ns}:")}
        events = {k: v for k, v in ent.get("events", {}).items()
                  if not k.startswith(f"{self.ns}:")}

        for slot in self.w.used_slots():
            total = self.w.slot_total(slot)
            names = [f"{self.ns}:{slot}_{i}" for i in range(total)]
            for i, name in enumerate(names):
                groups[name] = {SLOT_COMPONENT[slot]: {"value": i}}
            for i, name in enumerate(names):
                others = [n for n in names if n != name]
                ev = {"add": {"component_groups": [name]}}
                if others:
                    ev["remove"] = {"component_groups": others}
                events[name] = ev

        ent["component_groups"] = groups
        ent["events"] = events
        jdump(path, data)
        res.written.append("BP/entities/player.json")

    # BP/scripts/cosmetics.js
    def _build_cosmetics_js(self, res):
        j = lambda v: json.dumps(v, ensure_ascii=False)

        slots = {}
        for slot in self.w.used_slots():
            slots[slot] = {
                "event": self.slot_event(slot),
                "categories": [c["id"] for c in self.w.slot_categories(slot)],
            }

        lines = []
        lines.append("/**")
        lines.append(" * ทะเบียนเครื่องแต่งกาย - " + GENERATED_HEADER.replace("\n", "\n * "))
        lines.append(" */")
        lines.append("")
        lines.append(f"export const MENU_TITLE = {j(self.w.data.get('menu_title', 'ตู้เสื้อผ้า (Wardrobe)'))};")
        lines.append("")
        lines.append("/** ช่องตัวเลขของผู้เล่นที่ใช้เก็บค่า - หนึ่งช่องใส่ได้หลายหมวด */")
        lines.append("export const SLOTS = {")
        for slot, info in slots.items():
            cats = ", ".join(j(c) for c in info["categories"])
            lines.append(f"    {j(slot)}: {{ event: {j(info['event'])}, categories: [{cats}] }},")
        lines.append("};")
        lines.append("")
        lines.append("export const CATEGORIES = [")
        for cat in self.w.categories:
            icon = cat.get("icon") or (cat["options"][0].get("icon") if cat["options"] else "") \
                or cat.get("none_icon", "")
            lines.append("    {")
            lines.append(f"        id: {j(cat['id'])},")
            lines.append(f"        name: {j(cat['name'])},")
            lines.append(f"        icon: {j(icon)},")
            lines.append(f"        slot: {j(cat['slot'])},")
            lines.append(f"        stride: {self.w.stride_of(cat)},")
            prop = "{}:{}".format(self.ns, cat["id"])
            lines.append(f"        prop: {j(prop)},")
            lines.append("        options: [")
            none_icon = cat.get("none_icon", "")
            lines.append(f"            {{ name: {j(cat.get('none_name', 'None'))}, value: 0, icon: {j(none_icon)} }},")
            for i, opt in enumerate(cat["options"], start=1):
                oi = opt.get("icon") or none_icon
                lines.append(f"            {{ name: {j(opt['name'])}, value: {i}, icon: {j(oi)} }},")
            lines.append("        ],")
            lines.append("    },")
        lines.append("];")
        lines.append("")
        lines.append("export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));")
        lines.append("")

        path = self.paths.bp / "scripts/cosmetics.js"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines), encoding="utf-8")
        res.written.append("BP/scripts/cosmetics.js")

    # RP/entity/player.entity.json
    def _build_rp_entity(self, res):
        path = self.paths.rp / "entity/player.entity.json"
        data = jload(path)
        desc = data["minecraft:client_entity"]["description"]

        textures = {
            "default": "textures/entity/steve",
            "cape": "textures/entity/cape_invisible",
        }
        for tex, alias in self.texture_aliases().items():
            textures[alias] = tex
        desc["textures"] = textures

        geometry = {
            "default": "geometry.humanoid.custom",
            "cape": "geometry.cape",
        }
        for geo, alias in self.geometry_aliases().items():
            geometry[alias] = geo
        desc["geometry"] = geometry

        controllers = [
            {"controller.render.player.first_person": "variable.is_first_person"},
            {"controller.render.player.third_person":
                "!variable.is_first_person && !variable.map_face_icon"},
        ]
        for cat in self.w.categories:
            if cat["kind"] != KIND_OVERLAY or not cat["options"]:
                continue
            name = f"controller.render.{self.ns}.{cat['id']}"
            cond = ("!variable.is_first_person && !variable.map_face_icon && "
                    f"{self.decode_expr(cat)} > 0")
            controllers.append({name: cond})
        controllers.append({"controller.render.player.map": "variable.map_face_icon"})
        desc["render_controllers"] = controllers

        jdump(path, data)
        res.written.append("RP/entity/player.entity.json")

    # RP/render_controllers/bunny_player.render_controllers.json
    def _build_render_controllers(self, res):
        tex_alias = self.texture_aliases()
        geo_alias = self.geometry_aliases()

        skin_cat = next((c for c in self.w.categories if c["kind"] == KIND_SKIN), None)
        if skin_cat is not None and skin_cat["options"]:
            skins = ["Texture.default"] + [
                f"Texture.{tex_alias[o['texture']]}" for o in skin_cat["options"]]
            index = f"Array.skins[{self.decode_expr(skin_cat)}]"
        else:
            skins = ["Texture.default"]
            index = "Texture.default"

        controllers = {
            "controller.render.player.first_person": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": [index],
                "part_visibility": [
                    {"*": False},
                    {"rightArm": "query.get_equipped_item_name(0, 1) == '' || query.get_equipped_item_name(0, 1) == 'filled_map'"},
                    {"rightSleeve": "query.get_equipped_item_name(0, 1) == '' || query.get_equipped_item_name(0, 1) == 'filled_map'"},
                    {"leftArm": "(query.get_equipped_item_name(0, 1) == 'filled_map' && query.get_equipped_item_name('off_hand') != 'shield') || (query.get_equipped_item_name('off_hand') == 'filled_map' && !query.item_is_charged) || (!query.item_is_charged && (variable.item_use_normalized > 0 && variable.item_use_normalized < 1.0))"},
                    {"leftSleeve": "(query.get_equipped_item_name(0, 1) == 'filled_map' && query.get_equipped_item_name('off_hand') != 'shield') || (query.get_equipped_item_name('off_hand') == 'filled_map' && !query.item_is_charged) || (!query.item_is_charged && (variable.item_use_normalized > 0 && variable.item_use_normalized < 1.0))"},
                ],
            },
            "controller.render.player.third_person": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": [index],
                "part_visibility": [
                    {"*": True},
                    {"helmet": "variable.helmet_layer_visible"},
                    {"leftLegging": "variable.leg_layer_visible"},
                    {"rightLegging": "variable.leg_layer_visible"},
                    {"leftBoot": "variable.boot_layer_visible"},
                    {"rightBoot": "variable.boot_layer_visible"},
                    {"leftSock": "variable.boot_layer_visible && variable.leg_layer_visible"},
                    {"rightSock": "variable.boot_layer_visible && variable.leg_layer_visible"},
                    {"bodyArmor": "variable.chest_layer_visible && !query.has_cape"},
                    {"leftArmArmor": "variable.chest_layer_visible && !query.has_cape"},
                    {"rightArmArmor": "variable.chest_layer_visible && !query.has_cape"},
                    {"belt": "variable.chest_layer_visible && variable.leg_layer_visible"},
                ],
            },
        }
        if len(skins) > 1:
            arrays = {"textures": {"Array.skins": skins}}
            controllers["controller.render.player.first_person"]["arrays"] = arrays
            controllers["controller.render.player.third_person"]["arrays"] = \
                {"textures": {"Array.skins": list(skins)}}

        for cat in self.w.categories:
            if cat["kind"] != KIND_OVERLAY or not cat["options"]:
                continue
            cid = cat["id"]
            tex_arr = ["Texture.default"] + [
                f"Texture.{tex_alias[o['texture']]}" for o in cat["options"]]
            geo_arr = [f"Geometry.{geo_alias[cat['options'][0]['model']]}"] + [
                f"Geometry.{geo_alias[o['model']]}" for o in cat["options"]]
            expr = self.decode_expr(cat)
            controllers[f"controller.render.{self.ns}.{cid}"] = {
                "arrays": {
                    "textures": {f"Array.{cid}_tex": tex_arr},
                    "geometries": {f"Array.{cid}_geo": geo_arr},
                },
                "geometry": f"Array.{cid}_geo[{expr}]",
                "materials": [{"*": "Material.default"}],
                "textures": [f"Array.{cid}_tex[{expr}]"],
            }

        path = self.paths.rp / "render_controllers/bunny_player.render_controllers.json"
        jdump(path, {"format_version": "1.8.0", "render_controllers": controllers})
        res.written.append("RP/render_controllers/bunny_player.render_controllers.json")

    # RP/texts/en_US.lang
    def _build_lang(self, res):
        title = strip_mc(self.w.data.get("menu_title", "Wardrobe"))
        lines = [
            "## Moonveil bunny - Wardrobe",
            "## " + GENERATED_HEADER.replace("\n", "\n## "),
            f"item.{self.ns}:cosmetic_menu.name={title}",
            "",
        ]
        for cat in self.w.categories:
            lines.append(f"## {strip_mc(cat['name'])} ({len(cat['options'])} แบบ)")
            for opt in cat["options"]:
                lines.append(f"##   - {strip_mc(opt['name'])}")
        path = self.paths.rp / "texts/en_US.lang"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        res.written.append("RP/texts/en_US.lang")


# ── ลบไฟล์ที่ไม่มีใครใช้แล้ว ────────────────────────────────────────────────

def prune_unused_assets(paths: AddonPaths, w: WardrobeData, dry_run=True):
    """หา (และลบ) ไฟล์ texture/icon/model ที่ไม่มีชุดไหนอ้างถึงแล้ว"""
    keep_tex = set(w.used_textures()) | set(w.used_icons())
    keep_model_files = {w.models[g]["file"] for g in w.used_models() if g in w.models}

    removed = []
    for folder in (DIR_TEXTURE, DIR_ICON):
        base = paths.rp / folder
        if not base.exists():
            continue
        for f in base.rglob("*.png"):
            rp_path = f.relative_to(paths.rp).as_posix()[:-4]
            if rp_path in keep_tex:
                continue
            if rp_path == "textures/ui/bunny/none":
                continue
            removed.append(rp_path + ".png")
            if not dry_run:
                f.unlink()

    base = paths.rp / DIR_MODEL
    if base.exists():
        for f in base.glob("*.geo.json"):
            rp_path = f.relative_to(paths.rp).as_posix()
            if rp_path in keep_model_files:
                continue
            removed.append(rp_path)
            if not dry_run:
                f.unlink()

    if not dry_run:
        for geo in [g for g in list(w.models) if g not in w.used_models()]:
            w.models.pop(geo, None)
        for tex in [t for t in list(w.textures) if t not in keep_tex]:
            w.textures.pop(tex, None)
    return removed
