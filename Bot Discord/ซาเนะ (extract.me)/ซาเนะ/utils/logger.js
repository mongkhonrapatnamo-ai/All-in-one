const fs = require('fs').promises;
const path = require('path');
const { ChannelType, EmbedBuilder, PermissionFlagsBits } = require('discord.js');

const logChannels = new Map();

// บันทึก Log
async function logAction(message) {
  const timestamp = new Date().toISOString().replace('T', ' ').substring(0, 19);
  console.log(`[${timestamp}] ${message}`);

  try {
    const logsDir = 'logs';
    await fs.mkdir(logsDir, { recursive: true });

    const today = new Date().toISOString().split('T')[0];
    const logFile = path.join(logsDir, `${today}.log`);

    await fs.appendFile(logFile, `[${timestamp}] ${message}\n`, 'utf-8');
  } catch (error) {
    console.error('ไม่สามารถบันทึก log:', error);
  }
}

// สร้างห้อง Log ของบอท
async function createLogChannel(guild) {
  try {
    // ตรวจสอบว่ามีห้อง "🛡️┃ซาเนะ-ล็อก" อยู่แล้วหรือไม่
    const existingChannel = guild.channels.cache.find(
      ch => ch.name === '🛡️┃ซาเนะ-ล็อก' && ch.type === ChannelType.GuildText
    );

    if (existingChannel) {
      logChannels.set(guild.id, existingChannel.id);
      await saveLogChannels();
      return existingChannel;
    }

    // สร้างห้องใหม่
    const logChannel = await guild.channels.create({
      name: '🛡️┃ซาเนะ-ล็อก',
      type: ChannelType.GuildText,
      topic: '📋 ห้องแจ้งเตือนของบอท ซาเนะ | ระบบป้องกัน ShieldCore',
      permissionOverwrites: [
        {
          id: guild.roles.everyone,
          deny: [PermissionFlagsBits.SendMessages],
          allow: [PermissionFlagsBits.ViewChannel]
        }
      ],
      reason: '[ซาเนะ] สร้างห้องแจ้งเตือนอัตโนมัติค่ะ'
    });

    logChannels.set(guild.id, logChannel.id);
    await saveLogChannels();

    // ส่งข้อความต้อนรับ
    const welcomeEmbed = new EmbedBuilder()
      .setTitle('💖 สวัสดีค่ะ! ฉันชื่อซาเนะ')
      .setDescription('ห้องนี้จะใช้สำหรับแจ้งเตือนเมื่อมีคนพยายามทำร้ายเซิร์ฟเวอร์ของคุณค่ะ')
      .setColor(0xFF69B4)
      .addFields(
        { 
          name: '📢 การแจ้งเตือนที่จะได้รับ', 
          value: '• การสร้าง/ลบช่องผิดปกติ\n• การสร้าง/ลบยศผิดปกติ\n• การแก้ไขสิทธิ์เป็น Admin\n• การเชิญบอทไม่ได้รับอนุญาต\n• การส่งข้อความสแปม\n• และอื่นๆ อีกมากมายค่ะ', 
          inline: false 
        },
        { 
          name: '💡 คำแนะนำ', 
          value: 'ห้องนี้จะถูกสร้างขึ้นอัตโนมัติเมื่อคุณใช้คำสั่ง `/setlog` ค่ะ\nถ้าไม่ต้องการให้แจ้งเตือนก็สามารถลบห้องนี้ได้เลยค่ะ', 
          inline: false 
        }
      )
      .setFooter({ text: 'ShieldCore Protection System • ซาเนะจะดูแลเซิร์ฟของคุณค่ะ 💕' })
      .setTimestamp();

    await logChannel.send({ embeds: [welcomeEmbed] });
    
    logAction(`📢 สร้างห้อง log สำหรับ ${guild.name}: #${logChannel.name}`);
    return logChannel;

  } catch (error) {
    logAction(`❌ ไม่สามารถสร้างห้อง log: ${error}`);
    return null;
  }
}

// บันทึกการตั้งค่า Log Channels
async function saveLogChannels() {
  try {
    await fs.mkdir('config', { recursive: true });
    const filepath = path.join('config', 'log_channels.json');

    const data = {};
    logChannels.forEach((channelId, guildId) => {
      data[guildId] = channelId;
    });

    await fs.writeFile(filepath, JSON.stringify(data, null, 2), 'utf-8');
    logAction('💾 บันทึกการตั้งค่าห้อง log');
  } catch (error) {
    logAction(`❌ ไม่สามารถบันทึกการตั้งค่าห้อง log: ${error}`);
  }
}

// โหลดการตั้งค่า Log Channels
async function loadLogChannels() {
  const filepath = path.join('config', 'log_channels.json');
  try {
    const content = await fs.readFile(filepath, 'utf-8');
    const data = JSON.parse(content);

    Object.entries(data).forEach(([guildId, channelId]) => {
      logChannels.set(guildId, channelId);
    });

    logAction(`📂 โหลดการตั้งค่าห้อง log: ${logChannels.size} เซิร์ฟเวอร์`);
  } catch (error) {
    logAction(`❌ ไม่สามารถโหลดการตั้งค่าห้อง log: ${error}`);
  }
}

// ส่งการแจ้งเตือนไปยังห้อง Log
async function sendToLogChannel(guild, embed) {
  try {
    const logChannelId = logChannels.get(guild.id);
    
    // ถ้าไม่มีห้อง log ตั้งค่าไว้ ไม่ต้องส่ง
    if (!logChannelId) {
      return;
    }

    const logChannel = guild.channels.cache.get(logChannelId);

    // ถ้าห้อง log ถูกลบไปแล้ว
    if (!logChannel) {
      logChannels.delete(guild.id);
      await saveLogChannels();
      return;
    }

    await logChannel.send({ embeds: [embed] });
  } catch (error) {
    logAction(`❌ ไม่สามารถส่งไปยังห้อง log: ${error}`);
  }
}

// ตั้งค่าห้อง Log
function setLogChannel(guildId, channelId) {
  logChannels.set(guildId, channelId);
}

// ยกเลิกการตั้งค่าห้อง Log
function unsetLogChannel(guildId) {
  logChannels.delete(guildId);
}

// ดึงข้อมูลห้อง Log
function getLogChannel(guildId) {
  return logChannels.get(guildId);
}

module.exports = {
  logAction,
  saveLogChannels,
  loadLogChannels,
  sendToLogChannel,
  setLogChannel,
  unsetLogChannel,
  getLogChannel,
  createLogChannel
};