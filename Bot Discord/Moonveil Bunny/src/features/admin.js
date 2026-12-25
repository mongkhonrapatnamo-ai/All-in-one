// Admin tools: /ยอดขาย, /ตั้งค่า, /สำรองข้อมูล (+ daily automatic backup)
const { AttachmentBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle } = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');
const P = require('../perms.js');
const I = require('../i18n.js');
const vault = require('../vault.js');
const { ROOM_KEYS } = require('./rooms.js');
const storefront = require('./storefront.js');

const st = (k, v) => I.t(k, v, I.shopLang());
const num = n => Number(n || 0).toLocaleString('en-US');

// ---------- /ยอดขาย ----------
function rangeStart(range) {
  // Bangkok is UTC+7 with no daylight saving
  const now = new Date(Date.now() + 7 * 3600e3);
  const y = now.getUTCFullYear(), m = now.getUTCMonth(), d = now.getUTCDate();
  const bkkMidnight = (yy, mm, dd) => new Date(Date.UTC(yy, mm, dd) - 7 * 3600e3).toISOString();
  if (range === 'today') return { since: bkkMidnight(y, m, d), key: 'today' };
  if (range === 'week') return { since: new Date(Date.now() - 7 * 86400e3).toISOString(), key: 'week' };
  if (range === 'month') return { since: bkkMidnight(y, m, 1), key: 'month' };
  return { since: null, key: 'all' };
}

function salesReport(range = 'today', lang = 'th') {
  const tt = (k, v) => I.t(k, v, lang);
  const { since, key } = rangeStart(range);
  const ledger = db.ledgerSince(since);
  const sum = type => ledger.filter(e => e.type === type).reduce((s, e) => s + Math.abs(e.amount), 0);
  const count = type => ledger.filter(e => e.type === type).length;
  const purchases = db.purchasesSince(since);
  const byProduct = {};
  for (const p of purchases) {
    byProduct[p.productId] = byProduct[p.productId] || { n: 0, pts: 0 };
    byProduct[p.productId].n++; byProduct[p.productId].pts += p.price;
  }
  const top = Object.entries(byProduct).sort((a, b) => b[1].pts - a[1].pts).slice(0, 5)
    .map(([id, v], i) => {
      const p = db.getProduct(id);
      return tt('sa.topLine', { n: i + 1, name: p ? p.name : id, sold: v.n, pts: T.pts(v.pts, lang) });
    });
  const buyers = new Set(purchases.map(p => p.userId)).size;
  return T.embed(T.COLORS.berry).setTitle(tt('sa.title', { label: tt('sa.range.' + key) }))
    .addFields(
      { name: tt('sa.fTopup'), value: tt('sa.vTopup', { baht: num(sum('topup')), n: count('topup') }), inline: true },
      { name: tt('sa.fSales'), value: tt('sa.vSales', { pts: T.pts(sum('purchase'), lang), n: purchases.length, buyers }), inline: true },
      { name: tt('sa.fTickets'), value: tt('sa.vTickets', { pts: T.pts(sum('ticket'), lang), n: count('ticket') }), inline: true },
      { name: tt('sa.fOrders'), value: tt('sa.vOrders', { pts: T.pts(sum('addon_order') - sum('refund'), lang), n: count('addon_order'), refunds: count('refund') }), inline: true },
      { name: tt('sa.fAdmin'), value: tt('sa.vAdmin', { add: num(sum('admin_add')), remove: num(sum('admin_remove')) }), inline: true },
      { name: tt('sa.fTop'), value: top.length ? top.join('\n') : tt('sa.none') }
    )
    .setTimestamp();
}

