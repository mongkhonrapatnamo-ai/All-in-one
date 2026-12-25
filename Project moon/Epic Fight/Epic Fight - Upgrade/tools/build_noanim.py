# -*- coding: utf-8 -*-
"""
build_noanim.py — แอดออน "Epic Fight - No Animation" (ไม่มีอนิเมชั่น / ตัวผู้เล่นของเกม / มีแค่สกิล)  (7 ต.ค. 2026)
=====================================================================================================
ผู้ใช้ (7 ต.ค.): "ทำแอดออนที่เป็นแบบไม่มีอนิเมชั่นให้หน่อย โมเดลก็ใช้ default มายคราฟเลย มีแค่สกิลพลังแค่นั้น
  ทำในนี้นะ ที่เป็น no animation ไม่ต้องเชื่อมกับตู้เสื้อผ้านะ เพราะสามารถให้ตู้เสื้อผ้าธรรมดาได้ที่เป็น clothes"

  python tools/build_noanim.py           ดูว่าจะเขียนอะไร (ไม่เขียน)
  python tools/build_noanim.py --write   สร้างแพ็กใหม่ทับ (สำรองของเดิมทั้งโฟลเดอร์ไว้ _backup/noanim_<เวลา> ก่อนเสมอ) + .mcaddon
                                         (.mcaddon สุ่ม UUID + ล็อกโค้ด อัตโนมัติ — --no-lock = แบบเดิม)

ปลายทาง: E:/Project moon/Epic Fight/Epic Fight 4/Epic Fight - No Animation/{BP,RP}  (manifest + pack_icon เดิม — ผู้ใช้ขึ้นเวอร์ชันเอง)
ต้นทาง : แพ็กทำงาน EpicFight - YKatana - Scythe (สกิล/ไอเทม/particle/เสียง ล่าสุด) + โมเดลอาวุธ 3 ชิ้นเดิมของแพ็กนี้ (ผู้ใช้ทำท่าถือเอง)

กติกา "ใช้คู่ตู้เสื้อผ้าธรรมดา (Clothes) ได้":
  Clothes เขียนทับทั้ง BP/entities/player.json และ RP/entity/player.entity.json -> แพ็กนี้ "ห้ามมี" สองไฟล์นั้น (ไม่งั้นชนกัน ตัวใดตัวหนึ่งพัง)
  -> ไม่มีท่าตัวผู้เล่นเลย (ตามที่สั่ง) / อาวุธ = attachable ล้วน / ปุ่มสกิลจับจากสคริปต์ (input.js) ไม่พึ่ง animation controller
  -> ไม่มี entity property mb:skill (core.js ไม่ตั้ง) / ไม่ใช้ q.variant (Clothes ใช้ variant เป็นเลขชุด — ท่าอาวุธตอนสกิลแบบเดิมถอดออก)
  -> เสียงสกิลที่แพ็ก Epic Fight เล่นผ่านเลเยอร์อนิเมชั่น mb_fx -> เล่นจากสคริปต์ตามเวลาเดิม (skill_sounds.js สร้างจากตาราง SKILL ใน build_fx.py)
อาวุธ 6 ชิ้น: ขวาน / มีดคู่ / Onimaru = โมเดลเดิมของแพ็กนี้ (ท่าถือของผู้ใช้) / Dark Spear / Yume Katana / Yume Shirokane = โมเดลใหม่
  ในมือ: วางเมชในโครงคาตานะเดิม (katana-main / katana-main-1) ด้วยการย้ายแบบเดียวกับที่คาตานะ Epic Fight -> คาตานะแพ็กนี้ (หาได้เป๊ะ คลาด 0.00001)
         -> ใช้ท่าถือคาตานะของผู้ใช้ (มุมมองที่ 1/3) ได้เลย / คาตานะ Yume มีฝักที่เอวแบบคาตานะเดิมด้วย
  มือซ้าย (สะพายหลัง): คาตานะ Yume = mb_ykatana_back ที่ผู้ใช้จัดเอง / หอก + เคียว = mb_spear_attach / mb_scythe_attach ของผู้ใช้ (ผูก body แทน offhand-back)
ไม่ใส่: ท่าทั้งหมด / combo.js (นับคอมโบจากจังหวะท่าตี Epic Fight) / เสียงตีธรรมดา / ปิดเสียงเหวี่ยงลม (ไม่ยุ่งเสียงของเกม)

(7 ต.ค. รอบ 2) ผู้ใช้: "เอาอนิเมชั่นตอนตีของเคียวด้วย กับให้เคียวอยู่หลังได้ แล้วก็ดาบด้วย / การใช้สกิลให้กดใช้ได้เลย ไม่ต้องรอเวลา"
  ท่าตีเคียว 3 ไม้ = ท่าต้นฉบับ (SCYTHE_SRC อ่านอย่างเดียว) เล่นด้วย player.playAnimation() จาก scythe_combo.js (ไม่ต้องมี player.entity.json)
  สกิลเริ่มทันที = นาฬิกาสกิลเริ่มที่ LEAD_AT (จังหวะแรกที่สกิลทำอะไร) / เสียงยาวทั้งท่าตัดหัวออกเท่ากัน (ffmpeg -> sounds/mb/na/)
  สะพายหลัง (เคียว/คาตานะ Yume/หอก) = ชุดสะพายของแพ็กทำงาน ผูก body ของตัวผู้เล่นเกม (มีตั้งแต่รอบแรก — เคียวสูงขึ้น 10 ตามแพ็กทำงาน)

(21 ต.ค.) ผู้ใช้: "ทำลงในตู้เสื้อผ้าเลยนะ ทั้ง no animation กับไม่มีอนิเมชั่น ... ทำทุกอาวุธเลย"
  + อาวุธชุดใหม่ 6 ชิ้น: ดาบ Gothic / กีตาร์ Guitasyckle / โล่ Aegis / หอก Lance (ปาแบบตรีศูล) / Reigirisu / ธนู (ยิงจริง)
  ในมือ: ดาบ/โล่/หอก/Reigirisu/ธนู = เมชในมือของแพ็กทำงาน (bone ใต้ bone3 / ธนูรวมทุกชิ้นตามท่ายืน) ย้ายแบบเดียวกับคาตานะ -> ท่าถือคาตานะ
         กีตาร์ = เมช mb_hand_r ย้ายแบบเดียวกับขวานแพ็กทำงาน -> ขวานแพ็กนี้ (ท่าถือขวานของผู้ใช้)
         ไฟล์ na_<ชิ้น>.geo.json สร้างใหม่ทุกรอบ — ถ้าผู้ใช้เปิดแก้ใน Blockbench (หัวไฟล์ไม่มีบรรทัด "สร้างโดย") = ใช้ไฟล์เดิม ไม่ทับ
  สะพายหลัง = ชุดสะพายของแพ็กทำงาน ผูก body (rebind_body) / ลูกธนู + หอกที่ปา = entity ของแพ็กทำงาน (BP + RP ครบชุด)
  ปุ่ม: ธนู สกิล 1 ย่อ+ตี / สกิล 2 ย่อ+กระโดด (ย่อ+คลิกขวาค้าง = ง้างยิง) / หอก Lance + Reigirisu ไม่มีสกิล
  โล่: ถือโล่ + ย่อ = ยกโล่ (tag mbs_block — แพ็ก Epic Fight ติดจาก BP animation controller ซึ่งแพ็กนี้ไม่มี -> guard_na.js)
       สกิลโล่ (guard) ไม่รับดาเมจ = Resistance V (ไม่มี player.json -> ใช้ damage_sensor กันกระเด็นแบบแพ็ก Epic Fight ไม่ได้)
  ไม่ใส่: ตีพิเศษไม้ 3 ของโล่ / ตีวนของกีตาร์ (combo.js นับจากท่าตี) / ล็อกจนท่าจบ (SKILL_LEN — ไม่มีท่า)
  แพ็กหลักแยกโฟลเดอร์ย่อยแล้ว -> อ่านจากสำเนาแบบเดิม (tools/flatten_pack.py -> _work/flat_noanim สร้างใหม่ทุกรอบ)

(24 ต.ค.) ผู้ใช้: "เวลาง้างของธนูที่ไม่มีอนิเมชั่น เอาเวลาง้างของธนูจริง ๆ นะ อนิเมชั่นง้างของตัวธนูก็เอาแค่อนิเมชั่นตัวธนูตอนง้างใน epicfight
  ละกัน แล้วก็หอกด้วย ตอนปาก็เหมือนปา trident"
  ธนู: ในมือเก็บโครงชิ้นใต้ bow_hand ไว้ทั้งชุด (bow_rig — ชื่อ/จุดหมุน/มุมเดิม ใต้ bone ห่อตัวเดียว = ตำแหน่งเดิมที่เคยอบเป็นเมชก้อนเดียว)
       -> ท่าตัวธนูของแพ็กทำงาน (Bow-Aim / Bow-Aim-End เฉพาะชิ้นใต้ bow_hand ไม่เอามุมมือ) เล่นใน attachable ด้วยตัวคุม na_bow
          เวลาเดียวกับแพ็ก Epic Fight: เริ่มกดค้าง = วิ 0 ของ Bow-Aim (ง้าง 0.25 -> สุด 0.6 = fullDraw ของ bow.js) / ปล่อยหลังง้าง >= 0.3 วิ = Bow-Aim-End
  หอก Lance: ตอนง้างปา (use_animation spear = ท่ายกแขนแบบตรีศูลของเกม) ปลายหอกชี้ไปข้างหลัง -> na_lance_raise พลิก 180° รอบแกนแขน
       (แบบ animation.trident.wield_third_person_raise ของเกม) = ปลายชี้ไปข้างหน้าเหนือหัว (มุมมองที่ 3)
(24 ต.ค. 04:50) ผู้ใช้: ธนู = "ผมเลื่อนโมเดลให้มันเวลาง้างธนูมันโอเค" (แก้ na_bow.geo.json ใน "อาวุธทั้งหมด/ไม่มีอนิเมชั่น" ด้วย Blockbench
  = เลื่อนทั้งชุดในมือ 1 หน่วย) -> คัดลอกไฟล์นั้นมาไว้ในแพ็กนี้ (หัวไม่มี "สร้างโดย" = ผู้ใช้แก้ -> ใช้ไฟล์เดิมทุกรอบ ไม่สร้างทับ)
  โล่: "ทำให้มันกางกันได้เหมือนโล่ แล้วก็อนิเมชั่นการกันด้วย / เอาตีพิเศษออก (ตรง bar ยังมีเขียน)" — ย่อ = กาง (แบบโล่ของเกม Bedrock)
    guard_na.js: แขนท่ากันโล่ของเกม (playAnimation) + กันแบบโล่ (beforeEvents.entityHurt ถ้ามี) / attachable: โล่ตั้งตรงหันหน้าลายออก (shield_face)
    lore.js: ถอดแถว "ตีพิเศษ" ของโล่ (patch_lore_na)
"""
import ast
import copy
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import packpaths as _pp  # noqa: E402  (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อยตามอาวุธ — path ชี้ที่ใหม่เอง (tools/packpaths.py)
import jsonc  # noqa: E402
import yume_models as ym  # noqa: E402

WORK = TOOLS.parent
SRC = _pp.pack_path(WORK / "EpicFight - YKatana - Scythe")
DST = WORK.parent / "Epic Fight 4" / "Epic Fight - No Animation"
CLIP = "animation.player_Epic_Fight."

ITEMS = ["axe", "dagger", "onimaru_kunitsuna", "dark_spear", "yume_katana", "yume_shirokane", "demon_spell",
         "gothic", "guitar", "shield", "lance", "reigirisu", "bow"]
ICONS = ["axe-epicfight", "dagger-epicfight", "mb_onimaru_kunitsuna", "dark_spear", "yume_katana", "yume_shirokane", "demon_spell",
         "gothic", "guitar", "shield", "lance", "reigirisu", "bow"]
SCRIPTS_FROM_SRC = ["util.js", "lore.js", "offhand_guard.js", "skill_axe.js", "skill_dagger.js", "skill_katana.js",
                    "skill_spear.js", "skill_ykatana.js", "demon_spell.js",
                    "skill_gothic.js", "skill_guitar.js", "skill_shield.js", "bow.js", "lance_throw.js"]
