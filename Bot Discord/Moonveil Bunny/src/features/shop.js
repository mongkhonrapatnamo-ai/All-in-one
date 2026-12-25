// Shop: /โพสต์งาน, buy buttons, /ร้านค้า, /คลังของฉัน, /สินค้า (staff)
const {
  ActionRowBuilder, ButtonBuilder, ButtonStyle, StringSelectMenuBuilder, AttachmentBuilder
} = require('discord.js');
const db = require('../db.js');
const context = require('../context.js');
const T = require('../theme.js');
const CAT = require('../categories.js');
const TPL = require('../templates.js');
const I = require('../i18n.js');
const dm = require('../dm.js');
const forum = require('./forum.js');
// staff rooms use the shop's language
const sl = () => I.shopLang();
const st = (key, vars) => I.t(key, vars, sl());

const MB = T.MB;
// Files are re-uploaded through the bot's memory, so they are capped to keep RAM safe on Discloud
const MAX_PRODUCT_FILE = 10 * MB;
const MAX_PREVIEW_TOTAL = 15 * MB;

const safeName = (name, i) => `preview${i}${T.extOf(name)}`;

function memberUploadLimit(guild) {
  const tier = guild ? guild.premiumTier : 0;
  return tier >= 3 ? 100 * MB : tier === 2 ? 50 * MB : 10 * MB;
}

const priceText = (p, lang = 'th') => (p.price > 0 ? T.pts(p.price, lang) : I.t('shop.free', null, lang));
// language a product post was written in (older posts: Thai)
const postLang = p => (p && p.lang === 'en' ? 'en' : 'th');

// the product text from the "product" template
async function productText(guild, p, lang = postLang(p)) {
  return TPL.render('product', guild, {
    สินค้า: p.name,
    รายละเอียด: p.description || '',
    ราคา: priceText(p, lang),
    สิทธิ์สินค้า: T.modeLabel(p.mode, lang),
    หมวด: T.catLabel(p.category, lang),
    เวอร์ชัน: p.version ? I.t('shop.version', { v: p.version }, lang) : '',
    สิทธิ์ผู้ซื้อ: TPL.rightsFor(p, lang),
    รหัส: p.id
  }, lang);
}

// ---------- the public post ----------
function postEmbeds(p, text, postUrl = null, lang = postLang(p)) {
  const sold = p.status === 'sold';
  const closed = p.status === 'closed';
  const main = T.embed(sold || closed ? T.COLORS.soft : T.COLORS.pink)
    .setDescription(text || p.name)
    .setFooter({ text: `${T.brand()} · ${p.id}` });
  if (sold) main.setTitle(I.t('shop.soldTitle', { name: p.name }, lang).slice(0, 256));
  else if (closed) main.setTitle(I.t('shop.closedTitle', { name: p.name }, lang).slice(0, 256));
  const images = (p.previews || []).filter(x => x.kind === 'image');
  if (postUrl) main.setURL(postUrl);
  if (images[0]) main.setImage(`attachment://${images[0].name}`);
  const embeds = [main];
  // extra images join the first one as a gallery (Discord groups embeds that share a URL)
  if (postUrl) {
    for (const img of images.slice(1, 4)) {
      embeds.push(T.embed(T.COLORS.pink).setURL(postUrl).setImage(`attachment://${img.name}`));
    }
  }
  return embeds;
}

function buyRow(p, lang = postLang(p)) {
  const t = I.tr(lang);
  const btn = new ButtonBuilder().setCustomId(`buy:${p.id}`);
  if (p.status === 'sold') btn.setLabel(t('shop.btn.sold')).setStyle(ButtonStyle.Secondary).setDisabled(true);
  else if (p.status === 'closed') btn.setLabel(t('shop.btn.closed')).setStyle(ButtonStyle.Secondary).setDisabled(true);
  else btn.setLabel(p.price > 0 ? t('shop.btn.buy', { price: T.pts(p.price, lang) }) : t('shop.btn.free')).setStyle(ButtonStyle.Primary);
  return new ActionRowBuilder().addComponents(
    btn,
    new ButtonBuilder().setCustomId('wallet:me').setLabel(t('shop.btn.balance')).setStyle(ButtonStyle.Secondary),
    new ButtonBuilder().setCustomId('topup:panel').setLabel(t('shop.btn.topup')).setStyle(ButtonStyle.Secondary)
  );
}

// toEdit: the message is about to change; a forum post that went quiet (archived) is opened first, as Discord
// takes no edits there. Just looking (a member's product card) leaves the post as it is.
async function fetchPost(client, p, { toEdit = false } = {}) {
  if (!p.post) return null;
  const ch = await client.channels.fetch(p.post.channelId).catch(() => null);
  if (!ch) return null;
  if (toEdit && typeof ch.isThread === 'function' && ch.isThread()) await forum.wake(ch);
  return ch.messages.fetch(p.post.messageId).catch(() => null);
}

