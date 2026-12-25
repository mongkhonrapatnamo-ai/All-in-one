// สุ่มกดปุ่ม/วิ่ง/โดนตี หลายหมื่นเฟรม เพื่อหา "state ที่เข้าไปแล้วออกไม่ได้" (ตัวค้าง)
// ใช้ตัวจำลองเดียวกับ sim.js แต่ป้อน input แบบสุ่มแทนสคริปต์ที่เขียนไว้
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
const ROOT = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/';
const ac = JSON.parse(strip(fs.readFileSync(ROOT + 'RP/animation_controllers/mb_player_body.ac.json', 'utf8')));
const states = ac.animation_controllers['controller.animation.mb_player_body'].states;

const V = {}; let LIFE = 0;
const CLAMP = (x, a, b) => Math.min(b, Math.max(a, x));
const toJS = e => e.replace(/\bq(?:uery)?\.life_time\b/g, 'LIFE')
                   // query.* ตัวอื่น (เช่น q.is_sleeping) -> ถังตัวแปรจำลองเดียวกัน
                   .replace(/\bq(?:uery)?\.([A-Za-z_]\w*)/g, '(V.q_$1||0)')
                   .replace(/\bv(?:ariable)?\.([A-Za-z_]\w*)/g, '(V.$1||0)')
                   .replace(/\bmath\.clamp\b/g, 'CLAMP');
const cache = new Map();
function ev(e) { let f = cache.get(e); if (!f) { f = new Function('V', 'LIFE', 'CLAMP', 'return (' + toJS(e) + ');'); cache.set(e, f); } return f(V, LIFE, CLAMP); }
function run(a) { for (const s of a) { const m = s.match(/^\s*v(?:ariable)?\.(\w+)\s*=\s*([\s\S]*);\s*$/); if (m) V[m[1]] = Number(ev(m[2])); } }

let held = 'katana', press = false, hurt = false;
let mv = { walk: false, run: false, sneak: false, air: false, swim: false };

function pre() {
  V.mb_hold_sword = (held === 'katana' || held === 'spear') ? 1 : 0;   // Dark Spear = คาตานะ (30 ก.ย. ดึก)
  V.mb_hold_spear = held === 'spear' ? 1 : 0;
  V.mb_hold_axe = 0; V.mb_hold_dagger = 0;
  V.mb_katana_like = V.mb_hold_sword ? 1 : 0;
  V.mb_global = held === 'axe' ? 1 : 0;
  V.mb_weapon = (V.mb_katana_like || V.mb_global) ? 1 : 0;
  for (const [flag, fromK, tK, prevK, outK] of [
    ['mb_weapon', 'mb_armed_from', 'mb_armed_t', 'mb_hold_prev', 'mb_armed'],
    ['mb_global', 'mb_gw_from', 'mb_gw_t', 'mb_global_prev', 'mb_gw']]) {
    if (V[flag] !== V[prevK]) { V[fromK] = V[outK]; V[tK] = LIFE; }
    V[prevK] = V[flag];
    V[outK] = V[fromK] + ((V[flag] ? 1 : 0) - V[fromK]) * CLAMP((LIFE - V[tK]) / 0.25, 0, 1);
  }
  V.mb_swing = press ? 1 : 0;
  if (V.mb_swing && !V.mb_swing_prev) V.mb_swing_t = LIFE;
  V.mb_swing_prev = V.mb_swing;
  V.mb_atk_cd = 0.6; V.mb_hurt_lock = 0.6;
  run(['v.mb_can_attack = (q.life_time - v.mb_hurt_t) >= v.mb_hurt_lock && (q.life_time - v.mb_combo_end_t) >= v.mb_atk_cd && (q.life_time - v.mb_swing_t) < 0.25;',
       'v.mb_atk_len_1 = v.mb_global ? 0.4 : 0.3;', 'v.mb_atk_len_2 = v.mb_global ? 0.5 : 0.3;',
       'v.mb_atk_len_3 = v.mb_global ? 0.4 : 0.3;', 'v.mb_atk_len_e = 0.4;',
       'v.mb_atk_len_1 = v.mb_katana_like ? 0.2 : v.mb_atk_len_1;', 'v.mb_atk_len_2 = v.mb_katana_like ? 0.8 : v.mb_atk_len_2;',
       'v.mb_atk_len_3 = v.mb_katana_like ? 0.6 : v.mb_atk_len_3;', 'v.mb_atk_len_e = v.mb_katana_like ? 1.0 : v.mb_atk_len_e;',
       'v.mb_atk_len_d = 0.3;', 'v.mb_atk_len_de = 0.2;', 'v.mb_react_lock = 1.0;', 'v.mb_react_lock_atk = 1.0;', 'v.mb_react_lock_e = 0.0;', 'v.mb_combo_cut = 0.5;', 'v.mb_move_intro = 0.0;']);
  V.mb_hurt = hurt ? 1 : 0;
  if (V.mb_hurt && !V.mb_hurt_prev) { V.mb_hurt_stage = (LIFE - V.mb_hurt_t) < 2 ? (V.mb_hurt_stage < 3 ? V.mb_hurt_stage + 1 : 1) : 1; V.mb_hurt_t = LIFE; }
  V.mb_hurt_prev = V.mb_hurt;
  if (V.mb_hold_sword && press) V.mb_last_attack = LIFE;
  V.mb_drawn = (V.mb_hold_sword && (LIFE - V.mb_last_attack) < 4.0) ? 1 : 0;
  if (V.mb_drawn !== V.mb_drawn_prev) { V.mb_blend_from = V.mb_blend; V.mb_switch_t = LIFE; }
  V.mb_drawn_prev = V.mb_drawn;
  V.mb_blend = V.mb_blend_from + ((V.mb_drawn ? 1 : 0) - V.mb_blend_from) * CLAMP((LIFE - V.mb_switch_t) / 0.5, 0, 1);
  V.mb_w_n = 1 - V.mb_armed; V.mb_w_g = V.mb_armed * V.mb_gw;
  V.mb_w_1 = V.mb_armed * (1 - V.mb_gw) * V.mb_blend;
  V.mb_w_2 = V.mb_armed * (1 - V.mb_gw) * (1 - V.mb_blend);
  V.mb_air = mv.air ? 1 : 0; V.mb_swim = mv.swim ? 1 : 0; V.mb_sneak = mv.sneak ? 1 : 0;
  V.mb_sneak_walk = (mv.sneak && mv.walk) ? 1 : 0;
  V.mb_run = (mv.run && !mv.sneak) ? 1 : 0;
  V.mb_walk = (mv.walk && !mv.run && !mv.sneak) ? 1 : 0;
}

