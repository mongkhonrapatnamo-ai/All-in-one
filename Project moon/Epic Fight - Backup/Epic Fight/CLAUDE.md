# Epic Fight → Minecraft Bedrock — คู่มือส่งต่องาน (อ่านก่อนแตะไฟล์)

ไฟล์นี้คือ "ความจำ" ของโปรเจกต์ ใช้ต่องานในแชทใหม่ได้ทันที
Claude Code ที่เปิดในโฟลเดอร์นี้จะอ่านอัตโนมัติ / แชทอื่นให้วางทั้งไฟล์เป็น prompt แรก
อัปเดตล่าสุด: 12 ก.ย. 2026

---

## 0. กฎเหล็กจากเจ้าของโปรเจกต์

1. **ห้ามแก้ไฟล์ใน `D:\bedrock-samples-v1.26.40.27-preview-full`** — ไฟล์เกมจริง อ่านอย่างเดียว ใช้เป็น "หลักฐาน" เวลาต้องการรู้ว่าเกมทำอะไรยังไง
2. **ทำเฉพาะที่ขอ** — เคยโดนเตือน "ผมให้เพิ่มแค่อนิเมชั่น" ตอนไปเปลี่ยนชื่อ alias/โครงสร้างเกินคำสั่ง เพิ่ม ≠ รื้อ
3. **ท่าตีและท่าโดนตีห้าม skip** — ต้องเล่นจนจบคลิปก่อนถึงจะเปลี่ยน state ได้ (มีตัวจับเวลา `v.mb_st` + ความยาวคลิปคุมอยู่ทุก state)
4. **ค่าที่ผู้ใช้ "ล็อค" แล้วห้ามแตะ**: ท่าถือไอเทมมุมมองที่ 3 ใน `RP/models/entity/mb_held_item.geo.json` + คลิป `animation.mb.held_item_tp`
5. **ห้ามเดา ต้องอ่านไฟล์จริง** — ผู้ใช้ตรวจจับได้ทุกครั้งที่เดา (เคยเดา geometry สไปรต์ผิด, เคยอ่านรูปผิดแล้วบอกว่าใช้ได้) ถ้าไม่แน่ใจให้บอกว่าเป็นสมมติฐานและระบุว่าจะรู้ผลได้ยังไง
6. **ผู้ใช้ทดสอบเองในเกม** และ import แพ็กเข้าโลกใหม่เองทุกครั้ง — งานของเราคือแก้ไฟล์ในโปรเจกต์ + ตรวจด้วยเครื่องมือให้ผ่านก่อนส่ง แล้วบอกให้ชัดว่าต้องดูอะไร
7. คุยภาษาไทย ศัพท์เทคนิคภาษาอังกฤษ ตอบกระชับ ไม่ต้องขอโทษยืดยาว ยอมรับตรง ๆ เมื่อผิด

---

## 1. โปรเจกต์คืออะไร

พอร์ตม็อด Java **Epic Fight** มาเป็นแอดออน Bedrock: โมเดลผู้เล่นแบบใหม่ (ลำตัว/แขน/ขาแยกท่อนบน-ล่าง) + state machine ท่าต่อสู้ + คาตานะ `mb:onimaru_kunitsuna` + หอก `mb:spear` + ตู้เสื้อผ้า (สกิน/ทรงผม/ที่คาดผม) + ทำให้ไอเทม vanilla ตามมือโมเดลใหม่
เกมที่ใช้: **Bedrock 1.26.40.27 preview** (มีหอก wooden_spear…copper_spear, เครื่องมือทองแดง)

มี 2 โหมด สลับด้วย `v.mb_enable` (สคริปต์ BP ตั้งให้):
- **เปิด combat** → วาด `geometry.mb_player_body` (โมเดล Epic Fight) + ตัวคุมท่า `controller.animation.mb_player_body`
- **ปิด combat / มุมมองที่ 1 / paperdoll** → วาด `geometry.humanoid.custom` (steve) + `controller.animation.player.root` ของเกม

---

## 2. โฟลเดอร์ทั้งหมดที่เกี่ยว

