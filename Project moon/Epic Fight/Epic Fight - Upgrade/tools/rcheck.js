// Cross-pack render pipeline check for the player entity.
// Verifies: every render controller the entity lists exists; every
// Geometry.*/Texture.*/Material.* key those controllers use is declared in the
// entity; every texture path resolves to a real file in either pack.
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

// Pass "--solo" to check Epic Fight on its own (proves it needs no other pack).
const PACKS = process.argv.includes('--solo')
  ? ['E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP']
  : ['E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP',
     'E:/Project moon/Addon general/Clothes/Clothes-Ex/RP'];

// --- collect render controllers from both packs ---
const controllers = new Map();
for (const p of PACKS) {
  const dir = path.join(p, 'render_controllers');
  if (!fs.existsSync(dir)) continue;
  for (const f of fs.readdirSync(dir)) {
    if (!f.endsWith('.json')) continue;
    const j = rd(path.join(dir, f));
    for (const [k, v] of Object.entries(j.render_controllers || {})) {
      if (controllers.has(k)) console.log('NOTE: ' + k + ' defined in more than one pack (later wins)');
      controllers.set(k, { def: v, file: path.join(p, 'render_controllers', f), fv: j.format_version });
    }
  }
}
// --- collect geometry identifiers from both packs ---
const geoIds = new Set();
for (const p of PACKS) {
  const walk = d => {
    if (!fs.existsSync(d)) return;
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      const full = path.join(d, e.name);
      if (e.isDirectory()) walk(full);
      else if (e.name.endsWith('.json')) {
        let j; try { j = rd(full); } catch { continue; }
        for (const g of (j['minecraft:geometry'] || [])) {
          if (g.description && g.description.identifier) geoIds.add(g.description.identifier);
        }
        for (const k of Object.keys(j)) if (k.startsWith('geometry.')) geoIds.add(k);
      }
    }
  };
  walk(path.join(p, 'models'));
}
const fileExists = rel => PACKS.some(p =>
  ['.png', '.tga', '.jpg'].some(ext => fs.existsSync(path.join(p, rel + ext))) || fs.existsSync(path.join(p, rel)));

// --- the entity that actually wins (Epic Fight's) ---
const entFile = ['E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP/entity/core/player.entity.json',
                 'E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP/entity/player.entity.json'].find(f => fs.existsSync(f));   // (20 ต.ค.) แพ็กแยกโฟลเดอร์
const desc = rd(entFile)['minecraft:client_entity'].description;
const texMap = desc.textures || {}, geoMap = desc.geometry || {}, matMap = desc.materials || {};

let bad = 0;
const say = m => { console.log(m); bad = 1; };

// 0) *** ห้ามใช้ "arrays" ใน render controller ของแพ็กเรา *** (23 ก.ย. — จาก content log ผู้ใช้ 4 รอบ)
//    เกมฟ้อง "child 'Array.xxx' not valid here." แล้วทิ้ง controller ทั้งไฟล์
//    -> [Geometry][error] Invalid render controller: ... = ตัวละคร/อาวุธไม่ถูกวาดเลย ("ตัวหาย")
//    ตัดตัวแปรไปแล้วไม่ใช่สักตัว: ลำดับคีย์ / ชื่อ Array ซ้ำ / หลาย controller มี arrays / คอมเมนต์ในก้อน JSON
//    (ของเกมใช้ arrays ได้ แต่ของเราไม่ได้ — ยังไม่รู้ว่าเพราะอะไร ดู §5 "Render controller" ใน CLAUDE.md)
//    ใช้ ternary ไล่ค่าแทน:  v.x == 1 ? Texture.a : (v.x == 2 ? Texture.b : (... : Texture.default))
//    ซึ่งเป็นแพตเทิร์นที่เกมใช้เอง 36 ที่
const OURS = /EpicFight - YKatana - Scythe/;
for (const [name, rc] of controllers) {
  if (!OURS.test(rc.file)) continue;
  if (rc.def.arrays)
    say('ARRAYS NOT ALLOWED    ' + name + '  (' + path.basename(rc.file) + ') — ใช้ ternary แทน ดู §5 ใน CLAUDE.md');
  const used = new Set();
  for (const m of JSON.stringify({ g: rc.def.geometry, t: rc.def.textures, m: rc.def.materials }).matchAll(/Array\.[A-Za-z0-9_]+/g))
    used.add(m[0]);
  for (const a of used) say('ARRAY REFERENCE       ' + name + ' ยังอ้าง ' + a + '  (' + path.basename(rc.file) + ')');
}

// 1) declared texture paths resolve to real files
for (const [k, v] of Object.entries(texMap)) {
  if (v.startsWith('textures/entity/steve') || v.includes('cape_invisible')) continue; // vanilla
  if (!fileExists(v)) say('MISSING TEXTURE FILE  ' + k + ' -> ' + v);
}
// 2) declared geometries exist
for (const [k, v] of Object.entries(geoMap)) {
  if (v.startsWith('geometry.humanoid') || v === 'geometry.cape') continue; // vanilla
  if (!geoIds.has(v)) say('MISSING GEOMETRY      ' + k + ' -> ' + v);
}
// 3) render controllers listed by the entity exist, and their keys are declared
const VANILLA_RC = /^controller\.render\.player\.(first_person|third_person|map)$/;
for (const entry of (desc.render_controllers || [])) {
  const name = typeof entry === 'string' ? entry : Object.keys(entry)[0];
  const rc = controllers.get(name);
  if (!rc) {
    if (!VANILLA_RC.test(name)) say('MISSING CONTROLLER    ' + name);
    else console.log('vanilla fallback      ' + name + ' (not overridden by any pack)');
    continue;
  }
  const body = JSON.stringify(rc.def);
  for (const m of body.matchAll(/Texture\.([A-Za-z0-9_]+)/g))
    if (!(m[1] in texMap)) say('UNDECLARED TEXTURE    ' + name + ' uses Texture.' + m[1]);
  for (const m of body.matchAll(/Geometry\.([A-Za-z0-9_]+)/g))
    if (!(m[1] in geoMap)) say('UNDECLARED GEOMETRY   ' + name + ' uses Geometry.' + m[1]);
  for (const m of body.matchAll(/Material\.([A-Za-z0-9_]+)/g))
    if (!(m[1] in matMap)) say('UNDECLARED MATERIAL   ' + name + ' uses Material.' + m[1]);
  console.log('ok  ' + name.padEnd(42) + path.basename(path.dirname(path.dirname(rc.file))) + '/' + path.basename(rc.file));
}
console.log(bad ? '\n=== PROBLEMS FOUND ===' : '\n=== render pipeline clean ===');
process.exit(bad);
