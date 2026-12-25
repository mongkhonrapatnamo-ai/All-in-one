// Panels and announcements: /โพสต์แผง, /ประกาศ โพสต์|แก้ไข, /ข้อความ แก้|รีเซ็ต|ลบรูป|ตัวแปร|อีโมจิ
// Text is typed in a pop-up box (multi-line), pictures / GIF / video come from the command's file options.
const {
  ActionRowBuilder, ButtonBuilder, ButtonStyle, ModalBuilder, TextInputBuilder, TextInputStyle,
  AttachmentBuilder, EmbedBuilder
} = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');
const TPL = require('../templates.js');
const P = require('../perms.js');
const guard = require('../guard.js');
const wallet = require('./wallet.js');
const tickets = require('./tickets.js');
const orders = require('./orders.js');
const I = require('../i18n.js');

const st = (k, v) => I.t(k, v, I.shopLang());
const langName = (code, lang) => I.t('lang.' + code, null, lang);
const tplLabel = (kind, lang) => I.t('tpl.' + kind, null, lang);
const pickLang = v => (v === 'en' || v === 'th' ? v : null);

const MAX_FILES_TOTAL = 20 * T.MB;
// the linked storefront panel follows text, picture and emoji changes (loaded late: storefront.js needs this file)
const syncStorefront = client => require('./storefront.js').sync(client);
const PANEL_KINDS = ['shop', 'topup', 'ticket', 'addon'];

// pending pop-ups: userId -> data (the files from the slash command wait here while the text is typed)
const pending = new Map();
function setPending(uid, data) { pending.set(uid, { ...data, exp: Date.now() + 15 * 60e3 }); }
function takePending(uid) {
  const p = pending.get(uid);
  pending.delete(uid);
  return p && p.exp > Date.now() ? p : null;
}

function uploadLimit(guild) {
  const tier = guild ? guild.premiumTier : 0;
  return tier >= 3 ? 100 * T.MB : tier === 2 ? 50 * T.MB : 10 * T.MB;
}

function checkFiles(files, guild, lang = 'th') {
  const limit = Math.min(uploadLimit(guild), 25 * T.MB);
  const big = files.find(a => a.size > limit);
  if (big) return I.t('ct.fileBig', { name: big.name, size: (big.size / T.MB).toFixed(1), limit: limit / T.MB }, lang);
  const total = files.reduce((s, a) => s + a.size, 0);
  if (total > MAX_FILES_TOTAL) return I.t('ct.filesTotal', { total: (total / T.MB).toFixed(1) }, lang);
  return null;
}

function buttonsFor(kind, lang = 'th') {
  const tt = k => I.t(k, null, lang);
  if (kind === 'shop') {
    return [new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId('shop:home').setLabel(tt('ct.btnBrowse')).setStyle(ButtonStyle.Primary),
      new ButtonBuilder().setCustomId('topup:panel').setLabel(tt('shop.btn.topup')).setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('wallet:me').setLabel(tt('shop.btn.balance')).setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('lib:home').setLabel(tt('ct.btnLibrary')).setStyle(ButtonStyle.Secondary))];
  }
  if (kind === 'topup') return wallet.topupButtons(lang);
  if (kind === 'ticket') return tickets.panelRow(lang);
  if (kind === 'addon') return orders.panelRow(lang);
  return [];
}

// the picture on top of a panel: a custom one from /ข้อความ แก้ รูป:, else the logo banner
async function panelImage(client, kind) {
  const ref = (db.getSettings().panelImages || {})[kind];
  if (ref) {
    const url = await T.storedUrl(client, ref);
    if (url) {
      const name = `panel-${kind}${T.extOf(ref.name) || '.png'}`;
      return { file: new AttachmentBuilder(url, { name }), name };
    }
  }
  return { file: T.bannerFile(), name: T.BANNER_NAME };
}

// emoji of a text that were found neither in the server nor in the bot (TPL.emojiReport): '' when all were found
function emojiNote(report, lang = 'th') {
  const missing = report.filter(e => e.source === 'fallback' || e.source === 'none').map(e => `\`:${e.name}:\``);
  return missing.length ? I.t('ct.emojiMissing', { list: missing.join(' ') }, lang) : '';
}

