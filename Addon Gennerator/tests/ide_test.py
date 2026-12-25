# -*- coding: utf-8 -*-
"""v2 (Addon Studio): ไฟล์ · แก้เองแล้วสร้างใหม่ไม่ถูกทับ · ค้นหา · นำเข้าแอดออน · โปรเจกต์เปล่า · schema · Live Sync

    python tests\\ide_test.py
"""
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))
sys.stdout.reconfigure(encoding="utf-8")

from core import config, ide, quick  # noqa: E402
from core.pipeline import Pipeline  # noqa: E402
from core.project import Project  # noqa: E402

cfg = config.load()
results = []


def check(name, ok, info=""):
    results.append(ok)
    print(f"{'✓' if ok else '✗'} {name}" + (f" — {info}" if info else ""))


for old in config.WORKSPACE.glob("_ide_test*"):
    shutil.rmtree(old, ignore_errors=True)

# 1) โปรเจกต์จากฟอร์ม → แก้ไฟล์เอง → สร้างใหม่ ไฟล์ที่แก้ต้องอยู่
p = Project.create("_ide_test_form", "weapon")
q = {"pack_name": "IDE Test", "items": [{"name": "Test Sword", "kind": "weapon", "damage": 7,
                                           "abilities": [{"where": "on_hit", "preset": "fire"}]}]}
p.data["quick"] = q
p.data["spec"] = quick.compile_quick(q, cfg["namespace"])
p.save()
check("สร้างจากฟอร์ม", Pipeline(p, cfg).run("", skip_ai=True).get("ok"))
rel = "BP/items/test_sword.json"
text = ide.read(p, rel).decode("utf-8").replace('"value": 7', '"value": 55')
ide.write(p, rel, text.encode("utf-8"))
check("บันทึก = จดว่าแก้เอง", rel in p.data["manual"])
ide.op(p, "delete", "RP/textures/item_texture.json")
res = Pipeline(p, cfg).run("", skip_ai=True)
check("สร้างใหม่แล้วไฟล์ที่แก้ยังอยู่", '"value": 55' in ide.read(p, rel).decode("utf-8"))
check("ไฟล์ที่ลบไม่ถูกสร้างกลับ", not (p.build_dir / "RP/textures/item_texture.json").exists())
ide.write(p, "RP/textures/item_texture.json", b'{"texture_data": {"mb_test_sword": {"textures": "textures/items/mb_test_sword"}}}')

# 2) ค้นหา / เปลี่ยนชื่อ / ทำซ้ำ / path หลุด
s = ide.search(p, "minecraft:damage")
check("ค้นหาในไฟล์", any(m["path"] == rel for m in s["matches"]), f"{len(s['matches'])} ที่")
ide.op(p, "copy", rel, "BP/items/test_copy.json")
ide.op(p, "rename", "BP/items/test_copy.json", "BP/items/renamed.json")
check("ทำซ้ำ + เปลี่ยนชื่อ", (p.build_dir / "BP/items/renamed.json").is_file() and "BP/items/renamed.json" in p.data["manual"])
try:
    ide.resolve(p, "BP/../../../evil.txt")
    check("กัน path หลุดออกนอกโปรเจกต์", False)
except ide.IdeError:
    check("กัน path หลุดออกนอกโปรเจกต์", True)

# 3) นำเข้า .mcaddon เป็นโปรเจกต์แก้โค้ด แล้ว "สร้าง" = ตรวจ + zip
Pipeline(p, cfg).run("", skip_ai=True)
c = Project.create("_ide_test_import", "misc")
info = ide.import_zip(c, p.mcaddon().read_bytes())
ide.finish_import(c, info)
check("นำเข้า .mcaddon", set(info["packs"]) == {"BP", "RP"} and c.data["mode"] == "code")
r = Pipeline(c, cfg).check_only()
check("โปรเจกต์แก้โค้ด: ตรวจ + zip", r["ok"] and c.mcaddon() is not None, f"error {r['errors']}")

