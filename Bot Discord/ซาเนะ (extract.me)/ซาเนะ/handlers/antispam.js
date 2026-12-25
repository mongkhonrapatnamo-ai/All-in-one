const { Events, EmbedBuilder, PermissionFlagsBits } = require('discord.js');
const { isWhitelisted } = require('../utils/whitelist');
const { logAction, sendToLogChannel } = require('../utils/logger');
const THRESHOLDS = require('../config/thresholds');

const userActivity = new Map();
const userMessageHistory = new Map();
const userTimingPatterns = new Map();

function registerAntiSpam(client) {
  client.on(Events.MessageCreate, async (message) => {
    if (!message.guild || message.author.bot) return;

    const guild = message.guild;
    const author = message.author;
    const guildId = guild.id;
    const userId = author.id;

    if (isWhitelisted(guildId, userId)) return;

    // ตรวจสอบสิทธิ์ Administrator หรือ Manage Server
    const member = message.member;
    if (member && (
      member.permissions.has(PermissionFlagsBits.Administrator) ||
      member.permissions.has(PermissionFlagsBits.ManageGuild)
    )) {
      return; // ไม่ตรวจสอบแอดมิน
    }

    const userKey = `${guildId}_${userId}`;

    if (!userActivity.has(userKey)) {
      userActivity.set(userKey, {
        timestamps: [],
        messages: [],
        channels: new Set(),
        messageLengths: []
      });
    }

    if (!userMessageHistory.has(userKey)) {
      userMessageHistory.set(userKey, []);
    }

    if (!userTimingPatterns.has(userKey)) {
      userTimingPatterns.set(userKey, []);
    }

    const activity = userActivity.get(userKey);
    const messageHistory = userMessageHistory.get(userKey);
    const timingPatterns = userTimingPatterns.get(userKey);

    const currentTime = Date.now();
    activity.timestamps.push(currentTime);
    activity.messages.push(message.content);
    activity.channels.add(message.channelId);
    activity.messageLengths.push(message.content.length);
    messageHistory.push(message);
    timingPatterns.push(currentTime);

    if (activity.timestamps.length > 15) activity.timestamps.shift();
    if (activity.messages.length > 15) activity.messages.shift();
    if (activity.messageLengths.length > 15) activity.messageLengths.shift();
    if (messageHistory.length > 50) messageHistory.shift();
    if (timingPatterns.length > 20) timingPatterns.shift();

    const reasons = [];
    let shouldTimeout = false;

    // 1. ตรวจสอบการส่งข้อความรัวๆ (เปลี่ยนจาก >= เป็น >)
    const recentTimestamps = activity.timestamps.filter(t => currentTime - t < 3000);
    if (recentTimestamps.length > 5) {
      reasons.push(`ส่งข้อความรัวๆ (${recentTimestamps.length} ข้อความใน 3 วินาที)`);
      shouldTimeout = true;
    }

    // 2. ตรวจสอบข้อความซ้ำๆ
    const recentMessages = activity.messages.slice(-10);
    const duplicates = recentMessages.filter(msg => msg === message.content).length;
    if (duplicates >= 3 && message.content.trim().length > 0) {
      reasons.push('ส่งข้อความซ้ำๆ');
      shouldTimeout = true;
    }

    // 3. ตรวจสอบข้อความยาวเกินไป
    if (message.content.length > 1500) {
      reasons.push('ข้อความยาวเกินไป');
      shouldTimeout = true;
    }

    // 4. ตรวจสอบตัวอักษรซ้ำ
    const charCounts = {};
    for (const char of message.content) {
      charCounts[char] = (charCounts[char] || 0) + 1;
    }
    for (const count of Object.values(charCounts)) {
      if (count > 20) {
        reasons.push('ตัวอักษรซ้ำผิดปกติ');
        shouldTimeout = true;
        break;
      }
    }

    // 5. ตรวจสอบ Mention
    const mentions = message.mentions.users.size;
    if (mentions > 5) {
      reasons.push(`Mention มากเกินไป (${mentions} คน)`);
      shouldTimeout = true;
    }

    if (message.mentions.everyone) {
      reasons.push('ใช้ @everyone หรือ @here');
      shouldTimeout = true;
    }

    // 6. ตรวจสอบ Emoji
    const customEmojiCount = (message.content.match(/<a?:\w+:\d+>/g) || []).length;
    
    let unicodeEmojiCount = 0;
    for (const char of message.content) {
      const code = char.codePointAt(0);
      if (code && (
        (code >= 0x1F600 && code <= 0x1F64F) ||
        (code >= 0x1F300 && code <= 0x1F5FF) ||
        (code >= 0x1F680 && code <= 0x1F6FF) ||
        (code >= 0x2600 && code <= 0x26FF) ||
        (code >= 0x2700 && code <= 0x27BF)
      )) {
        unicodeEmojiCount++;
      }
    }
    
    const totalEmojiCount = customEmojiCount + unicodeEmojiCount;
    if (totalEmojiCount > 10) {
      reasons.push(`Emoji มากเกินไป (${totalEmojiCount} ตัว)`);
      shouldTimeout = true;
    }

    // 7. ตรวจสอบลิงก์เชิญ
    const invitePattern = /(discord\.gg|discord\.com\/invite|discordapp\.com\/invite)\/[a-zA-Z0-9]+/gi;
    if (invitePattern.test(message.content)) {
      reasons.push('ส่งลิงก์เชิญเซิร์ฟเวอร์');
      shouldTimeout = true;
    }

    // 8. ตรวจสอบไฟล์/สติกเกอร์
    const totalFiles = (message.attachments?.size || 0) + (message.stickers?.size || 0);
    if (totalFiles > 5) {
      reasons.push(`ส่งไฟล์/สติกเกอร์มากเกินไป (${totalFiles} ไฟล์)`);
      shouldTimeout = true;
    }

    const fileTimestamps = activity.timestamps.filter((t, i) =>
      currentTime - t < 3000 && (messageHistory[i]?.attachments.size || 0) > 0
    );
    if (fileTimestamps.length >= THRESHOLDS.FILE_SPAM) {
      reasons.push(`ส่งรูปภาพ/ไฟล์รัวๆ (${fileTimestamps.length} ใน 3 วินาที)`);
      shouldTimeout = true;
    }

    // 9. ตรวจสอบพฤติกรรมบอท
    if (timingPatterns.length >= 5) {
      const intervals = [];
      for (let i = 1; i < timingPatterns.length; i++) {
        intervals.push(timingPatterns[i] - timingPatterns[i - 1]);
      }

      const avgInterval = intervals.reduce((a, b) => a + b, 0) / intervals.length;
      const variance = intervals.reduce((sum, interval) => sum + Math.pow(interval - avgInterval, 2), 0) / intervals.length;
      const stdDev = Math.sqrt(variance);

      if (stdDev < 100 && intervals.length >= 5) {
        reasons.push('พฤติกรรมคล้ายบอท (จังหวะสม่ำเสมอ)');
        shouldTimeout = true;
      }

      if (activity.channels.size >= 3 && recentTimestamps.length >= 5) {
        const channelSwitchTime = 3000 / activity.channels.size;
        if (channelSwitchTime < 500) {
          reasons.push('ส่งข้อความข้ามช่องเร็วผิดปกติ');
          shouldTimeout = true;
        }
      }

      if (activity.messageLengths.length >= 5) {
        const lengthVariance = activity.messageLengths.reduce((sum, len) =>
          sum + Math.pow(len - activity.messageLengths[0], 2), 0) / activity.messageLengths.length;

        if (lengthVariance < 10 && activity.messageLengths[0] > 50) {
          reasons.push('ข้อความยาวเท่ากันทุกข้อความ');
          shouldTimeout = true;
        }
      }
    }

    // ดำเนินการ Timeout 10 นาที
    if (shouldTimeout && reasons.length > 0) {
      try {
        logAction(`🚨 ตรวจพบสแปม: ${author.tag} ใน ${guild.name}`);
        logAction(`   📋 เหตุผล: ${reasons.join(', ')}`);

        // 1. ปิดเสียงผู้ใช้ก่อน (10 นาที)
        await member.timeout(10 * 60 * 1000, `[ShieldCore] ${reasons.join(', ')}`);
        logAction(`   🔇 ปิดเสียงผู้ใช้: ${author.tag} (10 นาที)`);

        // 2. ลบข้อความย้อนหลัง 10 ข้อความล่าสุด
        const messagesToDelete = messageHistory.slice(-10);
        let deletedCount = 0;
        
        for (const msg of messagesToDelete) {
          try {
            if (msg && msg.deletable) {
              await msg.delete();
              deletedCount++;
            }
          } catch (err) {
            // ข้ามข้อความที่ลบไม่ได้
          }
        }

        logAction(`   🗑️ ลบข้อความ ${deletedCount} ข้อความ`);

        // 3. ส่ง Embed แจ้งเตือนเพียงครั้งเดียว
        const timestamp = Math.floor(Date.now() / 1000);
        const timeoutEnd = Math.floor((Date.now() + 10 * 60 * 1000) / 1000);

        const embed = new EmbedBuilder()
          .setTitle('📋 รายงานการลงโทษ (Anti-Spam)')
          .setColor(0xFF9900)
          .setDescription('มีผู้ใช้ถูกปิดเสียงชั่วคราวจากระบบป้องกันสแปมค่ะ')
          .addFields(
            { 
              name: '👤 ผู้ใช้', 
              value: `<@${userId}> (${author.tag})`, 
              inline: false 
            },
            { 
              name: '⚠️ ความผิด', 
              value: `📨 ${reasons.join('\n📨 ')}`, 
              inline: false 
            },
            { 
              name: '🗑️ ข้อความที่ลบ', 
              value: `${deletedCount} ข้อความ`, 
              inline: true 
            },
            { 
              name: '⏰ Timeout', 
              value: `10 นาที (ถึง <t:${timeoutEnd}:t>)`, 
              inline: true 
            },
            { 
              name: '📅 เวลา', 
              value: `<t:${timestamp}:D> เวลา <t:${timestamp}:t>`, 
              inline: false 
            },
            { 
              name: '📍 ช่องที่เกิดเหตุ', 
              value: `<#${message.channelId}>`, 
              inline: false 
            }
          )
          .setFooter({ text: 'ShieldCore Protection • ซาเนะ' })
          .setTimestamp();

        await sendToLogChannel(guild, embed);

        // 4. ล้างข้อมูลผู้ใช้
        userActivity.delete(userKey);
        userMessageHistory.delete(userKey);
        userTimingPatterns.delete(userKey);
        
      } catch (error) {
        logAction(`   ❌ ไม่สามารถดำเนินการกับ ${author.tag}: ${error.message}`);
      }
    }
  });
}

module.exports = {
  registerAntiSpam
};