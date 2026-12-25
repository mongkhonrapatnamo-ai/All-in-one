# -*- coding: utf-8 -*-
"""
เอาไฟล์เสียงของผู้ใช้เข้าแพ็ก + เขียน sound_definitions.json ให้

    python tools/build_sounds.py

อ่าน   model-particle-sound-2/<อาวุธ>/.../ *.ogg
เขียน  Epic Fight/RP/sounds/mb/<id>.ogg
       Epic Fight/RP/sounds/sound_definitions.json   (ห้ามแก้มือ)

=============================================================================
Bedrock เล่นได้เฉพาะ .ogg (กับ .fsb ของเกมเอง) — .mp3 ใช้ไม่ได้
=============================================================================
ตรวจจากไฟล์เกมจริง: bedrock-samples/resource_pack/sounds/ มี .fsb 4711 ไฟล์ + .ogg 3 ไฟล์
ไม่มี .mp3 สักไฟล์เดียว  ไฟล์ .mp3 ที่ผู้ใช้ส่งมาจึงข้ามไปก่อน (สคริปต์จะฟ้องตอนรัน)
ให้ผู้ใช้ export เป็น .ogg มาแทน แล้วเพิ่มบรรทัดใน SOUNDS ข้างล่าง

ชื่อไฟล์ใน sound_definitions ไม่ต้องใส่นามสกุล เกมจะหาให้เอง (ตามที่ไฟล์ของเกมทำ)
"""
import io, json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'model-particle-sound-2')
RP = os.path.join(ROOT, 'Epic Fight', 'RP')
OUT_S = os.path.join(RP, 'sounds', 'mb')
OUT_DEF = os.path.join(RP, 'sounds', 'sound_definitions.json')

# id ที่สคริปต์เรียก  ->  (ไฟล์ต้นทาง, ระดับเสียง)
#   ชื่อ id ต้องตรงกับที่ใช้ใน BP/scripts/skill_*.js
SOUNDS = [
    # ผู้ใช้สั่งให้เบาลงครึ่งหนึ่ง (16 ก.ย.)
    ('mb.axe1',    'ขวาน/สกิล/พาทติเคิล/สกิล1/crack.ogg', 0.5),
    ('mb.axe3',    'ขวาน/สกิล/พาทติเคิล/สกิล 3/อันติ.ogg', 1.0),
    ('mb.katana2', 'ดาบยาว/พาลติเคิล/สกิลสอง/สกิลสอง__cut_1sec_.ogg', 1.0),
    ('mb.katana3', 'ดาบยาว/พาลติเคิล/สกิลสาม/spinda.ogg', 1.0),
    ('mb.dagger1', 'มีดคู่/สกิล/พาลติเคิล/สกิล 1/ฟันหลายๆรอบ.ogg', 1.0),
    ('mb.dagger2', 'มีดคู่/สกิล/พาลติเคิล/สกิล 2/cambuk.ogg', 1.0),
    ('mb.dagger2b', 'มีดคู่/สกิล/พาลติเคิล/สกิล 2/ฟันหลายๆรอบ.ogg', 0.8),
]

# ไฟล์ที่ผู้ใช้ส่งมาแต่ยังใช้ไม่ได้ — เอาไว้ฟ้องให้รู้ตัว
UNUSABLE = [
    ('ขวาน สกิล 2', 'ขวาน/สกิล/พาทติเคิล/สกิล2/ขวานหมุน.mp3'),
    ('ดาบยาว สกิล 1', 'ดาบยาว/พาลติเคิล/สกิลหนึ่ง/สกิล1.mp3'),
]

MAX_DISTANCE = 24.0      # ได้ยินไกลกี่บล็อก


def main():
    if os.path.isdir(OUT_S):
        shutil.rmtree(OUT_S)
    os.makedirs(OUT_S)

    defs = {}
    for sid, rel, vol in SOUNDS:
        src = os.path.join(SRC, rel.replace('/', os.sep))
        if not os.path.exists(src):
            raise SystemExit('ไม่เจอไฟล์เสียง %s' % src)
        head = io.open(src, 'rb').read(4)
        if head != b'OggS':
            raise SystemExit('%s ไม่ใช่ไฟล์ Ogg จริง (ขึ้นต้นด้วย %r)' % (rel, head))
        name = sid.split('.')[-1]
        shutil.copyfile(src, os.path.join(OUT_S, name + '.ogg'))
        defs[sid] = {
            'category': 'player',
            'max_distance': MAX_DISTANCE,
            '__use_legacy_max_distance': True,
            'sounds': [{'name': 'sounds/mb/' + name, 'volume': vol, 'load_on_low_memory': True}],
        }

    io.open(OUT_DEF, 'w', encoding='utf-8', newline='\n').write(json.dumps(
        {'format_version': '1.14.0', 'sound_definitions': defs}, ensure_ascii=False, indent=2))

    print('เสียง %d ไฟล์ -> RP/sounds/mb/' % len(SOUNDS))
    for sid, _rel, _v in SOUNDS:
        print('   %s' % sid)
    miss = [(w, r) for w, r in UNUSABLE if os.path.exists(os.path.join(SRC, r.replace('/', os.sep)))]
    if miss:
        print('\n!! ยังใช้ไม่ได้ — Bedrock เล่น .mp3 ไม่ได้ ขอเป็น .ogg')
        for w, r in miss:
            print('   %-16s %s' % (w, r))


if __name__ == '__main__':
    main()
