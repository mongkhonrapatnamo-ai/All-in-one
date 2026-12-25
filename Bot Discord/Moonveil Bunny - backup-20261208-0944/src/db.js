// Moonveil bunny - tiny JSON database (one file, written atomically after every change)
const fs = require('fs');
const path = require('path');

// MOONVEIL_DB_PATH lets tests use a temporary file instead of the real shop data
const DB_PATH = process.env.MOONVEIL_DB_PATH || path.resolve(__dirname, '..', 'data', 'database.json');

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
      topupMode: 'auto',         // auto = redeem TrueMoney vouchers by itself, manual = staff approves every voucher
      templates: {},             // custom texts, see templates.js
      panelImages: {},           // panel kind -> stored image
      payMethods: [],            // bank / PromptPay QR codes
      emojis: {}                 // :name: -> <:name:id> overrides
    },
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

function normalize(raw) {
  raw = isObj(raw) ? raw : {};
  const base = emptyData();
  const d = { ...base, ...raw };
  for (const k of ['meta', 'settings', 'counters']) d[k] = { ...base[k], ...(isObj(raw[k]) ? raw[k] : {}) };
  for (const k of ['wallets', 'products', 'tickets', 'requests', 'orders']) d[k] = isObj(raw[k]) ? raw[k] : {};
  for (const k of ['ledger', 'purchases']) d[k] = Array.isArray(raw[k]) ? raw[k] : [];
  const s = d.settings;
  for (const k of ['staffRoles', 'templates', 'panelImages', 'emojis']) if (!isObj(s[k])) s[k] = {};
  if (!Array.isArray(s.payMethods)) s.payMethods = [];
  if (!Number.isInteger(s.moneyCap) || s.moneyCap < 0) s.moneyCap = 5000;
  if (s.topupMode !== 'manual') s.topupMode = 'auto';
  // the old "admin role" keeps every staff permission so nothing breaks after the update
  if (s.adminRoleId && !Object.keys(s.staffRoles).length) s.staffRoles[s.adminRoleId] = ['all'];
  s.adminRoleId = null;
  d.version = 2;
  return d;
}

function load() {
  fs.mkdirSync(path.dirname(DB_PATH), { recursive: true });
  if (fs.existsSync(DB_PATH)) {
    try {
      data = normalize(JSON.parse(fs.readFileSync(DB_PATH, 'utf8')));
      save();
      return;
    } catch (err) {
      const broken = DB_PATH + '.broken-' + Date.now();
      fs.copyFileSync(DB_PATH, broken);
      console.error(`[DB] database.json อ่านไม่ได้ เก็บสำเนาไว้ที่ ${broken} แล้วเริ่มใหม่`);
    }
  }
  data = emptyData();
  save();
}

function save() {
  const tmp = DB_PATH + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(data, null, 1), 'utf8');
  fs.renameSync(tmp, DB_PATH);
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
function getSettings() { return { ...data.settings }; }
function updateSettings(patch) { Object.assign(data.settings, patch); save(); return getSettings(); }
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
    const entry = applyPoints(userId, -t.price, 'ticket', { note: `ตั๋ว #${String(t.no).padStart(4, '0')}`, ref: threadId });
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
  const r = { id, status: 'pending', createdAt: new Date().toISOString(), ...fields };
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
function pendingRequestsOf(userId) {
  return Object.values(data.requests).filter(r => r.userId === userId && r.status === 'pending');
}
// true when this voucher was already redeemed by the bot or is waiting for staff
function voucherSeen(code) {
  return data.ledger.some(e => e.ref === code) ||
    Object.values(data.requests).some(r => r.voucher === code && r.status !== 'rejected' && r.status !== 'failed');
}

// ---------- add-on orders (price calculator) ----------
// points are taken and the order is created together
function placeOrder(userId, { category, summary, total }) {
  return atomic(() => {
    const code = `AO-${String(nextId('order')).padStart(4, '0')}`;
    const entry = applyPoints(userId, -total, 'addon_order', { note: `ออเดอร์ ${code}`, ref: code });
    const order = { code, userId, category, summary, total, status: 'waiting', tx: entry.id, createdAt: new Date().toISOString() };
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
    const entry = applyPoints(o.userId, o.total, 'refund', { note: note || `คืนพอยต์ ${code}`, ref: `refund:${code}`, by });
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

load();

module.exports = {
  DB_PATH, raw, replaceAll, normalize,
  getSettings, updateSettings, getMeta, updateMeta,
  getWallet, changePoints, getLedger, ledgerSince,
  createProduct, getProduct, listProducts, updateProduct, deleteProduct,
  recordPurchase, buyProduct, markDelivered, hasPurchased, purchasesOf, purchasesSince,
  createTicket, getTicket, updateTicket, payTicket, openTicketsOf,
  createRequest, getRequest, updateRequest, approveRequest, pendingRequestsOf, voucherSeen,
  placeOrder, getOrder, updateOrder, moveOrder, refundOrder, listOrders, ordersSince
};
