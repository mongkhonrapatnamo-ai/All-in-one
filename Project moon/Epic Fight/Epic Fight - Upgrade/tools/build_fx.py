# -*- coding: utf-8 -*-
# build_fx.py — สร้างเลเยอร์ "เอฟเฟกต์ตามจังหวะท่า" (เสียง + particle ที่ผูกกับเวลาในคลิปตี/คลิปสกิล)
#
#   python "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/build_fx.py"
#
# ทำไมต้องมีเลเยอร์แยก: ใน state ตี คลิปของทุกอาวุธเล่นพร้อมกัน (น้ำหนักต่างกัน) และใน state สกิล คลิปทั้ง 9
# เล่นพร้อมกัน — Bedrock ยิงอีเวนต์เสียง/particle ตามเวลาคลิปโดยไม่ดูน้ำหนัก -> ใส่คีย์ในคลิปของผู้ใช้ตรง ๆ ไม่ได้
# เลยทำ controller.animation.mb_fx ที่มี state แยกตาม "อาวุธ + ไม้" / "เลขสกิล" แต่ละ state เล่นคลิปเปล่า (ไม่มี bone)
# ที่มีแต่คีย์ sound_effects / particle_effects
#
# แหล่งข้อมูลที่สคริปต์นี้เขียนทับทั้งไฟล์:  RP/animations/mb_fx.animation.json, RP/animation_controllers/mb_fx.ac.json
# แก้แบบมีเครื่องหมายกั้น (เฉพาะในบล็อก >>> mb_fx ... <<< mb_fx):  RP/entity/player.entity.json (alias + sound_effects + particle_effects)
# เติม/ทับเฉพาะ id mb.s.*:  RP/sounds/sound_definitions.json   คัดลอก/แปลงไฟล์เสียง -> RP/sounds/mb/
#
# แก้ตาราง ATTACK / SKILL / SOUNDS ข้างล่างแล้วรันใหม่ — เวลา = วินาทีในคลิปของผู้ใช้ (ผู้ใช้เป็นคนบอก 18 ก.ย.)
# .mp3 ที่ยังไม่ถูกแปลง -> .wav ด้วย PyAV (pip av) — ดู to_wav

import json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc

ROOT = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/'
RP = _pp.pack_str(ROOT + 'EpicFight - YKatana - Scythe/RP/')
SND_SRC = ROOT + 'Sound/'          # โฟลเดอร์เสียงของผู้ใช้ (ขวาน / ดาบ / มีดสั้น)
SND_DST = RP + 'sounds/mb/'

