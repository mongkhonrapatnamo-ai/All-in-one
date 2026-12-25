# -*- coding: utf-8 -*-
# สร้าง attachable ให้ไอเทม vanilla ที่เอนจินวาดเป็น "สไปรต์แบน"
#
# ทำไมต้องทำ: ไอเทมที่ไม่มี attachable เอนจินจะวาดเองด้วยตัววาดภายใน
# ซึ่งไม่สนใจกระดูกของโมเดลเรา -> ถืออาวุธแล้วมันลอยอยู่กับที่ ไม่ตามแขน Epic Fight
# ส่วนธนู/หน้าไม้/สามง่าม/โล่ "มี" attachable ของ vanilla อยู่แล้ว -> ตำแหน่งถูก
# (ผู้เล่นยืนยันเองว่าธนูอยู่ถูกที่)
#
# วิธีแก้: ทำ attachable ให้ไอเทมพวกนี้ โดยลอกโครงจากของ vanilla เป๊ะ ๆ
#   - กระดูกผูกด้วย  binding: q.item_slot_to_bone_name(c.item_slot)   (เหมือน geometry.spear / crossbow)
#     -> เกาะกระดูก rightItem/leftItem ของโมเดลที่กำลังวาดอยู่ ทั้งโหมด combat และโหมดปกติ
#   - เนื้อโมเดลใช้ texture_meshes = เอนจินปั้นไอคอน 2 มิติให้เป็นโมเดล 3 มิติให้เอง
#     -> ได้ "โมเดลแทนที่" ของทุกไอเทมโดยไม่ต้องปั้นเองทีละชิ้น และหน้าตาตรงกับไอเทมจริง
#
# ทุกไฟล์ใช้ geometry + animation ตัวเดียวกันหมด แก้ตำแหน่งที่เดียวจบ

import json, os, re
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)

SAMP = 'E:/bedrock-samples-v1.26.40.27-preview-full/'
PROJ = _pp.pack_str('E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/')
OUT  = PROJ + 'RP/attachables/'

def rd(p):
    s = open(p, encoding='utf-8-sig').read()
    s = re.sub(r'^\s*//[^\n]*', '', s, flags=re.M)
    return json.loads(s)

item_ids = set(i['name'].replace('minecraft:', '')
               for i in rd(SAMP+'metadata/vanilladata_modules/mojang-items.json')['data_items'])
blocks   = set(b['name'].replace('minecraft:', '')
               for b in rd(SAMP+'metadata/vanilladata_modules/mojang-blocks.json')['data_items'])
tex      = rd(SAMP+'resource_pack/textures/item_texture.json')['texture_data']
TEXDIR   = SAMP + 'resource_pack/'

def tex_exists(path):        # path เช่น textures/items/iron_sword
    return os.path.exists(TEXDIR + path + '.png') or os.path.exists(TEXDIR + path + '.tga')

# ---------- 1) เครื่องมือ/อาวุธ : คีย์เท็กซ์เจอร์ไม่ตรงกับชื่อไอเทม ----------
#   minecraft:wooden_sword -> textures/items/wood_sword
#   minecraft:golden_sword -> textures/items/gold_sword
MATS = [('wooden', 'wood'), ('stone', 'stone'), ('iron', 'iron'),
        ('golden', 'gold'), ('diamond', 'diamond'), ('netherite', 'netherite'),
        ('copper', 'copper')]
TOOLS = ['sword', 'axe', 'pickaxe', 'shovel', 'hoe']

pairs = []          # (item id, texture path)
for t in TOOLS:
    for idm, texm in MATS:
        pairs.append((idm + '_' + t, 'textures/items/' + texm + '_' + t))

