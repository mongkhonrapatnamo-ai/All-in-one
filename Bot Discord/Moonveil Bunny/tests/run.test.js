// tools/run.js: the one-click launcher for your own server (START-BOT.bat / start.sh)
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawn } = require('child_process');
const run = require('../tools/run.js');

const LAUNCHER = path.join(__dirname, '..', 'tools', 'run.js');
const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'mvrun-'));
function write(dir, name, text) {
  const file = path.join(dir, name);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, text);
}
const READY_ENV = 'DISCORD_TOKEN=abc\nDATA_KEY=k\nADMIN_PASSWORD_HASH=h\n';
const freePort = () => 41000 + Math.floor(Math.random() * 4000);

// runs the launcher on folder `dir` with no keyboard (as in a service), returns { code, out }
function launch(dir, env = {}) {
  return new Promise(resolve => {
    const args = env.MOONVEIL_ARGS ? env.MOONVEIL_ARGS.split(" ") : [];
    const child = spawn(process.execPath, [LAUNCHER, ...args], {
      env: { ...process.env, MOONVEIL_ROOT: dir, MOONVEIL_LOCK_PORT: String(freePort()), MOONVEIL_RESTART_DELAY: '10', ...env },
      stdio: [env.MOONVEIL_INPUT ? 'pipe' : 'ignore', 'pipe', 'pipe']
    });
    if (env.MOONVEIL_INPUT) child.stdin.end(env.MOONVEIL_INPUT);
    let out = '';
    child.stdout.on('data', d => { out += d; });
    child.stderr.on('data', d => { out += d; });
    child.on('exit', code => resolve({ code, out }));
  });
}

test('folder check: shop data without .env is refused, since only its own .env opens it', () => {
  const d = tmp();
  write(d, 'data/database.json', 'sealed');
  assert.equal(run.checkFolder(d).problem, 'NO_ENV_HAS_DATA');
});

test('folder check: a new folder needs .env, and .env needs the bot token', () => {
  const d = tmp();
  assert.equal(run.checkFolder(d).problem, 'NO_ENV');
  write(d, '.env', 'DISCORD_TOKEN=\nOWNER_IDS=\n');
  assert.equal(run.checkFolder(d).problem, 'NO_TOKEN');
});

test('folder check: a token without key or password needs setup; packages are checked too', () => {
  const d = tmp();
  write(d, '.env', 'DISCORD_TOKEN=abc\n');
  let c = run.checkFolder(d);
  assert.equal(c.problem, null);
  assert.equal(c.needsSetup, true);
  write(d, '.env', READY_ENV);
  c = run.checkFolder(d);
  assert.equal(c.needsSetup, false);
  assert.equal(c.needsPackages, true);
  write(d, 'node_modules/discord.js/package.json', '{}');
  assert.equal(run.checkFolder(d).needsPackages, false);
});

test('restart rule: a clean stop ends, a crash starts it again, too many quick crashes in a row give up', () => {
  const p = run.policy({ quickMs: 30000, maxQuick: 3 });
  assert.equal(p.onExit(1, 1000), 'restart');
  assert.equal(p.onExit(1, 1000), 'restart');
  assert.equal(p.onExit(1, 120000), 'restart', 'a long run is not a quick crash, and starts the count again');
  assert.equal(p.onExit(1, 1000), 'restart');
  assert.equal(p.onExit(1, 1000), 'restart');
  assert.equal(p.onExit(1, 1000), 'give-up');
  assert.equal(run.policy().onExit(0, 1000), 'stop');
});

test('only one launcher runs at a time on a machine', async () => {
  const port = freePort();
  const first = await run.holdLock(port);
  assert.ok(first, 'the first one gets the lock');
  assert.equal(await run.holdLock(port), null, 'a second one is told the bot already runs');
  first.close();
});

test('the launcher stops at a folder problem and never starts the bot', async () => {
  const d = tmp();
  write(d, 'data/database.json', 'sealed');
  write(d, 'fake-bot.js', `require('fs').writeFileSync(${JSON.stringify(path.join(d, 'ran'))}, '1');`);
  const r = await launch(d, { MOONVEIL_MAIN: 'fake-bot.js' });
  assert.equal(r.code, 1);
  assert.ok(!fs.existsSync(path.join(d, 'ran')), 'the bot did not start');
  assert.match(r.out, /\.env/);
});

