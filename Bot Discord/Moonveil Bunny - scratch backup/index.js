// index.js
// จุดเริ่มต้นของบอท: ตรวจค่า .env -> เชื่อมฐานข้อมูล -> ล็อกอิน Discord -> รับคำสั่ง
const { Client, Events, GatewayIntentBits } = require('discord.js');
const { env, validateEnv } = require('./config/env');
const { connectDatabase, disconnectDatabase } = require('./services/db');
const { recoverPendingPurchases } = require('./services/purchases');
const { routeInteraction } = require('./handlers');
const { logAction, setSecrets } = require('./utils/logger');
const { replyError } = require('./utils/reply');

process.on('unhandledRejection', (reason) => {
  logAction(`unhandledRejection: ${reason && reason.stack ? reason.stack : reason}`, 'ERROR');
});

process.on('uncaughtException', (err) => {
  logAction(`uncaughtException: ${err.stack || err.message}`, 'ERROR');
  process.exit(1);
});

// ไม่ต้องใช้ privileged intent เพราะบอทร้านค้าไม่อ่านข้อความของใคร
const client = new Client({ intents: [GatewayIntentBits.Guilds] });

client.once(Events.ClientReady, async (readyClient) => {
  logAction(`บอทพร้อมทำงานในชื่อ ${readyClient.user.tag}`);
  try {
    await recoverPendingPurchases();
  } catch (err) {
    logAction(`กู้รายการซื้อที่ค้างไม่สำเร็จ: ${err.stack || err.message}`, 'ERROR');
  }
});

client.on(Events.InteractionCreate, async (interaction) => {
  try {
    await routeInteraction(interaction);
  } catch (err) {
    const label = interaction.customId || interaction.commandName || `type ${interaction.type}`;
    logAction(`จัดการ interaction (${label}) ผิดพลาด: ${err.stack || err.message}`, 'ERROR');
    if (interaction.isRepliable()) {
      await replyError(interaction, 'เกิดข้อผิดพลาดภายในระบบ กรุณาลองใหม่อีกครั้งค่ะ');
    }
  }
});

let shuttingDown = false;
async function shutdown(signal) {
  if (shuttingDown) return;
  shuttingDown = true;
  logAction(`กำลังปิดบอท (${signal})`);
  try {
    client.destroy();
    await disconnectDatabase();
  } catch (err) {
    logAction(`ปิดการเชื่อมต่อไม่สมบูรณ์: ${err.message}`, 'ERROR');
  }
  process.exit(0);
}

process.on('SIGINT', () => shutdown('SIGINT'));
process.on('SIGTERM', () => shutdown('SIGTERM'));

async function main() {
  validateEnv();
  setSecrets([env.DISCORD_BOT_TOKEN, env.MONGODB_URI]);
  await connectDatabase(env.MONGODB_URI);
  await client.login(env.DISCORD_BOT_TOKEN);
}

main().catch((err) => {
  logAction(`เริ่มบอทไม่สำเร็จ: ${err.message}`, 'ERROR');
  process.exit(1);
});
