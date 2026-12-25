// Wallet: /เช็คเงิน, /เติมเงิน (TrueMoney voucher), /แจ้งสลิป (bank / PromptPay), /เงิน (staff)
// and the approval queue where staff confirm slips and vouchers by pressing a button.
// Members get their own language; the review queue and logs use the shop's language.
const {
  ActionRowBuilder, ButtonBuilder, ButtonStyle, ModalBuilder, TextInputBuilder, TextInputStyle, AttachmentBuilder,
  LabelBuilder, FileUploadBuilder, StringSelectMenuBuilder
} = require('discord.js');
const db = require('../db.js');
const context = require('../context.js');
const T = require('../theme.js');
const TPL = require('../templates.js');
const P = require('../perms.js');
const I = require('../i18n.js');
const tmw = require('../tmw.js');
const S = require('../syslog.js');
const crypto = require('crypto');

const sl = () => I.shopLang();
const st = (key, vars) => I.t(key, vars, sl());
const baht = n => Number(n).toLocaleString('en-US');
const methodLabel = (m, lang) => (I.has(`method.${m}`) ? I.t(`method.${m}`, null, lang) : m);
const MAX_PENDING = 3;
const MAX_TOPUP = 100000;

// ---------- customer: balance ----------
function balanceEmbed(user, { forAdmin = false, lang = 'th' } = {}) {
  const t = I.tr(lang);
  const w = db.getWallet(user.id);
  const recent = db.getLedger({ userId: user.id, limit: forAdmin ? 15 : 5 });
  const e = T.embed()
    .setAuthor({ name: user.displayName || user.username, iconURL: user.displayAvatarURL() })
    .setTitle(t(forAdmin ? 'w.titleAdmin' : 'w.title'))
    .addFields(
      { name: t('w.points'), value: `**${T.pts(w.points, lang)}**`, inline: true },
      { name: t('w.deposited'), value: t('w.baht', { n: baht(w.deposited) }), inline: true },
      { name: t('w.spent'), value: T.pts(w.spent, lang), inline: true },
      { name: t(forAdmin ? 'w.historyAdmin' : 'w.history'), value: recent.length ? recent.map(r => T.ledgerLine(r, false, lang)).join('\n').slice(0, 1024) : t('w.none') }
    );
  if (!forAdmin) {
    const pending = db.pendingRequestsOf(user.id);
    e.setDescription(t('w.hint') + (pending.length ? t('w.pending', { n: pending.length, ids: pending.map(r => r.id).join(', ') }) : ''));
  }
  return e;
}

// ---------- customer: top-up ----------
async function topupEmbed(guild, lang = 'th') {
  const mode = I.t(db.getSettings().topupMode === 'auto' ? 'w.mode.auto' : 'w.mode.manual', null, lang);
  return T.embed().setDescription(await TPL.render('topup', guild, { โหมดซอง: mode }, lang));
}

function topupButtons(lang = 'th') {
  const t = I.tr(lang);
  return [new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId('topup:open').setLabel(t('w.btn.link')).setStyle(ButtonStyle.Primary),
    new ButtonBuilder().setCustomId('bank:view').setLabel(t('w.btn.bank')).setStyle(ButtonStyle.Secondary),
    new ButtonBuilder().setCustomId('wallet:me').setLabel(t('shop.btn.balance')).setStyle(ButtonStyle.Secondary)
  )];
}

async function topupView(guild, lang = 'th') {
  return { embeds: [await topupEmbed(guild, lang)], components: topupButtons(lang) };
}

function topupModal(lang = 'th') {
  const t = I.tr(lang);
  return new ModalBuilder().setCustomId('topup:modal').setTitle(t('w.modalTitle')).addComponents(
    new ActionRowBuilder().addComponents(
      new TextInputBuilder().setCustomId('url').setLabel(t('w.modalLabel'))
        .setPlaceholder('https://gift.truemoney.com/campaign/?v=...').setStyle(TextInputStyle.Short).setRequired(true).setMaxLength(200)
    )
  );
}

