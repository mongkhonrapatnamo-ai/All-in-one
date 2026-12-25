// tests/pricing.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const shop = require('../config/shop');
const { computeAddonPrice, requiredQuantityKeys } = require('../services/pricing');

const addon = shop.addon;
const base = {
  basePrice: addon.basePrice,
  options: addon.options,
  quantityMin: addon.quantityMin,
  quantityMax: addon.quantityMax,
};

test('ไม่เลือกออปชันได้ราคาเริ่มต้น', () => {
  const result = computeAddonPrice({ ...base, selectedKeys: [] });
  assert.equal(result.subtotal, 20);
  assert.equal(result.total, 20);
});

test('ออปชัน none ไม่คิดราคา', () => {
  const result = computeAddonPrice({ ...base, selectedKeys: ['none'] });
  assert.equal(result.total, 20);
});

test('รวมราคาออปชันที่เลือก', () => {
  // ราคาเริ่มต้น 20 + จะงอยขยับ 10 + ใช้ UI 20
  const result = computeAddonPrice({ ...base, selectedKeys: ['tail', 'ui'] });
  assert.equal(result.subtotal, 50);
  assert.equal(result.total, 50);
});

test('ออปชันที่กรอกจำนวนคูณด้วยจำนวน', () => {
  // สีหน้า 10 พอยต์ต่อชิ้น x 3 ชิ้น = 30
  const result = computeAddonPrice({ ...base, selectedKeys: ['expression'], quantities: { expression: 3 } });
  assert.equal(result.subtotal, 50);
});

test('ตัวคูณ ขาด x4 และ เชิง x2 คูณหลังรวมยอด', () => {
  const khad = computeAddonPrice({ ...base, selectedKeys: ['tail'], multiplier: 4 });
  assert.equal(khad.total, (20 + 10) * 4);

  const cheung = computeAddonPrice({ ...base, selectedKeys: ['tail'], multiplier: 2 });
  assert.equal(cheung.total, (20 + 10) * 2);
});

test('จำนวนที่อยู่นอกช่วงหรือไม่ได้กรอกจะถูกปฏิเสธ', () => {
  const isQuantityError = (err) => err.code === 'QUANTITY_INVALID';
  assert.throws(() => computeAddonPrice({ ...base, selectedKeys: ['expression'], quantities: { expression: 0 } }), isQuantityError);
  assert.throws(() => computeAddonPrice({ ...base, selectedKeys: ['expression'], quantities: { expression: 21 } }), isQuantityError);
  assert.throws(() => computeAddonPrice({ ...base, selectedKeys: ['expression'], quantities: {} }), isQuantityError);
});

test('ออปชันที่ไม่รู้จักจะถูกปฏิเสธ', () => {
  assert.throws(() => computeAddonPrice({ ...base, selectedKeys: ['no_such_option'] }), { code: 'UNKNOWN_OPTION' });
});

test('requiredQuantityKeys คืนเฉพาะออปชันที่ต้องกรอกจำนวนและถูกเลือก', () => {
  const keys = requiredQuantityKeys(addon.options, ['tail', 'expression', 'own_model']).sort();
  assert.deepEqual(keys, ['expression', 'own_model']);
});
