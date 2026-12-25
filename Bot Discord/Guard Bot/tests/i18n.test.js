// tests/i18n.test.js
// Guard speaks English by default. A server owner can switch that server to Thai with /guard language.
// Every message lives in locales/en.json and locales/th.json; the code itself has no Thai.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const path = require('path');
const { t } = require('../utils/i18n');
const en = require('../locales/en.json');
const th = require('../locales/th.json');

const ROOT = path.join(__dirname, '..');
const THAI = /[\u0E00-\u0E7F]/;

function jsFiles(dir) {
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.name === 'node_modules' || e.name.startsWith('.')) continue;
    const p = path.join(dir, e.name);
    if (e.isDirectory()) out.push(...jsFiles(p));
    else if (e.name.endsWith('.js')) out.push(p);
  }
  return out;
}

function memorySettings(initial = {}) {
  const data = { ...initial };
  return {
    get: (id) => ({ ...(data[id] || {}) }),
    set: (id, patch) => { data[id] = { ...(data[id] || {}), ...patch }; return { ...data[id] }; },
  };
}

test('English and Thai have the same message keys, and none is empty', () => {
  assert.deepEqual(Object.keys(th).sort(), Object.keys(en).sort());
  for (const [k, v] of Object.entries(en)) assert.ok(String(v).trim(), `en ${k} is empty`);
  for (const [k, v] of Object.entries(th)) assert.ok(String(v).trim(), `th ${k} is empty`);
});

test('English messages contain no Thai', () => {
  for (const [k, v] of Object.entries(en)) assert.ok(!THAI.test(v), `en ${k} has Thai`);
});

test('no Thai is left in the code: every message lives in locales/', () => {
  const bad = jsFiles(ROOT).filter((f) => THAI.test(fs.readFileSync(f, 'utf8'))).map((f) => path.relative(ROOT, f));
  assert.deepEqual(bad, []);
});

