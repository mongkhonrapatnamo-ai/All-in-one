"""
items.py — หาโมเดลในโฟลเดอร์โมเดล (Moonveil Bunny) และอ่าน/สร้างไฟล์ตั้งค่าไอเทม (*.item.json)
================================================================
  [1] KINDS          ชนิดไอเทมที่รู้จัก + ค่าเริ่มต้น (ดาเมจ ความทน ฯลฯ)
  [2] ชื่อโฟลเดอร์   hat / chest / pants / boots / weapon/<ชนิดอาวุธ>
  [3] scan_items()   เดินหาไฟล์โมเดล -> รายการไอเทม
  [4] default_config_text()  สร้างไฟล์ <ชื่อ>.item.json พร้อมคอมเมนต์ภาษาไทย
  [5] load_item_config()     อ่านไฟล์ตั้งค่า + ตรวจค่าผิด (ค่าที่ผิดจะใช้ค่าเริ่มต้นแทน ไม่ให้แอดออนพัง)

กติกาการวางไฟล์ (1 โมเดล = 1 ไอเทม):
  Moonveil Bunny/hat/hat.json                 <- โมเดล (Blockbench > Export Bedrock Geometry)
  Moonveil Bunny/hat/hat.png                  <- texture ชื่อเดียวกัน
  Moonveil Bunny/hat/hat.animation.json       <- อนิเมชั่น (ไม่มีก็ได้)
  Moonveil Bunny/hat/hat.icon.png             <- ไอคอนในช่องเก็บของ (ไม่มีก็ได้ เว็บสร้างให้)
  Moonveil Bunny/hat/hat.item.json            <- ตั้งค่าดาเมจ/บัพ (โปรแกรมสร้างให้เอง แก้ใน VS Code)
"""
import json
import os
import re
from pathlib import Path

import chainphys as CP
import chestbounce as CB
import hideparts as HP
import ownerlock as OL
import smoothhead as SH
from common import load_jsonc, log, safe_name, write_text

# ─────────────────────────────────────────────────────────────
# [1] ชนิดไอเทม
#   group  = armor (ใส่ตัว) / weapon (ถือ)
#   bone   = ชิ้นส่วนตัวละครที่ใช้ผูก ถ้าโมเดลไม่ได้บอก
# ─────────────────────────────────────────────────────────────
KINDS = {
    # ---------- ชุดเกราะ ----------
    "helmet": dict(group="armor", label="หมวก", slot="slot.armor.head", enchant="armor_head", protection=3,
                   durability=363, bone="head", layer="helmet_layer_visible",
                   menu="minecraft:itemGroup.name.helmet", icon="helmet"),
    "chestplate": dict(group="armor", label="เสื้อ/เกราะอก", slot="slot.armor.chest", enchant="armor_torso",
                       protection=8, durability=528, bone="body", layer="chest_layer_visible",
                       menu="minecraft:itemGroup.name.chestplate", icon="chest"),
    "leggings": dict(group="armor", label="กางเกง", slot="slot.armor.legs", enchant="armor_legs", protection=6,
                     durability=495, bone="body", layer="leg_layer_visible",
                     menu="minecraft:itemGroup.name.leggings", icon="legs"),
    "boots": dict(group="armor", label="รองเท้า", slot="slot.armor.feet", enchant="armor_feet", protection=3,
                  durability=429, bone="rightLeg", layer="boot_layer_visible",
                  menu="minecraft:itemGroup.name.boots", icon="boots"),
    # ชุดที่ใส่ "ช่องโล่" (มือรอง) — ทำงานเหมือนเกราะทุกอย่าง (ซ่อนหัว/อกเด้ง/ตามสกิน-ชุด/แขนมุม 1/บัพ)
    #   โฟลเดอร์ offhand/ หรือ weapon/shield/ ที่โมเดลเป็นชุดใส่ตัว (มีหัว/ตัว/แขน/ขา) -> ชนิดนี้ให้เอง (8 พ.ย. 2026)
    "offhand": dict(group="armor", label="ชุดช่องโล่", slot="slot.weapon.offhand", enchant="shield", protection=0,
                    durability=336, bone="body", layer="chest_layer_visible", icon="shield"),
    # ---------- อาวุธ ----------
    "sword": dict(group="weapon", label="ดาบ", damage=7, durability=1561, enchant="sword",
                  tags=["minecraft:is_sword"], menu="minecraft:itemGroup.name.sword", icon="weapon"),
    "axe": dict(group="weapon", label="ขวาน", damage=9, durability=1561, enchant="axe",
                tags=["minecraft:is_axe"], menu="minecraft:itemGroup.name.axe", icon="weapon"),
    "pickaxe": dict(group="weapon", label="อีเตอร์", damage=5, durability=1561, enchant="pickaxe",
                    tags=["minecraft:is_pickaxe"], menu="minecraft:itemGroup.name.pickaxe", icon="weapon"),
    "shovel": dict(group="weapon", label="พลั่ว", damage=5, durability=1561, enchant="shovel",
                   tags=["minecraft:is_shovel"], menu="minecraft:itemGroup.name.shovel", icon="weapon"),
    "hoe": dict(group="weapon", label="จอบ", damage=4, durability=1561, enchant="hoe",
                tags=["minecraft:is_hoe"], menu="minecraft:itemGroup.name.hoe", icon="weapon"),
    "mace": dict(group="weapon", label="กระบอง", damage=6, durability=500, enchant="sword", icon="weapon"),
    "bow": dict(group="weapon", label="ธนู", damage=1, durability=384, enchant="bow", shoot=True, icon="weapon"),
    "crossbow": dict(group="weapon", label="หน้าไม้", damage=1, durability=465, enchant="crossbow", shoot=True,
                     charge=True, icon="weapon"),
    "trident": dict(group="weapon", label="ตรีศูล", damage=9, durability=250, enchant="spear", icon="weapon"),
    "spear": dict(group="weapon", label="หอก", damage=6, durability=500, enchant="sword", icon="weapon"),
    "shield": dict(group="weapon", label="โล่", damage=0, durability=336, enchant="shield", offhand=True,
                   block=True, icon="shield"),
    "weapon": dict(group="weapon", label="อาวุธอื่น ๆ", damage=6, durability=1000, enchant="sword", icon="weapon"),
}

# ─────────────────────────────────────────────────────────────
# [2] ชื่อโฟลเดอร์ -> ชนิด (ตัวเล็กตัวใหญ่ไม่สำคัญ)
# ─────────────────────────────────────────────────────────────
TOP_FOLDERS = {
    "hat": "helmet", "hats": "helmet", "helmet": "helmet", "head": "helmet", "cap": "helmet", "mask": "helmet",
    "chest": "chestplate", "chestplate": "chestplate", "armor": "chestplate", "body": "chestplate",
    "shirt": "chestplate", "jacket": "chestplate", "coat": "chestplate",
    "pants": "leggings", "leggings": "leggings", "legs": "leggings", "leg": "leggings", "trousers": "leggings",
    "boots": "boots", "boot": "boots", "shoes": "boots", "shoe": "boots", "feet": "boots",
    "weapon": "sword", "weapons": "sword",
    "offhand": "offhand", "shield_outfit": "offhand",
}
SHIELD_ONLY = {"damage", "offhand", "block", "effects_while_held", "on_hit", "first_person", "third_person"}
BODY_PARTS = {"head", "body", "rightarm", "leftarm", "rightleg", "leftleg", "right_arm", "left_arm", "right_leg",
              "left_leg", "right arm", "left arm", "right leg", "left leg", "torso", "waist"}