const busy = new Set(); // one redeem at a time per user
const voucherLink = code => `https://gift.truemoney.com/campaign/?v=${code}`;

function creditLog(client, userId, amount, note, tx) {
  T.sendLog(client, T.embed(T.COLORS.ok).setTitle(st('w.log.in'))
    .setDescription(st('w.log.inDesc', { id: userId, amount: baht(amount), note, by: '', balance: T.pts(tx.balanceAfter, sl()), tx: tx.id })).setTimestamp());
}

async function redeem(interaction, url) {
  const t = I.tr(interaction);
  const user = interaction.user;
  if (busy.has(user.id)) return interaction.editReply({ content: t('w.busy') });
  const code = tmw.extractCode(url);
  if (!code) return interaction.editReply({ content: t('w.badLink') });
  if (db.voucherSeen(code)) return interaction.editReply({ content: t('w.seen') });
  if (db.pendingRequestsOf(user.id).length >= MAX_PENDING) {
    return interaction.editReply({ content: t('w.tooMany', { n: MAX_PENDING }) });
  }

  if (db.getSettings().topupMode !== 'auto') {
    return queueVoucher(interaction, code, null);
  }

  const phone = String(process.env.TRUEMONEY_PHONE || '').replace(/[^0-9]/g, '');
  if (phone.length !== 10) {
    return queueVoucher(interaction, code, st('w.why.noPhone'));
  }

  busy.add(user.id);
  try {
    // saved BEFORE TrueMoney is asked: if the bot stops half-way, recoverRedeeming() hands it to staff on the next start
    const r = db.createRequest({
      userId: user.id, method: 'truemoney', voucher: code, link: voucherLink(code), amount: null, reason: null, status: 'redeeming'
    });
    let res;
    try {
      res = await tmw.redeem(phone, code);
    } catch (err) {
      const lib = tmw.lib();
      if (err instanceof lib.TmwInvalidUrlError) {
        db.updateRequest(r.id, { status: 'failed', reason: 'invalid link' });
        return interaction.editReply({ content: t('w.badLinkShort') });
      }
      if (err instanceof lib.TmwValidationError) return toStaff(interaction, r.id, st('w.why.badPhone'));
      const why = err instanceof lib.TmwMaintenanceError ? st('w.why.maint')
        : st('w.why.net', { kind: (tmw.lastProblem() || {}).kind || 'network' });
      console.warn(`[TOPUP] ${user.tag}: ${tmw.mask(err.message)}`);
      // the voucher is not lost: staff receive it by hand and confirm with a button
      return toStaff(interaction, r.id, why);
    }
    if (!res || !res.success) {
      const c = res && res.code;
      if (c === 'TARGET_USER_REDEEMED' || c === 'INTERNAL_ERROR') {
        return toStaff(interaction, r.id, st(c === 'INTERNAL_ERROR' ? 'w.why.tmwDown' : 'w.why.redeemed'));
      }
      const why = c && I.has(`v.${c}`) ? t(`v.${c}`) : (res && res.message) || t('w.failGeneric');
      db.updateRequest(r.id, { status: 'failed', reason: String(c || 'failed') });
      return interaction.editReply({ content: t('w.fail', { why }) });
    }
    const amount = Math.floor(Number(res.amountBaht ?? (res.amountSatang ? res.amountSatang / 100 : 0)));
    if (!(amount > 0)) return toStaff(interaction, r.id, st('w.why.amount'));

    // closing the request and adding the points happen in one save
    let tx;
    try {
      ({ tx } = db.finishRedeem(r.id, amount, st('w.note.voucher')));
    } catch (err) {
      return paidNotCredited(interaction, r, amount, err);
    }
    creditLog(interaction.client, user.id, amount, st('w.note.voucher'), tx);
    console.log(`[TOPUP] ${user.tag} +${amount} -> ${tx.balanceAfter}`);
    return interaction.editReply({
      embeds: [T.embed(T.COLORS.ok).setTitle(t('w.okTitle'))
        .setDescription(t('w.okBody', { pts: T.pts(amount, t.lang), balance: T.pts(tx.balanceAfter, t.lang), tx: tx.id }))]
    });
  } finally {
    busy.delete(user.id);
  }
}