// redrawn with the texts of the server the post is in
async function refreshPost(client, p) {
  const msg = await fetchPost(client, p, { toEdit: true });
  if (!msg) return false;
  return context.run(msg.guildId || (msg.guild && msg.guild.id) || context.guildId(), () => redraw(msg, p));
}
async function redraw(msg, p) {
  const embeds = postEmbeds(p, await productText(msg.guild, p), (msg.embeds[0] && msg.embeds[0].url) || null);
  // keep the images already attached to this message
  embeds.forEach((e, i) => {
    const old = msg.embeds[i] && msg.embeds[i].image;
    if (old && old.url) e.setImage(T.keepImage(old.url, msg));
  });
  await msg.edit({ embeds, components: [buyRow(p)] });
  return true;
}

async function fetchFile(client, p) {
  if (!p.file) return null;
  const url = await T.storedUrl(client, p.file);
  if (!url) {
    console.warn(`[SHOP] The file for ${p.id} is missing from the file channel`);
    return null;
  }
  return { url, name: p.file.name };
}

function cleanLink(s, lang = 'th') {
  const v = String(s || '').trim();
  if (!v || v === '-') return null;
  if (!/^https?:\/\/\S+$/i.test(v)) throw new Error(I.t('shop.err.link', null, lang));
  return v;
}
const nl = s => (s ? String(s).replace(/\\n/g, '\n').trim() : s);

// ---------- core actions (used by the slash commands and the control panel) ----------
// Each returns a plain result: { errorKey, vars } for a known refusal, { error } for Discord's own error text.
const refuse = (errorKey, vars = null) => ({ errorKey, vars });

// 2.7.2: the private copy of a product file (file room) says which product it is and links to the sale post,
// so it is not taken for the post. url = the sale post; without it the post is looked up.
async function labelFile(client, product, url = null) {
  const f = product && product.file;
  if (!f || !f.channelId || !f.messageId) return;
  const ch = await client.channels.fetch(f.channelId).catch(() => null);
  const msg = ch && ch.messages ? await ch.messages.fetch(f.messageId).catch(() => null) : null;
  if (!msg) return;
  await forum.wake(ch); // a file post of a forum file room may be archived
  if (!url) {
    const post = await fetchPost(client, product).catch(() => null);
    url = post && post.url;
  }
  const content = st('store.product', {
    name: product.name, code: product.id,
    by: product.createdBy ? st('store.by', { id: product.createdBy }) : '',
    at: url ? st('store.productAt', { url }) : ''
  });
  await msg.edit({ content: content.slice(0, 2000), allowedMentions: { parse: [] } }).catch(() => {});
}

async function dropFile(client, file) {
  const ch = await client.channels.fetch(file.channelId).catch(() => null);
  const msg = ch && ch.messages ? await ch.messages.fetch(file.messageId).catch(() => null) : null;
  if (msg) await msg.delete().catch(() => {});
}

async function keepFile(client, att, userId, category = null) {
  if (att.size > MAX_PRODUCT_FILE) return refuse('shop.err.fileBig', { mb: (att.size / MB).toFixed(1) });
  try {
    return { file: await T.storeAttachment(client, att, st('shop.fileLabel'), userId, { category }) };
  } catch (err) {
    return { error: err.message };
  }
}

// 2.7.1: the bot's own staff rooms; customers can't see them, so a product is never posted there
const PRIVATE_ROOMS = ['storageChannelId', 'backupChannelId', 'logChannelId', 'systemLogChannelId', 'reviewChannelId', 'orderChannelId', 'commandChannelId'];
const isPrivateRoom = (gid, channelId) => {
  const s = db.getSettings(gid);
  return PRIVATE_ROOMS.some(k => s[k] && s[k] === channelId);
};

// where a product message goes: `channel` itself, or in a forum the post of its category (made the first time)
async function postTarget(client, guild, channel, category) {
  if (isPrivateRoom(guild.id, channel.id)) return refuse('shop.err.privateRoom', { ch: channel.id });
  const inForum = forum.isForum(channel);
  const perms = channel.permissionsFor(guild.members.me);
  const need = inForum ? forum.FORUM_PERMS : ['ViewChannel', 'SendMessages', 'EmbedLinks', 'AttachFiles'];
  if (!perms || !perms.has(need)) return refuse('shop.err.noPostPerm', { ch: channel.id });
  if (!inForum) return { target: channel };
  const r = await forum.categoryThread(client, guild, channel, category);
  return r.thread ? { target: r.thread } : r;
}

