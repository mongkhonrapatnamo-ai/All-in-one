// Add-on orders: price calculator for customers (/คิดราคา or the calculator panel)
// and the staff queue (take job / done / cancel with refund).
// Points are taken together with creating the order (db.placeOrder) and given back at most once (db.refundOrder).
// The calculator speaks the member's language; the queue, logs and the saved order summary use the shop's language.
// DMs about an order use the language the member ordered in.
const {
  ActionRowBuilder, ButtonBuilder, ButtonStyle, StringSelectMenuBuilder, ModalBuilder, TextInputBuilder, TextInputStyle,
  LabelBuilder
} = require('discord.js');
const db = require('../db.js');
const context = require('../context.js');
const T = require('../theme.js');
const P = require('../perms.js');
const I = require('../i18n.js');
const A = require('../addon.js');

const sl = () => I.shopLang();
const st = (key, vars) => I.t(key, vars, sl());
const DRAFT_TTL = 15 * 60e3;
const drafts = new Map(); // userId -> { kind, selections, quantities, mult, lang, exp }

setInterval(() => {
  const now = Date.now();
  for (const [k, d] of drafts) if (d.exp < now) drafts.delete(k);
}, 5 * 60e3).unref();

function getDraft(userId) {
  const d = drafts.get(userId);
  if (!d || d.exp < Date.now()) { drafts.delete(userId); return null; }
  d.exp = Date.now() + DRAFT_TTL;
  return d;
}

const statusLabel = (s, lang) => (I.has(`ord.st.${s}`) ? I.t(`ord.st.${s}`, null, lang) : s);
// kept for older code: Thai labels
const STATUS = Object.fromEntries(['waiting', 'in_progress', 'done', 'cancelled'].map(s => [s, statusLabel(s, 'th')]));
const expired = lang => ({ content: I.t('ord.expired', null, lang), embeds: [], components: [] });
const orderLang = o => (o && o.lang === 'en' ? 'en' : 'th');

// ---------- the calculator ----------
function priceState(d, lang = d.lang) {
  const missing = A.quantityKeys(d.kind, d.selections).filter(k => d.quantities[k] == null);
  if (missing.length) return { ready: false, text: I.t('ord.needQty', null, lang) };
  try {
    const price = A.computePrice(d.kind, d.selections, d.quantities, d.mult, lang);
    return { ready: true, price, text: A.summaryText(d.kind, price, lang) };
  } catch (err) {
    if (err instanceof A.PriceError) return { ready: false, text: err.message };
    throw err;
  }
}

function calcView(user, d) {
  const L = d.lang;
  const t = I.tr(L);
  const kind = A.KINDS[d.kind];
  const state = priceState(d);
  const w = db.getWallet(user.id);
  const e = T.embed().setTitle(t('ord.title', { kind: A.kindLabel(d.kind, L) }))
    .setDescription(t('ord.intro', { base: T.pts(kind.basePrice, L) }) + state.text + t('ord.footer', { pts: T.pts(w.points, L) }));
  const rows = [new ActionRowBuilder().addComponents(
    new StringSelectMenuBuilder().setCustomId('calc:opts').setPlaceholder(t('ord.optsPh'))
      .setMinValues(0).setMaxValues(kind.options.length)
      .addOptions(kind.options.map(o => ({
        label: A.optLabel(o.key, L).slice(0, 100), value: o.key,
        description: t(o.quantity ? 'ord.optEach' : 'ord.optPrice', { price: o.price }),
        default: d.selections.includes(o.key)
      }))))];
  if (kind.multipliers) {
    rows.push(new ActionRowBuilder().addComponents(
      new StringSelectMenuBuilder().setCustomId('calc:mult').setPlaceholder(t('ord.multPh'))
        .addOptions(kind.multipliers.map(m => ({ label: A.multLabel(m.key, L), value: m.key, default: m.key === d.mult })))));
  }
  const buttons = [];
  if (kind.options.some(o => o.quantity)) {
    buttons.push(new ButtonBuilder().setCustomId('calc:qty').setLabel(t('ord.btnQty')).setStyle(ButtonStyle.Secondary)
      .setDisabled(!A.quantityKeys(d.kind, d.selections).length));
  }
  buttons.push(
    new ButtonBuilder().setCustomId('calc:ok').setLabel(state.ready ? t('ord.btnOkPrice', { pts: T.pts(state.price.total, L) }) : t('ord.btnOk'))
      .setStyle(ButtonStyle.Success).setDisabled(!state.ready),
    new ButtonBuilder().setCustomId('calc:no').setLabel(t('shop.btn.cancel')).setStyle(ButtonStyle.Secondary));
  rows.push(new ActionRowBuilder().addComponents(...buttons));
  return { embeds: [e], components: rows };
}

