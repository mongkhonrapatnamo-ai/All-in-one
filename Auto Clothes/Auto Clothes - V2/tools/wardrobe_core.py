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
import sys
import time
import unicodedata
from datetime import datetime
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

# texture พิเศษ: ใช้สกินจริงของผู้เล่นในเกม (Texture.default) แทนไฟล์ png
PLAYER_SKIN = "@player"
PLAYER_SKIN_LABEL = "สกินของผู้เล่นในเกม"
# texture พิเศษ: ตามชุดที่ใส่อยู่ในตู้ (ถ้าไม่ได้ใส่ชุด = สกินผู้เล่น) - ใช้กับโมเดลทรงตัว/หน้าอก
PLAYER_OUTFIT = "@outfit"
PLAYER_OUTFIT_LABEL = "ตามชุดในตู้ + สกินผู้เล่น"
SPECIAL_TEXTURES = (PLAYER_SKIN, PLAYER_OUTFIT)

# (25 ก.ย.) ล็อกชุดให้เฉพาะคน: option["owners"] = ["XxSHARKxXs", ...] (ชื่อ Xbox / gamertag)
#   ไม่มี/ว่าง = ทุกคนเห็น / ในเกมเทียบกับ player.name แบบไม่สนตัวพิมพ์เล็กใหญ่ เว้นวรรค และ #
#   ผู้เล่นที่มี tag OWNER_ADMIN_TAG เห็นทุกชุด (ไว้ให้คนทำแอดออนทดสอบ: /tag @s add wd_admin)
OWNER_ADMIN_TAG = "wd_admin"


def owner_key(name):
    """ชื่อ Xbox -> คีย์ที่ใช้เทียบ (ต้องตรงกับ ownerKey() ในสคริปต์เกม)"""
    return re.sub(r"[\s#]+", "", str(name or "")).lower()


def owners_js(opt):
    """ท่อนต่อท้ายของตัวเลือกใน cosmetics.js: ', owners: ["xxsharkxxs"]' (ไม่ล็อก = ว่าง)"""
    keys = [owner_key(o) for o in clean_owners(opt.get("owners"))]
    return f", owners: {json.dumps(keys)}" if keys else ""


# (25 ก.ย.) โหมดปกติ: โมเดลซ้อนถูกแขวนบนโครงผู้เล่น vanilla ตอน build (แบบเดียวกับโหมด Epic Fight)
#   เดิมใช้ไฟล์โมเดลตรง ๆ -> โมเดลที่มีแค่ bone "head" ลอย ๆ (ไม่มี root>waist>body) ไม่ตามตัวตอนก้ม/ย่อ/ว่ายน้ำ
STD_OVERLAY_FILE = "models/entity/wardrobe_overlays.geo.json"
VANILLA_PROTO = {
    "skeleton": [
        {"name": "root", "pivot": [0, 0, 0]},
        {"name": "waist", "parent": "root", "pivot": [0, 12, 0]},
        {"name": "body", "parent": "waist", "pivot": [0, 24, 0]},
        {"name": "head", "parent": "body", "pivot": [0, 24, 0]},
        {"name": "rightArm", "parent": "body", "pivot": [-5, 22, 0]},
        {"name": "rightItem", "parent": "rightArm", "pivot": [-6, 15, 1]},
        {"name": "leftArm", "parent": "body", "pivot": [5, 22, 0]},
        {"name": "leftItem", "parent": "leftArm", "pivot": [6, 15, 1]},
        {"name": "rightLeg", "parent": "root", "pivot": [-1.9, 12, 0]},
        {"name": "leftLeg", "parent": "root", "pivot": [1.9, 12, 0]},
    ],
    "attach": {"root": "root", "waist": "waist", "body": "body", "head": "head", "hat": "head",
               "rightArm": "rightArm", "leftArm": "leftArm", "rightLeg": "rightLeg", "leftLeg": "leftLeg",
               "rightItem": "rightItem", "leftItem": "leftItem", "cape": "body", "jacket": "body"},
}
# "แทนที่ส่วนของตัว" โหมดปกติ: บิต -> bone ของตัวผู้เล่น vanilla ที่ต้องซ่อน (part_visibility ไม่ลามไปลูก ต้องระบุทุกตัว)
STD_HIDE_BONES = {1: ["head", "hat"], 2: ["body", "jacket"],
                  4: ["rightArm", "leftArm", "rightSleeve", "leftSleeve"],
                  8: ["rightLeg", "leftLeg", "rightPants", "leftPants"]}

# (29 ก.ย.) แขนใหญ่/แขนเล็กของชุดสกินทั้งตัว (โหมดปกติ)
#   เดิมตัวคนใช้ Geometry.default = โมเดลตามสกินของผู้เล่นเอง -> ชุดที่วาดมาแขนเล็กแต่คนใส่สกินแขนใหญ่ (หรือกลับกัน) แขนเพี้ยน
#   โมเดลตัวคน vanilla สองแบบ ชื่อ bone ตรงกันครบ 17 ตัว ต่างแค่ลูกบาศก์แขน 4 / 3 ช่อง -> part_visibility/โมเดลซ้อนใช้ได้เหมือนเดิม
#   ชุดที่ไม่ได้ตั้ง "arms" = ตามสกินผู้เล่น (แบบเดิม) / โหมด Epic Fight ไม่ใช้ (โมเดลตัวของ Epic Fight แขน 3 ช่องตายตัว)
ARMS_GEO = {"classic": "geometry.humanoid.custom", "slim": "geometry.humanoid.customSlim"}
ARMS_ALIAS = {"classic": "wd_arms_classic", "slim": "wd_arms_slim"}
ARMS_LABEL = {"classic": "แขนใหญ่ (Steve 4 ช่อง)", "slim": "แขนเล็ก (Alex 3 ช่อง)"}

# สคริปต์เกมโหมดปกติ (รุ่นมีระบบล็อก) + ตัวบอกว่าไฟล์นั้นเป็นของโปรแกรม (อัปเดตทับได้)
STANDALONE_TEMPLATE_DIR = Path(__file__).resolve().parent / "templates" / "standalone"
TEMPLATE_ADDON_DIR = Path(__file__).resolve().parent.parent / "Clothes"
STANDALONE_MARK = "auto-clothes:template"


def clean_owners(value):
    """list หรือข้อความคั่นด้วย , ; ขึ้นบรรทัด -> list ชื่อ (ตัดช่องว่าง/ชื่อซ้ำ)"""
    if not value:
        return []
    if isinstance(value, str):
        value = re.split(r"[,;\n]+", value)
    out, seen = [], set()
    for v in value:
        v = re.sub(r"§.", "", str(v)).strip()
        k = owner_key(v)
        if k and k not in seen:
            seen.add(k)
            out.append(v)
    return out

