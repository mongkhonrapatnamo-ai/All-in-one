// สร้าง RP/animations/mb_arm_layer.animation.json จากคลิปของผู้ใช้
// (ท่ากางโล่ + ท่ากินอาหาร — ทั้งสองอย่างต้องขยับแค่แขน)
//
// ทำไมต้องมีตัวนี้: ท่าพวกนี้ต้องขยับ "แค่แขน" ส่วนลำตัว/ขา ต้องเล่นท่าเดิน/วิ่ง/ยืนต่อไป
// แต่คลิปโล่ชุด Global คีย์ทั้งตัว (PRoot ขา หัว ครบ)
// ถ้าเอาไปเล่นทั้งดุ้นแบบเลเยอร์ ตัวจะโดนลากไปอยู่ท่าโล่หมดทั้งตัว
// ส่วนคลิปกินคีย์แค่ 3 bone อยู่แล้ว แต่ต้องติดธง override เหมือนกัน
// ไม่งั้นท่ากินจะไป "บวก" กับท่าเดินที่ทับอยู่ (แขนหมุนสองเท่า)
//
// ตัวนี้ก๊อปเฉพาะ bone ฝั่งแขน แล้วติดธง override_previous_animation
// = "ล้าง bone พวกนี้กลับ bind pose ก่อน แล้วค่อยทับด้วยท่าโล่"
// -> แขนเป็นท่าโล่เต็ม ๆ ไม่ไปบวกกับท่าเดินที่ทับอยู่ ส่วนที่เหลือไม่ถูกแตะเลย
//
// ===================== ท่าแยกซ้าย/ขวา =====================
// โล่อยู่มือซ้าย (ช่อง offhand) กับอยู่มือขวา (mainhand) ใช้คนละคลิป
// แต่ละช่องมี "ลิสต์ชื่อที่ยอมรับ" เรียงตามลำดับความอยากได้ เจอตัวไหนก่อนใช้ตัวนั้น
// (เผื่อ Blockbench ต่อเลขท้ายชื่อตอนก๊อปคลิปข้ามไฟล์ เช่น -Normal2 / -Normal3)
// หาจากไฟล์ไหนก็ได้ใน RP/animations — ตัวนี้ไล่อ่านทุกไฟล์ให้เอง
//
// อยากทำท่า "โล่มือขวา + ถืออาวุธ" แยกอีกตัว: ตั้งชื่อ Right-Hold-Shield-Normal2
// แล้วรันใหม่ เดี๋ยวมันหยิบไปใช้ให้เอง (ตอนนี้ยืมท่าโล่มือขวาตัวเดียวกันอยู่)
//
// หมายเหตุ: โล่อยู่มือขวา = มือหลักไม่ได้ถืออาวุธ -> v.mb_armed เป็น 0 เสมอ
//           ช่อง _g_r เลยแทบไม่ถูกใช้จริง มีไว้ให้ครบคู่เฉย ๆ
//
// *** ผู้ใช้ export คลิปโล่/คลิปกินใหม่จาก Blockbench เมื่อไหร่ ต้องรันตัวนี้ใหม่ ***
//     node "E:/Project moon/Epic Fight/Epic Fight - Upgrade/tools/build_arm_layer.js"
const fs = require('fs');
const path = require('path');

const ROOT = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/';
const ANIM = ROOT + 'RP/animations/';
const OUT = ANIM + 'mb_arm_layer.animation.json';
const SELF = 'mb_arm_layer.animation.json';

// bone ที่ "ไม่ใช่แขน" — ตัดทิ้งหมด ที่เหลือ (แขน + อาวุธในมือ) เก็บไว้
const BODY = new Set(['proot', 'pwaist', 'pbody1', 'pbody2', 'phead',
  'prightleg1', 'prightleg2', 'pleftleg1', 'pleftleg2']);
// ท่ากิน / กล้องส่องทางไกล: เก็บหัวไว้ด้วย (คลิปก้มหัว/ยกกล้องส่อง) ตัดแค่ลำตัวกับขา
const BODY_KEEP_HEAD = new Set(['proot', 'pwaist', 'pbody1', 'pbody2',
  'prightleg1', 'prightleg2', 'pleftleg1', 'pleftleg2']);
// ท่านั่ง: กลับกัน — เก็บ PRoot + ขา ตัดแขน/ลำตัว/หัว/อาวุธทิ้ง
// (ท่อนบนปล่อยให้ท่าถืออาวุธของ c.mb_body เล่นต่อตามที่สั่งไว้)
const ARMS = new Set(['prightarm1', 'prightarm2', 'pleftarm1', 'pleftarm2',
  'pbody1', 'pbody2', 'phead', 'bone', 'bone2', 'bone3']);

