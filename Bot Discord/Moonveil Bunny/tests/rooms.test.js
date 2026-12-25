// /สร้างห้องร้าน and the panel's "create rooms for me": the staff rooms plus the private bot-command room (2.6)
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { PermissionFlagsBits, OverwriteType } = require('discord.js');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-rooms-')), 'db.json');
process.env.OWNER_IDS = '100000000000000001,100000000000000002';
const db = require('../src/db.js');
const context = require('../src/context.js');
db.applyGuildSplit({ guilds: { G: {} }, mainGuildId: 'G' });
const I = require('../src/i18n.js');
const rooms = require('../src/features/rooms.js');

// a fake server: `canPin` = whether the bot may pin; owner 1 is a member here, owner 2 is not
function server({ canPin = true, noForum = false } = {}) {
  const cache = new Map();
  let n = 0;
  const made = [];
  const guild = {
    id: 'G', name: 'Moonveil',
    members: {
      me: { id: 'BOT', permissions: { has: () => true } },
      fetch: async id => { if (id === '100000000000000001') return { id }; throw new Error('Unknown Member'); }
    },
    roles: { cache: new Map([['RS', { id: 'RS' }]]), everyone: { id: 'G' } },
    channels: {
      cache,
      fetch: async id => cache.get(id) || null,
      create: async opts => {
        if (noForum && opts.type === ChannelType.GuildForum) throw new Error('Forum channels need a Community server');
        const ch = {
          id: `C${++n}`, createdTimestamp: n, name: opts.name, type: opts.type, topic: opts.topic || null, parentId: opts.parent || null,
          overwrites: opts.permissionOverwrites, sent: [], edited: [], deleted: false,
          send: async payload => {
            const msg = { author: { id: 'BOT' }, payload, pinned: false, pin: async () => { if (!canPin) throw new Error('Missing Permissions'); msg.pinned = true; } };
            ch.sent.push(msg);
            return msg;
          },
          // what is in the room: the bot's own messages plus any `ch.others` (people's messages)
          messages: { fetch: async () => new Map([...ch.sent, ...(ch.others || [])].map((m, k) => [String(k), m])) },
          delete: async () => { ch.deleted = true; cache.delete(ch.id); },
          setName: async v => { ch.name = v; return ch; },
          setTopic: async v => { ch.topic = v; return ch; },
          setParent: async (v, o = {}) => { ch.parentId = v; ch.parentOpts = o; return ch; },
          permissionOverwrites: { edit: async (id, perms) => { ch.edited.push({ id, perms }); } }
        };
        cache.set(ch.id, ch);
        made.push(ch);
        return ch;
      }
    }
  };
  return { guild, made };
}
const inG = fn => context.run('G', fn);
const allows = (ow, id, flag) => ow.some(o => o.id === id && (o.allow || []).includes(flag));
const tt = (k, v) => I.t(k, v, 'th');

test('creates the command room hidden from everyone', async () => {
  inG(() => db.updateSettings({ staffRoles: { RS: ['panels'] } }));
  const { guild, made } = server();
  const r = await inG(() => rooms.createRoomsIn(guild, '200000000000000009', { tag: 'someone' }));
  assert.equal(r.failed.length, 0);
  const id = inG(() => db.getSettings().commandChannelId);
  const room = made.find(c => c.id === id);
  assert.ok(room, 'no command room');
  assert.equal(room.name, I.t('rm.name.commandChannelId', null, 'th'));
  const ow = room.overwrites;
  assert.ok(ow.some(o => o.id === 'G' && o.deny.includes(PermissionFlagsBits.ViewChannel)), 'everyone can see it');
  assert.ok(allows(ow, 'BOT', PermissionFlagsBits.ViewChannel));
  assert.ok(allows(ow, 'RS', PermissionFlagsBits.ViewChannel));
  const member = o => o.type === OverwriteType.Member;
  assert.ok(ow.some(o => o.id === '200000000000000009' && member(o)), 'the person who ran it');
  assert.ok(ow.some(o => o.id === '100000000000000001' && member(o)), 'an owner who is in this server');
  assert.ok(!ow.some(o => o.id === '100000000000000002'), 'an owner who is not in this server');
});

test('posts and pins the panel button', async () => {
  inG(() => db.updateSettings({ commandChannelId: null }));
  const { guild, made } = server();
  const r = await inG(() => rooms.createRoomsIn(guild, 'u1'));
  const room = made.find(c => c.id === inG(() => db.getSettings().commandChannelId));
  assert.equal(room.sent.length, 1);
  const ids = room.sent[0].payload.components.flatMap(row => row.toJSON().components.map(c => c.custom_id));
  assert.deepEqual(ids, ['cp:home']);
  assert.equal(room.sent[0].pinned, true);
  assert.ok(!r.pinFailed);
});

