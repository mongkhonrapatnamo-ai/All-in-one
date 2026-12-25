// Moonveil bunny - shop / top-up / commission bot, built to run in ~100MB on Discloud
require('dotenv').config({ quiet: true });
const fs = require('fs');
const path = require('path');
const { Client, GatewayIntentBits, Events, Options, ActivityType } = require('discord.js');

const db = require('./db.js');
const T = require('./theme.js');
const P = require('./perms.js');
const guard = require('./guard.js');
const { commandJSON } = require('./commands.js');
const wallet = require('./features/wallet.js');
const shop = require('./features/shop.js');
const tickets = require('./features/tickets.js');
const admin = require('./features/admin.js');
const content = require('./features/content.js');
const staff = require('./features/staff.js');
const orders = require('./features/orders.js');
const rooms = require('./features/rooms.js');
const S = require('./syslog.js');
const pkg = require('../package.json');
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
  },
  allowedMentions: { parse: [] }
});

async function registerCommands(guild) {
  try {
    await guild.commands.set(commandJSON());
    console.log(`[CMD] ลงทะเบียนคำสั่งใน ${guild.name}`);
  } catch (err) {
    console.error(`[CMD] ลงทะเบียนคำสั่งใน ${guild.name} ไม่ได้:`, err.message);
  }
}

// Avatar once; the account name follows the shop name until it matches (Discord allows ~2 renames per hour).
// Old versions marked the profile as done after naming the bot "MoonVeil Bunny", which is why the name never changed.
async function applyProfile() {
  const meta = db.getMeta();
  if (!meta.avatarApplied && !meta.profileApplied) {
    try {
      await client.user.setAvatar(fs.readFileSync(path.join(T.ASSETS, 'avatar.png')));
      console.log('[PROFILE] ตั้งรูปบอทแล้ว');
    } catch (err) {
      console.warn('[PROFILE] ตั้งรูปบอทไม่ได้:', err.message);
    }
  }
  db.updateMeta({ avatarApplied: true, profileApplied: true });
  const wanted = String(db.getSettings().botName || T.brand()).slice(0, 32);
  if (client.user.username !== wanted && !meta.autoRenameDone) {
    try {
      await client.user.setUsername(wanted);
      console.log(`[PROFILE] เปลี่ยนชื่อบอทเป็น ${wanted} แล้ว`);
      db.updateMeta({ autoRenameDone: true });
    } catch (err) {
      console.warn(`[PROFILE] เปลี่ยนชื่อบอทเป็น "${wanted}" ไม่ได้: ${err.message} (ใช้ /โปรไฟล์บอท หรือเปลี่ยนที่ Developer Portal)`);
    }
  }
}

client.once(Events.ClientReady, async () => {
  console.log(`${T.brand()} ออนไลน์แล้ว: ${client.user.tag} · ${client.guilds.cache.size} เซิร์ฟเวอร์`);
  S.attach(client);
  S.ok('บอทออนไลน์', `${client.user.tag} · เวอร์ชัน ${pkg.version} · RAM ${(process.memoryUsage().rss / 1048576).toFixed(0)}MB`);
  client.user.setPresence({ activities: [{ name: '𖹭  ֺּׅ ⑅    ซื้อขายสำเร็จบริการ order  𝟸 𝟺   hrs   .', type: ActivityType.Custom }], status: 'online' });
  for (const g of client.guilds.cache.values()) await registerCommands(g);
  applyProfile();
  admin.startDailyBackup(client);
  if (!process.env.OWNER_IDS) console.log('[PERMS] เจ้าของร้าน = เจ้าของเซิร์ฟเวอร์ (เพิ่มคนอื่นได้ด้วย OWNER_IDS ใน .env)');
});
client.on(Events.GuildCreate, registerCommands);

