// Shop: /โพสต์งาน, buy buttons, /ร้านค้า, /คลังของฉัน, /สินค้า (staff)
const {
  ActionRowBuilder, ButtonBuilder, ButtonStyle, StringSelectMenuBuilder, AttachmentBuilder
} = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');
const TPL = require('../templates.js');

const MB = T.MB;
// Files are re-uploaded through the bot's memory, so they are capped to keep RAM safe on Discloud
const MAX_PRODUCT_FILE = 10 * MB;
const MAX_PREVIEW_TOTAL = 15 * MB;

const safeName = (name, i) => `preview${i}${T.extOf(name)}`;

function memberUploadLimit(guild) {
  const tier = guild ? guild.premiumTier : 0;
  return tier >= 3 ? 100 * MB : tier === 2 ? 50 * MB : 10 * MB;
}

const priceText = p => (p.price > 0 ? T.pts(p.price) : 'ฟรี');

// the product text from the "product" template
async function productText(guild, p) {
  return TPL.render('product', guild, {
    สินค้า: p.name,
    รายละเอียด: p.description || '',
    ราคา: priceText(p),
    สิทธิ์สินค้า: T.MODES[p.mode] || p.mode,
    หมวด: T.CATEGORIES[p.category] || p.category,
    เวอร์ชัน: p.version ? `รองรับเวอร์ชัน : ${p.version}` : '',
    สิทธิ์ผู้ซื้อ: TPL.rightsFor(p),
    รหัส: p.id
  });
}