def wears_on_body(path):
    """โมเดลนี้เป็น "ของใส่ตัว" ไหม (มีชิ้นอยู่ใน group หัว/ตัว/ขา หรือหลายส่วน) — ใช้แยกโล่ธรรมดากับชุดใส่ช่องโล่"""
    try:
        j = json.loads(Path(path).read_text("utf-8-sig"))
    except (OSError, ValueError):
        return False
    parts = set()
    if str(path).lower().endswith(".bbmodel"):
        groups = {g.get("uuid"): g for g in j.get("groups") or [] if isinstance(g, dict)}

        def walk(nodes, part):
            for n in nodes:
                if isinstance(n, str):
                    if part:
                        parts.add(part)
                    continue
                if not isinstance(n, dict):
                    continue
                name = str(groups.get(n.get("uuid"), n).get("name", "")).strip().lower()
                walk(n.get("children") or [], name if name in BODY_PARTS else part)
        walk(j.get("outliner") or [], None)
    else:
        geos = j.get("minecraft:geometry") or []
        by = {}
        for g in geos[:1]:
            by = {b.get("name"): b for b in g.get("bones") or []}
        for b in by.values():
            if not (b.get("cubes") or b.get("poly_mesh")):
                continue
            cur, k = b, 0
            while cur is not None and k < 64:
                nm = str(cur.get("name", "")).lower()
                if nm in BODY_PARTS:
                    parts.add(nm)
                    break
                cur, k = by.get(cur.get("parent")), k + 1
    norm = {p.replace("_", "").replace(" ", "") for p in parts} - {"waist"}
    # มีชิ้นที่หัว/ตัว/ขา = ใส่บนตัว (เช่น V1: Waist > Head ผมทั้งหัว) · แขนข้างเดียว = โล่/อาวุธถือธรรมดา
    return bool(norm & {"head", "body", "torso", "rightleg", "leftleg"}) or len(norm) >= 2
WEAPON_FOLDERS = {
    "sword": "sword", "swords": "sword", "axe": "axe", "axes": "axe", "pickaxe": "pickaxe", "pickaxes": "pickaxe",
    "shovel": "shovel", "hoe": "hoe", "mace": "mace", "bow": "bow", "bows": "bow", "crossbow": "crossbow",
    "trident": "trident", "tridents": "trident", "spear": "spear", "spears": "spear",
    "shield": "shield", "shields": "shield",
}

# รายชื่อบัพ/ดีบัพทั้งหมดของ Minecraft (ใช้ตรวจชื่อที่พิมพ์ผิด)
EFFECTS = [
    "speed", "slowness", "haste", "mining_fatigue", "strength", "instant_health", "instant_damage", "jump_boost",
    "nausea", "regeneration", "resistance", "fire_resistance", "water_breathing", "invisibility", "blindness",
    "night_vision", "hunger", "weakness", "poison", "wither", "health_boost", "absorption", "saturation",
    "levitation", "fatal_poison", "conduit_power", "slow_falling", "bad_omen", "village_hero", "darkness",
    "wind_charged", "weaving", "oozing", "infested", "trial_omen", "raid_omen",
]
NAME_COLORS = [
    "", "black", "dark_blue", "dark_green", "dark_aqua", "dark_red", "dark_purple", "gold", "gray", "dark_gray",
    "blue", "green", "aqua", "red", "light_purple", "yellow", "white", "minecoin_gold",
]


class Item:
    """ไอเทม 1 ชิ้น = โมเดล 1 ไฟล์"""

    def __init__(self, item_id, kind, type_label, geo, texture, anims, icon, config_path, folder, rel):
        self.id = item_id                # เช่น "hat"
        self.kind = kind                 # เช่น "helmet"
        self.type_label = type_label     # ชื่อโฟลเดอร์อาวุธ เช่น "shield" / "dagger"
        self.geo = geo                   # Path ของไฟล์โมเดล
        self.texture = texture           # Path ของ png หรือ None
        self.anims = anims               # [Path ...]
        self.icon = icon                 # Path หรือ None
        self.config_path = config_path   # Path ของ <ชื่อ>.item.json
        self.folder = folder             # โฟลเดอร์ที่อยู่
        self.rel = rel                   # ที่อยู่แบบย่อ (โชว์ในเว็บ)

    @property
    def info(self):
        return KINDS[self.kind]


# ─────────────────────────────────────────────────────────────
# [3] หาไฟล์โมเดล
# ─────────────────────────────────────────────────────────────
def classify_json(path):
    """ดูเนื้อในไฟล์ว่าเป็น 'geo' (โมเดล) / 'anim' (อนิเมชั่น) / None"""
    name = path.name.lower()
    if name.endswith(".item.json"):
        return None
    try:
        with open(path, "rb") as f:
            head = f.read(4096).decode("utf-8", errors="ignore")
    except OSError:
        return None
    if '"minecraft:geometry"' in head or re.search(r'"geometry\.[^"]*"\s*:', head):
        return "geo"
    if '"animations"' in head:
        return "anim"
    return None


def _stem(path):
    n = path.name
    for suf in (".geo.json", ".animation.json", ".animations.json", ".json"):
        if n.lower().endswith(suf):
            return n[: -len(suf)]
    return path.stem


def scan_items(models):
    """คืน (items, warnings)"""
    items, warnings = [], []
    models = Path(models)
    if not models.is_dir():
        warnings.append(f"ไม่พบโฟลเดอร์โมเดล: {models}")
        return items, warnings

    found = []   # (kind, type_label, folder, [geo files], [anim files], [png files])
    for top in sorted(models.iterdir(), key=lambda p: p.name.lower()):
        if not top.is_dir() or top.name.startswith((".", "_")):
            continue
        if top.name.lower() in ("wardrobe", "ตู้เสื้อผ้า"):     # ตู้เสื้อผ้า -> wardrobe.py ดูแลเอง
            continue
        if top.name.lower() == "chest_model":              # 🍒 ช่องโมเดลอก -> chestfit.py ดูแลเอง (ไม่ใช่ไอเทม)
            continue
        kind_top = TOP_FOLDERS.get(top.name.lower())
        if not kind_top:
            warnings.append(f"ข้ามโฟลเดอร์ '{top.name}' (ไม่รู้จัก) — ชื่อที่ใช้ได้: hat, chest, pants, boots, weapon")
            continue
        for folder, dirs, files in os.walk(top):
            dirs[:] = sorted(d for d in dirs if not d.startswith((".", "_")))
            folder = Path(folder)
            depth = len(folder.relative_to(top).parts)
            if depth > 4:
                dirs[:] = []
                continue
            kind, label = kind_top, top.name.lower()
            if kind_top == "sword" and depth >= 1:        # weapon/<ชนิด>/...
                sub = folder.relative_to(top).parts[0].lower()
                kind = WEAPON_FOLDERS.get(sub, "weapon")
                label = sub
            geos, anims, pngs, bbs = [], [], [], []
            for fn in sorted(files, key=str.lower):
                p = folder / fn
                low = fn.lower()
                if low.endswith(".json"):
                    c = classify_json(p)
                    if c == "geo":
                        geos.append(p)
                    elif c == "anim":
                        anims.append(p)
                elif low.endswith(".png"):
                    pngs.append(p)
                elif low.endswith(".bbmodel"):
                    bbs.append(p)
            # .bbmodel (Blockbench/Figura) ใช้ตรง ๆ ได้ ถ้าไม่มี .json ชื่อเดียวกัน (มี .json = ใช้ .json)
            json_stems = {_stem(g).lower() for g in geos}
            geos += [b for b in bbs if b.stem.lower() not in json_stems]
            if geos:
                found.append((kind, label, folder, geos, anims, pngs))

    used = {}
    for kind_dir, label, folder, geos, anims, pngs in found:
        single = len(geos) == 1
        for g in geos:
            # โฟลเดอร์โล่ + โมเดลเป็นชุดใส่ตัว -> ชุดใส่ช่องโล่ (ทำงานแบบเกราะ ไม่ใช่โล่ถือ)
            kind = "offhand" if kind_dir == "shield" and wears_on_body(g) else kind_dir
            stem = _stem(g)
            low = stem.lower()
            # texture: ชื่อเดียวกัน > ถ้ามีโมเดลเดียวในโฟลเดอร์ ใช้ png รูปเดียวที่มี
            tex_pngs = [p for p in pngs if not p.name.lower().endswith((".icon.png", "_mer.png", ".mer.png"))
                        and p.name.lower() != "icon.png"]                 # _mer.png = รูปเรืองแสง RTX (ไม่ใช่ texture หลัก)
            tex = next((p for p in tex_pngs if p.stem.lower() == low), None)
            if tex is None and single and len(tex_pngs) == 1:
                tex = tex_pngs[0]
            icon = next((p for p in pngs if p.name.lower() == low + ".icon.png"), None)
            if icon is None and single:
                icon = next((p for p in pngs if p.name.lower() == "icon.png"), None)
            my_anims = [a for a in anims if _stem(a).lower() == low]
            if not my_anims and single:
                my_anims = list(anims)
            iid = safe_name(stem)
            if iid in used:
                rel_parts = [safe_name(x) for x in folder.relative_to(models).parts]
                iid = safe_name("_".join(rel_parts + [stem]))
                n = 2
                base = iid
                while iid in used:
                    iid = f"{base}_{n}"
                    n += 1
            used[iid] = True
            rel = str(g.relative_to(models)).replace("\\", "/")
            items.append(Item(iid, kind, label, g, tex, my_anims, icon,
                              g.with_name(stem + ".item.json"), folder, rel))
    return items, warnings


