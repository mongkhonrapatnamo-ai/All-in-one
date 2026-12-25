# -*- coding: utf-8 -*-
"""
fix_back_bindings.py — ของสะพายหลัง (ใส่มือซ้าย) ผูกกับ bone ชื่อตัวพิมพ์เล็กเท่านั้น  (7 ต.ค. 2026)
=====================================================================================================
ผู้ใช้: "เวลาที่ใส่ติดหลังใน offhand ให้เชื่อมแยกจุดกันนะ ให้ทำที่เชื่อมมาอีกจุด เพราะมันเชื่อมที่เป็นตัวอักษรตัวใหญ่ไม่ได้
         ดาบ Ykatana ดาบ onimaru มีดคู่ ให้เชื่อมกับ PBody 1 / ขวาน PBody 2 / หอกได้แล้ว / เคียวได้แล้ว แต่ปรับให้สูงขึ้นสัก 10"
  binding ของ attachable เป็น Molang -> สตริงถูกทำเป็นตัวเล็ก ('PBody1' -> 'pbody1') หา bone "PBody1" ไม่เจอ = ของไม่ติดตัว
  (หอก/เคียวผูก 'offhand-back' ตัวเล็กล้วน = ติด) -> เพิ่ม bone จุดเชื่อมตัวเล็กใน EpicFight_body.geo.json:
     mb_back_body1  (ลูก PBody1 pivot เท่า PBody1 ไม่หมุน)  <- คาตานะ Onimaru / คาตานะ Yume / มีดคู่
     mb_back_body2  (ลูก PBody2 pivot เท่า PBody2 ไม่หมุน)  <- ขวาน
  จุดเชื่อมไม่หมุน + pivot เท่าแม่ = ตำแหน่ง/การขยับเหมือนผูกกับ PBody1/2 ตรง ๆ (เมชพิกัดโมเดลเดิมทุกจุด)
  mb_player_body_spear (ตัวคนตอนถือหอก) สร้างใหม่จาก EpicFight_body (มีจุดเชื่อมด้วย — ถือหอก + คาตานะมือซ้ายก็ติด)

  python tools/fix_back_bindings.py [แพ็ก]     ไม่ใส่ = แพ็กทำงาน EpicFight - YKatana - Scythe (ตู้ได้ผ่าน merge_into_wardrobe)
  แก้แบบแทนข้อความ (ไฟล์ผู้ใช้) + ตรวจ JSON ก่อนเขียน + สำรอง _backup/back-bind_<เวลา>/ / รันซ้ำได้ (มีแล้วข้าม)
"""
import copy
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
LOCATORS = (("mb_back_body1", "PBody1"), ("mb_back_body2", "PBody2"))
REBIND = {   # ไฟล์ -> {binding เดิม: ใหม่}
    "mb_katana_back.geo.json": {"'PBody1'": "'mb_back_body1'"},
    "mb_ykatana_back.geo.json": {"'PBody1'": "'mb_back_body1'"},
    "mb_dagger_attach.geo.json": {"'PBody1'": "'mb_back_body1'", "'PBody2'": "'mb_back_body1'"},
    "mb_axe_attach.geo.json": {"'PBody2'": "'mb_back_body2'"},
}


def add_locators(text):
    """แทรก bone จุดเชื่อมต่อจาก bone offhand-back (รูปแบบเดียวกับไฟล์ — tab) — มีแล้วข้าม"""
    bones = {b["name"]: b for b in json.loads(jsonc.strip(text))["minecraft:geometry"][0]["bones"]}
    todo = [(n, p) for n, p in LOCATORS if n not in bones]
    if not todo:
        return text, 0
    anchor = '\t\t\t\t\t"name": "offhand-back",'
    i = text.find(anchor)
    if i < 0 or text.count(anchor) != 1:
        raise SystemExit("✘ EpicFight_body: หา bone offhand-back ไม่เจอ/เจอซ้ำ — ไฟล์หน้าตาเปลี่ยนไป")
    j = text.index("\n\t\t\t\t},", i) + len("\n\t\t\t\t},")
    add = ""
    for name, parent in todo:
        pv = bones[parent]["pivot"]
        add += (f'\n\t\t\t\t{{\n\t\t\t\t\t"name": "{name}",\n\t\t\t\t\t"parent": "{parent}",\n'
                f'\t\t\t\t\t"pivot": [{", ".join(f"{x:g}" for x in pv)}]\n\t\t\t\t}},')
    return text[:j] + add + text[j:], len(todo)


def main():
    pack = Path(sys.argv[1]) if len(sys.argv) > 1 else WORK / "EpicFight - YKatana - Scythe"
    ent = pack / "RP/models/entity"
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bk = WORK / "_backup" / f"back-bind_{stamp}"
    out = {}
    body_p = ent / "EpicFight_body.geo.json"
    body, n = add_locators(body_p.read_text(encoding="utf-8"))
    if n:
        out[body_p] = body
    for fname, mp in REBIND.items():
        p = ent / fname
        t0 = p.read_text(encoding="utf-8")
        t = t0
        for a, b in mp.items():
            t = t.replace(f'"binding": "{a}"', f'"binding": "{b}"')
        if t != t0:
            out[p] = t
    # ตัวคนตอนถือหอก = EpicFight_body + PHead ใต้ PBody2 (สูตรเดียวกับ build_dark_spear.build_geometry)
    sp = ent / "mb_player_body_spear.geo.json"
    if sp.exists() and "สร้างโดย tools/build_dark_spear.py" in sp.read_text(encoding="utf-8")[:200]:
        bd = json.loads(jsonc.strip(body))
        bg = copy.deepcopy(bd["minecraft:geometry"][0])
        bg["description"] = dict(bg["description"], identifier="geometry.mb_player_body_spear")
        next(b for b in bg["bones"] if b["name"] == "PHead")["parent"] = "PBody2"
        st = ("// สร้างโดย tools/build_dark_spear.py จาก EpicFight_body.geo.json — ห้ามแก้ไฟล์นี้ (แก้ที่ EpicFight_body แล้วรันใหม่)\n"
              "// geometry.mb_player_body_spear = ตัวคนตอนถือ Dark Spear: PHead อยู่ใต้ PBody2 (หัวตามลำตัวเอง เหมือน rig spear-model)\n"
              "// (7 ต.ค.) สร้างใหม่โดย tools/fix_back_bindings.py — มีจุดเชื่อม mb_back_body1/2 ด้วย\n"
              + json.dumps({"format_version": bd.get("format_version", "1.12.0"), "minecraft:geometry": [bg]},
                           ensure_ascii=False, indent=2) + "\n")
        if st != sp.read_text(encoding="utf-8"):
            out[sp] = st
    for p, t in out.items():
        json.loads(jsonc.strip(t))
    left = []
    for fname, mp in REBIND.items():
        t = out.get(ent / fname) or (ent / fname).read_text(encoding="utf-8")
        left += [f"{fname}: {a}" for a in mp if f'"binding": "{a}"' in t]
    if left:
        raise SystemExit(f"✘ ยังมี binding ตัวใหญ่เหลือ: {left}")
    if not out:
        print(f"{pack.name}: ผูกจุดเชื่อมตัวเล็กครบแล้ว (ไม่แก้)")
        return
    bk.mkdir(parents=True, exist_ok=True)
    for p, t in out.items():
        shutil.copy2(p, bk / p.name)
        p.write_text(t, encoding="utf-8")
        print(f"  แก้ {p.name}")
    print(f"{pack.name}: แก้ {len(out)} ไฟล์ / สำรอง {bk}")


if __name__ == "__main__":
    main()
