import "./offhand_guard";
// ---- ขวาน + มีดคู่ (ยกมาจาก Epic Fight 4 พร้อมสกิล 3 ตัว/ชิ้น) ----
//   core.js = เครื่องยนต์สกิล (รับปุ่มจาก BP/animation_controllers/mb_input.ac.json -> tag mbc_*)
//   lore.js = คำอธิบาย + คูลดาวน์บนแถบล่าง / util.js = ของใช้ร่วม
import "./core";
import "./lore";
import "./skill_axe";
import "./skill_dagger";
import "./skill_katana";   // สกิลดาบยาว 3 ตัว (17 ก.ย. ตามคำขอ)
import "./combo";          // ตัวนับคอมโบฝั่ง server: ขวานไม้ 3 ฟาดพื้น = ดาเมจหมู่ + กระเด็น (18 ก.ย. ค่ำ)
// ---- EpicFight-Wardrobe (24 ก.ย.) ----
import "./compat";         // ใช้ร่วมกับแอดออนอื่น: หยุดท่าตอนอีโมท/Revival + ซ่อนหัวตอนสวมสกินหัว (/scriptevent mb:menu)
// ---- ตู้เสื้อผ้าในตัว (Auto Clothes โหมดแอดออนเดียว) — เมนู: ไอเทม Cosmetic Menu / !menu / /bunny:menu ----
import "./menu_ui";
