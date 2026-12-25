// MoonVeil Bunny - shop / top-up / commission bot, built to run in 100MB on Discloud
require('dotenv').config({ quiet: true });
const fs = require('fs');
const path = require('path');
const {
  Client, GatewayIntentBits, Events, Options, ActivityType, ActionRowBuilder, ButtonBuilder, ButtonStyle
} = require('discord.js');

const db = require('./db.js');
const T = require('./theme.js');
const { commandJSON } = require('./commands.js');
const wallet = require('./features/wallet.js');
const shop = require('./features/shop.js');
const tickets = require('./features/tickets.js');
const admin = require('./features/admin.js');
const { guidePage } = require('./features/guide.js');

const token = String(process.env.DISCORD_TOKEN || '').trim();
if (token.length < 50) {
  console.error('ยังไม่ได้ใส่ DISCORD_TOKEN ในไฟล์ .env (ดูวิธีใน วิธีติดตั้ง.md)');
  process.exit(1);
}

// Only the Guilds intent and tiny caches: the bot reads everything it needs from interactions
const client = new Client({
  intents: [GatewayIntentBits.Guilds],
  makeCache: Options.cacheWithLimits({
    ...Options.DefaultMakeCacheSettings,
    MessageManager: 0,
    GuildMessageManager: 0,
    DMMessageManager: 0,
    ThreadMemberManager: 0,
    ReactionManager: 0,
    ReactionUserManager: 0,
    PresenceManager: 0,
    VoiceStateManager: 0,
    StageInstanceManager: 0,
    GuildEmojiManager: 0,
    GuildStickerManager: 0,
    GuildScheduledEventManager: 0,
    GuildInviteManager: 0,
    GuildBanManager: 0,
    AutoModerationRuleManager: 0,
    ApplicationCommandManager: 0,
    GuildMemberManager: { maxSize: 50, keepOverLimit: m => m.id === m.client.user.id },
    UserManager: { maxSize: 100, keepOverLimit: u => u.id === u.client.user.id }
  }),
  sweepers: {
    ...Options.DefaultSweeperSettings,
    threads: { interval: 3600, lifetime: 14400 },
    users: { interval: 1800, filter: () => u => u.id !== u.client.user.id },
    guildMembers: { interval: 1800, filter: () => m => m.id !== m.client.user.id }
  }
});

async function registerCommands(guild) {
  try {
    await guild.commands.set(commandJSON());
    console.log(`[CMD] ลงทะเบียนคำสั่งใน ${guild.name}`);
  } catch (err) {
    console.error(`[CMD] ลงทะเบียนคำสั่งใน ${guild.name} ไม่ได้:`, err.message);
  }
}

async function applyProfile() {
  // avatar + name are set once; Discord rate-limits profile changes
  if (db.getMeta().profileApplied) return;
  try {
    await client.user.setAvatar(fs.readFileSync(path.join(T.ASSETS, 'avatar.png')));
    if (client.user.username !== T.BRAND) await client.user.setUsername(T.BRAND).catch(() => {});
    db.updateMeta({ profileApplied: true });
    console.log('[PROFILE] ตั้งรูปและชื่อบอทแล้ว');
  } catch (err) {
    console.warn('[PROFILE] ตั้งรูปบอทไม่ได้ (ลองใหม่ตอนเปิดครั้งหน้า):', err.message);
  }
}

client.once(Events.ClientReady, async () => {
  console.log(`${T.BRAND} ออนไลน์แล้ว: ${client.user.tag} · ${client.guilds.cache.size} เซิร์ฟเวอร์`);
  client.user.setPresence({ activities: [{ name: '𖹭  ֺּׅ ⑅    ซื้อขายสำเร็จบริการ order  𝟸 𝟺   hrs   .', type: ActivityType.Custom }], status: 'online' });
  for (const g of client.guilds.cache.values()) await registerCommands(g);
  applyProfile();
  admin.startDailyBackup(client);
});
client.on(Events.GuildCreate, registerCommands);

