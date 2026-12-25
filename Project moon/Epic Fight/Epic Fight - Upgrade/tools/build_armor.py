# -*- coding: utf-8 -*-
# สร้าง RP/models/entity/mb_player_armor.geo.json
#   = เกราะ vanilla ฉบับที่ "เข้ากับโครง Epic Fight"
#
# ปัญหาเดิม: geometry.player.armor.* ของเกมปั้นตามหุ่น steve
#   - แขนกล่องเดียวสูง 12 ผูกกับ bone rightArm ซึ่งของเรา = "ต้นแขน" เท่านั้น
#     พอศอกงอ เกราะท่อนปลายเลยทะลุออกมา (รูปที่ผู้ใช้ส่ง 13 ก.ย.)
#   - ขากล่องเดียวสูง 12 ผูกกับ bone rightLeg ซึ่งของเรา = "แข้ง" (ใต้ PRightLeg2)
#     -> เกราะขาทั้งท่อนหมุนตามแข้ง = เพี้ยนหนักตอนเดิน
#   - แขนของเรากว้าง 3 (ทรง slim) แต่เกราะ vanilla กว้าง 4
#
# วิธีแก้: เอา "กล่องจริงของโมเดลเรา" มาทำเป็นเกราะ แล้วแยกชิ้นตาม bone ที่
# มีอยู่ทั้งในโมเดลเราและโมเดล steve (สำคัญ: ถ้าใช้ bone ที่ steve ไม่มี
# โหมดปกติจะพัง) — bone ที่ใช้ได้ทั้งสองฝั่ง:
#
#   bone         โมเดลเรา        steve           ใช้แปะอะไร
#   body         PBody2 (อก)     ลำตัวทั้งท่อน   เกราะอก
#   rightArm     PRightArm1      แขนทั้งท่อน     เกราะต้นแขน
#   rightPants   PRightLeg1      ขาทั้งท่อน      เกราะต้นขา
#   rightLeg     PRightLeg2      ขาทั้งท่อน      เกราะแข้ง/รองเท้า
#   head / hat   PHead           หัว             หมวก
#
# *** ข้อจำกัดที่ยังเหลือ ***
# ท่อนปลายแขน (PRightArm2) ไม่มี bone ชื่อร่วมกับ steve เลย -> เกราะแขน
# เลยมีแค่ท่อนบน (เท็กซ์เจอร์ส่วนปลายแขนจะไม่ถูกวาด) ถ้ายอมให้โหมดปกติเพี้ยนได้
# ค่อยเพิ่ม bone ชื่อ PRightArm2/PLeftArm2 ในตาราง EXTRA ข้างล่าง
#
# UV: กล่องของโมเดลเราใช้ผัง 64x64 มาตรฐาน ซึ่งครึ่งบน (แถว 0-31) ตรงกับ
# ผังเท็กซ์เจอร์เกราะ 64x32 พอดีอยู่แล้ว -> ก๊อป uv มาได้ตรง ๆ ไม่ต้องคำนวณใหม่
#
#   python "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/build_armor.py"

import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc

PROJ = _pp.pack_str('E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/')
SRC = PROJ + 'RP/models/entity/EpicFight_body.geo.json'
OUT = PROJ + 'RP/models/entity/mb_player_armor.geo.json'

# ===== ปุ่มปรับ: เกราะอ้วนกว่าตัวเท่าไหร่ =====
#  ชั้นสกินด้านนอกของโมเดลเราใช้ inflate 0.25 อยู่แล้ว
#  เกราะต้องมากกว่านั้นไม่งั้นซ้อนกันจนลายกะพริบ (z-fighting)
INFLATE = 0.45
INFLATE_HAT = 0.75      # หมวกชั้นนอก (vanilla ใช้ 0.5 กับหุ่นที่ไม่มีชั้นสกิน)

src = jsonc.load(SRC)['minecraft:geometry'][0]
bones = {b['name']: b for b in src['bones']}

