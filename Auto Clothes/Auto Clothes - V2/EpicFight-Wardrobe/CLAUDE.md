# EpicFight-Wardrobe — คู่มือส่งต่องาน

สร้าง 24 ก.ย. 2026 ตาม `C:\Users\Admin\Downloads\prompt.txt` — คุยภาษาไทย ศัพท์เทคนิคอังกฤษ / ผู้ใช้ import เข้าเกมและทดสอบเอง / ห้ามเดา ต้องอ่านไฟล์จริง

**ตัวจริงอยู่ที่ `E:\Auto Clothes\EpicFight-Wardrobe`** (ย้ายเข้าระบบตู้เสื้อผ้า E: 25 ก.ย. ตามที่ผู้ใช้สั่ง "เชื่อมกับตู้เสื้อผ้านี้")
- โปรแกรมตู้ที่ใช้ = `E:\Auto Clothes\tools` (รุ่นใหม่กว่าตัวใน Downloads: มีถังขยะ `_trash`, มิเรอร์ Epic Fight, ระบบ "แทนที่ส่วนของตัว" ของตัวเอง)
- สำเนาเก่าที่ `Downloads\New folder (2)\Auto Clothes\EpicFight-Wardrobe` = รุ่นวันที่ 24 ไม่อัปเดตแล้ว (ลบทิ้งได้ถ้าผู้ใช้ตกลง)
- ไฟล์ติดตั้ง: `E:\Auto Clothes\EpicFight-Wardrobe.mcaddon` (6.5 MB ไม่มีไฟล์ต้นทางของชุดปน)
- ดูหัวข้อ 9 สำหรับงานวันที่ 25

## 0. กฎเหล็กจากผู้ใช้
- **ห้ามแตะขวาน** (ผู้ใช้แก้เองจนใช้ได้ "แก้ขวานแบบดึงเชื่อมอีกที่นึง" เกือบท้อ) — ไฟล์อาวุธทุกตัวในแพ็กนี้ = ของ `Epicfight - axe` ตรงไบต์
  (2 ต.ค.) ผู้ใช้แก้ท่าขวานเองใน rig ของแพ็กหอก แล้วรวมเข้ามาพร้อมหอก (§20) — ขวานในนี้ = ของแพ็กหอกแล้ว ยังห้าม Claude แก้ขวานเอง