// ---------------- router ----------------
// staff command -> permission needed (OWNER = server owner / OWNER_IDS only)
const NEED = {
  'โพสต์งาน': 'products',
  'คิวงาน': 'orders',
  'สินค้า': 'products',
  'ยอดขาย': 'sales',
  'โพสต์แผง': 'panels',
  'ประกาศ': 'panels',
  'ข้อความ': 'panels',
  'ตั้งค่า': 'settings',
  'สร้างห้องร้าน': 'settings',
  'ช่องทางโอน': 'settings',
  'ตรวจระบบ': 'settings',
  'โปรไฟล์บอท': 'profile',
  'สิทธิ์': P.OWNER
};

function subOf(i) {
  try { const s = i.options.getSubcommand(false); return s ? ` ${s}` : ''; } catch { return ''; }
}

// pure screen updates (menus, page buttons) are not counted by the spam guard,
// otherwise picking several add-on options quickly would make the buttons stop answering
const UI_ONLY = /^(calc:opts|calc:mult|guide:page|shop:cat|shop:item|shop:pg:|lib:pg:)/;

function needFor(i) {
  if (i.commandName === 'เงิน') {
    const sub = i.options.getSubcommand();
    return sub === 'เพิ่ม' || sub === 'หัก' ? 'money_edit' : 'money_view';
  }
  if (i.commandName === 'สำรองข้อมูล') {
    return i.options.getSubcommand() === 'กู้คืน' ? P.OWNER : 'backup';
  }
  return NEED[i.commandName];
}

