// Moonveil bunny - tiny JSON database (one file, written atomically after every change)
// The file is sealed with DATA_KEY from .env (see vault.js), so a copied file shows nothing.
const fs = require('fs');
const path = require('path');
const vault = require('./vault.js');
const context = require('./context.js');

// MOONVEIL_DB_PATH lets tests use a temporary file instead of the real shop data
const DB_PATH = process.env.MOONVEIL_DB_PATH || path.resolve(__dirname, '..', 'data', 'database.json');
const SNAP_DIR = path.join(path.dirname(DB_PATH), 'backups');
// each kind of snapshot keeps its own newest copies, so a restart loop can't push out the hourly history
// or the copy made before a restore
const SNAP_KEEP = { start: 10, 'before-restore': 10 };
const SNAP_KEEP_DEFAULT = 48;

function emptyData() {
  return {
    version: 2,
    meta: { profileApplied: false, lastBackupAt: null },
    settings: {
      brand: 'Moonveil bunny',   // shop name shown in every message (change with /โปรไฟล์บอท)
      adminRoleId: null,         // old single admin role, migrated into staffRoles
      staffRoles: {},            // roleId -> ['products', 'money_view', ...] or ['all']
      moneyCap: 5000,            // most points a non-owner can add / approve in one go
      logChannelId: null,        // money and sales log
      systemLogChannelId: null,  // bot online, errors, staff commands (falls back to logChannelId)
      storageChannelId: null,
      backupChannelId: null,
      reviewChannelId: null,     // where top-up requests wait for staff approval
      orderChannelId: null,      // where add-on orders from the price calculator wait for staff
      topupMode: 'manual',       // manual = staff approves every voucher (default), auto = redeem TrueMoney vouchers by itself
      language: 'th',          // server default language: th | en (used for posts nobody in particular reads)
      followUserLang: true,    // true = answer each member in their own Discord language (th* = Thai, others = English)
      templates: {},             // custom texts, see templates.js
      panelImages: {},           // panel kind -> stored image
      payMethods: [],            // bank / PromptPay QR codes
      emojis: {},                // :name: -> <:name:id> overrides
      categories: null           // product categories, null = the 8 built-in ones (see categories.js)
    },
    guilds: {},              // serverId -> that server's own settings (GUILD_KEYS), see getSettings
    counters: { product: 0, ticket: 0, tx: 0, req: 0, order: 0 },
    wallets: {},
    ledger: [],
    products: {},
    purchases: [],
    tickets: {},
    requests: {},
    orders: {}               // add-on orders from the price calculator
  };
}

let data = emptyData();

const isObj = v => v && typeof v === 'object' && !Array.isArray(v);

// Settings each Discord server keeps for itself. Everything else in settings is shared by the whole shop
// (shop name, money cap, voucher mode, language, and shopGuildId = the main server).
const GUILD_KEYS = [
  'logChannelId', 'systemLogChannelId', 'storageChannelId', 'backupChannelId', 'reviewChannelId', 'orderChannelId',
  'commandChannelId', 'storefront', 'templates', 'texts', 'panelImages', 'payMethods', 'emojis', 'staffRoles',
  'forumPosts', // 2.7: forumId -> { categoryKey: threadId }, the category posts the bot made in this server's forums
  'productForumId', // 2.7.1: the forum new products go into (the panel stops asking for a room once it is set)
  'panels' // 2.7.5: [{ channelId, messageId, kind, lang, hash }] panels posted in this server, kept up to date
];
const GUILD_OBJECTS = ['templates', 'texts', 'panelImages', 'emojis', 'staffRoles', 'forumPosts'];

function guildDefaults() {
  return {
    logChannelId: null, systemLogChannelId: null, storageChannelId: null, backupChannelId: null,
    reviewChannelId: null, orderChannelId: null, commandChannelId: null, storefront: null,
    templates: {}, texts: {}, panelImages: {}, payMethods: [], emojis: {}, staffRoles: {}, forumPosts: {},
    productForumId: null, panels: []
  };
}

