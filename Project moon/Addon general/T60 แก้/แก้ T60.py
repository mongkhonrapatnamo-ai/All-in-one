# แก้แอดออน T60 (23 ต.ค. 2026) — ผู้ใช้: "แอดออนนี้มีปัญหานิดหน่อย ติดตรงอนิเมชั่นมันซ้อนกัน แล้วก็โมเดลบางจุดมันต่อกันไม่ถูกจุด"
#   ต้นฉบับ (T60.mcaddon ใน Downloads ไม่แตะ) -> ต้นฉบับ\ -> แก้แล้ว\ -> T60 (แก้แล้ว).mcaddon
#   1) อนิเมชั่นซ้อน: V2 เล่น tail (แกว่งช้า 8.4 วิ) + tail2 (สะบัดเร็ว 0.92 วิ) พร้อมกันบนกระดูกหางชุดเดียวกัน
#      -> มุมบวกกันเกือบ 2 เท่า (รวม 153° จาก 70 / 91) หางบิดเกินจนข้อต่อแยก
#      แก้: ยืนนิ่ง = tail / เดิน-วิ่ง = tail2 ค่อย ๆ สลับ (v.t60_move 0..1 เป็นน้ำหนักท่า) — wing เล่นตลอดเหมือนเดิม
#   2) จุดต่อ: v2_tail2 (หางท่อน 2) pivot อยู่กลางท่อน (y 13.0) ห่างโคนที่ต่อท่อน 1 (y 16.27) 3.3 หน่วย = หมุนแล้วท่อนหลุดจากโคน
#      แก้: ย้าย pivot ไปที่โคนท่อน (ตำแหน่งเมชไม่เปลี่ยน) / ข้อต่ออื่น (หาง 3-6 ปีก หู เขา) อยู่ตรงจุดต่อแล้ว ไม่แตะ
#   3) เวอร์ชัน BP/RP +1 (import ทับของเดิมได้) — อย่างอื่นเท่าต้นฉบับทุกไฟล์
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(r"C:\Users\Admin\Downloads\T60 แก้")
SRC, OUT = HERE / "ต้นฉบับ", HERE / "แก้แล้ว"
MCADDON = HERE / "T60 (แก้แล้ว).mcaddon"
TAIL2_PIVOT = [-0.03229, 16.27, 2.17]      # โคนหางท่อน 2 (กลางปลายบนของเมช) — ตรงกับปลายบนของท่อน 1 (16.39)

if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(SRC, OUT)
RP, BP = OUT / "T60 RP", OUT / "T60 BP"

# 1) attachable V2: สลับท่าหางตามการเดิน
p = RP / "attachables/t60_v2.json"
d = json.loads(p.read_text(encoding="utf-8-sig"))
desc = d["minecraft:attachable"]["description"]
sc = desc["scripts"]
sc["pre_animation"] = [x for x in sc["pre_animation"] if "t60_move" not in x] + [
    "v.t60_move = math.lerp(v.t60_move ?? 0.0, (q.modified_move_speed > 0.1) ? 1.0 : 0.0, 0.15);"]
sc["animate"] = ["wing", {"tail": "1.0 - v.t60_move"}, {"tail2": "v.t60_move"}]
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")   # ต้นฉบับ LF
print("attachable t60_v2:", sc["animate"])

# 2) v2.geo.json: pivot หางท่อน 2 (แก้เฉพาะตัวเลข 3 ตัวของ bone นี้ — รูปแบบไฟล์เดิม)
p = RP / "models/entity/t60/v2.geo.json"
t = p.read_text(encoding="utf-8-sig")
m = re.search(r'("name": "v2_tail2",\s*"parent": "v2_tail1",\s*"pivot": \[)([^\]]*)(\])', t)
if not m:
    raise SystemExit("✘ หา pivot ของ v2_tail2 ไม่เจอ")
ind = re.search(r"\n(\s*)-?\d", m.group(2)).group(1)
t = t[:m.start(2)] + "".join(f"\n{ind}{v}" + ("," if i < 2 else "") for i, v in enumerate(TAIL2_PIVOT)) + "\n" + ind[:-2] + t[m.end(2):]
g = json.loads(t)
b = next(x for x in g["minecraft:geometry"][0]["bones"] if x["name"] == "v2_tail2")
assert b["pivot"] == TAIL2_PIVOT, b["pivot"]
p.write_text(t, encoding="utf-8", newline="\n")
print("v2_tail2 pivot ->", b["pivot"])

# 3) เวอร์ชัน +1
ver = None
for mf in (BP / "manifest.json", RP / "manifest.json"):
    md = json.loads(mf.read_text(encoding="utf-8-sig"))
    def bump(v):
        return v[:2] + [v[2] + 1]
    md["header"]["version"] = bump(md["header"]["version"])
    for mo in md.get("modules", []):
        mo["version"] = bump(mo["version"])
    for dep in md.get("dependencies", []):
        if "uuid" in dep and isinstance(dep.get("version"), list):
            dep["version"] = bump(dep["version"])
    ver = md["header"]["version"]
    mf.write_text(json.dumps(md, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("เวอร์ชัน ->", ver)

# ตรวจ JSON ทุกไฟล์ + แพ็ก .mcaddon (โครงเดียวกับต้นฉบับ: T60 BP/ + T60 RP/)
for f in OUT.rglob("*.json"):
    json.loads(f.read_text(encoding="utf-8-sig"))
with zipfile.ZipFile(MCADDON, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(OUT.rglob("*")):
        if f.is_file():
            z.write(f, f.relative_to(OUT).as_posix())
print("->", MCADDON, len(zipfile.ZipFile(MCADDON).namelist()), "ไฟล์")