VANILLA_DIR = Path(__file__).resolve().parent / "vanilla"
VANILLA_FILES = {
    "entity/player.entity.json": "resource_pack/entity/player.entity.json",
    "render_controllers/player.render_controllers.json":
        "resource_pack/render_controllers/player.render_controllers.json",
}
VANILLA_RAW = "https://raw.githubusercontent.com/Mojang/bedrock-samples/main/"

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
        merged.setdefault("merge_with", [])
        merged.setdefault("host", None)
        merged.setdefault("owned_files", [])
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

    def own(self, rp_file):
        """จดว่าไฟล์นี้ (path ใน RP รวมนามสกุล) เป็นของที่ตู้เสื้อผ้านำเข้ามาเอง - ลบทิ้งได้ถ้าเลิกใช้"""
        files = self.data.setdefault("owned_files", [])
        rp_file = str(rp_file).replace("\\", "/")
        if rp_file not in files:
            files.append(rp_file)

    @property
    def host(self):
        """โหมดแทรกเข้าแอดออนที่มีระบบผู้เล่นเอง (None = โหมดปกติ)"""
        h = self.data.get("host")
        return h if isinstance(h, dict) and h.get("enabled") else None

    @property
    def merge_with(self):
        """แอดออนอื่นที่แก้ player เหมือนกัน - จะถูกรวมเข้าไฟล์ของเราตอน build"""
        return self.data.setdefault("merge_with", [])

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

    def set_category_kind(self, category_id, kind):
        """เปลี่ยนชนิดหมวด (ทำได้เฉพาะหมวดที่ยังว่าง เพราะชุดข้างในต้องมี/ไม่มีโมเดลต่างกัน)"""
        cat = self.category(category_id)
        if cat is None:
            raise KeyError(f"ไม่มีหมวด {category_id}")
        if kind not in (KIND_SKIN, KIND_OVERLAY):
            raise ValueError("ชนิดหมวดไม่ถูกต้อง")
        if cat["kind"] == kind:
            return cat
        if cat["options"]:
            raise ValueError("เปลี่ยนชนิดได้เฉพาะหมวดที่ยังไม่มีชุดข้างใน (ลบชุดออกก่อน หรือสร้างหมวดใหม่)")
        if kind == KIND_SKIN and any(c["kind"] == KIND_SKIN and c["id"] != category_id
                                     for c in self.categories):
            raise ValueError("หมวดแบบ «เปลี่ยนลายทั้งตัว» มีได้หมวดเดียว")
        cat["kind"] = kind
        return cat

    def remove_category(self, category_id):
        idx = self.category_index(category_id)
        if idx < 0:
            return None
        return self.categories.pop(idx)

    # -- แก้ไขชุด ------------------------------------------------------------

    def option_ids(self):
        return {o["id"] for c in self.categories for o in c["options"]}

    def add_option(self, category_id, name, texture, model=None, icon="", option_id=None, owners=None):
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
        owners = clean_owners(owners)
        if owners:
            opt["owners"] = owners
        cat["options"].append(opt)
        return opt

    def set_owners(self, category_id, option_id, owners):
        """ล็อกชุดให้เฉพาะคน (list ว่าง = ปลดล็อก ทุกคนเห็น) คืน list ที่ใช้จริง"""
        cat = self.category(category_id)
        opt = next((o for o in cat["options"] if o["id"] == option_id), None) if cat else None
        if opt is None:
            raise KeyError("ไม่เจอชุดนี้")
        owners = clean_owners(owners)
        if owners:
            opt["owners"] = owners
        else:
            opt.pop("owners", None)
        return owners

    def set_arms(self, category_id, option_id, arms):
        """(29 ก.ย.) แขนของชุดสกินทั้งตัว: "classic" / "slim" / อื่น ๆ = ตามสกินของผู้เล่น (ลบค่าออก)"""
        cat = self.category(category_id)
        opt = next((o for o in cat["options"] if o["id"] == option_id), None) if cat else None
        if opt is None:
            raise KeyError("ไม่เจอชุดนี้")
        if arms in ARMS_GEO:
            opt["arms"] = arms
        else:
            opt.pop("arms", None)
        return opt.get("arms")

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

    def move_option_to(self, category_id, option_id, to_category_id, index=None):
        """(16 ต.ค.) ลากชุดไปวางที่หมวดอื่น / ตำแหน่งอื่น (หน้าเว็บลากวาง)
        index = วางก่อนชุดลำดับนี้ของหมวดปลายทาง (นับตามรายการตอนลาก — ชุดที่ลากยังอยู่) / None = ท้ายหมวด
        ย้ายได้เฉพาะหมวดชนิดเดียวกัน (โมเดล 3D <-> โมเดล 3D) — ชุดสกินทั้งตัวไม่มีโมเดล ไปหมวดโมเดลไม่ได้ และกลับกัน
        คืน (ชุด, หมวดเดิม, หมวดใหม่, ย้ายจริงไหม)"""
        src, dst = self.category(category_id), self.category(to_category_id)
        if src is None or dst is None:
            raise ValueError("ไม่เจอหมวด (หน้าเว็บอาจค้างข้อมูลเก่า — กดรีเฟรช)")
        i = next((k for k, o in enumerate(src["options"]) if o["id"] == option_id), -1)
        if i < 0:
            raise ValueError("ไม่เจอชุดนี้ในหมวดเดิม (หน้าเว็บอาจค้างข้อมูลเก่า — กดรีเฟรช)")
        if src["kind"] != dst["kind"]:
            raise ValueError("ย้ายข้ามชนิดหมวดไม่ได้: หมวดแบบ «เปลี่ยนลายทั้งตัว» กับหมวดแบบ «โมเดล 3D» เก็บชุดคนละแบบ")
        n = len(dst["options"])
        j = n if index is None else max(0, min(n, int(index)))
        if src is dst:
            if j in (i, i + 1):
                return src["options"][i], src, dst, False
            if j > i:
                j -= 1                      # ดึงชุดออกก่อน ตำแหน่งหลังจากนั้นเลื่อนขึ้นหนึ่ง
        opt = src["options"].pop(i)
        dst["options"].insert(j, opt)
        return opt, src, dst, True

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

    def set_attach(self, geometry, part=None, bones=None):
        """(3 ต.ค.) ชิ้นของโมเดลนี้เชื่อมกับส่วนไหนของตัว (companion_mode.PARTS)
        part = ทั้งชิ้น ("" / None / "auto" = อัตโนมัติ) / bones = {ชื่อชิ้น: ส่วน} ทีละชิ้น (None = ไม่แตะของเดิม)"""
        from companion_mode import PART_IDS
        entry = self.models.get(geometry)
        if entry is None:
            raise KeyError(f"ไม่มีโมเดล {geometry} ในทะเบียน")
        if part in PART_IDS:
            entry["attach_part"] = part
        elif not part or part == "auto":
            entry.pop("attach_part", None)
        else:
            raise ValueError(f"ไม่รู้จักส่วน «{part}»")
        if bones is not None:
            clean = {}
            for k, v in dict(bones).items():
                if v in PART_IDS:
                    clean[str(k)] = v
                elif v and v != "auto":
                    raise ValueError(f"ไม่รู้จักส่วน «{v}» (ชิ้น {k})")
            if clean:
                entry["attach_bones"] = clean
            else:
                entry.pop("attach_bones", None)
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
        if texture in SPECIAL_TEXTURES:
            return True
        allowed = self.allowed_textures(geometry)
        return allowed is None or texture in allowed

    def used_textures(self):
        used = {}
        for cat in self.categories:
            for opt in cat["options"]:
                used.setdefault(opt.get("texture", ""), []).append((cat["id"], opt["id"]))
        used.pop("", None)
        for special in SPECIAL_TEXTURES:
            used.pop(special, None)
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


def _file_hash(path):
    import hashlib
    return hashlib.sha1(Path(path).read_bytes()).hexdigest()


