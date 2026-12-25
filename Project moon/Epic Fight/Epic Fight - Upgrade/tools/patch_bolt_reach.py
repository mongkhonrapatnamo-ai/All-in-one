# -*- coding: utf-8 -*-
"""
patch_bolt_reach.py — particle ลำสายฟ้าของอัลติหอก (bolt_beam/core/arcs/rings) รับระยะ + ความหนาจากสคริปต์  (2 ต.ค. 2026)
  ผู้ใช้: "ลำแสงให้ใหญ่กว่านี้ / ไกลขึ้น 20 บล็อก หรือถ้าโดนบล็อกก็หยุด ผ่านหญ้าได้"
  variable.len   = ระยะที่ลำไปถึงจริง (สคริปต์ยิงเส้นหาบล็อกตันให้) — ไม่ส่ง = 10 เท่าเดิม
  variable.thick = ตัวคูณความหนา (bolt_beam / bolt_core) — ไม่ส่ง = 1 เท่าเดิม
  ความเร็วหน้าลำ + จำนวน particle คูณตาม len/10 -> ถึงปลายใน 0.45 วิเท่าเดิม ความหนาแน่นเท่าเดิม
รันซ้ำได้ (เจอว่าแก้แล้ว = ข้าม) / แก้แบบแทนข้อความ ส่วนอื่นเหมือนเดิมทุกตัวอักษร
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
P = Path(__file__).resolve().parent.parent / "EpicFight - YKatana - Scythe" / "RP" / "particles"
INIT_OLD = 'variable.rz = 0.0 - variable.fx;"'
INIT_NEW = ('variable.rz = 0.0 - variable.fx; variable.reach = variable.len > 0.01 ? variable.len : 10.0; '
            'variable.k = variable.reach / 10.0; variable.thick = variable.thick > 0.01 ? variable.thick : 1.0;"')
FWD = "math.clamp(variable.emitter_age * 22.0, 0.0, 10.0)"
FWD_NEW = "math.clamp(variable.emitter_age * 22.0 * variable.k, 0.0, variable.reach)"
EXTRA = {
    "bolt_beam": [("math.clamp(9.6 - variable.particle_age * 15.0, 0.9, 9.6)\"",
                   "math.clamp(9.6 - variable.particle_age * 15.0, 0.9, 9.6) * variable.thick\"")],
    # bolt_core เคยคูณ thick ด้วย — (2 ต.ค. ดึก) ผู้ใช้ให้ลดควันรอบลำ -> ถอด thick + จำนวนเหลือครึ่ง (แก้มือในไฟล์แล้ว)
}


def patch(name):
    p = P / f"{name}.particle.json"
    t = p.read_text(encoding="utf-8")
    if "variable.reach" in t:
        print(f"{name}: แก้แล้ว ข้าม")
        return
    assert t.count(INIT_OLD) == 1, name
    t = t.replace(INIT_OLD, INIT_NEW)
    # ระยะไปข้างหน้า = ตัวที่ตามหลัง "variable.fx * (" / "variable.fz * (" (หรือไม่มีวงเล็บใน rings) — ตัวในรัศมีกรวยไม่แตะ
    n = 0
    for ax in ("fx", "fz"):
        for pre in (f"variable.{ax} * (", f"variable.{ax} * "):
            old, new = pre + FWD, pre + FWD_NEW
            if old in t:
                n += t.count(old)
                t = t.replace(old, new)
                break
    assert n == 2, (name, n)
    t, k1 = re.subn(r'"spawn_rate": (\d+)', r'"spawn_rate": "\1 * variable.k"', t)
    t, k2 = re.subn(r'"max_particles": (\d+)', r'"max_particles": "\1 * variable.k"', t)
    assert k1 == k2 == 1, name
    for old, new in EXTRA.get(name, []):
        assert t.count(old) == 1, (name, old)
        t = t.replace(old, new)
    json.loads(t)
    p.write_text(t, encoding="utf-8")
    print(f"{name}: แก้แล้ว")


if __name__ == "__main__":
    for n in ("bolt_beam", "bolt_core", "bolt_arcs", "bolt_rings"):
        patch(n)
