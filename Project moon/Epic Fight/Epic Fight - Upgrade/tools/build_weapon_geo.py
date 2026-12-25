# -*- coding: utf-8 -*-
# build_weapon_geo.py — สร้าง geometry "อาวุธในมือตอนเปิด combat" จากโมเดล attachable ของผู้ใช้
#   RP/models/entity/axe-epicfight.geo.json     (geometry.axe-epicfight    — attachable, จาก Epic Fight 4)
#   RP/models/entity/dagger-epicfight.geo.json  (geometry.dagger-epicfight)
#      -> RP/models/entity/mb_player_axe.geo.json     (geometry.mb_player_axe)
#      -> RP/models/entity/mb_player_dagger.geo.json  (geometry.mb_player_dagger)
#
# หลักการเดียวกับคาตานะ (EpicFight_sword.geo.json): โครง bone ชุด PRoot…PRightArm2 เหมือนตัวคนเป๊ะ
# แล้วเอา bone อาวุธของผู้ใช้ (pivot/rotation/เมช ไม่แตะเลย) ไปแขวนใต้ท่อนที่มัน binding ไว้
#   binding 'rightarm' -> PRightArm2 (ปลายแขนขวา)   'leftarm' -> PLeftArm2   'body' -> PBody2
# พิกัดในโมเดลของผู้ใช้เป็นกรอบผู้เล่น (0 = ใต้เท้า, 24 = ไหล่) ซึ่งท่า bind pose ของโมเดลเรา
# เท่ากับ steve -> วางตรงมือพอดีโดยไม่ต้องคำนวณ (แบบเดียวกับ bone3 ของคาตานะ)
#
# ชุด "สะพายหลัง" (*-offhand) ไม่เอามา — ตอนใส่มือซ้าย attachable วาดเองได้ทั้งสองโหมด
# (binding 'body' เกาะ helper bone `body` ใต้ PBody2 ของโมเดลเราได้)
#
# (17 ก.ย.) ถ้ามี source-models/<w>-model.geo.json (rig <w>-model.bbmodel ที่ผู้ใช้แก้แล้ว File > Export > Bedrock Geometry)
#   จะใช้ไฟล์นั้นแทน: เอา bone อาวุธทั้งหมดตามที่ผู้ใช้จัดไว้ใน rig (parent/pivot/เมช) ไม่แตะเลย
#   (18 ก.ย. ค่ำ) ไม่ต้องรอผู้ใช้ export: python tools/export_rig_geo.py <w> สร้างไฟล์นั้นจาก .bbmodel ให้เอง (ตรวจแล้วตรงกับ Blockbench)
#
#   python "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/build_weapon_geo.py"

import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc, skeleton as SK

RP = _pp.pack_str('E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP/')
BODY = RP + 'models/entity/EpicFight_body.geo.json'

