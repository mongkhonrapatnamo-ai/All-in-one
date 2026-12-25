// Languages: t(), choosing the language, fallbacks, both locale files in step, English command names
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-i18n-')), 'db.json');
const db = require('../src/db.js');
const I = require('../src/i18n.js');
const th = require('../locales/th.json');
const en = require('../locales/en.json');

const VARS = /\{([^{}\s]+)\}/g;
const EMOJI = /:([A-Za-z0-9_]{2,32}(?:~\d{1,2})?):/g;
const text = v => (Array.isArray(v) ? v.join('\n') : String(v));
const setOf = (s, re) => new Set([...text(s).matchAll(re)].map(m => m[1]));

test('t(): fills variables, keeps unknown {ชื่อ}, falls back to Thai then to the key', () => {
  assert.equal(I.t('shop.btn.buy', { price: '5 พอยต์' }), 'ซื้อ · 5 พอยต์');
  assert.equal(I.t('shop.btn.buy', { price: '5 points' }, 'en'), 'Buy · 5 points');
  assert.equal(I.format('{a} {ชื่อ}', { a: 1 }), '1 {ชื่อ}');
  assert.equal(I.t('no.such.key'), 'no.such.key');
  I.DICT.th.__only_th = 'ไทยเท่านั้น';
  assert.equal(I.t('__only_th', null, 'en'), 'ไทยเท่านั้น');
  delete I.DICT.th.__only_th;
  assert.equal(I.t('common.cancelled', null, 'xx'), I.t('common.cancelled', null, 'th'));
});

test('language: member Discord locale (th* = Thai, others English), or the shop language', () => {
  assert.equal(I.fromLocale('th'), 'th');
  assert.equal(I.fromLocale('en-US'), 'en');
  assert.equal(I.fromLocale('ja'), 'en');
  assert.equal(I.fromLocale(undefined), 'en');
  db.updateSettings({ language: 'th', followUserLang: true });
  assert.equal(I.langOf({ locale: 'en-GB' }), 'en');
  assert.equal(I.langOf({ locale: 'th' }), 'th');
  assert.equal(I.langOf({}), 'th', 'no locale -> shop language');
  db.updateSettings({ language: 'en', followUserLang: false });
  assert.equal(I.langOf({ locale: 'th' }), 'en', 'fixed shop language wins');
  assert.equal(I.tr({ locale: 'th' }).lang, 'en');
  db.updateSettings({ language: 'th', followUserLang: true });
});

test('th.json and en.json have the same keys, variables and :emoji: in every text', () => {
  assert.deepEqual(Object.keys(en).sort(), Object.keys(th).sort());
  for (const k of Object.keys(th)) {
    assert.ok(text(en[k]).trim(), `English for ${k} is empty`);
    assert.deepEqual([...setOf(en[k], VARS)].sort(), [...setOf(th[k], VARS)].sort(), `variables differ in ${k}`);
    assert.deepEqual([...setOf(en[k], EMOJI)].sort(), [...setOf(th[k], EMOJI)].sort(), `emoji differ in ${k}`);
  }
});

test('default templates fit in an embed (4096) in both languages', () => {
  for (const k of Object.keys(th).filter(x => x.startsWith('tpl.def.'))) {
    for (const lang of ['th', 'en']) assert.ok(I.t(k, null, lang).length < 3000, `${k} ${lang} too long`);
  }
});

test('every command, option and choice has a valid English name and description', () => {
  const missing = [];
  const cmds = require('../src/commands.js').commandJSON(missing);
  assert.deepEqual(missing, []);
  const nameRe = /^[-_\p{L}\p{N}]{1,32}$/u;
  const walk = (n, p) => {
    for (const v of Object.values(n.name_localizations || {})) {
      assert.match(v, nameRe, p);
      if (n.type !== undefined || !n.choices) assert.equal(v, v.toLowerCase(), `${p} must be lowercase`);
    }
    for (const v of Object.values(n.description_localizations || {})) assert.ok(v.length <= 100, `${p} description over 100`);
    const seen = new Set();
    for (const o of n.options || []) {
      const e = o.name_localizations['en-US'];
      assert.ok(!seen.has(e), `duplicate English option ${p}.${e}`);
      seen.add(e);
      walk(o, `${p}.${o.name}`);
    }
  };
  const tops = new Set();
  for (const c of cmds) {
    walk(c, c.name);
    assert.ok(!tops.has(c.name_localizations['en-US']), `duplicate command ${c.name}`);
    tops.add(c.name_localizations['en-US']);
    assert.ok(JSON.stringify(c).length < 16000, `${c.name} too large`);
  }
});

// ---------- 2.7.1: a server's own wording also reaches what used to be fixed at start ----------
test("command choices and labels follow the server's own wording", () => {
  const context = require('../src/context.js');
  db.applyGuildSplit({ guilds: { G: {}, G2: {} }, mainGuildId: 'G' });
  context.run('G', () => db.updateSettings({ texts: { 'th:mode.repeat': 'ขายไม่อั้น', 'en:mode.repeat': 'Sell forever', 'th:tpl.shop': 'ป้ายร้าน', 'th:perm.products': 'ดูแลของ', 'th:addon.kind.addon': 'แอดออนพิเศษ', 'th:tx.topup': 'เติมพอยต์' } }));
  const { commandJSON } = require('../src/commands.js');
  const choicesOf = json => json.flatMap(c => JSON.stringify(c).match(/"name":"[^"]*","name_localizations":\{[^}]*\},"value":"repeat"/g) || []);
  const mine = choicesOf(context.run('G', () => commandJSON()));
  assert.ok(mine.length && mine.every(s => s.includes('ขายไม่อั้น') && s.includes('Sell forever')), mine.join('\n'));
  const other = choicesOf(context.run('G2', () => commandJSON()));
  assert.ok(other.length && other.every(s => !s.includes('ขายไม่อั้น')), 'another server keeps the default');
  const T = require('../src/theme.js');
  const TPL = require('../src/templates.js');
  const P = require('../src/perms.js');
  const A = require('../src/addon.js');
  context.run('G', () => {
    assert.equal(T.MODES.repeat, 'ขายไม่อั้น');
    assert.equal(TPL.INFO.shop.label, 'ป้ายร้าน');
    assert.equal(P.PERMS.products, 'ดูแลของ');
    assert.equal(A.KINDS.addon.label, 'แอดออนพิเศษ');
    assert.equal(T.TX_LABEL.topup, 'เติมพอยต์');
  });
  context.run('G2', () => assert.notEqual(T.MODES.repeat, 'ขายไม่อั้น'));
  assert.deepEqual(Object.keys(T.MODES), ['repeat', 'exclusive'], 'the keys stay the same');
});