- **ห้ามแก้**: `Downloads\ตัวอย่างแอดออนที่จะทดสอบ\*` / `Downloads\New folder (8)\*` / `Auto Clothes\Clothes\` / `Downloads\Epicfight - axe\` (ต้นฉบับที่ใช้งานได้)
- **ห้ามรัน `build_player.py` กับแพ็กนี้** (จาก `Epic Fight - backup - Copy\tools\`) — entity/RC/attachable มีของที่ผู้ใช้แก้ขวานไว้ (mb_axe_loc, คลิป f_off/t_off/off_hide, head_look คีย์ `head`) ตัวสร้างไม่รู้จัก → เขียนทับแล้วขวานพัง
  ทุกอย่างในแพ็กนี้แก้มือแบบเติมเฉพาะจุด (ค้นหา `EpicFight-Wardrobe (24 ก.ย.)` ในไฟล์)

## 1. ที่มา
| ส่วน | มาจาก |
|---|---|
| BP/RP ทั้งหมด (583 ไฟล์) | ก๊อปตรงไบต์จาก `Downloads\Epicfight - axe` (ผู้ใช้แก้ขวานเองแล้วใช้ได้) |
| manifest | ใหม่: ชื่อ `EpicFight-Wardrobe [BP]/[RP]`, UUID ใหม่ทุกตัว (ติดตั้งคู่กับ Epic Fight เดิมได้ แต่**ห้ามเปิดพร้อมกัน**), v1.0.0, BP↔RP พึ่งกัน, เพิ่ม `@minecraft/server-ui 2.0.0` |
| ของในตู้ (รูป/โมเดล/ไอคอน) | `Auto Clothes\Wardrobe-EpicFight` (ของที่นำเข้าจาก `New folder (8)` ไว้แล้ว) — เทียบแล้วโมเดล 7 ตัวตรงกับต้นฉบับใน New folder (8) ทุกไบต์ |
| `wardrobe.json` / ไฟล์ตู้ใน RP/BP | สร้างด้วยโปรแกรมตู้ (`Auto Clothes\tools\build.py`) โหมดแอดออนเดียว |

## 2. ของที่เปลี่ยนจาก `Epicfight - axe`
### ฝั่ง Epic Fight (แก้มือ)
| ไฟล์ | เปลี่ยน |
|---|---|
| `BP/entities/player.json` | + property `mb:wd_hide` (0-15, ตู้ตั้ง) / `mb:hide` (0-15, compat.js ตั้ง) / `mb:extanim` (0-1) |
| `RP/entity/player.entity.json` | + initialize ค่าเริ่ม / + ท้าย pre_animation: `v.mb_hide_head/body/arms/legs` (บิต 1/2/4/8 ของ wd_hide OR hide) และ `v.mb_ext` |
| `RP/render_controllers/mb_player.rc.json` | RC ตัวคน + `part_visibility` ซ่อน `head` / `PBody1-2` / `P*Arm1-2` / `P*Leg1-2` ตามบิต (คีย์ไม่มีขีดทั้งหมด) |
| `RP/animation_controllers/mb_root.ac.json` | `v.mb_ext` = 1 → เปิด `root` (ตัวคุมท่า vanilla) ในมุมมองที่ 3 + ปิด c.mb_body/arm/leg, head_look, item_hold, swim_pose (c.mb_fx คงไว้) |
| `BP/scripts/compat.js` (ใหม่) + `main.js` | ใช้ร่วมกับแอดออนอื่น — ยกตรรกะจาก compat.js ของ 4 Axe (ผู้ใช้ออกแบบ 21 ก.ย.) ตัดทรงแขนออก เพิ่มสกินหัวช่องหมวก |

### ฝั่งตู้เสื้อผ้า (โปรแกรมเขียน — แก้ผ่านโปรแกรมเท่านั้น)
`wardrobe.json`, `wardrobe_protocol.json`, `BP/scripts/{cosmetics,menu_ui,wardrobe}.js`, `BP/items/cosmetic_menu.json`,
`RP/models/entity/wardrobe_c1..3.geo.json`, `wardrobe_placeholders.geo.json` (เหลือเฉพาะช่องว่าง), `RP/textures/wardrobe/*`,
ช่วงของตู้ใน `en_US.lang` / `item_texture.json` / บรรทัด import ท้าย `main.js`
ของในตู้: **ชุด 27** (`mb:wd_skin`) · **หัว 2** Anastasia H1/H2 (`mb:wd_1`) · **โมเดลเป็นชุด 5** ranka/yanyu/ravella/squid/หู yanyu (`mb:wd_2`) · **ทรงหน้าอก 1** ลายตามชุด (`mb:wd_3`)

## 3. แอดออนตัวอย่าง 5 ตัว (ไม่แก้ของเขาเลย อ่านสถานะจากภายนอก)
| แอดออน | แตะผู้เล่นยังไง | ทำอะไรให้ |
|---|---|---|
| Titan Emote V2 | `playAnimation` ตรง ๆ (คีย์ bone vanilla) ไม่มี tag, ยกเลิกด้วยการกดย่อ | ใช้ไอเทม `titan:emote` → `mb:extanim`=1 จนกดย่อ/ครบ 300 วิ |
| Player-Revival by S7D | tag `revival_incapacitated/receiving_help/providing_help` + ท่า `animation.s7d.cpr` | มี tag = `mb:extanim`=1 |
| tk_1546 (aerastudio) | ไอเทม `aerastudio:skin_*` สวมช่องหมวก วาดหัว+ผม+โมเดลของมันเองบน bone `head` | สวมอยู่ = บิตหัวใน `mb:hide` (ซ่อนหัวจริง ไม่ให้สองหัวซ้อน) |
| MultiHealthBar / tr-health-bar | แก้แค่ `ui/hud_screen.json` + title ขึ้นต้น `hp:` | ไม่ต้องทำ — Epic Fight ใช้ actionbar ไม่ชน (สองตัวนี้แก้ไฟล์ UI เดียวกัน อาจชนกันเองถ้าเปิดคู่) |
- ท่าของอีโมท/Revival คีย์ bone vanilla (body/head/rightArm…) ซึ่งเป็น "แม่" ของ bone P* → ถ้าท่า Epic Fight เล่นต่อจะบวกกันเละ → ระหว่างนั้นปิดท่า Epic Fight ให้ตัวละครขยับแบบผู้เล่นปกติ
- แอดออนอื่นเข้าโหมดนี้เองได้: ติด tag `mb_ext` / `/scriptevent mb:ext on|off`
- เมนูตั้งเอง: `/scriptevent mb:menu` (ซ่อนหัว/ตัว/แขน/ขา, หยุดท่า Epic Fight ชั่วคราว) / `/scriptevent mb:hide 0-15|head,body,arms,legs`
- ปรับรายการได้ที่ `CFG` หัว `BP/scripts/compat.js` (tag, ไอเทมอีโมท, prefix สกินหัว)

## 4. หัวซ้อน — สาเหตุและที่แก้
1. **หัวโมเดลหันไม่ตรงหัวจริง**: `wardrobe_protocol.json` เดิมจดโครง `body > head > PHead` และแขวนหัวบน `PHead`
   แต่ผู้ใช้เปลี่ยนโมเดลตัวคนเป็น `body > PHead > head` (head = ตัวถือกล่องหัว + หันตามสายตา `mb.head_look`)
   → ลำดับการหมุนต่างกัน ตอนท่าโยกหัว (PHead มี position ในคลิป ~13px) + หันมอง หัวจริงโผล่ทะลุหัวโมเดล
   → โปรแกรมตู้ (โหมดแอดออนเดียว) อ่านโครงจาก `EpicFight_body.geo.json` จริงทุกครั้ง + แขวนหัว/หมวกบน `head`
2. **หัวสองหัววาดทับที่เดียวกัน**: โมเดลหัวแบบกล่อง (Anastasia/Ranka/Yanyu/Ravella) มีกล่องหัวขนาด/ตำแหน่งเท่าหัวผู้เล่นพอดี
   → ตรวจแล้ว "ครอบหัวมิดทุกด้าน 100%" → ใส่แล้วซ่อนหัวจริง (`hide: 1` ใน cosmetics.js → `mb:wd_hide`)
   ตั้งเองได้ที่ชิ้นใน `wardrobe.json`: `"hide": ["head"]` / `"hide": 0`
3. สกินจากตู้ (`mb:wd_skin`) แทนเท็กซ์เจอร์ของตัวคนทั้งตัวอยู่แล้ว (ไม่ได้วาดซ้อน)

## 5. โปรแกรมตู้เสื้อผ้า (`Auto Clothes\tools`) — เพิ่มโหมดแอดออนเดียว
สำรองไฟล์ก่อนแก้: `Auto Clothes\_backup_tools_24sep\` / คู่มือข้อ 7.3
- `companion_mode.py`: `is_single()` (ตั้งไว้ / ชี้ตัวเอง / มีโปรโตคอล+entity Epic Fight), `sync_skeleton_from_body()`, `auto_hide_bits()`,
  ไม่ลบไฟล์ผู้เล่น, คืนของว่างแทนลบ, placeholders เฉพาะช่องว่าง, merge main.js/item_texture/lang, `HIDE_PROP` + `hide` ใน cosmetics.js
- `wardrobe_core.py`: build เช็กโหมดแอดออนเดียวก่อนทุกโหมด / **กันปุ่ม «🧹 ลบไฟล์ที่ไม่ได้ใช้»** (โหมดปกติกวาด models/entity ทั้งโฟลเดอร์ = จะลบโมเดลตัวคน/อาวุธ) / กัน `--rebase-vanilla`
- `wardrobe_web.py`: เปิดครั้งแรกไม่เข้าโหมดแทรก (โหมดแทรกเขียนลงไฟล์ผู้เล่น) / ปุ่มเข้าเกมไม่ยัดแพ็กซ้ำ
- `build.py`: `--single` / `templates/companion/wardrobe.js`: `pushHide()` / `config.json`: ชี้ที่อยู่จริง (D:\ ไม่มีแล้ว)
- ทดสอบแล้ว: build ซ้ำตรงไบต์ทั้งแพ็ก / โหมดแพ็กแยกเดิมยังทำงาน (ทดสอบบนสำเนา ไม่แตะ Wardrobe-EpicFight)

## 6. ตรวจแล้ว (scratchpad `verify_efw.py`)
JSON 398 ไฟล์อ่านได้ / geometry 125 ไม่ซ้ำ / animation 246 ไม่ซ้ำ / alias ใน RC ประกาศครบ + ไฟล์มีจริงครบ /
คีย์ part_visibility ไม่มีขีด / โครงโมเดลซ้อนตรงโมเดลตัวคนทุก bone / สคริปต์ 13 ไฟล์ parse ผ่าน / property ที่สคริปต์ใช้มีใน BP ครบ

## 7. ยังไม่พิสูจน์ในเกม
1. ใส่หัว Anastasia + ชุดใดก็ได้ → เห็นหัวเดียว ไม่กระพริบ / เงยหน้า-ก้มหน้า-ท่าตีโน้มตัว หัวโมเดลตามหัวจริง
2. ถอดหัว → หัวจริงกลับมา / โมเดลเป็นชุด squid/หู/หน้าอก ไม่ซ่อนหัว (ตั้งใจ)
3. Titan Emote: เลือกท่า → ตัวละครทำท่าอีโมทล้วน ๆ (ไม่มีท่า Epic Fight บวก) / กดย่อ → กลับท่า Epic Fight
   (ข้อจำกัด: เปิดเมนูอีโมทแล้วกดยกเลิก/กล้อง/เครดิต ก็เข้าโหมดหยุดท่าจนกว่าจะกดย่อ — รู้ไม่ได้ว่าเลือกอะไรในฟอร์มของเขา)
4. Revival: ล้ม / ทำ CPR / ถูกช่วย → ท่าของ Revival ล้วน ๆ
5. tk_1546 สวมช่องหมวก → หัวจริงหาย เหลือหัวสกินของเขา (ดูด้วยว่าท่าตีโน้มตัวแล้วหัวของเขาตามไหม — โครงเขาไม่มี PHead)
6. ขวาน/มีดคู่/คาตานะ ต้องเหมือน `Epicfight - axe` ทุกอย่าง

## 8. ⚠ ที่รู้แล้วแต่ไม่ได้แตะ (อาวุธ — ผู้ใช้สั่งห้าม)
`RP/models/entity/axe-epicfight.geo.json` / `dagger-epicfight.geo.json` เป็นไฟล์ตกค้างที่ไม่มีใครอ้าง แต่มี bone ชื่อเดียวกับอาวุธจริง
(`axe-main`, `dagger-main*`) พร้อม `binding` (`'rightarm'` พิมพ์เล็ก = ไม่มีในโครง) — เกมจับ binding ตามชื่อ bone ข้าม geometry
→ เคยเป็นสาเหตุ "ขวาน/มีดคู่ในมือไม่ขึ้น" ทั้ง 16 รอบในโปรเจกต์ backup-Copy
ถ้ามีดคู่ในมือยังไม่ขึ้น: ย้ายสองไฟล์นี้ออกจาก RP แล้วจะขึ้น (ต้องถามผู้ใช้ก่อน)
`mb_worn_head.geo.json` (`geometry.mob_head/player_head` bone `head` binding `'head'`) ไม่มีไฟล์ในแพ็กอ้าง แต่เป็น id ของ **vanilla** (หัวม็อบที่สวม) = ทับของเกม **ต้องมี**
`mb_player_armor.geo.json` (`geometry.player.armor.*`) ก็ทับ vanilla เหมือนกัน + attachable `minecraft:*` 294 ไฟล์ = ไอเทม vanilla ให้เกาะโครง Epic Fight — **ห้ามถือว่าเป็นไฟล์ไม่ใช้**
`models/player-model/EpicFight.geo.json` ไม่มีใครอ้าง แต่ผู้ใช้แก้ไฟล์นี้เอง (24 ก.ย. 20:22 = โมเดลต้นฉบับ Blockbench) — ไม่แตะ
`textures/entity/texture snow 2 all.png` (137 KB) ไม่มีใครอ้าง ไม่รู้ที่มา — ถามผู้ใช้ก่อนลบ

## 9. งานวันที่ 25 ก.ย. — ย้ายเข้าระบบ E: + เคลียร์ไฟล์ไม่จำเป็น + แก้ "ลบ/ถอดชุดแล้วไม่ออก"
ผู้ใช้สั่ง: "เชื่อมกับตู้เสื้อผ้านี้ (E:\Auto Clothes) / เคลียร์ไฟล์ที่ไม่จำเป็น / แก้ระบบที่ลบหรือเอาเสื้อผ้าชิ้นนั้นออกแต่ระบบไม่เอาออกให้"
**ยกโหมดแอดออนเดียวเข้าโปรแกรม E:** (รุ่น E: พัฒนาต่อไปอีก ห้ามก๊อปโปรแกรม Downloads ทับ — แพตช์ทีละจุด)
สำรองก่อนแก้: `E:\Auto Clothes\_backup_tools_25sep\` (companion_mode / wardrobe_core / wardrobe_web / wardrobe_studio / game_launch / build / templates / web\app.js / config / คู่มือ)
- `companion_mode.py`: โหมดแอดออนเดียวครบแบบรุ่น Downloads + ใช้ `hide` ของ E: ก่อน ไม่ได้ตั้งค่อยตรวจ "ครอบหัวมิด" เอง + cosmetics.js มี `id` ประจำชุด และ `SLOT_PROPS`
- `wardrobe_web.py` / `app.js`: โหมดนี้ไม่มิเรอร์/ไม่ยัดซ้ำ (เข้าเกม = แพ็กนี้แพ็กเดียว) + ป้าย «แอดออนเดียว (Epic Fight + ตู้)»
**บั๊ก "ลบ/ถอดแล้วไม่ออก" — มี 4 ต้นเหตุ แก้ครบ ทดสอบแล้ว**
| ต้นเหตุ | อาการ | แก้ |
|---|---|---|
| ในเกมจำชุดด้วยเลขลำดับ | ลบชุด 3 → คนใส่ชุด 5 กลายเป็นใส่ชุด 6 | `templates/companion/wardrobe.js` จำด้วยไอดี (ค่าเลขเก่าแปลงให้ตอนเข้าเกม) |
| `restore()` ข้ามหมวดที่ค่า 0 | ลบชุด/หมวดที่ใส่อยู่ → ค่าค้างในตัว (สกินที่ลบ = ตัวล่องหน) | ส่งทุกหมวดซ้ำ + `resetUnused()` ล้างช่องที่ไม่มีหมวดใช้ (ถอดทั้งหมดด้วย) |
| 🧹 นับไฟล์ที่ build สร้าง | โหมดคู่เลขค้าง ~30 ตลอด กดแล้วไม่ลด + ถังขยะบวม | `prune_unused_assets` ข้าม `textures/wardrobe/*`, `wardrobe_c*.geo.json` |
| ลบไฟล์ก่อน build | build พัง = แพ็กค้างครึ่ง ๆ | เว็บ `mutate` + เดสก์ท็อป `_build_then_clean`: build ก่อน ผ่านแล้วค่อยลงถังขยะ |
- ทดสอบโปรแกรม (สำเนา + ถังขยะทดสอบ): ลบชุด 3, 27 + ลบหมวด chest → ลงถังขยะ 6 ไฟล์พอดี / ไฟล์ Epic Fight ไม่โดน / 🧹 = 0 / ช่องสกินจริง 25 + ว่าง 7
- ทดสอบในเกม (Node รัน `wardrobe.js` จริงกับผู้เล่นจำลอง `test_ingame.mjs`): ตัวใหม่ผ่าน 15/15 / **ตัวเก่าไม่ผ่าน 7 ข้อ** (ยืนยันว่าเป็นบั๊กที่ผู้ใช้เจอ)
**เคลียร์ไฟล์ไม่จำเป็น**
- ตัดไฟล์ต้นทางของชุด (รูปสกิน/ลายโมเดล/โมเดล 41 ไฟล์) ออกจากของที่เข้าเกม — build ก๊อปไปเป็นไฟล์ช่องเสียบแล้ว เกมไม่ใช้ตัวต้นทาง
  (`game_launch.wardrobe_source_files` ใช้ทั้ง inject / export_mcaddon / install_to_game — ไฟล์ยังอยู่ในโฟลเดอร์ให้โปรแกรม build) → .mcaddon 8.7 → 6.5 MB
- ไม่ย้าย `RP/textures/wardrobe/README.txt` (คำอธิบายช่องว่างแบบแพ็กแยก ใช้ไม่ได้แล้ว) มาด้วย
- ของในระบบ E: ที่ไม่ได้แตะ: `Map\backups` (โปรแกรมหมุนเวียนเอง 5 ไฟล์) / แพ็กเก่าในโลกแม่แบบ `World\` (ถูกล้างแทนที่ตอนกดเข้าเกม) / `Clothes\` (ห้ามแก้ — มีไฟล์ค้างจริง 101 ไฟล์)

**โมเดลที่ใช้ลายสกิน (อก/ตัว/แขน) ต้องตามทั้งสกินผู้เล่นและชุดในตู้** (ผู้ใช้ 25 ก.ย.: "โมเดลต้องตามทั้งคู่")
- โหมดลาย 3 แบบของชิ้นโมเดล: `mb:wd_Km` 0 = ไฟล์ของชิ้น / **1 = `@outfit` ใส่สกินในตู้อยู่ใช้ `wd_skin_N` ไม่ใส่ใช้ `Texture.default`** / 2 = `@player` สกินผู้เล่นอย่างเดียว
  → โหมด 1 คือ "ตามทั้งคู่" อยู่แล้ว (RC `mb_wardrobe.rc.json` + entity + BP property ครบ ไม่ต้องแก้ฝั่งแพ็ก)
- ชิ้น `chest` (หมวด "อก") ถูกเพิ่มเป็น `@player` → สลับเป็น `@outfit` ผ่าน API ของโปรแกรมที่เปิดอยู่ (`/api/outfit/texture`) → cosmetics.js `mode: 1`
  ในเกม `restore()` ส่ง mode ใหม่ให้เองตอนเข้าเกม ไม่ต้องใส่ใหม่
- โปรแกรม: หน้าต่าง «สลับสกิน» เดิมเช็กแค่ `@player` → ชิ้นที่เป็น `@outfit` ติ๊กช่อง "ไฟล์" ไว้ (กดสลับเฉย ๆ = กลายเป็นไฟล์แรก) → แก้แล้ว
  + ค่าเริ่มต้นของโมเดลที่ไม่มี png เป็น `@outfit` (ปุ่มหลักในหน้าเพิ่มชุด / นำเข้า zip ที่มีแต่โมเดล) ป้าย «ตามชุดในตู้ + สกินผู้เล่น»
  สำรองก่อนแก้: `_backup_tools_25sep\outfit_mode\` — ค่าเริ่มต้นฝั่ง `wardrobe_web.py` มีผลหลังเปิดโปรแกรมใหม่
- ตอนนี้ตู้ยังไม่มีหมวด «เปลี่ยนลายทั้งตัว» → โหมด 1 = สกินผู้เล่นไปก่อน จะเห็นผลต่างตอนเพิ่มหมวดสกิน

## 10. ล็อกชุดให้เฉพาะคน (ชื่อ Xbox) — 25 ก.ย. (ใช้ได้ทั้ง Clothes ปกติ และแพ็กนี้)
ผู้ใช้สั่ง: "อยากให้คนๆนี้เห็นแค่อันนี้เท่านั้น … ยัดทั้งโฟลเดอร์ ชื่อ xbox แล้วมีโฟลเดอร์ข้างใน accessories กับ head แล้วมีสกินด้วย"
ตัวอย่างโครง (อ่านอย่างเดียว): `C:\Users\Admin\Downloads\Clothes\{DMSASANS,XxSHARKxXs}\` — รูปตรง ๆ = สกิน / `head\` `accessories\` = หมวด
| ส่วน | ที่แก้ |
|---|---|
| ข้อมูล | `wardrobe.json` ตัวเลือกมี `"owners": ["XxSHARKxXs"]` (ว่าง/ไม่มี = ทุกคน) — `wardrobe_core.clean_owners/owner_key/set_owners` |
| cosmetics.js | ตัวเลือกมี `owners: ["xxsharkxxs"]` (ตัวเล็ก ตัดเว้นวรรค/#) ทั้งโหมดปกติ (`_build_cosmetics_js` + `id`) และ `companion_mode._write_cosmetics_js` |
| สคริปต์เกม | `templates/companion/{wardrobe,menu_ui}.js` + ใหม่ `templates/standalone/{wardrobe,menu_ui}.js` — `canUse/optionsFor/categoriesFor`, `get()` ถือว่าชุดคนอื่น = ไม่ใส่, `restore()` ล้างทิ้ง, tag `wd_admin` เห็นทุกชุด |
| โหมดปกติ | build ใส่สคริปต์รุ่นใหม่ให้ถ้าไฟล์ยังเป็นของโปรแกรม (ตรงกับแม่แบบ Clothes / มี `auto-clothes:template`) — สำรองเดิมที่ `BP/scripts/_wardrobe_backup/` / host mode ก็ใช้แม่แบบนี้ |
| เว็บ | ปุ่ม «👤 นำเข้าโฟลเดอร์ชื่อ Xbox» (`bulk_analyze(mode="owners")` → `_owner_plan`, ลากโฟลเดอร์มาวางก็ตรวจโครงเอง `_looks_like_owner_tree`), ตารางตรวจแก้ชื่อ/เจ้าของ/หมวดทีละแถว, `bulk_commit` สร้างหมวดใหม่ตามชื่อโฟลเดอร์, ช่อง 👤 ในหน้าเพิ่มชุด, ปุ่ม «👤 เจ้าของ» (`/api/outfit/owners`) |
- ทดสอบบนสำเนา (scratchpad `owner_ws/`, `owner_test.py`, `test_owner.mjs`, เว็บทดสอบพอร์ต 8791): นำเข้า 10 ชุด 2 คน ทั้งสองโหมด build ผ่าน /
  Node รัน wardrobe.js จริงกับผู้เล่นจำลอง ผ่านทุกข้อ (คนละชื่อไม่เห็นของกัน / Steve ไม่เห็นของล็อก / wd_admin เห็น 10 / ใส่ของคนอื่นไม่ได้ / ค่าค้างถูกล้าง / ค่าเลขเก่าแปลงเป็นไอดี)
- **ยังไม่ได้นำเข้าเข้าแพ็กจริง** — แพ็กนี้มีหมวดโมเดล 2 หมวดแล้ว (models, อก) + head + accessories = 4 เกินที่ Epic Fight รับ (3)
  ต้องให้ผู้ใช้เลือก: ใส่ head เข้าหมวด models เดิม (Anastasia ซ้ำกันอยู่แล้ว) หรือลบหมวดเก่า
- สำรองทั้งหมดก่อนแก้: `E:\Auto Clothes\_backup_owner_lock_25sep\` (tools + แพ็กนี้ + Clothes + config.json)
- (บ่าย) ผู้ใช้นำเข้าเองแล้วทั้ง Clothes และแพ็กนี้ (หมวด skin / accessories / head / อก) → ใช้ได้ เหลือบั๊ก 4 ข้อ แก้ตาม §11

## 11. แก้หลังผู้ใช้เทส (25 ก.ย. บ่าย) — สำรองก่อนแก้ `_backup_owner_lock_25sep\fix_25sep_pm_before\`
| บั๊ก | สาเหตุ | แก้ |
|---|---|---|
| **ใส่เกราะแล้วใส่หู เกราะค้าง** (Epic Fight) | เกราะ = attachable ไม่ระบุ binding → ยึดโครงของ render controller **ตัวแรกที่ทำงาน** (คอมเมนต์เดิมในไฟล์ entity บอกไว้แล้ว) — `mb_wd_1..3` อยู่ก่อน `mb_player_body` พอใส่หู ช่องตู้เลยกลายเป็นตัวแรกที่ทำงานในมุมมองที่ 3 | ย้าย `mb_wd_1..3` ไปท้ายลิสต์ใน `RP/entity/player.entity.json` (แก้มือ — build โหมดแอดออนเดียวไม่แตะ entity) **ห้ามย้ายกลับ** |
| ไอคอนหมวดหน้าแรกไม่ตรงกับที่ใส่ | ใช้รูปชิ้นแรกของหมวดเสมอ (และเป็นของที่ล็อกให้คนอื่นได้) | `wardrobe.iconFor()` ทั้ง templates/companion และ standalone |
| Clothes: โมเดลหัวไม่ตามตัว | โหมดปกติใช้ไฟล์โมเดลตรง ๆ — Anastasia มีแค่ bone `head` ไม่มีแม่ | `Builder._build_overlay_geometries` แขวนบนโครง vanilla (`VANILLA_PROTO`) ด้วย `rehang_on_skeleton` + `prune_skeleton` → `wardrobe_overlays.geo.json` / entity ชี้ `geometry.wdv_*` |
| Clothes: หัวสกินทับโมเดลหัว | โหมดปกติไม่มีระบบซ่อนส่วนของตัว | ใช้ `auto_hide_bits` / `"hide"` ของทะเบียน → part_visibility ของ `player.third_person` (head/hat …) ตามค่าที่ถอดจาก slot |
- ทดสอบบนสำเนา (`owner_ws/Clothes_now`, `EFW_now`, `build_copy.py`, `test_icon.mjs`): build ผ่านทั้งสองโหมด / ไอคอนผ่าน 5/5 ทั้งสองโหมด / ล็อกเฉพาะคนยังผ่าน
- **ยังไม่ได้ build ของจริง** — ผู้ใช้กด build เองทั้ง Clothes และแพ็กนี้ (entity ของแพ็กนี้แก้แล้วโดยตรง)
- ⚠ ถ้าสร้าง entity ใหม่จากโปรเจกต์ Epic Fight เดิม (`build_player.py`) ต้องวาง `mb_wd_*` หลัง `mb_player_body` ด้วย

## 12. สกินปรสิต เซิฟ 2 + .bbmodel + ขยายช่อง (25 ก.ย. เย็น)
เซฟเวอร์ชันก่อนทำ: `E:\Auto Clothes\_versions\2026-09-25 v1 ล็อกเฉพาะคน\` (+ .zip) — ผู้ใช้สั่ง "เซฟเวอร์ชั่นนี้เป็นเวอร์ชันล่าสุด จะได้ไม่หาย"
ต้นฉบับ (อ่านอย่างเดียว ห้ามแก้): `Downloads\สกินปรสิต เซิฟ 2 (ทั้งหมด)-20260925T072133Z-1-001\` — 49 โฟลเดอร์ `N) discord` + docx (Xbox/ตัวโรล/อก)
- ของทั้งหมดเป็น **หัว** (png หัวอย่างเดียว 21 / json+png 14 / bbmodel 15) ไม่มีสกินเต็มตัว / 27) s4lfishlenser = แอดออน → แยกไว้ `E:\Auto Clothes\_แยกไว้ทำทีหลัง\`
- ผู้ใช้เพิ่ม: สกินหัว (png) "เหมือนปอยผม" ต้อง **ซ้อน** กับสกิน default/สกินตู้ได้ → หัวมาตรฐาน inflate 0.05 / หมวก 0.55, registry `"hide": 0`
  โมเดลหัว → `"hide": ["head"]` (แทนหัวจริง)
| ส่วน | ที่ทำ |
|---|---|
| `tools/model_tools.py` (ใหม่) | `convert_bbmodel` (box uv ส่งออกแบบ Blockbench — **`uv_offset` [0,0] ไม่ถูกเขียนลงไฟล์**, หลายรูป = หลายลาย หรือรวม atlas), `extract_head`, `std_head_geo`, `classify_skin`, `read_profile_docx`, `uv_fit`, `normalize_block` (ไฟล์ 1.8/1.10) |
| `wardrobe_web.py` | inbox รู้จัก .bbmodel/.docx/แอดออน, `_profile_plan` (โฟลเดอร์มี docx), `_prepare_model` (id ใหม่ตามเจ้าของ + ตัดหัว), อกจาก docx (`_chest_target`/`_create_chest` ใช้ `tools/templates/chest.geo.json`), หมวดหัวตัดเหลือหัวตอนเพิ่มทีละชุด |
| `companion_mode.ensure_capacity` | หมวดเกินช่อง → ขยายทีละ 32: BP range / alias ใน entity / `mb_wardrobe.rc.json` (ternary แบ่งครึ่ง `wardrobe_rc_json`) — สำรองที่ `_backup_capacity\` build ซ้ำไม่แก้ซ้ำ |
- ทดสอบบนสำเนา (`owner_ws/EFW_p3`, `Clothes_p4`, `EFW_ui3` ผ่านหน้าเว็บ): นำเข้า 55 หัว + อก 7 คน build ผ่านทั้งสองโหมด /
  `verify_capacity.py` ประเมิน ternary ทุกค่า 0..64 + ลายตามตัว 0..32 ถูกหมด, alias ครบ, geometry id ไม่ซ้ำ / แผ่นรวมหัว 57 ชิ้น (`heads_sheet.png`) ดูแล้วปกติ
- **ยังไม่ได้นำเข้าของจริง** และยังไม่ได้เทสในเกม — ความเสี่ยงหลัก: RC ยาวขึ้น (c2 = 64 ช่อง) ถ้าตัวละครหาย ดู ContentLog แล้วย้อนจาก `_backup_capacity`
- ⚠ ทดสอบบนสำเนาต้องแก้ `wardrobe.json -> companion.epicfight` ให้ชี้สำเนาเอง ไม่งั้นอ่านโปรโตคอลของตัวจริง (ขยายซ้ำทุก build)

## 13. ~~ยัดแอดออน matthias voorhees เข้าแพ็กนี้~~ — **เอาออกแล้ว 26 ก.ย.**
> ใส่ไปเพราะเข้าใจผิด: ผู้ใช้สั่ง "เอาแอดออนนี้เข้า epicfight" แต่ตอนนั้นในโปรเจกต์มีไฟล์แอดออนอยู่ตัวเดียวคือ `matthias.mcaddon.zip`
> ตัวที่ผู้ใช้หมายถึงจริง ๆ คือ **Ryuzaki Lunaria - Animation** (§17) ซึ่งเพิ่งชี้ path มาให้ทีหลัง
> ผู้ใช้เจอว่าลบของในตู้จนหมดแล้วตัวนี้ยังค้าง (เพราะไม่ได้อยู่ในระบบตู้ เป็นไอเทมแยกเหมือนขวาน) -> สั่ง "เอาออก"
> **ลบแล้ว 8 ไฟล์ + คีย์ไอคอนใน `item_texture.json` + โฟลเดอร์ว่าง `RP/textures/models/`**
> ตรวจหลังลบ: ไม่เหลือคำว่า matthias/jeft ในไฟล์ไหนเลย · ไอเทมเหลือ 6 ตัว ไอคอนชี้ไฟล์ที่มีจริงครบ · build ผ่าน · `.mcworld` ไม่มี matthias แล้ว (9.7 -> 5.6 MB)
> สำรองไฟล์ที่ลบ: `_backup_matthias_25sep\removed\` · ต้นฉบับ: `_แยกไว้ทำทีหลัง\สกินปรสิต เซิฟ 2\27) s4lfishlenser\matthias.mcaddon.zip`
> ด้านล่างเก็บไว้เป็นบันทึกว่าตอนนั้นใส่ยังไง (เผื่ออยากเอากลับ)

### (บันทึกเดิม) วิธีที่เคยใส่ไว้
ผู้ใช้สั่ง: "เอาแอดออนนี้ ให้ใช้งานได้ … เอาไปในแอดออน epicfight ใส่เข้าไปในนั้นเลย"
ต้นฉบับ: `_แยกไว้ทำทีหลัง\สกินปรสิต เซิฟ 2\27) s4lfishlenser\matthias.mcaddon.zip` (Xbox: Satdelachanx / ตัวโรล: Matthias Voorhees)
= แอดออนสกินของเครื่องมือ **jeft V072** (ไม่ใช่แอดออนสกิล/พลัง) — ไอเทมสวมช่องรองเท้าที่วาดโมเดลหัว+ปอยผมบน bone `head`
**ไม่ได้เข้าระบบตู้** — ก๊อปไฟล์ของเขาตรงไบต์เข้าแพ็กนี้เฉย ๆ (ไม่มีล็อกเจ้าของ ไม่โชว์ในเมนูตู้) สำรอง: `_backup_matthias_25sep\`
| ไฟล์ | ที่วาง |
|---|---|
| `matthias_voorhees_1_78bd_item.json` | `BP/items/` |
| `matthias_voorhees_1_78bd_attach.json` | `RP/attachables/` |
| `matthias_voorhees_1_78bd_model.geo.json` | `RP/models/entity/` |
| `matthias_voorhees_1_78bd_rc.json` | `RP/render_controllers/` |
| `matthias_voorhees_1_78bd_icon.png` | `RP/textures/items/` |
| `_base.png` / `_base_emissive.png` / `_base.texture_set.json` | `RP/textures/models/custom/` (โฟลเดอร์ใหม่) |
| `matthias_voorhees_1_78bd_icon` | เติมใน `RP/textures/item_texture.json` (ไฟล์เดียวที่แก้ของเดิม) |
- ตรวจแล้ว: ไอดีไม่ซ้ำกับของเดิมเลย (item 5 / attachable 298 / geometry 177 / rc 13) · อ้างอิง geometry+rc+texture ครบ · item id = attachable id · 8 ไฟล์ตรงไบต์กับต้นฉบับ
- ไอเทม `jeft:matthias_voorhees_1_78bd` สวมช่อง `slot.armor.feet` → `/give @s jeft:matthias_voorhees_1_78bd`
- attachable ไม่ระบุ binding → ยึดโครงของ RC ตัวแรกที่ทำงาน = `mb_player_body` (ดู §11 — `mb_wd_*` อยู่ท้ายลิสต์แล้ว) โครงนั้นมี bone `head`/`body` ตรงกับโมเดลของเขา
- ยังไม่ได้เทสในเกม: หัวตามหัวจริงไหม / ปอยผมหลัง (แผ่น 13x11 ที่ z=+3.1) ทะลุตัวตอนท่าตีโน้มตัวไหม / ชนกับหัวในตู้ถ้าใส่พร้อมกัน (ซ้อนสองหัวแน่ ๆ ถ้าใส่คู่)
- `entity_emissive_alpha` + `.texture_set.json` = ส่วนเรืองแสงของเขา ไม่แตะ

## 14. "ใส่หัวแล้วปอยผมหาย" — แผ่นปอยผมจากชั้นนอกของตัว (25 ก.ย.)
ผู้ใช้: "สกินหัว ที่ใส่แล้วต้องมีปอยผมลงมา แต่ใส่หัวแล้วปอยผมหาย / ใช้เป็นแบบทับกับชุดได้ แล้วก็สกิน default"
**สาเหตุ**: สกินหัวหลายตัววาดปอยผมที่สยายลงมาไว้ที่ **ชั้นนอกของตัว (jacket) ของผัง 64x64** — ด้านหน้า uv (20,36) 8x12 / ด้านหลัง uv (32,36) 8x12
โมเดลหัว (`wd_std_head` = กล่องหัว + ชั้นหมวก) กับโมเดลหัวของผู้ทำส่วนใหญ่ไม่มีอะไรวาดตรงนั้น -> ปอยผมหาย (ตัวจริงก็วาดไม่ได้ เพราะตัวใช้ลายของชุด/สกินผู้เล่น ไม่ใช่ลายหัว)
**วิธีแก้**: เติม "แผ่นแบน" สองแผ่นเข้า bone หัว ตามโมเดลที่ผู้ใช้ให้มาเอง (`tools/templates/hair_head.geo.json` = `geometry.rl_ryuzaki_head`)
| แผ่น | ตำแหน่ง | uv | เห็นเมื่อ |
|---|---|---|---|
| หลัง | origin [-4, 12, **3.5**] size 8x12x0 | (32,36) = jacket ด้านหลัง | ปอยผมสยายห่างหลัง 1.5 |
| หน้า | origin [-4, 11.75, **-2.3**] size 8x12.5x0 | (20,36) = jacket ด้านหน้า | ปอยผมแนบอก |
- ⚠ แผ่นหน้าของต้นฉบับอยู่ที่ z **-2.25** = ระนาบเดียวกับชั้นนอกของตัวเป๊ะ ๆ (ตัว 8x12x4 ที่ z -2 + inflate 0.25) สองชั้นวาดที่เดียวกัน = กระพริบ
  -> เลื่อนออกเป็น **-2.3** (หลัก +0.05 เดียวกับ `STD_HEAD_INFLATE` / `STD_HAT_INFLATE`) **ห้ามเลื่อนกลับ**
- แผ่นทั้งสองมีลายเฉพาะหน้า `north` (หน้าอื่นกว้าง 0 แบบที่ Blockbench ส่งออก) ตามต้นฉบับทุกค่า
| ที่แก้ | อะไร |
|---|---|
| `tools/model_tools.py` | `hair_cubes` / `jacket_hair(รูป)` / `uses_uv` / `hair_needed(โมเดล, รูป)` / `add_hair_planes` / `std_head_id` + `std_head_geo(front=, back=)` |
| `tools/wardrobe_web.py` | `_profile_plan`: png หัวล้วน -> เลือกหัวมาตรฐาน 1 ใน 4 แบบ (`wd_std_head` / `_f` / `_b` / `_fb`) ตามลายในรูป · `_prepare_model`: โมเดลหัว -> เติมแผ่นให้ถ้ารูปมีลายแต่โมเดลไม่ได้ใช้ uv นั้น (ปอยผมอยู่ใน key แคช + ต่อท้าย geometry id กันชนเมื่อโมเดลเดียวหลายลาย) |
| `tools/templates/hair_head.geo.json` | โมเดลต้นฉบับที่ผู้ใช้ให้มา (อ้างอิง) |
- **เกณฑ์**: พื้นที่ uv ช่องนั้นมีพิกเซลไม่โปร่งใส >= 2% = มีปอยผม / โมเดลที่กิน uv ช่องนั้นอยู่แล้ว > 15% = ผู้ทำวาดเองแล้ว ไม่เติมซ้ำ
  (perinwza007 / eeeesmi / prit170 / smxlxxx2 / h3l3na45 / maypewdekuan / jeongmin6556 / natnicha21687 = วาดเองแล้ว)
**ย้อนแก้ของที่นำเข้าไปแล้วใน `Clothes` (55 หัว)** — สคริปต์ครั้งเดียว `retro_hair.py` (อยู่ใน scratchpad) สำรองก่อนแก้: `_backup_hair_25sep\Clothes\`
- หัวมาตรฐาน 12 ตัว -> ย้ายไป `geometry.wd_std_head_f` (4) / `_b` (4) / `_fb` (4) ไฟล์ใหม่ใน `RP/models/entity/` (registry `hide: 0` เหมือนเดิม = ไม่ซ่อนหัวจริง ซ้อนบนสกินตู้/สกิน default ได้)
- โมเดลหัว 5 ตัว (anastasia_h1/h2, patsaporn02, whxsqz_ryuzaki_zayuri, xillm010267) -> เติมแผ่นในไฟล์โมเดลเดิม (ตัวละ 1 ชุด ไม่มีใครใช้ร่วม)
- build ผ่าน / ตรวจครบ 55 ช่อง: texture ↔ geometry ↔ ซ่อนหัวจริง ตรงกับทะเบียนทุกช่อง / เรนเดอร์ดูแล้วปอยผมโผล่ถูกด้าน (`geo_render`)
- ยังไม่ได้เทสในเกม: ปอยผมทะลุตัวตอนย่อ/ว่ายน้ำไหม (แผ่นแขวนบน bone หัว = โยกตามหัว ไม่ใช่ตามตัว — ตามที่ผู้ใช้ออกแบบมา)
- ⚠ แพ็กนี้ (EpicFight-Wardrobe) **ยังไม่ได้ทำ** — ตู้ของแพ็กนี้ไม่มีหัวแบบ png ล้วน (มีแต่โมเดลหัว Anastasia 2 ตัวที่วาดปอยผมเองแล้ว) ถ้านำเข้าหัว png เมื่อไหร่ โปรแกรมจะเลือกแผ่นให้เอง

## 15. กู้ตู้ EpicFight-Wardrobe + ย้ายค่าระบบมาอิง `Auto Clothes - V2` (25 ก.ย. เย็น)
**เหตุ**: 25 ก.ย. 16:39 ตู้ของแพ็กนี้ถูกล้างว่าง (`categories`/`models` = ว่าง, ไฟล์ของตู้ 29 ไฟล์หายจาก RP, ช่อง c1 ขยายเป็น 64)
ไม่ใช่จาก build ของ `Clothes` (Clothes ตั้ง `companion: null` = โหมดปกติ เขียนลงตัวเองเท่านั้น) — ฝั่ง Epic Fight เองไม่โดนอะไร
**กู้จาก** `_versions\2026-09-25 v1 ล็อกเฉพาะคน\EpicFight-Wardrobe\` — สำรองสถานะก่อนกู้ไว้ที่ `_backup_ef_restore_25sep\`
- คืน 29 ไฟล์ (`dmsasans_*` / `xxsharkxxs_*` / `wardrobe_c1-3.geo.json` / ลายใน `textures/entity/*` / ไอคอนใน `textures/ui/bunny/`) + `wardrobe.json`
- **ไม่คืน** ไฟล์ที่ build สร้างเอง (cosmetics/menu_ui/wardrobe.js, entity, mb_wardrobe.rc.json, protocol, placeholders, manifest) — ของปัจจุบันใหม่กว่า ปล่อยให้ build เขียนใหม่
- ได้ตู้กลับมาเท่าเดิม: สกิน 5 / accessories 3 / หัว 2 / อก 1 · ไฟล์ในทะเบียนครบ · build โหมดแอดออนเดียวผ่าน · `--check` ไม่มี error
- ช่อง c1 คงไว้ที่ 64 (ไม่ย้อนกลับเป็น 32) — BP range 0-64 / alias ใน entity 65 ตัว / geometry มีจริงครบ ตรงกันหมด
- ของ §13 (matthias) รอดทั้งตอนถูกล้างและตอนกู้ — 8 ไฟล์ + คีย์ไอคอนใน `item_texture.json` ครบ
**ค่าระบบ** (ผู้ใช้: "อิงค่าระบบในนี้ E:\Auto Clothes\Auto Clothes - V2")
| ที่ | เดิม | ใหม่ |
|---|---|---|
| `config.json` `roots` | `E:\Auto Clothes` | `E:\Auto Clothes\Auto Clothes - V2` |
| `config.json` `library_roots` | + `E:\Auto Clothes` | + `E:\Auto Clothes\Auto Clothes - V2` (Project moon 2 ตัวคงไว้) |
| `config.json` `game.world_template` | `E:\Auto Clothes\World` (ไม่มีจริง) | `...\Auto Clothes - V2\World` (มี level.dat) |
| `config.json` `game.map_dir` | `E:\Auto Clothes\Map` | `...\Auto Clothes - V2\Map` |
| `EpicFight-Wardrobe\wardrobe.json` `companion.epicfight` | `E:\Auto Clothes\EpicFight-Wardrobe` (ไม่มีจริง) | `...\Auto Clothes - V2\EpicFight-Wardrobe` |
- `scan_addons` เห็นแค่ 2 ตัวที่ถูกต้อง (`Clothes`, `EpicFight-Wardrobe`) ไม่ปนโฟลเดอร์สำรอง/`_versions`
- `Clothes\wardrobe.json` -> `merge_with` เคยชี้ `D:\Project moon\Epic Fight\Epic Fight 4\Epic Fight` (ไดรฟ์ D: ไม่มีแล้ว) build เตือนทุกครั้งแล้วข้าม — **ผู้ใช้สั่งล้างทิ้ง** ตั้งเป็น `[]` แล้ว สำรองไฟล์เดิม `_backup_hair_25sep\Clothes_wardrobe_before_mergeclear.json`
  ไม่กระทบอะไร: `merge_with` = เอาไฟล์ผู้เล่นของแอดออนอื่นมารวมตอน build (โหมดปกติ) ของที่หายไปคือ "การรวมกับโฟลเดอร์ที่ไม่มีอยู่จริง" เท่านั้น — build ผ่านเหมือนเดิม ไม่มี error

## 16. UI หน้าเว็บ: กล่องทะลุจอ ปุ่มล่างกดไม่ได้ (25 ก.ย. เย็น)
ผู้ใช้: "Ui ของหน้าเว็บทะลุ มองไม่เห็นปุ่มตอนยัดไฟล์ไปแล้ว" — สำรองก่อนแก้ `_backup_ui_25sep\`
**สาเหตุ**: `.modal-box` ไม่มี `max-height` เลย สูงตามเนื้อในไปเรื่อย ๆ
ตารางตรวจก่อนนำเข้า (`ownerReview` / `bulkReview`) = หมายเหตุหลายบรรทัด + แถวตั้งค่า + ตาราง 46vh + แถวปุ่ม
พอยัดไฟล์เยอะ กล่องสูงเกินจอ -> ทะลุออกทั้งบนและล่าง และ `body { overflow: hidden }` ทำให้เลื่อนหน้าตามไปกดไม่ได้
| ที่แก้ | อะไร |
|---|---|
| `web/style.css` | `.modal` + `padding: 16px` · `.modal-box` + `max-height: 100%` + `display: flex; flex-direction: column` · `.modal-body` + `flex: 1 1 auto; min-height: 0; overflow: auto` (เนื้อในเลื่อนแทน) · `.modal-title` / `#modal-input` / `.modal-buttons` + `flex: 0 0 auto` (ตรึงหัว/ปุ่ม) · เพิ่ม `.modal-box.wide` = `min(1040px, 96vw)` |
| `web/app.js` | `modal()` รับ `wide: true` -> ใส่คลาส `wide` · ใส่ให้ `ownerReview` + `bulkReview` (ตาราง 7 คอลัมน์ กล่อง 520px เดิมแคบไป) |
- วัดจริงบนหน้าจำลอง (ตาราง 55 แถว + หมายเหตุ 14 บรรทัด) ที่ใช้ `style.css` ตัวจริง:
  **เดิม** จอ 1280x720 -> กล่อง top -83 / bottom 803, ปุ่มอยู่ที่ 751-784 = นอกจอ และหน้าเลื่อนไม่ได้ (`scrollHeight <= innerHeight`)
  **ใหม่** กล่อง 16-704 ปุ่มเห็นครบ เนื้อในเลื่อนได้ · จอเล็ก 1000x560 ก็ยังพอดี (16-544) ไม่มีแถบเลื่อนแนวนอน
- แก้แค่ CSS + 3 บรรทัดใน app.js — **ต้องรีเฟรชหน้าเว็บแรง ๆ (Ctrl+F5) ถึงจะเห็นผล** (เบราว์เซอร์แคช style.css/app.js ไว้)

## 17. ยัดแอดออน Ryuzaki Lunaria - Animation เข้าแพ็กนี้ (25 ก.ย. เย็น)
ผู้ใช้สั่ง "ทั้งหมด" = เอาทุกส่วนรวมทั้งตู้ของเขาเอง · ต้นฉบับ (ห้ามแก้): `E:\Project moon\Addon general\Ryuzaki Lunaria\Ryuzaki Lunaria - Animation`
v1.1.3 โดย WardenBlast Studios — ระบบสกิลตัวละคร **ryuzaki** 4 สกิล (`ryu_surge` / `ryu_mark` / `ryu_cage` / `ryu_nova`)
+ ตู้ของตัวเอง (ไอเทม `rl:wardrobe`) + ฐาน morph (component_group 5,020 / event 5,024 / ท่า `animation.morph.*`) + พาร์ทิเคิล 15 · เสียง 4 · fog 1
สำรองก่อนแก้: `_backup_rl_25sep\` (7 ไฟล์ที่ถูกแก้) · สคริปต์ครั้งเดียว `merge_rl.py` (scratchpad)
**ไม่มีไอดีชนกับ Epic Fight เลย** (ท่า/ตัวคุมท่า/RC/พาร์ทิเคิล/โมเดล/ไอเทม) ชนแค่ชื่อไฟล์
| จุด | ทำยังไง |
|---|---|
| ชื่อไฟล์สคริปต์ซ้ำ 4 (`main`/`cosmetics`/`wardrobe`/`menu_ui`) | ย้ายของเขาทั้งชุด 7 ไฟล์ไป `BP/scripts/rl/` **ไม่แก้โค้ดเขาเลย** (import กันเองแบบ relative) + `main.js` ของแพ็กนี้เติม `import "./rl/main";` |
| `BP/entities/player.json` | merge: +component 1 / +component_group 5,020 / +event 5,024 — ของเดิม (property `mb:*` 11 ตัว) ไม่ถูกแตะ ค่าที่ซ้ำกันไม่มีเลย |
| `RP/entity/player.entity.json` | + `textures.rl_head` / `geometry.rl_head` / ท่า 53 ตัว / `pre_animation` 5 บรรทัด |
| ⚠ `pre_animation` | **ข้าม `variable.helmet_layer_visible = 1.0;` ของเขา** (แพ็กนี้ตั้ง `v.helmet_layer_visible = !query.has_head_gear;` อยู่ — ทับแล้วหมวกเพี้ยน) รวมข้ามทั้งหมด 10 บรรทัดที่ซ้ำแนวคิดกัน |
| ⚠ `scripts.animate` | **ไม่เติม `"root"`** — แพ็กนี้ใช้ `mb_root` ซึ่งเปิด/ปิด `root` ให้เองตาม `v.mb_ext` (ดู §3) เติมไปจะเล่นสองชั้นซ้อนกัน |
| ⚠ `controller.render.rl.player` | **ไม่เอามา** — มันวาดตัวคน vanilla (`Geometry.default`) ทับ ซึ่งแพ็กนี้วาด `mb_player_body` เองอยู่แล้ว = ตัวซ้อนสองตัว |
| หัวซ้อน (ผลจากข้อบน) | RC ตัวนั้นเป็นตัวที่ซ่อนหัวจริงตอน `mark_variant == 1` → ย้ายไปใช้ระบบของแพ็กนี้แทน: `compat.js` เพิ่ม `CFG.markVariantHeads: [1]` + `markVariant()` → ติดบิตหัวใน `mb:hide` |
| `controller.render.rl.head` | ต่อ**ท้ายสุด**ของลิสต์ RC — `mb_player_body` ยังเป็นตัวแรกที่ทำงาน (เกราะยึดโครงถูกตาม §11) |
| ตัวคุมท่า | ไฟล์ของเขาเปลี่ยนชื่อเป็น `rl_player.animation_controllers.json` — ⚠ ข้างในนิยาม `controller.animation.player.root` + `first_person_attack` ซึ่งเป็น **id ของ vanilla** = ทับของเกม ตั้งใจให้เป็นแบบนั้น (ตอน `mb:extanim`=1 จะได้ท่า morph ของเขา) |
- ตรวจแล้ว: JSON ทั้งแพ็กอ่านได้ 0 พัง · ไอดีไม่ซ้ำเลย (item 7 / attachable 299 / geometry 189 / RC 14 / ตัวคุมท่า 9 / ท่า 304 / พาร์ทิเคิล 46) · rl_head ชี้ไฟล์ที่มีจริง · ไอคอน+เสียงครบ · สคริปต์ 20 ไฟล์ `node --check` ผ่าน · build โหมดแอดออนเดียวผ่าน
- ไอเทม: `mb:ryuzaki_lunaria` (ตุ๊กตาสกิล — กด = ร่าย / ย่อ+กด = สลับสกิล) · `rl:wardrobe` (เมนูตู้ของเขา แยกจาก `bunny:cosmetic_menu`)
- **ยังไม่ได้เทสในเกม** ที่ต้องดู: ท่า morph ไม่ตีกับท่า Epic Fight / ใส่หัว Ryuzaki แล้วหัวจริงหายจริงไหม / สกิล 4 ตัวร่ายได้ / พาร์ทิเคิล+เสียงมา / ขวาน-มีดคู่-คาตานะยังปกติ

### 4 บั๊กที่เจอตอนเทสรอบแรก — อ่าน ContentLog ของเกม (สำคัญมาก)
`C:\Users\Admin\AppData\Roaming\Minecraft Bedrock\logs\ContentLog*.txt` — เกมเขียนทุกครั้งที่เข้าโลก บอกสาเหตุตรง ๆ ใช้ไฟล์นี้ก่อนเดาเสมอ
| อาการในเกม | สาเหตุจริง | แก้ |
|---|---|---|
| `InvalidArgumentError: The event rl:model_1 does not exist on minecraft:player` + ข้อความของ RL ว่า "มีแอดออนอื่นทับไฟล์ตัวผู้เล่น" | `-> components -> minecraft:pushable: this component was found in the input, but is not present in the Schema` → **ตัวผู้เล่นทั้งไฟล์โหลดไม่ผ่าน** event หายหมดทั้ง 5,028 ตัว | เอา `minecraft:pushable` (คอมโพเนนต์เดียวที่ RL เพิ่ม) ออก — ใช้ไม่ได้กับ `format_version 1.26.30` ของแพ็กนี้ (RL เขียนไว้ที่ 1.21.0) และแพ็กนี้มี `minecraft:pushable_by_block` ซึ่งเป็นตัวใหม่แทนอยู่แล้ว |
| `TypeError: cannot read property 'subscribe' of undefined at rl/menu_ui.js:179` → main.js ทั้งไฟล์ error | `world.beforeEvents.chatSend` ถูกเอาออกจาก `@minecraft/server` 2.x แล้ว (RL เขียนไว้สมัยรุ่นเก่า) | เช็กก่อนใช้แบบเดียวกับ `menu_ui.js` ของแพ็กนี้ (มี `before?.subscribe` / fallback `afterEvents`) + เปลี่ยนคำแชทเป็น `!ryuzaki` / `!head` (`!menu` `!wear` เป็นของตู้หลัก) |
| `register command rl:wardrobe failed: Custom Command Enum namespaces must match. Namespace 'rl' does not match existing namespace 'bunny'` | Bedrock บังคับว่าคำสั่งที่ลงทะเบียนในแพ็กเดียวกันต้อง namespace เดียวกันหมด แพ็กนี้จอง `bunny` ไว้แล้ว | เปลี่ยนเป็น `bunny:rl_wardrobe` / `bunny:rl_give` / `bunny:rl_unwear` |
| `mb:ryuzaki_lunaria \| controller.render.item_default \| friendly name 'texture.enchanted' not found` | attachable ของ RL ประกาศแต่ `default` แต่ `controller.render.item_default` ของเกมขอ `enchanted` ด้วย | เติม `enchanted` ทั้ง materials/textures ตามแบบ attachable vanilla ในแพ็กนี้ (`entity_alphatest_glint` / `textures/misc/enchanted_item_glint`) |
- ⚠ คอมโพเนนต์ที่ component_group ของ RL ใช้มี 10 ชนิด (`scale` 5,001 กลุ่ม / `skin_id` / `interact` / `mark_variant` / `spell_effects` / `rideable` / `nameable` / `timer` / `raid_trigger` / `damage_sensor`) ตรวจแล้วอยู่ใน schema ครบ

### บั๊กที่ 5 — "หัวไม่ไปกับตัว" (เคสเดียวกับ §4)
`geometry.rl_ryuzaki_head` ของเขาแขวนบน bone ชื่อ vanilla ล้วน (`root > waist > body > head`)
แต่ Epic Fight ขยับ bone `P*` ของตัวเอง (`PHead` / `PBody1-2`) ท่าเลยไม่ลงไปถึงหัวของเขา = หัวลอยนิ่ง ไม่ตามท่าตี/ก้ม/เงย
**แก้**: แขวนใหม่บนโครง Epic Fight ด้วยเครื่องมือเดิมของโปรแกรมตู้ — `rehang_on_skeleton(blk, id เดิม, wardrobe_protocol.json, attach_hint="head", prefix="rlh_")` + `prune_skeleton`
ผลลัพธ์ (โครงเดียวกับหัวในตู้ `wardrobe_c1` เป๊ะ): `PRoot > root > waist > PWaist > body > PHead > head > rlh_head (5 ลูกบาศก์)` — id เดิม ลูกบาศก์ครบ 5
สำรองไฟล์ก่อนแก้: `_backup_rl_25sep\RP\models\entity\ryuzaki_head.geo.json`
⚠ ถ้าอัปเดตแอดออน RL ใหม่ทับ ต้องแขวนใหม่ทุกครั้ง (ไฟล์ต้นฉบับของเขาเป็นโครง vanilla เสมอ)
- ⛔ **ห้ามติดตั้ง `Ryuzaki Lunaria - Animation.mcaddon` แยกเข้าเกมอีก** — อยู่ในแพ็กนี้แล้ว ถ้ามีสองตัวจะทับ `minecraft:player` กันเอง
  อาการ: ในเกมขึ้น `InvalidArgumentError: The event rl:model_1 does not exist on minecraft:player` + ข้อความของเขาว่า "มีแอดออนอื่นทับไฟล์ตัวผู้เล่นอยู่"
  (25 ก.ย. 17:47 ผู้ใช้เจอเคสนี้ — โลกนั้นมีแพ็กชื่อ `BP` + `BP_6464fbd8` ทับกัน ไม่มี Epic Fight อยู่เลย ไม่เกี่ยวกับแพ็กนี้)

### เข้าผิดโลก — แก้ที่ชื่อโลกแม่แบบแล้ว
กด «เข้าเกม» ทีนึง = เกม import โลก**ใหม่**เพิ่มอีกอัน ชื่อ "My World" เหมือนกันหมด → หลงเข้าโลกเก่าบ่อยมาก (เจอ 3 รอบใน 1 ชม.)
เปลี่ยนชื่อโลกแม่แบบเป็น **`EpicFight-Wardrobe (V2)`** แล้ว — แก้ทั้ง `World/levelname.txt` และ `LevelName` ใน `World/level.dat`
(level.dat ของ Bedrock = header 8 ไบต์ `<ii` version+ขนาด แล้วตามด้วย NBT little-endian / แก้ TAG_String `LevelName` ต้องอัปเดตทั้ง u16 ความยาวของ string และเลขขนาดใน header — ตรวจแล้ว `size == len(raw)-8`)
สำรองไฟล์เดิม: `_backup_rl_25sep\World\{level.dat,levelname.txt}`

## 18. Clothes: "ใส่แล้วไม่เห็นสกินตัว เห็นแต่หัว" (29 ก.ย.) — แก้ที่โปรแกรม ใช้กับทั้งสองแพ็ก
ผู้ใช้: "อันธรรมดาที่เป็น clothes ใส่แล้วไม่เห็นสกินตัว เห็นแค่หัว ทำให้เหมือน epicfight แต่แค่ตู้เสื้อผ้า"
**สาเหตุจริง** (ดูจากถังขยะ `_trash\Clothes\20260929_15*`): ผู้ใช้นำเข้ารูป `1.png` ด้วย "นำเข้าทีเดียว" แบบ **มีแต่รูป**
→ กติกาเดิม "ทุกรูป = ชุดสกินทั้งตัว ชื่อ 1,2,3" ไม่ได้เช็กรูป แต่ `1.png` เป็น**สกินหัวล้วน** (`classify_skin` = head, ตัว/แขน/ขาโปร่งใส)
→ ลายของทั้งตัวถูกแทนด้วยรูปที่ตัวโปร่งใส = ตัวหาย เห็นแต่หัว
- **ไม่ใช่เรื่อง Clothes ต่างจาก EF**: RC ตัวคนของ EF (`mb_player_body`) ก็ "แทนที่" ลายทั้งตัวเหมือนกัน (ternary ตาม `v.mb_wd_skin`) ใส่รูปหัวล้วนเป็นสกินก็ตัวหายเหมือนกัน
  ที่ EF ดูปกติเพราะตอนนั้นนำเข้าผ่าน "โฟลเดอร์ผู้เล่น (docx)" ซึ่ง `_profile_plan` เช็กรูปแล้วส่งหัวล้วนไปเป็นหัวซ้อนอยู่แล้ว
- ⚠ Clothes ไม่ได้จำกัด 3 หมวด: `add_category` ให้หมวดที่ 4 ใช้ช่องร่วม (`variant`) ได้ — ตั้งใจ (`stride_of` เข้ารหัส mixed radix ใส่พร้อมกันได้) ไม่ใช่บั๊ก
| ที่แก้ | อะไร |
|---|---|
| `tools/wardrobe_web.py` `bulk_analyze` | ทั้งกรณี "มีแต่รูป" และ "โฟลเดอร์ที่มีแต่รูป" → เช็กทีละรูปด้วย `_head_or_skin()` (ใหม่): สกินเต็มตัว = ชุดสกินทั้งตัวเหมือนเดิม / **หัวล้วน = หัวมาตรฐานซ้อน** (`std_head`, แผ่นปอยผมตาม `jacket_hair`) กติกาเดียวกับ `_profile_plan` · ถ้าทุกรูปเป็นหัว → โหมดใหม่ `heads` |
| `_route_heads()` (ใหม่) | หัวที่ปนมากับสกินเต็มตัว → ส่งไปหมวดหัวที่มีอยู่ (`_headlike`) / ไม่มี = `new_category` "Head" แบบโมเดล 3D |
| `bulk_commit` | `cat_id = it.category or ("" if it.new_category else req.category)` — เดิมชุดที่มีหมวดใหม่ของตัวเองตกไปหมวดที่เลือกบนสุด (หัวจะไปอยู่หมวดสกิน) · ownerReview ไม่ส่ง category บนสุดอยู่แล้ว = ไม่กระทบ |
| `web/app.js` `bulkReview` | โหมด `heads`: เลือกหมวดหัวก่อน / ไม่มีหมวดหัว = สร้าง "Head" (ไม่ใช่ "ชุดโมเดล") · โหมดปน: แถบเตือน "N รูปเป็นสกินหัวล้วน → ใส่เป็นหัวซ้อนในหมวดหัวให้เอง" + ป้าย "→ หมวดหัว (ซ้อน)" ท้ายแถว |
- ทดสอบบนสำเนา (`scratchpad/t_heads.py`, `save_config` ถูก stub — config.json จริงไม่ถูกแตะ):
  เคส 1 รูปหัวล้วนรูปเดียว → โหมด `heads` → หมวด Head / `geometry.wd_std_head` / `hide: 0` / part_visibility ไม่ซ่อนหัวจริง ✔
  เคส 2 หัวล้วน + สกินเต็มตัวปนกัน → สกิน "1" ลงหมวด Outfit (ช่อง variant) / หัวลงหมวด Head ที่สร้างให้ (ช่อง mark_variant) ✔ ไม่มี error
- ต้อง**เปิดโปรแกรมตู้ใหม่** (โค้ด Python โหลดค้างในหน่วยความจำ) + Ctrl+F5 หน้าเว็บ
- ⚠ พอร์ตชน: Addon Generator (`E:\Addon Gennerator\agent\launcher.py`) ก็ใช้ 8765 — เปิดพร้อมกันไม่ได้ ตัวไหนเปิดก่อนได้พอร์ต

## 19. โหมดแขนใหญ่/แขนเล็ก ของชุดสกินทั้งตัว (29 ก.ย.) — ตู้ธรรมดา (Clothes) เท่านั้น
ผู้ใช้: "ทำโหมดแบบ แขนใหญ่แขนเล็กได้ไหม"
**ปัญหาเดิม**: RC ตัวคนใช้ `Geometry.default` = โมเดลตามสกินของผู้เล่นเอง → ชุดที่วาดมาแขนเล็กแต่คนใส่ใช้สกินแขนใหญ่ (หรือกลับกัน) แขนเพี้ยน
(สกินในตู้เก่าของผู้เล่นปนกันจริง: dmsasans_1/3 + xxsharkxxs_1/2 = แขนเล็ก / dmsasans_2 = แขนใหญ่)
**vanilla มีโมเดลตัวคนสองแบบ** `geometry.humanoid.custom` (แขน 4 ช่อง) / `geometry.humanoid.customSlim` (แขน 3 ช่อง, mobs.json)
ตรวจแล้ว bone ตรงกันครบ 17 ตัว ต่างแค่ลูกบาศก์แขน → part_visibility / โมเดลซ้อนที่แขวนโครง vanilla ใช้ได้เหมือนเดิม
| ที่แก้ | อะไร |
|---|---|
| `model_tools.skin_arms(img)` | แขนเล็กไม่ใช้สองคอลัมน์ท้ายของผังแขน: ขวา x54-55 แถว20-31 **และ** ซ้าย x46-47 แถว52-63 โปร่งใส = `slim` / อื่น ๆ = `classic` / 64x32 = `classic` · ทดสอบกับ steve.png/alex.png ของ Mojang ทั้ง 64 และ 1024px ถูกหมด |
| `wardrobe.json` | ชุดสกินทั้งตัวมีช่อง `"arms": "classic" \| "slim"` (ไม่มี = ตามสกินผู้เล่นแบบเดิม) · `WardrobeData.set_arms()` |
| `wardrobe_core` | `ARMS_GEO` / `ARMS_ALIAS` (`wd_arms_classic` / `wd_arms_slim`) · `Builder.body_geometry()` → RC first/third person `geometry = Array.body_geo[index เดียวกับ Array.skins]` · entity ใส่ alias เฉพาะแบบที่มีชุดใช้ ของเก่าล้างทุก build · ไม่มีชุดไหนตั้งแขน = `Geometry.default` เหมือนเดิมทุกไบต์ |
| `wardrobe_web` | `add_outfit` หมวดสกิน → ตรวจแขนจากรูปให้เอง (`_detect_arms`) + log · API `/api/outfit/arms` (ปฏิเสธในโหมด Epic Fight) |
| `web` | ปุ่ม **💪 แขน** (ใหญ่ / เล็ก / ตามผู้เล่น) · บรรทัด "แขน" ในรายละเอียด · ป้าย 💪 ในรายการ |
- Epic Fight ไม่รองรับ: โมเดลตัว `EpicFight_body.geo.json` แขน 3 ช่องตายตัว (ผู้ใช้แก้ไฟล์นี้เอง §8) ถ้าจะทำต้องมีโมเดลตัวแขน 4 ช่องอีกชุด
- ทดสอบบนสำเนา (`scratchpad/t_arms.py`, config.json จริงไม่ถูกแตะ): เพิ่ม steve/alex → ตรวจได้ classic/slim เอง · build ผ่าน · `Array.body_geo` เรียงตรงกับ `Array.skins` ทุกช่อง · ลบค่าแขนหมด → กลับเป็น `Geometry.default` และ alias หาย
- ชุดที่เพิ่มก่อนวันนี้ไม่ถูกตรวจย้อนหลัง (ชุด "1" ใน Clothes ตรวจได้ว่าแขนเล็ก แต่ยังไม่ได้ตั้ง — ให้ผู้ใช้กดปุ่มเอง ไม่ได้แก้ wardrobe.json ขณะโปรแกรมอาจเปิดค้าง)

## 20. รวมหอก Dark Spear เข้าแพ็กนี้ (2 ต.ค. ค่ำ) — v1.0.23
(รวมรอบ 2 = 1.0.23: เสียงใหม่ของผู้ใช้ สกิล 3 ทั้งท่า + ตีไม้ 3 เป็น .wav / ลบไฟล์เสียงเก่า 2 ไฟล์ — สำรอง `_backup_spear_merge\20261002-194716`)
ผู้ใช้: "ทำรวมในระบบตู้เสื้อผ้าให้หน่อย แล้วก็ ให้ใช้งานร่วมกับแอดออนตัวอย่างได้ด้วย ห้ามแก้ในแอดออนตัวอย่าง"
- ต้นทาง = `E:\Project moon\Epic Fight\Epic Fight\EpicFight - Dark Spear` (หอก `mb:dark_spear` + สกิล 10-12 + เสียง/particle + ท่าขวานที่ผู้ใช้แก้ 2 ต.ค.)
  บันทึกฝั่งหอก = `E:\Project moon\Epic Fight\Epic Fight\CLAUDE.md`
- ตัวรวม: `E:\Project moon\Epic Fight\Epic Fight\tools\merge_into_wardrobe.py` (ไม่ใส่ `--write` = ดูอย่างเดียว)
  - รวม 3 ทาง (lib `merge3`): ฐาน = `Epicfight - can use` (ครั้งแรก) / ครั้งต่อไป = สแนปช็อต `Auto Clothes - V2\_spear_merge_base`
  - สำรองก่อนเขียนทุกครั้ง: `Auto Clothes - V2\_backup_spear_merge\<เวลา>\` (20261002-182213 = รวมหลัก, 20261002-182543 = สร้างตัวถือหอกใหม่)
  - ไฟล์ที่แพ็กนี้ไม่ได้แก้ → เอาของหอก (67 ไฟล์) / แก้ทั้งสองฝั่ง → รวมรายบรรทัด (8 ไฟล์) ชนกันแก้ตามกติกา:
    entity: รายการ RC / alias ของตู้คงไว้ + เติมของหอก · `BP/entities/player.json`: property ตู้ (`mb:wd_*`, `mb:hide`, `mb:extanim`) + `mb:skill` 0-12
    RC: เงื่อนไขดาบ `&& !(variable.mb_hold_spear ?? 0.0)` + `controller.render.mb_player_spear` ต่อจาก dagger · `item_texture`: ของตู้ + `dark_spear`
    ท่า (animations) ชน → เอาของหอก / ฝั่งตู้แค่ลบคอมเมนต์ → ของหอกลบคอมเมนต์
  - `mb_player_body_spear.geo.json` (ตัวคนตอนถือหอก) **ไม่คัดลอก** → สร้างใหม่จาก `EpicFight_body.geo.json` ของแพ็กนี้ (uv แขนของตู้ §8, PHead ใต้ PBody2)
  - ขึ้นเวอร์ชัน manifest ของแพ็กนี้ให้เอง (+1 patch ทุกครั้งที่ `--write`)
- ลำดับ RC ตัวคน: body, sword, axe, dagger, spear, axe_loc, wd_1..3, rl.head · RC ตัวคนยังมี part_visibility 12 บรรทัด + สลับ `Geometry.mb_player_body_spear` ตอนถือหอก
- หลังรวม (หอกย้ายหัวไป `body > PBody1 > PBody2 > PHead > head`):
  - รันโปรแกรมตู้ `python tools\build.py --addon "...\EpicFight-Wardrobe" --single` → `wardrobe_protocol.json` จดโครงใหม่ (ตู้ว่างอยู่แล้ว 0 หมวด ก่อนรวม)
  - หัว Ryuzaki (`ryuzaki_head.geo.json`, §17) แขวนใหม่จากต้นทาง RL ด้วย `rehang_on_skeleton` + `prune_skeleton` → `... PBody2 > PHead > head > rlh_head`
- แอดออนตัวอย่าง 5 ตัว: **ไม่ได้แตะ** / ของ §3 (compat.js, `mb:extanim`, `mb:hide`, `mb_root` สลับ root vanilla, part_visibility) อยู่ครบหลังรวม
- ตรวจแล้ว: JSON 444 ไฟล์อ่านได้หมด · สคริปต์ 21 ไฟล์ syntax ผ่าน · bonecheck / rcheck --solo / dupanim / sim / fuzz ผ่าน · ไอดีไม่ชน
  molangcheck 14 จุด (ของ RL — เท่าก่อนรวม) · atkcheck อ่าน `new_morph.animation.json` ของ RL ไม่ได้ (มีก่อนรวม; ข้ามไฟล์นั้นแล้วผลเท่าแพ็กหอก) · check.py 5 จุด vanilla (มีก่อนรวม)
- `.mcaddon` = `EpicFight-Wardrobe\EpicFight-Wardrobe.mcaddon` (ตัดไฟล์ต้นทางตู้ + .bbmodel/__pycache__/_work)
- **ในเกมเปิดแพ็กนี้แพ็กเดียว** ห้ามเปิดคู่กับ Dark Spear (ไอดีเดียวกัน) · ยังไม่ได้เทสในเกม
- แก้หอกต่อ → แก้ที่แพ็กหอกแล้วรัน `python "E:\Project moon\Epic Fight\Epic Fight\tools\merge_into_wardrobe.py" --write` แล้วแพ็กใหม่
  ถ้า `EpicFight_body` เปลี่ยนในรอบนั้น ตัวรวมจะบอกให้รันซ้ำอีกรอบ (สร้างตัวถือหอกจากตัวคนใหม่)

## 21. 🔗 เลือกส่วนของตัวที่เครื่องประดับเชื่อม (3 ต.ค.) — โปรแกรมตู้ ใช้ทั้ง Clothes และแพ็กนี้
ผู้ใช้: "เวลาทำ accessories เพิ่ม มันต้องเชื่อมส่วนในร่างกาย ทำให้มีให้เลือก แบบอันนี้เชื่อมส่วนนี้" + "binding ส่วนใหญ่ใช้ตัวอักษรตัวใหญ่ เชื่อมไม่ได้"
สาเหตุเดิม: `rehang_on_skeleton` ไม่อ่าน `binding` เลย — ชิ้นที่ชื่อ group ไม่รู้จัก (Bracelet / Crown) เดาจาก pivot y อย่างเดียว
(>= 23 = PHead ไม่หันตามสายตา / ต่ำกว่า = ตัว) -> กำไล/ข้อเท้าไปติดตัว · binding ค้างอยู่ในไฟล์ที่ build
| ที่แก้ | อะไร |
|---|---|
| `companion_mode.py` | `PARTS` (12 ส่วน คีย์ไทย) · `AttachRig` (ชื่อ/ส่วน -> bone ของโหมดนั้น ไม่สนตัวพิมพ์/ขีด/เว้นวรรค) · `binding_name` (`'RightArm'` / `"PBody1"` / `q.item_slot_to_bone_name` = มือขวา) · `attach_plan` (ชิ้น = group บนสุด + เหตุผล ใช้ทั้ง build และหน้าเว็บ) · `_refine_limb` (Epic Fight: ชิ้นอยู่ต่ำกว่าข้อศอก/เข่าทั้งชิ้น -> PRightArm2 / PLeftLeg2) · `rehang_on_skeleton(..., attach_part, attach_bones)` ตัด `binding` ทิ้ง · `current_proto` (โครงของโหมดปัจจุบัน ไม่เขียนไฟล์) |
| `wardrobe_core.py` | `WardrobeData.set_attach` · build ตู้ธรรมดาส่ง attach_part/attach_bones |
| `model_tools.convert_bbmodel` | เก็บ `bedrock_binding` ของ group เป็น `binding` (ชื่อ property ยืนยันจาก app.asar ของ Blockbench) |
| `wardrobe_web.py` | `/api/model/pieces` `/api/model/attach` · `add_outfit` รับ `attach` + log ทีละชิ้น · state มี `attach_parts` / `attach_applies` |
| `web/` | ช่อง «🔗 เชื่อมกับ» ใต้ช่องโมเดล (แท็บเพิ่มชุด) · ปุ่ม «🔗 เชื่อม» (แท็บตู้: ตารางทีละชิ้น) · ป้าย 🔗 ในรายการชุด/โมเดล |
- ทะเบียน: `models.<geo>.attach_part` (ทั้งชิ้น) / `attach_bones {ชิ้น: ส่วน}` (ชนะ) — `attach` แบบเก่ายังอ่านเหมือนเดิม (ตัวเดาของชิ้นชื่อไม่รู้จัก)
- ลำดับอัตโนมัติ: ชื่อโครง (เหมือนเดิม) > อยู่ใต้ชื่อโครง (เหมือนเดิม) > binding > `attach` เก่า > ชื่อที่ใช้บ่อย > ตำแหน่งกลางลูกบาศก์
- ตรวจ: โค้ดเก่า vs ใหม่ กับทุกโมเดลในทะเบียน wardrobe.json ทั้งเครื่อง (22 ไฟล์ / 43 โมเดล × vanilla + Epic Fight) **ต่าง 0**
  ชิ้นทดสอบ binding ตัวพิมพ์ใหญ่ (สำเนาใน scratchpad + เซิร์ฟเวอร์ทดสอบพอร์ต 8799): Clothes `rightArm/head/leftLeg/body` · Epic Fight `PRightArm2/head/PLeftLeg2/PBody2`
  เลือกเองผ่านหน้าเว็บ (Bracelet -> มือซ้าย) build ออก `leftItem` ถูก · ไม่มี binding เหลือ · แพ็กจริง/config.json ไม่ถูกแตะ
- สำรองไฟล์โปรแกรมก่อนแก้: `Auto Clothes - V2\_backup_attach_3oct\` · คู่มือผู้ใช้: `คู่มือ.txt` หัวข้อ 1.4
- ต้อง**ปิดแล้วเปิดโปรแกรมตู้ใหม่** + Ctrl+F5 หน้าเว็บ · ยังไม่ได้เทสในเกม

## 22. 🫁 อกเลือกได้หลายแบบ + ชื่อ Xbox (4 ต.ค.) — โปรแกรมตู้ ใช้ทั้ง Clothes และแพ็กนี้
ผู้ใช้: "ทำให้โมเดลนี้เป็นตัวเลือกเสริมในการใช้อก ให้เลือกแล้วเขียนชื่อ xbox ว่าของใครที่ใส่ ให้ใช้งานได้ใน epicfight แล้วก็กับธรรมดา"
(โมเดล `Downloads\kl_kloy_Body2.geo (1).json` = bone Body > bob (poly_mesh 104 จุด, uv ตามสกินตัว 64x64 ทั้งชั้นในและชั้นนอก))
- แม่แบบ: `tools/templates/chest_kloy.geo.json` = ไฟล์ผู้ใช้ เปลี่ยนแค่ identifier `geometry.unknown` -> `geometry.wd_chest_kloy` (กันชน)
- `wardrobe_web.py`: `CHEST_STYLES` (std = chest.geo.json `geometry.mb_chest` / kloy) · `chest_style_of` (เทียบ id ด้วย startswith —
  import_model เติม _slug ถ้าชน; โมเดลอื่นที่ชื่อมี chest = std แบบเดิม) · `find_chest` · `chest_overview` (state `chest_styles`) ·
  `Studio.assign_chest` (เพิ่มชื่อ / สร้างชุดจากแม่แบบ / exclusive = เอาชื่อออกจากแบบอื่น แบบที่ไม่เหลือใคร = ลบชุด เพราะ owners ว่าง = ทุกคนเห็น /
  ชุดอกที่ไม่ได้ล็อกไม่แตะ) · `_create_chest(style)` · `/api/chest/assign` (mutate autoclean) · docx: แถวอกมี `chest_style` -> `assign_chest`
  (เดิม bulk เติมชื่อเข้าอกที่ไม่ได้ล็อกได้ = ล็อกอกของทุกคนโดยไม่ตั้งใจ — ตอนนี้ไม่ทำแล้ว)
- หน้าเว็บ: ปุ่ม «🫁 อก + ชื่อ Xbox» (แท็บตู้) / «🫁 ใส่อกให้คนนี้» (แท็บเพิ่มชุด ใต้ช่อง 👤) -> หน้าต่างเลือกแบบ (รูปจาก /api/render) + ชื่อ Xbox
  ตารางตรวจ docx: แถวอกมีช่องเลือกแบบ
- ตรวจบนสำเนา (scratchpad + เซิร์ฟเวอร์ทดสอบพอร์ต 8799): Clothes `wardrobe_overlays` bob -> body (fv 1.16.0) / Epic Fight `wardrobe_c*` bob -> PBody2
  (fv 1.12.0 เหมือนอกมาตรฐานที่เคยใช้ได้ในเกม) · cosmetics.js owners ถูก · ย้ายคน/ลบแบบที่ว่าง + ไฟล์ไปถังขยะ · ชื่อว่าง = error ·
  ผ่านหน้าเว็บ + ผ่าน bulk docx · แพ็กจริง/config.json ไม่ถูกแตะ · สำรองก่อนแก้ `Auto Clothes - V2\_backup_chest_4oct\` · คู่มือ 1.5
- ยังไม่ได้เทสในเกม / ต้องปิด-เปิดโปรแกรมตู้ใหม่

## 23. รวม Yume Katana + Yume Shirokane เข้าแพ็กนี้ (7 ต.ค. — ผู้ใช้: "ได้ละปรับอนิเมชั่นไรหมดละ ต่อไป เอาเข้าตู้เสื้อผ้าเลย") — v1.0.24
- ต้นทาง = แพ็กทำงานใหม่ `E:\Project moon\Epic Fight\Epic Fight\EpicFight - YKatana - Scythe` (สำเนา Dark Spear 5 ต.ค. + อาวุธ Yume 2 ชิ้น)
  `python tools\merge_into_wardrobe.py --write` (ใน Epic Fight) — copy 59 / merge 7 ไม่ชน / สำรอง `V2\_backup_spear_merge\20261006-232852`
- ได้มาด้วย: คาตานะ Yume ชุดท่าของตัวเอง (YKatana-Move / YKatana-Nomal-Attack) + สกิล 3 ท่าของผู้ใช้ / เคียว ท่าใหม่ทั้งชุด (ไม่มีสกิล) /
  ท่าคาตานะ Onimaru ที่ผู้ใช้แก้ 6 ต.ค. (1-EpicFight / 2-EpicFight) / บัพอัลติคาตานะ Yume ไม่โชว์ฟองยาแล้ว
- ตรวจ: JSON 475 / สคริปต์ 15 / ไม่มีท่าซ้ำ / alias ที่หาไม่เจอ = ท่าม็อบของเกมทั้งหมด / RC + เสียง + โมเดลครบ
- .mcaddon = `wardrobe_core.export_mcaddon` (ตัวเดียวกับปุ่มส่งออกของโปรแกรม — ไม่ใช่ build_player.py) -> `V2\EpicFight-Wardrobe.mcaddon`
- ⚠ แอดออน "Epic Fight - No Animation" (ไม่มีท่า ใช้คู่ Clothes) อยู่ที่ `Epic Fight 4\Epic Fight - No Animation` — ไม่เกี่ยวกับแพ็กนี้ (ห้ามเปิดคู่กัน: ไอดีไอเทมเดียวกัน)

## 24. จุดเชื่อมสะพายหลัง + เสียงเบา + particle น้อยลง + คาตานะ Yume สองหน้า (7 ต.ค. รอบ 2) — v1.0.27
- ผู้ใช้: "เวลาที่ใส่ติดหลังใน offhand ให้เชื่อมแยกจุดกัน ... เพราะมันเชื่อมที่เป็นตัวอักษรตัวใหญ่ไม่ได้" / "แก้ทั้งในตู้เสื้อผ้ากับใน Epicfight ด้วยนะ"
- ทำในแพ็กทำงานก่อน แล้ว `python tools\merge_into_wardrobe.py --write` 2 รอบ (รอบ 2 = mb_player_body_spear จาก EpicFight_body ใหม่) — ไม่ชน
  สำรอง `V2\_backup_spear_merge\20261007-114133` + `-114140`
- binding ของ attachable = Molang ตัวเล็กหมด -> bone จุดเชื่อม `mb_back_body1` (ลูก PBody1) / `mb_back_body2` (ลูก PBody2) ใน EpicFight_body
  คาตานะ Onimaru / Yume / มีดคู่ -> body1 / ขวาน -> body2 / หอก เคียว = 'offhand-back' เดิม (เคียวสูงขึ้น 10)
  ถ้าโปรแกรมตู้เขียน EpicFight_body ทับแล้วจุดเชื่อมหาย: `python "E:\Project moon\Epic Fight\Epic Fight\tools\fix_back_bindings.py" "E:\Auto Clothes\Auto Clothes - V2\EpicFight-Wardrobe"`
- เสียงขวาน/มีดคู่ครึ่งนึง (mb.axe1-3 / mb.dagger1-3 / mb.s.* ของขวาน-มีด) / particle สกิล 1 คาตานะ Yume น้อยลง ~1/3 / คาตานะ Yume เมชสองหน้า (ไม่ทะลุ) + ไอคอนใหม่
- ตรวจ JSON ทั้งแพ็ก 0 พัง / สคริปต์ node --check ผ่าน / .mcaddon ด้วย wardrobe_core.export_mcaddon
- (7 ต.ค. บ่าย) ตำแหน่งสะพายหลังจัดใน `E:\Project moon\Epic Fight\Epic Fight\EpicFight - YKatana - Scythe\offhand-back.bbmodel`
  -> `แปลงตำแหน่งสะพายหลัง.bat` (ข้าง rig) = เขียนแพ็ก Epic Fight + merge เข้าตู้ + .mcaddon ตู้ (export_wardrobe.py) + .mcaddon แพ็ก
  ⚠ binding ของ attachable: เกมวางรากที่ pivot ของจุดเชื่อม - y 24 (จุดเชื่อม y 12 = ต่ำลง 12 / mb_back_body2 y 18 = ต่ำลง 6) — rig คิดให้แล้ว
  ห้ามเปลี่ยน pivot ของ offhand-back / mb_back_body1/2 ใน EpicFight_body (ของสะพายหลังจะเลื่อนตาม)
  particle อัลติหอก burst_ring / sky_ring แก้ direction mode -> "custom" แล้ว / v1.0.35
- (7 ต.ค. ค่ำ) DEMON Spell (mb:demon_spell) จากแอดออน Demon Spear (เอาแค่ไอเท็มเวท) — มาจากแพ็ก Epic Fight ผ่าน merge (v1.0.37)
  BP/scripts/demon_spell.js (import ท้าย main.js ต่อจาก rl/main) / particle mb:demon_spell_* / เสียง mb.demon_spell / RP/ui/_ui_defs.json (title 1.6 เท่า)

## 25. 🛡️ เกราะนูนตามอก + 🔒 สุ่ม UUID / ล็อกโค้ดตอนแพ็ก (8 ต.ค.) — โปรแกรมตู้ ใช้ทั้ง Clothes และแพ็กนี้
ผู้ใช้: "ตรงเกราะทำให้มันนูนตามอกได้ไหม ทำให้หน่อยแบบอัตโนมัติ เวลามีอีกอย่างอื่นแล้วระบุอันนั้นเป็นอก ก็จะไปอยู่หมวดหมู่อก
         แล้วก็เวลาใส่เกราะ เกราะก็จะมีนูนคุมอกไว้ จะได้ไม่เห็นมันทะลุ"
- `tools/chest_armor.py`: ชุดที่เป็นอก (หมวดชื่อ อก/หน้าอก/Chest · โมเดล geometry.mb_chest*/wd_chest*/ชื่อมี chest · ชุดติ๊ก "chest": true
  · "armor": false = ไม่ทำ) -> ตอน build ได้ "เปลือกเกราะ" อัตโนมัติ
  - เปลือก = ห่อผิวอกทุกชั้นจากด้านหน้า (ยิงเส้นแกน z หาผิวที่ยื่นสุด ตาราง 0.5 px) ดันออก 0.75 / ขยายขอบจนไม่มีจุดอกโผล่ (ตรวจเองทุกครั้ง
    make_shell.last_leak) / ส่วนที่ไม่นูนอยู่หลังผิวเกราะของเกม (z -2.9) / ขอบนอกสุดแนบเกราะ (มีผนังข้าง) / แขวนบน bone โครงตัวเดียวกับอก
  - ลาย = ฉายหน้าตรงลงช่วงอกของ textures/models/armor/<ชนิด>_1 (u 20-28, v 22-28.9 — เลี่ยงคอตัว V + ท้องโปร่ง) / สองหน้า
  - วาดเมื่อใส่ชุดอก + ใส่เกราะอกของเกม: หนัง/โซ่/เหล็ก/ทอง/เพชร/เนเธอไรต์/ทองแดง (เลือกลายด้วย ternary — ห้าม arrays ในแพ็กนี้)
    หนังไม่ย้อมสี / เกราะแอดออนอื่นไม่มีเปลือก
  - แพ็กนี้ (แอดออนเดียว): companion_mode._write_chest_armor -> RP/models/entity/wardrobe_armor.geo.json + render_controllers/
    mb_wardrobe_armor.rc.json (controller.render.mb_wd_armor_K) + แทรกบรรทัดใน RP/entity/player.entity.json (wd_armor_* / wd_a* /
    render controller ท้าย mb_wd_K) — ล้างของเก่าทุก build / ไม่มีชุดอก = entity กลับเป็นเดิมเป๊ะ (ตรวจแล้ว) / แพ็กแยก = เตือน ทำไม่ได้
  - Clothes (ตู้ธรรมดา): wardrobe_core._build_overlay_geometries (เปลือกในไฟล์ wardrobe_overlays) + alias <หมวด>_m<i>_a + RC wd_<หมวด>_armor
