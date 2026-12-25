const { Events, EmbedBuilder, AuditLogEvent } = require('discord.js');
const { isWhitelisted } = require('../utils/whitelist');
const { logAction, sendToLogChannel } = require('../utils/logger');
const { restoreServer, setLockdownMode, isLockdownMode } = require('./backup');
const THRESHOLDS = require('../config/thresholds');

const actionTracker = new Map();

async function detectAndBan(guild, userId, executor, actionType, count, reason) {
  if (isWhitelisted(guild.id, userId)) return;

  try {
    await guild.members.ban(userId, { reason: `[ShieldCore] ${reason}` });
    logAction(`   ⚔️ แบน: ${executor?.tag || userId}`);

    const embed = new EmbedBuilder()
      .setTitle('🚨 ตรวจพบการโจมตีเซิร์ฟเวอร์')
      .setColor(0xFF0000)
      .addFields(
        { name: '👤 ผู้กระทำ', value: `${executor?.tag || 'ไม่ทราบ'} (${userId})`, inline: false },
        { name: '🎯 ประเภท', value: actionType, inline: true },
        { name: '📊 จำนวน', value: `${count} ครั้ง`, inline: true },
        { name: '⚠️ เหตุผล', value: reason, inline: false }
      )
      .setFooter({ text: 'ShieldCore Protection System' })
      .setTimestamp();

    await sendToLogChannel(guild, embed);

    if (THRESHOLDS.AUTO_RESTORE_ON_RAID && !isLockdownMode(guild.id)) {
      setLockdownMode(guild.id, true);
      await restoreServer(guild);
    }
  } catch (error) {
    logAction(`   ❌ ไม่สามารถแบน: ${error}`);
  }
}

