# -*- coding: utf-8 -*-
"""สแกนคลังแอดออน แล้วบอกว่าแต่ละตัวคืออะไร ใส่อะไรเข้าเกมบ้าง และชนกับใคร

หน่วยที่ใช้เรียก
    pack   = โฟลเดอร์ที่มี manifest.json (BP หรือ RP หนึ่งก้อน)
    addon  = โฟลเดอร์แม่ที่รวบ pack ของมันไว้ (ปกติคือ BP + RP คู่กัน)

ไฟล์นี้ไม่มี GUI เรียกจากบรรทัดคำสั่งดูผลได้เลย
    python catalog.py "D:\\Project moon"
"""
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jsonc import try_load                                    # noqa: E402

BS = chr(92)

# ---------------------------------------------------------------- หมวดหมู่

CATEGORIES = [
    ('model',     'โมเดลตัวละคร',   'เปลี่ยนรูปร่าง/ท่าทางของผู้เล่นทั้งตัว'),
    ('clothes',   'เสื้อผ้า / ชุด',  'สวมทับตัว - ลำตัว แขน ขา'),
    ('accessory', 'เครื่องประดับ',   'ของชิ้นเล็กที่เกาะตามตัว - หู หมวก ปีก รองเท้า'),
    ('weapon',    'อาวุธ',          'ไอเทมที่มีค่าโจมตี ถือแล้วตีได้'),
    ('power',     'พลัง / สกิล',    'ไอเทมที่ใช้แล้วเกิดผล - เวทมนตร์ บัฟ เอฟเฟกต์'),
    ('menu',      'เมนู / ระบบ',    'ตัวเปิด UI หรือระบบหลังบ้าน'),
    ('other',     'อื่น ๆ',          'ยังแยกประเภทไม่ออก'),
]
CAT_LABEL = {k: v for k, v, _ in CATEGORIES}

# bone มาตรฐานของโมเดล steve ที่ของสวมทับใช้เกาะ
BODY_BONES = {'body', 'waist', 'rightArm', 'leftArm', 'rightLeg', 'leftLeg',
              'rightarm', 'leftarm', 'rightleg', 'leftleg'}
HEAD_BONES = {'head', 'hat'}
HAND_BONES = {'rightitem', 'leftitem', 'rightItem', 'leftItem'}
CAPE_BONES = {'cape'}
ALL_BONES = BODY_BONES | HEAD_BONES | HAND_BONES | CAPE_BONES | {'root'}

BONE_TH = {
    'root': 'จุดยืน', 'waist': 'เอว', 'body': 'ลำตัว', 'head': 'หัว',
    'hat': 'ชั้นหมวก', 'cape': 'ผ้าคลุม',
    'rightArm': 'แขนขวา', 'leftArm': 'แขนซ้าย',
    'rightLeg': 'ขาขวา', 'leftLeg': 'ขาซ้าย',
    'rightarm': 'แขนขวา', 'leftarm': 'แขนซ้าย',
    'rightleg': 'ขาขวา', 'leftleg': 'ขาซ้าย',
    'rightitem': 'มือขวา', 'leftitem': 'มือซ้าย',
    'rightItem': 'มือขวา', 'leftItem': 'มือซ้าย',
    'arm': 'แขนมุมมองที่ 1',
}

DYNAMIC_BIND = 'ตามช่องที่ใส่'

# bone ที่โมเดล Epic Fight (หลังแก้แล้ว) มีให้เกาะ
EPICFIGHT_MOUNTS = {'root', 'waist', 'body', 'head', 'hat', 'cape',
                    'rightArm', 'leftArm', 'rightLeg', 'leftLeg',
                    'rightitem', 'leftitem'}

def png_size(path):
    """อ่านขนาดภาพจากหัวไฟล์ png - ไม่ต้องลงไลบรารีเพิ่ม"""
    try:
        with open(path, 'rb') as f:
            head = f.read(26)
        if head[:8] == b'\x89PNG\r\n\x1a\n':
            import struct
            w, h = struct.unpack('>II', head[16:24])
            return int(w), int(h)
    except Exception:
        pass
    return (0, 0)


SKIP_DIR_PREFIX = ('_', '.')
SKIP_DIR_NAMES = {'node_modules', '__pycache__', 'tools'}


