# -*- coding: utf-8 -*-
# build_attach_geo.py — geometry + คลิปซ่อน/โชว์ของ attachable ขวาน/มีดคู่ (19 ก.ย.)
#   RP/models/entity/axe-epicfight.geo.json     (EF4 export ของผู้ใช้ — ไม่แตะ) -> RP/models/entity/mb_axe_attach.geo.json    (geometry.mb_axe_attach)
#   RP/models/entity/dagger-epicfight.geo.json  (EF4 export ของผู้ใช้ — ไม่แตะ) -> RP/models/entity/mb_dagger_attach.geo.json (geometry.mb_dagger_attach)
#   + RP/animations/mb_weapon_holds.animation.json  (คลิป scale 0/1 ทุกชุด + ท่าขวานมุมมองที่ 1 มือซ้าย)
#
#   python "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/build_attach_geo.py"
#
# ทำไมต้องมี:
#   1) ชุดสะพายหลัง (*-offhand) ของ EF4 binding 'body' — หลังจัดโครงใหม่ 19 ก.ย. `body` เป็น helper bone แม่ของทั้งลำตัว
#      ที่คลิป Epic Fight ไม่เคยคีย์ -> ของบนหลัง "ไม่เชื่อมกับตัว" (ตามตัวตอนเดินแต่ไม่ก้ม/หมุนตามลำตัว) ผู้ใช้เห็นวันเดียวกัน
#      -> เปลี่ยนเป็น 'PBody2' (แบบเดียวกับคาตานะ mb_katana_back.geo.json)   'rightarm'/'leftarm' -> ตัวพิมพ์ตรงชื่อ bone จริง
#   2) มุมมองที่ 1 ตอนขวานอยู่มือซ้าย ผู้ใช้อยากเห็นขวานในมือ (19 ก.ย.) -> เพิ่ม bone `axe-fp-off` = เมช axe-main กลับด้าน x
#      binding 'leftArm' + ท่า FP_OFF_POSE (= ท่า axe-f-main-hand ของผู้ใช้กลับด้าน) โชว์เฉพาะ c.is_first_person && มือซ้าย
#   ไฟล์ EF4 ต้นทางไม่แตะ — ผู้ใช้ export ใหม่แล้วรันสคริปต์นี้ซ้ำได้เลย
#
# ปุ่มปรับท่าขวานมุมมองที่ 1 มือซ้าย: FP_OFF_POSE ข้างล่าง (rotation/position ของ bone axe-fp-off ในกรอบแขนซ้าย) แล้วรันใหม่

import copy, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc

RP = _pp.pack_str('E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP/')

# binding ของ EF4 -> bone ในโมเดลตัวละคร Epic Fight (มุมมอง 3) / geometry.humanoid.customSlim (มุมมอง 1, paperdoll)
BIND_MAP = {"'rightarm'": "'rightArm'", "'leftarm'": "'leftArm'", "'body'": "'mb_back_body2'"}
# (7 ต.ค.) binding เป็น Molang = ตัวเล็กหมด ('PBody2' -> 'pbody2' หา bone ไม่เจอ ของไม่ติดตัว) -> ผูกจุดเชื่อมตัวเล็ก
#   mb_back_body1 (ลูก PBody1) / mb_back_body2 (ลูก PBody2) ใน EpicFight_body.geo.json (tools/fix_back_bindings.py เพิ่มไว้)
#   ผู้ใช้: "มีดคู่ให้เชื่อมกับ PBody1 / ขวาน PBody2" -> มีดคู่ทุกชิ้นที่ผูกตัวไป body1
BODY_OF = {'dagger': "'mb_back_body1'", 'axe': "'mb_back_body2'"}

# ท่าขวานมุมมองที่ 1 มือซ้าย = ท่า animation.axe-epicfight.axe-f-main-hand ของผู้ใช้ (มือขวา) กลับด้าน x
#   rotation (rx, ry, rz) -> (rx, -ry, -rz)   position (x, y, z) -> (-x, y, z)
FP_OFF_POSE = {'rotation': [-6.8835, -60.3953, 51.9651], 'position': [-9.17142, -12.07716, 10.60954]}

WEAPONS = [
    # (ไฟล์ EF4, identifier ใหม่, ไฟล์ใหม่)
    ('axe-epicfight.geo.json', 'geometry.mb_axe_attach', 'mb_axe_attach.geo.json'),
    ('dagger-epicfight.geo.json', 'geometry.mb_dagger_attach', 'mb_dagger_attach.geo.json'),
]


def mirror_x(bone):
    """สำเนา bone กลับด้านซ้าย-ขวา (pivot/rotation/เมช) — เมชขวานบางเกือบสมมาตร กลับด้านแล้วหน้าตาเหมือนเดิม"""
    nb = copy.deepcopy(bone)
    px, py, pz = nb['pivot']
    nb['pivot'] = [-px, py, pz]
    if 'rotation' in nb:
        rx, ry, rz = nb['rotation']
        nb['rotation'] = [rx, -ry, -rz]
    pm = nb.get('poly_mesh')
    if pm:
        pm['positions'] = [[-x, y, z] for x, y, z in pm['positions']]
        pm['normals'] = [[-x, y, z] for x, y, z in pm['normals']]
        pm['polys'] = [list(reversed(p)) for p in pm['polys']]   # กลับลำดับจุดให้หน้าไม่พลิกหลังกลับด้าน
    return nb


