// Commission tickets: private thread per order, admin sets the price, customer pays with points
const {
  ActionRowBuilder, ButtonBuilder, ButtonStyle, ModalBuilder, TextInputBuilder, TextInputStyle, ChannelType
} = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');
const P = require('../perms.js');

const MAX_OPEN = 3;

function panelEmbed() {
  return T.embed().setTitle('สั่งทำงาน')
    .setDescription(
      'อยากได้แอดออน โมเดล หรือสกินแบบของตัวเอง กดปุ่มด้านล่างได้เลยค่ะ\n\n' +
      '**1.** กรอกรายละเอียดงานสั้น ๆ\n' +
      '**2.** บอทเปิดห้องคุยส่วนตัวกับทีมงาน (เห็นแค่คุณกับแอดมิน)\n' +
      '**3.** แอดมินประเมินราคา แล้วกดจ่ายด้วยพอยต์ในห้องนั้นได้เลย\n\n' +
      `-# เปิดได้พร้อมกันสูงสุด ${MAX_OPEN} ตั๋วต่อคน`
    );
}
function panelRow() {
  return [new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId('tk:open').setLabel('เปิดตั๋วสั่งทำงาน').setStyle(ButtonStyle.Primary)
  )];
}

function openModal() {
  const input = (id, label, style, required, placeholder, max) => new ActionRowBuilder().addComponents(
    new TextInputBuilder().setCustomId(id).setLabel(label).setStyle(style).setRequired(required)
      .setPlaceholder(placeholder).setMaxLength(max));
  return new ModalBuilder().setCustomId('tk:modal').setTitle('สั่งทำงาน').addComponents(
    input('kind', 'ประเภทงาน', TextInputStyle.Short, true, 'แอดออนอาวุธ / โมเดล 3D / สกิน', 60),
    input('detail', 'รายละเอียด', TextInputStyle.Paragraph, true, 'อยากได้อะไร สไตล์ไหน ใช้กับมายคราฟเวอร์ชันอะไร', 1000),
    input('budget', 'งบประมาณ (ถ้ามี)', TextInputStyle.Short, false, '300 บาท', 40),
    input('deadline', 'อยากได้ภายในวันไหน (ถ้ามี)', TextInputStyle.Short, false, 'ภายในสิ้นเดือน', 60)
  );
}

function statusText(t) {
  if (t.closed) return 'ปิดตั๋วแล้ว';
  if (t.done && t.paid) return 'เสร็จแล้ว · ชำระแล้ว';
  if (t.done) return 'งานเสร็จแล้ว · รอชำระ';
  if (t.paid) return 'ชำระแล้ว · กำลังทำ';
  if (t.price > 0) return 'รอชำระ';
  return 'รอแอดมินประเมินราคา';
}

function ticketEmbed(t) {
  return T.embed(t.closed ? T.COLORS.soft : T.COLORS.pink)
    .setTitle(`ตั๋ว #${String(t.no).padStart(4, '0')} · ${t.kind}`)
    .setDescription(t.detail)
    .addFields(
      { name: 'ลูกค้า', value: `<@${t.userId}>`, inline: true },
      { name: 'ราคา', value: t.price > 0 ? T.pts(t.price) : 'รอประเมิน', inline: true },
      { name: 'สถานะ', value: statusText(t), inline: true },
      { name: 'งบ', value: t.budget || '-', inline: true },
      { name: 'กำหนดส่ง', value: t.deadline || '-', inline: true }
    );
}