# (21 ต.ค.) ท่าถือของเกม (ตัวผู้เล่นของเกมไม่มีท่าธนู/ตรีศูลของแพ็ก Epic Fight) — ใส่เฉพาะในสำเนาไอเทมของแพ็กนี้
ITEM_USE_ANIM = {"bow": "bow", "lance": "spear"}
# (21 ต.ค.) entity ของอาวุธ (BP/entities/<ชื่อ>.json + RP/entity/<ชื่อ>.entity.json + โมเดล/ท่า/RC/ลาย/particle ที่อ้าง)
ENTITIES = ["bow_arrow", "bow_arrow_blast", "bow_arrow_stun", "thrown_lance", "lance_stuck"]
# (7 ต.ค.) DEMON Spell (tools/add_demon_spell.py ใส่ในแพ็กทำงานแล้ว) — ไฟล์ที่ไม่ได้ผ่านตัวคัดลอกอัตโนมัติ (particle/เสียง/ไอคอนตามมาเอง)
EXTRA_FROM_SRC = ["RP/attachables/mb_demon_spell.json", "RP/models/entity/demon_spell.geo.json",
                  "RP/ui/_ui_defs.json", "RP/ui/demon_spell_title_scale.json"]
# (7 ต.ค.) ผู้ใช้: "ใน No animation ไม่ต้องแก้แล้ว เพราะได้แล้วเหมือนกัน" -> โมเดลอาวุธใหม่ 3 ชิ้น (ในมือ + สะพายหลัง) ใช้ไฟล์ที่มีอยู่ในแพ็กนี้
#   ไม่สร้างใหม่จากแพ็กทำงาน (แพ็กทำงานจัดตำแหน่งสะพายหลังใหม่ + rebind_body จะทำให้ตำแหน่งเปลี่ยน) / False = สร้างใหม่ตามเดิม
FREEZE_NA_WEAPON_GEOS = True
SKILL_VARIANTS = {"axe": (1, 2, 3), "dagger": (4, 5, 6), "katana": (7, 8, 9), "spear": (10, 11, 12), "ykatana": (13, 14, 15),
                  "guitar": (19, 20, 21), "gothic": (22, 23, 24), "shield": (25, 26, 27), "bow": (28, 29)}
# ไอเทม -> ชื่ออาวุธ (ปุ่ม n = สกิล <ชื่อ><n>) หรือ {ปุ่ม: สกิล} (ธนู: ปุ่ม 2 ย่อ+คลิกขวาค้าง = ง้างยิง -> สกิล 2 อยู่ปุ่ม 3 ย่อ+กระโดด)
WEAPON_KEY = {"mb:axe": "axe", "mb:dagger": "dagger", "mb:onimaru_kunitsuna": "katana", "mb:dark_spear": "spear",
              "mb:yume_katana": "ykatana", "mb:gothic_sword": "gothic", "mb:guitasyckle": "guitar", "mb:aegis_shield": "shield",
              "mb:bow": {"1": "bow1", "3": "bow2"}}
# (7 ต.ค.) ผู้ใช้: "การใช้สกิลใน No Animation ให้กดใช้ได้เลย ไม่ต้องรอเวลา เพราะไม่มีอนิเมชั่นแล้ว"
#   เวลาใน CFG ของสกิล = วินาทีในคลิปท่า (ช่วงก่อนจังหวะแรก = ท่าเงื้อ) -> แพ็กนี้เริ่มนาฬิกาสกิลที่ "จังหวะแรกที่สกิลทำอะไร" เลย
#   = กดแล้วออกผลทันที / จังหวะถัด ๆ ไปห่างกันเท่าเดิม / ค้างล็อกท้ายสกิลเท่าเดิม (บางสกิลมี particle/ดาเมจต่อท้ายที่เช็ค stillCasting)
#   ค่า = นิพจน์ใน CFG ของ BP/scripts/skill_<อาวุธ>.js แพ็กทำงาน (อ่านค่าจริงตอนสร้าง — ผู้ใช้ปรับเวลาในแพ็กทำงานแล้วตามมาเอง)
LEAD_AT = {
    "axe1": "s1.at", "axe2": "s2.at", "axe3": "s3.at",
    "dagger1": "s1.at", "dagger2": "s2.at", "dagger3": "s3.at",
    "katana1": "s1.fxFrom", "katana2": "s2.wave1At", "katana3": "s3.at",
    "spear1": "s1.soundAt", "spear2": "s2.fxAt", "spear3": "s3.sparkAt[0]",
    "ykatana1": "s1.at", "ykatana2": "s2.at", "ykatana3": "s3.slashAt[0]",   # ykatana3 ออร่าที่ 0 + ฟันแรก 0.6 -> พร้อมกันตอนกด
    # (21 ต.ค.) ชุดใหม่ — กีตาร์ 1 เริ่มที่ละอองหมุนรอบตัว (ฟาดตามมา 0.5 วิ) / โล่ 3 ชาร์จตั้งแต่ 0 -> ระเบิดวิที่ 5 เท่าเดิม
    "gothic1": "s1.at", "gothic2": "s2.at", "gothic3": "s3.at",
    "guitar1": "s1.swirlAt", "guitar2": "s2.at", "guitar3": "s3.at",
    "shield1": "s1.at", "shield2": "s2.at", "shield3": "s3.chargeAt",
    "bow1": "s1.at", "bow2": "s2.at",
}
# (7 ต.ค.) ผู้ใช้: "เอาอนิเมชั่นตอนตีของเคียวด้วย" — ท่าตี 3 ไม้จากแอดออนต้นฉบับ (อ่านอย่างเดียว) เล่นด้วย player.playAnimation()
#   (แพ็กนี้ไม่มี player.entity.json -> ใส่ท่าใน animate ของตัวผู้เล่นไม่ได้ / playAnimation ไม่ต้องใช้ไฟล์นั้น)
SCYTHE_SRC = Path(r"E:\Project moon\Addon general\Yume Shirokane\RP\animations\m_mamoji_attack.animation.json")
SCYTHE_STEPS = [   # (ท่าต้นฉบับ, ออกท่าถัดไปได้หลังกี่วินาที) = เวลาออกจาก state ใน controller.animation.m_mamoji.attack ต้นฉบับ
    ("animation.player.m_mamoji_attack-1", 0.2083),
    ("animation.player.m_mamoji_attack-2", 0.25),
    ("animation.player.m_mamoji_attack-3", 0.5),
]
SCYTHE_ARM_BONES = ("rightArm", "leftArm", "body")   # ทับท่าตีของเกม (ต้นฉบับปิด attack.rotations ตอนถือเคียว — แพ็กนี้ปิดไม่ได้)
OLD_KEEP = [  # ของเดิมในแพ็กนี้ที่ใช้ต่อ (ผู้ใช้ทำ) — w1..w3 (ท่าอาวุธตอนสกิล อ่าน q.variant) ถอดออกตอนคัดลอก
    "BP/manifest.json", "BP/pack_icon.png", "RP/manifest.json", "RP/pack_icon.png",
    "RP/attachables/mb_axe.json", "RP/attachables/mb_dagger.json", "RP/attachables/mb_katana.json",
    "RP/models/entity/weapon-models/axe-epicfight.geo.json", "RP/models/entity/weapon-models/dagger-epicfight.geo.json",
    "RP/models/entity/weapon-models/katana-epicfight.geo.json",
    "RP/animations/axe-epicfight.animation.json", "RP/animations/dagger-epicfight.animation.json",
    "RP/animations/katana-epicfight.animation.json", "RP/animations/mb_weapon_holds.animation.json",
    "RP/render_controllers/mb_weapon.rc.json",
    "RP/textures/attachables/axe-epicfight.png", "RP/textures/attachables/dagger-epicfight.png",
    "RP/textures/attachables/katana-epicfight.png",
]
HEAD = "สร้างโดย tools/build_noanim.py (แพ็กทำงาน EpicFight - YKatana - Scythe -> แอดออนไม่มีอนิเมชั่น)"


def jtext(data, header=None):
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if header:
        text = "".join(f"// {h}\n" for h in header) + text
    return text


# ═════════════════════════════ โมเดลอาวุธใหม่ (attachable) ═════════════════════════════

def bones_of(path):
    return {b["name"]: b for b in jsonc.load(str(path))["minecraft:geometry"][0]["bones"]}


def fit(A, B):
    R, t, err = ym.kabsch(A, B)
    if err > 0.05:
        R, t, err = ym.rigid_fit(A, B)
    if err > 0.05:
        R, t, err = ym.rigid_fit(A, B, scale=True)       # คาตานะแพ็กนี้ย่อไว้ ~0.98 (ใบ) / 0.97 (ฝัก)
    if err > 0.05:
        raise SystemExit(f"✘ หาวิธีย้ายเมชคาตานะ Epic Fight -> คาตานะแพ็กนี้ไม่ได้ (คลาด {err:.3f})")
    return R, t, err


def mover(R, t):
    return lambda p: [sum(R[i][k] * p[k] for k in range(3)) + t[i] for i in range(3)]


def weapon_geos(old_rp):
    """เรขาคณิต attachable ของ หอก / คาตานะ Yume / เคียว ในโครงคาตานะเดิมของแพ็กนี้"""
    kat = bones_of(old_rp / "models/entity/weapon-models/katana-epicfight.geo.json")
    sw = ym.sword_bones()                                          # คาตานะ Epic Fight (โครง bone3 -> bone / bone2)
    Rb, tb, eb = fit(sw["bone"]["poly_mesh"]["positions"], kat["katana-main-1"]["poly_mesh"]["positions"])
    Rs, ts, es = fit(sw["bone2"]["poly_mesh"]["positions"], kat["katana-main-body-1"]["poly_mesh"]["positions"])
    print(f"  ย้ายเมช Epic Fight -> คาตานะแพ็กนี้: ใบ คลาด {eb:.5f} / ฝักที่เอว คลาด {es:.5f}")
    blade = lambda pm: ym.map_mesh(pm, mover(Rb, tb), Rb)        # noqa: E731
    sheath = lambda pm: ym.map_mesh(pm, mover(Rs, ts), Rs)       # noqa: E731
    ent = SRC / "RP/models/entity"
    main_bones = lambda mesh: [                                    # noqa: E731
        dict(kat["katana-main"]),
        dict(kat["katana-main-1"], poly_mesh=mesh)]
    out = {}
    # คาตานะ Yume: ใบ (ตำแหน่งในมือที่ผู้ใช้จัดใน rig) + ฝักที่เอว (ฝักตั้งต้นจาก yume_models — แบบเดียวกับฝักคาตานะเดิม) + ชุดสะพายของผู้ใช้
    yk = bones_of(ent / "mb_player_ykatana.geo.json")
    back = bones_of(ent / "mb_ykatana_back.geo.json")
    bones = main_bones(blade(yk["bone"]["poly_mesh"]))
    bones += [dict(kat["katana-main__katana_main_body_1"]),
              dict(kat["katana-main-body-1"], poly_mesh=sheath(ym.katana_meshes()["sheath"]))]
    ob = dict(back["katana-offhand-body"], binding="'body'")
    bones += rebind_body([ob, dict(back["katana-offhand-2"]), dict(back["katana-offhand-1"])], back["katana-offhand-body"]["binding"])
    out["yume_katana"] = (bones, 64, 64)
    # หอก / เคียว: ในมือ = โครงคาตานะ / สะพายหลัง = ไฟล์ผู้ใช้ ผูก body (ตัวผู้เล่นของเกมไม่มี bone offhand-back)
    for key, hand_geo, back_geo in (("dark_spear", "mb_player_spear", "mb_spear_attach"),
                                    ("yume_shirokane", "mb_player_scythe", "mb_scythe_attach")):
        hb = bones_of(ent / f"{hand_geo}.geo.json")
        g = jsonc.load(str(ent / f"{back_geo}.geo.json"))["minecraft:geometry"][0]
        bb = dict(g["bones"][0], binding="'body'")
        bones = main_bones(blade(hb["bone"]["poly_mesh"])) + rebind_body([bb], g["bones"][0]["binding"])
        out[key] = (bones, g["description"]["texture_width"], g["description"]["texture_height"])
    return out


