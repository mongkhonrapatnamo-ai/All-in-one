# -*- coding: utf-8 -*-
"""
รวม particle ของผู้ใช้เข้าแพ็ก  —  ต้นทางคือ model-particle-sound-2/ (ชุดใหม่ 15 ก.ย.)

    python tools/build_particles.py

อ่านจากไฟล์ .zip ตรง ๆ ไม่ต้องแตกไฟล์ก่อน (ผู้ใช้วางไฟล์ที่ export จาก Snowstorm มาเป็น zip)

ทำไมต้องเปลี่ยนชื่อ
  - identifier ชนกัน: custom:particle_effect มีถึง 5 ไฟล์ (ขวาน 3 สกิล + ดาบยาวสกิล 2)
  - ชื่อไฟล์เท็กซ์เจอร์ชนกัน: particle_effect_texture.png ก็หลายไฟล์เหมือนกัน
  - id ที่ "ไม่ชนใคร" (shadow:* / snowstorm:*) เก็บชื่อเดิมของผู้ใช้ไว้ จะได้อ่านง่าย

ของที่ไม่ได้มาจากผู้ใช้ (เราเขียนเอง อยู่ใน RP/particles/ ถาวร สคริปต์นี้ไม่แตะ)
    mb:shadow_smoke  mb:shadow_veil  mb:shadow_burst  mb:shadow_gather
"""
import json, os, io, zipfile, re, struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'model-particle-sound-2')
# ขวานชุดใหม่ผู้ใช้วางไว้เป็นโฟลเดอร์ธรรมดา (ไม่ได้ zip) ในโฟลเดอร์เดิม
SRC_AXE = os.path.join(ROOT, 'model-particle-sound', 'ขวาน', 'สกิล', 'พาทติเคิล')
REX = os.path.join(ROOT, '[RPG]Elemental Weapon', '[RPG]Elemental Weapon RP')
RP = os.path.join(ROOT, 'Epic Fight', 'RP')
OUT_P = os.path.join(RP, 'particles')
OUT_T = os.path.join(RP, 'textures', 'particle')

# ---- ไฟล์ zip ของผู้ใช้ ----
Z = {
    'axe1': 'ขวาน/สกิล/พาทติเคิล/สกิล1/ขวานดาวผ่า.zip',
    'axe2': 'ขวาน/สกิล/พาทติเคิล/สกิล2/spinaxe.zip',
    'axe3': 'ขวาน/สกิล/พาทติเคิล/สกิล 3/อันติ.zip',
    'kat1': 'ดาบยาว/พาลติเคิล/สกิลหนึ่ง/ดาบยาวV2.zip',
    'kat2': 'ดาบยาว/พาลติเคิล/สกิลสอง/skill 2.zip',
    'kat3': 'ดาบยาว/พาลติเคิล/สกิลสาม/อันติ.zip',
    'dag1': 'มีดคู่/สกิล/พาลติเคิล/สกิล 1/มีดสั้น 1.zip',
    'dag2': 'มีดคู่/สกิล/พาลติเคิล/สกิล 2/สกิลสอง.zip',
    'dag3': 'มีดคู่/สกิล/พาลติเคิล/อันติ/อันติ.zip',
}

