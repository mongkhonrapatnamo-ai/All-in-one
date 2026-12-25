# -*- coding: utf-8 -*-
"""ดึงรายชื่อของ vanilla จากเกมที่ติดตั้งอยู่ (อ่านอย่างเดียว)

ไฟล์ของเกมอัดไว้ใน __brarchive (core/brarchive.py แกะได้)
  - บางไฟล์เป็น JSON ธรรมดา (sound_definitions, blocks.json, contents.json) → อ่านได้ครบ
  - ส่วนใหญ่เป็น "MCB" (JSON แบบไบนารีที่ต้องมี schema ถึงจะแกะได้) → ดึงเฉพาะชื่อ/identifier
    จากตารางข้อความหัวไฟล์ ซึ่งพอสำหรับเช็คว่า "มีของชิ้นนี้ใน vanilla ไหม"

ได้: เสียง · พาร์ติเคิล · path รูป · ไอคอนไอเทม · id เอนทิตี้ · บล็อก · ชื่ออนิเมชัน · ชื่อ geometry

    python agent\\knowledge\\extract_vanilla.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core import brarchive, jsonc  # noqa: E402

GAME = Path(r"C:\XboxGames\Minecraft for Windows\Content\data")
RX = {
    "particle": re.compile(rb"minecraft:[a-z0-9_]+"),
    "entity": re.compile(rb"minecraft:[a-z0-9_]+"),
    "animation": re.compile(rb"animation\.[a-z0-9_.]+"),
    "geometry": re.compile(rb"geometry\.[a-z0-9_.]+"),
}


def vanilla_packs(kind: str) -> list[Path]:
    base = GAME / kind
    return sorted([p for p in base.iterdir() if p.is_dir() and p.name.startswith("vanilla")]) if base.is_dir() else []


def archives(pack: Path):
    """ทุก .brarchive ใต้ __brarchive → (โฟลเดอร์ตรรกะ, {ชื่อไฟล์: bytes})"""
    root = pack / "__brarchive"
    if not root.is_dir():
        return
    for f in root.rglob("*.brarchive"):
        rel = f.relative_to(root)
        folder = (rel.parent / rel.stem).as_posix()
        try:
            yield folder, brarchive.read(f)
        except Exception:
            continue


def as_json(raw: bytes):
    if raw[:4] == b"\x7fMCB":
        return None
    try:
        return jsonc.loads(raw.decode("utf-8", "replace"))
    except Exception:
        return None


def main():
    if not GAME.is_dir():
        print("ไม่เจอโฟลเดอร์เกม — ข้าม")
        return
    out = {k: set() for k in ("sounds", "particles", "textures", "item_icons", "entities", "blocks", "animations", "geometries")}
    for rp in vanilla_packs("resource_packs"):
        cj = jsonc.try_load(rp / "contents.json")
        for e in (cj or {}).get("content", []) if isinstance(cj, dict) else []:
            p = e.get("path", "")
            if p.startswith("textures/") and p.lower().endswith((".png", ".tga", ".jpg")):
                out["textures"].add(p.rsplit(".", 1)[0])
        bj = jsonc.try_load(rp / "blocks.json")
        if isinstance(bj, dict):
            out["blocks"] |= {k for k in bj if k != "format_version"}
        for folder, files in archives(rp):
            for name, raw in files.items():
                if folder.endswith("sounds") and name == "sound_definitions.json":
                    d = as_json(raw)
                    if isinstance(d, dict):
                        out["sounds"] |= set((d.get("sound_definitions") or d).keys())
                elif folder.endswith("particles"):
                    m = RX["particle"].search(raw)
                    if m:
                        out["particles"].add(m.group().decode())
                elif folder.endswith("textures") and name == "item_texture.json":
                    d = as_json(raw)
                    if isinstance(d, dict):
                        out["item_icons"] |= set((d.get("texture_data") or {}).keys())
                elif folder.endswith("entity") and name.endswith(".entity.json"):
                    # ไฟล์ฝั่ง RP ตั้งชื่อตามเอนทิตี้ (zombie.entity.json, armor_stand.v1.0.entity.json)
                    base = name[: -len(".entity.json")].split(".v")[0]
                    out["entities"].add(f"minecraft:{base}")
                elif folder.endswith("animations"):
                    out["animations"] |= {m.decode() for m in RX["animation"].findall(raw)}
                elif folder.endswith("models") or "models/" in folder:
                    out["geometries"] |= {m.decode() for m in RX["geometry"].findall(raw)}
    for extra in ("minecraft:lightning_bolt", "minecraft:player", "minecraft:item", "minecraft:xp_orb", "minecraft:tnt",
                  "minecraft:evocation_fang", "minecraft:wind_charge_projectile", "minecraft:fireball", "minecraft:small_fireball"):
        out["entities"].add(extra)
    res ={k: sorted(v) for k, v in out.items()}
    res["game_data"] = str(GAME)
    res["game_version"] = sorted((p.name for p in vanilla_packs("resource_packs")), key=lambda n: [int(x) for x in re.findall(r"\d+", n)] or [0])[-1]
    (HERE / "vanilla.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    print("vanilla:", {k: len(v) for k, v in res.items() if isinstance(v, list)}, "| เกม:", res["game_version"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