- หน้าเว็บ: ติ๊ก «🫁 นี่คือ «อก»» ในแท็บเพิ่มชุด = เข้าหมวดอกให้เอง (ไม่มีก็สร้าง) + opt "chest": true
  อกที่ติ๊กเองขึ้นในหน้าต่าง «🫁 อก + ชื่อ Xbox» เป็นแบบของตัวเอง (id opt:<หมวด>:<ชุด> — user_chest_styles) ไม่ปนกับอกมาตรฐาน
- ทดสอบบนสำเนา (scratchpad armor/W_copy, C_copy, W2): build ผ่านทั้งสองโหมด / alias-RC-geometry อ้างครบ / รูปเรนเดอร์จากไฟล์ที่ build จริง
  ครอบมิด / build ซ้ำไม่เพิ่มบรรทัด / config.json จริงไม่ถูกแตะ — ยังไม่ได้เทสในเกม / ต้องปิด-เปิดโปรแกรมตู้ใหม่
- 🔒 `tools/addon_lock.py` (แบบ E:\Test Addon Project ที่ผู้ใช้ให้ดู — ไม่แก้ของเขา): ทุก .mcaddon ที่โปรแกรมส่งออก (wardrobe_core.export_mcaddon
  หน้าเว็บ/เดสก์ท็อป/export_wardrobe.py) = สุ่ม UUID header+modules (dependency ชี้ตัวใหม่) + JS ด้วย javascript-obfuscator 5.7.0 ผ่าน Deno
  (--cached-only) ตรวจ node --check + JSON ตัดคอมเมนต์/ย่อ/\uXXXX (particles, render_controllers, materials, shaders, ui, texts = ย่ออย่างเดียว)
  ทำกับของใน zip เท่านั้น โฟลเดอร์แพ็กไม่ถูกแตะ / ปิด: MB_NO_LOCK=1 / ⚠ UUID ใหม่ทุกครั้ง = เกมเห็นเป็นแอดออนใหม่
