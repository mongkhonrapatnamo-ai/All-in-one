# -*- coding: utf-8 -*-
# build_armor_pieces.py — แปลง armor-model.bbmodel (โปรเจกต์ Blockbench ของผู้ใช้)
#   -> RP/models/entity/mb_player_armor.geo.json
#      = geometry.player.armor.helmet / chestplate / leggings / boots  (ทับของเกม)
#
# ทำไมทับ geometry แทนที่จะเขียน attachable 24 ไฟล์:
#   attachable เกราะ .player.json ของเกมทุกวัสดุชี้มาที่ 4 identifier นี้อยู่แล้ว
#   (รวมของหนังที่ย้อมสี, trim, และวัสดุใหม่อย่างทองแดงที่ไม่มีไฟล์ใน samples)
#   -> เปลี่ยน geometry ที่เดียว เกราะทุกชนิดเข้าโมเดลใหม่หมด ไม่ต้องแตะ attachable เลย
#   (พิสูจน์แล้วว่าการทับ identifier ของเกมจาก RP ทำได้: mb_worn_head.geo.json / เกราะรอบ 13 ก.ย.)
#
# โครง bone ของแต่ละชิ้น (เหตุผลเต็มอยู่ใน CLAUDE.md ข้อ 7.10):
#   bone ยึด (anchor) ชื่อ vanilla + pivot เท่า steve เป๊ะ  ->  ใช้เกาะโครง steve ตอนปิด combat
#     waist -> body -> head / rightArm / leftArm / rightLeg / leftLeg
#   bone ชิ้นจริง ชื่อ = bone ของโมเดลเรา (PHead, PBody1, PRightArm2 ...) pivot เท่าโมเดลเรา
#     เป็นลูกของ anchor  -> เปิด combat: ถูกจับไปเกาะท่อนนั้นตามชื่อ (แขนบน/ล่างงอแยกกัน)
#                           ปิด combat: ไม่มีชื่อนี้ใน steve -> ตามแม่ = ทั้งแขนแข็งท่อนเดียว
#
# กติกาฝั่ง Blockbench (armor-model.bbmodel):
#   - กล่องเกราะอยู่ในกลุ่ม P* ของท่อนที่มันต้องตาม
#   - ชื่อกล่องขึ้นต้น helmet_ / chest_ / legs_ / boots_ = อยู่ชิ้นไหน
#   - Save .bbmodel พอ (export geo แล้วชื่อกล่องหาย แยกชิ้นไม่ได้)
#
#   python "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/build_armor_pieces.py"

import json, os, sys

BB = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/armor-model.bbmodel'
OUT = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP/models/entity/mb_player_armor.geo.json'

PIECES = {   # คำนำหน้าชื่อกล่อง -> identifier ของเกม
    'helmet_': 'geometry.player.armor.helmet',
    'chest_': 'geometry.player.armor.chestplate',
    'legs_': 'geometry.player.armor.leggings',
    'boots_': 'geometry.player.armor.boots',
}

# anchor: ชื่อ -> (pivot ของ steve, parent)  — ห้ามเปลี่ยนตัวเลข ต้องเท่า humanoid.custom ของเกม
ANCHORS = [
    ('waist', [0, 12, 0], None),
    ('body', [0, 24, 0], 'waist'),
    ('head', [0, 24, 0], 'body'),
    ('rightArm', [-5, 22, 0], 'body'),
    ('leftArm', [5, 22, 0], 'body'),
    ('rightLeg', [-1.9, 12, 0], 'body'),
    ('leftLeg', [1.9, 12, 0], 'body'),
]
# bone ของโมเดลเรา -> เกาะใต้ anchor ไหน (ที่เหลือใช้แม่ตาม outliner ของ Blockbench)
ANCHOR_OF = {
    'PHead': 'head', 'PBody1': 'body', 'PBody2': 'body',
    'PRightArm1': 'rightArm', 'PLeftArm1': 'leftArm',
    'PRightLeg1': 'rightLeg', 'PLeftLeg1': 'leftLeg',
}
NOT_A_PIECE_BONE = {'PRoot', 'PWaist'}   # โครงบนสุดของโมเดลเรา ไม่เอามาใส่ในเกราะ

def neg_x(v): return [-v[0], v[1], v[2]]

def face_uv(name, uv):
    """Blockbench [x1,y1,x2,y2] -> Bedrock {uv, uv_size} (สูตรเดียวกับที่ Blockbench export เอง
    ตรวจกับ EpicFight_body.geo.json แล้ว: up/down ใช้มุมตรงข้าม)"""
    x1, y1, x2, y2 = uv
    if name in ('up', 'down'):
        return {'uv': [x2, y2], 'uv_size': [x1 - x2, y1 - y2]}
    return {'uv': [x1, y1], 'uv_size': [x2 - x1, y2 - y1]}