function ticketRows(t) {
  if (t.closed) return [];
  return [
    new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId('tk:pay').setLabel(t.price > 0 && !t.paid ? `จ่ายด้วยพอยต์ · ${T.pts(t.price)}` : 'จ่ายด้วยพอยต์')
        .setStyle(ButtonStyle.Success).setDisabled(t.paid || !(t.price > 0)),
      new ButtonBuilder().setCustomId('wallet:me').setLabel('เช็คเงิน').setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('topup:open').setLabel('เติมเงิน').setStyle(ButtonStyle.Secondary)
    ),
    new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId('tk:price').setLabel('ตั้งราคา').setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('tk:paid').setLabel(t.paid ? 'ยกเลิกชำระแล้ว' : 'ชำระนอกระบบแล้ว').setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('tk:done').setLabel(t.done ? 'ยกเลิกงานเสร็จ' : 'งานเสร็จแล้ว').setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('tk:close').setLabel('ปิดตั๋ว').setStyle(ButtonStyle.Danger)
    )
  ];
}

async function refreshControl(thread, t) {
  if (!t.controlId) return;
  const msg = await thread.messages.fetch(t.controlId).catch(() => null);
  if (msg) await msg.edit({ embeds: [ticketEmbed(t)], components: ticketRows(t) }).catch(() => {});
}

async function createFromModal(interaction) {
  const parent = interaction.channel;
  if (!parent || parent.type !== ChannelType.GuildText) {
    return interaction.reply({ content: 'เปิดตั๋วได้เฉพาะในห้องข้อความปกติค่ะ', flags: T.EPHEMERAL });
  }
  if (db.openTicketsOf(interaction.user.id).length >= MAX_OPEN) {
    return interaction.reply({ content: `คุณมีตั๋วเปิดอยู่ ${MAX_OPEN} ใบแล้ว ปิดใบเก่าก่อนน้า`, flags: T.EPHEMERAL });
  }
  await interaction.deferReply({ flags: T.EPHEMERAL });
  const f = interaction.fields;
  const fields = {
    kind: f.getTextInputValue('kind').trim(),
    detail: f.getTextInputValue('detail').trim(),
    budget: (f.getTextInputValue('budget') || '').trim() || null,
    deadline: (f.getTextInputValue('deadline') || '').trim() || null
  };
  let thread;
  try {
    const no = (db.raw().counters.ticket || 0) + 1;
    const base = (interaction.user.username || 'ลูกค้า').replace(/[^\p{L}\p{N}_.-]/gu, '').slice(0, 40);
    thread = await parent.threads.create({
      name: `ตั๋ว-${String(no).padStart(4, '0')}-${base}`,
      type: ChannelType.PrivateThread,
      invitable: false,
      autoArchiveDuration: 10080,
      reason: `ตั๋วสั่งทำงานของ ${interaction.user.tag}`
    });
    await thread.members.add(interaction.user.id);
  } catch (err) {
    console.error('[TICKET] create failed:', err);
    return interaction.editReply('เปิดตั๋วไม่สำเร็จ บอทต้องมีสิทธิ์ **สร้างเธรดส่วนตัว** และ **จัดการเธรด** ในห้องนี้ค่ะ');
  }
  const t = db.createTicket({ threadId: thread.id, userId: interaction.user.id, ...fields });
  const staffRoles = P.rolesWith('tickets').slice(0, 5);
  const msg = await thread.send({
    content: `<@${t.userId}> เปิดตั๋วแล้วค่ะ${staffRoles.length ? ` · ${staffRoles.map(id => `<@&${id}>`).join(' ')}` : ''} ส่งรูปตัวอย่างหรือคุยรายละเอียดเพิ่มในห้องนี้ได้เลยน้า`,
    embeds: [ticketEmbed(t)],
    components: ticketRows(t),
    allowedMentions: { users: [t.userId], roles: staffRoles }
  });
  await msg.pin().catch(() => {});
  db.updateTicket(thread.id, { controlId: msg.id });
  T.sendLog(interaction.client, `ตั๋วใหม่ #${String(t.no).padStart(4, '0')} จาก <@${t.userId}> · ${t.kind} · <#${thread.id}>`);
  return interaction.editReply(`เปิดตั๋วแล้วค่ะ ไปที่ <#${thread.id}> ได้เลย`);
}