function normalizeGuild(g) {
  const out = {};
  if (!isObj(g)) return out;
  for (const k of GUILD_KEYS) if (k in g) out[k] = g[k];
  for (const k of GUILD_OBJECTS) if (k in out && !isObj(out[k])) out[k] = {};
  if ('payMethods' in out && !Array.isArray(out.payMethods)) out.payMethods = [];
  if ('panels' in out && !Array.isArray(out.panels)) out.panels = [];
  return out;
}

const copy = v => (v && typeof v === 'object' ? JSON.parse(JSON.stringify(v)) : v);

function normalize(raw) {
  raw = isObj(raw) ? raw : {};
  const base = emptyData();
  const d = { ...base, ...raw };
  for (const k of ['meta', 'settings', 'counters']) d[k] = { ...base[k], ...(isObj(raw[k]) ? raw[k] : {}) };
  for (const k of ['wallets', 'products', 'tickets', 'requests', 'orders']) d[k] = isObj(raw[k]) ? raw[k] : {};
  for (const k of ['ledger', 'purchases']) d[k] = Array.isArray(raw[k]) ? raw[k] : [];
  d.guilds = {};
  if (isObj(raw.guilds)) for (const [id, g] of Object.entries(raw.guilds)) d.guilds[id] = normalizeGuild(g);
  const s = d.settings;
  for (const k of ['staffRoles', 'templates', 'panelImages', 'emojis']) if (!isObj(s[k])) s[k] = {};
  if (!Array.isArray(s.payMethods)) s.payMethods = [];
  if (!Number.isInteger(s.moneyCap) || s.moneyCap < 0) s.moneyCap = 5000;
  // new shops start in manual; a shop that already chose auto keeps it
  if (s.topupMode !== 'auto') s.topupMode = 'manual';
  if (s.language !== 'en') s.language = 'th';
  if (typeof s.followUserLang !== 'boolean') s.followUserLang = true;
  s.categories = Array.isArray(s.categories)
    ? s.categories.filter(c => isObj(c) && typeof c.key === 'string' && c.key).map(c => ({ key: c.key, th: c.th || null, en: c.en || null, image: c.image || null }))
    : null;
  if (s.categories && !s.categories.length) s.categories = null;
  // the old "admin role" keeps every staff permission so nothing breaks after the update
  if (s.adminRoleId && !Object.keys(s.staffRoles).length) s.staffRoles[s.adminRoleId] = ['all'];
  s.adminRoleId = null;
  // after the split (upgrade.js) these live in d.guilds only; before it they wait in settings for the upgrade
  if (d.meta.guildSplit) for (const k of GUILD_KEYS) delete s[k];
  d.version = 2;
  return d;
}

// Reads a sealed data file (or an old plain-text one). Throws when it is damaged or sealed with another key,
// and NOT_SHOP_DATA for JSON that isn't this shop's data (a newer or broken envelope, or the wrong file copied in),
// so that file is never replaced with empty wallets.
function readDataFile(file) {
  const text = fs.readFileSync(file, 'utf8');
  const parsed = JSON.parse(vault.isSealed(text) ? vault.open(text) : text);
  const looksLikeShop = isObj(parsed) && !('moonveil' in parsed) && (isObj(parsed.wallets) || Array.isArray(parsed.ledger));
  if (!looksLikeShop) throw new Error('NOT_SHOP_DATA');
  return parsed;
}

function stop(lines) {
  console.error(['[DB] ' + lines[0], ...lines.slice(1).map(l => '     ' + l)].join('\n'));
  process.exit(1);
}

