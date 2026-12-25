// 2.7: products in a forum room, one post per category (src/features/forum.js + shop.createAndPost).
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { ChannelType, ChannelFlags } = require('discord.js');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-forum-')), 'db.json');
const db = require('../src/db.js');
const context = require('../src/context.js');
db.applyGuildSplit({ guilds: { G: {} }, mainGuildId: 'G' });
const shop = require('../src/features/shop.js');
const forum = require('../src/features/forum.js');
const CAT = require('../src/categories.js');

const me = { id: 'BOT' };
const guild = { id: 'G', premiumTier: 0, members: { me }, emojis: { fetch: async () => new Map() } };
const all = new Map(); // every channel and thread the fake client knows

// a text channel or a thread: keeps what was sent, its messages can be fetched and edited
function textRoom(id, extra = {}) {
  const msgs = new Map();
  let n = 0;
  const ch = {
    id, guildId: 'G', guild, got: [], edits: 0, isTextBased: () => true, isThread: () => false,
    permissionsFor: () => ({ has: () => true }),
    send: async payload => {
      if (ch.archived) throw new Error('Thread is archived');
      const files = (payload.files || []).filter(f => f && f.name);
      const attachments = new Map(files.map((f, k) => [`A${k}`, { id: `A${k}`, name: f.name, url: `https://cdn.example/${id}/${n + 1}/${f.name}` }]));
      attachments.first = () => attachments.values().next().value; // a discord.js Collection has first()
      const msg = { id: `${id}-${++n}`, url: `https://discord.com/channels/G/${id}/${n}`, guild, guildId: 'G', channelId: id, payload, embeds: [], attachments };
      msg.edit = async p => { if (ch.archived) throw new Error('Thread is archived'); ch.edits++; msg.payload = p; return msg; };
      msg.delete = async () => { msgs.delete(msg.id); };
      msgs.set(msg.id, msg);
      ch.got.push(payload);
      return msg;
    },
    ...extra
  };
  ch.messages = { fetch: async mid => { if (mid && typeof mid === 'object') return new Map(msgs); if (!msgs.has(mid)) throw Object.assign(new Error('Unknown Message'), { code: 10008 }); return msgs.get(mid); } };
  all.set(id, ch);
  return ch;
}

// a forum room: threads.create makes a post whose first message is the header
function forumRoom(id, { tags = [], requireTag = false, canWrite = true } = {}) {
  let n = 0;
  const f = {
    id, guildId: 'G', guild, type: ChannelType.GuildForum, isTextBased: () => false, isThread: () => false,
    availableTags: tags,
    flags: { has: flag => requireTag && flag === ChannelFlags.RequireTag },
    permissionsFor: () => ({ has: () => canWrite }),
    made: []
  };
  f.threads = {
    create: async opts => {
      const th = textRoom(`${id}-T${++n}`, { parentId: id, archived: false, name: opts.name, appliedTags: opts.appliedTags || [] });
      th.isThread = () => true;
      th.setArchived = async v => { th.archived = v; th.woken = (th.woken || 0) + (v ? 0 : 1); return th; };
      th.setName = async v => { if (th.archived) throw new Error('Thread is archived'); th.name = v; return th; };
      const starter = await th.send(opts.message);
      th.fetchStarterMessage = async () => starter;
      f.made.push({ opts, thread: th });
      return th;
    }
  };
  all.set(id, f);
  return f;
}

const store = textRoom('STORE');
const client = { channels: { fetch: async id => all.get(id) || null } };
const inG = fn => context.run('G', fn);
const post = (channel, category, name = 'Pack') => inG(() => shop.createAndPost(client, {
  userId: 'u', guild, channel, fields: { name, price: 10, category, mode: 'repeat', description: 'd' }, link: 'https://x.y/f', lang: 'th'
}));

test('a product posted to a forum goes into a new post named after its category, with a cover', async () => {
  const f = forumRoom('F1');
  const r = await post(f, 'skin');
  assert.ok(r.product, JSON.stringify(r));
  assert.equal(f.made.length, 1);
  const { opts, thread } = f.made[0];
  assert.equal(opts.name, 'สกิน');
  assert.equal((opts.message.files || []).length, 1, 'the header has a cover picture');
  assert.equal(r.product.post.channelId, thread.id, 'the product message lives in the category post');
  assert.equal(thread.got.length, 2, 'header + product');
});

