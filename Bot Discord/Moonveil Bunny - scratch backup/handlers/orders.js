// handlers/orders.js
// คิวทำแอดออนในห้องสตาฟ: รับงาน / เสร็จแล้ว / ยกเลิกพร้อมคืนพอยต์
const { ActionRowBuilder, ButtonStyle, EmbedBuilder } = require('discord.js');
const { env } = require('../config/env');
const { AddonOrder } = require('../models');
const { addPoints, getBalance } = require('../services/points');
const { button } = require('../utils/components');
const { formatPoints } = require('../utils/format');
const { isAdminMember } = require('../utils/permissions');
const { notifyUser } = require('../utils/notify');
const { replyError } = require('../utils/reply');
const { logAction } = require('../utils/logger');

const ACCEPT_PREFIX = 'order:accept:';
const DONE_PREFIX = 'order:done:';
const CANCEL_PREFIX = 'order:cancel:';

const STATUS_TEXT = {
  waiting: 'รอรับงาน',
  in_progress: 'กำลังทำ',
  done: 'เสร็จแล้ว',
  cancelled: 'ยกเลิก (คืนพอยต์แล้ว)',
};

function queueEmbed(order) {
  return new EmbedBuilder()
    .setTitle(`📝 คิวแอดออน ${order.orderCode}`)
    .setColor(0xf7a8d8)
    .addFields(
      { name: 'ลูกค้า', value: `<@${order.userId}>`, inline: true },
      { name: 'ยอด', value: formatPoints(order.total), inline: true },
      { name: 'สถานะ', value: STATUS_TEXT[order.status] || order.status, inline: true },
      { name: 'รายละเอียด', value: order.summary.slice(0, 1000) }
    )
    .setTimestamp();
}

function queueButtons(order) {
  const code = order.orderCode;
  if (order.status === 'waiting') {
    return [
      new ActionRowBuilder().addComponents(
        button({ id: `${ACCEPT_PREFIX}${code}`, label: 'รับงาน', style: ButtonStyle.Primary }),
        button({ id: `${CANCEL_PREFIX}${code}`, label: 'ยกเลิกและคืนพอยต์', style: ButtonStyle.Danger })
      ),
    ];
  }
  if (order.status === 'in_progress') {
    return [
      new ActionRowBuilder().addComponents(
        button({ id: `${DONE_PREFIX}${code}`, label: 'เสร็จแล้ว', style: ButtonStyle.Success }),
        button({ id: `${CANCEL_PREFIX}${code}`, label: 'ยกเลิกและคืนพอยต์', style: ButtonStyle.Danger })
      ),
    ];
  }
  return [];
}

/** ส่งคำสั่งเข้าห้องคิว และผูกรหัสข้อความไว้กับคำสั่ง */
async function postOrderToQueue(client, order) {
  const channel = await client.channels.fetch(env.ORDER_CHANNEL_ID);
  const mentions = env.ADMIN_ROLE_IDS.map((id) => `<@&${id}>`).join(' ');
  const message = await channel.send({
    content: mentions || undefined,
    embeds: [queueEmbed(order)],
    components: queueButtons(order),
  });

  await AddonOrder.updateOne(
    { orderCode: order.orderCode },
    { channelId: channel.id, messageId: message.id }
  );
  return { channelId: channel.id, messageId: message.id };
}

/**
 * ยกเลิกคำสั่งและคืนพอยต์ (ทำได้เมื่อยังไม่เสร็จ)
 * เปลี่ยนสถานะด้วยเงื่อนไขก่อน จึงคืนพอยต์ได้เพียงครั้งเดียวแม้กดพร้อมกัน
 */
async function refundOrder(client, order, { actorId = null, note = null } = {}) {
  const before = await AddonOrder.findOneAndUpdate(
    { orderCode: order.orderCode, status: { $in: ['waiting', 'in_progress'] } },
    { status: 'cancelled' },
    { new: false }
  ).lean();

  if (!before) {
    return { cancelled: false, balance: await getBalance(order.userId) };
  }

  try {
    const result = await addPoints(order.userId, order.total, {
      type: 'refund',
      reference: `refund:${order.orderCode}`,
      actorId,
      note,
    });
    return { cancelled: true, balance: result.balance };
  } catch (err) {
    if (err.code === 'DUPLICATE_REFERENCE') {
      // เคยคืนไปแล้ว ไม่คืนซ้ำ
      return { cancelled: true, balance: await getBalance(order.userId) };
    }
    await AddonOrder.updateOne({ _id: before._id }, { status: before.status });
    throw err;
  }
}