def rebind_body(bones, old_binding):
    """(7 ต.ค.) binding วางรากของ bone ที่ผูกไว้ที่ pivot จุดเชื่อม - y 24 (tools/offhand_rig.py) —
       แพ็กทำงาน: offhand-back / mb_back_body1 (y 12) = ต่ำลง 12, mb_back_body2 (y 18) = ต่ำลง 6 / ตัวเกม body (y 24) = 0
       -> ย้ายไปผูก body ของตัวเกม ต้องเลื่อนเมช/pivot ลงเท่าที่แพ็กทำงานเลื่อน ให้ในเกมอยู่ที่เดียวกัน"""
    loc = old_binding.strip("'")
    body = bones_of(SRC / "RP/models/entity/EpicFight_body.geo.json")
    if loc not in body:
        raise SystemExit(f"✘ ชุดสะพายผูก '{loc}' ซึ่งไม่มีใน EpicFight_body")
    d = [body[loc]["pivot"][0], body[loc]["pivot"][1] - 24.0, body[loc]["pivot"][2]]
    out = []
    for b in bones:
        b = copy.deepcopy(b)
        b["pivot"] = [round(b["pivot"][i] + d[i], 5) for i in range(3)]
        if b.get("poly_mesh"):
            b["poly_mesh"]["positions"] = [[round(p[i] + d[i], 5) for i in range(3)] for p in b["poly_mesh"]["positions"]]
        out.append(b)
    return out


NEW_WEAPONS = {   # item id -> (geo key, ลายในมือ, bone สะพายหลัง)
    "mb:dark_spear": ("dark_spear", "textures/attachables/dark_spear", "spear-offhand"),
    "mb:yume_katana": ("yume_katana", "textures/attachables/yume_katana", None),
    "mb:yume_shirokane": ("yume_shirokane", "textures/attachables/yume_shirokane", "scythe-offhand"),
}


# (21 ต.ค.) อาวุธชุดใหม่ — item id -> (geo key, ลาย, ท่าถือ, geo ในมือของแพ็กทำงาน, bone ในมือ, geo สะพายหลังของแพ็กทำงาน)
#   ท่าถือ katana = โครง katana-main / katana-main-1 (ท่าถือคาตานะของผู้ใช้) / axe = bone axe-main (ท่าถือขวานของผู้ใช้)
NEW_WEAPONS2 = {
    "mb:gothic_sword": ("gothic", "textures/attachables/gothic", "katana", "mb_player_gothic", "bone", "mb_gothic_attach"),
    "mb:aegis_shield": ("shield", "textures/attachables/shield", "katana", "mb_player_shield", "bone", "mb_shield_attach"),
    "mb:lance": ("lance", "textures/attachables/lance", "katana", "mb_player_lance", "bone", "mb_lance_attach"),
    "mb:reigirisu": ("reigirisu", "textures/attachables/reigirisu", "katana", "mb_player_reigirisu", "bone", "mb_reigirisu_attach"),
    "mb:bow": ("bow", "textures/attachables/bow", "katana", "mb_player_bow", "bow_hand", "mb_bow_attach"),
    "mb:guitasyckle": ("guitar", "textures/attachables/guitar", "axe", "mb_player_guitar", "mb_hand_r", "mb_guitar_attach"),
}
HOLD = {   # ท่าถือ -> (bone รากในมือ, ท่า f_main, ท่า t_main)
    "katana": ("katana-main", "animation.katana-epicfight.katana-f-main-hand", "animation.katana-epicfight.katana-t-main-hand"),
    "axe": ("axe-main", "animation.axe-epicfight.axe-f-main-hand", "animation.axe-epicfight.axe-t-main-hand"),
}
SKIP_PARTS = {"bow_arrow"}   # ธนู: ลูกที่พาดสาย (แพ็ก Epic Fight โชว์เฉพาะตอนง้าง) — ถือเฉย ๆ ไม่โชว์


def _rot_game(r):
    """(23 ต.ค.) มุม bone Bedrock -> เมทริกซ์ในพิกัดไฟล์ geometry แบบที่ Blockbench แสดง/ส่งออก (= ในเกม): M·Rz·Ry·Rx(-rx, -ry, rz)·M (M = กลับ x)
    ym.mat_rot ให้มุมแกน y/z กลับทิศ (ตรวจกับ rig ธนู: ปลาย/ประดับ/สายเพี้ยน ±25° / ลูกธนูหมุนผิด) — ใช้ตัวนี้กับธนู (bone ใต้ bow_hand)
    = ym.mat_rot(rx, -ry, -rz)"""
    return ym.mat_rot(r[0], -r[1], -r[2])


def _baked(bones, name, top):
    """เมชของ bone name (ลูกหลานของ top) -> พิกัดตอนยืนในกรอบพ่อของ top (หมุนทุกชั้นตั้งแต่ตัวมันถึง top) + การหมุนของ normal"""
    seq, b = [], bones[name]
    while True:
        seq.append(b)
        if b["name"] == top:
            break
        b = bones[b["parent"]]
    rots = [(_rot_game(x["rotation"]), x["pivot"]) for x in seq if any(x.get("rotation") or (0, 0, 0))]

    def f(p):
        for R, pv in rots:
            p = [a + c for a, c in zip(ym.mul(R, [p[i] - pv[i] for i in range(3)]), pv)]
        return p
    Rn = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    for R, _pv in rots:
        Rn = ym.mmul(R, Rn)
    return f, Rn


def _euler_game(R):
    """เมทริกซ์ -> มุม bone [rx, ry, rz] ที่ _rot_game ให้เมทริกซ์นี้ (_rot_game(r) = Rz(-rz)·Ry(ry)·Rx(-rx))"""
    ay = math.degrees(math.asin(max(-1.0, min(1.0, -R[2][0]))))
    ax = math.degrees(math.atan2(R[2][1], R[2][2]))
    az = math.degrees(math.atan2(R[1][0], R[0][0]))
    return [round(-ax, 5), round(ay, 5), round(-az, 5)]


BOW_FRAME = "na_bow_frame"


def bow_rig(gh, Rb, tb, R3t, p3):
    """(24 ต.ค.) ธนูในมือ: ชิ้นใต้ bow_hand ทั้งชุด (ชื่อ / จุดหมุน / มุมเดิม) ใต้ bone ห่อ BOW_FRAME ที่หมุนทั้งชุดไปที่เดิม
       เดิม (21 ต.ค.) อบทุกชิ้นตามท่ายืนเป็นเมช: p -> Rb·(R3t·(p - p3) + p3) + tb  (= A·p + t, A = Rb·R3t = s·Q อาจย่อนิดหน่อย)
       ตอนนี้: จุด/จุดหมุนของชิ้น -> s·p + Qᵀ·t แล้ว bone ห่อหมุน Q รอบ 0 -> ท่ายืนตรงกับเมชเดิม / ท่าตัวธนูของแพ็กทำงานใช้ได้ตรง ๆ"""
    A = ym.mmul(Rb, R3t)
    t = mover(Rb, tb)([p3[i] - sum(R3t[i][k] * p3[k] for k in range(3)) for i in range(3)])     # Rb·(p3 - R3t·p3) + tb
    det =(A[0][0] * (A[1][1] * A[2][2] - A[1][2] * A[2][1]) - A[0][1] * (A[1][0] * A[2][2] - A[1][2] * A[2][0])
           + A[0][2] * (A[1][0] * A[2][1] - A[1][1] * A[2][0]))
    s = det ** (1.0 / 3.0)
    Q = [[A[i][k] / s for k in range(3)] for i in range(3)]
    off = [sum(Q[k][i] * t[k] for k in range(3)) for i in range(3)]          # Qᵀ·t
    f = lambda p: [round(s * p[i] + off[i], 5) for i in range(3)]          # noqa: E731
    hb = {b["name"]: b for b in gh["bones"]}

    def under(n):
        while n:
            if n == "bow_hand":
                return True
            n = hb[n].get("parent")
        return False
    out = [{"name": BOW_FRAME, "parent": "katana-main-1", "pivot": [0, 0, 0], "rotation": _euler_game(Q)}]
    for b in gh["bones"]:
        if not under(b["name"]):
            continue
        nb = copy.deepcopy(b)
        nb.pop("binding", None)
        nb["pivot"] = f(b.get("pivot", [0, 0, 0]))
        if b["name"] == "bow_hand":
            nb["parent"] = BOW_FRAME
        if nb.get("poly_mesh"):
            nb["poly_mesh"]["positions"] = [f(p) for p in b["poly_mesh"]["positions"]]
        for c in nb.get("cubes", []):
            raise SystemExit("✘ bow_rig: ชิ้นธนูเป็นกล่อง (cube) — ยังไม่รองรับ")
        out.append(nb)
    return out


BOW_CLIPS = {"draw": "Bow-Aim", "release": "Bow-Aim-End"}


def bow_anims():
    """(24 ต.ค.) ท่าตัวธนูในมือ (attachable): Bow-Aim / Bow-Aim-End ของแพ็กทำงาน เฉพาะชิ้นใต้ bow_hand (ไม่เอามุมมือ/ตัว)
       เวลา = เวลาจริงตั้งแต่เริ่มกดค้าง (ไม่ใช้ anim_time_update ของแพ็กทำงาน) / rest = ซ่อนลูกที่พาดสายตอนไม่ง้าง
       + na_lance_raise: หอก Lance ตอนง้างปา พลิก 180° รอบแกนแขน (แบบตรีศูลของเกม)"""
    gh = jsonc.load(str(SRC / "RP/models/entity/mb_player_bow.geo.json"))["minecraft:geometry"][0]
    hb = {b["name"]: b for b in gh["bones"]}

    def under(n):
        while n and n != "bow_hand":
            n = hb[n].get("parent") if n in hb else None
        return n == "bow_hand"
    src = jsonc.load(str(SRC / "RP/animations/Bow-EpicFight.animation.json"))["animations"]
    a = {}
    for key, clip in BOW_CLIPS.items():
        c = src[CLIP + clip]
        bones = {b: ch for b, ch in c["bones"].items() if b != "bow_hand" and under(b)}
        a[f"animation.mb.na_bow_{key}"] = {"loop": "hold_on_last_frame", "animation_length": c["animation_length"], "bones": bones}
    a["animation.mb.na_bow_rest"] = {"loop": True, "bones": {"bow_arrow": {"scale": 0}}}
    a["animation.mb.na_lance_raise"] = {"loop": True, "bones": {"katana-main-1": {"rotation": lance_flip()}}}
    # (24 ต.ค.) โล่: ย่อ = ท่ากันโล่ของเกม (แขนขวา — เล่นจาก guard_na.js / มุมมองที่ 1 ไม่ขยับแขน) + โล่ตั้งตรงหันหน้าออก (attachable)
    a["animation.mb.na_shield_block"] = {"loop": True, "bones": {"rightarm": {"rotation": [
        f"variable.is_first_person ? 0.0 : {v}" for v in SHIELD_ARM]}}}
    a["animation.mb.na_shield_block_item"] = {"loop": True, "bones": {"katana-main-1": {"rotation": shield_face()}}}
    return {"format_version": "1.8.0", "animations": a}


SHIELD_ARM = (-20.0, -30.0, -25.0)      # animation.player.shield_block_main_hand ของเกม (แขนขวา)


def shield_face():
    """มุม katana-main-1 ตอนกันโล่ (แขน SHIELD_ARM): หน้าโล่ (+z ในไฟล์ = ด้านที่หันออกตอนสะพายหลัง — ด้านลาย) ชี้ไปหน้า (-z)
       แนวยาวโล่ (-x ในไฟล์ = ตามแขนตอนถือปกติ) ชี้ลง = โล่ตั้งตรง / แบบ rightitem [0, -60, -45] ของเกม แต่โล่นี้ถือตามแนวแขน เลยคำนวณเอง"""
    def cross(a, b):
        return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    R0 = _rot_game([90, 0, -90])
    arm = _rot_game(list(SHIELD_ARM))
    armT = ym.transpose(arm)
    a = ym.mul(R0, [0, 0, -1])                      # ด้านหลังโล่ -> ต้องชี้หาตัว (+z)
    b = ym.mul(R0, [-1, 0, 0])                      # แนวยาว -> ลง
    ta, tb = ym.mul(armT, [0, 0, 1]), ym.mul(armT, [0, -1, 0])
    S = [list(r) for r in zip(a, b, cross(a, b))]   # คอลัมน์ = a, b, a×b
    T = [list(r) for r in zip(ta, tb, cross(ta, tb))]
    Rh = ym.mmul(T, ym.transpose(S))
    Rk = ym.mmul(ym.transpose(R0), ym.mmul(Rh, R0))
    return _euler_game(Rk)


