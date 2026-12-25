// Commission tickets: private thread per order, admin sets the price, customer pays with points
const {
  ActionRowBuilder, ButtonBuilder, ButtonStyle, ModalBuilder, TextInputBuilder, TextInputStyle, ChannelType
} = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');
const P = require('../perms.js');
const I = require('../i18n.js');

const MAX_OPEN = 3;
const no4 = n => String(n).padStart(4, '0');
// Messages inside the ticket room follow the language the customer opened it in
const tkLang = t => (t && t.lang) || I.shopLang();
const st = (k, v) => I.t(k, v, I.shopLang());

function panelEmbed(lang = 'th') {
  return T.embed().setTitle(I.t('tk.title', null, lang))
    .setDescription(I.t('tk.panelBody', { max: MAX_OPEN }, lang));
}
function panelRow(lang = 'th') {
  return [new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId('tk:open').setLabel(I.t('tk.btnOpen', null, lang)).setStyle(ButtonStyle.Primary)
  )];
}

function openModal(lang = 'th') {
  const tt = (k) => I.t(k, null, lang);
  const input = (id, label, style, required, placeholder, max) => new ActionRowBuilder().addComponents(
    new TextInputBuilder().setCustomId(id).setLabel(label).setStyle(style).setRequired(required)
      .setPlaceholder(placeholder).setMaxLength(max));
  return new ModalBuilder().setCustomId('tk:modal').setTitle(tt('tk.title')).addComponents(
    input('kind', tt('tk.f.kind'), TextInputStyle.Short, true, tt('tk.f.kindPh'), 60),
    input('detail', tt('tk.f.detail'), TextInputStyle.Paragraph, true, tt('tk.f.detailPh'), 1000),
    input('budget', tt('tk.f.budget'), TextInputStyle.Short, false, tt('tk.f.budgetPh'), 40),
    input('deadline', tt('tk.f.deadline'), TextInputStyle.Short, false, tt('tk.f.deadlinePh'), 60)
  );
}

function statusText(t, lang = 'th') {
  const k = t.closed ? 'closed'
    : t.done && t.paid ? 'donePaid'
      : t.done ? 'done'
        : t.paid ? 'paid'
          : t.price > 0 ? 'unpaid' : 'quote';
  return I.t('tk.st.' + k, null, lang);
}

function ticketEmbed(t) {
  const lang = tkLang(t);
  const tt = (k, v) => I.t(k, v, lang);
  return T.embed(t.closed ? T.COLORS.soft : T.COLORS.pink)
    .setTitle(tt('tk.embedTitle', { no: no4(t.no), kind: t.kind }))
    .setDescription(t.detail)
    .addFields(
      { name: tt('tk.fCustomer'), value: `<@${t.userId}>`, inline: true },
      { name: tt('tk.fPrice'), value: t.price > 0 ? T.pts(t.price, lang) : tt('tk.priceWaiting'), inline: true },
      { name: tt('tk.fStatus'), value: statusText(t, lang), inline: true },
      { name: tt('tk.fBudget'), value: t.budget || '-', inline: true },
      { name: tt('tk.fDeadline'), value: t.deadline || '-', inline: true }
    );
}

function ticketRows(t) {
  if (t.closed) return [];
  const lang = tkLang(t);
  const tt = (k, v) => I.t(k, v, lang);
  return [
    new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId('tk:pay')
        .setLabel(t.price > 0 && !t.paid ? tt('tk.btnPayPrice', { pts: T.pts(t.price, lang) }) : tt('tk.btnPay'))
        .setStyle(ButtonStyle.Success).setDisabled(t.paid || !(t.price > 0)),
      new ButtonBuilder().setCustomId('wallet:me').setLabel(tt('shop.btn.balance')).setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('topup:open').setLabel(tt('shop.btn.topup')).setStyle(ButtonStyle.Secondary)
    ),
    new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId('tk:price').setLabel(tt('tk.btnPrice')).setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('tk:paid').setLabel(tt(t.paid ? 'tk.btnUnpaid' : 'tk.btnPaidOutside')).setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('tk:done').setLabel(tt(t.done ? 'tk.btnUndone' : 'tk.btnDone')).setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('tk:close').setLabel(tt('tk.btnClose')).setStyle(ButtonStyle.Danger)
    )
  ];
}

async function refreshControl(thread, t) {
  if (!t.controlId) return;
  const msg = await thread.messages.fetch(t.controlId).catch(() => null);
  if (msg) await msg.edit({ embeds: [ticketEmbed(t)], components: ticketRows(t) }).catch(() => {});
}

