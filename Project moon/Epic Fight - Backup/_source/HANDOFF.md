# Prompt สำหรับเปิดแชทใหม่ (คัดลอกทั้งก้อนไปวาง)

---

## งาน
Minecraft **Bedrock addon** ที่ `E:\Project\Project moon\Epic Fight\Epic Fight`
เปลี่ยนโมเดล+อนิเมชั่นผู้เล่นเป็นท่าดาบคาตานะ Epic Fight (Onimaru Kunitsuna)

**แพ็กอ้างอิง (อ่านได้ ห้ามแก้เด็ดขาด):** `E:\Project\Project moon\รวมมิต\Titanfall\Titanfall`
เป็นแพ็กที่รันได้จริงทั้งสองแพลตฟอร์ม → เวลาไม่แน่ใจว่าเขียนยังไงให้ปลอดภัย ให้ไปดูว่า Titanfall ทำยังไงแล้วลอกโครงมา

## ข้อจำกัดที่ห้ามละเมิด
- ต้องรันได้ **ทั้ง** vanilla Bedrock (Mojang) และ **NetEase 我的世界 จีน** → เขียนที่ common denominator (molang ระดับ 1.18.40) ส่วนที่เป็นของเฉพาะแพลตฟอร์ม/เวอร์ชันใหม่ ให้แยกบล็อก + คอมเมนต์กำกับว่าลบได้
- **JSON เป็นหลัก** ใช้ Script API เท่าที่จำเป็นจริง ๆ เท่านั้น (ตอนนี้ยังไม่ใช้เลย และอยากให้เป็นแบบนั้นต่อ)
- namespace = `mb`
- ห้ามใช้ query ใหม่ ๆ เช่น `q.is_spectator` (1.20.60+) ในเงื่อนไข render controller — ถ้าเอนจินไม่รู้จัก query ทั้งบรรทัดจะ compile ไม่ผ่าน แล้ว **ตัวละครหายทั้งตัว**
- ห้ามใส่อนิเมชั่น vanilla ที่ใหม่เกิน 1.21 เข้า animations map โดยไม่กำกับคอมเมนต์ว่าลบได้

## สถาปัตยกรรมที่ทำไปแล้ว (v1.0.7 — build ผ่าน validate หมดแล้ว)

**หลักการออกแบบ (ห้ามพัง):**
- โมเดล Epic Fight ใช้ชื่อ bone `PRoot/PWaist/PBody1/PBody2/PHead/PRightArm1-2/PLeftArm1-2/PRightLeg1-2/PLeftLeg1-2` ซึ่ง**ไม่ชนกับ vanilla** (`head`/`body`/`rightArm`) → อนิเมชั่นเดิมของเกมเลยกลายเป็น no-op ปล่อยให้เล่นต่อได้ไม่ต้องลบ
- ห่อ `root` ของ vanilla ไม่ใช่แทนที่ (แพตเทิร์นเดียวกับ `controller.animation.not_paperdoll` ของ Titanfall)
- ตรรกะชัก/เก็บดาบอยู่ใน `scripts.pre_animation` ล้วน ๆ (ไม่ใช้ entity property ไม่ใช้ script)

**ไฟล์สำคัญ:**
| ไฟล์ | หน้าที่ |
|---|---|
| `RP/entity/player.entity.json` | หัวใจทั้งหมด — override `minecraft:player`, animations map 53 ตัวของ vanilla + ของเรา, molang ใน pre_animation, render controller list |
| `RP/animation_controllers/mb_root.ac.json` | เรียก `root` เดิม + `c.mb_body` + `mb.head_look` |
| `RP/animation_controllers/mb_player_body.ac.json` | state machine 17 สถานะ (ยืน/เดิน/วิ่ง/ย่อ/กระโดด × ชุด 1-2) |
| `RP/render_controllers/mb_player.rc.json` | 2 ตัว: `mb_player_body` (สกินผู้เล่น) + `mb_player_sword` (ดาบ) |
| `RP/models/entity/EpicFight_body.geo.json` | ตัวคน — cube 11 bone, UV ตรงผังสกิน 64×64 มาตรฐาน (แขนกว้าง 3 = slim/Alex) |
| `RP/models/entity/EpicFight_sword.geo.json` | ดาบ — โครง bone ครบ 16 ตัว เหลือแค่ poly_mesh 2 ก้อน (`bone`=ดาบมือขวา 298 poly, `bone2`=ฝัก/มือซ้าย 712 poly) |
| `_source/EpicFight.geo.json` | โมเดลตัวเต็มต้นฉบับ **ไม่ได้อยู่ใน RP แล้ว** ถ้าแก้โมเดลใน Blockbench ให้แก้ไฟล์นี้แล้ว split ใหม่ |
| `RP/textures/entity/epicfight_player.png` | 1024×1024 เป็น UV ของ **ดาบ+ฝักล้วน ๆ ไม่มีส่วนตัวคน** |
| `BP/items/onimaru_kunitsuna.json` | ไอเทม format 1.20.60 + `menu_category` |
| `RP/attachables/mb_onimaru_kunitsuna.json` | ซ่อนสไปรต์ดาบ 2D ในมือ (geometry.mb_empty) |

