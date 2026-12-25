# -*- coding: utf-8 -*-
"""
สร้าง RP/entity/player.entity.json ของแพ็ก = ไฟล์ของเกม + ของเราต่อท้าย

ทำไมต้อง "สร้าง" ไม่ใช่เขียนเอง: ไฟล์นี้แทนของเกมทั้งไฟล์
เกมอัปเดตทีไร alias ใหม่ ๆ จะโผล่มา ถ้าไฟล์เราขาดไป ท่านั้นของเกมจะหายทันที
-> อัปเดตเกมแล้วรันไฟล์นี้ใหม่ ได้ของเกมล่าสุด + ของเราครบ

    python tools/build_player_entity.py
"""
import json, io, os, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = r'D:\bedrock-samples-v1.26.40.27-preview-full\resource_pack\entity\player.entity.json'
OUT = os.path.join(ROOT, 'Epic Fight', 'RP', 'entity', 'player.entity.json')

# ---- ท่าสกิลของเรา (ชื่อ alias -> คลิปที่ tools/build_skill_clips.js สร้างไว้) ----
OUR_ANIMS = collections.OrderedDict([
    ('mb.axe_skill_1', 'animation.mb.axe_skill_1'),
    ('mb.axe_skill_2', 'animation.mb.axe_skill_2'),
    ('mb.axe_skill_3', 'animation.mb.axe_skill_3'),
    ('mb.dagger_skill_1', 'animation.mb.dagger_skill_1'),
    ('mb.dagger_skill_2', 'animation.mb.dagger_skill_2'),
    ('mb.dagger_skill_3', 'animation.mb.dagger_skill_3'),
    ('mb.katana_skill_1', 'animation.mb.katana_skill_1'),
    ('mb.katana_skill_2', 'animation.mb.katana_skill_2'),
    ('mb.katana_skill_3', 'animation.mb.katana_skill_3'),
    ('mb.skill_ctrl', 'controller.animation.mb_player_skill'),
])

# ---- ระบบหอกของเกม ----
#  ไฟล์ player.entity.json ของเกมประกาศ alias หอกไว้ แต่ไม่ได้ "ตั้งค่า"
#  variable.melee_spear_equipped ให้ ขณะที่ controller.animation.player.root ของเกมอ่านตัวนี้
#  -> พอไฟล์เราแทนของเกม ตัวแปรจะหาย แล้ว Molang พังทั้งบรรทัด
#     เงื่อนไขท่าตี (attack.positions / attack.rotations / first_person_attack_controller)
#     อยู่ในบรรทัดเดียวกัน = ท่าตี/ท่าขุด หายไปเลย (อาการ "มือค้าง ไม่มีท่าตี")
#  ชุดตัวแปรนี้ยกมาจาก Epic Fight 1 ซึ่งเจอปัญหาเดียวกันและแก้ผ่านมาแล้ว
SPEAR_ITEMS = ("'minecraft:wooden_spear', 'minecraft:stone_spear', 'minecraft:iron_spear', "
               "'minecraft:golden_spear', 'minecraft:diamond_spear', 'minecraft:netherite_spear', "
               "'minecraft:copper_spear'")

SPEAR_GUARDS = [
    "v.fp_melee_spear_attack_attachable_rotation_z = v.fp_melee_spear_attack_attachable_rotation_z ?? 0.0;",
    "v.fp_melee_spear_attack_item_position_x = v.fp_melee_spear_attack_item_position_x ?? 0.0;",
    "v.fp_melee_spear_attack_item_position_y = v.fp_melee_spear_attack_item_position_y ?? 0.0;",
    "v.fp_melee_spear_attack_item_position_z = v.fp_melee_spear_attack_item_position_z ?? 0.0;",
    "v.fp_melee_spear_attack_item_rotation_y = v.fp_melee_spear_attack_item_rotation_y ?? 0.0;",
    "v.fp_melee_spear_attack_item_rotation_z = v.fp_melee_spear_attack_item_rotation_z ?? 0.0;",
    "v.fp_melee_spear_use_attachable_rotation_z = v.fp_melee_spear_use_attachable_rotation_z ?? 0.0;",
    "v.fp_melee_spear_use_item_position_x = v.fp_melee_spear_use_item_position_x ?? 0.0;",
    "v.fp_melee_spear_use_item_position_y = v.fp_melee_spear_use_item_position_y ?? 0.0;",
    "v.fp_melee_spear_use_item_position_z = v.fp_melee_spear_use_item_position_z ?? 0.0;",
    "v.fp_melee_spear_use_item_rotation_y = v.fp_melee_spear_use_item_rotation_y ?? 0.0;",
    "v.fp_melee_spear_use_item_rotation_z = v.fp_melee_spear_use_item_rotation_z ?? 0.0;",
    "v.tp_melee_spear_attack_arm_rotation_x = v.tp_melee_spear_attack_arm_rotation_x ?? 0.0;",
    "v.tp_melee_spear_attack_attachable_position_z = v.tp_melee_spear_attack_attachable_position_z ?? 0.0;",
    "v.tp_melee_spear_attack_item_rotation_x = v.tp_melee_spear_attack_item_rotation_x ?? 0.0;",
    "v.tp_melee_spear_use_arm_rotation_x = v.tp_melee_spear_use_arm_rotation_x ?? 0.0;",
    "v.tp_melee_spear_use_arm_rotation_y = v.tp_melee_spear_use_arm_rotation_y ?? 0.0;",
    "v.tp_melee_spear_use_arm_rotation_z = v.tp_melee_spear_use_arm_rotation_z ?? 0.0;",
    "v.tp_melee_spear_use_attachable_rotation_z = v.tp_melee_spear_use_attachable_rotation_z ?? 0.0;",
    "v.tp_melee_spear_use_item_rotation_x = v.tp_melee_spear_use_item_rotation_x ?? 0.0;",
    "v.tp_melee_spear_base_arm_rotation_x = v.tp_melee_spear_base_arm_rotation_x ?? -30.0;",
]

