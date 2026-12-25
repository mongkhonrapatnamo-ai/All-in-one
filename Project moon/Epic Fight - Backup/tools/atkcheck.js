// ตรวจชุดท่าตี "ทุกชุด" พร้อมกัน:
//   1. ความยาวที่ตั้งไว้ (v.mb_atk_len_*) ตรงกับคีย์เฟรมสุดท้ายจริงไหม
//      -> ถ้าตั้งสั้นไป ท่าจะถูกตัดกลางคัน / ตั้งยาวไป ตัวจะค้างที่เฟรมสุดท้าย
//   2. รอยต่อ ท่าตี -> ท่าเก็บท่า -> ท่ายืน  ของ PRoot ต่อเนื่องไหม
//      -> ต่างกันเกิน 90 องศา = จะเห็นตัวสะบัด/หมุนย้อน
//   3. bone ที่ท่าตีคีย์ไว้ ครบเท่าท่ายืนไหม (bone ที่ขาดจะตกกลับ bind pose)
const fs = require('fs');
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
const ROOT = 'D:/Project moon/Epic Fight/Epic Fight/RP/animations/';
const clips = {};
for (const f of fs.readdirSync(ROOT)) {
  if (!f.endsWith('.json')) continue;
  const j = JSON.parse(strip(fs.readFileSync(ROOT + f, 'utf8')));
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
  'คาตานะ (Sword)': { atk: n => `Normal-Attack-Sword-${n}`, end: n => `Normal-Attack-Sword-End-${n}`, idle: 'Stand-Sword-1', len: [0.2, 0.8, 0.6], lenE: 1.0 },
};

let bad = 0;
for (const [name, S] of Object.entries(SETS)) {
  console.log('\n=== ' + name + ' ===');
  const idle = clips[S.idle];
  const idleY = idle ? yAt(idle, 0) : null;
  const idleBones = idle ? Object.keys(idle.bones || {}) : [];
  for (let n = 1; n <= 3; n++) {
    const A = clips[S.atk(n)], E = clips[S.end(n)];
    if (!A) { console.log('  ไม้ ' + n + ': *** ไม่เจอคลิป ' + S.atk(n) + ' ***'); bad = 1; continue; }
    if (!E) { console.log('  ไม้ ' + n + ': *** ไม่เจอคลิป ' + S.end(n) + ' ***'); bad = 1; continue; }
    const la = lastKey(A), le = lastKey(E);
    const cfg = S.len[n - 1];
    const warn = [];
    if (Math.abs(la - cfg) > 0.001) warn.push('ตั้งไว้ ' + cfg + ' แต่คีย์สุดท้ายอยู่ที่ ' + la.toFixed(3));
    if (Math.abs(le - S.lenE) > 0.001) warn.push('ท่าเก็บท่าตั้งไว้ ' + S.lenE + ' แต่คีย์สุดท้าย ' + le.toFixed(3));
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
