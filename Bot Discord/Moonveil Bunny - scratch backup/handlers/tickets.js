// handlers/tickets.js
// ระบบตั๋ว: เปิดห้องส่วนตัวให้ลูกค้าคุยกับแอดมิน และลบห้องหลังปิดตั๋ว
const {
  ActionRowBuilder,
  ButtonStyle,
  ChannelType,
  MessageFlags,
  PermissionFlagsBits,
} = require('discord.js');
const { env } = require('../config/env');
const shop = require('../config/shop');
const { Ticket } = require('../models');
const { button } = require('../utils/components');
const { checkCooldown } = require('../utils/cooldown');
const { isAdminMember } = require('../utils/permissions');
const { replyEphemeral, replyError } = require('../utils/reply');
const { logAction } = require('../utils/logger');

const OPEN_ID = 'shop:ticket';
const CLOSE_ID = 'ticket:close';

function channelNameFor(user) {
  const base = user.username.toLowerCase().replace(/[^a-z0-9]/g, '').slice(0, 20) || 'user';
  return `ticket-${base}-${user.id.slice(-4)}`;
}

// ห้องตั๋วเป็นส่วนตัว: คนทั่วไปมองไม่เห็น เห็นเฉพาะลูกค้าและทีมแอดมิน
function ticketPermissions(guild, userId) {
  const staffAllow = [
    PermissionFlagsBits.ViewChannel,
    PermissionFlagsBits.SendMessages,
    PermissionFlagsBits.ReadMessageHistory,
    PermissionFlagsBits.AttachFiles,
  ];
  return [
    { id: guild.roles.everyone.id, deny: [PermissionFlagsBits.ViewChannel] },
    { id: userId, allow: staffAllow },
    { id: guild.client.user.id, allow: staffAllow },
    ...env.ADMIN_ROLE_IDS.map((roleId) => ({ id: roleId, allow: staffAllow })),
  ];
}

async function findOpenTicket(guild, userId) {
  const ticket = await Ticket.findOne({ userId, status: 'open' }).lean();
  if (!ticket) return null;

  const channel = await guild.channels.fetch(ticket.channelId).catch(() => null);
  if (channel) return ticket;

  // ห้องถูกลบไปแล้ว (เช่น แอดมินลบเอง) ปิดรายการเก่าเพื่อให้เปิดตั๋วใหม่ได้
  await Ticket.updateOne({ _id: ticket._id }, { status: 'closed' });
  return null;
}

async function openTicket(interaction) {
  const { guild, user } = interaction;
  if (!guild) {
    await replyError(interaction, 'ใช้ได้เฉพาะในเซิร์ฟเวอร์ค่ะ');
    return;
  }

  const wait = checkCooldown(user.id, 'ticket', shop.cooldownMs.ticket);
  if (wait > 0) {
    await replyError(interaction, `รออีก ${wait} วินาทีก่อนเปิดตั๋วใหม่นะคะ`);
    return;
  }

  const existing = await findOpenTicket(guild, user.id);
  if (existing) {
    await replyEphemeral(interaction, `คุณมีตั๋วที่เปิดอยู่แล้วค่ะ: <#${existing.channelId}>`);
    return;
  }

  await interaction.deferReply({ flags: MessageFlags.Ephemeral });

  let channel;
  try {
    channel = await guild.channels.create({
      name: channelNameFor(user),
      type: ChannelType.GuildText,
      parent: env.TICKET_CATEGORY_ID,
      permissionOverwrites: ticketPermissions(guild, user.id),
      reason: 'เปิดตั๋วจากหน้าร้าน',
    });
  } catch (err) {
    logAction(`สร้างห้องตั๋วไม่สำเร็จ: ${err.message}`, 'ERROR');
    await interaction.editReply('❌ เปิดตั๋วไม่สำเร็จ กรุณาแจ้งแอดมินค่ะ');
    return;
  }

  await Ticket.create({ channelId: channel.id, userId: user.id, status: 'open' });
  await channel.send({
    content:
      `<@${user.id}> ยินดีต้อนรับค่ะ แจ้งรายละเอียดได้เลย แอดมินจะตอบกลับโดยเร็วนะคะ\n` +
      'ถ้าใช้ธนาคาร ส่งสลิปและเลขอ้างอิงในห้องนี้ได้เลยค่ะ',
    components: [
      new ActionRowBuilder().addComponents(
        button({ id: CLOSE_ID, label: 'ปิดตั๋ว', style: ButtonStyle.Danger, emoji: 'ticket' })
      ),
    ],
  });

  logAction(`เปิดตั๋ว ${channel.id} ให้ผู้ใช้ ${user.id}`);
  await interaction.editReply(`✅ เปิดตั๋วแล้วค่ะ: <#${channel.id}>`);
}

async function closeTicket(interaction) {
  const ticket = await Ticket.findOne({ channelId: interaction.channelId, status: 'open' }).lean();
  if (!ticket) {
    await replyError(interaction, 'ห้องนี้ไม่ใช่ตั๋วที่เปิดอยู่ค่ะ');
    return;
  }

  const isOwner = ticket.userId === interaction.user.id;
  if (!isOwner && !isAdminMember(interaction.member)) {
    await replyError(interaction, 'เฉพาะเจ้าของตั๋วหรือแอดมินเท่านั้นที่ปิดตั๋วได้ค่ะ');
    return;
  }

  // อัปเดตแบบมีเงื่อนไข กันกดปิดซ้ำพร้อมกัน
  const result = await Ticket.updateOne({ _id: ticket._id, status: 'open' }, { status: 'closed' });
  if (result.modifiedCount === 0) {
    await replyError(interaction, 'ตั๋วนี้ถูกปิดไปแล้วค่ะ');
    return;
  }

  const seconds = Math.round(shop.ticketCloseDelayMs / 1000);
  await replyEphemeral(interaction, `🔒 ปิดตั๋วแล้ว ห้องนี้จะถูกลบในอีก ${seconds} วินาทีค่ะ`);
  logAction(`ปิดตั๋ว ${ticket.channelId} โดย ${interaction.user.id}`);

  const channel = interaction.channel;
  setTimeout(() => {
    channel
      .delete('ปิดตั๋วแล้ว')
      .catch((err) => logAction(`ลบห้องตั๋วไม่สำเร็จ: ${err.message}`, 'ERROR'));
  }, shop.ticketCloseDelayMs);
}

async function handleInteraction(interaction) {
  if (!interaction.isButton()) return false;

  if (interaction.customId === OPEN_ID) {
    await openTicket(interaction);
    return true;
  }
  if (interaction.customId === CLOSE_ID) {
    await closeTicket(interaction);
    return true;
  }
  return false;
}

module.exports = { handleInteraction };
