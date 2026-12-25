# -*- coding: utf-8 -*-
"""
ตรวจแพ็ก Epic Fight 4 ก่อนเข้าเกม — รันทุกครั้งหลังแก้ไฟล์

    python tools/check.py

ตรวจอะไรบ้าง
  1. ทุกไฟล์ JSON อ่านขึ้นไหม (รองรับคอมเมนต์ // แบบที่ Bedrock ยอมให้ใส่)
  2. animation / animation controller ที่ถูกอ้าง มีตัวจริงไหม
  3. geometry ที่ถูกอ้าง มีตัวจริงไหม
  4. texture ที่ถูกอ้าง มีไฟล์ .png จริงไหม
  5. particle ที่สคริปต์เรียก (mb:* / shadow:*) มีไฟล์ไหม
  6. เลข variant ฝั่ง BP (component group) กับฝั่ง RP (state) ตรงกันไหม
  7. ชื่อ tag ที่ animation controller ติด กับที่สคริปต์รอรับ ตรงกันไหม
"""
import json, io, os, re, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, 'Epic Fight')
RP = os.path.join(PACK, 'RP')
BP = os.path.join(PACK, 'BP')

problems = []
def bad(msg): problems.append(msg)


def strip(s):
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
            j = s.find('*/', i + 2); i = n if j < 0 else j + 2; continue
        out.append(c); i += 1
    return ''.join(out)


def load(path):
    try:
        return json.loads(strip(io.open(path, encoding='utf-8-sig').read()))
    except Exception as e:
        bad('อ่าน JSON ไม่ได้: %s -> %s' % (os.path.relpath(path, ROOT), e))
        return None


def files(base, *parts):
    return sorted(glob.glob(os.path.join(base, *parts), recursive=True))


# ---------- เก็บของที่ "มีจริง" ----------
anims, controllers, geos, particles = set(), set(), set(), set()

for f in files(RP, 'animations', '**', '*.json'):
    d = load(f)
    if d:
        anims.update((d.get('animations') or {}).keys())
for f in files(RP, 'animation_controllers', '**', '*.json'):
    d = load(f)
    if d:
        controllers.update((d.get('animation_controllers') or {}).keys())
for f in files(BP, 'animation_controllers', '**', '*.json'):
    d = load(f)
    if d:
        controllers.update((d.get('animation_controllers') or {}).keys())
for f in files(RP, 'models', '**', '*.json'):
    d = load(f)
    if d:
        for g in d.get('minecraft:geometry', []):
            geos.add(g['description']['identifier'])
for f in files(RP, 'particles', '**', '*.json'):
    d = load(f)
    if d:
        particles.add(d['particle_effect']['description']['identifier'])

rc = set()
for f in files(RP, 'render_controllers', '**', '*.json'):
    d = load(f)
    if d:
        rc.update((d.get('render_controllers') or {}).keys())


def tex_ok(rel):
    for ext in ('.png', '.tga', '.jpg'):
        if os.path.exists(os.path.join(RP, rel.replace('/', os.sep) + ext)):
            return True
    # เท็กซ์เจอร์ของเกมเอง (เช่น enchanted_item_glint) ไม่ได้อยู่ในแพ็กเรา ถือว่าผ่าน
    return rel.startswith('textures/misc/') or rel.startswith('textures/items/')


# ---------- ตัวผู้เล่นฝั่ง RP: alias ที่อ้างต้องมีตัวจริง ----------
pe = load(os.path.join(RP, 'entity', 'player.entity.json'))
if pe:
    pdesc = pe['minecraft:client_entity']['description']
    #  เช็กเฉพาะของเรา (mb.*) — ที่เหลือเป็นคลิปของเกมเองซึ่งอยู่ในแพ็กของเกม ไม่ได้อยู่ในแพ็กนี้
    for key, ident in (pdesc.get('animations') or {}).items():
        if not ident.startswith('animation.mb.') and 'mb_player_skill' not in ident:
            continue
        pool = controllers if ident.startswith('controller.') else anims
        if ident not in pool:
            bad('RP/entity/player.entity.json: ไม่มี %s (alias %s)' % (ident, key))
    if 'mb.skill_ctrl' not in (pdesc.get('scripts') or {}).get('animate', []):
        bad('RP/entity/player.entity.json: ไม่ได้เรียก mb.skill_ctrl ใน scripts.animate '
            '(ท่าสกิลจะไม่เล่น — รัน tools/build_player_entity.py)')

