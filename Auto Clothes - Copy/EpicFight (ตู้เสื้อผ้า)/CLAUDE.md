# Epic Fight → Minecraft Bedrock — คู่มือส่งต่องาน (อ่านก่อนแตะไฟล์)

ไฟล์นี้คือ "ความจำ" ของโปรเจกต์ ใช้ต่องานในแชทใหม่ได้ทันที
Claude Code ที่เปิดในโฟลเดอร์นี้จะอ่านอัตโนมัติ / แชทอื่นให้วางทั้งไฟล์เป็น prompt แรก
อัปเดตล่าสุด: 16 ก.ย. 2026 — **แชทใหม่เริ่มที่ข้อ 8 (งานแรก) ได้เลย**

---

## 0. กฎเหล็กจากเจ้าของโปรเจกต์

1. **ห้ามแก้ไฟล์ใน `D:\bedrock-samples-v1.26.40.27-preview-full`** — ไฟล์เกมจริง อ่านอย่างเดียว ใช้เป็น "หลักฐาน" เวลาต้องการรู้ว่าเกมทำอะไรยังไง
2. **ทำเฉพาะที่ขอ** — เคยโดนเตือน "ผมให้เพิ่มแค่อนิเมชั่น" ตอนไปเปลี่ยนชื่อ alias/โครงสร้างเกินคำสั่ง เพิ่ม ≠ รื้อ
3. **ท่าตีและท่าโดนตีห้าม skip ด้วยการเคลื่อนที่** — เล่นจนจบคลิปก่อน (ตัวจับเวลา `v.mb_st` + ความยาวคลิปคุมอยู่ทุก state) ยกเว้น **กดตีต่อ** ตัดเข้าไม้ถัดไปได้ตั้งแต่ครึ่งคลิป (`v.mb_combo_cut` 18 ก.ย.) และท่าเก็บท่าหลังตีถูกท่าเดิน/วิ่งตัดได้ (`v.mb_react_lock_e = 0`)
4. **ค่าที่ผู้ใช้ "ล็อค" แล้วห้ามแตะ**: ท่าถือไอเทมมุมมองที่ 3 ใน `RP/models/entity/mb_held_item.geo.json` + คลิป `animation.mb.held_item_tp`
5. **ห้ามเดา ต้องอ่านไฟล์จริง** — ผู้ใช้ตรวจจับได้ทุกครั้งที่เดา (เคยเดา geometry สไปรต์ผิด, เคยอ่านรูปผิดแล้วบอกว่าใช้ได้) ถ้าไม่แน่ใจให้บอกว่าเป็นสมมติฐานและระบุว่าจะรู้ผลได้ยังไง
6. **ผู้ใช้ทดสอบเองในเกม** และ import แพ็กเข้าโลกใหม่เองทุกครั้ง — งานของเราคือแก้ไฟล์ในโปรเจกต์ + ตรวจด้วยเครื่องมือให้ผ่านก่อนส่ง แล้วบอกให้ชัดว่าต้องดูอะไร
7. คุยภาษาไทย ศัพท์เทคนิคภาษาอังกฤษ ตอบกระชับ ไม่ต้องขอโทษยืดยาว ยอมรับตรง ๆ เมื่อผิด

---

## 1. โปรเจกต์คืออะไร

พอร์ตม็อด Java **Epic Fight** มาเป็นแอดออน Bedrock: โมเดลผู้เล่นแบบใหม่ (ลำตัว/แขน/ขาแยกท่อนบน-ล่าง) + state machine ท่าต่อสู้ + คาตานะ `mb:onimaru_kunitsuna` + **ขวาน `mb:axe` / มีดคู่ `mb:dagger` (ยกมาจาก Epic Fight 4 พร้อมสกิล 3 ตัว/ชิ้น 17 ก.ย.)** + ตู้เสื้อผ้า (สกิน/ทรงผม/ที่คาดผม) + ทำให้ไอเทม vanilla ตามมือโมเดลใหม่
เกมที่ใช้: **Bedrock 1.26.40.27 preview** (มีหอก wooden_spear…copper_spear, เครื่องมือทองแดง)
**หอก Epic Fight `mb:spear` (ทวนจอมมาร + สกิล + ชุดท่า S) ถอดออกทั้งหมด 17 ก.ย. ตามคำสั่ง — ผู้ใช้มี backup เอง; สำเนาไฟล์ที่ลบอยู่ใน `Epic Fight - backup*` ของผู้ใช้**

**(17 ก.ย. รอบค่ำ) โหมดปกติถูกล็อกปิดแล้ว** — `v.mb_combat = 1.0` ตายตัวใน pre_animation (ผู้ใช้เลิกใช้; ไอเทม `mb:combat_toggle` ไม่มีผล) plumbing ของโหมดปกติยังอยู่ทั้งหมด อยากได้กลับให้แก้บรรทัดเดียว (มีคอมเมนต์บอก)
เดิมมี 2 โหมด สลับด้วย `v.mb_enable` (สคริปต์ BP ตั้งให้):
- **เปิด combat** → วาด `geometry.mb_player_body` (โมเดล Epic Fight) + ตัวคุมท่า `controller.animation.mb_player_body`
- **ปิด combat / มุมมองที่ 1 / paperdoll** → วาด `geometry.humanoid.custom` (steve) + `controller.animation.player.root` ของเกม

---

## 2. โฟลเดอร์ทั้งหมดที่เกี่ยว

