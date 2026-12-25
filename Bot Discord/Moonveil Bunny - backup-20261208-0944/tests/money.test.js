// Money safety of the JSON database: every change that moves points is all-or-nothing.
// Uses a temporary database file, never the shop's real data.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const os = require('os');
const path = require('path');

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'moonveil-test-'));
process.env.MOONVEIL_DB_PATH = path.join(dir, 'database.json');
const db = require('../src/db.js');

const onDisk = () => JSON.parse(fs.readFileSync(process.env.MOONVEIL_DB_PATH, 'utf8'));

test('ซื้อสินค้า: หักพอยต์ บันทึกการซื้อ และขายสิทธิ์ขาด ในครั้งเดียว', () => {
  db.changePoints('u1', 100, 'topup');
  const p = db.createProduct({ name: 'A', price: 60, category: 'addon', mode: 'exclusive' });
  const r = db.buyProduct('u1', p.id);
  assert.equal(r.entry.balanceAfter, 40);
  assert.equal(r.product.status, 'sold');
  const disk = onDisk();
  assert.equal(disk.wallets.u1.points, 40);
  assert.equal(disk.purchases.filter(x => x.productId === p.id).length, 1);
  assert.equal(disk.products[p.id].status, 'sold');
  assert.equal(disk.purchases[0].delivered, false);
  db.markDelivered(r.purchase.id);
  assert.equal(onDisk().purchases[0].delivered, true);
});

test('ซื้อซ้ำ / ขายแล้ว / พอยต์ไม่พอ ไม่เปลี่ยนอะไรเลย', () => {
  const p = db.createProduct({ name: 'B', price: 30, category: 'addon', mode: 'repeat' });
  db.changePoints('u2', 50, 'topup');
  db.buyProduct('u2', p.id);
  const before = JSON.stringify(onDisk());
  assert.throws(() => db.buyProduct('u2', p.id), /OWNED/);
  assert.throws(() => db.buyProduct('u3', p.id), /INSUFFICIENT_FUNDS/);
  const sold = db.createProduct({ name: 'C', price: 0, category: 'addon', mode: 'exclusive' });
  db.buyProduct('u2', sold.id);
  const afterSold = JSON.stringify(onDisk());
  assert.throws(() => db.buyProduct('u3', sold.id), /NOT_ACTIVE/);
  assert.equal(JSON.stringify(onDisk()), afterSold);
  assert.notEqual(before, afterSold);
  assert.equal(db.getWallet('u3').points, 0);
});

test('จ่ายตั๋ว: จ่ายได้ครั้งเดียว และต้องตรงกับราคาที่ลูกค้ายืนยัน', () => {
  db.changePoints('u4', 500, 'topup');
  db.createTicket({ threadId: 't1', userId: 'u4', kind: 'x', detail: 'y' });
  db.updateTicket('t1', { price: 200 });
  assert.throws(() => db.payTicket('t1', 'u4', 150), /NOT_PAYABLE/);
  assert.equal(db.getWallet('u4').points, 500);
  const r = db.payTicket('t1', 'u4', 200);
  assert.equal(r.entry.balanceAfter, 300);
  assert.equal(onDisk().tickets.t1.paid, true);
  assert.throws(() => db.payTicket('t1', 'u4', 200), /NOT_PAYABLE/);
  assert.equal(db.getWallet('u4').points, 300);
});

test('ยืนยันเติมเงิน: ยืนยันได้ครั้งเดียว', () => {
  const req = db.createRequest({ userId: 'u5', method: 'bank', amount: 100 });
  db.approveRequest(req.id, 'staff', 100, 'test');
  assert.throws(() => db.approveRequest(req.id, 'staff', 100, 'test'), /NOT_PENDING/);
  assert.equal(db.getWallet('u5').points, 100);
  assert.equal(onDisk().requests[req.id].status, 'approved');
});

test('ออเดอร์แอดออน: หักตอนสั่ง คืนได้ครั้งเดียว ปิดงานแล้วคืนไม่ได้', () => {
  db.changePoints('u6', 100, 'topup');
  assert.throws(() => db.placeOrder('u6', { category: 'addon', summary: 's', total: 500 }), /INSUFFICIENT_FUNDS/);
  assert.equal(db.listOrders().filter(o => o.userId === 'u6').length, 0);

  const { order } = db.placeOrder('u6', { category: 'addon', summary: 's', total: 80 });
  assert.equal(db.getWallet('u6').points, 20);
  const back = db.refundOrder(order.code, 'staff');
  assert.equal(back.entry.balanceAfter, 100);
  assert.throws(() => db.refundOrder(order.code, 'staff'), /NOT_REFUNDABLE/);
  assert.equal(db.getWallet('u6').points, 100);

  const second = db.placeOrder('u6', { category: 'addon', summary: 's', total: 50 }).order;
  assert.ok(db.moveOrder(second.code, ['waiting'], 'in_progress'));
  assert.equal(db.moveOrder(second.code, ['waiting'], 'in_progress'), null, 'รับงานซ้ำไม่ได้');
  db.moveOrder(second.code, ['waiting', 'in_progress'], 'done');
  assert.throws(() => db.refundOrder(second.code, 'staff'), /NOT_REFUNDABLE/);
  assert.equal(db.getWallet('u6').points, 50);
});

test('ข้อมูลไฟล์เก่า (ไม่มี orders) โหลดได้', () => {
  const old = db.normalize({ version: 2, wallets: { a: { points: 5, deposited: 5, spent: 0 } }, ledger: [] });
  assert.deepEqual(old.orders, {});
  assert.equal(old.counters.order, 0);
});

test.after(() => fs.rmSync(dir, { recursive: true, force: true }));
