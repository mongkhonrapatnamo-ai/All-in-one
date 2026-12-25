// Bedrock-Discord: the Discord bot, the Minecraft server and the control web page, all from start.bat. The server is
// the one in server\ on this computer, or one at a game host: MC4.in (SERVER_HOST=mc4 in config.env) or FalixNodes
// (SERVER_HOST=falix), or set it up on the web page. Server commands (allowlist, op, list ...) can still be typed in
// this window. "start" / "restart" control the server, "stop" closes the bot (and the server on this computer; one at
// a host keeps running).
import { exec } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { HOST_LABEL, loadConfig, saveEnvValues, tokenProblem } from './config.js';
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
  if (config.host === 'falix') {
    log('เกม', 'ใช้เซิร์ฟบน Falix — บอทต่อคอนโซลของเซิร์ฟที่นั่น ไม่ได้เปิดเซิร์ฟในเครื่องนี้');
    if (!config.falix.key) log('เกม', 'ยังไม่มี FALIX_API_KEY — ใส่ key ในหน้าควบคุม (การ์ด เซิร์ฟอยู่ที่ไหน)');
    log('เกม', 'เซิร์ฟฟรีของ Falix ดับเองเมื่อไม่มีคนเล่น — ก่อนเล่นกดเปิดในหน้าควบคุม หรือกด Start ในเว็บ Falix แล้วบอทจะต่อเข้าไปเอง');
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
    log('เกม', `ยังไม่มี Bedrock Dedicated Server ใน ${config.bdsDir} — เปิดแค่บอท Discord ไปก่อน (วิธีใส่เซิร์ฟอยู่ใน วิธีใช้.txt หรือใช้เซิร์ฟบน Falix / MC4)`);
  }
}

log('ระบบ', 'Bedrock-Discord กำลังเริ่ม — ปิดด้วย Ctrl+C หรือพิมพ์ stop');
describe();

const book = createLogbook();
const launch = () => startApp({ config, log, book, serverOptions: { dir: config.bdsDir }, autoStart: config.autoStart });
let app = launch();

// The settings of the server in use, to see whether a change needs the app started again.
const hostSettings = (c) => JSON.stringify([c.host, c.host === 'mc4' ? c.mc4 : c.host === 'falix' ? c.falix : null]);

// Where the server runs, changed on the web page: saved in config.env, then the app starts again with it
// (the server on this computer is stopped first; a server at a host is left running).
// change: { host: 'local' | 'mc4' | 'falix', panel?, key?, server?, forget?: 'mc4' | 'falix' }
let switching = false;
async function switchHost(change) {
  if (switching) throw new Error('กำลังสลับอยู่ รอสักครู่');
  switching = true;
  try {
    const host = change.host === 'mc4' || change.host === 'falix' ? change.host : 'local';
    const values = { SERVER_HOST: host };
    if (host === 'mc4' && change.key) Object.assign(values, { MC4_PANEL: change.panel, MC4_API_KEY: change.key, MC4_SERVER: change.server });
    if (host === 'falix' && change.key) Object.assign(values, { FALIX_API_KEY: change.key, FALIX_SERVER: change.server });
    if (change.forget === 'mc4') Object.assign(values, { MC4_API_KEY: '', MC4_SERVER: '' });
    if (change.forget === 'falix') Object.assign(values, { FALIX_API_KEY: '', FALIX_SERVER: '' });
    saveEnvValues(config.file, values);
    const next = loadConfig();
    const forgot = change.forget ? `ลบ key ของ ${HOST_LABEL[change.forget]} ออกจาก config.env แล้ว` : '';
    if (hostSettings(next) === hostSettings(config)) {
      config = next; // nothing to restart: the same server as before
      app.say('ระบบ', forgot || (host === 'local' ? 'ใช้เซิร์ฟในเครื่องนี้อยู่แล้ว' : `ใช้เซิร์ฟนี้บน ${HOST_LABEL[host]} อยู่แล้ว`));
      return;
    }
    app.say('ระบบ', [forgot, host === 'local' ? 'กำลังกลับมาใช้เซิร์ฟในเครื่องนี้...' : `บันทึกแล้ว กำลังสลับไปใช้เซิร์ฟบน ${HOST_LABEL[host]}...`].filter(Boolean).join(' — '));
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
  if (app.host !== 'local') log('ระบบ', `กำลังปิดบอท... (เซิร์ฟบน ${app.label} ยังเปิดอยู่ คนยังเล่นได้ แต่ห้องเสียงจะไม่ย้ายตามโซนจนกว่าจะเปิด start.bat ใหม่)`);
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