function topupModeText(lang) {
  return I.t(db.getSettings().topupMode === 'auto' ? 'w.mode.auto' : 'w.mode.manual', null, lang);
}

async function panelMessage(client, guild, kind, lang = I.shopLang()) {
  const vars = kind === 'topup' ? { โหมดซอง: topupModeText(lang) } : {};
  const text = await TPL.render(kind, guild, vars, lang);
  const img = await panelImage(client, kind);
  return {
    embeds: [new EmbedBuilder().setColor(T.COLORS.pink).setImage(`attachment://${img.name}`), T.embed().setDescription(text)],
    components: buttonsFor(kind, lang),
    files: [img.file],
    allowedMentions: { parse: [] }
  };
}

// ---------- core actions (slash commands and the control panel) ----------
// sample values for previews of the main texts
function sampleVars(lang) {
  return {
    สินค้า: I.t('ct.sampleProduct', null, lang), รหัส: 'MV-0001', สิทธิ์สินค้า: T.modeLabel('repeat', lang),
    ราคา: T.pts(150, lang), คงเหลือ: T.pts(350, lang), หมวด: T.catLabel('addon', lang),
    รายละเอียด: I.t('ct.sampleDetail', null, lang), เวอร์ชัน: I.t('shop.version', { v: '1.21+' }, lang), เลขรายการ: 'TX000123',
    โหมดซอง: topupModeText(lang)
  };
}

// one of the 7 main texts of this server; null or '' = back to the default
function saveTemplate(client, userId, kind, lang, text) {
  const sl = I.shopLang();
  const clean = text == null ? '' : String(text).replace(/\r\n/g, '\n').trim();
  TPL.set(kind, clean || null, lang);
  syncStorefront(client);
  T.sendLog(client, clean
    ? st('ct.logTplEdit', { id: userId, label: tplLabel(kind, sl), lang: langName(lang, sl), img: '' })
    : st('ct.logReset', { id: userId, label: tplLabel(kind, sl), lang: langName(lang, sl) }));
}

// the picture on top of a panel (shop, top-up, ticket, add-on)
async function setBanner(client, userId, kind, att) {
  if (!TPL.INFO[kind] || !TPL.INFO[kind].panel) return { errorKey: 'ct.imgPanelOnly' };
  if (!att || !T.isImageAtt(att)) return { errorKey: 'ct.imgType' };
  if (att.size > 8 * T.MB) return { errorKey: 'ct.imgSize' };
  try {
    const ref = await T.storeAttachment(client, att, st('ct.storeImg', { label: tplLabel(kind, I.shopLang()) }), userId);
    db.updateSettings({ panelImages: { ...(db.getSettings().panelImages || {}), [kind]: ref } });
  } catch (err) {
    return { error: err.message };
  }
  syncStorefront(client);
  return { ok: true };
}

function removeBanner(client, kind) {
  const imgs = { ...(db.getSettings().panelImages || {}) };
  delete imgs[kind];
  db.updateSettings({ panelImages: imgs });
  syncStorefront(client);
}

async function postPanelTo(client, guild, userId, channel, kind, lang) {
  const perms = channel.permissionsFor(guild.members.me);
  if (!perms || !perms.has(['ViewChannel', 'SendMessages', 'EmbedLinks', 'AttachFiles'])) return { errorKey: 'ct.noPermPanel', vars: { ch: channel.id } };
  const wait = guard.cooldown(`panel:${userId}`, 20e3);
  if (wait) return { errorKey: 'ct.panelTooFast', vars: { s: Math.ceil(wait / 1000) } };
  const payload = await panelMessage(client, guild, kind, lang);
  const msg = await channel.send(payload);
  require('./storefront.js').track(guild.id, channel.id, msg, kind, lang, payload); // 2.7.5: changes with its text and picture
  const sl = I.shopLang();
  T.sendLog(client, st('ct.logPanel', { id: userId, label: tplLabel(kind, sl), lang: langName(lang, sl), ch: channel.id }));
  return { url: msg.url };
}

