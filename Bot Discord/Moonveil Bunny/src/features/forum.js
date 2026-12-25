// 2.7: products in a forum room, one post per category. The post is made the first time a product of that category
// goes into that forum; each server remembers its posts (settings.forumPosts = { forumId: { categoryKey: threadId } }).
// A post deleted by hand is made again. Discord won't edit anything in an archived post, so the bot wakes it first.
const { ChannelType, ChannelFlags, AttachmentBuilder, PermissionFlagsBits: F, OverwriteType } = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');
const I = require('../i18n.js');
const CAT = require('../categories.js');

const refuse = (errorKey, vars = null) => ({ errorKey, vars });
const sl = () => I.shopLang();
const isForum = ch => !!ch && ch.type === ChannelType.GuildForum;
// what the bot needs in a forum: make posts, write in them, embeds and pictures
const FORUM_PERMS = ['ViewChannel', 'SendMessages', 'SendMessagesInThreads', 'EmbedLinks', 'AttachFiles'];

const postsOf = gid => db.getSettings(gid).forumPosts || {};
function remember(gid, forumId, key, threadId) {
  const all = postsOf(gid);
  const forum = { ...(all[forumId] || {}) };
  if (threadId) forum[key] = threadId; else delete forum[key];
  db.updateSettings({ forumPosts: { ...all, [forumId]: forum } }, gid);
}

// an archived post takes no edits until it is active again (needs Send Messages in Threads, and the post not locked)
async function wake(thread) {
  if (thread && thread.archived && typeof thread.setArchived === 'function') await thread.setArchived(false).catch(() => {});
  return thread;
}

// the first message of a category post: its name, a line about the shop, and the cover
// (the category's own picture, else the shop banner); the forum list shows that picture
async function header(client, key) {
  const L = sl();
  const name = CAT.label(key, L);
  const c = CAT.get(key);
  const url = c && c.image ? await T.storedUrl(client, c.image) : null;
  const fileName = url ? `cover${T.extOf(c.image.name) || '.png'}` : T.BANNER_NAME;
  const file = url ? new AttachmentBuilder(url, { name: fileName }) : T.bannerFile();
  const e = T.embed().setTitle(name.slice(0, 256))
    .setDescription(I.t('fo.header', { cat: name, brand: T.brand() }, L))
    .setImage(`attachment://${fileName}`);
  return { embeds: [e], files: [file], allowedMentions: { parse: [] } };
}

// the post `key` of `forum` (made now if missing, with this name and first message) → { thread } or a refusal
async function keyedPost(client, guild, forum, key, name, firstMessage) {
  const known = (postsOf(guild.id)[forum.id] || {})[key];
  if (known) {
    const th = await client.channels.fetch(known).catch(() => null);
    if (th && th.parentId === forum.id) return { thread: await wake(th) };
  }
  const same = s => String(s || '').trim().toLowerCase();
  const tag = (forum.availableTags || []).find(t => same(t.name) === same(name));
  const needsTag = !!(forum.flags && typeof forum.flags.has === 'function' && forum.flags.has(ChannelFlags.RequireTag));
  if (needsTag && !tag) return refuse('fo.err.needTag', { ch: forum.id, cat: name });
  let thread;
  try {
    thread = await forum.threads.create({ name, message: await firstMessage(), appliedTags: tag ? [tag.id] : [] });
  } catch (err) {
    console.error('[FORUM] could not make the category post:', err.message);
    return refuse('fo.err.create', { ch: forum.id, err: err.message });
  }
  remember(guild.id, forum.id, key, thread.id);
  return { thread, created: true };
}

// the post of category `key` in the product forum `forum` (made now if missing) → { thread } or a refusal
function categoryThread(client, guild, forum, key) {
  return keyedPost(client, guild, forum, key, CAT.label(key, sl()).slice(0, 100), () => header(client, key));
}

// ---------- 2.7.3: the file room as a private forum ----------
// Product files go in one post per category, every other kept file (payment QR, panel pictures, category covers)
// in one "shop files" post. The posts are remembered like the product forum's (settings.forumPosts).
const SHOP_FILES = '_shop';
const fileKey = key => (key && key !== SHOP_FILES && CAT.has(key) ? key : SHOP_FILES);
const filePostName = key => (key === SHOP_FILES ? I.t('fo.store.shop', null, sl()) : I.t('fo.store.cat', { cat: CAT.label(key, sl()) }, sl())).slice(0, 100);
const filePostHeader = key => ({
  content: (key === SHOP_FILES ? I.t('fo.store.shopHead', null, sl()) : I.t('fo.store.catHead', { cat: CAT.label(key, sl()) }, sl())).slice(0, 2000),
  allowedMentions: { parse: [] }
});
function storageThread(client, guild, forum, key) {
  const k = fileKey(key);
  return keyedPost(client, guild, forum, k, filePostName(k), async () => filePostHeader(k));
}

