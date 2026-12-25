import "./offhand_guard";
// ---- ขวาน + มีดคู่ (ยกมาจาก Epic Fight 4 พร้อมสกิล 3 ตัว/ชิ้น) ----
//   core.js = เครื่องยนต์สกิล (รับปุ่มจาก BP/animation_controllers/mb_input.ac.json -> tag mbc_*)
//   lore.js = คำอธิบาย + คูลดาวน์บนแถบล่าง / util.js = ของใช้ร่วม
import "./core";
import "./lore";
import "./skills/skill_axe";
import "./skills/skill_dagger";
import "./skills/skill_katana";
import "./skills/skill_ykatana";
// อาวุธชุด 8 ต.ค. (tools/build_weapons5.py)
import "./skills/skill_guitar";   // กีตาร์ Guitasyckle: สกิล 3 (soulhope__.docx)
import "./skills/skill_gothic";   // ดาบ Gothic: สกิล 3 (docx "เก็บไว้ข้างหลังตรงช่องโล่")
import "./skills/skill_shield";   // โล่ Aegis: สกิล 3 + ยกโล่กัน (เอกสารไม่มีชื่อ.docx)  // คาตานะ Yume: สกิล 3 ตัว (docx ใน yume + prompt) + ติดผลตอนถือ (4 ต.ค.)
import "./skills/skill_spear";    // Dark Spear: สกิล 3 ตัว + บัพตอนถือ (30 ก.ย.)   // สกิลดาบยาว 3 ตัว (17 ก.ย. ตามคำขอ)
import "./combo";          // ตัวนับคอมโบฝั่ง server: ขวานไม้ 3 ฟาดพื้น = ดาเมจหมู่ + กระเด็น (18 ก.ย. ค่ำ)
import "./skills/demon_spell";   // DEMON Spell (แอดออน Demon Spear — เอาแค่ไอเท็มเวท) สกิลหวาดกลัว + บัพตอนถือ (7 ต.ค.)
import "./skills/lance_throw";    // (18 ต.ค.) หอก Lance ปาแบบตรีศูล ปักแล้วเดินไปเก็บ (tools/build_lance_throw.py)
import "./skills/bow";            // (18 ต.ค.) ธนู Sci-Fi Bow (เดิม Pink Bow): ยิงจริง + สกิล 2 ตัว
import "./upgrade/index";         // (upgrade 12 Nov) combat feel: hit feedback + hit-stop / energy gauge / skill feel / dodge (config: upgrade/config.js)