def patch_lore_na(text):
    """(24 ต.ค.) ผู้ใช้: "ตรง bar ยังมีเขียนตีพิเศษอยู่" — แพ็กนี้ไม่มีตีพิเศษไม้ 3 ของโล่ (combo.js) -> ถอดแถว extra ของโล่ออกจาก lore/แถบล่าง"""
    new, n = re.subn(r'\n[ \t]*// \(21 ต\.ค\.\) ตีครั้งที่ 3 = ตีพิเศษ[^\n]*\n[ \t]*extra: \[\{ id: "shield_bash".*?\}\],[ \t]*(?=\r?\n)',
                     "\n        // (No Animation) ไม่มีตีพิเศษไม้ 3 (combo.js) — ถอดแถว extra ออก (tools/build_noanim.py patch_lore_na)", text, flags=re.S)
    if n != 1:
        raise SystemExit(f"✘ lore.js: หาแถวตีพิเศษของโล่ไม่เจอ ({n})")
    return new


def lance_flip():
    """มุมของ katana-main-1 (ลูกของ katana-main ที่ผูกแขนขวา มุม [90, 0, -90]) = หมุน 180° รอบแกน x ของแขน
       ท่ายกแขนแบบตรีศูลของเกม (animation.humanoid.brandish_spear: แขน x ≈ -157.5 ... -180) ปลายหอกชี้ข้างหลัง -> พลิกแล้วชี้ข้างหน้า"""
    R0 = _rot_game([90, 0, -90])
    v = [R0[0][i] for i in range(3)]                                         # R0ᵀ·(1, 0, 0)
    Rf = [[2 * v[i] * v[k] - (1 if i == k else 0) for k in range(3)] for i in range(3)]
    return _euler_game(Rf)


BOW_AC = {"format_version": "1.10.0", "animation_controllers": {"controller.animation.mb.na_bow": {
    "initial_state": "idle",
    "states": {
        "idle": {"animations": ["bow_rest"],
                 "transitions": [{"draw": "q.main_hand_item_use_duration > 0.0 && c.item_slot == 'main_hand'"}]},
        "draw": {"animations": ["bow_draw"], "on_entry": ["v.na_draw_t = q.life_time;"],
                 # ปล่อยหลังง้าง >= 0.3 วิ (= minDraw 6 tick ของ bow.js — น้อยกว่านี้สคริปต์ไม่ยิง) = ท่าปล่อย / น้อยกว่า = กลับท่าถือ
                 "transitions": [{"release": "q.main_hand_item_use_duration <= 0.0 && q.life_time - v.na_draw_t >= 0.3"},
                                 {"idle": "q.main_hand_item_use_duration <= 0.0 || c.item_slot != 'main_hand'"}]},
        "release": {"animations": ["bow_release"],
                    "transitions": [{"draw": "q.main_hand_item_use_duration > 0.0 && c.item_slot == 'main_hand'"},
                                    {"idle": "q.all_animations_finished"}]},
    }}}}


def new_weapon_geos(old_rp):
    """(21 ต.ค.) เรขาคณิต attachable ของอาวุธชุดใหม่: ในมือ (ย้ายแบบเดียวกับคาตานะ/ขวาน) + สะพายหลัง (ผูก body)"""
    ent = SRC / "RP/models/entity"
    kat = bones_of(old_rp / "models/entity/weapon-models/katana-epicfight.geo.json")
    axe = bones_of(old_rp / "models/entity/weapon-models/axe-epicfight.geo.json")
    sw = bones_of(ent / "EpicFight_sword.geo.json")
    Rb, tb, eb = fit(sw["bone"]["poly_mesh"]["positions"], kat["katana-main-1"]["poly_mesh"]["positions"])
    Ra, ta, ea = fit(bones_of(ent / "mb_player_axe.geo.json")["mb_hand_r"]["poly_mesh"]["positions"],
                     axe["axe-main"]["poly_mesh"]["positions"])
    print(f"  อาวุธชุดใหม่: ย้ายเมชในมือ แบบคาตานะ คลาด {eb:.5f} / แบบขวาน คลาด {ea:.5f}")
    R3, p3 = _rot_game(sw["bone3"]["rotation"]), sw["bone3"]["pivot"]      # (23 ต.ค.) แบบเกม — ใช้คู่กับ _baked (ธนู) เท่านั้น
    R3t = ym.transpose(R3)
    out = {}
    for item, (key, _tex, hold, hand_geo, hand_bone, back_geo) in NEW_WEAPONS2.items():
        gh = jsonc.load(str(ent / f"{hand_geo}.geo.json"))["minecraft:geometry"][0]
        hb = {b["name"]: b for b in gh["bones"]}
        if hold == "axe":
            bones = [dict(axe["axe-main"], poly_mesh=ym.map_mesh(hb[hand_bone]["poly_mesh"], mover(Ra, ta), Ra))]
        elif hand_bone == "bow_hand":                              # (24 ต.ค.) ธนู: เก็บโครงชิ้นไว้ให้ท่าง้างของตัวธนูใช้
            # (24 ต.ค. 02:00) katana-main-1 ของคาตานะเดิมมีเมชใบดาบ — ต้องเอาออก (ไม่งั้นใบคาตานะโผล่เป็นแท่งดำในมือ ผู้ใช้เจอในเกม)
            bones = [dict(kat["katana-main"]), {k: v for k, v in kat["katana-main-1"].items() if k not in ("poly_mesh", "cubes")}]
            bones += bow_rig(gh, Rb, tb, R3t, p3)
        else:
            # bone ในมือ (หรือทุกชิ้นใต้ bow_hand ตามท่ายืน) -> กรอบ bone3 (กรอบเดียวกับเมชดาบ Epic Fight) -> คาตานะแพ็กนี้
            parts = []
            for b in gh["bones"]:
                n, up = b["name"], b
                while up.get("parent") and up["name"] != hand_bone:
                    up = hb[up["parent"]]
                if up["name"] != hand_bone or not b.get("poly_mesh") or n in SKIP_PARTS:
                    continue
                if hand_bone == "bone":                            # อยู่ใต้ bone3 อยู่แล้ว (กรอบเดียวกับดาบ Epic Fight)
                    fpos, Rn = (lambda p: p), ((1, 0, 0), (0, 1, 0), (0, 0, 1))
                else:
                    fw, Rw = _baked(hb, n, hand_bone)
                    fpos = lambda p, fw=fw: [a + c for a, c in zip(ym.mul(R3t, [q - pv for q, pv in zip(fw(p), p3)]), p3)]  # noqa: E731
                    Rn = ym.mmul(R3t, Rw)
                pm = ym.map_mesh(b["poly_mesh"], lambda p, fpos=fpos: mover(Rb, tb)(fpos(p)), ym.mmul(Rb, Rn))
                parts.append((n, pm))
            if not parts:
                raise SystemExit(f"✘ {hand_geo}: ไม่มีเมชใต้ {hand_bone}")
            bones = [dict(kat["katana-main"]), dict(kat["katana-main-1"], poly_mesh=parts[0][1])]
            bones += [{"name": f"na_{key}_{n}", "parent": "katana-main-1", "pivot": kat["katana-main-1"]["pivot"], "poly_mesh": pm}
                      for n, pm in parts[1:]]
        g = jsonc.load(str(ent / f"{back_geo}.geo.json"))["minecraft:geometry"][0]
        roots = [b for b in g["bones"] if b.get("binding")]
        if len(roots) != 1:
            raise SystemExit(f"✘ {back_geo}: bone ราก (binding) ต้องมีตัวเดียว")
        back = [dict(b, binding="'body'") if b.get("binding") else dict(b) for b in g["bones"]]
        bones += rebind_body(back, roots[0]["binding"])
        out[key] = (bones, gh["description"]["texture_width"], gh["description"]["texture_height"], roots[0]["name"])
    return out


def attachable(item, geo_key, tex, back_bone, hold="katana"):
    """แบบเดียวกับ mb_katana.json ของแพ็กนี้ (ท่าถือคาตานะของผู้ใช้) / หอก-เคียว: สะพายหลังอยู่ในโมเดลเลย ซ่อนสลับกับในมือ
       (21 ต.ค.) hold = "axe": ท่าถือขวานของผู้ใช้ (กีตาร์)"""
    if back_bone is None:                                          # คาตานะ Yume = คาตานะเดิมทุกอย่าง
        anims = {"f_main": "animation.katana-epicfight.katana-f-main-hand",
                 "t_main": "animation.katana-epicfight.katana-t-main-hand",
                 "f_off": "animation.katana-epicfight.katana-f-off-hand",
                 "t_off": "animation.katana-epicfight.katana-t-off-hand",
                 "off_hide": "animation.mb.katana_off_hide", "invis": "animation.mb.katana_invis"}
        animate = [{"f_main": "c.is_first_person && c.item_slot == 'main_hand'"},
                   {"t_main": "!c.is_first_person && c.item_slot == 'main_hand'"},
                   {"f_off": "c.is_first_person && c.item_slot != 'main_hand'"},
                   {"t_off": "!c.is_first_person && c.item_slot != 'main_hand'"},
                   {"off_hide": "c.item_slot != 'main_hand'"},
                   {"invis": "q.is_invisible"}]
    else:
        anims = {"f_main": HOLD[hold][1],
                 "t_main": HOLD[hold][2],
                 "main_only": f"animation.mb.na_{geo_key}_main_only", "back_only": f"animation.mb.na_{geo_key}_back_only",
                 "invis": f"animation.mb.na_{geo_key}_invis"}
        animate = [{"f_main": "c.is_first_person && c.item_slot == 'main_hand'"},
                   {"t_main": "!c.is_first_person && c.item_slot == 'main_hand'"},
                   {"main_only": "c.item_slot == 'main_hand'"},
                   {"back_only": "c.item_slot != 'main_hand'"},
                   {"invis": "q.is_invisible || (c.is_first_person && c.item_slot != 'main_hand')"}]
        if geo_key == "bow":                                       # (24 ต.ค.) ท่าง้าง/ปล่อยของตัวธนู (bow_anims / BOW_AC)
            anims.update({"bow_ctrl": "controller.animation.mb.na_bow", "bow_rest": "animation.mb.na_bow_rest",
                          "bow_draw": "animation.mb.na_bow_draw", "bow_release": "animation.mb.na_bow_release"})
            animate.append("bow_ctrl")
        if geo_key == "lance":                                     # (24 ต.ค.) ง้างปา = พลิกปลายไปข้างหน้าแบบตรีศูล (มุมมองที่ 3)
            anims["raise"] = "animation.mb.na_lance_raise"
            animate.append({"raise": "!c.is_first_person && c.item_slot == 'main_hand' && q.main_hand_item_use_duration > 0.0"})
        if geo_key == "shield":                                    # (24 ต.ค.) ย่อ = กันโล่: โล่ตั้งตรงหันหน้าออก (คู่กับแขนท่ากันจาก guard_na.js)
            anims["block"] = "animation.mb.na_shield_block_item"
            animate.append({"block": "!c.is_first_person && c.item_slot == 'main_hand' && q.is_sneaking"})
    return {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": item,
        "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
        "textures": {"default": tex, "enchanted": "textures/misc/enchanted_item_glint"},
        "geometry": {"default": f"geometry.na_{geo_key}"},
        "animations": anims, "scripts": {"animate": animate},
        "render_controllers": ["controller.render.mb_weapon"]}}}


def hold_anims(new2_backs):
    """new2_backs = {geo key: (bone สะพายหลัง, ท่าถือ)} ของอาวุธชุดใหม่ (21 ต.ค.)"""
    a = {}
    rows = [(key, back, "katana") for _i, (key, _t, back) in NEW_WEAPONS.items() if back is not None]
    rows += [(key, back, hold) for key, (back, hold) in new2_backs.items()]
    for key, back, hold in rows:
        root = HOLD[hold][0]
        a[f"animation.mb.na_{key}_main_only"] = {"loop": True, "bones": {back: {"scale": 0}}}
        a[f"animation.mb.na_{key}_back_only"] = {"loop": True, "bones": {root: {"scale": 0}}}
        a[f"animation.mb.na_{key}_invis"] = {"loop": True, "bones": {back: {"scale": 0}, root: {"scale": 0}}}
    return {"format_version": "1.8.0", "animations": a}


