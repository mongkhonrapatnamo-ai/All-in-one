// Runs Bedrock Dedicated Server as a child process: shows its console, picks out the addon's [VZ] lines and
// types commands into it. Also copies the Voice Zones packs into the server and turns them on for the world.
import { spawn } from 'node:child_process';
import { EventEmitter } from 'node:events';
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { asciiJson, chunkByJson } from '../addon/VoiceZones_BP/scripts/zones.js';

export { asciiJson };

const STDIN_LINE_MAX = 1200; // keep each command typed into the server console short

export const serverExe = (dir) => path.join(dir, process.platform === 'win32' ? 'bedrock_server.exe' : 'bedrock_server');

export function readProperty(dir, key) {
  const file = path.join(dir, 'server.properties');
  if (!fs.existsSync(file)) return null;
  for (const line of fs.readFileSync(file, 'utf8').split(/\r?\n/)) {
    const eq = line.indexOf('=');
    if (eq > 0 && !line.trimStart().startsWith('#') && line.slice(0, eq).trim() === key) return line.slice(eq + 1).trim();
  }
  return null;
}

// Settings the system needs in server.properties:
//   content-log-console-output-enabled  the addon talks to the bot through the content log, printed only when on
//   texturepack-required                players need the item icons and border particles from the resource pack
// Returns the keys that had to change (the original file is kept once as server.properties.bak).
export function prepareProperties(bdsDir, wanted = { 'content-log-console-output-enabled': 'true', 'texturepack-required': 'true' }) {
  const file = path.join(bdsDir, 'server.properties');
  const text = fs.readFileSync(file, 'utf8');
  const eol = text.includes('\r\n') ? '\r\n' : '\n';
  const lines = text.split(/\r?\n/);
  const changed = [];
  for (const [key, value] of Object.entries(wanted)) {
    const at = lines.findIndex((line) => !line.trimStart().startsWith('#') && line.split('=')[0].trim() === key);
    if (at >= 0 && lines[at].split('=').slice(1).join('=').trim() === value) continue;
    if (at >= 0) lines[at] = `${key}=${value}`;
    else lines.splice(lines.at(-1) === '' ? lines.length - 1 : lines.length, 0, `${key}=${value}`);
    changed.push(key);
  }
  if (!changed.length) return changed;
  if (!fs.existsSync(file + '.bak')) fs.copyFileSync(file, file + '.bak');
  fs.writeFileSync(file, lines.join(eol));
  return changed;
}

// New servers ship with allow-list=true and nobody on it, so nobody can join until names are added.
export function allowList(bdsDir) {
  let names = [];
  try {
    names = JSON.parse(fs.readFileSync(path.join(bdsDir, 'allowlist.json'), 'utf8')).map((entry) => entry.name).filter(Boolean);
  } catch {
    // no list yet
  }
  return { on: /^true$/i.test(readProperty(bdsDir, 'allow-list') ?? ''), names };
}

// Adds one pack to a world pack list file, keeping every other pack. Returns true when the file changed.
function enablePack(listFile, uuid, version) {
  let list = [];
  if (fs.existsSync(listFile)) {
    try {
      list = JSON.parse(fs.readFileSync(listFile, 'utf8'));
    } catch (e) {
      throw new Error(`อ่าน ${listFile} ไม่ได้ (${e.message}) — แก้ไฟล์ให้เป็น JSON ที่ถูกต้องก่อน`);
    }
    if (!Array.isArray(list)) throw new Error(`${listFile} ต้องเป็นรายการ [ ... ]`);
  }
  const entry = list.find((pack) => pack.pack_id === uuid);
  if (entry && JSON.stringify(entry.version) === JSON.stringify(version)) return false;
  if (fs.existsSync(listFile) && !fs.existsSync(listFile + '.bak')) fs.copyFileSync(listFile, listFile + '.bak');
  if (entry) entry.version = version;
  else list.push({ pack_id: uuid, version });
  fs.mkdirSync(path.dirname(listFile), { recursive: true });
  fs.writeFileSync(listFile, JSON.stringify(list, null, 2) + '\n');
  return true;
}