# ─────────────────────────────────────────────────────────────
# [4] ไฟล์ตั้งค่าเริ่มต้น (เขียนเป็นข้อความเพื่อใส่คอมเมนต์ภาษาไทยได้)
# ─────────────────────────────────────────────────────────────
def _schema_ref(config_path):
    schema = Path(__file__).resolve().parent / "schema" / "item.schema.json"
    try:
        return os.path.relpath(schema, config_path.parent).replace("\\", "/")
    except ValueError:                       # คนละไดรฟ์
        return schema.as_uri()


def pretty_name(stem):
    s = re.sub(r"[_\-]+", " ", stem).strip()
    return s[:1].upper() + s[1:] if s else "Item"


def _figura_head(item):
    """squapi.smoothHead / squapi.eye จาก .lua ของ Figura ในโฟลเดอร์เดียวกัน (เช่น Plateen)"""
    try:
        import bbmodel
        return bbmodel.figura_head(item.folder)
    except (ImportError, AttributeError, OSError):
        return {"smooth": None, "look": None}


def default_config_text(item):
    k = item.info
    L = []
    a = L.append
    a(f"// ===== ตั้งค่าไอเทม: {item.rel}  (ชนิด: {k['label']}) =====")
    a("// แก้ไฟล์นี้ใน VS Code แล้วกด Ctrl+S  -> เว็บจะสร้างแอดออนใหม่ให้เองอัตโนมัติ")
    a("// เอาเมาส์ชี้ชื่อช่องเพื่อดูคำอธิบาย / กด Ctrl+Space เพื่อดูตัวเลือกที่ใส่ได้")
    a("// ช่องไหนไม่อยากใช้ ลบทิ้งได้เลย (จะใช้ค่าเริ่มต้นแทน)")
    a("{")
    a(f'  "$schema": "{_schema_ref(item.config_path)}",')
    a(f'  "name": "{pretty_name(item.geo.stem.split(".")[0])}",      // ชื่อไอเทมในเกม')
    a('  "enabled": true,                // false = ไม่เอาไอเทมนี้ใส่แอดออน')
    a(f'  "durability": {k["durability"]},              // ความทน (0 = ไม่มีวันพัง)')
    a('  "repair_items": ["minecraft:diamond"],   // ของที่ใช้ซ่อมในทั่ง ([] = ซ่อมไม่ได้)')
    a('  "enchantable": true,            // ลงเอนชานต์ได้ไหม')
    a('  "glint": false,                 // true = ไอเทมเรืองแสงวิบวับตลอด')
    a('  "glow_alpha": "auto",           // ตา/ลายเรืองแสง: ตรงที่ลดความทึบ (opacity) ในรูปจะเรืองแสง — "auto" = เปิดเองถ้าตาถูกลบด้วยยางลบ ~239')
    a('  "name_color": "",               // สีชื่อ เช่น "gold", "red", "aqua" ("" = ปกติ)')
    if k["group"] == "armor":
        a(f'  "protection": {k["protection"]},               // ค่าป้องกัน (เกราะเพชร: หมวก3 เสื้อ8 กางเกง6 รองเท้า3)')
        a('  "hide_skin_layer": false,       // true = ซ่อนชั้นนอกของสกินตรงที่ใส่')
        a('  // ซ่อนส่วนของตัวผู้เล่นตอนใส่ (ถอดแล้วกลับมาเอง) เช่น ["head"] = หัวจริงหาย เหลือแต่หัวโมเดล')
        a('  //   ใช้ได้: "head" หัว / "body" ตัว / "arms" แขน / "legs" ขา')
        a('  //   "auto" = โมเดลมีลูกบาศก์หัวเต็มหัว -> ซ่อนหัวจริงให้เอง (ไม่งั้นชั้นหมวกของสกินบังหน้าโมเดล)')
        a('  "hide_parts": "auto",')
        a('  // ชิ้นที่ใช้สกินผู้เล่น (ไม่มีรูปใน Blockbench) และชิ้นที่นูนออกนอกเกราะ (เช่นหน้าอกในชุด):')
        a('  //   true = ตอนใส่เกราะ/ชุดอื่นทับ ชิ้นนั้นเปลี่ยนเป็นลายของที่ใส่ทับ (ไม่โผล่ทะลุเกราะ)')
        a('  //   ชุดในแอดออนนี้ที่วาดแบบสกิน (เช่นเสื้อที่ใช้รูปสกิน) โปรแกรมหาให้เอง ใส่แล้วชิ้นนั้นเปลี่ยนเป็นลายชุด')
        a('  "skin_follow_armor": true,')
        a('  "fit_body": true,              // 🧩 หน้าอก mesh ที่ใช้สกินผู้เล่น: ดึงส่วนที่โผล่ทะลุตัวกลับเข้าไป + ใช้ลายข้างหลังมัน (ลายไม่ซ้อน)')
        a('  // 🍒 หน้าอกเด้ง (แบบ Figura squapi.bewb): หา group bewb/boob/breast/bust หรือชิ้นที่นูนหน้าอกให้เอง')
        a('  //   bend = แรงเด้งตอนเดิน/กระโดด/ย่อ · stiff = ความแข็ง · bounce = ความเด้ง · idle = ขยับเบา ๆ ตอนยืน (หายใจ)')
        a('  "chest_bounce": { "enabled": true, "idle": true, "bend": 2, "stiff": 0.025, "bounce": 0.06 },')
        a('  // 🎮 ล็อกเจ้าของ: ใส่ได้เฉพาะชื่อผู้เล่น Xbox ที่ใส่ไว้ คนอื่นใส่แล้วถอดออกเอง (owners ว่าง = ใช้ชื่อจาก ⚙ ตั้งค่าแอดออน)')
        a('  "owner_lock": { "enabled": false, "owners": [] },')
        a('  // 🍒 โมเดลอก (ช่องแยกด้านบนซ้ายของเว็บ): "auto" = ดันชิ้นที่อยู่หน้าอกออกไปอยู่บนผิวอก (ชิ้นที่มีอกของตัวเอง = ไม่ดัน)')
        a('  //   "wrap" = ดันแบบงอตามอกทุกชิ้น / "rigid" = ดันทั้งชิ้นไม่ยืด (โบว์/เข็มกลัด) / "own" = ชิ้นนี้มีอกของตัวเอง (ไม่ดัน + ซ่อนโมเดลอกตอนใส่) / "off" = ไม่ยุ่งกับอก')
        a('  "chest_fit": "auto",')
        a('  // 🧣 ' + 'ส่วนที่ห้อยจากหัวลงมาบนตัว (ผ้าพันคอ/ริบบิ้นยาว/สร้อย ที่อยู่ใน group หัว): "auto" = ชื่อเหมือนของที่คอ (scarf/ribbon/collar/necklace/ผ้า/คอ/สร้อย) ให้ตามตัว ผมยังตามหัว / "body" = ห้อยใต้คอทุกชิ้นตามตัว / "head" = ตามหัวแบบเดิม' + '')
        a('  "neck_follow": "auto",')
        a('  // 🛡 ' + 'ซ่อนเมื่อใส่เกราะ (accessories อยู่ข้างในเกราะ): "auto" = ซ่อนของประดับ ส่วนผม/ผ้าคลุม/ปีก/หาง/หู/เขา ยังเห็น / "hide" = ซ่อนทุกส่วนที่เกราะทับ / "show" = แสดงเสมอ — เกราะอก ทับตัว+แขน · กางเกงเกราะ ทับขา · หมวกเกราะ ทับหัว' + '')
        a('  "hide_under_armor": "auto",')
        a('  // ชุด/เกราะจากแอดออนอื่น: ใส่แล้วชิ้นพวกนั้นเปลี่ยนเป็นลายของมัน — แอดออนนั้นต้องเปิดในโลกด้วย')
        a('  //   เช่น [{"item": "other:shirt", "texture": "textures/other/shirt", "slot": "chest", "layout": "skin"}]')
        a('  //   slot: head/chest/legs/feet · layout: "skin" = วาดแบบสกิน / "armor" = แบบรูปเกราะของเกม (64x32)')
        a('  "skin_follow_items": [],')
        a('  "show_in_hand": false,         // true = ตอนถือในมือก็โชว์โมเดล (ปกติซ่อนไว้ ไม่ให้ลอยบนตัว)')
        a('  "first_person_arms": true,     // 🖐 มุมบุคคลที่ 1 เห็นแขนของโมเดล (ไม่ใช่แขนสกิน) — ต้องมี bone rightArm/leftArm')
        a('  // บัพตอนใส่อยู่ เช่น [{"effect": "speed", "level": 1}]')
        a('  "effects_while_worn": [],')
        a('  // ตอนโดนตีขณะใส่อยู่')
        a('  "when_hurt": {')
        a('    "chance": 100,                // โอกาสเกิด (%)')
        a('    "effects_to_self": [],        // เช่น [{"effect": "regeneration", "level": 1, "seconds": 3}]')
        a('    "effects_to_attacker": [],    // เช่น [{"effect": "poison", "level": 1, "seconds": 3}]')
        a('    "commands": []                // คำสั่ง (รันในนามคนใส่) เช่น ["particle minecraft:heart_particle ~ ~2 ~"]')
        a('  },')
        if True:                                          # หัวสมูท: ทุกช่อง (หมวก/เสื้อ/กางเกง/รองเท้า/ชุดช่องโล่)
            sh = _figura_head(item)["smooth"] or {}           # มี squapi.smoothHead ใน .lua ข้าง ๆ -> เปิดให้ตามค่าในนั้น
            a('  // หัวสมูท: หัว/หมวกค่อย ๆ หันตามมุมมอง (แบบ Figura smoothHead) — ดูในเว็บ ท่า "หันหัว" / "มองตามเมาส์"')
            a('  //   ใช้ได้ทุกช่อง: โมเดลมี bone "head" = หัวของโมเดลหันช้า ๆ / ไม่มี = ทั้งหัวของตัวละครหันช้า ๆ')
            if sh:
                a('  //   (อ่านค่ามาจาก squapi.smoothHead ในไฟล์ .lua ของ Figura ข้าง ๆ แล้ว)')
            a('  "smooth_head": {')
            a(f'    "enabled": {"true" if sh else "false"},')
            a(f'    "strength": {sh.get("strength", 0.6):g},              // หันตามกี่ส่วนของมุมที่มอง (1 = เต็ม, 0.6 = 60%)')
            a(f'    "tilt": {sh.get("tilt", 0.2):g},                  // เอียงคอตอนหันซ้าย-ขวา (0 = ไม่เอียง)')
            a('    "delay": 12                   // ยิ่งมากยิ่งหน่วงนาน (12 = แบบ Figura)')
            a('  },')
            a('  // ผม/หู/หางที่ติดหัว แกว่ง (แบบ Figura swingOnHead) เช่น')
            a('  //   [{"bone": "bone2", "dir": 180, "limits": [-15, 2, -13, 10, -13, 10]}]')
            a('  "swing": [],')
    else:
        a(f'  "damage": {k["damage"]},                   // ดาเมจตอนตี (ดาบเพชร = 7)')
        a(f'  "offhand": {"true" if k.get("offhand") else "false"},              // ถือมือซ้าย (ช่อง offhand) ได้ไหม')
        if k.get("shoot"):
            a('  "shoot": {                      // ยิงลูกธนู')
            a('    "ammo": "minecraft:arrow",')
            a('    "draw_seconds": 1.0           // ง้างนานแค่ไหนถึงแรงสุด (วินาที)')
            a('  },')
        if k.get("block"):
            a('  // กันดาเมจแบบโล่จริง: ย่อตัว (Shift) = ยกโล่ กันการโจมตีที่มาจากด้านหน้า')
            a('  "block": {')
            a('    "enabled": true,')
            a('    "when": "both",              // "sneak" = ย่อตัว / "use" = กดคลิกขวาค้าง (ตอนถือมือหลัก) / "both" = ทั้งสองแบบ')
            a('    "angle": 90,                 // กันได้กว้างกี่องศาจากด้านหน้า (90 = ครึ่งหน้า เหมือนโล่ของเกม)')
            a('    "block_percent": 100,        // กันดาเมจกี่ % (100 = ไม่เจ็บเลย)')
            a('    "durability_cost": 1,        // กันได้ 1 ครั้ง ความทนลดเท่าไหร่')
            a('    "sound": true,               // เสียงโล่ตอนกันได้')
            a('    "push_attacker": true,       // ผลักคนตีถอยไปนิดหน่อย')
            a('    "pose": { "position": [0, 0, 0], "rotation": [-80, 30, 0] }   // ท่ายกโล่ (องศา) ดูในเว็บได้ที่อนิเมชั่น aw_block')
            a('  },')
        a('  // บัพตอนถืออยู่ เช่น [{"effect": "strength", "level": 1}]')
        a('  "effects_while_held": [],')
        a('  // ตอนตีโดนศัตรู')
        a('  "on_hit": {')
        a('    "chance": 100,                // โอกาสเกิด (%)')
        a('    "effects": [],                // ดีบัพใส่ศัตรู เช่น [{"effect": "poison", "level": 2, "seconds": 5}]')
        a('    "set_fire_seconds": 0,        // เผาศัตรูกี่วินาที')
        a('    "heal_attacker": 0,           // ดูดเลือดคืนให้คนตี (2 = 1 หัวใจ)')
        a('    "lightning": false,           // true = ฟ้าผ่าศัตรู')
        a('    "commands": [],               // คำสั่ง (รันในนามคนตี) เช่น ["say โดนแล้ว!"]')
        a('    "commands_on_target": []      // คำสั่ง (รันในนามศัตรู) เช่น ["tp @s ~ ~5 ~"]')
        a('  },')
        a('  // ปรับตำแหน่งตอนมองมุมบุคคลที่ 1 / 3 (หน่วย pixel และองศา)')
        a('  "first_person": { "position": [0, 0, 0], "rotation": [0, 0, 0] },')
        a('  "third_person": { "position": [0, 0, 0], "rotation": [0, 0, 0] },')
    a('  // อนิเมชั่นเล่นตอนไหน: "always" ตลอด / "walking" ตอนเดิน / "idle" ตอนยืน /')
    a('  //   "first_person" / "third_person" / "never" ไม่เล่น / หรือใส่ molang เอง')
    a('  // ผมฟิสิกส์ (โซ่ bone) + ตากระพริบ แบบเทมเพลตใหม่ — ใน Blockbench ตั้งชื่อ group แล้วโปรแกรมใส่โค้ดให้เอง')
    a('  //   ผม: group ราก ชื่อขึ้นต้น hair / physics / cape / tail แล้วซ้อนปล้องผมไว้ข้างใน (part1 > part2 > ...)')
    a('  //   ตา: group ชื่อ blink / eyelid / eye (หนังตาที่เลื่อนลงตอนกระพริบ)  — ไม่มี group ชื่อพวกนี้ = ไม่มีผลอะไร')
    a('  //   version: "v1" = เทมเพลตเดิม (ssr_tk81) / "v2" = สปริงแบบ Dragonnixshop (ผมหลังเหวี่ยงแล้วแกว่งกลับ)')
    a('  "hair_physics": { "enabled": true, "version": "v1", "flare": 30, "wave": 13, "sway": 7 },   // flare=กางตามความเร็วเดิน wave=คลื่นตามปล้อง sway=แกว่งตอนหันตัว')
    a('  "blink": { "enabled": true, "move": [0, -0.8, 0], "every": 3.3, "at": 0.7, "close": 0.2, "open": 0.3 },   // move=หนังตาเลื่อนไปไหน every=ทุกกี่วิ')
    a('  // ตามองตาม (แบบ Figura squapi.eye): group ชื่อ pupil / iris / eyeball / look / eye2 = ตาดำ เลื่อนไปทางที่หันหัว')
    lk = {**SH.DEFAULT_LOOK, **{k: v for k, v in (_figura_head(item)["look"] or {}).items() if k in SH.DEFAULT_LOOK}}
    a(f'  "eye_look": {{ "enabled": true, "left": {lk["left"]:g}, "right": {lk["right"]:g}, "up": {lk["up"]:g}, '
      f'"down": {lk["down"]:g}, "flip": false }},   // เลื่อนได้สุดกี่หน่วย / flip=กลับซ้าย-ขวา')
    a('  "animations": {},')
    a('  // (ขั้นสูง) ใส่ component ของ Minecraft เพิ่มเองได้ตรงนี้ เช่น {"minecraft:cooldown": {...}}')
    a('  "components": {}')
    a("}")
    return "\n".join(L) + "\n"


