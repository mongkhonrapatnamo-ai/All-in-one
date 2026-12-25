// services/pricing.js
// คิดราคาแอดออนแบบ pure function (ไม่แตะฐานข้อมูลหรือ Discord) เพื่อเทสต์ได้ง่าย
const { ShopError } = require('../utils/errors');

/**
 * สูตร: ยอดก่อนคูณ = ราคาเริ่มต้น + ผลรวมออปชันที่เลือก (ออปชันที่กรอกจำนวนคูณด้วยจำนวน)
 *       ยอดสุดท้าย = ยอดก่อนคูณ x ตัวคูณ แล้วปัดลงเป็นจำนวนเต็ม
 */
function computeAddonPrice({
  basePrice,
  options,
  selectedKeys = [],
  quantities = {},
  multiplier = 1,
  quantityMin = 1,
  quantityMax = 20,
}) {
  const optionByKey = new Map(options.map((option) => [option.key, option]));
  const lines = [{ label: 'ราคาเริ่มต้น', quantity: 1, unitPrice: basePrice, subtotal: basePrice }];
  let subtotal = basePrice;

  for (const key of selectedKeys) {
    const option = optionByKey.get(key);
    if (!option) {
      throw new ShopError('UNKNOWN_OPTION', `ไม่รู้จักออปชัน: ${key}`);
    }
    if (option.price === 0) continue; // "ไม่มีออปชัน" ไม่มีราคา

    let quantity = 1;
    if (option.quantity) {
      quantity = Number(quantities[key]);
      if (!Number.isSafeInteger(quantity) || quantity < quantityMin || quantity > quantityMax) {
        throw new ShopError(
          'QUANTITY_INVALID',
          `${option.label}: กรอกจำนวนได้ตั้งแต่ ${quantityMin} ถึง ${quantityMax} เท่านั้น`
        );
      }
    }

    const lineSubtotal = option.price * quantity;
    subtotal += lineSubtotal;
    lines.push({ label: option.label, quantity, unitPrice: option.price, subtotal: lineSubtotal });
  }

  const total = Math.floor(subtotal * multiplier);
  return { lines, subtotal, multiplier, total };
}

/** คืนรายการ key ของออปชันที่เลือกแล้วต้องกรอกจำนวน */
function requiredQuantityKeys(options, selectedKeys) {
  const quantityKeys = new Set(options.filter((option) => option.quantity).map((option) => option.key));
  return selectedKeys.filter((key) => quantityKeys.has(key));
}

module.exports = { computeAddonPrice, requiredQuantityKeys };
