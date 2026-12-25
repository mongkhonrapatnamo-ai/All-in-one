// 2.6: the actions behind the slash commands, shared with the control panel (plain results, no Discord replies).
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-core-')), 'db.json');
const db = require('../src/db.js');
const context = require('../src/context.js');
db.applyGuildSplit({ guilds: { G: {} }, mainGuildId: 'G' });
const shop = require('../src/features/shop.js');
const content = require('../src/features/content.js');
const admin = require('../src/features/admin.js');
const staff = require('../src/features/staff.js');
const TPL = require('../src/templates.js');

const me = { id: 'BOT' };
const guild = { id: 'G', premiumTier: 0, members: { me }, emojis: { fetch: async () => new Map() } };
// a channel of server G; `canWrite` = whether the bot may post there
function room(id, canWrite = true) {
  const msgs = new Map();
  let n = 0;
  const ch = {
    id, guildId: 'G', guild, got: [], edits: 0, deleted: 0, isTextBased: () => true,
    permissionsFor: () => ({ has: () => canWrite }),
    send: async payload => {
      const msg = { id: `${id}-${++n}`, url: `https://discord.com/channels/G/${id}/${n}`, guild, guildId: 'G', payload, embeds: [], attachments: new Map() };
      msg.edit = async p => { ch.edits++; msg.payload = p; return msg; };
      msg.delete = async () => { ch.deleted++; msgs.delete(msg.id); };
      msgs.set(msg.id, msg);
      ch.got.push(payload);
      return msg;
    }
  };
  ch.messages = { fetch: async mid => { if (!msgs.has(mid)) { const e = new Error('Unknown Message'); e.code = 10008; throw e; } return msgs.get(mid); }, delete: async mid => { msgs.delete(mid); } };
  return ch;
}
const rooms = {};
const add = (id, canWrite) => (rooms[id] = room(id, canWrite));
const client = { channels: { fetch: async id => rooms[id] || null }, user: { username: 'bot', setUsername: async () => {}, setAvatar: async () => {} } };
const image = (name = 'qr.png', size = 1000) => ({ url: `https://cdn.example/${name}`, name, size, contentType: 'image/png' });
add('STORE');
db.updateSettings({ storageChannelId: 'STORE' });

test('createAndPost refuses a product with neither file nor link', async () => {
  const r = await shop.createAndPost(client, { userId: 'u', guild, channel: add('SHOP'), fields: { name: 'A', price: 1, category: 'addon', mode: 'repeat' }, lang: 'th' });
  assert.equal(r.errorKey, 'shop.err.needFile');
});

test('createAndPost posts the product and remembers the post', async () => {
  const r = await shop.createAndPost(client, { userId: 'u', guild, channel: rooms.SHOP, fields: { name: 'Pack', price: 25, category: 'addon', mode: 'repeat', description: 'd' }, link: 'https://x.y/file', lang: 'th' });
  assert.ok(r.product, JSON.stringify(r));
  assert.equal(rooms.SHOP.got.length, 1);
  assert.equal(db.getProduct(r.product.id).post.channelId, 'SHOP');
  assert.match(r.url, /discord\.com/);
});

test('createAndPost refuses a channel the bot cannot post in', async () => {
  const r = await shop.createAndPost(client, { userId: 'u', guild, channel: add('NOPE', false), fields: { name: 'A', price: 1, category: 'addon', mode: 'repeat' }, link: 'https://x.y', lang: 'th' });
  assert.equal(r.errorKey, 'shop.err.noPostPerm');
});

test('editProduct saves the change and redraws the post', async () => {
  const p = db.listProducts().find(x => x.name === 'Pack');
  const r = await shop.editProduct(client, 'u', p.id, { name: 'Pack 2', price: 30 });
  assert.equal(r.product.name, 'Pack 2');
  assert.equal(r.postOk, true);
  assert.equal(rooms.SHOP.edits, 1);
  assert.equal((await shop.editProduct(client, 'u', p.id, { link: null })).errorKey, 'adm.p.needFile');
  assert.equal((await shop.editProduct(client, 'u', 'P-none', { name: 'x' })).errorKey, 'adm.p.notFound');
  assert.equal((await shop.editProduct(client, 'u', p.id, {})).errorKey, 'adm.p.nothing');
});

test('setProductOpen closes and opens; removeProduct deletes the product and its post', async () => {
  const p = db.listProducts().find(x => x.name === 'Pack 2');
  assert.equal((await shop.setProductOpen(client, 'u', p.id, false)).product.status, 'closed');
  assert.equal((await shop.setProductOpen(client, 'u', p.id, true)).product.status, 'active');
  const r = await shop.removeProduct(client, 'u', p.id);
  assert.equal(r.name, 'Pack 2');
  assert.equal(db.getProduct(p.id), null);
  assert.equal(rooms.SHOP.deleted, 1);
});