function queuedText(t, id, reason) {
  return [t('w.queued', { id }), reason ? t('w.queuedWhy', { why: reason }) : null, t('w.queuedEnd')].filter(Boolean).join('\n');
}

// manual mode, or auto mode that never reached TrueMoney: nothing was redeemed yet
async function queueVoucher(interaction, code, reason) {
  const t = I.tr(interaction);
  const r = db.createRequest({
    userId: interaction.user.id, method: 'truemoney', voucher: code, link: voucherLink(code), amount: null, reason: reason || null
  });
  const msg = await postReview(interaction.client, r).catch(err => { console.warn('[REVIEW]', err.message); return null; });
  if (!msg) {
    db.updateRequest(r.id, { status: 'failed' });
    return interaction.editReply({ content: t('w.noReviewRoom') });
  }
  return interaction.editReply({ content: queuedText(t, r.id, reason) });
}

// TrueMoney paid, but the request changed meanwhile (a restore, or staff tools): the money is in the shop's wallet,
// so staff get it with the paid amount. A request staff already approved or rejected is left as it is (no second credit).
async function paidNotCredited(interaction, r, amount, err) {
  const t = I.tr(interaction);
  const user = interaction.user;
  console.error(`[TOPUP] ${user.tag} ${r.id}: TrueMoney paid ${amount} baht, but the points could not be added automatically (${err.message})`);
  S.error(st('w.log.paidTitle'), st('w.log.paidDesc', { id: user.id, req: r.id, amount: baht(amount), err: err.message }));
  const why = st('w.why.paid', { amount: baht(amount) });
  const cur = db.getRequest(r.id);
  if (!cur) {
    const fresh = db.createRequest({ userId: user.id, method: 'truemoney', voucher: r.voucher, link: r.link, amount, reason: why });
    return toStaff(interaction, fresh.id, why, { amount });
  }
  if (cur.status === 'redeeming' || cur.status === 'pending') return toStaff(interaction, cur.id, why, { amount });
  return interaction.editReply({ content: queuedText(t, cur.id, null) });
}

// auto mode after TrueMoney was asked: the money may already be in the shop's wallet,
// so the request stays pending for staff even when the review room can't be reached
async function toStaff(interaction, id, reason, extra = {}) {
  const t = I.tr(interaction);
  const r = db.updateRequest(id, { ...extra, status: 'pending', reason: reason || null });
  const msg = await postReview(interaction.client, r).catch(err => { console.warn('[REVIEW]', err.message); return null; });
  if (!msg) unposted([id]);
  return interaction.editReply({ content: queuedText(t, id, reason) });
}

// pending requests that are not in the review room yet: repostUnreviewed() tries again every hour
function unposted(ids) {
  console.warn(`[TOPUP] ${ids.join(', ')} wait for staff review, but could not be posted to the review channel; the bot retries every hour`);
  S.warn(st('w.log.unpostedTitle'), st('w.log.unpostedDesc', { ids: ids.map(x => `\`${x}\``).join(', ') }), `unposted:${ids.join(',')}`);
}

// Pending requests whose review message never went out (no room, or Discord was down) are posted again,
// so staff get the approve / reject buttons. Runs on start and every hour. Returns how many were posted.
async function repostUnreviewed(client) {
  const missing = Object.values(db.raw().requests).filter(r => r.status === 'pending' && !r.review).map(r => ({ ...r }));
  const still = [];
  for (const r of missing) {
    const msg = await postReview(client, r).catch(err => { console.warn('[REVIEW]', err.message); return null; });
    if (!msg) still.push(r.id);
  }
  if (still.length) unposted(still);
  return missing.length - still.length;
}

