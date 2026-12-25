# Per-server settings and control panel — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Each Discord server keeps its own rooms, texts, banners, payment methods, emoji and role permissions; staff edit all of it from a button/pop-up control panel; `/สร้างห้องร้าน` also makes a bot-command room.

**Architecture:** An `AsyncLocalStorage` context (`src/context.js`) carries the current server id. `db.getSettings()` merges shop-wide settings with that server's block in `data.guilds`; `I.t()` checks that server's text overrides first. The router and every background job set the context. A one-time upgrade files the old shared settings under the right servers. The panel (`src/features/panel.js`) is a set of `cp:*` buttons, menus and pop-ups calling the same core functions the slash commands use.

**Tech Stack:** Node ≥ 20 (CommonJS), discord.js 14.28.1 (LabelBuilder, FileUploadBuilder, ChannelSelect/RoleSelect/StringSelect), `node:test`.

**Spec:** `docs/superpowers/specs/2026-12-08-per-server-control-panel-design.md`

## Global Constraints

- Not a git repository: no commit steps. Progress ledger: `C:\Users\Admin\AppData\Local\Temp\claude\s\113826407750\scratchpad\progress-panel.md`.
- Never read or print `.env`; never require `src/db.js` against real data; tests set `MOONVEIL_DB_PATH` to a temp file first (pattern: top of `tests/storefront.test.js`). Never print `data/database.json`.
- Every new test file is added to the `test` script in `package.json`. `npm test` must stay fully green.
- Every new user-facing string goes in both `locales/th.json` and `locales/en.json` (tool: `node C:/Users/Admin/AppData/Local/Temp/claude/s/113826407750/scratchpad/setkeys.js . <keys.json>`, keys.json = `{key:[th,en]}`). Never write `'\n'` in JS through a heredoc; use the Edit tool.
- Per-server keys (exact): `logChannelId, systemLogChannelId, storageChannelId, backupChannelId, reviewChannelId, orderChannelId, commandChannelId, storefront, templates, texts, panelImages, payMethods, emojis, staffRoles`. Everything else in settings is shop-wide; `shopGuildId` = main server.
- Not editable text prefixes: `perm.`, `lock.`, `sys.`, `presence.`, `tpl.def.`.
- Text length caps: smallest of 45, 80, 100, 256, 1024, 2000, 4000 that is ≥ the longest default (th/en).
- All new component ids start with `cp:` and are staff ids. Customer ids unchanged.
- Version 2.6.0. Bot is not restarted by these tasks.

## Review Focus

