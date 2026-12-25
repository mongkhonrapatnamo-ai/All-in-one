// Shop: /โพสต์งาน, buy buttons, /ร้านค้า, /คลังของฉัน, /สินค้า (admin)
const {
  ActionRowBuilder, ButtonBuilder, ButtonStyle, StringSelectMenuBuilder, AttachmentBuilder
} = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');

const MB = 1024 * 1024;
// Files are re-uploaded through the bot's memory, so they are capped to keep RAM safe on Discloud
const MAX_PRODUCT_FILE = 10 * MB;
const MAX_PREVIEW_TOTAL = 15 * MB;

const isImage = a => (a.contentType || '').startsWith('image/') || /\.(png|jpe?g|gif|webp)$/i.test(a.name);
const isVideo = a => (a.contentType || '').startsWith('video/') || /\.(mp4|mov|webm)$/i.test(a.name);
const safeName = (name, i) => {
  const ext = (name.match(/\.[a-z0-9]{1,5}$/i) || [''])[0].toLowerCase();
  return `preview${i}${ext}`;
};

function memberUploadLimit(guild) {
  const tier = guild ? guild.premiumTier : 0;
  return tier >= 3 ? 100 * MB : tier === 2 ? 50 * MB : 10 * MB;
}

// ---------- the public post ----------
function postEmbeds(p, postUrl = null) {
  const sold = p.status === 'sold';
  const closed = p.status === 'closed';
  const main = T.embed(sold || closed ? T.COLORS.soft : T.COLORS.pink)
    .setTitle(`${sold ? 'ขายแล้ว · ' : closed ? 'ปิดขายชั่วคราว · ' : ''}${p.name}`)
    .setFooter({ text: `${T.BRAND} · ${p.id}` });
  if (p.description) main.setDescription(p.description);
  const fileLines = [];
  if (p.file) fileLines.push(`ไฟล์ \`${p.file.name}\``);
  if (p.link) fileLines.push('ลิงก์ดาวน์โหลด');
  main.addFields(
    { name: 'ราคา', value: p.price > 0 ? `**${T.pts(p.price)}**` : '**ฟรี**', inline: true },
    { name: 'แบบขาย', value: T.MODES[p.mode], inline: true },
    { name: 'หมวด', value: T.CATEGORIES[p.category] || p.category, inline: true }
  );
  if (p.version) main.addFields({ name: 'รองรับเวอร์ชัน', value: p.version, inline: true });
  main.addFields(
    { name: 'สิ่งที่จะได้รับ', value: `${fileLines.join(' และ ')} ส่งทาง DM ทันทีหลังซื้อ\n-# รับซ้ำได้ตลอดที่ /คลังของฉัน` },
    { name: 'สิทธิ์ของผู้ซื้อ', value: p.rights || T.DEFAULT_RIGHTS[p.mode] }
  );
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
  const embeds = postEmbeds(p, (msg.embeds[0] && msg.embeds[0].url) || null);
  // keep the images Discord already resolved for this message
  embeds.forEach((e, i) => {
    const old = msg.embeds[i] && msg.embeds[i].image;
    if (old && old.url) e.setImage(old.url);
  });
  await msg.edit({ embeds, components: [buyRow(p)] });
  return true;
}

async function storeFile(interaction, att) {
  const { storageChannelId } = db.getSettings();
  const ch = storageChannelId ? await interaction.client.channels.fetch(storageChannelId).catch(() => null) : null;
  if (!ch) throw new Error('ยังไม่ได้ตั้ง **ห้องเก็บไฟล์** ใช้ `/ตั้งค่า ห้องเก็บไฟล์:` ก่อน หรือใช้ตัวเลือก `ลิงก์ไฟล์` แทน');
  if (att.size > MAX_PRODUCT_FILE) {
    throw new Error(`ไฟล์ใหญ่ ${(att.size / MB).toFixed(1)}MB บอทรับได้ไม่เกิน 10MB ค่ะ ไฟล์ใหญ่ให้อัปขึ้น Google Drive / MediaFire แล้วใช้ \`ลิงก์ไฟล์\``);
  }
  const msg = await ch.send({
    content: `ไฟล์สินค้า · อัปโดย <@${interaction.user.id}> · ห้ามลบข้อความนี้`,
    files: [new AttachmentBuilder(att.url, { name: att.name })],
    allowedMentions: { parse: [] }
  });
  return { channelId: ch.id, messageId: msg.id, name: att.name, size: att.size };
}

