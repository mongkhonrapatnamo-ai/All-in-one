// handlers/points.js
// เช็คเงิน และเติมพอยต์จากซองทรูมันนี่ (แอดมินยืนยันก่อนเติม)
const {
  ActionRowBuilder,
  ButtonStyle,
  EmbedBuilder,
  ModalBuilder,
  TextInputBuilder,
  TextInputStyle,
} = require('discord.js');
const { env } = require('../config/env');
const shop = require('../config/shop');
const { TopupRequest, UsedReference } = require('../models');
const { getBalance, addPoints } = require('../services/points');
const { parseVoucherReference, parseAmount } = require('../services/references');
const { checkCooldown } = require('../utils/cooldown');
const { button } = require('../utils/components');
const { formatPoints, maskReference } = require('../utils/format');
const { isAdminMember } = require('../utils/permissions');
const { replyEphemeral, replyError } = require('../utils/reply');
const { notifyUser } = require('../utils/notify');
const { logAction } = require('../utils/logger');

const APPROVE_PREFIX = 'topup:approve:';
const REJECT_PREFIX = 'topup:reject:';
const AMOUNT_PREFIX = 'topup:amount:';

function topupEmbed(request, { status, color, extra } = {}) {
  const embed = new EmbedBuilder()
    .setTitle('💰 คำขอเติมพอยต์ (ซองทรูมันนี่)')
    .setDescription(`ลูกค้า: <@${request.userId}>\nลิงก์ซองที่ส่งมา: ${request.rawInput}`)
    .addFields({ name: 'สถานะ', value: status || 'รอแอดมินตรวจสอบ', inline: true })
    .setColor(color || 0xfee75c)
    .setTimestamp();
  if (extra) embed.addFields({ name: 'รายละเอียด', value: extra, inline: false });
  return embed;
}

function topupButtons(requestId) {
  return [
    new ActionRowBuilder().addComponents(
      button({ id: `${APPROVE_PREFIX}${requestId}`, label: 'ยืนยันและกรอกจำนวน', style: ButtonStyle.Success }),
      button({ id: `${REJECT_PREFIX}${requestId}`, label: 'ปฏิเสธ', style: ButtonStyle.Danger })
    ),
  ];
}

async function refreshAdminMessage(client, request, embed) {
  try {
    const channel = await client.channels.fetch(request.channelId);
    const message = await channel.messages.fetch(request.messageId);
    await message.edit({ embeds: [embed], components: [] });
  } catch (err) {
    logAction(`อัปเดตข้อความคำขอเติมพอยต์ไม่สำเร็จ: ${err.message}`, 'ERROR');
  }
}

async function openTopupModal(interaction) {
  const input = new TextInputBuilder()
    .setCustomId('voucher')
    .setLabel('วางลิงก์ซองทรูมันนี่')
    .setStyle(TextInputStyle.Short)
    .setRequired(true)
    .setMaxLength(300)
    .setPlaceholder('https://gift.truemoney.com/...');

  const modal = new ModalBuilder()
    .setCustomId('topup:submit')
    .setTitle('เติมพอยต์ด้วยซองทรูมันนี่')
    .addComponents(new ActionRowBuilder().addComponents(input));

  await interaction.showModal(modal);
}

