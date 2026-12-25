// Every slash command of MoonVeil Bunny. Admin commands are hidden from members
// (Manage Server); the owner can also allow a staff role in Server Settings > Integrations.
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType } = require('discord.js');
const { CATEGORIES, MODES } = require('./theme.js');

const ADMIN = PermissionFlagsBits.ManageGuild;
const catChoices = Object.entries(CATEGORIES).map(([value, name]) => ({ name, value }));
const modeChoices = Object.entries(MODES).map(([value, name]) => ({ name, value }));

const productOption = (o, required = true) =>
  o.setName('สินค้า').setDescription('รหัสหรือชื่อสินค้า').setRequired(required).setAutocomplete(true);

const commands = [
  // ---------------- members ----------------
  new SlashCommandBuilder().setName('คู่มือ').setDescription('วิธีใช้บอท MoonVeil Bunny แยกเป็นหมวด'),

  new SlashCommandBuilder().setName('เช็คเงิน').setDescription('ดูพอยต์คงเหลือและรายการล่าสุดของตัวเอง'),

  new SlashCommandBuilder().setName('เติมเงิน').setDescription('เติมพอยต์ด้วยซองของขวัญ TrueMoney (เข้าทันที)')
    .addStringOption(o => o.setName('ลิงก์ซอง').setDescription('ลิงก์ซอง https://gift.truemoney.com/campaign/?v=...').setRequired(false)),

  new SlashCommandBuilder().setName('ร้านค้า').setDescription('เลือกดูสินค้าตามหมวดและซื้อด้วยพอยต์'),

  new SlashCommandBuilder().setName('คลังของฉัน').setDescription('ของที่เคยซื้อ กดรับไฟล์ซ้ำได้'),

  // ---------------- admins ----------------
  new SlashCommandBuilder().setName('โพสต์งาน').setDescription('[แอดมิน] โพสต์สินค้าพร้อมปุ่มซื้อ รูป/วิดีโอตัวอย่าง และสิทธิ์')
    .setDefaultMemberPermissions(ADMIN)
    .addStringOption(o => o.setName('ชื่อ').setDescription('ชื่อสินค้า').setRequired(true).setMaxLength(100))
    .addIntegerOption(o => o.setName('ราคา').setDescription('ราคาเป็นพอยต์ (1 บาท = 1 พอยต์)').setRequired(true).setMinValue(0).setMaxValue(1000000))
    .addStringOption(o => o.setName('หมวด').setDescription('หมวดสินค้า').setRequired(true).addChoices(...catChoices))
    .addStringOption(o => o.setName('แบบขาย').setDescription('ซื้อได้หลายคน หรือ สิทธิ์ขาดขายคนเดียว').setRequired(true).addChoices(...modeChoices))
    .addAttachmentOption(o => o.setName('ไฟล์').setDescription('ไฟล์ที่ลูกค้าจะได้รับ (ไม่เกิน 10MB)').setRequired(false))
    .addStringOption(o => o.setName('ลิงก์ไฟล์').setDescription('หรือใช้ลิงก์ดาวน์โหลด เช่น Google Drive / MediaFire').setRequired(false))
    .addAttachmentOption(o => o.setName('ตัวอย่าง1').setDescription('รูปหรือวิดีโอตัวอย่าง').setRequired(false))
    .addAttachmentOption(o => o.setName('ตัวอย่าง2').setDescription('รูปหรือวิดีโอตัวอย่าง').setRequired(false))
    .addAttachmentOption(o => o.setName('ตัวอย่าง3').setDescription('รูปหรือวิดีโอตัวอย่าง').setRequired(false))
    .addAttachmentOption(o => o.setName('ตัวอย่าง4').setDescription('รูปหรือวิดีโอตัวอย่าง').setRequired(false))
    .addStringOption(o => o.setName('รายละเอียด').setDescription('รายละเอียดสินค้า (ขึ้นบรรทัดใหม่ใช้ \\n)').setRequired(false).setMaxLength(1500))
    .addStringOption(o => o.setName('สิทธิ์').setDescription('สิทธิ์ที่ลูกค้าได้ (ไม่ใส่ = ใช้ข้อความมาตรฐานตามแบบขาย)').setRequired(false).setMaxLength(800))
    .addStringOption(o => o.setName('เวอร์ชัน').setDescription('เวอร์ชันมายคราฟที่รองรับ เช่น 1.21.120+').setRequired(false).setMaxLength(60))
    .addChannelOption(o => o.setName('ห้อง').setDescription('ห้องที่จะโพสต์ (ไม่ใส่ = ห้องนี้)').addChannelTypes(ChannelType.GuildText, ChannelType.GuildAnnouncement).setRequired(false)),

  new SlashCommandBuilder().setName('สินค้า').setDescription('[แอดมิน] จัดการสินค้าที่โพสต์แล้ว')
    .setDefaultMemberPermissions(ADMIN)
    .addSubcommand(s => s.setName('รายการ').setDescription('ดูสินค้าทั้งหมดและสถานะ'))
    .addSubcommand(s => s.setName('แก้ไข').setDescription('แก้ชื่อ ราคา ไฟล์ รายละเอียด หรือสิทธิ์ (โพสต์อัปเดตตาม)')
      .addStringOption(o => productOption(o))
      .addStringOption(o => o.setName('ชื่อ').setDescription('ชื่อใหม่').setRequired(false).setMaxLength(100))
      .addIntegerOption(o => o.setName('ราคา').setDescription('ราคาใหม่').setRequired(false).setMinValue(0).setMaxValue(1000000))
      .addAttachmentOption(o => o.setName('ไฟล์').setDescription('ไฟล์ใหม่ (คนที่ซื้อแล้วรับไฟล์ใหม่ได้ใน /คลังของฉัน)').setRequired(false))
      .addStringOption(o => o.setName('ลิงก์ไฟล์').setDescription('ลิงก์ใหม่ (พิมพ์ - เพื่อลบลิงก์)').setRequired(false))
      .addStringOption(o => o.setName('รายละเอียด').setDescription('รายละเอียดใหม่').setRequired(false).setMaxLength(1500))
      .addStringOption(o => o.setName('สิทธิ์').setDescription('สิทธิ์ใหม่').setRequired(false).setMaxLength(800))
      .addStringOption(o => o.setName('เวอร์ชัน').setDescription('เวอร์ชันที่รองรับ').setRequired(false).setMaxLength(60)))
    .addSubcommand(s => s.setName('ปิดขาย').setDescription('ปิดขายชั่วคราว ปุ่มซื้อกดไม่ได้').addStringOption(o => productOption(o)))
    .addSubcommand(s => s.setName('เปิดขาย').setDescription('เปิดขายอีกครั้ง').addStringOption(o => productOption(o)))
    .addSubcommand(s => s.setName('ลบ').setDescription('ลบสินค้าและโพสต์ (คนที่ซื้อแล้วยังรับไฟล์ไม่ได้อีก)').addStringOption(o => productOption(o)))
    .addSubcommand(s => s.setName('ผู้ซื้อ').setDescription('ดูว่าใครซื้อสินค้านี้ไปบ้าง').addStringOption(o => productOption(o))),

  new SlashCommandBuilder().setName('เงิน').setDescription('[แอดมิน] เช็ค ตรวจ เพิ่ม หักพอยต์สมาชิก')
    .setDefaultMemberPermissions(ADMIN)
    .addSubcommand(s => s.setName('เช็ค').setDescription('ดูพอยต์และประวัติของสมาชิก')
      .addUserOption(o => o.setName('สมาชิก').setDescription('สมาชิกที่จะเช็ค').setRequired(true)))
    .addSubcommand(s => s.setName('เพิ่ม').setDescription('เพิ่มพอยต์ให้สมาชิก (เช่น โอนธนาคารมา หรือแจกของรางวัล)')
      .addUserOption(o => o.setName('สมาชิก').setDescription('สมาชิก').setRequired(true))
      .addIntegerOption(o => o.setName('จำนวน').setDescription('จำนวนพอยต์').setRequired(true).setMinValue(1).setMaxValue(1000000))
      .addStringOption(o => o.setName('เหตุผล').setDescription('เหตุผล (ลูกค้าเห็นในประวัติ)').setRequired(false).setMaxLength(100))
      .addBooleanOption(o => o.setName('นับเป็นยอดเติม').setDescription('ใช่ = เป็นเงินจริงที่ลูกค้าจ่ายมา นับในยอดเติมและยอดขาย').setRequired(false)))
    .addSubcommand(s => s.setName('หัก').setDescription('หักพอยต์สมาชิก')
      .addUserOption(o => o.setName('สมาชิก').setDescription('สมาชิก').setRequired(true))
      .addIntegerOption(o => o.setName('จำนวน').setDescription('จำนวนพอยต์').setRequired(true).setMinValue(1).setMaxValue(1000000))
      .addStringOption(o => o.setName('เหตุผล').setDescription('เหตุผล').setRequired(false).setMaxLength(100)))
    .addSubcommand(s => s.setName('ตรวจสอบ').setDescription('รายการเงินเข้าออกล่าสุดทั้งร้าน')
      .addStringOption(o => o.setName('ประเภท').setDescription('กรองเฉพาะประเภท').setRequired(false).addChoices(
        { name: 'เติมเงิน', value: 'topup' }, { name: 'ซื้อสินค้า', value: 'purchase' },
        { name: 'จ่ายงานสั่งทำ', value: 'ticket' }, { name: 'แอดมินเพิ่ม', value: 'admin_add' }, { name: 'แอดมินหัก', value: 'admin_remove' }))
      .addIntegerOption(o => o.setName('จำนวนรายการ').setDescription('กี่รายการ (สูงสุด 25)').setRequired(false).setMinValue(1).setMaxValue(25)))
    .addSubcommand(s => s.setName('อันดับ').setDescription('สมาชิกที่มีพอยต์มากที่สุด')),

  new SlashCommandBuilder().setName('ยอดขาย').setDescription('[แอดมิน] สรุปยอดเติม ยอดขาย และสินค้าขายดี')
    .setDefaultMemberPermissions(ADMIN)
    .addStringOption(o => o.setName('ช่วง').setDescription('ช่วงเวลา').setRequired(false).addChoices(
      { name: 'วันนี้', value: 'today' }, { name: '7 วันล่าสุด', value: 'week' },
      { name: 'เดือนนี้', value: 'month' }, { name: 'ทั้งหมด', value: 'all' })),

  new SlashCommandBuilder().setName('โพสต์แผง').setDescription('[แอดมิน] โพสต์แผงปุ่มถาวรลงห้องนี้')
    .setDefaultMemberPermissions(ADMIN)
    .addStringOption(o => o.setName('แผง').setDescription('แผงที่จะโพสต์').setRequired(true).addChoices(
      { name: 'ร้านค้า (ดูสินค้า เติมเงิน เช็คเงิน คลัง)', value: 'shop' },
      { name: 'เติมเงิน', value: 'topup' },
      { name: 'สั่งทำงาน (ตั๋ว)', value: 'ticket' })),

  new SlashCommandBuilder().setName('ตั้งค่า').setDescription('[แอดมิน] ตั้งห้องและยศที่บอทใช้ (ไม่ใส่อะไร = ดูค่าปัจจุบัน)')
    .setDefaultMemberPermissions(ADMIN)
    .addRoleOption(o => o.setName('ยศแอดมิน').setDescription('ยศทีมงาน ใช้ปุ่มแอดมินในตั๋วได้ และถูกแท็กเมื่อมีตั๋วใหม่').setRequired(false))
    .addChannelOption(o => o.setName('ห้องแจ้งเตือน').setDescription('ห้องลับ แจ้งทุกการเติม การซื้อ การเพิ่ม/หักเงิน').addChannelTypes(ChannelType.GuildText).setRequired(false))
    .addChannelOption(o => o.setName('ห้องเก็บไฟล์').setDescription('ห้องลับ บอทเก็บไฟล์สินค้าไว้ที่นี่ (ห้ามลบข้อความในห้องนี้)').addChannelTypes(ChannelType.GuildText).setRequired(false))
    .addChannelOption(o => o.setName('ห้องสำรองข้อมูล').setDescription('ห้องลับ บอทส่งไฟล์สำรองยอดเงินทุกวัน').addChannelTypes(ChannelType.GuildText).setRequired(false)),

  new SlashCommandBuilder().setName('สำรองข้อมูล').setDescription('[แอดมิน] สำรองหรือกู้คืนข้อมูลยอดเงินและสินค้า')
    .setDefaultMemberPermissions(ADMIN)
    .addSubcommand(s => s.setName('ส่งตอนนี้').setDescription('ส่งไฟล์สำรองลงห้องสำรองข้อมูลทันที'))
    .addSubcommand(s => s.setName('กู้คืน').setDescription('กู้ข้อมูลจากไฟล์สำรอง (ทับข้อมูลปัจจุบันทั้งหมด)')
      .addAttachmentOption(o => o.setName('ไฟล์').setDescription('ไฟล์ moonveil-backup-....json').setRequired(true)))
];

module.exports = { commands, commandJSON: () => commands.map(c => c.toJSON()) };
