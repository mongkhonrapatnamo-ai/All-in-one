// utils/cooldown.js
// กันการกดรัวๆ ต่อผู้ใช้และต่อการกระทำ (อยู่ในหน่วยความจำ)
const lastUsed = new Map();

/**
 * คืน 0 ถ้าทำได้เลย
 * คืนจำนวนวินาทีที่ต้องรอ ถ้ายังอยู่ในช่วง cooldown
 */
function checkCooldown(userId, action, ms) {
  const key = `${userId}:${action}`;
  const now = Date.now();
  const elapsed = now - (lastUsed.get(key) || 0);

  if (elapsed < ms) {
    return Math.ceil((ms - elapsed) / 1000);
  }

  lastUsed.set(key, now);

  // ล้างรายการเก่าเป็นครั้งคราวไม่ให้หน่วยความจำโต
  if (lastUsed.size > 5000) {
    for (const [storedKey, time] of lastUsed) {
      if (now - time > 60000) lastUsed.delete(storedKey);
    }
  }
  return 0;
}

module.exports = { checkCooldown };
