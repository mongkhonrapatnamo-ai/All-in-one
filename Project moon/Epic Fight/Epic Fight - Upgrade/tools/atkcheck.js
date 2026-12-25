// ตรวจชุดท่าตี "ทุกชุด" พร้อมกัน:
//   1. ความยาวที่ตั้งไว้ (v.mb_atk_len_*) ตรงกับคีย์เฟรมสุดท้ายจริงไหม
//      -> ถ้าตั้งสั้นไป ท่าจะถูกตัดกลางคัน / ตั้งยาวไป ตัวจะค้างที่เฟรมสุดท้าย
//   2. รอยต่อ ท่าตี -> ท่าเก็บท่า -> ท่ายืน  ของ PRoot ต่อเนื่องไหม
//      -> ต่างกันเกิน 90 องศา = จะเห็นตัวสะบัด/หมุนย้อน
//   3. bone ที่ท่าตีคีย์ไว้ ครบเท่าท่ายืนไหม (bone ที่ขาดจะตกกลับ bind pose)
const fs = require('fs');
const path = require('path');
const BS = String.fromCharCode(92);
function strip(s) {
  let out = '', i = 0, inStr = false, esc = false;
  while (i < s.length) {
    const c = s[i];
    if (inStr) { out += c; if (esc) { esc = false; } else if (c === BS) { esc = true; } else if (c === '"') { inStr = false; } i++; continue; }
    if (c === '"') { inStr = true; out += c; i++; continue; }
    if (c === '/' && s[i + 1] === '/') { while (i < s.length && s[i] !== '\n') i++; continue; }
    out += c; i++;
  }
  return out;
}
const ROOT = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP/animations/';
const clips = {};
const walkJson = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walkJson(path.join(d, e.name)) : (e.name.endsWith('.json') ? [path.join(d, e.name)] : []));   // (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อย
for (const fp of walkJson(ROOT)) {
  const j = JSON.parse(strip(fs.readFileSync(fp, 'utf8')));
  for (const [n, a] of Object.entries(j.animations || {})) clips[n.replace('animation.player_Epic_Fight.', '')] = a;
}
const lastKey = a => {
  let m = 0;
  for (const b of Object.values(a.bones || {}))
    for (const ch of ['rotation', 'position', 'scale']) {
      const c = b[ch];
      if (c && typeof c === 'object' && !Array.isArray(c)) for (const t of Object.keys(c)) m = Math.max(m, Number(t));
    }
  return m;
};
const yAt = (a, t) => {
  const r = a.bones && a.bones.PRoot && a.bones.PRoot.rotation;
  if (!r) return null;
  if (Array.isArray(r)) return r[1];
  const ks = Object.keys(r).map(Number).sort((x, y) => x - y);
  let k = ks[0];
  for (const q of ks) if (q <= t) k = q;
  const v = r[Object.keys(r).find(x => Number(x) === k)];
  return (Array.isArray(v) ? v : (v.post || v.pre))[1];
};

