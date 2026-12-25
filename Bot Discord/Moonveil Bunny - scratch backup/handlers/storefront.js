// handlers/storefront.js
// /setup-shop: ส่งหน้าร้านลงห้องหน้าร้าน (รันซ้ำจะแก้ข้อความเดิม ไม่ส่งซ้ำ)
const {
  ActionRowBuilder,
  ButtonStyle,
  MessageFlags,
  SlashCommandBuilder,
} = require('discord.js');
const { env } = require('../config/env');
const { commandNames } = require('../config/shop');
const { Setting } = require('../models');
const { storefrontEmbed } = require('../utils/embeds');
const { button } = require('../utils/components');
const { isAdminMember } = require('../utils/permissions');
const { replyError } = require('../utils/reply');
const { logAction } = require('../utils/logger');

const SETTING_KEY = 'storefrontMessageId';

function storefrontComponents() {
  return [
    new ActionRowBuilder().addComponents(
      button({ id: 'shop:browse', label: 'ดูสินค้า', style: ButtonStyle.Primary, emoji: 'shop' }),
      button({ id: 'shop:topup', label: 'เติมเงิน', style: ButtonStyle.Success, emoji: 'topup' }),
      button({ id: 'shop:balance', label: 'เช็คเงิน', style: ButtonStyle.Secondary, emoji: 'balance' }),
      button({ id: 'shop:ticket', label: 'ตั๋ว', style: ButtonStyle.Secondary, emoji: 'ticket' }),
      button({ id: 'shop:inventory', label: 'คลังของฉัน', style: ButtonStyle.Secondary, emoji: 'inventory' })
    ),
  ];
}

async function publishStorefront(client) {
  const channel = await client.channels.fetch(env.STOREFRONT_CHANNEL_ID);
  const payload = { embeds: [storefrontEmbed()], components: storefrontComponents() };

  const saved = await Setting.findOne({ key: SETTING_KEY }).lean();
  if (saved && saved.value) {
    try {
      const message = await channel.messages.fetch(saved.value);
      await message.edit(payload);
      return 'updated';
    } catch (err) {
      logAction(`ไม่พบข้อความหน้าร้านเดิม จะส่งข้อความใหม่: ${err.message}`);
    }
  }

  const message = await channel.send(payload);
  await Setting.updateOne({ key: SETTING_KEY }, { value: message.id }, { upsert: true });
  return 'created';
}

function commands() {
  return [
    new SlashCommandBuilder()
      .setName(commandNames.setupShop)
      .setDescription('ส่งหน้าต่างร้านค้าลงห้องหน้าร้าน (แอดมินเท่านั้น)'),
  ];
}

async function handleInteraction(interaction) {
  if (!interaction.isChatInputCommand() || interaction.commandName !== commandNames.setupShop) {
    return false;
  }

  if (!isAdminMember(interaction.member)) {
    await replyError(interaction, 'คำสั่งนี้ใช้ได้เฉพาะแอดมินเท่านั้นค่ะ');
    return true;
  }

  await interaction.deferReply({ flags: MessageFlags.Ephemeral });
  try {
    const result = await publishStorefront(interaction.client);
    await interaction.editReply(
      result === 'updated' ? '✅ แก้ไขหน้าร้านเดิมแล้ว' : '✅ ส่งหน้าร้านลงห้องหน้าร้านแล้ว'
    );
  } catch (err) {
    logAction(`ส่งหน้าร้านไม่สำเร็จ: ${err.message}`, 'ERROR');
    await interaction.editReply(`❌ ส่งหน้าร้านไม่สำเร็จ: ${err.message}`);
  }
  return true;
}

module.exports = { commands, handleInteraction };
