r"""
wardrobe.py — ตู้เสื้อผ้า: ชุดตกแต่ง/สกิน HD ที่ใส่ทับตัวได้ โดยไม่กินช่องเกราะ/มือ (ไม่มีค่าเกราะ)
================================================================
โฟลเดอร์:  venom/wardrobe/<หมวด>/...
    skin\   สกิน HD (ไฟล์ .png ขนาดไหนก็ได้: 64, 128, 256, 512, 1024, 4096 ...) 1 รูป = 1 สกิน
    head\   ของบนหัว: ทรงผม/หู/เขา/หมวกตกแต่ง      (โมเดล .json หรือ .bbmodel + .png)
    body\   ชุดตกแต่งทั้งตัว
    back\   ผ้าคลุม/ปีก/หาง  (ลากโฟลเดอร์ Figura ทั้งโฟลเดอร์มาวางได้เลย)
    extra\  อื่น ๆ
ใส่ได้หมวดละ 1 อย่างพร้อมกัน + ใส่เกราะ/หมวก/โล่ ได้ตามปกติ (คนละระบบกัน)

  [1] หมวด + ค้นหาไฟล์
  [2] ไฟล์ตั้งค่า <ชื่อ>.wardrobe.json (ชื่อ, ตาเรืองแสง, กระพริบตา, ฟิสิกส์, ...)
  [3] analyze()  ทำไฟล์ของแต่ละชุด: โมเดล, รูป (ย่อ HD), รูปหลับตา, รูปตาเรืองแสง, ฟิสิกส์
  [4] build()    รวมเข้า player ของเกม: player.entity.json (RP) + player.json (BP) + เมนูตู้เสื้อผ้า
เลือกชุดในเกม: ใช้ไอเทม "ตู้เสื้อผ้า" หรือพิมพ์ /<namespace>:wardrobe
"""
import copy
import json
import os
import re
from pathlib import Path

import anims as A
import armorfollow as AF
import bbmodel
import autohair as AH                    # (V3) ผมฟิสิกส์อัตโนมัติ (หัวที่ไม่ได้ตั้งชื่อ group ตามเทมเพลต)
import chainphys as CP
import geometry as G
import hideparts as HP
import imaging
import smoothhead as SH
import vanilla
from common import DATA, blank_texture, fallback_icon, load_jsonc, png_size, safe_name, write_text
from items import classify_json, _stem, pretty_name

# ─────────────────────────────────────────────────────────────
# (V3 28 ต.ค.) ล็อกชุดให้เฉพาะคน — แบบ Auto Clothes V2 (wardrobe_core.owner_key / clean_owners)
#   "owners": ["XxSHARKxXs", ...] ชื่อ Xbox (gamertag) / ว่าง = ทุกคนเห็น
#   ในเกมเทียบกับ player.name แบบไม่สนตัวพิมพ์เล็กใหญ่ เว้นวรรค และ # (ownerKey() ใน templates/wardrobe.js ต้องตรงกัน)
#   ผู้เล่นที่มี tag OWNER_ADMIN_TAG เห็นทุกชุด (คนทำแอดออนทดสอบ: /tag @s add wd_admin)
# ─────────────────────────────────────────────────────────────
OWNER_ADMIN_TAG = "wd_admin"


def owner_key(name):
    """ชื่อ Xbox -> คีย์ที่ใช้เทียบ (ต้องตรงกับ ownerKey() ในสคริปต์เกม)"""
    return re.sub(r"[\s#]+", "", str(name or "")).lower()


def clean_owners(value):
    """list หรือข้อความคั่นด้วย , ; ขึ้นบรรทัด -> list ชื่อ (ตัดช่องว่าง/ชื่อซ้ำ/โค้ดสี §)"""
    if not value:
        return []
    if isinstance(value, str):
        value = re.split(r"[,;\n]+", value)
    if not isinstance(value, list):
        return []
    out, seen = [], set()
    for v in value:
        v = re.sub(r"§.", "", str(v)).strip()
        k = owner_key(v)
        if k and k not in seen:
            seen.add(k)
            out.append(v)
    return out


# ─────────────────────────────────────────────────────────────
# [1] หมวด
# ─────────────────────────────────────────────────────────────
CATS = {
    "skin": {"label": "สกิน HD", "bone": None},
    "head": {"label": "หัว / ทรงผม", "bone": "head"},
    "body": {"label": "ชุดตกแต่ง", "bone": "body"},
    "back": {"label": "หลัง (ผ้าคลุม/ปีก)", "bone": "body"},
    "extra": {"label": "อื่น ๆ", "bone": "body"},
}
CAT_ALIASES = {
    "skin": "skin", "skins": "skin", "สกิน": "skin",
    "head": "head", "hair": "head", "หัว": "head", "ผม": "head",
    "body": "body", "outfit": "body", "clothes": "body", "ชุด": "body",
    "back": "back", "cape": "back", "wings": "back", "wing": "back", "cloak": "back", "หลัง": "back",
    "extra": "extra", "other": "extra", "อื่นๆ": "extra",
}
WD_FOLDER = "wardrobe"
PHYS_NAMES = re.compile(r"(cape|cloak|cloth|tail|skirt|scarf|ribbon|hair|ear|wing)", re.I)

# โมเดลตัวผู้เล่น (ใช้แสดงสกินในเว็บ + ชั้นตาเรืองแสง)
_HUMANOID = [
    ("head", [-4, 24, -4], [8, 8, 8], [0, 0], [32, 0]),
    ("body", [-4, 12, -2], [8, 12, 4], [16, 16], [16, 32]),
    ("rightArm", [-8, 12, -2], [4, 12, 4], [40, 16], [40, 32]),
    ("leftArm", [4, 12, -2], [4, 12, 4], [32, 48], [48, 48]),
    ("rightLeg", [-3.9, 0, -2], [4, 12, 4], [0, 16], [0, 32]),
    ("leftLeg", [-0.1, 0, -2], [4, 12, 4], [16, 48], [0, 48]),
]


def humanoid_bones(slim=False, only_head=False, extra_inflate=0.0):
    bones = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "waist", "parent": "root", "pivot": [0, 12, 0]},
             {"name": "body", "parent": "waist", "pivot": [0, 24, 0]}]
    parents = {"head": "body", "rightArm": "body", "leftArm": "body", "rightLeg": "root", "leftLeg": "root"}
    for name, o, s, uv1, uv2 in _HUMANOID:
        if only_head and name != "head":
            continue
        o, s = list(o), list(s)
        if slim and name in ("rightArm", "leftArm"):
            s[0] = 3
            if name == "rightArm":
                o[0] = -7
        cubes = [{"origin": o, "size": s, "uv": uv1}, {"origin": o, "size": s, "uv": uv2, "inflate": 0.25}]
        if name == "head":
            cubes[1]["inflate"] = 0.5
        if extra_inflate:
            for c in cubes:
                c["inflate"] = round(c.get("inflate", 0) + extra_inflate, 4)
        b = {"name": name, "pivot": list(G.STD_BONES[name][1]), "cubes": cubes}
        if name != "body":
            b["parent"] = parents[name]
            bones.append(b)
        else:
            bones[2]["cubes"] = cubes
    return bones


# สกินแบบ "ใส่ทับ" (สกิน HD ที่วาดแค่หัว หรือแค่ชุด): โมเดลตัวผู้เล่นที่พองออกเล็กน้อย ซ้อนบนสกินจริง
#   หัว: ชั้นใน 0.52 (นอกชั้นหมวกของสกินจริง 0.5) ชั้นนอก 0.6 / ตัว-แขน-ขา: ชั้นใน 0.27 (นอกชั้นเสื้อ 0.25) ชั้นนอก 0.33
OVERLAY_INFLATE = {"head": (0.52, 0.6), "other": (0.27, 0.33)}


def overlay_bones(slim=False, parts="all"):
    """parts = "head" (แค่หัว) / "body" (ทุกส่วนยกเว้นหัว) / "all" """
    bones = humanoid_bones(slim)
    for b in bones:
        cubes = b.get("cubes")
        if not cubes:
            continue
        if (parts == "head" and b["name"] != "head") or (parts == "body" and b["name"] == "head"):
            b.pop("cubes")
            continue
        inner, outer = OVERLAY_INFLATE["head" if b["name"] == "head" else "other"]
        cubes[0]["inflate"], cubes[1]["inflate"] = inner, outer
    return bones


# ─────────────────────────────────────────────────────────────
# ค้นหาไฟล์
# ─────────────────────────────────────────────────────────────
class WItem:
    def __init__(self, iid, cat, stem, folder, rel, model, texture, anims, settings, figura, icon):
        self.id, self.cat, self.stem, self.folder, self.rel = iid, cat, stem, folder, rel
        self.model, self.texture, self.anims = model, texture, anims
        self.settings, self.figura, self.icon = settings, figura, icon


def wardrobe_dir(models):
    return Path(models) / WD_FOLDER


