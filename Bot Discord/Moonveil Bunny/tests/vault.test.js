// Sealing the shop data: AES-256-GCM with the DATA_KEY from .env
const test = require('node:test');
const assert = require('node:assert');
const crypto = require('crypto');
const vault = require('../src/vault.js');

const key = crypto.randomBytes(32);

test('seal then open gives back the same text', () => {
  const text = JSON.stringify({ wallets: { a: { points: 120 } }, note: 'ไทย ok' });
  const sealed = vault.seal(text, key);
  assert.notEqual(sealed, text);
  assert.ok(!sealed.includes('"wallets"'), 'sealed text must not show the data (base64 never has quotes)');
  assert.equal(vault.open(sealed, key), text);
});

test('a changed byte is refused', () => {
  const sealed = JSON.parse(vault.seal('{"points":5}', key));
  const raw = Buffer.from(sealed.data, 'base64');
  raw[0] ^= 1;
  sealed.data = raw.toString('base64');
  assert.throws(() => vault.open(JSON.stringify(sealed), key), /WRONG_KEY_OR_DAMAGED/);
});

test('another key is refused', () => {
  const sealed = vault.seal('{"points":5}', key);
  assert.throws(() => vault.open(sealed, crypto.randomBytes(32)), /WRONG_KEY_OR_DAMAGED/);
});

test('isSealed tells sealed text from plain JSON', () => {
  assert.equal(vault.isSealed('{"wallets":{}}'), false);
  assert.equal(vault.isSealed('not json'), false);
  assert.equal(vault.isSealed(vault.seal('{}', key)), true);
});

test('keyFromEnv needs a 32-byte base64 DATA_KEY', () => {
  const old = process.env.DATA_KEY;
  try {
    delete process.env.DATA_KEY;
    assert.throws(() => vault.keyFromEnv(), /DATA_KEY_MISSING/);
    process.env.DATA_KEY = crypto.randomBytes(16).toString('base64');
    assert.throws(() => vault.keyFromEnv(), /DATA_KEY_BAD/);
    const k = vault.newKey();
    process.env.DATA_KEY = k;
    assert.equal(vault.keyFromEnv().length, 32);
    assert.equal(Buffer.from(k, 'base64').length, 32);
  } finally {
    if (old === undefined) delete process.env.DATA_KEY; else process.env.DATA_KEY = old;
  }
});

test('seal and open use DATA_KEY when no key is passed', () => {
  const sealed = vault.seal('{"x":1}');
  assert.equal(vault.open(sealed), '{"x":1}');
});
