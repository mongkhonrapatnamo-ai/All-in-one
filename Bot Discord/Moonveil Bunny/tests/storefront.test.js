// Storefront text, emoji lookup (server, the bot's own emojis, fallback) and the linked storefront channel
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-front-')), 'db.json');
const db = require('../src/db.js');
const context = require('../src/context.js');
// 2.6: settings live per server; with no server context they belong to the main server 'G'
db.applyGuildSplit({ guilds: {}, mainGuildId: 'G' });
const TPL = require('../src/templates.js');

// the shop owner's storefront text (three typos fixed), as it reads in Discord without the bold marks
const OWNER_TEXT = [
  'ร้านค้าสำเร็จ Moonveil bunny 🐰',
  'จะได้รับงานใน Dm ส่วนตัวของลูกค้าเลยค่ะ',
  'วิธีการซื้อสินค้า',
  'กด ดูสินค้า แล้วจะมีหมวดหมู่ให้เลือกค่ะ',
  'เช็ครายละเอียดสินค้าดีๆก่อนซื้อนะ',
  'กด เติมเงิน ซอง TrueMoney เข้าทันทีเลย',
  '1บาท = 1 พอยต์ นะ',
  'กด เช็คเงิน เพื่อดูยอดที่เหลือ',
  'หากใช้ธนาคารกดตั๋วมาแจ้งสลิปรับพอยต์ก่อนน้าา',
  'กด คลังของฉัน เพื่อรับไฟล์ที่เคยซื้ออีกครั้ง ! !',
  'หากไม่ขึ้นกดตั๋วแจ้งได้เลย',
  '',
  'หากไม่ใช่งานที่สามารถแจกได้ห้ามส่งต่อ นะ  :warn: ทางเราไม่คืนเงินนะคะถ้าเติมยอดเกิน ขออภัยด้วยจริงๆค่ะ',
  ':wing2: :ribbon2: ขอบคุณที่ใช้บริการนะคะ :ribbon2: :wing1:'
].join('\n');

test('the default storefront text is the shop owner\'s text', () => {
  db.updateSettings({ templates: {}, brand: null });
  assert.equal(TPL.fill(TPL.defaultText('shop', 'th'), {}).replace(/\*\*/g, ''), OWNER_TEXT);
});

test('the English storefront text has the same emoji, in the same places', () => {
  const en = TPL.fill(TPL.defaultText('shop', 'en'), {});
  const codes = s => (s.match(/:[a-z0-9]+:/g) || []).join(' ');
  assert.equal(codes(en), codes(OWNER_TEXT));
  assert.match(en.split('\n')[0], /Moonveil bunny/);
});

// fake Discord objects: a server with some emoji, and the bot's own (application) emoji
const emoji = (name, id, animated = false) => ({ name, id, toString: () => `<${animated ? 'a' : ''}:${name}:${id}>` });
const asCollection = list => new Map(list.map(e => [e.id, e]));
const fakeClient = appList => ({ application: { emojis: { fetch: async () => asCollection(appList) } } });
let guildNo = 0;
const fakeGuild = (list, client) => ({ id: `G${++guildNo}`, client, emojis: { fetch: async () => asCollection(list) } });

test('emoji: the server\'s emoji by exact name, then any letter case', async () => {
  TPL.clearEmojiCache();
  db.updateSettings({ emojis: {} });
  const g = fakeGuild([emoji('wing2', '100000000000000001'), emoji('Ribbon2', '100000000000000002', true)], fakeClient([]));
  assert.equal(await TPL.emojify(':wing2: :ribbon2:', g), '<:wing2:100000000000000001> <a:Ribbon2:100000000000000002>');
});

test('emoji: the bot\'s own emoji are used when the server has none of that name, also in DMs (no server)', async () => {
  TPL.clearEmojiCache();
  const client = fakeClient([emoji('warn', '200000000000000001')]);
  const g = fakeGuild([], client);
  assert.equal(await TPL.emojify(':warn:', g), '<:warn:200000000000000001>');
  TPL.clearEmojiCache();
  assert.equal(await TPL.emojify(':warn:', null, client), '<:warn:200000000000000001>');
});

