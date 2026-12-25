# -*- coding: utf-8 -*-
"""
สร้าง BP/entities/player.json = ไฟล์ของเกม + ของเราต่อท้าย

ของเราที่เพิ่ม
  1. component group / event  mb:skill_0..9  -> ตั้ง minecraft:variant
     ใช้เป็น "สายสัญญาณ" บอก client ว่ากำลังเล่นท่าสกิลไหนอยู่
     (server สั่งท่าให้ client ตรง ๆ ไม่ได้ ต้องผ่านช่องที่ sync เอง)
  2. controller.animation.mb_input -> ตัวจับปุ่ม (ย่อ/กระโดด/ตี/กดค้าง) แล้วติด tag ให้สคริปต์

รันใหม่เมื่อเกมอัปเดต:   python tools/build_player_bp.py
"""
import json, io, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = r'D:\bedrock-samples-v1.26.40.27-preview-full\behavior_pack\entities\player.json'
OUT = os.path.join(ROOT, 'Epic Fight', 'BP', 'entities', 'player.json')

SKILL_MAX = 9  # 0 = ไม่ได้ใช้สกิล, 1-3 ขวาน, 4-6 มีดคู่, 7-9 ดาบยาว


def strip_comments(s):
    out, i, n, instr = [], 0, len(s), False
    while i < n:
        c = s[i]
        if instr:
            out.append(c)
            if c == '\\':
                out.append(s[i + 1]); i += 2; continue
            if c == '"':
                instr = False
            i += 1; continue
        if c == '"':
            instr = True; out.append(c); i += 1; continue
        if c == '/' and i + 1 < n and s[i + 1] == '/':
            while i < n and s[i] != '\n':
                i += 1
            continue
        if c == '/' and i + 1 < n and s[i + 1] == '*':
            j = s.find('*/', i + 2)
            i = n if j < 0 else j + 2
            continue
        out.append(c); i += 1
    return ''.join(out)


def main():
    raw = io.open(GAME, encoding='utf-8-sig').read()
    d = json.loads(strip_comments(raw), object_pairs_hook=collections.OrderedDict)
    ent = d['minecraft:entity']
    desc = ent['description']

    # 1) ตัวจับปุ่ม
    desc.setdefault('animations', collections.OrderedDict())['mb_input'] = 'controller.animation.mb_input'
    sc = desc.setdefault('scripts', collections.OrderedDict())
    an = sc.setdefault('animate', [])
    if 'mb_input' not in an:
        an.append('mb_input')

    # 2) ช่องส่งเลขสกิลไปฝั่ง client
    groups = ent.setdefault('component_groups', collections.OrderedDict())
    events = ent.setdefault('events', collections.OrderedDict())
    names = ['mb:skill_%d' % i for i in range(SKILL_MAX + 1)]
    for i, name in enumerate(names):
        groups[name] = collections.OrderedDict([('minecraft:variant', {'value': i})])
        events[name] = collections.OrderedDict([
            ('add', {'component_groups': [name]}),
            ('remove', {'component_groups': [n for n in names if n != name]}),
        ])

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    io.open(OUT, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print('เขียน %s  (components %d, component_groups %d, events %d)' % (
        os.path.relpath(OUT, ROOT), len(ent.get('components', {})),
        len(groups), len(events)))


if __name__ == '__main__':
    main()