test('the same category reuses its post; another category gets its own post', async () => {
  const f = forumRoom('F2');
  await post(f, 'skin', 'A');
  await post(f, 'skin', 'B');
  await post(f, 'model', 'C');
  assert.deepEqual(f.made.map(m => m.opts.name), ['สกิน', 'โมเดล 3D']);
  assert.equal(f.made[0].thread.got.length, 3);
});

test('a category post deleted by hand is made again and remembered', async () => {
  const f = forumRoom('F3');
  await post(f, 'figure', 'A');
  all.delete(f.made[0].thread.id);
  const r = await post(f, 'figure', 'B');
  assert.ok(r.product);
  assert.equal(f.made.length, 2);
  assert.equal(inG(() => db.getSettings().forumPosts).F3.figure, f.made[1].thread.id);
});

test('an archived category post is woken up before the next product goes in', async () => {
  const f = forumRoom('F4');
  await post(f, 'particle', 'A');
  const th = f.made[0].thread;
  th.archived = true;
  const r = await post(f, 'particle', 'B');
  assert.ok(r.product, JSON.stringify(r));
  assert.equal(f.made.length, 1);
  assert.equal(th.archived, false);
});

test('editing a product in an archived post wakes the post first', async () => {
  const f = forumRoom('F5');
  const r = await post(f, 'cmh', 'Old name');
  const th = f.made[0].thread;
  th.archived = true;
  const e = await inG(() => shop.editProduct(client, 'u', r.product.id, { name: 'New name' }));
  assert.equal(e.postOk, true);
  assert.equal(th.archived, false);
});

test('a forum that needs a tag: a tag named like the category is used, else a clear refusal', async () => {
  const tagged = forumRoom('F6', { requireTag: true, tags: [{ id: 'TG1', name: 'สกิน' }] });
  const ok = await post(tagged, 'skin');
  assert.ok(ok.product);
  assert.deepEqual(tagged.made[0].opts.appliedTags, ['TG1']);
  const bare = forumRoom('F7', { requireTag: true, tags: [{ id: 'TG2', name: 'other' }] });
  const no = await post(bare, 'skin');
  assert.equal(no.errorKey, 'fo.err.needTag');
  assert.equal(bare.made.length, 0);
});

test('no permission in the forum: refused before any post is made', async () => {
  const f = forumRoom('F8', { canWrite: false });
  const r = await post(f, 'skin');
  assert.equal(r.errorKey, 'shop.err.noPostPerm');
  assert.equal(f.made.length, 0);
});

test('renaming a category renames its forum posts and redraws their header', async () => {
  const f = forumRoom('F9');
  await post(f, 'fortune');
  const th = f.made[0].thread;
  th.archived = true;
  inG(() => CAT.rename('fortune', { th: 'ดูดวงรายเดือน', en: '' }));
  const r = await inG(() => forum.refreshCategoryPosts(client, 'fortune'));
  assert.equal(th.name, 'ดูดวงรายเดือน');
  assert.ok(r.ok >= 1 && r.fail === 0, JSON.stringify(r));
  const starter = await th.fetchStarterMessage();
  assert.match(JSON.stringify(starter.payload.embeds), /ดูดวงรายเดือน/);
});

test("the category's cover picture is used for its post", async () => {
  const cover = await store.send({ files: ['x'] });
  cover.attachments = { first: () => ({ url: 'https://cdn.example/cover.png', name: 'cover.png' }) };
  inG(() => CAT.setImage('addon', { channelId: 'STORE', messageId: cover.id, name: 'cover.png', size: 5 }));
  const f = forumRoom('F10');
  await post(f, 'addon');
  const file = f.made[0].opts.message.files[0];
  assert.equal(file.attachment, 'https://cdn.example/cover.png');
});

test('deleting a category forgets its posts', async () => {
  const f = forumRoom('F11');
  const r = await post(f, 'addon_plus');
  inG(() => db.deleteProduct(r.product.id));
  inG(() => CAT.remove('addon_plus'));
  inG(() => forum.forgetCategory('addon_plus'));
  assert.equal(inG(() => db.getSettings().forumPosts).F11.addon_plus, undefined);
});