async function handleButton(interaction, rawAction) {
  // "payok:300" carries the price the customer saw, so a price change in between is not charged
  const [action, arg] = String(rawAction).split(":");
  const t = db.getTicket(interaction.channelId);
  if (!t) return interaction.reply({ content: 'ไม่พบข้อมูลตั๋วนี้ค่ะ', flags: T.EPHEMERAL });
  const admin = P.can(interaction, 'tickets');
  const adminOnly = () => interaction.reply({ content: 'ปุ่มนี้สำหรับแอดมินค่ะ', flags: T.EPHEMERAL });

  if (action === 'price') {
    if (!admin) return adminOnly();
    return interaction.showModal(new ModalBuilder().setCustomId('tk:pricemodal').setTitle('ตั้งราคางาน').addComponents(
      new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('price').setLabel('ราคา (พอยต์)')
        .setStyle(TextInputStyle.Short).setRequired(true).setValue(t.price ? String(t.price) : '').setMaxLength(9))));
  }

  if (action === 'pay') {
    if (interaction.user.id !== t.userId) return interaction.reply({ content: 'ปุ่มนี้สำหรับเจ้าของตั๋วค่ะ', flags: T.EPHEMERAL });
    if (t.paid) return interaction.reply({ content: 'ตั๋วนี้ชำระแล้วค่ะ', flags: T.EPHEMERAL });
    if (!(t.price > 0)) return interaction.reply({ content: 'รอแอดมินตั้งราคาก่อนน้า', flags: T.EPHEMERAL });
    const w = db.getWallet(t.userId);
    if (w.points < t.price) {
      return interaction.reply({ content: `พอยต์ไม่พอค่ะ ต้องใช้ ${T.pts(t.price)} มีอยู่ ${T.pts(w.points)} · เติมได้ที่ /เติมเงิน`, flags: T.EPHEMERAL });
    }
    return interaction.reply({
      content: `ยืนยันจ่าย **${T.pts(t.price)}** สำหรับตั๋ว #${String(t.no).padStart(4, '0')} ไหมคะ\nพอยต์ ${T.pts(w.points)} → **${T.pts(w.points - t.price)}**`,
      components: [new ActionRowBuilder().addComponents(
        new ButtonBuilder().setCustomId(`tk:payok:${t.price}`).setLabel('ยืนยันจ่าย').setStyle(ButtonStyle.Success),
        new ButtonBuilder().setCustomId('buyno').setLabel('ยกเลิก').setStyle(ButtonStyle.Secondary))],
      flags: T.EPHEMERAL
    });
  }

  if (action === 'payok') {
    if (interaction.user.id !== t.userId || t.paid || !(t.price > 0)) {
      return interaction.update({ content: 'ตั๋วนี้ชำระแล้ว หรือราคาเปลี่ยนไปแล้วค่ะ', components: [] });
    }
    let entry, updated;
    try {
      ({ entry, ticket: updated } = db.payTicket(t.threadId, t.userId, Number(arg)));
    } catch (err) {
      if (err.message === 'INSUFFICIENT_FUNDS') return interaction.update({ content: `พอยต์ไม่พอแล้วค่ะ มีอยู่ ${T.pts(err.current)}`, components: [] });
      if (err.message === 'NOT_PAYABLE') return interaction.update({ content: 'ตั๋วนี้ชำระแล้ว หรือราคาเปลี่ยนไปแล้วค่ะ', components: [] });
      throw err;
    }
    await interaction.update({ content: `จ่ายแล้วค่ะ คงเหลือ ${T.pts(entry.balanceAfter)} · \`${entry.id}\``, components: [] });
    await refreshControl(interaction.channel, updated);
    await interaction.channel.send({ content: `<@${t.userId}> ชำระ **${T.pts(t.price)}** เรียบร้อย ทีมงานเริ่มทำงานได้เลยค่ะ`, allowedMentions: { parse: [] } });
    T.sendLog(interaction.client, T.embed(T.COLORS.ok).setTitle('จ่ายงานสั่งทำ')
      .setDescription(`<@${t.userId}> จ่าย **${T.pts(t.price)}** ตั๋ว #${String(t.no).padStart(4, '0')} <#${t.threadId}> · \`${entry.id}\``).setTimestamp());
    return;
  }

  if (action === 'paid' || action === 'done') {
    if (!admin) return adminOnly();
    const key = action;
    if (key === 'paid' && t.paid && t.paidWith) {
      return interaction.reply({ content: 'ลูกค้าจ่ายด้วยพอยต์แล้ว ถ้าจะคืนเงินใช้ `/เงิน เพิ่ม` แทนน้า', flags: T.EPHEMERAL });
    }
    const updated = db.updateTicket(t.threadId, { [key]: !t[key] });
    await interaction.update({ embeds: [ticketEmbed(updated)], components: ticketRows(updated) });
    if (key === 'done' && updated.done) {
      await interaction.channel.send({ content: `<@${t.userId}> งานเสร็จแล้วค่ะ${updated.paid ? '' : ` รบกวนชำระ ${T.pts(updated.price)} ด้วยปุ่มด้านบนน้า`}`, allowedMentions: { users: [t.userId] } });
    }
    return;
  }

  if (action === 'close') {
    if (!admin) return adminOnly();
    return interaction.reply({
      content: 'ปิดตั๋วนี้ไหมคะ ห้องจะถูกล็อกและเก็บเข้าคลัง (ยังเปิดอ่านย้อนหลังได้)',
      components: [new ActionRowBuilder().addComponents(
        new ButtonBuilder().setCustomId('tk:closeok').setLabel('ปิดตั๋ว').setStyle(ButtonStyle.Danger),
        new ButtonBuilder().setCustomId('buyno').setLabel('ยกเลิก').setStyle(ButtonStyle.Secondary))],
      flags: T.EPHEMERAL
    });
  }

  if (action === 'closeok') {
    if (!admin) return adminOnly();
    const updated = db.updateTicket(t.threadId, { closed: true, closedAt: new Date().toISOString(), closedBy: interaction.user.id });
    await interaction.update({ content: 'ปิดตั๋วแล้วค่ะ', components: [] });
    await refreshControl(interaction.channel, updated);
    await interaction.channel.send({ content: `ตั๋วถูกปิดโดย <@${interaction.user.id}> ขอบคุณที่ใช้บริการ ${T.BRAND} น้า`, allowedMentions: { parse: [] } });
    await interaction.channel.setLocked(true).catch(() => {});
    await interaction.channel.setArchived(true).catch(() => {});
    T.sendLog(interaction.client, `ปิดตั๋ว #${String(t.no).padStart(4, '0')} ของ <@${t.userId}> · ${statusText(updated)}`);
  }
}