# (zip, ไฟล์ข้างใน, id ใหม่, ชื่อเท็กซ์เจอร์ใหม่, ชื่อไฟล์ปลายทาง)
JOBS = [
    # ---------------- ดาบยาว ----------------
    ('kat1', 'cross_slash_x', 'mb:katana_slash_x', 'mb_katana_slash_x', 'mb_katana_slash_x.particle.json'),
    ('kat1', 'smoke', 'mb:katana_slash_smoke', 'mb_katana_slash_smoke', 'mb_katana_slash_smoke.particle.json'),
    ('kat2', 'particle_effect', 'mb:wave_fire_1', 'mb_wave_fire_1', 'mb_wave_fire_1.particle.json'),
    ('kat2', 'particle_effect_copy', 'mb:wave_fire_2', 'mb_wave_fire_2', 'mb_wave_fire_2.particle.json'),
    ('kat2', 'true_fire_flame', 'mb:wave_fire_flame', 'mb_wave_fire_flame', 'mb_wave_fire_flame.particle.json'),
    # สกิล 3 ชุดใหม่ — ผู้ใช้ทำมาให้พอดีกล่อง 8 บล็อกข้างหน้า (อ่าน variable.dir_* จากสคริปต์)
    ('kat3', 'rush_slash', 'shadow:rush_slash', 'mb_rush_slash', 'shadow_rush_slash.particle.json'),
    ('kat3', 'rush_spiral', 'shadow:rush_spiral', 'mb_rush_spiral', 'shadow_rush_spiral.particle.json'),
    ('kat3', 'rush_burst', 'shadow:rush_burst', 'mb_rush_burst', 'shadow_rush_burst.particle.json'),
    ('kat3', 'rush_motes', 'shadow:rush_motes', 'mb_rush_motes', 'shadow_rush_motes.particle.json'),
    # ---------------- มีดคู่ ----------------
    ('dag1', 'slash_forward', 'shadow:slash_forward', 'mb_shadow_slash', 'shadow_slash_forward.particle.json'),
    ('dag2', 'ascend_arc', 'shadow:ascend_arc', 'mb_shadow_ascend_arc', 'shadow_ascend_arc.particle.json'),
    ('dag2', 'ascend_bloom', 'shadow:ascend_bloom', 'mb_shadow_ascend_bloom', 'shadow_ascend_bloom.particle.json'),
    ('dag2', 'ascend_impact', 'shadow:ascend_impact', 'mb_shadow_ascend_impact', 'shadow_ascend_impact.particle.json'),
    ('dag2', 'ascend_ring', 'shadow:ascend_ring', 'mb_shadow_ascend_ring', 'shadow_ascend_ring.particle.json'),
    ('dag2', 'ascend_storm', 'shadow:ascend_storm', 'mb_shadow_ascend_storm', 'shadow_ascend_storm.particle.json'),
    ('dag3', 'dance_domain', 'shadow:dance_domain', 'mb_shadow_dance_domain', 'shadow_dance_domain.particle.json'),
    ('dag3', 'dance_feathers', 'shadow:dance_feathers', 'mb_shadow_dance_feathers', 'shadow_dance_feathers.particle.json'),
    ('dag3', 'dance_fog', 'shadow:dance_fog', 'mb_shadow_dance_fog', 'shadow_dance_fog.particle.json'),
    ('dag3', 'dance_panes', 'shadow:dance_panes', 'mb_shadow_dance_panes', 'shadow_dance_panes.particle.json'),
    ('dag3', 'dance_pierce', 'shadow:dance_pierce', 'mb_shadow_dance_pierce', 'shadow_dance_pierce.particle.json'),
]

# (zip, ชื่อเท็กซ์เจอร์ข้างใน, ชื่อไฟล์ปลายทาง)
TEX = [
    ('kat1', 'cross_slash_x_texture', 'mb_katana_slash_x.png'),
    ('kat1', 'smoke_texture', 'mb_katana_slash_smoke.png'),
    ('kat2', 'particle_effect_texture', 'mb_wave_fire_1.png'),
    ('kat2', 'particle_effect_copy_texture', 'mb_wave_fire_2.png'),
    ('kat2', 'true_fire_flame_texture', 'mb_wave_fire_flame.png'),
    ('kat3', 'rush_slash_texture', 'mb_rush_slash.png'),
    ('kat3', 'rush_spiral_texture', 'mb_rush_spiral.png'),
    ('kat3', 'rush_burst_texture', 'mb_rush_burst.png'),
    ('kat3', 'rush_motes_texture', 'mb_rush_motes.png'),
    ('dag1', 'slash_forward_texture', 'mb_shadow_slash.png'),
    ('dag2', 'ascend_arc_texture', 'mb_shadow_ascend_arc.png'),
    ('dag2', 'ascend_bloom_texture', 'mb_shadow_ascend_bloom.png'),
    ('dag2', 'ascend_impact_texture', 'mb_shadow_ascend_impact.png'),
    ('dag2', 'ascend_ring_texture', 'mb_shadow_ascend_ring.png'),
    ('dag2', 'ascend_storm_texture', 'mb_shadow_ascend_storm.png'),
    ('dag3', 'dance_domain_texture', 'mb_shadow_dance_domain.png'),
    ('dag3', 'dance_feathers_texture', 'mb_shadow_dance_feathers.png'),
    ('dag3', 'dance_fog_texture', 'mb_shadow_dance_fog.png'),
    ('dag3', 'dance_panes_texture', 'mb_shadow_dance_panes.png'),
    ('dag3', 'dance_pierce_texture', 'mb_shadow_dance_pierce.png'),
]