// On start: vouchers left 'redeeming' by a crash go to staff, who check the TrueMoney app before confirming.
// `ids` = requests that were already 'redeeming' before the bot logged in (index.js reads them first),
// so a voucher a customer sends right after the restart is left to finish normally.
async function recoverRedeeming(client, ids = []) {
  const wanted = new Set(ids);
  const list = db.redeemingRequests().filter(r => wanted.has(r.id));
  const dt = I.tr(sl());
  for (const old of list) {
    const r = db.updateRequest(old.id, { status: 'pending', reason: st('w.why.crash') });
    const msg = await postReview(client, r).catch(err => { console.warn('[REVIEW]', err.message); return null; });
    if (!msg) unposted([r.id]);
    await dmUser(client, r.userId, T.embed(T.COLORS.warn).setTitle(dt('w.dmRecoveredTitle')).setDescription(dt('w.dmRecovered', { id: r.id })));
  }
  if (list.length) console.warn(`[TOPUP] Found ${list.length} voucher(s) left half-done by a crash; sent to staff for review`);
  return list.length;
}

// ---------- bank / PromptPay ----------
// guild = the shop's server (in a DM, interaction.guild is empty)
async function bankView(interaction, guild = interaction.guild) {
  const t = I.tr(interaction);
  const methods = db.getSettings().payMethods || [];
  if (!methods.length) {
    return interaction.reply({ content: t('w.noMethods'), flags: T.EPHEMERAL });
  }
  await interaction.deferReply({ flags: T.EPHEMERAL });
  const embeds = [];
  for (const m of methods.slice(0, 5)) {
    const e = T.embed().setTitle(m.name.slice(0, 256));
    if (m.detail) e.setDescription(await TPL.emojify(m.detail, guild));
    const url = await T.storedUrl(interaction.client, m.file);
    if (url) e.setImage(url);
    embeds.push(e);
  }
  embeds.push(T.embed(T.COLORS.berry).setDescription(t('w.bankHow')));
  return interaction.editReply({
    embeds,
    components: [new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId('slip:open').setLabel(t('w.btn.slip')).setStyle(ButtonStyle.Success))]
  });
}

// ---------- sending a slip: the แจ้งสลิป button (pop-up) or the /แจ้งสลิป command ----------
const SLIP_AMOUNTS = [20, 50, 100, 150, 200, 300, 500, 1000];

// pick a usual amount or type another, attach the slip picture, pick where it was paid (when the shop lists any)
function slipModal(lang = 'th') {
  const t = I.tr(lang);
  const methods = (db.getSettings().payMethods || []).slice(0, 25);
  const fields = [
    new LabelBuilder().setLabel(t('w.slipPick')).setStringSelectMenuComponent(
      new StringSelectMenuBuilder().setCustomId('amount_pick').setPlaceholder(t('w.slipPickPh')).setRequired(false)
        .addOptions(SLIP_AMOUNTS.map(n => ({ label: t('w.baht', { n: baht(n) }), value: String(n) })))),
    new LabelBuilder().setLabel(t('w.slipOther')).setTextInputComponent(
      new TextInputBuilder().setCustomId('amount_other').setStyle(TextInputStyle.Short).setRequired(false).setMaxLength(9)),
    new LabelBuilder().setLabel(t('w.slipFile')).setFileUploadComponent(
      new FileUploadBuilder().setCustomId('slip').setMinValues(1).setMaxValues(1).setRequired(true))
  ];
  if (methods.length) {
    fields.push(new LabelBuilder().setLabel(t('w.slipVia')).setStringSelectMenuComponent(
      new StringSelectMenuBuilder().setCustomId('via').setPlaceholder(t('w.slipViaPh')).setRequired(false)
        .addOptions(methods.map(m => ({ label: m.name.slice(0, 100), value: m.name.slice(0, 100) })))));
  }
  return new ModalBuilder().setCustomId('slip:modal').setTitle(t('w.slipTitle')).addLabelComponents(...fields);
}

