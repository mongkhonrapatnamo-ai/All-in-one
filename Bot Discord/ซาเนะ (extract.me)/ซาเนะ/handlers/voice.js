// ตรวจสอบและโหลด @discordjs/voice พร้อม Error Handling
let joinVoiceChannel, VoiceConnectionStatus, entersState;

try {
  const voice = require('@discordjs/voice');
  joinVoiceChannel = voice.joinVoiceChannel;
  VoiceConnectionStatus = voice.VoiceConnectionStatus;
  entersState = voice.entersState;
  
  console.log('✅ โหลด @discordjs/voice สำเร็จ');
} catch (error) {
  console.error('❌ ไม่สามารถโหลด @discordjs/voice:', error.message);
  console.error('💡 กรุณารันคำสั่ง: npm install @discordjs/voice ffmpeg-static opusscript');
  process.exit(1);
}

const { Events } = require('discord.js');
const { logAction } = require('../utils/logger');

const voiceConnections = new Map();

// เชื่อมต่อกลับเมื่อถูก Disconnect
async function reconnectVoice(guild) {
  const voiceData = voiceConnections.get(guild.id);
  
  if (!voiceData) return;
  
  try {
    const voiceChannel = guild.channels.cache.get(voiceData.channelId);
    
    if (!voiceChannel) {
      logAction(`❌ ไม่พบช่องเสียง ${voiceData.channelId} ใน ${guild.name}`);
      voiceConnections.delete(guild.id);
      return;
    }
    
    const connection = joinVoiceChannel({
      channelId: voiceChannel.id,
      guildId: guild.id,
      adapterCreator: guild.voiceAdapterCreator,
      selfDeaf: false,
      selfMute: true
    });
    
    voiceData.connection = connection;
    
    // ตั้งค่า Auto-Reconnect
    connection.on(VoiceConnectionStatus.Disconnected, async () => {
      try {
        await Promise.race([
          entersState(connection, VoiceConnectionStatus.Signalling, 5000),
          entersState(connection, VoiceConnectionStatus.Connecting, 5000),
        ]);
        logAction(`🔄 กำลังเชื่อมต่อกลับ: ${guild.name}`);
      } catch (error) {
        logAction(`⚠️ ขาดการเชื่อมต่อ: ${guild.name} - พยายามเชื่อมต่อใหม่...`);
        setTimeout(() => reconnectVoice(guild), 5000);
      }
    });
    
    connection.on(VoiceConnectionStatus.Destroyed, () => {
      logAction(`❌ การเชื่อมต่อถูกทำลาย: ${guild.name}`);
      voiceConnections.delete(guild.id);
    });
    
    // ปิด Error Log ที่ไม่จำเป็น
    connection.on('error', (error) => {
      // ไม่แสดง error เกี่ยวกับ encryption mode
      if (!error.message.includes('encryption modes') && 
          !error.message.includes('No compatible encryption')) {
        logAction(`❌ Voice Error: ${error.message}`);
      }
    });
    
    logAction(`🎤 เชื่อมต่อกลับช่องเสียง #${voiceChannel.name} ใน ${guild.name}`);
    
  } catch (error) {
    logAction(`❌ ไม่สามารถเชื่อมต่อกลับ: ${error.message}`);
    voiceConnections.delete(guild.id);
  }
}

// ลงทะเบียน Event Handler สำหรับเสียง
function registerVoiceHandlers(client) {
  
  // เมื่อบอทเข้าเซิร์ฟเวอร์ใหม่
  client.on(Events.GuildCreate, async (guild) => {
    logAction(`📥 เข้าเซิร์ฟเวอร์ใหม่: ${guild.name}`);
  });
  
  // เมื่อบอทถูกเตะออกจากเซิร์ฟเวอร์
  client.on(Events.GuildDelete, (guild) => {
    const voiceData = voiceConnections.get(guild.id);
    if (voiceData) {
      try {
        voiceData.connection.destroy();
      } catch (err) {
        // ไม่แสดง error ที่ไม่จำเป็น
      }
      voiceConnections.delete(guild.id);
    }
    logAction(`📤 ออกจากเซิร์ฟเวอร์: ${guild.name}`);
  });
  
  // เมื่อช่องเสียงถูกลบ
  client.on(Events.ChannelDelete, (channel) => {
    if (channel.type !== 2) return; // 2 = GuildVoice
    
    const voiceData = voiceConnections.get(channel.guild.id);
    if (voiceData && voiceData.channelId === channel.id) {
      try {
        voiceData.connection.destroy();
      } catch (err) {
        // ไม่แสดง error ที่ไม่จำเป็น
      }
      voiceConnections.delete(channel.guild.id);
      logAction(`❌ ช่องเสียงถูกลบ: ${channel.name} ใน ${channel.guild.name}`);
    }
  });
}

