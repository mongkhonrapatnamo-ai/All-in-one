# -*- coding: utf-8 -*-
"""
ใส่ "จุดเกาะ" ให้โมเดลอาวุธของผู้ใช้ — ไม่แตะรูปทรงหรือตำแหน่งเดิมแม้แต่นิดเดียว

    python tools/build_weapon_models.py

อ่าน   source-models/<w>-epicfight.geo.json    Blockbench export ของผู้ใช้  (ห้ามแก้)
เขียน  Epic Fight/RP/models/entity/weapon-models/<w>-epicfight.geo.json  (ห้ามแก้มือ)
       Epic Fight/RP/animations/mb_weapon_holds.animation.json           (ห้ามแก้มือ)

=============================================================================
กฎข้อเดียวที่สำคัญที่สุด: ห้ามขยับโมเดลของผู้ใช้
=============================================================================
15 ก.ย. เคยลองคำนวณตำแหน่งใหม่เอง / สร้างกระดูกใหม่เอง / ย้ายเมชตาม rig -> เละทั้งสามอาวุธ
สคริปต์นี้จึง **ไม่แตะ pivot / rotation / เมช ของผู้ใช้เลย** ทำแค่สองอย่าง
  1. ใส่ binding ให้กระดูกราก ตามตาราง CFG ข้างล่าง
  2. ถ้าชิ้นในกลุ่มเดียวกันต้องเกาะคนละที่ -> **ก๊อปกระดูกเปล่า (wrapper) ที่คร่อมมันอยู่**
     แล้วแขวนไว้ใต้รากใหม่ ค่าทุกตัวเหมือนเดิมเป๊ะ = ท่าตั้งต้นเหมือนเดิมเป๊ะ ไม่ต้องคำนวณอะไรเลย

ตัวอย่างมีดคู่ (ผู้ใช้ทำไว้เป็น dagger-main > main-dagger-left > main-dagger-1 / main-dagger-body-1)
แต่ main-dagger-1 ต้องไปแขนขวา ส่วน main-dagger-body-1 ต้องอยู่หลังเอว -> แยกเป็นสองสาย
    dagger-main        binding 'rightarm' > main-dagger-left       > main-dagger-1
    dagger-main__b1    binding 'body'     > main-dagger-left__b1   > main-dagger-body-1
กระดูกที่ก๊อปมาไม่มีเมช (เป็นกลุ่มเปล่า) ก๊อปแล้วไม่มีอะไรซ้ำซ้อนโผล่มา

สายแรกของแต่ละอาวุธได้ "ชื่อเดิม" เสมอ เพราะคลิปท่าถือของผู้ใช้สั่งชื่อนั้นอยู่
(axe-main / dagger-main / katana-main / *-offhand*)

=============================================================================
binding ใส่ที่กระดูกรากเท่านั้น
=============================================================================
ยืนยันจากไฟล์จริง — ไฟล์ของเกม (crossbow / spear / shield / trident / spyglass) และ
SYLVANIS AXE ที่ผู้ใช้ให้มาเป็นตัวอย่าง ใส่ binding เฉพาะกระดูกราก ไม่มีไฟล์ไหนใส่ที่ลูก

    SYLVANIS AXE:  bone Body -> binding 'body'          (ชุดสะพายหลัง)
                   bone LeftArm -> binding q.item_slot_to_bone_name(context.item_slot)

พิกัดใน .geo คือพิกัดในกรอบโมเดลผู้เล่น (0 = ใต้เท้า, 24 = ไหล่, +Z = ข้างหลัง)
binding ไม่ย้ายจุดอ้างอิง แค่ทำให้กระดูกขยับตามกระดูกผู้เล่นที่ผูกไว้
-> ผูก 'rightarm' แล้วอาวุธจะแกว่งตามแขนเวลาตี/ขุด ผูก 'body' แล้วจะนิ่งอยู่กับตัว

=============================================================================
!! ชื่อกระดูกใน binding ต้องเป็น "ตัวพิมพ์เล็กล้วน" !!
=============================================================================
15 ก.ย. เขียน 'rightArm' / 'leftArm' (ตามชื่อจริงใน geometry.humanoid ของเกม) -> เกมหาไม่เจอ
ทิ้งไปเงียบ ๆ ผลคือโมเดล "อยู่ถูกที่แต่ไม่ขยับตามแขนเลย"  ('body' รอดเพราะพิมพ์เล็กอยู่แล้ว)
เคยเห็น log บรรทัดนี้มาก่อนตอนอยู่ Epic Fight 2 แต่ยังไม่รู้สาเหตุ:
    "binding expression returned a bone name that doesn't exist"

ยืนยันจากแอดออนที่ใช้งานได้จริงในเครื่อง — ทุกตัวพิมพ์เล็กล้วนหมด
    [RPG]Elemental Weapon/.../armor/void chestplate.geo.json   'rightarm' / 'leftarm' / 'body'
    [RPG]Elemental Weapon/.../armor/magma_boots.geo.json       'rightleg' / 'leftleg'
    [RPG]Elemental Weapon/.../armor/void helmet.geo.json       'head'
    [RPG]Elemental Weapon/.../armor/light_leggings.geo.json    'belt'
    Addon general/Lunaria shawl/RP/models/entity/Shawl .geo.json  'body' / 'arm'
"""
import io, json, os, copy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'source-models')
OUT_GEO = os.path.join(ROOT, 'Epic Fight', 'RP', 'models', 'entity', 'weapon-models')
OUT_ANIM = os.path.join(ROOT, 'Epic Fight', 'RP', 'animations', 'mb_weapon_holds.animation.json')

