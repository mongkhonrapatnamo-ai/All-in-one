// Simulator for controller.animation.mb_player_body — checks the attack combo
// timing/priority rules and that animation weights always sum to 1.
const fs = require('fs');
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
const ROOT = 'D:/Project moon/Epic Fight/Epic Fight/';
const rd = f => JSON.parse(strip(fs.readFileSync(ROOT + f, 'utf8')));
const ac = rd('RP/animation_controllers/mb_player_body.ac.json');
const states = ac.animation_controllers['controller.animation.mb_player_body'].states;

const V = {};
let LIFE = 0;
const CLAMP = (x, a, b) => Math.min(b, Math.max(a, x));
function toJS(e) {
  return e.replace(/\bq(?:uery)?\.life_time\b/g, 'LIFE')
          .replace(/\bv(?:ariable)?\.([A-Za-z_]\w*)/g, '(V.$1||0)')
          .replace(/\bmath\.clamp\b/g, 'CLAMP');
}
const cache = new Map();
function ev(e) {
  let f = cache.get(e);
  if (!f) { f = new Function('V', 'LIFE', 'CLAMP', 'return (' + toJS(e) + ');'); cache.set(e, f); }
  return f(V, LIFE, CLAMP);
}
function run(stmts) {
  for (const s of stmts) {
    const m = s.match(/^\s*v(?:ariable)?\.(\w+)\s*=\s*([\s\S]*);\s*$/);
    if (!m) throw new Error('unparsed stmt: ' + s);
    V[m[1]] = Number(ev(m[2]));
  }
}

let held = 'katana';
let swingPress = false;
let hurtNow = false;
let moving = { walk: false, run: false, sneak: false, air: false, swim: false };
let useFlags = { block: false, bow: false, eat: false };

