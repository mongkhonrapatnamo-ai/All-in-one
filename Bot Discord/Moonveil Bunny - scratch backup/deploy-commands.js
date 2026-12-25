// deploy-commands.js
// ลงทะเบียนคำสั่ง slash ไปยังเซิร์ฟเวอร์ของร้าน (รันเมื่อเพิ่มหรือเปลี่ยนคำสั่ง)
const { REST, Routes } = require('discord.js');
const { env, validateEnv } = require('./config/env');
const { getCommandDefinitions } = require('./handlers');

async function main() {
  validateEnv();
  const body = getCommandDefinitions();
  const rest = new REST({ version: '10' }).setToken(env.DISCORD_BOT_TOKEN);

  // put จะแทนที่คำสั่งเดิมทั้งหมดของเซิร์ฟเวอร์นี้ จึงไม่มีคำสั่งค้างจากรอบก่อน
  await rest.put(Routes.applicationGuildCommands(env.CLIENT_ID, env.GUILD_ID), { body });

  console.log(`ลงทะเบียนคำสั่ง ${body.length} รายการสำเร็จ: ${body.map((item) => `/${item.name}`).join(', ')}`);
}

main().catch((err) => {
  console.error(`ลงทะเบียนคำสั่งไม่สำเร็จ: ${err.message}`);
  process.exit(1);
});
