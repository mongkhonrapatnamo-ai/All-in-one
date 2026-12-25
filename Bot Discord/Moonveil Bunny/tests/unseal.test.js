// tools/unseal.js: turns a sealed data file back into plain text, so an older bot version (before 2.4) can read it
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const vault = require('../src/vault.js');
const { unsealFile } = require('../tools/unseal.js');

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'mv-unseal-'));
const shop = { version: 2, wallets: { u1: { points: 120, deposited: 120, spent: 0 } }, ledger: [{ id: 'TX000001' }] };

test('a sealed data file comes out as the same plain JSON', () => {
  const input = path.join(dir, 'database.json');
  const output = path.join(dir, 'database.unsealed.json');
  fs.writeFileSync(input, vault.seal(JSON.stringify(shop)), 'utf8');
  unsealFile(input, output);
  const text = fs.readFileSync(output, 'utf8');
  assert.equal(vault.isSealed(text), false);
  assert.deepEqual(JSON.parse(text), shop);
  assert.ok(vault.isSealed(fs.readFileSync(input, 'utf8')), 'the sealed file is left as it was');
});

test('unseal never overwrites a file that is already there', () => {
  const input = path.join(dir, 'in2.json');
  const output = path.join(dir, 'out2.json');
  fs.writeFileSync(input, vault.seal(JSON.stringify(shop)), 'utf8');
  fs.writeFileSync(output, 'keep me', 'utf8');
  assert.throws(() => unsealFile(input, output), /OUTPUT_EXISTS/);
  assert.equal(fs.readFileSync(output, 'utf8'), 'keep me');
});

test('unseal refuses a plain file and a file sealed with another key', () => {
  const plain = path.join(dir, 'plain.json');
  fs.writeFileSync(plain, JSON.stringify(shop), 'utf8');
  assert.throws(() => unsealFile(plain, path.join(dir, 'o3.json')), /NOT_SEALED/);
  const other = path.join(dir, 'other.json');
  fs.writeFileSync(other, vault.seal(JSON.stringify(shop), crypto.randomBytes(32)), 'utf8');
  assert.throws(() => unsealFile(other, path.join(dir, 'o4.json')), /WRONG_KEY_OR_DAMAGED/);
  assert.equal(fs.existsSync(path.join(dir, 'o4.json')), false, 'nothing is written on failure');
});
