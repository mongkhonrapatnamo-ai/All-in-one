// Thai / English text. Every message lives in locales/th.json and locales/en.json.
//   t('key', { vars }, lang)       -> text in one language (missing key falls back to Thai, then to the key)
//   const t = tr(interaction)      -> t('key', { vars }) in the language of the person who clicked
// Language rules: if the shop follows each member's language (default), a Discord set to Thai (th*) gets Thai
// and every other language gets English. Otherwise, or when there is no member (posts, staff rooms, logs),
// the shop's default language from /ภาษา is used.
// db is loaded only when a setting is needed, so pure modules (addon.js) stay free of the database
const getSettings = () => require('./db.js').getSettings();
const DICT = { th: require('../locales/th.json'), en: require('../locales/en.json') };
const LANGS = ['th', 'en'];

const VAR = /\{([^{}\s]+)\}/g;

function format(str, vars) {
  if (!vars) return str;
  return str.replace(VAR, (m, k) => (Object.prototype.hasOwnProperty.call(vars, k) && vars[k] !== undefined && vars[k] !== null ? String(vars[k]) : m));
}

function norm(lang) { return lang === 'en' ? 'en' : 'th'; }

// 2.6: a server's own wording (control panel > find a text) wins over the file, in that server only
function override(key, lang) {
  const gid = require('./context.js').guildId();
  if (!gid) return undefined;
  return require('./db.js').textOverride(gid, `${norm(lang)}:${key}`);
}

// the text as written in locales/*.json, ignoring any server's own wording
function fileText(key, lang) {
  let s = DICT[norm(lang)][key];
  if (s === undefined) s = DICT.th[key];
  if (s === undefined) return undefined;
  return Array.isArray(s) ? s.join('\n') : s;
}

function raw(key, lang) {
  const own = override(key, lang);
  if (own !== undefined) return own;
  let s = DICT[norm(lang)][key];
  if (s === undefined) s = DICT.th[key];
  if (s === undefined) return undefined;
  return Array.isArray(s) ? s.join('\n') : s;
}

function t(key, vars, lang = 'th') {
  const s = raw(key, lang);
  return s === undefined ? key : format(s, vars);
}

function has(key) { return DICT.th[key] !== undefined; }

// language of a Discord locale string such as 'th', 'en-US', 'ja'
function fromLocale(locale) {
  return String(locale || '').toLowerCase().startsWith('th') ? 'th' : 'en';
}

function shopLang(settings = getSettings()) { return norm(settings.language); }

function langOf(i, settings = getSettings()) {
  if (settings.followUserLang !== false && i && i.locale) return fromLocale(i.locale);
  return shopLang(settings);
}

function tr(iOrLang) {
  const lang = typeof iOrLang === 'string' ? norm(iOrLang) : langOf(iOrLang);
  const fn = (key, vars) => t(key, vars, lang);
  fn.lang = lang;
  return fn;
}

module.exports = { t, tr, langOf, shopLang, fromLocale, format, has, raw, fileText, LANGS, DICT };
