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
const ROOT = 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/';
const rd = f => JSON.parse(strip(fs.readFileSync(ROOT + f, 'utf8')));
const ac = rd('RP/animation_controllers/mb_player_body.ac.json');
const states = ac.animation_controllers['controller.animation.mb_player_body'].states;

const V = {};
let LIFE = 0;
const CLAMP = (x, a, b) => Math.min(b, Math.max(a, x));
function toJS(e) {
  return e.replace(/\bq(?:uery)?\.life_time\b/g, 'LIFE')
          // query.* ตัวอื่นที่ตัวคุมท่าใช้ตรง ๆ -> โยนเข้าถังตัวแปรจำลองเดียวกัน
          .replace(/\bq(?:uery)?\.([A-Za-z_]\w*)/g, '(V.q_$1||0)')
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
let useFlags = { block: false, bow: false, eat: false, trident: false, sleep: false, xbow: false, horse: false, mine: false, skill: 0 };

function pre() {
  // Dark Spear (30 ก.ย. ดึก) = คาตานะทุกอย่าง ต่างแค่โมเดล -> นับเป็น mb_hold_sword
  // (4 ต.ค.) Yume Shirokane: คาตานะ Yume = คาตานะต่างแค่โมเดล / เคียว = ชุดท่าของตัวเองแบบหอก — นับเป็น mb_hold_sword ทั้งคู่
  // (8 ต.ค.) อาวุธชุดใหม่ (tools/build_weapons5.py): Reigirisu / ดาบ Gothic / โล่ / หอก Lance = ตระกูลคาตานะ ถืออาวุธตลอด / กีตาร์ = ขวาน
  V.mb_hold_reigirisu = held === 'reigirisu' ? 1 : 0;
  V.mb_hold_gothic = held === 'gothic' ? 1 : 0;
  V.mb_hold_shield = held === 'shield' ? 1 : 0;
  V.mb_hold_lance = held === 'lance' ? 1 : 0;
  V.mb_hold_guitar = held === 'guitar' ? 1 : 0;
  V.mb_hold_sword = (held === 'katana' || held === 'mbspear' || held === 'ykatana' || held === 'scythe' || V.mb_hold_reigirisu || V.mb_hold_gothic || V.mb_hold_shield || V.mb_hold_lance) ? 1 : 0;
  V.mb_hold_axe = (held === 'mbaxe' || held === 'guitar') ? 1 : 0;        // ขวาน Epic Fight (ชุด A)
  V.mb_hold_dagger = held === 'mbdagger' ? 1 : 0;  // มีดคู่ (ชุด D)
  V.mb_hold_spear = held === 'mbspear' ? 1 : 0;    // ใช้แค่เลือกโมเดลที่วาด
  V.mb_hold_ykatana = held === 'ykatana' ? 1 : 0;  // (5 ต.ค.) ชุดท่าของตัวเอง (ช่อง _yk) + ถืออาวุธตลอดแบบหอก
  V.mb_hold_scythe = held === 'scythe' ? 1 : 0;    // ชุดท่าเคียว (ช่อง _sc) + ถืออาวุธตลอดแบบหอก
  V.mb_global = held === 'axe' ? 1 : 0;            // อาวุธ vanilla (ชุด Global)
  V.mb_weapon = (V.mb_hold_sword || V.mb_hold_axe || V.mb_hold_dagger || V.mb_global) ? 1 : 0;

  const fades = [
    ['mb_weapon', 'mb_armed_from', 'mb_armed_t', 'mb_hold_prev', 'mb_armed'],
    ['mb_global', 'mb_gw_from', 'mb_gw_t', 'mb_global_prev', 'mb_gw'],
    ['mb_hold_axe', 'mb_ax_from', 'mb_ax_t', 'mb_axe_prev', 'mb_ax'],
    ['mb_hold_dagger', 'mb_dg_from', 'mb_dg_t', 'mb_dagger_prev', 'mb_dg'],
  ];
  for (const [flag, fromK, tK, prevK, outK] of fades) {
    if (V[flag] !== V[prevK]) { V[fromK] = V[outK]; V[tK] = LIFE; }
    V[prevK] = V[flag];
    V[outK] = V[fromK] + ((V[flag] ? 1 : 0) - V[fromK]) * CLAMP((LIFE - V[tK]) / 0.25, 0, 1);
  }

  V.mb_swing = swingPress ? 1 : 0;
  if (V.mb_swing && !V.mb_swing_prev) V.mb_swing_t = LIFE;
  V.mb_swing_prev = V.mb_swing;

  V.mb_hurt_lock = 0.5;   // ตรงกับ player.entity.json (สตั้น 0.5 วิ)
  V.mb_atk_cd = 0.0;   // ตรงกับ player.entity.json (ตีต่อได้ทันทีที่คลิปท่าตีจบ)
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
    'v.mb_atk_len_1 = v.mb_hold_axe ? 0.8 : v.mb_atk_len_1;',
    'v.mb_atk_len_2 = v.mb_hold_axe ? 0.3 : v.mb_atk_len_2;',
    'v.mb_atk_len_3 = v.mb_hold_axe ? 0.9 : v.mb_atk_len_3;',
    'v.mb_atk_len_e = v.mb_hold_axe ? 0.4 : v.mb_atk_len_e;',
    'v.mb_atk_len_1 = v.mb_hold_dagger ? 0.4 : v.mb_atk_len_1;',
    'v.mb_atk_len_2 = v.mb_hold_dagger ? 0.3 : v.mb_atk_len_2;',
    'v.mb_atk_len_3 = v.mb_hold_dagger ? 0.3 : v.mb_atk_len_3;',
    'v.mb_atk_len_e = v.mb_hold_dagger ? 0.37 : v.mb_atk_len_e;',
    'v.mb_atk_len_4 = 0.6;',
    'v.mb_atk_len_d = 0.3;',
    'v.mb_atk_len_de = 0.2;',
    'v.mb_react_lock = 1.0;',
    'v.mb_react_lock_atk = 1.0;',
    'v.mb_react_lock_e = 0.0;',
    'v.mb_combo_cut = 0.5;',
    'v.mb_move_intro = 0.0;',
  ]);

  V.mb_hurt = hurtNow ? 1 : 0;
  if (V.mb_hurt && !V.mb_hurt_prev) {
    V.mb_hurt_stage = (LIFE - V.mb_hurt_t) < 2 ? (V.mb_hurt_stage < 3 ? V.mb_hurt_stage + 1 : 1) : 1;
    V.mb_hurt_t = LIFE;
  }
  V.mb_hurt_prev = V.mb_hurt;

  if (V.mb_hold_sword && swingPress) V.mb_last_attack = LIFE;
  // หอก (1 ต.ค. ค่ำ): ไม่มีชุด 2 -> ถืออาวุธตลอด + น้ำหนักชุดชักเต็มทันที (ตรงกับ player.entity.json)
  V.mb_drawn = (V.mb_hold_sword && (V.mb_hold_spear || V.mb_hold_scythe || V.mb_hold_ykatana || V.mb_hold_reigirisu || V.mb_hold_gothic || V.mb_hold_shield || V.mb_hold_lance || (LIFE - V.mb_last_attack) < 4.0)) ? 1 : 0;
  if (V.mb_drawn !== V.mb_drawn_prev) { V.mb_blend_from = V.mb_blend; V.mb_switch_t = LIFE; }
  V.mb_drawn_prev = V.mb_drawn;
  V.mb_blend = (V.mb_hold_spear || V.mb_hold_scythe || V.mb_hold_ykatana || V.mb_hold_reigirisu || V.mb_hold_gothic || V.mb_hold_shield || V.mb_hold_lance) ? 1 : (V.mb_blend_from + ((V.mb_drawn ? 1 : 0) - V.mb_blend_from) * CLAMP((LIFE - V.mb_switch_t) / 0.5, 0, 1));

  V.mb_w_n = 1 - V.mb_armed;
  V.mb_w_g = V.mb_armed * V.mb_gw;
  V.mb_w_a = V.mb_armed * (1 - V.mb_gw) * V.mb_ax;
  V.mb_w_d = V.mb_armed * (1 - V.mb_gw) * (1 - V.mb_ax) * V.mb_dg;
  V.mb_w_1 = V.mb_armed * (1 - V.mb_gw) * (1 - V.mb_ax) * (1 - V.mb_dg) * V.mb_blend;
  V.mb_w_2 = V.mb_armed * (1 - V.mb_gw) * (1 - V.mb_ax) * (1 - V.mb_dg) * (1 - V.mb_blend);

  V.mb_air = moving.air ? 1 : 0;
  V.mb_swim = moving.swim ? 1 : 0;
  V.mb_sneak = moving.sneak ? 1 : 0;
  V.mb_sneak_walk = (moving.sneak && moving.walk) ? 1 : 0;
  // mutually exclusive, same as player.entity.json (sprinting vs not)
  V.mb_run = (moving.run && !moving.sneak) ? 1 : 0;
  V.mb_walk = (moving.walk && !moving.run && !moving.sneak) ? 1 : 0;
  V.mb_block = useFlags.block ? 1 : 0; V.mb_bow_draw = useFlags.bow ? 1 : 0; V.mb_eat = useFlags.eat ? 1 : 0;
  // ปาสามง่าม / นอน (q.is_sleeping ถูกแปลงเป็น V.q_is_sleeping ใน toJS)
  V.mb_trident_draw = useFlags.trident ? 1 : 0;
  V.q_is_sleeping = useFlags.sleep ? 1 : 0;
  V.mb_xbow_hold = useFlags.xbow ? 1 : 0;
  V.mb_ride_horse = useFlags.horse ? 1 : 0;
  V.mb_mine = useFlags.mine ? 1 : 0;
  // เลขท่าสกิล (ฝั่งจริงอ่านจาก entity property mb:skill)
  V.mb_skill = useFlags.skill || 0;
}

