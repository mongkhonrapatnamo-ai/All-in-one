// utils/random.js
const crypto = require('crypto');

// ตัดตัวอักษรที่สับสนได้ง่าย (0, O, 1, I, L) ออก
const ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';

function randomCode(length) {
  const bytes = crypto.randomBytes(length);
  let output = '';
  for (let i = 0; i < length; i += 1) {
    output += ALPHABET[bytes[i] % ALPHABET.length];
  }
  return output;
}

module.exports = { randomCode };