// ---------- /ตั้งค่า ----------
function settingsEmbed(lang = 'th') {
  const tt = (k, v) => I.t(k, v, lang);
  const s = db.getSettings();
  const notSet = tt('se.notSet');
  const ch = id => (id ? `<#${id}>` : notSet);
  const phone = String(process.env.TRUEMONEY_PHONE || '').replace(/[^0-9]/g, '');
  const roles = Object.keys(s.staffRoles || {});
  return T.embed(T.COLORS.berry).setTitle(tt('se.title'))
    .addFields(
      { name: tt('se.fRoles'), value: roles.length ? `${roles.map(r => `<@&${r}>`).join(' ')}${tt('se.rolesMore')}` : tt('se.rolesNone'), inline: false },
      { name: tt('se.fAlert'), value: ch(s.logChannelId), inline: true },
      { name: tt('se.fSyslog'), value: s.systemLogChannelId ? `<#${s.systemLogChannelId}>` : (s.logChannelId ? tt('se.useAlert') : notSet), inline: true },
      { name: tt('se.fStorage'), value: ch(s.storageChannelId), inline: true },
      { name: tt('se.fBackup'), value: ch(s.backupChannelId), inline: true },
      { name: tt('se.fReview'), value: s.reviewChannelId ? `<#${s.reviewChannelId}>` : (s.logChannelId ? tt('se.useAlert') : notSet), inline: true },
      { name: tt('se.fQueue'), value: s.orderChannelId ? `<#${s.orderChannelId}>` : (s.reviewChannelId || s.logChannelId ? tt('se.useReview') : notSet), inline: true },
      { name: tt('se.fFront'), value: ch(s.storefront && s.storefront.channelId), inline: true },
      { name: tt('se.fCmd'), value: ch(s.commandChannelId), inline: true },
      { name: tt('se.fMode'), value: tt(s.topupMode === 'auto' ? 'se.modeAuto' : 'se.modeManual'), inline: true },
      { name: tt('se.fPay'), value: tt('se.vPay', { n: (s.payMethods || []).length }), inline: true },
      { name: tt('se.fPhone'), value: phone.length === 10 ? tt('se.phoneSet', { last4: phone.slice(-4) }) : tt('se.phoneNone'), inline: false }
    )
    .setDescription(tt('se.desc'));
}

async function settings(interaction) {
  const tt = I.tr(interaction);
  const o = interaction.options;
  const patch = {};
  const mode = o.getString('โหมดเติมซอง');
  if (mode) patch.topupMode = mode === 'auto' ? 'auto' : 'manual';
  for (const [opt, key] of [['ห้องแจ้งเตือน', 'logChannelId'], ['ห้องlogระบบ', 'systemLogChannelId'], ['ห้องเก็บไฟล์', 'storageChannelId'], ['ห้องสำรองข้อมูล', 'backupChannelId'], ['ห้องตรวจเงิน', 'reviewChannelId'], ['ห้องคิวงาน', 'orderChannelId']]) {
    const ch = o.getChannel(opt);
    if (!ch) continue;
    const perms = ch.permissionsFor(interaction.guild.members.me);
    if (!perms || !perms.has(['ViewChannel', 'SendMessages', 'AttachFiles', 'ReadMessageHistory'])) {
      return interaction.reply({ content: tt('se.noPerm', { ch: ch.id }), flags: T.EPHEMERAL });
    }
    patch[key] = ch.id;
  }
  // the storefront: the bot posts the shop panel there and looks after it (storefront.js)
  const front = o.getChannel('ห้องหน้าร้าน');
  const unlinkFront = o.getBoolean('ยกเลิกหน้าร้าน') === true;
  if (front && !unlinkFront) {
    const perms = front.permissionsFor(interaction.guild.members.me);
    if (!perms || !perms.has(['ViewChannel', 'SendMessages', 'EmbedLinks', 'AttachFiles', 'ReadMessageHistory'])) {
      return interaction.reply({ content: tt('se.noPerm', { ch: front.id }), flags: T.EPHEMERAL });
    }
  }
  const changed = Object.keys(patch);
  if (changed.length) db.updateSettings(patch);
  const notes = [];
  if (unlinkFront) {
    storefront.unlink();
    changed.push('storefront');
    notes.push(tt('sf.unlinked'));
  } else if (front) {
    await interaction.deferReply({ flags: T.EPHEMERAL });
    const r = await storefront.link(interaction.client, interaction.guild, front);
    changed.push('storefront');
    notes.push(r.url ? tt('sf.linked', { ch: front.id, url: r.url }) : tt('sf.linkFail', { ch: front.id }));
  }
  if (changed.length) {
    T.sendLog(interaction.client, st('se.log', { id: interaction.user.id, keys: changed.join(', ') }));
    notes.unshift(tt('se.saved'));
  }
  const answer = { content: notes.length ? notes.join('\n') : undefined, embeds: [settingsEmbed(tt.lang)], flags: T.EPHEMERAL };
  return interaction.deferred ? interaction.editReply(answer) : interaction.reply(answer);
}