def import_model(paths: AddonPaths, src, slug, registry=None):
    """คัดลอกไฟล์โมเดลเข้า RP/models/entity แล้วคืน (rp_path, [geometry ids])

    registry = w.models  ใช้กัน geometry id ซ้ำ:
      - ไฟล์เดียวกันเป๊ะ (hash เท่ากัน) -> ใช้ไฟล์เดิม ไม่ก๊อปซ้ำ
      - คนละไฟล์แต่ id ชนกัน          -> เปลี่ยน id ในสำเนาเป็น <id>_<slug> (เกมไม่ยอมให้ id ซ้ำ)
    """
    src = Path(src)
    ids = read_geometry_ids(src)
    if not ids:
        raise ValueError("ไฟล์นี้ไม่มี geometry identifier - ไม่ใช่ .geo.json ที่ถูกต้อง")
    registry = registry or {}
    existing = registry.get(ids[0])
    if existing and (paths.rp / existing["file"]).exists():
        if _file_hash(paths.rp / existing["file"]) == _file_hash(src):
            return existing["file"], ids            # โมเดลเดิม ใช้ร่วมกัน
    name = f"{slug}.geo.json"
    dst = paths.rp / DIR_MODEL / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    if existing:
        # id ชนกับโมเดลอื่นที่มีอยู่แล้ว -> ตั้ง id ใหม่ในสำเนา
        data = jload(src)
        new_ids = []
        for block in data.get("minecraft:geometry", []):
            old = block.get("description", {}).get("identifier", "")
            if old:
                new = f"{old}_{slug}"
                block["description"]["identifier"] = new
                new_ids.append(new)
        if new_ids:
            jdump(dst, data)
            return f"{DIR_MODEL}/{name}", new_ids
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

    def overlay_controller_name(self, cat):
        """ชื่อ render controller ของหมวดโมเดล - มี wd_ กันชนกับของแอดออนอื่นที่ใช้ชื่อ bunny.head เดิม"""
        return f"controller.render.{self.ns}.wd_{cat['id']}"

    def skin_category(self):
        return next((c for c in self.w.categories if c["kind"] == KIND_SKIN), None)

    def skin_array(self):
        """(รายการ Texture ของสกินทั้งตัว, สูตร index) - ใช้ทั้งตัวคนและ overlay แบบ @outfit"""
        tex_alias = self.texture_aliases()
        cat = self.skin_category()
        if cat is not None and cat["options"]:
            skins = ["Texture.default"] + [f"Texture.{tex_alias[o['texture']]}" for o in cat["options"]]
            return skins, f"Array.skins[{self.decode_expr(cat)}]"
        return ["Texture.default"], "Array.skins[0]"

    def body_geometry(self):
        """(29 ก.ย.) โมเดลตัวคนตามแขนของชุดสกินที่ใส่อยู่ -> (รายการ Geometry, สูตร index) หรือ None
        index เดียวกับ Array.skins (0 = ไม่ใส่ = Geometry.default = โมเดลตามสกินผู้เล่น)
        ไม่มีชุดไหนตั้งแขนไว้ = None -> ใช้ Geometry.default ตรง ๆ แบบเดิม"""
        cat = self.skin_category()
        if cat is None or not any(o.get("arms") in ARMS_GEO for o in cat["options"]):
            return None
        geos = ["Geometry.default"] + [f"Geometry.{ARMS_ALIAS[o['arms']]}" if o.get("arms") in ARMS_GEO
                                       else "Geometry.default" for o in cat["options"]]
        return geos, self.decode_expr(cat)

    def _chest_options(self):
        """(8 ต.ค.) [(หมวด, ชุด)] ที่เป็นอก (chest_armor.is_chest_option) ในหมวดโมเดล 3D"""
        import chest_armor as ca
        out = []
        for cat in self.w.categories:
            if cat["kind"] != KIND_OVERLAY:
                continue
            for opt in cat["options"]:
                geo = opt.get("model")
                if geo and ca.is_chest_option(cat, opt, self.w.models.get(geo) or {}):
                    out.append((cat, opt))
        return out

    def armor_controller_name(self, cat):
        return f"controller.render.{self.ns}.wd_{cat['id']}_armor"

    def armor_categories(self):
        """(8 ต.ค.) หมวดที่มีชุดอกที่ทำเปลือกได้ -> [(หมวด, {เลขชุด 1..})]"""
        ids = getattr(self, "armor_ids", {})
        chest = {(c["id"], o["id"]) for c, o in self._chest_options()}
        out = []
        for cat in self.w.categories:
            if cat["kind"] != KIND_OVERLAY or not cat["options"]:
                continue
            idx = {i for i, o in enumerate(cat["options"], start=1)
                   if (cat["id"], o["id"]) in chest and o.get("model") in ids}
            if idx:
                out.append((cat, idx))
        return out

    def armor_controllers(self):
        """(8 ต.ค.) render controller เปลือกเกราะนูนตามอก (หมวดละตัว) — ชุดที่ไม่ใช่อก = geometry ว่าง"""
        import chest_armor as ca
        geo_alias = self.geometry_aliases()
        out = {}
        covers = getattr(self, "armor_cover_ids", {})
        for cat, idx in self.armor_categories():
            arr = [f"Geometry.{ca.NONE_ALIAS}"] + [
                f"Geometry.{geo_alias[o['model']]}_a" if i in idx else f"Geometry.{ca.NONE_ALIAS}"
                for i, o in enumerate(cat["options"], start=1)]
            # (รอบ 4) เกราะโปร่ง (โซ่) = เปลือกแบบครอบ (ไม่มีก็ใช้แบบพอดี)
            arr_c = [f"Geometry.{ca.NONE_ALIAS}"] + [
                (f"Geometry.{geo_alias[o['model']]}_ac" if o["model"] in covers else f"Geometry.{geo_alias[o['model']]}_a")
                if i in idx else f"Geometry.{ca.NONE_ALIAS}"
                for i, o in enumerate(cat["options"], start=1)]
            d = self.decode_expr(cat)
            out[self.armor_controller_name(cat)] = {
                "arrays": {"geometries": {f"Array.{cat['id']}_armor": arr, f"Array.{cat['id']}_armorc": arr_c}},
                "geometry": f"({ca.see_through_expr()} ? Array.{cat['id']}_armorc[{d}] : Array.{cat['id']}_armor[{d}])",
                "materials": [{"*": ca.material_expr()}],
                "textures": [ca.texture_expr()],
                "color": ca.color_json(),
            }
        return out

    def overlay_controllers(self):
        """render controller ของหมวดโมเดล 3D ทั้งหมด  คืน (dict, skins, skin_index_expr)"""
        tex_alias = self.texture_aliases()
        geo_alias = self.geometry_aliases()
        skins, skin_index = self.skin_array()
        out = {}
        for cat in self.w.categories:
            if cat["kind"] != KIND_OVERLAY or not cat["options"]:
                continue
            cid = cat["id"]
            expr = self.decode_expr(cat)
            tex_arr = ["Texture.default"] + [f"Texture.{tex_alias[o['texture']]}" for o in cat["options"]]
            geo_arr = [f"Geometry.{geo_alias[cat['options'][0]['model']]}"] + [
                f"Geometry.{geo_alias[o['model']]}" for o in cat["options"]]
            arrays = {"textures": {f"Array.{cid}_tex": tex_arr},
                      "geometries": {f"Array.{cid}_geo": geo_arr}}
            outfit_idx = [i for i, o in enumerate(cat["options"], start=1) if o.get("texture") == PLAYER_OUTFIT]
            if outfit_idx:
                # ชิ้นที่ต้องใช้ลายเดียวกับชุดที่ใส่อยู่ -> สลับไปอ่านจาก Array.skins
                arrays["textures"]["Array.skins"] = list(skins)
                cond = " || ".join(f"({expr}) == {i}" for i in outfit_idx)
                tex_expr = f"({cond}) ? {skin_index} : Array.{cid}_tex[{expr}]"
            else:
                tex_expr = f"Array.{cid}_tex[{expr}]"
            out[self.overlay_controller_name(cat)] = {
                "arrays": arrays,
                "geometry": f"Array.{cid}_geo[{expr}]",
                "materials": [{"*": "Material.default"}],
                "textures": [tex_expr],
            }
        return out, skins, skin_index

    # -- ชื่อ alias ในไฟล์ entity --------------------------------------------

    def texture_aliases(self):
        """rp texture path -> ชื่อ alias ที่ใช้ในไฟล์ entity/render controller"""
        alias = {PLAYER_SKIN: "default", PLAYER_OUTFIT: "default"}
        for cat in self.w.categories:
            for i, opt in enumerate(cat["options"], start=1):
                tex = opt.get("texture")
                if tex and tex not in alias:
                    alias[tex] = f"{cat['id']}_{i}"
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
                elif tex in SPECIAL_TEXTURES:
                    if cat["kind"] != KIND_OVERLAY:
                        res.errors.append(
                            f"[{label}] {name}: «{PLAYER_SKIN_LABEL}» ใช้ได้เฉพาะหมวดแบบโมเดล 3D")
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
        # (24 ก.ย. 2026) โหมดแอดออนเดียว: ตู้เสื้อผ้าอยู่ในแพ็ก Epic Fight เอง (เช่น EpicFight-Wardrobe)
        #   ต้องเช็กก่อนทุกโหมด — build แบบแทรก/แบบปกติ จะเขียนทับไฟล์ผู้เล่นของ Epic Fight
        from companion_mode import is_single, build_companion as _build_single
        if is_single(self.paths, self.w.data.get("companion")):
            _build_single(self, res, single=True)
            return res
        if self.w.host:
            from host_mode import build_host
            build_host(self, res)
            return res
        if self.w.data.get("companion"):
            # (19 ก.ย.) แพ็กแยกที่ใช้คู่กับ Epic Fight: ไม่มีไฟล์ผู้เล่น วางไฟล์ตาม path/ชื่อที่ Epic Fight เปิดช่องไว้
            from companion_mode import build_companion
            build_companion(self, res)
            return res
        self._build_bp_entity(res)
        self._build_cosmetics_js(res)
        self._install_scripts(res)
        self._build_overlay_geometries(res)
        if res.errors:
            return res
        self._build_rp_entity(res)
        self._build_render_controllers(res)
        self._build_lang(res)
        return res

    # BP/entities/player.json
    def _build_bp_entity(self, res):
        path = self.paths.bp / "entities/player.json"
        base = VANILLA_DIR / "player.bp.json"
        if base.exists():
            data = jload(base)                 # ฐาน = ของเกมเวอร์ชันที่ดึงมา
        else:
            data = jload(path)                 # ไม่มีฐาน - แก้ทับไฟล์เดิม
        ent = data["minecraft:entity"]
        ent.setdefault("component_groups", {})
        ent.setdefault("events", {})

        for other in self._merge_sources("bp"):
            merge_bp_player(ent, other["data"]["minecraft:entity"], self.ns)
            res.warnings.extend(other["warnings"])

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
            lines.append(f"            {{ id: \"\", name: {j(cat.get('none_name', 'None'))}, value: 0, icon: {j(none_icon)} }},")
            for i, opt in enumerate(cat["options"], start=1):
                oi = opt.get("icon") or none_icon
                lines.append(f"            {{ id: {j(opt.get('id') or str(i))}, name: {j(opt['name'])}, value: {i}, "
                             f"icon: {j(oi)}{owners_js(opt)} }},")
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

    # BP/scripts/wardrobe.js + menu_ui.js (โหมดปกติ)
    def _install_scripts(self, res):
        """(25 ก.ย.) ใส่สคริปต์รุ่นที่มีระบบล็อกเฉพาะคน + จำชุดด้วยไอดี (tools/templates/standalone)

        แอดออนโหมดปกติได้สคริปต์มาจากแม่แบบ Clothes ตอนสร้างโปรเจกต์ build ไม่เคยแตะ
        -> อัปเดตให้เฉพาะไฟล์ที่ "ยังเป็นของโปรแกรม" (ตรงกับแม่แบบ Clothes / มีบรรทัด STANDALONE_MARK)
           ไฟล์ที่ถูกแก้เองไม่ทับ แค่เตือน / ของเดิมสำรองไว้ที่ BP/scripts/_wardrobe_backup/ ก่อนทับ
        """
        locked = any(o.get("owners") for c in self.w.categories for o in c["options"])
        for name in ("wardrobe.js", "menu_ui.js"):
            src = STANDALONE_TEMPLATE_DIR / name
            dst = self.paths.bp / "scripts" / name
            if not src.exists():
                res.warnings.append(f"ไม่มีแม่แบบ tools/templates/standalone/{name}")
                continue
            new = src.read_bytes()
            if dst.exists():
                old = dst.read_bytes()
                if old == new:
                    continue
                stock = TEMPLATE_ADDON_DIR / "BP" / "scripts" / name
                ours = STANDALONE_MARK.encode() in old or (stock.exists() and stock.read_bytes() == old)
                if not ours:
                    res.warnings.append(
                        f"BP/scripts/{name} ถูกแก้เอง — ไม่ทับให้"
                        + (" (ระบบล็อกชุดเฉพาะคนจะไม่ทำงาน: ชุดที่ล็อกไว้ทุกคนจะเห็น)" if locked else ""))
                    continue
                backup = dst.parent / "_wardrobe_backup"
                backup.mkdir(exist_ok=True)
                shutil.copy2(dst, backup / f"{name}.{time.strftime('%Y%m%d_%H%M%S')}")
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(new)
            res.written.append(f"BP/scripts/{name} (รุ่นมีระบบล็อกเฉพาะคน)")

    # RP/models/entity/wardrobe_overlays.geo.json (โหมดปกติ)
    def _build_overlay_geometries(self, res):
        """(25 ก.ย.) แขวนโมเดลซ้อนทุกตัวบนโครงผู้เล่น vanilla (root > waist > body > head …)
        + หาว่าชิ้นไหน "แทนที่ส่วนของตัว" (ครอบหัวมิด = ซ่อนหัวจริง ไม่ให้หัวสกินผู้เล่น/สกินตู้วาดทับกับโมเดล)

        ผลลัพธ์: self.geo_ids  {geometry เดิม: geometry ที่แขวนแล้ว}  (entity ชี้ตัวใหม่)
                 self.opt_hide {(หมวด, ชุด): บิตที่ซ่อน}  (render controller ของตัวผู้เล่นซ่อน bone ให้)
        ตั้ง "hide" ในทะเบียนโมเดลเองได้ (wardrobe.json -> models -> "hide": ["head"] / 0 = ห้ามซ่อน)
        """
        from companion_mode import (HIDE_DEFAULT_BITS, _geometry_blocks, auto_hide_bits, hide_bits,
                                    load_json_tolerant, prune_skeleton, rehang_on_skeleton)
        import chest_armor as ca
        self.geo_ids, self.opt_hide = {}, {}
        self.armor_ids = {}     # (8 ต.ค.) geometry ชุดอก -> geometry เปลือกเกราะนูนตามอก (chest_armor.py)
        self.armor_cover_ids = {}   # (รอบ 4) geometry ชุดอก -> เปลือกแบบครอบ (เกราะโปร่ง เช่นโซ่ — อกจริงยังวาด)
        hung = {}
        sk_names = {b["name"] for b in VANILLA_PROTO["skeleton"]}
        blocks, n = [], 0
        for cat in self.w.categories:
            if cat["kind"] != KIND_OVERLAY:
                continue
            for opt in cat["options"]:
                geo = opt.get("model")
                entry = self.w.models.get(geo) if geo else None
                if not entry:
                    continue
                label = f"[{strip_mc(cat['name'])}] {strip_mc(opt['name'])}"
                try:
                    data = load_json_tolerant(self.paths.rp / entry["file"])
                except Exception as err:
                    res.errors.append(f"{label}: อ่าน RP/{entry['file']} ไม่ได้ ({err})")
                    continue
                blk = next((b for b in _geometry_blocks(data)
                            if b.get("description", {}).get("identifier") == geo), None)
                if blk is None:
                    res.errors.append(f"{label}: ไม่เจอ {geo} ใน RP/{entry['file']}")
                    continue
                raw = opt.get("hide", entry.get("hide"))
                bits = hide_bits(raw, HIDE_DEFAULT_BITS) if raw is not None else auto_hide_bits(blk, HIDE_DEFAULT_BITS)
                self.opt_hide[(cat["id"], opt["id"])] = bits
                if bits:
                    res.warnings.append(f"{label}: ใส่แล้วซ่อน "
                                        + ", ".join(k for k, b in HIDE_DEFAULT_BITS.items() if bits & b)
                                        + " ของตัวจริง" + ("" if raw is not None else " (ตรวจเอง: ครอบมิด)"))
                if geo in self.geo_ids:
                    continue
                n += 1
                new_id = "geometry.wdv_" + slugify(geo.split(".", 1)[-1], f"m{n}")
                try:
                    nb = rehang_on_skeleton(blk, new_id, VANILLA_PROTO, entry.get("attach"),
                                            prefix=f"wdv{n}_", head_bone="head", body_bone="body",
                                            attach_part=entry.get("attach_part"),
                                            attach_bones=entry.get("attach_bones"))
                except AssertionError as err:
                    res.errors.append(str(err))
                    continue
                blocks.append(prune_skeleton(nb, sk_names))
                self.geo_ids[geo] = new_id
                hung[geo] = nb
        # (8 ต.ค.) เกราะนูนตามอก: ชุดที่เป็นอก -> เปลือก (วาดตอนใส่เกราะอกของเกม ลายตามชนิดเกราะ)
        for cat, opt in self._chest_options():
            geo = opt["model"]
            if geo in hung and geo not in self.armor_ids:
                sh = ca.make_shell(hung[geo], self.geo_ids[geo] + "_armor", skeleton_names=sk_names,
                                   scale=ca.armor_scale_of(opt, self.w.models.get(geo)))
                if sh is not None:
                    blocks.append(prune_skeleton(sh, sk_names))
                    self.armor_ids[geo] = sh["description"]["identifier"]
                    cv = ca.make_shell(hung[geo], self.geo_ids[geo] + "_armorc", skeleton_names=sk_names,
                                       cover_pad=ca.COVER_PAD)
                    if cv is not None:
                        blocks.append(prune_skeleton(cv, sk_names))
                        self.armor_cover_ids[geo] = cv["description"]["identifier"]
        if self.armor_ids:
            blocks.append(ca.none_block())
            res.written.append(f"เกราะนูนตามอก: เปลือก {len(self.armor_ids)} แบบ")
        path = self.paths.rp / STD_OVERLAY_FILE
        if not blocks:
            if path.exists():
                path.unlink()
            return
        mesh = any("poly_mesh" in b for blk in blocks for b in blk["bones"])
        jdump(path, {"format_version": "1.16.0" if mesh else "1.12.0", "minecraft:geometry": blocks})
        res.written.append(f"RP/{STD_OVERLAY_FILE} ({len(blocks)} โมเดล แขวนบนโครงผู้เล่น)")

    # RP/entity/player.entity.json
    def _build_rp_entity(self, res):
        path = self.paths.rp / "entity/player.entity.json"
        base = VANILLA_DIR / "player.entity.json"
        data = jload(base) if base.exists() else jload(path)
        desc = data["minecraft:client_entity"]["description"]
        desc.setdefault("textures", {}).setdefault("default", "textures/entity/steve")
        desc["textures"].setdefault("cape", "textures/entity/cape_invisible")
        desc.setdefault("geometry", {}).setdefault("default", "geometry.humanoid.custom")
        desc["geometry"].setdefault("cape", "geometry.cape")
        desc["enable_attachables"] = True

        for other in self._merge_sources("rp"):
            merge_rp_player(desc, other["data"]["minecraft:client_entity"]["description"])
            res.warnings.extend(other["warnings"])

        # texture/geometry ของเรา: ตัดอันเก่าของเรา (alias ขึ้นต้นด้วยชื่อหมวด) แล้วใส่ใหม่
        ours_alias = set(self.texture_aliases().values()) | set(self.geometry_aliases().values())
        textures = {k: v for k, v in desc["textures"].items()
                    if k not in ours_alias or k in ("default", "cape")}
        for tex, alias in self.texture_aliases().items():
            if tex in SPECIAL_TEXTURES:
                continue                      # Texture.default = สกินผู้เล่น มีอยู่แล้ว
            textures[alias] = tex
        desc["textures"] = textures

        import chest_armor as ca
        armor_ids = getattr(self, "armor_ids", {})
        # (8 ต.ค.) alias เกราะนูนตามอก (ลายเกราะ / เปลือก / ว่าง) — ล้างของเก่าทุกครั้ง
        stale = set(ca.texture_aliases()) | {ca.NONE_ALIAS} | {a + "_a" for a in self.geometry_aliases().values()} \
            | {a + "_ac" for a in self.geometry_aliases().values()}
        desc["textures"] = {k: v for k, v in desc["textures"].items() if k not in stale}
        mats = {k: v for k, v in (desc.get("materials") or {}).items() if k != ca.DYE_MAT_ALIAS}
        if armor_ids:
            desc["textures"].update(ca.texture_aliases())
            mats[ca.DYE_MAT_ALIAS] = ca.DYE_MAT          # (รอบ 4) เกราะหนังย้อมสี
        if mats or "materials" in desc:
            desc["materials"] = mats
        geometry = {k: v for k, v in desc["geometry"].items()
                    if (k not in ours_alias or k in ("default", "cape")) and k not in stale}
        geo_ids = getattr(self, "geo_ids", {})
        for geo, alias in self.geometry_aliases().items():
            geometry[alias] = geo_ids.get(geo, geo)          # ตัวที่แขวนบนโครงผู้เล่นแล้ว (ถ้ามี)
            if geo in armor_ids:
                geometry[alias + "_a"] = armor_ids[geo]
                if geo in getattr(self, "armor_cover_ids", {}):
                    geometry[alias + "_ac"] = self.armor_cover_ids[geo]
        if armor_ids:
            geometry[ca.NONE_ALIAS] = ca.NONE_GEO
        # (29 ก.ย.) โมเดลตัวคนแขนใหญ่/แขนเล็ก — ใส่เฉพาะแบบที่มีชุดใช้ (ของเก่าล้างทิ้งทุกครั้ง)
        geometry = {k: v for k, v in geometry.items() if not k.startswith("wd_arms_")}
        body = self.body_geometry()
        for arms, alias in ARMS_ALIAS.items():
            if body and f"Geometry.{alias}" in body[0]:
                geometry[alias] = ARMS_GEO[arms]
        desc["geometry"] = geometry

        # เก็บรายการ render controller ของ vanilla ไว้ทั้งหมด (spectator / map ฯลฯ)
        # ตัดเฉพาะของเราออกแล้วแทรกใหม่ก่อนตัว map
        prefix = f"controller.render.{self.ns}."
        base = [rc for rc in desc.get("render_controllers", [])
                if not (isinstance(rc, dict) and any(k.startswith(prefix) for k in rc))]
        if not base:
            base = [
                {"controller.render.player.first_person": "variable.is_first_person"},
                {"controller.render.player.third_person":
                    "!variable.is_first_person && !variable.map_face_icon"},
                {"controller.render.player.map": "variable.map_face_icon"},
            ]
        ours = []
        hide = {c["id"]: idx for c, idx in self.armor_categories()}   # (8 ต.ค. รอบ 2) ใส่เกราะ = ซ่อนอกจริง (เปลือกเล็กกว่าวาดแทน)
        for cat in self.w.categories:
            if cat["kind"] != KIND_OVERLAY or not cat["options"]:
                continue
            cond = ("!variable.is_first_person && !variable.map_face_icon && "
                    f"!query.is_spectator && {self.decode_expr(cat)} > 0")
            if cat["id"] in hide:
                cond += ca.hide_suffix(self.decode_expr(cat), hide[cat["id"]])
            ours.append({self.overlay_controller_name(cat): cond})
        for cat, _idx in self.armor_categories():          # (8 ต.ค.) เกราะนูนตามอก: ใส่ชุดอก + ใส่เกราะอกของเกม
            cond = ("!variable.is_first_person && !variable.map_face_icon && "
                    f"!query.is_spectator && {self.decode_expr(cat)} > 0 && {ca.worn_expr()}")
            ours.append({self.armor_controller_name(cat): cond})
        insert_at = next((i for i, rc in enumerate(base)
                          if isinstance(rc, dict) and "controller.render.player.map" in rc),
                         len(base))
        desc["render_controllers"] = base[:insert_at] + ours + base[insert_at:]

        jdump(path, data)
        res.written.append("RP/entity/player.entity.json")

    # RP/render_controllers/bunny_player.render_controllers.json
    def _build_render_controllers(self, res):
        skins, index = self.skin_array()
        if len(skins) == 1:
            index = "Texture.default"

        controllers = self._vanilla_player_controllers(index) or {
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
            for key in ("controller.render.player.first_person",
                        "controller.render.player.third_person"):
                controllers[key]["arrays"] = {"textures": {"Array.skins": list(skins)}}
        # (29 ก.ย.) ชุดที่ตั้งแขนไว้: สลับโมเดลตัวคน (ทั้งมุมมองที่ 1 และ 3) ตามชุดที่ใส่อยู่
        body = self.body_geometry()
        if body:
            geos, expr = body
            for key in ("controller.render.player.first_person",
                        "controller.render.player.third_person"):
                rc = controllers[key]
                rc["geometry"] = f"Array.body_geo[{expr}]"
                rc.setdefault("arrays", {})["geometries"] = {"Array.body_geo": list(geos)}

        # (25 ก.ย.) ใส่โมเดลที่ "แทนที่ส่วนของตัว" (เช่นโมเดลหัวทั้งหัว) -> ซ่อนส่วนนั้นของตัวผู้เล่น
        #   ไม่งั้นหัวของสกินผู้เล่น/สกินตู้ กับหัวของโมเดล วาดทับที่เดียวกันแล้วกระพริบ
        #   คีย์ part_visibility ต้องเป็น [A-Za-z0-9_] เท่านั้น (ชื่อ bone ของ vanilla ผ่านหมด)
        hide_conds = {bit: [] for bit in STD_HIDE_BONES}
        opt_hide = getattr(self, "opt_hide", {})
        for cat in self.w.categories:
            if cat["kind"] != KIND_OVERLAY or not cat["options"]:
                continue
            expr = self.decode_expr(cat)
            for bit in STD_HIDE_BONES:
                idx = [i for i, o in enumerate(cat["options"], start=1) if opt_hide.get((cat["id"], o["id"]), 0) & bit]
                if idx:
                    hide_conds[bit].append(" || ".join(f"({expr}) == {i}" for i in idx))
        third = controllers.get("controller.render.player.third_person")
        if third is not None:
            vis = list(third.get("part_visibility", [{"*": True}]))      # สร้างจากของ vanilla ใหม่ทุกครั้ง
            for bit, conds in hide_conds.items():
                if conds:
                    for bone in STD_HIDE_BONES[bit]:
                        vis.append({bone: "!(" + " || ".join(conds) + ")"})
            third["part_visibility"] = vis

        overlay, _skins, _idx = self.overlay_controllers()
        controllers.update(overlay)
        controllers.update(self.armor_controllers())       # (8 ต.ค.) เกราะนูนตามอก

        path = self.paths.rp / "render_controllers/bunny_player.render_controllers.json"
        jdump(path, {"format_version": "1.8.0", "render_controllers": controllers})
        res.written.append("RP/render_controllers/bunny_player.render_controllers.json")

    def _merge_sources(self, kind):
        """โหลด player file ของแอดออนอื่นที่ผู้ใช้เลือกให้รวมด้วย  kind = "rp" | "bp" """
        out = []
        for entry in self.w.merge_with:
            path = Path(entry["path"] if isinstance(entry, dict) else entry)
            if not path.exists():
                out.append({"data": None, "warnings": [f"รวม: ไม่เจอโฟลเดอร์ {path} (ถูกย้าย/ลบ?) - ข้าม"]})
                continue
            info = inspect_player_files(path)
            target = info["rp_entity"] if kind == "rp" else info["bp_player"]
            if not target:
                continue
            try:
                data = jload(target)
            except Exception as err:
                out.append({"data": None, "warnings": [f"รวม {path.name}: อ่าน {target.name} ไม่ได้ ({err})"]})
                continue
            if kind == "rp" and "minecraft:client_entity" not in data:
                continue
            if kind == "bp" and "minecraft:entity" not in data:
                continue
            warnings = []
            if kind == "rp" and info["uses_slots"]:
                warnings.append(f"รวม {path.name}: แอดออนนี้ใช้ช่อง {', '.join(info['uses_slots'])} ด้วย "
                                "- ถ้าตู้เสื้อผ้าใช้ช่องเดียวกัน ค่าอาจตีกัน (ย้ายหมวดไปช่องอื่นได้ที่ปุ่ม ⇄)")
            out.append({"data": data, "warnings": warnings, "path": path})
        keep = [o for o in out if o["data"] is not None]
        dropped = [w for o in out if o["data"] is None for w in o["warnings"]]
        if dropped and keep:
            keep[0]["warnings"] = dropped + keep[0]["warnings"]
        elif dropped:
            keep.append({"data": {"minecraft:client_entity": {"description": {}},
                                  "minecraft:entity": {}}, "warnings": dropped, "path": None})
        return keep

    @staticmethod
    def _vanilla_player_controllers(texture_index):
        """first/third person controller จากไฟล์ vanilla ล่าสุด (ถ้ามี) แล้วสลับ texture เป็นของเรา"""
        path = VANILLA_DIR / "player.render_controllers.json"
        if not path.exists():
            return None
        try:
            data = jload(path)["render_controllers"]
        except Exception:
            return None
        out = {}
        for key in ("controller.render.player.first_person", "controller.render.player.third_person"):
            if key not in data:
                return None
            rc = json.loads(json.dumps(data[key]))
            rc["textures"] = [texture_index]
            out[key] = rc
        return out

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

TRASH_DIR = Path(__file__).resolve().parent.parent / "_trash"


def trash_file(path, addon_dir, stamp=None):
    """ย้ายไฟล์ไปถังขยะของ Auto Clothes แทนการลบทิ้งถาวร

    <Auto Clothes>/_trash/<ชื่อแอดออน>/<วันเวลา>/<path เดิมใน RP>
    ถังขยะอยู่ "นอก" โฟลเดอร์แอดออน จึงไม่ถูกแพ็กเข้าเกม และกู้กลับเองได้ด้วยการลากไฟล์คืน
    """
    path = Path(path)
    stamp = stamp or datetime.now().strftime("%Y%m%d_%H%M%S")
    try:
        rel = path.relative_to(Path(addon_dir))
    except ValueError:
        rel = Path(path.name)
    dst = TRASH_DIR / Path(addon_dir).name / stamp / rel
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists():
            dst.unlink()
        shutil.move(str(path), str(dst))
        return str(dst)
    except Exception:
        try:
            path.unlink()
        except Exception:
            pass
        return None


def forget_missing_owned(w: WardrobeData, paths: AddonPaths):
    """ทิ้งรายการใน owned_files ที่ไฟล์จริงหายไปแล้ว (ลบมือ/ย้ายโฟลเดอร์) - คืนจำนวนที่ทิ้ง"""
    files = w.data.get("owned_files") or []
    alive = [f for f in files if (paths.rp / f).exists()]
    n = len(files) - len(alive)
    if n:
        w.data["owned_files"] = alive
    return n


def prune_unused_assets(paths: AddonPaths, w: WardrobeData, dry_run=True, owned_only=False):
    """หา (และลบ) ไฟล์ texture/icon/model ที่ไม่มีชุดไหนอ้างถึงแล้ว

    owned_only=True  -> แตะเฉพาะไฟล์ที่ "ตู้เสื้อผ้านำเข้ามาเอง" (w.owned_files) เท่านั้น
                        ใช้ตอนลบชุด/ลบหมวด: ลบของที่เราก๊อปเข้ามาให้ แต่ไม่แตะไฟล์ที่มากับแอดออนเดิม
    owned_only=False -> โหมดกวาดบ้าน (ปุ่ม 🧹): กวาดทั้งโฟลเดอร์ textures/entity, textures/ui/bunny,
                        models/entity ด้วย เพราะในโหมดปกติโฟลเดอร์พวกนี้เป็นของตู้ทั้งหมด
    ในโหมดแทรก (host) ห้ามแตะไฟล์ของแอดออนเจ้าบ้านเด็ดขาด -> บังคับ owned_only เสมอ
    """
    keep_tex = (set(w.used_textures()) | set(w.used_icons())) - set(SPECIAL_TEXTURES)
    keep_model_files = {w.models[g]["file"] for g in w.used_models() if g in w.models}
    owned = set(w.data.get("owned_files") or [])

    # (25 ก.ย.) บั๊ก "ลบแล้วไม่หาย": ไฟล์ช่องเสียบที่ build สร้าง/ลบเองทุกครั้ง (textures/wardrobe/*, wardrobe_c*.geo.json)
    #   ไม่ได้อยู่ในรายการ "ชุดใช้อยู่" -> เคยถูกนับเป็นไฟล์ค้างตลอด กด 🧹 แล้วถูกย้ายไปถังขยะ แล้ว build ก็สร้างกลับมา
    #   = เลขค้างไม่เคยลด + ถังขยะบวมทุกครั้งที่ลบชุด -> ไม่นับพวกนี้อีก (build ดูแลเอง)
    from companion_mode import is_single, is_build_output
    # (24 ก.ย.) โหมดแอดออนเดียว = โฟลเดอร์นี้คือแพ็ก Epic Fight (โมเดลตัวคน/อาวุธ/เท็กซ์เจอร์อยู่ใน models/entity
    #   และ textures/entity ด้วย) -> ห้ามกวาดทั้งโฟลเดอร์ แตะได้เฉพาะไฟล์ที่ตู้นำเข้ามาเอง
    single = is_single(paths, w.data.get("companion"))

    candidates = []
    if w.host or owned_only or single:
        candidates = [paths.rp / f for f in owned]
    else:
        for folder in (DIR_TEXTURE, DIR_ICON):
            base = paths.rp / folder
            if base.exists():
                candidates.extend(base.rglob("*.png"))
        base = paths.rp / DIR_MODEL
        if base.exists():
            candidates.extend(base.glob("*.geo.json"))
        candidates.extend(paths.rp / f for f in owned)

    removed = []
    seen = set()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    for f in candidates:
        if not f.exists() or f in seen:
            continue
        seen.add(f)
        rp_path = f.relative_to(paths.rp).as_posix()
        if is_build_output(rp_path):
            continue
        if rp_path.lower().endswith(".png"):
            key = rp_path[:-4]
            if key in keep_tex or key == "textures/ui/bunny/none":
                continue
        elif rp_path.endswith(".json"):
            if rp_path in keep_model_files:
                continue
        else:
            continue
        removed.append(rp_path)
        if not dry_run:
            trash_file(f, paths.root, stamp)     # ย้ายเข้าถังขยะ กู้คืนได้ ไม่ลบถาวร
            if rp_path in owned:
                w.data["owned_files"].remove(rp_path)

    if not dry_run:
        for geo in [g for g in list(w.models) if g not in w.used_models()]:
            w.models.pop(geo, None)
        for tex in [t for t in list(w.textures) if t not in keep_tex]:
            w.textures.pop(tex, None)
        forget_missing_owned(w, paths)
    return removed


# ── ตำแหน่งไฟล์ข้อมูล / workspace ────────────────────────────────────────────

DATA_FILENAME = "wardrobe.json"


def data_path_for(addon_dir):
    """ไฟล์ทะเบียนตู้เสื้อผ้าอยู่ในโฟลเดอร์แอดออนเอง แต่ละแอดออนมีของตัวเอง"""
    return Path(addon_dir) / DATA_FILENAME


def is_addon_dir(path):
    path = Path(path)
    return (path / "BP" / "manifest.json").exists() and (path / "RP" / "manifest.json").exists()


def addon_display_name(path):
    """ชื่อที่โชว์ให้คน: ชื่อโฟลเดอร์ + ชื่อในแมนิเฟสต์ (ถ้ามี)"""
    path = Path(path)
    try:
        name = jload(path / "BP" / "manifest.json").get("header", {}).get("name", "")
    except Exception:
        name = ""
    return f"{path.name}  ({name})" if name and name != path.name else path.name


def scan_addons(roots, max_depth=3):
    """หาโฟลเดอร์แอดออน (มี BP/ และ RP/) ใต้โฟลเดอร์ที่กำหนด"""
    found = []
    seen = set()
    for root in roots:
        root = Path(root)
        if not root.exists():
            continue
        stack = [(root, 0)]
        while stack:
            cur, depth = stack.pop()
            if is_addon_dir(cur):
                key = str(cur.resolve()).lower()
                if key not in seen:
                    seen.add(key)
                    found.append({
                        "path": str(cur.resolve()),
                        "name": addon_display_name(cur),
                        "has_data": data_path_for(cur).exists(),
                        "root": str(root.resolve()),
                    })
                continue
            if depth >= max_depth:
                continue
            try:
                for child in sorted(cur.iterdir()):
                    if child.is_dir() and not child.name.startswith((".", "_", "__")):
                        stack.append((child, depth + 1))
            except Exception:
                pass
    found.sort(key=lambda a: (a["root"].lower(), a["name"].lower()))
    return found


# ── แยกไฟล์ที่วางเข้ามา (ใช้ร่วมกันทั้งโหมดเดสก์ท็อปและเว็บ) ───────────────

IMAGE_EXT = {".png", ".tga", ".jpg", ".jpeg", ".webp", ".bmp"}
ICON_HINTS = ("icon", "ui_", "_ui", "thumb", "preview", "logo")
TEXTURE_HINTS = ("skin", "texture", "_tex", "tex_", "diffuse")


def image_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return (0, 0)


def skin_like(size):
    """รูปทรงแบบสกิน: จัตุรัส หรือกว้างเป็นสองเท่าของสูง และไม่เล็กเกินไป"""
    w, h = size
    return h > 0 and w >= 64 and (abs(w - h) <= 8 or abs(w - h * 2) <= 8)


def looks_like_geo(path):
    try:
        return bool(read_geometry_ids(path))
    except Exception:
        return False


def classify_files(paths, prefer=None, texture_filled=False):
    """แยกว่าไฟล์ไหนเป็น โมเดล / สกิน / ไอคอน

    คืน [(Path, kind), ...]  kind = "model" | "texture" | "icon"
    ตัดสินจากชื่อไฟล์ก่อน ถ้ายังไม่ชัด รูปที่พิกเซลเยอะกว่า = สกิน รูปเล็ก = ไอคอน
    prefer = บังคับว่ารูปที่วางมาคืออะไร (ตอนวางลงบนช่องนั้นตรง ๆ)
    """
    flat = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            flat.extend(sorted(x for x in p.rglob("*") if x.is_file()))
        else:
            flat.append(p)

    out, images = [], []
    for p in flat:
        suffix = p.suffix.lower()
        if suffix == ".json":
            if "geo" in p.name.lower() or looks_like_geo(p):
                out.append((p, "model"))
        elif suffix in IMAGE_EXT:
            images.append(p)

    if not images:
        return out
    if prefer in ("texture", "icon"):
        other = "icon" if prefer == "texture" else "texture"
        out.extend((p, prefer if i == 0 else other) for i, p in enumerate(images[:2]))
        return out

    undecided = []
    for p in images:
        name = p.name.lower()
        if any(k in name for k in ICON_HINTS):
            out.append((p, "icon"))
        elif any(k in name for k in TEXTURE_HINTS):
            out.append((p, "texture"))
        else:
            undecided.append(p)

    taken = {k for _p, k in out}
    if undecided:
        sized = sorted(((image_size(p), p) for p in undecided),
                       key=lambda t: t[0][0] * t[0][1], reverse=True)
        for size, p in sized:
            if "texture" not in taken and (len(sized) > 1 or not texture_filled or skin_like(size)):
                out.append((p, "texture"))
                taken.add("texture")
            elif "icon" not in taken:
                out.append((p, "icon"))
                taken.add("icon")
    return out


# ── คลังไฟล์จากโฟลเดอร์อื่น (อ่านอย่างเดียว) ────────────────────────────────

def scan_assets(root, max_files=6000):
    """หาโมเดล (.geo.json) และรูป (.png) ในโฟลเดอร์ใดก็ได้ - ไม่แตะต้องไฟล์ต้นทาง

    คืน {"models": [{path, name, geometry, addon}], "textures": [{path, name, size, addon, kind}]}
    """
    root = Path(root)
    models, textures = [], []
    if not root.exists():
        return {"models": models, "textures": textures}
    count = 0
    skip_dirs = {"node_modules", ".git", "__pycache__", "_inbox", "_icon_tmp"}
    for p in root.rglob("*"):
        if count > max_files:
            break
        if any(part in skip_dirs for part in p.parts):
            continue
        if not p.is_file():
            continue
        count += 1
        suffix = p.suffix.lower()
        addon = _owning_addon(p, root)
        parts_lower = [x.lower() for x in p.parts]
        if suffix == ".json" and ("geo" in p.name.lower() or "models" in parts_lower):
            try:
                ids = read_geometry_ids(p)
            except Exception:
                ids = []
            if ids:
                models.append({"path": str(p), "name": p.name, "geometry": ids[0],
                               "geometries": ids, "addon": addon})
        elif suffix in (".png", ".tga"):
            if "textures" not in parts_lower and "texture" not in p.name.lower():
                continue
            if "pack_icon" in p.name.lower():
                continue
            size = image_size(p)
            textures.append({"path": str(p), "name": p.name, "size": list(size),
                             "addon": addon, "kind": _texture_kind(p)})
    models.sort(key=lambda m: (m["addon"].lower(), m["name"].lower()))
    textures.sort(key=lambda t: (t["addon"].lower(), t["name"].lower()))
    return {"models": models, "textures": textures}


def _owning_addon(path, root):
    """ชื่อโฟลเดอร์แอดออนที่ไฟล์นี้อยู่ (โฟลเดอร์แรกใต้ root)"""
    try:
        rel = path.relative_to(root)
        return rel.parts[0] if len(rel.parts) > 1 else root.name
    except Exception:
        return root.name


def _texture_kind(path):
    name = path.name.lower()
    parts = [x.lower() for x in path.parts]
    if "ui" in parts or any(k in name for k in ICON_HINTS):
        return "icon"
    if "items" in parts or "item" in parts:
        return "item"
    return "texture"


# ── ส่งออก / ติดตั้ง (ใช้ร่วมกันทั้งสองโหมด) ───────────────────────────────

def export_mcaddon(addon_dir, out_path, lock=None, log=print):
    """อัดแพ็ค BP+RP เป็นไฟล์ .mcaddon ไฟล์เดียว
    (8 ต.ค.) lock=None -> ตามค่าเริ่ม (เปิด) = สุ่ม UUID + ล็อกโค้ด (tools/addon_lock.py แบบ Test Addon Project)
    ทำกับของที่จะเข้า zip เท่านั้น ไฟล์ในโฟลเดอร์แพ็กไม่ถูกแตะ / ปิด: lock=False หรือ MB_NO_LOCK=1"""
    import addon_lock
    addon_dir = Path(addon_dir)
    out_path = Path(out_path)
    # (25 ก.ย.) โหมดคู่/แอดออนเดียว: ไม่แพ็กไฟล์ต้นทางของตู้ (เกมไม่ได้ใช้ — ดู game_launch.wardrobe_source_files)
    from game_launch import wardrobe_source_files
    skip = wardrobe_source_files(addon_dir)
    files = {}
    for pack in ("BP", "RP"):
        base = addon_dir / pack
        for f in sorted(base.rglob("*")):
            if f.is_file():
                rel = f.relative_to(base).as_posix()
                if pack == "RP" and rel in skip:
                    continue
                files[f"{addon_dir.name}_{pack}/{rel}"] = f.read_bytes()
    if addon_lock.lock_enabled() if lock is None else lock:
        files = addon_lock.lock_files(files, log=log)
    return addon_lock.write_mcaddon(files, out_path)


def find_com_mojang():
    """โฟลเดอร์ com.mojang ที่เก็บแพ็ค (development_*_packs)

    เกมตั้งแต่ 1.26 ย้ายมาอยู่ %APPDATA%\\Minecraft Bedrock\\Users\\Shared\\games\\com.mojang
    ของเก่าอยู่ใน LocalState ของแพ็กเกจ UWP
    """
    import os
    roaming = os.environ.get("APPDATA", "")
    local = os.environ.get("LOCALAPPDATA", "")
    candidates = []
    if roaming:
        for name in ("Minecraft Bedrock", "Minecraft Bedrock Preview"):
            candidates.append(Path(roaming) / name / "Users" / "Shared" / "games" / "com.mojang")
    if local:
        for pkg in ("Microsoft.MinecraftUWP_8wekyb3d8bbwe",
                    "Microsoft.MinecraftWindowsBeta_8wekyb3d8bbwe"):
            candidates.append(Path(local) / "Packages" / pkg / "LocalState" / "games" / "com.mojang")
    for p in candidates:
        if (p / "development_resource_packs").exists() or (p / "resource_packs").exists():
            return p
    for p in candidates:
        if p.exists():
            return p
    return None


def find_world_dirs():
    """โฟลเดอร์ minecraftWorlds ทั้งหมด (ที่เก็บแบบใหม่แยกตามผู้ใช้ + แบบเก่า)"""
    import os
    out = []
    roaming = os.environ.get("APPDATA", "")
    local = os.environ.get("LOCALAPPDATA", "")
    if roaming:
        for name in ("Minecraft Bedrock", "Minecraft Bedrock Preview"):
            users = Path(roaming) / name / "Users"
            if users.exists():
                for u in users.iterdir():
                    w = u / "games" / "com.mojang" / "minecraftWorlds"
                    if w.exists():
                        out.append(w)
    if local:
        for pkg in ("Microsoft.MinecraftUWP_8wekyb3d8bbwe",
                    "Microsoft.MinecraftWindowsBeta_8wekyb3d8bbwe"):
            w = Path(local) / "Packages" / pkg / "LocalState" / "games" / "com.mojang" / "minecraftWorlds"
            if w.exists():
                out.append(w)
    return out


def scan_world_packs(limit_worlds=60):
    """แพ็คที่ฝังอยู่ในโลก (ติดตั้งผ่าน .mcaddon เข้าโลก) เรียงโลกที่เล่นล่าสุดก่อน"""
    import time
    worlds = []
    for base in find_world_dirs():
        for d in base.iterdir():
            if d.is_dir() and (d / "level.dat").exists():
                worlds.append(d)
    worlds.sort(key=lambda d: (d / "level.dat").stat().st_mtime, reverse=True)
    packs = []
    for d in worlds[:limit_worlds]:
        try:
            name = (d / "levelname.txt").read_text(encoding="utf-8", errors="ignore").strip() or d.name
        except Exception:
            name = d.name
        stamp = time.strftime("%Y-%m-%d %H:%M", time.localtime((d / "level.dat").stat().st_mtime))
        for sub in ("resource_packs", "behavior_packs"):
            folder = d / sub
            if not folder.exists():
                continue
            for pack in sorted(folder.iterdir()):
                if pack.is_dir() and (pack / "manifest.json").exists():
                    packs.append({"path": pack, "world": name, "world_dir": d, "stamp": stamp, "sub": sub})
    return packs


def install_targets(addon_dir, com_mojang):
    addon_dir = Path(addon_dir)
    return [
        (addon_dir / "BP", Path(com_mojang) / "development_behavior_packs" / f"{addon_dir.name}_BP"),
        (addon_dir / "RP", Path(com_mojang) / "development_resource_packs" / f"{addon_dir.name}_RP"),
    ]


def install_to_game(addon_dir, com_mojang):
    """ก๊อปแพ็คเข้า development packs ของเกม (ทับของเดิมชื่อเดียวกัน)"""
    # (25 ก.ย.) โหมดคู่/แอดออนเดียว: ไม่ก๊อปไฟล์ต้นทางของตู้ (เกมไม่ได้ใช้ — ดู game_launch.wardrobe_source_files)
    from game_launch import wardrobe_source_files, _copy_ignore
    skip = wardrobe_source_files(addon_dir)
    done = []
    for src, dst in install_targets(addon_dir, com_mojang):
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=_copy_ignore(src, skip if src.name == "RP" else set()))
        done.append(str(dst))
    return done


