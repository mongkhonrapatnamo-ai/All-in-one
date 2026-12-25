// Shop texts that staff can rewrite from Discord with /ข้อความ แก้ (one copy per language)
// {ตัวแปร} gets filled by the bot, :emoji: becomes the server's custom emoji.
// The variable names stay Thai in both languages so one set of names works everywhere.
// Defaults live in locales/*.json (tpl.def.<kind>). Custom texts are saved in settings.templates:
// Thai under '<kind>' (same as older versions) and English under 'en:<kind>'.
const db = require('./db.js');
const I = require('./i18n.js');

const KINDS = ['receipt', 'product', 'shop', 'topup', 'ticket', 'addon', 'rights'];
const slot = (kind, lang) => (lang === 'en' ? `en:${kind}` : kind);
const defaultText = (kind, lang = 'th') => I.t(`tpl.def.${kind}`, null, lang);


const DEFAULTS = {};
// Thai defaults (kept for older code); the text itself is in locales/th.json
for (const k of KINDS) DEFAULTS[k] = defaultText(k, 'th');

// labels are read when used (2.7.1), so a server's own wording shows
const INFO = {
  shop: { get label() { return I.t('tpl.shop'); }, vars: ['ร้าน', 'สิทธิ์ผู้ซื้อ'], panel: true },
  topup: { get label() { return I.t('tpl.topup'); }, vars: ['ร้าน', 'โหมดซอง', 'สิทธิ์ผู้ซื้อ'], panel: true },
  ticket: { get label() { return I.t('tpl.ticket'); }, vars: ['ร้าน', 'สิทธิ์ผู้ซื้อ'], panel: true },
  addon: { get label() { return I.t('tpl.addon'); }, vars: ['ร้าน', 'สิทธิ์ผู้ซื้อ'], panel: true },
  receipt: { get label() { return I.t('tpl.receipt'); }, vars: ['ร้าน', 'สินค้า', 'รหัส', 'สิทธิ์สินค้า', 'ราคา', 'คงเหลือ', 'สิทธิ์ผู้ซื้อ', 'หมวด', 'เลขรายการ'] },
  product: { get label() { return I.t('tpl.product'); }, vars: ['ร้าน', 'สินค้า', 'รายละเอียด', 'ราคา', 'สิทธิ์สินค้า', 'หมวด', 'เวอร์ชัน', 'สิทธิ์ผู้ซื้อ', 'รหัส'] },
  rights: { get label() { return I.t('tpl.rights'); }, vars: ['ร้าน'] }
};

function get(kind, lang = 'th') {
  const t = db.getSettings().templates || {};
  const v = t[slot(kind, lang)];
  return typeof v === 'string' && v.trim() ? v : defaultText(kind, lang);
}

function set(kind, text, lang = 'th') {
  const t = { ...(db.getSettings().templates || {}) };
  if (text == null) delete t[slot(kind, lang)]; else t[slot(kind, lang)] = String(text);
  db.updateSettings({ templates: t });
}

function isCustom(kind, lang = 'th') {
  const t = db.getSettings().templates || {};
  const v = t[slot(kind, lang)];
  return typeof v === 'string' && !!v.trim();
}

// Fills {ตัวแปร}. A line that only held an empty variable disappears.
function fill(text, vars) {
  const all = { ร้าน: db.getSettings().brand || 'Moonveil bunny', ...vars };
  const out = [];
  for (const line of String(text).split('\n')) {
    let hadVar = false;
    const filled = line.replace(/\{([^{}\n]{1,30})\}/g, (m, k) => {
      if (!(k in all)) return m;
      hadVar = true;
      return all[k] == null ? '' : String(all[k]);
    });
    if (hadVar && !filled.trim()) continue;
    out.push(filled);
  }
  return out.join('\n').replace(/\n{3,}/g, '\n\n').trim();
}

// default buyer rights, or the product's own rights (typed by staff in one language)
function rightsFor(p, lang = 'th') {
  if (p && p.rights) return p.rights;
  return fill(get('rights', lang), {});
}

// ---------- custom emoji ----------
const FALLBACK = {
  note: '📝', pinned: '📌', pin: '📌', fire: '🔥', hourglass: '⏳', bunny: '🐰', moon: '🌙',
  warn: '⚠️', warning: '⚠️', wing: '🪽', ribbon: '🎀', heart: '💗', star: '⭐'
};
const emojiCache = new Map(); // guildId (or 'app' for the bot's own emoji) -> { at, list }
const EMOJI_TTL = 10 * 60e3;

