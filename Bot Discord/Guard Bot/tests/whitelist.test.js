// tests/whitelist.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { createWhitelist } = require('../utils/whitelist');

function tempFile() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'guard-whitelist-'));
  return path.join(dir, 'whitelist.json');
}

test('adds, removes and saves to the file', () => {
  const file = tempFile();
  const list = createWhitelist(file, ['111']);

  assert.equal(list.has('111'), true);
  assert.equal(list.add('222'), true);
  assert.equal(list.add('222'), false, 'adding twice returns false');

  const reloaded = createWhitelist(file);
  assert.equal(reloaded.has('222'), true);

  assert.equal(reloaded.remove('222'), true);
  assert.equal(createWhitelist(file).has('222'), false);
});

test('a broken whitelist file stops loading (never an empty list in silence)', () => {
  const file = tempFile();
  fs.writeFileSync(file, '{ broken json', 'utf8');
  assert.throws(() => createWhitelist(file), /Cannot read the whitelist/);
});
