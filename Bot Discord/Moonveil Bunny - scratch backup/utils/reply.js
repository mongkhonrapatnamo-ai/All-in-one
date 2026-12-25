// utils/reply.js
// ตอบกลับ interaction แบบ ephemeral (เห็นเฉพาะผู้กด)
const { MessageFlags } = require('discord.js');
const { logAction } = require('./logger');

async function replyEphemeral(interaction, payload) {
  const data = typeof payload === 'string' ? { content: payload } : payload;
  const options = { ...data, flags: MessageFlags.Ephemeral };

  if (interaction.deferred || interaction.replied) {
    return interaction.followUp(options);
  }
  return interaction.reply(options);
}

async function replyError(interaction, message) {
  try {
    await replyEphemeral(interaction, { content: `❌ ${message}` });
  } catch (err) {
    logAction(`ตอบกลับผู้ใช้ไม่สำเร็จ: ${err.message}`, 'ERROR');
  }
}

module.exports = { replyEphemeral, replyError };
