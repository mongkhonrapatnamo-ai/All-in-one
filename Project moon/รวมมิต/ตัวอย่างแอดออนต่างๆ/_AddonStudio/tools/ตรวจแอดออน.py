# -*- coding: utf-8 -*-
"""ตรวจแอดออนหนึ่งชุดว่ามีอะไรชี้ไปหาของที่ไม่มีอยู่บ้าง

ใช้ได้กับทั้งแอดออนที่ปั้นจาก Addon Studio และแอดออนที่ทำเองไว้ก่อนหน้า
    python "ตรวจแอดออน.py" <โฟลเดอร์ที่มี BP กับ RP อยู่ข้างใน>

ตรวจอะไรบ้าง
    json ทุกไฟล์อ่านได้ไหม
    manifest ครบไหม uuid ซ้ำกับตัวเองไหม module ถูกชนิดไหม
    ไอเทม   -> ไอคอนลงทะเบียนใน item_texture.json แล้วไฟล์มีจริงไหม
    attachable -> geometry / texture / animation / render controller มีจริงไหม
    entity  -> ฝั่ง BP กับ RP มี identifier ตรงกันไหม
    เอนทิตี้ฝั่งภาพ -> geometry / texture / render controller / animation มีจริงไหม
    อนิเมชั่น -> สั่ง bone ที่โมเดลมีจริงไหม (ถ้าไม่ตรงเลย = ใส่แล้วไม่ขยับ)
    เท็กซ์เจอร์ -> ขนาดเข้ากับที่โมเดลประกาศไว้ไหม
"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jsonc import try_load                                    # noqa: E402
from catalog import png_size                                  # noqa: E402

BS = chr(92)

# กลุ่มอนิเมชั่นที่เกมมีให้อยู่แล้ว - อ้างแล้วไม่เจอในแพ็กก็ไม่ใช่บัค
VANILLA_GROUPS = {
    'animation.player', 'animation.humanoid', 'animation.common',
    'controller.animation.player', 'controller.animation.humanoid',
    'controller.animation.persona', 'controller.animation.common',
}


class Report(object):
    def __init__(self):
        self.rows = []

    def add(self, level, where, msg):
        self.rows.append((level, where, msg))

    @property
    def errors(self):
        return [r for r in self.rows if r[0] == 'error']

    @property
    def warns(self):
        return [r for r in self.rows if r[0] == 'warn']


def _walk_json(root):
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.lower().endswith('.json'):
                yield os.path.join(dp, f)


def _rel(root, p):
    return os.path.relpath(p, root).replace(BS, '/')


def find_sides(root):
    """หาโฟลเดอร์ฝั่ง BP กับ RP - ไม่ว่าจะตั้งชื่อว่าอะไรก็ตาม

    คลังนี้ตั้งชื่อกันหลายแบบ  BP/RP, Star Behavior/Star Resources,
    barabellzzz_behavior_pack/..._resource_pack  เลยดูจาก manifest ข้างในแทน
    """
    cands = []
    if os.path.exists(os.path.join(root, 'manifest.json')):
        cands.append(root)
    try:
        for d in sorted(os.listdir(root)):
            p = os.path.join(root, d)
            if os.path.isdir(p) and os.path.exists(os.path.join(p, 'manifest.json')):
                cands.append(p)
    except OSError:
        pass

    bp = rp = None
    for p in cands:
        d = try_load(os.path.join(p, 'manifest.json')) or {}
        types = [m.get('type') for m in (d.get('modules') or [])]
        if 'resources' in types and rp is None:
            rp = p
        elif 'data' in types and bp is None:
            bp = p
        else:                       # manifest พัง - เดาจากไฟล์ที่มี
            if os.path.isdir(os.path.join(p, 'textures')) and rp is None:
                rp = p
            elif bp is None:
                bp = p
    return bp, rp



def _pack_prefixes(anims):
    """กลุ่มของอนิเมชั่นที่แพ็กนี้เป็นเจ้าของเอง เช่น animation.morph.*

    ถ้าอ้าง animation.skeleton.attack แล้วไม่เจอ ไม่ใช่บัค - มันเป็นของเกม
    แต่ถ้าแพ็กมี animation.morph.sneaking อยู่ แล้วอ้าง animation.morph.xxx
    ที่ไม่มี อันนั้นบัคจริง เพราะแพ็กเป็นเจ้าของกลุ่มนั้น
    """
    out = set()
    for n in anims:
        parts = n.split('.')
        if len(parts) >= 3 and parts[0] in ('animation', 'controller'):
            out.add('.'.join(parts[:2]) if parts[0] == 'animation'
                    else '.'.join(parts[:3]))
    # กลุ่มพวกนี้เป็นของเกมเสมอ ต่อให้แพ็กจะเขียนทับบางอันก็ตาม
    return out - VANILLA_GROUPS


def _anim_missing(name, anims, owned):
    if name in anims:
        return False
    parts = name.split('.')
    prefix = '.'.join(parts[:2]) if parts[0] == 'animation' else '.'.join(parts[:3])
    return prefix in owned


def check(root):
    rep = Report()
    bp, rp = find_sides(root)
    if bp is None and rp is None:
        rep.add('error', root, 'ไม่เจอแพ็กที่มี manifest.json เลย')
        return rep
    bp = bp or os.path.join(root, '__no_bp__')
    rp = rp or os.path.join(root, '__no_rp__')

    # ---------------------------------------------------- json อ่านได้ไหม
    for side in (bp, rp):
        if not os.path.isdir(side):
            continue
        for p in _walk_json(side):
            if try_load(p) is None:
                rep.add('error', _rel(root, p), 'อ่านไม่ออก (JSON ผิดรูป)')

    # ---------------------------------------------------- manifest
    uuids = {}
    for side, want in ((bp, 'data'), (rp, 'resources')):
        m = os.path.join(side, 'manifest.json')
        if not os.path.exists(m):
            if os.path.isdir(side):
                rep.add('error', _rel(root, side), 'ไม่มี manifest.json')
            continue
        d = try_load(m) or {}
        h = d.get('header') or {}
        if not h.get('uuid'):
            rep.add('error', _rel(root, m), 'header ไม่มี uuid')
        else:
            uuids.setdefault(h['uuid'], []).append(_rel(root, m))
        types = [x.get('type') for x in (d.get('modules') or [])]
        if want not in types:
            rep.add('error', _rel(root, m),
                    'ไม่มี module ชนิด "%s" - แพ็กนี้จะโหลดไม่ขึ้น' % want)
        if want == 'resources' and 'script' in types:
            rep.add('error', _rel(root, m),
                    'มี module script อยู่ใน resource pack - ต้องอยู่ใน BP')
        for mod in (d.get('modules') or []):
            if not mod.get('uuid'):
                rep.add('error', _rel(root, m), 'module ไม่มี uuid')
            else:
                uuids.setdefault(mod['uuid'], []).append(_rel(root, m) + ' (module)')
        for mod in (d.get('modules') or []):
            if mod.get('type') == 'script':
                entry = mod.get('entry')
                if entry and not os.path.exists(os.path.join(side, entry)):
                    rep.add('error', _rel(root, m),
                            'ชี้ไปที่สคริปต์ที่ไม่มีอยู่: %s' % entry)
    for u, where in uuids.items():
        if len(where) > 1:
            rep.add('error', 'manifest', 'uuid %s ถูกใช้ซ้ำใน %s'
                    % (u, ', '.join(where)))

    # ---------------------------------------------------- เก็บของใน RP
    geos = {}          # identifier -> (bones, tw, th, ไฟล์)
    anims = {}         # ชื่อ animation -> (bones ที่สั่ง, ไฟล์)
    controllers = set()
    if os.path.isdir(rp):
        for p in _walk_json(rp):
            d = try_load(p)
            if not isinstance(d, dict):
                continue
            for g in d.get('minecraft:geometry') or []:
                de = g.get('description') or {}
                if de.get('identifier'):
                    geos[de['identifier']] = (
                        set(b.get('name') for b in (g.get('bones') or [])
                            if isinstance(b, dict)),
                        de.get('texture_width'), de.get('texture_height'),
                        _rel(root, p))
            if isinstance(d.get('animations'), dict) and 'minecraft:geometry' not in d:
                for name, a in d['animations'].items():
                    if isinstance(a, dict):
                        anims[name] = (set((a.get('bones') or {}).keys()),
                                       _rel(root, p))
            for name in (d.get('render_controllers') or {}):
                controllers.add(name)
            for name in (d.get('animation_controllers') or {}):
                anims.setdefault(name, (set(), _rel(root, p)))

    owned = _pack_prefixes(anims)

    def tex_exists(side, ref):
        for ext in ('.png', '.tga'):
            if os.path.exists(os.path.join(side, ref.replace('/', os.sep) + ext)):
                return True
        return False

    def check_geo_texture(where, gid, texref):
        if gid not in geos:
            return
        bones, tw, th, gfile = geos[gid]
        if not tw or not th:
            return
        for ext in ('.png', '.tga'):
            p = os.path.join(rp, texref.replace('/', os.sep) + ext)
            if os.path.exists(p):
                w, h = png_size(p)
                if w and h and not (w % tw == 0 and h % th == 0
                                    and w // tw == h // th):
                    rep.add('warn', where,
                            'เท็กซ์เจอร์ %dx%d ไม่เข้ากับที่โมเดลบอกไว้ %dx%d '
                            '- ลายจะเลื่อน' % (w, h, tw, th))
                return

    def check_anim_bones(where, gid, names):
        if gid not in geos:
            return
        bones = geos[gid][0]
        for n in names:
            if n not in anims:
                continue
            touched = anims[n][0]
            if bones and touched and not (bones & touched):
                rep.add('warn', where,
                        'อนิเมชั่น %s สั่ง bone %s แต่โมเดลไม่มีเลย - จะไม่ขยับ'
                        % (n, ', '.join(sorted(touched)[:3])))

    # ---------------------------------------------------- attachable
    item_tex = {}
    dead_icons = {}
    icon_used = set()
    if os.path.isdir(rp):
        it = os.path.join(rp, 'textures', 'item_texture.json')
        d = try_load(it)
        if isinstance(d, dict):
            item_tex = d.get('texture_data') or {}
            for key, v in item_tex.items():
                # ค่าตรงนี้เขียนได้หลายแบบ - dict, สตริงเดี่ยว, หรือ list
                if isinstance(v, dict):
                    ref = v.get('textures')
                else:
                    ref = v
                if isinstance(ref, list):
                    ref = ref[0] if ref else ''
                if isinstance(ref, dict):
                    ref = ref.get('path') or ''
                if ref and isinstance(ref, str) and not tex_exists(rp, ref):
                    dead_icons[key] = ref

        for p in _walk_json(rp):
            d = try_load(p)
            if not isinstance(d, dict) or 'minecraft:attachable' not in d:
                continue
            de = d['minecraft:attachable'].get('description') or {}
            where = _rel(root, p)
            gid = (de.get('geometry') or {}).get('default')
            if gid and gid not in geos:
                rep.add('error', where, 'อ้าง geometry ที่ไม่มีในแพ็ก: %s' % gid)
            texref = (de.get('textures') or {}).get('default')
            if texref and not texref.startswith('textures/misc/'):
                if not tex_exists(rp, texref):
                    rep.add('error', where,
                            'ชี้ไปที่เท็กซ์เจอร์ที่ไม่มีอยู่: %s' % texref)
                elif gid:
                    check_geo_texture(where, gid, texref)
            used = list((de.get('animations') or {}).values())
            for n in used:
                if _anim_missing(n, anims, owned):
                    rep.add('error', where, 'อ้างอนิเมชั่นที่ไม่มี: %s' % n)
            if gid:
                check_anim_bones(where, gid, used)
            for rc in de.get('render_controllers') or []:
                name = rc if isinstance(rc, str) else list(rc)[0]
                if name.startswith('controller.render.') \
                        and name not in controllers \
                        and name not in ('controller.render.armor',
                                         'controller.render.item_default'):
                    rep.add('error', where,
                            'อ้าง render controller ที่ไม่มี: %s' % name)

    # ---------------------------------------------------- ไอเทม
    bp_items, bp_entities = set(), set()
    if os.path.isdir(bp):
        for p in _walk_json(bp):
            d = try_load(p)
            if not isinstance(d, dict):
                continue
            if 'minecraft:item' in d:
                it = d['minecraft:item']
                ident = (it.get('description') or {}).get('identifier')
                bp_items.add(ident)
                comp = it.get('components') or {}
                icon = comp.get('minecraft:icon')
                if isinstance(icon, dict):
                    icon = (icon.get('textures') or {}).get('default')
                if icon:
                    icon_used.add(icon)
                if icon and item_tex and icon not in item_tex:
                    rep.add('error', _rel(root, p),
                            'ไอคอน "%s" ไม่ได้ลงทะเบียนใน item_texture.json '
                            '- ในเกมจะขึ้นเป็นสี่เหลี่ยมม่วงดำ' % icon)
                geo = comp.get('minecraft:geometry')
                if isinstance(geo, dict):
                    gid = geo.get('value')
                    if gid and gid not in geos:
                        rep.add('error', _rel(root, p),
                                'ไอเทมอ้าง geometry ที่ไม่มี: %s' % gid)
                mats = comp.get('minecraft:material_instances') or {}
                for k, v in mats.items():
                    t = (v or {}).get('texture')
                    if t:
                        icon_used.add(t)
                    if t and item_tex and t not in item_tex:
                        rep.add('error', _rel(root, p),
                                'material_instances ใช้ลาย "%s" '
                                'ที่ไม่ได้ลงทะเบียนใน item_texture.json' % t)
            if 'minecraft:entity' in d:
                ident = ((d['minecraft:entity'].get('description') or {})
                         .get('identifier'))
                if ident:
                    bp_entities.add(ident)

    # ---------------------------------------------------- เอนทิตี้ฝั่งภาพ
    rp_entities = set()
    if os.path.isdir(rp):
        for p in _walk_json(rp):
            d = try_load(p)
            if not isinstance(d, dict) or 'minecraft:client_entity' not in d:
                continue
            de = d['minecraft:client_entity'].get('description') or {}
            where = _rel(root, p)
            ident = de.get('identifier')
            if ident:
                rp_entities.add(ident)
            for key, gid in (de.get('geometry') or {}).items():
                if isinstance(gid, str) and gid not in geos \
                        and not gid.startswith('geometry.humanoid') \
                        and gid != 'geometry.cape':
                    rep.add('error', where,
                            'อ้าง geometry ที่ไม่มีในแพ็ก: %s' % gid)
            for key, ref in (de.get('textures') or {}).items():
                if not isinstance(ref, str):
                    continue
                if ref.startswith(('textures/entity/steve',
                                   'textures/entity/cape',
                                   'textures/misc/')):
                    continue
                if not tex_exists(rp, ref):
                    rep.add('error', where,
                            'ชี้ไปที่เท็กซ์เจอร์ที่ไม่มีอยู่: %s' % ref)
            used = list((de.get('animations') or {}).values())
            for n in used:
                if _anim_missing(n, anims, owned):
                    rep.add('error', where, 'อ้างอนิเมชั่นที่ไม่มี: %s' % n)
            gid0 = (de.get('geometry') or {}).get('default')
            if gid0:
                check_anim_bones(where, gid0, used)
                t0 = (de.get('textures') or {}).get('default')
                if t0:
                    check_geo_texture(where, gid0, t0)
            for rc in de.get('render_controllers') or []:
                name = rc if isinstance(rc, str) else list(rc)[0]
                if name.startswith('controller.render.') \
                        and name not in controllers \
                        and not name.startswith('controller.render.player'):
                    rep.add('error', where,
                            'อ้าง render controller ที่ไม่มี: %s' % name)

    for key, ref in sorted(dead_icons.items()):
        if key in icon_used:
            rep.add('error', 'item_texture.json',
                    'ไอคอน %s ที่ไอเทมใช้อยู่ ชี้ไปที่ไฟล์ที่ไม่มี: %s' % (key, ref))
        else:
            rep.add('warn', 'item_texture.json',
                    'ไอคอน %s ชี้ไปที่ไฟล์ที่ไม่มี: %s (ไม่มีไอเทมไหนใช้ '
                    '- ลบทิ้งได้)' % (key, ref))

    for ident in sorted(bp_entities - rp_entities - {'minecraft:player'}):
        rep.add('warn', 'entity', '%s มีฝั่ง BP แต่ไม่มีฝั่ง RP - จะมองไม่เห็นตัว'
                % ident)
    for ident in sorted(rp_entities - bp_entities - {'minecraft:player'}):
        rep.add('warn', 'entity', '%s มีฝั่ง RP แต่ไม่มีฝั่ง BP - เรียกออกมาไม่ได้'
                % ident)
    return rep


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    if len(sys.argv) < 2:
        print(__doc__)
        return 0
    bad = 0
    for root in sys.argv[1:]:
        rep = check(root)
        print('\n=== %s' % root)
        if not rep.rows:
            print('   ไม่เจอปัญหา')
        for lvl, where, msg in rep.rows:
            print('   [%s] %-40s %s'
                  % ('ต้องแก้' if lvl == 'error' else 'ระวัง ', where[:40], msg))
        print('   สรุป: ต้องแก้ %d, ระวัง %d' % (len(rep.errors), len(rep.warns)))
        bad += len(rep.errors)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
