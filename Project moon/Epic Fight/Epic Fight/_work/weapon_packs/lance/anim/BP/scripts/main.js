import "./offhand_guard";
// ---- ขวาน + มีดคู่ (ยกมาจาก Epic Fight 4 พร้อมสกิล 3 ตัว/ชิ้น) ----
//   core.js = เครื่องยนต์สกิล (รับปุ่มจาก BP/animation_controllers/mb_input.ac.json -> tag mbc_*)
//   lore.js = คำอธิบาย + คูลดาวน์บนแถบล่าง / util.js = ของใช้ร่วม
import "./core";
import "./lore";
// อาวุธชุด 8 ต.ค. (tools/build_weapons5.py)
import "./combo";          // ตัวนับคอมโบฝั่ง server: ขวานไม้ 3 ฟาดพื้น = ดาเมจหมู่ + กระเด็น (18 ก.ย. ค่ำ)
import "./skills/lance_throw";    // (18 ต.ค.) หอก Lance ปาแบบตรีศูล ปักแล้วเดินไปเก็บ (tools/build_lance_throw.py)
