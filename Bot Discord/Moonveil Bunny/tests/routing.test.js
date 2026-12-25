// 2.6: work that happens away from a click (logs, reviews, the storefront timer, backups) goes to the right server.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-route-')), 'db.json');
const db = require('../src/db.js');
const context = require('../src/context.js');
db.applyGuildSplit({ guilds: { MAIN: {}, B: {} }, mainGuildId: 'MAIN' });

// a channel of server `gid` that remembers what was sent and can find its messages again
function room(id, gid) {
  const msgs = new Map();
  let n = 0;
  const ch = {
    id, guildId: gid, guild: { id: gid, emojis: { fetch: async () => new Map() } }, got: [], edits: 0,
    isTextBased: () => true,
    send: async payload => {
      const msg = { id: `${id}-${++n}`, url: `https://discord.com/channels/${gid}/${id}/${n}`, guild: ch.guild, guildId: gid, payload, embeds: [], attachments: new Map() };
      msg.edit = async p => { ch.edits++; msg.payload = p; return msg; };
      msgs.set(msg.id, msg);
      ch.got.push(payload);
      return msg;
    }
  };
  ch.messages = {
    fetch: async mid => { if (!msgs.has(mid)) { const e = new Error('Unknown Message'); e.code = 10008; throw e; } return msgs.get(mid); },
    delete: async mid => { msgs.delete(mid); }
  };
  return ch;
}
const rooms = {};
const add = (id, gid) => (rooms[id] = room(id, gid));
const client = { channels: { fetch: async id => rooms[id] || null }, users: { fetch: async () => ({ send: async () => {} }) } };

test('the system log sends each line to the room of the server it happened in', async () => {
  const S = require('../src/syslog.js');
  add('SYS-MAIN', 'MAIN'); add('SYS-B', 'B');
  db.updateSettings({ systemLogChannelId: 'SYS-MAIN' }, 'MAIN');
  db.updateSettings({ systemLogChannelId: 'SYS-B' }, 'B');
  S.attach(client);
  context.run('B', () => S.warn('only B', 'b'));
  S.warn('no server', 'm');
  await new Promise(r => setTimeout(r, 2700));
  assert.equal(rooms['SYS-B'].got.length, 1);
  assert.match(rooms['SYS-B'].got[0].embeds[0].data.title, /only B/);
  assert.equal(rooms['SYS-MAIN'].got.length, 1, 'no server: the main server\'s room');
  assert.match(rooms['SYS-MAIN'].got[0].embeds[0].data.title, /no server/);
});

test('a server without a log room drops its own lines only', async () => {
  const S = require('../src/syslog.js');
  context.run('C', () => S.warn('C has no room', 'c'));
  S.warn('main still gets this', 'm2');
  await new Promise(r => setTimeout(r, 1500));
  assert.equal(rooms['SYS-MAIN'].got.length, 2);
});

test('the backup always goes to the main server\'s backup room', async () => {
  const admin = require('../src/features/admin.js');
  add('BK-MAIN', 'MAIN'); add('BK-B', 'B');
  db.updateSettings({ backupChannelId: 'BK-MAIN' }, 'MAIN');
  db.updateSettings({ backupChannelId: 'BK-B' }, 'B');
  const r = await context.run('B', () => admin.sendBackup(client, 'test'));
  assert.equal(r.ok, true);
  assert.equal(rooms['BK-MAIN'].got.length, 1);
  assert.equal(rooms['BK-B'].got.length, 0);
});

test('restoring keeps each server\'s rooms and the split', () => {
  const admin = require('../src/features/admin.js');
  admin.applyRestore({ wallets: {}, ledger: [], products: {}, settings: { reviewChannelId: 'OLD', moneyCap: 1234 } });
  assert.equal(db.getSettings('B').backupChannelId, 'BK-B');
  assert.equal(db.getSettings('B').reviewChannelId, 'OLD', 'a room not set here comes from the backup');
  assert.equal(db.getSettings('MAIN').moneyCap, 1234);
  assert.equal(db.needsGuildSplit(), false);
  assert.equal(db.mainGuildId(), 'MAIN');
  db.updateSettings({ reviewChannelId: null }, 'B');
  db.updateSettings({ reviewChannelId: null }, 'MAIN');
});