def new_addon_uuids(addon_dir):
    """สุ่ม uuid ใหม่ให้แพ็ค - ใช้ตอนก๊อปแอดออนไปเริ่มโปรเจกต์ใหม่ จะได้ไม่ชนกับของเดิม"""
    import uuid
    addon_dir = Path(addon_dir)
    bp_path, rp_path = addon_dir / "BP/manifest.json", addon_dir / "RP/manifest.json"
    bp, rp = jload(bp_path), jload(rp_path)
    bp_head, rp_head = str(uuid.uuid4()), str(uuid.uuid4())
    bp["header"]["uuid"] = bp_head
    rp["header"]["uuid"] = rp_head
    for m in bp.get("modules", []):
        m["uuid"] = str(uuid.uuid4())
    for m in rp.get("modules", []):
        m["uuid"] = str(uuid.uuid4())
    for dep in bp.get("dependencies", []):
        if "uuid" in dep:
            dep["uuid"] = rp_head
    for dep in rp.get("dependencies", []):
        if "uuid" in dep:
            dep["uuid"] = bp_head
    jdump(bp_path, bp)
    jdump(rp_path, rp)
    return bp_head, rp_head


# ── ไฟล์ฐานจาก vanilla (ให้ตรงกับเวอร์ชันเกมล่าสุด) ───────────────────────

