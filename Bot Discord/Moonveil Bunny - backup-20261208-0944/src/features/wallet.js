// Wallet: /เช็คเงิน, /เติมเงิน (TrueMoney voucher), /แจ้งสลิป (bank / PromptPay), /เงิน (staff)
// and the approval queue where staff confirm slips and vouchers by pressing a button.
const {
  ActionRowBuilder, ButtonBuilder, ButtonStyle, ModalBuilder, TextInputBuilder, TextInputStyle, AttachmentBuilder
} = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');
const TPL = require('../templates.js');
const P = require('../perms.js');
const tmw = require('../tmw.js');

const VOUCHER_ERRORS = {
  TARGET_USER_REDEEMED: 'ซองนี้ถูกรับเข้าร้านไปแล้วค่ะ',
  VOUCHER_OUT_OF_STOCK: 'ซองนี้มีคนรับไปหมดแล้วค่ะ',
  VOUCHER_EXPIRED: 'ซองนี้หมดอายุแล้ว (เกิน 72 ชั่วโมง)',
  VOUCHER_NOT_FOUND: 'ไม่พบซองนี้ ลองเช็คลิงก์อีกครั้งน้า',
  CANNOT_GET_OWN_VOUCHER: 'ซองนี้สร้างจากเบอร์ของร้านเอง รับไม่ได้ค่ะ (ทดสอบต้องใช้อีกเบอร์สร้างซอง)',
  INTERNAL_ERROR: 'ระบบ TrueMoney ขัดข้องชั่วคราว'
};
const MAX_PENDING = 3;
const MAX_TOPUP = 100000;

// ---------- customer: balance ----------
function balanceEmbed(user, { forAdmin = false } = {}) {
  const w = db.getWallet(user.id);
  const recent = db.getLedger({ userId: user.id, limit: forAdmin ? 15 : 5 });
  const e = T.embed()
    .setAuthor({ name: user.displayName || user.username, iconURL: user.displayAvatarURL() })
    .setTitle(forAdmin ? 'กระเป๋าของสมาชิก' : 'กระเป๋าของฉัน')
    .addFields(
      { name: 'พอยต์คงเหลือ', value: `**${T.pts(w.points)}**`, inline: true },
      { name: 'เติมสะสม', value: `${w.deposited.toLocaleString('en-US')} บาท`, inline: true },
      { name: 'ใช้ไปแล้ว', value: T.pts(w.spent), inline: true },
      { name: forAdmin ? 'ประวัติล่าสุด' : 'รายการล่าสุด', value: recent.length ? recent.map(r => T.ledgerLine(r)).join('\n').slice(0, 1024) : '-# ยังไม่มีรายการ' }
    );
  if (!forAdmin) {
    const pending = db.pendingRequestsOf(user.id);
    e.setDescription('-# เติมพอยต์ได้ที่ /เติมเงิน · 1 บาท = 1 พอยต์' +
      (pending.length ? `\n-# มีคำขอเติมเงินรอแอดมินยืนยัน ${pending.length} รายการ (${pending.map(r => r.id).join(', ')})` : ''));
  }
  return e;
}

// ---------- customer: top-up ----------
async function topupEmbed(guild) {
  const mode = db.getSettings().topupMode === 'manual' ? 'แอดมินยืนยัน' : 'เข้าทันที';
  return T.embed().setDescription(await TPL.render('topup', guild, { โหมดซอง: mode }));
}

function topupButtons() {
  return [new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId('topup:open').setLabel('ใส่ลิงก์ซอง').setStyle(ButtonStyle.Primary),
    new ButtonBuilder().setCustomId('bank:view').setLabel('โอนธนาคาร / พร้อมเพย์').setStyle(ButtonStyle.Secondary),
    new ButtonBuilder().setCustomId('wallet:me').setLabel('เช็คเงิน').setStyle(ButtonStyle.Secondary)
  )];
}

async function topupView(guild) {
  return { embeds: [await topupEmbed(guild)], components: topupButtons() };
}