# ---------- เสียง: id สั้น -> (ไฟล์ต้นทางในโฟลเดอร์ Sound, ชื่อไฟล์ปลายทาง ascii, ความดัง) ----------
#  id เต็มใน sound_definitions = mb.s.<id>   ชื่อย่อในคลิป = mb_<id>
SOUNDS = {
    # (7 ต.ค.) ผู้ใช้: "ปรับเสียงของขวาน มีดคู่ ให้เบาลงครึ่งนึง" -> เสียงขวาน/มีดคู่ทุกตัว 0.5 (mb.axe*/mb.dagger* ใน sound_definitions ด้วย)
    'slish2':      ('ขวาน/slish2.ogg',            'slish2',      0.5),
    'slish3':      ('ขวาน/slish3.mp3',            'slish3',      0.5),   # mp3 -> แปลงเป็น ogg
    'darknslash3': ('ขวาน/darknslash3.ogg',       'darknslash3', 0.5),
    'hand':        ('ขวาน/hand.ogg',              'hand',        0.5),
    'darknslash1': ('มีดสั้น/darknslash1.ogg',     'darknslash1', 0.5),
    'darknslash2': ('มีดสั้น/darknslash2.ogg',     'darknslash2', 0.5),
    'kat_slish2':  ('ขวาน/slish2.ogg',            'slish2',      1.0),   # (7 ต.ค.) ไฟล์เดียวกับ slish2 ดังเท่าเดิม — สกิล 3 คาตานะ (ขวานเบาลงอย่างเดียว)
    'kat1':        ('ดาบ/ฟันธรรมดา/1.ogg',        'kat1',        1.0),
    'kat2_2':      ('ดาบ/ฟันธรรมดา/2-2.mp3',      'kat2_2',      0.5),   # "ลดเสียงลงครึ่งนึง แค่ 2-2"
    'kat3':        ('ดาบ/ฟันธรรมดา/3.ogg',        'kat3',        1.0),
    'kat0916':     ('ดาบ/0916.MP3',               'kat0916',     1.0),
    'katdash':     ('ดาบ/dash.MP3',               'katdash',     1.0),
    'sheathe':     ('ดาบ/ฟันธรรมดา/เก็บดาบ.ogg',  'sheathe',     1.0),
    # (2 ต.ค.) Dark Spear ตีธรรมดา — ไฟล์ผู้ใช้ (ดาบม่วง/เสร็จ/ฟัน) คัดลอกไว้ที่ Sound/หอก/
    'ds_evo1':     ('หอก/evo1.ogg',               'ds_evo1',     1.0),   # "evo 1 ตีครั้งแรก"
    'ds_evo2':     ('หอก/evo2.ogg',               'ds_evo2',     1.0),   # "evo 2 ตีครั้ง 2"
    # (2 ต.ค. ค่ำ) ผู้ใช้ทำเสียงใหม่ใน CapCut (AppData\Local\CapCut\Videos) แทน leaf_slash1 / s3 — id เดิม (คลิป/entity ไม่ต้องแก้)
    'ds_leaf':     ('หอก/thrust3.mp3',            'ds_thrust3',  1.0),   # "ตอนตีครั้งที่ 3 .MP3" (ปรับจาก leaf_slash1)
    'ds_s3':       ('หอก/s3_full.mp3',            'ds_s3_full',  1.0),   # "สกิล 3 .MP3" 4.28 วิ ทำตามเวลาท่าสกิล 3 ทั้งท่า
    # (4 ต.ค.) คาตานะ Yume — เสียงสกิลจาก zip ของผู้ใช้ (yume + prompt/) คัดลอกไว้ Sound/yume/ โดย tools/build_yume.py
    # (18 ต.ค.) ผู้ใช้: "เสียงของอาวุธ yume_katana ลดความดังทั้งหมดลง 60%" -> 1.0 x 0.4 (ทั้งเสียงสกิล + เสียงตีปกติ yk_kat*)
    'yk_s1':       ('yume/yk_s1.ogg',             'yume_katana_s1', 0.4),   # สกิล1/1moon.ogg 2.4 วิ (ดังหลัก 1.44)
    'yk_s2':       ('yume/yk_s2.ogg',             'yume_katana_s2', 0.4),   # สกิล 2/2.ogg 3.4 วิ
    'yk_s3':       ('yume/yk_s3.ogg',             'yume_katana_s3', 0.4),   # อันติ/อันติ.ogg 5.0 วิ
    #   เสียงตีปกติของคาตานะ Yume: ไฟล์เดียวกับคาตานะ (kat1 / kat2_2 / kat3) แต่ id แยก = เบา 60% เฉพาะคาตานะ Yume (คาตานะ/ดาบ Gothic ดังเท่าเดิม)
    'yk_kat1':     ('ดาบ/ฟันธรรมดา/1.ogg',        'kat1',        0.4),
    'yk_kat2_2':   ('ดาบ/ฟันธรรมดา/2-2.mp3',      'kat2_2',      0.2),
    'yk_kat3':     ('ดาบ/ฟันธรรมดา/3.ogg',        'kat3',        0.4),
    # (18 ต.ค.) ผู้ใช้: "ลดเสียงเคียวกีต้าลงมา 50%" -> เสียงตีปกติของกีตาร์ (เดิมใช้เสียงขวาน 0.5) แยก id = 0.25 (ขวานดังเท่าเดิม)
    #   เสียงในสกิลกีตาร์ (note.*) ลดใน BP/scripts/skill_guitar.js
    'gt_slish2':      ('ขวาน/slish2.ogg',         'slish2',      0.25),
    'gt_slish3':      ('ขวาน/slish3.mp3',         'slish3',      0.25),
    'gt_darknslash3': ('ขวาน/darknslash3.ogg',    'darknslash3', 0.25),
    'gt_hand':        ('ขวาน/hand.ogg',           'hand',        0.25),
    # (19 ต.ค. ดึก) ผู้ใช้: @Downloads/รวมเสียงทุกอย่างในงานsnow "แก้เสียงของอาวุธพวกนี้ให้หน่อย แล้วก็ปรับให้ลดเสียงครึ่งนึง"
    #   สำเนาต้นฉบับ: weapons5 + prompt/เสียง snow 19 ต.ค/ -> Sound/snow/ (ชื่อ ascii) / เสียงทั้งท่า เล่นตั้งแต่วิ 0 ของท่าสกิล / ดัง 0.5
    #   แทนเสียงเกม (sfx) ในสคริปต์ skill_gothic / skill_shield (กีตาร์: ผู้ใช้ให้กลับไปใช้เสียงเดิม 20 ต.ค.) — จุดดังในไฟล์: weapons5 + prompt/เสียง snow 19 ต.ค/จังหวะเสียงสกิล (วินาที).png
    'gs_s1':       ('snow/gothic_s1.ogg',         'gothic_s1',      0.5),   # ดาบหมู s1 6.65 วิ
    'gs_s2':       ('snow/gothic_s2_boost.ogg',   'gothic_s2',      0.5),   # ดาบหมู s2 7.22 วิ — (20 ต.ค.) ผู้ใช้: "สกิล 2 เพิ่มเสียงหน่อย ให้ดึงจากเสียงต้นฉบับนิดนึง"
    #   -> ไฟล์ต้นฉบับเบามาก (peak -27 dBFS / เฉลี่ย -41) ดัน +12 dB ด้วย ffmpeg (volume=12dB, libvorbis q6) = peak -15.5 / เฉลี่ย -29 ไม่แตก
    'gs_s3':       ('snow/gothic_s3.ogg',         'gothic_s3',      0.5),   # ดาบหมู s3 8.55 วิ (ดังสุด ~3.65-4.2)
    'sh_s1':       ('snow/shield_s1.ogg',         'shield_s1',      0.5),   # โล่แดง s1 6.5 วิ
    'sh_s2':       ('snow/shield_s2.ogg',         'shield_s2',      0.5),   # โล่แดง s2 16 วิ
    'sh_s3':       ('snow/shield_s3.ogg',         'shield_s3',      0.5),   # โล่แดง s3 (s3_1.ogg) 16 วิ
    'sh_boom':     ('snow/shield_s3_boom.ogg',    'shield_s3_boom', 0.5),   # โล่แดง s3 explosion.ogg 3 วิ — ตอนระเบิด
    # (23 ต.ค.) เคียวกีต้า: เสียงสกิลชุดใหม่ (tools/guitar_skill_sfx.py — คลังเสียงของผู้ใช้ เรียงตรงจังหวะท่า เบสหนัก) เล่นที่วิ 0 ของท่า
    'gt_s1':       ('guitar/guitar_s1.ogg',          'guitar_s1',      0.45),
    'gt_s2':       ('guitar/guitar_s2.ogg',          'guitar_s2',      0.45),
    'gt_s3':       ('guitar/guitar_s3.ogg',          'guitar_s3',      0.45),
}

