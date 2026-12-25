// utils/notify.js
// ส่ง DM หาลูกค้าแบบ best effort (ถ้าส่งไม่ได้จะแค่ log ไม่ทำให้ขั้นตอนหลักพัง)
const { logAction } = require('./logger');

async function notifyUser(client, userId, content) {
  try {
    const user = await client.users.fetch(userId);
    await user.send(content);
    return true;
  } catch (err) {
    logAction(`ส่ง DM หาผู้ใช้ ${userId} ไม่สำเร็จ: ${err.message}`, 'ERROR');
    return false;
  }
}

module.exports = { notifyUser };
