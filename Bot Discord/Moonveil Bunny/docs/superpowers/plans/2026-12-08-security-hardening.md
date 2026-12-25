# Security Hardening (shop bot + Guard Bot) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Keep shop data and top-ups safe (encrypted storage and backups, no lost vouchers, no reused slips) and lock every staff action in both bots behind a strong password.

**Architecture:** A small `vault.js` seals the shop database and its backups with AES-256-GCM, using a key (`DATA_KEY`) kept in `.env`. A shared `adminLock` module checks a scrypt password hash (`ADMIN_PASSWORD_HASH` in `.env`). Each staff member unlocks for 30 minutes through a Discord pop-up. A setup script writes both values into `.env` on the owner's own machine, so the password never passes through chat.

**Tech Stack:** Node.js `crypto` (aes-256-gcm, scrypt, randomBytes), discord.js v14 modals, `node:test`. No new npm packages.

**Spec:** the user's request of 2026-12-08 ("remove test money, store all data safely, safe customer top-ups, points must not go missing, both bots need a hard password"). The user handed every design choice to Claude. The choices are recorded in Decisions below.

## Decisions (Claude's calls, user delegated)

- **Password meaning:** staff actions need the password. Customer actions never do. That covers staff slash commands, approve/reject, ticket staff buttons, order queue buttons, restore and `/guard`. One unlock lasts 30 minutes. After 5 wrong tries the person is locked out for 15 minutes, and every wrong try goes to the system log.
- **One password per bot**, generated as 24 random characters in 6 groups (about 140 bits). Only the scrypt hash is stored, in that bot's `.env`. The setup script prints the password once in the owner's terminal.
- **Data key** lives in `.env` as `DATA_KEY`, so pm2 can still start the bot unattended after a reboot. Losing `.env` means losing the data and every sealed backup, so the guides say to keep a copy of `.env` on USB.
- **Guard Bot data** (whitelist and settings: only IDs) is not encrypted. Only the password lock is added there.
- **Slip duplicates** are caught by the SHA-256 of the image bytes. A re-screenshot of the same slip is not caught. Reading the slip QR code would need new packages, so it is left out of this plan.

## Global Constraints

- Shop bot: Node >= 20 (`node --env-file` needs 20.6+). Guard Bot: Node >= 18.17.
- No new npm dependencies in either bot.
- Never print or log `DATA_KEY`, `ADMIN_PASSWORD_HASH`, the token or the password. The one exception is the setup script showing the new password once.
- Every new shop text key goes into both `locales/th.json` and `locales/en.json`. English has no Thai, and the `:emoji:` parity test keeps passing.
- Files are not a git repo: no commit steps. The user commits only when they ask.
- Do not touch ซาเนะ, `E:\Bot Discord\bot` or the backup folders.

## Review Focus

1. The existing plaintext `data/database.json` must load and be rewritten sealed with nothing lost. Old plaintext backup files must still restore. (Task 2, Task 3 tests)
2. A missing or changed `DATA_KEY`, or a damaged file, must stop the bot with a clear message. It must never start empty or overwrite the file. (Task 2 tests)
3. A staff member whose 30 minutes end between "ยืนยัน" and submitting the amount pop-up gets no points credited and sees a clear message. (Task 7 test: modal ids are staff actions)
4. A customer must never be asked for the password on customer buttons (buy, pay ticket, open ticket, my orders). (Task 7 test)
5. Running setup twice must never replace an existing `DATA_KEY`. (Task 6 test)

---

### Task 1: vault (sealing)

**Files:** Create `src/vault.js`, `tests/vault.test.js`, `tests/test.env`. Modify `package.json` (test script uses `node --env-file=tests/test.env --test ...`).

**Interfaces:**
- Produces: `newKey(): string` (base64 of 32 bytes). `keyFromEnv(): Buffer` (throws `Error('DATA_KEY_MISSING')` / `Error('DATA_KEY_BAD')`). `seal(text: string, key?: Buffer): string`. `open(text: string, key?: Buffer): string` (throws `Error('WRONG_KEY_OR_DAMAGED')`). `isSealed(text: string): boolean`.
- Envelope: `{"moonveil":"sealed","v":1,"iv":<b64 12>,"tag":<b64 16>,"data":<b64>}`, AAD `moonveil:v1`.

- [ ] Tests: seal then open gives the same text. A changed byte throws `WRONG_KEY_OR_DAMAGED`. A different key throws the same. `isSealed` is false for plain JSON and true for a sealed string. `keyFromEnv` throws `DATA_KEY_MISSING` with an empty env and `DATA_KEY_BAD` when the key is 16 bytes.
- [ ] Run `npm test`: the new tests fail.
- [ ] Implement `src/vault.js`. `tests/test.env` holds a fixed test `DATA_KEY` and a test `ADMIN_PASSWORD_HASH`.
- [ ] Run `npm test`: all pass.