function kindRow(lang = 'th') {
  const t = I.tr(lang);
  return [new ActionRowBuilder().addComponents(
    ...Object.keys(A.KINDS).map(key =>
      new ButtonBuilder().setCustomId(`calc:start:${key}`).setLabel(t('ord.btnKind', { kind: A.kindLabel(key, lang) })).setStyle(ButtonStyle.Primary)),
    new ButtonBuilder().setCustomId('wallet:me').setLabel(t('shop.btn.balance')).setStyle(ButtonStyle.Secondary),
    new ButtonBuilder().setCustomId('topup:panel').setLabel(t('shop.btn.topup')).setStyle(ButtonStyle.Secondary))];
}

async function start(i, kindKey) {
  const t = I.tr(i);
  if (!A.KINDS[kindKey]) return i.reply({ content: t('ord.unknownKind'), flags: T.EPHEMERAL });
  const d = { kind: kindKey, selections: [], quantities: {}, mult: 'none', lang: t.lang, exp: Date.now() + DRAFT_TTL };
  drafts.set(i.user.id, d);
  return i.reply({ ...calcView(i.user, d), flags: T.EPHEMERAL });
}

async function onSelect(i) {
  const d = getDraft(i.user.id);
  if (!d) return i.update(expired(I.langOf(i)));
  const kind = A.KINDS[d.kind];
  if (i.customId === 'calc:opts') {
    const valid = new Set(kind.options.map(o => o.key));
    d.selections = i.values.filter(v => valid.has(v));
    const keep = new Set(A.quantityKeys(d.kind, d.selections));
    d.quantities = Object.fromEntries(Object.entries(d.quantities).filter(([k]) => keep.has(k)));
  } else if (i.customId === 'calc:mult') {
    if ((kind.multipliers || []).some(m => m.key === i.values[0])) d.mult = i.values[0];
  }
  return i.update(calcView(i.user, d));
}

async function qtyModal(i) {
  const d = getDraft(i.user.id);
  if (!d) return i.update(expired(I.langOf(i)));
  const t = I.tr(d.lang);
  const keys = A.quantityKeys(d.kind, d.selections).slice(0, 5);
  if (!keys.length) return i.reply({ content: t('ord.noQtyOpts'), flags: T.EPHEMERAL });
  // picked from a list (QTY_MIN..QTY_MAX, at most 25 choices), the current amount pre-selected
  const counts = Array.from({ length: Math.min(25, A.QTY_MAX - A.QTY_MIN + 1) }, (_, n) => A.QTY_MIN + n);
  return i.showModal(new ModalBuilder().setCustomId('calc:qtym').setTitle(t('ord.qtyTitle')).addLabelComponents(
    ...keys.map(k => new LabelBuilder().setLabel(A.optLabel(k, d.lang).slice(0, 45)).setStringSelectMenuComponent(
      new StringSelectMenuBuilder().setCustomId(`qty:${k}`).setPlaceholder(t('ord.qtyPh', { min: A.QTY_MIN, max: A.QTY_MAX }))
        .addOptions(counts.map(n => ({ label: String(n), value: String(n), default: d.quantities[k] === n })))))));
}

