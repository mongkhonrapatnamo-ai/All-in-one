// Finds Molang variables that are READ BEFORE THEY ARE ASSIGNED.
//
// Newer Bedrock treats reading an unassigned variable as a hard error and
// ABORTS THE REST OF pre_animation, so everything below the offending line
// silently stops being computed (weights go to 0, the model freezes in bind
// pose, etc). This checks two things:
//   1. inside scripts.initialize + scripts.pre_animation, in statement order
//   2. every v.* the animation controllers / animations read must be assigned
//      somewhere in the entity's scripts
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
    if (c === '/' && s[i + 1] === '*') { i += 2; while (i < s.length && !(s[i] === '*' && s[i + 1] === '/')) i++; i += 2; continue; }
    out += c; i++;
  }
  return out;
}
const rd = f => JSON.parse(strip(fs.readFileSync(f, 'utf8')));
const walkJson = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walkJson(path.join(d, e.name)) : (e.name.endsWith('.json') ? [path.join(d, e.name)] : []));   // (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อย

const PACK = process.argv[2] || 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP';
const ENTITY = [path.join(PACK, 'entity/core/player.entity.json'), path.join(PACK, 'entity/player.entity.json')].find(f => fs.existsSync(f));

// variables the engine itself provides on the player — never assigned by us
const ENGINE = new Set([
  'attack_time', 'swim_amount', 'gliding_speed_value', 'player_x_rotation',
  'is_first_person', 'is_paperdoll', 'map_face_icon', 'is_using_item',
  'is_sneaking', 'is_holding_right', 'is_blinking', 'last_blink_time',
  'hand_bob', 'helmet_layer_visible', 'leg_layer_visible', 'boot_layer_visible',
  'chest_layer_visible', 'item_use_normalized', 'tcos0', 'map_angle',
  'attack_body_rot_y', 'first_person_rotation_factor', 'riding_y_offset',
  'is_sneaking_and_moving', 'melee_spear_equipped', 'is_holding_spyglass',
  'is_enchanted',   // เอนจินตั้งให้ attachable (ใช้ใน controller.render.mb_held_item)
]);

const VAR = /\b(?:v|variable)\.([A-Za-z_]\w*)/g;
const ASSIGN = /^\s*(?:v|variable)\.([A-Za-z_]\w*)\s*=/;

const desc = rd(ENTITY)['minecraft:client_entity'].description;
const scripts = desc.scripts || {};
const assigned = new Set();
let bad = 0;

for (const phase of ['initialize', 'pre_animation']) {
  for (const stmt of (scripts[phase] || [])) {
    // reads happen before this statement's own assignment takes effect
    const m = stmt.match(ASSIGN);
    const target = m ? m[1] : null;
    let rhs = m ? stmt.slice(stmt.indexOf('=') + 1) : stmt;
    // "v.x ?? 0.0" = อ่านแบบมีค่าสำรอง ปลอดภัย ไม่นับเป็นอ่านก่อนกำหนดค่า
    rhs = rhs.replace(/(?:v|variable)\.[A-Za-z_]\w*\s*\?\?/g, '');
    for (const r of rhs.matchAll(VAR)) {
      const name = r[1];
      if (ENGINE.has(name) || assigned.has(name)) continue;
      console.log('อ่านก่อนกำหนดค่า  [' + phase + ']  v.' + name);
      console.log('    ' + stmt.trim().slice(0, 110));
      bad = 1;
    }
    if (target) assigned.add(target);
  }
}

// everything the render/animation side reads must exist by then.
// attachables are their OWN Molang scope: they cannot see the player's
// variables, but they can assign their own in scripts.pre_animation — so
// collect those per-file and allow them there.
const dirs = ['animation_controllers', 'animations', 'render_controllers', 'attachables'];
const attachLocals = new Map();   // ชื่อไฟล์ -> Set ของตัวแปรที่ attachable ตัวนั้นตั้งเอง
{
  const full = path.join(PACK, 'attachables');
  if (fs.existsSync(full)) {
    for (const fp of walkJson(full)) {
      const f = path.basename(fp);
      const j = rd(fp);
      const sc = (j['minecraft:attachable'] || {}).description || {};
      const own = new Set();
      for (const phase of ['initialize', 'pre_animation']) {
        for (const stmt of ((sc.scripts || {})[phase] || [])) {
          const m = stmt.match(ASSIGN);
          if (m) own.add(m[1]);
        }
      }
      attachLocals.set(f, own);
    }
  }
}
for (const d of dirs) {
  const full = path.join(PACK, d);
  if (!fs.existsSync(full)) continue;
  for (const fp of walkJson(full)) {
    const f = path.basename(fp);
    const txt = strip(fs.readFileSync(fp, 'utf8'));
    const local = attachLocals.get(f);
    // an animation file can be played from either scope, so allow variables
    // any attachable declares as well as the player's
    const anyAttach = new Set();
    for (const s of attachLocals.values()) for (const v of s) anyAttach.add(v);
    const seen = new Set();
    for (const r of txt.matchAll(VAR)) {
      const name = r[1];
      if (ENGINE.has(name) || seen.has(name)) continue;
      if (local ? local.has(name) : (assigned.has(name) || anyAttach.has(name))) continue;
      // an attachable reading a player variable only works via ?? fallback
      if (local && assigned.has(name)) {
        if (txt.includes('v.' + name + ' ??') || txt.includes('variable.' + name + ' ??')) continue;
        console.log('attachable อ่านตัวแปรของผู้เล่นโดยไม่มีค่าสำรอง  ' + f + '  ->  v.' + name + '  (ใส่ ?? 0.0)');
        bad = 1; seen.add(name); continue;
      }
      seen.add(name);
      console.log('ตัวแปรไม่เคยถูกกำหนดค่า  ' + d + '/' + f + '  ->  v.' + name);
      bad = 1;
    }
  }
}

console.log(bad ? '\n=== พบปัญหา ===' : '\n=== ไม่มีการอ่านตัวแปรก่อนกำหนดค่า ===');
process.exit(bad);