def scan(models):
    root = wardrobe_dir(models)
    items, warns = [], []
    if not root.is_dir():
        return items, warns
    used = set()

    def add(cat, stem, folder, model, tex, anims, figura, icon):
        iid = safe_name(f"{cat}_{stem}")
        base, n = iid, 2
        while iid in used:
            iid, n = f"{base}_{n}", n + 1
        used.add(iid)
        rel = str((model or tex).relative_to(root)).replace("\\", "/")
        settings = (model or tex).with_name(stem + ".wardrobe.json") if not figura else folder / "model.wardrobe.json"
        items.append(WItem(iid, cat, stem, folder, rel, model, tex, anims, settings, figura, icon))

    for top in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if not top.is_dir() or top.name.startswith((".", "_")):
            continue
        cat = CAT_ALIASES.get(top.name.lower())
        if not cat:
            warns.append(f"ตู้เสื้อผ้า: ข้ามโฟลเดอร์ '{top.name}' — ใช้ได้: skin, head, body, back, extra")
            continue
        for folder, dirs, files in os.walk(top):
            dirs[:] = sorted(d for d in dirs if not d.startswith((".", "_")))
            folder = Path(folder)
            files = sorted((f for f in files if not f.lower().endswith((".wardrobe.json", ".tmp"))), key=str.lower)
            pngs = [folder / f for f in files if f.lower().endswith(".png")
                    and not f.lower().endswith((".icon.png", ".blink.png"))]   # .blink.png = รูปหลับตาที่ผู้ใช้แก้เอง
            if cat == "skin":
                for p in pngs:
                    icon = p.with_name(p.stem + ".icon.png")
                    add(cat, p.stem, folder, None, p, [], False, icon if icon.exists() else None)
                continue
            figura = (folder / "avatar.json").exists()
            geos = [folder / f for f in files if f.lower().endswith(".json") and classify_json(folder / f) == "geo"]
            bbs = [folder / f for f in files if f.lower().endswith(".bbmodel")]
            animf = [folder / f for f in files if f.lower().endswith(".json") and classify_json(folder / f) == "anim"]
            models = geos + bbs
            tex_pngs = [p for p in pngs if not (figura and p.name.lower() == "avatar.png")]
            for m in models:
                stem = _stem(m) if m.suffix.lower() == ".json" else m.stem
                if figura and len(models) == 1:
                    stem = folder.name
                tex = next((p for p in tex_pngs if p.stem.lower() == (_stem(m) if m.suffix == ".json" else m.stem).lower()), None)
                if tex is None and len(models) == 1 and len(tex_pngs) == 1:
                    tex = tex_pngs[0]
                my_anims = [a for a in animf if _stem(a).lower() == stem.lower()] or (animf if len(models) == 1 else [])
                icon = m.with_name(stem + ".icon.png")
                add(cat, stem, folder, m, tex, my_anims, figura, icon if icon.exists() else None)
    return items, warns


# ─────────────────────────────────────────────────────────────
# [2] ไฟล์ตั้งค่า
# ─────────────────────────────────────────────────────────────
def defaults(item):
    name = bbmodel.figura_name(item.folder) if item.figura else None
    return {
        "name": name or pretty_name(item.stem), "enabled": True, "owners": [], "model": "auto", "mode": "auto",
        "max_texture": 1024,
        "eyes": {"glow": False, "glow_level": 140, "glow_strength": 70, "blink": False, "blink_every": 4.0,
                 "blink_time": 0.15, "regions": []},
        "smooth_head": dict(SH.DEFAULT), "hide_parts": [], "glow_alpha": False, "follow_armor": True,
        "physics": "auto", "physics_strength": 1.0, "animations": {},
        "hair_physics": dict(CP.DEFAULT_HAIR), "blink": {**CP.DEFAULT_BLINK, "move": list(CP.DEFAULT_BLINK["move"])},
    }


SMOOTH_CATS = ("skin", "head")        # หมวดที่มีหัวสมูท (ทั้งหัวหันช้า ๆ ตามมุมมอง)


def settings_text(item, cfg):
    j = lambda v: json.dumps(v, ensure_ascii=False)   # noqa: E731
    e = cfg["eyes"]
    lines = [
        f"// ===== ตู้เสื้อผ้า: {item.rel}  (หมวด: {CATS[item.cat]['label']}) =====",
        "// แก้ได้ทั้งในเว็บ (แท็บ ตู้เสื้อผ้า) และใน VS Code — เซฟแล้วสร้างแอดออนใหม่ให้เอง",
        "// ชุดในตู้ = ของตกแต่ง ไม่มีค่าเกราะ ใส่พร้อมเกราะ/หมวก/โล่ได้",
        "{",
        f'  "name": {j(cfg["name"])},              // ชื่อที่เห็นในเมนูตู้เสื้อผ้า (ไทยได้)',
        f'  "enabled": {j(cfg["enabled"])},                  // false = ไม่ใส่ในตู้',
        f'  "owners": {j(cfg["owners"])},                  // 🔒 ล็อกให้เฉพาะคน (ชื่อ Xbox) ว่าง = ทุกคนเห็น / tag wd_admin เห็นทุกชุด',
    ]
    if item.cat == "skin":
        lines.append(f'  "model": {j(cfg["model"])},                // "auto" / "classic" (แขนปกติ) / "slim" (แขนเล็ก)')
        lines.append(f'  "mode": {j(cfg["mode"])},                 // "auto" / "full" (เปลี่ยนสกินทั้งตัว) / '
                     f'"overlay" (ใส่ทับสกินจริง — สกินที่วาดแค่หัว/แค่ชุด)')
    if item.cat in SMOOTH_CATS:
        s = cfg["smooth_head"]
        lines += [
            "  // หัวสมูท: ทั้งหัวค่อย ๆ หันตามมุมมอง (แบบ Figura smoothHead)",
            f'  "smooth_head": {{ "enabled": {j(s["enabled"])}, "strength": {j(s["strength"])}, '
            f'"tilt": {j(s["tilt"])}, "delay": {j(s["delay"])} }},',
        ]
    lines += [
        "  // ซ่อนส่วนของตัวผู้เล่นตอนใส่ชุดนี้ (ถอดแล้วกลับมาเอง): \"head\" หัว / \"body\" ตัว / \"arms\" แขน / \"legs\" ขา",
        f'  "hide_parts": {j(cfg["hide_parts"])},',
        f'  "follow_armor": {j(cfg["follow_armor"])},           // ชิ้นที่ใช้สกินผู้เล่น (ไม่มีรูปใน Blockbench): true = ใส่เกราะของเกมทับแล้วเปลี่ยนเป็นลายเกราะ (ไม่ทะลุเป็นสีสกิน)',
        f'  "glow_alpha": {j(cfg["glow_alpha"])},           // ✨ ตรงที่ลดความทึบ (opacity) ในรูปจะเรืองแสง (ไม่ใช้กับสกิน .png)',
        f'  "max_texture": {j(cfg["max_texture"])},             // รูปใหญ่กว่านี้ย่อให้ (ประหยัดแรม) 4096 -> 1024',
        "  // ตา: ตาเรืองแสง / กระพริบตา — กำหนดตำแหน่งตาในเว็บ (แท็บ ตา) หรือกด 🤖 ให้บอทหาให้",
        '  "eyes": {',
        f'    "glow": {j(e["glow"])},                  // ตาเรืองแสงในที่มืด',
        f'    "glow_level": {j(e.get("glow_level", 140))},           // ระดับเรืองแสง = opacity ยางลบตรงตา 1-150 (ยิ่งมากยิ่งสว่าง · เกิน 150 ตาจางเกิน)',
        f'    "glow_strength": {j(e["glow_strength"])},           // (สกินเต็มตัวเท่านั้น) ความสว่างชั้นเรืองแสง 0-100',
        f'    "blink": {j(e["blink"])},                 // กระพริบตา',
        f'    "blink_every": {j(e["blink_every"])},           // กระพริบทุกกี่วินาที',
        f'    "blink_time": {j(e["blink_time"])},           // หลับตานานกี่วินาที',
        f'    "regions": {j(e["regions"])}   // ตำแหน่งตา [x, y, กว้าง, สูง] เป็นสัดส่วนของรูป (0-1)',
        "  },",
    ]
    if item.cat != "skin":
        lines += [
            '  // ฟิสิกส์ (ผ้า/ผม/หางแกว่ง): "auto" = อ่านจาก Figura .lua หรือ bone ชื่อ cape/hair/tail... / "off" = ปิด',
            '  //   หรือใส่เอง: [{"bone": "bone2", "on": "body", "limits": [-10, 2, -13, 10, -13, 10]}]',
            f'  "physics": {j(cfg["physics"])},',
            f'  "physics_strength": {j(cfg["physics_strength"])},        // แรงแกว่ง (1 = ปกติ)',
            '  // ผมฟิสิกส์ (โซ่ bone) + ตากระพริบ แบบเทมเพลตใหม่: ใน Blockbench ตั้งชื่อ group — ผม: hair/physics/cape/tail (ซ้อนปล้องไว้ข้างใน)',
            '  //   ตา: blink/eyelid/eye (หนังตาที่เลื่อนลงตอนกระพริบ) — ไม่มี group ชื่อพวกนี้ = ไม่มีผล',
            f'  "hair_physics": {j(cfg["hair_physics"])},',
            f'  "blink": {j(cfg["blink"])},',
            '  // อนิเมชั่นในโมเดล เล่นตอนไหน: "always" / "walking" / "idle" / "never"',
            f'  "animations": {j(cfg["animations"])}',
        ]
    else:
        lines.append(f'  "animations": {j(cfg["animations"])}')
    lines.append("}")
    return "\n".join(lines) + "\n"


def _regions(v):
    out = []
    if isinstance(v, list):
        for r in v:
            if (isinstance(r, list) and len(r) == 4 and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                                                            for x in r)):
                x, y, w, h = (float(t) for t in r)
                if w > 0 and h > 0 and 0 <= x < 1 and 0 <= y < 1:
                    out.append([round(x, 5), round(y, 5), round(min(w, 1 - x), 5), round(min(h, 1 - y), 5)])
    return out