# ---- ขวานชุดใหม่: โฟลเดอร์ธรรมดา ชื่อไฟล์บอกเลยว่าเป็นของสกิลไหน ----
#  (โฟลเดอร์ย่อย, ชื่อไฟล์, id ใหม่, ชื่อไฟล์ปลายทาง)
#  ชื่อ id ตั้งตามสกิลตรง ๆ เพื่อไม่ให้สลับกันอีก — ของเดิมชื่อ mb:axe_star / mb:axe_spin
#  แล้วผู้ใช้สลับว่าอันไหนของสกิลไหน เลยงงกันไปหมด
AXE = [
    ('spinaxe', 'axe-skill-1', 'mb:axe_skill_1', 'mb_axe_skill_1'),
    ('ขวานดาวผ่า', 'axe-skill-2', 'mb:axe_skill_2', 'mb_axe_skill_2'),
    ('อันติ', 'axe-skill-3-1', 'mb:axe_skill_3_1', 'mb_axe_skill_3_1'),
    ('อันติ', 'axe-skill-3-2', 'mb:axe_skill_3_2', 'mb_axe_skill_3_2'),
    ('อันติ', 'axe-skill-3-3', 'mb:axe_skill_3_3', 'mb_axe_skill_3_3'),
]

# ---- โหมดหันหน้าที่ "ผู้ใช้เลือกเอง" — เครื่องมือห้ามเปลี่ยน ----
#  16 ก.ย. ผู้ใช้ไปแก้ไฟล์ในแพ็กเองเป็น emitter_transform_xz (แผ่นภาพนอนราบในระนาบ XZ)
#  แล้วสั่งว่า "แบบนี้ดีแล้ว อย่าปรับ" — ถ้าไม่จดไว้ที่นี่ รันเครื่องมือรอบหน้าก็โดนทับ
#  ค่าที่ไม่ได้อยู่ในตารางนี้ face_camera() จะแตะเฉพาะตอนที่มันหาทิศไม่ได้จริง ๆ
FACING = {
    'mb_axe_skill_1': 'emitter_transform_xz',
    'mb_axe_skill_2': 'emitter_transform_xz',
    'mb_axe_skill_3_2': 'emitter_transform_xz',
}

# ควันดำจาก [RPG]Elemental Weapon (rex:smoketesas) — ลอกมาจะได้ไม่ต้องเปิดแอดออนนั้นคู่
REX_TEX = [('textures/particle/ang.png', 'mb_shadow_smoke.png')]

# ไฟล์ที่เลิกใช้แล้ว ลบทิ้งตอนรัน (ไม่งั้นค้างอยู่ในแพ็กและ id ไม่ตรงกับสคริปต์)
DEAD = [
    # ชุดเก่าที่ผู้ใช้ export มาไม่ครบ เราเคยเขียนเติมเอง ตอนนี้ผู้ใช้ทำมาครบแล้ว
    'shadow_ascend_2.particle.json',
    # เคยเพิ่มเองตอน "ทำให้ดูดีขึ้น" — ผู้ใช้สั่งย้อนกลับ 15 ก.ย.
    'mb_axe_star_wave.particle.json',
    # ขวานชุดเก่า — ถูกแทนด้วยชุดใหม่ที่ตั้งชื่อตามสกิลแล้ว
    'mb_axe_star.particle.json',
    'mb_axe_spin.particle.json',
    'mb_axe_ulti_core.particle.json',
    'mb_axe_ulti_ring.particle.json',
    'mb_axe_ulti_wave.particle.json',
]