async function createFromModal(interaction) {
  const tt = I.tr(interaction);
  const parent = interaction.channel;
  if (!parent || parent.type !== ChannelType.GuildText) {
    return interaction.reply({ content: tt('tk.textOnly'), flags: T.EPHEMERAL });
  }
  if (db.openTicketsOf(interaction.user.id).length >= MAX_OPEN) {
    return interaction.reply({ content: tt('tk.maxOpen', { max: MAX_OPEN }), flags: T.EPHEMERAL });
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
    const base = (interaction.user.username || tt('tk.customer')).replace(/[^\p{L}\p{N}_.-]/gu, '').slice(0, 40);
    thread = await parent.threads.create({
      name: `${tt('tk.threadName')}-${no4(no)}-${base}`,
      type: ChannelType.PrivateThread,
      invitable: false,
      autoArchiveDuration: 10080,
      reason: `ticket of ${interaction.user.tag}`
    });
    await thread.members.add(interaction.user.id);
  } catch (err) {
    console.error('[TICKET] create failed:', err);
    return interaction.editReply(tt('tk.createFail'));
  }
  const t = db.createTicket({ threadId: thread.id, userId: interaction.user.id, lang: tt.lang, ...fields });
  const staffRoles = P.rolesWith('tickets').slice(0, 5);
  const roles = staffRoles.length ? ` · ${staffRoles.map(id => `<@&${id}>`).join(' ')}` : '';
  const msg = await thread.send({
    content: tt('tk.opened', { id: t.userId, roles }),
    embeds: [ticketEmbed(t)],
    components: ticketRows(t),
    allowedMentions: { users: [t.userId], roles: staffRoles }
  });
  await msg.pin().catch(() => {});
  db.updateTicket(thread.id, { controlId: msg.id });
  T.sendLog(interaction.client, st('tk.logNew', { no: no4(t.no), id: t.userId, kind: t.kind, thread: thread.id }));
  return interaction.editReply(tt('tk.openedReply', { thread: thread.id }));
}

