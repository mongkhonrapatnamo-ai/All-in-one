// 2.7: product categories the owner can add, rename and delete (shop-wide, max 25).
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-cat-')), 'db.json');
const db = require('../src/db.js');
db.applyGuildSplit({ guilds: { G: {} }, mainGuildId: 'G' });
const CAT = require('../src/categories.js');
const T = require('../src/theme.js');

const BUILT_IN = ['addon', 'addon_plus', 'model', 'skin', 'figure', 'particle', 'cmh', 'fortune'];

test('a new shop has the 8 built-in categories with their locale names', () => {
  assert.deepEqual(CAT.keys(), BUILT_IN);
  assert.equal(CAT.label('skin', 'th'), 'สกิน');
  assert.equal(CAT.has('skin'), true);
  assert.equal(CAT.has('nope'), false);
});

test('adding a category gives it a new key and its own names', () => {
  const r = CAT.add({ th: 'งานหมา', en: 'Dog works' });
  assert.ok(r.key && !BUILT_IN.includes(r.key));
  assert.match(r.key, /^[a-z0-9_]+$/);
  assert.equal(CAT.label(r.key, 'th'), 'งานหมา');
  assert.equal(CAT.label(r.key, 'en'), 'Dog works');
  assert.equal(CAT.keys().at(-1), r.key);
  assert.equal(T.catLabel(r.key, 'th'), 'งานหมา', 'theme labels follow the categories');
});

test('an English name is optional: English falls back to the Thai name', () => {
  const r = CAT.add({ th: 'ปลาตีน' });
  assert.equal(CAT.label(r.key, 'en'), 'ปลาตีน');
});

test('a category needs a Thai name of 1..60 characters', () => {
  assert.equal(CAT.add({ th: '   ' }).errorKey, 'cat.err.name');
  assert.equal(CAT.add({ th: 'x'.repeat(61) }).errorKey, 'cat.err.name');
});

test('renaming a built-in category changes its name in both languages', () => {
  const r = CAT.rename('skin', { th: 'สกินมายคราฟ', en: '' });
  assert.ok(r.ok);
  assert.equal(CAT.label('skin', 'th'), 'สกินมายคราฟ');
  assert.equal(CAT.label('skin', 'en'), 'สกินมายคราฟ');
  assert.equal(CAT.rename('nope', { th: 'x' }).errorKey, 'cat.err.gone');
});

test('a category still used by a product cannot be deleted; an empty one can', () => {
  const p = db.createProduct({ name: 'Pack', price: 5, category: 'model', mode: 'repeat', link: 'https://x.y/f' });
  const r = CAT.remove('model');
  assert.equal(r.errorKey, 'cat.err.inUse');
  assert.equal(r.vars.n, 1);
  db.deleteProduct(p.id);
  assert.ok(CAT.remove('model').ok);
  assert.equal(CAT.has('model'), false);
  assert.equal(CAT.remove('model').errorKey, 'cat.err.gone');
});

test('at most 25 categories', () => {
  while (CAT.keys().length < CAT.MAX) assert.ok(CAT.add({ th: `หมวด ${CAT.keys().length}` }).key);
  assert.equal(CAT.add({ th: 'one too many' }).errorKey, 'cat.err.full');
});

test('an unknown key (an old product of a deleted category) still has a label', () => {
  assert.equal(CAT.label('gone_cat', 'th'), 'gone_cat');
  assert.equal(CAT.label(null, 'th'), '-');
});

test('a cover image is kept per category and can be cleared', () => {
  const ref = { channelId: 'S', messageId: 'M', name: 'cover.png', size: 10 };
  assert.ok(CAT.setImage('addon', ref).ok);
  assert.deepEqual(CAT.get('addon').image, ref);
  assert.ok(CAT.setImage('addon', null).ok);
  assert.equal(CAT.get('addon').image, null);
});

test('categories are shop-wide, not per server', () => {
  const s = db.getSettings('G');
  assert.ok(Array.isArray(s.categories));
  assert.equal(db.GUILD_KEYS.includes('categories'), false);
});

test('the last category cannot be deleted', () => {
  for (const k of CAT.keys().slice(1)) assert.ok(CAT.remove(k).ok, k);
  assert.equal(CAT.keys().length, 1);
  assert.equal(CAT.remove(CAT.keys()[0]).errorKey, 'cat.err.last');
});