# เท็กซ์เจอร์ที่เลิกใช้แล้ว (ชุดขวานเก่า) — ลบทิ้งไม่งั้นค้างอยู่ในแพ็กเปล่า ๆ
DEAD_TEX = [
    'mb_axe_star.png', 'mb_axe_spin.png',
    'mb_axe_ulti_core.png', 'mb_axe_ulti_ring.png', 'mb_axe_ulti_wave.png',
]


# =============================================================================
#  แพตช์
# =============================================================================
def instant_burst(d):
    """emitter ที่พ่นช้าจนไม่ทันหมดอายุ -> เปลี่ยนเป็นพ่นทีเดียวตอนเริ่ม

    =========================================================================
    ทำไม particle ขวานไม่ขึ้น (ข้อที่สอง — เจอ 16 ก.ย.)
    =========================================================================
    emitter_rate_steady spawn_rate = "กี่ตัวต่อวินาที" ไม่ใช่ "กี่ตัว"
    ไฟล์ขวาน 4 ใน 5 ตัวตั้ง spawn_rate 1 คู่กับ emitter_lifetime_once active_time 1
    = พ่น 1 ตัวต่อวินาที แต่ emitter มีอายุแค่ 1 วินาที -> ชนขอบพอดี ส่วนใหญ่ได้ศูนย์ตัว

    ตรงกับที่ผู้ใช้เห็นเป๊ะ: axe-skill-3-3 ตัวเดียวที่ขึ้น และมันคือตัวเดียวที่ spawn_rate = 20
    ส่วน axe-skill-1 / 2 / 3-1 / 3-2 ที่ spawn_rate = 1 ไม่ขึ้นเลยสักตัว

    ไฟล์ particle ของเกมจริงก็ไม่ทำแบบนี้
        emitter_lifetime_once + emitter_rate_instant   113 ไฟล์   <- พ่นทีเดียวจบ
        emitter_lifetime_once + emitter_rate_steady     12 ไฟล์   spawn_rate ต่ำสุด 3
                                                                  (ทุกตัวพ่นได้อย่างน้อย 16 ตัว)

    เปลี่ยนเป็น emitter_rate_instant num_particles = max_particles เดิม
    -> จำนวน ขนาด อายุ หน้าตา เท่าเดิมทุกอย่าง ต่างแค่ "ออกมาทันทีแทนที่จะรอ"
    """
    c = d['particle_effect']['components']
    st = c.get('minecraft:emitter_rate_steady')
    once = c.get('minecraft:emitter_lifetime_once')
    if not st or not once:
        return None
    rate, cap = st.get('spawn_rate'), st.get('max_particles')
    active = once.get('active_time')
    if not isinstance(rate, (int, float)) or not isinstance(cap, (int, float)):
        return None
    if not isinstance(active, (int, float)):
        return None
    #  แตะเฉพาะตัวที่ "ตัวแรกยังไม่ทันโผล่ emitter ก็ตายแล้ว"
    #  emitter_rate_steady พ่นทุก ๆ 1/spawn_rate วินาที -> ตัวแรกมาที่วินาทีที่ 1/spawn_rate
    #  ถ้าเลข นั้น >= active_time ก็คือไม่มีวันได้สักตัว
    #  (ตัวที่พ่นถี่อยู่แล้วเช่น 20/วิ ปล่อยไว้เหมือนเดิม จังหวะการพ่นเป็นความตั้งใจของผู้ใช้)
    if 1.0 / rate < active:
        return None
    n = max(1, int(cap))
    c.pop('minecraft:emitter_rate_steady')
    c['minecraft:emitter_rate_instant'] = {'num_particles': n}
    return 'steady %g/วิ (ตัวแรกมาที่ %.2f วิ แต่ emitter ตายที่ %g วิ) -> instant %d ตัว' % (
        rate, 1.0 / rate, active, n)