async function cachedEmojis(key, load, what) {
  const hit = emojiCache.get(key);
  if (hit && Date.now() - hit.at < EMOJI_TTL) return hit.list;
  let list = [];
  try {
    const col = await load();
    list = [...col.values()]
      .map(e => ({ name: e.name, id: e.id, str: e.toString() }))
      .sort((a, b) => (BigInt(a.id) < BigInt(b.id) ? -1 : 1));
  } catch (err) {
    console.warn(`[EMOJI] Could not load ${what}:`, err.message);
  }
  emojiCache.set(key, { at: Date.now(), list });
  return list;
}

function guildEmojis(guild) {
  if (!guild || !guild.emojis) return Promise.resolve([]);
  return cachedEmojis(guild.id, () => guild.emojis.fetch(), 'the server emojis');
}

// emoji uploaded to the bot itself (Developer Portal > the app > Emojis): they work in every server and in DMs
function botEmojis(client) {
  const app = client && client.application;
  if (!app || !app.emojis) return Promise.resolve([]);
  return cachedEmojis('app', () => app.emojis.fetch(), "the bot's own emojis");
}

function clearEmojiCache() { emojiCache.clear(); }

const EMOJI_CODE = /(<a?)?:([A-Za-z0-9_]{2,32})(?:~(\d{1,2}))?:(\d{15,22}>)?/g;

// where one :name: comes from: a set override, the shop's server (exact name, then any letter case),
// the bot's own emoji, then the built-in fallback. n picks the n-th emoji of the same name (:fire~1:).
function lookup(name, n, { over, server, bot }) {
  const key = n ? `${name}~${n}` : name;
  if (over[key]) return { str: over[key], source: 'override' };
  if (over[name] && !n) return { str: over[name], source: 'override' };
  const pickFrom = (list, same) => {
    const all = list.filter(e => same(e.name));
    return all[n ? Number(n) : 0] || all[0] || null;
  };
  const exact = x => x === name;
  const anyCase = x => x.toLowerCase() === name.toLowerCase();
  const found = pickFrom(server, exact) || pickFrom(server, anyCase);
  if (found) return { str: found.str, source: 'server' };
  const own = pickFrom(bot, exact) || pickFrom(bot, anyCase);
  if (own) return { str: own.str, source: 'bot' };
  const base = name.toLowerCase().replace(/_?\d+$/, '');
  return FALLBACK[base] ? { str: FALLBACK[base], source: 'fallback' } : { str: null, source: 'none' };
}

async function emojiSources(guild, client) {
  const [server, bot] = await Promise.all([guildEmojis(guild), botEmojis(client)]);
  return { over: db.getSettings().emojis || {}, server, bot };
}

// :fire: -> <:fire:123>, :fire~1: -> the second emoji called "fire" (same as Discord's own naming).
// In a DM there is no server: pass the bot's client so its own emoji still work.
async function emojify(text, guild, client = guild && guild.client) {
  if (!text || !String(text).includes(':')) return text;
  const from = await emojiSources(guild, client);
  return String(text).replace(EMOJI_CODE, (m, open, name, n, close) => {
    if (open || close) return m; // already a real emoji
    return lookup(name, n, from).str || m;
  });
}

// each :name: in a text once, with where it was found (override, server, bot, fallback, none): shown to staff
async function emojiReport(text, guild, client = guild && guild.client) {
  const from = await emojiSources(guild, client);
  const seen = new Set();
  const out = [];
  for (const [, open, name, n, close] of String(text || '').matchAll(EMOJI_CODE)) {
    const key = n ? `${name}~${n}` : name;
    if (open || close || seen.has(key)) continue;
    seen.add(key);
    out.push({ name: key, source: lookup(name, n, from).source });
  }
  return out;
}

// fill + emoji in one go, cut to the embed limit
async function render(kind, guild, vars = {}, lang = 'th') {
  const text = fill(get(kind, lang), { สิทธิ์ผู้ซื้อ: fill(get('rights', lang), {}), ...vars });
  return (await emojify(text, guild)).slice(0, 4096);
}

module.exports = { KINDS, defaultText, DEFAULTS, INFO, get, set, isCustom, fill, render, rightsFor, emojify, emojiReport, clearEmojiCache };
