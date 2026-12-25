// Add-on price calculator: price list and the pure pricing function (no Discord, no database, easy to test).
// Change prices or add options here; the calculator and the guide follow automatically.

const KINDS = {
  addon: {
    label: 'แอดออน',
    basePrice: 20,
    options: [
      { key: 'tail', label: 'จะงอยขยับ', price: 10 },
      { key: 'hair_physics', label: 'ผมฟิสิกส์', price: 45 },
      { key: 'glow_eyes', label: 'ตาเรืองแสง', price: 10 },
      { key: 'blink_eyes', label: 'ตากระพริบ', price: 40 },
      { key: 'bouncy_chest', label: 'อกเด้ง', price: 45 },
      { key: 'breathing_chest', label: 'อกหายใจ', price: 10 },
      { key: 'smooth_head', label: 'หัวสมูท', price: 50 },
      { key: 'eye_tracking', label: 'ตาตามกล้อง', price: 40 },
      { key: 'skin_follow', label: 'ตามสกิน', price: 40 },
      { key: 'bounce_body', label: 'ตัวเด้งดึ๋ง', price: 40 },
      { key: 'expression', label: 'สีหน้า (ต่อชิ้น)', price: 10, quantity: true },
      { key: 'ui', label: 'ใช้ UI', price: 20 },
      { key: 'store_model', label: 'ใช้โมเดลร้าน', price: 5 },
      { key: 'own_model', label: 'พกโมเดลมาเอง (ต่อชิ้น)', price: 1, quantity: true }
    ],
    // job type, pick one, applied after adding the options up
    multipliers: [
      { key: 'none', label: 'ไม่คูณ', value: 1 },
      { key: 'cheung', label: 'เชิง (คูณ 2)', value: 2 },
      { key: 'khad', label: 'ขาด (คูณ 4)', value: 4 }
    ]
  },
  addon_plus: {
    label: 'แอดออนพลัง',
    basePrice: 20,
    options: [
      { key: 'short_skill', label: 'สกิลแบบย่อใช้', price: 20 },
      { key: 'select_skill', label: 'สกิลแบบเลือก', price: 20 }
    ],
    multipliers: null
  }
};

const QTY_MIN = 1;
const QTY_MAX = 20;

class PriceError extends Error {}

/**
 * total = (base price + every chosen option, "per piece" options times their count) x job type, rounded down
 * selections: option keys · quantities: { key: count } · multiplierKey: key from multipliers
 */
function computePrice(kindKey, selections = [], quantities = {}, multiplierKey = 'none') {
  const kind = KINDS[kindKey];
  if (!kind) throw new PriceError('ไม่รู้จักประเภทงานนี้');
  const byKey = new Map(kind.options.map(o => [o.key, o]));
  const lines = [{ label: 'ราคาเริ่มต้น', qty: 1, subtotal: kind.basePrice }];
  let subtotal = kind.basePrice;
  for (const key of selections) {
    const o = byKey.get(key);
    if (!o) throw new PriceError(`ไม่รู้จักออปชัน ${key}`);
    let qty = 1;
    if (o.quantity) {
      qty = Number(quantities[key]);
      if (!Number.isSafeInteger(qty) || qty < QTY_MIN || qty > QTY_MAX) {
        throw new PriceError(`${o.label}: กรอกจำนวน ${QTY_MIN} ถึง ${QTY_MAX}`);
      }
    }
    lines.push({ label: o.label, qty, subtotal: o.price * qty });
    subtotal += o.price * qty;
  }
  const mults = kind.multipliers || [{ key: 'none', label: 'ไม่คูณ', value: 1 }];
  const mult = mults.find(m => m.key === multiplierKey) || mults[0];
  return { lines, subtotal, multiplier: mult.value, multiplierLabel: mult.label, total: Math.floor(subtotal * mult.value) };
}

// chosen options that still need a count typed in
function quantityKeys(kindKey, selections) {
  const kind = KINDS[kindKey];
  if (!kind) return [];
  const need = new Set(kind.options.filter(o => o.quantity).map(o => o.key));
  return selections.filter(k => need.has(k));
}

// the order text staff see in the queue and the customer sees in the summary
function summaryText(kindKey, price) {
  const lines = price.lines.map(l => `• ${l.label}${l.qty > 1 ? ` x${l.qty}` : ''} = ${l.subtotal}`);
  if (price.multiplier !== 1) lines.push(`• ประเภทงาน ${price.multiplierLabel}: ${price.subtotal} x${price.multiplier}`);
  lines.push(`**รวม ${price.total} พอยต์**`);
  return `หมวด ${KINDS[kindKey].label}\n${lines.join('\n')}`;
}

module.exports = { KINDS, QTY_MIN, QTY_MAX, PriceError, computePrice, quantityKeys, summaryText };
