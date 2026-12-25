// Every slash command. Staff commands are visible to everyone in Discord's command list, because hiding
// them with Discord permissions also hid them from the special roles the owner trusts. The lock is inside
// the bot (src/perms.js): only the owner and roles given rights with /สิทธิ์ can run them.
// Names stay Thai; members whose Discord is not in Thai see the English names from locales/commands.en.json.
const { SlashCommandBuilder, ChannelType } = require('discord.js');
const I = require('./i18n.js');
const EN = require('../locales/commands.en.json');
const { MODES } = require('./theme.js');
const { PERMS } = require('./perms.js');
const { INFO } = require('./templates.js');
const { KINDS } = require('./addon.js');

const EN_LOCALES = ['en-US', 'en-GB'];
const enOnly = v => Object.fromEntries(EN_LOCALES.map(l => [l, v]));
// a choice whose Thai and English labels come from locales/*.json
const choice = (value, key) => ({ name: I.t(key).slice(0, 100), name_localizations: enOnly(I.t(key, null, 'en').slice(0, 100)), value });
const textChannels = [ChannelType.GuildText, ChannelType.GuildAnnouncement];
// a product can also go into a forum: one post per category (src/features/forum.js)
const productChannels = [...textChannels, ChannelType.GuildForum];
const langChoices = [{ name: 'ไทย', value: 'th' }, { name: 'English', value: 'en' }];
const tplLangOption = o => o.setName('ภาษา').setDescription('ข้อความภาษาไหน (ไม่ใส่ = ตามภาษา Discord ของคุณ)').setRequired(false).addChoices(...langChoices);
const langOption = o => o.setName('ภาษา').setDescription('ภาษาของโพสต์นี้ (ไม่ใส่ = ภาษาหลักของร้าน)').setRequired(false).addChoices(...langChoices);

const productOption = (o, required = true) =>
  o.setName('สินค้า').setDescription('รหัสหรือชื่อสินค้า').setRequired(required).setAutocomplete(true);
const fileOpts = (s) => s
  .addAttachmentOption(o => o.setName('ไฟล์1').setDescription('รูป / GIF / วิดีโอ / ไฟล์').setRequired(false))
  .addAttachmentOption(o => o.setName('ไฟล์2').setDescription('รูป / GIF / วิดีโอ / ไฟล์').setRequired(false))
  .addAttachmentOption(o => o.setName('ไฟล์3').setDescription('รูป / GIF / วิดีโอ / ไฟล์').setRequired(false))
  .addAttachmentOption(o => o.setName('ไฟล์4').setDescription('รูป / GIF / วิดีโอ / ไฟล์').setRequired(false));

