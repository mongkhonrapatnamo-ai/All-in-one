# -*- coding: utf-8 -*-
"""อ่านไฟล์ที่ผู้ใช้โยนเข้ามา แล้วสรุปว่า "มันคืออะไร" ให้ AI กับตัวสร้างใช้

ไม่ให้ AI เดาจากชื่อไฟล์อย่างเดียว — เปิดไฟล์จริงดู:
  png            ขนาดกี่ px (ไอคอน 16/32 หรือเท็กซ์เจอร์โมเดล)
  .geo.json      ชื่อ geometry, ขนาดเท็กซ์เจอร์ที่โมเดลต้องการ, ชื่อ bone ทั้งหมด → เดาว่าใส่ตรงไหน
  .animation     ชื่ออนิเมชั่น, bone ที่ขยับ, ยาวกี่วิ, วนไหม
  .particle      identifier + รูปที่ใช้
  เสียง          ogg/wav/fsb
"""
from __future__ import annotations

import re
from pathlib import Path

from . import jsonc

ROLES = {
    "icon": "ไอคอนไอเทม (รูปในช่องกระเป๋า)",
    "texture": "เท็กซ์เจอร์ของโมเดล",
    "model": "โมเดล (.geo.json)",
    "animation": "อนิเมชั่น",
    "particle": "พาร์ติเคิล",
    "particle_texture": "รูปของพาร์ติเคิล",
    "sound": "เสียง",
    "pack_icon": "รูปหน้าแพ็ก",
    "script": "สคริปต์ (.js) ให้ AI ดูเป็นตัวอย่าง",
    "reference": "ไฟล์อ้างอิง (ให้ AI อ่านเฉย ๆ)",
    "ignore": "ไม่ใช้",
}

# bone ของโครงผู้เล่น vanilla — ใช้เดาว่าโมเดลนี้ติดตรงไหน
PLAYER_BONES = {
    "root", "waist", "body", "head", "hat", "helmet", "rightArm", "leftArm", "rightLeg", "leftLeg",
    "rightItem", "leftItem", "rightSleeve", "leftSleeve", "rightPants", "leftPants", "jacket",
    "bodyArmor", "leftArmArmor", "rightArmArmor", "leftLegging", "rightLegging", "leftBoot", "rightBoot",
    "belt", "cape", "rightSock", "leftSock",
}


def _png_size(path: Path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        pass
    try:
        with open(path, "rb") as f:
            head = f.read(24)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
    except Exception:
        pass
    return None


def _geo_info(data) -> list[dict]:
    geos = []
    if isinstance(data, dict) and isinstance(data.get("minecraft:geometry"), list):
        for g in data["minecraft:geometry"]:
            d = g.get("description", {})
            bones = g.get("bones", []) or []
            names = [b.get("name") for b in bones if b.get("name")]
            parents = {b.get("name"): b.get("parent") for b in bones}
            cubes = sum(len(b.get("cubes", []) or []) for b in bones)
            geos.append({
                "identifier": d.get("identifier"),
                "texture_width": d.get("texture_width", 64),
                "texture_height": d.get("texture_height", 64),
                "bones": names[:80],
                "bone_count": len(names),
                "roots": [n for n in names if not parents.get(n)],
                "cubes": cubes,
                "poly_mesh": any("poly_mesh" in b for b in bones),
            })
    else:  # รูปแบบเก่า 1.8/1.10  {"geometry.x": {...}}
        for k, v in (data or {}).items():
            if isinstance(k, str) and k.startswith("geometry.") and isinstance(v, dict):
                bones = v.get("bones", []) or []
                names = [b.get("name") for b in bones if b.get("name")]
                geos.append({
                    "identifier": k.split(":")[0],
                    "texture_width": v.get("texturewidth", 64),
                    "texture_height": v.get("textureheight", 64),
                    "bones": names[:80], "bone_count": len(names),
                    "roots": [b.get("name") for b in bones if not b.get("parent")],
                    "cubes": sum(len(b.get("cubes", []) or []) for b in bones),
                    "poly_mesh": False, "legacy": True,
                })
    return geos


def guess_attach(geo: dict) -> str:
    """ดูชื่อ bone แล้วเดาว่าโมเดลนี้ควรติดตรงไหนของตัว"""
    names = {n.lower() for n in geo.get("bones", [])}
    raw = set(geo.get("bones", []))
    player_like = len(raw & PLAYER_BONES)
    if {"rightitem", "leftitem"} & names and player_like <= 3:
        return "hand"
    if player_like >= 5:
        return "full_body"          # โมเดลทั้งตัว (ชุด/สกิน)
    if any(n in names for n in ("head", "helmet", "hat")) and player_like <= 3:
        return "head"
    if any(n in names for n in ("leftleg", "rightleg")) and not ({"body", "head"} & names):
        return "feet_or_legs"
    if "body" in names and player_like <= 3:
        return "chest"
    return "hand_or_unknown"


def _anim_info(data) -> list[dict]:
    out = []
    for name, a in ((data or {}).get("animations") or {}).items():
        if not isinstance(a, dict):
            continue
        bones = list((a.get("bones") or {}).keys())
        out.append({
            "name": name,
            "loop": a.get("loop", False),
            "length": a.get("animation_length"),
            "bones": bones[:40],
            "player_bones": [b for b in bones if b in PLAYER_BONES],
        })
    return out


def _particle_info(data) -> dict:
    pe = (data or {}).get("particle_effect") or {}
    desc = pe.get("description") or {}
    return {
        "identifier": desc.get("identifier"),
        "texture": ((desc.get("basic_render_parameters") or {}).get("texture")),
        "material": ((desc.get("basic_render_parameters") or {}).get("material")),
    }


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9_]+", "_", (text or "").lower()).strip("_")
    return s or "item"