# ---------- 1b) หอก vanilla (มาใน 1.26) ----------
#  หอกมี attachable ของเอนจินอยู่แล้ว แต่มันผูกกระดูกแบบ "ไม่ระบุ binding"
#  = ไปอ่าน bone rightitem จาก geometry ที่ประกาศเป็น "default" ใน player.entity.json
#  ซึ่งของเราคือ geometry.mb_player_body ที่ *ไม่ได้ถูกวาดในมุมมองที่ 1*
#  -> กระดูกค้าง bind pose แล้ว animation.spear.held_first_person ถอยหอกไปอีก 27 หน่วย
#  = หอกลอยใหญ่เต็มจอ (ผู้ใช้ส่งรูปมายืนยัน 12 ก.ย.)
#  ทำ attachable ของเราทับ เพราะของเราระบุ binding ไปที่โมเดลที่กำลังวาดจริง
#  เท็กซ์เจอร์หอกอยู่ใน subfolder ของตัวเอง (textures/items/spear/wood_spear)
# 13 ก.ย. — ปิดไว้แล้ว: แพ็กสำรอง "Epic Fight - backup - 3" ที่หอกปกติดี ไม่มี attachable ของเรา
# ตัวจริงที่ทำหอกพังคือ "ลำดับ render controller" ไม่ใช่เรื่อง attachable
# (ดูคำอธิบายในลิสต์ render_controllers ของ player.entity.json)
# อยากลองใหม่ค่อยเอาคอมเมนต์ออก
# for idm, texm in MATS:
#     pairs.append((idm + '_spear', 'textures/items/spear/' + texm + '_spear'))

# ---------- 2) ไอเทมไอคอนแบนอื่น ๆ ที่ชื่อตรงกับคีย์เท็กซ์เจอร์ ----------
# ไม่แตะของที่เอนจิน/vanilla มีวิธีวาดพิเศษอยู่แล้ว ไม่งั้นจะพังของที่ปกติดี
SKIP_EXACT = {
    'bow', 'crossbow', 'trident', 'shield', 'elytra',        # มี attachable ของ vanilla แล้ว
    'arrow',                                                  # ลูกธนู: เอนจินวาดเองทั้งตอนอยู่บนคันธนูและตอนลอยอยู่
                                                              # (ผู้ใช้เจอว่าลูกธนูที่ยิงออกไปหน้าตาผิด 13 ก.ย.)
    'turtle_helmet', 'wolf_armor',                            # ชุดเกราะ
    'armor_stand', 'end_crystal', 'painting',                 # วางแล้วเป็นเอนทิตี
    'bundle', 'goat_horn', 'spyglass', 'recovery_compass',    # มีอนิเมชั่น/ฟลิปบุ๊กของตัวเอง
    'compass', 'clock',
    # 18 ก.ย. ผู้ใช้เจอโมเดลเพี้ยน + log "unknown variable context.is_first_person": ไอเทมที่ถูก "ขว้าง" (snowball/ender_pearl
    # เป็นเอนทิตีลูกกระสุน) หรือ "ตกพื้น/ตกปลา" (cod/salmon) ถูกเอาไปประเมิน attachable ทั้งที่ไม่มีคนถือ
    # ของพวกนี้เป็นไอเทมแบนที่ attachable ไม่มีผลในมืออยู่แล้ว (ดู CLAUDE.md ข้อ 5) -> ตัดทิ้ง
    'snowball', 'ender_pearl', 'cod', 'salmon',
}
SKIP_SUFFIX = ('_sign', '_spear', '_horse_armor', '_nautilus_armor')

for name in sorted(item_ids):
    if name in blocks or name in SKIP_EXACT: continue
    if name.endswith(SKIP_SUFFIX): continue
    e = tex.get(name)
    if not e: continue
    t = e['textures']
    if not isinstance(t, str): continue        # คีย์ที่เป็นลิสต์ = แยกตามวัสดุ จัดการไปแล้วข้างบน
    pairs.append((name, t))

# ---------- 3) ไอเทมที่ชื่อไม่ตรงกับคีย์ แต่ชื่อไฟล์เท็กซ์เจอร์สลับคำกัน ----------
#   beef -> beef_raw, oak_boat -> boat_oak, red_dye -> dye_powder_red, wheat_seeds -> seeds_wheat ...
#   จับคู่แบบ "ชุดคำเท่ากัน" (ไม่สนลำดับ) + คำเสริมที่ชื่อไฟล์ชอบมี (powder/normal/raw)
#   จับได้เฉพาะที่มีไฟล์เดียวตรงเป๊ะเท่านั้น ไม่เดา
done = set(n for n, _ in pairs)
allpaths = set()
for v in tex.values():
    t = v['textures']
    for p in (t if isinstance(t, list) else [t]):
        if isinstance(p, dict): p = p.get('path')
        if p: allpaths.add(p)
