// modules/botGuard.js
// 1) Unknown bots: a bot that joins and is not on the whitelist is kicked at once
// 2) Privilege guard: if someone untrusted gives a role or a member dangerous permissions, they are taken back at once
// Audit-log reasons are always English; alerts use the server's language
const { AuditLogEvent, Events } = require('discord.js');
const { isTrusted } = require('../utils/trust');
const { addedDangerousPermissions, dangerousPermissionNames } = require('../utils/permissions');
const { findAuditEntry } = require('../services/auditLog');
const { sendAlert } = require('../services/alerts');
const { logAction } = require('../utils/logger');

function createBotGuard({ client, guildId, whitelist }) {
  function safely(label, fn) {
    return async (...args) => {
      try {
        await fn(...args);
      } catch (err) {
        logAction(`bot-guard (${label}) failed: ${err.stack || err.message}`, 'ERROR');
      }
    };
  }

  async function onBotJoin(member) {
    if ((guildId && member.guild.id !== guildId)) return;
    if (!member.user.bot) return;
    if (member.id === client.user.id || whitelist.has(member.id)) return;

    // whoever invited it, a bot not on the whitelist is kicked (to keep a bot, add it with /guard whitelist-add before inviting it)
    const { executor } = await findAuditEntry(member.guild, { type: AuditLogEvent.BotAdd, targetId: member.id });

    let kicked = false;
    let kickError = null;
    try {
      await member.kick('Guard: bot is not on the whitelist');
      kicked = true;
    } catch (err) {
      kickError = err.message;
    }

    await sendAlert(client, { guild: member.guild,
      text: (tr) => ({
        title: tr('bot.title'),
        description: tr('bot.desc', { tag: member.user.tag, id: member.id }),
        fields: [
          { name: tr('bot.field.inviter'), value: executor ? `<@${executor.id}> (${executor.id})` : tr('field.unknown'), inline: true },
          { name: tr('bot.field.kick'), value: kicked ? tr('result.ok') : tr('result.failedWith', { error: kickError }), inline: true },
        ],
      }),
      color: 0xed4245,
      level: kicked ? 'WARN' : 'ERROR',
    });
  }

  async function onRoleUpdate(oldRole, newRole) {
    if ((guildId && newRole.guild.id !== guildId)) return;

    const added = addedDangerousPermissions(oldRole.permissions, newRole.permissions);
    if (added.length === 0) return;

    const { executor } = await findAuditEntry(newRole.guild, {
      type: AuditLogEvent.RoleUpdate,
      targetId: newRole.id,
    });
    if (executor && isTrusted(executor.id, newRole.guild, client, whitelist)) return;

    // revert even when we do not know who did it (safe first)
    let reverted = false;
    let revertError = null;
    try {
      await newRole.setPermissions(oldRole.permissions, 'Guard: reverted dangerous permissions that were not allowed');
      reverted = true;
    } catch (err) {
      revertError = err.message;
    }

    await sendAlert(client, { guild: newRole.guild,
      text: (tr) => ({
        title: tr('priv.role.title'),
        description: tr('priv.role.desc', { role: newRole.name, perms: added.join(', ') }),
        fields: [
          { name: tr('field.executor'), value: executor ? `<@${executor.id}> (${executor.id})` : tr('field.unknown'), inline: true },
          { name: tr('priv.field.revert'), value: reverted ? tr('result.ok') : tr('result.failedWith', { error: revertError }), inline: true },
        ],
      }),
      color: 0xed4245,
      level: reverted ? 'WARN' : 'ERROR',
    });
  }

  async function onMemberUpdate(oldMember, newMember) {
    if ((guildId && newMember.guild.id !== guildId)) return;
    if (newMember.id === client.user.id) return;
    // a member not in the cache has no old roles; comparing would make every role look "just added"
    if (oldMember.partial || !oldMember.roles) return;

    const addedRoles = newMember.roles.cache.filter((role) => !oldMember.roles.cache.has(role.id));
    const dangerousRoles = addedRoles.filter((role) => dangerousPermissionNames(role.permissions).length > 0);
    if (dangerousRoles.size === 0) return;

    const { executor } = await findAuditEntry(newMember.guild, {
      type: AuditLogEvent.MemberRoleUpdate,
      targetId: newMember.id,
    });
    if (executor && isTrusted(executor.id, newMember.guild, client, whitelist)) return;

    let removed = false;
    let removeError = null;
    try {
      await newMember.roles.remove(dangerousRoles, 'Guard: removed roles with dangerous permissions that were not allowed');
      removed = true;
    } catch (err) {
      removeError = err.message;
    }

    await sendAlert(client, { guild: newMember.guild,
      text: (tr) => ({
        title: tr('priv.member.title'),
        description: tr('priv.member.desc', { user: newMember.id, roles: dangerousRoles.map((role) => role.name).join(', ') }),
        fields: [
          { name: tr('field.executor'), value: executor ? `<@${executor.id}> (${executor.id})` : tr('field.unknown'), inline: true },
          { name: tr('priv.field.remove'), value: removed ? tr('result.ok') : tr('result.failedWith', { error: removeError }), inline: true },
        ],
      }),
      color: 0xed4245,
      level: removed ? 'WARN' : 'ERROR',
    });
  }

  function register() {
    client.on(Events.GuildMemberAdd, safely('botJoin', onBotJoin));
    client.on(Events.GuildRoleUpdate, safely('roleUpdate', onRoleUpdate));
    client.on(Events.GuildMemberUpdate, safely('memberUpdate', onMemberUpdate));
  }

  return { register };
}

module.exports = { createBotGuard };