# ---------- คิวเสียงในท่าตี: อาวุธ -> ไม้ -> [(วินาที, id เสียง), ...] ----------
#  ไม้ 'draw' = คาตานะชุด 2 (ชักพร้อมฟัน = state attack_draw, v.mb_atk_no = 9)
ATTACK = {
    'axe': {1: [(0.5, 'slish2'), (0.7, 'darknslash3')],
            2: [(0.1, 'slish3')],
            3: [(0.1, 'slish2'), (0.9, 'hand')]},
    'dag': {1: [(0.35, 'darknslash1')],
            2: [(0.2, 'darknslash2')],
            3: [(0.2, 'darknslash1')],
            4: [(0.35, 'darknslash2'), (0.5, 'darknslash1')]},
    'kat': {1: [(0.05, 'kat1')],
            2: [(0.2, 'kat1'), (0.6, 'kat2_2')],
            3: [(0.45, 'kat3')],
            'draw': [(0.05, 'kat1')]},
    # (2 ต.ค.) หอก: เวลาเล่น = จุดดังของไฟล์ (evo1 ~0.14 / evo2 ~0.12 / leaf ~0.08 วิหลังเริ่ม) ตรงจังหวะฟาดในคลิปของผู้ใช้
    #   ไม้ 1 ฟาดแรง 0.3-0.5 / ไม้ 2 ฟาดลง 0.425-0.5 / ไม้ 3 แทงพุ่ง 0.8-0.9 (วัดความเร็วปลายหอกจาก pose_preview)
    #   ไม้ 3 ไฟล์ใหม่ thrust3 ดังช้ากว่า leaf_slash1 ~0.03 วิ (ถึง -6dB 0.13 / 0.09) -> 0.72 เป็น 0.70 ให้ดังตรงตอนพุ่งเท่าเดิม
    'spear': {1: [(0.2, 'ds_evo1')],
              2: [(0.3, 'ds_evo2')],
              3: [(0.7, 'ds_leaf')]},
    # (18 ต.ค.) คาตานะ Yume / กีตาร์: จังหวะเดิม (เดิมเล่น state คาตานะ / ขวาน) แต่เสียงเบาแยก id — state fx_yk_* / fx_gt_* เติมด้วย tools/patch_fx_quiet.py
    'yk': {1: [(0.05, 'yk_kat1')],
           2: [(0.2, 'yk_kat1'), (0.6, 'yk_kat2_2')],
           3: [(0.45, 'yk_kat3')]},
    'gt': {1: [(0.5, 'gt_slish2'), (0.7, 'gt_darknslash3')],
           2: [(0.1, 'gt_slish3')],
           # (21 ต.ค.) ท่าใหม่ของผู้ใช้: ไม้ 3 = หมุนตัวฟันรอบตัว — ไม่ฟาดพื้นแบบขวานแล้ว (เอาเสียง hand ตอนทุบออก)
           #   (21 ต.ค. เช้า) ผู้ใช้ทำท่าช้าลง: หมุน 0.05-0.75 (คลิป 0.75) ครบรอบแรก ~0.44 -> เสียงหวด 0.05 / 0.45
           3: [(0.05, 'gt_slish2'), (0.45, 'gt_slish3')]},
}
# particle ในท่าตี: (อาวุธ, ไม้) -> [(วินาที, ชื่อย่อ particle, locator)]
ATTACK_PARTICLES = {
    ('axe', 3): [(0.875, 'mb_axe_hit3', 'mb_axe_ground')],   # ขวานฟาดถึงพื้นตอนท้ายไม้ 3 (0.9)
    # (21 ต.ค.) กีตาร์ไม้ 3 ท่าใหม่หมุนตัวฟันรอบตัว: เอาฝุ่นทุบพื้นแบบขวานออก -> ลมตามเคียว (tools/build_guitar_fx.py)
    #   วงลม + เส้นลมรอบตัวตลอดช่วงหมุน (locator mb_gt_core กลางตัว) / ละอองลมที่ปลายเคียว 3 ช่วง (mb_gt_tip) / จบท่าลมพุ่งออก 0.3
    #   (21 ต.ค. เช้า) ท่าช้าลง 0.05-0.75: ละอองปลายเคียวทุก 0.15 วิ / ลมพุ่งออกตอนจบหมุน 0.68 (ช่วงปล่อยวงลมอยู่ build_guitar_fx.SPIN)
    ('gt', 3): [(0.05, 'mb_gt_wind_arc', 'mb_gt_core'), (0.05, 'mb_gt_wind_streak', 'mb_gt_core'),
                (0.05, 'mb_gt_wind_trail', 'mb_gt_tip'), (0.2, 'mb_gt_wind_trail', 'mb_gt_tip'),
                (0.35, 'mb_gt_wind_trail', 'mb_gt_tip'), (0.5, 'mb_gt_wind_trail', 'mb_gt_tip'),
                (0.65, 'mb_gt_wind_trail', 'mb_gt_tip'), (0.68, 'mb_gt_wind_gust', 'mb_gt_core')],
}
PARTICLE_MAP = {'mb_axe_hit3': 'mb:axe_normal_attack',
                'mb_gt_wind_arc': 'mb:gt_wind_arc', 'mb_gt_wind_streak': 'mb:gt_wind_streak',
                'mb_gt_wind_trail': 'mb:gt_wind_trail', 'mb_gt_wind_gust': 'mb:gt_wind_gust'}