// new product: checks, stores the file, posts it in `channel` with its buy button
async function createAndPost(client, { userId, guild, channel, fields, fileAtt = null, link = null, previews = [], lang = sl() }) {
  if (!fileAtt && !link) return refuse('shop.err.needFile');
  if (!CAT.has(fields.category)) return refuse('shop.err.badCat');
  const bad = previews.find(a => !T.isImageAtt(a) && !T.isVideoAtt(a));
  if (bad) return refuse('shop.err.badPreview', { name: bad.name });
  const total = previews.reduce((n, a) => n + a.size, 0);
  if (total > Math.min(MAX_PREVIEW_TOTAL, memberUploadLimit(guild) * 2)) return refuse('shop.err.previewTotal', { mb: (total / MB).toFixed(1) });
  if (previews.some(a => a.size > 10 * MB)) return refuse('shop.err.previewEach');
  const place = await postTarget(client, guild, channel, fields.category);
  if (!place.target) return place;
  const target = place.target;

  let file = null;
  if (fileAtt) {
    const kept = await keepFile(client, fileAtt, userId, fields.category);
    if (!kept.file) return kept;
    file = kept.file;
  }
  const product = db.createProduct({
    name: fields.name,
    price: fields.price,
    category: fields.category,
    mode: fields.mode,
    description: fields.description || '',
    rights: fields.rights || null,
    version: fields.version || null,
    file, link, lang,
    previews: previews.map((a, n) => ({ name: safeName(a.name, n + 1), kind: T.isImageAtt(a) ? 'image' : 'video' })),
    createdBy: userId
  });
  let msg;
  try {
    msg = await target.send({
      // the shared URL lets Discord group the preview images into one gallery
      embeds: postEmbeds(product, await productText(guild, product), `https://discord.com/channels/${target.guildId}/${target.id}`),
      components: [buyRow(product)],
      files: previews.map((a, n) => new AttachmentBuilder(a.url, { name: product.previews[n].name })),
      allowedMentions: { parse: [] }
    });
  } catch (err) {
    db.deleteProduct(product.id);
    if (file) await dropFile(client, file); // no product, so no file copy left behind in the file room
    console.error('[SHOP] post failed:', err);
    return refuse('shop.err.postFail', { err: err.message });
  }
  const saved = db.updateProduct(product.id, { post: { channelId: target.id, messageId: msg.id } });
  await labelFile(client, saved, msg.url);
  T.sendLog(client, T.embed(T.COLORS.berry).setTitle(st('shop.log.new'))
    .setDescription(st('shop.log.newDesc', { id: userId, name: product.name, code: product.id, price: T.pts(product.price, sl()), mode: T.modeLabel(fields.mode, sl()), url: msg.url })).setTimestamp());
  return { product: saved, url: msg.url };
}

// 2.7.1: a posted product goes to another room or forum (e.g. out of a room customers can't see). The card is posted
// again with its preview files, taken from the old message; then the old message is deleted. When the old message is
// already gone, the product is posted without the old pictures.
async function movePost(client, userId, id, channel, guild = channel.guild) {
  const p = db.getProduct(id);
  if (!p) return refuse('adm.p.notFound', { id });
  const place = await postTarget(client, guild, channel, p.category);
  if (!place.target) return place;
  const target = place.target;
  const old = await fetchPost(client, p);
  if (old && (old.channelId || (old.channel && old.channel.id)) === target.id) return refuse('shop.err.alreadyThere');
  const files = [];
  if (old) {
    const atts = [...old.attachments.values()];
    for (const pv of p.previews || []) {
      const att = atts.find(a => a.name === pv.name);
      if (att) files.push(new AttachmentBuilder(att.url, { name: pv.name }));
    }
  }
  const previews = (p.previews || []).filter(pv => files.some(f => f.name === pv.name));
  const next = { ...p, previews };
  let msg;
  try {
    msg = await target.send({
      embeds: postEmbeds(next, await productText(guild, next), `https://discord.com/channels/${target.guildId}/${target.id}`),
      components: [buyRow(next)],
      files,
      allowedMentions: { parse: [] }
    });
  } catch (err) {
    console.error('[SHOP] move failed:', err);
    return refuse('shop.err.postFail', { err: err.message });
  }
  const saved = db.updateProduct(p.id, { previews, post: { channelId: target.id, messageId: msg.id } });
  if (old) await old.delete().catch(() => {});
  await labelFile(client, saved, msg.url);
  T.sendLog(client, st('shop.log.moved', { id: userId, name: p.name, code: p.id, url: msg.url }));
  return { product: saved, url: msg.url };
}

// 2.7.2: every product whose card sits in a normal room of this server goes into its category's post in the forum.
// Cards in a thread (already in a forum post) or in another server stay; a card deleted by hand is not posted again.
// Answers { moved: [product ids], failed: [{ id, errorKey, vars }] }.
async function moveAllToForum(client, userId, guild, forumRoom, { pause = 1200 } = {}) {
  const out = { moved: [], failed: [] };
  for (const p of db.listProducts()) {
    if (!p.post) continue;
    const ch = await client.channels.fetch(p.post.channelId).catch(() => null);
    if (!ch || ch.guildId !== guild.id || (ch.isThread && ch.isThread())) continue;
    if (!(await fetchPost(client, p))) continue;
    if (pause && (out.moved.length || out.failed.length)) await new Promise(r => setTimeout(r, pause)); // stay below Discord's rate limit
    const r = await movePost(client, userId, p.id, forumRoom, guild);
    if (r.product) out.moved.push(p.id);
    else out.failed.push({ id: p.id, errorKey: r.errorKey, vars: r.vars });
  }
  return out;
}

