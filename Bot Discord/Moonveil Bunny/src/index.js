// Moonveil bunny - shop / top-up / commission bot, built to run in ~100MB on Discloud
require('dotenv').config({ quiet: true });
const fs = require('fs');
const path = require('path');
const { Client, GatewayIntentBits, Events, Options, ActivityType } = require('discord.js');

const db = require('./db.js');
const T = require('./theme.js');
const P = require('./perms.js');
const guard = require('./guard.js');
const { registerIn } = require('./commands.js');
const wallet = require('./features/wallet.js');
const shop = require('./features/shop.js');
const tickets = require('./features/tickets.js');
const admin = require('./features/admin.js');
const content = require('./features/content.js');
const staff = require('./features/staff.js');
const orders = require('./features/orders.js');
const rooms = require('./features/rooms.js');
const panel = require('./features/panel.js');
const storefront = require('./features/storefront.js');
const S = require('./syslog.js');
const I = require('./i18n.js');
const dm = require('./dm.js');
const context = require('./context.js');
const { upgradeGuilds } = require('./upgrade.js');
// staff rooms and logs use the shop's language
const st = (key, vars) => I.t(key, vars, I.shopLang());
const pkg = require('../package.json');
const { guidePage } = require('./features/guide.js');

const token = String(process.env.DISCORD_TOKEN || '').trim();
if (token.length < 50) {
  console.error('DISCORD_TOKEN is not in the .env file yet (see INSTALL.md)');
  process.exit(1);
}

// staff password: .env keeps only its hash (made by `npm run setup`); every staff action needs it, customers never do
const adminLock = require('./adminLock.js');
const ADMIN_HASH = String(process.env.ADMIN_PASSWORD_HASH || '').trim();
if (!adminLock.isValidHash(ADMIN_HASH)) {
  console.error('The staff password is not set (ADMIN_PASSWORD_HASH in .env). Run `npm run setup` in the bot folder first, then start the bot again');
  process.exit(1);
}
const staffLock = adminLock.createLock({ hash: ADMIN_HASH });

// vouchers left half-done by the last run, read before login: Discord delivers new clicks as soon as the bot is ready,
// and a voucher sent right after the restart must not be mistaken for one cut off by a crash
const redeemingAtStart = db.redeemingRequests().map(r => r.id);

const gate = require('./staffGate.js').createStaffGate(staffLock);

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
    await registerIn(guild);
    console.log(`[CMD] Registered commands in ${guild.name}`);
  } catch (err) {
    console.error(`[CMD] Could not register commands in ${guild.name}:`, err.message);
  }
}

// Avatar once; the account name follows the shop name until it matches (Discord allows ~2 renames per hour).
// Old versions marked the profile as done after naming the bot "MoonVeil Bunny", which is why the name never changed.
async function applyProfile() {
  const meta = db.getMeta();
  if (!meta.avatarApplied && !meta.profileApplied) {
    try {
      await client.user.setAvatar(fs.readFileSync(path.join(T.ASSETS, 'avatar.png')));
      console.log('[PROFILE] Bot avatar set');
    } catch (err) {
      console.warn('[PROFILE] Could not set the bot avatar:', err.message);
    }
  }
  db.updateMeta({ avatarApplied: true, profileApplied: true });
  const wanted = String(db.getSettings().botName || T.brand()).slice(0, 32);
  if (client.user.username !== wanted && !meta.autoRenameDone) {
    try {
      await client.user.setUsername(wanted);
      console.log(`[PROFILE] Bot renamed to ${wanted}`);
      db.updateMeta({ autoRenameDone: true });
    } catch (err) {
      console.warn(`[PROFILE] Could not rename the bot to "${wanted}": ${err.message}. Use /โปรไฟล์บอท (English Discord: /bot_profile), or change it in the Developer Portal`);
    }
  }
}

// the status under the bot's name, in the shop language (/ภาษา changes it at once)
function setPresence() {
  client.user?.setPresence({ activities: [{ name: st('presence'), type: ActivityType.Custom }], status: 'online' });
}

