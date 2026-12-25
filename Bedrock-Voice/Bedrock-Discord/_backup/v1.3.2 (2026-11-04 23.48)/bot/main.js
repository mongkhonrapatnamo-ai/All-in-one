// Bedrock-Discord: the Discord bot, the Minecraft server in server\ and the control web page, all from start.bat.
// Server commands (allowlist, op, list ...) can still be typed in this window. "start" / "restart" control the
// server, "stop" closes everything.
import { exec } from 'node:child_process';
import fs from 'node:fs';
import readline from 'node:readline';
import { loadConfig, tokenProblem } from './config.js';
import { allowList, networkAddresses, readProperty, runningCopy, serverExe } from './bds.js';
import { startApp } from './app.js';
import { startWeb } from './web.js';

const log = (tag, text) => console.log(`[${new Date().toTimeString().slice(0, 8)}] [${tag}] ${text}`);

if (typeof WebSocket === 'undefined') {
  log('ระบบ', `Node.js ${process.version} เก่าเกินไป ต้องใช้ 22 ขึ้นไป (โหลดที่ https://nodejs.org)`);
  process.exit(1);
}

const config = loadConfig();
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

log('ระบบ', 'Bedrock-Discord กำลังเริ่ม — ปิดด้วย Ctrl+C หรือพิมพ์ stop');
if (fs.existsSync(serverExe(config.bdsDir))) {
  const port = readProperty(config.bdsDir, 'server-port') || '19132';
  const addresses = networkAddresses().map((a) => a.address + (a.tailscale ? ' (Tailscale)' : ''));
  log('เกม', `เข้าเซิร์ฟ: เครื่องนี้ใช้ 127.0.0.1 · เครื่องอื่น ${addresses.join(' / ') || '(ไม่พบ)'} · พอร์ต ${port}`);
  const allow = allowList(config.bdsDir);
  if (allow.on) {
    log('เกม', allow.names.length
      ? `คนที่เข้าเซิร์ฟได้: ${allow.names.join(', ')}`
      : 'ยังไม่มีใครเข้าเซิร์ฟได้ — ใส่ชื่อในเกมของคุณในหน้าเว็บ (คนที่เข้าเซิร์ฟได้) หรือพิมพ์  allowlist add ชื่อในเกม');
  }
} else {
  log('เกม', `ยังไม่มี Bedrock Dedicated Server ใน ${config.bdsDir} — เปิดแค่บอท Discord ไปก่อน (วิธีใส่เซิร์ฟอยู่ใน วิธีใช้.txt)`);
}

const app = startApp({ config, log, serverOptions: { dir: config.bdsDir }, autoStart: config.autoStart });
const web = startWeb({ app, config, log: app.say, port: config.webPort, onQuit: () => shutdown() });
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
  log('ระบบ', app.state !== 'stopped' ? 'กำลังปิด... รอเซิร์ฟบันทึกโลกสักครู่' : 'กำลังปิดบอท...');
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
    const result = app.startServer();
    if (!result.ok) log('ระบบ', result.message);
    return;
  }
  if (/^restart$/i.test(command)) return void app.restartServer().catch((e) => log('ผิดพลาด', e.message));
  if (app.state === 'stopped') return log('ระบบ', 'เซิร์ฟปิดอยู่ — พิมพ์ start เพื่อเปิด หรือ stop เพื่อปิดบอท');
  app.command(command);
});

for (const signal of ['SIGINT', 'SIGBREAK', 'SIGHUP', 'SIGTERM']) process.on(signal, shutdown);
process.on('exit', () => app.server.kill()); // never leave a hidden server running behind
process.on('uncaughtException', (e) => log('ผิดพลาด', e.stack ?? String(e)));
process.on('unhandledRejection', (e) => log('ผิดพลาด', e?.stack ?? String(e)));