# ---------- attachable ----------
for f in files(RP, 'attachables', '**', '*.json'):
    d = load(f)
    if not d:
        continue
    desc = d['minecraft:attachable']['description']
    name = os.path.relpath(f, ROOT)
    for key, ident in (desc.get('geometry') or {}).items():
        if ident not in geos:
            bad('%s: ไม่มี geometry %s' % (name, ident))
    for key, rel in (desc.get('textures') or {}).items():
        if not tex_ok(rel):
            bad('%s: ไม่มีไฟล์เท็กซ์เจอร์ %s' % (name, rel))
    for key, ident in (desc.get('animations') or {}).items():
        pool = controllers if ident.startswith('controller.') else anims
        if ident not in pool:
            bad('%s: ไม่มี %s (alias %s)' % (name, ident, key))
    for c in desc.get('render_controllers') or []:
        cid = list(c.keys())[0] if isinstance(c, dict) else c
        if cid not in rc:
            bad('%s: ไม่มี render controller %s' % (name, cid))

# ---------- ระบบอนิเมชั่นสกิล (กลับมาแล้ว 16 ก.ย.) ----------
#  ไฟล์ที่ต้องมีครบ ไม่งั้นท่าสกิลไม่เล่น
for rel in ('entity/player.entity.json',
            'animation_controllers/mb_player_skill.ac.json',
            'animations/mb_skill_player.animation.json',
            'animations/mb_skill_weapon.animation.json'):
    if not os.path.exists(os.path.join(RP, rel)):
        bad('ขาด RP/%s (รัน tools/build_player_entity.py + node tools/build_skill_clips.js)' % rel)

bp_player = load(os.path.join(BP, 'entities', 'player.json'))
if bp_player:
    ent = bp_player['minecraft:entity']
    have = [k for k in ent.get('component_groups', {}) if k.startswith('mb:skill_')]
    if len(have) != 10:
        bad('BP/entities/player.json: ต้องมี component group mb:skill_0..9 ครบ 10 อัน '
            '(มี %d — รัน tools/build_player_bp.py)' % len(have))
    if 'mb_input' not in (ent['description'].get('scripts') or {}).get('animate', []):
        bad('BP/entities/player.json: ไม่มี mb_input ใน scripts.animate (ปุ่มสกิลจะไม่ทำงาน)')

#  คลิปสกิล 9 ตัว: ต้องมีอยู่ และเตือนถ้ายังไม่ได้คีย์อะไรเลย
skill_src = load(os.path.join(RP, 'animations', 'mb_skill_player.animation.json'))
if skill_src:
    todo = []
    for w in ('axe', 'dagger', 'katana'):
        for n in (1, 2, 3):
            key = 'animation.mb.%s_skill_%d' % (w, n)
            clip = (skill_src.get('animations') or {}).get(key)
            if clip is None:
                bad('ขาดคลิป %s (รัน node tools/build_skill_clips.js)' % key)
            elif list((clip.get('bones') or {}).keys()) == ['__mb_none']:
                todo.append('%s-skill-%d' % (w, n))
    if todo:
        print('ยังไม่ได้คีย์ท่า %d คลิป: %s' % (len(todo), ', '.join(todo)))

# ---------- attachable: identifier ต้องตรงกับ id ของไอเทม ----------
#  ถ้าไม่ตรง เกมจะไม่เอา attachable ไปใช้เลย = "โมเดลไม่ขึ้น" แบบเงียบ ๆ ไม่มี error ใน log
#  (15 ก.ย. mb_katana.json เขียน mb:katana แต่ไอเทมชื่อ mb:onimaru_kunitsuna)
item_ids = set()
for f in files(BP, 'items', '**', '*.json'):
    d = load(f)
    if d:
        item_ids.add(d['minecraft:item']['description']['identifier'])
for f in files(RP, 'attachables', '**', '*.json'):
    d = load(f)
    if not d:
        continue
    ident = d['minecraft:attachable']['description']['identifier']
    if ident not in item_ids:
        bad('%s: identifier %s ไม่ตรงกับไอเทมไหนเลย (มี %s) -> โมเดลไม่ขึ้น'
            % (os.path.relpath(f, ROOT), ident, ', '.join(sorted(item_ids))))