// ---------- the public post ----------
function postEmbeds(p, text, postUrl = null) {
  const sold = p.status === 'sold';
  const closed = p.status === 'closed';
  const main = T.embed(sold || closed ? T.COLORS.soft : T.COLORS.pink)
    .setDescription(text || p.name)
    .setFooter({ text: `${T.brand()} · ${p.id}` });
  if (sold) main.setTitle(`ขายแล้ว · ${p.name}`.slice(0, 256));
  else if (closed) main.setTitle(`ปิดขายชั่วคราว · ${p.name}`.slice(0, 256));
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

function buyRow(p) {
  const btn = new ButtonBuilder().setCustomId(`buy:${p.id}`);
  if (p.status === 'sold') btn.setLabel('ขายแล้ว').setStyle(ButtonStyle.Secondary).setDisabled(true);
  else if (p.status === 'closed') btn.setLabel('ปิดขายชั่วคราว').setStyle(ButtonStyle.Secondary).setDisabled(true);
  else btn.setLabel(p.price > 0 ? `ซื้อ · ${T.pts(p.price)}` : 'รับฟรี').setStyle(ButtonStyle.Primary);
  return new ActionRowBuilder().addComponents(
    btn,
    new ButtonBuilder().setCustomId('wallet:me').setLabel('เช็คเงิน').setStyle(ButtonStyle.Secondary),
    new ButtonBuilder().setCustomId('topup:panel').setLabel('เติมเงิน').setStyle(ButtonStyle.Secondary)
  );
}

async function fetchPost(client, p) {
  if (!p.post) return null;
  const ch = await client.channels.fetch(p.post.channelId).catch(() => null);
  if (!ch) return null;
  return ch.messages.fetch(p.post.messageId).catch(() => null);
}

async function refreshPost(client, p) {
  const msg = await fetchPost(client, p);
  if (!msg) return false;
  const embeds = postEmbeds(p, await productText(msg.guild, p), (msg.embeds[0] && msg.embeds[0].url) || null);
  // keep the images already attached to this message
  embeds.forEach((e, i) => {
    const old = msg.embeds[i] && msg.embeds[i].image;
    if (old && old.url) e.setImage(T.keepImage(old.url, msg));
  });
  await msg.edit({ embeds, components: [buyRow(p)] });
  return true;
}

async function storeFile(interaction, att) {
  if (att.size > MAX_PRODUCT_FILE) {
    throw new Error(`ไฟล์ใหญ่ ${(att.size / MB).toFixed(1)}MB บอทรับได้ไม่เกิน 10MB ค่ะ ไฟล์ใหญ่ให้อัปขึ้น Google Drive / MediaFire แล้วใช้ \`ลิงก์ไฟล์\``);
  }
  return T.storeAttachment(interaction.client, att, 'ไฟล์สินค้า', interaction.user.id);
}

async function fetchFile(client, p) {
  if (!p.file) return null;
  const url = await T.storedUrl(client, p.file);
  if (!url) {
    console.warn(`[SHOP] ไฟล์ของ ${p.id} หายจากห้องเก็บไฟล์`);
    return null;
  }
  return { url, name: p.file.name };
}

function cleanLink(s) {
  const v = String(s || '').trim();
  if (!v || v === '-') return null;
  if (!/^https?:\/\/\S+$/i.test(v)) throw new Error('ลิงก์ไฟล์ต้องขึ้นต้นด้วย https:// ค่ะ');
  return v;
}
const nl = s => (s ? String(s).replace(/\\n/g, '\n').trim() : s);

// ---------- /โพสต์งาน ----------
async function postProduct(interaction) {
  const o = interaction.options;
  await interaction.deferReply({ flags: T.EPHEMERAL });
  const channel = o.getChannel('ห้อง') || interaction.channel;
  const fileAtt = o.getAttachment('ไฟล์');
  let link;
  try { link = cleanLink(o.getString('ลิงก์ไฟล์')); } catch (err) { return interaction.editReply(err.message); }
  if (!fileAtt && !link) {
    return interaction.editReply('ต้องใส่ `ไฟล์` หรือ `ลิงก์ไฟล์` อย่างน้อยหนึ่งอย่าง ลูกค้าจะได้รับสิ่งนี้หลังซื้อค่ะ');
  }

  const previews = ['ตัวอย่าง1', 'ตัวอย่าง2', 'ตัวอย่าง3', 'ตัวอย่าง4'].map(n => o.getAttachment(n)).filter(Boolean);
  const bad = previews.find(a => !T.isImageAtt(a) && !T.isVideoAtt(a));
  if (bad) return interaction.editReply(`\`${bad.name}\` ไม่ใช่รูปหรือวิดีโอ ตัวอย่างใช้ได้แค่ png jpg gif webp mp4 mov webm ค่ะ`);
  const total = previews.reduce((s, a) => s + a.size, 0);
  if (total > Math.min(MAX_PREVIEW_TOTAL, memberUploadLimit(interaction.guild) * 2)) {
    return interaction.editReply(`ตัวอย่างรวมกัน ${(total / MB).toFixed(1)}MB ใหญ่เกินไป รวมกันได้ไม่เกิน 15MB (วิดีโอแต่ละไฟล์ไม่เกิน 10MB) ลองบีบไฟล์ก่อนน้า`);
  }
  if (previews.some(a => a.size > 10 * MB)) {
    return interaction.editReply('ตัวอย่างแต่ละไฟล์ต้องไม่เกิน 10MB ค่ะ ลองบีบวิดีโอให้เล็กลงก่อนน้า');
  }

  const me = interaction.guild.members.me;
  const perms = channel.permissionsFor(me);
  if (!perms || !perms.has(['ViewChannel', 'SendMessages', 'EmbedLinks', 'AttachFiles'])) {
    return interaction.editReply(`บอทไม่มีสิทธิ์โพสต์ใน <#${channel.id}> (ต้องมี ดูห้อง ส่งข้อความ ฝังลิงก์ แนบไฟล์)`);
  }

  let file = null;
  if (fileAtt) {
    try { file = await storeFile(interaction, fileAtt); } catch (err) { return interaction.editReply(err.message); }
  }

  const mode = o.getString('แบบขาย');
  const product = db.createProduct({
    name: o.getString('ชื่อ'),
    price: o.getInteger('ราคา'),
    category: o.getString('หมวด'),
    mode,
    description: nl(o.getString('รายละเอียด')) || '',
    rights: nl(o.getString('สิทธิ์')) || null,
    version: o.getString('เวอร์ชัน') || null,
    file, link,
    previews: previews.map((a, i) => ({ name: safeName(a.name, i + 1), kind: T.isImageAtt(a) ? 'image' : 'video' })),
    createdBy: interaction.user.id
  });

  let msg;
  try {
    msg = await channel.send({
      // the shared URL lets Discord group the preview images into one gallery
      embeds: postEmbeds(product, await productText(interaction.guild, product), `https://discord.com/channels/${channel.guildId}/${channel.id}`),
      components: [buyRow(product)],
      files: previews.map((a, i) => new AttachmentBuilder(a.url, { name: product.previews[i].name })),
      allowedMentions: { parse: [] }
    });
  } catch (err) {
    db.deleteProduct(product.id);
    console.error('[SHOP] post failed:', err);
    return interaction.editReply(`โพสต์ไม่สำเร็จ: ${err.message}`);
  }
  db.updateProduct(product.id, { post: { channelId: channel.id, messageId: msg.id } });
  T.sendLog(interaction.client, T.embed(T.COLORS.berry).setTitle('ลงสินค้าใหม่')
    .setDescription(`<@${interaction.user.id}> ลง **${product.name}** (\`${product.id}\`) ${T.pts(product.price)} · ${T.MODES[mode]}\n${msg.url}`).setTimestamp());
  return interaction.editReply(`โพสต์ **${product.name}** แล้วค่ะ · รหัส \`${product.id}\` · ${msg.url}\n-# แก้ไขภายหลังด้วย /สินค้า แก้ไข · แก้หน้าตาโพสต์ทุกชิ้นด้วย /ข้อความ แก้ ชนิด:โพสต์สินค้า`);
}

// ---------- buying ----------
function ownedRow(p) {
  return new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId(`lib:get:${p.id}`).setLabel('รับไฟล์อีกครั้ง').setStyle(ButtonStyle.Primary)
  );
}