async function onCommand(i) {
  switch (i.commandName) {
    case 'คู่มือ': return i.reply({ ...guidePage('start'), flags: T.EPHEMERAL });
    case 'เช็คเงิน': return i.reply({ embeds: [wallet.balanceEmbed(i.user)], flags: T.EPHEMERAL });
    case 'เติมเงิน': {
      const link = i.options.getString('ลิงก์ซอง');
      if (link) { await i.deferReply({ flags: T.EPHEMERAL }); return wallet.redeem(i, link); }
      return i.reply({ ...(await wallet.topupView(i.guild)), flags: T.EPHEMERAL });
    }
    case 'แจ้งสลิป': return wallet.slip(i);
    case 'ร้านค้า': return i.reply({ ...shop.shopHome(i.user), flags: T.EPHEMERAL });
    case 'คลังของฉัน': return i.reply({ ...shop.library(i.user), flags: T.EPHEMERAL });
    case 'คิดราคา': return orders.start(i, i.options.getString('ประเภท'));
    case 'ออเดอร์ของฉัน': return i.reply({ embeds: [orders.myOrders(i.user)], flags: T.EPHEMERAL });
  }

  // everything below is for the owner and special roles
  const need = needFor(i);
  if (!need) return i.reply({ content: 'ไม่รู้จักคำสั่งนี้ค่ะ', flags: T.EPHEMERAL });
  if (!P.can(i, need)) {
    console.warn(`[PERMS] ${i.user.tag} ลองใช้ /${i.commandName} โดยไม่มีสิทธิ์`);
    S.warn('ใช้คำสั่งโดยไม่มีสิทธิ์', `<@${i.user.id}> (${i.user.tag}) ลองใช้ \`/${i.commandName}\` ใน <#${i.channelId}>`);
    return P.denied(i, need);
  }
  S.info('ทีมงานใช้คำสั่ง', `<@${i.user.id}> \`/${i.commandName}${subOf(i)}\` ใน <#${i.channelId}>`, `cmd:${i.id}`);
  switch (i.commandName) {
    case 'โพสต์งาน': return shop.postProduct(i);
    case 'สินค้า': return shop.adminProducts(i);
    case 'เงิน': return wallet.adminMoney(i);
    case 'ยอดขาย': return i.reply({ embeds: [admin.salesReport(i.options.getString('ช่วง') || 'today')], flags: T.EPHEMERAL });
    case 'ตั้งค่า': return admin.settings(i);
    case 'สำรองข้อมูล': return admin.backupCommand(i);
    case 'โพสต์แผง': return content.postPanel(i);
    case 'ประกาศ': return content.announce(i);
    case 'ข้อความ': return content.textCommand(i);
    case 'ช่องทางโอน': return admin.payMethods(i);
    case 'ตรวจระบบ': return admin.checkSystem(i);
    case 'สิทธิ์': return staff.staffCommand(i);
    case 'สร้างห้องร้าน': return rooms.createRooms(i);
    case 'คิวงาน': return i.reply({ embeds: [orders.queueList(i.guildId)], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
    case 'โปรไฟล์บอท': return staff.profileCommand(i);
  }
}

async function onAutocomplete(i) {
  if (i.commandName === 'ช่องทางโอน' || i.commandName === 'แจ้งสลิป') {
    const q = String(i.options.getFocused() || '').toLowerCase();
    const names = (db.getSettings().payMethods || []).map(m => m.name).filter(n => !q || n.toLowerCase().includes(q));
    return i.respond(names.slice(0, 25).map(n => ({ name: n.slice(0, 100), value: n.slice(0, 100) })));
  }
  if (!P.isStaff(i)) return i.respond([]); // product names in autocomplete are for staff only
  return shop.autocomplete(i);
}

async function onButton(i) {
  const id = i.customId;
  if (id === 'wallet:me') return i.reply({ embeds: [wallet.balanceEmbed(i.user)], flags: T.EPHEMERAL });
  if (id === 'topup:panel') return i.reply({ ...(await wallet.topupView(i.guild)), flags: T.EPHEMERAL });
  if (id === 'topup:open') return i.showModal(wallet.topupModal());
  if (id === 'bank:view') return wallet.bankView(i);
  if (id === 'shop:home') return i.reply({ ...shop.shopHome(i.user), flags: T.EPHEMERAL });
  if (id === 'lib:home') return i.reply({ ...shop.library(i.user), flags: T.EPHEMERAL });
  if (id.startsWith('lib:pg:')) return i.update(shop.library(i.user, id.slice(7)));
  if (id.startsWith('shop:pg:')) {
    const [, , cat, page] = id.split(':');
    return i.update({ content: '', ...shop.categoryView(cat, page) });
  }
  if (id === 'buyno') return i.update({ content: 'ยกเลิกแล้วค่ะ', embeds: [], components: [] });
  if (id.startsWith('buy:')) return shop.askBuy(i, id.slice(4));
  if (id.startsWith('buyok:')) return shop.confirmBuy(i, id.slice(6));
  if (id.startsWith('lib:get:')) return shop.sendOwned(i, id.slice(8));
  if (id.startsWith('rq:')) {
    const [, action, reqId] = id.split(':');
    return wallet.reviewButton(i, action, reqId);
  }
  if (id === 'tk:open') return i.showModal(tickets.openModal());
  if (id.startsWith('tk:')) return tickets.handleButton(i, id.slice(3));
  if (id === 'restore:ok') return admin.confirmRestore(i);
  if (id.startsWith('calc:start:')) return orders.start(i, id.slice(11));
  if (id === 'calc:qty') return orders.qtyModal(i);
  if (id === 'calc:ok') return orders.confirm(i);
  if (id === 'calc:no') return i.update({ content: 'ยกเลิกแล้วค่ะ', embeds: [], components: [] });
  if (id === 'ord:mine') return i.reply({ embeds: [orders.myOrders(i.user)], flags: T.EPHEMERAL });
  if (id.startsWith('ord:')) {
    const [, action, code] = id.split(':');
    return orders.queueButton(i, action, code);
  }
}

async function onSelect(i) {
  const v = i.values[0];
  if (i.customId === 'guide:page') return i.update(guidePage(v));
  if (i.customId === 'shop:cat') return i.update({ content: '', ...shop.categoryView(v) });
  if (i.customId === 'shop:item') { await i.deferUpdate(); return i.editReply(await shop.productCard(client, v, i.guild)); }
  if (i.customId === 'lib:select') return shop.sendOwned(i, v);
  if (i.customId === 'calc:opts' || i.customId === 'calc:mult') return orders.onSelect(i);
}

async function onModal(i) {
  const id = i.customId;
  if (id === 'topup:modal') {
    await i.deferReply({ flags: T.EPHEMERAL });
    return wallet.redeem(i, i.fields.getTextInputValue('url'));
  }
  if (id.startsWith('rq:')) {
    const [, action, reqId] = id.split(':');
    return wallet.reviewModal(i, action, reqId);
  }
  if (id === 'tk:modal') return tickets.createFromModal(i);
  if (id === 'tk:pricemodal') return tickets.priceModal(i);
  if (id === 'ann:post' || id === 'ann:edit') return content.announceModal(i);
  if (id === 'tpl:modal') return content.textModal(i);
  if (id === 'calc:qtym') return orders.qtySubmit(i);
  if (id.startsWith('ord:cancelm:')) return orders.cancelModal(i, id.slice(12));
}

client.on(Events.InteractionCreate, async (i) => {
  try {
    if (!i.inGuild()) {
      if (i.isRepliable()) await i.reply({ content: 'ใช้บอทในเซิร์ฟเวอร์ของร้านได้เลยค่ะ', flags: T.EPHEMERAL });
      return;
    }
    if (i.isAutocomplete()) return await onAutocomplete(i);

    // spam guard (owner is never slowed down)
    if (!P.isOwner(i) && !(i.customId && UI_ONLY.test(i.customId))) {
      const g = guard.check(i.user.id);
      if (g !== 'ok') {
        if (g === 'warn') {
          console.warn(`[GUARD] ${i.user.tag} กดถี่เกินไป`);
          S.warn('กดถี่เกินไป', `<@${i.user.id}> (${i.user.tag}) ถูกพัก 10 วินาที`, `spam:${i.user.id}`);
        }
        // always answer, so Discord never shows "This interaction failed"
        if (i.isRepliable()) await i.reply({ content: 'กดเร็วเกินไปแล้วค่ะ รอสัก 10 วินาทีแล้วลองใหม่น้า', flags: T.EPHEMERAL }).catch(() => {});
        return;
      }
    }

    if (i.isChatInputCommand()) return await onCommand(i);
    if (i.isButton()) return await onButton(i);
    if (i.isStringSelectMenu()) return await onSelect(i);
    if (i.isModalSubmit()) return await onModal(i);
  } catch (err) {
    console.error(`[ERROR] ${i.customId || i.commandName}:`, err);
    S.error(`ทำงานไม่สำเร็จ: ${i.commandName ? `/${i.commandName}` : i.customId}`, `ผู้ใช้ <@${i.user.id}> ใน <#${i.channelId}>\n\`\`\`\n${String((err && err.stack) || err).slice(0, 1500)}\n\`\`\``);
    if (!i.isRepliable()) return;
    const msg = { content: 'เกิดข้อผิดพลาด ลองใหม่อีกครั้งน้า ถ้ายังไม่ได้แจ้งแอดมินค่ะ', flags: T.EPHEMERAL };
    if (i.deferred || i.replied) await i.followUp(msg).catch(() => {});
    else await i.reply(msg).catch(() => {});
  }
});

process.on('unhandledRejection', err => {
  console.warn('[UNHANDLED]', err && err.message ? err.message : err);
  S.error('ข้อผิดพลาดที่ไม่ได้จัดการ', String((err && err.stack) || err).slice(0, 1500));
});
process.on('uncaughtException', err => {
  console.error('[UNCAUGHT]', err && err.message ? err.message : err);
  S.error('ข้อผิดพลาดร้ายแรง', String((err && err.stack) || err).slice(0, 1500));
});
const shutdown = async () => { try { await client.destroy(); } finally { process.exit(0); } };
process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);

client.login(token).catch(err => {
  console.error('ล็อกอินไม่ได้ เช็ค DISCORD_TOKEN ใน .env:', err.message);
  process.exit(1);
});