1. A background job (storefront timer, syslog pump, daily backup, review repost, voucher recovery, post refresh, queue post) runs without a server context: it must use the right server (its record's server, else main) and never throw `NO_GUILD`.
2. The bot is no longer in the main server, or no main server is set: `OWNER_IDS` still works, the current server's crown holder counts only as the fallback, backups answer "no backup room" instead of failing.
3. An edited text longer than its slot or with an unknown `{name}`: the message still sends (cap enforced on save; unknown names are left as typed and flagged).
4. Upgrade where a stored channel was deleted or the bot lost access: that one setting is dropped, the rest moves; the upgrade happens once (flag saved in the same write) and a snapshot exists before it.
5. A DM purchase from a customer whose server has no log room: the purchase completes and the log is skipped.

---

### Task 1: Server context and per-server settings store

**Files:**
- Create: `src/context.js`
- Modify: `src/db.js` (emptyData, normalize, getSettings, updateSettings, createRequest, placeOrder, exports)
- Test: `tests/guilds.test.js`

**Interfaces:**
- Produces: `context.run(guildId, fn) → fn()`, `context.guildId() → string|null`.
- Produces: `db.GUILD_KEYS: string[]`, `db.guildDefaults() → object`, `db.mainGuildId() → string|null`, `db.guildIds() → string[]`, `db.getSettings(gid = context.guildId() || mainGuildId())`, `db.updateSettings(patch, gid = same)` (throws `Error('NO_GUILD')` when the patch has a per-server key and there is no server), `db.textOverride(gid, slot) → string|undefined` (no copying), `db.needsGuildSplit() → boolean`, `db.applyGuildSplit({ guilds, mainGuildId })`.
- `createRequest` and `placeOrder` store `guildId: fields.guildId ?? context.guildId() ?? null`.

- [ ] **Step 1: Write the failing tests** in `tests/guilds.test.js`:
  - `two servers keep separate rooms`: inside `run('A')` set `logChannelId:'1'`, inside `run('B')` set `'2'`; `getSettings('A').logChannelId === '1'`, `getSettings('B').logChannelId === '2'`.
  - `shop-wide keys are shared`: `updateSettings({ moneyCap: 777 }, 'A')` → `getSettings('B').moneyCap === 777`.
  - `context survives await and timers`: `run('A', async () => { await new Promise(r => setTimeout(r, 5)); return context.guildId(); })` resolves `'A'`.
  - `no server means main server`: after `applyGuildSplit({ guilds: { M: {} }, mainGuildId: 'M' })`, `updateSettings({ payMethods: [{name:'x'}] })` outside any context lands in `getSettings('M')`.
  - `per-server write without any server throws NO_GUILD` (fresh data, no main).
  - `a new server starts empty`: `getSettings('NEW')` has `logChannelId === null`, `templates` `{}`, `payMethods` `[]`.
  - `requests and orders remember their server`: `run('A', () => db.createRequest({ userId:'u' })).guildId === 'A'`.
  - `legacy keys left in settings never leak`: data whose `settings.logChannelId = '9'` and `applyGuildSplit` done → `getSettings('A').logChannelId === null`.
- [ ] **Step 2: Run** `node --env-file=tests/test.env --test tests/guilds.test.js` — Expected: FAIL (`Cannot find module '../src/context.js'`).
- [ ] **Step 3: Implement.** `context.js` uses `AsyncLocalStorage` from `node:async_hooks`. In `db.js`: `data.guilds` object (normalized: each guild's objects/arrays coerced like settings today); `getSettings` = shop-wide keys of `data.settings` + `guildDefaults()` + `data.guilds[gid]` + `guildId: gid`; `applyGuildSplit` replaces `data.guilds`, sets `settings.shopGuildId`, deletes per-server keys from `settings`, sets `meta.guildSplit = true`, one `save()`. `needsGuildSplit = !data.meta.guildSplit`. `replaceAll` keeps working (normalize adds `guilds`).
- [ ] **Step 4: Run** the test file — Expected: PASS. Then `npm test` — Expected: all pass (existing tests call `getSettings()` with no server: fresh data has no main, so per-server writes in old tests need a context; fix those tests by wrapping in `context.run('G', …)`, ledger it).
- [ ] **Step 5: Ledger** `Task 1: complete (tests: npm test → N/N)`.

### Task 2: One-time upgrade of the old shared settings

**Files:**
- Create: `src/upgrade.js`
- Modify: `src/index.js` (ready handler: upgrade before anything else; interactions wait for it)
- Test: `tests/upgrade.test.js`

**Interfaces:**
- Produces: `splitLegacy(settings, { guilds: string[], channelGuild: {[chId]: gid}, roleGuild: {[roleId]: gid} }) → { guilds: {[gid]: object}, mainGuildId }` (pure).
- Produces: `async upgradeGuilds(client) → { done: boolean, moved: number, dropped: number }`.
- Main server choice, in order: old `shopGuildId` if in `guilds`; the storefront channel's server; the log room's server; the first channel that resolved; `guilds[0]`.

- [ ] **Step 1: Write the failing tests** (`tests/upgrade.test.js`):
  - `rooms go to the server that owns them`: log in A, review in B → `guilds.A.logChannelId`, `guilds.B.reviewChannelId`, and `guilds.A.reviewChannelId` is undefined.
  - `a deleted channel is dropped`: storage channel not in `channelGuild` → absent everywhere, `dropped` count 1 via `upgradeGuilds` fake.
  - `storefront follows its channel`, `roles follow their server`.
  - `texts, banners, emoji, payment methods are copied to every server` (deep copies: editing A's copy leaves B unchanged).
  - `main server = old shopGuildId`, `else storefront server`, `else log server`, `else first server`.
  - `upgradeGuilds runs once`: second call returns `done:false` and does not snapshot again; a `before-upgrade` snapshot file exists after the first.
- [ ] **Step 2: Run** `node --env-file=tests/test.env --test tests/upgrade.test.js` — Expected: FAIL (module missing).
- [ ] **Step 3: Implement** `splitLegacy`; `upgradeGuilds` resolves each stored channel id with `client.channels.fetch(id).catch(() => null)` → `channel.guildId`, roles via `client.guilds.cache` `roles.cache.has`, snapshots `before-upgrade`, calls `db.applyGuildSplit`, logs `[UPGRADE] Settings split by server: <n> server(s)`. In `index.js` ready: `await upgradeGuilds(client)` first, then the rest; `const ready = new Promise(...)` resolved after it; the interaction handler awaits `ready`. `GuildCreate`: when `db.mainGuildId()` is null, set it to the new server.
- [ ] **Step 4: Run** the test file — Expected: PASS; `npm test` — Expected: all pass.
- [ ] **Step 5: Ledger.**

### Task 3: Every path runs in the right server

**Files:**
- Modify: `src/index.js` (router), `src/syslog.js`, `src/dm.js` (`shopGuild`), `src/features/admin.js` (`sendBackup`, `applyRestore`), `src/features/wallet.js` (`postReview`, `repostUnreviewed`, `recoverRedeeming`), `src/features/orders.js` (`postToQueue`), `src/features/shop.js` (`refreshPost`, `refreshAllPosts`), `src/features/storefront.js`, `src/features/content.js` (`syncStorefront` call sites), `src/features/staff.js` (brand change → sync all)
- Test: `tests/routing.test.js`; update `tests/storefront.test.js`, `tests/dm.test.js`, `tests/syslog.test.js`

**Interfaces:**
- Router: `handle(i)` runs inside `context.run(i.guildId ?? null, …)`; in a DM, after `dm.gate` returns `g`, the rest runs inside `context.run(g.id, …)`.
- `syslog.log` stores `guildId: context.guildId()` per item; the pump sends each item to `getSettings(item.guildId || db.mainGuildId())`'s system log room.
- `sendBackup` uses `db.getSettings(db.mainGuildId())`. `applyRestore` keeps the current `data.guilds` and `shopGuildId` and `meta.guildSplit`.
- `postReview(client, r, …)` and `postToQueue(client, order)` run inside `context.run(r.guildId || context.guildId() || db.mainGuildId(), …)`.
- `refreshPost` runs in the post channel's server (`channel.guildId`).
- `storefront.sync(client, gid?)`: with `gid` syncs that server; without, every server whose settings have a storefront, one at a time on the existing chain. `link` no longer changes the main server except when none is set. `start` checks all.
- `dm.shopGuild`: the server the member last clicked in (if the bot is still there), else main, else the only server.

- [ ] **Step 1: Write the failing tests** (`tests/routing.test.js` plus updates):
  - `syslog sends each line to its own server's room`: fake client with channels in A and B; log one in `run('A')`, one in `run('B')`; each fake channel received one.
  - `syslog without a server uses the main server's room`.
  - `backup goes to the main server's backup room` even when called inside `run('B')`.
  - `restore keeps per-server settings`: after `applyRestore(oldBackupWithoutGuilds)`, `getSettings('A').logChannelId` unchanged and `needsGuildSplit()` false.
  - `a review is posted in the request's server` (`postReview` with `r.guildId='B'` called outside context uses B's review room).
  - `storefront: two servers each keep their own panel` (sync all → both fake channels got one panel); `linking in B keeps A as main`.
  - `dm.shopGuild prefers the server the member came from over the main server`.
- [ ] **Step 2: Run** `npm test` — Expected: the new tests FAIL.
- [ ] **Step 3: Implement** as in Interfaces.
- [ ] **Step 4: Run** `npm test` — Expected: all pass.
- [ ] **Step 5: Ledger.**

### Task 4: Shop owner = OWNER_IDS + main server's crown; roles per server

**Files:**
- Modify: `src/perms.js` (`isOwner`, new `STAFF` need), `src/features/staff.js` (export `setRolePerms(roleId, list)` used by `/สิทธิ์` and the panel)
- Test: `tests/perms.test.js`

**Interfaces:**
- `isOwner(i)`: `OWNER_IDS` includes the user, or the user owns `client.guilds.cache.get(db.mainGuildId())`; when no main is set or the bot is not in it, the current server's owner.
- `P.STAFF = 'STAFF'`; `can(i, 'STAFF')` = `isStaff(i)`. `needFor('แผงควบคุม') = 'STAFF'`.
- `staff.setRolePerms(roleId, perms: string[]) → string[]` (`'all'` alone when present; empty removes the role), saved in the current server.

- [ ] **Step 1: Write the failing tests:** `crown of a side server is not shop owner`; `crown of the main server is`; `OWNER_IDS user is owner everywhere`; `no main server: current crown counts`; `a role granted in A gives nothing in B`; `setRolePerms(['all','products']) stores ['all']`.
- [ ] **Step 2: Run** `npm test` — Expected: new tests FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `npm test` — Expected: all pass.
- [ ] **Step 5: Ledger.**

### Task 5: Editable texts per server

**Files:**
- Modify: `src/i18n.js`
- Create: `src/texts.js`
- Test: `tests/texts.test.js`

**Interfaces:**
- `I.raw(key, lang)`: the current server's override (`db.textOverride(gid, lang + ':' + key)`) wins over the locale file.
- `texts.editable(key) → boolean`, `texts.capFor(key) → number`, `texts.varsOf(key) → string[]` (from both defaults), `texts.unknownVars(key, text) → string[]`, `texts.search(query, lang, limit = 25) → [{ key, text }]` (matches current text in that language, either default, or the key; case-insensitive; exact-word matches first), `texts.set(key, lang, text|null)` (validates editable + cap; `''`/null removes; throws `Error('NOT_EDITABLE')` / `Error('TOO_LONG')`), `texts.current(key, lang)`, `texts.isCustom(key, lang)`.

- [ ] **Step 1: Write the failing tests:** `override shows only in its server` (`run('A')` set `shop.btn.home` → `I.t` in A returns it, in B the default); `per language`; `reset brings the default back`; `perm./lock./sys. keys are refused`; `cap: a 20-char default gets 45`; `too long is refused`; `unknown {name} is reported`; `search finds a text by words in it and by key`; `search never returns refused keys`.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `npm test` — Expected: all pass.
- [ ] **Step 5: Ledger.**

### Task 6: Core actions the panel shares with slash commands

**Files:**
- Modify: `src/features/shop.js` (`editProduct`, `setProductOpen`, `removeProduct`, `createAndPost`), `src/features/content.js` (`postPanelTo`, `sampleVars`, `saveTemplate`, `setBanner`, `removeBanner`), `src/features/admin.js` (`addPayMethod`, `removePayMethod`, `setRoom`), `src/features/staff.js` (`applyProfile`), slash handlers become thin wrappers.
- Test: `tests/features.test.js` (new cases)

**Interfaces (all return plain results, no interaction replies):**
- `shop.editProduct(client, userId, id, patch) → { product, postOk } | { error }`; `shop.setProductOpen(client, userId, id, open)`; `shop.removeProduct(client, userId, id)`; `shop.createAndPost(client, { userId, channel, fields, fileAtt, link, previews, lang }) → { product, url } | { error }`.
- `content.postPanelTo(client, guild, userId, channel, kind, lang) → { url } | { error }`; `content.sampleVars(lang)`; `content.saveTemplate(client, userId, kind, lang, text|null)`; `content.setBanner(client, userId, kind, att)`; `content.removeBanner(client, kind)`.
- `admin.addPayMethod(client, userId, { name, detail, att }) → { ok } | { errorKey }` (max 5, image ≤ 8 MB); `admin.removePayMethod(client, userId, name)`; `admin.setRoom(client, guild, key, channel|null) → { ok } | { errorKey, ch }` (checks the bot's permissions like `/ตั้งค่า`; `storefront` key links/unlinks).
- `staff.applyProfile(client, guild, userId, { shopName, botName, nickname, avatarAtt })`.

- [ ] **Step 1: Write the failing tests** (fake client/channels as in existing feature tests): `editProduct updates and refreshes the post`; `createAndPost refuses without file or link`; `addPayMethod refuses a 6th method`; `setRoom refuses a channel the bot cannot write in`; `saveTemplate null resets`.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement**; slash handlers call the cores and keep their current replies.
- [ ] **Step 4: Run** `npm test` — Expected: all pass (existing feature tests unchanged).
- [ ] **Step 5: Ledger.**

### Task 7: Control panel (all sections) and `/แผงควบคุม`

**Files:**
- Create: `src/features/panel.js`
- Modify: `src/index.js` (route `cp:` buttons, any select menu, modals; `/แผงควบคุม`), `src/commands.js`, `locales/commands.en.json` (`control_panel`), `src/perms.js` (`STAFF_IDS` `^cp:` for button/menu/modal; `componentKind` already covers all select types)
- Test: `tests/panel.test.js`; `tests/perms.test.js` keeps scanning every `setCustomId`

**Interfaces:**
- `panel.home(i) → payload`; `panel.handle(i) → Promise` for every `cp:` interaction; `panel.pinnedMessage(lang) → payload` (embed + `cp:home` button).
- Section → permission: `text`, `find`, `post` → `panels`; `rooms`, `pay` → `settings`; `prod` → `products`; `roles` → OWNER; `shop`: names/avatar → `profile`, language/voucher mode → `settings`, money cap/main server → OWNER. Home shows only allowed sections; each action re-checks.
- Ids (decided): `cp:home`; `cp:sec:<text|find|rooms|pay|prod|post|roles|shop>`; text: `cp:text:pick` (select), `cp:text:view:<kind>:<lang>`, `cp:text:edit:<kind>:<lang>` → modal `cp:text:save:<kind>:<lang>`, `cp:text:img:<kind>` → modal `cp:text:imgsave:<kind>` (FileUpload, panel kinds only), `cp:text:noimg:<kind>`, `cp:text:reset:<kind>:<lang>`, `cp:text:refresh:<kind>`; find: `cp:find:ask` → modal `cp:find:q`, `cp:find:pick` (select, value = key), `cp:find:view:<key>:<lang>`, `cp:find:edit:<key>:<lang>` → modal `cp:find:save:<key>:<lang>`, `cp:find:reset:<key>:<lang>`; rooms: `cp:rooms:p:<1|2>`, `cp:room:set:<key>` (ChannelSelect, min 0, default = current), `cp:rooms:auto`; pay: `cp:pay:add` → modal `cp:pay:addm`, `cp:pay:del` → `cp:pay:delpick`, `cp:pay:mode`; prod: `cp:prod:pg:<n>`, `cp:prod:pick`, `cp:prod:view:<id>`, `cp:prod:edit:<id>` → modal `cp:prod:editm:<id>`, `cp:prod:file:<id>` → modal `cp:prod:filem:<id>`, `cp:prod:toggle:<id>`, `cp:prod:del:<id>`, `cp:prod:delok:<id>`, `cp:prod:new` → modal `cp:prod:new1`, `cp:prod:new2` → modal `cp:prod:new2m`, `cp:prod:newch` (ChannelSelect); post: `cp:post:kind` (select) → `cp:post:ch:<kind>` (ChannelSelect), `cp:post:sync`; roles: `cp:role:pick` (RoleSelect) → `cp:role:set:<roleId>` (multi select); shop: `cp:shop:names` → modal `cp:shop:namesm`, `cp:shop:lang` (select), `cp:shop:follow`, `cp:shop:cap` → modal `cp:shop:capm`, `cp:shop:main`, `cp:shop:mainok`.
- Rooms page 1: log, system log, review, queue; page 2: storage, backup, storefront, command room. 4 selects + 1 button row each.
- Product drafts between the two new-product pop-ups: in memory per user, 15 minutes.
- The pinned `cp:home` button replies with a new private panel; inside a private panel it updates in place.
- Modals use `LabelBuilder`; text fields are pre-filled with current values; caps from `texts.capFor`.

- [ ] **Step 1: Write the failing tests** (fake interactions recording `reply/update/showModal`): `home lists only allowed sections` (panels-only role sees text/find/post); `every cp id the panel builds is a staff id`; `text edit opens a pop-up pre-filled with the current text`; `text save stores per server and answers with a preview`; `find: query pop-up → menu of matches`; `rooms page shows this server's current rooms as defaults`; `pay add with 5 methods is refused`; `roles section refused for non-owner`; `product edit pop-up pre-filled`; `price must be a whole number 0..1000000`.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement** panel views and handlers, router lines, command and locales (`cp.*`).
- [ ] **Step 4: Run** `npm test` — Expected: all pass.
- [ ] **Step 5: Ledger.**

### Task 8: Command room

**Files:**
- Modify: `src/features/rooms.js` (`commandChannelId` room; overwrites add the person who ran it and `OWNER_IDS` members found in the server; posts `panel.pinnedMessage` and pins it), `src/features/admin.js` (settings embed + `/ตรวจระบบ` list the command room), locales `rm.name.commandChannelId`, `rm.topic.commandChannelId`, `se.fCmd`, `rm.pinFail`
- Test: `tests/features.test.js` (rooms cases)

**Interfaces:** `rooms.createRoomsIn(guild, userId, { redo }) → { made: string[], failed: string[] }` (core used by `/สร้างห้องร้าน` and `cp:rooms:auto`); `ROOM_KEYS` gains `commandChannelId`.

- [ ] **Step 1: Write the failing tests:** `creates the command room hidden from everyone`; `posts and pins the panel button`; `missing pin permission still creates the room and reports it`; `only missing rooms are created`.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `npm test` — Expected: all pass.
- [ ] **Step 5: Ledger.**

### Task 9: Version, docs, final checks

**Files:** `package.json` (2.6.0, test list), `INSTALL.md`, `วิธีติดตั้ง.md` ("What's new in 2.6"), `GETTING-STARTED.md`, `เริ่มต้นใช้งาน.md` (use the panel; press auto-create rooms once per server)

- [ ] **Step 1:** Update docs and version.
- [ ] **Step 2: Run** `npm test` — Expected: all pass; `node --check` on every `src/**/*.js`; every `locales/*.json` parses; th/en have the same keys.
- [ ] **Step 3:** Final whole-change review (self-review against the spec and Review Focus), fix Critical/Important with a failing test first.
- [ ] **Step 4: Ledger** and report to the owner.
