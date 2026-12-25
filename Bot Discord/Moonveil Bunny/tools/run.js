// Moonveil Bunny launcher for your own server: START-BOT.bat (Windows) and start.sh (Linux) run this file.
// One click: checks the folder, asks for the bot token on the first start, makes the data key and the staff
// password, installs packages when they are missing, runs the bot and starts it again after a crash.
// Only one launcher runs per machine. STOP-BOT.bat / stop.sh (node tools/run.js --stop) stop the bot cleanly.
// --check: exit 0 when the folder can start without a keyboard (used by AUTO-START-ON.bat).
// Everything the bot prints also goes to logs/bot.log (the staff password never does).
'use strict';
const fs = require('fs');
const net = require('net');
const path = require('path');
const readline = require('readline');
const { fork, spawnSync } = require('child_process');
const lock = require('../src/adminLock.js');

const ROOT = path.resolve(process.env.MOONVEIL_ROOT || path.join(__dirname, '..'));
const LOCK_PORT = Number(process.env.MOONVEIL_LOCK_PORT) || 47391;
const MAIN = process.env.MOONVEIL_MAIN || path.join('src', 'index.js');
const BASE_DELAY = Number(process.env.MOONVEIL_RESTART_DELAY) || 5000;
const MAX_QUICK = Number(process.env.MOONVEIL_MAX_QUICK) || 5;
const QUICK_MS = 30000;          // a run shorter than this counts as a failed start
const LOG_MAX = 5 * 1024 * 1024; // logs/bot.log moves to bot.old.log past 5 MB
const REPLY = 'moonveil-bunny';
const START_BY_HAND = 'START-BOT.bat (Windows) or sh start.sh (Linux)';

// ---------- checks ----------
function hasShopData(dir) {
  const data = path.join(dir, 'data');
  if (fs.existsSync(path.join(data, 'database.json'))) return true;
  try { return fs.readdirSync(path.join(data, 'backups')).length > 0; } catch { return false; }
}

// problem: NO_ENV_HAS_DATA | NO_ENV | NO_TOKEN | null
function checkFolder(dir) {
  const needsPackages = !fs.existsSync(path.join(dir, 'node_modules', 'discord.js', 'package.json'));
  const envPath = path.join(dir, '.env');
  if (!fs.existsSync(envPath)) {
    return { problem: hasShopData(dir) ? 'NO_ENV_HAS_DATA' : 'NO_ENV', needsSetup: true, needsPackages };
  }
  const text = fs.readFileSync(envPath, 'utf8');
  const needsSetup = !lock.envHas(text, 'DATA_KEY') || !lock.envHas(text, 'ADMIN_PASSWORD_HASH');
  return { problem: lock.envHas(text, 'DISCORD_TOKEN') ? null : 'NO_TOKEN', needsSetup, needsPackages };
}

