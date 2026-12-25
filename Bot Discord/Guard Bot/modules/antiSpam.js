// modules/antiSpam.js
// Anti-spam: message floods, @everyone / mass mentions, invites to other servers, scam links
// These rules apply to everyone who is not a bot, admins included
const guardConfig = require('../config/guard');
const { extractInviteCodes, findSuspiciousHosts } = require('../utils/links');
const { sendAlert } = require('../services/alerts');
const { logAction } = require('../utils/logger');

const RECENT_CLEANUP_THRESHOLD = 5000;

function createAntiSpam({ client, guildId }) {
  // each user's recent messages, to spot a flood and delete it
  const recent = new Map();

  function pruneRecent(now) {
    for (const [userId, messages] of recent) {
      const kept = messages.filter((message) => now - message.createdTimestamp < guardConfig.spam.floodWindowMs);
      if (kept.length === 0) recent.delete(userId);
      else recent.set(userId, kept);
    }
  }

  async function removeMessage(message) {
    await message.delete().catch(() => {});
  }

  // returns (tr) => text, so the result can be shown in any language
  async function timeoutAuthor(message, reason) {
    if (!message.member) return (tr) => tr('spam.notMember');
    try {
      await message.member.timeout(guardConfig.spam.timeoutMs, `Guard: ${reason}`);
      return (tr) => tr('result.ok');
    } catch (err) {
      return (tr) => tr('result.failedWith', { error: err.message });
    }
  }

  async function checkFlood(message) {
    const now = Date.now();
    const previous = (recent.get(message.author.id) || []).filter(
      (item) => now - item.createdTimestamp < guardConfig.spam.floodWindowMs
    );
    previous.push(message);
    recent.set(message.author.id, previous);

    if (recent.size > RECENT_CLEANUP_THRESHOLD) pruneRecent(now);
    if (previous.length < guardConfig.spam.floodLimit) return false;

    recent.delete(message.author.id);
    for (const item of previous) await removeMessage(item);
    const timeout = await timeoutAuthor(message, 'message flood');

    await sendAlert(client, { guild: message.guild,
      text: (tr) => ({
        title: tr('spam.flood.title'),
        description: tr('spam.flood.desc', { user: message.author.id, count: previous.length, sec: guardConfig.spam.floodWindowMs / 1000 }),
        fields: [{ name: tr('spam.field.timeout'), value: timeout(tr), inline: true }],
      }),
      color: 0xfee75c,
    });
    return true;
  }

  async function checkMassMention(message) {
    const everyone = message.mentions.everyone;
    const userMentions = message.mentions.users.size;
    if (!everyone && userMentions < guardConfig.spam.mentionLimit) return false;

    await removeMessage(message);
    await sendAlert(client, { guild: message.guild,
      text: (tr) => ({
        title: tr('spam.mention.title'),
        description: tr('spam.mention.desc', {
          user: message.author.id,
          who: everyone ? '@everyone/@here' : tr('spam.mention.users', { n: userMentions }),
        }),
      }),
      color: 0xfee75c,
    });
    return true;
  }

  async function checkInvites(message) {
    const codes = extractInviteCodes(message.content);
    for (const code of codes) {
      const invite = await client.fetchInvite(code).catch(() => null);
      // invites to this server are fine; invites to other servers, or dead ones, are deleted
      if (invite && invite.guild && invite.guild.id === message.guild.id) continue;

      await removeMessage(message);
      await sendAlert(client, { guild: message.guild,
        text: (tr) => ({ title: tr('spam.invite.title'), description: tr('spam.invite.desc', { user: message.author.id, code }) }),
        color: 0xfee75c,
      });
      return true;
    }
    return false;
  }

  async function checkPhishing(message) {
    const suspicious = findSuspiciousHosts(message.content);
    if (suspicious.length === 0) return false;

    await removeMessage(message);
    const timeout = await timeoutAuthor(message, 'scam link');
    await sendAlert(client, { guild: message.guild,
      text: (tr) => ({
        title: tr('spam.phish.title'),
        description: tr('spam.phish.desc', { user: message.author.id }),
        fields: [
          { name: tr('spam.field.domains'), value: suspicious.join('\n'), inline: true },
          { name: tr('spam.field.timeout'), value: timeout(tr), inline: true },
        ],
      }),
      color: 0xed4245,
    });
    return true;
  }

  async function onMessage(message) {
    if (!message.guild || (guildId && message.guild.id !== guildId)) return;
    if (message.author.bot) return;

    try {
      if (await checkFlood(message)) return;
      if (await checkMassMention(message)) return;
      if (await checkInvites(message)) return;
      await checkPhishing(message);
    } catch (err) {
      logAction(`anti-spam failed: ${err.stack || err.message}`, 'ERROR');
    }
  }

  function register() {
    client.on('messageCreate', onMessage);
  }

  return { register };
}

module.exports = { createAntiSpam };