async function fetchFile(client, p) {
  if (!p.file) return null;
  const ch = await client.channels.fetch(p.file.channelId).catch(() => null);
  const msg = ch ? await ch.messages.fetch(p.file.messageId).catch(() => null) : null;
  const att = msg && msg.attachments.first();
  if (!att) {
    console.warn(`[SHOP] ไฟล์ของ ${p.id} หายจากห้องเก็บไฟล์`);
    return null;
  }
  return { url: att.url, name: p.file.name };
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
  const bad = previews.find(a => !isImage(a) && !isVideo(a));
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
    previews: previews.map((a, i) => ({ name: safeName(a.name, i + 1), kind: isImage(a) ? 'image' : 'video' })),
    createdBy: interaction.user.id
  });

  let msg;
  try {
    msg = await channel.send({
      // the shared URL lets Discord group the preview images into one gallery
      embeds: postEmbeds(product, `https://discord.com/channels/${channel.guildId}/${channel.id}`),
      components: [buyRow(product)],
      files: previews.map((a, i) => new AttachmentBuilder(a.url, { name: product.previews[i].name }))
    });
  } catch (err) {
    db.deleteProduct(product.id);
    console.error('[SHOP] post failed:', err);
    return interaction.editReply(`โพสต์ไม่สำเร็จ: ${err.message}`);
  }
  db.updateProduct(product.id, { post: { channelId: channel.id, messageId: msg.id } });
  T.sendLog(interaction.client, T.embed(T.COLORS.berry).setTitle('ลงสินค้าใหม่')
    .setDescription(`<@${interaction.user.id}> ลง **${product.name}** (\`${product.id}\`) ${T.pts(product.price)} · ${T.MODES[mode]}\n${msg.url}`).setTimestamp());
  return interaction.editReply(`โพสต์ **${product.name}** แล้วค่ะ · รหัส \`${product.id}\` · ${msg.url}\n-# แก้ไขภายหลังด้วย /สินค้า แก้ไข`);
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
        new ButtonBuilder().setCustomId('topup:open').setLabel('เติมเงินเลย').setStyle(ButtonStyle.Primary))],
      flags: T.EPHEMERAL
    });
  }
  const e = T.embed().setTitle('ยืนยันการซื้อ')
    .setDescription(
      `**${p.name}**\n` +
      `ราคา **${T.pts(p.price)}** · ${T.MODES[p.mode]}\n` +
      `พอยต์ ${T.pts(w.points)} → **${T.pts(w.points - p.price)}**\n\n` +
      `**สิทธิ์ของผู้ซื้อ**\n${p.rights || T.DEFAULT_RIGHTS[p.mode]}`
    );
  return interaction.reply({
    embeds: [e],
    components: [new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId(`buyok:${p.id}`).setLabel('ยืนยันซื้อ').setStyle(ButtonStyle.Success),
      new ButtonBuilder().setCustomId('buyno').setLabel('ยกเลิก').setStyle(ButtonStyle.Secondary))],
    flags: T.EPHEMERAL
  });
}

function receiptEmbed(p, user, entry) {
  return T.embed().setTitle(`ใบเสร็จ · ${p.name}`)
    .setDescription(
      `ขอบคุณที่อุดหนุน ${T.BRAND} น้า\n\n` +
      `รหัสสินค้า \`${p.id}\` · ${T.MODES[p.mode]}\n` +
      `จ่าย **${p.price > 0 ? T.pts(p.price) : 'ฟรี'}**${entry ? ` · คงเหลือ ${T.pts(entry.balanceAfter)} · \`${entry.id}\`` : ''}\n\n` +
      `**สิทธิ์ของผู้ซื้อ**\n${p.rights || T.DEFAULT_RIGHTS[p.mode]}\n\n` +
      `-# ไฟล์หายหรือลิงก์หมดอายุ ใช้ /คลังของฉัน รับใหม่ได้ตลอด`
    )
    .setThumbnail(user.displayAvatarURL())
    .setTimestamp();
}

