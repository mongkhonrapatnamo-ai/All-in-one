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

const MAX_FILES_TOTAL = 20 * T.MB;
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

function checkFiles(files, guild) {
  const limit = Math.min(uploadLimit(guild), 25 * T.MB);
  const big = files.find(a => a.size > limit);
  if (big) return `\`${big.name}\` ใหญ่ ${(big.size / T.MB).toFixed(1)}MB เกินที่ส่งได้ (${limit / T.MB}MB) ค่ะ`;
  const total = files.reduce((s, a) => s + a.size, 0);
  if (total > MAX_FILES_TOTAL) return `ไฟล์รวมกัน ${(total / T.MB).toFixed(1)}MB ใหญ่เกินไป รวมกันได้ไม่เกิน 20MB ค่ะ`;
  return null;
}

function buttonsFor(kind) {
  if (kind === 'shop') {
    return [new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId('shop:home').setLabel('ดูสินค้า').setStyle(ButtonStyle.Primary),
      new ButtonBuilder().setCustomId('topup:panel').setLabel('เติมเงิน').setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('wallet:me').setLabel('เช็คเงิน').setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('lib:home').setLabel('คลังของฉัน').setStyle(ButtonStyle.Secondary))];
  }
  if (kind === 'topup') return wallet.topupButtons();
  if (kind === 'ticket') return tickets.panelRow();
  if (kind === 'addon') return orders.panelRow();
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

async function panelMessage(client, guild, kind) {
  const vars = kind === 'topup' ? { โหมดซอง: db.getSettings().topupMode === 'manual' ? 'แอดมินยืนยัน' : 'เข้าทันที' } : {};
  const text = await TPL.render(kind, guild, vars);
  const img = await panelImage(client, kind);
  return {
    embeds: [new EmbedBuilder().setColor(T.COLORS.pink).setImage(`attachment://${img.name}`), T.embed().setDescription(text)],
    components: buttonsFor(kind),
    files: [img.file],
    allowedMentions: { parse: [] }
  };
}

// ---------- /โพสต์แผง ----------
async function postPanel(i) {
  const kind = i.options.getString('แผง');
  const channel = i.options.getChannel('ห้อง') || i.channel;
  const perms = channel.permissionsFor(i.guild.members.me);
  if (!perms || !perms.has(['ViewChannel', 'SendMessages', 'EmbedLinks', 'AttachFiles'])) {
    return i.reply({ content: `บอทไม่มีสิทธิ์ส่งข้อความ ฝังลิงก์ หรือแนบไฟล์ใน <#${channel.id}> ค่ะ`, flags: T.EPHEMERAL });
  }
  const wait = guard.cooldown(`panel:${i.user.id}`, 20e3);
  if (wait) return i.reply({ content: `โพสต์แผงถี่เกินไป รออีก ${Math.ceil(wait / 1000)} วินาทีน้า`, flags: T.EPHEMERAL });
  await i.deferReply({ flags: T.EPHEMERAL });
  const msg = await channel.send(await panelMessage(i.client, i.guild, kind));
  T.sendLog(i.client, `<@${i.user.id}> โพสต์แผง **${TPL.INFO[kind].label}** ใน <#${channel.id}>`);
  return i.editReply(`โพสต์แผงแล้วค่ะ ${msg.url}\n-# แก้ข้อความแผงนี้ภายหลัง: \`/ประกาศ แก้ไข ลิงก์:${msg.url}\` · แก้ข้อความแผงที่จะโพสต์ครั้งต่อไป: \`/ข้อความ แก้\``);
}

