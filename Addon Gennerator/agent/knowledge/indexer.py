# -*- coding: utf-8 -*-
"""ศึกษาแอดออนใน Project moon (อ่านอย่างเดียว ห้ามเขียนอะไรกลับไปในนั้น)

สิ่งที่เก็บออกมาเป็นความรู้ให้ AI + ตัวตรวจ:
  - แพ็กทั้งหมด (ตัดตัวซ้ำ/แบ็กอัปออกด้วย hash เนื้อหา)
  - ไอเทม: format_version, คอมโพเนนต์ที่ใช้จริง (นับความถี่), menu_category
  - attachable: material, render controller, binding, แอนิเมชันถือ + โมเดลที่คู่กัน
  - สคริปต์: เวอร์ชัน @minecraft/server, event ที่ subscribe, เสียง/พาร์ติเคิล/เอฟเฟกต์ที่เรียก
  - ตัวอย่างสกิลจริง (ชื่อฟังก์ชัน + ตัวเลข) ให้ AI ดูเป็นแนว

    python agent\\knowledge\\indexer.py      → เขียน agent\\knowledge\\index.json + learned.md
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core import jsonc  # noqa: E402
from core.config import load as load_config  # noqa: E402

SKIP_DIRS = {"node_modules", ".git", "__pycache__"}


def file_hash(p: Path) -> str:
    h = hashlib.md5()
    with open(p, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def find_packs(root: Path):
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        if "manifest.json" in fn:
            m = jsonc.try_load(Path(dp) / "manifest.json")
            if isinstance(m, dict):
                yield Path(dp), m


def pack_signature(pack: Path) -> str:
    """ลายนิ้วมือของแพ็ก ใช้ตัดแพ็กที่ copy ซ้ำ (backup / Copy (2) ...)"""
    h = hashlib.md5()
    for dp, dn, fn in sorted(os.walk(pack)):
        dn.sort()
        for f in sorted(fn):
            if f.lower().endswith((".json", ".js")):
                p = Path(dp) / f
                h.update(str(p.relative_to(pack)).encode())
                h.update(file_hash(p).encode())
    return h.hexdigest()


RX_SOUND = re.compile(r"""playSound\(\s*["']([\w.:\-]+)["']""")
RX_SOUND2 = re.compile(r"""sound\([^,]+,\s*["']([\w.:\-]+)["']""")
RX_PARTICLE = re.compile(r"""(?:spawnParticle|particle|particleRing|particleLine)\([^"']*["']([\w:.\-]+)["']""")
RX_EFFECT = re.compile(r"""(?:addEffect|effect|applyFx)\([^"']*["']([a-z_]+)["']""")
RX_EVENT = re.compile(r"""(world|system)\.(afterEvents|beforeEvents)\.(\w+)""")
RX_FUNC = re.compile(r"""^(?:export\s+)?function\s+(\w+)\s*\(""", re.M)


def index(root: Path) -> dict:
    seen = {}
    packs = []
    items, attach, scripts = [], [], []
    comp_count = collections.Counter()
    comp_by_fmt = collections.defaultdict(collections.Counter)
    sounds, particles, effects, events = (collections.Counter() for _ in range(4))
    server_versions = collections.Counter()
    hold_pairs = []
    vanilla_player_json = None

    for pack, man in find_packs(root):
        sig = pack_signature(pack)
        if sig in seen:
            continue
        seen[sig] = str(pack)
        header = man.get("header") or {}
        mods = [m.get("type") for m in man.get("modules", []) if isinstance(m, dict)]
        deps = {d.get("module_name"): d.get("version") for d in man.get("dependencies", [])
                if isinstance(d, dict) and d.get("module_name")}
        for k, v in deps.items():
            if k == "@minecraft/server":
                server_versions[str(v)] += 1
        rel = str(pack.relative_to(root))
        packs.append({"path": rel, "name": header.get("name"), "modules": mods, "script_deps": deps,
                      "min_engine": header.get("min_engine_version")})

        # ---------- items ----------
        for f in (pack / "items").rglob("*.json") if (pack / "items").is_dir() else []:
            d = jsonc.try_load(f)
            if not isinstance(d, dict) or "minecraft:item" not in d:
                continue
            it = d["minecraft:item"]
            comps = list((it.get("components") or {}).keys())
            fmt = str(d.get("format_version"))
            for c in comps:
                comp_count[c] += 1
                comp_by_fmt[fmt][c] += 1
            items.append({"pack": rel, "file": str(f.relative_to(pack)), "format": fmt,
                          "identifier": (it.get("description") or {}).get("identifier"),
                          "menu_category": (it.get("description") or {}).get("menu_category"),
                          "components": comps})

        # ---------- attachables (+ แอนิเมชันถือที่ใช้คู่กัน) ----------
        adir = pack / "attachables"
        if adir.is_dir():
            anims_all = {}
            for af in (pack / "animations").rglob("*.json") if (pack / "animations").is_dir() else []:
                ad = jsonc.try_load(af)
                for n, a in ((ad or {}).get("animations") or {}).items():
                    anims_all[n] = a
            geos = {}
            mdir = pack / "models"
            for gf in mdir.rglob("*.json") if mdir.is_dir() else []:
                gd = jsonc.try_load(gf)
                for g in (gd or {}).get("minecraft:geometry", []) if isinstance(gd, dict) else []:
                    ident = (g.get("description") or {}).get("identifier")
                    bones = g.get("bones") or []
                    geos[ident] = {"roots": [b.get("name") for b in bones if not b.get("parent")],
                                   "bones": [b.get("name") for b in bones][:20]}
            for f in adir.rglob("*.json"):
                d = jsonc.try_load(f)
                if not isinstance(d, dict) or "minecraft:attachable" not in d:
                    continue
                desc = d["minecraft:attachable"].get("description") or {}
                geo_id = (desc.get("geometry") or {}).get("default")
                entry = {"pack": rel, "file": str(f.relative_to(pack)), "identifier": desc.get("identifier"),
                         "materials": desc.get("materials"), "render_controllers": desc.get("render_controllers"),
                         "binding": (desc.get("item") or {}) or desc.get("binding"),
                         "geometry": geo_id, "geo": geos.get(geo_id),
                         "animations": desc.get("animations"), "animate": (desc.get("scripts") or {}).get("animate"),
                         "parent_setup": (desc.get("scripts") or {}).get("parent_setup")}
                attach.append(entry)
                for key, anim_name in (desc.get("animations") or {}).items():
                    if "hold" in key and anim_name in anims_all:
                        hold_pairs.append({"pack": rel, "item": desc.get("identifier"), "key": key,
                                           "animation": anims_all[anim_name], "geo": geos.get(geo_id)})

        # ---------- scripts ----------
        sdir = pack / "scripts"
        if sdir.is_dir():
            for f in sdir.rglob("*.js"):
                try:
                    t = f.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    continue
                for rx, ctr in ((RX_SOUND, sounds), (RX_SOUND2, sounds), (RX_PARTICLE, particles), (RX_EFFECT, effects)):
                    for m in rx.findall(t):
                        ctr[m] += 1
                for m in RX_EVENT.findall(t):
                    events[f"{m[0]}.{m[1]}.{m[2]}"] += 1
                scripts.append({"pack": rel, "file": str(f.relative_to(pack)), "bytes": len(t),
                                "functions": RX_FUNC.findall(t)[:60],
                                "server": deps.get("@minecraft/server")})

        # ---------- player.json ที่ใช้งานได้จริง (ใหม่สุด) เก็บไว้เป็นแม่แบบตู้เสื้อผ้า ----------
        pj = pack / "entities" / "player.json"
        if pj.is_file():
            d = jsonc.try_load(pj)
            if isinstance(d, dict):
                fmt = str(d.get("format_version"))
                if vanilla_player_json is None or fmt > vanilla_player_json[0]:
                    vanilla_player_json = (fmt, str(pj))

    return {
        "root": str(root),
        "packs": packs,
        "items": items,
        "attachables": attach,
        "scripts": scripts,
        "hold_pairs": hold_pairs[:40],
        "stats": {
            "item_components": comp_count.most_common(),
            "item_components_by_format": {k: v.most_common() for k, v in comp_by_fmt.items()},
            "sounds": sounds.most_common(200),
            "particles": particles.most_common(200),
            "effects": effects.most_common(),
            "events": events.most_common(),
            "server_versions": server_versions.most_common(),
        },
        "player_json": vanilla_player_json,
    }


def write_learned(ix: dict, out: Path) -> None:
    s = ix["stats"]
    lines = [
        "# ความรู้ที่เรียนจาก Project moon (สร้างอัตโนมัติ — อย่าแก้มือ)",
        f"แพ็กไม่ซ้ำ: {len(ix['packs'])} · ไอเทม: {len(ix['items'])} · attachable: {len(ix['attachables'])}"
        f" · สคริปต์: {len(ix['scripts'])}",
        "",
        "## คอมโพเนนต์ไอเทมที่ใช้จริง (มากไปน้อย)",
        ", ".join(f"{c} ×{n}" for c, n in s["item_components"][:40]),
        "",
        "## @minecraft/server ที่ใช้", ", ".join(f"{v} ×{n}" for v, n in s["server_versions"]),
        "",
        "## event ที่สคริปต์ใช้", ", ".join(f"{e} ×{n}" for e, n in s["events"][:40]),
        "",
        "## เสียงที่ใช้ในสกิลจริง", ", ".join(f"{e}" for e, _ in s["sounds"][:80]),
        "",
        "## พาร์ติเคิลที่เรียกจากสคริปต์", ", ".join(f"{e}" for e, _ in s["particles"][:80]),
        "",
        "## เอฟเฟกต์ที่ใช้", ", ".join(f"{e} ×{n}" for e, n in s["effects"]),
        "",
        "## ไอเทมถือ + แอนิเมชันถือ (ตัวอย่าง)",
    ]
    for hp in ix["hold_pairs"][:12]:
        bones = hp["animation"].get("bones") or {}
        lines.append(f"- {hp['item']} [{hp['key']}] geo roots={hp['geo'] and hp['geo']['roots']} "
                     f"anim={json.dumps(bones, ensure_ascii=False)[:220]}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cfg = load_config()
    root = Path(sys.argv[1] if len(sys.argv) > 1 else cfg["examples_root"])
    ix = index(root)
    (HERE / "index.json").write_text(json.dumps(ix, ensure_ascii=False, indent=1), encoding="utf-8")
    write_learned(ix, HERE / "learned.md")
    print(f"แพ็กไม่ซ้ำ {len(ix['packs'])} | ไอเทม {len(ix['items'])} | attachable {len(ix['attachables'])} "
          f"| สคริปต์ {len(ix['scripts'])} | player.json แม่แบบ = {ix['player_json']}")
