/**
 * Epic Fight - No Animation — จุดเริ่มของสคริปต์ (มีแค่สกิล ไม่มีอนิเมชั่น / ใช้คู่ตู้เสื้อผ้า Clothes ได้)
 * สร้างโดย tools/build_noanim.py จากแพ็กทำงาน EpicFight - YKatana - Scythe (สกิลชุดเดียวกัน)
 *   input.js        ปุ่มสกิล (ย่อ+ตี / ย่อ+คลิกขวาค้าง / ย่อ+กระโดด) จากสคริปต์ล้วน
 *   core.js         เครื่องยนต์กลาง: รับปุ่ม -> คูลดาวน์ -> ล็อกการเดิน -> เสียงสกิล (skill_sounds.js)
 *   lore.js         วิธีใช้ใน lore ของไอเทม + คูลดาวน์บนแถบล่าง
 *   offhand_guard   ถือคาตานะ -> มือซ้ายต้องว่าง (อาวุธ Epic Fight ใส่มือซ้าย = สะพายหลัง)
 *   scythe_combo    ท่าตี 3 ไม้ของเคียว (player.playAnimation — ไม่ต้องมี player.entity.json)
 *   guard_na        ยกโล่ (ถือโล่ + ย่อ) + สกิลโล่ไม่รับดาเมจ (Resistance V)
 *   สกิลเริ่มทันทีที่กด: นาฬิกาสกิล (util.stopwatch) เริ่มที่จังหวะแรกของสกิล — ตาราง LEAD ใน core.js
 */
import "./offhand_guard";
import "./core";
import "./input";
import "./guard_na";
import "./lore";
import "./scythe_combo";
import "./skill_axe";
import "./skill_dagger";
import "./skill_katana";
import "./skill_ykatana";
import "./skill_spear";
import "./demon_spell";   // DEMON Spell (แอดออน Demon Spear — เอาแค่ไอเท็มเวท) สกิลหวาดกลัว + บัพตอนถือ
import "./skill_gothic";  // (21 ต.ค.) ดาบ Gothic
import "./skill_guitar";  // กีตาร์ Guitasyckle
import "./skill_shield";  // โล่ Aegis (ยกโล่ = guard_na.js)
import "./bow";           // ธนู: ง้างยิงจริง + สกิล 2 ตัว
import "./lance_throw";   // หอก Lance: ปาแบบตรีศูล ปักแล้วเดินไปเก็บ
