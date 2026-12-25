// fix_spin.js — รันหลัง export 1-Nomal-Attack-EpicFight.animation.json จาก Blockbench
//
//   node "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/fix_spin.js"
//
// ปัญหา: ท่าตีไม้ 3 (Normal-Attack-Sword-3) หมุนรอบตัวไปจบที่ 340°
// แต่ Blockbench ชอบเขียนค่าถัดไปเป็น -360 หรือ 0 ตรง ๆ ซึ่งทำให้ตัวหมุนย้อนกลับ
//
// สคริปต์นี้เขียนคีย์ PRoot ของ Normal-Attack-Sword-End-3 ให้เป็น:
//     0.0   -> 340        รับต่อจากท่าตีพอดี
//     0.125 -> pre 360 / post 0    หมุนต่อไปข้างหน้าจนครบรอบ แล้วกระโดดเป็น 0 ทันที
//     1.0   -> มุมท่ายืนชุด 1 (อ่านจาก Stand-Sword-1 ให้เอง) = ต่อเข้าท่ายืนแบบไร้รอยต่อ
//
// pre/post = กระโดดค่าในเฟรมเดียว ไม่มีการไล่ค่า -> มองไม่เห็นการหมุนย้อนเลย
// (360° กับ 0° คือมุมเดียวกัน)
//
// รันซ้ำได้ ถ้าถูกต้องอยู่แล้วจะไม่แตะไฟล์

const fs = require('fs');
const TAB = String.fromCharCode(9);
const NL = String.fromCharCode(10);
const ANIM = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP/animations/';

