// npm run unseal                          -> data/database.json  ->  data/database.unsealed.json (plain text)
// npm run unseal -- <sealed file> <out>   -> same for a snapshot in data/backups or a .sealed.json backup from Discord
//
// Only needed to go back to a bot version older than 2.4, which can't read sealed files
// (an old version would start with empty wallets). Stop the bot first. Needs the same .env (DATA_KEY).
// The output is readable by anyone: delete it once the old version has loaded it.
const fs = require('fs');
const path = require('path');
const vault = require('../src/vault.js');

// Writes the plain text of `input` to `output`. Throws NOT_SEALED, WRONG_KEY_OR_DAMAGED or OUTPUT_EXISTS; writes nothing then.
function unsealFile(input, output, key = vault.keyFromEnv()) {
  if (fs.existsSync(output)) throw new Error('OUTPUT_EXISTS');
  const text = vault.open(fs.readFileSync(input, 'utf8'), key);
  JSON.parse(text); // never write something an old version can't read
  fs.writeFileSync(output, text, { encoding: 'utf8', flag: 'wx' });
  return output;
}

function main() {
  const root = path.join(__dirname, '..');
  require('dotenv').config({ path: path.join(root, '.env'), quiet: true });
  const [inArg, outArg] = process.argv.slice(2);
  const input = path.resolve(inArg || path.join(root, 'data', 'database.json'));
  const output = path.resolve(outArg || path.join(root, 'data', 'database.unsealed.json'));
  const why = {
    DATA_KEY_MISSING: 'No DATA_KEY in .env. Use the same .env the bot had when it encrypted this file.',
    DATA_KEY_BAD: 'The DATA_KEY in .env is not valid. Use the .env copy you saved.',
    NOT_SEALED: 'This file is not encrypted. An old version can use it as it is.',
    WRONG_KEY_OR_DAMAGED: 'Cannot open the file: the DATA_KEY in .env does not match it, or the file is damaged.',
    OUTPUT_EXISTS: `${output} already exists. Delete or move it first, then run this again.`
  };
  try {
    unsealFile(input, output);
  } catch (err) {
    console.error('Could not decrypt:', why[err.message] || err.message);
    process.exit(1);
  }
  console.log(`Decrypted: ${output}`);
  console.log('Anyone can read this file (it has customer balances and voucher links). Delete it when you are done.');
  console.log('To go back to an old version: stop the bot > put the old code back > rename this file to data/database.json > start the bot');
}

if (require.main === module) main();

module.exports = { unsealFile };
