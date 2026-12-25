// config/env.js
// อ่านค่าจากไฟล์ .env (ดูรายการใน .env.example)
require('dotenv').config();

const REQUIRED_KEYS = [
  'DISCORD_BOT_TOKEN',
  'CLIENT_ID',
  'GUILD_ID',
  'MONGODB_URI',
  'STOREFRONT_CHANNEL_ID',
  'ADMIN_CHANNEL_ID',
  'ORDER_CHANNEL_ID',
  'TICKET_CATEGORY_ID',
  'FILE_VAULT_CHANNEL_ID',
  'ADMIN_ROLE_IDS',
];

function parseIdList(value) {
  return String(value || '')
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean);
}

const maxUpload = Number(process.env.MAX_UPLOAD_MB);

const env = {
  DISCORD_BOT_TOKEN: process.env.DISCORD_BOT_TOKEN || '',
  CLIENT_ID: process.env.CLIENT_ID || '',
  GUILD_ID: process.env.GUILD_ID || '',
  MONGODB_URI: process.env.MONGODB_URI || '',
  STOREFRONT_CHANNEL_ID: process.env.STOREFRONT_CHANNEL_ID || '',
  ADMIN_CHANNEL_ID: process.env.ADMIN_CHANNEL_ID || '',
  ORDER_CHANNEL_ID: process.env.ORDER_CHANNEL_ID || '',
  TICKET_CATEGORY_ID: process.env.TICKET_CATEGORY_ID || '',
  FILE_VAULT_CHANNEL_ID: process.env.FILE_VAULT_CHANNEL_ID || '',
  ADMIN_ROLE_IDS: parseIdList(process.env.ADMIN_ROLE_IDS),
  MAX_UPLOAD_MB: maxUpload > 0 ? maxUpload : 10,
};

/** ตรวจว่ากรอกค่าที่จำเป็นครบ ถ้าไม่ครบจะโยน error พร้อมชื่อตัวแปรที่ขาด */
function validateEnv() {
  const missing = REQUIRED_KEYS.filter((key) => {
    const value = env[key];
    return Array.isArray(value) ? value.length === 0 : !String(value).trim();
  });
  if (missing.length > 0) {
    throw new Error(`ยังไม่ได้ตั้งค่าในไฟล์ .env: ${missing.join(', ')}`);
  }
}

module.exports = { env, validateEnv, parseIdList };
