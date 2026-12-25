// Add-on price calculator (pure function, no Discord or database)
const test = require('node:test');
const assert = require('node:assert/strict');
const A = require('../src/addon.js');

test('ไม่เลือกออปชัน = ราคาเริ่มต้น', () => {
  assert.equal(A.computePrice('addon', []).total, 20);
  assert.equal(A.computePrice('addon_plus', []).total, 20);
});

test('รวมออปชันแล้วคูณประเภทงาน', () => {
  // 20 + ผมฟิสิกส์ 45 + ตาเรืองแสง 10 = 75, เชิง x2 = 150
  assert.equal(A.computePrice('addon', ['hair_physics', 'glow_eyes'], {}, 'cheung').total, 150);
  // ขาด x4
  assert.equal(A.computePrice('addon', ['hair_physics', 'glow_eyes'], {}, 'khad').total, 300);
});

test('ออปชันต่อชิ้นคูณจำนวน', () => {
  // 20 + สีหน้า 10 x3 + พกโมเดลมาเอง 1 x5 = 55
  const p = A.computePrice('addon', ['expression', 'own_model'], { expression: 3, own_model: 5 });
  assert.equal(p.total, 55);
});

test('จำนวนผิดถูกปฏิเสธ', () => {
  assert.throws(() => A.computePrice('addon', ['expression'], { expression: 0 }), A.PriceError);
  assert.throws(() => A.computePrice('addon', ['expression'], { expression: 21 }), A.PriceError);
  assert.throws(() => A.computePrice('addon', ['expression'], { expression: 1.5 }), A.PriceError);
  assert.throws(() => A.computePrice('addon', ['expression'], {}), A.PriceError);
});

test('ออปชันหรือประเภทที่ไม่รู้จักถูกปฏิเสธ', () => {
  assert.throws(() => A.computePrice('addon', ['nope']), A.PriceError);
  assert.throws(() => A.computePrice('nope', []), A.PriceError);
});

test('แอดออนพลังไม่มีตัวคูณ', () => {
  assert.equal(A.computePrice('addon_plus', ['short_skill'], {}, 'khad').total, 40);
});

test('quantityKeys คืนเฉพาะออปชันที่ต้องกรอกจำนวน', () => {
  assert.deepEqual(A.quantityKeys('addon', ['tail', 'expression', 'own_model']), ['expression', 'own_model']);
});