// ---------- /ประกาศ ----------
function annModal(id, title, { heading = '', body = '' } = {}) {
  const h = new TextInputBuilder().setCustomId('heading').setLabel('หัวข้อ (เว้นว่างได้)')
    .setStyle(TextInputStyle.Short).setRequired(false).setMaxLength(256);
  const b = new TextInputBuilder().setCustomId('body').setLabel('ข้อความ (ใส่ :ชื่ออีโมจิ: ได้)')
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
  const sub = i.options.getSubcommand();
  const o = i.options;
  const atts = filesFromOptions(o);
  const bad = checkFiles(atts, i.guild);
  if (bad) return i.reply({ content: bad, flags: T.EPHEMERAL });

  if (sub === 'โพสต์') {
    const channel = o.getChannel('ห้อง') || i.channel;
    const perms = channel.permissionsFor(i.guild.members.me);
    if (!perms || !perms.has(['ViewChannel', 'SendMessages', 'EmbedLinks', 'AttachFiles'])) {
      return i.reply({ content: `บอทไม่มีสิทธิ์โพสต์ใน <#${channel.id}> ค่ะ`, flags: T.EPHEMERAL });
    }
    const ping = o.getString('แท็ก') || 'none';
    if (ping !== 'none' && !P.can(i, 'mention')) return P.denied(i, 'mention');
    setPending(i.user.id, {
      kind: 'ann', channelId: channel.id, ping, buttons: o.getString('ปุ่ม') || 'none',
      rights: o.getBoolean('ใส่สิทธิ์ผู้ซื้อ') !== false,
      files: atts.map(a => ({ url: a.url, name: a.name, size: a.size, contentType: a.contentType }))
    });
    return i.showModal(annModal('ann:post', 'เขียนประกาศ'));
  }

  // แก้ไข: works for announcements and panels the bot posted
  const m = String(o.getString('ลิงก์') || '').match(/channels\/(\d+)\/(\d+)\/(\d+)/);
  if (!m || m[1] !== i.guildId) return i.reply({ content: 'ใส่ลิงก์ข้อความของบอทในเซิร์ฟนี้ค่ะ (คลิกขวาที่ข้อความ > คัดลอกลิงก์ข้อความ)', flags: T.EPHEMERAL });
  const ch = await i.client.channels.fetch(m[2]).catch(() => null);
  const msg = ch && ch.messages ? await ch.messages.fetch(m[3]).catch(() => null) : null;
  if (!msg) return i.reply({ content: 'หาข้อความนี้ไม่เจอค่ะ', flags: T.EPHEMERAL });
  if (msg.author.id !== i.client.user.id) return i.reply({ content: 'แก้ได้เฉพาะข้อความที่บอทโพสต์ค่ะ', flags: T.EPHEMERAL });
  const textIndex = Math.max(0, msg.embeds.findIndex(e => e.description));
  const te = msg.embeds[textIndex];
  setPending(i.user.id, {
    kind: 'annedit', channelId: ch.id, messageId: msg.id, textIndex,
    files: atts.map(a => ({ url: a.url, name: a.name, size: a.size, contentType: a.contentType }))
  });
  return i.showModal(annModal('ann:edit', 'แก้ไขข้อความ', { heading: (te && te.title) || '', body: (te && te.description) || '' }));
}

async function announceModal(i) {
  const p = takePending(i.user.id);
  if (!p) return i.reply({ content: 'หมดเวลาแล้ว พิมพ์คำสั่งใหม่อีกครั้งน้า', flags: T.EPHEMERAL });
  if (!P.can(i, 'panels')) return P.denied(i, 'panels');
  await i.deferReply({ flags: T.EPHEMERAL });
  const heading = i.fields.getTextInputValue('heading').trim();
  let body = i.fields.getTextInputValue('body').trim().replace(/\\n/g, '\n');

  if (p.kind === 'ann') {
    if (p.rights) body += `\n\n**สิทธิ์ของผู้ซื้อ**\n${TPL.fill(TPL.get('rights'), {})}`;
    const text = (await TPL.emojify(body, i.guild)).slice(0, 4096);
    const main = T.embed().setDescription(text);
    if (heading) main.setTitle(heading.slice(0, 256));
    const ch = await i.client.channels.fetch(p.channelId).catch(() => null);
    if (!ch) return i.editReply('หาห้องไม่เจอแล้วค่ะ');
    const { files, extra } = layoutFiles(main, p.files, `https://discord.com/channels/${i.guildId}/${ch.id}`);
    const content = p.ping === 'everyone' ? '@everyone' : p.ping === 'here' ? '@here' : undefined;
    const msg = await ch.send({
      content, embeds: [main, ...extra], files,
      components: p.buttons !== 'none' ? buttonsFor(p.buttons) : [],
      allowedMentions: { parse: content ? ['everyone'] : [] }
    });
    T.sendLog(i.client, `<@${i.user.id}> โพสต์ประกาศใน <#${ch.id}>${content ? ` (แท็ก ${content})` : ''} ${msg.url}`);
    return i.editReply(`โพสต์ประกาศแล้วค่ะ ${msg.url}\n-# แก้ภายหลัง: \`/ประกาศ แก้ไข ลิงก์:${msg.url}\``);
  }

  // edit
  const ch = await i.client.channels.fetch(p.channelId).catch(() => null);
  const msg = ch ? await ch.messages.fetch(p.messageId).catch(() => null) : null;
  if (!msg) return i.editReply('หาข้อความไม่เจอแล้วค่ะ');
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
  T.sendLog(i.client, `<@${i.user.id}> แก้ไขข้อความ ${msg.url}`);
  return i.editReply(`แก้ไขแล้วค่ะ ${msg.url}`);
}