test('a new folder gets .env from the template, then asks for the token', async () => {
  const d = tmp();
  write(d, '.env.example', 'DISCORD_TOKEN=\n');
  const r = await launch(d, { MOONVEIL_MAIN: 'fake-bot.js' });
  assert.equal(r.code, 1);
  assert.ok(fs.existsSync(path.join(d, '.env')), '.env made from .env.example');
  assert.match(r.out, /DISCORD_TOKEN/);
});

test('the launcher runs the bot, starts it again after a crash, and gives up after quick crashes', async () => {
  const d = tmp();
  write(d, '.env', READY_ENV);
  write(d, 'node_modules/discord.js/package.json', '{}');
  const count = path.join(d, 'count.txt');
  write(d, 'fake-bot.js', `require('fs').appendFileSync(${JSON.stringify(count)}, 'x'); process.exit(1);`);
  const r = await launch(d, { MOONVEIL_MAIN: 'fake-bot.js', MOONVEIL_MAX_QUICK: '3' });
  assert.equal(r.code, 1);
  assert.equal(fs.readFileSync(count, 'utf8').length, 3, 'ran 3 times, then gave up');
  assert.match(r.out, /DISCORD_TOKEN|token/i, 'says what to check');
});

test('the launcher ends when the bot stops cleanly', async () => {
  const d = tmp();
  write(d, '.env', READY_ENV);
  write(d, 'node_modules/discord.js/package.json', '{}');
  const count = path.join(d, 'count.txt');
  write(d, 'fake-bot.js', `require('fs').appendFileSync(${JSON.stringify(count)}, 'x'); process.exit(0);`);
  const r = await launch(d, { MOONVEIL_MAIN: 'fake-bot.js' });
  assert.equal(r.code, 0);
  assert.equal(fs.readFileSync(count, 'utf8').length, 1);
});

test('first start writes .env from the template with the pasted token and phone, and never overwrites one', () => {
  const d = tmp();
  write(d, '.env.example', '# keep secret\nDISCORD_TOKEN=\nTRUEMONEY_PHONE=\nOWNER_IDS=\n');
  run.writeFirstEnv(d, { token: 'AAA.BBB.CCC', phone: '0812345678' });
  const text = fs.readFileSync(path.join(d, '.env'), 'utf8');
  assert.match(text, /^DISCORD_TOKEN=AAA\.BBB\.CCC$/m);
  assert.match(text, /^TRUEMONEY_PHONE=0812345678$/m);
  assert.match(text, /^OWNER_IDS=$/m);
  assert.throws(() => run.writeFirstEnv(d, { token: 'x' }), /exists/);
});

test('token check: a bot token has three parts; a phone has 10 digits', () => {
  assert.equal(run.looksLikeToken('MTIzNDU2Nzg5MDEyMzQ1Njc4.GaBcDe.abcdefghijklmnopqrstuvwxyz0123'), true);
  assert.equal(run.looksLikeToken('hello'), false);
  assert.equal(run.looksLikeToken(''), false);
  assert.equal(run.cleanPhone('081-234-5678'), '0812345678');
  assert.equal(run.cleanPhone('12345'), null);
});

test('stop: --stop asks a running launcher to shut the bot down cleanly, and the log file keeps the bot output', async () => {
  const d = tmp();
  write(d, '.env', READY_ENV);
  write(d, 'node_modules/discord.js/package.json', '{}');
  const flag = path.join(d, 'shutdown.txt');
  write(d, 'fake-bot.js', `console.log('bot says hi');
process.on('message', m => { if (m === 'shutdown') { require('fs').writeFileSync(${JSON.stringify(flag)}, '1'); process.exit(0); } });
setInterval(() => {}, 1000);`);
  const port = String(freePort());
  const running = launch(d, { MOONVEIL_MAIN: 'fake-bot.js', MOONVEIL_LOCK_PORT: port });
  const logFile = path.join(d, 'logs', 'bot.log');
  for (let i = 0; i < 100 && !(fs.existsSync(logFile) && fs.readFileSync(logFile, 'utf8').includes('bot says hi')); i++) {
    await new Promise(r => setTimeout(r, 50));
  }
  const stopper = await launch(d, { MOONVEIL_LOCK_PORT: port, MOONVEIL_ARGS: '--stop' });
  assert.equal(stopper.code, 0, stopper.out);
  const r = await running;
  assert.equal(r.code, 0);
  assert.ok(fs.existsSync(flag), 'the bot got the shutdown message');
  assert.match(fs.readFileSync(logFile, 'utf8'), /bot says hi/);
});