// ชุด -> [ชื่อคลิปตี 1/2/3, ชื่อท่าเก็บท่า, ท่ายืน, ความยาวที่ตั้งไว้]
const SETS = {
  'มือเปล่า (Normal)': { atk: n => `Normal-Attack-${n}`, end: n => `Normal-Attack-End-${n}`, idle: 'Stand-Normal', len: [0.3, 0.3, 0.3], lenE: 0.4 },
  'อาวุธ Minecraft (Global)': { atk: n => `Global-Attack-${n}`, end: n => `Global-Attack-End-${n}`, idle: 'Stand-Global', len: [0.4, 0.5, 0.4], lenE: 0.4 },
  'คาตานะ (Sword)': { atk: n => `Normal-Attack-Sword-${n}`, end: n => `Normal-Attack-Sword-End-${n}`, idle: 'Stand-Sword-1', len: [0.2, 0.8, 0.6], lenE: 1 },
  // ชุด A / D — เลขต้องตรงกับบรรทัด "v.mb_atk_len_* = v.mb_hold_axe / v.mb_hold_dagger ? ..." ใน player.entity.json
  'ขวาน mb:axe (Axe)': { atk: n => `Normal-Attack-Axe-${n}`, end: n => `Normal-Attack-Axe-End-${n}`, idle: 'Stand-Axe', len: [0.8, 0.3, 0.9], lenE: [0.4, 0.3, 0.2917] },
  //  มีดคู่ = คลิปของผู้ใช้ 4 ไม้ (17 ก.ย.) ท่าเก็บท่า 0.3 ทุกไม้
  //  lenE เป็น array ได้ (ท่าเก็บท่ายาวไม่เท่ากัน) — ใน player.entity.json ใช้ค่าสูงสุด
  'มีดคู่ mb:dagger (Dagger)': { atk: n => `Normal-Attack-Dagger-${n}`, end: n => `Normal-Attack-Dagger-End-${n}`, idle: 'Stand-Dagger', len: [0.5, 0.3, 0.3, 0.6], lenE: [0.3, 0.3, 0.3, 0.37], hits: 4 },
  //  Dark Spear (1 ต.ค.) ชุดท่าของตัวเอง (Spear-EpicFight.animation.json) แต่ตัวคุมท่ายังใช้ความยาวของคาตานะ (v.mb_hold_sword)
  //  -> ผู้ใช้ทำท่าใหม่แล้วความยาวเปลี่ยน = ตรงนี้ฟ้อง ต้องไปเติม (v.mb_hold_spear ? ความยาวใหม่ : ...) ใน v.mb_len ของ state นั้น
  'Dark Spear mb:dark_spear (Spear)': { atk: n => `Normal-Attack-Spear-${n}`, end: n => `Normal-Attack-Spear-End-${n}`, idle: 'Stand-Spear-1', len: [0.5, 0.5, 1.1], lenE: [0.2, 0.3, 0.4] },   // v.mb_len ของหอกตามคลิปจริง (spear_sync.py) — ผู้ใช้เปลี่ยนความยาวท่าตีแล้วแก้เลขตรงนี้ตาม
  //  (4 ต.ค.) เคียว Yume Shirokane: ชุดท่าของตัวเองแบบหอก (Scythe-Attack-EpicFight.animation.json — ตั้งต้นเป็นสำเนาท่าหอก) / เลขจาก attack_timing.json แถว "เคียว"
  //  (5 ต.ค.) ผู้ใช้เปลี่ยนชื่อคลิปเคียว Stand-Scythe-1 -> Stand-Scythe (ตัด -1) + ทำท่าใหม่ทั้งชุด
  'Yume Shirokane mb:yume_shirokane (Scythe)': { atk: n => `Normal-Attack-Scythe-${n}`, end: n => `Normal-Attack-Scythe-End-${n}`, idle: 'Stand-Scythe', len: [0.5, 0.5, 0.75], lenE: [0.4, 0.4, 0.45] },
  //  (5 ต.ค.) คาตานะ Yume ชุดท่าของตัวเอง (YKatana-Nomal-Attack-EpicFight.animation.json = ชุด 1 ของคาตานะ) / แถว "คาตานะ Yume" ใน attack_timing.json
  'Yume Katana mb:yume_katana (YKatana)': { atk: n => `Normal-Attack-YKatana-${n}`, end: n => `Normal-Attack-YKatana-End-${n}`, idle: 'Stand-YKatana', len: [0.4, 0.8, 0.6], lenE: 1 },
  //  (8 ต.ค.) อาวุธชุดใหม่ (tools/build_weapons5.py) — ตั้งต้นเป็นสำเนาชุดท่าต้นแบบ / เลขจาก attack_timing.json แถวของแต่ละชิ้น
  'Reigirisu mb:reigirisu (Reigirisu)': { atk: n => `Normal-Attack-Reigirisu-${n}`, end: n => `Normal-Attack-Reigirisu-End-${n}`, idle: 'Stand-Reigirisu', len: [0.5, 0.5, 0.75], lenE: [0.4, 0.4, 0.45] },
  'Guitasyckle mb:guitasyckle (Guitar)': { atk: n => `Normal-Attack-Guitar-${n}`, end: n => `Normal-Attack-Guitar-End-${n}`, idle: 'Stand-Guitar', len: [0.8, 0.3, 0.75], lenE: [0.4, 0.3, 0.31] },
  'Gothic Sword mb:gothic_sword (Gothic)': { atk: n => `Normal-Attack-Gothic-${n}`, end: n => `Normal-Attack-Gothic-End-${n}`, idle: 'Stand-Gothic', len: [0.35, 0.45, 0.4], lenE: [0.3, 0.3, 0.4] },
  'Aegis Shield mb:aegis_shield (Shield)': { atk: n => `Normal-Attack-Shield-${n}`, end: n => `Normal-Attack-Shield-End-${n}`, idle: 'Stand-Shield', len: [0.4, 0.25, 0.85], lenE: [0.3, 0.25, 0.4] },
  'Spear mb:lance (Lance)': { atk: n => `Normal-Attack-Lance-${n}`, end: n => `Normal-Attack-Lance-End-${n}`, idle: 'Stand-Lance', len: [0.5, 0.5, 1.1], lenE: [0.2, 0.3, 0.4] },
};

