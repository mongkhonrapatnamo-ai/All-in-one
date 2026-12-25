// tests/console.test.js
// What the bot prints on the computer (console, startup stops, setup and unseal tools) is English.
// Discord messages still follow the shop language (/ภาษา); command names stay as they are.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const path = require('path');
const I = require('../src/i18n.js');

const ROOT = path.join(__dirname, '..');
const THAI_RANGE = String.fromCharCode(0x0e00) + '-' + String.fromCharCode(0x0e7f);
const THAI = new RegExp('[' + THAI_RANGE + ']');
// a Thai command name right after "/" (and its Thai subcommand) is what staff type in Discord, so it may stay
const COMMAND_NAME = new RegExp('/[' + THAI_RANGE + ']+(?: [' + THAI_RANGE + ']+)?', 'g');

function jsFiles(dir) {
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) out.push(...jsFiles(p));
    else if (e.name.endsWith('.js')) out.push(p);
  }
  return out;
}

// the full text of every call that starts with `opener` (a regex ending at the open paren),
// skipping over strings and template literals so a ")" inside a message does not end the call
function callsIn(src, opener) {
  const out = [];
  for (const m of src.matchAll(opener)) {
    const start = m.index;
    let i = start + m[0].length;
    let depth = 1;
    const stack = [];
    while (i < src.length && depth > 0) {
      const c = src[i];
      const top = stack[stack.length - 1];
      if (top === "'" || top === '"') {
        if (c === '\\') i++;
        else if (c === top) stack.pop();
      } else if (top === '`') {
        if (c === '\\') i++;
        else if (c === '`') stack.pop();
        else if (c === '$' && src[i + 1] === '{') { stack.push('{'); i++; }
      } else if (c === "'" || c === '"' || c === '`') stack.push(c);
      else if (c === '{') stack.push('{');
      else if (c === '}') { if (top === '{') stack.pop(); }
      else if (c === '(') depth++;
      else if (c === ')') depth--;
      i++;
    }
    out.push({ text: src.slice(start, i), line: src.slice(0, start).split('\n').length });
  }
  return out;
}

test('the call scanner finds a whole call, even with ")" inside a message', () => {
  const calls = callsIn("a(); console.warn(`x (${f(1)}) y`, 'z)'); b();", /\bconsole\.warn\(/g);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].text, "console.warn(`x (${f(1)}) y`, 'z)')");
});

test('console output and startup stop messages are English', () => {
  const bad = [];
  for (const f of jsFiles(path.join(ROOT, 'src'))) {
    const src = fs.readFileSync(f, 'utf8');
    const calls = callsIn(src, /\bconsole\.(?:log|warn|error|info)\(/g);
    if (path.basename(f) === 'db.js') calls.push(...callsIn(src, /\bstop\(/g));
    for (const c of calls) if (THAI.test(c.text.replace(COMMAND_NAME, ''))) bad.push(`${path.relative(ROOT, f)}:${c.line}`);
  }
  assert.deepEqual(bad, []);
});

test('the setup and unseal tools print English only', () => {
  const bad = jsFiles(path.join(ROOT, 'tools'))
    .filter(f => THAI.test(fs.readFileSync(f, 'utf8')))
    .map(f => path.relative(ROOT, f));
  assert.deepEqual(bad, []);
});

test('the bot status text follows the shop language, and the Thai one is unchanged', () => {
  assert.equal(I.t('presence', {}, 'th'), '𖹭  ֺּׅ ⑅    ซื้อขายสำเร็จบริการ order  𝟸 𝟺   hrs   .');
  assert.ok(!THAI.test(I.t('presence', {}, 'en')));
  const index = fs.readFileSync(path.join(ROOT, 'src', 'index.js'), 'utf8');
  assert.match(index, /st\('presence'\)/, 'index.js reads the status text from the locale');
});
