// services/purchases.js
// ขั้นตอนการซื้อสินค้า: บันทึก -> หักพอยต์ -> ส่ง DM -> อัปเดตสถานะ
const { Purchase, PointLedger } = require('../models');
const { spendPoints, getBalance } = require('./points');
const { deliverProduct } = require('./delivery');
const { findProduct } = require('./products');
const { randomCode } = require('../utils/random');
const { ShopError } = require('../utils/errors');
const { logAction } = require('../utils/logger');
const { pendingPurchaseTimeoutMinutes } = require('../config/shop');

async function newOrderCode() {
  for (let attempt = 0; attempt < 5; attempt += 1) {
    const code = `MB-${randomCode(8)}`;
    if (!(await Purchase.exists({ orderCode: code }))) return code;
  }
  throw new ShopError('CODE_FAILED', 'สร้างรหัสคำสั่งซื้อไม่สำเร็จ กรุณาลองใหม่อีกครั้ง');
}

/**
 * ซื้อสินค้า
 * - interactionId ซ้ำ (กดรัว) จะไม่หักพอยต์ซ้ำ และคืนรายการเดิมแทน
 * - DM ส่งไม่ได้ ถือว่าซื้อสำเร็จแล้ว (ไม่คืนพอยต์) สถานะเป็น undelivered ให้กดรับใหม่จากคลังได้
 */
async function purchaseProduct(client, { userId, product, interactionId }) {
  const existing = await Purchase.findOne({ interactionId }).lean();
  if (existing) return { duplicate: true, purchase: existing };

  let purchase;
  try {
    purchase = await Purchase.create({
      orderCode: await newOrderCode(),
      interactionId,
      userId,
      productCode: product.code,
      productName: product.name,
      category: product.category,
      price: product.price,
      status: 'pending',
    });
  } catch (err) {
    if (err.code === 11000) {
      return { duplicate: true, purchase: await Purchase.findOne({ interactionId }).lean() };
    }
    throw err;
  }

  let spent;
  try {
    spent = await spendPoints(userId, product.price, {
      type: 'purchase',
      reference: purchase.orderCode,
      note: product.code,
    });
  } catch (err) {
    await Purchase.deleteOne({ _id: purchase._id });
    throw err;
  }

  if (!spent.ok) {
    await Purchase.deleteOne({ _id: purchase._id });
    return { insufficient: true, balance: spent.balance, price: product.price };
  }

  const result = await deliverProduct(client, {
    userId,
    product,
    orderCode: purchase.orderCode,
    balance: spent.balance,
  });

  await Purchase.updateOne(
    { _id: purchase._id },
    {
      status: result.ok ? 'delivered' : 'undelivered',
      balanceAfter: spent.balance,
      deliveredAt: result.ok ? new Date() : null,
    }
  );

  logAction(`ซื้อสินค้า ${product.code} รหัส ${purchase.orderCode} ส่งสำเร็จ=${result.ok}`);

  return {
    orderCode: purchase.orderCode,
    delivered: result.ok,
    error: result.error,
    balance: spent.balance,
    productName: product.name,
    price: product.price,
  };
}

/** ส่งสินค้าที่เคยซื้อให้อีกครั้ง (ไม่หักพอยต์) */
async function redeliverPurchase(client, { userId, orderCode }) {
  const purchase = await Purchase.findOne({ orderCode, userId }).lean();
  if (!purchase || purchase.status === 'pending') {
    throw new ShopError('NOT_FOUND', 'ไม่พบรายการนี้ในคลังของคุณ');
  }

  const product = await findProduct(purchase.productCode);
  if (!product) {
    throw new ShopError('PRODUCT_REMOVED', 'สินค้านี้ถูกลบออกจากร้านแล้ว กรุณาติดต่อแอดมิน');
  }

  const balance = await getBalance(userId);
  const result = await deliverProduct(client, {
    userId,
    product,
    orderCode,
    balance,
    price: purchase.price,
  });

  if (result.ok && purchase.status !== 'delivered') {
    await Purchase.updateOne(
      { _id: purchase._id },
      { status: 'delivered', deliveredAt: new Date() }
    );
  }

  return { ...result, productName: product.name };
}

/**
 * ตอนบอทเริ่มทำงาน: รายการที่ค้าง pending นานเกินกำหนด
 * - ถ้าหักพอยต์ไปแล้ว -> undelivered (ลูกค้ากดรับจากคลังได้)
 * - ถ้ายังไม่ได้หักพอยต์ -> ลบทิ้ง (ห้ามให้รับของฟรี)
 */
async function recoverPendingPurchases() {
  const cutoff = new Date(Date.now() - pendingPurchaseTimeoutMinutes * 60 * 1000);
  const stale = await Purchase.find({ status: 'pending', createdAt: { $lt: cutoff } }).lean();

  for (const purchase of stale) {
    const charged = await PointLedger.exists({ type: 'purchase', reference: purchase.orderCode });
    if (charged) {
      await Purchase.updateOne({ _id: purchase._id }, { status: 'undelivered' });
    } else {
      await Purchase.deleteOne({ _id: purchase._id });
    }
  }

  if (stale.length > 0) {
    logAction(`กู้คืนรายการซื้อที่ค้างอยู่ ${stale.length} รายการ`);
  }
  return stale.length;
}

module.exports = { purchaseProduct, redeliverPurchase, recoverPendingPurchases };