async function deliveryPayload(client, p, user, entry) {
  const payload = { embeds: [receiptEmbed(p, user, entry)], files: [], components: [] };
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
  // everything below up to the first await runs in one tick, so two people can't buy one exclusive item
  const p = db.getProduct(id);
  const user = interaction.user;
  if (!p) return interaction.update({ content: 'ไม่พบสินค้านี้แล้วค่ะ', embeds: [], components: [] });
  if (p.status !== 'active') return interaction.update({ content: p.status === 'sold' ? 'มีคนซื้อตัดหน้าไปแล้วค่ะ ไม่ได้ตัดพอยต์น้า' : 'สินค้านี้ปิดขายแล้วค่ะ', embeds: [], components: [] });
  if (db.hasPurchased(user.id, p.id)) return interaction.update({ content: 'คุณมีสินค้านี้อยู่แล้วค่ะ', embeds: [], components: [ownedRow(p)] });

  let entry = null;
  try {
    if (p.price > 0) entry = db.changePoints(user.id, -p.price, 'purchase', { note: p.name, ref: p.id });
  } catch (err) {
    if (err.message === 'INSUFFICIENT_FUNDS') {
      return interaction.update({ content: `พอยต์ไม่พอแล้วค่ะ มีอยู่ ${T.pts(err.current)}`, embeds: [], components: [] });
    }
    throw err;
  }
  db.recordPurchase(user.id, p.id, p.price);
  const sold = p.mode === 'exclusive';
  if (sold) db.updateProduct(p.id, { status: 'sold', soldTo: user.id, soldAt: new Date().toISOString() });

  await interaction.update({ content: 'ซื้อสำเร็จ กำลังส่งของให้น้า...', embeds: [], components: [] });

  const { payload, missing } = await deliveryPayload(interaction.client, p, user, entry);
  let dm = true;
  try { await user.send(payload); } catch { dm = false; }
  if (dm) {
    await interaction.editReply({ content: `ซื้อ **${p.name}** สำเร็จ ส่งใบเสร็จและไฟล์ไปทาง DM แล้วค่ะ${missing ? '\n-# ไฟล์ในร้านมีปัญหา แจ้งแอดมินแล้ว' : ''}` });
  } else {
    await interaction.editReply({ content: `ซื้อ **${p.name}** สำเร็จค่ะ คุณปิด DM ไว้ เลยส่งให้ตรงนี้แทน (เห็นคนเดียว)` });
    await interaction.followUp({ ...payload, flags: T.EPHEMERAL });
  }

  if (sold) await refreshPost(interaction.client, db.getProduct(p.id)).catch(err => console.warn('[SHOP] mark sold failed:', err.message));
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
    embeds: [T.embed().setTitle(`ร้านค้า ${T.BRAND}`)
      .setDescription(`เลือกหมวดด้านล่างเพื่อดูสินค้าน้า\n\nพร้อมขาย **${count}** รายการ · พอยต์ของคุณ **${T.pts(w.points)}**`)],
    components: [categoryMenu()]
  };
}

function categoryView(category) {
  const items = db.listProducts({ category, status: 'active' }).slice(-25).reverse();
  const e = T.embed().setTitle(T.CATEGORIES[category])
    .setDescription(items.length
      ? items.map(p => `\`${p.id}\` **${p.name}** · ${p.price > 0 ? T.pts(p.price) : 'ฟรี'}${p.mode === 'exclusive' ? ' · สิทธิ์ขาด' : ''}`).join('\n')
      : 'หมวดนี้ยังไม่มีสินค้า รอติดตามน้า');
  const rows = [categoryMenu()];
  if (items.length) {
    rows.unshift(new ActionRowBuilder().addComponents(
      new StringSelectMenuBuilder().setCustomId('shop:item').setPlaceholder('เลือกสินค้าเพื่อดูรายละเอียด')
        .addOptions(items.map(p => ({
          label: p.name.slice(0, 100), value: p.id,
          description: `${p.price > 0 ? T.pts(p.price) : 'ฟรี'} · ${T.MODES[p.mode]}`.slice(0, 100)
        })))
    ));
  }
  return { embeds: [e], components: rows };
}

async function productCard(client, id) {
  const p = db.getProduct(id);
  if (!p) return { content: 'ไม่พบสินค้านี้แล้วค่ะ', embeds: [], components: [categoryMenu()] };
  const msg = await fetchPost(client, p);
  const e = postEmbeds(p)[0];
  const img = msg && msg.embeds[0] && msg.embeds[0].image;
  if (img) e.setImage(img.url); else e.setImage(null);
  const row = buyRow(p);
  if (msg) row.addComponents(new ButtonBuilder().setLabel('ดูโพสต์และวิดีโอ').setStyle(ButtonStyle.Link).setURL(msg.url));
  return { content: '', embeds: [e], components: [row, categoryMenu()] };
}

