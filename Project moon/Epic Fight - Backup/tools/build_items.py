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

SAMP = 'D:/bedrock-samples-v1.26.40.27-preview-full/'
PROJ = 'D:/Project moon/Epic Fight/Epic Fight/'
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

# ---------- 2) ไอเทมไอคอนแบนอื่น ๆ ที่ชื่อตรงกับคีย์เท็กซ์เจอร์ ----------
# ไม่แตะของที่เอนจิน/vanilla มีวิธีวาดพิเศษอยู่แล้ว ไม่งั้นจะพังของที่ปกติดี
SKIP_EXACT = {
    'bow', 'crossbow', 'trident', 'shield', 'elytra',        # มี attachable ของ vanilla แล้ว
    'turtle_helmet', 'wolf_armor',                            # ชุดเกราะ
    'armor_stand', 'end_crystal', 'painting',                 # วางแล้วเป็นเอนทิตี
    'bundle', 'goat_horn', 'spyglass', 'recovery_compass',    # มีอนิเมชั่น/ฟลิปบุ๊กของตัวเอง
    'compass', 'clock',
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
    if name not in done:
        pairs.append((name, 'textures/items/' + texname)); done.add(name)

# ---------- ตรวจก่อนเขียน : ไอเทมมีจริง + ไฟล์เท็กซ์เจอร์มีจริง ----------
good, bad_id, bad_tex = [], [], []
for name, path in pairs:
    if name not in item_ids: bad_id.append(name); continue
    if not tex_exists(path): bad_tex.append((name, path)); continue
    good.append((name, path))

TPL = '''{
  "format_version": "1.10.0",
  "minecraft:attachable": {
    "description": {
      "identifier": "minecraft:%s",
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
for f in os.listdir(OUT):
    if f.startswith('mb_item_') or f.startswith('mb_hide_'):
        os.remove(OUT + f)

for name, path in good:
    open(OUT + 'mb_item_' + name + '.json', 'w', encoding='utf-8').write(TPL % (name, path))

print('เขียน attachable %d ไฟล์' % len(good))
if bad_id:  print('!! ไม่มีไอเทมนี้ในเกม : ' + ' '.join(bad_id))
if bad_tex: print('!! ไม่เจอไฟล์เท็กซ์เจอร์ : ' + ' '.join('%s(%s)' % p for p in bad_tex))
tools_done = [n for n, _ in good if any(n.endswith('_' + t) for t in TOOLS)]
print('  - เครื่องมือ/อาวุธ %d ชิ้น' % len(tools_done))
print('  - ไอเทมไอคอนอื่น ๆ %d ชิ้น' % (len(good) - len(tools_done)))