test('missing pin permission still creates the room and reports it', async () => {
  inG(() => db.updateSettings({ commandChannelId: null }));
  const { guild, made } = server({ canPin: false });
  const r = await inG(() => rooms.createRoomsIn(guild, 'u1'));
  const room = made.find(c => c.id === inG(() => db.getSettings().commandChannelId));
  assert.ok(room);
  assert.equal(room.sent.length, 1);
  assert.equal(r.pinFailed, true);
  assert.ok(rooms.roomsAnswer(r, tt).includes(tt('rm.pinFail')));
});

test('only missing rooms are created, in the category the other rooms are in', async () => {
  const { guild, made } = server();
  const cat = await guild.channels.create({ name: 'cat', type: 4 });
  const patch = {};
  for (const k of rooms.ROOM_KEYS.filter(k => k !== 'commandChannelId')) {
    const ch = await guild.channels.create({ name: k, type: 0, parent: cat.id });
    patch[k] = ch.id;
  }
  inG(() => db.updateSettings({ ...patch, commandChannelId: null }));
  const pf = await guild.channels.create({ name: 'forum', type: 15 });
  inG(() => db.updateSettings({ productForumId: pf.id }));
  const before = made.length;
  const r = await inG(() => rooms.createRoomsIn(guild, 'u1'));
  assert.equal(made.length, before + 1, 'one new channel, no new category');
  assert.equal(made[made.length - 1].parentId, cat.id);
  assert.equal(r.made.length, 1);
  const again = await inG(() => rooms.createRoomsIn(guild, 'u1'));
  assert.deepEqual([again.made.length, again.failed.length], [0, 0]);
  assert.equal(rooms.roomsAnswer(again, tt), tt('rm.allSet'));
});

// ---------- 2.7.2: no duplicate rooms, and the product forum ----------
const { ChannelType } = require('discord.js');
const catName = () => tt('rm.category', { brand: require('../src/theme.js').brand() });
// a full set of the bot's rooms in its own category, as an earlier /สร้างห้องร้าน made them
async function roomSet(guild) {
  const cat = await guild.channels.create({ name: catName(), type: ChannelType.GuildCategory });
  const ids = {};
  for (const k of rooms.ROOM_KEYS) ids[k] = (await guild.channels.create({ name: tt('rm.name.' + k), type: ChannelType.GuildText, parent: cat.id })).id;
  return { cat, ids };
}
const freshSettings = () => inG(() => db.updateSettings({ ...Object.fromEntries(rooms.ROOM_KEYS.map(k => [k, null])), productForumId: null }));

test('copies made by an earlier "make all new" are cleaned up: the old rooms with history are used again', async () => {
  freshSettings();
  const { guild } = server();
  const old = await roomSet(guild);
  await guild.channels.cache.get(old.ids.storageChannelId).send({ files: ['skin.png'] });
  await guild.channels.cache.get(old.ids.logChannelId).send({ content: 'top-up' });
  const copy = await roomSet(guild);
  await guild.channels.cache.get(copy.ids.systemLogChannelId).send({ content: 'rooms made' });
  await guild.channels.cache.get(copy.ids.commandChannelId).send({ content: 'panel button' });
  inG(() => db.updateSettings(copy.ids));
  const r = await inG(() => rooms.createRoomsIn(guild, 'u1'));
  const now = inG(() => db.getSettings());
  for (const k of rooms.ROOM_KEYS) assert.equal(now[k], old.ids[k], `${k} points at the old room again`);
  for (const id of Object.values(copy.ids)) assert.ok(!guild.channels.cache.has(id), 'the empty copy is deleted');
  assert.ok(!guild.channels.cache.has(copy.cat.id), 'the empty copy category is deleted');
  for (const id of Object.values(old.ids)) assert.ok(guild.channels.cache.has(id), 'old rooms stay');
  assert.equal(r.removed.length, rooms.ROOM_KEYS.length);
  assert.equal(r.made.filter(l => !l.includes(now.productForumId)).length, 0, 'no room made again');
  assert.match(rooms.roomsAnswer(r, tt), new RegExp(tt('rm.removedHead', { n: r.removed.length }).slice(0, 12)));
});

