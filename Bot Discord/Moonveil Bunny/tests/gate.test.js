// The staff password gate in front of every interaction (src/staffGate.js): customers are never stopped,
// staff are asked for the password first, and the password button / pop-up always get through.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-gate-')), 'db.json');
delete process.env.OWNER_IDS;
require('../src/db.js');
const I = require('../src/i18n.js');
const adminLock = require('../src/adminLock.js');
const { createStaffGate } = require('../src/staffGate.js');

const PASSWORD = 'test-only-staff-password'; // its hash is ADMIN_PASSWORD_HASH in tests/test.env

// owner1 owns the server, so they are staff; c1 is a customer with no staff role
function fakeI(kind, { user = 'owner1', id = null, command = null, sub = null, pw = null } = {}) {
  const calls = [];
  return {
    calls,
    user: { id: user, tag: user }, guild: { ownerId: 'owner1' }, member: { roles: [] }, locale: 'th',
    isChatInputCommand: () => kind === 'command', isButton: () => kind === 'button', isModalSubmit: () => kind === 'modal',
    isStringSelectMenu: () => kind === 'menu', isAnySelectMenu: () => kind === 'menu',
    commandName: command, customId: id,
    options: { getSubcommand: () => { if (!sub) throw new Error('no sub'); return sub; } },
    fields: { getTextInputValue: () => pw },
    showModal: async m => calls.push(['modal', m.toJSON().custom_id]),
    reply: async p => calls.push(['reply', p])
  };
}

test('the test password hash in tests/test.env is valid', () => {
  assert.ok(adminLock.isValidHash(process.env.ADMIN_PASSWORD_HASH));
});

test('customers are never stopped; staff unlock first; the password button and pop-up always get through', async () => {
  const gate = createStaffGate(adminLock.createLock({ hash: process.env.ADMIN_PASSWORD_HASH }));

  // customers: let through (a staff button they press is refused later by the feature's own permission check)
  assert.equal(await gate.handle(fakeI('button', { user: 'c1', id: 'buy:MV-0001' })), false);
  assert.equal(await gate.handle(fakeI('button', { user: 'c1', id: 'rq:ok:R00001' })), false);
  assert.equal(await gate.handle(fakeI('command', { user: 'c1', command: 'เงิน', sub: 'เพิ่ม' })), false);

  // staff, still locked: a customer button is not stopped
  assert.equal(await gate.handle(fakeI('button', { id: 'wallet:me' })), false);
  // a staff command opens the password pop-up
  const cmd = fakeI('command', { command: 'เงิน', sub: 'เพิ่ม' });
  assert.equal(await gate.handle(cmd), true);
  assert.deepEqual(cmd.calls, [['modal', 'lock:modal']]);
  // a staff pop-up sent after the unlock ran out gets a button (a pop-up can't open another pop-up)
  const amount = fakeI('modal', { id: 'rq:okm:R00001' });
  assert.equal(await gate.handle(amount), true);
  assert.equal(amount.calls[0][0], 'reply');
  assert.equal(amount.calls[0][1].content, I.t('lock.expired', null, 'th'));
  assert.equal(amount.calls[0][1].components[0].toJSON().components[0].custom_id, 'lock:open');

  // the password button and pop-up are answered by the gate itself
  const open = fakeI('button', { id: 'lock:open' });
  assert.equal(await gate.handle(open), true);
  assert.deepEqual(open.calls, [['modal', 'lock:modal']]);
  const wrong = fakeI('modal', { id: 'lock:modal', pw: 'not-it' });
  assert.equal(await gate.handle(wrong), true);
  assert.equal(wrong.calls[0][1].content, I.t('lock.wrong', { left: 4 }, 'th'));
  const right = fakeI('modal', { id: 'lock:modal', pw: PASSWORD });
  assert.equal(await gate.handle(right), true);
  assert.equal(right.calls[0][1].content, I.t('lock.ok', { min: 1440, hours: 24 }, 'th'));

  // unlocked: staff actions go on to the feature
  assert.equal(await gate.handle(fakeI('command', { command: 'เงิน', sub: 'เพิ่ม' })), false);
  assert.equal(await gate.handle(fakeI('modal', { id: 'rq:okm:R00001' })), false);
  // another staff member is still locked
  const other = fakeI('command', { user: 'owner1x', command: 'เงิน', sub: 'เพิ่ม' });
  other.guild = { ownerId: 'owner1x' };
  assert.equal(await gate.handle(other), true);
});