// patch: name, price, description, rights, version, link (null = no link); fileAtt = a new file
async function editProduct(client, userId, id, patch, { fileAtt = null } = {}) {
  const p = db.getProduct(id);
  if (!p) return refuse('adm.p.notFound', { id });
  const next = { ...patch };
  if (fileAtt) {
    const kept = await keepFile(client, fileAtt, userId, patch.category || p.category);
    if (!kept.file) return kept;
    next.file = kept.file;
  }
  if (!Object.keys(next).length) return refuse('adm.p.nothing');
  const merged = { ...p, ...next };
  if (!merged.file && !merged.link) return refuse('adm.p.needFile');
  const product = db.updateProduct(p.id, next);
  const postOk = await refreshPost(client, product).catch(() => false);
  if (next.file) await labelFile(client, product);
  T.sendLog(client, st('adm.p.logEdit', { id: userId, name: product.name, code: p.id, fields: Object.keys(next).join(', ') }));
  return { product, postOk };
}

async function setProductOpen(client, userId, id, open) {
  const p = db.getProduct(id);
  if (!p) return refuse('adm.p.notFound', { id });
  if (p.status === 'sold') return refuse('adm.p.soldLocked');
  const product = db.updateProduct(p.id, { status: open ? 'active' : 'closed' });
  const postOk = await refreshPost(client, product).catch(() => false);
  T.sendLog(client, st(open ? 'adm.p.logOpen' : 'adm.p.logClose', { id: userId, name: p.name, code: p.id }));
  return { product, postOk };
}

async function removeProduct(client, userId, id) {
  const p = db.getProduct(id);
  if (!p) return refuse('adm.p.notFound', { id });
  const msg = await fetchPost(client, p);
  if (msg) await msg.delete().catch(() => {});
  db.deleteProduct(p.id);
  T.sendLog(client, st('adm.p.logDelete', { id: userId, name: p.name, code: p.id }));
  return { name: p.name };
}

// new preview pictures/videos for a posted product: the post is redrawn with the new files
async function setPreviews(client, userId, id, previews) {
  const p = db.getProduct(id);
  if (!p) return refuse('adm.p.notFound', { id });
  const bad = previews.find(a => !T.isImageAtt(a) && !T.isVideoAtt(a));
  if (bad) return refuse('shop.err.badPreview', { name: bad.name });
  if (previews.some(a => a.size > 10 * MB)) return refuse('shop.err.previewEach');
  const msg = await fetchPost(client, p, { toEdit: true });
  if (!msg) return refuse('shop.err.noPost');
  const total = previews.reduce((n, a) => n + a.size, 0);
  if (total > Math.min(MAX_PREVIEW_TOTAL, memberUploadLimit(msg.guild) * 2)) return refuse('shop.err.previewTotal', { mb: (total / MB).toFixed(1) });
  const list = previews.map((a, n) => ({ name: safeName(a.name, n + 1), kind: T.isImageAtt(a) ? 'image' : 'video' }));
  const product = db.updateProduct(p.id, { previews: list });
  try {
    await context.run(msg.guildId || (msg.guild && msg.guild.id) || context.guildId(), async () => msg.edit({
      embeds: postEmbeds(product, await productText(msg.guild, product), (msg.embeds[0] && msg.embeds[0].url) || null),
      components: [buyRow(product)],
      files: previews.map((a, n) => new AttachmentBuilder(a.url, { name: list[n].name })),
      attachments: []
    }));
  } catch (err) {
    db.updateProduct(p.id, { previews: p.previews || [] });
    return refuse('shop.err.postFail', { err: err.message });
  }
  T.sendLog(client, st('adm.p.logEdit', { id: userId, name: product.name, code: p.id, fields: 'previews' }));
  return { product };
}

// a refusal in the member's language
const sayError = (t, r) => (r.errorKey ? t(r.errorKey, r.vars || undefined) : r.error);

// ---------- /โพสต์งาน ----------
async function postProduct(interaction) {
  const o = interaction.options;
  const t = I.tr(interaction);
  await interaction.deferReply({ flags: T.EPHEMERAL });
  let link;
  try { link = cleanLink(o.getString('ลิงก์ไฟล์'), t.lang); } catch (err) { return interaction.editReply(err.message); }
  const r = await createAndPost(interaction.client, {
    userId: interaction.user.id,
    guild: interaction.guild,
    // 2.7.1: no room given → the server's product forum when one is set, else this room
    channel: o.getChannel('ห้อง') || await forum.productForum(interaction.client, interaction.guildId) || interaction.channel,
    lang: o.getString('ภาษา') || I.shopLang(), // the post's language, chosen when posting
    fileAtt: o.getAttachment('ไฟล์'),
    link,
    previews: ['ตัวอย่าง1', 'ตัวอย่าง2', 'ตัวอย่าง3', 'ตัวอย่าง4'].map(n => o.getAttachment(n)).filter(Boolean),
    fields: {
      name: o.getString('ชื่อ'), price: o.getInteger('ราคา'), category: o.getString('หมวด'), mode: o.getString('แบบขาย'),
      description: nl(o.getString('รายละเอียด')) || '', rights: nl(o.getString('สิทธิ์')) || null, version: o.getString('เวอร์ชัน') || null
    }
  });
  if (!r.product) return interaction.editReply(sayError(t, r));
  return interaction.editReply(t('shop.posted', { name: r.product.name, code: r.product.id, url: r.url }));
}

