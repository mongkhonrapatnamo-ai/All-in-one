# -*- coding: utf-8 -*-
"""
add_demon_spell.py — ใส่ไอเท็ม DEMON Spell (mb:demon_spell) จากแอดออน Demon Spear เข้าแพ็กทำงาน  (7 ต.ค. 2026)
=====================================================================================================
ผู้ใช้: "เอาแค่ demon_Spell พอนะ ไม่ต้องเอาอาวุธด้วยเพราะมันเป็นหอก เอาแค่ไอเท็ม demon_Spell พอ ใส่ใน epicfight เลย
         ทั้งไม่มีอนิเมชั่นกับมีอนิเมชั่น"   (No Animation ได้ผ่าน tools/build_noanim.py — ITEMS/SCRIPTS_FROM_SRC มี demon_spell)

  python tools/add_demon_spell.py           ดูว่าจะเขียนอะไร
  python tools/add_demon_spell.py --write   เขียน (สำรองไฟล์ที่ถูกแก้ไว้ _backup/demon-spell_<เวลา>/) — รันซ้ำได้ (มีแล้ว/เหมือนแล้วข้าม)

ต้นทาง (อ่านอย่างเดียว): E:/Project moon/Addon general/Demon Spear/{BP,RP}  — ไม่เอา mb:demon_spear (หอก)
  BP/items/demon_Spell.json             -> BP/items/demon_spell.json (เหมือนเดิม)
  BP/scripts/demon_spear.js             -> BP/scripts/demon_spell.js (เขียนมือแล้ว ดัดแปลง — ไฟล์นี้ไม่สร้าง) + import ใน main.js
  RP/attachables/demon_spell.entity.json -> RP/attachables/mb_demon_spell.json
       ต้นฉบับ: เรขาคณิตว่าง (ถือแล้วมือเปล่า) + อ้างท่า animation.demon_spell.f1 ที่ไม่มีจริง + ลาย textures/attachables/demon_spell ไม่มีไฟล์
       -> คงเรขาคณิตว่างไว้ (ในมือมองไม่เห็นเหมือนต้นฉบับ) / ตัดท่าที่ไม่มีออก / ลายชี้ไอคอน (มีจริง) = ไม่มี error
  RP/models/entity/demon_spell.geo.json -> เหมือนเดิม
  RP/particles/*  -> id mb: (กันชนกับแอดออนอื่น) + ลายย้ายไป textures/particle/demon_spell_*.png
  RP/sounds/demon_spell.ogg -> RP/sounds/mb/demon_spell.ogg  id mb.demon_spell (เติมใน sound_definitions แบบแทรกข้อความ)
  RP/textures/items/demon_spell.png + item_texture.json "demon_spell" (แทรกข้อความ — ไฟล์มีคอมเมนต์)
  RP/ui/demon_spear_title_scale.json -> RP/ui/demon_spell_title_scale.json + RP/ui/_ui_defs.json
       (ข้อความ title ใหญ่ขึ้น 1.6 เท่า — "หวาดกลัว" ของสกิล / มีผลกับ title ทุกอันในเกมแบบต้นฉบับ)
"""
import json
import shutil
import sys
import time
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import jsonc  # noqa: E402