# ---------------------------------------------------------------- อ่าน pack

def _walk_packs(root):
    """หาโฟลเดอร์ที่มี manifest.json - เจอแล้วไม่ลงลึกต่อ"""
    for dp, dn, fn in os.walk(root):
        base = os.path.basename(dp)
        if base in SKIP_DIR_NAMES or (base.startswith(SKIP_DIR_PREFIX) and dp != root):
            dn[:] = []
            continue
        if 'manifest.json' in fn:
            yield dp
            dn[:] = []


def _bone_targets(bones):
    """bone ในโมเดลนี้จะไปเกาะ bone ชื่ออะไรบนตัวผู้เล่น

    ประกาศ "binding": "'head'" ไว้ = ใช้อันนั้น (ชนะการจับคู่ด้วยชื่อ)
    ไม่ประกาศ = Bedrock จับคู่จากชื่อ bone เอง ซึ่งมีผลเฉพาะ bone ที่ไม่มีพ่อ
    """
    out = []
    for b in bones:
        bind = b.get('binding')
        if bind:
            m = re.match(r"^\s*'([^']+)'\s*$", str(bind))
            out.append(m.group(1) if m else DYNAMIC_BIND)
        elif not b.get('parent') and b.get('name') in ALL_BONES:
            out.append(b['name'])
    seen, uniq = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            uniq.append(x)
    return uniq


def read_pack(pdir):
    p = {
        'dir': pdir, 'name': '?', 'uuid': None, 'version': [],
        'modules': [], 'module_uuids': [], 'deps': [], 'dep_modules': [],
        'min_engine': None, 'kind': '?', 'problems': [],
        'items': [], 'entities': [], 'geos': {}, 'geo_size': {}, 'attachables': [],
        'overrides_player': [], 'has_scripts': False, 'file_count': 0,
        'textures': 0, 'sounds': 0, 'particles': 0, 'ui': 0,
    }
    man = try_load(os.path.join(pdir, 'manifest.json'))
    if man is None:
        p['problems'].append(('error', 'manifest.json อ่านไม่ได้ (รูปแบบ JSON ผิด)'))
        return p

    h = man.get('header', {}) or {}
    p['name'] = h.get('name', '?')
    p['uuid'] = h.get('uuid')
    p['version'] = h.get('version', [])
    p['min_engine'] = h.get('min_engine_version')
    mods = man.get('modules', []) or []
    p['modules'] = [m.get('type') for m in mods]
    p['module_uuids'] = [m.get('uuid') for m in mods if m.get('uuid')]
    p['has_scripts'] = 'script' in p['modules']
    for d in man.get('dependencies', []) or []:
        if d.get('uuid'):
            p['deps'].append(d['uuid'])
        elif d.get('module_name'):
            p['dep_modules'].append('%s %s' % (d['module_name'], d.get('version', '')))

    # ชนิดของ pack: ดูจาก module ก่อน ถ้าไม่ชัดค่อยเดาจากไฟล์ข้างใน
    if 'resources' in p['modules']:
        p['kind'] = 'RP'
    elif 'data' in p['modules']:
        p['kind'] = 'BP'

    for dp, dn, fn in os.walk(pdir):
        rel = os.path.relpath(dp, pdir).replace(BS, '/')
        top = rel.split('/')[0]
        for f in fn:
            p['file_count'] += 1
            ext = os.path.splitext(f)[1].lower()
            full = os.path.join(dp, f)
            if top == 'textures' and ext in ('.png', '.tga', '.jpg'):
                p['textures'] += 1
            elif top == 'sounds':
                p['sounds'] += 1
            elif top == 'particles':
                p['particles'] += 1
            elif top == 'ui':
                p['ui'] += 1
            if ext != '.json':
                continue
            if top == 'models':
                d = try_load(full)
                if not isinstance(d, dict):
                    continue
                for g in d.get('minecraft:geometry', []) or []:
                    try:
                        de = g['description']
                        p['geos'][de['identifier']] = g.get('bones', [])
                        p['geo_size'][de['identifier']] = (
                            de.get('texture_width'), de.get('texture_height'))
                    except Exception:
                        pass
                if 'minecraft:geometry' not in d:          # รูปแบบเก่า 1.8
                    for k, v in d.items():
                        if isinstance(k, str) and k.startswith('geometry.') and isinstance(v, dict):
                            p['geos'][k] = v.get('bones', [])
            elif top == 'attachables':
                d = try_load(full)
                try:
                    desc = d['minecraft:attachable']['description']
                    p['attachables'].append({
                        'id': desc.get('identifier'),
                        'geos': [g for g in (desc.get('geometry') or {}).values()
                                 if isinstance(g, str)],
                        'tex': (desc.get('textures') or {}).get('default'),
                    })
                except Exception:
                    pass
            elif top == 'entity':
                d = try_load(full)
                try:
                    ident = d['minecraft:client_entity']['description']['identifier']
                    p['entities'].append(ident)
                    if ident == 'minecraft:player':
                        p['overrides_player'].append(rel + '/' + f)
                except Exception:
                    pass
            elif top == 'entities':
                d = try_load(full)
                try:
                    ident = d['minecraft:entity']['description']['identifier']
                    p['entities'].append(ident)
                    if ident == 'minecraft:player':
                        p['overrides_player'].append(rel + '/' + f)
                except Exception:
                    pass
            elif top == 'items':
                d = try_load(full)
                try:
                    it = d['minecraft:item']
                    p['items'].append({
                        'id': it['description']['identifier'],
                        'comp': sorted((it.get('components') or {}).keys()),
                        'name': (it.get('components') or {})
                                .get('minecraft:display_name', {}).get('value'),
                    })
                except Exception:
                    pass

    if p['kind'] == '?':
        p['kind'] = 'RP' if (p['textures'] or p['attachables'] or p['geos']) else 'BP'
        p['problems'].append(
            ('error',
             'manifest ไม่มี module ชนิด %s - แพ็กนี้จะโหลดไม่ขึ้นในเกม (กด "แก้ให้อัตโนมัติ" ได้)'
             % ('resources' if p['kind'] == 'RP' else 'data')))
    elif p['kind'] == 'RP' and 'resources' not in p['modules']:
        p['problems'].append(('error', 'manifest ขาด module "resources"'))
    elif p['kind'] == 'BP' and 'data' not in p['modules']:
        p['problems'].append(('error', 'manifest ขาด module "data"'))

    if not p['uuid']:
        p['problems'].append(('error', 'manifest ไม่มี uuid'))
    return p


