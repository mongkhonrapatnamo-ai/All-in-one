# -*- coding: utf-8 -*-
# build_axe_body.py — แยกโมเดลตัวเป็น 2 geometry: ตัวปกติ (ไม่มีขวาน) + ตัว "ถือขวาน"
# =====================================================================
# แนวคิด (21 ก.ย. 2026): "ถือไอเทมขวานก็ใช้โมเดลนั้นเลย" — RC สลับ geometry ทั้งตัว
#   geometry.mb_player_body  = EpicFight_body (ไม่มี bone axe-main)  -> ใช้ตอนไม่ถือขวาน
#   geometry.mb_axe_body     = EpicFight_body + bone axe-main        -> ใช้ตอนถือขวาน (v.mb_hold_axe)
#   RC controller.render.mb_player_body เลือกด้วย Molang ternary
#   -> ไม่ต้องซ่อน/โชว์ axe-main (ไม่มี part_visibility, ไม่มี scale toggle)
#
# mb_axe_body มี helper bones (body/head/rightArm/rightItem/…) ครบเท่า mb_player_body
#   -> เกราะ / emote / ของเกาะ / ไอเทมในมือ ไม่เพี้ยนตอนถือขวาน
#   (EpicFight-Axe.geo.json ต้นฉบับมีแค่ 14 bone ไม่มี helper -> ใช้ตรง ๆ ไม่ได้ ต้องต่อบน body)
#
# idempotent: รันซ้ำได้
#   - ถ้า EpicFight_body ยังมี axe-main -> ดึงออก (cache ไว้) + เขียน EpicFight_body ใหม่ (ไม่มี axe-main)
#   - ถ้าไม่มีแล้ว -> อ่าน axe-main จาก cache / EpicFight-Axe.geo.json (Downloads)
#   - เขียน mb_axe_body.geo.json เสมอ
#
# *** รันทุกครั้งหลังผู้ใช้ Blockbench export EpicFight_body (โมเดลตัว) + fix_body_hierarchy.py ***
#   python tools/build_axe_body.py "<RP path>"   (ไม่ใส่ = 4 Axe)

import json, sys, os, copy
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)

BS = chr(92)


def strip(s):
    out = []; i = 0; inStr = False; esc = False
    while i < len(s):
        c = s[i]
        if inStr:
            out.append(c)
            if esc: esc = False
            elif c == BS: esc = True
            elif c == '"': inStr = False
            i += 1; continue
        if c == '"': inStr = True; out.append(c); i += 1; continue
        if c == '/' and i + 1 < len(s) and s[i + 1] == '/':
            while i < len(s) and s[i] != '\n': i += 1
            continue
        if c == '/' and i + 1 < len(s) and s[i + 1] == '*':
            i += 2
            while i < len(s) and not (s[i] == '*' and i + 1 < len(s) and s[i + 1] == '/'): i += 1
            i += 2; continue
        out.append(c); i += 1
    return ''.join(out)


def load(p):
    return json.loads(strip(open(p, encoding='utf-8').read()))


RP = _pp.pack_str(sys.argv[1] if len(sys.argv) > 1 else r'E:\Project moon\Epic Fight\Epic Fight - Upgrade\EpicFight - YKatana - Scythe\RP')
DL = r'C:\Users\Admin\Downloads\EpicFight-Axe.geo.json'
body_p = os.path.join(RP, 'models', 'entity', 'EpicFight_body.geo.json')
out_p = os.path.join(RP, 'models', 'entity', 'mb_axe_body.geo.json')
cache_dir = os.path.join(os.path.dirname(os.path.abspath(RP)), 'source-models')
cache_p = os.path.join(cache_dir, 'axe-main-bone.json')

body = load(body_p)
geo = body['minecraft:geometry'][0]
bones = geo['bones']
names = [b['name'] for b in bones]
had_axe = 'axe-main' in names

# --- หา bone axe-main ---
axe = None
if had_axe:
    axe = copy.deepcopy(next(b for b in bones if b['name'] == 'axe-main'))
    axe.pop('binding', None)
    os.makedirs(cache_dir, exist_ok=True)
    json.dump(axe, open(cache_p, 'w', encoding='utf-8'), ensure_ascii=False)
    print('axe-main: จาก EpicFight_body -> cache source-models/axe-main-bone.json')
elif os.path.exists(cache_p):
    axe = load(cache_p); axe.pop('binding', None)
    print('axe-main: จาก cache source-models/axe-main-bone.json')
elif os.path.exists(DL):
    src = load(DL)
    axe = copy.deepcopy(next(b for b in src['minecraft:geometry'][0]['bones'] if b['name'] == 'axe-main'))
    axe.pop('binding', None)
    print('axe-main: จาก EpicFight-Axe.geo.json (Downloads)')
else:
    print('!! หา bone axe-main ไม่เจอ (ไม่มีใน EpicFight_body / cache / Downloads) — ยกเลิก')
    sys.exit(1)

# parent ต้องเป็น PRightArm2 (เกาะปลายแขนขวา)
axe['parent'] = 'PRightArm2'

body_bones = [b for b in bones if b['name'] != 'axe-main']

# --- เขียน geometry.mb_axe_body (body + axe-main) ---
axe_geo = copy.deepcopy(body)
ag = axe_geo['minecraft:geometry'][0]
ag['description']['identifier'] = 'geometry.mb_axe_body'
ag['bones'] = body_bones + [axe]
hdr = ('// mb_axe_body.geo.json — สร้างโดย tools/build_axe_body.py ห้ามแก้มือ\n'
       '// = geometry.mb_player_body + bone axe-main (โมเดลตอน "ถือขวาน mb:axe")\n'
       '// RC controller.render.mb_player_body สลับมาใช้เมื่อ v.mb_hold_axe (ไม่ถือ = geometry.mb_player_body)\n')
open(out_p, 'w', encoding='utf-8', newline='\n').write(hdr + json.dumps(axe_geo, ensure_ascii=False))
print('เขียน mb_axe_body.geo.json  (bones:', len(ag['bones']), ')')

# --- เอา axe-main ออกจาก EpicFight_body (text manipulation คง comment/format) ---
if had_axe:
    txt = open(body_p, encoding='utf-8').read()
    lines = txt.split('\n')
    ai = next(i for i, l in enumerate(lines) if '"name":"axe-main"' in l)
    axe_line = lines[ai].rstrip()
    del lines[ai]
    if not axe_line.endswith(','):
        # axe-main เป็น bone สุดท้าย -> บรรทัดก่อนหน้าเอา comma ท้ายออก
        j = ai - 1
        lines[j] = lines[j].rstrip()
        if lines[j].endswith(','):
            lines[j] = lines[j][:-1]
    open(body_p, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    print('เอา axe-main ออกจาก EpicFight_body  (เหลือ bone:', len(body_bones), ')')
else:
    print('EpicFight_body ไม่มี axe-main อยู่แล้ว (ไม่แตะ)')

# --- verify parse ---
try:
    load(out_p); load(body_p)
    print('OK: parse ผ่านทั้ง 2 ไฟล์')
except Exception as e:
    print('!! parse ล้มเหลว:', e)
    sys.exit(1)
