# -*- coding: utf-8 -*-
"""ดึงความรู้จาก bedrock-samples ของ Mojang (อ่านอย่างเดียว)

  vanilla.json   ← เสียง/พาร์ติเคิล/รูป/ไอคอน/เอนทิตี้/บล็อก/ไอเทม/เอฟเฟกต์/อนิเมชัน/geometry (JSON ธรรมดา อ่านได้ครบ)
                   รวมกับของที่ดึงจากเกมที่ติดตั้ง (extract_vanilla.py) ถ้ามี
  commands.json  ← ชื่อคำสั่ง /... ทั้งหมด + รูปแบบ (ใช้ตรวจ step "command")
  schemas/       ← JSON schema ทางการของ item / entity / client entity / attachable ตามเวอร์ชัน
  templates/vanilla/ ← player.json, player.entity.json, render controller, animation controller ของผู้เล่น
  docs/*.txt     ← เอกสารทางการ (Addons/Entities/Molang/Particles...) แปลงเป็นข้อความให้ AI ค้นแบบออฟไลน์

    python agent\\knowledge\\extract_samples.py [โฟลเดอร์ bedrock-samples]
"""
from __future__ import annotations

import html
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core import jsonc  # noqa: E402

DEFAULT = Path(r"E:\bedrock-samples-v1.26.40.27-preview-full")
TEMPLATES = HERE.parent / "templates" / "vanilla"


def names(file: Path, key="data_items") -> list[str]:
    d = jsonc.try_load(file) or {}
    return [x.get("name") for x in d.get(key, []) if x.get("name")]


def main(root: Path):
    rp, bp, meta = root / "resource_pack", root / "behavior_pack", root / "metadata"
    v = {k: set() for k in ("sounds", "particles", "textures", "item_icons", "entities", "blocks", "items",
                            "effects", "animations", "geometries", "fogs", "item_groups")}
    sd = jsonc.try_load(rp / "sounds" / "sound_definitions.json") or {}
    v["sounds"] |= set((sd.get("sound_definitions") or sd).keys())
    for f in (rp / "particles").glob("*.json"):
        try:
            v["particles"].add(jsonc.load(f)["particle_effect"]["description"]["identifier"])
        except Exception:
            pass
    for f in (rp / "textures").rglob("*"):
        if f.suffix.lower() in (".png", ".tga", ".jpg"):
            v["textures"].add(f.relative_to(rp).with_suffix("").as_posix())
    it = jsonc.try_load(rp / "textures" / "item_texture.json") or {}
    v["item_icons"] |= set((it.get("texture_data") or {}).keys())
    for f in (rp / "animations").glob("*.json"):
        d = jsonc.try_load(f) or {}
        v["animations"] |= set((d.get("animations") or {}).keys())
    for f in (rp / "models").rglob("*.json"):
        d = jsonc.try_load(f) or {}
        if isinstance(d.get("minecraft:geometry"), list):
            v["geometries"] |= {(g.get("description") or {}).get("identifier") for g in d["minecraft:geometry"]} - {None}
        v["geometries"] |= {k.split(":")[0] for k in d if isinstance(k, str) and k.startswith("geometry.")}
    for f in (rp / "fogs").glob("*.json") if (rp / "fogs").is_dir() else []:
        d = jsonc.try_load(f) or {}
        fid = ((d.get("minecraft:fog_settings") or {}).get("description") or {}).get("identifier")
        if fid:
            v["fogs"].add(fid)
    # กลุ่มในหน้าสร้างสรรค์ (menu_category.group) — ชื่อจาก texts/en_US.lang เช่น itemGroup.name.sword
    lang = rp / "texts" / "en_US.lang"
    if lang.is_file():
        v["item_groups"] |= set(re.findall(r"^(itemGroup\.name\.\w+)=", lang.read_text(encoding="utf-8", errors="replace"), re.M))
    vm = meta / "vanilladata_modules"
    v["entities"] |= set(names(vm / "mojang-entities.json"))
    v["blocks"] |= set(names(vm / "mojang-blocks.json"))
    v["items"] |= set(names(vm / "mojang-items.json"))
    v["effects"] |= {n.replace("minecraft:", "") for n in names(vm / "mojang-effects.json")}

    # รวมกับที่ดึงจากเกมจริงในเครื่อง (เวอร์ชันเกมอาจใหม่กว่า samples)
    old = jsonc.try_load(HERE / "vanilla.json") or {}
    for k, val in old.items():
        if isinstance(val, list) and k in v:
            v[k] |= set(val)
    res = {k: sorted(x for x in val if x) for k, val in v.items()}
    res["game_version"] = old.get("game_version")
    res["samples"] = str(root)
    (HERE / "vanilla.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")

    # ---------- คำสั่ง ----------
    cm = jsonc.try_load(meta / "command_modules" / "mojang-commands.json") or {}
    cmds = {}
    for c in cm.get("commands", []):
        forms = []
        for ov in c.get("overloads", [])[:6]:
            forms.append(" ".join(("[" if p.get("is_optional") else "<") + p["name"] + ("]" if p.get("is_optional") else ">")
                                  for p in ov.get("params", [])))
        cmds[c["name"]] = {"description": c.get("description"), "aliases": [a.get("name") if isinstance(a, dict) else a for a in c.get("aliases", [])],
                           "permission": c.get("permission_level"), "forms": forms}
    (HERE / "commands.json").write_text(json.dumps(cmds, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---------- schema ----------
    sdst = HERE / "schemas"
    if sdst.exists():
        shutil.rmtree(sdst)
    for part in ("server/item", "server/item_components", "server/item_common", "server/entity", "client/entity", "client/particles"):
        src = meta / "json_schemas" / part
        if src.is_dir():
            shutil.copytree(src, sdst / part)

    # ---------- แม่แบบผู้เล่น ----------
    TEMPLATES.mkdir(parents=True, exist_ok=True)
    copied = []
    for src in (bp / "entities" / "player.json", rp / "entity" / "player.entity.json",
                rp / "render_controllers" / "player.render_controllers.json",
                rp / "animation_controllers" / "player.animation_controllers.json",
                rp / "animations" / "player.animation.json", rp / "animations" / "player_firstperson.animation.json",
                rp / "models" / "entity" / "player.geo.json"):
        if src.is_file():
            shutil.copyfile(src, TEMPLATES / src.name)
            copied.append(src.name)

    # ---------- เอกสาร → ข้อความ (ให้ค้นแบบออฟไลน์) ----------
    ddst = HERE / "docs"
    ddst.mkdir(exist_ok=True)
    for f in (root / "documentation").glob("*.html"):
        t = f.read_text(encoding="utf-8", errors="replace")
        t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S | re.I)
        t = re.sub(r"<br\s*/?>|</(p|div|h\d|li|tr)>", "\n", t, flags=re.I)
        t = re.sub(r"<td[^>]*>", " | ", t, flags=re.I)
        t = re.sub(r"<[^>]+>", "", t)
        t = html.unescape(t)
        t = re.sub(r"[ \t]+", " ", t)
        t = re.sub(r"\n\s*\n+", "\n", t)
        (ddst / (f.stem.replace(" ", "_") + ".txt")).write_text(t.strip(), encoding="utf-8")

    print("vanilla:", {k: len(val) for k, val in res.items() if isinstance(val, list)})
    print("คำสั่ง:", len(cmds), "| schema:", sum(1 for _ in sdst.rglob("*.json")), "ไฟล์ | แม่แบบ:", copied,
          "| เอกสาร:", len(list(ddst.glob("*.txt"))))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT)