def analyze(path: Path) -> dict:
    """คืน dict: kind, role (เดา), info, summary (ข้อความสั้นให้ AI อ่าน)"""
    path = Path(path)
    name = path.name
    low = name.lower()
    ext = path.suffix.lower()
    info: dict = {}
    kind, role = "unknown", "reference"

    if ext in (".png", ".tga", ".jpg", ".jpeg"):
        kind = "image"
        size = _png_size(path) if ext == ".png" else None
        info["size"] = list(size) if size else None
        w, h = size or (0, 0)
        if "pack_icon" in low:
            role = "pack_icon"
        elif "particle" in low or "fx" in low.split("_"):
            role = "particle_texture"
        elif "icon" in low or (size and w <= 32 and h <= 32):
            role = "icon"
        else:
            role = "texture"
    elif ext in (".ogg", ".wav", ".fsb", ".mp3"):
        kind, role = "sound", "sound"
    elif ext == ".js":
        kind, role = "script", "script"
    elif ext == ".json":
        data = jsonc.try_load(path)
        if data is None:
            kind, role = "broken_json", "ignore"
            info["error"] = "อ่าน JSON ไม่ได้"
        elif isinstance(data, dict) and ("minecraft:geometry" in data or any(
                isinstance(k, str) and k.startswith("geometry.") for k in data)):
            kind, role = "geometry", "model"
            info["geometries"] = _geo_info(data)
            for g in info["geometries"]:
                g["attach_guess"] = guess_attach(g)
        elif isinstance(data, dict) and "animations" in data:
            kind, role = "animation", "animation"
            info["animations"] = _anim_info(data)
        elif isinstance(data, dict) and "animation_controllers" in data:
            kind, role = "animation_controller", "reference"
            info["controllers"] = list((data.get("animation_controllers") or {}).keys())
        elif isinstance(data, dict) and "particle_effect" in data:
            kind, role = "particle", "particle"
            info.update(_particle_info(data))
        elif isinstance(data, dict) and "minecraft:item" in data:
            kind, role = "item", "reference"
            it = data["minecraft:item"]
            comps = it.get("components") or {}
            info["identifier"] = ((it.get("description") or {}).get("identifier"))
            dn = comps.get("minecraft:display_name")
            info["display_name"] = dn.get("value") if isinstance(dn, dict) else dn
            dmg = comps.get("minecraft:damage")
            info["damage"] = dmg.get("value") if isinstance(dmg, dict) else dmg
            wear = comps.get("minecraft:wearable")
            info["slot"] = wear.get("slot") if isinstance(wear, dict) else None
            info["components"] = list(comps.keys())[:20]
        elif isinstance(data, dict) and "minecraft:attachable" in data:
            kind, role = "attachable", "reference"
        elif isinstance(data, dict) and "render_controllers" in data:
            kind, role = "render_controller", "reference"
        else:
            kind, role = "json", "reference"
    elif ext in (".lang", ".txt", ".md"):
        kind, role = "text", "reference"

    return {"name": name, "kind": kind, "role": role, "info": info, "summary": summarize(name, kind, info)}


def summarize(name: str, kind: str, info: dict) -> str:
    if kind == "image":
        s = info.get("size")
        return f"{name}: รูป {s[0]}x{s[1]} px" if s else f"{name}: รูป"
    if kind == "geometry":
        parts = []
        for g in info.get("geometries", []):
            parts.append(f"{g['identifier']} (tex {g['texture_width']}x{g['texture_height']}, "
                         f"{g['bone_count']} bones: {', '.join(g['bones'][:12])}"
                         f"{'...' if g['bone_count'] > 12 else ''}; น่าจะติดที่ {g['attach_guess']})")
        return f"{name}: โมเดล " + "; ".join(parts)
    if kind == "animation":
        parts = [f"{a['name']} ({'วน' if a['loop'] else 'ครั้งเดียว'}"
                 f"{', ' + str(a['length']) + 's' if a.get('length') else ''}; bones: {', '.join(a['bones'][:8])})"
                 for a in info.get("animations", [])]
        return f"{name}: อนิเมชั่น " + "; ".join(parts)
    if kind == "particle":
        return f"{name}: พาร์ติเคิล {info.get('identifier')} (รูป {info.get('texture')})"
    if kind == "sound":
        return f"{name}: ไฟล์เสียง"
    if kind == "item":
        bits = [f"ไอเทม {info.get('identifier')}"]
        if info.get("display_name"):
            bits.append(f"ชื่อ {info['display_name']}")
        if info.get("damage"):
            bits.append(f"ดาเมจ {info['damage']}")
        if info.get("slot"):
            bits.append(f"ใส่ที่ {info['slot']}")
        return f"{name}: " + " · ".join(bits) + (f" (คอมโพเนนต์: {', '.join(c.replace('minecraft:', '') for c in info.get('components', []))})" if info.get("components") else "")
    return f"{name}: {kind}"
