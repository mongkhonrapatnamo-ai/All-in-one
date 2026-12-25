// Bedrock-Discord: the Discord bot, the Minecraft server and the control web page, all from start.bat. The server is
// the one in server\ on this computer, or one rented at MC4.in (SERVER_HOST=mc4 in config.env, or set it up on the
// web page). Server commands (allowlist, op, list ...) can still be typed in this window. "start" / "restart"
// control the server, "stop" closes the bot (and the server on this computer; one at MC4 keeps running).
import { exec } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { loadConfig, saveEnvValues, tokenProblem } from './config.js';
import { networkAddresses, readProperty, runningCopy, serverExe } from './bds.js';
import { createLogbook, startApp } from './app.js';
import { startWeb } from './web.js';

const log = (tag, text) => console.log(`[${new Date().toTimeString().slice(0, 8)}] [${tag}] ${text}`);

if (typeof WebSocket === 'undefined') {
  log('ระบบ', `Node.js ${process.version} เก่าเกินไป ต้องใช้ 22 ขึ้นไป (โหลดที่ https://nodejs.org)`);
  process.exit(1);
}

let config = loadConfig();
const problem = tokenProblem(config.token);
if (problem) {
  log('ระบบ', problem);
  log('ระบบ', `เปิดไฟล์ ${config.file} ใส่ token แล้วเปิด start.bat ใหม่`);
  process.exit(1);
}

const other = runningCopy(config.bdsDir);
if (other) {
  log('ระบบ', `start.bat เปิดอยู่แล้วอีกหน้าต่าง: ${other}`);
  log('ระบบ', 'เปิดซ้ำจะมีเซิร์ฟ 2 ตัวใช้โลกเดียวกัน (โลกเสียได้) และบอทตอบ Discord ซ้ำ');
  log('ระบบ', 'ใช้หน้าต่างเดิมต่อได้เลย หรือพิมพ์ stop ในหน้าต่างเดิมก่อน แล้วค่อยเปิด start.bat ใหม่');
  process.exit(1);
}

function describe() {
  if (config.host === 'mc4') {
    log('เกม', `ใช้เซิร์ฟบน MC4 (${config.mc4.panel}) — บอทต่อคอนโซลของเซิร์ฟที่นั่น ไม่ได้เปิดเซิร์ฟในเครื่องนี้`);
    if (!config.mc4.key) log('เกม', 'ยังไม่มี MC4_API_KEY — ใส่ key ในหน้าควบคุม (การ์ด เซิร์ฟอยู่ที่ไหน)');
    return;
  }
  if (fs.existsSync(serverExe(config.bdsDir))) {
    const port = readProperty(config.bdsDir, 'server-port') || '19132';
    const addresses = networkAddresses().map((a) => a.address + (a.tailscale ? ' (Tailscale)' : ''));
    log('เกม', `เข้าเซิร์ฟ: เครื่องนี้ใช้ 127.0.0.1 · เครื่องอื่น ${addresses.join(' / ') || '(ไม่พบ)'} · พอร์ต ${port}`);
    if (/^true$/i.test(readProperty(config.bdsDir, 'allow-list') ?? '')) {
      let names = [];
      try {
        names = JSON.parse(fs.readFileSync(path.join(config.bdsDir, 'allowlist.json'), 'utf8')).map((entry) => entry.name).filter(Boolean);
      } catch {
        // no list yet
      }
      log('เกม', names.length
        ? `คนที่เข้าเซิร์ฟได้: ${names.join(', ')}`
        : 'ยังไม่มีใครเข้าเซิร์ฟได้ — ใส่ชื่อในเกมของคุณในหน้าเว็บ (คนที่เข้าเซิร์ฟได้) หรือพิมพ์  allowlist add ชื่อในเกม');
    }
  } else {
    log('เกม', `ยังไม่มี Bedrock Dedicated Server ใน ${config.bdsDir} — เปิดแค่บอท Discord ไปก่อน (วิธีใส่เซิร์ฟอยู่ใน วิธีใช้.txt หรือใช้เซิร์ฟบน MC4)`);
  }
}

log('ระบบ', 'Bedrock-Discord กำลังเริ่ม — ปิดด้วย Ctrl+C หรือพิมพ์ stop');
describe();

const book = createLogbook();
const launch = () => startApp({ config, log, book, serverOptions: { dir: config.bdsDir }, autoStart: config.autoStart });
let app = launch();

