// Admin tools: /ยอดขาย, /ตั้งค่า, /สำรองข้อมูล (+ daily automatic backup)
const { AttachmentBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle } = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');
const P = require('../perms.js');

// ---------- /ยอดขาย ----------
function rangeStart(range) {
  // Bangkok is UTC+7 with no daylight saving
  const now = new Date(Date.now() + 7 * 3600e3);
  const y = now.getUTCFullYear(), m = now.getUTCMonth(), d = now.getUTCDate();
  const bkkMidnight = (yy, mm, dd) => new Date(Date.UTC(yy, mm, dd) - 7 * 3600e3).toISOString();
  if (range === 'today') return { since: bkkMidnight(y, m, d), label: 'วันนี้' };
  if (range === 'week') return { since: new Date(Date.now() - 7 * 86400e3).toISOString(), label: '7 วันล่าสุด' };
  if (range === 'month') return { since: bkkMidnight(y, m, 1), label: 'เดือนนี้' };
  return { since: null, label: 'ทั้งหมด' };
}

function salesReport(range = 'today') {
  const { since, label } = rangeStart(range);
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
      return `\`${i + 1}\` ${p ? p.name : id} · ขาย ${v.n} · ${T.pts(v.pts)}`;
    });
  const buyers = new Set(purchases.map(p => p.userId)).size;
  return T.embed(T.COLORS.berry).setTitle(`ยอดขาย · ${label}`)
    .addFields(
      { name: 'เงินเติมเข้า', value: `**${sum('topup').toLocaleString('en-US')} บาท**\n-# ${count('topup')} รายการ`, inline: true },
      { name: 'ขายสินค้า', value: `**${T.pts(sum('purchase'))}**\n-# ${purchases.length} ชิ้น · ${buyers} คน`, inline: true },
      { name: 'งานสั่งทำ', value: `**${T.pts(sum('ticket'))}**\n-# ${count('ticket')} ตั๋ว`, inline: true },
      { name: 'ออเดอร์แอดออน', value: `**${T.pts(sum('addon_order') - sum('refund'))}**\n-# ${count('addon_order')} ออเดอร์ · คืน ${count('refund')}`, inline: true },
      { name: 'แอดมินเพิ่ม / หัก', value: `+${sum('admin_add').toLocaleString('en-US')} / −${sum('admin_remove').toLocaleString('en-US')} พอยต์`, inline: true },
      { name: 'สินค้าขายดี', value: top.length ? top.join('\n') : '-# ยังไม่มีการขาย' }
    )
    .setTimestamp();
}

// ---------- /ตั้งค่า ----------
function settingsEmbed() {
  const s = db.getSettings();
  const ch = id => (id ? `<#${id}>` : '**ยังไม่ตั้ง**');
  const phone = String(process.env.TRUEMONEY_PHONE || '').replace(/[^0-9]/g, '');
  const roles = Object.keys(s.staffRoles || {});
  return T.embed(T.COLORS.berry).setTitle('การตั้งค่า')
    .addFields(
      { name: 'ยศพิเศษที่ใช้บอทได้', value: roles.length ? `${roles.map(r => `<@&${r}>`).join(' ')}\n-# ดูละเอียดที่ /สิทธิ์ ดู` : '**ยังไม่ตั้ง** ตอนนี้ใช้ได้แค่เจ้าของร้าน · ให้สิทธิ์ด้วย /สิทธิ์ ให้', inline: false },
      { name: 'ห้องแจ้งเตือน (เงิน/ขาย)', value: ch(s.logChannelId), inline: true },
      { name: 'ห้อง log ระบบ', value: s.systemLogChannelId ? `<#${s.systemLogChannelId}>` : (s.logChannelId ? 'ใช้ห้องแจ้งเตือนแทน' : '**ยังไม่ตั้ง**'), inline: true },
      { name: 'ห้องเก็บไฟล์', value: ch(s.storageChannelId), inline: true },
      { name: 'ห้องสำรองข้อมูล', value: ch(s.backupChannelId), inline: true },
      { name: 'ห้องตรวจเงิน', value: s.reviewChannelId ? `<#${s.reviewChannelId}>` : (s.logChannelId ? 'ใช้ห้องแจ้งเตือนแทน' : '**ยังไม่ตั้ง**'), inline: true },
      { name: 'ห้องคิวงาน', value: s.orderChannelId ? `<#${s.orderChannelId}>` : (s.reviewChannelId || s.logChannelId ? 'ใช้ห้องตรวจเงิน/แจ้งเตือนแทน' : '**ยังไม่ตั้ง**'), inline: true },
      { name: 'เติมซอง TrueMoney', value: s.topupMode === 'manual' ? 'แอดมินกดยืนยันทุกซอง' : 'อัตโนมัติ (ถ้าเชื่อมต่อไม่ได้ ส่งให้แอดมินยืนยันแทน)', inline: true },
      { name: 'ช่องทางโอน', value: `${(s.payMethods || []).length} ช่องทาง · /ช่องทางโอน`, inline: true },
      { name: 'เบอร์รับซอง TrueMoney', value: phone.length === 10 ? `ตั้งแล้ว (ลงท้าย ${phone.slice(-4)})` : '**ยังไม่ตั้ง** ใส่ TRUEMONEY_PHONE ในไฟล์ .env', inline: false }
    )
    .setDescription('-# เลือกห้องจากรายการใน `/ตั้งค่า` ได้เลย ไม่ต้องใส่ ID · หรือพิมพ์ `/สร้างห้องร้าน` ให้บอทสร้างห้องลับครบชุดและตั้งค่าให้เอง\n-# ทุกห้องควรเป็นห้องที่ลูกค้ามองไม่เห็น');
}