def load_settings(item):
    d = defaults(item)
    warns = []
    raw = {}
    if item.settings.exists():
        try:
            raw = load_jsonc(item.settings)
        except ValueError as e:
            return d, [f"ไฟล์ตั้งค่าเขียนผิด: {e} (ใช้ค่าเริ่มต้น)"]
        if not isinstance(raw, dict):
            raw = {}
    cfg = copy.deepcopy(d)
    if isinstance(raw.get("name"), str) and raw["name"].strip():
        cfg["name"] = raw["name"].strip()[:60]
    if isinstance(raw.get("enabled"), bool):
        cfg["enabled"] = raw["enabled"]
    if "owners" in raw:
        if raw["owners"] and not isinstance(raw["owners"], (list, str)):
            warns.append('owners ต้องเป็นรายการชื่อ Xbox เช่น ["XxSHARKxXs"]')
        cfg["owners"] = clean_owners(raw["owners"])
    if raw.get("model") in ("auto", "classic", "slim"):
        cfg["model"] = raw["model"]
    if raw.get("mode") in ("auto", "full", "overlay"):
        cfg["mode"] = raw["mode"]
    elif raw.get("mode") is not None:
        warns.append('mode ต้องเป็น "auto" / "full" / "overlay"')
    if "smooth_head" in raw:
        cfg["smooth_head"] = SH.clean_settings(raw["smooth_head"], warns)
    if "hide_parts" in raw:
        cfg["hide_parts"] = HP.clean(raw["hide_parts"], warns)
    if isinstance(raw.get("glow_alpha"), bool):
        cfg["glow_alpha"] = raw["glow_alpha"]
    if isinstance(raw.get("follow_armor"), bool):
        cfg["follow_armor"] = raw["follow_armor"]
    mt = raw.get("max_texture")
    if isinstance(mt, int) and not isinstance(mt, bool) and 64 <= mt <= 8192:
        cfg["max_texture"] = mt
    elif mt is not None:
        warns.append("max_texture ต้องเป็นเลข 64-8192")
    e = raw.get("eyes") if isinstance(raw.get("eyes"), dict) else {}
    for k in ("glow", "blink"):
        if isinstance(e.get(k), bool):
            cfg["eyes"][k] = e[k]
    gl = e.get("glow_level")
    if isinstance(gl, (int, float)) and not isinstance(gl, bool):
        if gl > 150:
            warns.append("eyes.glow_level สูงสุด 150 (เกินนี้ตาจางเกิน) — ใช้ 150")
        cfg["eyes"]["glow_level"] = int(min(150, max(1, gl)))
    elif gl is not None:
        warns.append("eyes.glow_level ต้องเป็นเลข 1-150")
    for k, lo, hi in (("glow_strength", 0, 100), ("blink_every", 0.5, 60), ("blink_time", 0.05, 2)):
        v = e.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi:
            cfg["eyes"][k] = float(v) if k != "glow_strength" else int(v)
        elif v is not None:
            warns.append(f"eyes.{k} ต้องเป็นเลข {lo}-{hi}")
    cfg["eyes"]["regions"] = _regions(e.get("regions", []))
    ph = raw.get("physics", "auto")
    if ph in ("auto", "off") or isinstance(ph, list):
        cfg["physics"] = ph
    if "hair_physics" in raw:
        cfg["hair_physics"] = CP.clean_hair(raw["hair_physics"], warns)
    if "blink" in raw:
        cfg["blink"] = CP.clean_blink(raw["blink"], warns)
    ps = raw.get("physics_strength")
    if isinstance(ps, (int, float)) and not isinstance(ps, bool) and 0 <= ps <= 5:
        cfg["physics_strength"] = float(ps)
    if isinstance(raw.get("animations"), dict):
        cfg["animations"] = {str(k): str(v) for k, v in raw["animations"].items() if isinstance(v, str)}
    return cfg, warns


KNOWN_KEYS = {"name", "enabled", "owners", "model", "mode", "smooth_head", "hide_parts", "follow_armor", "glow_alpha",
              "max_texture", "eyes", "physics", "physics_strength", "hair_physics", "blink", "animations"}


def save_settings(item, changes):
    """(V3 31 ต.ค.) ผู้ใช้: "แก้ใน VS Code เซฟแล้ว แต่มันโดนทับจากโปรแกรมอีกที"
    -> ไฟล์ที่เขียนผิด (อ่านไม่ได้) ไม่เขียนทับด้วยค่าเริ่มต้น / คีย์ที่ผู้ใช้เพิ่มเองใน VS Code เก็บไว้
    -> เว็บส่งมาเฉพาะค่าที่เปลี่ยนในเว็บ (ค่าอื่นที่แก้ใน VS Code ไม่โดนทับ)"""
    raw = {}
    if item.settings.exists():
        try:
            raw = load_jsonc(item.settings)
        except ValueError as e:
            raise ValueError(f"ไฟล์ตั้งค่า {item.settings.name} เขียนผิด ({e}) — แก้ให้ถูกใน VS Code ก่อน "
                             "(ไม่บันทึกทับ กันงานที่แก้ไว้หาย)") from e
        if not isinstance(raw, dict):
            raw = {}
    cfg, _ = load_settings(item)
    for k, v in changes.items():
        if k == "eyes" and isinstance(v, dict):
            cfg["eyes"].update(v)
            cfg["eyes"]["regions"] = _regions(cfg["eyes"].get("regions"))
        elif k == "smooth_head":
            cfg["smooth_head"] = SH.clean_settings({**cfg["smooth_head"], **v} if isinstance(v, dict) else v)
        elif k == "hide_parts":
            cfg["hide_parts"] = HP.clean(v)
        elif k == "owners":
            cfg["owners"] = clean_owners(v)
        elif k == "hair_physics":
            cfg["hair_physics"] = CP.clean_hair(v if isinstance(v, bool) else {**cfg["hair_physics"], **v})
        elif k == "blink":
            cfg["blink"] = CP.clean_blink(v if isinstance(v, bool) else {**cfg["blink"], **v})
        elif k in cfg:
            cfg[k] = v
    text = settings_text(item, cfg)
    extra = {k: v for k, v in raw.items() if k not in KNOWN_KEYS}
    if extra:                                          # คีย์ที่ผู้ใช้เพิ่มเอง: ต่อท้ายไว้เหมือนเดิม
        body = text.rstrip().rsplit("\n", 1)[0].rstrip()
        add = ",\n".join(f"  {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}" for k, v in extra.items())
        text = f"{body},\n  // คีย์ที่เพิ่มเองใน VS Code (โปรแกรมเก็บไว้ให้)\n{add}\n}}\n"
    write_text(item.settings, text)
    return cfg


def ensure_settings(item):
    if not item.settings.exists():
        write_text(item.settings, settings_text(item, defaults(item)))


# ─────────────────────────────────────────────────────────────
# ฟิสิกส์ (จำลองแบบ Figura ด้วย molang)
# ─────────────────────────────────────────────────────────────
PHYS_VARS = [
    "v.aw_spd = math.lerp(v.aw_spd ?? 0.0, math.clamp(q.modified_move_speed, 0.0, 1.5), 0.12);",
    "v.aw_yawd = math.clamp(q.body_y_rotation - (v.aw_yawl ?? q.body_y_rotation), -15.0, 15.0);",
    "v.aw_yawl = q.body_y_rotation;",
    "v.aw_turn = math.lerp(v.aw_turn ?? 0.0, v.aw_yawd, 0.15);",
    "v.aw_fall = math.lerp(v.aw_fall ?? 0.0, math.clamp(q.vertical_speed, -1.0, 1.0), 0.15);",
    "v.aw_bseed = v.aw_bseed ?? math.random(0.0, 4.0);",
]


def _fmt(x):
    return f"{x:g}"


def physics_animation(entries, name_map, valid, strength):
    """[{"bone","on","limits"}] -> animation (หรือ None)"""
    bones = {}
    chain = {}
    for e in entries:
        b = name_map.get(str(e.get("bone", "")).lower())
        if b in valid:
            chain[b] = e
    for b, e in chain.items():
        depth = 0
        lim = e.get("limits") or [-15, 5, -12, 12, -12, 12]
        # ขีดจำกัดของ Figura (แกน Blockbench) -> แกน Bedrock: x,y กลับเครื่องหมาย
        xlo, xhi, ylo, yhi = -lim[1], -lim[0], -lim[3], -lim[2]
        zlo, zhi = lim[4], lim[5]
        s = strength / (1.5 ** depth)
        ph = (len(bones) * 37) % 360
        ex = (f"math.clamp(v.aw_spd * {_fmt(38 * s)} - v.aw_fall * {_fmt(18 * s)} + "
              f"math.sin(q.life_time * 80 + {ph}) * {_fmt(0.8 * s)}, {_fmt(xlo)}, {_fmt(xhi)})")
        ey = f"math.clamp(v.aw_turn * {_fmt(1.5 * s)}, {_fmt(ylo)}, {_fmt(yhi)})"
        ez = f"math.clamp(-v.aw_turn * {_fmt(2.5 * s)}, {_fmt(zlo)}, {_fmt(zhi)})"
        bones[b] = {"rotation": [ex, ey, ez]}
    if not bones:
        return None
    return {"loop": True, "bones": bones}


def _auto_physics(item, pairs):
    """pairs = [(ชื่อใหม่, ชื่อเดิม)] -> (รายการฟิสิกส์, เหตุผล)"""
    if item.figura:
        found = bbmodel.figura_physics(item.folder)
        if found:
            return found, "ฟิสิกส์จากไฟล์ Figura (.lua)"
    hits = [{"bone": orig, "on": "body", "limits": None} for new, orig in pairs
            if PHYS_NAMES.search(orig) and new not in G.STD_BONES]
    return hits, ("ฟิสิกส์อัตโนมัติจากชื่อ bone (cape/hair/tail/...)" if hits else "")