async function askBuy(interaction, id) {
  const p = db.getProduct(id);
  if (!p) return interaction.reply({ content: 'ไม่พบสินค้านี้แล้วค่ะ อาจถูกลบไปแล้ว', flags: T.EPHEMERAL });
  if (p.status === 'sold') return interaction.reply({ content: 'ชิ้นนี้เป็นสิทธิ์ขาดและขายไปแล้วค่ะ', flags: T.EPHEMERAL });
  if (p.status === 'closed') return interaction.reply({ content: 'สินค้านี้ปิดขายชั่วคราวค่ะ', flags: T.EPHEMERAL });
  if (db.hasPurchased(interaction.user.id, p.id)) {
    return interaction.reply({ content: `คุณมี **${p.name}** อยู่แล้วค่ะ ไม่ต้องซื้อซ้ำน้า`, components: [ownedRow(p)], flags: T.EPHEMERAL });
  }
  const w = db.getWallet(interaction.user.id);
  if (w.points < p.price) {
    return interaction.reply({
      content: `พอยต์ไม่พอค่ะ ราคา **${T.pts(p.price)}** มีอยู่ **${T.pts(w.points)}** ขาดอีก **${T.pts(p.price - w.points)}**`,
      components: [new ActionRowBuilder().addComponents(
        new ButtonBuilder().setCustomId('topup:panel').setLabel('เติมเงินเลย').setStyle(ButtonStyle.Primary))],
      flags: T.EPHEMERAL
    });
  }
  const rights = await TPL.emojify(TPL.rightsFor(p), interaction.guild);
  const e = T.embed().setTitle('ยืนยันการซื้อ')
    .setDescription(
      `**${p.name}**\n` +
      `ราคา **${T.pts(p.price)}** · ${T.MODES[p.mode]}\n` +
      `พอยต์ ${T.pts(w.points)} → **${T.pts(w.points - p.price)}**\n\n` +
      `**สิทธิ์ของผู้ซื้อ**\n${rights}`.slice(0, 3500)
    );
  return interaction.reply({
    embeds: [e],
    components: [new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId(`buyok:${p.id}`).setLabel('ยืนยันซื้อ').setStyle(ButtonStyle.Success),
      new ButtonBuilder().setCustomId('buyno').setLabel('ยกเลิก').setStyle(ButtonStyle.Secondary))],
    flags: T.EPHEMERAL
  });
}

