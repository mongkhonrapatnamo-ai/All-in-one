const fs = require('fs').promises;
const path = require('path');
const { logAction } = require('./logger');

const whitelist = new Map();

// ตรวจสอบ Whitelist
function isWhitelisted(guildId, userId) {
  const guildWhitelist = whitelist.get(guildId);
  return guildWhitelist ? guildWhitelist.has(userId) : false;
}

// เพิ่มเข้า Whitelist
function addToWhitelist(guildId, userId) {
  if (!whitelist.has(guildId)) {
    whitelist.set(guildId, new Set());
  }
  whitelist.get(guildId)?.add(userId);
}

// ลบออกจาก Whitelist
function removeFromWhitelist(guildId, userId) {
  whitelist.get(guildId)?.delete(userId);
}

// ดึงรายชื่อ Whitelist
function getWhitelist(guildId) {
  return whitelist.get(guildId) || new Set();
}

// บันทึก Whitelist
async function saveWhitelist() {
  try {
    await fs.mkdir('config', { recursive: true });
    const filepath = path.join('config', 'whitelist.json');

    const data = {};
    whitelist.forEach((users, guildId) => {
      data[guildId] = Array.from(users);
    });

    await fs.writeFile(filepath, JSON.stringify(data, null, 2), 'utf-8');
    logAction('💾 บันทึกรายชื่อยกเว้น');
  } catch (error) {
    logAction(`❌ ไม่สามารถบันทึกรายชื่อยกเว้น: ${error}`);
  }
}

// โหลด Whitelist
async function loadWhitelist() {
  const filepath = path.join('config', 'whitelist.json');
  try {
    const content = await fs.readFile(filepath, 'utf-8');
    const data = JSON.parse(content);

    Object.entries(data).forEach(([guildId, users]) => {
      whitelist.set(guildId, new Set(users));
    });

    logAction(`📂 โหลดรายชื่อยกเว้น: ${whitelist.size} เซิร์ฟเวอร์`);
  } catch (error) {
    logAction(`❌ ไม่สามารถโหลดรายชื่อยกเว้น: ${error}`);
  }
}

// เริ่มต้น Whitelist สำหรับเซิร์ฟเวอร์
function initializeWhitelist(guild, botId) {
  if (!whitelist.has(guild.id)) {
    whitelist.set(guild.id, new Set());
  }
  addToWhitelist(guild.id, guild.ownerId);
  addToWhitelist(guild.id, botId);
}

module.exports = {
  isWhitelisted,
  addToWhitelist,
  removeFromWhitelist,
  getWhitelist,
  saveWhitelist,
  loadWhitelist,
  initializeWhitelist
};