| ที่ | คืออะไร | แตะได้ไหม |
|---|---|---|
| `D:\Project moon\Epic Fight\Epic Fight\EpicFight\` | **โปรเจกต์หลัก** `RP/` + `BP/` + ไฟล์นี้ (ย้ายลงโฟลเดอร์ย่อย 14 ก.ย. — เครื่องมือทุกตัวชี้ path ใหม่แล้ว 16 ก.ย.) | ✅ นี่คือที่ทำงาน |
| `D:\Project moon\Epic Fight\Epic Fight\tools\` | เครื่องมือตรวจ/สร้าง (ดูข้อ 6) | ✅ |
| `D:\Project moon\Epic Fight\Epic Fight\last-model.bbmodel` / `armor-model.bbmodel` / **`axe-model.bbmodel` / `dagger-model.bbmodel` / `all-weapons-model.bbmodel`** | โปรเจกต์ Blockbench ของผู้ใช้: ตัว+คาตานะ (ทำอนิเมชั่น) / ตัว+เกราะแยกท่อน (ข้อ 7.10) / ตัว+ขวาน / ตัว+มีดคู่ / **ตัว+คาตานะ+ขวาน+มีดคู่ในโปรเจกต์เดียว** (สร้างด้วย `tools/build_weapon_rig.py` — ทับ 3 ไฟล์นี้ทุกครั้งที่รัน ถ้าผู้ใช้แก้ rig เองแล้วอย่ารัน; bone อาวุธชื่อเดียวกับในเกม: คาตานะ `bone3/bone/bone2`, ขวาน `axe-main`, มีดคู่ `main-dagger-1/2`, `main-dagger-body-1/2`) วิธีทำงาน: เปิด rig → Animate → Load Animation File (ไฟล์ใน RP/animations) → แก้ → Save All Animations → `node tools/fix_spin.js` — ⚠ โปรเจกต์ last-model ของผู้ใช้ยังจำไฟล์ `Spear-*.animation.json` ที่ลบไปแล้ว ถ้ากด Save All จะสร้างไฟล์กลับมา (ไม่พัง แค่ขยะ) ให้เอาออกจาก panel ก่อน | ✅ |
| `D:\Project moon\Epic Fight\Epic Fight 4\` | ต้นทางของขวาน/มีดคู่/สกิล (NOTE.md ของมันอธิบายสกิล/particle/เสียงละเอียด) | อ่านอ้างอิง ห้ามแก้ |
| `D:\Project moon\Epic Fight\Epic Fight - backup*`, `_baseline_backup`, `_source` | สำเนาเก่าของผู้ใช้ | อ่านได้ ไม่ต้องยุ่ง |
| `D:\bedrock-samples-v1.26.40.27-preview-full\` | **ไฟล์เกมจริง** (resource_pack, behavior_pack, metadata, documentation) | ❌ อ่านอย่างเดียว |
| `D:\Project moon\Addon general\Clothes\Clothes-Ex\` | แอดออนตู้เสื้อผ้าต้นทาง (ถูก merge เข้า Epic Fight แล้ว) | อ่านอ้างอิง |
| `D:\Project moon\Addon general\Clothes\tools\build.py` + `wardrobe.json` | ตัวสร้าง `BP/scripts/cosmetics.js` ของ Clothes (ใน Epic Fight แก้ cosmetics.js ตรง ๆ ได้) | อ้างอิง |
| `D:\Project moon\รวมมิต\Titanfall\Titanfall\` | แพ็กอ้างอิง (หุ่นกับคนคุมแยกกัน, attachable 200+ ไฟล์) | อ่านอ้างอิง |
| `C:\Users\mongk\AppData\Roaming\Minecraft Bedrock\Users\16183383607317049372\games\com.mojang\minecraftWorlds\<id>\` | โลกที่ใช้เทส — **เปลี่ยน id ทุกครั้งที่ import** | เขียนได้ผ่าน sync เท่านั้น |

### วิธีที่แพ็กเข้าเกม (สำคัญ เคยทำให้เสียเวลาหลายรอบ)
- เกมโหลดแพ็กจาก **สำเนาในโฟลเดอร์โลก** ไม่ใช่จากโปรเจกต์ แก้ในโปรเจกต์แล้วต้องเข้าโลกถึงเห็นผล
- ผู้ใช้มีขั้นตอน import ของตัวเอง: สร้าง**โลกใหม่ + UUID ใหม่ + version บวก 1** ทุกครั้ง (ตอนนี้ 1.0.130) ดังนั้นแค่แก้ไฟล์ในโปรเจกต์ให้เสร็จ แล้วบอกให้ "เข้าเกมแบบเดิม" พอ
- `tools/sync_to_world.js --write` หาโลกล่าสุดที่มีแพ็ก Epic Fight ให้เองแล้วคัดลอกทับ — **ห้ามคัดลอก manifest.json เด็ดขาด** (UUID ในโลกกับโปรเจกต์คนละตัว ทับแล้วแพ็กหลุดจากโลก) สคริปต์ข้ามให้แล้ว
- โลกเก่าจะถูกลบ/เปลี่ยน id บ่อย อย่า hardcode path โลก

---

## 3. แผนที่ไฟล์ในแพ็ก

### RP
- `entity/player.entity.json` — **หัวใจ** แทน player.entity.json ของเกมทั้งไฟล์ → ต้องมี alias ของ vanilla ครบ (ดูข้อ 5) มีตัวแปร `v.mb_*` ทั้งหมด, geometry map, texture map, render_controllers list, animations alias
- `animation_controllers/mb_root.ac.json` — สลับ `root` (vanilla) ↔ `c.mb_body` (Epic Fight) ตาม `v.mb_enable`/มุมมอง; มี `init` state (สำคัญ: `initial_state` ไม่รัน on_entry และ controller ซ้อนจะไม่เริ่มจนกว่าจะมี transition จริง)
- `animation_controllers/mb_player_body.ac.json` — state machine โหมด combat **45 state**: init, stand/stand_draw/stand_drawn/stand_sheathe, walk*/run*/crouch*/jump, attack (dispatcher) + attack_draw(_end) + attack_1..3(_end), swim*, hurt(dispatcher)+hurt_1..3, bow_draw, **trident_hold/trident_end** (ปาสามง่าม), **sleep**, **mine**, **ride_horse**
  (**ไม่มี state `skill` / `skill_end` แล้ว** — ถอดออก 14 ก.ย. ตามคำสั่ง “เอาอนิเมชั่น Skill-Spear ออก”: สกิลยังทำงานครบ แต่เล่นท่าเดิมต่อไป ไม่ล็อคท่า)
  (`eat` / `shield_hold` / `shield_end` ถูกย้ายออกไปเป็นเลเยอร์แขนแล้ว ไม่มีในไฟล์นี้)
- `animation_controllers/mb_leg_layer.ac.json` — **เลเยอร์เฉพาะขา: ท่านั่งเรือ/รถราง** (off/sit) ท่อนบนยังเล่นท่าถืออาวุธตามปกติ
- `animation_controllers/mb_arm_layer.ac.json` — **เลเยอร์เฉพาะแขน: ท่ากางโล่ + ท่ากิน** (off / hold_[n|g]_[l|r] / end_* / eat) mb_root เรียก "หลัง" c.mb_body เพื่อทับเฉพาะแขน คลิปมาจาก `animations/mb_arm_layer.animation.json` (สร้างด้วย `tools/build_arm_layer.js` ตัดเหลือ bone แขน + ติด `override_previous_animation`)
- `render_controllers/mb_player.rc.json` — ตัวคน (`mb_player_body`), steve (`player.first_person`/`third_person` ใช้ `Array.skins[q.variant]`), คาตานะ (`mb_player_sword`), **ขวาน/มีดคู่ (`mb_player_axe`/`mb_player_dagger`)**, หอก (`mb_player_spear`), ทรงผม/ที่คาดผม (`bunny.head`/`bunny.band`)
- `render_controllers/mb_default.rc.json` — ของ attachable: `mb_default` (geometry.mb_empty = ซ่อน), `mb_sword_item`, **`mb_held_item`**; `mb_weapon.rc.json` = ของ attachable ขวาน/มีดคู่ (ยกมาจาก EF4) (ไอเทม vanilla: สลับ geometry ตาม `q.is_first_person`)
- `models/entity/EpicFight_body.geo.json` — `geometry.mb_player_body` 41 bones: `PRoot→PWaist→PBody1→PBody2→PRightArm1→(rightArm)→PRightArm2→mb_hand_r3→mb_hand_r→rightItem` (pivot [-6,14,1]) ซ้ายเหมือนกัน, ขา `PRightLeg1→PRightLeg2`, `PHead`; มี helper bone ชื่อ vanilla (`body`,`head`,`rightArm`,`rightLeg`,`rightBoot`,…) ไว้ให้เกราะ/ของเกาะ — **Blockbench เขียนทับไฟล์นี้ทุกครั้งที่ export**
- `models/entity/EpicFight_sword.geo.json` (คาตานะ `bone3` ใต้ PRightArm2 pivot [-6,14,1] rot [90,0,-90] + เมชอยู่ใน `bone` ลูกของ bone3 + ฝัก `bone2`) (**Blockbench export ทับเมื่อไหร่ชื่อ bone อาจกลับเป็นของเดิม ต้องตั้งชื่อ bone ในโปรเจกต์ให้ตรง**), `mb_katana_item.geo.json` (เวอร์ชันสำหรับ attachable โหมดปกติ), `mb_empty.geo.json`, `black_head*.geo.json`, `headband.geo.json` (bone `mb_band`)
- **`models/entity/axe-epicfight.geo.json` / `dagger-epicfight.geo.json`** = โมเดล attachable ของผู้ใช้จาก EF4 (binding `'rightarm'`/`'leftarm'`/`'body'` พิมพ์เล็กล้วน — EF4 พิสูจน์แล้วว่าพิมพ์ใหญ่เกมหาไม่เจอ; ห้ามแก้ ผู้ใช้ export ทับเอง) → **`mb_player_axe.geo.json` / `mb_player_dagger.geo.json`** = ฉบับ "วาดเป็นส่วนของตัวละครตอน combat" (โครง P* + bone อาวุธเดิมแขวนใต้ PRightArm2/PLeftArm2/PBody2 ตัดชุดสะพายหลังทิ้ง) สร้างด้วย `tools/build_weapon_geo.py` ห้ามแก้มือ
- `models/entity/mb_player_armor.geo.json` — **กลับมาใหม่ 17 ก.ย. (รอเทส)** ทับ `geometry.player.armor.helmet/chestplate/leggings/boots` ของเกม = เกราะแยกท่อนตามโมเดล สร้างจาก `armor-model.bbmodel` ด้วย `tools/build_armor_pieces.py` (ห้ามแก้มือ) โครง: anchor ชื่อ vanilla pivot steve → bone ชื่อ P* pivot โมเดลเรา (ดูข้อ 7.10) **ลบไฟล์นี้ = กลับไปใช้เกราะเกม** (รอบ 13 ก.ย. ที่เพี้ยนคือ `build_armor.py` ตัวเก่า pivot ไม่ตรง steve — เลิกใช้แล้ว)
- `models/entity/mb_worn_head.geo.json` — ทับ `geometry.mob_head` / `geometry.player_head` ของเกม เติม `"binding": "'head'"` เพราะของเดิมไม่ระบุ binding เลยไปเกาะโครง vanilla ที่ไม่ถูกวาดในโหมด combat (= หัวที่สวมหันตามลำตัวไม่ตามหัว) **ลบไฟล์นี้ = กลับไปเหมือนเดิม**
- `models/entity/mb_clothes.geo.json` — หมวก/ทรงตัว/หน้าอก จาก Skill - Clothes (สร้างด้วย `tools/build_clothes.py` สานโครง P* + เปลี่ยนชื่อ bone `bone*` ที่ชนกับดาบ)
- `models/entity/mb_held_item.geo.json` (มุมมอง 3, **ล็อค**) / `mb_held_item_fp.geo.json` (มุมมอง 1) — `geometry.mb_held_item(_fp)`: bone `rightitem` + `binding: q.item_slot_to_bone_name(c.item_slot)` + `texture_meshes` (เอนจินปั้นไอคอนเป็น 3D)
- `animations/` — คลิปของผู้ใช้ (ทำใน Blockbench): `1-EpicFight` (ชุด 1 ชักดาบ), `2-EpicFight` (ชุด 2 ในฝัก), **`Axe-Move-EpicFight` + `Axe-Attack-EpicFight` (ชุด A) / `Dagger-Move-EpicFight` + `Dagger-Attack-EpicFight` (ชุด D) / `Skill-EpicFight` (Skill-Axe-1..3, Skill-Dagger-1..3) — สร้าง 17 ก.ย. เป็นสำเนาชุด 1 — **ตอนนี้ขวาน (18 ก.ย.) และมีดคู่ (17 ก.ย.) เป็นคลิปของผู้ใช้แล้ว เหลือ Skill-* ที่ยังเป็นสำเนา** — ผู้ใช้แก้ใน axe-model/dagger-model.bbmodel; ชื่อไฟล์ใส่ -Move- เพราะ `axe-epicfight.animation.json` (คลิปท่าถือของ attachable จาก EF4) ชื่อชนกันบน Windows**, `mb_weapon_holds` (`axe_off_hide`/`axe_invis`/… จาก EF4), `normal-EpicFight` (มือเปล่า + Eat/Hold-Shield), `Global-EpicFight` (อาวุธ vanilla + Hold-Shield-Normal2), `1-Nomal-Attack-EpicFight` (ตีคาตานะ 3 ไม้ + End), `2-Nomal-Attack-EpicFight` (ท่าชักตี), `normal-Attack-EpicFight` (ตีมือเปล่า + Bow-Normal-Attack), `Global-Attack-EpicFight`; ของเรา: `mb_extra` (head_look, swim_pose, item_hold), `mb_item_gatk` (`animation.model.new` เหวี่ยง rightItem ตอนตี Global), `mb_held_item` (held_item_fp/_tp)
- `attachables/` — `mb_onimaru_kunitsuna.json` (**18 ก.ย.** เหลือหน้าที่เดียว = ชุดสะพายหลังตอนใส่มือซ้าย: geometry `mb_katana_back` (bone `katana-offhand-body` จากโมเดล EF4 ของผู้ใช้ binding 'body') + คลิป `katana-t-off-hand` ของผู้ใช้ + เท็กซ์เจอร์ `textures/attachables/katana-epicfight.png`; มือหลัก/มุมมอง 1 ซ่อนด้วย scale 0 `mb.katana_back_hide`; ไอเทม `allow_off_hand` แล้ว; `offhand_guard.js` ไม่ไล่อาวุธ Epic Fight ออกจากมือซ้าย (BACK_OK) เพราะมันไปอยู่หลัง), **`mb_axe.json` / `mb_dagger.json`** (จาก EF4: ท่าถือ f/t_main/off ของผู้ใช้ + `off_hide`; ดัดแปลง = `item` จำกัดผู้เล่น, ตัด w1-3 ที่อ่าน q.variant, และ **มือหลัก+มุมมอง 3+เปิด combat → เล่น `invis` (ซ่อนทั้งชิ้น) ไม่เล่น `t_main`** อ่านสถานะผ่าน `c.owning_entity->v.mb_enable ?? 0` — ประกาศ `variable.mb_enable` public แล้ว; มือซ้าย = ชุดสะพายหลัง binding 'body' ทำงานทั้งสองโหมด), **`mb_item_*.json` 299 ไฟล์** (สร้างโดย `tools/build_items.py` ห้ามแก้มือ)
- `textures/entity/` — `epicfight_player.png` (UV คาตานะ/ตัว), `mb_empty.png`, `clothes_skin/clothe1..7.png` (ชุด = สกินทั้งตัว HD 512/1024 หัวโปร่งใส), `head_skin/`, `headband.png`
- `particles/` (20 ไฟล์) + `textures/particle/` + `sounds/mb/*.ogg` + `sound_definitions.json` — ของสกิลขวาน/มีดคู่ ยกมาจาก EF4 ทั้งชุด (id เดิม: `mb:axe_skill_*`, `shadow:*`, `mb:shadow_*`, เสียง `mb.axe1-3` `mb.dagger1-3`) — ของสกิลหอกเก่าถอดออกแล้ว

### BP
- `entities/player.json` — component group `bunny:clothe_0..7` (→ `minecraft:variant`), `bunny:head_0..3` (→ mark_variant), **`bunny:skin_0..15` (→ skin_id แบบบิต)** + event ชื่อเดียวกัน
  **skin_id เป็นบิต** (13 ก.ย.): 1 = ที่คาดผม, 2 = หมวก, 4 = ทรงตัว, 8 = หน้าอก — ใส่พร้อมกันได้ `wardrobe.js` รวมเป็นเลขเดียวแล้วสั่ง `bunny:skin_<mask>` ทีเดียว (สั่งทีละหมวดไม่ได้ เพราะ component group ตั้ง skin_id ทั้งก้อน)
- `scripts/main.js → menu_ui.js` (ฟอร์มตู้เสื้อผ้า, custom command `bunny:menu`, item component `bunny:cosmetic_menu`), `wardrobe.js` (triggerEvent + dynamic property จำค่า + restore ตอน spawn), `cosmetics.js` (ทะเบียนหมวด), **`core.js` / `util.js` / `skill_axe.js` / `skill_dagger.js` / `lore.js`** (เครื่องยนต์สกิลจาก EF4 — ปุ่มปรับใน `CFG` หัวไฟล์สกิล; `lore.js` มีคาตานะด้วยแล้วตั้งแต่ 17 ก.ย.), **`offhand_guard.js`** (ถือ `mb:onimaru_kunitsuna` มือขวา = มือซ้ายต้องว่าง คืนของเข้ากระเป๋าทุก 5 tick — ย้ายมาจาก `spear_skill.js` ที่ลบไปพร้อมหอก)
- `animation_controllers/mb_input.ac.json` — ตัวจับปุ่มสกิล (จาก EF4 ตัด state ดาบยาว): ย่อ+ตี = สกิล 1 / ย่อ+กดค้าง = สกิล 2 / ย่อ+กระโดด = สกิล 3 → `/tag @s add mbc_<id>` → core.js (ทดสอบเดี่ยว ๆ: `/tag @s add mbc_axe1`) — `entities/player.json` มี `animations`/`scripts.animate` เรียกมัน + **property `mb:skill` (int 0-9 client_sync)** = สัญญาณ สกิล→ท่า (core.js `setSkillPose()` → `player.setProperty('mb:skill', N)`; ใช้แทน variant ของ EF4 เพราะตู้เสื้อผ้าใช้ variant อยู่)
- `items/` — `axe.json` / `dagger.json` (จาก EF4: `allow_off_hand` + `use_modifiers`/`food` = ปุ่มกดค้าง), `onimaru_kunitsuna.json`, `combat_toggle.json` (สูตร `use_modifiers`/`food` ที่ทำให้ `q.is_using_item` เป็นจริง = ใช้เป็นปุ่มกดได้ ถ้าจะทำสกิลใหม่ให้ลอกจากตัวนี้)
- `@minecraft/server 2.7.0` — **ไม่มี `world.beforeEvents.chatSend`** แล้ว (เคยทำสคริปต์ทั้งไฟล์ตายตั้งแต่โหลด) ต้อง guard ด้วย `?.`

---

## 4. ระบบทำงานยังไง (สรุปตรรกะ)

### น้ำหนักชุดท่า — ทุก state ผสม 6 ชุดด้วยน้ำหนักรวม = 1.0 เสมอ (A/D เพิ่ม 17 ก.ย.)
```
v.mb_w_n = 1 - v.mb_armed                       ชุด Normal (มือเปล่า)
v.mb_w_g = v.mb_armed * v.mb_gw                 ชุด Global (อาวุธ vanilla ทุกชนิด)
v.mb_w_a = v.mb_armed * (1-v.mb_gw) * v.mb_ax   ชุด A (ขวาน mb:axe — Axe-Move/Axe-Attack)
v.mb_w_d = v.mb_armed * (1-v.mb_gw) * (1-v.mb_ax) * v.mb_dg          ชุด D (มีดคู่ — Dagger-Move/Dagger-Attack)
v.mb_w_1 = v.mb_armed * (1-v.mb_gw) * (1-v.mb_ax) * (1-v.mb_dg) * v.mb_blend      ชุด 1 (คาตานะชักออก)
v.mb_w_2 = v.mb_armed * (1-v.mb_gw) * (1-v.mb_ax) * (1-v.mb_dg) * (1-v.mb_blend)  ชุด 2 (คาตานะในฝัก)
```
`mb_ax`/`mb_dg` เฟดตาม `v.mb_hold_axe`/`v.mb_hold_dagger` (0.25 วิ) `v.mb_ef_weapon` = คาตานะ|ขวาน|มีดคู่ (ไม่เข้าชุด Global) ทุก state ใน ac มีบรรทัด `mb.<x>_a` + `mb.<x>_d` (state ชัก/เก็บดาบชี้ `mb.stand_*`/`mb.swim_*`) ความยาวท่าตีของแต่ละชิ้นอยู่ที่บรรทัด `v.mb_atk_len_* = v.mb_hold_axe/dagger ? …`
**คลิปสกิล (Skill-*) ยังเป็นสำเนาคาตานะชุด 1** (ชุด A ขวาน / ชุด D มีดคู่ เป็นของผู้ใช้แล้ว ความยาวท่าตี: ขวาน 0.8/0.3/0.9 เก็บท่า 0.4 (สูงสุดของ 0.4/0.3/0.2917), มีดคู่ 0.4/0.3/0.3/0.6 เก็บท่า 0.37) = ภาพเหมือนคาตานะจนกว่าผู้ใช้จะแก้ (คาตานะไม่ถูกวาดตอนถือขวาน คีย์ bone/bone2/bone3 ในสำเนาเลยไม่มีผล; bone อาวุธจริงคือ `axe-main` / `main-dagger-1` `main-dagger-2` `main-dagger-body-1/2` — คีย์เพิ่มในคลิปเดียวกันได้)
**วิธีเพิ่ม "ชุดท่า" ให้อาวุธใหม่** (ทำกับขวาน/มีดคู่ 17 ก.ย. sim ผ่าน): เฟด `v.mb_<x>` แบบเดียวกับ `mb_gw` → น้ำหนักใหม่ `v.mb_w_<x> = armed*(1-gw)*x` และคูณ `(1-x)` เข้า w_1/w_2 → ทุก state ใน ac เติม `mb.<state>_<x>: v.mb_w_<x>` (state ชัก/เก็บดาบชี้ท่ายืน/ว่ายของอาวุธนั้น) → alias ชุดใหม่ + ไฟล์คลิปที่เริ่มจากสำเนาชุด 1 → เติมชุดใน sim.js/atkcheck.js/fix_spin.js
`mb_armed`/`mb_gw`/`mb_blend` เฟดด้วยตัวจับขอบ (edge detect) ใน pre_animation — **ห้ามใส่ `!v.is_paperdoll` ในเงื่อนไขถือไอเทม** (pre_animation รันหลายรอบ/เฟรม ค่าพลิกจะรีเซ็ตนาฬิกาตลอด)

### ตัวแปรสำคัญ (player.entity.json pre_animation — ลำดับสำคัญ!)
`v.mb_master=1` → `melee_spear_equipped` + guard `??` ตัวแปรหอก vanilla → `v.mb_hold_sword` (คาตานะ) → `v.mb_katana_like` (= hold_sword) → `v.mb_hold_axe`/`v.mb_hold_dagger` → `v.mb_ef_weapon` → `v.mb_wg_sword/axe/pick/shovel/hoe/range/new` → `v.mb_other_weapon` → `v.mb_global` → `v.mb_weapon` → **`v.mb_block` / `v.mb_bow` / `v.mb_bow_draw` / `v.mb_eat`** → เฟด armed/gw → swing (`v.mb_swing_t`) → `v.mb_atk_cd`, `v.mb_hurt_lock` (ต้องอยู่**ก่อน**) → `v.mb_can_attack` → ความยาวคลิป `v.mb_atk_len_1/2/3/e/d/de` (คาตานะ 0.2/0.8/0.6/1.0, มือเปล่า 0.3, Global 0.4/0.5/0.4, End 0.4) → `v.mb_react_lock=1.0` (ตี ห้ามขัด), `v.mb_react_lock_e=0.3` (ท่าเก็บท่า ขัดได้) → hurt (`v.mb_hurt_t`, `v.mb_hurt_stage` 1→2→3 ถ้าโดนซ้ำใน 2 วิ) → drawn/blend → weights → move flags (`mb_walk/run/sneak/sneak_walk/air/swim`) → item knobs `v.mb_item_*`

### คอมโบตี
`attack` dispatcher → `attack_1` (ตั้ง `v.mb_combo_t`, `v.mb_atk_next=2`) → ถ้ากดอีกหลังคลิปจบ → `attack_2` → `attack_3` → วน 1; ไม่กด → `attack_N_end` (ตั้ง `v.mb_combo_end_t`) → `stand_drawn`/`stand`
คาตานะในฝัก (`v.mb_blend<0.5`) กดตี → `attack_draw` (ชักพร้อมตี) → นับเป็นไม้ 1
`mb.item_gatk` ซ้อนใน attack_* ด้วยน้ำหนัก `v.mb_w_g` (ขยับเฉพาะ rightItem; ใช้ `anim_time_update: q.life_time - v.mb_combo_t` เพื่อไม่รีสตาร์ทข้าม state)
ท่าไม้ 3 คาตานะหมุน 340° → คลิปตีของผู้ใช้รุ่นปัจจุบันห่อเองแล้ว (คีย์สุดท้าย 0.6 `pre [0,340,0] / post [0,0,0]`) ท่าเก็บท่า End-3 เริ่มที่ 0 → `tools/fix_spin.js` (แก้ 18 ก.ย. ให้อ่าน pre/post ออก — รุ่นก่อนเขียน `null` ลง End-3 เพราะอ่านไม่ออก ซ่อมกลับแล้ว) รันแล้วจะรายงาน "ถูกต้องอยู่แล้ว" ไม่แตะไฟล์; ถ้าผู้ใช้ export แบบไม่ห่อ (จบที่ 340) สคริปต์จะใส่คีย์ 0.125 pre 360/post 0 ให้ End-3 เหมือนเดิม — **เหลือแค่คาตานะใน JOBS** ขวาน/มีดคู่เป็นคลิปผู้ใช้ห้ามแตะ

### ท่าใช้ไอเทม (ใหม่)
`bow_draw` (`Bow-Normal-Attack` — **ใช้กับหน้าไม้ด้วย**), `trident_hold`/`trident_end` (`Hold-Attack-Trident` + `-End` ปาสามง่าม), `sleep` (`Sleep`, เข้าเมื่อ `q.is_sleeping` — ทิศหัวเตียงเอนจินหมุนตัวให้เอง) — เข้าได้จาก `stand` ตอนยืนนิ่ง; โดนตีขัดได้เสมอ
**กิน (`Eat-Normal`) ย้ายไปเป็นเลเยอร์แขนแล้ว** (13 ก.ย.) = เดินไปกินไปได้

**`q.blocking` อย่างเดียวเชื่อไม่ได้** — Bedrock กางโล่ด้วยการย่อ ค่านี้เลยเป็นจริงตอนกดย่อเฉย ๆ ทั้งที่ไม่มีโล่ ต้อง `&& v.mb_has_shield` (เช็กโล่ทั้งมือขวา/มือซ้ายด้วย `is_item_name_any` แบบที่เกมใช้เอง)

**กางโล่ไม่ใช่ state แล้ว** — เป็นเลเยอร์เฉพาะแขน (`controller.animation.mb_shield`) ทับท่าที่ c.mb_body วางไว้ ลำตัว/ขา เดินวิ่งย่อกระโดดได้ตามปกติระหว่างกางโล่
กลไก: คลิปฉบับตัดเหลือ bone แขน + `override_previous_animation: true` (= ล้าง bone พวกนั้นกลับ bind pose ก่อนทับ ไม่ไปบวกกับท่าเดิน) ทุก state มีคลิปเดียวน้ำหนัก 1.0 เสมอ — **ห้ามใส่สองคลิปหารน้ำหนักกันใน state เดียว** เพราะตัวหลังจะ override ล้างของตัวแรกทิ้ง
แยกท่า 4 แบบ: `_l`/`_r` = โล่อยู่มือซ้าย(offhand)/มือขวา(mainhand) × `_n`/`_g` = มือเปล่า/ถืออาวุธ (ถือโล่สองข้าง = ซ้ายชนะ; โล่อยู่มือขวา = มือหลักไม่มีอาวุธ -> `_g_r` แทบไม่ถูกใช้)
ชื่อคลิปต้นฉบับของแต่ละช่องอยู่ในตาราง `WANT` ของ `tools/build_arm_layer.js` (รันแล้วมันพิมพ์คู่ที่จับได้ + ช่องที่ยังยืมคลิปอื่นอยู่ให้ดู) เพิ่มคลิปใหม่ให้ตั้งชื่อตามลิสต์แล้วรันใหม่ ไม่ต้องแก้ JSON ที่อื่น
ยังไม่มี `Eat-Global`/`Bow-Global` — ผู้ใช้จะทำ พอมีให้เพิ่ม alias + น้ำหนักในสองบรรทัด

### สกิลขวาน/มีดคู่/คาตานะ + ท่าสกิล (17 ก.ย.)
(รอบค่ำ: สกิลดาบยาว 3 ตัวจาก EF4 มาแล้ว — `skill_katana.js`, particle `mb:katana_*`/`mb:wave_fire_*`/`shadow:rush_*`, เสียง `mb.katana2/3`, mb_input `kat_*`, lore, `Skill-Katana-1..3` เลข 7-9)
ปุ่ม (mb_input.ac.json ฝั่ง BP) → tag `mbc_axe1..3` / `mbc_dagger1..3` / `mbc_katana1..3` → `core.js` `cast()` (คูลดาวน์ dynamic property, ล็อกเดิน/กล้องด้วย inputPermissions, กันค้าง 30 วิ) → `setSkillPose(N)` = `player.setProperty('mb:skill', N)` (1-3 ขวาน / 4-6 มีดคู่ / 7-9 คาตานะ / 0 จบ)
ฝั่ง RP: `v.mb_skill = q.property('mb:skill')` (บรรทัด**ท้ายสุด**ของ pre_animation จงใจ — ถ้า property ใช้กับผู้เล่นไม่ได้จะพังแค่บรรทัดนี้) → state `skill` ใน mb_player_body (ทุก state มี transition `skill` ต่อจาก `hurt`; ในสกิลโดนตีไม่ขัด; ออกเมื่อ mb_skill = 0 หรือเกิน 30 วิ → stand/stand_drawn) น้ำหนักในสกิล = `v.mb_skill == N` ตัวเดียวเป็น 1
เนื้อสกิล/particle/เสียง/ตัวเลข = ของ EF4 ทั้งดุ้น ดูรายละเอียดใน `Epic Fight 4/NOTE.md` (§6-7) ปรับที่ `CFG` ในไฟล์สกิล

**(18 ก.ย. เย็น) "ทุกสกิลสัมพันธ์กับอนิเมชั่น"** — ผู้ใช้ทำคลิป `Skill-Axe-1..3` (1.25/1.9/1.5 วิ) และ `Skill-Katana-1..3` (2.1/1.6/2.7 วิ) แล้ว (`Skill-Dagger-*` ยังเป็นสำเนา รอผู้ใช้)
- กติกา: **สกิลห้ามถูก skip ด้วยอะไรทั้งนั้น (ตี/โดนตี/เดิน) แต่กดสกิลกลางท่าตี = ตัดท่าตีเข้าสกิลทันที** — ฝั่ง RP เป็นอยู่แล้ว (state `skill` ออกได้ทางเดียวคือ mb_skill = 0; ทุก state ตี/เดิน/โดนตี มี transition `skill`) ฝั่ง BP `cast()` กันกดซ้อน
- ฝั่ง BP ทุกสกิลใช้นาฬิกา `stopwatch()` + `waitUntil(T, วินาที)` (util.js) = เวลาในคลิป, `animLen` = ความยาวคลิป → `run()` รอจนครบ animLen แล้ว `finish()` ตั้ง mb:skill = 0 → ท่ากลับ stand (คลิปทุกตัว hold_on_last_frame ถ้า BP ช้ากว่าคลิปจะค้างเฟรมสุดท้ายแป๊บนึง)
- เวลาออกฤทธิ์ (ผู้ใช้กำหนด): ขวาน `at` 0.62 / 0.3 (หมุนถึงจบคลิป `duration` 1.6) / 0.60 — คาตานะ 1: particle ฟัน `mb:katana_slash_x`+ควัน 0.8→1.5, **พุ่ง 8 บล็อกใน 1.0→1.5** (ผู้ใช้แก้รอบสอง "พุ่งแค่ 0.5 วิ" และแก้ `at` ในไฟล์เองด้วย — ผู้ใช้แก้ CFG ตรง ๆ ได้), **ปิดท่า 2.1** / 2: คลื่น 0.3 และ 0.6 / 3: เสียง+กล่องดาเมจ 0.6→2.0, particle ชุด `shadow:rush_*` 0.8→2.0, **ปิดท่า 2.2** (คลิปจบ 2.7, `stopSound: mb.katana3` ตัดเสียง 2.16 วิที่ลากเลย)
- **ปิดท่า (close)** = particle `mb:katana_slash` (ไฟล์ของผู้ใช้ 18 ก.ย. — กล่องเส้นฟัน 0.5 วิ) เล่น**บนตัวศัตรูที่โดนสกิลนี้ไปแล้วเท่านั้น** (ไม่มีใครโดน = ไม่มี particle/ดาเมจปิดท่า — ผู้ใช้ย้ำ) + `burst()` ดาเมจรัว (คาตานะ 1: 1 แต้ม × 5 / คาตานะ 3: 4 หัวใจ × 5) ห่างกัน `every` 10 tick + `stun()` ชะงัก 0.6 วิ (slowness ระดับ 30 + clearVelocity) — รันแบบ detach ต่อหลังคลิปจบ
  - ⚠ **ช่วงอมตะของเกม ~10 tick**: ดาเมจที่ไม่มากกว่าครั้งก่อนภายในช่วงนั้นถูกกลืน → `every` ต่ำกว่า 10 = โดนจริงน้อยครั้งลง (ถ้าผู้ใช้อยาก "รัว" เร็วกว่า 2 ครั้ง/วิ ต้องยอมให้บางครั้งหาย หรือรวมดาเมจเป็นครั้งเดียว) — `applyDamage` ของสคริปต์ไม่มีตัวเลือกข้ามช่วงอมตะ (ตรวจ wiki /damage 18 ก.ย. ไม่มี)
- particle ที่แก้ให้ตรงช่วง: `mb_katana_slash_x` `active_time` = `variable.fx_life > 0 ? fx_life : 0.7` (สคริปต์ส่ง fx_life = เวลาที่เหลือถึง 1.5 ให้ทั้งตัวข้างหน้าและรอยตามทาง) / `mb_katana_slash_smoke` `max_lifetime` 3→0.7 / `shadow_rush_*` 4 ไฟล์ `active_time` 2.16→1.2 (เลิกผูกกับความยาวเสียงแล้ว; `RUSH_SECONDS` ใน EF4/tools/build_particles.py ไม่เกี่ยวกับแพ็กนี้) — ไฟล์ particle ห้ามใส่คอมเมนต์ (Snowstorm)
- ขวานสกิล 3 ล็อกเดิน+กล้องตลอดคลิป 1.5 (เดิม 0.3 หลังฟาด) / ขวานสกิล 2 หมุน 1.6 วิ (เดิม 3) เดินได้เหมือนเดิม
- **มีดคู่ (18 ก.ย. ค่ำ — คลิปผู้ใช้ครบ 3 ตัวแล้ว 1.88 / 1.0 / 4.93 วิ)**: สกิล 1 `at` 0.6 เสียง+particle+พุ่ง 6 บล็อกถึง 0.95 แล้วค้างท่าจนจบ / สกิล 2 "เล่น 0.42 ถึง 1": หาเป้าตอนกด (ไม่เจอ=ยกเลิกทันที) → 0.42 ยกขึ้น (liftSec 0.25) ค้าง → 1.0 ปล่อย+กระเด็น; **ล่องหนถอดแล้ว** (`invisible: false` ผู้ใช้ทำหายตัวในคลิปเอง) / สกิล 3 "ลดเวลาสกิลกับ particle ให้อยู่ระหว่าง 0.6 ถึง 4.1": เวลาใน CFG เป็นวินาทีในคลิป: `at` 0.6 เปิดฉาก+เสียง, พายุ 0.9→3.5, ดาเมจ 16 งวด 1.5→3.5, ระเบิด 4.0, `end` 4.1, ท่าจบล็อกจนคลิปจบ 4.93, ควันหลังจบปิด (`afterSmokeSec` 0) — particle ชุดอัลติย่อให้หมดใน 3.5 วิ: `mb_shadow_smoke` life 5.8→3.0, `shadow_dance_domain/fog/panes/feathers` active 8/7→2.0 + life →random(1.0,1.5), `mb_shadow_burst` life →(0.5,0.9), `mb_shadow_gather` active 1.0→0.4 life →(0.5,0.8) (ความหนาแน่นบางลง ถ้าอยากหนาเพิ่ม spawn_rate)
- **พุ่ง (dash) เปลี่ยนเป็นเทเลพอร์ตทีละ tick (18 ก.ย. ค่ำ)** `DASH_MODE = "teleport"` ใน util.js — ผู้ใช้บอกแบบแรงกระแทก "พุ่งช้า" ทั้งคาตานะ/มีดคู่: ระยะ/เวลาตรงตามสั่งเป๊ะ (คาตานะ 8 บล็อก 1.0→1.5 = 0.8 บล็อก/tick, มีดคู่ 6 บล็อก 0.6→0.95) ชนกำแพงหยุด ก้าวขึ้น 1 บล็อกได้ ไม่ดึงลง; แบบเดิมยังอยู่ (`dashKnockback`) สลับได้ที่ DASH_MODE
- **ขวาน "โมเดลไม่ขึ้น" (18 ก.ย. ค่ำ) — สาเหตุเจอแล้ว**: ผู้ใช้ย้าย pivot กลุ่ม `axe-main` ไปที่มือ ([5.4,14,0]) และย้าย/หมุนเมช (element origin [5,14,0] rotation [0,0,-180]) ใน `axe-model.bbmodel` แล้วทำอนิเมชั่นต่อ **แต่ไม่ได้ export** → เกมยังใช้ geometry จาก attachable EF4 (ขวานอยู่คนละที่กับที่เห็นใน rig, พอบวกท่าของผู้ใช้เลยไปอยู่ใต้พื้น/หลังตัว = มองไม่เห็น) — มีดคู่ไม่เป็นเพราะผู้ใช้ export rig ไว้ (`source-models/dagger-model.geo.json`)
  - แก้: เขียน **`tools/export_rig_geo.py`** = Blockbench "Export Bedrock Geometry" ฉบับสคริปต์ (`.bbmodel` → `source-models/<w>-model.geo.json`; สูตร pivot (-x,y,z), rotation (-x,-y,z), เมช world = origin + R·v แล้วกลับ x, uv = (u/res, 1-v/res)) **ตรวจด้วย `--verify dagger` ตรงกับไฟล์ที่ Blockbench export จริงทุก bone/poly** (ยกเว้น quad เสื่อมที่มีจุดซ้ำ 7 หน้า Blockbench เรียงจุดต่างไป ไม่มีผลภาพ) → รัน `export_rig_geo.py axe` → `build_weapon_geo.py` หยิบไปทำ `mb_player_axe.geo.json` (pivot `axe-main` [-5.4,14,0] rot [90,0,0], locator `mb_axe_head` ย้ายเป็น [-4.6,-7.6,-0.7]) — **ต่อไปผู้ใช้แก้โมเดลอาวุธใน rig แล้วไม่ต้อง export เอง** รันสองคำสั่งนี้พอ
- **ขวานไม้ 3 ฟาดพื้น = ดาเมจหมู่ 5 + กระเด็นเล็กน้อย (18 ก.ย. ค่ำ)**: BP ไม่รู้ว่า RP อยู่ไม้ไหน → `BP/scripts/combo.js` **นับคอมโบซ้ำฝั่ง server** ด้วยกติกาเดียวกับ ac (คลิก = tag `mbs_swing` จาก `controller.animation.mb_swing` ใน mb_input.ac.json ที่จับ `variable.attack_time`; ไม้ถัดไปเริ่มที่ max(คลิก, ครึ่งคลิป); หน้าต่างต่อ = คลิป+เก็บท่า 0.4+0.3; โดนตี/สกิล/เปลี่ยนไอเทม = นับใหม่) พอถึงไม้ 3 ตั้งเวลาฟาดที่ 0.85 → `enemiesAround` หน้าตัว 1.5 บล็อก รัศมี 2.5: ดาเมจ 5 + `pushOut` 0.45/0.25 — ตาราง `COMBO` ในไฟล์ (ความยาวไม้ต้องตรง `v.mb_atk_len_*`) ⚠ เป็นการนับซ้ำ อาจเหลื่อมกับท่าได้ถ้าเน็ตหน่วง/โดนตีกลางคอมโบ (RP อาจต่อไม้ 2 หลังโดนตีภายใน 0.7 วิ แต่ BP นับใหม่)
- **คาตานะสกิล 2 (ย่อ+กดค้าง) เคยกดไม่ติด** (ผู้ใช้รายงาน 18 ก.ย.): `items/onimaru_kunitsuna.json` ไม่มี `use_modifiers`+`food` → `q.is_using_item` ไม่เคยเป็นจริง → ใส่แล้ว (สูตรเดียวกับ axe.json) และกัน `v.mb_eat` ไม่ให้ขึ้นท่ากินตอนกดค้างคาตานะ (`!v.mb_hold_sword`) — **ไอเทมใหม่ที่จะมีสกิลกดค้างต้องมีสองคอมโพเนนต์นี้เสมอ**
**ยังไม่พิสูจน์ในเกม**: (1) entity property บน `minecraft:player` + `q.property` ฝั่ง client (2) `c.owning_entity->v.mb_enable` ใน attachable (3) โครง P* + เมชอาวุธในกรอบผู้เล่นวางตรงมือพอดี

### มุมมองที่ 1 — ปิดทั้งหมด (18 ก.ย. ตามคำสั่ง "ปิดมุมมองคนที่ 1 ให้หมดเลย")
ในมุมมองที่ 1 ไม่วาดแขน/อาวุธ Epic Fight อะไรเลย: RC อาวุธ (`mb_player_sword/axe/dagger`) มี `!variable.is_first_person`, attachable ขวาน/มีดคู่ `invis` ตอน `c.item_slot == 'main_hand'` ทุกมุมมอง (เหลือชุดสะพายหลังตอนใส่มือซ้าย — มุมมอง 3), คาตานะ attachable = mb_empty ตลอด (แขน steve ของเกมถูก part_visibility ซ่อนตอนถือของอยู่แล้ว = มือว่างเปล่า) ไอเทม vanilla (mb_item_*) ยังโชว์มุมมอง 1 ตามเดิม
**ประวัติ 17 ก.ย. (ถอดแล้ว แต่ความรู้ยังใช้ได้ถ้าจะเอากลับ)**: เคยให้ตัวละครวาดแขน P* + อาวุธในมุมมอง 1 (RC `mb_player_body_fp` part_visibility เฉพาะแขน + animate `mb.<w>_fp` เล่นคลิป `<w>-f-main-hand` + `fp_reset` override helper bone) — engine วาด RC เพิ่มในมุมมอง 1 ได้จริง (แขนโผล่) แต่ตำแหน่งผิดเพราะ (1) แขน P* ไม่ตามกล้อง ต้องหมุน PBody2 ด้วย `[q.target_x_rotation, q.target_y_rotation, 0]` เหมือน `first_person.base_pose` ทำกับ `body` (2) กรอบมุมมอง 1 ของเกม (จาก `empty_hand` [13.5,-10,12] / `map_hold_off_hand` [-14.5,-8.25,11.5] + กระจก Titanfall z=+10.5): **กล้องอยู่ที่หัว มองไปทาง +Z (หลังโมเดล) จอขวา = +X** = ต้องโพสใน Blockbench โดยมองไปทางหลังโมเดล — ยังไม่ได้ยืนยันในเกมเพราะผู้ใช้เลิกทำมุมมอง 1 ก่อน; คลิป `<w>-f-main-hand` ยังอยู่ในไฟล์ท่าถือของผู้ใช้ (ไม่มีใครเรียก)
ถ้าอยากห้ามผู้เล่นสลับไปมุมมอง 1 เลย: สคริปต์ `/camera @s set minecraft:third_person` (ล็อก preset) — ยังไม่ได้ทำ

### ตีขณะเคลื่อนที่ = "skip" (18 ก.ย.)
ผู้ใช้ส่งคลิป 17 ก.ย.: ตีตอนวิ่ง ตัวไถลแข็งในท่าเก็บท่าเต็ม 1 วิ (ทางออกไป run/walk ตั้งไว้ 0.3 วิ แต่ไม่ทำงาน = `v.mb_run/v.mb_walk` เป็นเท็จช่วงนั้นทั้งที่ยังไถล สาเหตุยังไม่รู้)
- ลองเลเยอร์ขา (ขาวิ่งต่อ ท่อนบนเล่นท่าตี) แล้ว **ผู้ใช้ไม่เอา** → ถอดออกหมด (state atk_* ใน mb_leg_layer, คลิป mb.legs_*, tools/build_leg_layer.py)
- (18 ก.ย. รอบสอง — คำสั่งสุดท้าย) **ท่าตีทุกอันห้าม skip ด้วยการเคลื่อนที่** `v.mb_react_lock_atk = 1.0` / ท่าเก็บท่าตอนเคลื่อนที่ข้ามได้ `v.mb_react_lock_e = 0.0` (ไม่งั้นไถลแข็ง 1 วิ) / **กดตีต่อตัดเข้าไม้ถัดไปได้ตั้งแต่ครึ่งคลิป** `v.mb_combo_cut = 0.5` (ใช้ในทุก transition ต่อคอมโบภายใน state ตี: draw→2, 1→2, 2→3, 3→4/1, 4→1; 1.0 = รอจบเหมือนเดิม) / ท่าโดนตี `v.mb_react_lock = 1.0` ห้ามตัด — sim.js ฉาก Q/Q3
- state ตีทุกตัว stamp `v.mb_combo_end_t` ตอน `on_exit` ด้วย — ไม่งั้นพอโดนท่าวิ่งตัด (ไม่ผ่าน state เก็บท่า) หน้าต่างต่อคอมโบเป็นเวลาเก่า กดต่อแล้วกลับไม้ 1 (sim.js ฉาก Q พิสูจน์: ชักตี→ไม้ 2→ไม้ 3 ระหว่างวิ่ง)
- ทางออกสำรองจาก `attack_*_end` ด้วย `v.mb_moving` (จาก `q.position_delta` ไม่พึ่ง sprint) ยังอยู่ / `v.mb_in_attack` on_entry/on_exit ยังอยู่ (ไม่มีใครอ่าน)

### ขวาน — ของผู้ใช้แล้ว + particle จบไม้ 3 (18 ก.ย.)
- คลิป `Axe-Move-EpicFight` / `Axe-Attack-EpicFight` เป็นของผู้ใช้ (ทำใน `axe-model.bbmodel` — build_weapon_rig.py คอมเมนต์บรรทัดขวานออกแล้ว ห้ามทับ; fix_spin.js เอาขวานออกจาก JOBS) ความยาว 0.8/0.3/0.9 เก็บท่า 0.4/0.3/0.2917 → `v.mb_atk_len_*` ขวาน 0.8/0.3/0.9/0.4
- **particle ตอนขวานฟาดถึงพื้นไม้ 3**: `RP/particles/mb_axe_normal_attack.particle.json` (`mb:axe_normal_attack` — ผู้ใช้ก๊อปจาก axe_skill_2 มา เราแก้ identifier + เท็กซ์เจอร์ `textures/particle/mb_axe_normal_attack.png` = สำเนา axe_skill_2.png ให้ผู้ใช้ทับได้) ตัวเลข (size 4×4, ชีวิต 1 วิ, direction [0.1,0,0] speed 5) เป็นของผู้ใช้ ไม่แตะ
- **กลไก "เอฟเฟกต์ตามจังหวะท่า" — ตั้งแต่ 18 ก.ย. ค่ำ สร้างทั้งหมดด้วย `tools/build_fx.py`** (เสียงตี/เสียงสกิล/particle ขวานไม้ 3): ตาราง `SOUNDS` (id → ไฟล์ใน `Epic Fight/Sound/` + ความดัง; .mp3 แปลงเป็น .ogg ให้เองด้วย ffmpeg ของ imageio_ffmpeg → `RP/sounds/mb/<ascii>.ogg` + `sound_definitions.json` id `mb.s.<id>`), `ATTACK` (อาวุธ→ไม้→[(วินาที, เสียง)]; 'draw' = คาตานะชุด 2), `ATTACK_PARTICLES`, `SKILL` (เลข mb:skill→คิว) → เขียน `mb_fx.animation.json` (คลิป `fx_<w>_<n>` / `fx_skill_<n>` ยาว = max(คลิปจริง, คิวสุดท้าย)+0.15) + `mb_fx.ac.json` (state ต่ออาวุธ+ไม้ และต่อสกิล: เข้าเมื่อ `v.mb_hold_<w> && v.mb_atk_no == n` / `v.mb_skill == n`; ออกเมื่อถูกตัด (ต่อไม้อื่น/โดนตี/สกิล/วางอาวุธ) หรือครบเวลา; **จบไม้ปกติ (atk_no=0) ไม่ออก** เพื่อให้คีย์ท้ายคลิปยิง; ตีไม้เดิมซ้ำ = `v.mb_st > v.mb_fx_st` → off แล้วเข้าใหม่) + บล็อก `>>> mb_fx` ใน player.entity.json (alias + `sound_effects`/`particle_effects` map) — **แก้คิว = แก้ตารางแล้วรัน ห้ามแก้ไฟล์ที่สร้าง**; ความยาวคลิปอ่านจากไฟล์ผู้ใช้ทุกครั้ง (export ใหม่แล้วรันซ้ำ)
  - คิวเสียงที่ผู้ใช้กำหนด 18 ก.ย.: ขวาน ไม้ 1 slish2@0.5+darknslash3@0.7 / ไม้ 2 slish3@0.1 (ไฟล์ยาว 8 วิ ลากทับไม้ถัดไป — ถ้าไม่ชอบต้องตัดไฟล์) / ไม้ 3 slish2@0.1+hand@0.9; มีดคู่ 1 darknslash1@0.35 / 2 darknslash2@0.2 / 3 darknslash1@0.2 / 4 darknslash2@0.35+darknslash1@0.5; คาตานะชุด 1: 1.ogg@0.05 / 1.ogg@0.2+2-2@0.6 (ดัง 0.5) / 3.ogg@0.45, ชุด 2 (ชักฟัน) 1.ogg@0.05; สกิล: ขวาน 1 slish2@0.5+darknslash3@0.6 (ขวานสกิล 3 ผู้ใช้สั่งเอาออกรอบหลัง) / คาตานะ 1 0916@0.6+dash@1.0+1.ogg@1.55, 2 1.ogg@0.2+2-2@0.6, 3 slish2@0.5+เก็บดาบ@2.0 — เสียงสกิลเดิมฝั่ง BP (mb.axe1-3/katana2-3/dagger1-3) ยังเล่นร่วม
  - (เดิม — ยังจริง) กลไกพื้นฐาน:
  - `player.entity.json` `description.particle_effects` = ชื่อย่อ → particle (`mb_axe_hit3` → `mb:axe_normal_attack`)
  - `animations/mb_fx.animation.json` คลิป `animation.mb.fx_axe_hit3` (ไม่มี bone) คีย์ `particle_effects` ที่ **0.875** วิ `{effect: mb_axe_hit3, locator: mb_axe_ground}` ยาว 1.0
  - `animation_controllers/mb_fx.ac.json` `controller.animation.mb_fx` (mb_root เรียกต่อจาก c.mb_leg): `off` → `axe_hit3` เมื่อ `v.mb_hold_axe && v.mb_atk_no == 3` / ออกเมื่อไม้ 3 ถูกตัด (`v.mb_atk_no` เป็น 1/2/4 = กดต่อ, โดนตี `v.mb_hurt_t > v.mb_fx_st`, สกิล, วางขวาน) หรือครบ 1.0 วิ — จงใจ**ไม่**ออกตอน `v.mb_atk_no == 0` (จบไม้ 3 ปกติที่ 0.9) เพราะชิดคีย์ 0.875 เกินไป
  - `v.mb_atk_no` = เลขไม้ที่กำลังตี state ตีทั้ง 5 ตั้งตอน on_entry (1/2/3/4, **attack_draw = 9** เปลี่ยน 18 ก.ย. ค่ำ เพราะคาตานะชุด 2 มีเสียงของตัวเอง) และ 0 ตอน on_exit (initialize 0)
  - locator อยู่ใน `mb_player_axe.geo.json` (ตาราง `LOCATORS` ใน `tools/build_weapon_geo.py` — รันใหม่แล้วยังอยู่): `mb_axe_ground` = PRoot [0,1,-24] (พื้นหน้าตัว 1.5 บล็อก; **หน้าตัว = -Z** เพราะหน้าของหัวอยู่ด้าน north) / `mb_axe_head` = axe-main [-0.4,42.6,-0.7] (กลางหัวขวาน ตามท่าจริง) — สลับชื่อ locator ในคลิป mb_fx ได้; Titanfall พิสูจน์ว่า locator ใน geometry อาวุธ (RC ตัวที่สอง) ใช้กับ particle_effects ของผู้เล่นได้ (`weapon_r201.geo.json` → `r201_fire`)
  - **ทำไมไม่ใส่คีย์ particle ในคลิปตีของผู้ใช้**: ใน state ตี คลิปทุกชุดเล่นพร้อมกันด้วยน้ำหนักต่างกัน Bedrock ยิงอีเวนต์ตามเวลาคลิปโดยไม่ดูน้ำหนัก (ความเชื่อจากชุมชน ยังไม่พิสูจน์เอง) → ถ้าใส่ในคลิปขวาน ถือคาตานะตีไม้ 3 ก็จะมี particle ขวานโผล่ — เลยแยกเป็น state ที่เข้าเฉพาะถือขวาน
  - ปุ่มปรับ: เวลา (0.875 ใน mb_fx.animation.json) / จุด (LOCATORS ใน build_weapon_geo.py แล้วรัน) / หน้าตา (ไฟล์ particle ห้ามใส่คอมเมนต์ Snowstorm เปิดไม่ได้)
  - **ยังไม่พิสูจน์ในเกม**: (1) particle โผล่หน้าตัวจริงไหม (ถ้าโผล่หลัง = สลับเครื่องหมาย z ของ locator) (2) emitter ตาม orientation ของ locator (doc บอกว่าตาม) → สไปรต์ `emitter_transform_xz` นอนราบกับพื้นหันตามตัว (3) direction [0.1,0,0] ในกรอบ locator = ไถลไปทางซ้ายของตัว (ถ้าเห็นไถลเยอะ ตั้ง `particle_initial_speed` 0)

### มีดคู่ — ของผู้ใช้แล้ว (17 ก.ย.)
- คลิป `Dagger-Move-EpicFight` / `Dagger-Attack-EpicFight` (4 ไม้! `Normal-Attack-Dagger-4` + `End-4`) / `dagger-f-main-hand` เป็นของผู้ใช้ **ไม่ใช่สำเนาแล้ว** ห้ามให้เครื่องมือเขียนทับ (fix_spin.js เอามีดคู่ออกจาก JOBS แล้ว)
- คอมโบมีดคู่ 4 ไม้: state `attack_4` / `attack_4_end` (เข้าได้เฉพาะ `v.mb_atk_next == 4` ซึ่ง attack_3 ตั้งเมื่อ `v.mb_hold_dagger`; ชุดอื่นใส่ไม้ 1 ของตัวเองถ่วงน้ำหนัก) ความยาว 0.4/0.3/0.3/0.6 ท่าเก็บ 0.3 (End-4 0.37 → `v.mb_atk_len_e` มีดคู่ = 0.37) (`v.mb_atk_len_4`) — export ใหม่แล้วเลขเปลี่ยน atkcheck.js บอก
- โมเดลมีดคู่ในมือ: ผู้ใช้แก้ใน rig แล้ว export → `source-models/dagger-model.geo.json` → `build_weapon_geo.py` ใช้ไฟล์นี้แทน attachable geo ถ้ามี (bone อาวุธตามที่ผู้ใช้จัด: ฝักย้ายไป PBody1) — **อย่ารัน build_weapon_rig.py ทับ dagger-model.bbmodel ของผู้ใช้** (มีงานอยู่ข้างใน)
- ท่าสกิลมีดคู่/ขวาน/คาตานะยังเป็นสำเนา (Skill-EpicFight.animation.json) รอผู้ใช้ทำ

### ทวนจอมมาร (mb:spear) — ถอดออกทั้งหมด 17 ก.ย.
ลบ: `BP/items/spear.json`, `BP/scripts/spear_skill.js`, `RP/attachables/mb_spear.json`, `EpicFight_spear.geo.json`, `mb_spear_item.geo.json`, คลิปชุด S 2 ไฟล์, particle 4 + เท็กซ์เจอร์, `sounds/` (demon_spell), `epicfight_spear.png`, `textures/item/spear.png`, RC `mb_player_spear`/`mb_spear_item`, ตัวแปร `v.mb_hold_spear`/`v.mb_sp*`/`v.mb_w_s`, alias `mb.*_s`
เหลือไว้: **ห้ามมีของในมือซ้ายตอนถือ `mb:onimaru_kunitsuna`** (ย้ายไป `BP/scripts/offhand_guard.js` โค้ดเดิม), สูตรปุ่มกด `use_modifiers`/`food` อยู่ที่ `items/combat_toggle.json`, ผู้ใช้เก็บ backup เอง
บทเรียนที่ยังใช้ได้: RP กับ BP คุยกันไม่ได้ (client_sync เต็ม variant/mark_variant/skin_id) → สกิลที่ต้องมีท่าต้องเกาะสัญญาณเดียวกันสองฝั่ง (`q.is_using_item` ฝั่ง RP / `itemStartUse` ฝั่ง BP)

### ไอเทม vanilla ในมือ (attachable)
`mb_item_<id>.json` → geometry `mb_held_item` (มุมมอง 3) / `mb_held_item_fp` (มุมมอง 1) สลับใน RC ด้วย `q.is_first_person`; อนิเมชั่น `held_item_tp`/`_fp` เลือกด้วย `c.is_first_person` ใน `scripts.animate`; RC ใช้ material/texture แบบ `controller.render.item_default` ของเกม (มีเอนชานต์)
ทำงานทั้งสองโหมดเพราะ bind กับ `rightitem` ของโมเดลที่**กำลังวาด** (combat: ของเราใต้ PRightArm2 / ปกติ: ของ steve)

### ตู้เสื้อผ้า
เมนู → `wardrobe.set` → `player.triggerEvent('bunny:clothe_N')` → component group ตั้ง variant → RP `Array.skins[math.clamp(q.variant,0,7)]` เป็นเท็กซ์เจอร์ทั้งตัวทั้ง steve และ mb_player_body (ใช้ได้ทั้งเปิด/ปิด combat) — ค่าเก็บใน dynamic property, restore ตอน playerSpawn

---

## 5. ความรู้ที่พิสูจน์แล้ว (อย่าเสียเวลาทดลองซ้ำ)

### Molang / animation controller
- **อ่านตัวแปรที่ยังไม่ถูกกำหนดค่า = hard error และ abort pre_animation ที่เหลือทั้งหมด** → น้ำหนักเป็น 0 → ตัวแข็งค้าง bind pose (สาเหตุ "ตัวแข็งตอนเข้าเกม" ครั้งแรก) ต้องเรียงลำดับกำหนดค่าก่อนใช้ หรือใช้ `v.x ?? 0.0` — `tools/molangcheck.js` ตรวจให้
- `initial_state` ของ controller **ไม่รัน on_entry** และ controller ที่ซ้อนใน state นั้นไม่ถูกสร้างจนกว่าจะ transition จริง → ทุก controller มี `init` state ที่ transition ทันที
- `variable.*` เป็นของแต่ละเอนทิตี; attachable เป็นคนละ scope แต่**อ่านของคนถือได้ด้วย `c.owning_entity->v.x`** (เกมใช้เองใน `spear.animation.json`) ต้องประกาศ `"variables": {"variable.x": "public"}` ที่ผู้เล่น; ถ้าคนถือเป็นม็อบที่ไม่มีตัวแปร → error
- `q.is_first_person` มีจริง (documentation/Molang.html) ใช้ใน render controller ได้; `c.is_first_person` ใช้ในอนิเมชั่น/animate ของ attachable (เกมใช้ใน bow)
- `??` ใช้ได้ทั้งใน pre_animation และเงื่อนไข RC
- `anim_time_update` ใช้ขับคลิปจากนาฬิกาภายนอกให้รอดข้าม state
- คีย์เฟรม `{"pre":[..],"post":[..]}` = กระโดดค่าในเฟรมเดียว (ใช้ห่อ 360°→0°)

### Geometry / bone
- `pivot` เป็น**พิกัดโมเดลสัมบูรณ์** ไม่ใช่เทียบพ่อ; bone เปล่า pivot = แค่จุดหมุน
- **ชื่อ bone จับคู่แบบไม่สนตัวพิมพ์ และอนิเมชั่นใส่ตามชื่อลง "ทุก geometry" ของเอนทิตี** → ชื่อซ้ำข้ามไฟล์ = ชนกัน (ที่คาดผม `bone` เคยโดนคลิปคาตานะลาก → เปลี่ยนเป็น `mb_band`)
- **เอนจินคำนวณ matrix ของ bone ให้เฉพาะ geometry ที่กำลังวาดอยู่** geometry ที่ประกาศไว้แต่ไม่ได้วาด = ค้าง bind pose (นี่คือเหตุที่ attachable ผูกกับ bone ของโมเดลที่ไม่ได้วาดแล้วเพี้ยน)
- parent ข้าม geometry ไม่ได้ → ดาบ (และอาวุธ Epic Fight อื่นในอนาคต) ต้องเป็นอีก geometry ที่มี bone ชื่อชุดเดียวกับตัวคน (PRoot…PRightArm2) แล้วให้อนิเมชั่นตามชื่อขยับให้ (แพตเทิร์น Titanfall)
- `animation.player.holding` ของ vanilla หมุน `rightArm` → ถ้าเปิดในโหมด combat แขน Epic Fight เบี้ยว (PRightArm2 เป็นลูก rightArm) → ไม่เปิด
- เกราะ vanilla bind ชื่อ `body/head/rightArm/leftArm/rightLeg/leftLeg` (models/entity/player_armor.json) → helper bone พวกนี้ต้องคงอยู่และอยู่ใต้ท่อนที่ถูก (`rightLeg` ย้ายไป PRightLeg2 = "variant B" ตามที่ผู้ใช้ต้องการให้รองเท้าตาม leg2)

### Attachable / ไอเทมในมือ (บทเรียนราคาแพงที่สุดของโปรเจกต์)
- ✅ ไอเทมประเภท **เครื่องมือ/อาวุธ** (สิ่งที่เกมถือแบบ handheld: ดาบ ขวาน อีเต้อ พลั่ว จอบ กระบอง) → attachable ทำงาน → ผูก `binding: q.item_slot_to_bone_name(c.item_slot)` แล้วตามมือทั้งสองโหมด (ธนู/หน้าไม้/สามง่าม/โล่ มี attachable ของเกมอยู่แล้ว ตำแหน่งถูกมาแต่แรก)
- ✅ `texture_meshes` = เอนจินปั้นไอคอนไอเทมเป็นโมเดล 3D ให้เอง (bow/crossbow/spear ของเกมใช้) ต้องมี `local_pivot` ไม่งั้นหมุนรอบมุมแล้วเหวี่ยงหลุดมือ ค่าจาก bow: `local_pivot [6,0,6] position [2,1,-2]` มุมอาวุธประชิด `rotation [0,-45,90]` (spear) ธนู `-135`
- ❌ **ไอเทมแบนที่ไม่ใช่เครื่องมือ (หนังสือ ปลา อาหาร ฯลฯ) และบล็อก → เอนจินวาดเองด้วยตัววาดภายใน ไม่สนใจ attachable และไม่อ่าน bone จากแพ็กเลย** → ค้างที่ตำแหน่งมือ steve ท่า bind pose (ตรงพุง) ตอนเปิด combat ทดสอบแล้ว 3 ทาง ล้มเหลวหมด: ชี้ `default` มาโมเดลเรา / attachable ให้ทุกไอเทม (ไฟล์ mb_item_* ของพวกนี้โหลดแต่ไม่ถูกใช้) / เอา `rightItem` ของ steve ออก (แถมทำอาวุธโหมดปกติพัง ถอยแล้ว) — **ทางตัน** เหลือสมมติฐานเดียวที่ยังไม่ทดสอบ: เอนจินอาจยึด bone `rightArm` (ต้นแขน) ทดสอบได้โดยถือหนังสือแล้วตีดูว่าขยับตามแขนไหม
- ❌ เคยเชื่อว่า "ระบบ held item ของเอนจินผูกกับโครง vanilla เท่านั้น" แล้วไปวาดคาตานะปลอมแทนดาบ vanilla (`mb_player_vsword`) → ถอดแล้ว ผิดทาง
- ชื่อไฟล์เท็กซ์เจอร์ Bedrock ไม่ตรงชื่อไอเทม: `wood_sword`, `gold_sword`, `beef_raw`, `boat_oak`, `dye_powder_red`, `seeds_wheat`, `record_13`… `build_items.py` จับคู่ให้ (ตรงชื่อ / สลับคำ / ตารางมือที่เช็กไฟล์แล้ว) ไอเทมที่ข้ามตั้งใจ: ไข่สปอว์น เกราะ โพชั่น ถัง แผนที่ เข็มทิศ นาฬิกา ป้าย หอก แผ่นเพลง(บางส่วน)
- attachable ผูกกับ `rightitem` ของโมเดลที่วาด: combat → ของเรา (ใต้ PRightArm2) / ปกติ → ของ steve — ท่าเดียวกันอาจดูต่างกันสองโหมดถ้า frame ของมือต่างกัน แก้ได้ด้วยค่าคนละชุดผ่าน `c.owning_entity->v.mb_enable`
- Attachable ที่ RC ไม่ตรงเงื่อนไขสักตัว → เอนจินอาจตกไปวาดเอง → ต้องมี RC ครอบทุกกรณี
- **attachable ที่ "ไม่ระบุ binding" (ของ vanilla: bow, crossbow, trident, shield, spear — bone ชื่อ `rightitem` เฉย ๆ) ผูกกับโครงกระดูกของ render controller "ตัวแรกในลิสต์ `render_controllers`" ไม่ใช่ตัวที่กำลังวาด และไม่ใช่ geometry ที่ประกาศเป็น `"default"`**
  **พิสูจน์แล้ว 13 ก.ย.**: แพ็กสำรอง `Epic Fight - backup - 3` หอก vanilla ปกติดี ต่างกับของใหม่ที่จุดเดียวคือ **ลำดับในลิสต์** (backup: `player.first_person` อยู่ตัวแรก / ของใหม่เคยเอา `mb_player_body` ขึ้นเป็นตัวแรก) พอเอา mb_player_body ขึ้นก่อน หอกพังทั้งสองโหมด เพราะโมเดลเราไม่ถูกวาดในมุมมองที่ 1 = กระดูกค้าง bind pose
  → **ห้ามเอา controller ของเราขึ้นเป็นตัวแรกเด็ดขาด** ต้องให้ `controller.render.player.first_person` อยู่ตัวแรกเสมอ
  (ทำ attachable ของเราทับหอก vanilla แล้วไม่ช่วย — ลองมาแล้ว 13 ก.ย. ถอดออกแล้ว)
- ใช้ `"item": {"minecraft:x": "query.owner_identifier == 'minecraft:player'"}` ได้ถ้าอยากจำกัดเฉพาะผู้เล่น (แพตเทิร์นเกราะ `.player.json` ของเกม) — ยังไม่ได้ใช้

### player.entity.json แทนของเกมทั้งไฟล์
- เกมอัปเดต → `controller.animation.player.root` อ้าง alias ใหม่ → ถ้าไฟล์เราไม่มี = ท่านั้นหาย (12 ก.ย. เติม 13 ตัว: bow_and_arrow, first_person_attack_rotation_item/crossbow_hold/breathing_bob/shield_block, first_person_melee_spear_* ×4, third_person_melee_spear_* ×4) — เวลาเกมอัปเดตให้ diff alias กับ `resource_pack/entity/player.entity.json` ของเกมอีกครั้ง (`tools/check.py` ไม่จับ alias ที่ขาด ต้อง diff เอง)
- `variable.melee_spear_equipped` ต้องคำนวณจริงจากไอเทม (เคยตั้ง 0 ตายตัวเพื่อดับ error → หอกมุมมองที่ 1 ลอยใหญ่เต็มจอ) ตัวแปรลูก `fp_/tp_melee_spear_*` 21 ตัว guard ด้วย `??` และ 4 ตัวประกาศ public
- `controller.animation.player.base` / `hudplayer` / `animation.humanoid.fishing_rod` เป็นของในเอนจิน ไม่มีในไฟล์ samples — check.py จะเตือน 3 รายการนี้เสมอ ไม่ใช่ปัญหา

### เท็กซ์เจอร์/สกิน
- ชุดตู้เสื้อผ้าเป็นสกินทั้งตัว (หัวโปร่งใส 0%) ถูกใช้แทน Texture.default ทั้งใบ — ถ้าจะแยกเสื้อ/กางเกงต้องตัดเป็นเลเยอร์ทับสกินจริง (ยังไม่ได้ตัดสินใจ ดูข้อ 8)
- UV ของ mb_player_body ตรงผังสกิน 64×64 มาตรฐาน (cube แยกท่อน มี per-face UV + ชั้นนอก inflate 0.25)

### Blockbench
- **Export ทับไฟล์ทั้งไฟล์**: คอมเมนต์หาย, `use_pixel_depth` หาย, คีย์ `+360` กลายเป็น `-360` (ตัวหมุนย้อน) → รัน `tools/fix_spin.js` หลัง export `1-Nomal-Attack-EpicFight.animation.json` ทุกครั้ง
- ก๊อปคลิปข้ามไฟล์แล้วชื่อซ้ำ Blockbench ต่อท้าย `2` (เช่น `Hold-Shield-Normal2` ในไฟล์ Global) alias ใน entity ต้องตรงชื่อจริง
- Blockbench ประเมิน `c.is_first_person` ไม่ได้ → ternary `a ? b : c` โชว์ฝั่ง `c` เสมอ → ห้ามใช้ ternary มุมมองในคลิปที่ผู้ใช้จะจูนเอง แยกเป็นคนละไฟล์/คลิปแทน (`_fp` / `_tp`)
- แท็บที่เปิดค้างใน Blockbench ไม่รู้ว่าไฟล์บนดิสก์เปลี่ยน → ถ้าเราแก้ไฟล์ที่ผู้ใช้เปิดอยู่ ต้องเตือนให้ปิดแล้วเปิดใหม่ก่อน Save ไม่งั้นทับของเรา
- ชื่อคลิปซ้ำข้ามไฟล์ = content error ทั้งไฟล์ (`tools/dupanim.js` ตรวจ) เคยเผลอล้าง `2-Nomal-Attack-EpicFight` เป็น `{}` — ห้ามทำ

### เครื่องมือ Claude Code บน Windows
- Bash heredoc **ยุบ `\\` เป็น `\`** → สคริปต์ที่มี regex escape ต้องเขียนด้วยเครื่องมือ Write ไม่ใช่ heredoc; Python พิมพ์ไทยต้องตั้ง `PYTHONIOENCODING=utf-8`
- JSON ของแพ็กมีคอมเมนต์ `//` → ใช้ `tools/jsonc.py` (`strip()`/`load()`) หรือ state-machine strip ใน .js อย่าใช้ regex ลบ `//` ทั้งบรรทัด (มี `//` ท้ายบรรทัดหลัง JSON)
- แก้ไฟล์ที่มีคอมเมนต์ต้องแก้แบบ text replace (ยืนยัน `count == 1`) ไม่ round-trip ผ่าน json.dump (คอมเมนต์หาย)

---

## 6. เครื่องมือใน `D:\Project moon\Epic Fight\tools\` — รันก่อนส่งงานทุกครั้ง

```
node molangcheck.js      อ่านตัวแปรก่อนกำหนดค่า (ตัวการ "ตัวแข็ง") + ตัวแปรที่ RC/anim อ้างแต่ไม่มีใครตั้ง
node bonecheck.js        bone ซ้ำ / parent หาย ทุก geometry
node rcheck.js --solo    render pipeline: RC มีจริง, Geometry./Texture. ที่อ้างถูกประกาศ, ไฟล์เท็กซ์เจอร์มีจริง
node dupanim.js          ชื่อคลิปซ้ำข้ามไฟล์
node atkcheck.js         ความยาวคลิปตี vs v.mb_atk_len_* + รอยต่อ PRoot + bone ที่ท่าตีลืมคีย์
python check.py          attachable ทุกไฟล์: geometry/animation/RC/เท็กซ์เจอร์ มีจริง (ตั้ง PYTHONIOENCODING=utf-8)
node sim.js              จำลอง state machine (คอมโบ/spam/hurt/กิน/โล่/ธนู) + น้ำหนักรวม = 1 ทุกเฟรม
node fuzz.js             สุ่มกด 200k เฟรม หา skip/loop
node fix_spin.js         ซ่อมท่าหมุน End-3 + bone3 ไม้ 1 ของ **คาตานะเท่านั้น** หลัง Blockbench export (ขวาน/มีดคู่เป็นคลิปผู้ใช้ เอาออกจาก JOBS แล้ว; อ่าน pre/post ออกแล้ว 18 ก.ย.)
node build_arm_layer.js  สร้างคลิปโล่/คลิปกินฉบับ "เฉพาะแขน" ใหม่จากต้นฉบับ (รันทุกครั้งที่ export คลิปพวกนี้)
python build_fx.py       เลเยอร์เสียง/particle ตามจังหวะท่า (mb_fx.animation.json + mb_fx.ac.json + บล็อกใน player.entity.json + sound_definitions + คัดลอก/แปลงเสียงจาก Epic Fight/Sound/) — แก้ตาราง ATTACK/SKILL/SOUNDS ในไฟล์นี้แล้วรัน; รันซ้ำหลังผู้ใช้ export คลิปตี/สกิลใหม่ (อ่านความยาวคลิป)
node findpacks.js        ไล่หาสำเนาแพ็กทุกอันในเครื่อง + บอกว่าแต่ละอันเนื้อหารุ่นไหน (ไว้เช็กว่าเกมโหลดของเก่าอยู่ไหม)
python build_clothes.py  แปลงโมเดลตู้เสื้อผ้าจากแอดออน Skill - Clothes ให้เข้าโครง Epic Fight
python build_items.py    สร้าง attachables/mb_item_*.json ใหม่ทั้งชุด (ลบของเก่าเอง)
python export_rig_geo.py <axe|dagger|all>   axe-model/dagger-model.bbmodel -> source-models/<w>-model.geo.json (แทน Export Bedrock Geometry ของ Blockbench; `--verify dagger` เทียบกับไฟล์ที่ Blockbench export) — รันทุกครั้งที่ผู้ใช้ Save rig ที่แก้โมเดลอาวุธ
python build_weapon_geo.py     source-models/<w>-model.geo.json (ถ้ามี) หรือ axe-epicfight/dagger-epicfight.geo.json -> mb_player_axe/mb_player_dagger.geo.json (โครง P* + เมชอาวุธ + locator ตามตาราง LOCATORS) — รันต่อจาก export_rig_geo.py
python build_weapon_rig.py     last-model.bbmodel + mb_player_axe/dagger.geo.json -> all-weapons-model.bbmodel (axe-model / dagger-model คอมเมนต์ออกแล้ว: เป็น rig ที่ผู้ใช้ทำอนิเมชั่นอยู่ ห้ามทับ) — รันหลัง build_weapon_geo
python build_armor_pieces.py   อ่าน armor-model.bbmodel (โปรเจกต์ Blockbench ของผู้ใช้) -> models/entity/mb_player_armor.geo.json ทับ geometry.player.armor.* — รันทุกครั้งที่ผู้ใช้ Save armor-model.bbmodel
(build_armor.py = ตัวเก่า 13 ก.ย. เลิกใช้ ห้ามรัน จะทับไฟล์เดียวกันด้วยโครงที่ผิด)
node sync_to_world.js --write   คัดลอกเข้าโลกล่าสุด (ไม่จำเป็นถ้าผู้ใช้ import เอง)
```
ผลที่ถือว่า "ผ่าน": molangcheck ไม่มีปัญหา / bones ok / pipeline clean / no duplicate / ทุกชุดตรง / check.py เหลือแค่ 3 รายการ built-in / sim ไม่มี weight violation

### ขั้นตอนงานประจำ
- **เพิ่มท่าใหม่**: ผู้ใช้ทำคลิปใน Blockbench → เราเพิ่ม alias ใน `player.entity.json` (`"mb.xxx": "animation.player_Epic_Fight.<ชื่อจริง>"`) → เพิ่ม state/transition ใน `mb_player_body.ac.json` (มี `on_entry v.mb_st`, transition `hurt` ก่อนเสมอ, น้ำหนักรวม 1) → sim.js → check
- **เพิ่มอาวุธ Epic Fight ใหม่**: geometry ที่มี bone ชุด PRoot…PRightArm2 + bone อาวุธ pivot ที่มือ `[-6,14,1]` → RC ใน mb_player.rc.json + เงื่อนไข `v.mb_hold_x` → attachable ซ่อน/โชว์ตามโหมด (ดู mb_onimaru_kunitsuna.json) → ถ้าต้องการชุดท่าของตัวเอง ดู "วิธีเพิ่มชุดท่า" ในข้อ 4
- **จูนท่าถือไอเทม**: มุมมอง 1 แก้ `mb_held_item_fp.geo.json` + คลิป `held_item_fp` ใน Blockbench; มุมมอง 3 **ล็อคแล้ว**
- **เพิ่มไอเทม vanilla ให้ตามมือ**: แก้ตาราง/กฎใน `build_items.py` แล้วรัน (เฉพาะประเภทเครื่องมือเท่านั้นที่จะได้ผลจริง)
- **หลังผู้ใช้ export Blockbench**: fix_spin.js (คาตานะ) → dupanim.js → atkcheck.js (ความยาวเปลี่ยน → แก้ `v.mb_atk_len_*` ใน player.entity.json + SETS ใน atkcheck.js + sim.js + `COMBO` ใน BP/scripts/combo.js) → build_fx.py (คลิป fx ยาวตามคลิปจริง)
- **หลังผู้ใช้ Save rig ที่แก้โมเดลอาวุธ (.bbmodel)**: export_rig_geo.py <w> → build_weapon_geo.py → bonecheck/rcheck

---

## 7. สถานะปัจจุบัน (16 ก.ย. 2026)

🧪 **ใหม่ 16 ก.ย. รอผู้ใช้ทดสอบ**
  1. ~~ชุดท่าหอก~~ ถอดออกแล้ว 17 ก.ย. (ดู §4 ทวนจอมมาร) — เช็กว่าหลังลบ ถือคาตานะ/มือเปล่า/อาวุธ vanilla ยังปกติ และไม่มี content error เรื่อง `mb:spear`
  1d. **มีดคู่ 4 ไม้ + โมเดลใหม่ + ท่าของผู้ใช้** / **สกิลคาตานะ 3 ตัว** (ย่อ+ตี / ย่อ+กดค้าง / ย่อ+กระโดด ถือคาตานะ)
  1j. **ขวานโมเดล (18 ก.ย. ค่ำ แก้แล้ว)**: ถือขวานมุมมอง 3 ต้องเห็นขวานในมือตรงกับที่เห็นใน axe-model.bbmodel / ตีไม้ 3 ศัตรูหน้าตัว ~1.5 บล็อกโดน 5 + กระเด็นเล็กน้อย (ถ้าไม่โดนทั้งที่ท่าฟาด = ตัวนับ combo.js เหลื่อม บอกว่าทำอะไรก่อนหน้า)
  1i. **เสียงตี/เสียงสกิล (18 ก.ย. ค่ำ)**: ตีทุกไม้ทุกอาวุธมีเสียงตามคิว (ดู §4) ถือคาตานะไม่ควรได้ยินเสียงขวาน / ตัดคอมโบเข้าไม้ถัดไปแล้วเสียงท้ายไม้เดิมต้องไม่ดัง / ตีไม้ 1 ซ้ำสองรอบติดต้องดังทั้งสองรอบ / สกิลคาตานะ 1 ต้องได้ยิน 3 เสียงไล่กัน (0.6/1.0/1.55) — ถ้าเสียงไหนไม่ดัง เช็ก content log ว่า sound id `mb.s.*` โหลดไหม
  1h. **สกิลตามคลิป (18 ก.ย. เย็น)**: ขวาน/คาตานะ ย่อ+ตี / ย่อ+กดค้าง / ย่อ+กระโดด → ท่าสกิลของผู้ใช้เล่นจนจบคลิปแล้วค่อยเดินได้ เอฟเฟกต์ออกตรงวินาทีที่กำหนด (ขวาน 0.62/0.3/0.6, คาตานะพุ่งที่ 0.62, คลื่นที่ 0.3+0.6, กล่องที่ 0.6) / คาตานะ 1 และ 3: หลังโดนสกิล ศัตรูต้องมีเส้นฟัน `mb:katana_slash` โผล่ + โดนเพิ่ม 5 ครั้ง (ห่างครึ่งวิ) + ขยับไม่ได้แป๊บนึง / ตีหรือโดนตีระหว่างสกิล = ท่าสกิลต้องไม่หลุด / กดสกิลกลางคอมโบ = ท่าตีหยุดเข้าสกิลทันที / ถ้าเอฟเฟกต์กับท่าเหลื่อมกัน (property sync ช้า) บอกมา ปรับ `at` ในไฟล์สกิลได้ทีละตัว
  1g. **ขวานคลิปผู้ใช้ + particle จบไม้ 3 (18 ก.ย.)**: ถือขวานตี 3 ไม้ → ไม้ 3 ฟาดลงพื้นตอนท้าย (0.9 วิ) ต้องมี particle (สไปรต์ขาวของ axe_skill_2) โผล่บนพื้น**หน้า**ตัว ~1.5 บล็อก; กดตีต่อก่อนไม้ 3 จบ / โดนตี / ถือคาตานะ-มีดคู่ตีไม้ 3 = ต้องไม่มี particle; ถ้าโผล่ข้างหลัง/ลอย/เอียง ดู §4 ขวาน
  1f. **ใส่มือซ้าย = สะพายหลัง (18 ก.ย.)**: คาตานะ/ขวาน/มีดคู่ ใส่ช่องมือซ้าย → โมเดลไปอยู่หลังลำตัว (มุมมอง 3) ตามท่า `*-t-off-hand` ของผู้ใช้จาก EF4; ถือคาตานะมือขวา + ขวานมือซ้าย ต้องไม่โดนไล่ออกจากมือซ้ายแล้ว
  1e. **มุมมอง 1 ปิดหมด (18 ก.ย.)**: ถืออาวุธ Epic Fight มุมมอง 1 = มือว่าง ไม่มีอะไรวาด / **ตีตอนวิ่ง**: ท่าตีโชว์ครึ่งคลิปแล้วกลับเป็นวิ่งทันที ไม่มีท่าเก็บท่า กดต่อยังเป็นไม้ถัดไป
  1b. **ขวาน mb:axe / มีดคู่ mb:dagger (17 ก.ย.)** — ให้ดู: (ก) ปิด combat ถือขวาน = โมเดลในมือเหมือน EF4 / ใส่มือซ้าย = สะพายหลัง (ข) เปิด combat = ขวานเกาะปลายแขน ท่าเหมือนคาตานะชุด 1 **ห้ามเห็นซ้อนสองอัน** (ถ้าซ้อน = `c.owning_entity->v.mb_enable` อ่านไม่ได้ → ดู content log) (ค) ย่อ+ตี/ย่อ+กดค้าง/ย่อ+กระโดด = สกิลออก + ตัวเล่นท่าตีไม้ 1/2/3 ค้างจนสกิลจบ (ถ้าสกิลออกแต่ท่าไม่เล่น = property ไม่ถึง client → log จะมี q.property error → ทางถัดไปคือยัดเลขสกิลลง bit ของ variant ร่วมกับตู้เสื้อผ้า) (ง) แถบล่างโชว์คูลดาวน์ 3 สกิลตอนถือ
  2. **ทดลองแก้ไอเทมแบน/บล็อกค้างที่พุง (โหมด combat)** — เปลี่ยนแค่บรรทัด `geometry` ของ `controller.render.player.first_person` ใน `mb_player.rc.json` ให้ชี้ `mb_player_body` เฉพาะตอน มุมมอง 3 + combat (ไม่กระทบมุมมอง 1/ปกติ/paperdoll เพราะ expression ให้ค่าเดิม) ทดสอบ: เปิด combat ถือ หนังสือ/แอปเปิล/บล็อก แล้วเดิน+ตี → ถ้าของตามมือ = สมมติฐาน "เอนจินยึดโครงของ RC ตัวแรก" ถูก / ถ้ายังค้างที่พุง = **ถอยบรรทัดนั้นกลับเป็น `"geometry": "Geometry.vanilla_body"`** แล้วเทสข้อ 3
  3. (ถ้าข้อ 2 ไม่ได้ผล) ถือหนังสือแล้วตี ดูว่าของ "ขยับตามต้นแขน" ไหม → ถ้าใช่ = เอนจินยึด bone `rightArm` → แก้โดยย้าย helper `rightArm` ใน EpicFight_body ไปใต้ PRightArm2 (แลกกับแขนเสื้อเกราะ vanilla ตามปลายแขน — แต่ถ้าทำเกราะแยกชิ้นเองตามข้อ 7.10 ก็ไม่เสียอะไร)
  4. **เกราะแยกท่อน** (17 ก.ย.) — `mb_player_armor.geo.json` ใหม่ ดูรายการที่ต้องดูในข้อ 7.10; พังเมื่อไหร่ลบไฟล์เดียวกลับเป็นเกราะเกม
  5. **`normal-EpicFight.animation.json` มีคลิป `Spear-Hold-Attack-Normal-1` ที่ไม่มี bones เลย (`{"loop": true}`)** — โปรเจกต์ Epic Fight 3 เคยเจอว่าคลิปว่างแบบนี้ทำให้เกม "ทิ้งทั้งไฟล์" (ทุกคลิป Normal หาย) ถ้าเข้าเกมแล้วท่ามือเปล่าหาย/ตัวแข็ง ให้ลบคลิปนี้ใน Blockbench ก่อนเป็นอย่างแรก (เป็นไฟล์ของผู้ใช้ เลยยังไม่แตะ)

✅ ใช้ได้แล้ว: คอมโบคาตานะ 3 ไม้ + ชุด 2 ชักตี, ไม่แข็งตอนเข้าเกม, ที่คาดผมตรงหัว, ตู้เสื้อผ้าทั้งสองโหมด, รองเท้าตาม leg2, เครื่องมือ/อาวุธ vanilla ตามมือมุมมองที่ 3 (ค่าล็อค), 299 attachable
🧪 รอผู้ใช้ทดสอบ (12 ก.ย. ยังไม่มีผล): กางโล่แบบเลเยอร์แขน, หน้าไม้ใช้ท่าธนู, ห้ามของอยู่มือซ้ายตอนถือคาตานะ (ตอนนี้อยู่ใน offhand_guard.js)
  - **หอก vanilla มุมมองที่ 1 ลอยใหญ่เต็มจอ** (ผู้ใช้ส่งรูปยืนยัน 12 ก.ย.) → เคยแก้ด้วย attachable ของเราทับ 7 ตัว (`mb_item_*_spear.json`) แต่ตอนนี้ไม่มีไฟล์พวกนั้นในแพ็กแล้ว (ถูกถอดตอนไหนไม่มีบันทึก) ถ้ายังลอยให้รัน build_items.py ตรวจว่า `_spear` ยังอยู่ในทางข้ามหรือเปล่า
🧪 รอผู้ใช้ทดสอบ (ยังไม่มีผล): มุมมองที่ 1 ของไอเทม (ตั้ง = ค่ามุมมอง 3, สมมติฐานว่าเกมจัดท่าผ่าน bone ให้เอง), หอก/โล่/สามง่ามมุมมองที่ 1 หลังเติม alias, ท่ากิน/โล่/ง้างธนูในโหมด combat, อาวุธในโหมดปกติหลังถอยการเปลี่ยนชื่อ steve
❌ ทางตัน (จนกว่าผลเทสข้อ 2/3 ข้างบนจะออก): บล็อก/ไอเทมแบนในโหมด combat (ดูข้อ 5)

### งานค้าง / ตัวเลือกที่เสนอไว้
1. **แยกเสื้อ–กางเกง** ผู้ใช้ยังไม่ตอบว่าเอาแบบไหน: (A) ตัดเท็กซ์เจอร์ 7 ชุดเป็นเสื้อ 7 + กางเกง 7 อัตโนมัติ วาดเป็นเลเยอร์ทับสกินจริง (ต้อง: geometry overlay ลำตัว+แขน / ขา สำหรับทั้ง mb_player_body และ steve, entity property `bunny:shirt`/`bunny:pants` client_sync, 4 RC, หมวดใหม่ใน cosmetics.js) หรือ (B) โมเดล 3D แยกชิ้นจาก Blockbench (ต้องรอของ)
2. `Eat-Global` / `Bow-Global` เมื่อผู้ใช้ทำเสร็จ
3. คลิปกิน/โล่แบบ "ท่อนบนอย่างเดียว" ถ้าอยากเล่นตอนเดิน → ซ้อนเป็นเลเยอร์แบบ mb.item_gatk
4. ท่าตีอาวุธ vanilla ให้ไอเทมเหวี่ยง (`animation.model.new` ทำงานอยู่ ตรวจว่าดูดีไหม)
5. ทดสอบสมมติฐาน `rightArm` สำหรับบล็อก (แลกกับแขนเสื้อเกราะตามปลายแขน)
6. ล้าง attachable ที่ไม่มีผล (ไอเทมแบนที่ไม่ใช่เครื่องมือ) — **18 ก.ย. พบว่าเป็นอันตราย**: ไอเทมที่ถูกขว้าง (snowball/ender_pearl = เอนทิตีลูกกระสุน) หรือตกพื้น (cod/salmon) ถูกเอาไปประเมิน attachable ทั้งที่ไม่มีคนถือ → log `unknown variable context.is_first_person` + โมเดลเพี้ยน → ลบ 4 ตัวนั้นแล้ว (ใส่ SKIP_EXACT ใน build_items.py) เหลือ 297 ไฟล์; ไอเทมแบนตัวอื่นน่าจะพังแบบเดียวกันตอนตกพื้น ถ้าผู้ใช้เจออีกให้ลบเพิ่ม/ลบทั้งกลุ่มแบน
   - log `minecraft:player.0.persona-… | query.is_item_name_any called without a specified entity / position_delta / query.property does not have an actor` = หน้าตัวอย่างสกิน (persona editor) ประเมิน pre_animation โดยไม่มีเอนทิตี ไม่กระทบเกม (บรรทัดแรกที่พังคือ melee_spear_equipped ซึ่งมีมาแต่เดิม) — และเป็นหลักฐานว่า**บรรทัดพังไม่ได้หยุดบรรทัดถัดไป** (log ฟ้อง 3 บรรทัดคนละตัว)
7. ถอด bone `mb_hand_r3/mb_hand_r` ที่ไม่ได้ใช้แล้ว (ทางเลือก)
8. เดิม: `swim_end → stand → stand_draw` ชักดาบซ้ำ, `stand_drawn` guard ใน hurt_1/2/3 (ยังไม่แก้)
9. สกินเพิ่ม clothe8..15 — ไฟล์ PNG ยังไม่ได้ถูกวางที่ `RP/textures/entity/clothes_skin/`
10. **เกราะแยกชิ้นตามโมเดล (16-17 ก.ย. — ทำแล้ว รอเทสในเกม)** สูตร:
    - ทำเป็น attachable ทับของเกม: identifier `minecraft:<วัสดุ>_<ชิ้น>.player` + `"item": {"minecraft:<วัสดุ>_<ชิ้น>": "query.owner_identifier == 'minecraft:player'"}` + `parent_setup` ซ่อนเลเยอร์สกิน + `controller.render.armor` (ลอกจาก `samples/resource_pack/attachables/diamond_chestplate.player.json`) = 6 วัสดุ × 4 ชิ้น = 24 ไฟล์ (เขียนตัวสร้างตอนได้โมเดล)
    - geometry ชิ้นเกราะ: bone ยึด (anchor) ชื่อ vanilla `head` `body` `rightArm` `leftArm` `rightLeg` `leftLeg` **pivot ต้องเท่ากับ bone ชื่อเดียวกันของ steve เป๊ะ** ([0,24,0] / [0,24,0] / [-5,22,0] / [5,22,0] / [-1.9,12,0] / [1.9,12,0]) แล้วชิ้นจริงเป็น bone ลูกที่ชื่อ = bone P ของโมเดลเรา (`PBody1` `PBody2` `PRightArm1` `PRightArm2` `PRightLeg1` `PRightLeg2` `PHead` …) pivot เท่ากับของ `EpicFight_body.geo.json`
      → เปิด combat: bone ที่ชื่อตรงกับ P* ถูกจับไปเกาะท่อนนั้น ๆ (แขนท่อนบน/ล่างแยกกันงอได้) / ปิด combat: ไม่มี P* ในโครง steve → ชิ้นพวกนั้นตามแม่ (anchor) = ทั้งแขนแข็งเป็นท่อนเดียวแบบ steve ปกติ
      → เกราะ vanilla ตอน 13 ก.ย. เพี้ยนหนัก น่าจะเพราะ `build_armor.py` ตั้ง pivot ของ `body`=[0,18,0] และ `rightLeg`=[-2,6,-0.5] ไม่ตรงกับ steve ([0,24,0] / [-1.9,12,0]) — สมมติฐาน ยังไม่พิสูจน์
    - **`armor-model.bbmodel` สร้างให้แล้ว 17 ก.ย.** (ข้าง last-model, เท็กซ์เจอร์ตัวอย่างอยู่ `armor-textures/armor_1_diamond.png` `_2` = ของเกมขยาย 8 เท่าให้เข้ากับ resolution 128 ของโปรเจกต์ผู้ใช้ — **Blockbench โหลดเท็กซ์เจอร์จาก relative_path ก่อน source ที่ฝัง** เคยชี้ไปไฟล์ 64x32 ของเกมแล้ว UV เพี้ยนทั้งตัว) = ตัวคน + กล่องเกราะ vanilla ตัดเป็นท่อน 15 ชิ้นวางในกลุ่ม P* ชื่อกล่องขึ้นต้น `helmet_`/`chest_`/`legs_`/`boots_` (inflate ตามเกม 1.0 / กางเกง 0.5 / hat 1.5, ท่อนล่าง -0.01; กางเกงคลุมถึงแข้งใต้รองเท้าเหมือนเกม) UV = ผังเกราะ 64x32 ของเกม ท่อนซ้าย mirror เหมือนเกม — ผู้ใช้ปรับทรงแล้ว **Save .bbmodel** (ไม่ต้อง export geo เพราะชื่อกล่องจะหาย) → `python tools/build_armor_pieces.py` → เข้าเกม
    - ไม่ต้องเขียน attachable 24 ไฟล์: attachable `.player.json` ของเกมทุกวัสดุชี้ `geometry.player.armor.*` อยู่แล้ว ทับ geometry ที่เดียวพอ (หนัง/trim/ทองแดงได้หมด)
    - **ผลเทสที่ต้องดู**: ปิด combat ใส่เกราะเพชรครบชุด = ต้องเหมือนเกมปกติ (ทั้งแขนแข็งท่อนเดียว ไม่ลอย ไม่เลื่อน) / เปิด combat = ปลายแขน-แข้ง งอตามท่า / มองจากมุมมองที่ 1 ปกติ — ถ้าชิ้นไหนหลุดไปกอง [0,0,0] หรือลอย = สมมติฐาน "bone ลูกที่ชื่อไม่ตรงโครงตามแม่" หรือ "pivot ต้องเท่า" ผิด แก้ที่ `build_armor_pieces.py` (ANCHORS / ANCHOR_OF)

---

## 8. งานแรกของแชทถัดไป — ทำตามนี้เลย

แก้ล่าสุด (12 ก.ย.) ยังไม่ได้ผลเทสจากผู้ใช้ **ขั้นแรกให้ขอผลเทส 4 ข้อนี้** (ผู้ใช้ import เข้าเกมเองอยู่แล้ว ขอแค่รูป/คำตอบ) แล้วทำตามตาราง:

| # | ให้ผู้ใช้ทดสอบ | ถ้าผ่าน | ถ้าไม่ผ่าน → ทำอะไร |
|---|---|---|---|
| 1 | **มุมมองที่ 1** ถือดาบ/อีเต้อ ถ่ายรูป | จบ | ค่ามุมมอง 1 ตอนนี้ = ก๊อปค่ามุมมอง 3 มาทั้งชุด (สมมติฐาน: เกมจัดท่าผ่าน bone `rightitem` ให้เอง แบบเดียวกับหอกของเกม) ถ้าผิดมุม → แก้เฉพาะ `RP/models/entity/mb_held_item_fp.geo.json` + คลิป `animation.mb.held_item_fp` ใน `RP/animations/mb_held_item.animation.json` ห้ามแตะไฟล์มุมมอง 3; จุดเริ่มถ้าต้องเดาใหม่: ค่า FP ของ bow ในเกม `position [-5.5,-3,-3] rotation [38,-120,-63]` (หมุน Y ต่างจากธนู 90° เพราะเราใช้ mesh rotation -45) หรือให้ผู้ใช้จูนใน Blockbench ด้วยพรีวิว "Item 1st Person" แล้ว Save (ตอนนี้ไฟล์ตรงกับเกม 1:1 แล้ว) |
| 2 | **หอก wooden_spear / โล่ / สามง่าม มุมมองที่ 1** (ปิด combat) | จบ | ตรวจว่า 13 alias ยังอยู่ใน player.entity.json (ค้น `first_person_shield_block`) และ `melee_spear_equipped` คำนวณจากไอเทม; ถ้ายังพัง diff alias/scripts กับ `samples/resource_pack/entity/player.entity.json` อีกรอบ และเช็ก content log ว่ามี Molang error ตัวไหน (ผู้ใช้ส่ง log ได้) |
| 3 | **โหมด combat**: ยืนนิ่งกินอาหาร / ยกโล่ (มือเปล่า และถือดาบ) / ง้างธนู | จบ | ถ้าไม่เข้าท่า → เช็กตัวแปร `v.mb_eat / v.mb_block / v.mb_bow_draw` (pre_animation, หลัง `v.mb_wg_new`) `q.blocking` / `q.main_hand_item_use_duration` อาจไม่อัปเดตฝั่ง client ใน 1.26 — ทางสำรอง: `variable.item_use_normalized > 0` (vanilla ใช้กับธนู) หรือ `q.is_using_item`; ถ้าท่าผิดคลิป → ดู alias `mb.eat_n / mb.shield_n / mb.shield_g / mb.bow_draw`; รัน `node tools/sim.js` ก่อนทุกครั้ง |
| 4 | **ปิด combat** ถือกระบอง/อีเต้อ — ท่าถือกลับมาเหมือนตอนล็อคไหม (เคยเพี้ยนตอนทดลองเปลี่ยนชื่อ steve ถอยแล้ว) | จบ | ถ้ายังชี้ออกข้าง = สองโหมดต้องการค่าคนละชุด → ใน attachable ให้ `pre_animation: ["v.mb_cm = c.owning_entity->v.mb_enable;"]` (ผู้เล่นมี `v.mb_enable` เสมอ; ถ้าจะกันม็อบให้ใส่ `"item": {"minecraft:<id>": "query.owner_identifier == 'minecraft:player'"}` แบบเกราะ .player.json ของเกม) แล้วเพิ่ม geometry/คลิปชุดที่ 3 สำหรับโหมดปกติ สลับใน `controller.render.mb_held_item` ด้วย `v.mb_cm` — ต้องแก้ template ใน `tools/build_items.py` แล้วรันใหม่ ไม่แก้ 299 ไฟล์มือ |

**ถามผู้ใช้เรื่องแยกเสื้อ–กางเกง** (ค้างอยู่ ยังไม่ตอบ): แบบ A ตัดเท็กซ์เจอร์อัตโนมัติ (แนะนำ ทำได้เลย) หรือแบบ B โมเดล 3D (รอของ) — รายละเอียดข้อ 7.1

หลังได้ผลเทส → **อัปเดตข้อ 7 ของไฟล์นี้** (ย้ายจาก "รอเทส" ไป "ใช้ได้แล้ว" หรือ "ทางตัน") ให้แชทถัดไปอีกทีไม่ต้องถามซ้ำ

## 9. ประวัติที่ควรรู้ (เพื่อไม่ทำผิดซ้ำ)
- ไปเปลี่ยนชื่อ alias/แก้ hurt เกินสั่ง → โดนเตือน (กฎข้อ 2)
- ล้าง `2-Nomal-Attack-EpicFight` เป็น `{}` เพราะคิดว่าซ้ำ → ต้องกู้คืน
- เดา geometry สไปรต์ `[16,16,1]` → ของจริง `item_sprite` คือ `origin [-4,-2,0] size [8,8,0]` texture 8×8 → เลิกเดา อ่านไฟล์เกม
- อ่านสกรีนช็อตผิด บอกว่า "เอียงแล้ว" ทั้งที่ไม่เอียง → ผู้ใช้จับได้ ดูรูปให้ละเอียด อย่ารีบสรุป
- ตั้ง `melee_spear_equipped = 0` เพื่อดับ error → ทำระบบหอก 1.26 พัง
- เปลี่ยนชื่อ rightItem ของ steve เพื่อทดลอง → อาวุธโหมดปกติเพี้ยน ต้องถอย (ทดลองอะไรที่แตะโหมดปกติ ต้องบอกผู้ใช้ว่าเป็นการทดลองและเตรียมถอย)
- sync tool ชี้โลกตายตัวทั้งที่ผู้ใช้สร้างโลกใหม่ทุกรอบ → คิดว่าซิงก์แล้วแต่ไฟล์ไม่ถึงเกม
