# -*- coding: utf-8 -*-
"""
รวม BP + RP เป็นไฟล์ .mcaddon ที่เอาเข้าเกมได้เลย + เพิ่มเลขเวอร์ชันให้อัตโนมัติ

    python tools/pack.py

เขียนทับ  Epic Fight/Epic Fight.mcaddon

ต้องรันทุกครั้งก่อนเอาเข้าเกม ไม่งั้นไฟล์ .mcaddon จะเป็นของเก่า (แก้ไฟล์ในโฟลเดอร์แล้วแต่
ตัวที่นำเข้าเป็นตัวเดิม = เหมือนไม่ได้แก้อะไรเลย)

เลขเวอร์ชันท้ายสุดใน manifest ทั้งสองไฟล์จะ +1 ให้เอง เกมจะได้รู้ว่าเป็นแพ็กใหม่
(ถ้าเลขเท่าเดิม เกมอาจใช้ของที่แคชไว้)
"""
import io, json, os, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, 'Epic Fight')
OUT = os.path.join(PACK, 'Epic Fight.mcaddon')
SKIP = {'.mcaddon', '.bbmodel', '.pyc'}


def bump(rel):
    path = os.path.join(PACK, rel, 'manifest.json')
    d = json.load(io.open(path, encoding='utf-8'))
    d['header']['version'][2] += 1
    ver = d['header']['version']
    for m in d['modules']:
        m['version'] = list(ver)
    io.open(path, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(d, ensure_ascii=False, indent=2))
    return ver


def main():
    vers = [bump('BP'), bump('RP')]
    n = 0
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        for side in ('BP', 'RP'):
            base = os.path.join(PACK, side)
            for dirpath, _dirs, names in os.walk(base):
                for name in sorted(names):
                    if os.path.splitext(name)[1] in SKIP:
                        continue
                    full = os.path.join(dirpath, name)
                    rel = side + '/' + os.path.relpath(full, base).replace(os.sep, '/')
                    z.write(full, rel)
                    n += 1
    print('%s  ไฟล์ %d  เวอร์ชัน BP %s / RP %s'
          % (os.path.relpath(OUT, ROOT), n, vers[0], vers[1]))


if __name__ == '__main__':
    main()