const INIT = {
  mb_last_attack: -100, mb_blend: 0, mb_drawn_prev: 0, mb_blend_from: 0, mb_switch_t: -100,
  mb_armed: 0, mb_hold_prev: 0, mb_armed_from: 0, mb_armed_t: -100, mb_swing_prev: 0, mb_swing_t: -100,
  mb_combo_t: -100, mb_hurt_prev: 0, mb_hurt_t: -100, mb_hurt_stage: 1, mb_atk_next: 1,
  mb_combo_end_t: -100, mb_gw: 0, mb_gw_from: 0, mb_gw_t: -100, mb_global_prev: 0, mb_st: 0,
  mb_ax: 0, mb_ax_from: 0, mb_ax_t: -100, mb_axe_prev: 0, mb_dg: 0, mb_dg_from: 0, mb_dg_t: -100, mb_dagger_prev: 0, mb_skill: 0,
};

let cur = 'stand';
function enter(s) { const prev = states[cur]; if (prev && prev.on_exit) run(prev.on_exit); cur = s; const st = states[s]; if (st.on_entry) run(st.on_entry); }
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
const SHEATH_STATES = new Set(['stand', 'stand_draw', 'stand_sheathe', 'swim', 'swim_draw', 'swim_sheathe', 'attack_draw', 'attack_draw_end']);
function tick(press, opt) {
  opt = opt || {};
  LIFE = Number((LIFE + DT).toFixed(5));
  swingPress = press;
  hurtNow = !!opt.hurt;
  if (opt.move) Object.assign(moving, opt.move);
  if (opt.use) Object.assign(useFlags, opt.use);
  if (opt.weapon) held = opt.weapon;
  pre();
  step();
  const ws = weightSum();
  if (ws !== null && Math.abs(ws - 1) > 1e-6) {
    problems.push('t=' + LIFE.toFixed(2) + ' state=' + cur + ' weightSum=' + ws.toFixed(3));
  }
  // หอกต้องไม่เข้า state ของชุด 2 / ท่าชัก-เก็บ / ตีชัก เลย
  if (held === 'mbspear' && SHEATH_STATES.has(cur)) problems.push('t=' + LIFE.toFixed(2) + ' SPEAR in sheathed/draw state ' + cur);
  if (held === 'scythe' && SHEATH_STATES.has(cur)) problems.push('t=' + LIFE.toFixed(2) + ' SCYTHE in sheathed/draw state ' + cur);
  if (held === 'ykatana' && SHEATH_STATES.has(cur)) problems.push('t=' + LIFE.toFixed(2) + ' YKATANA in sheathed/draw state ' + cur);
  if (['reigirisu', 'gothic', 'shield', 'lance'].includes(held) && SHEATH_STATES.has(cur)) problems.push('t=' + LIFE.toFixed(2) + ' ' + held.toUpperCase() + ' in sheathed/draw state ' + cur);
  return cur;
}

