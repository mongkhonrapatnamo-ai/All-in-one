# -*- coding: utf-8 -*-
"""
validate_pack.py — ตรวจแพ็ก (BP + RP) แบบทั่วไป ใช้กับแพ็กหลัก / ตู้เสื้อผ้า / แพ็กแยกอาวุธ  (21 ต.ค. 2026)
  JSON อ่านได้ทุกไฟล์ / JS ผ่าน node --check / import สคริปต์ชี้ไฟล์ที่มี / ลาย particle + ไฟล์เสียงมีจริง /
  identifier ไม่ซ้ำ (animation / particle / geometry / RC / entity / attachable / item) /
  player.entity.json: alias ท่า (ของแพ็ก) / geometry / RC / texture ที่อ้างมีจริง / ไอเทม BP มีไอคอนใน item_texture
  python tools/validate_pack.py <แพ็ก> [--quiet]   -> exit 1 ถ้ามีปัญหา
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import jsonc  # noqa: E402

VANILLA_ANIM = re.compile(r"^(animation|controller\.animation)\.(humanoid|player|persona|bat|bow|crossbow|trident|spear|shield|spyglass|"
                          r"goat_horn|brush|armor|crossbow|first_person|rabbit|fishing|map)\b")


def load_all(root):
    out, bad = {}, []
    for f in root.rglob("*.json"):
        if any(part.startswith("_backup") for part in f.relative_to(root).parts):   # (24 ต.ค.) โปรแกรมตู้สำรองไว้ในโฟลเดอร์ตู้ (นอก BP/RP ไม่เข้าแพ็ก)
            continue
        try:
            out[f] = jsonc.load(str(f))
        except Exception as e:  # noqa: BLE001
            bad.append(f"{f.relative_to(root)}: {str(e)[:80]}")
    return out, bad


def main(argv):
    root = Path(argv[0])
    quiet = "--quiet" in argv
    rp, bp = root / "RP", root / "BP"
    probs = []
    J, bad = load_all(root)
    probs += [f"JSON: {b}" for b in bad]
    # JS
    js = list((bp / "scripts").rglob("*.js")) if (bp / "scripts").exists() else []
    for f in js:
        r = subprocess.run(["node", "--check", str(f)], stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if r.returncode:
            probs.append(f"JS syntax: {f.relative_to(root)}")
        for spec in re.findall(r'''(?:from|import)\s*["'](\.{1,2}/[^"']+)["']''', f.read_text(encoding="utf-8")):
            t = (f.parent / spec)
            if not (t.exists() or t.with_suffix(".js").exists() or Path(str(t) + ".js").exists()):
                probs.append(f"import: {f.relative_to(root)} -> {spec}")
    # ids
    ids = {}

    def reg(kind, i, f):
        ids.setdefault((kind, i), []).append(f)
    for f, d in J.items():
        if not isinstance(d, dict):
            continue
        if f.is_relative_to(rp / "animations"):
            for k in (d.get("animations") or {}):
                reg("animation", k, f)
        if f.is_relative_to(rp / "animation_controllers") or f.is_relative_to(bp / "animation_controllers"):
            side = "rp" if f.is_relative_to(rp) else "bp"
            for k in (d.get("animation_controllers") or {}):
                reg("ac-" + side, k, f)
        if "particle_effect" in d:
            reg("particle", d["particle_effect"]["description"]["identifier"], f)
            t = d["particle_effect"]["description"].get("basic_render_parameters", {}).get("texture", "")
            if t.startswith("textures/") and not any((rp / (t + e)).exists() for e in (".png", ".tga")):
                probs.append(f"particle texture: {f.name} -> {t}")
        if "minecraft:geometry" in d:
            for g in d["minecraft:geometry"]:
                reg("geometry", g["description"]["identifier"], f)
        if f.is_relative_to(rp / "render_controllers"):
            for k in (d.get("render_controllers") or {}):
                reg("rc", k, f)
        if "minecraft:client_entity" in d:
            reg("client_entity", d["minecraft:client_entity"]["description"]["identifier"], f)
        if "minecraft:attachable" in d:
            reg("attachable", f.name, f)
        if "minecraft:entity" in d:
            reg("entity", d["minecraft:entity"]["description"]["identifier"], f)
        if "minecraft:item" in d and f.is_relative_to(bp):
            reg("item", d["minecraft:item"]["description"]["identifier"], f)
    for (kind, i), fs in ids.items():
        if len(fs) > 1:
            probs.append(f"ซ้ำ {kind} {i}: " + ", ".join(str(x.relative_to(root)) for x in fs))
    have = {k: {i for (kk, i) in ids if kk == k} for k in ("animation", "ac-rp", "geometry", "rc", "particle")}
    # sounds
    sd_p = rp / "sounds/sound_definitions.json"
    if sd_p.exists():
        sd = jsonc.load(str(sd_p)).get("sound_definitions", {})
        for k, v in sd.items():
            for s in v.get("sounds", []):
                n = s.get("name") if isinstance(s, dict) else s
                if n and n.startswith("sounds/") and not any((rp / (n + e)).exists() for e in (".ogg", ".wav", ".fsb", ".mp3")):
                    if any(seg in n for seg in ("/mb/",)) or not n.startswith(("sounds/random", "sounds/mob", "sounds/step")):
                        probs.append(f"sound file: {k} -> {n}")
    # player.entity.json
    # (24 ต.ค.) เอาไฟล์ใต้ RP/ ก่อน (โปรแกรมตู้สำรอง player.entity.json ไว้ใน _backup_capacity ของโฟลเดอร์ตู้ด้วย)
    pes = [f for f, d in J.items() if isinstance(d, dict) and d.get("minecraft:client_entity", {}).get("description", {}).get("identifier") == "minecraft:player"]
    pe = next((f for f in pes if rp in f.parents), pes[0] if pes else None)
    if pe:
        desc = J[pe]["minecraft:client_entity"]["description"]
        for alias, aid in (desc.get("animations") or {}).items():
            if aid.startswith("controller.animation."):
                ok = aid in have["ac-rp"] or VANILLA_ANIM.match(aid)
            else:
                ok = aid in have["animation"] or VANILLA_ANIM.match(aid)
            if not ok and ("mb" in aid or "Epic_Fight" in aid):
                probs.append(f"player alias {alias} -> {aid} ไม่มี")
        for k, g in (desc.get("geometry") or {}).items():
            if g not in have["geometry"] and not g.startswith("geometry.humanoid") and not g.startswith("geometry.cape") and "mb" in g:
                probs.append(f"player geometry {k} -> {g} ไม่มี")
        rc_defs = {}
        for f, d in J.items():
            if rp in f.parents and isinstance(d, dict) and isinstance(d.get("render_controllers"), dict):
                rc_defs.update(d["render_controllers"])
        for x in desc.get("render_controllers", []):
            n = next(iter(x)) if isinstance(x, dict) else x
            if n.startswith("controller.render.mb_") and n not in have["rc"]:
                probs.append(f"player RC {n} ไม่มี")
            # (24 ต.ค.) Geometry.X / Texture.X / Material.X ใน RC ต้องมีใน description — ไม่มี = ตัวผู้เล่นหายทั้งตัว
            #   (โปรแกรมตู้แทรกชื่อโมเดลเกราะหลุดออกนอกก้อน "geometry" แล้วผู้ใช้เจอตัวหายเหลือแต่หัว)
            rc_txt = json.dumps(rc_defs.get(n, {}), ensure_ascii=False)
            for kind, key in (("Geometry", "geometry"), ("Texture", "textures"), ("Material", "materials")):
                for ref in sorted(set(re.findall(kind + r"\.([A-Za-z0-9_]+)", rc_txt))):
                    if ref != "default" and ref not in (desc.get(key) or {}):
                        probs.append(f"player RC {n}: {kind}.{ref} ไม่มีใน {key} ของ player.entity.json")
        stray = [k for k in desc if k not in ("identifier", "min_engine_version", "materials", "textures", "geometry", "animations",
                                               "animation_controllers", "scripts", "render_controllers", "particle_effects",
                                               "sound_effects", "enable_attachables", "spawn_egg", "locators", "hide_armor",
                                               "queryable_geometry")]
        if stray:
            probs.append(f"player.entity.json: key หลุดนอกก้อน (อยู่ชั้น description) {stray[:6]}")
        for k, t in (desc.get("textures") or {}).items():
            if t.startswith("textures/") and "mb" in k and not any((rp / (t + e)).exists() for e in (".png", ".tga")):
                probs.append(f"player texture {k} -> {t} ไม่มี")
        for k, p in (desc.get("particle_effects") or {}).items():
            if p.startswith("mb:") or p.startswith("shadow:"):
                if p not in have["particle"]:
                    probs.append(f"player particle {k} -> {p} ไม่มี")
    # ไอคอนไอเทม
    it_p = rp / "textures/item_texture.json"
    if it_p.exists():
        td = jsonc.load(str(it_p)).get("texture_data", {})
        for (kind, i), fs in ids.items():
            if kind != "item" or not i.startswith("mb:"):
                continue
            comp = J[fs[0]]["minecraft:item"].get("components", {})
            icon = comp.get("minecraft:icon")
            icon = icon.get("texture") if isinstance(icon, dict) else icon
            if icon and icon not in td:
                probs.append(f"item {i}: ไอคอน {icon} ไม่มีใน item_texture")
    n_js = len(js)
    if not quiet or probs:
        print(f"{root.name}: JSON {len(J)} / JS {n_js} / ids {len(ids)} — ปัญหา {len(probs)}")
    for p in probs[:60]:
        print("   ", p)
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