function topupModal() {
  return new ModalBuilder().setCustomId('topup:modal').setTitle('เติมพอยต์ด้วยซอง TrueMoney').addComponents(
    new ActionRowBuilder().addComponents(
      new TextInputBuilder().setCustomId('url').setLabel('ลิงก์ซองของขวัญ')
        .setPlaceholder('https://gift.truemoney.com/campaign/?v=...').setStyle(TextInputStyle.Short).setRequired(true).setMaxLength(200)
    )
  );
}

const busy = new Set(); // one redeem at a time per user

async function credit(interaction, userId, amount, note, ref, by = null) {
  const tx = db.changePoints(userId, amount, 'topup', { note, ref, by });
  T.sendLog(interaction.client, T.embed(T.COLORS.ok).setTitle('เติมเงินเข้า')
    .setDescription(`<@${userId}> เติม **${amount.toLocaleString('en-US')} บาท** · ${note}${by ? ` · ยืนยันโดย <@${by}>` : ''}\nคงเหลือ ${T.pts(tx.balanceAfter)} · \`${tx.id}\``).setTimestamp());
  return tx;
}

async function redeem(interaction, url) {
  const user = interaction.user;
  if (busy.has(user.id)) return interaction.editReply({ content: 'กำลังตรวจซองก่อนหน้าอยู่ รอสักครู่น้า' });
  const code = tmw.extractCode(url);
  if (!code) return interaction.editReply({ content: 'ลิงก์ซองไม่ถูกต้องค่ะ ตัวอย่าง `https://gift.truemoney.com/campaign/?v=...`' });
  if (db.voucherSeen(code)) return interaction.editReply({ content: 'ลิงก์ซองนี้เคยส่งเข้าร้านแล้วค่ะ ถ้าพอยต์ยังไม่เข้า เปิดตั๋วแจ้งแอดมินได้เลย' });
  if (db.pendingRequestsOf(user.id).length >= MAX_PENDING) {
    return interaction.editReply({ content: `คุณมีคำขอรอแอดมินยืนยันอยู่ ${MAX_PENDING} รายการแล้ว รอแอดมินตรวจก่อนน้า` });
  }

  if (db.getSettings().topupMode === 'manual') {
    return queueVoucher(interaction, code, null);
  }

  const phone = String(process.env.TRUEMONEY_PHONE || '').replace(/[^0-9]/g, '');
  if (phone.length !== 10) {
    return queueVoucher(interaction, code, 'ร้านยังไม่ได้ตั้งเบอร์รับเงินใน .env');
  }

  busy.add(user.id);
  try {
    let res;
    try {
      res = await tmw.redeem(phone, code);
    } catch (err) {
      const lib = tmw.lib();
      if (err instanceof lib.TmwInvalidUrlError) return interaction.editReply({ content: 'ลิงก์ซองไม่ถูกต้องค่ะ' });
      if (err instanceof lib.TmwValidationError) return queueVoucher(interaction, code, 'เบอร์รับเงินใน .env ไม่ถูกต้อง');
      const why = err instanceof lib.TmwMaintenanceError ? 'ระบบซอง TrueMoney ปิดปรับปรุง'
        : `บอทเชื่อมต่อ TrueMoney ไม่ได้ (${(tmw.lastProblem() || {}).kind || 'network'})`;
      console.warn(`[TOPUP] ${user.tag}: ${tmw.mask(err.message)}`);
      // the voucher is not lost: staff receive it by hand and confirm with a button
      return queueVoucher(interaction, code, why);
    }
    if (!res || !res.success) {
      const c = res && res.code;
      if (c === 'TARGET_USER_REDEEMED' || c === 'INTERNAL_ERROR') {
        return queueVoucher(interaction, code, c === 'INTERNAL_ERROR'
          ? 'TrueMoney ขัดข้อง' : 'TrueMoney บอกว่าซองนี้เข้าเบอร์ร้านแล้ว แต่บอทยังไม่ได้บันทึก ตรวจในแอปก่อนยืนยัน');
      }
      return interaction.editReply({ content: `เติมเงินไม่สำเร็จ: ${VOUCHER_ERRORS[c] || (res && res.message) || 'รับเงินจากซองนี้ไม่ได้ค่ะ'}` });
    }
    const amount = Math.floor(Number(res.amountBaht ?? (res.amountSatang ? res.amountSatang / 100 : 0)));
    if (!(amount > 0)) return queueVoucher(interaction, code, 'ยอดในซองอ่านไม่ได้');

    const tx = await credit(interaction, user.id, amount, 'ซอง TrueMoney', code);
    console.log(`[TOPUP] ${user.tag} +${amount} -> ${tx.balanceAfter}`);
    return interaction.editReply({
      embeds: [T.embed(T.COLORS.ok).setTitle('เติมพอยต์สำเร็จ')
        .setDescription(`ได้รับ **+${T.pts(amount)}** แล้วค่ะ ขอบคุณน้า\nคงเหลือ **${T.pts(tx.balanceAfter)}**\n-# รหัสรายการ \`${tx.id}\``)]
    });
  } finally {
    busy.delete(user.id);
  }
}