# ---------- คิวเสียงในท่าสกิล: เลข mb:skill (1-3 ขวาน / 4-6 มีดคู่ / 7-9 คาตานะ) -> [(วินาที, id)] ----------
#  (เสียงที่สกิลมีอยู่แล้วฝั่ง BP ยังเล่นตามเดิม — ผู้ใช้สั่ง "ให้เล่นร่วมด้วย")
SKILL = {
    1: [(0.5, 'slish2'), (0.6, 'darknslash3')],
    # 3: ขวานสกิล 3 — ผู้ใช้สั่งเอาออก (18 ก.ย. ค่ำ) ไม่มีเสียงเพิ่ม (เสียง mb.axe3 ฝั่ง BP ยังอยู่)
    7: [(0.6, 'kat0916'), (1.0, 'katdash'), (1.55, 'kat1')],
    8: [(0.2, 'kat1'), (0.6, 'kat2_2')],
    9: [(0.5, 'kat_slish2'), (2.0, 'sheathe')],
    # (2 ต.ค.) หอกสกิล 3 (mb:skill 12): ย้ายจากสคริปต์ (sfx mb.ds.ult) มาเล่นผ่านเลเยอร์นี้
    #   (2 ต.ค. ค่ำ) ไฟล์ใหม่ทำตามเวลาท่าทั้งท่า (ชาร์จ 0.2-1.9 / ระเบิด 2.0) ผู้ใช้: "อันนี้เล่นได้เลย" -> เล่นตั้งแต่วิ 0
    12: [(0.0, 'ds_s3')],
    # (4 ต.ค.) คาตานะ Yume (mb:skill 13-15): เสียงทั้งท่าเล่นตั้งแต่วิ 0 — จังหวะในสคริปต์ (skill_ykatana.js) ตั้งตามจุดดังของไฟล์
    13: [(0.0, 'yk_s1')],
    14: [(0.0, 'yk_s2')],
    15: [(0.0, 'yk_s3')],
    # (19 ต.ค. ดึก) เคียวกีต้า 19-21 / ดาบ Gothic (ดาบหมู) 22-24 / โล่ Aegis (โล่แดง) 25-27 — เสียงทั้งท่าจากวิ 0
    #   โล่สกิล 3: เสียงระเบิด = skill_shield.js CFG.s3.explodeAt (แก้ท่าแล้วจังหวะเปลี่ยน แก้ทั้งสองที่)
    #   (21 ต.ค. 20:45) ท่าใหม่: ชาร์จ sh_s3 ที่ 0.7 / ระเบิด sh_boom ที่ 2.15 — แถว 27 เขียนโดย tools/shield_s3_fx.py (ตาราง T)
    # (20 ต.ค.) ผู้ใช้: "ส่วนกีต้า เอาเสียงเดิมกลับมาหน่อย ไม่ต้องใช้เสียงใหม่" -> ไม่มีคิว (เสียงโน้ตเดิมใน skill_guitar.js)
    19: [(0.0, 'gt_s1')],
    20: [(0.0, 'gt_s2')],
    21: [(0.0, 'gt_s3')],
    22: [(0.0, 'gs_s1')],
    23: [(0.0, 'gs_s2')],
    24: [(0.0, 'gs_s3')],
    25: [(0.0, 'sh_s1')],
    26: [(0.0, 'sh_s2')],
    27: [(0.7, 'sh_s3'), (2.15, 'sh_boom')],
}

TAIL = 0.15   # คลิป fx ยาวกว่าคลิปจริงเท่านี้ เผื่อคีย์ที่อยู่ท้ายคลิปพอดี (เช่น hand.ogg ที่ 0.9 ของคลิป 0.9)

