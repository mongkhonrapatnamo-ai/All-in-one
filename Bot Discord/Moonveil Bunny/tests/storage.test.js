// Shop data on disk: sealed with DATA_KEY, old plain files are moved over, damaged files stop the bot,
// and local snapshots keep the newest 48
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync } = require('child_process');

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'mv-store-'));
const file = path.join(dir, 'database.json');
// an old plain-text file, as the bot wrote it before sealing existed
fs.writeFileSync(file, JSON.stringify({ version: 2, wallets: { u1: { points: 70, deposited: 70, spent: 0 } }, ledger: [] }), 'utf8');
process.env.MOONVEIL_DB_PATH = file;
const db = require('../src/db.js');
const vault = require('../src/vault.js');

test('an old plain file loads with nothing lost and is saved sealed', () => {
  assert.equal(db.getWallet('u1').points, 70);
  const onDisk = fs.readFileSync(file, 'utf8');
  assert.ok(vault.isSealed(onDisk), 'file on disk is sealed after loading');
  assert.equal(JSON.parse(vault.open(onDisk)).wallets.u1.points, 70);
});

test('every change is written sealed', () => {
  db.changePoints('u2', 15, 'admin_add', { by: 'x' });
  const onDisk = fs.readFileSync(file, 'utf8');
  assert.ok(vault.isSealed(onDisk));
  assert.ok(!onDisk.includes('"wallets"'), 'no readable data on disk (base64 never has quotes)');
  assert.equal(JSON.parse(vault.open(onDisk)).wallets.u2.points, 15);
});

test('readDataFile refuses a damaged file and a file sealed with another key', () => {
  const bad = path.join(dir, 'bad.json');
  fs.writeFileSync(bad, '{broken', 'utf8');
  assert.throws(() => db.readDataFile(bad));
  fs.writeFileSync(bad, vault.seal('{"wallets":{}}', require('crypto').randomBytes(32)), 'utf8');
  assert.throws(() => db.readDataFile(bad), /WRONG_KEY_OR_DAMAGED/);
});

test('a damaged file stops the bot instead of starting with empty wallets', () => {
  const d2 = fs.mkdtempSync(path.join(os.tmpdir(), 'mv-broken-'));
  const f2 = path.join(d2, 'database.json');
  fs.writeFileSync(f2, '{"wallets": {"u1": {"points": 99', 'utf8');
  let code = 0;
  let said = '';
  try {
    execFileSync(process.execPath, ['-e', "require('./src/db.js')"], {
      cwd: path.join(__dirname, '..'), env: { ...process.env, MOONVEIL_DB_PATH: f2 }, stdio: 'pipe'
    });
  } catch (err) {
    code = err.status;
    said = String(err.stderr);
  }
  assert.equal(code, 1, 'process exits with code 1');
  assert.match(said, /data file is damaged/i, 'says why, in English');
  assert.equal(fs.readFileSync(f2, 'utf8'), '{"wallets": {"u1": {"points": 99', 'the damaged file is left untouched');
  assert.ok(fs.readdirSync(d2).some(n => n.startsWith('database.json.broken-')), 'a copy is kept');
});

// valid JSON that is not this shop's data: a newer or damaged envelope, or the wrong file copied over database.json
const NOT_SHOP_DATA = [
  ['an envelope from a newer version', JSON.stringify({ moonveil: 'sealed', v: 2, iv: 'a', tag: 'b', data: 'c' })],
  ['an envelope with an empty iv', JSON.stringify({ moonveil: 'sealed', v: 1, iv: '', tag: 'b', data: 'c' })],
  ['a damaged envelope header', JSON.stringify({ moonveil: 'sealee', v: 1, iv: 'a', tag: 'b', data: 'c' })],
  ['some other JSON file', JSON.stringify({ name: 'moonveil-bunny', version: '2.4.0' })],
  ['a JSON list', '[1,2,3]']
];

test('readDataFile refuses valid JSON that is not shop data', () => {
  const f = path.join(dir, 'other.json');
  for (const [what, text] of NOT_SHOP_DATA) {
    fs.writeFileSync(f, text, 'utf8');
    assert.throws(() => db.readDataFile(f), /NOT_SHOP_DATA/, what);
  }
});

test('a data file that is not shop data stops the bot and is left untouched', () => {
  for (const [what, text] of NOT_SHOP_DATA) {
    const d = fs.mkdtempSync(path.join(os.tmpdir(), 'mv-notshop-'));
    const f = path.join(d, 'database.json');
    fs.writeFileSync(f, text, 'utf8');
    let code = 0;
    let said = '';
    try {
      execFileSync(process.execPath, ['-e', "require('./src/db.js')"], {
        cwd: path.join(__dirname, '..'), env: { ...process.env, MOONVEIL_DB_PATH: f }, stdio: 'pipe'
      });
    } catch (err) {
      code = err.status;
      said = String(err.stderr);
    }
    assert.equal(code, 1, `${what}: process exits with code 1`);
    assert.match(said, /not this shop's data/i, `${what}: says why, in English`);
    assert.equal(fs.readFileSync(f, 'utf8'), text, `${what}: file left untouched`);
  }
});

test('no DATA_KEY stops the bot', () => {
  const d3 = fs.mkdtempSync(path.join(os.tmpdir(), 'mv-nokey-'));
  const env = { ...process.env, MOONVEIL_DB_PATH: path.join(d3, 'database.json') };
  delete env.DATA_KEY;
  let code = 0;
  let said = '';
  try {
    execFileSync(process.execPath, ['-e', "require('./src/db.js')"], { cwd: path.join(__dirname, '..'), env, stdio: 'pipe' });
  } catch (err) {
    code = err.status;
    said = String(err.stderr);
  }
  assert.equal(code, 1);
  assert.match(said, /no DATA_KEY in \.env/i, 'says why, in English');
  assert.equal(fs.existsSync(path.join(d3, 'database.json')), false, 'nothing is written without a key');
});

test('snapshots are sealed copies and only the newest 48 stay', () => {
  let last = null;
  for (let i = 0; i < 50; i++) last = db.snapshot('t');
  const snaps = fs.readdirSync(path.join(dir, 'backups'));
  assert.equal(snaps.length, 48);
  assert.ok(vault.isSealed(fs.readFileSync(last, 'utf8')));
});

test('each kind of snapshot has its own slots: restarts never push out the hourly history or a before-restore copy', () => {
  const snapDir = path.join(dir, 'backups');
  const count = tag => fs.readdirSync(snapDir).filter(f => new RegExp(`-${tag}(-\\d+)?\\.sealed$`).test(f)).length;
  db.snapshot('before-restore');
  for (let i = 0; i < 12; i++) db.snapshot('start'); // a restart loop
  assert.equal(count('t'), 48, 'the older kind keeps its 48');
  assert.equal(count('start'), 10, 'start copies keep the newest 10');
  assert.equal(count('before-restore'), 1);
  for (let i = 0; i < 50; i++) db.snapshot('hourly');
  assert.equal(count('hourly'), 48);
  assert.equal(count('before-restore'), 1, 'the copy made before a restore is still there');
});