// ---------- /คลังของฉัน ----------
function library(user) {
  const seen = new Set();
  const owned = db.purchasesOf(user.id).reverse().filter(x => !seen.has(x.productId) && seen.add(x.productId));
  const items = owned.map(x => ({ x, p: db.getProduct(x.productId) })).filter(o => o.p).slice(0, 25);
  const e = T.embed().setTitle('คลังของฉัน')
    .setDescription(items.length
      ? items.map(({ x, p }) => `\`${p.id}\` **${p.name}** · ซื้อเมื่อ ${T.thaiDate(x.at)}`).join('\n') + '\n\n-# เลือกสินค้าด้านล่างเพื่อรับไฟล์อีกครั้ง'
      : 'ยังไม่มีของในคลังค่ะ ไปช้อปได้ที่ /ร้านค้า น้า');
  const components = items.length ? [new ActionRowBuilder().addComponents(
    new StringSelectMenuBuilder().setCustomId('lib:select').setPlaceholder('เลือกสินค้าเพื่อรับไฟล์')
      .addOptions(items.map(({ p }) => ({ label: p.name.slice(0, 100), value: p.id, description: p.id }))))] : [];
  return { embeds: [e], components };
}

async function sendOwned(interaction, id) {
  const p = db.getProduct(id);
  if (!p || !db.hasPurchased(interaction.user.id, id)) {
    return interaction.reply({ content: 'ไม่พบสินค้านี้ในคลังของคุณค่ะ', flags: T.EPHEMERAL });
  }
  await interaction.deferReply({ flags: T.EPHEMERAL });
  const { payload, missing } = await deliveryPayload(interaction.client, p, interaction.user, null);
  payload.embeds = [T.embed().setTitle(p.name).setDescription(`\`${p.id}\` · ไฟล์ของคุณค่ะ\n\n**สิทธิ์ของผู้ซื้อ**\n${p.rights || T.DEFAULT_RIGHTS[p.mode]}`)];
  if (missing && !p.link) payload.content = 'ไฟล์ของสินค้านี้มีปัญหา แจ้งแอดมินให้หน่อยน้า';
  return interaction.editReply(payload);
}

// ---------- /สินค้า (admin) ----------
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
    const e = T.embed(T.COLORS.berry).setTitle(`ผู้ซื้อ ${p.name}`)
      .setDescription(rows.length ? rows.map(x => `<@${x.userId}> · ${T.pts(x.price)} · ${T.thaiDate(x.at)}`).join('\n').slice(0, 4000) : 'ยังไม่มีคนซื้อ');
    return interaction.reply({ embeds: [e], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
  }

  if (sub === 'ปิดขาย' || sub === 'เปิดขาย') {
    if (p.status === 'sold') return interaction.reply({ content: 'สินค้าสิทธิ์ขาดที่ขายแล้ว เปิดหรือปิดไม่ได้ค่ะ', flags: T.EPHEMERAL });
    const updated = db.updateProduct(p.id, { status: sub === 'ปิดขาย' ? 'closed' : 'active' });
    const ok = await refreshPost(interaction.client, updated).catch(() => false);
    return interaction.reply({ content: `${sub}ให้ **${p.name}** แล้วค่ะ${ok ? '' : ' (หาโพสต์เดิมไม่เจอ)'}`, flags: T.EPHEMERAL });
  }

  if (sub === 'ลบ') {
    const msg = await fetchPost(interaction.client, p);
    if (msg) await msg.delete().catch(() => {});
    db.deleteProduct(p.id);
    T.sendLog(interaction.client, `<@${interaction.user.id}> ลบสินค้า **${p.name}** (\`${p.id}\`)`);
    return interaction.reply({ content: `ลบ **${p.name}** และโพสต์แล้วค่ะ`, flags: T.EPHEMERAL });
  }

  if (sub === 'แก้ไข') {
    await interaction.deferReply({ flags: T.EPHEMERAL });
    const patch = {};
    if (o.getString('ชื่อ')) patch.name = o.getString('ชื่อ');
    if (o.getInteger('ราคา') !== null) patch.price = o.getInteger('ราคา');
    if (o.getString('รายละเอียด')) patch.description = nl(o.getString('รายละเอียด'));
    if (o.getString('สิทธิ์')) patch.rights = nl(o.getString('สิทธิ์'));
    if (o.getString('เวอร์ชัน')) patch.version = o.getString('เวอร์ชัน');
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

module.exports = {
  postProduct, askBuy, confirmBuy, shopHome, categoryView, productCard, library, sendOwned,
  autocomplete, adminProducts
};
