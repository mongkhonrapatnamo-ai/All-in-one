// 2.6 upgrade, once: before 2.6 every setting was shared by all servers the bot is in, so one server's settings
// showed rooms from another. Each room, the storefront and each staff role go to the server they really belong to;
// texts, banners, emoji and payment methods are copied to every server so nothing looks different afterwards.
// A sealed copy of the data is kept first (data/backups, tag before-upgrade).
const db = require('./db.js');

const ROOM_KEYS = ['logChannelId', 'systemLogChannelId', 'storageChannelId', 'backupChannelId', 'reviewChannelId', 'orderChannelId', 'commandChannelId'];
const SHARED_KEYS = ['templates', 'texts', 'panelImages', 'payMethods', 'emojis'];
const copy = v => JSON.parse(JSON.stringify(v));

/**
 * Pure: the old settings block -> { guilds: { serverId: settings }, mainGuildId, dropped }.
 * where.guilds = servers the bot is in, channelGuild = channelId -> serverId, roleGuild = roleId -> serverId
 * (a channel or role missing from those maps no longer exists or can't be seen, and is dropped).
 */
function splitLegacy(settings, { guilds = [], channelGuild = {}, roleGuild = {} } = {}) {
  const s = settings || {};
  const out = {};
  const ensure = id => (out[id] = out[id] || {});
  for (const id of guilds) ensure(id);
  let dropped = 0;
  for (const key of ROOM_KEYS) {
    const ch = s[key];
    if (!ch) continue;
    if (channelGuild[ch]) ensure(channelGuild[ch])[key] = ch;
    else dropped++;
  }
  const front = s.storefront && s.storefront.channelId ? s.storefront : null;
  if (front) {
    if (channelGuild[front.channelId]) ensure(channelGuild[front.channelId]).storefront = copy(front);
    else dropped++;
  }
  for (const [roleId, perms] of Object.entries(s.staffRoles || {})) {
    const gid = roleGuild[roleId];
    if (!gid) { dropped++; continue; }
    const g = ensure(gid);
    g.staffRoles = { ...(g.staffRoles || {}), [roleId]: copy(perms) };
  }
  for (const id of Object.keys(out)) {
    for (const key of SHARED_KEYS) if (s[key] !== undefined && s[key] !== null) out[id][key] = copy(s[key]);
  }
  const known = id => id && Object.prototype.hasOwnProperty.call(out, id);
  const firstRoom = ROOM_KEYS.map(k => channelGuild[s[k]]).find(Boolean);
  const mainGuildId = [
    s.shopGuildId,
    front && channelGuild[front.channelId],
    channelGuild[s.logChannelId],
    firstRoom,
    guilds[0]
  ].find(known) || null;
  return { guilds: out, mainGuildId, dropped };
}

// Runs at start, before any click is handled. Does nothing once the split is done.
async function upgradeGuilds(client) {
  if (!db.needsGuildSplit()) return { done: false };
  const s = db.raw().settings;
  const guilds = [...client.guilds.cache.keys()];
  const channelGuild = {};
  const channelIds = [...ROOM_KEYS.map(k => s[k]), s.storefront && s.storefront.channelId].filter(Boolean);
  for (const id of new Set(channelIds)) {
    const ch = await client.channels.fetch(id).catch(() => null);
    if (ch && ch.guildId) channelGuild[id] = ch.guildId;
  }
  const roleGuild = {};
  for (const roleId of Object.keys(s.staffRoles || {})) {
    for (const g of client.guilds.cache.values()) if (g.roles && g.roles.cache.has(roleId)) roleGuild[roleId] = g.id;
  }
  db.snapshot('before-upgrade');
  const r = splitLegacy(s, { guilds, channelGuild, roleGuild });
  db.applyGuildSplit(r);
  const servers = Object.keys(r.guilds).length;
  console.log(`[UPGRADE] Settings are now kept per server (${servers} server(s))` +
    (r.dropped ? `; ${r.dropped} old room(s) or role(s) no longer exist and were left out` : ''));
  return { done: true, servers, dropped: r.dropped };
}

module.exports = { splitLegacy, upgradeGuilds };