// ---------- /โพสต์แผง ----------
async function postPanel(i) {
  const tt = I.tr(i);
  const kind = i.options.getString('แผง');
  const lang = pickLang(i.options.getString('ภาษา')) || I.shopLang();
  const channel = i.options.getChannel('ห้อง') || i.channel;
  await i.deferReply({ flags: T.EPHEMERAL });
  const r = await postPanelTo(i.client, i.guild, i.user.id, channel, kind, lang);
  return i.editReply(r.url ? tt('ct.panelPosted', { url: r.url }) : tt(r.errorKey, r.vars));
}

// ---------- /ประกาศ ----------
function annModal(id, title, { heading = '', body = '' } = {}, lang = 'th') {
  const h = new TextInputBuilder().setCustomId('heading').setLabel(I.t('ct.fHeading', null, lang))
    .setStyle(TextInputStyle.Short).setRequired(false).setMaxLength(256);
  const b = new TextInputBuilder().setCustomId('body').setLabel(I.t('ct.fBody', null, lang))
    .setStyle(TextInputStyle.Paragraph).setRequired(true).setMaxLength(4000);
  if (heading) h.setValue(heading.slice(0, 256));
  if (body) b.setValue(body.slice(0, 4000));
  return new ModalBuilder().setCustomId(id).setTitle(title).addComponents(
    new ActionRowBuilder().addComponents(h),
    new ActionRowBuilder().addComponents(b)
  );
}

function filesFromOptions(o) {
  return ['ไฟล์1', 'ไฟล์2', 'ไฟล์3', 'ไฟล์4'].map(n => o.getAttachment(n)).filter(Boolean);
}

// main embed + extra image embeds (gallery), videos and other files as plain attachments
function layoutFiles(main, atts, galleryUrl) {
  const files = [];
  const extra = [];
  let imgIndex = 0;
  atts.forEach((a, n) => {
    const name = `file${n + 1}${T.extOf(a.name) || ''}`;
    files.push(new AttachmentBuilder(a.url, { name }));
    if (T.isImageAtt(a) && imgIndex < 4) {
      if (imgIndex === 0) main.setImage(`attachment://${name}`);
      else extra.push(new EmbedBuilder().setColor(T.COLORS.pink).setURL(galleryUrl).setImage(`attachment://${name}`));
      imgIndex++;
    }
  });
  if (imgIndex > 1) main.setURL(galleryUrl);
  return { files, extra };
}

async function announce(i) {
  const tt = I.tr(i);
  const sub = i.options.getSubcommand();
  const o = i.options;
  const atts = filesFromOptions(o);
  const bad = checkFiles(atts, i.guild, tt.lang);
  if (bad) return i.reply({ content: bad, flags: T.EPHEMERAL });

  if (sub === 'โพสต์') {
    const channel = o.getChannel('ห้อง') || i.channel;
    const perms = channel.permissionsFor(i.guild.members.me);
    if (!perms || !perms.has(['ViewChannel', 'SendMessages', 'EmbedLinks', 'AttachFiles'])) {
      return i.reply({ content: tt('ct.noPermPost', { ch: channel.id }), flags: T.EPHEMERAL });
    }
    const ping = o.getString('แท็ก') || 'none';
    if (ping !== 'none' && !P.can(i, 'mention')) return P.denied(i, 'mention');
    setPending(i.user.id, {
      kind: 'ann', channelId: channel.id, ping, buttons: o.getString('ปุ่ม') || 'none',
      lang: pickLang(o.getString('ภาษา')) || I.shopLang(),
      rights: o.getBoolean('ใส่สิทธิ์ผู้ซื้อ') !== false,
      files: atts.map(a => ({ url: a.url, name: a.name, size: a.size, contentType: a.contentType }))
    });
    return i.showModal(annModal('ann:post', tt('ct.annTitle'), {}, tt.lang));
  }

  // แก้ไข: works for announcements and panels the bot posted
  const m = String(o.getString('ลิงก์') || '').match(/channels\/(\d+)\/(\d+)\/(\d+)/);
  if (!m || m[1] !== i.guildId) return i.reply({ content: tt('ct.needLink'), flags: T.EPHEMERAL });
  const ch = await i.client.channels.fetch(m[2]).catch(() => null);
  const msg = ch && ch.messages ? await ch.messages.fetch(m[3]).catch(() => null) : null;
  if (!msg) return i.reply({ content: tt('ct.msgNotFound'), flags: T.EPHEMERAL });
  if (msg.author.id !== i.client.user.id) return i.reply({ content: tt('ct.notBotMsg'), flags: T.EPHEMERAL });
  const textIndex = Math.max(0, msg.embeds.findIndex(e => e.description));
  const te = msg.embeds[textIndex];
  setPending(i.user.id, {
    kind: 'annedit', channelId: ch.id, messageId: msg.id, textIndex,
    files: atts.map(a => ({ url: a.url, name: a.name, size: a.size, contentType: a.contentType }))
  });
  return i.showModal(annModal('ann:edit', tt('ct.editTitle'), { heading: (te && te.title) || '', body: (te && te.description) || '' }, tt.lang));
}