WEAPONS = [
    # (ไฟล์ต้นทาง, identifier ปลายทาง, ไฟล์ปลายทาง, root ที่ตัดทิ้ง)
    ('axe-epicfight.geo.json', 'geometry.mb_player_axe', 'mb_player_axe.geo.json', {'axe-offhand'}),
    ('dagger-epicfight.geo.json', 'geometry.mb_player_dagger', 'mb_player_dagger.geo.json', {'dagger-offhand'}),
]
PARENT_OF_BINDING = {'rightarm': 'PRightArm2', 'leftarm': 'PLeftArm2', 'body': 'PBody2'}
# (18 ก.ย.) locator สำหรับ particle ที่อนิเมชั่นยิง (animations/mb_fx.animation.json อ้างชื่อพวกนี้)
#   พิกัดโมเดล (1/16 บล็อก) ในกรอบ bind pose ของ bone นั้น — หน้าตัวคือ -Z (หน้าของหัวอยู่ด้าน north)
#   Titanfall พิสูจน์แล้วว่า locator ใน geometry อาวุธ (RC ตัวที่สองของผู้เล่น) ใช้กับ particle_effects ของผู้เล่นได้
#   (19 ก.ย.) เขียนลง mb_<w>_loc.geo.json แยกต่างหาก ไม่ปนกับไฟล์เมช — ดู write_locator_geo
LOCATORS = {
    'mb_player_axe.geo.json': {
        'PRoot': {'mb_axe_ground': [0, 1, -24]},        # พื้นหน้าตัว 1.5 บล็อก (x บวก = ซ้ายของตัว)
        'axe-main': {'mb_axe_head': [-4.6, -7.6, -0.7]},  # กลางหัวขวาน ในกรอบ bone หลังผู้ใช้ย้าย/หมุนเมชใน rig (18 ก.ย. ค่ำ; เมชเดิมอยู่ [-0.4,42.6,-0.7])
    },
}
# (19 ก.ย.) locator ไม่ใส่ในไฟล์เมชอีกแล้ว — ผู้ใช้เห็นขวานไม่ขึ้นเลยตั้งแต่วันที่ใส่ locator (18 ก.ย.)
#   ทั้งที่ไฟล์มีดคู่ (ไม่มี locator) โครงเดียวกันเป๊ะขึ้นปกติ = ปัจจัยต่างเดียวที่เหลือ
#   -> เขียนเป็น geometry แยก mb_<w>_loc.geo.json: โครง P* + bone อาวุธแบบไม่มีเมช + locator (แบบ Titanfall locator.geo.json)
#      ตัวละครวาดผ่าน controller.render.mb_<w>_loc (เงื่อนไขเดียวกับ RC เมช) จึงหา locator เจอตอนยิง particle
def write_locator_geo(bones, out_name, w):
    locs = LOCATORS.get(out_name)
    if not locs:
        return
    lb = []
    for b in bones:
        nb = {k: b[k] for k in ('name', 'parent', 'pivot', 'rotation') if k in b}
        if b['name'] in locs:
            nb['locators'] = dict(locs[b['name']])
        lb.append(nb)
    missing = [n for n in locs if not any(b['name'] == n for b in bones)]
    if missing:
        print('  ! locator: ไม่มี bone %s ใน %s (ข้าม)' % (missing, out_name))
    ident = 'geometry.mb_%s_loc' % w
    out = {'format_version': '1.12.0', 'minecraft:geometry': [{'description': {
        'identifier': ident, 'texture_width': 16, 'texture_height': 16,
        'visible_bounds_width': 8, 'visible_bounds_height': 8, 'visible_bounds_offset': [0, 1.5, 0]}, 'bones': lb}]}
    fn = 'mb_%s_loc.geo.json' % w
    header = ('// สร้างโดย tools/build_weapon_geo.py — ห้ามแก้มือ (แก้ตาราง LOCATORS ในสคริปต์แล้วรันใหม่)\n'
              '// geometry "locator ล้วน" ของ%s: โครง P* + bone อาวุธแบบไม่มีเมช + locator ให้ particle ของอนิเมชั่นอ้าง\n'
              '// แยกจากไฟล์เมช (%s) เพราะ locator ปนกับ poly_mesh แล้วเมชไม่ขึ้นในเกม (19 ก.ย.)\n') % (w, out_name)
    with open(RP + 'models/entity/' + fn, 'w', encoding='utf-8', newline='\n') as f:
        f.write(header + json.dumps(out, ensure_ascii=False, indent='\t') + '\n')
    print('เขียน %s  (%s): locator %s' % (fn, ident, {k: list(v) for k, v in locs.items()}))
# (19 ก.ย.) โครง = ของกลางจาก tools/skeleton.py — รวม bone ชื่อ vanilla (root/waist/body/head/rightArm/…) ที่เป็นแม่ของท่อน P*
#   ต้องเหมือนโมเดลตัวเป๊ะ ไม่งั้นอีโมท (playAnimation ที่หมุน rightArm) หมุนแขนแต่ไม่หมุนอาวุธ
SKELETON = SK.SKELETON
skeleton = SK.load_skeleton()

RIG_EXPORT = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/source-models/'   # <w>-model.geo.json = rig ที่ผู้ใช้แก้แล้ว export
KATANA_BONES = {'bone', 'bone2', 'bone3', 'rightItem', 'rightitem'}