let cur = 'stand';
function enter(s) { cur = s; if (states[s].on_entry) run(states[s].on_entry); }
function step() {
  const path = [cur];
  for (let hop = 0; hop < 20; hop++) {
    let moved = false;
    for (const t of (states[cur].transitions || [])) {
      const [tgt, cond] = Object.entries(t)[0];
      if (ev(cond)) { enter(tgt); path.push(tgt); moved = true; break; }
    }
    if (!moved) return path;
  }
  throw new Error('วนไม่จบใน 1 เฟรม: ' + path.join(' -> '));
}

// ---- fuzz ----
const DT = 1 / 20;
let seed = 12345;
const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;

const stuck = new Map();     // state -> เฟรมที่ค้างติดต่อกันมากสุด
let stayCur = null, stayFor = 0, worst = { n: 0 };
const NOANIM = new Set(Object.entries(states).filter(([, s]) => !s.animations).map(([n]) => n));

Object.assign(V, { mb_last_attack: -100, mb_blend: 0, mb_drawn_prev: 0, mb_blend_from: 0, mb_switch_t: -100,
  mb_armed: 0, mb_hold_prev: 0, mb_armed_from: 0, mb_armed_t: -100, mb_swing_prev: 0, mb_swing_t: -100,
  mb_combo_t: -100, mb_hurt_prev: 0, mb_hurt_t: -100, mb_hurt_stage: 1, mb_atk_next: 1,
  mb_combo_end_t: -100, mb_gw: 0, mb_gw_from: 0, mb_gw_t: -100, mb_global_prev: 0, mb_st: 0 });

const WEAPONS = ['katana', 'spear', 'axe', 'none'];
const TICKS = 200000;
for (let i = 1; i <= TICKS; i++) {
  LIFE = Number((LIFE + DT).toFixed(5));
  if (rnd() < 0.002) held = WEAPONS[Math.floor(rnd() * WEAPONS.length)];
  press = rnd() < 0.18;
  hurt = rnd() < 0.01;
  if (rnd() < 0.08) { mv.run = rnd() < 0.4; mv.walk = !mv.run && rnd() < 0.5; mv.sneak = rnd() < 0.15; mv.air = rnd() < 0.08; mv.swim = rnd() < 0.05; }
  pre();
  try { step(); } catch (e) { console.log('!! ' + e.message + '  ที่เฟรม ' + i); process.exit(1); }

  if (cur === stayCur) stayFor++; else { stayCur = cur; stayFor = 1; }
  if (stayFor > (stuck.get(cur) || 0)) stuck.set(cur, stayFor);
  if (NOANIM.has(cur) && stayFor > 1) { console.log('!! ค้างใน state ที่ไม่มีอนิเมชั่น: ' + cur + ' ' + stayFor + ' เฟรม'); process.exit(1); }
  if (stayFor > worst.n) worst = { n: stayFor, state: cur, t: LIFE };
}

const top = [...stuck.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8);
console.log('สุ่ม ' + TICKS.toLocaleString() + ' เฟรม (' + (TICKS * DT / 60).toFixed(0) + ' นาทีในเกม) สลับอาวุธ/วิ่ง/ย่อ/กระโดด/โดนตี แบบสุ่ม\n');
console.log('  state ที่อยู่นานสุด (เฟรมติดต่อกัน @20fps):');
for (const [s, n] of top) console.log('    ' + s.padEnd(18) + n + ' เฟรม  (' + (n * DT).toFixed(2) + ' วิ)');
console.log('\n  ไม่มี state ที่ไม่มีอนิเมชั่นค้างเกิน 1 เฟรม  ไม่มี transition วนไม่จบ');