test('a normal text room still works the old way', async () => {
  const ch = textRoom('TXT');
  const r = await post(ch, 'skin');
  assert.equal(r.product.post.channelId, 'TXT');
});

test("a member looking at a product card does not reopen an archived post", async () => {
  const f = forumRoom('F12');
  const r = await post(f, 'skin', 'Look');
  const th = f.made[0].thread;
  th.archived = true;
  await inG(() => shop.productCard(client, r.product.id, guild, 'th'));
  assert.equal(th.archived, true);
  assert.equal(th.woken || 0, 0);
});

// ---------- 2.7.1: the product forum of a server, private rooms, moving a post ----------
const admin = require('../src/features/admin.js');

test("a product is refused in the bot's own file room (customers can't see it)", async () => {
  inG(() => db.updateSettings({ storageChannelId: 'STORE' }));
  const r = await post(store, 'skin', 'Hidden');
  assert.equal(r.errorKey, 'shop.err.privateRoom');
  assert.equal(inG(() => db.listProducts().some(p => p.name === 'Hidden')), false);
});

test('the bot can make the product forum: members can look but not post, and it is remembered', async () => {
  let asked = null;
  me.permissions = { has: () => true };
  guild.roles = { everyone: { id: 'G' } };
  guild.channels = { create: async opts => { asked = opts; return forumRoom('NEWF'); } };
  const r = await inG(() => forum.createProductForum(guild));
  assert.equal(r.channel.id, 'NEWF', JSON.stringify(r));
  assert.equal(asked.type, ChannelType.GuildForum);
  const everyone = asked.permissionOverwrites.find(o => o.id === 'G');
  const { PermissionFlagsBits: F } = require('discord.js');
  assert.ok(everyone.deny.includes(F.SendMessages) && everyone.deny.includes(F.SendMessagesInThreads), 'members cannot post');
  assert.ok(!(everyone.deny || []).includes(F.ViewChannel), 'members can look');
  assert.equal(inG(() => db.getSettings().productForumId), 'NEWF');
});

test('making the product forum: no Manage Channels, or Discord says no, gives a clear refusal', async () => {
  me.permissions = { has: () => false };
  assert.equal((await inG(() => forum.createProductForum(guild))).errorKey, 'fo.err.noManage');
  me.permissions = { has: () => true };
  guild.channels = { create: async () => { throw new Error('Cannot create a forum here'); } };
  const r = await inG(() => forum.createProductForum(guild));
  assert.equal(r.errorKey, 'fo.err.make');
  assert.match(r.vars.err, /Cannot create/);
});

test('the product forum room setting only takes a forum room', async () => {
  const txt = textRoom('TXT2');
  const no = await inG(() => admin.setRoom(client, guild, 'productForumId', txt));
  assert.equal(no.errorKey, 'fo.err.notForum');
  const f = forumRoom('F13');
  const ok = await inG(() => admin.setRoom(client, guild, 'productForumId', f));
  assert.ok(ok.ok, JSON.stringify(ok));
  assert.equal(inG(() => db.getSettings().productForumId), 'F13');
});

test('a product posted in a normal room moves into the forum post of its category, pictures and all', async () => {
  const ch = textRoom('TXT3');
  const pics = [{ url: 'https://cdn.example/a.png', name: 'a.png', size: 10, contentType: 'image/png' }];
  const r = await inG(() => shop.createAndPost(client, {
    userId: 'u', guild, channel: ch, fields: { name: 'Mover', price: 5, category: 'skin', mode: 'repeat', description: 'd' },
    link: 'https://x.y/f', previews: pics, lang: 'th'
  }));
  const oldId = r.product.post.messageId;
  const f = forumRoom('F14');
  const m = await inG(() => shop.movePost(client, 'u', r.product.id, f));
  assert.ok(m.product, JSON.stringify(m));
  const th = f.made[0].thread;
  assert.equal(m.product.post.channelId, th.id);
  const sent = th.got[1];
  assert.deepEqual(sent.files.map(x => x.name), ['preview1.png'], 'the preview picture comes along');
  assert.equal(sent.files[0].attachment, `https://cdn.example/TXT3/1/preview1.png`);
  await assert.rejects(ch.messages.fetch(oldId), 'the old message is gone');
  const again = await inG(() => shop.movePost(client, 'u', r.product.id, f));
  assert.equal(again.errorKey, 'shop.err.alreadyThere');
});

