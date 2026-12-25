# -*- coding: utf-8 -*-
"""
raise_spear_back.py — เลื่อนหอกตอนถือมือซ้าย (สะพายหลัง, geometry.mb_spear_attach) ขึ้น/ลงทั้งชิ้น  (2 ต.ค. 2026)
  ผู้ใช้: "หอกที่ใส่ offhand มันไปอยู่ตรงเท้า ปรับให้ขึ้นประมาณ 20"
  python tools/raise_spear_back.py 20      -> pivot.y + 20 และทุกจุดของเมช y + 20 (หน่วย = pixel ของโมเดล, 16 = 1 บล็อก)
  แก้แบบแทนตัวเลขในข้อความ (ไฟล์ของผู้ใช้ ส่วนอื่นเหมือนเดิมทุกตัวอักษร) + ตรวจก่อนเขียน / สำรองไว้ใน _backup/
  (7 ต.ค.) เคียวด้วย: python tools/raise_spear_back.py 10 scythe   (ผู้ใช้: "เคียวได้แล้ว แต่ปรับให้สูงขึ้นสัก 10")
"""
import json
import re
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
WORK = Path(__file__).resolve().parent.parent
ENT = WORK / "EpicFight - YKatana - Scythe" / "RP" / "models" / "entity"
TARGETS = {"spear": ("mb_spear_attach.geo.json", "spear-offhand"), "scythe": ("mb_scythe_attach.geo.json", "scythe-offhand")}
NUM = r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?"


def fmt(v):
    s = f"{round(v, 5):.5f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def main():
    dy = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
    target = sys.argv[2] if len(sys.argv) > 2 else "spear"
    fname, bone = TARGETS[target]
    GEO = ENT / fname
    text = GEO.read_text(encoding="utf-8")
    before = json.loads(text)
    # pivot ของ bone spear-offhand
    m = re.search(r'("name": "' + bone + r'",\s*"pivot": \[)(' + NUM + r'), (' + NUM + r'), (' + NUM + r')\]', text)
    if not m:
        raise SystemExit(f"✘ หา pivot ของ {bone} ไม่เจอ")
    text = text[:m.start()] + f"{m.group(1)}{m.group(2)}, {fmt(float(m.group(3)) + dy)}, {m.group(4)}]" + text[m.end():]
    # positions ของ poly_mesh
    i = text.index('"positions": [')
    j = text.index('"normals"', i) if '"normals"' in text[i:] else text.index('"uvs"', i)
    block = text[i:j]
    block2, n = re.subn(r"\[(" + NUM + r"), (" + NUM + r"), (" + NUM + r")\]",
                        lambda mm: f"[{mm.group(1)}, {fmt(float(mm.group(2)) + dy)}, {mm.group(3)}]", block)
    text = text[:i] + block2 + text[j:]
    after = json.loads(text)
    # ตรวจ: ต่างกันแค่ pivot.y กับ positions.y (+dy) เท่านั้น
    b0, b1 = before["minecraft:geometry"][0]["bones"][0], after["minecraft:geometry"][0]["bones"][0]
    assert abs(b1["pivot"][1] - b0["pivot"][1] - dy) < 1e-6
    P0, P1 = b0["poly_mesh"]["positions"], b1["poly_mesh"]["positions"]
    assert len(P0) == len(P1) == n
    assert all(abs(q[1] - p[1] - dy) < 1e-4 and q[0] == p[0] and q[2] == p[2] for p, q in zip(P0, P1))
    for k in ("normals", "uvs", "polys"):
        assert b0["poly_mesh"].get(k) == b1["poly_mesh"].get(k)
    bk = WORK / "_backup" / f"{target}-back_{time.strftime('%Y%m%d-%H%M%S')}"
    bk.mkdir(parents=True, exist_ok=True)
    shutil.copy2(GEO, bk / GEO.name)
    GEO.write_text(text, encoding="utf-8")
    print(f"เลื่อน{target}สะพายหลังขึ้น {dy:g} (pivot y {b0['pivot'][1]} -> {b1['pivot'][1]}, เมช {n} จุด) / สำรอง {bk}")


if __name__ == "__main__":
    main()
