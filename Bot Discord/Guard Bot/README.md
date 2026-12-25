# Moonveil Guard — server protection bot (separate from the shop bot and Sane)

Thai version: [README.th.md](README.th.md)

This bot only protects the server. It has nothing to do with selling, and it does not change Sane's code.
It uses its own token, separate from the Moonveil bunny shop bot and Sane.

What it does
- **Anti-nuke**: counts channel deletions, role deletions, kicks, bans and webhook creations per person. At the limit, it removes all their roles and bans them at once.
- **Bot Guard**: a bot that joins and is not on the whitelist is kicked at once.
- **Privilege Guard**: if someone untrusted gives a role or a member dangerous permissions, the bot takes the permissions back or removes that role at once.
- **Anti-spam**: message floods, @everyone / mass mentions, invites to other servers, scam links.
- **/guard**: status, whitelist and language (server owner only, password first).
- Every incident and punishment goes to the log channel and to the `logs/` folder.
- **Language**: Discord messages are in English by default. Each server can switch to Thai with `/guard language`. The console and the `logs/` files are always English.

---

## 1. Set up in the Discord Developer Portal

1. Create a new application (separate from the shop bot and Sane).
2. On the **Bot** page
   - **Reset Token**, then copy it into `DISCORD_BOT_TOKEN` (never share it)
   - **Public Bot**: off
   - **Privileged Gateway Intents**: turn on **Server Members Intent** and **Message Content Intent**
     (both are needed, or the bot cannot log in)
3. On **General Information**, copy the **Application ID** into the invite link (in place of `APPLICATION_ID`). It does not go in .env.
   `https://discord.com/oauth2/authorize?client_id=APPLICATION_ID&permissions=1099780091014&scope=bot+applications.commands`

Permissions it gets (value 1099780091014): View Channels, Send Messages, Embed Links, Manage Messages, Kick Members, Ban Members, Manage Roles, Moderate Members, View Audit Log.
**No Administrator**: if the token leaked, an attacker would get full power over the server.

After inviting the bot, move **the bot's role** above the roles it must be able to remove.
The bot cannot manage roles at or above its own, and cannot punish the server owner.

---

## 2. Set up `.env` (add the token, then run `npm run setup`)

Create a `.env` file in the bot folder and fill in:

| Variable | What to put |
|---|---|
| `DISCORD_BOT_TOKEN` | The Guard bot token (**required**) |
| `ADMIN_PASSWORD_HASH` | **Do not type it yourself.** Run `npm run setup` and the script adds it (only the hash, not the password itself) |
| `GUILD_ID` | Not needed. Empty = Guard protects every server it is invited to. Set it only to lock Guard to one server |
| `WHITELIST_IDS` | Not needed. Use `/guard whitelist-add` in Discord instead |

The old `CLIENT_ID` is no longer used (the bot registers its own commands). `GUARD_LOG_CHANNEL_ID` is still read if you set it before, but setting the channel in Discord is better.

---

## 3. Install and run

Needs Node.js 18.17 or newer.

```powershell
npm install
```
```powershell
npm run setup
```
```powershell
npm start
```

`npm run setup` is needed once, the first time. It makes a random owner password (24 characters) and **shows it on screen once**. Write it down somewhere safe.
- This is not the shop bot password. Without a password the bot still protects the server, but `/guard` does not work (it says to run `npm run setup`), and the log channel gets a warning when the bot starts.
- Updating from a version before 1.2: run `npm run setup` once, then restart the bot.
- Forgot the password, or think it leaked: `npm run setup -- --new-password`, then restart the bot.

- No deploy step: `/guard` appears by itself when the bot comes online and when it is invited to a new server.
- If `data/whitelist.json` or `data/settings.json` is damaged, the bot stops at once (settings are never lost in silence).

---

## 4. Set up in Discord (server owner only)

Do these in order once the bot is online.

1. Create a channel only admins can see, for example `guard-log`, then type `/guard log-channel channel:#guard-log`. The bot posts a test message there.
2. **Before inviting the shop bot**, type `/guard whitelist-add user:` and pick the shop bot (if it is already in the server, do it now).
3. `/guard status` to check the log channel and the whitelist.
4. For Thai replies and alerts: `/guard language language:ไทย` (the default is English).

| Command | What it does |
|---|---|
| `/guard log-channel channel:` | Choose Guard's alert channel |
| `/guard status` | Log channel, whitelist size, language and limits |
| `/guard whitelist-add user:` | Add a user or bot to the whitelist |
| `/guard whitelist-remove user:` | Remove one from the whitelist |
| `/guard whitelist-list` | Show the whitelist |
| `/guard language language:` | The language Guard uses for replies and alerts in this server (English / ไทย) |

