// Buying in DMs.
// ดูสินค้า, คลังของฉัน and buy buttons open their menu in the member's DMs. Menus and notices there disappear
// by themselves 60 s after the last click (the bank QR after 10 min). Receipts and files are sent with sendWork()
// and never disappear; neither does any message with a file, or the answer to a pop-up (top-up / slip result).
// The timers live in memory: after a restart an old menu stays until it is clicked, then disappears 60 s later.
const db = require('./db.js');
const P = require('./perms.js');
const I = require('./i18n.js');
const { EPHEMERAL } = require('./theme.js');

const MENU_MS = 60e3;
const QR_MS = 10 * 60e3;
const MEMBER_TTL = 5 * 60e3;
const KEEP_MAX = 5000;

// clicks in the server that open their menu in DMs instead
const OPEN_IN_DM = /^(shop:home|lib:home|buy:)/;
const opensInDm = customId => OPEN_IN_DM.test(String(customId || ''));

// message.delete() needs the DM channel in memory, which a restart forgets: then the channel is fetched first
async function removeMessage(msg) {
  try {
    return await msg.delete();
  } catch (err) {
    if (!msg.client || !msg.channelId) throw err;
    const ch = await msg.client.channels.fetch(msg.channelId);
    return ch.messages.delete(msg.id);
  }
}

function createExpiry({ setTimer = setTimeout, clearTimer = clearTimeout } = {}) {
  const timers = new Map(); // key -> timer
  const kept = new Set(); // message ids of work: never removed

  function cancel(key) {
    const t = timers.get(key);
    if (t) clearTimer(t);
    timers.delete(key);
  }

  // remove() runs once, `ms` after the last arm() of this key
  function arm(key, remove, ms = MENU_MS) {
    if (!key || kept.has(key)) return false;
    cancel(key);
    const t = setTimer(() => {
      timers.delete(key);
      Promise.resolve().then(remove).catch(() => {});
    }, ms);
    if (t && typeof t.unref === 'function') t.unref();
    timers.set(key, t);
    return true;
  }

  function keep(key) {
    cancel(key);
    kept.add(key);
    if (kept.size > KEEP_MAX) kept.delete(kept.values().next().value);
  }

  // a message with a file is work, whatever it is: it is never removed
  function armMessage(msg, ms = MENU_MS) {
    if (!msg || !msg.id || (msg.attachments && msg.attachments.size > 0)) return false;
    return arm(msg.id, () => removeMessage(msg), ms);
  }

  return { arm, cancel, keep, armMessage, pending: () => timers.size };
}

const expiry = createExpiry();

// receipts and files: sent to the member and kept for good. Returns the message, or null when DMs are closed.
async function sendWork(user, payload, ex = expiry) {
  try {
    const msg = await user.send(payload);
    ex.keep(msg.id);
    return msg;
  } catch {
    return null;
  }
}

// ---------- which server a DM belongs to ----------
const origins = new Map(); // userId -> guildId where they last opened a DM menu

function rememberOrigin(userId, guildId) {
  if (!userId || !guildId) return;
  origins.delete(userId);
  origins.set(userId, guildId);
  if (origins.size > 2000) origins.delete(origins.keys().next().value);
}

// the linked storefront's server, else the server this member opened the menu from, else the bot's only server
function shopGuild(client, userId) {
  const cache = client && client.guilds && client.guilds.cache;
  if (!cache) return null;
  // the server the member last clicked in, else the main server, else the only server
  const from = origins.get(userId);
  if (from && cache.get(from)) return cache.get(from);
  const main = db.mainGuildId();
  if (main && cache.get(main)) return cache.get(main);
  return cache.size === 1 ? cache.values().next().value : null;
}

const memberCache = new Map(); // guildId:userId -> { ok, at }

async function isMember(guild, userId) {
  const key = `${guild.id}:${userId}`;
  const hit = memberCache.get(key);
  if (hit && Date.now() - hit.at < MEMBER_TTL) return hit.ok;
  let ok;
  try {
    await guild.members.fetch(userId);
    ok = true;
  } catch (err) {
    if (err && err.code !== 10007) return false; // Discord trouble: refuse this time, ask again next click
    ok = false; // 10007 = not in the server
  }
  if (memberCache.size > 1000) memberCache.clear();
  memberCache.set(key, { ok, at: Date.now() });
  return ok;
}

// In a DM every answer is a normal message, so the bot can remove menus later (a hidden reply can't be removed)
function stripEphemeral(o) {
  if (!o || typeof o !== 'object' || o.flags == null) return o;
  const flags = Number(o.flags) & ~Number(EPHEMERAL);
  const out = { ...o };
  if (flags) out.flags = flags; else delete out.flags;
  return out;
}

function plainReplies(i) {
  for (const name of ['reply', 'deferReply', 'followUp']) {
    const original = i[name].bind(i);
    i[name] = o => original(stripEphemeral(o));
  }
}

// Every interaction from a DM passes here first. Returns the shop's server, or null after answering why not.
async function gate(i) {
  const t = I.tr(i);
  const refuse = async key => {
    if (i.isRepliable()) await i.reply({ content: t(key), flags: EPHEMERAL }).catch(() => {});
    return null;
  };
  if (!(i.isMessageComponent() || i.isModalSubmit())) return refuse('common.dmOnly');
  if (P.isStaffAction(i)) return refuse('dm.staffInServer');
  const guild = shopGuild(i.client, i.user.id);
  if (!guild) return refuse('dm.noShop');
  if (!(await isMember(guild, i.user.id))) return refuse('dm.notMember');
  plainReplies(i);
  return guild;
}

// After a click in a DM: the menu that was clicked and a new notice disappear `ms` after this click.
// The answer to a pop-up (top-up or slip result) is a record and stays.
async function afterClick(i, { expiry: ex = expiry, ms = MENU_MS } = {}) {
  if (i.inGuild()) return;
  if (i.message) ex.armMessage(i.message, MENU_MS);
  if (!(i.isButton() || i.isAnySelectMenu())) return;
  if (!i.replied && !i.deferred) return;
  const reply = await i.fetchReply().catch(() => null);
  if (reply && (!i.message || reply.id !== i.message.id)) ex.armMessage(reply, ms);
}

// A click in the server: send `payload` to the member's DMs and point there (the pointer disappears too).
// false when their DMs are closed: the caller shows the menu in the channel instead.
async function openInDm(i, payload, ex = expiry) {
  let msg;
  try {
    msg = await i.user.send(payload);
  } catch {
    return false;
  }
  rememberOrigin(i.user.id, i.guildId);
  ex.armMessage(msg, MENU_MS);
  const t = I.tr(i);
  await i.reply({ content: t('dm.opened', { url: msg.url, s: MENU_MS / 1000 }), flags: EPHEMERAL });
  ex.arm(`ptr:${i.id}`, () => i.deleteReply(), MENU_MS);
  return true;
}

module.exports = {
  MENU_MS, QR_MS, createExpiry, expiry, sendWork, opensInDm, rememberOrigin, shopGuild, isMember,
  stripEphemeral, gate, afterClick, openInDm
};
