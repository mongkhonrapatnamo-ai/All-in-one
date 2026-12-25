# -*- coding: utf-8 -*-
r"""
build_release.py — ชุด "ส่งให้คนอื่น": รวม .mcaddon ที่ล็อกแล้ว + คู่มือภาษาไทย + zip ไฟล์เดียว  (21 ต.ค. 2026)
  ผู้ใช้: "ทำแบบส่งให้คนอื่นได้หน่อย"
  อ่านจากผลของ tools/build_weapon_packs.py (รันอันนั้นก่อน) — ไม่สร้างแพ็กเอง ไม่แตะโฟลเดอร์ต้นทาง
    Epic Fight - อาวุธทั้งหมด\{มีอนิเมชั่น,ไม่มีอนิเมชั่น,ตู้เสื้อผ้า}\*.mcaddon   -> 1 อาวุธทั้งหมด\
    Epic Fight - ไม่มีธนู\...                                                    -> 2 ไม่มีธนู\
    Epic Fight - แยกอาวุธ\<nn ชื่อ>\{มีอนิเมชั่น,ไม่มีอนิเมชั่น}\*.mcaddon        -> 3 แยกอาวุธ\<nn ชื่อ>\
  คู่มือ: ปุ่ม / วิธีติดตั้ง / อาวุธ + สกิล (ชื่อ / ปุ่ม / คำอธิบาย จาก lore.js + คูลดาวน์จาก CFG ของไฟล์สกิล — ตรงกับในเกมเสมอ)
  ปลายทาง: WORK\Epic Fight - ส่งให้คนอื่น\ + WORK\Epic Fight - ส่งให้คนอื่น.zip (ของเดิมลงถังขยะก่อน)
  ส่งเฉพาะ .mcaddon (ล็อกโค้ดแล้ว) — ไม่ส่งโฟลเดอร์ BP / RP (ฉบับไฟล์ — คนอื่นเอาไปแก้ได้ง่ายกว่า)
  python tools/build_release.py
"""
import json
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import build_weapon_packs as bwp  # noqa: E402

WORK = TOOLS.parent
REL = WORK / "Epic Fight - ส่งให้คนอื่น"
ZIP = WORK / "Epic Fight - ส่งให้คนอื่น.zip"
SCRIPTS = WORK / "EpicFight - YKatana - Scythe" / "BP" / "scripts"
SETS = [("1 อาวุธทั้งหมด", "Epic Fight - อาวุธทั้งหมด"), ("2 ไม่มีธนู", "Epic Fight - ไม่มีธนู")]
KINDS = ["มีอนิเมชั่น", "ไม่มีอนิเมชั่น", "ตู้เสื้อผ้า"]
# อาวุธที่ไม่มีใน lore.js (ไม่มีสกิลกดปุ่ม) — คำอธิบายเขียนเอง
EXTRA = {
    "mb:demon_spell": ("DEMON Spell", ["คลิกขวา (ใช้ไอเทม) = ร่าย 1 วิ แล้วปล่อยออร่าหวาดกลัว รัศมี 100 บล็อก",
                                       "  ศัตรูติด Slowness II + Weakness 10 วิ / Nausea 2 วิ — CD 3 นาที",
                                       "  ถือไว้ (มือไหนก็ได้): Strength II / Regeneration I / Speed I / Resistance II"]),
    "mb:yume_shirokane": ("Yume Shirokane (เคียว)", ["ตีธรรมดา 3 ไม้ (ไม่มีสกิล)"]),
    "mb:reigirisu": ("Reigirisu", ["ตีธรรมดา (ไม่มีสกิล)"]),
}

NODE = r'''
const fs = require("fs"), path = require("path");
const dir = process.argv[1];
const lore = fs.readFileSync(path.join(dir, "lore.js"), "utf8");
const i = lore.indexOf("const WEAPONS = new Map("), j = lore.indexOf("\n]);", i);
const W = new Function("return " + lore.slice(i + 16, j + 3))();
const hearts = (n) => n * 2;
const cfg = {};
function cd(id) {
    const w = id.replace(/\d+$/, ""), n = id.match(/\d+$/)[0];
    if (!(w in cfg)) {
        const f = [`skills/skill_${w}.js`, `skills/${w}.js`].map((x) => path.join(dir, x)).find((x) => fs.existsSync(x));
        const s = f ? fs.readFileSync(f, "utf8") : "";
        const a = s.indexOf("const CFG = {"), b = s.indexOf("\n};", a);
        cfg[w] = a < 0 ? null : new Function("hearts", "return " + s.slice(a + 12, b + 2))(hearts);
    }
    return cfg[w]?.["s" + n]?.cooldown ?? null;
}
const out = [];
for (const [item, w] of W) out.push({ item, title: w.title, intro: w.intro ?? [], extra: w.extra ?? [],
    skills: w.skills.map((s) => ({ ...s, cd: cd(s.id) })) });
console.log(JSON.stringify(out));
'''