async function queueVoucher(interaction, code, reason) {
  const r = db.createRequest({
    userId: interaction.user.id, method: 'truemoney', voucher: code,
    link: `https://gift.truemoney.com/campaign/?v=${code}`, amount: null, reason: reason || null
  });
  const msg = await postReview(interaction.client, r).catch(err => { console.warn('[REVIEW]', err.message); return null; });
  if (!msg) {
    db.updateRequest(r.id, { status: 'failed' });
    return interaction.editReply({ content: 'ตอนนี้เติมซองอัตโนมัติไม่ได้ และร้านยังไม่ได้ตั้งห้องตรวจเงิน\nเปิดตั๋วแล้วส่งลิงก์ซองให้แอดมินได้เลยค่ะ (ลิงก์ยังใช้ได้ ไม่หาย)' });
  }
  return interaction.editReply({
    content: `ส่งซองให้แอดมินยืนยันแล้วค่ะ · คำขอ \`${r.id}\`\n` +
      (reason ? `-# เหตุผล: ${reason}\n` : '') +
      'แอดมินกดรับซองแล้วพอยต์จะเข้า บอทแจ้งทาง DM ให้น้า'
  });
}

// ---------- bank / PromptPay ----------
async function bankView(interaction) {
  const methods = db.getSettings().payMethods || [];
  if (!methods.length) {
    return interaction.reply({ content: 'ร้านยังไม่ได้เพิ่มช่องทางโอนค่ะ เปิดตั๋วสอบถามแอดมินได้เลยน้า', flags: T.EPHEMERAL });
  }
  await interaction.deferReply({ flags: T.EPHEMERAL });
  const embeds = [];
  for (const m of methods.slice(0, 5)) {
    const e = T.embed().setTitle(m.name.slice(0, 256));
    if (m.detail) e.setDescription(await TPL.emojify(m.detail, interaction.guild));
    const url = await T.storedUrl(interaction.client, m.file);
    if (url) e.setImage(url);
    embeds.push(e);
  }
  embeds.push(T.embed(T.COLORS.berry).setDescription(
    '**โอนเสร็จแล้ว** พิมพ์ `/แจ้งสลิป` แนบรูปสลิป ใส่จำนวนเงินที่โอน\n' +
    'แอดมินตรวจยอดแล้วกดยืนยัน พอยต์เข้าและบอทแจ้งทาง DM ค่ะ\n-# 1 บาท = 1 พอยต์'));
  return interaction.editReply({ embeds });
}

