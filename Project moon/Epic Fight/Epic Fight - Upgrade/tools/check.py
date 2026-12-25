# -*- coding: utf-8 -*-
# ตรวจแพ็กก่อนเข้าเกม: JSON อ่านได้ไหม / อ้างถึงของที่ไม่มีจริงหรือเปล่า
import json, os, re, sys
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
RP = _pp.pack_str('E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP/')
SAMP = 'E:/bedrock-samples-v1.26.40.27-preview-full/resource_pack/'
BS = chr(92)


def strip(s):
    out = []
    i = 0
    ins = False
    esc = False
    while i < len(s):
        c = s[i]
        if ins:
            out.append(c)
            if esc:
                esc = False
            elif c == BS:
                esc = True
            elif c == '"':
                ins = False
            i += 1
            continue
        if c == '"':
            ins = True
            out.append(c)
            i += 1
            continue
        if c == '/' and i + 1 < len(s) and s[i + 1] == '/':
            while i < len(s) and s[i] != '\n':
                i += 1
            continue
        if c == '/' and i + 1 < len(s) and s[i + 1] == '*':
            i += 2
            while i + 1 < len(s) and not (s[i] == '*' and s[i + 1] == '/'):
                i += 1
            i += 2
            continue
        out.append(c)
        i += 1
    return ''.join(out)


def walk(root):
    for d, _, fs in os.walk(root):
        for f in fs:
            if f.endswith('.json'):
                yield os.path.join(d, f)


err = []


def load(p, collect=True):
    try:
        return json.loads(strip(open(p, encoding='utf-8-sig').read()))
    except Exception as e:
        if collect:
            err.append('JSON พัง  %s : %s' % (p.replace(RP, ''), e))
        return None


geos, anims, rcs = set(), set(), set()
for base in (RP, SAMP):
    for p in walk(base):
        j = load(p, collect=(base == RP))
        if not isinstance(j, dict):
            continue
        g = j.get('minecraft:geometry')
        if isinstance(g, list):
            for e in g:
                if isinstance(e, dict):
                    geos.add(e.get('description', {}).get('identifier'))
        for k in j:
            if k.startswith('geometry.'):
                geos.add(k)
        anims.update((j.get('animations') or {}).keys())
        anims.update((j.get('animation_controllers') or {}).keys())
        rcs.update((j.get('render_controllers') or {}).keys())

n = 0
for p in walk(RP + 'attachables'):
    j = load(p)
    if not j:
        continue
    d = (j.get('minecraft:attachable') or {}).get('description') or {}
    n += 1
    rel = os.path.basename(p)
    for g in (d.get('geometry') or {}).values():
        if g not in geos:
            err.append('%s : ไม่มี geometry  %s' % (rel, g))
    for a in (d.get('animations') or {}).values():
        if a not in anims:
            err.append('%s : ไม่มี animation  %s' % (rel, a))
    for rc in (d.get('render_controllers') or []):
        name = rc if isinstance(rc, str) else list(rc.keys())[0]
        if name not in rcs:
            err.append('%s : ไม่มี render controller  %s' % (rel, name))
    for key, tex in (d.get('textures') or {}).items():
        if not (os.path.exists(SAMP + tex + '.png') or os.path.exists(SAMP + tex + '.tga')
                or os.path.exists(RP + tex + '.png') or os.path.exists(RP + tex + '.tga')):
            err.append('%s : ไม่เจอไฟล์เท็กซ์เจอร์  %s' % (rel, tex))

j = load(RP + 'entity/player.entity.json')
d = j['minecraft:client_entity']['description']
for k, g in (d.get('geometry') or {}).items():
    if g not in geos:
        err.append('player.entity : ไม่มี geometry  %s (%s)' % (g, k))
for k, a in (d.get('animations') or {}).items():
    if a not in anims:
        err.append('player.entity : ไม่มี animation  %s (%s)' % (a, k))
for rc in d.get('render_controllers') or []:
    name = rc if isinstance(rc, str) else list(rc.keys())[0]
    if name not in rcs:
        err.append('player.entity : ไม่มี render controller  %s' % name)

print('attachable ที่ตรวจ %d ไฟล์' % n)
if err:
    print('=== เจอปัญหา %d จุด ===' % len(err))
    for e in err[:40]:
        print('  ' + e)
    sys.exit(1)
print('=== ผ่านหมด ไม่มีการอ้างถึงของที่ไม่มีจริง ===')