// clicks wait until the start-up work below is done (the 2.6 settings upgrade must finish first)
let markReady;
const ready = new Promise(r => { markReady = r; });

client.once(Events.ClientReady, async () => {
  console.log(`${T.brand()} is online: ${client.user.tag} · ${client.guilds.cache.size} server(s)`);
  try {
    await upgradeGuilds(client);
  } catch (err) {
    console.error('[UPGRADE] Could not split the settings by server:', err.message);
  }
  if (!db.mainGuildId() && client.guilds.cache.size) db.updateSettings({ shopGuildId: client.guilds.cache.first().id });
  markReady();
  S.attach(client);
  S.ok(st('sys.online'), st('sys.onlineDesc', { tag: client.user.tag, version: pkg.version, ram: (process.memoryUsage().rss / 1048576).toFixed(0) }));
  setPresence();
  for (const g of client.guilds.cache.values()) await registerCommands(g);
  applyProfile();
  admin.startDailyBackup(client);
  // the linked storefront channel: panel checked now and every 5 minutes (posted again if deleted)
  storefront.start(client);
  // sealed local copies in data/backups (newest 48): one now, then every hour
  db.snapshot('start');
  // vouchers left half-done by a crash go to staff
  // then waiting requests that never reached the review room are posted again (and every hour)
  wallet.recoverRedeeming(client, redeemingAtStart)
    .catch(err => console.warn('[TOPUP] recover:', err.message))
    .then(() => wallet.repostUnreviewed(client))
    .catch(err => console.warn('[REVIEW] repost:', err.message));
  setInterval(() => {
    db.snapshot('hourly');
    wallet.repostUnreviewed(client).catch(err => console.warn('[REVIEW] repost:', err.message));
  }, 60 * 60e3).unref();
  if (!process.env.OWNER_IDS) console.log('[PERMS] Shop owner = server owner (add others with OWNER_IDS in .env)');
});
client.on(Events.GuildCreate, guild => {
  // the first server the bot ever joins is the main server
  if (!db.mainGuildId()) db.updateSettings({ shopGuildId: guild.id });
  return registerCommands(guild);
});

// ---------------- router ----------------
// staff command -> permission needed lives in perms.js (COMMAND_NEED / needFor)

function subOf(i) {
  try { const s = i.options.getSubcommand(false); return s ? ` ${s}` : ''; } catch { return ''; }
}

// pure screen updates (menus, page buttons) are not counted by the spam guard,
// otherwise picking several add-on options quickly would make the buttons stop answering
const UI_ONLY = /^(calc:opts|calc:mult|guide:page|shop:cat|shop:item|shop:pg:|lib:pg:)/;

function needFor(i) {
  let sub = null;
  try { sub = i.options.getSubcommand(false); } catch { sub = null; }
  return P.needFor(i.commandName, sub);
}

// /ภาษา: shop language and whether members get their own Discord language
async function languageCommand(i) {
  const lang = i.options.getString('ภาษา');
  const follow = i.options.getBoolean('ตามภาษาผู้ใช้');
  const patch = {};
  if (lang) patch.language = lang === 'en' ? 'en' : 'th';
  if (follow !== null) patch.followUserLang = follow;
  const s = Object.keys(patch).length ? db.updateSettings(patch) : db.getSettings();
  const t = I.tr(i);
  const lines = [];
  if (Object.keys(patch).length) lines.push(`**${t('lang.saved')}**`);
  lines.push(t('lang.view', { lang: t(`lang.${I.shopLang(s)}`), mode: t(s.followUserLang === false ? 'lang.fixed' : 'lang.follow') }));
  if (patch.language) {
    lines.push(t('lang.note'));
    setPresence();
    storefront.sync(i.client, null); // the language is shop-wide: every server's storefront
  }
  return i.reply({ embeds: [T.embed().setTitle(t('lang.title')).setDescription(lines.join('\n'))], flags: T.EPHEMERAL });
}