async function slip(interaction) {
  const o = interaction.options;
  const amount = o.getInteger('จำนวน');
  const att = o.getAttachment('สลิป');
  const via = (o.getString('ช่องทาง') || '').slice(0, 80) || null;
  if (!T.isImageAtt(att)) return interaction.reply({ content: 'สลิปต้องเป็นรูป png jpg หรือ webp ค่ะ', flags: T.EPHEMERAL });
  if (att.size > 8 * T.MB) return interaction.reply({ content: 'รูปสลิปใหญ่เกิน 8MB ค่ะ ลองแคปหน้าจอใหม่น้า', flags: T.EPHEMERAL });
  if (db.pendingRequestsOf(interaction.user.id).length >= MAX_PENDING) {
    return interaction.reply({ content: `คุณมีคำขอรอแอดมินยืนยันอยู่ ${MAX_PENDING} รายการแล้ว รอแอดมินตรวจก่อนน้า`, flags: T.EPHEMERAL });
  }
  await interaction.deferReply({ flags: T.EPHEMERAL });
  const r = db.createRequest({ userId: interaction.user.id, method: 'bank', amount, via });
  const name = `slip-${r.id}${T.extOf(att.name) || '.png'}`;
  const msg = await postReview(interaction.client, r, [new AttachmentBuilder(att.url, { name })], name)
    .catch(err => { console.warn('[REVIEW]', err.message); return null; });
  if (!msg) {
    db.updateRequest(r.id, { status: 'failed' });
    return interaction.editReply('ร้านยังไม่ได้ตั้งห้องตรวจเงิน เปิดตั๋วแล้วแนบสลิปให้แอดมินแทนน้า');
  }
  return interaction.editReply(`ส่งสลิปให้แอดมินตรวจแล้วค่ะ · คำขอ \`${r.id}\` · ${T.pts(amount)}\nแอดมินยืนยันแล้วบอทแจ้งทาง DM น้า`);
}

// ---------- staff approval queue ----------
const METHOD = { truemoney: 'ซอง TrueMoney', bank: 'โอนธนาคาร / พร้อมเพย์' };
const STATUS = { pending: 'รอยืนยัน', approved: 'ยืนยันแล้ว', rejected: 'ปฏิเสธแล้ว', failed: 'ส่งไม่สำเร็จ' };

function reviewEmbed(r) {
  const color = r.status === 'approved' ? T.COLORS.ok : r.status === 'rejected' ? T.COLORS.bad : T.COLORS.warn;
  const e = T.embed(color).setTitle(`คำขอเติมเงิน ${r.id} · ${STATUS[r.status] || r.status}`)
    .addFields(
      { name: 'ลูกค้า', value: `<@${r.userId}>`, inline: true },
      { name: 'ช่องทาง', value: `${METHOD[r.method] || r.method}${r.via ? ` · ${r.via}` : ''}`, inline: true },
      { name: 'ยอดที่แจ้ง', value: r.amount ? `${r.amount.toLocaleString('en-US')} บาท` : 'ดูในซอง', inline: true }
    )
    .setTimestamp(new Date(r.createdAt));
  const lines = [];
  if (r.method === 'truemoney') {
    lines.push(`ลิงก์ซอง: ||${r.link}||`,
      '**วิธียืนยัน** เปิดลิงก์ด้วยแอป TrueMoney ของร้าน (เบอร์ที่รับเงิน) กดรับซอง แล้วกด **ยืนยัน** ใส่ยอดที่ได้จริง');
  } else {
    lines.push('**ตรวจยอดเงินเข้าในแอปธนาคารก่อนกดยืนยันทุกครั้ง** สลิปปลอมทำได้ง่าย ดูแค่รูปไม่พอ');
  }
  if (r.reason) lines.push(`-# ส่งมาให้ยืนยันเพราะ: ${r.reason}`);
  if (r.status === 'approved') lines.push(`ยืนยัน **${T.pts(r.approvedAmount)}** โดย <@${r.by}> · \`${r.tx}\``);
  if (r.status === 'rejected') lines.push(`ปฏิเสธโดย <@${r.by}> · เหตุผล: ${r.rejectReason || '-'}`);
  e.setDescription(lines.join('\n'));
  return e;
}

function reviewRows(r) {
  if (r.status !== 'pending') return [];
  return [new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId(`rq:ok:${r.id}`).setLabel('ยืนยัน · เติมพอยต์').setStyle(ButtonStyle.Success),
    new ButtonBuilder().setCustomId(`rq:no:${r.id}`).setLabel('ปฏิเสธ').setStyle(ButtonStyle.Danger)
  )];
}