def plain(s):
    return re.sub(r"§.", "", s).strip()


def weapons_text():
    r = subprocess.run(["node", "-e", NODE, str(SCRIPTS)], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"✘ อ่าน lore.js / CFG ไม่ได้: {r.stderr.strip()[-400:]}")
    lore = {w["item"]: w for w in json.loads(r.stdout)}
    lines = []
    for key, (item, folder, *_r) in bwp.WEAPONS.items():
        w = lore.get(item)
        lines.append(f"■ {folder}   (/give @s {item})")
        if w:
            for t in w["intro"]:
                if plain(t):
                    lines.append(f"   {plain(t)}")
            for s in w["skills"]:
                cd = f" — CD {s['cd']:g} วิ" if s.get("cd") is not None else ""
                lines.append(f"   {s['how']:<14} {s['name']}{cd}")
                if s.get("note"):
                    lines.append(f"   {'':<14} {s['note']}")
            for s in w["extra"]:
                lines.append(f"   {s['how']:<14} {s['name']} — CD {s['cd']:g} วิ (เฉพาะแบบมีอนิเมชั่น)")
                lines.append(f"   {'':<14} {s['note']}")
        elif item in EXTRA:
            lines += [f"   {t}" for t in EXTRA[item][1]]
        lines.append("")
    return "\n".join(lines)


def guide(counts):
    m = json.loads((WORK / "EpicFight - YKatana - Scythe" / "BP" / "manifest.json").read_text(encoding="utf-8-sig"))
    eng = ".".join(map(str, m["header"]["min_engine_version"]))
    return f"""Epic Fight — แอดออนอาวุธ + สกิล สำหรับ Minecraft Bedrock
(ชุดส่งต่อ สร้าง {time.strftime('%d/%m/%Y %H:%M')} — ไฟล์ .mcaddon ทุกตัวล็อกโค้ดแล้ว)

━━━━━━━━━━ เลือกแบบไหนดี ━━━━━━━━━━
1 อาวุธทั้งหมด\\   อาวุธครบ {counts['all']} ชิ้น
   Epic Fight - All Weapons.mcaddon               มีอนิเมชั่น: ตัวละครขยับ/ตี/ใช้สกิลแบบ Epic Fight
   Epic Fight - All Weapons No Animation.mcaddon  ไม่มีอนิเมชั่น: ตัวละครท่าปกติของเกม มีแค่สกิล
                                                  -> ใช้คู่กับแอดออนชุด/สกินตัวละครอื่นได้ (เช่น ตู้เสื้อผ้า Clothes)
   Epic Fight - All Weapons Wardrobe.mcaddon      มีอนิเมชั่น + ตู้เสื้อผ้า (เปลี่ยนชุดในเกม)
2 ไม่มีธนู\\       เหมือนข้อ 1 แต่ไม่มีธนู ({counts['nobow']} ชิ้น)
3 แยกอาวุธ\\       อาวุธทีละชิ้น ชิ้นละ 2 แบบ (มีอนิเมชั่น / ไม่มีอนิเมชั่น)

⚠ เปิดได้ทีละ 1 แพ็กต่อโลก — ทุกแพ็กใช้ไอเทมชุดเดียวกัน เปิดซ้อนกันจะชนกัน
⚠ ถ้าเคยลงเวอร์ชันเก่าไว้ ให้ลบแพ็กเก่าออกจากเกมก่อน แล้วค่อยนำเข้าใหม่

━━━━━━━━━━ วิธีติดตั้ง ━━━━━━━━━━
- คอม (Windows): ดับเบิลคลิกไฟล์ .mcaddon -> Minecraft เปิดขึ้นมานำเข้าให้เอง
- มือถือ: กดเปิดไฟล์ .mcaddon แล้วเลือกเปิดด้วย Minecraft
- สร้าง/แก้ไขโลก -> แพ็กพฤติกรรม (Behavior Packs) -> เปิดแพ็กที่ลง (แพ็กทรัพยากรเปิดตามให้เอง)
- ต้องใช้ Minecraft Bedrock {eng} ขึ้นไป แนะนำเวอร์ชันล่าสุด (เวอร์ชันเก่าสคริปต์สกิลอาจไม่ทำงาน)
- เอาอาวุธ: โหมดสร้างสรรค์ แท็บอุปกรณ์ (หมวดดาบ) หรือพิมพ์ /give @s <id> ตามรายการข้างล่าง

━━━━━━━━━━ ปุ่ม ━━━━━━━━━━
- สกิล 1 = ย่อ + ตี (Sneak + Click)
- สกิล 2 = ย่อ + คลิกขวาค้าง (Sneak + Hold)
- สกิล 3 = ย่อ + กระโดด (Sneak + Jump)
- ชี้อาวุธในกระเป๋า = เห็นวิธีใช้ + คูลดาวน์ / ตอนถือ แถบล่างโชว์คูลดาวน์ (● = พร้อมใช้)
- ใส่อาวุธมือซ้าย = เก็บสะพายหลัง / เหน็บเอว

━━━━━━━━━━ แบบไม่มีอนิเมชั่น ต่างจากแบบมีอนิเมชั่น ━━━━━━━━━━
- กดสกิลแล้วออกผลทันที (ไม่มีท่าเงื้อ) / ตัวละครใช้ท่าปกติของเกม
- ไม่มีตีพิเศษไม้ 3 ของโล่ / ยกโล่ไม่เสียเลือดแต่ยังกระเด็น
- ธนูใช้ท่าง้างของเกม / หอกปาใช้ท่าตรีศูลของเกม

━━━━━━━━━━ อาวุธ + สกิล ━━━━━━━━━━
{weapons_text()}"""


