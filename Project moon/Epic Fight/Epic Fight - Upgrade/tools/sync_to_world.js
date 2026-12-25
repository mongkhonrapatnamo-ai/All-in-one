// sync_to_world.js — คัดลอกแพ็กจากโฟลเดอร์โปรเจกต์เข้าไปในโลกที่ใช้เทส
//
//   node "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/sync_to_world.js"          ดูว่าอะไรไม่ตรงบ้าง
//   node "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/sync_to_world.js" --write  คัดลอกจริง
//
// *** ทำไมต้องมีสคริปต์นี้ ***
// เกมโหลดแพ็กจากสำเนา "ในโฟลเดอร์โลก" ไม่ใช่จากโฟลเดอร์โปรเจกต์
// แก้ไฟล์ในโปรเจกต์แล้วไม่คัดลอกเข้าไป = เกมยังรันของเก่า แก้เท่าไหร่ก็ไม่เห็นผล
//
// *** ห้ามคัดลอก manifest.json ***
// แพ็กในโลกกับในโปรเจกต์เป็นคนละ UUID กัน (โลกผูก pack_id ไว้ใน
// world_resource_packs.json / world_behavior_packs.json) ถ้าทับ manifest
// UUID จะเปลี่ยน -> แพ็กหลุดออกจากโลกทันที เนื้อหาอย่างเดียวพอ

const fs = require('fs');
const path = require('path');

const PROJECT = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - Dark Spear';
// โลกที่ใช้เทสเปลี่ยนโฟลเดอร์ทุกครั้งที่ import ใหม่ (สร้างเป็นโลกใหม่ + UUID ใหม่)
// -> ไม่ล็อกชื่อโฟลเดอร์ แต่หา "โลกที่แก้ล่าสุด ซึ่งมีแพ็ก Epic Fight อยู่ข้างใน" แทน
const WORLDS = 'C:/Users/mongk/AppData/Roaming/Minecraft Bedrock/Users/16183383607317049372' +
               '/games/com.mojang/minecraftWorlds';
function findWorld() {
  if (!fs.existsSync(WORLDS)) return null;
  let best = null, bestT = 0;
  for (const d of fs.readdirSync(WORLDS)) {
    const rp = path.join(WORLDS, d, 'resource_packs/RP/manifest.json');
    if (!fs.existsSync(rp)) continue;
    let name = '';
    try { name = JSON.parse(fs.readFileSync(rp, 'utf8')).header.name || ''; } catch { }
    if (!/Epic Fight/i.test(name)) continue;
    const t = fs.statSync(path.join(WORLDS, d)).mtimeMs;
    if (t > bestT) { bestT = t; best = path.join(WORLDS, d); }
  }
  return best;
}
const WORLD = findWorld();

const MAP = [['RP', 'resource_packs/RP'], ['BP', 'behavior_packs/BP']];
const SKIP = new Set(['manifest.json']);   // ห้ามแตะ

const write = process.argv.includes('--write');

function walk(dir, base = '') {
  const out = [];
  if (!fs.existsSync(dir)) return out;
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const rel = base ? base + '/' + e.name : e.name;
    if (e.isDirectory()) out.push(...walk(path.join(dir, e.name), rel));
    else out.push(rel);
  }
  return out;
}

if (!WORLD) {
  console.error('ไม่เจอโลกที่มีแพ็ก Epic Fight ใน\n  ' + WORLDS);
  process.exit(1);
}
console.log('โลกเป้าหมาย: ' + WORLD + '\n');

let diff = 0, copied = 0, skipped = 0;
for (const [src, dst] of MAP) {
  for (const rel of walk(path.join(PROJECT, src))) {
    const a = path.join(PROJECT, src, rel);
    const b = path.join(WORLD, dst, rel);
    if (SKIP.has(path.basename(rel))) {
      if (fs.existsSync(b) && !fs.readFileSync(a).equals(fs.readFileSync(b))) {
        skipped++; console.log('ข้าม (manifest ห้ามทับ)  ' + src + '/' + rel);
      }
      continue;
    }
    const same = fs.existsSync(b) && fs.readFileSync(a).equals(fs.readFileSync(b));
    if (same) continue;
    diff++;
    console.log((fs.existsSync(b) ? 'ไม่ตรงกัน  ' : 'ยังไม่มีในโลก  ') + src + '/' + rel);
    if (write) {
      fs.mkdirSync(path.dirname(b), { recursive: true });
      fs.copyFileSync(a, b);
      copied++;
    }
  }
}

// ---- ไฟล์ที่ "ลบออกจากโปรเจกต์แล้ว แต่ยังค้างอยู่ในโลก" ----
//  ถ้าไม่ลบ ของเก่าจะยังทำงานอยู่ในเกม เช่น attachable ที่เลิกใช้แล้ว
//  ยังทับไอเทม vanilla ต่อไป -> แก้ในโปรเจกต์เท่าไหร่ก็ไม่หาย
let stale = 0, removed = 0;
for (const [src, dst] of MAP) {
  for (const rel of walk(path.join(WORLD, dst))) {
    if (SKIP.has(path.basename(rel))) continue;
    if (fs.existsSync(path.join(PROJECT, src, rel))) continue;
    stale++;
    console.log('ค้างอยู่ในโลก (ลบออกจากโปรเจกต์แล้ว)  ' + src + '/' + rel);
    if (write) { fs.unlinkSync(path.join(WORLD, dst, rel)); removed++; }
  }
}

console.log('\nไฟล์ที่ต่างกัน ' + diff + (write ? '  | คัดลอกแล้ว ' + copied : '  | ยังไม่ได้คัดลอก (ใส่ --write เพื่อคัดลอกจริง)'));
if (stale) console.log('ไฟล์ตกค้างในโลก ' + stale + (write ? '  | ลบแล้ว ' + removed : '  | ยังไม่ได้ลบ'));
if (skipped) console.log('manifest ที่ข้ามไป ' + skipped + ' ไฟล์ — ตั้งใจข้าม อย่าคัดลอกเอง');
if (!diff && !skipped && !stale) console.log('ตรงกันหมดแล้ว');