def strip_variant_anims(text):
    """attachable เดิม: ถอดท่าอาวุธตอนสกิล (w1..w3 อ่าน q.variant — Clothes ใช้ variant เป็นเลขชุด = เด้งท่าเองตอนใส่ชุดเลขนั้น)"""
    t = re.sub(r',\s*\n\s*"w1": "[^"]*",\s*\n\s*"w2": "[^"]*",\s*\n\s*"w3": "[^"]*"', "", text)
    t = re.sub(r',\s*\n(?:[ \t]*//[^\n]*\n)*[ \t]*\{ "w1": "[^"]*" \},\s*\n\s*\{ "w2": "[^"]*" \},\s*\n\s*\{ "w3": "[^"]*" \}', "", t)
    if "q.variant" in t or '"w1"' in t:
        raise SystemExit("✘ ถอดท่าอาวุธตอนสกิล (q.variant) ไม่หมด — ไฟล์หน้าตาเปลี่ยนไป ดูก่อน")
    return t


# ═════════════════════════════ สคริปต์ ═════════════════════════════

INPUT_JS = r'''import { world, system } from "@minecraft/server";

/**
 * ปุ่มสกิล — จับจากสคริปต์ล้วน (แพ็กนี้ไม่มี BP/entities/player.json ให้ใช้คู่ตู้เสื้อผ้า Clothes ได้)
 *   สกิล 1  ย่อ + ตี (ตีลมก็ได้)  -> world.afterEvents.playerSwingStart (swingSource "Attack")
 *                                  (เกมเก่าที่ไม่มี event นี้ -> ตีโดนตัว/บล็อกเท่านั้น: entityHitEntity / entityHitBlock)
 *   สกิล 2  ย่อ + คลิกขวาค้าง      -> world.afterEvents.itemStartUse  (ไอเทมมี food + use_modifiers)
 *   สกิล 3  ย่อ + กระโดด          -> player.isSneaking + player.isJumping (จังหวะเริ่มกระโดด)
 * ทุกทางลงท้ายด้วย tag mbc_<อาวุธ><เลข> แล้ว core.js เก็บไปร่าย (กดซ้อนในเฟรมเดียวกัน = tag เดียว)
 *   อาวุธที่เป็น { ปุ่ม: สกิล } (ธนู) = ปุ่มนั้นได้สกิลที่ระบุ / ปุ่มที่ไม่มี = ไม่ทำอะไร (ธนู ย่อ+คลิกขวาค้าง = ง้างยิง)
 * สร้างโดย tools/build_noanim.py
 */
const WEAPON = __WEAPON__;

function heldWeapon(player) {
    try {
        const item = player.getComponent("equippable")?.getEquipment("Mainhand");
        return item ? WEAPON[item.typeId] : undefined;
    } catch {
        return undefined;
    }
}

function fire(player, weapon, n) {
    const id = typeof weapon === "string" ? `${weapon}${n}` : weapon[n];
    if (!id) return;
    try { player.addTag(`mbc_${id}`); } catch { }
}

// ---- สกิล 3: ย่อ + กระโดด ----
const wasJumping = new Map();
system.runInterval(() => {
    for (const player of world.getPlayers()) {
        let jumping = false;
        try { jumping = !!player.isJumping; } catch { }
        const before = wasJumping.get(player.id) ?? false;
        wasJumping.set(player.id, jumping);
        if (!jumping || before || !player.isSneaking) continue;
        const w = heldWeapon(player);
        if (w) fire(player, w, 3);
    }
}, 1);
world.afterEvents.playerLeave.subscribe((e) => wasJumping.delete(e.playerId));

// ---- สกิล 2: ย่อ + คลิกขวาค้าง ----
world.afterEvents.itemStartUse.subscribe((e) => {
    const player = e.source;
    if (player?.typeId !== "minecraft:player" || !player.isSneaking) return;
    const w = WEAPON[e.itemStack?.typeId];
    if (w) fire(player, w, 2);
});

// ---- สกิล 1: ย่อ + ตี ----
const swing = world.afterEvents.playerSwingStart;
if (swing) {
    swing.subscribe((e) => {
        if (String(e.swingSource) !== "Attack" || !e.player?.isSneaking) return;
        const w = heldWeapon(e.player);
        if (w) fire(e.player, w, 1);
    });
} else {
    const onHit = (e) => {
        const player = e.damagingEntity;
        if (player?.typeId !== "minecraft:player" || !player.isSneaking) return;
        const w = heldWeapon(player);
        if (w) fire(player, w, 1);
    };
    world.afterEvents.entityHitEntity.subscribe(onHit);
    world.afterEvents.entityHitBlock.subscribe(onHit);
}
'''

SOUNDS_JS = r'''import { system } from "@minecraft/server";

/**
 * เสียงสกิลที่แพ็ก Epic Fight เล่นผ่านเลเยอร์อนิเมชั่น (RP mb_fx) — แพ็กนี้ไม่มีอนิเมชั่น -> เล่นจากสคริปต์ เวลาเดียวกัน
 * ตาราง = SKILL ใน tools/build_fx.py ของแพ็ก Epic Fight (เลขท่าสกิล -> [[วินาทีหลังเริ่ม, id เสียง]])  สร้างโดย tools/build_noanim.py
 * สกิลถูกตัดกลางคัน (ตาย/ออก/จบก่อน) -> เสียงที่ยังไม่ถึงเวลาไม่เล่น
 */
const SKILL_SOUNDS = __TABLE__;

export function playSkillSounds(player, variant, stillOn) {
    const cues = SKILL_SOUNDS[variant];
    if (!cues) return;
    for (const [t, id] of cues) {
        const run = () => {
            if (!player.isValid || !stillOn()) return;
            try { player.dimension.playSound(id, player.location); } catch { }
        };
        if (t <= 0) run();
        else system.runTimeout(run, Math.max(1, Math.round(t * 20)));
    }
}
'''

SCYTHE_JS = r'''import { world, system } from "@minecraft/server";

/**
 * ท่าตี 3 ไม้ของเคียว Yume Shirokane (ท่าจากแอดออนต้นฉบับ m_mamoji_attack) — สร้างโดย tools/build_noanim.py
 *   แพ็กนี้ไม่มี player.entity.json (ใช้คู่ Clothes) -> เล่นท่าบนตัวผู้เล่นด้วย player.playAnimation() แทน animation controller
 *   กติกาเดียวกับ controller.animation.m_mamoji.attack ต้นฉบับ:
 *     ตี (ไม่ย่อ — ย่อ+ตี = สกิล) -> ไม้ 1 -> 2 -> 3 -> 1 ... / ห่างเกิน 1.5 วิ = เริ่มไม้ 1 ใหม่
 *     ระหว่างท่ากดซ้ำไม่ตัดท่า / กดก่อนท่าจบไม่เกิน 0.3 วิ = จำไว้ ออกไม้ถัดไปทันทีที่ท่าจบ
 *   ท่าแขน/ลำตัว ทับท่าตีของเกม (ต้นฉบับปิด attack.rotations) / ขา-เอว-ราก บวกเพิ่มบนท่าเดิน (แบบต้นฉบับ)
 *   มุมมองที่ 1 ไม่เล่น (ท่าตัวคน) — คนอื่นยังเห็น
 */
const ITEM = "mb:yume_shirokane";
const STEPS = __STEPS__;          // ความยาวแต่ละไม้ (วินาที) = เวลาออกจาก state ในต้นฉบับ
const RESET_TICKS = 30;           // 1.5 วิ
const BUFFER_TICKS = 6;           // 0.3 วิ
const STOP = "q.any_animation_finished || variable.is_first_person || !q.is_item_name_any('slot.weapon.mainhand', 0, '" + ITEM + "')";
const state = new Map();          // playerId -> { combo, busyUntil, queued }

function holding(player) {
    try { return player.getComponent("equippable")?.getEquipment("Mainhand")?.typeId === ITEM; } catch { return false; }
}

function strike(player) {
    const now = system.currentTick;
    const s = state.get(player.id) ?? { combo: 0, busyUntil: -1000, queued: false };
    state.set(player.id, s);
    if (now < s.busyUntil) {
        if (s.busyUntil - now <= BUFFER_TICKS) s.queued = true;
        return;
    }
    const n = (s.combo === 0 || now - s.busyUntil > RESET_TICKS) ? 1 : s.combo + 1;
    s.combo = n === STEPS.length ? 0 : n;
    const ticks = Math.max(1, Math.round(STEPS[n - 1] * 20));
    s.busyUntil = now + ticks;
    s.queued = false;
    for (const [part, controller] of [["arms", "mb_na_scythe_arms"], ["legs", "mb_na_scythe_legs"]]) {
        try {
            player.playAnimation(`animation.mb.na_scythe_attack_${n}_${part}`, { controller, blendOutTime: 0.1, stopExpression: STOP });
        } catch { }
    }
    system.runTimeout(() => {
        if (!player.isValid || !s.queued || !holding(player)) return;
        s.queued = false;
        strike(player);
    }, ticks);
}

world.afterEvents.playerSwingStart?.subscribe((e) => {
    const player = e.player;
    if (String(e.swingSource) !== "Attack" || !player || player.isSneaking || !holding(player)) return;
    strike(player);
});
world.afterEvents.playerLeave.subscribe((e) => state.delete(e.playerId));
'''

GUARD_JS = r'''import { world, system } from "@minecraft/server";

/**
 * (No Animation) ยกโล่ + กันดาเมจระหว่างสกิล — สร้างโดย tools/build_noanim.py
 *   แพ็กนี้ไม่มี BP/entities/player.json (ใช้คู่ตู้เสื้อผ้า Clothes) -> ไม่มี BP animation controller / damage_sensor ของตัวผู้เล่น
 *   ยกโล่: ถือโล่ Aegis + ย่อ = tag mbs_block (แพ็ก Epic Fight ติดจาก BP mb_input.ac.json) -> skill_shield.js ให้ Resistance V
 *   สกิล guard: true (โล่ 1-3) core.js ติด tag mbs_guard ระหว่างร่าย -> Resistance V ตลอดที่ติด
 *     (แพ็ก Epic Fight ใช้ damage_sensor = ไม่โดนเลยและไม่กระเด็น / แพ็กนี้ไม่เสียเลือดแต่ยังกระเด็น)
 *   (24 ต.ค.) ผู้ใช้: "โล่ ทำให้มันกางกันได้เหมือนโล่ แล้วก็อนิเมชั่นการกันด้วย" (ย่อ = กาง แบบโล่ของเกม Bedrock)
 *     ท่ากัน: แขนขวาท่ากันโล่ของเกม (animation.player.shield_block_main_hand) เล่นด้วย playAnimation (ไม่มี player.entity.json)
 *             + โล่หันหน้าออก (attachable: na_shield_block) — มุมมองที่ 3
 *     กันแบบโล่: world.beforeEvents.entityHurt (ถ้าเกมมี) ยกเลิกดาเมจ = ไม่เสียเลือด ไม่กระเด็น ไม่สะดุ้ง (สาเหตุชุดเดียวกับ damage_sensor แพ็ก Epic Fight)
 *             ไม่มี event นี้ = เหลือ Resistance V แบบเดิม
 */
const SHIELD = "mb:aegis_shield";
const GUARD_TICKS = 8;
const guarded = new Set();
const BLOCK_ANIM = "animation.mb.na_shield_block";
const BLOCK_STOP = "!q.is_sneaking || !q.is_item_name_any('slot.weapon.mainhand', 0, 'mb:aegis_shield')";
// ยกโล่ = กันแบบนี้ (entity_attack / projectile / ระเบิด / sonic_boom / mace / thorns / ram — แบบ player.json แพ็ก Epic Fight)
const BLOCKED = new Set(["entityAttack", "projectile", "entityExplosion", "blockExplosion", "sonicBoom", "maceSmash", "thorns", "ramAttack"]);

try {
    world.beforeEvents.entityHurt.subscribe((ev) => {
        const p = ev.hurtEntity;
        if (p?.typeId !== "minecraft:player") return;
        const cause = String(ev.damageSource?.cause ?? "");
        if ((p.hasTag("mbs_guard") && cause !== "void") || (p.hasTag("mbs_block") && BLOCKED.has(cause))) ev.cancel = true;
    });
} catch { }

system.runInterval(() => {
    for (const player of world.getPlayers()) {
        let held;
        try { held = player.getComponent("equippable")?.getEquipment("Mainhand")?.typeId; } catch { }
        const block = held === SHIELD && player.isSneaking;
        if (block !== player.hasTag("mbs_block")) {
            try { block ? player.addTag("mbs_block") : player.removeTag("mbs_block"); } catch { }
            if (block && !player.hasTag("mbs_guard")) {
                try { player.playAnimation(BLOCK_ANIM, { controller: "mb_na_shield", blendOutTime: 0.15, stopExpression: BLOCK_STOP }); } catch { }
            }
        }
        if (player.hasTag("mbs_guard")) {
            try { player.addEffect("resistance", GUARD_TICKS, { amplifier: 4, showParticles: false }); } catch { }
            guarded.add(player.id);
        } else if (guarded.delete(player.id)) {
            try {
                const ef = player.getEffect("resistance");
                if (ef && ef.amplifier === 4 && ef.duration <= GUARD_TICKS) player.removeEffect("resistance");
            } catch { }
        }
    }
}, 2);
world.afterEvents.playerLeave.subscribe((e) => guarded.delete(e.playerId));
'''