# ---------------------------------------------------------------- รวมเป็น addon

def _display_name(packs, folder):
    for p in packs:
        n = (p['name'] or '').strip()
        low = n.lower()
        if n and n != '?' and 'bunny' not in low and not low.endswith((' bp', ' rp')):
            return n
    return folder


WEAPON_WORDS = ('sword', 'axe', 'blade', 'katana', 'dagger', 'spear', 'scythe',
                'ดาบ', 'ขวาน')


def _guess_category(a):
    """เดาหมวดจากสิ่งที่แพ็กใส่เข้าเกมจริง ๆ - ผู้ใช้กดเปลี่ยนเองทีหลังได้"""
    if a['overrides_player']:
        return 'model'

    comps, ids = set(), []
    for p in a['packs']:
        for it in p['items']:
            comps.update(it['comp'])
            ids.append((it['id'] or '').lower())
    blob = ' '.join(ids) + ' ' + a['name'].lower()

    if 'minecraft:damage' in comps:
        return 'weapon'

    pts = set(a['attach_points'])
    if len(pts & BODY_BONES) >= 3:
        return 'clothes'
    if pts & (BODY_BONES | HEAD_BONES | CAPE_BONES):
        return 'accessory'
    if any('menu' in i for i in ids):
        return 'menu'
    if any(w in blob for w in WEAPON_WORDS):
        return 'weapon'
    if 'minecraft:wearable' in comps:
        return 'accessory'
    if a['has_scripts'] or a['particles']:
        return 'power'
    if a['attachables']:
        return 'accessory'          # ของประดับที่ลอยตามมือ ไม่ได้เกาะ bone
    return 'other'


_BACKUP_RE = re.compile(
    r'(?:^|[\s_\-])(?:backup|copy|old|bak|เก่า|สำรอง)\b|\(\d+\)\s*$|\s\d+\s*$',
    re.IGNORECASE)


def _is_backup(folder):
    return bool(_BACKUP_RE.search(folder))


