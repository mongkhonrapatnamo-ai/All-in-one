// Bedrock-Web: the Minecraft server and a voice web page where players hear each other by distance in the game
// (no Discord). Started by start.bat. Type "stop" (or press Ctrl+C) to close; other lines go to the server console.
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { networkAddresses, runningCopy } from './bds.js';
import { loadConfig, ROOT } from './config.js';
import { startSystem } from './system.js';
import { tailscaleCert, tailscaleInfo } from './tailscale.js';

const log = (tag, text) => console.log(`[${new Date().toTimeString().slice(0, 8)}] [${tag}] ${text}`);

const config = loadConfig();
for (const dir of [config.bdsDir, path.join(ROOT, '..', 'Bedrock-Discord', 'server')]) {
  const other = fs.existsSync(dir) ? runningCopy(dir) : null;
  if (other) {
    log('ระบบ', `มีเซิร์ฟ Minecraft เปิดอยู่แล้ว: ${other} (${dir})`);
    log('ระบบ', 'ปิดตัวนั้นก่อน (พิมพ์ stop ในหน้าต่างของมัน) แล้วเปิด start.bat นี้ใหม่ — 2 เซิร์ฟใช้พอร์ต 19132 พร้อมกันไม่ได้');
    process.exit(1);
  }
}

log('ระบบ', 'Bedrock-Web กำลังเริ่ม — ปิดด้วย Ctrl+C หรือพิมพ์ stop');

// https for other devices: this computer's Tailscale name and certificate
const links = { http: `http://127.0.0.1:${config.webPort}`, https: null };
let tls = null;
const ts = config.tailscaleHttps ? await tailscaleInfo() : null;
if (ts && ts.https) {
  try {
    tls = await tailscaleCert(ts.name, config.dataDir);
    links.https = `https://${ts.name}:${config.httpsPort}`;
  } catch (e) {
    log('เว็บ', `ขอใบรับรอง https จาก Tailscale ไม่ได้: ${e.message}`);
  }
} else if (ts) {
  log('เว็บ', 'Tailscale ยังไม่เปิด HTTPS — เพื่อนจะใช้ไมค์ในหน้าเว็บไม่ได้ (เบราว์เซอร์ให้ใช้ไมค์เฉพาะ https)');
  log('เว็บ', 'เปิดครั้งเดียว: login.tailscale.com → DNS → HTTPS Certificates → Enable แล้วเปิด start.bat ใหม่');
}

let system;
try {
  system = await startSystem({ config, log, tls, links });
} catch (e) {
  log('ผิดพลาด', e.code === 'EADDRINUSE' ? `พอร์ต ${config.webPort} หรือ ${config.httpsPort} ถูกใช้อยู่ — ปิดโปรแกรมที่ใช้ หรือเปลี่ยน WEB_PORT / HTTPS_PORT ใน config.env` : e.stack ?? String(e));
  process.exit(1);
}

log('เว็บ', `==== หน้าเว็บเสียง (คอมเครื่องนี้): ${links.http} ====`);
if (links.https) log('เว็บ', `==== หน้าเว็บเสียง (มือถือ / เพื่อนผ่าน Tailscale): ${links.https} ====`);
const lan = networkAddresses().filter((a) => !a.tailscale).map((a) => `http://${a.address}:${config.webPort}`);
if (!links.https && lan.length) log('เว็บ', `เครื่องอื่นเปิด ${lan.join(' / ')} ได้ แต่ไมค์จะใช้ไม่ได้จนกว่าจะมี https`);
if (ts?.ip) log('เกม', `เพื่อนผ่าน Tailscale เข้าเซิร์ฟ: IP ${ts.ip} พอร์ต 19132`);

let stopping = false;
async function shutdown() {
  if (stopping) {
    log('ระบบ', 'ปิดทันที');
    system.server.kill();
    process.exit(1);
  }
  stopping = true;
  log('ระบบ', 'กำลังปิด... รอเซิร์ฟบันทึกโลกสักครู่');
  await system.stop();
  process.exit(0);
}

readline.createInterface({ input: process.stdin, terminal: false }).on('line', (line) => {
  const command = line.trim();
  if (!command) return;
  if (/^(stop|exit|quit)$/i.test(command)) return void shutdown();
  if (/^voice$/i.test(command)) {
    const who = system.hub.summary();
    return log('เสียง', who.length ? `เชื่อมหน้าเว็บอยู่ ${who.length} คน: ${who.join(', ')}` : 'ยังไม่มีใครเชื่อมหน้าเว็บ');
  }
  system.command(command);
});
for (const signal of ['SIGINT', 'SIGBREAK', 'SIGHUP', 'SIGTERM']) process.on(signal, shutdown);
process.on('exit', () => system?.server.kill());
process.on('uncaughtException', (e) => log('ผิดพลาด', e.stack ?? String(e)));
process.on('unhandledRejection', (e) => log('ผิดพลาด', e?.stack ?? String(e)));