function registerMoreEvents(client) {
  
  // ป้องกัน Webhook
  client.on(Events.WebhooksUpdate, async (channel) => {
    if (!channel.guild) return;

    const guild = channel.guild;
    const guildId = guild.id;

    try {
      await new Promise(resolve => setTimeout(resolve, 1000));

      const auditLogs = await guild.fetchAuditLogs({
        type: AuditLogEvent.WebhookCreate,
        limit: 1
      });

      const entry = auditLogs.entries.first();
      if (!entry) return;

      const userId = entry.executor.id;
      if (isWhitelisted(guildId, userId)) return;

      const actionKey = `${guildId}_${userId}_webhook_create`;
      const currentTime = Date.now();

      if (!actionTracker.has(actionKey)) {
        actionTracker.set(actionKey, []);
      }

      const actions = actionTracker.get(actionKey);
      actions.push(currentTime);

      const recentActions = actions.filter(t => currentTime - t < 10000);
      actionTracker.set(actionKey, recentActions);

      if (recentActions.length >= THRESHOLDS.WEBHOOK_CREATE) {
        logAction(`🚨 ตรวจพบการโจมตี: สร้าง Webhook รัวๆ โดย ${entry.executor?.tag}`);

        await detectAndBan(
          guild,
          userId,
          entry.executor,
          'สร้าง Webhook',
          recentActions.length,
          `สร้าง Webhook ${recentActions.length} ครั้ง`
        );

        actionTracker.delete(actionKey);
      }
    } catch (error) {
      logAction(`⚠️ ข้อผิดพลาด: ${error}`);
    }
  });

  // ป้องกันการเชิญบอท
  client.on(Events.GuildMemberAdd, async (member) => {
    if (!member.user.bot) {
      // ตรวจสอบบัญชีใหม่
      const accountAge = Date.now() - member.user.createdTimestamp;
      const daysOld = Math.floor(accountAge / (1000 * 60 * 60 * 24));

      if (daysOld < THRESHOLDS.MIN_ACCOUNT_AGE) {
        logAction(`⚠️ บัญชีใหม่: ${member.user.tag} (${daysOld} วัน)`);
        
        const timestamp = Math.floor(Date.now() / 1000);
        
        const embed = new EmbedBuilder()
          .setTitle('⚠️ บัญชีใหม่เข้าเซิร์ฟเวอร์ค่ะ')
          .setColor(0xFFA500)
          .setDescription('ตรวจพบบัญชีที่อายุน้อยเข้าเซิร์ฟเวอร์ค่ะ กรุณาระวังไว้ด้วยนะคะ')
          .addFields(
            { name: '👤 ผู้ใช้', value: `${member.user.tag} (<@${member.id}>)`, inline: false },
            { name: '📅 อายุบัญชี', value: `${daysOld} วัน`, inline: true },
            { name: '⏰ เวลาเข้า', value: `<t:${timestamp}:R>`, inline: true }
          )
          .setFooter({ text: 'ShieldCore Protection • ซาเนะ' })
          .setTimestamp();

        await sendToLogChannel(member.guild, embed);
      }
      return;
    }

    const guild = member.guild;
    const guildId = guild.id;

    try {
      await new Promise(resolve => setTimeout(resolve, 1000));

      const auditLogs = await guild.fetchAuditLogs({
        type: AuditLogEvent.BotAdd,
        limit: 1
      });

      const entry = auditLogs.entries.first();
      if (!entry || entry.targetId !== member.id) return;

      const userId = entry.executor.id;
      if (isWhitelisted(guildId, userId)) return;

      const actionKey = `${guildId}_${userId}_bot_add`;
      const currentTime = Date.now();

      if (!actionTracker.has(actionKey)) {
        actionTracker.set(actionKey, []);
      }

      const actions = actionTracker.get(actionKey);
      actions.push(currentTime);

      const recentActions = actions.filter(t => currentTime - t < 30000);
      actionTracker.set(actionKey, recentActions);

      if (recentActions.length >= THRESHOLDS.BOT_ADD) {
        logAction(`🚨 ตรวจพบการโจมตี: เชิญบอทรัวๆ โดย ${entry.executor?.tag}`);

        try {
          await member.kick('[ซาเนะ] บอทถูกเชิญโดยไม่ได้รับอนุญาตค่ะ');
        } catch {}

        await detectAndBan(
          guild,
          userId,
          entry.executor,
          'เชิญบอท',
          recentActions.length,
          `เชิญบอท ${recentActions.length} ตัว`
        );

        actionTracker.delete(actionKey);
      } else {
        const timestamp = Math.floor(currentTime / 1000);
        
        const embed = new EmbedBuilder()
          .setTitle('🤖 มีการเชิญบอทใหม่ค่ะ')
          .setColor(0x0099FF)
          .setDescription('มีการเพิ่มบอทเข้าเซิร์ฟเวอร์ค่ะ')
          .addFields(
            { name: '🤖 บอท', value: `${member.user.tag} (<@${member.id}>)`, inline: false },
            { name: '👤 ผู้เชิญ', value: `${entry.executor?.tag} (<@${userId}>)`, inline: false },
            { name: '⏰ เวลา', value: `<t:${timestamp}:R>`, inline: true }
          )
          .setFooter({ text: 'ShieldCore Protection • ซาเนะ' })
          .setTimestamp();

        await sendToLogChannel(guild, embed);
      }
    } catch (error) {
      logAction(`⚠️ ข้อผิดพลาด: ${error}`);
    }
  });

  // ป้องกันการเตะสมาชิก
  client.on(Events.GuildMemberRemove, async (member) => {
    const guild = member.guild;
    const guildId = guild.id;

    try {
      await new Promise(resolve => setTimeout(resolve, 1000));

      const kickLogs = await guild.fetchAuditLogs({
        type: AuditLogEvent.MemberKick,
        limit: 1
      });

      const kickEntry = kickLogs.entries.first();
      if (kickEntry && kickEntry.targetId === member.id) {
        const userId = kickEntry.executor.id;
        if (isWhitelisted(guildId, userId)) return;

        const actionKey = `${guildId}_${userId}_member_kick`;
        const currentTime = Date.now();

        if (!actionTracker.has(actionKey)) {
          actionTracker.set(actionKey, []);
        }

        const actions = actionTracker.get(actionKey);
        actions.push(currentTime);

        const recentActions = actions.filter(t => currentTime - t < 30000);
        actionTracker.set(actionKey, recentActions);

        if (recentActions.length >= THRESHOLDS.MEMBER_KICK) {
          logAction(`🚨 ตรวจพบการโจมตี: เตะสมาชิกรัวๆ โดย ${kickEntry.executor?.tag}`);

          await detectAndBan(
            guild,
            userId,
            kickEntry.executor,
            'เตะสมาชิก',
            recentActions.length,
            `เตะสมาชิก ${recentActions.length} คน`
          );

          actionTracker.delete(actionKey);
        }
      }
    } catch (error) {
      logAction(`⚠️ ข้อผิดพลาด: ${error}`);
    }
  });

  // ป้องกันการแบนสมาชิก
  client.on(Events.GuildBanAdd, async (ban) => {
    const guild = ban.guild;
    const guildId = guild.id;

    try {
      await new Promise(resolve => setTimeout(resolve, 1000));

      const auditLogs = await guild.fetchAuditLogs({
        type: AuditLogEvent.MemberBanAdd,
        limit: 1
      });

      const entry = auditLogs.entries.first();
      if (!entry || entry.targetId !== ban.user.id) return;

      const userId = entry.executor.id;
      if (isWhitelisted(guildId, userId)) return;

      const actionKey = `${guildId}_${userId}_member_ban`;
      const currentTime = Date.now();

      if (!actionTracker.has(actionKey)) {
        actionTracker.set(actionKey, []);
      }

      const actions = actionTracker.get(actionKey);
      actions.push(currentTime);

      const recentActions = actions.filter(t => currentTime - t < 30000);
      actionTracker.set(actionKey, recentActions);

      if (recentActions.length >= THRESHOLDS.MEMBER_BAN) {
        logAction(`🚨 ตรวจพบการโจมตี: แบนสมาชิกรัวๆ โดย ${entry.executor?.tag}`);

        await detectAndBan(
          guild,
          userId,
          entry.executor,
          'แบนสมาชิก',
          recentActions.length,
          `แบนสมาชิก ${recentActions.length} คน`
        );

        actionTracker.delete(actionKey);
      }
    } catch (error) {
      logAction(`⚠️ ข้อผิดพลาด: ${error}`);
    }
  });

  // ป้องกัน Emoji Spam
  client.on(Events.GuildEmojiCreate, async (emoji) => {
    const guild = emoji.guild;
    const guildId = guild.id;

    try {
      await new Promise(resolve => setTimeout(resolve, 1000));

      const auditLogs = await guild.fetchAuditLogs({
        type: AuditLogEvent.EmojiCreate,
        limit: 1
      });

      const entry = auditLogs.entries.first();
      if (!entry || entry.targetId !== emoji.id) return;

      const userId = entry.executor.id;
      if (isWhitelisted(guildId, userId)) return;

      const actionKey = `${guildId}_${userId}_emoji_create`;
      const currentTime = Date.now();

      if (!actionTracker.has(actionKey)) {
        actionTracker.set(actionKey, []);
      }

      const actions = actionTracker.get(actionKey);
      actions.push(currentTime);

      const recentActions = actions.filter(t => currentTime - t < 10000);
      actionTracker.set(actionKey, recentActions);

      if (recentActions.length >= THRESHOLDS.EMOJI_CREATE) {
        logAction(`🚨 ตรวจพบการโจมตี: สร้าง Emoji รัวๆ โดย ${entry.executor?.tag}`);

        await detectAndBan(
          guild,
          userId,
          entry.executor,
          'สร้าง Emoji',
          recentActions.length,
          `สร้าง Emoji ${recentActions.length} ตัว`
        );

        actionTracker.delete(actionKey);
      }
    } catch (error) {
      logAction(`⚠️ ข้อผิดพลาด: ${error}`);
    }
  });

  // ป้องกันการลบ Emoji
  client.on(Events.GuildEmojiDelete, async (emoji) => {
    const guild = emoji.guild;
    const guildId = guild.id;

    try {
      await new Promise(resolve => setTimeout(resolve, 1000));

      const auditLogs = await guild.fetchAuditLogs({
        type: AuditLogEvent.EmojiDelete,
        limit: 1
      });

      const entry = auditLogs.entries.first();
      if (!entry || entry.targetId !== emoji.id) return;

      const userId = entry.executor.id;
      if (isWhitelisted(guildId, userId)) return;

      const actionKey = `${guildId}_${userId}_emoji_delete`;
      const currentTime = Date.now();

      if (!actionTracker.has(actionKey)) {
        actionTracker.set(actionKey, []);
      }

      const actions = actionTracker.get(actionKey);
      actions.push(currentTime);

      const recentActions = actions.filter(t => currentTime - t < 10000);
      actionTracker.set(actionKey, recentActions);

      if (recentActions.length >= THRESHOLDS.EMOJI_DELETE) {
        logAction(`🚨 ตรวจพบการโจมตี: ลบ Emoji รัวๆ โดย ${entry.executor?.tag}`);

        await detectAndBan(
          guild,
          userId,
          entry.executor,
          'ลบ Emoji',
          recentActions.length,
          `ลบ Emoji ${recentActions.length} ตัว`
        );

        actionTracker.delete(actionKey);
      }
    } catch (error) {
      logAction(`⚠️ ข้อผิดพลาด: ${error}`);
    }
  });

  // ป้องกันการเปลี่ยนชื่อเล่น
  client.on(Events.GuildMemberUpdate, async (oldMember, newMember) => {
    if (oldMember.nickname === newMember.nickname) return;

    const guild = newMember.guild;
    const guildId = guild.id;

    try {
      await new Promise(resolve => setTimeout(resolve, 1000));

      const auditLogs = await guild.fetchAuditLogs({
        type: AuditLogEvent.MemberUpdate,
        limit: 1
      });

      const entry = auditLogs.entries.first();
      if (!entry || entry.targetId !== newMember.id) return;

      const userId = entry.executor.id;
      if (isWhitelisted(guildId, userId)) return;

      const actionKey = `${guildId}_${userId}_nickname_change`;
      const currentTime = Date.now();

      if (!actionTracker.has(actionKey)) {
        actionTracker.set(actionKey, []);
      }

      const actions = actionTracker.get(actionKey);
      actions.push(currentTime);

      const recentActions = actions.filter(t => currentTime - t < 10000);
      actionTracker.set(actionKey, recentActions);

      if (recentActions.length >= THRESHOLDS.NICKNAME_CHANGE) {
        logAction(`🚨 ตรวจพบการโจมตี: เปลี่ยนชื่อเล่นรัวๆ โดย ${entry.executor?.tag}`);

        await detectAndBan(
          guild,
          userId,
          entry.executor,
          'เปลี่ยนชื่อเล่น',
          recentActions.length,
          `เปลี่ยนชื่อเล่น ${recentActions.length} ครั้ง`
        );

        actionTracker.delete(actionKey);
      }
    } catch (error) {
      logAction(`⚠️ ข้อผิดพลาด: ${error}`);
    }
  });
}

module.exports = {
  registerMoreEvents
};