# 4) โปรเจกต์เปล่า
e = Project.create("_ide_test_empty", "misc")
ide.scaffold(e, cfg)
man = ide.read(e, "BP/manifest.json").decode("utf-8")
check("โปรเจกต์เปล่า: manifest รูปแบบ Moonveil", '"_ide_test_empty BP"' in man and "Moonveil bunny BP" in man)
check("โปรเจกต์เปล่า: ผ่านตัวตรวจ", Pipeline(e, cfg).check_only()["ok"])

# 4b) manifest ที่ขาด: กดสร้างตอนยังไม่มีไอเทม/สเปก → เติมให้ · ผูก uuid กับอีกแพ็ก · เขียนใหม่คง uuid เดิม
import json  # noqa: E402

m = Project.create("_ide_test_manifest", "misc")
ide.write(m, "RP/texts/th_TH.lang", b"pack.name=x\n")
r = Pipeline(m, cfg).check_only()
bpm, rpm = (json.loads(ide.read(m, f"{t}/manifest.json")) for t in ("BP", "RP"))
check("ไม่มี manifest → ตรวจแล้วเติมให้ทั้ง BP + RP", r["ok"], f"error {r['errors']}")
check("manifest ใหม่ผูก BP↔RP", bpm["dependencies"][0]["uuid"] == rpm["header"]["uuid"] and rpm["dependencies"][0]["uuid"] == bpm["header"]["uuid"]
      and bpm["header"]["name"] == "_ide_test_manifest BP" and not any(x["type"] == "script" for x in bpm["modules"]))
want = rpm["dependencies"][0]["uuid"]
ide.op(m, "delete", "BP/manifest.json")
ide.write(m, "BP/scripts/main.js", b'import { world } from "@minecraft/server";\n')
made = ide.ensure_manifests(m, cfg)
bpm = json.loads(ide.read(m, "BP/manifest.json"))
check("เติม BP ทีหลัง = ใช้ uuid ที่ RP อ้างไว้ + มีโมดูลสคริปต์",
      made == ["BP/manifest.json"] and bpm["header"]["uuid"] == want and "BP/manifest.json" not in m.data["deleted"]
      and any(x.get("entry") == "scripts/main.js" for x in bpm["modules"])
      and any(d.get("module_name") == "@minecraft/server" for d in bpm["dependencies"]))
ide.write(m, "RP/manifest.json", b'{"format_version": 2, "header": {"name": "old", "uuid": "11111111-2222-3333-4444-555555555555", "version": [1, 2, 3]}, "modules": []}')
ide.ensure_manifests(m, cfg, packs=["RP"], force=True)
rpm = json.loads(ide.read(m, "RP/manifest.json"))
check("เขียนใหม่ทับ = คง uuid + เวอร์ชันเดิม", rpm["header"]["uuid"] == "11111111-2222-3333-4444-555555555555" and rpm["header"]["version"] == [1, 2, 3]
      and rpm["header"]["name"] == "_ide_test_manifest RP" and rpm["modules"][0]["type"] == "resources")
check("ครบแล้วไม่เขียนซ้ำ", ide.ensure_manifests(m, cfg) == [])
o = Project.create("_ide_test_order", "misc")
ide.ensure_manifests(o, cfg, packs=["BP"])
made = ide.ensure_manifests(o, cfg, packs=["RP"])
ob, orp = (json.loads(ide.read(o, f"{t}/manifest.json")) for t in ("BP", "RP"))
check("ทำ BP ก่อน RP ทีหลัง → BP ได้ dependency ของ RP เพิ่มให้", made == ["RP/manifest.json", "BP/manifest.json"]
      and ob["dependencies"][0]["uuid"] == orp["header"]["uuid"] and orp["dependencies"][0]["uuid"] == ob["header"]["uuid"], str(made))

