# Installing the Moonveil bunny bot (version 2.7.7 · reference)

Thai version: [วิธีติดตั้ง.md](วิธีติดตั้ง.md)

> New here? Read [GETTING-STARTED.md](GETTING-STARTED.md) (1 page) first. This file has the details on everything, to look up when you need them.

A shop bot for Discord: top-up with TrueMoney gift links (automatic or confirmed by staff) · bank / PromptPay transfer with a slip that staff confirm · sells add-ons, models and skins, delivered by DM · takes commissions through tickets · only the shop owner and chosen staff roles can run it.

**Command names.** This guide uses the names English Discord shows, with the Thai name in brackets the first time. If your Discord is in Thai you see the Thai names. Template variables such as `{สินค้า}` keep their Thai names in both languages.

**Messages on the computer** (console, pm2 logs, setup) are in English. Messages in Discord follow `/language` (`/ภาษา`).

---

## What's new in 2.7.7 (add or deduct points from the control panel)
- **Settings > Add/deduct points** takes the place of the staff-limit button. Pick a member from the menu, see their points, press **Add points** or **Deduct points**, type the amount (and a reason if you like). It works like `/money add` and `/money remove`: it goes into the points history and the log room, and never takes a member below 0.
- Staff with the **Add / remove member points** permission can use it too (they see the Settings section for this). The staff limit still applies to them (5,000 points a time unless changed with `/staff_perms`), and they cannot change their own points. The shop owner has no limit. To give a co-owner no limit, put their Discord ID in `OWNER_IDS` in `.env`.

## What's new in 2.7.6 (an "Update all panels" button)
- **One button updates every panel now.** `/control_panel` > **Panels and storefront** > **Update all panels now**, or **Update posted panels** on the text screen of a panel (next to the picture buttons). It edits the storefront panel and every panel posted in this server right away, even if nothing changed, and answers how each one went: updated, deleted, or could not be updated and why (for example, the bot lacks a permission in that room). The answer ends with the bot's version, so you can see the update is running.
- **Panels from older versions are found without a click.** The button looks through the last 50 messages of every room the bot can read. Older layouts count too: buttons in another order, one box instead of two, no picture, add-on kinds that changed.
- **No more silent failures.** A panel that cannot be edited is written to the log (`logs/bot.log`) and tried again every 5 minutes. If the storefront panel fails, the other panels are still updated.