def base_cube(bone_name):
    """กล่อง 'ชั้นใน' ของ bone นั้น (ตัวที่ไม่ใช่ชั้นสกิน inflate 0.25)"""
    b = bones.get(bone_name)
    if not b or not b.get('cubes'):
        sys.exit('ไม่เจอ bone หรือกล่องของ ' + bone_name)
    for c in b['cubes']:
        if abs(c.get('inflate', 0.0)) < 0.1:
            return c
    sys.exit('ไม่เจอกล่องชั้นในของ ' + bone_name)

def armor_cube(bone_name, inflate=INFLATE):
    c = dict(base_cube(bone_name))
    c['inflate'] = inflate
    return c

# ---------- bone ของเกราะ: ชื่อ -> (pivot, parent, ลิสต์กล่อง) ----------
#  pivot ยกมาจากโมเดลเราเพื่อให้จุดหมุนตรงกัน
P = lambda n: bones[n]['pivot']

TORSO = [armor_cube('PBody1'), armor_cube('PBody2')]
ARM_R = [armor_cube('PRightArm1')]
ARM_L = [armor_cube('PLeftArm1')]
THIGH_R = [armor_cube('PRightLeg1')]
THIGH_L = [armor_cube('PLeftLeg1')]
SHIN_R = [armor_cube('PRightLeg2')]
SHIN_L = [armor_cube('PLeftLeg2')]
HEAD = [armor_cube('PHead')]
HAT = [armor_cube('PHead', INFLATE_HAT)]

def bone(name, pivot, parent=None, cubes=None):
    b = {'name': name, 'pivot': list(pivot)}
    if parent: b['parent'] = parent
    if cubes: b['cubes'] = [json.loads(json.dumps(c)) for c in cubes]
    return b

def geo(ident, parts):
    """parts = dict ชื่อ bone -> ลิสต์กล่อง (ไม่มีชื่อ = bone เปล่า ไม่วาดอะไร)"""
    return {
        'description': {
            'identifier': ident,
            'texture_width': 64, 'texture_height': 32,
            'visible_bounds_width': 4, 'visible_bounds_height': 4,
            'visible_bounds_offset': [0, 1, 0],
        },
        'bones': [
            bone('waist', P('PWaist')),
            bone('body', P('PBody2'), 'waist', parts.get('body')),
            bone('head', P('PHead'), 'body', parts.get('head')),
            bone('hat', P('PHead'), 'head', parts.get('hat')),
            bone('rightArm', P('PRightArm1'), 'body', parts.get('rightArm')),
            bone('leftArm', P('PLeftArm1'), 'body', parts.get('leftArm')),
            bone('rightPants', P('PRightLeg1'), 'waist', parts.get('rightPants')),
            bone('leftPants', P('PLeftLeg1'), 'waist', parts.get('leftPants')),
            bone('rightLeg', P('PRightLeg2'), 'rightPants', parts.get('rightLeg')),
            bone('leftLeg', P('PLeftLeg2'), 'leftPants', parts.get('leftLeg')),
        ],
    }

out = {'format_version': '1.16.0', 'minecraft:geometry': [
    # ชื่อ identifier ต้องตรงกับที่ attachable เกราะของเกมเรียก (ทับของเดิม)
    geo('geometry.player.armor.helmet', {'head': HEAD, 'hat': HAT}),
    geo('geometry.player.armor.chestplate', {'body': TORSO, 'rightArm': ARM_R, 'leftArm': ARM_L}),
    geo('geometry.player.armor.leggings', {'body': [armor_cube('PBody1')],
                                           'rightPants': THIGH_R, 'leftPants': THIGH_L}),
    geo('geometry.player.armor.boots', {'rightLeg': SHIN_R, 'leftLeg': SHIN_L}),
]}

with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent='\t')

print('เขียน ' + OUT)
for g in out['minecraft:geometry']:
    n = sum(len(b.get('cubes', [])) for b in g['bones'])
    used = [b['name'] for b in g['bones'] if b.get('cubes')]
    print('  %-40s %d กล่อง  (%s)' % (g['description']['identifier'], n, ', '.join(used)))
