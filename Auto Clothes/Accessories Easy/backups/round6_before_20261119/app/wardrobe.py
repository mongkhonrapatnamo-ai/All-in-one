r"""
wardrobe.py — ตู้เสื้อผ้า: ชุดตกแต่ง/สกิน HD ที่ใส่ทับตัวได้ โดยไม่กินช่องเกราะ/มือ (ไม่มีค่าเกราะ)
================================================================
โฟลเดอร์:  Moonveil Bunny/wardrobe/<หมวด>/...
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
import base64
import copy
import json
import os
import re
from pathlib import Path

import anims as A
import armorfollow as AF
import bbmodel
import chainphys as CP
import chestbounce as CB
import geometry as G
import hideparts as HP
import imaging
import armorhide as AH
import neckfollow as NF
import skinfix
import smoothhead as SH
import vanilla
from common import DATA, blank_texture, fallback_icon, load_jsonc, png_size, safe_name, write_text
from items import classify_json, _stem, pretty_name

# ─────────────────────────────────────────────────────────────
# [1] หมวด
# ─────────────────────────────────────────────────────────────
# ชนิดของหมวด (ติดกับส่วนไหนของตัว) — หมวดที่ผู้ใช้เพิ่มเองต้องเลือกชนิดใดชนิดหนึ่งนี้
BASE_CATS = {
    "skin": {"label": "สกิน HD", "bone": None},
    "head": {"label": "หัว / ทรงผม", "bone": "head"},
    "body": {"label": "ชุดตกแต่ง", "bone": "body"},
    "back": {"label": "หลัง (ผ้าคลุม/ปีก)", "bone": "body"},
    "extra": {"label": "อื่น ๆ", "bone": "body"},
}
TYPE_LABELS = {"skin": "สกิน HD (เปลี่ยนสกิน)", "head": "ติดหัว (หมวก/ผม/หู)", "body": "ติดตัว (ชุด)",
               "back": "ติดหลัง (ผ้าคลุม/ปีก/หาง)", "extra": "ติดตัว (อื่น ๆ)"}
LIMB_TH = {"rightArm": "แขนขวา", "leftArm": "แขนซ้าย", "rightLeg": "ขาขวา", "leftLeg": "ขาซ้าย"}
CAT_FILE = "categories.json"          # wardrobe/categories.json  ชื่อ/ชนิด/ลำดับของหมวด (แก้ในเว็บได้)
MAX_CATS = 12                          # หมวดละ 1 property ในตัวผู้เล่น (เกมจำกัด property ต่อเอนทิตี)
# หมวดปัจจุบัน: id -> {"label", "bone", "type", "folder"}  (โหลดใหม่ทุกครั้งที่ scan / แก้หมวด)
CATS = {k: {**v, "type": k, "folder": k} for k, v in BASE_CATS.items()}


def ctype(cat):
    """ชนิดของหมวด (skin/head/body/back/extra)"""
    return (CATS.get(cat) or {}).get("type") or (cat if cat in BASE_CATS else "extra")


def first_cat_of(t, prefer=None):
    """หมวดแรกที่เป็นชนิด t (ใช้ตอนย้ายสกินที่วาดแค่หัว/แค่ชุดไปหมวดที่ตรง) — ไม่มี = prefer"""
    if t in CATS and CATS[t]["type"] == t:
        return t
    return next((c for c, v in CATS.items() if v["type"] == t), prefer)


def _clean_cats(raw):
    """อ่านรายการหมวดจากไฟล์ -> [{"id","label","type","folder"}] ที่ใช้ได้จริง (ผิดตรงไหนข้ามตรงนั้น)"""
    out, seen_id, seen_folder, skin = [], set(), set(), False
    for c in raw if isinstance(raw, list) else []:
        if not isinstance(c, dict):
            continue
        t = str(c.get("type", "")).strip().lower()
        cid = re.sub(r"[^a-z0-9_]", "", str(c.get("id", "")).lower())[:16]
        folder = str(c.get("folder") or cid).strip()
        label = str(c.get("label") or "").strip()[:40] or BASE_CATS.get(t, {}).get("label", cid)
        if t not in BASE_CATS or not cid or cid in seen_id or not folder or folder.lower() in seen_folder \
                or any(ch in folder for ch in '\\/:*?"<>|') or folder.startswith((".", "_")):
            continue
        if t == "skin":
            if skin:                                 # สกิน HD มีได้หมวดเดียว (เปลี่ยนทั้งตัว ซ้อนกันไม่ได้)
                continue
            skin = True
        seen_id.add(cid)
        seen_folder.add(folder.lower())
        out.append({"id": cid, "label": label, "type": t, "folder": folder})
        if len(out) >= MAX_CATS:
            break
    return out


def default_cats():
    return [{"id": k, "label": v["label"], "type": k, "folder": k} for k, v in BASE_CATS.items()]


def load_categories(models):
    """โหลดหมวดจาก wardrobe/categories.json (ไม่มีไฟล์ = 5 หมวดเดิม) -> อัปเดต CATS แล้วคืนรายการ"""
    path = wardrobe_dir(models) / CAT_FILE
    cats = None
    if path.is_file():
        try:
            cats = _clean_cats(load_jsonc(path).get("categories"))
        except (OSError, ValueError, AttributeError):
            cats = None
    if not cats:
        cats = default_cats()
    CATS.clear()
    for c in cats:
        CATS[c["id"]] = {"label": c["label"], "bone": BASE_CATS[c["type"]]["bone"], "type": c["type"], "folder": c["folder"]}
    return cats


def save_categories(models, cats):
    """บันทึกรายการหมวด + สร้างโฟลเดอร์ของทุกหมวด"""
    cats = _clean_cats(cats)
    if not cats:
        raise ValueError("ต้องมีอย่างน้อย 1 หมวด")
    root = wardrobe_dir(models)
    root.mkdir(parents=True, exist_ok=True)
    for c in cats:
        (root / c["folder"]).mkdir(parents=True, exist_ok=True)
    text = ("// หมวดในตู้เสื้อผ้า: ชื่อ (label) ตั้งอะไรก็ได้ · type = ติดส่วนไหนของตัว (skin/head/body/back/extra)\n"
            "// folder = โฟลเดอร์ใน wardrobe/ ที่เก็บชุดของหมวดนี้ · ลำดับในไฟล์ = ลำดับในเมนูในเกม · แก้ในเว็บได้\n"
            + json.dumps({"categories": cats}, ensure_ascii=False, indent=1) + "\n")
    write_text(root / CAT_FILE, text)
    load_categories(models)
    return cats


def folder_has_files(models, cid):
    c = CATS.get(cid)
    if not c:
        return False
    d = wardrobe_dir(models) / c["folder"]
    return d.is_dir() and any(p.is_file() for p in d.rglob("*"))


def edit_categories(models, action, body):
    """จากเว็บ: add / rename / type / move / delete — คืนรายการหมวดใหม่"""
    cats = load_categories(models)
    by = {c["id"]: c for c in cats}
    cid = str(body.get("id", ""))
    if action == "add":
        if len(cats) >= MAX_CATS:
            raise ValueError(f"เพิ่มได้สูงสุด {MAX_CATS} หมวด")
        t = str(body.get("type", "head"))
        if t not in BASE_CATS:
            raise ValueError("เลือกชนิดของหมวดก่อน")
        if t == "skin" and any(c["type"] == "skin" for c in cats):
            raise ValueError("หมวดสกิน HD มีได้หมวดเดียว (สกินเปลี่ยนทั้งตัว ใส่ซ้อนกันไม่ได้)")
        label = str(body.get("label", "")).strip()[:40]
        if not label:
            raise ValueError("ตั้งชื่อหมวดก่อน")
        n, new = 2, t
        while new in by or any(c["folder"].lower() == new for c in cats):
            new, n = f"{t}{n}", n + 1
        cats.append({"id": new, "label": label, "type": t, "folder": new})
    elif cid not in by:
        raise LookupError("ไม่พบหมวดนี้")
    elif action == "rename":
        label = str(body.get("label", "")).strip()[:40]
        if not label:
            raise ValueError("ชื่อหมวดว่างไม่ได้")
        by[cid]["label"] = label
    elif action == "type":
        t = str(body.get("type", ""))
        if t not in BASE_CATS:
            raise ValueError("ชนิดไม่ถูกต้อง")
        if (t == "skin") != (by[cid]["type"] == "skin") and folder_has_files(models, cid):
            raise ValueError("หมวดนี้มีชุดอยู่ — สลับระหว่างสกิน HD กับโมเดลไม่ได้ (ไฟล์คนละแบบ) ย้ายชุดออกก่อน")
        if t == "skin" and any(c["type"] == "skin" and c["id"] != cid for c in cats):
            raise ValueError("หมวดสกิน HD มีได้หมวดเดียว")
        by[cid]["type"] = t
    elif action == "move":
        i = cats.index(by[cid])
        j = max(0, min(len(cats) - 1, i + (1 if int(body.get("dir", 1)) > 0 else -1)))
        cats[i], cats[j] = cats[j], cats[i]
    elif action == "delete":
        if len(cats) <= 1:
            raise ValueError("ต้องเหลืออย่างน้อย 1 หมวด")
        if folder_has_files(models, cid):
            raise ValueError("หมวดนี้ยังมีชุดอยู่ — ลบชุดในหมวดนี้ก่อน (กด 🗑 ที่ชุด) แล้วค่อยลบหมวด")
        cats.remove(by[cid])
        d = wardrobe_dir(models) / by[cid]["folder"]
        try:
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
        except OSError:
            pass
    else:
        raise ValueError("ไม่รู้จักคำสั่ง")
    return save_categories(models, cats)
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


def cat_of_folder(name):
    """ชื่อโฟลเดอร์ใน wardrobe/ -> id หมวด (ตรงชื่อโฟลเดอร์ของหมวด > ชื่อเดิมแบบอังกฤษ/ไทย) / None"""
    low = name.lower()
    for cid, c in CATS.items():
        if c["folder"].lower() == low:
            return cid
    base = CAT_ALIASES.get(low)
    if base and base in CATS:
        return base
    return None


def scan(models):
    root = wardrobe_dir(models)
    items, warns = [], []
    load_categories(models)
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
        cat = cat_of_folder(top.name)
        if not cat:
            warns.append(f"ตู้เสื้อผ้า: ข้ามโฟลเดอร์ '{top.name}' — ไม่ใช่โฟลเดอร์ของหมวดไหน "
                         f"(หมวดตอนนี้: {', '.join(c['folder'] for c in CATS.values())} · เพิ่มหมวดได้ในเว็บ)")
            continue
        for folder, dirs, files in os.walk(top):
            dirs[:] = sorted(d for d in dirs if not d.startswith((".", "_")))
            folder = Path(folder)
            files = sorted((f for f in files if not f.lower().endswith((".wardrobe.json", ".tmp"))), key=str.lower)
            pngs = [folder / f for f in files if f.lower().endswith(".png") and not f.lower().endswith(".icon.png")]
            if ctype(cat) == "skin":
                for p in pngs:
                    icon = p.with_name(p.stem + ".icon.png")
                    add(cat, p.stem, folder, None, p, [], False, icon if icon.exists() else None)
                # สกินที่ทำใน Blockbench (.bbmodel แบบตัวละครปกติ + รูปสกิน 64/128/512/1024 ฝังอยู่) -> ใช้รูปนั้นเป็นสกิน HD
                for f in files:
                    if f.lower().endswith(".bbmodel"):
                        m = folder / f
                        icon = m.with_name(m.stem + ".icon.png")
                        add(cat, m.stem, folder, m, None, [], False, icon if icon.exists() else None)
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
    fh = bbmodel.figura_head(item.folder) if item.figura else {"smooth": None, "look": None}
    d = _defaults_base(item, name)
    if fh["smooth"]:                       # squapi.smoothHead ใน .lua ของ Figura -> เปิดหัวสมูทตามค่าในนั้น
        d["smooth_head"] = SH.clean_settings({**SH.DEFAULT, **fh["smooth"]})
    if fh["look"]:                         # squapi.eye -> ระยะเลื่อนตาดำตามค่าในนั้น
        d["eye_look"] = SH.clean_look({k: v for k, v in fh["look"].items() if k in SH.DEFAULT_LOOK})
    return d


SKIN_MAX = 4096          # สกิน HD: เก็บขนาดจริงได้ถึง 4096 (ผู้ใช้ขอ 17 พ.ย. 2026 — เดิมย่อเหลือ 1024)
# ขนาดลูกบาศก์ของสกิน (หัว / ตัว / แขนขาปกติ / แขนเล็ก) — .bbmodel ในหมวดสกินต้องมีอย่างน้อย 2 ชิ้น
SKIN_BOXES = {(8.0, 8.0, 8.0), (8.0, 12.0, 4.0), (4.0, 12.0, 4.0), (3.0, 12.0, 4.0)}


# กล่องของแต่ละส่วนตัวผู้เล่น (พิกัด Bedrock) — ไว้ดูว่าชุดห่อรอบส่วนนั้นไหม
PART_BOX = {"head": ((-4, 4), (24, 32), (-4, 4)), "body": ((-4, 4), (12, 24), (-2, 2)),
            "rightArm": ((-8, -4), (12, 24), (-2, 2)), "leftArm": ((4, 8), (12, 24), (-2, 2)),
            "rightLeg": ((-4, 0), (0, 12), (-2, 2)), "leftLeg": ((0, 4), (0, 12), (-2, 2))}


def wraps_part(bones, part):
    """ชุดนี้ "ห่อรอบ" ส่วนของตัวนี้ไหม (กว้าง ≥ 85% · หน้า-หลัง ≥ 85% · สูง ≥ 50% ของส่วนนั้น) — ใช้ตัดสิน "ตู้เสื้อผ้าชนะ"
    เสื้อ / แขนบาน / หมวกเต็มหัว = ห่อ · โบว์ สร้อย ริบบิ้น ผ้าคลุม (อยู่ด้านเดียว) = ไม่ห่อ"""
    import armorfollow as AF
    by = {b["name"]: b for b in bones}
    pts = []
    for b in bones:
        r, n = b, 0
        while r is not None and r["name"] not in PART_BOX and n < 64:
            r, n = by.get(r.get("parent")), n + 1
        if r is None or r["name"] != part:
            continue
        for c in (b.get("cubes") or []) + (b.get("skin_cubes") or []):
            pts += [AF._world(q, b, by) for q in AF._cube_corners(c)]
        for pm in (b.get("poly_mesh"), b.get("skin_poly_mesh")):
            pts += [AF._world(q, b, by) for q in (pm or {}).get("positions") or []]
    if not pts:
        return False
    box = PART_BOX[part]
    need = (0.85, 0.5, 0.85)
    for k in range(3):
        lo, hi = max(min(p[k] for p in pts), box[k][0]), min(max(p[k] for p in pts), box[k][1])
        if hi - lo < need[k] * (box[k][1] - box[k][0]):
            return False
    return True


def is_skin_model(j):
    """.bbmodel นี้เป็น "สกินทั้งตัว" ไหม — โปรเจกต์แบบ Skin หรือมีลูกบาศก์ขนาดหัว/ตัว/แขน/ขาของสกินอย่างน้อย 2 ชิ้น
    (ผู้ใช้ 19 พ.ย. 2026 ลากโบว์ใส่หมวดสกิน HD -> เว็บเอารูปโบว์ 32px ไปเป็นสกิน -> "พัง" + จอ 3D ว่าง)
    ตรวจกับไฟล์ในเครื่อง: สกินตัวอย่าง V1/V2/V3 = ใช่ (10 / 8 / 8 ชิ้น) · โบว์/สร้อย/ริบบิ้นทดสอบ = ไม่ใช่ (0 ชิ้น)"""
    if str((j.get("meta") or {}).get("model_format", "")).lower() == "skin":
        return True
    n = 0
    for e in j.get("elements") or []:
        if not isinstance(e, dict) or e.get("type", "cube") != "cube":
            continue
        f, t = e.get("from"), e.get("to")
        if isinstance(f, list) and isinstance(t, list) and len(f) == 3 and len(t) == 3:
            try:
                if tuple(round(abs(float(t[k]) - float(f[k])), 2) for k in range(3)) in SKIN_BOXES:
                    n += 1
            except (TypeError, ValueError):
                continue
    return n >= 2
OLD_DEFAULT_MAX = 1024   # ค่าเริ่มต้นเดิมที่ถูกเขียนลงไฟล์ตั้งค่าทุกไฟล์ -> สกินที่ยังเป็นค่านี้ = ใช้ค่าใหม่ (4096)


def _defaults_base(item, name):
    return {
        "name": name or pretty_name(item.stem), "enabled": True, "model": "auto", "mode": "auto",
        "max_texture": SKIN_MAX if ctype(item.cat) == "skin" else 1024,
        "chest_fit": "auto",
        "neck_follow": "auto",
        "hide_under_armor": "auto",
        "eyes": {"glow": False, "glow_strength": 70, "blink": False, "blink_every": 4.0, "blink_time": 0.15,
                 "regions": []},
        "smooth_head": dict(SH.DEFAULT), "hide_parts": [], "glow_alpha": False, "follow_armor": True,
        "skin_follow_items": [], "fit_body": True,
        "physics": "auto", "physics_strength": 1.0, "animations": {},
        "hair_physics": dict(CP.DEFAULT_HAIR), "blink": {**CP.DEFAULT_BLINK, "move": list(CP.DEFAULT_BLINK["move"])},
        "eye_look": dict(SH.DEFAULT_LOOK),
        "chest_bounce": dict(CB.DEFAULT),
        "include_hidden": False, "keep_hidden": [],
    }


# หมวดที่มีหัวสมูท (ทั้งหัวหันช้า ๆ ตามมุมมอง) — ทุกหมวด (เดิมแค่ skin/head ผู้ใช้หาไม่เจอในหมวดอื่น)
#   ใส่หลายชุดที่เปิดหัวสมูทพร้อมกัน = ใช้ของหมวดที่มาก่อน (หมวดหัว > อื่น ๆ) ไม่หมุนซ้ำ
SMOOTH_CATS = ("skin", "head", "body", "back", "extra")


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
    ]
    if ctype(item.cat) == "skin":
        lines.append(f'  "model": {j(cfg["model"])},                // "auto" / "classic" (แขนปกติ) / "slim" (แขนเล็ก)')
        lines.append(f'  "mode": {j(cfg["mode"])},                 // "auto" / "full" (เปลี่ยนสกินทั้งตัว) / '
                     f'"overlay" (ใส่ทับสกินจริง — สกินที่วาดแค่หัว/แค่ชุด)')
    if ctype(item.cat) in SMOOTH_CATS:
        s = cfg["smooth_head"]
        lines += [
            "  // หัวสมูท: ทั้งหัวค่อย ๆ หันตามมุมมอง (แบบ Figura smoothHead)",
            f'  "smooth_head": {{ "enabled": {j(s["enabled"])}, "strength": {j(s["strength"])}, '
            f'"tilt": {j(s["tilt"])}, "delay": {j(s["delay"])} }},',
        ]
    lines += [
        "  // ซ่อนส่วนของตัวผู้เล่นตอนใส่ชุดนี้ (ถอดแล้วกลับมาเอง): \"head\" หัว / \"body\" ตัว / \"arms\" แขน / \"legs\" ขา",
        f'  "hide_parts": {j(cfg["hide_parts"])},',
        f'  "follow_armor": {j(cfg["follow_armor"])},           // ชิ้นที่ใช้สกินผู้เล่น และชิ้นที่นูนออกนอกเกราะ (เช่นหน้าอก): true = ใส่เกราะ/ชุดทับแล้วเปลี่ยนเป็นลายของที่ทับ (ไม่โผล่ทะลุ)',
        "  // ชุด/เกราะจากแอดออนอื่น เช่น [{\"item\": \"other:shirt\", \"texture\": \"textures/other/shirt\", \"slot\": \"chest\", \"layout\": \"skin\"}]",
        "  //   slot: head/chest/legs/feet · layout: \"skin\" = วาดแบบสกิน / \"armor\" = แบบรูปเกราะของเกม (64x32) — แอดออนนั้นต้องเปิดในโลกด้วย",
        f'  "skin_follow_items": {j(cfg["skin_follow_items"])},',
        f'  "fit_body": {j(cfg["fit_body"])},               // 🧩 หน้าอก mesh ที่ใช้สกินผู้เล่น: ดึงส่วนที่โผล่ทะลุตัวกลับเข้าไป + ใช้ลายข้างหลังมัน (ลายไม่ซ้อน)',
        f'  "include_hidden": {j(cfg["include_hidden"])},      // true = ใส่ชิ้นที่ปิดตา (Visibility) ไว้ใน Blockbench ด้วย (ซ่อนไว้แค่ตอนแก้งาน)',
        f'  "keep_hidden": {j(cfg["keep_hidden"])},           // กลุ่มที่ยังให้ซ่อนต่อ แม้เปิด include_hidden เช่น ["theqr"]',
        f'  "glow_alpha": {j(cfg["glow_alpha"])},           // ✨ ตรงที่ลดความทึบ (opacity) ในรูปจะเรืองแสง (ไม่ใช้กับสกิน .png)',
        f'  "max_texture": {j(cfg["max_texture"])},             // รูปใหญ่กว่านี้ย่อให้ (ประหยัดแรม) — สกิน HD ใส่ได้ถึง 4096',
        "  // 🍒 โมเดลอก (ช่องแยกด้านบนซ้ายของเว็บ): \"auto\" = ดันชิ้นที่อยู่หน้าอกออกไปอยู่บนผิวอก (ชุดที่มีอกของตัวเอง = ไม่ดัน)",
        "  //   \"wrap\" = ดันแบบงอตามอกทุกชิ้น / \"rigid\" = ดันทั้งชิ้นไม่ยืดทุกชิ้น / \"own\" = ชุดนี้มีอกของตัวเอง (ไม่ดัน + ซ่อนโมเดลอกตอนใส่) / \"off\" = ไม่ยุ่งกับอก",
        f'  "chest_fit": {j(cfg["chest_fit"])},',
        "  // 🧣 " + 'ส่วนที่ห้อยจากหัวลงมาบนตัว (ผ้าพันคอ/ริบบิ้นยาว/สร้อย ที่อยู่ใน group หัว): "auto" = ชื่อเหมือนของที่คอ (scarf/ribbon/collar/necklace/ผ้า/คอ/สร้อย) ให้ตามตัว ผมยังตามหัว / "body" = ห้อยใต้คอทุกชิ้นตามตัว / "head" = ตามหัวแบบเดิม',
        f'  "neck_follow": {j(cfg["neck_follow"])},',
        "  // 🛡 " + 'ซ่อนเมื่อใส่เกราะ (accessories อยู่ข้างในเกราะ): "auto" = ซ่อนของประดับ ส่วนผม/ผ้าคลุม/ปีก/หาง/หู/เขา ยังเห็น / "hide" = ซ่อนทุกส่วนที่เกราะทับ / "show" = แสดงเสมอ — เกราะอก ทับตัว+แขน · กางเกงเกราะ ทับขา · หมวกเกราะ ทับหัว',
        f'  "hide_under_armor": {j(cfg["hide_under_armor"])},',
        "  // ตา: ตาเรืองแสง / กระพริบตา — กำหนดตำแหน่งตาในเว็บ (แท็บ ตา) หรือกด 🤖 ให้บอทหาให้",
        '  "eyes": {',
        f'    "glow": {j(e["glow"])},                  // ตาเรืองแสงในที่มืด',
        f'    "glow_strength": {j(e["glow_strength"])},           // ความสว่าง 0-100',
        f'    "blink": {j(e["blink"])},                 // กระพริบตา',
        f'    "blink_every": {j(e["blink_every"])},           // กระพริบทุกกี่วินาที',
        f'    "blink_time": {j(e["blink_time"])},           // หลับตานานกี่วินาที',
        f'    "regions": {j(e["regions"])}   // ตำแหน่งตา [x, y, กว้าง, สูง] เป็นสัดส่วนของรูป (0-1)',
        "  },",
    ]
    if ctype(item.cat) != "skin":
        lines += [
            '  // ฟิสิกส์ (ผ้า/ผม/หางแกว่ง): "auto" = อ่านจาก Figura .lua หรือ bone ชื่อ cape/hair/tail... / "off" = ปิด',
            '  //   หรือใส่เอง: [{"bone": "bone2", "on": "body", "limits": [-10, 2, -13, 10, -13, 10]}]',
            f'  "physics": {j(cfg["physics"])},',
            f'  "physics_strength": {j(cfg["physics_strength"])},        // แรงแกว่ง (1 = ปกติ)',
            '  // ผมฟิสิกส์ (โซ่ bone) + ตากระพริบ แบบเทมเพลตใหม่: ใน Blockbench ตั้งชื่อ group — ผม: hair/physics/cape/tail (ซ้อนปล้องไว้ข้างใน)',
            '  //   ตา: blink/eyelid/eye (หนังตาที่เลื่อนลงตอนกระพริบ) — ไม่มี group ชื่อพวกนี้ = ไม่มีผล',
            f'  "hair_physics": {j(cfg["hair_physics"])},',
            f'  "blink": {j(cfg["blink"])},',
            '  // ตามองตาม (แบบ Figura squapi.eye): group ชื่อ pupil / iris / eyeball / look / eye2 = ตาดำ เลื่อนไปทางที่หันหัว',
            f'  "eye_look": {j(cfg["eye_look"])},',
            '  // 🍒 หน้าอกเด้ง (แบบ Figura squapi.bewb): หาเองจาก .lua / group ชื่อ bewb,boob,breast,bust / ชิ้นที่นูนหน้าอก',
            '  //   bend = แรงเด้งตอนเดิน/กระโดด/ย่อ (2 แนะนำ) · stiff = แข็ง (0-1) · bounce = เด้งดึ๋ง (0-1) · idle = ขยับเบา ๆ เหมือนหายใจ',
            f'  "chest_bounce": {j(cfg["chest_bounce"])},',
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


def clean_names(v):
    """["theqr", "kep"] -> รายการชื่อกลุ่ม (ข้อความ) / ใส่เป็นข้อความคั่นจุลภาคก็ได้"""
    if isinstance(v, str):
        v = v.split(",")
    if not isinstance(v, list):
        return []
    out = []
    for x in v:
        s = str(x).strip()[:40]
        if s and s not in out:
            out.append(s)
    return out[:30]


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
    if isinstance(raw.get("skin_follow_items"), list):      # เก็บตามที่เขียน (ตรวจตอนสร้างแอดออน)
        cfg["skin_follow_items"] = raw["skin_follow_items"]
    if isinstance(raw.get("fit_body"), bool):
        cfg["fit_body"] = raw["fit_body"]
    if isinstance(raw.get("include_hidden"), bool):
        cfg["include_hidden"] = raw["include_hidden"]
    cfg["keep_hidden"] = clean_names(raw.get("keep_hidden"))
    mt = raw.get("max_texture")
    if isinstance(mt, int) and not isinstance(mt, bool) and 64 <= mt <= 8192:
        # สกิน HD ที่ไฟล์ตั้งค่ายังเป็นค่าเริ่มต้นเดิม (1024 — เขียนลงทุกไฟล์) -> ใช้ค่าใหม่ 4096 (ไม่ย่อสกิน 2048/4096 อีก)
        cfg["max_texture"] = SKIN_MAX if ctype(item.cat) == "skin" and mt == OLD_DEFAULT_MAX else mt
    elif mt is not None:
        warns.append("max_texture ต้องเป็นเลข 64-8192")
    if raw.get("hide_under_armor") in ("auto", "hide", "show"):
        cfg["hide_under_armor"] = raw["hide_under_armor"]
    elif raw.get("hide_under_armor") is not None:
        warns.append('hide_under_armor ต้องเป็น "auto" / "hide" / "show"')
    if raw.get("neck_follow") in ("auto", "body", "head"):
        cfg["neck_follow"] = raw["neck_follow"]
    elif raw.get("neck_follow") is not None:
        warns.append('neck_follow ต้องเป็น "auto" / "body" / "head"')
    if raw.get("chest_fit") in ("auto", "wrap", "rigid", "own", "off"):
        cfg["chest_fit"] = raw["chest_fit"]
    elif raw.get("chest_fit") is not None:
        warns.append('chest_fit ต้องเป็น "auto" / "wrap" / "rigid" / "own" / "off"')
    e = raw.get("eyes") if isinstance(raw.get("eyes"), dict) else {}
    for k in ("glow", "blink"):
        if isinstance(e.get(k), bool):
            cfg["eyes"][k] = e[k]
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
    if "eye_look" in raw:
        cfg["eye_look"] = SH.clean_look(raw["eye_look"], warns)
    if "chest_bounce" in raw:
        cfg["chest_bounce"] = CB.clean(raw["chest_bounce"], warns)
    ps = raw.get("physics_strength")
    if isinstance(ps, (int, float)) and not isinstance(ps, bool) and 0 <= ps <= 5:
        cfg["physics_strength"] = float(ps)
    if isinstance(raw.get("animations"), dict):
        cfg["animations"] = {str(k): str(v) for k, v in raw["animations"].items() if isinstance(v, str)}
    return cfg, warns


def save_settings(item, changes):
    cfg, _ = load_settings(item)
    for k, v in changes.items():
        if k == "eyes" and isinstance(v, dict):
            cfg["eyes"].update(v)
            cfg["eyes"]["regions"] = _regions(cfg["eyes"].get("regions"))
        elif k == "smooth_head":
            cfg["smooth_head"] = SH.clean_settings({**cfg["smooth_head"], **v} if isinstance(v, dict) else v)
        elif k == "hide_parts":
            cfg["hide_parts"] = HP.clean(v)
        elif k == "keep_hidden":
            cfg["keep_hidden"] = clean_names(v)
        elif k == "include_hidden":
            cfg["include_hidden"] = bool(v)
        elif k == "hair_physics":
            cfg["hair_physics"] = CP.clean_hair(v if isinstance(v, bool) else {**cfg["hair_physics"], **v})
        elif k == "blink":
            cfg["blink"] = CP.clean_blink(v if isinstance(v, bool) else {**cfg["blink"], **v})
        elif k == "eye_look":
            cfg["eye_look"] = SH.clean_look(v if isinstance(v, bool) else {**cfg["eye_look"], **v})
        elif k == "chest_bounce":
            cfg["chest_bounce"] = CB.clean(v if isinstance(v, bool) else {**cfg["chest_bounce"], **v})
        elif k in cfg:
            cfg[k] = v
    write_text(item.settings, settings_text(item, cfg))
    return cfg


def ensure_settings(item):
    if not item.settings.exists():
        write_text(item.settings, settings_text(item, defaults(item)))


# ─────────────────────────────────────────────────────────────
# ฟิสิกส์ (จำลองแบบ Figura ด้วย molang)
# ─────────────────────────────────────────────────────────────
PHYS_VARS = [
    "v.aw_spd = math.lerp(v.aw_spd ?? 0.0, math.clamp(q.modified_move_speed, 0.0, 1.5), 0.12);",
    # ห่อมุมให้อยู่ ±180 ก่อน: หมุนตัวเร็วผ่าน ±180 ผลต่างจะกระโดด ±360 -> ผมสะบัดวูบ (เจอตอนหมุนเมาส์ 360 เร็ว ๆ)
    "v.aw_yawd = q.body_y_rotation - (v.aw_yawl ?? q.body_y_rotation);",
    "v.aw_yawd = math.clamp(v.aw_yawd - 360 * math.round(v.aw_yawd / 360), -15.0, 15.0);",
    "v.aw_yawl = q.body_y_rotation;",
    "v.aw_turn = math.lerp(v.aw_turn ?? 0.0, v.aw_yawd, 0.15);",
    "v.aw_fall = math.lerp(v.aw_fall ?? 0.0, math.clamp(q.vertical_speed, -1.0, 1.0), 0.15);",
    "v.aw_bseed = v.aw_bseed ?? math.random(0.0, 4.0);",
]



# หัวที่เห็นหันตามมุมมองกี่ส่วน (1 = หัวเกมปกติ / 0.6 = หัวสมูท 60%) — ตั้งใน pre_animation ทุกเฟรมจากชุดที่ใส่อยู่
#   ผมฟิสิกส์ V3 ของ "ทุกชุด" ใช้ค่านี้ชดเชยก้ม/เงย (pre_animation รันก่อนทุกอนิเมชั่น ไม่ขึ้นกับลำดับใน animate)
FOLLOW_VAR = "v.aw_wsh_follow"


def _drop_unused_vars(pre, desc, rcs, ready, docs):
    """ตัดบรรทัด pre_animation ที่ตั้งตัวแปรแต่ไม่มีใครใช้ + วัสดุที่ไม่มีใครใช้
    (pre_animation รันทุกเฟรม "ของผู้เล่นทุกคนที่เห็น" — ตู้ที่ไม่มีชุดฟิสิกส์/หัวสมูท ไม่ต้องคำนวณตัวแปรพวกนี้
     เซิร์ฟคนเยอะจะหน่วงน้อยลง) — วนซ้ำจนไม่มีอะไรตัดเพิ่ม (ตัวแปรที่ใช้แค่คำนวณตัวแปรอื่นที่ถูกตัด ก็ตัดตาม)"""
    ours = [x for x in PHYS_VARS] + [x for x in pre if isinstance(x, str) and x.startswith((FOLLOW_VAR, "v.aw_bl_"))]
    used_elsewhere = json.dumps([[r.get("anims"), r.get("pre_scripts"), r.get("chest_bounce") and True] for r in ready],
                                ensure_ascii=False, default=str) + json.dumps([rcs, docs, desc.get("render_controllers")],
                                                                              ensure_ascii=False, default=str)
    mine = [x for x in pre if x in ours]
    var_of = {x: x.split("=", 1)[0].strip() for x in mine}
    others = "\n".join(x if isinstance(x, str) else json.dumps(x) for x in pre if x not in ours)

    def refs(text):
        return {v for v in var_of.values() if re.search(re.escape(v) + r"\b", text)}
    need = refs(used_elsewhere + others)
    while True:                       # ตัวแปรที่ต้องใช้ ดึงตัวแปรที่มันอ้างถึงมาด้วย
        more = set().union(*[refs(x.split("=", 1)[1]) for x in mine if var_of[x] in need]) - need
        if not more:
            break
        need |= more
    for x in mine:
        if var_of[x] not in need:
            pre.remove(x)
    mats = desc.get("materials") or {}
    text = json.dumps(rcs, ensure_ascii=False)
    for k in [k for k in mats if k.startswith("aw_") and f"Material.{k}" not in text]:
        mats.pop(k)


def follow_pre(terms):
    """terms = [(เงื่อนไขว่าชุดที่มีหัวสมูทกำลังใส่อยู่, strength)] ตามลำดับที่หัวสมูทใช้จริง -> บรรทัด pre_animation"""
    expr = "1"
    for cond, s in reversed(terms):
        expr = f"({cond}) ? {_fmt(s)} : ({expr})"
    # ว่ายน้ำ/ร่อน/นอน: หัวสมูทปิดตัวเอง (หัวเกมเต็ม) -> ชดเชยเต็ม
    return f"{FOLLOW_VAR} = (q.is_swimming || q.is_gliding || q.is_sleeping) ? 1 : ({expr});"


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
ATLAS_MAX = 2048        # รูปรวมหลายรูปใหญ่ได้ถึงเท่านี้ (เกินค่อยย่อ)


def texture_limit(max_texture, arr, atlas_src):
    """ขนาดใหญ่สุดที่ยอมให้รูปนี้ (px)
    รูปรวมหลายรูป (atlas_src > 0) ที่ต้นฉบับแต่ละรูปไม่เกิน max_texture: ย่อรูปรวม = ย่อทุกรูปในนั้น
    (zxc: หัว 1024 + โบว์ + มวยผม = 1420 px ย่อเหลือ 1024 -> ลายหัวเหลือ 738 px เบลอ) -> ไม่ย่อจนถึง ATLAS_MAX"""
    # รูปรวม/รูปที่ตัดแล้ว: 1 พิกเซล = 1 พิกเซลของต้นฉบับ ย่อเมื่อไหร่ลายเบลอทันที (แม้ย่อนิดเดียว 1028 -> 1024)
    #   -> ไม่ย่อจนถึง ATLAS_MAX (11 พ.ย. 2026: เดิมยอมเฉพาะต้นฉบับไม่เกิน max_texture — รูป 2964 ที่ตัดแล้วยังโดนย่อ)
    if atlas_src:
        return min(max(max_texture, max(arr.shape[:2])), ATLAS_MAX)
    return max_texture


def _chest_fit(item, cfg, conf, bones, skin_bones, name_map, tw, th, rep, overlay):
    """🍒 ช่องโมเดลอก (chestfit.py): ชุดนี้ทำยังไงกับอก -> {"mode": "wrap"/"own"/"off"/"skin", "stat"} หรือ None (ไม่มีโมเดลอก)"""
    import chestfit as CF
    ch = conf.get("_chest")
    if not ch:
        return None
    if ctype(item.cat) == "skin" and not overlay:
        rep.append({"level": "fix", "msg": "🍒 โมเดลอกใช้ลายของสกินนี้ตอนใส่ (UV เป็นสัดส่วน — สกิน 64 ถึง 4096 ฟิกตามอกเหมือนกัน)"})
        return {"mode": "skin"}
    mode = cfg.get("chest_fit", "auto")
    if mode == "off":
        rep.append({"level": "info", "msg": "🍒 ชุดนี้ตั้งไม่ยุ่งกับโมเดลอก (chest_fit: off)"})
        return {"mode": "off"}
    orig_of = (lambda n: rev_name(name_map, n)) if name_map else (lambda n: n)  # noqa: E731
    own, why = mode == "own", "ตั้งไว้ chest_fit: own"
    if mode == "auto" and ctype(item.cat) != "skin":
        own, why = CF.own_chest(bones, skin_bones, orig_of, [n for n, _ in CB.figura_calls(item.folder)],
                                ch.get("field"))
    if own:
        rep.append({"level": "fix", "msg": f"🍒 ชุดนี้มีอกของตัวเอง ({why}) -> ไม่ดันตามโมเดลอก และซ่อนโมเดลอกตอนใส่ "
                                           "(ไม่ซ้อนสองชั้น) — เปลี่ยนได้ที่ ตั้งค่า > 🍒 ฟิกกับโมเดลอก"})
        return {"mode": "own"}
    field = ch.get("field")
    if not field or not bones:
        return {"mode": "wrap", "stat": None}
    # ผม = ชิ้นที่ติดหัว + โซ่ผมฟิสิกส์/ผมเทมเพลต -> ยกส่วนที่จมในอกขึ้นมาวางบนผิวอก (ไม่ดันทั้งเส้น ผมไม่ลอย)
    roots = [c["root"] for c in CP.find_chains(bones, orig_of) if c["links"]]
    for names in (CP.template_parts(name_map) if name_map else {}).values():
        roots += [name_map[n] for n in names if n in name_map]
    if any(b["name"] == "head" for b in bones):
        roots.append("head")
    pre_wrap = copy.deepcopy(bones) if ch.get("alt_fields") else None
    stat = CF.wrap(bones, field, ch["settings"]["gap"], tw, th, rest=CF.descendants(bones, roots),
                   rigid={"rigid": "all", "wrap": "none"}.get(mode, "auto"))
    variants = {}
    for v, f in (ch.get("alt_fields") or {}).items():     # อกแบบอื่น: ดันตามทรงอกนั้นเอง (ไม่ใช่ทรงรวม)
        bv = copy.deepcopy(pre_wrap)
        CF.wrap(bv, f, ch["settings"]["gap"], tw, th, rest=CF.descendants(bv, roots),
                rigid={"rigid": "all", "wrap": "none"}.get(mode, "auto"))
        variants[v] = bv
    if stat["cubes"] or stat["moved"] or stat["points"] or stat.get("rigid"):
        rep.append({"level": "fix", "msg": "🍒 ฟิกกับโมเดลอก: ชิ้นที่อยู่หน้าอกถูกดันออกไปอยู่บนผิวอก ไม่โดนอกทับ ("
                                           + ", ".join(t for t in (f"ดันทั้งชิ้นไม่ยืด {stat['rigid']} ชิ้น" + (f" เอียงตามความลาดของอก {stat['tilt']} ชิ้น" if stat.get("tilt") else "") if stat.get("rigid") else "",
                                                                   f"ผมวางบนอก {stat['hair']} ชิ้น" if stat.get("hair") else "",
                                                                   f"ลูกบาศก์งอตามอก {stat['cubes']}" if stat["cubes"] else "",
                                                                   f"เลื่อนทั้งก้อน {stat['moved']}" if stat["moved"] else "",
                                                                   f"จุด mesh {stat['points']}" if stat["points"] else "") if t)
                                           + ") — ไฟล์ Blockbench ไม่ถูกแก้"})
    else:
        rep.append({"level": "info", "msg": "🍒 ไม่มีชิ้นไหนอยู่ตรงหน้าอก — ไม่ต้องดัน"})
    return {"mode": "wrap", "stat": stat, "_variants": variants}


def analyze(item, conf):
    ns = conf["namespace"]
    res = {"id": item.id, "cat": item.cat, "cat_label": CATS[item.cat]["label"], "rel": item.rel,
           "skin_png": ctype(item.cat) == "skin", "smooth_ok": ctype(item.cat) in SMOOTH_CATS,
           "settings_path": str(item.settings), "report": [], "status": "ok", "files": {}, "preview": None,
           "render": None, "anims": {}, "name": item.stem, "folder": str(item.folder),
           "texture_path": str(item.texture) if item.texture else None}
    rep = res["report"]
    cfg, warns = load_settings(item)
    res["name"] = cfg["name"]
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
    atlas_src = 0
    skin_bones = None
    if ctype(item.cat) == "skin":
        if item.texture is None and item.model is not None:           # สกินจาก .bbmodel: ใช้รูปสกินที่ฝังอยู่
            try:
                j = json.loads(item.model.read_text("utf-8-sig"))
                texs = [t for t in j.get("textures", []) if str(t.get("source", "")).startswith("data:image")]
            except (OSError, ValueError):
                j, texs = {}, []
            if j and not is_skin_model(j):
                res["not_skin"] = True
                rep.append({"level": "error", "msg": "ไฟล์นี้เป็นโมเดลชิ้นส่วน (เช่นโบว์/สร้อย) ไม่ใช่สกินทั้งตัว — หมวด "
                                                    f"\"{CATS[item.cat]['label']}\" ใช้กับรูปสกิน .png หรือ .bbmodel ที่เป็นสกินทั้งตัว · "
                                                    "กด ➡ ย้ายไปหมวดอื่น ด้านล่าง (เช่น ชุดตกแต่ง / อื่น ๆ)"})
                res["status"] = "error"
                return res
            if len(texs) != 1:
                rep.append({"level": "error", "msg": "สกิน .bbmodel ต้องมีรูปสกินฝังอยู่ 1 รูปพอดี "
                                                    f"(เจอ {len(texs)} รูป) — หรือ Export รูปสกินเป็น .png มาวางแทน"})
                res["status"] = "error"
                return res
            tex_bytes = base64.b64decode(texs[0]["source"].split(",", 1)[1])
            rep.append({"level": "info", "msg": f"ใช้รูปสกินที่ฝังใน .bbmodel ({texs[0].get('name') or 'texture'})"})
        else:
            tex_bytes = item.texture.read_bytes()
        # 🧍 สกินทุกขนาด (ผู้ใช้ 19 พ.ย. 2026 "ทำให้ได้ทุกขนาด"): แบบเก่า 64x32 / ขนาดแปลก / เล็ก / ใหญ่เกิน -> ปรับให้เอง
        #    (skinfix.py ใช้ Pillow — ไฟล์ของผู้ใช้ไม่ถูกแก้ ใช้รูปที่ปรับแล้วในแอดออนเท่านั้น)
        mt = cfg.get("max_texture")
        try:
            tex_bytes, notes = skinfix.normalize(tex_bytes, mt if isinstance(mt, int) and mt >= 64 else SKIN_MAX)
        except ValueError as e:
            rep.append({"level": "error", "msg": str(e)})
            res["status"] = "error"
            return res
        for n in notes:
            rep.append({"level": "fix", "msg": "🧍 " + n + " — ไฟล์เดิมไม่ถูกแก้"})
        size = png_size(tex_bytes)
        if size[0] > SKIN_MAX and not imaging.OK:
            rep.append({"level": "warn", "msg": f"สกินใหญ่ {size[0]} px เกิน {SKIN_MAX} — เครื่องนี้ไม่มี OpenCV ย่อให้ไม่ได้ "
                                                "(ย่อเป็น 4096 ในโปรแกรมวาดรูปก่อน ไม่งั้นมือถืออาจโหลดไม่ไหว)"})
        elif size[0] > 1024:
            rep.append({"level": "info", "msg": f"สกิน HD {size[0]} px — ใช้ขนาดจริง (ได้ถึง {SKIN_MAX}) · "
                                                "รูปใหญ่กินแรมการ์ดจอมาก (4096 ≈ 64MB ต่อรูป) ถ้ามือถือค้าง ลด max_texture ในแท็บ ตั้งค่า"})
    else:
        try:
            if item.model.suffix.lower() == ".bbmodel":
                cv = bbmodel.convert(item.model, cfg.get("include_hidden"), cfg.get("keep_hidden"))
                for w in cv["warnings"]:
                    rep.append({"level": "warn", "msg": w})
                for w in cv.get("info") or []:            # รวมรูป / ตัด bone เปล่า / อนิเมชั่นที่คำนวณโค้งให้
                    rep.append({"level": "info", "msg": w})
                geo = {"bones": cv["bones"], "texture_width": cv["texture_width"],
                       "texture_height": cv["texture_height"], "extra_count": 0}
                if cv["texture"]:
                    tex_bytes = cv["texture"]
                    atlas_src = cv.get("atlas_src") or 0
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
        bones, name_map, grep = G.fix_geometry(geo, CATS[item.cat]["bone"], f"wd_{item.id}_", keep,
                                               None if no_tex else png_size(tex_bytes))
        rep.extend(r for r in grep if r["level"] != "info")
        bones, skin_bones = G.split_skin_parts(bones)      # ชิ้นที่ไม่มีรูป -> ใช้สกินผู้เล่น
        # 🧣 ผ้าพันคอ/ริบบิ้นยาวที่อยู่ใน group หัว -> ตามตัว ไม่หันตามหัว (neckfollow.py)
        _orig = (lambda n: rev_name(name_map, n)) if name_map else (lambda n: n)  # noqa: E731
        res["neck"] = {"hanging": [h[1] for h in NF.hanging(bones, _orig)], "moved": []}
        res["_neck_moved"], res["neck"]["moved"], _msg = NF.apply(bones, cfg.get("neck_follow", "auto"), _orig)
        if _msg:
            rep.append({"level": "fix", "msg": _msg})
        if not skin_bones and not G.has_content(bones):    # โมเดลเปล่า: เก็บไว้ในรายการ ยังไม่ใส่ในตู้ (ไม่นับว่าพัง)
            rep[:] = [r for r in rep if r["level"] != "error" and "ไม่มีรูป" not in r["msg"]]
            rep.append({"level": "warn", "msg": "โมเดลเปล่า ยังไม่มีชิ้นส่วน -> ยังไม่ใส่ในตู้ · "
                                                "เปิดใน Blockbench ใส่ชิ้นแล้วเซฟ จะเข้าตู้เอง หรือกด 🗑 ลบได้"})
            res["status"] = "warn"
            return res
        if no_tex:
            if skin_bones is None and G.has_content(bones):
                bones, skin_bones = G.all_to_skin(bones)
            elif skin_bones:
                bones, skin_bones = G.rest_to_skin(bones, skin_bones, cfg["hide_parts"])
            if not skin_bones:
                rep.append({"level": "error", "msg": f"ไม่พบรูป texture — วาง {item.stem}.png ไว้ข้างโมเดล"})
                res["status"] = "error"
                return res
            # โมเดลเปล่าตั้งใจใช้สกินผู้เล่น -> ไม่ต้องเตือนว่า "ไม่มีรูป"
            rep[:] = [r for r in rep if "ไม่มีรูปฝัง" not in r["msg"]]
            rep.append({"level": "fix", "msg": "โมเดลนี้ไม่มีรูปของตัวเอง -> ใช้สกินของผู้เล่นทั้งชิ้น "
                                               "(UV ในโมเดลต้องทำไว้ตามสกิน 64x64) สีตามสกินที่ใส่อยู่"})

    # --- รูป: ย่อ / ตา ---
    arr = imaging.load(tex_bytes) if imaging.OK else None
    slim = False
    if arr is not None:
        arr, shrunk = imaging.limit_size(arr, texture_limit(cfg["max_texture"], arr, atlas_src))
        if shrunk:
            rep.append({"level": "info", "msg": f"ย่อรูป {png_size(tex_bytes)[0]} -> {arr.shape[1]} px "
                                                f"(ประหยัดแรมการ์ดจอ — แก้ได้ที่ max_texture)"})
        if ctype(item.cat) == "skin":
            slim = cfg["model"] == "slim" or (cfg["model"] == "auto" and imaging.is_slim(arr))
        tex_out = imaging.png(arr)
    else:
        tex_out = tex_bytes
    overlay = False
    torso_skin = False                                  # สกินนี้วาดลำตัวไว้ -> ชิ้นหน้าอกที่ใช้สกินผู้เล่น ใช้ลายนี้แทน
    if ctype(item.cat) == "skin":
        rep.append({"level": "info", "msg": f"สกินแบบ{'แขนเล็ก (slim)' if slim else 'แขนปกติ (classic)'} · "
                                            f"{png_size(tex_out)[0]}px"})
        # สกินที่วาดไม่ครบตัว (แค่หัว / แค่ชุด) -> ใส่ทับสกินจริงแทน (ไม่งั้นส่วนที่ไม่ได้วาดจะล่องหน)
        parts = "all"
        if arr is not None:
            cov = imaging.skin_coverage(arr)
            torso_skin = cov.get("body", 0) >= 0.5
            overlay = cfg["mode"] == "overlay" or (cfg["mode"] == "auto" and min(cov.values()) < 0.5)
            if overlay:
                has_head = cov["head"] >= 0.5
                has_body = max(v for k, v in cov.items() if k != "head") >= 0.5
                if has_head and not has_body:
                    parts, res["cat"] = "head", first_cat_of("head", item.cat)
                elif has_body and not has_head:
                    parts, res["cat"] = "body", first_cat_of("body", item.cat)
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
        if ctype(item.cat) == "skin" and arr is not None:
            regions = imaging.detect_eyes(arr)
            if regions:
                rep.append({"level": "fix", "msg": f"บอทหาตาให้ {len(regions)} จุด (ปรับได้ในเว็บ แท็บ ตา)"})
        if not regions:
            rep.append({"level": "warn", "msg": "เปิดตาเรืองแสง/กระพริบตาแล้ว แต่ยังไม่ได้กำหนดตำแหน่งตา (เว็บ > แท็บ ตา)"})
    use_blink = eyes["blink"] and regions and arr is not None
    use_glow = eyes["glow"] and regions and arr is not None

    base = f"textures/{ns}/wardrobe/{item.id}"
    files = res["files"]
    files[f"{base}.png"] = tex_out
    render = {"tex": base, "slim": slim, "blink": None, "glow": None, "every": eyes["blink_every"],
              "time": eyes["blink_time"]}
    preview_tex = {"base": True}
    if use_blink:
        files[f"{base}_blink.png"] = imaging.png(imaging.blink_texture(arr, regions, skin=ctype(item.cat) == "skin"))
        render["blink"] = base + "_blink"
        preview_tex["blink"] = True
    if use_glow:
        gm = imaging.glow_mask(arr, regions, skin=ctype(item.cat) == "skin")
        files[f"{base}_glow.png"] = imaging.png(imaging.glow_texture(gm))
        res["glow_preview"] = imaging.png(gm)                   # ไว้โชว์ในเว็บ
        render["glow"] = base + "_glow"
        render["glow_a"] = round(max(0.05, eyes["glow_strength"] / 100), 2)   # ความสว่าง -> color.a
        preview_tex["glow"] = True
    res["_arr_regions"] = regions

    # ชุดแบบสกิน? ดูจากลูกบาศก์ที่วาง UV ตามตำแหน่งสกิน "ก่อน" ดันตามอก (ลูกบาศก์ที่ถูกดันกลายเป็น mesh แล้วดูไม่ได้)
    og_pre = AF.outfit_groups(bones, tw, th) if bones else []
    # 🍒 ช่องโมเดลอก: ชิ้นที่อยู่หน้าอก -> ดันออกไปอยู่บนผิวอก (ก่อนเขียนไฟล์โมเดล)
    bones_nc = copy.deepcopy(bones) if conf.get("_chest") and bones and (ctype(item.cat) != "skin" or overlay) else None
    # 🍒 ชุดในตู้ที่เป็นโมเดลอก -> แนะนำย้ายไปช่อง 🍒 (หมวด "อก" ในเมนู + ไอเทมอก)
    import chestfit as CF
    res["looks_chest"] = ctype(item.cat) != "skin" and CF.looks_like_chest([*(bones or []), *(skin_bones or [])])
    if res["looks_chest"]:
        rep.append({"level": "info", "msg": "🍒 ไฟล์นี้หน้าตาเป็นโมเดลอก — ถ้าจะใช้เป็นอก ให้ย้ายไปช่อง 🍒 โมเดลอก (กดปุ่มด้านล่าง): ได้ทั้งในตู้เสื้อผ้า หมวด อก และเป็นไอเทม \"อก ...\" ใส่ช่องเสื้อ · accessories ฟิตตามอกตอนใส่อกอยู่"})
    res["chest_fit"] = _chest_fit(item, cfg, conf, bones, skin_bones, name_map, tw, th, rep, overlay)

    # --- geometry ---
    geo_id = None
    if ctype(item.cat) != "skin" or overlay:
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
    render["torso_skin"] = torso_skin
    render["hide"] = cfg["hide_parts"]
    # ✨ เรืองแสงแบบเทมเพลต (ssr_tk81): วัสดุ entity_emissive_alpha — ตรงที่ลดความทึบในรูปจะเรืองแสง
    #    พิกเซลที่ใสหมดต้องเป็นสีดำ ไม่งั้นโผล่เป็นสีเทา (ทดสอบในเกมแล้ว) -> ในแพ็กทำให้ (ไฟล์ของผู้ใช้ไม่ถูกแก้)
    render["glow_alpha"] = False
    if cfg["glow_alpha"] and ctype(item.cat) != "skin" and arr is not None:
        semi = (arr[:, :, 3] > 0) & (arr[:, :, 3] < 255)
        clean = arr.copy()
        clean[clean[:, :, 3] == 0] = 0
        files[f"{base}.png"] = imaging.png(clean)
        render["glow_alpha"] = True
        rep.append({"level": "fix", "msg": f"✨ เรืองแสง: พิกเซลกึ่งใสในรูป {int(semi.sum())} จุดจะเรืองแสงในที่มืด"
                                           + ("" if semi.any() else " (ยังไม่มี: ลดความทึบตรงตาใน Blockbench)")})
    # 🍒 หน้าอกเด้ง (แบบ Figura squapi.bewb): หา bone + ย้ายจุดหมุนมาโคนอก ก่อนแตกโมเดลสกิน/โมเดลตามเกราะ
    chest_names = []
    res["chest"] = {"names": [], "why": ""}                 # ให้เว็บบอกว่าเจอหน้าอกไหม
    # ชิ้นที่ถูกดันไปอยู่บนผิวอก (ช่องโมเดลอก) นูนหน้าอกแล้ว ตัวหาอกอัตโนมัติจะนึกว่าเป็นอก -> ไม่ใส่อกเด้ง
    if ctype(item.cat) != "skin" and cfg["chest_bounce"]["enabled"] and (res.get("chest_fit") or {}).get("mode") != "wrap":
        fig = CB.figura_calls(item.folder)
        orig_of = (lambda n: rev_name(name_map, n)) if name_map else (lambda n: n)  # noqa: E731
        chest_names, why = CB.find([bones, skin_bones], orig_of, [n for n, _ in fig])
        if chest_names:
            for _, vals in fig:                                     # ค่าที่ใส่ไว้ใน squapi.bewb(...) ของไฟล์ .lua
                cfg["chest_bounce"] = CB.clean({**cfg["chest_bounce"], **vals})
            moved = CB.fix_pivots([bones, skin_bones], chest_names)
            res["chest"] = {"names": [orig_of(n) for n in chest_names], "why": why}
            c = cfg["chest_bounce"]
            rep.append({"level": "fix", "msg": f"🍒 หน้าอกเด้ง ({why}): {', '.join(orig_of(n) for n in chest_names)} · "
                                               f"แรง {c['bend']:g} แข็ง {c['stiff']:g} เด้ง {c['bounce']:g}"
                                               + (" · หายใจ" if c["idle"] else "")
                                               + (f" · ย้ายจุดหมุนมาโคนอก {len(moved)} ชิ้น" if moved else "")
                                               + " — ปิดได้ที่ chest_bounce"})
    # ส่วนของตัวที่ชุดนี้ "ใส่ทับ" (ตู้เสื้อผ้าชนะ: ใส่ชุดนี้ = ซ่อนส่วนเดียวกันของไอเทมเกราะ ไม่วาดทับกัน)
    #   เฉพาะหมวดชนิดหัว/ชุด (ผ้าคลุม/ปีก/อื่น ๆ ใส่คู่เกราะได้ตามปกติ) · ส่วนที่รูปใสทั้งช่อง (ไม่ได้วาด) ไม่นับ
    res["covers"] = []
    if ctype(res["cat"]) in ("head", "body"):
        from builder import _blank_skin_parts, parts_with_content
        cov = parts_with_content(bones or []) | parts_with_content(skin_bones or [])
        if bones and (ctype(item.cat) == "skin" or og_pre):
            cov -= _blank_skin_parts(tex_out)
        elif ctype(item.cat) != "skin":
            # ชุดที่เป็นโมเดล: นับว่า "ใส่ทับส่วนนั้น" เฉพาะตอนห่อรอบส่วนนั้นจริง (เสื้อ/แขนบาน/หมวกเต็มหัว)
            #   ของประดับเล็ก ๆ (โบว์ สร้อย ริบบิ้น) ไม่นับ — ผู้ใช้ 19 พ.ย. 2026: ใส่โบว์/ริบบิ้นในตู้แล้ว
            #   ไอเทมอก + ไอเทม accessories ส่วนลำตัวหายหมด (ตู้เสื้อผ้าชนะ ซ่อนส่วนเดียวกันของไอเทม)
            cov = {p for p in cov if wraps_part([*(bones or []), *(skin_bones or [])], p)}
        res["covers"] = sorted(cov)
    render["skin_geo"] = None
    render["skin_groups"] = None
    if skin_bones:
        if cfg["fit_body"]:                                # 🧩 หน้าอกไม่โผล่ทะลุ + ลายไม่ซ้อน
            pieces, moved = AF.fit_body(skin_bones)
            if pieces:
                rep.append({"level": "fix", "msg": f"🧩 หน้าอกพอดีตัว: {pieces} ชิ้น · ดึงจุดที่โผล่กลับเข้าตัว {moved} จุด · "
                                                   "ใช้ลายที่อยู่ข้างหลังหน้าอก (ไม่ซ้อน) — ปิดได้ที่ fit_body"})
        render["body_shape"] = AF.is_body_shape(skin_bones)
        if render["body_shape"]:
            rep.append({"level": "fix", "msg": "โมเดลเปลี่ยนทรงลำตัว -> ตอนใส่ ชุดแบบสกินที่ใส่ทับจะเอากล่องลำตัวออก ให้ทรงนี้ใช้ลายชุดแทน"})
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
                                               f"ใส่เกราะของเกมทับแล้วเปลี่ยนเป็นลายเกราะ ({', '.join(groups)}) · "
                                               "ใส่ไอเทมชุดแบบสกินอยู่ -> ใช้ลายชุดนั้น (เหมือนสกินแอดออน)"})
            tall = AF.stretched_limbs(skin_bones)
            if tall:
                rep.append({"level": "info", "msg": "📏 ชิ้นที่ใช้สกินยาวกว่าแขน/ขาปกติ ("
                                                    + ", ".join(f"{LIMB_TH.get(n, n)} ยาว {h:g} ช่อง" for n, h in tall)
                                                    + ") -> ลายแขน/ขา 12 ช่องของสกิน/ชุดถูกยืดตามความยาว "
                                                      "(ลายปลายแขนของชุดจะยาวขึ้นตาม — เป็นที่ลายของชุด ไม่ใช่เกม)"})
        else:
            files[f"models/entity/{ns}/wardrobe/{item.id}.skin.geo.json"] = one_geo(render["skin_geo"], skin_bones, 64, 64)
            rep.append({"level": "fix", "msg": "ชิ้นที่ไม่มีรูป -> ใช้สกินของผู้เล่นเอง (สีตามสกินที่ใส่อยู่)"})
    # ชุดที่มีรูปของตัวเองแบบวาดตามสกิน + มีชิ้นนูนออกนอกเกราะ (หน้าอก) -> แยกชิ้นนั้น ใส่เกราะ/ชุดทับแล้วเปลี่ยนเป็นลายของที่ทับ
    render["cover_groups"] = None
    pokes = AF.poke_bones(bones, None) if geo_id and ctype(item.cat) != "skin" and og_pre else {}
    if pokes and cfg["follow_armor"]:
        gdocs = files[f"models/entity/{ns}/wardrobe/{item.id}.geo.json"]["minecraft:geometry"]
        gdocs[0]["bones"] = AF.split_cover(bones, [n for lst in pokes.values() for n in lst])[0]
        groups = {}
        for g, names in pokes.items():
            only = AF.split_cover(bones, names)[1]
            pid = f"{geo_id}.cover_{g}"
            for i, b, w, h in ((pid, only, tw, th), (pid + "_a", AF.armor_copy(only, tw, th), 64, 32)):
                gdocs.append({"description": {"identifier": i, "texture_width": w, "texture_height": h,
                                             "visible_bounds_width": 3, "visible_bounds_height": 3,
                                             "visible_bounds_offset": [0, 1.5, 0]}, "bones": b})
            groups[g] = {"plain": pid, "armor": pid + "_a"}
        render["cover_groups"] = groups
        rep.append({"level": "fix", "msg": "ชิ้นที่นูนออกนอกเกราะ (" + ", ".join(pokes) + ") -> ใส่เกราะ/ชุดทับแล้วเปลี่ยนเป็นลายของที่ทับ (ไม่โผล่ทะลุ)"})
    # 🛡 ซ่อนเมื่อใส่เกราะ (armorhide.py) — หมวดชนิด "หลัง" (ผ้าคลุม/ปีก) อัตโนมัติ = แสดงเสมอ · สกิน HD ไม่ใช่ของประดับ
    res["armor_hide"], _ah_shown = ({}, [])
    if geo_id and ctype(item.cat) != "skin":
        _ah_orig = (lambda n: rev_name(name_map, n)) if name_map else (lambda n: n)  # noqa: E731
        res["armor_hide"], _ah_shown = AH.plan(bones, cfg.get("hide_under_armor", "auto"), _ah_orig,
                                               keep_all=ctype(item.cat) == "back")
        if _ah_shown:
            rep.append({"level": "fix", "msg": "🛡 ใส่เกราะทับแล้วซ่อน (อยู่ข้างในเกราะ): " + ", ".join(_ah_shown) + " — ตั้งได้ที่ \"ซ่อนเมื่อใส่เกราะ\" (อัตโนมัติ / ซ่อน / แสดงเสมอ)"})
    res["armor_hide_info"] = {"hidden": _ah_shown}
    # 🍒 ในเกมปิดอก/เปลี่ยนอกได้ (ตู้เสื้อผ้า หมวด "อก") -> ชุดที่ถูกดันตามอก มีอีกแบบ "ไม่มีอก" = ตำแหน่งเดิมในไฟล์
    #    ปิดอกแล้วชุดกลับที่เดิม ไม่ลอยห่างตัว (ผู้ใช้ 19 พ.ย. 2026)
    render["geo_nc"] = None
    cf = res.get("chest_fit") or {}
    if bones_nc is not None and geo_id and not render["cover_groups"] and cf.get("mode") == "wrap" and \
            any((cf.get("stat") or {}).get(k) for k in ("cubes", "moved", "points", "hair", "rigid")):
        w, h, off = G.bounds(bones_nc)
        files[f"models/entity/{ns}/wardrobe/{item.id}.geo.json"]["minecraft:geometry"].append(
            {"description": {"identifier": geo_id + ".nc", "texture_width": tw, "texture_height": th,
                             "visible_bounds_width": w, "visible_bounds_height": h, "visible_bounds_offset": off},
             "bones": bones_nc})
        render["geo_nc"] = geo_id + ".nc"
        render["geo_cv"] = {}
        for v, bv in sorted((cf.get("_variants") or {}).items()):        # แบบละอก (อกที่ไม่ใช่อกหลัก)
            w, h, off = G.bounds(bv)
            files[f"models/entity/{ns}/wardrobe/{item.id}.geo.json"]["minecraft:geometry"].append(
                {"description": {"identifier": f"{geo_id}.c{v}", "texture_width": tw, "texture_height": th,
                                 "visible_bounds_width": w, "visible_bounds_height": h, "visible_bounds_offset": off},
                 "bones": bv})
            render["geo_cv"][str(v)] = f"{geo_id}.c{v}"
    cf.pop("_variants", None)
    # ชุด/เกราะจากแอดออนอื่น (ระบุเอง) — รวมกับของไอเทม ตอนสร้างแอดออน
    from items import _follow_items
    res["outfit_ext"] = _follow_items(cfg["skin_follow_items"], lambda m: rep.append({"level": "warn", "msg": m}))
    if cfg["hide_parts"]:
        rep.append({"level": "fix", "msg": "ตอนใส่: ซ่อน" + " / ".join(HP.PARTS[p][0] for p in cfg["hide_parts"])
                                           + "ของตัวผู้เล่น (ถอดแล้วกลับมาเอง)"})
    sh = cfg["smooth_head"]
    render["smooth"] = sh if sh["enabled"] and ctype(item.cat) in SMOOTH_CATS else None
    if render["smooth"]:
        rep.append({"level": "fix", "msg": f"หัวสมูท: ทั้งหัวหันตาม {round(sh['strength'] * 100)}% · หน่วง {sh['delay']:g}"})
    res["render"] = render

    # --- อนิเมชั่น + ฟิสิกส์ ---
    valid = {b["name"] for b in bones}
    if ctype(item.cat) != "skin":
        raw, arep = A.load_animations(item.anims)
        rep.extend(arep)
        raw = A.merge_model_anims(raw, model_anims, rep)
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
            use, cond = A.play_condition(cfg["animations"].get(short, A.default_mode(data, short)))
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
        tpl = CP.world_fix(tpl, bones, name_map)          # รากพลิก 180° -> แกว่งทางเดียวกับผมเส้นอื่น
        for short, data in tpl:
            res["anims"][f"wd_{item.id}_aw_{short}"] = (f"animation.{ns}.wd.{item.id}.aw_{short}", data, None)
        if tpl:
            rep.append({"level": "fix", "msg": "ผมฟิสิกส์/ตากระพริบ จากอนิเมชั่นของเทมเพลตแอดออน (ssr_tk81) ตัวจริง: "
                                               + ", ".join(s for s, _ in tpl)})
        handled_new = {name_map[h] for h in handled}
        chains = [c for c in CP.find_chains(bones, lambda n: orig.get(n, n)) if c["links"] and c["root"] not in handled_new]
        chain_bones = {c["root"] for c in chains} | {l for c in chains for l in c["links"]} | handled_new
        res["chain"] = {"hair": len(chains), "links": sum(len(c["links"]) for c in chains), "blink": 0,
                        "template": sorted(handled)}
        # ผมฟิสิกส์ V3 คิดจากการหันหัว -> โซ่ที่ย้ายไปตามตัวแล้ว (ผ้าพันคอ/ริบบิ้น) ใช้แบบ V1 (แกว่งตามเดิน) แทน
        neck_chains = [c for c in chains if c["root"] in set(res.get("_neck_moved") or [])]
        if neck_chains and cfg["hair_physics"]["enabled"] and cfg["hair_physics"].get("version") == "v3":
            chains = [c for c in chains if c not in neck_chains]
            res["anims"][f"wd_{item.id}_aw_hair_neck"] = (f"animation.{ns}.wd.{item.id}.aw_hair_neck",
                                                          CP.hair_animation(neck_chains, cfg["hair_physics"]), None)
        if chains and cfg["hair_physics"]["enabled"] and cfg["hair_physics"].get("version") == "v3":
            import hairv3 as HV3
            hp = cfg["hair_physics"]
            # หัวสมูท: หัวที่เห็นหันตามมุมมองแค่ strength ส่วน -> ชดเชยก้ม/เงยเท่านั้น (เดิมชดเชยเต็ม ผมเลยทะลุตัวตอนก้ม)
            #   หัวสมูทหมุน bone head ของ "ทุกชุด" ที่ใส่ (ไม่ใช่แค่ชุดนี้) -> ใช้ค่าที่คิดทุกเฟรมจากชุดที่ใส่อยู่จริง
            #   (เดิมใช้ค่าของชุดนี้เอง: ผมอยู่ชุดสกิน แต่หัวสมูทมาจากชุดหัว -> ชดเชยเต็ม ผมทะลุตัวตอนก้ม)
            follow = sh["strength"] if render["smooth"] else 1.0
            anims, scr = HV3.hair_animation(chains, hp, f"v.aw_wd_{item.id}_h3_", sb, FOLLOW_VAR)
            for short, data in anims:
                res["anims"][f"wd_{item.id}_aw_{short}"] = (f"animation.{ns}.wd.{item.id}.aw_{short}", data, None)
            if scr:
                res["pre_scripts"] = HV3.player_pre(scr)
            rep.append({"level": "fix", "msg": f"ผมฟิสิกส์ V3 (ผมสไลซ์) สูตร {hp.get('style', 'v3').upper()}: {len(chains)} กลุ่ม "
                                               f"{res['chain']['links']} ปล้อง"
                                               + (f" · หน่วง {hp.get('lag', 1):g} · ย่อแล้วผมกางหลบตัว · ก้ม/เงยชดเชยตามหัวสมูทที่ใส่อยู่จริง"
                                                  f" (ชุดนี้เอง {round(follow * 100)}%)"
                                                  if hp.get("style", "v3") == "v3" else " · ย่อแล้วผมกางหลบตัว")})
        elif chains and cfg["hair_physics"]["enabled"]:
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
        look = SH.find_look(bones, lambda n: orig.get(n, n))
        res["chain"]["look"] = len(look)
        if look and cfg["eye_look"]["enabled"]:
            res["anims"][f"wd_{item.id}_aw_look"] = (f"animation.{ns}.wd.{item.id}.aw_look",
                                                     SH.look_animation(look, cfg["eye_look"]), None)
            rep.append({"level": "fix", "msg": f"ตามองตาม (แบบ Figura squapi.eye): {len(look)} ชิ้น"})
            chain_bones |= set(look)
        if chest_names:                                   # 🍒 หน้าอกเด้ง: หมุนตามค่าสปริงใน pre_animation
            P = f"v.aw_wd_{item.id}_bb_"
            res["chest_bounce"] = {"P": P, "cfg": cfg["chest_bounce"]}
            res["anims"][f"wd_{item.id}_aw_bewb"] = (f"animation.{ns}.wd.{item.id}.aw_bewb",
                                                     CB.animation(chest_names, P), None)
            chain_bones |= set(chest_names)               # ฟิสิกส์อัตโนมัติไม่ต้องแกว่งซ้ำ
        ph = cfg["physics"]
        if ph != "off":
            if ph == "auto":
                entries, why = _auto_physics(item, [(b["name"], orig[b["name"]]) for b in bones
                                                    if b["name"] not in chain_bones])
            else:
                entries, why = ph, "ฟิสิกส์ที่ตั้งเอง"
            # swingOnHead ของ Figura (ชิ้นที่ติดหัว): ใช้ตัวพอร์ต Figura (smoothhead.SwingHead) — แกว่งตามการ "หันหัว" + เดิน
            #   + ห้อยตามก้ม/เงยเท่าที่หัวที่เห็นหันจริง (หัวสมูท) / ของเดิม physics_animation แกว่งตามการหันตัวอย่างเดียว
            #   (หันแต่หัวด้วยเมาส์ ผมบนหัวไม่ขยับ — หัวสมูทยิ่งเห็นชัด)
            swing, rest, swing_src = [], [], []
            for e in entries if isinstance(entries, list) else []:
                b = name_map.get(str(e.get("bone", "")).lower())
                if e.get("on") == "head" and "head" in valid and b in valid and b != "head":
                    swing.append((b, float(e.get("dir", 180)), e.get("limits") or [-15, 5, -12, 12, -12, 12]))
                    swing_src.append(e)
                else:
                    rest.append(e)
            if swing:
                sw = SH.SwingHead(swing, P=f"v.aw_wd_{item.id}_sw_", state_bone="head",
                                  strength=cfg["physics_strength"], follow=FOLLOW_VAR)
                for k, a in sw.animations().items():              # ลำดับสำคัญ: yaw, spd, solve, hair
                    res["anims"][f"wd_{item.id}_sw_{k}"] = (f"animation.{ns}.wd.{item.id}.sw_{k}", a, None)
                rep.append({"level": "fix", "msg": f"{why}: ชิ้นที่ติดหัว {len(swing)} ชิ้น แบบ Figura swingOnHead "
                                                   "(หันหัว/เดิน/ก้มเงย ตามหัวสมูทที่ใส่อยู่)"})
                entries = rest
                # เว็บ (viewer.js) เล่น anim_time_update / ตัวแปรที่ตั้งในอนิเมชั่นไม่ได้ -> พรีวิวด้วยสูตรเดิมที่เว็บจำลองได้
                #   (bone/ขีดจำกัดเดียวกัน แกว่งตามท่าเดิน/หันในเว็บ) แสดงเป็นท่า "physics" ท่าเดียวเหมือนเดิม
                prev = physics_animation(swing_src, name_map, valid, cfg["physics_strength"])
                if prev:
                    res["preview_physics"] = prev
            anim = physics_animation(entries, name_map, valid, cfg["physics_strength"])
            if anim:
                pid = f"animation.{ns}.wd.{item.id}.physics"
                res["anims"][f"wd_{item.id}_physics"] = (pid, anim, None)
                rep.append({"level": "fix", "msg": f"{why}: แกว่ง {len(anim['bones'])} ชิ้น"})
            elif entries:
                rep.append({"level": "warn", "msg": "ฟิสิกส์: ไม่พบ bone ที่ระบุในโมเดล"})
    # พรีวิวในเว็บ: ซ่อนขั้นตอนภายในของ swingOnHead (sw_yaw/spd/solve/hair) ใช้ท่า "physics" ที่เว็บเล่นได้แทน
    pv_anims = {k[len(f'wd_{item.id}_'):]: v for k, v in res["anims"].items()}
    pv_anims = {k: v for k, v in pv_anims.items() if not k.startswith("sw_")}
    if res.get("preview_physics"):
        old = pv_anims.get("physics")
        bones_pv = {**(old[1]["bones"] if old else {}), **res["preview_physics"]["bones"]}
        pv_anims["physics"] = (None, {"loop": True, "bones": bones_pv}, old[2] if old else None)
    res["preview"] = {"bones": bones, "texture_width": tw if ctype(item.cat) != "skin" else 64,
                      "texture_height": th if ctype(item.cat) != "skin" else 64, "texture": True,
                      "animations": {k: v[1] for k, v in pv_anims.items()},
                      "anim_modes": {k: (v[2] or "always") for k, v in pv_anims.items()},
                      "cubes": G.count_cubes(bones), "bones_count": len(bones), "skin": ctype(item.cat) == "skin",
                      "overlay": overlay, "slim": slim, "regions": regions, "eyes": eyes, "textures": preview_tex,
                      "smooth_head": render["smooth"], "smooth_whole": True, "hide_parts": cfg["hide_parts"],
                      "skin_bones": skin_bones, "emissive": render["glow_alpha"], "cover": sorted(pokes),
                      # 🍒 โมเดลอก (วาดบนหุ่นในเว็บด้วย จะได้เห็นว่าชุดอยู่บนอกพอดีไหม) — ชุดที่มีอกของตัวเอง = ซ่อน
                      "chest_mesh": ((conf.get("_chest") or {}).get("preview")
                                     if (res.get("chest_fit") or {}).get("mode") != "own" else None)}

    # --- ไอคอนเมนู ---
    icon = None
    if item.icon and item.icon.exists():
        icon = item.icon.read_bytes()
    elif (DATA / "icons" / f"{ns}_{item.id}.png").exists():
        icon = (DATA / "icons" / f"{ns}_{item.id}.png").read_bytes()
    elif ctype(item.cat) == "skin" and arr is not None and ctype(res["cat"]) != "body":
        icon = imaging.png(imaging.face_icon(arr))
    if not icon or not png_size(icon):
        icon = fallback_icon("chest" if ctype(res["cat"]) in ("body", "back") else "helmet")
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


def worn_cond(r, ns, state):
    """molang: กำลังใส่ชุดในตู้ชิ้นนี้อยู่ไหม (ใช้เลขเดิมของชุด ไม่มีก็ออกเลขใหม่)"""
    m = state.setdefault("wardrobe_index", {}).setdefault(r["cat"], {})
    if r["id"] not in m:
        m[r["id"]] = max(m.values(), default=0) + 1
    return f"q.is_alive && q.property('{_prop(ns, r['cat'])}') == {m[r['id']]}"


def build(results, conf, state, bp, rp, write, hide=None, parts=None, outfits=None, ext_armor=None, fp_arms=None,
          bounce=None, smooth=None, chest_cat=None, persona=None):
    """เขียนไฟล์ตู้เสื้อผ้าลง bp/rp (write(path, content)) — คืน dict ข้อมูลสำหรับสคริปต์ หรือ None
    hide = เงื่อนไขซ่อนส่วนของตัว จากไอเทม {ส่วน: molang} -> รวมกับของตู้เสื้อผ้า คืนใน "hide_conds"
    parts = ชิ้นที่ใช้สกินผู้เล่นจากไอเทม [{"key","geo","tag","slot"}] (ไม่มีชุดในตู้ก็ยังทำ player ให้)
    outfits = ชุดแบบสกิน [{"item","slot","tex","groups"}] — ใส่อยู่ = ชิ้นสกินใช้ลายชุดนั้น (ก่อนลายเกราะของเกม)
    ext_armor = เกราะแอดออนอื่นแบบรูปเกราะ 64x32 — ต่อท้ายรายการเกราะของเกม
    chest_cat = 🍒 หมวด "อก" ในเมนู {"prop","name","options","icon","default","top","on"} (ไม่มีโมเดลอก = None)
    persona = รูปสำรอง (PNG bytes) ของชิ้นที่ใช้สกินผู้เล่น ตอนผู้เล่นใช้สกิน Character Creator / Marketplace (None = ไม่ใช้)"""
    outfits = outfits or []
    ns = conf["namespace"]
    ready = [r for r in results if r["status"] in ("ok", "warn") and r.get("render")]
    if not ready and not parts and not fp_arms and not bounce and not smooth:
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
    full_skins = [r for r in ready if ctype(r["cat"]) == "skin" and not r["render"].get("geo")]
    if any(not r["render"]["slim"] for r in full_skins):
        desc["geometry"]["aw_skin_classic"] = "geometry.humanoid.custom"
    if any(r["render"]["slim"] for r in full_skins):
        # แขนเล็ก: ใช้โมเดลของเราเอง (กระดูกชื่อเดียวกับของเกม แต่ไม่มี locator) — geometry.humanoid.customSlim ของเกม
        #   มี locator lead_hold ไม่ตรงกับตัวหลัก เกมฟ้อง error ใน content log ทุกครั้งที่โหลด (เจอในเกมจริง)
        sid = f"geometry.{ns}.wd_skin_slim"
        write(rp, f"models/entity/{ns}/wardrobe/_skin_slim.geo.json", {"format_version": "1.16.0", "minecraft:geometry": [
            {"description": {"identifier": sid, "texture_width": 64, "texture_height": 64, "visible_bounds_width": 3,
                             "visible_bounds_height": 3, "visible_bounds_offset": [0, 1.5, 0]},
             "bones": humanoid_bones(True)}]})
        desc["geometry"]["aw_skin_slim"] = sid

    pre = scripts.setdefault("pre_animation", [])
    if isinstance(pre, str):
        pre = [pre]
        scripts["pre_animation"] = pre
    pre.extend(PHYS_VARS)
    follow_at = len(pre)                              # FOLLOW_VAR ต้องมาก่อนตัวแปรสปริงผม (V2 ใช้ค่านี้)
    for r in ready:                                   # ผมฟิสิกส์ V3 สูตร V2: ตัวแปรสปริง (ตัวผู้เล่นจำ v.* ข้ามเฟรมได้)
        pre.extend(r.get("pre_scripts") or [])
    for r in ready:                                   # หน้าอกเด้ง (squapi.bewb): สปริงทุกเฟรม เฉพาะตอนใส่ชุดนั้น
        cb = r.get("chest_bounce")
        if cb:
            worn = f"q.is_alive && q.property('{_prop(ns, r['cat'])}') == {idx_map[r['cat']][r['id']]}"
            pre.extend(CB.pre_lines(cb["P"], cb["cfg"], worn))
    animate = scripts.setdefault("animate", [])
    rcs = {}
    entity_rcs = []
    tp_cond = "!variable.is_first_person && !variable.map_face_icon && !query.is_spectator && q.is_alive"

    skin_src = {"tex": "Texture.default"}            # รูปสกินผู้เล่น (เปลี่ยนเป็นสกิน HD ถ้ามีหมวดสกิน)
    # 🧍 สกิน Character Creator (Persona) / Marketplace: เกมไม่ส่งลายสกินให้โมเดลของแอดออน -> อก/ชิ้นที่ใช้สกินล่องหน
    #    (ผู้ใช้ 19 พ.ย. 2026: ใส่อกแล้วในเกมไม่เห็นอก — ใส่เกราะทองแล้วเห็นเพราะใช้ลายเกราะ) -> ใช้รูปสำรองแทน
    #    q.is_persona_or_premium_skin = ตัวเช็คเดียวกับที่เกมใช้เอง (render controller ของหน้าผู้เล่นในแผนที่)
    base_skin = "Texture.default"
    if persona:
        write(rp, f"textures/{ns}/wardrobe/_persona.png", persona)
        desc["textures"]["aw_persona"] = f"textures/{ns}/wardrobe/_persona"
        base_skin = "(q.is_persona_or_premium_skin ? Texture.aw_persona : Texture.default)"
        skin_src = {"tex": base_skin}

    # หัวสมูท: ทำงานได้ทีละชุดเท่านั้น (ใช้ตัวแปรชุดเดียวกัน) — ลำดับ: หมวดชนิดหัว (ตามลำดับในเมนู) ก่อน แล้วค่อยสกิน
    #   ใส่หลายชุดที่หัวสมูทพร้อมกัน = ใช้ของหมวดที่มาก่อน ไม่หมุนซ้ำสองรอบ
    prio = [c for c in CATS if ctype(c) == "head"] + [c for c in CATS if ctype(c) != "head"]
    smooth_conds = {c: [f"q.is_alive && q.property('{_prop(ns, c)}') == {idx_map[c][r['id']]}"
                        for r in by_cat.get(c, []) if r["render"].get("smooth")] for c in prio}

    def earlier_smooth(cat):
        out = []
        for c in prio:
            if c == cat:
                break
            out += smooth_conds[c]
        return out
    smooth_docs = {}
    follow_terms = []                                  # (เงื่อนไขชุดที่หัวสมูททำงาน, strength) -> FOLLOW_VAR

    cats_out = []
    armor_hide_groups = set()
    need_cv = False
    for cat in CATS:
        items = by_cat.get(cat, [])
        if not items:
            continue
        for r in items:
            sh = r["render"].get("smooth")
            if not sh:
                continue
            cond = f"q.is_alive && q.property('{_prop(ns, cat)}') == {idx_map[cat][r['id']]}"
            before = earlier_smooth(cat)
            if before:
                cond += f" && !({' || '.join(before)})"
            follow_terms.append((cond, sh["strength"]))
            # mode="entity": อนิเมชั่นอยู่ในตัวผู้เล่น มุมบวกกับ look_at_target ของเกม (ไม่ใช่ลูกของหัวแบบหมวก)
            head = SH.SmoothHead("head", sh["tilt"], sh["strength"], sh["delay"], P="v.aw_wsh_", mode="entity")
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
        nc_map, cv_map = {}, {}
        for r in items:
            i = m[r["id"]]
            rend = r["render"]
            tk = f"wd_{r['id']}"
            desc["textures"][tk] = rend["tex"]
            texs[i] = f"Texture.{tk}"
            blinks[i] = f"Texture.{tk}"
            if ctype(cat) == "skin" and not rend.get("geo"):
                geos[i] = "Geometry.aw_skin_slim" if rend["slim"] else "Geometry.aw_skin_classic"
            else:
                desc["geometry"][tk] = rend["geo"]
                geos[i] = f"Geometry.{tk}"
            if rend.get("geo_nc") and chest_cat and ctype(cat) != "skin":       # แบบไม่มีอก (ปิดอกในเกม)
                desc["geometry"][tk + "_nc"] = rend["geo_nc"]
                nc_map[i] = f"Geometry.{tk}_nc"
                for v, gid in (rend.get("geo_cv") or {}).items():               # แบบละอก
                    desc["geometry"][f"{tk}_c{v}"] = gid
                    cv_map.setdefault(int(v), {})[i] = f"Geometry.{tk}_c{v}"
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
            options.append({"value": i, "name": r["name"], "icon": r["icon"]})
        bl = f"v.aw_bl_{cat}"
        # q.is_alive กันไว้: ตอนเกมวาดตัวละครในเมนู (เช่นหน้าหยุดเกม) ไม่มีตัวละครจริง q.property จะฟ้อง error รัว ๆ ใน log
        sel = f"(q.is_alive ? q.property('{prop}') : 0)"
        if blink_terms:
            pre.append(f"{bl} = {' || '.join(blink_terms)};")
            tex_expr = f"{bl} ? Array.tb[{sel}] : Array.t[{sel}]"
            arrays = {"geometries": {"Array.g": geos}, "textures": {"Array.t": texs, "Array.tb": blinks}}
        else:                                   # ไม่มีชุดไหนกระพริบตา -> ไม่ต้องมีตัวแปร/รูปชุดที่สอง (ลดงานทุกเฟรม)
            bl = "0"
            tex_expr = f"Array.t[{sel}]"
            arrays = {"geometries": {"Array.g": geos}, "textures": {"Array.t": texs}}
        if ctype(cat) == "skin":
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
            # ชิ้นที่ใช้สกินผู้เล่น (อก 🍒 / ชิ้นไม่มีรูป): ถ้าใส่สกิน HD อยู่ ใช้รูปสกิน HD นั้นแทน
            #   เต็มตัว = ใช้เสมอ · แบบใส่ทับ = ใช้เมื่อสกินนั้นวาดลำตัวไว้ (torso_skin) — 18 พ.ย. 2026: แบบใส่ทับเคยตกไปใช้สกินเกม
            use = [r for r in items if not r["render"].get("overlay") or r["render"].get("torso_skin")]
            if use:
                ps = ["Texture.default"] * (top + 1)
                for r in use:
                    ps[m[r["id"]]] = f"Texture.wd_{r['id']}"
                tex = f"Array.ps[{sel}]"
                if base_skin != "Texture.default":           # ไม่ได้ใส่สกิน HD -> สกินจริง (หรือรูปสำรองของ Character Creator)
                    hd = " || ".join(f"{sel} == {m[r['id']]}" for r in use)
                    tex = f"(({hd}) ? Array.ps[{sel}] : {base_skin})"
                skin_src = {"arrays": {"textures": {"Array.ps": ps}}, "tex": tex}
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
            geo_expr = f"Array.g[{sel}]"
            if nc_map:                                   # ปิดอกในเกม (หมวด อก = ไม่ใส่) -> ใช้แบบไม่มีอก
                arrays["geometries"]["Array.gn"] = [nc_map.get(i, g) for i, g in enumerate(geos)]
                pick = f"Array.g[{sel}]"
                for v in sorted(cv_map, reverse=True):                          # อกแบบอื่น -> แบบที่ดันตามอกนั้น
                    arrays["geometries"][f"Array.gc{v}"] = [cv_map[v].get(i, g) for i, g in enumerate(geos)]
                    pick = f"(v.aw_cv == {v} ? Array.gc{v}[{sel}] : {pick})"
                geo_expr = f"(v.aw_cv == 0) ? Array.gn[{sel}] : {pick}"
                need_cv = True
            rcs[rid] = {"arrays": arrays, "geometry": geo_expr, "materials": mat, "textures": [tex_expr]}
            # 🛡 ชุดที่ใส่อยู่ + ใส่เกราะทับส่วนนั้น -> group นั้นหาย (accessories อยู่ข้างในเกราะ)
            vis = {}
            for r in items:
                for bone, g in (r.get("armor_hide") or {}).items():
                    vis.setdefault(bone, []).append((m[r["id"]], g))
            if vis:
                armor_hide_groups.update(g for lst in vis.values() for _, g in lst)
                rcs[rid]["part_visibility"] = [{"*": True}] + [
                    {bone: "!(" + " || ".join(f"({sel} == {i} && {AH.var(g)} > 0)" for i, g in lst) + ")"}
                    for bone, lst in vis.items()]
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
    # หัวสมูทของ "ไอเทมชุด" ที่ไม่มี bone head (เสื้อ/กางเกง/รองเท้า/...): หมุนทั้งหัวของตัวผู้เล่นแบบเดียวกับตู้เสื้อผ้า
    #   ใช้ตัวแปรชุดเดียวกัน (v.aw_wsh_) -> ทำงานทีละชุด: ชุดในตู้ที่เปิดหัวสมูทมาก่อน แล้วค่อยไอเทม (ตามลำดับ)
    used = [c for cat in prio for c in smooth_conds[cat]]
    for s in smooth or []:
        worn = f"q.is_alive && q.equipped_item_any_tag('{s['slot']}', '{s['tag']}')"
        cond = worn + (f" && !({' || '.join(used)})" if used else "")
        used.append(worn)
        sh = s["sh"]
        follow_terms.append((cond, sh["strength"]))
        head = SH.SmoothHead("head", sh["tilt"], sh["strength"], sh["delay"], P="v.aw_wsh_", mode="entity")
        for k, a in head.animations().items():           # ลำดับสำคัญ: state_x, state_y, solve, head
            aid = f"animation.{ns}.{s['id']}.ish_{k}"
            desc["animations"][f"aw_ish_{s['id']}_{k}"] = aid
            animate.append({f"aw_ish_{s['id']}_{k}": cond})
            smooth_docs[aid] = a
    pre.insert(follow_at, follow_pre(follow_terms))    # ผมฟิสิกส์ V2/V3 ทุกชุดใช้ชดเชยก้ม/เงยตามหัวสมูทที่ใส่อยู่จริง

    # สกิน HD ที่ "วาดแค่ชุด" (ย้ายไปหมวดชุด เช่นสกิน 512 ที่ไม่มีหัว) ก็ให้ชิ้นที่ใช้สกินผู้เล่นใช้ลายนั้นด้วย
    #   ลำดับ: ชุดที่เป็นสกิน (ถ้าใส่) > สกิน HD เต็มตัว (ถ้าใส่) > สกินจริงของผู้เล่น
    #   (หมวดชนิดชุดมีหลายหมวด: ใช้หมวดแรกที่มีสกินแบบนี้)
    bcat = next((c for c in CATS if ctype(c) == "body"
                 and any(r["render"].get("torso_skin") for r in by_cat.get(c, []))), None)
    body_skins = [r for r in by_cat.get(bcat, []) if r["render"].get("torso_skin")] if bcat else []
    if body_skins:
        sel_b = f"q.property('{_prop(ns, bcat)}')"
        top_b = max(idx_map[bcat].values())
        psb = ["Texture.default"] * (top_b + 1)
        for r in body_skins:
            psb[idx_map[bcat][r["id"]]] = f"Texture.wd_{r['id']}"
        pre.append("v.aw_psb = q.is_alive && (" + " || ".join(f"{sel_b} == {idx_map[bcat][r['id']]}"
                                                               for r in body_skins) + ");")
        arrs = dict((skin_src.get("arrays") or {}).get("textures", {}))
        arrs["Array.psb"] = psb
        skin_src = {"arrays": {"textures": arrs}, "tex": f"(v.aw_psb ? Array.psb[{sel_b}] : {skin_src['tex']})"}

    # ชิ้นที่ไม่มีรูป (ใน Blockbench) -> วาดบนตัวผู้เล่นด้วยสกินของเขาเอง ตอนใส่ของชิ้นนั้น
    #   ไอเทม: เช็ค tag ในช่องเกราะ / ตู้เสื้อผ้า: เช็คว่ากำลังใส่ชุดนั้น
    #   own = รูปของตัวเองตอนไม่มีอะไรทับ (ชิ้นนูนของชุดที่มีรูป) / None = ใช้สกินผู้เล่น
    #   p["cond"] = เงื่อนไขของตัวเอง (🍒 ช่องโมเดลอก: วาดตลอด ยกเว้นตอนใส่ชิ้นที่มีอกของตัวเอง)
    #   p["own"] = รูปของตัวเอง แทนสกินผู้เล่น (🍒 ช่องโมเดลอกที่ตั้ง "texture": "own")
    every = []
    for p in parts or []:
        own_ref = None
        if p.get("own"):
            desc["textures"][p["key"] + "_own"] = p["own"]
            own_ref = f"Texture.{p['key']}_own"
        every.append((p["key"], p["geo"], p.get("groups"),
                      p.get("cond") or f"q.equipped_item_any_tag('{p['slot']}', '{p['tag']}')", own_ref))
    for r in ready:
        worn = f"q.is_alive && q.property('{_prop(ns, r['cat'])}') == {idx_map[r['cat']][r['id']]}"
        if r["render"].get("skin_geo"):
            every.append((f"aw_wsk_{r['id']}", r["render"]["skin_geo"], r["render"].get("skin_groups"), worn, None))
        if r["render"].get("cover_groups"):
            every.append((f"aw_wcv_{r['id']}", None, r["render"]["cover_groups"], worn, f"Texture.wd_{r['id']}"))
    ar_groups = set()
    for key, geo, groups, cond, own in every:
        if groups:
            # เปลี่ยนตามเกราะ: แต่ละกลุ่ม (อก/ขา/หัว) = โมเดลสกิน + โมเดลลายเกราะ เลือกตามเกราะที่ใส่อยู่ช่องนั้น
            for g, ids in groups.items():
                desc["geometry"][f"{key}_{g}"] = ids["plain"]
                desc["geometry"][f"{key}_{g}_a"] = ids["armor"]
                var = AF.var_name(g)
                tex_arrays = {"Array.ar": AF.array_textures(g, ext_armor)}
                if skin_src.get("arrays") and not own:
                    tex_arrays.update(skin_src["arrays"].get("textures", {}))
                tex = f"{var} > 0 ? Array.ar[{var}] : {own or skin_src['tex']}"
                # ชิ้นที่ใช้สกินผู้เล่น (รวมของตู้เสื้อผ้า) = เหมือนสกินแอดออน: ใส่ชุดแบบสกินอยู่ -> ใช้ลายชุดนั้น
                #   (ผู้ใช้ยืนยัน 7 พ.ย. 2026: แขนเสื้อในตู้ต้องเปลี่ยนตามชุด/เกราะที่ใส่ เหมือนสกิน)
                ofs = [o for o in outfits if g in o["groups"]]
                if ofs:                                  # ใส่ชุดแบบสกินอยู่ -> ใช้ลายชุดนั้น (ก่อนเกราะของเกม/สกิน)
                    ov = AF.outfit_var(g)
                    tex_arrays[f"Array.ok_{g}"] = ["Texture.default"] + [f"Texture.aw_ok_{g}_{i}" for i in range(1, len(ofs) + 1)]
                    tex = f"{ov} > 0 ? Array.ok_{g}[{ov}] : ({tex})"
                rid = f"controller.render.{ns}.{key}_{g}"
                rcs[rid] = {"arrays": {"textures": tex_arrays},
                            "geometry": f"{var} > 0 ? Geometry.{key}_{g}_a : Geometry.{key}_{g}",
                            "materials": [{"*": "Material.default"}],
                            "textures": [tex],
                            "color": AF.color_expr(g)}
                entity_rcs.append({rid: f"{tp_cond} && ({cond})"})
                ar_groups.add(g)
            continue
        desc["geometry"][key] = geo
        rid = f"controller.render.{ns}.{key}"
        rc = {"geometry": f"Geometry.{key}", "materials": [{"*": "Material.default"}],
              "textures": [own or skin_src["tex"]]}
        if skin_src.get("arrays") and not own:
            rc["arrays"] = skin_src["arrays"]
        rcs[rid] = rc
        entity_rcs.append({rid: f"{tp_cond} && ({cond})"})
    for g in sorted(ar_groups):
        ofs = [o for o in outfits if g in o["groups"]]
        if ofs:
            pre.extend(AF.outfit_pre(g, ofs))
            for i, o in enumerate(ofs, 1):
                desc["textures"][f"aw_ok_{g}_{i}"] = o["tex"]
            # ใส่ชุดแบบสกินอยู่ = ไม่ใช้ลายเกราะของเกม (ชุดอยู่ช่องเดียวกับเกราะ ใส่พร้อมกันไม่ได้อยู่แล้ว แต่กันไว้)
            pre.append(f"{AF.var_name(g)} = {AF.outfit_var(g)} > 0 ? 0 : {AF.index_expr(g, ext_armor)};")
        else:
            pre.append(f"{AF.var_name(g)} = {AF.index_expr(g, ext_armor)};")
    desc["textures"].update(AF.texture_defs(ar_groups, ext_armor))
    pre.extend(AH.pre_lines(armor_hide_groups, ext_armor))      # 🛡 เลขเกราะที่ทับแต่ละส่วน (0 = ไม่ได้ใส่)
    if chest_cat and chest_cat.get("cv_pre"):
        pre.insert(0, chest_cat["cv_pre"])                       # 🍒 ตอนนี้ใส่อกแบบไหน (ชุดในตู้เลือกแบบตามนี้)

    # 🖐 แขนของชุด (ไอเทมเกราะ) ในมุมบุคคลที่ 1: เกมไม่วาด attachable ในมุมนี้ -> ตัวผู้เล่นวาดโมเดลของชุดเอง
    #   ก๊อปตัวควบคุมมุม 1 ของเกม (โชว์แขนตามเงื่อนไขเดิม: มือว่าง/ถือแผนที่) แล้วเปลี่ยนเป็นโมเดล+รูปของชุด
    #   ชุดที่ซ่อนแขน (hide_parts: arms) -> ไม่วาดแขนสกินในมุม 1 เหลือแต่แขนโมเดล
    fp_src = van["player.render_controllers.json"]["render_controllers"].get("controller.render.player.first_person")
    hide_skin_fp = []
    if fp_arms and fp_src:
        desc["materials"]["aw_fp"] = "entity_alphatest"
        for a in fp_arms:
            desc["geometry"][a["key"]] = a["geo"]
            desc["textures"][a["key"]] = a["tex"]
            rc = copy.deepcopy(fp_src)
            rc.pop("arrays", None)
            rc["geometry"] = f"Geometry.{a['key']}"
            rc["textures"] = [f"Texture.{a['key']}"]
            rc["materials"] = [{"*": "Material.aw_fp"}]
            vis = [{"*": False}]
            for e in fp_src.get("part_visibility", []):       # เงื่อนไขของแขนแต่ละข้าง ใช้กับทุก bone ในแขนนั้น
                if isinstance(e, dict):
                    for bone, when in e.items():
                        for name in a["bones"].get(bone, []):
                            vis.append({name: when})
            rc["part_visibility"] = vis
            rid = f"controller.render.{ns}.{a['key']}"
            rcs[rid] = rc
            worn = f"q.equipped_item_any_tag('{a['slot']}', '{a['tag']}')"
            entity_rcs.append({rid: f"variable.is_first_person && !query.is_spectator && {worn}"})
            if a.get("hide_skin"):
                hide_skin_fp.append(worn)
    if hide_skin_fp:
        cond = " || ".join(hide_skin_fp)
        for e in desc.get("render_controllers", []) + entity_rcs:
            if isinstance(e, dict):
                for k in list(e):
                    if k == "controller.render.player.first_person" or k.endswith(".wd_skin_first_person"):
                        e[k] = f"({e[k]}) && !({cond})"

    # ใส่ตัวควบคุมของเราก่อนตัว map (ตัวสุดท้ายของเกม)
    lst = desc.setdefault("render_controllers", [])
    lst.extend(entity_rcs)
    # 🍒 หน้าอกเด้งของไอเทมชุด (ใส่ช่องไหนก็ได้): สปริงคิดที่ตัวผู้เล่น (ค่าเดียวใช้ร่วมกันทั้งตัว)
    #   - ชิ้นอกที่มีรูป (อยู่ใน attachable ของไอเทม) อ่านค่าผ่าน c.owning_entity-> (ต้องประกาศตัวแปรเป็น public)
    #   - ชิ้นอกที่ใช้สกินผู้เล่น/ลายชุด (วาดบนตัวผู้เล่น aw_sk_) หมุนด้วยอนิเมชั่นของตัวผู้เล่นเอง -> เด้งพร้อมกัน
    for b in bounce or []:
        worn = f"q.equipped_item_any_tag('{b['slot']}', '{b['tag']}')"
        pre.extend(CB.pre_lines(b["P"], b["cfg"], worn))
        scripts.setdefault("variables", {})[b["P"].replace("v.", "variable.", 1) + "pos"] = "public"
        if b.get("skin_names"):
            key = f"aw_cbi_{b['id']}"
            aid = f"animation.{ns}.{b['id']}.cbi_skin"
            desc["animations"][key] = aid
            animate.append({key: worn})
            smooth_docs[aid] = CB.animation(b["skin_names"], b["P"])
    _drop_unused_vars(pre, desc, rcs, ready, smooth_docs)
    write(rp, "entity/player.entity.json", ent)
    write(rp, f"render_controllers/{ns}_wardrobe.render_controllers.json",
          {"format_version": "1.8.0", "render_controllers": rcs})
    anim_doc = dict(smooth_docs)
    for r in ready:
        for key, (aid, data, cond) in r["anims"].items():
            anim_doc[aid] = data
    if anim_doc:
        write(rp, f"animations/{ns}_wardrobe.animation.json", {"format_version": "1.8.0", "animations": anim_doc})

    # 🍒 หมวด "อก" (โมเดลอกหลายแบบ / ปิดอก) — ต่อท้าย (ลำดับหมวดเดิมไม่เปลี่ยน: /scriptevent ใช้ลำดับ)
    chest_default = {}
    if chest_cat and chest_cat.get("options"):
        cats_out.append({"id": chest_cat["id"], "prop": chest_cat["prop"], "name": chest_cat["name"],
                         "options": chest_cat["options"], "icon": chest_cat["icon"]})
        chest_default[chest_cat["prop"]] = chest_cat.get("default") or 0
    # BP: player + property ของแต่ละหมวด (ไม่มีชุดในตู้ = ไม่ต้องแก้ player ฝั่ง BP)
    if cats_out:
        bpe = copy.deepcopy(van["player.bp.json"])
        d = bpe["minecraft:entity"]["description"]
        props = d.setdefault("properties", {})
        for c in cats_out:
            top = (max(chest_cat.get("top") or 1, 1) if chest_cat and c["prop"] == chest_cat["prop"]
                   else max(idx_map[c["id"]].values()))
            props[c["prop"]] = {"type": "int", "range": [0, max(1, top)], "default": chest_default.get(c["prop"], 0),
                                "client_sync": True}
        write(bp, "entities/player.json", bpe)
    return {"ns": ns, "title": f"ตู้เสื้อผ้า {conf['addon_name']}", "item": f"{ns}:wardrobe",
            "categories": cats_out, "hide_conds": hide}


def item_json(conf):
    ns = conf["namespace"]
    return {"format_version": conf["item_format_version"], "minecraft:item": {
        "description": {"identifier": f"{ns}:wardrobe", "menu_category": {"category": "equipment"}},
        "components": {"minecraft:icon": f"{ns}_wardrobe", "minecraft:display_name": {"value": "ตู้เสื้อผ้า"},
                       "minecraft:max_stack_size": 1, "minecraft:glint": True,
                       "minecraft:hover_text_color": "light_purple",
                       "minecraft:use_modifiers": {"use_duration": 0.1, "movement_modifier": 1.0},
                       f"{ns}:wardrobe_menu": {}}}}