async function acceptOrder(interaction, orderCode) {
  const order = await AddonOrder.findOneAndUpdate(
    { orderCode, status: 'waiting' },
    { status: 'in_progress' },
    { new: true }
  ).lean();

  if (!order) {
    await replyError(interaction, 'คำสั่งนี้ไม่อยู่ในสถานะรอรับงานค่ะ');
    return;
  }

  logAction(`สตาฟ ${interaction.user.id} รับงาน ${orderCode}`);
  await interaction.update({ embeds: [queueEmbed(order)], components: queueButtons(order) });
}

async function doneOrder(interaction, orderCode) {
  const order = await AddonOrder.findOneAndUpdate(
    { orderCode, status: { $in: ['waiting', 'in_progress'] } },
    { status: 'done' },
    { new: true }
  ).lean();

  if (!order) {
    await replyError(interaction, 'คำสั่งนี้ปิดงานไปแล้วหรือถูกยกเลิกค่ะ');
    return;
  }

  logAction(`สตาฟ ${interaction.user.id} ปิดงาน ${orderCode}`);
  await interaction.update({ embeds: [queueEmbed(order)], components: [] });
  await notifyUser(
    interaction.client,
    order.userId,
    `✅ งานแอดออนรหัส ${order.orderCode} เสร็จแล้วค่ะ ขอบคุณที่ใช้บริการนะคะ`
  );
}

async function cancelOrder(interaction, orderCode) {
  const order = await AddonOrder.findOne({ orderCode }).lean();
  if (!order) {
    await replyError(interaction, 'ไม่พบคำสั่งนี้ค่ะ');
    return;
  }

  let refund;
  try {
    refund = await refundOrder(interaction.client, order, {
      actorId: interaction.user.id,
      note: 'ยกเลิกคำสั่งแอดออน',
    });
  } catch (err) {
    logAction(`คืนพอยต์ ${orderCode} ไม่สำเร็จ: ${err.stack || err.message}`, 'ERROR');
    await replyError(interaction, 'คืนพอยต์ไม่สำเร็จ กรุณาลองใหม่อีกครั้ง');
    return;
  }

  if (!refund.cancelled) {
    await replyError(interaction, 'คำสั่งนี้ปิดงานไปแล้วหรือถูกยกเลิกไปแล้วค่ะ');
    return;
  }

  const cancelled = await AddonOrder.findOne({ orderCode }).lean();
  logAction(`สตาฟ ${interaction.user.id} ยกเลิก ${orderCode} และคืน ${order.total} พอยต์`);
  await interaction.update({ embeds: [queueEmbed(cancelled)], components: [] });
  await notifyUser(
    interaction.client,
    order.userId,
    `❌ ยกเลิกคำสั่งแอดออนรหัส ${orderCode} แล้วค่ะ คืนพอยต์ ${formatPoints(order.total)} ` +
      `ยอดคงเหลือ ${formatPoints(refund.balance)}`
  );
}

async function handleInteraction(interaction) {
  if (!interaction.isButton() || !interaction.customId.startsWith('order:')) return false;

  if (!isAdminMember(interaction.member)) {
    await replyError(interaction, 'เฉพาะแอดมินหรือสตาฟเท่านั้นค่ะ');
    return true;
  }

  const id = interaction.customId;
  if (id.startsWith(ACCEPT_PREFIX)) {
    await acceptOrder(interaction, id.slice(ACCEPT_PREFIX.length));
    return true;
  }
  if (id.startsWith(DONE_PREFIX)) {
    await doneOrder(interaction, id.slice(DONE_PREFIX.length));
    return true;
  }
  if (id.startsWith(CANCEL_PREFIX)) {
    await cancelOrder(interaction, id.slice(CANCEL_PREFIX.length));
    return true;
  }
  return false;
}

module.exports = { handleInteraction, postOrderToQueue, refundOrder };
