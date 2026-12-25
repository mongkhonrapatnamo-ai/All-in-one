// Add-on price calculator: price list and the pure pricing function (no Discord, no database, easy to test).
// Change prices or add options here; the calculator and the guide follow automatically.
// Names are in locales/*.json: addon.kind.<kind>, addon.opt.<key>, addon.mult.<key>.
const I = require('./i18n.js');

const KINDS = {
  addon: {
    basePrice: 20,
    options: [
      { key: 'tail', price: 10 },
      { key: 'hair_physics', price: 45 },
      { key: 'glow_eyes', price: 10 },
      { key: 'blink_eyes', price: 40 },
      { key: 'bouncy_chest', price: 45 },
      { key: 'breathing_chest', price: 10 },
      { key: 'smooth_head', price: 50 },
      { key: 'eye_tracking', price: 40 },
      { key: 'skin_follow', price: 40 },
      { key: 'bounce_body', price: 40 },
      { key: 'expression', price: 10, quantity: true },
      { key: 'ui', price: 20 },
      { key: 'store_model', price: 5 },
      { key: 'own_model', price: 1, quantity: true }
    ],
    // job type, pick one, applied after adding the options up
    multipliers: [
      { key: 'none', value: 1 },
      { key: 'cheung', value: 2 },
      { key: 'khad', value: 4 }
    ]
  },
  addon_plus: {
    basePrice: 20,
    options: [
      { key: 'short_skill', price: 20 },
      { key: 'select_skill', price: 20 }
    ],
    multipliers: null
  }
};

const kindLabel = (k, lang) => I.t(`addon.kind.${k}`, null, lang);
const optLabel = (k, lang) => I.t(`addon.opt.${k}`, null, lang);
const multLabel = (k, lang) => I.t(`addon.mult.${k}`, null, lang);

// .label kept on the data so older code that reads it still works; read when used (2.7.1), so a server's own wording shows
const liveLabel = (obj, fn) => Object.defineProperty(obj, 'label', { get: fn, enumerable: true, configurable: true });
for (const [k, kind] of Object.entries(KINDS)) {
  kind.key = k;
  liveLabel(kind, () => kindLabel(k));
  for (const o of kind.options) liveLabel(o, () => optLabel(o.key));
  for (const m of kind.multipliers || []) liveLabel(m, () => multLabel(m.key));
}

const QTY_MIN = 1;
const QTY_MAX = 20;

class PriceError extends Error {}

/**
 * total = (base price + every chosen option, "per piece" options times their count) x job type, rounded down
 * selections: option keys · quantities: { key: count } · multiplierKey: key from multipliers
 */
function computePrice(kindKey, selections = [], quantities = {}, multiplierKey = 'none', lang = 'th') {
  const kind = KINDS[kindKey];
  if (!kind) throw new PriceError(I.t('addon.err.kind', null, lang));
  const byKey = new Map(kind.options.map(o => [o.key, o]));
  const lines = [{ label: I.t('addon.base', null, lang), qty: 1, subtotal: kind.basePrice }];
  let subtotal = kind.basePrice;
  for (const key of selections) {
    const o = byKey.get(key);
    if (!o) throw new PriceError(I.t('addon.err.opt', { key }, lang));
    let qty = 1;
    if (o.quantity) {
      qty = Number(quantities[key]);
      if (!Number.isSafeInteger(qty) || qty < QTY_MIN || qty > QTY_MAX) {
        throw new PriceError(I.t('addon.err.qty', { label: optLabel(o.key, lang), min: QTY_MIN, max: QTY_MAX }, lang));
      }
    }
    lines.push({ label: optLabel(o.key, lang), qty, subtotal: o.price * qty });
    subtotal += o.price * qty;
  }
  const mults = kind.multipliers || [{ key: 'none', value: 1 }];
  const mult = mults.find(m => m.key === multiplierKey) || mults[0];
  return { lines, subtotal, multiplier: mult.value, multiplierKey: mult.key, multiplierLabel: multLabel(mult.key, lang), total: Math.floor(subtotal * mult.value) };
}

// chosen options that still need a count typed in
function quantityKeys(kindKey, selections) {
  const kind = KINDS[kindKey];
  if (!kind) return [];
  const need = new Set(kind.options.filter(o => o.quantity).map(o => o.key));
  return selections.filter(k => need.has(k));
}

// the order text staff see in the queue and the customer sees in the summary
function summaryText(kindKey, price, lang = 'th') {
  const lines = price.lines.map(l => `• ${l.label}${l.qty > 1 ? ` x${l.qty}` : ''} = ${l.subtotal}`);
  if (price.multiplier !== 1) lines.push(I.t('addon.sum.mult', { label: price.multiplierLabel, subtotal: price.subtotal, mult: price.multiplier }, lang));
  lines.push(I.t('addon.sum.total', { total: price.total }, lang));
  return `${I.t('addon.sum.head', { kind: kindLabel(kindKey, lang) }, lang)}\n${lines.join('\n')}`;
}

module.exports = { KINDS, QTY_MIN, QTY_MAX, PriceError, computePrice, quantityKeys, summaryText, kindLabel, optLabel, multLabel };
