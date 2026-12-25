// utils/errors.js
// error ที่แสดงข้อความให้ผู้ใช้เห็นได้โดยตรง
class ShopError extends Error {
  constructor(code, message) {
    super(message);
    this.name = 'ShopError';
    this.code = code;
  }
}

module.exports = { ShopError };