function load() {
  try {
    vault.keyFromEnv();
  } catch (err) {
    stop([
      err.message === 'DATA_KEY_BAD' ? 'The DATA_KEY in .env is not valid' : 'There is no DATA_KEY in .env yet',
      'Run `npm run setup` in the bot folder first, then start the bot again',
      'If you had a DATA_KEY before, put back the .env copy you saved: a new key cannot open the old data'
    ]);
  }
  fs.mkdirSync(path.dirname(DB_PATH), { recursive: true });
  if (fs.existsSync(DB_PATH)) {
    let parsed;
    try {
      parsed = readDataFile(DB_PATH);
    } catch (err) {
      // never start over with empty wallets: stop and let the owner restore a backup
      const broken = DB_PATH + '.broken-' + Date.now();
      fs.copyFileSync(DB_PATH, broken);
      stop([
        err.message === 'WRONG_KEY_OR_DAMAGED'
          ? 'Cannot open the data file: DATA_KEY does not match it, or the file is damaged'
          : err.message === 'NOT_SHOP_DATA'
            ? "The data file is not this shop's data (the wrong file may have been copied over it, or it is from a newer bot version)"
            : 'The data file is damaged and cannot be read',
        `The bot stopped so no customer balance is lost (a copy is kept at ${broken})`,
        `To restore: copy the newest file in ${SNAP_DIR} over ${DB_PATH}, then start the bot again`,
        'Or use a backup file from the Discord backup channel with /สำรองข้อมูล กู้คืน (English Discord: /backup restore)'
      ]);
      return;
    }
    data = normalize(parsed);
    save(); // an old plain-text file is sealed from here on
    return;
  }
  data = emptyData();
  save();
}

function save() {
  const tmp = DB_PATH + '.tmp';
  fs.writeFileSync(tmp, vault.seal(JSON.stringify(data)), 'utf8');
  fs.renameSync(tmp, DB_PATH);
}

// Sealed copy of the data file in data/backups; each tag keeps only its newest copies (SNAP_KEEP). Returns the new file's path.
function snapshot(tag = 'auto') {
  try {
    fs.mkdirSync(SNAP_DIR, { recursive: true });
    const kind = String(tag).replace(/[^\w-]/g, '') || 'auto';
    const stamp = new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 19).replace(/[-:]/g, '').replace('T', '-');
    let name = `database-${stamp}-${kind}.sealed`;
    for (let n = 2; fs.existsSync(path.join(SNAP_DIR, name)); n++) name = name.replace(/(-\d+)?\.sealed$/, `-${n}.sealed`);
    const out = path.join(SNAP_DIR, name);
    fs.writeFileSync(out, vault.seal(JSON.stringify(data)), 'utf8');
    const same = new RegExp(`^database-\\d{8}-\\d{6}-${kind}(-\\d+)?\\.sealed$`);
    const all = fs.readdirSync(SNAP_DIR).filter(f => same.test(f))
      .map(f => ({ f, t: fs.statSync(path.join(SNAP_DIR, f)).mtimeMs })).sort((a, b) => b.t - a.t || (a.f < b.f ? 1 : -1));
    for (const { f } of all.slice(SNAP_KEEP[kind] || SNAP_KEEP_DEFAULT)) fs.rmSync(path.join(SNAP_DIR, f), { force: true });
    return out;
  } catch (err) {
    console.warn('[DB] snapshot failed:', err.message);
    return null;
  }
}

function raw() { return data; }

function replaceAll(newData) {
  data = normalize(newData);
  save();
}

function nextId(kind) {
  data.counters[kind] = (data.counters[kind] || 0) + 1;
  return data.counters[kind];
}

// ---------- settings ----------
// The main server: backups and bot-wide system messages go there, and its owner is a shop owner.
function mainGuildId() { return data.settings.shopGuildId || null; }
function guildIds() { return Object.keys(data.guilds); }
const currentGuild = () => context.guildId() || mainGuildId();

// Shop-wide settings + the settings of one server (default: the server being worked for, else the main server).
// Always a deep copy, so changing it never changes the stored data.
function getSettings(gid = currentGuild()) {
  const shop = {};
  for (const [k, v] of Object.entries(data.settings)) if (!GUILD_KEYS.includes(k)) shop[k] = v;
  return copy({ ...shop, ...guildDefaults(), ...(gid ? data.guilds[gid] || {} : {}), guildId: gid || null });
}

