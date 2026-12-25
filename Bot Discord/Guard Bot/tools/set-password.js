// tools/set-password.js
// npm run setup                   -> puts the owner password for /guard into .env (if there is none yet)
// npm run setup -- --new-password -> makes a new password (the old one stops working once the bot restarts)
//
// The password is shown once, in this window. .env keeps only its hash.
const fs = require('fs');
const path = require('path');
const lock = require('../utils/adminLock');

async function plan(text, { newPassword = false } = {}) {
  if (!newPassword && lock.envHas(text, 'ADMIN_PASSWORD_HASH')) return { text, password: null };
  const password = lock.generatePassword();
  return { text: lock.upsertEnv(text, 'ADMIN_PASSWORD_HASH', await lock.hashPassword(password)), password };
}

// writes .env.tmp, then renames it over .env; on failure .env.tmp is deleted (it holds the token)
function writeEnvAtomic(envPath, text) {
  const tmp = envPath + '.tmp';
  try {
    fs.writeFileSync(tmp, text, 'utf8');
    fs.renameSync(tmp, envPath);
  } catch (err) {
    fs.rmSync(tmp, { force: true });
    throw err;
  }
}

async function main() {
  const envPath = path.join(__dirname, '..', '.env');
  if (!fs.existsSync(envPath)) {
    console.error('No .env file in the Guard bot folder. Add .env (with DISCORD_BOT_TOKEN) first, then run this again.');
    process.exit(1);
  }
  const before = fs.readFileSync(envPath, 'utf8');
  const r = await plan(before, { newPassword: process.argv.includes('--new-password') });
  if (!r.password) {
    console.log('An owner password is already set. To change it, run: npm run setup -- --new-password');
    return;
  }
  writeEnvAtomic(envPath, r.text);
  const line = '='.repeat(48);
  console.log('');
  console.log('Owner password for the Guard bot (shown only once):');
  console.log('');
  console.log('    ' + line);
  console.log('        ' + r.password);
  console.log('    ' + line);
  console.log('');
  console.log('Keep a copy somewhere safe. Never send it in a chat or a Discord channel.');
  console.log('This is not the shop bot password. You type it the first time you use /guard in each 30 minutes.');
  console.log('Then restart the bot (pm2 restart or npm start).');
}

if (require.main === module) {
  main().catch((err) => {
    console.error('Could not set the password:', err.message);
    process.exit(1);
  });
}

module.exports = { plan, writeEnvAtomic };