for src_name, ident, out_name, drop in WEAPONS:
    w = src_name.split('-')[0]
    rig_path = RIG_EXPORT + '%s-model.geo.json' % w
    if os.path.exists(rig_path):
        # ---- แหล่งใหม่ (17 ก.ย.): ผู้ใช้แก้โมเดลอาวุธใน rig (<w>-model.bbmodel) แล้ว export เป็น geo ----
        # rig มีโครง P* ครบ + bone อาวุธแขวนใต้ P* อยู่แล้ว -> เอา bone ที่ไม่ใช่โครงมาทั้งดุ้น (parent ตามที่ผู้ใช้จัด)
        src = jsonc.load(rig_path)['minecraft:geometry'][0]
        desc = {'identifier': ident, 'texture_width': src['description'].get('texture_width', 128),
                'texture_height': src['description'].get('texture_height', 128),
                'visible_bounds_width': 8, 'visible_bounds_height': 8, 'visible_bounds_offset': [0, 1.5, 0]}
        kept = []
        for b in src['bones']:
            if b['name'] in SKELETON or b['name'] in KATANA_BONES:
                continue
            nb = {k: v for k, v in b.items() if k != 'binding'}
            if nb.get('parent') in KATANA_BONES:
                continue
            kept.append(nb)
        bones = SK.apply_skeleton(kept, skeleton)   # โครงกลาง + bone อาวุธของผู้ใช้ (แม่ต้องอยู่ในโครง)
        write_locator_geo(bones, out_name, w)
        out = {'format_version': '1.16.0', 'minecraft:geometry': [{'description': desc, 'bones': bones}]}
        header = ('// สร้างโดย tools/build_weapon_geo.py จาก source-models/%s-model.geo.json (rig ที่ผู้ใช้แก้แล้ว export) — ห้ามแก้มือ\n'
                  '// โครง P* เหมือนตัวคน + bone อาวุธของผู้ใช้ตามที่จัดไว้ใน rig\n') % w
        with open(RP + 'models/entity/' + out_name, 'w', encoding='utf-8', newline='\n') as f:
            f.write(header + json.dumps(out, ensure_ascii=False, indent='\t') + '\n')
        roots = [(b['name'], b['parent']) for b in kept if b['parent'] in SKELETON]
        print('เขียน %s  (%s) จาก rig export: แขวน %s' % (out_name, ident, roots))
        continue

    src = jsonc.load(RP + 'models/entity/' + src_name)['minecraft:geometry'][0]
    desc = dict(src['description'])
    desc['identifier'] = ident
    desc['visible_bounds_width'] = max(desc.get('visible_bounds_width', 8), 8)
    desc['visible_bounds_height'] = max(desc.get('visible_bounds_height', 8), 8)
    desc['visible_bounds_offset'] = [0, 1.5, 0]

    kept = []
    dropped = set()
    for b in src['bones']:
        root = b
        # หา root ของสายนี้
        while root.get('parent'):
            root = next(x for x in src['bones'] if x['name'] == root['parent'])
        if root['name'] in drop:
            dropped.add(b['name']); continue
        nb = {k: v for k, v in b.items() if k != 'binding'}
        if not b.get('parent'):
            bind = str(b.get('binding', '')).strip("'\"").lower()
            if bind not in PARENT_OF_BINDING:
                sys.exit('%s: root %s ไม่มี binding ที่รู้จัก (%r)' % (src_name, b['name'], b.get('binding')))
            nb['parent'] = PARENT_OF_BINDING[bind]
        kept.append(nb)
    bones = SK.apply_skeleton(kept, skeleton)
    write_locator_geo(bones, out_name, w)
    out = {'format_version': src.get('format_version', '1.16.0'), 'minecraft:geometry': [{'description': desc, 'bones': bones}]}
    out['format_version'] = '1.16.0'   # poly_mesh ต้อง 1.16.0 ขึ้นไป
    header = ('// สร้างโดย tools/build_weapon_geo.py จาก %s — ห้ามแก้มือ รันสคริปต์ใหม่แทน\n'
              '// โครง P* เหมือนตัวคน + bone อาวุธของผู้ใช้แขวนใต้ท่อนที่ binding ไว้ (rightarm->PRightArm2, leftarm->PLeftArm2, body->PBody2)\n') % src_name
    with open(RP + 'models/entity/' + out_name, 'w', encoding='utf-8', newline='\n') as f:
        f.write(header + json.dumps(out, ensure_ascii=False, indent='\t') + '\n')
    roots = [(b['name'], b['parent']) for b in kept if b['parent'] in PARENT_OF_BINDING.values()]
    print('เขียน %s  (%s): แขวน %s | ตัดทิ้ง %d bone ของชุดสะพายหลัง' % (out_name, ident, roots, len(dropped)))
