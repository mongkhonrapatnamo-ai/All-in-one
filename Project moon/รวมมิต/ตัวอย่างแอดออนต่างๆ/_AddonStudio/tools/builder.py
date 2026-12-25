# -*- coding: utf-8 -*-
"""รวมแอดออนที่เลือกไว้ให้เป็นชุดเดียว แล้วแก้ของที่ชนกันให้ระหว่างทาง

สิ่งที่ทำให้
  - ก๊อปแพ็กที่เลือกไปไว้ในโฟลเดอร์ผลลัพธ์ (ของต้นฉบับไม่ถูกแตะ)
  - UUID ที่ชนกันจะถูกออกใหม่ให้ พร้อมตามไปแก้ dependencies ให้ตรงกัน
    UUID ใหม่คิดจากชื่อโฟลเดอร์แบบตายตัว - สร้างซ้ำกี่รอบก็ได้ค่าเดิม
    (เกมจะได้ถือว่าเป็นแพ็กเดิมที่อัปเดต ไม่ใช่แพ็กใหม่ที่ซ้อนกันเพิ่ม)
  - manifest ที่ขาด module data / resources จะถูกเติมให้
  - เขียนไฟล์แนะนำลำดับแพ็กไว้ให้
  - บีบเป็น .mcaddon ไฟล์เดียว นำเข้าเกมได้เลย

ของต้นฉบับใน "ตัวอย่างแอดออนต่างๆ" ไม่ถูกแก้ไขเลยสักไฟล์
"""
import io
import json
import os
import shutil
import sys
import uuid
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jsonc import strip                                       # noqa: E402
import catalog                                                # noqa: E402

BS = chr(92)

# namespace คงที่ - UUID ที่ออกใหม่จะได้เหมือนเดิมทุกครั้งที่สร้าง
NS = uuid.UUID('6f9d4a1e-0c2b-5f77-9a3d-1b8e5c40d7a2')

SKIP_FILES = {'thumbs.db', 'desktop.ini'}
SKIP_EXT = {'.bak', '.tmp', '.py', '.pyc', '.vbs', '.zip', '.mcaddon', '.mcpack'}


def _new_uuid(*parts):
    return str(uuid.uuid5(NS, '|'.join(str(x) for x in parts)))


def plan(addons, fix_uuid=True, fix_manifest=True):
    """คิดล่วงหน้าว่าจะแก้อะไรบ้าง - คืน (แผน, รายการสิ่งที่จะเปลี่ยน)

    แผน = {pack_dir: {'uuid': ..., 'modules': {old: new}, 'add_module': 'data'|None}}
    """
    steps = []
    plans = {}

    # หา uuid ที่ถูกใช้โดยหลายแพ็ก
    pack_owner, mod_owner = {}, {}
    for a in addons:
        for p in a['packs']:
            pack_owner.setdefault(p['uuid'], []).append((a, p))
            for mu in p['module_uuids']:
                mod_owner.setdefault(mu, []).append((a, p))
    dup_pack = {k for k, v in pack_owner.items() if k and len(v) > 1}
    dup_mod = {k for k, v in mod_owner.items() if k and len(v) > 1}

    for a in addons:
        for p in a['packs']:
            pl = {'uuid': p['uuid'], 'modules': {}, 'add_module': None,
                  'drop_script': False}
            if fix_uuid and p['uuid'] in dup_pack:
                pl['uuid'] = _new_uuid(a['key'], p['kind'], 'header')
                steps.append('ออก UUID ใหม่ให้ %s [%s] (เดิมไปซ้ำกับแพ็กอื่น)'
                             % (a['name'], p['kind']))
            if fix_uuid:
                for i, mu in enumerate(p['module_uuids']):
                    if mu in dup_mod:
                        pl['modules'][mu] = _new_uuid(a['key'], p['kind'], 'module', i)
            if fix_manifest:
                need = 'resources' if p['kind'] == 'RP' else 'data'
                if need not in p['modules']:
                    pl['add_module'] = need
                    steps.append('เติม module "%s" ให้ %s [%s] (manifest เดิมขาดไป)'
                                 % (need, a['name'], p['kind']))
                if p['kind'] == 'RP' and 'script' in p['modules']:
                    # module สคริปต์อยู่ใน resource pack ไม่ได้ - เกมจะหาไฟล์ไม่เจอ
                    pl['drop_script'] = True
                    steps.append('ถอด module "script" ออกจาก %s [RP] (ต้องอยู่ใน BP เท่านั้น)'
                                 % a['name'])
            plans[p['dir']] = pl

    # ตารางแปลง uuid เก่า -> ใหม่ ไว้ตามแก้ dependencies
    remap = {}
    for a in addons:
        local = {}
        for p in a['packs']:
            pl = plans[p['dir']]
            if pl['uuid'] != p['uuid']:
                local[p['uuid']] = pl['uuid']
        for p in a['packs']:
            remap[p['dir']] = local
    return plans, steps, remap


def _clean_name(s):
    out = ''.join(c if (c.isalnum() or c in ' _-') else '_' for c in s)
    return out.strip() or 'pack'


def _copy_pack(src, dst):
    os.makedirs(dst, exist_ok=True)
    for dp, dn, fn in os.walk(src):
        dn[:] = [d for d in dn if d not in ('__pycache__',)]
        rel = os.path.relpath(dp, src)
        target = os.path.join(dst, rel) if rel != '.' else dst
        os.makedirs(target, exist_ok=True)
        for f in fn:
            if f.lower() in SKIP_FILES:
                continue
            if os.path.splitext(f)[1].lower() in SKIP_EXT:
                continue
            shutil.copy2(os.path.join(dp, f), os.path.join(target, f))