async function slipFromModal(interaction) {
  const t = I.tr(interaction);
  const f = interaction.fields;
  const read = fn => { try { return fn(); } catch { return null; } };
  // a typed amount wins over the picked one
  const typed = String(read(() => f.getTextInputValue('amount_other')) || '').replace(/[,\s]/g, '');
  const picked = (read(() => f.getStringSelectValues('amount_pick')) || [])[0];
  const raw = typed || picked || '';
  const amount = /^\d+$/.test(raw) ? Number(raw) : NaN;
  if (!Number.isSafeInteger(amount) || amount < 1 || amount > MAX_TOPUP) {
    return interaction.reply({ content: t('w.slipNoAmount', { max: baht(MAX_TOPUP) }), flags: T.EPHEMERAL });
  }
  const files = read(() => f.getUploadedFiles('slip'));
  const att = files ? files.values().next().value : null;
  if (!att) return interaction.reply({ content: t('w.slipType'), flags: T.EPHEMERAL });
  const via = String((read(() => f.getStringSelectValues('via')) || [])[0] || '').slice(0, 80) || null;
  return submitSlip(interaction, { amount, att, via });
}

async function slip(interaction) {
  const o = interaction.options;
  return submitSlip(interaction, {
    amount: o.getInteger('จำนวน'), att: o.getAttachment('สลิป'), via: (o.getString('ช่องทาง') || '').slice(0, 80) || null
  });
}

async function submitSlip(interaction, { amount, att, via }) {
  const t = I.tr(interaction);
  if (!T.isImageAtt(att)) return interaction.reply({ content: t('w.slipType'), flags: T.EPHEMERAL });
  if (att.size > 8 * T.MB) return interaction.reply({ content: t('w.slipBig'), flags: T.EPHEMERAL });
  if (db.pendingRequestsOf(interaction.user.id).length >= MAX_PENDING) {
    return interaction.reply({ content: t('w.tooMany', { n: MAX_PENDING }), flags: T.EPHEMERAL });
  }
  await interaction.deferReply({ flags: T.EPHEMERAL });
  // the bot keeps the image's fingerprint, so the same slip file can't be sent twice
  let buf;
  try {
    const res = await fetch(att.url, { signal: AbortSignal.timeout(20000) });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    buf = Buffer.from(await res.arrayBuffer());
    if (buf.length > 8 * T.MB) throw new Error('too big');
  } catch (err) {
    console.warn('[SLIP] download:', err.message);
    return interaction.editReply(t('w.slipFetch'));
  }
  const slipHash = crypto.createHash('sha256').update(buf).digest('hex');
  const seen = db.slipSeen(slipHash);
  if (seen) {
    S.warn(st('w.log.dupTitle'), st('w.log.dupDesc', { id: interaction.user.id, req: seen.id, owner: seen.userId }), `slipdup:${interaction.user.id}`);
    return interaction.editReply(t('w.slipDup', { id: seen.id }));
  }
  // checked again after the download: several slips sent at once all passed the first check
  if (db.pendingRequestsOf(interaction.user.id).length >= MAX_PENDING) {
    return interaction.editReply(t('w.tooMany', { n: MAX_PENDING }));
  }
  const r = db.createRequest({ userId: interaction.user.id, method: 'bank', amount, via, slipHash });
  const name = `slip-${r.id}${T.extOf(att.name) || '.png'}`;
  const msg = await postReview(interaction.client, r, [new AttachmentBuilder(buf, { name })], name)
    .catch(err => { console.warn('[REVIEW]', err.message); return null; });
  if (!msg) {
    db.updateRequest(r.id, { status: 'failed' });
    return interaction.editReply(t('w.slipNoRoom'));
  }
  return interaction.editReply(t('w.slipSent', { id: r.id, pts: T.pts(amount, t.lang) }));
}