WEAPON = {  # อาวุธ -> (ตัวแปรถือ, ไฟล์คลิปตี, ชื่อคลิป, ไฟล์คลิปเก็บท่าไม่ใช้)
    'axe': ('v.mb_hold_axe',    'Axe-Attack-EpicFight.animation.json',    'Normal-Attack-Axe-%d'),
    'dag': ('v.mb_hold_dagger', 'Dagger-Attack-EpicFight.animation.json', 'Normal-Attack-Dagger-%d'),
    # หอกต่อสายแบบคาตานะ (v.mb_hold_sword เป็นจริงตอนถือหอกด้วย) -> คาตานะต้องตัดหอกออก ไม่งั้นเสียงคาตานะดังซ้อน
    #   (4 ต.ค.) เคียว Yume Shirokane ต่อสายแบบคาตานะเหมือนกัน -> ตัดออกด้วย (คาตานะ Yume = คาตานะ ใช้เสียงคาตานะ)
    'kat': ('(v.mb_hold_sword && !v.mb_hold_spear && !v.mb_hold_scythe)', '1-Nomal-Attack-EpicFight.animation.json', 'Normal-Attack-Sword-%d'),
    'spear': ('v.mb_hold_spear', 'Spear-Attack-EpicFight.animation.json', 'Normal-Attack-Spear-%d'),
    'yk': ('v.mb_hold_ykatana', 'YKatana-Nomal-Attack-EpicFight.animation.json', 'Normal-Attack-YKatana-%d'),
    'gt': ('v.mb_hold_guitar', 'Guitar-Attack-EpicFight.animation.json', 'Normal-Attack-Guitar-%d'),
}
SKILL_CLIP = {1: 'Skill-Axe-1', 2: 'Skill-Axe-2', 3: 'Skill-Axe-3', 4: 'Skill-Dagger-1', 5: 'Skill-Dagger-2',
              6: 'Skill-Dagger-3', 7: 'Skill-Katana-1', 8: 'Skill-Katana-2', 9: 'Skill-Katana-3',
              10: 'Skill-Spear-1', 11: 'Skill-Spear-2', 12: 'Skill-Spear-3',
              13: 'Skill-YKatana-1', 14: 'Skill-YKatana-2', 15: 'Skill-YKatana-3',   # (5 ต.ค.) เคียวไม่มีสกิลแล้ว (16-18 ถอด)
              19: 'Skill-Guitar-1', 20: 'Skill-Guitar-2', 21: 'Skill-Guitar-3',
              22: 'Skill-Gothic-1', 23: 'Skill-Gothic-2', 24: 'Skill-Gothic-3',
              25: 'Skill-Shield-1', 26: 'Skill-Shield-2', 27: 'Skill-Shield-3'}


def rd(p): return open(p, encoding='utf-8').read()
def wr(p, s): open(p, 'w', encoding='utf-8', newline='\n').write(s)


def clip_len(file, name):
    a = jsonc.load(RP + 'animations/' + file)['animations']
    return a['animation.player_Epic_Fight.' + name]['animation_length']


# ================= 1) ไฟล์เสียง =================
SND_EXT = ('.ogg', '.wav')   # นามสกุลที่เกมอ่าน (ชื่อใน sound_definitions ไม่มีนามสกุล -> ชื่อเดียวห้ามมีสองนามสกุล)


def snd_file(dst):
    return next((SND_DST + dst + e for e in SND_EXT if os.path.exists(SND_DST + dst + e)), None)


def to_wav(s, d):
    """(2 ต.ค.) mp3 -> wav 16-bit ด้วย PyAV — เครื่องนี้ไม่มี ffmpeg/libvorbis และตัวเข้ารหัส vorbis ของ PyAV เสียงเพี้ยน (SNR ~8dB)
    wav ไม่เสียคุณภาพ ช่องเสียง/sample rate ตามต้นทาง"""
    import av
    src = av.open(s)
    st = src.streams.audio[0]
    rate, layout = st.rate, st.layout.name
    rs = av.AudioResampler(format='s16', layout=layout, rate=rate)
    out = av.open(d, 'w', format='wav')
    o = out.add_stream('pcm_s16le', rate=rate, layout=layout)
    for fr in list(src.decode(st)) + [None]:
        for f2 in rs.resample(fr):
            f2.pts = None
            for pk in o.encode(f2):
                out.mux(pk)
    for pk in o.encode(None):
        out.mux(pk)
    out.close()
    src.close()


os.makedirs(SND_DST, exist_ok=True)
for sid, (src, dst, vol) in SOUNDS.items():
    s = SND_SRC + src
    cur = snd_file(dst)
    if not os.path.exists(s):
        if cur:                    # (2 ต.ค.) ต้นทางชุดเก่าอยู่ที่ "Epic Fight - backup start/Sound" — ในแพ็กมีแล้วก็ใช้ของเดิม
            continue
        sys.exit('ไม่มีไฟล์เสียง %s' % s)
    if cur and os.path.getmtime(cur) >= os.path.getmtime(s):
        continue
    if s.lower().endswith('.ogg'):
        d = SND_DST + dst + '.ogg'
        shutil.copy2(s, d)
        print('คัดลอก %s -> %s' % (src, d))
    else:
        d = SND_DST + dst + '.wav'
        to_wav(s, d)
        print('แปลง %s -> %s' % (src, d))
    for e in SND_EXT:
        if SND_DST + dst + e != d and os.path.exists(SND_DST + dst + e):
            os.remove(SND_DST + dst + e)