# ─────────────────────────────────────────────────────────────
# [3] วิเคราะห์ 1 ชุด
# ─────────────────────────────────────────────────────────────
def analyze(item, conf):
    ns = conf["namespace"]
    res = {"id": item.id, "cat": item.cat, "cat_label": CATS[item.cat]["label"], "rel": item.rel,
           "skin_png": item.cat == "skin", "smooth_ok": item.cat in SMOOTH_CATS,
           "settings_path": str(item.settings), "report": [], "status": "ok", "files": {}, "preview": None,
           "render": None, "anims": {}, "name": item.stem, "folder": str(item.folder),
           "texture_path": str(item.texture) if item.texture else None}
    rep = res["report"]
    cfg, warns = load_settings(item)
    res["name"] = cfg["name"]
    res["owners"] = [owner_key(o) for o in cfg.get("owners") or []]       # (V3) คีย์ชื่อ Xbox ที่ใส่ได้ (ว่าง = ทุกคน)
    res["settings"] = cfg
    for w in warns:
        rep.append({"level": "warn", "msg": "ไฟล์ตั้งค่า: " + w})
    if not cfg["enabled"]:
        res["status"] = "disabled"
        rep.append({"level": "fix", "msg": "ปิดไว้ (enabled = false)"})
    if not imaging.OK:
        rep.append({"level": "warn", "msg": "เครื่องนี้ไม่มี OpenCV/numpy — ย่อรูป/ตาเรืองแสง/กระพริบตา ใช้ไม่ได้"})

    # --- โมเดล ---
    tex_bytes, tw, th, bones, name_map, model_anims = None, 64, 64, None, {}, []
    full_head = 0                                  # (V3) ลูกบาศก์หัวที่ทับหัวผู้เล่นพอดี
    skin_bones = None
    if item.cat == "skin":
        tex_bytes = item.texture.read_bytes()
        size = png_size(tex_bytes)
        if not size or size[0] != size[1] or size[0] < 64:
            rep.append({"level": "error", "msg": "สกินต้องเป็น PNG สี่เหลี่ยมจัตุรัส ขนาด 64 ขึ้นไป (เช่น 64, 128, 512, 1024)"})
            res["status"] = "error"
            return res
    else:
        try:
            if item.model.suffix.lower() == ".bbmodel":
                cv = bbmodel.convert(item.model)
                for w in cv["warnings"]:
                    rep.append({"level": "warn", "msg": w})
                geo = {"bones": cv["bones"], "texture_width": cv["texture_width"],
                       "texture_height": cv["texture_height"], "extra_count": 0}
                if cv["texture"]:
                    tex_bytes = cv["texture"]
                model_anims = [(k, v) for k, v in cv["animations"].items()]
                rep.append({"level": "info", "msg": "แปลงจาก .bbmodel" + (" (Figura)" if item.figura else "")})
            else:
                geo = G.load_geometry(item.model)
        except (ValueError, OSError, KeyError, TypeError) as e:
            rep.append({"level": "error", "msg": f"อ่านโมเดลไม่ได้: {e}"})
            res["status"] = "error"
            return res
        if tex_bytes is None and item.texture is not None:
            tex_bytes = item.texture.read_bytes()
        no_tex = tex_bytes is None or not png_size(tex_bytes)
        if no_tex:
            # ไม่มีรูป: โมเดลที่ใช้สกินผู้เล่นล้วน ๆ (เช่นชิ้นหน้าอก mesh ที่ UV ทำไว้ตามสกิน 64x64) ก็ใช้ได้ — ตัดสินหลังอ่านโมเดล
            tex_bytes = blank_texture()
        tw, th = geo["texture_width"], geo["texture_height"]
        # .bbmodel ที่มีรูปของตัวเอง: ลูกบาศก์ขนาดเท่าหัว/ตัวผู้เล่น = ลายของโมเดลเอง -> เก็บไว้ (ไม่ใช่ template ที่ลืมลบ)
        keep = item.model.suffix.lower() == ".bbmodel" and item.texture is None and tex_bytes is not None
        # (V3) หัวแบบสกิน (ลูกบาศก์หัว uv 0,0 + ชั้นหมวก uv 32,0 แบบไฟล์ของผู้เล่นที่ส่งมา) ตรงกับลูกบาศก์ตัวผู้เล่นใน template เป๊ะ
        #   -> เคยโดนลบทิ้ง หัวเลยไม่ขึ้น (ทั้งเว็บและเกม) / รูปตรงหัวมีลาย = หัวของโมเดลเอง -> เก็บ (ตัว/แขน/ขาของ template ยังลบ)
        head_painted = False
        if not keep and not no_tex and imaging.OK:
            a0 = imaging.load(tex_bytes)
            if a0 is not None and a0.shape[0] == a0.shape[1]:
                head_painted = imaging.skin_coverage(a0).get("head", 0) >= 0.3
        bones, name_map, grep = G.fix_geometry(geo, CATS[item.cat]["bone"], f"wd_{item.id}_", keep or head_painted,
                                               None if no_tex else png_size(tex_bytes))
        rep.extend(r for r in grep if r["level"] != "info")
        if head_painted:
            n_strip = 0
            for b in bones:
                if b["name"] in ("body", "rightArm", "leftArm", "rightLeg", "leftLeg"):
                    cs = b.get("cubes") or []
                    b["cubes"] = [c for c in cs if not G._is_template_cube(c, b["name"])]
                    n_strip += len(cs) - len(b["cubes"])
            rep.append({"level": "fix", "msg": "รูปตรงหัวมีลาย -> เก็บลูกบาศก์หัว/ชั้นหมวกของโมเดลไว้ (เป็นหัวของโมเดลเอง)"
                                               + (f" · ลบลูกบาศก์ตัวผู้เล่นที่ติดมากับ template {n_strip} อัน" if n_strip else "")})
        bones, skin_bones = G.split_skin_parts(bones)      # ชิ้นที่ไม่มีรูป -> ใช้สกินผู้เล่น
        # (V3) ลูกบาศก์ 8x8x8 ที่ตำแหน่งหัวผู้เล่นพอดี = หัวของโมเดลทับหัวจริงเป๊ะ -> ภาพกระพริบ/ลายสลับกัน (ทั้งในเว็บและในเกม)
        #   แบบเดียวกับหมวกในระบบไอเทม: พองออก 0.05 + ซ่อนหัวจริงตอนใส่ (ไม่งั้นชั้นหมวกของสกินผู้เล่นบังหน้าโมเดลด้วย)
        for b in bones:
            for c in b.get("cubes") or []:
                if (c.get("size") == [8, 8, 8] and [round(x, 3) for x in c.get("origin", [])] == [-4, 24, -4]
                        and not c.get("rotation")):
                    c["inflate"] = round((c.get("inflate") or 0) + 0.05, 4)
                    full_head += 1
        if full_head:
            rep.append({"level": "fix", "msg": f"ลูกบาศก์หัว {full_head} ชิ้นทับหัวผู้เล่นพอดี -> พองออก 0.05 กันภาพกระพริบ"})
        # (V3) ผมที่ห้อยต่ำกว่าคาง -> โซ่ผมหน้า/ผมหลังให้เอง (แบบเทมเพลต Kuro512B) — ปิดได้ที่ "ผมฟิสิกส์"
        if cfg["hair_physics"]["enabled"]:
            # (V3 31 ต.ค.) ปอยละโซ่: ดูรูปหาโคนผมจริง + แยกปอยซ้าย/ขวาที่อยู่แผ่นเดียวกัน
            #   group ผมที่ผู้ใช้ทำอนิเมชั่นเองแล้ว -> ไม่ยุ่ง
            tex_ah = imaging.load(tex_bytes) if (imaging.OK and tex_bytes and not no_tex) else None
            anim_bones = {str(bn).lower() for _, a in model_anims if isinstance(a, dict)
                          for bn in (a.get("bones") or {})}
            bones, ah = AH.apply(bones, lambda n: rev_name(name_map, n), tex=tex_ah, uv_size=(tw, th),
                                 animated=anim_bones)
            if ah:
                res["autohair"] = ah
                nf = sum(c["side"] == "front" for c in ah["chains"])
                rep.append({"level": "fix", "msg": f"ผมฟิสิกส์ (ปอยละโซ่): {len(ah['chains'])} ปอย "
                                                   f"(ผมหน้า {nf} / ผมหลัง-ข้าง {len(ah['chains']) - nf}) "
                                                   "— จุดหมุนที่โคนผม แต่ละปอยแกว่งแยกกัน โบว์ไม่ขยับ ไม่ทะลุตัว"
                                                   + (" · ใช้ group ผมที่ตั้งชื่อไว้" if ah.get("mode") == "group" else "")})
        if no_tex:
            if skin_bones is None and G.has_content(bones):
                bones, skin_bones = G.all_to_skin(bones)
            if not skin_bones:
                rep.append({"level": "error", "msg": f"ไม่พบรูป texture — วาง {item.stem}.png ไว้ข้างโมเดล"})
                res["status"] = "error"
                return res
            rep.append({"level": "fix", "msg": "โมเดลนี้ไม่มีรูปของตัวเอง -> ใช้สกินของผู้เล่นทั้งชิ้น "
                                               "(UV ในโมเดลต้องทำไว้ตามสกิน 64x64) สีตามสกินที่ใส่อยู่"})

    # --- รูป: ย่อ / ตา ---
    arr = imaging.load(tex_bytes) if imaging.OK else None
    slim = False
    if arr is not None:
        arr, shrunk = imaging.limit_size(arr, cfg["max_texture"])
        if shrunk:
            rep.append({"level": "info", "msg": f"ย่อรูป {png_size(tex_bytes)[0]} -> {arr.shape[1]} px "
                                                f"(ประหยัดแรมการ์ดจอ — แก้ได้ที่ max_texture)"})
        if item.cat == "skin":
            slim = cfg["model"] == "slim" or (cfg["model"] == "auto" and imaging.is_slim(arr))
        tex_out = imaging.png(arr)
    else:
        tex_out = tex_bytes
    overlay = False
    if item.cat == "skin":
        rep.append({"level": "info", "msg": f"สกินแบบ{'แขนเล็ก (slim)' if slim else 'แขนปกติ (classic)'} · "
                                            f"{png_size(tex_out)[0]}px"})
        # สกินที่วาดไม่ครบตัว (แค่หัว / แค่ชุด) -> ใส่ทับสกินจริงแทน (ไม่งั้นส่วนที่ไม่ได้วาดจะล่องหน)
        parts = "all"
        if arr is not None:
            cov = imaging.skin_coverage(arr)
            overlay = cfg["mode"] == "overlay" or (cfg["mode"] == "auto" and min(cov.values()) < 0.5)
            if overlay:
                has_head = cov["head"] >= 0.5
                has_body = max(v for k, v in cov.items() if k != "head") >= 0.5
                if has_head and not has_body:
                    parts, res["cat"] = "head", "head"
                elif has_body and not has_head:
                    parts, res["cat"] = "body", "body"
                res["cat_label"] = CATS[res["cat"]]["label"]
                what = {"head": "วาดแค่หัว -> ใส่ทับหัวจริง (หมวด หัว)", "body": "วาดแค่ชุด -> ใส่ทับตัวจริง (หมวด ชุดตกแต่ง)",
                        "all": "ใส่ทับสกินจริง"}[parts]
                rep.append({"level": "fix", "msg": f"สกินนี้{what} — ใส่คู่กับชิ้นอื่นได้ (ตั้ง \"mode\": \"full\" "
                                                   f"ถ้าอยากให้เปลี่ยนทั้งตัว)"})
            elif cfg["mode"] == "full" and min(cov.values()) < 0.5:
                rep.append({"level": "warn", "msg": "สกินนี้วาดไม่ครบตัว แต่ตั้ง mode = full — ส่วนที่ไม่ได้วาดจะล่องหนในเกม"})
        bones = overlay_bones(slim, parts) if overlay else humanoid_bones(slim)
    eyes = cfg["eyes"]
    regions = eyes["regions"]
    want_eyes = eyes["glow"] or eyes["blink"]
    if want_eyes and not regions:
        if (item.cat == "skin" or full_head) and arr is not None:      # (V3) + หัวโมเดลที่ใช้ผังสกิน
            regions = imaging.detect_eyes(imaging.solid(arr))         # ตาที่ลบไว้แล้วด้วยยางลบ (กึ่งใส) นับเป็นทึบ
            if regions:
                rep.append({"level": "fix", "msg": f"บอทหาตาให้ {len(regions)} จุด (ปรับได้ในเว็บ แท็บ ตา)"})
        if not regions:
            rep.append({"level": "warn", "msg": "เปิดตาเรืองแสง/กระพริบตาแล้ว แต่ยังไม่ได้กำหนดตำแหน่งตา (เว็บ > แท็บ ตา)"})
    use_blink = eyes["blink"] and regions and arr is not None
    use_glow = eyes["glow"] and regions and arr is not None
    skin_layout = item.cat == "skin" or bool(full_head)
    # (V3) ตาดำ (ม่านตา) แบบที่ผู้ใช้ลบเอง (คลิปสอน 30 ต.ค.): ไม่เอาตาขาว/ขนตา/เปลือกตา/ผิว/ผม
    #   ตา 2 ข้างต้องได้ผลสอดคล้องกัน ไม่งั้นบอท "ไม่แน่ใจ" -> ไม่ลบ ไม่ทำตาหลับแบบใหม่ (ตาแต่ละคนไม่เหมือนกัน ต้องระวัง)
    iris, gm = {}, None
    if (use_blink or use_glow) and imaging.OK:
        gm = imaging.iris_mask(arr, regions, skin=skin_layout, info=iris)
        if gm is not None and (gm[:, :, 3] > 0).any():
            res["glow_preview"] = imaging.png(gm)              # ไว้โชว์ในเว็บ (แท็บ ตา) ว่าบอทเลือกตรงไหน
    # (V3) ตาเรืองแสงแบบเทมเพลต (ผู้ใช้สอน): ลบตรงตาดำด้วยยางลบ opacity 100-150 = พิกเซลตาจางลง
    #   -> เรืองแสงด้วยวัสดุ entity_emissive_alpha  ยิ่งค่ามากยิ่งสว่าง สูงสุด 150
    #   สกินเต็มตัว (หมวด skin) เปลี่ยนวัสดุทีละชุดไม่ได้ -> ใช้ชั้นเรืองแสงแบบเดิม
    eye_emissive = False
    if eyes["glow"] and arr is not None and res["cat"] != "skin":
        keep = imaging.user_glow(arr, regions)
        if keep is not None:
            # ผู้ใช้ลบตาเองใน Blockbench แล้ว -> ใช้ตามนั้นทุกพิกเซล บอทไม่แตะ (เคยถูกปัดเป็นใสหมด = ตาหายเป็นรู)
            eye_emissive = True
            iris = imaging.iris_from_mask(arr, regions, keep)    # ตาที่ลบเอง = ตาดำของจริง -> ใช้ทำรูปหลับตาด้วย
            pv = arr.copy()                                      # แท็บ ตา: โชว์จุดที่ผู้ใช้ลบเอง (ไม่ใช่ที่บอทเดา)
            pv[..., 3] = 0
            pv[keep, 3] = 255
            res["glow_preview"] = imaging.png(pv)
            rep.append({"level": "fix", "msg": f"✨ ตาเรืองแสง: ใช้ตาที่ลบเองใน Blockbench ({int(keep.sum())} จุด) "
                                               "+ วัสดุ emissive — บอทไม่แตะ"})
        elif use_glow:
            sel = (gm[:, :, 3] > 0) & (arr[:, :, 3] == 255) if gm is not None else None
            if iris.get("ok") and sel is not None and sel.any():
                arr = arr.copy()
                lvl = int(min(150, max(1, eyes.get("glow_level", 140))))
                arr[sel, 3] = 255 - lvl
                keep = sel
                eye_emissive = True
                rep.append({"level": "fix", "msg": f"✨ ตาเรืองแสง: บอทลบเฉพาะตาดำ {int(sel.sum())} จุด (เหมือนยางลบ opacity {lvl}) "
                                                   "+ วัสดุ emissive — ยิ่งมากยิ่งสว่าง สูงสุด 150 (ดูจุดที่เลือกได้ที่แท็บ ตา)"})
            else:
                why = iris.get("why") or "ไม่เจอตาดำในกรอบตา"
                rep.append({"level": "warn", "msg": f"ตาเรืองแสง: บอทไม่แน่ใจตาดำ ({why}) — ไม่ได้ลบให้ / "
                                                    "ลบตาดำเองใน Blockbench ด้วยยางลบ opacity 100-150 แล้วโปรแกรมจะใช้ให้เอง "
                                                    "หรือลากกรอบตาใหม่ที่แท็บ ตา"})
        use_glow = False                                   # หัว/ชุด: ไม่ใช้ชั้นเรืองแสงแบบเดิมซ้อน
        if eye_emissive:
            # พิกเซลกึ่งใสที่ไม่ใช่ตา (ขอบลาย/เศษยางลบในรูปเดิม) จะเรืองแสงด้วยถ้าใช้วัสดุ emissive
            #   -> ทำให้เหมือนวัสดุปกติ: จางเกินครึ่ง = ใสหาย / ทึบเกินครึ่ง = ทึบเต็ม (ตาที่ลบไว้ไม่แตะ)
            arr = arr.copy()
            al = arr[:, :, 3]
            other = ~keep & (al > 0) & (al < 255)
            al[other & (al < 128)] = 0
            al[other & (al >= 128)] = 255
            tex_out = imaging.png(arr)
    elif use_glow and not iris.get("ok"):
        rep.append({"level": "warn", "msg": f"ตาเรืองแสง: บอทไม่แน่ใจตาดำ ({iris.get('why') or 'ไม่เจอตาดำ'}) — ไม่ได้ทำชั้นเรืองแสง"})
        use_glow = False

    base = f"textures/{ns}/wardrobe/{item.id}"
    files = res["files"]
    files[f"{base}.png"] = tex_out
    render = {"tex": base, "slim": slim, "blink": None, "glow": None, "every": eyes["blink_every"],
              "time": eyes["blink_time"]}
    preview_tex = {"base": True}
    # (V3 31 ต.ค.) รูปหลับตาที่ผู้ใช้แก้เอง (เซฟจาก Blockbench / วางไฟล์ <ชื่อ>.blink.png) -> ใช้แทนที่โปรแกรมทำ
    own_blink = None
    src_file = item.model if item.model is not None else item.texture
    if eyes["blink"] and arr is not None and src_file is not None:
        bp = src_file.with_name(item.stem + ".blink.png")
        if bp.is_file():
            ob = imaging.load(bp.read_bytes())
            if ob is not None:
                ob, _ = imaging.limit_size(ob, cfg["max_texture"])
                if ob.shape[:2] == arr.shape[:2]:
                    own_blink = ob
                else:
                    rep.append({"level": "warn", "msg": f"{bp.name} ขนาดไม่เท่ารูปของชุด — ไม่ใช้ (ใช้รูปหลับตาที่โปรแกรมทำ)"})
    if eyes["blink"] and own_blink is not None:
        files[f"{base}_blink.png"] = imaging.png(own_blink)
        rep.append({"level": "fix", "msg": f"😌 ตากระพริบ: ใช้รูปหลับตาที่แก้เอง ({item.stem}.blink.png)"})
        render["blink"] = base + "_blink"
        preview_tex["blink"] = True
    elif use_blink:
        done = 0
        if iris.get("ok"):
            # (V3) แบบที่ผู้ใช้สอน: เลื่อนแถบเปลือกตา (เส้นขนตาบน + ผิวเหนือตา) ลงมาปิดช่องตา / ไม่มีเส้นขนตา -> ทาสีเปลือกตา + เส้นหลับตา
            blink_arr, done = imaging.blink_shift(arr, iris, skin=skin_layout)
        if done:
            files[f"{base}_blink.png"] = imaging.png(blink_arr)
            rep.append({"level": "fix", "msg": "😌 ตากระพริบ: รูปหลับตาแบบเลื่อนเปลือกตาลงมาปิดตา (ตามคลิปสอน)"})
        else:
            files[f"{base}_blink.png"] = imaging.png(imaging.blink_texture(arr, regions, skin=skin_layout))
            if iris:
                rep.append({"level": "info", "msg": "ตากระพริบ: บอทไม่แน่ใจตาดำ -> ใช้วิธีเดิม (ทาสีเปลือกตาทับตา)"})
        render["blink"] = base + "_blink"
        preview_tex["blink"] = True
    if use_glow:
        files[f"{base}_glow.png"] = imaging.png(imaging.glow_texture(gm))   # (V3) เฉพาะตาดำ (บอทมั่นใจแล้ว)
        render["glow"] = base + "_glow"
        render["glow_a"] = round(max(0.05, eyes["glow_strength"] / 100), 2)   # ความสว่าง -> color.a
        preview_tex["glow"] = True
    res["_arr_regions"] = regions

    # --- geometry ---
    geo_id = None
    if item.cat != "skin" or overlay:
        geo_id = f"geometry.{ns}.wd.{item.id}"
        clean = bones
        w, h, off = G.bounds(clean)
        docs = [{"description": {"identifier": geo_id, "texture_width": tw, "texture_height": th,
                                 "visible_bounds_width": w, "visible_bounds_height": h,
                                 "visible_bounds_offset": off}, "bones": clean}]
        files[f"models/entity/{ns}/wardrobe/{item.id}.geo.json"] = {"format_version": "1.16.0",
                                                                     "minecraft:geometry": docs}
        bones = clean
    render["geo"] = geo_id
    render["overlay"] = overlay
    hide = list(cfg["hide_parts"])
    if full_head and not hide:                     # ยังไม่ได้ตั้ง hide_parts เอง -> ซ่อนหัวจริงให้ (ตั้งเองแล้ว = ใช้ของผู้ใช้)
        hide = ["head"]
        rep.append({"level": "fix", "msg": "หัวโมเดลเต็มหัว -> ซ่อนหัวจริงตอนใส่ให้เอง (ตั้ง hide_parts เองได้ในแท็บ ตั้งค่า)"})
    render["hide"] = hide
    # ✨ เรืองแสงแบบเทมเพลต (ssr_tk81): วัสดุ entity_emissive_alpha — ตรงที่ลดความทึบในรูปจะเรืองแสง
    #    พิกเซลที่ใสหมดต้องเป็นสีดำ ไม่งั้นโผล่เป็นสีเทา (ทดสอบในเกมแล้ว) -> ในแพ็กทำให้ (ไฟล์ของผู้ใช้ไม่ถูกแก้)
    render["glow_alpha"] = False
    if ((cfg["glow_alpha"] and item.cat != "skin") or eye_emissive) and arr is not None:
        semi = (arr[:, :, 3] > 0) & (arr[:, :, 3] < 255)
        clean = arr.copy()
        clean[clean[:, :, 3] == 0] = 0
        files[f"{base}.png"] = imaging.png(clean)
        render["glow_alpha"] = True
        if render.get("blink") and files.get(f"{base}_blink.png"):     # รูปหลับตาก็ต้องล้างสีตรงที่ใสหมดเหมือนกัน
            b = imaging.load(files[f"{base}_blink.png"])
            if b is not None:
                b[b[:, :, 3] == 0] = 0
                files[f"{base}_blink.png"] = imaging.png(b)
        if cfg["glow_alpha"]:
            rep.append({"level": "fix", "msg": f"✨ เรืองแสง: พิกเซลกึ่งใสในรูป {int(semi.sum())} จุดจะเรืองแสงในที่มืด"
                                               + ("" if semi.any() else " (ยังไม่มี: ลดความทึบตรงตาใน Blockbench)")})
    render["skin_geo"] = None
    render["skin_groups"] = None
    if skin_bones:
        render["skin_geo"] = f"geometry.{ns}.wd.{item.id}.skin"

        def one_geo(i, b, w, h):
            return {"format_version": "1.16.0", "minecraft:geometry": [
                {"description": {"identifier": i, "texture_width": w, "texture_height": h,
                                 "visible_bounds_width": 3, "visible_bounds_height": 3,
                                 "visible_bounds_offset": [0, 1.5, 0]}, "bones": b}]}
        if cfg["follow_armor"]:
            docs, groups = AF.make(render["skin_geo"], skin_bones, one_geo)
            files[f"models/entity/{ns}/wardrobe/{item.id}.skin.geo.json"] = {"format_version": "1.16.0",
                                                                           "minecraft:geometry": docs}
            render["skin_groups"] = groups
            rep.append({"level": "fix", "msg": "ชิ้นที่ไม่มีรูป -> ใช้สกินของผู้เล่นเอง (สีตามสกินที่ใส่อยู่) · "
                                               f"ใส่เกราะของเกมทับแล้วเปลี่ยนเป็นลายเกราะ ({', '.join(groups)})"})
        else:
            files[f"models/entity/{ns}/wardrobe/{item.id}.skin.geo.json"] = one_geo(render["skin_geo"], skin_bones, 64, 64)
            rep.append({"level": "fix", "msg": "ชิ้นที่ไม่มีรูป -> ใช้สกินของผู้เล่นเอง (สีตามสกินที่ใส่อยู่)"})
    if render["hide"]:
        rep.append({"level": "fix", "msg": "ตอนใส่: ซ่อน" + " / ".join(HP.PARTS[p][0] for p in render["hide"])
                                           + "ของตัวผู้เล่น (ถอดแล้วกลับมาเอง)"})
    sh = cfg["smooth_head"]
    render["smooth"] = sh if sh["enabled"] and item.cat in SMOOTH_CATS else None
    if render["smooth"]:
        rep.append({"level": "fix", "msg": f"หัวสมูท: ทั้งหัวหันตาม {round(sh['strength'] * 100)}% · หน่วง {sh['delay']:g}"})
    res["render"] = render

    # --- อนิเมชั่น + ฟิสิกส์ ---
    valid = {b["name"] for b in bones}
    if item.cat != "skin":
        raw, arep = A.load_animations(item.anims)
        rep.extend(arep)
        raw += model_anims
        tpl_handled = CP.template_anims(name_map, True, True, True)[1]      # อนิเมชั่นในไฟล์ที่ไปแก้ bone ผม/ตาของเทมเพลต -> ตัดออก
        if tpl_handled:
            cleaned = []
            for aname, adata in raw:
                nb = {b: v for b, v in (adata.get("bones") or {}).items() if b.lower() not in tpl_handled}
                if nb or not adata.get("bones"):
                    cleaned.append((aname, {**adata, "bones": nb}))
            raw = cleaned
        fixed, frep = A.fix_animations(raw, name_map, valid, ns, f"wd_{item.id}")
        rep.extend(frep)
        for short, (full, data) in fixed.items():
            use, cond = A.play_condition(cfg["animations"].get(short, "always"))
            if use:
                res["anims"][f"wd_{item.id}_{short}"] = (full, data, cond)
        # ผมฟิสิกส์ (โซ่ bone) + ตากระพริบ ตามชื่อ group ใน Blockbench (เทมเพลตใหม่)
        orig = {b["name"]: rev_name(name_map, b["name"]) for b in bones}
        # โมเดลมีโครงของเทมเพลตเป๊ะ (capessrtk81 / capessrtk812 / eye) -> ใช้อนิเมชั่นตัวจริงของเทมเพลต
        bl = cfg["blink"]
        default_blink = {k: v for k, v in bl.items() if k != "enabled"} == {
            k: v for k, v in CP.clean_blink(True).items() if k != "enabled"}
        sb = "head" if any(b["name"] == "head" for b in bones) else bones[0]["name"]
        tpl, handled = CP.template_anims(name_map, cfg["hair_physics"]["enabled"], bl["enabled"], default_blink,
                                         vp=f"v.aw_wd_{item.id}_hs_", state_bone=sb)
        for short, data in tpl:
            res["anims"][f"wd_{item.id}_aw_{short}"] = (f"animation.{ns}.wd.{item.id}.aw_{short}", data, None)
        if tpl:
            rep.append({"level": "fix", "msg": "ผมฟิสิกส์/ตากระพริบ จากอนิเมชั่นของเทมเพลตแอดออน (ssr_tk81) ตัวจริง: "
                                               + ", ".join(s for s, _ in tpl)})
        handled_new = {name_map[h] for h in handled}
        ahi = res.get("autohair") or {}
        consumed = set(ahi.get("consumed") or [])             # group ผมเดิมที่ย้ายปอยออกไปแล้ว (เหลือแต่ bone ว่าง)
        chains = [c for c in CP.find_chains(bones, lambda n: orig.get(n, n))
                  if c["links"] and c["root"] not in handled_new and c["root"] not in consumed]
        guard = {c["root"]: c for c in ahi.get("chains", [])}
        for c in chains:
            g = guard.get(c["root"])
            c["guard"] = g is not None                     # (V3) โซ่ที่สร้างเอง = กันทะลุตัว
            if g:
                c["front"] = g["side"] == "front"
                c["cap"] = g.get("cap", 0)
                c["comp"] = g.get("comp", True)
        chain_bones = {c["root"] for c in chains} | {l for c in chains for l in c["links"]} | handled_new
        res["chain"] = {"hair": len(chains), "links": sum(len(c["links"]) for c in chains), "blink": 0,
                        "template": sorted(handled)}
        if chains and cfg["hair_physics"]["enabled"]:
            res["anims"][f"wd_{item.id}_aw_hair"] = (f"animation.{ns}.wd.{item.id}.aw_hair",
                                                     CP.hair_animation(chains, cfg["hair_physics"]), None)
            rep.append({"level": "fix", "msg": f"ผมฟิสิกส์ (โซ่ bone): {len(chains)} กลุ่ม {res['chain']['links']} ปล้อง"})
        elif chains:
            chain_bones = set(handled_new)
            rep.append({"level": "info", "msg": "พบกลุ่มผม (hair/physics/cape/tail) แต่ปิดผมฟิสิกส์ไว้"})
        blink_names = [n for n in CP.find_blink(bones, lambda n: orig.get(n, n)) if n not in handled_new]
        res["chain"]["blink"] = len(blink_names)
        if blink_names and cfg["blink"]["enabled"]:
            res["anims"][f"wd_{item.id}_aw_blink"] = (f"animation.{ns}.wd.{item.id}.aw_blink",
                                                      CP.blink_animation(blink_names, cfg["blink"]), None)
            rep.append({"level": "fix", "msg": f"ตากระพริบ: {len(blink_names)} ชิ้น ทุก {cfg['blink']['every']:g} วิ"})
        ph = cfg["physics"]
        if ph != "off":
            if ph == "auto":
                entries, why = _auto_physics(item, [(b["name"], orig[b["name"]]) for b in bones
                                                    if b["name"] not in chain_bones])
            else:
                entries, why = ph, "ฟิสิกส์ที่ตั้งเอง"
            anim = physics_animation(entries, name_map, valid, cfg["physics_strength"])
            if anim:
                pid = f"animation.{ns}.wd.{item.id}.physics"
                res["anims"][f"wd_{item.id}_physics"] = (pid, anim, None)
                rep.append({"level": "fix", "msg": f"{why}: แกว่ง {len(anim['bones'])} ชิ้น"})
            elif entries:
                rep.append({"level": "warn", "msg": "ฟิสิกส์: ไม่พบ bone ที่ระบุในโมเดล"})
    res["preview"] = {"bones": bones, "texture_width": tw if item.cat != "skin" else 64,
                      "texture_height": th if item.cat != "skin" else 64, "texture": True,
                      "animations": {k[len(f'wd_{item.id}_'):]: v[1] for k, v in res["anims"].items()},
                      "anim_modes": {k[len(f'wd_{item.id}_'):]: (v[2] or "always") for k, v in res["anims"].items()},
                      "cubes": G.count_cubes(bones), "bones_count": len(bones), "skin": item.cat == "skin",
                      "overlay": overlay, "slim": slim, "regions": regions, "eyes": eyes, "textures": preview_tex,
                      "smooth_head": render["smooth"], "smooth_whole": True, "hide_parts": render["hide"],
                      "skin_bones": skin_bones, "emissive": render["glow_alpha"]}

    # --- ไอคอนเมนู ---
    icon = None
    if item.icon and item.icon.exists():
        icon = item.icon.read_bytes()
    elif (DATA / "icons" / f"{ns}_{item.id}.png").exists():
        icon = (DATA / "icons" / f"{ns}_{item.id}.png").read_bytes()
    elif item.cat == "skin" and arr is not None and res["cat"] != "body":
        icon = imaging.png(imaging.face_icon(arr))
    if not icon or not png_size(icon):
        icon = fallback_icon("chest" if res["cat"] in ("body", "back") else "helmet")
    files[f"textures/{ns}/wardrobe/icons/{item.id}.png"] = icon
    res["icon"] = f"textures/{ns}/wardrobe/icons/{item.id}"
    if res["status"] == "ok" and any(r["level"] in ("warn", "error") for r in rep):
        res["status"] = "warn"
    return res


