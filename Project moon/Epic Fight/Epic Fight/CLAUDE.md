# Epic Fight — Dark Spear (ต้นแบบหอก) — คู่มือส่งต่องาน

อัปเดต: 30 ก.ย. 2026 ดึก — โฟลเดอร์นี้แยกจากระบบตู้เสื้อผ้า (`E:\Auto Clothes\...`) โดยสิ้นเชิง ผู้ใช้สั่ง "ทำมาในนี้ก่อน"
คุยภาษาไทย ศัพท์เทคนิคอังกฤษ / ผู้ใช้ import + ทดสอบในเกมเอง (ขึ้นเวอร์ชัน manifest เอง) / ห้ามเดา ต้องอ่านไฟล์จริง + ContentLog

## คำสั่งล่าสุดของผู้ใช้ (30 ก.ย. ดึก)
**"ทำให้มันเหมือนดาบทั้งหมด ดาบเป็นต้นแบบ ทั้งอนิเมชั่นทั้งหมด แค่โมเดลเป็นหอกนี้"**
→ หอก = คาตานะ (mb:onimaru_kunitsuna) ทุกอย่าง ต่างแค่โมเดล แบบแรก (ชุดท่า S ท่าขวาน + ท่าเขียนใหม่) ถอดออกแล้ว
  สำเนาแบบแรกอยู่ใน `_backup\s-set_2026-09-30\` (ท่า Spear-*, spear_clips.py, entity/ac ก่อนแปลง, builder เก่า)

## ⚠ แพ็กทำงานย้ายแล้ว (5 ต.ค.) — `EpicFight - YKatana - Scythe`
ผู้ใช้: "ทำเสร็จแล้วก็ไปทำได้เลย แต่แยกโฟลเดอร์นะเป็น YKatana - Scythe นะ แยกเป็นอีกอันเป็นเหมือน backup ไว้"
- **`EpicFight - YKatana - Scythe\{BP,RP}`** = แพ็กทำงานตอนนี้ (สำเนา Dark Spear เช้า 5 ต.ค. รวมท่าที่ผู้ใช้ Save All แล้ว + งานข้อ "อาวุธ Yume 5 ต.ค." ข้างล่าง)
  `.mcaddon` = `EpicFight - YKatana - Scythe\EpicFight - YKatana - Scythe.mcaddon` / manifest UUID เดียวกับ Dark Spear (1.0.30 ตอนแยก — ผู้ใช้ขึ้นเวอร์ชันเอง)
- **`EpicFight - Dark Spear\`** = backup (สภาพเช้า 5 ต.ค. ก่อนแยก) — **ไม่แตะแล้ว** / tools ทุกตัวชี้แพ็กใหม่ (แทนข้อความ path ใน tools/*.py *.js + apply_attack_timing.bat)
  tools ก่อนแยก + attack_timing.json/CLAUDE.md เดิม สำรองไว้ `_backup\split-ykatana-scythe_20261005-082121\`
- rig เคียว/คาตานะ Yume ตัวใหม่อยู่ **ในโฟลเดอร์แพ็กใหม่** (`EpicFight - YKatana - Scythe\scythe-model.bbmodel` / `ykatana-model.bbmodel`, path ท่า = `RP/animations/...`)
  rig ชื่อเดียวกันที่โฟลเดอร์ Epic Fight = ของเดิม (ผู้ใช้จัดตำแหน่งอาวุธ 5 ต.ค.) ยังชี้ไฟล์ท่าใน Dark Spear — เก็บไว้เป็นฐาน/backup อย่าเปิดทำงานต่อ
  ⚠ `spear-model.bbmodel` / `axe-model.bbmodel` (โฟลเดอร์ Epic Fight) path ท่ายังชี้ `EpicFight - Dark Spear/...` -> Save All จะลง backup ไม่ใช่แพ็กใหม่ (บอกผู้ใช้แล้ว ยังไม่ได้ย้าย)
- หัวข้อด้านล่างที่เขียนว่า "แพ็กนี้" / `EpicFight - Dark Spear\...` = ตอนนี้หมายถึงแพ็กใหม่ (ประวัติก่อน 5 ต.ค.)

## โฟลเดอร์

> **(20 ต.ค.) RP/BP ของแพ็กหลักแยกโฟลเดอร์ย่อยตามอาวุธแล้ว** — path ในหัวข้อเก่า ๆ ข้างล่างเป็นแบบชั้นเดียว ดูหัวข้อ "⚠ 20 ต.ค. — แพ็กหลักแยกโฟลเดอร์ย่อย" ท้ายไฟล์ / กฎ: tools\packpaths.py

| ที่ | คืออะไร | แตะได้ไหม |
|---|---|---|
| `EpicFight - YKatana - Scythe\{BP,RP}` | **แพ็กทำงาน (5 ต.ค.)** = Dark Spear + คาตานะ Yume ชุดท่าของตัวเอง + เคียวไม่มีสกิล | ✅ |
| `EpicFight - YKatana - Scythe\*.bbmodel` | rig ทำท่าเคียว / คาตานะ Yume (tools\build_yume_rigs.py) | ✅ ผู้ใช้ทำท่า |
| `EpicFight - Dark Spear\{BP,RP}` | backup (สภาพเช้า 5 ต.ค.) = สำเนา `Epicfight - can use` + หอก `mb:dark_spear` + Yume 4 ต.ค. | ❌ ไม่แตะแล้ว |
| `EpicFight - Dark Spear\EpicFight - Dark Spear.mcaddon` | ไฟล์ import ของ backup (4 ต.ค.) | ❌ |
| `tools\build_dark_spear.py` | ต่อหอกเข้าแพ็ก (รันซ้ำได้ ไม่ซ้ำซ้อน) | ✅ |
| `skill + prompt\` | โจทย์ของผู้ใช้ (docx / เสียง / zip particle / รูป) | ❌ อ่านอย่างเดียว |
| `yume + prompt\` | โจทย์อาวุธ Yume Shirokane (zip 4 ต.ค. แตกไว้: คาตานะ bbmodel / docx / เสียง / particle) | ❌ อ่านอย่างเดียว |
| `scythe-model.bbmodel` / `ykatana-model.bbmodel` (โฟลเดอร์ Epic Fight) | rig รุ่น 4 ต.ค. (ผู้ใช้จัดตำแหน่งอาวุธ 5 ต.ค.) ชี้ท่าใน Dark Spear — ฐานของ rig ใหม่ | ❌ เก็บไว้ |
| `E:\Project moon\Addon general\Demon Spear` | ต้นทางโมเดล/ลาย/ไอคอนหอก | ❌ อ่านอย่างเดียว |

## หอกทำงานยังไง (แบบคาตานะ)

- `player.entity.json`: `v.mb_hold_sword = is_item_name_any(..., 'mb:onimaru_kunitsuna', 'mb:dark_spear')`
  → ชุดท่า 1/2 (ชักดาบ/เก็บดาบ), ท่าตี Normal-Attack-Sword-*, ความยาว, คอมโบ, ชักค้าง 4 วิ, เสียง/รอยฟัน mb_fx ของคาตานะทั้งหมด
- `v.mb_hold_spear` ใช้แค่เลือกโมเดล: `controller.render.mb_player_sword` วาดเมื่อ `mb_hold_sword && !mb_hold_spear` / `controller.render.mb_player_spear` วาดเมื่อ `mb_hold_spear`
- `geometry.mb_player_spear` (`RP/models/entity/mb_player_spear.geo.json`, สร้างโดย builder) = โครงเดียวกับ `geometry.mb_player_sword`:
  `bone3` (มือขวา) → `bone` = เมชหอก Demon Spear แทนใบคาตานะ / `bone2` (มือซ้าย) = ฝักดาบ ไม่มีเมช
  ใบหอกกับใบคาตานะอยู่ระนาบ x-y ปลายไป +y เหมือนกัน วางตรง ๆ ได้ (เลื่อน z +0.5 ให้จุดจับตรง pivot bone3)
  ⚠ ห้ามใส่ `binding` ใน bone ของโมเดลตัวละคร (เคยมี `mb_hand_r3` binding ชี้ตัวเองจาก Blockbench → หอกหาย)
- ท่าเก็บดาบ (ชุด 2): หอกไปอยู่ที่สะโพกซ้ายตำแหน่งเดียวกับคาตานะในฝัก (ตามคำสั่ง "เหมือนดาบทั้งหมด")
- ถือมือซ้าย = สะพายหลัง: `mb_spear_attach.geo.json` (bone `spear-offhand` binding `'offhand-back'`) + bone `offhand-back` ใน `EpicFight_body.geo.json` — **ผู้ใช้แก้เอง builder ไม่ทับ**
  (มุมมองที่ 1 / หน้ากระเป๋า โครงเป็น vanilla ไม่มี bone นี้ → ContentLog "binding expression returned a bone name that doesn't exist" รัว — ไม่ทำให้หอกหาย)
- มุมมองที่ 1 ไม่วาดอาวุธ Epic Fight ทุกชิ้น (กฎ 17 ก.ย.)

### ชุดท่าของหอกเอง (1 ต.ค.) — ผู้ใช้ "จะทำอนิเมชั่นใหม่ทั้งหมดของหอก แล้วก็สกิลด้วย"
- **rig Blockbench**: `spear-model.bbmodel` (โฟลเดอร์นี้) สร้างโดย `tools\build_spear_rig.py` จาก `Epic Fight - backup start\last-model.bbmodel`
  (rig คาตานะของผู้ใช้: ใบคาตานะใน `bone` → เมชหอก, ฝักใน `bone2` → เอาออก, อนิเมชั่นเก่าที่ฝังไว้ล้างออก)
  ⚠ Blockbench แบบ Bedrock entity = **single texture** (ทุกหน้าใช้เท็กซ์เจอร์แรก, เห็นในโค้ด bbmodel parse) → rig ใช้ atlas เดียว
    2048x1024 (uv 256x128): ซ้ายลายตัวคนเดิม / ขวาลายหอก (ขยาย x2) — rig เดิมขวาน/มีดคู่ก็โดนแบบนี้ (หน้าอาวุธถูกเซฟกลับเป็น texture 0)
  ⚠ rig นี้ใช้ทำ **อนิเมชั่นเท่านั้น** ห้าม export โมเดลจาก rig ทับ `mb_player_spear.geo.json` (โครง/ลายไม่เหมือนในเกม)
  ไม่ทับ rig ถ้ามีไฟล์อยู่แล้ว (`--force` ถึงสร้างใหม่)
- **ไฟล์ท่า** (แยกแบบอาวุธอื่นตามคำสั่ง 1 ต.ค.): `RP\animations\Spear-Move-EpicFight.animation.json` (42) /
  `Spear-Attack-EpicFight.animation.json` (8: ตี 3 ไม้ + เก็บ + ตีชัก 1-2) / `Skill-Spear-1..3` อยู่ท้ายไฟล์สกิลรวม `Skill-EpicFight.animation.json`
  53 คลิป = สำเนาคาตานะเปลี่ยนชื่อ: Sword/Katana → Spear, ท่ากลาง `Run-Start-1` → `Run-Start-Spear-1` (`spear_clip_name()` ใน builder)
  builder เติมเฉพาะคลิปที่ขาด ไม่แตะที่ผู้ใช้แก้แล้ว / ไฟล์ Move/Attack เขียนหน้าตาแบบ Blockbench (`tools\bbjson.py`) ไม่มีคอมเมนต์
  ไฟล์สกิลรวมหน้าตาผสม (บางส่วน Blockbench บางส่วนเครื่องมือเก่า) → เติมแบบแทรกข้อความท้ายไฟล์ ห้าม dump ทั้งไฟล์
  (ไฟล์รวมแบบแรก Spear-EpicFight.animation.json ถูกแตกแล้วย้ายไป `_backup\spear-combined_2026-10-01`)
  rig หอกไม่มี bone ขวาน/มีดคู่ — import Skill-EpicFight แล้ว Blockbench เก็บคีย์ของ bone ที่ไม่มีไว้เป็น "unassigned animators"
  (เห็นในโค้ด Blockbench: ไม่หาย) แต่อย่าแก้สกิลอาวุธอื่นใน rig นี้
- **ต่อสาย**: ทุกช่องของคาตานะใน `mb_player_body` (น้ำหนักมี `v.mb_w_1`/`v.mb_w_2`) แตกเป็น
  `"<alias>": "(W) * (1.0 - v.mb_hold_spear)"` + `"<alias>_sp": "(W) * v.mb_hold_spear"` / alias `<alias>_sp` → คลิปหอก ใน entity
- **ความยาว**: state ยังใช้ความยาวของคาตานะ (`v.mb_hold_sword` ในโซ่ `v.mb_len`) — ผู้ใช้เปลี่ยนความยาวคลิปไหน ต้องเติม
  `(v.mb_hold_spear ? ใหม่ : ...)` หน้า `v.mb_hold_sword` ใน state นั้น (atkcheck มีชุด Spear คอยฟ้องท่าตี 3 ไม้) / สกิล: `SKILL_LEN` + `CFG` ใน skill_spear.js

### หอกไม่มีชุด 2 + หัวใต้ PBody2 (ผู้ใช้สั่ง 1 ต.ค. ค่ำ)
- **ไม่มีชุด 2**: ถือหอก = ถืออาวุธตลอด — `v.mb_drawn = v.mb_hold_sword && (v.mb_hold_spear || ...)`,
  `v.mb_blend = v.mb_hold_spear ? 1.0 : (...)`, state `stand`/`swim` → `stand_drawn`/`swim_drawn` ตรง ๆ เมื่อถือหอก
  ไม่มีคลิป `*-Spear-2`, ท่าชัก/เก็บ (`Stand/swim-Spear-1-2/2-1`), ตีชัก (`Normal-Attack-Spear-(End-)1-2`) — ลบออกแล้ว (สำรองใน `_backup\before-no-set2_2026-10-01`)
  ช่องเหล่านั้นในตัวคุมท่า alias `_sp` ชี้ไปคลิปชุด 1 ที่คู่กัน (`spear_targets()`/`SET2_REDIRECT` ใน builder) — sim.js ฟ้องถ้าหอกเข้า state ชุด 2
  เหลือ 29 คลิป: Move 20 (`*-Spear-1`) / Attack 6 / Skill 3
- **หัวใต้ PBody2**: rig `spear-model.bbmodel` (ผู้ใช้ย้ายเอง) + ในเกม `geometry.mb_player_body_spear` (`mb_player_body_spear.geo.json`
  สร้างจาก `EpicFight_body.geo.json` ทุกครั้ง แก้แค่ parent ของ PHead) — RC `mb_player_body` และ `player.first_person` (โครงที่หมวก/ของบนหัวเกาะ)
  เลือกด้วย `(variable.mb_hold_spear ?? 0.0)` / ตัวคนตอนถืออาวุธอื่นยังเป็นหัวใต้ body/PWaist เหมือนเดิม (ท่าเก่าไม่เพี้ยน)
- **ท่าหอกไม่มี position ของ PHead** (ตัดทิ้งหมดแล้ว — ของเดิมคือคาตานะเลื่อนหัวตามลำตัวเอง)
- **ความยาว state ตอนถือหอก = ความยาวคลิปหอกจริง**: `"v.mb_len = v.mb_hold_spear ? L : (<สูตรเดิม>);"` (`sync_spear_lengths()`) — atkcheck ชุด Spear ต้องแก้เลขตามถ้าท่าตีเปลี่ยนความยาว
- **ดึงงานจาก rig**: `python tools\spear_sync.py` (rig → แพ็ก เฉพาะคลิปที่ต่างจริง + ตัด position หัว + ปรับความยาว) /
  `--rig` = ล้าง rig ด้วย (ลบท่าชุด 2 + คีย์ position หัว) — ไม่ยอมทำถ้า Blockbench เปิด spear-model ค้างแบบยังไม่เซฟ (●)
  ท่าที่ใน rig มีคีย์แค่ที่ 0 วิ (ยาว > 0) = ถือว่ายังทำไม่เสร็จ ข้าม (เว้นแต่ `--all`)
  ⚠ Blockbench ของผู้ใช้: **Ctrl+S = "Save Model" (export โมเดล + ถามเซฟลาย atlas)** ไม่ใช่เซฟโปรเจกต์ — เซฟโปรเจกต์ = File > Save Project (Ctrl+Alt+S)
  ⚠ DevTools ของ Blockbench กันการวางโค้ด (ต้องพิมพ์ "allow pasting") — ไม่ปิดการป้องกันนั้น ใช้วิธีเซฟ > ปิดแท็บ > รัน spear_sync --rig > เปิดใหม่ แทน
  ตัวอ่าน bbmodel = `tools\bb_anim.py` (Blockbench เก็บ rotation กลับ x,y / position กลับ x, คีย์เดียว = ค่าคงที่,
  step = ค้างค่าคีย์นั้นจนคีย์ถัดไป — แก้ 2 ต.ค. ดูหัวข้อ rig ขวาน)

### position ของหัว = 0 ทุกอาวุธ (ผู้ใช้สั่ง 1 ต.ค. ค่ำ)
- `tools\zero_head_pos.py` ตั้งค่า position ของ PHead = 0 ในท่าผู้เล่นทุกไฟล์ (174 คลิป / 14 ไฟล์) แบบแทนตัวเลขในข้อความ (ส่วนอื่นเหมือนเดิมทุกตัวอักษร
  — ตรวจก่อนเขียนทุกไฟล์) / `--rig` = คีย์ใน spear-model.bbmodel ด้วย (95 คีย์) / ข้าม dagger-epicfight (attachable) + mb_arm_layer (กิน/โล่/กล้อง)
  สำรอง: `_backup\zero-head-pos_20261001-183423` (แพ็ก) / `_backup\zero-head-pos_20261001-183450` (rig)
- **หัวใต้ PBody2 ทุกอาวุธแล้ว** (ผู้ใช้: "หัวไม่ติดกับตัว"): `EpicFight_body.geo.json` PHead.parent = "PBody2" (แก้ field เดียว
  สำรอง `_backup\head-under-pbody2_2026-10-01`) — `mb_player_body_spear` จึงเหมือนตัวหลักแล้ว (RC ยังสลับได้ ไม่เป็นไร)
  ผลข้างเคียง: rotation หัวของท่าเก่าตั้งไว้ตอนหัวไม่ตามลำตัว -> ท่าโน้มตัวหน้าก้มลงมากขึ้น (เสนอชดเชยอัตโนมัติไว้ ยังไม่ได้ทำ)
  rig เก่าของผู้ใช้ (last-model/axe/dagger ใน backup start) ยังหัวใต้ PWaist — บอกผู้ใช้ให้ย้ายเองใน Blockbench ถ้าจะทำท่าอาวุธนั้นต่อ

### เวลาเล่น + skip ของท่าตี แยกทีละท่า (ผู้ใช้สั่ง 1 ต.ค. ค่ำ)
- ตาราง: **`attack_timing.json`** (โฟลเดอร์นี้) — ทุกอาวุธ ทุกไม้ + เก็บท่า: `len` (เล่นกี่วิ) / `skip`
  (ท่าตี = กดตีซ้ำตัดเข้าไม้ถัดไปได้ตั้งแต่วิที่เท่าไร / เก็บท่า = เดิน-วิ่ง-ย่อ-กระโดด-ว่ายตัดได้ตั้งแต่วิที่เท่าไร; กดตีตัดเก็บท่าได้ทันทีเสมอ)
- `python tools\apply_attack_timing.py` เขียนลง ac (`v.mb_len` / `v.mb_cut` ทุก state attack_*), combo.js (ขวาน: len/lenE/skip ต่อไม้),
  atkcheck.js (len/lenE) + ค่าเริ่ม `v.mb_cut` ใน entity / เตือนถ้าคลิปยาวไม่ตรง len / `--reformat` = จัดตารางหนึ่งท่าหนึ่งบรรทัด
- ค่าเริ่มสร้างจากของเดิม (skip ท่าตี = ครึ่ง len, เก็บท่า = len) — sim.js ออกมาเหมือนเดิมทุกบรรทัด / ทดสอบแก้ skip แล้วผลเปลี่ยนจริง
- ปุ่มเก่า `v.mb_combo_cut` ไม่ใช้กับท่าตีแล้ว / `v.mb_end_skip_move` ยังใช้ (1 = เดินตัดเก็บท่าได้ทันทีทุกท่า)
- builder/spear_sync ไม่แตะความยาว state ท่าตีแล้ว (ตารางเป็นตัวจริง) — spear_sync แค่เตือนถ้าคลิปหอกยาวไม่ตรงตาราง
- ⚠ ถ้าเพิ่มอาวุธใหม่: เพิ่มใน WEAPONS ของ apply_attack_timing.py + แถวในตาราง
- **ผู้ใช้กดเอง**: `apply_attack_timing.bat` (โฟลเดอร์นี้) = ใส่ตาราง + atkcheck + sim + แพ็ก .mcaddon (`tools\pack_mcaddon.py` ไม่แตะ manifest
  — ผู้ใช้ขึ้นเวอร์ชันเอง ตอนนี้ 1.0.9) / bat ต้องเป็น CRLF + chcp 65001 / findstr จับข้อความไทยไม่ได้ -> เช็ก "!!" แทน
- ⚠ ผู้ใช้สั่ง "ไม่ต้องคุมคอม" (1 ต.ค. ค่ำ) — ห้ามใช้ computer-use กับเครื่องผู้ใช้อีก ทำแค่ไฟล์

### สกิล (`BP/scripts/skill_spear.js`, `mb:skill` 10/11/12, ปุ่มจาก `mb_input.ac.json` → tag `mbc_spear1..3`)
ท่าสกิล (2 ต.ค.) = `Skill-Spear-1/2` ท่าต้นแบบที่ Claude ทำ (ผู้ใช้: "ทำยากไป ทำต้นแบบมาให้หน่อย") / `Skill-Spear-3` ท่าของผู้ใช้เอง
ความยาว 2.1 / 2.0 / 4.3 (โซ่ `v.mb_len` state skill อัปเดตด้วย `bds.patch_ac` จากความยาวคลิปจริง) — แก้ท่าแล้วจังหวะเปลี่ยน ต้องแก้ `CFG` ตาม

| | ปุ่ม | คลิป | จังหวะ | ขอบเขต | ดาเมจ | CD |
|---|---|---|---|---|---|---|
| spear1 คลื่นอเวจี | Sneak+Click | Skill-Spear-1 2.1 (ฟันกวาดขวา→ซ้าย) | ง้าง 0.55-0.8 / เสียง + คลื่น 1.0 (หอกผ่านตรงหน้า) / ฝุ่นชุด 2 1.4 | หน้า 22 (1 ต.ค. เดิม 12) กว้าง 9 สูง 10 (3 เลน หันหน้าไปข้างหน้า) | 20 ครั้งเดียว | 3 |
| spear2 ตาข่ายเงาดาบ | Sneak+Hold | Skill-Spear-2 3.0 (ท่าผู้ใช้: ตัวหาย 0.03-3.0 / ต้นแบบเดิม 2.0 อยู่ใน _backup) | ตาข่าย 0.3 / ฟัน 0.3,0.8,1.3,1.8,2.3 (2.3 หลังท่าจบ) | รัศมี 5 สูง 5 | 10 × 5 | 10 |
| spear3 อัลติ อสนีอเวจี | Sneak+Jump | Skill-Spear-3 4.3 (ผู้ใช้: ชูหอก 0.6-1.6 / แทงค้าง 2.0-4.0) | ประกาย 0.2,0.4 / **สายฟ้าผ่าลงตัว 0.6,0.8,1.0,1.2,1.4** + ดาเมจรอบตัว 0.6,1.1 / ลำสายฟ้า 2.0 + ซ้ำ 2.45,2.9,3.35 (เลนเปิดถึง 4.0) | รอบตัว r4 สูง 4 / หน้า ≤30 (ชนบล็อกหยุด) กว้าง 6 สูง 10 | รอบตัว 15 × 2 + slowness II 2 วิ / ลำ 100 ครั้งเดียวต่อตัว | 30 |

- `shadow:bolt_strike` (ใหม่ 2 ต.ค., `RP/particles/bolt_strike.particle.json`): ลำแสงแนวตั้งผ่าจากสูง 16 ลงถึงเท้า ~0.12 วิ
  ลาย `bolt_strike_texture.png` = bolt_beam หมุน 90° (แถบตั้ง) + `lookat_y` (ตั้งตรงหันหากล้องเสมอ)
  ⚠ รุ่นแรกใช้ `direction_x` + วิ่งลงตรง ๆ -> ผู้ใช้เห็นเป็น "ก้อน" (direction_x ให้แกน y เล็งขึ้นฟ้า — ทิศตั้งตรงเลยเสื่อม + กว้างไป)
  + เคยใส่ bolt_flash/rings/arcs ตรงตัวทุกครั้งที่ผ่า = ก้อนแสงกลม ๆ คลุมตัว — ถอดออกแล้ว / ลำซ้ำ 2.45-3.35 ใช้ bolt_beam อย่างเดียว
  particle bolt_* ตัวอื่นวิ่งแนวราบเท่านั้น (ส่ง dir ขึ้นฟ้า = อยู่ตรงตัว) / เสียงผ่า = vanilla `ambient.weather.lightning.impact`
- (2 ต.ค. ดึก) ผู้ใช้: ลำผ่าลงหนาขึ้น (กว้าง 0.9+r·0.35) / ลำแสง 2-4 ใหญ่ขึ้น / ไกลขึ้น 20 บล็อก หรือชนบล็อกหยุด ผ่านหญ้าได้
  - `tools\patch_bolt_reach.py`: bolt_beam/core/arcs/rings รับ `variable.len` (ระยะจริง, ไม่ส่ง = 10) + `variable.thick` (beam/core)
    ความเร็วหน้าลำ + spawn_rate/max_particles คูณ len/10 -> ถึงปลายใน 0.45 วิเท่าเดิม
  - `shadow:bolt_lance_glow` (ใหม่): ก้อนแสง rotate_xyz เรียงตามแนวลำ 1.9 วิ = แกนลำหนาที่มองจากหลังตัวก็เห็น (bolt_beam เป็นแผ่นตั้ง direction_x มองจากหลังเห็นบาง)
  - `reachUntilBlock()` ใน util.js: เดินทีละ 0.25 ตามแนวลำ เช็กระดับเท้า+1 / +2 ด้วย `passable` (หญ้า/ดอกไม้/ไม่ตัน ทะลุ) — ลำ + เลนดาเมจยาวเท่าที่ไปได้จริง สูงสุด 30
- ⚠ **size ของ billboard = ครึ่งความกว้าง** (ยืนยันจาก Wintersky ใน Blockbench app.asar: particle = PlaneGeometry(2,2) × size)
  **โหมดหัน** (โค้ด Wintersky): `direction_x` = แผ่นตั้งเรียงตามทิศที่วิ่ง (ไม่หันหากล้อง — มองจากหลังเห็นเป็นเส้นบาง) /
  `direction_z` = หน้าแผ่นหันไปทางที่วิ่ง (มองจากหลัง/หน้าเห็นเต็ม) / `lookat_y` = ตั้งตรงหันหากล้อง / มี `lookat_direction` ด้วย (ยังไม่ได้ใช้)
- (2 ต.ค. ตี 4) ผู้ใช้ส่งคลิปตัวอย่าง `C:\Users\Admin\Downloads\ท่าตอนตี.mp4` (แอดออนคนอื่น จอแนวตั้งหมุน 90°; แตกเฟรมด้วย PyAV `import av`)
  - อัลติ: `thick` 2.5 / ควันรอบลำ bolt_core จำนวนครึ่ง + ไม่คูณ thick / bolt_lance_glow จำนวนครึ่ง (ก้อนใหญ่ขึ้นยังต่อกันเป็นลำ)
  - สกิล 1: "คลื่นไม่อยู่ตรงกลาง เห็นแค่ 2" = 5 เลน direction_x มองจากหลังเห็นแค่แผ่นริม -> void_wave (ตอนนี้ lookat_y ดูข้างล่าง) size [2.2, 5]
    (4.4 × 10 บล็อก ล่างติดพื้น) 3 เลน lane 1..3 ห่าง 2.6 (lane_id = lane − 2) / ดาเมจกว้าง 9 / lead 0.5
  - **ตีไม้ 3 หอก = แทงพุ่ง** (`combo.js` COMBO["mb:dark_spear"], ตัวเลขชุดบนจากตาราง — apply_combo แก้ทั้งบล็อกขวานและหอกแล้ว):
    0.85 เส้นยาว `mb:spear_thrust_lines` 12 เส้น (ลาย bolt_beam, ยาว 3 กว้าง 0.5 = size [1.5, 0.25], direction_x)
    ล้อมรอบแกนแทง: ระยะหน้า 0.6-1.8 / ข้างซ้ายหรือขวา 0.3-0.85 / สูงต่ำ ±0.45 รอบความสูง 1.33 แล้วพุ่งไปข้างหน้า
    (เส้นอยู่ด้านข้างแกนเท่านั้น — แผ่น direction_x ที่อยู่บน/ใต้แกนตรง ๆ กล้องข้างหลังจะเห็นเป็นสันบาง)
    / 0.9 ดาเมจ 10 กล่องหน้าตัว ยาว 3 กว้างข้างละ 1
    (รุ่นแรก 2 ต.ค. ตี 4 เป็นวงแหวนลม direction_z ตามคลิปตัวอย่างวิ 3.8 — ผู้ใช้สั่งเปลี่ยนเป็นเส้น ไฟล์วงแหวนลบแล้ว)
  - ⚠ void_wave direction_z รุ่นนั้น **หายในเกม** (ผู้ใช้แจ้ง) — สงสัย num_particles เป็น molang "variable.count" (อาจคำนวณก่อน
    creation_expression = 0) และ/หรือหน้าหลังของแผ่นไม่ถูกวาด -> ตอนนี้ num_particles 1 คงที่ + `lookat_y` (ตั้งตรงหันหากล้อง แบบ bolt_strike ที่เห็นในเกมแล้ว)
    `lookat_direction` ไม่มีในเอกสาร billboard รุ่นเสถียร (bedrock.dev 1.26.50) — ยังไม่ใช้
- สกิล 1: เสียงย้ายมา 1.0 พร้อมคลื่น (ผู้ใช้: "เล่นตอนวิที่ 1")
- สกิล 2: ผู้ใช้ทำท่าเองใน Blockbench (Save All ลงแพ็ก 2 ต.ค. 03:43): ยาว 3.0 ตัวหาย PRoot scale 0 ตั้งแต่ 0.03-3.0 -> CFG.s2.animLen 3.0 + ac 3
  rig ตอนนั้นเปิดค้างยังไม่เซฟ (●) — ไม่ได้แตะ rig
- **ทำท่าต้นแบบ**: `tools\spear_skill_proto.py` (IK: กำหนดทิศหอก/จุดมือ/เท้า/ทิศมองทีละคีย์ → Nelder–Mead หามุมแขน/ขา/หัว
  ช่วงมุมจำกัด y ±95 กันมุม Euler พันรอบ + ยึดคีย์ก่อนหน้า) / `--write` = เขียนแพ็ก (แทนแค่คลิปนั้นในไฟล์สกิลรวม) + rig (ตรวจไป-กลับ bb_anim)
  ⚠ เขียน rig ตอน Blockbench เปิดอยู่ → ผู้ใช้ต้องปิดแท็บ spear-model (ไม่เซฟ) แล้วเปิดใหม่ ไม่งั้นเซฟ/Save All ทับของใหม่
- **ดูท่าเป็นรูป**: `tools\pose_preview.py <คลิป> [เวลา..] [--rig]` (หน้า/ข้าง/บน) / `render_strip()` มุมเฉียงทีละ 0.05 วิ
  ตรวจแล้วตรงกับท่าผู้ใช้ใน Blockbench (แกน: x กลับ, rotation (-x,-y,z) ZYX, หน้า = -Z)
- Blockbench ของผู้ใช้ Save All ลงไฟล์สกิลรวมเองได้ (1 ต.ค. 00:41 เขียนทั้งไฟล์ใหม่ — คลิปอาวุธอื่นยังครบ)

- บัพตอนถือ (มือหลัก): resistance / speed / jump_boost ระดับ 1 เติมทุก 10 tick, เลิกถือ = ถอดเฉพาะของเรา
- เสียง: `mb.ds.wave` (New_Project.ogg) / `mb.ds.slash` (aw.ogg) / `mb.ds.ult` (aw.ogg — โจทย์อันติให้ลิงก์เสียง impact แต่ไม่มีไฟล์)
- particle: `shadow:void_*` / `shadow:lattice_*` / `shadow:bolt_*` จาก zip ในโจทย์ (อ่าน `variable.dir_x/y/z`, void_wave รับ `lane` 1-5)
- spear1: ดาเมจวิ่งตามฟิสิกส์ void_wave จริง (`waveFront`: startAt 0.9 / speed 27.1 / drag 0.5 / อายุ 1.0 + ขอบหน้า lead 3)
  → แก้ความเร็ว/drag/max_lifetime ใน `void_wave.particle.json` ต้องแก้ `CFG.s1` ให้ตรงกัน (ระยะ = 0.9 + 54.2·(1−e^(−0.5·อายุ)))

## rig ขวาน (ผู้ใช้สั่ง 2 ต.ค. "ทำ bbmodel ของขวานให้หน่อย จะแก้อนิเมชั่นนิดหน่อย")
- `axe-model.bbmodel` (โฟลเดอร์นี้) สร้างโดย `tools\build_axe_rig.py` (ไม่ทับถ้ามีแล้ว / `--force`) — แบบเดียวกับ rig หอก:
  last-model (backup start) ถอดคาตานะ / หัวใต้ PBody2 / atlas ซ้ายตัวคน ขวาลายขวาน (2048x1024, uv 256x128) /
  ขวาน = group **`mb_hand_r`** ใต้ PRightArm2 (pivot [-5.4,14,0] rot [90,0,0] + เมชจาก mb_player_axe.geo.json = ในเกมเป๊ะ)
- ฝังคลิปขวาน 29 ท่า (Axe-Move 20 / Axe-Attack 6 / Skill-Axe-1..3) พร้อม `path` ไฟล์ในแพ็ก -> ผู้ใช้ Save All Animations ลงแพ็กได้เอง
  (ตรวจไป-กลับด้วย bb_anim ตรงทุกท่า / `spear_skill_proto.bb_animation` รองรับค่าคงที่ / pre-post / catmullrom / scale ตัวเลขเดียวแล้ว)
- ⚠ **ชื่อ bone ขวานในคลิป**: 24 ก.ย. (แพ็ก "Epicfight - can use") เมชขวานเปลี่ยนชื่อ axe-main -> `mb_hand_r` + ท่าตีเปลี่ยนตาม
  ท่าเดินมี mb_hand_r แล้ว (บางท่ายังมี axe-main ค้าง = ไม่มีผลในเกม — rig เก็บไว้เป็น animator ไม่มีกลุ่ม)
  **ท่าสกิลขวาน 3 ท่ามีแต่ axe-main = ในเกมขวานไม่ขยับตามท่าสกิล** -> ใน rig ย้ายคีย์ไป mb_hand_r แล้ว (แพ็กเปลี่ยนเมื่อผู้ใช้เซฟคลิปสกิลจาก Blockbench)
  axe-main ยังมีใน mb_axe_loc.geo.json (locator mb_axe_head) — แต่ไม่มีอนิเมชั่น/particle ไหนอ้าง mb_axe_head (เช็ก 2 ต.ค.) เลิกใช้ axe-main ได้
- ตรวจภาพท่า rig ขวาน: scratch `axe_preview.py` (pose_preview + เมชขวานเป็นเส้นโครง)
- **ดึงท่าจาก rig ลงแพ็ก**: `python tools\rig_sync.py axe-model.bbmodel [--write]` (ใช้ path ที่ฝังในแต่ละท่า / แทนเฉพาะคลิปที่ต่าง /
  ต่างแค่ปัดเศษ < 0.002 ไม่นับ / ไม่ยอมเขียนถ้า Blockbench มีโปรเจกต์ค้างยังไม่เซฟ) — rig หอกยังใช้ spear_sync.py
- ⚠ **step ของ Blockbench = ค้างค่าคีย์นั้นไว้จนคีย์ถัดไป แล้วกระโดด** (คีย์ถัดไปได้ {pre: ค่าคีย์ step, post: ค่าตัวเอง})
  bb_anim.py รุ่นก่อน 2 ต.ค. อ่านกลับด้าน (กระโดดที่ตัวคีย์ step) -> แก้แล้ว ตรวจกับไฟล์ที่ Blockbench export จริง: ขวาน 26/26 หอก 29/29
  build_axe_rig รุ่นแรกเขียนจุดกระโดดเป็น step -> 5 จุดเพี้ยน (ตี 1 / เก็บ 2 / ตี 3 / สกิล 1 / สกิล 2) และผู้ใช้ Save All ท่าตีลงแพ็กไปแล้ว
  -> แก้ใน rig (คีย์ 2 data points) + rig_sync ลงแพ็กแล้ว (2 ต.ค. 16:37) / ตัวเขียน bb_animation ไม่ใช้ step แล้ว
- (2 ต.ค.) ผู้ใช้แก้ท่าใน rig: Run-Start / Run-End / ตีเก็บท่า 1 / เก็บท่า 2 / ตี 3 (หัว) -> ลงแพ็กครบ / สกิลขวาน 3 ท่าลงแพ็กเป็น mb_hand_r แล้ว
  (ขวานขยับตามท่าสกิลในเกมแล้ว ไม่มี axe-main ในคลิปสกิล)

## อัลติหอก: วงแหวน + เส้นพลัง (ผู้ใช้สั่ง 2 ต.ค. เย็น)
- เอกสารทางการ (learn.microsoft.com billboard) มี `emitter_transform_xy/xz/yz` + `direction: {mode: custom_direction}` /
  ผู้ใช้ใช้ `lookat_direction` เองใน mb_spear_thrust_lines(S3) แล้ว = เกมผู้ใช้รองรับโหมดรุ่นใหม่
- `mb:spear_s3_sky_ring` (ใหม่): ตอนชาร์จ 0.6 วงแนวนอน 3 วง สูง 16/13.5/11 กว้าง 15/12.5/10 (CFG.s3.skyRings) อยู่ 1.0 วิ หมุนสลับทาง
  `direction_z` + custom_direction (0, -flip, 0.02) = หน้าวงหันลงหาผู้เล่น (เอียง 0.02 กันทิศตั้งตรงเป๊ะ)
- `mb:spear_s3_burst_ring` (ใหม่): ตอนยิงลำ (2.0 + pulseAt) วงแนวตั้ง 3 วงตามลำ ห่าง 1.5/3/4.5 กว้าง 7/5.5/4 (CFG.s3.burstRings)
  `direction_z` + custom_direction = ทิศลำ / ไม่วางวงเลยระยะที่ลำชนกำแพง
- วงแหวนทั้งสองแบบปล่อยเป็นคู่ flip ±1 (หันหน้าสลับ) กันกรณีเกมไม่วาดด้านหลังแผ่น (void_wave direction_z เคยหาย — ยังไม่รู้สาเหตุแน่)
- `mb:spear_thrust_lines-s3` (ไฟล์ผู้ใช้ mb_spear_thrust_linesS3.particle.json, 100 เส้น size [3, 0.03] lookat_direction):
  Claude ปรับแค่ตำแหน่ง = กระจายรอบแกนลำเป็นวงกลม รัศมี 1-3.5 ยาวตามลำ 0.3-7.3 (ไม่เกินระยะลำ variable.len) / ยิงพร้อมวงแนวตั้ง
  ⚠ ไฟล์ผู้ใช้เดิมมี `- 2` ท้ายแกน x ของ offset (เลื่อนตามแกนโลก ไม่ตามทิศหัน) — S3 เอาออก / mb_spear_thrust_lines (ตีไม้ 3)
    เปลี่ยนเป็นเลื่อนไปข้างหน้า 2 ตามทิศหัน (fx/fz * 2.0) ตามที่ผู้ใช้สั่ง -> เส้นอยู่ 2.05-3.25 บล็อกหน้าตัว (หอกแทงสุด ~0.9-4.1, สูง 1.33)

## เสียงหอก (ผู้ใช้ส่ง 2 ต.ค. เย็น: Downloads\ดาบม่วง (2)\ดาบม่วง\เสร็จ\ -> คัดลอกไว้ที่ `Sound\หอก\`)
- **(2 ต.ค. ค่ำ) ผู้ใช้ทำเสียงใหม่ใน CapCut** (`AppData\Local\CapCut\Videos\`, คัดลอกไว้ `Sound\หอก\s3_full.mp3` / `thrust3.mp3`):
  - "สกิล 3 .MP3" 4.28 วิ = ทำตามเวลาท่าสกิล 3 ทั้งท่า (ชาร์จ 0.2-1.9 / ระเบิด 2.0) "อันนี้เล่นได้เลย" -> fx_skill_12 เล่นวิ **0.0**
    เสียงฟ้าผ่า vanilla ตอนสายฟ้าผ่าลงตัว (0.6-1.4) เอาออกแล้ว ไม่ให้ซ้อนกับไฟล์ผู้ใช้
  - "ตอนตีครั้งที่ 3 .MP3" แทน leaf_slash1 -> ไม้ 3 เล่นวิ **0.70** (ไฟล์ใหม่ดังช้ากว่า ~0.03 วิ ให้จุดดังตรงตอนพุ่งเท่าเดิม)
  - id เดิม (mb.s.ds_s3 / mb.s.ds_leaf) ไฟล์ใหม่ `sounds/mb/ds_s3_full.wav` / `ds_thrust3.wav` / ไฟล์เก่า dark_spear_s3.ogg, ds_leaf_slash1.ogg ลบจากแพ็ก
    `mb.ds.ult` ลบแล้ว (ไม่มีใครเรียก)
  - ⚠ **เป็น .wav** (16-bit ตามต้นทาง): เครื่องนี้ไม่มี ffmpeg/libvorbis และตัวเข้ารหัส vorbis ของ PyAV เพี้ยน (SNR ~8dB)
    build_fx.py แปลง mp3 -> wav ด้วย PyAV เอง (`to_wav`) / ชื่อเดียวกันห้ามมีทั้ง .ogg และ .wav (build_fx ลบอันเก่าให้ + ตรวจ)
    Bedrock อ่าน .wav ได้ (แพ็ก Equippable Wings ในเครื่องก็ใช้ .wav) — ยังไม่ได้ยืนยันในเกมของแพ็กนี้
- ตีธรรมดา (เลเยอร์ mb_fx): evo1 = ไม้ 1 เล่นวิ 0.2 / evo2 = ไม้ 2 วิ 0.3 / ไม้ 3 = thrust3 วิ 0.70 (เดิม leaf_slash1 วิ 0.72, ตอนหอกพุ่ง)
  เวลา = ให้จุดดังของไฟล์ (evo1 ~0.14 / evo2 ~0.12 / leaf ~0.08 วิหลังเริ่ม) ตรงจังหวะฟาดที่วัดจากความเร็วปลายหอกในคลิป
  - ตาราง: `tools\build_fx.py` (SOUNDS ds_* / ATTACK 'spear' / WEAPON 'spear' + คาตานะ = `(v.mb_hold_sword && !v.mb_hold_spear)`)
  - ⚠ **mb_fx.ac.json ตอนนี้เป็นของ build_player.py** (กติกาใหม่ v.mb_in_attack / v.mb_in_skill) — build_fx.py ไม่เขียนทับแล้ว
    (2 ต.ค. เคยเขียนทับครั้งหนึ่ง คืนจาก `_backup\spear-sounds_*` ทันที) / state หอก = `tools\patch_fx_spear.py` (รันซ้ำได้)
  - player.entity.json ไม่มีเครื่องหมาย >>> mb_fx แล้ว -> build_fx เติมแค่บรรทัด alias/เสียงที่ขาด (ensure_map_lines)
- สกิล 3 ปล่อยลำ: ผู้ใช้เทสแล้ว "เสียงสกิลสามไม่เห็นมีเสียงเลย" (ตอนนั้นเล่นจากสคริปต์ `mb.ds.ult`)
  -> ย้ายไปเลเยอร์ mb_fx เหมือนเสียงตี: state `fx_skill_12` (`v.mb_in_skill && v.mb_skill_cur == 12`) เล่น `mb_ds_s3`
  (ตอนนี้ = ไฟล์ใหม่ทั้งท่า วิ 0.0 ดูข้อบนสุด / เดิม s3.ogg วิ 2.0) / สคริปต์ไม่เล่นเสียงสกิล 3 เลย / ลำซ้ำไม่มีเสียงฟ้าผ่า
  ไฟล์เก่า dark_spear_ult.ogg (aw.ogg) ลบแล้ว
- ผู้ใช้: "ตอนตี เอาเสียงอื่นออก เอาแค่เสียงที่ส่ง" -> เลือก "ปิดแค่เสียงเหวี่ยงลม":
  `game.player.attack.nodamage` ใน sound_definitions = sounds/mb/hand volume 0.0 (ไม่มีตัวเข้ารหัส ogg บนเครื่อง เลยใช้ไฟล์เดิม + เสียง 0)
  ⚠ ปิดเสียงเหวี่ยงลมของผู้เล่นทุกอาวุธ / เสียงโดนตัว (attack.strong / weak / crit) ยังอยู่
- เส้นตีไม้ 3 (mb_spear_thrust_lines): ระยะหน้า 0.9-4.1 = มือถึงปลายหอก (ผู้ใช้สั่ง "คลุมตั้งแต่มือถึงปลายหอก") / จำนวน 40 ของผู้ใช้

## 7 ต.ค. — รวมเข้าตู้ + บัพไม่โชว์ฟองยา + แอดออนไม่มีอนิเมชั่น
ผู้ใช้: "ได้ละปรับอนิเมชั่นไรหมดละ ต่อไป เอาเข้าตู้เสื้อผ้าเลย แล้วก็ปรับที่เป็น effect particle ที่ให้บัพยา แล้วก็ทำแอดออนที่เป็นแบบไม่มีอนิเมชั่น
ให้หน่อย โมเดลก็ใช้ default มายคราฟเลย มีแค่สกิลพลังแค่นั้น ทำในนี้นะ (Epic Fight 4\Epic Fight - No Animation) ไม่ต้องเชื่อมกับตู้เสื้อผ้านะ
เพราะสามารถให้ตู้เสื้อผ้าธรรมดาได้ที่เป็น clothes"
- ก่อนรวม: ท่าที่ผู้ใช้ทำเสร็จยาวไม่ตรงตัวคุม -> sync: สกิล 13 = 2.35 / 15 = 5.83 (โซ่ ac + CFG.animLen) / ตีไม้ 1 คาตานะ Yume 0.2 -> 0.4 (`--sync-timing`)
  จังหวะดาเมจ/เสียงสกิล (at / slashAt) คงเดิม (ตั้งตามจุดดังของไฟล์เสียง) — ท่าผู้ใช้ฟันสกิล 1 ราววิ 1.2 แต่ 5 แฉกออก 1.4 (แจ้งแล้ว)
- **บัพยา**: อัลติคาตานะ Yume (speed/jump/strength) `showParticles: false` — บัพอื่นของเราปิดอยู่แล้ว / slowness ที่หอกใส่ศัตรูยังโชว์ (ให้เห็นว่าโดน)
- **รวมเข้าตู้**: merge_into_wardrobe --write (copy 59 / merge 7 ไม่ชน) -> W 1.0.24 + `.mcaddon` ด้วย wardrobe_core.export_mcaddon / บันทึกฝั่ง W = CLAUDE.md §23
- **แอดออนไม่มีอนิเมชั่น** `tools\build_noanim.py [--write]` -> `E:\Project moon\Epic Fight\Epic Fight 4\Epic Fight - No Animation` (+ .mcaddon ในโฟลเดอร์นั้น)
  - ใช้คู่ Clothes ได้: Clothes ทับทั้ง BP player.json + RP player.entity.json -> แพ็กนี้ **ไม่มีสองไฟล์นั้น** (ตรวจใน validate) / ไม่ใช้ q.variant
    (Clothes ใช้ variant เป็นเลขชุด — ท่าอาวุธตอนสกิล w1..w3 ใน attachable เดิมถอดออก) / ไม่ตั้ง entity property mb:skill
  - ปุ่ม: input.js สคริปต์ล้วน — ย่อ+ตี = `world.afterEvents.playerSwingStart` swingSource Attack (ตีลมได้ — มีใน @minecraft/server 2.7.0) /
    ย่อ+คลิกขวาค้าง = itemStartUse / ย่อ+กระโดด = isSneaking+isJumping
  - เสียงสกิลที่แพ็ก Epic Fight เล่นผ่าน mb_fx -> skill_sounds.js (ตาราง SKILL ของ build_fx.py แปลงอัตโนมัติ) เล่นตอน setSkillPose(n) ใน core.js
  - อาวุธ: ขวาน/มีดคู่/Onimaru = attachable เดิมของผู้ใช้ / Dark Spear, Yume Katana, Yume Shirokane = ใหม่ (`na_*.geo.json`):
    เมช Epic Fight -> โครงคาตานะของแพ็กนี้ (katana-main / -1) ด้วยการย้ายเดียวกับคาตานะ (ICP+ย่อ ใบ 0.982 ฝัก 0.970 คลาด 0.00001)
    -> ใช้ท่าถือคาตานะของผู้ใช้ได้ (มุมมอง 1/3) / Yume มีฝักที่เอว + สะพาย mb_ykatana_back ของผู้ใช้ / หอก+เคียว สะพาย = ไฟล์ผู้ใช้ ผูก body
  - ไม่ใส่: ท่าทั้งหมด / combo.js (อิงจังหวะท่าตี Epic Fight) / เสียงตีธรรมดา / ปิดเสียงเหวี่ยงลม / เคียวไม่มีสกิล (เป็นอาวุธเฉย ๆ)
  - manifest + pack_icon เดิม (1.0.213 — ผู้ใช้ขึ้นเอง) / ของเดิมทั้งโฟลเดอร์สำรอง `_backup\noanim_20261006-233828` / รันซ้ำไม่เปลี่ยนไฟล์
  - ยังไม่ได้เทสในเกม: ท่าถือหอก/เคียวในมุมมองที่ 1 ใช้ท่าคาตานะ (ยาวกว่าคาตานะ อาจต้องจูน) / สกิลเล่นได้แต่ตัวไม่ขยับ (ไม่มีท่า)

## 7 ต.ค. รอบ 2 — จุดเชื่อมสะพายหลังตัวเล็ก / เสียงเบา / particle น้อยลง / คาตานะ Yume สองหน้า / No Animation ท่าตีเคียว + สกิลทันที
- **binding ของ attachable เป็น Molang -> ตัวพิมพ์เล็กหมด** ('PBody1' หา bone "PBody1" ไม่เจอ = ของไม่ติดตัว) -> `tools\fix_back_bindings.py [แพ็ก]`
  เพิ่ม bone `mb_back_body1` (ลูก PBody1 pivot [0,12,0]) / `mb_back_body2` (ลูก PBody2 pivot [0,18,0]) ใน EpicFight_body (ไม่หมุน = ตำแหน่งเท่าผูกตรง)
  คาตานะ Onimaru / Yume / มีดคู่ -> mb_back_body1 / ขวาน -> mb_back_body2 / หอก เคียว ผูก 'offhand-back' อยู่แล้ว / mb_player_body_spear สร้างใหม่จาก EpicFight_body
  build_attach_geo.py: BIND_MAP 'body' -> 'mb_back_body2' + BODY_OF (dagger body1 / axe body2) — **ห้ามตั้ง binding ตัวใหญ่อีก**
- เคียวสะพายสูงขึ้น 10: `tools\raise_spear_back.py 10 scythe` (สคริปต์ทำได้ทั้ง spear/scythe แล้ว)
- **เสียงขวาน/มีดคู่เบาลงครึ่ง**: build_fx SOUNDS 0.5 ทุกตัว + sound_definitions mb.axe1-3 / mb.dagger1-3 ครึ่งนึง / สกิล 3 คาตานะใช้ slish2 ดังเท่าเดิม -> id ใหม่ `kat_slish2`
- **particle สกิล 1 คาตานะ Yume น้อยลง** (build_yume PARTICLE_PATCH + PATCH_7OCT): spikes 90/430 -> 35/170 (max 230 -> 90) / shards 300 -> 110 / haze 130 -> 45 / moons 95 -> 45
- **คาตานะ Yume มองทะลุ**: UV ถูกอยู่แล้ว — เมชต้นฉบับ (nolin_kdz) หันหน้าไม่เท่ากัน เกม cull ทิ้ง -> `yume_models.double_sided()` (ทุก poly มีหน้ากลับ)
  ใช้ใน katana_meshes() + mb_ykatana_back ของผู้ใช้ (แก้แบบ JSON คงตำแหน่ง/UV/pivot/binding) / ไอคอนใหม่ make_katana_icon (ดาบในฝัก เอียง 45° ขอบฟ้า)
- รวมเข้าตู้ (W 1.0.27 — รัน merge 2 รอบ รอบสองสร้าง mb_player_body_spear) + .mcaddon / แพ็กทำงาน .mcaddon 1.0.39
- **No Animation** (build_noanim.py):
  - ท่าตีเคียว 3 ไม้ = ท่าต้นฉบับ `Addon general\Yume Shirokane\RP\animations\m_mamoji_attack.animation.json` -> `na_scythe_attack.animation.json`
    เล่นด้วย `player.playAnimation()` จาก `scythe_combo.js` (ไม่ต้องมี player.entity.json) — กติกาเดียวกับ controller ต้นฉบับ (ออกท่า 0.2083/0.25/0.5 / ห่าง 1.5 รีเซ็ต / กดล่วงหน้า 0.3)
    แยก _arms (rightArm/leftArm/body + override_previous_animation = ทับท่าตีของเกม) กับ _legs (root/waist/ขา บวกเพิ่ม) / ตัด head (0 หมด) / มุมมอง 1 หยุด
  - **สกิลเริ่มทันที**: LEAD_AT (สกิล -> นิพจน์ใน CFG เช่น s1.at) อ่านค่าจริงด้วย node -> core.js ตั้ง setNextLead ก่อน def.run -> stopwatch() แรกเริ่มที่ lead
    จังหวะถัดไปห่างเท่าเดิม / ท้ายสกิลค้างเท่าเดิม (spear3 ฯลฯ มี detach เช็ค stillCasting ต่อท้าย — ตัดท้ายไม่ได้) / ตาราง SKILL เสียงเลื่อนตาม
    เสียงยาวทั้งท่าที่เริ่มตอน 0 (ds_s3 / yk_s1-3) ตัดหัวเท่า lead ด้วย ffmpeg (bitexact = ไฟล์เดิมทุกรอบ) -> `sounds/mb/na/*_cut<ms>.ogg` id `mb.na.*`
  - สร้างใหม่แล้ว 1.0.214 (ผู้ใช้ขึ้นเวอร์ชันเอง) / สำรอง `_backup\noanim_20261007-115121`
- **rig จัดตำแหน่งสะพายหลัง** (ผู้ใช้: "อยากจะปรับแก้ตำแหน่งของโมเดลที่ใส่ offhand" -> จัดเองใน Blockbench ทุกอาวุธ แล้วเข้าตู้ด้วย)
  `tools\offhand_rig.py` -> `EpicFight - YKatana - Scythe\offhand-back.bbmodel` + `offhand-back.map.json` (uuid -> bone / ห้ามลบ)
  ตัวคน = EpicFight_body ในเกม (cube ล็อก) / อาวุธ 6 ชิ้น group "<อาวุธ> | <bone>" ใต้จุดเชื่อม / คาตานะ 2 เล่มรวมท่า katana-t-off-hand แล้ว
  เขียนกลับ `--apply` (ดู) / `--apply --write` (geo ในแพ็ก + สำรอง `_backup\offhand-rig_<เวลา>`) แล้ว merge_into_wardrobe --write
  รองรับลาก/หมุน group/เมช + เผลอลาก/หมุนตัวคน-จุดเชื่อม (พับเข้า bone อาวุธ) — ทดสอบจำลองแล้ว ตำแหน่งในเกม = ใน rig (คลาด < 1e-5)
  uv/หน้าเมชไม่เอาจาก rig / ห้ามเพิ่มลบ group-จุด / build_attach_geo.py รันใหม่ = มีดคู่/ขวานกลับที่เดิม (ต้อง --apply --write ซ้ำ)
  **กดทีเดียว**: `EpicFight - YKatana - Scythe\แปลงตำแหน่งสะพายหลัง.bat` = apply+write -> merge เข้าตู้ -> `tools\export_wardrobe.py` (.mcaddon ตู้
  ผ่าน wardrobe_core.export_mcaddon + ตรวจ JSON) -> pack_mcaddon.py / รอบแรก 7 ต.ค. 13:42: ขวาน (ขยับ+หมุน 17.5°) หอก (ลง 13)
  ดาบ 2 เล่ม + มีดคู่ ย้ายแค่ pivot (เมชที่เดิม) / ตู้ 1.0.30 (merge พา Axe-Move / Dagger-Move ที่ผู้ใช้แก้ 13:29 ไปด้วย)
  ท่ามือซ้ายคาตานะ (katana-t-off-hand) ถูกแก้หลังสร้าง rig -> --apply หยุด ให้สร้าง rig ใหม่ (--force)
  **(7 ต.ค. 14:26) Claude จัดให้** (ผู้ใช้: "ผมปรับไม่ค่อยถูกเลย งั้นทำให้หน่อย") — แก้ใน rig ด้วยสคริปต์ (หมุน/เลื่อนทั้งชุดแบบลาก group) แล้วรัน .bat
    rig ของผู้ใช้ก่อนแก้ `_backup\offhand-rig-user_20261007-142554` / เกณฑ์: ไม่มีจุดอยู่ในกล่องตัว/แขน/ขา/หัว, ไม่ต่ำกว่าเท้า, ชิดหลัง (ห่างผิว 0.25)
    คาตานะ 2 เล่ม: สะโพกซ้าย เอียงลง 15° (เดิม 27° ปลายฝักทะลุพื้น y -1.4) ข้ามแนวเอว y 10 ด้านในห่างขา x -4.25 (ไม่ทะลุแขน)
    มีดคู่: กากบาท ±30° กลางหลังล่าง (ศูนย์ y 14.5) ด้ามชี้ขึ้นซ้าย/ขวา (เดิมนอนกว้าง ±14.5 ทะลุแขน)
    ขวาน: เอียง 40° ปลายด้าม (-15, 5.5) หัวขวานหลังไหล่ขวา (เดิม 50° ด้ามลงถึงเท้า / ผู้ใช้ลอง 33°)
    หอก: เอียง 40° ด้ามล่างขวา (13.5, 5) ใบบนซ้าย ไม่ทะลุหัว/ลำตัว (เดิม 29° ทะลุหัว / ผู้ใช้ลดลง 13 ทะลุลำตัว)
    เคียว: เลื่อนขวา 3 ให้ด้ามพ้นหัว (มุม/ความสูงเดิมที่ผู้ใช้โอเคแล้ว) / ตู้ 1.0.31
    ตัวเรนเดอร์ตรวจภาพ (scratchpad rig_render.py / place.py) ไม่ได้อยู่ใน tools — ถ้าจะจัดซ้ำ เขียนใหม่ตามแนวนี้ได้
  **(7 ต.ค. 14:54) ผู้ใช้สั่งต่อ**: "เคียวไปทางซ้าย 2 / ดาบทั้งสองขึ้น 10 / ขวาน 5 / มีดคู่ทำกลับเป็นเหมือนเดิม ต้องขนานกันไม่ใช่ X"
    เคียว x -2 (ซ้ายของตัว) / คาตานะ 2 เล่ม y +10 (⚠ ซ้อนแขนซ้าย — แจ้งแล้ว) / ขวาน y +5 + ขวา 4.25 (ไม่งั้นด้ามทะลุหัว — แจ้งแล้ว)
    มีดคู่ = แบบเดิมขนาน (จาก rig ผู้ใช้) + ดันออกหลัง 0.33 ไม่ให้จมแขน / ตู้ 1.0.32 / แพ็ก 1.0.41
  **(7 ต.ค. 15:03) ผู้ใช้จัดใน rig เอง (เซฟ 15:01)** "ลองปรับจาก offhand back หน่อย อย่าลืมเอา pivot ในแต่ละอันมาด้วย" -> .bat ตามที่จัดเป๊ะ
    pivot ทุก group = origin ใน rig (คาตานะ: + ท่า katana-t-off-hand) ตรวจแล้วตรง 0 / ดาบลง 9 / ขวาน (-7,-7) / หอก (+8,-3) / เคียว (-2,-13) / ตู้ 1.0.33
    ⚠ หอก + เคียว ด้ามผ่านในหัว (แจ้งผู้ใช้แล้ว ยังไม่แก้) / Onimaru เฉียดแขนซ้าย
  (15:09) ผู้ใช้เซฟ rig อีกรอบ "ลองใหม่หน่อย" = ย้าย pivot อย่างเดียว (ตัวโมเดลที่เดิม): คาตานะ 2 เล่ม y ~24 / มีดคู่ 25.6 / หอก (-2,-1)
    -> .bat / ตรวจ pivot ในเกม (รวมท่ามือซ้ายที่เลื่อนทั้งชุด) = rig ตรง 0 / ตู้ 1.0.34 / แพ็ก 1.0.42
  **(15:16) เจอสาเหตุที่ "ในเกมไม่ตรงกับ rig"** (ผู้ใช้: "ทำที่ผมทำใน offhand ใหม่อะนะ"):
    **binding ของ attachable ไม่ใช่ลูกในพิกัดโมเดล** — เกมวางรากของ bone ที่ผูกไว้ที่ pivot ของจุดเชื่อม แล้วลบ y 24
    (wiki.bedrock.dev/items/attachables: "the pivot point of whichever bone name is entered is set as the root position" + "-24 y offset")
    ตรวจกับแอดออนเคียวต้นฉบับ m_mamoji (ผูก rightarm pivot [-5,22,0] ไม่มีท่าขยับ): สูตรนี้ด้ามลงมือพอดี คลาด 0.4 / สูตรพิกัดโมเดลคลาด 5.5
    -> จุดเชื่อม offhand-back / mb_back_body1 (y 12) ของในเกมต่ำกว่าไฟล์ 12 / mb_back_body2 (y 18) ต่ำกว่า 6 / body ตัวเกม (y 24) = 0
    (ตรงกับที่ผู้ใช้ขอ "ดาบขึ้น 10 / ขวาน 5" / "เคียวสูงขึ้น 10" ก่อนหน้านี้) — ทุกงานก่อน 15:16 คำนวณแบบพิกัดโมเดล (ผิด 12/6)
    offhand_rig.bind_offset(): rig แสดงตำแหน่งจริงในเกม + เขียนกลับหักออก -> rig = ในเกม (ตรวจ 0.00000 ทุกชิ้น)
    build_noanim.rebind_body(): ย้ายชุดสะพายไปผูก body ตัวเกม เลื่อนลงเท่าที่แพ็กทำงานเลื่อน (ยังไม่ได้สร้าง No Animation ใหม่)
    รอบนี้ผู้ใช้สั่ง "ทำในนี้ก็ละกัน อย่าเพิ่งทำในตู้เสื้อผ้า" -> เขียนแพ็กทำงาน + pack 1.0.43 เท่านั้น (ตู้ยังเป็นตำแหน่ง 15:09)
    + `แปลงตำแหน่งสะพายหลัง (เฉพาะ Epic Fight).bat` (apply+write -> pack ไม่แตะตู้)
  **(15:26) ผู้ใช้: "เสร็จแล้ว ทำในตู้เสื้อผ้าได้เลย แล้วก็แก้บัคนิดหน่อย / No animation ไม่ต้องแก้แล้ว"** + แปะ content log:
    - particle `mb_spear_s3_burst_ring` / `mb_spear_s3_sky_ring`: billboard direction "mode": "custom_direction" (ไม่มีโหมดนี้) -> "custom"
      (แบบ mb_wave_fire_*) = วงแหวนอัลติหอกโหลดไม่ขึ้นมาตลอด / ไม่มีตัวสร้างใน tools (แก้ไฟล์ตรง สำรอง `_backup\particle-direction_*`)
    - "binding expression returned a bone name that doesn't exist" + pre_animation "is_item_name_any called without a specified entity" /
      "has_property does not have an actor" = ทั้งหมดจาก `minecraft:player.0.persona-…` = ตัวพรีวิวสกินใน UI (หน้าหยุดเกม) ไม่มีตัวผู้เล่นจริง
      ใช้เรขาคณิต persona (ไม่มี mb_back_body1/2 / offhand-back) — ในโลกเกมปกติ / บรรทัดแรก melee_spear เป็นของเกมเอง -> ไม่แก้ (แจ้งผู้ใช้)
    - .bat ตัวเต็ม: merge geo สะพายหลัง 6 + particle 2 เข้าตู้ -> ตู้ 1.0.35 / แพ็ก 1.0.44 (EpicFight_body ของตู้จุดเชื่อมเหมือนกัน = ตำแหน่งเท่ากัน)
    - No Animation ไม่แตะ (ผู้ใช้ว่าดีแล้ว) — ⚠ ถ้าสร้างใหม่: ได้ particle ที่แก้ + rebind_body (ชุดสะพายเลื่อนเท่าแพ็กทำงานในเกม = ตำแหน่งเปลี่ยนจากตอนนี้)

## 7 ต.ค. ค่ำ — DEMON Spell (mb:demon_spell) จากแอดออน Demon Spear
ผู้ใช้: "เอาแค่ demon_Spell พอนะ ไม่ต้องเอาอาวุธด้วยเพราะมันเป็นหอก ... ใส่ใน epicfight เลย ทั้งไม่มีอนิเมชั่นกับมีอนิเมชั่น"
- ต้นทาง `E:\Project moon\Addon general\Demon Spear` (อ่านอย่างเดียว) — ไม่เอา mb:demon_spear
- แพ็กทำงาน: `tools\add_demon_spell.py [--write]` (รันซ้ำได้) + `BP\scripts\demon_spell.js` (ดัดแปลงมือ) + import ใน main.js
  - API 2.7.0: afterEvents.itemUseOn ไม่มีแล้ว (ต้นฉบับ subscribe ตรง ๆ = สคริปต์ทั้งแพ็กพัง) -> itemUseOn ?? playerInteractWithBlock
  - particle id -> mb:demon_spell_charge / _beam / _burst (ลาย textures/particle/demon_spell_*.png) / เสียง mb.demon_spell (sounds/mb/)
  - attachable ต้นฉบับ: เรขาคณิตว่าง (ในมือมองไม่เห็น) + อ้างท่า animation.demon_spell.f1 ที่ไม่มี + ลายไม่มีไฟล์ -> ตัดท่า / ลายชี้ไอคอน
    (8 ต.ค.) + enchanted (entity_alphatest_glint / textures/misc/enchanted_item_glint) ที่ controller.render.item_default ต้องใช้ — log ฟ้อง friendly name (แก้ N, NA, ตู้ + ตัวสร้าง)
  - ui/_ui_defs.json + demon_spell_title_scale.json (title ใหญ่ 1.6 เท่า ทุก title — แบบต้นฉบับ)
  - ค่าเหมือนต้นฉบับ: คูลดาวน์ 3 นาที (คอมเมนต์ต้นฉบับว่า 30 วิ แต่ค่าจริง 3600 tick) / ร่าย 1 วิ / รัศมี 100 / DEBUG แชท = true
- No Animation: build_noanim ITEMS/ICONS/SCRIPTS_FROM_SRC/EXTRA_FROM_SRC + import / **FREEZE_NA_WEAPON_GEOS = True**
  (ผู้ใช้ว่าตำแหน่งใน No Animation ดีแล้ว -> na_dark_spear / na_yume_katana / na_yume_shirokane ใช้ไฟล์เดิม ไม่สร้างจากแพ็กทำงาน)
  รอบนี้ได้ particle วงแหวนหอกที่แก้บัคไปด้วย / NA 1.0.216 สำรอง `_backup\noanim_20261007-184035`
- (ต่อมา) "ใส่ในตู้เสื้อผ้าด้วยเลย" -> merge_into_wardrobe --write (copy 14 / merge 3) -> ตู้ 1.0.37 + .mcaddon
  ตัวรวมแก้ 2 จุด: main.js ต่อท้ายทั้งสองฝั่ง (.js base ว่าง) = ของตู้ก่อน + บรรทัดใหม่ของหอก /
  item_texture post_fix เติมทุกไอคอนที่ตู้ยังไม่มี (เดิมเฉพาะ dark_spear/yume_* -> demon_spell ตกหล่น เติมมือรอบนี้ สำรอง V2\_backup_spear_merge\item_texture_*)

## รวมหอกเข้าระบบตู้เสื้อผ้า (ผู้ใช้สั่ง 2 ต.ค. ค่ำ "ทำรวมในระบบตู้เสื้อผ้าให้หน่อย ... ห้ามแก้ในแอดออนตัวอย่าง")
- ปลายทาง = `E:\Auto Clothes\Auto Clothes - V2\EpicFight-Wardrobe` (W) — บันทึกฝั่งนั้นอยู่ใน CLAUDE.md ของ W §20
- `tools\merge_into_wardrobe.py` (ดูอย่างเดียว) / `--write` (รวมจริง + สำรอง W ไว้ที่ `V2\_backup_spear_merge\<เวลา>` + ขึ้นเวอร์ชัน W)
  รวม 3 ทาง: ฐาน = `V2\_spear_merge_base` (สแนปช็อตของแพ็กนี้ตอนรวมครั้งก่อน; ครั้งแรกใช้ `Epicfight - can use`) / W / แพ็กนี้
  ไฟล์ที่ W ไม่ได้แก้ -> เอาของแพ็กนี้ / ไฟล์ที่ชนกัน -> กติกาใน `resolve` + `post_fix` (เงื่อนไขดาบ, RC หอก, mb:skill 0-12, ลายหอก)
  `mb_player_body_spear.geo.json` ไม่คัดลอก -> สร้างใหม่จาก EpicFight_body ของ W (uv แขนของตู้)
- **แก้หอกที่แพ็กนี้ต่อไปเรื่อย ๆ ได้ แล้วรัน `python tools\merge_into_wardrobe.py --write` ทีเดียว** (รันซ้ำได้ ไม่ซ้ำซ้อน)
  แล้วแพ็ก W ด้วยโปรแกรมตู้ (ส่งออก .mcaddon) — ห้ามรัน build_player.py กับ W
- ในเกมใช้ W แพ็กเดียว ห้ามเปิดคู่กับแพ็กนี้ (ไอดีเดียวกันทั้งหมด)

## อาวุธ Yume Shirokane 2 ชิ้น (ผู้ใช้สั่ง 4 ต.ค.)
ผู้ใช้: "เป็นสองอาวุธ ของ Yume Shirokane มีแค่อนิเมชั่น ทำมาให้หน่อย / ใน zip มีสกิล กับอนิเมชั่น จัดมาให้หน่อย ทั้งสองอันเลย
จะทำอนิเมชั่น ทั้งสกิล กับอนิเมชั่น ทั้งหมดเลย / ใน zip มันเป็น katana อีกอัน ก็ใช้อนิเมชั่นอันเดียวกันได้ แต่คนละโมเดล ขนาดอันเดียวกันเลย"
+ "ทำเป็น bbmodel มาเลยนะทั้งสองอัน" / ตอบคำถาม: คาตานะใช้ท่าคาตานะเดิม (Onimaru) / สกิลใน docx ให้คาตานะอย่างเดียว / ลงแพ็กนี้ (รวมตู้ทีหลัง)
- ที่มา (อ่านอย่างเดียว): `E:\Project moon\Addon general\Yume Shirokane` (เคียว m_mamoji.bbmodel — แอดออน vanilla มีแค่ท่าตี 3 ไม้)
  + `yume + prompt\` (zip จาก Downloads แตกไว้: nolin_kdz - Converted.bbmodel / แบบพาทติเคิล.docx / เสียง + particle pack 3 สกิล)
- **คาตานะ Yume `mb:yume_katana`** = คาตานะเดิมทุกอย่าง (v.mb_hold_sword นับรวม — ท่าตี/ชัก-เก็บ/คอมโบ/เสียงฟัน) ต่างแค่โมเดล:
  `geometry.mb_player_ykatana` (โครงคาตานะ: bone = ใบ+ด้าม / bone2 = ฝัก) ย่อ x0.7185 ให้ยาวเท่าคาตานะเดิม (โคน 7.84 / ปลาย 50.82)
  ต้นทางเป็นดาบในฝัก ปลายชี้ลง ใบแบนระนาบ y-z -> หมุน (x,y,z)->(z,-y,x) / ฝัก: ปากฝักตรงปากฝักเดิม (ฝั่งมือซ้าย)
  มือซ้าย = `geometry.mb_ykatana_back` (ชื่อ bone เดียวกับ mb_katana_back -> ท่า katana-t-off-hand ใช้ได้) เมชย้ายแบบเดียวกับคาตานะเดิม
  (ICP + ย่อ: ชุดสะพายของผู้ใช้ย่อคาตานะไว้ 0.982 / ฝัก 0.970) / RC คาตานะเดิมไม่วาดตอนถือ (`!mb_hold_ykatana`) / ไอคอนวาดจากโมเดล (zip ไม่มี)
- **เคียว `mb:yume_shirokane`** = แบบหอก: ชุดท่าของตัวเอง ถืออาวุธตลอด (ไม่มีชุด 2) — `v.mb_hold_scythe`
  ทุกช่องคาตานะในตัวคุมท่า: คาตานะ x (1 − หอก − เคียว) / `_sp` x หอก / `_sc` x เคียว (54 ช่อง) / stand,swim -> *_drawn ถ้าหอกหรือเคียว
  ท่า 29 ท่า = สำเนาท่าหอก (*-Spear-* -> *-Scythe-*): `Scythe-Move` 20 / `Scythe-Attack` 6 / `Skill-Scythe-1..3` (= Skill-Spear-1) ในไฟล์สกิลรวม
  โมเดล `geometry.mb_player_scythe` (โครงคาตานะ bone3 -> bone / bone2 ว่าง): ตำแหน่งเทียบมือเท่าแอดออนต้นทาง แต่หมุน 180° รอบมือ
  (ต้นทางยืนเฉยใบอยู่หลังตัว — หมุนให้ใบชี้หน้าแบบปลายหอก เพราะท่าตั้งต้นเป็นท่าหอก) `SCYTHE_FLIP` ใน yume_models.py
  มือซ้าย = `geometry.mb_scythe_attach` (bone scythe-offhand binding 'offhand-back' pivot/rotation เดียวกับหอก ศูนย์กลางเมชตรงหอก)
  ⚠ ตำแหน่งสะพายหลังยังไม่เคยเห็นในเกม — ผู้ใช้แก้เองได้ (ลบบรรทัด "สร้างโดย" ออก builder จะไม่ทับ)
  ยังไม่มีสกิลจริง: mb:skill 16/17/18 เล่นแค่ท่า (skill_scythe.js CD 1 / animLen = ความยาวคลิป) ไว้ดูท่าในเกม / ไม่มีเสียงตี (ตัดออกจากเสียงคาตานะ)
  ตารางเวลาท่าตี: แถว "เคียว" ใน attack_timing.json (เริ่มจากค่าหอก) — apply_attack_timing WEAPONS เคียวมาก่อนหอก/คาตานะ
- **สกิลคาตานะ Yume** (`BP/scripts/skill_ykatana.js` CFG / mb:skill 13-15 / tag mbc_ykatana1..3 / ท่า Skill-YKatana-1..3 ตั้งต้น = สำเนาสกิลคาตานะยืดความยาว)

| | ปุ่ม | ท่า | จังหวะ | ขอบเขต | ดาเมจ | CD |
|---|---|---|---|---|---|---|
| ท่า 7 | Sneak+Click | 2.1 | 1.4 ฟัน 5 แฉก (yakkyo_* lane 1-5 แผ่ 28/วิ) | หน้า 15 กว้าง 15 สูง 5 | 25 | 5 |
| ท่า 14 | Sneak+Hold | 3.0 | 0.6 วงรอบตัว (tenman_* แผ่ 28/วิ) | รัศมี 20 สูง 6 | 40 | 20 |
| อัลติ | Sneak+Jump | 5.5 | 0 ออร่า / 0.6..5.1 ฟัน 10 ครั้งห่าง 0.5 (rakugetsu_slash slash 1-10) / 5.5 บัพ | รัศมี 30 สูง 10 | 10 x 10 | 75 |

  อัลติจบ: speed IV 6 วิ / jump boost V 10 วิ / strength I 20 วิ + nausea 5 วิ / ถือ: hunger II + mining fatigue I (ถอดเฉพาะของเราตอนเลิกถือ)
  ตีธรรมดา 20 (item damage) / เสียงสกิลเล่นวิ 0 ผ่าน mb_fx (`fx_skill_13..15`, build_fx yk_s1..3 ต้นทาง `Sound\yume\`) จังหวะปล่อยตั้งตามจุดดังของไฟล์
  particle ปรับจาก zip (PARTICLE_PATCH ใน build_yume.py): tenman_wave 15->20 (เร็ว 21->28) / embers 13->17.5 / rakugetsu haze/petals/orbit อยู่ 20 -> 5.5 วิ
- **rig Blockbench** (`tools\build_yume_rigs.py`, ไม่ทับถ้ามี / `--force scythe|ykatana`): `scythe-model.bbmodel` (ท่าเคียว 29) / `ykatana-model.bbmodel`
  (ท่าสกิล 3 — ท่าตี/เดินคาตานะ Yume = ของคาตานะเดิมใช้ร่วม) — แบบ spear-model: group bone3/bone/bone2 ชื่อเหมือนในเกม / atlas ตัวคน+อาวุธ 2048x1024 / หัวใต้ PBody2
  ท่าฝัง path ไว้ -> Save All Animations ลงแพ็กตรง / ดึงเอง `python tools\rig_sync.py scythe-model.bbmodel --write`
  **ทำท่าเสร็จแล้วรัน `python tools\build_yume.py`** (ความยาว state ตอนถือเคียว + โซ่ความยาวสกิล 13-18 ตามคลิปจริง) แล้วแก้ animLen/จังหวะใน CFG ของสคริปต์สกิล
- เครื่องมือ: `tools\build_yume.py` (ลงแพ็ก รันซ้ำได้ สำรอง `_backup\yume_<เวลา>`) / `tools\yume_models.py` (ตำแหน่งเมชทั้งหมด) /
  `tools\ac_chain.py` (แก้โซ่ความยาว "v.mb_hold_X ? L" / "v.mb_skill_cur == N ? L" ทีละเลข — build_dark_spear ใช้ด้วยแล้ว)
  build_dark_spear.py แก้ให้ทนของใหม่ (marker / ข้าม _sc / โซ่สกิลแก้แค่ 10-12) — spear_sync เรียก patch_ac ได้เหมือนเดิม
  (ค้าง: Skill-Spear-1 ยาว 2.0 แต่ ac ยัง 2.1 — spear_sync รอบหน้าแก้เอง)
  export_rig_geo.py รองรับ bbmodel รุ่น 4.x (group อยู่ใน outliner) / merge_into_wardrobe post_fix ยึดค่าจากแพ็กนี้ (RC/เงื่อนไขดาบ/ช่วง mb:skill/ไอคอน)
  + sound_definitions รวมทีละคีย์ — dry-run 4 ต.ค. ไม่ชน (ยังไม่ได้รวมเข้าตู้ ผู้ใช้เลือกทีหลัง)
- ตรวจแล้ว: JSON 438 / สคริปต์ syntax / molang / bone / rcheck / dupanim / fuzz ผ่าน / sim ฉากเดิม 22 ฉากเหมือนก่อนแก้ทุกบรรทัด
  Y1 (คาตานะ Yume) = M / Y3 (เคียว) = N6 / Y4 เคียวไม่เข้า state ชุด 2 / atkcheck เคียวติดรอยต่อ 360° ไม้ 3 แบบเดียวกับหอก (ท่าสำเนา)
  build_yume รันซ้ำไม่แก้อะไร / rig ไป-กลับตรงทุกท่า / ยังไม่ได้เทสในเกม

### อาวุธ Yume 5 ต.ค. (แพ็ก YKatana - Scythe)
ผู้ใช้: "ผมได้จัดตำแหน่งของดาบกับเคียวที่เพิ่มไปใหม่แล้ว แล้วก็ทำอนิเมชั่นเชื่อมต่อเลย ดาบมีอนิเมชั่นการเดินเหมือน onimaru_kunitsuna ...
แล้วก็สกิลของดาบ ส่วนเคียวมีแค่อนิเมชั่นทั้งหมด ... ykatana ซึ่งจะใช้อนิเมชั่นเดียวกันกับของ katana อันแรกเลย แค่ไม่มีชุดสอง"
- สิ่งที่ผู้ใช้ทำเอง (เช็กจากไฟล์): rig ทั้งสอง — ย้ายเมชอาวุธ / เคียว: ทำท่าใหม่ทั้ง 26 ท่า (Run/Walk-Start/End 0.2 -> 0.4, ตี 3 ไม้ + เก็บท่าใหม่หมด)
  + **เปลี่ยนชื่อคลิป** `Stand-Scythe-1` -> `Stand-Scythe` (ตัด -1 ทุกท่าที่ไม่ใช่ท่าตี) + **ลบท่า Skill-Scythe-1..3** จากไฟล์สกิลรวม
  คาตานะ Yume: คัดลอก `1-EpicFight` / `1-Nomal-Attack-EpicFight` เป็น `YKatana-EpicFight` / `YKatana-Nomal-Attack-EpicFight` (ไบต์เดียวกัน) + import ลง rig
  (ท่ายังเหมือนคาตานะเป๊ะ / ท่าสกิล YKatana ยังเป็นท่าตั้งต้น 4 ต.ค. — ผู้ใช้ยังไม่ได้ทำ)
- **คาตานะ Yume = ชุดท่าของตัวเองแบบหอก/เคียว** ถืออาวุธตลอด ไม่มีชุด 2 / ท่าชัก-เก็บ / ตีชัก:
  คลิปเปลี่ยนชื่อในไฟล์ของผู้ใช้ (แทนข้อความเฉพาะชื่อ): `Stand-Sword-1` -> `Stand-YKatana`, `Run-Start-1` -> `Run-Start-YKatana`, `Normal-Attack-Sword-End-1` -> `Normal-Attack-YKatana-End-1`
  (`ykatana_name()` = ชื่อหอกของคลิปนั้น -> `from_spear(..., "YKatana")` กติกาเดียวกับชื่อเคียวที่ผู้ใช้ตั้ง)
  ตัวคุมท่า: ช่องคาตานะ x (1 − หอก − เคียว − คาตานะ Yume) / `_sp` / `_sc` / `_yk` x v.mb_hold_ykatana (54 ช่องเท่ากันทุกชุด) / drawn + blend + stand/swim -> *_drawn รวม ykatana
  ความยาว state: `v.mb_hold_ykatana ? L` หัวโซ่ (`sync_hold_lengths`) / ท่าตี: แถว **"คาตานะ Yume"** ใน attack_timing.json (เริ่มจากค่าคาตานะ) + WEAPONS ใน apply_attack_timing
  เสียงฟัน/รอยฟัน = ของคาตานะเหมือนเดิม (state mb_fx ผูกกับ state ท่าตี ไม่ใช่ชื่อคลิป) / สกิล 13-15 เหมือนเดิม
- **เคียวไม่มีสกิลแล้ว**: `remove_scythe_skills()` ถอด mb:skill 16-18 ทั้งหมด (alias/state/ความยาว/ปุ่ม sc_1..3/skill_scythe.js/lore) — sneak+คลิกถือเคียว = ตีธรรมดา
  ช่วง mb:skill 0-18 / `v.mb_skill <= 18.0` คงไว้ (ไม่มีผล) / alias `_sc` ชี้ชื่อใหม่ (`twin_aliases` แก้ค่าที่ชี้ชื่อเก่า)
  ตารางท่าตีเคียวตามคลิปใหม่ (`build_yume.py --sync-timing`: len = คลิป, skip ย่อตามสัดส่วนเดิม): ไม้ 3 len 0.75 skip 0.27 / เก็บท่า 0.4/0.4/0.45
  (รอยต่อ 360° ไม้ 3 หายแล้วในท่าใหม่ของผู้ใช้ — atkcheck เคียวผ่านหมด) / `--sync-timing` ไม่ทำเองทุกรอบ (ผู้ใช้อาจตั้ง len ไม่เท่าคลิปโดยตั้งใจ)
- **ตำแหน่งอาวุธในมือตาม rig** (`place_from_rigs()` หลัง build_geometry ทุกรอบ): เมชเดิมจาก yume_models หมุน/เลื่อนแบบแข็งให้ทับเมชใน rig
  (Kabsch ตามลำดับจุด / Blockbench เรียงจุดเคียวใหม่ -> ICP + KD-tree) คลาด > 0.01 = หยุด (ผู้ใช้แก้รูปทรงเมช) + pivot/rotation ของ bone3/bone/bone2 = ของ rig
  ผลตอนนี้: คาตานะ Yume ใบ y +2 / ฝัก bone2 pivot [6.024, 13.464, 0.022] rotation [-90,0,0] (เดิม [-90,0,-90]) เมชเลื่อน (-1.25,-1.25,2) /
  เคียวหมุน 180° รอบแกนตั้ง (ผู้ใช้หมุนกลับจากที่ Claude พลิกไว้ 4 ต.ค.) / rig ที่อ่าน: ในโฟลเดอร์แพ็กก่อน ไม่มีใช้ของโฟลเดอร์ Epic Fight
  ท่าสะพายหลัง (mb_ykatana_back / mb_scythe_attach) ไม่เกี่ยว ไม่เปลี่ยน
- **rig ใหม่** (`build_yume_rigs.py`): ฐาน = rig เดิมของผู้ใช้ (โมเดล/กลุ่ม/ลายเหมือนเดิมทุกอย่าง) เปลี่ยนแค่ชุดท่า —
  ykatana 29 ท่า (Move 20 / Attack 6 / Skill-YKatana 3; สกิลอาวุธอื่นที่ผู้ใช้ import ไว้ไม่ใส่ กัน Save All ทับของอาวุธอื่น) / scythe 26 ท่า (ไม่มีสกิล)
  ไม่มี rig เดิม = สร้างจาก last-model + เมช/pivot ของโมเดลในเกม
- build_dark_spear: `katana_aliases` ข้าม `_yk` / marker บรรทัด v.mb_hold_spear แก้แล้ว (marker เดิมพังตั้งแต่ build_yume 4 ต.ค. -> รันซ้ำแทรกบรรทัดซ้ำ)
  ⚠ อย่ารัน `build_dark_spear.py` ทั้งตัว: build_assets เขียน particle จาก zip ทับของที่ patch_bolt_reach/ผู้ใช้แก้แล้ว (เป็นมาก่อน — spear_sync เรียกแค่ patch_entity/patch_ac ไม่เป็นไร)
- ตรวจแล้ว: JSON 440 / สคริปต์ 11 ไฟล์ syntax / molang / bone / rcheck --solo (เท่า Dark Spear ทุกบรรทัด) / dupanim / fuzz / check.py (3 จุด vanilla)
  sim: 23 ฉากเดิมเหมือน Dark Spear ทุกบรรทัด / Y1 คาตานะ Yume เข้า attack_1 (ไม่มีตีชัก) / Y2 จบสกิลกลับ stand_drawn / Y5 ใหม่ (ถือ/ว่าย/สลับคาตานะเดิม)
  ไม่มีเฟรมไหนคาตานะ Yume/เคียวเข้า state ชุด 2 / build_yume รันซ้ำไม่เปลี่ยนไฟล์ไหนเลย / merge_into_wardrobe dry-run 7 ไฟล์ไม่ชน / ยังไม่ได้เทสในเกม

### ท่าสกิลคาตานะ Yume ต้นแบบ (ผู้ใช้สั่ง 5 ต.ค. ดึก "ขอแนะคิดทำอนิเมชั่นของดาบ ykatana หน่อย แค่สกิลนะ")
- `tools\ykatana_skill_proto.py` (IK แบบ spear_skill_proto บนโครง mb_player_ykatana — ใบ bone / ฝัก bone2) `--write` = แทน Skill-YKatana-1..3
  ในไฟล์สกิลรวม + rig ในโฟลเดอร์แพ็ก (ไม่ยอมถ้า Blockbench เปิด ykatana-model ค้างไม่เซฟ) / `--out` = โฟลเดอร์รูปฟิล์มสตริป
  ความยาว 2.1 / 3.0 / 5.5 + จังหวะ = CFG เดิมใน skill_ykatana.js (ตั้งตามจุดดังของเสียง) -> ไม่ต้องแก้สคริปต์/โซ่ความยาว
  ท่า 7: ยกดาบผ่านหน้าขึ้นเหนือไหล่ขวา ย่อง้างค้าง 0.25-1.2 -> 1.25-1.46 ก้าวพุ่งฟันลง (1.4 ใบผ่านแนวราบตรงหน้า) -> ค้างต่ำ -> 1.98 คืน
  ท่า 14: บิดตัวง้าง 0.2-0.4 -> 0.45-0.75 หมุนซ้ายฟันรอบตัว 1 รอบ (0.6 = วงแผ่) -> ฟันเฉียงลง/เฉียงขึ้น/แนวราบครึ่งรอบ/ลงจากเหนือหัว ถึง 2.06 -> สะบัด 2.35 -> ยืน
  อัลติ: 0.15-0.53 ย่อ บิดอกซ้าย มือซ้ายดันฝักมาหน้าท้อง มือขวาจับด้ามที่ปากฝัก (ใบอยู่ในฝัก) -> 0.6 ชักฟันแนวนอน -> ฟันทุก 0.5 วิ 1.1..5.1
  (หมุนเต็มรอบที่ 2.6 ซ้าย / 4.6 ขวา) -> 5.1 ฟันลงปิด -> 5.5 ยืน
  กติกา: IK หลายจุดเริ่ม (จุดเดียวติดหลุม — ใบชี้ผิดทาง) / มือซ้ายคุมทิศฝักด้วย (ไม่คุม = ฝักเหวี่ยงไปหน้า) /
  **ใบก้มได้แค่ -12°** (ดาบยาว ~2.4 บล็อก ก้มเกิน ~15° ปลายจมดิน — `floor_clamp`, รายงานปลายต่ำสุดทุกรอบ) /
  หมุนเต็มรอบ = PRoot y pre/post ต่าง 360 (ท่าเดียวกัน) คีย์สุดท้ายเท่าท่ายืนเป๊ะ (เช็กใน build_clip) / ท่าสกิลคีย์ bone2/bone3 ด้วย (ท่ายืนคาตานะคีย์)
  รูปตรวจวาดฝักเป็นเส้นดำ / ท่า 14 ปลายดาบแตะต่ำกว่าพื้นสั้น ๆ 2 ช่วง (~0.02 วิ ตอนเปลี่ยนท่า) ยอมไว้
- ⚠ **ผู้ใช้ทำงานในแพ็กใหม่ 5 ต.ค. บ่าย-ค่ำ** (ไม่ได้บอก): เปลี่ยนชื่อ `YKatana-EpicFight` -> **`YKatana-Move-EpicFight.animation.json`** + แก้ท่าเดิน 20 / ท่าตี 1 + เก็บท่า 1
  ตรงในไฟล์แพ็ก (rig ไม่ได้เซฟ) / ขึ้นเวอร์ชัน 1.0.32 + แพ็ก .mcaddon 18:16 / export `mb_ykatana_back` + `mb_scythe_attach` เอง (ย้ายตำแหน่งสะพาย ไม่มีหัว "สร้างโดย")
  -> build_yume รอบ 23:33 สร้าง YKatana-EpicFight ใหม่ (คลิปซ้ำ 20) + ทับ mb_ykatana_back ของผู้ใช้ -> **แก้แล้ว**: ลบไฟล์ซ้ำ /
  คืน mb_ykatana_back จาก .mcaddon 18:16 (ของที่ build สร้างเก็บไว้ `_backup\fix-overwrite_20261005\`) / แจ้งผู้ใช้ให้เช็กว่าแก้หลัง 18:16 อีกไหม
  กันซ้ำ: build_yume ไม่ทับไฟล์ที่ไม่มีหัว "สร้างโดย" ทุกไฟล์ (jdump/โมเดล 4 ไฟล์/place_from_rigs) + ไฟล์จาก zip/bbmodel (particle/ลาย) ที่ต่างจากต้นทาง = ไม่ทับ (`write_ours`)
  สรุปท้ายรอบ "ไฟล์ที่ผู้ใช้แก้แล้ว ไม่ทับ" / ท่าคาตานะ Yume มีอยู่ไฟล์ไหนก็ได้ (หาทุกไฟล์ก่อน) ไม่สร้างซ้ำ
  rig ใหม่ค้างท่าเก่า -> `python tools\build_yume_rigs.py --refresh [ykatana|scythe]` (ท่าทั้งหมดตามแพ็ก + path ใหม่ / โมเดลไม่แตะ) — ทำแล้ว 22 ท่า
  ⚠ ก่อนรัน build ใด ๆ ในแพ็กนี้: เช็กไฟล์ที่ผู้ใช้แก้ล่าสุด (LastWriteTime) ก่อนเสมอ
- **(6 ต.ค.) อัลติรุ่น 2** — ผู้ใช้: "ทำให้สกิล 3 มันดีกว่านี้หน่อย มันมีทั้ง arm 1 arm 2 แล้วเวลาเล่นสกิลมันดูแปลก ๆ"
  วัด: รุ่นแรกศอก (PRightArm2 x) งอ -100..-143 ตลอด 83% ของท่า (เริ่มงอตอนจับด้ามที่ฝัก แล้ว IK ติดท่างอ) + ไหล่ z ±120 /
  ท่า 7 / ท่า 14 ศอกเฉลี่ย -13 ปกติ / ท่าตีของผู้ใช้เอง: ศอก -3..-45 ข้อมือ (bone z) -35..-60 เหวี่ยงจากไหล่
  แก้ (เฉพาะอัลติ — ท่า 7/14 ใช้ IK เดิม `ik_right_old` ผลเหมือนเดิมเป๊ะ): `NATURAL` IK = คลังท่าของผู้ใช้ (`style_lib`: ทุก 0.02 วิ
  ของ Normal-Attack-YKatana-* ที่ผู้ใช้แก้) เป็นจุดเริ่ม + ดึงเข้าหาท่าที่ทิศดาบเทียบอกใกล้สุด + ศอกงอไม่เกิน `elbow_lim` (-60 / ง้างเหนือหัว -95 / จับด้าม -115)
  ท่าใหม่: ฟันทุกครั้งจุดโดน = กลางวง (ฟันลงจากเหนือหัว hit 0.85) ปลายวงครั้งก่อน = ต้นวงครั้งถัดไป / มือวิ่งหน้าอก / อกบิดตามดาบ /
  คีย์นำทางท่ายืน -> จับด้าม (0.08) / ผล: ศอกเฉลี่ย -9 งอเกิน -75 แค่ 1% (ตอนง้าง) / ใบตอนโดนเงย 5-18° / ไม่มีช่วงที่ใบเหวี่ยงอ้อม > 30°
  **ยังไม่ได้เขียนลงแพ็ก/rig**: ตอนทำ Blockbench เปิด "● ykatana-model" ค้างไม่เซฟ + ผู้ใช้ Save All 14:40 (Skill-YKatana-1 ยาว 2.35 จุดฟัน ~1.2 /
  Skill-YKatana-2 แก้ใหม่ ฟันเร็วช่วง 1.65-1.7, 2.29, 2.69 / แก้ Skill-Dagger-1, Skill-Spear-1 ด้วย) -> เขียนตอนนี้ = โดน Save All ทับ
  ทำต่อ: ผู้ใช้เซฟ+ปิดแท็บ -> `python tools\ykatana_skill_proto.py Skill-YKatana-3 --write` (เขียนแค่อัลติ ท่าอื่นไม่แตะ / คลิปเก็บไว้
  `_backup\ykatana-skill3-v2_20261006\`) + โซ่ความยาวสกิล 13 = 2.35 (build_yume patch_ac) + CFG.s1 animLen 2.35 / at ตามจุดฟันใหม่ (ถามผู้ใช้)
- **(6 ต.ค. ดึก) อัลติรุ่น 3** (`skill3_v3`, SKILLS ใช้ตัวนี้แล้ว / รุ่น 2 = `skill3_v2` เก็บไว้ดู) — ผู้ใช้: "ลองทำมาใหม่หน่อยเซ็ตอนิเมชั่นให้ดี ๆ
  ตอนแรกแขนพับ ดาบจับดูไม่เหมือนฟิสิกส์ ให้มีความเป็นคนที่ใช้อาวุธดาบหน่อย" (ผู้ใช้ล้าง Skill-YKatana-3 ในแพ็กเป็นท่ายืนนิ่งรอไว้ — เซฟ 22:36)
  - จับสองมือ (มือซ้ายจับด้ามห่างมือขวา GRIP2 3.4 ตามแนวด้าม) ตอนฟันหลัก / ชักดาบ + หมุนตัวฟัน + ชิบุริ = มือเดียว มือซ้ายจับฝัก
  - **ฝักเหน็บเอว**: `hold_belt` คำนวณ bone2 (หมุน+เลื่อน) ตรง ๆ ให้ฝักอยู่ที่ PWaist เท่าท่ายืน ไม่ว่าแขนซ้ายอยู่ไหน /
    `finalize_belt`: เลือกทาง Euler ต่อเนื่องทีละคีย์ + แทรกคีย์กลางที่ฝักหลุด > 1px/4° (ทุก bone = ค่า interpolate เดิม) +
    คีย์ก่อนท่ายืน pre/post (มุมฝักเทียบแขน "พันรอบ" 1 รอบทั้งท่า — Euler คลายต่อเนื่องไม่ได้ / pre-post = ทิศเดียวกันเป๊ะ ไม่กระตุก)
    ผล: ฝักหลุดจากเอวสูงสุด 0.66px (สุ่มทุก 0.01 วิ) — รุ่นแรกที่ไม่เก็บงาน: bone2 สะสม -730° แล้วฝักหมุนหลายรอบตอนกลับท่ายืน
  - คม = แกน +x ของใบ (ท่ายืนคมชี้พื้น — เช็กแล้ว) หันตามทางฟัน (`edge` ใน ik_right3) / ข้อมือ bone x ±25 bone z -75..0 / ไม่หมุน bone y
  - `cut()`: วงฟัน + จุดโดน (hit) + เท้าก้าว (STANCE_READY -> STANCE_LUNGE เท้าขวานำ) + ตัวพุ่ง/ย่อ (move) + สะโพกนำ (yaw_lead) + อกบิดตาม /
    `bridge()` คีย์ตั้งดาบระหว่างครั้ง (ใบผ่านด้านบน + ยกเท้าซ้ายตอนเปลี่ยนทิศ) / หมุนครบรอบ unwrap ±360 / หลังหมุนใช้ทิศหลังตัดแล้ว
  - ลำดับ: 0.6 ชักฟัน (หน้า) / 1.1 ฟันลง / 1.6 เฉียงลง (ขวา) / 2.1 เฉียงขึ้น (หลัง) / 2.6 หมุนขวา / 3.1 ฟันลง (ขวา) /
    3.6 เฉียงลงจากซ้าย (หน้า) / 4.1 เสยขึ้น (ซ้าย) / 4.6 หมุนซ้าย / 5.1 ฟันลงปิด (หน้า) / 5.27-5.36 ชิบุริ / 5.5 ยืน
  - วัดแล้ว: ศอกเฉลี่ย -10 / ใบตอนโดน -12..15° / ปลายดาบไม่จมดิน / มือซ้ายบนด้ามคลาด ≤ 2.9 / 79 คีย์ + คีย์ฝัก -> 114 คีย์ต่อ bone (แก้ใน Blockbench หนัก)
  - **ยังไม่ได้เขียน** (Blockbench "● ykatana-model" ค้างไม่เซฟอีก) -> ผู้ใช้เซฟ+ปิดแท็บแล้ว:
    `python tools\ykatana_skill_proto.py Skill-YKatana-3 --clip _backup\ykatana-skill3-v3_20261006\Skill-YKatana-3.v3.clip.json --write`
    (`--clip` = เขียนคลิปที่ตรวจรูปแล้วตรง ๆ ไม่สร้างใหม่ — คลังท่า style_lib อ่านท่าตีของผู้ใช้ ถ้าผู้ใช้แก้ท่าตีแล้วสร้างใหม่ผลจะเพี้ยนนิดหน่อย)

## หอกถือมือซ้าย (สะพายหลัง)
- `geometry.mb_spear_attach` (ไฟล์ผู้ใช้) bone `spear-offhand` binding `'offhand-back'` (bone ใต้ PBody2 pivot [0,12,0] — ใช้กับหอกตัวเดียว)
- (2 ต.ค.) ผู้ใช้: "ไปอยู่ตรงเท้า ปรับให้ขึ้นประมาณ 20" -> `tools\raise_spear_back.py 20` เลื่อน pivot.y + เมชทุกจุด y +20 (17 -> 37)
  ปรับอีกก็รันซ้ำด้วยตัวเลขที่ต้องการ (บวก = ขึ้น ลบ = ลง, หน่วย pixel 16 = 1 บล็อก)

## แก้อะไรที่ไหน
- ตัวเลขสกิล → `CFG` ใน `skill_spear.js` / ท่าสกิลหอก = `Skill-Spear-N` (ไม่ใช่สำเนาคาตานะแล้ว)
- ท่าตี 3 หอกของผู้ใช้: atkcheck ฟ้อง "ตี->เก็บท่า ต่าง 360°" (ท่าตีจบ PRoot y -405 / เก็บท่าเริ่ม pre -405 post -45 + blend 0.1) — แจ้งผู้ใช้แล้ว ยังไม่แก้
- ทุกไฟล์กลางมีคอมเมนต์ `//` → แก้ด้วยการแทนข้อความเท่านั้น ห้าม json round-trip / ห้ามรัน build_player.py
- .NET `[IO.File]` ใน PowerShell ใช้ cwd ของ process ไม่ใช่ของ PowerShell → ใช้ path เต็มเสมอ

## ตรวจก่อนส่ง (ทุกตัวชี้แพ็กนี้แล้ว)
```
node tools\molangcheck.js      node tools\bonecheck.js      node tools\rcheck.js --solo
node tools\dupanim.js          node tools\atkcheck.js       node tools\sim.js      node tools\fuzz.js
python tools\check.py          (3 จุด vanilla base/hudplayer/fishing_rod มีมาตั้งแต่ต้นทาง ไม่ใช่ปัญหา)
```
sim.js ฉาก N6 (คอมโบหอก) ต้องออกมาเหมือนฉาก M (คอมโบคาตานะ) ทุกบรรทัด / Y1 (คาตานะ Yume) = แบบ N6 (ถืออาวุธตลอด, ไม่มีตีชัก — 5 ต.ค.) / Y3 (เคียว) แบบ N6
`tools\sync_to_world.js` ชี้ path ของเครื่องเก่า (C:\Users\mongk) — ใช้ไม่ได้บนเครื่องนี้

## 7 ต.ค. ดึก — ปรับสมดุลสกิล (ผู้ใช้แปะรายการ)
- คาตานะ Onimaru ("ดาบ"): s1.close.damage 5 -> 1 / s2.wave1Damage hearts(15)=30 -> 15 / s3.damage 40 -> 30 / s3.close.damage hearts(10)=20 -> 1
- มีดคู่ s2: "อมตะ 40" + "เป็นแค่รับดาเมจ" = ลดดาเมจ 40% -> CFG.s2.guardAmplifier 1 (resistance ระดับ 2) แทน amplifier 4 (100%) / เวลาเดิม 2 วิ
- ขวาน: s2.cooldown 12 -> 20 / s3.cooldown 25 -> 50
- Dark Spear: s2.radius 5 -> 20 + ภาพตาข่ายขยาย 4 เท่า `tools\scale_spear2_fx.py` (lattice_ring/slash/ink — จำนวนไม่ x4 เต็มกันแล็ค)
  "ปรับทุกสกิลเอฟเฟก" (ถามแล้ว = ขยาย particle ตามระยะ): สกิล 1 (คลื่น 22) / สกิล 3 (ลำ 30) ตรงระยะอยู่แล้ว / lore สกิล 2 = "รอบตัว 20 บล็อก"
- สำรอง `_backup\balance_20261007-200640` / ส่งต่อ: No Animation (build_noanim, อาวุธแช่ไว้) + ตู้ 1.0.39 + .mcaddon ทั้ง 3

## 8 ต.ค. — 🔒 แพ็กแล้วสุ่ม UUID + ล็อกโค้ดอัตโนมัติ (ผู้ใช้: "เหมือน Test Addon Project ... ให้ดูเป็นตัวอย่าง" — ห้ามแก้ของเขา)
- โมดูลกลาง `E:\Auto Clothes\Auto Clothes - V2\tools\addon_lock.py` (lock_files / write_mcaddon) — ใช้ใน pack_mcaddon.py / build_noanim.py /
  export_wardrobe.py (+ ปุ่มส่งออกของโปรแกรมตู้) — ของในโฟลเดอร์แพ็กไม่ถูกแตะ ล็อกแค่ใน .mcaddon
- สุ่ม UUID header+modules ทุก manifest + แก้ dependency / JS = javascript-obfuscator 5.7.0 (ค่าเดียวกับตัวอย่าง: stringArray rc4, compact,
  renameGlobals false) ผ่าน Deno จากแคช (ไม่ต่อเน็ต) + node --check ทุกไฟล์ (ไม่ผ่าน = ใช้ตัวเดิม) / JSON ตัดคอมเมนต์ + ย่อ + เข้ารหัสตัวอักษร
  (particles/render_controllers/materials/shaders/ui/texts ย่ออย่างเดียว) / manifest ไม่เข้ารหัส
- ตรวจแล้ว: 3 แพ็ก JSON อ่านได้ครบ / UUID ใหม่ชี้หากันถูก / สคริปต์ที่ล็อกโหลดผ่านกับตัวจำลอง @minecraft/server เท่ากับตัวเดิม (N / NA / ตู้)
- ปิด: `--no-lock` หรือ MB_NO_LOCK=1 / ⚠ UUID ใหม่ทุกครั้งที่แพ็ก = เกมเห็นเป็นแอดออนใหม่ (โลกที่ใช้ตัวเก่าต้องเปิดตัวใหม่)
- (ตู้เสื้อผ้า) เกราะนูนตามอก = V2 tools/chest_armor.py — ดู EpicFight-Wardrobe/CLAUDE.md §25

## 8 ต.ค. เย็น — ล้าง backup (ผู้ใช้: "เคลีย back up กับไฟล์ที่ไม่ใช้แล้ว ให้เหลือ back up อันล่าสุด ทั้งในตู้เสื้อผ้ากับใน epicfight")
- ย้ายลงถังขยะ (Recycle Bin — กู้คืนได้จนกว่าผู้ใช้จะล้างถัง): `_backup\` ทั้งหมดยกเว้น `noanim_20261008-153521`,
  `tools\add_demon_spell.py.bak_*`, `E:\Project moon\Epic Fight\Epic Fight - backup start\`, `Epic Fight 4\Epic Fight - backup\`
- ไม่แตะ: `Epicfight - can use\`, `ไม่เกี่ยว\`, `Epic Fight 4\model-particle-sound*` / source-models / [RPG]Elemental Weapon (ของต้นทาง)
- path backup ที่อ้างในบันทึกด้านบน (เช่น `_backup\balance_20261007-200640`) ไม่มีแล้ว
- ถัดไป: ผู้ใช้จะทำ "อาวุธที่เหลืออีก 6 อัน"

## 8 ต.ค. ดึก — อาวุธชุดใหม่ 5 ชิ้น (tools/build_weapons5.py) — ยังไม่เข้าตู้เสื้อผ้า / ยังไม่ทำแพ็ก No Animation
ผู้ใช้: "@Downloads\New folder (2) ... อาวุธทั้งหมด 5 อัน ทำเป็นเซ็ตอนิเมชั่นให้หน่อย เหมือนอันก่อน ๆ บางอันไม่มีสกิล ก็เอาแค่อนิเมชั่น
ตีธรรมดากับเคลื่อนที่ธรรมดา / อัน 1 ดาบ เอาอนิเมชั่นเหมือนเคียว / อัน 2 กีต้า เอาอนิเมชั่นขวาน / อัน 3 ดาบ ใช้ katana ชุดแรก /
อัน 4 โล่ กางโล่กันได้ใช้โล่ตีได้ / อัน 5 หอกไว้แทง ใช้อนิเมชั่นหอก / ทำแยกก่อน ยังไม่ต้องเข้าตู้เสื้อผ้า"
ตอบคำถาม: โล่อยู่มือขวา ใส่มือซ้าย = เก็บโล่ / ยกโล่ = กันหมด 100% ทุกทิศ + เดินช้า / ชื่อ-ดาเมจตามที่เสนอ / โล่สกิล 3 CD 60 (docx ไม่บอก)
- ต้นทาง (อ่านอย่างเดียว): `weapons5 + prompt\1..5` (สำเนาจาก Downloads แตก zip แล้ว) — docx สกิล: 2 soulhope__.docx / 3 เก็บไว้ข้างหลังตรงช่องโล่.docx / 4 เอกสารไม่มีชื่อ.docx
- สำรองก่อนเริ่ม: `_backup\weapons5_pre_20261008-222753\` (แพ็กทั้งแพ็ก + tools + attack_timing.json) / รอบ build: `_backup\weapons5_<เวลา>\`

| | ไอเทม | ชุดท่า (สำเนา) | ช่อง / ตัวแปร | ดาเมจ | สกิล mb:skill | ตอนเก็บ (มือซ้าย) |
|---|---|---|---|---|---|---|
| 1 Reigirisu | mb:reigirisu | เคียว Scythe | _rg / v.mb_hold_reigirisu | 15 | — | สะพายหลังแบบหอก |
| 2 Guitasyckle | mb:guitasyckle | ขวาน Axe + Skill-Axe | _gt / v.mb_hold_guitar (+ v.mb_hold_axe) | 20 | 19-21 skill_guitar.js | สะพายแบบขวาน |
| 3 Gothic Sword | mb:gothic_sword | คาตานะ Yume (=คาตานะชุด 1) | _gs / v.mb_hold_gothic | 15 | 22-24 skill_gothic.js | เหน็บเอวซ้ายแบบคาตานะ (docx "ข้างลำตัว") |
| 4 Aegis Shield | mb:aegis_shield | คาตานะ Yume ตัว/ขา + แขนโล่ของ Claude | _sh / v.mb_hold_shield | 10 | 25-27 skill_shield.js | แปะกลางหลัง |
| 5 Spear (Lance) | mb:lance | หอก Spear | _ln / v.mb_hold_lance | 15 | — | สะพายหลังแบบหอก |

- ตระกูลคาตานะ (1 3 4 5) = แบบเคียว/คาตานะ Yume: v.mb_hold_sword นับรวม / ถืออาวุธตลอด (drawn/blend/stand-swim -> *_drawn) /
  ทุกช่องคาตานะ x (1 − หอก − เคียว − คาตานะ Yume − 4 ชิ้นนี้) + คู่ _rg/_gs/_sh/_ln (twin_aliases จาก _sp) / RC คาตานะเดิมไม่วาดตอนถือ
  กีตาร์ = แบบขวาน: v.mb_hold_axe นับรวม (น้ำหนัก v.mb_w_a, คอมโบ, เสียง/เอฟเฟกต์ขวาน) / ทุกช่อง _a x (1 − กีตาร์) + คู่ _gt / RC ขวานไม่วาด
  ชื่อคลิป: Stand-Reigirisu / Normal-Attack-Lance-1 ... (กติกาแบบ from_spear) ไฟล์ `<Tag>-Move/Attack-EpicFight.animation.json` + Skill-<Tag>-N ท้ายไฟล์สกิลรวม
- เสียงฟันคาตานะ (mb_fx): ตัด Reigirisu / Lance / โล่ออก (patch_fx_spear.KAT) — ดาบ Gothic ได้เสียงคาตานะแบบคาตานะ Yume / กีตาร์ได้เสียงขวาน
- ตารางเวลาท่าตี: แถว Reigirisu / กีตาร์ / ดาบ Gothic / โล่ / หอก Lance (เริ่มจากค่าของต้นแบบ) + WEAPONS / COMBO_ITEMS (กีตาร์ = ไม้ 3 ฟาดพื้น combo.js) / ATK_SETS ใน apply_attack_timing.py + atkcheck.js
- **โมเดล** (`tools\weapons5_models.py` + `tools\bb_weapon.py` ตัวอ่าน .bbmodel ใหม่): วางในพิกัดไฟล์ก่อนหมุน bone เทียบอาวุธต้นแบบ (ไม่ต้องคำนวณมุม bone):
  ตระกูลคาตานะ แกนยาว +y / กว้าง x / หนา z (ท่ายืน: +y หน้า, -x ลง, +z นอกแขน) / ขวาน หัว -y ใบ -z / Reigirisu = โครงเดียวกับต้นทาง (เลื่อนอย่างเดียว) /
  หอก Lance จับ 27% จากโคน / กีตาร์ 45% จากหัวกีตาร์ (37% แบบขวานใบจมดิน) / Gothic กลางด้าม (หากระบังจากความกว้าง) / โล่ ด้ามกลางหลังโล่ ห่างแกนแขน 2.2
  ⚠ bbmodel: element rotation = **Rx·Ry·Rz** (ยืนยันจากสายกีตาร์ [90,42,90]) — export_rig_geo.py ใช้ Rz·Ry·Rx (ผิดถ้าหมุนหลายแกน; rig เดิมหมุนแกนเดียวเลยไม่เคยเห็น)
  ⚠ Blockbench 4.8+ uv_width/uv_height ต่อแผ่นลาย (Gothic: ลาย 1024 uv 16 ในโปรเจกต์ 64) — หารด้วยขนาดแผ่น ไม่ใช่ resolution โปรเจกต์
  ภาพตรวจ: `tools\weapons5_preview.py` -> `_backup\_weapons5_preview\` / ไอคอนวาดจากโมเดล (Reigirisu ใช้ของแอดออน)
- **โล่** (`tools\shield_anims.py` — IK แขนขวาให้ด้ามจับ/บนโล่/หน้าโล่ไปตามเป้า เทียบลำตัว (แขนเป็นลูก PBody2) แก้ต่อเนื่องตามลำดับท่า):
  ท่าเดิน/ยืน/ย่อ/ว่าย/โดนตี = ตัว-ขาคาตานะ Yume + แขนถือโล่ข้างตัว / ท่าตี 3 ไม้ (กระแทกตรง / ปัดขวา->ซ้าย / ยกเหนือหัวทุบลง) + สกิล 3 ท่า = ตัว/แขนของโล่เองทั้งหมด
  (รุ่นแรกยืมตัวจากท่าฟันคาตานะ -> โล่พลิกแบน — เปลี่ยนแล้ว) / ยกโล่ = เลเยอร์แขน mb_arm_layer state hold_ms/end_ms (Shield-Block / -End override + จัดลำตัวหันตรง —
  ท่ายืนคาตานะ Yume หมุนตัว 35°) / v.mb_shield_up = ถือโล่ && q.is_using_item && !ย่อ && ไม่ตี/สกิล
  กันดาเมจ: BP mb_input state sh_block (on_entry/on_exit tag mbs_block) -> skill_shield.js ต่อ Resistance V + Slowness II ทุก 4 tick, เสียงโล่ตอนโดน
  แก้ท่าใน shield_anims แล้ว `python -c "import shield_anims as s; s.regenerate()"` (เขียนท่าตี/สกิล/ยกโล่ใหม่ — ⚠ ทับที่ผู้ใช้แก้)
- **rig** (`tools\build_weapons5_rigs.py`, ไม่ทับถ้ามี / --force key / --refresh): ในโฟลเดอร์แพ็ก `reigirisu/gothic/shield/lance-model.bbmodel` (ฐาน scythe-model ของผู้ใช้) /
  `guitar-model.bbmodel` (ฐาน axe-model + หัวใต้ PBody2) — ท่าฝัง path RP/animations/... (Save All เขียนกลับตรง) / คีย์ pre=post รวบเป็นค่าเดียวก่อนฝัง
  ทำท่าเสร็จ -> `python tools\build_weapons5.py` (ความยาว state ตามคลิป) / ท่าตีเปลี่ยนความยาว -> แก้ attack_timing.json
- สกิล (ตัวเลขใน CFG ของแต่ละไฟล์ / ปุ่ม Sneak+Click / Hold / Jump แบบอาวุธอื่น / particle จาก zip — wave_* 10->5 วิ, pact_* 45->10 วิ):
  กีตาร์ 1 ฟาดวงโค้ง ±80° r7.5 35 CD25 / 2 ตัวโน้ตกระแทก 5 ครั้งทุก 1 วิ r8 ครั้งละ 25 CD25 / 3 คลื่นเสียง 4 ครั้ง ±70° r12 ครั้งละ 25 CD45 (เสียง note.* ของเกม)
  Gothic 1 ฮีล 10 + Regen II 5 วิ + ล้างพิษ/บัพลบ CD30 / 2 รอบตัว r12 50 + Slowness I 5 วิ ผู้ใช้ Strength I 5 วิ CD25 / 3 วงเวท r14 5 ครั้งห่าง 2 วิ ครั้งละ 20 + ผู้ใช้ Resist I + Regen I 10 วิ CD90
  โล่ 1 วง r10 10 วิ: Instant Health III (ตอนกด) + Regen II ในวง / ออก-หมด +5 วิ / ผู้ใช้ Resist III CD40 / 2 วงมืด r10 10 วิ Blind III + Weak II (+5 วิ) ผู้ใช้ Speed III CD30 /
  3 ชาร์จ 5 วิ ระเบิด r15 ลดเลือด 50 (magic) ทุกคนยกเว้นผู้ใช้ CD60
- ตรวจแล้ว: JSON 534 / JS 15 ไฟล์ / molang / bone / rcheck --solo / dupanim / fuzz / check.py (3 จุด vanilla เดิม) /
  sim: ฉากเดิมเหมือนก่อนแก้ทุกบรรทัด (225) + W1-W7 ใหม่ (ตระกูลคาตานะไม่เข้า state ชุด 2 / กีตาร์ = ขวาน / สกิล 19-27) /
  atkcheck: Lance ไม้ 3 "ต่าง 360°" = สืบจาก Dark Spear (ฟ้องเหมือนกัน) / build_weapons5 รันซ้ำไม่แก้ entity/ac / .mcaddon แพ็กแล้ว (ล็อก) 1.0.44 — ยังไม่ได้เทสในเกม
- build_fx.py: ตัวตรวจไฟล์เสียงรับรายการเสียงแบบข้อความ (mb.demon_spell) ด้วยแล้ว (เดิมล้ม)
- ⚠ (8 ต.ค. เย็น) `Epic Fight - backup start\` ลงถังขยะไปแล้ว — มี last-model.bbmodel ที่ build_spear_rig/build_yume_rigs (สร้าง rig จากศูนย์) อ้าง: ใช้ไม่ได้จนกว่าจะกู้จากถังขยะ

## 10 ต.ค. — ท่าใหม่ของ Reigirisu / กีตาร์ / โล่ / หอก Lance (tools/weapons5_anims.py) + ดาบเล่มที่ 2 ของ Gothic
**⚠ ย้อนกลับแล้ว (ผู้ใช้: "ย้อนกลับไปหน่อยทั้งหมดเลย ยกเว้นที่ดาบที่บอกไม่ต้อง")**: ท่าเดิน/ท่าตี + rig ของ 4 ชิ้น + แถวโล่ใน attack_timing.json
= กลับเป็นชุด 8 ต.ค. (จาก `_backup\weapons5_anims_20261010-013206\`) / **ที่คงไว้** = ส่วนดาบ Gothic: bone gothicsword + part_visibility + ความยาวท่าตีแถว "ดาบ Gothic"
ชุดท่าที่ย้อนออก (ไฟล์ท่า 8 ไฟล์ + attack_timing.json) เก็บที่ `_backup\weapons5_anims_reverted_20261010-022454\` (rig ชุดใหม่ไม่ได้เก็บ — สร้างคืนได้ด้วย build_weapons5_rigs --refresh หลังคืนไฟล์ท่า)
เนื้อหาข้างล่าง = บันทึกของรอบที่ย้อนออก (ยกเว้นส่วน Gothic ที่ยังใช้อยู่)
**(11 ต.ค.) ⚠ ย้อนแล้ว — ไม่ใช่ที่ผู้ใช้ต้องการ** ("ย้อนกลับไปก่อน ไม่ใช่แบบนี้ ที่ผมหมายถึงอยากได้เคียวอย่างเดียว เอาอย่างอื่นออกให้หมดยกเว้นเคียว")
โฟลเดอร์ "(เคียว ท่าใหม่)" ลงถังขยะแล้ว -> ทำ **แพ็กแยกเคียวอย่างเดียว** แทน (หัวข้อถัดไป) / บันทึกเดิมข้างล่างเก็บไว้เป็นประวัติ
**(11 ต.ค.) แพ็กสำเนาแยก: เคียว Yume Shirokane ท่าใหม่** — ผู้ใช้: "เอาแค่เฉพาะเคียวที่ไม่ใช่กีต้า ทำเป็นโฟลเดอร์แยกออกมาอีกอัน
ไม่ต้องแก้ในนั้น แค่สร้างมาใหม่อีกอัน" + "เอาแค่เคียว อันนี้มันดาบ" (ทำ Reigirisu ผิดตัวไปก่อน -> โฟลเดอร์นั้นลงถังขยะแล้ว) / เลือก "Yume Shirokane (เคียว Yume)"
-> `EpicFight - YKatana - Scythe (เคียว ท่าใหม่)\` = BP+RP สำเนาแพ็กหลัก + Scythe-Move/Attack ชุดใหม่ (`weapons5_anims.design_scythe`) +
`scythe-model.bbmodel` (rig ของผู้ใช้ — สำเนา) ฝังท่าใหม่ (Save All เขียนลงสำเนา) + ชื่อแพ็กต่อท้าย "(เคียว ท่าใหม่)" (เวอร์ชัน/UUID ไม่แตะ) + .mcaddon
ท่า: ยืนแบบยมทูต (ด้ามตั้งข้างตัวขวา ใบโค้งเหนือหัวชี้หน้า) / ไม้ 1 ยกขึ้นหลังขวา เกี่ยวลงซ้ายล่าง / ไม้ 2 ตวัดกลับขึ้นขวา / ไม้ 3 สองมือยกเหนือหัว ก้าวสับใบลงพื้น
ขาเดิน/วิ่ง/ย่อเดิน/ว่าย = คลิปเคียวของผู้ใช้เอง (legs_from="Scythe") / ความยาวท่าตีเท่าเดิม (0.5/0.5/0.75, 0.4/0.4/0.45) — atkcheck บนสำเนาผ่าน
คำสั่ง: `python tools\weapons5_anims.py copy scythe` (ไม่ทับถ้ามีโฟลเดอร์แล้ว) / `write` ห้ามใช้กับ scythe (COPY_ONLY) — แพ็กหลักไม่แตะ
ผู้ใช้: "ทำอนิเมชั่นให้เข้ากับไอเท็มที่เพิ่มมาให้หน่อย / ดาบ gothic ผมทำเสร็จแล้ว สกิลผมทำเอง / มีส่วนใหม่ไว้ใช้ในสกิลสาม อยู่ใน PWaist
ใน gothicsword เป็นดาบเหมือนกัน ผมจะมาทำเป็นอนิเมชั่น / ระวังแขนหรืออนิเมชั่นผิดรูป ให้ smooth ลดการใช้ keyframe ที่เยอะเกิน
(แก้ยาก) ทำแบบที่ผมทำ = keyframe ขยับจุดนึงไปจุดนึงได้เลย"
- **สไตล์ของผู้ใช้** (ดูจากคลิป Gothic ที่ผู้ใช้ทำ): linear ล้วน / ทุก bone คีย์เวลาเดียวกัน 2-3 คีย์ (เริ่ม-จุดสุด-จบ) / ข้อมือ bone หมุนแกนเดียว
- `tools\weapons5_anims.py`: ท่าหลัก (Pose) = ตำแหน่ง -> IK หามุม: อาวุธ (จุดจับ+ทิศ เทียบลำตัวหรือโลก) / มือซ้าย (จุดบนด้าม) / เท้า (จุดบนพื้น) / หัว (มองทาง)
  กันผิดรูป: ศอก -145..-2 เข่า 2..140 (งอทางเดียว) / ข้อมือ flex กว้าง roll-twist ±30 / แขนไม่ทะลุตัว / ทุกท่าตั้งต้นแก้ต่อจากท่ายืน (ทรงแขนเดียวกัน) /
  คีย์กลางแทรกอัตโนมัติเฉพาะช่วงที่อาวุธเบี้ยวจากทางหมุน >30° และค่าต้องอยู่ระหว่างสองข้าง / คลี่ ±360 / ตัดคีย์ที่อยู่บนเส้นตรงทิ้ง
  ตรวจทุกเฟรม: อาวุธทะลุตัว-หัว-ขา-พื้น / ศอกเข่าหักกลับ / เท้าจมดิน / มุมเปลี่ยนเร็วผิดปกติ — รูปตรวจ `_backup\_weapons5_anims\<key>_*.png`
  ท่าเดิน/วิ่ง/ย่อเดิน/ว่าย = ขา + PRoot.position จากคลิป Gothic ของผู้ใช้ (Walk/Run/Crouch/Crouch-Walk/swim-Gothic) + ตัวบนของแต่ละชิ้น /
  X-Start/End = 2 คีย์ (ยืน <-> ท่านั้น ตามทิศเดียวกับของผู้ใช้: Crouch-Walk-Start = เดินย่อ -> ย่อ) / โดนตี = ยืน -> สะดุ้ง -> ยืน (ทิศอาวุธคงตามโลก)
  `python tools\weapons5_anims.py preview [key]` (รูป) / `write [key]` (ทับไฟล์ Move+Attack ของชิ้นนั้น + sync attack_timing.json รวมแถว Gothic) — แคช IK `_backup\_weapons5_anims\ik_cache_<key>.json`
  ⚠ write ทับท่าเดิน/ท่าตีทั้งไฟล์ของชิ้นนั้น — ถ้าผู้ใช้แก้ใน rig แล้ว อย่ารันซ้ำ (ท่าสกิลไม่แตะ)
- ท่า: Reigirisu = พาดบ่าขวา / ฟันเฉียงขวาบน->ซ้ายล่าง / ตวัดซ้ายล่าง->ขวาบน / สองมือยกเหนือหัวก้าวฟันลง
  กีตาร์ = จับด้ามระดับอกหัวกีตาร์พิงบ่า / เหวี่ยงใหญ่ขวา->ซ้าย (คีย์กลาง 0.43 กันหัวจิกพื้น) / ตวัดกลับ / ยกทุบพื้น 0.85 (ตรงเอฟเฟกต์ขวาน) — flex0=180 (bone ขวานตอน bind หัวชี้หลัง)
  โล่ = ถือข้างตัวขวาหน้าโล่หันออกเฉียงหน้า / กระแทก / ปัดขวา->ซ้าย / ยกทุบลงพื้น / Shield-Block ใหม่ (override แขน+ลำตัว ไม่แตะขา) — ไม้ 2 0.8->0.5 เก็บท่า 1.0->0.4/0.4/0.45
  หอก Lance = ตัวหันข้าง 55° สองมือ (มือซ้ายหน้าบนด้าม) / แทงตรง / แทงสูง / ง้างลึกพุ่งแทงก้าวยาว
- ดาบ Gothic (ของผู้ใช้ ไม่แตะคลิป/rig): attack_timing แถว "ดาบ Gothic" ตามคลิปผู้ใช้ (0.35/0.3, 0.45/0.3, 0.4/0.4) /
  **gothicsword** (ใต้ PWaist ใน gothic-model.bbmodel): build_weapons5.rig_extra_bones แปลงกลุ่มที่ผู้ใช้เพิ่มใน rig -> bone ใน mb_player_gothic.geo.json
  (ตรวจสูตรด้วยเมชในมือก่อน: ต้องตรงกับเกม) / RC mb_player_gothic part_visibility: โชว์เฉพาะ `v.mb_in_skill && v.mb_skill_cur == 24.0` (สกิล 3)
  — แก้เงื่อนไขที่ build_weapons5.PART_VIS / ผู้ใช้ย้ายดาบใน rig แล้ว `python tools\build_weapons5.py` ใหม่ได้เลย
  หมายเหตุ: Damaged-first-Gothic ผู้ใช้คีย์ gothicsword scale 1 (ที่อื่น 0) — RC ซ่อนอยู่แล้วนอกสกิล 3
- rig 4 ชิ้น --refresh ท่าใหม่แล้ว / shield-model.bbmodel --force ใหม่ (เมชโล่ใน rig เก่าไม่ตรงกับเกม หนาไม่เท่า) / สำรอง `_backup\weapons5_anims_20261010-013206\`
- ตรวจแล้ว: JSON 534 / JS / molang / bone / rcheck / dupanim / fuzz / sim / atkcheck (เหลือ Dark Spear 360° เดิม — Lance หายแล้ว) / check.py 3 จุด vanilla /
  .mcaddon 1.0.45 (ล็อก) — ยังไม่ได้เทสในเกม

## 11 ต.ค. — แพ็กแยก "Epic Fight + เคียวอย่างเดียว" (tools/build_scythe_only.py)
ผู้ใช้: "อยากได้เคียวอย่างเดียว เอาอย่างอื่นออกให้หมดยกเว้นเคียว" + "ทำเป็นโฟลเดอร์แยกออกมาอีกอัน ไม่ต้องแก้ในนั้น แค่สร้างมาใหม่อีกอัน"
ตอบคำถาม: ไม่ถือเคียว = ท่า Epic Fight มือเปล่า (ระบบพื้นฐานคงไว้) / เคียว = ท่าเดิมของผู้ใช้ + สะพายหลังตอนใส่มือซ้าย (เคียวไม่มีสกิล — ถอดตั้งแต่ 5 ต.ค.)
- ผลลัพธ์: `EpicFight - Yume Shirokane (เคียว)\` = BP (4 ไฟล์) + RP (470) + .mcaddon (~1 MB) + `scythe-model.bbmodel` (สำเนา rig ผู้ใช้) + `อ่านก่อน.txt` (log)
  manifest: "Epic Fight - Yume Shirokane [BP]/[RP]" UUID ใหม่ (แพ็กใหม่) เวอร์ชันเท่าตัวหลัก — แพ็กหลักไม่แตะ (สร้างจากสำเนา)
- คงไว้: มือเปล่า _n / ของทั่วไป _g / ธนู-ตรีศูล-หน้าไม้-นอน-ขี่ม้า-ขุด / ถือของ mb_item_* (295) / ตู้เสื้อผ้า wd_* / เกราะ+หัวที่ทับของเกม
  (mb_player_armor = geometry.player.armor.* / mb_worn_head = geometry.mob_head, player_head — ไม่มีไฟล์ในแพ็กอ้าง แต่เกมใช้ ห้ามลบ) /
  alias ของเกม (root, first_person_*, move.arms ... — ตัวคุมท่าของเกมใช้ตอนมุมมอง 1 / paperdoll) / เสียงปิดเหวี่ยงลม (game.player.attack.nodamage)
- ตัด: ไอเทม 11 / attachable 11 / BP scripts ทั้งหมด + โมดูลสคริปต์ / BP mb_input + mb_swing / RC อาวุธ 11 / alias mb.* 492 / คลิป 358 (ไฟล์ท่า 31) /
  โมเดล 24 / particle 118 / ลาย 130 / เสียง 31 นิยาม 29 ไฟล์ / ui Demon Spell / state: ยกโล่ (arm), fx ตีอาวุธ+สกิลทั้งหมด, skill
- ตัวคุมท่า: ช่องตระกูลดาบ (เดิม คาตานะ x (1 − ...)) + คู่ _sc -> ช่องเดียวชี้คลิปเคียว น้ำหนัก v.mb_w_1/v.mb_w_2 (54 ช่อง) — ตอนสลับออกจากเคียว
  ท่าที่จางออก = ท่าเคียว (เดิมเป็นคาตานะ) / ตัวแปรถืออาวุธอื่น = 0.0 / RC ตัวคนไม่สลับโครงหอกแล้ว / molang ที่ยังมีชื่ออาวุธอื่น = ค่าคงที่ 0 ไม่มีผล
- ตรวจ (สำเนาเครื่องมือชี้ path ใหม่ ใน scratchpad): JSON / molang / bone / dupanim / fuzz / rcheck --solo / check.py (3 จุด vanilla เดิม) / atkcheck เคียวผ่าน /
  sim (บังคับตัวแปรอาวุธอื่น = 0): น้ำหนักรวม = 1 ทุกเฟรม (ที่ฟ้องเหลือแค่ฉากทดสอบหอก — ไม่มีหอกแล้ว = มือเปล่า) — ยังไม่ได้เทสในเกม
- สร้างใหม่: ย้ายโฟลเดอร์เดิมลงถังขยะก่อน (สคริปต์ไม่ทับ) แล้ว `python tools\build_scythe_only.py` + แพ็ก .mcaddon (pack_mcaddon ชี้ ROOT ใหม่)

## 12 ต.ค. — ปรับสมดุลสกิล รอบ 2 (ผู้ใช้แปะรายการ — ถามยืนยันแล้ว ลงทั้ง 3 แพ็ก)
- คาตานะ Onimaru ("ดาบ") s3: ดาเมจกล่องเป็น **4 ดอก x 15** ห่าง 0.5 วิ (0.6 / 1.1 / 1.6 / 2.1 — เดิมสแกนทุก 0.25 วิ ดาเมจ 30 โดนได้ ~3) /
  CD 50 -> 60 / ท่าปิดรัว 1 x 5 คงไว้ (ผู้ใช้เลือก) — CFG.s3.hits/every (scanEvery/repeat ถอดออก)
- ขวาน: s1 CD 7 -> 12 / s2 ดาเมจ 18 -> **10 x 5 ดอก** ต่อตัว (count ต่อ entity) — หมุนเต้นทุก 5 tick (เดิม 4) ให้ประตูกันซ้ำ 10 tick ลงจังหวะ
  -> ดอกที่ 0/0.5/1/1.5/2.0 วิ / ท่ายาว 1.6 แต่วงดาเมจ+particle ตามตัวถึง 2.0 วิ (CFG.s2.damageFor 2.05 — ผู้ใช้เลือก "ยืดให้ครบ 5 ดอก")
- มีดคู่: s2 CD 15 -> 12 / s2 + s3 **Resistance V ตั้งแต่กดจนจบสกิล** (guardFull(player, animLen)) / s2 ตอนดีดถอย: ถอด V ก่อนใส่บัพเดิม
  (Resistance II 2 วิ คลุมตอนตก — ไม่งั้นบัพเบากว่าใส่ทับไม่ได้แล้ว V หมดพอดีตอนตก)
- Dark Spear ("หอกม่วง") s1 ดาเมจ 20 -> 40
- ดาบ Gothic ("สกิลของหมู" — particle ชุด pig): ตีปกติ 15 -> 20 (W5 ใน build_weapons5 + BP/items/gothic.json) / s1 Regen II 5 -> 10 วิ CD 30 -> 20 /
  s2 Slowness I + Strength I 5 -> 10 วิ (CD 25 เดิม) / s3 CD 90 -> 60 / particle wave_* ค้างคืนเป็น 10 วิตาม zip (PARTICLE_TIME เลิกย่อ wave) /
  "เก็บช่องโล่ข้างตัว" = เหน็บเอวซ้ายแบบเดิม (ไม่แก้)
- lore.js (คำอธิบายสกิล) แก้ตามทั้ง 3 แพ็ก
- **ส่งต่อ**: No Animation = เขียนเฉพาะ skill_katana/axe/dagger/spear.js จาก build_noanim.build() + แก้ lore.js เฉพาะ 4 อาวุธเดิม
  (**ไม่ใช้ build_noanim --write** — มันจะเอา offhand_guard.js / lore ของอาวุธชุด 8 ต.ค. เข้าไปด้วย) + แพ็ก .mcaddon แบบเดียวกับ build_noanim (1.0.216) /
  ตู้ = ก๊อป 4 ไฟล์สกิล (เท่าแพ็กหลักทุกไบต์ก่อนแก้) + แก้ lore + merge_into_wardrobe.bump -> 1.0.47 + export_wardrobe
  (**ไม่ใช้ merge_into_wardrobe --write** — dry-run จะก๊อป 159 ไฟล์ รวมอาวุธชุดใหม่ 5 ชิ้นที่ผู้ใช้ยังไม่ให้เข้าตู้)
- สำรอง `_backup\balance_20261012-184501\` (N / W / NA / tools) / JSON 534 + JS ทั้ง 3 แพ็กผ่าน / .mcaddon แพ็กหลัก 1.0.46 (ผู้ใช้ขึ้นเอง) — ยังไม่ได้เทสในเกม

## 12 ต.ค. — แพ็กแยก "หอกม่วง Dark Spear อย่างเดียว" 2 แบบ (tools/build_spear_only.py)
ผู้ใช้: "แยกเอาแอดออนหอกม่วงออกมาเดียว ๆ ทั้งมีอนิเมชั่น กับไม่มีอนิเมชั่น ให้หน่อย เป็นอีกโฟลเดอร์นึงนะ ไม่รวมกับอันนั้น"
- ผลลัพธ์ `EpicFight - Dark Spear (หอกม่วง)\` = `มีอนิเมชั่น\` (จากแพ็กหลัก: BP + RP + .mcaddon) / `ไม่มีอนิเมชั่น\` (จาก Epic Fight - No Animation) / `อ่านก่อน.txt` (log)
  manifest ชื่อใหม่ + UUID ใหม่ทั้งหมด เวอร์ชันเท่าต้นทาง (1.0.46 / 1.0.216) / ต้นทางทั้งสองไม่แตะ / ไอเทมเดียวกัน mb:dark_spear -> ห้ามเปิดคู่กันหรือคู่ตัวหลัก
- แบบเดียวกับแพ็กเคียว (ยืมฟังก์ชันกลางของ build_scythe_only: prune_aliases / do_attachables / prune_clips / prune_assets — ตั้ง bso.OUT ฯลฯ ก่อนเรียก)
  ต่างจากเคียว: สคริปต์หอกคงไว้ (core / util / lore เหลือหอก / combo เหลือก้อน dark_spear (ไม้ 3 แทงพุ่ง) / skill_spear) + mb_input เหลือ spr_1..3 + mb_swing /
  ช่องตระกูลดาบ + คู่ _sp -> ช่องเดียวชี้คลิปหอก (54 ช่อง) / alias ตัด: skill อื่น, fx อื่น (คง fx_spear_* + fx_skill_10..12), คู่ _sc/_yk/_rg/_gs/_sh/_ln/_gt/_a/_d /
  RC เหลือ mb_player_spear + กิ่งโครงตัวตอนถือหอก / state ที่ตัด: ยกโล่ (arm), fx ของอาวุธอื่น
  ไม่มีอนิเมชั่น: input.js WEAPON = หอกอย่างเดียว / skill_sounds เหลือท่า 12 / ตัด scythe_combo, offhand_guard, demon_spell + สกิลอื่น
- ตรวจ: JSON / particle-เสียงที่สคริปต์เรียกต้องมีครบ / JS ทุกไฟล์ / (สำเนาเครื่องมือชี้ path ใหม่ ใน scratchpad) molang / bone / dupanim / fuzz / rcheck --solo /
  sim (ถืออาวุธอื่น = มือเปล่า): ที่ฟ้องเหลือแต่ฉาก N5 (สกิลขวาน/มีด — ไม่มีในแพ็กนี้) — ยังไม่ได้เทสในเกม
- ไม่ได้ใส่ rig: `spear-model.bbmodel` (โฟลเดอร์ Epic Fight) เก่า 2 ต.ค. path ท่าชี้ "EpicFight - Dark Spear/RP/..." (ชื่อโฟลเดอร์เดิม) + มีสกิลอาวุธอื่น — Save All จะทับท่าใหม่
- สร้างใหม่: ย้ายโฟลเดอร์เดิมลงถังขยะก่อน (สคริปต์ไม่ทับ) แล้ว `python tools\build_spear_only.py`

## 18 ต.ค. — ธนู Pink Bow (mb:bow) + หอก Lance ปาได้ + เสียงเบาลง + สกิล 2 กีตาร์ไม่ตามตัว (แพ็กหลักเท่านั้น)
ผู้ใช้: "จะเป็นอันหลักนะ" / "ทำอนิเมชั่นให้หน่อย จะมีธนูเป็นอันใหม่" + รายการสกิลธนู (แปะ) / "แยกส่วนกันแล้ว arrow กับ bow อยากให้มันยิงได้จริงด้วย" /
"spear ที่ไม่ใช่ dark spear ให้ปาได้เหมือน trident ใช้อนิเมชั่นของ trident เลย" / "เคียวกีต้า สกิลสอง particle ให้อยู่ตรงนั้นเลย (ไม่ตามตัว)" /
"เสียงอาวุธ yume_katana ลดลง 60%" / "ลดเสียงเคียวกีต้าลงมา 50%" / @Downloads\subncx_layers (1).bbmodel "อันนี้ธนู ทำให้ตำแหน่ง sec 1 ตรงกันกับ sec2"
ตอบคำถาม: ลูกธนูปกติ 20 = การยิงปกติ (ไม่ใช่สกิล 3) / ไม่ใช้ลูกธนูในกระเป๋า / หอกปา = ปักที่ตก เดินไปเก็บ / ธนูคลิกซ้ายไม่มีท่าตี
ไม่แตะ: ตู้เสื้อผ้า / No Animation / แพ็กแยกเคียว-หอกม่วง — สำรองก่อนเริ่ม `_backup\bow_lance_sound_20261018-202848\` (+ `lance_throw_20261018-205959`, `bow_20261018-213121`)
- **เสียง** (`tools\build_fx.py` ตาราง SOUNDS/ATTACK + `tools\patch_fx_quiet.py` ใหม่): คาตานะ Yume เสียงสกิล yk_s1..3 1.0 -> 0.4 + เสียงฟันปกติแยก id yk_kat1/yk_kat2_2/yk_kat3 (0.4/0.2/0.4) /
  กีตาร์ เสียงตีปกติแยก gt_* (เสียงขวาน 0.5 -> 0.25) + volume ใน skill_guitar.js ครึ่งเดียว — state fx_yk_1..3 / fx_gt_1..3 ใน mb_fx.ac.json
  (คาตานะ Onimaru / ดาบ Gothic / ขวาน ดังเท่าเดิม) / ลำดับรัน: build_fx.py -> patch_fx_quiet.py
- **กีตาร์สกิล 2**: จุด/ทิศจำไว้ตอนตัวโน้ตแรก ตัวโน้ต 5 ครั้งตกที่เดิม (ดาเมจด้วย) — skill_guitar.js
- **หอก Lance ปา** (`tools\build_lance_throw.py` + `BP\scripts\lance_throw.js` CFG): คลิกขวาค้าง >= 0.5 วิ ปล่อย = ปา (ความเร็ว 2.5 ดาเมจ 15) /
  ท่า = ท่าตรีศูลของแพ็ก สำเนา `Hold-Attack-Lance(-End)` ใน `animations\Lance-Throw-EpicFight.animation.json` (คีย์ bone หอกให้ชี้หน้าเหนือหัว — แก้ IK เทียบท่า)
  v.mb_trident นับ mb:lance / state stand_drawn มีทางเข้า trident_hold แล้ว (ตระกูลดาบยืน state นี้) / ยังยืนนิ่งเท่านั้นที่เห็นท่า (แบบตรีศูลของเกมในแพ็ก)
  บิน = mb:thrown_lance (runtime arrow, remove_on_hit, หมุนแบบ animation.arrow.move: ปลาย -z / ["-q.target_x_rotation","-q.target_y_rotation",0])
  ปัก = mb:lance_stuck (หุ่นนิ่ง property mb:yaw/mb:pitch -> ["pitch","yaw - q.body_y_rotation",0]) เจ้าของเข้าใกล้ 1.8 = ได้ไอเทมชิ้นเดิมคืน / 60 วิ = ไอเทมบนพื้น / creative ไม่เสียหอก
  ⚠ ไอเทมที่ปักจำในหน่วยความจำ (โหลดโลกใหม่ = ได้หอกใหม่ enchant หาย) / lore.js รองรับ intro + อาวุธไม่มีสกิลไม่ขึ้นแถบคูลดาวน์
- **ธนู**: ต้นทาง `bow + prompt\subncx_layers (1) - ต้นฉบับ.bbmodel` (สำเนา Downloads) -> `tools\bow_mirror_fix.py` -> `bow + prompt\bow-fixed.bbmodel`
  (sec1 = ภาพสะท้อน sec2 รอบ y 61: กลุ่ม bone -5° -> 0 / ประดับ -17.5 -> -20 / ปลาย 17.5 -> 12.5 / สาย -13.75 -> -11.65 + จุดเมช; ลาย/uuid ของ sec1 เดิม)
  `tools\bow_models.py` โครง (ชื่อใหม่ bow / bow_main / bow_riser / bow_up_* / bow_dn_* (limb, limb2, deco, tip, string) / bow_arrow — มุมกลุ่มเท่าไฟล์ผู้ใช้) ย่อ 0.25
  (สูง ~22 px) จุดจับ GRIP (-3,61,0) / ลูกพาดสาย 0.18 (แขนตัวคนสั้น ง้างสุด ~8 px) / ลูกที่ยิง 0.22
  `tools\bow_anims.py` (IK จาก weapons5_anims): bow_hand [90,0,90] ใต้ PRightArm2 (แขนยื่น = ธนูตั้ง ลูกชี้หน้า) > bow_grip (ข้อมือ) /
  ท่า `Bow-EpicFight.animation.json`: Bow-Aim (เลเยอร์แขน override 0 -> 0.6 ง้างสุด ค้าง; ไม่คีย์ PRoot/ขา = เดินไปง้างไปได้) / Bow-Aim-End 0.25 /
  Skill-Bow-1 (0 ยืน / 0.3 ง้าง / 0.45 ปล่อย / 0.85 ยืน) / Skill-Bow-2 (ย่อเข่าแบบ Crouch-Global + เอียงคันธนู 30°) — ปีก/สายแก้ให้สายไม่ยืด ลูกเลื่อนตามสาย /
  ลูกพาดสาย scale step 0.1 โผล่ / 0.45 หาย + RC part_visibility bow_arrow เฉพาะ v.mb_bow_aim หรือสกิล 28-29
  ท่าเดิน/ยืน/ตี = ชุดถือของทั่วไป (_g) แบบธนูของเกม / rig ทำท่า `EpicFight - YKatana - Scythe\bow-model.bbmodel` (ฐาน scythe-model ถอดเคียว ใส่ธนู, ท่าฝัง path — Save All เขียนกลับ)
  `tools\build_bow.py` (รันหลัง build_lance_throw): ไอเทม mb:bow "Pink Bow" (use_modifiers + food = กดค้าง) / attachable มือซ้าย = สะพายหลังเฉียง 35° (mb_bow_attach) /
  geometry mb_player_bow (39 bone) / particle mb:bow_* 11 ตัว (ลาย mb_bow_glow/_star/_streak + bolt_arcs_texture เดิม) / ลูก mb:bow_arrow/_blast/_stun (runtime arrow, หางผูกกับลูก) /
  entity: v.mb_hold_bow, v.mb_bow_aim, v.mb_eat ไม่นับธนู / arm layer hold_bw, end_bw / skill 28, 29 (mb:skill 0-29) / mb_input bw_1 (ย่อ+ตี), bw_2 (ย่อ+ค้าง) — ไม่มีสกิล 3 /
  offhand_guard + lore / ไฟล์ท่ามีแล้วไม่เขียนทับ / rig มีแล้วไม่ทับ (`--rig` สร้างใหม่)
  `BP\scripts\bow.js` CFG: ยิงปกติ 20 (ง้างสุด 12 tick = ดาเมจเต็ม / < 6 tick ไม่ยิง / ย่อตัว-ร่ายสกิลระหว่างง้าง = ยกเลิก) /
  สกิล 1 ระเบิด 18 รัศมี 6 รอบจุดโดน (ประกายทองชมพู + วงขยาย ~6 บล็อก) CD 2 / สกิล 2 สายฟ้า 8 + สตั้น 2 วิ แล้ว Slowness II ถึง 4 วิ (ม่วงชมพู) CD 2 / ปล่อยลูกวิ 0.45 ของคลิปสกิล
- ตรวจ: JSON 566 / JS ทุกไฟล์ / molang / bone / rcheck --solo / dupanim / fuzz / sim (เท่าเดิม) / atkcheck (Dark Spear + Lance 360° เดิม) / check.py 3 จุด vanilla /
  ตัวจำลอง @minecraft/server (scratchpad): ยิงปกติ 20 / ง้างสั้นไม่ยิง / ระเบิด / สตั้น+สโลว์ / คูลดาวน์ / ปาหอก-ปัก-เก็บคืน / ปาโดนม็อบ 15 — ทั้งตัวเดิมและตัวล็อกใน .mcaddon
  .mcaddon แพ็กใหม่ (1.0.47 ที่ผู้ใช้ขึ้นไว้) — **ยังไม่ได้เทสในเกม** (จุดเสี่ยง: ทิศหอก/ลูกธนูตอนบิน, ทิศหอกที่ปัก, itemStopUse ของไอเทม food)
- **(18 ต.ค. ค่ำ) ปรับธนูรอบ 2** — ผู้ใช้: "แก้สกินใน bbmodel ให้ใช้สกินคนอันนี้ทั้งหมด + แก้ลูกธนูให้ยาวขึ้นหน่อย เวลาง้างมันจะได้ดูดี"
  พบว่าผู้ใช้แก้ใน bow-model.bbmodel เอง: ขยายธนู ~2.15 เท่า / ย้าย pivot มือ [6,14,1] -> [6,13,-1] (Blockbench) / หมุนลูกพาดสายรอบก้าน 90 ([0,-90,90]) /
  เปิด-เซฟ mb_bow_arrow.geo.json (หมุนลูกที่ยิงรอบก้าน (x,y) -> (y,-x)) — ถามแล้ว: ขนาด "กลาง ๆ 1.5 เท่า" / สกินเฉพาะ bow-model.bbmodel
  -> bow_models.SCALE 0.25 -> 0.375 (สูง ~33 px) / HAND = [-6,13,-1] (พิกัดเกม ตามที่ผู้ใช้ย้าย) / ลูกธนู ARROW_LEN 0.30 (~18 px) ARROW_W 0.22 ทั้งลูกพาดสายและลูกที่ยิง /
  ARROW_ROT [0,90,90] + ลูกที่ยิงหมุน (x,y)->(y,-x) ตามผู้ใช้ / ท่าธนูทำใหม่ทั้ง 4 (`build_bow.py --anims` — ท่าเดิมยังไม่ถูกแก้ ตรวจแล้วเท่าไฟล์แพ็ก) ตรวจทุกเฟรมผ่าน /
  rig สร้างใหม่ (`--rig`, สำรองของผู้ใช้ใน `_backup\bow_20261018-220709\`) + สกินตัวคน `bow + prompt\skin.png` (ใส่ uv 0..64 ของ atlas) /
  mb_bow_arrow.geo.json ที่ผู้ใช้เซฟ สำรองที่ `_backup\bow_lance_sound_20261018-202848\user-saved\` / .mcaddon แพ็กใหม่ 1.0.47

## 19 ต.ค. — ธนู: ท่าเคลื่อนไหว + ตีแบบมือเปล่า + สกิล "ปาว ๆ" / โล่ Aegis: ย่อ = ยกโล่ (แพ็กหลักเท่านั้น)
ผู้ใช้: "ทำอันนี้ การเคลื่อนไหวให้หน่อย ส่วนตีธรรมดา ก็เอาตีของที่เป็นตีแบบไม่มีของที่มือ กับสกิลปาว ๆ ให้หน่อย อนิเมชั่นนะของธนู" +
"ให้โล่มันย่อกางโล่แทนกดคลิกขวา เพราะคนในโทรศัพท์จะเล่นยากเท่ากางโล่แบบกดหน้าจอค้าง" (Save All 22:12 ของผู้ใช้ = ท่าเท่าเดิมทุกตัว ตรวจแล้ว)
- **ธนู = มือเปล่า**: v.mb_global ไม่นับธนู -> ท่าตี / เวลาตี / ท่าโดนตี = ชุด _n (ต่อยมือเปล่า) / ไอเทมไม่มี damage = ต่อยแบบมือเปล่า
- **ท่าเคลื่อนไหว** (`tools\bow_moves.py`, ไฟล์ `RP\animations\Bow-Move-EpicFight.animation.json` 17 ท่า): สำเนาทุกท่าเคลื่อนไหวชุดมือเปล่า
  (Stand/Walk/Run/Crouch/Jump/swim + ท่าเริ่ม-จบ — ไม่รวมท่าโดนตี) ขา/ลำตัว/หัว/แขนซ้าย/เวลาคีย์เดิมทุกตัว เปลี่ยนแค่แขนขวาถือธนู:
  ไหล่ CARRY_R1 [-25,0,14] + ส่วนต่างจากท่ายืนเดิม x 0.5 (วิ่ง x 0.2 — กันปีกล่างจิ้มพื้น) / ศอก -28 / ว่ายน้ำไม่แก้ / ไม่คีย์ bow_grip (ทิศธนูตามมือ ไม่กระตุกตอนต่อย)
  ช่อง _n ของท่าเคลื่อนไหวใน mb_player_body.ac.json มีคู่ _bw (23 ช่อง: _n x (1 - v.mb_hold_bow) / _bw x v.mb_hold_bow) + alias mb.*_bw 17 ตัว
  ตรวจทุกเฟรม: ธนูไม่ชนขา/ตัว/หัว/พื้น
- **สกิลใหม่** (bow_moves.design_skills, เวลาปล่อยลูก 0.45 เท่าเดิม = bow.js CFG.s1.at/s2.at): สกิล 1 ย่อรวบแรง 0.15 -> กระโดดลอยง้างเงย 0.35 ->
  ปล่อย 0.45 (แขนดีด ตัวเอนหลัง) -> ลงย่อ 0.65 -> ยืน 0.85 / สกิล 2 ไถลคุกเข่า คันธนูนอนแนวราบ 0.2 -> ง้างสุด 0.4 -> ปล่อย 0.45 (ไถลถอย) -> ยืน 0.85
  ท่าเริ่ม-จบ = Stand-Bow / เตือนเหลือแค่ศอกซ้ายแตะลำตัว 0.4 px หลังปล่อย
- `build_bow.py --anims --rig` = ทำท่าธนู + ท่าเคลื่อนไหวใหม่ + rig ใหม่ (สำรอง `_backup\bow_20261019-004051\`) — rig มีท่า 21 ท่า (Save All เขียนกลับทั้ง 2 ไฟล์)
- **โล่ ย่อ = ยกโล่**: RP v.mb_shield_up = ถือโล่ && q.is_sneaking (ไม่ใช่ q.is_using_item แล้ว) / BP mb_input sh_block = ย่อ && ไม่กดค้าง && ไม่ตี && ไม่กระโดด
  ออกจาก state เมื่อ เลิกย่อ / กดค้าง / ตี / กระโดด -> default จับ sh_1..3 ได้ทันที (ระหว่างยกโล่ยังกดสกิลได้) / skill_shield.js: นับยกเมื่อ tag + ย่อ + ไม่ได้ร่ายสกิล
  ไม่ใส่ Slowness แล้ว (ย่อ = ช้าอยู่แล้ว — CFG.block.slowness null) / lore โล่ + intro "ยกโล่ ย่อตัวค้าง" / สำรอง `_backup\bow_lance_sound_20261018-202848\shield-sneak\`
  ⚠ build_weapons5.py ยังเขียนแบบกดค้าง (แทรกเฉพาะตอนไม่มี marker — รันซ้ำไม่ทับของใหม่)
- ตรวจ: JSON 567 / JS / molang / bone / rcheck / dupanim / fuzz / sim (เท่าเดิม) / check.py 3 จุด vanilla / ตัวจำลองสคริปต์: โล่ย่อ = Resistance V, เลิกย่อ = ถอด, ร่ายสกิล = ไม่ยก /
  ธนู+หอกเท่าเดิม / .mcaddon แพ็กใหม่ (1.0.48 ที่ผู้ใช้ขึ้น) — ยังไม่ได้เทสในเกม / รูปตัวอย่าง `_backup\_bow_anims\ตัวอย่างท่าธนู.png`
- **(19 ต.ค. ตี 2) สายธนู** — ผู้ใช้: "แก้ตรง bow_dn_string ให้หน่อย แค่ตรงนี้นะ ... ก็คือสาย" + @Downloads\subncx_layers (1).bbmodel "อันนี้นะ"
  ไฟล์ผู้ใช้ (01:51): ตัดปลายสายฝั่งปลายปีกสั้นลง ~2.5 หน่วยทั้งสองเส้น (cuboid สาย 4 จุด) + กลุ่มว่าง 'group' ใต้สายปีกบน -> สำเนาเป็นต้นทางใหม่
  (`bow + prompt\subncx_layers (1) - ต้นฉบับ.bbmodel`, ของเดิม `... ต้นฉบับ 18 ต.ค..bbmodel` / `bow-fixed 18 ต.ค..bbmodel`) / bow_mirror_fix + bow_models ข้ามกลุ่มว่าง
  -> build_bow.py (ไม่มี --anims/--rig): mb_player_bow.geo.json เปลี่ยนแค่ bow_up_string / bow_dn_string + mb_bow_attach (สะพายหลัง)
  -> `tools\bow_rig_strings.py` แก้ rig เฉพาะเมชสาย 2 ชิ้น (จุดเปลี่ยน 4/56 ต่อเส้น) ไม่สร้าง rig ใหม่ — rig มีงานผู้ใช้ที่ยังไม่ Save All:
  Bow-Aim + ท่าเคลื่อนไหวแก้แล้ว + ท่าใหม่ Damaged-first/Sec/third-Bow + เลื่อนธนูทั้งคัน x -1 (Blockbench) — สำรอง `_backup\bow_rig_strings_20261019-015735\`
  ⚠ ยังไม่ได้ทำ: การเลื่อนธนู 1 px ใน rig ไม่ถึงโมเดลในเกม (geometry มาจาก bow_models) / ท่าโดนตีธนู (Damaged-*-Bow) ยังไม่ผูกในเกม (state hurt ใช้ _n)
- **(19 ต.ค. เช้า) แยกสาย/วงกลม + particle ธนูของผู้ใช้ + จัดไฟล์** — ผู้ใช้ (รูป: สายตรงนี้ > cylinder / bone > cuboid):
  "มันจะมี สาย กับวงกลมมันต้องแยกโฟรเดอร์กัน ทั้งสองข้างเลย" + @Downloads\สกิล-20261018T220106Z-1-001.zip "อันนี้สกิล particle ของ สกิลกับยิง ธรรมดา" + "จัดไฟล์ให้หน่อย ... เป็นโฟลเดอร์"
  - สาย: ไฟล์ผู้ใช้ 05:52 = sec2 'สายตรงนี้' (วงกลม มุม 0) มีลูก 'bone' (ตัวสาย มุม ±11.65) -> bow_mirror_fix.py เพิ่ม `restructure()` (จัดกลุ่ม sec1 ตาม sec2) /
    bow_models `_role_names` ชั้น 5 = cord -> geometry: `bow_X_string` = วงกลม (มุม 0) > `bow_X_cord` = ตัวสาย (pivot เดียวกัน) / build_bow.py (ไม่มี flag)
    `tools\bow_rig_strings.py` (เขียนใหม่) แยกใน rig: กลุ่มสายมุม 0 + กลุ่มลูก bow_X_cord ใหม่ (มุมเดิม) เลื่อนตาม rig x -1 / ท่า 24 อันเท่าเดิม / รันซ้ำได้
    ท่าเดิมที่คีย์ bow_X_string (แกน z) ได้ผลเท่าเดิม (สายเป็นลูก) — วงกลมไม่เอียงตามสายแล้ว (ตามไฟล์ผู้ใช้) / bow_anims.bow_draw หมุน CORD + ปลายสายจากเมช cord (แก้บั๊กพิกัด)
    สำรอง rig `_backup\bow_rig_strings_20261019-060335\` (ก่อนแยก)
  - particle: `tools\patch_bow_fx.py` (สำเนา zip -> `bow + prompt\สกิล particle (ผู้ใช้) - ...zip`, zip ซ้อน Bows1-3) -> RP/particles/bow_s*.particle.json + textures/particle (9+9)
    Bows1 shadow:bow_s1_hit_* = ระเบิดสกิล 1 (bow.js blast แทน mb:bow_blast*) / Bows2 shadow:bow_s2_launch_* = สกิล 2 ตอนยิง (mb_fx state fx_skill_29 วิ 0.45) /
    Bows3 shadow:bow_s3_launch_* = ยิงปกติ (เลเยอร์แขน state ใหม่ end_bw_shot = ปล่อยหลังง้าง >= 0.3 วิ เล่น mb.fx_bow_shot) — คลิปใน `RP/animations/mb_bow_fx.animation.json`
    ชุดตอนยิงพุ่ง +z สูง 1.2 (กรอบตัว) -> ใส่ emitter_local_space position+rotation เพิ่ม (ที่เหลือเหมือนของผู้ใช้) / bow.js ไม่ปล่อย particle ตอนยิงปกติ/สกิล 2 แล้ว (สกิล 1 ยิง = แสงเดิม)
    particle เดิม mb:bow_shot_burst / stun_launch / blast* ยังอยู่ในแพ็ก (ไม่ได้ใช้) / หางลูก + โดนปกติ + โดนสตั้น = ของเดิม
  - จัดไฟล์: `จัดไฟล์ (ทางลัด)\` = ทางลัด .lnk 46 อัน 6 หมวด (rig ทำท่า / โมเดลต้นฉบับ / โมเดลไอเท็มในเกม / particle-เสียง-โจทย์ / แพ็ก / ไม่ใช้แล้ว) + `อ่านก่อน - สารบัญไฟล์.txt`
    ไม่ย้ายไฟล์จริง (rig อ้าง RP/animations แบบ relative + tools ชี้ path ตรง) / ดาบ Gothic ชี้โฟลเดอร์ (ชื่อไฟล์มีอีโมจิ WScript สร้างทางลัดไม่ได้)
  - ตรวจ: JSON 578 / JS / molang / bone / rcheck / dupanim / fuzz / sim / atkcheck (360° เดิม) / check.py 3 จุด vanilla / ตัวจำลอง: ระเบิดปล่อย shadow:bow_s1_* — ตัวเดิม + ตัวล็อก
    .mcaddon แพ็กใหม่ (1.0.48) — ยังไม่ได้เทสในเกม (จุดเสี่ยง: ทิศ particle ตอนยิง = ตามลำตัว ไม่เงยตามมุมเล็ง)
- **(19 ต.ค. ค่ำ) ธนู: ง้างเดินได้ / ย่อระหว่างง้าง / particle ยิงที่ธนู** — ผู้ใช้: "เวลามันง้างค้าง อยากให้ขามันเดินไม่ค้างด้วย" + "เวลาย่อแล้วง้างค้าง ...
  มันจะเป็นการใช้สกิล เปลี่ยนกดย่อแล้วใช้สกิลนั้นได้ไหม" + "particle ของยิงธรรมดา ... อยู่ใกล้เกิน ... อยู่บนหัว ไม่ได้อยู่ตรงธนู" + ขอแนวคิดท่าสกิล 1-2 (ตอบในแชท ยังไม่ทำ)
  - ขาค้าง = Bow-Aim ของผู้ใช้คีย์ PRoot (หันตัว 20 -> -52.5) + ขา + override -> `tools\patch_bow_aim.py`: คลิปใหม่ Bow-Aim-Walk (ตัด PRoot/ขา + มุม PRoot คูณเข้า PBody1
    — หัว/แขน/ธนูอยู่ใต้ PBody2 ในโครง EpicFight_body ตรวจ FK ตรง 0.00°) เขียนเพิ่มใน Bow-EpicFight.animation.json อย่างเดียว (ไม่ใส่ rig)
    เลเยอร์แขน hold_bw: `{mb.bow_aim: !v.mb_bw_mv}, {mb.bow_aim_walk: v.mb_bw_mv}` (weight 0 = ไม่เล่น แบบ sleeping/swimming ของเกม)
    v.mb_bw_mv = walk/run/sneak/air/ขี่/ว่าย / ทั้งสองคลิป anim_time_update = q.life_time - v.mb_sh (สลับกลางทางไม่ง้างใหม่) — ท่าเดินธนู PRoot = 0 อยู่แล้ว (กระโดด 20)
    ⚠ rig มีงานผู้ใช้ยังไม่ Save All (Bow-Aim-End / Skill-Bow-1 ต่างจากไฟล์ — ตรวจ 19 ต.ค.) / Save All จะเขียน Bow-Aim ทับ -> anim_time_update หาย (รัน patch_bow_aim ซ้ำ)
    แก้ Bow-Aim แล้วอยากให้ท่าเดินตาม: `python tools\patch_bow_aim.py --force` / รูป `_backup\_bow_anims\ง้างเดิน 19 ต.ค..png`
  - ย่อ: BP mb_input state bw_draw (กดค้างตอนไม่ย่อ อยู่จนปล่อย ไม่เข้า bw_2) / RP v.mb_bw_ds (จำว่าเริ่มกดตอนไม่ย่อ) แทน !q.is_sneaking ใน v.mb_bow_aim /
    end_bw_shot ไม่เช็กย่อ / bow.js: เริ่มกดตอนย่อ = ไม่ง้างทั้งรอบ, ย่อระหว่างง้างไม่ยกเลิก / lore: "ง้างแล้วย่อได้ เดินได้" + สกิล 2 "Sneak ก่อน + Hold"
  - particle: ราก player ในเกมอยู่ระดับตา (1.2 ของผู้ใช้ = เหนือหัว) -> `geometry.mb_bow_loc` (`models/entity/mb_bow_loc.geo.json` locator ล้วน แบบ mb_axe_loc)
    bone mb_bw_fx (ไม่มีแม่/ท่า) locator mb_bw_shot = ปลายลูกตอน Bow-Aim ง้างสุด [1.23, 22.6, -26.8] / mb_bw_s2 = Skill-Bow-2 วิ 0.45 / rotation [0,180,0] (+z = หน้า)
    RC controller.render.mb_bow_loc (ถือธนู ไม่ใช่มุมมองที่ 1) / สำเนา particle Bows2/3 ตัดความสูง 1.2 ออก (`drop_height`) / ⚠ ถ้าพุ่งถอยหลังในเกม: LOC_ROT = (0,0,0)
  - ตรวจ: JSON 579 / JS / molang / bone / rcheck (mb_bow_loc ok) / dupanim / fuzz / sim / atkcheck (360° เดิม) / check.py 3 จุด vanilla /
    ตัวจำลอง: ง้างแล้วย่อ = ยิง / ย่อก่อนกดค้าง = ไม่ยิงปกติ / ง้างปกติ = ยิง — ตัวเดิม + ตัวล็อก / .mcaddon 1.0.49 — ยังไม่ได้เทสในเกม
- **(19 ต.ค. ดึก) หอกปา + ปุ่มธนู** — ผู้ใช้: "hitbox ของหอกที่ปามันเล็กไปหน่อย แล้วก็ระยะเวลาการหายมันเร็วไป ทำให้มันเหมือน trident เลย ปาไปแล้วก็ให้มันปักอยู่ตรงนั้น"
  + "เวลาย่อแล้วง้างยิงได้ แล้วก็สกิล 2 ก็เปลี่ยนเป็น ย่อแล้วกระโดดแทน จะได้ไม่ทับกัน ที่เป็นธนูนะ"
  - หอก: thrown_lance collision_box 0.25 -> 0.5 (`tools\build_lance_throw.py` build_entities) + lance_throw.js ตรวจตามแนวบินเองทุก tick
    (sweep: ตัวที่มีเลือดห่างแนวบิน prev->now ถึงแกนตัวเท้า-หัว <= CFG.hitRadius 0.8 = โดน, ไม่นับเจ้าของ/ไอเทม/ลูกธนู/หอก/armor stand) /
    CFG.dropAfter 0 = ปักค้างไม่หาย (เดิม 60 วิ กลายเป็นไอเทม) / โหมดสร้างสรรค์ก็ปักค้าง (เดิมหายเองใน 3 วิ) เดินไปเก็บ = หาย ไม่ได้หอกเพิ่ม
  - ธนู: `tools\patch_bow_aim.py` (swap รุ่นเดิม/รุ่นกลาง) BP bw_2 = ย่อ + กระโดด (ออกเมื่อ !q.is_jumping) / bw_draw = กดค้าง (ย่อก็ได้) /
    RP v.mb_bow_aim ไม่เช็กย่อ (v.mb_bw_ds เลิกใช้) / bow.js ย่ออยู่ก็ง้างยิงได้ / lore: "ย่อง้างได้ เดินได้" + สกิล 2 Sneak + Jump
    (ข้อ "ย่อก่อนกดค้าง = สกิล 2" ของรอบค่ำ ยกเลิกแล้ว)
  - ตรวจ: JSON 579 / JS / molang / bone / rcheck / dupanim / fuzz / sim / atkcheck (360° เดิม 2) / check.py 3 จุด vanilla /
    ตัวจำลอง: หอกโดนม็อบห่างแนวบิน 0.7 (ห่าง 3 ไม่โดน) / ปัก 5 นาทีไม่หาย / สร้างสรรค์ปักค้าง-เก็บได้ / ธนูย่อก่อน-ระหว่าง-ไม่ย่อ = ยิงทุกแบบ — ตัวเดิม + ตัวล็อก
    .mcaddon 1.0.51 — ยังไม่ได้เทสในเกม
- **(19 ต.ค. ดึก 2) ลูกธนูจาก rig + เสียงสกิล snow** — ผู้ใช้: "ปรับ uv ลูกธนูให้หน่อย ผมไปเปลี่ยนอันให้ ก็ทำโมเดลตรงก้านให้ยาวขึ้น" +
  @Downloads\รวมเสียงทุกอย่างในงานsnow "แก้เสียงของอาวุธพวกนี้ให้หน่อย แล้วก็ปรับให้ลดเสียงครึ่งนึง" + "บอกจังหวะเป็นวิ ... จะทำอนิเมชั่นสกิลใหม่" (ตอบในแชท)
  - ลูกธนู: ผู้ใช้วางเมชลูกจากไฟล์ต้นฉบับใน rig (uv ลาย 2048 -> ใน rig เพี้ยน) + ก้านยาว 18.4 -> 21.6 px + ปลอกย้ายกลางก้าน / กลุ่ม bow_arrow ใน rig
    อยู่ถอยหลัง 8 px จากในเกม (มีมาก่อนแล้ว — ใน rig ก้นลูกถึงคางตอนง้างสุด / ในเกมลูกยื่นไปหน้า) ->
    `bow_models.rig_arrow()` อ่านลูกจาก rig (หักการเลื่อนทั้งคัน x -1 ด้วยกลุ่ม bow_riser / uv อ่านได้ทั้งแบบลาย 2048 และ atlas) ->
    bow_anims.player_bones (ARROW_FROM_RIG) + ลูกที่ยิง mb_bow_arrow (build_bow) = เมชเดียวกัน (ยาว 21.6 ไม่ย่อซ้ำ) / `tools\bow_rig_arrow_uv.py` แก้ uv ใน rig
    เป็น atlas (u 128 + u/16, v/16) แตะแค่ uv — สำรอง `_backup\bow_rig_arrow_uv_20261019-212903\` / locator mb_bw_shot ย้ายตามปลายลูก (patch_bow_fx)
    Save All ของผู้ใช้ (21:03) แก้ Bow-Aim (คีย์ลูกตอนพาดสาย) -> patch_bow_aim --force ทำ Bow-Aim-Walk ใหม่ + anim_time_update กลับ
  - เสียง: สำเนา `weapons5 + prompt\เสียง snow 19 ต.ค\` -> `Sound\snow\` (ascii) / build_fx SOUNDS gs_s1-3 (ดาบหมู=Gothic) gt_s1-3 (เคียวกีต้า)
    sh_s1-3 + sh_boom (โล่แดง=Aegis) ดัง 0.5 / SKILL 19-27 เล่นตั้งแต่วิ 0 (โล่ s3 ระเบิดวิ 5.0 = CFG.s3.explodeAt) / patch_fx_spear SPEAR_SKILLS + 19-27
    sfx เสียงเกมในสกิลทั้ง 9 ตัวเอาออก (เหลือเสียงกันของโล่ตอนยก) / ไฟล์ ดาบหมู s2 เบามาก (peak -28 dBFS) / โล่ s2, s3 ยาว 16 วิ (ท่าตอนนี้ 2 / 5.5)
    จุดดังในไฟล์: `weapons5 + prompt\เสียง snow 19 ต.ค\จังหวะเสียงสกิล (วินาที).png` — ผู้ใช้จะทำท่าสกิลใหม่ -> แก้ CFG เวลาในสคริปต์ตามท่า
  - ตรวจ: JSON 579 / JS / molang / bone / rcheck / dupanim / fuzz / sim / atkcheck (360° เดิม 2) / check.py 3 จุด vanilla / ไฟล์เสียงครบ /
    ตัวจำลอง: สกิล 9 ตัว (ดาเมจ/particle ครบ ไม่มี sfx เกม) + ธนู + หอก — ตัวเดิม + ตัวล็อก / .mcaddon 1.0.51 — ยังไม่ได้เทสในเกม
- **(19 ต.ค. ดึก 3) กีตาร์ท่าใหม่ + particle ขาว / หอกไม่หาย / ช่องท่าย่อ-เดินง้าง** — ผู้ใช้ทำท่าสกิลกีตาร์ใหม่เสร็จ (guitar-model.bbmodel 23:20)
  - กีตาร์ตัวที่ 2 = กลุ่ม "bone" ใต้ PBody1 ใน rig (ดีดในสกิล 2-3) -> build_weapons5.build_geometry (rig_extra_bones — ตรวจสูตรด้วยกีตาร์ในมือ 792/792)
    + PART_VIS guitar: bone โชว์เฉพาะ `v.mb_in_skill && (v.mb_skill_cur == 20.0 || 21.0)` (ผู้ใช้: "ปิดให้ไม่เห็น ยกเว้นสกิล 2 3") — อาวุธอื่นไม่เปลี่ยน
  - ท่าใหม่: สกิล 1 (2.0) หมุนตัว 0.2-0.8 ตวัด 0.7 / สกิล 2 (5.45) ยืนดีด 5 ครั้ง / สกิล 3 (4.45) หันหน้า (PRoot 85->5) ดีด 4 ครั้ง — ดีดลงสุด 0.35 + ทุก 1 วิ
    skill_guitar.js: s1 swirlAt 0.2 / at 0.7 / s2-s3 at 0.35 every 1.0 + ล็อกอยู่กับที่จนจบท่า (เดิมปลดหลังจังหวะแรก) / ac v.mb_len 20 = 5.45, 21 = 4.45
  - particle ขาว `tools\build_guitar_fx.py` (ลาย mb_bow_glow/star/streak): s1 mb:gt_s1_swirl + mist (0.2 รอบตัว) / dust + glint (ตอนฟาด) /
    s2 mb:gt_aura_ring + rise + flash ทุกจังหวะ ที่จุดเดิม / s3 mb:gt_aura_flash + wave + cone ไปทางที่หันตอนดีดแต่ละครั้ง (dir_x/dir_z) — เพิ่มจาก shadow:riff_*
  - หอก: "ทำไมมันหายไปเร็วจัง" -> สงสัย event ชนอ่านตัวหอกไม่ได้ (remove_on_hit ลบก่อน) เดิมลูป 4 tick คืนเข้ากระเป๋า = เหมือนหาย ->
    lance_throw.js ลูปทุก tick: หอกหายระหว่างบินโดยไม่ผ่าน event = plantLost (ยิงเส้นจากตำแหน่ง/ความเร็วล่าสุดหาบล็อก แล้วปัก) / ลูป 4 tick คืนเฉพาะบินนานเกิน
  - ธนู: ผู้ใช้ "จะทำอนิเมชั่นส่วนเวลาย่อแล้วง้างยิง กับเดินแล้วง้างยิง ตรงนี้ทำมาใส่ให้หน่อย" -> patch_bow_aim: Bow-Aim-Crouch (ตั้งต้น = สำเนา Walk)
    + patch_rig ใส่ Walk / Crouch ลง bow-model.bbmodel (path ไฟล์ท่าเดียวกัน) + anim_time_update 3 ท่าใน rig / เลเยอร์แขน hold_bw: ยืน Bow-Aim /
    ขยับไม่ย่อ Walk / ย่อ (v.mb_sneak) Crouch — สำรอง rig `_backup\bow_rig_aim_20261019-233825\` / patch_anim เติม anim_time_update คืนทุกครั้ง (Save All ลบ)
  - เสียงสกิล snow: ทำแล้วรอบก่อน (s1-s3 = สกิล 1-3 ตามลำดับ ผู้ใช้ยืนยัน) / ดาบ Gothic + โล่ ผู้ใช้จะทำท่าสกิลใหม่ตามจังหวะเสียง (ยังไม่ได้ปรับเวลาในสคริปต์)
  - ตรวจ: JSON 588 / JS / molang / bone / rcheck / dupanim / fuzz / sim / atkcheck (360° เดิม 2) / check.py 3 จุด vanilla / particle ที่สคริปต์เรียกมีครบ /
    ตัวจำลอง: หอกหายตอนบิน -> ปัก / กีตาร์จังหวะ 0.2-0.7, 0.35+1 / สกิล 9 ตัว / ธนู — ตัวเดิม + ตัวล็อก / .mcaddon (manifest 1.0.51 ยังไม่ขึ้น) — ยังไม่ได้เทสในเกม
- **(20 ต.ค.) หอกปา / กีตาร์เสียงเดิม / Gothic s2 ดังขึ้น** — ผู้ใช้: "ทำไม spear ปาออกไปแล้วมันจมดินไปลึกจัง แล้วก็เวลาถือทำไมถือไม่ตรงกับอนิเมชั่นที่ทำ
  ตอนปาหอกให้มีอนิเมชั่นการเดินด้วย ก็ตอนปาให้ขยับแค่แขน ส่วนอื่นก็ท่าอนิเมชั่นทั่วไปของหอกปา" + "กีต้า เอาเสียงเดิมกลับมา" + "ดาบ gothic สกิล 2 เพิ่มเสียงหน่อย"
  - หอกง้างปา: เดิม state trident_hold (ทั้งตัว) เข้าได้แค่ตอนยืน เดินแล้วหลุดไปท่าเดิน -> `tools\patch_lance_arm.py`: คลิป Hold-Attack-Lance-Arm / -End-Arm
    (แขนสองข้าง + bone หอก override ใน Lance-Throw-EpicFight) เล่นในเลเยอร์แขน hold_ln / end_ln (v.mb_ln_aim / ปล่อยหลังง้าง >= 0.5) /
    trident_hold ไม่นับหอก Lance แล้ว (3 ทางเข้า) — ทิศหอกตอนเดิน/ยืนเบี้ยว 18-32° จากท่าเดิม (ตัวเป็นท่าทั่วไปตามที่ผู้ใช้สั่ง) / รูป `_backup\_lance_throw\`
  - หอกจม: ตรวจทิศกับโมเดลลูกธนูของเกม (C:\XboxGames\Minecraft for Windows\Content\data\resource_packs\vanilla\__brarchive\models\entity.brarchive
    geometry.arrow หัว -z / animation.arrow.move [-target_x, -target_y]) = สูตรตอนบิน + ตอนปักตรงกัน จำลองแล้วจมแค่ปลาย ->
    สงสัยตำแหน่งชนจาก event เลยเข้าไปในพื้น -> lance_throw.js surfaceAt: ยิงเส้นจากตำแหน่ง tick ก่อนชนตามทิศ hitVector หาผิวบล็อก + ถอย CFG.embed 0.06
    (ไกลจากจุด event เกิน 2.5 = ใช้จุด event) ใช้ทั้ง projectileHitBlock และ plantLost
  - กีตาร์: เอาเสียงชุด snow ออก (build_fx SOUNDS gt_s1-3 ลบ / SKILL 19-21 = [] / alias mb_gt_s1-3 ใน entity ลบ / ไฟล์ guitar_s*.ogg ลงถังขยะ)
    + sfx โน้ตเดิมกลับมาใน skill_guitar.js (ดังครึ่งเดียว แบบ 18 ต.ค.) ตรงจังหวะท่าใหม่
  - Gothic s2: `Sound\snow\gothic_s2_boost.ogg` = ต้นฉบับ +12 dB (ffmpeg volume=12dB libvorbis q6: peak -27 -> -15.5 / เฉลี่ย -41 -> -29) ดัง 0.5 เท่าเดิม
  - ข้อสังเกต (ยังไม่แก้): particle สกิล 3 Gothic shadow:pact_rim/web/cross/pigs อายุ particle 45 วิ (emitter 10) — วงค้าง 45 วิ ทั้งที่สกิล 10 วิ
  - ตรวจ: JSON 588 / JS / molang / bone / rcheck / dupanim / fuzz / sim / atkcheck (360° เดิม 2) / check.py 3 จุด vanilla / เสียงครบ ไม่มี alias ค้าง /
    ตัวจำลอง: หอกปักที่ผิว (event ส่ง y 63.2 -> ปัก 64.03) / หอกหายตอนบิน -> ปัก / สกิล 9 ตัว (กีตาร์มีเสียงโน้ต) — ตัวเดิม + ตัวล็อก / .mcaddon 1.0.53 — ยังไม่ได้เทสในเกม
- **(20 ต.ค. เช้า) ทุกสกิลต้องเล่นท่าจบ** — ผู้ใช้: "ให้ทุก ๆ สกิลของอาวุธทั้งหมด ต้องให้เล่นอนิเมชั่นให้จบก่อนถึงจะใช้สกิลต่อไปได้
  ส่วนสกิล 1 2 3 ให้เล่นอนิเมชั่นให้จบก่อนถึงจะขยับได้"
  - core.js cast(): สกิลที่มีท่า (variant) ค้างสถานะร่าย (casting = กดสกิลอื่นไม่ได้ ไม่กินคูลดาวน์) + ล็อกเดิน จนครบความยาวท่า
    SKILL_LEN (`BP/scripts/skill_len.js` สร้างโดย `tools\build_skill_len.py` จากโซ่ v.mb_len ใน mb_player_body.ac.json = ตัวเดียวกับฝั่ง RP)
    — เนื้อสกิลที่ทำต่อหลังท่าจบ (detach) ทำต่อเหมือนเดิม / ล็อกเดินทุกสกิลรวมขวานสกิล 1-2 (เดิม lock: false ให้เดินได้ตาม docx)
    ⚠ แก้ความยาวท่าสกิล (ac_chain.patch_skill_lens) แล้วต้องรัน build_skill_len.py ใหม่ด้วย
  - ตรวจ: JS / molang / fuzz / sim / ตัวจำลองทุกสกิล 26 ตัว: ร่ายค้างจนครบท่า (axe2 ~2.35 เพราะเนื้อสกิลยาวกว่าท่า) ล็อกตลอด ปลดหลังจบ
    — ตัวเดิม + ตัวล็อก / .mcaddon 1.0.53 — ยังไม่ได้เทสในเกม

## ⚠ 20 ต.ค. — แพ็กหลักแยกโฟลเดอร์ย่อยตามอาวุธแล้ว (RP / BP)
ผู้ใช้: "แยกไฟล์แยกเป็นโฟลเดอร์ให้หน่อย แยกเป็นหมวดหมู่ไว้ทั้ง rp bp" -> เลือก "แยกตามอาวุธ" + ยืนยันปิด Blockbench ก่อนย้าย
- กฎเดียว: `tools\packpaths.py` (cat_rel) — ลูกตรงของ RP/animations, models/entity, particles, textures/particle, sounds/mb, attachables, entity /
  BP/entities, items, scripts -> <โฟลเดอร์>/<หมวด>/<ไฟล์> หมวด: core katana axe dagger spear ykatana scythe guitar gothic shield reigirisu lance bow
  demon_spell items wardrobe / attachables: weapons + items (mb_item_*) / BP/items/weapons / BP/scripts/skills (skill_*.js bow lance_throw demon_spell)
  ไม่ย้าย: animation_controllers render_controllers textures/attachables textures/items textures/entity item_texture.json sound_definitions.json texts ui
  Skill-EpicFight.animation.json (สกิลหลายอาวุธ) อยู่ animations/core / สรุปให้ผู้ใช้: `EpicFight - YKatana - Scythe\โครงสร้างโฟลเดอร์ RP-BP.txt`
- ย้าย: `tools\reorg_pack.py --apply` (ย้าย 739 ไฟล์ -> 67 โฟลเดอร์ / แก้ path ลาย particle 149 ไฟล์ / เสียง 46 / import สคริปต์ 30 / path ท่าใน rig 8 ตัว)
  สำรองก่อนย้าย `_backup\reorg_20261020-031258\` (RP BP + rig) / tools ก่อนแก้ `_backup\reorg_tools_20261020-031345\`
  `reorg_pack.normalize()` = pack_mcaddon.py เรียกก่อนแพ็กทุกครั้ง: tool รุ่นเก่าเขียนไฟล์ไว้ชั้นบน -> ย้ายเข้าหมวด + แก้ path ให้
- tools: นิยาม PACK / RP / BP ห่อด้วย `_pp.pack_path(...)` (Path — `RP / "animations/X"` ชี้ที่ใหม่เอง + `.glob("*.json")` ในโฟลเดอร์ที่แยก = ค้นลึก)
  หรือ `_pp.pack_str(...)` (tools ที่ต่อ str ด้วย +) / ลายใน build_bow (GLOW...) + เสียงใน build_fx/build_dark_spear ใช้ `_pp.ref_texture` / `_pp.ref_sound`
  patch_bow_fx แก้ path ลายในสำเนา particle / main.js anchor ใน build_bow, build_lance_throw, add_demon_spell, build_dark_spear, build_weapons5, build_yume = ./skills/...
  ตัวตรวจ JS (molangcheck bonecheck dupanim atkcheck rcheck) ไล่โฟลเดอร์ย่อยแล้ว (walkJson) / entity ผู้เล่นอยู่ `RP\entity\core\player.entity.json`
  รันซ้ำบนโครงใหม่แล้วไม่เปลี่ยนอะไร: build_bow build_fx patch_bow_fx patch_bow_aim patch_lance_arm build_guitar_fx build_skill_len patch_fx_spear
  ⚠ ยังไม่ได้ปรับ (แพ็กแยกรุ่นเก่า — แก้ก่อนใช้): build_spear_only / build_scythe_only (ไล่ BP/scripts ชั้นเดียว) / export_wardrobe /
    build_noanim แก้แค่คืน import "../" -> "./" ตอนคัดลอกสคริปต์ (ยังไม่ได้ลองรัน) / ไฟล์ที่ tools รุ่นเก่าแตกจาก zip (build_weapons5 build_yume
    build_dark_spear) เขียน path ลายแบบเดิม -> normalize ตอนแพ็กแก้ให้
- ตรวจ: JSON 588 / JS 18 (11 ใน skills/) / molang / bone / dupanim / fuzz / sim / rcheck / atkcheck (360° เดิม 2) / check.py (attachable 307 — 3 จุด vanilla) /
  path ลาย/เสียงที่อ้างมีไฟล์ครบ / ตัวจำลอง: ทุกชุดทดสอบเดิม + ล็อกสกิลจนท่าจบ 26 ตัว — โครงใหม่ + ตัวล็อกใน .mcaddon / .mcaddon 1.0.53 — ยังไม่ได้เทสในเกม

## 20 ต.ค. บ่าย — หอก Lance ปักแบบตรีศูล / ดึงท่า Gothic จาก rig / เสียงกีตาร์สกิล 2-3
ผู้ใช้: "ทำไมเวลาปาแล้วมันแปลก ๆ ปาแล้วจมดิน แล้วก็มันไม่ตกตามเหมือน trident เวลาโดนพื้นมันจะปัก /
  อนิเมชั่นบางส่วนที่ผมทำแล้วใน bbmodel มันไม่มาด้วย เอามาให้หน่อย ของ glotic / ปรับแต่งเสียงของสกิล 2 3 ของกีต้า"
- หอก Lance (`tools\build_lance_throw.py` build_entities + `BP\scripts\skills\lance_throw.js`): เทียบ minecraft:thrown_trident ของเกม
  (BP vanilla `__brarchive\entities.brarchive`: gravity 0.1, stick_in_ground shake 0, liquid_inertia 0.99, ไม่มี bandwidth optimization)
  -> thrown_lance: remove_on_hit -> stick_in_ground (เกมหยุดหอกที่ผิวบล็อกเอง) / gravity 0.05 -> 0.1 / liquid_inertia 0.6 -> 0.99 /
     hit_ground_sound item.trident.hit_ground / เอา conditional_bandwidth_optimization ออก (max_dropped_ticks 7 = เครื่องเล่นเดาทางบินต่อจนจมพื้น)
  -> สคริปต์: ชนบล็อก = จำทิศไว้ (landing) ครบ CFG.swapDelay 3 tick -> mb:lance_stuck ตรงตำแหน่งที่เกมปักไว้ (ห่างจุดที่หาเอง >= 1.5 = ใช้จุดที่หาเอง)
     โดนตัว (ตรวจตามแนวบินเอง / event): ดาเมจ แล้วเสกหอกบินใหม่ข้างหน้าเป้า CFG.bounceBack 0.75 shoot เบา ๆ (bounceVel) ตกลงปักพื้นเอง (dropped = ไม่ดาเมจซ้ำ)
     ตรงที่เด้งมีบล็อก = ปักพื้นใต้แบบเดิม / หอกค้างไม่ขยับ CFG.stall 10 tick = ปักพื้นใต้หอก / event ชนคนปาเอง = ไม่นับ
  สูตรทิศหอกปัก ["pitch", "yaw - q.body_y_rotation", 0] ตรวจกับของเกมแล้ว: หัวผู้เล่นก้ม = x บวก (หน้า -z ลง) / ลูกธนู -q.target_x (pitch ลูกธนูบวก = ขึ้น)
     ปลาย geometry.arrow อยู่ -z (ฝาท้ายที่ z 12) — ตรงกับที่ใช้ / ⚠ ช่วง 3 tick ที่ลูกธนูปักอยู่ ถ้าผู้เล่นเหยียบทันทีอาจได้ลูกธนูของเกม (ยังไม่ได้เทส)
  ไม่ได้รัน main() ของ build_lance_throw (patch_ac จะเติมทางเข้า trident_hold ซ้ำ เพราะ patch_lance_arm แก้เงื่อนไขไปแล้ว) — รันเฉพาะ build_entities()
  สำรอง `_backup\lance_stick_20261020-141007\` + `_backup\lance_throw_20261020-141147\`
- ท่า Gothic: tool ใหม่ `tools\import_rig_anims.py <rig> [คลิป...] [--apply]` (เทียบคลิปใน rig กับไฟล์ / แทนเฉพาะข้อความคลิปนั้น คลิปอื่นไม่เปลี่ยน / สำรอง)
  ผู้ใช้เซฟ gothic-model.bbmodel 02:59 แต่ไม่ได้ Save Animation ตั้งแต่ 10 ต.ค. -> ดึง Run-Gothic (จังหวะใหม่) Walk-Start-Gothic (ซ่อน gothicsword)
  Crouch-Walk-Gothic (PRoot) Skill-Gothic-3 (ท่าใหม่: เข้าท่าที่ 0.3-0.5 แล้วค้าง / gothicsword scale 0 = ดาบเล่มที่ 2 ไม่โผล่ในสกิล 3 ตามที่ rig ตั้ง)
  ไม่ดึง Skill-Gothic-1: ใน rig มีคีย์แค่ 0.0 = ท่ายืน (เหมือนเริ่มทำใหม่) — ดึงแล้วสกิล 1 จะไม่มีท่า / ความยาวท่าเท่าเดิม (skill_len ไม่เปลี่ยน)
  สำรอง `_backup\import_rig_anims_20261020-141603\`
- เสียงกีตาร์ (`skill_guitar.js` soundS2 / soundS3 / RIFF_S2 / CHORD_S3): ยังเป็นเสียงโน้ตของเกม แต่ pitch ตรงครึ่งเสียง note block (NOTE(n) = 2^((n-12)/12))
  สกิล 2: เบสราก + คู่ 5 + note.bd + note.bassattack (หน่วง 1 tick) ไล่ A A C D A สูง / จังหวะ 5 เพิ่มเบสต่ำ + snare
  สกิล 3: เบสราก + กวาดคอร์ด note.guitar 3 ตัวห่าง 1 tick (Am F C G) + note.hat / คลื่นสุดท้าย + note.chime / ดังไม่เกิน 0.45 / สำรอง `_backup\guitar_sound_20261020-141651\`
- ตรวจ: JSON 588 / JS 18 / molang / bone / dupanim / fuzz / sim / rcheck / atkcheck (360° เดิม 2) / check.py (3 จุด vanilla) /
  ตัวจำลอง: หอก (ปักพื้นหลัง 3 tick, เด้งตกหลังโดนตัว, ค้าง, ชนตัวเอง, เก็บคืน) / ล็อกสกิล / ธนู / เสียงกีตาร์ตามจังหวะ / .mcaddon 1.0.55 — ยังไม่ได้เทสในเกม

## 21 ต.ค. — ดาบหมู (Gothic) ท่าใหม่ + particle ใหม่ / กีตาร์ตีไม้ 3 หมุนตัว + ลมตามเคียว / ธนูง้าง Start-End
ผู้ใช้: "@drive-download-20261020T190811Z-1-001.zip ทำดาบหมูเสร็จแล้ว skill 1 3 ... ต้องปรับ particle ใหม่ ... ทำอนิเมชั่นใหม่แค่บางอัน /
  ตีครั้งที่ 3 ของกีต้า ... particle ลมตามเคียว แบบเป็นฟันเร็ว ๆ ... เอาแบบที่เป็นทุบเหมือนขวานในกีต้าออก ให้ทำดาเมจแบบรอบ ๆ" +
  (กลางงาน) "ในธนู ที่เป็น ย่อ เดิน ย่อ-เดิน อะ ผมต้องทำแบบ start end เหมือนที่เคยทำมา"
- สำรองก่อนเริ่ม `_backup\pig_guitar3_20261021-021335\` (RP BP + attack_timing.json + tools) / zip คัดลอกไป scratchpad ก่อนแตก (ไฟล์ใน Downloads ไม่แตะ)
- ท่าจาก rig: `tools\import_rig_anims.py gothic-model.bbmodel --apply` (ผู้ใช้ลบกลุ่ม gothicsword ออกจาก rig -> ทุกคลิปไม่มีคีย์ gothicsword แล้ว)
  + guitar-model (Normal-Attack-Guitar-End-3 0.35 -> 0.31) / Skill-Gothic-1 ท่าใหม่ ผู้ใช้ Save ลงไฟล์เองแล้ว / ตรงกับ rig ครบทั้งสองตัว
  ดาบเล่มที่ 2 (gothicsword) ซ่อนตลอด: mb_player.rc.json part_visibility "0.0" + build_weapons5.py PART_VIS (bone ยังอยู่ใน geometry ไม่มีเมช)
- particle ดาบหมู: tool ใหม่ `tools\install_particles.py <โฟลเดอร์> [--rename a=b] [--time a=วิ] [--apply]` (หมวด/path ลายตาม packpaths / ชื่อชน = หยุด)
  สกิล 1 (s1pig): shadow:xfount_circle / xfount_pig / xfount_orbit (ไฟล์ผู้ใช้ชื่อ rakugetsu_orbit ชนกับของคาตานะ Yume -> --rename) ค้าง 8.4 วิ
    packpaths FX_RULES gothic + "xfount_" / skill_gothic.js สกิล 1 ใช้ชุดนี้แทน pink_* (ไฟล์ pink_* ยังอยู่ในแพ็ก ไม่ได้ใช้)
  สกิล 3 (s3pig): pact_* ชุดใหม่ (ไพ่ 10 / โดม 10.6 / ละออง หมู วงกว้างขึ้น + ลาย pact_motes ใหม่) active_time 45 -> 10 เท่าเดิม / CFG.s3.at 0.5 -> 0.35 (ท่าใหม่นิ่ง 0.35)
- กีตาร์ไม้ 3 (ท่าใหม่ของผู้ใช้: หมุนตัว ~505° ใน 0.05-0.4 คลิป 0.4 — วัด FK ใบเคียววนรัศมี 2.1-2.8 สูง 0.6-1.0 ตามเข็มนาฬิกา ~1600°/วิ):
  combo.js: slam (ฟาดพื้นแบบขวาน) -> spin { at 0.2, damage 20 (= ตีธรรมดา), radius 3.2, height 2.5, knock 0.35/0.15 } ทุกตัวรอบตัว (ขวานยังเป็น slam)
  attack_timing.json กีตาร์ ไม้ 3 len/skip 0.9/0.45 -> 0.4/0.4 (หมุนจบก่อนต่อ) / เก็บท่า 0.2917 -> 0.31 -> apply_attack_timing.py (AC + combo + atkcheck)
  build_fx.py: gt 3 เสียง 0.05 gt_slish2 / 0.22 gt_slish3 (เอา gt_hand ทุบออก) / particle แทนฝุ่น mb_axe_hit3: mb_gt_wind_arc + _streak (mb_gt_core 0.05)
    + _trail (mb_gt_tip 0.05 / 0.15 / 0.25) + _gust (mb_gt_core 0.3) / PARTICLE_MAP + ensure_map_lines particle_effects (เดิมโหมดไม่มีเครื่องหมายไม่เติม)
    mb_fx.ac.json (ของ build_player — แก้มือ) fx_gt_3 ออกที่ 1.05 -> 0.55
  build_guitar_fx.py: wind_particles 4 ตัว + ลายเสี้ยวลม mb_gt_wind_arc.png (สร้างด้วย PIL) + geometry.mb_guitar_loc (locator mb_gt_core PRoot [0,12,0] /
    mb_gt_tip ปลายใบเคียวใน mb_hand_r [-5.4,6.5,-19.3]) ต่อเข้า player.entity.json (alias + RC ถือกีตาร์) + mb_player.rc.json
- ธนูง้าง Start/End (`tools\patch_bow_aim.py` ข้อ 4): ผู้ใช้ทำช่องท่า 8 อัน (สำเนา Walk ยาว 0.6 ทุกอัน — ยังไม่ได้ทำท่า)
  เลเยอร์แขน บล็อก >>> bow aim (สร้างใหม่ทุกครั้งที่รัน): hold_bw = ช่วงง้าง (Bow-Aim 0.6) สลับทันที -> ง้างสุด bw_stand/walk/crouch/cwalk
  + bw_walk_in/out bw_crouch_in/out bw_cwalk_in/out (ยาวเท่าคลิปในไฟล์ x knob v.mb_bw_intro 1.0 / เวลา q.life_time - v.mb_bw_tt)
  ⚠ v.mb_move_intro = 0.0 (knob เดิมตั้งแต่ ≤ 8 ต.ค.) = ท่า Start/End ของการเดินตัว (ทุกอาวุธ) ข้ามทันที — ธนูง้างใช้ knob แยก
  ⚠ ผู้ใช้แก้ท่า/ความยาว Start/End แล้ว Save -> รัน patch_bow_aim.py ซ้ำ (ความยาว + anim_time_update ของท่าเปลี่ยนใน rig ยังเป็นเวลาง้าง)
- ตรวจ: JSON 596 / JS 18 / molang / bone / dupanim / fuzz / sim / rcheck / atkcheck (กีตาร์ไม้ 3 ok / 360° เดิม 2) / check.py (3 จุด vanilla) /
  ลาย particle ครบ ไม่มี id ซ้ำ / ตัวจำลอง: spin กีตาร์ (4 ตัวรอบตัว 0.2 วิ / ขวานยัง slam) / ดาบหมู 1 3 / หอก / ล็อกสกิล / เสียงกีตาร์ / .mcaddon 1.0.57 — ยังไม่ได้เทสในเกม

## 21 ต.ค. เช้า — หอกเก็บแล้วได้ลูกธนู / ท่าปาหอกลง rig / ธนูง้างกระตุก / สกินทุก rig / กีตาร์ไม้ 3 ช้าลง
ผู้ใช้: "หอก ... เดินไปเก็บที่ปาไป แล้วมันมีลูกธนูด้วย / เอาอันนี้ให้หน่อย แยกอนิเมชั่นปามาให้หน่อย จะต้องปรับแก้นิดหน่อย /
  ทำไมตอนง้างธนูมันมีจังหวะกระตุกกลับเป็นอนิเมชั่นยืนปกติของธนู แล้วก็กลับไปท่ายิงเหมือนเดิม เฉพาะตอนง้าง" + "เปลี่ยนสกินทุกสกินใน bbmodel เป็นสกินผม"
  + "ระวังหน่อยนะ ผมกำลังทำโล่อยู่" (ผู้ใช้เปิด Blockbench ทำโล่ — ห้ามแตะ shield-model.bbmodel / ไฟล์ท่าโล่ระหว่างนี้)
- หอก (lance_throw.js): หอกที่บิน (runtime ลูกธนู) ยังค้างอยู่ = เกมให้เก็บเป็นลูกธนู -> ปักแล้วเปลี่ยนเป็นหอกปักทันทีใน event (swapDelay 3 -> 0)
  + ถือ entity ไว้ใน info.ent (ไม่พึ่ง world.getEntity) + dynamic property mb:owner บนหอกที่บิน + กวาดทุก 4 tick: mb:thrown_lance ที่ไม่มีในรายการ
  หยุดแล้ว = ปักแทน (เจ้าของจาก mb:owner) / ยังบิน = รับมาติดตาม / หอกค้าง (stall) ดูจากตำแหน่งไม่ใช่ความเร็ว / สำรอง `_backup\lance_bow_fix_20261021-035900\`
- ท่าปาหอก: `tools\patch_lance_arm.py` patch_rig — ใส่ Hold-Attack-Lance-Arm (ง้างค้าง 0.5) / -End-Arm (ปล่อย 0.2) ลง lance-model.bbmodel
  path RP/animations/lance/Lance-Throw-EpicFight.animation.json (คลิปแขน 2 ข้าง + bone หอก ที่เกมใช้จริง) / สำรอง `_backup\lance_rig_throw_20261021-040235\`
- ธนูง้างกระตุก: รุ่นแรก (11 state) ง้างสุด 0.6 แล้ว hold_bw -> bw_stand เล่นคลิป override เดียวกัน — เบลนด์ 0.15 ทับคลิปสองรอบ = ถอยไปท่ายืน 25% กลางเบลนด์
  -> patch_bow_aim.py: state hold_bw เดียว น้ำหนัก 0/1 จากตัวแปร pre_animation (บล็อก >>> bow aim pose ใน player.entity.json: v.mb_bw_pose / _cur / _tr / _tt)
     ท่าเปลี่ยน 1-6 เล่นจนจบคลิปแล้วต่อท่าถัดไป / ง้างยังไม่สุด = ตามท่าตัวทันที / จำลองไทม์ไลน์ด้วยตัวอ่าน molang (scratchpad molang_sim.py) ผ่าน น้ำหนักรวม 1 ทุกเฟรม
- สกิน: `tools\rig_skin.py [--apply]` สกิน `bow + prompt\skin.png` ลง uv 0..64 (512x512 ของ atlas 2048x1024) ทุก rig — แพ็ก 9 + โฟลเดอร์ Epic Fight 4 (axe spear scythe ykatana)
  ตรวจก่อน: ตัวคนอยู่ใน uv 0..64 / อาวุธไม่ทับ / สำรอง `_backup\rig_skin_20261021-040144\`
  ⚠ shield-model.bbmodel ผู้ใช้เปิดอยู่ — ผู้ใช้ Save จาก Blockbench = สกินเก่ากลับมาในไฟล์นั้น (งานผู้ใช้ไม่หาย) -> รัน rig_skin.py --apply ซ้ำหลังผู้ใช้ทำโล่เสร็จ
- กีตาร์ไม้ 3: ผู้ใช้ทำท่าช้าลง (Save 03:51) คลิป 0.4 -> 0.75 หมุน 0.05-0.75 ~790°/วิ ครบรอบแรก ~0.44 (FK) -> attack_timing 0.75/0.75 / spin.at 0.45 /
  เสียง 0.05 + 0.45 / ละอองปลายเคียว 0.05 0.2 0.35 0.5 0.65 / ลมพุ่งออก 0.68 / build_guitar_fx.SPIN (ช่วงปล่อยวงลม) / fx_gt_3 ออก 0.9 (mb_fx.ac.json แก้มือ)
- ตรวจ: JSON / JS / molang / bone / dupanim / fuzz / sim / rcheck / atkcheck (360° เดิม 2) / check.py / ตัวจำลอง: หอก (เปลี่ยนทันที, getEntity หาไม่เจอ, หอกหลุด) /
  spin กีตาร์ 0.45 / ล็อกสกิล / ธนู / .mcaddon 1.0.58 — ยังไม่ได้เทสในเกม

## 21 ต.ค. สาย — โล่ Aegis: ท่าใหม่ของผู้ใช้ / ตีพิเศษไม้ 3 / ยกโล่ = ท่าย่อของผู้ใช้
ผู้ใช้: "ทำโล่เสร็จแล้ว ใส่สกินให้ shield-model ด้วย / อนิเมชั่นเสร็จหมดแล้ว (สกิล 1 2 เสร็จ 3 ยัง) / อนิเมชั่นบางอันอาจไม่ได้เซฟ เอาออกมาจาก bbmodel /
  ตีครั้งที่ 3 = ตีพิเศษ คูลดาวน์ 10 วิ พุ่งไปข้างหน้า 3 บล็อก ทำดาเมจ ติดสตั้นแป๊บนึง โดนหลายเป้าหมาย hitbox 2*2 มี particle พุ่ง เสียงพุ่งเร็ว ๆ ถ้าโดนมีเสียงกระแทก /
  การกางโล่เพื่อกันต้องเปลี่ยน กดย่อกางโล่กันได้เลย ผมทำอนิเมชั่นรวมไปแล้ว"
- สำรอง `_backup\shield_special_20261021-060214\` (RP BP + shield-model + attack_timing.json)
- สกิน: `rig_skin.py --apply` (shield-model) / ท่า: `import_rig_anims.py shield-model.bbmodel Run-Shield Crouch-Walk-Shield --apply` (ใน rig ยังไม่ได้ Save ลงไฟล์)
  ไม่ดึง Skill-Shield-3 (ผู้ใช้ยังทำไม่เสร็จ) — ⚠ ไฟล์ท่าตอนนี้ Skill-Shield-3 ว่าง (ผู้ใช้ Save 06:01 ทับของเดิม 5.5 วิ) = ในเกมสกิล 3 ไม่มีท่าจนกว่าผู้ใช้ทำเสร็จ
  Skill-Shield-2 ท่าใหม่ 2.0 -> 1.45 (ทุบยังที่ 0.65): โซ่ v.mb_len สกิล 26 = 1.45 (ac_chain.patch_skill_lens) + build_skill_len.py + skill_shield.js CFG.s2.animLen
- ตีโล่: attack_timing.json แถวโล่ตามคลิปใหม่ (ไม้ 1 0.35/0.18 เก็บ 0.3 / ไม้ 2 0.2/0.1 เก็บ 0.25 / ไม้ 3 0.8/0.6 เก็บ 0.4) + apply_attack_timing COMBO_ITEMS + "โล่"
- ตีพิเศษ (combo.js "mb:aegis_shield".bash): ไม้ 3 + คูลดาวน์พร้อม (dynamic property mb:cd_shield_bash) -> 0.25 วิ พุ่ง 3 บล็อกถึง 0.6 (util.dash teleport ทีละ tick ชนกำแพงหยุด)
  ทุกก้าว: กล่อง enemiesInBox ครึ่ง 1 (2x2 สูง 2) กลางกล่อง 1 บล็อกหน้าตัว — ตัวละครั้ง (มีเลือดเท่านั้น) ดาเมจ 15 + stun 1 วิ / ไม่พร้อม = ไม้ 3 ตีธรรมดา (ท่าเดิม ไม่พุ่ง)
  เสียง: พุ่ง mb.s.katdash 0.45 p1.15 / กระแทก (ตัวแรกที่โดน) mb.s.hand 0.8 + item.shield.block 0.45 / particle `tools\build_shield_fx.py` (5 ตัว mb:sh_bash_*)
  packpaths FX_RULES shield + "mb_sh_" / lore.js: weapon.extra (คำอธิบาย + แถบล่าง "ตีพิเศษ●/วินาที")
- ยกโล่: v.mb_shield_up = 0.0 (player.entity.json) -> เลเยอร์แขนไม่เล่นคลิป Shield-Block ทับแล้ว ใช้ท่าย่อของผู้ใช้ (Crouch-Shield แขนขวายก -100°) / กันดาเมจตอนย่อเท่าเดิม
  ⚠ Stand-Crouch-Shield / Crouch-Stand-Shield (ท่าเปลี่ยนตอนเริ่ม/เลิกยกโล่) ยังถูกข้ามเพราะ v.mb_move_intro = 0.0 (เบลนด์ 0.25 แทน)
- ตรวจ: ครบทุกตัว (atkcheck โล่ ok / 360° เดิม 2) / ตัวจำลอง: ตีพิเศษ (2 ตัวในทาง โดน + สตั้น / ข้าง-หลัง-ไกล ไม่โดน / รอบสองติดคูลดาวน์) /
  ล็อกสกิล ผ่าน (ตัวจำลองมี teleport แล้ว dagger2 หาเป้าไม่เจอเพราะสกิลพุ่งก่อนหน้าพาไปไกล — ปิด teleport ผ่านครบ) / .mcaddon แพ็กใหม่ — ยังไม่ได้เทสในเกม

## 21 ต.ค. เที่ยง — โล่คอมโบ 1-2 + ตีพิเศษ / เวลาตีโล่ใหม่ / ท่าค้างท้ายสกิล
ผู้ใช้: "การตีของโล่ก็จะมีตีแค่ 1 กับ 2 ส่วนสามจะเป็นตีพิเศษ ก็ถ้าติดคูลดาวน์ก็จะเล่นแค่ 1 กับ 2 / ปรับเวลาของการตีของโล่ใหม่หน่อย /
  แก้บัคอนิเมชั่นที่เป็นแบบอนิเมชั่นค้างระหว่างการเล่นอนิเมชั่นกัน สกิล การตี กับอนิเมชั่นการเคลื่อนไหว" — สำรอง `_backup\shield_combo_freeze_20261021-064929\`
- คอมโบโล่: BP/entities/core/player.json + property mb:bash_cd (bool client_sync) — combo.js syncBashCd ตั้งตามคูลดาวน์ตีพิเศษ (เฉพาะตอนเปลี่ยน)
  combo.js onSwing: โล่ไม้ถัดไปเป็น 3 แต่ยังติดคูลดาวน์ = ไม้ 1 / RP: pre_animation v.mb_no3 = v.mb_hold_shield && mb:bash_cd
  mb_player_body.ac.json (แก้มือ): attack_2 on_entry v.mb_atk_next = v.mb_no3 ? 1.0 : 3.0 / attack_2 + attack_2_end เพิ่มทาง attack_1 (v.mb_no3) ก่อน attack_3 (!v.mb_no3)
  ตัวจำลอง: พร้อม = 1 2 พิเศษ / ติด cd 5 ครั้ง = 1 2 1 2 1 ไม่พุ่ง / cd หมด property = false แล้วพิเศษได้อีก
- เวลาตีโล่: ผู้ใช้ Save Shield-Attack 06:38 (ไม้ 1 0.4 / 2 0.25 / 3 0.85 — ใหม่กว่า rig 06:02 = ไม่ดึงจาก rig) -> attack_timing 0.4/0.2, 0.25/0.13, 0.85/0.8 (พิเศษต่อได้หลังกระแทก 0.8)
  Skill-Shield-1/2 ในไฟล์ (06:37) ใหม่กว่า rig (ต่างแค่ bone3 position ที่ผู้ใช้เพิ่ม) = ไม่ดึง / สกินโล่: ผู้ใช้ Save rig 06:02:24 ทับสกินที่ใส่ 06:02:15 -> ใส่ซ้ำ 06:52
- ท่าค้างท้ายสกิล (สแกนโซ่ v.mb_len เทียบความยาวคลิปทุกสกิล): สกิล 19 กีตาร์ 1 ล็อก 2.0 คลิป 1.45 (ค้าง 0.55) / สกิล 23 ดาบหมู 2 ล็อก 3.0 คลิป 1.45 (ค้าง 1.55)
  -> โซ่ 19 / 23 = 1.45 + build_skill_len.py + CFG animLen (skill_guitar s1 / skill_gothic s2 — จังหวะฟาด/ปักเท่าเดิม 0.7 / 0.6)
  ที่เหลือ: สกิล 27 โล่ 3 = ผู้ใช้ยังทำ (คลิปว่าง) / สกิล 10 หอก 1 ล็อก 2.1 คลิป 2.0 (0.1 ไม่แก้) / ท่าโดนตี + ท่าตีทุกอาวุธตรงคลิป (atkcheck)
- ตรวจ: ครบ (atkcheck 360° เดิม 2) / .mcaddon 1.0.60 — ยังไม่ได้เทสในเกม

## 21 ต.ค. บ่าย — โล่ชิดแขน (เมชจาก rig) / เบ็ดตกปลาถือแบบดาบ + ไม้ล่อกลับด้าน
ผู้ใช้ (รูปถือเบ็ดลอยห่างแขน): "ทำไมระหว่างแขนกับโล่มันห่างกันจัง ทำให้ชิดแขนหน่อย / ทำโมเดลเบ็ดตกปลาให้อยู่ตรงแขนเหมือนดาบ / เบ็ดตกปลาชนิดอื่นมันกลับด้านกันด้วย"
- โล่: ผู้ใช้ทำเมชโล่ใหม่ใน shield-model.bbmodel (บาง 4.3 -> 2.3 px ชิดแขนขึ้น) แต่เกมยังเป็นเมชเดิมจาก weapons5 + prompt
  -> tool ใหม่ `tools\rig_hand_mesh.py <key> [--apply]`: ตรวจสูตร build_weapons5._rig_mesh_poly กับ gothic (1194/1194) / เมชกลุ่ม bone -> mb_player_shield.geo.json /
     mb_shield_attach.geo.json (ตอนเก็บ) = การเลื่อน/หมุนเดิม (Kabsch คลาด 0) กับเมชใหม่ / + bone4 (โล่ใบที่ 2 ใต้ PRoot ที่ผู้ใช้เพิ่ม scale 0 ทุกท่า)
     part_visibility bone4 = เฉพาะสกิล 27 (RC + build_weapons5 PART_VIS) / หัวไฟล์เปลี่ยนเป็นของ rig_hand_mesh = build_weapons5 ไม่ทับ / สำรอง `_backup\rig_hand_mesh_20261021-091550\`
- เบ็ด: fishing_rod ลายเป็นลิสต์ (uncast/cast) build_items ข้าม = เอนจินวาดตามมือแบบเกม ไม่ตามแขน Epic Fight -> build_items ข้อ 5 ROD:
  fishing_rod / carrot_on_a_stick / warped_fungus_on_a_stick ใช้ attachable ท่าดาบ + ลายสำเนาพลิกตามเส้นทแยงด้าม (PIL TRANSVERSE — เกมวาดตระกูลเบ็ดแบบ mirrored art)
  ลาย RP/textures/items/mb_rod/ (สร้างจากลายเกมทุกครั้งที่รัน) / เบ็ดใช้ลาย uncast ตลอด เส้นเอ็นเกมวาดเองจากตำแหน่งมือของเกม (อาจไม่ตรงปลายเบ็ด)
  แก้ build_items: MANUAL ข้าม SKIP_EXACT (cod ถูกเติมกลับ — mb_item_cod.json ส่งถังขยะ) / สำรอง attachables `_backup\rods_*\`
- ตรวจ: ครบ (attachable 308 / bone4 ใต้ PRoot / 360° เดิม 2) / .mcaddon 1.0.61 — ยังไม่ได้เทสในเกม

## 21 ต.ค. เย็น — โล่: ตีพิเศษไม่ติดรอบแรก / ยกโล่ไม่กระเด็นไม่เสียเลือด / สกิลโล่ไม่โดนดาเมจ / ธนูท่าเดิมคืน / เข้าตู้เสื้อผ้า
ผู้ใช้: "ตีครั้งที่ 3 ... ระบบตีพิเศษไม่ทำงาน ต้องตีอีกรอบถึงจะใช้ได้ / ตอนบล็อกมันบล็อกแล้วกระเด็นอยู่เลย แล้วก็ยังโดนดาเมจอยู่ด้วย /
  ตอนใช้สกิล ... ทำให้ไม่โดนดาเมจด้วย / บอกหน่อยตอนที่สกิล 3 ระเบิดตอนกี่วิ / ธนู เอาอนิเมชั่นการย่อยิง ยิง เดินยิง กู้อันเก่าให้หน่อย / อนิเมชั่นปาหอกใหม่แล้ว"
- ตีพิเศษ: tag mbs_swing (BP mb_input.ac จับ attack_time ทีละ tick ของ server) พลาดตอนคลิกรัว -> combo.js ใช้ world.afterEvents.playerSwingStart
  (swingSource Attack / Mine / None) เป็นหลัก / tag ใช้เฉพาะเกมที่ไม่มี event นี้
- ยกโล่: Resistance V ยังกระเด็น+สะดุ้ง -> BP/entities/core/player.json minecraft:damage_sensor: tag mbs_block + (entity_attack / projectile / ระเบิด 2 แบบ /
  sonic_boom / mace_smash / thorns / ram_attack / fireworks / charging) = deals_damage no (ไม่เสียเลือด ไม่กระเด็น) / ตก ไฟ จมน้ำ พิษ ยังโดนแบบโล่จริง
- สกิลโล่: core.js defineSkill({ guard: true }) = tag mbs_guard ระหว่างร่าย (จนท่าจบ) -> damage_sensor cause all (ยกเว้น void / suicide) ไม่โดนเลย
  shield1-3 guard: true / GUARD_ALL = false (อยากให้ทุกสกิล = true) / ล้าง tag ตอนเกิด
- โล่สกิล 3 ระเบิดที่วิ 5.0 หลังกด (skill_shield.js CFG.s3.explodeAt / เสียง sh_boom 5.0 ใน build_fx SKILL 27 — แก้ท่าแล้วต้องแก้ทั้งสองที่)
- ธนู: Bow-Aim-Walk คืนรุ่น 19 ต.ค. 02:22 (0.6 วิ 19 bone ไม่มีขา) ทั้งไฟล์ท่า + bow-model.bbmodel / patch_bow_aim INTRO 0 = สลับตรง (ไม่รอท่าเปลี่ยน)
  ⚠ ใน rig ยังมีที่ต่างจากไฟล์ (ผู้ใช้ยังทำ ไม่ดึง): Skill-Bow-1 / Run-Bow / Crouch-Walk-Bow / Bow-Aim-Walk-Start
- หอก Lance: ท่าปาใหม่ของผู้ใช้ (Save 09:54) อยู่ในไฟล์แล้ว = ตรง rig (ง้าง 0.5 / ปล่อย 0.2 เท่าเดิม)
- alias mb.shield_block / _end -> Crouch-Shield / Crouch-Stand-Shield (ผู้ใช้ลบคลิป Shield-Block แล้ว)
- ตู้เสื้อผ้า: `tools\flatten_pack.py` (ใหม่ — สำเนาแบบไม่แยกโฟลเดอร์) + merge_into_wardrobe.flat_source (V2\_epicfight_flat) +
  post_fix เติม: เงื่อนไข RC controller.render.mb_* ทุกตัวจากแพ็กหลัก / RC ที่ตู้ไม่มี / property ใน player.json ที่ตู้ไม่มี -> ตู้ 1.0.48 -> 1.0.49 + .mcaddon ล็อก
- `tools\validate_pack.py <แพ็ก>` (ใหม่): JSON / JS / import / ลาย particle / ไฟล์เสียง / id ซ้ำ / alias-geometry-RC-texture ของตัวผู้เล่น / ไอคอนไอเทม
- ⚠ Skill-Shield-3 ในไฟล์ยังว่าง (ผู้ใช้ยังทำ) / ยังไม่ได้เทสในเกม

## 21 ต.ค. ค่ำ — No Animation ครบอาวุธใหม่ / แพ็กแยกทุกอาวุธ 2 แบบ (ล็อก) / .mcaddon หลักใหม่
ผู้ใช้: "ทำเสร็จแล้วก็ทำลงในตู้เสื้อผ้าเลยนะ ทั้ง no animation กับไม่มีอนิเมชั่น แล้วก็ทำแยกให้แต่ละอาวุธด้วย ... แยกมาอีกโฟลเดอร์นึง ทำทุกอาวุธเลย /
  ถ้ามีคำถามก็เอาอันที่แนะนำ / ล็อกไฟล์ให้ด้วย ที่เป็นแยกอาวุธในแต่ละแอดออน ล็อกโค้ดด้วยโปรแกรมที่ผมทำ อย่าไปแก้ไรนะ / เสร็จแล้วปิดคอมเลย"
- ตู้เสื้อผ้า: รวมไปแล้วรอบเย็น (1.0.49) — หลังจากนั้นแพ็กหลักไม่เปลี่ยน
- No Animation (`tools\build_noanim.py` ขยาย): + ดาบ Gothic / กีตาร์ / โล่ / หอก Lance / Reigirisu / ธนู (ไอเทม ไอคอน สคริปต์ entity ลูกธนู+หอก)
  ต้นทางอ่านจากสำเนาแบบไม่แยกโฟลเดอร์ (flatten_pack -> _work\flat_noanim ทุกรอบ) / โมเดลในมือ new_weapon_geos: ย้ายแบบคาตานะ (ธนูรวมทุกชิ้นตามท่ายืน)
  / กีตาร์แบบขวาน / สะพายหลังผูก body / na_<ชิ้น>.geo.json ที่ผู้ใช้เปิดแก้ (ไม่มีหัว "สร้างโดย") = ไม่ทับ
  ปุ่ม: WEAPON_KEY ธนู {1: bow1, 3: bow2} (ย่อ+คลิกขวาค้าง = ง้าง) / guard_na.js: ถือโล่+ย่อ = tag mbs_block + mbs_guard = Resistance V
  (ไม่มี player.json -> กันดาเมจได้แต่ยังกระเด็น) / ไม่ค้างรอท่าจบ (SKILL_LEN = {}) / ธนู use_animation bow / หอก spear (ท่าของเกม)
  -> 386 ไฟล์ ตรวจผ่าน + ตัวจำลอง (ยกโล่ / โล่ 3 ระเบิดวิ 5 / ธนู 3 แบบ / Gothic / กีตาร์ / ปาหอก) / สำรอง `_backup\noanim_20261021-103806\`
- แพ็กแยก (`tools\build_weapon_packs.py [ชื่อ] [--no-lock]` ใหม่ — แทน build_spear_only / build_scythe_only):
  `Epic Fight - แยกอาวุธ\<01-13 ชื่อ>\{มีอนิเมชั่น,ไม่มีอนิเมชั่น}\{BP,RP,.mcaddon}` ทุกไฟล์ล็อก (addon_lock) / ฉบับไม่ล็อก `_work\weapon_packs\`
  ตัดของอาวุธอื่น (ไอเทม attachable สคริปต์ entity lore / v.mb_hold_* = 0.0 / RC ที่ขึ้นไม่ได้) แล้วไล่ตัดโมเดล ลาย particle เสียง ไอคอน ที่ไม่มีใครอ้าง
  ท่า + ตัวคุมท่าคงไว้ทั้งหมด (น้ำหนัก 0) / ของที่ต้นทางไม่มีใครอ้าง = ไม่แตะ / ตรวจ validate_pack ทุกแพ็ก (ก่อน+หลังล็อก 0 ปัญหา) + ตัวจำลองร่ายสกิลทุกแพ็ก ไม่มี error
  ⚠ โฟลเดอร์เก่า `EpicFight - Dark Spear (หอกม่วง)` / `EpicFight - Yume Shirokane (เคียว)` = รุ่น 11-12 ต.ค. (ไม่ได้แตะ)
- .mcaddon แพ็กหลักแพ็กใหม่ 10:48 (1.0.61 — ผู้ใช้ขึ้นเวอร์ชันเอง) / สกินทุก rig ตรวจแล้วเป็นของผู้ใช้ครบ — ยังไม่ได้เทสในเกม

## 21 ต.ค. 18:00 — ธนู: เอาท่า Start/End ตอนง้างออก / ง้างแล้วเดิน = ตัวโยกตามจังหวะเดิน
ผู้ใช้: "ของธนู ทำท่าเดินให้หน่อย ใช้เดินปกติเลย แล้วก็เอาที่เป็น start end ออก ที่ผมบอกจะมาแก้ท่าเดินของธนู" ->
  "ไม่ใช่ท่าเดินถือธนู แต่เป็นตอนง้างธนูแล้วเดินให้ทำให้หน่อย" -> ถามแล้วเลือก "แบบเดิม (ตัวบนบิดข้างแบบท่าง้างยืน) แต่ตัวโยกตามเดิน"
- ⚠ รอบแรกเข้าใจผิด เปลี่ยนท่าเดินถือธนูเป็นท่ามือเปล่า -> คืนแล้วทั้งหมด (Walk-Bow / -Start / -End ตัวคุมท่า alias ไฟล์ท่า rig — rig จาก `_backup\shield_guard_20261021-101307\`)
  bow_moves.NORMAL_FOR_BOW = () (ใส่ alias _n = ถือธนูช่องนั้นใช้ท่ามือเปล่า) / สำรองก่อนคืน `_backup\bow_walk_revert_20261021-181754\`
- ท่า Start/End ตอนง้าง (Bow-Aim-Walk-Start/-End, Bow-Aim-Crouch-Start/-End, Bow-Aim-Crouch-Walk-Start/-End) ออกจากไฟล์ท่า + rig + alias + v.mb_bw_intro / v.mb_bw_tt
  patch_bow_aim ข้อ 5: INTRO ว่าง (ชุดเดิม = INTRO_REMOVED / drop_intro) -> pose block เหลือ v.mb_bw_pose / hold_bw น้ำหนัก v.mb_bw_pose == k สลับทันที
- ง้างแล้วเดิน (patch_bow_aim ข้อ 6): คลิปบวกเพิ่ม Bow-Aim-Walk-Bob (loop 1.2 = Walk-Bow 2 ก้าว / ไม่ override) ต่อท้ายใน hold_bw น้ำหนัก v.mb_bw_pose == 1.0 && v.mb_walk
  PBody1 บิดสวนขา ±4° (วิ 0 / 0.6) / PBody2 โน้ม 2° ตอนเท้าลง / PHead หมุนสวน / เวลา math.mod(q.life_time - v.mb_st, 1.2) = ตรงจังหวะขาของ state walk
  BOB_YAW / BOB_PITCH ใน patch_bow_aim / ใส่ใน rig แล้ว (แก้ต่อใน Blockbench ได้) / รูปตรวจ `_work\bow_aim_walk_bob.png`
- ตู้เสื้อผ้ารวมแล้ว 1.0.51 (+ .mcaddon ล็อก) / .mcaddon แพ็กหลักใหม่ / แพ็กแยกอาวุธสร้างใหม่ / No Animation ไม่เกี่ยว (ไม่มีท่า) — ยังไม่ได้เทสในเกม
  ⚠ เปิด bow-model.bbmodel ค้างใน Blockbench อยู่ = ปิดแล้วเปิดใหม่ก่อน Save (ไม่งั้นท่า Start/End ที่ลบจะกลับมา + Bow-Aim-Walk-Bob หาย)

## 21 ต.ค. 19:15 — ธนูวิ่งหัวเงย / สกิลธนูท่าใหม่ / วงลมกีตาร์กว้างขึ้น / อาวุธทั้งหมด No Animation / เคลียไฟล์
ผู้ใช้: "ทำไมในธนูที่เป็นอนิเมชั่นวิ่ง หัวมันไม่ตรงที่ทำ หัวมันหันขึ้นเยอะมาก ตอนง้างด้วย / ปรับอนิเมชั่นของสกิล 1 กับ 2 เสร็จแล้ว ของธนู
  สกิล 1 ยิงวิที่ 0.65 สกิล 2 ยิงตอนวิที่ 1 ของอนิเมชั่น / particle ของเคียวกีต้าวงมันแคบไป ให้ออกมาหน่อย อีก 1 บล็อก" +
  "ของ no animation กับ epicfight ด้วยนะ แล้วก็ตู้เสื้อผ้า" + "ทำของอาวุธทั้งหมด แบบไม่มีอนิเมชั่น ... แยกไว้อีกโฟลเดอร์นึง แล้วก็เคลียไฟล์ที่ไม่ได้ใช้ด้วย"
- หัวเงย: Run-Bow มีคีย์ bone `head` -50° (ติดมาจาก Run-Normal ตอน bowify) — rig ธนูไม่มี bone head (หัว = PHead) = ผู้ใช้มองไม่เห็นใน Blockbench
  แต่ในเกม head อยู่ใต้ PHead = เงยเพิ่ม 50° (ตอนวิ่งง้าง PHead ถูกท่าง้างทับ แต่ head ยังติด) -> ลบ animator head ใน rig (สำรอง `_backup\bow_run_head_20261021-191547\`)
  + import_rig_anims Run-Bow / Crouch-Walk-Bow จาก rig (คีย์ตรงตาม rig) / bow_moves.bowify ตัด head ด้วย (สร้างใหม่ไม่ติดมาอีก)
- สกิลธนู: ผู้ใช้ Save ท่าแล้ว (Skill-Bow-1 0.9 วิ / Skill-Bow-2 1.25 วิ) -> bow.js CFG s1 at 0.65 animLen 0.9 / s2 at 1.0 animLen 1.25
  โซ่ v.mb_len 28 = 0.9 / 29 = 1.25 + build_skill_len.py / patch_bow_fx S2_AT 1.0 S2_LEN 1.25 (particle ตอนยิงสกิล 2 + locator mb_bw_s2 ใหม่)
- วงลมกีตาร์ (ตีไม้ 3): build_guitar_fx WIDEN = 1.0 บล็อก — เสี้ยวลม size 2.5 -> 3.66 (รัศมี ~3.2-3.6) / เส้นลม 2-2.9 -> 3-3.9 / ลมจบท่าเริ่มที่ 2
  ⚠ ดาเมจรอบตัว (combo.js spin.radius 3.2) ไม่ได้แก้
- เคลียในแพ็กหลัก (ไม่มีใครอ้าง): particle เก่า pink_* 7 / mb_bow_blast* / shot_burst / stun_launch / mb_wave_fire_flame + ลาย / `texture snow 2 all.png` (ซ้ำกับ epicfight_player.png)
  ไม่ลบ: axe-epicfight / dagger-epicfight / player-model EpicFight.geo (ไฟล์ต้นทางที่ tools อ่าน) / mb_player_armor + mb_worn_head (ทับ geometry ของเกม — เกมใช้เอง)
  ⚠ build_bow.py ยังสร้าง mb_bow_blast* อยู่ (รันใหม่ = กลับมา ไม่มีผล)
- ลงครบ: แพ็กหลัก .mcaddon 1.0.62 / No Animation (bow LEAD 0.65 / 1.0) / ตู้เสื้อผ้า 1.0.52 + .mcaddon / แพ็กแยก 26 แพ็ก
  + ใหม่ `Epic Fight - อาวุธทั้งหมด (ไม่มีอนิเมชั่น)\` = No Animation ทั้งชุด ล็อกแล้ว (build_weapon_packs OUT_ALL_N — ทำทุกครั้งที่สร้างครบ / --all)
- เคลีย (ถังขยะ — กู้คืนได้): โฟลเดอร์แยกรุ่นเก่า `EpicFight - Dark Spear\` (4 ต.ค.) / `EpicFight - Dark Spear (หอกม่วง)\` / `EpicFight - Yume Shirokane (เคียว)\`
  (แทนด้วย `Epic Fight - แยกอาวุธ\` — build_spear_only / build_scythe_only เลิกใช้ แต่ build_weapon_packs ยืมฟังก์ชัน อย่าลบไฟล์ tool)
  `_backup\` ถึง 20 ต.ค. ทั้งหมด (51 — เหลือของ 21 ต.ค. เพราะยังไม่ได้เทสในเกม + โฟลเดอร์รูปตรวจ _bow_anims / _weapons5_*) /
  `_work\flat_main` `flat_noanim` `weapon_packs` (สร้างใหม่เองทุกรอบ) / V2: `_epicfight_flat` (merge สร้างใหม่) + `_backup_spear_merge\` เหลืออันล่าสุด / V2\build_scythe_only.py (ไฟล์ว่าง)
  ไม่แตะ: rig .bbmodel / `* + prompt\` / Sound / V2 `Back-up\` `_spear_merge_base\` (ฐาน merge) `_แยกไว้ทำทีหลัง\`
- ตรวจ: validate_pack ทุกแพ็ก 0 (แพ็กหลัก / No Animation / ตู้ / แยก 26 / อาวุธทั้งหมด — ก่อนและหลังล็อก) / ตัวจำลองสกิลทุกแพ็กไม่มี error /
  ธนูปล่อยลูกสกิล 1 ที่ 0.70 สกิล 2 ที่ 1.05 (= 0.65 / 1.0 + 1 tick รับปุ่ม) / No Animation ปล่อยทันที — ยังไม่ได้เทสในเกม

## 21 ต.ค. 19:40 — แพ็ก "ไม่มีธนู" (อาวุธอื่นครบ) 2 แบบ / ⚠ ค้าง: สกิล 3 โล่
ผู้ใช้: "เอาธนูออกให้หน่อย แยกมาอีกโฟลเดอร์ แอดออนอีกอันที่ไม่มีธนูแต่มีอาวุธอื่นครบ ไม่มีธนู /
  สกิล 3 ของโล่ยังไม่ได้ทำ ถ้าทำเสร็จแล้วเดี๋ยวจะบอกอีกที ก็ถ้าเสร็จแล้วให้ไปทำใส่ทุก ๆ อันที่มีโล่ ทั้งอันที่แยกกับไม่ได้แยกนะ"
- build_weapon_packs: ฟังก์ชันตัดรับ "หลายชิ้น" แล้ว (pick / drop_* / anim_entity: RC ตัดเมื่อถือชิ้นไหนในแพ็กก็ขึ้นไม่ได้ / lore prune หลาย key)
  SETS["nobow"] = ทุกชิ้นยกเว้นธนู -> `Epic Fight - ไม่มีธนู\{มีอนิเมชั่น,ไม่มีอนิเมชั่น}\` (Epic Fight - No Bow / No Bow No Animation) ล็อกแล้ว
  สร้างพร้อมกันทุกครั้งที่รันครบ / เฉพาะชุด: `python tools/build_weapon_packs.py --set nobow` / เพิ่มชุดอื่น = เติมใน SETS
- ⚠ ค้าง (รอผู้ใช้บอก): สกิล 3 โล่ (Skill-Shield-3 ในไฟล์ยังว่าง) — เสร็จแล้วต้องลงทุกแพ็กที่มีโล่:
  import_rig_anims shield-model.bbmodel Skill-Shield-3 --apply / skill_shield.js CFG.s3 (animLen / chargeAt / explodeAt 5.0) + build_fx SKILL 27 sh_boom /
  โซ่ v.mb_len 27 + build_skill_len.py / แล้ว pack_mcaddon / merge_into_wardrobe --write + export / build_noanim --write /
  build_weapon_packs (แยก Aegis Shield + อาวุธทั้งหมด No Animation + ไม่มีธนู)

## 21 ต.ค. 20:45 — โล่สกิล 3 ท่าใหม่ของผู้ใช้ (Skill-Shield-3 3.8 วิ) + แรงกดดัน — ลงทุกแพ็กที่มีโล่แล้ว
ผู้ใช้: "สกิล 3 โล่ทำเสร็จแล้ว ลงทุกแพ็กที่มีโล่ให้หน่อย แล้วก็ปรับให้หน่อยนะ อนิเมชั่นจะชาร์จพลัง 0.7 - 1.8 แล้วก็ระเบิดพลังตอน 2.15
  ให้ดูแบบมีแรงกดดันมหาศาลอะ" + "จบที่วิที่ 3 ของระเบิดพลัง ก็ปรับ particle ให้ใหม่ให้หน่อยนะ" (ค้างจาก 19:40 — เสร็จแล้ว)
- ท่า: ใน rig = ไฟล์แล้ว (ผู้ใช้ Save 20:41) / Run-Shield / Crouch-Walk-Shield ต่างแค่เวลาคีย์ปัด 24fps (ไม่ดึง)
- skill_shield.js CFG.s3: animLen 3.8 / chargeAt 0.7 / chargeEnd 1.8 / explodeAt 2.15 / blastEnd 3.0 / pulses (วงนับถอยหลังถี่ขึ้น 0.7 ... 2.06)
  ชาร์จ: seal_sigil + seal_blades + seal_intake + mb:sh_s3_quake (พื้นสั่น) / วงนับถอยหลัง seal_timer ส่ง variable.life = เวลาที่เหลือถึงระเบิด (หดถึงกลางพอดี)
  + จอสั่นแรงขึ้นทีละวง 0.12 -> 0.4 / 1.8 mb:sh_s3_core (แกนพลังอัดแน่น) / 2.15 ระเบิด: seal_cast / blast / scorch / shards + mb:sh_s3_shock
  (คลื่นกระแทกพื้น 3 ชั้นถึงรัศมี 15) + mb:sh_s3_gust (ลมพุ่งออก) + จอสั่น 1.0 จนวิ 3 (คนรอบ ๆ 32 บล็อกสั่นด้วย ไกลเบาลง) + หยุดเสียงชาร์จ (ไฟล์ยาว 16 วิ) + ดาเมจ 50 รัศมี 15 เท่าเดิม
- `tools\shield_s3_fx.py` (ใหม่ — ตาราง T): particle ของผู้ใช้ seal_* แก้แค่เวลา (ทำไว้ชาร์จ 5 วิ) / particle ใหม่ 4 ตัว + ลาย mb_sh_ring.png /
  build_fx SKILL 27 = sh_s3 0.7 + sh_boom 2.15 + คลิป fx_skill_27 (แก้ตรง — ไม่รัน build_fx ทั้งไฟล์ เพราะ mb_fx.ac.json มีของแก้มือ) / โซ่ v.mb_len 27 = 3.8 + skill_len.js
- ตัวจำลอง: แพ็กหลัก ชาร์จ 0.75 / แกน 1.85 / ระเบิด + ดาเมจ 2.20 (+1 tick รับปุ่ม) / No Animation ชาร์จตอนกด แกน 1.15 ระเบิด 1.50 (เสียงระเบิดตรง)
- ลงแล้ว: แพ็กหลัก .mcaddon / No Animation / ตู้เสื้อผ้า 1.0.54 + .mcaddon / แพ็กแยก (Aegis Shield) / อาวุธทั้งหมด No Animation / ไม่มีธนู 2 แบบ — ยังไม่ได้เทสในเกม

## 21 ต.ค. 21:00 — อาวุธทั้งหมด แบบมีอนิเมชั่นด้วย (รวมโฟลเดอร์เดียว)
ผู้ใช้: "แล้วอันที่มีอนิเมชั่น อาวุธทั้งหมดละ"
- build_weapon_packs SETS["all"] = ทุกชิ้น 2 แบบ -> `Epic Fight - อาวุธทั้งหมด\{มีอนิเมชั่น,ไม่มีอนิเมชั่น}\` (Epic Fight - All Weapons / All Weapons No Animation) ล็อกแล้ว
  แทนโฟลเดอร์เดิม `Epic Fight - อาวุธทั้งหมด (ไม่มีอนิเมชั่น)\` (ลงถังขยะ) / โค้ด OUT_ALL_N + build_all_noanim เอาออก / --all = --set all
  แบบมีอนิเมชั่น = แพ็กหลักทั้งชุด (ไม่ได้ตัดอะไร — ของไม่มีใครอ้างตัดไปแล้วตั้งแต่ 19:15) แต่ชื่อ + UUID ใหม่ + ล็อก
- ตรวจ: validate_pack 0 ทั้งสองแบบ / ตัวจำลอง ธนู โล่ กีตาร์ หอก ขวาน ทั้งฉบับล็อกและไม่ล็อก ไม่มี error — ยังไม่ได้เทสในเกม

## 21 ต.ค. 21:10 — ตู้เสื้อผ้าแบบชุด: อาวุธทั้งหมด / ไม่มีธนู (แยกกัน)
ผู้ใช้: "ทำแบบไม่มีธนูกับอาวุธทั้งหมดลงตู้เสื้อผ้าด้วย แต่แยกกันกับอาวุธทั้งหมดนะ"
- build_weapon_packs: ทุกชุดใน SETS ได้แบบที่ 3 `<ชุด>\ตู้เสื้อผ้า\` = ตู้ EpicFight-Wardrobe (V2 อ่านอย่างเดียว — ไม่เอาไฟล์ต้นทางของชุด
  แบบ export ของโปรแกรมตู้) ตัดแบบเดียวกับแบบมีอนิเมชั่น / ชื่อ "Epic Fight - All Weapons Wardrobe" / "Epic Fight - No Bow Wardrobe" ล็อกแล้ว
  สร้างจากตู้ล่าสุดทุกครั้งที่รัน (ชุดใหม่ในโปรแกรมตู้ -> รัน build_weapon_packs --set all --set nobow ใหม่) / โปรแกรมตู้เปิดแก้ตัวนี้ไม่ได้ (ล็อก)
- แก้บั๊ก: drop_other_items เดิมตัดทุกไอเทมที่ไม่อยู่ในชุด = ไอเทมของตู้ (wardrobe / cosmetic_menu / ryuzaki_lunaria) หายไปด้วย
  -> ตัดเฉพาะไอเทมอาวุธใน WEAPONS / check นับเฉพาะไอเทมอาวุธ (แพ็กแยกจากแพ็กหลักไม่มีไอเทมอื่น = ผลเท่าเดิม)
- ตรวจ: validate_pack 0 ทั้ง 6 แพ็ก / ตู้ไม่มีธนู ตัด 26 ไฟล์ = ของธนูล้วน / ตัวจำลอง (เติม CommandPermissionLevel + @minecraft/server-ui จำลอง
  ให้ตู้โหลดได้ — ตู้ตัวเดิมก็ต้องใช้) ธนู โล่ กีตาร์ หอก ขวาน ไม่มี error / ตู้ไม่มีธนู: ธนูไม่ทำงาน — ยังไม่ได้เทสในเกม

## 21 ต.ค. 21:15 — ชุด "ส่งให้คนอื่น" (tools/build_release.py)
ผู้ใช้: "ทำแบบส่งให้คนอื่นได้หน่อย"
- `tools\build_release.py` (ใหม่): รวม .mcaddon ที่ล็อกแล้วจากผลของ build_weapon_packs (รันอันนั้นก่อน) -> `Epic Fight - ส่งให้คนอื่น\`
  1 อาวุธทั้งหมด (3) / 2 ไม่มีธนู (3) / 3 แยกอาวุธ\<nn ชื่อ> (2 ต่อชิ้น) = 32 แพ็ก + `อ่านก่อน - วิธีติดตั้ง.txt` + zip ไฟล์เดียว `Epic Fight - ส่งให้คนอื่น.zip` (~128 MB)
  คู่มือ: เลือกแบบไหน / ติดตั้ง / ปุ่ม / ต่างกันของแบบไม่มีอนิเมชั่น / อาวุธ + สกิล (ชื่อ ปุ่ม คำอธิบายจาก lore.js + CD จาก CFG — ตรงกับในเกม)
  ส่งเฉพาะ .mcaddon (ไม่ส่งโฟลเดอร์ BP/RP) / ของเดิมลงถังขยะทุกรอบ
- lore.js โล่สกิล 3: "ชาร์จ 5 วิ" -> "ชาร์จพลังแล้วระเบิด ... / ไม่โดนดาเมจระหว่างใช้" -> ลงใหม่ทุกแพ็ก (แพ็กหลัก / No Animation / ตู้ 1.0.55 / แยก / ชุด)
- ตรวจ: validate_pack 32 แพ็ก 0 / .mcaddon ทุกตัว zip สมบูรณ์ มี manifest 2 ตัว JS ล็อก — ยังไม่ได้เทสในเกม

## 21 ต.ค. 23:00 — ดาบหมู: ท่าสกิลใหม่ของผู้ใช้ / สกิล 3 ค้าง 6 วิ ตีถี่ขึ้น — ลงทุกแพ็ก
ผู้ใช้: "ผมแก้อนิเมชั่นดาบหมูที่เป็นสกิลอะ ทำให้หน่อย แก้ให้หน่อยทุกอันเลย แล้วก็ให้สกิล 3 ระยะเวลาของสกิลเป็น 6 วิ แล้วดาเมจก็โดนเร็วขึ้น"
- ท่า: ผู้ใช้ Save ไฟล์แล้ว (22:41) / Skill-Gothic-3 ใน rig ใหม่กว่า (คีย์ 0.01 เพิ่ม) -> import_rig_anims --apply
  ความยาวใหม่: สกิล 1 1.6 -> 1.2 / สกิล 2 1.45 เท่าเดิม / สกิล 3 5.83 -> 3.0 (จังหวะปล่อย 0.4 / 0.6 / 0.35 เท่าเดิม ตามคีย์ท่า)
  -> skill_gothic.js CFG animLen + โซ่ v.mb_len 22 = 1.2 / 24 = 3.0 + skill_len.js + คลิป fx_skill_22 / 24 ใน mb_fx.animation.json (1.35 / 3.15)
- สกิล 3: วงเวท + บัพ (Resistance I / Regen I) 6 วิ (เดิม 10) / ตีทุก 1 วิ 6 ครั้ง ครั้งละ 20 (เดิม ทุก 2 วิ 5 ครั้ง — รวม 100 -> 120)
  particle pact_* (ของผู้ใช้): active_time 10 -> 6 / อายุ 45 -> 6 / pact_cards "45 - emitter_age" -> "6 - emitter_age" (สำรอง `_backup\gothic_s3_20261021-230315\`)
  lore.js อัปเดต / ตัวจำลอง: วงเวท 0.40 ตี 0.40 1.40 ... 5.40 (6 ครั้ง) บัพ 120 tick
- ลงแล้ว: แพ็กหลัก .mcaddon / No Animation / ตู้ 1.0.56 + .mcaddon / แยก + ชุด (build_weapon_packs) / ชุดส่งต่อ (build_release) — ยังไม่ได้เทสในเกม

## 21 ต.ค. 23:50 — ดาบหมู: Speed I ตอนถือ / ⚠ ค้าง: โมเดลธนูใหม่ (ผู้ใช้จะส่งให้)
ผู้ใช้: "เวลาถือดาบหมูก็จะมีเอฟเฟ Speed 1 ติดตัวด้วย แล้วก็เดี๋ยวจะต้องแก้โมเดลของธนู เดี๋ยวค่อยส่งให้"
- skill_gothic.js บัพตอนถือ HOLD = [["speed", 0]] (แบบเดียวกับ Dark Spear / คาตานะ Yume: เติมทุก 10 tick ครั้งละ 40 / เลิกถือถอดเฉพาะของเรา)
  lore.js intro ดาบหมู "ถือไว้ ได้ Speed I ตลอด" / ตัวจำลอง: ถือ = speed 0 40 tick / เปลี่ยนของในมือ = ถอด
- ลงแล้ว: แพ็กหลัก / No Animation / ตู้ 1.0.57 / แยก + ชุด / ชุดส่งต่อ — ยังไม่ได้เทสในเกม
- ⚠ ค้าง: โมเดลธนูใหม่ — ได้ไฟล์แล้ว: แก้ mb_player_bow / mb_bow_attach (+ rig) -> patch_bow_fx (locator) -> pack_mcaddon /
  merge_into_wardrobe + export / build_noanim (na_bow.geo สร้างจาก mb_player_bow) / build_weapon_packs (แยก Pink Bow + ชุด all) / build_release

## 22 ต.ค. — ธนูใหม่ (sci-fi) แยกชิ้นส่วน — ⚠ ยังไม่เข้าแอดออน (ผู้ใช้สั่ง)
ผู้ใช้: @Downloads\sci-fi_bow_split.bbmodel "อันนี้ธนูใหม่ที่จะแทนธนูที่ทำไป แต่อย่าเพิ่งเอาเข้าแอดออนนะ อยากให้แก้โมเดลนิดหน่อย
  แยกชิ้นส่วนโมเดลแต่ละบล็อค ๆ ให้หน่อย เวลาจะทำอนิเมชั่นจะได้ละเอียดและทำได้หลายส่วน"
- ไฟล์: `bow + prompt\sci-fi bow (ผู้ใช้ 22 ต.ค.)\` — `(ต้นฉบับ).bbmodel` สำเนาไฟล์ผู้ใช้ (Downloads ไม่แตะ) / `(แยกชิ้น).bbmodel` / `ตัวอย่างแยกชิ้น.png`
- โครงเดิม: 12 เมช ใน 17 กลุ่ม ชื่อเดียวกับ bone ธนูเดิม (bow_main / bow_riser / bow_up(_limb/_limb2/_deco/_tip/_string/_cord) / bow_dn... / bow_arrow) ลาย scifi_bow.png 1024
- `tools\bb_split_pieces.py <ต้นทาง> <ปลายทาง>` (ใหม่): เมชที่มีหลายก้อน (หน้าไม่ใช้จุดร่วมกัน) -> 1 ก้อน = 1 เมช + กลุ่ม <กลุ่มเดิม>_NN ใต้กลุ่มเดิม
  pivot = กลางก้อน / เรียงบนลงล่าง ซ้ายไปขวา / สีสลับ / จุด UV ลาย กลุ่มเดิมไม่เปลี่ยน (ท่าที่ทำกับกลุ่มเดิมใช้ได้)
  ผล: bow_riser 67 / limb2 บนล่าง 6+6 / deco 2+2 / tip 6+6 / cord 2+2 / arrow 8 = 107 ชิ้น (string ก้อนเดียวไม่แยก) / หน้า 3554 จุด 2880 เท่าเดิม / กลุ่ม 124
- ผู้ใช้หาไม่เจอ -> สำเนาไว้ข้าง rig อื่น: `EpicFight - YKatana - Scythe\sci-fi-bow-model.bbmodel` (= ตัวทำงาน — ใหม่กว่าใน bow + prompt ถ้าผู้ใช้แก้)
- (17:15) ผู้ใช้ย้ำ "แยกโมเดลของโมเดลธนูแต่ละชิ้น ๆ" + รูปส่วนบน -> bb_split_pieces ติดกัน = ใช้ขอบร่วม (เดิมจุดร่วม 1 จุด) -> limb2 6 -> 8 ต่อข้าง
  = 113 ชิ้น (กลุ่ม 128) ทำใหม่จากต้นฉบับ (ผู้ใช้ยังไม่ได้แก้ตัวทำงาน) + `ตัวอย่างแยกชิ้น - ส่วนบน.png` (ชื่อชิ้นบนรูป)
- ถัดไป (รอผู้ใช้สั่ง): ใส่แทนธนูเดิม — mb_player_bow (ในมือ) / mb_bow_attach (หลัง) / patch_bow_fx / แล้วลงทุกแพ็กที่มีธนู

## 22 ต.ค. — ธนูใหม่ (sci-fi แยกชิ้น) ใส่ใน rig ตัวคน ไว้ทำท่า — ⚠ ยังไม่เข้าแอดออน
ผู้ใช้: "เจอแล้ว แยกแล้วจริง เดี๋ยวทำอนิเมชั่นให้แปป เอาไปทำในโมเดล body ให้หน่อย จะได้ทำอนิเมชั่นเลย"
- ไฟล์ใหม่ `EpicFight - YKatana - Scythe\sci-fi-bow-body.bbmodel` (rig เดิม bow-model.bbmodel / sci-fi-bow-model.bbmodel ไม่แตะ)
  สร้างด้วย `tools\bow_scifi_rig.py` (ไม่เขียนทับถ้าผู้ใช้ Save แล้ว — เช็ก meta.mb_built / --force = ทับ)
- ธนูเดิมใต้ bow_main ออก -> ธนูใหม่ 113 ชิ้น: หมุน 180° รอบแกนตั้ง (ลูกใหม่ชี้ +x / เดิมชี้ -x) / ย่อ x0.871 ให้ปลายบน-ล่างเท่าเดิม /
  กลางด้ามตรงกลางด้ามเดิม / ลูกธนูเลื่อน +10.44 ไปท่าง้างสุด (rest ของ rig เดิม = ลูกง้างสุด, ท่าเลื่อนลูก -10.25 ตอนเริ่มง้าง)
  ไฟล์ใหม่ออกแบบจาก layout ธนูเดิมขยาย 1.148 (ปลายบน-ล่าง/ความยาวลูกตรงเป๊ะ) — pivot ชื่อเดียวกันใกล้ของเดิม
- กลุ่มชื่อเดียวกับเดิมใช้ uuid + มุมตั้งต้นเดิม (deco/tip/cord/arrow) เมชหมุนกลับ = ท่าธนูเดิม 28 ท่าเล่นได้ทันที (เช็กภาพ Bow-Aim: กิ่งงอ สายถึงมือ)
- ลายที่ 2 scifi_bow.png (ฝัง) UV ย่อเข้า 256x128 ของ rig
- Save ท่า -> `sci-fi-bow-anim\` ข้างไฟล์ (สำเนาเริ่มจาก RP\animations\bow\Bow-EpicFight / Bow-Move-EpicFight) = ไม่ทับท่าในแพ็ก
- การหมุนในไฟล์ .bbmodel = Rz·Ry·Rx ค่าตรง ๆ (แบบ Blockbench) — ym.mat_rot ใช้กับค่า Bedrock ที่ export แล้วเท่านั้น
- `tools\bb_render.py <bbmodel> <png> [--anim ท่า --t 0.25,0.6 --zoom กลุ่ม --focus กลุ่ม --views right,3/4]` (ใหม่) วาด bbmodel สีจากลายจริง
  ภาพเช็ก: `bow + prompt\sci-fi bow (ผู้ใช้ 22 ต.ค.)\ตัวอย่างใส่ตัวคน.png`
- ถัดไป (รอผู้ใช้สั่ง): เอาเข้าแอดออน = geo ในมือ/หลัง จากไฟล์นี้ + ท่าจาก sci-fi-bow-anim (หรือ bbmodel) + patch_bow_fx + ลงทุกแพ็กที่มีธนู

## 23 ต.ค. — ธนูใหม่ (sci-fi) เข้าแอดออนแทนธนูเดิม + ลูกธนูเดิม
ผู้ใช้: "ผมจัดโมเดลเสร็จแล้ว เอาเข้าไปแทนโมเดลธนูเก่าให้หน่อย จะได้เชื่อมกับอนิเมชั่นที่เคยทำแล้วด้วยเลย แต่ก็ต้องปรับอนิเมชั่นของธนูแค่นั้น"
  + "แล้วก็เอาลูกธนูอันเก่ามาด้วย มาแทนลูกธนูนี้"
- ไฟล์ผู้ใช้ `sci-fi-bow-body.bbmodel` (Save 00:06 + 00:12): ลบกลุ่ม bow_grip / bow / bow_main / bow_up / bow_up_limb / bow_dn_limb / bow_dn_limb2
  (bow_riser อยู่ใต้ bow_hand ตรง ๆ) / จัดชิ้นเป็นสายโซ่ riser_35 > riser_30|38 > riser_06|62 > กิ่ง / ขยายทั้งคัน x1.24 รอบ bow_hand / หน้าตัวคนโดนเปลี่ยนเป็นลายธนู
- `tools\scifi_bow_install.py` (ใหม่ — รันซ้ำได้ / --dry = ตรวจอย่างเดียว / เขียนหลังตรวจผ่านหมด / สำรอง `_backup\scifi_bow_<เวลา>\`):
  1) rig: ลูกใหม่ 8 ชิ้นออก -> ลูกเดิม (เมช/pivot [17.71,13,-1]/มุม [0,-90,90] ของ bow-model.bbmodel, กลุ่ม bow_arrow uuid เดิม) / ตัวคนกลับลายสกิน /
     คีย์งอกิ่ง (ท่าง้าง ±27.5) ของกลุ่มที่ลบ: bow_up_limb -> bow_up_limb2, bow_dn_limb -> bow_dn_limb2_03 + pivot bow_dn_limb2_03 = กระจกของ bow_up_limb2
     รอบกลางคัน y 13 (เดิมเป็นกลางชิ้นจากตัวแยกชิ้น) / path ท่ากลับลง `RP\animations\bow\Bow-EpicFight / Bow-Move-EpicFight` (Save All = ลงแพ็ก)
  2) ไฟล์ท่าแพ็ก: เปลี่ยนชื่อ bone 2 ตัวเดียวกัน (Bow-EpicFight 7+7 คีย์)
  3) ลาย `textures\attachables\bow.png` 2048: ซ้ายบน 1024 = scifi_bow.png / ล่าง = ลายลูกธนูเดิม 20 ชิ้นตัดจาก bow.png เดิม (UV ย้ายตาม)
  4) mb_player_bow = โครงตัวเดิม + ธนู 41 bone จาก rig (สูตร export_rig_geo = Blockbench) ตรวจกับ rig คลาด 0 / ลูกพาดสาย = ลูกเดิมในเกม เลื่อน x +1 ตาม rig
     (rig เลื่อนธนู x -1 ตั้งแต่ 19 ต.ค. — ตอนนี้ในเกมตรงกับ rig แล้ว) / mb_bow_attach = สะพายหลังสูตรเดิม (-35° รอบ bow_hand -> [0,30,2.7]) /
     mb_bow_arrow = ลูกเดิม UV ใหม่ / mb_bow_loc locator: shot [2.771,22.332,-18.535] s2 [5.166,17.832,-18.515]
- ⚠ การหมุน: ym.mat_rot กลับทิศแกน y/z เทียบ Blockbench (ตรวจ: ปลาย/ประดับ/สายธนูเดิมเพี้ยน ±25° / ลูก [0,90,90] หมุนผิด) —
  แบบเกม = M·Rz·Ry·Rx(-rx,-ry,rz)·M = ym.mat_rot(rx,-ry,-rz) / build_noanim `_rot_game` ใช้กับ _baked (ธนู) + R3 แล้ว (na_bow ปลายคันตรงแล้ว)
- patch_bow_fx.locator_points -> scifi_bow_install.locator_points (ธนูเดิม bow_models / BowRig เลิกใช้) / ⚠ ห้ามรัน build_bow.py (เอาธนูเดิมกลับ)
- ⚠ ใช้ rig `sci-fi-bow-body.bbmodel` ทำท่าธนูต่อ — `bow-model.bbmodel` (rig เดิม) ยังคีย์ bow_up_limb/bow_dn_limb: Save All จากไฟล์เก่า = กิ่งไม่งอในเกม
- ลง: แพ็กหลัก .mcaddon (1.0.62 — ผู้ใช้ขึ้นเวอร์ชันเอง) / ตู้ 1.0.58 + .mcaddon / No Animation (na_bow ใหม่) / build_weapon_packs / build_release
- ไอคอนไอเทม textures/items/bow.png ยังเป็นรูป Pink Bow เดิม

## 23 ต.ค. 01:10 — ธนู: ผู้ใช้จัด pivot/โมเดล/ลูกใหม่ + ฝั่งบนกระจกจากต้นแบบ bow_riser_38
ผู้ใช้: "ปรับโมเดลของธนูตามใน bbmodel ให้หน่อย ผมได้ทำการปรับ pivot ใหม่ในแต่ละส่วน กับปรับโมเดลธนูใหม่นิดหน่อยด้วย แล้วก็ปรับตำแหน่งลูกธนูด้วย"
  + "bow_riser_38 อันนี้เป็นต้นแบบที่ผมทำการเชื่อม rig model แล้วก็ทำอีกฝั่งให้หน่อย"
- rig ของผู้ใช้ (Save 01:10): bow_hand [5,14.751,1] / bow_riser_35 ใต้ bow_hand / รวมเมชเป็นชิ้นใหญ่ (กิ่ง 278 หน้า, สาย+เส้น 420) / ลบกลุ่ม cord /
  ฝั่งล่าง bow_riser_38 > riser_61, riser_62 > bow_dn (โคนกิ่ง) > deco, tip > tip_02 > tip_03 > (bow_up_limb2_2, tip_04 > string) + riser_66/67 /
  ซ่อนตัวคนไว้ (visibility) / ลูกเดิมย้ายไปพาดสาย (pivot [-2.08,16.75,1.04])
- `scifi_bow_install.py` เพิ่ม (สำรอง `_backup\scifi_bow_20261023-012301\`):
  - `single_atlas`: rig Bedrock ใน Blockbench ใช้ลายแผ่นเดียวทั้งโมเดล (Save แล้วทุกหน้าเป็นแผ่นที่เลือก -> 00:06 ตัวคนลายธนู / 01:10 ธนูลายสกิน)
    -> `sci-fi-bow-rig-atlas.png` 2048x2048 uv 256x256: บน = bow-rig-atlas เดิม (สกิน + ลูกเดิม uv เท่าเดิม) / ล่างซ้าย 1024 = scifi_bow (uv ธนู u/2, v+128)
  - `mirror_side`: ฝั่ง bow_riser_30 = กระจกของ bow_riser_38 รอบ y 16.75 (pivot ต้นแบบ) — จับคู่เมช (หน้าเท่ากัน + ตรงเมื่อสะท้อน) -> คู่กลุ่ม ->
    pivot/มุม = ต้นแบบสะท้อน (มุม (-x, y, -z)) 12 กลุ่ม / มุมค้าง bow_riser_30 [-2.5,0,0] -> 0 (ต้นแบบ 0 — เมชสองฝั่งตรงกันเป๊ะเมื่อเป็น 0) /
    ชื่อ bow_up_limb2_01 -> bow_up (คู่ bow_dn) / จุดเมชฝั่งบนคำนวณใหม่ใต้ pivot ใหม่ = กระจกเป๊ะ (คลาด 0)
  - คีย์งอกิ่ง rig เดิม -> bow_up / bow_dn (rig + ไฟล์ท่า: bow_up_limb2 -> bow_up, bow_dn_limb2_03 -> bow_dn) / ลบคีย์ bow_up_cord, bow_dn_cord (ไม่มีกลุ่มแล้ว)
  - ลูกธนู: ลูกเดิมในเกมจับคู่จุดกับลูกใน rig ทีละจุด (ย้ายได้) / ลูกขยับเทียบด้าม (bow_riser_60) -9.714 x -> คีย์ตำแหน่ง bow_arrow ทุกท่า +9.714 (rig 33 / แพ็ก 31+2)
    = ภาพในท่าเท่าเดิม (เริ่มง้าง = พาดสาย / ง้างสุด = ที่มือ) / ref `tools\scifi_bow_arrow_ref.json` (ย้ายลูกอีก = เลื่อนคีย์ตามเอง)
  - export ไม่ข้ามชิ้นที่ซ่อน (แบบ Blockbench) / bb_render วาดชิ้นที่ซ่อนด้วย (ซ่อนกลุ่มไม่ซ่อนลูก)
  - กันชน: rig ถูก Save ระหว่างรัน = ไม่เขียน
- locator: shot [1.856,22.3,-19.988] s2 [4.449,17.8,-20.075] / geometry 50 bone (ธนู 29, เมช 26, 3638 หน้า) ตรงกับ rig คลาด 0
- ลง: แพ็กหลัก .mcaddon (1.0.62) / ตู้ 1.0.59 + .mcaddon / No Animation / build_weapon_packs / build_release

## 23 ต.ค. 08:40 — ธนู: ท่าชุดใหม่ของผู้ใช้ (ต้นแบบ Bow-Aim + Bow-Aim-End) ลงทุกท่าง้าง + โมเดลย้าย
ผู้ใช้: "...ผมได้ทำการเปลี่ยนแก้โมเดลนิดหน่อยด้วย แล้วส่วนอนิเมชั่นก็จะให้เอาต้นฉบับใหม่..." + "ก็อนิเมชั่นผมทำต้นแบบอันแรกไว้ในอนิเมชั่นการยิงธรรมดาแล้ว
  แล้วก็ท่าจบยิงธรรมดาด้วย" + "Bow-Aim2 ไม่เกี่ยวนะ แค่ทำออกแบบเฉย ๆ" + "เอาลงแอดออนทั้งหมด ... ถ้ามีคำถามก็ทำตามที่แนะนำที่สุด แล้วก็ปิดเครื่องให้หน่อยถ้าทำเสร็จแล้ว"
- rig 08:37: ธนูทั้งคันเลื่อน (bow_hand [5,11.751,-1]) สองฝั่งยังกระจกกันเป๊ะ / ท่าชุดใหม่: ไม่งอที่ bow_up/bow_dn แล้ว — riser_06/62 เลื่อน [1,∓1,0] /
  ปลายพับ tip_02-05 (12.5/27.5, 25/7.5, -55.83/-77.5) / ประดับ ±50/40 / สาย ±12.5 / bow_hand คีย์ใหม่ (pivot มือย้าย) / Bow-Aim ยาว 0.75 (เริ่มง้าง 0.4)
- `tools\bow_anim_template.py` (ใหม่ — สำรอง `_backup\bow_anim_20261023-084450\`):
  1) ต้นแบบเติมกระจก: Bow-Aim-End ไม่มีคีย์ bow_up_string (ฝั่งล่าง 12.5 -> 0) -> เติม -12.5 -> 0
  2) Bow-Aim-Walk / Crouch / Crouch-Walk / Skill-Bow-1 / Skill-Bow-2: คีย์ทุกกลุ่มธนู (bow_hand ลงไป ไม่รวมลูก) = Bow-Aim เลื่อนเวลา 0.4..0.75 -> 0.25..0.6
     (แบบที่ผู้ใช้ทำ Bow-Aim-Walk เอง) / สกิลค้างง้างสุดถึง 0.65 / 1.0 แล้วปล่อย 0.7 / 1.05 = ท่าพักของต้นแบบ / ลูก: ท่าเล็งตามต้นแบบ, สกิลของเดิม
  3) Save ท่าทั้ง rig ลงไฟล์ท่าแพ็ก (bb_anim.clip_from_bb = แบบ Blockbench Save All) ยกเว้น Bow-Aim2 (ผู้ใช้: ท่าออกแบบ ไม่เกี่ยว)
- scifi_bow_install.py: RENAME = {} (เลิกย้ายคีย์งอกิ่งของ rig เดิม) / LAST_PAIRS = คู่กลุ่มกระจก (ใช้ใน bow_anim_template)
- locator ใหม่: shot [3.185,22.683,-19.499] (ท้าย Bow-Aim 0.75) / s2 [5.726,18.201,-19.6]
- ⚠ Bow-Aim ยาว 0.75 (ผู้ใช้) แต่ bow.js ยังนับง้างสุด 12 tick (0.6 วิ) — ไม่ได้แก้ (ไม่ได้สั่ง) / ท่าเดิน-ย่อยังง้างสุด 0.6
- ลง: แพ็กหลัก .mcaddon (1.0.62 ผู้ใช้ขึ้นเอง) / ตู้ 1.0.60 + .mcaddon / No Animation (1.0.216) / build_weapon_packs / build_release

## 23 ต.ค. 17:33 — ธนู: ผู้ใช้แก้ Bow-Aim กลับ 0.6 (ง้าง 0.25 -> 0.6) + Bow-Aim-End (ลูกปล่อยวิ 0.05)
- ผู้ใช้: "แก้แล้วนะ แล้วก็แก้ตรง end นิดหน่อย" (Save All 17:33:43 + rig 17:33:49) -> bow_anim_template (ต้นแบบ 0.25..0.6 = ท่าอื่นเวลาเดียวกัน)
  -> scifi_bow_install (โมเดลไม่เปลี่ยน / locator เท่าเดิม) -> pack_mcaddon / ตู้ 1.0.61 + .mcaddon / build_weapon_packs / build_release
  (No Animation ไม่มีท่า = ไม่ต้องสร้างใหม่) / bow.js ง้างสุด 12 tick ตรงกับท่าแล้ว
- ผู้ใช้: ดาบหมูจะแก้อีก เดี๋ยวจะบอก

## 23 ต.ค. 18:44 — ช่วงทดสอบ: แพ็กหลักเท่านั้น / ของสะพายหลังที่ผู้ใช้แก้ / ดาบหมูอัลติ 13 วิ
ผู้ใช้: "ผมลืมแก้ใส่ข้างหลังของธนู แล้วก็จะแก้โมเดลในแต่ละอันที่จะ off hand ก็จะปรับนิดหน่อย ทำให้หน่อยนะ" +
  "อย่าเพิ่งเอาเข้าที่อื่นนะ เดี๋ยวขอทดสอบแล้วก็จะแก้ไปเรื่อย ๆ จนกว่าจะโอเค" + "ดาบหมู เวลาของอัลตินาน 13 วินะคับ" + "เดี๋ยวจะแก้เสียงกีตาร์ ... จะส่งให้อีกที"
- ⚠ ช่วงนี้ลงแพ็กหลัก (+ .mcaddon) อย่างเดียว — ตู้ / No Animation / แยกอาวุธ / ชุด / ส่งให้คนอื่น รอผู้ใช้บอก (ผู้ใช้ขึ้นแพ็กหลักเป็น 1.0.63 เอง 18:23)
- ของสะพายหลัง (มือซ้าย) ที่ผู้ใช้แก้เองใน Blockbench (Save ทับ geo ตรง ๆ — หัวคอมเมนต์ MARK หาย = tools ไม่ทับ):
  mb_bow_attach (เลื่อน x +1) / mb_shield_attach (ลง 1, หลัง +1) / mb_guitar_attach (ลง 7.5, หลัง +2) / mb_lance_attach (หมุนเมชแนวนอน) /
  mb_reigirisu_attach (x +2, ลง 2) — binding เดิมทุกตัว / ไฟล์ถูกต้อง (validate 0)
  scifi_bow_install.py: mb_bow_attach ไม่มี MARK = ไม่ทับ (--back = สร้างใหม่จาก rig) / build_weapons5 keep_user_file เดิมอยู่แล้ว
- ดาบหมูสกิล 3: duration 13 / hits 13 (ทุก 1 วิ ครั้งละ 20 = รวม 260) / บัพ Resistance I + Regen I 13 วิ / particle pact_* active + อายุ 13 /
  lore "วงพลังใหญ่ 13 วิ ... (13 ครั้ง) ... 13 วิ" (สำรอง `_backup\gothic_s3_13s_20261023-184539\`) / ตัวจำลองแพ็กหลัก: ไม่มี error (damage 14 = s2 1 + s3 13)

## 23 ต.ค. 19:20 — เสียงเคียวกีต้า เบสหนัก (ตัวอย่างให้ฟัง ยังไม่ใส่แอดออน)
ผู้ใช้: @Downloads\เคียวกีต้า (+ เคียวกีต้าเสียง) "เสียงอยากให้ไปปรับแก้เสียงที่มีได้ไหม อยากได้เสียงเบสหนัก ๆ" + "ทำเสียงมาให้ฟังก่อนนะ แล้วค่อยทำในแอดออน"
- ต้นทาง: s1.ogg (สกิล1 6.1 วิ) / s2.ogg (สกิล2 7.3) / s3.ogg (สกิล3 3.2) / ดีด zs2.ogg (17.8) / ดีด zs3.mp3 (10.8) — Downloads อ่านอย่างเดียว
- `tools\guitar_bass_preview.py` -> `weapons5 + prompt\เสียงเคียวกีต้า เบสหนัก (ตัวอย่าง 23 ต.ค.)\` (+ ต้นฉบับ\): ไฟล์ละ 2 ระดับ
  แยกย่าน 200 Hz: ต่ำ +6/+9 dB + ขับ tanh (ฮาร์โมนิกเบส = ได้ยินบนลำโพงมือถือ) / สูง -3/-4 dB / หนักมาก + ชั้นคู่แปดต่ำ (rubberband) /
  ดังเฉลี่ยไม่น้อยกว่าต้นฉบับ พีค -1 dB — เบสเทียบเสียงสูง +7..+10 dB (s1-s3 ต้นฉบับเป็นเสียงเบสดรอปอยู่แล้ว) / ดีด zs2 zs3 ได้ซับ +15..+32 dB
- ⚠ รอผู้ใช้ฟังแล้วเลือกระดับ + บอกว่า zs2 / zs3 (ดีด) ใช้ตอนไหน -> ค่อยใส่แพ็กหลัก (ช่วงทดสอบ: แพ็กหลักอย่างเดียว)

- (19:40) ผู้ใช้: "หาเสียงที่มันไว้ใช้สำหรับให้ตรงจังหวะสกิลแต่ละสกิลได้ไหม" -> `tools\guitar_skill_sfx.py` (คลัง = สำเนา `weapons5 + prompt\เสียงเคียวกีต้า คลัง (สำเนา 23 ต.ค.)\`)
  -> `weapons5 + prompt\เสียงเคียวกีต้า ตามจังหวะสกิล (ตัวอย่าง 23 ต.ค.)\` เล่นตั้งแต่วิ 0 ของท่า:
  สกิล 1 (2.9 วิ): riser ไต่จาก 0.2 -> กระแทกฟาด 0.7 = ฟันเหล็ก + คอร์ด Em + ซับ + บูม /
  สกิล 2 (6.95): ดีด 0.35 1.35 2.35 3.35 = คอร์ด Em สลับ 3 แบบ + ซับ + เสียงเหล็กเบา / 4.35 = คอร์ดใหญ่ + เบสดรอป + บูม + ซับ /
  สกิล 3 (6.15): คลื่น 0.35 1.35 2.35 = ฟันวืด + คอร์ด + synth bass drop / 3.35 = คอร์ด + explosion drop + บูม /
  + s1 ของผู้ใช้เลื่อน +0.59 ให้กระแทกแรกตรง 0.7 / จุดกระแทกของแต่ละไฟล์หาอัตโนมัติ (HIT_MODE) / เบสหนักแบบเดียวกับตัวอย่างแรก / รูปเส้นเวลา
  ⚠ รอผู้ใช้ฟัง -> ใส่แพ็กหลัก: ไฟล์ละสกิลเล่นที่วิ 0 ของท่า (mb_fx fx_skill_19-21 / build_fx SKILL) แทนเสียงโน้ตของเกมใน skill_guitar.js

- (20:00) ผู้ใช้เลือก: สกิล 1 = s1 ของผู้ใช้เลื่อนให้ฟาดตรง 0.7 / สกิล 2 = "เอาเสียงจังหวะสุดท้ายดีกว่า ส่วนจังหวะ 1-4 เป็นเสียงจังหวะ 5 แต่หนักลงมาหน่อย" /
  สกิล 3 = คลื่นเสียงที่เรียง -> guitar_skill_sfx.py สกิล 2: ดีด 1-4 = คอร์ดใหญ่ + เบสดรอป + บูม + ซับ (คอร์ด -2 / เบส -4 dB) หางสั้น / ดีด 5 เต็ม
  -> `tools\guitar_sfx_install.py` (แพ็กหลักเท่านั้น — สำรอง `_backup\guitar_sfx_20261023-193546\`): RP/sounds/mb/guitar/guitar_s1..3.ogg (+ Sound\guitar\) /
  mb.s.gt_s1..3 ดัง 0.45 / player.entity mb_gt_s1..3 / mb_fx fx_skill_19..21 เล่นที่วิ 0 / build_fx SOUNDS + SKILL 19-21 / skill_guitar.js NOTE_SFX = false (ปิดเสียงโน้ตเกม)
  validate 0 / ตัวจำลองสกิลกีตาร์ไม่มี error / .mcaddon แพ็กหลัก (1.0.64 ผู้ใช้ขึ้นเอง) / ⚠ No Animation ยังใช้เสียงโน้ต (รอลงทุกแพ็ก)

## 23 ต.ค. 19:40 — จบช่วงทดสอบ: ลงทุกแพ็ก
ผู้ใช้: "โอเคได้ละ ก็ทำให้หน่อยทั้งหมดเลย ทั้งแอดออนแยกทั้งหมดนะ"
- merge_into_wardrobe (21 ไฟล์: ของสะพายหลัง 5 / ดาบหมูอัลติ 13 วิ / เสียงกีตาร์ / skill_guitar.js) -> ตู้ 1.0.62 + .mcaddon /
  build_noanim (เสียงกีตาร์ 3 ไฟล์ตัดหัวตาม lead = ตรงจังหวะ / ตัวจำลอง: กีตาร์ + ดาบหมู ไม่มี error) / build_weapon_packs / build_release
- ⚠ ไม่ใช่ช่วงทดสอบแล้ว (memory testing-main-pack-only ลบแล้ว) — ต่อไปลงทุกแพ็กตามปกติเมื่อผู้ใช้สั่ง

## 23 ต.ค. 20:10 — เสียงกีตาร์ซ้อน: state mb_fx ออกก่อนท่าจบแล้วเข้าใหม่ (เล่นเสียงทั้งท่าซ้ำ)
ผู้ใช้: "ทำไมมีเสียงซ้อนกันอะ" + "กีต้านะ"
- สาเหตุ: mb_fx.ac.json state fx_skill_N ออก off เมื่อ q.life_time - v.mb_fx_st >= X แต่ off กลับเข้า fx_skill_N ทันทีถ้ายังอยู่ในสกิล
  -> X สั้นกว่าท่า = คลิปเล่นใหม่ทุก X วิ: กีตาร์ s2 (ท่า 5.45 / X 2.15 = ดัง 3 รอบ) s3 (4.45 / 2.65) — X ค่าเก่าตอนกีตาร์ยังไม่มีเสียงทั้งท่า
  เจอด้วย: คาตานะ Yume s2 (2.35 / 2.25) s3 (5.83 / 5.65) เสียงซ้ำท้ายท่า / ธนู s2 (1.25 / 0.85) particle ตอนยิง 1.0 ออกช้า (หลังเข้าใหม่)
- `tools\fix_fx_timeouts.py [แพ็ก] [--dry]` (ใหม่): X = ความยาวท่า (skill_len.js) + 0.15 เฉพาะตัวที่สั้นกว่าท่า -> แพ็กหลัก (สำรอง `_backup\fx_timeouts_20261023-195448\`)
  -> .mcaddon (1.0.65 ผู้ใช้ขึ้นเอง) / ตู้ 1.0.63 + .mcaddon / build_weapon_packs / build_release (No Animation ไม่มี mb_fx — ไม่เกี่ยว)
- ⚠ แก้ท่าสกิลให้ยาวขึ้นเมื่อไหร่ = รัน fix_fx_timeouts.py ด้วย (build_skill_len แก้แค่ v.mb_len)

## 23 ต.ค. 21:00 — ธนู Sci-Fi Bow (ไอคอน/ชื่อ/ท่าโดนตี/ตัวหันตามตอนเล็ง) + ดาบหมูอัลติ 10 ครั้ง + โล่สกิล 3 แรงกดดัน + rig ธนูเก่าย้ายออก
ผู้ใช้: "1 ทำให้หน่อยส่วนธนูเก่าก็เอาออกเลย / 2 ผูกเลย / 3 ลดครั้งดีกว่า 10 ครั้ง 13 วิ / 4 ได้ทำให้หน่อย / 5 ได้"
  + "อนิเมชั่น epicfight ตรงธนูอะมันไม่หันตามอะตอนงางธนูเล็งตามเป๋า ตัวไม่ตามไป"
- ไอคอน: `tools\bow_icon.py [--out x.png] [--preview y.png]` (ใหม่) วาด RP/textures/items/bow.png 64x64 จาก rig sci-fi-bow-body.bbmodel
  (กลุ่ม bow_hand ถอดมุมถือ / ไม่วาดลูก / สาย = เส้น 1 px / ลายจริงทีละสามเหลี่ยม 16 เท่าแล้วย่อ / ขอบเข้ม) — แก้โมเดลธนูแล้วรันใหม่ได้
- ชื่อ: Pink Bow -> **Sci-Fi Bow** (BP/items/weapons/bow.json display_name / lore.js title / build_weapon_packs WEAPONS["bow"]
  = โฟลเดอร์ "12 Sci-Fi Bow (ธนู)" แพ็ก "Epic Fight - Sci-Fi Bow" — UUID เดิม) / หัวไฟล์ที่เคยเขียน "สร้างโดย build_bow.py" เปลี่ยนเป็น "เดิม ... เลิกใช้"
- ท่าโดนตีธนู: `tools\bow_hurt.py [แพ็ก]` (ใหม่ รันซ้ำได้) — mb.hurt_1/2/3_bw = Damaged-first/Sec/third-Bow / state hurt_N:
  _n น้ำหนัก (v.mb_w_n) * (1.0 - v.mb_hold_bow) + _bw (v.mb_w_n) * v.mb_hold_bow / v.mb_len ธนู 0.5 / 0.5 / 0.6 (แบบท่าเดิน _bw)
  (mb_player_body.ac.json สร้างโดย build_player.py แต่ห้ามรันกับแพ็กนี้ — ถ้าวันหน้ารัน build_player ต้องรัน bow_hurt.py ซ้ำ)
- ตัวหันตามตอนเล็ง: `tools\bow_aim_look.py [แพ็ก]` (ใหม่ รันซ้ำได้) — คลิปเสริม animation.mb.bow_aim_look (animations/bow/mb_bow_look.animation.json)
  ต่อท้ายลิสต์ state hold_bw ใน mb_arm_layer.ac.json: PRoot y += q.target_y_rotation / PWaist ก้ม-เงยรอบแกนตั้งฉากทิศเล็ง
  (ท่ายืน PRoot -52.5 -> สูตรออยเลอร์หมุนรอบแกน (cos52.5, 0, sin52.5) / ท่าเดิน-ย่อ = ก้มตรง) / head หักล้าง mb.head_look / เข้า 0.3 วิ
  ตรวจกับ rig: ลูกธนูชี้ทิศกล้องคลาด 0° ทั้ง 4 ท่า ±60° — ⚠ แก้ท่าง้างแล้ว PRoot ท่ายืนไม่ใช่ -52.5 = แก้ STAND_YAW ในสคริปต์
- ดาบหมูอัลติ (skill_gothic.js s3): 13 วิ ตี 10 ครั้ง ห่าง 1.3 วิ ครั้งละ 20 (รวม 200) / lore แก้ตาม
- โล่สกิล 3 (skill_shield.js): ระหว่างชาร์จทุกวง ศัตรูในรัศมีโดนดูดเข้าหาผนึก (pull 0.25 x 0.5-1.5) + Slowness IV 1 วิ /
  ระเบิด = กระเด็นออก (knock 1.8 ใกล้แรงกว่า) + ยก 0.7 + Slowness II 4 วิ / lore แก้ตาม (pushOut จาก util)
- rig ธนูเก่า bow-model.bbmodel -> `_backup\ธนูเก่า Pink Bow (rig เดิม - อย่าเปิด Save All)\` (scifi_bow_install.OLD_RIG ชี้ที่นี่ — อ่านลูกธนูเดิม อย่าลบ)
  build_bow.py / patch_bow_aim.py: main() ไม่ให้รัน (ต้อง --old-bow) — ยัง import เป็นไลบรารีได้ (build_guitar_fx / shield ฯลฯ ใช้ bb.say)
  ทางลัด: หมวด 1 "ธนู Sci-Fi Bow" -> sci-fi-bow-body / หมวด 2 "ธนู Sci-Fi - โมเดลต้นฉบับ" -> sci-fi-bow-model / ของ Pink Bow เดิม -> หมวด 6
- ลง: .mcaddon (1.0.65 — ผู้ใช้ขึ้นเอง) / ตู้ 1.0.64 + .mcaddon / No Animation (1.0.216 ผู้ใช้ขึ้นเอง) / build_weapon_packs / build_release

## 23 ต.ค. 22:10 — กระโดดตีรัวแล้วท่าค้าง (mine <-> jump สลับทุกเฟรม) + ตัวจำลองแบบสูตรจริง + ล็อกโค้ด
ผู้ใช้: "ล็อคโค้ดหมดยัง" + "บางครั้งเวลากระโดดตี กดกระโดดค้าง แล้วก็วิ่งไปด้วย อนิเมชั่นจะค้าง แล้วเสียงก็ค้างด้วย ... เจอบัคนี้นานแล้วแต่ลืมบอก"
- ล็อก: แพ็กที่แจกทุกตัวล็อกอยู่แล้ว (แยก / อาวุธทั้งหมด / ไม่มีธนู / ส่งให้คนอื่น / No Animation / ตู้) — .mcaddon แพ็กหลักที่ผู้ใช้แพ็กเองตอน 21:22
  (หลังขึ้น 1.0.66) ไม่ได้ล็อก -> pack_mcaddon.py ใหม่ (ล็อกเสมอถ้าไม่ใส่ --no-lock)
- `tools\live_sim.js [แพ็ก]` (ใหม่): รัน initialize + pre_animation "จริง" จาก player.entity.json (แปล Molang -> JS: q.is_item_name_any / property ฯลฯ)
  + ตัวคุม body -> arm -> leg -> fx ตามลำดับ mb_root เฟรมละ 1 transition / ป้อนปุ่มแบบเกม (กระโดดค้าง + วิ่ง + คลิกรัว / โดนตี / ย่อ / กดค้างคลิกขวา)
  ทุกอาวุธ + ของ vanilla — หา state สลับทุกเฟรม / state เสียง mb_fx เข้าใหม่รัว / ท่าตีค้าง / `HOPS=20` = เผื่อเกมไล่ transition หลายทอดต่อเฟรม (วนในเฟรมเดียว)
  ⚠ แก้ตัวคุมท่าเมื่อไหร่ รัน `node tools/live_sim.js` (+ HOPS=20) ด้วย — sim.js / fuzz.js เดิมตั้งตัวแปรเองบางส่วน ไม่เห็นบัคนี้
- สาเหตุ: ของที่ไม่ใช่อาวุธ Epic Fight (มือเปล่า / ธนู / ของ vanilla / DEMON Spell) คลิกห่าง <= 0.35 วิ ครบ 3 ครั้ง = v.mb_mine (ขุดบล็อก)
  -> ทุก state เข้า mine ก่อน แต่ mine ออกไป jump ทันทีที่ลอย -> ลอย + คลิกรัว = jump <-> mine ทุกเฟรม (ท่าเริ่มใหม่ทุกเฟรม = ค้าง)
  (เสียงในแพ็กมีแค่ mb_fx ของอาวุธ Epic Fight — ตัวจำลองไม่เจอเสียงซ้ำ / แบบ HOPS = วนไม่จบในเฟรมเดียว = เกมกระตุก น่าจะเป็นเสียงค้างที่ผู้ใช้ได้ยิน)
- `tools\fix_pingpong.py [แพ็ก] [--dry]` (ใหม่ รันซ้ำได้): body "mine": "v.mb_mine && !v.mb_air" (27 จุด) /
  arm ทุกทางเข้าท่าแขน (hold_* / spyglass / eat 11 จุด) + "&& !v.mb_in_skill && v.mb_skill <= 0.0 && !v.mb_in_attack" (= ทางออกแรกของทุกท่าแขน)
  — เจอเพิ่ม: กินอาหาร/ส่องกล้องค้าง + คลิกตี = off <-> eat / spyglass สลับทุกเฟรม / HOPS: hold_bw -> off -> hold_bw (bow_aim คิดก่อนเข้าท่าตีในเฟรม)
  (mb_player_body / mb_arm_layer สร้างโดย build_player.py ซึ่งไม่มีแล้ว — ถ้าสร้างใหม่ต้องรัน fix_pingpong.py + bow_hurt.py + bow_aim_look.py ซ้ำ)
- ผลตรวจ: live_sim (1 และ 20 ทอด) ผ่านทั้ง 7 สถานการณ์ x 21 ของ / sim.js น้ำหนักรวม 1 / fuzz.js / validate — แพ็กหลัก + ตู้ + แพ็กแยกทุกตัว
- ลง: .mcaddon ล็อก (1.0.66 — ต้องขึ้นเวอร์ชันอีกรอบก่อน import ถ้า import 1.0.66 ไปแล้ว) / ตู้ 1.0.65 + .mcaddon / build_weapon_packs / build_release
  (No Animation ไม่มีตัวคุมท่า — ไม่เกี่ยว)

## 23 ต.ค. 23:00 — คลิกรัวแล้วท่าตีไม่ออก (ค้างท่ากระโดด) + เสียงไม้ 3 ออกเอง — อาวุธ Epic Fight ทุกชิ้น
ผู้ใช้ส่งคลิปอัดจอ (Snipping Tool 22:41 — ไม่มีเสียงเกมในไฟล์): วิ่ง + กดกระโดดค้าง + กดตีรัว = "มันค้างหมดเลย ... เสียงก็บัคด้วย /
  อาหารปกติไม่เป็นไร ธนูด้วยไม่เป็นไร แต่อันนี้เป็นหมด" — ในคลิป: คาตานะค้างท่าเดียว ~3 วิ ทั้งที่กระโดด/คลิกอยู่ (ท่ากระโดด Jump-* = ท่านิ่ง)
- สาเหตุ: RP นับคลิกใหม่จาก attack_time ขึ้นจาก 0 อย่างเดียว — คลิกเร็วกว่าท่าเหวี่ยงจบ เกมเริ่มเหวี่ยงใหม่กลางทาง attack_time ไม่ผ่าน 0
  -> v.mb_swing_t ไม่ขยับ = ไม่เข้าท่าตี (ค้างท่ากระโดด/วิ่ง) / server (combo.js playerSwingStart) นับทุกเหวี่ยง -> ไม้ 3 พิเศษ + เสียงออกเองไม่มีท่า
  live_sim.js เดิมจำลองเหวี่ยงใหม่ให้มี 0 หนึ่งเฟรม เลยไม่เห็น -> แก้ตัวจำลอง (เริ่มใหม่ไม่ผ่าน 0) + ตัวตรวจ "คลิกแล้วไม่ได้อยู่ในท่าตีภายใน 0.6 วิ"
  ก่อนแก้: ทุกของ ~100/147 คลิกตีไม่ออก / หลังแก้ 0 — `TL="mb:onimaru_kunitsuna,0.12,3" node tools/live_sim.js` = พิมพ์ทุกเฟรม
- `tools\fix_swing_edge.py [แพ็ก] [--dry]` (ใหม่ รันซ้ำได้): player.entity.json pre_animation
  v.mb_at = attack_time / v.mb_swing_new = ขึ้นจาก 0 หรือ v.mb_at < v.mb_at_prev - 0.1 (เริ่มใหม่) -> mine_n / swing_t ใช้ v.mb_swing_new / initialize v.mb_at_prev
- combo.js onSwing: ไม้ถัดไปจองไว้แล้ว (now < st.start ยังไม่ถึงจุด skip) = คลิกนี้รวมเป็นไม้เดียวกัน (แบบ RP เปลี่ยนไม้ครั้งเดียวที่จุด skip)
  — เดิมนับทุกคลิก server ล้ำหน้าท่า (ไม้ 3 ฟาดพื้น/หมุน/แทง/พุ่ง + เสียง ออกระหว่างท่าไม้ 2) / No Animation ไม่มี combo.js — ไม่เกี่ยว
- ลง: .mcaddon ล็อก (1.0.67 ผู้ใช้ขึ้นไว้ — ต้องขึ้นอีกรอบก่อน import) / ตู้ 1.0.66 + .mcaddon / build_weapon_packs / build_release

## 24 ต.ค. 01:30 — ตีแล้วตัวหันตามกล้อง / ง้างหอก Lance หันตามเล็ง / No Animation: ธนูขยับตอนง้าง + หอกปาแบบตรีศูล
ผู้ใช้: "(คลิกรัว) ยังไม่ได้เหมือนเดิม งั้นก็ไม่ต้องก็ได้" (fix_swing_edge + combo.js รวมคลิก ยังอยู่ในแพ็ก — ไม่มีผลเสีย ถอดได้จาก _backup)
  + "ถ้าทำธนูให้ง้างตรงได้แล้ว ทำพวกอาวุธอื่นได้ไหม ให้เวลาตีมันจะได้ตรง ๆ ส่วนหอกตอนง้างก็ด้วย ให้หันหน้าตรงเหมือนธนู /
     เวลาง้างของธนูที่ไม่มีอนิเมชั่น เอาเวลาง้างของธนูจริง ๆ อนิเมชั่นง้างของตัวธนูเอาแค่อนิเมชั่นตัวธนูตอนง้างใน epicfight / หอกตอนปาเหมือนปา trident"
- `tools\face_follow.py [แพ็ก] [--dry]` (ใหม่ รันซ้ำได้) แพ็กหลัก:
  atk_face (mb_root ทุกเฟรม): PRoot y += q.target_y_rotation x v.mb_face_w / head หักล้าง — v.mb_face_w (pre_animation, แบบ fade เดิม)
    0 -> 1 ใน 0.1 วิ ตอน v.mb_in_attack (ท่าตี + เก็บท่าทุกไม้ ทุกของ) / คืน 0.25 วิ — ก้ม-เงยไม่ตาม / สกิลไม่ตาม
  ln_aim_look (ต่อท้าย hold_ln): แบบ bow_aim_look — PRoot ซ้าย-ขวา / PWaist ก้ม-เงยรอบแกนตั้งฉากทิศตัว (a = 0 ตอนเดิน/วิ่ง/ย่อ,
    -22.5 ตอนยืน/ลอย = -(PRoot หอก +22.5)) — ตรวจตัวเลข: สูตร = Ry(a)·Rx(tx)·Ry(a)ᵀ คลาด 0 ทั้ง a 52.5 (ธนู) และ -22.5
  ไฟล์: animations/core/mb_face_follow.animation.json / player.entity.json (init + pre + ชื่อย่อ) / mb_root / mb_arm_layer
  ตู้เสื้อผ้า: mb_root มี v.mb_ext -> merge3 ชน -> ใส่ atk_face ในตู้เอง (+ "!(v.mb_ext ?? 0.0)") + ตั้งฐาน _spear_merge_base ของ mb_root = แพ็กหลัก
- No Animation (build_noanim.py):
  bow_rig: ธนูในมือเก็บโครงใต้ bow_hand ทั้งชุด (ชื่อ/จุดหมุน/มุมเดิม) ใต้ bone ห่อ na_bow_frame (หมุน Q = ส่วนหมุนของการย้ายเดิม,
    จุด -> s·p + Qᵀt) = ท่ายืนตรงเมชที่เคยอบ (คลาด 1.4e-5) + ลูกที่พาดสาย (ซ่อนตอนไม่ง้าง)
  bow_anims / BOW_AC (RP/animations/na_bow + RP/animation_controllers/na_bow): ตัวคุม idle -> draw (main_hand_item_use_duration > 0)
    -> release (ปล่อยหลังง้าง >= 0.3 วิ = minDraw) — ท่า = Bow-Aim / Bow-Aim-End เฉพาะชิ้นใต้ bow_hand (ไม่เอามุมมือ) เวลาเท่าแพ็ก Epic Fight
    (ง้างเริ่ม 0.25 สุด 0.6 = fullDraw 12 tick) — "ธนูจริง" ตีความ = ธนูแพ็ก Epic Fight (ถ้าหมายถึงธนูของเกม 1 วิ ต้องยืดท่า + fullDraw)
  na_lance_raise: ง้างปา (use_animation spear = brandish_spear แขน x -157.5..-180) ปลายหอกเดิมชี้หลัง -> katana-main-1 [0, 0, 180]
    (= 180° รอบแกน x ของแขน) ปลายชี้หน้า แบบ animation.trident.wield_third_person_raise — มุมมองที่ 3 เท่านั้น
    (ไฟล์ท่าของเกมอ่านได้จาก C:\XboxGames\Minecraft for Windows\Content\data\resource_packs\vanilla\__brarchive\*.brarchive — JSON ต่อกันอ่านตรง ๆ ได้)
  validate ของ build_noanim รู้จัก RP/animation_controllers แล้ว
- ลง: .mcaddon ล็อก (1.0.68 ผู้ใช้ขึ้นไว้) / ตู้ 1.0.67 + .mcaddon / No Animation (1.0.216 — ขึ้นเองก่อน import) / build_weapon_packs / build_release
- (24 ต.ค. 02:00) ผู้ใช้เทส: ตีหันตามกล้อง / ง้างหอกหันตามเล็ง / No Animation ได้แล้ว "แต่โมเดลมีแท่งไรก็ไม่รู้มา" (รูป: แท่งดำยาวในมือตอนง้างธนู)
  สาเหตุ: bow_rig ใช้ dict(kat["katana-main-1"]) = ติดเมชใบคาตานะเดิมมาด้วย (ลายธนู = ดำ/ชมพู) -> ตัด poly_mesh/cubes ออก แล้วสร้าง No Animation + แพ็กแยก + ชุดส่งต่อใหม่

## 24 ต.ค. 04:50 — No Animation: ธนูตามที่ผู้ใช้เลื่อน / โล่กางกันแบบโล่ + ท่ากัน + เอา "ตีพิเศษ" ออก / มุมมองที่ 1 แพ็กมีอนิเมชั่น = ซ่อนอาวุธ
ผู้ใช้: "เหลือแก้โล่กับธนู แล้วก็มุมมองคนที่ 1" + ตอบคำถาม: โล่ = No Animation ทั้งหมด ("ตรง bar ยังมีเขียนตีพิเศษอยู่") / กาง = ย่อ (แบบ Bedrock) /
  ธนู = "ผมเลื่อนโมเดลให้มันเวลาง้างธนูมันโอเค" / มุมมองที่ 1 = "ปิดไม่ให้เห็นอาวุธที่ทำในมุมมองที่ 1 ให้หมดเลย"
- ธนู NA: ผู้ใช้แก้ na_bow.geo.json ใน "Epic Fight - อาวุธทั้งหมด\ไม่มีอนิเมชั่น" (04:35, Blockbench) = เลื่อนชุดในมือ D [-18, 16.82, -0.18]
  + pivot katana-main [-1, 17, -0.18] = สุทธิ 1 หน่วยตามแกนแขน -> สำรอง `_backup\user_na_bow_edit_*` + คัดลอกไปไว้ในแพ็ก No Animation
  (ไม่มีหัว "สร้างโดย" = build_noanim ใช้ไฟล์เดิมทุกรอบ) ⚠ แก้โมเดลธนูใหม่ = ต้องลบไฟล์นั้นให้สร้างใหม่ หรือแก้ในไฟล์นั้นเอง
- โล่ NA (build_noanim): guard_na.js ย่อถือโล่ = playAnimation animation.mb.na_shield_block (แขนขวา [-20, -30, -25] = shield_block_main_hand ของเกม,
  มุมมองที่ 1 = 0) + attachable na_shield_block_item (katana-main-1 = shield_face() [57.5, 21.47, -33.12]: หน้าลาย (+z ไฟล์ — ด้านที่หันออกตอนสะพายหลัง)
  ชี้หน้า แนวยาวตั้งตรง) + world.beforeEvents.entityHurt (try — ถ้ามีใน @minecraft/server 2.7.0) ยกเลิกดาเมจ: mbs_block = สาเหตุชุด damage_sensor
  แพ็กหลัก (entityAttack/projectile/ระเบิด/sonicBoom/maceSmash/thorns/ramAttack) / mbs_guard = ทุกอย่างยกเว้น void — ไม่มี event = Resistance V แบบเดิม
  lore.js NA: patch_lore_na ถอดแถว extra "ตีพิเศษ: พุ่งโล่"
- มุมมองที่ 1 (แพ็กมีอนิเมชั่น): เดิมอาวุธมือหลักซ่อนอยู่แล้วทุกชิ้น (ตัวผู้เล่นมุมมองที่ 1 = vanilla_body) / DEMON Spell เรขาคณิตว่าง —
  เหลือขวานมือซ้าย (axe-fp-off) -> mb_axe.json invis + "|| c.is_first_person" (สำรอง _backup\fp_hide_*)
- ลง: No Animation (1.0.216) / .mcaddon ล็อก (1.0.70 — ต้องขึ้นก่อน import) / ตู้ 1.0.68 / build_weapon_packs / build_release

## 24 ต.ค. 05:25 — โปรแกรมตู้ (Auto Clothes V2) build ไม่ผ่าน: "เกราะนูนตามอก: เติม player.entity.json ไม่ได้ (Expecting value: line 553 column 82)"
- ผู้ใช้ลบหมวด Models/Outfit/อก แล้วนำเข้าหัว 69 ชุด -> โปรแกรมเข้าขั้นเกราะนูนตามอก + ขยายช่อง mb:wd_1 เป็น 96 ครั้งแรก -> พัง
- สาเหตุ: companion_mode.load_json_tolerant(_text) / host_mode.load_json_tolerant ตัดได้แค่ // ต้นบรรทัด (+ ท้ายบรรทัดแบบเดาที่ห้ามมี ")
  แต่ player.entity.json ของ Epic Fight มีคอมเมนต์ท้ายบรรทัด ("...;",   // (19 ต.ค.) ...) ตั้งแต่ 18-19 ต.ค.
- แก้ที่โปรแกรมตู้: ทั้ง 3 ที่ใช้ addon_lock.strip_json_comments (รู้จักสตริง) — สำรอง V2\Back-up\_backup_tools_jsoncomments_*
  ทดสอบ build บนสำเนาตู้ (ชุดที่ผู้ใช้นำเข้า 69 ชุด): ผ่าน / validate ผ่าน (ยกเว้น _backup_capacity ที่โปรแกรมสำรองไว้ในโฟลเดอร์ตู้ — นอก BP/RP ไม่เข้าแพ็ก)
  ⚠ โปรแกรมเปิดค้างอยู่ต้องปิดแล้วเปิดใหม่ถึงจะใช้โค้ดใหม่
- (05:45) build ผ่านแล้วแต่ในเกม "ตัวหายมาแต่หัว": chest_armor.patch_entity.insert_after_last หาแนวแทรกด้วย m.end() ของแพทเทิร์นที่ลงท้าย \s*,?
  -> บรรทัด wd_c3_32 (ท้ายก้อน geometry หลังขยายช่องเป็น 96 ไม่มีจุลภาค) \s* กินขึ้นบรรทัดใหม่ -> แทรก wd_a_none / wd_a2_1 / wd_ac2_1 หลัง "},"
  = ชั้น description / mb_wd_armor_2 อ้าง Geometry ที่ไม่มี = ตัวผู้เล่นหายทั้งตัว
  แก้: line_end จากบรรทัดที่ match เริ่ม (m.start()) — สำรอง V2\Back-up\_backup_tools_jsoncomments_*\chest_armor.py / ทดสอบบนสำเนาตู้ที่พัง: ซ่อมได้
  validate_pack.py: + ตรวจ Geometry/Texture/Material ที่ RC ของผู้เล่นอ้างต้องมีใน description + key หลุดชั้น description
    + เลือก player.entity.json ใต้ RP ก่อน + ข้ามโฟลเดอร์ _backup* (โปรแกรมตู้สำรองไว้ในโฟลเดอร์ตู้)
## 24 ต.ค. 06:15 — ตู้ที่ผู้ใช้ build ใหม่ (หัว 69 ชุด / ตู้ 1.0.72) -> ส่งต่อทุกแพ็กตู้
ผู้ใช้: "ได้ละ เอาไปใส่ในนั้นให้หน่อย เป็นระบบ" -> validate ตู้ผ่าน 0 / .mcaddon ตู้ล็อกใหม่ / build_weapon_packs (ชุดตู้เสื้อผ้าอ่านจากตู้) / build_release
- merge_into_wardrobe.post_fix: ข้าม controller.render.mb_wd_* (ช่องตู้ — โปรแกรมตู้ตั้งเงื่อนไขเอง เช่น mb_wd_2 ซ่อนชุดอกตอนใส่เกราะ)
  เดิมบังคับเงื่อนไขตาม D = ทับของโปรแกรมตู้ทุกครั้งที่รวม (สำรอง _backup\merge_into_wardrobe_*.py)
- ผู้ใช้ทำ "Epic Fight - ส่งให้คนอื่น\1 อาวุธทั้งหมด.zip" (05:04 — ข้างในครบ 1/2/3) -> สำรอง _backup\user_release_zip_* แล้วทำ zip ชื่อ/โครงเดิมจากไฟล์ใหม่หลัง build_release
