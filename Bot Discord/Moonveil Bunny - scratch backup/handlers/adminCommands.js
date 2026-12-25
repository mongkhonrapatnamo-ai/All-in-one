// handlers/adminCommands.js
// คำสั่งแอดมิน: /add-product (เพิ่มสินค้า) และ /add-points (เติมพอยต์ให้ลูกค้า)
const { MessageFlags, SlashCommandBuilder } = require('discord.js');
const shop = require('../config/shop');
const { Product } = require('../models');
const { createProduct } = require('../services/products');
const { storeFileInVault } = require('../services/delivery');
const { addPoints } = require('../services/points');
const { parseVoucherReference, normalizeSlipReference } = require('../services/references');
const { ShopError } = require('../utils/errors');
const { formatPoints, maskReference } = require('../utils/format');
const { isAdminMember } = require('../utils/permissions');
const { notifyUser } = require('../utils/notify');
const { replyError } = require('../utils/reply');
const { logAction } = require('../utils/logger');

const productCategoryChoices = shop.categories
  .filter((category) => category.kind === 'product')
  .map((category) => ({ name: category.label, value: category.key }));

function addProductCommand() {
  return new SlashCommandBuilder()
    .setName(shop.commandNames.addProduct)
    .setDescription('เพิ่มสินค้าใหม่ (แอดมินเท่านั้น)')
    .addStringOption((option) =>
      option.setName('name').setDescription('ชื่อสินค้า').setRequired(true).setMaxLength(100)
    )
    .addStringOption((option) =>
      option
        .setName('category')
        .setDescription('หมวดหมู่สินค้า')
        .setRequired(true)
        .addChoices(...productCategoryChoices)
    )
    .addIntegerOption((option) =>
      option
        .setName('price')
        .setDescription('ราคาเป็นพอยต์')
        .setRequired(true)
        .setMinValue(0)
        .setMaxValue(shop.maxTopupPoints)
    )
    .addStringOption((option) =>
      option.setName('product_rights').setDescription('สิทธิ์ของสินค้า').setMaxLength(500)
    )
    .addStringOption((option) =>
      option.setName('buyer_rights').setDescription('สิทธิ์ของผู้ซื้อ').setMaxLength(500)
    )
    .addAttachmentOption((option) =>
      option.setName('file').setDescription('ไฟล์สินค้า (ส่งทาง DM ให้ลูกค้า)')
    )
    .addStringOption((option) =>
      option.setName('link').setDescription('หรือใส่ลิงก์แทนไฟล์ (ขึ้นต้นด้วย https://)').setMaxLength(500)
    );
}

function addPointsCommand() {
  return new SlashCommandBuilder()
    .setName(shop.commandNames.addPoints)
    .setDescription('เติมพอยต์ให้ลูกค้า (แอดมินเท่านั้น)')
    .addUserOption((option) => option.setName('user').setDescription('ลูกค้า').setRequired(true))
    .addIntegerOption((option) =>
      option
        .setName('amount')
        .setDescription('จำนวนพอยต์ที่เติม')
        .setRequired(true)
        .setMinValue(1)
        .setMaxValue(shop.maxTopupPoints)
    )
    .addStringOption((option) =>
      option
        .setName('type')
        .setDescription('ช่องทางการเติม')
        .setRequired(true)
        .addChoices(
          { name: 'สลิปธนาคาร', value: 'slip' },
          { name: 'ซองทรูมันนี่', value: 'voucher' },
          { name: 'ปรับยอดด้วยมือ', value: 'adjust' }
        )
    )
    .addStringOption((option) =>
      option
        .setName('reference')
        .setDescription('เลขอ้างอิงสลิป หรือลิงก์/รหัสซอง (บังคับถ้าเป็น slip หรือ voucher)')
        .setMaxLength(300)
    );
}

