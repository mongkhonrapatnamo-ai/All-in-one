# -*- coding: utf-8 -*-
"""
scale_spear2_fx.py — ขยายภาพ "ตาข่ายเงาดาบ" (สกิล 2 Dark Spear) ให้ตรงระยะดาเมจใหม่ รัศมี 20  (7 ต.ค. 2026)
=====================================================================================================
ผู้ใช้: "หอกม่วง ปรับทุกสกิลเอฟเฟก / สกิลสองระยะ 20 บล็อก" -> (ถามแล้ว) ขยาย particle ตามระยะ + รัศมี 20 ภาพใหญ่ตาม
  สกิล 1 (คลื่น 22) / สกิล 3 (ลำสายฟ้า 30 — patch_bolt_reach.py) ภาพตรงระยะอยู่แล้ว -> แก้แค่สกิล 2
  เดิมรัศมี 5 (ภาพวง/รอยฟันขนาดนั้น) -> 20 = กว้างขึ้น 4 เท่า
    lattice_ring  วงรอบตัว: รัศมี 5 -> 20 / จำนวน x2.4 (ไม่ x4 กันแล็ค) / เม็ดใหญ่ขึ้น 1.6 เท่าชดเชยความห่าง
    lattice_slash รอยฟัน: กล่อง 4.5 -> 18 (สูงเท่าเดิม = ดาเมจสูง 5 เท่าเดิม) / ยาว 3 -> 7.5 หนา x1.7 / จำนวน x3
    lattice_ink   หมึกกลางตัว: รัศมี 1.6 -> 3.2 / ความเร็ว x2 / จำนวน x2
  แทนข้อความตรงจุด (คงหน้าตาไฟล์) / รันซ้ำได้ / สำรอง _backup/spear2-fx_<เวลา>/
  build_dark_spear.py ไม่ทับไฟล์ lattice_* ที่ต่างจากต้นแบบ (มีกันไว้แล้ว)
  python tools/scale_spear2_fx.py [--write]
"""
import shutil
import sys
import time
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
WORK = Path(__file__).resolve().parent.parent
PART = WORK / "EpicFight - YKatana - Scythe" / "RP" / "particles"
AGE = "(variable.particle_age / variable.particle_lifetime)"
EDITS = {
    "lattice_ring.particle.json": [
        ('"spawn_rate": 110,', '"spawn_rate": 260,'),
        ('"max_particles": 230', '"max_particles": 560'),
        ('"radius": 5,', '"radius": 20,'),
        (f'"size": ["0.36 - {AGE} * 0.18", "0.36 - {AGE} * 0.18"]', f'"size": ["0.58 - {AGE} * 0.29", "0.58 - {AGE} * 0.29"]'),
    ],
    "lattice_slash.particle.json": [
        ('"spawn_rate": 200,', '"spawn_rate": 600,'),
        ('"max_particles": 70', '"max_particles": 210'),
        ('"half_dimensions": [4.5, 2, 4.5],', '"half_dimensions": [18, 2, 18],'),
        ('"size": [3, 0.0938],', '"size": [7.5, 0.16],'),
    ],
    "lattice_ink.particle.json": [
        ('"spawn_rate": 55,', '"spawn_rate": 110,'),
        ('"max_particles": 40', '"max_particles": 80'),
        ('"radius": 1.6,', '"radius": 3.2,'),
        ('"minecraft:particle_initial_speed": "math.random(6, 18)"', '"minecraft:particle_initial_speed": "math.random(12, 36)"'),
    ],
}


def main():
    write = "--write" in sys.argv
    out = {}
    for name, pairs in EDITS.items():
        p = PART / name
        t = p.read_text(encoding="utf-8")
        t0 = t
        for old, new in pairs:
            if new in t:
                continue
            if t.count(old) != 1:
                raise SystemExit(f"✘ {name}: หา {old[:50]} ไม่เจอ/เจอซ้ำ — ไฟล์หน้าตาเปลี่ยนไป")
            t = t.replace(old, new)
        if t != t0:
            out[p] = t
    if not out:
        print("ขยายแล้วครบ (ไม่แก้)")
        return
    for p in out:
        print("  แก้", p.name)
    if not write:
        print("(ดูอย่างเดียว — ใส่ --write)")
        return
    bk = WORK / "_backup" / f"spear2-fx_{time.strftime('%Y%m%d-%H%M%S')}"
    bk.mkdir(parents=True, exist_ok=True)
    for p, t in out.items():
        shutil.copy2(p, bk / p.name)
        p.write_text(t, encoding="utf-8")
    print(f"เขียน {len(out)} ไฟล์ / สำรอง {bk}")


if __name__ == "__main__":
    main()