async function settings(interaction) {
  const o = interaction.options;
  const patch = {};
  const mode = o.getString('โหมดเติมซอง');
  if (mode) patch.topupMode = mode === 'manual' ? 'manual' : 'auto';
  for (const [opt, key] of [['ห้องแจ้งเตือน', 'logChannelId'], ['ห้องlogระบบ', 'systemLogChannelId'], ['ห้องเก็บไฟล์', 'storageChannelId'], ['ห้องสำรองข้อมูล', 'backupChannelId'], ['ห้องตรวจเงิน', 'reviewChannelId'], ['ห้องคิวงาน', 'orderChannelId']]) {
    const ch = o.getChannel(opt);
    if (!ch) continue;
    const perms = ch.permissionsFor(interaction.guild.members.me);
    if (!perms || !perms.has(['ViewChannel', 'SendMessages', 'AttachFiles', 'ReadMessageHistory'])) {
      return interaction.reply({ content: `บอทยังไม่มีสิทธิ์ใน <#${ch.id}> (ต้องมี ดูห้อง ส่งข้อความ แนบไฟล์ อ่านประวัติข้อความ)`, flags: T.EPHEMERAL });
    }
    patch[key] = ch.id;
  }
  if (Object.keys(patch).length) {
    db.updateSettings(patch);
    T.sendLog(interaction.client, `<@${interaction.user.id}> เปลี่ยนการตั้งค่า: ${Object.keys(patch).join(', ')}`);
  }
  return interaction.reply({
    content: Object.keys(patch).length ? 'บันทึกแล้วค่ะ' : undefined,
    embeds: [settingsEmbed()], flags: T.EPHEMERAL
  });
}

// ---------- backups ----------
function backupFile() {
  const stamp = new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 16).replace(/[:T]/g, '-');
  return new AttachmentBuilder(Buffer.from(JSON.stringify(db.raw(), null, 1), 'utf8'), { name: `moonveil-backup-${stamp}.json` });
}