async function receiptEmbed(guild, p, user, entry) {
  const balance = entry ? entry.balanceAfter : db.getWallet(user.id).points;
  const text = await TPL.render('receipt', guild, {
    สินค้า: p.name,
    รหัส: p.id,
    สิทธิ์สินค้า: T.MODES[p.mode] || p.mode,
    ราคา: priceText(p),
    คงเหลือ: T.pts(balance),
    สิทธิ์ผู้ซื้อ: TPL.rightsFor(p),
    หมวด: T.CATEGORIES[p.category] || p.category,
    เลขรายการ: entry ? entry.id : '-'
  });
  return T.embed().setDescription(text)
    .setThumbnail(user.displayAvatarURL())
    .setFooter({ text: `${T.brand()}${entry ? ` · ${entry.id}` : ''}` })
    .setTimestamp();
}

async function deliveryPayload(client, guild, p, user, entry) {
  const payload = { embeds: [await receiptEmbed(guild, p, user, entry)], files: [], components: [] };
  const f = await fetchFile(client, p);
  if (f) payload.files.push(new AttachmentBuilder(f.url, { name: f.name }));
  if (p.link) {
    payload.components.push(new ActionRowBuilder().addComponents(
      new ButtonBuilder().setLabel('ลิงก์ดาวน์โหลด').setStyle(ButtonStyle.Link).setURL(p.link)));
  }
  const missing = p.file && !f;
  return { payload, missing };
}