test('the real bot listens for the launcher stop message and shuts down the same way as Ctrl+C', () => {
  const src = fs.readFileSync(path.join(__dirname, '..', 'src', 'index.js'), 'utf8');
  assert.match(src, /process\.on\('message',\s*m\s*=>\s*\{\s*if \(m === 'shutdown'\) shutdown\(\);\s*\}\)/);
});

test('--check says whether the folder can start without a keyboard, and changes nothing', async () => {
  const d = tmp();
  let r = await launch(d, { MOONVEIL_ARGS: '--check' });
  assert.equal(r.code, 1);
  assert.ok(!fs.existsSync(path.join(d, '.env')), '--check made no .env');
  write(d, '.env', 'DISCORD_TOKEN=abc\n');
  write(d, 'node_modules/discord.js/package.json', '{}');
  r = await launch(d, { MOONVEIL_ARGS: '--check' });
  assert.equal(r.code, 1, 'no data key or staff password yet');
  write(d, '.env', READY_ENV);
  r = await launch(d, { MOONVEIL_ARGS: '--check' });
  assert.equal(r.code, 0, r.out);
});

test('first start by hand: token and phone typed in, data key and staff password made, password never in the log', async () => {
  const d = tmp();
  const src = path.join(__dirname, '..');
  for (const f of ['tools/setup-security.js', 'src/adminLock.js', 'src/vault.js', '.env.example']) {
    write(d, f, fs.readFileSync(path.join(src, f), 'utf8'));
  }
  write(d, 'node_modules/discord.js/package.json', '{}');
  write(d, 'fake-bot.js', 'process.exit(0);');
  const token = 'MTIzNDU2Nzg5MDEyMzQ1Njc4.GaBcDe.abcdefghijklmnopqrstuvwxyz0123';
  const r = await launch(d, {
    MOONVEIL_MAIN: 'fake-bot.js',
    MOONVEIL_ASSUME_TTY: '1',
    MOONVEIL_INPUT: ['not a token', token, '081-234-5678', ''].join('\n') + '\n'
  });
  assert.equal(r.code, 0, r.out);
  const env = fs.readFileSync(path.join(d, '.env'), 'utf8');
  assert.match(env, new RegExp('^DISCORD_TOKEN=' + token.replace(/\./g, '\\.') + '$', 'm'));
  assert.match(env, /^TRUEMONEY_PHONE=0812345678$/m);
  assert.match(env, /^DATA_KEY=\S+$/m);
  assert.match(env, /^ADMIN_PASSWORD_HASH=\S+$/m);
  const pw = r.out.split('\n').map(l => l.trim()).find((l, i, all) => i > 0 && /^=+$/.test(all[i - 1]) && l && !/^=+$/.test(l));
  assert.ok(pw, 'the password was shown on screen');
  assert.ok(!fs.readFileSync(path.join(d, 'logs', 'bot.log'), 'utf8').includes(pw), 'the password is not in the log');
  assert.ok(!fs.readFileSync(path.join(d, 'logs', 'bot.log'), 'utf8').includes(token), 'the token is not in the log');
});

test('a second launcher says the bot already runs and ends with an error code, so its window stays readable', async () => {
  const d = tmp();
  write(d, '.env', READY_ENV);
  write(d, 'node_modules/discord.js/package.json', '{}');
  write(d, 'fake-bot.js', `console.log('up'); process.on('message', m => { if (m === 'shutdown') process.exit(0); }); setInterval(() => {}, 1000);`);
  const port = String(freePort());
  const first = launch(d, { MOONVEIL_MAIN: 'fake-bot.js', MOONVEIL_LOCK_PORT: port });
  const logFile = path.join(d, 'logs', 'bot.log');
  for (let i = 0; i < 100 && !(fs.existsSync(logFile) && fs.readFileSync(logFile, 'utf8').includes('up')); i++) await new Promise(r => setTimeout(r, 50));
  let second;
  try {
    second = await launch(d, { MOONVEIL_MAIN: 'fake-bot.js', MOONVEIL_LOCK_PORT: port });
  } finally {
    await launch(d, { MOONVEIL_LOCK_PORT: port, MOONVEIL_ARGS: '--stop' }); // the first one never outlives the test
  }
  assert.equal(second.code, 1);
  assert.match(second.out, /already running/);
  assert.equal((await first).code, 0, 'a clean stop ends with 0, which closes the START-BOT window');
});

test('START-BOT.bat waits for a key only when something went wrong', () => {
  const bat = fs.readFileSync(path.join(__dirname, '..', 'START-BOT.bat'), 'utf8');
  assert.match(bat, /if not "%CODE%"=="0" pause/);
});
