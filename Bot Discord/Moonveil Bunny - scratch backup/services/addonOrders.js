// services/addonOrders.js
// คำสั่งทำแอดออน: หักพอยต์ทันที แล้วให้สตาฟทำงานในห้องคิว
const { AddonOrder } = require('../models');
const { spendPoints } = require('./points');
const { randomCode } = require('../utils/random');
const { ShopError } = require('../utils/errors');
const { logAction } = require('../utils/logger');

async function newOrderCode() {
  for (let attempt = 0; attempt < 5; attempt += 1) {
    const code = `AO-${randomCode(6)}`;
    if (!(await AddonOrder.exists({ orderCode: code }))) return code;
  }
  throw new ShopError('CODE_FAILED', 'สร้างรหัสคำสั่งไม่สำเร็จ กรุณาลองใหม่อีกครั้ง');
}

async function placeAddonOrder({ userId, interactionId, categoryKey, summary, total }) {
  const existing = await AddonOrder.findOne({ interactionId }).lean();
  if (existing) return { duplicate: true, order: existing };

  let order;
  try {
    order = await AddonOrder.create({
      orderCode: await newOrderCode(),
      interactionId,
      userId,
      categoryKey,
      summary,
      total,
      status: 'waiting',
    });
  } catch (err) {
    if (err.code === 11000) {
      return { duplicate: true, order: await AddonOrder.findOne({ interactionId }).lean() };
    }
    throw err;
  }

  let spent;
  try {
    spent = await spendPoints(userId, total, { type: 'addon_order', reference: order.orderCode });
  } catch (err) {
    await AddonOrder.deleteOne({ _id: order._id });
    throw err;
  }

  if (!spent.ok) {
    await AddonOrder.deleteOne({ _id: order._id });
    return { insufficient: true, balance: spent.balance };
  }

  logAction(`รับคำสั่งทำแอดออน ${order.orderCode} ยอด ${total} พอยต์`);
  return { order: order.toObject(), balance: spent.balance };
}

module.exports = { placeAddonOrder };
