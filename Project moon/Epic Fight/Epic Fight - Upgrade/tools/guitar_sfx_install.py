# -*- coding: utf-8 -*-
r"""
guitar_sfx_install.py — เสียงสกิลเคียวกีต้าที่ผู้ใช้เลือก -> แพ็กหลัก (ช่วงทดสอบ: แพ็กหลักอย่างเดียว)  (23 ต.ค. 2026 20:00)
  ผู้ใช้เลือก: สกิล 1 = "สกิล1 (s1 ของผู้ใช้ เลื่อนให้ฟาดตรง 0.7).ogg" / สกิล 2 = ทุกจังหวะเป็นเสียงจังหวะ 5 (1-4 เบาลงหน่อย) / สกิล 3 = "สกิล3 คลื่นเสียง.ogg"
  ไฟล์จาก tools/guitar_skill_sfx.py (weapons5 + prompt\เสียงเคียวกีต้า ตามจังหวะสกิล (ตัวอย่าง 23 ต.ค.)\) -> Sound\guitar\ (ต้นทางของ build_fx) ->
  RP/sounds/mb/guitar/guitar_s1..3.ogg / sound_definitions mb.s.gt_s1..3 (ดัง 0.45) / player.entity.json mb_gt_s1..3 /
  mb_fx: fx_skill_19..21 เล่นที่วิ 0 ของท่า (ไฟล์เรียงตามจังหวะท่าแล้ว) / build_fx.py SOUNDS + SKILL 19-21 (ที่มาเดียวกับเสียงสกิลอื่น)
  skill_guitar.js: ปิดเสียงโน้ตของเกม (NOTE_SFX = false) — ไม่งั้นเสียงซ้อนกัน
  python tools/guitar_sfx_install.py [--dry]
"""
import json
import re
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import jsonc  # noqa: E402
import packpaths as _pp  # noqa: E402

WORK = TOOLS.parent
PACK = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
RP, BP = PACK / "RP", PACK / "BP"
PREV = WORK / "weapons5 + prompt" / "เสียงเคียวกีต้า ตามจังหวะสกิล (ตัวอย่าง 23 ต.ค.)"
SND_SRC = WORK / "Sound" / "guitar"
VOL = 0.45
PICK = {   # id: (ไฟล์ตัวอย่างที่ผู้ใช้เลือก, ชื่อไฟล์ในแพ็ก, สกิล mb:skill)
    "gt_s1": ("สกิล1 (s1 ของผู้ใช้ เลื่อนให้ฟาดตรง 0.7).ogg", "guitar_s1", 19),
    "gt_s2": ("สกิล2 เบสกระแทก.ogg", "guitar_s2", 20),
    "gt_s3": ("สกิล3 คลื่นเสียง.ogg", "guitar_s3", 21),
}
BACKUP = WORK / "_backup" / f"guitar_sfx_{time.strftime('%Y%m%d-%H%M%S')}"
DRY = "--dry" in sys.argv
LOG = []


def backup(p):
    p = Path(p)
    dst = BACKUP / p.resolve().relative_to(WORK)
    if p.exists() and not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)


def write(p, data):
    p = Path(p)
    old = p.read_bytes() if p.exists() else None
    if old == data:
        return False
    LOG.append(f"{'(dry) ' if DRY else ''}เขียน {p.resolve().relative_to(WORK)}")
    if not DRY:
        backup(p)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return True