async function confirmBuy(interaction, id) {
  const user = interaction.user;
  // points, purchase record and "sold" mark are saved together in one step (db.buyProduct)
  let result;
  try {
    result = db.buyProduct(user.id, id);
  } catch (err) {
    const msg = {
      NOT_FOUND: 'ไม่พบสินค้านี้แล้วค่ะ',
      NOT_ACTIVE: err.status === 'sold' ? 'มีคนซื้อตัดหน้าไปแล้วค่ะ ไม่ได้ตัดพอยต์น้า' : 'สินค้านี้ปิดขายแล้วค่ะ',
      OWNED: 'คุณมีสินค้านี้อยู่แล้วค่ะ',
      INSUFFICIENT_FUNDS: `พอยต์ไม่พอแล้วค่ะ มีอยู่ ${T.pts(err.current)}`
    }[err.message];
    if (!msg) throw err;
    const p = db.getProduct(id);
    return interaction.update({ content: msg, embeds: [], components: err.message === 'OWNED' && p ? [ownedRow(p)] : [] });
  }
  const { entry, purchase, product: p } = result;
  const sold = p.status === 'sold';

  await interaction.update({ content: 'ซื้อสำเร็จ กำลังส่งของให้น้า...', embeds: [], components: [] }).catch(() => {});

  const { payload, missing } = await deliveryPayload(interaction.client, interaction.guild, p, user, entry);
  let dm = true;
  try { await user.send(payload); } catch { dm = false; }
  if (dm) {
    db.markDelivered(purchase.id);
    await interaction.editReply({ content: `ซื้อ **${p.name}** สำเร็จ ส่งใบเสร็จและไฟล์ไปทาง DM แล้วค่ะ${missing ? '\n-# ไฟล์ในร้านมีปัญหา แจ้งแอดมินแล้ว' : ''}` }).catch(() => {});
  } else {
    await interaction.editReply({ content: `ซื้อ **${p.name}** สำเร็จค่ะ คุณปิด DM ไว้ เลยส่งให้ตรงนี้แทน (เห็นคนเดียว)
-# ถ้าข้อความหาย รับไฟล์ใหม่ได้ที่ /คลังของฉัน` }).catch(() => {});
    const shown = await interaction.followUp({ ...payload, flags: T.EPHEMERAL }).then(() => true).catch(() => false);
    if (shown) db.markDelivered(purchase.id);
  }

  if (sold) await refreshPost(interaction.client, p).catch(err => console.warn('[SHOP] mark sold failed:', err.message));
  T.sendLog(interaction.client, T.embed(T.COLORS.ok).setTitle(sold ? 'ขายสิทธิ์ขาด' : 'มีคนซื้อสินค้า')
    .setDescription(`<@${user.id}> ซื้อ **${p.name}** (\`${p.id}\`) ${T.pts(p.price)}${entry ? ` · \`${entry.id}\`` : ''}${missing ? '\n**ไฟล์สินค้าหายจากห้องเก็บไฟล์** ลูกค้ายังไม่ได้ไฟล์ ใช้ /สินค้า แก้ไข ใส่ไฟล์ใหม่' : ''}${dm ? '' : '\n-# ลูกค้าปิด DM ส่งในห้องแทน'}`).setTimestamp());
}

// ---------- /ร้านค้า browsing ----------
function categoryMenu() {
  const counts = {};
  for (const p of db.listProducts({ status: 'active' })) counts[p.category] = (counts[p.category] || 0) + 1;
  return new ActionRowBuilder().addComponents(
    new StringSelectMenuBuilder().setCustomId('shop:cat').setPlaceholder('เลือกหมวดสินค้า')
      .addOptions(Object.entries(T.CATEGORIES).map(([value, label]) => ({
        label, value, description: counts[value] ? `${counts[value]} รายการพร้อมขาย` : 'ยังไม่มีสินค้า'
      })))
  );
}

function shopHome(user) {
  const w = db.getWallet(user.id);
  const count = db.listProducts({ status: 'active' }).length;
  return {
    embeds: [T.embed().setTitle(`ร้านค้า ${T.brand()}`)
      .setDescription(`เลือกหมวดด้านล่างเพื่อดูสินค้าน้า\n\nพร้อมขาย **${count}** รายการ · พอยต์ของคุณ **${T.pts(w.points)}**`)],
    components: [categoryMenu()]
  };
}

const PAGE = 20;

// Previous / next buttons; customId carries what to show, e.g. shop:pg:addon:2 or lib:pg:1
function pageRow(prefix, page, pages) {
  return new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId(`${prefix}:${page - 1}`).setLabel('ก่อนหน้า').setStyle(ButtonStyle.Secondary).setDisabled(page <= 0),
    new ButtonBuilder().setCustomId(`${prefix}:x`).setLabel(`หน้า ${page + 1}/${pages}`).setStyle(ButtonStyle.Secondary).setDisabled(true),
    new ButtonBuilder().setCustomId(`${prefix}:${page + 1}`).setLabel('ถัดไป').setStyle(ButtonStyle.Secondary).setDisabled(page >= pages - 1));
}

function clampPage(page, total) {
  const pages = Math.max(1, Math.ceil(total / PAGE));
  const n = Math.min(Math.max(0, Number(page) || 0), pages - 1);
  return { page: n, pages };
}

function categoryView(category, pageArg = 0) {
  const all = db.listProducts({ category, status: 'active' }).reverse();
  const { page, pages } = clampPage(pageArg, all.length);
  const items = all.slice(page * PAGE, page * PAGE + PAGE);
  const e = T.embed().setTitle(`${T.CATEGORIES[category] || 'สินค้า'}${pages > 1 ? ` · หน้า ${page + 1}/${pages}` : ''}`)
    .setDescription(items.length
      ? items.map(p => `\`${p.id}\` **${p.name}** · ${priceText(p)}${p.mode === 'exclusive' ? ' · สิทธิ์ขาด' : ''}`).join('\n').slice(0, 4000)
      : 'หมวดนี้ยังไม่มีสินค้า รอติดตามน้า');
  const rows = [categoryMenu()];
  if (items.length) {
    rows.unshift(new ActionRowBuilder().addComponents(
      new StringSelectMenuBuilder().setCustomId('shop:item').setPlaceholder('เลือกสินค้าเพื่อดูรายละเอียด')
        .addOptions(items.map(p => ({
          label: p.name.slice(0, 100), value: p.id,
          description: `${priceText(p)} · ${T.MODES[p.mode]}`.slice(0, 100)
        })))
    ));
  }
  if (pages > 1) rows.push(pageRow(`shop:pg:${category}`, page, pages));
  return { embeds: [e], components: rows };
}

async function productCard(client, id, guild) {
  const p = db.getProduct(id);
  if (!p) return { content: 'ไม่พบสินค้านี้แล้วค่ะ', embeds: [], components: [categoryMenu()] };
  const msg = await fetchPost(client, p);
  const e = postEmbeds(p, await productText(guild, p))[0];
  const img = msg && msg.embeds[0] && msg.embeds[0].image;
  if (img) e.setImage(img.url); else e.setImage(null);
  const row = buyRow(p);
  if (msg) row.addComponents(new ButtonBuilder().setLabel('ดูโพสต์และวิดีโอ').setStyle(ButtonStyle.Link).setURL(msg.url));
  return { content: '', embeds: [e], components: [row, categoryMenu()] };
}

