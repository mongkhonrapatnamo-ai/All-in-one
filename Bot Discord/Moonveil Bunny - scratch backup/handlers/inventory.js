// handlers/inventory.js
// คลังของฉัน: ดูรายการที่เคยซื้อ และรับไฟล์ซ้ำได้โดยไม่เสียพอยต์
const {
  ActionRowBuilder,
  ButtonStyle,
  MessageFlags,
  SlashCommandBuilder,
  StringSelectMenuBuilder,
} = require('discord.js');
const shop = require('../config/shop');
const { Purchase } = require('../models');
const { redeliverPurchase } = require('../services/purchases');
const { button } = require('../utils/components');
const { checkCooldown } = require('../utils/cooldown');
const { replyEphemeral, replyError } = require('../utils/reply');
const { logAction } = require('../utils/logger');

const PAGE_PREFIX = 'inventory:page:';
const PICK_ID = 'inventory:pick';
const DELIVERED_STATUSES = ['delivered', 'undelivered'];

const STATUS_TEXT = {
  delivered: 'ส่งแล้ว',
  undelivered: 'ส่งไม่สำเร็จ (กดรับใหม่ได้)',
};

async function inventoryPayload(userId, requestedPage) {
  const filter = { userId, status: { $in: DELIVERED_STATUSES } };
  const total = await Purchase.countDocuments(filter);

  if (total === 0) {
    return { content: 'ยังไม่มีรายการในคลังของคุณค่ะ ไปเลือกซื้อสินค้าจากหน้าร้านได้เลย', components: [] };
  }

  const totalPages = Math.ceil(total / shop.pageSize);
  const page = Math.min(Math.max(requestedPage, 0), totalPages - 1);
  const items = await Purchase.find(filter)
    .sort({ createdAt: -1 })
    .skip(page * shop.pageSize)
    .limit(shop.pageSize)
    .lean();

  const menu = new StringSelectMenuBuilder()
    .setCustomId(PICK_ID)
    .setPlaceholder('เลือกรายการที่ต้องการรับไฟล์อีกครั้ง')
    .addOptions(
      items.map((item) => ({
        label: item.productName.slice(0, 100),
        description: `${item.orderCode} • ${STATUS_TEXT[item.status]}`.slice(0, 100),
        value: item.orderCode,
      }))
    );

  const nav = new ActionRowBuilder().addComponents(
    button({
      id: `${PAGE_PREFIX}${page - 1}`,
      label: 'ก่อนหน้า',
      style: ButtonStyle.Secondary,
      disabled: page === 0,
    }),
    button({
      id: `${PAGE_PREFIX}${page + 1}`,
      label: 'ถัดไป',
      style: ButtonStyle.Secondary,
      disabled: page >= totalPages - 1,
    })
  );

  return {
    content:
      `📦 **คลังของฉัน** • หน้า ${page + 1}/${totalPages} • ทั้งหมด ${total} รายการ\n` +
      'เลือกรายการด้านล่างเพื่อรับไฟล์อีกครั้ง (ไม่เสียพอยต์)',
    components: [new ActionRowBuilder().addComponents(menu), nav],
  };
}

async function pickPurchase(interaction) {
  const wait = checkCooldown(interaction.user.id, 'redeliver', shop.cooldownMs.redeliver);
  if (wait > 0) {
    await replyError(interaction, `รออีก ${wait} วินาทีก่อนรับไฟล์อีกครั้งนะคะ`);
    return;
  }

  await interaction.deferReply({ flags: MessageFlags.Ephemeral });
  const orderCode = interaction.values[0];

  try {
    const result = await redeliverPurchase(interaction.client, {
      userId: interaction.user.id,
      orderCode,
    });

    if (result.ok) {
      await interaction.editReply(`✅ ส่งไฟล์ ${result.productName} (รหัส ${orderCode}) ทาง DM แล้วค่ะ`);
    } else {
      await interaction.editReply(
        `⚠️ ส่ง DM ไม่สำเร็จ: ${result.error}\nเปิด DM ให้บอทแล้วกดรับใหม่อีกครั้งได้เลยค่ะ`
      );
    }
  } catch (err) {
    const message = err.name === 'ShopError' ? err.message : 'เกิดข้อผิดพลาด กรุณาลองใหม่ภายหลังค่ะ';
    if (err.name !== 'ShopError') logAction(`รับไฟล์ซ้ำ ${orderCode} ไม่สำเร็จ: ${err.stack || err.message}`, 'ERROR');
    await interaction.editReply(`❌ ${message}`);
  }
}

function commands() {
  return [
    new SlashCommandBuilder()
      .setName(shop.commandNames.inventory)
      .setDescription('ดูรายการที่เคยซื้อ และรับไฟล์ซ้ำได้ (ไม่เสียพอยต์)'),
  ];
}

async function handleInteraction(interaction) {
  if (interaction.isChatInputCommand() && interaction.commandName === shop.commandNames.inventory) {
    await replyEphemeral(interaction, await inventoryPayload(interaction.user.id, 0));
    return true;
  }

  if (interaction.isButton()) {
    if (interaction.customId === 'shop:inventory') {
      await replyEphemeral(interaction, await inventoryPayload(interaction.user.id, 0));
      return true;
    }
    if (interaction.customId.startsWith(PAGE_PREFIX)) {
      const page = Number(interaction.customId.slice(PAGE_PREFIX.length));
      await interaction.update(await inventoryPayload(interaction.user.id, page));
      return true;
    }
    return false;
  }

  if (interaction.isStringSelectMenu() && interaction.customId === PICK_ID) {
    await pickPurchase(interaction);
    return true;
  }

  return false;
}

module.exports = { commands, handleInteraction };