async function qtySubmit(i) {
  const d = getDraft(i.user.id);
  if (!d) return i.reply({ ...expired(I.langOf(i)), flags: T.EPHEMERAL });
  for (const k of A.quantityKeys(d.kind, d.selections)) {
    let raw = '';
    try { raw = i.fields.getStringSelectValues(`qty:${k}`)[0]; } catch { continue; }
    const n = Number(String(raw).trim());
    if (!Number.isSafeInteger(n) || n < A.QTY_MIN || n > A.QTY_MAX) {
      return i.reply({ content: I.t('ord.qtyBad', { min: A.QTY_MIN, max: A.QTY_MAX }, d.lang), flags: T.EPHEMERAL });
    }
    d.quantities[k] = n;
  }
  if (i.isFromMessage()) return i.update(calcView(i.user, d));
  return i.reply({ ...calcView(i.user, d), flags: T.EPHEMERAL });
}

async function confirm(i) {
  const d = getDraft(i.user.id);
  if (!d) return i.update(expired(I.langOf(i)));
  const t = I.tr(d.lang);
  const L = d.lang;
  const state = priceState(d);
  if (!state.ready) return i.reply({ content: state.text, flags: T.EPHEMERAL });
  // the summary staff see is saved in the shop's language
  const staffSummary = priceState(d, sl()).text;
  // the draft is taken before anything else, so a double click can't order twice
  drafts.delete(i.user.id);
  let placed;
  try {
    placed = db.placeOrder(i.user.id, { category: d.kind, summary: staffSummary, total: state.price.total });
  } catch (err) {
    if (err.message !== 'INSUFFICIENT_FUNDS') throw err;
    drafts.set(i.user.id, d);
    return i.update({
      content: t('ord.poor', { total: T.pts(state.price.total, L), have: T.pts(err.current, L), need: T.pts(state.price.total - err.current, L) }),
      ...calcView(i.user, d)
    });
  }
  const order = db.updateOrder(placed.order.code, { lang: L }) || placed.order;
  const { entry } = placed;
  await i.update({ content: t('ord.sending'), embeds: [], components: [] });

  const msg = await postToQueue(i.client, order).catch(err => { console.warn('[ORDER] Could not post to the queue:', err.message); return null; });
  if (!msg) {
    // nobody would see the order, so the points go straight back
    const back = db.refundOrder(order.code, null, st('ord.autoRefundNote', { code: order.code }));
    T.sendLog(i.client, st('ord.logNoQueue', { code: order.code, id: order.userId }));
    return i.editReply({ content: t('ord.noQueue', { balance: T.pts(back.entry.balanceAfter, L) }) });
  }
  T.sendLog(i.client, T.embed(T.COLORS.ok).setTitle(st('ord.logNew'))
    .setDescription(st('ord.logNewDesc', { id: order.userId, code: order.code, pts: T.pts(order.total, sl()), tx: entry.id, url: msg.url })).setTimestamp());
  return i.editReply({ content: t('ord.placed', { code: order.code, pts: T.pts(order.total, L), balance: T.pts(entry.balanceAfter, L) }) });
}

// ---------- the staff queue (shop language) ----------
function queueEmbed(o) {
  const L = sl();
  const color = o.status === 'done' ? T.COLORS.ok : o.status === 'cancelled' ? T.COLORS.bad : o.status === 'in_progress' ? T.COLORS.pink : T.COLORS.warn;
  const e = T.embed(color).setTitle(st('ord.qTitle', { code: o.code, status: statusLabel(o.status, L) }))
    .addFields(
      { name: st('ord.qCustomer'), value: `<@${o.userId}>`, inline: true },
      { name: st('ord.qTotal'), value: T.pts(o.total, L), inline: true },
      { name: st('ord.qMaker'), value: o.takenBy ? `<@${o.takenBy}>` : '-', inline: true }
    )
    .setDescription(String(o.summary || '').slice(0, 4000))
    .setTimestamp(new Date(o.createdAt));
  if (o.status === 'cancelled') e.addFields({ name: st('ord.qCancelledBy'), value: `${o.cancelledBy ? `<@${o.cancelledBy}>` : st('ord.system')} · ${o.cancelReason || '-'}` });
  return e;
}