def collect():
    out = []                                           # (ต้นทาง, ปลายทางใน REL)
    for dst, src in SETS:
        for k in KINDS:
            for f in sorted((WORK / src / k).glob("*.mcaddon")):
                out.append((f, Path(dst) / f.name))
    for wdir in sorted(bwp.OUT.iterdir()):
        if not wdir.is_dir():
            continue
        for k in KINDS[:2]:
            for f in sorted((wdir / k).glob("*.mcaddon")):
                out.append((f, Path("3 แยกอาวุธ") / wdir.name / f.name))
    return out


def main():
    files = collect()
    need = len(bwp.WEAPONS) * 2 + len(SETS) * len(KINDS)
    if len(files) != need:
        raise SystemExit(f"✘ หา .mcaddon ได้ {len(files)} (ต้อง {need}) — รัน tools/build_weapon_packs.py ให้ครบก่อน")
    for p in (REL, ZIP):
        if p.exists():
            (bwp.recycle(p) if p.is_dir() else _recycle_file(p))
    for src, rel in files:
        d = REL / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, d)
    counts = {"all": len(bwp.WEAPONS), "nobow": len(bwp.SETS["nobow"][3](list(bwp.WEAPONS)))}
    (REL / "อ่านก่อน - วิธีติดตั้ง.txt").write_text(guide(counts).replace("\n", "\r\n"), encoding="utf-8-sig")
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_STORED) as z:        # .mcaddon บีบอัดแล้ว -> เก็บเฉย ๆ
        for p in sorted(REL.rglob("*")):
            if p.is_file():
                z.write(p, Path(REL.name) / p.relative_to(REL))
    size = ZIP.stat().st_size / 1e6
    print(f"ชุดส่งต่อ: {len(files)} แพ็ก + คู่มือ -> {REL}\n  zip ไฟล์เดียว: {ZIP.name} ({size:.0f} MB)")


def _recycle_file(p):
    ps = ("Add-Type -AssemblyName Microsoft.VisualBasic; "
          f"[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile('{p}', 'OnlyErrorDialogs', 'SendToRecycleBin')")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
    if p.exists():
        raise SystemExit(f"✘ ย้าย {p} ลงถังขยะไม่ได้")


if __name__ == "__main__":
    main()
