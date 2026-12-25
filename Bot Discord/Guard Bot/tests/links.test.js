// tests/links.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const { extractInviteCodes, findSuspiciousHosts, isOfficialHost } = require('../utils/links');

test('finds invite codes in a message, without duplicates', () => {
  const codes = extractInviteCodes('join discord.gg/abc-123 and https://discord.com/invite/XyZ also discord.gg/abc-123');
  assert.deepEqual(codes.sort(), ['XyZ', 'abc-123']);
});

test('a normal message has no invite codes', () => {
  assert.deepEqual(extractInviteCodes('hello there https://example.com'), []);
});

test('official domains are not suspicious', () => {
  assert.deepEqual(findSuspiciousHosts('https://discord.com/channels/1/2'), []);
  assert.deepEqual(findSuspiciousHosts('https://steamcommunity.com/id/someone'), []);
  assert.deepEqual(findSuspiciousHosts('https://cdn.discord.com/attachments/x'), []);
});

test('domains that copy a brand are caught', () => {
  assert.deepEqual(findSuspiciousHosts('free nitro https://discord-nitro-gift.ru/claim'), ['discord-nitro-gift.ru']);
  assert.deepEqual(findSuspiciousHosts('https://steamcornmunity.ru/login'), ['steamcornmunity.ru']);
});

test('a domain that starts with an official name but is not official is caught', () => {
  assert.equal(isOfficialHost('discord.com.evil.ru'), false);
  assert.deepEqual(findSuspiciousHosts('https://discord.com.evil.ru/x'), ['discord.com.evil.ru']);
});

test('a message without links gives nothing', () => {
  assert.deepEqual(findSuspiciousHosts('no links here'), []);
});