// a shop menu opens in the member's DMs; when their DMs are closed it opens here, seen only by them
async function openShop(i, payload) {
  if (await dm.openInDm(i, payload)) return;
  const note = I.tr(i)('dm.closed');
  return i.reply({ ...payload, content: [payload.content, note].filter(Boolean).join('\n'), flags: T.EPHEMERAL });
}

async function onCommand(i) {
  switch (i.commandName) {
    case 'คู่มือ': return i.reply({ ...guidePage('start', I.langOf(i)), flags: T.EPHEMERAL });
    case 'เช็คเงิน': return i.reply({ embeds: [wallet.balanceEmbed(i.user, { lang: I.langOf(i) })], flags: T.EPHEMERAL });
    case 'เติมเงิน': {
      const link = i.options.getString('ลิงก์ซอง');
      if (link) { await i.deferReply({ flags: T.EPHEMERAL }); return wallet.redeem(i, link); }
      return i.reply({ ...(await wallet.topupView(i.guild, I.langOf(i))), flags: T.EPHEMERAL });
    }
    case 'แจ้งสลิป': return wallet.slip(i);
    case 'ร้านค้า': return openShop(i, shop.shopHome(i.user, I.langOf(i)));
    case 'คลังของฉัน': return openShop(i, shop.library(i.user, 0, I.langOf(i)));
    case 'คิดราคา': return orders.start(i, i.options.getString('ประเภท'));
    case 'ออเดอร์ของฉัน': return i.reply({ embeds: [orders.myOrders(i.user, I.langOf(i))], flags: T.EPHEMERAL });
  }

  // everything below is for the owner and special roles
  const need = needFor(i);
  if (!need) return i.reply({ content: I.tr(i)('common.unknownCommand'), flags: T.EPHEMERAL });
  if (!P.can(i, need)) {
    console.warn(`[PERMS] ${i.user.tag} tried /${i.commandName} without permission`);
    S.warn(st('sys.denied'), st('sys.deniedDesc', { id: i.user.id, tag: i.user.tag, cmd: i.commandName, ch: i.channelId }));
    return P.denied(i, need);
  }
  S.info(st('sys.staffCmd'), st('sys.staffCmdDesc', { id: i.user.id, cmd: `${i.commandName}${subOf(i)}`, ch: i.channelId }), `cmd:${i.id}`);
  switch (i.commandName) {
    case 'โพสต์งาน': return shop.postProduct(i);
    case 'สินค้า': return shop.adminProducts(i);
    case 'เงิน': return wallet.adminMoney(i);
    case 'ยอดขาย': return i.reply({ embeds: [admin.salesReport(i.options.getString('ช่วง') || 'today', I.langOf(i))], flags: T.EPHEMERAL });
    case 'ตั้งค่า': return admin.settings(i);
    case 'สำรองข้อมูล': return admin.backupCommand(i);
    case 'โพสต์แผง': return content.postPanel(i);
    case 'ประกาศ': return content.announce(i);
    case 'ข้อความ': return content.textCommand(i);
    case 'ช่องทางโอน': return admin.payMethods(i);
    case 'ตรวจระบบ': return admin.checkSystem(i);
    case 'สิทธิ์': return staff.staffCommand(i);
    case 'สร้างห้องร้าน': return rooms.createRooms(i);
    case 'ภาษา': return languageCommand(i);
    case 'คิวงาน': return i.reply({ embeds: [orders.queueList(i.guildId, I.langOf(i))], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
    case 'โปรไฟล์บอท': return staff.profileCommand(i);
    case 'แผงควบคุม': return i.reply({ ...panel.home(i), flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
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

// g = the shop's server: i.guild, or in a DM the server dm.gate() found
async function onButton(i, g) {
  const id = i.customId;
  const L = I.langOf(i);
  const inDm = !i.inGuild();
  if (id === 'wallet:me') return i.reply({ embeds: [wallet.balanceEmbed(i.user, { lang: L })], flags: T.EPHEMERAL });
  if (id === 'topup:panel') return i.reply({ ...(await wallet.topupView(g, L)), flags: T.EPHEMERAL });
  if (id === 'topup:open') return i.showModal(wallet.topupModal(L));
  if (id === 'bank:view') return wallet.bankView(i, g);
  if (id === 'slip:open') return i.showModal(wallet.slipModal(L));
  // the shop and the library open in DMs; inside a DM they replace the menu that was clicked
  if (id === 'shop:home') return inDm ? i.update({ content: '', ...shop.shopHome(i.user, L) }) : openShop(i, shop.shopHome(i.user, L));
  if (id === 'lib:home') return inDm ? i.update({ content: '', ...shop.library(i.user, 0, L) }) : openShop(i, shop.library(i.user, 0, L));
  if (id.startsWith('lib:pg:')) return i.update(shop.library(i.user, id.slice(7), I.langOf(i)));
  if (id.startsWith('shop:pg:')) {
    const [, , cat, page] = id.split(':');
    return i.update({ content: '', ...shop.categoryView(cat, page, I.langOf(i)) });
  }
  if (id === 'buyno') return i.update({ content: I.tr(i)('common.cancelled'), embeds: [], components: [] });
  if (id.startsWith('buy:')) return inDm ? shop.askBuy(i, id.slice(4), g) : openShop(i, await shop.buyPrompt(i.user, id.slice(4), g, L));
  if (id.startsWith('buyok:')) return shop.confirmBuy(i, id.slice(6), g);
  if (id.startsWith('lib:get:')) return shop.sendOwned(i, id.slice(8), g);
  if (id.startsWith('rq:')) {
    const [, action, reqId] = id.split(':');
    return wallet.reviewButton(i, action, reqId);
  }
  if (id === 'tk:open') return i.showModal(tickets.openModal(I.langOf(i)));
  if (id.startsWith('tk:')) return tickets.handleButton(i, id.slice(3));
  if (id === 'restore:ok') return admin.confirmRestore(i);
  if (id.startsWith('calc:start:')) return orders.start(i, id.slice(11));
  if (id === 'calc:qty') return orders.qtyModal(i);
  if (id === 'calc:ok') return orders.confirm(i);
  if (id === 'calc:no') return i.update({ content: I.tr(i)('common.cancelled'), embeds: [], components: [] });
  if (id === 'ord:mine') return i.reply({ embeds: [orders.myOrders(i.user, I.langOf(i))], flags: T.EPHEMERAL });
  if (id.startsWith('ord:')) {
    const [, action, code] = id.split(':');
    return orders.queueButton(i, action, code);
  }
}

async function onSelect(i, g) {
  const v = i.values[0];
  if (i.customId === 'guide:page') return i.update(guidePage(v, I.langOf(i)));
  if (i.customId === 'shop:cat') return i.update({ content: '', ...shop.categoryView(v, 0, I.langOf(i)) });
  if (i.customId === 'shop:item') { await i.deferUpdate(); return i.editReply(await shop.productCard(client, v, g, I.langOf(i))); }
  if (i.customId === 'lib:select') return shop.sendOwned(i, v, g);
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
  if (id === 'slip:modal') return wallet.slipFromModal(i);
  if (id === 'tk:modal') return tickets.createFromModal(i);
  if (id === 'tk:pricemodal') return tickets.priceModal(i);
  if (id === 'ann:post' || id === 'ann:edit') return content.announceModal(i);
  if (id === 'tpl:modal') return content.textModal(i);
  if (id === 'calc:qtym') return orders.qtySubmit(i);
  if (id.startsWith('ord:cancelm:')) return orders.cancelModal(i, id.slice(12));
}

// Every click runs inside its server (context.js): settings, texts and logs are that server's.
// In a DM the server is the shop server dm.gate() finds.
async function handle(i) {
  const inDm = !i.inGuild();
  if (i.isAutocomplete()) return inDm ? undefined : onAutocomplete(i);

  // spam guard (owner is never slowed down)
  if (!P.isOwner(i) && !(i.customId && UI_ONLY.test(i.customId))) {
    const g = guard.check(i.user.id);
    if (g !== 'ok') {
      if (g === 'warn') {
        console.warn(`[GUARD] ${i.user.tag} is clicking too fast`);
        S.warn(st('sys.spam'), st('sys.spamDesc', { id: i.user.id, tag: i.user.tag }), `spam:${i.user.id}`);
      }
      // always answer, so Discord never shows "This interaction failed"
      if (i.isRepliable()) await i.reply({ content: I.tr(i)('common.tooFast'), flags: T.EPHEMERAL }).catch(() => {});
      return;
    }
  }

  // DMs (dm.js): shop menus only, for members of the shop's server; staff tools stay in the server
  if (!inDm) return dispatch(i, i.guild);
  const g = await dm.gate(i);
  if (!g) return;
  return context.run(g.id, () => dispatch(i, g));
}

async function dispatch(i, g) {
  // staff password (staffGate.js): after the spam guard, before any feature. Customers are never stopped here.
  if (await gate.handle(i)) return;

  if (i.isChatInputCommand()) return onCommand(i);
  // the control panel: its buttons, every kind of menu (channel, role, text) and its pop-ups
  const isPanel = typeof i.customId === 'string' && i.customId.startsWith('cp:') && (i.isButton() || i.isAnySelectMenu() || i.isModalSubmit());
  // 2.7.5: a panel posted by an older version is found the first time someone clicks one of its buttons
  if (i.isButton() && i.inGuild() && i.message) storefront.adopt(i.client, i.message).catch(() => {});
  if (isPanel) await panel.handle(i);
  else if (i.isButton()) await onButton(i, g);
  else if (i.isStringSelectMenu()) await onSelect(i, g);
  else if (i.isModalSubmit()) await onModal(i, g);
  // in a DM, the menu just clicked (and a new notice) disappear 60 s after this click; receipts and files stay
  if (!i.inGuild()) await dm.afterClick(i, { ms: i.customId === 'bank:view' ? dm.QR_MS : dm.MENU_MS });
}

client.on(Events.InteractionCreate, async (i) => {
  await ready;
  try {
    await context.run(i.guildId || null, () => handle(i));
  } catch (err) {
    console.error(`[ERROR] ${i.customId || i.commandName}:`, err);
    const where = `${st('sys.failedDesc', { id: i.user.id, ch: i.channelId })}\n\`\`\`\n${String((err && err.stack) || err).slice(0, 1500)}\n\`\`\``;
    context.run(i.guildId || null, () => S.error(st('sys.failed', { what: i.commandName ? `/${i.commandName}` : i.customId }), where));
    if (!i.isRepliable()) return;
    const msg = { content: I.tr(i)('common.error'), flags: T.EPHEMERAL };
    if (i.deferred || i.replied) await i.followUp(msg).catch(() => {});
    else await i.reply(msg).catch(() => {});
  }
});

process.on('unhandledRejection', err => {
  console.warn('[UNHANDLED]', err && err.message ? err.message : err);
  S.error(st('sys.unhandled'), String((err && err.stack) || err).slice(0, 1500));
});
process.on('uncaughtException', err => {
  console.error('[UNCAUGHT]', err && err.message ? err.message : err);
  S.error(st('sys.fatal'), String((err && err.stack) || err).slice(0, 1500));
});
const shutdown = async () => { try { await client.destroy(); } finally { process.exit(0); } };
process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
// the server launcher (tools/run.js, STOP-BOT.bat) asks for a clean stop this way
process.on('message', m => { if (m === 'shutdown') shutdown(); });

// A bad or reset token never fixes itself, so the bot stops instead of retrying forever.
// (Discloud's AUTORESTART needs the Platinum plan; discloud.config keeps it false.)
client.on(Events.Invalidated, () => {
  console.error('Discord closed the bot session (the token was reset or expired). The bot will stop. Put the new token in .env, then start it again');
  process.exit(1);
});

client.login(token).catch(err => {
  console.error('Could not log in. Check DISCORD_TOKEN in .env:', err.message);
  console.error('The bot has stopped. If the token leaked, press Reset Token in the Developer Portal and put the new token in .env');
  process.exit(1);
});
