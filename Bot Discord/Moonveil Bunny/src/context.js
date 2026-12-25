// The Discord server the bot is working for right now. The router runs every click inside run(serverId, ...),
// and background jobs (logs, reviews, the storefront timer) run inside the server their record belongs to.
// db.getSettings() and the texts read it, so each server only ever sees its own rooms, texts and roles.
const { AsyncLocalStorage } = require('node:async_hooks');

const store = new AsyncLocalStorage();

function run(guildId, fn) {
  return store.run({ guildId: guildId || null }, fn);
}

function guildId() {
  const s = store.getStore();
  return (s && s.guildId) || null;
}

module.exports = { run, guildId };
