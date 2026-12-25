// 2.6 control panel: /แผงควบคุม, or the pinned button in the bot-command room. Private screens of buttons,
// menus and pop-ups for what staff change in this server: texts and banners, any other text, rooms, payment
// methods, products, panels, role permissions, and the shop profile. Every id starts with cp: (a staff id, so the
// staff password applies) and every action checks the permission again, so an old screen never does more than
// its user may do now. The screens call the same core functions as the slash commands.
const {
  ActionRowBuilder, ButtonBuilder, ButtonStyle, StringSelectMenuBuilder, ChannelSelectMenuBuilder, RoleSelectMenuBuilder, UserSelectMenuBuilder,
  ModalBuilder, LabelBuilder, TextInputBuilder, TextInputStyle, FileUploadBuilder, ChannelType, MessageFlags, ActivityType
} = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');
const CAT = require('../categories.js');
const P = require('../perms.js');
const I = require('../i18n.js');
const TPL = require('../templates.js');
const TX = require('../texts.js');
const commands = require('../commands.js');
const guard = require('../guard.js');
const content = require('./content.js');
const admin = require('./admin.js');
const shop = require('./shop.js');
const staff = require('./staff.js');
const rooms = require('./rooms.js');
const storage = require('./storage.js');
const storefront = require('./storefront.js');
const wallet = require('./wallet.js');
const forum = require('./forum.js');

const st = (k, v) => I.t(k, v, I.shopLang());

const SECTIONS = ['text', 'find', 'post', 'rooms', 'pay', 'prod', 'roles', 'shop'];
const ICON = { text: '📝', find: '🔎', post: '📌', rooms: '🏠', pay: '💳', prod: '🛍️', roles: '🛡️', shop: '⚙️' };
// permission of each part of the panel; the shop section shows when either of its permissions is held
const NEED = { text: 'panels', find: 'panels', post: 'panels', rooms: 'settings', room: 'settings', pay: 'settings', prod: 'products', cat: 'products', roles: P.OWNER, role: P.OWNER };
const SHOP_NEED = {
  names: 'profile', namesm: 'profile', lang: 'settings', follow: 'settings', cap: P.OWNER, capm: P.OWNER, main: P.OWNER, mainok: P.OWNER,
  wipe: P.OWNER, wipepick: P.OWNER, wipeok: P.OWNER,
  pts: 'money_edit', ptspick: 'money_edit', ptsadd: 'money_edit', ptsdel: 'money_edit', ptsaddm: 'money_edit', ptsdelm: 'money_edit'
};
const ROOM_PAGES = {
  1: ['logChannelId', 'systemLogChannelId', 'reviewChannelId', 'orderChannelId'],
  2: ['storageChannelId', 'backupChannelId', 'storefront', 'commandChannelId'],
  3: ['productForumId'] // 2.7.1: forum rooms only
};
const ROOM_PAGE_COUNT = Object.keys(ROOM_PAGES).length;
const ROOM_LABEL = {
  logChannelId: 'se.fAlert', systemLogChannelId: 'se.fSyslog', reviewChannelId: 'se.fReview', orderChannelId: 'se.fQueue',
  storageChannelId: 'se.fStorage', backupChannelId: 'se.fBackup', storefront: 'se.fFront', commandChannelId: 'se.fCmd',
  productForumId: 'se.fForum'
};
const PROD_PAGE = 25;
const MAX_NUMBER = 1000000;
const DRAFT_MS = 15 * 60e3;
const MODE_KEYS = Object.keys(T.MODES);