// Per-server keys go to that server, the rest is shop-wide. One save.
function updateSettings(patch, gid = currentGuild()) {
  const mine = Object.keys(patch).filter(k => GUILD_KEYS.includes(k));
  if (mine.length && !gid) throw new Error('NO_GUILD');
  for (const [k, v] of Object.entries(patch)) {
    if (k === 'guildId') continue;
    if (GUILD_KEYS.includes(k)) {
      data.guilds[gid] = data.guilds[gid] || {};
      data.guilds[gid][k] = copy(v);
    } else {
      data.settings[k] = copy(v);
    }
  }
  save();
  return getSettings(gid);
}

// one text override of a server ("th:shop.btn.home"), read on every text lookup, so no copying
function textOverride(gid, slot) {
  const g = gid && data.guilds[gid];
  const v = g && g.texts && g.texts[slot];
  return typeof v === 'string' ? v : undefined;
}

function needsGuildSplit() { return !data.meta.guildSplit; }

// upgrade.js: the old shared settings, now filed per server
function applyGuildSplit({ guilds, mainGuildId: main }) {
  data.guilds = {};
  for (const [id, g] of Object.entries(guilds || {})) data.guilds[id] = normalizeGuild(copy(g));
  data.settings.shopGuildId = main || null;
  for (const k of GUILD_KEYS) delete data.settings[k];
  data.meta.guildSplit = true;
  save();
}
function getMeta() { return { ...data.meta }; }
function updateMeta(patch) { Object.assign(data.meta, patch); save(); }

// ---------- wallets + ledger ----------
function getWallet(userId) {
  const w = data.wallets[userId] || { points: 0, deposited: 0, spent: 0 };
  return { ...w };
}

// Changes points in memory only. Callers save once, so a purchase and its points land on disk together.
function applyPoints(userId, amount, type, { note = '', by = null, ref = null } = {}) {
  if (!Number.isInteger(amount) || amount === 0) throw new Error('INVALID_AMOUNT');
  const w = { points: 0, deposited: 0, spent: 0, ...(data.wallets[userId] || {}) };
  if (w.points + amount < 0) {
    const err = new Error('INSUFFICIENT_FUNDS');
    err.current = w.points;
    err.required = -amount;
    throw err;
  }
  w.points += amount;
  if (type === 'topup') w.deposited += amount;
  if (type === 'purchase' || type === 'ticket' || type === 'addon_order') w.spent += -amount;
  if (type === 'refund') w.spent = Math.max(0, w.spent - amount);
  data.wallets[userId] = w;
  const entry = {
    id: `TX${String(nextId('tx')).padStart(6, '0')}`,
    userId, type, amount, balanceAfter: w.points, note, by, ref,
    at: new Date().toISOString()
  };
  data.ledger.push(entry);
  return entry;
}

/**
 * Runs several changes as one unit: if anything throws, every change is undone and nothing is saved;
 * otherwise everything is written to disk in a single save. Node runs this without interruption,
 * so two clicks can never interleave inside it.
 */
function atomic(fn) {
  const before = JSON.stringify(data);
  try {
    const out = fn();
    save();
    return out;
  } catch (err) {
    data = JSON.parse(before);
    throw err;
  }
}

/**
 * The only way points change from outside. amount is signed (+ add, - remove).
 * type: topup | purchase | ticket | addon_order | refund | admin_add | admin_remove
 * (test_add / test_remove only appear in the history of shops that used the old /ทดสอบ command)
 * Returns the ledger entry. Throws INSUFFICIENT_FUNDS when it would go below zero.
 */
function changePoints(userId, amount, type, opts = {}) {
  return atomic(() => applyPoints(userId, amount, type, opts));
}