| ที่ | คืออะไร | แตะได้ไหม |
|---|---|---|
| `D:\Project moon\Epic Fight\Epic Fight\` | **โปรเจกต์หลัก** `RP/` + `BP/` | ✅ นี่คือที่ทำงาน |
| `D:\Project moon\Epic Fight\tools\` | เครื่องมือตรวจ/สร้าง (ดูข้อ 7) | ✅ |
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
- `animation_controllers/mb_player_body.ac.json` — state machine โหมด combat **41 state**: init, stand/stand_draw/stand_drawn/stand_sheathe, walk*/run*/crouch*/jump, attack (dispatcher) + attack_draw(_end) + attack_1..3(_end), swim*, hurt(dispatcher)+hurt_1..3, **eat / bow_draw / shield_hold / shield_end** (ใหม่ 12 ก.ย.)
- `render_controllers/mb_player.rc.json` — ตัวคน (`mb_player_body`), steve (`player.first_person`/`third_person` ใช้ `Array.skins[q.variant]`), คาตานะ (`mb_player_sword`), หอก (`mb_player_spear`), ทรงผม/ที่คาดผม (`bunny.head`/`bunny.band`)
- `render_controllers/mb_default.rc.json` — ของ attachable: `mb_default` (geometry.mb_empty = ซ่อน), `mb_sword_item`, `mb_spear_item`, **`mb_held_item`** (ไอเทม vanilla: สลับ geometry ตาม `q.is_first_person`)
- `models/entity/EpicFight_body.geo.json` — `geometry.mb_player_body` 41 bones: `PRoot→PWaist→PBody1→PBody2→PRightArm1→(rightArm)→PRightArm2→mb_hand_r3→mb_hand_r→rightItem` (pivot [-6,14,1]) ซ้ายเหมือนกัน, ขา `PRightLeg1→PRightLeg2`, `PHead`; มี helper bone ชื่อ vanilla (`body`,`head`,`rightArm`,`rightLeg`,`rightBoot`,…) ไว้ให้เกราะ/ของเกาะ — **Blockbench เขียนทับไฟล์นี้ทุกครั้งที่ export**
- `models/entity/EpicFight_sword.geo.json` (คาตานะ `bone3` ใต้ PRightArm2 pivot [-6,14,1] rot [90,0,-90] + ฝัก `bone2`), `EpicFight_spear.geo.json`, `mb_katana_item.geo.json`/`mb_spear_item.geo.json` (เวอร์ชันสำหรับ attachable โหมดปกติ), `mb_empty.geo.json`, `black_head*.geo.json`, `headband.geo.json` (bone `mb_band`)
- `models/entity/mb_held_item.geo.json` (มุมมอง 3, **ล็อค**) / `mb_held_item_fp.geo.json` (มุมมอง 1) — `geometry.mb_held_item(_fp)`: bone `rightitem` + `binding: q.item_slot_to_bone_name(c.item_slot)` + `texture_meshes` (เอนจินปั้นไอคอนเป็น 3D)
- `animations/` — คลิปของผู้ใช้ (ทำใน Blockbench): `1-EpicFight` (ชุด 1 ชักดาบ), `2-EpicFight` (ชุด 2 ในฝัก), `normal-EpicFight` (มือเปล่า + Eat/Hold-Shield), `Global-EpicFight` (อาวุธ vanilla + Hold-Shield-Normal2), `1-Nomal-Attack-EpicFight` (ตีคาตานะ 3 ไม้ + End), `2-Nomal-Attack-EpicFight` (ท่าชักตี), `normal-Attack-EpicFight` (ตีมือเปล่า + Bow-Normal-Attack), `Global-Attack-EpicFight`; ของเรา: `mb_extra` (head_look, swim_pose, item_hold), `mb_item_gatk` (`animation.model.new` เหวี่ยง rightItem ตอนตี Global), `mb_held_item` (held_item_fp/_tp)
- `attachables/` — `mb_onimaru_kunitsuna.json`, `mb_spear.json` (ซ่อนตอน combat/โชว์โมเดลตอนปกติ ด้วย `v.mb_normal_mode ?? 0`), **`mb_item_*.json` 299 ไฟล์** (สร้างโดย `tools/build_items.py` ห้ามแก้มือ)
- `textures/entity/` — `epicfight_player.png` (UV คาตานะ/ตัว), `epicfight_spear.png`, `mb_empty.png`, `clothes_skin/clothe1..7.png` (ชุด = สกินทั้งตัว HD 512/1024 หัวโปร่งใส), `head_skin/`, `headband.png`

### BP
- `entities/player.json` — component group `bunny:clothe_0..7` (→ `minecraft:variant`), `bunny:head_0..3` (→ mark_variant), `bunny:band_0..1` (→ skin_id) + event ชื่อเดียวกัน
- `scripts/main.js → menu_ui.js` (ฟอร์มตู้เสื้อผ้า, custom command `bunny:menu`, item component `bunny:cosmetic_menu`), `wardrobe.js` (triggerEvent + dynamic property จำค่า + restore ตอน spawn), `cosmetics.js` (ทะเบียนหมวด)
- `@minecraft/server 2.7.0` — **ไม่มี `world.beforeEvents.chatSend`** แล้ว (เคยทำสคริปต์ทั้งไฟล์ตายตั้งแต่โหลด) ต้อง guard ด้วย `?.`

---

## 4. ระบบทำงานยังไง (สรุปตรรกะ)

### น้ำหนักชุดท่า — ทุก state ผสม 4 ชุดด้วยน้ำหนักรวม = 1.0 เสมอ
```
v.mb_w_n = 1 - v.mb_armed                       ชุด Normal (มือเปล่า)
v.mb_w_g = v.mb_armed * v.mb_gw                 ชุด Global (อาวุธ vanilla ทุกชนิด)
v.mb_w_1 = v.mb_armed * (1-v.mb_gw) * v.mb_blend        ชุด 1 (คาตานะชักออก / หอก)
v.mb_w_2 = v.mb_armed * (1-v.mb_gw) * (1-v.mb_blend)    ชุด 2 (คาตานะในฝัก)
```
`mb_armed`/`mb_gw`/`mb_blend` เฟดด้วยตัวจับขอบ (edge detect) ใน pre_animation — **ห้ามใส่ `!v.is_paperdoll` ในเงื่อนไขถือไอเทม** (pre_animation รันหลายรอบ/เฟรม ค่าพลิกจะรีเซ็ตนาฬิกาตลอด)

### ตัวแปรสำคัญ (player.entity.json pre_animation — ลำดับสำคัญ!)
`v.mb_master=1` → `melee_spear_equipped` + guard `??` ตัวแปรหอก → `v.mb_hold_sword` (คาตานะ) / `v.mb_hold_spear` → `v.mb_katana_like` → `v.mb_wg_sword/axe/pick/shovel/hoe/range/new` → `v.mb_other_weapon` → `v.mb_global` → `v.mb_weapon` → **`v.mb_block` / `v.mb_bow` / `v.mb_bow_draw` / `v.mb_eat`** → เฟด armed/gw → swing (`v.mb_swing_t`) → `v.mb_atk_cd`, `v.mb_hurt_lock` (ต้องอยู่**ก่อน**) → `v.mb_can_attack` → ความยาวคลิป `v.mb_atk_len_1/2/3/e/d/de` (คาตานะ 0.2/0.8/0.6/1.0, มือเปล่า 0.3, Global 0.4/0.5/0.4, End 0.4) → `v.mb_react_lock=1.0` (ตี ห้ามขัด), `v.mb_react_lock_e=0.3` (ท่าเก็บท่า ขัดได้) → hurt (`v.mb_hurt_t`, `v.mb_hurt_stage` 1→2→3 ถ้าโดนซ้ำใน 2 วิ) → drawn/blend → weights → move flags (`mb_walk/run/sneak/sneak_walk/air/swim`) → item knobs `v.mb_item_*`

### คอมโบตี
`attack` dispatcher → `attack_1` (ตั้ง `v.mb_combo_t`, `v.mb_atk_next=2`) → ถ้ากดอีกหลังคลิปจบ → `attack_2` → `attack_3` → วน 1; ไม่กด → `attack_N_end` (ตั้ง `v.mb_combo_end_t`) → `stand_drawn`/`stand`
คาตานะในฝัก (`v.mb_blend<0.5`) กดตี → `attack_draw` (ชักพร้อมตี) → นับเป็นไม้ 1
`mb.item_gatk` ซ้อนใน attack_* ด้วยน้ำหนัก `v.mb_w_g` (ขยับเฉพาะ rightItem; ใช้ `anim_time_update: q.life_time - v.mb_combo_t` เพื่อไม่รีสตาร์ทข้าม state)
ท่าไม้ 3 หมุน 340° → `End-3` ใช้คีย์ `pre/post` ที่ 0.125 กระโดด 360→0 (ไม่หมุนย้อน) — `tools/fix_spin.js` ซ่อมให้หลัง Blockbench export ทุกครั้ง

### ท่าใช้ไอเทม (ใหม่)
`eat` (`Eat-Normal`), `bow_draw` (`Bow-Normal-Attack`), `shield_hold`/`shield_end` (`Hold-Shield-Normal` มือเปล่า / `Hold-Shield-Normal2` ถืออาวุธรวมคาตานะ) — เข้าได้จาก `stand`/`stand_drawn` **เฉพาะตอนยืนนิ่ง** (คลิปทั้งตัว เดินแล้วขาค้าง) ขยับ → ออกไปท่าเดินทันที หยุด → กลับเข้าเอง; โดนตีขัดได้เสมอ
ยังไม่มี `Eat-Global`/`Bow-Global` — ผู้ใช้จะทำ พอมีให้เพิ่ม alias + น้ำหนักในสองบรรทัด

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
- parent ข้าม geometry ไม่ได้ → ดาบ/หอกต้องเป็นอีก geometry ที่มี bone ชื่อชุดเดียวกับตัวคน (PRoot…PRightArm2) แล้วให้อนิเมชั่นตามชื่อขยับให้ (แพตเทิร์น Titanfall)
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
node fix_spin.js         ซ่อมท่าหมุน End-3 + bone3 ไม้ 1 หลัง Blockbench export
python build_items.py    สร้าง attachables/mb_item_*.json ใหม่ทั้งชุด (ลบของเก่าเอง)
node sync_to_world.js --write   คัดลอกเข้าโลกล่าสุด (ไม่จำเป็นถ้าผู้ใช้ import เอง)
```
ผลที่ถือว่า "ผ่าน": molangcheck ไม่มีปัญหา / bones ok / pipeline clean / no duplicate / ทุกชุดตรง / check.py เหลือแค่ 3 รายการ built-in / sim ไม่มี weight violation