def rebase_player_entity(addon_dir):
    """เอา player.entity.json ของ vanilla มาเขียนทับไฟล์ในแอดออน (build ปกติทำให้อยู่แล้วถ้ามีฐาน)"""
    src = VANILLA_DIR / "player.entity.json"
    if not src.exists():
        raise FileNotFoundError("ไม่มี tools/vanilla/player.entity.json - สั่ง --sync-vanilla ก่อน")
    from companion_mode import is_single
    if is_single(AddonPaths(addon_dir)):
        # (24 ก.ย.) กันพัง: แพ็กนี้คือ Epic Fight ที่มีตู้ในตัว — player.entity.json คือระบบท่าทั้งหมดของ Epic Fight
        raise RuntimeError("แอดออนนี้คือ Epic Fight (โหมดแอดออนเดียว) — ห้ามเอา player.entity.json ของ vanilla มาทับ")
    dst = Path(addon_dir) / "RP" / "entity" / "player.entity.json"
    data = jload(src)
    desc = data["minecraft:client_entity"]["description"]
    desc.setdefault("textures", {}).update({"default": "textures/entity/steve",
                                            "cape": "textures/entity/cape_invisible"})
    desc.setdefault("geometry", {}).update({"default": "geometry.humanoid.custom",
                                            "cape": "geometry.cape"})
    desc["enable_attachables"] = True
    jdump(dst, data)
    return dst


