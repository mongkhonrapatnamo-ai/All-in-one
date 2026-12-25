// /สร้างห้องร้าน: the bot creates its private staff rooms itself and remembers them,
// so nobody has to copy channel IDs. Only missing rooms are made; rooms that exist are used again (2.7.2).
// 2.6: also the bot-command room, where the control-panel button is pinned.
const { ChannelType, PermissionFlagsBits, PermissionsBitField, OverwriteType } = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');
const S = require('../syslog.js');
const I = require('../i18n.js');
const P = require('../perms.js');

// settings keys of the rooms; names and topics come from locales (rm.name.<key> / rm.topic.<key>) in the shop language
const ROOM_KEYS = ['logChannelId', 'systemLogChannelId', 'reviewChannelId', 'orderChannelId', 'storageChannelId', 'backupChannelId', 'commandChannelId'];
const roomInfo = (key, lang) => ({ key, name: I.t('rm.name.' + key, null, lang), topic: I.t('rm.topic.' + key, null, lang) });
const ROOMS = ROOM_KEYS.map(k => roomInfo(k, 'th'));
const st = (k, v) => I.t(k, v, I.shopLang());

const BOT_ALLOW = [
  PermissionFlagsBits.ViewChannel, PermissionFlagsBits.SendMessages, PermissionFlagsBits.EmbedLinks,
  PermissionFlagsBits.AttachFiles, PermissionFlagsBits.ReadMessageHistory
];
const STAFF_ALLOW = [PermissionFlagsBits.ViewChannel, PermissionFlagsBits.SendMessages, PermissionFlagsBits.ReadMessageHistory];

async function existing(guild, id) {
  if (!id) return null;
  return guild.channels.fetch(id).catch(() => null);
}

// the category the rooms already set are in, so a room added later joins them
async function currentCategory(guild, s) {
  for (const k of ROOM_KEYS) {
    const ch = await existing(guild, s[k]);
    const parent = ch && ch.parentId ? await existing(guild, ch.parentId) : null;
    if (parent) return parent;
  }
  return null;
}

// the bot-command room also lets in the person who made it and the OWNER_IDS people who are in this server
async function commandRoomPeople(guild, userId) {
  const ids = [...new Set([userId, ...P.ownerIds()])].filter(Boolean);
  const inServer = [];
  for (const id of ids) {
    if (id === userId || await guild.members.fetch(id).then(Boolean, () => false)) inServer.push(id);
  }
  return inServer.map(id => ({ id, type: OverwriteType.Member, allow: STAFF_ALLOW }));
}

// the control-panel button, posted and pinned in the bot-command room. true when the pin worked
async function postPanelButton(ch, lang) {
  const msg = await ch.send(require('./panel.js').pinnedMessage(lang));
  try { await msg.pin(); return true; } catch { return false; }
}

// ---------- 2.7.2: no duplicate rooms ----------
// The names a bot room can have (both languages, this server's wording and the file's), so rooms made earlier are found.
const namesOf = key => new Set(I.LANGS.flatMap(l => [I.t('rm.name.' + key, null, l), I.fileText('rm.name.' + key, l)]).filter(Boolean));
const channelsOf = guild => [...guild.channels.cache.values()];
const isText = c => c && c.type === ChannelType.GuildText;
const age = c => Number(c.createdTimestamp || 0);
// categories that hold the bot's rooms: at least 3 channels named like them (a public "bot commands" room elsewhere is not one)
function botCategories(guild) {
  const all = ROOM_KEYS.map(namesOf);
  const count = new Map();
  for (const c of channelsOf(guild)) {
    if (isText(c) && c.parentId && all.some(n => n.has(c.name))) count.set(c.parentId, (count.get(c.parentId) || 0) + 1);
  }
  return new Set([...count].filter(([, n]) => n >= 3).map(([id]) => id));
}
// rooms whose messages are only the bot's own notes (online, errors, the panel button). In the others every message
// is the shop's record (sales and top-ups, files, backups, slips, orders), so a copy holding any message is kept.
const NOTE_ROOMS = ['systemLogChannelId', 'commandChannelId'];
// a copy may be deleted only when nothing in it matters: no message at all, or only the bot's notes in a note room
async function isEmptyCopy(ch, key, botId) {
  try {
    const msgs = [...(await ch.messages.fetch({ limit: 50 })).values()];
    if (!msgs.length) return true;
    return NOTE_ROOMS.includes(key) && msgs.length < 50 && msgs.every(m => m.author && m.author.id === botId);
  } catch {
    return false;
  }
}
// PermissionOverwriteOptions for permissionOverwrites.edit: allowed flags true, denied flags false
function overwriteOptions(o) {
  const out = {};
  for (const name of new PermissionsBitField(o.allow || []).toArray()) out[name] = true;
  for (const name of new PermissionsBitField(o.deny || []).toArray()) out[name] = false;
  return out;
}

