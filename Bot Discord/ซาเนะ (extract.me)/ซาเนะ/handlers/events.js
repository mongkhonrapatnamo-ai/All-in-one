const { Events, EmbedBuilder, AuditLogEvent } = require('discord.js');
const { isWhitelisted } = require('../utils/whitelist');
const { logAction, sendToLogChannel } = require('../utils/logger');
const { restoreServer, setLockdownMode, isLockdownMode } = require('./backup');
const { handleCommand } = require('./commands');
const THRESHOLDS = require('../config/thresholds');

const actionTracker = new Map();

// ตรวจจับและแบน
async function detectAndBan(guild, userId, executor, actionType, count, reason) {
  if (isWhitelisted(guild.id, userId)) return;

  try {
    await guild.members.ban(userId, { reason: `[ShieldCore] ${reason}` });
    logAction(`   ⚔️ แบน: ${executor?.tag || userId}`);

    // สร้าง timestamp สวยๆ
    const now = Date.now();
    const timestamp = Math.floor(now / 1000);

    const embed = new EmbedBuilder()
      .setTitle('📋 รายงานการลงโทษ (Anti-Mod)')
      .setColor(0xFF0000)
      .setDescription('มีผู้ใช้ถูกระงับการใช้งานจากระบบป้องกันค่ะ')
      .addFields(
        { 
          name: '👤 ผู้ใช้', 
          value: `<@${userId}> (${executor?.tag || 'notsskjs'})`, 
          inline: false 
        },
        { 
          name: '⚠️ ความผิด', 
          value: `📨 ${reason}`, 
          inline: false 
        },
        { 
          name: '🔄 ครั้งที่', 
          value: `${count}`, 
          inline: true 
        },
        { 
          name: '⏰ Timeout', 
          value: '1 นาที', 
          inline: true 
        },
        { 
          name: '📅 เวลา', 
          value: `<t:${timestamp}:D> เวลา <t:${timestamp}:t>`, 
          inline: false 
        },
        { 
          name: '📍 ช่องที่เกิดเหตุ', 
          value: `#${actionType} | มัม-บ้าๆ`, 
          inline: false 
        }
      )
      .setFooter({ text: 'เมื่อวันนี้ เวลา 12:24' })
      .setTimestamp();

    await sendToLogChannel(guild, embed);

    // ตรวจสอบว่าเปิด Auto-Restore หรือไม่
    if (THRESHOLDS.AUTO_RESTORE_ON_RAID && !isLockdownMode(guild.id)) {
      setLockdownMode(guild.id, true);
      logAction('   🔒 เปิดโหมดล็อคดาวน์ และกำลังกู้คืนเซิร์ฟเวอร์...');
      await restoreServer(guild);
    } else if (!THRESHOLDS.AUTO_RESTORE_ON_RAID) {
      logAction('   ℹ️ Auto-Restore ปิดอยู่ - ใช้คำสั่ง /restore เพื่อกู้คืนเอง');
    }
  } catch (error) {
    logAction(`   ❌ ไม่สามารถแบน: ${error}`);
  }
}

