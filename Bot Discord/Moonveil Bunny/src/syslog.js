// System log in Discord: bot online, errors, staff commands, denied access, people pressing too fast.
// Goes to the "ห้อง log ระบบ" picked with /ตั้งค่า (or /สร้างห้องร้าน); falls back to ห้องแจ้งเตือน.
// Money and sales keep going to ห้องแจ้งเตือน through theme.sendLog as before.
const { EmbedBuilder } = require('discord.js');
const db = require('./db.js');
const context = require('./context.js');
const I = require('./i18n.js');

const COLORS = { info: 0x5865F2, ok: 0x3BA55C, warn: 0xF0B232, error: 0xED4245 };
const label = level => I.t(`sys.level.${level === 'warn' || level === 'error' ? level : 'info'}`, null, I.shopLang());

let client = null;
const queue = [];
let sending = false;
const recent = new Map(); // same message within a minute is sent once, so an error loop can't flood the room

function attach(c) { client = c; }

// the room of the server a line belongs to; lines with no server (bot online, crashes) go to the main server
function channelId(gid = null) {
  const s = db.getSettings(gid || db.mainGuildId());
  return s.systemLogChannelId || s.logChannelId || null;
}

// hide anything that looks like a token or a TrueMoney voucher before it reaches Discord
function clean(text) {
  return String(text || '')
    .replace(/[A-Za-z0-9_-]{23,28}\.[A-Za-z0-9_-]{6,7}\.[A-Za-z0-9_-]{27,}/g, '[token]')
    .replace(/(gift\.truemoney\.com\/campaign\/\?v=)[A-Za-z0-9]+/gi, '$1***')
    .slice(0, 3800);
}

/**
 * level: info | ok | warn | error · never throws, never waits for Discord
 */
function log(level, title, description = '', key = null) {
  const k = key || `${level}:${title}:${String(description).slice(0, 120)}`;
  const now = Date.now();
  if (recent.has(k) && now - recent.get(k) < 60e3) return;
  recent.set(k, now);
  if (recent.size > 500) for (const [rk, at] of recent) if (now - at > 60e3) recent.delete(rk);
  queue.push({ level, title, description: clean(description), guildId: context.guildId() });
  if (queue.length > 50) queue.shift();
  pump();
}

async function pump() {
  if (sending || !client) return;
  sending = true;
  try {
    while (queue.length) {
      const item = queue.shift();
      const id = channelId(item.guildId);
      if (!id) continue; // that server has no log room: only its own lines are dropped
      const ch = await client.channels.fetch(id).catch(() => null);
      if (!ch || !ch.isTextBased()) continue;
      const e = new EmbedBuilder().setColor(COLORS[item.level] || COLORS.info)
        .setTitle(`${label(item.level)} · ${item.title}`.slice(0, 256)).setTimestamp();
      if (item.description) e.setDescription(item.description);
      await ch.send({ embeds: [e], allowedMentions: { parse: [] } }).catch(err => console.warn('[SYSLOG] Could not send:', err.message));
      await new Promise(r => setTimeout(r, 1200)); // stay well under Discord's rate limit
    }
  } finally {
    sending = false;
  }
}

const info = (t, d, k) => log('info', t, d, k);
const ok = (t, d, k) => log('ok', t, d, k);
const warn = (t, d, k) => log('warn', t, d, k);
const error = (t, d, k) => log('error', t, d, k);

module.exports = { attach, log, info, ok, warn, error, clean };