test("moving a product whose old message was deleted still posts it (without the old pictures)", async () => {
  const ch = textRoom('TXT4');
  const pics = [{ url: 'https://cdn.example/b.png', name: 'b.png', size: 10, contentType: 'image/png' }];
  const r = await inG(() => shop.createAndPost(client, {
    userId: 'u', guild, channel: ch, fields: { name: 'Lost', price: 5, category: 'model', mode: 'repeat', description: 'd' },
    link: 'https://x.y/f', previews: pics, lang: 'th'
  }));
  const msg = await ch.messages.fetch(r.product.post.messageId);
  await msg.delete();
  const f = forumRoom('F15');
  const m = await inG(() => shop.movePost(client, 'u', r.product.id, f));
  assert.ok(m.product, JSON.stringify(m));
  assert.deepEqual(m.product.previews, []);
});

test('a product cannot be moved into a private room', async () => {
  const ch = textRoom('TXT5');
  const r = await post(ch, 'skin', 'Stay');
  const m = await inG(() => shop.movePost(client, 'u', r.product.id, store));
  assert.equal(m.errorKey, 'shop.err.privateRoom');
});

test('/โพสต์งาน with no room goes into the product forum when one is set, else into this room', async () => {
  const here = textRoom('HERE');
  const ask = () => {
    const i = {
      options: {
        getString: n => ({ ชื่อ: 'Slash item', หมวด: 'skin', แบบขาย: 'repeat', ลิงก์ไฟล์: 'https://x.y/f' }[n] || null),
        getInteger: () => 5, getChannel: () => null, getAttachment: () => null
      },
      client, guild, guildId: 'G', channel: here, user: { id: 'u' }, locale: 'th',
      deferReply: async () => {}, editReply: async p => { i.out = p; }
    };
    return i;
  };
  const f = forumRoom('F16');
  inG(() => db.updateSettings({ productForumId: 'F16' }));
  await inG(() => shop.postProduct(ask()));
  assert.equal(f.made.length, 1, 'went into the forum');
  assert.equal(here.got.length, 0);
  inG(() => db.updateSettings({ productForumId: null }));
  await inG(() => shop.postProduct(ask()));
  assert.equal(here.got.length, 1, 'no forum set: this room');
});

test('making the product forum asks Discord only for rights the bot itself has', async () => {
  const { PermissionFlagsBits: F } = require('discord.js');
  const has = new Set([F.ManageChannels, F.ViewChannel, F.SendMessages, F.EmbedLinks, F.AttachFiles]);
  me.permissions = { has: p => has.has(p) };
  let asked = null;
  guild.channels = { create: async opts => { asked = opts; return forumRoom('NEWF2'); } };
  await inG(() => forum.createProductForum(guild));
  const used = asked.permissionOverwrites.flatMap(o => [...(o.allow || []), ...(o.deny || [])]);
  assert.ok(used.every(p => has.has(p)), 'every right in the overwrites is one the bot has');
  me.permissions = { has: () => true };
});

// ---------- 2.7.2: every product of this server into the product forum at once ----------
test('moving all products into the forum: products in normal rooms of this server go, the rest stay', async () => {
  const room = textRoom('BULK');
  const a = await post(room, 'skin', 'Bulk A');
  const b = await post(room, 'model', 'Bulk B');
  const gone = await post(room, 'skin', 'Bulk Gone');
  await (await room.messages.fetch(gone.product.post.messageId)).delete();
  const elsewhere = await post(textRoom('OTHERG', { guildId: 'H' }), 'skin', 'Bulk Elsewhere');
  const f = forumRoom('F20');
  const r = await inG(() => shop.moveAllToForum(client, 'u', guild, f, { pause: 0 }));
  assert.ok(r.moved.includes(a.product.id) && r.moved.includes(b.product.id), JSON.stringify(r));
  const placeOf = id => all.get(db.getProduct(id).post.channelId);
  assert.equal(placeOf(a.product.id).parentId, 'F20');
  assert.equal(placeOf(b.product.id).parentId, 'F20');
  assert.notEqual(placeOf(a.product.id).id, placeOf(b.product.id).id, 'one post per category');
  assert.equal(db.getProduct(gone.product.id).post.channelId, 'BULK', 'a card deleted by hand is not posted again');
  assert.equal(db.getProduct(elsewhere.product.id).post.channelId, 'OTHERG', 'a post in another server stays');
  const again = await inG(() => shop.moveAllToForum(client, 'u', guild, f, { pause: 0 }));
  assert.deepEqual(again.moved, [], 'products already in the forum are not moved again');
});

