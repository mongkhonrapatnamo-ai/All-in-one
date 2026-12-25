# -*- coding: utf-8 -*-
"""ตัวปั้นแอดออน - โยนไฟล์เข้ามา แล้วมันจัดเป็นแอดออนที่เล่นได้ให้เอง

โครงหลัก
    Asset    ไฟล์หนึ่งไฟล์ที่โยนเข้ามา พร้อมกับที่อ่านได้ว่ามันคืออะไร
    Entry    ของหนึ่งชิ้นที่จะสร้าง (ไอเทม หรือ เอนทิตี้) - แอดออนเดียวมีได้หลายชิ้น
    Project  รวมทุกอย่าง แล้วเขียนออกเป็นแพ็ก BP/RP + .mcaddon

สูตรของแต่ละอย่างลอกมาจากแอดออนที่ใช้งานได้จริงในคลัง
    Cat Boot / Inukung      ของสวมใส่
    Sword / SYLVANIS AXE    อาวุธ
    Frostbite               ไอเทมที่มีสคริปต์
    _t0xbun                 โมเดลแทนตัวผู้เล่น
    Hide Wear (cube)        เอนทิตี้
manifest ใช้แบบเดียวกันหมด - ดู tools/manifest.py
"""
import io
import json
import os
import re
import shutil
import struct
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bbmodel                                                # noqa: E402
import manifest as MF                                         # noqa: E402
from jsonc import try_load                                    # noqa: E402

BS = chr(92)
ITEM_FORMAT = '1.20.80'
ENTITY_FORMAT = '1.21.0'
CLIENT_ENTITY_FORMAT = '1.10.0'

TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), 'templates', 'player_model')


# ================================================================ ตัวเลือก

ENTRY_TYPES = [
    ('item', 'ไอเทม'),
    ('entity', 'เอนทิตี้ (ตัวละคร / มอนสเตอร์)'),
]
ENTRY_TYPE_LABEL = {k: v for k, v in ENTRY_TYPES}

KINDS = [
    ('cosmetic', 'เครื่องประดับ / ชุด (สวมใส่)',
     'ใส่แล้วโมเดลไปเกาะบนตัว - หู หมวก ปีก เสื้อ รองเท้า'),
    ('player', 'โมเดลตัวละคร (ใส่แล้วเปลี่ยนทั้งตัว)',
     'ใส่ในช่องหมวกแล้วกลายร่างทั้งตัว ถอดออกกลับเป็น steve'),
    ('weapon', 'อาวุธ (ถือแล้วตีได้)',
     'มีค่าโจมตี และโชว์โมเดล 3 มิติในมือ'),
    ('held', 'ของถือ / ไอเทมธรรมดา',
     'ถือได้เฉย ๆ ติ๊กฟังก์ชันเพิ่มเองข้างล่างได้'),
    ('power', 'พลัง / สกิล (มีสคริปต์)',
     'ใช้แล้วเกิดผล - ใส่เอฟเฟกต์ เสียง'),
]
KIND_LABEL = {k: v for k, v, _ in KINDS}
KIND_DESC = {k: d for k, _, d in KINDS}

SLOTS = [
    ('slot.armor.head', 'หัว (ช่องหมวก)'),
    ('slot.armor.chest', 'ลำตัว (ช่องเกราะอก)'),
    ('slot.armor.legs', 'ขา (ช่องกางเกง)'),
    ('slot.armor.feet', 'เท้า (ช่องรองเท้า)'),
    ('slot.weapon.offhand', 'มือรอง (ไม่กินช่องเกราะ)'),
]
SLOT_LABEL = {k: v for k, v in SLOTS}

HIDE_LAYER = {
    'slot.armor.head': 'variable.helmet_layer_visible = 0.0;',
    'slot.armor.chest': 'variable.chest_layer_visible = 0.0;',
    'slot.armor.legs': 'variable.leg_layer_visible = 0.0;',
    'slot.armor.feet': 'variable.boot_layer_visible = 0.0;',
}

# ฟังก์ชันเสริมของไอเทม - ติ๊กเปิดได้อิสระ ไม่ขึ้นกับประเภท
# (คีย์, ป้ายชื่อ, [(คีย์ช่องกรอก, ป้าย, ค่าเริ่มต้น)])
FUNCS = [
    ('damage', 'ค่าโจมตี', [('value', 'แรง', '6')]),
    ('durability', 'ความทนทาน', [('max', 'ใช้ได้กี่ครั้ง', '250')]),
    ('enchant', 'ใส่มนตร์ได้', [('slot', 'ประเภท', 'sword'), ('value', 'ค่า', '10')]),
    ('digger', 'ขุด/ตัดได้เร็ว', [('speed', 'ความเร็ว', '8')]),
    ('food', 'กินได้', [('nutrition', 'อิ่ม', '4'), ('saturation', 'ฟื้นพลัง', '0.6')]),
    ('fuel', 'ใช้เป็นเชื้อเพลิง', [('duration', 'กี่วินาที', '20')]),
    ('cooldown', 'คูลดาวน์หลังใช้', [('duration', 'กี่วินาที', '3')]),
    ('glint', 'เรืองแสงเหมือนของมีมนตร์', []),
    ('stack', 'ซ้อนกันได้', [('size', 'สูงสุด', '16')]),
    ('offhand', 'ใส่มือรองได้', []),
]
FUNC_LABEL = {k: v for k, v, _ in FUNCS}
FUNC_FIELDS = {k: f for k, _, f in FUNCS}

ENCHANT_SLOTS = ['sword', 'axe', 'pickaxe', 'shovel', 'hoe', 'bow', 'crossbow',
                 'armor_head', 'armor_torso', 'armor_legs', 'armor_feet',
                 'shield', 'elytra', 'fishing_rod', 'all', 'g_armor', 'g_digging']

POWER_TARGETS = [
    ('self', 'กดใช้แล้วติดที่ตัวเอง'),
    ('enemy', 'ตีศัตรูแล้วศัตรูติดเอฟเฟกต์'),
]
POWER_TARGET_LABEL = {k: v for k, v in POWER_TARGETS}

EFFECT_CHOICES = [
    'speed', 'slowness', 'strength', 'resistance', 'regeneration',
    'jump_boost', 'fire_resistance', 'invisibility', 'night_vision',
    'absorption', 'haste', 'levitation', 'weakness', 'poison',
    'wither', 'slow_falling', 'freezing', 'blindness', 'nausea',
    'instant_health', 'instant_damage', 'saturation', 'health_boost',
]

ENTITY_PRESETS = [
    ('decor', 'อยู่นิ่ง ๆ (ของตกแต่ง)',
     'ไม่ขยับ ไม่โดนตี ไม่ตกพื้น - ใช้โชว์โมเดล'),
    ('passive', 'เดินไปมา (สัตว์)',
     'เดินสุ่ม มองผู้เล่น ตกใจหนีเมื่อโดนตี'),
    ('hostile', 'ไล่ตีผู้เล่น (ศัตรู)',
     'ไล่ล่าและโจมตีผู้เล่นที่เข้าใกล้'),
]
ENTITY_PRESET_LABEL = {k: v for k, v, _ in ENTITY_PRESETS}

