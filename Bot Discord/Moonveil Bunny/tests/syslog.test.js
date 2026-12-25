// System log: secrets are hidden, repeats are dropped, messages reach the room picked in /ตั้งค่า
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const os = require('os');
const path = require('path');

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'moonveil-syslog-'));
process.env.MOONVEIL_DB_PATH = path.join(dir, 'database.json');
const db = require('../src/db.js');
// 2.6: settings live per server; with no server context they belong to the main server 'G'
db.applyGuildSplit({ guilds: {}, mainGuildId: 'G' });
const S = require('../src/syslog.js');

test('ซ่อน token และลิงก์ซองก่อนส่ง', () => {
  const fake = 'MTIzNDU2Nzg5MDEyMzQ1Njc4.GAbcde.' + 'x'.repeat(38);
  const out = S.clean(`token ${fake} ซอง https://gift.truemoney.com/campaign/?v=abcDEF123456`);
  assert.ok(!out.includes(fake));
  assert.ok(out.includes('[token]'));
  assert.ok(!out.includes('abcDEF123456'));
});

test('ส่งเข้าห้อง log ระบบที่ตั้งไว้ และข้อความซ้ำภายในนาทีเดียวส่งครั้งเดียว', async () => {
  const sent = [];
  const channels = { sys1: { isTextBased: () => true, send: async (m) => { sent.push(m); } } };
  S.attach({ channels: { fetch: async (id) => channels[id] || null } });
  db.updateSettings({ systemLogChannelId: 'sys1' });
  S.error('ทดสอบ', 'รายละเอียดเดียวกัน');
  S.error('ทดสอบ', 'รายละเอียดเดียวกัน');
  S.info('อีกเรื่อง', 'ข้อความอื่น');
  await new Promise((r) => setTimeout(r, 3000));
  assert.equal(sent.length, 2);
  assert.match(sent[0].embeds[0].data.title, /ทดสอบ/);
});

test('ไม่ได้ตั้งห้อง log ระบบ ใช้ห้องแจ้งเตือนแทน', async () => {
  const sent = [];
  S.attach({ channels: { fetch: async (id) => (id === 'money1' ? { isTextBased: () => true, send: async (m) => { sent.push(m); } } : null) } });
  db.updateSettings({ systemLogChannelId: null, logChannelId: 'money1' });
  S.warn('ใช้ห้องแจ้งเตือนแทน', 'x');
  await new Promise((r) => setTimeout(r, 1500));
  assert.equal(sent.length, 1);
});

test.after(() => fs.rmSync(dir, { recursive: true, force: true }));