function pre() {
  V.mb_hold_sword = held === 'katana' ? 1 : 0;
  V.mb_global = held === 'axe' ? 1 : 0;
  V.mb_weapon = (V.mb_hold_sword || V.mb_global) ? 1 : 0;

  const fades = [
    ['mb_weapon', 'mb_armed_from', 'mb_armed_t', 'mb_hold_prev', 'mb_armed'],
    ['mb_global', 'mb_gw_from', 'mb_gw_t', 'mb_global_prev', 'mb_gw'],
  ];
  for (const [flag, fromK, tK, prevK, outK] of fades) {
    if (V[flag] !== V[prevK]) { V[fromK] = V[outK]; V[tK] = LIFE; }
    V[prevK] = V[flag];
    V[outK] = V[fromK] + ((V[flag] ? 1 : 0) - V[fromK]) * CLAMP((LIFE - V[tK]) / 0.25, 0, 1);
  }

  V.mb_swing = swingPress ? 1 : 0;
  if (V.mb_swing && !V.mb_swing_prev) V.mb_swing_t = LIFE;
  V.mb_swing_prev = V.mb_swing;

  V.mb_hurt_lock = 0.6;
  V.mb_atk_cd = 0.6;
  run(['v.mb_can_attack = (q.life_time - v.mb_hurt_t) >= v.mb_hurt_lock && (q.life_time - v.mb_combo_end_t) >= v.mb_atk_cd && (q.life_time - v.mb_swing_t) < 0.25;']);
  run([
    'v.mb_atk_len_1 = v.mb_global ? 0.4 : 0.3;',
    'v.mb_atk_len_2 = v.mb_global ? 0.5 : 0.3;',
    'v.mb_atk_len_3 = v.mb_global ? 0.4 : 0.3;',
    'v.mb_atk_len_e = 0.4;',
    'v.mb_atk_len_1 = v.mb_hold_sword ? 0.2 : v.mb_atk_len_1;',
    'v.mb_atk_len_2 = v.mb_hold_sword ? 0.8 : v.mb_atk_len_2;',
    'v.mb_atk_len_3 = v.mb_hold_sword ? 0.6 : v.mb_atk_len_3;',
    'v.mb_atk_len_e = v.mb_hold_sword ? 1.0 : v.mb_atk_len_e;',
    'v.mb_atk_len_d = 0.3;',
    'v.mb_atk_len_de = 0.2;',
    'v.mb_react_lock = 1.0;',
    'v.mb_move_intro = 0.0;',
  ]);

  V.mb_hurt = hurtNow ? 1 : 0;
  if (V.mb_hurt && !V.mb_hurt_prev) {
    V.mb_hurt_stage = (LIFE - V.mb_hurt_t) < 2 ? (V.mb_hurt_stage < 3 ? V.mb_hurt_stage + 1 : 1) : 1;
    V.mb_hurt_t = LIFE;
  }
  V.mb_hurt_prev = V.mb_hurt;

  if (V.mb_hold_sword && swingPress) V.mb_last_attack = LIFE;
  V.mb_drawn = (V.mb_hold_sword && (LIFE - V.mb_last_attack) < 4.0) ? 1 : 0;
  if (V.mb_drawn !== V.mb_drawn_prev) { V.mb_blend_from = V.mb_blend; V.mb_switch_t = LIFE; }
  V.mb_drawn_prev = V.mb_drawn;
  V.mb_blend = V.mb_blend_from + ((V.mb_drawn ? 1 : 0) - V.mb_blend_from) * CLAMP((LIFE - V.mb_switch_t) / 0.5, 0, 1);

  V.mb_w_n = 1 - V.mb_armed;
  V.mb_w_g = V.mb_armed * V.mb_gw;
  V.mb_w_1 = V.mb_armed * (1 - V.mb_gw) * V.mb_blend;
  V.mb_w_2 = V.mb_armed * (1 - V.mb_gw) * (1 - V.mb_blend);

  V.mb_air = moving.air ? 1 : 0;
  V.mb_swim = moving.swim ? 1 : 0;
  V.mb_sneak = moving.sneak ? 1 : 0;
  V.mb_sneak_walk = (moving.sneak && moving.walk) ? 1 : 0;
  // mutually exclusive, same as player.entity.json (sprinting vs not)
  V.mb_run = (moving.run && !moving.sneak) ? 1 : 0;
  V.mb_walk = (moving.walk && !moving.run && !moving.sneak) ? 1 : 0;
  V.mb_block = useFlags.block ? 1 : 0; V.mb_bow_draw = useFlags.bow ? 1 : 0; V.mb_eat = useFlags.eat ? 1 : 0;
}

const INIT = {
  mb_last_attack: -100, mb_blend: 0, mb_drawn_prev: 0, mb_blend_from: 0, mb_switch_t: -100,
  mb_armed: 0, mb_hold_prev: 0, mb_armed_from: 0, mb_armed_t: -100, mb_swing_prev: 0, mb_swing_t: -100,
  mb_combo_t: -100, mb_hurt_prev: 0, mb_hurt_t: -100, mb_hurt_stage: 1, mb_atk_next: 1,
  mb_combo_end_t: -100, mb_gw: 0, mb_gw_from: 0, mb_gw_t: -100, mb_global_prev: 0, mb_st: 0,
};

let cur = 'stand';
function enter(s) { cur = s; const st = states[s]; if (st.on_entry) run(st.on_entry); }
function step() {
  for (let hop = 0; hop < 12; hop++) {
    const st = states[cur];
    let moved = false;
    for (const t of (st.transitions || [])) {
      const [tgt, cond] = Object.entries(t)[0];
      if (ev(cond)) { enter(tgt); moved = true; break; }
    }
    if (!moved) return;
  }
  throw new Error('transition loop at ' + cur);
}
function weightSum() {
  const st = states[cur];
  if (!st.animations) return null;
  let s = 0;
  // mb.item_gatk เป็นเลเยอร์ซ้อนที่ขยับเฉพาะ bone rightItem ไม่ใช่ชุดท่าหลัก
  // จึงไม่นับรวมในผลรวมน้ำหนัก (ไม่มีคลิปอื่นแตะ rightItem เลย)
  for (const a of st.animations) { const [k, w] = Object.entries(a)[0]; if (k === "mb.item_gatk") continue; s += Number(ev(w)); }
  return s;
}

