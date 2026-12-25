// modules/commands.js
// /guard is for the server owner only: set the log channel, see the status, manage the whitelist,
// and choose the language Guard uses in this server.
const {
  ActionRowBuilder, ChannelType, EmbedBuilder, MessageFlags, ModalBuilder, PermissionFlagsBits, SlashCommandBuilder,
  TextInputBuilder, TextInputStyle,
} = require('discord.js');
const guardConfig = require('../config/guard');
const { logChannelIdFor, sendAlert } = require('../services/alerts');
const { logAction } = require('../utils/logger');
const { LANGS, pick, t, translator, localized } = require('../utils/i18n');

// the owner password pop-up (see utils/adminLock.js)
function unlockModal(lang) {
  const tr = translator(lang);
  return new ModalBuilder().setCustomId('guard:unlock').setTitle(tr('unlock.title')).addComponents(
    new ActionRowBuilder().addComponents(
      new TextInputBuilder().setCustomId('pw').setLabel(tr('unlock.label'))
        .setPlaceholder('xxxx-xxxx-xxxx-xxxx-xxxx-xxxx').setStyle(TextInputStyle.Short).setRequired(true).setMaxLength(100)
    )
  );
}

// English is the base text; Discord shows the Thai text to people whose Discord is in Thai
const describe = (key) => [t('en', key), localized(key)];

function commands() {
  const [guardText, guardTh] = describe('cmd.guard');
  const sub = (s, name, key) => {
    const [text, th] = describe(key);
    return s.setName(name).setDescription(text).setDescriptionLocalizations(th);
  };
  const option = (o, name, key) => {
    const [text, th] = describe(key);
    return o.setName(name).setDescription(text).setDescriptionLocalizations(th);
  };
  return [
    new SlashCommandBuilder()
      .setName('guard')
      .setDescription(guardText)
      .setDescriptionLocalizations(guardTh)
      .setDefaultMemberPermissions(PermissionFlagsBits.Administrator)
      .addSubcommand((s) => sub(s, 'status', 'cmd.status'))
      .addSubcommand((s) =>
        sub(s, 'log-channel', 'cmd.logChannel').addChannelOption((o) =>
          option(o, 'channel', 'cmd.logChannel.channel').addChannelTypes(ChannelType.GuildText).setRequired(true)
        )
      )
      .addSubcommand((s) =>
        sub(s, 'whitelist-add', 'cmd.whitelistAdd').addUserOption((o) => option(o, 'user', 'cmd.whitelist.user').setRequired(true))
      )
      .addSubcommand((s) =>
        sub(s, 'whitelist-remove', 'cmd.whitelistRemove').addUserOption((o) => option(o, 'user', 'cmd.whitelist.user').setRequired(true))
      )
      .addSubcommand((s) => sub(s, 'whitelist-list', 'cmd.whitelistList'))
      .addSubcommand((s) =>
        sub(s, 'language', 'cmd.language').addStringOption((o) =>
          option(o, 'language', 'cmd.language.language')
            .setRequired(true)
            // each language is named in its own language (lang.name)
            .addChoices(...LANGS.map((lang) => ({ name: t(lang, 'lang.name'), value: lang })))
        )
      ),
  ];
}

