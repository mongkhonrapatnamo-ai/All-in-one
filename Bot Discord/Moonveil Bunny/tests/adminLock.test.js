// Staff password: strong generated password, scrypt hash, 30-minute unlock, lockout after 5 wrong tries,
// and the .env editing used by `npm run setup`
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const lock = require('../src/adminLock.js');

const PW_SHAPE = /^([A-HJ-NP-Za-km-z2-9]{4}-){5}[A-HJ-NP-Za-km-z2-9]{4}$/;

test('generated passwords are long, readable and all different', () => {
  const seen = new Set();
  for (let i = 0; i < 100; i++) {
    const pw = lock.generatePassword();
    assert.match(pw, PW_SHAPE);
    seen.add(pw);
  }
  assert.equal(seen.size, 100);
});

test('only the right password matches the stored hash', async () => {
  const hash = await lock.hashPassword('Abcd-Efgh-2345');
  assert.ok(lock.isValidHash(hash));
  assert.ok(!hash.includes('Abcd'), 'the hash does not contain the password');
  assert.equal(await lock.verifyPassword('Abcd-Efgh-2345', hash), true);
  assert.equal(await lock.verifyPassword('abcd-efgh-2345', hash), false);
  assert.equal(await lock.verifyPassword('', hash), false);
  assert.equal(lock.isValidHash('scrypt$broken'), false);
  assert.equal(lock.isValidHash(''), false);
});

test('an unlock lasts a day (24 hours), so the password is typed about once a day', async () => {
  let now = 1_000_000;
  const hash = await lock.hashPassword('right-pass');
  const l = lock.createLock({ hash, now: () => now });
  assert.equal(l.isUnlocked('u1'), false);
  assert.equal((await l.tryUnlock('u1', 'right-pass')).ok, true);
  assert.equal(l.isUnlocked('u1'), true);
  assert.equal(l.isUnlocked('u2'), false, 'each person unlocks for themself');
  now += 23 * 3600e3 + 59 * 60e3;
  assert.equal(l.isUnlocked('u1'), true, 'still open after 23 h 59 min');
  now += 2 * 60e3;
  assert.equal(l.isUnlocked('u1'), false, 'asks again after 24 hours');
  l.lockNow('u1');
  assert.equal(l.isUnlocked('u1'), false);
});

test('5 wrong tries lock the person out for 15 minutes, even with the right password', async () => {
  let now = 5_000_000;
  const hash = await lock.hashPassword('right-pass');
  const l = lock.createLock({ hash, now: () => now });
  for (let i = 1; i <= 4; i++) {
    const r = await l.tryUnlock('u1', 'wrong');
    assert.equal(r.ok, false);
    assert.equal(r.left, 5 - i);
  }
  const fifth = await l.tryUnlock('u1', 'wrong');
  assert.equal(fifth.ok, false);
  assert.ok(fifth.lockedForMs > 14 * 60e3);
  const right = await l.tryUnlock('u1', 'right-pass');
  assert.equal(right.ok, false, 'locked out');
  assert.ok(right.lockedForMs > 0);
  assert.equal(l.isUnlocked('u1'), false);
  assert.equal((await l.tryUnlock('u2', 'right-pass')).ok, true, 'other people are not locked out');
  now += 15 * 60e3 + 1;
  assert.equal((await l.tryUnlock('u1', 'right-pass')).ok, true);
});

test('upsertEnv replaces an existing key, adds a missing one and keeps Windows line ends', () => {
  const text = 'DISCORD_TOKEN=abc\r\nADMIN_PASSWORD_HASH=old\r\nOWNER_IDS=1\r\n';
  const a = lock.upsertEnv(text, 'ADMIN_PASSWORD_HASH', 'new');
  assert.equal(a, 'DISCORD_TOKEN=abc\r\nADMIN_PASSWORD_HASH=new\r\nOWNER_IDS=1\r\n');
  const b = lock.upsertEnv(text, 'DATA_KEY', 'k');
  assert.equal(b, 'DISCORD_TOKEN=abc\r\nADMIN_PASSWORD_HASH=old\r\nOWNER_IDS=1\r\nDATA_KEY=k\r\n');
  assert.equal(lock.upsertEnv('A=1', 'B', '2'), 'A=1\nB=2\n');
  assert.equal(lock.upsertEnv('', 'B', '2'), 'B=2\n');
  assert.equal(lock.envHas(text, 'ADMIN_PASSWORD_HASH'), true);
  assert.equal(lock.envHas(text, 'DATA_KEY'), false);
  assert.equal(lock.envHas('DATA_KEY=\n', 'DATA_KEY'), false, 'an empty value counts as missing');
});