// ---------- buying ----------
function ownedRow(p, lang = 'th') {
  return new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId(`lib:get:${p.id}`).setLabel(I.t('shop.btn.again', null, lang)).setStyle(ButtonStyle.Primary)
  );
}

// what pressing Buy shows: the confirm box, or why not (sold, owned, not enough points)
async function buyPrompt(user, id, guild, lang = 'th') {
  const t = I.tr(lang);
  const p = db.getProduct(id);
  if (!p) return { content: t('shop.notFound') };
  if (p.status === 'sold') return { content: t('shop.sold') };
  if (p.status === 'closed') return { content: t('shop.closed') };
  if (db.hasPurchased(user.id, p.id)) {
    return { content: t('shop.owned', { name: p.name }), components: [ownedRow(p, lang)] };
  }
  const w = db.getWallet(user.id);
  if (w.points < p.price) {
    return {
      content: t('shop.notEnough', { price: T.pts(p.price, lang), have: T.pts(w.points, lang), need: T.pts(p.price - w.points, lang) }),
      components: [new ActionRowBuilder().addComponents(
        new ButtonBuilder().setCustomId('topup:panel').setLabel(t('shop.btn.topupNow')).setStyle(ButtonStyle.Primary))]
    };
  }
  const rights = await TPL.emojify(TPL.rightsFor(p, lang), guild);
  const e = T.embed().setTitle(t('shop.confirmTitle'))
    .setDescription(t('shop.confirmBody', {
      name: p.name, price: T.pts(p.price, lang), mode: T.modeLabel(p.mode, lang),
      before: T.pts(w.points, lang), after: T.pts(w.points - p.price, lang), rights
    }).slice(0, 3500));
  return {
    embeds: [e],
    components: [new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId(`buyok:${p.id}`).setLabel(t('shop.btn.confirm')).setStyle(ButtonStyle.Success),
      new ButtonBuilder().setCustomId('buyno').setLabel(t('shop.btn.cancel')).setStyle(ButtonStyle.Secondary))]
  };
}

// guild = the shop's server (in a DM, interaction.guild is empty)
async function askBuy(interaction, id, guild = interaction.guild) {
  return interaction.reply({ ...(await buyPrompt(interaction.user, id, guild, I.langOf(interaction))), flags: T.EPHEMERAL });
}

async function receiptEmbed(guild, p, user, entry, lang = 'th') {
  const balance = entry ? entry.balanceAfter : db.getWallet(user.id).points;
  const text = await TPL.render('receipt', guild, {
    สินค้า: p.name,
    รหัส: p.id,
    สิทธิ์สินค้า: T.modeLabel(p.mode, lang),
    ราคา: priceText(p, lang),
    คงเหลือ: T.pts(balance, lang),
    สิทธิ์ผู้ซื้อ: TPL.rightsFor(p, lang),
    หมวด: T.catLabel(p.category, lang),
    เลขรายการ: entry ? entry.id : '-'
  }, lang);
  return T.embed().setDescription(text)
    .setThumbnail(user.displayAvatarURL())
    .setFooter({ text: `${T.brand()}${entry ? ` · ${entry.id}` : ''}` })
    .setTimestamp();
}

async function deliveryPayload(client, guild, p, user, entry, lang = 'th') {
  const payload = { embeds: [await receiptEmbed(guild, p, user, entry, lang)], files: [], components: [] };
  const f = await fetchFile(client, p);
  if (f) payload.files.push(new AttachmentBuilder(f.url, { name: f.name }));
  if (p.link) {
    payload.components.push(new ActionRowBuilder().addComponents(
      new ButtonBuilder().setLabel(I.t('shop.btn.download', null, lang)).setStyle(ButtonStyle.Link).setURL(p.link)));
  }
  const missing = p.file && !f;
  return { payload, missing };
}