### Task 2: sealed database, stop on damage, local snapshots

**Files:** Modify `src/db.js`, `src/index.js`. Create `tests/storage.test.js`.

**Interfaces:**
- Consumes: vault (Task 1).
- Produces: `readDataFile(file: string): object` (throws on a damaged file or wrong key). `snapshot(tag: string): string|null` writes `data/backups/database-YYYYMMDD-HHmm-<tag>.sealed`, keeps the newest 48, and returns the path.
- `load()`: a sealed file is opened. A plaintext legacy file is parsed and saved sealed. Any failure copies the file to `.broken-<time>`, prints a Thai message naming `data/backups` and `/สำรองข้อมูล กู้คืน`, then `process.exit(1)`. It never resets. A missing `DATA_KEY` prints "รัน `npm run setup`" and exits.
- `save()` writes `seal(JSON.stringify(data))`, atomically as before.
- index.js: `db.snapshot('start')` at start, then `setInterval(() => db.snapshot('hourly'), 3600e3).unref()`.

- [ ] Tests (own process, `MOONVEIL_DB_PATH` set to a temp file holding legacy plaintext with one wallet of 70 points): after require, `getWallet(id).points === 70` and the file on disk `isSealed`. `readDataFile` on `"{broken"` throws. 50 calls to `snapshot('t')` leave 48 files.
- [ ] Run: fail. Implement. Run: pass.

### Task 3: sealed Discord backups

**Files:** Modify `src/features/admin.js`, `locales/th.json`, `locales/en.json`, `tests/features.test.js`.

**Interfaces:**
- Produces: `parseBackup(text: string): object` (sealed or legacy plaintext; throws `Error('WRONG_KEY')` when sealed with another key, and `Error('BAD')` when it is not a backup).
- `backupFile()` sends `seal(...)` as `moonveil-backup-<stamp>.sealed.json`. Restore uses `parseBackup`. `WRONG_KEY` replies with the new key `bk.wrongKey`. `confirmRestore` calls `db.snapshot('before-restore')`.

- [ ] Tests: a sealed backup round-trips through `parseBackup`, legacy plaintext is accepted, and another key gives `WRONG_KEY`.
- [ ] Run: fail. Implement. Run: pass.

### Task 4: crash-safe automatic vouchers

**Files:** Modify `src/db.js`, `src/features/wallet.js`, `src/index.js`, locales, `tests/features.test.js`.

**Interfaces:**
- Produces: `db.finishRedeem(id, amount, note): { tx, request }`. It is atomic, needs status `redeeming` (throws `NOT_REDEEMING`), writes a ledger `topup` with ref = id, and sets the request to `approved`, `by: 'auto'`. Also `db.redeemingRequests(): request[]` and `wallet.recoverRedeeming(client): Promise<number>`.
- `redeem()` in auto mode creates the request with `status: 'redeeming'` **before** calling TrueMoney:
  - every "send to staff" branch sets status `pending` plus the reason, then posts the review;
  - hard failures set `failed`;
  - success calls `finishRedeem`.
- On ClientReady, `recoverRedeeming` turns each `redeeming` request into `pending` with reason `w.why.crash` ("บอทดับระหว่างรับซอง ตรวจในแอป TrueMoney ก่อนยืนยัน"), posts it for review and DMs the customer `w.dmRecovered`.

- [ ] Tests: `voucherSeen(code)` is true while a request is redeeming. `finishRedeem` credits once, and a second call throws `NOT_REDEEMING`. `recoverRedeeming` with a fake client whose `channels.fetch` resolves null returns 1 and leaves the request `pending` with the reason set.
- [ ] Run: fail. Implement. Run: pass.

### Task 5: duplicate slips

**Files:** Modify `src/db.js`, `src/features/wallet.js`, locales, `tests/features.test.js`.

**Interfaces:**
- Produces: `db.slipSeen(hash: string): request|null`. It matches `slipHash` only on requests that are `pending` or `approved`.
- `slip()`: `deferReply` first, download the attachment (8 MB cap), compute sha256 and check `slipSeen`. A match replies `w.slipDup` with the old request id and sends `S.warn` to the system log. Otherwise create the request with `slipHash` and attach the downloaded buffer. A failed download replies `w.slipFetch`.

- [ ] Tests: `slipSeen` finds pending and approved requests, and ignores rejected and failed ones.
- [ ] Run: fail. Implement. Run: pass.

### Task 6: password module and setup script (shop)

**Files:** Create `src/adminLock.js`, `tools/setup-security.js`, `tests/adminLock.test.js`. Modify `package.json` (`"setup": "node tools/setup-security.js"`).

