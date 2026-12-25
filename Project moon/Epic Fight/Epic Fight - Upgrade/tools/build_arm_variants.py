# -*- coding: utf-8 -*-
# build_arm_variants.py — "แขนเล็ก / แขนใหญ่" ของโมเดลตัวละคร (21 ก.ย.)
#
#   python "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/build_arm_variants.py"
#
# ปัญหา: โมเดลตัวของผู้ใช้ (EpicFight_body.geo.json) แขน "กว้าง 3" (ทรง slim/Alex) อยู่แล้ว
#        แต่ UV ของแขนยังเป็นผังสกิน "แขนกว้าง 4" (ทรง classic/Steve)
#        -> ใส่สกิน Alex จริง ๆ แล้วแขนดึงคอลัมน์ของหน้าข้างมาแปะผิด
#        และ Molang ไม่มี query บอกว่าสกินผู้เล่นเป็น slim หรือ classic (ตรวจ documentation/Molang.html แล้ว)
#        -> ทำเป็น "ปุ่มเลือก" แทน: entity property mb:wd_arms (0 เดิม / 1 เล็ก / 2 ใหญ่)
#
# ไฟล์นี้สร้าง geometry อีก 2 ตัวจากโมเดลตัวเดิม (ตัวเดิมไม่ถูกแตะ = โหมด 0 หน้าตาเท่าเดิมเป๊ะ):
#   geometry.mb_player_body_slim  แขนกว้าง 3 + UV ผังแขนเล็ก (Alex)
#   geometry.mb_player_body_wide  แขนกว้าง 4 + UV ผังแขนใหญ่ (Steve)
# เปลี่ยนเฉพาะ cube ของ bone แขน 4 ท่อน (origin.x / size.x / uv) — pivot, bone, ท่าทั้งหมดคงเดิม
#
# ผังสกิน 64x64 (ยืนยันกับ geometry.humanoid.custom / customSlim ใน bedrock-samples/resource_pack/models/mobs.json):
#   แขนขวา ชั้นใน (40,16) ชั้นนอก/แขนเสื้อ (40,32) | แขนซ้าย ชั้นใน (32,48) ชั้นนอก (48,48)
#   หน้าข้าง: east u0 / north u0+d / west u0+d+w / south u0+d+w+d   (d = ความลึก 4, w = ความกว้างแขน)
#   -> แขนเล็ก w=3 ทำให้ west/south เลื่อนซ้ายทีละ 1 พอดีกับที่เกมทำกับ customSlim
#
# *** รันใหม่ทุกครั้งที่ Blockbench export โมเดลตัว *** (fix_body_hierarchy.py เรียกให้ต่อท้ายแล้ว)
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsonc, skeleton

RP = skeleton.RP
SRC = skeleton.BODY
OUT = RP + 'models/entity/mb_player_body_arms.geo.json'

# bone แขน -> (ฝั่ง, u0/v0 ชั้นใน, u0/v0 ชั้นนอก)
ARMS = {
    'PRightArm1': ('right', (40, 16), (40, 32)),
    'PRightArm2': ('right', (40, 16), (40, 32)),
    'PLeftArm1':  ('left',  (32, 48), (48, 48)),
    'PLeftArm2':  ('left',  (32, 48), (48, 48)),
}
DEPTH = 4            # ความลึกแขน (z) — ใช้เป็นความกว้างของหน้า east/west
OVERLAY_INFLATE = 0.2   # inflate มากกว่านี้ = ชั้นนอก (แขนเสื้อ)


def face_u(u0, w, name):
    """ตำแหน่ง u ของหน้าด้านข้างตามผังกล่องของ Bedrock"""
    return {'east': u0,
            'north': u0 + DEPTH,
            'west': u0 + DEPTH + w,
            'south': u0 + DEPTH + w + DEPTH}[name]