async function confirmBuy(interaction, id, guild = interaction.guild) {
  const user = interaction.user;
  const inDm = !interaction.inGuild();
  const t = I.tr(interaction);
  // points, purchase record and "sold" mark are saved together in one step (db.buyProduct)
  let result;
  try {
    result = db.buyProduct(user.id, id);
  } catch (err) {
    const msg = {
      NOT_FOUND: t('shop.buy.notFound'),
      NOT_ACTIVE: err.status === 'sold' ? t('shop.buy.sniped') : t('shop.buy.closed'),
      OWNED: t('shop.buy.owned'),
      INSUFFICIENT_FUNDS: t('shop.buy.poor', { have: T.pts(err.current, t.lang) })
    }[err.message];
    if (!msg) throw err;
    const p = db.getProduct(id);
    return interaction.update({ content: msg, embeds: [], components: err.message === 'OWNED' && p ? [ownedRow(p, t.lang)] : [] });
  }
  const { entry, purchase, product: p } = result;
  const sold = p.status === 'sold';

  await interaction.update({ content: t('shop.buy.sending'), embeds: [], components: [] }).catch(() => {});

  const { payload, missing } = await deliveryPayload(interaction.client, guild, p, user, entry, t.lang);
  // the receipt and file are their own DM message, kept for good (dm.js); the menu above it disappears later
  const sent = await dm.sendWork(user, payload);
  if (sent) {
    db.markDelivered(purchase.id);
    await interaction.editReply({ content: t(inDm ? 'shop.buy.dmHere' : 'shop.buy.dmOk', { name: p.name }) + (missing ? t('shop.buy.fileIssue') : '') }).catch(() => {});
  } else {
    await interaction.editReply({ content: t('shop.buy.noDm', { name: p.name }) }).catch(() => {});
    const shown = await interaction.followUp({ ...payload, flags: T.EPHEMERAL }).then(() => true).catch(() => false);
    if (shown) db.markDelivered(purchase.id);
  }

  if (sold) await refreshPost(interaction.client, p).catch(err => console.warn('[SHOP] mark sold failed:', err.message));
  T.sendLog(interaction.client, T.embed(T.COLORS.ok).setTitle(st(sold ? 'shop.log.soldExcl' : 'shop.log.bought'))
    .setDescription(st('shop.log.boughtDesc', { id: user.id, name: p.name, code: p.id, price: T.pts(p.price, sl()), tx: entry ? ` · \`${entry.id}\`` : '' }) +
      (missing ? st('shop.log.fileMissing') : '') + (sent ? '' : st('shop.log.noDm'))).setTimestamp());
}

// ---------- /ร้านค้า browsing ----------
function categoryMenu(lang = 'th') {
  const t = I.tr(lang);
  const counts = {};
  for (const p of db.listProducts({ status: 'active' })) counts[p.category] = (counts[p.category] || 0) + 1;
  return new ActionRowBuilder().addComponents(
    new StringSelectMenuBuilder().setCustomId('shop:cat').setPlaceholder(t('shop.catPlaceholder'))
      .addOptions(CAT.keys().map(value => ({
        label: T.catLabel(value, lang), value, description: counts[value] ? t('shop.catCount', { n: counts[value] }) : t('shop.catEmpty')
      })))
  );
}

function shopHome(user, lang = 'th') {
  const t = I.tr(lang);
  const w = db.getWallet(user.id);
  const count = db.listProducts({ status: 'active' }).length;
  return {
    embeds: [T.embed().setTitle(t('shop.homeTitle', { brand: T.brand() }))
      .setDescription(t('shop.homeBody', { count, pts: T.pts(w.points, lang) }))],
    components: [categoryMenu(lang), new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId('wallet:me').setLabel(t('shop.btn.balance')).setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('topup:panel').setLabel(t('shop.btn.topup')).setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('lib:home').setLabel(t('ct.btnLibrary')).setStyle(ButtonStyle.Secondary))]
  };
}

const PAGE = 20;

// Previous / next buttons; customId carries what to show, e.g. shop:pg:addon:2 or lib:pg:1
function pageRow(prefix, page, pages, lang = 'th') {
  const t = I.tr(lang);
  return new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId(`${prefix}:${page - 1}`).setLabel(t('shop.btn.prev')).setStyle(ButtonStyle.Secondary).setDisabled(page <= 0),
    new ButtonBuilder().setCustomId(`${prefix}:x`).setLabel(t('shop.btn.page', { n: page + 1, total: pages })).setStyle(ButtonStyle.Secondary).setDisabled(true),
    new ButtonBuilder().setCustomId(`${prefix}:${page + 1}`).setLabel(t('shop.btn.next')).setStyle(ButtonStyle.Secondary).setDisabled(page >= pages - 1));
}

function clampPage(page, total) {
  const pages = Math.max(1, Math.ceil(total / PAGE));
  const n = Math.min(Math.max(0, Number(page) || 0), pages - 1);
  return { page: n, pages };
}

function categoryView(category, pageArg = 0, lang = 'th') {
  const t = I.tr(lang);
  const all = db.listProducts({ category, status: 'active' }).reverse();
  const { page, pages } = clampPage(pageArg, all.length);
  const items = all.slice(page * PAGE, page * PAGE + PAGE);
  const title = CAT.has(category) ? T.catLabel(category, lang) : t('shop.products');
  const e = T.embed().setTitle(`${title}${pages > 1 ? t('shop.pageSuffix', { n: page + 1, total: pages }) : ''}`)
    .setDescription(items.length
      ? items.map(p => `\`${p.id}\` **${p.name}** · ${priceText(p, lang)}${p.mode === 'exclusive' ? t('shop.exclusive') : ''}`).join('\n').slice(0, 4000)
      : t('shop.catNone'));
  const rows = [categoryMenu(lang)];
  if (items.length) {
    rows.unshift(new ActionRowBuilder().addComponents(
      new StringSelectMenuBuilder().setCustomId('shop:item').setPlaceholder(t('shop.itemPlaceholder'))
        .addOptions(items.map(p => ({
          label: p.name.slice(0, 100), value: p.id,
          description: `${priceText(p, lang)} · ${T.modeLabel(p.mode, lang)}`.slice(0, 100)
        })))
    ));
  }
  if (pages > 1) rows.push(pageRow(`shop:pg:${category}`, page, pages, lang));
  return { embeds: [e], components: rows };
}