// ---------- staff approval queue (shop language: it sits in a staff room) ----------
function reviewEmbed(r) {
  const L = sl();
  const color = r.status === 'approved' ? T.COLORS.ok : r.status === 'rejected' ? T.COLORS.bad : T.COLORS.warn;
  const status = I.has(`rq.${r.status}`) ? st(`rq.${r.status}`) : r.status;
  const e = T.embed(color).setTitle(st('rq.title', { id: r.id, status }))
    .addFields(
      { name: st('rq.customer'), value: `<@${r.userId}>`, inline: true },
      { name: st('rq.method'), value: `${methodLabel(r.method, L)}${r.via ? ` · ${r.via}` : ''}`, inline: true },
      { name: st('rq.amount'), value: r.amount ? st('w.baht', { n: baht(r.amount) }) : st('rq.seeGift'), inline: true }
    )
    .setTimestamp(new Date(r.createdAt));
  const lines = [];
  if (r.method === 'truemoney') lines.push(st('rq.giftLink', { link: r.link }), st('rq.howGift'));
  else lines.push(st('rq.howBank'));
  if (r.reason) lines.push(st('rq.why', { why: r.reason }));
  if (r.status === 'approved') lines.push(st('rq.doneOk', { pts: T.pts(r.approvedAmount, L), by: r.by, tx: r.tx }));
  if (r.status === 'rejected') lines.push(st('rq.doneNo', { by: r.by, why: r.rejectReason || '-' }));
  e.setDescription(lines.join('\n'));
  return e;
}

function reviewRows(r) {
  if (r.status !== 'pending') return [];
  return [new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId(`rq:ok:${r.id}`).setLabel(st('rq.btnOk')).setStyle(ButtonStyle.Success),
    new ButtonBuilder().setCustomId(`rq:no:${r.id}`).setLabel(st('rq.btnNo')).setStyle(ButtonStyle.Danger)
  )];
}

