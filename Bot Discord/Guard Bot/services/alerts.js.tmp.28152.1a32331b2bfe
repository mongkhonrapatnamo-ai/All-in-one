// services/alerts.js
// Sends incident and punishment reports to the server's log channel (set in Discord with /guard log-channel)
// and always writes them to the logs/ folder.
// Callers pass text: (tr) => ({ title, description, fields }). The log channel gets the server's
// language (/guard language); the log file always gets English.
const { EmbedBuilder } = require('discord.js');
const { env } = require('../config/env');
const { logAction } = require('../utils/logger');
const { translator } = require('../utils/i18n');

let settingsStore = null;

/** index.js hands over the settings store when the bot starts */
function useSettings(store) {
  settingsStore = store;
}

function guildSettings(guild) {
  return guild && settingsStore ? settingsStore.get(guild.id) : {};
}

function logChannelIdFor(guild) {
  // GUARD_LOG_CHANNEL_ID in .env still works (older setup), but the channel set in Discord wins
  return guildSettings(guild).logChannelId || env.GUARD_LOG_CHANNEL_ID || null;
}

function languageFor(guild) {
  return guildSettings(guild).language;
}

async function sendAlert(client, { guild = null, text, color = 0xed4245, level = 'WARN' }) {
  const where = guild ? `[${guild.name}] ` : '';
  const logged = text(translator('en'));
  logAction(`${where}${logged.title} ${logged.description || ''}`.trim(), level === 'ERROR' ? 'ERROR' : 'INFO');

  const channelId = logChannelIdFor(guild);
  if (!channelId) return; // no log channel yet: the log file only

  try {
    const { title, description = '', fields = [] } = text(translator(languageFor(guild)));
    const channel = await client.channels.fetch(channelId);
    const embed = new EmbedBuilder().setTitle(title).setColor(color).setTimestamp();
    if (description) embed.setDescription(description.slice(0, 4000));
    if (fields.length > 0) {
      embed.addFields(
        fields.map((field) => ({
          name: field.name.slice(0, 256),
          value: String(field.value || '-').slice(0, 1024),
          inline: Boolean(field.inline),
        }))
      );
    }
    await channel.send({ embeds: [embed], allowedMentions: { parse: [] } });
  } catch (err) {
    logAction(`Could not post to the log channel: ${err.message}`, 'ERROR');
  }
}

module.exports = { sendAlert, useSettings, logChannelIdFor, languageFor };