# bone มาตรฐานของโมเดล steve ที่ของสวมทับใช้เกาะ
HEAD_BONES = {'head', 'hat'}
CHEST_BONES = {'body', 'waist', 'rightArm', 'leftArm', 'rightarm', 'leftarm', 'cape'}
LEG_BONES = {'rightLeg', 'leftLeg', 'rightleg', 'leftleg'}
HAND_BONES = {'rightitem', 'leftitem', 'rightItem', 'leftItem'}
ALL_ATTACH = HEAD_BONES | CHEST_BONES | LEG_BONES | HAND_BONES | {'root', 'arm'}

PLAYER_BONES = ['head', 'body', 'rightArm', 'leftArm', 'rightLeg', 'leftLeg']
WEAPON_WORDS = ('sword', 'axe', 'blade', 'katana', 'dagger', 'spear', 'scythe',
                'bow', 'staff', 'wand', 'hammer', 'ดาบ', 'ขวาน')


# ================================================================ ตัวช่วย

def slug(s):
    s = re.sub(r'[^0-9a-zA-Z]+', '_', (s or '').strip()).strip('_').lower()
    return s or 'item'


def title_of(s):
    return ' '.join(w.capitalize() for w in re.split(r'[_\s-]+', s) if w) or 'Item'


def png_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        pass
    try:
        with open(path, 'rb') as f:
            head = f.read(26)
        if head[:8] == b'\x89PNG\r\n\x1a\n':
            w, h = struct.unpack('>II', head[16:24])
            return int(w), int(h)
    except Exception:
        pass
    return (0, 0)


def _write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def _copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.abspath(src) != os.path.abspath(dst):
        shutil.copy2(src, dst)