def face_camera(d, key=None):
    """เลือกโหมดหันหน้าของแผ่นภาพ

    1. ถ้าอยู่ในตาราง FACING = ผู้ใช้เลือกเอง ใช้ตามนั้นเป๊ะ ห้ามเถียง
    2. ที่เหลือแตะเฉพาะโหมดตระกูล direction_x/y/z ที่ "หาทิศไม่ได้"

    =========================================================================
    ทำไม direction_x/y/z ถึงทำให้ particle หาย
    =========================================================================
    โหมดพวกนี้ตรึงระนาบแผ่นภาพไว้กับเวกเตอร์ทิศ ไม่ได้หันตามกล้อง
    ทิศต้องมาจาก direction.mode custom + custom_direction หรือ derive_from_velocity + มีความเร็ว
    ถ้าไม่มีทั้งคู่ เกมก็ไม่รู้จะวางแผ่นภาพยังไง = ไม่วาดเลย

    นับจากไฟล์ particle ของเกมจริง 189 ไฟล์: lookat_xyz 171 / rotate_xyz 13 /
    lookat_direction 2 / lookat_y 2 / direction_y 1 (shriek.json ซึ่งใส่ทิศ + speed มาครบ)
    """
    bb = d['particle_effect']['components'].get('minecraft:particle_appearance_billboard')
    if not bb:
        return None
    want = FACING.get(key)
    if want:
        if bb.get('facing_camera_mode') == want and 'direction' not in bb:
            return None
        bb['facing_camera_mode'] = want
        bb.pop('direction', None)
        return 'ตามที่ผู้ใช้ตั้งไว้ -> %s' % want
    before = bb.get('facing_camera_mode', '')
    if not str(before).startswith('direction_'):
        return None
    di = bb.get('direction')
    if isinstance(di, dict) and di.get('mode') == 'custom' and isinstance(di.get('custom_direction'), list):
        return None
    bb['facing_camera_mode'] = 'lookat_xyz'
    bb.pop('direction', None)
    return '%s หาทิศไม่ได้ -> lookat_xyz' % before


def png_size(raw):
    """อ่านขนาดภาพจากหัวไฟล์ PNG (ไม่ต้องใช้ไลบรารีเสริม)"""
    return struct.unpack('>II', raw[16:24])


def fit_uv(d, w, h):
    """ปรับค่า uv ให้ตรงกับขนาดไฟล์ PNG จริง

    Snowstorm เก็บค่า uv ตามขนาดชีตที่เปิดอยู่ตอนทำ แต่เวลา export รูปอาจถูกย่อ
    -> ค่าที่เกินขอบรูปจะสุ่มสีมั่วหรือโปร่งใสทั้งเฟรม = "particle บางส่วนหาย"
    เจอจริงกับคลื่นดาบ: ไฟล์บอก 5000x400 แต่ PNG จริง 4000x400
    (เฟรมท้าย ๆ ไปอยู่นอกรูป) -> ย่อทุกค่าตามอัตราส่วนให้ชี้จุดเดิมบนรูปที่เล็กลง
    """
    bb = d['particle_effect']['components'].get('minecraft:particle_appearance_billboard')
    if not bb or 'uv' not in bb:
        return None
    uv = bb['uv']
    dw, dh = uv.get('texture_width'), uv.get('texture_height')
    if not dw or not dh or (dw == w and dh == h):
        return None
    sx, sy = float(w) / dw, float(h) / dh

    def scale(pair):
        if isinstance(pair, list) and len(pair) == 2 and all(isinstance(v, (int, float)) for v in pair):
            return [round(pair[0] * sx, 4), round(pair[1] * sy, 4)]
        return pair

    uv['texture_width'], uv['texture_height'] = w, h
    for key in ('uv', 'uv_size'):
        if key in uv:
            uv[key] = scale(uv[key])
    fb = uv.get('flipbook')
    if isinstance(fb, dict):
        for key in ('base_UV', 'size_UV', 'step_UV'):
            if key in fb:
                fb[key] = scale(fb[key])
    return '%dx%d -> %dx%d' % (dw, dh, w, h)


def guard_dir(d):
    """particle ที่อ่าน variable.dir_x/y/z — ถ้าปล่อยด้วย /particle เฉย ๆ ตัวแปรไม่ถูกตั้ง
    Molang จะ error แล้วทิ้งทั้งบรรทัด ใส่ ?? 0.0 กันไว้ สคริปต์ค่อยส่งค่าจริงมาให้"""
    txt = json.dumps(d['particle_effect'], ensure_ascii=False)
    if 'variable.dir_' not in txt:
        return
    txt = re.sub(r'(?<!\?\? )variable\.dir_([xyz])(?![a-z_])', r'(variable.dir_\1 ?? 0.0)', txt)
    txt = txt.replace('((variable.dir_', '((variable.dir_')     # กันซ้อนวงเล็บซ้ำ
    d['particle_effect'] = json.loads(txt)


