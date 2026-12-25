// The 2.6 upgrade: the old shared settings are filed under the server each room, storefront and role belongs to.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-upgrade-')), 'db.json');
const db = require('../src/db.js');
const { splitLegacy, upgradeGuilds } = require('../src/upgrade.js');

const legacy = () => ({
  brand: 'Moonveil bunny', moneyCap: 5000,
  logChannelId: 'LOG-A', reviewChannelId: 'REV-B', storageChannelId: 'GONE', orderChannelId: null,
  storefront: { channelId: 'FRONT-B', messageId: 'M1', hash: 'h' },
  staffRoles: { RA: ['all'], RB: ['products'], RX: ['sales'] },
  templates: { shop: 'ร้าน' }, panelImages: { shop: { channelId: 'S', messageId: 'P' } },
  payMethods: [{ name: 'KBank' }], emojis: { warn: '⚠️' }
});
const where = { guilds: ['A', 'B'], channelGuild: { 'LOG-A': 'A', 'REV-B': 'B', 'FRONT-B': 'B' }, roleGuild: { RA: 'A', RB: 'B' } };

test('rooms go to the server that owns them', () => {
  const r = splitLegacy(legacy(), where);
  assert.equal(r.guilds.A.logChannelId, 'LOG-A');
  assert.equal(r.guilds.B.reviewChannelId, 'REV-B');
  assert.equal(r.guilds.A.reviewChannelId, undefined);
  assert.equal(r.guilds.B.logChannelId, undefined);
});

test('a room whose channel is gone is dropped and counted', () => {
  const r = splitLegacy(legacy(), where);
  assert.equal(r.guilds.A.storageChannelId, undefined);
  assert.equal(r.guilds.B.storageChannelId, undefined);
  assert.equal(r.dropped, 2, 'the storage room and the unknown role RX');
});

test('the storefront follows its channel and roles follow their server', () => {
  const r = splitLegacy(legacy(), where);
  assert.deepEqual(r.guilds.B.storefront, { channelId: 'FRONT-B', messageId: 'M1', hash: 'h' });
  assert.equal(r.guilds.A.storefront, undefined);
  assert.deepEqual(r.guilds.A.staffRoles, { RA: ['all'] });
  assert.deepEqual(r.guilds.B.staffRoles, { RB: ['products'] });
});

test('texts, banners, emoji and payment methods are copied to every server, as separate copies', () => {
  const r = splitLegacy(legacy(), where);
  for (const id of ['A', 'B']) {
    assert.deepEqual(r.guilds[id].templates, { shop: 'ร้าน' });
    assert.deepEqual(r.guilds[id].payMethods, [{ name: 'KBank' }]);
    assert.deepEqual(r.guilds[id].emojis, { warn: '⚠️' });
    assert.deepEqual(r.guilds[id].panelImages, { shop: { channelId: 'S', messageId: 'P' } });
  }
  r.guilds.A.payMethods.push({ name: 'x' });
  assert.equal(r.guilds.B.payMethods.length, 1);
});

test('main server: the old shop server, else the storefront\'s, else the log room\'s, else the first server', () => {
  assert.equal(splitLegacy({ ...legacy(), shopGuildId: 'A' }, where).mainGuildId, 'A');
  assert.equal(splitLegacy({ ...legacy(), shopGuildId: 'LEFT' }, where).mainGuildId, 'B', 'a server the bot left is not kept');
  assert.equal(splitLegacy(legacy(), where).mainGuildId, 'B');
  assert.equal(splitLegacy({ ...legacy(), storefront: null }, where).mainGuildId, 'A');
  assert.equal(splitLegacy({}, { guilds: ['Z', 'Y'], channelGuild: {}, roleGuild: {} }).mainGuildId, 'Z');
  assert.equal(splitLegacy({}, { guilds: [], channelGuild: {}, roleGuild: {} }).mainGuildId, null);
});

function fakeClient() {
  const channels = { 'LOG-A': { guildId: 'A' }, 'REV-B': { guildId: 'B' }, 'FRONT-B': { guildId: 'B' } };
  const guild = (id, roles) => ({ id, roles: { cache: new Map(roles.map(r => [r, {}])) } });
  return {
    guilds: { cache: new Map([['A', guild('A', ['RA'])], ['B', guild('B', ['RB'])]]) },
    channels: { fetch: async id => { if (!channels[id]) throw new Error('Unknown Channel'); return channels[id]; } }
  };
}

test('upgradeGuilds files the stored settings once, after a snapshot', async () => {
  Object.assign(db.raw().settings, legacy(), { shopGuildId: null });
  assert.equal(db.needsGuildSplit(), true);
  const first = await upgradeGuilds(fakeClient());
  assert.deepEqual(first, { done: true, servers: 2, dropped: 2 });
  assert.equal(db.needsGuildSplit(), false);
  assert.equal(db.mainGuildId(), 'B');
  assert.equal(db.getSettings('A').logChannelId, 'LOG-A');
  assert.equal(db.getSettings('B').reviewChannelId, 'REV-B');
  assert.equal(db.getSettings('A').reviewChannelId, null);
  assert.equal(db.getSettings('Z').payMethods.length, 0, 'a server that joins later starts empty');
  const snaps = fs.readdirSync(path.join(path.dirname(db.DB_PATH), 'backups')).filter(f => /before-upgrade/.test(f));
  assert.equal(snaps.length, 1);
  const again = await upgradeGuilds(fakeClient());
  assert.deepEqual(again, { done: false });
  assert.equal(fs.readdirSync(path.join(path.dirname(db.DB_PATH), 'backups')).filter(f => /before-upgrade/.test(f)).length, 1);
});
