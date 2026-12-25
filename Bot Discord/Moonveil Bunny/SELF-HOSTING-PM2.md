# Run the shop bot on our own server PC (Windows + pm2)

Thai version: [โฮสต์เอง-pm2.md](โฮสต์เอง-pm2.md)

> **Simpler way (2.7.4):** the server zip needs no pm2. Run `build_bundle.ps1`, unzip `dist\MoonVeil-Bunny-<version>-server.zip` on the server and double-click `START-BOT.bat`; `AUTO-START-ON.bat` makes it start with Windows. See "What's new in 2.7.4" in [INSTALL.md](INSTALL.md). Use one way only, never both at once.

The shop no longer uses Discloud. `build_zip.ps1` and `discloud.config` are not needed (kept in case we move back).

**pm2** restarts the bot when it crashes. Windows **Task Scheduler** tells pm2 to start the bot when the PC boots (`pm2 startup` does not work on Windows).

Command names below are the ones English Discord shows. If your Discord is in Thai, you see the Thai name given in brackets.

## Before you start
- **One bot token can run in one place only.** Stop any test copy running on another PC first, or the bot answers twice and the balances split into two files.
- The server PC needs **Node.js 20 or newer** (the LTS from nodejs.org). Check with `node -v`.
- Set Windows not to sleep or hibernate (Settings > System > Power).
- If the Guard bot is running, add the shop bot with `/guard whitelist-add` first.

## 1. Move the files to the server PC
Copy the `Moonveil Bunny` folder to, for example, `C:\Bots\Moonveil Bunny`.
- **Do not** copy `node_modules` (step 2 installs it again).
- **Do not** copy `data` and `logs` from the test PC: they hold test data (fake balances).
- Move `.env` with a USB drive or a home file share. **Never send it through Discord or a chat.**

## 2. Install (once)
Open PowerShell in the bot folder and type:
```powershell
npm ci --omit=dev
```
```powershell
npm install -g pm2
```
```powershell
npm run setup
```
`npm run setup` puts a data encryption key (`DATA_KEY`) and the staff password into `.env`, then **shows the staff password on screen once**. Write it down somewhere safe.
- If the `.env` you moved already has a `DATA_KEY`, setup leaves it alone (a new key could not open the old data).
- When it is done, **copy the new `.env` to USB again**: it now holds the data key too.
- The bot will not start until this step is done.

## 3. Start the bot
```powershell
pm2 start ecosystem.config.js
```
```powershell
pm2 logs moonveil-bunny --lines 20
```
You should see `is online` and `[CMD] Registered commands in ...` (press Ctrl+C to leave the log view; the bot keeps running). Then save the list so pm2 remembers it:
```powershell
pm2 save
```

## 4. Start by itself when the PC boots
Open PowerShell with **Run as administrator**, using **the same Windows account that installed pm2**. Go to the bot folder and type:
```powershell
powershell -ExecutionPolicy Bypass -File .\pm2-boot-task.ps1
```
The script creates a Task Scheduler task named `Moonveil Bunny (pm2)` that runs `pm2 resurrect` 45 seconds after boot. It works even when nobody is logged in.

**Test it:** restart the PC, wait 1-2 minutes, then type `pm2 status`. `moonveil-bunny` should be `online`.

## Everyday commands
| What | Command |
|---|---|
| See the status | `pm2 status` |
| Watch the log live | `pm2 logs moonveil-bunny` |
| Restart | `pm2 restart moonveil-bunny` |
| Stop the bot | `pm2 stop moonveil-bunny` |

The log files are `logs\out.log` and `logs\error.log` in the bot folder. Console and log messages are in English.

## Update the bot to a new version
1. In Discord, run `/backup send_now` (`/สำรองข้อมูล ส่งตอนนี้`).
2. `pm2 stop moonveil-bunny`
3. Copy the new files over the old ones, **except** `.env`, `data` and `logs`.
4. `npm ci --omit=dev`
5. **Updating from a version before 2.4 (once):** run `npm run setup`, write down the staff password it shows, then copy `.env` to USB. If you skip this, the bot will not start. Later updates do not need it.
6. `pm2 restart moonveil-bunny`

If `ecosystem.config.js` changed, run `pm2 delete moonveil-bunny`, then `pm2 start ecosystem.config.js` and `pm2 save` instead of step 6.

## Go back to a version before 2.4
Versions before 2.4 cannot read the encrypted data file. If old code starts on the encrypted file, **every customer balance becomes 0**. Follow these steps exactly, in this order.
1. `pm2 stop moonveil-bunny`
2. While the 2.4 code is still there, run `npm run unseal`. You get a readable `data\database.unsealed.json` (it uses the same `.env`).
3. Put the old code back, **except** `.env`, `data` and `logs`, then `npm ci --omit=dev`.
4. Move `data\database.json` (the encrypted one) somewhere else, then rename `data\database.unsealed.json` to `data\database.json`.
5. `pm2 restart moonveil-bunny`

To use a copy from `data\backups` instead, in step 2 run `npm run unseal -- data\backups\<file name>.sealed data\database.unsealed.json`.
The decrypted file can be read by anyone (it has balances and voucher links). Do not pass it on, and delete the copies you do not use.

## Shop data
- `data\database.json` holds every balance, product and order. **Never delete it.** It is encrypted, so other programs cannot read it.
- The bot posts an encrypted backup to the backup channel every 24 hours by itself, and keeps a copy on this PC in `data\backups` every hour (the newest 48 hourly copies; copies made at start-up and before a restore are kept apart, 10 of each).
- If the data file is damaged, the bot stops and says how to restore in the log: copy the newest file in `data\backups` over `data\database.json`, then `pm2 restart moonveil-bunny`.
- Old backups (before 2.4) in the backup channel can still be read. Once the first `.sealed.json` backup is there, delete the old `.json` ones, and delete any `data\database.json.broken-*` you no longer need.
- If real data still lives on Discloud, bring it over with `/backup restore` (`/สำรองข้อมูล กู้คืน`) and attach the newest backup file (shop owner only).

## Keeping `.env` safe
- `.env` holds the bot token, the TrueMoney phone number, the data encryption key and the hashed staff password. Do not share it, do not upload it to GitHub, do not send it through Discord.
- **Keep a copy of `.env` on USB.** If the PC dies and the old `.env` is gone, no backup can be opened.
- Change the staff password (a staff member left, or the password leaked): `npm run setup -- --new-password`, then `pm2 restart moonveil-bunny`.
- Put a password on the server PC and do not let others use this account.
- If the token leaks: Developer Portal > Bot > **Reset Token**, put the new token in `.env`, then `pm2 restart moonveil-bunny`.

## If the bot does not come up
- `pm2 status` shows `errored`: it failed to start 10 times in a row, so pm2 stopped trying. See why with `pm2 logs moonveil-bunny --lines 50`.
- Wrong or reset token: fix `.env`, then `pm2 restart moonveil-bunny`.
- The log says `There is no DATA_KEY in .env yet` or `The staff password is not set`: run `npm run setup`, then `pm2 restart moonveil-bunny`.
- The log says `DATA_KEY does not match it`: put back the `.env` copy you saved (never make a new key over it).
- `Used disallowed intents`: turn on the intents the bot uses in Developer Portal > Bot (see INSTALL.md).
- Whether automatic voucher top-up works here: check `/system_check` (`/ตรวจระบบ`). A PC in Thailand is more likely to work than a host abroad.