// Copies the behavior and resource packs into the server and adds them to the world's pack lists. If the world
// doesn't exist yet, its folder is made with just the lists, and the server creates the world around them.
export function installPacks({ addonDir, bdsDir }) {
  const level = readProperty(bdsDir, 'level-name') || 'Bedrock level';
  const changed = [];
  for (const [folder, serverFolder, listName] of [
    ['VoiceZones_BP', 'behavior_packs', 'world_behavior_packs.json'],
    ['VoiceZones_RP', 'resource_packs', 'world_resource_packs.json'],
  ]) {
    const source = path.join(addonDir, folder);
    const { uuid, version } = JSON.parse(fs.readFileSync(path.join(source, 'manifest.json'), 'utf8')).header;
    fs.cpSync(source, path.join(bdsDir, serverFolder, folder), { recursive: true, force: true });
    if (enablePack(path.join(bdsDir, 'worlds', level, listName), uuid, version)) changed.push(folder);
  }
  return { level, changed };
}

export class BedrockServer extends EventEmitter {
  constructor({ dir, exe = serverExe(dir), args = [] }) {
    super();
    this.dir = dir;
    this.exe = exe;
    this.args = args;
    this.proc = null;
  }

  get installed() {
    return fs.existsSync(this.exe);
  }

  get running() {
    return Boolean(this.proc);
  }

  start() {
    const env = process.platform === 'win32' ? process.env : { ...process.env, LD_LIBRARY_PATH: '.' };
    // detached: Ctrl+C in this window must reach only us, so we can shut the server down cleanly with "stop".
    const proc = spawn(this.exe, this.args, { cwd: this.dir, env, stdio: ['pipe', 'pipe', 'pipe'], detached: true, windowsHide: true });
    this.proc = proc;
    for (const stream of [proc.stdout, proc.stderr]) {
      stream.setEncoding('utf8');
      readline.createInterface({ input: stream, crlfDelay: Infinity }).on('line', (line) => this.onLine(line));
    }
    proc.stdin.on('error', () => {}); // writing after the server quit; the exit event reports it
    proc.on('error', (error) => {
      this.proc = null;
      this.emit('failed', error);
    });
    proc.on('exit', (code) => {
      this.proc = null;
      this.emit('exit', code);
    });
  }

  onLine(line) {
    const match = line.match(/\[VZ\](\{.*\})/);
    if (match) {
      try {
        this.emit('vz', JSON.parse(match[1]));
        return;
      } catch {
        // not ours after all; show it as it is
      }
    }
    if (/Script event vz:\w+ has been sent/.test(line)) return; // the server's receipt for our own scriptevents
    if (line.includes('Server started.')) this.emit('started');
    this.emit('output', line);
  }

  send(command) {
    if (this.proc?.stdin.writable) this.proc.stdin.write(command + '\n');
  }

  // Shows a chat message to one player through the addon.
  tell(name, text) {
    this.send('scriptevent vz:tell ' + asciiJson({ name, text }));
  }

  // Sends the Discord side (which zone is tied to which voice channel, and the channel lists) to the addon,
  // split over several commands: begin, zone chunks, guild chunks, end.
  sendLinks({ zones, guilds, lobby }) {
    if (!this.running) return;
    this.send('scriptevent vz:links ' + asciiJson({ k: 'begin' }));
    for (const z of chunkByJson(zones, STDIN_LINE_MAX)) if (z.length) this.send('scriptevent vz:links ' + asciiJson({ k: 'zone', z }));
    for (const guild of guilds) {
      for (const ch of chunkByJson(guild.channels, STDIN_LINE_MAX - 150)) this.send('scriptevent vz:links ' + asciiJson({ k: 'guild', id: guild.id, name: guild.name, ch }));
    }
    this.send('scriptevent vz:links ' + asciiJson({ k: 'end', lobby }));
  }

  // "stop" saves the world first; only kill it if it hangs.
  stop(timeoutMs = 20000) {
    const proc = this.proc;
    if (!proc) return Promise.resolve();
    return new Promise((resolve) => {
      const timer = setTimeout(() => proc.kill(), timeoutMs);
      proc.once('exit', () => {
        clearTimeout(timer);
        resolve();
      });
      this.send('stop');
    });
  }

  kill() {
    this.proc?.kill();
  }
}
