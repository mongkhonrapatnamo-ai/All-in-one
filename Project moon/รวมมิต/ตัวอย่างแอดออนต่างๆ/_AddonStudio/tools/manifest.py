# -*- coding: utf-8 -*-
"""ตัวเขียน manifest.json - ใช้แบบเดียวกันทุกแอดออนที่ปั้นจากที่นี่

รูปแบบลอกมาจาก magic book/Book irin.473/RP/manifest.json ทุกบรรทัด
เปลี่ยนแค่สองอย่าง
    "name": "(ชื่อที่ตั้ง) RP"   หรือ  "(ชื่อที่ตั้ง) BP"
    uuid                        ต้องไม่ซ้ำใคร ไม่งั้นเกมโหลดขึ้นตัวเดียว

อยากเปลี่ยนคำอธิบาย / ชื่อผู้แต่ง แก้สามบรรทัดข้างล่างนี้ที่เดียว
มีผลกับทุกแอดออนที่ปั้นออกมาหลังจากนั้น
"""
import uuid

DESCRIPTION = 'Moonveil bunny'          # ต่อท้ายด้วย RP / BP อัตโนมัติ
AUTHORS = ['WardenBlast Studios']
GENERATED_WITH = {'blockbench_entity_wizard': ['1.8.3']}

VERSION = [1, 0, 0]
MIN_ENGINE = [1, 16, 0]
# สคริปต์ต้องใช้เกมใหม่กว่านั้น ไม่งั้น @minecraft/server เวอร์ชันนี้ไม่มีให้ใช้
MIN_ENGINE_SCRIPT = [1, 21, 80]
SCRIPT_API = [('@minecraft/server', '2.7.0')]

# namespace คงที่ - uuid ที่ออกให้จะได้ค่าเดิมทุกครั้งที่ปั้นชื่อเดิมซ้ำ
# (เกมจะถือว่าเป็นแพ็กเดิมที่อัปเดต ไม่ใช่แพ็กใหม่ซ้อนเพิ่มขึ้นเรื่อย ๆ)
NS = uuid.UUID('2c7b91d5-6e0a-5a3f-8f21-4d9c07b6e5aa')


def stable_uuid(*parts):
    return str(uuid.uuid5(NS, '|'.join(str(x) for x in parts)))


def build(name, side, key, script=False, depends_on=None):
    """สร้าง dict ของ manifest.json

    name       ชื่อที่ผู้ใช้ตั้ง - จะไปอยู่ใน "(name) RP"
    side       'RP' หรือ 'BP'
    key        ข้อความที่ใช้ปั่น uuid ให้คงที่ (ปกติใช้ชื่อไอเทมเต็ม)
    script     BP ที่มีสคริปต์ - เติม module script + dependency ให้
    depends_on uuid ของอีกฝั่ง ถ้าอยากผูกให้เปิดคู่กันเสมอ
    """
    side = side.upper()
    label = '%s %s' % (name, side)
    desc = '%s %s' % (DESCRIPTION, side)
    mod_type = 'resources' if side == 'RP' else 'data'

    man = {
        'format_version': 2,
        'header': {
            'name': label,
            'description': desc,
            'uuid': stable_uuid(key, side, 'header'),
            'version': list(VERSION),
            'min_engine_version': list(
                MIN_ENGINE_SCRIPT if script else MIN_ENGINE),
        },
        'metadata': {
            'authors': list(AUTHORS),
            'generated_with': dict(GENERATED_WITH),
        },
        'modules': [{
            'description': desc,
            'type': mod_type,
            'uuid': stable_uuid(key, side, mod_type),
            'version': list(VERSION),
        }],
    }

    if script:
        man['modules'].append({
            'description': desc,
            'type': 'script',
            'language': 'javascript',
            'uuid': stable_uuid(key, side, 'script'),
            'version': list(VERSION),
            'entry': 'scripts/main.js',
        })

    deps = []
    if depends_on:
        deps.append({'uuid': depends_on, 'version': list(VERSION)})
    if script:
        for mod, ver in SCRIPT_API:
            deps.append({'module_name': mod, 'version': ver})
    if deps:
        man['dependencies'] = deps
    return man


def header_uuid(key, side):
    return stable_uuid(key, side.upper(), 'header')
