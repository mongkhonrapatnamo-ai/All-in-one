// utils/format.js
function formatPoints(value) {
  return `${Number(value).toLocaleString('en-US')} พอยต์`;
}

// ปิดบังรหัสอ้างอิง (ซองทรูมันนี่/สลิป) ก่อนนำไปแสดงหรือ log
function maskReference(reference) {
  const text = String(reference || '');
  if (text.length <= 10) return '****';
  return `${text.slice(0, 6)}...${text.slice(-4)}`;
}

module.exports = { formatPoints, maskReference };