# ---- initialize: ตั้งค่าเริ่มต้นให้ทุกตัวแปรที่ของเราอ่าน ----
#  สำคัญมาก: pre_animation มีโอกาสพังกลางทางในบาง context (เช่นรูปตัวเล็กในหน้าต่างไอเทม
#  ที่ไม่มี entity จริง -> q.is_item_name_any ฟ้อง "called without a specified entity")
#  ถ้าตั้งค่าไว้ตรงนี้ก่อน ตัวแปรจะยังมีค่าเดิมใช้ต่อได้ ไม่กลายเป็น "unknown variable"
#  ตัวแปรมุมมองที่ 1 ที่ไฟล์ของเกม (เวอร์ชันที่รันอยู่) อ่านแต่ไม่ได้ตั้งค่าให้
#    short_arm_offset_*                = ชดเชยแขนทรง slim (0 = แขนทรงปกติ)
#    first_person_item_rotation_factor = ตัวคูณการเหวี่ยง "ไอเทม" คู่กับ first_person_rotation_factor
#  ไม่มีสองตัวนี้ -> animation.player.first_person.attack_rotation พังทั้งคลิป = แขนมุมมองที่ 1 ไม่เหวี่ยง
FP_VARS = [
    "variable.short_arm_offset_right = 0.0;",
    "variable.short_arm_offset_left = 0.0;",
    "variable.first_person_item_rotation_factor = math.sin((1 - variable.attack_time) * 180.0);",
]

OUR_INIT = [
    "variable.melee_spear_equipped = 0.0;",
    "v.mb_skill = 0.0;",
] + FP_VARS + SPEAR_GUARDS

# ---- ตัวแปรที่ตัวคุมท่าต้องใช้ (ต่อท้าย pre_animation ของเกม) ----
#  v.mb_skill = เลขสกิลที่กำลังเล่น  ฝั่ง BP ส่งมาทาง minecraft:variant (ดู BP/entities/player.json)
#  ทำไมใช้ variant: เป็นช่องเดียวที่ server ตั้งแล้วถึง client ได้ (แบบเดียวกับตู้เสื้อผ้าใน Epic Fight 1)
#  ลำดับสำคัญ: บรรทัดที่ "ไม่เรียก query ที่ต้องมี entity" ต้องมาก่อน
#  เพราะถ้าบรรทัดไหนพัง Molang จะหยุดรันบรรทัดที่เหลือทั้งหมด
OUR_PRE = (FP_VARS + [
    "v.mb_skill = q.variant;",
    "variable.melee_spear_equipped = q.is_item_name_any('slot.weapon.mainhand', 0, %s);" % SPEAR_ITEMS,
] + SPEAR_GUARDS)


def strip_comments(s):
    out, i, n = [], 0, len(s)
    instr = False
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
    desc = d['minecraft:client_entity']['description']

    # 1) ท่าของเรา
    anims = desc.setdefault('animations', collections.OrderedDict())
    for k, v in OUR_ANIMS.items():
        anims[k] = v

    # 2) ตัวแปร + สั่งให้ตัวคุมท่าทำงาน (ต้องอยู่ "หลัง" root ของเกม ของเราถึงจะทับท่าเกมได้)
    scripts = desc.setdefault('scripts', collections.OrderedDict())
    init = scripts.setdefault('initialize', [])
    for line in OUR_INIT:
        if line not in init:
            init.append(line)
    pre = scripts.setdefault('pre_animation', [])
    for line in OUR_PRE:
        if line not in pre:
            pre.append(line)
    animate = scripts.setdefault('animate', [])
    if 'mb.skill_ctrl' not in animate:
        animate.append('mb.skill_ctrl')

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    io.open(OUT, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print('เขียน %s  (alias ของเกม %d + ของเรา %d)' % (
        os.path.relpath(OUT, ROOT), len(anims) - len(OUR_ANIMS), len(OUR_ANIMS)))


if __name__ == '__main__':
    main()