# ================= หมุนคลื่นดาบให้ไปตามทิศที่ผู้เล่นหัน =================
#  particle คลื่นดาบคีย์ทิศไว้ตายตัวในไฟล์ (-1,0,0 = ทิศตะวันตก) และ /particle
#  สร้าง emitter ลอย ๆ ที่ไม่มี entity ให้เกาะ -> emitter_local_space.rotation ไม่ช่วย
#  วิธีแก้: สคริปต์ส่งมุมหันของผู้เล่นมาเป็น variable.yaw แล้วคำนวณทิศใหม่ใน Molang
#  ทิศที่ผู้เล่นหัน (มายคราฟ): x = -sin(yaw), z = cos(yaw)  ->  = sin(-yaw), cos(-yaw)
YAW_X = 'math.sin(-variable.yaw)'
YAW_Z = 'math.cos(-variable.yaw)'


def _rot(x, z):
    """หมุนเวกเตอร์ (x,z) ด้วยมุมที่พา (-1,0) ไปเป็นทิศที่ผู้เล่นหัน"""
    def term(coef, expr):
        if abs(coef) < 1e-9:
            return None
        if abs(coef - 1.0) < 1e-9:
            return expr
        if abs(coef + 1.0) < 1e-9:
            return '-' + expr
        return '%g * %s' % (coef, expr)

    def build(parts):
        parts = [t for t in parts if t]
        if not parts:
            return 0
        out = parts[0]
        for t in parts[1:]:
            out += (' - ' + t[1:]) if t.startswith('-') else (' + ' + t)
        return out

    return build([term(-x, YAW_X), term(z, YAW_Z)]), build([term(-x, YAW_Z), term(-z, YAW_X)])


def patch_wave(travel_blocks, life, face=None):
    """หมุนทุกเวกเตอร์ในไฟล์ให้ตามผู้เล่น + ปรับให้วิ่งได้ระยะที่ต้องการพอดี

    face = custom_direction ตัวใหม่ (ใส่เมื่อของเดิมใช้ไม่ได้)
      คลื่นลูกที่สองในไฟล์ต้นทางตั้ง custom_direction = [0, -25000, -100]
      ค่า y ใหญ่กว่า x/z เป็นหมื่นเท่า = เวกเตอร์ชี้ดิ่งลงล่างเกือบ 100%
      เราหมุนเฉพาะแกน x/z ตามมุมที่ผู้เล่นหัน ส่วนที่หมุนเลยแทบไม่มีผล -> คลื่นหันผิดทาง
      (ลูกแรกตั้งไว้ [-1, 0, -4] = แนวนอน หมุนแล้วหันถูกทาง)
      แก้ด้วยการให้ลูกสองใช้เวกเตอร์ทรงเดียวกับลูกแรก แล้วค่อยหมุน
    """
    def apply(d):
        c = d['particle_effect']['components']
        for key in ('minecraft:emitter_shape_point', 'minecraft:emitter_shape_sphere'):
            sh = c.get(key)
            if not sh:
                continue
            for field in ('direction', 'offset'):
                v = sh.get(field)
                if isinstance(v, list) and len(v) == 3:
                    nx, nz = _rot(v[0], v[2])
                    sh[field] = [nx, v[1], nz]

        md = c.get('minecraft:particle_motion_dynamic')
        if md and isinstance(md.get('linear_acceleration'), list):
            md.pop('linear_acceleration')      # ตัดออก เพื่อให้ระยะวิ่งคุมได้เป๊ะ

        di = c.get('minecraft:particle_appearance_billboard', {}).get('direction')
        if isinstance(di, dict) and isinstance(di.get('custom_direction'), list):
            v = list(face) if face else di['custom_direction']
            nx, nz = _rot(v[0], v[2])
            di['custom_direction'] = [nx, v[1], nz]

        # ระยะ = ความเร็ว x อายุ -> ตั้งให้วิ่งได้ travel_blocks บล็อกพอดี
        c['minecraft:particle_lifetime_expression'] = {'max_lifetime': life}
        c['minecraft:particle_initial_speed'] = round(travel_blocks / life, 2)
    return apply


