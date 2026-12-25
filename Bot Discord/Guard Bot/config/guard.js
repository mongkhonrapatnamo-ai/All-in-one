// config/guard.js
// All of Guard's limits. Change them here without touching the rest of the code.
// After a change, always try it on a test server first.

const MINUTE = 60 * 1000;

module.exports = {
  nuke: {
    // destructive actions per person are counted within this window
    windowMs: 10 * 1000,
    // how many of one kind before punishing (3 = "3 or more within 10 seconds")
    perCategoryLimit: 3,
    // how many of all kinds together before punishing
    totalLimit: 5,
    // audit log entries older than this are not matched
    auditMaxAgeMs: 15 * 1000,
    // the audit log can lag behind the event, so retry this many times, this far apart
    auditAttempts: 3,
    auditRetryDelayMs: 700,
  },

  // do not punish the same person again within this time
  punishCooldownMs: 1 * MINUTE,

  spam: {
    // floodLimit messages within this window counts as a flood
    floodWindowMs: 5 * 1000,
    floodLimit: 6,
    // one message that mentions this many people or more counts as spam
    mentionLimit: 6,
    // how long a spammer is timed out
    timeoutMs: 10 * MINUTE,
  },

  // official domains that are never treated as scam links (subdomains included)
  officialDomains: [
    'discord.com',
    'discord.gg',
    'discord.media',
    'discord.gift',
    'discord.new',
    'discordapp.com',
    'discordapp.net',
    'steampowered.com',
    'steamcommunity.com',
    'steamstatic.com',
    'roblox.com',
    'rbxcdn.com',
  ],

  // words that, in a domain that is not official, mean it copies a brand
  brandTokens: ['discord', 'steam', 'nitro', 'roblox'],

  // domains known to be harmful (add your own as you find them)
  blockedDomains: [],

  // dangerous permissions: if someone untrusted adds them to a role or a member, they are taken back at once
  dangerousPermissions: [
    'Administrator',
    'ManageGuild',
    'ManageRoles',
    'BanMembers',
    'KickMembers',
    'ManageWebhooks',
  ],
};