- (8 ต.ค. 16:35) ผู้ใช้: "ใส่อกเข้าตู้เสื้อผ้าให้หน่อย ผมหาไม่เจอ" -> ผ่าน API ของโปรแกรมที่เปิดอยู่ (port 8765 — ไม่แก้ wardrobe.json ตรง ๆ กันเซฟทับ)
  /api/stage แม่แบบ chest.geo.json + chest_kloy.geo.json -> /api/outfit/add chest:true (เปิดให้ทุกคน, ลายตามชุด+สกินผู้เล่น)
  = หมวด «อก» (id cat, ช่อง mb:wd_2) ชุด «อก» (geometry.mb_chest) + «อก แบบ 2» (geometry.wd_chest_kloy) / เปลือก wd_a2_1, wd_a2_2
  สำรอง wardrobe.json ก่อนเพิ่ม: `V2\_backup_chest_armor_20261008-160038\EpicFight-Wardrobe_wardrobe.json.before_add` / .mcaddon ล็อกแล้ว
- 🐞 (8 ต.ค. ค่ำ) ผู้ใช้: "แค่เอาอกเข้าตู้เสื้อผ้าแล้วเข้าเกม ตัวก็หายแล้ว" (ยังไม่ได้ใส่อกในเกม / เห็นแต่ดาบ / log: geometry not found, "geometry.:")
  สาเหตุ: game_launch.WARDROBE_OUTPUT_PREFIXES ไม่มี "models/entity/wardrobe_armor" -> wardrobe_source_files นับเป็น "ไฟล์ต้นทาง"
  -> ไม่ถูกก๊อปเข้าโลก/ไม่อยู่ใน .mcaddon แต่ player.entity.json อ้าง geometry.wd_a_none / wd_a2_* -> ทั้งลิสต์ geometry ของ entity พัง = ซ่อนทั้งตัว
  แก้: เพิ่ม prefix + companion_mode._check_shipped_geometry (เรียกหลัง _write_chest_armor ทุก build) = ทุก geometry.wd_* ที่ entity อ้าง
  ต้องอยู่ในไฟล์ที่เข้าเกมจริง ไม่งั้น res.errors "ตัวผู้เล่นจะหายทั้งตัว" / เทสสำเนา W3: export มีไฟล์เกราะ, alias wd_* ครบ, ตัวตรวจฟ้องเมื่อถอด prefix
  ⚠ โปรแกรมที่เปิดค้างโหลดโค้ดเก่าไว้ -> ต้องปิด-เปิดใหม่ก่อน / ผู้ใช้ลบอกออกไปแล้ว ต้องเพิ่มกลับเองหลังเปิดใหม่
  + ของแถมจาก log เดียวกัน: RP/attachables/mb_demon_spell.json (N, NA, แพ็กนี้ + tools/add_demon_spell.py) เติม enchanted
    (entity_alphatest_glint / textures/misc/enchanted_item_glint) ที่ item_default ต้องใช้ / BP/entities/player.json กลุ่ม deadDisableDamage
    (ของ starstore:revive) "deals_damage": false -> "no" (format 1.26.30 รับแค่ข้อความ) — สำรองใน _backup_chest_armor_20261008-160038