// ดึงข้อมูลการเชื่อมต่อ
function getVoiceConnection(guildId) {
  return voiceConnections.get(guildId);
}

// บันทึกการเชื่อมต่อ
function setVoiceConnection(guildId, connection, channelId) {
  voiceConnections.set(guildId, { connection, channelId });
  
  // ตั้งค่า Auto-Reconnect
  connection.on(VoiceConnectionStatus.Disconnected, async () => {
    try {
      await Promise.race([
        entersState(connection, VoiceConnectionStatus.Signalling, 5000),
        entersState(connection, VoiceConnectionStatus.Connecting, 5000),
      ]);
      logAction(`🔄 เชื่อมต่อกลับสำเร็จ`);
    } catch (error) {
      logAction(`⚠️ ขาดการเชื่อมต่อ - พยายามเชื่อมต่อใหม่...`);
      setTimeout(() => {
        const data = voiceConnections.get(guildId);
        if (data && data.connection.state.status === VoiceConnectionStatus.Disconnected) {
          const client = require('../index').client;
          const guild = client.guilds.cache.get(guildId);
          if (guild) {
            reconnectVoice(guild);
          } else {
            logAction(`❌ ไม่พบเซิร์ฟเวอร์ ${guildId}`);
            voiceConnections.delete(guildId);
          }
        }
      }, 5000);
    }
  });

  connection.on(VoiceConnectionStatus.Destroyed, () => {
    logAction(`❌ การเชื่อมต่อถูกทำลาย`);
    voiceConnections.delete(guildId);
  });

  // ปิด Error Log ที่ไม่จำเป็น (encryption mode error)
  connection.on('error', (error) => {
    // ไม่แสดง error เกี่ยวกับ encryption mode
    if (!error.message.includes('encryption modes') && 
        !error.message.includes('No compatible encryption')) {
      logAction(`❌ Voice Error: ${error.message}`);
    }
    // ถ้าเป็น encryption error ก็ไม่ทำอะไร (บอทยังอยู่ห้องได้ปกติ)
  });
}

// ลบการเชื่อมต่อ
function deleteVoiceConnection(guildId) {
  const voiceData = voiceConnections.get(guildId);
  if (voiceData) {
    try {
      voiceData.connection.destroy();
      logAction(`🔌 ตัดการเชื่อมต่อเสียงสำเร็จ`);
    } catch (err) {
      // ไม่แสดง error ที่ไม่จำเป็น
    }
    voiceConnections.delete(guildId);
  }
}

// ฟังก์ชันสำหรับเชื่อมต่อช่องเสียง (ใช้แทน joinVoiceChannel โดยตรง)
function connectToVoiceChannel(channelId, guildId, adapterCreator) {
  try {
    if (!joinVoiceChannel) {
      throw new Error('joinVoiceChannel is not available');
    }
    
    const connection = joinVoiceChannel({
      channelId: channelId,
      guildId: guildId,
      adapterCreator: adapterCreator,
      selfDeaf: false,
      selfMute: true
    });
    
    // ปิด Error Log ที่ไม่จำเป็นทันทีหลังสร้าง connection
    connection.on('error', (error) => {
      // ไม่แสดง error เกี่ยวกับ encryption mode
      if (!error.message.includes('encryption modes') && 
          !error.message.includes('No compatible encryption')) {
        logAction(`❌ Voice Error: ${error.message}`);
      }
    });
    
    return connection;
  } catch (error) {
    logAction(`❌ ไม่สามารถเชื่อมต่อช่องเสียง: ${error.message}`);
    throw error;
  }
}

module.exports = {
  registerVoiceHandlers,
  getVoiceConnection,
  setVoiceConnection,
  deleteVoiceConnection,
  reconnectVoice,
  connectToVoiceChannel,
  // Export ตัวแปรเหล่านี้เพื่อใช้ในไฟล์อื่น
  joinVoiceChannel,
  VoiceConnectionStatus,
  entersState
};