The server owner does not need to be on the whitelist: the owner is always exempt.
If your Discord is in Thai, the command descriptions show in Thai; the command names stay the same.

**Password:** the first time you type `/guard`, the bot opens a pop-up for the password. With the right password `/guard` works for 30 minutes (type your command again).
Every wrong try is reported in the log channel; 5 wrong tries lock it for 15 minutes. Someone who steals the owner account still cannot whitelist their own bot without the password.
Without a log channel, the bot still protects the server, but writes only to the `logs/` files.

---

## 5. Limits (change them in `config/guard.js`)

| Setting | Default | Meaning |
|---|---|---|
| `nuke.windowMs` | 10 seconds | The window in which destructive actions are counted |
| `nuke.perCategoryLimit` | 3 | 3 or more of one kind is punished |
| `nuke.totalLimit` | 5 | 5 or more of all kinds together is punished |
| `spam.floodLimit` | 6 messages in 5 seconds | Message flood |
| `spam.mentionLimit` | 6 people | Mentions in one message |
| `spam.timeoutMs` | 10 minutes | How long a spammer is timed out |
| `blockedDomains` | empty | Domains known to be harmful (add your own) |

---

## 6. Scope and limits

- **Never punished:** the server owner, the Guard bot itself, and the whitelist (exempt from the destructive-action punishment and the bot kick).
- **Admins are not exempt** from anti-spam (scam links, mass @everyone), so a stolen admin account cannot spam unnoticed.
- **The audit log can lag:** the bot retries up to 3 times. If it cannot find who did it, it does not punish, but sends an alert for admins to check.
- **Scam links** are found with a heuristic (domains that copy discord/steam/nitro/roblox). It can miss some or catch the wrong one now and then.
- **No** lockdown and no backup/restore in v1.
- Protects every server it is invited to (lock it to one with `GUILD_ID`). Log channel and language are per server; the whitelist is shared by all servers.
- **Always test on a test server first.** Never test anti-nuke on the real server: it bans real people.
- Audit-log reasons (kick, ban, role changes) are always in English.

### Working next to Sane
Sane keeps running as before. If both bots are in the same server, both may punish the same incident.
Decide yourself whether to turn off the overlapping features on one side (this project does not change Sane).
If Sane or another bot often creates or deletes channels, add that bot's ID to the whitelist too.

---

## 7. Test checklist (on a test server)

- [ ] `/guard log-channel` posts a test message in that channel
- [ ] `/guard status` works only for the owner; others are told they have no permission
- [ ] `/guard language language:ไทย` makes replies and alerts Thai; `language:English` switches back
- [ ] The first `/guard` shows the password pop-up; a wrong password alerts the log channel; the right one unlocks the commands
- [ ] Inviting a bot not on the whitelist gets it kicked, with an alert in the log channel
- [ ] The shop bot is on the whitelist and creates and deletes ticket channels without punishment
- [ ] A tester who is not the owner deletes more than 3 channels within 10 seconds and loses their roles and is banned (test accounts only)
- [ ] A tester gives a role Administrator; the permission is reverted with an alert
- [ ] A tester sends 6 messages in 5 seconds; they are deleted and the tester is timed out
- [ ] A `discord-nitro-gift.ru` link is deleted
- [ ] An invite to another server is deleted; an invite to this server stays
- [ ] The `logs/` files contain no token

---

## 8. Folder layout

```
index.js                 entry point: loads the whitelist, hooks modules to events, logs in
config/
  env.js                 reads .env
  guard.js               every limit
modules/
  antiNuke.js            counts destructive actions and punishes
  botGuard.js            kicks unknown bots, reverts dangerous permissions
  antiSpam.js            floods, mentions, links
  commands.js            the /guard command (asks for the password first)
locales/
  en.json, th.json       every Guard message (English / Thai)
services/
  auditLog.js            finds who did it from the audit log
  alerts.js              sends reports to the log channel
utils/
  whitelist.js           keeps the whitelist in data/whitelist.json
  settings.js            settings made in Discord (log channel, language) in data/settings.json
  i18n.js                picks messages in the server's language
  trust.js               decides who is exempt
  links.js               checks links (pure functions)
  permissions.js         finds dangerous permissions (pure functions)
  slidingWindow.js       counts events within a time window
  logger.js              logs to a daily file (hides the token)
  adminLock.js           owner password: hash, 30-minute unlock, lock after 5 wrong tries
tools/
  set-password.js        npm run setup: makes a random password and puts its hash in .env
tests/                   tests for pure functions, whitelist, password and language
```
