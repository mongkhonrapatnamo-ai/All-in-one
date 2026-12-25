// utils/permissions.js
// Finds dangerous permissions on a role (pure functions, easy to test)
const { PermissionFlagsBits } = require('discord.js');
const guardConfig = require('../config/guard');

/** the names of every dangerous permission in this set */
function dangerousPermissionNames(permissions) {
  return guardConfig.dangerousPermissions.filter((name) => permissions.has(PermissionFlagsBits[name]));
}

/** the dangerous permissions that were "just added" (in the new set, not in the old one) */
function addedDangerousPermissions(oldPermissions, newPermissions) {
  return dangerousPermissionNames(newPermissions).filter((name) => !oldPermissions.has(PermissionFlagsBits[name]));
}

module.exports = { dangerousPermissionNames, addedDangerousPermissions };
