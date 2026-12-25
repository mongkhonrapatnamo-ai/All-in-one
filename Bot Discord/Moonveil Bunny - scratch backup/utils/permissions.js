// utils/permissions.js
// ตรวจสิทธิ์แอดมินด้วย role ID ที่กำหนดใน .env (ไม่ใช้สิทธิ์ Administrator)
const { env } = require('../config/env');

function memberRoleIds(member) {
  if (!member || !member.roles) return [];
  if (Array.isArray(member.roles)) return member.roles;
  if (member.roles.cache) return [...member.roles.cache.keys()];
  return [];
}

// ถ้าไม่ได้ตั้ง ADMIN_ROLE_IDS จะไม่มีใครเป็นแอดมิน (ปลอดภัยไว้ก่อน)
function isAdminMember(member) {
  const adminIds = env.ADMIN_ROLE_IDS;
  if (adminIds.length === 0) return false;
  return memberRoleIds(member).some((roleId) => adminIds.includes(roleId));
}

module.exports = { isAdminMember };
