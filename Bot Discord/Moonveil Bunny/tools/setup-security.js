// npm run setup                  -> adds DATA_KEY (data encryption key) and a staff password to .env when missing
// npm run setup -- --new-password -> makes a new staff password (the old one stops working)
//
// The password is shown ONCE, here in your own terminal. .env keeps only its hash.
// DATA_KEY is never replaced: a new key would make the shop data and every backup unreadable.
// When the data is already sealed and .env has no usable DATA_KEY (lost or broken .env), setup refuses:
// only the .env copy from USB can open that data.
const fs = require('fs');
const path = require('path');
const lock = require('../src/adminLock.js');
const vault = require('../src/vault.js');

// true when the data folder holds a sealed database.json or any sealed snapshot in backups/
function hasSealedData(dataDir) {
  try {
    const db = path.join(dataDir, 'database.json');
    if (fs.existsSync(db) && vault.isSealed(fs.readFileSync(db, 'utf8'))) return true;
    const snaps = path.join(dataDir, 'backups');
    return fs.existsSync(snaps) && fs.readdirSync(snaps).some(f => f.endsWith('.sealed'));
  } catch {
    return false;
  }
}

// write to .env.tmp then rename; on failure the .tmp (token + key inside) is deleted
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

// Throws KEY_LOST (no DATA_KEY) or KEY_BAD (not 32 bytes) when dataSealed: a new key could never open that data.
async function plan(text, { newPassword = false, dataSealed = false } = {}) {
  let out = text;
  let addedKey = false;
  let password = null;
  const raw = lock.envGet(out, 'DATA_KEY');
  const keyState = !raw ? 'missing' : Buffer.from(raw, 'base64').length === 32 ? 'ok' : 'bad';
  if (keyState !== 'ok') {
    if (dataSealed) throw new Error(keyState === 'missing' ? 'KEY_LOST' : 'KEY_BAD');
    out = lock.upsertEnv(out, 'DATA_KEY', vault.newKey());
    addedKey = true;
  }
  if (newPassword || !lock.envHas(out, 'ADMIN_PASSWORD_HASH')) {
    password = lock.generatePassword();
    out = lock.upsertEnv(out, 'ADMIN_PASSWORD_HASH', await lock.hashPassword(password));
  }
  return { text: out, addedKey, password };
}

async function main() {
  const envPath = path.join(__dirname, '..', '.env');
  if (!fs.existsSync(envPath)) {
    console.error('No .env file in the bot folder. Add .env (with DISCORD_TOKEN) first, then run this again.');
    process.exit(1);
  }
  const before = fs.readFileSync(envPath, 'utf8');
  let r;
  try {
    r = await plan(before, {
      newPassword: process.argv.includes('--new-password'),
      dataSealed: hasSealedData(path.join(__dirname, '..', 'data'))
    });
  } catch (err) {
    if (err.message !== 'KEY_LOST' && err.message !== 'KEY_BAD') throw err;
    console.error(err.message === 'KEY_LOST'
      ? 'The shop data is already encrypted, but .env has no DATA_KEY.'
      : 'The shop data is already encrypted, but the DATA_KEY in .env is broken.');
    console.error('Put back the .env copy you saved on USB, then start the bot again. (Setup will not make a new key: a new key cannot open the old data.)');
    console.error('.env was not changed.');
    process.exit(1);
  }
  if (r.text !== before) writeEnvAtomic(envPath, r.text);

  console.log('');
  console.log(r.addedKey
    ? '[1] Made a data encryption key (DATA_KEY) and put it in .env'
    : '[1] DATA_KEY is already there; not changed');
  if (r.password) {
    const line = '='.repeat(48);
    console.log('[2] Staff password for the shop bot (shown only once):');
    console.log('');
    console.log('    ' + line);
    console.log('        ' + r.password);
    console.log('    ' + line);
    console.log('');
    console.log('    Keep a copy somewhere safe (a password manager, for example). Never send it in a chat or a Discord channel.');
    console.log('    .env keeps only its hash. If you forget it, run: npm run setup -- --new-password');
  } else {
    console.log('[2] A staff password is already set. To change it, run: npm run setup -- --new-password');
  }
  console.log('');
  console.log('Important: copy the .env file to a USB drive or another safe place.');
  console.log('           If .env is lost, the shop data and every backup can never be opened again.');
  console.log('Then restart the bot (pm2 restart moonveil-bunny or npm start).');
}

if (require.main === module) {
  main().catch(err => {
    console.error('Setup failed:', err.message);
    process.exit(1);
  });
}

module.exports = { plan, hasSealedData, writeEnvAtomic };
