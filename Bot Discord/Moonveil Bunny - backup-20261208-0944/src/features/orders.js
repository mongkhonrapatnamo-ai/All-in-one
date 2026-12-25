// Add-on orders: price calculator for customers (/คิดราคา or the calculator panel)
// and the staff queue (take job / done / cancel with refund).
// Points are taken together with creating the order (db.placeOrder) and given back at most once (db.refundOrder).
const {
  ActionRowBuilder, ButtonBuilder, ButtonStyle, StringSelectMenuBuilder, ModalBuilder, TextInputBuilder, TextInputStyle
} = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');
const P = require('../perms.js');
const A = require('../addon.js');

const DRAFT_TTL = 15 * 60e3;
const drafts = new Map(); // userId -> { kind, selections, quantities, mult, exp }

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

const STATUS = { waiting: 'รอรับงาน', in_progress: 'กำลังทำ', done: 'เสร็จแล้ว', cancelled: 'ยกเลิก · คืนพอยต์แล้ว' };
const expired = { content: 'หน้าคิดราคานี้หมดเวลาแล้วค่ะ เริ่มใหม่ด้วย /คิดราคา หรือปุ่มในแผงคิดราคาน้า', embeds: [], components: [] };

// ---------- the calculator ----------
function priceState(d) {
  const missing = A.quantityKeys(d.kind, d.selections).filter(k => d.quantities[k] == null);
  if (missing.length) return { ready: false, text: '-# กดปุ่ม **กรอกจำนวน** ให้ครบก่อนน้า' };
  try {
    const price = A.computePrice(d.kind, d.selections, d.quantities, d.mult);
    return { ready: true, price, text: A.summaryText(d.kind, price) };
  } catch (err) {
    if (err instanceof A.PriceError) return { ready: false, text: err.message };
    throw err;
  }
}

function calcView(user, d) {
  const kind = A.KINDS[d.kind];
  const state = priceState(d);
  const w = db.getWallet(user.id);
  const e = T.embed().setTitle(`คิดราคา · ${kind.label}`)
    .setDescription(
      'เลือกออปชันที่อยากได้ ราคาจะคำนวณให้ทันที\n' +
      `-# ราคาเริ่มต้น ${T.pts(kind.basePrice)} · ออปชันที่บอกว่า "ต่อชิ้น" ต้องกรอกจำนวน\n\n` +
      state.text +
      `\n\n-# พอยต์ของคุณ ${T.pts(w.points)} · ยืนยันแล้วหักพอยต์ทันที ทีมงานรับงานในคิว และแจ้งผลทาง DM`
    );
  const rows = [new ActionRowBuilder().addComponents(
    new StringSelectMenuBuilder().setCustomId('calc:opts').setPlaceholder('เลือกออปชัน (เลือกได้หลายอย่าง)')
      .setMinValues(0).setMaxValues(kind.options.length)
      .addOptions(kind.options.map(o => ({
        label: o.label.slice(0, 100), value: o.key,
        description: o.quantity ? `${o.price} พอยต์ต่อชิ้น (ต้องกรอกจำนวน)` : `${o.price} พอยต์`,
        default: d.selections.includes(o.key)
      }))))];
  if (kind.multipliers) {
    rows.push(new ActionRowBuilder().addComponents(
      new StringSelectMenuBuilder().setCustomId('calc:mult').setPlaceholder('ประเภทงาน')
        .addOptions(kind.multipliers.map(m => ({ label: m.label, value: m.key, default: m.key === d.mult })))));
  }
  const buttons = [];
  if (kind.options.some(o => o.quantity)) {
    buttons.push(new ButtonBuilder().setCustomId('calc:qty').setLabel('กรอกจำนวน').setStyle(ButtonStyle.Secondary)
      .setDisabled(!A.quantityKeys(d.kind, d.selections).length));
  }
  buttons.push(
    new ButtonBuilder().setCustomId('calc:ok').setLabel(state.ready ? `ยืนยันสั่งทำ · ${T.pts(state.price.total)}` : 'ยืนยันสั่งทำ')
      .setStyle(ButtonStyle.Success).setDisabled(!state.ready),
    new ButtonBuilder().setCustomId('calc:no').setLabel('ยกเลิก').setStyle(ButtonStyle.Secondary));
  rows.push(new ActionRowBuilder().addComponents(...buttons));
  return { embeds: [e], components: rows };
}