// core (slash command and control panel). Answers { errorKey } when the bot can't make channels, else
// { made, failed, removed, leftover, fixed, forumAgain, forumNew, pinFailed }.
// 2.7.2: rooms that exist are used again, never made twice. When an earlier "make all new" left copies, the oldest room
// (the one with the history) is used and copies with nothing in them are deleted; copies that hold something stay and
// are listed. A room the owner picked by hand (another name, outside the bot's category) is left alone.
// redo = also set the name, topic, category and rights of the existing bot rooms again. The product forum is made
// too (or a forum the bot made before is used again).
async function createRoomsIn(guild, userId, { redo = false, tag = userId } = {}) {
  const sl = I.shopLang();
  const me = guild.members.me;
  if (!me.permissions.has(PermissionFlagsBits.ManageChannels)) return { errorKey: 'rm.noManage' };

  const s = db.getSettings(guild.id);
  const staffRoles = Object.keys(s.staffRoles || {}).filter(id => guild.roles.cache.has(id));
  const overwrites = [
    { id: guild.roles.everyone.id, type: OverwriteType.Role, deny: [PermissionFlagsBits.ViewChannel] },
    { id: me.id, type: OverwriteType.Member, allow: BOT_ALLOW },
    ...staffRoles.map(id => ({ id, type: OverwriteType.Role, allow: STAFF_ALLOW }))
  ];
  const forum = require('./forum.js');
  const out = { made: [], failed: [], removed: [], leftover: [], fixed: 0, forumAgain: null, forumNew: null, pinFailed: false };
  const patch = {};
  const reason = st('rm.reason', { tag });

  // 1. the room of each kind: the one set, or the oldest bot room of that name; empty copies go
  const cats = botCategories(guild);
  const keep = {};
  const byHand = new Set();
  const copyCats = new Set();
  for (const key of ROOM_KEYS) {
    const names = namesOf(key);
    const set = await existing(guild, s[key]);
    // a set room outside the bot's categories stays the set room: picked by hand (another name), or moved out on purpose.
    // 2.7.3: so does a file room that is a forum (the old text file room next to it is left alone)
    if (set && (forum.isForum(set) || !cats.has(set.parentId))) { keep[key] = set; if (!names.has(set.name)) byHand.add(key); continue; }
    const same = channelsOf(guild).filter(c => isText(c) && names.has(c.name) && cats.has(c.parentId));
    const found = [...new Map([...(set ? [set] : []), ...same].map(c => [c.id, c])).values()].sort((a, b) => age(a) - age(b));
    if (!found.length) continue;
    const [first, ...copies] = found;
    keep[key] = first;
    if (first.id !== s[key]) patch[key] = first.id;
    for (const c of copies) {
      if (await isEmptyCopy(c, key, me.id)) {
        try {
          await c.delete(reason);
          out.removed.push(c.name);
          if (c.parentId && cats.has(c.parentId)) copyCats.add(c.parentId);
        } catch (err) {
          out.leftover.push(`<#${c.id}>`);
        }
      } else {
        out.leftover.push(`<#${c.id}>`);
      }
    }
  }
  // the switch back to the old rooms is saved now, so it holds even if making a room below fails
  if (Object.keys(patch).length) db.updateSettings(patch, guild.id);
  // a category of copies that is now empty goes too
  for (const id of copyCats) {
    const cat = await existing(guild, id);
    if (cat && !channelsOf(guild).some(c => c.parentId === id)) await cat.delete(reason).catch(() => {});
  }

  // 2. the category: the one the kept bot rooms are in, else a new one when a room has to be made
  const todo = ROOM_KEYS.filter(k => !keep[k]).map(k => roomInfo(k, sl));
  const keptCat = Object.entries(keep).filter(([k]) => !byHand.has(k)).map(([, c]) => c.parentId).find(id => id && cats.has(id));
  let category = keptCat ? await existing(guild, keptCat) : await currentCategory(guild, { ...s, ...patch });
  if (!category && todo.length) {
    try {
      category = await guild.channels.create({
        name: st('rm.category', { brand: T.brand() }).slice(0, 100),
        type: ChannelType.GuildCategory,
        permissionOverwrites: overwrites,
        reason
      });
    } catch (err) {
      S.error(st('rm.catFailLog'), `${err.message}`);
      return { errorKey: 'rm.catFail', vars: { err: err.message } };
    }
  }

  // 3. missing rooms are made
  let commandRoom = null;
  for (const r of todo) {
    try {
      const extra = r.key === 'commandChannelId' ? await commandRoomPeople(guild, userId) : [];
      // 2.7.3: the file room is a private forum (files in posts by category); a text room when Discord says no
      const asForum = r.key === 'storageChannelId' ? (await forum.createStorageForum(guild, { parent: category.id, reason })).channel : null;
      const ch = asForum || await guild.channels.create({
        name: r.name, type: ChannelType.GuildText, parent: category.id, topic: r.topic,
        permissionOverwrites: [...overwrites, ...extra], reason
      });
      patch[r.key] = ch.id;
      out.made.push(`<#${ch.id}> ${r.topic}`);
      if (r.key === 'commandChannelId') commandRoom = ch;
    } catch (err) {
      out.failed.push(`${r.name}: ${err.message}`);
    }
  }

  // 4. redo: the existing bot rooms get their name, topic, category and rights again (other rights stay)
  if (redo) {
    for (const key of ROOM_KEYS) {
      const ch = keep[key];
      if (!ch || byHand.has(key)) continue;
      const r = roomInfo(key, sl);
      try {
        if (ch.name !== r.name) await ch.setName(r.name, reason);
        if ((ch.topic || '') !== r.topic) await ch.setTopic(r.topic, reason);
        if (category && ch.parentId !== category.id) await ch.setParent(category.id, { lockPermissions: false, reason });
        const extra = key === 'commandChannelId' ? await commandRoomPeople(guild, userId) : [];
        for (const o of [...overwrites, ...extra]) await ch.permissionOverwrites.edit(o.id, overwriteOptions(o), { type: o.type, reason });
        out.fixed++;
      } catch (err) {
        out.failed.push(`${ch.name}: ${err.message}`);
      }
    }
  }
  if (Object.keys(patch).length) db.updateSettings(patch, guild.id);

  // 5. the product forum: the one set, else a forum the bot made before (same name), else a new one
  if (!forum.isForum(await existing(guild, s.productForumId))) {
    const names = new Set(I.LANGS.flatMap(l => [I.t('fo.room.name', null, l), I.fileText('fo.room.name', l)]).filter(Boolean));
    const again = channelsOf(guild).filter(c => forum.isForum(c) && names.has(c.name)).sort((a, b) => age(a) - age(b))[0];
    if (again) {
      db.updateSettings({ productForumId: again.id }, guild.id);
      out.forumAgain = again.id;
    } else {
      const f = await forum.createProductForum(guild);
      if (f.channel) { out.made.push(`<#${f.channel.id}> ${st('se.fForum')}`); out.forumNew = f.channel.id; }
      else out.failed.push(`${st('se.fForum')}: ${st(f.errorKey, f.vars || undefined)}`);
    }
  }

  if (commandRoom) {
    try { out.pinFailed = !(await postPanelButton(commandRoom, sl)); } catch { out.pinFailed = true; }
  }
  if (out.made.length || out.removed.length || out.fixed || out.failed.length) {
    S.ok(st('rm.logTitle'), st('rm.logDesc2', {
      id: userId, n: out.made.length, removed: out.removed.length, fixed: out.fixed,
      failed: out.failed.length ? st('rm.logFailed', { list: out.failed.join(', ') }) : ''
    }));
  }
  return out;
}