def sync_vanilla(log=print, prefer_game=True):
    """เอาไฟล์ player ของ vanilla มาไว้ที่ tools/vanilla

    ลำดับ: 1) ดึงจากเกมที่ติดตั้งในเครื่อง (ตรงเวอร์ชันที่เล่นจริงแน่นอน)
           2) ถ้าไม่เจอเกม ค่อยดาวน์โหลดจาก Mojang/bedrock-samples (อาจไม่ครบเท่าของจริง)
    """
    if prefer_game:
        try:
            got = sync_vanilla_from_game(log=log)
            if got:
                return got
        except Exception as err:
            log(f"ดึงจากเกมไม่สำเร็จ ({err}) - จะลองดาวน์โหลดแทน")
    return sync_vanilla_from_github(log=log)


def sync_vanilla_from_github(log=print):
    """ดาวน์โหลดไฟล์ vanilla จาก Mojang/bedrock-samples (สำรอง - ไฟล์ในนั้นบางทีไม่ครบเท่าในเกม)"""
    import urllib.request
    VANILLA_DIR.mkdir(parents=True, exist_ok=True)
    version = "?"
    try:
        with urllib.request.urlopen(VANILLA_RAW + "version.json", timeout=30) as r:
            version = json.loads(r.read().decode("utf-8")).get("latest", {}).get("version", "?")
    except Exception as err:
        log(f"อ่านเวอร์ชันไม่ได้ ({err}) - ดาวน์โหลดไฟล์ต่อ")
    for local, remote in VANILLA_FILES.items():
        url = VANILLA_RAW + remote
        with urllib.request.urlopen(url, timeout=60) as r:
            raw = r.read()
        json.loads(raw.decode("utf-8-sig"))          # ต้องเป็น json ที่อ่านได้
        (VANILLA_DIR / Path(local).name).write_bytes(raw)
        log(f"ดาวน์โหลด {Path(local).name} แล้ว")
    (VANILLA_DIR / "VERSION.txt").write_text(
        "vanilla resource pack files from https://github.com/Mojang/bedrock-samples (branch main)\n"
        f"game version: {version}\nrefresh with:  python tools/build.py --sync-vanilla\n",
        encoding="utf-8")
    return version