# ---------- attachable: ท่าถือแบบ SYLVANIS AXE ----------
#  ทุกอาวุธต้องมี 4 คลิปของผู้ใช้ (มุมมอง 1/3 x มือหลัก/มือซ้าย) + off_hide ของเรา
NEED = {'f_main', 't_main', 'f_off', 't_off', 'off_hide'}
for f in files(RP, 'attachables', '**', '*.json'):
    d = load(f)
    if not d:
        continue
    desc = d['minecraft:attachable']['description']
    name = os.path.relpath(f, ROOT)
    have = set((desc.get('animations') or {}).keys())
    for k in sorted(NEED - have):
        bad('%s: ไม่มี alias %s (ต้องมีครบ %s)' % (name, k, '/'.join(sorted(NEED))))
    if (desc.get('scripts') or {}).get('animate') is None:
        bad('%s: ไม่มี scripts.animate' % name)
    for a in (desc.get('scripts') or {}).get('animate', []):
        key = list(a.keys())[0] if isinstance(a, dict) else a
        if key not in have:
            bad('%s: animate อ้าง %s ที่ไม่ได้ประกาศใน animations' % (name, key))

# ---------- geometry: binding อยู่ที่ "กระดูกราก" เท่านั้น ----------
#  ไฟล์ของเกมทุกไฟล์ (crossbow/spear/shield/trident/spyglass) และ SYLVANIS AXE
#  ใส่ binding เฉพาะ bone ราก ไม่มีอันไหนใส่ที่ลูก -> ใส่ที่ลูก = พฤติกรรมไม่แน่นอน
#  ชื่อกระดูกต้องพิมพ์เล็กล้วน — 'rightArm' เกมหาไม่เจอ ทิ้งเงียบ ๆ โมเดลจะไม่ขยับตามแขน
#  (ยืนยันจาก [RPG]Elemental Weapon/.../armor/*.geo.json ที่ใช้ 'rightarm' 'leftarm' 'leftleg')
OK_BIND = ("'body'", "'rightarm'", "'leftarm'", "'head'", 'q.item_slot_to_bone_name(c.item_slot)')
for f in files(RP, 'models', 'entity', '**', '*.geo.json'):
    d = load(f)
    if not d:
        continue
    name = os.path.relpath(f, ROOT)
    for geo in d.get('minecraft:geometry', []):
        for b in geo.get('bones', []):
            if b.get('parent'):
                if 'binding' in b:
                    bad('%s: bone %s เป็นลูกของ %s แต่มี binding (รัน tools/build_weapon_models.py)'
                        % (name, b['name'], b['parent']))
                continue
            if b.get('binding') not in OK_BIND:
                bad('%s: bone ราก %s binding = %r ต้องเป็นหนึ่งใน %s (รัน tools/build_weapon_models.py)'
                    % (name, b['name'], b.get('binding'), ' / '.join(OK_BIND)))

# ---------- tag ปุ่ม <-> สคริปต์ ----------
ac = load(os.path.join(BP, 'animation_controllers', 'mb_input.ac.json'))
tags_ac = set()
if ac:
    raw = io.open(os.path.join(BP, 'animation_controllers', 'mb_input.ac.json'), encoding='utf-8').read()
    tags_ac = set(re.findall(r'tag @s add (mbc_\w+)', raw))

#  สกิลปกติรอรับ tag ชื่อเดียวกับ id  ส่วนสกิลคอมโบรอรับ tag ย่อยที่ประกาศไว้ใน combo: [...]
#  สกิลปกติรอรับ tag ชื่อเดียวกับ id
#  สกิลคอมโบ (ขวานสกิล 1) รอรับ tag ย่อยที่ประกาศไว้ใน combo: [...] แทน
src_all = ''.join(io.open(f, encoding='utf-8').read() for f in files(BP, 'scripts', '*.js'))
tags_js, combo_parts, combo_of = set(), set(), {}
for m in re.finditer(r'defineSkill\("(\w+)"(.*?)\n\}\);', src_all, re.S):
    sid, body = m.group(1), m.group(2)
    tags_js.add('mbc_' + sid)
    c = re.search(r'combo:\s*\[([^\]]*)\]', body)
    if not c:
        continue
    parts = re.findall(r'"(\w+)"', c.group(1))
    if len(parts) < 2:
        bad('สกิล %s ประกาศ combo แต่มีปุ่มเดียว' % sid)
    combo_of[sid] = parts
    combo_parts.update('mbc_' + x for x in parts)

