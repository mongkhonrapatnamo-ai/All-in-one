// findpacks.js — ไล่หา "สำเนาแพ็ก Epic Fight ทุกอัน" ที่อยู่ในเครื่อง
//
//   node "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/findpacks.js"
//
// *** ทำไมต้องมี ***
// log ที่ผู้ใช้ส่งมา 13 ก.ย. มี pre_animation ของเรา "สองเวอร์ชันคนละรุ่น" อยู่พร้อมกัน
// (รุ่นใหม่มี v.mb_mine_gap / รุ่นเก่ายังเป็น v.mb_atk_cd = 0.6)
// = มีแพ็กเก่าค้างอยู่ในเครื่องแล้วโหลดซ้อนกับตัวใหม่ -> แก้ไฟล์เท่าไหร่ก็ไม่เห็นผล
//
// ตัวนี้ไล่ดูทุกที่ที่เกมโหลดแพ็กได้ แล้วบอกว่าแต่ละอัน "รุ่นไหน" โดยดูจาก
// ลายนิ้วมือในไฟล์ player.entity.json (ตัวแปรที่เพิ่งเพิ่มเข้าไป)
const fs = require('fs');
const path = require('path');

const USERS = 'C:/Users/mongk/AppData/Roaming/Minecraft Bedrock/Users';
const PROJECT = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP';

// ลายนิ้วมือ: ข้อความที่มีเฉพาะในรุ่นใหม่ ๆ (เรียงจากใหม่สุด)
const MARKS = [
  ['13 ก.ย. รอบ 3 (worn head binding)', 'mb_spyglass_item'],
  ['13 ก.ย. รอบ 2 (ขุด/นั่ง/หน้าไม้)', 'mb_mine_gap'],
  ['13 ก.ย. รอบ 1 (สามง่าม/นอน)', 'mb_trident_draw'],
  ['12 ก.ย. (สกิลหอก)', 'mb_skill_len'],
  ['12 ก.ย. (กิน/โล่/ธนู)', 'mb_bow_draw'],
  ['เก่ากว่านั้น', ''],
];

function versionOf(entityFile) {
  let s = '';
  try { s = fs.readFileSync(entityFile, 'utf8'); } catch { return 'อ่านไฟล์ไม่ได้'; }
  for (const [label, mark] of MARKS) if (!mark || s.includes(mark)) return label;
  return '?';
}

const found = [];
function check(dir, where) {
  const ent = path.join(dir, 'entity/player.entity.json');
  if (!fs.existsSync(ent)) return;
  let name = '', ver = '';
  try {
    const m = JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'), 'utf8'));
    name = m.header?.name || '';
    ver = (m.header?.version || []).join('.');
  } catch { }
  found.push({ where, dir, name, ver, rev: versionOf(ent) });
}

function scanFolder(root, where) {
  if (!fs.existsSync(root)) return;
  for (const d of fs.readdirSync(root)) check(path.join(root, d), where);
}

check(PROJECT, 'โปรเจกต์ (ต้นฉบับ)');

if (fs.existsSync(USERS)) {
  for (const u of fs.readdirSync(USERS)) {
    const mojang = path.join(USERS, u, 'games/com.mojang');
    scanFolder(path.join(mojang, 'resource_packs'), 'แพ็กส่วนกลาง');
    scanFolder(path.join(mojang, 'development_resource_packs'), 'development');
    const worlds = path.join(mojang, 'minecraftWorlds');
    if (!fs.existsSync(worlds)) continue;
    for (const w of fs.readdirSync(worlds)) {
      let wname = w;
      try { wname = fs.readFileSync(path.join(worlds, w, 'levelname.txt'), 'utf8').trim() || w; } catch { }
      scanFolder(path.join(worlds, w, 'resource_packs'), 'โลก: ' + wname);
    }
  }
}

if (!found.length) { console.log('ไม่เจอสำเนาแพ็กเลยสักอัน'); process.exit(0); }
console.log('เจอสำเนาแพ็ก ' + found.length + ' อัน:' + String.fromCharCode(10));
for (const f of found) {
  console.log('  ' + f.where);
  console.log('     ' + (f.name || '(ไม่มีชื่อ)') + '  v' + (f.ver || '?') + '   -> เนื้อหารุ่น: ' + f.rev);
  console.log('     ' + f.dir);
}
const old = found.filter(f => f.where !== 'โปรเจกต์ (ต้นฉบับ)' && f.rev !== found[0].rev);
if (old.length) {
  console.log(String.fromCharCode(10) + '!! มี ' + old.length + ' อันที่เนื้อหาไม่ตรงกับโปรเจกต์ — ตัวที่เกมโหลดอาจเป็นอันเก่า');
  console.log('   ลบ/อัปเดตอันที่ไม่ใช้ทิ้ง แล้ว import ใหม่');
}