def ensure_config(item):
    """ถ้ายังไม่มี <ชื่อ>.item.json ให้สร้าง (คืน True ถ้าสร้างใหม่)"""
    if item.config_path.exists():
        return False
    write_text(item.config_path, default_config_text(item))
    log.info("สร้างไฟล์ตั้งค่าใหม่: %s", item.config_path.name)
    return True


# ─────────────────────────────────────────────────────────────
# [4.1] เปลี่ยนชื่อจากหน้าเว็บ
# ─────────────────────────────────────────────────────────────
_NAME_LINE = re.compile(r'^(\s*"name"\s*:\s*)"(?:[^"\\\n]|\\.)*"', re.M)


def set_display_name(item, name):
    """แก้ "name" ในไฟล์ .item.json โดยไม่ลบคอมเมนต์ (ชื่อภาษาไทยได้)"""
    name = str(name).strip()
    if not name or len(name) > 60 or any(ch in name for ch in "\n\r\t"):
        raise ValueError("ชื่อต้องยาว 1-60 ตัวอักษร และอยู่บรรทัดเดียว")
    ensure_config(item)
    text = item.config_path.read_text("utf-8-sig")
    new_value = json.dumps(name, ensure_ascii=False)
    if _NAME_LINE.search(text):
        text = _NAME_LINE.sub(lambda m: m.group(1) + new_value, text, count=1)   # แค่บรรทัดแรก
    else:
        i = text.index("{") + 1
        text = text[:i] + f'\n  "name": {new_value},' + text[i:]
    # ตรวจก่อนเขียนจริง: ต้องอ่านกลับได้และได้ชื่อตรง
    from common import strip_jsonc
    check = json.loads(strip_jsonc(text))
    if check.get("name") != name:
        raise ValueError("แก้ชื่อไม่สำเร็จ (ไฟล์ตั้งค่ามีรูปแบบแปลก) — แก้ใน VS Code แทน")
    write_text(item.config_path, text)
    log.info("เปลี่ยนชื่อไอเทม %s -> %s", item.id, name)


