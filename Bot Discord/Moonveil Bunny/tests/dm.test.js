// Buying in DMs: menus that disappear by themselves, work that never does, who may click in a DM
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-dm-')), 'db.json');
const db = require('../src/db.js');
const dm = require('../src/dm.js');

// timers the test fires by hand
function fakeTimers() {
  const list = [];
  return {
    list,
    setTimer: (fn, ms) => { const t = { fn, ms, done: false }; list.push(t); return t; },
    clearTimer: t => { if (t) t.done = true; },
    fire: () => { for (const t of list.filter(x => !x.done)) { t.done = true; t.fn(); } }
  };
}
const tick = () => new Promise(r => setImmediate(r));
const fakeMessage = (id, { files = 0 } = {}) => {
  const m = { id, deleted: false, attachments: new Map(Array.from({ length: files }, (_, n) => [`a${n}`, {}])) };
  m.delete = async () => { m.deleted = true; };
  return m;
};

test('menus are removed 60 s after the last click; a new click starts the 60 s again', async () => {
  const clock = fakeTimers();
  const ex = dm.createExpiry(clock);
  const menu = fakeMessage('M1');
  assert.equal(ex.armMessage(menu), true);
  assert.equal(clock.list[0].ms, 60e3);
  ex.armMessage(menu); // clicked again
  assert.equal(clock.list.filter(t => !t.done).length, 1, 'only the newest timer is left');
  clock.fire();
  await tick();
  assert.equal(menu.deleted, true);
});

test('work never disappears: kept messages and messages with files are never removed', async () => {
  const clock = fakeTimers();
  const ex = dm.createExpiry(clock);
  const receipt = fakeMessage('R1');
  ex.keep(receipt.id);
  assert.equal(ex.armMessage(receipt), false);
  const withFile = fakeMessage('F1', { files: 1 });
  assert.equal(ex.armMessage(withFile), false);
  clock.fire();
  await tick();
  assert.equal(receipt.deleted, false);
  assert.equal(withFile.deleted, false);
});

test('sendWork keeps the receipt / file it sends', async () => {
  const clock = fakeTimers();
  const ex = dm.createExpiry(clock);
  const sent = fakeMessage('W1');
  const user = { send: async () => sent };
  assert.equal(await dm.sendWork(user, { content: 'file' }, ex), sent);
  assert.equal(ex.armMessage(sent), false);
  assert.equal(await dm.sendWork({ send: async () => { throw new Error('DMs closed'); } }, {}, ex), null);
});

// a Discord interaction as the router sees it
function fakeInteraction({ id = 'shop:cat', kind = 'menu', inGuild = false, guildId = null, userId = 'u1', member = true, client } = {}) {
  const calls = [];
  const i = {
    id: `I-${Math.random()}`, customId: id, guildId, user: { id: userId, send: null }, locale: 'th', calls, client,
    inGuild: () => inGuild,
    isChatInputCommand: () => kind === 'command', isButton: () => kind === 'button', isModalSubmit: () => kind === 'modal',
    isStringSelectMenu: () => kind === 'menu', isAnySelectMenu: () => kind === 'menu',
    isMessageComponent: () => kind === 'button' || kind === 'menu', isRepliable: () => true,
    replied: false, deferred: false,
    reply: async o => { calls.push(['reply', o]); i.replied = true; return o; },
    deferReply: async o => { calls.push(['deferReply', o]); i.deferred = true; },
    followUp: async o => { calls.push(['followUp', o]); },
    deleteReply: async () => { calls.push(['deleteReply']); }
  };
  i.memberOk = member;
  return i;
}
const fakeGuild = (id, isMember = true) => ({
  id,
  members: { fetch: async () => { if (!isMember) { const e = new Error('Unknown Member'); e.code = 10007; throw e; } return { id: 'm' }; } }
});
const fakeClient = guilds => ({ guilds: { cache: new Map(guilds.map(g => [g.id, g])) } });

test('the shop server for a DM (2.6): the server the menu came from, else the main server, else the only server', () => {
  const a = fakeGuild('GA'); const b = fakeGuild('GB');
  db.updateSettings({ shopGuildId: null });
  assert.equal(dm.shopGuild(fakeClient([a]), 'x'), a, 'the only server');
  assert.equal(dm.shopGuild(fakeClient([a, b]), 'x'), null, 'two servers and nothing known');
  db.updateSettings({ shopGuildId: 'GA' });
  assert.equal(dm.shopGuild(fakeClient([a, b]), 'x'), a, 'nothing known about this member: the main server');
  dm.rememberOrigin('x', 'GB');
  assert.equal(dm.shopGuild(fakeClient([a, b]), 'x'), b, 'where this member opened the menu wins (each server has its own shop now)');
  db.updateSettings({ shopGuildId: null });
});

