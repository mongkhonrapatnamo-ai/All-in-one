// Moonveil Bunny updater: puts a newer version (an unzipped server zip) into an installed bot folder.
// UPDATE-BOT.bat -> tools/update.ps1 unzips the new zip and runs THIS file from the new version:
//   node tools/update.js --from <unzipped new version> --to <bot folder>
// .env, data and logs (and anything the new version does not have) are never touched. The old code goes to
// previous-version/ first, so a failed update puts it back, and a bad version can be undone by hand.
// Exit codes: 0 updated, 3 the bot already has this version or a newer one, 1 failed (the old version is back).
'use strict';
const fs = require('fs');
const path = require('path');
const { spawn, spawnSync } = require('child_process');

const PREV = 'previous-version';
const KEEP = new Set(['.env', 'data', 'logs', PREV]);
const TASK = 'Moonveil Bunny'; // the auto-start task made by AUTO-START-ON.bat

// the version of a Moonveil Bunny folder, or null when the folder is something else
function versionOf(dir) {
  try {
    const p = JSON.parse(fs.readFileSync(path.join(dir, 'package.json'), 'utf8').replace(/^﻿/, ''));
    return p && p.name === 'moonveil-bunny' ? String(p.version || '0.0.0') : null;
  } catch {
    return null;
  }
}

// true when version a is newer than version b (2.10.0 is newer than 2.9.9)
function newer(a, b) {
  const pa = String(a).split('.').map(n => parseInt(n, 10) || 0);
  const pb = String(b).split('.').map(n => parseInt(n, 10) || 0);
  for (let i = 0; i < Math.max(pa.length, pb.length); i++) {
    const d = (pa[i] || 0) - (pb[i] || 0);
    if (d) return d > 0;
  }
  return false;
}

// Windows may hold a file a moment longer (antivirus, a process that is closing): try again before giving up
async function retry(fn, tries = 6) {
  for (let i = 1; ; i++) {
    try {
      return fn();
    } catch (err) {
      if (i >= tries || !['EPERM', 'EBUSY', 'EACCES', 'ENOTEMPTY'].includes(err.code)) throw err;
      await new Promise(r => setTimeout(r, 500));
    }
  }
}

const copyAll = (a, b) => fs.cpSync(a, b, { recursive: true });

// stopBot() -> true when a running bot was stopped; startBot() starts it again
async function updateFolder({ from, to, stopBot, startBot, log = console.log, copy = copyAll, force = false }) {
  const newVersion = versionOf(from);
  if (!newVersion) throw new Error('NOT_NEW_VERSION');
  const oldVersion = versionOf(to);
  if (!oldVersion) throw new Error('NOT_BOT_FOLDER');
  if (path.resolve(from) === path.resolve(to)) throw new Error('SAME_FOLDER');
  if (!force && !newer(newVersion, oldVersion)) return { result: 'current', oldVersion, newVersion, wasRunning: false };

  const wasRunning = await stopBot();
  const prev = path.join(to, PREV);
  await retry(() => fs.rmSync(prev, { recursive: true, force: true }));
  fs.mkdirSync(prev);
  // package.json last: until everything else is in, the folder still says the old version
  const names = fs.readdirSync(from).filter(n => !KEEP.has(n))
    .sort((a, b) => (a === 'package.json') - (b === 'package.json') || a.localeCompare(b));
  const done = [];
  try {
    for (const name of names) {
      const dest = path.join(to, name);
      const hadOld = fs.existsSync(dest);
      if (hadOld) await retry(() => fs.renameSync(dest, path.join(prev, name)));
      done.push({ name, hadOld });
      copy(path.join(from, name), dest);
    }
  } catch (err) {
    log(`Update failed (${err.message}). Putting the old version back...`);
    for (const { name, hadOld } of done.reverse()) {
      await retry(() => fs.rmSync(path.join(to, name), { recursive: true, force: true })).catch(() => {});
      if (hadOld) await retry(() => fs.renameSync(path.join(prev, name), path.join(to, name))).catch(() => {});
    }
    try { if (!fs.readdirSync(prev).length) fs.rmdirSync(prev); } catch { /* left as it is */ }
    if (wasRunning) await startBot().catch(() => {});
    throw err;
  }
  if (wasRunning) await startBot();
  return { result: 'updated', oldVersion, newVersion, wasRunning };
}

// ---------- command line ----------
const sleep = ms => new Promise(r => setTimeout(r, ms));

// the launcher of any version since 2.7.4 takes the same stop command
async function stopRunningBot() {
  const run = require('./run.js');
  if (!(await run.sendCommand(run.LOCK_PORT, 'stop'))) return false;
  console.log('Stopping the bot so it can be updated...');
  for (let i = 0; i < 200; i++) {
    await sleep(300);
    if (!(await run.sendCommand(run.LOCK_PORT, 'ping', 1000))) return true;
  }
  throw new Error('STILL_RUNNING');
}

// again the way it ran: the auto-start task when there is one, else a new START-BOT window
async function startAgain(to) {
  if (process.platform !== 'win32') {
    console.log('Start the bot again: sh start.sh (or sudo systemctl start moonveil-bunny)');
    return;
  }
  if (spawnSync('schtasks', ['/query', '/tn', TASK], { stdio: 'ignore' }).status === 0) {
    spawnSync('schtasks', ['/run', '/tn', TASK], { stdio: 'ignore' });
    console.log('The bot was started again in the background (auto-start task).');
    return;
  }
  spawn('cmd.exe', ['/c', 'start', '', path.join(to, 'START-BOT.bat')], { cwd: to, detached: true, stdio: 'ignore' }).unref();
  console.log('The bot was started again in a new window.');
}

const WHY = {
  NOT_NEW_VERSION: 'The new version folder is not a Moonveil Bunny server zip.',
  NOT_BOT_FOLDER: 'The folder to update is not a Moonveil Bunny bot folder (no package.json of this bot). Nothing changed.',
  SAME_FOLDER: 'The new version and the bot folder are the same folder. Nothing changed.',
  STILL_RUNNING: 'The bot did not stop within a minute, so nothing changed. Stop it (STOP-BOT.bat) and run the update again.'
};

async function main(argv) {
  const arg = name => { const i = argv.indexOf(name); return i >= 0 ? argv[i + 1] : null; };
  const from = path.resolve(arg('--from') || path.join(__dirname, '..'));
  if (!arg('--to')) {
    console.error('Use: node tools/update.js --from <unzipped new version> --to <bot folder>');
    return 1;
  }
  const to = path.resolve(arg('--to'));
  try {
    const r = await updateFolder({ from, to, stopBot: stopRunningBot, startBot: () => startAgain(to), force: argv.includes('--force') });
    if (r.result === 'current') {
      console.log(`This bot already has version ${r.oldVersion} (the zip has ${r.newVersion}). Nothing changed.`);
      return 3;
    }
    console.log(`Updated ${r.oldVersion} -> ${r.newVersion}. .env, data and logs were not touched.`);
    console.log(`The old version is kept in the ${PREV} folder. To go back: stop the bot, copy everything in ${PREV} back into the bot folder.`);
    if (!r.wasRunning) console.log('Start the bot with START-BOT.bat (Windows) or sh start.sh (Linux).');
    return 0;
  } catch (err) {
    console.error(WHY[err.message] || `Update failed: ${err.message}. The old version is back in place.`);
    return 1;
  }
}

if (require.main === module) {
  main(process.argv.slice(2)).then(code => process.exit(code), err => {
    console.error('Updater error:', err && err.message ? err.message : err);
    process.exit(1);
  });
}

module.exports = { updateFolder, versionOf, newer, PREV };