test('emoji: a name found nowhere becomes the built-in emoji; a set override always wins', async () => {
  TPL.clearEmojiCache();
  const g = fakeGuild([emoji('wing1', '100000000000000003')], fakeClient([]));
  assert.equal(await TPL.emojify(':wing9: :nothing_here:', g), '🪽 :nothing_here:');
  db.updateSettings({ emojis: { wing1: '<:mine:300000000000000001>' } });
  assert.equal(await TPL.emojify(':wing1:', g), '<:mine:300000000000000001>');
  db.updateSettings({ emojis: {} });
});

test('emoji report says where each emoji of a text came from', async () => {
  TPL.clearEmojiCache();
  const client = fakeClient([emoji('warn', '200000000000000001')]);
  const g = fakeGuild([emoji('wing2', '100000000000000001')], client);
  const report = await TPL.emojiReport(OWNER_TEXT, g);
  assert.deepEqual(report, [
    { name: 'warn', source: 'bot' },
    { name: 'wing2', source: 'server' },
    { name: 'ribbon2', source: 'fallback' },
    { name: 'wing1', source: 'fallback' }
  ]);
});

test('after saving a text, staff are told which emoji were not found in the server or the bot', () => {
  const content = require('../src/features/content.js');
  const report = [{ name: 'warn', source: 'server' }, { name: 'wing1', source: 'fallback' }, { name: 'zzz', source: 'none' }, { name: 'heart', source: 'bot' }];
  for (const lang of ['th', 'en']) {
    const note = content.emojiNote(report, lang);
    assert.match(note, /:wing1:/);
    assert.match(note, /:zzz:/);
    assert.doesNotMatch(note, /:warn:|:heart:/);
  }
  assert.equal(content.emojiNote([{ name: 'warn', source: 'server' }], 'th'), '');
});

// ---------- the linked storefront channel ----------
const front = require('../src/features/storefront.js');

// a fake channel that remembers its messages; fetch of a removed one fails like Discord (10008)
function fakeChannel(id, guild) {
  const messages = new Map();
  let n = 0;
  const ch = {
    id, guild, guildId: guild.id, messages: null, sent: 0, edits: 0, failFetch: null,
    isTextBased: () => true,
    send: async payload => {
      const msg = { id: `${id}-m${++n}`, url: `https://discord.com/channels/${guild.id}/${id}/${n}`, payload };
      msg.edit = async p => { ch.edits++; msg.payload = p; return msg; };
      msg.delete = async () => { messages.delete(msg.id); };
      messages.set(msg.id, msg);
      ch.sent++;
      return msg;
    }
  };
  ch.messages = {
    fetch: async mid => {
      if (ch.failFetch) throw ch.failFetch;
      if (!messages.has(mid)) { const e = new Error('Unknown Message'); e.code = 10008; throw e; }
      return messages.get(mid);
    },
    delete: async mid => { messages.delete(mid); },
    has: mid => messages.has(mid)
  };
  return ch;
}
const frontGuild = { id: 'G-FRONT', emojis: { fetch: async () => new Map() } };
const chA = fakeChannel('CH-A', frontGuild);
const chB = fakeChannel('CH-B', frontGuild);
const frontClient = { channels: { fetch: async id => ({ 'CH-A': chA, 'CH-B': chB })[id] || null } };

test('storefront: nothing linked does nothing; linking posts the shop panel and remembers the shop server', async () => {
  db.updateSettings({ storefront: null, shopGuildId: null, templates: {} });
  assert.equal((await front.sync(frontClient)).state, 'off');
  const r = await front.link(frontClient, frontGuild, chA);
  assert.equal(r.state, 'posted');
  assert.equal(chA.sent, 1);
  const s = db.getSettings();
  assert.equal(s.storefront.channelId, 'CH-A');
  assert.ok(chA.messages.has(s.storefront.messageId));
  assert.equal(s.shopGuildId, 'G-FRONT', 'DMs know which server the shop is');
  const ids = chA.messages.fetch(s.storefront.messageId).then(m => m.payload.components.flatMap(row => row.toJSON().components.map(c => c.custom_id)));
  assert.deepEqual(await ids, ['shop:home', 'topup:panel', 'wallet:me', 'lib:home']);
});