// ---------- backups ----------
// sealed with DATA_KEY: anyone who can see the backup room still can't read balances or voucher links
function backupFile() {
  const stamp = new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 16).replace(/[:T]/g, '-');
  return new AttachmentBuilder(Buffer.from(vault.seal(JSON.stringify(db.raw())), 'utf8'), { name: `moonveil-backup-${stamp}.sealed.json` });
}

// A backup file's text -> data. Reads sealed files and old plain-text ones.
// Throws WRONG_KEY (sealed with another DATA_KEY) or BAD (not a backup of this shop).
function parseBackup(text) {
  let parsed;
  try {
    parsed = JSON.parse(vault.isSealed(text) ? vault.open(text) : text);
  } catch (err) {
    throw new Error(err.message === 'WRONG_KEY_OR_DAMAGED' ? 'WRONG_KEY' : 'BAD');
  }
  if (!parsed || typeof parsed.wallets !== 'object' || !Array.isArray(parsed.ledger)) throw new Error('BAD');
  return parsed;
}

// The backup message itself is in the shop language. On failure `whyKey` lets the caller answer in its own language.
// Backups hold the whole shop, so they only ever go to the main server's backup room.
async function sendBackup(client, reason = null) {
  const { backupChannelId } = db.getSettings(db.mainGuildId());
  if (!backupChannelId) return { ok: false, whyKey: 'bk.noChannel', why: st('bk.noChannel') };
  const ch = await client.channels.fetch(backupChannelId).catch(() => null);
  if (!ch) return { ok: false, whyKey: 'bk.chGone', why: st('bk.chGone') };
  const d = db.raw();
  const total = Object.values(d.wallets).reduce((s, w) => s + w.points, 0);
  await ch.send({
    content: st('bk.msg', {
      reason: reason || st('bk.reasonDaily'), members: Object.keys(d.wallets).length,
      pts: T.pts(total, I.shopLang()), products: Object.keys(d.products).length
    }) + '\n' + st('bk.sealedNote'),
    files: [backupFile()]
  });
  db.updateMeta({ lastBackupAt: new Date().toISOString() });
  return { ok: true, channelId: ch.id };
}

function startDailyBackup(client) {
  const tick = async () => {
    const last = db.getMeta().lastBackupAt;
    if (last && Date.now() - new Date(last).getTime() < 24 * 3600e3) return;
    const r = await sendBackup(client).catch(err => ({ ok: false, why: err.message }));
    if (r.ok) console.log('[BACKUP] Daily backup sent');
  };
  setTimeout(tick, 60e3);
  setInterval(tick, 60 * 60e3).unref();
}

const pendingRestore = new Map(); // userId -> parsed backup

