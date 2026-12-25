// models/index.js
// โครงสร้างข้อมูลทั้งหมดของร้าน (MongoDB ผ่าน Mongoose)
const mongoose = require('mongoose');

const { Schema, model } = mongoose;

// ยอดพอยต์ของลูกค้า _id คือ Discord user ID
const userSchema = new Schema(
  {
    _id: { type: String, required: true },
    points: { type: Number, default: 0, min: 0 },
  },
  { versionKey: false }
);

// ประวัติทุกการเปลี่ยนพอยต์ (เพิ่มอย่างเดียว ห้ามแก้หรือลบ)
const pointLedgerSchema = new Schema(
  {
    userId: { type: String, required: true, index: true },
    amount: { type: Number, required: true },
    balanceAfter: { type: Number, required: true },
    type: { type: String, required: true },
    reference: { type: String, default: null, index: true },
    actorId: { type: String, default: null },
    note: { type: String, default: null },
    createdAt: { type: Date, default: Date.now },
  },
  { versionKey: false }
);

// อ้างอิงที่เคยใช้เติมพอยต์แล้ว (ซองทรูมันนี่ / สลิป) ต้องไม่ซ้ำ
const usedReferenceSchema = new Schema(
  {
    reference: { type: String, required: true, unique: true },
    type: { type: String, required: true },
    userId: { type: String, required: true },
    amount: { type: Number, required: true },
    createdAt: { type: Date, default: Date.now },
  },
  { versionKey: false }
);

const productSchema = new Schema(
  {
    code: { type: String, required: true, unique: true },
    name: { type: String, required: true, maxlength: 100 },
    category: { type: String, required: true, index: true },
    price: { type: Number, required: true, min: 0 },
    productRights: { type: String, default: '-' },
    buyerRights: { type: String, default: '-' },
    delivery: { type: String, enum: ['file', 'link'], required: true },
    vault: {
      channelId: { type: String, default: null },
      messageId: { type: String, default: null },
      fileName: { type: String, default: null },
    },
    link: { type: String, default: null },
    active: { type: Boolean, default: true },
    createdBy: { type: String, default: null },
    createdAt: { type: Date, default: Date.now },
  },
  { versionKey: false }
);

// การซื้อสินค้าแต่ละครั้ง interactionId ซ้ำไม่ได้ เพื่อกันกดซ้ำ
const purchaseSchema = new Schema(
  {
    orderCode: { type: String, required: true, unique: true },
    interactionId: { type: String, required: true, unique: true },
    userId: { type: String, required: true, index: true },
    productCode: { type: String, required: true },
    productName: { type: String, required: true },
    category: { type: String, default: null },
    price: { type: Number, required: true },
    balanceAfter: { type: Number, default: null },
    status: {
      type: String,
      enum: ['pending', 'delivered', 'undelivered'],
      default: 'pending',
      index: true,
    },
    createdAt: { type: Date, default: Date.now },
    deliveredAt: { type: Date, default: null },
  },
  { versionKey: false }
);

// คำสั่งทำแอดออนที่ต้องให้สตาฟทำงาน
const addonOrderSchema = new Schema(
  {
    orderCode: { type: String, required: true, unique: true },
    interactionId: { type: String, required: true, unique: true },
    userId: { type: String, required: true, index: true },
    categoryKey: { type: String, required: true },
    summary: { type: String, required: true },
    total: { type: Number, required: true },
    status: {
      type: String,
      enum: ['waiting', 'in_progress', 'done', 'cancelled'],
      default: 'waiting',
      index: true,
    },
    channelId: { type: String, default: null },
    messageId: { type: String, default: null },
    createdAt: { type: Date, default: Date.now },
  },
  { versionKey: false }
);

// คำขอเติมพอยต์ที่รอแอดมินยืนยัน
const topupRequestSchema = new Schema(
  {
    userId: { type: String, required: true, index: true },
    reference: { type: String, required: true, index: true },
    rawInput: { type: String, required: true },
    status: {
      type: String,
      enum: ['pending', 'approved', 'rejected'],
      default: 'pending',
      index: true,
    },
    amount: { type: Number, default: null },
    adminId: { type: String, default: null },
    channelId: { type: String, default: null },
    messageId: { type: String, default: null },
    createdAt: { type: Date, default: Date.now },
  },
  { versionKey: false }
);

const ticketSchema = new Schema(
  {
    channelId: { type: String, required: true, unique: true },
    userId: { type: String, required: true, index: true },
    status: { type: String, enum: ['open', 'closed'], default: 'open', index: true },
    createdAt: { type: Date, default: Date.now },
  },
  { versionKey: false }
);

// สถานะการเลือกของเครื่องคิดราคาแอดออน หมดอายุเองด้วย TTL index
const draftSchema = new Schema(
  {
    userId: { type: String, required: true, unique: true },
    categoryKey: { type: String, required: true },
    selections: { type: [String], default: [] },
    multiplier: { type: String, default: 'none' },
    quantities: { type: Schema.Types.Mixed, default: {} },
    expiresAt: { type: Date, required: true },
  },
  { versionKey: false }
);
draftSchema.index({ expiresAt: 1 }, { expireAfterSeconds: 0 });

// ค่าตั้งค่าเล็กๆ ของระบบ เช่น ID ข้อความหน้าร้าน
const settingSchema = new Schema(
  {
    key: { type: String, required: true, unique: true },
    value: { type: Schema.Types.Mixed, default: null },
  },
  { versionKey: false }
);

module.exports = {
  User: model('User', userSchema),
  PointLedger: model('PointLedger', pointLedgerSchema),
  UsedReference: model('UsedReference', usedReferenceSchema),
  Product: model('Product', productSchema),
  Purchase: model('Purchase', purchaseSchema),
  AddonOrder: model('AddonOrder', addonOrderSchema),
  TopupRequest: model('TopupRequest', topupRequestSchema),
  Ticket: model('Ticket', ticketSchema),
  Draft: model('Draft', draftSchema),
  Setting: model('Setting', settingSchema),
};