def build_addon(folder_dir, packs, root):
    rel = os.path.relpath(folder_dir, root).replace(BS, '/')
    a = {
        'id': rel,
        # id ซ้ำกันได้ถ้าคลังสองอันมีโฟลเดอร์ชื่อเดียวกัน (Hide Wear มีทั้งสองที่)
        # key เอาไว้ใช้เป็นตัวระบุตัวตนจริง ๆ ห้ามซ้ำ
        'key': os.path.basename(root.rstrip(BS + '/')) + '/' + rel,
        'dir': folder_dir,
        'root': root,
        'folder': os.path.basename(folder_dir),
        'packs': packs,
        'problems': [],
    }
    a['name'] = _display_name(packs, a['folder'])
    a['overrides_player'] = [x for p in packs for x in p['overrides_player']]
    a['has_scripts'] = any(p['has_scripts'] for p in packs)
    a['particles'] = sum(p['particles'] for p in packs)
    a['textures'] = sum(p['textures'] for p in packs)
    a['file_count'] = sum(p['file_count'] for p in packs)

    geos = {}
    for p in packs:
        geos.update(p['geos'])

    pts, unresolved = [], []
    for p in packs:
        for at in p['attachables']:
            for gid in at['geos']:
                bones = geos.get(gid)
                if bones is None:
                    unresolved.append((at['id'], gid))
                    continue
                pts.extend(_bone_targets(bones))
    seen = set()
    a['attach_points'] = [x for x in pts if not (x in seen or seen.add(x))]
    a['unresolved_geo'] = unresolved

    a['items'] = [it for p in packs for it in p['items']]
    a['entities'] = sorted({e for p in packs for e in p['entities']})
    a['attachables'] = [at['id'] for p in packs for at in p['attachables'] if at['id']]
    a['geo_ids'] = sorted(geos)
    a['category'] = _guess_category(a)
    a['is_backup'] = _is_backup(a['folder'])
    a['in_world'] = bool(re.search(r'/(behavior_packs|resource_packs|world_data)(/|$)',
                                   a['id'] + '/'))

    for p in packs:
        for lvl, msg in p['problems']:
            a['problems'].append((lvl, '%s: %s' % (p['kind'], msg)))
    for aid, gid in unresolved:
        a['problems'].append(('warn', 'attachable %s อ้าง geometry %s ที่ไม่มีในแพ็ก' % (aid, gid)))

    _check_textures(a)

    kinds = [p['kind'] for p in packs]
    if 'BP' in kinds and 'RP' not in kinds and (a['items'] or a['entities']):
        a['problems'].append(('warn', 'มีแต่ BP ไม่มี RP - ไอเทมจะไม่มีรูป'))
    if 'RP' in kinds and 'BP' not in kinds:
        a['problems'].append(('warn', 'มีแต่ RP ไม่มี BP'))

    # ของที่เกาะ bone ซึ่งโมเดล Epic Fight ไม่มี
    # ยกเว้น 'arm' - เป็น bone ของแขนมุมมองที่หนึ่ง ซึ่ง Epic Fight ไม่ได้แตะ
    # (โหมดต่อสู้เปลี่ยนแค่ตัวที่มองจากมุมมองที่สาม) เลยไม่นับว่าเป็นปัญหา
    bad = [b for b in a['attach_points']
           if b != DYNAMIC_BIND and b in BONE_TH and b not in EPICFIGHT_MOUNTS
           and b != 'arm']
    a['epicfight_missing'] = bad
    return a