def _set_value(item, key, value):
    """แก้ช่อง key ในไฟล์ .item.json (ค่าเป็น {...} หรือ [...] ที่ไม่ซ้อนกัน) โดยคอมเมนต์ที่อื่นยังอยู่ครบ"""
    ensure_config(item)
    block = f'"{key}": ' + json.dumps(value, ensure_ascii=False)
    pat = re.compile(r'"' + re.escape(key) + r'"\s*:\s*(\{[^{}]*\}|\[[^\[\]]*\]|"[^"\n]*")', re.S)
    text = item.config_path.read_text("utf-8-sig")
    if pat.search(text):
        text = pat.sub(lambda m: block, text, count=1)
    else:
        i = text.index("{") + 1
        text = text[:i] + f"\n  {block}," + text[i:]
    from common import strip_jsonc
    if json.loads(strip_jsonc(text)).get(key) != value:
        raise ValueError("แก้ไม่สำเร็จ (ไฟล์ตั้งค่ามีรูปแบบแปลก) — แก้ใน VS Code แทน")
    write_text(item.config_path, text)
    log.info("ตั้ง %s ของ %s: %s", key, item.id, value)
    return value


def _skip_ws_comments(text, i):
    """ข้ามช่องว่างและคอมเมนต์ (// และ /* */) ตั้งแต่ตำแหน่ง i"""
    n = len(text)
    while i < n:
        if text[i] in " \t\r\n":
            i += 1
        elif text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j + 1
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
        else:
            break
    return i


def _string_end(text, i):
    """text[i] เป็น " -> ตำแหน่งหลังเครื่องหมาย " ปิด"""
    i += 1
    while i < len(text):
        if text[i] == "\\":
            i += 2
        elif text[i] == '"':
            return i + 1
        else:
            i += 1
    return len(text)


def _value_end(text, i):
    """text[i] = เริ่มค่า JSON -> ตำแหน่งสิ้นสุดค่า (รองรับ {..} [..] ซ้อนกัน, ข้อความ, ตัวเลข/true/false/null)"""
    n = len(text)
    if text[i] == '"':
        return _string_end(text, i)
    if text[i] in "{[":
        depth = 0
        while i < n:
            c = text[i]
            if c == '"':
                i = _string_end(text, i)
                continue
            if text.startswith("//", i):
                j = text.find("\n", i)
                i = n if j < 0 else j
                continue
            if text.startswith("/*", i):
                j = text.find("*/", i + 2)
                i = n if j < 0 else j + 2
                continue
            if c in "{[":
                depth += 1
            elif c in "}]":
                depth -= 1
                if depth == 0:
                    return i + 1
            i += 1
        return n
    j = i
    while j < n and text[j] not in ",}\r\n" and not text.startswith("//", j):
        j += 1
    while j > i and text[j - 1] in " \t":
        j -= 1
    return j


def replace_top_key(text, key, value):
    """แก้ค่าของช่อง "key" ระดับบนสุดของไฟล์ JSONC (ไม่ยุ่งช่องชื่อเดียวกันที่ซ้อนอยู่ข้างใน) — ไม่มี = เพิ่มให้
    คอมเมนต์ที่อื่นยังอยู่ครบ"""
    new = json.dumps(value, ensure_ascii=False)
    n, i, depth = len(text), 0, 0
    while i < n:
        c = text[i]
        if c == '"':
            end = _string_end(text, i)
            if depth == 1:
                j = _skip_ws_comments(text, end)
                if j < n and text[j] == ":" and text[i + 1:end - 1] == key:
                    vs = _skip_ws_comments(text, j + 1)
                    return text[:vs] + new + text[_value_end(text, vs):]
            i = end
            continue
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c in "{[":
            depth += 1
        elif c in "}]":
            depth -= 1
        i += 1
    k = text.index("{") + 1
    return text[:k] + f'\n  "{key}": {new},' + text[k:]


SETTABLE = {"skin_follow_armor", "skin_follow_items", "fit_body", "durability", "repair_items", "enchantable", "glint", "name_color", "protection", "hide_skin_layer",
            "show_in_hand", "first_person_arms", "effects_while_worn", "when_hurt", "damage", "offhand", "effects_while_held", "on_hit",
            "block", "hair_physics", "blink", "eye_look", "glow_alpha", "keep_player_cubes", "include_hidden", "keep_hidden",
            "chest_bounce", "owner_lock", "chest_fit", "neck_follow", "hide_under_armor"}