def retarget_cube(cube, side, u0v0, w):
    """คืน cube ใหม่: กว้าง w + UV ตามผังของความกว้างนั้น (v / ความสูงหน้า คงเดิม = ท่อนบน/ท่อนล่างยังตรงเดิม)"""
    c = json.loads(json.dumps(cube))
    old_w = c['size'][0]
    c['size'] = [w, c['size'][1], c['size'][2]]
    if side == 'right':
        # แขนขวาโตออกทางซ้ายของจอ (-x) เหมือนที่ vanilla ทำกับ classic
        c['origin'] = [c['origin'][0] - (w - old_w), c['origin'][1], c['origin'][2]]
    uv = c.get('uv')
    if not isinstance(uv, dict):
        raise SystemExit('cube แขนต้องเป็น per-face UV (dict) — เจอ %r' % (uv,))
    u0 = u0v0[0]
    for name, f in uv.items():
        size = f.get('uv_size')
        if size is None:
            continue
        if name in ('north', 'east', 'south', 'west'):
            f['uv'] = [face_u(u0, w, name), f['uv'][1]]
            f['uv_size'] = [DEPTH if name in ('east', 'west') else w, size[1]]
        else:   # up / down — หน้าบน/ล่างของท่อน (บางหน้าซ่อนอยู่ในท่อนที่ต่อกัน ผู้ใช้ชี้ไปมุมว่าง ๆ ก็ปล่อยไว้)
            u = f['uv'][0]
            if u == u0 + DEPTH:
                f['uv'] = [u0 + DEPTH, f['uv'][1]]
            elif u == u0 + DEPTH + old_w:
                f['uv'] = [u0 + DEPTH + w, f['uv'][1]]
            f['uv_size'] = [w if size[0] > 0 else -w, size[1]]
    return c


def variant(geo, ident, w):
    g = json.loads(json.dumps(geo))
    g['description'] = dict(g['description'])
    g['description']['identifier'] = ident
    n = 0
    for b in g['bones']:
        info = ARMS.get(b['name'])
        if not info or not b.get('cubes'):
            continue
        side, inner, outer = info
        b['cubes'] = [retarget_cube(c, side, outer if c.get('inflate', 0) >= OVERLAY_INFLATE else inner, w)
                      for c in b['cubes']]
        n += len(b['cubes'])
    assert n, 'ไม่เจอ cube ของแขนใน %s' % SRC
    return g, n


def main():
    src = jsonc.load(SRC)
    geo = src['minecraft:geometry'][0]
    assert geo['description']['identifier'] == 'geometry.mb_player_body', geo['description']['identifier']
    slim, n1 = variant(geo, 'geometry.mb_player_body_slim', 3)
    wide, n2 = variant(geo, 'geometry.mb_player_body_wide', 4)
    header = ('// mb_player_body_arms.geo.json — สร้างโดย tools/build_arm_variants.py ห้ามแก้มือ\n'
              '// สำเนาโมเดลตัว 2 ทรงสำหรับ "ปุ่มเลือกแขน" (q.property mb:wd_arms ใน controller.render.mb_player_body)\n'
              '//   mb_player_body_slim = แขนกว้าง 3 + UV ผังสกิน Alex   (เลือก 1)\n'
              '//   mb_player_body_wide = แขนกว้าง 4 + UV ผังสกิน Steve  (เลือก 2)\n'
              '// โหมด 0 ใช้ geometry.mb_player_body ตัวจริงของผู้ใช้ (ไม่ถูกแตะ)\n')
    body = {'format_version': src.get('format_version', '1.12.0'), 'minecraft:geometry': [slim, wide]}
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(header)
        g = body['minecraft:geometry']
        f.write('{"format_version":"%s","minecraft:geometry":[\n' % body['format_version'])
        for i, blk in enumerate(g):
            f.write('{"description":%s,"bones":[\n' % json.dumps(blk['description'], ensure_ascii=False, separators=(',', ':')))
            f.write(',\n'.join(json.dumps(b, ensure_ascii=False, separators=(',', ':')) for b in blk['bones']))
            f.write('\n]}' + (',\n' if i == 0 else '\n'))
        f.write(']}\n')
    jsonc.load(OUT)
    print('arm variants ok: slim %d cube / wide %d cube -> %s' % (n1, n2, os.path.basename(OUT)))


if __name__ == '__main__':
    main()