async function productCard(client, id, guild, lang = 'th') {
  const p = db.getProduct(id);
  if (!p) return { content: I.t('shop.buy.notFound', null, lang), embeds: [], components: [categoryMenu(lang)] };
  const msg = await fetchPost(client, p);
  const e = postEmbeds(p, await productText(guild, p, lang), null, lang)[0];
  const img = msg && msg.embeds[0] && msg.embeds[0].image;
  if (img) e.setImage(img.url); else e.setImage(null);
  const row = buyRow(p, lang);
  if (msg) row.addComponents(new ButtonBuilder().setLabel(I.t('shop.btn.viewPost', null, lang)).setStyle(ButtonStyle.Link).setURL(msg.url));
  return { content: '', embeds: [e], components: [row, categoryMenu(lang)] };
}

// ---------- /คลังของฉัน ----------
function library(user, pageArg = 0, lang = 'th') {
  const t = I.tr(lang);
  const seen = new Set();
  const owned = db.purchasesOf(user.id).reverse().filter(x => !seen.has(x.productId) && seen.add(x.productId));
  const all = owned.map(x => ({ x, p: db.getProduct(x.productId) })).filter(o => o.p);
  const { page, pages } = clampPage(pageArg, all.length);
  const items = all.slice(page * PAGE, page * PAGE + PAGE);
  const e = T.embed().setTitle(`${t('lib.title')}${pages > 1 ? t('shop.pageSuffix', { n: page + 1, total: pages }) : ''}`)
    .setDescription(items.length
      ? items.map(({ x, p }) => t('lib.line', { code: p.id, name: p.name, date: T.thaiDate(x.at, lang) }) + (x.delivered === false ? t('lib.notDelivered') : '')).join('\n').slice(0, 3900) + t('lib.hint')
      : t('lib.empty'));
  const components = items.length ? [new ActionRowBuilder().addComponents(
    new StringSelectMenuBuilder().setCustomId('lib:select').setPlaceholder(t('lib.placeholder'))
      .addOptions(items.map(({ x, p }) => ({ label: p.name.slice(0, 100), value: p.id, description: `${p.id}${x.delivered === false ? t('lib.notDeliveredShort') : ''}`.slice(0, 100) }))))] : [];
  if (pages > 1) components.push(pageRow('lib:pg', page, pages, lang));
  components.push(new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId('shop:home').setLabel(t('shop.btn.home')).setStyle(ButtonStyle.Secondary)));
  return { embeds: [e], components };
}

async function sendOwned(interaction, id, guild = interaction.guild) {
  const t = I.tr(interaction);
  const p = db.getProduct(id);
  if (!p || !db.hasPurchased(interaction.user.id, id)) {
    return interaction.reply({ content: t('lib.notOwned'), flags: T.EPHEMERAL });
  }
  const inDm = !interaction.inGuild();
  // in a DM the file is its own message, kept for good; the library menu stays as it is (and disappears later)
  if (inDm) await interaction.deferUpdate(); else await interaction.deferReply({ flags: T.EPHEMERAL });
  const { payload, missing } = await deliveryPayload(interaction.client, guild, p, interaction.user, null, t.lang);
  const rights = await TPL.emojify(TPL.rightsFor(p, t.lang), guild);
  payload.embeds = [T.embed().setTitle(p.name.slice(0, 256)).setDescription(t('lib.yourFile', { code: p.id, rights }).slice(0, 4000))];
  if (missing && !p.link) payload.content = t('lib.fileProblem');
  if (inDm) {
    if (!(await dm.sendWork(interaction.user, payload))) return interaction.followUp({ content: t('common.error') });
  } else {
    await interaction.editReply(payload);
  }
  if (!missing || p.link) {
    for (const rec of db.purchasesOf(interaction.user.id)) if (rec.productId === id && rec.delivered === false) db.markDelivered(rec.id);
  }
}

// ---------- /สินค้า (staff) ----------
const statusLabel = (s, lang) => I.t(`pstatus.${s}`, null, lang);

async function autocomplete(interaction) {
  const focused = interaction.options.getFocused(true);
  const q = String((focused && focused.value) || '').toLowerCase();
  if (focused && focused.name === 'หมวด') {
    const lang = I.langOf(interaction);
    return interaction.respond(CAT.keys().map(k => ({ name: T.catLabel(k, lang).slice(0, 100), value: k }))
      .filter(c => !q || c.name.toLowerCase().includes(q) || c.value.includes(q)).slice(0, 25));
  }
  const list = db.listProducts().reverse()
    .filter(p => !q || p.id.toLowerCase().includes(q) || p.name.toLowerCase().includes(q))
    .slice(0, 25)
    .map(p => ({ name: `${p.id} · ${p.name} · ${T.pts(p.price, I.langOf(interaction))} · ${statusLabel(p.status, I.langOf(interaction))}`.slice(0, 100), value: p.id }));
  return interaction.respond(list);
}