byset = {}
for p in allpaths:
    byset.setdefault(frozenset(os.path.basename(p).split('_')), []).append(p)
ALIAS = {'wooden': 'wood', 'golden': 'gold'}
SKIP_SUB = ('spawn_egg', '_boots', '_chestplate', '_helmet', '_leggings', 'potion', '_bucket',
            'banner', 'map', 'compass', 'clock', 'harness')
for name in sorted(item_ids):
    if name in blocks or name in done or name in SKIP_EXACT: continue
    if name.endswith(SKIP_SUFFIX) or any(x in name for x in SKIP_SUB): continue
    toks = frozenset(ALIAS.get(t, t) for t in name.split('_'))
    cands = byset.get(toks)
    if not cands:
        for filler in ('powder', 'normal', 'raw'):
            cands = byset.get(toks | {filler})
            if cands: break
    if cands and len(cands) == 1:
        pairs.append((name, cands[0])); done.add(name)

# ---------- 4) ที่เหลือซึ่งชื่อไฟล์ไม่เกี่ยวกับชื่อไอเทมเลย : ตารางมือ (เช็กไฟล์จริงแล้วทุกตัว) ----------
MANUAL = {
    'golden_apple': 'apple_golden', 'enchanted_golden_apple': 'apple_golden',
    'golden_carrot': 'carrot_golden',
    'melon_slice': 'melon', 'glistering_melon_slice': 'melon_speckled',
    'redstone': 'redstone_dust', 'slime_ball': 'slimeball', 'sugar_cane': 'reeds',
    'totem_of_undying': 'totem', 'fire_charge': 'fireball', 'firework_rocket': 'fireworks',
    'glass_bottle': 'potion_bottle_empty', 'turtle_scute': 'turtle_shell_piece',
    'cod': 'fish_raw', 'cooked_cod': 'fish_cooked', 'tropical_fish': 'fish_clownfish_raw',
    'dark_oak_boat': 'boat_darkoak', 'light_gray_dye': 'dye_powder_silver',
}
for d in ('11', '13', '5', 'blocks', 'cat', 'chirp', 'far', 'mall', 'mellohi',
          'otherside', 'pigstep', 'stal', 'strad', 'wait', 'ward'):
    MANUAL['music_disc_' + d] = 'record_' + d
for name, texname in MANUAL.items():
    if name not in done and name not in SKIP_EXACT:      # (21 ต.ค.) cod อยู่ในตารางนี้ด้วย แต่ตั้งใจตัดทิ้ง (18 ก.ย.)
        pairs.append((name, 'textures/items/' + texname)); done.add(name)

# ---------- 5) (21 ต.ค.) เบ็ดตกปลา + ไม้ล่อ: ถือแบบดาบ แต่ลายพลิกตามแนวด้าม ----------
#  ผู้ใช้: "ทำโมเดลเบ็ดตกปลาให้อยู่ตรงแขนเหมือนดาบให้หน่อย แล้วก็เบ็ดตกปลาชนิดอื่นมันกลับด้านกันด้วย"
#  - เบ็ดตกปลา: ลายเป็นลิสต์ (uncast / cast) -> ข้อ 2 ข้ามไป = เอนจินวาดเองตามมือแบบเกม ไม่ตามแขน Epic Fight (ลอยห่างแขน)
#  - ไม้ล่อหมู/สไตรเดอร์ ใช้ท่าดาบอยู่แล้ว แต่เกมวาดของตระกูลเบ็ดแบบ "กลับลาย" (mirrored art) -> ของเราเลยกลับด้านกับของเกม
#  -> ทั้ง 3 ชิ้นใช้ attachable ท่าดาบเดียวกัน + ลายสำเนาที่พลิกตามแนวด้าม (ด้ามซ้ายล่าง-ปลายขวาบนอยู่ที่เดิม สาย/เหยื่อย้ายไปอีกฝั่ง)
#     ลายพลิกเขียนลง RP/textures/items/mb_rod/ (สร้างจากลายของเกมทุกครั้งที่รัน) / เบ็ดใช้ลาย uncast ตลอด (เส้นเอ็นเกมวาดเองจากมือแบบเกม)
ROD = {'fishing_rod': 'fishing_rod_uncast', 'carrot_on_a_stick': 'carrot_on_a_stick',
       'warped_fungus_on_a_stick': 'warped_fungus_on_a_stick'}