// Where the server runs, changed on the web page: saved in config.env, then the app starts again with it
// (the server on this computer is stopped first; a server at MC4 is left running).
let switching = false;
async function switchHost(change) {
  if (switching) throw new Error('กำลังสลับอยู่ รอสักครู่');
  switching = true;
  try {
    const values = { SERVER_HOST: change.host === 'mc4' ? 'mc4' : 'local' };
    if (change.host === 'mc4') Object.assign(values, { MC4_PANEL: change.panel, MC4_API_KEY: change.key, MC4_SERVER: change.server });
    if (change.forget) Object.assign(values, { MC4_API_KEY: '', MC4_SERVER: '' });
    saveEnvValues(config.file, values);
    const next = loadConfig();
    if (next.host === 'local' && config.host === 'local') {
      config = next; // nothing to restart: still the server on this computer
      app.say('ระบบ', change.forget ? 'ลบ key ของ MC4 ออกจาก config.env แล้ว' : 'ใช้เซิร์ฟในเครื่องนี้อยู่แล้ว');
      return;
    }
    app.say('ระบบ', change.host === 'mc4' ? 'บันทึกแล้ว กำลังสลับไปใช้เซิร์ฟบน MC4...' : change.forget ? 'ลบ key ของ MC4 แล้ว กำลังกลับมาใช้เซิร์ฟในเครื่องนี้...' : 'กำลังกลับมาใช้เซิร์ฟในเครื่องนี้...');
    await app.quit();
    config = next;
    describe();
    app = launch();
  } finally {
    switching = false;
  }
}

const web = startWeb({ getApp: () => app, getConfig: () => config, log, port: config.webPort, onQuit: () => shutdown(), onSwitch: switchHost });
web.ready
  .then(({ url }) => {
    log('เว็บ', `==== หน้าควบคุมเซิร์ฟ: ${url}  (เปิดในเบราว์เซอร์ของเครื่องนี้ หรือดับเบิลคลิก หน้าควบคุมเซิร์ฟ.url) ====`);
    if (config.openBrowser && process.platform === 'win32') {
      exec(`start "" "${url}"`, { windowsHide: true }, (error) => {
        if (error) log('เว็บ', `เปิดเบราว์เซอร์เองไม่ได้ (${error.message}) — พิมพ์ ${url} ในเบราว์เซอร์แทน`);
      });
    }
  })
  .catch((e) => log('เว็บ', `เปิดหน้าเว็บไม่ได้: ${e.message}`));

let stopping = false;
async function shutdown() {
  if (stopping) {
    log('ระบบ', 'ปิดทันที');
    app.server.kill();
    process.exit(1);
  }
  stopping = true;
  if (app.host === 'mc4') log('ระบบ', 'กำลังปิดบอท... (เซิร์ฟบน MC4 ยังเปิดอยู่ คนยังเล่นได้ แต่ห้องเสียงจะไม่ย้ายตามโซนจนกว่าจะเปิด start.bat ใหม่)');
  else log('ระบบ', app.state !== 'stopped' ? 'กำลังปิด... รอเซิร์ฟบันทึกโลกสักครู่' : 'กำลังปิดบอท...');
  web.close();
  await app.quit();
  process.exit(0);
}

const input = readline.createInterface({ input: process.stdin, terminal: false });
input.on('line', (line) => {
  const command = line.trim();
  if (!command) return;
  if (/^(stop|exit|quit)$/i.test(command)) return void shutdown();
  if (/^start$/i.test(command)) {
    app.startServer().then((result) => result.ok || log('ระบบ', result.message)).catch((e) => log('ผิดพลาด', e.message));
    return;
  }
  if (/^restart$/i.test(command)) return void app.restartServer().catch((e) => log('ผิดพลาด', e.message));
  if (app.state === 'stopped') return log('ระบบ', 'เซิร์ฟปิดอยู่ — พิมพ์ start เพื่อเปิด หรือ stop เพื่อปิดบอท');
  app.command(command);
});

for (const signal of ['SIGINT', 'SIGBREAK', 'SIGHUP', 'SIGTERM']) process.on(signal, shutdown);
process.on('exit', () => app.server.kill()); // never leave a hidden server running behind (a server at MC4 is left alone)
process.on('uncaughtException', (e) => log('ผิดพลาด', e.stack ?? String(e)));
process.on('unhandledRejection', (e) => log('ผิดพลาด', e?.stack ?? String(e)));