# ── vanilla จากเกมที่ติดตั้งอยู่ ─────────────────────────────────────────────

def find_game_dirs():
    """โฟลเดอร์ data ของ Minecraft ที่ติดตั้งอยู่ (ตัวเต็ม / Preview) - หาผ่าน PowerShell"""
    import subprocess
    dirs = []
    if not sys.platform.startswith("win"):
        return dirs
    cmd = ("Get-AppxPackage -Name 'Microsoft.Minecraft*' | "
           "ForEach-Object { $_.InstallLocation }")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                             capture_output=True, text=True, timeout=40,
                             creationflags=0x08000000)
        for line in out.stdout.splitlines():
            line = line.strip()
            if line and (Path(line) / "data" / "resource_packs").exists():
                dirs.append(Path(line) / "data")
    except Exception:
        pass
    return dirs


def _version_key(name):
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", name)
    if not m:
        return (0, 0, 0)
    return tuple(int(x or 0) for x in m.groups())


def _vanilla_subpacks(packs_root):
    """โฟลเดอร์ vanilla* เรียงจากใหม่ไปเก่า (vanilla เปล่า ๆ = เก่าสุด)"""
    if not packs_root.exists():
        return []
    subs = [d for d in packs_root.iterdir() if d.is_dir() and d.name.startswith("vanilla")]
    return sorted(subs, key=lambda d: _version_key(d.name), reverse=True)