async function backupCommand(interaction) {
  const tt = I.tr(interaction);
  const sub = interaction.options.getSubcommand();
  if (sub === 'ส่งตอนนี้') {
    await interaction.deferReply({ flags: T.EPHEMERAL });
    const r = await sendBackup(interaction.client, st('bk.reasonBy', { name: interaction.user.username }));
    return interaction.editReply(r.ok ? tt('bk.sent', { ch: r.channelId }) : (r.whyKey ? tt(r.whyKey) : r.why));
  }
  // กู้คืน
  const att = interaction.options.getAttachment('ไฟล์');
  if (!/\.(json|sealed)$/i.test(att.name) || att.size > 20 * 1024 * 1024) {
    return interaction.reply({ content: tt('bk.jsonOnly'), flags: T.EPHEMERAL });
  }
  await interaction.deferReply({ flags: T.EPHEMERAL });
  let parsed;
  try {
    const res = await fetch(att.url);
    parsed = parseBackup(await res.text());
  } catch (err) {
    return interaction.editReply(err.message === 'WRONG_KEY' ? tt('bk.wrongKey') : tt('bk.unreadable', { brand: T.brand() }));
  }
  pendingRestore.set(interaction.user.id, parsed);
  setTimeout(() => pendingRestore.delete(interaction.user.id), 5 * 60e3).unref();
  const total = Object.values(parsed.wallets).reduce((s, w) => s + (w.points || 0), 0);
  return interaction.editReply({
    content: tt('bk.confirm', { members: Object.keys(parsed.wallets).length, pts: T.pts(total, tt.lang), products: Object.keys(parsed.products || {}).length }),
    components: [new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId('restore:ok').setLabel(tt('bk.btnRestore')).setStyle(ButtonStyle.Danger),
      new ButtonBuilder().setCustomId('buyno').setLabel(tt('shop.btn.cancel')).setStyle(ButtonStyle.Secondary))]
  });
}

// What a restore brings back: money, products and the shop-wide settings come from the backup.
// Each server keeps the rooms and storefront set on it now (a room not set here comes from the backup),
// and keeps its staff roles when it already has some, and the forum posts the bot made in it (2.7: they are real
// Discord posts; forgetting them would make a second post per category). A backup from before 2.6 has one shared block of
// settings: it is given to every server the bot knows now. The main server stays the same.
const KEEP_IF_SET = [...new Set([...ROOM_KEYS, 'commandChannelId', 'storefront', 'productForumId'])];
function applyRestore(parsed) {
  const nowGuilds = JSON.parse(JSON.stringify(db.raw().guilds || {}));
  const nowMain = db.mainGuildId();
  const split = !!(parsed && parsed.meta && parsed.meta.guildSplit && parsed.guilds && typeof parsed.guilds === 'object');
  const legacy = (parsed && parsed.settings) || {};
  const legacyGuild = Object.fromEntries(db.GUILD_KEYS.filter(k => k in legacy).map(k => [k, legacy[k]]));
  db.replaceAll(parsed);
  const ids = new Set([...Object.keys(nowGuilds), ...(nowMain ? [nowMain] : []), ...(split ? Object.keys(parsed.guilds) : [])]);
  const guilds = {};
  for (const id of ids) {
    const now = nowGuilds[id] || {};
    const g = JSON.parse(JSON.stringify(split ? parsed.guilds[id] || {} : legacyGuild));
    for (const k of KEEP_IF_SET) if (now[k]) g[k] = now[k];
    if (Object.keys(now.staffRoles || {}).length) g.staffRoles = now.staffRoles;
    if (Object.keys(now.forumPosts || {}).length) g.forumPosts = now.forumPosts;
    if ((now.panels || []).length) g.panels = now.panels; // 2.7.5: real Discord messages, kept up to date
    guilds[id] = g;
  }
  db.applyGuildSplit({ guilds, mainGuildId: nowMain || legacy.shopGuildId || null });
}