def cube_to_bedrock(e):
    f, t = e['from'], e['to']
    c = {'origin': [-t[0], f[1], f[2]], 'size': [t[0] - f[0], t[1] - f[1], t[2] - f[2]]}
    if e.get('inflate'):
        c['inflate'] = e['inflate']
    if any(abs(r) > 1e-9 for r in e.get('rotation', [0, 0, 0])):
        c['pivot'] = neg_x(e.get('origin', [0, 0, 0]))
        r = e['rotation']; c['rotation'] = [-r[0], -r[1], r[2]]
    c['uv'] = {n: face_uv(n, e['faces'][n]['uv']) for n in ('north', 'east', 'south', 'west', 'up', 'down') if n in e['faces']}
    return c

d = json.load(open(BB, encoding='utf-8'))
groups = {g['uuid']: g for g in d['groups']}
elems = {e['uuid']: e for e in d['elements']}

# เดิน outliner: กลุ่ม -> (แม่, กล่องเกราะที่อยู่ในกลุ่มนั้น)
bones = {}        # ชื่อ bone -> {'pivot', 'parent', 'cubes': {piece: [cube...]}}
order = []
skipped = []
def walk(nodes, parent):
    for n in nodes:
        if isinstance(n, dict):
            g = groups[n['uuid']]
            bones[g['name']] = {'pivot': neg_x(g['origin']), 'parent': parent, 'cubes': {}}
            order.append(g['name'])
            if any(abs(r) > 1e-9 for r in g.get('rotation', [0, 0, 0])):
                sys.exit('กลุ่ม %s มี rotation ไม่เป็น 0 — โครงเกราะต้องตรงกับโมเดลตัว (rotation 0)' % g['name'])
            walk(n.get('children', []), g['name'])
        else:
            e = elems[n]
            if e.get('type', 'cube') != 'cube':
                skipped.append(e['name']); continue
            piece = next((p for p in PIECES if e['name'].startswith(p)), None)
            if not piece:
                continue     # กล่องตัวคน (PBody1 ฯลฯ) ไม่ใช่เกราะ
            if parent in NOT_A_PIECE_BONE or parent is None:
                sys.exit('กล่อง %s อยู่ในกลุ่ม %s — ต้องอยู่ในกลุ่มท่อน P* (PHead/PBody1/PRightArm2 ...)' % (e['name'], parent))
            bones[parent]['cubes'].setdefault(piece, []).append(e)
walk(d['outliner'], None)

def chain_to_anchor(name):
    """รายชื่อ bone จากตัวเองขึ้นไปจนถึงตัวที่มี anchor (รวมตัวเอง)"""
    out = []
    while name and name not in NOT_A_PIECE_BONE:
        out.append(name)
        if name in ANCHOR_OF:
            break
        name = bones[name]['parent']
    return out

geos = []
report = []
for prefix, ident in PIECES.items():
    used = set()
    for name in order:
        if prefix in bones[name]['cubes']:
            used.update(chain_to_anchor(name))
    if not used:
        report.append('  %-38s (ไม่มีกล่องขึ้นต้น %s — ข้าม)' % (ident, prefix))
        continue
    out_bones = [{'name': n, 'pivot': p, **({'parent': par} if par else {})} for n, p, par in ANCHORS]
    for name in order:
        if name not in used:
            continue
        b = bones[name]
        parent = ANCHOR_OF.get(name, b['parent'])
        ob = {'name': name, 'parent': parent, 'pivot': b['pivot']}
        cubes = [cube_to_bedrock(e) for e in b['cubes'].get(prefix, [])]
        if cubes:
            ob['cubes'] = cubes
        out_bones.append(ob)
    geos.append({
        'description': {
            'identifier': ident,
            'texture_width': 64, 'texture_height': 32,
            'visible_bounds_width': 4, 'visible_bounds_height': 4, 'visible_bounds_offset': [0, 1, 0],
        },
        'bones': out_bones,
    })
    n_cubes = sum(len(b.get('cubes', [])) for b in out_bones)
    report.append('  %-38s %2d กล่อง  bone: %s' % (ident, n_cubes, ', '.join(b['name'] for b in out_bones if b.get('cubes'))))

# ตรวจว่า parent ทุกตัวมีจริงในชิ้นเดียวกัน
for g in geos:
    names = {b['name'] for b in g['bones']}
    for b in g['bones']:
        if b.get('parent') and b['parent'] not in names:
            sys.exit('%s: bone %s อ้าง parent %s ที่ไม่มี' % (g['description']['identifier'], b['name'], b['parent']))

HEADER = '''// สร้างโดย tools/build_armor_pieces.py จาก armor-model.bbmodel — ห้ามแก้มือ รันสคริปต์ใหม่แทน
// ทับ geometry.player.armor.* ของเกม = เกราะทุกวัสดุ (รวมหนัง/trim/ทองแดง) ใช้โครงนี้ทั้งสองโหมด
// โครง: anchor ชื่อ vanilla (pivot steve) -> bone ชื่อ P* ของโมเดลเรา (pivot โมเดลเรา) ดู CLAUDE.md ข้อ 7.10
'''
body = json.dumps({'format_version': '1.12.0', 'minecraft:geometry': geos}, ensure_ascii=False, indent='\t')
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(HEADER + body + '\n')

print('เขียน ' + OUT)
print('\n'.join(report))
if skipped:
    print('ข้าม element ที่ไม่ใช่กล่อง:', skipped)
