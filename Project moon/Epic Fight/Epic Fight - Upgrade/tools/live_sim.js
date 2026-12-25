// live_sim.js — ตัวจำลองตัวคุมท่าแบบใช้สูตรจริง (23 ต.ค. 2026 21:45)
//   ผู้ใช้: "บางครั้งเวลากระโดดตี กดกระโดดค้าง แล้วก็วิ่งไปด้วย อนิเมชั่นจะค้าง แล้วเสียงก็ค้างด้วย"
//   ต่างจาก sim.js / fuzz.js (เขียนตัวแปรเตรียมเองบางส่วน): ตัวนี้รัน initialize + pre_animation "จริง" จาก player.entity.json
//   แล้วรันตัวคุมท่าตามลำดับใน mb_root (body -> arm -> leg -> fx) เฟรมละ 1 transition ต่อตัวคุม (แบบเกม)
//   ป้อนปุ่มแบบเกม: กดค้างกระโดด + วิ่ง (กระโดดต่อเนื่อง) + คลิกตีรัว ทุกอาวุธ (มือเปล่า / ธนู / ของ vanilla / อาวุธ Epic Fight ทุกชิ้น)
//   หา: state สลับไปมาทุกเฟรม (ท่าค้างเฟรมแรก) / state เสียง (mb_fx) เข้าใหม่รัว ๆ (เสียงซ้ำค้าง) / ท่าตี-โดนตีค้างนานผิดปกติ
//   node tools/live_sim.js [แพ็ก]   (ค่าเริ่ม = แพ็กหลัก) — exit 1 ถ้าเจอปัญหา
const fs = require('fs');
const path = require('path');

