// utils/i18n.js
// Guard's messages in English (the default) and Thai. The text lives in locales/en.json and locales/th.json.
// Each server picks its language with /guard language (saved in data/settings.json as "language").
// Log files and the console are always English.
const LOCALES = {
  en: require('../locales/en.json'),
  th: require('../locales/th.json'),
};
const DEFAULT_LANG = 'en';
const LANGS = Object.keys(LOCALES);

/** a known language code, or the default */
function pick(lang) {
  return LOCALES[lang] ? lang : DEFAULT_LANG;
}

/** the text for key in lang, with {name} filled from vars; falls back to English, then to the key */
function t(lang, key, vars = {}) {
  const text = LOCALES[pick(lang)][key] ?? LOCALES[DEFAULT_LANG][key] ?? key;
  return text.replace(/\{(\w+)\}/g, (whole, name) => (name in vars ? String(vars[name]) : whole));
}

/** a tr(key, vars) function bound to one language */
function translator(lang) {
  const l = pick(lang);
  return (key, vars) => t(l, key, vars);
}

/** Discord description_localizations for a command text: Thai clients see the Thai text */
function localized(key) {
  return { th: t('th', key) };
}

module.exports = { LANGS, DEFAULT_LANG, pick, t, translator, localized };