test('storefront: unchanged text is left alone; a changed text edits the same panel', async () => {
  assert.equal((await front.sync(frontClient)).state, 'same');
  assert.equal(chA.edits, 0);
  TPL.set('shop', 'ร้านใหม่ {ร้าน}', 'th');
  assert.equal((await front.sync(frontClient)).state, 'edited');
  assert.equal(chA.edits, 1);
  assert.equal(chA.sent, 1, 'no second panel');
  TPL.set('shop', null, 'th');
});

test('storefront: a deleted panel is posted again; a Discord hiccup never makes a second one', async () => {
  const { messageId } = db.getSettings().storefront;
  await chA.messages.delete(messageId);
  assert.equal((await front.sync(frontClient)).state, 'posted');
  assert.equal(chA.sent, 2);
  chA.failFetch = Object.assign(new Error('Service Unavailable'), { status: 503 });
  assert.equal((await front.sync(frontClient)).state, 'error');
  assert.equal(chA.sent, 2);
  chA.failFetch = null;
});

test('storefront: moving to another channel removes the old panel; unlinking stops looking after it', async () => {
  const old = db.getSettings().storefront.messageId;
  assert.equal((await front.link(frontClient, frontGuild, chB)).state, 'posted');
  assert.equal(chA.messages.has(old), false, 'the old panel is gone');
  assert.equal(chB.sent, 1);
  front.unlink();
  assert.equal(db.getSettings().storefront, null);
  assert.equal((await front.sync(frontClient)).state, 'off');
});

test('restoring a backup keeps this server\'s storefront and shop server', () => {
  const admin = require('../src/features/admin.js');
  db.updateSettings({ shopGuildId: 'G-NOW' });
  db.updateSettings({ storefront: { channelId: 'CH-NOW', messageId: 'M-NOW', hash: 'h' } });
  admin.applyRestore({ wallets: {}, ledger: [], products: {}, settings: { storefront: { channelId: 'CH-OLD', messageId: 'M-OLD' }, shopGuildId: 'G-OLD' } });
  assert.equal(db.getSettings().storefront.channelId, 'CH-NOW');
  assert.equal(db.getSettings().shopGuildId, 'G-NOW');
});

