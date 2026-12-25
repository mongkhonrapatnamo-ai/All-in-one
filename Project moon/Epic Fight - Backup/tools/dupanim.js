// Finds animation identifiers defined in more than one .animation.json file.
// Bedrock registers animations globally by id; a second definition is a content
// error and can make the whole file fail to load.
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

const ROOT = 'D:/Project moon/Epic Fight/Epic Fight/RP/animations';
const owners = new Map();
for (const f of fs.readdirSync(ROOT)) {
  if (!f.endsWith('.json')) continue;
  const j = JSON.parse(strip(fs.readFileSync(path.join(ROOT, f), 'utf8')));
  for (const id of Object.keys(j.animations || {})) {
    if (!owners.has(id)) owners.set(id, []);
    owners.get(id).push(f);
  }
}
let n = 0;
for (const [id, files] of owners) {
  if (files.length > 1) { n++; console.log('DUPLICATE  ' + id + '\n           ' + files.join('\n           ')); }
}
console.log(n ? '\n' + n + ' duplicate animation id(s)' : 'no duplicate animation ids');