# 4c) โยนไฟล์ชื่อซ้ำ = ไม่ทับ · เนื้อเหมือนเดิม = ไม่ทำสำเนา · สคริปต์ใหม่ถูกโหลด
a = m.add_file("texture.png", b"AAA", conflict="rename")
b = m.add_file("texture.png", b"BBB", conflict="rename", hint="shield")
c = m.add_file("texture.png", b"CCC", conflict="rename", hint="shield")
d = m.add_file("texture.png", b"AAA", conflict="rename")
g = m.add_file("sword.geo.json", b"{}", conflict="rename")
g2 = m.add_file("sword.geo.json", b'{"x":1}', conflict="rename")
check("input ชื่อซ้ำไม่ทับ (ชื่อโฟลเดอร์ / _2 / นามสกุลสองชั้น)",
      [a["name"], b["name"], c["name"], g2["name"]] == ["texture.png", "shield_texture.png", "texture_2.png", "sword_2.geo.json"]
      and d.get("skipped") == "same" and (m.input_dir / "texture.png").read_bytes() == b"AAA" and b.get("renamed_from") == "texture.png",
      ", ".join(x["name"] for x in (a, b, c, d, g, g2)))
w1 = ide.write(m, "RP/textures/items/a.png", b"111", conflict="rename")
w2 = ide.write(m, "RP/textures/items/a.png", b"222", conflict="rename")
w3 = ide.write(m, "RP/textures/items/a.png", b"111", conflict="rename")
w4 = ide.write(m, "RP/textures/items/a.png", b"333", conflict="skip")
check("BP/RP โยนชื่อซ้ำไม่ทับ", w2["path"] == "RP/textures/items/a_2.png" and w3.get("skipped") == "same" and w4.get("skipped") == "exists"
      and ide.read(m, "RP/textures/items/a.png") == b"111", f"{w2['path']} / {w3.get('skipped')} / {w4.get('skipped')}")
ide.write(m, "BP/scripts/extra/fx.js", b"// fx\n")
ch = ide.link_script(m, cfg, "BP/scripts/extra/fx.js")
main_js = ide.read(m, "BP/scripts/main.js").decode("utf-8")
check("สคริปต์ใหม่ → main.js import ให้ (ไม่ซ้ำ)", 'import "./extra/fx";' in main_js and ide.link_script(m, cfg, "BP/scripts/extra/fx.js") == []
      and ch == ["BP/scripts/main.js"], str(ch))
p.data["deleted"] = (p.data.get("deleted") or []) + ["BP/manifest.json"]
p.save()
Pipeline(p, cfg).run("", skip_ai=True)
check("เคยลบ manifest ในตัวแก้โค้ด → สร้างใหม่ก็ยังมี manifest", (p.build_dir / "BP/manifest.json").is_file())

# 5) schema สำหรับเติมคำ
kinds = {k: bool(ide.doc_schema(k, "1.21.120")) for k in ("item", "entity", "particle", "manifest", "attachable", "animation",
                                                           "animation_controller", "render_controller", "geometry", "atlas",
                                                           "sound_definitions", "recipe", "loot_table", "block", "client_entity")}
check("schema ทุกชนิดไฟล์", all(kinds.values()), ", ".join(k for k, v in kinds.items() if not v) or f"{len(kinds)} ชนิด")
check("typings ของสคริปต์", "@minecraft/server" in ide.typings())
ids = ide.project_ids(p)
check("ชื่อในแพ็ก (เติมคำ)", "mb:test_sword" in ids["items"] and ids["geometries"] == [] and "textures/items/mb_test_sword" in ids["textures"])

# 6) Live Sync (ใช้โฟลเดอร์ชั่วคราวแทนโฟลเดอร์เกมจริง)
fake = Path(tempfile.mkdtemp())
for d in ("development_behavior_packs", "development_resource_packs"):
    (fake / d).mkdir()
ide.mojang_dir = lambda: fake
out = ide.live_sync(p)
check("Live Sync ก๊อปเข้าโฟลเดอร์ development", all(Path(v, "manifest.json").is_file() for v in out.values()))
shutil.rmtree(out["BP"])
Path(out["BP"]).mkdir()
try:
    ide.live_sync(p)
    check("Live Sync ไม่ทับโฟลเดอร์ของคนอื่น", False)
except ide.IdeError:
    check("Live Sync ไม่ทับโฟลเดอร์ของคนอื่น", True)
shutil.rmtree(fake, ignore_errors=True)

for old in config.WORKSPACE.glob("_ide_test*"):
    shutil.rmtree(old, ignore_errors=True)
for f in config.OUT.glob("_ide_test*"):
    f.unlink()
print(f"ผ่าน {sum(results)}/{len(results)}")
sys.exit(0 if all(results) else 1)