**ความหมายของชุดท่า:** ชุด 2 = ดาบอยู่ในฝัก (ค่าเริ่มต้น), ชุด 1 = ชักดาบออก
ตี 1 ครั้ง → ชักออก / ไม่ตี 4 วิ → เก็บเข้าฝัก คุมด้วย `v.mb_last_attack` + `v.mb_drawn` + `v.mb_blend`
**ตอนไม่ได้ถือดาบ** → `v.mb_drawn = 0` ตลอด → ค้างท่าชุด 2 ทุกสถานะ (ได้ท่าเดิน/วิ่ง/ย่อครบทั้งแขนขา) ส่วนดาบไม่ถูกวาดเลยเพราะ render controller ปิดให้

**เหตุผลที่แยกตัวคนกับดาบเป็นคนละ geometry:** render controller หนึ่งตัวใช้ texture ได้แบบเดียว แต่ตัวคนต้องใช้ `texture.default` (= สกินจริงของผู้เล่น) ส่วนดาบต้องใช้ `epicfight_player.png` — และ**จงใจไม่ใช้ `part_visibility`** เพราะไม่แน่ใจว่าซ่อน bone แม่แล้วลูกหายด้วยไหม (ดาบอยู่ใต้ `PRightArm2`) Titanfall เองก็ไม่ใช้ `part_visibility` ที่ไหนเลย แต่ใช้หลาย render controller พร้อมกัน แต่ละตัวมี geometry+texture ของตัวเอง

**สวิตช์ดีบักที่เหลืออยู่:** `v.mb_enable` ใน `pre_animation` — ตั้ง 0 = กลับไปใช้ steve เดิมทั้งหมด (ถ้าตั้ง 0 แล้วยังไม่เห็นตัว = `player.entity.json` โหลดไม่ผ่าน)

## สถานะตอนนี้
Build ผ่าน validate ครบ (JSON พัง 0 ไฟล์, animation short name ครบ, geometry/render controller/texture/item icon resolve หมด) แต่ **ยังไม่เคยเทสในเกมเลย** manifest อยู่ที่ 1.0.7 ทั้ง BP และ RP, BP ใช้ `"dependencies": []` ตามแบบ Titanfall → ต้องเปิด BP กับ RP เองทั้งคู่

## สิ่งที่ต้องทำต่อ
1. **เสี่ยงสุด: `poly_mesh` (format 1.12.0 + `normalized_uvs: true`) จะเรนเดอร์ไหม** — ถ้าเข้าเกมแล้วเห็นตัวคนเป็นสกินตัวเองแต่ดาบไม่โผล่ = poly_mesh ใช้ไม่ได้ ต้องแปลงดาบเป็น cube
2. หัวอาจหันเยอะไป — ท่า `Stand-Sword-*` ก้มหัวไว้อยู่แล้ว ~30° แล้ว `animation.mb.head_look` ไปบวกทับ ปรับตัวคูณใน `RP/animations/mb_extra.animation.json`
3. มุมมองบุคคลที่ 1 มือว่างเปล่า (ซ่อนไอเทมไว้) ถ้าจะแก้ต้องทำโมเดล `.1st` แยกแบบ Titanfall
4. ถ้าภายหลังมีอนิเมชั่นเปลี่ยนชุดตอนเดิน/วิ่ง/ย่อ (`Walk-Sword-1-2` ฯลฯ) ให้แยก state ใน `mb_player_body.ac.json` แบบเดียวกับที่ทำกับ `stand`

## หมายเหตุเรื่องเครื่องมือ
- เขียนสคริปต์ Python ให้เขียนลงไฟล์ก่อนแล้วค่อยรัน **อย่าส่งผ่าน heredoc** (Git Bash เครื่องนี้ทำ backslash เพี้ยน) และตั้ง `PYTHONIOENCODING=utf-8` เพราะ console เป็น cp874 ปริ้นภาษาไทย/จีนแล้วพัง
- มีสคริปต์ validate + zip เป็น `.mcaddon` อยู่แล้ว (ถ้าหาไม่เจอให้เขียนใหม่: ลบคอมเมนต์ `//` ออกก่อน parse, เช็ก cross-reference ทุกอย่าง, แล้ว zip เฉพาะ `BP/` กับ `RP/`)

## เริ่มยังไง
**อ่านไฟล์ในโฟลเดอร์งานให้เข้าใจของเดิมก่อน อย่าเพิ่งแก้อะไร** แล้วค่อยบอกว่าจะทำอะไร

จากนั้นผมจะบอกอาการที่เจอในเกม