# =============================================================================
#  ตารางจุดเกาะ — ตามที่ผู้ใช้สั่งไว้ (15 ก.ย.)
# =============================================================================
#  'body'     = ติดอยู่กับตัว/หลังเอว ไม่แกว่งตามแขน
#  'rightarm' = ไปตามแขนขวา      <- ต้องพิมพ์เล็กล้วน ไม่งั้นเกมหาไม่เจอ ทิ้งเงียบ ๆ
#  'leftarm'  = ไปตามแขนซ้าย
#  เรียงลำดับสำคัญ: ตัวแรกของแต่ละอาวุธได้ชื่อกระดูกเดิม (คลิปของผู้ใช้สั่งชื่อนั้น)
#  'back'     = กลุ่มที่โผล่ตอนอาวุธอยู่มือซ้าย (สะพายหลัง) — ที่เหลือคือ "ชุดในมือ" ต้องซ่อนตอนนั้น
CFG = {
    'axe': {
        'bind': [
            ('axe-main', 'rightarm'),          # ติดแขนขวา ไปตามแขนได้
            ('axe-offhand', 'body'),           # ติดอยู่กับหลัง
        ],
        'back': ['axe-offhand'],
    },
    'dagger': {
        'bind': [
            ('main-dagger-1', 'rightarm'),     # ติดแขนขวา ไปตามแขนได้
            ('main-dagger-2', 'leftarm'),      # ติดแขนซ้าย ไปตามแขนได้
            ('main-dagger-body-1', 'body'),    # ฝัก — อยู่กับหลังเอวที่จัดไว้แล้ว
            ('main-dagger-body-2', 'body'),    # ฝัก — อยู่กับหลังเอวที่จัดไว้แล้ว
            ('dagger-offhand', 'body'),        # ทั้งกลุ่ม อยู่กับหลังเอวที่จัดไว้แล้ว
        ],
        'back': ['dagger-offhand'],
    },
    'katana': {
        'bind': [
            ('katana-main-1', 'rightarm'),     # ติดแขนขวา ไปตามแขนได้
            ('katana-main-body-1', 'body'),    # ฝัก — อยู่กับหลังเอวที่จัดไว้แล้ว
            ('katana-offhand-body', 'body'),   # ทั้งกลุ่ม อยู่กับหลังเอวที่จัดไว้แล้ว
        ],
        'back': ['katana-offhand-body'],
    },
}

# poly_mesh ใช้ได้ตั้งแต่ 1.16.0 (ต่ำกว่านี้เกมขึ้น "geometry not found?")
FORMAT = '1.16.0'
# Blockbench export มาให้ 1x1 ซึ่งเล็กกว่าตัวโมเดล -> เกม cull ทิ้งเวลาหันกล้อง
BOUNDS = {'visible_bounds_width': 8, 'visible_bounds_height': 8, 'visible_bounds_offset': [0, 1.5, 0]}


def load(path):
    return json.load(io.open(path, encoding='utf-8'))


def save(path, data):
    io.open(path, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(data, ensure_ascii=False, indent=2))