async function handleButton(interaction, rawAction) {
  // "payok:300" carries the price the customer saw, so a price change in between is not charged
  const [action, arg] = String(rawAction).split(':');
  const tt = I.tr(interaction);
  const L = tt.lang;
  const t = db.getTicket(interaction.channelId);
  if (!t) return interaction.reply({ content: tt('tk.notFound'), flags: T.EPHEMERAL });
  const room = (k, v) => I.t(k, v, tkLang(t));
  const admin = P.can(interaction, 'tickets');
  const adminOnly = () => interaction.reply({ content: tt('tk.adminOnly'), flags: T.EPHEMERAL });

  if (action === 'price') {
    if (!admin) return adminOnly();
    return interaction.showModal(new ModalBuilder().setCustomId('tk:pricemodal').setTitle(tt('tk.priceTitle')).addComponents(
      new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('price').setLabel(tt('tk.priceLabel'))
        .setStyle(TextInputStyle.Short).setRequired(true).setValue(t.price ? String(t.price) : '').setMaxLength(9))));
  }

  if (action === 'pay') {
    if (interaction.user.id !== t.userId) return interaction.reply({ content: tt('tk.ownerOnly'), flags: T.EPHEMERAL });
    if (t.paid) return interaction.reply({ content: tt('tk.alreadyPaid'), flags: T.EPHEMERAL });
    if (!(t.price > 0)) return interaction.reply({ content: tt('tk.waitPrice'), flags: T.EPHEMERAL });
    const w = db.getWallet(t.userId);
    if (w.points < t.price) {
      return interaction.reply({ content: tt('tk.notEnough', { need: T.pts(t.price, L), have: T.pts(w.points, L) }), flags: T.EPHEMERAL });
    }
    return interaction.reply({
      content: tt('tk.confirmPay', { pts: T.pts(t.price, L), no: no4(t.no), before: T.pts(w.points, L), after: T.pts(w.points - t.price, L) }),
      components: [new ActionRowBuilder().addComponents(
        new ButtonBuilder().setCustomId(`tk:payok:${t.price}`).setLabel(tt('tk.btnPayOk')).setStyle(ButtonStyle.Success),
        new ButtonBuilder().setCustomId('buyno').setLabel(tt('shop.btn.cancel')).setStyle(ButtonStyle.Secondary))],
      flags: T.EPHEMERAL
    });
  }

  if (action === 'payok') {
    if (interaction.user.id !== t.userId || t.paid || !(t.price > 0)) {
      return interaction.update({ content: tt('tk.changed'), components: [] });
    }
    let entry, updated;
    try {
      ({ entry, ticket: updated } = db.payTicket(t.threadId, t.userId, Number(arg)));
    } catch (err) {
      if (err.message === 'INSUFFICIENT_FUNDS') return interaction.update({ content: tt('tk.notEnoughNow', { have: T.pts(err.current, L) }), components: [] });
      if (err.message === 'NOT_PAYABLE') return interaction.update({ content: tt('tk.changed'), components: [] });
      throw err;
    }
    await interaction.update({ content: tt('tk.paidReply', { balance: T.pts(entry.balanceAfter, L), tx: entry.id }), components: [] });
    await refreshControl(interaction.channel, updated);
    await interaction.channel.send({ content: room('tk.paidMsg', { id: t.userId, pts: T.pts(t.price, tkLang(t)) }), allowedMentions: { parse: [] } });
    const sl = I.shopLang();
    T.sendLog(interaction.client, T.embed(T.COLORS.ok).setTitle(st('tk.logPaidTitle'))
      .setDescription(st('tk.logPaidDesc', { id: t.userId, pts: T.pts(t.price, sl), no: no4(t.no), thread: t.threadId, tx: entry.id })).setTimestamp());
    return;
  }

  if (action === 'paid' || action === 'done') {
    if (!admin) return adminOnly();
    const key = action;
    if (key === 'paid' && t.paid && t.paidWith) {
      return interaction.reply({ content: tt('tk.refundHint'), flags: T.EPHEMERAL });
    }
    const updated = db.updateTicket(t.threadId, { [key]: !t[key] });
    await interaction.update({ embeds: [ticketEmbed(updated)], components: ticketRows(updated) });
    if (key === 'done' && updated.done) {
      const pay = updated.paid ? '' : room('tk.doneMsgPay', { pts: T.pts(updated.price, tkLang(t)) });
      await interaction.channel.send({ content: room('tk.doneMsg', { id: t.userId }) + pay, allowedMentions: { users: [t.userId] } });
    }
    return;
  }

  if (action === 'close') {
    if (!admin) return adminOnly();
    return interaction.reply({
      content: tt('tk.closeAsk'),
      components: [new ActionRowBuilder().addComponents(
        new ButtonBuilder().setCustomId('tk:closeok').setLabel(tt('tk.btnClose')).setStyle(ButtonStyle.Danger),
        new ButtonBuilder().setCustomId('buyno').setLabel(tt('shop.btn.cancel')).setStyle(ButtonStyle.Secondary))],
      flags: T.EPHEMERAL
    });
  }

  if (action === 'closeok') {
    if (!admin) return adminOnly();
    const updated = db.updateTicket(t.threadId, { closed: true, closedAt: new Date().toISOString(), closedBy: interaction.user.id });
    await interaction.update({ content: tt('tk.closed'), components: [] });
    await refreshControl(interaction.channel, updated);
    await interaction.channel.send({ content: room('tk.closedMsg', { by: interaction.user.id, brand: T.BRAND }), allowedMentions: { parse: [] } });
    await interaction.channel.setLocked(true).catch(() => {});
    await interaction.channel.setArchived(true).catch(() => {});
    T.sendLog(interaction.client, st('tk.logClose', { no: no4(t.no), id: t.userId, status: statusText(updated, I.shopLang()) }));
  }
}

async function priceModal(interaction) {
  const tt = I.tr(interaction);
  const t = db.getTicket(interaction.channelId);
  if (!t || !P.can(interaction, 'tickets')) return interaction.reply({ content: tt('tk.cannot'), flags: T.EPHEMERAL });
  const price = parseInt(interaction.fields.getTextInputValue('price').replace(/[,\s]/g, ''), 10);
  if (!Number.isInteger(price) || price < 1) return interaction.reply({ content: tt('tk.priceBad'), flags: T.EPHEMERAL });
  if (t.paid) return interaction.reply({ content: tt('tk.paidNoChange'), flags: T.EPHEMERAL });
  const updated = db.updateTicket(t.threadId, { price });
  await refreshControl(interaction.channel, updated);
  // Public message in the room: written in the customer's language
  return interaction.reply({
    content: I.t('tk.quoted', { id: t.userId, pts: T.pts(price, tkLang(t)) }, tkLang(t)),
    allowedMentions: { users: [t.userId] }
  });
}

module.exports = { panelEmbed, panelRow, openModal, createFromModal, handleButton, priceModal, statusText };
