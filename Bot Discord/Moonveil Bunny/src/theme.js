// Moonveil bunny look: jelly pink accent from the logo, quiet text, the logo banner as the one bright element
const path = require('path');
const { EmbedBuilder, AttachmentBuilder, MessageFlags } = require('discord.js');
const db = require('./db.js');
const I = require('./i18n.js');

const COLORS = {
  pink: 0xE8287A,     // jelly pink (logo letters)
  berry: 0x8C1B4A,    // logo outline, used for admin / logs
  soft: 0xFFB3D1,     // pastel, used for "sold" / closed
  ok: 0x3BA55C,
  warn: 0xF0B232,
  bad: 0xED4245
};

const DEFAULT_BRAND = 'Moonveil bunny';
const ASSETS = path.resolve(__dirname, '..', 'assets');
const BANNER_NAME = 'banner.jpg';
const MB = 1024 * 1024;

// labels live in locales/*.json (mode.*, tx.*); categories can be renamed by the owner (categories.js)

// 2.7.1: labels are read when used (not once at start), so a server's own wording shows
const live = (keys, keyOf) => Object.defineProperties({}, Object.fromEntries(keys.map(k => [k, { get: () => I.t(keyOf(k)), enumerable: true }])));
const MODES = live(['repeat', 'exclusive'], k => `mode.${k}`);
const catLabel = (k, lang) => require('./categories.js').label(k, lang);
const modeLabel = (k, lang) => (I.has(`mode.${k}`) ? I.t(`mode.${k}`, null, lang) : k);
const txLabel = (k, lang) => (I.has(`tx.${k}`) ? I.t(`tx.${k}`, null, lang) : k);

const EPHEMERAL = MessageFlags.Ephemeral;

// the shop name lives in the database so it can be changed from Discord with /โปรไฟล์บอท
function brand() {
  return String(db.getSettings().brand || DEFAULT_BRAND);
}

function pts(n, lang = 'th') {
  return `${Number(n || 0).toLocaleString('en-US')} ${I.t('unit.points', null, lang)}`;
}

function bannerFile() {
  return new AttachmentBuilder(path.join(ASSETS, BANNER_NAME), { name: BANNER_NAME });
}

function bannerEmbed() {
  return new EmbedBuilder().setColor(COLORS.pink).setImage(`attachment://${BANNER_NAME}`);
}

function embed(color = COLORS.pink) {
  return new EmbedBuilder().setColor(color).setFooter({ text: brand() });
}

function thaiDate(iso, lang = 'th') {
  return new Date(iso).toLocaleString(lang === 'en' ? 'en-GB' : 'th-TH', {
    timeZone: 'Asia/Bangkok', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'
  });
}

const TX_LABEL = live(['topup', 'purchase', 'ticket', 'addon_order', 'refund', 'admin_add', 'admin_remove', 'test_add', 'test_remove'], k => `tx.${k}`);

function ledgerLine(e, withUser = false, lang = 'th') {
  const sign = e.amount > 0 ? '+' : '−';
  const who = withUser ? `<@${e.userId}> · ` : '';
  const note = e.note ? ` · ${e.note}` : '';
  return `\`${sign}${Math.abs(e.amount).toLocaleString('en-US').padStart(6)}\` ${who}${txLabel(e.type, lang)}${note} · ${thaiDate(e.at, lang)}`;
}

// Posts a line to the shop's log channel, never throws
async function sendLog(client, embedOrText) {
  try {
    const { logChannelId } = db.getSettings();
    if (!logChannelId) return;
    const ch = await client.channels.fetch(logChannelId).catch(() => null);
    if (!ch || !ch.isTextBased()) return;
    if (typeof embedOrText === 'string') await ch.send({ content: embedOrText, allowedMentions: { parse: [] } });
    else await ch.send({ embeds: [embedOrText], allowedMentions: { parse: [] } });
  } catch (err) {
    console.warn('[LOG] Could not send the log:', err.message);
  }
}

// ---------- files kept in the private storage channel ----------
const isImageAtt = a => (a.contentType || '').startsWith('image/') || /\.(png|jpe?g|gif|webp)$/i.test(a.name || '');
const isVideoAtt = a => (a.contentType || '').startsWith('video/') || /\.(mp4|mov|webm)$/i.test(a.name || '');
const extOf = name => ((String(name || '').match(/\.[a-z0-9]{1,5}$/i) || [''])[0]).toLowerCase();

// Copies an attachment into the storage channel so its link never expires. Returns a small reference.
// 2.7.3: when the file room is a forum, the file goes into a post: its category's (category = a product's category)
// or the shop files post. The reference then points at that post.
async function storeAttachment(client, att, label, byUserId, { category = null } = {}) {
  const { storageChannelId } = db.getSettings();
  let ch = storageChannelId ? await client.channels.fetch(storageChannelId).catch(() => null) : null;
  if (!ch) throw new Error(I.t('store.noRoom', null, I.shopLang()));
  const forum = require('./features/forum.js');
  if (forum.isForum(ch)) {
    const post = await forum.storageThread(client, ch.guild || { id: ch.guildId }, ch, category);
    if (!post.thread) throw new Error(I.t(post.errorKey, post.vars || undefined, I.shopLang()));
    ch = post.thread;
  }
  const msg = await ch.send({
    content: I.t('store.caption', { label, by: byUserId ? I.t('store.by', { id: byUserId }, I.shopLang()) : '' }, I.shopLang()),
    files: [new AttachmentBuilder(att.url, { name: att.name })],
    allowedMentions: { parse: [] }
  });
  return { channelId: ch.id, messageId: msg.id, name: att.name, size: att.size };
}

// Fresh download link for a stored file, or null when the message was deleted
async function storedUrl(client, ref) {
  if (!ref) return null;
  const ch = await client.channels.fetch(ref.channelId).catch(() => null);
  const msg = ch && ch.messages ? await ch.messages.fetch(ref.messageId).catch(() => null) : null;
  const att = msg && msg.attachments.first();
  return att ? att.url : null;
}

// Discord gives back signed CDN links for a message's own images. Re-using them in an edit would
// break after a day, so they are turned back into attachment:// references.
function keepImage(url, msg) {
  if (!url || !msg) return url;
  for (const att of msg.attachments.values()) {
    if (url.includes(`/${att.id}/`)) return `attachment://${att.name}`;
  }
  return url;
}

module.exports = {
  COLORS, DEFAULT_BRAND, MODES, EPHEMERAL, ASSETS, BANNER_NAME, MB,
  get BRAND() { return brand(); },
  get CURRENCY() { return I.t('unit.points'); },
  brand, pts, catLabel, modeLabel, txLabel, bannerFile, bannerEmbed, embed, thaiDate, ledgerLine, TX_LABEL, sendLog,
  isImageAtt, isVideoAtt, extOf, storeAttachment, storedUrl, keepImage
};