async function priceModal(interaction) {
  const t = db.getTicket(interaction.channelId);
  if (!t || !P.can(interaction, 'tickets')) return interaction.reply({ content: 'ทำรายการนี้ไม่ได้ค่ะ', flags: T.EPHEMERAL });
  const price = parseInt(interaction.fields.getTextInputValue('price').replace(/[,\s]/g, ''), 10);
  if (!Number.isInteger(price) || price < 1) return interaction.reply({ content: 'ราคาต้องเป็นตัวเลขตั้งแต่ 1 ขึ้นไปค่ะ', flags: T.EPHEMERAL });
  if (t.paid) return interaction.reply({ content: 'ตั๋วนี้ชำระแล้ว เปลี่ยนราคาไม่ได้ค่ะ', flags: T.EPHEMERAL });
  const updated = db.updateTicket(t.threadId, { price });
  await refreshControl(interaction.channel, updated);
  return interaction.reply({
    content: `<@${t.userId}> แอดมินประเมินราคา **${T.pts(price)}** ค่ะ กดปุ่ม **จ่ายด้วยพอยต์** ที่ข้อความปักหมุดด้านบนได้เลยน้า`,
    allowedMentions: { users: [t.userId] }
  });
}

module.exports = { panelEmbed, panelRow, openModal, createFromModal, handleButton, priceModal };