function createCommandHandler({ guildId, whitelist, settings, lock }) {
  async function reply(interaction, payload) {
    await interaction.reply({ ...payload, flags: MessageFlags.Ephemeral, allowedMentions: { parse: [] } });
  }

  const langOf = (guild) => pick(guild ? settings.get(guild.id).language : null);

  // the password pop-up came back
  async function handleUnlock(interaction) {
    const tr = translator(langOf(interaction.guild));
    if (!interaction.guild || interaction.user.id !== interaction.guild.ownerId) {
      await reply(interaction, { content: tr('reply.ownerOnly') });
      return true;
    }
    if (!lock) {
      // no password set yet (lock = null): /guard is off, protection still runs
      await reply(interaction, { content: tr('reply.noPassword') });
      return true;
    }
    const r = await lock.tryUnlock(interaction.user.id, interaction.fields.getTextInputValue('pw').trim());
    const minutes = lock.unlockMs / 60e3;
    if (r.ok) {
      logAction(`Owner ${interaction.user.id} unlocked /guard (${minutes} minutes)`);
      await reply(interaction, { content: tr('reply.unlocked', { min: minutes }) });
      return true;
    }
    const locked = r.lockedForMs > 0;
    const min = Math.ceil(r.lockedForMs / 60e3);
    // answer first: Discord gives 3 seconds, and the log channel may be slow
    await reply(interaction, {
      content: locked ? tr('reply.lockedOut', { min }) : tr('reply.wrongPassword', { left: r.left }),
    });
    const user = interaction.user.id;
    await sendAlert(interaction.client, {
      guild: interaction.guild,
      text: (at) => (locked
        ? { title: at('alert.lockedOut.title'), description: at('alert.lockedOut.desc', { user, tries: lock.maxTries, min }) }
        : { title: at('alert.wrongPassword.title'), description: at('alert.wrongPassword.desc', { user, left: r.left }) }),
      color: locked ? 0xed4245 : 0xfee75c,
      level: 'WARN',
    });
    return true;
  }

  async function handleInteraction(interaction) {
    if (interaction.isModalSubmit() && interaction.customId === 'guard:unlock') return handleUnlock(interaction);
    if (!interaction.isChatInputCommand() || interaction.commandName !== 'guard') return false;

    let tr = translator(langOf(interaction.guild));
    if (!interaction.guild || (guildId && interaction.guild.id !== guildId)) {
      await reply(interaction, { content: tr('reply.wrongServer') });
      return true;
    }
    if (interaction.user.id !== interaction.guild.ownerId) {
      await reply(interaction, { content: tr('reply.ownerOnly') });
      return true;
    }
    if (!lock) {
      await reply(interaction, { content: tr('reply.noPassword') });
      return true;
    }
    // if the owner's account is stolen, the thief still cannot whitelist their own bot without the password
    if (!lock.isUnlocked(interaction.user.id)) {
      await interaction.showModal(unlockModal(langOf(interaction.guild)));
      return true;
    }

    const sub = interaction.options.getSubcommand();

    if (sub === 'language') {
      const lang = pick(interaction.options.getString('language', true));
      settings.set(interaction.guild.id, { language: lang });
      logAction(`Owner ${interaction.user.id} set the language of ${interaction.guild.name} to ${lang}`);
      tr = translator(lang);
      await reply(interaction, { content: tr('reply.languageSet') });
      return true;
    }

    if (sub === 'log-channel') {
      const channel = interaction.options.getChannel('channel', true);
      const perms = channel.permissionsFor(interaction.guild.members.me);
      if (!perms || !perms.has([PermissionFlagsBits.ViewChannel, PermissionFlagsBits.SendMessages, PermissionFlagsBits.EmbedLinks])) {
        await reply(interaction, { content: tr('reply.cannotPost', { channel: channel.id }) });
        return true;
      }
      settings.set(interaction.guild.id, { logChannelId: channel.id });
      logAction(`Owner ${interaction.user.id} set the log channel of ${interaction.guild.name} to ${channel.id}`);
      await channel
        .send({ embeds: [new EmbedBuilder().setTitle(tr('logChannel.testTitle')).setColor(0x57f287).setTimestamp()] })
        .catch(() => {});
      await reply(interaction, { content: tr('reply.logChannelSet', { channel: channel.id }) });
      return true;
    }

    if (sub === 'status') {
      const logId = logChannelIdFor(interaction.guild);
      const { nuke, spam } = guardConfig;
      const embed = new EmbedBuilder()
        .setTitle(tr('status.title'))
        .setColor(logId ? 0x57f287 : 0xfee75c)
        .addFields(
          { name: tr('status.logChannel'), value: logId ? `<#${logId}>` : tr('status.notSet'), inline: true },
          { name: tr('status.whitelist'), value: tr('status.entries', { n: whitelist.list().length }), inline: true },
          { name: tr('status.language'), value: tr('lang.name'), inline: true },
          {
            name: 'Anti-nuke',
            value: tr('status.nuke', { per: nuke.perCategoryLimit, total: nuke.totalLimit, sec: nuke.windowMs / 1000 }),
          },
          {
            name: 'Anti-spam',
            value: tr('status.spam', { flood: spam.floodLimit, sec: spam.floodWindowMs / 1000, mention: spam.mentionLimit }),
          }
        )
        .setTimestamp();
      await reply(interaction, { embeds: [embed] });
      return true;
    }

    if (sub === 'whitelist-add') {
      const user = interaction.options.getUser('user', true);
      const added = whitelist.add(user.id);
      logAction(`Owner ${interaction.user.id} added ${user.id} to the whitelist`);
      await reply(interaction, {
        content: added ? tr('reply.whitelistAdded', { user: user.id }) : tr('reply.whitelistAlready', { user: user.id }),
      });
      return true;
    }

    if (sub === 'whitelist-remove') {
      const user = interaction.options.getUser('user', true);
      const removed = whitelist.remove(user.id);
      logAction(`Owner ${interaction.user.id} removed ${user.id} from the whitelist`);
      await reply(interaction, {
        content: removed ? tr('reply.whitelistRemoved', { user: user.id }) : tr('reply.whitelistNotThere', { user: user.id }),
      });
      return true;
    }

    if (sub === 'whitelist-list') {
      const ids = whitelist.list();
      await reply(interaction, {
        content: ids.length === 0 ? tr('reply.whitelistEmpty') : ids.map((id) => `<@${id}>`).join('\n'),
      });
      return true;
    }

    return false;
  }

  return { handleInteraction };
}

module.exports = { commands, createCommandHandler, unlockModal };