test('in a DM: staff buttons are refused, non-members are refused, members get the shop server and plain (non-hidden) replies', async () => {
  const shopG = fakeGuild('G1');
  const client = fakeClient([shopG]);
  const staffClick = fakeInteraction({ id: 'rq:ok:R1', kind: 'button', client });
  assert.equal(await dm.gate(staffClick), null);
  assert.equal(staffClick.calls[0][0], 'reply');

  const cmd = fakeInteraction({ kind: 'command', client });
  assert.equal(await dm.gate(cmd), null);

  const stranger = fakeInteraction({ userId: 'u-out', client: fakeClient([fakeGuild('G2', false)]) });
  assert.equal(await dm.gate(stranger), null);
  assert.equal(stranger.calls.length, 1);

  const member = fakeInteraction({ userId: 'u-in', client });
  assert.equal(await dm.gate(member), shopG);
  await member.reply({ content: 'hi', flags: 64 });
  await member.deferReply({ flags: 64 });
  assert.equal(member.calls[0][1].flags, undefined, 'DM replies are plain messages, so the bot can remove them later');
  assert.equal(member.calls[1][1].flags, undefined);
});

test('after a click in a DM the clicked menu and a new notice are set to disappear; the bank QR stays 10 minutes', async () => {
  const clock = fakeTimers();
  const ex = dm.createExpiry(clock);
  const menu = fakeMessage('M2');
  const notice = fakeMessage('N2');
  const i = fakeInteraction({ id: 'wallet:me', kind: 'button' });
  i.message = menu;
  i.replied = true;
  i.fetchReply = async () => notice;
  await dm.afterClick(i, { expiry: ex });
  assert.deepEqual(clock.list.map(t => t.ms), [60e3, 60e3]);

  const qr = fakeMessage('Q2');
  const b = fakeInteraction({ id: 'bank:view', kind: 'button' });
  b.message = fakeMessage('M3');
  b.deferred = true;
  b.fetchReply = async () => qr;
  await dm.afterClick(b, { expiry: ex, ms: dm.QR_MS });
  assert.equal(clock.list.at(-1).ms, 10 * 60e3);

  // a pop-up's answer (top-up result) is a record: it stays
  const m = fakeInteraction({ id: 'topup:modal', kind: 'modal' });
  m.replied = true;
  m.fetchReply = async () => fakeMessage('T2');
  const before = clock.list.length;
  await dm.afterClick(m, { expiry: ex });
  assert.equal(clock.list.length, before);
});

test('ดูสินค้า in the channel opens the menu in DM and points there; closed DMs fall back to the channel', async () => {
  const clock = fakeTimers();
  const ex = dm.createExpiry(clock);
  const dmMsg = fakeMessage('D1');
  dmMsg.url = 'https://discord.com/channels/@me/1/2';
  const i = fakeInteraction({ id: 'shop:home', kind: 'button', inGuild: true, guildId: 'G7' });
  i.user.send = async () => dmMsg;
  assert.equal(await dm.openInDm(i, { content: 'menu' }, ex), true);
  assert.match(i.calls[0][1].content, /discord\.com\/channels\/@me/);
  assert.equal(i.calls[0][1].flags, 64, 'the pointer is seen only by them');
  assert.equal(clock.list.length, 2, 'the DM menu and the pointer both disappear later');
  clock.fire();
  await tick();
  assert.equal(dmMsg.deleted, true);
  assert.deepEqual(i.calls.at(-1), ['deleteReply']);
  db.updateSettings({ shopGuildId: null });
  assert.equal(dm.shopGuild(fakeClient([fakeGuild('G7'), fakeGuild('G8')]), 'u1').id, 'G7', 'the DM remembers the server');

  const closed = fakeInteraction({ id: 'shop:home', kind: 'button', inGuild: true, guildId: 'G7' });
  closed.user.send = async () => { throw new Error('Cannot send messages to this user'); };
  assert.equal(await dm.openInDm(closed, { content: 'menu' }, ex), false);
  assert.equal(closed.calls.length, 0, 'the caller shows the menu in the channel instead');
});

