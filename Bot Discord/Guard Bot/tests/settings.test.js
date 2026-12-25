// tests/settings.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { createSettings } = require('../utils/settings');
const { commands } = require('../modules/commands');

function tempFile() {
  return path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'guard-settings-')), 'settings.json');
}

test('log channel is set per server and survives a restart', () => {
  const file = tempFile();
  const s = createSettings(file);
  assert.deepEqual(s.get('g1'), {});
  s.set('g1', { logChannelId: 'c1' });
  s.set('g2', { logChannelId: 'c2' });
  const again = createSettings(file);
  assert.equal(again.get('g1').logChannelId, 'c1');
  assert.equal(again.get('g2').logChannelId, 'c2');
});

test('a broken settings file stops loading', () => {
  const file = tempFile();
  fs.writeFileSync(file, '{ broken', 'utf8');
  assert.throws(() => createSettings(file), /Cannot read the settings file/);
});

test('/guard builds and has log-channel', () => {
  const json = commands()[0].toJSON();
  assert.ok(json.options.some((o) => o.name === 'log-channel'));
});