let bad = 0;
for (const [name, S] of Object.entries(SETS)) {
  console.log('\n=== ' + name + ' ===');
  const idle = clips[S.idle];
  const idleY = idle ? yAt(idle, 0) : null;
  const idleBones = idle ? Object.keys(idle.bones || {}) : [];
  for (let n = 1; n <= (S.hits || 3); n++) {
    const A = clips[S.atk(n)], E = clips[S.end(n)];
    if (!A) { console.log('  ไม้ ' + n + ': *** ไม่เจอคลิป ' + S.atk(n) + ' ***'); bad = 1; continue; }
    if (!E) { console.log('  ไม้ ' + n + ': *** ไม่เจอคลิป ' + S.end(n) + ' ***'); bad = 1; continue; }
    // ความยาวคลิป = animation_length ที่คลิปประกาศ (ถ้ามี) — คลิปที่ค้างเฟรมท้ายไว้ (เช่น มีดคู่ไม้ 1 คีย์สุดท้าย 0.4 ยาว 0.5) ไม่นับว่าผิด
    // (1 ต.ค.) ตัวเลข len/lenE ของแต่ละชุดมาจาก attack_timing.json (tools/apply_attack_timing.py เขียนให้) อย่าแก้มือ
    const la = Number(A.animation_length) || lastKey(A), le = Number(E.animation_length) || lastKey(E);
    const cfg = S.len[n - 1];
    const warn = [];
    if (Math.abs(la - cfg) > 0.001) warn.push('ตั้งไว้ ' + cfg + ' แต่คีย์สุดท้ายอยู่ที่ ' + la.toFixed(3));
    const lenE = Array.isArray(S.lenE) ? S.lenE[n - 1] : S.lenE;
    if (Math.abs(le - lenE) > 0.001) warn.push('ท่าเก็บท่าตั้งไว้ ' + lenE + ' แต่คีย์สุดท้าย ' + le.toFixed(3));
    // รอยต่อ PRoot
    const endA = yAt(A, cfg), startE = yAt(E, 0), finishE = yAt(E, le);
    const d = (x, y) => (x === null || y === null) ? null : Math.abs(x - y);
    const seams = [];
    const d1 = d(endA, startE), d2 = d(finishE, idleY);
    if (d1 !== null && d1 > 90) seams.push('ตี->เก็บท่า ต่าง ' + d1.toFixed(0) + '°');
    if (d2 !== null && d2 > 90) seams.push('เก็บท่า->ยืน ต่าง ' + d2.toFixed(0) + '°');
    // bone ที่ขาด
    const miss = idleBones.filter(b => !(A.bones || {})[b]);
    const line = '  ไม้ ' + n + ': ตี ' + la.toFixed(2) + 's  เก็บท่า ' + le.toFixed(2) + 's';
    if (warn.length || seams.length) { bad = 1; console.log(line + '   !! ' + warn.concat(seams).join(' | ')); }
    else console.log(line + '   ok');
    if (miss.length) console.log('        bone ที่ท่าตีไม่ได้คีย์ (จะตกกลับ bind pose): ' + miss.join(' '));
  }
}
console.log('\n' + (bad ? '=== มีจุดที่ต้องแก้ ===' : '=== ทุกชุดตรงหมด ==='));
