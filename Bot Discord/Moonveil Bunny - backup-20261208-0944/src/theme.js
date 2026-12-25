// Moonveil bunny look: jelly pink accent from the logo, quiet text, the logo banner as the one bright element
const path = require('path');
const { EmbedBuilder, AttachmentBuilder, MessageFlags } = require('discord.js');
const db = require('./db.js');

const COLORS = {
  pink: 0xE8287A,     // jelly pink (logo letters)
  berry: 0x8C1B4A,    // logo outline, used for admin / logs
  soft: 0xFFB3D1,     // pastel, used for "sold" / closed
  ok: 0x3BA55C,
  warn: 0xF0B232,
  bad: 0xED4245
};

const DEFAULT_BRAND = 'Moonveil bunny';
const CURRENCY = 'พอยต์';
const ASSETS = path.resolve(__dirname, '..', 'assets');
const BANNER_NAME = 'banner.jpg';
const MB = 1024 * 1024;

const CATEGORIES = {
  addon: 'แอดออน',
  addon_plus: 'แอดออนพลัง',
  model: 'โมเดล 3D',
  skin: 'สกิน',
  figure: 'ฟิกกุล่า',
  particle: 'พาทติเคิล',
  cmh: 'คมช',
  fortune: 'ดูดวง'
};

const MODES = {
  repeat: 'ซื้อได้หลายคน',
  exclusive: 'สิทธิ์ขาด · ขายคนเดียว'
};

const EPHEMERAL = MessageFlags.Ephemeral;

// the shop name lives in the database so it can be changed from Discord with /โปรไฟล์บอท
function brand() {
  return String(db.getSettings().brand || DEFAULT_BRAND);
}

function pts(n) {
  return `${Number(n || 0).toLocaleString('en-US')} ${CURRENCY}`;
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

function thaiDate(iso) {
  return new Date(iso).toLocaleString('th-TH', {
    timeZone: 'Asia/Bangkok', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'
  });
}

const TX_LABEL = {
  topup: 'เติมเงิน',
  purchase: 'ซื้อสินค้า',
  ticket: 'จ่ายงานสั่งทำ',
  addon_order: 'สั่งทำแอดออน',
  refund: 'คืนพอยต์',
  admin_add: 'แอดมินเพิ่มให้',
  admin_remove: 'แอดมินหัก'
};

function ledgerLine(e, withUser = false) {
  const sign = e.amount > 0 ? '+' : '−';
  const who = withUser ? `<@${e.userId}> · ` : '';
  const note = e.note ? ` · ${e.note}` : '';
  return `\`${sign}${Math.abs(e.amount).toLocaleString('en-US').padStart(6)}\` ${who}${TX_LABEL[e.type] || e.type}${note} · ${thaiDate(e.at)}`;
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
    console.warn('[LOG] ส่ง log ไม่ได้:', err.message);
  }
}

// ---------- files kept in the private storage channel ----------
const isImageAtt = a => (a.contentType || '').startsWith('image/') || /\.(png|jpe?g|gif|webp)$/i.test(a.name || '');
const isVideoAtt = a => (a.contentType || '').startsWith('video/') || /\.(mp4|mov|webm)$/i.test(a.name || '');
const extOf = name => ((String(name || '').match(/\.[a-z0-9]{1,5}$/i) || [''])[0]).toLowerCase();

// Copies an attachment into the storage channel so its link never expires. Returns a small reference.
async function storeAttachment(client, att, label, byUserId) {
  const { storageChannelId } = db.getSettings();
  const ch = storageChannelId ? await client.channels.fetch(storageChannelId).catch(() => null) : null;
  if (!ch) throw new Error('ยังไม่ได้ตั้ง **ห้องเก็บไฟล์** ใช้ `/ตั้งค่า ห้องเก็บไฟล์:` ก่อนน้า');
  const msg = await ch.send({
    content: `${label}${byUserId ? ` · อัปโดย <@${byUserId}>` : ''} · ห้ามลบข้อความนี้`,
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
  COLORS, DEFAULT_BRAND, CURRENCY, CATEGORIES, MODES, EPHEMERAL, ASSETS, BANNER_NAME, MB,
  get BRAND() { return brand(); },
  brand, pts, bannerFile, bannerEmbed, embed, thaiDate, ledgerLine, TX_LABEL, sendLog,
  isImageAtt, isVideoAtt, extOf, storeAttachment, storedUrl, keepImage
};