### ขั้นตอนงานประจำ
- **เพิ่มท่าใหม่**: ผู้ใช้ทำคลิปใน Blockbench → เราเพิ่ม alias ใน `player.entity.json` (`"mb.xxx": "animation.player_Epic_Fight.<ชื่อจริง>"`) → เพิ่ม state/transition ใน `mb_player_body.ac.json` (มี `on_entry v.mb_st`, transition `hurt` ก่อนเสมอ, น้ำหนักรวม 1) → sim.js → check
- **เพิ่มอาวุธ Epic Fight ใหม่**: geometry ที่มี bone ชุด PRoot…PRightArm2 + bone อาวุธ pivot ที่มือ `[-6,14,1]` → RC ใน mb_player.rc.json + เงื่อนไข `v.mb_hold_x` → attachable ซ่อน/โชว์ตามโหมด (ดู mb_spear.json)
- **จูนท่าถือไอเทม**: มุมมอง 1 แก้ `mb_held_item_fp.geo.json` + คลิป `held_item_fp` ใน Blockbench; มุมมอง 3 **ล็อคแล้ว**
- **เพิ่มไอเทม vanilla ให้ตามมือ**: แก้ตาราง/กฎใน `build_items.py` แล้วรัน (เฉพาะประเภทเครื่องมือเท่านั้นที่จะได้ผลจริง)
- **หลังผู้ใช้ export Blockbench**: fix_spin.js → dupanim.js → atkcheck.js

