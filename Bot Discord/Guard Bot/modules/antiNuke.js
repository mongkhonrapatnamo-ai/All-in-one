// modules/antiNuke.js
// Anti-nuke: counts destructive actions per person; at the limit it removes all their roles, then bans them
// Counted kinds: channel deleted, role deleted, member kicked, member banned, webhook created
const { AuditLogEvent, Events } = require('discord.js');
const guardConfig = require('../config/guard');
const { createSlidingCounter } = require('../utils/slidingWindow');
const { isTrusted } = require('../utils/trust');
const { findAuditEntry } = require('../services/auditLog');
const { sendAlert } = require('../services/alerts');
const { logAction } = require('../utils/logger');

// message keys in locales/
const CATEGORY_LABEL = {
  channelDelete: 'nuke.channelDelete',
  roleDelete: 'nuke.roleDelete',
  memberKick: 'nuke.memberKick',
  memberBan: 'nuke.memberBan',
  webhookCreate: 'nuke.webhookCreate',
};

const SEEN_TTL_MS = 60 * 1000;

function createAntiNuke({ client, guildId, whitelist }) {
  const perCategory = createSlidingCounter(guardConfig.nuke.windowMs);
  const total = createSlidingCounter(guardConfig.nuke.windowMs);
  const punishedAt = new Map();
  const seenEntries = new Map();

  // each audit log entry is counted once (webhooksUpdate can fire several times for one action)
  function alreadySeen(entryId) {
    const now = Date.now();
    if (seenEntries.has(entryId)) return true;
    seenEntries.set(entryId, now);

    if (seenEntries.size > 5000) {
      for (const [id, time] of seenEntries) {
        if (now - time > SEEN_TTL_MS) seenEntries.delete(id);
      }
    }
    return false;
  }

  // describe: (tr) => text, so the alert can be written in any language
  async function punish(guild, executor, describe) {
    const last = punishedAt.get(executor.id);
    if (last && Date.now() - last < guardConfig.punishCooldownMs) return;
    punishedAt.set(executor.id, Date.now());

    const errors = [];
    let rolesRemoved = 0;

    const member = await guild.members.fetch(executor.id).catch(() => null);
    if (member) {
      const removable = member.roles.cache.filter((role) => role.id !== guild.id && role.editable);
      if (removable.size > 0) {
        try {
          await member.roles.remove(removable, 'Guard: anti-nuke');
          rolesRemoved = removable.size;
        } catch (err) {
          errors.push(['nuke.err.roles', { error: err.message }]);
        }
      }
    } else {
      errors.push(['nuke.err.notMember']);
    }

    let banned = false;
    try {
      await guild.bans.create(executor.id, { reason: 'Guard: anti-nuke', deleteMessageSeconds: 86400 });
      banned = true;
    } catch (err) {
      errors.push(['nuke.err.ban', { error: err.message }]);
    }

    await sendAlert(client, { guild,
      text: (tr) => ({
        title: tr('nuke.punish.title'),
        description: describe(tr),
        fields: [
          { name: tr('field.executor'), value: `<@${executor.id}> (${executor.id})`, inline: true },
          { name: tr('nuke.field.roles'), value: tr('nuke.rolesCount', { n: rolesRemoved }), inline: true },
          { name: tr('nuke.field.ban'), value: banned ? tr('result.ok') : tr('result.failed'), inline: true },
          {
            name: tr('field.errors'),
            value: errors.length > 0 ? errors.map(([key, vars]) => tr(key, vars)).join('\n') : tr('field.none'),
            inline: false,
          },
        ],
      }),
      color: 0xed4245,
      level: errors.length > 0 ? 'ERROR' : 'WARN',
    });
  }

  async function onDestructive(guild, { category, auditType, targetId = null, describe, alertIfUnknown }) {
    const { entry, executor, error } = await findAuditEntry(guild, { type: auditType, targetId });

    if (!entry) {
      if (error || alertIfUnknown) {
        await sendAlert(client, { guild,
          text: (tr) => ({
            title: tr('nuke.noEntry.title'),
            description: `${tr(CATEGORY_LABEL[category])}: ${describe()}`,
            fields: error ? [{ name: tr('field.errors'), value: error }] : [],
          }),
          color: 0xfee75c,
        });
      }
      return;
    }

    if (alreadySeen(entry.id)) return;

    if (!executor) {
      await sendAlert(client, { guild,
        text: (tr) => ({ title: tr('nuke.unknown.title'), description: `${tr(CATEGORY_LABEL[category])}: ${describe()}` }),
        color: 0xfee75c,
      });
      return;
    }

    if (isTrusted(executor.id, guild, client, whitelist)) return;

    const perCat = perCategory.hit(`${executor.id}:${category}`);
    const all = total.hit(executor.id);
    const what = describe();
    const counted = (tr) => tr('nuke.counted', {
      label: tr(CATEGORY_LABEL[category]), user: executor.id, what,
      perCat, perLimit: guardConfig.nuke.perCategoryLimit, all, totalLimit: guardConfig.nuke.totalLimit,
    });

    if (perCat >= guardConfig.nuke.perCategoryLimit || all >= guardConfig.nuke.totalLimit) {
      await punish(guild, executor, counted);
    } else {
      await sendAlert(client, { guild,
        text: (tr) => ({ title: tr('nuke.counted.title'), description: counted(tr) }),
        color: 0xfee75c,
        level: 'INFO',
      });
    }
  }

  function safely(label, fn) {
    return async (...args) => {
      try {
        await fn(...args);
      } catch (err) {
        logAction(`anti-nuke (${label}) failed: ${err.stack || err.message}`, 'ERROR');
      }
    };
  }

  function register() {
    client.on(
      Events.ChannelDelete,
      safely('channelDelete', async (channel) => {
        if (!channel.guild || (guildId && channel.guild.id !== guildId)) return;
        await onDestructive(channel.guild, {
          category: 'channelDelete',
          auditType: AuditLogEvent.ChannelDelete,
          targetId: channel.id,
          alertIfUnknown: true,
          describe: () => `#${channel.name}`,
        });
      })
    );

    client.on(
      Events.GuildRoleDelete,
      safely('roleDelete', async (role) => {
        if ((guildId && role.guild.id !== guildId)) return;
        await onDestructive(role.guild, {
          category: 'roleDelete',
          auditType: AuditLogEvent.RoleDelete,
          targetId: role.id,
          alertIfUnknown: true,
          describe: () => role.name,
        });
      })
    );

    // leaving the server fires this event too: with no kick in the audit log, the member left on their own
    client.on(
      Events.GuildMemberRemove,
      safely('memberKick', async (member) => {
        if ((guildId && member.guild.id !== guildId)) return;
        await onDestructive(member.guild, {
          category: 'memberKick',
          auditType: AuditLogEvent.MemberKick,
          targetId: member.id,
          describe: () => member.user.tag,
        });
      })
    );

    client.on(
      Events.GuildBanAdd,
      safely('memberBan', async (ban) => {
        if ((guildId && ban.guild.id !== guildId)) return;
        await onDestructive(ban.guild, {
          category: 'memberBan',
          auditType: AuditLogEvent.MemberBanAdd,
          targetId: ban.user.id,
          describe: () => ban.user.tag,
        });
      })
    );

    // webhooksUpdate does not say which webhook, so look for the newest webhook creation not counted yet
    client.on(
      Events.WebhooksUpdate,
      safely('webhookCreate', async (channel) => {
        if (!channel.guild || (guildId && channel.guild.id !== guildId)) return;
        await onDestructive(channel.guild, {
          category: 'webhookCreate',
          auditType: AuditLogEvent.WebhookCreate,
          targetId: null,
          describe: () => `#${channel.name}`,
        });
      })
    );
  }

  return { register };
}

module.exports = { createAntiNuke };