async function announceModal(i) {
  const tt = I.tr(i);
  const p = takePending(i.user.id);
  if (!p) return i.reply({ content: tt('ct.expired'), flags: T.EPHEMERAL });
  if (!P.can(i, 'panels')) return P.denied(i, 'panels');
  await i.deferReply({ flags: T.EPHEMERAL });
  const heading = i.fields.getTextInputValue('heading').trim();
  let body = i.fields.getTextInputValue('body').trim().replace(/\\n/g, '\n');

  if (p.kind === 'ann') {
    const lang = p.lang || I.shopLang();
    if (p.rights) body += `\n\n**${I.t('ct.rightsHead', null, lang)}**\n${TPL.fill(TPL.get('rights', lang), {})}`;
    const text = (await TPL.emojify(body, i.guild)).slice(0, 4096);
    const main = T.embed().setDescription(text);
    if (heading) main.setTitle(heading.slice(0, 256));
    const ch = await i.client.channels.fetch(p.channelId).catch(() => null);
    if (!ch) return i.editReply(tt('ct.chNotFound'));
    const { files, extra } = layoutFiles(main, p.files, `https://discord.com/channels/${i.guildId}/${ch.id}`);
    const content = p.ping === 'everyone' ? '@everyone' : p.ping === 'here' ? '@here' : undefined;
    const msg = await ch.send({
      content, embeds: [main, ...extra], files,
      components: p.buttons !== 'none' ? buttonsFor(p.buttons, lang) : [],
      allowedMentions: { parse: content ? ['everyone'] : [] }
    });
    T.sendLog(i.client, st('ct.logAnn', { id: i.user.id, lang: langName(lang, I.shopLang()), ch: ch.id, ping: content ? st('ct.logAnnPing', { ping: content }) : '', url: msg.url }));
    return i.editReply(tt('ct.annPosted', { url: msg.url }));
  }

  // edit
  const ch = await i.client.channels.fetch(p.channelId).catch(() => null);
  const msg = ch ? await ch.messages.fetch(p.messageId).catch(() => null) : null;
  if (!msg) return i.editReply(tt('ct.msgGone'));
  const text = (await TPL.emojify(body, i.guild)).slice(0, 4096);
  const embeds = msg.embeds.map(e => {
    const b = EmbedBuilder.from(e);
    if (e.image && e.image.url) b.setImage(T.keepImage(e.image.url, msg));
    if (e.thumbnail && e.thumbnail.url) b.setThumbnail(T.keepImage(e.thumbnail.url, msg));
    return b;
  });
  if (!embeds.length) embeds.push(T.embed());
  const te = embeds[p.textIndex] || embeds[0];
  te.setDescription(text);
  te.setTitle(heading ? heading.slice(0, 256) : null);

  const edit = { embeds, allowedMentions: { parse: [] } };
  if (p.files.length) {
    // new files replace the old ones
    const panelTop = embeds.length > 1 && !msg.embeds[0].description && msg.embeds[0].image;
    const keep = panelTop ? [embeds[0], te] : [te];
    keep.forEach(e => e.setImage(null));
    const host = panelTop ? embeds[0] : te;
    const { files, extra } = layoutFiles(host, p.files, msg.url.replace(/\/\d+$/, ''));
    if (!host.data.image && panelTop) keep.shift();
    edit.embeds = [...keep, ...extra];
    edit.files = files;
    edit.attachments = [];
  }
  await msg.edit(edit);
  T.sendLog(i.client, st('ct.logEdit', { id: i.user.id, url: msg.url }));
  return i.editReply(tt('ct.edited', { url: msg.url }));
}