for t in tags_ac - tags_js - combo_parts:
    bad('ตัวคุมปุ่มติด tag %s แต่ไม่มีสกิลไหนรอรับ' % t)
for t in sorted(tags_js - tags_ac):
    sid = t[4:]
    if sid in combo_of:
        # สกิลคอมโบไม่มีปุ่มชื่อตรง ๆ เป็นเรื่องปกติ แต่ปุ่มย่อยต้องครบ
        for x in combo_of[sid]:
            if 'mbc_' + x not in tags_ac:
                bad('สกิล %s ต้องการปุ่ม mbc_%s แต่ตัวคุมปุ่มไม่ได้ติดให้' % (t, x))
        continue
    bad('สกิล %s ไม่มีปุ่มไหนเรียก (ยังเรียกมือด้วย /tag @s add %s ได้)' % (t, t))

# ---------- particle ที่สคริปต์เรียก ----------
used = set()
for f in files(BP, 'scripts', '*.js'):
    src = io.open(f, encoding='utf-8').read()
    used.update(re.findall(r'(?<![A-Za-z_])fx\([^,]+,\s*"([^"]+)"', src))
for p in sorted(used):
    if p.startswith('minecraft:'):
        continue
    if p not in particles:
        bad('สคริปต์เรียก particle %s แต่ไม่มีไฟล์ในแพ็ก' % p)

# ---------- item icon ----------
it = load(os.path.join(RP, 'textures', 'item_texture.json'))
icons = set((it or {}).get('texture_data', {}).keys())
for f in files(BP, 'items', '*.json'):
    d = load(f)
    if not d:
        continue
    ic = d['minecraft:item']['components'].get('minecraft:icon')
    if isinstance(ic, dict):
        ic = ic.get('texture')
    if ic and ic not in icons:
        bad('%s: ไอคอน %s ไม่มีใน item_texture.json' % (os.path.basename(f), ic))

# ---------- particle: เช็กของที่เคยทำให้ "particle บางตัวไม่ขึ้น" ----------
import struct

def png_size(path):
    with open(path, 'rb') as fh:
        head = fh.read(24)
    return struct.unpack('>II', head[16:24])

BUILTIN_PVARS = {
    'particle_age', 'particle_lifetime', 'particle_random_1', 'particle_random_2',
    'particle_random_3', 'particle_random_4', 'emitter_age', 'emitter_lifetime',
    'emitter_random_1', 'emitter_random_2', 'emitter_random_3', 'emitter_random_4',
}

# ตัวแปรที่สคริปต์ส่งเข้ามาตอน spawnParticle (ดู mv()/dirVars()/yawVars() ใน util.js)
# ต้องมีคนส่งจริง ไม่งั้นค่าเป็น 0 -> เช็กด้านล่างว่ามีใน util.js ไหม
SCRIPT_PVARS = {'yaw', 'dir_x', 'dir_y', 'dir_z'}

for f in files(RP, 'particles', '**', '*.json'):
    d = load(f)
    if not d:
        continue
    name = os.path.basename(f)
    peff = d['particle_effect']
    comps = peff['components']
    txt = json.dumps(comps, ensure_ascii=False)

    # 1) emitter ที่วนไม่มีวันจบ -> ปล่อยทีไรค้างถาวร กินโควตา particle จนตัวอื่นไม่ขึ้น
    if 'minecraft:emitter_lifetime_looping' in comps:
        bad('%s: emitter_lifetime_looping = ปล่อยแล้วไม่มีวันหยุด (ควรเป็น _once)' % name)

    # 2) billboard direction mode custom ต้องมี custom_direction ไม่งั้นเกมทิ้งทั้ง component
    bb = comps.get('minecraft:particle_appearance_billboard', {})
    di = bb.get('direction')
    if isinstance(di, dict) and di.get('mode') == 'custom' and 'custom_direction' not in di:
        bad('%s: billboard direction mode custom แต่ไม่มี custom_direction' % name)

    # 3) อ่านตัวแปรที่ไม่มีใครตั้งค่า = Molang error
    for v in sorted(set(re.findall(r'variable\.([a-z_][a-z0-9_]*)', txt))):
        if v in BUILTIN_PVARS:
            continue
        if ('variable.%s =' % v) in txt or ('variable.%s=' % v) in txt:
            continue
        if ('variable.%s ??' % v) in txt:   # กัน ?? ไว้แล้ว = ปลอดภัย
            continue
        if v in SCRIPT_PVARS:              # สคริปต์ส่งมาให้ตอน spawnParticle
            continue
        bad('%s: อ่าน variable.%s โดยไม่มีใครตั้งค่า (ใส่ ?? 0.0 หรือส่งมาจากสคริปต์)' % (name, v))

    # 4) uv ที่ประกาศต้องตรงขนาดไฟล์จริง ไม่งั้นภาพเพี้ยน/หาย
    uv = bb.get('uv')
    tex = peff['description'].get('basic_render_parameters', {}).get('texture', '')
    path = os.path.join(RP, tex.replace('/', os.sep) + '.png')
    if uv and os.path.exists(path):
        w, h = png_size(path)
        if uv.get('texture_width') != w or uv.get('texture_height') != h:
            bad('%s: uv บอก %sx%s แต่ไฟล์จริง %dx%d' % (
                name, uv.get('texture_width'), uv.get('texture_height'), w, h))