MAIN_JS = '''/**
 * Epic Fight - No Animation — จุดเริ่มของสคริปต์ (มีแค่สกิล ไม่มีอนิเมชั่น / ใช้คู่ตู้เสื้อผ้า Clothes ได้)
 * สร้างโดย tools/build_noanim.py จากแพ็กทำงาน EpicFight - YKatana - Scythe (สกิลชุดเดียวกัน)
 *   input.js        ปุ่มสกิล (ย่อ+ตี / ย่อ+คลิกขวาค้าง / ย่อ+กระโดด) จากสคริปต์ล้วน
 *   core.js         เครื่องยนต์กลาง: รับปุ่ม -> คูลดาวน์ -> ล็อกการเดิน -> เสียงสกิล (skill_sounds.js)
 *   lore.js         วิธีใช้ใน lore ของไอเทม + คูลดาวน์บนแถบล่าง
 *   offhand_guard   ถือคาตานะ -> มือซ้ายต้องว่าง (อาวุธ Epic Fight ใส่มือซ้าย = สะพายหลัง)
 *   scythe_combo    ท่าตี 3 ไม้ของเคียว (player.playAnimation — ไม่ต้องมี player.entity.json)
 *   guard_na        ยกโล่ (ถือโล่ + ย่อ) + สกิลโล่ไม่รับดาเมจ (Resistance V)
 *   สกิลเริ่มทันทีที่กด: นาฬิกาสกิล (util.stopwatch) เริ่มที่จังหวะแรกของสกิล — ตาราง LEAD ใน core.js
 */
import "./offhand_guard";
import "./core";
import "./input";
import "./guard_na";
import "./lore";
import "./scythe_combo";
import "./skill_axe";
import "./skill_dagger";
import "./skill_katana";
import "./skill_ykatana";
import "./skill_spear";
import "./demon_spell";   // DEMON Spell (แอดออน Demon Spear — เอาแค่ไอเท็มเวท) สกิลหวาดกลัว + บัพตอนถือ
import "./skill_gothic";  // (21 ต.ค.) ดาบ Gothic
import "./skill_guitar";  // กีตาร์ Guitasyckle
import "./skill_shield";  // โล่ Aegis (ยกโล่ = guard_na.js)
import "./bow";           // ธนู: ง้างยิงจริง + สกิล 2 ตัว
import "./lance_throw";   // หอก Lance: ปาแบบตรีศูล ปักแล้วเดินไปเก็บ
'''


LEADS_JS = r'''
const fs = require("fs"), path = require("path");
const [dir, spec] = process.argv.slice(1);
const hearts = (n) => n * 2;   // = util.hearts (CFG ใช้)
const cfg = {}, out = {};
for (const [id, expr] of Object.entries(JSON.parse(spec))) {
    const w = id.replace(/\d+$/, "");
    if (!cfg[w]) {
        const file = [`skill_${w}.js`, `${w}.js`].map((n) => path.join(dir, n)).find((p) => fs.existsSync(p));   // ธนู = bow.js
        if (!file) throw new Error(`ไม่มี skill_${w}.js / ${w}.js`);
        const s = fs.readFileSync(file, "utf8");
        const i = s.indexOf("const CFG = {"), j = s.indexOf("\n};", i);
        if (i < 0 || j < 0) throw new Error(`skill_${w}.js: หา const CFG ไม่เจอ`);
        cfg[w] = new Function("hearts", "return " + s.slice(i + 12, j + 2))(hearts);
    }
    const v = new Function("CFG", "return CFG." + expr)(cfg[w]);
    const len = new Function("CFG", "return CFG." + expr.split(".")[0] + ".animLen")(cfg[w]);
    if (typeof v !== "number" || !(v >= 0) || !(v < len)) throw new Error(`${id}: ${expr} = ${v} (animLen ${len})`);
    out[id] = Math.round(v * 1000) / 1000;
}
console.log(JSON.stringify(out));
'''


def skill_leads():
    """LEAD_AT -> {สกิล: วินาที} อ่านจาก CFG จริงของแพ็กทำงาน (node)"""
    r = subprocess.run(["node", "-e", LEADS_JS, str(SRC / "BP/scripts"), json.dumps(LEAD_AT)],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"✘ อ่านเวลาเริ่มสกิลจาก CFG ไม่ได้: {r.stderr.strip()}")
    return json.loads(r.stdout)


def variant_leads(leads):
    return {n: leads[f"{w}{i + 1}"] for w, ns in SKILL_VARIANTS.items() for i, n in enumerate(ns)}


def skill_sound_table(vlead):
    """ตาราง SKILL ของ build_fx (เวลาในคลิป) -> เวลาหลังกดของแพ็กนี้ (ลบ lead ของท่านั้น)
       เสียงที่เริ่มตอน 0 = เสียงยาวทั้งท่า (ทำตามเวลาท่า) -> ตัดหัวเสียงออกเท่า lead (ไฟล์ใหม่ mb.na.*) ให้จุดดังตรงกับผล
       เสียงสั้นที่ตั้งไว้ก่อน lead -> เล่นตอนกดเลย"""
    src = (TOOLS / "build_fx.py").read_text(encoding="utf-8")
    m = re.search(r"^SKILL = (\{.*?^\})", src, re.S | re.M)
    if not m:
        raise SystemExit("✘ หาตาราง SKILL ใน build_fx.py ไม่เจอ")
    table, trims = {}, {}
    for n, cues in ast.literal_eval(m.group(1)).items():
        lead = vlead.get(int(n), 0.0)
        row = []
        for t, k in cues:
            if t == 0 and lead > 0:
                trims[f"mb.na.{k}"] = ("mb.s." + k, lead)
                row.append([0.0, f"mb.na.{k}"])
            else:
                row.append([round(max(0.0, t - lead), 3), "mb.s." + k])
        table[int(n)] = row
    return table, trims


def trim_sound(src, cut):
    """ตัด cut วินาทีแรกของไฟล์เสียง -> ogg (ffmpeg / bitexact = ได้ไฟล์เดิมทุกรอบ)"""
    exe = shutil.which("ffmpeg")
    if not exe:
        raise SystemExit("✘ ไม่มี ffmpeg ใน PATH (ใช้ตัดหัวเสียงสกิล)")
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "cut.ogg"
        r = subprocess.run([exe, "-v", "error", "-y", "-ss", f"{cut:.3f}", "-i", str(src), "-map_metadata", "-1",
                            "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", "6", str(out)],
                           capture_output=True, text=True)
        if r.returncode or not out.is_file():
            raise SystemExit(f"✘ ffmpeg ตัดเสียง {src.name} ไม่ได้: {r.stderr.strip()}")
        return out.read_bytes()


def patch_util(text):
    """util.js: stopwatch() ตัวแรกของสกิลเริ่มนับจาก lead (core.js ตั้งก่อนเรียก def.run) = ข้ามท่าเงื้อ"""
    old = re.search(r"export function stopwatch\(\) \{.*?\n\}", text, re.S)
    if not old:
        raise SystemExit("✘ util.js: หา stopwatch() ไม่เจอ")
    new = ('let nextLead = 0;\n'
           '/** (No Animation) core.js ตั้งก่อนเรียก def.run แล้วล้างทันที — stopwatch() ตัวแรกของสกิล (const T = stopwatch() บรรทัดแรก) ได้ค่านี้ */\n'
           'export function setNextLead(seconds) {\n'
           '    nextLead = seconds;\n'
           '}\n\n'
           'export function stopwatch() {\n'
           '    // (No Animation) ไม่มีท่าเงื้อ -> นาฬิกาเริ่มที่จังหวะแรกของสกิล (LEAD ใน core.js) = กดแล้วออกผลทันที จังหวะถัดไปห่างเท่าเดิม\n'
           '    const t0 = system.currentTick, lead = nextLead;\n'
           '    nextLead = 0;\n'
           '    return () => (system.currentTick - t0) / 20 + lead;\n'
           '}')
    return text[:old.start()] + new + text[old.end():]


def patch_core(text, leads):
    """core.js: ไม่ตั้ง property mb:skill (แพ็กนี้ไม่มี player.json) -> แทนด้วยเล่นเสียงสกิลจากสคริปต์ / สกิลเริ่มที่ LEAD
       (21 ต.ค.) ไม่ค้างสถานะร่ายรอท่าจบ (SKILL_LEN ของแพ็ก Epic Fight = ความยาวท่า — แพ็กนี้ไม่มีท่า) = แบบเดิมของแพ็กนี้"""
    imp = 'import { SKILL_LEN } from "./skill_len";\n'
    if imp in text:
        text = text.replace(imp, "const SKILL_LEN = {};   // (No Animation) ไม่มีท่า -> ไม่ค้างสถานะร่ายรอท่าจบ (tools/build_noanim.py)\n")
    old = re.search(r"function setSkillPose\(player, n\) \{.*?\n\}", text, re.S)
    if not old:
        raise SystemExit("✘ core.js: หา setSkillPose ไม่เจอ")
    new = ('const poseNow = new Map();  // (No Animation) playerId -> เลขท่าสกิลที่กำลังร่าย\n'
           'function setSkillPose(player, n) {\n'
           '    // (No Animation) ไม่มีท่า + ไม่มี player.json (ใช้คู่ Clothes) -> ไม่ตั้ง entity property / เล่นเสียงสกิลจากสคริปต์แทนเลเยอร์อนิเมชั่น\n'
           '    poseNow.set(player.id, n);\n'
           '    if (n > 0) playSkillSounds(player, n, () => poseNow.get(player.id) === n);\n'
           '}')
    t = text[:old.start()] + new + text[old.end():]
    run = "        await def.run(player, ctx);\n"
    if t.count(run) != 1:
        raise SystemExit("✘ core.js: หา await def.run(player, ctx) ไม่เจอ/เจอซ้ำ")
    t = t.replace(run, "        setNextLead(LEAD[id] ?? 0);           // (No Animation) สกิลเริ่มที่จังหวะแรกเลย\n"
                       "        const running = def.run(player, ctx); // const T = stopwatch() ของสกิลรันตรงนี้ (ก่อน await แรก)\n"
                       "        setNextLead(0);\n"
                       "        await running;\n")
    cast = t.index("async function cast(")
    t = (t[:cast] + "// (No Animation) สกิล -> วินาทีในคลิปเดิมที่สกิล \"ทำอะไร\" ครั้งแรก (ท่าเงื้อก่อนหน้านั้นตัดทิ้ง) — tools/build_noanim.py LEAD_AT\n"
         f"const LEAD = {json.dumps(leads)};\n\n" + t[cast:])
    first = t.index("\n", t.index("import ")) + 1
    t = t[:first] + 'import { playSkillSounds } from "./skill_sounds";\nimport { setNextLead } from "./util";\n' + t[first:]
    return t