def set_values(item, values):
    """แก้หลายช่องในไฟล์ .item.json จากเว็บ (ติ๊กเปิด/ปิดค่าต่าง ๆ) — ตรวจก่อนเขียน คอมเมนต์ที่อื่นยังอยู่"""
    if not isinstance(values, dict) or not values:
        raise ValueError("ไม่มีค่าที่จะบันทึก")
    ensure_config(item)
    if "owner_lock" in values:                          # 🎮 ชื่อ Xbox: ตัดช่องว่าง/ชื่อซ้ำก่อนเขียน
        values = {**values, "owner_lock": OL.clean(values["owner_lock"])}
    allowed = SETTABLE & set(_defaults(item))
    text = item.config_path.read_text("utf-8-sig")
    for k, v in values.items():
        if k not in allowed:
            raise ValueError(f"ค่า '{k}' ใช้กับไอเทมชนิดนี้ไม่ได้")
        text = replace_top_key(text, k, v)
    from common import strip_jsonc
    check = json.loads(strip_jsonc(text))
    for k, v in values.items():
        if check.get(k) != v:
            raise ValueError("แก้ไม่สำเร็จ (ไฟล์ตั้งค่ามีรูปแบบแปลก) — แก้ใน VS Code แทน")
    write_text(item.config_path, text)
    log.info("ตั้งค่า %s ของ %s", ", ".join(values), item.id)
    return values


def set_smooth_head(item, values):
    """แก้ "smooth_head" ของชุด (ทุกช่อง)"""
    if item.info["group"] != "armor":
        raise ValueError("หัวสมูทใช้ได้กับของที่ใส่ (หมวก/เสื้อ/กางเกง/รองเท้า/ชุดช่องโล่) — อาวุธไม่มีหัว")
    cur, _, _ = load_item_config(item)
    return _set_value(item, "smooth_head", SH.clean_settings({**cur.get("smooth_head", SH.DEFAULT), **(values or {})}))


_BOOL_LINE = r'^(\s*"{key}"\s*:\s*)(true|false|"auto")'


def set_flag(item, key, value):
    """แก้ช่อง true/false ในไฟล์ .item.json (เช่น glow_alpha) — ไม่มีช่องนี้ = เพิ่มให้"""
    if key not in ("glow_alpha",):
        raise ValueError("ตั้งค่านี้จากเว็บไม่ได้")
    ensure_config(item)
    value = bool(value)
    text = item.config_path.read_text("utf-8-sig")
    pat = re.compile(_BOOL_LINE.format(key=re.escape(key)), re.M)
    new = "true" if value else "false"
    if pat.search(text):
        text = pat.sub(lambda m: m.group(1) + new, text, count=1)
    else:
        i = text.index("{") + 1
        text = text[:i] + f'\n  "{key}": {new},' + text[i:]
    from common import strip_jsonc
    if json.loads(strip_jsonc(text)).get(key) is not value:
        raise ValueError("แก้ไม่สำเร็จ (ไฟล์ตั้งค่ามีรูปแบบแปลก) — แก้ใน VS Code แทน")
    write_text(item.config_path, text)
    log.info("ตั้ง %s ของ %s: %s", key, item.id, value)
    return value


def set_hide_parts(item, parts):
    """แก้ "hide_parts" ของชุดเกราะ (หมวก/เสื้อ/กางเกง/รองเท้า)"""
    if item.info["group"] != "armor":
        raise ValueError("ซ่อนส่วนของตัวใช้ได้กับของที่ใส่ (หมวก เสื้อ กางเกง รองเท้า)")
    return _set_value(item, "hide_parts", HP.clean(parts))


def item_files(item):
    """ไฟล์ทั้งหมดที่ใช้ชื่อเดียวกับโมเดล (hat.json, hat.png, hat.animation.json, hat.icon.png, hat.item.json)"""
    stem = _stem(item.geo).lower()
    out = []
    for p in item.folder.iterdir():
        if p.is_file() and p.name.lower().startswith(stem + ".") and not p.name.endswith(".tmp"):
            out.append(p)
    return out


def rename_item(item, new_id, all_ids):
    """เปลี่ยนชื่อไฟล์ทั้งชุด -> ID ไอเทมใหม่ (a-z 0-9 _) คืน ID ใหม่"""
    raw = str(new_id).strip()
    nid = raw.lower().replace(" ", "_").replace("-", "_")
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", nid):
        raise ValueError("ID ใช้ได้แค่ a-z 0-9 และ _ (ภาษาไทยใส่ได้ที่ 'ชื่อในเกม' แทน)")
    if nid == item.id:
        raise ValueError("ID เหมือนเดิม")
    if nid in all_ids:
        raise ValueError(f"มีไอเทม ID '{nid}' อยู่แล้ว")
    stem = _stem(item.geo)
    moves = []
    for p in item_files(item):
        rest = p.name[len(stem):]                 # ".json" / ".png" / ".item.json" ...
        target = p.with_name(nid + rest)
        if target.exists():
            raise ValueError(f"มีไฟล์ {target.name} อยู่แล้ว")
        moves.append((p, target))
    for src, dst in moves:
        os.replace(src, dst)
    log.info("เปลี่ยน ID ไอเทม %s -> %s (%d ไฟล์)", item.id, nid, len(moves))
    return nid


# ─────────────────────────────────────────────────────────────
# [5] อ่าน + ตรวจไฟล์ตั้งค่า
# ─────────────────────────────────────────────────────────────
def _defaults(item):
    k = item.info
    d = {
        "name": pretty_name(item.geo.stem.split(".")[0]), "enabled": True, "durability": k["durability"],
        "repair_items": ["minecraft:diamond"], "enchantable": True, "glint": False, "name_color": "",
        "animations": {}, "components": {}, "keep_player_cubes": False, "glow_alpha": "auto",
        "hair_physics": dict(CP.DEFAULT_HAIR), "blink": {**CP.DEFAULT_BLINK, "move": list(CP.DEFAULT_BLINK["move"])},
        "eye_look": dict(SH.DEFAULT_LOOK), "include_hidden": False, "keep_hidden": [],
    }
    if k["group"] == "armor":
        d.update(protection=k["protection"], hide_skin_layer=False, show_in_hand=False, first_person_arms=True, effects_while_worn=[],
                 hide_parts="auto", skin_follow_armor=True, skin_follow_items=[], fit_body=True,
                 chest_bounce=dict(CB.DEFAULT), owner_lock={"enabled": False, "owners": []}, chest_fit="auto", neck_follow="auto", hide_under_armor="auto",
                 when_hurt={"chance": 100, "effects_to_self": [], "effects_to_attacker": [], "commands": []})
        d.update(smooth_head=dict(SH.DEFAULT), swing=[])   # หัวสมูท: ทุกช่องที่ใส่ได้
    else:
        d.update(damage=k["damage"], offhand=bool(k.get("offhand")), effects_while_held=[],
                 on_hit={"chance": 100, "effects": [], "set_fire_seconds": 0, "heal_attacker": 0,
                         "lightning": False, "commands": [], "commands_on_target": []},
                 first_person={"position": [0, 0, 0], "rotation": [0, 0, 0]},
                 third_person={"position": [0, 0, 0], "rotation": [0, 0, 0]})
        if k.get("shoot"):
            d["shoot"] = {"ammo": "minecraft:arrow", "draw_seconds": 1.0}
        d["block"] = {"enabled": bool(k.get("block")), "when": "both", "angle": 90, "block_percent": 100,
                      "durability_cost": 1, "sound": True, "push_attacker": True,
                      "pose": {"position": [0, 0, 0], "rotation": [-80, 30, 0]}}
    return d