// posted in the review room of the server the request came from (old requests: the main server)
function postReview(client, r, files = [], imageName = null) {
  return context.run(r.guildId || context.guildId() || db.mainGuildId(), () => postReviewHere(client, r, files, imageName));
}
async function postReviewHere(client, r, files, imageName) {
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
  const t = I.tr(interaction);
  const r = db.getRequest(id);
  if (!r || r.status !== 'pending') return interaction.reply({ content: t('rq.handled'), flags: T.EPHEMERAL });
  if (r.userId === interaction.user.id && !P.isOwner(interaction)) {
    return interaction.reply({ content: t('rq.own'), flags: T.EPHEMERAL });
  }
  if (action === 'ok') {
    const input = new TextInputBuilder().setCustomId('amount')
      .setLabel(t('rq.amountLabel')).setStyle(TextInputStyle.Short).setRequired(true).setMaxLength(9);
    if (r.amount) input.setValue(String(r.amount));
    return interaction.showModal(new ModalBuilder().setCustomId(`rq:okm:${id}`).setTitle(t('rq.okTitle', { id })).addComponents(
      new ActionRowBuilder().addComponents(input)));
  }
  return interaction.showModal(new ModalBuilder().setCustomId(`rq:nom:${id}`).setTitle(t('rq.noTitle', { id })).addComponents(
    new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('reason')
      .setLabel(t('rq.reasonLabel')).setStyle(TextInputStyle.Short).setRequired(true).setMaxLength(200)
      .setPlaceholder(t('rq.reasonPh')))));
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
  const t = I.tr(interaction);
  const r = db.getRequest(id);
  if (!r || r.status !== 'pending') return interaction.reply({ content: t('rq.handled'), flags: T.EPHEMERAL });
  // the member never clicked here, so their DM uses the shop language
  const dmT = I.tr(sl());

  if (action === 'okm') {
    const amount = parseInt(String(interaction.fields.getTextInputValue('amount')).replace(/[,\s]/g, ''), 10);
    if (!Number.isInteger(amount) || amount < 1 || amount > MAX_TOPUP) {
      return interaction.reply({ content: t('rq.badAmount', { max: baht(MAX_TOPUP) }), flags: T.EPHEMERAL });
    }
    const cap = db.getSettings().moneyCap;
    if (!P.isOwner(interaction) && amount > cap) {
      return interaction.reply({ content: t('rq.overCap', { cap: T.pts(cap, t.lang) }), flags: T.EPHEMERAL });
    }
    // closing the request and adding the points happen in one save, so it can't be approved twice
    let tx, done;
    try {
      ({ tx, request: done } = db.approveRequest(id, interaction.user.id, amount, st('rq.note', { method: methodLabel(r.method, sl()), id })));
    } catch (err) {
      if (err.message === 'NOT_PENDING') return interaction.reply({ content: t('rq.handled'), flags: T.EPHEMERAL });
      throw err;
    }
    T.sendLog(interaction.client, T.embed(T.COLORS.ok).setTitle(st('w.log.in'))
      .setDescription(st('rq.logIn', { id: r.userId, amount: baht(amount), method: methodLabel(r.method, sl()), req: id, by: interaction.user.id, balance: T.pts(tx.balanceAfter, sl()), tx: tx.id })).setTimestamp());
    if (interaction.isFromMessage()) await interaction.update(await rebuildReview(interaction, done));
    else await interaction.reply({ content: t('rq.okDone', { id }), flags: T.EPHEMERAL });
    const dm = await dmUser(interaction.client, r.userId, T.embed(T.COLORS.ok).setTitle(dmT('w.okTitle'))
      .setDescription(dmT('rq.dmOk', { id, pts: T.pts(amount, dmT.lang), balance: T.pts(tx.balanceAfter, dmT.lang), tx: tx.id })));
    if (!dm) await interaction.followUp({ content: t('rq.noDm'), flags: T.EPHEMERAL });
    return;
  }

  const reason = interaction.fields.getTextInputValue('reason').trim().slice(0, 200);
  const done = db.updateRequest(id, { status: 'rejected', by: interaction.user.id, rejectReason: reason, doneAt: new Date().toISOString() });
  if (interaction.isFromMessage()) await interaction.update(await rebuildReview(interaction, done));
  else await interaction.reply({ content: t('rq.noDone', { id }), flags: T.EPHEMERAL });
  T.sendLog(interaction.client, st('rq.logNo', { by: interaction.user.id, id, user: r.userId, why: reason }));
  await dmUser(interaction.client, r.userId, T.embed(T.COLORS.bad).setTitle(dmT('rq.dmNoTitle'))
    .setDescription(dmT('rq.dmNo', { id, method: methodLabel(r.method, dmT.lang), why: reason })));
}

// ---------- staff: /เงิน ----------
// add or deduct a member's points for a staff member (/เงิน เพิ่ม|หัก and the control panel): the same checks and log.
// target = { id, bot }. Returns { error } or { tx, done } (the text to show).
function staffChange(client, { by, owner, target, amount, adding, reason = '', asDeposit = false, lang }) {
  const L = lang;
  const t = (k, v) => I.t(k, v, L);
  if (target.bot) return { error: t('m.noBot') };
  const cap = db.getSettings().moneyCap;
  if (!owner) {
    if (amount > cap) return { error: t('m.overCap', { cap: T.pts(cap, L) }) };
    if (target.id === by) return { error: t('m.self') };
  }
  let tx;
  try {
    tx = db.changePoints(target.id, adding ? amount : -amount,
      asDeposit ? 'topup' : (adding ? 'admin_add' : 'admin_remove'),
      { note: reason || (asDeposit ? st('m.staffTopup') : ''), by });
  } catch (err) {
    if (err.message === 'INSUFFICIENT_FUNDS') return { error: t('m.poor', { id: target.id, have: T.pts(err.current, L) }) };
    throw err;
  }
  const logVars = { by, pts: T.pts(amount, sl()), id: target.id, dep: asDeposit ? st('m.asDeposit') : '', why: reason || '-', balance: T.pts(tx.balanceAfter, sl()), tx: tx.id };
  T.sendLog(client, T.embed(T.COLORS.berry).setTitle(st(adding ? 'm.logAdd' : 'm.logRemove'))
    .setDescription(st(adding ? 'm.logAddDesc' : 'm.logRemoveDesc', logVars)).setTimestamp());
  return { tx, done: t(adding ? 'm.added' : 'm.removed', { pts: T.pts(amount, L), id: target.id, balance: T.pts(tx.balanceAfter, L) }) };
}

