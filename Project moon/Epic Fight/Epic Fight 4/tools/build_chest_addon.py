# -*- coding: utf-8 -*-
"""
สร้างแอดออน "ตู้เสื้อผ้า — เอาเฉพาะโมเดลอก" แยกออกมาเป็นแพ็กของตัวเอง

    python tools/build_chest_addon.py

อ่าน   Weapon/พลัง/Skill - Clothes/RP/models/entity/chest.geo.json   (ของผู้ใช้ ห้ามแก้)
       bedrock-samples/resource_pack/entity/player.entity.json      (ไฟล์เกม ห้ามแก้)
เขียน  Chest/RP/...  +  Chest/Chest.mcaddon

=============================================================================
ทำไมเป็น "แพ็กเท็กซ์เจอร์อย่างเดียว" ไม่มี BP
=============================================================================
แอดออนตู้เสื้อผ้าตัวเต็มเปิด/ปิดของแต่ละชิ้นด้วย query.skin_id ซึ่งต้องมี
BP/entities/player.json คอยตั้งค่าให้ — แต่ Epic Fight 4 ก็เขียนทับไฟล์นั้นอยู่แล้ว
(ใส่ตัวจับปุ่มสกิล mb_input ไว้) สองแพ็กจะแย่งไฟล์เดียวกัน แพ็กที่อยู่ล่างจะถูกทิ้งทั้งไฟล์
= ไม่สกิลพัง ก็อกไม่ขึ้น

แพ็กนี้เลยไม่มี BP เลย โมเดลอกโชว์ตลอด ไม่ชนกับอะไร เปิด/ปิดด้วยการติ๊กแพ็กในโลกเอา
ถ้าอยากได้ปุ่มเปิด/ปิดจริง ๆ ต้องเอาไปรวมใน Epic Fight 4 (ไฟล์ player.json ก้อนเดียวกัน)

=============================================================================
สองอย่างที่ต้องซ่อมจากไฟล์ต้นทาง
=============================================================================
1. format_version เป็น 1.12.0 แต่โมเดลใช้ poly_mesh ซึ่งต้อง 1.16.0 ขึ้นไป
   (ไม่งั้นเกมขึ้น "geometry not found?" — เจอมาแล้วกับอาวุธทั้งสามชิ้น)
2. ชื่อกระดูกเป็น bone, bone2 ... bone9 ซึ่งโหลกับคลิปของแอดออนอื่นง่ายมาก
   -> เปลี่ยนเป็น mb_chest_<n>

กระดูก root / waist / body **ห้ามเปลี่ยนชื่อ** — อนิเมชั่นผู้เล่นของเกมจับชื่อพวกนี้
โมเดลอกถึงจะขยับตามตัวได้
"""
import io, json, os, re, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_GEO = r'D:\Project moon\Weapon\พลัง\Skill - Clothes\RP\models\entity\chest.geo.json'
VANILLA = r'D:\bedrock-samples-v1.26.40.27-preview-full\resource_pack\entity\player.entity.json'
OUT = os.path.join(ROOT, 'Chest')
ICON = os.path.join(ROOT, 'Epic Fight', 'RP', 'pack_icon.png')

# UUID ต้องคงที่ทุกครั้งที่รัน ไม่งั้นเกมนับเป็นแพ็กใหม่ทุกรอบ
UUID_HEADER = '6a1f0f2c-9c3d-4a7e-8b41-5f2c8d9e1a37'
UUID_MODULE = 'b48c7e15-2d63-4f80-9a5e-71c3f6d20b94'
VERSION = [1, 0, 0]

RC = 'controller.render.mb.chest'
GEO_ID = 'geometry.mb_chest'
# โชว์เฉพาะมุมมองที่ 3 (มุมมองที่ 1 มองตัวเองไม่เห็นอยู่แล้ว) และไม่โชว์บนไอคอนแผนที่
SHOW_WHEN = '!variable.is_first_person && !variable.map_face_icon && !query.is_spectator'

