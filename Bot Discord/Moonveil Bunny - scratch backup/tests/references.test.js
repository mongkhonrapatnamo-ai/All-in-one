// tests/references.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const {
  parseVoucherReference,
  normalizeSlipReference,
  parseAmount,
} = require('../services/references');

test('อ่านรหัสซองจากลิงก์ที่มีพารามิเตอร์ v', () => {
  const result = parseVoucherReference('https://gift.truemoney.com/campaign/?v=abcDEF12345');
  assert.equal(result.code, 'abcDEF12345');
  assert.equal(result.reference, 'voucher:abcDEF12345');
});

test('รับรหัสซองล้วนได้', () => {
  assert.equal(parseVoucherReference('abcDEF12345').code, 'abcDEF12345');
});

test('ลิงก์หรือข้อความที่ไม่มีรหัสซองจะถูกปฏิเสธ', () => {
  assert.throws(() => parseVoucherReference('hello'), { code: 'INVALID_VOUCHER' });
  assert.throws(() => parseVoucherReference('https://example.com/'), { code: 'INVALID_VOUCHER' });
});

test('เลขอ้างอิงสลิปถูกตัดช่องว่างและทำเป็นตัวพิมพ์ใหญ่', () => {
  assert.equal(normalizeSlipReference(' ab12 cd34 '), 'slip:AB12CD34');
});

test('เลขอ้างอิงสลิปที่มีอักขระแปลกจะถูกปฏิเสธ', () => {
  assert.throws(() => normalizeSlipReference('ab$$'), { code: 'INVALID_REFERENCE' });
});

test('parseAmount ปัดทศนิยมลง', () => {
  assert.equal(parseAmount('150.99', 1000), 150);
});

test('parseAmount ตัดเครื่องหมายคอมมาได้', () => {
  assert.equal(parseAmount('1,000', 5000), 1000);
});

test('parseAmount ต่ำกว่า 1 หรือไม่ใช่ตัวเลขจะถูกปฏิเสธ', () => {
  assert.throws(() => parseAmount('0.5', 100), { code: 'INVALID_AMOUNT' });
  assert.throws(() => parseAmount('abc', 100), { code: 'INVALID_AMOUNT' });
});

test('parseAmount เกินเพดานจะถูกปฏิเสธ', () => {
  assert.throws(() => parseAmount('101', 100), { code: 'AMOUNT_TOO_LARGE' });
});