async function postReview(client, r, files = [], imageName = null) {
  const s = db.getSettings();
  const chId = s.reviewChannelId || s.logChannelId;
  if (!chId) return null;
  const ch = await client.channels.fetch(chId).catch(() => null);
  if (!ch || !ch.isTextBased()) return null;
  const roles = P.rolesWith('topup_approve').slice(0, 5);
  const e = reviewEmbed(r);
  if (imageName) e.setImage(`attachment://${imageName}`);
  const msg = await ch.send({
    content: roles.length ? roles.map(id => `<@&${id}>`).join(' ') : undefined,
    embeds: [e], components: reviewRows(r), files,
    allowedMentions: { roles }
  });
  db.updateRequest(r.id, { review: { channelId: ch.id, messageId: msg.id } });
  return msg;
}

async function reviewButton(interaction, action, id) {
  if (!P.can(interaction, 'topup_approve')) return P.denied(interaction, 'topup_approve');
  const r = db.getRequest(id);
  if (!r || r.status !== 'pending') return interaction.reply({ content: 'คำขอนี้ถูกจัดการไปแล้วค่ะ', flags: T.EPHEMERAL });
  if (r.userId === interaction.user.id && !P.isOwner(interaction)) {
    return interaction.reply({ content: 'ยืนยันคำขอของตัวเองไม่ได้ค่ะ ให้ทีมงานคนอื่นหรือเจ้าของร้านกดน้า', flags: T.EPHEMERAL });
  }
  if (action === 'ok') {
    const input = new TextInputBuilder().setCustomId('amount')
      .setLabel('ยอดเงินที่ได้รับจริง (บาท = พอยต์)').setStyle(TextInputStyle.Short).setRequired(true).setMaxLength(9);
    if (r.amount) input.setValue(String(r.amount));
    return interaction.showModal(new ModalBuilder().setCustomId(`rq:okm:${id}`).setTitle(`ยืนยันคำขอ ${id}`).addComponents(
      new ActionRowBuilder().addComponents(input)));
  }
  return interaction.showModal(new ModalBuilder().setCustomId(`rq:nom:${id}`).setTitle(`ปฏิเสธคำขอ ${id}`).addComponents(
    new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('reason')
      .setLabel('เหตุผล (ลูกค้าเห็นทาง DM)').setStyle(TextInputStyle.Short).setRequired(true).setMaxLength(200)
      .setPlaceholder('เช่น ยอดไม่เข้าบัญชี / สลิปไม่ถูกต้อง / ซองถูกรับไปแล้ว'))));
}

async function rebuildReview(interaction, r) {
  const e = reviewEmbed(r);
  const old = interaction.message && interaction.message.embeds[0] && interaction.message.embeds[0].image;
  if (old && old.url) e.setImage(T.keepImage(old.url, interaction.message));
  return { embeds: [e], components: [] };
}

async function dmUser(client, userId, embed) {
  try {
    const u = await client.users.fetch(userId);
    await u.send({ embeds: [embed] });
    return true;
  } catch { return false; }
}

