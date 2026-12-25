# -*- coding: utf-8 -*-
"""
build_skill_len.py — ตารางความยาวท่าสกิล (วินาที) ตามเลข mb:skill ให้สคริปต์ใช้ -> BP/scripts/skill_len.js  (20 ต.ค. 2026)
  ผู้ใช้: "ให้ทุก ๆ สกิลของอาวุธทั้งหมด ต้องให้เล่นอนิเมชั่นให้จบก่อนถึงจะใช้สกิลต่อไปได้ ส่วนสกิล 1 2 3 ให้เล่นอนิเมชั่นให้จบก่อนถึงจะขยับได้"
  core.js ถือว่ายัง "ร่าย" อยู่ (กดสกิลอื่นไม่ได้ + ล็อกเดิน) จนครบความยาวท่าของสกิลนั้น
  ที่มา = โซ่ v.mb_len ใน RP/animation_controllers/mb_player_body.ac.json (ตัวเดียวกับที่ฝั่ง RP ใช้ค้างท่าสกิล — ตรงกันเสมอ)
  แก้ท่าสกิลแล้วความยาวเปลี่ยน: อัปเดตโซ่ (ac_chain.patch_skill_lens) แล้วรันไฟล์นี้ใหม่ — main() ของ build_bow / patch_* ไม่ได้เรียกให้
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import ac_chain  # noqa: E402

PACK = _pp.pack_path(Path(__file__).resolve().parent.parent / "EpicFight - YKatana - Scythe")
AC = PACK / "RP/animation_controllers/mb_player_body.ac.json"
OUT = PACK / "BP/scripts/skill_len.js"


def lens():
    text = AC.read_text(encoding="utf-8")
    vals, order, _rest = ac_chain.split_skill(ac_chain.skill_len_line(text))
    if not order:
        raise SystemExit("✘ อ่านโซ่ความยาวท่าสกิลไม่ออก")
    return {n: float(vals[n]) for n in sorted(vals)}


def main():
    L = lens()
    body = ",\n".join(f"    {n}: {v:g}" for n, v in L.items())
    out = ("// สร้างโดย tools/build_skill_len.py — ห้ามแก้มือ (ที่มา: v.mb_len ใน RP/animation_controllers/mb_player_body.ac.json)\n"
           "// ความยาวท่าสกิล (วินาที) ตามเลข mb:skill — core.js ค้างสถานะร่าย + ล็อกเดินจนท่าจบ\n"
           f"export const SKILL_LEN = {{\n{body},\n}};\n")
    old = OUT.read_text(encoding="utf-8") if OUT.exists() else None
    if old == out:
        print(f"{OUT.name}: เท่าเดิม ({len(L)} สกิล)")
        return
    OUT.write_text(out, encoding="utf-8", newline="\n")
    print(f"{OUT.name}: {len(L)} สกิล — " + " / ".join(f"{n}={v:g}" for n, v in L.items()))


if __name__ == "__main__":
    main()
