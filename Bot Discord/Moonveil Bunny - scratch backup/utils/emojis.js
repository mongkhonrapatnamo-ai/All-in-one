// utils/emojis.js
// อีโมจิที่บอทใช้ทั้งร้าน แก้ค่าที่นี่ได้
// ใส่ได้ทั้งอีโมจิ unicode (เช่น '🔥') และ custom emoji รูปแบบ '<:ชื่อ:ID>'
// ห้ามใส่ shortcode แบบ ':fire:' เพราะบอทส่งออกไปจะแสดงเป็นข้อความดิบ

const EMOJI = {
  note: '📝',
  fire: '🔥',
  pinned: '📌',
  moon: '🌙',
  warn: '⚠️',
  hourglass: '⏳',
  bunny: '🐰',
  ribbon: '🎀',
  wing1: '✨',
  wing2: '✨',
  receipt: '🧾',
  shop: '🛍️',
  topup: '💰',
  balance: '🏦',
  ticket: '🎫',
  inventory: '📦',
  check: '✅',
  cross: '❌',
};

function emo(name) {
  return EMOJI[name] || '';
}

module.exports = { EMOJI, emo };