// 2.7.1: built when sent, inside the server's context, so choice labels use that server's own wording
function build() {
  const modeChoices = Object.keys(MODES).map(v => choice(v, `mode.${v}`));
  const permChoices = [choice('all', 'perm.all'), ...Object.keys(PERMS).map(v => choice(v, `perm.${v}`))];
  const tplChoices = Object.keys(INFO).map(v => choice(v, `tpl.${v}`));
  const panelChoices = Object.entries(INFO).filter(([, v]) => v.panel).map(([v]) => choice(v, `tpl.${v}`));
  const addonChoices = Object.keys(KINDS).map(v => choice(v, `addon.kind.${v}`));
  return [
  // ---------------- members ----------------
  new SlashCommandBuilder().setName('คู่มือ').setDescription('วิธีใช้บอทร้าน แยกเป็นหมวด'),

  new SlashCommandBuilder().setName('เช็คเงิน').setDescription('ดูพอยต์คงเหลือและรายการล่าสุดของตัวเอง'),

  new SlashCommandBuilder().setName('เติมเงิน').setDescription('เติมพอยต์ด้วยซอง TrueMoney หรือดูช่องทางโอนธนาคาร')
    .addStringOption(o => o.setName('ลิงก์ซอง').setDescription('ลิงก์ซอง https://gift.truemoney.com/campaign/?v=...').setRequired(false).setMaxLength(200)),

  new SlashCommandBuilder().setName('แจ้งสลิป').setDescription('โอนธนาคาร / พร้อมเพย์แล้ว แนบสลิปให้แอดมินยืนยัน')
    .addIntegerOption(o => o.setName('จำนวน').setDescription('จำนวนเงินที่โอน (บาท)').setRequired(true).setMinValue(1).setMaxValue(100000))
    .addAttachmentOption(o => o.setName('สลิป').setDescription('รูปสลิปการโอน').setRequired(true))
    .addStringOption(o => o.setName('ช่องทาง').setDescription('โอนเข้าช่องทางไหน').setRequired(false).setAutocomplete(true)),

  new SlashCommandBuilder().setName('ร้านค้า').setDescription('เลือกดูสินค้าตามหมวดและซื้อด้วยพอยต์'),

  new SlashCommandBuilder().setName('คลังของฉัน').setDescription('ของที่เคยซื้อ กดรับไฟล์ซ้ำได้'),

  new SlashCommandBuilder().setName('คิดราคา').setDescription('คิดราคาแอดออนตามออปชัน แล้วสั่งทำด้วยพอยต์')
    .addStringOption(o => o.setName('ประเภท').setDescription('ประเภทงาน').setRequired(true).addChoices(...addonChoices)),

  new SlashCommandBuilder().setName('ออเดอร์ของฉัน').setDescription('สถานะออเดอร์แอดออนที่สั่งไว้'),

  // ---------------- staff ----------------
  new SlashCommandBuilder().setName('โพสต์งาน').setDescription('[ทีมงาน] โพสต์สินค้าพร้อมปุ่มซื้อ รูป/วิดีโอตัวอย่าง และสิทธิ์')
    .addStringOption(o => o.setName('ชื่อ').setDescription('ชื่อสินค้า').setRequired(true).setMaxLength(100))
    .addIntegerOption(o => o.setName('ราคา').setDescription('ราคาเป็นพอยต์ (1 บาท = 1 พอยต์)').setRequired(true).setMinValue(0).setMaxValue(1000000))
    .addStringOption(o => o.setName('หมวด').setDescription('หมวดสินค้า (เพิ่ม/แก้หมวดได้ที่ /แผงควบคุม)').setRequired(true).setAutocomplete(true))
    .addStringOption(o => o.setName('แบบขาย').setDescription('ซื้อได้หลายคน หรือ สิทธิ์ขาดขายคนเดียว').setRequired(true).addChoices(...modeChoices))
    .addAttachmentOption(o => o.setName('ไฟล์').setDescription('ไฟล์ที่ลูกค้าจะได้รับ (ไม่เกิน 10MB)').setRequired(false))
    .addStringOption(o => o.setName('ลิงก์ไฟล์').setDescription('หรือใช้ลิงก์ดาวน์โหลด เช่น Google Drive / MediaFire').setRequired(false))
    .addAttachmentOption(o => o.setName('ตัวอย่าง1').setDescription('รูป / GIF / วิดีโอตัวอย่าง').setRequired(false))
    .addAttachmentOption(o => o.setName('ตัวอย่าง2').setDescription('รูป / GIF / วิดีโอตัวอย่าง').setRequired(false))
    .addAttachmentOption(o => o.setName('ตัวอย่าง3').setDescription('รูป / GIF / วิดีโอตัวอย่าง').setRequired(false))
    .addAttachmentOption(o => o.setName('ตัวอย่าง4').setDescription('รูป / GIF / วิดีโอตัวอย่าง').setRequired(false))
    .addStringOption(o => o.setName('รายละเอียด').setDescription('รายละเอียดสินค้า (ขึ้นบรรทัดใหม่ใช้ \\n)').setRequired(false).setMaxLength(1500))
    .addStringOption(o => o.setName('สิทธิ์').setDescription('สิทธิ์ผู้ซื้อเฉพาะชิ้นนี้ (ไม่ใส่ = ใช้สิทธิ์มาตรฐานของร้าน)').setRequired(false).setMaxLength(800))
    .addStringOption(o => o.setName('เวอร์ชัน').setDescription('เวอร์ชันมายคราฟที่รองรับ เช่น 1.21.120+').setRequired(false).setMaxLength(60))
    .addChannelOption(o => o.setName('ห้อง').setDescription('ห้องหรือห้องฟอรัม (ไม่ใส่ = ห้องฟอรัมสินค้าที่ตั้งไว้ ถ้าไม่ได้ตั้ง = ห้องนี้)').addChannelTypes(...productChannels).setRequired(false))
    .addStringOption(langOption),

  new SlashCommandBuilder().setName('สินค้า').setDescription('[ทีมงาน] จัดการสินค้าที่โพสต์แล้ว')
    .addSubcommand(s => s.setName('รายการ').setDescription('ดูสินค้าทั้งหมดและสถานะ'))
    .addSubcommand(s => s.setName('แก้ไข').setDescription('แก้ชื่อ ราคา ไฟล์ รายละเอียด หรือสิทธิ์ (โพสต์อัปเดตตาม)')
      .addStringOption(o => productOption(o))
      .addStringOption(o => o.setName('ชื่อ').setDescription('ชื่อใหม่').setRequired(false).setMaxLength(100))
      .addIntegerOption(o => o.setName('ราคา').setDescription('ราคาใหม่').setRequired(false).setMinValue(0).setMaxValue(1000000))
      .addAttachmentOption(o => o.setName('ไฟล์').setDescription('ไฟล์ใหม่ (คนที่ซื้อแล้วรับไฟล์ใหม่ได้ใน /คลังของฉัน)').setRequired(false))
      .addStringOption(o => o.setName('ลิงก์ไฟล์').setDescription('ลิงก์ใหม่ (พิมพ์ - เพื่อลบลิงก์)').setRequired(false))
      .addStringOption(o => o.setName('รายละเอียด').setDescription('รายละเอียดใหม่ (พิมพ์ - เพื่อลบ)').setRequired(false).setMaxLength(1500))
      .addStringOption(o => o.setName('สิทธิ์').setDescription('สิทธิ์ใหม่ (พิมพ์ - เพื่อกลับไปใช้สิทธิ์มาตรฐาน)').setRequired(false).setMaxLength(800))
      .addStringOption(o => o.setName('เวอร์ชัน').setDescription('เวอร์ชันที่รองรับ (พิมพ์ - เพื่อลบ)').setRequired(false).setMaxLength(60)))
    .addSubcommand(s => s.setName('ปิดขาย').setDescription('ปิดขายชั่วคราว ปุ่มซื้อกดไม่ได้').addStringOption(o => productOption(o)))
    .addSubcommand(s => s.setName('เปิดขาย').setDescription('เปิดขายอีกครั้ง').addStringOption(o => productOption(o)))
    .addSubcommand(s => s.setName('ลบ').setDescription('ลบสินค้าและโพสต์ (คนที่ซื้อแล้วจะรับไฟล์ไม่ได้อีก)').addStringOption(o => productOption(o)))
    .addSubcommand(s => s.setName('ผู้ซื้อ').setDescription('ดูว่าใครซื้อสินค้านี้ไปบ้าง').addStringOption(o => productOption(o))),

  new SlashCommandBuilder().setName('เงิน').setDescription('[ทีมงาน] เช็ค ตรวจ เพิ่ม หักพอยต์สมาชิก')
    .addSubcommand(s => s.setName('เช็ค').setDescription('ดูพอยต์และประวัติของสมาชิก')
      .addUserOption(o => o.setName('สมาชิก').setDescription('สมาชิกที่จะเช็ค').setRequired(true)))
    .addSubcommand(s => s.setName('เพิ่ม').setDescription('เพิ่มพอยต์ให้สมาชิก (เช่น แจกของรางวัล)')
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
        { name: 'จ่ายงานสั่งทำ', value: 'ticket' }, { name: 'สั่งทำแอดออน', value: 'addon_order' }, { name: 'คืนพอยต์', value: 'refund' },
        { name: 'แอดมินเพิ่ม', value: 'admin_add' }, { name: 'แอดมินหัก', value: 'admin_remove' }))
      .addIntegerOption(o => o.setName('จำนวนรายการ').setDescription('กี่รายการ (สูงสุด 25)').setRequired(false).setMinValue(1).setMaxValue(25)))
    .addSubcommand(s => s.setName('คำขอ').setDescription('คำขอเติมเงิน (สลิป/ซอง) ที่ยังรอยืนยัน'))
    .addSubcommand(s => s.setName('อันดับ').setDescription('สมาชิกที่มีพอยต์มากที่สุด')),

  new SlashCommandBuilder().setName('คิวงาน').setDescription('[ทีมงาน] ออเดอร์แอดออนที่ยังไม่เสร็จ'),

  new SlashCommandBuilder().setName('ยอดขาย').setDescription('[ทีมงาน] สรุปยอดเติม ยอดขาย และสินค้าขายดี')
    .addStringOption(o => o.setName('ช่วง').setDescription('ช่วงเวลา').setRequired(false).addChoices(
      { name: 'วันนี้', value: 'today' }, { name: '7 วันล่าสุด', value: 'week' },
      { name: 'เดือนนี้', value: 'month' }, { name: 'ทั้งหมด', value: 'all' })),

  new SlashCommandBuilder().setName('โพสต์แผง').setDescription('[ทีมงาน] โพสต์แผงปุ่มถาวร (ร้านค้า เติมเงิน สั่งทำงาน)')
    .addStringOption(o => o.setName('แผง').setDescription('แผงที่จะโพสต์').setRequired(true).addChoices(...panelChoices))
    .addChannelOption(o => o.setName('ห้อง').setDescription('ห้องที่จะโพสต์ (ไม่ใส่ = ห้องนี้)').addChannelTypes(...textChannels).setRequired(false))
    .addStringOption(langOption),

  new SlashCommandBuilder().setName('ประกาศ').setDescription('[ทีมงาน] โพสต์หรือแก้ประกาศ / แผง พร้อมรูป GIF วิดีโอ')
    .addSubcommand(s => fileOpts(s.setName('โพสต์').setDescription('เขียนประกาศใหม่ (พิมพ์ข้อความในหน้าต่างที่เด้งขึ้น)')
      .addChannelOption(o => o.setName('ห้อง').setDescription('ห้องที่จะโพสต์ (ไม่ใส่ = ห้องนี้)').addChannelTypes(...textChannels).setRequired(false))
      .addStringOption(o => o.setName('ปุ่ม').setDescription('ใส่ปุ่มใต้ประกาศ').setRequired(false).addChoices(
        { name: 'ไม่ใส่ปุ่ม', value: 'none' }, { name: 'ปุ่มร้านค้า', value: 'shop' },
        { name: 'ปุ่มเติมเงิน', value: 'topup' }, { name: 'ปุ่มสั่งทำงาน', value: 'ticket' }))
      .addBooleanOption(o => o.setName('ใส่สิทธิ์ผู้ซื้อ').setDescription('ต่อท้ายด้วยสิทธิ์ของผู้ซื้อ (ค่าเริ่มต้น: ใส่)').setRequired(false))
      .addStringOption(o => o.setName('แท็ก').setDescription('แท็กทุกคน (ต้องมีสิทธิ์แท็ก)').setRequired(false).addChoices(
        { name: 'ไม่แท็ก', value: 'none' }, { name: '@everyone', value: 'everyone' }, { name: '@here', value: 'here' }))
      .addStringOption(langOption)))
    .addSubcommand(s => fileOpts(s.setName('แก้ไข').setDescription('แก้ข้อความ/รูปของประกาศหรือแผงที่บอทโพสต์ไว้')
      .addStringOption(o => o.setName('ลิงก์').setDescription('ลิงก์ข้อความ (คลิกขวาที่ข้อความ > คัดลอกลิงก์ข้อความ)').setRequired(true)))),

  new SlashCommandBuilder().setName('ข้อความ').setDescription('[ทีมงาน] แก้ข้อความแผง ใบเสร็จ โพสต์สินค้า สิทธิ์ผู้ซื้อ')
    .addSubcommand(s => s.setName('แก้').setDescription('แก้ข้อความ (หน้าต่างเด้งขึ้นพร้อมข้อความเดิม)')
      .addStringOption(o => o.setName('ชนิด').setDescription('ข้อความไหน').setRequired(true).addChoices(...tplChoices))
      .addAttachmentOption(o => o.setName('รูป').setDescription('รูป/GIF ด้านบนแผง (เฉพาะแผง)').setRequired(false))
      .addStringOption(tplLangOption))
    .addSubcommand(s => s.setName('รีเซ็ต').setDescription('กลับไปใช้ข้อความเริ่มต้น')
      .addStringOption(o => o.setName('ชนิด').setDescription('ข้อความไหน').setRequired(true).addChoices(...tplChoices))
      .addStringOption(tplLangOption))
    .addSubcommand(s => s.setName('ลบรูป').setDescription('แผงกลับไปใช้แบนเนอร์โลโก้')
      .addStringOption(o => o.setName('ชนิด').setDescription('แผงไหน').setRequired(true).addChoices(...panelChoices)))
    .addSubcommand(s => s.setName('ตัวแปร').setDescription('ดูตัวแปร {ชื่อ} และวิธีใช้อีโมจิ'))
    .addSubcommand(s => s.setName('อัปเดตโพสต์').setDescription('ให้โพสต์สินค้าเก่าทั้งหมดใช้ข้อความใหม่'))
    .addSubcommand(s => s.setName('อีโมจิ').setDescription('กำหนดเองว่า :ชื่อ: ใช้อีโมจิตัวไหน')
      .addStringOption(o => o.setName('ชื่อ').setDescription('เช่น fire~1 หรือ note2').setRequired(true).setMaxLength(40))
      .addStringOption(o => o.setName('อีโมจิ').setDescription('วางอีโมจิ (หรือ - เพื่อลบ)').setRequired(true).setMaxLength(80))),

  new SlashCommandBuilder().setName('ตั้งค่า').setDescription('[ทีมงาน] ตั้งห้องที่บอทใช้และโหมดเติมเงิน (ไม่ใส่อะไร = ดูค่าปัจจุบัน)')
    .addChannelOption(o => o.setName('ห้องแจ้งเตือน').setDescription('ห้องลับ แจ้งทุกการเติม การซื้อ การเพิ่ม/หักเงิน').addChannelTypes(ChannelType.GuildText).setRequired(false))
    .addChannelOption(o => o.setName('ห้องlogระบบ').setDescription('ห้องลับ บอทออนไลน์ ข้อผิดพลาด คำสั่งทีมงาน คนใช้คำสั่งไม่มีสิทธิ์').addChannelTypes(ChannelType.GuildText).setRequired(false))
    .addChannelOption(o => o.setName('ห้องเก็บไฟล์').setDescription('ห้องลับ บอทเก็บไฟล์สินค้าและรูป QR (ห้ามลบข้อความในห้องนี้)').addChannelTypes(ChannelType.GuildText).setRequired(false))
    .addChannelOption(o => o.setName('ห้องสำรองข้อมูล').setDescription('ห้องลับ บอทส่งไฟล์สำรองยอดเงินทุกวัน').addChannelTypes(ChannelType.GuildText).setRequired(false))
    .addChannelOption(o => o.setName('ห้องตรวจเงิน').setDescription('ห้องลับ สลิป/ซองรอทีมงานกดยืนยัน').addChannelTypes(ChannelType.GuildText).setRequired(false))
    .addChannelOption(o => o.setName('ห้องคิวงาน').setDescription('ห้องลับ ออเดอร์แอดออนรอทีมงานรับงาน').addChannelTypes(ChannelType.GuildText).setRequired(false))
    .addChannelOption(o => o.setName('ห้องหน้าร้าน').setDescription('ห้องที่บอทวางแผงร้านไว้ตลอด แก้ข้อความแล้วแผงเปลี่ยนตาม ถูกลบก็โพสต์ใหม่ให้').addChannelTypes(ChannelType.GuildText).setRequired(false))
    .addBooleanOption(o => o.setName('ยกเลิกหน้าร้าน').setDescription('ใช่ = เลิกดูแลห้องหน้าร้าน (แผงเดิมยังอยู่ในห้อง)').setRequired(false))
    .addStringOption(o => o.setName('โหมดเติมซอง').setDescription('ซอง TrueMoney เข้าเอง หรือให้แอดมินยืนยันทุกซอง').setRequired(false).addChoices(
      { name: 'อัตโนมัติ (เชื่อมต่อไม่ได้จะส่งให้แอดมิน)', value: 'auto' }, { name: 'แอดมินยืนยันทุกซอง', value: 'manual' })),

  new SlashCommandBuilder().setName('สร้างห้องร้าน').setDescription('[ทีมงาน] สร้างห้องที่ร้านยังขาด (ห้องทีมงาน + ห้องฟอรัมสินค้า) ห้องที่มีแล้วใช้ต่อ ไม่สร้างซ้ำ')
    .addBooleanOption(o => o.setName('ตั้งห้องเดิมใหม่').setDescription('ตั้งชื่อ หัวข้อ หมวด และสิทธิ์ของห้องที่บอทสร้างไว้ใหม่ (ไม่สร้างห้องซ้ำ)').setRequired(false)),

  new SlashCommandBuilder().setName('ช่องทางโอน').setDescription('[ทีมงาน] QR ธนาคาร / พร้อมเพย์ ที่ลูกค้าเห็นตอนเติมเงิน')
    .addSubcommand(s => s.setName('เพิ่ม').setDescription('เพิ่มหรือแทนที่ช่องทาง (ชื่อซ้ำ = แทนที่)')
      .addStringOption(o => o.setName('ชื่อ').setDescription('เช่น พร้อมเพย์ / กสิกร / TrueMoney Wallet').setRequired(true).setMaxLength(60))
      .addAttachmentOption(o => o.setName('รูปqr').setDescription('รูป QR สำหรับสแกนโอน').setRequired(true))
      .addStringOption(o => o.setName('รายละเอียด').setDescription('ข้อความใต้ชื่อ เช่น ชื่อบัญชี (ขึ้นบรรทัดใหม่ใช้ \\n)').setRequired(false).setMaxLength(500)))
    .addSubcommand(s => s.setName('ลบ').setDescription('ลบช่องทาง')
      .addStringOption(o => o.setName('ชื่อ').setDescription('ชื่อช่องทาง').setRequired(true).setAutocomplete(true)))
    .addSubcommand(s => s.setName('รายการ').setDescription('ดูช่องทางทั้งหมด')),

  new SlashCommandBuilder().setName('ภาษา').setDescription('[ทีมงาน] ภาษาของบอท: ตามภาษา Discord ของสมาชิก หรือใช้ภาษาเดียวทั้งร้าน')
    .addStringOption(o => o.setName('ภาษา').setDescription('ภาษาหลักของร้าน ใช้กับโพสต์ แผง และห้องทีมงาน').setRequired(false).addChoices(...langChoices))
    .addBooleanOption(o => o.setName('ตามภาษาผู้ใช้').setDescription('ใช่ = ตอบสมาชิกตามภาษา Discord ของแต่ละคน (ค่าเริ่มต้น)').setRequired(false)),

  new SlashCommandBuilder().setName('ตรวจระบบ').setDescription('[ทีมงาน] เช็คว่าบอทต่อ TrueMoney ได้ไหม และห้องที่ตั้งไว้'),

  new SlashCommandBuilder().setName('สิทธิ์').setDescription('[เจ้าของร้าน] กำหนดว่ายศพิเศษไหนใช้บอทได้ และเข้าถึงอะไรได้บ้าง')
    .addSubcommand(s => s.setName('ดู').setDescription('ดูยศพิเศษและสิทธิ์ทั้งหมด'))
    .addSubcommand(s => s.setName('ให้').setDescription('ให้สิทธิ์กับยศ (เช่น CEO รองCEO)')
      .addRoleOption(o => o.setName('ยศ').setDescription('ยศพิเศษ').setRequired(true))
      .addStringOption(o => o.setName('สิทธิ์').setDescription('ให้ทำอะไรได้').setRequired(true).addChoices(...permChoices)))
    .addSubcommand(s => s.setName('ถอน').setDescription('ถอนสิทธิ์จากยศ (เลือก ทุกสิทธิ์ = ถอดยศออกจากทีมงาน)')
      .addRoleOption(o => o.setName('ยศ').setDescription('ยศพิเศษ').setRequired(true))
      .addStringOption(o => o.setName('สิทธิ์').setDescription('สิทธิ์ที่จะถอน').setRequired(true).addChoices(...permChoices)))
    .addSubcommand(s => s.setName('วงเงิน').setDescription('ทีมงานเพิ่ม/หัก/ยืนยันเติมเงินได้ครั้งละไม่เกินเท่าไหร่')
      .addIntegerOption(o => o.setName('จำนวน').setDescription('พอยต์ต่อครั้ง').setRequired(true).setMinValue(0).setMaxValue(1000000))),

  new SlashCommandBuilder().setName('โปรไฟล์บอท').setDescription('[ทีมงาน] เปลี่ยนชื่อร้าน ชื่อบอท รูปบอท (ไม่ใส่อะไร = ดูค่าปัจจุบัน)')
    .addStringOption(o => o.setName('ชื่อร้าน').setDescription('ชื่อร้านในข้อความทั้งหมด เช่น Moonveil bunny').setRequired(false).setMaxLength(60))
    .addStringOption(o => o.setName('ชื่อบอท').setDescription('ชื่อบัญชีบอท (Discord ให้เปลี่ยนได้ ~2 ครั้ง/ชม.)').setRequired(false).setMinLength(2).setMaxLength(32))
    .addStringOption(o => o.setName('ชื่อในเซิร์ฟ').setDescription('ชื่อเล่นของบอทในเซิร์ฟนี้ (พิมพ์ - เพื่อลบ)').setRequired(false).setMaxLength(32))
    .addAttachmentOption(o => o.setName('รูป').setDescription('รูปโปรไฟล์บอทใหม่').setRequired(false)),

  new SlashCommandBuilder().setName('แผงควบคุม').setDescription('[ทีมงาน] แผงปุ่มตั้งค่าร้าน: ข้อความ แบนเนอร์ ห้อง สินค้า การชำระเงิน สิทธิ์'),

  new SlashCommandBuilder().setName('สำรองข้อมูล').setDescription('[ทีมงาน] สำรองหรือกู้คืนข้อมูลยอดเงินและสินค้า')
    .addSubcommand(s => s.setName('ส่งตอนนี้').setDescription('ส่งไฟล์สำรองลงห้องสำรองข้อมูลทันที'))
    .addSubcommand(s => s.setName('กู้คืน').setDescription('[เจ้าของร้าน] กู้ข้อมูลจากไฟล์สำรอง (ทับข้อมูลปัจจุบันทั้งหมด)')
      .addAttachmentOption(o => o.setName('ไฟล์').setDescription('ไฟล์ moonveil-backup-....json').setRequired(true)))
  ];
}
const commands = build();