# sound_definitions: เติม/ทับเฉพาะ mb.s.*
sd_p = RP + 'sounds/sound_definitions.json'
sd = json.load(open(sd_p, encoding='utf-8'))
for k in [k for k in sd['sound_definitions'] if k.startswith('mb.s.')]:
    del sd['sound_definitions'][k]
for sid, (src, dst, vol) in SOUNDS.items():
    sd['sound_definitions']['mb.s.' + sid] = {
        'category': 'player', 'max_distance': 24.0, '__use_legacy_max_distance': True,
        'sounds': [{'name': _pp.ref_sound('sounds/mb/' + dst), 'volume': vol, 'load_on_low_memory': True}]}   # (20 ต.ค.) โฟลเดอร์ย่อยตามอาวุธ
wr(sd_p, json.dumps(sd, ensure_ascii=False, indent=2) + '\n')

# ================= 2) คลิป fx =================
def events(cues, key):
    out = {}
    for t, *rest in cues:
        k = ('%.4f' % t).rstrip('0').rstrip('.')
        if '.' not in k: k += '.0'
        ev = {'effect': 'mb_' + rest[0]} if key == 'sound_effects' else {'effect': rest[0], 'locator': rest[1]}
        if k in out:
            if not isinstance(out[k], list): out[k] = [out[k]]
            out[k].append(ev)
        else:
            out[k] = ev
    return out


clips = {}
states = {}   # ชื่อ state -> dict(clip, cond_enter, weapon, hit/skill, length)
for w, hits in ATTACK.items():
    hold, file, pat = WEAPON[w]
    for h in sorted(hits, key=lambda x: (isinstance(x, str), x)):
        cues = hits[h]
        if h == 'draw':
            L = 0.3   # v.mb_atk_len_d (คลิป Normal-Attack-Sword-1-2 = 0.2 แต่ตัวคุมท่าใช้ 0.3)
            no = 9
        else:
            L = clip_len(file, pat % h)
            no = h
        parts = ATTACK_PARTICLES.get((w, h), [])
        last = max([t for t, *_ in cues] + [t for t, *_ in parts] + [L])
        name = 'fx_%s_%s' % (w, h)
        clip = {'animation_length': round(last + TAIL, 4)}
        if cues: clip['sound_effects'] = events(cues, 'sound_effects')
        if parts: clip['particle_effects'] = events(parts, 'particle_effects')
        clips[name] = clip
        states[name] = dict(kind='attack', w=w, hold=hold, no=no, L=clip['animation_length'])
for n, cues in sorted(SKILL.items()):
    L = clip_len('Skill-EpicFight.animation.json', SKILL_CLIP[n])
    last = max([t for t, *_ in cues] + [L])
    name = 'fx_skill_%d' % n
    clips[name] = {'animation_length': round(last + TAIL, 4), 'sound_effects': events(cues, 'sound_effects')}
    states[name] = dict(kind='skill', no=n, L=clips[name]['animation_length'])

anim = {'format_version': '1.8.0', 'animations': {'animation.mb.' + k: v for k, v in clips.items()}}
wr(RP + 'animations/mb_fx.animation.json',
   '// สร้างโดย tools/build_fx.py — ห้ามแก้มือ (แก้ตาราง ATTACK/SKILL/SOUNDS ในสคริปต์แล้วรันใหม่)\n'
   '// คลิป "เอฟเฟกต์" ไม่มี bone มีแต่คีย์ sound_effects / particle_effects — เวลา = วินาทีในคลิปตี/สกิลของผู้ใช้\n'
   '// ชื่อย่อเสียง mb_<id> -> sound_effects ใน player.entity.json -> mb.s.<id> ใน sound_definitions.json\n'
   + json.dumps(anim, ensure_ascii=False, indent='\t') + '\n')

# ================= 3) controller =================
def attack_transitions(name, st):
    tr = []
    # สกิลตัดท่าตีได้เสมอ -> ไป state สกิลที่มีคิว (ที่เหลือ off)
    for sn, ss in states.items():
        if ss['kind'] == 'skill':
            tr.append({sn: 'v.mb_skill == %d.0' % ss['no']})
    # ต่อคอมโบเข้าไม้อื่นของอาวุธเดียวกัน (รวมชักฟัน 9)
    for sn, ss in states.items():
        if ss['kind'] == 'attack' and ss['w'] == st['w'] and sn != name:
            tr.append({sn: '%s && v.mb_atk_no == %d.0' % (ss['hold'], ss['no'])})
    # ตีไม้เดิมซ้ำ (ผ่านท่าเก็บท่า/ยืนแล้วกลับมาไม้เดิม): ตัวคุมท่าเข้า state ใหม่หลังเราเริ่ม -> ออกไป off แล้วเข้าใหม่เฟรมถัดไป
    tr.append({'off': 'v.mb_atk_no == %d.0 && v.mb_st > v.mb_fx_st' % st['no']})
    # ยกเลิก/จบ: วางอาวุธ / สกิล / โดนตี / ไม้ถูกตัดเข้าไม้อื่น (ไม่ใช่จบปกติ = 0 ปล่อยให้เล่นหางคลิป) / ครบเวลา
    tr.append({'off': '!%s || v.mb_skill > 0.0 || v.mb_hurt_t > v.mb_fx_st || (v.mb_atk_no != %d.0 && v.mb_atk_no != 0.0) || q.life_time - v.mb_fx_st >= %s'
               % (st['hold'], st['no'], st['L'])})
    return tr


