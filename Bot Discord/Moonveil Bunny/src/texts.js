// 2.6: staff can rewrite any text the bot shows in Discord, per server and per language (control panel >
// find a text). The rewritten text is stored in that server's settings (texts["th:<key>"]) and i18n.js uses it
// first. A few texts stay locked: permission names, the staff-password prompts, system-log titles, the bot status,
// and the 7 main texts (they have their own editor with a preview).
const I = require('./i18n.js');
const db = require('./db.js');
const context = require('./context.js');

const LOCKED_PREFIXES = ['perm.', 'lock.', 'sys.', 'presence.', 'tpl.def.'];
const LOCKED_KEYS = ['presence'];
// Discord's limits for the places a text can go (modal title/label 45, button 80, menu option 100,
// embed title 256, field 1024, message 2000, embed description 4096)
const LIMITS = [45, 80, 100, 256, 1024, 2000, 4000];
const VAR = /\{([^{}\s]+)\}/g;

const slot = (key, lang) => `${lang === 'en' ? 'en' : 'th'}:${key}`;

function editable(key) {
  if (!I.has(key)) return false;
  if (LOCKED_KEYS.includes(key)) return false;
  return !LOCKED_PREFIXES.some(p => key.startsWith(p));
}

const defaults = key => I.LANGS.map(l => I.fileText(key, l) || '');

// the smallest limit that fits the longest default, so a rewritten text always fits where it is shown
function capFor(key) {
  const longest = Math.max(...defaults(key).map(s => s.length));
  return LIMITS.find(n => n >= longest) || LIMITS[LIMITS.length - 1];
}

function varsOf(key) {
  const out = new Set();
  for (const s of defaults(key)) for (const m of s.matchAll(VAR)) out.add(m[1]);
  return [...out];
}

function unknownVars(key, text) {
  const known = new Set(varsOf(key));
  return [...new Set([...String(text || '').matchAll(VAR)].map(m => m[1]))].filter(v => !known.has(v));
}

// the text as this server sees it now (its own wording, else the file's)
function current(key, lang) { return I.raw(key, lang); }

function isCustom(key, lang) {
  return db.textOverride(context.guildId() || db.mainGuildId(), slot(key, lang)) !== undefined;
}

// '' or null = back to the default. Throws NOT_EDITABLE or TOO_LONG.
function set(key, lang, text) {
  if (!editable(key)) throw new Error('NOT_EDITABLE');
  const clean = text == null ? '' : String(text).replace(/\r\n/g, '\n').replace(/\s+$/, '');
  if (clean.length > capFor(key)) throw new Error('TOO_LONG');
  const all = { ...(db.getSettings().texts || {}) };
  if (clean.trim()) all[slot(key, lang)] = clean; else delete all[slot(key, lang)];
  db.updateSettings({ texts: all });
}

// Texts whose words (this server's wording in `lang`, or either default) or key contain the query.
// Best first: the key itself, then this server's wording, then the defaults, then part of a key.
function search(query, lang, limit = 25) {
  const q = String(query || '').trim().toLowerCase();
  if (!q) return [];
  const hits = [];
  for (const key of Object.keys(I.DICT.th)) {
    if (!editable(key)) continue;
    const now = current(key, lang) || '';
    let score = null;
    if (key.toLowerCase() === q) score = 0;
    else if (now.toLowerCase().includes(q)) score = 1;
    else if (defaults(key).some(s => s.toLowerCase().includes(q))) score = 2;
    else if (key.toLowerCase().includes(q)) score = 3;
    if (score !== null) hits.push({ key, text: now, score });
  }
  hits.sort((a, b) => a.score - b.score || a.key.localeCompare(b.key));
  return hits.slice(0, limit).map(({ key, text }) => ({ key, text }));
}

module.exports = { editable, capFor, varsOf, unknownVars, current, isCustom, set, search, LIMITS };