test('every message key the code uses exists', () => {
  const namespaces = new Set(Object.keys(en).map((k) => k.split('.')[0]));
  const used = new Set();
  const call = /\b(?:tr|localized)\(\s*'([\w.-]+)'|\bt\(\s*[\w.']+\s*,\s*'([\w.-]+)'/g;
  const literal = /'([a-z]+(?:\.[\w-]+)+)'/g;
  for (const f of jsFiles(ROOT)) {
    if (f.includes(`${path.sep}tests${path.sep}`)) continue;
    const src = fs.readFileSync(f, 'utf8');
    for (const m of src.matchAll(call)) used.add(m[1] || m[2]);
    for (const m of src.matchAll(literal)) if (namespaces.has(m[1].split('.')[0])) used.add(m[1]);
  }
  assert.ok(used.size >= 40, `found only ${used.size} keys: the scan is broken`);
  assert.deepEqual([...used].filter((k) => !(k in en)), []);
});

test('/guard answers in English by default, and in Thai after /guard language th', async () => {
  const lock = require('../utils/adminLock');
  const { createCommandHandler } = require('../modules/commands');
  const l = lock.createLock({ hash: await lock.hashPassword('right-pass') });
  await l.tryUnlock('owner1', 'right-pass');
  const settings = memorySettings();
  const handler = createCommandHandler({ guildId: null, whitelist: { list: () => [] }, settings, lock: l });
  const guild = { id: 'g1', name: 'test', ownerId: 'owner1' };
  const replies = [];
  const cmd = (user, sub, value) => ({
    guild, user: { id: user }, client: {},
    isChatInputCommand: () => true, isModalSubmit: () => false, commandName: 'guard',
    options: { getSubcommand: () => sub, getString: () => value },
    reply: async (p) => replies.push(p), showModal: async () => replies.push('modal'),
  });
  await handler.handleInteraction(cmd('someone', 'status'));
  assert.equal(replies.pop().content, t('en', 'reply.ownerOnly'));
  await handler.handleInteraction(cmd('owner1', 'language', 'th'));
  assert.equal(settings.get('g1').language, 'th');
  assert.equal(replies.pop().content, t('th', 'reply.languageSet'));
  await handler.handleInteraction(cmd('someone', 'status'));
  assert.equal(replies.pop().content, t('th', 'reply.ownerOnly'));
  await handler.handleInteraction(cmd('owner1', 'language', 'en'));
  assert.equal(settings.get('g1').language, 'en');
  assert.equal(replies.pop().content, t('en', 'reply.languageSet'));
});

test('the password pop-up follows the server language and fits Discord limits', () => {
  const { unlockModal } = require('../modules/commands');
  for (const lang of ['en', 'th']) {
    const json = unlockModal(lang).toJSON();
    assert.equal(json.title, t(lang, 'unlock.title'));
    assert.ok(json.title.length <= 45, `${lang} title is too long`);
    const label = json.components[0].components[0].label;
    assert.equal(label, t(lang, 'unlock.label'));
    assert.ok(label.length <= 45, `${lang} label is too long`);
  }
});

test('/guard has English descriptions with Thai translations, and a language option', () => {
  const { commands } = require('../modules/commands');
  const json = commands()[0].toJSON();
  const all = [json, ...json.options, ...json.options.flatMap((o) => o.options || [])];
  for (const c of all) {
    assert.ok(!THAI.test(c.description), `${c.name}: the base description is English`);
    assert.ok(c.description_localizations && THAI.test(c.description_localizations.th), `${c.name}: has a Thai description`);
    assert.ok(c.description.length <= 100 && c.description_localizations.th.length <= 100, `${c.name}: description too long`);
  }
  const language = json.options.find((o) => o.name === 'language');
  assert.ok(language, 'has /guard language');
  assert.deepEqual(language.options[0].choices.map((c) => c.value), ['en', 'th']);
});

test('alerts: the log channel gets the server language, the log file stays English', async () => {
  const alerts = require('../services/alerts');
  const sent = [];
  const client = { channels: { fetch: async () => ({ send: async (p) => sent.push(p) }) } };
  const lines = [];
  const original = console.log;
  alerts.useSettings(memorySettings({ g1: { logChannelId: 'L1', language: 'th' } }));
  console.log = (line) => lines.push(String(line));
  try {
    await alerts.sendAlert(client, {
      guild: { id: 'g1', name: 'test' },
      text: (tr) => ({ title: tr('alert.online.title'), description: tr('alert.online.desc', { n: 2 }) }),
      level: 'INFO',
    });
  } finally {
    console.log = original;
    alerts.useSettings(null);
  }
  assert.equal(sent[0].embeds[0].data.title, t('th', 'alert.online.title'));
  assert.equal(sent[0].embeds[0].data.description, t('th', 'alert.online.desc', { n: 2 }));
  assert.ok(lines.some((l) => l.includes(t('en', 'alert.online.title'))), 'the log line is English');
  assert.ok(!lines.some((l) => THAI.test(l)), 'no Thai in the log');
});

// The three protections post their alerts in the server's language
function fakeClient() {
  const handlers = {};
  const sent = [];
  const client = {
    user: { id: 'me' },
    on: (event, fn) => { handlers[event] = fn; },
    channels: { fetch: async () => ({ send: async (p) => sent.push(p.embeds[0].data) }) },
    fetchInvite: async () => null,
  };
  return { client, handlers, sent };
}

async function inThai(run) {
  const alerts = require('../services/alerts');
  const original = console.log;
  alerts.useSettings(memorySettings({ g1: { logChannelId: 'L1', language: 'th' } }));
  console.log = () => {};
  try {
    await run();
  } finally {
    console.log = original;
    alerts.useSettings(null);
  }
}

test('anti-spam alert is posted in Thai on a Thai server', async () => {
  const { createAntiSpam } = require('../modules/antiSpam');
  const { client, handlers, sent } = fakeClient();
  createAntiSpam({ client, guildId: null }).register();
  await inThai(() => handlers.messageCreate({
    guild: { id: 'g1', name: 'test' }, author: { id: 'u1', bot: false }, member: null,
    mentions: { everyone: true, users: { size: 0 } }, content: 'hi', createdTimestamp: Date.now(),
    delete: async () => {},
  }));
  assert.equal(sent[0].title, t('th', 'spam.mention.title'));
  assert.equal(sent[0].description, t('th', 'spam.mention.desc', { user: 'u1', who: '@everyone/@here' }));
});

test('anti-nuke alert is posted in Thai on a Thai server', async () => {
  const { createAntiNuke } = require('../modules/antiNuke');
  const { client, handlers, sent } = fakeClient();
  createAntiNuke({ client, guildId: null, whitelist: { has: () => false } }).register();
  const guild = {
    id: 'g1', name: 'test', ownerId: 'owner1',
    fetchAuditLogs: async () => ({ entries: [{ id: 'e1', targetId: 'c1', createdTimestamp: Date.now(), executor: { id: 'bad1' } }] }),
  };
  await inThai(() => handlers.channelDelete({ id: 'c1', name: 'general', guild }));
  assert.equal(sent[0].title, t('th', 'nuke.counted.title'));
  assert.match(sent[0].description, new RegExp(`^${t('th', 'nuke.channelDelete')}`));
  assert.ok(sent[0].description.includes('#general'));
});

test('bot-guard alert is posted in Thai on a Thai server', async () => {
  const { createBotGuard } = require('../modules/botGuard');
  const { client, handlers, sent } = fakeClient();
  createBotGuard({ client, guildId: null, whitelist: { has: () => false } }).register();
  const guild = {
    id: 'g1', name: 'test', ownerId: 'owner1',
    fetchAuditLogs: async () => ({ entries: [{ id: 'e2', targetId: 'b1', createdTimestamp: Date.now(), executor: { id: 'inviter1' } }] }),
  };
  let kickReason = null;
  await inThai(() => handlers.guildMemberAdd({
    id: 'b1', guild, user: { bot: true, tag: 'Spammy#0001' },
    kick: async (reason) => { kickReason = reason; },
  }));
  assert.equal(sent[0].title, t('th', 'bot.title'));
  assert.equal(sent[0].description, t('th', 'bot.desc', { tag: 'Spammy#0001', id: 'b1' }));
  assert.ok(kickReason && !THAI.test(kickReason), 'audit-log reasons are English');
});