async function reviewModal(interaction, action, id) {
  if (!P.can(interaction, 'topup_approve')) return P.denied(interaction, 'topup_approve');
  const r = db.getRequest(id);
  if (!r || r.status !== 'pending') return interaction.reply({ content: 'คำขอนี้ถูกจัดการไปแล้วค่ะ', flags: T.EPHEMERAL });

  if (action === 'okm') {
    const amount = parseInt(String(interaction.fields.getTextInputValue('amount')).replace(/[,\s]/g, ''), 10);
    if (!Number.isInteger(amount) || amount < 1 || amount > MAX_TOPUP) {
      return interaction.reply({ content: `ยอดต้องเป็นตัวเลข 1 ถึง ${MAX_TOPUP.toLocaleString('en-US')} ค่ะ`, flags: T.EPHEMERAL });
    }
    const cap = db.getSettings().moneyCap;
    if (!P.isOwner(interaction) && amount > cap) {
      return interaction.reply({ content: `ยอดนี้เกินวงเงินที่ทีมงานยืนยันได้ (${T.pts(cap)}) ให้เจ้าของร้านเป็นคนยืนยันค่ะ`, flags: T.EPHEMERAL });
    }
    // closing the request and adding the points happen in one save, so it can't be approved twice
    let tx, done;
    try {
      ({ tx, request: done } = db.approveRequest(id, interaction.user.id, amount, `${METHOD[r.method]} (แอดมินยืนยัน ${id})`));
    } catch (err) {
      if (err.message === 'NOT_PENDING') return interaction.reply({ content: 'คำขอนี้ถูกจัดการไปแล้วค่ะ', flags: T.EPHEMERAL });
      throw err;
    }
    T.sendLog(interaction.client, T.embed(T.COLORS.ok).setTitle('เติมเงินเข้า')
      .setDescription(`<@${r.userId}> เติม **${amount.toLocaleString('en-US')} บาท** · ${METHOD[r.method]} (${id}) · ยืนยันโดย <@${interaction.user.id}>
คงเหลือ ${T.pts(tx.balanceAfter)} · \`${tx.id}\``).setTimestamp());
    if (interaction.isFromMessage()) await interaction.update(await rebuildReview(interaction, done));
    else await interaction.reply({ content: `ยืนยัน ${id} แล้ว`, flags: T.EPHEMERAL });
    const dm = await dmUser(interaction.client, r.userId, T.embed(T.COLORS.ok).setTitle('เติมพอยต์สำเร็จ')
      .setDescription(`คำขอ \`${id}\` ได้รับการยืนยันแล้วค่ะ\nได้รับ **+${T.pts(amount)}** · คงเหลือ **${T.pts(tx.balanceAfter)}**\n-# รหัสรายการ \`${tx.id}\``));
    if (!dm) await interaction.followUp({ content: `-# ลูกค้าปิด DM ไว้ บอทแจ้งผลไม่ได้ ลูกค้าเช็คได้ที่ /เช็คเงิน`, flags: T.EPHEMERAL });
    return;
  }

  const reason = interaction.fields.getTextInputValue('reason').trim().slice(0, 200);
  const done = db.updateRequest(id, { status: 'rejected', by: interaction.user.id, rejectReason: reason, doneAt: new Date().toISOString() });
  if (interaction.isFromMessage()) await interaction.update(await rebuildReview(interaction, done));
  else await interaction.reply({ content: `ปฏิเสธ ${id} แล้ว`, flags: T.EPHEMERAL });
  T.sendLog(interaction.client, `<@${interaction.user.id}> ปฏิเสธคำขอเติมเงิน \`${id}\` ของ <@${r.userId}> · ${reason}`);
  await dmUser(interaction.client, r.userId, T.embed(T.COLORS.bad).setTitle('คำขอเติมเงินไม่ผ่าน')
    .setDescription(`คำขอ \`${id}\` (${METHOD[r.method]}) ไม่ผ่านค่ะ\nเหตุผล: ${reason}\n-# สงสัยตรงไหน เปิดตั๋วสอบถามแอดมินได้เลยน้า`));
}