// the answer to show, in the language of the person who asked
function roomsAnswer(r, tt) {
  if (r.errorKey) return tt(r.errorKey, r.vars || undefined);
  const removed = r.removed || [];
  const leftover = r.leftover || [];
  if (!r.made.length && !r.failed.length && !removed.length && !leftover.length && !r.fixed && !r.forumAgain) return tt('rm.allSet');
  const parts = [];
  if (r.made.length) parts.push(tt('rm.done', { n: r.made.length, list: r.made.join('\n') }));
  if (r.forumAgain) parts.push(tt('rm.forumAgain', { ch: r.forumAgain }));
  if (r.fixed) parts.push(tt('rm.fixed', { n: r.fixed }));
  if (removed.length) parts.push(tt('rm.removedHead', { n: removed.length }));
  if (leftover.length) parts.push(tt('rm.leftover', { list: leftover.join(' ') }));
  return parts.join('\n\n') +
    (r.failed.length ? tt('rm.doneFailed', { list: r.failed.join('\n') }) : '') +
    (r.pinFailed ? tt('rm.pinFail') : '') +
    (r.made.length ? tt('rm.doneNote') : '') +
    (r.forumAgain || r.forumNew ? '\n' + tt('rm.moveHint') : '');
}

// 2.7.3: every room the bot set up (staff rooms, file room, product forum) goes into one category the owner picks.
// Each room keeps its own rights (lockPermissions: false), so staff rooms stay hidden and the product forum stays
// open to members whatever the category allows. A bot category left empty is removed.
// Answers { moved: [mentions], already, failed: [text], catRemoved } or { errorKey }.
async function moveRoomsTo(guild, category, userId) {
  if (!category || category.type !== ChannelType.GuildCategory) return { errorKey: 'rm.notCategory' };
  if (!guild.members.me.permissions.has(PermissionFlagsBits.ManageChannels)) return { errorKey: 'rm.noManage' };
  const s = db.getSettings(guild.id);
  const reason = st('rm.reasonMove', { id: userId });
  const out = { moved: [], already: 0, failed: [], catRemoved: false };
  const left = new Set();
  for (const key of [...ROOM_KEYS, 'productForumId']) {
    const ch = await existing(guild, s[key]);
    if (!ch) continue;
    if (ch.parentId === category.id) { out.already++; continue; }
    const from = ch.parentId;
    try {
      await ch.setParent(category.id, { lockPermissions: false, reason });
      out.moved.push(`<#${ch.id}>`);
      if (from) left.add(from);
    } catch (err) {
      out.failed.push(`<#${ch.id}>: ${err.message}`);
    }
  }
  const botCat = st('rm.category', { brand: T.brand() }).slice(0, 100);
  for (const id of left) {
    const cat = await existing(guild, id);
    if (cat && cat.name === botCat && !channelsOf(guild).some(c => c.parentId === id)) {
      out.catRemoved = await cat.delete(reason).then(() => true, () => false) || out.catRemoved;
    }
  }
  if (out.moved.length) S.ok(st('rm.logTitle'), st('rm.logMoved', { id: userId, n: out.moved.length, cat: category.name }));
  return out;
}

async function createRooms(i) {
  const tt = I.tr(i);
  const redo = i.options.getBoolean('ตั้งห้องเดิมใหม่') === true;
  if (!i.guild.members.me.permissions.has(PermissionFlagsBits.ManageChannels)) {
    return i.reply({ content: tt('rm.noManage'), flags: T.EPHEMERAL });
  }
  await i.deferReply({ flags: T.EPHEMERAL });
  const r = await createRoomsIn(i.guild, i.user.id, { redo, tag: i.user.tag });
  return i.editReply(roomsAnswer(r, tt));
}

module.exports = { createRooms, createRoomsIn, moveRoomsTo, roomsAnswer, postPanelButton, ROOMS, ROOM_KEYS };