// ---------- /ข้อความ ----------
async function textCommand(i) {
  const sub = i.options.getSubcommand();
  const kind = i.options.getString('ชนิด');

  if (sub === 'ตัวแปร') {
    const lines = Object.entries(TPL.INFO).map(([k, v]) =>
      `**${v.label}**${TPL.isCustom(k) ? ' · แก้แล้ว' : ''}\n${v.vars.map(x => `\`{${x}}\``).join(' ')}`);
    return i.reply({
      embeds: [T.embed(T.COLORS.berry).setTitle('ตัวแปรที่ใช้ในข้อความได้').setDescription(
        lines.join('\n\n') +
        '\n\n**อีโมจิ** พิมพ์ `:ชื่อ:` เช่น `:note2:` `:fire~1:` บอทเปลี่ยนเป็นอีโมจิของเซิร์ฟให้เอง\n' +
        'ถ้าขึ้นผิดตัว ใช้ `/ข้อความ อีโมจิ ชื่อ:fire~1 อีโมจิ:` แล้ววางอีโมจิตัวที่ถูก\n' +
        '-# ขึ้นบรรทัดใหม่ในช่องข้อความได้ตามปกติ')],
      flags: T.EPHEMERAL
    });
  }

  if (sub === 'อีโมจิ') {
    const name = i.options.getString('ชื่อ').replace(/^:|:$/g, '').trim();
    const value = i.options.getString('อีโมจิ').trim();
    if (!/^[A-Za-z0-9_]{2,32}(~\d{1,2})?$/.test(name)) return i.reply({ content: 'ชื่ออีโมจิใช้ได้แค่ a-z 0-9 _ เช่น `fire~1`', flags: T.EPHEMERAL });
    const map = { ...(db.getSettings().emojis || {}) };
    if (value === '-') delete map[name];
    else if (/^<a?:[A-Za-z0-9_]{2,32}:\d{15,22}>$/.test(value) || value.length <= 8) map[name] = value;
    else return i.reply({ content: 'วางอีโมจิตัวเดียว เช่น <:fire:123456789012345678> หรือพิมพ์ - เพื่อลบค่ะ', flags: T.EPHEMERAL });
    db.updateSettings({ emojis: map });
    TPL.clearEmojiCache();
    return i.reply({ content: value === '-' ? `ลบ \`:${name}:\` แล้วค่ะ` : `\`:${name}:\` จะใช้ ${value} ค่ะ`, flags: T.EPHEMERAL });
  }

  if (sub === 'รีเซ็ต') {
    TPL.set(kind, null);
    T.sendLog(i.client, `<@${i.user.id}> รีเซ็ตข้อความ **${TPL.INFO[kind].label}** กลับเป็นค่าเริ่มต้น`);
    return i.reply({ content: `รีเซ็ต **${TPL.INFO[kind].label}** กลับเป็นข้อความเริ่มต้นแล้วค่ะ${kind === 'product' || kind === 'rights' ? '\n-# โพสต์สินค้าเก่าจะเปลี่ยนตามเมื่อใช้ `/ข้อความ อัปเดตโพสต์`' : ''}`, flags: T.EPHEMERAL });
  }

  if (sub === 'ลบรูป') {
    const imgs = { ...(db.getSettings().panelImages || {}) };
    delete imgs[kind];
    db.updateSettings({ panelImages: imgs });
    return i.reply({ content: `แผง **${TPL.INFO[kind].label}** กลับไปใช้แบนเนอร์โลโก้แล้วค่ะ`, flags: T.EPHEMERAL });
  }

  if (sub === 'อัปเดตโพสต์') {
    const wait = guard.cooldown('refreshAll', 5 * 60e3);
    if (wait) return i.reply({ content: `เพิ่งอัปเดตไป รออีก ${Math.ceil(wait / 1000)} วินาทีน้า`, flags: T.EPHEMERAL });
    await i.deferReply({ flags: T.EPHEMERAL });
    const { refreshAllPosts } = require('./shop.js');
    const r = await refreshAllPosts(i.client);
    return i.editReply(`อัปเดตโพสต์สินค้า ${r.ok} โพสต์${r.fail ? ` · หาไม่เจอ ${r.fail} โพสต์` : ''} ค่ะ`);
  }

  // แก้
  const att = i.options.getAttachment('รูป');
  if (att) {
    if (!TPL.INFO[kind].panel) return i.reply({ content: 'ใส่รูปได้เฉพาะแผง (ร้านค้า เติมเงิน สั่งทำงาน) ค่ะ', flags: T.EPHEMERAL });
    if (!T.isImageAtt(att)) return i.reply({ content: 'รูปแผงต้องเป็น png jpg gif หรือ webp ค่ะ', flags: T.EPHEMERAL });
    if (att.size > 8 * T.MB) return i.reply({ content: 'รูปแผงต้องไม่เกิน 8MB ค่ะ', flags: T.EPHEMERAL });
  }
  setPending(i.user.id, { kind: 'tpl', type: kind, att: att ? { url: att.url, name: att.name, size: att.size } : null });
  return i.showModal(new ModalBuilder().setCustomId('tpl:modal').setTitle(`แก้ ${TPL.INFO[kind].label}`.slice(0, 45)).addComponents(
    new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('text')
      .setLabel('ข้อความ ({ตัวแปร} และ :อีโมจิ: ใช้ได้)').setStyle(TextInputStyle.Paragraph)
      .setRequired(true).setMaxLength(4000).setValue(TPL.get(kind).slice(0, 4000)))));
}