def scythe_anims():
    """ท่าตีเคียวต้นฉบับ -> 2 ท่าต่อไม้ (playAnimation ทีละ controller):
         _arms = แขน/ลำตัว override_previous_animation (ทับท่าตีของเกม)  _legs = ราก/เอว/ขา บวกเพิ่ม
       ความยาว = เวลาออกท่าในต้นฉบับ (จบเองแล้วเบลนด์ออก 0.1 แบบ blend_transition เดิม) / head ต้นฉบับเป็น 0 ทั้งหมด -> ไม่ใส่ (ไม่ทับการหันหัว)"""
    src = jsonc.load(str(SCYTHE_SRC))["animations"]
    out = {}
    for i, (name, length) in enumerate(SCYTHE_STEPS, 1):
        a = src[name]
        bones = {b: v for b, v in a["bones"].items() if b != "head"}
        arms = {b: v for b, v in bones.items() if b in SCYTHE_ARM_BONES}
        legs = {b: v for b, v in bones.items() if b not in SCYTHE_ARM_BONES}
        out[f"animation.mb.na_scythe_attack_{i}_arms"] = {"animation_length": length, "override_previous_animation": True, "bones": arms}
        out[f"animation.mb.na_scythe_attack_{i}_legs"] = {"animation_length": length, "bones": legs}
    return {"format_version": "1.8.0", "animations": out}


# ═════════════════════════════ ประกอบแพ็ก ═════════════════════════════

def particle_index(rp):
    out = {}
    for p in (rp / "particles").glob("*.json"):
        try:
            d = jsonc.load(str(p))["particle_effect"]
            out[d["description"]["identifier"]] = (p, d)
        except Exception:
            pass
    return out


def _ids_in(root, key):
    """id -> ไฟล์ (geometry / animations / render_controllers) ทั้งโฟลเดอร์"""
    out = {}
    for p in sorted(root.rglob("*.json")):
        try:
            d = jsonc.load(str(p))
        except Exception:
            continue
        if key == "minecraft:geometry":
            for g in d.get(key, []) if isinstance(d, dict) else []:
                out[g["description"]["identifier"]] = p
        else:
            for k in (d.get(key) or {}) if isinstance(d, dict) else {}:
                out[k] = p
    return out


def entity_files(srp, sbp):
    """(21 ต.ค.) ENTITIES: BP + RP client entity + โมเดล / ท่า / RC / ลาย ที่อ้าง -> ({rel: bytes}, particle id ที่อ้าง)"""
    geo = _ids_in(srp / "models", "minecraft:geometry")
    anim = _ids_in(srp / "animations", "animations")
    acs = _ids_in(srp / "animation_controllers", "animation_controllers")
    rcs = _ids_in(srp / "render_controllers", "render_controllers")
    out, parts = {}, set()

    def add(p):
        out["RP/" + p.relative_to(srp).as_posix()] = p.read_bytes()
    for name in ENTITIES:
        out[f"BP/entities/{name}.json"] = (sbp / f"entities/{name}.json").read_bytes()
        rp = srp / f"entity/{name}.entity.json"
        add(rp)
        d = jsonc.load(str(rp))["minecraft:client_entity"]["description"]
        for g in (d.get("geometry") or {}).values():
            add(geo[g])
        for a in (d.get("animations") or {}).values():
            add(acs[a] if a.startswith("controller.") else anim[a])
        for rc in d.get("render_controllers", []):
            add(rcs[rc if isinstance(rc, str) else next(iter(rc))])
        for t in (d.get("textures") or {}).values():
            src = next((srp / (t + e) for e in (".png", ".tga") if (srp / (t + e)).is_file()), None)
            if src is None:
                raise SystemExit(f"✘ {rp.name}: ไม่มีลาย {t}")
            add(src)
        parts |= set((d.get("particle_effects") or {}).values())
    return out, parts


def flat_src():
    """(21 ต.ค.) แพ็กหลักแยกโฟลเดอร์ย่อยตามอาวุธแล้ว (tools/reorg_pack.py) แต่ตัวสร้างนี้เขียนตามโครงเดิม
       -> อ่านจากสำเนาแบบเดิม (tools/flatten_pack.py) ที่ _work/flat_noanim (สร้างใหม่ทุกรอบ — ของรอบก่อนลงถังขยะ)"""
    global SRC
    if not Path(str(SRC), "RP", "animations", "core").is_dir():      # (PackPath "/" ชี้ที่ใหม่เอง -> ใช้ Path ธรรมดาเช็ค)
        return
    import flatten_pack
    out = WORK / "_work" / "flat_noanim"
    if out.exists():
        ps = ("Add-Type -AssemblyName Microsoft.VisualBasic; "
              f"[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory('{out}', 'OnlyErrorDialogs', 'SendToRecycleBin')")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
        if out.exists():
            raise SystemExit(f"✘ ย้าย {out} ลงถังขยะไม่ได้")
    flatten_pack.flatten(SRC, out)
    print(f"  ต้นทาง: สำเนาแบบไม่แยกโฟลเดอร์ของแพ็กหลัก -> {out}")
    SRC = out


def build(old):
    files = {}                                                     # rel -> bytes
    srp, sbp = SRC / "RP", SRC / "BP"
    for rel in OLD_KEEP:
        data = (old / rel).read_bytes()
        if rel.startswith("RP/attachables/"):
            data = strip_variant_anims(data.decode("utf-8")).encode("utf-8")
        files[rel] = data
    # BP
    for it in ITEMS:
        data = (sbp / f"items/{it}.json").read_bytes()
        if it in ITEM_USE_ANIM:
            t = data.decode("utf-8-sig")
            m = re.search(r'^([ \t]*)"minecraft:use_modifiers"', t, re.M)
            if not m or '"minecraft:use_animation"' in t:
                raise SystemExit(f"✘ items/{it}.json: หา use_modifiers ไม่เจอ / มี use_animation อยู่แล้ว")
            t = (t[:m.start()] + f'{m.group(1)}// (No Animation) ท่าใช้ของเกม (ตัวผู้เล่นของเกมไม่มีท่าของแพ็ก Epic Fight)\n'
                 f'{m.group(1)}"minecraft:use_animation": "{ITEM_USE_ANIM[it]}",\n' + t[m.start():])
            data = t.encode("utf-8")
        files[f"BP/items/{it}.json"] = data
    scripts = {}
    for s in SCRIPTS_FROM_SRC:
        # (20 ต.ค.) แพ็กหลักย้ายสกิลไป BP/scripts/skills/ (import "../core") — แพ็กนี้เก็บชั้นเดียว -> คืน import เป็น "./"
        scripts[s] = (sbp / "scripts" / s).read_text(encoding="utf-8").replace('from "../', 'from "./')
    leads = skill_leads()
    print("  สกิลเริ่มทันที (ตัดท่าเงื้อ วินาที):", ", ".join(f"{k} {v:g}" for k, v in leads.items()))
    scripts["util.js"] = patch_util(scripts["util.js"])
    scripts["lore.js"] = patch_lore_na(scripts["lore.js"])
    scripts["core.js"] = patch_core((sbp / "scripts/core.js").read_text(encoding="utf-8"), leads)
    scripts["input.js"] = INPUT_JS.replace("__WEAPON__", json.dumps(WEAPON_KEY, ensure_ascii=False))
    table, trims = skill_sound_table(variant_leads(leads))
    scripts["skill_sounds.js"] = SOUNDS_JS.replace("__TABLE__", json.dumps(table))
    scripts["scythe_combo.js"] = SCYTHE_JS.replace("__STEPS__", json.dumps([s for _n, s in SCYTHE_STEPS]))
    scripts["guard_na.js"] = GUARD_JS
    scripts["main.js"] = MAIN_JS
    for s, t in scripts.items():
        files[f"BP/scripts/{s}"] = t.encode("utf-8")
    # RP: อาวุธใหม่
    frozen = {k: old / f"RP/models/entity/weapon-models/na_{k}.geo.json" for k, _t, _b in NEW_WEAPONS.values()}
    if FREEZE_NA_WEAPON_GEOS and all(p.exists() for p in frozen.values()):
        print("  โมเดลอาวุธใหม่ 3 ชิ้น: ใช้ไฟล์เดิมของแพ็กนี้ (FREEZE_NA_WEAPON_GEOS)")
        for k, p in frozen.items():
            files[f"RP/models/entity/weapon-models/na_{k}.geo.json"] = p.read_bytes()
    for rel in EXTRA_FROM_SRC:
        files[rel] = (SRC / rel).read_bytes()
    for key, (bones, w, h) in ({} if FREEZE_NA_WEAPON_GEOS and all(p.exists() for p in frozen.values()) else weapon_geos(old / "RP")).items():
        geo = {"format_version": "1.16.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.na_{key}", "texture_width": w, "texture_height": h,
                            "visible_bounds_width": 8, "visible_bounds_height": 8, "visible_bounds_offset": [0, 1.5, 0]},
            "bones": bones}]}
        files[f"RP/models/entity/weapon-models/na_{key}.geo.json"] = jtext(geo, [HEAD, "โครงคาตานะของแพ็กนี้ (ท่าถือคาตานะของผู้ใช้) + เมชจากแพ็กทำงาน"]).encode("utf-8")
    for item, (key, tex, back) in NEW_WEAPONS.items():
        files[f"RP/attachables/mb_{key}.json"] = jtext(attachable(item, key, tex, back), [HEAD]).encode("utf-8")
        png = tex.split("/")[-1] + ".png"
        files[f"RP/textures/attachables/{png}"] = (srp / "textures/attachables" / png).read_bytes()
    # (21 ต.ค.) อาวุธชุดใหม่ — สร้างใหม่ทุกรอบ ยกเว้นไฟล์ที่ผู้ใช้เปิดแก้แล้ว (หัวไฟล์ไม่มี HEAD = Blockbench เขียนทับ)
    new2_backs, roots = {}, {}
    for key, (bones, w, h, back_root) in new_weapon_geos(old / "RP").items():
        roots[key] = back_root
        rel = f"RP/models/entity/weapon-models/na_{key}.geo.json"
        prev = old / rel
        if prev.exists() and HEAD not in prev.read_text(encoding="utf-8-sig"):
            print(f"  {rel}: ผู้ใช้แก้แล้ว -> ใช้ไฟล์เดิม")
            files[rel] = prev.read_bytes()
        else:
            geo = {"format_version": "1.16.0", "minecraft:geometry": [{
                "description": {"identifier": f"geometry.na_{key}", "texture_width": w, "texture_height": h,
                                "visible_bounds_width": 8, "visible_bounds_height": 8, "visible_bounds_offset": [0, 1.5, 0]},
                "bones": bones}]}
            files[rel] = jtext(geo, [HEAD, "อาวุธชุดใหม่ (21 ต.ค.): เมชในมือของแพ็กทำงาน -> โครงถือคาตานะ/ขวานของแพ็กนี้ + ชุดสะพายหลังผูก body"]).encode("utf-8")
    for item, (key, tex, hold, _hg, _hb, _bg) in NEW_WEAPONS2.items():
        new2_backs[key] = (roots[key], hold)
        files[f"RP/attachables/mb_{key}.json"] = jtext(attachable(item, key, tex, roots[key], hold), [HEAD]).encode("utf-8")
        png = tex.split("/")[-1] + ".png"
        files[f"RP/textures/attachables/{png}"] = (srp / "textures/attachables" / png).read_bytes()
    files["RP/animations/na_weapon_holds.animation.json"] = jtext(hold_anims(new2_backs), [HEAD, "หอก/เคียว/อาวุธชุดใหม่: ซ่อนชุดสะพายตอนถือมือหลัก / ซ่อนชุดในมือตอนใส่มือซ้าย"]).encode("utf-8")
    # (24 ต.ค.) ธนู: ท่าตัวธนูตอนง้าง/ปล่อย (จาก Bow-Aim / Bow-Aim-End ของแพ็กทำงาน) + หอก Lance พลิกตอนง้างปา
    files["RP/animations/na_bow.animation.json"] = jtext(bow_anims(), [
        HEAD, "ธนูในมือ: Bow-Aim / Bow-Aim-End ของแพ็กทำงาน เฉพาะชิ้นใต้ bow_hand (เวลาเท่าแพ็ก Epic Fight) / หอก Lance ง้างปา = พลิกแบบตรีศูล"]).encode("utf-8")
    files["RP/animation_controllers/na_bow.ac.json"] = jtext(BOW_AC, [HEAD, "ธนูในมือ: idle -> draw (กดค้าง) -> release (ปล่อยหลังง้าง >= 0.3 วิ) -> idle"]).encode("utf-8")
    # (21 ต.ค.) entity ของอาวุธ (ลูกธนู / หอกที่ปา-ปัก)
    ent_files, ent_parts = entity_files(srp, sbp)
    files.update(ent_files)
    files["RP/animations/na_scythe_attack.animation.json"] = jtext(scythe_anims(), [
        HEAD, f"ท่าตีเคียว 3 ไม้ จาก {SCYTHE_SRC.name} ของแอดออน Yume Shirokane ต้นฉบับ (เล่นจาก BP/scripts/scythe_combo.js)",
        "_arms = แขน/ลำตัว ทับท่าตีของเกม / _legs = ราก/เอว/ขา บวกบนท่าเดิน / ความยาว = เวลาออกท่าในต้นฉบับ"]).encode("utf-8")
    # ไอคอน
    it_src = jsonc.load(str(srp / "textures/item_texture.json"))["texture_data"]
    tdata = {}
    for ic in ICONS:
        path = it_src[ic]["textures"]
        tdata[ic] = {"textures": path}
        files[f"RP/{path}.png"] = (srp / f"{path}.png").read_bytes()
    files["RP/textures/item_texture.json"] = jtext({"resource_pack_name": "Epic Fight - No Animation",
                                                    "texture_name": "atlas.items", "texture_data": tdata}).encode("utf-8")
    # particle ที่สคริปต์เรียก (+ ที่ particle เรียกต่อ)
    pidx = particle_index(srp)
    alltext = "\n".join(scripts.values())
    want = {i for i in re.findall(r'"((?:mb|shadow):[A-Za-z0-9_\-]+)"', alltext) if i in pidx}
    want |= {i for i in ent_parts if i in pidx}                    # (21 ต.ค.) ทางลูกธนู (client entity)
    todo = list(want)
    while todo:
        p, d = pidx[todo.pop()]
        for ref in re.findall(r'"((?:mb|shadow):[A-Za-z0-9_\-]+)"', p.read_text(encoding="utf-8-sig")):
            if ref in pidx and ref not in want:
                want.add(ref)
                todo.append(ref)
    missing_tex = []
    for pid in sorted(want):
        p, d = pidx[pid]
        files[f"RP/particles/{p.name}"] = p.read_bytes()
        tex = d["description"].get("basic_render_parameters", {}).get("texture")
        if tex:
            src = next((srp / (tex + ext) for ext in (".png", ".tga", "") if (srp / (tex + ext)).is_file()), None)
            if src is None:
                missing_tex.append((pid, tex))
            else:
                files["RP/" + src.relative_to(srp).as_posix()] = src.read_bytes()
    # เสียง: id ที่สคริปต์เรียก + ตารางเสียงสกิล
    sd = jsonc.load(str(srp / "sounds/sound_definitions.json"))["sound_definitions"]
    ids = set(re.findall(r'"(mb\.[a-z0-9_.]+)"', alltext))
    ids |= {sid for cues in table.values() for _t, sid in cues}
    defs, missing_snd = {}, []
    for nid, (sid, cut) in sorted(trims.items()):                  # เสียงยาวทั้งท่า ตัดหัวออกเท่า lead
        ids.discard(nid)
        d = copy.deepcopy(sd[sid])
        for s in d.get("sounds", []):
            nm = s["name"] if isinstance(s, dict) else s
            src = next((srp / (nm + ext) for ext in (".ogg", ".wav") if (srp / (nm + ext)).is_file()), None)
            if src is None:
                raise SystemExit(f"✘ {sid}: ไม่มีไฟล์เสียง {nm}")
            new = f"sounds/mb/na/{Path(nm).name}_cut{round(cut * 1000)}"
            files[f"RP/{new}.ogg"] = trim_sound(src, cut)
            if isinstance(s, dict):
                s["name"] = new
            else:
                d["sounds"][d["sounds"].index(s)] = new
        defs[nid] = d
    for sid in sorted(ids):
        if sid not in sd:
            missing_snd.append(sid)
            continue
        defs[sid] = sd[sid]
        for s in sd[sid].get("sounds", []):
            nm = s["name"] if isinstance(s, dict) else s
            src = next((srp / (nm + ext) for ext in (".ogg", ".wav", ".fsb") if (srp / (nm + ext)).is_file()), None)
            if src is None:
                missing_snd.append(f"{sid} -> {nm}")
            else:
                files["RP/" + src.relative_to(srp).as_posix()] = src.read_bytes()
    files["RP/sounds/sound_definitions.json"] = jtext({"format_version": "1.20.20", "sound_definitions": defs}).encode("utf-8")
    report = {"particles": len(want), "sounds": len(defs), "missing_tex": missing_tex, "missing_snd": missing_snd}
    return files, report