def extract_json_blobs(data):
    """ดึง JSON object ระดับบนสุดออกจาก __brarchive (ข้างในเป็นข้อความ json ต่อ ๆ กัน)"""
    blobs = []
    i, n = 0, len(data)
    while True:
        i = data.find(b"{", i)
        if i < 0:
            break
        j = i + 1
        while j < n and data[j] in b" \r\n\t":
            j += 1
        if j >= n or data[j] != ord('"'):
            i += 1
            continue
        depth, in_str, esc, k = 0, False, False, i
        while k < n:
            c = data[k]
            if in_str:
                if esc:
                    esc = False
                elif c == 92:
                    esc = True
                elif c == 34:
                    in_str = False
            elif c == 34:
                in_str = True
            elif c == 123:
                depth += 1
            elif c == 125:
                depth -= 1
                if depth == 0:
                    break
            k += 1
        chunk = data[i:k + 1]
        try:
            txt = chunk.decode("utf-8")
            obj = json.loads(re.sub(r"(?m)^\s*//.*$", "", txt))
            blobs.append(obj)
            i = k + 1
        except Exception:
            i += 1
    return blobs


def _read_pack_json(pack_dir, folder, filename, predicate):
    """หาไฟล์ json ในแพ็ค vanilla: ไฟล์ธรรมดา หรือใน __brarchive/<folder>.brarchive"""
    plain = pack_dir / folder / filename
    if plain.exists():
        try:
            obj = jload(plain)
            if predicate(obj):
                return obj
        except Exception:
            pass
    arc = pack_dir / "__brarchive" / f"{folder}.brarchive"
    if arc.exists():
        for obj in extract_json_blobs(arc.read_bytes()):
            if predicate(obj):
                return obj
    return None


def _is_player_entity(obj):
    try:
        return obj["minecraft:client_entity"]["description"]["identifier"] == "minecraft:player"
    except Exception:
        return False


def _is_player_bp(obj):
    try:
        return obj["minecraft:entity"]["description"]["identifier"] == "minecraft:player"
    except Exception:
        return False


def _is_player_rc(obj):
    return "controller.render.player.third_person" in obj.get("render_controllers", {})


def sync_vanilla_from_game(log=print):
    """ดึง player.entity.json / player.json / render controller จากเกมที่ติดตั้งอยู่"""
    games = find_game_dirs()
    if not games:
        log("ไม่เจอ Minecraft ที่ติดตั้งในเครื่อง")
        return None
    game = games[0]
    VANILLA_DIR.mkdir(parents=True, exist_ok=True)
    found = {}
    jobs = [
        ("player.entity.json", game / "resource_packs", "entity", "player.entity.json", _is_player_entity),
        ("player.render_controllers.json", game / "resource_packs", "render_controllers",
         "player.render_controllers.json", _is_player_rc),
        ("player.bp.json", game / "behavior_packs", "entities", "player.json", _is_player_bp),
    ]
    for out_name, root, folder, filename, pred in jobs:
        for sub in _vanilla_subpacks(root):
            obj = _read_pack_json(sub, folder, filename, pred)
            if obj is not None:
                jdump(VANILLA_DIR / out_name, obj)
                found[out_name] = sub.name
                log(f"{out_name}  ←  {sub.name}")
                break
    if "player.entity.json" not in found:
        log("ไม่เจอ player.entity.json ในไฟล์เกม")
        return None
    version = game.parent.name
    m = re.search(r"_(\d+\.\d+\.\d+\.\d+)_", version)
    version = m.group(1) if m else version
    (VANILLA_DIR / "VERSION.txt").write_text(
        "vanilla player files extracted from the installed game\n"
        f"game: {game.parent.name}\n"
        + "".join(f"{k}: {v}\n" for k, v in found.items())
        + "refresh with:  python tools/build.py --sync-vanilla\n",
        encoding="utf-8")
    return version


def vanilla_info():
    """สรุปว่าไฟล์ฐาน vanilla ที่มีอยู่มาจากไหน"""
    info = {"dir": str(VANILLA_DIR), "files": {}, "version": ""}
    for name in ("player.entity.json", "player.render_controllers.json", "player.bp.json"):
        f = VANILLA_DIR / name
        info["files"][name] = f.exists()
    v = VANILLA_DIR / "VERSION.txt"
    if v.exists():
        info["version"] = v.read_text(encoding="utf-8")
    return info


# ── รวมร่างกับแอดออนอื่นที่แก้ player เหมือนกัน ───────────────────────────────

SLOT_QUERIES = {"variant": "query.variant", "mark_variant": "query.mark_variant", "skin_id": "query.skin_id"}


def inspect_player_files(path):
    """ดูว่าโฟลเดอร์แอดออน (หรือแพ็คเดี่ยว) แตะไฟล์ player ตรงไหนบ้าง"""
    path = Path(path)
    rp_candidates = [path / "RP" / "entity" / "player.entity.json", path / "entity" / "player.entity.json"]
    bp_candidates = [path / "BP" / "entities" / "player.json", path / "entities" / "player.json"]
    # แพ็คที่ตั้งชื่อโฟลเดอร์เอง (เช่น xxx_resource_pack)
    for child in (path.iterdir() if path.is_dir() else []):
        if child.is_dir():
            rp_candidates.append(child / "entity" / "player.entity.json")
            bp_candidates.append(child / "entities" / "player.json")
    rp = next((c for c in rp_candidates if c.exists()), None)
    bp = next((c for c in bp_candidates if c.exists()), None)
    uses = []
    if rp:
        try:
            text = rp.read_text(encoding="utf-8-sig", errors="ignore")
            rc_dir = rp.parent.parent / "render_controllers"
            if rc_dir.exists():
                for f in rc_dir.glob("*.json"):
                    text += f.read_text(encoding="utf-8-sig", errors="ignore")
            ac_dir = rp.parent.parent / "animation_controllers"
            if ac_dir.exists():
                for f in ac_dir.glob("*.json"):
                    text += f.read_text(encoding="utf-8-sig", errors="ignore")
            uses = [k for k, q in SLOT_QUERIES.items() if q in text]
        except Exception:
            pass
    return {"path": str(path), "rp_entity": rp, "bp_player": bp, "uses_slots": uses,
            "touches_player": bool(rp or bp)}


def _merge_dict(dst, src):
    for k, v in (src or {}).items():
        dst[k] = v


def merge_rp_player(desc, other):
    """รวม description ของ player.entity.json อีกอัน เข้า desc (ของเขาทับของเรา ยกเว้น default/cape)"""
    for key in ("materials", "textures", "geometry", "animations", "particle_effects",
                "sound_effects", "particle_emitters"):
        if key in other:
            desc.setdefault(key, {})
            for k, v in other[key].items():
                if key in ("textures", "geometry") and k in ("default", "cape"):
                    continue
                desc[key][k] = v
    # format เก่า (1.8.0): animation_controllers เป็น list ของ {alias: controller}
    for item in other.get("animation_controllers", []) or []:
        if isinstance(item, dict):
            for alias, ctrl in item.items():
                desc.setdefault("animations", {})[alias] = ctrl
                animate = desc.setdefault("scripts", {}).setdefault("animate", [])
                if alias not in animate:
                    animate.append(alias)
    sc = desc.setdefault("scripts", {})
    osc = other.get("scripts", {}) or {}
    for key in ("initialize", "pre_animation", "animate"):
        lines = sc.setdefault(key, [])
        for line in osc.get(key, []) or []:
            if line not in lines:
                lines.append(line)
    if osc.get("variables"):
        sc.setdefault("variables", {}).update(osc["variables"])
    for key in ("scale", "should_update_bones_and_effects_offscreen", "should_update_effects_offscreen"):
        if key in osc:
            sc[key] = osc[key]
    # render controllers: ของเขาที่ยังไม่มี ใส่ก่อนตัว map / ถ้าชื่อซ้ำใช้เงื่อนไขของเขา
    rcs = desc.setdefault("render_controllers", [])
    names = {}
    for i, rc in enumerate(rcs):
        if isinstance(rc, dict):
            for k in rc:
                names[k] = i
        else:
            names[rc] = i
    insert_at = names.get("controller.render.player.map", len(rcs))
    for rc in other.get("render_controllers", []) or []:
        entries = rc.items() if isinstance(rc, dict) else [(rc, None)]
        for k, cond in entries:
            new = {k: cond} if cond is not None else k
            if k.startswith("controller.render.player."):
                continue          # ตัวมาตรฐานของเกม (first/third person, map, spectator) ใช้ของ vanilla เสมอ
            if k in names:
                rcs[names[k]] = new
            else:
                rcs.insert(insert_at, new)
                names[k] = insert_at
                insert_at += 1
    if other.get("enable_attachables"):
        desc["enable_attachables"] = True
    return desc


def merge_bp_player(ent, other, ns):
    """รวม player.json (behavior) อีกอันเข้า ent - ของเขาทับ ยกเว้น group/event ของตู้เสื้อผ้า (ns:)

    รวมด้วย: description.animations / scripts.animate (behavior animation controller ที่แอดออน
    ต่อสู้ชอบใช้ตรวจปุ่ม) และ description.properties (entity property)
    """
    for key in ("component_groups", "events"):
        for k, v in (other.get(key, {}) or {}).items():
            if k.startswith(f"{ns}:"):
                continue
            ent.setdefault(key, {})[k] = v
    if other.get("components"):
        ent.setdefault("components", {}).update(other["components"])
    od = other.get("description", {}) or {}
    d = ent.setdefault("description", {})
    if od.get("animations"):
        d.setdefault("animations", {}).update(od["animations"])
    if od.get("properties"):
        d.setdefault("properties", {}).update(od["properties"])
    oanim = (od.get("scripts", {}) or {}).get("animate") or []
    if oanim:
        animate = d.setdefault("scripts", {}).setdefault("animate", [])
        for item in oanim:
            if item not in animate:
                animate.append(item)
    return ent