def build(weapon, cfg):
    d = load(os.path.join(SRC, '%s-epicfight.geo.json' % weapon))
    geo = d['minecraft:geometry'][0]
    src = {b['name']: b for b in geo['bones']}
    kids = {}
    for b in geo['bones']:
        kids.setdefault(b.get('parent'), []).append(b['name'])

    def subtree(name):
        out, stack = [], [name]
        while stack:
            n = stack.pop()
            out.append(n)
            stack.extend(kids.get(n, []))
        return out

    def ancestors(name):
        """ไล่จากรากลงมาถึงแม่ของ name"""
        chain, cur = [], src[name].get('parent')
        while cur:
            chain.insert(0, cur)
            cur = src[cur].get('parent')
        return chain

    out, used_names, log = [], set(), []

    for target, anchor in cfg['bind']:
        chain = ancestors(target)
        parent = None
        for w in chain:
            # ก๊อปกระดูกเปล่าที่คร่อมอยู่ — ค่าทุกตัวเหมือนเดิม ไม่คำนวณอะไรทั้งนั้น
            name = w if w not in used_names else '%s__%s' % (w, target.replace('-', '_'))
            if name not in used_names:
                node = copy.deepcopy(src[w])
                node.pop('binding', None)
                node.pop('poly_mesh', None)       # wrapper ของผู้ใช้เป็นกลุ่มเปล่าอยู่แล้ว
                node.pop('cubes', None)
                node['name'] = name
                if parent:
                    node['parent'] = parent
                else:
                    node.pop('parent', None)
                    node['binding'] = "'%s'" % anchor
                out.append(node)
                used_names.add(name)
                if name != w:
                    log.append('ก๊อป %s -> %s (สาย %s)' % (w, name, anchor))
            parent = name

        # ตัว target เองกับลูกหลานทั้งหมด ย้ายมาทั้งดุ้น ไม่แก้ค่าอะไรเลย
        for n in subtree(target):
            node = copy.deepcopy(src[n])
            node.pop('binding', None)
            if n == target:
                if parent:
                    node['parent'] = parent
                else:
                    node.pop('parent', None)
                    node['binding'] = "'%s'" % anchor
            out.append(node)
            used_names.add(n)
        log.append('%-20s -> %s' % (target, anchor))

    missing = [b['name'] for b in geo['bones']
               if b['name'] not in used_names and (b.get('poly_mesh') or b.get('cubes'))]
    if missing:
        raise SystemExit('%s: กระดูกที่มีเมชแต่ไม่ได้ระบุจุดเกาะใน CFG -> %s' % (weapon, missing))

    geo['bones'] = out
    d['format_version'] = FORMAT
    geo['description'].update(BOUNDS)
    save(os.path.join(OUT_GEO, '%s-epicfight.geo.json' % weapon), d)

    hand_roots = [b['name'] for b in out
                  if not b.get('parent') and b['name'] not in cfg['back']]
    print('== %s' % weapon)
    for line in log:
        print('   ' + line)
    print('   ชุดในมือ (ซ่อนตอนอยู่มือซ้าย): %s' % ', '.join(hand_roots))
    return hand_roots


def main():
    hide, all_roots = {}, {}
    for w in sorted(CFG):
        hide[w] = build(w, CFG[w])
        all_roots[w] = hide[w] + list(CFG[w]['back'])

    # คลิปซ่อน "ชุดในมือ" ตอนอาวุธอยู่มือซ้าย
    #   คลิปของผู้ใช้สั่ง scale 0 ที่รากเดิมตัวเดียว (เช่น dagger-main) ซึ่งตอนนี้ไม่ได้คร่อม
    #   ทุกชิ้นแล้ว (ชิ้นที่เกาะแขนซ้าย/ลำตัวแยกเป็นรากของตัวเอง) -> สั่งซ่อนทีละตัวให้ครบ
    anims = {}
    for w in sorted(CFG):
        anims['animation.mb.%s_off_hide' % w] = {
            'loop': True,
            'bones': {n: {'scale': 0} for n in hide[w]},
        }
        # ---- ล่องหน: ซ่อนอาวุธทั้งชิ้น ----
        #  เอฟเฟกต์ล่องหนของเกมซ่อนแค่ "ตัวผู้เล่น" ของที่ถืออยู่ยังโชว์ตามปกติ
        #  (มีดคู่สกิล 2 หายตัวตอนลอย แต่มีดยังลอยเด่นอยู่ — ผู้ใช้แจ้ง 16 ก.ย.)
        #  query.is_invisible มีจริงในเกม (metadata/molang_modules/mojang-molang-queries.json)
        #  ในบริบท attachable query.* หมายถึงตัวที่ถืออยู่ -> เช็กได้ตรง ๆ
        anims['animation.mb.%s_invis' % w] = {
            'loop': True,
            'bones': {n: {'scale': 0} for n in all_roots[w]},
        }
    save(OUT_ANIM, {'format_version': '1.8.0', 'animations': anims})
    print('เขียน %s' % os.path.relpath(OUT_ANIM, ROOT))


if __name__ == '__main__':
    main()