// ---------- 2.7.2: the private file copy in the file room is not taken for the sale post ----------
const skinFile = name => ({ url: `https://cdn.example/${name}`, name, size: 100 });

test('the private file copy names its product and links to the sale post', async () => {
  const f = forumRoom('F22');
  const r = await inG(() => shop.createAndPost(client, {
    userId: 'u', guild, channel: f, fields: { name: 'Skin X', price: 5, category: 'skin', mode: 'repeat', description: 'd' },
    fileAtt: skinFile('skin-x.png'), lang: 'th'
  }));
  assert.ok(r.product, JSON.stringify(r));
  const kept = await store.messages.fetch(r.product.file.messageId);
  assert.ok(kept.payload.content.includes(r.product.id), 'names the product code');
  assert.ok(kept.payload.content.includes(r.url), 'links to the sale post');
  const room = textRoom('BACK22');
  const moved = await inG(() => shop.movePost(client, 'u', r.product.id, room));
  assert.ok(kept.payload.content.includes(moved.url), 'the link follows the post when it moves');
  const edited = await inG(() => shop.editProduct(client, 'u', r.product.id, {}, { fileAtt: skinFile('skin-x2.png') }));
  const kept2 = await store.messages.fetch(edited.product.file.messageId);
  assert.ok(kept2.payload.content.includes(moved.url), 'a new file copy links to the post too');
});

test('a sale post that fails leaves no file copy behind in the file room', async () => {
  const broken = textRoom('BROKE', { send: async () => { throw new Error('Missing Access'); } });
  const r = await inG(() => shop.createAndPost(client, {
    userId: 'u', guild, channel: broken, fields: { name: 'Skin Y', price: 5, category: 'skin', mode: 'repeat', description: 'd' },
    fileAtt: skinFile('skin-y.png'), lang: 'th'
  }));
  assert.equal(r.errorKey, 'shop.err.postFail');
  await assert.rejects(store.messages.fetch(`STORE-${store.got.length}`), 'the file copy is removed');
});

// ---------- 2.7.3: the file room as a private forum ----------
const T = require('../src/theme.js');
const I2 = require('../src/i18n.js');
const ttt = (k, v) => I2.t(k, v, 'th');

test('with a forum as the file room: product files go in one post per category, other files in one shop post', async () => {
  const sf = forumRoom('SF1');
  inG(() => db.updateSettings({ storageChannelId: 'SF1' }));
  const sale = forumRoom('F30');
  const mk = (name, category) => inG(() => shop.createAndPost(client, {
    userId: 'u', guild, channel: sale, fields: { name, price: 5, category, mode: 'repeat', description: 'd' }, fileAtt: skinFile(`${name}.png`), lang: 'th'
  }));
  const a = await mk('Store A', 'skin');
  const b = await mk('Store B', 'skin');
  const c = await mk('Store C', 'model');
  const threadOf = ref => all.get(ref.channelId);
  assert.equal(threadOf(a.product.file).parentId, 'SF1', 'the file is in a post of the file forum');
  assert.equal(threadOf(a.product.file).name, ttt('fo.store.cat', { cat: CAT.label('skin', 'th') }));
  assert.equal(a.product.file.channelId, b.product.file.channelId, 'same category, same post');
  assert.notEqual(a.product.file.channelId, c.product.file.channelId, 'another category, another post');
  const qr = await inG(() => T.storeAttachment(client, skinFile('qr.png'), 'QR', 'u'));
  assert.equal(threadOf(qr).parentId, 'SF1');
  assert.equal(threadOf(qr).name, ttt('fo.store.shop'));
  assert.ok(await T.storedUrl(client, a.product.file), 'the file can be fetched again for a buyer');
  inG(() => db.updateSettings({ storageChannelId: 'STORE' }));
});