async function adminMoney(interaction) {
  const t = I.tr(interaction);
  const L = t.lang;
  const sub = interaction.options.getSubcommand();
  const target = interaction.options.getUser('สมาชิก');

  if (sub === 'เช็ค') {
    return interaction.reply({ embeds: [balanceEmbed(target, { forAdmin: true, lang: L })], flags: T.EPHEMERAL });
  }

  if (sub === 'เพิ่ม' || sub === 'หัก') {
    const adding = sub === 'เพิ่ม';
    const amount = interaction.options.getInteger('จำนวน');
    const reason = interaction.options.getString('เหตุผล') || '';
    const asDeposit = adding && interaction.options.getBoolean('นับเป็นยอดเติม') === true;
    const r = staffChange(interaction.client, { by: interaction.user.id, owner: P.isOwner(interaction), target, amount, adding, reason, asDeposit, lang: L });
    return interaction.reply({ content: r.error || r.done, flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
  }

  if (sub === 'ตรวจสอบ') {
    const type = interaction.options.getString('ประเภท');
    const limit = interaction.options.getInteger('จำนวนรายการ') || 15;
    const rows = db.getLedger({ type, limit });
    const e = T.embed(T.COLORS.berry).setTitle(type ? t('m.auditType', { type: T.txLabel(type, L) }) : t('m.auditAll'))
      .setDescription(rows.length ? rows.map(r => `${T.ledgerLine(r, true, L)}${r.by ? t('m.by', { id: r.by }) : ''} · \`${r.id}\``).join('\n').slice(0, 4000) : t('m.noRows'));
    return interaction.reply({ embeds: [e], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
  }

  if (sub === 'คำขอ') {
    const pending = Object.values(db.raw().requests).filter(r => r.status === 'pending').slice(-20);
    const e = T.embed(T.COLORS.berry).setTitle(t('m.reqTitle', { n: pending.length }))
      .setDescription(pending.length ? pending.map(r => {
        const link = r.review ? `https://discord.com/channels/${interaction.guildId}/${r.review.channelId}/${r.review.messageId}` : '';
        return `\`${r.id}\` <@${r.userId}> · ${methodLabel(r.method, L)} · ${r.amount ? t('w.baht', { n: r.amount }) : t('m.reqGift')} · ${T.thaiDate(r.createdAt, L)} ${link}`;
      }).join('\n').slice(0, 4000) : t('m.reqNone'));
    return interaction.reply({ embeds: [e], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
  }

  if (sub === 'อันดับ') {
    const top = Object.entries(db.raw().wallets).sort((a, b) => b[1].points - a[1].points).slice(0, 15);
    const total = Object.values(db.raw().wallets).reduce((s, w) => s + w.points, 0);
    const e = T.embed(T.COLORS.berry).setTitle(t('m.topTitle'))
      .setDescription(
        t('m.topTotal', { pts: T.pts(total, L) }) +
        (top.length ? top.map(([id, w], i) => `\`${String(i + 1).padStart(2)}\` <@${id}> · ${T.pts(w.points, L)}`).join('\n') : t('m.topNone'))
      );
    return interaction.reply({ embeds: [e], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
  }
}

module.exports = {
  balanceEmbed, topupEmbed, topupButtons, topupView, topupModal, redeem, recoverRedeeming, repostUnreviewed, bankView, slip,
  slipModal, slipFromModal,
  reviewButton, reviewModal, adminMoney, staffChange
};
