// Who may use which staff tool.
// Owner = the server owner + user IDs in OWNER_IDS (.env). Owners can do everything.
// Special roles (CEO, รองCEO, ...) only get what the owner grants with /สิทธิ์ ให้
// Discord's own Administrator permission does NOT unlock the bot by itself.
const db = require('./db.js');

const PERMS = {
  products: 'ลงขาย แก้ไข ปิด/เปิด ลบสินค้า',
  money_view: 'ดูพอยต์และประวัติเงินของสมาชิก',
  money_edit: 'เพิ่ม/หักพอยต์สมาชิก',
  topup_approve: 'ยืนยันคำขอเติมเงิน (สลิป/ซอง)',
  sales: 'ดูยอดขาย',
  panels: 'โพสต์/แก้แผงและประกาศ แก้ข้อความร้าน',
  mention: 'แท็ก @everyone / @here ในประกาศ',
  tickets: 'จัดการตั๋วสั่งทำ (ตั้งราคา ปิดตั๋ว)',
  orders: 'จัดการคิวงานแอดออน (รับงาน ปิดงาน ยกเลิกคืนพอยต์)',
  settings: 'ตั้งค่าห้อง ช่องทางโอน ตรวจระบบ',
  backup: 'ส่งไฟล์สำรองข้อมูล',
  profile: 'เปลี่ยนชื่อร้าน ชื่อ/รูปบอท'
};
const OWNER = 'OWNER';

function ownerIds() {
  return String(process.env.OWNER_IDS || '').split(/[,\s]+/).filter(x => /^\d{15,22}$/.test(x));
}

function isOwner(i) {
  const uid = i.user && i.user.id;
  if (!uid) return false;
  if (ownerIds().includes(uid)) return true;
  const g = i.guild;
  return !!(g && g.ownerId === uid);
}

function roleIdsOf(member) {
  if (!member) return [];
  const r = member.roles;
  if (r && r.cache) return [...r.cache.keys()];
  if (Array.isArray(r)) return r;
  return [];
}

function permsOf(i) {
  const out = new Set();
  if (isOwner(i)) { Object.keys(PERMS).forEach(k => out.add(k)); return out; }
  const staff = db.getSettings().staffRoles || {};
  for (const rid of roleIdsOf(i.member)) {
    for (const p of staff[rid] || []) {
      if (p === 'all') Object.keys(PERMS).forEach(k => out.add(k));
      else if (PERMS[p]) out.add(p);
    }
  }
  return out;
}

function can(i, perm) {
  if (perm === OWNER) return isOwner(i);
  return permsOf(i).has(perm);
}

function isStaff(i) {
  return permsOf(i).size > 0;
}

// role IDs that hold a permission (used to ping the right people)
function rolesWith(perm) {
  const staff = db.getSettings().staffRoles || {};
  return Object.entries(staff).filter(([, list]) => list.includes('all') || list.includes(perm)).map(([id]) => id);
}

function denied(i, perm) {
  const what = perm === OWNER ? 'เจ้าของร้านเท่านั้น' : `ยศที่มีสิทธิ์ **${PERMS[perm] || perm}**`;
  const msg = { content: `คำสั่งนี้ใช้ได้เฉพาะ${what}ค่ะ\n-# เจ้าของร้านให้สิทธิ์ได้ด้วย /สิทธิ์ ให้`, flags: 64 };
  if (i.deferred || i.replied) return i.followUp(msg);
  return i.reply(msg);
}

module.exports = { PERMS, OWNER, isOwner, permsOf, can, isStaff, rolesWith, denied, ownerIds };