def _num(v, default, lo=None, hi=None, integer=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    if lo is not None and v < lo:
        return None
    if hi is not None and v > hi:
        return None
    return int(round(v)) if integer else float(v)


FOLLOW_SLOTS = {"head": "slot.armor.head", "chest": "slot.armor.chest", "legs": "slot.armor.legs", "feet": "slot.armor.feet"}


def _follow_items(lst, warn):
    """skin_follow_items: [{"item": "ns:id", "texture": "textures/...", "slot": "chest", "layout": "skin"}]
    -> [{"item","slot","tex","groups","layout"}]  layout: "skin" = วาดแบบสกิน 64x64 / "armor" = แบบรูปเกราะของเกม 64x32"""
    import armorfollow as AF
    out = []
    if lst in (None, []):
        return out
    if not isinstance(lst, list):
        warn("skin_follow_items ต้องเป็นรายการ [...] — ข้ามไป")
        return out
    for i, e in enumerate(lst):
        item = str((e or {}).get("item", "")).strip().lower() if isinstance(e, dict) else ""
        tex = str(e.get("texture", "")).strip().replace("\\", "/") if isinstance(e, dict) else ""
        slot = str(e.get("slot", "chest")).strip().lower() if isinstance(e, dict) else ""
        tex = re.sub(r"\.(png|tga|jpg)$", "", tex, flags=re.I)
        if not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_./-]+", item):
            warn(f"skin_follow_items[{i}].item ต้องเป็น ID เช่น \"other:shirt\" — ข้ามไป")
            continue
        if not re.fullmatch(r"textures/[A-Za-z0-9_./ -]+", tex) or ".." in tex:
            warn(f"skin_follow_items[{i}].texture ต้องเป็นที่อยู่รูปในแอดออนนั้น เช่น \"textures/other/shirt\" — ข้ามไป")
            continue
        if slot not in FOLLOW_SLOTS:
            warn(f"skin_follow_items[{i}].slot ต้องเป็น head / chest / legs / feet — ใช้ chest")
            slot = "chest"
        layout = str(e.get("layout", "skin")).strip().lower()
        if layout not in ("skin", "armor"):
            warn(f"skin_follow_items[{i}].layout ต้องเป็น \"skin\" (วาดแบบสกิน) หรือ \"armor\" (แบบรูปเกราะ 64x32) — ใช้ skin")
            layout = "skin"
        full = FOLLOW_SLOTS[slot]
        if layout == "armor" and slot == "feet":
            warn(f"skin_follow_items[{i}]: รองเท้าแบบรูปเกราะไม่ทับชิ้นไหน (ขาใช้ช่องกางเกง) — ข้ามไป")
            continue
        out.append({"item": item, "slot": full, "tex": tex, "groups": AF.SLOT_GROUPS[full], "layout": layout})
    return out


def _effects(lst, where, warn, with_time):
    """[{"effect","level","seconds"}] -> [{"effect","amplifier","ticks"}]"""
    out = []
    if not isinstance(lst, list):
        warn(f"{where} ต้องเป็นรายการ [...] — ข้ามไป")
        return out
    for i, e in enumerate(lst):
        if isinstance(e, str):
            e = {"effect": e}
        if not isinstance(e, dict) or not isinstance(e.get("effect"), str):
            warn(f"{where} ลำดับที่ {i + 1}: ต้องเป็น {{\"effect\": \"ชื่อ\", \"level\": 1}} — ข้ามไป")
            continue
        name = e["effect"].strip().lower().replace("minecraft:", "").replace(" ", "_")
        if name not in EFFECTS:
            warn(f"{where}: ไม่รู้จักบัพ '{e['effect']}' (พิมพ์ผิดหรือเปล่า?) — ข้ามไป")
            continue
        lvl = _num(e.get("level", 1), 1, 1, 255, True)
        if lvl is None:
            warn(f"{where} '{name}': level ต้องเป็นเลข 1-255 — ใช้ 1")
            lvl = 1
        item = {"effect": name, "amplifier": lvl - 1}
        if with_time:
            sec = _num(e.get("seconds", 5), 5, 0.05, 100000)
            if sec is None:
                warn(f"{where} '{name}': seconds ต้องเป็นเลขมากกว่า 0 — ใช้ 5")
                sec = 5
            item["ticks"] = max(1, int(round(sec * 20)))
        out.append(item)
    return out


def _commands(lst, where, warn):
    if not isinstance(lst, list):
        warn(f"{where} ต้องเป็นรายการ [\"คำสั่ง\", ...] — ข้ามไป")
        return []
    out = []
    for c in lst:
        if isinstance(c, str) and c.strip():
            out.append(c.strip().lstrip("/"))
        else:
            warn(f"{where}: มีคำสั่งที่ไม่ใช่ข้อความ — ข้ามไป")
    return out


def _vec3(v):
    if isinstance(v, list) and len(v) == 3 and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                                                   for x in v):
        return [float(x) for x in v]
    return None