async function confirmRestore(interaction) {
  const tt = I.tr(interaction);
  if (!P.isOwner(interaction)) return interaction.reply({ content: tt('bk.ownerOnly'), flags: T.EPHEMERAL });
  const parsed = pendingRestore.get(interaction.user.id);
  if (!parsed) return interaction.update({ content: tt('bk.expired'), components: [] });
  await interaction.update({ content: tt('bk.restoring'), components: [] });
  await sendBackup(interaction.client, st('bk.reasonBeforeRestore')).catch(() => {});
  db.snapshot('before-restore');
  applyRestore(parsed);
  pendingRestore.delete(interaction.user.id);
  T.sendLog(interaction.client, st('bk.logRestore', { id: interaction.user.id }));
  return interaction.editReply(tt('bk.restored'));
}

// ---------- /ช่องทางโอน (bank / PromptPay QR codes shown to customers) ----------
const MAX_PAY_METHODS = 5;

// core (slash command and control panel): the same name replaces the old one
async function addPayMethod(client, userId, { name, detail = null, att }) {
  const clean = String(name || '').trim().slice(0, 60);
  if (!clean) return { errorKey: 'pm.notFound', vars: { name: '-' } };
  if (!att || !T.isImageAtt(att)) return { errorKey: 'pm.qrType' };
  if (att.size > 8 * T.MB) return { errorKey: 'pm.qrSize' };
  const list = [...(db.getSettings().payMethods || [])];
  const others = list.filter(m => m.name !== clean);
  if (others.length >= MAX_PAY_METHODS) return { errorKey: 'pm.max' };
  let file;
  try { file = await T.storeAttachment(client, att, st('pm.storeLabel', { name: clean }), userId); }
  catch (err) { return { error: err.message }; }
  // typed in a slash command, "\n" means a new line; in a pop-up the text already has real new lines
  const text = detail ? String(detail).replace(/\\n/g, '\n').trim().slice(0, 500) || null : null;
  db.updateSettings({ payMethods: [...others, { name: clean, detail: text, file }] });
  const replaced = others.length < list.length;
  T.sendLog(client, st(replaced ? 'pm.logEdit' : 'pm.logAdd', { id: userId, name: clean }));
  return { ok: true, replaced, name: clean };
}

function removePayMethod(client, userId, name) {
  const list = [...(db.getSettings().payMethods || [])];
  const next = list.filter(m => m.name !== name);
  if (next.length === list.length) return false;
  db.updateSettings({ payMethods: next });
  T.sendLog(client, st('pm.logRemove', { id: userId, name }));
  return true;
}