const DT = 1 / 20;
const problems = [];
function tick(press, opt) {
  opt = opt || {};
  LIFE = Number((LIFE + DT).toFixed(5));
  swingPress = press;
  hurtNow = !!opt.hurt;
  if (opt.move) Object.assign(moving, opt.move);
  if (opt.use) Object.assign(useFlags, opt.use);
  pre();
  step();
  const ws = weightSum();
  if (ws !== null && Math.abs(ws - 1) > 1e-6) {
    problems.push('t=' + LIFE.toFixed(2) + ' state=' + cur + ' weightSum=' + ws.toFixed(3));
  }
  return cur;
}

function reset(weapon) {
  LIFE = 0; cur = 'stand';
  for (const k of Object.keys(V)) delete V[k];
  Object.assign(V, INIT);
  moving = { walk: false, run: false, sneak: false, air: false, swim: false };
  useFlags = { block: false, bow: false, eat: false };
  held = weapon;
  for (let i = 0; i < 10; i++) tick(false); // settle the weapon in hand
}

function seq(events, until) {
  const marks = new Map(events.map(o => [Math.round(o.t / DT), o]));
  const total = Math.round(until / DT);
  let last = cur;
  for (let i = 1; i <= total; i++) {
    const m = marks.get(i) || {};
    const s = tick(!!m.press, { move: m.move, hurt: m.hurt, use: m.use });
    const tag = (m.press ? '   <-- PRESS' : '') + (m.hurt ? '   <-- HURT' : '') + (m.move ? '   <-- MOVE' : '') + (m.use ? '   <-- USE ' + JSON.stringify(m.use) : '');
    if (s !== last) { console.log('  t=' + (LIFE).toFixed(2).padStart(5) + '  ' + s + tag); last = s; }
    else if (tag) console.log('  t=' + (LIFE).toFixed(2).padStart(5) + '  (' + s + ')' + tag);
  }
}

function scenario(name, weapon, events, until) {
  console.log('\n=== ' + name + ' ===');
  reset(weapon);
  const base = LIFE;
  seq(events.map(e => ({ ...e, t: Number((e.t + base).toFixed(5)) })), base + until);
}


scenario('H  eat standing: use 0.1..2.0 then stop', 'none',
  [{ t: 0.1, use: { eat: true } }, { t: 2.0, use: { eat: false } }], 3.5);
scenario('I  eat then walk mid-way (must leave to walk, not flip-flop)', 'none',
  [{ t: 0.1, use: { eat: true } }, { t: 0.6, move: { walk: true } }, { t: 1.4, move: { walk: false } }, { t: 2.2, use: { eat: false } }], 3.5);
scenario('J  shield barehand: block 0.1..1.5, re-block at 1.6', 'none',
  [{ t: 0.1, use: { block: true } }, { t: 1.5, use: { block: false } }, { t: 1.6, use: { block: true } }, { t: 2.5, use: { block: false } }], 4.0);
scenario('K  shield with katana drawn (press first to draw)', 'katana',
  [{ t: 0.05, press: true }, { t: 2.5, use: { block: true } }, { t: 3.5, use: { block: false } }], 5.0);
scenario('L  bow draw with axe-class weapon, hurt mid-draw', 'axe',
  [{ t: 0.1, use: { bow: true } }, { t: 0.8, hurt: true }, { t: 0.85, hurt: false }, { t: 2.0, use: { bow: false } }], 3.5);
scenario('M  regression: katana 3-hit combo', 'katana',
  [{ t: 0.05, press: true }, { t: 0.5, press: true }, { t: 1.8, press: true }], 5.0);

console.log(String.fromCharCode(10)+'--- animation weight-sum violations ---');
console.log(problems.length ? problems.slice(0, 20).join(String.fromCharCode(10)) : 'none: every frame sums to 1.0');