// [id ที่จะเขียนออก, ลิสต์ชื่อคลิปที่ยอมรับ เรียงตามลำดับ, (ไม่บังคับ) ลิสต์ bone ที่ตัดทิ้ง]
//   _l = โล่มือซ้าย (offhand)   _r = โล่มือขวา (mainhand)
//   _n = ชุดมือเปล่า            _g = ชุดถืออาวุธ
const WANT = [
  ['animation.mb.shield_arm_n_l', ['Left-Hold-Shield-Normal', 'Hold-Shield-Normal']],
  ['animation.mb.shield_arm_end_n_l', ['Left-Hold-Shield-End-Normal', 'Hold-Shield-End-Normal']],
  ['animation.mb.shield_arm_g_l', ['Left-Hold-Shield-Normal2', 'Hold-Shield-Normal2', 'Hold-Shield-Normal']],
  ['animation.mb.shield_arm_end_g_l', ['Left-Hold-Shield-End-Normal2', 'Hold-Shield-End-Normal2', 'Hold-Shield-End-Normal']],
  ['animation.mb.shield_arm_n_r', ['Right-Hold-Shield-Normal', 'Hold-Shield-Normal']],
  ['animation.mb.shield_arm_end_n_r', ['Right-Hold-Shield-End-Normal3', 'Right-Hold-Shield-End-Normal', 'Hold-Shield-End-Normal']],
  ['animation.mb.shield_arm_g_r', ['Right-Hold-Shield-Normal2', 'Right-Hold-Shield-Normal', 'Hold-Shield-Normal']],
  ['animation.mb.shield_arm_end_g_r', ['Right-Hold-Shield-End-Normal2', 'Right-Hold-Shield-End-Normal3', 'Right-Hold-Shield-End-Normal', 'Hold-Shield-End-Normal']],
  // ท่ากิน/ดื่ม — ต้นฉบับคีย์แค่ PRightArm1/PRightArm2/PHead อยู่แล้ว ไม่มีอะไรให้ตัด
  // แต่ต้องได้ธง override ไม่งั้นแขนไปบวกกับท่าเดิน
  ['animation.mb.eat_arm', ['Eat-Normal'], BODY_KEEP_HEAD],
  ['animation.mb.spyglass_arm', ['SpyGlass'], BODY_KEEP_HEAD],
  ['animation.mb.spyglass_arm_end', ['SpyGlass-End'], BODY_KEEP_HEAD],
  ['animation.mb.sit_legs', ['Sit'], ARMS],
];

// ทำดัชนี "ชื่อคลิปสั้น -> ข้อมูล" จากไฟล์อนิเมชั่นทุกไฟล์ (ยกเว้นไฟล์ที่ตัวเองเขียน)
const index = new Map();
for (const f of fs.readdirSync(ANIM)) {
  if (!f.endsWith('.json') || f === SELF) continue;
  let data;
  try { data = JSON.parse(fs.readFileSync(ANIM + f, 'utf8')); }
  catch (e) { console.log('อ่านไม่ได้ ข้ามไป: ' + f + '  (' + e.message + ')'); continue; }
  for (const [id, clip] of Object.entries(data.animations || {})) {
    const short = id.split('.').pop();
    if (!index.has(short)) index.set(short, { file: f, clip });
  }
}

const out = { format_version: '1.8.0', animations: {} };
const missing = [];
for (const [id, names, stripSet, opts] of WANT) {
  const strip = stripSet || BODY;
  const o = opts || {};
  let hit, used;
  for (const n of names) {
    hit = index.get(n);
    if (hit) { used = n; break; }
  }
  if (!hit) { console.log('หาคลิปไม่เจอเลย: ' + names.join(' / ')); process.exitCode = 1; continue; }
  // ไม่ได้ชื่อตัวแรกที่อยากได้ = ยังไม่มีคลิปเฉพาะของช่องนี้ ยืมตัวอื่นมาใช้ก่อน
  if (used !== names[0]) missing.push(names[0] + '  (ตอนนี้ยืม ' + used + ')');

  const src = hit.clip;
  const bones = {};
  for (const [name, ch] of Object.entries(src.bones || {})) {
    if (strip.has(name.toLowerCase())) continue;
    bones[name] = ch;
  }
  out.animations[id] = {
    loop: o.loop ?? src.loop ?? 'hold_on_last_frame',
    // ล้าง bone ที่คลิปนี้คีย์กลับ bind pose ก่อนทับ — หัวใจของการทำเลเยอร์เฉพาะแขน
    override_previous_animation: o.override ?? true,
    animation_length: src.animation_length,
    bones,
  };
  console.log(id.padEnd(36) + ' <- ' + used.padEnd(26) +
    ' (' + Object.keys(bones).length + '/' + Object.keys(src.bones || {}).length +
    ' bone, ยาว ' + src.animation_length + 's, ' + path.basename(hit.file) + ')');
}

fs.writeFileSync(OUT, JSON.stringify(out, null, '\t') + String.fromCharCode(10));
console.log('เขียน ' + OUT);
if (missing.length) {
  console.log(String.fromCharCode(10) + 'ช่องที่ยังไม่มีคลิปเฉพาะ ' + missing.length + ' ตัว (ใช้ของมือซ้ายไปก่อน):');
  for (const m of missing) console.log('   ' + m);
  console.log('ทำใน Blockbench ตั้งชื่อให้ตรง แล้วรันตัวนี้ใหม่');
}