async function sendBackup(client, reason = 'อัตโนมัติรายวัน') {
  const { backupChannelId } = db.getSettings();
  if (!backupChannelId) return { ok: false, why: 'ยังไม่ได้ตั้งห้องสำรองข้อมูล ใช้ `/ตั้งค่า ห้องสำรองข้อมูล:`' };
  const ch = await client.channels.fetch(backupChannelId).catch(() => null);
  if (!ch) return { ok: false, why: 'หาห้องสำรองข้อมูลไม่เจอ ตั้งใหม่ด้วย /ตั้งค่า' };
  const d = db.raw();
  const total = Object.values(d.wallets).reduce((s, w) => s + w.points, 0);
  await ch.send({
    content: `สำรองข้อมูล (${reason}) · สมาชิก ${Object.keys(d.wallets).length} คน · พอยต์คงค้าง ${T.pts(total)} · สินค้า ${Object.keys(d.products).length} รายการ\n-# กู้คืนด้วย /สำรองข้อมูล กู้คืน แล้วแนบไฟล์นี้`,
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
    if (r.ok) console.log('[BACKUP] ส่งไฟล์สำรองรายวันแล้ว');
  };
  setTimeout(tick, 60e3);
  setInterval(tick, 60 * 60e3).unref();
}

const pendingRestore = new Map(); // userId -> parsed backup

async function backupCommand(interaction) {
  const sub = interaction.options.getSubcommand();
  if (sub === 'ส่งตอนนี้') {
    await interaction.deferReply({ flags: T.EPHEMERAL });
    const r = await sendBackup(interaction.client, `สั่งโดย ${interaction.user.username}`);
    return interaction.editReply(r.ok ? `ส่งไฟล์สำรองไปที่ <#${r.channelId}> แล้วค่ะ` : r.why);
  }
  // กู้คืน
  const att = interaction.options.getAttachment('ไฟล์');
  if (!/\.json$/i.test(att.name) || att.size > 20 * 1024 * 1024) {
    return interaction.reply({ content: 'ต้องเป็นไฟล์ .json จากห้องสำรองข้อมูลเท่านั้นค่ะ', flags: T.EPHEMERAL });
  }
  await interaction.deferReply({ flags: T.EPHEMERAL });
  let parsed;
  try {
    const res = await fetch(att.url);
    parsed = JSON.parse(await res.text());
    if (!parsed || typeof parsed.wallets !== 'object' || !Array.isArray(parsed.ledger)) throw new Error('bad');
  } catch {
    return interaction.editReply(`อ่านไฟล์ไม่ได้ หรือไม่ใช่ไฟล์สำรองของ ${T.brand()} ค่ะ`);
  }
  pendingRestore.set(interaction.user.id, parsed);
  setTimeout(() => pendingRestore.delete(interaction.user.id), 5 * 60e3).unref();
  const total = Object.values(parsed.wallets).reduce((s, w) => s + (w.points || 0), 0);
  return interaction.editReply({
    content: `ไฟล์นี้มีสมาชิก **${Object.keys(parsed.wallets).length}** คน พอยต์คงค้าง **${T.pts(total)}** สินค้า **${Object.keys(parsed.products || {}).length}** รายการ\n` +
      '**ข้อมูลปัจจุบันทั้งหมดจะถูกแทนที่** บอทจะส่งไฟล์สำรองของข้อมูลปัจจุบันลงห้องสำรองก่อนกู้ให้อัตโนมัติ',
    components: [new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId('restore:ok').setLabel('กู้คืนเลย').setStyle(ButtonStyle.Danger),
      new ButtonBuilder().setCustomId('buyno').setLabel('ยกเลิก').setStyle(ButtonStyle.Secondary))]
  });
}

async function confirmRestore(interaction) {
  if (!P.isOwner(interaction)) return interaction.reply({ content: 'กู้คืนข้อมูลได้เฉพาะเจ้าของร้านค่ะ', flags: T.EPHEMERAL });
  const parsed = pendingRestore.get(interaction.user.id);
  if (!parsed) return interaction.update({ content: 'หมดเวลาแล้ว สั่ง /สำรองข้อมูล กู้คืน ใหม่อีกครั้งน้า', components: [] });
  await interaction.update({ content: 'กำลังกู้คืน...', components: [] });
  await sendBackup(interaction.client, 'ก่อนกู้คืน').catch(() => {});
  const keepSettings = db.getSettings();
  db.replaceAll(parsed);
  // channel / role settings of the running server win over the file's
  db.updateSettings(Object.fromEntries(Object.entries(keepSettings).filter(([, v]) => v)));
  pendingRestore.delete(interaction.user.id);
  T.sendLog(interaction.client, `<@${interaction.user.id}> กู้คืนข้อมูลจากไฟล์สำรอง`);
  return interaction.editReply('กู้คืนข้อมูลเรียบร้อยค่ะ');
}

