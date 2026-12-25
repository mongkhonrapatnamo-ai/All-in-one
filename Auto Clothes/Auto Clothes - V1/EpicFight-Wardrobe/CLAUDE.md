# EpicFight-Wardrobe — คู่มือส่งต่องาน

สร้าง 24 ก.ย. 2026 ตาม `C:\Users\Admin\Downloads\prompt.txt` — คุยภาษาไทย ศัพท์เทคนิคอังกฤษ / ผู้ใช้ import เข้าเกมและทดสอบเอง / ห้ามเดา ต้องอ่านไฟล์จริง

**ตัวจริงอยู่ที่ `E:\Auto Clothes\EpicFight-Wardrobe`** (ย้ายเข้าระบบตู้เสื้อผ้า E: 25 ก.ย. ตามที่ผู้ใช้สั่ง "เชื่อมกับตู้เสื้อผ้านี้")
- โปรแกรมตู้ที่ใช้ = `E:\Auto Clothes\tools` (รุ่นใหม่กว่าตัวใน Downloads: มีถังขยะ `_trash`, มิเรอร์ Epic Fight, ระบบ "แทนที่ส่วนของตัว" ของตัวเอง)
- สำเนาเก่าที่ `Downloads\New folder (2)\Auto Clothes\EpicFight-Wardrobe` = รุ่นวันที่ 24 ไม่อัปเดตแล้ว (ลบทิ้งได้ถ้าผู้ใช้ตกลง)
- ไฟล์ติดตั้ง: `E:\Auto Clothes\EpicFight-Wardrobe.mcaddon` (6.5 MB ไม่มีไฟล์ต้นทางของชุดปน)
- ดูหัวข้อ 9 สำหรับงานวันที่ 25

## 0. กฎเหล็กจากผู้ใช้
- **ห้ามแตะขวาน** (ผู้ใช้แก้เองจนใช้ได้ "แก้ขวานแบบดึงเชื่อมอีกที่นึง" เกือบท้อ) — ไฟล์อาวุธทุกตัวในแพ็กนี้ = ของ `Epicfight - axe` ตรงไบต์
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