# ---------- ตัวแปรที่ particle รอรับจากสคริปต์ ต้องมีคนส่งจริง ----------
util_src = ''
_u = os.path.join(BP, 'scripts', 'util.js')
if os.path.exists(_u):
    util_src = io.open(_u, encoding='utf-8').read()
for f in files(RP, 'particles', '**', '*.json'):
    d = load(f)
    if not d:
        continue
    txt = json.dumps(d['particle_effect']['components'], ensure_ascii=False)
    for v in sorted(SCRIPT_PVARS):
        if ('variable.%s' % v) not in txt:
            continue
        if ('"%s"' % v) not in util_src and ("%s:" % v) not in util_src:
            bad('%s: รอรับ variable.%s แต่ไม่มีใครส่งมาจาก util.js'
                % (os.path.basename(f), v))

# ---------- animation: bones ว่าง = เกมทิ้งทั้งไฟล์ ----------
for f in files(RP, 'animations', '**', '*.json'):
    d = load(f)
    if not d:
        continue
    for k, v in (d.get('animations') or {}).items():
        if isinstance(v, dict) and not v.get('bones'):
            bad('%s: คลิป %s ไม่มี bones เลย -> เกมทิ้งคลิปอื่นในไฟล์เดียวกันทั้งหมด'
                % (os.path.basename(f), k))

# ---------- geometry: poly_mesh + กล่องขอบเขต ----------
for f in files(RP, 'models', '**', '*.json'):
    d = load(f)
    if not d:
        continue
    name = os.path.relpath(f, RP)
    if 'models' + os.sep + 'entity' not in name:
        bad('%s: โมเดลต้องอยู่ใต้ models/entity/ ไม่งั้นเกมไม่โหลด ("geometry not found?")' % name)
    fv = str(d.get('format_version', '0'))
    has_poly = 'poly_mesh' in json.dumps(d)
    if has_poly and tuple(int(x) for x in fv.split('.')[:2]) < (1, 16):
        bad('%s: ใช้ poly_mesh แต่ format_version %s (ต้อง 1.16.0 ขึ้นไป)' % (name, fv))
    for g in d.get('minecraft:geometry', []):
        de = g['description']
        if de.get('visible_bounds_width', 0) < 4 or de.get('visible_bounds_height', 0) < 4:
            bad('%s: visible_bounds เล็กเกิน (%sx%s) -> โมเดลโดน cull หายไป'
                % (name, de.get('visible_bounds_width'), de.get('visible_bounds_height')))

# ---------- คลิปท่าถือ: กระดูกที่คีย์ไว้ต้องมีอยู่จริงในโมเดล ----------
#  Blockbench export ใหม่แล้วเปลี่ยนชื่อกลุ่ม = คลิปจะสั่งกระดูกที่ไม่มีอยู่ เกมเงียบ ๆ ไม่เตือน
geo_bones = {}
for f in files(RP, 'models', 'entity', '**', '*.geo.json'):
    d = load(f)
    if not d:
        continue
    for g in d.get('minecraft:geometry', []):
        geo_bones[g['description']['identifier']] = set(b['name'] for b in g.get('bones', []))