def scale_size(factor):
    """ย่อ/ขยายขนาด particle (billboard size) ทั้งสองแกน"""
    def apply(d):
        bb = d['particle_effect']['components'].get('minecraft:particle_appearance_billboard')
        if not bb or 'size' not in bb:
            return
        out = []
        for v in bb['size']:
            out.append(round(v * factor, 4) if isinstance(v, (int, float))
                       else '(%s) * %g' % (v, factor))
        bb['size'] = out
    return apply


def fewer(spawn_rate=None, max_particles=None, num_particles=None):
    """ลดจำนวน particle ที่พ่นออกมา"""
    def apply(d):
        c = d['particle_effect']['components']
        st = c.get('minecraft:emitter_rate_steady')
        if st:
            if spawn_rate is not None:
                st['spawn_rate'] = spawn_rate
            if max_particles is not None:
                st['max_particles'] = max_particles
        ins = c.get('minecraft:emitter_rate_instant')
        if ins and num_particles is not None:
            ins['num_particles'] = num_particles
    return apply


def chain(*fns):
    def apply(d):
        for fn in fns:
            fn(d)
    return apply


# ดาบยาวสกิล 3: ให้ particle จบพร้อมเสียง sounds/mb/katana3.ogg (วัดได้ 2.16 วิ)
#  ต้องตรงกับ CFG.s3.duration ใน BP/scripts/skill_katana.js ด้วย
RUSH_SECONDS = 2.16


def rush_len(d):
    d['particle_effect']['components']['minecraft:emitter_lifetime_once'] = {
        'active_time': RUSH_SECONDS}
    return None


PATCH = {
    # ---- ขวาน: ผู้ใช้สั่งให้กว้าง 8 บล็อกทั้งสกิล 1 และ 2 (16 ก.ย.) ----
    #  สกิล 1 ใช้ mb:axe_skill_2 (โต 1 -> 4)  x2 = โต 2 -> 8
    #  สกิล 2 ใช้ mb:axe_skill_1 (คงที่ 2)    x4 = 8
    'mb_axe_skill_2.particle.json': scale_size(2),
    'mb_axe_skill_1.particle.json': scale_size(4),
    # ---- ดาบยาวสกิล 3: ยาวเท่าไฟล์เสียงพอดี ----
    'shadow_rush_slash.particle.json': rush_len,
    'shadow_rush_spiral.particle.json': rush_len,
    'shadow_rush_burst.particle.json': rush_len,
    'shadow_rush_motes.particle.json': rush_len,

    # ---- ดาบยาว ----
    #  คลื่นดาบ: หันตามผู้เล่น + วิ่ง 18 บล็อกใน 0.8 วิ
    #  ⚠ เลขตัวแรกต้องเท่ากับ CFG.s2.range ใน skill_katana.js เสมอ
    'mb_wave_fire_1.particle.json': patch_wave(18, 0.8),
    #  ลูกสอง: เวกเตอร์หันหน้าเดิมชี้ดิ่งลง หมุนตามผู้เล่นไม่ได้ -> ใช้ทรงเดียวกับลูกแรก
    'mb_wave_fire_2.particle.json': patch_wave(18, 0.8, face=[-1, 0, -4]),
    'mb_wave_fire_flame.particle.json': patch_wave(18, 0.8),
    #  สกิล 1: ผู้ใช้บอกว่า particle ออกมาเยอะไป
    'mb_katana_slash_x.particle.json': fewer(spawn_rate=24, max_particles=24),
}
#  ชุดมีดคู่รอบนี้ผู้ใช้ปรับขนาดมาให้เองแล้ว (ชุดเก่าที่เคยบอกว่า "ใหญ่ไป" ถูกแทนหมด)
#  ถ้าอยากย่ออีก เพิ่มบรรทัด 'shadow_xxx.particle.json': scale_size(0.8) ที่นี่


def zread(zkey, inner):
    path = os.path.join(SRC, Z[zkey].replace('/', os.sep))
    with zipfile.ZipFile(path) as z:
        try:
            return z.read(inner)
        except KeyError:
            raise SystemExit('ไม่เจอ %s ใน %s' % (inner, Z[zkey]))