def _write_manifest(path, pl, remap):
    with io.open(path, encoding='utf-8-sig', errors='replace') as f:
        man = json.loads(strip(f.read()))

    man.setdefault('header', {})['uuid'] = pl['uuid']
    mods = man.get('modules') or []
    if pl['drop_script']:
        mods = [m for m in mods if m.get('type') != 'script']
    for m in mods:
        if m.get('uuid') in pl['modules']:
            m['uuid'] = pl['modules'][m['uuid']]
    if pl['add_module']:
        mods.append({
            'description': 'เติมให้อัตโนมัติโดย Addon Manager',
            'type': pl['add_module'],
            'uuid': _new_uuid(pl['uuid'], pl['add_module']),
            'version': man.get('header', {}).get('version', [1, 0, 0]),
        })
    man['modules'] = mods

    deps = man.get('dependencies') or []
    for d in deps:
        if d.get('uuid') in remap:
            d['uuid'] = remap[d['uuid']]
    if deps:
        man['dependencies'] = deps

    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(man, f, ensure_ascii=False, indent=2)


ORDER_NOTE = """\
ลำดับแพ็กที่แนะนำ
==========================================================
Minecraft ให้ "แพ็กที่อยู่บนสุด" ชนะเวลาไฟล์ชื่อเดียวกันชนกัน
ในหน้าตั้งค่าโลก ให้เรียง Resource Pack จากบนลงล่างตามนี้

%s

หมายเหตุ
  - แพ็กที่ทับไฟล์ player (โมเดลตัวละคร) ต้องอยู่บนสุดเสมอ
    ถ้ามีมากกว่าหนึ่งตัว จะได้ผลแค่ตัวบนสุดตัวเดียว
  - ของสวมทับ (เสื้อผ้า เครื่องประดับ) วางลำดับไหนก็ได้
  - Behavior Pack ไม่ต้องเรียง เปิดให้ครบก็พอ

สร้างโดย Addon Manager - %s
"""


def build(addons, out_dir, name='MyAddonPack', fix_uuid=True, fix_manifest=True,
          make_mcaddon=True, log=None):
    """คืน path ของ .mcaddon (หรือโฟลเดอร์ถ้าไม่ได้บีบ)"""
    say = log or (lambda s: None)
    plans, steps, remap = plan(addons, fix_uuid, fix_manifest)

    stage = os.path.join(out_dir, name)
    if os.path.isdir(stage):
        shutil.rmtree(stage)
    os.makedirs(stage, exist_ok=True)

    used = set()
    order = []
    for a in addons:
        # ตั้งชื่อโฟลเดอร์จาก "ชื่อโฟลเดอร์ต้นทาง" ไม่ใช่ชื่อใน manifest
        # เพราะหลายแพ็กตั้งชื่อ manifest ซ้ำกันหมด (barabellzzz, Moonveil bunny)
        base = a['folder']
        if _clean_name(base).lower() in {x.rsplit(' ', 1)[0].lower() for x in used}:
            base = a['key'].replace('/', ' - ')
        for p in a['packs']:
            folder = _clean_name('%s %s' % (base, p['kind']))
            n = 2
            while folder.lower() in used:
                folder = _clean_name('%s %s %d' % (base, p['kind'], n))
                n += 1
            used.add(folder.lower())

            dst = os.path.join(stage, folder)
            say('  ก๊อป %s -> %s' % (a['key'], folder))
            _copy_pack(p['dir'], dst)
            _write_manifest(os.path.join(dst, 'manifest.json'),
                            plans[p['dir']], remap[p['dir']])
            if p['kind'] == 'RP':
                order.append((a, folder))

    # ลำดับ: โมเดลตัวละครขึ้นก่อน แล้วค่อยของสวมทับ
    def rank(item):
        a, _ = item
        return (0 if a['overrides_player'] else
                1 if a['category'] == 'clothes' else
                2 if a['category'] == 'accessory' else 3, a['name'].lower())
    order.sort(key=rank)
    lines = []
    for i, (a, folder) in enumerate(order, 1):
        why = ('ทับไฟล์ player - ต้องอยู่บนสุด' if a['overrides_player']
               else catalog.CAT_LABEL.get(a['category'], ''))
        lines.append('  %d. %-38s  (%s)' % (i, folder, why))
    import datetime
    with io.open(os.path.join(stage, 'อ่านก่อน - ลำดับแพ็ก.txt'), 'w',
                 encoding='utf-8-sig', newline='\r\n') as f:
        f.write(ORDER_NOTE % ('\n'.join(lines) or '  (ไม่มี resource pack)',
                              datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))

    for s in steps:
        say('  ' + s)

    if not make_mcaddon:
        return stage

    target = os.path.join(out_dir, name + '.mcaddon')
    if os.path.exists(target):
        os.remove(target)
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
        for dp, dn, fn in os.walk(stage):
            for f in sorted(fn):
                full = os.path.join(dp, f)
                z.write(full, os.path.relpath(full, stage).replace(BS, '/'))
    say('  บีบเป็น %s' % os.path.basename(target))
    return target


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    if len(sys.argv) < 3:
        print('ใช้: python builder.py <โฟลเดอร์ผลลัพธ์> <คลัง1> [คลัง2 ...]')
        return
    out = sys.argv[1]
    addons = catalog.scan(sys.argv[2:])
    addons = [a for a in addons if not a['is_backup'] and not a['in_world']]
    print('รวม %d แอดออน' % len(addons))
    print(build(addons, out, 'ทดสอบรวมทั้งหมด', log=print))


if __name__ == '__main__':
    main()
