import "./offhand_guard";
// ---- ขวาน + มีดคู่ (ยกมาจาก Epic Fight 4 พร้อมสกิล 3 ตัว/ชิ้น) ----
//   core.js = เครื่องยนต์สกิล (รับปุ่มจาก BP/animation_controllers/mb_input.ac.json -> tag mbc_*)
//   lore.js = คำอธิบาย + คูลดาวน์บนแถบล่าง / util.js = ของใช้ร่วม
import "./core";
import "./lore";
import "./skill_axe";
import "./skill_dagger";
import "./skill_katana";
import "./skill_ykatana";
// อาวุธชุด 8 ต.ค. (tools/build_weapons5.py)
import "./skill_guitar";   // กีตาร์ Guitasyckle: สกิล 3 (soulhope__.docx)
import "./skill_gothic";   // ดาบ Gothic: สกิล 3 (docx "เก็บไว้ข้างหลังตรงช่องโล่")
import "./skill_shield";   // โล่ Aegis: สกิล 3 + ยกโล่กัน (เอกสารไม่มีชื่อ.docx)  // คาตานะ Yume: สกิล 3 ตัว (docx ใน yume + prompt) + ติดผลตอนถือ (4 ต.ค.)
import "./skill_spear";    // Dark Spear: สกิล 3 ตัว + บัพตอนถือ (30 ก.ย.)   // สกิลดาบยาว 3 ตัว (17 ก.ย. ตามคำขอ)
import "./combo";          // ตัวนับคอมโบฝั่ง server: ขวานไม้ 3 ฟาดพื้น = ดาเมจหมู่ + กระเด็น (18 ก.ย. ค่ำ)
// ---- EpicFight-Wardrobe (24 ก.ย.) ----
import "./compat";         // ใช้ร่วมกับแอดออนอื่น: หยุดท่าตอนอีโมท/Revival + ซ่อนหัวตอนสวมสกินหัว (/scriptevent mb:menu)
// ---- ตู้เสื้อผ้าในตัว (Auto Clothes โหมดแอดออนเดียว) — เมนู: ไอเทม Cosmetic Menu / !menu / /bunny:menu ----
import "./menu_ui";
// ---- Ryuzaki Lunaria - Animation (25 ก.ย.) ยัดทั้งแอดออนเข้ามา — ของเขาอยู่ในโฟลเดอร์ rl/ ทั้งชุด ----
//   ชื่อไฟล์ซ้ำกับของแพ็กนี้ 4 ไฟล์ (main/cosmetics/wardrobe/menu_ui) เลยแยกโฟลเดอร์ ไม่ได้แก้โค้ดเขา
//   ระบบตู้ของเขาแยกจากตู้ของแพ็กนี้: ไอเทม rl:wardrobe / ไอเทมสกิล mb:ryuzaki_lunaria
import "./rl/main";
import "./demon_spell";   // DEMON Spell (แอดออน Demon Spear — เอาแค่ไอเท็มเวท) สกิลหวาดกลัว + บัพตอนถือ (7 ต.ค.)
import "./lance_throw";    // (18 ต.ค.) หอก Lance ปาแบบตรีศูล ปักแล้วเดินไปเก็บ (tools/build_lance_throw.py)
import "./bow";            // (18 ต.ค.) ธนู Pink Bow: ยิงจริง + สกิล 2 ตัว (tools/build_bow.py)
