// tests/adminLock.test.js
// Owner password for /guard: a strong random password, only its hash is stored,
// unlocks for 30 minutes, 5 wrong tries lock it for 15 minutes
const test = require('node:test');
const assert = require('node:assert/strict');
const lock = require('../utils/adminLock');
const { t } = require('../utils/i18n');

test('generated passwords are long, easy to read and unique', () => {
  const seen = new Set();
  for (let i = 0; i < 100; i++) {
    const pw = lock.generatePassword();
    assert.match(pw, /^([A-HJ-NP-Za-km-z2-9]{4}-){5}[A-HJ-NP-Za-km-z2-9]{4}$/);
    seen.add(pw);
  }
  assert.equal(seen.size, 100);
});

test('only the right password matches the hash', async () => {
  const hash = await lock.hashPassword('Abcd-Efgh-2345');
  assert.ok(lock.isValidHash(hash));
  assert.equal(await lock.verifyPassword('Abcd-Efgh-2345', hash), true);
  assert.equal(await lock.verifyPassword('abcd-efgh-2345', hash), false);
  assert.equal(lock.isValidHash('abc'), false);
});

test('unlocks for 30 minutes, and 5 wrong tries lock for 15 minutes', async () => {
  let now = 1_000_000;
  const hash = await lock.hashPassword('right-pass');
  const l = lock.createLock({ hash, now: () => now });
  assert.equal((await l.tryUnlock('u1', 'right-pass')).ok, true);
  now += 31 * 60e3;
  assert.equal(l.isUnlocked('u1'), false);
  for (let i = 0; i < 5; i++) await l.tryUnlock('u1', 'wrong');
  assert.equal((await l.tryUnlock('u1', 'right-pass')).ok, false);
  now += 15 * 60e3 + 1;
  assert.equal((await l.tryUnlock('u1', 'right-pass')).ok, true);
});

test('set-password writes the hash to .env and changes it only when asked', async () => {
  const tool = require('../tools/set-password');
  const first = await tool.plan('DISCORD_BOT_TOKEN=abc\r\n', { newPassword: false });
  assert.ok(first.password);
  assert.match(first.text, /^ADMIN_PASSWORD_HASH=scrypt\$.+\r$/m);
  assert.ok(first.text.startsWith('DISCORD_BOT_TOKEN=abc\r\n'));
  const again = await tool.plan(first.text, { newPassword: false });
  assert.equal(again.password, null);
  assert.equal(again.text, first.text);
  const changed = await tool.plan(first.text, { newPassword: true });
  assert.ok(changed.password && changed.password !== first.password);
  assert.equal(await lock.verifyPassword(changed.password, changed.text.match(/^ADMIN_PASSWORD_HASH=(.+?)\r?$/m)[1]), true);
});

test('wrong password: the owner is answered first, then the alert goes out (a slow log channel cannot break Discord\'s 3 seconds)', async () => {
  const alerts = require('../services/alerts');
  const { createCommandHandler } = require('../modules/commands');
  const l = lock.createLock({ hash: await lock.hashPassword('right-pass') });
  let release;
  const slowLog = new Promise((r) => { release = r; });
  let alerted = false;
  const client = { channels: { fetch: async () => { await slowLog; return { send: async () => { alerted = true; } }; } } };
  const handler = createCommandHandler({
    guildId: null, whitelist: { list: () => [] }, settings: { get: () => ({}), set: () => {} }, lock: l,
  });
  const replies = [];
  alerts.useSettings({ get: () => ({ logChannelId: 'LOG1' }) });
  try {
    const done = handler.handleInteraction({
      guild: { id: 'g1', name: 'test', ownerId: 'owner1' }, user: { id: 'owner1' }, client,
      isChatInputCommand: () => false, isModalSubmit: () => true, customId: 'guard:unlock',
      fields: { getTextInputValue: () => 'wrong' }, reply: async (p) => replies.push(p),
    });
    for (let n = 0; n < 100 && !replies.length; n++) await new Promise((r) => setTimeout(r, 20));
    assert.equal(replies.length, 1, 'the owner is answered while the log room is still slow');
    assert.equal(replies[0].content, t('en', 'reply.wrongPassword', { left: 4 }));
    release();
    await done;
    assert.equal(alerted, true, 'the alert still goes out');
  } finally {
    release();
    alerts.useSettings(null);
  }
});

test('a failed .env write leaves no .env.tmp (it holds the token) behind', () => {
  const fs = require('fs');
  const os = require('os');
  const path = require('path');
  const tool = require('../tools/set-password');
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'guard-envwrite-'));
  const envPath = path.join(d, '.env');
  fs.mkdirSync(envPath); // a folder named .env is in the way, so the rename fails
  assert.throws(() => tool.writeEnvAtomic(envPath, 'DISCORD_BOT_TOKEN=secret\n'));
  assert.equal(fs.existsSync(envPath + '.tmp'), false);
  const ok = path.join(d, 'ok.env');
  tool.writeEnvAtomic(ok, 'A=1\n');
  assert.equal(fs.readFileSync(ok, 'utf8'), 'A=1\n');
});