function kindRow() {
  return [new ActionRowBuilder().addComponents(
    ...Object.entries(A.KINDS).map(([key, k]) =>
      new ButtonBuilder().setCustomId(`calc:start:${key}`).setLabel(`คิดราคา${k.label}`).setStyle(ButtonStyle.Primary)),
    new ButtonBuilder().setCustomId('wallet:me').setLabel('เช็คเงิน').setStyle(ButtonStyle.Secondary),
    new ButtonBuilder().setCustomId('topup:panel').setLabel('เติมเงิน').setStyle(ButtonStyle.Secondary))];
}

async function start(i, kindKey) {
  if (!A.KINDS[kindKey]) return i.reply({ content: 'ไม่รู้จักประเภทงานนี้ค่ะ', flags: T.EPHEMERAL });
  const d = { kind: kindKey, selections: [], quantities: {}, mult: 'none', exp: Date.now() + DRAFT_TTL };
  drafts.set(i.user.id, d);
  return i.reply({ ...calcView(i.user, d), flags: T.EPHEMERAL });
}

async function onSelect(i) {
  const d = getDraft(i.user.id);
  if (!d) return i.update(expired);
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
  if (!d) return i.update(expired);
  const keys = A.quantityKeys(d.kind, d.selections).slice(0, 5);
  if (!keys.length) return i.reply({ content: 'ยังไม่ได้เลือกออปชันที่ต้องกรอกจำนวนค่ะ', flags: T.EPHEMERAL });
  const kind = A.KINDS[d.kind];
  return i.showModal(new ModalBuilder().setCustomId('calc:qtym').setTitle('กรอกจำนวน').addComponents(
    ...keys.map(k => {
      const input = new TextInputBuilder().setCustomId(k).setLabel(kind.options.find(o => o.key === k).label.slice(0, 45))
        .setStyle(TextInputStyle.Short).setRequired(true).setMaxLength(3).setPlaceholder(`${A.QTY_MIN} ถึง ${A.QTY_MAX}`);
      if (d.quantities[k] != null) input.setValue(String(d.quantities[k]));
      return new ActionRowBuilder().addComponents(input);
    })));
}

async function qtySubmit(i) {
  const d = getDraft(i.user.id);
  if (!d) return i.reply({ ...expired, flags: T.EPHEMERAL });
  for (const k of A.quantityKeys(d.kind, d.selections)) {
    let raw = '';
    try { raw = i.fields.getTextInputValue(k); } catch { continue; }
    const n = Number(String(raw).trim());
    if (!Number.isSafeInteger(n) || n < A.QTY_MIN || n > A.QTY_MAX) {
      return i.reply({ content: `จำนวนต้องเป็นตัวเลข ${A.QTY_MIN} ถึง ${A.QTY_MAX} ค่ะ`, flags: T.EPHEMERAL });
    }
    d.quantities[k] = n;
  }
  if (i.isFromMessage()) return i.update(calcView(i.user, d));
  return i.reply({ ...calcView(i.user, d), flags: T.EPHEMERAL });
}

async function confirm(i) {
  const d = getDraft(i.user.id);
  if (!d) return i.update(expired);
  const state = priceState(d);
  if (!state.ready) return i.reply({ content: state.text, flags: T.EPHEMERAL });
  // the draft is taken before anything else, so a double click can't order twice
  drafts.delete(i.user.id);
  let placed;
  try {
    placed = db.placeOrder(i.user.id, { category: d.kind, summary: state.text, total: state.price.total });
  } catch (err) {
    if (err.message !== 'INSUFFICIENT_FUNDS') throw err;
    drafts.set(i.user.id, d);
    return i.update({
      content: `พอยต์ไม่พอค่ะ ยอดรวม **${T.pts(state.price.total)}** มีอยู่ **${T.pts(err.current)}** ขาดอีก **${T.pts(state.price.total - err.current)}**`,
      ...calcView(i.user, d)
    });
  }
  const { order, entry } = placed;
  await i.update({ content: 'กำลังส่งออเดอร์ให้ทีมงาน...', embeds: [], components: [] });

  const msg = await postToQueue(i.client, order).catch(err => { console.warn('[ORDER] ส่งเข้าคิวไม่ได้:', err.message); return null; });
  if (!msg) {
    // nobody would see the order, so the points go straight back
    const back = db.refundOrder(order.code, null, `ส่งออเดอร์ ${order.code} เข้าคิวไม่ได้ คืนพอยต์อัตโนมัติ`);
    T.sendLog(i.client, `ออเดอร์ \`${order.code}\` ของ <@${order.userId}> ส่งเข้าคิวไม่ได้ คืนพอยต์แล้ว · ตั้ง /ตั้งค่า ห้องคิวงาน`);
    return i.editReply({ content: `ตอนนี้ร้านยังรับออเดอร์ไม่ได้ (ยังไม่ได้ตั้งห้องคิวงาน) คืนพอยต์ให้แล้วค่ะ · คงเหลือ ${T.pts(back.entry.balanceAfter)}\nเปิดตั๋วสั่งทำงานแทนได้เลยน้า` });
  }
  T.sendLog(i.client, T.embed(T.COLORS.ok).setTitle('ออเดอร์แอดออนใหม่')
    .setDescription(`<@${order.userId}> สั่ง \`${order.code}\` ${T.pts(order.total)} · \`${entry.id}\`\n${msg.url}`).setTimestamp());
  return i.editReply({
    content: `รับออเดอร์แล้วค่ะ รหัส **${order.code}**\nหัก **${T.pts(order.total)}** · คงเหลือ **${T.pts(entry.balanceAfter)}**\n` +
      'ทีมงานรับงานแล้วจะแจ้งทาง DM น้า · ดูสถานะได้ที่ /ออเดอร์ของฉัน'
  });
}