def load_item_config(item):
    """คืน (cfg ที่ตรวจแล้ว, [ข้อความเตือน], error หรือ None)"""
    warns = []
    warn = warns.append
    d = _defaults(item)
    raw = {}
    if item.config_path.exists():
        try:
            raw = load_jsonc(item.config_path)
        except ValueError as e:
            return d, warns, f"ไฟล์ตั้งค่าเขียนผิดรูปแบบ: {e}"
        if not isinstance(raw, dict):
            return d, warns, "ไฟล์ตั้งค่าต้องเป็น { ... }"
    cfg = dict(d)
    for key, val in raw.items():
        if key.startswith("$"):
            continue
        if key not in d:
            # ชุดช่องโล่ที่เคยเป็นโล่ (ไฟล์ตั้งค่าเดิมมีช่องของโล่ค้าง) -> ข้ามเงียบ ๆ ไม่ต้องเตือน
            if item.kind == "offhand" and key in SHIELD_ONLY:
                continue
            warn(f"ไม่รู้จักช่อง '{key}' (ไม่ได้ใช้กับไอเทมชนิด {item.info['label']}) — ข้ามไป")
            continue
        cfg[key] = val

    def fix(key, ok, msg):
        if not ok:
            warn(f"'{key}': {msg} — ใช้ค่าเริ่มต้น {d[key]!r}")
            cfg[key] = d[key]

    fix("name", isinstance(cfg["name"], str) and cfg["name"].strip(), "ต้องเป็นข้อความ")
    cfg["name"] = str(cfg["name"]).strip()
    fix("enabled", isinstance(cfg["enabled"], bool), "ต้องเป็น true/false")
    fix("glint", isinstance(cfg["glint"], bool), "ต้องเป็น true/false")
    fix("glow_alpha", isinstance(cfg["glow_alpha"], bool) or cfg["glow_alpha"] == "auto", 'ต้องเป็น true/false/"auto"')
    fix("enchantable", isinstance(cfg["enchantable"], bool), "ต้องเป็น true/false")
    fix("keep_player_cubes", isinstance(cfg["keep_player_cubes"], bool), "ต้องเป็น true/false")
    fix("include_hidden", isinstance(cfg["include_hidden"], bool), "ต้องเป็น true/false")
    kh = cfg["keep_hidden"]
    kh = kh.split(",") if isinstance(kh, str) else kh
    cfg["keep_hidden"] = [str(x).strip()[:40] for x in kh if str(x).strip()][:30] if isinstance(kh, list) else []
    v = _num(cfg["durability"], 0, 0, 1000000, True)
    fix("durability", v is not None, "ต้องเป็นเลข 0 ขึ้นไป")
    if v is not None:
        cfg["durability"] = v
    fix("name_color", cfg["name_color"] in NAME_COLORS, f"ต้องเป็นหนึ่งใน {NAME_COLORS[1:]}")
    if isinstance(cfg["repair_items"], str):
        cfg["repair_items"] = [cfg["repair_items"]]
    fix("repair_items", isinstance(cfg["repair_items"], list) and all(
        isinstance(x, str) and re.fullmatch(r"[a-z0-9_.\-]+:[a-z0-9_.\-/]+", x.strip())
        for x in cfg["repair_items"]), 'ต้องเป็นรายการ ID เช่น ["minecraft:diamond"]')
    fix("animations", isinstance(cfg["animations"], dict), 'ต้องเป็น { "ชื่อ": "always" }')
    fix("components", isinstance(cfg["components"], dict), "ต้องเป็น { ... }")
    for ck in list(cfg["components"]):
        if not (isinstance(ck, str) and ":" in ck):
            warn(f"components: ชื่อ '{ck}' ต้องมี namespace เช่น minecraft:cooldown — ข้ามไป")
            cfg["components"].pop(ck)

    if item.info["group"] == "armor":
        v = _num(cfg["protection"], 0, 0, 1000, True)
        fix("protection", v is not None, "ต้องเป็นเลข 0 ขึ้นไป")
        if v is not None:
            cfg["protection"] = v
        fix("hide_skin_layer", isinstance(cfg["hide_skin_layer"], bool), "ต้องเป็น true/false")
        fix("show_in_hand", isinstance(cfg["show_in_hand"], bool), "ต้องเป็น true/false")
        fix("first_person_arms", isinstance(cfg["first_person_arms"], bool), "ต้องเป็น true/false")
        fix("skin_follow_armor", isinstance(cfg["skin_follow_armor"], bool), "ต้องเป็น true/false")
        fix("fit_body", isinstance(cfg["fit_body"], bool), "ต้องเป็น true/false")
        cfg["chest_bounce"] = CB.clean(cfg.get("chest_bounce", CB.DEFAULT), warns)
        cfg["owner_lock"] = OL.clean(cfg.get("owner_lock", OL.DEFAULT), warns)
        fix("chest_fit", cfg.get("chest_fit") in ("auto", "wrap", "rigid", "own", "off"), 'ต้องเป็น "auto" / "wrap" / "rigid" / "own" / "off"')
        fix("neck_follow", cfg.get("neck_follow") in ("auto", "body", "head"), 'ต้องเป็น "auto" / "body" / "head"')
        fix("hide_under_armor", cfg.get("hide_under_armor") in ("auto", "hide", "show"), 'ต้องเป็น "auto" / "hide" / "show"')
        cfg["skin_follow_items"] = _follow_items(cfg.get("skin_follow_items"), warn)
        cfg["effects_while_worn"] = _effects(cfg["effects_while_worn"], "effects_while_worn", warn, False)
        cfg["hide_parts"] = "auto" if cfg["hide_parts"] == "auto" else HP.clean(cfg["hide_parts"], warns)
        wh = cfg["when_hurt"] if isinstance(cfg["when_hurt"], dict) else {}
        if not isinstance(cfg["when_hurt"], dict):
            warn("'when_hurt' ต้องเป็น { ... } — ข้ามไป")
        ch = _num(wh.get("chance", 100), 100, 0, 100)
        cfg["when_hurt"] = {
            "chance": 100 if ch is None else ch,
            "effects_to_self": _effects(wh.get("effects_to_self", []), "when_hurt.effects_to_self", warn, True),
            "effects_to_attacker": _effects(wh.get("effects_to_attacker", []), "when_hurt.effects_to_attacker",
                                            warn, True),
            "commands": _commands(wh.get("commands", []), "when_hurt.commands", warn),
        }
        if "smooth_head" in d:
            cfg["smooth_head"] = SH.clean_settings(cfg["smooth_head"], warns)
            cfg["swing"] = [{"bone": b, "dir": dd, "limits": lim} for b, dd, lim in SH.clean_swing(cfg["swing"], warns)]
    else:
        v = _num(cfg["damage"], 0, 0, 100000, True)
        fix("damage", v is not None, "ต้องเป็นเลข 0 ขึ้นไป")
        if v is not None:
            cfg["damage"] = v
        fix("offhand", isinstance(cfg["offhand"], bool), "ต้องเป็น true/false")
        cfg["effects_while_held"] = _effects(cfg["effects_while_held"], "effects_while_held", warn, False)
        oh = cfg["on_hit"] if isinstance(cfg["on_hit"], dict) else {}
        if not isinstance(cfg["on_hit"], dict):
            warn("'on_hit' ต้องเป็น { ... } — ข้ามไป")
        ch = _num(oh.get("chance", 100), 100, 0, 100)
        fire = _num(oh.get("set_fire_seconds", 0), 0, 0, 10000)
        heal = _num(oh.get("heal_attacker", 0), 0, 0, 10000)
        cfg["on_hit"] = {
            "chance": 100 if ch is None else ch,
            "effects": _effects(oh.get("effects", []), "on_hit.effects", warn, True),
            "set_fire_seconds": 0 if fire is None else fire,
            "heal_attacker": 0 if heal is None else heal,
            "lightning": oh.get("lightning") is True,
            "commands": _commands(oh.get("commands", []), "on_hit.commands", warn),
            "commands_on_target": _commands(oh.get("commands_on_target", []), "on_hit.commands_on_target", warn),
        }
        for view in ("first_person", "third_person"):
            src = cfg[view] if isinstance(cfg[view], dict) else {}
            pos = _vec3(src.get("position", [0, 0, 0]))
            rot = _vec3(src.get("rotation", [0, 0, 0]))
            if pos is None or rot is None:
                warn(f"'{view}': position/rotation ต้องเป็นเลข 3 ตัว เช่น [0, 0, 0] — ใช้ 0")
            cfg[view] = {"position": pos or [0.0, 0.0, 0.0], "rotation": rot or [0.0, 0.0, 0.0]}
        if "shoot" in d:
            sh = cfg["shoot"] if isinstance(cfg["shoot"], dict) else {}
            ammo = sh.get("ammo", "minecraft:arrow")
            if not (isinstance(ammo, str) and ":" in ammo):
                warn("shoot.ammo ต้องเป็น ID เช่น minecraft:arrow — ใช้ minecraft:arrow")
                ammo = "minecraft:arrow"
            draw = _num(sh.get("draw_seconds", 1.0), 1.0, 0.05, 60)
            if draw is None:
                warn("shoot.draw_seconds ต้องเป็นเลข 0.05-60 — ใช้ 1.0")
                draw = 1.0
            cfg["shoot"] = {"ammo": ammo, "draw_seconds": draw}
        # กันดาเมจแบบโล่
        bd = d["block"]
        src = cfg["block"] if isinstance(cfg["block"], dict) else {}
        if not isinstance(cfg["block"], dict):
            warn("'block' ต้องเป็น { ... } — ใช้ค่าเริ่มต้น")
        blk = dict(bd)
        if isinstance(src.get("enabled", bd["enabled"]), bool):
            blk["enabled"] = src.get("enabled", bd["enabled"])
        else:
            warn("block.enabled ต้องเป็น true/false — ใช้ค่าเริ่มต้น")
        when = src.get("when", "both")
        if when not in ("sneak", "use", "both"):
            warn('block.when ต้องเป็น "sneak" / "use" / "both" — ใช้ "both"')
            when = "both"
        blk["when"] = when
        for key, lo, hi in (("angle", 1, 180), ("block_percent", 0, 100), ("durability_cost", 0, 1000)):
            v = _num(src.get(key, bd[key]), bd[key], lo, hi)
            if v is None:
                warn(f"block.{key} ต้องเป็นเลข {lo}-{hi} — ใช้ {bd[key]}")
                v = bd[key]
            blk[key] = v
        blk["durability_cost"] = int(round(blk["durability_cost"]))
        for key in ("sound", "push_attacker"):
            if isinstance(src.get(key, bd[key]), bool):
                blk[key] = src.get(key, bd[key])
            else:
                warn(f"block.{key} ต้องเป็น true/false — ใช้ค่าเริ่มต้น")
        pose = src.get("pose", bd["pose"]) if isinstance(src.get("pose", bd["pose"]), dict) else {}
        ppos, prot = _vec3(pose.get("position", [0, 0, 0])), _vec3(pose.get("rotation", [-80, 30, 0]))
        if ppos is None or prot is None:
            warn("block.pose: position/rotation ต้องเป็นเลข 3 ตัว — ใช้ค่าเริ่มต้น")
        blk["pose"] = {"position": ppos or [0.0, 0.0, 0.0], "rotation": prot or [-80.0, 30.0, 0.0]}
        cfg["block"] = blk
        if blk["enabled"] and blk["when"] in ("use", "both") and "shoot" in cfg:
            warn("block.when: ธนู/หน้าไม้ใช้คลิกขวายิงอยู่แล้ว -> กันได้เฉพาะตอนย่อตัว")
            blk["when"] = "sneak"

    cfg["hair_physics"] = CP.clean_hair(cfg["hair_physics"], warns)
    cfg["blink"] = CP.clean_blink(cfg["blink"], warns)
    cfg["eye_look"] = SH.clean_look(cfg.get("eye_look"), warns)

    # อนิเมชั่น: ค่าต้องเป็นข้อความ
    anims = {}
    for name, mode in cfg["animations"].items():
        if isinstance(mode, str) and mode.strip():
            anims[str(name)] = mode.strip()
        elif isinstance(mode, bool):
            anims[str(name)] = "always" if mode else "never"
        else:
            warn(f"animations.{name}: ต้องเป็นข้อความ เช่น \"always\" — ใช้ always")
            anims[str(name)] = "always"
    cfg["animations"] = anims
    return cfg, warns, None