for f in files(RP, 'attachables', '**', '*.json'):
    d = load(f)
    if not d:
        continue
    desc = d['minecraft:attachable']['description']
    ident = (desc.get('geometry') or {}).get('default')
    names = geo_bones.get(ident)
    if not names:
        continue
    for alias, anim_id in (desc.get('animations') or {}).items():
        for af in files(RP, 'animations', '**', '*.json'):
            ad = load(af)
            if not ad or anim_id not in (ad.get('animations') or {}):
                continue
            for bone in (ad['animations'][anim_id].get('bones') or {}):
                # __mb_none = กระดูกหลอกที่ build_skill_clips.js ใส่ให้คลิปที่ยังไม่ได้คีย์
                # (คลิปที่ bones ว่างทำให้เกมทิ้งทั้งไฟล์) ตั้งใจให้ไม่มีในโมเดลอยู่แล้ว
                if bone == '__mb_none':
                    continue
                if bone not in names:
                    bad('%s: คลิป %s สั่งกระดูก %s ที่ไม่มีใน %s'
                        % (os.path.relpath(af, ROOT), anim_id, bone, ident))

# ---------- เสียง ----------
#  ผู้ใช้สั่งว่าให้ใช้เฉพาะเสียงที่ส่งมาเอง -> ห้ามมีเสียงของเกมหลงอยู่ในสคริปต์
#  และ id ที่เรียก ต้องมีอยู่ใน sound_definitions.json + มีไฟล์ .ogg จริง
sound_def = load(os.path.join(RP, 'sounds', 'sound_definitions.json'))
defined = set((sound_def or {}).get('sound_definitions', {}).keys())
for sid, body in ((sound_def or {}).get('sound_definitions') or {}).items():
    for snd in body.get('sounds', []):
        rel = snd['name'] if isinstance(snd, str) else snd.get('name', '')
        if not os.path.exists(os.path.join(RP, rel + '.ogg')):
            bad('sound_definitions: %s ชี้ไป %s.ogg ที่ไม่มีไฟล์ (รัน tools/build_sounds.py)' % (sid, rel))

used_sounds = set()
for f in files(BP, 'scripts', '**', '*.js'):
    txt = io.open(f, encoding='utf-8').read()
    for m in re.finditer(r'sfx\(\s*[A-Za-z_.]+\s*,\s*"([^"]+)"', txt):
        used_sounds.add((os.path.basename(f), m.group(1)))
for fname, sid in sorted(used_sounds):
    if sid.startswith('mb.'):
        if sid not in defined:
            bad('%s: เรียกเสียง %s ที่ไม่มีใน sound_definitions.json' % (fname, sid))
    else:
        bad('%s: ยังใช้เสียงของเกม (%s) — ผู้ใช้สั่งให้ใช้เฉพาะเสียงที่ส่งมาเอง' % (fname, sid))

# ---------- สคริปต์: ไวยากรณ์ JS ----------
#  เกมไม่ฟ้องอะไรเลยถ้าไฟล์สคริปต์พัง มันแค่ "สกิลไม่ทำงานทั้งแพ็ก" เงียบ ๆ
#  (16 ก.ย. เคยแก้คอมเมนต์ /** */ พลาดไปหนึ่งบรรทัดใน core.js = สกิลตายหมด)
import subprocess
try:
    subprocess.run(['node', '--version'], capture_output=True, check=True)
    has_node = True
except Exception:
    has_node = False
    print('ข้ามการตรวจไวยากรณ์ JS (ไม่มี node ในเครื่อง)')
if has_node:
    for f in files(BP, 'scripts', '**', '*.js'):
        r = subprocess.run(['node', '--check', f], capture_output=True)
        if r.returncode != 0:
            msg = (r.stderr or b'').decode('utf-8', 'replace').strip().splitlines()
            bad('%s: ไวยากรณ์ JS พัง -> %s' % (os.path.relpath(f, ROOT), msg[-1] if msg else '?'))

# ---------- สรุป ----------
print('animations %d / controllers %d / geometry %d / particles %d / render controllers %d'
      % (len(anims), len(controllers), len(geos), len(particles), len(rc)))
if problems:
    print('\n=== เจอปัญหา %d จุด ===' % len(problems))
    for p in problems:
        print('  -', p)
    sys.exit(1)
print('\n=== ผ่านหมด ===')
