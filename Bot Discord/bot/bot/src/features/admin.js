// Admin tools: /ยอดขาย, /ตั้งค่า, /สำรองข้อมูล (+ daily automatic backup)
const { AttachmentBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle } = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');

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
  return T.embed(T.COLORS.berry).setTitle('การตั้งค่า')
    .addFields(
      { name: 'ยศแอดมิน', value: s.adminRoleId ? `<@&${s.adminRoleId}>` : '**ยังไม่ตั้ง** (ใช้ได้แค่คนที่มีสิทธิ์จัดการเซิร์ฟ)', inline: false },
      { name: 'ห้องแจ้งเตือน', value: ch(s.logChannelId), inline: true },
      { name: 'ห้องเก็บไฟล์', value: ch(s.storageChannelId), inline: true },
      { name: 'ห้องสำรองข้อมูล', value: ch(s.backupChannelId), inline: true },
      { name: 'เบอร์รับซอง TrueMoney', value: phone.length === 10 ? `ตั้งแล้ว (ลงท้าย ${phone.slice(-4)})` : '**ยังไม่ตั้ง** ใส่ TRUEMONEY_PHONE ในไฟล์ .env', inline: false }
    )
    .setDescription('-# ห้องแจ้งเตือน ห้องเก็บไฟล์ และห้องสำรองข้อมูล ควรเป็นห้องที่ลูกค้ามองไม่เห็น');
}

async function settings(interaction) {
  const o = interaction.options;
  const patch = {};
  const role = o.getRole('ยศแอดมิน');
  if (role) patch.adminRoleId = role.id;
  for (const [opt, key] of [['ห้องแจ้งเตือน', 'logChannelId'], ['ห้องเก็บไฟล์', 'storageChannelId'], ['ห้องสำรองข้อมูล', 'backupChannelId']]) {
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
    return interaction.editReply('อ่านไฟล์ไม่ได้ หรือไม่ใช่ไฟล์สำรองของ MoonVeil Bunny ค่ะ');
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
  if (!T.isAdmin(interaction.member)) return interaction.reply({ content: 'สำหรับแอดมินค่ะ', flags: T.EPHEMERAL });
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

module.exports = { salesReport, settings, settingsEmbed, sendBackup, startDailyBackup, backupCommand, confirmRestore };