function payListEmbed(lang) {
  const tt = (k, v) => I.t(k, v, lang);
  const list = db.getSettings().payMethods || [];
  return T.embed(T.COLORS.berry).setTitle(tt('pm.title', { n: list.length }))
    .setDescription(list.length ? list.map((m, n) => `**${n + 1}. ${m.name}**${m.detail ? `\n-# ${m.detail.split('\n')[0].slice(0, 100)}` : ''}`).join('\n') +
      tt('pm.footer') : tt('pm.empty'));
}

async function payMethods(interaction) {
  const tt = I.tr(interaction);
  const sub = interaction.options.getSubcommand();
  if (sub === 'รายการ') return interaction.reply({ embeds: [payListEmbed(tt.lang)], flags: T.EPHEMERAL });
  if (sub === 'ลบ') {
    const name = interaction.options.getString('ชื่อ');
    if (!removePayMethod(interaction.client, interaction.user.id, name)) return interaction.reply({ content: tt('pm.notFound', { name }), flags: T.EPHEMERAL });
    return interaction.reply({ content: tt('pm.removed', { name }), flags: T.EPHEMERAL });
  }
  // เพิ่ม
  const att = interaction.options.getAttachment('รูปqr');
  if (!T.isImageAtt(att)) return interaction.reply({ content: tt('pm.qrType'), flags: T.EPHEMERAL });
  if (att.size > 8 * T.MB) return interaction.reply({ content: tt('pm.qrSize'), flags: T.EPHEMERAL });
  await interaction.deferReply({ flags: T.EPHEMERAL });
  const r = await addPayMethod(interaction.client, interaction.user.id, {
    name: interaction.options.getString('ชื่อ'), detail: interaction.options.getString('รายละเอียด'), att
  });
  if (!r.ok) return interaction.editReply(r.errorKey ? tt(r.errorKey, r.vars || undefined) : r.error);
  return interaction.editReply(tt('pm.saved', { name: r.name }));
}

// ---------- one room at a time (control panel) ----------
const ROOM_NEEDS = ['ViewChannel', 'SendMessages', 'AttachFiles', 'ReadMessageHistory'];
const SETTABLE_ROOMS = [...new Set([...ROOM_KEYS, 'commandChannelId', 'storefront', 'productForumId'])];

// key = a room setting or 'storefront'; channel = null clears it. The bot must be able to write there.
async function setRoom(client, guild, key, channel) {
  if (!SETTABLE_ROOMS.includes(key)) return { errorKey: 'common.error' };
  // 2.7.1: the product forum must be a forum room the bot can post in
  if (key === 'productForumId' && channel) {
    const forum = require('./forum.js');
    if (!forum.isForum(channel)) return { errorKey: 'fo.err.notForum', vars: { ch: channel.id } };
    const perms = channel.permissionsFor(guild.members.me);
    if (!perms || !perms.has(forum.FORUM_PERMS)) return { errorKey: 'se.noPerm', vars: { ch: channel.id } };
  } else if (channel && key === 'storageChannelId' && require('./forum.js').isForum(channel)) {
    // 2.7.3: a forum file room: the bot makes posts and writes files in them
    const perms = channel.permissionsFor(guild.members.me);
    if (!perms || !perms.has([...require('./forum.js').FORUM_PERMS, 'ReadMessageHistory'])) return { errorKey: 'se.noPerm', vars: { ch: channel.id } };
  } else if (channel) {
    const needs = key === 'storefront' ? [...ROOM_NEEDS, 'EmbedLinks'] : ROOM_NEEDS;
    const perms = channel.permissionsFor(guild.members.me);
    if (!perms || !perms.has(needs)) return { errorKey: 'se.noPerm', vars: { ch: channel.id } };
  }
  if (key === 'storefront') {
    if (!channel) { storefront.unlink(guild.id); return { ok: true }; }
    const r = await storefront.link(client, guild, channel);
    return r && r.url ? { ok: true, url: r.url } : { errorKey: 'sf.linkFail', vars: { ch: channel.id } };
  }
  const before = db.getSettings(guild.id)[key] || null;
  db.updateSettings({ [key]: channel ? channel.id : null }, guild.id);
  // a new bot-command room gets the control-panel button (once: picking the same room again posts nothing)
  if (key === 'commandChannelId' && channel && channel.id !== before) {
    const pinned = await require('./rooms.js').postPanelButton(channel, I.shopLang()).catch(() => false);
    return { ok: true, pinFailed: !pinned };
  }
  return { ok: true };
}

// ---------- /ตรวจระบบ ----------
const kindText = (kind, lang) => (I.has(`ck.kind.${kind}`) ? I.t(`ck.kind.${kind}`, null, lang) : null);

// can automatic gift-link redeeming work here? key of the verdict line (pure, tested)
function autoVerdict(phoneOk, test) {
  if (!phoneOk) return 'check.auto.noPhone';
  if (!test || !test.ok) return 'check.auto.noNet';
  return test.code === 'SUCCESS' ? 'check.auto.ok' : 'check.auto.down';
}

async function checkSystem(interaction) {
  await interaction.deferReply({ flags: T.EPHEMERAL });
  const tmw = require('../tmw.js');
  const phone = String(process.env.TRUEMONEY_PHONE || '').replace(/[^0-9]/g, '');
  const d = await tmw.diagnose();
  const s = db.getSettings();
  const lines = [];
  const tt = I.tr(interaction);
  const L = tt.lang;
  lines.push(tt(s.topupMode === 'auto' ? 'check.mode.auto' : 'check.mode.manual'));
  lines.push(tt(autoVerdict(phone.length === 10, d.test)));
  lines.push('');
  lines.push(tt('ck.phone', { v: phone.length === 10 ? tt('ck.phoneOk', { last4: phone.slice(-4) }) : tt('ck.phoneBad') }));
  lines.push(tt('ck.curl', { v: d.curl ? tt('ck.curlYes', { v: d.curl }) : tt('ck.curlNo') }));
  if (d.test.ok) {
    lines.push(tt('ck.testOk', { code: d.test.code }));
    if (d.test.code !== 'SUCCESS') lines.push(tt('ck.tmwDown'));
  } else {
    lines.push(tt('ck.testFail'));
    const k = d.last && d.last.kind;
    lines.push(kindText(k, L) || tt('ck.cause', { err: d.test.error }));
    if (d.last) lines.push(tt('ck.detail', { v: String(d.last.detail || '').slice(0, 200) }));
    lines.push(tt('ck.fix'));
  }
  if (d.last && d.test.ok) lines.push(tt('ck.lastProblem', { at: T.thaiDate(d.last.at, L), v: kindText(d.last.kind, L) || d.last.kind }));
  lines.push('');
  lines.push(tt('ck.review', { v: s.reviewChannelId ? `<#${s.reviewChannelId}>` : s.logChannelId ? tt('ck.useAlert') : tt('ck.reviewNone') }));
  // can the bot really post in every room that is set?
  const me = interaction.guild.members.me;
  const roomChecks = [['se.fAlert', s.logChannelId], ['se.fSyslog', s.systemLogChannelId], ['se.fReview', s.reviewChannelId], ['se.fQueue', s.orderChannelId], ['se.fStorage', s.storageChannelId], ['se.fBackup', s.backupChannelId], ['se.fCmd', s.commandChannelId]];
  const roomProblems = [];
  for (const [labelKey, id] of roomChecks) {
    if (!id) continue;
    const label = tt(labelKey);
    const ch = await interaction.guild.channels.fetch(id).catch(() => null);
    if (!ch) { roomProblems.push(tt('ck.roomGone', { label })); continue; }
    const p = ch.permissionsFor(me);
    if (!p || !p.has(['ViewChannel', 'SendMessages', 'EmbedLinks', 'AttachFiles', 'ReadMessageHistory'])) roomProblems.push(tt('ck.roomNoPerm', { label, ch: id }));
  }
  lines.push(roomProblems.length ? `${tt('ck.roomProblems')}\n${roomProblems.map(x => `• ${x}`).join('\n')}` : tt('ck.roomsOk'));
  lines.push(tt('ck.create', { v: me.permissions.has('ManageChannels') ? tt('ck.createYes') : tt('ck.createNo') }));
  lines.push(tt('ck.queue', { v: s.orderChannelId ? `<#${s.orderChannelId}>` : s.reviewChannelId || s.logChannelId ? tt('ck.useReview') : tt('ck.queueNone') }));
  lines.push(tt('ck.storage', { v: s.storageChannelId ? `<#${s.storageChannelId}>` : tt('se.notSet') }));
  lines.push(tt('ck.pay', { n: (s.payMethods || []).length }));
  const mem = process.memoryUsage();
  lines.push(tt('ck.ram', { mb: (mem.rss / 1048576).toFixed(0), h: (process.uptime() / 3600).toFixed(1) }));
  return interaction.editReply({ embeds: [T.embed(d.test.ok ? T.COLORS.ok : T.COLORS.bad).setTitle(tt('ck.title')).setDescription(lines.join('\n').slice(0, 4096))] });
}

module.exports = {
  autoVerdict, parseBackup, backupFile, applyRestore, salesReport, settings, settingsEmbed, sendBackup, startDailyBackup,
  backupCommand, confirmRestore, payMethods, checkSystem, addPayMethod, removePayMethod, payListEmbed, setRoom, SETTABLE_ROOMS, MAX_PAY_METHODS
};