ctrl_states = {'init': {'transitions': [{'off': '1.0'}]}}
off_tr = []
for sn, ss in states.items():
    if ss['kind'] == 'attack':
        off_tr.append({sn: '%s && v.mb_atk_no == %d.0' % (ss['hold'], ss['no'])})
for sn, ss in states.items():
    if ss['kind'] == 'skill':
        off_tr.append({sn: 'v.mb_skill == %d.0' % ss['no']})
ctrl_states['off'] = {'transitions': off_tr}
for sn, ss in states.items():
    st = {'animations': ['mb.' + sn], 'on_entry': ['v.mb_fx_st = q.life_time;']}
    if ss['kind'] == 'attack':
        st['transitions'] = attack_transitions(sn, ss)
    else:
        st['transitions'] = [{'off': 'v.mb_skill != %d.0 || q.life_time - v.mb_fx_st >= %s' % (ss['no'], ss['L'])}]
    ctrl_states[sn] = st

ctrl = {'format_version': '1.10.0', 'animation_controllers': {'controller.animation.mb_fx': {'initial_state': 'init', 'states': ctrl_states}}}
# (2 ต.ค.) ตอนนี้ mb_fx.ac.json สร้างโดย build_player.py (กติกาใหม่: v.mb_in_attack / v.mb_in_skill / v.mb_skill_cur)
#   ห้ามเขียนทับด้วยกติกาเก่าข้างล่าง — state หอกเติมด้วย tools/patch_fx_spear.py แทน
_ac_p = RP + 'animation_controllers/mb_fx.ac.json'
if os.path.exists(_ac_p) and rd(_ac_p).startswith('// สร้างโดย tools/build_player.py'):
    print('mb_fx.ac.json เป็นของ build_player.py -> ไม่เขียนทับ (state หอก: python tools/patch_fx_spear.py)')
    _ac_p = None
if _ac_p: wr(RP + 'animation_controllers/mb_fx.ac.json',
   '// สร้างโดย tools/build_fx.py — ห้ามแก้มือ\n'
   '// เลเยอร์ "เอฟเฟกต์ตามจังหวะท่า": state แยกตาม อาวุธ+ไม้ (v.mb_hold_* + v.mb_atk_no: 1-4 ไม้, 9 = ชักฟันคาตานะ)\n'
   '// และตามเลขสกิล (v.mb_skill) — mb_root เรียกต่อจาก c.mb_body (อ่านตัวแปรที่ state ตีตั้งในเฟรมเดียวกัน)\n'
   '// กติกา: ไม้ถูกตัดเข้าไม้อื่น/โดนตี/สกิล/วางอาวุธ = หยุดทันที; จบไม้ตามปกติ (v.mb_atk_no = 0) ปล่อยให้เล่นหางคลิปจนครบ\n'
   '// (คีย์ที่อยู่ท้ายคลิปพอดี เช่น hand.ogg 0.9/0.9 ถึงได้ยิง); ตีไม้เดิมซ้ำ = v.mb_st ใหม่กว่า v.mb_fx_st -> ออก off แล้วเข้าใหม่\n'
   + json.dumps(ctrl, ensure_ascii=False, indent='\t') + '\n')

# ================= 4) player.entity.json (บล็อกที่มีเครื่องหมายกั้น) =================
ent_p = RP + 'entity/player.entity.json'
e = rd(ent_p)

def replace_block(text, tag, body, anchor_before=None):
    start = '        // >>> %s (สร้างโดย tools/build_fx.py ห้ามแก้มือ)\n' % tag
    end = '        // <<< %s\n' % tag
    block = start + body + end
    pat = re.compile(re.escape(start) + r'.*?' + re.escape(end), re.S)
    if pat.search(text):
        return pat.sub(lambda m: block, text)
    assert anchor_before and text.count(anchor_before) == 1, ('anchor', tag)
    return text.replace(anchor_before, block + anchor_before)

def ensure_map_lines(text, map_name, pairs, anchor_key):
    """(2 ต.ค.) player.entity.json ตอนนี้สร้างโดย build_player.py — ไม่มีเครื่องหมาย >>> mb_fx แล้ว (ห้ามรัน build_player ซ้ำ)
    -> เติมเฉพาะบรรทัด "key": "value" ที่ยังขาด ต่อท้ายบรรทัด anchor_key ใน map นั้น (ส่วนอื่นเหมือนเดิมทุกตัวอักษร)"""
    m = re.search(r'\n(\s*)"%s": \{\n' % re.escape(map_name), text)
    assert m, ('ไม่เจอ map', map_name)
    start = m.end()
    end = text.index('\n' + m.group(1) + '}', start)
    body = text[start:end]
    ind = m.group(1) + '  '
    add = [(k, v) for k, v in pairs if '"%s":' % k not in body]
    if not add:
        return text, 0
    line = re.search(r'^\s*"%s": "[^"]*"(,?)$' % re.escape(anchor_key), body, re.M)
    assert line, ('ไม่เจอบรรทัด anchor', anchor_key)
    new = ''.join(',\n%s"%s": "%s"' % (ind, k, v) for k, v in add)
    if line.group(1):                      # anchor มี , ต่อท้ายอยู่แล้ว (ไม่ใช่ตัวสุดท้าย)
        ins = line.end() - 1
        body = body[:ins] + new + ',' + body[ins + 1:]
    else:
        body = body[:line.end()] + new + body[line.end():]
    return text[:start] + body + text[end:], len(add)