**Interfaces:**
- Produces:
  - `generatePassword(): string` (6 groups of 4 from `ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789`, joined by `-`);
  - `hashPassword(pw): Promise<string>` (`scrypt$16384$8$1$<salt b64>$<hash b64>`);
  - `verifyPassword(pw, stored): Promise<boolean>` (timing-safe);
  - `isValidHash(stored): boolean`;
  - `createLock({ hash, unlockMs = 30*60e3, maxTries = 5, lockoutMs = 15*60e3, now = Date.now })`, which returns `{ isUnlocked(uid), tryUnlock(uid, pw): Promise<{ ok, left, lockedForMs }>, lockNow(uid) }`;
  - `upsertEnv(text, key, value): string` (keeps other lines and CRLF).
- Setup script: needs `.env` beside `package.json`. It adds `DATA_KEY` only when missing, and adds `ADMIN_PASSWORD_HASH` when missing or with `--new-password`. It prints the new password once and the "copy .env to USB" warning. It never prints other values.

- [ ] Tests:
  - the password matches `/^([A-HJ-NP-Za-km-z2-9]{4}-){5}[A-HJ-NP-Za-km-z2-9]{4}$/`, and 100 passwords are all different;
  - verify is true for the right password and false for a wrong one;
  - an unlock expires after 30 minutes (injected clock);
  - after 5 wrong tries the right password is refused until 15 minutes pass;
  - `upsertEnv` replaces an existing key, appends a missing one and keeps `\r\n`;
  - running setup logic twice keeps the first `DATA_KEY`.
- [ ] Run: fail. Implement. Run: pass.

### Task 7: password gate in the shop bot

**Files:** Modify `src/perms.js`, `src/index.js`, locales (`lock.*`, guide admin page line), `tests/features.test.js`.

**Interfaces:**
- Consumes: `createLock` (Task 6).
- Produces: `P.isStaffAction(i): boolean`, true for:
  - a chat command where `needFor` is not null;
  - buttons `^(rq:(ok|no):|restore:ok$|ord:(take|done|cancel):|tk:(price|paid|done|close|closeok)$)`;
  - modals `^(rq:(okm|nom):|ord:cancelm:|tk:pricemodal$|ann:(post|edit)$|tpl:modal$)`.
- Router order: the spam guard runs first. Then `lock:open` (button) opens the password pop-up and `lock:modal` (pop-up) runs `tryUnlock`. Then, if `isStaffAction(i) && (P.isStaff(i) || P.isOwner(i)) && !lock.isUnlocked(uid)`:
  - a command or button shows the password pop-up;
  - a modal submit replies `lock.expired` with a `lock:open` button.
- Startup exits with a Thai message when `ADMIN_PASSWORD_HASH` is missing or invalid.
- Replies use keys `lock.ok`, `lock.wrong`, `lock.locked` and `lock.expired`. Every wrong try and every lockout goes to `S.warn` with the user id. Every unlock goes to `S.info`.

- [ ] Tests with fake interaction objects:
  - `isStaffAction` is true for `/เงิน`, `rq:ok:R00001`, `rq:okm:R00001` and `tk:close`;
  - it is false for `/ร้านค้า`, `buy:P1`, `buyok:P1`, `tk:pay`, `tk:payok:50`, `tk:open`, `ord:mine` and `topup:open`.
- [ ] Run: fail. Implement. Run: pass.

### Task 8: password gate in the Guard Bot

**Files** (all under `E:\Bot Discord\Guard Bot`):
- Create `utils/adminLock.js` (same module as Task 6), `tools/set-password.js`, `tests/adminLock.test.js`.
- Modify `config/env.js` (require a valid `ADMIN_PASSWORD_HASH`), `modules/commands.js`, `index.js`, `package.json` (`"setup"`), `README.md`.

**Interfaces:**
- `createCommandHandler({ guildId, whitelist, settings, lock })`. After the owner check, a locked owner gets the pop-up `guard:unlock`. `handleInteraction` also handles that modal submit. Wrong tries and lockouts go to `logAction` and to `sendAlert` in the Guard log room.

- [ ] Tests: the same `adminLock` tests as Task 6, plus `validateEnv` throws when `ADMIN_PASSWORD_HASH` is missing.
- [ ] Run `npm test` in the Guard Bot: fail. Implement. Run: pass.

### Task 9: guides and final check

**Files:** Modify `เริ่มต้นใช้งาน.md`, `โฮสต์เอง-pm2.md`, `วิธีติดตั้ง.md`, Guard `README.md`.

- [ ] Add a security section covering:
  - `npm run setup` in each bot folder, and where the password shows;
  - keeping a copy of `.env` safe (it now holds `DATA_KEY`);
  - the 30-minute unlock and 5-try lockout;
  - `--new-password` to change a password;
  - what the duplicate-slip check does and does not catch.
- [ ] Run `npm test` in both bots and `node --check` on every changed file. Load the shop data with a scratch copy of the real database to confirm that migration works.