// ---------- the staff queue ----------
function queueEmbed(o) {
  const color = o.status === 'done' ? T.COLORS.ok : o.status === 'cancelled' ? T.COLORS.bad : o.status === 'in_progress' ? T.COLORS.pink : T.COLORS.warn;
  const e = T.embed(color).setTitle(`ออเดอร์ ${o.code} · ${STATUS[o.status] || o.status}`)
    .addFields(
      { name: 'ลูกค้า', value: `<@${o.userId}>`, inline: true },
      { name: 'ยอด', value: T.pts(o.total), inline: true },
      { name: 'คนทำ', value: o.takenBy ? `<@${o.takenBy}>` : '-', inline: true }
    )
    .setDescription(String(o.summary || '').slice(0, 4000))
    .setTimestamp(new Date(o.createdAt));
  if (o.status === 'cancelled') e.addFields({ name: 'ยกเลิกโดย', value: `${o.cancelledBy ? `<@${o.cancelledBy}>` : 'ระบบ'} · ${o.cancelReason || '-'}` });
  return e;
}

function queueRows(o) {
  const cancel = new ButtonBuilder().setCustomId(`ord:cancel:${o.code}`).setLabel('ยกเลิก · คืนพอยต์').setStyle(ButtonStyle.Danger);
  if (o.status === 'waiting') {
    return [new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId(`ord:take:${o.code}`).setLabel('รับงาน').setStyle(ButtonStyle.Primary), cancel)];
  }
  if (o.status === 'in_progress') {
    return [new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId(`ord:done:${o.code}`).setLabel('งานเสร็จแล้ว').setStyle(ButtonStyle.Success), cancel)];
  }
  return [];
}