test('payment methods: added with a QR picture, at most 5, removed by name', async () => {
  assert.equal((await admin.addPayMethod(client, 'u', { name: 'K', detail: null, att: { ...image(), contentType: 'text/plain', name: 'a.txt' } })).errorKey, 'pm.qrType');
  for (let n = 1; n <= 5; n++) assert.equal((await admin.addPayMethod(client, 'u', { name: `Bank ${n}`, detail: 'acc', att: image() })).ok, true);
  assert.equal(db.getSettings().payMethods.length, 5);
  assert.equal((await admin.addPayMethod(client, 'u', { name: 'Bank 6', att: image() })).errorKey, 'pm.max');
  const same = await admin.addPayMethod(client, 'u', { name: 'Bank 1', detail: 'new', att: image() });
  assert.equal(same.replaced, true, 'the same name replaces the old one');
  assert.equal(admin.removePayMethod(client, 'u', 'Bank 2'), true);
  assert.equal(admin.removePayMethod(client, 'u', 'Nope'), false);
  assert.equal(db.getSettings().payMethods.length, 4);
});

test('setRoom saves a room the bot can use, refuses one it cannot, and clears with null', async () => {
  assert.deepEqual(await admin.setRoom(client, guild, 'logChannelId', add('LOG')), { ok: true });
  assert.equal(db.getSettings().logChannelId, 'LOG');
  const bad = await admin.setRoom(client, guild, 'reviewChannelId', add('RO', false));
  assert.equal(bad.errorKey, 'se.noPerm');
  assert.equal(db.getSettings().reviewChannelId, null);
  await admin.setRoom(client, guild, 'logChannelId', null);
  assert.equal(db.getSettings().logChannelId, null);
  assert.equal((await admin.setRoom(client, guild, 'nope', rooms.LOG)).errorKey, 'common.error');
});

test('setRoom for the storefront links it (and posts the panel), null unlinks it', async () => {
  const r = await admin.setRoom(client, guild, 'storefront', add('FRONT'));
  assert.equal(r.ok, true);
  assert.match(r.url, /FRONT/);
  assert.equal(db.getSettings().storefront.channelId, 'FRONT');
  await admin.setRoom(client, guild, 'storefront', null);
  assert.equal(db.getSettings().storefront, null);
});

test('main texts: saved and reset; banners only on panels and only pictures', async () => {
  await context.run('G', () => content.saveTemplate(client, 'u', 'receipt', 'th', 'ใบเสร็จ {สินค้า}'));
  assert.equal(TPL.get('receipt', 'th'), 'ใบเสร็จ {สินค้า}');
  await context.run('G', () => content.saveTemplate(client, 'u', 'receipt', 'th', null));
  assert.equal(TPL.isCustom('receipt', 'th'), false);
  assert.equal((await content.setBanner(client, 'u', 'receipt', image())).errorKey, 'ct.imgPanelOnly');
  assert.equal((await content.setBanner(client, 'u', 'shop', { ...image(), contentType: 'text/plain', name: 'x.txt' })).errorKey, 'ct.imgType');
  assert.equal((await content.setBanner(client, 'u', 'shop', image('b.png', 9 * 1024 * 1024))).errorKey, 'ct.imgSize');
  assert.equal((await content.setBanner(client, 'u', 'shop', image('b.png'))).ok, true);
  assert.ok(db.getSettings().panelImages.shop);
  content.removeBanner(client, 'shop');
  assert.equal(db.getSettings().panelImages.shop, undefined);
  const v = content.sampleVars('en');
  assert.ok(v.สินค้า && v.ราคา && v.รหัส);
});

test('postPanelTo posts a panel where the bot can, and refuses where it cannot', async () => {
  const ok = await content.postPanelTo(client, guild, 'u1', add('PANEL'), 'topup', 'th');
  assert.match(ok.url, /PANEL/);
  const bad = await content.postPanelTo(client, guild, 'u2', add('PANEL-RO', false), 'topup', 'th');
  assert.equal(bad.errorKey, 'ct.noPermPanel');
});

test('applyProfile changes the shop name and refuses a non-picture avatar', async () => {
  const r = await staff.applyProfile(client, guild, 'u', { shopName: 'Bunny Shop' }, 'en');
  assert.ok(r.lines.length >= 1);
  assert.equal(db.getSettings().brand, 'Bunny Shop');
  const bad = await staff.applyProfile(client, guild, 'u', { avatarAtt: { ...image(), contentType: 'text/plain', name: 'a.txt' } }, 'en');
  assert.equal(bad.errorKey, 'pf.imgType');
});