async function textModal(i) {
  const p = takePending(i.user.id);
  if (!p || p.kind !== 'tpl') return i.reply({ content: 'หมดเวลาแล้ว พิมพ์คำสั่งใหม่อีกครั้งน้า', flags: T.EPHEMERAL });
  if (!P.can(i, 'panels')) return P.denied(i, 'panels');
  await i.deferReply({ flags: T.EPHEMERAL });
  const text = i.fields.getTextInputValue('text').replace(/\r\n/g, '\n').trim();
  TPL.set(p.type, text);
  let imgNote = '';
  if (p.att) {
    try {
      const ref = await T.storeAttachment(i.client, p.att, `รูปแผง ${TPL.INFO[p.type].label}`, i.user.id);
      db.updateSettings({ panelImages: { ...(db.getSettings().panelImages || {}), [p.type]: ref } });
      imgNote = '\nเปลี่ยนรูปแผงแล้ว';
    } catch (err) {
      imgNote = `\nบันทึกรูปไม่ได้: ${err.message}`;
    }
  }
  T.sendLog(i.client, `<@${i.user.id}> แก้ข้อความ **${TPL.INFO[p.type].label}**${imgNote ? ' และรูป' : ''}`);
  // preview with sample values so staff see the emoji and layout right away
  const sample = {
    สินค้า: 'ตัวอย่างสินค้า', รหัส: 'MV-0001', สิทธิ์สินค้า: T.MODES.repeat, ราคา: T.pts(150), คงเหลือ: T.pts(350),
    หมวด: T.CATEGORIES.addon, รายละเอียด: 'รายละเอียดสินค้าตัวอย่าง', เวอร์ชัน: 'รองรับเวอร์ชัน : 1.21+', เลขรายการ: 'TX000123',
    โหมดซอง: db.getSettings().topupMode === 'manual' ? 'แอดมินยืนยัน' : 'เข้าทันที'
  };
  const preview = await TPL.render(p.type, i.guild, sample);
  const after = TPL.INFO[p.type].panel
    ? 'แผงที่โพสต์ไปแล้วไม่เปลี่ยนเอง ใช้ `/โพสต์แผง` ใหม่ หรือ `/ประกาศ แก้ไข` ที่แผงเดิม'
    : p.type === 'product' || p.type === 'rights' ? 'ใช้ `/ข้อความ อัปเดตโพสต์` เพื่อให้โพสต์สินค้าเก่าเปลี่ยนตาม' : 'ใช้กับใบเสร็จครั้งต่อไปทันที';
  return i.editReply({
    content: `บันทึก **${TPL.INFO[p.type].label}** แล้วค่ะ${imgNote}\n-# ${after}\nตัวอย่าง:`,
    embeds: [T.embed().setDescription(preview || '-')]
  });
}

module.exports = { postPanel, panelMessage, announce, announceModal, textCommand, textModal, PANEL_KINDS };