function getLedger({ userId = null, type = null, limit = 10 } = {}) {
  const out = [];
  for (let i = data.ledger.length - 1; i >= 0 && out.length < limit; i--) {
    const e = data.ledger[i];
    if (userId && e.userId !== userId) continue;
    if (type && e.type !== type) continue;
    out.push(e);
  }
  return out;
}

function ledgerSince(sinceIso) {
  return data.ledger.filter(e => !sinceIso || e.at >= sinceIso);
}

// ---------- products ----------
function createProduct(fields) {
  const id = `MV-${String(nextId('product')).padStart(4, '0')}`;
  const product = {
    id, status: 'active', soldTo: null, post: null, file: null, link: null,
    createdAt: new Date().toISOString(), ...fields
  };
  data.products[id] = product;
  save();
  return { ...product };
}

function getProduct(id) { return data.products[id] ? { ...data.products[id] } : null; }
function listProducts(filter = {}) {
  return Object.values(data.products)
    .filter(p => (!filter.category || p.category === filter.category) && (!filter.status || p.status === filter.status))
    .map(p => ({ ...p }));
}
function updateProduct(id, patch) {
  if (!data.products[id]) return null;
  Object.assign(data.products[id], patch);
  save();
  return { ...data.products[id] };
}
function deleteProduct(id) {
  if (!data.products[id]) return false;
  delete data.products[id];
  save();
  return true;
}

// ---------- purchases ----------
function recordPurchase(userId, productId, price) {
  return atomic(() => pushPurchase(userId, productId, price, null));
}
function pushPurchase(userId, productId, price, txId) {
  const rec = { id: `P${Date.now().toString(36)}${Math.random().toString(36).slice(2, 5)}`, userId, productId, price, tx: txId, delivered: false, at: new Date().toISOString() };
  data.purchases.push(rec);
  return { ...rec };
}

/**
 * Buying in one step: take the points, record the purchase and mark an exclusive item sold.
 * Throws NOT_FOUND / NOT_ACTIVE / OWNED / INSUFFICIENT_FUNDS without changing anything.
 */
function buyProduct(userId, productId) {
  return atomic(() => {
    const p = data.products[productId];
    if (!p) throw new Error('NOT_FOUND');
    if (p.status !== 'active') { const e = new Error('NOT_ACTIVE'); e.status = p.status; throw e; }
    if (data.purchases.some(x => x.userId === userId && x.productId === productId)) throw new Error('OWNED');
    const entry = p.price > 0 ? applyPoints(userId, -p.price, 'purchase', { note: p.name, ref: p.id }) : null;
    const purchase = pushPurchase(userId, p.id, p.price, entry ? entry.id : null);
    if (p.mode === 'exclusive') Object.assign(p, { status: 'sold', soldTo: userId, soldAt: new Date().toISOString() });
    return { entry, purchase, product: { ...p } };
  });
}

function markDelivered(purchaseId) {
  const rec = data.purchases.find(x => x.id === purchaseId);
  if (!rec || rec.delivered) return;
  rec.delivered = true;
  rec.deliveredAt = new Date().toISOString();
  save();
}
function hasPurchased(userId, productId) {
  return data.purchases.some(p => p.userId === userId && p.productId === productId);
}
function purchasesOf(userId) {
  return data.purchases.filter(p => p.userId === userId);
}
function purchasesSince(sinceIso) {
  return data.purchases.filter(p => !sinceIso || p.at >= sinceIso);
}