// ---------------- router ----------------
async function onCommand(i) {
  switch (i.commandName) {
    case 'คู่มือ': return i.reply({ ...guidePage('start'), flags: T.EPHEMERAL });
    case 'เช็คเงิน': return i.reply({ embeds: [wallet.balanceEmbed(i.user)], flags: T.EPHEMERAL });
    case 'เติมเงิน': {
      const link = i.options.getString('ลิงก์ซอง');
      if (link) { await i.deferReply({ flags: T.EPHEMERAL }); return wallet.redeem(i, link); }
      return i.reply({ embeds: [wallet.topupEmbed()], components: wallet.topupButtons(), flags: T.EPHEMERAL });
    }
    case 'ร้านค้า': return i.reply({ ...shop.shopHome(i.user), flags: T.EPHEMERAL });
    case 'คลังของฉัน': return i.reply({ ...shop.library(i.user), flags: T.EPHEMERAL });
  }

  // everything below is for staff
  if (!T.isAdmin(i.member)) return i.reply({ content: 'คำสั่งนี้สำหรับแอดมินค่ะ', flags: T.EPHEMERAL });
  switch (i.commandName) {
    case 'โพสต์งาน': return shop.postProduct(i);
    case 'สินค้า': return shop.adminProducts(i);
    case 'เงิน': return wallet.adminMoney(i);
    case 'ยอดขาย': return i.reply({ embeds: [admin.salesReport(i.options.getString('ช่วง') || 'today')], flags: T.EPHEMERAL });
    case 'ตั้งค่า': return admin.settings(i);
    case 'สำรองข้อมูล': return admin.backupCommand(i);
    case 'โพสต์แผง': return postPanel(i);
  }
}

async function postPanel(i) {
  const kind = i.options.getString('แผง');
  const perms = i.channel.permissionsFor(i.guild.members.me);
  if (!perms || !perms.has(['ViewChannel', 'SendMessages', 'EmbedLinks', 'AttachFiles'])) {
    return i.reply({ content: 'บอทไม่มีสิทธิ์ส่งข้อความ ฝังลิงก์ หรือแนบไฟล์ในห้องนี้ค่ะ', flags: T.EPHEMERAL });
  }
  let main, components;
  if (kind === 'shop') {
    main = T.embed().setTitle(`ร้านค้า ${T.BRAND}`).setDescription(
      'แอดออน โมเดล 3D และสกินมายคราฟ ซื้อด้วยพอยต์ ได้ไฟล์ทาง DM ทันทีค่ะ\n\n' +
      '**ดูสินค้า** เลือกหมวดและสินค้า\n' +
      '**เติมเงิน** ซอง TrueMoney เข้าทันที 1 บาท = 1 พอยต์\n' +
      '**เช็คเงิน** พอยต์คงเหลือและรายการล่าสุด\n' +
      '**คลังของฉัน** รับไฟล์ที่เคยซื้อได้อีกครั้ง\n\n' +
      '-# ไม่รู้จะเริ่มตรงไหน พิมพ์ /คู่มือ ได้เลยน้า');
    components = [new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId('shop:home').setLabel('ดูสินค้า').setStyle(ButtonStyle.Primary),
      new ButtonBuilder().setCustomId('topup:panel').setLabel('เติมเงิน').setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('wallet:me').setLabel('เช็คเงิน').setStyle(ButtonStyle.Secondary),
      new ButtonBuilder().setCustomId('lib:home').setLabel('คลังของฉัน').setStyle(ButtonStyle.Secondary))];
  } else if (kind === 'topup') {
    main = wallet.topupEmbed();
    components = wallet.topupButtons();
  } else {
    main = tickets.panelEmbed();
    components = tickets.panelRow();
  }
  await i.channel.send({ embeds: [T.bannerEmbed(), main], components, files: [T.bannerFile()] });
  return i.reply({ content: 'โพสต์แผงแล้วค่ะ', flags: T.EPHEMERAL });
}