## What's new in 2.7.5 (panels follow your edits · one-click update)
- **Every posted panel changes with its text and picture.** Before, only the storefront panel (the room set with `/settings storefront_channel`) followed edits; a panel posted with `/post_panel` or the control panel's post button kept its old text and banner. Now the bot remembers each panel it posts (shop, top-up, ticket, add-on, in its own language) and edits it as soon as you save a text, a banner, the shop name, emoji or the shop language. A panel someone deletes is forgotten, never posted again.
- **Panels from older versions are found too.** The first time anyone clicks a button on one, the bot starts looking after it and brings it up to date. Or delete it and post it again.
- **Update without reinstalling.** Put the new `MoonVeil-Bunny-<version>-server.zip` in the bot folder (no need to unzip) and double-click **UPDATE-BOT.bat**. It stops the bot, puts in the new version, keeps `.env`, `data` and `logs`, and starts the bot again the way it ran (window or auto-start). The old version stays in `previous-version` (copy it back to undo). If something fails half way, the old version is put back by itself.
- **From 2.7.4, once by hand** (2.7.4 has no UPDATE-BOT.bat yet): stop the bot (STOP-BOT.bat), unzip the new zip, copy everything inside its `MoonVeil-Bunny` folder into your bot folder and choose **Replace**, then START-BOT.bat. From then on, UPDATE-BOT.bat.
- The folder inside the zip is now always `MoonVeil-Bunny` (the version is in the zip's name).
- The START-BOT window closes by itself when the bot is stopped cleanly (STOP-BOT.bat or an update). When something is wrong it stays open, so you can read why.

## What's new in 2.7.4 (one-click server zip)
- **Run the bot on your own machine with one click.** `build_bundle.ps1` makes `dist\MoonVeil-Bunny-2.7.4-server.zip`. Unzip it on the server and double-click **START-BOT.bat**. Node.js is inside (the `runtime` folder), so a Windows machine needs nothing installed. Linux: `sh start.sh` (needs Node.js 20 or newer).
- **The first start asks for what it needs.** With no `.env` it asks for the bot token and the TrueMoney number, makes the data key and the staff password (shown once on screen, never in the log), then starts the bot.
- **Moving a shop.** The zip has no `.env` and no `data` folder (no token, no shop data). Stop the bot on the old machine, then copy `.env` and `data` from the old folder into the unzipped folder before the first start. If `data` is there without `.env`, the launcher refuses to start instead of making a new key that could never open that data.
- **Keeps running.** After a crash the bot starts again within seconds; after 5 quick crashes in a row it stops and says why (usually a wrong or reset token). Only one copy runs per machine. Everything the bot prints also goes to `logs\bot.log`.
- **Start with Windows.** **AUTO-START-ON.bat** (asks for administrator rights) makes the bot start by itself about a minute after boot, without logging in, with no window. **STOP-BOT.bat** stops it cleanly; **AUTO-START-OFF.bat** undoes auto-start. The guide in the zip (`อ่านก่อน.txt`) has the steps, plus a systemd example for Linux.

## What's new in 2.7.3 (the file room as a forum)
- **The file room can be a forum.** Product files go in one post per category (📦 category name); payment QR, panel pictures and category covers go in the **🖼️ Shop pictures and files** post. Customers can't see it; only the bot and staff roles can.
- **Move the old room.** `/control_panel` > Rooms > page 2 > **Move the file room into a forum** (the bot needs **Manage Channels**). The bot makes the forum where the old room was, moves every file it uses into it, changes every place that points at a moved file (other servers sharing the same QR too), and only then deletes the old message. An emptied old room is removed; one with other messages is kept and renamed **product-files-old** (Thai: เก็บไฟล์สินค้า-เก่า).
- **New servers.** `/create_rooms` makes the file room as a forum straight away (a text room as before when Discord refuses forums, e.g. a server without **Community**).
- **Bot in several servers.** Press the button in each server; every server has its own file room.
- **All bot rooms in one category.** `/control_panel` > Rooms > page 3 > pick a category from the list. The bot moves the staff rooms, the file room and the product forum into it. Each room keeps its own rights (customers still can't see staff rooms and still see the product forum). The bot's old category is removed once it is empty.

## What's new in 2.7.2 (no duplicate shop channels)
- **`/create_rooms` never makes copies now.** Run it as often as you like: existing channels are reused, only missing ones are made, and the **product forum** is made too (or the forum the bot made before is used again).
- **Copies are cleaned up.** If `recreate_all:True` in an earlier version left you with two sets of channels, the bot goes back to the original set (the one with the data), deletes the empty copies, and deletes a copy category once it is empty. **A copy that holds messages is never deleted** (product files, backups, slips, orders, sale alerts); the bot lists it so you can check it and delete it yourself. Channels you picked yourself in `/settings` (another name, outside the bot's category) are left alone.
- **The `recreate_all` option is now `reset_existing`.** It sets the name, topic, category and rights of the bot's existing channels again and makes nothing new.
- **Staff password lasts 24 hours** (was 30 minutes), so it is typed about once a day. A bot restart still asks again.
- **The product file copy explains itself.** The message in the file room now names the product and its code, says it is the private copy sent to buyers by DM (not the sale post), and links to the sale post. If posting fails, the copy is removed. Copies made before 2.7.2 keep the old wording.
- **Move posted products into the forum at once.** `/control_panel` > Rooms > page 3 > **Move posted products into the forum** moves every product whose card is in a normal channel of this server into its category post (products already in a forum post, posted in another server, or whose card was deleted are left as they are).

## What's new in 2.7.1 (the product forum)
- **Set the product forum once.** `/control_panel` > Rooms > **page 3**: pick a forum channel, or press **Make the forum for me** (the bot needs **Manage Channels**; members can see it but can't make posts or write in them). After that, a new product from the panel asks for no room: step 3 shows where it goes and one **Post it** button. `/post_product` without `channel` also goes there.
- **No product forum yet?** Step 3 still shows the room picker and the make-forum button. A forum you pick there is remembered as the product forum.
- **The bot's private rooms are refused.** The storage, backup, alert, system log, review, queue and bot-commands rooms are hidden from customers, so a product is never posted there.
- **Move a product.** A product posted in a normal room (or in the storage room by mistake): control panel > Products > pick it > **Move to the forum**. Its card and preview pictures go into the category post, and the old message is deleted.
- **Small fixes.** Slash-command choices (sale type, permissions, text names, add-on types) now use each server's own wording, updated when the text is saved. A new-product draft started in one server doesn't show up in another.
- **If the bot can't make a forum:** Discord may allow forum channels only in **Community** servers (Server Settings > Enable Community). Or make a forum channel yourself and pick it on Rooms page 3.

## What's new in 2.7 (categories · forum rooms · clearing a member)
- **Your own categories.** `/control_panel` > Products > **Categories**: add, rename (Thai name, English optional) and delete categories, and give each a cover picture. Up to 25. A category that still has products can't be deleted (rename it instead), and the last one stays. Categories are shared by every server. The customer menu, the new-product pop-up and `/post_product` (now a search list) follow right away.
- **Products in a forum room.** When you post a product, you can pick a **forum** channel. The bot keeps **one post per category** there: the first product of a category makes the post (title = category name, picture = the category cover, else the shop banner), and every product of that category goes inside it as a message with its buy button. Rename a category and its posts are renamed. If a forum post is deleted by hand, the next product makes it again. Products posted before stay where they are. In the forum the bot needs **Send Messages** (to make posts) and **Send Messages in Threads**. A forum set to **Require tags** needs a tag named like the category.
- **Clear a member** (shop owner only): `/control_panel` > Shop and bot > **Clear a member** > pick someone > the bot shows their points, history lines and library items > confirm. Good for test accounts. A backup is saved first. Payment requests and add-on orders are kept, and a TrueMoney voucher they used still can't be used again.
- **Buyer rights in receipts.** The bullet lines of `{สิทธิ์ผู้ซื้อ}` come from the text **Buyer rights (standard)**. Texts that use it now say so and have an **Edit buyer rights** button.

## What's new in 2.6 (each server its own settings · control panel)
- **Each server has its own settings.** Channels, storefront, texts and banners, payment methods (QR codes), emoji and staff roles belong to each server, and a server shows only its own. Points, products, purchases and add-on orders stay one shop shared by every server. Shop name, bot name, language, staff limit and voucher mode are shared too.
- **Control panel** `/control_panel` (`/แผงควบคุม`): buttons, menus and pop-ups instead of typing options. Texts and banners (with a preview), any other text the bot shows (search by the words you saw), channels (pick from a menu), payment methods (upload the QR), products (edit, close/open, delete, change the file or pictures, post a new one), posting panels, role permissions, shop name, bot name and picture, language, staff limit. It shows only the sections you may use, the staff password still applies, and every slash command still works.
- **Bot-commands room.** `/create_rooms` (or **Create rooms for me** in the panel) also makes a private **bot-commands** room for typing bot commands, and pins the **Open control panel** button there. It is seen by the bot, this server's staff roles, the person who made it and the `OWNER_IDS` people in this server. If the bot may not pin, it says so; pin the button yourself. Rooms added later join the category the other shop rooms are in.
- **Shop owner** = `OWNER_IDS` + the owner (crown) of the **main server**. The owner of another server the bot is in is no longer a shop owner, because points are shared; add their ID to `OWNER_IDS` if they should be.
- **Main server** = where the storefront was (else the first server). Backups go only to the main server's backup channel. The shop owner can change it in the panel: Shop and bot > Make this the main server.
- **The upgrade runs by itself** the first time 2.6 starts. Old settings go to the server their channel or role is in; texts, banners, emoji and payment methods are copied to every server. A copy of the data is saved first in `data/backups`.
- **After updating:** in each server, press **Create rooms for me** in the panel (or run `/create_rooms`) once to add the bot-commands room. Channels already set are kept.
- **Edited texts:** a text can't be longer than the place it is shown allows (the panel says the limit). A `{name}` the original text doesn't have is shown as typed, and the bot warns when you save. Permission names, the password screen and system-log titles can't be edited.

## What's new in 2.5 (buying in DMs)
- **Buying in DMs.** **Browse products**, **My library** and the buy button under a product post open their menu in the customer's DMs (`/shop` and `/my_library` too). A customer with closed DMs gets the menu in the channel, seen only by them, as before. DM buttons work only for members of the shop's server; staff buttons don't work in DMs.
- **DM menus disappear by themselves** 60 seconds after the last click (the bank QR after 10 minutes). **Receipts, files, top-up results and slip results never disappear.** If the bot restarts while a menu is open, that menu stays until it is clicked again, then disappears 60 seconds later.
- **Storefront channel.** `/settings storefront_channel:` (`/ตั้งค่า ห้องหน้าร้าน:`): the bot posts the shop panel there. When the text, language, emoji or shop name change, the panel follows by itself; if it is deleted, the bot posts it again within 5 minutes. Stop with `/settings unlink_storefront:True`.
- **Press instead of type.** A **Send slip** button under the bank QR (pick the amount, attach the slip, pick where it was paid). Counts in the price calculator are picked from a list. Gift links and ticket details are still pasted or typed.
- **Emoji.** `:name:` is looked up in the shop's server first (any letter case), then in the bot's own emoji (Developer Portal > the bot's app > Emojis, which work everywhere, DMs included), and only then replaced by a stand-in. After a text is saved, the bot says which emoji it could not find.
- The default shop panel text is the shop's new text. (If you edited it with `/texts edit` before, use `/texts reset` on the Shop panel to get the new one.)

## What's new in 2.4 (security)
- **Staff password.** Staff commands and buttons need the password first. It works for 24 hours at a time (until the bot restarts); 5 wrong tries lock for 15 minutes and are reported in the system log channel. Customers never need it. Set it with `npm run setup`.
- **Encrypted shop data.** `data/database.json` and the backups posted to Discord cannot be read without the `DATA_KEY` in `.env`. Old (unencrypted) backups can still be restored.
- **Hourly local backups** in `data/backups` (the newest 48 hourly copies, kept apart from the copies made at start-up and before a restore). If the data file is damaged, the bot stops by itself instead of starting again with zero balances.
- **Vouchers are not lost when the bot dies.** Automatic mode records the voucher before claiming it. If the bot dies halfway, the voucher goes to the review channel for staff when the bot comes back.
- **Repeated slips.** The same slip file cannot be sent twice, and tries are reported in the system log channel.
- The `/ทดสอบ` command (test points) was removed.

## What's new in 2.3
- **Two languages.** The bot answers each member in their Discord language (Thai / English). Command names are in English for people whose Discord is in another language. Set the shop's main language with `/language`, and pick a language when posting products, panels and announcements.
- **Everyone can see the staff commands.** They are no longer hidden by Discord permissions (before, some staff roles could not see them). The bot still only lets the shop owner and roles given `/staff_perms grant` (`/สิทธิ์ ให้`) use them.
- **A new shop starts with staff confirming vouchers.** Shops already set to automatic keep it. `/system_check` (`/ตรวจระบบ`) says clearly whether automatic mode works on this PC.
- The bot stops by itself when the token does not work (no endless retries). `build_zip.ps1` warns that the zip holds the real token.

## What's new in 2.2

| Topic | Details |
|---|---|
| No IDs to type | `/create_rooms` (`/สร้างห้องร้าน`) creates a private category with every channel (shop alerts · system log · review · order queue · product files · backups) and sets them up. Or pick channels from the list in `/settings` (`/ตั้งค่า`). |
| System log channel | Bot online · every error · which staff command was used · who tried a command without permission · who clicked too fast and was paused (tokens and voucher links are hidden automatically). |
| Buttons not answering | Picking options in the price calculator or changing pages quickly no longer counts as spam clicking, and real spam clicking still gets an answer every time instead of "This interaction failed". |
| `/system_check` | Checks the bot can post in every channel set up, and names channels that were deleted. |

> **A bot that is already invited:** to use `/create_rooms`, give the bot's role **Manage Channels**, or invite it again with the link in step 3.

## What's new in 2.1

| Topic | Details |
|---|---|
| Add-on price calculator | Customers type `/price_calc` (`/คิดราคา`) or press the button on the calculator panel, pick options, enter quantities and the type of work (shared x2 · exclusive x4). The price shows at once; then they confirm the order with points. |
| Add-on order queue | Orders go to the **order queue channel** with buttons: take / done / cancel and refund. The bot DMs the customer at each step. Customers see the status with `/my_orders` (`/ออเดอร์ของฉัน`); staff see open work with `/order_queue` (`/คิวงาน`). |
| No lost money | Buying, paying a ticket, confirming a top-up, ordering and refunding all save the points and the record together, in one step. If the bot dies halfway, points never vanish without a record. |
| Tickets are paid at the price shown | If staff change the price while the customer is confirming, nothing is charged and the customer confirms again. |
| Failed file delivery | If a file could not be sent, `/my_library` (`/คลังของฉัน`) shows **file not received yet**, and the customer can get it again. |
| More product categories | Power add-ons, fix-gula, particles, คมช, fortune telling. |
| Pages | Categories and libraries with more than 20 items get previous / next buttons. |

Existing data (points, products, history) keeps working; nothing to move. Backups from version 2 restore in this version.

### Add-on prices
Edit prices and options in `src/addon.js` (base price, options, price per item, multipliers).

## What's new in 2

| Topic | Fixed |
|---|---|
| Voucher top-up says it cannot reach TrueMoney | Find the cause with `/system_check`. Without curl, the bot uses fetch by itself. If it still cannot connect, the voucher is not lost: the bot sends it to staff to confirm instead (see **TrueMoney** below). |
| The bot is still named MoonVeil Bunny | Old versions set the name once and remembered "done", so it never changed again. Now the bot renames itself at start-up, and `/bot_profile` (`/โปรไฟล์บอท`) can change it. |
| Shop texts | Receipts, product posts, the shop panel and buyer rights use the shop's own texts, and can be edited in Discord with `/texts edit` (`/ข้อความ แก้`). |
| Who can use the bot | Only the shop owner + staff roles the owner gives permissions to (`/staff_perms`), one permission at a time. |
| Announcements / panels | `/announce post` and `/announce edit` (`/ประกาศ`) take pictures, GIFs and videos. |
| PromptPay / bank | `/pay_methods` (`/ช่องทางโอน`) holds the QR codes · customers use `/send_slip` (`/แจ้งสลิป`) · staff press confirm in the review channel. |
| Abuse protection | Fast clickers are paused · announcements never ping everyone by themselves · staff limits · staff cannot top up themselves · every action goes to the alert channel. |

---

## ⚠️ Token safety (read this first)

The `.env` file holds **DISCORD_TOKEN**, the bot's password. Whoever gets it controls the bot completely (delete channels, add points and so on, as far as the bot's permissions go).

- Never send a zip that contains `.env` to anyone. Never post it in a chat or a group.
- If you ever sent the zip to someone or uploaded it anywhere other than Discloud, press **Reset Token** in the Developer Portal now, and put the new token in `.env`.
- **Do not give the bot's role Administrator.** Give only the permissions in the invite link in step 3, so a leaked token does far less harm.

---

## Step 1 · Create the bot in the Discord Developer Portal

> If you already have the bot, skip to step 2.

1. Open https://discord.com/developers/applications and log in to Discord.
2. Press **New Application**, name it `Moonveil bunny`, accept the terms, then press **Create**.
3. On **General Information**, copy the **Application ID** (you need it in step 3).
4. Left menu **Bot** > **Reset Token** > **Yes, do it!** > **Copy**, and keep the token.
5. Under **Privileged Gateway Intents**, turn nothing on.

---

## Step 2 · Edit the `.env` file

Open `.env` with Notepad (if you cannot see it, turn on **View > Hidden items** in File Explorer).

```
DISCORD_TOKEN=paste the token
TRUEMONEY_PHONE=the 10-digit TrueMoney number that receives money, no dashes
OWNER_IDS=
```

- `TRUEMONEY_PHONE` must be **a number registered with TrueMoney Wallet**, and the number that **receives** the voucher money.
- `OWNER_IDS` is optional: the owner of the main server (see "What's new in 2.6") is the shop owner automatically. To make someone else a shop owner too, add their Discord ID (turn on **Developer Mode** in Discord settings > right-click the name > **Copy User ID**). Separate several IDs with commas.

> The shop's `.env` was checked: `DISCORD_TOKEN` and `TRUEMONEY_PHONE` have the right format (10-digit number). Failed voucher top-ups do not come from `.env` but from the connection; see the next section.

---

## TrueMoney: why it says it cannot reach TrueMoney, and the fix

The bot claims a voucher by sending a request to `gift.truemoney.com` for the shop's number. This message means **the bot could not talk to TrueMoney**. It has nothing to do with the link or the number. There are 2 possible causes:

1. **The PC running the bot has no `curl` program.** The voucher library calls the PC's `curl`, and fails at once without it. This version handles it: the bot uses Node's fetch instead.
2. **TrueMoney / Cloudflare blocks the server running the bot.** Discloud servers are abroad, and TrueMoney's voucher site often refuses servers abroad. Code cannot fix this.

### How to tell which one
Type `/system_check` in Discord. The bot tries to reach TrueMoney and tells you the result.

| `/system_check` result | What next |
|---|---|
| Connection test **succeeded** | Automatic top-up works. Test with a voucher from **another number** (a voucher made from the shop's own number cannot be claimed into the shop's number; it says the voucher was created from the shop's own number). |
| **Blocks the PC running the bot** | Use option A or B below. |
| **Cannot reach TrueMoney over the internet** | Try again. If it still fails, use option A. |

### Option A · Staff confirm vouchers (works at once, recommended)
```
/settings voucher_mode: Staff confirms every link
```
(Thai Discord: `/ตั้งค่า โหมดเติมซอง:แอดมินยืนยันทุกซอง`)
- Customers still press **enter gift link** as before.
- The link goes to the **review channel** with **confirm** / **reject** buttons.
- Staff open the link in the TrueMoney app of the shop's number > claim it > come back and press **confirm** with the amount actually received > the points go in, and the bot DMs the customer.
- Even in automatic mode, if the bot cannot reach TrueMoney it sends the voucher to the review channel by itself. The voucher is not lost.

### Option B · Run the bot on a PC in Thailand (for real automatic top-up)
Run it on a home PC or a VPS located in Thailand:
1. Install Node.js 20 or newer from https://nodejs.org
2. Open the bot folder and type `npm install`, then `npm run setup` (first time only; write down the password it shows), then `npm start`.
3. Stop the bot on Discloud first (one token cannot run in two places at once).
4. Type `/system_check` and see that it succeeds.

> The PC must stay on for the bot to be online. If that is not practical, option A is best.

---

## PromptPay / bank transfer

**The bot cannot check bank transfers by itself.** Banks do not let bots see a personal account's incoming money, and a slip picture alone is not enough because fake slips are easy to make. So this bot uses **staff confirmation**.

### First-time setup
1. Save the shop's QR picture (PromptPay QR from the bank app / TrueMoney receive QR).
2. Add one method at a time (up to 5):
```
/pay_methods add name:PromptPay KBank qr_image:(attach picture) details:account name ...
```
3. `/pay_methods list` shows them all · `/pay_methods delete` removes one.
4. Set the review channel: `/settings review_channel:#review` (a private channel only staff can see).

### How customers top up
1. Press **Top up** > **Bank / PromptPay** > see the QR > scan and pay.
2. Type `/send_slip amount:100 slip:(attach picture)`.
3. The slip goes to the review channel and pings the roles that have **Approve top-up requests**.

### How staff confirm
1. **Open the bank app and check the money really arrived, with the right amount** (never trust the slip alone).
2. Press **Confirm · add points** > enter the amount actually received > OK. The points go in and the customer gets a DM.
3. If it does not match, press **Reject** with a reason. The customer gets a DM with the reason.
4. `/money requests` (`/เงิน คำขอ`) shows every waiting request.
5. The same slip file cannot be sent twice: the bot tells the customer which request already had it, and reports it in the system log channel. **A new screenshot of a slip cannot be caught by the bot**, so always check the bank app.

### Automatic slip checking in the future
Paid slip-checking services (for example EasySlip, SlipOK) read the QR on the slip and check it with the bank. You need to sign up and get an API key first. Once you have one, send it to the person who maintains the bot to add it. Until then, staff confirmation is the safest.

---

## Step 3 · Invite the bot to the server

Replace `YOUR_APPLICATION_ID` with the Application ID, open the link, pick the shop server, and press **Authorize**.

```
https://discord.com/oauth2/authorize?client_id=YOUR_APPLICATION_ID&permissions=2252160658295824&scope=bot%20applications.commands
```

Permissions it gets: Manage Channels (to create the shop channels), View Channels, Send Messages, Send Messages in Threads, Create Private Threads, Manage Threads, Embed Links, Attach Files, Read Message History, Pin Messages, Change Nickname, Mention @everyone (only for announcements that ask to ping).

> A bot that is already invited does not need a new invite. But to use `/bot_profile nickname` or ping everyone in announcements, give the bot's role **Change Nickname** and **Mention @everyone** too.

---

## Step 4 · Upload to Discloud

1. Go into the bot folder, select every file (including `.env`), right-click > **Compress to ZIP file** (opening the zip must show `package.json` straight away).
   - The zip must contain: `package.json`, `discloud.config`, `.env`, and the folders `src`, `assets` and `locales` (without `locales` the bot does not start).
   - Or let `build_zip.ps1` build a complete zip for you.
   - **The zip holds the real token.** Upload it to Discloud only and never pass it on. If it leaks, reset the token at once.
   - Do not include `node_modules` and `data`.
2. **A bot already running:** type `/backup send_now` (`/สำรองข้อมูล ส่งตอนนี้`) first, then on Discloud open the app > **Commit** > upload the new zip (the data stays).
3. **A new bot:** https://discloud.com > log in with Discord > Dashboard > Upload > pick the zip.
4. The **Logs** page must show `Moonveil bunny is online`.

RAM: `RAM=128` is set in `discloud.config`; the bot normally uses about 80MB.

---

## Step 5 · Set up in Discord

> **Easiest (2.6):** run `/create_rooms` once, then press the pinned **Open control panel** button in the bot-commands room (or type `/control_panel`). Every step below can be done there with buttons. If the bot is in more than one server, do this in each server.

1. Set up the staff roles first (`/staff_perms grant`), so the channels the bot creates are open to staff too.
2. Type `/create_rooms`. The bot creates 6 private channels and sets them up (or create channels yourself and pick them in `/settings`; no IDs needed).
3. `/pay_methods add` to add the QR codes.
4. `/system_check` to check TrueMoney, then choose the voucher mode.
5. `/bot_profile` to check the shop name and the bot name.
6. Shop channel: `/post_panel panel:` Shop panel · commission channel: `/post_panel panel:` Commission panel (tickets) · calculator channel: `/post_panel panel:` Add-on price panel
   - To let staff take orders: `/staff_perms grant role:... permission:` Manage the add-on queue
7. Set the product forum (`/create_rooms` makes it, or panel > Rooms > page 3), then post the first product in the panel: Products > New product, or with `/post_product` (`/โพสต์งาน`). Each category gets one post in the forum (see "What's new in 2.7.1").

> **Updating from an old version:** old panels keep their old text. Delete them and `/post_panel` again, and run `/texts refresh_posts` (`/ข้อความ อัปเดตโพสต์`) so old product posts switch to the new style. Existing admin roles get **every permission** automatically; adjust them with `/staff_perms`.

---

## Staff roles: who can use the bot, and for what

- **Shop owner** = the owner (crown) of the main server + the IDs in `OWNER_IDS`. Can do everything. Owners of other servers the bot is in are not shop owners.
- Staff roles are set per server: a role in one server has no rights in another.
- **Staff roles** (for example CEO, deputy CEO) can do only what the owner allows.
- Someone with Discord's Administrator **who is not in a staff role cannot use the shop commands**.
- Ordinary customers can only use: guide, balance, top-up, send slip, shop, my library.

### Commands (shop owner only)
```
/staff_perms view
/staff_perms grant role:@CEO permission: Everything (except owner-only tasks)
/staff_perms grant role:@DeputyCEO permission: Post, edit, pause/open, delete products
/staff_perms grant role:@DeputyCEO permission: Approve top-up requests (slips / gift links)
/staff_perms revoke role:@DeputyCEO permission:...
/staff_perms limit amount:3000
```

### Permissions you can give

| Permission | Commands / buttons |
|---|---|
| Post, edit, pause/open, delete products | `/post_product` `/products` (`/โพสต์งาน` `/สินค้า`) |
| See member points and money history | `/money check` `/money audit` `/money requests` `/money leaderboard` |
| Add / remove member points | `/money add` `/money remove` (within the limit; never for yourself) |
| Approve top-up requests | confirm / reject buttons in the review channel (within the limit; never your own) |
| See sales | `/sales` (`/ยอดขาย`) |
| Panels, announcements, texts | `/post_panel` `/announce` `/texts` |
| Ping @everyone / @here | the `ping` option in `/announce post` |
| Manage commission tickets | set price, paid outside the bot, done, close ticket buttons |
| Settings | `/settings` `/pay_methods` `/system_check` |
| Backups | `/backup send_now` |
| Profile | `/bot_profile` |
| **Shop owner only** | `/staff_perms` · `/backup restore` · approving / adding points beyond the limit |

### Letting staff roles see the commands
Staff commands are hidden from everyone without **Manage Server**. If the CEO does not have it:
1. **Server Settings > Integrations** > pick the bot.
2. Press the command you want (for example `/post_product`) > **Add roles or members** > pick the CEO role > tick ✓.
3. Repeat for the other commands that role needs.

> Even if others can see a command, the bot refuses unless `/staff_perms` gave them the permission. Hiding commands is only tidiness; the real lock is in the bot.

---

## Stopping damage and spam

What the bot already prevents:
- More than 6 clicks/commands in 10 seconds → paused (not the shop owner).
- At most 3 waiting top-up requests per person · at most 3 open tickets per person.
- The same voucher link cannot be sent twice.
- Staff can add points / approve top-ups only within their limit, and never for themselves.
- The bot's announcements and messages never ping anyone by themselves; only roles with the ping permission can ping everyone.
- A panel can be posted once every 20 seconds per person.
- Permissions cannot be given to @everyone or to the bot's own role.
- Every staff action goes to the alert channel with who did it · a backup is posted every day.
- The bot does not read chat messages (no Message Content), so spam in channels cannot crash it.

What the shop owner should also do (the bot cannot; set it in Discord):
- **Do not give the bot's role Administrator.**
- Turn on **2FA** for the owner account, and set **Require 2FA for moderation** in Server Settings > Safety.
- Set the **Verification Level** to at least Medium, and turn on **AutoMod** against link spam and mass mentions.
- Give staff roles only to people you trust, with only the permissions they need.
- If the token leaks: reset it at once.

---

## Editing the shop texts (receipt, product post, panels, buyer rights)

Every text starts as the shop's own wording and can be edited in Discord:

```
/texts edit kind: Receipt (sent by DM)
```
A window opens with the current text. Edit it and send; the bot shows a preview at once.

| Kind | Variables you can use |
|---|---|
| Receipt | `{สินค้า}` `{รหัส}` `{สิทธิ์สินค้า}` `{ราคา}` `{คงเหลือ}` `{สิทธิ์ผู้ซื้อ}` `{หมวด}` `{เลขรายการ}` `{ร้าน}` |
| Product post | `{สินค้า}` `{รายละเอียด}` `{ราคา}` `{สิทธิ์สินค้า}` `{หมวด}` `{เวอร์ชัน}` `{สิทธิ์ผู้ซื้อ}` `{รหัส}` `{ร้าน}` |
| Shop / top-up / commission panels | `{ร้าน}` `{สิทธิ์ผู้ซื้อ}` (the top-up panel also has `{โหมดซอง}`) |
| Buyer rights | `{ร้าน}` |

Variable meanings: `{สินค้า}` product · `{รหัส}` product code · `{สิทธิ์สินค้า}` sale type · `{ราคา}` price · `{คงเหลือ}` balance left · `{สิทธิ์ผู้ซื้อ}` buyer rights · `{หมวด}` category · `{เลขรายการ}` transaction number · `{ร้าน}` shop name · `{รายละเอียด}` details · `{เวอร์ชัน}` version · `{โหมดซอง}` voucher mode.

- `{สิทธิ์สินค้า}` = many buyers / exclusive.
- `{สิทธิ์ผู้ซื้อ}` = the shop's standard rights text (or the item's own rights, if set in `/post_product`). It is added to receipts, product posts, the shop panel and announcements automatically.
- A picture / GIF on top of a panel: `/texts edit kind: Shop panel image:(attach)` · back to the banner: `/texts remove_image`.
- English texts are edited apart from the Thai ones: `/texts edit kind: Shop panel language: English` (not picked = the editor's Discord language). Variables like `{ร้าน}` and `:emoji_name:` keep the same names in both languages.
- After editing, panels already posted do not change by themselves → `/announce edit` on the old panel, or post a new panel.
- After editing product posts / rights → `/texts refresh_posts` so old posts follow.
- Made a mistake and want the original back → `/texts reset`.

### Emoji
Type `:name:` as in Discord, for example `:note2:` `:pinned:` `:fire~1:` `:bunny_1:`. The bot swaps in the server's emoji.
- If the server has no emoji with that name, the bot uses a close plain emoji instead (📝 📌 🔥 ⏳ 🐰 🌙 ⚠️ 🪽 🎀).
- If the wrong one shows (for example `:fire~1:`): in Discord type `\:fire:` and send it. You see a code like `<:fire:1234567890>`. Copy the right one and run
  ```
  /texts emoji name:fire~1 emoji:<:fire:1234567890>
  ```
- Emojis from another server work only if the bot is in that server too.

---

## Announcements

```
/announce post channel:#announcements file1:(picture/GIF/video) button: Shop button ping: No ping
```
A window opens for the title and the text (new lines and `:emoji:` work).
- Pictures / GIFs become a gallery in the announcement (up to 4); videos are attached below it. 20MB in total at most.
- Buyer rights are added at the end automatically. To leave them out, pick `add_buyer_rights:False`.

To edit an announcement **or a panel** the bot already posted:
```
/announce edit link:(right-click the message > Copy Message Link) file1:(only to change the picture)
```
No file = the old pictures stay; only the text changes.

---

## Bot name / shop name

The name shows in 3 places. Change all of them:

| Where | How |
|---|---|
| The shop name in every message | `/bot_profile shop_name:Moonveil bunny` |
| The bot account name (in the member list) | `/bot_profile bot_name:Moonveil bunny` (Discord allows about 2 changes an hour; if it fails, change it in Developer Portal > Bot > Username) |
| The server nickname (overrides the account name if set) | `/bot_profile nickname:-` to remove it, or type a new one |
| The app name on the Integrations page | Developer Portal > General Information > Name |

This version tries to rename the bot account to the shop name by itself on first start. If it fails, the logs say why.

---

## All commands

| Command (English · Thai) | Who | What |
|---|---|---|
| `/guide` · `/คู่มือ` | everyone | how to use the bot, by topic |
| `/balance` · `/เช็คเงิน` | everyone | points left, latest transactions, waiting requests |
| `/topup` · `/เติมเงิน` | everyone | enter a TrueMoney gift link / see the bank QR |
| `/send_slip` · `/แจ้งสลิป` | everyone | attach a bank / PromptPay slip for staff to confirm |
| `/shop` · `/ร้านค้า` | everyone | browse products by category and buy |
| `/my_library` · `/คลังของฉัน` | everyone | things you bought; get the files again |
| `/price_calc` · `/คิดราคา` | everyone | price an add-on by its options, then order with points |
| `/my_orders` · `/ออเดอร์ของฉัน` | everyone | status of your add-on orders |
| `/order_queue` · `/คิวงาน` | roles with the queue permission | add-on orders not finished yet |
| `/post_product` `/products` · `/โพสต์งาน` `/สินค้า` | roles with the products permission | post, edit, close, open, delete, see buyers |
| `/money` · `/เงิน` | roles with money permissions | check, add, remove, audit, requests, leaderboard |
| `/sales` · `/ยอดขาย` | roles with the sales permission | top-ups, sales and best sellers |
| `/post_panel` `/announce` `/texts` · `/โพสต์แผง` `/ประกาศ` `/ข้อความ` | roles with the panels permission | panels, announcements, texts, pictures, emoji |
| `/settings` `/create_rooms` `/pay_methods` `/system_check` · `/ตั้งค่า` `/สร้างห้องร้าน` `/ช่องทางโอน` `/ตรวจระบบ` | roles with the settings permission | channels and logs, voucher mode, QR codes, system check |
| `/bot_profile` · `/โปรไฟล์บอท` | roles with the profile permission | shop name, bot name and avatar |
| `/backup` · `/สำรองข้อมูล` | send: roles with permission · restore: owner | back up / restore |
| `/staff_perms` · `/สิทธิ์` | shop owner | give / take staff permissions, staff limits |
| `/language` · `/ภาษา` | roles with the settings permission | the shop's main language, and whether members get their own |
| `/control_panel` · `/แผงควบคุม` | anyone with a staff permission | buttons and pop-ups for everything above that they may change |

---

## Troubleshooting

| What you see | Fix |
|---|---|
| Voucher top-up says it was sent to staff to confirm | The bot cannot reach TrueMoney. See **TrueMoney** · type `/system_check`. |
| The shop has no review channel yet | `/settings review_channel:` (or at least set the alert channel). |
| The voucher was created from the shop's own number | To test, make the voucher from another number. |
| Pressing confirm says it is over the limit | Let the shop owner press it, or raise the limit with `/staff_perms limit`. |
| A CEO runs a command and gets "only for..." | The shop owner runs `/staff_perms grant` for that role. |
| A CEO cannot see the commands | See **Letting staff roles see the commands**. |
| The bot name does not change | See **Bot name / shop name** (a server nickname may override it). |
| An emoji shows as `:fire~1:` | Set it yourself with `/texts emoji`. |
| Logs show `DISCORD_TOKEN is not in the .env file yet` / `Could not log in` | Check that `.env` is in the zip and the token is right, or reset the token. |
| Typing `/` does not show the new commands | Wait 1 minute after the bot comes online, then press Ctrl+R. |
| Tickets cannot be opened | Give the bot's role Create Private Threads and Manage Threads. |
| The bot dies by itself on Discloud | Not enough RAM. Add RAM, or use smaller files / videos. |
