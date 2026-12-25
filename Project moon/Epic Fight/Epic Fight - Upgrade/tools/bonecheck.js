// Verifies every geometry: no duplicate bone names, every parent exists,
// and prints the vanilla attachment bones with their Epic Fight parent.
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

const dirs = [
  'E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP/models/entity',
  'E:/Project moon/Epic Fight/Epic Fight - Upgrade/EpicFight - YKatana - Scythe/RP/models/player-model',
  'E:/Project moon/Addon general/Clothes/Clothes-Ex/RP/models/entity',
];
const VANILLA = new Set(['root','waist','body','head','hat','jacket','cape','helmet','belt','bodyArmor',
  'leftArm','rightArm','leftArmArmor','rightArmArmor','leftSleeve','rightSleeve','leftLeg','rightLeg',
  'leftPants','rightPants','leftLegging','rightLegging','leftBoot','rightBoot','leftSock','rightSock',
  'leftItem','rightItem']);

let bad = 0;
const walkJson = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walkJson(path.join(d, e.name)) : (e.name.endsWith('.json') ? [path.join(d, e.name)] : []));   // (20 ต.ค.) แพ็กแยกโฟลเดอร์ย่อย
for (const dir of dirs) {
  if (!fs.existsSync(dir)) continue;
  for (const full of walkJson(dir)) {
    const f = path.relative(dir, full);
    let j;
    try { j = JSON.parse(strip(fs.readFileSync(full, 'utf8'))); }
    catch (e) { console.log('PARSE ERR ' + f + ': ' + e.message); bad = 1; continue; }
    const geos = j['minecraft:geometry'] || [];
    for (const g of geos) {
      const id = g.description && g.description.identifier;
      const seen = new Map();
      const dups = [];
      for (const b of (g.bones || [])) {
        if (seen.has(b.name)) dups.push(b.name);
        seen.set(b.name, b);
      }
      if (dups.length) { console.log('DUPLICATE BONES in ' + id + ': ' + [...new Set(dups)].join(', ')); bad = 1; }
      for (const b of (g.bones || [])) {
        if (b.parent && !seen.has(b.parent)) { console.log('MISSING PARENT in ' + id + ': ' + b.name + ' -> ' + b.parent); bad = 1; }
      }
      const attach = [...seen.values()].filter(b => VANILLA.has(b.name));
      if (attach.length) {
        console.log('\n' + id + '  (vanilla attachment bones)');
        for (const b of attach.sort((x, y) => x.name.localeCompare(y.name)))
          console.log('   ' + b.name.padEnd(14) + ' parent=' + String(b.parent).padEnd(12) + ' pivot=' + JSON.stringify(b.pivot));
      }
    }
  }
}
console.log(bad ? '\n=== PROBLEMS FOUND ===' : '\n=== bones ok: no duplicates, all parents exist ===');
process.exit(bad);
