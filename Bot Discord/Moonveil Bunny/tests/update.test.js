// tools/update.js: puts a newer version into an installed bot folder (UPDATE-BOT.bat), keeping .env, data and logs
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawn } = require('child_process');
const up = require('../tools/update.js');

const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'mvupd-'));
function write(dir, name, text) {
  const file = path.join(dir, name);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, text);
}
const read = (dir, name) => fs.readFileSync(path.join(dir, name), 'utf8');
const pkg = version => JSON.stringify({ name: 'moonveil-bunny', version });

// an installed bot (old) and an unzipped newer version (new)
function folders(oldVersion = '2.7.4', newVersion = '2.7.5') {
  const to = tmp();
  write(to, 'package.json', pkg(oldVersion));
  write(to, 'src/index.js', 'old index');
  write(to, 'src/gone-in-new.js', 'old only');
  write(to, 'START-BOT.bat', 'old bat');
  write(to, '.env', 'DISCORD_TOKEN=secret');
  write(to, 'data/database.json', 'shop data');
  write(to, 'logs/bot.log', 'old log');
  const from = tmp();
  write(from, 'package.json', pkg(newVersion));
  write(from, 'src/index.js', 'new index');
  write(from, 'src/new-file.js', 'new only');
  write(from, 'START-BOT.bat', 'new bat');
  write(from, 'UPDATE-BOT.bat', 'updater');
  return { from, to };
}
const quiet = { log: () => {} };

test('update: new code goes in, .env, data and logs stay, the old code is kept in previous-version', async () => {
  const { from, to } = folders();
  const r = await up.updateFolder({ from, to, stopBot: async () => false, startBot: async () => {}, ...quiet });
  assert.equal(r.result, 'updated');
  assert.equal(r.oldVersion, '2.7.4');
  assert.equal(r.newVersion, '2.7.5');
  assert.equal(read(to, 'src/index.js'), 'new index');
  assert.equal(read(to, 'src/new-file.js'), 'new only');
  assert.ok(!fs.existsSync(path.join(to, 'src', 'gone-in-new.js')), 'the src folder is the new one as a whole');
  assert.equal(read(to, 'UPDATE-BOT.bat'), 'updater');
  assert.equal(read(to, '.env'), 'DISCORD_TOKEN=secret');
  assert.equal(read(to, 'data/database.json'), 'shop data');
  assert.equal(read(to, 'logs/bot.log'), 'old log');
  assert.equal(JSON.parse(read(to, 'package.json')).version, '2.7.5');
  assert.equal(read(to, 'previous-version/src/index.js'), 'old index');
  assert.equal(JSON.parse(read(to, 'previous-version/package.json')).version, '2.7.4');
  assert.ok(!fs.existsSync(path.join(to, 'previous-version', '.env')), 'secrets are never copied around');
});

test('update: the same or an older version changes nothing', async () => {
  for (const v of ['2.7.4', '2.7.3', '2.6.9']) {
    const { from, to } = folders('2.7.4', v);
    const r = await up.updateFolder({ from, to, stopBot: async () => { throw new Error('must not stop'); }, startBot: async () => {}, ...quiet });
    assert.equal(r.result, 'current', v);
    assert.equal(read(to, 'src/index.js'), 'old index');
    assert.ok(!fs.existsSync(path.join(to, 'previous-version')));
  }
  assert.equal(up.newer('2.10.0', '2.9.9'), true);
  assert.equal(up.newer('2.7.5', '2.7.5'), false);
});

test('update: a folder that is not this bot is refused', async () => {
  const { from } = folders();
  const to = tmp();
  write(to, 'package.json', JSON.stringify({ name: 'something-else', version: '1.0.0' }));
  write(to, 'src/index.js', 'not ours');
  await assert.rejects(up.updateFolder({ from, to, stopBot: async () => false, startBot: async () => {}, ...quiet }), /NOT_BOT_FOLDER/);
  assert.equal(read(to, 'src/index.js'), 'not ours');
});

test('update: a running bot is stopped before any file changes and started again after', async () => {
  const { from, to } = folders();
  const order = [];
  const r = await up.updateFolder({
    from, to, ...quiet,
    stopBot: async () => { order.push(`stop:${read(to, 'src/index.js')}`); return true; },
    startBot: async () => { order.push(`start:${read(to, 'src/index.js')}`); }
  });
  assert.equal(r.wasRunning, true);
  assert.deepEqual(order, ['stop:old index', 'start:new index']);
});

test('update: a bot that will not stop means nothing is changed', async () => {
  const { from, to } = folders();
  await assert.rejects(up.updateFolder({
    from, to, ...quiet, stopBot: async () => { throw new Error('STILL_RUNNING'); }, startBot: async () => {}
  }), /STILL_RUNNING/);
  assert.equal(read(to, 'src/index.js'), 'old index');
});

test('update: a failure half way puts the old version back, and starts the old bot again', async () => {
  const { from, to } = folders();
  let n = 0;
  const started = [];
  await assert.rejects(up.updateFolder({
    from, to, ...quiet,
    stopBot: async () => true,
    startBot: async () => { started.push(read(to, 'src/index.js')); },
    copy: (a, b) => { if (++n === 3) throw new Error('disk full'); fs.cpSync(a, b, { recursive: true }); }
  }), /disk full/);
  assert.equal(read(to, 'src/index.js'), 'old index');
  assert.equal(read(to, 'START-BOT.bat'), 'old bat');
  assert.equal(JSON.parse(read(to, 'package.json')).version, '2.7.4');
  assert.ok(!fs.existsSync(path.join(to, 'UPDATE-BOT.bat')), 'nothing new left behind');
  assert.equal(read(to, '.env'), 'DISCORD_TOKEN=secret');
  assert.deepEqual(started, ['old index']);
});

test('update from the command line, with no bot running', async () => {
  const { from, to } = folders();
  const r = await new Promise(resolve => {
    const child = spawn(process.execPath, [path.join(__dirname, '..', 'tools', 'update.js'), '--from', from, '--to', to], {
      env: { ...process.env, MOONVEIL_LOCK_PORT: String(45000 + Math.floor(Math.random() * 4000)) }, stdio: ['ignore', 'pipe', 'pipe']
    });
    let out = '';
    child.stdout.on('data', d => { out += d; });
    child.stderr.on('data', d => { out += d; });
    child.on('exit', code => resolve({ code, out }));
  });
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /2\.7\.4 -> 2\.7\.5/);
  assert.equal(read(to, 'src/index.js'), 'new index');
});

test('update: a package.json saved with a byte order mark (Windows tools add one) is still this bot', () => {
  const dir = tmp();
  write(dir, 'package.json', '\uFEFF' + pkg('2.7.4'));
  assert.equal(up.versionOf(dir), '2.7.4');
});