def validate(files):
    errs = []
    for rel, data in files.items():
        if rel.endswith(".json"):
            try:
                json.loads(jsonc.strip(data.decode("utf-8-sig")))
            except Exception as e:
                errs.append(f"{rel}: {e}")
    for forbidden in ("BP/entities/player.json", "RP/entity/player.entity.json"):
        if forbidden in files:
            errs.append(f"{forbidden}: ห้ามมี (ชนกับ Clothes)")
    geos = set()
    for rel, data in files.items():
        if rel.startswith("RP/models/") and rel.endswith(".json"):
            for g in json.loads(jsonc.strip(data.decode("utf-8-sig")))["minecraft:geometry"]:
                geos.add(g["description"]["identifier"])
    anims = set()
    for rel, data in files.items():
        if rel.startswith("RP/animations/"):
            anims |= set(json.loads(jsonc.strip(data.decode("utf-8-sig")))["animations"])
        if rel.startswith("RP/animation_controllers/"):                  # (24 ต.ค.) ตัวคุมท่าของ attachable (ธนู na_bow)
            acs = json.loads(jsonc.strip(data.decode("utf-8-sig")))["animation_controllers"]
            anims |= set(acs)
            for an, ac in acs.items():
                for sn, st in ac["states"].items():
                    for t in st.get("transitions", []):
                        if list(t)[0] not in ac["states"]:
                            errs.append(f"{rel}: {an} {sn} -> ไม่มี state {list(t)[0]}")
    items = {json.loads(jsonc.strip(files[f"BP/items/{i}.json"].decode("utf-8-sig")))["minecraft:item"]["description"]["identifier"] for i in ITEMS}
    att_ids = set()
    for rel, data in files.items():
        if rel.startswith("RP/attachables/"):
            d = json.loads(jsonc.strip(data.decode("utf-8-sig")))["minecraft:attachable"]["description"]
            att_ids.add(d["identifier"])
            for g in d["geometry"].values():
                if g not in geos:
                    errs.append(f"{rel}: ไม่มี {g}")
            for a in d.get("animations", {}).values():
                if a not in anims:
                    errs.append(f"{rel}: ไม่มีท่า {a}")
            for tex in d["textures"].values():
                if not tex.startswith("textures/misc/") and f"RP/{tex}.png" not in files:
                    errs.append(f"{rel}: ไม่มีลาย {tex}")
    if items - att_ids:
        errs.append(f"ไอเทมที่ไม่มีโมเดล: {sorted(items - att_ids)}")
    # (21 ต.ค.) client entity (ลูกธนู / หอก): โมเดล / ท่า / RC ที่อ้างต้องมี + มีคู่ BP
    rcs = set()
    for rel, data in files.items():
        if rel.startswith("RP/render_controllers/"):
            rcs |= set(json.loads(jsonc.strip(data.decode("utf-8-sig")))["render_controllers"])
    bp_ents = {json.loads(jsonc.strip(d.decode("utf-8-sig")))["minecraft:entity"]["description"]["identifier"]
               for r, d in files.items() if r.startswith("BP/entities/")}
    for rel, data in files.items():
        if not rel.startswith("RP/entity/"):
            continue
        d = json.loads(jsonc.strip(data.decode("utf-8-sig")))["minecraft:client_entity"]["description"]
        if d["identifier"] not in bp_ents:
            errs.append(f"{rel}: ไม่มี BP entity {d['identifier']}")
        for g in (d.get("geometry") or {}).values():
            if g not in geos:
                errs.append(f"{rel}: ไม่มี {g}")
        for a in (d.get("animations") or {}).values():
            if a not in anims:
                errs.append(f"{rel}: ไม่มีท่า {a}")
        for rc in d.get("render_controllers", []):
            n = rc if isinstance(rc, str) else next(iter(rc))
            if n not in rcs:
                errs.append(f"{rel}: ไม่มี RC {n}")
    for i in range(1, len(SCYTHE_STEPS) + 1):                      # scythe_combo.js เรียก animation.mb.na_scythe_attack_<ไม้>_<arms|legs>
        for part in ("arms", "legs"):
            if f"animation.mb.na_scythe_attack_{i}_{part}" not in anims:
                errs.append(f"scythe_combo.js: ไม่มีท่า animation.mb.na_scythe_attack_{i}_{part}")
    sd = json.loads(jsonc.strip(files["RP/sounds/sound_definitions.json"].decode("utf-8")))["sound_definitions"]
    for sid, d in sd.items():
        for s in d.get("sounds", []):
            nm = s["name"] if isinstance(s, dict) else s
            if not any(f"RP/{nm}{ext}" in files for ext in (".ogg", ".wav", ".fsb")):
                errs.append(f"เสียง {sid}: ไม่มีไฟล์ {nm}")
    return errs


def main():
    write = "--write" in sys.argv
    stamp = time.strftime("%Y%m%d-%H%M%S")
    flat_src()
    files, rep = build(DST)          # ของเดิมที่ใช้ต่อ (OLD_KEEP) อ่านจากแพ็กนี้เอง — รันซ้ำได้ (ไฟล์พวกนั้นถูกคัดลอกผ่านทุกรอบ)
    errs = validate(files)
    cur = {p.relative_to(DST).as_posix() for p in DST.rglob("*") if p.is_file() and p.parts[len(DST.parts)] in ("BP", "RP")}
    add = sorted(set(files) - cur)
    gone = sorted(cur - set(files))
    same = sum(1 for r in files if r in cur and (DST / r).read_bytes() == files[r])
    print(f"แพ็ก: {DST}")
    print(f"  ไฟล์ใหม่ทั้งหมด {len(files)} (เหมือนเดิม {same} / เพิ่ม {len(add)} / ลบ {len(gone)}) — particle {rep['particles']} เสียง {rep['sounds']}")
    for g in gone:
        print("    ลบ", g)
    if rep["missing_tex"] or rep["missing_snd"]:
        print("  ⚠ หาไม่เจอ:", rep["missing_tex"], rep["missing_snd"])
    if errs:
        for e in errs:
            print("  ✘", e)
        raise SystemExit("✘ ตรวจไม่ผ่าน — ไม่เขียน")
    if not write:
        print("(ดูอย่างเดียว — ใส่ --write เพื่อเขียน)")
        return
    bk = WORK / "_backup" / f"noanim_{stamp}"
    shutil.copytree(DST, bk)
    print(f"  สำรองแพ็กเดิมทั้งโฟลเดอร์ -> {bk}")
    for g in gone:
        (DST / g).unlink()
    for rel, data in files.items():
        p = DST / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists() or p.read_bytes() != data:
            p.write_bytes(data)
    for d in sorted({p for p in DST.rglob("*") if p.is_dir()}, key=lambda x: -len(x.parts)):
        if not any(d.iterdir()):
            d.rmdir()
    out = DST / f"{DST.name}.mcaddon"
    # (8 ต.ค.) ใน .mcaddon: สุ่ม UUID + ล็อก JS/JSON (V2/tools/addon_lock.py แบบ Test Addon Project) — โฟลเดอร์แพ็กไม่ถูกแตะ
    sys.path.insert(0, str(Path(r"E:\Auto Clothes\Auto Clothes - V2") / "tools"))
    import addon_lock
    zfiles = {rel: (DST / rel).read_bytes() for rel in sorted(files)}
    if "--no-lock" not in sys.argv and addon_lock.lock_enabled():
        zfiles = addon_lock.lock_files(zfiles)
    addon_lock.write_mcaddon(zfiles, out)
    vers = [".".join(map(str, json.loads((DST / f"{k}/manifest.json").read_text(encoding="utf-8-sig"))["header"]["version"])) for k in ("BP", "RP")]
    print(f"  เขียนแล้ว + แพ็ก {out.name} ({len(files)} ไฟล์ / BP {vers[0]} RP {vers[1]} — ขึ้นเวอร์ชันเองก่อน import)")


if __name__ == "__main__":
    main()
