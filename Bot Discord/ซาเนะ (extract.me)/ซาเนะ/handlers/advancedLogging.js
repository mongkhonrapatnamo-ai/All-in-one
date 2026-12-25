// handlers/advancedLogging.js
const { Events, EmbedBuilder, AuditLogEvent, PermissionFlagsBits } = require('discord.js');
const fs = require('fs').promises;
const path = require('path');

// เก็บ Log Channel สำหรับแต่ละเซิร์ฟ
const logChannels = new Map();

// ⭐ ฟังก์ชันตัดข้อความให้ไม่เกิน 1024 ตัวอักษร
function truncateField(text, maxLength = 1024) {
  if (!text) return 'ไม่มีข้อมูล';
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength - 50) + '\n... *(มีข้อมูลเพิ่มเติมที่ถูกตัดออก)*';
}

// โหลดการตั้งค่าจากไฟล์
async function loadLogSettings() {
  try {
    const data = await fs.readFile(path.join('data', 'logging.json'), 'utf-8');
    const settings = JSON.parse(data);
    
    for (const [guildId, channelId] of Object.entries(settings)) {
      logChannels.set(guildId, channelId);
    }
    
    console.log(`✅ โหลดการตั้งค่า Logging จำนวน ${logChannels.size} เซิร์ฟ`);
  } catch (error) {
    console.log('📝 ไม่พบไฟล์ logging.json (สร้างใหม่)');
    await fs.mkdir('data', { recursive: true });
    await fs.writeFile(path.join('data', 'logging.json'), '{}', 'utf-8');
  }
}

// บันทึกการตั้งค่าลงไฟล์
async function saveLogSettings() {
  try {
    const settings = {};
    for (const [guildId, channelId] of logChannels.entries()) {
      settings[guildId] = channelId;
    }
    
    await fs.writeFile(
      path.join('data', 'logging.json'),
      JSON.stringify(settings, null, 2),
      'utf-8'
    );
  } catch (error) {
    console.error('❌ ไม่สามารถบันทึกการตั้งค่า Logging:', error.message);
  }
}

// ตั้งค่า Log Channel
function setLogChannel(guildId, channelId) {
  logChannels.set(guildId, channelId);
}

// ลบการตั้งค่า Log Channel
function removeLogChannel(guildId) {
  logChannels.delete(guildId);
}

// ดึง Log Channel
function getLogChannel(guildId) {
  return logChannels.get(guildId);
}

// ส่ง Log ไปยังช่อง
async function sendLog(guild, embed) {
  const channelId = logChannels.get(guild.id);
  if (!channelId) return;
  
  try {
    const channel = guild.channels.cache.get(channelId);
    if (channel && channel.isTextBased()) {
      await channel.send({ embeds: [embed] });
    }
  } catch (error) {
    console.error(`❌ ไม่สามารถส่ง Log: ${error.message}`);
  }
}

// ⚡ ฟังก์ชันดึง Audit Log อย่างปลอดภัย
async function safelyFetchAuditLog(guild, type, targetId = null) {
  try {
    // เช็คสิทธิ์ก่อน
    const me = guild.members.me;
    if (!me || !me.permissions.has(PermissionFlagsBits.ViewAuditLog)) {
      return null;
    }

    const auditLogs = await guild.fetchAuditLogs({
      type: type,
      limit: 1
    });

    const log = auditLogs.entries.first();
    
    // ถ้าระบุ targetId ต้องเช็คว่าตรงกัน
    if (targetId && log && log.target?.id !== targetId) {
      return null;
    }

    return log;
  } catch (error) {
    // ไม่ให้แสดง error ถ้าเป็นเรื่อง permission
    if (error.code === 50013) {
      return null;
    }
    console.error(`⚠️ ไม่สามารถดึง Audit Log: ${error.message}`);
    return null;
  }
}