// ---------- /ข้อความ ----------
// Thai and English texts are kept apart; แก้/รีเซ็ต work on the language picked (default: the editor's Discord language)
async function textCommand(i) {
  const tt = I.tr(i);
  const L = tt.lang;
  const sub = i.options.getSubcommand();
  const kind = i.options.getString('ชนิด');
  const tl = pickLang(i.options.getString('ภาษา')) || L;

  if (sub === 'ตัวแปร') {
    const lines = Object.entries(TPL.INFO).map(([k, v]) => {
      const edited = I.LANGS.filter(lg => TPL.isCustom(k, lg)).map(lg => langName(lg, L));
      return `**${tplLabel(k, L)}**${edited.length ? tt('ct.customMark', { langs: edited.join(', ') }) : ''}\n${v.vars.map(x => `\`{${x}}\``).join(' ')}`;
    });
    return i.reply({
      embeds: [T.embed(T.COLORS.berry).setTitle(tt('ct.varsTitle')).setDescription(
        (lines.join('\n\n') + '\n\n' + tt('ct.varsHelp')).slice(0, 4096))],
      flags: T.EPHEMERAL
    });
  }

  if (sub === 'อีโมจิ') {
    const name = i.options.getString('ชื่อ').replace(/^:|:$/g, '').trim();
    const value = i.options.getString('อีโมจิ').trim();
    if (!/^[A-Za-z0-9_]{2,32}(~\d{1,2})?$/.test(name)) return i.reply({ content: tt('ct.emojiNameBad'), flags: T.EPHEMERAL });
    const map = { ...(db.getSettings().emojis || {}) };
    if (value === '-') delete map[name];
    else if (/^<a?:[A-Za-z0-9_]{2,32}:\d{15,22}>$/.test(value) || value.length <= 8) map[name] = value;
    else return i.reply({ content: tt('ct.emojiValueBad'), flags: T.EPHEMERAL });
    db.updateSettings({ emojis: map });
    TPL.clearEmojiCache();
    syncStorefront(i.client);
    return i.reply({ content: value === '-' ? tt('ct.emojiRemoved', { name }) : tt('ct.emojiSet', { name, value }), flags: T.EPHEMERAL });
  }

  if (sub === 'รีเซ็ต') {
    TPL.set(kind, null, tl);
    syncStorefront(i.client);
    const sl = I.shopLang();
    T.sendLog(i.client, st('ct.logReset', { id: i.user.id, label: tplLabel(kind, sl), lang: langName(tl, sl) }));
    const hint = kind === 'product' || kind === 'rights' ? tt('ct.resetHint') : '';
    return i.reply({ content: tt('ct.reset', { label: tplLabel(kind, L), lang: langName(tl, L) }) + hint, flags: T.EPHEMERAL });
  }

  if (sub === 'ลบรูป') {
    const imgs = { ...(db.getSettings().panelImages || {}) };
    delete imgs[kind];
    db.updateSettings({ panelImages: imgs });
    syncStorefront(i.client);
    return i.reply({ content: tt('ct.imgRemoved', { label: tplLabel(kind, L) }), flags: T.EPHEMERAL });
  }

  if (sub === 'อัปเดตโพสต์') {
    const wait = guard.cooldown('refreshAll', 5 * 60e3);
    if (wait) return i.reply({ content: tt('ct.refreshWait', { s: Math.ceil(wait / 1000) }), flags: T.EPHEMERAL });
    await i.deferReply({ flags: T.EPHEMERAL });
    const { refreshAllPosts } = require('./shop.js');
    const r = await refreshAllPosts(i.client);
    return i.editReply(tt('ct.refreshed', { ok: r.ok }) + (r.fail ? tt('ct.refreshedFail', { fail: r.fail }) : ''));
  }

  // แก้
  const att = i.options.getAttachment('รูป');
  if (att) {
    if (!TPL.INFO[kind].panel) return i.reply({ content: tt('ct.imgPanelOnly'), flags: T.EPHEMERAL });
    if (!T.isImageAtt(att)) return i.reply({ content: tt('ct.imgType'), flags: T.EPHEMERAL });
    if (att.size > 8 * T.MB) return i.reply({ content: tt('ct.imgSize'), flags: T.EPHEMERAL });
  }
  setPending(i.user.id, { kind: 'tpl', type: kind, lang: tl, att: att ? { url: att.url, name: att.name, size: att.size } : null });
  return i.showModal(new ModalBuilder().setCustomId('tpl:modal')
    .setTitle(tt('ct.editTplTitle', { label: tplLabel(kind, L), lang: langName(tl, L) }).slice(0, 45)).addComponents(
      new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('text')
        .setLabel(tt('ct.tplField').slice(0, 45)).setStyle(TextInputStyle.Paragraph)
        .setRequired(true).setMaxLength(4000).setValue(TPL.get(kind, tl).slice(0, 4000)))));
}

async function textModal(i) {
  const tt = I.tr(i);
  const L = tt.lang;
  const p = takePending(i.user.id);
  if (!p || p.kind !== 'tpl') return i.reply({ content: tt('ct.expired'), flags: T.EPHEMERAL });
  if (!P.can(i, 'panels')) return P.denied(i, 'panels');
  await i.deferReply({ flags: T.EPHEMERAL });
  const tl = p.lang || L;
  const sl = I.shopLang();
  const text = i.fields.getTextInputValue('text').replace(/\r\n/g, '\n').trim();
  TPL.set(p.type, text, tl);
  let imgNote = '';
  if (p.att) {
    try {
      const ref = await T.storeAttachment(i.client, p.att, st('ct.storeImg', { label: tplLabel(p.type, sl) }), i.user.id);
      db.updateSettings({ panelImages: { ...(db.getSettings().panelImages || {}), [p.type]: ref } });
      imgNote = tt('ct.imgChanged');
    } catch (err) {
      imgNote = tt('ct.imgFail', { err: err.message });
    }
  }
  syncStorefront(i.client);
  T.sendLog(i.client, st('ct.logTplEdit', { id: i.user.id, label: tplLabel(p.type, sl), lang: langName(tl, sl), img: imgNote ? st('ct.logTplImg') : '' }));
  // preview with sample values (in the language that was edited) so staff see the emoji and layout right away
  const sample = sampleVars(tl);
  const preview = await TPL.render(p.type, i.guild, sample, tl);
  const after = TPL.INFO[p.type].panel ? tt('ct.afterPanel')
    : p.type === 'product' || p.type === 'rights' ? tt('ct.afterProduct') : tt('ct.afterReceipt');
  const emojiHelp = emojiNote(await TPL.emojiReport(text, i.guild), L);
  return i.editReply({
    content: (tt('ct.saved', { label: tplLabel(p.type, L), lang: langName(tl, L), img: imgNote, after }) + emojiHelp).slice(0, 2000),
    embeds: [T.embed().setDescription(preview || '-')]
  });
}

module.exports = {
  postPanel, panelMessage, announce, announceModal, textCommand, textModal, emojiNote, PANEL_KINDS,
  sampleVars, saveTemplate, setBanner, removeBanner, postPanelTo, panelImage, tplLabel, buttonsFor
};
