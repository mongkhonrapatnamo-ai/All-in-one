# Moonveil Bunny 2.6 — per-server settings and a button control panel

## Intent

The bot is in three servers (the real shop "Moonveil Bunny", the owner's own server, and "Test Bot MInecraft Bedrock").
All settings live in one shared block, so `/ตั้งค่า` in one server shows rooms from another server.
The owner wants:

1. Each server to see and use only its own settings.
2. Every text, banner, product and payment setting to be editable without typing slash-command options:
   buttons, menus and pop-ups instead ("มันต้องพิม แล้วเลือก มันค่อนยาก ... เป็นปุ่มไปเลยหรือใส่ข้อความในหน้า popup").
3. `/สร้างห้องร้าน` to also create a private room for typing bot commands.

## Goals

- Per-server: rooms (log, system log, review, queue, storage, backup, storefront, command room), storefront,
  texts (the 7 panel/receipt texts and any other message), banners, payment methods (bank/PromptPay QR),
  custom emoji, special-role permissions.
- One shop across servers (owner's choice "ก"): points, products, purchases, orders, tickets, sales stay shared.
  A customer who tops up in any server can spend in any server.
- A control panel opened by `/แผงควบคุม` or by a button pinned in the command room. Every staff setting it covers
  is done with buttons, select menus (channel/role/string) and pop-ups (text fields and file uploads).
- Any message the bot shows in Discord can be found by typing a few words from it, then rewritten in a pop-up.
- All slash commands keep working as before.

## Non-goals

- Separate shops per server (separate points/products). Rejected by the owner (option "ข").
- Per-server shop name, bot name, language, money cap, TrueMoney voucher mode: these stay shop-wide.
- A web dashboard.

## Anti-goals (failure even if it "works")

- A setting changed in one server changes another server.
- Staff of a side server, or the owner of any server that invites the bot, can move shared money or read every
  customer's data.
- An edited text breaks a message (Discord length limits) so a customer cannot buy or pay.
- Losing any current setting during the upgrade.

## Constraints

- discord.js 14.28.1, CommonJS, Node ≥ 20, `node:test`. Modal components available: Label, TextInput,
  StringSelect, ChannelSelect/RoleSelect inside a Label are NOT assumed; FileUpload is (already used for slips).
- Message limit: 5 action rows; a select holds 25 options; modal holds 5 labels; modal title 45 chars.
- Security rules from earlier versions stay: staff password gate for staff actions, CUSTOMER_IDS fail-closed list,
  `.env` never read by tooling, tests use a temp `MOONVEIL_DB_PATH`.

## Approaches considered

**A. Ambient server context (picked).** The router runs each interaction inside an `AsyncLocalStorage` context that
holds the server id. `db.getSettings()` returns shop-wide settings merged with that server's settings;
`I.t()` looks up that server's text overrides first. Background jobs set the context explicitly.
Small diff (the ~50 settings reads stay as they are), and a new read site is per-server by default.
Risk: a background path that forgets to set the context falls back to the main server; covered by tests that
list every background entry point.

**B. Explicit server id everywhere.** Thread `guildId` through every settings read and every `t()` call
(700+ text calls). Most explicit, but a very large diff and one missed site leaks settings between servers.

**C. Separate data file per server.** Clean split, but points/products are shared, so it needs cross-file
transactions. Over-built for this.

## Design

### Data

`data.guilds[guildId]` holds the per-server keys:
`logChannelId, systemLogChannelId, storageChannelId, backupChannelId, reviewChannelId, orderChannelId,
commandChannelId, storefront, templates, texts, panelImages, payMethods, emojis, staffRoles`.
`texts` = generic overrides, key `"<lang>:<locale key>"`.
Shop-wide keys stay in `data.settings`: `brand, botName, moneyCap, topupMode, language, followUserLang,
shopGuildId` (now meaning **main server**).

- `db.getSettings(guildId = context)` → `{ ...shopWide, ...defaultsForGuild, ...data.guilds[gid] }`.
- `db.updateSettings(patch, guildId = context)` splits the patch: per-server keys go to that server
  (throws if there is no server), the rest to shop-wide.
- New requests and orders store `guildId`. Old ones without it belong to the main server.

### Upgrade (one-time, at start, before interactions are handled)

Runs when `data.guilds` is missing. For each old channel setting, fetch the channel and file it under the server
it belongs to; a channel that no longer exists is dropped. Storefront goes to its channel's server.
Special roles go to the server that owns the role. Texts, banners, emoji and payment methods are copied to every
server the bot is in now, so nothing looks different the day after the upgrade. Main server = old `shopGuildId`,
else the storefront's server, else the log room's server, else the first server. A snapshot is taken first
(`before-upgrade`). The migration is a pure function with a channel/role resolver passed in, so it is unit-tested.

### Who is shop owner

Shop owner = IDs in `OWNER_IDS`, plus the crown holder of the **main server only**. The crown holder of any other
server is not a shop owner (today, anyone who invites the bot to their own server becomes shop owner and can add
points to anyone, because money is shared). Special roles are per server and only a shop owner can grant them.
Changing the main server: shop owner only, from the panel.

### Where things go when there is no interaction

- System log (bot online, crash, errors without a server) → main server's system log room.
  Errors and staff actions inside a server → that server's room.
- Money/sales log → the server where it happened (DM purchases: the server the customer came from).
- Top-up review and add-on queue → the request's/order's server.
- Backups (whole data file, every customer) → main server's backup room only. Restore: shop owner only (as now),
  and keeps the current per-server settings, like it keeps the storefront today.
- Storefront check every 5 min → every server that has one, each in its own context.
- DM purchases: the shop server is the one the customer last clicked in, else main server.

### Control panel

Entry points: `/แผงควบคุม` (anyone with a staff permission); a pinned message in the command room with one
button "เปิดแผงควบคุม". Opens a private (ephemeral) home with section buttons; a section shows only if the user has
its permission. All ids are `cp:*`, all are staff ids (password gate applies), each action re-checks permission.

| Section | What it does | Permission |
|---|---|---|
| ข้อความและแบนเนอร์ | Pick one of the 7 main texts → preview with sample values → แก้ข้อความ (pop-up pre-filled, variables listed), เปลี่ยนแบนเนอร์ (pop-up file upload), ลบแบนเนอร์, คืนค่าเดิม, TH/EN switch, อัปเดตแผงที่โพสต์ไว้ | panels |
| ค้นหาข้อความอื่น | Pop-up: type words seen in a message → up to 25 matches → current text, default, variables → แก้ (pop-up) / คืนค่าเดิม | panels |
| ห้อง | Channel menus for each room (only this server's channels), clear by picking none, สร้างห้องให้อัตโนมัติ | settings |
| การชำระเงิน | List methods, เพิ่ม (pop-up: name, details, QR upload), ลบ (menu), TrueMoney mode auto/manual | settings |
| สินค้า | Pick product (paged menu) → แก้ (pop-up: name, price, details, version, rights), ปิด/เปิดขาย, ลบ (confirm), เปลี่ยนไฟล์/รูป (pop-up upload). ลงขายใหม่: two pop-ups + channel menu | products |
| แผงและหน้าร้าน | Post a panel (kind menu + channel menu), link/unlink storefront, refresh storefront | panels / settings |
| สิทธิ์ยศ | Role menu → permission multi-select (current ones pre-selected) → save | shop owner |
| ร้านและบอท | Shop name, bot name, nickname (pop-up), avatar (upload), language, money cap, main server | profile / settings / owner |

Panel screens expire like other menus (60 s after the last click) except they are ephemeral, so they just stop
answering; the pinned button never expires.

### Editable texts rules

- Overrides are per server and per language.
- Not editable: permission names, password prompts, system-log titles, console output (deny list by prefix:
  `perm.`, `lock.`, `sys.`, `presence.`, `tpl.def.`). `tpl.def.*` is edited through the 7 main texts.
- Length cap per text = smallest Discord limit that fits the default (45 / 80 / 100 / 256 / 1024 / 2000).
- Preview shows the text with sample values; a `{name}` the default does not have is flagged before saving.
- Empty save = back to default.

### Command room

`/สร้างห้องร้าน` (and the panel's "สร้างห้องให้อัตโนมัติ") also creates "คำสั่งบอท" in the staff category:
hidden from @everyone; visible to the bot, special roles of this server, the person who ran it, and `OWNER_IDS`
members of this server. The bot posts the control-panel button there and pins it (skips the pin if it lacks the
permission and says so).

### Version and docs

Version 2.6.0. "What's new in 2.6" in INSTALL.md / วิธีติดตั้ง.md; GETTING-STARTED / เริ่มต้นใช้งาน point to the panel.

## Calls I made (owner can overrule)

- Shop name, language, money cap and voucher mode stay shop-wide.
- Crown holders of side servers are no longer shop owners (security, because money is shared).
- Backups go only to the main server.
- At upgrade, texts/banners/emoji/payment methods are copied to all current servers.
- New products can be posted from the panel (two pop-ups); `/โพสต์งาน` stays.

## Left to the builder

Exact button labels and emoji, page sizes, wording of help lines, how sample values look in previews.
