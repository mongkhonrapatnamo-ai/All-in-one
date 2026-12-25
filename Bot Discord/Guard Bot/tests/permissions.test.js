// tests/permissions.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const { PermissionFlagsBits, PermissionsBitField } = require('discord.js');
const { dangerousPermissionNames, addedDangerousPermissions } = require('../utils/permissions');

test('only dangerous permissions are reported', () => {
  const permissions = new PermissionsBitField([PermissionFlagsBits.ManageRoles, PermissionFlagsBits.SendMessages]);
  assert.deepEqual(dangerousPermissionNames(permissions), ['ManageRoles']);
});

test('a safe permission set has no dangerous permissions', () => {
  const permissions = new PermissionsBitField([PermissionFlagsBits.ViewChannel, PermissionFlagsBits.SendMessages]);
  assert.deepEqual(dangerousPermissionNames(permissions), []);
});

test('addedDangerousPermissions returns only newly added permissions', () => {
  const before = new PermissionsBitField([PermissionFlagsBits.BanMembers]);
  const after = new PermissionsBitField([PermissionFlagsBits.BanMembers, PermissionFlagsBits.KickMembers]);
  assert.deepEqual(addedDangerousPermissions(before, after), ['KickMembers']);
  assert.deepEqual(addedDangerousPermissions(after, before), []);
});