def rev_name(name_map, new):
    for k, v in name_map.items():
        if v == new:
            return k
    return new




# ─────────────────────────────────────────────────────────────
# [4] รวมเข้า player
# ─────────────────────────────────────────────────────────────
def _prop(ns, cat):
    return f"{ns}:wd_{cat}"


def build(results, conf, state, bp, rp, write, hide=None, parts=None, free=None):
    """เขียนไฟล์ตู้เสื้อผ้าลง bp/rp (write(path, content)) — คืน dict ข้อมูลสำหรับสคริปต์ หรือ None
    hide = เงื่อนไขซ่อนส่วนของตัว จากไอเทม {ส่วน: molang} -> รวมกับของตู้เสื้อผ้า คืนใน "hide_conds"
    parts = ชิ้นที่ใช้สกินผู้เล่นจากไอเทม [{"key","geo","tag","slot"}] (ไม่มีชุดในตู้ก็ยังทำ player ให้)
    free = (V3) ไอเทมแบบกดแล้วใส่เลย [{"id","geo","tex","material","blend","anims","layer","prop","value","cond"}]
           (builder._free_wear + builder.build)"""
    free = free or []
    ns = conf["namespace"]
    ready = [r for r in results if r["status"] in ("ok", "warn") and r.get("render")]
    if not ready and not parts and not free:
        return None
    van = vanilla.load(conf)
    idx_map = state.setdefault("wardrobe_index", {})
    by_cat = {}
    for r in ready:
        m = idx_map.setdefault(r["cat"], {})
        if r["id"] not in m:
            m[r["id"]] = max(m.values(), default=0) + 1
        by_cat.setdefault(r["cat"], []).append(r)
    # ซ่อนส่วนของตัว: กำลังใส่ชุดที่ตั้ง hide_parts
    wd_hide = {}
    for r in ready:
        for p in r["render"].get("hide") or []:
            wd_hide.setdefault(p, []).append(f"q.is_alive && q.property('{_prop(ns, r['cat'])}') == {idx_map[r['cat']][r['id']]}")
    hide = HP.merge(hide or {}, {p: " || ".join(c) for p, c in wd_hide.items()})
    for r in ready:
        for rel, content in r["files"].items():
            write(rp, rel, content)

    ent = copy.deepcopy(van["player.entity.json"])
    desc = ent["minecraft:client_entity"]["description"]
    desc.setdefault("geometry", {})
    desc.setdefault("textures", {})
    desc.setdefault("materials", {})
    desc.setdefault("animations", {})
    scripts = desc.setdefault("scripts", {})
    desc["enable_attachables"] = True
    desc["geometry"]["aw_empty"] = f"geometry.{ns}.empty"
    desc["textures"]["aw_empty"] = "textures/misc/enchanted_item_glint"
    # ชั้นเรืองแสง: วาดโมเดลเดิมซ้ำทับด้วยรูปที่มีแต่ตา (วัสดุเดียวกับชั้นเรืองแสงของวอร์เดน)
    desc["materials"]["aw_glow"] = "entity_emissive_layer_alpha_blend"
    # โมเดลตัวผู้เล่นของสกิน HD: ใส่เฉพาะแบบที่มีสกินใช้จริง — ใส่ทั้งสองแบบพร้อมกัน เกมฟ้อง error ใน content log
    # ("model already has a locator lead_hold ...") เพราะ 2 โมเดลมี locator ชื่อเดียวกันแต่ไม่เหมือนกัน
    full_skins = [r for r in ready if r["cat"] == "skin" and not r["render"].get("geo")]
    if any(not r["render"]["slim"] for r in full_skins):
        desc["geometry"]["aw_skin_classic"] = "geometry.humanoid.custom"
    if any(r["render"]["slim"] for r in full_skins):
        desc["geometry"]["aw_skin_slim"] = "geometry.humanoid.customSlim"

    pre = scripts.setdefault("pre_animation", [])
    if isinstance(pre, str):
        pre = [pre]
        scripts["pre_animation"] = pre
    pre.extend(PHYS_VARS)
    animate = scripts.setdefault("animate", [])
    rcs = {}
    entity_rcs = []
    tp_cond = "!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && q.is_alive"

    skin_src = {"tex": "Texture.default"}            # รูปสกินผู้เล่น (เปลี่ยนเป็นสกิน HD ถ้ามีหมวดสกิน)

    # หัวสมูท: หมวดหัวมาก่อน (ใส่ทั้งสกินสมูท + หัวสมูท พร้อมกัน = ใช้ของหมวดหัว ไม่หมุนซ้ำสองรอบ)
    head_smooth = [f"q.is_alive && q.property('{_prop(ns, 'head')}') == {idx_map['head'][r['id']]}"
                   for r in by_cat.get("head", []) if r["render"].get("smooth")]
    smooth_docs = {}

    cats_out = []
    for cat in CATS:
        items = by_cat.get(cat, [])
        if not items:
            continue
        for r in items:
            sh = r["render"].get("smooth")
            if not sh:
                continue
            cond = f"q.is_alive && q.property('{_prop(ns, cat)}') == {idx_map[cat][r['id']]}"
            if cat != "head" and head_smooth:
                cond += f" && !({' || '.join(head_smooth)})"
            head = SH.SmoothHead("head", sh["tilt"], sh["strength"], sh["delay"], P="v.aw_wsh_")
            for k, a in head.animations().items():       # ลำดับสำคัญ: state_x, state_y, solve, head
                aid = f"animation.{ns}.wd.{r['id']}.sh_{k}"
                desc["animations"][f"wd_{r['id']}_sh_{k}"] = aid
                animate.append({f"wd_{r['id']}_sh_{k}": cond})
                smooth_docs[aid] = a
        prop = _prop(ns, cat)
        m = idx_map[cat]
        top = max(m.values())
        geos, texs, blinks, mats, glow_tex = (["Geometry.aw_empty"] * (top + 1), ["Texture.aw_empty"] * (top + 1),
                                              None, ["Material.default"] * (top + 1), None)
        blinks = ["Texture.aw_empty"] * (top + 1)
        glow_tex = ["Texture.aw_empty"] * (top + 1)
        glow_geo = ["Geometry.aw_empty"] * (top + 1)
        blink_terms, glow_any, glow_a, options = [], False, [], []
        for r in items:
            i = m[r["id"]]
            rend = r["render"]
            tk = f"wd_{r['id']}"
            desc["textures"][tk] = rend["tex"]
            texs[i] = f"Texture.{tk}"
            blinks[i] = f"Texture.{tk}"
            if cat == "skin" and not rend.get("geo"):
                geos[i] = "Geometry.aw_skin_slim" if rend["slim"] else "Geometry.aw_skin_classic"
            else:
                desc["geometry"][tk] = rend["geo"]
                geos[i] = f"Geometry.{tk}"
            if rend["blink"]:
                desc["textures"][tk + "_b"] = rend["blink"]
                blinks[i] = f"Texture.{tk}_b"
                blink_terms.append(f"(q.is_alive && q.property('{prop}') == {i} && math.mod(q.life_time + v.aw_bseed, "
                                   f"{_fmt(rend['every'])}) < {_fmt(rend['time'])})")
            if rend["glow"]:
                glow_any = True
                desc["textures"][tk + "_g"] = rend["glow"]
                glow_tex[i] = f"Texture.{tk}_g"
                glow_geo[i] = geos[i]                    # โมเดลเดียวกันเป๊ะ (วัสดุนี้วาดเฉพาะผิวที่ตรงกัน)
                glow_a.append((i, rend.get("glow_a", 0.7)))
            for key, (aid, data, cond) in r["anims"].items():
                desc["animations"][key] = aid
                c = f"q.is_alive && q.property('{prop}') == {i}" + (f" && ({cond})" if cond else "")
                animate.append({key: c})
            opt = {"value": i, "name": r["name"], "icon": r["icon"]}
            if r.get("owners"):
                opt["owners"] = r["owners"]                  # (V3) 🔒 ล็อกให้เฉพาะคน — เมนูในเกมกรองให้
            options.append(opt)
        bl = f"v.aw_bl_{cat}"
        pre.append(f"{bl} = {' || '.join(blink_terms) if blink_terms else '0'};")
        sel = f"q.property('{prop}')"
        tex_expr = f"{bl} ? Array.tb[{sel}] : Array.t[{sel}]"
        arrays = {"geometries": {"Array.g": geos}, "textures": {"Array.t": texs, "Array.tb": blinks}}
        if cat == "skin":
            # สกิน: ก๊อปตัวควบคุมของเกม (มุม 1 / มุม 3) แล้วเปลี่ยนแค่โมเดล + รูป
            for which in ("first_person", "third_person"):
                src = van["player.render_controllers.json"]["render_controllers"].get(f"controller.render.player.{which}")
                if not src:
                    continue
                rc = copy.deepcopy(src)
                rc["arrays"] = arrays
                rc["geometry"] = f"Array.g[{sel}]"
                rc["textures"] = [tex_expr]
                rc["materials"] = [{"*": "Material.default"}]
                HP.apply(rc, hide, first_person=which == "first_person")   # ใส่หมวกที่ซ่อนหัว -> หัวสกิน HD หายด้วย
                rid = f"controller.render.{ns}.wd_skin_{which}"
                rcs[rid] = rc
            # ปิดตัวของเกมตอนใส่สกิน HD แบบเต็มตัว (แบบใส่ทับ = ยังเห็นสกินจริงข้างใต้)
            full = [m[r["id"]] for r in items if not r["render"].get("overlay")]
            if full:
                hide_full = " || ".join(f"{sel} == {i}" for i in full)
                for e in desc.get("render_controllers", []):
                    if isinstance(e, dict):
                        for k in list(e):
                            if k in ("controller.render.player.first_person", "controller.render.player.third_person"):
                                e[k] = f"({e[k]}) && !({hide_full})"
                # ชิ้นที่ใช้สกินผู้เล่น: ถ้าใส่สกิน HD เต็มตัวอยู่ ใช้รูปสกิน HD นั้นแทน
                ps = ["Texture.default"] * (top + 1)
                for r in items:
                    if not r["render"].get("overlay"):
                        ps[m[r["id"]]] = f"Texture.wd_{r['id']}"
                skin_src = {"arrays": {"textures": {"Array.ps": ps}}, "tex": f"Array.ps[{sel}]"}
            entity_rcs.append({f"controller.render.{ns}.wd_skin_first_person":
                               f"variable.is_first_person && !query.is_spectator && q.is_alive && {sel} > 0"})
            entity_rcs.append({f"controller.render.{ns}.wd_skin_third_person": f"{tp_cond} && {sel} > 0"})
        else:
            rid = f"controller.render.{ns}.wd_{cat}"
            mat = [{"*": "Material.default"}]
            if any(r["render"].get("glow_alpha") for r in items):      # ✨ วัสดุแบบเทมเพลต เฉพาะชุดที่เปิดเรืองแสง
                desc["materials"]["aw_emissive"] = "entity_emissive_alpha"
                for r in items:
                    if r["render"].get("glow_alpha"):
                        mats[m[r["id"]]] = "Material.aw_emissive"
                arrays["materials"] = {"Array.m": mats}
                mat = [{"*": f"Array.m[{sel}]"}]
            rcs[rid] = {"arrays": arrays, "geometry": f"Array.g[{sel}]", "materials": mat, "textures": [tex_expr]}
            entity_rcs.append({rid: f"{tp_cond} && {sel} > 0"})
        if glow_any:
            # ความสว่างของแต่ละชิ้น: (ชิ้นที่ใส่ == 1) ? 0.7 : ((... ) ? ... : 0)
            a_expr = "0"
            for i, a in reversed(glow_a):
                a_expr = f"({sel} == {i}) ? {_fmt(a)} : ({a_expr})"
            rid = f"controller.render.{ns}.wd_{cat}_glow"
            rcs[rid] = {"arrays": {"geometries": {"Array.g": glow_geo}, "textures": {"Array.t": glow_tex}},
                        "geometry": f"Array.g[{sel}]", "materials": [{"*": "Material.aw_glow"}],
                        "textures": [f"Array.t[{sel}]"], "ignore_lighting": True,
                        "color": {"r": 1.0, "g": 1.0, "b": 1.0, "a": a_expr}}
            entity_rcs.append({rid: f"{tp_cond} && {sel} > 0 && !{bl}"})
        cats_out.append({"id": cat, "prop": prop, "name": CATS[cat]["label"], "options": options,
                         "icon": options[0]["icon"] if options else None})

    # ชิ้นที่ไม่มีรูป (ใน Blockbench) -> วาดบนตัวผู้เล่นด้วยสกินของเขาเอง ตอนใส่ของชิ้นนั้น
    #   ไอเทม: เช็ค tag ในช่องเกราะ / ตู้เสื้อผ้า: เช็คว่ากำลังใส่ชุดนั้น
    every = [(p["key"], p["geo"], p.get("groups"),
              p.get("cond") or f"q.equipped_item_any_tag('{p['slot']}', '{p['tag']}')") for p in parts or []]
    for r in ready:
        if r["render"].get("skin_geo"):
            every.append((f"aw_wsk_{r['id']}", r["render"]["skin_geo"], r["render"].get("skin_groups"),
                          f"q.is_alive && q.property('{_prop(ns, r['cat'])}') == {idx_map[r['cat']][r['id']]}"))
    ar_groups = set()
    for key, geo, groups, cond in every:
        if groups:
            # เปลี่ยนตามเกราะ: แต่ละกลุ่ม (อก/ขา/หัว) = โมเดลสกิน + โมเดลลายเกราะ เลือกตามเกราะที่ใส่อยู่ช่องนั้น
            for g, ids in groups.items():
                desc["geometry"][f"{key}_{g}"] = ids["plain"]
                desc["geometry"][f"{key}_{g}_a"] = ids["armor"]
                var = AF.var_name(g)
                tex_arrays = {"Array.ar": AF.array_textures(g)}
                if skin_src.get("arrays"):
                    tex_arrays.update(skin_src["arrays"].get("textures", {}))
                rid = f"controller.render.{ns}.{key}_{g}"
                rcs[rid] = {"arrays": {"textures": tex_arrays},
                            "geometry": f"{var} > 0 ? Geometry.{key}_{g}_a : Geometry.{key}_{g}",
                            "materials": [{"*": "Material.default"}],
                            "textures": [f"{var} > 0 ? Array.ar[{var}] : {skin_src['tex']}"],
                            "color": AF.color_expr(g)}
                entity_rcs.append({rid: f"{tp_cond} && ({cond})"})
                ar_groups.add(g)
            continue
        desc["geometry"][key] = geo
        rid = f"controller.render.{ns}.{key}"
        rc = {"geometry": f"Geometry.{key}", "materials": [{"*": "Material.default"}],
              "textures": [skin_src["tex"]]}
        if skin_src.get("arrays"):
            rc["arrays"] = skin_src["arrays"]
        rcs[rid] = rc
        entity_rcs.append({rid: f"{tp_cond} && ({cond})"})
    for g in sorted(ar_groups):
        pre.append(f"{AF.var_name(g)} = {AF.index_expr(g)};")
    desc["textures"].update(AF.texture_defs(ar_groups))

    # (V3) ไอเทม "กดแล้วใส่เลย" (ไม่เปลืองช่องเกราะ): วาดโมเดลของชิ้นนั้นบนตัวผู้เล่น เมื่อ property ของช่อง == เลขของชิ้น
    #   bone ที่ชื่อตรงกับตัวผู้เล่น (head/body/...) ขยับตามตัวเองเหมือนตอนเป็น attachable
    if free:
        desc["materials"]["aw_fw_alpha"] = "entity_alphatest"
        desc["materials"]["aw_fw_blend"] = "entity_alphablend"
    for f in free:
        key = f"fw_{f['id']}"
        desc["geometry"][key] = f["geo"]
        desc["textures"][key] = f["tex"]
        mat = "Material.aw_fw_alpha"
        if f["material"] == "entity_emissive_alpha":                 # ✨ เรืองแสงแบบเทมเพลต
            desc["materials"]["aw_emissive"] = "entity_emissive_alpha"
            mat = "Material.aw_emissive"
        rid = f"controller.render.{ns}.{key}"
        rcs[rid] = {"geometry": f"Geometry.{key}", "textures": [f"Texture.{key}"],
                    "materials": [{"*": mat}] + [{b: "Material.aw_fw_blend"} for b in f["blend"]]}
        entity_rcs.append({rid: f"{tp_cond} && {f['cond']}"})
        for akey, aid, cond in f["anims"]:
            desc["animations"][akey] = aid
            animate.append({akey: f["cond"] + (f" && ({cond})" if cond else "")})
        if f.get("layer"):                                            # ซ่อนชั้นนอกของสกินตรงที่ใส่
            pre.append(f"v.{f['layer']} = ({f['cond']}) ? 0.0 : v.{f['layer']};")

    # ใส่ตัวควบคุมของเราก่อนตัว map (ตัวสุดท้ายของเกม)
    lst = desc.setdefault("render_controllers", [])
    lst.extend(entity_rcs)
    write(rp, "entity/player.entity.json", ent)
    write(rp, f"render_controllers/{ns}_wardrobe.render_controllers.json",
          {"format_version": "1.8.0", "render_controllers": rcs})
    anim_doc = dict(smooth_docs)
    for r in ready:
        for key, (aid, data, cond) in r["anims"].items():
            anim_doc[aid] = data
    if anim_doc:
        write(rp, f"animations/{ns}_wardrobe.animation.json", {"format_version": "1.8.0", "animations": anim_doc})

    # BP: player + property ของแต่ละหมวด (ไม่มีชุดในตู้ = ไม่ต้องแก้ player ฝั่ง BP)
    free_props = {}
    for f in free:
        free_props[f["prop"]] = max(free_props.get(f["prop"], 0), f["value"])
    if cats_out or free_props:
        bpe = copy.deepcopy(van["player.bp.json"])
        d = bpe["minecraft:entity"]["description"]
        props = d.setdefault("properties", {})
        for c in cats_out:
            top = max(idx_map[c["id"]].values())
            props[c["prop"]] = {"type": "int", "range": [0, max(1, top)], "default": 0, "client_sync": True}
        for prop, top in free_props.items():                         # (V3) ช่องของที่กดแล้วใส่เลย
            props[prop] = {"type": "int", "range": [0, max(1, top)], "default": 0, "client_sync": True}
        write(bp, "entities/player.json", bpe)
    return {"ns": ns, "title": f"ตู้เสื้อผ้า {conf['addon_name']}", "item": f"{ns}:wardrobe",
            "categories": cats_out, "hide_conds": hide, "admin_tag": OWNER_ADMIN_TAG}


def item_json(conf):
    ns = conf["namespace"]
    return {"format_version": conf["item_format_version"], "minecraft:item": {
        "description": {"identifier": f"{ns}:wardrobe", "menu_category": {"category": "equipment"}},
        "components": {"minecraft:icon": f"{ns}_wardrobe", "minecraft:display_name": {"value": "ตู้เสื้อผ้า"},
                       "minecraft:max_stack_size": 1, "minecraft:glint": True,
                       "minecraft:hover_text_color": "light_purple",
                       "minecraft:use_modifiers": {"use_duration": 0.1, "movement_modifier": 1.0},
                       f"{ns}:wardrobe_menu": {}}}}
