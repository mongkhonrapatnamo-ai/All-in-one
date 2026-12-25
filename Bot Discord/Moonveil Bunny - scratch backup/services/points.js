// services/points.js
// หัวใจของการเงิน: หัก/เพิ่มพอยต์แบบ atomic และบันทึกประวัติทุกครั้ง
const { User, PointLedger, UsedReference } = require('../models');
const { ShopError } = require('../utils/errors');

function assertPositiveInt(amount) {
  if (!Number.isSafeInteger(amount) || amount <= 0) {
    throw new ShopError('INVALID_AMOUNT', 'จำนวนพอยต์ต้องเป็นจำนวนเต็มบวก');
  }
}

async function getBalance(userId) {
  const user = await User.findById(userId).lean();
  return user ? user.points : 0;
}

/**
 * หักพอยต์ ถ้าพอยต์ไม่พอจะไม่หักเลยและคืน { ok: false }
 * การหักใช้เงื่อนไข points >= amount ในคำสั่งเดียว จึงไม่มีทางติดลบแม้กดพร้อมกัน
 */
async function spendPoints(userId, amount, { type = 'purchase', reference = null, actorId = null, note = null } = {}) {
  assertPositiveInt(amount);

  const user = await User.findOneAndUpdate(
    { _id: userId, points: { $gte: amount } },
    { $inc: { points: -amount } },
    { new: true }
  ).lean();

  if (!user) {
    return { ok: false, balance: await getBalance(userId) };
  }

  try {
    await PointLedger.create({
      userId,
      amount: -amount,
      balanceAfter: user.points,
      type,
      reference,
      actorId,
      note,
    });
  } catch (err) {
    // บันทึกประวัติไม่ได้ ต้องคืนยอดกลับ ไม่ให้หักเงินลูกค้าโดยไม่มีบันทึก
    await User.updateOne({ _id: userId }, { $inc: { points: amount } });
    throw err;
  }

  return { ok: true, balance: user.points };
}

/**
 * เพิ่มพอยต์
 * ถ้ามี reference (ซองหรือสลิป) จะจองรายการก่อน ถ้าซ้ำจะไม่เพิ่มพอยต์ให้เลย
 */
async function addPoints(userId, amount, { type, reference = null, actorId = null, note = null } = {}) {
  assertPositiveInt(amount);

  let referenceDoc = null;
  if (reference) {
    try {
      referenceDoc = await UsedReference.create({ reference, type, userId, amount });
    } catch (err) {
      if (err.code === 11000) {
        throw new ShopError('DUPLICATE_REFERENCE', 'รายการนี้เคยใช้เติมพอยต์ไปแล้ว');
      }
      throw err;
    }
  }

  let credited = false;
  try {
    const user = await User.findOneAndUpdate(
      { _id: userId },
      { $inc: { points: amount } },
      { new: true, upsert: true, setDefaultsOnInsert: true }
    ).lean();
    credited = true;

    await PointLedger.create({
      userId,
      amount,
      balanceAfter: user.points,
      type,
      reference,
      actorId,
      note,
    });

    return { balance: user.points };
  } catch (err) {
    if (credited) {
      await User.updateOne({ _id: userId }, { $inc: { points: -amount } });
    }
    if (referenceDoc) {
      await UsedReference.deleteOne({ _id: referenceDoc._id });
    }
    throw err;
  }
}

module.exports = { getBalance, spendPoints, addPoints, assertPositiveInt };