test('a copy that still holds files or people\'s messages is kept and listed', async () => {
  freshSettings();
  const { guild } = server();
  const old = await roomSet(guild);
  const copy = await roomSet(guild);
  await guild.channels.cache.get(copy.ids.storageChannelId).send({ files: ['new.png'] });
  guild.channels.cache.get(copy.ids.logChannelId).others = [{ author: { id: 'someone' } }];
  inG(() => db.updateSettings(copy.ids));
  const r = await inG(() => rooms.createRoomsIn(guild, 'u1'));
  assert.ok(guild.channels.cache.has(copy.ids.storageChannelId), 'a storage copy with a file stays');
  assert.ok(guild.channels.cache.has(copy.ids.logChannelId), 'a copy with someone\'s message stays');
  assert.ok(guild.channels.cache.has(copy.cat.id), 'its category stays while it has rooms');
  assert.equal(inG(() => db.getSettings().storageChannelId), old.ids.storageChannelId);
  assert.equal(r.leftover.length, 2);
  assert.ok(rooms.roomsAnswer(r, tt).includes(`<#${copy.ids.storageChannelId}>`));
});

test('a copy of the alerts room that holds the bot sale notes is kept: those notes are the shop record', async () => {
  freshSettings();
  const { guild } = server();
  const old = await roomSet(guild);
  const copy = await roomSet(guild);
  await guild.channels.cache.get(copy.ids.logChannelId).send({ content: 'sold MV-0001' });
  inG(() => db.updateSettings(copy.ids));
  const r = await inG(() => rooms.createRoomsIn(guild, 'u1'));
  assert.ok(guild.channels.cache.has(copy.ids.logChannelId), 'the copy with sale notes stays');
  assert.ok(r.leftover.includes(`<#${copy.ids.logChannelId}>`));
  assert.equal(inG(() => db.getSettings().logChannelId), old.ids.logChannelId);
});

test('a set room moved out of the bot category stays the set room, and the bot room of that kind is not deleted', async () => {
  freshSettings();
  const { guild } = server();
  const set = await roomSet(guild);
  const moved = await guild.channels.create({ name: tt('rm.name.commandChannelId'), type: ChannelType.GuildText });
  inG(() => db.updateSettings({ ...set.ids, commandChannelId: moved.id }));
  const r = await inG(() => rooms.createRoomsIn(guild, 'u1'));
  assert.equal(inG(() => db.getSettings().commandChannelId), moved.id);
  assert.ok(guild.channels.cache.has(moved.id));
  assert.ok(guild.channels.cache.has(set.ids.commandChannelId));
  assert.equal(r.removed.length, 0);
});

test('a room the owner picked by hand is left alone, even with a bot room of the same kind around', async () => {
  freshSettings();
  const { guild } = server();
  const old = await roomSet(guild);
  const mine = await guild.channels.create({ name: 'my-alerts', type: ChannelType.GuildText });
  inG(() => db.updateSettings({ ...old.ids, logChannelId: mine.id }));
  const r = await inG(() => rooms.createRoomsIn(guild, 'u1'));
  assert.equal(inG(() => db.getSettings().logChannelId), mine.id);
  assert.ok(guild.channels.cache.has(old.ids.logChannelId), 'nothing deleted');
  assert.equal(r.removed.length, 0);
});

test('/สร้างห้องร้าน also makes the product forum, or uses a forum it made before', async () => {
  freshSettings();
  const { guild, made } = server();
  const r = await inG(() => rooms.createRoomsIn(guild, 'u1'));
  const id = inG(() => db.getSettings().productForumId);
  const f = made.find(c => c.id === id);
  assert.equal(f && f.type, ChannelType.GuildForum);
  assert.ok(r.made.some(l => l.includes(`<#${id}>`)));
  assert.ok(rooms.roomsAnswer(r, tt).includes(tt('rm.moveHint')), 'the answer says how to move the products already posted');
  inG(() => db.updateSettings({ productForumId: null }));
  const before = made.length;
  const again = await inG(() => rooms.createRoomsIn(guild, 'u1'));
  assert.ok(rooms.roomsAnswer(again, tt).includes(tt('rm.moveHint')));
  assert.equal(made.length, before, 'nothing new: the forum with the bot\'s name is used again');
  assert.equal(inG(() => db.getSettings().productForumId), id);
});