// ---------- staff: /เงิน ----------
async function adminMoney(interaction) {
  const sub = interaction.options.getSubcommand();
  const target = interaction.options.getUser('สมาชิก');

  if (sub === 'เช็ค') {
    return interaction.reply({ embeds: [balanceEmbed(target, { forAdmin: true })], flags: T.EPHEMERAL });
  }

  if (sub === 'เพิ่ม' || sub === 'หัก') {
    const amount = interaction.options.getInteger('จำนวน');
    const reason = interaction.options.getString('เหตุผล') || '';
    const asDeposit = sub === 'เพิ่ม' && interaction.options.getBoolean('นับเป็นยอดเติม') === true;
    if (target.bot) return interaction.reply({ content: 'ให้พอยต์บอทไม่ได้ค่ะ', flags: T.EPHEMERAL });
    const cap = db.getSettings().moneyCap;
    if (!P.isOwner(interaction)) {
      if (amount > cap) return interaction.reply({ content: `ทีมงานเพิ่ม/หักได้ครั้งละไม่เกิน ${T.pts(cap)} ค่ะ ยอดมากกว่านี้ให้เจ้าของร้านทำ`, flags: T.EPHEMERAL });
      if (target.id === interaction.user.id) return interaction.reply({ content: 'เพิ่มหรือหักพอยต์ของตัวเองไม่ได้ค่ะ ให้เจ้าของร้านทำให้น้า', flags: T.EPHEMERAL });
    }
    let tx;
    try {
      tx = db.changePoints(target.id, sub === 'เพิ่ม' ? amount : -amount,
        asDeposit ? 'topup' : (sub === 'เพิ่ม' ? 'admin_add' : 'admin_remove'),
        { note: reason || (asDeposit ? 'แอดมินเติมให้' : ''), by: interaction.user.id });
    } catch (err) {
      if (err.message === 'INSUFFICIENT_FUNDS') {
        return interaction.reply({ content: `หักไม่ได้ <@${target.id}> มีแค่ ${T.pts(err.current)} ค่ะ`, flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
      }
      throw err;
    }
    const verb = sub === 'เพิ่ม' ? 'เพิ่ม' : 'หัก';
    T.sendLog(interaction.client, T.embed(T.COLORS.berry).setTitle(`แอดมิน${verb}พอยต์`)
      .setDescription(`<@${interaction.user.id}> ${verb} **${T.pts(amount)}** ${sub === 'เพิ่ม' ? 'ให้' : 'จาก'} <@${target.id}>` +
        `${asDeposit ? ' (นับเป็นยอดเติม)' : ''}\nเหตุผล: ${reason || '-'}\nคงเหลือ ${T.pts(tx.balanceAfter)} · \`${tx.id}\``).setTimestamp());
    return interaction.reply({
      content: `${verb} **${T.pts(amount)}** ${sub === 'เพิ่ม' ? 'ให้' : 'จาก'} <@${target.id}> แล้ว · คงเหลือ **${T.pts(tx.balanceAfter)}**`,
      flags: T.EPHEMERAL, allowedMentions: { parse: [] }
    });
  }

  if (sub === 'ตรวจสอบ') {
    const type = interaction.options.getString('ประเภท');
    const limit = interaction.options.getInteger('จำนวนรายการ') || 15;
    const rows = db.getLedger({ type, limit });
    const e = T.embed(T.COLORS.berry).setTitle(type ? `รายการ${T.TX_LABEL[type]}ล่าสุด` : 'เงินเข้าออกล่าสุดทั้งร้าน')
      .setDescription(rows.length ? rows.map(r => `${T.ledgerLine(r, true)}${r.by ? ` · โดย <@${r.by}>` : ''} · \`${r.id}\``).join('\n').slice(0, 4000) : 'ยังไม่มีรายการค่ะ');
    return interaction.reply({ embeds: [e], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
  }

  if (sub === 'คำขอ') {
    const pending = Object.values(db.raw().requests).filter(r => r.status === 'pending').slice(-20);
    const e = T.embed(T.COLORS.berry).setTitle(`คำขอเติมเงินที่รอยืนยัน ${pending.length} รายการ`)
      .setDescription(pending.length ? pending.map(r => {
        const link = r.review ? `https://discord.com/channels/${interaction.guildId}/${r.review.channelId}/${r.review.messageId}` : '';
        return `\`${r.id}\` <@${r.userId}> · ${METHOD[r.method]} · ${r.amount ? `${r.amount} บาท` : 'ซอง'} · ${T.thaiDate(r.createdAt)} ${link}`;
      }).join('\n').slice(0, 4000) : 'ไม่มีคำขอค้างค่ะ');
    return interaction.reply({ embeds: [e], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
  }

  if (sub === 'อันดับ') {
    const top = Object.entries(db.raw().wallets).sort((a, b) => b[1].points - a[1].points).slice(0, 15);
    const total = Object.values(db.raw().wallets).reduce((s, w) => s + w.points, 0);
    const e = T.embed(T.COLORS.berry).setTitle('พอยต์คงค้างในร้าน')
      .setDescription(
        `รวมทุกคน **${T.pts(total)}**\n\n` +
        (top.length ? top.map(([id, w], i) => `\`${String(i + 1).padStart(2)}\` <@${id}> · ${T.pts(w.points)}`).join('\n') : 'ยังไม่มีใครมีพอยต์')
      );
    return interaction.reply({ embeds: [e], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
  }
}

module.exports = {
  balanceEmbed, topupEmbed, topupButtons, topupView, topupModal, redeem, bankView, slip,
  reviewButton, reviewModal, adminMoney
};