async function submitTopup(interaction) {
  const raw = interaction.fields.getTextInputValue('voucher');

  let parsed;
  try {
    parsed = parseVoucherReference(raw);
  } catch (err) {
    await replyError(interaction, err.message);
    return;
  }

  const alreadyUsed = await UsedReference.exists({ reference: parsed.reference });
  const alreadyPending = await TopupRequest.exists({ reference: parsed.reference, status: 'pending' });
  if (alreadyUsed || alreadyPending) {
    await replyError(interaction, 'ซองนี้เคยถูกส่งหรือใช้เติมพอยต์ไปแล้วค่ะ');
    return;
  }

  const request = await TopupRequest.create({
    userId: interaction.user.id,
    reference: parsed.reference,
    rawInput: raw.trim(),
    status: 'pending',
    channelId: env.ADMIN_CHANNEL_ID,
  });

  try {
    const channel = await interaction.client.channels.fetch(env.ADMIN_CHANNEL_ID);
    const adminMentions = env.ADMIN_ROLE_IDS.map((id) => `<@&${id}>`).join(' ');
    const message = await channel.send({
      content: adminMentions || undefined,
      embeds: [topupEmbed(request.toObject())],
      components: topupButtons(request._id.toString()),
    });
    await TopupRequest.updateOne({ _id: request._id }, { messageId: message.id });
  } catch (err) {
    await TopupRequest.deleteOne({ _id: request._id });
    logAction(`ส่งคำขอเติมพอยต์เข้าห้องแอดมินไม่สำเร็จ: ${err.message}`, 'ERROR');
    await replyError(interaction, 'ส่งคำขอไปยังแอดมินไม่สำเร็จ กรุณาลองใหม่อีกครั้ง');
    return;
  }

  logAction(`รับคำขอเติมพอยต์จาก ${interaction.user.id} อ้างอิง ${maskReference(parsed.reference)}`);
  await replyEphemeral(interaction, '✅ รับคำขอเติมพอยต์แล้วค่ะ แอดมินจะตรวจสอบและเติมให้เร็วที่สุด');
}

async function openApproveModal(interaction, requestId) {
  const request = await TopupRequest.findOne({ _id: requestId, status: 'pending' }).lean();
  if (!request) {
    await replyError(interaction, 'คำขอนี้ถูกจัดการไปแล้ว');
    return;
  }

  const input = new TextInputBuilder()
    .setCustomId('amount')
    .setLabel('จำนวนพอยต์ที่เติม (ทศนิยมจะปัดลง)')
    .setStyle(TextInputStyle.Short)
    .setRequired(true)
    .setMaxLength(12);

  const modal = new ModalBuilder()
    .setCustomId(`${AMOUNT_PREFIX}${requestId}`)
    .setTitle('ยืนยันจำนวนพอยต์')
    .addComponents(new ActionRowBuilder().addComponents(input));

  await interaction.showModal(modal);
}

async function approveTopup(interaction, requestId) {
  if (!isAdminMember(interaction.member)) {
    await replyError(interaction, 'เฉพาะแอดมินเท่านั้นค่ะ');
    return;
  }

  const request = await TopupRequest.findOne({ _id: requestId, status: 'pending' }).lean();
  if (!request) {
    await replyError(interaction, 'คำขอนี้ถูกจัดการไปแล้ว');
    return;
  }

  let amount;
  try {
    amount = parseAmount(interaction.fields.getTextInputValue('amount'), shop.maxTopupPoints);
  } catch (err) {
    await replyError(interaction, err.message);
    return;
  }

  let result;
  try {
    result = await addPoints(request.userId, amount, {
      type: 'topup_voucher',
      reference: request.reference,
      actorId: interaction.user.id,
      note: 'เติมด้วยซองทรูมันนี่ (แอดมินยืนยัน)',
    });
  } catch (err) {
    if (err.code === 'DUPLICATE_REFERENCE') {
      await TopupRequest.updateOne({ _id: request._id }, { status: 'rejected', adminId: interaction.user.id });
      await refreshAdminMessage(
        interaction.client,
        request,
        topupEmbed(request, { status: 'ปฏิเสธ (ซ้ำ)', color: 0xed4245, extra: 'ซองนี้เคยใช้เติมไปแล้ว' })
      );
      await replyError(interaction, 'ซองนี้เคยใช้เติมพอยต์ไปแล้ว คำขอถูกปฏิเสธอัตโนมัติ');
      return;
    }
    logAction(`เติมพอยต์ไม่สำเร็จ: ${err.stack || err.message}`, 'ERROR');
    await replyError(interaction, 'เติมพอยต์ไม่สำเร็จ กรุณาลองใหม่อีกครั้ง');
    return;
  }

  await TopupRequest.updateOne(
    { _id: request._id },
    { status: 'approved', amount, adminId: interaction.user.id }
  );

  await refreshAdminMessage(
    interaction.client,
    { ...request, channelId: request.channelId, messageId: request.messageId },
    topupEmbed(request, {
      status: 'เติมแล้ว',
      color: 0x57f287,
      extra: `${formatPoints(amount)} โดย <@${interaction.user.id}>`,
    })
  );

  await notifyUser(
    interaction.client,
    request.userId,
    `💰 เติมพอยต์ให้แล้วค่ะ ${formatPoints(amount)} ยอดคงเหลือ ${formatPoints(result.balance)}`
  );

  logAction(`แอดมิน ${interaction.user.id} เติม ${amount} พอยต์ให้ ${request.userId} (${maskReference(request.reference)})`);
  await replyEphemeral(interaction, `✅ เติม ${formatPoints(amount)} ให้ลูกค้าแล้ว`);
}

