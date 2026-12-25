// Customers pick and press instead of typing: the slip pop-up and the calculator quantities
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { ComponentType } = require('discord.js');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-btn-')), 'db.json');
const db = require('../src/db.js');
// 2.6: settings live per server; with no server context they belong to the main server 'G'
db.applyGuildSplit({ guilds: {}, mainGuildId: 'G' });
const wallet = require('../src/features/wallet.js');
const orders = require('../src/features/orders.js');

const fieldsOf = modal => modal.toJSON().components.map(c => c.component);

test('the slip pop-up: pick an amount or type another, attach the slip, pick where it was paid', () => {
  for (const lang of ['th', 'en']) {
    db.updateSettings({ payMethods: [{ name: 'KBank' }, { name: 'PromptPay' }] });
    const json = wallet.slipModal(lang).toJSON();
    assert.equal(json.custom_id, 'slip:modal');
    assert.ok(json.title.length <= 45);
    for (const c of json.components) {
      assert.equal(c.type, ComponentType.Label);
      assert.ok(c.label.length <= 45, c.label);
    }
    const f = fieldsOf(wallet.slipModal(lang));
    assert.deepEqual(f.map(c => c.custom_id), ['amount_pick', 'amount_other', 'slip', 'via']);
    assert.deepEqual(f.map(c => c.type), [ComponentType.StringSelect, ComponentType.TextInput, ComponentType.FileUpload, ComponentType.StringSelect]);
    assert.deepEqual(f[3].options.map(o => o.value), ['KBank', 'PromptPay']);
    db.updateSettings({ payMethods: [] });
    assert.deepEqual(fieldsOf(wallet.slipModal(lang)).map(c => c.custom_id), ['amount_pick', 'amount_other', 'slip'], 'no pay methods: nothing to pick');
  }
});

test('the bank QR has a แจ้งสลิป button', async () => {
  db.updateSettings({ payMethods: [{ name: 'KBank', detail: 'บัญชี 123' }] });
  let shown;
  await wallet.bankView({
    user: { id: 'b1' }, locale: 'th', client: { channels: { fetch: async () => null } },
    deferReply: async () => {}, editReply: async p => { shown = p; }, reply: async p => { shown = p; }
  }, null);
  const ids = shown.components.flatMap(r => r.toJSON().components.map(c => c.custom_id));
  assert.ok(ids.includes('slip:open'));
});

function slipPopup(uid, { pick = [], other = '', file = 'x', via = null }, client) {
  const said = [];
  return {
    said, customId: 'slip:modal', user: { id: uid }, locale: 'th', client,
    fields: {
      getStringSelectValues: id => (id === 'amount_pick' ? pick : via ? [via] : []),
      getTextInputValue: () => other,
      getUploadedFiles: () => new Map([['1', { url: `https://cdn.test/${uid}-${file}`, name: `${file}.png`, size: 1000, contentType: 'image/png' }]])
    },
    reply: async p => { said.push(p); }, deferReply: async () => {}, editReply: async p => { said.push(p); }
  };
}

test('sending a slip from the pop-up: the picked or typed amount goes to staff with the slip', async () => {
  const realFetch = global.fetch;
  const room = { id: 'ROOM-B', isTextBased: () => true, send: async () => ({ id: 'RV1' }) };
  const client = { channels: { fetch: async id => (id === 'ROOM-B' ? room : null) } };
  global.fetch = async url => ({ ok: true, status: 200, arrayBuffer: async () => Buffer.from(`bytes-${url}`) });
  db.updateSettings({ reviewChannelId: 'ROOM-B', payMethods: [{ name: 'KBank' }] });
  const mine = uid => Object.values(db.raw().requests).filter(r => r.userId === uid);
  try {
    await wallet.slipFromModal(slipPopup('p1', { pick: ['100'], via: 'KBank' }, client));
    assert.equal(mine('p1')[0].amount, 100);
    assert.equal(mine('p1')[0].via, 'KBank');
    await wallet.slipFromModal(slipPopup('p2', { pick: ['100'], other: '1,49 9' }, client));
    assert.equal(mine('p2')[0].amount, 1499, 'a typed amount wins over the picked one');
    const none = slipPopup('p3', {}, client);
    await wallet.slipFromModal(none);
    assert.equal(mine('p3').length, 0, 'no amount: nothing is sent');
    assert.ok(none.said.length === 1);
    await wallet.slipFromModal(slipPopup('p4', { other: '0' }, client));
    assert.equal(mine('p4').length, 0, 'zero is refused');
  } finally {
    global.fetch = realFetch;
  }
});

test('calculator quantities are picked from a list (1 to 20) instead of typed', async () => {
  const user = { id: 'q1' };
  const base = { user, locale: 'th', reply: async () => {}, update: async () => {} };
  await orders.start(base, 'addon');
  await orders.onSelect({ ...base, customId: 'calc:opts', values: ['expression', 'tail'] });
  let modal;
  await orders.qtyModal({ ...base, showModal: async m => { modal = m; } });
  const f = fieldsOf(modal);
  assert.equal(f.length, 1);
  assert.equal(f[0].type, ComponentType.StringSelect);
  assert.deepEqual(f[0].options.map(o => o.value), Array.from({ length: 20 }, (_, n) => String(n + 1)));
  let view;
  await orders.qtySubmit({
    ...base, isFromMessage: () => true, update: async v => { view = v; },
    fields: { getStringSelectValues: () => ['3'], getTextInputValue: () => { throw new Error('no text boxes any more'); } }
  });
  const okButton = view.components.at(-1).toJSON().components.find(c => c.custom_id === 'calc:ok');
  assert.equal(okButton.disabled, false, 'with the amount picked the order can be placed');
  // the picked amount comes back pre-selected
  await orders.qtyModal({ ...base, showModal: async m => { modal = m; } });
  assert.equal(fieldsOf(modal)[0].options.find(o => o.value === '3').default, true);
});