- (8 ต.ค. 16:55) ใส่อกกลับ (โปรแกรมปิดอยู่ ไม่มีอะไรเซฟทับ -> wardrobe_web.Studio ในโปรเซสใหม่ ตัด save_config / add_outfit chest:true แบบเดิม)
  หมวด «อก» (id cat) ชุด «อก» geometry.mb_chest + «อก แบบ 2» geometry.wd_chest_kloy เปิดทุกคน / build ไม่มี error (ตัวตรวจไม่ฟ้อง)
  สำรองทั้งแพ็กก่อนเพิ่ม: `V2\_backup_before_readd_chest_20261008-165542\` / V2\EpicFight-Wardrobe.mcaddon อัดใหม่ (ล็อก, BP/RP 1.0.41)
  มี wardrobe_armor.geo.json + alias wd_a_none, wd_a2_1, wd_a2_2 หาเจอครบ
- (8 ต.ค. 17:40) ผู้ใช้เทสในเกม: "ตัวไม่หายแล้ว" + "ลดขนาดของอกหน่อย แบบเหมือนเปลี่ยน texture ตามชุดเกราะ อกจะได้ไม่ใหญ่เกินไป"
  เดิมเปลือกห่อนอกอกจริง +0.75 -> ใส่เกราะแล้วนูนกว่าตอนไม่ใส่ (อก 3.9 px จากตัว -> เกราะ 4.6 / แบบ 2: 3.4 -> 4.0)
  ใหม่ (chest_armor.py): ใส่เกราะ = ซ่อนอกจริง (hide_suffix ต่อท้ายเงื่อนไข controller.render.mb_wd_K ใน player.entity.json —
  set_hide_conditions ล้าง/เติมใหม่ทุก build / Clothes: ต่อท้ายเงื่อนไข RC ของหมวด) แล้ววาดเปลือก ARMOR_SCALE = 0.75 ของอกจริง
  (วัดจากผิวตัว z -2 / เนียน 2 รอบ / |x| > 4 ลาดลงหาเกราะ ไม่ยื่นพ้นข้างเกราะ) -> แบบ 1 นูน 2.8 px / แบบ 2 2.2 px
  ปรับต่อชุดได้: "armor_scale": 0.6 ในชุด (wardrobe.json) หรือทะเบียนโมเดล / เกราะแอดออนอื่น = ไม่ซ่อน ไม่มีเปลือก (เหมือนเดิม)
  เทส: รูปเทียบ scratchpad armor/shell_scale_compare.png / สำเนา W4 build 2 รอบไฟล์เท่าเดิม / C_copy (Clothes) ผ่าน
  ลงแพ็กจริงแล้ว (โปรแกรมปิดอยู่) + .mcaddon 1.0.42 / สำรอง: `V2\_backup_chest_scale_20261008-172724\` (โค้ด 3 ไฟล์ + ทั้งแพ็ก)
- (8 ต.ค. 17:37) ผู้ใช้: 0.75 "มันเล็กเกินไปหน่อย ไม่ตรงกับขนาดจริง" -> ARMOR_SCALE = 1.0 + เปลือก = min(เนียน, ผิวอก) ห้ามเล็กกว่าอกจริง
  (ความเนียนแค่เติมขอบลาดออกนอก) / เทียบผิวหน้า: ห่างเฉลี่ย 0.05 px, จุดสูงสุด อก -5.85 (จริง -5.91) แบบ 2 -5.26 (จริง -5.39)
  รูป scratchpad armor/shell_scale_100.png / build จริงไม่มี error + .mcaddon 1.0.43 / สำรอง `V2\_backup_chest_scale100_20261008-173736\`
- ✅ (8 ต.ค. 17:47) ผู้ใช้เทสในเกม "ได้แล้ว" (อก 100%) + "เซฟอันนี้ไว้เป็น backup ล่าสุดที่ใช้งานได้"
  -> `V2\_backup_WORKING_chest_100_20261008-174740\` (แพ็กทั้งแพ็ก + .mcaddon 1.0.43 + tools\*.py + web, มี README.txt)
- (8 ต.ค. รอบ 4) เหลือ 2 อย่าง: หนัง "ใส่แล้วไม่เหมือนเกราะหนัง" (เปลือกเป็นเทา) / โซ่ "เห็นข้างในแล้วโปร่งใส ไม่เห็นอกนูน ๆ ข้างใน"
  - หนัง: leather_1.tga เป็นลายเทา (alpha = หน้ากากย้อมสี) เกมย้อมตอนวาด -> material alias wd_armor_dye = entity_alphatest_change_color
    (= armor_leather ของเกม) เฉพาะตอนใส่หนัง + RC "color" = q.armor_color_slot(1, 0..2) แบบเกราะม้า vanilla
    (คืน 0 ทั้งหมด = ใช้ #A06540 กันดำ) / แพ็กนี้: patch_entity แทรกบรรทัดใต้ "materials": { / Clothes: desc["materials"]
  - โซ่: ไม่ซ่อนอกจริงตอนใส่โซ่ (hide_suffix ใช้ solid_expr = ทุกชนิดยกเว้น SEE_THROUGH) + เปลือกแบบครอบ geometry.wd_ac{k}_{i}
    (Clothes: <alias>_ac / Array.<หมวด>_armorc) = ผิวอก -0.3 (COVER_PAD) ขยายขอบจนอกไม่โผล่ (ตรวจ last_leak = 0 ทั้งสองแบบ)
    ยื่นเลยข้างเกราะได้ 1 px (อกแบบ 1 กว้างถึง x ±5) / ลายใช้แถวตาข่าย 23-28 เลื่อนลง 3 แถว (แถว 20-22 = คอเสื้อทึบ)
  - ลายเกราะของเกมแกะจาก C:\XboxGames\Minecraft for Windows\...\vanilla\__brarchive\textures\models\armor.brarchive
    (หัว 16 ไบต์ + ช่องละ 256: ยาวชื่อ 1 + ชื่อ 247 + offset 4 + size 4) -> scratchpad armor/vanilla_armor (อ่านอย่างเดียว)
  - เทส: รูป scratchpad armor/leather_chain_compare.png / สำเนา W5 build 2 รอบเท่าเดิม / C_copy ผ่าน / แพ็กจริง build ไม่มี error
    .mcaddon 1.0.44 — alias geometry / material / texture ใน RC อ้างครบ / ⚠ q.armor_color_slot กับผู้เล่นยังไม่ได้เทสในเกม
- 🧹 (8 ต.ค. เย็น) ล้าง backup ตามผู้ใช้ ("ให้เหลือ back up อันล่าสุด") — ย้ายลงถังขยะ (Recycle Bin) ไม่ลบถาวร:
  ผู้ใช้ย้าย backup ไว้ใน `V2\Back-up\` เอง -> เหลือแค่ `Back-up\_backup_WORKING_chest_leather_chain_20261008-180243\`
  + ลบ `V2\_trash`, `V2\_versions`, `V2\Map\backups`, `EpicFight-Wardrobe\_backup_capacity`, `EpicFight-Wardrobe\EpicFight-Wardrobe.mcaddon` (เก่า 2 ต.ค.),
  `E:\Auto Clothes\Auto Clothes - V2 - backup\` / ⚠ ห้ามลบ `V2\_spear_merge_base` (ฐานของ merge_into_wardrobe.py)
  ไม่แตะ: `_แยกไว้ทำทีหลัง`, `START_WEB.zip` (ผู้ใช้ทำเอง 18:17), `Auto Clothes - V1` + `.zip`, `Wardrobe Studio (แจก)`
  path backup อื่นที่อ้างในบันทึกด้านบนไม่มีแล้ว
- 📦 (8 ต.ค.) ชุดแจกทั้งระบบ: `tools\make_portable.py` -> `E:\Auto Clothes\Wardrobe Studio (แจก)\` (Python พกพาใน runtime\, ไม่มี config/path เครื่องนี้)
  + wardrobe_web.Studio: ไม่มี config/last_workspace -> เปิด EpicFight-Wardrobe ก่อน (ไม่มีค่อย Clothes)

## 26. ปรับสมดุลสกิลรอบ 2 (12 ต.ค.) — v1.0.47
- ก๊อปจากแพ็ก Epic Fight หลักแค่ BP/scripts/skill_katana.js / skill_axe.js / skill_dagger.js / skill_spear.js + แก้ lore.js 5 บรรทัด + bump (merge_into_wardrobe.bump) + export_wardrobe
  (ดาบ s3 4x15 CD 60 / ขวาน s1 CD 12, s2 10x5 / มีด s2 CD 12 + s2/s3 Resistance V ระหว่างสกิล / หอกม่วง s1 40 — รายละเอียด: Epic Fight\CLAUDE.md หัวข้อ 12 ต.ค.)
- ⚠ ไม่ได้รัน merge_into_wardrobe --write: มันจะลากอาวุธชุด 8 ต.ค. (5 ชิ้น) เข้าตู้ด้วย — ผู้ใช้ยังไม่ให้เข้า / ชุดแจก `Wardrobe Studio (แจก)` ยังเป็นแพ็กรุ่นก่อน

## 27. ✋ ลากชุดย้ายหมวดในหน้าเว็บ (16 ต.ค.) — โปรแกรมตู้ (ใช้ทั้ง Clothes และแพ็กนี้)
- ผู้ใช้: "อยากให้แก้ตรงตู้เสื้อผ้าที่แบ่งเป็นหมวดหมู่ได้ อยากให้แต่ละอันจับลากเลื่อนไปหมวดหมู่อื่นได้" (ยังไม่เอา Epic Fight ล่าสุดเข้า)
- `wardrobe_core.WardrobeData.move_option_to(หมวด, ชุด, หมวดปลายทาง, index)` (index = วางก่อนชุดลำดับนั้นตามรายการตอนลาก / None = ท้าย / ข้ามชนิดหมวด = ValueError)
- `wardrobe_web` API `/api/outfit/move_to` — ย้ายหมวด = แค่จัดกลุ่ม ชุดยังเป็นชนิดเดิม: อกที่ลากออกจากหมวด «อก» -> `"chest": true` /
  ชุดอื่นที่ลากเข้าหมวดอก -> `"armor": false` (ไม่ทำเกราะครอบ) + `find_chest` ข้ามชุด armor:false (ไม่ให้กลายเป็นอกมาตรฐาน)
- `web/app.js` renderWardrobe: แถวชุด draggable / วางบนแถว = ก่อน/หลัง (ครึ่งบน/ล่าง) / หัวหมวด = ท้ายหมวด / หมวดว่าง = ช่องว่าง / ข้ามชนิด = กรอบแดง /
  ลากใกล้ขอบรายการ = เลื่อนให้ / `style.css` drop-before/after/into/no / `index.html` บรรทัดวิธีใช้
- ทดสอบ: เซิร์ฟเวอร์ทดสอบบนสำเนาตู้ (scratchpad, ปิด save_config) + เบราว์เซอร์ในแอป: ย้ายข้ามหมวด / สลับลำดับ / กันข้ามชนิด ผ่าน / config.json ไม่เปลี่ยน
- ⚠ ต้องปิด-เปิดโปรแกรมใหม่ (API อยู่ฝั่ง server) / โหมดเดสก์ท็อป (wardrobe_studio.py) ยังไม่มี / ชุดแจกยังเป็นรุ่นก่อน (make_portable.py สร้างใหม่ได้)
- สำรองก่อนแก้: `V2\Back-up\_backup_tools_dragdrop_20261016-134919\`