test('/ตั้งค่า ห้องหน้าร้าน links the channel and answers with the panel; ยกเลิกหน้าร้าน unlinks it', async () => {
  const admin = require('../src/features/admin.js');
  const chC = fakeChannel('CH-C', frontGuild);
  chC.permissionsFor = () => ({ has: () => true });
  const client = { channels: { fetch: async id => (id === 'CH-C' ? chC : null) } };
  const run = async ({ channel = null, off = null }) => {
    const said = [];
    // the router runs every click inside its server (context.js)
    await context.run(frontGuild.id, () => admin.settings({
      client, user: { id: 'owner' }, locale: 'th', guild: { ...frontGuild, members: { me: {} } }, guildId: frontGuild.id,
      options: {
        getString: () => null,
        getChannel: name => (name === 'ห้องหน้าร้าน' ? channel : null),
        getBoolean: name => (name === 'ยกเลิกหน้าร้าน' ? off : null)
      },
      deferred: false,
      deferReply: async function () { this.deferred = true; },
      reply: async o => { said.push(o); }, editReply: async o => { said.push(o); }
    }));
    return said.at(-1);
  };
  db.updateSettings({ storefront: null }, frontGuild.id);
  const linked = await run({ channel: chC });
  assert.match(linked.content, /<#CH-C>/);
  assert.equal(db.getSettings(frontGuild.id).storefront.channelId, 'CH-C');
  assert.equal(chC.sent, 1);
  const off = await run({ off: true });
  assert.equal(db.getSettings(frontGuild.id).storefront, null);
  assert.ok(off.content.length > 0);
});

test('changing the shop text with /ข้อความ updates the storefront panel by itself', async () => {
  const content = require('../src/features/content.js');
  const chD = fakeChannel('CH-D', frontGuild);
  const client = { channels: { fetch: async id => (id === 'CH-D' ? chD : null) } };
  await context.run(frontGuild.id, async () => {
    TPL.set('shop', 'ข้อความเก่า {ร้าน}', 'th');
    db.updateSettings({ storefront: null, language: 'th' });
    await front.link(client, frontGuild, chD);
    assert.equal(chD.edits, 0);
    await content.textCommand({
      client, user: { id: 'owner' }, locale: 'th', guild: frontGuild,
      options: { getSubcommand: () => 'รีเซ็ต', getString: n => ({ ชนิด: 'shop', ภาษา: 'th' })[n] ?? null },
      reply: async () => {}
    });
    await new Promise(r => setTimeout(r, 50));
    assert.equal(chD.edits, 1, 'the panel now shows the default text');
    front.unlink();
  });
});

// ---------- 2.7.5: every panel the bot posted changes with its text and picture ----------
const flat = payload => payload.embeds.map(e => (e.data ? e.data.description : e.description) || '').join('\n');
const writable = ch => Object.assign(ch, { permissionsFor: () => ({ has: () => true }) });
const postGuild = { ...frontGuild, members: { me: {} } };

test('a panel posted with /โพสต์แผง is remembered and follows text and picture changes; another language is left alone', async () => {
  const content = require('../src/features/content.js');
  const chE = writable(fakeChannel('CH-E', frontGuild));
  const client = { channels: { fetch: async id => (id === 'CH-E' ? chE : null) } };
  await context.run(frontGuild.id, async () => {
    db.updateSettings({ storefront: null, language: 'th', panels: [], panelImages: {} });
    TPL.set('shop', 'แบบแรก {ร้าน}', 'th');
    const th = await content.postPanelTo(client, postGuild, 'u-th', chE, 'shop', 'th');
    const en = await content.postPanelTo(client, postGuild, 'u-en', chE, 'shop', 'en');
    assert.ok(th.url && en.url);
    assert.equal(chE.sent, 2);
    const panels = db.getSettings().panels;
    assert.deepEqual(panels.map(p => [p.channelId, p.kind, p.lang]), [['CH-E', 'shop', 'th'], ['CH-E', 'shop', 'en']]);

    await front.sync(client);
    assert.equal(chE.edits, 0, 'nothing changed, nothing edited');

    TPL.set('shop', 'แบบสอง {ร้าน}', 'th');
    await front.sync(client);
    assert.equal(chE.edits, 1, 'only the Thai panel changed');
    const thMsg = await chE.messages.fetch(panels[0].messageId);
    assert.match(flat(thMsg.payload), /แบบสอง/);

    db.updateSettings({ panelImages: { shop: { channelId: 'GONE', messageId: 'GONE', name: 'new.png' } } });
    await front.sync(client);
    assert.equal(chE.edits, 3, 'a new picture changes both panels');
    db.updateSettings({ panelImages: {} });
    await front.sync(client);
  });
});

test('a posted panel someone deleted is forgotten and never posted again', async () => {
  const chE2 = writable(fakeChannel('CH-E2', frontGuild));
  const client = { channels: { fetch: async id => (id === 'CH-E2' ? chE2 : null) } };
  await context.run(frontGuild.id, async () => {
    const content = require('../src/features/content.js');
    db.updateSettings({ storefront: null, panels: [] });
    await content.postPanelTo(client, postGuild, 'u-del', chE2, 'topup', 'th');
    const [p] = db.getSettings().panels;
    await chE2.messages.delete(p.messageId);
    await front.sync(client);
    assert.deepEqual(db.getSettings().panels, []);
    assert.equal(chE2.sent, 1, 'not posted again');
  });
});

test('an older panel the bot never remembered is picked up the first time someone clicks it, then kept up to date', async () => {
  const content = require('../src/features/content.js');
  const chF = writable(fakeChannel('CH-F', frontGuild));
  const client = { user: { id: 'BOT' }, channels: { fetch: async id => (id === 'CH-F' ? chF : null) } };
  await context.run(frontGuild.id, async () => {
    db.updateSettings({ storefront: null, panels: [] });
    TPL.set('topup', 'old top-up text', 'en');
    // posted by an older version: a plain message the bot did not keep
    const old = await chF.send(await content.panelMessage(client, postGuild, 'topup', 'en'));
    Object.assign(old, { author: { id: 'BOT' }, guildId: frontGuild.id, channelId: 'CH-F', components: old.payload.components, embeds: old.payload.embeds });
    TPL.set('topup', 'new top-up text', 'en');
    assert.equal(await front.adopt(client, old), true);
    assert.deepEqual(db.getSettings().panels.map(p => [p.messageId, p.kind, p.lang]), [[old.id, 'topup', 'en']]);
    await front.sync(client);
    assert.match(flat(old.payload), /new top-up text/, 'brought up to date');
    assert.equal(await front.adopt(client, old), false, 'already kept');

    // not a panel: a message with other buttons, someone else's message, or a private (ephemeral) reply
    const other = await chF.send({ embeds: [], components: [] });
    Object.assign(other, { author: { id: 'BOT' }, guildId: frontGuild.id, channelId: 'CH-F', components: [], embeds: [] });
    assert.equal(await front.adopt(client, other), false);
    assert.equal(await front.adopt(client, { ...old, id: 'X1', author: { id: 'SOMEONE' } }), false);
    assert.equal(await front.adopt(client, { ...old, id: 'X2', flags: { has: f => f === 64 } }), false);
    assert.equal(db.getSettings().panels.length, 1);
  });
});

test('the click router hands every button click on a bot message to the storefront, so old panels are found', () => {
  const index = fs.readFileSync(path.join(__dirname, '..', 'src', 'index.js'), 'utf8');
  assert.match(index, /storefront\.adopt\(i\.client, i\.message\)/);
});

test('restoring a backup keeps the panels this server has posted', () => {
  const admin = require('../src/features/admin.js');
  db.updateSettings({ panels: [{ channelId: 'C', messageId: 'M', kind: 'shop', lang: 'th', hash: 'h' }] });
  admin.applyRestore({ wallets: {}, ledger: [], products: {}, settings: {} });
  assert.equal(db.getSettings().panels.length, 1);
  db.updateSettings({ panels: [] });
});

// a panel message as Discord sends it with a click (JSON), made into a real discord.js Message
async function receivedPanel(client, ch, kind, lang, opts = {}) {
  const { Client, Message } = require('discord.js');
  const content = require('../src/features/content.js');
  const payload = await content.panelMessage(client, postGuild, kind, lang);
  const sent = await ch.send(payload);
  const embeds = payload.embeds.map(e => e.toJSON()).map(e => (e.image ? { ...e, image: { url: 'https://cdn.discordapp.com/attachments/1/2/banner.png', width: 960, height: 320 } } : e));
  const raw = {
    id: sent.id, channel_id: ch.id, guild_id: ch.guildId, type: 0, content: '', flags: 0, pinned: false, tts: false,
    author: { id: opts.author || 'BOT', username: 'Moonveil', discriminator: '0', avatar: null, bot: true },
    timestamp: new Date().toISOString(), edited_timestamp: null, mention_everyone: false, mentions: [], mention_roles: [], attachments: [],
    embeds: (opts.embeds || (x => x))(embeds.map(e => ({ type: 'rich', ...e }))),
    components: (opts.components || (x => x))(payload.components.map(r => r.toJSON()))
  };
  const real = new Client({ intents: [] });
  const msg = new Message(real, raw);
  real.destroy();
  return msg;
}

test('a click on an old panel as Discord really sends it (discord.js objects, not builders) is recognized', async () => {
  const chG = writable(fakeChannel('CH-G', frontGuild));
  const client = { user: { id: 'BOT' }, channels: { fetch: async id => (id === 'CH-G' ? chG : null) } };
  await context.run(frontGuild.id, async () => {
    db.updateSettings({ storefront: null, panels: [] });
    for (const [kind, lang] of [['shop', 'th'], ['topup', 'en'], ['ticket', 'th'], ['addon', 'th']]) {
      const msg = await receivedPanel(client, chG, kind, lang);
      assert.equal(await front.adopt(client, msg), true, kind);
    }
    assert.deepEqual(db.getSettings().panels.map(p => [p.kind, p.lang]), [['shop', 'th'], ['topup', 'en'], ['ticket', 'th'], ['addon', 'th']]);
    await front.sync(client, frontGuild.id); // the updates adopt started are done before the next test
    db.updateSettings({ panels: [] });
  });
});

// ---------- 2.7.6: failures are not silent, older layouts, the "update all panels" button ----------
const quietWarn = async fn => {
  const warned = [];
  const was = console.warn;
  console.warn = (...a) => warned.push(a.join(' '));
  try { await fn(); } finally { console.warn = was; }
  return warned;
};

test('a panel edit that fails is logged and kept for the next check, and the other panels are still updated', async () => {
  const content = require('../src/features/content.js');
  const chH = writable(fakeChannel('CH-H', frontGuild));
  const client = { channels: { fetch: async id => (id === 'CH-H' ? chH : null) } };
  await context.run(frontGuild.id, async () => {
    db.updateSettings({ storefront: null, panels: [], language: 'th' });
    TPL.set('ticket', 'ตั๋วแบบแรก', 'th');
    await content.postPanelTo(client, postGuild, 'u-h1', chH, 'ticket', 'th');
    await content.postPanelTo(client, postGuild, 'u-h2', chH, 'ticket', 'th');
    const [pa, pb] = db.getSettings().panels;
    (await chH.messages.fetch(pa.messageId)).edit = async () => { const e = new Error('Missing Permissions'); e.code = 50013; throw e; };
    TPL.set('ticket', 'ตั๋วแบบใหม่', 'th');
    const warned = await quietWarn(() => front.sync(client));
    assert.ok(warned.some(w => /Missing Permissions/.test(w)), warned.join('\n') || 'nothing was logged');
    assert.match(flat((await chH.messages.fetch(pb.messageId)).payload), /ตั๋วแบบใหม่/);
    assert.equal(db.getSettings().panels.length, 2, 'kept: tried again at the next check');
    db.updateSettings({ panels: [] });
  });
});

test('a storefront panel that cannot be updated does not stop the other panels', async () => {
  const content = require('../src/features/content.js');
  const chI = writable(fakeChannel('CH-I', frontGuild));
  const chFront = fakeChannel('CH-IF', frontGuild);
  chFront.send = async () => { const e = new Error('Missing Permissions'); e.code = 50013; throw e; };
  const client = { channels: { fetch: async id => ({ 'CH-I': chI, 'CH-IF': chFront })[id] || null } };
  await context.run(frontGuild.id, async () => {
    db.updateSettings({ storefront: { channelId: 'CH-IF', messageId: null, hash: null }, panels: [] });
    TPL.set('ticket', 'ก่อนแก้', 'th');
    await content.postPanelTo(client, postGuild, 'u-i', chI, 'ticket', 'th');
    TPL.set('ticket', 'หลังแก้', 'th');
    await quietWarn(() => front.sync(client));
    const [p] = db.getSettings().panels;
    assert.match(flat((await chI.messages.fetch(p.messageId)).payload), /หลังแก้/);
    db.updateSettings({ storefront: null, panels: [] });
  });
});

test('panels from older versions are recognized: buttons in another order, one embed, no picture, an add-on kind that is gone', async () => {
  const chL = writable(fakeChannel('CH-L', frontGuild));
  const client = { user: { id: 'BOT' }, channels: { fetch: async id => (id === 'CH-L' ? chL : null) } };
  const firstRow = f => rows => [{ ...rows[0], components: f(rows[0].components) }];
  await context.run(frontGuild.id, async () => {
    db.updateSettings({ storefront: null, panels: [], language: 'th' });
    const yes = [
      ['shop', 'th', { components: firstRow(c => [...c].reverse()) }],
      ['shop', 'th', { embeds: es => [{ ...es[0], description: es[1].description }] }],
      ['shop', 'th', { embeds: es => es.map(({ image, ...rest }) => rest) }],
      ['shop', 'th', { components: firstRow(c => c.filter(b => b.custom_id !== 'lib:home')) }],
      ['topup', 'en', { components: firstRow(c => [...c].reverse()) }],
      ['addon', 'th', { components: firstRow(c => [{ ...c[0], custom_id: 'calc:start:gone' }, ...c]) }]
    ];
    for (const [kind, lang, opts] of yes) {
      const msg = await receivedPanel(client, chL, kind, lang, opts);
      assert.equal(await front.adopt(client, msg), true, `${kind} ${JSON.stringify(Object.keys(opts))}`);
      const p = db.getSettings().panels.at(-1);
      assert.deepEqual([p.kind, p.lang], [kind, lang], 'the language comes from the button labels');
    }
    const no = [
      ['a menu with only a back-to-shop button', { components: firstRow(c => c.filter(b => b.custom_id === 'shop:home')) }],
      ['a ticket with pay and top-up buttons', { components: () => [{ type: 1, components: [
        { type: 2, style: 3, custom_id: 'tk:pay', label: 'pay' }, { type: 2, style: 2, custom_id: 'wallet:me', label: 'b' }, { type: 2, style: 2, custom_id: 'topup:open', label: 't' }] }] }],
      ['panel buttons with no embed at all', { embeds: () => [] }]
    ];
    for (const [what, opts] of no) {
      const msg = await receivedPanel(client, chL, 'shop', 'th', opts);
      assert.equal(await front.adopt(client, msg), false, what);
    }
    await front.sync(client, frontGuild.id);
    db.updateSettings({ panels: [] });
  });
});

// a room the bot can read: its recent messages are real discord.js messages, fetch(id) gives the editable one
function scanRoom(id, recent = []) {
  const ch = writable(fakeChannel(id, frontGuild));
  ch.type = 0;
  ch.recent = recent;
  const byId = ch.messages.fetch;
  ch.messages.fetch = async arg => (arg && typeof arg === 'object' ? new Map(ch.recent.map(m => [m.id, m])) : byId(arg));
  return ch;
}

test('"update all panels" finds old panels in every room without a click, updates every panel, and reports each', async () => {
  const content = require('../src/features/content.js');
  const chJ = scanRoom('CH-J');
  const chK = scanRoom('CH-K');
  const hidden = scanRoom('CH-X');
  hidden.permissionsFor = () => ({ has: () => false });
  hidden.messages.fetch = async () => { throw new Error('a room the bot cannot read was read'); };
  const voice = { id: 'CH-V', type: 2, isTextBased: () => true };
  const rooms = { 'CH-J': chJ, 'CH-K': chK, 'CH-X': hidden, 'CH-V': voice };
  const client = { user: { id: 'BOT' }, channels: { fetch: async id => rooms[id] || null } };
  const guild = { ...postGuild, channels: { cache: new Map(Object.entries(rooms)) } };
  await context.run(frontGuild.id, async () => {
    db.updateSettings({ storefront: null, panels: [], language: 'th' });
    assert.deepEqual((await front.refresh(client, guild)).panels, [], 'nothing posted yet');
    await content.postPanelTo(client, guild, 'u-k', chK, 'ticket', 'th'); // kept, unchanged since posted
    const old = await receivedPanel(client, chJ, 'shop', 'th'); // an older version posted it; nobody clicked it
    const other = await receivedPanel(client, chJ, 'shop', 'th', { author: 'SOMEONE' });
    chJ.recent = [old, other];
    const editsK = chK.edits;
    const r = await front.refresh(client, guild);
    assert.equal(r.found, 1);
    assert.deepEqual(r.panels.map(p => [p.channelId, p.kind, p.state]).sort(), [['CH-J', 'shop', 'edited'], ['CH-K', 'ticket', 'edited']]);
    assert.equal(chK.edits, editsK + 1, 'edited even though nothing changed');
    assert.equal((await front.refresh(client, guild)).found, 0, 'found only once');

    // a panel that cannot be edited is reported with the reason; a deleted one is forgotten
    const [pk] = db.getSettings().panels.filter(p => p.channelId === 'CH-K');
    (await chK.messages.fetch(pk.messageId)).edit = async () => { const e = new Error('Missing Permissions'); e.code = 50013; throw e; };
    await chJ.messages.delete(old.id);
    let r2;
    await quietWarn(async () => { r2 = await front.refresh(client, guild); });
    assert.deepEqual(r2.panels.map(p => [p.channelId, p.state]).sort(), [['CH-J', 'gone'], ['CH-K', 'error']]);
    assert.match(r2.panels.find(p => p.state === 'error').error, /Missing Permissions/);
    const lines = front.report(r2, 'th');
    assert.match(lines, /<#CH-K>/);
    assert.match(lines, /Missing Permissions/);
    assert.match(lines, /2\.7\.\d/, 'says which version the bot runs');
    db.updateSettings({ panels: [] });
  });
});