async function onButton(i) {
  const id = i.customId;
  if (id === 'wallet:me') return i.reply({ embeds: [wallet.balanceEmbed(i.user)], flags: T.EPHEMERAL });
  if (id === 'topup:panel') return i.reply({ embeds: [wallet.topupEmbed()], components: wallet.topupButtons(), flags: T.EPHEMERAL });
  if (id === 'topup:open') return i.showModal(wallet.topupModal());
  if (id === 'shop:home') return i.reply({ ...shop.shopHome(i.user), flags: T.EPHEMERAL });
  if (id === 'lib:home') return i.reply({ ...shop.library(i.user), flags: T.EPHEMERAL });
  if (id === 'buyno') return i.update({ content: 'ยกเลิกแล้วค่ะ', embeds: [], components: [] });
  if (id.startsWith('buy:')) return shop.askBuy(i, id.slice(4));
  if (id.startsWith('buyok:')) return shop.confirmBuy(i, id.slice(6));
  if (id.startsWith('lib:get:')) return shop.sendOwned(i, id.slice(8));
  if (id === 'tk:open') return i.showModal(tickets.openModal());
  if (id.startsWith('tk:')) return tickets.handleButton(i, id.slice(3));
  if (id === 'restore:ok') return admin.confirmRestore(i);
}

async function onSelect(i) {
  const v = i.values[0];
  if (i.customId === 'guide:page') return i.update(guidePage(v));
  if (i.customId === 'shop:cat') return i.update({ content: '', ...shop.categoryView(v) });
  if (i.customId === 'shop:item') { await i.deferUpdate(); return i.editReply(await shop.productCard(client, v)); }
  if (i.customId === 'lib:select') return shop.sendOwned(i, v);
}

async function onModal(i) {
  if (i.customId === 'topup:modal') {
    await i.deferReply({ flags: T.EPHEMERAL });
    return wallet.redeem(i, i.fields.getTextInputValue('url'));
  }
  if (i.customId === 'tk:modal') return tickets.createFromModal(i);
  if (i.customId === 'tk:pricemodal') return tickets.priceModal(i);
}

client.on(Events.InteractionCreate, async (i) => {
  try {
    if (!i.inGuild()) {
      if (i.isRepliable()) await i.reply({ content: 'ใช้บอทในเซิร์ฟเวอร์ของร้านได้เลยค่ะ', flags: T.EPHEMERAL });
      return;
    }
    if (i.isAutocomplete()) return await shop.autocomplete(i);
    if (i.isChatInputCommand()) return await onCommand(i);
    if (i.isButton()) return await onButton(i);
    if (i.isStringSelectMenu()) return await onSelect(i);
    if (i.isModalSubmit()) return await onModal(i);
  } catch (err) {
    console.error(`[ERROR] ${i.customId || i.commandName}:`, err);
    if (!i.isRepliable()) return;
    const msg = { content: 'เกิดข้อผิดพลาด ลองใหม่อีกครั้งน้า ถ้ายังไม่ได้แจ้งแอดมินค่ะ', flags: T.EPHEMERAL };
    if (i.deferred || i.replied) await i.followUp(msg).catch(() => {});
    else await i.reply(msg).catch(() => {});
  }
});

process.on('unhandledRejection', err => console.warn('[UNHANDLED]', err && err.message ? err.message : err));
process.on('uncaughtException', err => console.error('[UNCAUGHT]', err && err.message ? err.message : err));
const shutdown = async () => { try { await client.destroy(); } finally { process.exit(0); } };
process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);

client.login(token).catch(err => {
  console.error('ล็อกอินไม่ได้ เช็ค DISCORD_TOKEN ใน .env:', err.message);
  process.exit(1);
});