ROD_DIR = PROJ + 'RP/textures/items/mb_rod/'
pairs = [(n, p) for n, p in pairs if n not in ROD]
for name, texname in ROD.items():
    pairs.append((name, 'textures/items/mb_rod/' + texname))


def make_rod_textures():
    from PIL import Image
    os.makedirs(ROD_DIR, exist_ok=True)
    for texname in ROD.values():
        src = TEXDIR + 'textures/items/' + texname + '.png'
        img = Image.open(src).convert('RGBA').transpose(Image.Transpose.TRANSVERSE)   # พลิกตามเส้นทแยงด้าม (ซ้ายล่าง-ขวาบน)
        img.save(ROD_DIR + texname + '.png')


make_rod_textures()


def tex_exists_any(path):
    return tex_exists(path) or os.path.exists(PROJ + 'RP/' + path + '.png')


# ---------- ตรวจก่อนเขียน : ไอเทมมีจริง + ไฟล์เท็กซ์เจอร์มีจริง ----------
good, bad_id, bad_tex = [], [], []
for name, path in pairs:
    if name not in item_ids: bad_id.append(name); continue
    if not tex_exists_any(path): bad_tex.append((name, path)); continue
    good.append((name, path))

TPL = '''{
  "format_version": "1.10.0",
  "minecraft:attachable": {
    "description": {
      "identifier": "minecraft:%s",
      // จำกัดให้ทำงานเฉพาะตอน "ผู้เล่น" ถืออยู่ (แพตเทิร์นเดียวกับเกราะ .player.json ของเกม)
      // ไม่มีบรรทัดนี้ -> เอนทิตีอื่นที่ไม่ใช่ผู้เล่น (เช่นลูกบอลหิมะที่ถูกขว้างออกไป)
      // ก็ถูกเอาไปประเมิน c.is_first_person ด้วย แล้ว log ขึ้น
      //   "unhandled request for unknown variable 'context.is_first_person'" รัว ๆ
      // (ผู้ใช้ส่ง log มา 13 ก.ย. — เจอกับ mb_item_snowball.json)
      "item": { "minecraft:%s": "query.owner_identifier == 'minecraft:player'" },
      "materials": {
        "default": "entity_alphatest",
        "enchanted": "entity_alphatest_glint"
      },
      "textures": {
        "default": "%s",
        "enchanted": "textures/misc/enchanted_item_glint"
      },
      "geometry": {
        "default": "geometry.mb_held_item",
        "first_person": "geometry.mb_held_item_fp"
      },
      "animations": {
        "hold_fp": "animation.mb.held_item_fp",
        "hold_tp": "animation.mb.held_item_tp"
      },
      "scripts": {
        "animate": [
          { "hold_fp": "c.is_first_person" },
          { "hold_tp": "!c.is_first_person" }
        ]
      },
      "render_controllers": [ "controller.render.mb_held_item" ]
    }
  }
}
'''

# ลบไฟล์ที่รอบนี้สร้างเองของรอบก่อน จะได้ไม่มีของค้าง
# (20 ต.ค.) attachable ของทั่วไปอยู่ RP/attachables/items/ แล้ว (tools/packpaths.py) — ล้างทั้งชั้นบนและในโฟลเดอร์ย่อย
for _d in (OUT, OUT + 'items/'):
    if not os.path.isdir(_d):
        continue
    for f in os.listdir(_d):
        if f.startswith('mb_item_') or f.startswith('mb_hide_'):
            os.remove(_d + f)

for name, path in good:
    open(OUT + 'mb_item_' + name + '.json', 'w', encoding='utf-8').write(TPL % (name, name, path))

print('เขียน attachable %d ไฟล์' % len(good))
if bad_id:  print('!! ไม่มีไอเทมนี้ในเกม : ' + ' '.join(bad_id))
if bad_tex: print('!! ไม่เจอไฟล์เท็กซ์เจอร์ : ' + ' '.join('%s(%s)' % p for p in bad_tex))
tools_done = [n for n, _ in good if any(n.endswith('_' + t) for t in TOOLS)]
print('  - เครื่องมือ/อาวุธ %d ชิ้น' % len(tools_done))
print('  - ไอเทมไอคอนอื่น ๆ %d ชิ้น' % (len(good) - len(tools_done)))
