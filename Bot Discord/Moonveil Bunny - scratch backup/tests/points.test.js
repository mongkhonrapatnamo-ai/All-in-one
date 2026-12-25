// tests/points.test.js
// ทดสอบกับฐานข้อมูลจริง ต้องตั้ง TEST_MONGODB_URI ไว้ (ใช้ฐานข้อมูลทดสอบเท่านั้น)
const test = require('node:test');
const assert = require('node:assert/strict');
const { connectDatabase, disconnectDatabase } = require('../services/db');
const { addPoints, spendPoints, getBalance } = require('../services/points');
const { User, PointLedger, UsedReference } = require('../models');

const uri = process.env.TEST_MONGODB_URI;

test('เติม หัก และกันอ้างอิงซ้ำ ด้วยฐานข้อมูลจริง', { skip: !uri && 'ไม่ได้ตั้ง TEST_MONGODB_URI' }, async () => {
  await connectDatabase(uri);
  const userId = `test-${Date.now()}-a`;
  const reference = `voucher:TEST${Date.now()}`;

  try {
    await addPoints(userId, 100, { type: 'topup_voucher', reference });
    assert.equal(await getBalance(userId), 100);

    await assert.rejects(
      () => addPoints(userId, 100, { type: 'topup_voucher', reference }),
      { code: 'DUPLICATE_REFERENCE' }
    );
    assert.equal(await getBalance(userId), 100, 'อ้างอิงซ้ำต้องไม่เพิ่มพอยต์');

    const spent = await spendPoints(userId, 30, { type: 'purchase', reference: 'MB-TEST' });
    assert.equal(spent.ok, true);
    assert.equal(spent.balance, 70);

    const notEnough = await spendPoints(userId, 1000, { type: 'purchase', reference: 'MB-TEST2' });
    assert.equal(notEnough.ok, false);
    assert.equal(await getBalance(userId), 70);
  } finally {
    await User.deleteMany({ _id: userId });
    await PointLedger.deleteMany({ userId });
    await UsedReference.deleteMany({ userId });
    await disconnectDatabase();
  }
});

test('หักพร้อมกันหลายครั้งไม่ทำให้พอยต์ติดลบ', { skip: !uri && 'ไม่ได้ตั้ง TEST_MONGODB_URI' }, async () => {
  await connectDatabase(uri);
  const userId = `test-${Date.now()}-b`;

  try {
    await addPoints(userId, 100, { type: 'adjust' });
    const results = await Promise.all(
      Array.from({ length: 5 }, (_, index) =>
        spendPoints(userId, 30, { type: 'purchase', reference: `MB-RACE-${index}` })
      )
    );

    const succeeded = results.filter((result) => result.ok).length;
    assert.equal(succeeded, 3, 'ควรหักสำเร็จเพียง 3 ครั้ง (90 จาก 100)');
    assert.equal(await getBalance(userId), 10);
  } finally {
    await User.deleteMany({ _id: userId });
    await PointLedger.deleteMany({ userId });
    await disconnectDatabase();
  }
});
