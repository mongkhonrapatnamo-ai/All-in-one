// MoonVeil Bunny look: jelly pink accent from the logo, quiet text, the logo banner as the one bright element
const path = require('path');
const { EmbedBuilder, AttachmentBuilder, MessageFlags, PermissionFlagsBits } = require('discord.js');
const db = require('./db.js');

const COLORS = {
  pink: 0xE8287A,     // jelly pink (logo letters)
  berry: 0x8C1B4A,    // logo outline, used for admin / logs
  soft: 0xFFB3D1,     // pastel, used for "sold" / closed
  ok: 0x3BA55C,
  warn: 0xF0B232,
  bad: 0xED4245
};

const BRAND = 'MoonVeil Bunny';
const CURRENCY = 'พอยต์';
const ASSETS = path.resolve(__dirname, '..', 'assets');
const BANNER_NAME = 'banner.jpg';

const CATEGORIES = {
  addon: 'แอดออน',
  model: 'โมเดล 3D',
  skin: 'สกิน'
};

const MODES = {
  repeat: 'ซื้อได้หลายคน',
  exclusive: 'สิทธิ์ขาด · ขายคนเดียว'
};

const DEFAULT_RIGHTS = {
  repeat: '• ใช้ส่วนตัว หรือใช้ในเซิร์ฟเวอร์ของตัวเองได้\n• ห้ามแจก ห้ามขายต่อ ห้ามอ้างว่าเป็นผลงานตัวเอง',
  exclusive: '• ผู้ซื้อได้สิทธิ์ขาดคนเดียว ร้านจะไม่ขายชิ้นนี้ซ้ำ\n• ใช้ส่วนตัว หรือใช้ในเซิร์ฟเวอร์ของตัวเองได้\n• ห้ามแจก ห้ามขายต่อ'
};

const EPHEMERAL = MessageFlags.Ephemeral;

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
  return new EmbedBuilder().setColor(color).setFooter({ text: BRAND });
}

function isAdmin(member) {
  if (!member) return false;
  const perms = member.permissions;
  if (perms && typeof perms.has === 'function' &&
      (perms.has(PermissionFlagsBits.Administrator) || perms.has(PermissionFlagsBits.ManageGuild))) return true;
  const { adminRoleId } = db.getSettings();
  if (!adminRoleId) return false;
  const roles = member.roles;
  if (roles && roles.cache) return roles.cache.has(adminRoleId);
  if (Array.isArray(roles)) return roles.includes(adminRoleId);
  return false;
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

module.exports = {
  COLORS, BRAND, CURRENCY, CATEGORIES, MODES, DEFAULT_RIGHTS, EPHEMERAL, ASSETS, BANNER_NAME,
  pts, bannerFile, bannerEmbed, embed, isAdmin, thaiDate, ledgerLine, TX_LABEL, sendLog
};