def _make_icon(src, dst, size=32):
    """ตัดส่วนที่ไม่โปร่งใสของเท็กซ์เจอร์มาทำไอคอน"""
    try:
        from PIL import Image
    except Exception:
        return False
    try:
        im = Image.open(src).convert('RGBA')
        box = im.getbbox()
        if box:
            im = im.crop(box)
        w, h = im.size
        side = max(w, h)
        canvas = Image.new('RGBA', (side, side), (0, 0, 0, 0))
        canvas.paste(im, ((side - w) // 2, (side - h) // 2))
        canvas = canvas.resize((size, size), Image.NEAREST)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        canvas.save(dst)
        return True
    except Exception:
        return False


def _blank_png(dst, size=16):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        from PIL import Image
        Image.new('RGBA', (size, size), (255, 0, 255, 255)).save(dst)
    except Exception:
        with open(dst, 'wb') as f:
            f.write(b'')


def _name_score(a, b):
    a, b = slug(a), slug(b)
    if a == b:
        return 4
    if a in b or b in a:
        return 2
    return 1 if (set(a.split('_')) & set(b.split('_'))) else 0


# ================================================================ อ่านไฟล์

class Asset(object):
    def __init__(self, path, role, label, **extra):
        self.path = path
        self.role = role     # geo / texture / icon / animation / particle /
        self.label = label   # sound / bbmodel / sound_def
        self.__dict__.update(extra)

    @property
    def base(self):
        return os.path.splitext(os.path.basename(self.path))[0]

    def __repr__(self):
        return '<Asset %s %s>' % (self.role, os.path.basename(self.path))


def _read_geo(path):
    """อ่าน .geo.json - คืนทุก geometry ที่อยู่ในไฟล์"""
    d = try_load(path)
    if not isinstance(d, dict):
        return []
    out = []
    geos = d.get('minecraft:geometry')
    if isinstance(geos, list):
        for g in geos:
            desc = g.get('description') or {}
            if not desc.get('identifier'):
                continue
            bones = g.get('bones') or []
            out.append({'identifier': desc['identifier'],
                        'tw': desc.get('texture_width') or 0,
                        'th': desc.get('texture_height') or 0,
                        'bones': bones,
                        'bone_names': [b.get('name') for b in bones
                                       if isinstance(b, dict)]})
    else:                                              # รูปแบบเก่า 1.8
        for k, v in d.items():
            if not (isinstance(k, str) and k.startswith('geometry.')):
                continue
            v = v if isinstance(v, dict) else {}
            bones = v.get('bones') or []
            out.append({'identifier': k,
                        'tw': v.get('texturewidth') or 0,
                        'th': v.get('textureheight') or 0,
                        'bones': bones,
                        'bone_names': [b.get('name') for b in bones
                                       if isinstance(b, dict)]})
    return out


def _bind_targets(bones):
    """bone ที่โมเดลจะไปเกาะบนตัวผู้เล่น"""
    out = []
    for b in bones:
        if not isinstance(b, dict):
            continue
        bind = b.get('binding')
        if bind:
            m = re.match(r"^\s*'([^']+)'\s*$", str(bind))
            out.append(m.group(1) if m else '*ตามช่องที่ใส่*')
        elif not b.get('parent') and b.get('name') in ALL_ATTACH:
            out.append(b.get('name'))
    seen, uniq = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            uniq.append(x)
    return uniq


def guess_slot(targets):
    t = set(targets)
    if t & HEAD_BONES:
        return 'slot.armor.head'
    if t & CHEST_BONES:
        return 'slot.armor.chest'
    if t & LEG_BONES:
        return 'slot.armor.feet'
    return None


def inspect(paths):
    """อ่านไฟล์ที่โยนเข้ามาทั้งหมด แล้วคืน Project ที่จัดชิ้นงานไว้ให้แล้ว"""
    files = []
    for p in paths:
        p = os.path.abspath(p)
        if os.path.isdir(p):
            for dp, dn, fn in os.walk(p):
                dn[:] = [d for d in dn if not d.startswith(('.', '__'))]
                for f in fn:
                    files.append(os.path.join(dp, f))
        elif os.path.isfile(p):
            files.append(p)

    assets, notes = [], []
    for f in sorted(set(files)):
        low = os.path.basename(f).lower()
        ext = os.path.splitext(low)[1]

        if ext == '.bbmodel':
            try:
                info = bbmodel.inspect(f)
            except Exception as e:
                notes.append(('warn', '%s อ่านไม่ออก: %s' % (low, e)))
                continue
            assets.append(Asset(
                f, 'bbmodel',
                'ไฟล์ Blockbench %s - กล่อง %d, ผิวโค้ง %d, เท็กซ์เจอร์ %d, '
                'อนิเมชั่น %d'
                % (info.get('model_format', '?'), info['cubes'], info['meshes'],
                   info['textures'], info['animations']), info=info))
            continue

        if ext == '.json':
            geos = _read_geo(f)
            if geos:
                for g in geos:
                    tg = _bind_targets(g['bones'])
                    assets.append(Asset(
                        f, 'geo',
                        'โมเดล %s  (bone %d, เกาะ: %s)'
                        % (g['identifier'], len(g['bones']),
                           ', '.join(tg) or 'ไม่เกาะ bone'),
                        geo=g, targets=tg))
                continue
            d = try_load(f)
            if isinstance(d, dict) and isinstance(d.get('animations'), dict):
                names = sorted(d['animations'])
                bones = set()
                for a in d['animations'].values():
                    if isinstance(a, dict):
                        bones.update((a.get('bones') or {}).keys())
                assets.append(Asset(f, 'animation',
                                    'อนิเมชั่น %d ท่า: %s'
                                    % (len(names), ', '.join(names[:3])),
                                    names=names, bones=bones))
                continue
            if isinstance(d, dict) and 'particle_effect' in d:
                pid = ((d['particle_effect'].get('description') or {})
                       .get('identifier', '?'))
                assets.append(Asset(f, 'particle', 'พาร์ทิเคิล ' + pid, pid=pid))
                continue
            if isinstance(d, dict) and 'sound_definitions' in d:
                assets.append(Asset(f, 'sound_def', 'ตารางเสียงเดิม (ไม่ได้ใช้)'))
                continue
            for key, what in (('minecraft:attachable', 'attachable'),
                              ('minecraft:entity', 'เอนทิตี้'),
                              ('minecraft:client_entity', 'เอนทิตี้ฝั่งภาพ'),
                              ('minecraft:item', 'ไอเทม')):
                if isinstance(d, dict) and key in d:
                    notes.append(('info', '%s เป็นไฟล์%sเดิม '
                                          '- ตัวปั้นสร้างให้ใหม่เอง' % (low, what)))
                    break
            else:
                notes.append(('info', 'ข้าม %s (json ที่ยังไม่รู้จัก)' % low))
            continue

        if ext in ('.png', '.tga'):
            w, h = png_size(f)
            role = 'icon' if ('icon' in low or (w and w <= 32 and h <= 32)) \
                else 'texture'
            assets.append(Asset(f, role,
                                '%s %dx%d' % ('ไอคอนไอเทม' if role == 'icon'
                                              else 'เท็กซ์เจอร์โมเดล', w, h),
                                w=w, h=h))
            continue

        if ext in ('.ogg', '.wav', '.mp3', '.fsb'):
            assets.append(Asset(f, 'sound', 'เสียง'))
            continue

        notes.append(('info', 'ข้าม %s (ยังไม่รองรับนามสกุลนี้)' % low))

    return Project(assets, notes)


# ================================================================ ชิ้นงาน

class Entry(object):
    """ของหนึ่งชิ้นที่จะสร้าง - ไอเทมหนึ่งอัน หรือเอนทิตี้หนึ่งตัว"""

    def __init__(self, project, etype='item', kind='held', item_id='item',
                 geo=None):
        self.p = project
        self.etype = etype
        self.kind = kind
        self.item_id = slug(item_id)
        self.display_name = title_of(self.item_id)
        self.geo = geo                 # Asset role=geo หรือ role=bbmodel
        self.texture = None
        self.icon = None
        self.anims = []                # [Asset]

        self.slot = 'slot.armor.head'
        self.hide_armor_layer = True
        self.play_animation = True
        self.item_3d = True

        self.funcs = {}                # {'damage': {'value': '6'}, ...}

        self.power_target = 'self'
        self.power_effects = [('speed', 10, 1)]
        self.power_cooldown = 5
        self.power_sound = 'random.orb'

        self.preset = 'passive'
        self.health = 10
        self.speed = 0.25
        self.attack = 3
        self.scale = 1.0
        self.box_w = 0.8
        self.box_h = 1.8
        self.spawn_egg = True

    # ------------------------------------------------------------ ข้อมูล

    @property
    def full_id(self):
        return '%s:%s' % (slug(self.p.namespace), self.item_id)

    @property
    def geo_id(self):
        if self.kind == 'player' or self.geo is None:
            return 'geometry.' + self.item_id
        if self.geo.role == 'geo':
            return self.geo.geo['identifier']
        return 'geometry.' + self.item_id

    @property
    def bone_names(self):
        if self.geo is not None and self.geo.role == 'geo':
            return set(self.geo.geo['bone_names'])
        return set()

    def has_model(self):
        return self.geo is not None

    def wants_attachable(self):
        return self.etype == 'item' and self.kind != 'player' and self.has_model()

    def uses_script(self):
        return self.etype == 'item' and self.kind == 'power'

    # ------------------------------------------------------------ ตรวจ

    def problems(self):
        out = []
        if not re.match(r'^[a-z][a-z0-9_]*$', self.item_id):
            out.append(('error', '%s: ชื่อ id ใช้ได้แค่ a-z 0-9 _ '
                                 'และต้องขึ้นต้นด้วยตัวอักษร' % self.item_id))
        if self.etype == 'entity':
            if not self.has_model():
                out.append(('error', '%s: เอนทิตี้ต้องมีโมเดล' % self.item_id))
            return out + self._texture_problems()

        if self.kind == 'player':
            if self.geo is None or self.geo.role != 'geo':
                out.append(('error', '%s: โมเดลตัวละครต้องใช้ไฟล์ .geo.json '
                                     '(export Bedrock Geometry จาก Blockbench)'
                            % self.item_id))
            else:
                miss = [b for b in PLAYER_BONES if b not in self.bone_names]
                if miss:
                    out.append(('error',
                                '%s: โมเดลขาด bone %s - ท่าเดิน/ท่าตีของเกม'
                                'จะสั่งไม่ได้ ตัวละครจะยืนแข็ง'
                                % (self.item_id, ', '.join(miss))))
            if not os.path.isdir(TEMPLATE_DIR):
                out.append(('error', 'หาเทมเพลตโมเดลตัวละครไม่เจอ'))
        if not self.has_model():
            out.append(('warn', '%s: ไม่มีโมเดล - จะได้ไอเทมที่มีแต่ไอคอน'
                        % self.item_id))
        if self.kind == 'cosmetic' and self.geo is not None \
                and self.geo.role == 'geo' and not self.geo.targets:
            out.append(('warn', '%s: โมเดลไม่มี bone ชื่อมาตรฐาน '
                                '(head / body / leftLeg ...) ใส่แล้วจะไม่เกาะตัว'
                        % self.item_id))
        return out + self._texture_problems()

    def _texture_problems(self):
        out = []
        if self.has_model() and not self.texture and not (
                self.geo.role == 'bbmodel' and self.geo.info['textures']):
            out.append(('warn', '%s: ไม่มีเท็กซ์เจอร์ - โมเดลจะเป็นสีม่วงดำ'
                        % self.item_id))
        g = self.geo.geo if (self.geo is not None
                             and self.geo.role == 'geo') else None
        t = self.texture
        if g and t and g['tw'] and g['th'] and getattr(t, 'w', 0) \
                and getattr(t, 'h', 0):
            gw, gh = g['tw'], g['th']
            if not (t.w % gw == 0 and t.h % gh == 0 and t.w // gw == t.h // gh):
                out.append(('warn',
                            '%s: เท็กซ์เจอร์ %dx%d ไม่เข้ากับที่โมเดลบอกไว้ %dx%d '
                            '- ลายจะเลื่อน (ต้องเป็นเท่าตัวลงตัว เช่น %dx%d)'
                            % (self.item_id, t.w, t.h, gw, gh, gw * 16, gh * 16)))
        return out

    # ------------------------------------------------------------ ไอเทม

    def _func(self, key, field, default=None):
        return (self.funcs.get(key) or {}).get(field, default)

    def _num(self, key, field, default):
        try:
            return float(self._func(key, field, default))
        except (TypeError, ValueError):
            return float(default)

    def item_json(self):
        comp = {
            'minecraft:icon': self.item_id + '_icon',
            'minecraft:display_name': {'value': self.display_name},
            'minecraft:max_stack_size': 1,
            'minecraft:can_destroy_in_creative': False,
        }

        if self.kind in ('cosmetic', 'player'):
            comp['minecraft:allow_off_hand'] = True
            comp['minecraft:hand_equipped'] = False
            comp['minecraft:wearable'] = {
                'slot': 'slot.armor.head' if self.kind == 'player' else self.slot}
        elif self.kind == 'weapon':
            comp['minecraft:hand_equipped'] = True
            comp['minecraft:damage'] = {'value': int(self._num('damage', 'value', 6))}
            if self.item_3d and self.has_model():
                comp['minecraft:geometry'] = {'value': self.geo_id}
                comp['minecraft:material_instances'] = {
                    '*': {'texture': self.item_id,
                          'render_method': 'alpha_test',
                          'face_dimming': False,
                          'ambient_occlusion': False}}
        else:
            comp['minecraft:hand_equipped'] = True
            if self.kind == 'power':
                comp['minecraft:use_modifiers'] = {'use_duration': 0.1,
                                                   'movement_modifier': 1.0}

        f = self.funcs
        if 'damage' in f and 'minecraft:damage' not in comp:
            comp['minecraft:damage'] = {'value': int(self._num('damage', 'value', 6))}
        if 'durability' in f:
            comp['minecraft:durability'] = {
                'max_durability': int(self._num('durability', 'max', 250))}
            comp['minecraft:repairable'] = {'repair_items': []}
        if 'enchant' in f:
            comp['minecraft:enchantable'] = {
                'slot': self._func('enchant', 'slot', 'sword') or 'sword',
                'value': int(self._num('enchant', 'value', 10))}
        if 'digger' in f:
            comp['minecraft:digger'] = {
                'use_efficiency': True,
                'destroy_speeds': [{
                    'block': {'tags': "q.any_tag('stone','metal','wood','dirt','sand')"},
                    'speed': int(self._num('digger', 'speed', 8))}]}
        if 'food' in f:
            comp['minecraft:food'] = {
                'nutrition': int(self._num('food', 'nutrition', 4)),
                'saturation_modifier': self._num('food', 'saturation', 0.6)}
            comp['minecraft:use_modifiers'] = {'use_duration': 1.6,
                                               'movement_modifier': 0.35}
            comp['minecraft:use_animation'] = 'eat'
        if 'fuel' in f:
            comp['minecraft:fuel'] = {'duration': self._num('fuel', 'duration', 20)}
        if 'cooldown' in f:
            comp['minecraft:cooldown'] = {
                'category': self.item_id,
                'duration': self._num('cooldown', 'duration', 3)}
        if 'glint' in f:
            comp['minecraft:glint'] = True
        if 'stack' in f:
            comp['minecraft:max_stack_size'] = max(
                1, min(64, int(self._num('stack', 'size', 16))))
        if 'offhand' in f:
            comp['minecraft:allow_off_hand'] = True

        return {
            'format_version': ITEM_FORMAT,
            'minecraft:item': {
                'description': {'identifier': self.full_id,
                                'menu_category': {'category': 'equipment'}},
                'components': comp,
            },
        }

    # ------------------------------------------------------------ attachable

    def attachable_json(self, anim_names):
        armor_slot = self.kind == 'cosmetic' and self.slot.startswith('slot.armor.')
        desc = {
            'identifier': self.full_id,
            'materials': {'default': 'entity_alphatest',
                          'enchanted': 'entity_alphatest_glint'},
            'textures': {'default': 'textures/entity/' + self.item_id,
                         'enchanted': 'textures/misc/enchanted_item_glint'},
            'geometry': {'default': self.geo_id},
        }
        if anim_names and self.play_animation:
            keys, animate = {}, []
            for i, n in enumerate(anim_names):
                key = 'anim' if i == 0 else 'anim_%d' % i
                keys[key] = n
                animate.append(key)
            desc['animations'] = keys
            desc['scripts'] = {'animate': animate}
        if armor_slot and self.hide_armor_layer:
            line = HIDE_LAYER.get(self.slot)
            if line:
                desc.setdefault('scripts', {})['parent_setup'] = line
        desc['render_controllers'] = [
            'controller.render.armor' if armor_slot
            else 'controller.render.item_default']
        return {'format_version': '1.10.0',
                'minecraft:attachable': {'description': desc}}

    # ------------------------------------------------------------ เอนทิตี้

    def entity_bp_json(self):
        comp = {
            'minecraft:type_family': {'family': [self.item_id, self.preset]},
            'minecraft:collision_box': {'width': self.box_w, 'height': self.box_h},
            'minecraft:health': {'value': int(self.health), 'max': int(self.health)},
            'minecraft:scale': {'value': self.scale},
            'minecraft:conditional_bandwidth_optimization': {},
            'minecraft:nameable': {},
        }

        if self.preset == 'decor':
            comp['minecraft:physics'] = {'has_collision': False, 'has_gravity': False}
            comp['minecraft:pushable'] = {'is_pushable': False,
                                          'is_pushable_by_piston': False}
            comp['minecraft:knockback_resistance'] = {'value': 1.0}
            comp['minecraft:damage_sensor'] = {
                'triggers': [{'cause': 'all', 'deals_damage': False}]}
            comp['minecraft:fire_immune'] = {}
            comp['minecraft:persistent'] = {}
        else:
            comp['minecraft:physics'] = {}
            comp['minecraft:pushable'] = {'is_pushable': True,
                                          'is_pushable_by_piston': True}
            comp['minecraft:movement'] = {'value': self.speed}
            comp['minecraft:movement.basic'] = {}
            comp['minecraft:navigation.walk'] = {'can_path_over_water': True,
                                                 'avoid_water': True}
            comp['minecraft:jump.static'] = {}
            comp['minecraft:can_climb'] = {}
            comp['minecraft:behavior.float'] = {'priority': 0}
            comp['minecraft:behavior.random_stroll'] = {'priority': 6,
                                                        'speed_multiplier': 1.0}
            comp['minecraft:behavior.look_at_player'] = {
                'priority': 7, 'look_distance': 8.0, 'probability': 0.02}
            comp['minecraft:behavior.random_look_around'] = {'priority': 8}

        if self.preset == 'passive':
            comp['minecraft:behavior.panic'] = {'priority': 1, 'speed_multiplier': 1.5}
            comp['minecraft:behavior.hurt_by_target'] = {'priority': 2}
        elif self.preset == 'hostile':
            comp['minecraft:attack'] = {'damage': int(self.attack)}
            comp['minecraft:behavior.hurt_by_target'] = {'priority': 1}
            comp['minecraft:behavior.melee_attack'] = {'priority': 2,
                                                       'speed_multiplier': 1.2}
            comp['minecraft:behavior.nearest_attackable_target'] = {
                'priority': 3, 'must_see': True, 'reselect_targets': True,
                'entity_types': [{'filters': {'test': 'is_family',
                                              'subject': 'other',
                                              'value': 'player'},
                                  'max_dist': 16}]}

        return {'format_version': ENTITY_FORMAT,
                'minecraft:entity': {
                    'description': {'identifier': self.full_id,
                                    'is_spawnable': bool(self.spawn_egg),
                                    'is_summonable': True,
                                    'is_experimental': False},
                    'components': comp}}

    def entity_rp_json(self, anim_names):
        desc = {
            'identifier': self.full_id,
            'materials': {'default': 'entity_alphatest'},
            'textures': {'default': 'textures/entity/' + self.item_id},
            'geometry': {'default': self.geo_id},
            'render_controllers': ['controller.render.' + self.item_id],
        }
        if anim_names:
            keys, animate = {}, []
            for i, n in enumerate(anim_names):
                key = 'anim' if i == 0 else 'anim_%d' % i
                keys[key] = n
                animate.append(key)
            desc['animations'] = keys
            desc['scripts'] = {'animate': animate}
        if self.spawn_egg:
            desc['spawn_egg'] = {'base_color': '#d98cc4', 'overlay_color': '#4b3a55'}
        return {'format_version': CLIENT_ENTITY_FORMAT,
                'minecraft:client_entity': {'description': desc}}

    def render_controller_json(self):
        return {'format_version': '1.8.0',
                'render_controllers': {
                    'controller.render.' + self.item_id: {
                        'geometry': 'Geometry.default',
                        'materials': [{'*': 'Material.default'}],
                        'textures': ['Texture.default']}}}

    # ------------------------------------------------------------ สคริปต์

    def script_js(self):
        eff = ',\n'.join('    ["%s", %d, %d]' % (n, int(sec), int(lvl))
                         for n, sec, lvl in self.power_effects) \
            or '    ["speed", 10, 1]'
        head = ('/* %s - สร้างโดย Addon Studio แก้ค่าในบล็อกนี้ได้เลย */\n'
                'const ITEM_%s = "%s";\n'
                '// [ชื่อเอฟเฟกต์, กี่วินาที, ระดับ]  ระดับ 1 = เลข I ในเกม\n'
                'const EFFECTS_%s = [\n%s\n];\n'
                'const COOLDOWN_%s = %d;      // วินาที กันกดรัว\n'
                'const SOUND_%s = %s;\n\n'
                % (self.item_id, self.item_id.upper(), self.full_id,
                   self.item_id.upper(), eff,
                   self.item_id.upper(), int(self.power_cooldown),
                   self.item_id.upper(), json.dumps(self.power_sound or '')))
        U = self.item_id.upper()

        if self.power_target == 'enemy':
            return (head +
                    '/* ถือไอเทมนี้ในมือหลัก แล้วตีใคร -> คนนั้นติดเอฟเฟกต์ */\n'
                    'world.afterEvents.entityHurt.subscribe((e) => {\n'
                    '    const attacker = e.damageSource?.damagingEntity;\n'
                    '    const target = e.hurtEntity;\n'
                    '    if (!attacker || !target) return;\n'
                    '    if (attacker.typeId !== "minecraft:player") return;\n'
                    '    const eq = attacker.getComponent("minecraft:equippable");\n'
                    '    if (eq?.getEquipment("Mainhand")?.typeId !== ITEM_%s) return;\n'
                    '    for (const [name, sec, lvl] of EFFECTS_%s) {\n'
                    '        try {\n'
                    '            target.addEffect(name, sec * 20, { amplifier: lvl - 1 });\n'
                    '        } catch (err) {\n'
                    '            console.warn(`[%s] ใส่เอฟเฟกต์ ${name} ไม่ได้: ${err}`);\n'
                    '        }\n'
                    '    }\n'
                    '    if (SOUND_%s) {\n'
                    '        try { target.dimension.playSound(SOUND_%s, target.location); }\n'
                    '        catch {}\n'
                    '    }\n'
                    '});\n' % (U, U, self.item_id, U, U))

        return (head +
                'const ready_%s = new Map();   // playerId -> เวลาที่ใช้ได้อีกครั้ง\n\n'
                '/* กดใช้ไอเทม -> ติดเอฟเฟกต์ที่ตัวเอง */\n'
                'world.beforeEvents.itemUse.subscribe((e) => {\n'
                '    if (e.itemStack?.typeId !== ITEM_%s) return;\n'
                '    const player = e.source;\n'
                '    const now = system.currentTick;\n'
                '    const until = ready_%s.get(player.id) ?? 0;\n'
                '    if (now < until) {\n'
                '        const left = Math.ceil((until - now) / 20);\n'
                '        system.run(() => player.onScreenDisplay.setActionBar(\n'
                '            `§7รออีก §f${left} §7วินาที`));\n'
                '        return;\n'
                '    }\n'
                '    ready_%s.set(player.id, now + COOLDOWN_%s * 20);\n'
                '    system.run(() => {\n'
                '        for (const [name, sec, lvl] of EFFECTS_%s) {\n'
                '            try {\n'
                '                player.addEffect(name, sec * 20, { amplifier: lvl - 1 });\n'
                '            } catch (err) {\n'
                '                console.warn(`[%s] ใส่เอฟเฟกต์ ${name} ไม่ได้: ${err}`);\n'
                '            }\n'
                '        }\n'
                '        if (SOUND_%s) {\n'
                '            try { player.dimension.playSound(SOUND_%s, player.location); }\n'
                '            catch {}\n'
                '        }\n'
                '    });\n'
                '});\n\n'
                'world.afterEvents.playerLeave.subscribe(\n'
                '    (e) => ready_%s.delete(e.playerId));\n'
                % (U, U, U, U, U, U, self.item_id, U, U, U))


# ================================================================ โปรเจกต์

class Project(object):
    def __init__(self, assets, notes=None):
        self.assets = list(assets)
        self.notes = list(notes or [])
        self.namespace = 'mb'
        self.name = 'Addon'
        self.entries = []
        self.auto_build()

    def all(self, role):
        return [a for a in self.assets if a.role == role]

    def first(self, role):
        got = self.all(role)
        return got[0] if got else None

    # ------------------------------------------------------------ จัดชิ้นงาน

    def auto_build(self):
        """อ่านไฟล์ที่มี แล้วจัดเป็นชิ้นงานให้เอง พร้อมจับคู่ของที่ต้องคู่กัน"""
        models = self.all('geo') + self.all('bbmodel')
        textures = self.all('texture')
        icons = self.all('icon')
        anims = self.all('animation')

        base = (models or textures or icons or self.assets or [None])[0]
        base = base.base if base is not None else 'addon'

        self.entries = []
        if not models:
            e = Entry(self, 'item', 'held', slug(base))
            e.texture = textures[0] if textures else None
            e.icon = icons[0] if icons else None
            self.entries.append(e)
        else:
            for m in models:
                ident = (m.geo['identifier'] if m.role == 'geo'
                         else 'geometry.' + slug(m.info['name']))
                iid = slug(ident.replace('geometry.', '')) or slug(m.base)
                e = Entry(self, 'item', 'held', iid, geo=m)
                e.kind, e.slot = self._guess_kind(m)
                e.display_name = title_of(e.item_id)
                self.entries.append(e)
            self._link_textures(textures, icons)
            self._link_anims(anims)

        self.name = title_of(self.entries[0].item_id) if self.entries \
            else title_of(slug(base))

    def _guess_kind(self, m):
        names = set(m.geo['bone_names']) if m.role == 'geo' else set()
        targets = m.targets if m.role == 'geo' else []
        if names.issuperset(PLAYER_BONES):
            return 'player', 'slot.armor.head'
        s = guess_slot(targets)
        if s:
            return 'cosmetic', s
        if any(w in (m.base or '').lower() for w in WEAPON_WORDS):
            return 'weapon', 'slot.armor.head'
        return 'held', 'slot.armor.head'

    def _link_textures(self, textures, icons):
        """จับคู่เท็กซ์เจอร์กับโมเดล - ดูขนาดที่โมเดลประกาศไว้ก่อน แล้วค่อยดูชื่อ"""
        used = set()
        for e in self.entries:
            g = e.geo.geo if (e.geo is not None and e.geo.role == 'geo') else None
            best, score = None, -1
            for t in textures:
                if id(t) in used and len(textures) >= len(self.entries):
                    continue
                s = _name_score(e.item_id, t.base)
                if g and g['tw'] and g['th'] and t.w and t.h:
                    if t.w % g['tw'] == 0 and t.h % g['th'] == 0 \
                            and t.w // g['tw'] == t.h // g['th']:
                        s += 3
                if s > score:
                    best, score = t, s
            if best is not None:
                e.texture = best
                used.add(id(best))

        used = set()
        for e in self.entries:
            best, score = None, -1
            for ic in icons:
                if id(ic) in used and len(icons) >= len(self.entries):
                    continue
                s = _name_score(e.item_id, ic.base)
                if s > score:
                    best, score = ic, s
            if best is not None:
                e.icon = best
                used.add(id(best))

    def _link_anims(self, anims):
        """จับคู่อนิเมชั่นกับโมเดล - ดูว่ามันสั่ง bone ชื่อไหน โมเดลไหนมี bone นั้น

        นี่คือจุดที่ทำเองแล้วพลาดบ่อย - เอาอนิเมชั่นของโมเดล A ไปให้โมเดล B
        แล้วมันไม่ขยับ เพราะชื่อ bone ไม่ตรงกันสักอัน
        """
        for a in anims:
            best, score = None, 0
            for e in self.entries:
                names = e.bone_names
                if not names or not a.bones:
                    continue
                hit = len(names & set(a.bones))
                if hit > score:
                    best, score = e, hit
            if best is None and self.entries:
                best = self.entries[0]
                self.notes.append(
                    ('warn', '%s สั่ง bone ที่ไม่มีในโมเดลไหนเลย (%s) '
                             '- ใส่ให้ %s ไว้ก่อน แต่มันจะไม่ขยับ'
                     % (os.path.basename(a.path),
                        ', '.join(sorted(a.bones)[:3]) or '-', best.item_id)))
            if best is not None:
                best.anims.append(a)

    def add_entry(self, etype='item'):
        n = len(self.entries) + 1
        e = Entry(self, etype, 'held', '%s_%d' % ('entity' if etype == 'entity'
                                                  else 'item', n))
        self.entries.append(e)
        return e

    def remove_entry(self, e):
        if e in self.entries and len(self.entries) > 1:
            self.entries.remove(e)
            return True
        return False

    # ------------------------------------------------------------ ตรวจ

    def problems(self):
        out = []
        if not re.match(r'^[a-z][a-z0-9_]*$', slug(self.namespace)):
            out.append(('error', 'namespace ใช้ได้แค่ a-z 0-9 _'))
        if not self.entries:
            out.append(('error', 'ยังไม่มีชิ้นงานเลย'))
        seen = set()
        for e in self.entries:
            if e.item_id in seen:
                out.append(('error', 'ชื่อ id ซ้ำกัน: %s' % e.item_id))
            seen.add(e.item_id)
            out.extend(e.problems())
        return out

    def uses_script(self):
        return any(e.uses_script() for e in self.entries)

    # ------------------------------------------------------------ แผนไฟล์

    def plan(self):
        out = ['BP/manifest.json', 'BP/pack_icon.png',
               'RP/manifest.json', 'RP/pack_icon.png']
        if any(e.etype == 'item' for e in self.entries):
            out.append('RP/textures/item_texture.json')
        if self.uses_script():
            out.append('BP/scripts/main.js')
        for e in self.entries:
            if e.etype == 'item':
                out.append('BP/items/%s.json' % e.item_id)
                out.append('RP/textures/items/%s_icon.png' % e.item_id)
            else:
                out.append('BP/entities/%s.json' % e.item_id)
                out.append('RP/entity/%s.entity.json' % e.item_id)
                out.append('RP/render_controllers/%s.rc.json' % e.item_id)
            if e.has_model():
                out.append('RP/models/entity/%s.geo.json' % e.item_id)
                out.append('RP/textures/entity/%s.png' % e.item_id)
            if e.wants_attachable():
                out.append('RP/attachables/%s.json' % e.item_id)
            if e.kind == 'weapon' and e.item_3d and e.has_model():
                out.append('RP/textures/items/%s.png' % e.item_id)
            if e.anims or (e.geo is not None and e.geo.role == 'bbmodel'
                           and e.geo.info['animations']):
                out.append('RP/animations/%s.animation.json' % e.item_id)
            if e.kind == 'player':
                out += ['BP/entities/player.json', 'RP/entity/player.entity.json',
                        'RP/render_controllers/  (ตัวสลับร่าง)',
                        'RP/animation_controllers/  (ท่าทาง)',
                        'RP/animations/  (ท่าเดิน ท่าวิ่ง ท่าตี ครบชุด)']
        for a in self.all('particle'):
            out.append('RP/particles/%s' % os.path.basename(a.path))
        if self.all('sound'):
            out.append('RP/sounds/sound_definitions.json')
            for a in self.all('sound'):
                out.append('RP/sounds/custom/%s' % os.path.basename(a.path))
        return out

    # ------------------------------------------------------------ เขียนจริง

    def write(self, out_dir, log=None):
        say = log or (lambda s: None)
        root = os.path.join(out_dir, self.name)
        bp, rp = os.path.join(root, 'BP'), os.path.join(root, 'RP')
        if os.path.isdir(root):
            shutil.rmtree(root)

        key = '%s:%s' % (slug(self.namespace), slug(self.name))
        script = self.uses_script()
        rp_uuid = MF.header_uuid(key, 'RP')
        bp_uuid = MF.header_uuid(key, 'BP')
        _write_json(os.path.join(bp, 'manifest.json'),
                    MF.build(self.name, 'BP', key, script=script,
                             depends_on=rp_uuid))
        _write_json(os.path.join(rp, 'manifest.json'),
                    MF.build(self.name, 'RP', key, depends_on=bp_uuid))

        tex_data = {}
        first_icon = None
        for e in self.entries:
            self._write_entry(e, bp, rp, tex_data, say)
            p = os.path.join(rp, 'textures', 'items', e.item_id + '_icon.png')
            if first_icon is None and os.path.exists(p):
                first_icon = p

        if tex_data:
            _write_json(os.path.join(rp, 'textures', 'item_texture.json'),
                        {'resource_pack_name': self.name,
                         'texture_name': 'atlas.items',
                         'texture_data': tex_data})

        if script:
            body = ['import { world, system } from "@minecraft/server";\n']
            body += [e.script_js() for e in self.entries if e.uses_script()]
            _write_text(os.path.join(bp, 'scripts', 'main.js'),
                        ('\n/* ' + '-' * 62 + ' */\n\n').join(body))

        for a in self.all('particle'):
            _copy(a.path, os.path.join(rp, 'particles', os.path.basename(a.path)))
        sounds = self.all('sound')
        if sounds:
            defs = {}
            for a in sounds:
                _copy(a.path, os.path.join(rp, 'sounds', 'custom',
                                           os.path.basename(a.path)))
                defs['%s.%s' % (slug(self.name), slug(a.base))] = {
                    'category': 'player',
                    'sounds': ['sounds/custom/' + a.base]}
            _write_json(os.path.join(rp, 'sounds', 'sound_definitions.json'),
                        {'format_version': '1.14.0', 'sound_definitions': defs})
            say('ทำตารางเสียงให้ %d เสียง - เรียกด้วยชื่อ %s.<ชื่อไฟล์>'
                % (len(defs), slug(self.name)))

        if first_icon is None:
            first_icon = os.path.join(rp, 'pack_icon.png')
            _blank_png(first_icon)
        for p in (os.path.join(bp, 'pack_icon.png'),
                  os.path.join(rp, 'pack_icon.png')):
            _copy(first_icon, p)

        _write_text(os.path.join(root, 'อ่านก่อน.txt'), self._readme())

        target = os.path.join(out_dir, self.name + '.mcaddon')
        if os.path.exists(target):
            os.remove(target)
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
            for dp, dn, fn in os.walk(root):
                for f in sorted(fn):
                    full = os.path.join(dp, f)
                    z.write(full, os.path.relpath(full, root).replace(BS, '/'))
        say('บีบเป็น %s' % os.path.basename(target))
        return target

    # ------------------------------------------------------------ ชิ้นเดียว

    def _write_entry(self, e, bp, rp, tex_data, say):
        anim_names = []

        if e.has_model():
            geo_dst = os.path.join(rp, 'models', 'entity', e.item_id + '.geo.json')
            if e.geo.role == 'geo':
                if e.kind == 'player':
                    # เทมเพลตสลับร่างอ้าง geometry.<id> ตายตัว เลยเปลี่ยน
                    # identifier ในสำเนาให้ตรง (ไฟล์ต้นฉบับไม่ถูกแตะ)
                    d = try_load(e.geo.path)
                    try:
                        for g in d['minecraft:geometry']:
                            if g['description']['identifier'] == \
                                    e.geo.geo['identifier']:
                                g['description']['identifier'] = \
                                    'geometry.' + e.item_id
                        _write_json(geo_dst, d)
                    except Exception:
                        _copy(e.geo.path, geo_dst)
                else:
                    _copy(e.geo.path, geo_dst)
            else:
                _write_json(geo_dst, bbmodel.geometry(e.geo.info['doc'], e.geo_id))
                bits = []
                if e.geo.info['cubes']:
                    bits.append('%d กล่อง' % e.geo.info['cubes'])
                if e.geo.info['meshes']:
                    bits.append('%d ผิวโค้ง' % e.geo.info['meshes'])
                say('%s: แปลงโมเดลจาก .bbmodel (%s)' % (e.item_id, ', '.join(bits)))

        # ---- เท็กซ์เจอร์
        tex = e.texture
        if tex is None and e.geo is not None and e.geo.role == 'bbmodel':
            embedded = bbmodel.textures(e.geo.info['doc'])
            if embedded:
                dst = os.path.join(rp, 'textures', 'entity', e.item_id + '.png')
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst, 'wb') as f:
                    f.write(embedded[0][1])
                say('%s: แกะเท็กซ์เจอร์ออกจาก .bbmodel' % e.item_id)
                tex = Asset(dst, 'texture', '', w=0, h=0)
        if tex is None and e.icon is not None:
            # ไม่มีลายโมเดลแต่มีไอคอน - เอาไอคอนมาใช้เป็นลายไปก่อน
            # (แอดออน Frostbite ในคลังก็ทำแบบนี้)
            tex = e.icon
        if e.has_model():
            dst = os.path.join(rp, 'textures', 'entity', e.item_id + '.png')
            if tex is not None:
                _copy(tex.path, dst)
            else:
                # ไม่มีลายเลยก็ต้องเขียนไฟล์เปล่าไว้ ไม่งั้น attachable
                # จะชี้ไปหาไฟล์ที่ไม่มีอยู่ แล้วเกมขึ้น content error
                _blank_png(dst, 16)
                say('%s: ไม่มีเท็กซ์เจอร์เลย - ใส่ไฟล์สีม่วงไว้ให้ก่อน' % e.item_id)

        # ---- อนิเมชั่น
        merged = {}
        for a in e.anims:
            d = try_load(a.path) or {}
            merged.update(d.get('animations') or {})
        if not merged and e.geo is not None and e.geo.role == 'bbmodel':
            data = bbmodel.animations(e.geo.info['doc'], e.item_id)
            if data:
                merged.update(data['animations'])
                say('%s: แปลงอนิเมชั่นจาก .bbmodel %d ท่า'
                    % (e.item_id, len(data['animations'])))
        if merged:
            _write_json(os.path.join(rp, 'animations',
                                     e.item_id + '.animation.json'),
                        {'format_version': '1.8.0', 'animations': merged})
            anim_names = sorted(merged)
            bones = e.bone_names
            touched = set()
            for a in merged.values():
                touched.update((a.get('bones') or {}).keys())
            if bones and touched and not (bones & touched):
                say('%s: เตือน - อนิเมชั่นสั่ง bone %s แต่โมเดลไม่มีเลย มันจะไม่ขยับ'
                    % (e.item_id, ', '.join(sorted(touched)[:3])))

        # ---- ไอเทม / เอนทิตี้
        if e.etype == 'item':
            _write_json(os.path.join(bp, 'items', e.item_id + '.json'),
                        e.item_json())
            icon_dst = os.path.join(rp, 'textures', 'items',
                                    e.item_id + '_icon.png')
            if e.icon is not None:
                _copy(e.icon.path, icon_dst)
            elif tex is not None:
                if not _make_icon(tex.path, icon_dst):
                    _copy(tex.path, icon_dst)
                say('%s: ไม่ได้ใส่ไอคอนมา - ตัดจากเท็กซ์เจอร์ให้' % e.item_id)
            else:
                _blank_png(icon_dst)
            tex_data[e.item_id + '_icon'] = {
                'textures': 'textures/items/%s_icon' % e.item_id}
            if e.kind == 'weapon' and e.item_3d and tex is not None:
                _copy(tex.path, os.path.join(rp, 'textures', 'items',
                                             e.item_id + '.png'))
                tex_data[e.item_id] = {'textures': 'textures/items/%s' % e.item_id}
            if e.wants_attachable():
                _write_json(os.path.join(rp, 'attachables', e.item_id + '.json'),
                            e.attachable_json(anim_names))
            if e.kind == 'player':
                say('%s: วางระบบสลับร่างให้ %d ไฟล์'
                    % (e.item_id, _install_morph(e, bp, rp)))
        else:
            _write_json(os.path.join(bp, 'entities', e.item_id + '.json'),
                        e.entity_bp_json())
            _write_json(os.path.join(rp, 'entity', e.item_id + '.entity.json'),
                        e.entity_rp_json(anim_names))
            _write_json(os.path.join(rp, 'render_controllers',
                                     e.item_id + '.rc.json'),
                        e.render_controller_json())

    # ------------------------------------------------------------ readme

    def _readme(self):
        lines = [self.name, '=' * 52, 'ปั้นโดย Addon Studio', '']
        for e in self.entries:
            if e.etype == 'item':
                lines.append('ไอเทม   %s   (%s)'
                             % (e.full_id, KIND_LABEL.get(e.kind, e.kind)))
                if e.kind in ('cosmetic', 'player'):
                    lines.append('        ใส่ที่ %s'
                                 % SLOT_LABEL.get(e.slot, e.slot))
                on = [FUNC_LABEL[k] for k in e.funcs if k in FUNC_LABEL]
                if on:
                    lines.append('        ฟังก์ชัน: ' + ', '.join(on))
                lines.append('        /give @s %s' % e.full_id)
            else:
                lines.append('เอนทิตี้ %s   (%s)'
                             % (e.full_id, ENTITY_PRESET_LABEL.get(e.preset, '')))
                lines.append('        /summon %s' % e.full_id)
            lines.append('')
        lines += ['เอาเข้าเกม',
                  '  ดับเบิลคลิกไฟล์ .mcaddon ที่อยู่ข้าง ๆ โฟลเดอร์นี้',
                  '  แล้วเปิดทั้ง BP และ RP ในหน้าตั้งค่าโลก',
                  '',
                  'แก้อะไรได้บ้าง',
                  '  BP/items/                ค่าไอเทม',
                  '  BP/entities/             พฤติกรรมเอนทิตี้',
                  '  RP/attachables/          วิธีวาดโมเดลบนตัวผู้เล่น',
                  '  RP/entity/               วิธีวาดเอนทิตี้',
                  '  RP/models/ RP/textures/  โมเดลกับลาย',
                  '  RP/animations/           ท่าทาง']
        return '\n'.join(lines) + '\n'


def _install_morph(entry, bp, rp):
    """ก๊อประบบสลับร่างจากเทมเพลต แล้วเปลี่ยนชื่อให้เป็นของแอดออนนี้

    เทมเพลตมาจากแอดออน _t0xbun ในคลัง - ไม่ใช้สคริปต์เลย
    ใส่หมวก -> environment_sensor เปลี่ยน variant -> render controller สลับโมเดล
    """
    ns = slug(entry.p.namespace)
    subs = [('pink_custom_skin', entry.item_id),
            ('pink_skin', entry.item_id + '_skin'),
            ('mb:', ns + ':')]
    n = 0
    for sub in ('BP', 'RP'):
        src_root = os.path.join(TEMPLATE_DIR, sub)
        dst_root = bp if sub == 'BP' else rp
        if not os.path.isdir(src_root):
            continue
        for dp, dn, fn in os.walk(src_root):
            for f in fn:
                if not f.lower().endswith('.json'):
                    continue
                src = os.path.join(dp, f)
                rel = os.path.relpath(src, src_root)
                name = f
                for a, b in subs:
                    name = name.replace(a, b)
                dst = os.path.join(dst_root, os.path.dirname(rel), name)
                text = io.open(src, encoding='utf-8-sig', errors='replace').read()
                for a, b in subs:
                    text = text.replace(a, b)
                _write_text(dst, text)
                n += 1
    return n


# ================================================================ CLI

def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    if len(sys.argv) < 3:
        print('ใช้: python forge.py <โฟลเดอร์ผลลัพธ์> <ไฟล์/โฟลเดอร์...>')
        return
    out = sys.argv[1]
    pr = inspect(sys.argv[2:])
    print('ไฟล์ที่อ่านได้:')
    for a in pr.assets:
        print('  [%-9s] %-32s %s'
              % (a.role, os.path.basename(a.path)[:32], a.label))
    for lvl, m in pr.notes:
        print('  (%s) %s' % (lvl, m))
    print('\nชิ้นงาน %d ชิ้น:' % len(pr.entries))
    for e in pr.entries:
        print('  %-7s %-22s %-9s โมเดล=%-22s ลาย=%-20s ท่า=%d'
              % (e.etype, e.item_id, e.kind,
                 os.path.basename(e.geo.path)[:22] if e.geo else '-',
                 os.path.basename(e.texture.path)[:20] if e.texture else '-',
                 len(e.anims)))
    for lvl, m in pr.problems():
        print('  [%s] %s' % (lvl, m))
    print('\nจะสร้าง:')
    for f in pr.plan():
        print('  ' + f)
    print('\n=>', pr.write(out, log=lambda s: print('  ' + s)))


if __name__ == '__main__':
    main()