function queueRows(o) {
  const cancel = new ButtonBuilder().setCustomId(`ord:cancel:${o.code}`).setLabel(st('ord.btnCancel')).setStyle(ButtonStyle.Danger);
  if (o.status === 'waiting') {
    return [new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId(`ord:take:${o.code}`).setLabel(st('ord.btnTake')).setStyle(ButtonStyle.Primary), cancel)];
  }
  if (o.status === 'in_progress') {
    return [new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId(`ord:done:${o.code}`).setLabel(st('ord.btnDone')).setStyle(ButtonStyle.Success), cancel)];
  }
  return [];
}

// posted in the queue of the server the order came from (old orders: the main server)
function postToQueue(client, order) {
  return context.run(order.guildId || context.guildId() || db.mainGuildId(), () => postToQueueHere(client, order));
}
async function postToQueueHere(client, order) {
  const s = db.getSettings();
  const chId = s.orderChannelId || s.reviewChannelId || s.logChannelId;
  if (!chId) return null;
  const ch = await client.channels.fetch(chId).catch(() => null);
  if (!ch || !ch.isTextBased()) return null;
  const roles = P.rolesWith('orders').slice(0, 5);
  const msg = await ch.send({
    content: roles.length ? roles.map(id => `<@&${id}>`).join(' ') : undefined,
    embeds: [queueEmbed(order)], components: queueRows(order),
    allowedMentions: { roles }
  });
  db.updateOrder(order.code, { queue: { channelId: ch.id, messageId: msg.id } });
  return msg;
}

async function dm(client, userId, embed) {
  try { await (await client.users.fetch(userId)).send({ embeds: [embed] }); return true; } catch { return false; }
}