def dumps(obj):
    """json.dumps แบบ indent แต่ยุบ array ตัวเลขให้อยู่บรรทัดเดียว (ไฟล์เล็กลง 3 เท่า อ่านง่าย)"""
    s = json.dumps(obj, ensure_ascii=False, indent='\t')
    num = r'-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?'
    return re.sub(r'\[\s+(' + num + r'(?:,\s+' + num + r')*)\s+\]',
                  lambda m: '[' + re.sub(r',\s+', ', ', m.group(1)) + ']', s)


def roots_of(bones):
    return [b['name'] for b in bones if not b.get('parent')]


holds = {}   # ชื่อคลิป -> bones
for src_name, ident, out_name in WEAPONS:
    w = src_name.split('-')[0]
    src = jsonc.load(RP + 'models/entity/' + src_name)['minecraft:geometry'][0]
    bones = copy.deepcopy(src['bones'])
    for b in bones:
        if 'binding' in b:
            key = str(b['binding']).strip().lower()
            if key not in BIND_MAP:
                sys.exit('%s: bone %s binding %r ไม่รู้จัก (เพิ่มใน BIND_MAP)' % (src_name, b['name'], b['binding']))
            b['binding'] = BIND_MAP[key]
            if key == "'body'":
                b['binding'] = BODY_OF[w]
    hand = [n for n in roots_of(bones) if 'offhand' not in n]
    back = [n for n in roots_of(bones) if 'offhand' in n]
    fp = []
    if w == 'axe':
        main = next(b for b in bones if b['name'] == 'axe-main')
        fpb = mirror_x(main)
        fpb['name'] = 'axe-fp-off'
        fpb['binding'] = "'leftArm'"
        bones.append(fpb)
        fp = ['axe-fp-off']
    desc = dict(src['description']); desc['identifier'] = ident
    out = {'format_version': src.get('format_version', '1.16.0'), 'minecraft:geometry': [{'description': desc, 'bones': bones}]}
    header = ('// สร้างโดย tools/build_attach_geo.py จาก %s (EF4 export ของผู้ใช้) — ห้ามแก้มือ รันสคริปต์ใหม่แทน\n'
              '// binding ชุดสะพายหลัง body -> PBody2 (ตามลำตัวทุกท่า)%s\n') % (
        src_name, ' + bone axe-fp-off (เมช axe-main กลับด้าน, binding leftArm) สำหรับมุมมองที่ 1 มือซ้าย' if w == 'axe' else '')
    with open(RP + 'models/entity/' + out_name, 'w', encoding='utf-8', newline='\n') as f:
        f.write(header + dumps(out) + '\n')
    print('เขียน %s (%s): ในมือ %s / สะพายหลัง %s / มุมมอง 1 มือซ้าย %s' % (out_name, ident, hand, back, fp))

    z = lambda names: {n: {'scale': 0} for n in names}
    holds['animation.mb.%s_off_hide' % w] = z(hand)                 # อยู่มือซ้าย: ซ่อนชุดในมือ
    holds['animation.mb.%s_invis' % w] = z(hand + back + fp)        # ล่องหน / อยู่มือหลัก (ตัวละครวาดเอง): ซ่อนหมด
    if fp:
        pose = {'axe-fp-off': dict(FP_OFF_POSE)}
        pose.update(z(back + hand))                                 # มุมมอง 1 มือซ้าย: โชว์เฉพาะ axe-fp-off / ซ่อนบนหลัง (PBody2 ไม่มีในมุมมอง 1) + ซ่อนชุดในมือ axe-main (ไม่งั้นซ้อน)
        holds['animation.mb.%s_fp_off' % w] = pose
        holds['animation.mb.%s_fp_off_hide' % w] = z(fp)            # ไม่ใช่มุมมอง 1 มือซ้าย: ซ่อน bone มุมมอง 1
    else:
        holds['animation.mb.%s_fp_hide' % w] = z(back)              # มุมมอง 1: ซ่อนชุดสะพายหลัง (PBody2 ไม่มี -> จะลอยผิดที่)

holds['animation.mb.katana_back_hide'] = {'katana-offhand-body': {'scale': 0}}   # คาตานะ (mb_katana_back.geo.json)

anim = {'format_version': '1.8.0', 'animations': {k: {'loop': True, 'bones': v} for k, v in holds.items()}}
header = ('// สร้างโดย tools/build_attach_geo.py — ห้ามแก้มือ (แก้ตาราง FP_OFF_POSE / รายชื่อ bone ในสคริปต์แล้วรันใหม่)\n'
          '// คลิป scale 0/1 ของ attachable ขวาน/มีดคู่/คาตานะ (ซ่อนทีละชุด) + ท่าขวานมุมมองที่ 1 มือซ้าย (axe_fp_off)\n'
          '// เงื่อนไขว่าคลิปไหนเล่นตอนไหนอยู่ใน RP/attachables/mb_axe.json, mb_dagger.json, mb_onimaru_kunitsuna.json\n')
with open(RP + 'animations/mb_weapon_holds.animation.json', 'w', encoding='utf-8', newline='\n') as f:
    f.write(header + dumps(anim) + '\n')
print('เขียน animations/mb_weapon_holds.animation.json: %s' % list(holds))