// after a category is renamed or gets a new cover: every server's post of it gets the new title and header
async function refreshCategoryPosts(client, key) {
  let ok = 0, fail = 0;
  for (const gid of db.guildIds()) {
    const storeId = db.getSettings(gid).storageChannelId;
    for (const [forumId, map] of Object.entries(postsOf(gid))) {
      if (!map[key]) continue;
      const files = forumId === storeId; // 2.7.3: a post of the file forum
      try {
        const th = await client.channels.fetch(map[key]).catch(() => null);
        if (!th) continue; // deleted by hand: made again with the next product
        await wake(th);
        const name = files ? filePostName(key) : CAT.label(key, sl()).slice(0, 100);
        if (th.name !== name) await th.setName(name);
        const first = await th.fetchStarterMessage().catch(() => null);
        if (first) await first.edit(files ? filePostHeader(key) : { ...(await header(client, key)), attachments: [] });
        ok++;
      } catch (err) {
        console.warn('[FORUM] could not update a category post:', err.message);
        fail++;
      }
    }
  }
  return { ok, fail };
}

// a deleted category: the bot stops using its posts (they stay in Discord until deleted by hand)
function forgetCategory(key) {
  for (const gid of db.guildIds()) {
    for (const [forumId, map] of Object.entries(postsOf(gid))) if (map[key]) remember(gid, forumId, key, null);
  }
}

// 2.7.1: the bot makes the server's product forum itself. Members see it as they see other rooms but can't make
// posts or write in them (a clean catalogue; buying is by button). The overwrites only use rights the bot has,
// as Discord refuses an overwrite that grants or denies more. It goes next to the storefront room when there is one.
const BOT_WANTS = [F.ViewChannel, F.SendMessages, F.SendMessagesInThreads, F.EmbedLinks, F.AttachFiles, F.ReadMessageHistory, F.ManageThreads];
// in a forum, Send Messages = make a post; Send Messages in Threads = write inside one
const MEMBERS_DENY = [F.SendMessages, F.SendMessagesInThreads];
async function createProductForum(guild) {
  const me = guild.members.me;
  if (!me || !me.permissions || !me.permissions.has(F.ManageChannels)) return refuse('fo.err.noManage');
  const L = sl();
  const s = db.getSettings(guild.id);
  const frontId = s.storefront && s.storefront.channelId;
  const front = frontId && guild.channels.fetch ? await guild.channels.fetch(frontId).catch(() => null) : null;
  let ch;
  try {
    ch = await guild.channels.create({
      name: I.t('fo.room.name', null, L),
      type: ChannelType.GuildForum,
      topic: I.t('fo.room.topic', { brand: T.brand() }, L).slice(0, 1024),
      ...(front && front.parentId ? { parent: front.parentId } : {}),
      permissionOverwrites: [
        { id: guild.roles.everyone.id, type: OverwriteType.Role, deny: MEMBERS_DENY.filter(p => me.permissions.has(p)) },
        { id: me.id, type: OverwriteType.Member, allow: BOT_WANTS.filter(p => me.permissions.has(p)) }
      ],
      reason: 'Moonveil Bunny: product forum'
    });
  } catch (err) {
    console.error('[FORUM] could not make the product forum:', err.message);
    return refuse('fo.err.make', { err: err.message });
  }
  db.updateSettings({ productForumId: ch.id }, guild.id);
  return { channel: ch };
}

// 2.7.3: the bot makes a private forum for kept files: only the bot and the staff roles see it.
// Not set as the file room here: storage.switchToForum (or /สร้างห้องร้าน) does that.
const FILES_BOT = [F.ViewChannel, F.SendMessages, F.SendMessagesInThreads, F.AttachFiles, F.ReadMessageHistory, F.ManageThreads, F.EmbedLinks];
const FILES_STAFF = [F.ViewChannel, F.ReadMessageHistory];
async function createStorageForum(guild, { parent = null, reason = 'Moonveil Bunny: file room' } = {}) {
  const me = guild.members.me;
  if (!me || !me.permissions || !me.permissions.has(F.ManageChannels)) return refuse('fo.err.noManage');
  const L = sl();
  const has = p => me.permissions.has(p);
  const roles = guild.roles.cache ? Object.keys(db.getSettings(guild.id).staffRoles || {}).filter(id => guild.roles.cache.has(id)) : [];
  let ch;
  try {
    ch = await guild.channels.create({
      name: I.t('rm.name.storageChannelId', null, L),
      type: ChannelType.GuildForum,
      topic: I.t('rm.topic.storageChannelId', null, L).slice(0, 1024),
      ...(parent ? { parent } : {}),
      permissionOverwrites: [
        { id: guild.roles.everyone.id, type: OverwriteType.Role, deny: [F.ViewChannel] },
        { id: me.id, type: OverwriteType.Member, allow: FILES_BOT.filter(has) },
        ...roles.map(id => ({ id, type: OverwriteType.Role, allow: FILES_STAFF.filter(has) }))
      ],
      reason
    });
  } catch (err) {
    console.error('[FORUM] could not make the file forum:', err.message);
    return refuse('fo.err.make', { err: err.message });
  }
  return { channel: ch };
}

// the server's product forum when it is set and still there, else null
async function productForum(client, gid) {
  const id = db.getSettings(gid).productForumId;
  if (!id) return null;
  const ch = await client.channels.fetch(id).catch(() => null);
  return isForum(ch) ? ch : null;
}

module.exports = {
  FORUM_PERMS, isForum, wake, categoryThread, refreshCategoryPosts, forgetCategory, createProductForum, productForum,
  SHOP_FILES, storageThread, createStorageForum
};