async function queueButton(i, action, code) {
  if (!P.can(i, 'orders')) return P.denied(i, 'orders');
  const t = I.tr(i);
  const o = db.getOrder(code);
  if (!o) return i.reply({ content: t('ord.notFound'), flags: T.EPHEMERAL });
  const ot = I.tr(orderLang(o)); // the member's language for DMs

  if (action === 'take') {
    const moved = db.moveOrder(code, ['waiting'], 'in_progress', { takenBy: i.user.id, takenAt: new Date().toISOString() });
    if (!moved) return i.reply({ content: t('ord.taken'), flags: T.EPHEMERAL });
    await i.update({ embeds: [queueEmbed(moved)], components: queueRows(moved) });
    await dm(i.client, o.userId, T.embed().setTitle(ot('ord.dmTakenTitle')).setDescription(ot('ord.dmTaken', { code })));
    return T.sendLog(i.client, st('ord.logTake', { by: i.user.id, code }));
  }

  if (action === 'done') {
    const moved = db.moveOrder(code, ['waiting', 'in_progress'], 'done', { doneBy: i.user.id, doneAt: new Date().toISOString() });
    if (!moved) return i.reply({ content: t('ord.closed'), flags: T.EPHEMERAL });
    await i.update({ embeds: [queueEmbed(moved)], components: [] });
    const ok = await dm(i.client, o.userId, T.embed(T.COLORS.ok).setTitle(ot('ord.dmDoneTitle'))
      .setDescription(ot('ord.dmDone', { code, brand: T.brand() })));
    if (!ok) await i.followUp({ content: t('ord.noDm', { id: o.userId }), flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
    return T.sendLog(i.client, st('ord.logDone', { by: i.user.id, code, id: o.userId }));
  }

  if (action === 'cancel') {
    if (!['waiting', 'in_progress'].includes(o.status)) return i.reply({ content: t('ord.closed'), flags: T.EPHEMERAL });
    return i.showModal(new ModalBuilder().setCustomId(`ord:cancelm:${code}`).setTitle(t('ord.cancelTitle', { code })).addComponents(
      new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('reason')
        .setLabel(t('ord.reasonLabel')).setStyle(TextInputStyle.Short).setRequired(true).setMaxLength(200))));
  }
}

async function cancelModal(i, code) {
  if (!P.can(i, 'orders')) return P.denied(i, 'orders');
  const t = I.tr(i);
  const reason = i.fields.getTextInputValue('reason').trim().slice(0, 200);
  const o = db.getOrder(code);
  if (o && !P.isOwner(i) && o.total > db.getSettings().moneyCap) {
    return i.reply({ content: t('ord.overCap', { cap: T.pts(db.getSettings().moneyCap, t.lang) }), flags: T.EPHEMERAL });
  }
  let res;
  try {
    res = db.refundOrder(code, i.user.id, st('ord.cancelNote', { code }));
  } catch (err) {
    if (err.message === 'NOT_REFUNDABLE') return i.reply({ content: t('ord.notRefundable'), flags: T.EPHEMERAL });
    throw err;
  }
  const updated = db.updateOrder(code, { cancelReason: reason });
  const ot = I.tr(orderLang(updated));
  if (i.isFromMessage()) await i.update({ embeds: [queueEmbed(updated)], components: [] });
  else await i.reply({ content: t('ord.cancelled', { code }), flags: T.EPHEMERAL });
  await dm(i.client, updated.userId, T.embed(T.COLORS.bad).setTitle(ot('ord.dmCancelTitle'))
    .setDescription(ot('ord.dmCancel', { code, why: reason, pts: T.pts(updated.total, ot.lang), balance: T.pts(res.entry.balanceAfter, ot.lang) })));
  T.sendLog(i.client, T.embed(T.COLORS.berry).setTitle(st('ord.logCancel'))
    .setDescription(st('ord.logCancelDesc', { by: i.user.id, code, id: updated.userId, pts: T.pts(updated.total, sl()), tx: res.entry.id, why: reason })).setTimestamp());
}

// ---------- lists ----------
function myOrders(user, lang = 'th') {
  const t = I.tr(lang);
  const list = db.listOrders().filter(o => o.userId === user.id).reverse().slice(0, 15);
  return T.embed().setTitle(t('ord.mineTitle'))
    .setDescription(list.length
      ? list.map(o => `\`${o.code}\` ${A.KINDS[o.category] ? A.kindLabel(o.category, lang) : o.category} · ${T.pts(o.total, lang)} · **${statusLabel(o.status, lang)}** · ${T.thaiDate(o.createdAt, lang)}`).join('\n')
      : t('ord.mineNone'));
}

function queueList(guildId, lang = 'th') {
  const t = I.tr(lang);
  const open = db.listOrders(['waiting', 'in_progress']).slice(-20);
  return T.embed(T.COLORS.berry).setTitle(t('ord.queueTitle', { n: open.length }))
    .setDescription(open.length ? open.map(o => {
      const link = o.queue ? ` https://discord.com/channels/${guildId}/${o.queue.channelId}/${o.queue.messageId}` : '';
      return `\`${o.code}\` <@${o.userId}> · ${T.pts(o.total, lang)} · ${statusLabel(o.status, lang)}${o.takenBy ? ` · <@${o.takenBy}>` : ''}${link}`;
    }).join('\n').slice(0, 4000) : t('ord.queueNone'));
}

function panelRow(lang = 'th') { return kindRow(lang); }

module.exports = { start, onSelect, qtyModal, qtySubmit, confirm, queueButton, cancelModal, myOrders, queueList, panelRow, STATUS, postToQueue };