WORK = TOOLS.parent
SRC = Path(r"E:\Project moon\Addon general\Demon Spear")
PACK = Path(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else WORK / "EpicFight - YKatana - Scythe"
HEAD = "สร้างโดย tools/add_demon_spell.py จากแอดออน Demon Spear (เอาแค่ demon_Spell)"
PARTICLES = {   # ไฟล์ต้นฉบับ -> (id ใหม่, ชื่อไฟล์ใหม่)
    "layer_3": ("mb:demon_spell_charge", "demon_spell_charge"),
    "particle_effect": ("mb:demon_spell_beam", "demon_spell_beam"),
    "fireball_core_projectile": ("mb:demon_spell_burst", "demon_spell_burst"),
}


def plan():
    out = {}   # rel -> bytes
    s_bp, s_rp = SRC / "BP", SRC / "RP"
    out["BP/items/demon_spell.json"] = (s_bp / "items/demon_Spell.json").read_bytes()
    att = jsonc.load(str(s_rp / "attachables/demon_spell.entity.json"))
    d = att["minecraft:attachable"]["description"]
    d.pop("animations", None)
    d.pop("scripts", None)
    d["textures"] = {"default": "textures/items/demon_spell", "enchanted": "textures/misc/enchanted_item_glint"}
    # (8 ต.ค.) controller.render.item_default ต้องมี alias enchanted (แบบ attachable ของ vanilla) ไม่งั้น content log ฟ้อง
    d["materials"] = {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"}
    out["RP/attachables/mb_demon_spell.json"] = (f"// {HEAD}\n// ต้นฉบับอ้างท่า animation.demon_spell.f1 ที่ไม่มี + ลายที่ไม่มีไฟล์ -> ตัดท่า / ลายชี้ไอคอน (เรขาคณิตว่าง = ในมือมองไม่เห็นเหมือนเดิม)\n"
                                                 + json.dumps(att, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    out["RP/models/entity/demon_spell.geo.json"] = (s_rp / "models/entity/demon_spell.geo.json").read_bytes()
    out["RP/textures/items/demon_spell.png"] = (s_rp / "textures/items/demon_spell.png").read_bytes()
    for src_name, (pid, new) in PARTICLES.items():
        text = (s_rp / f"particles/{src_name}.particle.json").read_text(encoding="utf-8-sig")
        p = jsonc.loads(text) if hasattr(jsonc, "loads") else json.loads(jsonc.strip(text))
        desc = p["particle_effect"]["description"]
        old_tex = desc["basic_render_parameters"]["texture"]
        desc["identifier"] = pid
        desc["basic_render_parameters"]["texture"] = f"textures/particle/{new}"
        out[f"RP/particles/{new}.particle.json"] = json.dumps(p, ensure_ascii=False, indent="\t").encode("utf-8")
        out[f"RP/textures/particle/{new}.png"] = (s_rp / (old_tex + ".png")).read_bytes()
    out["RP/sounds/mb/demon_spell.ogg"] = (s_rp / "sounds/demon_spell.ogg").read_bytes()
    out["RP/ui/demon_spell_title_scale.json"] = (s_rp / "ui/demon_spear_title_scale.json").read_bytes()
    return out


def patch_text(pack):
    """ไฟล์รวมของแพ็ก: แทรกข้อความ (คงคอมเมนต์/หน้าตาเดิม) — คืน {rel: ข้อความใหม่} เฉพาะที่ต้องแก้"""
    out = {}
    # main.js: import
    p = pack / "BP/scripts/main.js"
    t = p.read_text(encoding="utf-8")
    line = 'import "./skills/demon_spell";   // DEMON Spell (แอดออน Demon Spear — เอาแค่ไอเท็มเวท) สกิลหวาดกลัว + บัพตอนถือ (7 ต.ค.)\n'
    if 'import "./skills/demon_spell"' not in t:
        out["BP/scripts/main.js"] = t.rstrip("\n") + "\n" + line
    # item_texture.json
    p = pack / "RP/textures/item_texture.json"
    t = p.read_text(encoding="utf-8")
    if '"demon_spell"' not in t:
        anchor = '"texture_data": {'
        i = t.index(anchor) + len(anchor)
        t = t[:i] + '\n    "demon_spell": {\n      "textures": "textures/items/demon_spell"\n    },   // DEMON Spell (tools/add_demon_spell.py)' + t[i:]
        out["RP/textures/item_texture.json"] = t
    # sound_definitions.json
    p = pack / "RP/sounds/sound_definitions.json"
    t = p.read_text(encoding="utf-8")
    if '"mb.demon_spell"' not in t:
        anchor = '"sound_definitions": {'
        i = t.index(anchor) + len(anchor)
        t = (t[:i] + '\n    "mb.demon_spell": {\n      "category": "block",\n      "sounds": [\n        "sounds/mb/demon_spell"\n      ]\n    },' + t[i:])
        out["RP/sounds/sound_definitions.json"] = t
    # ui/_ui_defs.json
    p = pack / "RP/ui/_ui_defs.json"
    if p.exists():
        u = jsonc.load(str(p))
        if "ui/demon_spell_title_scale.json" not in u.get("ui_defs", []):
            u.setdefault("ui_defs", []).append("ui/demon_spell_title_scale.json")
            out["RP/ui/_ui_defs.json"] = json.dumps(u, ensure_ascii=False, indent=2) + "\n"
    else:
        out["RP/ui/_ui_defs.json"] = json.dumps({"ui_defs": ["ui/demon_spell_title_scale.json"]}, ensure_ascii=False, indent=2) + "\n"
    return out


def main():
    write = "--write" in sys.argv
    if not (PACK / "BP/scripts/demon_spell.js").exists():
        raise SystemExit("✘ ไม่มี BP/scripts/demon_spell.js (ไฟล์สคริปต์ที่ดัดแปลงแล้ว) ในแพ็ก")
    files = {k: v for k, v in plan().items()}
    texts = patch_text(PACK)
    todo = [r for r, b in files.items() if not (PACK / r).exists() or (PACK / r).read_bytes() != b] + list(texts)
    for r, t in texts.items():   # ตรวจ JSON ก่อนเขียน
        if r.endswith(".json"):
            json.loads(jsonc.strip(t))
    for r in [r for r in files if r.endswith(".json")]:
        json.loads(jsonc.strip(files[r].decode("utf-8-sig")))
    print(f"แพ็ก: {PACK}")
    for r in todo:
        print("  ", "แก้" if r in texts or (PACK / r).exists() else "เพิ่ม", r)
    if not todo:
        print("  มีครบแล้ว (ไม่แก้)")
        return
    if not write:
        print("(ดูอย่างเดียว — ใส่ --write เพื่อเขียน)")
        return
    bk = WORK / "_backup" / f"demon-spell_{time.strftime('%Y%m%d-%H%M%S')}"
    for r in todo:
        p = PACK / r
        if p.exists():
            (bk / r).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, bk / r)
        p.parent.mkdir(parents=True, exist_ok=True)
        if r in texts:
            p.write_text(texts[r], encoding="utf-8")
        else:
            p.write_bytes(files[r])
    print(f"เขียน {len(todo)} ไฟล์" + (f" / สำรอง {bk}" if bk.exists() else ""))


if __name__ == "__main__":
    main()
