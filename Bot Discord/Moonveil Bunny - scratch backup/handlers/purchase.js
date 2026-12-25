// handlers/purchase.js
// ปุ่มซื้อสินค้า: หักพอยต์ ส่ง DM และแจ้งผลให้ลูกค้า
const { MessageFlags } = require('discord.js');
const shop = require('../config/shop');
const { findActiveProduct } = require('../services/products');
const { purchaseProduct } = require('../services/purchases');
const { checkCooldown } = require('../utils/cooldown');
const { formatPoints } = require('../utils/format');
const { replyError } = require('../utils/reply');
const { logAction } = require('../utils/logger');

const PREFIX = 'purchase:buy:';

async function handleInteraction(interaction) {
  if (!interaction.isButton() || !interaction.customId.startsWith(PREFIX)) return false;

  const wait = checkCooldown(interaction.user.id, 'buy', shop.cooldownMs.buy);
  if (wait > 0) {
    await replyError(interaction, `กดช้าๆ หน่อยนะคะ รออีก ${wait} วินาที`);
    return true;
  }

  await interaction.deferReply({ flags: MessageFlags.Ephemeral });

  const code = interaction.customId.slice(PREFIX.length);
  const product = await findActiveProduct(code);
  if (!product) {
    await interaction.editReply('❌ สินค้านี้ไม่พร้อมขายแล้วค่ะ');
    return true;
  }

  let result;
  try {
    result = await purchaseProduct(interaction.client, {
      userId: interaction.user.id,
      product,
      interactionId: interaction.id,
    });
  } catch (err) {
    logAction(`ซื้อสินค้า ${code} ผิดพลาด: ${err.stack || err.message}`, 'ERROR');
    await interaction.editReply(
      '❌ เกิดข้อผิดพลาดระหว่างการซื้อ กรุณาเช็ค [เช็คเงิน] และ /คลังของฉัน ก่อน ถ้ายอดไม่ตรงให้เปิดตั๋วแจ้งแอดมินค่ะ'
    );
    return true;
  }

  if (result.duplicate) {
    await interaction.editReply(`⏳ คำสั่งซื้อนี้กำลังดำเนินการหรือเสร็จแล้วค่ะ ดูได้ที่ /${shop.commandNames.inventory}`);
    return true;
  }

  if (result.insufficient) {
    const shortage = result.price - result.balance;
    await interaction.editReply(
      `❌ พอยต์ไม่พอค่ะ ราคา ${formatPoints(result.price)} ยอดคงเหลือ ${formatPoints(result.balance)} ขาดอีก ${formatPoints(shortage)}\nกด [เติมเงิน] ที่หน้าร้านได้เลยนะคะ`
    );
    return true;
  }

  if (result.delivered) {
    await interaction.editReply(
      `✅ ซื้อ ${result.productName} สำเร็จ (รหัส ${result.orderCode}) ส่งไฟล์ทาง DM แล้วค่ะ\nยอดคงเหลือ ${formatPoints(result.balance)}`
    );
  } else {
    await interaction.editReply(
      `⚠️ ซื้อ ${result.productName} สำเร็จ (รหัส ${result.orderCode}) แต่ส่งทาง DM ไม่ได้: ${result.error}\nเปิด DM ให้บอทได้แล้วกดรับไฟล์ใหม่ที่ /${shop.commandNames.inventory} ได้เลยค่ะ ยอดคงเหลือ ${formatPoints(result.balance)}`
    );
  }
  return true;
}

module.exports = { handleInteraction };
