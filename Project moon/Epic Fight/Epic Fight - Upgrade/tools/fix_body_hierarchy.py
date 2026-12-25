# -*- coding: utf-8 -*-
# fix_body_hierarchy.py — จัดสาย bone ของโมเดลตัว (EpicFight_body.geo.json) ให้ "bone ชื่อ vanilla เป็นแม่ของท่อน P*"
# แล้วก๊อปโครงเดียวกันไปให้ geometry อาวุธทุกชิ้น (ดาบ / ขวาน / มีดคู่)
#
#   python "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/fix_body_hierarchy.py"
#
# ทำไม (19 ก.ย.): แอดออนอื่น (Titan Emote, Player-Revival) สั่ง player.playAnimation() ด้วยคลิปที่คีย์
#   root / waist / body / head / rightArm / leftArm / rightLeg / leftLeg (ชื่อ vanilla)
#   เดิม bone พวกนี้ในโมเดลเราเป็น "ลูก" ของท่อน P* (ไว้ให้เกราะเกาะ) -> หมุนแล้วไม่มีอะไรขยับ = อีโมทไม่ขึ้น
#   ตอนนี้ย้ายให้เป็น "แม่" (pivot เท่ากัน ไม่มี rotation) -> หมุน rightArm = ทั้งแขน (PRightArm1+2) หมุนตาม
#   ท่าของ Epic Fight ไม่เปลี่ยน เพราะคีย์ P* เหมือนเดิม และ bone vanilla ไม่เคยถูกคลิปเราแตะ
#
# *** Blockbench export ทับ EpicFight_body.geo.json เมื่อไหร่ ต้องรันไฟล์นี้ซ้ำ *** (แล้วมันรัน build_weapon_geo ต่อให้)
# แผนผังโครงอยู่ใน tools/skeleton.py (CHAIN)
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsonc, skeleton

RP = skeleton.RP
BODY = skeleton.BODY
SWORD = RP + 'models/entity/EpicFight_sword.geo.json'


def dump_geo(path, geo, header, per_line=True):
    """เขียน geometry: header คอมเมนต์ + JSON ที่ bone ละบรรทัด (อ่าน diff ง่าย)"""
    g = geo['minecraft:geometry'][0]
    bones = g['bones']
    head = dict(geo); head['minecraft:geometry'] = [{k: v for k, v in g.items() if k != 'bones'}]
    s = json.dumps(head, ensure_ascii=False, separators=(',', ':'))
    assert s.endswith('}]}')
    s = s[:-3] + ',"bones":[\n' + ',\n'.join(json.dumps(b, ensure_ascii=False, separators=(',', ':')) for b in bones) + '\n]}]}\n'
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(header + s)


# ---------- 1) โมเดลตัว ----------
geo = jsonc.load(BODY)
bones = geo['minecraft:geometry'][0]['bones']
changed = skeleton.fix_body(bones)
# เรียงให้แม่มาก่อนลูกเสมอ (Bedrock ไม่บังคับ แต่อ่านง่าย + bonecheck)
by = {b['name']: b for b in bones}
ordered, seen = [], set()
def add(n):
    if n in seen: return
    p = by[n].get('parent')
    if p and p in by: add(p)
    seen.add(n); ordered.append(by[n])
for b in bones: add(b['name'])
header = '''// EpicFight_body.geo.json — โมเดลตัวละคร Epic Fight (Blockbench export ของผู้ใช้ + จัดสาย bone ด้วย tools/fix_body_hierarchy.py)
// *** Blockbench export ทับไฟล์นี้เมื่อไหร่ ให้รัน python tools/fix_body_hierarchy.py ซ้ำ ***
//
// สาย bone (19 ก.ย.): bone ชื่อ vanilla (root/waist/body/head/rightArm/leftArm/rightLeg/leftLeg) เป็น "แม่" ของท่อน P*
//   PRoot > root > waist > PWaist > body > PBody1 > PBody2 > rightArm > PRightArm1 > PRightArm2 > mb_hand_r3 > mb_hand_r > rightItem
//                                          |                > leftArm  > PLeftArm1  > PLeftArm2  > … > leftItem
//                                          > head > PHead > hat / helmet
//                       > rightLeg > PRightLeg1 > PRightLeg2 > rightBoot / rightSock   (rightLegging / rightPants อยู่ท่อนบน)
//   - คลิปของเราคีย์เฉพาะ P* -> bone vanilla ไม่มี rotation = ท่าเหมือนเดิมเป๊ะ
//   - แอดออนอื่นที่ playAnimation ด้วยชื่อ vanilla (อีโมท / ท่าล้ม) -> หมุนทั้งท่อน P* ที่อยู่ใต้มัน = ใช้ร่วมกันได้
//   - เกราะ/attachable ที่เกาะชื่อ vanilla ยังเกาะได้เหมือนเดิม (pivot เท่า steve)
// จุดแขวนไอเทม: rightItem / leftItem (I ใหญ่) pivot [±6,14,1] ใต้ mb_hand_* — ค่าล็อค ห้ามใส่ rotation [90,0,-90]
// ห้ามมี bone ชื่อโหล ๆ (bone/bone2/bone3) ในไฟล์นี้ (ชนกับแอดออนอื่น)
'''
dump_geo(BODY, geo, header)
print('ตัว: แก้ %d จุด' % len(changed)); [print('   ', c) for c in changed]

# ---------- 2) ดาบ (โครงเดียวกัน + bone ดาบเดิม) ----------
sk = skeleton.load_skeleton()
sg = jsonc.load(SWORD)
sg['minecraft:geometry'][0]['bones'] = skeleton.apply_skeleton(sg['minecraft:geometry'][0]['bones'], sk)
dump_geo(SWORD, sg, '// EpicFight_sword.geo.json — คาตานะในมือ (โครง bone เดียวกับตัว จาก tools/fix_body_hierarchy.py + bone3/bone/bone2 ของดาบ) — โครงห้ามแก้มือ\n')
print('ดาบ: โครง %d bone + bone ดาบ %d' % (len(sk), len(sg['minecraft:geometry'][0]['bones']) - len(sk)))

# ---------- 3) ขวาน / มีดคู่ ----------
r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_weapon_geo.py')])
if r.returncode != 0: sys.exit('build_weapon_geo.py พัง')

# ---------- 4) ทรงแขน เล็ก/ใหญ่ (21 ก.ย.) ----------
r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_arm_variants.py')])
if r.returncode != 0: sys.exit('build_arm_variants.py พัง')
print('เสร็จ: รัน node bonecheck.js ต่อ')