test('without a password the bot still starts and protects (passwordProblem says missing or invalid)', () => {
  const keys = ['DISCORD_BOT_TOKEN', 'ADMIN_PASSWORD_HASH'];
  const saved = Object.fromEntries(keys.map((k) => [k, process.env[k]]));
  const load = () => {
    delete require.cache[require.resolve('../config/env')];
    return require('../config/env');
  };
  try {
    process.env.DISCORD_BOT_TOKEN = 'x';
    process.env.ADMIN_PASSWORD_HASH = '';
    let e = load();
    assert.doesNotThrow(() => e.validateEnv());
    assert.equal(e.passwordProblem(), 'missing');
    process.env.ADMIN_PASSWORD_HASH = 'not-a-hash';
    e = load();
    assert.doesNotThrow(() => e.validateEnv());
    assert.equal(e.passwordProblem(), 'invalid');
    process.env.DISCORD_BOT_TOKEN = '';
    assert.throws(() => load().validateEnv(), /DISCORD_BOT_TOKEN/, 'token is still required');
  } finally {
    for (const k of keys) {
      if (saved[k] === undefined) delete process.env[k];
      else process.env[k] = saved[k];
    }
    delete require.cache[require.resolve('../config/env')];
  }
});

test('without a password, /guard does nothing and says to run npm run setup', async () => {
  const { createCommandHandler } = require('../modules/commands');
  const whitelist = { list: () => [], add: () => { throw new Error('must not run'); }, remove: () => { throw new Error('must not run'); } };
  const handler = createCommandHandler({ guildId: null, whitelist, settings: { get: () => ({}), set: () => {} }, lock: null });
  const calls = [];
  const base = (extra) => ({
    guild: { id: 'g1', name: 'test', ownerId: 'owner1' }, user: { id: 'owner1' }, client: {},
    isChatInputCommand: () => false, isModalSubmit: () => false,
    reply: async (p) => calls.push(['reply', p]), showModal: async () => calls.push(['modal']),
    ...extra,
  });
  await handler.handleInteraction(base({
    isChatInputCommand: () => true, commandName: 'guard',
    options: { getSubcommand: () => 'whitelist-add', getUser: () => ({ id: 'evil' }) },
  }));
  const r = calls.pop();
  assert.equal(r[0], 'reply');
  assert.match(r[1].content, /npm run setup/);
  await handler.handleInteraction(base({ isModalSubmit: () => true, customId: 'guard:unlock', fields: { getTextInputValue: () => 'x' } }));
  assert.match(calls.pop()[1].content, /npm run setup/);
});

test('/guard needs the password first: locked shows the pop-up, the right password unlocks, a wrong one warns', async () => {
  const { createCommandHandler } = require('../modules/commands');
  const hash = await lock.hashPassword('right-pass');
  const l = lock.createLock({ hash });
  const settings = { get: () => ({}), set: () => {} };
  const whitelist = { list: () => [], add: () => true, remove: () => true };
  const handler = createCommandHandler({ guildId: null, whitelist, settings, lock: l });
  const guild = { id: 'g1', name: 'test', ownerId: 'owner1' };
  const calls = [];
  const base = (extra) => ({
    guild, user: { id: 'owner1' }, client: { channels: { fetch: async () => { throw new Error('no channel'); } } },
    isChatInputCommand: () => false, isModalSubmit: () => false,
    reply: async (p) => calls.push(['reply', p]), showModal: async (m) => calls.push(['modal', m.toJSON().custom_id]),
    ...extra,
  });
  const status = base({ isChatInputCommand: () => true, commandName: 'guard', options: { getSubcommand: () => 'status' } });
  await handler.handleInteraction(status);
  assert.deepEqual(calls.pop(), ['modal', 'guard:unlock'], 'locked: asks for the password');
  const submit = (pw) => base({ isModalSubmit: () => true, customId: 'guard:unlock', fields: { getTextInputValue: () => pw } });
  await handler.handleInteraction(submit('wrong'));
  assert.equal(calls.pop()[1].content, t('en', 'reply.wrongPassword', { left: 4 }));
  await handler.handleInteraction(submit('right-pass'));
  assert.equal(calls.pop()[1].content, t('en', 'reply.unlocked', { min: 30 }));
  await handler.handleInteraction(status);
  const last = calls.pop();
  assert.equal(last[0], 'reply');
  assert.ok(last[1].embeds, 'unlocked: the command runs');
  // someone who is not the owner never gets the pop-up
  const other = base({ user: { id: 'x' }, isChatInputCommand: () => true, commandName: 'guard', options: { getSubcommand: () => 'status' } });
  await handler.handleInteraction(other);
  assert.equal(calls.pop()[1].content, t('en', 'reply.ownerOnly'));
});