async function adminProducts(interaction) {
  const sub = interaction.options.getSubcommand();
  const o = interaction.options;
  const t = I.tr(interaction);
  const L = t.lang;

  if (sub === 'รายการ') {
    const all = db.listProducts().reverse();
    const lines = all.map(p => {
      const buyers = new Set(db.raw().purchases.filter(x => x.productId === p.id).map(x => x.userId)).size;
      return t('adm.p.line', { code: p.id, name: p.name, price: T.pts(p.price, L), status: statusLabel(p.status, L), n: buyers });
    });
    const e = T.embed(T.COLORS.berry).setTitle(t('adm.p.title', { n: all.length }))
      .setDescription(lines.length ? lines.join('\n').slice(0, 4000) : t('adm.p.none'));
    return interaction.reply({ embeds: [e], flags: T.EPHEMERAL });
  }

  const id = o.getString('สินค้า');
  const p = db.getProduct(id);
  if (!p) return interaction.reply({ content: t('adm.p.notFound', { id }), flags: T.EPHEMERAL });

  if (sub === 'ผู้ซื้อ') {
    const rows = db.raw().purchases.filter(x => x.productId === p.id);
    const e = T.embed(T.COLORS.berry).setTitle(t('adm.p.buyers', { name: p.name }).slice(0, 256))
      .setDescription(rows.length ? rows.map(x => `<@${x.userId}> · ${T.pts(x.price, L)} · ${T.thaiDate(x.at, L)}`).join('\n').slice(0, 4000) : t('adm.p.noBuyers'));
    return interaction.reply({ embeds: [e], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
  }

  if (sub === 'ปิดขาย' || sub === 'เปิดขาย') {
    if (p.status === 'sold') return interaction.reply({ content: t('adm.p.soldLocked'), flags: T.EPHEMERAL });
    await interaction.deferReply({ flags: T.EPHEMERAL });
    const closing = sub === 'ปิดขาย';
    const r = await setProductOpen(interaction.client, interaction.user.id, p.id, !closing);
    if (!r.product) return interaction.editReply(sayError(t, r));
    return interaction.editReply(t(closing ? 'adm.p.closedDone' : 'adm.p.openedDone', { name: p.name }) + (r.postOk ? '' : t('adm.p.noPost')));
  }

  if (sub === 'ลบ') {
    await interaction.deferReply({ flags: T.EPHEMERAL });
    await removeProduct(interaction.client, interaction.user.id, p.id);
    return interaction.editReply(t('adm.p.deleted', { name: p.name }));
  }

  if (sub === 'แก้ไข') {
    await interaction.deferReply({ flags: T.EPHEMERAL });
    const patch = {};
    if (o.getString('ชื่อ')) patch.name = o.getString('ชื่อ');
    if (o.getInteger('ราคา') !== null) patch.price = o.getInteger('ราคา');
    if (o.getString('รายละเอียด')) patch.description = o.getString('รายละเอียด') === '-' ? '' : nl(o.getString('รายละเอียด'));
    if (o.getString('สิทธิ์')) patch.rights = o.getString('สิทธิ์') === '-' ? null : nl(o.getString('สิทธิ์'));
    if (o.getString('เวอร์ชัน')) patch.version = o.getString('เวอร์ชัน') === '-' ? null : o.getString('เวอร์ชัน');
    if (o.getString('ลิงก์ไฟล์') !== null) {
      try { patch.link = cleanLink(o.getString('ลิงก์ไฟล์'), L); } catch (err) { return interaction.editReply(err.message); }
    }
    const att = o.getAttachment('ไฟล์');
    const r = await editProduct(interaction.client, interaction.user.id, p.id, patch, { fileAtt: att });
    if (!r.product) return interaction.editReply(sayError(t, r));
    return interaction.editReply(t('adm.p.edited', { name: r.product.name }) + (r.postOk ? t('adm.p.postUpdated') : t('adm.p.noPost')) + (att ? t('adm.p.newFileHint') : ''));
  }
}

// re-render every product post (after the product template changes)
async function refreshAllPosts(client) {
  let ok = 0, fail = 0;
  for (const p of db.listProducts()) {
    if (!p.post) continue;
    const done = await refreshPost(client, p).catch(() => false);
    if (done) ok++; else fail++;
    await new Promise(r => setTimeout(r, 1200)); // stay far below Discord's rate limit
  }
  return { ok, fail };
}

module.exports = {
  postProduct, buyPrompt, askBuy, confirmBuy, shopHome, categoryView, productCard, library, sendOwned,
  autocomplete, adminProducts, refreshAllPosts, refreshPost,
  createAndPost, movePost, moveAllToForum, labelFile, isPrivateRoom, editProduct, setProductOpen, removeProduct, setPreviews, cleanLink, sayError, statusLabel, priceText
};