// ลงทะเบียน Event Handlers
function registerAdvancedLogging(client) {
  
  // 📝 ข้อความถูกลบ
  client.on(Events.MessageDelete, async (message) => {
    if (!message.guild || message.author?.bot) return;
    
    try {
      const messageContent = truncateField(message.content || '*ไม่มีข้อความ (อาจเป็นรูปภาพหรือ Embed)*');
      
      const embed = new EmbedBuilder()
        .setTitle('🗑️ ข้อความถูกลบ')
        .setColor(0xFF0000)
        .addFields(
          { name: '👤 ผู้ใช้', value: `${message.author?.tag || 'ไม่ทราบ'} (${message.author?.id || 'N/A'})`, inline: true },
          { name: '📁 ช่อง', value: `<#${message.channel.id}>`, inline: true },
          { name: '📝 ข้อความ', value: messageContent, inline: false }
        )
        .setTimestamp();
      
      if (message.attachments.size > 0) {
        const attachments = truncateField(message.attachments.map(a => a.url).join('\n'));
        embed.addFields({ name: '📎 ไฟล์แนบ', value: attachments, inline: false });
      }
      
      await sendLog(message.guild, embed);
    } catch (error) {
      console.error('❌ MessageDelete Error:', error);
    }
  });
  
  // ✏️ ข้อความถูกแก้ไข
  client.on(Events.MessageUpdate, async (oldMessage, newMessage) => {
    if (!newMessage.guild || newMessage.author?.bot) return;
    if (oldMessage.content === newMessage.content) return;
    
    try {
      const oldContent = truncateField(oldMessage.content || '*ไม่มีข้อความ*', 500);
      const newContent = truncateField(newMessage.content || '*ไม่มีข้อความ*', 500);
      
      const embed = new EmbedBuilder()
        .setTitle('✏️ ข้อความถูกแก้ไข')
        .setColor(0xFFA500)
        .addFields(
          { name: '👤 ผู้ใช้', value: `${newMessage.author.tag} (${newMessage.author.id})`, inline: true },
          { name: '📁 ช่อง', value: `<#${newMessage.channel.id}>`, inline: true },
          { name: '📝 ข้อความเดิม', value: oldContent, inline: false },
          { name: '✨ ข้อความใหม่', value: newContent, inline: false },
          { name: '🔗 ลิงก์', value: `[ไปที่ข้อความ](${newMessage.url})`, inline: false }
        )
        .setTimestamp();
      
      await sendLog(newMessage.guild, embed);
    } catch (error) {
      console.error('❌ MessageUpdate Error:', error);
    }
  });
  
  // 🔨 สมาชิกถูกแบน
  client.on(Events.GuildBanAdd, async (ban) => {
    try {
      const guild = ban.guild;
      
      let executor = null;
      let reason = ban.reason || 'ไม่ระบุเหตุผล';
      
      const banLog = await safelyFetchAuditLog(guild, AuditLogEvent.MemberBanAdd);
      if (banLog) {
        executor = banLog.executor;
        if (banLog.reason) reason = banLog.reason;
      }
      
      const embed = new EmbedBuilder()
        .setTitle('🔨 สมาชิกถูกแบน')
        .setColor(0xFF0000)
        .addFields(
          { name: '👤 ผู้ถูกแบน', value: `${ban.user.tag} (${ban.user.id})`, inline: true },
          { name: '👮 ผู้ดำเนินการ', value: executor ? `${executor.tag}` : 'ไม่ทราบ', inline: true },
          { name: '📝 เหตุผล', value: truncateField(reason), inline: false }
        )
        .setThumbnail(ban.user.displayAvatarURL())
        .setTimestamp();
      
      await sendLog(guild, embed);
    } catch (error) {
      console.error('❌ GuildBanAdd Error:', error);
    }
  });
  
  // 🔓 สมาชิกถูกปลดแบน
  client.on(Events.GuildBanRemove, async (ban) => {
    try {
      const guild = ban.guild;
      
      let executor = null;
      
      const unbanLog = await safelyFetchAuditLog(guild, AuditLogEvent.MemberBanRemove);
      if (unbanLog) {
        executor = unbanLog.executor;
      }
      
      const embed = new EmbedBuilder()
        .setTitle('🔓 สมาชิกถูกปลดแบน')
        .setColor(0x00FF00)
        .addFields(
          { name: '👤 ผู้ถูกปลดแบน', value: `${ban.user.tag} (${ban.user.id})`, inline: true },
          { name: '👮 ผู้ดำเนินการ', value: executor ? `${executor.tag}` : 'ไม่ทราบ', inline: true }
        )
        .setThumbnail(ban.user.displayAvatarURL())
        .setTimestamp();
      
      await sendLog(guild, embed);
    } catch (error) {
      console.error('❌ GuildBanRemove Error:', error);
    }
  });
  
  // 👢 สมาชิกถูกเตะ
  client.on(Events.GuildMemberRemove, async (member) => {
    try {
      const guild = member.guild;
      
      const kickLog = await safelyFetchAuditLog(guild, AuditLogEvent.MemberKick, member.id);
      
      // ตรวจสอบว่า log ใหม่
      if (kickLog && Date.now() - kickLog.createdTimestamp < 5000) {
        const embed = new EmbedBuilder()
          .setTitle('👢 สมาชิกถูกเตะ')
          .setColor(0xFF6B00)
          .addFields(
            { name: '👤 ผู้ถูกเตะ', value: `${member.user.tag} (${member.id})`, inline: true },
            { name: '👮 ผู้ดำเนินการ', value: `${kickLog.executor.tag}`, inline: true },
            { name: '📝 เหตุผล', value: truncateField(kickLog.reason || 'ไม่ระบุเหตุผล'), inline: false }
          )
          .setThumbnail(member.user.displayAvatarURL())
          .setTimestamp();
        
        await sendLog(guild, embed);
      }
    } catch (error) {
      console.error('❌ GuildMemberRemove Error:', error);
    }
  });
  
  // 🔇 สมาชิกถูก Timeout/Mute และ 📛 ยศถูกเพิ่ม/ลบ (รวมกัน)
  client.on(Events.GuildMemberUpdate, async (oldMember, newMember) => {
    try {
      const guild = newMember.guild;
      
      // ==================== เช็ค Timeout ====================
      if (oldMember.communicationDisabledUntilTimestamp !== newMember.communicationDisabledUntilTimestamp) {
        
        if (newMember.communicationDisabledUntilTimestamp) {
          let executor = null;
          let reason = 'ไม่ระบุเหตุผล';
          
          const timeoutLog = await safelyFetchAuditLog(guild, AuditLogEvent.MemberUpdate, newMember.id);
          if (timeoutLog) {
            executor = timeoutLog.executor;
            reason = timeoutLog.reason || 'ไม่ระบุเหตุผล';
          }
          
          const timeoutUntil = new Date(newMember.communicationDisabledUntilTimestamp);
          
          const embed = new EmbedBuilder()
            .setTitle('🔇 สมาชิกถูก Timeout')
            .setColor(0xFF0000)
            .addFields(
              { name: '👤 ผู้ถูก Timeout', value: `${newMember.user.tag} (${newMember.id})`, inline: true },
              { name: '👮 ผู้ดำเนินการ', value: executor ? `${executor.tag}` : 'ไม่ทราบ', inline: true },
              { name: '⏰ จนถึง', value: `<t:${Math.floor(timeoutUntil.getTime() / 1000)}:F>`, inline: false },
              { name: '📝 เหตุผล', value: truncateField(reason), inline: false }
            )
            .setThumbnail(newMember.user.displayAvatarURL())
            .setTimestamp();
          
          await sendLog(guild, embed);
          
        } else if (oldMember.communicationDisabledUntilTimestamp && !newMember.communicationDisabledUntilTimestamp) {
          const embed = new EmbedBuilder()
            .setTitle('🔊 สมาชิกถูกปลด Timeout')
            .setColor(0x00FF00)
            .addFields(
              { name: '👤 สมาชิก', value: `${newMember.user.tag} (${newMember.id})`, inline: true }
            )
            .setThumbnail(newMember.user.displayAvatarURL())
            .setTimestamp();
          
          await sendLog(guild, embed);
        }
      }
      
      // ==================== เช็ค Role Changes ====================
      const oldRoles = oldMember.roles.cache;
      const newRoles = newMember.roles.cache;
      
      const addedRoles = newRoles.filter(role => !oldRoles.has(role.id));
      const removedRoles = oldRoles.filter(role => !newRoles.has(role.id));
      
      if (addedRoles.size > 0 || removedRoles.size > 0) {
        let executor = null;
        
        const roleLog = await safelyFetchAuditLog(guild, AuditLogEvent.MemberRoleUpdate, newMember.id);
        if (roleLog) {
          executor = roleLog.executor;
        }
        
        if (addedRoles.size > 0) {
          const rolesList = addedRoles.map(r => `<@&${r.id}>`).join(', ');
          
          const embed = new EmbedBuilder()
            .setTitle('📛 ยศถูกเพิ่ม')
            .setColor(0x00FF00)
            .addFields(
              { name: '👤 สมาชิก', value: `${newMember.user.tag}`, inline: true },
              { name: '👮 ผู้ดำเนินการ', value: executor ? `${executor.tag}` : 'ไม่ทราบ', inline: true },
              { name: '🎭 ยศที่เพิ่ม', value: truncateField(rolesList), inline: false } // ⭐ แก้ไขตรงนี้
            )
            .setThumbnail(newMember.user.displayAvatarURL())
            .setTimestamp();
          
          await sendLog(guild, embed);
        }
        
        if (removedRoles.size > 0) {
          const rolesList = removedRoles.map(r => `<@&${r.id}>`).join(', ');
          
          const embed = new EmbedBuilder()
            .setTitle('📛 ยศถูกลบ')
            .setColor(0xFF0000)
            .addFields(
              { name: '👤 สมาชิก', value: `${newMember.user.tag}`, inline: true },
              { name: '👮 ผู้ดำเนินการ', value: executor ? `${executor.tag}` : 'ไม่ทราบ', inline: true },
              { name: '🎭 ยศที่ลบ', value: truncateField(rolesList), inline: false } // ⭐ แก้ไขตรงนี้
            )
            .setThumbnail(newMember.user.displayAvatarURL())
            .setTimestamp();
          
          await sendLog(guild, embed);
        }
      }
      
    } catch (error) {
      console.error('❌ GuildMemberUpdate Error:', error);
    }
  });
  
  // 📢 ช่องถูกสร้าง
  client.on(Events.ChannelCreate, async (channel) => {
    if (!channel.guild) return;
    
    try {
      const guild = channel.guild;
      let executor = null;
      
      const channelLog = await safelyFetchAuditLog(guild, AuditLogEvent.ChannelCreate);
      if (channelLog) {
        executor = channelLog.executor;
      }
      
      const embed = new EmbedBuilder()
        .setTitle('📢 ช่องถูกสร้าง')
        .setColor(0x00FF00)
        .addFields(
          { name: '📁 ช่อง', value: `<#${channel.id}> (${channel.name})`, inline: true },
          { name: '📋 ประเภท', value: channel.type.toString(), inline: true },
          { name: '👮 ผู้สร้าง', value: executor ? `${executor.tag}` : 'ไม่ทราบ', inline: true }
        )
        .setTimestamp();
      
      await sendLog(guild, embed);
    } catch (error) {
      console.error('❌ ChannelCreate Error:', error);
    }
  });
  
  // 🗑️ ช่องถูกลบ
  client.on(Events.ChannelDelete, async (channel) => {
    if (!channel.guild) return;
    
    try {
      const guild = channel.guild;
      let executor = null;
      
      const channelLog = await safelyFetchAuditLog(guild, AuditLogEvent.ChannelDelete);
      if (channelLog) {
        executor = channelLog.executor;
      }
      
      const embed = new EmbedBuilder()
        .setTitle('🗑️ ช่องถูกลบ')
        .setColor(0xFF0000)
        .addFields(
          { name: '📁 ช่อง', value: `${channel.name}`, inline: true },
          { name: '📋 ประเภท', value: channel.type.toString(), inline: true },
          { name: '👮 ผู้ลบ', value: executor ? `${executor.tag}` : 'ไม่ทราบ', inline: true }
        )
        .setTimestamp();
      
      await sendLog(guild, embed);
    } catch (error) {
      console.error('❌ ChannelDelete Error:', error);
    }
  });
  
  console.log('✅ ลงทะเบียน Advanced Logging System');
}

// Export functions
module.exports = {
  registerAdvancedLogging,
  loadLogSettings,
  saveLogSettings,
  setLogChannel,
  removeLogChannel,
  getLogChannel
};