def main():
    # 1) ไฟล์เสียง
    for sid, (src, dst, _sk) in PICK.items():
        data = (PREV / src).read_bytes()
        write(SND_SRC / f"{dst}.ogg", data)
        write(RP / f"sounds/mb/guitar/{dst}.ogg", data)
    # 2) sound_definitions
    sp = RP / "sounds/sound_definitions.json"
    sd = json.loads(sp.read_text(encoding="utf-8"))
    for sid, (_src, dst, _sk) in PICK.items():
        sd["sound_definitions"]["mb.s." + sid] = {
            "category": "player", "max_distance": 24.0, "__use_legacy_max_distance": True,
            "sounds": [{"name": _pp.ref_sound("sounds/mb/" + dst), "volume": VOL, "load_on_low_memory": True}]}
    write(sp, (json.dumps(sd, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    # 3) player.entity.json: ชื่อย่อ mb_gt_sN
    ep = RP / "entity/player.entity.json"
    t = ep.read_bytes().decode("utf-8")
    anchor = '        "mb_sh_boom": "mb.s.sh_boom",'
    if t.count(anchor) != 1:
        raise SystemExit("✘ player.entity.json: หา mb_sh_boom ไม่เจอ/ซ้ำ")
    add = "".join(f'\n        "mb_{sid}": "mb.s.{sid}",' for sid in PICK if f'"mb_{sid}"' not in t)
    if add:
        t = t.replace(anchor, anchor + add.replace("\n", "\r\n" if "\r\n" in t else "\n"))
        jsonc.loads(t) if hasattr(jsonc, "loads") else None
        write(ep, t.encode("utf-8"))
    # 4) mb_fx: fx_skill_19..21 เล่นที่วิ 0
    fp = RP / "animations/mb_fx.animation.json"
    t = fp.read_bytes().decode("utf-8")
    for sid, (_src, _dst, sk) in PICK.items():
        old = f'"animation.mb.fx_skill_{sk}": {{\n\t\t\t"animation_length": '
        i = t.index(old)
        j = t.index("\n\t\t}", i)
        block = t[i:j]
        new = re.sub(r'"sound_effects": \{[^}]*\}(\s*\})?', f'"sound_effects": {{\n\t\t\t\t"0.0": {{\n\t\t\t\t\t"effect": "mb_{sid}"\n\t\t\t\t}}\n\t\t\t}}', block, count=1)
        t = t[:i] + new + t[j:]
    json.loads(jsonc.strip(t))
    write(fp, t.encode("utf-8"))
    # 5) build_fx.py (ที่มา): SOUNDS + SKILL 19-21
    bp_ = TOOLS / "build_fx.py"
    t = bp_.read_text(encoding="utf-8")
    if "'gt_s1':" not in t:
        anchor = "    'sh_boom':     ('snow/shield_s3_boom.ogg',    'shield_s3_boom', 0.5),   # โล่แดง s3 explosion.ogg 3 วิ — ตอนระเบิด\n"
        if anchor not in t:
            raise SystemExit("✘ build_fx.py: หาแถว sh_boom ไม่เจอ")
        rows = ("    # (23 ต.ค.) เคียวกีต้า: เสียงสกิลชุดใหม่ (tools/guitar_skill_sfx.py — คลังเสียงของผู้ใช้ เรียงตรงจังหวะท่า เบสหนัก) เล่นที่วิ 0 ของท่า\n"
                + "".join(f"    '{sid}':       ('guitar/{dst}.ogg',          '{dst}',      {VOL}),\n" for sid, (_s, dst, _k) in PICK.items()))
        t = t.replace(anchor, anchor + rows)
    for sid, (_s, _d, sk) in PICK.items():
        t = re.sub(rf"^    {sk}: \[.*\],$", f"    {sk}: [(0.0, '{sid}')],", t, count=1, flags=re.M)
    write(bp_, t.encode("utf-8"))
    # 6) skill_guitar.js: ปิดเสียงโน้ตของเกม
    gp = BP / "scripts/skills/skill_guitar.js"
    t = gp.read_text(encoding="utf-8")
    if "const NOTE_SFX" not in t:
        t = t.replace("const NOTE = (n) =>",
                      "// (23 ต.ค.) เสียงสกิลชุดใหม่ (ไฟล์ของผู้ใช้ เรียงตรงจังหวะท่า) เล่นจาก mb_fx fx_skill_19-21 -> ปิดเสียงโน้ตของเกม (true = กลับไปใช้แบบเดิม)\n"
                      "const NOTE_SFX = false;\nconst NOTE = (n) =>", 1)
        t = t.replace('        sfx(dim, "note.bassattack", o, { volume: 0.5, pitch: 0.8 });',
                      '        if (NOTE_SFX) sfx(dim, "note.bassattack", o, { volume: 0.5, pitch: 0.8 });', 1)
        t = t.replace('        sfx(dim, "note.guitar", o, { volume: 0.5, pitch: 0.6 });',
                      '        if (NOTE_SFX) sfx(dim, "note.guitar", o, { volume: 0.5, pitch: 0.6 });', 1)
        t = t.replace("            soundS2(dim, o, i, i === c.notes - 1);", "            if (NOTE_SFX) soundS2(dim, o, i, i === c.notes - 1);", 1)
        t = t.replace("            soundS3(dim, o, i, i === c.waves - 1);", "            if (NOTE_SFX) soundS3(dim, o, i, i === c.waves - 1);", 1)
        if t.count("if (NOTE_SFX)") != 4:
            raise SystemExit(f"✘ skill_guitar.js: แก้ได้ {t.count('if (NOTE_SFX)')}/4 จุด — ไฟล์เปลี่ยนไป")
        write(gp, t.encode("utf-8"))
    for m in LOG:
        print("  " + m)
    print(("(dry) " if DRY else "") + f"เสร็จ {len(LOG)} ไฟล์" + ("" if DRY or not BACKUP.exists() else f" / สำรอง {BACKUP}"))


if __name__ == "__main__":
    main()