// ---------- /คลังของฉัน ----------
function library(user, pageArg = 0) {
  const seen = new Set();
  const owned = db.purchasesOf(user.id).reverse().filter(x => !seen.has(x.productId) && seen.add(x.productId));
  const all = owned.map(x => ({ x, p: db.getProduct(x.productId) })).filter(o => o.p);
  const { page, pages } = clampPage(pageArg, all.length);
  const items = all.slice(page * PAGE, page * PAGE + PAGE);
  const e = T.embed().setTitle(`คลังของฉัน${pages > 1 ? ` · หน้า ${page + 1}/${pages}` : ''}`)
    .setDescription(items.length
      ? items.map(({ x, p }) => `\`${p.id}\` **${p.name}** · ซื้อเมื่อ ${T.thaiDate(x.at)}${x.delivered === false ? ' · **ยังไม่ได้รับไฟล์**' : ''}`).join('\n').slice(0, 3900) + '\n\n-# เลือกสินค้าด้านล่างเพื่อรับไฟล์อีกครั้ง'
      : 'ยังไม่มีของในคลังค่ะ ไปช้อปได้ที่ /ร้านค้า น้า');
  const components = items.length ? [new ActionRowBuilder().addComponents(
    new StringSelectMenuBuilder().setCustomId('lib:select').setPlaceholder('เลือกสินค้าเพื่อรับไฟล์')
      .addOptions(items.map(({ x, p }) => ({ label: p.name.slice(0, 100), value: p.id, description: `${p.id}${x.delivered === false ? ' · ยังไม่ได้รับไฟล์' : ''}`.slice(0, 100) }))))] : [];
  if (pages > 1) components.push(pageRow('lib:pg', page, pages));
  return { embeds: [e], components };
}

async function sendOwned(interaction, id) {
  const p = db.getProduct(id);
  if (!p || !db.hasPurchased(interaction.user.id, id)) {
    return interaction.reply({ content: 'ไม่พบสินค้านี้ในคลังของคุณค่ะ', flags: T.EPHEMERAL });
  }
  await interaction.deferReply({ flags: T.EPHEMERAL });
  const { payload, missing } = await deliveryPayload(interaction.client, interaction.guild, p, interaction.user, null);
  const rights = await TPL.emojify(TPL.rightsFor(p), interaction.guild);
  payload.embeds = [T.embed().setTitle(p.name.slice(0, 256)).setDescription(`\`${p.id}\` · ไฟล์ของคุณค่ะ\n\n**สิทธิ์ของผู้ซื้อ**\n${rights}`.slice(0, 4000))];
  if (missing && !p.link) payload.content = 'ไฟล์ของสินค้านี้มีปัญหา แจ้งแอดมินให้หน่อยน้า';
  await interaction.editReply(payload);
  if (!missing || p.link) {
    for (const rec of db.purchasesOf(interaction.user.id)) if (rec.productId === id && rec.delivered === false) db.markDelivered(rec.id);
  }
}

// ---------- /สินค้า (staff) ----------
const STATUS = { active: 'เปิดขาย', sold: 'ขายแล้ว', closed: 'ปิดขาย' };

async function autocomplete(interaction) {
  const q = String(interaction.options.getFocused() || '').toLowerCase();
  const list = db.listProducts().reverse()
    .filter(p => !q || p.id.toLowerCase().includes(q) || p.name.toLowerCase().includes(q))
    .slice(0, 25)
    .map(p => ({ name: `${p.id} · ${p.name} · ${T.pts(p.price)} · ${STATUS[p.status]}`.slice(0, 100), value: p.id }));
  return interaction.respond(list);
}