// ---------- tickets ----------
function createTicket(fields) {
  const no = nextId('ticket');
  const t = { no, price: 0, paid: false, done: false, closed: false, createdAt: new Date().toISOString(), ...fields };
  data.tickets[t.threadId] = t;
  save();
  return { ...t };
}
function getTicket(threadId) { return data.tickets[threadId] ? { ...data.tickets[threadId] } : null; }
function updateTicket(threadId, patch) {
  if (!data.tickets[threadId]) return null;
  Object.assign(data.tickets[threadId], patch);
  save();
  return { ...data.tickets[threadId] };
}
// customer pays a commission ticket: points and the "paid" mark are saved together
function payTicket(threadId, userId, confirmedPrice = null) {
  return atomic(() => {
    const t = data.tickets[threadId];
    if (!t || t.userId !== userId || t.paid || !(t.price > 0)) throw new Error('NOT_PAYABLE');
    if (confirmedPrice !== null && Number.isFinite(confirmedPrice) && confirmedPrice !== t.price) throw new Error('NOT_PAYABLE');
    const entry = applyPoints(userId, -t.price, 'ticket', { note: `#${String(t.no).padStart(4, '0')}`, ref: threadId });
    Object.assign(t, { paid: true, paidWith: entry.id });
    return { entry, ticket: { ...t } };
  });
}
function openTicketsOf(userId) {
  return Object.values(data.tickets).filter(t => t.userId === userId && !t.closed);
}

// ---------- top-up requests (slips and vouchers waiting for staff) ----------
function createRequest(fields) {
  const id = `R${String(nextId('req')).padStart(5, '0')}`;
  const r = { id, status: 'pending', createdAt: new Date().toISOString(), ...fields, guildId: fields.guildId || context.guildId() || null };
  data.requests[id] = r;
  save();
  return { ...r };
}
function getRequest(id) { return data.requests[id] ? { ...data.requests[id] } : null; }
function updateRequest(id, patch) {
  if (!data.requests[id]) return null;
  Object.assign(data.requests[id], patch);
  save();
  return { ...data.requests[id] };
}
// staff approves a top-up: the request is closed and the points are added in one save
function approveRequest(id, by, amount, note) {
  return atomic(() => {
    const r = data.requests[id];
    if (!r || r.status !== 'pending') throw new Error('NOT_PENDING');
    const tx = applyPoints(r.userId, amount, 'topup', { note, ref: id, by });
    Object.assign(r, { status: 'approved', by, approvedAmount: amount, tx: tx.id, doneAt: new Date().toISOString() });
    return { tx, request: { ...r } };
  });
}
// The bot redeemed a voucher by itself. The request was saved as 'redeeming' BEFORE TrueMoney was asked,
// so a crash in between leaves a record that recoverRedeeming() hands to staff.
function finishRedeem(id, amount, note) {
  return atomic(() => {
    const r = data.requests[id];
    if (!r || r.status !== 'redeeming') throw new Error('NOT_REDEEMING');
    const tx = applyPoints(r.userId, amount, 'topup', { note, ref: id });
    Object.assign(r, { status: 'approved', by: 'auto', approvedAmount: amount, tx: tx.id, doneAt: new Date().toISOString() });
    return { tx, request: { ...r } };
  });
}
function redeemingRequests() {
  return Object.values(data.requests).filter(r => r.status === 'redeeming').map(r => ({ ...r }));
}
function pendingRequestsOf(userId) {
  return Object.values(data.requests).filter(r => r.userId === userId && r.status === 'pending');
}
// true when this voucher was already redeemed by the bot or is waiting for staff
function voucherSeen(code) {
  return data.ledger.some(e => e.ref === code) || (data.meta.wipedRefs || []).includes(code) ||
    Object.values(data.requests).some(r => r.voucher === code && r.status !== 'rejected' && r.status !== 'failed');
}
// the request that already used this slip image (sha256 of its bytes), if it is waiting or approved
function slipSeen(hash) {
  const r = Object.values(data.requests).find(x => x.slipHash === hash && (x.status === 'pending' || x.status === 'approved'));
  return r ? { ...r } : null;
}