// English names, descriptions and choice labels for every command, option and choice.
// Lookup order for a name: '_cmd.<command>' (top level only), the full path 'a.b.c', then the Thai word.
function enName(pathKey, name, top) {
  return (top && EN.names[`_cmd.${name}`]) || EN.names[pathKey] || EN.names[name];
}

function localizeNode(node, pathKey, top, missing) {
  const n = enName(pathKey, node.name, top);
  if (n) node.name_localizations = enOnly(n); else missing.push(`name ${pathKey}`);
  const d = EN.text[node.description];
  if (d) node.description_localizations = enOnly(d); else missing.push(`text ${node.description}`);
  for (const c of node.choices || []) {
    if (c.name_localizations) continue;
    const cn = EN.text[c.name] || (/^[\x20-\x7e]+$/.test(c.name) ? c.name : null);
    if (cn) c.name_localizations = enOnly(cn); else missing.push(`choice ${pathKey}#${c.value} ${c.name}`);
  }
  for (const o of node.options || []) localizeNode(o, `${pathKey}.${o.name}`, false, missing);
}

// JSON sent to Discord; `missing` collects anything without English (the tests require it to be empty)
function commandJSON(missing = []) {
  return build().map(c => {
    const json = c.toJSON();
    localizeNode(json, json.name, true, missing);
    return json;
  });
}

// texts shown as slash-command choices: saving one of them sends that server's commands again
const CHOICE_TEXT = /^(mode\.\w+|perm\.\w+|tpl\.[a-z]+|addon\.kind\.\w+)$/;
async function registerIn(guild) {
  const context = require('./context.js');
  return guild.commands.set(context.run(guild.id, () => commandJSON()));
}

module.exports = { commands, commandJSON, registerIn, CHOICE_TEXT, EN_LOCALES };