const looksLikeToken = s => /^[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{20,}$/.test(String(s || '').trim());

function cleanPhone(s) {
  const digits = String(s || '').replace(/[^0-9]/g, '');
  return /^0\d{9}$/.test(digits) ? digits : null;
}

const TEMPLATE = 'DISCORD_TOKEN=\nTRUEMONEY_PHONE=\nOWNER_IDS=\n';

// new .env from .env.example with the token (and phone); never replaces an existing .env
function writeFirstEnv(dir, { token, phone } = {}) {
  const envPath = path.join(dir, '.env');
  if (fs.existsSync(envPath)) throw new Error('.env exists');
  const tpl = path.join(dir, '.env.example');
  let text = fs.existsSync(tpl) ? fs.readFileSync(tpl, 'utf8') : TEMPLATE;
  if (token) text = lock.upsertEnv(text, 'DISCORD_TOKEN', String(token).trim());
  if (phone) text = lock.upsertEnv(text, 'TRUEMONEY_PHONE', phone);
  fs.writeFileSync(envPath, text, { encoding: 'utf8', flag: 'wx', mode: 0o600 });
}

// ---------- restart rule ----------
// clean exit (0) -> stop; crash -> restart; maxQuick crashes in a row, each under quickMs -> give up
function policy({ quickMs = QUICK_MS, maxQuick = MAX_QUICK } = {}) {
  let quick = 0;
  return {
    get quick() { return quick; },
    onExit(code, ranMs) {
      if (code === 0) return 'stop';
      quick = ranMs < quickMs ? quick + 1 : 0;
      return quick >= maxQuick ? 'give-up' : 'restart';
    }
  };
}

// 5 s, 10 s, 20 s, 40 s, then 60 s at most, so a slow network after boot gets time to come up
const restartDelay = (quick, base) => Math.min(base * Math.pow(2, Math.max(0, quick - 1)), base * 12);

// ---------- one launcher per machine (a local port), which also takes the stop command ----------
function holdLock(port, onStop) {
  return new Promise(resolve => {
    const server = net.createServer(sock => {
      let buf = '';
      sock.setEncoding('utf8');
      sock.on('error', () => {});
      sock.on('data', d => {
        buf += d;
        if (!buf.includes('\n')) return;
        const cmd = buf.trim();
        sock.end(REPLY + '\n');
        if (cmd === 'stop' && onStop) onStop();
      });
    });
    server.once('error', () => resolve(null));
    server.listen(port, '127.0.0.1', () => resolve(server));
  });
}

// the launcher's reply, or null when nothing of ours answers
function sendCommand(port, cmd, ms = 3000) {
  return new Promise(resolve => {
    let reply = '';
    const sock = net.connect(port, '127.0.0.1');
    const done = v => { sock.destroy(); resolve(v); };
    sock.setTimeout(ms, () => done(null));
    sock.on('error', () => done(null));
    sock.on('connect', () => sock.write(cmd + '\n'));
    sock.on('data', d => { reply += d; });
    sock.on('end', () => done(reply.trim() === REPLY ? REPLY : null));
  });
}

// ---------- output: screen + logs/bot.log ----------
const pad = n => String(n).padStart(2, '0');
function stamp() {
  const d = new Date();
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

function openLog(dir) {
  const logDir = path.join(dir, 'logs');
  fs.mkdirSync(logDir, { recursive: true });
  const file = path.join(logDir, 'bot.log');
  try { if (fs.statSync(file).size > LOG_MAX) fs.renameSync(file, path.join(logDir, 'bot.old.log')); } catch { /* no log yet */ }
  const stream = fs.createWriteStream(file, { flags: 'a' });
  stream.on('error', () => {});
  return stream;
}

// writes whole lines with a time in front
function lineWriter(stream) {
  let rest = '';
  const fn = chunk => {
    const lines = (rest + chunk.toString('utf8')).split('\n');
    rest = lines.pop();
    for (const l of lines) stream.write(`${stamp()} ${l.replace(/\r$/, '')}\n`);
  };
  fn.flush = () => { if (rest) stream.write(`${stamp()} ${rest}\n`); rest = ''; };
  return fn;
}

// ---------- keyboard ----------
// MOONVEIL_ASSUME_TTY=1 lets the tests type the answers through a pipe
const interactive = () => Boolean(process.stdin.isTTY) || process.env.MOONVEIL_ASSUME_TTY === '1';
// one reader for every question, keeping lines typed ahead (or pasted together) for the next question;
// closed before the bot starts, so Ctrl+C reaches the bot and the launcher again
let rl = null;
let waiting = null;
const typed = [];
function ask(question) {
  if (!rl && !ask.closed) {
    rl = readline.createInterface({ input: process.stdin, output: process.stdout });
    rl.on('line', line => { if (waiting) { const w = waiting; waiting = null; w(line); } else typed.push(line); });
    rl.on('close', () => { rl = null; ask.closed = true; if (waiting) { const w = waiting; waiting = null; w(''); } });
    rl.on('SIGINT', () => { console.log(''); rl.close(); }); // Ctrl+C at a question = no answer, the launcher stops
  }
  return new Promise(resolve => {
    const done = a => resolve(String(a || '').trim());
    if (rl) { rl.setPrompt(question); rl.prompt(); } else process.stdout.write(question + '\n');
    if (typed.length) return done(typed.shift());
    if (!rl) return done('');
    waiting = done;
  });
}
function doneAsking() { if (rl) rl.close(); }

async function askToken() {
  for (;;) {
    const t = await ask('  Bot token: ');
    if (!t) return null;
    if (looksLikeToken(t)) return t;
    console.log('  That does not look like a bot token (three long parts with dots between them). Try again, or press Enter to quit.');
  }
}

async function askPhone() {
  for (;;) {
    const p = await ask('  TrueMoney number that receives the money, 10 digits (Enter to skip; you can add it to .env later): ');
    if (!p) return null;
    const clean = cleanPhone(p);
    if (clean) return clean;
    console.log('  The number must be 10 digits and start with 0.');
  }
}

// ---------- main ----------
async function stopCommand() {
  const reply = await sendCommand(LOCK_PORT, 'stop');
  if (!reply) { console.log('No bot is running on this machine.'); return 0; }
  console.log('Asked the bot to stop. Waiting for it to save...');
  for (let i = 0; i < 100; i++) {
    await new Promise(r => setTimeout(r, 300));
    if (!(await sendCommand(LOCK_PORT, 'ping', 1000))) { console.log('The bot has stopped.'); return 0; }
  }
  console.log('The bot did not stop within 30 seconds. Try again, or close the bot window.');
  return 1;
}

async function main(argv) {
  process.stdout.on('error', () => {});
  process.stderr.on('error', () => {});
  if (Number(process.versions.node.split('.')[0]) < 20) {
    console.error(`Node.js 20 or newer is needed (this machine has ${process.version}). Install it from https://nodejs.org and start again.`);
    return 1;
  }
  if (argv.includes('--stop')) return stopCommand();
  if (argv.includes('--check')) {
    const c = checkFolder(ROOT);
    const ready = !c.problem && !c.needsSetup && !c.needsPackages;
    console.log(ready ? 'Ready: the bot can start in the background.' : `Not ready: start the bot once by hand first with ${START_BY_HAND}.`);
    return ready ? 0 : 1;
  }

  let stopBot = () => { stopRequested = true; };
  let stopRequested = false;
  const server = await holdLock(LOCK_PORT, () => stopBot());
  if (!server) {
    if (await sendCommand(LOCK_PORT, 'ping')) {
      console.log('The bot is already running on this machine (maybe started by itself at boot). No need to start it again.');
      console.log('  What it prints: logs/bot.log    To stop it: STOP-BOT.bat (Windows) or sh stop.sh (Linux)');
      return 1; // not 0: START-BOT.bat keeps its window open only when the code is not 0, so this can be read
    }
    console.error(`Port ${LOCK_PORT} on this machine is used by another program. Set MOONVEIL_LOCK_PORT to another number (47392, for example) and start again.`);
    return 1;
  }

  const log = openLog(ROOT);
  const toLog = lineWriter(log);
  const say = msg => { console.log(msg); toLog(msg + '\n'); };
  const fail = msg => { console.error(msg); toLog(msg + '\n'); };
  const finish = code => new Promise(resolve => {
    doneAsking();
    toLog.flush();
    server.close();
    log.end(() => resolve(code));
  });

  // 1. settings file
  let c = checkFolder(ROOT);
  if (c.problem === 'NO_ENV_HAS_DATA') {
    fail('The data folder has shop data, but there is no .env file.');
    fail('  The shop data is locked with the key in its own .env: copy .env from the old machine (or your USB copy) into this folder, then start again.');
    return finish(1);
  }
  if (c.problem === 'NO_ENV' || c.problem === 'NO_TOKEN') {
    if (!interactive()) {
      if (c.problem === 'NO_ENV') writeFirstEnv(ROOT, {});
      fail('.env has no DISCORD_TOKEN (the bot token) yet.');
      fail(`  Put DISCORD_TOKEN in .env and start again, or start ${START_BY_HAND} by hand and paste the token in the window.`);
      return finish(1);
    }
    console.log('');
    if (c.problem === 'NO_ENV') {
      console.log('This folder has no settings file (.env) yet.');
      console.log('');
      console.log('  Moving the bot from another machine? Close this window, copy the .env file and the data folder');
      console.log('  from the old machine into this folder, and start again. (A token typed here starts a new, empty shop.)');
      console.log('');
      console.log('  New shop? Paste the bot token (Discord Developer Portal > your app > Bot > Reset Token) and press Enter.');
    } else {
      console.log('.env has no DISCORD_TOKEN yet. Paste the bot token and press Enter.');
    }
    const token = await askToken();
    if (!token) { console.log('No token given. The launcher stops.'); return finish(1); }
    if (c.problem === 'NO_ENV') {
      writeFirstEnv(ROOT, { token, phone: await askPhone() });
    } else {
      const envPath = path.join(ROOT, '.env');
      const text = lock.upsertEnv(fs.readFileSync(envPath, 'utf8'), 'DISCORD_TOKEN', token);
      require('./setup-security.js').writeEnvAtomic(envPath, text);
    }
    say('Saved the token in .env.');
    c = checkFolder(ROOT);
  }

  // 2. packages (the full zip already has them)
  if (c.needsPackages) {
    say('Installing the bot packages (npm install). The first time can take 1-2 minutes...');
    const npm = spawnSync(process.platform === 'win32' ? 'npm.cmd' : 'npm', ['install', '--omit=dev', '--no-audit', '--no-fund'],
      { cwd: ROOT, stdio: 'inherit', shell: process.platform === 'win32' });
    if (npm.status !== 0 || checkFolder(ROOT).needsPackages) {
      fail('Could not install the packages. This needs internet and Node.js with npm (https://nodejs.org), or use the full server zip, which has the node_modules folder.');
      return finish(1);
    }
  }

  // 3. data key and staff password: shown on screen once, so only by hand (never into the log)
  if (c.needsSetup) {
    if (!interactive()) {
      fail('.env has no data key or staff password yet.');
      fail(`  Start ${START_BY_HAND} by hand once first. The staff password is shown on screen once and never goes into the log.`);
      return finish(1);
    }
    const setup = path.join(ROOT, 'tools', 'setup-security.js');
    const r = fs.existsSync(setup) ? spawnSync(process.execPath, [setup], { cwd: ROOT, stdio: 'inherit' }) : { status: 1 };
    if (r.status !== 0) { fail('Could not make the data key and staff password. Read the message above.'); return finish(1); }
    say('Data key and staff password are set.');
    await ask('Write down the staff password and copy .env to a USB drive, then press Enter to start the bot. ');
  }

  doneAsking();

  // 4. run, and start again after a crash
  const p = policy({ maxQuick: MAX_QUICK });
  let child = null;
  let timer = null;
  let ending = null;
  const end = code => { if (!ending) ending = finish(code); return ending; };

  return new Promise(resolve => {
    stopBot = () => {
      if (stopRequested && !child) return;
      stopRequested = true;
      if (child) {
        say('Stopping the bot...');
        try { child.send('shutdown'); } catch { /* the bot is already closing (Ctrl+C reaches it too) */ }
        const c2 = child;
        setTimeout(() => { if (c2.exitCode === null) c2.kill(); }, 15000).unref();
      } else {
        if (timer) clearTimeout(timer);
        say('The launcher has stopped.');
        end(0).then(resolve);
      }
    };
    process.on('SIGINT', () => stopBot());
    process.on('SIGTERM', () => stopBot());

    const start = () => {
      const began = Date.now();
      say(`Starting the bot (Node ${process.version})`);
      child = fork(path.resolve(ROOT, MAIN), [], { cwd: ROOT, stdio: ['ignore', 'pipe', 'pipe', 'ipc'] });
      const outLog = lineWriter(log);
      const errLog = lineWriter(log);
      child.stdout.on('data', d => { process.stdout.write(d); outLog(d); });
      child.stderr.on('data', d => { process.stderr.write(d); errLog(d); });
      child.on('error', () => {});
      child.on('exit', code => {
        outLog.flush();
        errLog.flush();
        child = null;
        if (stopRequested) { say('The bot has stopped.'); return end(0).then(resolve); }
        const action = p.onExit(code, Date.now() - began);
        if (action === 'stop') { say('The bot has stopped.'); return end(0).then(resolve); }
        if (action === 'give-up') {
          fail(`The bot stopped ${p.quick} times in a row, each time within 30 seconds, so the launcher stops trying.`);
          fail('  Read the error above. Most often DISCORD_TOKEN in .env is wrong or was reset. Fix it and start again.');
          return end(1).then(resolve);
        }
        const wait = restartDelay(p.quick, BASE_DELAY);
        say(`The bot stopped with an error (code ${code}). Starting it again in ${Math.max(1, Math.round(wait / 1000))} s.`);
        timer = setTimeout(() => { timer = null; if (!stopRequested) start(); }, wait);
      });
      if (interactive()) console.log('The bot is running. Close this window or press Ctrl+C to stop it. (Log: logs/bot.log)');
    };

    if (stopRequested) { end(0).then(resolve); return; }
    start();
  });
}

if (require.main === module) {
  main(process.argv.slice(2)).then(code => process.exit(code), err => {
    console.error('Launcher error:', err && err.message ? err.message : err);
    process.exit(1);
  });
}

module.exports = { LOCK_PORT, checkFolder, policy, restartDelay, holdLock, sendCommand, writeFirstEnv, looksLikeToken, cleanPhone };