test('which buttons and commands open in DM', () => {
  for (const id of ['shop:home', 'lib:home', 'buy:MV-0001']) assert.equal(dm.opensInDm(id), true, id);
  for (const id of ['wallet:me', 'topup:panel', 'buyok:MV-0001', 'tk:open']) assert.equal(dm.opensInDm(id), false, id);
});

// ---------- the shop menus in a DM ----------
const shop = require('../src/features/shop.js');
const idsOf = payload => payload.components.flatMap(r => r.toJSON().components.map(c => c.custom_id));

test('the shop menu can reach balance, top-up and the library by buttons; the library leads back to the shop', () => {
  const home = shop.shopHome({ id: 'nav1' }, 'th');
  for (const id of ['shop:cat', 'wallet:me', 'topup:panel', 'lib:home']) assert.ok(idsOf(home).includes(id), id);
  assert.ok(idsOf(shop.library({ id: 'nav1' }, 0, 'en')).includes('shop:home'));
});

function shopDmClick(id, user, { sent }) {
  const calls = [];
  return {
    customId: id, user, locale: 'th', calls, client: { channels: { fetch: async () => null } },
    inGuild: () => false,
    update: async o => { calls.push(['update', o]); },
    deferUpdate: async () => { calls.push(['deferUpdate']); },
    editReply: async o => { calls.push(['editReply', o]); },
    followUp: async o => { calls.push(['followUp', o]); },
    reply: async o => { calls.push(['reply', o]); },
    deferReply: async o => { calls.push(['deferReply', o]); }
  };
}
const dmUser = (id, sent) => ({
  id, displayAvatarURL: () => 'https://cdn.test/a.png',
  send: async payload => { const m = { id: `W${sent.length + 1}`, attachments: new Map(), payload }; sent.push(m); return m; }
});
const shopServer = { id: 'G-SHOP', emojis: { fetch: async () => new Map() } };

test('buying in a DM: the receipt is sent as its own message and kept; the menu says it is below and then disappears', async () => {
  const p = db.createProduct({ name: 'Bunny pack', price: 50, category: 'addon', mode: 'repeat', link: 'https://files.test/pack.zip' });
  db.changePoints('buyer1', 80, 'topup', {});
  const sent = [];
  const i = shopDmClick(`buyok:${p.id}`, dmUser('buyer1', sent), { sent });
  await shop.confirmBuy(i, p.id, shopServer);
  assert.equal(sent.length, 1, 'one receipt in the DM');
  assert.equal(dm.expiry.armMessage({ id: sent[0].id, attachments: new Map(), delete: async () => {} }), false, 'the receipt is kept for good');
  const last = i.calls.at(-1);
  assert.equal(last[0], 'editReply');
  assert.match(last[1].content, /Bunny pack/);
  assert.match(last[1].content, /ด้านล่าง/);
  assert.equal(db.purchasesOf('buyer1')[0].delivered, true);
});

test('getting a bought file again in a DM sends it as its own kept message, never as part of a menu', async () => {
  const p = db.createProduct({ name: 'Moon set', price: 0, category: 'addon', mode: 'repeat', link: 'https://files.test/moon.zip' });
  db.buyProduct('buyer2', p.id);
  const sent = [];
  const i = shopDmClick(`lib:get:${p.id}`, dmUser('buyer2', sent), { sent });
  await shop.sendOwned(i, p.id, shopServer);
  assert.deepEqual(i.calls.map(c => c[0]), ['deferUpdate']);
  assert.equal(sent.length, 1);
  assert.equal(dm.expiry.armMessage({ id: sent[0].id, attachments: new Map(), delete: async () => {} }), false);
});

test('a DM menu is still removed when the bot no longer has the DM channel in memory (after a restart)', async () => {
  const clock = fakeTimers();
  const ex = dm.createExpiry(clock);
  const removed = [];
  const menu = {
    id: 'OLD1', channelId: 'DMCH', attachments: new Map(),
    delete: async () => { throw new Error('Channel not cached'); },
    client: { channels: { fetch: async id => ({ id, messages: { delete: async mid => removed.push(`${id}/${mid}`) } }) } }
  };
  ex.armMessage(menu);
  clock.fire();
  await tick(); await tick(); await tick();
  assert.deepEqual(removed, ['DMCH/OLD1']);
});