MARKED = '>>> mb_fx aliases' in e
alias_body = ''.join('        "mb.%s": "animation.mb.%s",\n' % (k, k) for k in clips)
if MARKED:
    e = replace_block(e, 'mb_fx aliases', alias_body, anchor_before='        "mb.head_look": "animation.mb.head_look",\n')
else:
    e, n1 = ensure_map_lines(e, 'animations', [('mb.' + k, 'animation.mb.' + k) for k in clips], 'mb.fx_skill_9')
    e, n2 = ensure_map_lines(e, 'sound_effects', [('mb_' + k, 'mb.s.' + k) for k in SOUNDS], 'mb_slish3')
    # (21 ต.ค.) ชื่อย่อ particle ใหม่ (ลมกีตาร์ไม้ 3) — เดิมโหมดนี้ไม่เติม particle_effects
    e, n3 = ensure_map_lines(e, 'particle_effects', list(PARTICLE_MAP.items()), 'mb_axe_hit3')
    print('player.entity.json (ไม่มีเครื่องหมาย mb_fx): เติม alias %d + เสียง %d + particle %d บรรทัด' % (n1, n2, n3))

maps = '      "particle_effects": {\n' + ',\n'.join('        "%s": "%s"' % (k, v) for k, v in PARTICLE_MAP.items()) + '\n      },\n'
maps += '      "sound_effects": {\n' + ',\n'.join('        "mb_%s": "mb.s.%s"' % (k, k) for k in SOUNDS) + '\n      },\n'
maps = maps.replace('      "', '      "')  # ระดับย่อหน้าเดียวกับ scripts
start2 = '      // >>> mb_fx maps (สร้างโดย tools/build_fx.py ห้ามแก้มือ) — ชื่อย่อที่คลิป mb.fx_* ใช้ -> particle/เสียงจริง\n'
end2 = '      // <<< mb_fx maps\n'
pat2 = re.compile(re.escape(start2) + r'.*?' + re.escape(end2), re.S)
if not MARKED:
    pass                                   # ทำไปแล้วข้างบน (ensure_map_lines)
elif pat2.search(e):
    e = pat2.sub(lambda m: start2 + maps + end2, e)
else:
    old = '''      // (18 ก.ย.) particle ที่อนิเมชั่นยิงได้ (ชื่อย่อ -> particle จริงใน RP/particles) — คลิป mb.fx_* ใน animations/mb_fx.animation.json
      "particle_effects": {
        "mb_axe_hit3": "mb:axe_normal_attack"
      },
'''
    assert e.count(old) == 1, 'particle_effects anchor'
    e = e.replace(old, start2 + maps + end2)
# alias เก่าของรอบแรก (ถ้ายังอยู่)
e = e.replace('        // (18 ก.ย.) เลเยอร์ยิง particle ตามจังหวะท่า (ไม่มี bone) — ตอนนี้: จบไม้ 3 ของขวาน\n        "c.mb_fx": "controller.animation.mb_fx",\n        "mb.fx_axe_hit3": "animation.mb.fx_axe_hit3",\n',
              '        // (18 ก.ย.) เลเยอร์ยิงเสียง/particle ตามจังหวะท่า (ไม่มี bone) — คลิป mb.fx_* สร้างโดย tools/build_fx.py\n        "c.mb_fx": "controller.animation.mb_fx",\n')
assert '"c.mb_fx": "controller.animation.mb_fx"' in e
assert '"c.mb_fx"' in e and all('"mb.%s"' % k in e for k in clips) and all('"mb_%s"' % k in e for k in SOUNDS)
wr(ent_p, e)
jsonc.load(ent_p); jsonc.load(RP + 'animations/mb_fx.animation.json'); jsonc.load(RP + 'animation_controllers/mb_fx.ac.json')

# ตรวจว่าไฟล์เสียงมีจริงทุกตัว
for k, v in sd['sound_definitions'].items():
    for snd in v['sounds']:
        name = snd if isinstance(snd, str) else snd['name']   # (8 ต.ค.) เขียนเป็นข้อความเฉย ๆ ก็ได้ (เช่น mb.demon_spell)
        f = [RP + name + e for e in SND_EXT if os.path.exists(RP + name + e)]
        assert len(f) == 1, ('ไฟล์เสียงไม่มี หรือมีหลายนามสกุล', name, f)
print('fx ok: %d คลิป (ตี %d / สกิล %d), เสียง %d ตัว' % (len(clips), sum(1 for s in states.values() if s['kind'] == 'attack'),
      sum(1 for s in states.values() if s['kind'] == 'skill'), len(SOUNDS)))
