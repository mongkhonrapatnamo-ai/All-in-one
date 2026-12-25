// config/env.js
// Reads settings from the .env file
// DISCORD_BOT_TOKEN is required. ADMIN_PASSWORD_HASH (made by npm run setup) is for /guard:
// without it the bot still starts and protects the server; only /guard stays off until it is set
require('dotenv').config();
const { isValidHash } = require('../utils/adminLock');

const REQUIRED_KEYS = ['DISCORD_BOT_TOKEN'];

function parseIdList(value) {
  return String(value || '')
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean);
}

const env = {
  DISCORD_BOT_TOKEN: process.env.DISCORD_BOT_TOKEN || '',
  // optional: set it to protect only this server; empty = every server the bot is in
  GUILD_ID: process.env.GUILD_ID || '',
  // optional (older setup): the log channel, if not set with /guard log-channel
  GUARD_LOG_CHANNEL_ID: process.env.GUARD_LOG_CHANNEL_ID || '',
  WHITELIST_IDS: parseIdList(process.env.WHITELIST_IDS),
  // the owner password for /guard, stored as a hash only
  ADMIN_PASSWORD_HASH: String(process.env.ADMIN_PASSWORD_HASH || '').trim(),
};

/** checks the required values are there; throws with the names of the missing ones */
function validateEnv() {
  const missing = REQUIRED_KEYS.filter((key) => !String(env[key]).trim());
  if (missing.length > 0) {
    throw new Error(`Missing in the .env file: ${missing.join(', ')}`);
  }
}

/** the owner password for /guard: null = ready, 'missing' = not set yet, 'invalid' = the value in .env is broken */
function passwordProblem() {
  if (!env.ADMIN_PASSWORD_HASH) return 'missing';
  return isValidHash(env.ADMIN_PASSWORD_HASH) ? null : 'invalid';
}

module.exports = { env, validateEnv, passwordProblem, parseIdList };
