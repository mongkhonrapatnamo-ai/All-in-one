// 2.6: any text the bot shows in Discord can be rewritten per server and per language from the control panel.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-texts-')), 'db.json');
const db = require('../src/db.js');
const context = require('../src/context.js');
db.applyGuildSplit({ guilds: { A: {}, B: {} }, mainGuildId: 'A' });
const I = require('../src/i18n.js');
const texts = require('../src/texts.js');

test('a rewritten text shows only in its own server', () => {
  context.run('A', () => texts.set('shop.btn.home', 'th', 'กลับหน้าร้านจ้า'));
  assert.equal(context.run('A', () => I.t('shop.btn.home', null, 'th')), 'กลับหน้าร้านจ้า');
  assert.equal(context.run('B', () => I.t('shop.btn.home', null, 'th')), I.DICT.th['shop.btn.home']);
  assert.equal(I.t('shop.btn.home', null, 'th'), I.DICT.th['shop.btn.home'], 'outside any server: the file text');
});

test('each language is separate, and an empty text brings the default back', () => {
  context.run('A', () => {
    assert.equal(I.t('shop.btn.home', null, 'en'), 'Back to shop');
    texts.set('shop.btn.home', 'en', 'Back');
    assert.equal(I.t('shop.btn.home', null, 'en'), 'Back');
    assert.equal(texts.isCustom('shop.btn.home', 'en'), true);
    texts.set('shop.btn.home', 'en', '');
    assert.equal(I.t('shop.btn.home', null, 'en'), 'Back to shop');
    assert.equal(texts.isCustom('shop.btn.home', 'en'), false);
    texts.set('shop.btn.home', 'th', null);
    assert.equal(texts.current('shop.btn.home', 'th'), I.DICT.th['shop.btn.home']);
  });
});

test('variables still work in a rewritten text', () => {
  context.run('A', () => {
    texts.set('dm.opened', 'en', 'Look in your DMs: {url}');
    assert.equal(I.t('dm.opened', { url: 'U', s: 60 }, 'en'), 'Look in your DMs: U');
    texts.set('dm.opened', 'en', null);
  });
});

test('permission names, password prompts, system log titles and the 7 main texts cannot be changed here', () => {
  for (const k of ['perm.all', 'lock.title', 'sys.online', 'presence', 'tpl.def.shop']) {
    assert.equal(texts.editable(k), false, k);
    assert.throws(() => context.run('A', () => texts.set(k, 'th', 'x')), /NOT_EDITABLE/, k);
  }
  assert.equal(texts.editable('no.such.key'), false);
  assert.equal(texts.editable('shop.btn.home'), true);
});

test('length cap: the smallest Discord limit that fits the default', () => {
  assert.equal(texts.capFor('shop.btn.home'), 45);
  assert.equal(texts.capFor('dm.opened'), 256);
  assert.equal(texts.capFor('guide.start.body'), 1024);
  assert.throws(() => context.run('A', () => texts.set('shop.btn.home', 'th', 'x'.repeat(46))), /TOO_LONG/);
});

test('names in {} the default does not have are reported', () => {
  assert.deepEqual(texts.varsOf('dm.opened').sort(), ['s', 'url']);
  assert.deepEqual(texts.unknownVars('dm.opened', 'go {url} {nope} {s}'), ['nope']);
  assert.deepEqual(texts.unknownVars('shop.btn.home', 'plain'), []);
});

test('search finds a text by words in it (either language) or by its key, never a locked one', () => {
  const r = context.run('A', () => texts.search('Back to shop', 'en'));
  assert.equal(r[0].key, 'shop.btn.home');
  assert.ok(context.run('A', () => texts.search('shop.btn.home', 'th')).some(x => x.key === 'shop.btn.home'));
  assert.ok(texts.search('Staff password', 'en').every(x => !x.key.startsWith('lock.')));
  assert.ok(texts.search('e', 'en').length <= 25);
  assert.deepEqual(texts.search('   ', 'en'), []);
});

test('search sees a server\'s own rewritten text', () => {
  context.run('B', () => texts.set('shop.btn.home', 'th', 'ปุ่มพิเศษของบี'));
  assert.equal(context.run('B', () => texts.search('ปุ่มพิเศษของบี', 'th'))[0].key, 'shop.btn.home');
  assert.deepEqual(context.run('A', () => texts.search('ปุ่มพิเศษของบี', 'th')), []);
});
