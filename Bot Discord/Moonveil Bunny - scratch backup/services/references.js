// services/references.js
// แปลงข้อความที่ลูกค้า/แอดมินกรอกให้เป็นรหัสอ้างอิงมาตรฐาน กันการใช้ซ้ำ
const { ShopError } = require('../utils/errors');

/**
 * ซองทรูมันนี่: รับลิงก์ (มีพารามิเตอร์ v=...) หรือรหัสล้วน
 * รูปแบบลิงก์ที่รองรับเป็นการคาดเดาจากโครงสร้างทั่วไป ควรทดสอบกับซองจริงก่อนใช้งาน
 */
function parseVoucherReference(raw) {
  const input = String(raw || '').trim();
  let code = null;

  try {
    code = new URL(input).searchParams.get('v');
  } catch {
    // ไม่ใช่ URL ที่สมบูรณ์ ลองหาจากข้อความต่อ
  }

  if (!code) {
    const match = input.match(/[?&]v=([A-Za-z0-9]+)/);
    code = match ? match[1] : null;
  }

  if (!code && /^[A-Za-z0-9]{8,}$/.test(input)) {
    code = input;
  }

  if (!code || !/^[A-Za-z0-9]{8,}$/.test(code)) {
    throw new ShopError('INVALID_VOUCHER', 'ลิงก์ซองทรูมันนี่ไม่ถูกต้อง กรุณาวางลิงก์ให้ครบ');
  }

  return { reference: `voucher:${code}`, code };
}

/** เลขอ้างอิงสลิปธนาคาร: ตัดช่องว่างและทำเป็นตัวพิมพ์ใหญ่ */
function normalizeSlipReference(raw) {
  const value = String(raw || '').replace(/\s+/g, '').toUpperCase();
  if (!/^[A-Z0-9-]{4,40}$/.test(value)) {
    throw new ShopError('INVALID_REFERENCE', 'เลขอ้างอิงสลิปไม่ถูกต้อง (ใช้ได้เฉพาะตัวอักษรและตัวเลข)');
  }
  return `slip:${value}`;
}

/** แปลงจำนวนเงินที่กรอก: ปัดลงเป็นจำนวนเต็ม (ตามกฎทศนิยมปัดลง) */
function parseAmount(raw, max) {
  const number = Number(String(raw || '').replace(/,/g, '').trim());
  if (!Number.isFinite(number)) {
    throw new ShopError('INVALID_AMOUNT', 'จำนวนพอยต์ต้องเป็นตัวเลข');
  }
  const amount = Math.floor(number);
  if (amount < 1) {
    throw new ShopError('INVALID_AMOUNT', 'จำนวนพอยต์ต้องมากกว่า 0');
  }
  if (amount > max) {
    throw new ShopError('AMOUNT_TOO_LARGE', `เติมได้สูงสุดครั้งละ ${max} พอยต์`);
  }
  return amount;
}

module.exports = { parseVoucherReference, normalizeSlipReference, parseAmount };