test('setPreviews swaps the pictures on the post and remembers them', async () => {
  const r = await shop.createAndPost(client, { userId: 'u', guild, channel: add('PICS'), fields: { name: 'Pics', price: 5, category: 'addon', mode: 'repeat' }, link: 'https://x.y/p', lang: 'th' });
  const before = rooms.PICS.edits;
  const s = await shop.setPreviews(client, 'u', r.product.id, [image('a.png'), image('b.gif')]);
  assert.ok(s.product, JSON.stringify(s));
  assert.deepEqual(db.getProduct(r.product.id).previews.map(x => x.kind), ['image', 'image']);
  assert.equal(rooms.PICS.edits, before + 1);
  const last = (await rooms.PICS.messages.fetch(r.product.post.messageId)).payload;
  assert.equal(last.files.length, 2);
  assert.deepEqual(last.attachments, []);
});

test('setPreviews refuses a file that is not a picture or video, and a product without a post', async () => {
  const p = db.createProduct({ name: 'NoPost', price: 1, category: 'addon', mode: 'repeat', link: 'https://x.y/n' });
  assert.equal((await shop.setPreviews(client, 'u', p.id, [image()])).errorKey, 'shop.err.noPost');
  const posted = db.listProducts().find(x => x.name === 'Pics');
  const bad = await shop.setPreviews(client, 'u', posted.id, [{ ...image(), name: 'a.zip', contentType: 'application/zip' }]);
  assert.equal(bad.errorKey, 'shop.err.badPreview');
  assert.equal((await shop.setPreviews(client, 'u', 'MV-none', [image()])).errorKey, 'adm.p.notFound');
});

// ---------- 2.7: categories in /โพสต์งาน ----------
test('createAndPost refuses a category that does not exist, before anything is posted', async () => {
  const ch = add('CATX');
  const r = await shop.createAndPost(client, { userId: 'u', guild, channel: ch, fields: { name: 'A', price: 1, category: 'nope', mode: 'repeat' }, link: 'https://x.y/f', lang: 'th' });
  assert.equal(r.errorKey, 'shop.err.badCat');
  assert.equal(ch.got.length, 0);
});

test('/โพสต์งาน หมวด suggests the shop categories, including ones the owner added', async () => {
  const CAT = require('../src/categories.js');
  const made = context.run('G', () => CAT.add({ th: 'คลังเก็บงานหมา' }));
  let got = null;
  const i = { locale: 'th', options: { getFocused: full => (full ? { name: 'หมวด', value: 'หมา' } : 'หมา') }, respond: async l => { got = l; } };
  await context.run('G', () => shop.autocomplete(i));
  assert.deepEqual(got, [{ name: 'คลังเก็บงานหมา', value: made.key }]);
  const all = { locale: 'th', options: { getFocused: full => (full ? { name: 'หมวด', value: '' } : '') }, respond: async l => { got = l; } };
  await context.run('G', () => shop.autocomplete(all));
  assert.equal(got.length, CAT.keys().length);
  context.run('G', () => CAT.remove(made.key));
});

// ---------- 2.7: clearing one member ----------
test('wipeMember clears one member\'s points, history and library, and nobody else\'s', () => {
  const p = context.run('G', () => db.createProduct({ name: 'W', price: 3, category: 'addon', mode: 'repeat', link: 'https://x.y/w' }));
  db.changePoints('tester', 50, 'admin_add');
  db.buyProduct('tester', p.id);
  db.changePoints('customer', 20, 'admin_add');
  db.buyProduct('customer', p.id);
  assert.deepEqual(db.memberSummary('tester'), { points: 47, history: 2, owned: 1, openOrders: 0 });
  const r = db.wipeMember('tester');
  assert.deepEqual(r, { points: 47, history: 2, owned: 1, openOrders: 0 });
  assert.deepEqual(db.memberSummary('tester'), { points: 0, history: 0, owned: 0, openOrders: 0 });
  assert.equal(db.getWallet('customer').points, 17);
  assert.equal(db.purchasesOf('customer').length, 1);
  assert.equal(db.getLedger({ userId: 'customer' }).length, 2);
});

test('a voucher used by a cleared member still counts as used', () => {
  db.changePoints('vtester', 100, 'topup', { ref: 'VOUCHER-ABC' });
  assert.equal(db.voucherSeen('VOUCHER-ABC'), true);
  db.wipeMember('vtester');
  assert.equal(db.getLedger({ userId: 'vtester' }).length, 0);
  assert.equal(db.voucherSeen('VOUCHER-ABC'), true);
});

test('a copy of the data is saved before a member is cleared', () => {
  const dir = path.join(path.dirname(process.env.MOONVEIL_DB_PATH), 'backups');
  const count = () => (fs.existsSync(dir) ? fs.readdirSync(dir).filter(f => f.includes('before-wipe')).length : 0);
  const before = count();
  db.changePoints('stester', 5, 'admin_add');
  db.wipeMember('stester');
  assert.equal(count(), before + 1);
});