def _check_textures(a):
    """เท็กซ์เจอร์ที่ attachable ชี้ไป - มีจริงไหม และขนาดเข้ากับโมเดลไหม

    Bedrock ใช้เท็กซ์เจอร์ความละเอียดสูงกว่าที่โมเดลประกาศได้ ขอแค่เป็น
    "เท่าตัวลงตัว" เท่ากันทั้งกว้างและสูง เช่นโมเดลบอก 64x64 ใช้ 1024x1024
    (16 เท่า) ได้ แต่ 1048x1048 ไม่ได้ - UV จะเลื่อนทั้งใบ
    """
    sizes = {}
    for p in a['packs']:
        sizes.update(p.get('geo_size') or {})
    for p in a['packs']:
        for at in p['attachables']:
            tex = at.get('tex')
            if not tex or not isinstance(tex, str):
                continue
            png = os.path.join(p['dir'], tex.replace('/', os.sep) + '.png')
            if not os.path.exists(png):
                alt = os.path.join(p['dir'], tex.replace('/', os.sep) + '.tga')
                if os.path.exists(alt):
                    continue
                a['problems'].append(
                    ('error', 'attachable %s ชี้ไปที่เท็กซ์เจอร์ที่ไม่มีอยู่: %s'
                     % (at['id'], tex)))
                continue
            gid = (at.get('geos') or [None])[0]
            gw, gh = sizes.get(gid) or (None, None)
            if not gw or not gh:
                continue
            w, h = png_size(png)
            if not w or not h:
                continue
            if not (w % gw == 0 and h % gh == 0 and w // gw == h // gh):
                a['problems'].append(
                    ('error',
                     'เท็กซ์เจอร์ %s ขนาด %dx%d ไม่เข้ากับโมเดลที่บอกไว้ %dx%d '
                     '- ลายจะเลื่อน (ต้องเป็นเท่าตัวลงตัว เช่น %dx%d)'
                     % (os.path.basename(png), w, h, gw, gh, gw * 16, gh * 16)))


def scan(roots):
    """roots = รายชื่อโฟลเดอร์คลัง - คืน list ของ addon เรียงตามชื่อ"""
    addons = []
    for root in roots:
        if not os.path.isdir(root):
            continue
        root = os.path.abspath(root)
        groups = {}
        for pdir in _walk_packs(root):
            parent = os.path.dirname(pdir)
            if os.path.abspath(parent) == root:
                parent = pdir          # pack วางอยู่ที่ราก - นับตัวมันเองเป็น addon
            groups.setdefault(parent, []).append(pdir)
        for parent, pdirs in sorted(groups.items()):
            packs = [read_pack(d) for d in sorted(pdirs)]
            addons.append(build_addon(parent, packs, root))

    # โฟลเดอร์เดียวกันถูกก๊อปไว้หลายที่เต็มไปหมด - จับคู่ตัวที่เนื้อหาเหมือนกัน
    # แล้วชี้ให้เห็นว่าอันไหนเป็นตัวซ้ำของอันไหน จะได้ไม่ต้องเลื่อนดูซ้ำ ๆ
    first = {}
    for a in addons:
        sig = (tuple(sorted(i['id'] or '' for i in a['items'])),
               tuple(sorted(a['attachables'])), tuple(a['geo_ids']),
               a['file_count'])
        a['dup_of'] = first.setdefault(sig, a['key'])
        if a['dup_of'] == a['key']:
            a['dup_of'] = None

    addons.sort(key=lambda a: (a['category'], a['name'].lower(), a['key']))
    return addons


# ---------------------------------------------------------------- ตรวจการชนกัน

def _dupes(pairs):
    """pairs = [(key, ownerlabel)] -> {key: [owner, ...]} เฉพาะที่ซ้ำ"""
    d = {}
    for k, owner in pairs:
        if k:
            d.setdefault(k, []).append(owner)
    return {k: v for k, v in d.items() if len(set(v)) > 1}


def conflicts(addons):
    """addons = เฉพาะตัวที่เลือกไว้ - คืน list ของ (ระดับ, หัวข้อ, รายละเอียด)"""
    out = []

    pack_uuid, mod_uuid, item_id, geo_id, att_id, ent_id = [], [], [], [], [], []
    for a in addons:
        for p in a['packs']:
            lbl = '%s [%s]' % (a['name'], p['kind'])
            pack_uuid.append((p['uuid'], lbl))
            for mu in p['module_uuids']:
                mod_uuid.append((mu, lbl))
        for it in a['items']:
            item_id.append((it['id'], a['name']))
        for g in a['geo_ids']:
            geo_id.append((g, a['name']))
        for x in a['attachables']:
            att_id.append((x, a['name']))
        for e in a['entities']:
            if e != 'minecraft:player':
                ent_id.append((e, a['name']))

    for k, owners in sorted(_dupes(pack_uuid).items()):
        out.append(('error', 'UUID ของแพ็กซ้ำกัน',
                    'เกมจะโหลดขึ้นแค่ตัวเดียว - %s\n   ใช้ร่วมกัน: %s'
                    % (k, ', '.join(sorted(set(owners))))))
    for k, owners in sorted(_dupes(mod_uuid).items()):
        out.append(('error', 'UUID ของ module ซ้ำกัน',
                    '%s\n   ใช้ร่วมกัน: %s' % (k, ', '.join(sorted(set(owners))))))
    for k, owners in sorted(_dupes(item_id).items()):
        out.append(('error', 'ชื่อไอเทมซ้ำกัน',
                    '%s - ตัวที่โหลดทีหลังจะทับตัวแรก\n   มาจาก: %s'
                    % (k, ', '.join(sorted(set(owners))))))
    for k, owners in sorted(_dupes(ent_id).items()):
        out.append(('error', 'ชื่อเอนทิตี้ซ้ำกัน',
                    '%s\n   มาจาก: %s' % (k, ', '.join(sorted(set(owners))))))
    for k, owners in sorted(_dupes(att_id).items()):
        out.append(('warn', 'ชื่อ attachable ซ้ำกัน',
                    '%s\n   มาจาก: %s' % (k, ', '.join(sorted(set(owners))))))
    for k, owners in sorted(_dupes(geo_id).items()):
        out.append(('warn', 'ชื่อ geometry ซ้ำกัน',
                    '%s - โมเดลอาจสลับกัน\n   มาจาก: %s'
                    % (k, ', '.join(sorted(set(owners))))))

    models = [a for a in addons if a['overrides_player']]
    if len(models) > 1:
        out.append(('error', 'โมเดลตัวละครชนกัน',
                    'มี %d ตัวที่ทับไฟล์ player เดียวกัน ใช้ได้ทีละตัวเท่านั้น\n   %s'
                    % (len(models), ', '.join(a['name'] for a in models))))

    ef = [a for a in addons if _is_epicfight(a)]
    if ef:
        for a in addons:
            if a['epicfight_missing'] and a not in ef:
                out.append(('warn', 'เกาะโมเดล Epic Fight ไม่ได้',
                            '%s ใช้ bone: %s'
                            % (a['name'], ', '.join(a['epicfight_missing']))))

    # BP ที่ประกาศ dependency ไปหา RP ที่ไม่ได้เลือกมาด้วย
    have = {p['uuid'] for a in addons for p in a['packs']}
    for a in addons:
        for p in a['packs']:
            for dep in p['deps']:
                if dep not in have:
                    out.append(('warn', 'ขาดแพ็กที่ต้องใช้คู่กัน',
                                '%s [%s] ต้องการ UUID %s ที่ไม่ได้เลือกไว้'
                                % (a['name'], p['kind'], dep)))

    for a in addons:
        for lvl, msg in a['problems']:
            out.append((lvl, a['name'], msg))
    return out


def _is_epicfight(a):
    if 'geometry.mb_player_body' in a['geo_ids']:
        return True
    return 'epic' in a['name'].lower() or 'epic' in a['id'].lower()


# ---------------------------------------------------------------- CLI

def _fmt(a):
    bits = []
    if a['items']:
        bits.append('ไอเทม %d' % len(a['items']))
    if a['attachables']:
        bits.append('โมเดลสวม %d' % len(a['attachables']))
    if a['has_scripts']:
        bits.append('สคริปต์')
    if a['particles']:
        bits.append('พาร์ทิเคิล')
    if a['overrides_player']:
        bits.append('ทับ player')
    return ', '.join(bits) or '-'


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    roots = sys.argv[1:] or ['.']
    addons = scan(roots)
    cur = None
    for a in addons:
        if a['category'] != cur:
            cur = a['category']
            print('\n=== %s ===' % CAT_LABEL[cur])
        print('  %-34s %-46s %s' % (a['name'][:34], a['id'][:46], _fmt(a)))
        for lvl, msg in a['problems']:
            print('        [%s] %s' % (lvl, msg))
    print('\nรวม %d แอดออน' % len(addons))
    print('\n--- ตรวจการชนกันถ้าเปิดพร้อมกันทั้งหมด ---')
    for lvl, title, detail in conflicts(addons):
        print('  [%s] %s :: %s' % (lvl, title, detail.replace('\n', ' ')))


if __name__ == '__main__':
    main()
