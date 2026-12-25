// index.js
// Guard bot entry point: check .env -> load the whitelist and settings -> hook the modules to events -> log in
// /guard registers itself when the bot comes online and when it joins a new server; no deploy step needed
const path = require('path');
const { Client, Events, GatewayIntentBits } = require('discord.js');
const { env, validateEnv, passwordProblem } = require('./config/env');
const { createWhitelist } = require('./utils/whitelist');
const { createSettings } = require('./utils/settings');
const { logAction, setSecrets } = require('./utils/logger');
const { useSettings, sendAlert } = require('./services/alerts');
const { pick, translator } = require('./utils/i18n');
const { createAntiNuke } = require('./modules/antiNuke');
const { createBotGuard } = require('./modules/botGuard');
const { createAntiSpam } = require('./modules/antiSpam');
const { commands, createCommandHandler } = require('./modules/commands');
const { createLock } = require('./utils/adminLock');

process.on('unhandledRejection', (reason) => {
  logAction(`unhandledRejection: ${reason && reason.stack ? reason.stack : reason}`, 'ERROR');
});

process.on('uncaughtException', (err) => {
  logAction(`uncaughtException: ${err.stack || err.message}`, 'ERROR');
  process.exit(1);
});

async function main() {
  validateEnv();
  setSecrets([env.DISCORD_BOT_TOKEN, env.ADMIN_PASSWORD_HASH]);
  // /guard needs the owner password first (each unlock lasts 30 minutes)
  // no password yet: protection runs as normal, but /guard stays off until npm run setup
  const pwProblem = passwordProblem();
  const lock = pwProblem ? null : createLock({ hash: env.ADMIN_PASSWORD_HASH });
  const pwWarningKey = pwProblem === 'invalid' ? 'alert.noPassword.invalid' : 'alert.noPassword.missing';
  if (pwProblem) logAction(translator('en')(pwWarningKey), 'ERROR');

  // a broken whitelist or settings file stops the bot at once (better than punishing everyone, the shop bot included)
  const whitelist = createWhitelist(path.join(__dirname, 'data', 'whitelist.json'), env.WHITELIST_IDS);
  const settings = createSettings(path.join(__dirname, 'data', 'settings.json'));
  useSettings(settings);

  // these intents must also be on in the Developer Portal: Server Members Intent and Message Content Intent
  const client = new Client({
    intents: [
      GatewayIntentBits.Guilds,
      GatewayIntentBits.GuildMembers,
      GatewayIntentBits.GuildModeration,
      GatewayIntentBits.GuildWebhooks,
      GatewayIntentBits.GuildMessages,
      GatewayIntentBits.MessageContent,
    ],
  });

  // empty = protect every server the bot is in
  const guildId = env.GUILD_ID || null;
  const commandHandler = createCommandHandler({ guildId, whitelist, settings, lock });

  createAntiNuke({ client, guildId, whitelist }).register();
  createBotGuard({ client, guildId, whitelist }).register();
  createAntiSpam({ client, guildId }).register();

  client.on(Events.InteractionCreate, async (interaction) => {
    try {
      await commandHandler.handleInteraction(interaction);
    } catch (err) {
      logAction(`Guard command failed: ${err.stack || err.message}`, 'ERROR');
      if (interaction.isRepliable() && !interaction.replied && !interaction.deferred) {
        const lang = pick(interaction.guild ? settings.get(interaction.guild.id).language : null);
        await interaction.reply({ content: translator(lang)('reply.error'), ephemeral: true }).catch(() => {});
      }
    }
  });

  async function registerCommands(guild) {
    if (guildId && guild.id !== guildId) return;
    try {
      await guild.commands.set(commands().map((c) => c.toJSON()));
      logAction(`Registered /guard in ${guild.name}`);
    } catch (err) {
      logAction(`Could not register /guard in ${guild.name}: ${err.message}`, 'ERROR');
    }
  }

  client.once(Events.ClientReady, async (readyClient) => {
    logAction(`Guard bot is ready as ${readyClient.user.tag} (whitelist: ${whitelist.list().length} entries)`);
    for (const guild of readyClient.guilds.cache.values()) {
      await registerCommands(guild);
      if (guildId && guild.id !== guildId) continue;
      const hasLog = Boolean(settings.get(guild.id).logChannelId || env.GUARD_LOG_CHANNEL_ID);
      if (hasLog) {
        const n = whitelist.list().length;
        await sendAlert(readyClient, { guild,
          text: (tr) => ({ title: tr('alert.online.title'), description: tr('alert.online.desc', { n }) }),
          color: 0x57f287,
          level: 'INFO',
        });
        if (pwProblem) {
          await sendAlert(readyClient, { guild,
            text: (tr) => ({ title: tr('alert.noPassword.title'), description: tr(pwWarningKey) }),
            color: 0xfee75c,
            level: 'WARN',
          });
        }
      } else {
        logAction(`[${guild.name}] No log channel yet: the server owner should type /guard log-channel`);
      }
    }
  });
  client.on(Events.GuildCreate, registerCommands);

  let shuttingDown = false;
  const shutdown = (signal) => {
    if (shuttingDown) return;
    shuttingDown = true;
    logAction(`Shutting down the Guard bot (${signal})`);
    client.destroy();
    process.exit(0);
  };
  process.on('SIGINT', () => shutdown('SIGINT'));
  process.on('SIGTERM', () => shutdown('SIGTERM'));

  await client.login(env.DISCORD_BOT_TOKEN);
}

main().catch((err) => {
  logAction(`Could not start the Guard bot: ${err.message}`, 'ERROR');
  if (/disallowed intents/i.test(err.message)) {
    logAction(
      'Fix: open https://discord.com/developers/applications > pick the Guard bot app > Bot > ' +
        'Privileged Gateway Intents > turn on SERVER MEMBERS INTENT and MESSAGE CONTENT INTENT > Save Changes, then run npm start again',
      'ERROR'
    );
  }
  process.exit(1);
});