const PACK = (process.argv[2] || 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe').replace(/\\/g, '/');
const BS = String.fromCharCode(92);
function strip(s) {
  let out = '', i = 0, inStr = false, esc = false;
  while (i < s.length) {
    const c = s[i];
    if (inStr) { out += c; if (esc) { esc = false; } else if (c === BS) { esc = true; } else if (c === '"') { inStr = false; } i++; continue; }
    if (c === '"') { inStr = true; out += c; i++; continue; }
    if (c === '/' && s[i + 1] === '/') { while (i < s.length && s[i] !== '\n') i++; continue; }
    if (c === '/' && s[i + 1] === '*') { i += 2; while (i < s.length && !(s[i] === '*' && s[i + 1] === '/')) i++; i += 2; continue; }
    out += c; i++;
  }
  return out;
}
function find(rel) {                       // แพ็กแยกโฟลเดอร์ย่อย (packpaths) หรือแบบแบน
  const direct = path.join(PACK, rel);
  if (fs.existsSync(direct)) return direct;
  const dir = path.join(PACK, path.dirname(rel)), name = path.basename(rel);
  for (const d of fs.readdirSync(dir, { withFileTypes: true })) {
    if (d.isDirectory() && fs.existsSync(path.join(dir, d.name, name))) return path.join(dir, d.name, name);
  }
  throw new Error('ไม่เจอ ' + rel);
}
const rd = rel => JSON.parse(strip(fs.readFileSync(find(rel), 'utf8').replace(/^\uFEFF/, '')));

const ent = rd('RP/entity/player.entity.json')['minecraft:client_entity'].description;
const AC = {};
for (const f of ['mb_player_body', 'mb_arm_layer', 'mb_leg_layer', 'mb_fx']) Object.assign(AC, rd(`RP/animation_controllers/${f}.ac.json`).animation_controllers);
const CTRL = [['body', 'controller.animation.mb_player_body'], ['arm', 'controller.animation.mb_arm_layer'],
              ['leg', 'controller.animation.mb_leg_layer'], ['fx', 'controller.animation.mb_fx']].filter(([, id]) => AC[id]);

// ---------------- Molang -> JS ----------------
const IN = {};                        // ค่า query ของเฟรมนี้
const PROPS = {};                     // entity property (ฝั่ง BP ตั้ง)
let ITEM = '', OFF = '';
const QF = {
  is_item_name_any: (slot, _i, ...names) => names.includes(slot.includes('offhand') ? OFF : ITEM),
  get_equipped_item_name: () => (ITEM ? ITEM.split(':')[1] : ''),
  has_property: p => p in PROPS,
  property: p => PROPS[p] ?? 0,
  is_riding_any_entity_of_type: () => false,
  position_delta: () => 0,
};
const Q = new Proxy({}, { get: (_, k) => (k in QF ? QF[k] : (IN[k] ?? 0)) });
const V = new Proxy({}, { get: (t, k) => t[k] ?? 0 });
const C = V;
const rad = Math.PI / 180;
const M = {
  clamp: (x, a, b) => Math.min(b, Math.max(a, x)), lerp: (a, b, t) => a + (b - a) * t, pow: Math.pow, sqrt: Math.sqrt,
  sin: x => Math.sin(x * rad), cos: x => Math.cos(x * rad), abs: Math.abs, floor: Math.floor, min: Math.min, max: Math.max,
  mod: (a, b) => a % b, atan2: (y, x) => Math.atan2(y, x) / rad, asin: x => Math.asin(x) / rad, random: (a, b) => a + Math.random() * (b - a),
};
function toJS(e) {
  const strs = [];
  e = e.replace(/'[^']*'/g, m => { strs.push(m); return `\u0001${strs.length - 1}\u0001`; });
  e = e.replace(/\b(?:query|q)\.(\w+)/g, 'Q.$1').replace(/\b(?:variable|v)\.(\w+)/g, 'V.$1')
       .replace(/\b(?:context|c)\.(\w+)/g, 'C.$1').replace(/\b(?:temp|t)\.(\w+)/g, 'V._t_$1').replace(/\bmath\.(\w+)/g, 'M.$1');
  return e.replace(/\u0001(\d+)\u0001/g, (_, i) => strs[+i]);
}
const cache = new Map();
function fn(src, body) {
  let f = cache.get(src);
  if (!f) { f = new Function('Q', 'V', 'C', 'M', body); cache.set(src, f); }
  return f;
}
const ev = e => Number(fn('e:' + e, 'return (' + toJS(e) + ');')(Q, V, C, M));
function split(s) {                    // แยกหลายคำสั่งในสตริงเดียว (; นอกวงเล็บ/สตริง)
  const out = []; let d = 0, q = false, cur = '';
  for (const ch of s) {
    if (ch === "'") q = !q;
    if (!q && (ch === '(' || ch === '[')) d++;
    if (!q && (ch === ')' || ch === ']')) d--;
    if (!q && d === 0 && ch === ';') { if (cur.trim()) out.push(cur.trim()); cur = ''; continue; }
    cur += ch;
  }
  if (cur.trim()) out.push(cur.trim());
  return out;
}
function run(list) {
  for (const s of list || []) {
    if (/^\s*[/@]/.test(s)) continue;               // คำสั่ง (/tag ...) ฝั่ง BP
    for (const st of split(s)) {
      const m = st.match(/^(?:variable|v|temp|t)\.(\w+)\s*=\s*([\s\S]+)$/);
      if (!m) continue;
      const key = /^(?:temp|t)\./.test(st) ? '_t_' + m[1] : m[1];
      V[key] = ev(m[2]);
    }
  }
}

// ---------------- ตัวคุมท่า: เฟรมละ 1 transition ----------------
const cur = {};
// HOPS=n (env) = ย้ายได้หลายครั้งในเฟรมเดียว (เผื่อเกมไล่ transition ต่อจนนิ่ง) — วนกลับ state เดิมในเฟรมเดียว = ปัญหา
const HOPS = Math.max(1, Number(process.env.HOPS || 1));
const loops = [];
function stepCtrl(name, id) {
  const S = AC[id].states;
  if (!(name in cur)) { cur[name] = AC[id].initial_state || 'default'; run(S[cur[name]].on_entry); }
  let last = null;
  const seen = [cur[name]];
  for (let hop = 0; hop < HOPS; hop++) {
    let moved = null;
    for (const t of S[cur[name]].transitions || []) {
      const [tgt, cond] = Object.entries(t)[0];
      if (ev(cond)) {
        if (tgt === cur[name]) break;              // ตัวเอง = ไม่ย้าย (เกมไม่เข้า state เดิมซ้ำ)
        run(S[cur[name]].on_exit);
        cur[name] = tgt;
        run(S[tgt].on_entry);
        moved = tgt;
        break;
      }
    }
    if (!moved) break;
    last = moved;
    if (seen.includes(moved)) { loops.push(`${name} วนในเฟรมเดียว ${seen.concat(moved).join(' -> ')}`); break; }
    seen.push(moved);
  }
  return last;
}

// ---------------- อาวุธ / ปุ่ม ----------------
const WEAPONS = ['', 'mb:bow', 'minecraft:diamond_sword', 'minecraft:stick', 'mb:axe', 'mb:dagger', 'mb:onimaru_kunitsuna', 'mb:dark_spear',
  'mb:yume_katana', 'mb:yume_shirokane', 'mb:reigirisu', 'mb:guitasyckle', 'mb:gothic_sword', 'mb:aegis_shield', 'mb:lance', 'mb:demon_spell',
  'minecraft:bread', 'minecraft:spyglass', 'minecraft:bow', 'minecraft:trident', 'minecraft:crossbow'];
// กดค้างคลิกขวาแล้ว "ใช้" ได้จริง (q.is_using_item / main_hand_item_use_duration) — อาวุธ mb:* มี food component (ปุ่มกดค้าง)
const USABLE = it => it.startsWith('mb:') || ['minecraft:bread', 'minecraft:spyglass', 'minecraft:bow', 'minecraft:trident', 'minecraft:crossbow'].includes(it);
const DT = 1 / 20;
let seed = 20261023;
const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;

function reset() {
  for (const k of Object.keys(cur)) delete cur[k];
  for (const k of Object.keys(Object.getOwnPropertyDescriptors(V))) delete V[k];
  Object.assign(IN, { life_time: 0, is_alive: 1, is_on_ground: 1, modified_move_speed: 0, main_hand_item_max_duration: 1 });
  run(ent.scripts.initialize);
}

// สถานการณ์: hop = กดค้างกระโดด (ลงพื้น 1 เฟรมแล้วลอย ~0.6 วิ) / run = วิ่ง / click = ช่วงคลิก (วิ) / sneak / use = กดค้างคลิกขวา
function scenario(item, opt, seconds, report) {
  reset();
  ITEM = item;
  let air = 0, swingT = -9, lastClick = -9, hurtUntil = -9, swings = 0, attacks = 0, missed = 0;
  const pending = [];                  // เวลาที่เหวี่ยงแขน ที่ยังไม่เห็นตัวละครอยู่ในท่าตี
  const hist = Object.fromEntries(CTRL.map(([n]) => [n, []]));
  const fxEnter = [];
  let bodyStay = 0;
  const probs = [];
  const frames = Math.round(seconds / DT);
  for (let f = 0; f < frames; f++) {
    const t = Number((f * DT).toFixed(5));
    IN.life_time = t;
    // กระโดดต่อเนื่อง: บนพื้น 1 เฟรม -> ลอย 12 เฟรม
    if (opt.hop) { air = air > 0 ? air - 1 : 12; IN.is_on_ground = air === 12 || air === 0 ? 1 : 0; IN.is_jumping = 1; } else { IN.is_on_ground = 1; IN.is_jumping = 0; }
    IN.is_sprinting = opt.run ? 1 : 0;
    IN.modified_move_speed = opt.run || opt.walk ? 1.0 : 0;
    IN.is_moving = IN.modified_move_speed > 0 ? 1 : 0;
    IN.is_sneaking = opt.sneak ? 1 : 0;
    IN.is_using_item = opt.use && USABLE(item) ? 1 : 0;
    IN.main_hand_item_use_duration = IN.is_using_item;
    // คลิก: ท่าเหวี่ยงแขน 0.3 วิ (variable.attack_time 0 -> 1) — คลิกระหว่างเหวี่ยงเกินครึ่ง = เริ่มใหม่
    if (opt.click && t - lastClick >= (opt.period || opt.click[0] + rnd() * (opt.click[1] - opt.click[0]))) {
      lastClick = t;
      const prog = (t - swingT) / 0.3;
      // เหวี่ยงเกินครึ่ง = เริ่มใหม่ / (23 ต.ค. 23:00) เริ่มใหม่กลางท่าเหวี่ยง: attack_time กระโดดกลับไปค่าน้อย ๆ "ไม่ผ่าน 0"
      //   (combo.js เจอแบบเดียวกันฝั่ง server 21 ต.ค.) — เดิมตัวจำลองให้มี 0 หนึ่งเฟรม = จับคลิกได้ทุกครั้ง ไม่เห็นบัค
      if (prog >= 1) swingT = t;
      else if (prog >= 0.5) swingT = t - 0.5 * DT;
      if (prog >= 0.5) { swings++; pending.push(t); }
    }
    const prog = (t - swingT) / 0.3;
    V.attack_time = prog > 0 && prog < 1 ? prog : 0;
    if (opt.hurt && rnd() < opt.hurt) hurtUntil = t + 0.5;
    IN.hurt_time = t < hurtUntil ? 1 : 0;
    run(ent.scripts.pre_animation);
    for (const [name, id] of CTRL) {
      const moved = stepCtrl(name, id);
      hist[name].push(cur[name]);
      if (name === 'body') { bodyStay = moved ? 0 : bodyStay + 1; if (moved && /^(attack_[1-4d]|attack_draw|mine)$/.test(moved)) attacks++; }
      if (name === 'fx' && moved && moved !== 'off') fxEnter.push([t, moved]);
    }
    if (opt.trace) console.log(`${t.toFixed(2)} g${IN.is_on_ground} air${V.mb_air} at${V.attack_time.toFixed(2)} sw${V.mb_swing} swt${V.mb_swing_t.toFixed(2)} ca${V.mb_can_attack}  body=${cur.body.padEnd(14)} fx=${cur.fx} st${V.mb_st.toFixed(2)} len${V.mb_len}`);
    // 1) สลับไปมา: 8 เฟรมล่าสุดเปลี่ยน state >= 6 ครั้ง วนอยู่ใน <= 3 state
    for (const [name] of CTRL) {
      const h = hist[name].slice(-9);
      if (h.length === 9) {
        let ch = 0;
        for (let i = 1; i < h.length; i++) if (h[i] !== h[i - 1]) ch++;
        if (ch >= 6 && new Set(h).size <= 3) probs.push(`${name} สลับไปมาทุกเฟรม ${[...new Set(h)].join(' <-> ')} @${t.toFixed(2)}`);
      }
    }
    // 2) เสียงซ้ำ: state เสียงเดียวกันเข้าใหม่ >= 3 ครั้งใน 1 วิ
    const recent = fxEnter.filter(([tt]) => t - tt <= 1.0);
    const cnt = {};
    for (const [, s] of recent) cnt[s] = (cnt[s] || 0) + 1;
    for (const [s, n] of Object.entries(cnt)) if (n >= 3) probs.push(`fx ${s} เล่นใหม่ ${n} ครั้งใน 1 วิ @${t.toFixed(2)}`);
    while (loops.length) probs.push(loops.shift() + ` @${t.toFixed(2)}`);
    // 4) คลิกแล้วไม่ได้อยู่ในท่าตีเลยภายใน 0.6 วิ (ท่าตี / ขุด / สกิล / โดนตี นับว่าตอบสนองแล้ว)
    if (/^(attack|mine|skill|hurt)/.test(cur.body)) pending.length = 0;
    while (pending.length && t - pending[0] > 0.6) { pending.shift(); missed++; }
    // 3) ท่าตี/โดนตีค้าง > 3 วิ
    if (/^(attack|hurt)/.test(cur.body) && bodyStay * DT > 3) probs.push(`body ค้างใน ${cur.body} ${(bodyStay * DT).toFixed(1)} วิ @${t.toFixed(2)}`);
  }
  const uniq = [...new Set(probs.map(p => p.replace(/ @[\d.]+$/, '').replace(/\d+ ครั้ง/, 'N ครั้ง').replace(/[\d.]+ วิ$/, 'N วิ')))];
  // 4) คลิกแล้วท่าตีไม่ออก (คลิปผู้ใช้ 23 ต.ค.: คลิกรัว = attack_time ไม่กลับ 0 -> ไม่เข้าท่าตี ค้างท่ากระโดด / server ยังนับไม้ -> เสียงไม้ 3 ออกเอง)
  if (missed >= 3) { probs.push(`คลิกแล้วท่าตีไม่ออก ${missed} จาก ${swings} ครั้ง`); uniq.push(probs[probs.length - 1]); }
  if (opt.trace) console.log(`เหวี่ยงแขน ${swings} ครั้ง / เข้าท่าตี ${attacks} ครั้ง / คลิกที่ไม่ได้ท่าตี ${missed}`);
  if (report) report(item, uniq, probs);
  return uniq;
}

const SCEN = [
  ['วิ่ง + กดกระโดดค้าง + คลิกรัว', { run: 1, hop: 1, click: [0.05, 0.25] }],
  ['วิ่ง + กดกระโดดค้าง + คลิกปกติ', { run: 1, hop: 1, click: [0.25, 0.6] }],
  ['กระโดดค้างยืนที่ + คลิกรัว', { hop: 1, click: [0.05, 0.3] }],
  ['วิ่ง + คลิกรัว (ไม่กระโดด)', { run: 1, click: [0.05, 0.3] }],
  ['วิ่ง + กระโดดค้าง + คลิกรัว + โดนตี', { run: 1, hop: 1, click: [0.05, 0.4], hurt: 0.03 }],
  ['ย่อ + กระโดดค้าง + คลิก', { sneak: 1, hop: 1, click: [0.1, 0.5] }],
  ['วิ่ง + กระโดดค้าง + กดค้างคลิกขวา + คลิก', { run: 1, hop: 1, use: 1, click: [0.1, 0.5] }],
];
if (process.env.TL) {                 // TL="ไอเทม,วินาทีต่อคลิก,วินาที" = พิมพ์ทุกเฟรม (วิ่ง + กระโดดค้าง + คลิกทุก n วิ)
  const [it, per, sec] = process.env.TL.split(',');
  scenario(it, { run: 1, hop: 1, click: [0, 0], period: Number(per), trace: 1 }, Number(sec || 4));
  process.exit(0);
}
let bad = 0;
for (const [label, opt] of SCEN) {
  const lines = [];
  for (const item of WEAPONS) {
    seed = 20261023;
    scenario(item, opt, 30, (it, uniq, probs) => {
      if (uniq.length) lines.push(`   ${(it || 'มือเปล่า').padEnd(24)} ${uniq.slice(0, 4).join(' / ')}  (${(probs[0].match(/@([\d.]+)/) || [0, '-'])[1]} วิ, ${probs.length} ครั้ง)`);
    });
  }
  console.log(`${lines.length ? '!!' : 'OK'}  ${label}` + (lines.length ? '' : ` — ${WEAPONS.length} อาวุธ ไม่ค้าง`));
  for (const l of lines) console.log(l);
  if (lines.length) bad++;
}
console.log(bad ? `\nเจอปัญหา ${bad} สถานการณ์` : '\nไม่เจอท่าค้าง / เสียงซ้ำ');
process.exit(bad ? 1 : 0);