async function rejectTopup(interaction, requestId) {
  if (!isAdminMember(interaction.member)) {
    await replyError(interaction, 'เฉพาะแอดมินเท่านั้นค่ะ');
    return;
  }

  const request = await TopupRequest.findOneAndUpdate(
    { _id: requestId, status: 'pending' },
    { status: 'rejected', adminId: interaction.user.id },
    { new: true }
  ).lean();

  if (!request) {
    await replyError(interaction, 'คำขอนี้ถูกจัดการไปแล้ว');
    return;
  }

  await refreshAdminMessage(
    interaction.client,
    request,
    topupEmbed(request, { status: 'ปฏิเสธ', color: 0xed4245, extra: `โดย <@${interaction.user.id}>` })
  );
  await notifyUser(interaction.client, request.userId, '❌ คำขอเติมพอยต์ของคุณไม่ผ่านการตรวจสอบค่ะ หากมีข้อสงสัยกรุณาเปิดตั๋วแจ้งแอดมิน');
  await replyEphemeral(interaction, '✅ ปฏิเสธคำขอแล้ว');
}

async function handleInteraction(interaction) {
  if (interaction.isButton()) {
    const id = interaction.customId;

    if (id === 'shop:balance') {
      const balance = await getBalance(interaction.user.id);
      await replyEphemeral(interaction, `🏦 ยอดคงเหลือของคุณ: ${formatPoints(balance)}`);
      return true;
    }

    if (id === 'shop:topup') {
      const wait = checkCooldown(interaction.user.id, 'topup', shop.cooldownMs.topup);
      if (wait > 0) {
        await replyError(interaction, `กรุณารออีก ${wait} วินาทีก่อนส่งคำขอใหม่`);
        return true;
      }
      await openTopupModal(interaction);
      return true;
    }

    if (id.startsWith(APPROVE_PREFIX)) {
      if (!isAdminMember(interaction.member)) {
        await replyError(interaction, 'เฉพาะแอดมินเท่านั้นค่ะ');
        return true;
      }
      await openApproveModal(interaction, id.slice(APPROVE_PREFIX.length));
      return true;
    }

    if (id.startsWith(REJECT_PREFIX)) {
      await rejectTopup(interaction, id.slice(REJECT_PREFIX.length));
      return true;
    }
    return false;
  }

  if (interaction.isModalSubmit()) {
    if (interaction.customId === 'topup:submit') {
      await submitTopup(interaction);
      return true;
    }
    if (interaction.customId.startsWith(AMOUNT_PREFIX)) {
      await approveTopup(interaction, interaction.customId.slice(AMOUNT_PREFIX.length));
      return true;
    }
  }

  return false;
}

module.exports = { handleInteraction, topupButtons };