async function adminProducts(interaction) {
  const sub = interaction.options.getSubcommand();
  const o = interaction.options;

  if (sub === 'รายการ') {
    const all = db.listProducts().reverse();
    const lines = all.map(p => {
      const buyers = new Set(db.raw().purchases.filter(x => x.productId === p.id).map(x => x.userId)).size;
      return `\`${p.id}\` **${p.name}** · ${T.pts(p.price)} · ${STATUS[p.status]} · ขาย ${buyers}`;
    });
    const e = T.embed(T.COLORS.berry).setTitle(`สินค้าทั้งหมด ${all.length} รายการ`)
      .setDescription(lines.length ? lines.join('\n').slice(0, 4000) : 'ยังไม่มีสินค้า ลงขายด้วย /โพสต์งาน');
    return interaction.reply({ embeds: [e], flags: T.EPHEMERAL });
  }

  const id = o.getString('สินค้า');
  const p = db.getProduct(id);
  if (!p) return interaction.reply({ content: `ไม่พบสินค้า \`${id}\` ค่ะ`, flags: T.EPHEMERAL });

  if (sub === 'ผู้ซื้อ') {
    const rows = db.raw().purchases.filter(x => x.productId === p.id);
    const e = T.embed(T.COLORS.berry).setTitle(`ผู้ซื้อ ${p.name}`.slice(0, 256))
      .setDescription(rows.length ? rows.map(x => `<@${x.userId}> · ${T.pts(x.price)} · ${T.thaiDate(x.at)}`).join('\n').slice(0, 4000) : 'ยังไม่มีคนซื้อ');
    return interaction.reply({ embeds: [e], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
  }

  if (sub === 'ปิดขาย' || sub === 'เปิดขาย') {
    if (p.status === 'sold') return interaction.reply({ content: 'สินค้าสิทธิ์ขาดที่ขายแล้ว เปิดหรือปิดไม่ได้ค่ะ', flags: T.EPHEMERAL });
    await interaction.deferReply({ flags: T.EPHEMERAL });
    const updated = db.updateProduct(p.id, { status: sub === 'ปิดขาย' ? 'closed' : 'active' });
    const ok = await refreshPost(interaction.client, updated).catch(() => false);
    T.sendLog(interaction.client, `<@${interaction.user.id}> ${sub} **${p.name}** (\`${p.id}\`)`);
    return interaction.editReply(`${sub}ให้ **${p.name}** แล้วค่ะ${ok ? '' : ' (หาโพสต์เดิมไม่เจอ)'}`);
  }

  if (sub === 'ลบ') {
    await interaction.deferReply({ flags: T.EPHEMERAL });
    const msg = await fetchPost(interaction.client, p);
    if (msg) await msg.delete().catch(() => {});
    db.deleteProduct(p.id);
    T.sendLog(interaction.client, `<@${interaction.user.id}> ลบสินค้า **${p.name}** (\`${p.id}\`)`);
    return interaction.editReply(`ลบ **${p.name}** และโพสต์แล้วค่ะ`);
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
      try { patch.link = cleanLink(o.getString('ลิงก์ไฟล์')); } catch (err) { return interaction.editReply(err.message); }
    }
    const att = o.getAttachment('ไฟล์');
    if (att) {
      try { patch.file = await storeFile(interaction, att); } catch (err) { return interaction.editReply(err.message); }
    }
    if (!Object.keys(patch).length) return interaction.editReply('ยังไม่ได้ใส่อะไรให้แก้เลยค่ะ');
    const next = { ...p, ...patch };
    if (!next.file && !next.link) return interaction.editReply('ต้องเหลือไฟล์หรือลิงก์อย่างน้อยหนึ่งอย่างค่ะ');
    const updated = db.updateProduct(p.id, patch);
    const ok = await refreshPost(interaction.client, updated).catch(() => false);
    T.sendLog(interaction.client, `<@${interaction.user.id}> แก้ไขสินค้า **${updated.name}** (\`${p.id}\`): ${Object.keys(patch).join(', ')}`);
    return interaction.editReply(`แก้ไข **${updated.name}** แล้วค่ะ${ok ? ' โพสต์อัปเดตตามแล้ว' : ' (หาโพสต์เดิมไม่เจอ)'}${att ? '\n-# คนที่ซื้อไปแล้วรับไฟล์ใหม่ได้ที่ /คลังของฉัน' : ''}`);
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
  postProduct, askBuy, confirmBuy, shopHome, categoryView, productCard, library, sendOwned,
  autocomplete, adminProducts, refreshAllPosts
};
