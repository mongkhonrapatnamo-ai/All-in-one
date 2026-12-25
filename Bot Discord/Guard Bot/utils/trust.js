// utils/trust.js
// Who Guard never punishes: the server owner, the bot itself, and the whitelist
// Note: the whitelist only skips the destructive-action punishment and the bot check.
// It does not skip anti-spam (scam links / mass @everyone), so a stolen admin account cannot spam unnoticed
function isTrusted(userId, guild, client, whitelist) {
  return userId === guild.ownerId || userId === client.user.id || whitelist.has(userId);
}

module.exports = { isTrusted };