---

## 7. สถานะปัจจุบัน (12 ก.ย. 2026)

✅ ใช้ได้แล้ว: คอมโบคาตานะ 3 ไม้ + ชุด 2 ชักตี, ไม่แข็งตอนเข้าเกม, หอก mb:spear, ที่คาดผมตรงหัว, ตู้เสื้อผ้าทั้งสองโหมด, รองเท้าตาม leg2, เครื่องมือ/อาวุธ vanilla ตามมือมุมมองที่ 3 (ค่าล็อค), 299 attachable
🧪 รอผู้ใช้ทดสอบ (ยังไม่มีผล): มุมมองที่ 1 ของไอเทม (ตั้ง = ค่ามุมมอง 3, สมมติฐานว่าเกมจัดท่าผ่าน bone ให้เอง), หอก/โล่/สามง่ามมุมมองที่ 1 หลังเติม alias, ท่ากิน/โล่/ง้างธนูในโหมด combat, อาวุธในโหมดปกติหลังถอยการเปลี่ยนชื่อ steve
❌ ทางตัน: บล็อก/ไอเทมแบนในโหมด combat (ดูข้อ 5)

### งานค้าง / ตัวเลือกที่เสนอไว้
1. **แยกเสื้อ–กางเกง** ผู้ใช้ยังไม่ตอบว่าเอาแบบไหน: (A) ตัดเท็กซ์เจอร์ 7 ชุดเป็นเสื้อ 7 + กางเกง 7 อัตโนมัติ วาดเป็นเลเยอร์ทับสกินจริง (ต้อง: geometry overlay ลำตัว+แขน / ขา สำหรับทั้ง mb_player_body และ steve, entity property `bunny:shirt`/`bunny:pants` client_sync, 4 RC, หมวดใหม่ใน cosmetics.js) หรือ (B) โมเดล 3D แยกชิ้นจาก Blockbench (ต้องรอของ)
2. `Eat-Global` / `Bow-Global` เมื่อผู้ใช้ทำเสร็จ
3. คลิปกิน/โล่แบบ "ท่อนบนอย่างเดียว" ถ้าอยากเล่นตอนเดิน → ซ้อนเป็นเลเยอร์แบบ mb.item_gatk
4. ท่าตีอาวุธ vanilla ให้ไอเทมเหวี่ยง (`animation.model.new` ทำงานอยู่ ตรวจว่าดูดีไหม)
5. ทดสอบสมมติฐาน `rightArm` สำหรับบล็อก (แลกกับแขนเสื้อเกราะตามปลายแขน)
6. ล้าง attachable ที่ไม่มีผล (ไอเทมแบนที่ไม่ใช่เครื่องมือ) ถ้าอยากให้แพ็กเล็กลง — ตอนนี้ปล่อยไว้ ไม่เป็นอันตราย
7. ถอด bone `mb_hand_r3/mb_hand_r` ที่ไม่ได้ใช้แล้ว (ทางเลือก)
8. เดิม: `swim_end → stand → stand_draw` ชักดาบซ้ำ, `stand_drawn` guard ใน hurt_1/2/3 (ยังไม่แก้)
9. สกินเพิ่ม clothe8..15 — ไฟล์ PNG ยังไม่ได้ถูกวางที่ `RP/textures/entity/clothes_skin/`