# กระดูกโครงที่ห้ามเปลี่ยนชื่อ (อนิเมชั่นของเกมจับชื่อพวกนี้)
SKELETON = {'root', 'waist', 'body', 'head', 'leftArm', 'rightArm', 'leftLeg', 'rightLeg'}


def jsonc(path):
    """ไฟล์ของเกมมีคอมเมนต์ // ปนอยู่"""
    t = io.open(path, encoding='utf-8-sig').read()
    return json.loads(re.sub(r'(?m)//.*$', '', t))


def write(rel, data):
    path = os.path.join(OUT, rel.replace('/', os.sep))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if isinstance(data, (dict, list)):
        io.open(path, 'w', encoding='utf-8', newline='\n').write(
            json.dumps(data, ensure_ascii=False, indent=2))
    else:
        io.open(path, 'wb').write(data)
    return path


def build_geo():
    d = jsonc(SRC_GEO)
    d['format_version'] = '1.16.0'          # poly_mesh ใช้ไม่ได้ต่ำกว่านี้
    geo = d['minecraft:geometry'][0]
    geo['description']['identifier'] = GEO_ID

    rename = {}
    n = 0
    for b in geo['bones']:
        if b['name'] in SKELETON:
            continue
        n += 1
        rename[b['name']] = 'mb_chest_%d' % n
    for b in geo['bones']:
        b['name'] = rename.get(b['name'], b['name'])
        if b.get('parent') in rename:
            b['parent'] = rename[b['parent']]

    write('RP/models/entity/mb_chest.geo.json', d)
    return len(geo['bones']), n


def build_entity():
    d = jsonc(VANILLA)
    de = d['minecraft:client_entity']['description']
    de['geometry']['mb_chest'] = GEO_ID
    # ต่อท้าย "controller.render.player.map" เสมอไม่ได้ — ใส่ก่อนตัว map ให้เรียบร้อย
    rcs = de['render_controllers']
    rcs.insert(len(rcs) - 1, {RC: SHOW_WHEN})
    write('RP/entity/player.entity.json', d)
    return len(rcs)


def build_rc():
    write('RP/render_controllers/mb_chest.rc.json', {
        'format_version': '1.8.0',
        'render_controllers': {
            RC: {
                # Texture.default = สกินของผู้เล่นเอง (โมเดลกาง uv บนสกิน 64x64)
                'geometry': 'Geometry.mb_chest',
                'materials': [{'*': 'Material.default'}],
                'textures': ['Texture.default'],
            }
        }
    })


def build_manifest():
    write('RP/manifest.json', {
        'format_version': 2,
        'header': {
            'name': 'Chest Shape',
            'description': 'โมเดลอก แยกออกมาจากตู้เสื้อผ้า (Skill - Clothes)',
            'uuid': UUID_HEADER,
            'version': VERSION,
            'min_engine_version': [1, 18, 40],
        },
        'modules': [{
            'type': 'resources',
            'uuid': UUID_MODULE,
            'version': VERSION,
            'description': '',
        }],
    })
    if os.path.exists(ICON):
        write('RP/pack_icon.png', io.open(ICON, 'rb').read())


def pack():
    out = os.path.join(OUT, 'Chest.mcaddon')
    base = os.path.join(OUT, 'RP')
    n = 0
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for dirpath, _dirs, names in os.walk(base):
            for name in sorted(names):
                full = os.path.join(dirpath, name)
                z.write(full, 'RP/' + os.path.relpath(full, base).replace(os.sep, '/'))
                n += 1
    return out, n


def main():
    bones, renamed = build_geo()
    rcs = build_entity()
    build_rc()
    build_manifest()
    out, n = pack()
    print('โมเดล    กระดูก %d ตัว (เปลี่ยนชื่อ %d ตัว เหลือ root/waist/body ไว้ให้อนิเมชั่นจับ)'
          % (bones, renamed))
    print('ตัวผู้เล่น render controller %d ตัว (ของเกม + ของเรา 1)' % rcs)
    print('%s  ไฟล์ %d' % (os.path.relpath(out, ROOT), n))


if __name__ == '__main__':
    main()