// ชุดที่ต้องซ่อม (เพิ่มอาวุธใหม่ที่ก๊อปโครงคลิปคาตานะไปได้ที่นี่ — หอก mb:spear ถอดออกแล้ว 17 ก.ย.)
const JOBS = [
  { label: 'คาตานะ', file: '1-Nomal-Attack-EpicFight.animation.json', idleFile: '1-EpicFight.animation.json', w: 'Sword', idle: 'Stand-Sword-1' },
  // ขวาน (18 ก.ย.) / มีดคู่ (17 ก.ย.) ไม่อยู่ในลิสต์แล้ว: ผู้ใช้ทำคลิปเองแล้ว ไม่ใช่สำเนาคาตานะ ห้ามให้สคริปต์เขียนทับ PRoot ของ End-3
];
for (const JOB of JOBS) {
if (!fs.existsSync(ANIM + JOB.file)) { console.log('[' + JOB.label + '] ไม่มีไฟล์ ' + JOB.file + ' ข้าม'); continue; }
console.log('[' + JOB.label + '] ' + JOB.file);
const FILE = ANIM + JOB.file;
const CLIP = 'animation.player_Epic_Fight.Normal-Attack-' + JOB.w + '-End-3';
const ATTACK = 'animation.player_Epic_Fight.Normal-Attack-' + JOB.w + '-3';
const HANDOVER = 0.6;   // v.mb_atk_len_3 ใน player.entity.json (คาตานะกับหอกใช้เลขเดียวกัน)
const WRAP_AT = 0.125;  // ต้องมากกว่า blend_transition (0.1) ของ attack_3_end

const j = JSON.parse(fs.readFileSync(FILE, 'utf8'));
const end = j.animations[CLIP];
const atk = j.animations[ATTACK];
if (!end || !atk) { console.error('ไม่เจอคลิปในไฟล์'); process.exit(1); }

// มุมของท่ายืนชุด 1 — ให้ท่าเก็บท่าไปจบตรงนั้นพอดี จะได้ไม่ต้องเบลนด์เพิ่มตอนกลับเข้าท่ายืน
const IDLE_FILE = ANIM + JOB.idleFile;
let idleY = 0;
try {
  const idle = JSON.parse(fs.readFileSync(IDLE_FILE, 'utf8'))
    .animations['animation.player_Epic_Fight.' + JOB.idle];
  const r = idle.bones.PRoot.rotation;
  const first = Array.isArray(r) ? r : r[Object.keys(r).sort((a, b) => a - b)[0]];
  idleY = (Array.isArray(first) ? first : (first.post || first.pre))[1];
} catch { }

// มุมที่ท่าตีส่งไม้ต่อมาจริง ๆ
const ar = atk.bones.PRoot.rotation;
const times = Object.keys(ar).map(Number).sort((a, b) => a - b);
let k = times[0];
for (const t of times) if (t <= HANDOVER) k = t;
let hk = ar[String(k)] || ar[k.toFixed(1)];
// (18 ก.ย.) คลิปตีของผู้ใช้รุ่นใหม่ห่อ 340 -> 0 ไว้ในตัวเองแล้ว (คีย์สุดท้าย pre/post) -> ท่าเก็บท่าเริ่มที่ post
if (hk && !Array.isArray(hk)) hk = hk.post || hk.pre;
const handoff = hk ? hk[1] : undefined;
if (typeof handoff !== 'number') { console.log('   ! อ่านมุมส่งต่อจากท่าตีไม่ได้ (' + JSON.stringify(hk) + ') ไม่แตะไฟล์'); continue; }

// handoff 0 = ท่าตีห่อรอบเองแล้ว ไม่ต้องมีคีย์ 0.125 (เคยเขียน null ลงไฟล์เพราะอ่าน pre/post ไม่ออก — 18 ก.ย.)
const target = handoff === 0 ? {
  '0.0': [0, 0, 0],
  '1.0': [0, idleY, 0],
} : {
  '0.0': [0, handoff, 0],
  [String(WRAP_AT)]: { pre: [0, 360, 0], post: [0, 0, 0] },
  '1.0': [0, idleY, 0],
};

const current = JSON.stringify(end.bones.PRoot.rotation);
if (current === JSON.stringify(target)) {
  console.log('1) ท่าหมุนรอบตัว : ถูกต้องอยู่แล้ว');
} else {
  console.log('1) ท่าหมุนรอบตัว : ของเดิม ' + current);
  end.bones.PRoot.rotation = target;
  console.log('                   แก้เป็น ' + JSON.stringify(target));
  console.log('   (ท่าตีส่งไม้ต่อมาที่ ' + handoff + '° — ถ้าแก้ท่าตีให้จบมุมอื่น สคริปต์จะตามให้เอง)');
}


// ---------- ซ่อมที่ 2: ฐานดาบ (bone3) ของท่าตีไม้ 1 ----------
//  ไม้ 2 / ไม้ 3 / ท่าเก็บท่า ใช้ bone3 = [0.18, 0.06, 0.92] กันหมด
//  แต่ไม้ 1 ไม่มีคีย์เลย -> ตกกลับ bind pose [0,0,0] = ฐานดาบกระโดดแล้วเด้งกลับ
//  ใส่ให้ไล่จากค่าท่ายืน -> ค่าที่ท่าเก็บท่ารอรับพอดี
const ATK1 = "animation.player_Epic_Fight.Normal-Attack-" + JOB.w + "-1";
const IDLE_B3 = [0.17973, -1.93891, 0.91711];   // ค่าใน Stand-Sword-1
const ATK_B3  = [0.18, 0.06, 0.92];             // ค่าที่ไม้ 2/3 และท่าเก็บท่าใช้
const a1 = j.animations[ATK1];
if (a1) {
  const want = { "0.0": IDLE_B3, "0.2": ATK_B3 };
  const cur = a1.bones.bone3 && a1.bones.bone3.position;
  if (JSON.stringify(cur) !== JSON.stringify(want)) {
    a1.bones.bone3 = Object.assign({}, a1.bones.bone3, { position: want });
    console.log('2) ฐานดาบไม้ 1   : ใส่คีย์ bone3 ให้แล้ว (ฐานดาบไม่กระโดดแล้ว)');
  } else {
    console.log('2) ฐานดาบไม้ 1   : ถูกต้องอยู่แล้ว');
  }
}

// เขียนไฟล์ครั้งเดียวตอนจบ หลังซ่อมครบทุกจุด
fs.writeFileSync(FILE, JSON.stringify(j, null, TAB) + NL);
}
