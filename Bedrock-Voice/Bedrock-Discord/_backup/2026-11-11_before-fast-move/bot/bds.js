// Bedrock Dedicated Server on this computer, run as a child process: shows its console, picks out the addon's [VZ]
// lines and types commands into it. ConsoleServer holds what both kinds of server share (this one and RemoteServer
// for a game host): reading console lines and sending the addon its messages. Files inside the server folder
// (server.properties, packs, allowlist) are handled in addons.js.
import { execFile, execFileSync, spawn } from 'node:child_process';
import { EventEmitter } from 'node:events';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import readline from 'node:readline';
import { asciiJson, chunkByJson } from '../addon/VoiceZones_BP/scripts/zones.js';

export { asciiJson };

const STDIN_LINE_MAX = 1200; // keep each command typed into the server console short

export const serverExe = (dir) => path.join(dir, process.platform === 'win32' ? 'bedrock_server.exe' : 'bedrock_server');

// Another start.bat still running? (its server from this folder, or another bot). Two servers on one world can
// damage it, and two bots answer Discord twice. Returns a description, or null.
export function runningCopy(bdsDir, ownPid = process.pid) {
  if (process.platform !== 'win32') return null;
  const script = "Get-CimInstance Win32_Process -Filter \"Name='bedrock_server.exe' OR Name='node.exe'\" | ForEach-Object { '{0}|{1}|{2}' -f $_.ProcessId, $_.ExecutablePath, $_.CommandLine }";
  let out;
  try {
    out = execFileSync('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command', script], { encoding: 'utf8', timeout: 20000, windowsHide: true });
  } catch {
    return null; // can't tell; carry on
  }
  const exe = path.resolve(serverExe(bdsDir)).toLowerCase();
  for (const line of out.split(/\r?\n/)) {
    const [pid, file = '', ...rest] = line.split('|');
    if (!pid || Number(pid) === ownPid) continue;
    if (file.toLowerCase() === exe) return `เซิร์ฟ Minecraft (bedrock_server.exe PID ${pid})`;
    if (/node/i.test(file) && /\bbot[\\/]main\.js\b/i.test(rest.join('|'))) return `บอท (node PID ${pid})`;
  }
  return null;
}

// One setting from server.properties text (null when it isn't there).
export function propertyIn(text, key) {
  for (const line of String(text ?? '').split(/\r?\n/)) {
    const eq = line.indexOf('=');
    if (eq > 0 && !line.trimStart().startsWith('#') && line.slice(0, eq).trim() === key) return line.slice(eq + 1).trim();
  }
  return null;
}

// The same, straight from server\server.properties on this computer.
export function readProperty(dir, key) {
  try {
    return propertyIn(fs.readFileSync(path.join(dir, 'server.properties'), 'utf8'), key);
  } catch {
    return null;
  }
}

// Xbox gamertags: letters, numbers, spaces (newer ones may have other letters or a #1234 suffix). Returns the
// cleaned name, or null when it can't be one (quotes and control characters would break server commands).
export function cleanGamertag(name) {
  const clean = String(name ?? '').trim().replace(/\s+/g, ' ');
  return clean && clean.length <= 32 && !/["\\\u0000-\u001f\u007f]/.test(clean) ? clean : null;
}

// IPv4 addresses players can use to reach this computer, skipping Hyper-V/WSL virtual adapters.
// Tailscale addresses are 100.64-100.127.x.x.
export function networkAddresses() {
  const found = [];
  for (const [name, list] of Object.entries(os.networkInterfaces())) {
    if (/^vEthernet/i.test(name)) continue;
    for (const a of list ?? []) {
      if ((a.family !== 'IPv4' && a.family !== 4) || a.internal || a.address.startsWith('169.254.')) continue;
      const [first, second] = a.address.split('.').map(Number);
      found.push({ address: a.address, tailscale: first === 100 && second >= 64 && second <= 127 });
    }
  }
  return found;
}

// Whether Windows Firewall lets other devices (phones, friends through Tailscale) reach the server: an enabled
// inbound Allow rule for its exe, and no Block rule (a Block rule wins). Resolves { allowed, blocked }, or null when
// it can't be checked. Reading the rules needs no administrator rights.
export function checkFirewall(exe) {
  return new Promise((resolve) => {
    if (process.platform !== 'win32') return resolve(null);
    const script = `$exe = '${String(exe).replace(/'/g, "''")}'; `
      + '$rules = @(Get-NetFirewallApplicationFilter -ErrorAction SilentlyContinue | Where-Object { $_.Program -ieq $exe } | Get-NetFirewallRule -ErrorAction SilentlyContinue | Where-Object { $_.Direction -eq \'Inbound\' -and $_.Enabled -eq \'True\' }); '
      + "'{0}|{1}' -f @($rules | Where-Object { $_.Action -eq 'Allow' }).Count, @($rules | Where-Object { $_.Action -eq 'Block' }).Count";
    execFile('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command', script], { timeout: 60000, windowsHide: true }, (error, stdout) => {
      const m = /(\d+)\|(\d+)/.exec(String(stdout));
      resolve(error || !m ? null : { allowed: Number(m[1]) > 0, blocked: Number(m[2]) > 0 });
    });
  });
}

// What both kinds of server share. Subclasses provide send(command) and the `running` getter, and call onLine()
// for every console line. Events: output (line), vz (message from the addon), started ({ attached }).
export class ConsoleServer extends EventEmitter {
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
    if (line.includes('Server started.')) this.serverStarted();
    this.emit('output', line);
  }

  serverStarted() {
    this.emit('started', { attached: false });
  }

  // Shows a chat message to one player through the addon.
  tell(name, text) {
    this.send('scriptevent vz:tell ' + asciiJson({ name, text }));
  }

  // Asks the addon to send its zones, players and a hello again (after the bot connects to a running server).
  askAddon() {
    this.send('scriptevent vz:hello ' + asciiJson({}));
  }

  // Sends the Discord side (which zone is tied to which voice channel, and the channel lists) to the addon,
  // split over several commands: begin (with a number the addon confirms), zone chunks, guild chunks, end.
  sendLinks({ id = 0, zones, guilds, lobby }) {
    if (!this.running) return;
    this.send('scriptevent vz:links ' + asciiJson({ k: 'begin', id }));
    for (const z of chunkByJson(zones, STDIN_LINE_MAX)) if (z.length) this.send('scriptevent vz:links ' + asciiJson({ k: 'zone', z }));
    for (const guild of guilds) {
      for (const ch of chunkByJson(guild.channels, STDIN_LINE_MAX - 150)) this.send('scriptevent vz:links ' + asciiJson({ k: 'guild', id: guild.id, name: guild.name, ch }));
    }
    this.send('scriptevent vz:links ' + asciiJson({ k: 'end', lobby }));
  }
}

export class BedrockServer extends ConsoleServer {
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
      this.emit('exit', code, {});
    });
  }

  send(command) {
    if (this.proc?.stdin.writable) this.proc.stdin.write(command + '\n');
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

  close() {}
}
