# -*- coding: utf-8 -*-
# fix_axe_flip.py — แก้ "ขวานท่ายืน/เดินหันกลับด้าน" (21 ก.ย.)
#
#   python "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/fix_axe_flip.py"
#
# ปัญหา: ผู้ใช้ปรับเมช axe-main ใน axe-model.bbmodel ให้หมุน 180° รอบแกนด้าม (z local ของ bone)
#   เพื่อให้ "ท่าตี" (Axe-Attack ที่ axe-main rotation z = -180) หันคมขวานถูก
#   แต่ "ท่ายืน/เดิน" (Axe-Move ที่ axe-main z ≈ 0) ทำไว้ก่อนปรับเมช เลยหันกลับด้าน 180°
#
# แก้: ท่า Move ทุก keyframe ของ axe-main -> rotation z -= 180 (คง x,y)
#   Bedrock หมุน bone แบบ Z ก่อน (innermost) -> การ -180 ที่ z = หมุน 180° รอบแกนด้ามพอดี ไม่กระทบการเอียง (x,y)
#   ไม่แตะ Axe-Attack (ท่าตี z สลับ 0/-180 = การเหวี่ยงขวานตอนฟาด ผู้ใช้ยืนยันว่าถูกแล้ว)
#
# idempotent: เช็ค z ของ keyframe แรก — ถ้า |z| < 90 (ยังไม่แก้) จึงลบ; ถ้าใกล้ 180 (แก้แล้ว) ข้าม
#
# *** ผู้ใช้ export คลิป Axe-Move ใหม่จาก Blockbench เมื่อไหร่ ค่านี้จะหาย ต้องรันซ้ำ ***
# (หรือหมุน axe-main ในท่า Move 180° ใน rig ให้ตรงกับท่าตี แล้วไม่ต้องรันไฟล์นี้)
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc

RP = _pp.pack_str('E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP/')
CLIP_FILE = RP + 'animations/Axe-Move-EpicFight.animation.json'
BONE = 'axe-main'
DELTA = -180.0


def shift_z(rot):
    """ลด z ของทุก keyframe ลง 180 (รองรับ [x,y,z] / {t:[x,y,z]} / {t:{pre,post}})"""
    n = 0
    def one(v):
        nonlocal n
        v[2] = round(v[2] + DELTA, 4); n += 1
    if isinstance(rot, list):
        one(rot)
    else:
        for t, v in rot.items():
            if isinstance(v, dict):
                for k in ('pre', 'post'):
                    if k in v: one(v[k])
            else:
                one(v)
    return n


def first_z(rot):
    if isinstance(rot, list): return rot[2]
    k = sorted(rot.keys(), key=float)[0]; v = rot[k]
    if isinstance(v, dict): return (v.get('post') or v.get('pre'))[2]
    return v[2]


def main():
    data = jsonc.load(CLIP_FILE)
    anims = data.get('animations', {})
    changed = skipped = 0
    for name, clip in anims.items():
        b = (clip.get('bones') or {}).get(BONE)
        if not b or 'rotation' not in b:
            continue
        z0 = first_z(b['rotation'])
        if abs(((z0 + 90) % 360) - 90) >= 90:   # z ใกล้ 180 แล้ว = แก้ไปแล้ว
            skipped += 1; continue
        shift_z(b['rotation']); changed += 1
    with open(CLIP_FILE, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent='\t')
        f.write('\n')
    jsonc.load(CLIP_FILE)   # ยืนยัน parse ผ่าน
    print('axe flip fix: แก้ %d ท่า, ข้าม %d ท่า (แก้ไปแล้ว) -> %s' % (changed, skipped, os.path.basename(CLIP_FILE)))


if __name__ == '__main__':
    main()