def main():
    os.makedirs(OUT_P, exist_ok=True)
    os.makedirs(OUT_T, exist_ok=True)

    for name in DEAD:
        p = os.path.join(OUT_P, name)
        if os.path.exists(p):
            os.remove(p)
            print('ลบของเก่า %s' % name)
    for name in DEAD_TEX:
        p = os.path.join(OUT_T, name)
        if os.path.exists(p):
            os.remove(p)
            print('ลบของเก่า %s' % name)

    # ชื่อเท็กซ์เจอร์ปลายทาง -> ขนาดไฟล์ PNG จริง (เอาไว้ซ่อมค่า uv)
    size_of = {}
    for zkey, inner, dst in TEX:
        size_of[dst[:-4]] = png_size(zread(zkey, 'textures/particle/%s.png' % inner))

    seen = {}
    for zkey, inner, ident, tex, dst in JOBS:
        d = json.loads(zread(zkey, 'particles/%s.particle.json' % inner).decode('utf-8'))
        de = d['particle_effect']['description']
        de['identifier'] = ident
        de['basic_render_parameters']['texture'] = 'textures/particle/' + tex
        if tex in size_of:
            note = fit_uv(d, *size_of[tex])
            if note:
                print('  ซ่อม uv %-28s %s' % (dst, note))
        note = instant_burst(d)
        if note:
            print('  พ่นทันที %-26s %s' % (dst, note))
        guard_dir(d)
        fixer = PATCH.get(dst)
        if fixer:
            fixer(d)
        if ident in seen:
            raise SystemExit('identifier ซ้ำ: %s (%s กับ %s)' % (ident, seen[ident], dst))
        seen[ident] = dst
        io.open(os.path.join(OUT_P, dst), 'w', encoding='utf-8', newline='\n').write(
            json.dumps(d, ensure_ascii=False, indent=2))

    for zkey, inner, dst in TEX:
        io.open(os.path.join(OUT_T, dst), 'wb').write(
            zread(zkey, 'textures/particle/%s.png' % inner))

    # ---- ขวานชุดใหม่ (โฟลเดอร์ธรรมดา) ----
    for folder, fname, ident, tex in AXE:
        base = os.path.join(SRC_AXE, folder)
        raw = io.open(os.path.join(base, 'textures', 'particle', fname + '.png'), 'rb').read()
        io.open(os.path.join(OUT_T, tex + '.png'), 'wb').write(raw)
        d = json.loads(io.open(os.path.join(base, 'particles', fname + '.particle.json'),
                               encoding='utf-8').read())
        de = d['particle_effect']['description']
        de['identifier'] = ident
        de['basic_render_parameters']['texture'] = 'textures/particle/' + tex
        note = fit_uv(d, *png_size(raw))
        if note:
            print('  ซ่อม uv %-28s %s' % (fname, note))
        note = face_camera(d, tex)
        if note:
            print('  หันหน้า %-27s %s' % (fname, note))
        note = instant_burst(d)
        if note:
            print('  พ่นทันที %-26s %s' % (fname, note))
        guard_dir(d)
        fixer = PATCH.get(tex + '.particle.json')
        if fixer:
            fixer(d)
        if ident in seen:
            raise SystemExit('identifier ซ้ำ: %s' % ident)
        seen[ident] = fname
        io.open(os.path.join(OUT_P, tex + '.particle.json'), 'w',
                encoding='utf-8', newline='\n').write(json.dumps(d, ensure_ascii=False, indent=2))

    for src, dst in REX_TEX:
        s = os.path.join(REX, src.replace('/', os.sep))
        if os.path.exists(s):
            io.open(os.path.join(OUT_T, dst), 'wb').write(io.open(s, 'rb').read())
        elif not os.path.exists(os.path.join(OUT_T, dst)):
            print('  !! ไม่เจอ %s และในแพ็กก็ยังไม่มี %s' % (s, dst))

    print('particle %d ไฟล์  texture %d ไฟล์'
          % (len(JOBS) + len(AXE), len(TEX) + len(AXE) + len(REX_TEX)))


if __name__ == '__main__':
    main()
