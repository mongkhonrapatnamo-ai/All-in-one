// 2.7: product categories the owner can add, rename and delete. Shop-wide, because products are shared by every
// server. In the data, settings.categories = null means "the 8 built-in ones"; the first change stores the full list
// [{ key, th, en, image }]. A built-in category without its own name uses the locale name (cat.<key>).
const db = require('./db.js');
const I = require('./i18n.js');

const BUILT_IN = ['addon', 'addon_plus', 'model', 'skin', 'figure', 'particle', 'cmh', 'fortune'];
const MAX = 25;      // one Discord select menu
const NAME_MAX = 60;
const refuse = (errorKey, vars = null) => ({ errorKey, vars });
const clean = s => String(s == null ? '' : s).replace(/\s+/g, ' ').trim();

function stored() {
  const list = db.getSettings().categories;
  return Array.isArray(list) ? list : BUILT_IN.map(key => ({ key, th: null, en: null, image: null }));
}
const save = next => db.updateSettings({ categories: next });

function list() { return stored().map(c => ({ ...c })); }
function keys() { return stored().map(c => c.key); }
function get(key) {
  const c = stored().find(x => x.key === key);
  return c ? { ...c } : null;
}
function has(key) { return !!key && stored().some(x => x.key === key); }

// the name shown to members; an unknown key (a product of a deleted category) shows the key itself
function label(key, lang = 'th') {
  if (!key) return '-';
  const c = stored().find(x => x.key === key);
  const own = c && ((lang === 'en' && c.en) || c.th);
  if (own) return own;
  return I.has(`cat.${key}`) ? I.t(`cat.${key}`, null, lang) : String(key);
}

const productsIn = key => db.listProducts().filter(p => p.category === key).length;

function names(th, en) {
  const t = clean(th);
  if (!t || t.length > NAME_MAX) return null;
  return { th: t, en: clean(en).slice(0, NAME_MAX) || null };
}

function newKey(taken) {
  let key;
  do key = `c${Date.now().toString(36)}${Math.random().toString(36).slice(2, 4)}`; while (taken.some(c => c.key === key));
  return key;
}

function add({ th, en } = {}) {
  const n = names(th, en);
  if (!n) return refuse('cat.err.name', { max: NAME_MAX });
  const now = stored();
  if (now.length >= MAX) return refuse('cat.err.full', { max: MAX });
  const key = newKey(now);
  save([...now, { key, ...n, image: null }]);
  return { key };
}

function rename(key, { th, en } = {}) {
  const now = stored();
  if (!now.some(c => c.key === key)) return refuse('cat.err.gone');
  const n = names(th, en);
  if (!n) return refuse('cat.err.name', { max: NAME_MAX });
  save(now.map(c => (c.key === key ? { ...c, ...n } : c)));
  return { ok: true };
}

function remove(key) {
  const now = stored();
  if (!now.some(c => c.key === key)) return refuse('cat.err.gone');
  const n = productsIn(key);
  if (n) return refuse('cat.err.inUse', { n });
  if (now.length <= 1) return refuse('cat.err.last');
  save(now.filter(c => c.key !== key));
  return { ok: true };
}

// ref = a file kept in the storage room (theme.storeAttachment), null = no cover
function setImage(key, ref) {
  const now = stored();
  if (!now.some(c => c.key === key)) return refuse('cat.err.gone');
  save(now.map(c => (c.key === key ? { ...c, image: ref || null } : c)));
  return { ok: true };
}

module.exports = { BUILT_IN, MAX, NAME_MAX, list, keys, get, has, label, productsIn, add, rename, remove, setImage };