// ---------- small helpers ----------
const read = fn => { try { return fn(); } catch { return null; } };
const other = lang => (lang === 'en' ? 'th' : 'en');
const oneLine = (s, n) => {
  const v = String(s || '').replace(/\s+/g, ' ').trim();
  return v.length > n ? v.slice(0, n - 1) + '…' : v;
};
const block = s => '```\n' + (String(s || '').replace(/```/g, 'ˋˋˋ').slice(0, 1000) || ' ') + '\n```';
const ok = s => `✅ ${s}`;
const warn = s => `⚠️ ${s}`;
// a whole number 0..1,000,000 (commas allowed), else null
function wholeNumber(s) {
  const v = String(s == null ? '' : s).trim().replace(/,/g, '');
  if (!/^\d+$/.test(v)) return null;
  const n = Number(v);
  return n <= MAX_NUMBER ? n : null;
}
const VAR = /\{([^{}\s]+)\}/g;
const unknownTplVars = (kind, text) => [...new Set([...String(text).matchAll(VAR)].map(m => m[1]))].filter(v => !TPL.INFO[kind].vars.includes(v));
const firstFile = (i, id) => {
  const files = read(() => i.fields.getUploadedFiles(id));
  return files && files.size ? files.values().next().value : null;
};
const allFiles = (i, id) => {
  const files = read(() => i.fields.getUploadedFiles(id));
  return files ? [...files.values()] : [];
};
const textOf = (i, id) => {
  const v = read(() => i.fields.getTextInputValue(id));
  return v == null ? '' : String(v).replace(/\r\n/g, '\n');
};
const pickOf = (i, id) => {
  const v = read(() => i.fields.getStringSelectValues(id));
  return Array.isArray(v) && v.length ? v[0] : null;
};

function isPrivate(msg) {
  const f = msg && msg.flags;
  if (!f) return false;
  return typeof f.has === 'function' ? f.has(MessageFlags.Ephemeral) : (Number(f) & MessageFlags.Ephemeral) !== 0;
}
// a click inside a private panel redraws that panel; the pinned button (a public message) opens a new one
const inPanel = i => isPrivate(i.message) && (i.isMessageComponent() || (i.isModalSubmit() && i.isFromMessage()));

async function show(i, payload) {
  const p = { content: '', embeds: [], components: [], allowedMentions: { parse: [] }, ...payload };
  if (i.deferred || i.replied) return i.editReply(p);
  if (inPanel(i)) return i.update(p);
  return i.reply({ ...p, flags: MessageFlags.Ephemeral });
}
// for slow work (uploads, posting): the panel waits instead of timing out
async function busy(i) {
  if (i.deferred || i.replied) return;
  if (inPanel(i)) await i.deferUpdate();
  else await i.deferReply({ flags: MessageFlags.Ephemeral });
}

const row = (...c) => new ActionRowBuilder().addComponents(...c.filter(Boolean));
function look(b, label, style = ButtonStyle.Secondary, emoji = null, disabled = false) {
  b.setLabel(String(label).slice(0, 80)).setStyle(style).setDisabled(!!disabled);
  if (emoji) b.setEmoji(emoji);
  return b;
}
const homeBtn = tt => look(new ButtonBuilder().setCustomId('cp:home'), tt('cp.home'), ButtonStyle.Secondary, '🏠');
const backTo = (tt, sec) => look(new ButtonBuilder().setCustomId(`cp:sec:${sec}`), tt('cp.back'), ButtonStyle.Secondary, '↩️');

function textField(id, label, { value = '', max = 4000, min = 0, required = false, long = false, desc = null } = {}) {
  const input = new TextInputBuilder().setCustomId(id).setStyle(long ? TextInputStyle.Paragraph : TextInputStyle.Short)
    .setRequired(required).setMaxLength(max);
  if (min) input.setMinLength(min);
  if (value != null && String(value) !== '') input.setValue(String(value).slice(0, max));
  const l = new LabelBuilder().setLabel(String(label).slice(0, 45)).setTextInputComponent(input);
  if (desc) l.setDescription(String(desc).slice(0, 100));
  return l;
}
function fileField(id, label, { min = 1, max = 1, required = true, desc = null } = {}) {
  const up = new FileUploadBuilder().setCustomId(id).setMinValues(min).setMaxValues(max).setRequired(required);
  const l = new LabelBuilder().setLabel(String(label).slice(0, 45)).setFileUploadComponent(up);
  if (desc) l.setDescription(String(desc).slice(0, 100));
  return l;
}

function allowed(i, sec) {
  if (sec === 'shop') return P.can(i, 'profile') || P.can(i, 'settings') || P.can(i, 'money_edit');
  return P.can(i, NEED[sec]);
}

// ---------- home ----------
function home(i, notice = '') {
  const tt = I.tr(i);
  const secs = SECTIONS.filter(s => allowed(i, s));
  const e = T.embed(T.COLORS.berry).setTitle(tt('cp.title'))
    .setDescription(secs.length
      ? tt('cp.homeDesc', { server: (i.guild && i.guild.name) || '-' }) + '\n\n' +
        secs.map(s => `${ICON[s]} **${tt('cp.sec.' + s)}**\n-# ${tt('cp.help.' + s)}`).join('\n')
      : tt('cp.noSections'));
  const buttons = secs.map(s => look(new ButtonBuilder().setCustomId(`cp:sec:${s}`), tt('cp.sec.' + s), ButtonStyle.Primary, ICON[s]));
  const rows = [];
  for (let n = 0; n < buttons.length; n += 4) rows.push(row(...buttons.slice(n, n + 4)));
  return { content: notice, embeds: [e], components: rows };
}

// the message pinned in the bot-command room: one button that opens a private panel
function pinnedMessage(lang = I.shopLang()) {
  const t = (k, v) => I.t(k, v, lang);
  return {
    embeds: [T.embed(T.COLORS.berry).setTitle(t('cp.pin.title')).setDescription(t('cp.pin.desc'))],
    components: [row(look(new ButtonBuilder().setCustomId('cp:home'), t('cp.pin.open'), ButtonStyle.Primary, '🎛️'))]
  };
}

// ---------- texts and banners (the 7 main texts) ----------
function textHome(i, notice = '') {
  const tt = I.tr(i);
  const L = tt.lang;
  const imgs = db.getSettings().panelImages || {};
  const lines = TPL.KINDS.map(k => {
    const edited = I.LANGS.filter(lg => TPL.isCustom(k, lg)).map(lg => tt('lang.' + lg));
    return `**${content.tplLabel(k, L)}**` +
      (edited.length ? tt('cp.t.edited', { langs: edited.join(', ') }) : '') +
      (TPL.INFO[k].panel && imgs[k] ? tt('cp.t.hasImg') : '');
  });
  const e = T.embed(T.COLORS.berry).setTitle(`${ICON.text} ${tt('cp.sec.text')}`).setDescription(tt('cp.t.desc') + '\n\n' + lines.join('\n'));
  const menu = new StringSelectMenuBuilder().setCustomId('cp:text:pick').setPlaceholder(tt('cp.t.pick'))
    .addOptions(TPL.KINDS.map(k => ({ label: content.tplLabel(k, L).slice(0, 100), value: k, emoji: TPL.INFO[k].panel ? '🪧' : '🧾' })));
  return { content: notice, embeds: [e], components: [row(menu), row(homeBtn(tt))] };
}

async function textView(i, kind, lang, notice = '') {
  const tt = I.tr(i);
  const L = tt.lang;
  const info = TPL.INFO[kind];
  const preview = await TPL.render(kind, i.guild, content.sampleVars(lang), lang);
  const custom = TPL.isCustom(kind, lang);
  const hasImg = !!(info.panel && (db.getSettings().panelImages || {})[kind]);
  const e = T.embed(T.COLORS.berry)
    .setTitle(tt('cp.t.viewTitle', { label: content.tplLabel(kind, L), lang: tt('lang.' + lang) }).slice(0, 256))
    .setDescription(preview || '-')
    .addFields(
      { name: tt('cp.t.fState'), value: tt(custom ? 'cp.t.custom' : 'cp.t.default'), inline: true },
      { name: tt('cp.t.fVars'), value: info.vars.map(v => `\`{${v}}\``).join(' ').slice(0, 1024) }
    )
    .setFooter({ text: tt('cp.t.sample').slice(0, 2048) });
  if (info.panel) e.addFields({ name: tt('cp.t.fImg'), value: tt(hasImg ? 'cp.t.imgCustom' : 'cp.t.imgLogo'), inline: true });
  // the bullet lines of {สิทธิ์ผู้ซื้อ} are another text: say so, and link to it
  const usesRights = kind !== 'rights' && info.vars.includes('สิทธิ์ผู้ซื้อ');
  if (usesRights) e.addFields({ name: tt('cp.t.fRights'), value: tt('cp.t.rightsFrom') });
  const rows = [row(
    look(new ButtonBuilder().setCustomId(`cp:text:edit:${kind}:${lang}`), tt('cp.t.edit'), ButtonStyle.Primary, '✏️'),
    look(new ButtonBuilder().setCustomId(`cp:text:reset:${kind}:${lang}`), tt('cp.t.reset'), ButtonStyle.Secondary, '♻️', !custom),
    look(new ButtonBuilder().setCustomId(`cp:text:view:${kind}:${other(lang)}`), tt('cp.t.switch', { lang: tt('lang.' + other(lang)) }), ButtonStyle.Secondary, '🌐'),
    usesRights ? look(new ButtonBuilder().setCustomId(`cp:text:view:rights:${lang}`), tt('cp.t.toRights'), ButtonStyle.Secondary, '📜') : null
  )];
  if (info.panel) {
    rows.push(row(
      look(new ButtonBuilder().setCustomId(`cp:text:img:${kind}`), tt('cp.t.img'), ButtonStyle.Secondary, '🖼️'),
      look(new ButtonBuilder().setCustomId(`cp:text:noimg:${kind}`), tt('cp.t.noImg'), ButtonStyle.Secondary, '🗑️', !hasImg),
      look(new ButtonBuilder().setCustomId(`cp:text:panels:${kind}`), tt('cp.t.panels'), ButtonStyle.Secondary, '🔄')
    ));
  }
  if (kind === 'product' || kind === 'rights') {
    rows.push(row(look(new ButtonBuilder().setCustomId(`cp:text:refresh:${kind}`), tt('cp.t.refresh'), ButtonStyle.Secondary, '🔄')));
  }
  rows.push(row(backTo(tt, 'text'), homeBtn(tt)));
  return { content: notice, embeds: [e], components: rows };
}

function textModal(i, kind, lang) {
  const tt = I.tr(i);
  return new ModalBuilder().setCustomId(`cp:text:save:${kind}:${lang}`)
    .setTitle(tt('cp.t.modalTitle', { label: content.tplLabel(kind, tt.lang), lang: tt('lang.' + lang) }).slice(0, 45))
    .addLabelComponents(textField('f_text', tt('cp.t.field'), { value: TPL.get(kind, lang), max: 4000, long: true, desc: tt('cp.t.fieldHelp') }));
}

async function onText(i, act, a, b) {
  const tt = I.tr(i);
  if (act === 'pick') return show(i, TPL.INFO[i.values[0]] ? await textView(i, i.values[0], tt.lang) : textHome(i));
  const kind = a;
  if (!TPL.INFO[kind]) return show(i, textHome(i));
  const lang = b === 'en' ? 'en' : 'th';
  if (act === 'view') return show(i, await textView(i, kind, lang));
  if (act === 'edit') return i.showModal(textModal(i, kind, lang));
  if (act === 'save') {
    const text = textOf(i, 'f_text');
    await busy(i);
    content.saveTemplate(i.client, i.user.id, kind, lang, text);
    const clean = text.trim();
    const notes = [ok(tt(clean ? 'cp.t.saved' : 'cp.t.wasReset'))];
    const unknown = clean ? unknownTplVars(kind, clean) : [];
    if (unknown.length) notes.push(warn(tt('cp.unknownVars', { list: unknown.map(v => `{${v}}`).join(' ') })));
    const emoji = clean ? content.emojiNote(await TPL.emojiReport(clean, i.guild), tt.lang) : '';
    return show(i, await textView(i, kind, lang, (notes.join('\n') + emoji).slice(0, 2000)));
  }
  if (act === 'reset') {
    content.saveTemplate(i.client, i.user.id, kind, lang, null);
    return show(i, await textView(i, kind, lang, ok(tt('cp.t.wasReset'))));
  }
  if (act === 'img') {
    if (!TPL.INFO[kind].panel) return show(i, await textView(i, kind, tt.lang, warn(tt('ct.imgPanelOnly'))));
    return i.showModal(new ModalBuilder().setCustomId(`cp:text:imgsave:${kind}`)
      .setTitle(tt('cp.t.imgTitle', { label: content.tplLabel(kind, tt.lang) }).slice(0, 45))
      .addLabelComponents(fileField('f_file', tt('cp.t.imgField'), { desc: tt('cp.t.imgHelp') })));
  }
  if (act === 'imgsave') {
    const att = firstFile(i, 'f_file');
    await busy(i);
    const r = await content.setBanner(i.client, i.user.id, kind, att);
    const note = r.ok ? ok(tt('cp.t.imgSaved')) : warn(r.errorKey ? tt(r.errorKey) : tt('ct.imgFail', { err: r.error }));
    return show(i, await textView(i, kind, tt.lang, note));
  }
  if (act === 'noimg') {
    content.removeBanner(i.client, kind);
    return show(i, await textView(i, kind, tt.lang, ok(tt('ct.imgRemoved', { label: content.tplLabel(kind, tt.lang) }))));
  }
  if (act === 'panels') {
    const said = await updatePanels(i);
    return show(i, await textView(i, kind, tt.lang, said));
  }
  if (act === 'refresh') {
    const wait = guard.cooldown('refreshAll', 5 * 60e3);
    if (wait) return show(i, await textView(i, kind, tt.lang, warn(tt('ct.refreshWait', { s: Math.ceil(wait / 1000) }))));
    await busy(i);
    const r = await shop.refreshAllPosts(i.client);
    return show(i, await textView(i, kind, tt.lang, ok(tt('ct.refreshed', { ok: r.ok }) + (r.fail ? tt('ct.refreshedFail', { fail: r.fail }) : ''))));
  }
  return show(i, textHome(i));
}

// ---------- any other text (search) ----------
function findHome(i, notice = '') {
  const tt = I.tr(i);
  const e = T.embed(T.COLORS.berry).setTitle(`${ICON.find} ${tt('cp.sec.find')}`).setDescription(tt('cp.f.desc'));
  return {
    content: notice, embeds: [e],
    components: [row(look(new ButtonBuilder().setCustomId('cp:find:ask'), tt('cp.f.ask'), ButtonStyle.Primary, '🔎'), homeBtn(tt))]
  };
}

function findResults(i, q, hits) {
  const tt = I.tr(i);
  const e = T.embed(T.COLORS.berry).setTitle(tt('cp.f.results', { n: hits.length, q: oneLine(q, 60) }).slice(0, 256))
    .setDescription(hits.map(h => `\`${h.key}\` ${oneLine(h.text, 70)}`).join('\n').slice(0, 4096));
  const menu = new StringSelectMenuBuilder().setCustomId('cp:find:pick').setPlaceholder(tt('cp.f.pick'))
    .addOptions(hits.map(h => ({ label: oneLine(h.text, 100) || h.key, description: h.key.slice(0, 100), value: h.key })));
  return {
    content: '', embeds: [e],
    components: [row(menu), row(look(new ButtonBuilder().setCustomId('cp:find:ask'), tt('cp.f.again'), ButtonStyle.Secondary, '🔎'), homeBtn(tt))]
  };
}

function findView(i, key, lang, notice = '') {
  const tt = I.tr(i);
  const custom = TX.isCustom(key, lang);
  const vars = TX.varsOf(key);
  const e = T.embed(T.COLORS.berry).setTitle(tt('cp.f.viewTitle', { key, lang: tt('lang.' + lang) }).slice(0, 256))
    .addFields({ name: tt(custom ? 'cp.f.fNowCustom' : 'cp.f.fNow'), value: block(TX.current(key, lang)) });
  if (custom) e.addFields({ name: tt('cp.f.fDefault'), value: block(I.fileText(key, lang)) });
  e.addFields(
    { name: tt('cp.f.fVars'), value: vars.length ? vars.map(v => `\`{${v}}\``).join(' ').slice(0, 1024) : tt('cp.f.noVars'), inline: true },
    { name: tt('cp.f.fCap'), value: tt('cp.f.cap', { n: TX.capFor(key) }), inline: true }
  );
  return {
    content: notice, embeds: [e],
    components: [row(
      look(new ButtonBuilder().setCustomId(`cp:find:edit:${key}:${lang}`), tt('cp.t.edit'), ButtonStyle.Primary, '✏️'),
      look(new ButtonBuilder().setCustomId(`cp:find:reset:${key}:${lang}`), tt('cp.t.reset'), ButtonStyle.Secondary, '♻️', !custom),
      look(new ButtonBuilder().setCustomId(`cp:find:view:${key}:${other(lang)}`), tt('cp.t.switch', { lang: tt('lang.' + other(lang)) }), ButtonStyle.Secondary, '🌐'),
      backTo(tt, 'find'), homeBtn(tt))]
  };
}

async function onFind(i, act, parts) {
  const tt = I.tr(i);
  if (act === 'ask') {
    return i.showModal(new ModalBuilder().setCustomId('cp:find:q').setTitle(tt('cp.f.modalTitle').slice(0, 45))
      .addLabelComponents(textField('f_q', tt('cp.f.field'), { max: 100, min: 2, required: true, desc: tt('cp.f.fieldHelp') })));
  }
  if (act === 'q') {
    const q = textOf(i, 'f_q').trim();
    const hits = TX.search(q, tt.lang, 25);
    if (!hits.length) return show(i, findHome(i, warn(tt('cp.f.none', { q: oneLine(q, 60) }))));
    return show(i, findResults(i, q, hits));
  }
  if (act === 'pick') {
    const key = i.values[0];
    if (!TX.editable(key)) return show(i, findHome(i, warn(tt('cp.f.locked'))));
    return show(i, findView(i, key, tt.lang));
  }
  // view / edit / save / reset: cp:find:<act>:<key>:<lang>
  const lang = parts[parts.length - 1] === 'en' ? 'en' : 'th';
  const key = parts.slice(3, -1).join(':');
  if (!TX.editable(key)) return show(i, findHome(i, warn(tt('cp.f.locked'))));
  if (act === 'view') return show(i, findView(i, key, lang));
  if (act === 'edit') {
    const cap = TX.capFor(key);
    const vars = TX.varsOf(key);
    return i.showModal(new ModalBuilder().setCustomId(`cp:find:save:${key}:${lang}`)
      .setTitle(tt('cp.f.modalEdit', { key }).slice(0, 45))
      .addLabelComponents(textField('f_text', tt('cp.f.textField', { n: cap }), {
        value: TX.current(key, lang), max: cap, long: cap > 100,
        desc: vars.length ? tt('cp.f.varsHelp', { vars: vars.map(v => `{${v}}`).join(' ') }) : tt('cp.t.fieldHelp')
      })));
  }
  if (act === 'save' || act === 'reset') {
    const text = act === 'save' ? textOf(i, 'f_text') : null;
    try {
      TX.set(key, lang, text);
    } catch (err) {
      const why = err.message === 'TOO_LONG' ? tt('cp.f.tooLong', { n: TX.capFor(key) }) : tt('cp.f.locked');
      return show(i, findView(i, key, lang, warn(why)));
    }
    T.sendLog(i.client, st('cp.logText', { id: i.user.id, key, lang: I.t('lang.' + lang, null, I.shopLang()) }));
    storefront.sync(i.client, i.guild.id);
    // 2.7.1: a text shown as a slash-command choice: this server's commands are sent again with it
    if (commands.CHOICE_TEXT.test(key) && i.guild && i.guild.commands) {
      commands.registerIn(i.guild).catch(err => console.warn('[CMD] could not update the commands:', err.message));
    }
    const clean = (text || '').trim();
    const notes = [ok(tt(clean ? 'cp.t.saved' : 'cp.t.wasReset'))];
    const unknown = clean ? TX.unknownVars(key, clean) : [];
    if (unknown.length) notes.push(warn(tt('cp.unknownVars', { list: unknown.map(v => `{${v}}`).join(' ') })));
    return show(i, findView(i, key, lang, notes.join('\n')));
  }
  return show(i, findHome(i));
}

// ---------- rooms ----------
const roomId = (s, key) => (key === 'storefront' ? s.storefront && s.storefront.channelId : s[key]) || null;
const roomPage = key => Number(Object.keys(ROOM_PAGES).find(n => ROOM_PAGES[n].includes(key)) || 1);
// the server's product forum when it is set and still there (Discord keeps every channel of a server in the cache)
function productForumOf(i) {
  const id = db.getSettings().productForumId;
  const ch = id && i.guild ? i.guild.channels.cache.get(id) : null;
  return forum.isForum(ch) ? ch : null;
}

// 2.7.3: the file room when it is a forum, else null
function storageForumOf(i) {
  const id = db.getSettings().storageChannelId;
  const ch = id && i.guild ? i.guild.channels.cache.get(id) : null;
  return forum.isForum(ch) ? ch : null;
}
const ROOM_TYPES = { productForumId: [ChannelType.GuildForum], storageChannelId: [ChannelType.GuildText, ChannelType.GuildForum] };

function roomsView(i, page = 1, notice = '') {
  const tt = I.tr(i);
  const s = db.getSettings();
  const lines = Object.keys(ROOM_LABEL).map(k => {
    const id = roomId(s, k);
    return `${tt(ROOM_LABEL[k])}: ${id ? `<#${id}>` : tt('se.notSet')}`;
  });
  const e = T.embed(T.COLORS.berry).setTitle(`${ICON.rooms} ${tt('cp.sec.rooms')} (${page}/${ROOM_PAGE_COUNT})`)
    .setDescription(tt('cp.r.desc') + '\n\n' + lines.join('\n') + (page === 3 ? '\n\n' + tt('cp.r.forumHelp') + '\n\n' + tt('cp.r.catHelp') : '') +
      (page === 2 ? '\n\n' + tt('cp.r.storeHelp') : ''));
  const rows = ROOM_PAGES[page].map(key => {
    const m = new ChannelSelectMenuBuilder().setCustomId(`cp:room:set:${key}`)
      .setPlaceholder(tt('cp.r.pick', { room: tt(ROOM_LABEL[key]) }).slice(0, 150))
      .setChannelTypes(...(ROOM_TYPES[key] || [ChannelType.GuildText])).setMinValues(0).setMaxValues(1);
    const id = roomId(s, key);
    if (id && i.guild && i.guild.channels.cache.has(id)) m.setDefaultChannels(id);
    return row(m);
  });
  // 2.7.3: page 3 also moves every room of the bot into one category
  if (page === 3) {
    rows.push(row(new ChannelSelectMenuBuilder().setCustomId('cp:rooms:cat').setPlaceholder(tt('cp.r.catPick').slice(0, 150))
      .setChannelTypes(ChannelType.GuildCategory).setMinValues(1).setMaxValues(1)));
  }
  const next = page >= ROOM_PAGE_COUNT ? 1 : page + 1;
  rows.push(row(
    look(new ButtonBuilder().setCustomId(`cp:rooms:p:${next}`), tt('cp.r.page', { page: next }), ButtonStyle.Secondary, next > page ? '➡️' : '⬅️'),
    page === 3
      ? look(new ButtonBuilder().setCustomId('cp:rooms:forum'), tt('cp.r.makeForum'), ButtonStyle.Success, '✨', !!productForumOf(i))
      : look(new ButtonBuilder().setCustomId('cp:rooms:auto'), tt('cp.r.auto'), ButtonStyle.Success, '✨'),
    page === 3 ? look(new ButtonBuilder().setCustomId('cp:rooms:moveall'), tt('cp.r.moveAll'), ButtonStyle.Primary, '📦', !productForumOf(i)) : null,
    page === 2 ? look(new ButtonBuilder().setCustomId('cp:rooms:storeforum'), tt('cp.r.storeForum'), ButtonStyle.Primary, '🗂️', !!storageForumOf(i)) : null,
    homeBtn(tt)
  ));
  return { content: notice, embeds: [e], components: rows };
}

async function onRooms(i, area, act, key) {
  const tt = I.tr(i);
  if (area === 'rooms' && act === 'p') return show(i, roomsView(i, Math.min(Math.max(Number(key) || 1, 1), ROOM_PAGE_COUNT)));
  // 2.7.1: the bot makes the product forum (from rooms page 3, or from step 3 of a new product: key 'prod')
  if (area === 'rooms' && act === 'forum') {
    await busy(i);
    const r = await forum.createProductForum(i.guild);
    const note = r.channel ? ok(tt('cp.r.forumMade', { ch: r.channel.id })) : warn(tt(r.errorKey, r.vars || undefined)).slice(0, 2000);
    if (r.channel) T.sendLog(i.client, st('se.log', { id: i.user.id, keys: 'productForumId' }));
    return show(i, key === 'prod' ? newStep3(i, note) : roomsView(i, 3, note));
  }
  // 2.7.2: the products already posted in normal rooms of this server go into the product forum at once
  if (area === 'rooms' && act === 'moveall') {
    const pf = productForumOf(i);
    if (!pf) return show(i, roomsView(i, 3, warn(tt('cp.pr.forumGone'))));
    await busy(i);
    const r = await shop.moveAllToForum(i.client, i.user.id, i.guild, pf);
    const failed = r.failed.map(f => `${f.id}: ${tt(f.errorKey, f.vars || undefined)}`);
    let note = r.moved.length ? ok(tt('cp.r.movedAll', { n: r.moved.length, ch: pf.id })) : tt('cp.r.movedNone');
    if (failed.length) note += tt('cp.r.moveFailed', { list: failed.join('\n') });
    return show(i, roomsView(i, 3, (failed.length && !r.moved.length ? warn(note) : note).slice(0, 2000)));
  }
  // 2.7.3: the file room becomes a private forum, and the files kept in the old room move into its posts
  if (area === 'rooms' && act === 'storeforum') {
    await busy(i);
    const r = await storage.switchToForum(i.client, i.guild, i.user.id);
    if (!r.channel) return show(i, roomsView(i, 2, warn(tt(r.errorKey, r.vars || undefined)).slice(0, 2000)));
    let note = tt('cp.r.storeDone', { ch: r.channel.id, n: r.moved });
    if (r.oldRemoved) note += '\n' + tt('cp.r.storeOldRemoved');
    else if (r.oldLeft) note += '\n' + tt('cp.r.storeOldLeft', { name: tt('rm.name.storageOld') });
    if (r.missing) note += '\n' + tt('cp.r.storeMissing', { n: r.missing });
    if (r.failed.length) note += tt('cp.r.storeFailed', { list: r.failed.join('\n') });
    return show(i, roomsView(i, 2, ok(note).slice(0, 2000)));
  }
  if (area === 'rooms' && act === 'cat') {
    const id = (i.values || [])[0] || null;
    const cat = id ? (i.guild.channels.cache.get(id) || await i.guild.channels.fetch(id).catch(() => null)) : null;
    if (!cat) return show(i, roomsView(i, 3, warn(tt('cp.r.gone'))));
    await busy(i);
    const r = await rooms.moveRoomsTo(i.guild, cat, i.user.id);
    if (r.errorKey) return show(i, roomsView(i, 3, warn(tt(r.errorKey))));
    let note = r.moved.length ? tt('cp.r.catDone', { n: r.moved.length, cat: cat.name }) : tt('cp.r.catNone', { cat: cat.name });
    if (r.catRemoved) note += '\n' + tt('cp.r.catRemoved');
    if (r.failed.length) note += tt('cp.r.catFailed', { list: r.failed.join('\n') });
    return show(i, roomsView(i, 3, (r.failed.length && !r.moved.length ? warn(note) : ok(note)).slice(0, 2000)));
  }
  if (area === 'rooms' && act === 'auto') {
    await busy(i);
    const r = await rooms.createRoomsIn(i.guild, i.user.id, { tag: i.user.tag });
    const text = rooms.roomsAnswer(r, tt);
    return show(i, roomsView(i, 1, (r.errorKey ? warn(text) : ok(text)).slice(0, 2000)));
  }
  if (area === 'room' && act === 'set') {
    if (!admin.SETTABLE_ROOMS.includes(key)) return show(i, roomsView(i, 1));
    const id = (i.values || [])[0] || null;
    const channel = id ? (i.guild.channels.cache.get(id) || await i.guild.channels.fetch(id).catch(() => null)) : null;
    if (id && !channel) return show(i, roomsView(i, roomPage(key), warn(tt('cp.r.gone'))));
    await busy(i);
    const r = await admin.setRoom(i.client, i.guild, key, channel);
    if (!r.ok) return show(i, roomsView(i, roomPage(key), warn(tt(r.errorKey, r.vars || undefined))));
    T.sendLog(i.client, st('se.log', { id: i.user.id, keys: key }));
    const room = tt(ROOM_LABEL[key]);
    let note;
    if (key === 'storefront') note = channel ? tt('sf.linked', { ch: channel.id, url: r.url }) : tt('sf.unlinked');
    else note = channel ? tt('cp.r.set', { room, ch: channel.id }) : tt('cp.r.cleared', { room });
    if (r.pinFailed) note += tt('rm.pinFail');
    return show(i, roomsView(i, roomPage(key), ok(note).slice(0, 2000)));
  }
  return show(i, roomsView(i, 1));
}

// ---------- payment methods ----------
function payView(i, notice = '') {
  const tt = I.tr(i);
  const s = db.getSettings();
  const n = (s.payMethods || []).length;
  const e = admin.payListEmbed(tt.lang)
    .addFields({ name: tt('se.fMode'), value: tt(s.topupMode === 'auto' ? 'se.modeAuto' : 'se.modeManual') });
  return {
    content: notice, embeds: [e],
    components: [row(
      look(new ButtonBuilder().setCustomId('cp:pay:add'), tt('cp.p.add'), ButtonStyle.Success, '➕'),
      look(new ButtonBuilder().setCustomId('cp:pay:del'), tt('cp.p.del'), ButtonStyle.Danger, '🗑️', !n),
      look(new ButtonBuilder().setCustomId('cp:pay:mode'), tt(s.topupMode === 'auto' ? 'cp.p.toManual' : 'cp.p.toAuto'), ButtonStyle.Secondary, '🔁'),
      homeBtn(tt))]
  };
}

async function onPay(i, act) {
  const tt = I.tr(i);
  if (act === 'add') {
    return i.showModal(new ModalBuilder().setCustomId('cp:pay:addm').setTitle(tt('cp.p.modalTitle').slice(0, 45)).addLabelComponents(
      textField('f_name', tt('cp.p.fName'), { max: 60, required: true, desc: tt('cp.p.fNameHelp') }),
      textField('f_detail', tt('cp.p.fDetail'), { max: 500, long: true, desc: tt('cp.p.fDetailHelp') }),
      fileField('f_file', tt('cp.p.fQr'), { desc: tt('cp.p.fQrHelp') })));
  }
  if (act === 'addm') {
    const att = firstFile(i, 'f_file');
    await busy(i);
    const r = await admin.addPayMethod(i.client, i.user.id, { name: textOf(i, 'f_name'), detail: textOf(i, 'f_detail').trim() || null, att });
    const note = r.ok ? ok(tt(r.replaced ? 'cp.p.replaced' : 'cp.p.added', { name: r.name })) : warn(shop.sayError(tt, r));
    return show(i, payView(i, note));
  }
  if (act === 'del') {
    const list = db.getSettings().payMethods || [];
    if (!list.length) return show(i, payView(i));
    const menu = new StringSelectMenuBuilder().setCustomId('cp:pay:delpick').setPlaceholder(tt('cp.p.delPick'))
      .addOptions(list.slice(0, 25).map(m => ({ label: m.name.slice(0, 100), value: m.name.slice(0, 100), description: m.detail ? oneLine(m.detail, 100) : undefined })));
    return show(i, { embeds: [admin.payListEmbed(tt.lang)], components: [row(menu), row(backTo(tt, 'pay'), homeBtn(tt))] });
  }
  if (act === 'delpick') {
    const name = i.values[0];
    const done = admin.removePayMethod(i.client, i.user.id, name);
    return show(i, payView(i, done ? ok(tt('pm.removed', { name })) : warn(tt('pm.notFound', { name }))));
  }
  if (act === 'mode') {
    const mode = db.getSettings().topupMode === 'auto' ? 'manual' : 'auto';
    db.updateSettings({ topupMode: mode });
    T.sendLog(i.client, st('se.log', { id: i.user.id, keys: 'topupMode' }));
    return show(i, payView(i, ok(tt('cp.p.modeSet', { mode: tt(mode === 'auto' ? 'se.modeAuto' : 'se.modeManual') }))));
  }
  return show(i, payView(i));
}

// ---------- products ----------
// a new product between its two pop-ups (a pop-up can't open the next one): per server and person, 15 minutes
const drafts = new Map();
const draftKey = i => `${i.guildId || '-'}:${i.user.id}`;
function setDraft(i, data) { drafts.set(draftKey(i), { ...(getDraft(i) || {}), ...data, exp: Date.now() + DRAFT_MS }); }
function getDraft(i) {
  const d = drafts.get(draftKey(i));
  if (!d) return null;
  if (d.exp < Date.now()) { drafts.delete(draftKey(i)); return null; }
  return d;
}

function prodList(i, page = 0, notice = '') {
  const tt = I.tr(i);
  const L = tt.lang;
  const list = db.listProducts().sort((a, b) => b.id.localeCompare(a.id, 'en', { numeric: true }));
  const pages = Math.max(1, Math.ceil(list.length / PROD_PAGE));
  page = Math.min(Math.max(0, Number(page) || 0), pages - 1);
  const items = list.slice(page * PROD_PAGE, (page + 1) * PROD_PAGE);
  const e = T.embed(T.COLORS.berry).setTitle(`${ICON.prod} ${tt('cp.pr.title', { n: list.length })}`)
    .setDescription((items.length
      ? items.map(p => `\`${p.id}\` **${p.name}** · ${shop.priceText(p, L)} · ${shop.statusLabel(p.status, L)}`).join('\n')
      : tt('cp.pr.empty')).slice(0, 4096));
  if (pages > 1) e.setFooter({ text: tt('cp.pr.page', { page: page + 1, pages }) });
  const rows = [];
  if (items.length) {
    rows.push(row(new StringSelectMenuBuilder().setCustomId('cp:prod:pick').setPlaceholder(tt('cp.pr.pick'))
      .addOptions(items.map(p => ({ label: `${p.id} ${p.name}`.slice(0, 100), value: p.id, description: `${shop.priceText(p, L)} · ${shop.statusLabel(p.status, L)}`.slice(0, 100) })))));
  }
  rows.push(row(
    page > 0 ? look(new ButtonBuilder().setCustomId(`cp:prod:pg:${page - 1}`), tt('cp.prev'), ButtonStyle.Secondary, '⬅️') : null,
    page < pages - 1 ? look(new ButtonBuilder().setCustomId(`cp:prod:pg:${page + 1}`), tt('cp.next'), ButtonStyle.Secondary, '➡️') : null,
    look(new ButtonBuilder().setCustomId('cp:prod:new'), tt('cp.pr.new'), ButtonStyle.Success, '➕'),
    look(new ButtonBuilder().setCustomId('cp:cat:home'), tt('cp.c.open'), ButtonStyle.Secondary, '🗂️'),
    homeBtn(tt)
  ));
  return { content: notice, embeds: [e], components: rows };
}

function prodView(i, id, notice = '') {
  const tt = I.tr(i);
  const L = tt.lang;
  const p = db.getProduct(id);
  if (!p) return prodList(i, 0, warn(tt('adm.p.notFound', { id })));
  const files = [p.file ? `📦 ${p.file.name}` : null, p.link ? `🔗 ${p.link}` : null].filter(Boolean).join('\n');
  const e = T.embed(p.status === 'active' ? T.COLORS.pink : T.COLORS.soft).setTitle(p.name.slice(0, 256))
    .setDescription((p.description || tt('cp.pr.noDesc')).slice(0, 2000))
    .addFields(
      { name: tt('cp.pr.fCode'), value: p.id, inline: true },
      { name: tt('cp.pr.fPrice'), value: shop.priceText(p, L), inline: true },
      { name: tt('cp.pr.fStatus'), value: shop.statusLabel(p.status, L) || '-', inline: true },
      { name: tt('cp.pr.fCat'), value: (p.category && T.catLabel(p.category, L)) || '-', inline: true },
      { name: tt('cp.pr.fMode'), value: (p.mode && T.modeLabel(p.mode, L)) || '-', inline: true },
      { name: tt('cp.pr.fVersion'), value: p.version || '-', inline: true },
      { name: tt('cp.pr.fFile'), value: files.slice(0, 1024) || '-' },
      { name: tt('cp.pr.fPics'), value: String((p.previews || []).length), inline: true },
      { name: tt('cp.pr.fPost'), value: p.post ? `<#${p.post.channelId}>` : tt('cp.pr.noPost'), inline: true }
    );
  if (p.rights) e.addFields({ name: tt('cp.pr.fRights'), value: p.rights.slice(0, 1024) });
  const open = p.status === 'active';
  return {
    content: notice, embeds: [e],
    components: [
      row(
        look(new ButtonBuilder().setCustomId(`cp:prod:edit:${p.id}`), tt('cp.pr.edit'), ButtonStyle.Primary, '✏️'),
        look(new ButtonBuilder().setCustomId(`cp:prod:file:${p.id}`), tt('cp.pr.file'), ButtonStyle.Secondary, '📦'),
        look(new ButtonBuilder().setCustomId(`cp:prod:toggle:${p.id}`), tt(open ? 'cp.pr.close' : 'cp.pr.open'), ButtonStyle.Secondary, open ? '⏸️' : '▶️', p.status === 'sold'),
        look(new ButtonBuilder().setCustomId(`cp:prod:del:${p.id}`), tt('cp.pr.del'), ButtonStyle.Danger, '🗑️')
      ),
      row(
        productForumOf(i) ? look(new ButtonBuilder().setCustomId(`cp:prod:move:${p.id}`), tt('cp.pr.move'), ButtonStyle.Secondary, '📮') : null,
        backTo(tt, 'prod'), homeBtn(tt))
    ]
  };
}

// the first new-product pop-up: name, price, category, sale type, version (pre-filled from an unfinished draft)
function newModal1(i) {
  const tt = I.tr(i);
  const L = tt.lang;
  const d = getDraft(i) || {};
  return new ModalBuilder().setCustomId('cp:prod:new1').setTitle(tt('cp.pr.newTitle1').slice(0, 45)).addLabelComponents(
    textField('f_name', tt('cp.pr.fName'), { value: d.name, max: 100, required: true }),
    textField('f_price', tt('cp.pr.fPrice'), { value: d.price != null ? String(d.price) : '', max: 9, required: true, desc: tt('cp.pr.priceHelp') }),
    new LabelBuilder().setLabel(tt('cp.pr.fCat').slice(0, 45)).setStringSelectMenuComponent(
      new StringSelectMenuBuilder().setCustomId('f_cat').setPlaceholder(tt('cp.pr.fCat'))
        .addOptions(CAT.keys().map(k => ({ label: T.catLabel(k, L).slice(0, 100), value: k, default: d.category === k })))),
    new LabelBuilder().setLabel(tt('cp.pr.fMode').slice(0, 45)).setStringSelectMenuComponent(
      new StringSelectMenuBuilder().setCustomId('f_mode').setPlaceholder(tt('cp.pr.fMode'))
        .addOptions(MODE_KEYS.map(k => ({ label: T.modeLabel(k, L).slice(0, 100), value: k, default: (d.mode || 'repeat') === k })))),
    textField('f_version', tt('cp.pr.fVersion'), { value: d.version, max: 60 }));
}

// the second pop-up: details, rights, the file or a link, preview pictures
function newModal2(i) {
  const tt = I.tr(i);
  const d = getDraft(i) || {};
  return new ModalBuilder().setCustomId('cp:prod:new2m').setTitle(tt('cp.pr.newTitle2').slice(0, 45)).addLabelComponents(
    textField('f_desc', tt('cp.pr.fDesc'), { value: d.description, max: 1500, long: true }),
    textField('f_rights', tt('cp.pr.fRights'), { value: d.rights, max: 800, long: true, desc: tt('cp.pr.rightsHelp') }),
    fileField('f_file', tt('cp.pr.fUpload'), { min: 0, max: 1, required: false, desc: tt('cp.pr.uploadHelp') }),
    textField('f_link', tt('cp.pr.fLink'), { value: d.link, max: 500, desc: tt('cp.pr.linkHelp') }),
    fileField('f_pics', tt('cp.pr.fPics'), { min: 0, max: 4, required: false, desc: tt('cp.pr.picsHelp') }));
}

function draftEmbed(i, d, step, forumId = null) {
  const tt = I.tr(i);
  const L = tt.lang;
  const lines = [
    `**${d.name}** · ${d.price > 0 ? T.pts(d.price, L) : tt('shop.free')}`,
    `${T.catLabel(d.category, L)} · ${T.modeLabel(d.mode, L)}${d.version ? ` · ${d.version}` : ''}`
  ];
  if (step >= 3) {
    lines.push([d.fileAtt ? `📦 ${d.fileAtt.name}` : null, d.link ? `🔗 ${d.link}` : null].filter(Boolean).join('\n'));
    if ((d.previews || []).length) lines.push(tt('cp.pr.picsN', { n: d.previews.length }));
  }
  const how = step < 3 ? tt('cp.pr.step2') : forumId ? tt('cp.pr.step3forum', { ch: forumId, cat: T.catLabel(d.category, L) }) : tt('cp.pr.step3');
  return T.embed(T.COLORS.pink).setTitle(tt('cp.pr.newStep', { n: step })).setDescription(lines.join('\n') + '\n\n' + how);
}

function newStep2(i, notice = '') {
  const tt = I.tr(i);
  const d = getDraft(i);
  if (!d || !d.name) return prodList(i, 0, warn(tt('cp.pr.draftGone')));
  return {
    content: notice, embeds: [draftEmbed(i, d, 2)],
    components: [row(
      look(new ButtonBuilder().setCustomId('cp:prod:new2'), tt('cp.pr.next2'), ButtonStyle.Primary, '➡️'),
      look(new ButtonBuilder().setCustomId('cp:prod:new'), tt('cp.pr.back1'), ButtonStyle.Secondary, '✏️'),
      backTo(tt, 'prod'))]
  };
}

function newStep3(i, notice = '') {
  const tt = I.tr(i);
  const d = getDraft(i);
  if (!d || !d.name) return prodList(i, 0, warn(tt('cp.pr.draftGone')));
  const edit = look(new ButtonBuilder().setCustomId('cp:prod:new2'), tt('cp.pr.back2'), ButtonStyle.Secondary, '✏️');
  // 2.7.1: the server's product forum is set: nothing to pick, one button posts into the post of the category
  const pf = productForumOf(i);
  if (pf) {
    return {
      content: notice, embeds: [draftEmbed(i, d, 3, pf.id)],
      components: [row(look(new ButtonBuilder().setCustomId('cp:prod:newgo'), tt('cp.pr.go'), ButtonStyle.Success, '📮'), edit, backTo(tt, 'prod'))]
    };
  }
  const ch = new ChannelSelectMenuBuilder().setCustomId('cp:prod:newch').setPlaceholder(tt('cp.pr.pickCh'))
    .setChannelTypes(ChannelType.GuildText, ChannelType.GuildAnnouncement, ChannelType.GuildForum).setMinValues(1).setMaxValues(1);
  return {
    content: notice, embeds: [draftEmbed(i, d, 3)],
    components: [row(ch), row(
      look(new ButtonBuilder().setCustomId('cp:rooms:forum:prod'), tt('cp.r.makeForum'), ButtonStyle.Success, '✨', !P.can(i, 'settings')),
      edit, backTo(tt, 'prod'))]
  };
}

async function onProd(i, act, id) {
  const tt = I.tr(i);
  const uid = i.user.id;
  if (act === 'pg') return show(i, prodList(i, Number(id) || 0));
  if (act === 'pick') return show(i, prodView(i, i.values[0]));
  if (act === 'view') return show(i, prodView(i, id));
  if (act === 'new') return i.showModal(newModal1(i));
  if (act === 'new1') {
    const price = wholeNumber(textOf(i, 'f_price'));
    const category = pickOf(i, 'f_cat');
    const mode = pickOf(i, 'f_mode') || 'repeat';
    const name = textOf(i, 'f_name').trim().slice(0, 100);
    setDraft(i, { name, price: price == null ? null : price, category, mode, version: textOf(i, 'f_version').trim().slice(0, 60) || null });
    if (price == null) return show(i, prodList(i, 0, warn(tt('cp.badNumber'))));
    if (!name || !CAT.has(category) || !MODE_KEYS.includes(mode)) return show(i, prodList(i, 0, warn(tt('cp.pr.missing'))));
    return show(i, newStep2(i));
  }
  if (act === 'new2') {
    const d = getDraft(i);
    if (!d || !d.name) return show(i, prodList(i, 0, warn(tt('cp.pr.draftGone'))));
    return i.showModal(newModal2(i));
  }
  if (act === 'new2m') {
    const d = getDraft(i);
    if (!d || !d.name) return show(i, prodList(i, 0, warn(tt('cp.pr.draftGone'))));
    const fileAtt = firstFile(i, 'f_file');
    const previews = allFiles(i, 'f_pics');
    const rawLink = textOf(i, 'f_link').trim();
    setDraft(i, {
      description: textOf(i, 'f_desc').trim(), rights: textOf(i, 'f_rights').trim() || null, link: rawLink || null,
      fileAtt: fileAtt || d.fileAtt || null, previews: previews.length ? previews : (d.previews || [])
    });
    let link = null;
    try { link = shop.cleanLink(rawLink, tt.lang); } catch (err) { return show(i, newStep2(i, warn(err.message))); }
    const now = getDraft(i);
    if (!now.fileAtt && !link) return show(i, newStep2(i, warn(tt('shop.err.needFile'))));
    return show(i, newStep3(i));
  }
  if (act === 'newch' || act === 'newgo') {
    const d = getDraft(i);
    if (!d || !d.name) return show(i, prodList(i, 0, warn(tt('cp.pr.draftGone'))));
    let channel;
    if (act === 'newgo') {
      channel = productForumOf(i);
      if (!channel) return show(i, newStep3(i, warn(tt('cp.pr.forumGone'))));
    } else {
      const chId = (i.values || [])[0];
      channel = chId ? (i.guild.channels.cache.get(chId) || await i.guild.channels.fetch(chId).catch(() => null)) : null;
      if (!channel) return show(i, newStep3(i, warn(tt('cp.r.gone'))));
    }
    let link = null;
    try { link = shop.cleanLink(d.link, tt.lang); } catch (err) { return show(i, newStep2(i, warn(err.message))); }
    await busy(i);
    const r = await shop.createAndPost(i.client, {
      userId: uid, guild: i.guild, channel,
      fields: { name: d.name, price: d.price, category: d.category, mode: d.mode, description: d.description || '', rights: d.rights || null, version: d.version || null },
      fileAtt: d.fileAtt || null, link, previews: d.previews || [], lang: I.shopLang()
    });
    if (!r.product) return show(i, newStep3(i, warn(shop.sayError(tt, r))));
    drafts.delete(draftKey(i));
    let note = ok(tt('cp.pr.posted', { url: r.url }));
    // a forum picked while the server has no product forum becomes it: next time nothing is asked
    if (forum.isForum(channel) && !productForumOf(i)) {
      db.updateSettings({ productForumId: channel.id });
      note += '\n' + tt('cp.pr.forumKept', { ch: channel.id });
    }
    return show(i, prodView(i, r.product.id, note));
  }

  // one product: cp:prod:<act>:<id>
  const p = db.getProduct(id);
  if (!p) return show(i, prodList(i, 0, warn(tt('adm.p.notFound', { id }))));
  if (act === 'move') {
    const pf = productForumOf(i);
    if (!pf) return show(i, prodView(i, p.id, warn(tt('cp.pr.forumGone'))));
    await busy(i);
    const r = await shop.movePost(i.client, uid, p.id, pf, i.guild);
    return show(i, prodView(i, p.id, r.product ? ok(tt('cp.pr.moved', { url: r.url })) : warn(shop.sayError(tt, r))));
  }
  if (act === 'edit') {
    return i.showModal(new ModalBuilder().setCustomId(`cp:prod:editm:${p.id}`).setTitle(tt('cp.pr.editTitle', { code: p.id }).slice(0, 45)).addLabelComponents(
      textField('f_name', tt('cp.pr.fName'), { value: p.name, max: 100, required: true }),
      textField('f_price', tt('cp.pr.fPrice'), { value: String(p.price), max: 9, required: true, desc: tt('cp.pr.priceHelp') }),
      textField('f_desc', tt('cp.pr.fDesc'), { value: p.description, max: 1500, long: true }),
      textField('f_version', tt('cp.pr.fVersion'), { value: p.version, max: 60 }),
      textField('f_rights', tt('cp.pr.fRights'), { value: p.rights, max: 800, long: true, desc: tt('cp.pr.rightsHelp') })));
  }
  if (act === 'editm') {
    const price = wholeNumber(textOf(i, 'f_price'));
    if (price == null) return show(i, prodView(i, p.id, warn(tt('cp.badNumber'))));
    const next = {
      name: textOf(i, 'f_name').trim().slice(0, 100) || p.name, price,
      description: textOf(i, 'f_desc').trim(), version: textOf(i, 'f_version').trim() || null, rights: textOf(i, 'f_rights').trim() || null
    };
    const patch = {};
    for (const k of Object.keys(next)) {
      const was = k === 'description' ? (p[k] || '') : (p[k] == null ? null : p[k]);
      if (was !== next[k]) patch[k] = next[k];
    }
    if (!Object.keys(patch).length) return show(i, prodView(i, p.id, tt('cp.noChange')));
    await busy(i);
    const r = await shop.editProduct(i.client, uid, p.id, patch);
    if (!r.product) return show(i, prodView(i, p.id, warn(shop.sayError(tt, r))));
    return show(i, prodView(i, p.id, ok(tt('cp.saved') + (r.postOk ? '' : tt('cp.pr.postNotUpdated')))));
  }
  if (act === 'file') {
    return i.showModal(new ModalBuilder().setCustomId(`cp:prod:filem:${p.id}`).setTitle(tt('cp.pr.fileTitle', { code: p.id }).slice(0, 45)).addLabelComponents(
      fileField('f_file', tt('cp.pr.fUpload'), { min: 0, max: 1, required: false, desc: tt('cp.pr.uploadHelp') }),
      textField('f_link', tt('cp.pr.fLink'), { value: p.link, max: 500, desc: tt('cp.pr.linkClear') }),
      fileField('f_pics', tt('cp.pr.fPics'), { min: 0, max: 4, required: false, desc: tt('cp.pr.picsReplace') })));
  }
  if (act === 'filem') {
    const fileAtt = firstFile(i, 'f_file');
    const pics = allFiles(i, 'f_pics');
    const rawLink = textOf(i, 'f_link').trim();
    const patch = {};
    if (rawLink !== (p.link || '')) {
      try { patch.link = shop.cleanLink(rawLink, tt.lang); } catch (err) { return show(i, prodView(i, p.id, warn(err.message))); }
    }
    if (!fileAtt && !pics.length && !('link' in patch)) return show(i, prodView(i, p.id, tt('cp.noChange')));
    await busy(i);
    const notes = [];
    if (fileAtt || 'link' in patch) {
      const r = await shop.editProduct(i.client, uid, p.id, patch, { fileAtt });
      notes.push(r.product ? ok(tt('cp.pr.fileSaved')) : warn(shop.sayError(tt, r)));
    }
    if (pics.length) {
      const r = await shop.setPreviews(i.client, uid, p.id, pics);
      notes.push(r.product ? ok(tt('cp.pr.picsSaved')) : warn(shop.sayError(tt, r)));
    }
    return show(i, prodView(i, p.id, notes.join('\n')));
  }
  if (act === 'toggle') {
    await busy(i);
    const open = p.status !== 'active';
    const r = await shop.setProductOpen(i.client, uid, p.id, open);
    if (!r.product) return show(i, prodView(i, p.id, warn(shop.sayError(tt, r))));
    return show(i, prodView(i, p.id, ok(tt(open ? 'cp.pr.opened' : 'cp.pr.closed'))));
  }
  if (act === 'del') {
    const e = T.embed(T.COLORS.warn).setTitle(tt('cp.pr.delTitle', { name: p.name }).slice(0, 256)).setDescription(tt('cp.pr.delDesc', { code: p.id }));
    return show(i, {
      embeds: [e],
      components: [row(
        look(new ButtonBuilder().setCustomId(`cp:prod:delok:${p.id}`), tt('cp.pr.delOk'), ButtonStyle.Danger, '🗑️'),
        look(new ButtonBuilder().setCustomId(`cp:prod:view:${p.id}`), tt('cp.back'), ButtonStyle.Secondary, '↩️'))]
    });
  }
  if (act === 'delok') {
    await busy(i);
    const r = await shop.removeProduct(i.client, uid, p.id);
    return show(i, prodList(i, 0, r.name ? ok(tt('cp.pr.deleted', { name: r.name })) : warn(shop.sayError(tt, r))));
  }
  return show(i, prodList(i, 0));
}

// ---------- 2.7: product categories (shop-wide, the products permission) ----------
function catHome(i, notice = '') {
  const tt = I.tr(i);
  const L = tt.lang;
  const list = CAT.list();
  const count = k => tt('cp.c.count', { n: CAT.productsIn(k) });
  const lines = list.map(c => `**${T.catLabel(c.key, L)}** · ${count(c.key)}${c.image ? ' · 🖼️' : ''}`);
  const e = T.embed(T.COLORS.berry).setTitle(`🗂️ ${tt('cp.c.title', { n: list.length, max: CAT.MAX })}`)
    .setDescription((tt('cp.c.desc') + '\n\n' + lines.join('\n')).slice(0, 4096));
  const menu = new StringSelectMenuBuilder().setCustomId('cp:cat:pick').setPlaceholder(tt('cp.c.pick'))
    .addOptions(list.map(c => ({ label: T.catLabel(c.key, L).slice(0, 100), value: c.key, description: count(c.key).slice(0, 100) })));
  return {
    content: notice, embeds: [e],
    components: [row(menu), row(
      look(new ButtonBuilder().setCustomId('cp:cat:add'), tt('cp.c.add'), ButtonStyle.Success, '➕', list.length >= CAT.MAX),
      backTo(tt, 'prod'), homeBtn(tt))]
  };
}

function catView(i, key, notice = '') {
  const tt = I.tr(i);
  const c = CAT.get(key);
  if (!c) return catHome(i, warn(tt('cat.err.gone')));
  const n = CAT.productsIn(key);
  const last = CAT.keys().length <= 1;
  const e = T.embed(T.COLORS.berry).setTitle(`🗂️ ${T.catLabel(key, tt.lang)}`.slice(0, 256))
    .setDescription(tt(n ? 'cp.c.delInUse' : last ? 'cp.c.delLast' : 'cp.c.viewDesc', { n }))
    .addFields(
      { name: tt('cp.c.fTh'), value: T.catLabel(key, 'th').slice(0, 1024), inline: true },
      { name: tt('cp.c.fEn'), value: T.catLabel(key, 'en').slice(0, 1024), inline: true },
      { name: tt('cp.c.fProducts'), value: String(n), inline: true },
      { name: tt('cp.c.fImage'), value: tt(c.image ? 'cp.c.imgSet' : 'cp.c.imgNone'), inline: true }
    );
  return {
    content: notice, embeds: [e],
    components: [
      row(
        look(new ButtonBuilder().setCustomId(`cp:cat:name:${key}`), tt('cp.c.rename'), ButtonStyle.Primary, '✏️'),
        look(new ButtonBuilder().setCustomId(`cp:cat:img:${key}`), tt('cp.c.img'), ButtonStyle.Secondary, '🖼️'),
        look(new ButtonBuilder().setCustomId(`cp:cat:noimg:${key}`), tt('cp.c.noImg'), ButtonStyle.Secondary, '🚫', !c.image),
        look(new ButtonBuilder().setCustomId(`cp:cat:del:${key}`), tt('cp.c.del'), ButtonStyle.Danger, '🗑️', !!n || last)
      ),
      row(look(new ButtonBuilder().setCustomId('cp:cat:home'), tt('cp.back'), ButtonStyle.Secondary, '↩️'), homeBtn(tt))
    ]
  };
}

// the English name to pre-fill: its own, or the built-in one while the category was never renamed (an empty box
// would make English fall back to the Thai name on save)
const enName = c => c.en || (!c.th && I.has(`cat.${c.key}`) ? I.t(`cat.${c.key}`, null, 'en') : '');

// which = 'addm' (a new category) or 'namem:<key>' (rename)
function catNameModal(i, which, title, c = null) {
  const tt = I.tr(i);
  return new ModalBuilder().setCustomId(`cp:cat:${which}`).setTitle(String(title).slice(0, 45)).addLabelComponents(
    textField('f_th', tt('cp.c.fTh'), { value: c ? T.catLabel(c.key, 'th') : '', max: CAT.NAME_MAX, required: true }),
    textField('f_en', tt('cp.c.fEn'), { value: c ? enName(c) : '', max: CAT.NAME_MAX, desc: tt('cp.c.enHelp') }));
}

// the category's forum posts get the new name / cover; a line for the answer when some could not be updated
async function postsNote(i, key) {
  const r = await forum.refreshCategoryPosts(i.client, key);
  return r.fail ? `\n${warn(I.tr(i)('cp.c.postsFail', { n: r.fail }))}` : '';
}

async function onCat(i, act, key) {
  const tt = I.tr(i);
  const say = r => warn(tt(r.errorKey, r.vars || undefined));
  if (act === 'home') return show(i, catHome(i));
  if (act === 'pick') return show(i, catView(i, (i.values || [])[0]));
  if (act === 'view') return show(i, catView(i, key));
  if (act === 'add') {
    if (CAT.keys().length >= CAT.MAX) return show(i, catHome(i, warn(tt('cat.err.full', { max: CAT.MAX }))));
    return i.showModal(catNameModal(i, 'addm', tt('cp.c.addTitle')));
  }
  if (act === 'addm') {
    const r = CAT.add({ th: textOf(i, 'f_th'), en: textOf(i, 'f_en') });
    if (!r.key) return show(i, catHome(i, say(r)));
    T.sendLog(i.client, st('cp.c.logAdd', { id: i.user.id, name: T.catLabel(r.key, I.shopLang()) }));
    return show(i, catView(i, r.key, ok(tt('cp.c.added'))));
  }
  const c = CAT.get(key);
  if (!c) return show(i, catHome(i, warn(tt('cat.err.gone'))));
  if (act === 'name') return i.showModal(catNameModal(i, `namem:${key}`, tt('cp.c.renameTitle', { name: T.catLabel(key, tt.lang) }), c));
  if (act === 'namem') {
    const was = T.catLabel(key, I.shopLang());
    const r = CAT.rename(key, { th: textOf(i, 'f_th'), en: textOf(i, 'f_en') });
    if (!r.ok) return show(i, catView(i, key, say(r)));
    T.sendLog(i.client, st('cp.c.logRename', { id: i.user.id, was, name: T.catLabel(key, I.shopLang()) }));
    await busy(i);
    return show(i, catView(i, key, ok(tt('cp.c.renamed')) + await postsNote(i, key)));
  }
  if (act === 'img') {
    return i.showModal(new ModalBuilder().setCustomId(`cp:cat:imgm:${key}`).setTitle(tt('cp.c.imgTitle', { name: T.catLabel(key, tt.lang) }).slice(0, 45))
      .addLabelComponents(fileField('f_file', tt('cp.c.imgField'), { desc: tt('cp.c.imgHelp') })));
  }
  if (act === 'imgm') {
    const att = firstFile(i, 'f_file');
    if (!att || !T.isImageAtt(att)) return show(i, catView(i, key, warn(tt('ct.imgType'))));
    if (att.size > 8 * T.MB) return show(i, catView(i, key, warn(tt('ct.imgSize'))));
    await busy(i);
    let ref;
    try {
      ref = await T.storeAttachment(i.client, att, st('cp.c.storeImg', { name: T.catLabel(key, I.shopLang()) }), i.user.id);
    } catch (err) {
      return show(i, catView(i, key, warn(err.message)));
    }
    CAT.setImage(key, ref);
    return show(i, catView(i, key, ok(tt('cp.c.imgSaved')) + await postsNote(i, key)));
  }
  if (act === 'noimg') {
    CAT.setImage(key, null);
    await busy(i);
    return show(i, catView(i, key, ok(tt('cp.c.imgRemoved')) + await postsNote(i, key)));
  }
  if (act === 'del') {
    const name = T.catLabel(key, I.shopLang());
    const r = CAT.remove(key);
    if (!r.ok) return show(i, catView(i, key, say(r)));
    forum.forgetCategory(key);
    T.sendLog(i.client, st('cp.c.logDel', { id: i.user.id, name }));
    return show(i, catHome(i, ok(tt('cp.c.deleted', { name }))));
  }
  return show(i, catHome(i));
}

// ---------- posting panels ----------
function postView(i, notice = '') {
  const tt = I.tr(i);
  const L = tt.lang;
  const s = db.getSettings();
  const front = s.storefront && s.storefront.channelId;
  const e = T.embed(T.COLORS.berry).setTitle(`${ICON.post} ${tt('cp.sec.post')}`)
    .setDescription(tt('cp.po.desc') + '\n\n' + (front ? tt('cp.po.front', { ch: front }) : tt('cp.po.noFront')));
  const menu = new StringSelectMenuBuilder().setCustomId('cp:post:kind').setPlaceholder(tt('cp.po.pick'))
    .addOptions(content.PANEL_KINDS.map(k => ({ label: content.tplLabel(k, L).slice(0, 100), value: k })));
  return {
    content: notice, embeds: [e],
    components: [row(menu), row(
      look(new ButtonBuilder().setCustomId('cp:post:sync'), tt('cp.po.sync'), ButtonStyle.Secondary, '🔄'),
      homeBtn(tt))]
  };
}

// 2.7.6 "Update all panels": the storefront panel and every panel posted in this server, also ones from older
// versions found in the rooms' recent messages; answers how each one went
async function updatePanels(i) {
  const tt = I.tr(i);
  const wait = guard.cooldown(`panels:${i.guild.id}:${i.user.id}`, 10e3);
  if (wait) return warn(tt('ct.refreshWait', { s: Math.ceil(wait / 1000) }));
  await busy(i);
  const r = await storefront.refresh(i.client, i.guild);
  return `${ok(tt('cp.po.synced'))}\n${storefront.report(r, tt.lang)}`.slice(0, 2000);
}

async function onPost(i, act, kind) {
  const tt = I.tr(i);
  if (act === 'kind') {
    const k = i.values[0];
    if (!content.PANEL_KINDS.includes(k)) return show(i, postView(i));
    const ch = new ChannelSelectMenuBuilder().setCustomId(`cp:post:ch:${k}`).setPlaceholder(tt('cp.po.pickCh'))
      .setChannelTypes(ChannelType.GuildText, ChannelType.GuildAnnouncement).setMinValues(1).setMaxValues(1);
    const e = T.embed(T.COLORS.berry).setTitle(`${ICON.post} ${content.tplLabel(k, tt.lang)}`).setDescription(tt('cp.po.where'));
    return show(i, { embeds: [e], components: [row(ch), row(backTo(tt, 'post'), homeBtn(tt))] });
  }
  if (act === 'ch') {
    if (!content.PANEL_KINDS.includes(kind)) return show(i, postView(i));
    const id = (i.values || [])[0];
    const channel = id ? (i.guild.channels.cache.get(id) || await i.guild.channels.fetch(id).catch(() => null)) : null;
    if (!channel) return show(i, postView(i, warn(tt('cp.r.gone'))));
    await busy(i);
    const r = await content.postPanelTo(i.client, i.guild, i.user.id, channel, kind, I.shopLang());
    return show(i, postView(i, r.url ? ok(tt('cp.po.posted', { url: r.url })) : warn(tt(r.errorKey, r.vars || undefined))));
  }
  if (act === 'sync') return show(i, postView(i, await updatePanels(i)));
  return show(i, postView(i));
}

// ---------- role permissions (shop owner) ----------
function rolesView(i, notice = '') {
  const tt = I.tr(i);
  const pick = new RoleSelectMenuBuilder().setCustomId('cp:role:pick').setPlaceholder(tt('cp.ro.pick')).setMinValues(1).setMaxValues(1);
  return { content: notice, embeds: [staff.staffEmbed(i.guild, tt.lang)], components: [row(pick), row(homeBtn(tt))] };
}

function roleView(i, role, notice = '') {
  const tt = I.tr(i);
  const L = tt.lang;
  const cur = (db.getSettings().staffRoles || {})[role.id] || [];
  const keys = ['all', ...P.PERM_KEYS];
  const menu = new StringSelectMenuBuilder().setCustomId(`cp:role:set:${role.id}`).setPlaceholder(tt('cp.ro.perms'))
    .setMinValues(0).setMaxValues(keys.length)
    .addOptions(keys.map(k => ({ label: P.permLabel(k, L).slice(0, 100), value: k, default: cur.includes(k) })));
  const e = T.embed(T.COLORS.berry).setTitle(tt('cp.ro.title', { role: role.name }).slice(0, 256)).setDescription(tt('cp.ro.desc', { role: role.id }));
  return { content: notice, embeds: [e], components: [row(menu), row(backTo(tt, 'roles'), homeBtn(tt))] };
}

async function onRole(i, act, roleId) {
  const tt = I.tr(i);
  const id = act === 'pick' ? (i.values || [])[0] : roleId;
  const role = id && i.guild.roles.cache.get(id);
  if (!role) return show(i, rolesView(i, warn(tt('cp.ro.gone'))));
  if (role.id === i.guild.id) return show(i, rolesView(i, warn(tt('sf.noEveryone'))));
  if (role.managed) return show(i, rolesView(i, warn(tt('sf.managed'))));
  if (act === 'pick') return show(i, roleView(i, role));
  if (act === 'set') {
    const list = staff.setRolePerms(role.id, i.values || []);
    const sl = I.shopLang();
    T.sendLog(i.client, st('cp.logRole', { id: i.user.id, role: role.id, perms: list.map(k => P.permLabel(k, sl)).join(', ') || '-' }));
    const big = role.members && role.members.size > 20 ? tt('sf.bigRole', { n: role.members.size }) : '';
    return show(i, rolesView(i, ok(tt(list.length ? 'cp.ro.saved' : 'cp.ro.removed', { role: role.id })) + big));
  }
  return show(i, rolesView(i));
}

// ---------- shop and bot ----------
function shopView(i, notice = '') {
  const tt = I.tr(i);
  const L = tt.lang;
  const s = db.getSettings();
  const me = i.guild.members.me;
  const main = db.mainGuildId();
  const mainGuild = main && i.client.guilds.cache.get(main);
  const e = T.embed(T.COLORS.berry).setTitle(`${ICON.shop} ${tt('cp.sec.shop')}`).setDescription(tt('cp.s.desc'))
    .addFields(
      { name: tt('pf.fShop'), value: T.brand(), inline: true },
      { name: tt('pf.fAccount'), value: i.client.user.username, inline: true },
      { name: tt('pf.fNick'), value: (me && me.nickname) || tt('pf.nickNone'), inline: true },
      { name: tt('cp.s.fLang'), value: tt('lang.' + I.shopLang(s)), inline: true },
      { name: tt('cp.s.fFollow'), value: tt(s.followUserLang === false ? 'lang.fixed' : 'lang.follow'), inline: true },
      { name: tt('cp.s.fMain'), value: mainGuild ? mainGuild.name : tt('cp.s.noMain') }
    );
  const prof = P.can(i, 'profile');
  const set = P.can(i, 'settings');
  const own = P.isOwner(i);
  const lang = new StringSelectMenuBuilder().setCustomId('cp:shop:lang').setPlaceholder(tt('cp.s.fLang')).setDisabled(!set)
    .addOptions(I.LANGS.map(lg => ({ label: tt('lang.' + lg), value: lg, default: I.shopLang(s) === lg })));
  return {
    content: notice, embeds: [e],
    components: [
      row(
        look(new ButtonBuilder().setCustomId('cp:shop:names'), tt('cp.s.names'), ButtonStyle.Primary, '✏️', !prof),
        look(new ButtonBuilder().setCustomId('cp:shop:follow'), tt(s.followUserLang === false ? 'cp.s.toFollow' : 'cp.s.toFixed'), ButtonStyle.Secondary, '🌐', !set),
        look(new ButtonBuilder().setCustomId('cp:shop:pts'), tt('cp.pt.btn'), ButtonStyle.Secondary, '💰', !P.can(i, 'money_edit')),
        look(new ButtonBuilder().setCustomId('cp:shop:main'), tt('cp.s.main'), ButtonStyle.Secondary, '⭐', !own || main === i.guild.id),
        look(new ButtonBuilder().setCustomId('cp:shop:wipe'), tt('cp.w.open'), ButtonStyle.Danger, '🧹', !own)
      ),
      row(lang),
      row(homeBtn(tt))
    ]
  };
}

// ---------- a member's points (2.7.6: in place of the staff-cap button) ----------
const isUserId = id => /^\d{5,25}$/.test(String(id || ''));

function ptsPick(i, notice = '') {
  const tt = I.tr(i);
  const limit = P.isOwner(i) ? '' : '\n-# ' + tt('cp.pt.limit', { cap: T.pts(db.getSettings().moneyCap, tt.lang) });
  const e = T.embed(T.COLORS.berry).setTitle(`💰 ${tt('cp.pt.title')}`).setDescription(tt('cp.pt.desc') + limit);
  const pick = new UserSelectMenuBuilder().setCustomId('cp:shop:ptspick').setPlaceholder(tt('cp.pt.pick')).setMinValues(1).setMaxValues(1);
  return { content: notice, embeds: [e], components: [row(pick), row(backTo(tt, 'shop'), homeBtn(tt))] };
}

function ptsView(i, uid, notice = '') {
  const tt = I.tr(i);
  const e = T.embed(T.COLORS.berry).setTitle(`💰 ${tt('cp.pt.title')}`)
    .setDescription(tt('cp.pt.member', { id: uid, pts: T.pts(db.getWallet(uid).points, tt.lang) }));
  return {
    content: notice, embeds: [e],
    components: [row(
      look(new ButtonBuilder().setCustomId(`cp:shop:ptsadd:${uid}`), tt('cp.pt.add'), ButtonStyle.Success, '➕'),
      look(new ButtonBuilder().setCustomId(`cp:shop:ptsdel:${uid}`), tt('cp.pt.del'), ButtonStyle.Danger, '➖'),
      look(new ButtonBuilder().setCustomId('cp:shop:pts'), tt('cp.pt.other'), ButtonStyle.Secondary, '👤')
    ), row(backTo(tt, 'shop'), homeBtn(tt))]
  };
}

async function onPoints(i, act, uid) {
  const tt = I.tr(i);
  if (act === 'pts') return show(i, ptsPick(i));
  if (act === 'ptspick') {
    const id = (i.values || [])[0];
    if (!isUserId(id)) return show(i, ptsPick(i));
    const u = i.users && typeof i.users.get === 'function' ? i.users.get(id) : null;
    if (u && u.bot) return show(i, ptsPick(i, warn(tt('m.noBot'))));
    return show(i, ptsView(i, id));
  }
  if (!isUserId(uid)) return show(i, ptsPick(i));
  const adding = act === 'ptsadd' || act === 'ptsaddm';
  if (act === 'ptsadd' || act === 'ptsdel') {
    return i.showModal(new ModalBuilder().setCustomId(`cp:shop:${act}m:${uid}`).setTitle(tt(adding ? 'cp.pt.add' : 'cp.pt.del').slice(0, 45)).addLabelComponents(
      textField('f_amount', tt('cp.pt.fAmount'), { max: 9, required: true, desc: tt('cp.pt.amountHelp') }),
      textField('f_reason', tt('cp.pt.fReason'), { max: 200, desc: tt('cp.pt.reasonHelp') })));
  }
  const n = wholeNumber(textOf(i, 'f_amount'));
  if (n == null || n < 1 || n > 1000000) return show(i, ptsView(i, uid, warn(tt('cp.pt.badAmount'))));
  const r = wallet.staffChange(i.client, {
    by: i.user.id, owner: P.isOwner(i), target: { id: uid, bot: false }, amount: n, adding, reason: textOf(i, 'f_reason').trim(), lang: tt.lang
  });
  return show(i, ptsView(i, uid, r.error ? warn(r.error) : ok(r.done)));
}

function setPresence(client) {
  if (client.user && typeof client.user.setPresence === 'function') {
    client.user.setPresence({ activities: [{ name: st('presence'), type: ActivityType.Custom }], status: 'online' });
  }
}

async function onShop(i, act, a) {
  const tt = I.tr(i);
  const s = db.getSettings();
  if (/^pts/.test(act)) return onPoints(i, act, a);
  if (act === 'names') {
    const me = i.guild.members.me;
    return i.showModal(new ModalBuilder().setCustomId('cp:shop:namesm').setTitle(tt('cp.s.namesTitle').slice(0, 45)).addLabelComponents(
      textField('f_shop', tt('cp.s.fShop'), { value: T.brand(), max: 60, required: true }),
      textField('f_bot', tt('cp.s.fBot'), { value: i.client.user.username, min: 2, max: 32, required: true, desc: tt('cp.s.botHelp') }),
      textField('f_nick', tt('cp.s.fNick'), { value: (me && me.nickname) || '', max: 32, desc: tt('cp.s.nickHelp') }),
      fileField('f_avatar', tt('cp.s.fAvatar'), { min: 0, max: 1, required: false, desc: tt('cp.s.avatarHelp') })));
  }
  if (act === 'namesm') {
    const me = i.guild.members.me;
    const shopName = textOf(i, 'f_shop').trim();
    const botName = textOf(i, 'f_bot').trim();
    const nick = textOf(i, 'f_nick').trim();
    const avatarAtt = firstFile(i, 'f_avatar');
    const change = {
      shopName: shopName && shopName !== T.brand() ? shopName : '',
      botName: botName && botName !== i.client.user.username ? botName : '',
      nickname: nick !== ((me && me.nickname) || '') ? nick : null,
      avatarAtt, byName: i.user.username
    };
    if (!change.shopName && !change.botName && change.nickname == null && !avatarAtt) return show(i, shopView(i, tt('cp.noChange')));
    await busy(i);
    const r = await staff.applyProfile(i.client, i.guild, i.user.id, change, tt.lang);
    return show(i, shopView(i, r.errorKey ? warn(tt(r.errorKey, r.vars || undefined)) : r.lines.join('\n').slice(0, 2000)));
  }
  if (act === 'lang') {
    const lang = i.values[0] === 'en' ? 'en' : 'th';
    if (I.shopLang(s) === lang) return show(i, shopView(i, tt('cp.noChange')));
    db.updateSettings({ language: lang });
    T.sendLog(i.client, st('se.log', { id: i.user.id, keys: 'language' }));
    setPresence(i.client);
    storefront.sync(i.client, null); // the language is shop-wide: every server's storefront
    return show(i, shopView(i, ok(`${tt('lang.saved')}\n${tt('lang.note')}`)));
  }
  if (act === 'follow') {
    db.updateSettings({ followUserLang: s.followUserLang === false });
    T.sendLog(i.client, st('se.log', { id: i.user.id, keys: 'followUserLang' }));
    return show(i, shopView(i, ok(tt('lang.saved'))));
  }
  if (act === 'cap') {
    return i.showModal(new ModalBuilder().setCustomId('cp:shop:capm').setTitle(tt('cp.s.capTitle').slice(0, 45)).addLabelComponents(
      textField('f_cap', tt('cp.s.fCap'), { value: String(s.moneyCap), max: 9, required: true, desc: tt('cp.s.capHelp') })));
  }
  if (act === 'capm') {
    const n = wholeNumber(textOf(i, 'f_cap'));
    if (n == null) return show(i, shopView(i, warn(tt('cp.badNumber'))));
    db.updateSettings({ moneyCap: n });
    T.sendLog(i.client, st('sf.logCap', { id: i.user.id, pts: T.pts(n, I.shopLang()) }));
    return show(i, shopView(i, ok(tt('sf.capSet', { pts: T.pts(n, tt.lang) }))));
  }
  if (act === 'main') {
    const e = T.embed(T.COLORS.warn).setTitle(tt('cp.s.mainTitle')).setDescription(tt('cp.s.mainDesc', { server: i.guild.name }));
    return show(i, {
      embeds: [e],
      components: [row(
        look(new ButtonBuilder().setCustomId('cp:shop:mainok'), tt('cp.s.mainOk'), ButtonStyle.Danger, '⭐', db.mainGuildId() === i.guild.id),
        backTo(tt, 'shop'))]
    });
  }
  if (act === 'mainok') {
    db.updateSettings({ shopGuildId: i.guild.id });
    T.sendLog(i.client, st('cp.logMain', { id: i.user.id, server: i.guild.name }));
    return show(i, shopView(i, ok(tt('cp.s.mainSet', { server: i.guild.name }))));
  }
  if (act === 'wipe') {
    const e = T.embed(T.COLORS.warn).setTitle(tt('cp.w.title')).setDescription(tt('cp.w.desc'));
    const pick = new UserSelectMenuBuilder().setCustomId('cp:shop:wipepick').setPlaceholder(tt('cp.w.pick')).setMinValues(1).setMaxValues(1);
    return show(i, { embeds: [e], components: [row(pick), row(backTo(tt, 'shop'), homeBtn(tt))] });
  }
  if (act === 'wipepick') {
    const uid = (i.values || [])[0];
    if (!uid) return show(i, shopView(i));
    const m = db.memberSummary(uid);
    const empty = !m.points && !m.history && !m.owned;
    const e = T.embed(T.COLORS.warn).setTitle(tt('cp.w.confirmTitle'))
      .setDescription(tt(empty ? 'cp.w.nothing' : 'cp.w.confirmDesc', { id: uid }) + (m.openOrders ? '\n\n' + warn(tt('cp.w.openOrders', { n: m.openOrders })) : ''))
      .addFields(
        { name: tt('cp.w.fPoints'), value: T.pts(m.points, tt.lang), inline: true },
        { name: tt('cp.w.fHistory'), value: String(m.history), inline: true },
        { name: tt('cp.w.fOwned'), value: String(m.owned), inline: true }
      );
    const buttons = empty ? [] : [look(new ButtonBuilder().setCustomId(`cp:shop:wipeok:${uid}`), tt('cp.w.ok'), ButtonStyle.Danger, '🧹')];
    return show(i, { embeds: [e], components: [row(...buttons, look(new ButtonBuilder().setCustomId('cp:shop:wipe'), tt('cp.back'), ButtonStyle.Secondary, '↩️'))] });
  }
  if (act === 'wipeok') {
    if (!a || !/^[\w-]{1,40}$/.test(a)) return show(i, shopView(i));
    await busy(i);
    let r;
    try {
      r = db.wipeMember(a);
    } catch (err) {
      return show(i, shopView(i, warn(tt(err.message === 'NO_BACKUP' ? 'cp.w.noBackup' : 'cp.w.fail', { err: err.message }))));
    }
    T.sendLog(i.client, st('cp.w.log', { by: i.user.id, id: a, pts: T.pts(r.points, I.shopLang()), history: r.history, owned: r.owned }));
    return show(i, shopView(i, ok(tt('cp.w.done', { id: a, pts: T.pts(r.points, tt.lang), history: r.history, owned: r.owned }))));
  }
  return show(i, shopView(i));
}

// ---------- router: every cp: button, menu and pop-up ----------
async function handle(i) {
  const tt = I.tr(i);
  if (!i.guild) return i.reply({ content: tt('cp.guildOnly'), flags: MessageFlags.Ephemeral });
  const parts = i.customId.split(':');
  const [, area, act, a, b] = parts;
  if (area === 'home') return show(i, home(i));
  if (area === 'sec') {
    if (!SECTIONS.includes(act)) return show(i, home(i));
    if (!allowed(i, act)) return P.denied(i, act === 'shop' ? 'settings' : NEED[act]);
    switch (act) {
      case 'text': return show(i, textHome(i));
      case 'find': return show(i, findHome(i));
      case 'post': return show(i, postView(i));
      case 'rooms': return show(i, roomsView(i, 1));
      case 'pay': return show(i, payView(i));
      case 'prod': return show(i, prodList(i, 0));
      case 'roles': return show(i, rolesView(i));
      case 'shop': return show(i, shopView(i));
    }
  }
  const need = area === 'shop' ? SHOP_NEED[act] : NEED[area];
  if (!need) return show(i, home(i));
  if (!P.can(i, need)) return P.denied(i, need);
  switch (area) {
    case 'text': return onText(i, act, a, b);
    case 'find': return onFind(i, act, parts);
    case 'rooms': case 'room': return onRooms(i, area, act, a);
    case 'pay': return onPay(i, act);
    case 'prod': return onProd(i, act, a);
    case 'cat': return onCat(i, act, a);
    case 'post': return onPost(i, act, a);
    case 'role': return onRole(i, act, a);
    case 'shop': return onShop(i, act, a);
  }
  return show(i, home(i));
}

module.exports = { home, handle, pinnedMessage, wholeNumber };