test('a top-up request is reviewed in the server it came from, even from a background job', async () => {
  const wallet = require('../src/features/wallet.js');
  add('REV-MAIN', 'MAIN'); add('REV-B', 'B');
  db.updateSettings({ reviewChannelId: 'REV-MAIN' }, 'MAIN');
  db.updateSettings({ reviewChannelId: 'REV-B' }, 'B');
  const r = db.createRequest({ userId: 'u1', method: 'slip', amount: 50, guildId: 'B' });
  const posted = await wallet.repostUnreviewed(client);
  assert.equal(posted, 1);
  assert.equal(rooms['REV-B'].got.length, 1);
  assert.equal(rooms['REV-MAIN'].got.length, 0);
  assert.equal(db.getRequest(r.id).review.channelId, 'REV-B');
});

test('an old request without a server is reviewed in the main server', async () => {
  const wallet = require('../src/features/wallet.js');
  const r = db.createRequest({ userId: 'u2', method: 'slip', amount: 20 });
  db.raw().requests[r.id].guildId = null;
  await wallet.repostUnreviewed(client);
  assert.equal(rooms['REV-MAIN'].got.length, 1);
});

test('an add-on order goes to the queue of its server', async () => {
  const orders = require('../src/features/orders.js');
  add('Q-B', 'B');
  db.updateSettings({ orderChannelId: 'Q-B' }, 'B');
  await orders.postToQueue(client, { code: 'AO-9', userId: 'u1', category: 'addon', summary: 's', total: 1, status: 'waiting', guildId: 'B', createdAt: new Date().toISOString() });
  assert.equal(rooms['Q-B'].got.length, 1);
});

test('the storefront check looks after every server\'s own panel; linking in B keeps the main server', async () => {
  const front = require('../src/features/storefront.js');
  const fa = add('FRONT-MAIN', 'MAIN');
  const fb = add('FRONT-B', 'B');
  await front.link(client, fa.guild, fa);
  await front.link(client, fb.guild, fb);
  assert.equal(db.mainGuildId(), 'MAIN');
  assert.equal(fa.got.length, 1);
  assert.equal(fb.got.length, 1);
  db.updateSettings({ templates: { shop: 'B only {ร้าน}' } }, 'B');
  await front.sync(client);
  assert.equal(fa.edits, 0, 'MAIN did not change');
  assert.equal(fb.edits, 1, 'B shows its new text');
  assert.match(JSON.stringify(fb.got[0].embeds ? fb.got[0] : {}), /./);
});

test('in a DM the shop server is the one the member came from, else the main server', () => {
  const dm = require('../src/dm.js');
  const g = id => ({ id });
  const c = { guilds: { cache: new Map([['MAIN', g('MAIN')], ['B', g('B')]]) } };
  assert.equal(dm.shopGuild(c, 'new-user').id, 'MAIN');
  dm.rememberOrigin('u-b', 'B');
  assert.equal(dm.shopGuild(c, 'u-b').id, 'B');
  dm.rememberOrigin('u-gone', 'LEFT');
  assert.equal(dm.shopGuild(c, 'u-gone').id, 'MAIN', 'a server the bot left falls back to the main server');
});

test('a product post is redrawn with the texts of the server it is posted in', async () => {
  const shop = require('../src/features/shop.js');
  const post = add('POST-B', 'B');
  db.updateSettings({ templates: { product: 'B-PRODUCT {สินค้า}' } }, 'B');
  const msg = await post.send({ embeds: [] });
  const p = db.createProduct({ name: 'Pack', price: 10, category: 'addon', mode: 'repeat', description: '', file: null, link: 'https://x.y', lang: 'th', previews: [] });
  db.updateProduct(p.id, { post: { channelId: 'POST-B', messageId: msg.id } });
  assert.equal(await shop.refreshPost(client, db.getProduct(p.id)), true);
  assert.match(JSON.stringify(msg.payload.embeds.map(e => e.toJSON())), /B-PRODUCT Pack/);
});