// ---------- add-on orders (price calculator) ----------
// points are taken and the order is created together
function placeOrder(userId, { category, summary, total }) {
  return atomic(() => {
    const code = `AO-${String(nextId('order')).padStart(4, '0')}`;
    const entry = applyPoints(userId, -total, 'addon_order', { note: code, ref: code });
    const order = { code, userId, category, summary, total, status: 'waiting', tx: entry.id, createdAt: new Date().toISOString(), guildId: context.guildId() || null };
    data.orders[code] = order;
    return { entry, order: { ...order } };
  });
}
function getOrder(code) { return data.orders[code] ? { ...data.orders[code] } : null; }
function updateOrder(code, patch) {
  if (!data.orders[code]) return null;
  Object.assign(data.orders[code], patch);
  save();
  return { ...data.orders[code] };
}
// moves an order from one of `from` to `to`; null when it is no longer in one of those states
function moveOrder(code, from, to, patch = {}) {
  const o = data.orders[code];
  if (!o || !from.includes(o.status)) return null;
  return updateOrder(code, { ...patch, status: to });
}
// cancels an unfinished order and gives the points back, once only
function refundOrder(code, by, note) {
  return atomic(() => {
    const o = data.orders[code];
    if (!o || !['waiting', 'in_progress'].includes(o.status)) throw new Error('NOT_REFUNDABLE');
    const entry = applyPoints(o.userId, o.total, 'refund', { note: note || code, ref: `refund:${code}`, by });
    Object.assign(o, { status: 'cancelled', cancelledBy: by, refundTx: entry.id, doneAt: new Date().toISOString() });
    return { entry, order: { ...o } };
  });
}
function listOrders(statuses = null) {
  return Object.values(data.orders).filter(o => !statuses || statuses.includes(o.status)).map(o => ({ ...o }));
}
function ordersSince(sinceIso) {
  return Object.values(data.orders).filter(o => !sinceIso || o.createdAt >= sinceIso);
}

// ---------- 2.7: clearing one member (e.g. the owner's own test account) ----------
function memberSummary(userId) {
  return {
    points: (data.wallets[userId] && data.wallets[userId].points) || 0,
    history: data.ledger.filter(e => e.userId === userId).length,
    owned: data.purchases.filter(p => p.userId === userId).length,
    openOrders: Object.values(data.orders).filter(o => o.userId === userId && ['waiting', 'in_progress'].includes(o.status)).length
  };
}
// Removes a member's points, history and purchases (their library). A sealed copy of the data is saved first; with no
// copy nothing is removed (NO_BACKUP). Payment requests and add-on orders stay as records, and the codes in the removed
// history stay remembered, so a voucher can never be credited twice. Returns what was removed.
function wipeMember(userId) {
  if (!snapshot('before-wipe')) throw new Error('NO_BACKUP');
  return atomic(() => {
    const before = memberSummary(userId);
    const refs = data.ledger.filter(e => e.userId === userId && e.ref).map(e => e.ref);
    data.meta.wipedRefs = [...new Set([...(data.meta.wipedRefs || []), ...refs])];
    delete data.wallets[userId];
    data.ledger = data.ledger.filter(e => e.userId !== userId);
    data.purchases = data.purchases.filter(p => p.userId !== userId);
    return before;
  });
}

load();

module.exports = {
  DB_PATH, load, raw, replaceAll, normalize, readDataFile, snapshot,
  GUILD_KEYS, guildDefaults, mainGuildId, guildIds, textOverride, needsGuildSplit, applyGuildSplit,
  getSettings, updateSettings, getMeta, updateMeta,
  getWallet, changePoints, getLedger, ledgerSince,
  createProduct, getProduct, listProducts, updateProduct, deleteProduct,
  recordPurchase, buyProduct, markDelivered, hasPurchased, purchasesOf, purchasesSince,
  createTicket, getTicket, updateTicket, payTicket, openTicketsOf,
  createRequest, getRequest, updateRequest, approveRequest, finishRedeem, redeemingRequests, pendingRequestsOf, voucherSeen, slipSeen,
  placeOrder, getOrder, updateOrder, moveOrder, refundOrder, listOrders, ordersSince,
  memberSummary, wipeMember
};