// ลงทะเบียน Event Handlers
function registerAll(client) {
  
  // คำสั่ง
  client.on(Events.InteractionCreate, handleCommand);

  // ป้องกันการสร้างช่อง
  client.on(Events.ChannelCreate, async (channel) => {
    if (channel.isDMBased()) return;
    if (!channel.guild) return;

    const guild = channel.guild;
    const guildId = guild.id;

    try {
      await new Promise(resolve => setTimeout(resolve, 1000));

      const auditLogs = await guild.fetchAuditLogs({
        type: AuditLogEvent.ChannelCreate,
        limit: 1
      });

      const entry = auditLogs.entries.first();
      if (!entry || entry.targetId !== channel.id) return;

      const userId = entry.executor.id;
      if (isWhitelisted(guildId, userId)) return;

      const actionKey = `${guildId}_${userId}_channel_create`;
      const currentTime = Date.now();

      if (!actionTracker.has(actionKey)) {
        actionTracker.set(actionKey, []);
      }

      const actions = actionTracker.get(actionKey);
      actions.push(currentTime);

      const recentActions = actions.filter(t => currentTime - t < 10000);
      actionTracker.set(actionKey, recentActions);

      if (recentActions.length >= THRESHOLDS.CHANNEL_CREATE) {
        logAction(`🚨 ตรวจพบการโจมตี: สร้างช่องรัวๆ โดย ${entry.executor?.tag} ใน ${guild.name}`);

        await detectAndBan(
          guild,
          userId,
          entry.executor,
          'สร้างช่องรัวๆ',
          recentActions.length,
          `สร้างช่อง ${recentActions.length} ช่องใน 10 วินาที`
        );

        actionTracker.delete(actionKey);
      }
    } catch (error) {
      logAction(`⚠️ ข้อผิดพลาด: ${error}`);
    }
  });

  // ป้องกันการลบช่อง
  client.on(Events.ChannelDelete, async (channel) => {
    if (channel.isDMBased()) return;
    if (!channel.guild) return;

    const guild = channel.guild;
    const guildId = guild.id;

    try {
      await new Promise(resolve => setTimeout(resolve, 1000));

      const auditLogs = await guild.fetchAuditLogs({
        type: AuditLogEvent.ChannelDelete,
        limit: 1
      });

      const entry = auditLogs.entries.first();
      if (!entry || entry.targetId !== channel.id) return;

      const userId = entry.executor.id;
      if (isWhitelisted(guildId, userId)) return;

      const actionKey = `${guildId}_${userId}_channel_delete`;
      const currentTime = Date.now();

      if (!actionTracker.has(actionKey)) {
        actionTracker.set(actionKey, []);
      }

      const actions = actionTracker.get(actionKey);
      actions.push(currentTime);

      const recentActions = actions.filter(t => currentTime - t < 10000);
      actionTracker.set(actionKey, recentActions);

      if (recentActions.length >= THRESHOLDS.CHANNEL_DELETE) {
        logAction(`🚨 ตรวจพบการโจมตี: ลบช่องรัวๆ โดย ${entry.executor?.tag} ใน ${guild.name}`);

        await detectAndBan(
          guild,
          userId,
          entry.executor,
          'ลบช่องรัวๆ',
          recentActions.length,
          `ลบช่อง ${recentActions.length} ช่องใน 10 วินาที`
        );

        actionTracker.delete(actionKey);
      }
    } catch (error) {
      logAction(`⚠️ ข้อผิดพลาด: ${error}`);
    }
  });

  // ป้องกันการสร้างยศ
  client.on(Events.GuildRoleCreate, async (role) => {
    const guild = role.guild;
    const guildId = guild.id;

    try {
      await new Promise(resolve => setTimeout(resolve, 1000));

      const auditLogs = await guild.fetchAuditLogs({
        type: AuditLogEvent.RoleCreate,
        limit: 1
      });

      const entry = auditLogs.entries.first();
      if (!entry || entry.targetId !== role.id) return;

      const userId = entry.executor.id;
      if (isWhitelisted(guildId, userId)) return;

      const actionKey = `${guildId}_${userId}_role_create`;
      const currentTime = Date.now();

      if (!actionTracker.has(actionKey)) {
        actionTracker.set(actionKey, []);
      }

      const actions = actionTracker.get(actionKey);
      actions.push(currentTime);

      const recentActions = actions.filter(t => currentTime - t < 10000);
      actionTracker.set(actionKey, recentActions);

      if (recentActions.length >= THRESHOLDS.ROLE_CREATE) {
        logAction(`🚨 ตรวจพบการโจมตี: สร้างยศรัวๆ โดย ${entry.executor?.tag} ใน ${guild.name}`);

        await detectAndBan(
          guild,
          userId,
          entry.executor,
          'สร้างยศรัวๆ',
          recentActions.length,
          `สร้างยศ ${recentActions.length} ยศใน 10 วินาที`
        );

        actionTracker.delete(actionKey);
      }
    } catch (error) {
      logAction(`⚠️ ข้อผิดพลาด: ${error}`);
    }
  });

  // ป้องกันการลบยศ
  client.on(Events.GuildRoleDelete, async (role) => {
    const guild = role.guild;
    const guildId = guild.id;

    try {
      await new Promise(resolve => setTimeout(resolve, 1000));

      const auditLogs = await guild.fetchAuditLogs({
        type: AuditLogEvent.RoleDelete,
        limit: 1
      });

      const entry = auditLogs.entries.first();
      if (!entry || entry.targetId !== role.id) return;

      const userId = entry.executor.id;
      if (isWhitelisted(guildId, userId)) return;

      const actionKey = `${guildId}_${userId}_role_delete`;
      const currentTime = Date.now();

      if (!actionTracker.has(actionKey)) {
        actionTracker.set(actionKey, []);
      }

      const actions = actionTracker.get(actionKey);
      actions.push(currentTime);

      const recentActions = actions.filter(t => currentTime - t < 10000);
      actionTracker.set(actionKey, recentActions);

      if (recentActions.length >= THRESHOLDS.ROLE_DELETE) {
        logAction(`🚨 ตรวจพบการโจมตี: ลบยศรัวๆ โดย ${entry.executor?.tag} ใน ${guild.name}`);

        await detectAndBan(
          guild,
          userId,
          entry.executor,
          'ลบยศรัวๆ',
          recentActions.length,
          `ลบยศ ${recentActions.length} ยศใน 10 วินาที`
        );

        actionTracker.delete(actionKey);
      }
    } catch (error) {
      logAction(`⚠️ ข้อผิดพลาด: ${error}`);
    }
  });

  // ป้องกันการแก้ไขสิทธิ์ยศ
  client.on(Events.GuildRoleUpdate, async (oldRole, newRole) => {
    const guild = newRole.guild;
    const guildId = guild.id;

    try {
      const hadAdmin = oldRole.permissions.has('Administrator');
      const hasAdmin = newRole.permissions.has('Administrator');

      if (!hadAdmin && hasAdmin) {
        await new Promise(resolve => setTimeout(resolve, 1000));

        const auditLogs = await guild.fetchAuditLogs({
          type: AuditLogEvent.RoleUpdate,
          limit: 1
        });

        const entry = auditLogs.entries.first();
        if (!entry || entry.targetId !== newRole.id) return;

        const userId = entry.executor.id;
        if (isWhitelisted(guildId, userId)) return;

        const actionKey = `${guildId}_${userId}_permission_escalation`;
        const currentTime = Date.now();

        if (!actionTracker.has(actionKey)) {
          actionTracker.set(actionKey, []);
        }

        const actions = actionTracker.get(actionKey);
        actions.push(currentTime);

        const recentActions = actions.filter(t => currentTime - t < 10000);
        actionTracker.set(actionKey, recentActions);

        if (recentActions.length >= THRESHOLDS.PERMISSION_CHANGE) {
          logAction(`🚨 ตรวจพบการโจมตี: แก้ไขสิทธิ์เป็น Admin โดย ${entry.executor?.tag}`);

          await detectAndBan(
            guild,
            userId,
            entry.executor,
            'แก้ไขสิทธิ์',
            recentActions.length,
            `แก้ไขสิทธิ์เป็น Admin ${recentActions.length} ครั้งใน 10 วินาที`
          );

          actionTracker.delete(actionKey);
        } else {
          const embed = new EmbedBuilder()
            .setTitle('⚠️ แก้ไขสิทธิ์ยศ')
            .setColor(0xFFA500)
            .addFields(
              { name: '👤 ผู้กระทำ', value: `${entry.executor?.tag}`, inline: false },
              { name: '🎭 ยศ', value: newRole.name, inline: true },
              { name: '🔓 การเปลี่ยนแปลง', value: 'เพิ่มสิทธิ์ Administrator', inline: true }
            )
            .setTimestamp();

          await sendToLogChannel(guild, embed);
        }
      }
    } catch (error) {
      logAction(`⚠️ ข้อผิดพลาด: ${error}`);
    }
  });

  // ต่อไปจะเป็นไฟล์ที่ 2...
}

module.exports = {
  registerAll
};