async function handleAddProduct(interaction) {
  const name = interaction.options.getString('name', true).trim();
  const category = interaction.options.getString('category', true);
  const price = interaction.options.getInteger('price', true);
  const productRights = interaction.options.getString('product_rights') || '-';
  const buyerRights = interaction.options.getString('buyer_rights') || '-';
  const file = interaction.options.getAttachment('file');
  const linkInput = interaction.options.getString('link');
  const link = linkInput ? linkInput.trim() : null;

  if (!file && !link) {
    await replyError(interaction, 'ต้องแนบไฟล์ หรือใส่ลิงก์อย่างใดอย่างหนึ่งค่ะ');
    return;
  }
  if (file && link) {
    await replyError(interaction, 'ใส่ได้อย่างเดียวค่ะ ระหว่างไฟล์กับลิงก์');
    return;
  }
  if (link && !/^https:\/\/\S+$/.test(link)) {
    await replyError(interaction, 'ลิงก์ต้องขึ้นต้นด้วย https:// ค่ะ');
    return;
  }

  await interaction.deferReply({ flags: MessageFlags.Ephemeral });

  let product = null;
  try {
    // สร้างเป็นสถานะยังไม่ขาย ก่อนอัปโหลดไฟล์ เพื่อไม่ให้ซื้อได้ก่อนมีไฟล์
    product = await createProduct({
      name,
      category,
      price,
      productRights,
      buyerRights,
      delivery: file ? 'file' : 'link',
      link: file ? null : link,
      active: false,
      createdBy: interaction.user.id,
    });

    if (file) {
      const vault = await storeFileInVault(interaction.client, {
        url: file.url,
        name: file.name,
        size: file.size,
        productCode: product.code,
      });
      await Product.updateOne({ code: product.code }, { vault, active: true });
    } else {
      await Product.updateOne({ code: product.code }, { active: true });
    }

    logAction(`แอดมิน ${interaction.user.id} เพิ่มสินค้า ${product.code} ${name} ราคา ${price}`);
    await interaction.editReply(
      `✅ เพิ่มสินค้า ${name} แล้ว รหัส ${product.code} ราคา ${formatPoints(price)}`
    );
  } catch (err) {
    if (product) await Product.deleteOne({ code: product.code });
    if (err.name !== 'ShopError') logAction(`เพิ่มสินค้าไม่สำเร็จ: ${err.stack || err.message}`, 'ERROR');
    await interaction.editReply(
      `❌ ${err.name === 'ShopError' ? err.message : 'เพิ่มสินค้าไม่สำเร็จ ดู log ประกอบ'}`
    );
  }
}

async function handleAddPoints(interaction) {
  const target = interaction.options.getUser('user', true);
  const amount = interaction.options.getInteger('amount', true);
  const type = interaction.options.getString('type', true);
  const rawReference = interaction.options.getString('reference');

  await interaction.deferReply({ flags: MessageFlags.Ephemeral });

  try {
    let reference = null;
    let ledgerType = 'adjust';

    if (type === 'slip' || type === 'voucher') {
      if (!rawReference) {
        throw new ShopError('REFERENCE_REQUIRED', 'ต้องใส่เลขอ้างอิงด้วยค่ะ');
      }
      if (type === 'slip') {
        reference = normalizeSlipReference(rawReference);
        ledgerType = 'topup_slip';
      } else {
        reference = parseVoucherReference(rawReference).reference;
        ledgerType = 'topup_voucher';
      }
    }

    const result = await addPoints(target.id, amount, {
      type: ledgerType,
      reference,
      actorId: interaction.user.id,
      note: 'แอดมินเติมด้วยคำสั่ง',
    });

    logAction(
      `แอดมิน ${interaction.user.id} เติม ${amount} พอยต์ให้ ${target.id} ประเภท ${ledgerType}` +
        (reference ? ` (${maskReference(reference)})` : '')
    );

    await notifyUser(
      interaction.client,
      target.id,
      `💰 เติมพอยต์ให้แล้วค่ะ ${formatPoints(amount)} ยอดคงเหลือ ${formatPoints(result.balance)}`
    );
    await interaction.editReply(
      `✅ เติม ${formatPoints(amount)} ให้ <@${target.id}> แล้ว ยอดคงเหลือ ${formatPoints(result.balance)}`
    );
  } catch (err) {
    if (err.name !== 'ShopError') logAction(`เติมพอยต์ไม่สำเร็จ: ${err.stack || err.message}`, 'ERROR');
    await interaction.editReply(
      `❌ ${err.name === 'ShopError' ? err.message : 'เติมพอยต์ไม่สำเร็จ ดู log ประกอบ'}`
    );
  }
}

function commands() {
  return [addProductCommand(), addPointsCommand()];
}

async function handleInteraction(interaction) {
  if (!interaction.isChatInputCommand()) return false;

  const isProduct = interaction.commandName === shop.commandNames.addProduct;
  const isPoints = interaction.commandName === shop.commandNames.addPoints;
  if (!isProduct && !isPoints) return false;

  if (!isAdminMember(interaction.member)) {
    await replyError(interaction, 'คำสั่งนี้ใช้ได้เฉพาะแอดมินเท่านั้นค่ะ');
    return true;
  }

  if (isProduct) await handleAddProduct(interaction);
  else await handleAddPoints(interaction);
  return true;
}

module.exports = { commands, handleInteraction };