async function postToQueue(client, order) {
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
  const o = db.getOrder(code);
  if (!o) return i.reply({ content: 'ไม่พบออเดอร์นี้ค่ะ', flags: T.EPHEMERAL });

  if (action === 'take') {
    const moved = db.moveOrder(code, ['waiting'], 'in_progress', { takenBy: i.user.id, takenAt: new Date().toISOString() });
    if (!moved) return i.reply({ content: 'มีคนรับงานนี้ไปแล้ว หรือออเดอร์ถูกปิดแล้วค่ะ', flags: T.EPHEMERAL });
    await i.update({ embeds: [queueEmbed(moved)], components: queueRows(moved) });
    await dm(i.client, o.userId, T.embed().setTitle('ทีมงานรับงานแล้ว')
      .setDescription(`ออเดอร์ \`${code}\` กำลังทำค่ะ เสร็จแล้วบอทแจ้งอีกครั้งน้า`));
    return T.sendLog(i.client, `<@${i.user.id}> รับงาน \`${code}\``);
  }

  if (action === 'done') {
    const moved = db.moveOrder(code, ['waiting', 'in_progress'], 'done', { doneBy: i.user.id, doneAt: new Date().toISOString() });
    if (!moved) return i.reply({ content: 'ออเดอร์นี้ปิดไปแล้วค่ะ', flags: T.EPHEMERAL });
    await i.update({ embeds: [queueEmbed(moved)], components: [] });
    const ok = await dm(i.client, o.userId, T.embed(T.COLORS.ok).setTitle('งานเสร็จแล้ว')
      .setDescription(`ออเดอร์ \`${code}\` เสร็จแล้วค่ะ ทีมงานจะส่งงานให้ทาง DM หรือในตั๋ว ขอบคุณที่ใช้บริการ ${T.brand()} น้า`));
    if (!ok) await i.followUp({ content: `-# ลูกค้าปิด DM ไว้ แจ้งลูกค้าเองด้วยน้า <@${o.userId}>`, flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
    return T.sendLog(i.client, `<@${i.user.id}> ปิดงาน \`${code}\` ของ <@${o.userId}>`);
  }

  if (action === 'cancel') {
    if (!['waiting', 'in_progress'].includes(o.status)) return i.reply({ content: 'ออเดอร์นี้ปิดไปแล้วค่ะ', flags: T.EPHEMERAL });
    return i.showModal(new ModalBuilder().setCustomId(`ord:cancelm:${code}`).setTitle(`ยกเลิก ${code} และคืนพอยต์`).addComponents(
      new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('reason')
        .setLabel('เหตุผล (ลูกค้าเห็นทาง DM)').setStyle(TextInputStyle.Short).setRequired(true).setMaxLength(200))));
  }
}

async function cancelModal(i, code) {
  if (!P.can(i, 'orders')) return P.denied(i, 'orders');
  const reason = i.fields.getTextInputValue('reason').trim().slice(0, 200);
  const o = db.getOrder(code);
  if (o && !P.isOwner(i) && o.total > db.getSettings().moneyCap) {
    return i.reply({ content: `ออเดอร์นี้ยอดเกินวงเงินทีมงาน (${T.pts(db.getSettings().moneyCap)}) ให้เจ้าของร้านยกเลิกค่ะ`, flags: T.EPHEMERAL });
  }
  let res;
  try {
    res = db.refundOrder(code, i.user.id, `ยกเลิกออเดอร์ ${code}`);
  } catch (err) {
    if (err.message === 'NOT_REFUNDABLE') return i.reply({ content: 'ออเดอร์นี้ปิดหรือคืนพอยต์ไปแล้วค่ะ', flags: T.EPHEMERAL });
    throw err;
  }
  const updated = db.updateOrder(code, { cancelReason: reason });
  if (i.isFromMessage()) await i.update({ embeds: [queueEmbed(updated)], components: [] });
  else await i.reply({ content: `ยกเลิก ${code} แล้ว`, flags: T.EPHEMERAL });
  await dm(i.client, updated.userId, T.embed(T.COLORS.bad).setTitle('ออเดอร์ถูกยกเลิก')
    .setDescription(`ออเดอร์ \`${code}\` ถูกยกเลิกค่ะ\nเหตุผล: ${reason}\nคืน **${T.pts(updated.total)}** แล้ว · คงเหลือ **${T.pts(res.entry.balanceAfter)}**`));
  T.sendLog(i.client, T.embed(T.COLORS.berry).setTitle('ยกเลิกออเดอร์ · คืนพอยต์')
    .setDescription(`<@${i.user.id}> ยกเลิก \`${code}\` ของ <@${updated.userId}> · คืน ${T.pts(updated.total)} · \`${res.entry.id}\`\nเหตุผล: ${reason}`).setTimestamp());
}

// ---------- lists ----------
function myOrders(user) {
  const list = db.listOrders().filter(o => o.userId === user.id).reverse().slice(0, 15);
  return T.embed().setTitle('ออเดอร์ของฉัน')
    .setDescription(list.length
      ? list.map(o => `\`${o.code}\` ${A.KINDS[o.category] ? A.KINDS[o.category].label : o.category} · ${T.pts(o.total)} · **${STATUS[o.status] || o.status}** · ${T.thaiDate(o.createdAt)}`).join('\n')
      : 'ยังไม่มีออเดอร์ค่ะ ลองคิดราคาด้วย /คิดราคา ได้เลยน้า');
}

function queueList(guildId) {
  const open = db.listOrders(['waiting', 'in_progress']).slice(-20);
  return T.embed(T.COLORS.berry).setTitle(`คิวงานที่ยังไม่เสร็จ ${open.length} ออเดอร์`)
    .setDescription(open.length ? open.map(o => {
      const link = o.queue ? ` https://discord.com/channels/${guildId}/${o.queue.channelId}/${o.queue.messageId}` : '';
      return `\`${o.code}\` <@${o.userId}> · ${T.pts(o.total)} · ${STATUS[o.status]}${o.takenBy ? ` · <@${o.takenBy}>` : ''}${link}`;
    }).join('\n').slice(0, 4000) : 'ไม่มีงานค้างค่ะ');
}

function panelRow() { return kindRow(); }

module.exports = { start, onSelect, qtyModal, qtySubmit, confirm, queueButton, cancelModal, myOrders, queueList, panelRow, STATUS };
