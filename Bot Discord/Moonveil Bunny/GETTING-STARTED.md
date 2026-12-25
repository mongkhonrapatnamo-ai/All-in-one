# Moonveil bunny · Getting started (1 page)

Thai version: [เริ่มต้นใช้งาน.md](เริ่มต้นใช้งาน.md)

This guide has only the main steps. Every command and every fix is in [INSTALL.md](INSTALL.md).

Command names below are the ones English Discord shows. If your Discord is in Thai, you see the Thai name given in brackets.

## Before you start
- Node.js 20 or newer. The shop bot uses its own token, separate from the Guard bot.
- **If the server has the Guard bot:** add the shop bot with `/guard whitelist-add` **before inviting it**, or Guard kicks it the moment it joins.

## 1. Create the bot and invite it
1. https://discord.com/developers/applications > New Application > **Bot** > **Reset Token**, then copy the token.
2. The shop bot does not need Privileged Intents.
3. Invite it with the link in [INSTALL.md](INSTALL.md), section "Step 3 · Invite the bot to the server" (it includes Manage Channels so the bot can create its own channels).

## 2. Fill in the `.env` file
```
DISCORD_TOKEN=the shop bot token
TRUEMONEY_PHONE=the 10-digit phone number that receives vouchers
OWNER_IDS=the shop owner's ID (optional: the owner of the main server is used if empty)
```
Never send the `.env` file to anyone.

## 3. Start the bot
```
npm install
npm run setup
npm start
```
`npm run setup` is needed once, the first time. It puts a data encryption key and the staff password into `.env`, then **shows the staff password on screen once**. Write it down (see section 9).
`is online` means it is ready. If it says `Could not log in`, the bot stops by itself: check the token and start it again. Messages on the computer are in English; messages in Discord follow `/language`.

## 4. Set up the shop in Discord (no IDs needed)
**Easiest:** after step 1, press the pinned **Open control panel** button in the new **bot-commands** room (or type `/control_panel` · `/แผงควบคุม`). Steps 2 to 5 can all be done there with buttons and pop-ups, and so can editing texts and products later. If the bot is in more than one server, do step 1 in each server: every server has its own channels, texts, QR codes and staff roles (points and products are shared).

1. `/create_rooms` (`/สร้างห้องร้าน`): the bot creates the private channels (alerts, system log, review, order queue, file storage, backups, bot-commands) and the product forum, and sets them up. Safe to run again: existing channels are reused, never copied.
2. `/staff_perms grant` (`/สิทธิ์ ให้`): give a staff role its permissions. Everyone in the server can see staff commands, but the bot only lets the shop owner and roles with permission use them.
3. `/pay_methods add` (`/ช่องทางโอน เพิ่ม`): add a bank or PromptPay QR.
4. `/settings storefront_channel:` (`/ตั้งค่า ห้องหน้าร้าน:`): pick the storefront channel. The bot posts the shop panel there and keeps it up to date (customers buy in DMs). Post the other panels (top-up, orders, add-on price calculator) with `/post_panel` (`/โพสต์แผง`).
5. `/system_check` (`/ตรวจระบบ`): see whether every channel is there and **whether automatic voucher top-up works on this PC**.

## 5. TrueMoney voucher top-up
- A new shop starts in **Staff confirms every link** mode (the safest).
- When `/system_check` shows ✅ for automatic mode, turn it on with `/settings voucher_mode:` Automatic (`/ตั้งค่า โหมดเติมซอง:อัตโนมัติ`).
- A shop that was already set to automatic stays automatic.

## 6. Language
- The bot answers each member in their own Discord language (Discord in Thai = Thai, any other language = English). Command names change with it.
- `/language` (`/ภาษา`) sets the shop's main language (used for posts, panels and staff channels), or forces one language for everyone.
- When you post a product, a panel or an announcement you can pick `language:`. A post does not change with the viewer afterwards.
- Products go into a **forum** channel, one post per category. Set it once in the panel: Rooms > page 3 (or let the bot make it); after that, new products ask for no room. Add or rename categories in the panel: Products > Categories.
- `/texts edit language:` (`/ข้อความ แก้ ภาษา:`): Thai and English texts are edited separately (not picked = the editor's Discord language). `/texts reset` can pick a language too.
- An order ticket uses the language of the customer who opened it. Staff channels and logs use the shop's main language.

## 7. Run it all the time on the shop's server PC (what we use)
The shop runs the bot on our own Windows PC with pm2 (starts at boot, restarts after a crash). Follow [SELF-HOSTING-PM2.md](SELF-HOSTING-PM2.md).

## 7.1 Discloud (no longer used; kept in case we move back)
1. `powershell -ExecutionPolicy Bypass -File build_zip.ps1` makes `MoonVeil-Bunny.zip`.
2. **This zip has the real token inside.** Upload it to Discloud only. Never send it in Discord, a chat, an email or a public drive.
3. If the zip or the token leaks: Developer Portal > Bot > **Reset Token** > put the new token in `.env` > build a new zip > upload again.
4. `AUTORESTART=false` in `discloud.config` is on purpose: Discloud only allows automatic restart on Platinum plans and up. If the bot stops, start it again on the Discloud page.

## 8. Backups
- The bot posts a backup to the backup channel every day. Send one now with `/backup send_now` (`/สำรองข้อมูล ส่งตอนนี้`). Restore with `/backup restore` (`/สำรองข้อมูล กู้คืน`, shop owner only).
- Backups are encrypted. People who can see the backup channel cannot read them; only a bot with the same `.env` can open them.
- The bot also keeps a copy on this PC in `data/backups` every hour (the newest 48 hourly copies; copies made at start-up and before a restore are kept apart, 10 of each). `/backup restore` can use them too.
- If the data file is damaged, the bot **stops by itself** instead of starting again with zero balances. Copy the newest file in `data/backups` over `data/database.json`, then start the bot again.
- **Old backups from before 2.4 can still be read** (they have balances and voucher links). Once the bot has posted its first encrypted backup (`.sealed.json`) to the backup channel, delete the old `.json` backups there, and delete any `data/database.json.broken-*` you no longer need.
- **Never start code from before 2.4 on the data file as it is** (every balance becomes 0). Decrypt it first with `npm run unseal`. See SELF-HOSTING-PM2.md, section "Go back to a version before 2.4".

## 9. Security
**Staff password**
- Every staff command and button (top-up approval, `/money` (`/เงิน`), `/backup`, ticket buttons and so on) needs the password first. Customers never need it.
- Typed once, it works for 24 hours. 5 wrong tries lock that person for 15 minutes, and the bot reports every wrong try in the system log channel.
- Someone who steals a staff account still cannot approve money without the password.
- The shop owner gives the password to staff. If a staff member leaves or the password leaks: `npm run setup -- --new-password`, then restart the bot (the old password stops working at once).

**The `.env` file matters most**
- It holds the token, the data encryption key (`DATA_KEY`) and the hashed password.
- **Copy `.env` to a USB drive or another safe place.** If `.env` is lost, the shop data and every backup can never be opened again.
- Never send `.env` in a chat, an email or Discord.

**Top-ups**
- Automatic mode: the bot records the voucher before it claims it at TrueMoney. If the bot dies halfway, that voucher goes to the review channel for staff when the bot comes back (check the TrueMoney app before you confirm).
- The same slip file cannot be sent twice; the bot reports tries in the system log channel.
- A new screenshot of an old slip cannot be caught by the bot. **Staff must check the amount in the bank app before every confirm.**