test('reset existing rooms: names, topics, category and rights are set again, nothing new is made', async () => {
  freshSettings();
  const { guild, made } = server();
  const old = await roomSet(guild);
  const pf = await guild.channels.create({ name: 'forum', type: ChannelType.GuildForum });
  const renamed = guild.channels.cache.get(old.ids.reviewChannelId);
  renamed.name = 'renamed';
  const moved = guild.channels.cache.get(old.ids.orderChannelId);
  moved.parentId = null;
  inG(() => db.updateSettings({ ...old.ids, productForumId: pf.id }));
  const before = made.length;
  const r = await inG(() => rooms.createRoomsIn(guild, 'u1', { redo: true }));
  assert.equal(made.length, before, 'no new channel');
  assert.equal(renamed.name, tt('rm.name.reviewChannelId'));
  assert.equal(moved.parentId, old.cat.id);
  const stray = renamed;
  assert.ok(stray.edited.some(e => e.id === 'G'), 'members are kept out again');
  assert.equal(r.fixed, rooms.ROOM_KEYS.length);
});

// ---------- 2.7.3: the file room as a forum ----------
test('a file room that is a forum stays the file room, next to an older text room of that name', async () => {
  freshSettings();
  const { guild } = server();
  const set = await roomSet(guild);
  const sf = await guild.channels.create({ name: tt('rm.name.storageChannelId'), type: ChannelType.GuildForum, parent: set.cat.id });
  inG(() => db.updateSettings({ ...set.ids, storageChannelId: sf.id }));
  const r = await inG(() => rooms.createRoomsIn(guild, 'u1'));
  assert.equal(inG(() => db.getSettings().storageChannelId), sf.id);
  assert.ok(guild.channels.cache.has(set.ids.storageChannelId), 'the old text room is left alone');
  assert.equal(r.removed.length, 0);
  assert.ok(!r.leftover.some(l => l.includes(sf.id)));
});

test('a new set makes the file room as a private forum', async () => {
  freshSettings();
  const { guild, made } = server();
  await inG(() => rooms.createRoomsIn(guild, 'u1'));
  const sf = made.find(c => c.id === inG(() => db.getSettings().storageChannelId));
  assert.equal(sf.type, ChannelType.GuildForum);
  assert.ok(sf.overwrites.find(o => o.id === 'G').deny.includes(PermissionFlagsBits.ViewChannel), 'customers cannot see it');
});

test('when Discord refuses forums, the file room is made as a text room', async () => {
  freshSettings();
  const { guild, made } = server({ noForum: true });
  await inG(() => rooms.createRoomsIn(guild, 'u1'));
  const sf = made.find(c => c.id === inG(() => db.getSettings().storageChannelId));
  assert.equal(sf.type, ChannelType.GuildText);
});

// ---------- 2.7.3: the bot's rooms into one category ----------
test('every room of the bot moves into the category picked, each keeping its own rights', async () => {
  freshSettings();
  const { guild } = server();
  await inG(() => rooms.createRoomsIn(guild, 'u1'));
  const before = guild.channels.cache.get(inG(() => db.getSettings().logChannelId)).parentId;
  const target = await guild.channels.create({ name: 'Shop', type: ChannelType.GuildCategory });
  const r = await inG(() => rooms.moveRoomsTo(guild, target, 'u1'));
  const s = inG(() => db.getSettings());
  for (const k of [...rooms.ROOM_KEYS, 'productForumId']) {
    const ch = guild.channels.cache.get(s[k]);
    assert.equal(ch.parentId, target.id, `${k} is in the category`);
    assert.equal(ch.parentOpts.lockPermissions, false, `${k} keeps its own rights (customers still cannot see a staff room)`);
  }
  assert.equal(r.moved.length, rooms.ROOM_KEYS.length + 1);
  assert.ok(!guild.channels.cache.has(before), 'the bot category left empty is removed');
  const again = await inG(() => rooms.moveRoomsTo(guild, target, 'u1'));
  assert.equal(again.moved.length, 0);
  assert.equal(again.already, rooms.ROOM_KEYS.length + 1);
});

test('moving the rooms needs Manage Channels, and only takes a category', async () => {
  freshSettings();
  const { guild } = server();
  const room = await guild.channels.create({ name: 'x', type: ChannelType.GuildText });
  assert.equal((await inG(() => rooms.moveRoomsTo(guild, room, 'u1'))).errorKey, 'rm.notCategory');
  guild.members.me.permissions = { has: () => false };
  const cat = await guild.channels.create({ name: 'Shop', type: ChannelType.GuildCategory });
  assert.equal((await inG(() => rooms.moveRoomsTo(guild, cat, 'u1'))).errorKey, 'rm.noManage');
});
