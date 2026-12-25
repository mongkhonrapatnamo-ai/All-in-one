// Settings per server: each Discord server keeps its own rooms, texts, banners, payment methods, emoji and roles;
// points, products and shop-wide options (shop name, money cap, ...) are shared.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-guilds-')), 'db.json');
const db = require('../src/db.js');
const context = require('../src/context.js');

test('a per-server write with no server at all is refused (NO_GUILD)', () => {
  assert.equal(db.mainGuildId(), null);
  assert.throws(() => db.updateSettings({ logChannelId: '1' }), /NO_GUILD/);
});

test('two servers keep separate rooms', () => {
  context.run('A', () => db.updateSettings({ logChannelId: '1' }));
  context.run('B', () => db.updateSettings({ logChannelId: '2' }));
  assert.equal(db.getSettings('A').logChannelId, '1');
  assert.equal(db.getSettings('B').logChannelId, '2');
  assert.equal(context.run('A', () => db.getSettings().logChannelId), '1');
});

test('shop-wide keys are shared by every server', () => {
  db.updateSettings({ moneyCap: 777 }, 'A');
  assert.equal(db.getSettings('B').moneyCap, 777);
  assert.equal(db.getSettings('A').moneyCap, 777);
});

test('the server context survives await and timers', async () => {
  const got = await context.run('A', async () => {
    await new Promise(r => setTimeout(r, 5));
    return context.guildId();
  });
  assert.equal(got, 'A');
  assert.equal(context.guildId(), null);
});

test('a new server starts with empty settings', () => {
  const s = db.getSettings('NEW');
  assert.equal(s.logChannelId, null);
  assert.deepEqual(s.templates, {});
  assert.deepEqual(s.payMethods, []);
  assert.deepEqual(s.staffRoles, {});
  assert.equal(s.guildId, 'NEW');
});

test('changing a copy never changes the stored settings', () => {
  const s = db.getSettings('A');
  s.payMethods.push({ name: 'x' });
  s.templates.shop = 'x';
  assert.deepEqual(db.getSettings('A').payMethods, []);
  assert.deepEqual(db.getSettings('A').templates, {});
});

test('requests and orders remember the server they were made in', () => {
  const r = context.run('A', () => db.createRequest({ userId: 'u1', method: 'slip', amount: 10 }));
  assert.equal(r.guildId, 'A');
  db.changePoints('u1', 100, 'admin_add');
  const o = context.run('B', () => db.placeOrder('u1', { category: 'addon', summary: 's', total: 10 }));
  assert.equal(o.order.guildId, 'B');
  const r2 = db.createRequest({ userId: 'u1', method: 'slip', amount: 10, guildId: 'C' });
  assert.equal(r2.guildId, 'C');
});

test('after the split: no server means the main server, and old shared keys never leak', () => {
  const raw = db.raw();
  raw.settings.logChannelId = '9'; // left over from an old version
  db.applyGuildSplit({ guilds: { M: { logChannelId: '5' }, A: db.raw().guilds.A }, mainGuildId: 'M' });
  assert.equal(db.mainGuildId(), 'M');
  assert.equal(db.needsGuildSplit(), false);
  assert.equal(db.raw().settings.logChannelId, undefined);
  assert.equal(db.getSettings('Z').logChannelId, null);
  assert.equal(db.getSettings().logChannelId, '5');
  db.updateSettings({ payMethods: [{ name: 'bank' }] });
  assert.deepEqual(db.getSettings('M').payMethods, [{ name: 'bank' }]);
  assert.equal(db.guildIds().includes('M'), true);
});

test('text overrides are read without copying the settings', () => {
  context.run('A', () => db.updateSettings({ texts: { 'th:shop.btn.home': 'กลับ' } }));
  assert.equal(db.textOverride('A', 'th:shop.btn.home'), 'กลับ');
  assert.equal(db.textOverride('B', 'th:shop.btn.home'), undefined);
  assert.equal(db.textOverride(null, 'th:shop.btn.home'), undefined);
});

test('the split survives a reload of the data file', () => {
  db.load();
  assert.equal(db.mainGuildId(), 'M');
  assert.equal(db.getSettings('A').logChannelId, '1');
  assert.equal(db.needsGuildSplit(), false);
});
