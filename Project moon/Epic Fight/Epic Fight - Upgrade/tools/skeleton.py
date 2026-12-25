# -*- coding: utf-8 -*-
# skeleton.py — โครงกระดูกกลางของตัวละคร (19 ก.ย.)
#
# หลักการ: geometry ทุกชิ้นที่ "เป็นส่วนของตัวละคร" (ตัว / ดาบ / ขวาน / มีดคู่) ต้องมีโครง bone ชุดเดียวกัน
# ทั้ง bone P* ของ Epic Fight และ bone ชื่อ vanilla (root/waist/body/head/rightArm/…) ที่คั่นอยู่ในสาย
# เพราะอนิเมชั่นใส่ตามชื่อลงทุก geometry — ถ้าดาบไม่มี bone `rightArm` แต่ตัวมี พออีโมทหมุน rightArm
# แขนหมุนแต่ดาบไม่หมุน
#
# ลำดับสาย (19 ก.ย. — จัดให้ bone ชื่อ vanilla เป็น "แม่" ของท่อน P* เพื่อให้แอดออนอื่นที่สั่ง
# playAnimation ด้วย bone ชื่อ vanilla (อีโมท / ท่าล้มของ Player-Revival) ขยับตัวเราได้):
#   PRoot > root > waist > PWaist > body > PBody1 > PBody2 > rightArm > PRightArm1 > PRightArm2 > มือ…
#                                          |                > leftArm  > PLeftArm1  > PLeftArm2
#                                          > head > PHead
#                       > rightLeg > PRightLeg1 > PRightLeg2      (ขาอยู่ใต้ root ไม่ใช่ waist เหมือน vanilla)
#                       > leftLeg  > PLeftLeg1  > PLeftLeg2
#   bone vanilla ทุกตัวไม่มี rotation และ pivot เท่าท่อน P* ที่มันครอบ -> ท่าของ Epic Fight ไม่เปลี่ยนเลย
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc

RP = _pp.pack_str('E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP/')
BODY = RP + 'models/entity/EpicFight_body.geo.json'

# bone -> (แม่ใหม่, pivot ที่ต้องเป็น หรือ None = คงของเดิม)
CHAIN = {
    'root':       ('PRoot',      [0, 0, 0]),
    'waist':      ('root',       [0, 12, 0]),
    'PWaist':     ('waist',      None),
    'body':       ('PWaist',     [0, 24, 0]),
    'PBody1':     ('body',       None),
    'head':       ('body',       [0, 24, 0]),
    'PHead':      ('head',       None),
    'rightArm':   ('PBody2',     [-5, 22, 0]),
    'PRightArm1': ('rightArm',   None),
    'PRightArm2': ('PRightArm1', None),
    'leftArm':    ('PBody2',     [5, 22, 0]),
    'PLeftArm1':  ('leftArm',    None),
    'PLeftArm2':  ('PLeftArm1',  None),
    'rightLeg':   ('root',       [-1.9, 12, 0]),
    'PRightLeg1': ('rightLeg',   None),
    'leftLeg':    ('root',       [1.9, 12, 0]),
    'PLeftLeg1':  ('leftLeg',    None),
}
# bone ที่ถือเป็น "โครง" (ไม่มี cube) ที่ geometry อาวุธต้องมีครบ — ลำดับ = ลำดับเขียน (แม่มาก่อนลูก)
SKELETON = ['PRoot', 'root', 'waist', 'PWaist', 'body', 'PBody1', 'PBody2',
            'rightArm', 'PRightArm1', 'PRightArm2', 'leftArm', 'PLeftArm1', 'PLeftArm2',
            'head', 'PHead', 'rightLeg', 'PRightLeg1', 'PRightLeg2', 'leftLeg', 'PLeftLeg1', 'PLeftLeg2']


def fix_body(bones):
    """จัดสายแม่-ลูกของ bone โครงในโมเดลตัว (list of bone dict) ให้เป็นตาม CHAIN — คืน (จำนวนที่แก้, รายการ)"""
    by = {b['name']: b for b in bones}
    changed = []
    for name, (parent, pivot) in CHAIN.items():
        b = by.get(name)
        if b is None:
            raise SystemExit('โมเดลตัวไม่มี bone %s' % name)
        if b.get('parent') != parent:
            changed.append('%s: %s -> %s' % (name, b.get('parent'), parent)); b['parent'] = parent
        if pivot is not None and [round(x, 4) for x in b.get('pivot', [0, 0, 0])] != pivot:
            changed.append('%s pivot %s -> %s' % (name, b.get('pivot'), pivot)); b['pivot'] = pivot
        if b.get('rotation') and any(abs(x) > 1e-9 for x in b['rotation']) and name in ('root', 'waist', 'body', 'head', 'rightArm', 'leftArm', 'rightLeg', 'leftLeg'):
            changed.append('%s rotation %s -> ลบ' % (name, b['rotation'])); del b['rotation']
    # ตรวจว่าไม่มีวงวน
    for b in bones:
        seen, cur = set(), b['name']
        while cur:
            assert cur not in seen, ('วงวน', b['name']); seen.add(cur)
            cur = by[cur].get('parent') if cur in by else None
    return changed


def load_skeleton():
    """โครงจากโมเดลตัว (หลัง fix แล้ว) = list ของ bone dict {name, parent, pivot} เฉพาะ SKELETON เรียงแม่ก่อนลูก"""
    body = jsonc.load(BODY)['minecraft:geometry'][0]
    by = {b['name']: b for b in body['bones']}
    out = []
    for n in SKELETON:
        b = by[n]
        nb = {'name': n, 'pivot': list(b['pivot'])}
        if b.get('parent'): nb['parent'] = b['parent']
        if b.get('rotation') and any(abs(x) > 1e-9 for x in b['rotation']): nb['rotation'] = list(b['rotation'])
        out.append(nb)
    # ยืนยันว่าแม่ของทุกตัวอยู่ในโครง
    names = {b['name'] for b in out}
    for b in out:
        assert b.get('parent') in names or b['name'] == 'PRoot', ('แม่ของ %s (%s) ไม่อยู่ในโครง' % (b['name'], b.get('parent')))
    return out


def apply_skeleton(bones, skeleton):
    """ใส่โครงลง geometry อาวุธ: bone ชื่อโครงถูกแทนด้วยของกลาง (แม่/pivot) ตัวอื่นคงเดิม — คืน list ใหม่ (โครงก่อน แล้วตามด้วยของเดิมที่ไม่ใช่โครง)"""
    sk = {b['name'] for b in skeleton}
    rest = [b for b in bones if b['name'] not in sk]
    names = sk | {b['name'] for b in rest}
    for b in rest:
        assert b.get('parent') in names, ('bone %s แม่ %s ไม่มี' % (b['name'], b.get('parent')))
    return [dict(b) for b in skeleton] + rest