// ---------- /ช่องทางโอน (bank / PromptPay QR codes shown to customers) ----------
async function payMethods(interaction) {
  const sub = interaction.options.getSubcommand();
  const list = [...(db.getSettings().payMethods || [])];

  if (sub === 'รายการ') {
    return interaction.reply({
      embeds: [T.embed(T.COLORS.berry).setTitle(`ช่องทางโอน ${list.length}/5`)
        .setDescription(list.length ? list.map((m, n) => `**${n + 1}. ${m.name}**${m.detail ? `\n-# ${m.detail.split('\n')[0].slice(0, 100)}` : ''}`).join('\n') +
          '\n\n-# ลูกค้าเห็นตอนกดปุ่ม **โอนธนาคาร / พร้อมเพย์** ในแผงเติมเงิน' : 'ยังไม่มี เพิ่มด้วย `/ช่องทางโอน เพิ่ม`')],
      flags: T.EPHEMERAL
    });
  }

  if (sub === 'ลบ') {
    const name = interaction.options.getString('ชื่อ');
    const next = list.filter(m => m.name !== name);
    if (next.length === list.length) return interaction.reply({ content: `ไม่พบช่องทาง **${name}** ค่ะ`, flags: T.EPHEMERAL });
    db.updateSettings({ payMethods: next });
    T.sendLog(interaction.client, `<@${interaction.user.id}> ลบช่องทางโอน **${name}**`);
    return interaction.reply({ content: `ลบช่องทาง **${name}** แล้วค่ะ`, flags: T.EPHEMERAL });
  }

  // เพิ่ม
  const name = interaction.options.getString('ชื่อ').trim().slice(0, 60);
  const att = interaction.options.getAttachment('รูปqr');
  const detail = (interaction.options.getString('รายละเอียด') || '').replace(/\\n/g, '\n').trim().slice(0, 500) || null;
  if (!T.isImageAtt(att)) return interaction.reply({ content: 'รูป QR ต้องเป็น png jpg หรือ webp ค่ะ', flags: T.EPHEMERAL });
  if (att.size > 8 * T.MB) return interaction.reply({ content: 'รูป QR ต้องไม่เกิน 8MB ค่ะ', flags: T.EPHEMERAL });
  const others = list.filter(m => m.name !== name);
  if (others.length >= 5) return interaction.reply({ content: 'เพิ่มได้สูงสุด 5 ช่องทางค่ะ ลบอันเก่าก่อนน้า', flags: T.EPHEMERAL });
  await interaction.deferReply({ flags: T.EPHEMERAL });
  let file;
  try { file = await T.storeAttachment(interaction.client, att, `QR ช่องทางโอน ${name}`, interaction.user.id); }
  catch (err) { return interaction.editReply(err.message); }
  db.updateSettings({ payMethods: [...others, { name, detail, file }] });
  T.sendLog(interaction.client, `<@${interaction.user.id}> ${others.length < list.length ? 'แก้' : 'เพิ่ม'}ช่องทางโอน **${name}**`);
  return interaction.editReply(`บันทึกช่องทาง **${name}** แล้วค่ะ ลูกค้าเห็นตอนกด **โอนธนาคาร / พร้อมเพย์**\n-# ตรวจว่า QR สแกนแล้วขึ้นชื่อบัญชีถูกต้องก่อนเปิดใช้น้า`);
}

// ---------- /ตรวจระบบ ----------
const KIND_TEXT = {
  blocked: 'TrueMoney / Cloudflare **บล็อกเครื่องที่รันบอท** (มักเป็นเพราะเซิร์ฟเวอร์อยู่ต่างประเทศ)',
  network: 'ต่ออินเทอร์เน็ตไป TrueMoney ไม่ได้ (หมดเวลา / DNS / เครือข่าย)',
  not_json: 'TrueMoney ตอบกลับมาแบบที่อ่านไม่ได้',
  empty: 'TrueMoney ไม่ตอบอะไรกลับมา'
};

async function checkSystem(interaction) {
  await interaction.deferReply({ flags: T.EPHEMERAL });
  const tmw = require('../tmw.js');
  const phone = String(process.env.TRUEMONEY_PHONE || '').replace(/[^0-9]/g, '');
  const d = await tmw.diagnose();
  const s = db.getSettings();
  const lines = [];
  lines.push(`**เบอร์รับซอง (.env)** ${phone.length === 10 ? `ถูกต้อง · ลงท้าย ${phone.slice(-4)}` : '**ไม่ถูกต้อง** ต้องเป็นตัวเลข 10 หลัก'}`);
  lines.push(`**โปรแกรม curl** ${d.curl ? `มี · ${d.curl}` : 'ไม่มีในเครื่องนี้ (บอทใช้ fetch ของ Node แทน)'}`);
  if (d.test.ok) {
    lines.push(`**ทดสอบเชื่อมต่อ TrueMoney** สำเร็จ · สถานะระบบซอง \`${d.test.code}\``);
    if (d.test.code !== 'SUCCESS') lines.push('-# ระบบซองของ TrueMoney ปิดปรับปรุงอยู่ ลองใหม่ภายหลัง');
  } else {
    lines.push(`**ทดสอบเชื่อมต่อ TrueMoney** ไม่สำเร็จ`);
    const k = d.last && d.last.kind;
    lines.push(KIND_TEXT[k] || `สาเหตุ: ${d.test.error}`);
    if (d.last) lines.push(`-# รายละเอียด: ${d.last.detail.slice(0, 200)}`);
    lines.push('\n**ทางแก้**\n• ตั้ง `/ตั้งค่า โหมดเติมซอง:แอดมินยืนยัน` ลูกค้ายังส่งซองได้ แอดมินกดรับเองแล้วกดยืนยัน\n• หรือย้ายไปรันบอทบนเครื่อง/โฮสต์ที่อยู่ในไทย (ดู วิธีติดตั้ง.md หัวข้อ TrueMoney)');
  }
  if (d.last && d.test.ok) lines.push(`-# ปัญหาล่าสุดที่เคยเจอ (${T.thaiDate(d.last.at)}): ${KIND_TEXT[d.last.kind] || d.last.kind}`);
  lines.push('');
  lines.push(`**ห้องตรวจเงิน** ${s.reviewChannelId ? `<#${s.reviewChannelId}>` : s.logChannelId ? 'ใช้ห้องแจ้งเตือน' : '**ยังไม่ตั้ง** คำขอสลิป/ซองจะส่งไม่ได้'}`);
  // can the bot really post in every room that is set?
  const me = interaction.guild.members.me;
  const roomChecks = [['ห้องแจ้งเตือน', s.logChannelId], ['ห้อง log ระบบ', s.systemLogChannelId], ['ห้องตรวจเงิน', s.reviewChannelId], ['ห้องคิวงาน', s.orderChannelId], ['ห้องเก็บไฟล์', s.storageChannelId], ['ห้องสำรองข้อมูล', s.backupChannelId]];
  const roomProblems = [];
  for (const [label, id] of roomChecks) {
    if (!id) continue;
    const ch = await interaction.guild.channels.fetch(id).catch(() => null);
    if (!ch) { roomProblems.push(`${label}: ห้องถูกลบไปแล้ว ตั้งใหม่ด้วย /ตั้งค่า หรือ /สร้างห้องร้าน`); continue; }
    const p = ch.permissionsFor(me);
    if (!p || !p.has(['ViewChannel', 'SendMessages', 'EmbedLinks', 'AttachFiles', 'ReadMessageHistory'])) roomProblems.push(`${label} <#${id}>: บอทส่งข้อความหรือแนบไฟล์ในห้องนี้ไม่ได้`);
  }
  lines.push(roomProblems.length ? `**ห้องที่มีปัญหา**\n${roomProblems.map(x => `• ${x}`).join('\n')}` : '**ห้องทั้งหมด** บอทส่งข้อความได้ทุกห้อง');
  lines.push(`**สร้างห้องเอง** ${me.permissions.has('ManageChannels') ? 'ได้ (ใช้ /สร้างห้องร้าน)' : 'ไม่ได้ บอทไม่มีสิทธิ์ จัดการช่อง'}`);
  lines.push(`**ห้องคิวงาน** ${s.orderChannelId ? `<#${s.orderChannelId}>` : s.reviewChannelId || s.logChannelId ? 'ใช้ห้องตรวจเงิน/แจ้งเตือน' : '**ยังไม่ตั้ง** ออเดอร์แอดออนจะคืนพอยต์อัตโนมัติ'}`);
  lines.push(`**ห้องเก็บไฟล์** ${s.storageChannelId ? `<#${s.storageChannelId}>` : '**ยังไม่ตั้ง**'}`);
  lines.push(`**ช่องทางโอน** ${(s.payMethods || []).length} ช่องทาง`);
  const mem = process.memoryUsage();
  lines.push(`-# RAM ที่ใช้ ${(mem.rss / 1048576).toFixed(0)}MB · ออนไลน์ ${(process.uptime() / 3600).toFixed(1)} ชม.`);
  return interaction.editReply({ embeds: [T.embed(d.test.ok ? T.COLORS.ok : T.COLORS.bad).setTitle('ตรวจระบบ').setDescription(lines.join('\n'))] });
}

module.exports = { salesReport, settings, settingsEmbed, sendBackup, startDailyBackup, backupCommand, confirmRestore, payMethods, checkSystem };
