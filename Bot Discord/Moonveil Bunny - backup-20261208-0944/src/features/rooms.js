// /สร้างห้องร้าน: the bot creates its private staff rooms itself and remembers them,
// so nobody has to copy channel IDs. Only rooms that are not set yet are created (unless asked to redo all).
const { ChannelType, PermissionFlagsBits } = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');
const S = require('../syslog.js');

// settings key -> room name and what it is for
const ROOMS = [
  { key: 'logChannelId', name: 'แจ้งเตือนร้าน', topic: 'เติมเงิน ซื้อขาย เพิ่ม/หักพอยต์ ทุกรายการ' },
  { key: 'systemLogChannelId', name: 'log-ระบบ', topic: 'บอทออนไลน์ ข้อผิดพลาด คำสั่งทีมงาน คนกดรัว คนใช้คำสั่งไม่มีสิทธิ์' },
  { key: 'reviewChannelId', name: 'ตรวจเงิน', topic: 'สลิปและซองที่รอทีมงานกดยืนยัน' },
  { key: 'orderChannelId', name: 'คิวงาน', topic: 'ออเดอร์แอดออนที่รอทีมงานรับงาน' },
  { key: 'storageChannelId', name: 'เก็บไฟล์สินค้า', topic: 'ห้ามลบข้อความในห้องนี้ ไฟล์สินค้าและ QR อยู่ที่นี่' },
  { key: 'backupChannelId', name: 'สำรองข้อมูล', topic: 'ไฟล์สำรองยอดเงินและสินค้าทุกวัน' }
];

const BOT_ALLOW = [
  PermissionFlagsBits.ViewChannel, PermissionFlagsBits.SendMessages, PermissionFlagsBits.EmbedLinks,
  PermissionFlagsBits.AttachFiles, PermissionFlagsBits.ReadMessageHistory
];
const STAFF_ALLOW = [PermissionFlagsBits.ViewChannel, PermissionFlagsBits.SendMessages, PermissionFlagsBits.ReadMessageHistory];

async function existing(guild, id) {
  if (!id) return null;
  return guild.channels.fetch(id).catch(() => null);
}

async function createRooms(i) {
  const redo = i.options.getBoolean('สร้างใหม่ทั้งหมด') === true;
  const me = i.guild.members.me;
  if (!me.permissions.has(PermissionFlagsBits.ManageChannels)) {
    return i.reply({
      content: 'บอทยังไม่มีสิทธิ์ **จัดการช่อง (Manage Channels)** เลยสร้างห้องเองไม่ได้ค่ะ\n' +
        '**ทางแก้** (เลือกอย่างใดอย่างหนึ่ง)\n' +
        '• ตั้งค่าเซิร์ฟ > บทบาท > ยศของบอท > เปิด **จัดการช่อง** แล้วพิมพ์คำสั่งนี้อีกครั้ง\n' +
        '• หรือสร้างห้องเอง แล้วเลือกห้องใน `/ตั้งค่า` (กดเลือกห้องจากรายการ ไม่ต้องใส่ ID)',
      flags: T.EPHEMERAL
    });
  }
  await i.deferReply({ flags: T.EPHEMERAL });

  const s = db.getSettings();
  const staffRoles = Object.keys(s.staffRoles || {}).filter(id => i.guild.roles.cache.has(id));
  const overwrites = [
    { id: i.guild.roles.everyone.id, deny: [PermissionFlagsBits.ViewChannel] },
    { id: me.id, allow: BOT_ALLOW },
    ...staffRoles.map(id => ({ id, allow: STAFF_ALLOW }))
  ];

  const todo = [];
  for (const r of ROOMS) {
    const ch = await existing(i.guild, s[r.key]);
    if (!ch || redo) todo.push(r);
  }
  if (!todo.length) {
    return i.editReply('ห้องของร้านตั้งครบแล้วค่ะ ดูได้ที่ `/ตั้งค่า`\n-# อยากสร้างชุดใหม่ทั้งหมด ใช้ `/สร้างห้องร้าน สร้างใหม่ทั้งหมด:True`');
  }

  let category;
  try {
    category = await i.guild.channels.create({
      name: `${T.brand()} · ทีมงาน`.slice(0, 100),
      type: ChannelType.GuildCategory,
      permissionOverwrites: overwrites,
      reason: `/สร้างห้องร้าน โดย ${i.user.tag}`
    });
  } catch (err) {
    S.error('สร้างหมวดห้องไม่สำเร็จ', `${err.message}`);
    return i.editReply(`สร้างหมวดห้องไม่สำเร็จ: ${err.message}\n-# เช็คว่ายศของบอทมีสิทธิ์ จัดการช่อง`);
  }

  const made = [];
  const failed = [];
  const patch = {};
  for (const r of todo) {
    try {
      const ch = await i.guild.channels.create({
        name: r.name, type: ChannelType.GuildText, parent: category.id, topic: r.topic,
        permissionOverwrites: overwrites, reason: `/สร้างห้องร้าน โดย ${i.user.tag}`
      });
      patch[r.key] = ch.id;
      made.push(`<#${ch.id}> ${r.topic}`);
    } catch (err) {
      failed.push(`${r.name}: ${err.message}`);
    }
  }
  if (Object.keys(patch).length) db.updateSettings(patch);
  S.ok('สร้างห้องร้าน', `<@${i.user.id}> สร้าง ${made.length} ห้องในหมวด **${category.name}**${failed.length ? `\nไม่สำเร็จ: ${failed.join(', ')}` : ''}`);
  return i.editReply(
    `สร้างห้องแล้ว ${made.length} ห้อง และตั้งค่าให้อัตโนมัติค่ะ\n${made.join('\n')}` +
    (failed.length ? `\n\n**สร้างไม่สำเร็จ**\n${failed.join('\n')}` : '') +
    '\n\n-# ห้องเหล่านี้เห็นแค่บอท เจ้าของเซิร์ฟ และยศที่ให้สิทธิ์ใน /สิทธิ์ · เพิ่มยศทีมงานทีหลัง ให้ไปเปิดสิทธิ์ในหมวดห้องเอง'
  );
}

module.exports = { createRooms, ROOMS };