test('setup keeps an existing DATA_KEY and only makes a password when asked or missing', async () => {
  const setup = require('../tools/setup-security.js');
  const first = await setup.plan('DISCORD_TOKEN=abc\n', { newPassword: false });
  assert.ok(first.addedKey && first.password);
  assert.match(first.text, /^DATA_KEY=.+$/m);
  assert.match(first.text, /^ADMIN_PASSWORD_HASH=scrypt\$.+$/m);
  const key = first.text.match(/^DATA_KEY=(.+)$/m)[1];
  const again = await setup.plan(first.text, { newPassword: false });
  assert.equal(again.addedKey, false);
  assert.equal(again.password, null, 'no new password unless asked');
  assert.equal(again.text, first.text);
  const changed = await setup.plan(first.text, { newPassword: true });
  assert.equal(changed.text.match(/^DATA_KEY=(.+)$/m)[1], key, 'DATA_KEY is never replaced');
  assert.ok(changed.password && changed.password !== first.password);
  assert.equal(await lock.verifyPassword(changed.password, changed.text.match(/^ADMIN_PASSWORD_HASH=(.+)$/m)[1]), true);
});

test('setup never makes a new DATA_KEY when the shop data is already sealed (lost or broken .env)', async () => {
  const setup = require('../tools/setup-security.js');
  const sealed = { dataSealed: true };
  await assert.rejects(setup.plan('DISCORD_TOKEN=abc\n', sealed), /KEY_LOST/);
  await assert.rejects(setup.plan('DISCORD_TOKEN=abc\nDATA_KEY=\n', sealed), /KEY_LOST/, 'an empty key counts as missing');
  await assert.rejects(setup.plan('DISCORD_TOKEN=abc\nDATA_KEY=abc123\n', sealed), /KEY_BAD/, 'a wrong-length key is not kept');
  // no sealed data yet: a broken key is simply replaced
  const fresh = await setup.plan('DISCORD_TOKEN=abc\nDATA_KEY=abc123\n', { dataSealed: false });
  assert.equal(fresh.addedKey, true);
  assert.equal(Buffer.from(fresh.text.match(/^DATA_KEY=(.+)$/m)[1], 'base64').length, 32);
  assert.equal((fresh.text.match(/^DATA_KEY=/gm) || []).length, 1, 'one DATA_KEY line');
});

test('setup knows whether the shop data folder already holds sealed files', () => {
  const setup = require('../tools/setup-security.js');
  const vault = require('../src/vault.js');
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'mv-setupdata-'));
  assert.equal(setup.hasSealedData(d), false, 'empty folder');
  assert.equal(setup.hasSealedData(path.join(d, 'nope')), false, 'missing folder');
  fs.writeFileSync(path.join(d, 'database.json'), '{"wallets":{},"ledger":[]}', 'utf8');
  assert.equal(setup.hasSealedData(d), false, 'old plain file');
  fs.mkdirSync(path.join(d, 'backups'));
  fs.writeFileSync(path.join(d, 'backups', 'database-20261208-120000-hourly.sealed'), 'x', 'utf8');
  assert.equal(setup.hasSealedData(d), true, 'a sealed snapshot');
  fs.rmSync(path.join(d, 'backups'), { recursive: true });
  fs.writeFileSync(path.join(d, 'database.json'), vault.seal('{"wallets":{}}'), 'utf8');
  assert.equal(setup.hasSealedData(d), true, 'sealed data file');
});

test('setup leaves no .env.tmp (token and key) behind when writing .env fails', () => {
  const setup = require('../tools/setup-security.js');
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'mv-envwrite-'));
  const envPath = path.join(d, '.env');
  fs.mkdirSync(envPath); // a folder where .env should be: the final rename fails
  assert.throws(() => setup.writeEnvAtomic(envPath, 'DISCORD_TOKEN=secret\n'));
  assert.equal(fs.existsSync(envPath + '.tmp'), false);
  const ok = path.join(d, 'ok.env');
  setup.writeEnvAtomic(ok, 'A=1\n');
  assert.equal(fs.readFileSync(ok, 'utf8'), 'A=1\n');
});