---

## 8. ประวัติที่ควรรู้ (เพื่อไม่ทำผิดซ้ำ)
- ไปเปลี่ยนชื่อ alias/แก้ hurt เกินสั่ง → โดนเตือน (กฎข้อ 2)
- ล้าง `2-Nomal-Attack-EpicFight` เป็น `{}` เพราะคิดว่าซ้ำ → ต้องกู้คืน
- เดา geometry สไปรต์ `[16,16,1]` → ของจริง `item_sprite` คือ `origin [-4,-2,0] size [8,8,0]` texture 8×8 → เลิกเดา อ่านไฟล์เกม
- อ่านสกรีนช็อตผิด บอกว่า "เอียงแล้ว" ทั้งที่ไม่เอียง → ผู้ใช้จับได้ ดูรูปให้ละเอียด อย่ารีบสรุป
- ตั้ง `melee_spear_equipped = 0` เพื่อดับ error → ทำระบบหอก 1.26 พัง
- เปลี่ยนชื่อ rightItem ของ steve เพื่อทดลอง → อาวุธโหมดปกติเพี้ยน ต้องถอย (ทดลองอะไรที่แตะโหมดปกติ ต้องบอกผู้ใช้ว่าเป็นการทดลองและเตรียมถอย)
- sync tool ชี้โลกตายตัวทั้งที่ผู้ใช้สร้างโลกใหม่ทุกรอบ → คิดว่าซิงก์แล้วแต่ไฟล์ไม่ถึงเกม