function reset(weapon) {
  LIFE = 0; cur = 'stand';
  for (const k of Object.keys(V)) delete V[k];
  Object.assign(V, INIT);
  moving = { walk: false, run: false, sneak: false, air: false, swim: false };
  useFlags = { block: false, bow: false, eat: false, trident: false, sleep: false, xbow: false, horse: false, mine: false, skill: 0 };
  held = weapon;
  for (let i = 0; i < 10; i++) tick(false); // settle the weapon in hand
}

function seq(events, until) {
  const marks = new Map(events.map(o => [Math.round(o.t / DT), o]));
  const total = Math.round(until / DT);
  let last = cur;
  for (let i = 1; i <= total; i++) {
    const m = marks.get(i) || {};
    const s = tick(!!m.press, { move: m.move, hurt: m.hurt, use: m.use, weapon: m.weapon });
    const tag = (m.press ? '   <-- PRESS' : '') + (m.hurt ? '   <-- HURT' : '') + (m.move ? '   <-- MOVE' : '') + (m.use ? '   <-- USE ' + JSON.stringify(m.use) : '') + (m.weapon ? '   <-- WEAPON ' + m.weapon : '');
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


// กิน/กางโล่ ย้ายไปเป็นเลเยอร์แขน (controller.animation.mb_arm_layer) แล้ว
// -> สามฉากนี้ต้อง "ไม่มี" การเปลี่ยน state ของทั้งตัวเลย นอกจากท่าเดิน
scenario('H  eat must NOT change body state anymore', 'none',
  [{ t: 0.1, use: { eat: true } }, { t: 2.0, use: { eat: false } }], 3.5);
scenario('I  eat while walking (ตัวต้องเดินตามปกติ)', 'none',
  [{ t: 0.1, use: { eat: true } }, { t: 0.6, move: { walk: true } }, { t: 1.4, move: { walk: false } }, { t: 2.2, use: { eat: false } }], 3.5);
scenario('J  block must NOT change body state anymore', 'none',
  [{ t: 0.1, use: { block: true } }, { t: 1.5, use: { block: false } }, { t: 1.6, use: { block: true } }, { t: 2.5, use: { block: false } }], 4.0);
scenario('L  bow draw with axe-class weapon, hurt mid-draw', 'axe',
  [{ t: 0.1, use: { bow: true } }, { t: 0.8, hurt: true }, { t: 0.85, hurt: false }, { t: 2.0, use: { bow: false } }], 3.5);
scenario('M  regression: katana 3-hit combo', 'katana',
  [{ t: 0.05, press: true }, { t: 0.5, press: true }, { t: 1.8, press: true }], 5.0);

// สลับอาวุธกลางทาง (น้ำหนักต้องรวม 1 ตลอดช่วงเฟด)
scenario('N  katana -> axe -> katana while idle (weights during fade)', 'katana',
  [{ t: 0.3, weapon: 'axe' }, { t: 1.2, weapon: 'katana' }, { t: 1.5, press: true }], 3.5);

// ขวาน/มีดคู่ Epic Fight (ชุด A/D): คอมโบ 3 ไม้ + สลับ ขวาน -> มีดคู่ -> คาตานะ ตรง ๆ
// (18 ก.ย.) ความยาวขวานของผู้ใช้ 0.8/0.3/0.9 -> กดไม้ 3 ตอน 1.0 (อยู่ในท่าเก็บท่าไม้ 2)
scenario('N3 mb:axe 3-hit combo', 'mbaxe',
  [{ t: 0.05, press: true }, { t: 0.5, press: true }, { t: 1.0, press: true }], 5.0);
scenario('N3b mb:dagger 4-hit combo then 5th press restarts at 1', 'mbdagger',
  [{ t: 0.05, press: true }, { t: 0.5, press: true }, { t: 0.9, press: true }, { t: 1.4, press: true }, { t: 2.3, press: true }], 4.5);
scenario('N4 mb:axe -> mb:dagger -> katana while walking', 'mbaxe',
  [{ t: 0.2, move: { walk: true } }, { t: 0.5, weapon: 'mbdagger' }, { t: 1.2, weapon: 'katana' }, { t: 2.0, move: { walk: false } }], 3.0);
// สกิล: ฝั่ง BP ตั้ง mb:skill = N ตอนเริ่ม / 0 ตอนจบ -> เข้า state skill จากทุกที่ (รวมกลางท่าตี) แล้วกลับท่ายืน
scenario('N5 axe skill 2 during combo, then dagger skill 6 while walking', 'mbaxe',
  [{ t: 0.05, press: true }, { t: 0.3, use: { skill: 2 } }, { t: 1.5, use: { skill: 0 } },
   { t: 2.0, weapon: 'mbdagger' }, { t: 2.5, move: { walk: true } }, { t: 2.8, use: { skill: 6 } }, { t: 4.0, use: { skill: 0 } }], 5.0);

// Dark Spear (30 ก.ย. ดึก) = คาตานะ: ชักดาบ/คอมโบ/ความยาวต้องเหมือน M / สกิล 10-12 = คลิปคาตานะ 2.1/1.6/2.7 / สลับอาวุธกลางทาง
scenario('N6 mb:dark_spear 3-hit combo (ไม่มีตีชัก: ไม้ 1 = attack_1 ยาวตามคลิปหอก)', 'mbspear',
  [{ t: 0.05, press: true }, { t: 0.5, press: true }, { t: 1.8, press: true }], 5.0);
scenario('N7 spear skill 11 mid-combo, then skill 10 / 12 while walking', 'mbspear',
  [{ t: 0.05, press: true }, { t: 0.3, use: { skill: 11 } }, { t: 1.9, use: { skill: 0 } },
   { t: 3.6, move: { walk: true } }, { t: 3.8, use: { skill: 10 } }, { t: 5.9, use: { skill: 0 } },
   { t: 6.2, use: { skill: 12 } }, { t: 8.9, use: { skill: 0 } }, { t: 9.2, move: { walk: false } }], 10.0);
scenario('N9 unarmed -> equip spear standing / swimming (ต้องไป *_drawn ตรง ๆ ไม่ผ่านท่าชัก)', 'none',
  [{ t: 0.2, weapon: 'mbspear' }, { t: 1.0, press: true }, { t: 2.0, move: { swim: true } }, { t: 2.2, weapon: 'none' },
   { t: 2.6, weapon: 'mbspear' }, { t: 3.4, move: { swim: false } }, { t: 3.6, weapon: 'katana' }, { t: 4.0, weapon: 'mbspear' }], 6.0);
scenario('N8 spear -> axe -> spear -> katana while walking (weights during fade)', 'mbspear',
  [{ t: 0.2, move: { walk: true } }, { t: 0.5, weapon: 'mbaxe' }, { t: 0.62, weapon: 'mbspear' }, { t: 1.2, weapon: 'katana' },
   { t: 1.3, weapon: 'mbspear' }, { t: 2.0, move: { walk: false } }], 3.0);

// (4 ต.ค.) Yume Shirokane — เคียวต้องเหมือน N6/N9 ของหอก (ถืออาวุธตลอด)
// (5 ต.ค.) คาตานะ Yume ไม่มีชุด 2 แล้ว (ถืออาวุธตลอดแบบหอก) — Y1 = ลำดับ state แบบ N6 แต่เวลาท่าตีเท่าคาตานะ (ไม้ 1 0.2 / 2 0.8 / 3 0.6)
scenario('Y1 mb:yume_katana 3-hit combo (ไม่มีตีชัก/ท่าชัก — แบบ N6)', 'ykatana',
  [{ t: 0.05, press: true }, { t: 0.5, press: true }, { t: 1.8, press: true }], 5.0);
scenario('Y2 yume katana skill 13 / 14 / 15', 'ykatana',
  [{ t: 0.1, use: { skill: 13 } }, { t: 2.3, use: { skill: 0 } }, { t: 2.6, use: { skill: 14 } }, { t: 5.7, use: { skill: 0 } },
   { t: 6.0, move: { walk: true } }, { t: 6.2, use: { skill: 15 } }, { t: 11.8, use: { skill: 0 } }, { t: 12.0, move: { walk: false } }], 13.0);
scenario('Y3 mb:yume_shirokane 3-hit combo (= N6)', 'scythe',
  [{ t: 0.05, press: true }, { t: 0.5, press: true }, { t: 1.8, press: true }], 5.0);
scenario('Y4 unarmed -> scythe standing / swimming (*_drawn ตรง ๆ) -> spear -> katana -> scythe', 'none',
  [{ t: 0.2, weapon: 'scythe' }, { t: 1.0, press: true }, { t: 2.0, move: { swim: true } }, { t: 2.2, weapon: 'none' },
   { t: 2.6, weapon: 'scythe' }, { t: 3.4, move: { swim: false } }, { t: 3.6, weapon: 'mbspear' }, { t: 3.9, weapon: 'katana' },
   { t: 4.2, weapon: 'scythe' }, { t: 4.5, move: { walk: true } }, { t: 5.5, move: { walk: false } }], 6.5);
// (5 ต.ค.) คาตานะ Yume ถืออาวุธตลอด: ยืน/ว่าย -> *_drawn ตรง ๆ / สลับกับคาตานะเดิม (มีชุด 2) กลางทาง
scenario('Y5 unarmed -> yume katana standing / swimming -> katana -> yume katana while walking', 'none',
  [{ t: 0.2, weapon: 'ykatana' }, { t: 1.0, press: true }, { t: 2.0, move: { swim: true } }, { t: 2.2, weapon: 'none' },
   { t: 2.6, weapon: 'ykatana' }, { t: 3.4, move: { swim: false } }, { t: 3.6, weapon: 'katana' }, { t: 4.0, weapon: 'ykatana' },
   { t: 4.5, move: { walk: true } }, { t: 5.5, move: { walk: false } }], 6.5);

// (8 ต.ค.) อาวุธชุดใหม่ — ตระกูลคาตานะต้องเหมือน Y3 (ถืออาวุธตลอด ไม่มีตีชัก) / กีตาร์ต้องเหมือนขวาน / สกิล 19-27
scenario('W1 mb:reigirisu 3-hit combo (= Y3)', 'reigirisu', [{ t: 0.05, press: true }, { t: 0.5, press: true }, { t: 1.8, press: true }], 5.0);
scenario('W2 mb:gothic_sword 3-hit combo (= Y1)', 'gothic', [{ t: 0.05, press: true }, { t: 0.5, press: true }, { t: 1.8, press: true }], 5.0);
scenario('W3 mb:aegis_shield 3-hit combo', 'shield', [{ t: 0.05, press: true }, { t: 0.5, press: true }, { t: 1.8, press: true }], 5.0);
scenario('W4 mb:lance 3-hit combo (= N6)', 'lance', [{ t: 0.05, press: true }, { t: 0.5, press: true }, { t: 1.8, press: true }], 5.0);
scenario('W5 mb:guitasyckle 3-hit combo (= ขวาน)', 'guitar', [{ t: 0.05, press: true }, { t: 0.9, press: true }, { t: 1.3, press: true }], 4.0);
scenario('W6 skills guitar 19-21 / gothic 22-24 / shield 25-27', 'guitar',
  [{ t: 0.1, use: { skill: 19 } }, { t: 2.2, use: { skill: 0 } }, { t: 2.4, use: { skill: 21 } }, { t: 5.0, use: { skill: 0 } },
   { t: 5.2, weapon: 'gothic' }, { t: 5.5, use: { skill: 23 } }, { t: 8.6, use: { skill: 0 } },
   { t: 8.8, weapon: 'shield' }, { t: 9.1, use: { skill: 27 } }, { t: 14.8, use: { skill: 0 } }], 15.5);
scenario('W7 unarmed -> each new weapon standing / swimming / walking', 'none',
  [{ t: 0.2, weapon: 'reigirisu' }, { t: 0.8, move: { swim: true } }, { t: 1.4, weapon: 'gothic' }, { t: 2.0, move: { swim: false } },
   { t: 2.2, weapon: 'shield' }, { t: 2.6, move: { walk: true } }, { t: 3.4, weapon: 'lance' }, { t: 4.0, weapon: 'katana' },
   { t: 4.4, weapon: 'guitar' }, { t: 5.0, move: { walk: false } }, { t: 5.4, weapon: 'reigirisu' }], 6.5);

// ตีตอนวิ่ง (18 ก.ย.): ท่าตีเล่นครึ่งคลิปแล้วท่าวิ่งมาตัด ไม่เข้าท่าเก็บท่า, กดต่อระหว่างวิ่ง = ไม้ถัดไป
scenario('Q  katana attack while sprinting (strike plays fully, end pose skipped, combo chains)', 'katana',
  [{ t: 0.1, move: { run: true } }, { t: 0.6, press: true }, { t: 1.3, press: true }, { t: 2.4, press: true }, { t: 3.6, move: { run: false } }], 4.5);
// กดตีต่อกลางไม้ (18 ก.ย.): ไม้ 2 ยาว 0.8 กดที่ 0.5 หลังเริ่ม -> เข้าไม้ 3 ทันที (>= 50%) / กดที่ 0.2 -> ยังไม่เข้า (< 50%) รอถึง 0.4
scenario('Q3 katana combo-cut: press mid-strike', 'katana',
  [{ t: 0.05, press: true }, { t: 0.5, press: true }, { t: 0.7, press: true }, { t: 1.6, press: true }], 4.0);
scenario('Q2 katana attack standing still (full clip + end pose as before)', 'katana',
  [{ t: 0.6, press: true }], 3.0);

// สามง่าม: ง้างค้าง -> ปล่อยปา -> ท่าจบต้องเล่นครบ 0.5 วิก่อนกลับท่ายืน
scenario('O  trident: hold then throw', 'axe',
  [{ t: 0.1, use: { trident: true } }, { t: 1.2, use: { trident: false } }], 2.5);

// นอน: เข้าจากท่ายืน ออกเมื่อลุกจากเตียง
scenario('P  sleep: enter/leave bed', 'none',
  [{ t: 0.2, use: { sleep: true } }, { t: 2.0, use: { sleep: false } }], 3.0);

// หน้าไม้: ง้างเสร็จถือค้าง -> ยิง -> ท่าจบ 0.3 วิ
scenario('R  crossbow: charged hold then shoot', 'axe',
  [{ t: 0.1, use: { xbow: true } }, { t: 1.2, use: { xbow: false } }], 2.2);

// ขุดต่อเนื่อง -> วนลูป Global-Attack-1 จนเลิกขุด
scenario('S  mining loop', 'axe',
  [{ t: 0.1, use: { mine: true } }, { t: 2.0, use: { mine: false } }], 3.0);

// ขี่ม้า
scenario('T  ride horse', 'none',
  [{ t: 0.2, use: { horse: true } }, { t: 1.5, use: { horse: false } }], 2.5);

console.log(String.fromCharCode(10)+'--- animation weight-sum violations ---');
console.log(problems.length ? problems.slice(0, 20).join(String.fromCharCode(10)) : 'none: every frame sums to 1.0');