function oldStoreRoom(id) {
  const room = textRoom(id, { name: ttt('rm.name.storageChannelId'), parentId: 'CATS' });
  room.delete = async () => { room.deleted = true; all.delete(id); };
  room.setName = async v => { room.name = v; return room; };
  return room;
}

test('switching the file room to a forum moves every kept file in, fixes every reference, and removes the emptied room', async () => {
  const storage = require('../src/features/storage.js');
  const old = oldStoreRoom('OLDST');
  inG(() => db.updateSettings({ storageChannelId: 'OLDST' }));
  const sale = textRoom('SALEB');
  const p = await inG(() => shop.createAndPost(client, {
    userId: 'u', guild, channel: sale, fields: { name: 'Moved File', price: 5, category: 'skin', mode: 'repeat', description: 'd' }, fileAtt: skinFile('moved.png'), lang: 'th'
  }));
  const qr = await inG(() => T.storeAttachment(client, skinFile('bank-qr.png'), 'QR', 'u'));
  const banner = await inG(() => T.storeAttachment(client, skinFile('banner.png'), 'banner', 'u'));
  inG(() => db.updateSettings({ payMethods: [{ name: 'Bank', detail: null, file: qr }], panelImages: { shop: banner } }));
  context.run('H', () => db.updateSettings({ payMethods: [{ name: 'Bank', detail: null, file: qr }] })); // copied to another server by the 2.6 upgrade
  me.permissions = { has: () => true };
  guild.roles = { everyone: { id: 'G' } };
  let asked = null;
  guild.channels = { create: async opts => { asked = opts; return forumRoom('NEWSF'); } };
  const r = await inG(() => storage.switchToForum(client, guild, 'u', { pause: 0 }));
  assert.equal(r.channel && r.channel.id, 'NEWSF', JSON.stringify(r));
  assert.equal(asked.type, ChannelType.GuildForum);
  const { PermissionFlagsBits: F } = require('discord.js');
  assert.ok(asked.permissionOverwrites.find(o => o.id === 'G').deny.includes(F.ViewChannel), 'customers cannot see it');
  assert.equal(asked.parent, 'CATS', 'it goes where the old file room was');
  assert.equal(inG(() => db.getSettings().storageChannelId), 'NEWSF');
  assert.equal(r.moved, 3);
  const inForum = ref => all.get(ref.channelId) && all.get(ref.channelId).parentId === 'NEWSF';
  const file = db.getProduct(p.product.id).file;
  assert.ok(inForum(file), 'product file moved');
  assert.ok(await T.storedUrl(client, file));
  assert.ok(inForum(inG(() => db.getSettings().payMethods[0].file)), 'QR moved');
  assert.ok(inForum(inG(() => db.getSettings().panelImages.shop)), 'panel picture moved');
  assert.ok(inForum(context.run('H', () => db.getSettings('H').payMethods[0].file)), 'the copy in another server follows');
  assert.ok(old.deleted, 'the old room had nothing else, so it is removed');
  const again = await inG(() => storage.switchToForum(client, guild, 'u', { pause: 0 }));
  assert.equal(again.errorKey, 'st.err.already');
  inG(() => db.updateSettings({ storageChannelId: 'STORE', payMethods: [], panelImages: {} }));
});

test('switching the file room: messages the bot does not know stay, and the old room is kept and renamed', async () => {
  const storage = require('../src/features/storage.js');
  const old = oldStoreRoom('OLDST2');
  inG(() => db.updateSettings({ storageChannelId: 'OLDST2' }));
  await old.send({ content: 'a note someone left' });
  const qr = await inG(() => T.storeAttachment(client, skinFile('qr2.png'), 'QR', 'u'));
  inG(() => db.updateSettings({ payMethods: [{ name: 'Bank2', detail: null, file: qr }] }));
  guild.channels = { create: async () => forumRoom('NEWSF2') };
  const r = await inG(() => storage.switchToForum(client, guild, 'u', { pause: 0 }));
  assert.equal(r.moved, 1);
  assert.ok(!old.deleted, 'kept: it still has a message');
  assert.equal(old.name, ttt('rm.name.storageOld'));
  assert.ok(r.oldLeft);
  inG(() => db.updateSettings({ storageChannelId: 'STORE', payMethods: [] }));
});
