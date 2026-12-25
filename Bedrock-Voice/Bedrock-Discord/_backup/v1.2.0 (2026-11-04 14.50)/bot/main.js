// Bedrock-Discord: starts the Minecraft server in server\ (if it is there) and the Discord bot together.
// Run it with start.bat. Server commands (op, list, stop ...) can be typed in this window as usual.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import readline from 'node:readline';
import { loadConfig, tokenProblem } from './config.js';
import { allowList, installPacks, prepareProperties, readProperty, serverExe } from './bds.js';
import { startApp } from './app.js';

const log = (tag, text) => console.log(`[${new Date().toTimeString().slice(0, 8)}] [${tag}] ${text}`);

// IPv4 addresses friends can use, skipping Hyper-V/WSL virtual adapters. Tailscale addresses are 100.64-100.127.x.x.
function addresses() {
  const found = [];
  for (const [name, list] of Object.entries(os.networkInterfaces())) {
    if (/^vEthernet/i.test(name)) continue;
    for (const a of list ?? []) {
      if ((a.family !== 'IPv4' && a.family !== 4) || a.internal || a.address.startsWith('169.254.')) continue;
      const [first, second] = a.address.split('.').map(Number);
      found.push(first === 100 && second >= 64 && second <= 127 ? `${a.address} (Tailscale)` : a.address);
    }
  }
  return found;
}

function alreadyRunning() {
  if (process.platform !== 'win32') return false;
  try {
    return execFileSync('tasklist', ['/FI', 'IMAGENAME eq bedrock_server.exe', '/NH'], { encoding: 'utf8' }).includes('bedrock_server.exe');
  } catch {
    return false;
  }
}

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

log('ระบบ', 'Bedrock-Discord กำลังเริ่ม — ปิดด้วย Ctrl+C หรือพิมพ์ stop');
if (fs.existsSync(serverExe(config.bdsDir))) {
  try {
    const { level, changed } = installPacks({ addonDir: config.addonDir, bdsDir: config.bdsDir });
    log('เกม', changed.length ? `อัปเดต addon Voice Zones (${changed.join(', ')}) ให้โลก "${level}" แล้ว` : `โลก "${level}" มี addon Voice Zones รุ่นล่าสุดอยู่แล้ว`);
    const set = prepareProperties(config.bdsDir);
    if (set.length) log('เกม', `ตั้งค่าใน server.properties ให้แล้ว: ${set.map((key) => key + '=true').join(', ')} (addon ต้องใช้)`);
  } catch (e) {
    log('ผิดพลาด', `เตรียมเซิร์ฟไม่สำเร็จ: ${e.message}`);
    process.exit(1);
  }
  if (alreadyRunning()) log('เกม', 'มี bedrock_server.exe เปิดค้างอยู่แล้ว ถ้าเซิร์ฟเปิดไม่ขึ้นให้ปิดตัวเก่าใน Task Manager');
  const port = readProperty(config.bdsDir, 'server-port') || '19132';
  log('เกม', `กำลังเปิดเซิร์ฟ Minecraft... ที่อยู่เครื่องนี้: ${addresses().join(' / ') || '(ไม่พบ)'} พอร์ต ${port}`);
  log('เกม', 'ให้ตัวเองเป็นแอดมิน: พอเซิร์ฟเปิดเสร็จ พิมพ์  op ชื่อในเกม  ในหน้าต่างนี้');
  const allow = allowList(config.bdsDir);
  if (allow.on) {
    log('เกม', allow.names.length
      ? `allow-list เปิดอยู่ เข้าได้เฉพาะ: ${allow.names.join(', ')} (เพิ่มคน: allowlist add ชื่อในเกม)`
      : 'allow-list เปิดอยู่แต่ยังไม่มีชื่อ ยังไม่มีใครเข้าได้ — พิมพ์  allowlist add ชื่อในเกม  ทีละคน (รวมตัวเอง)');
  }
} else {
  log('เกม', `ยังไม่มี Bedrock Dedicated Server ใน ${config.bdsDir} — เปิดแค่บอท Discord ไปก่อน (วิธีใส่เซิร์ฟอยู่ใน วิธีใช้.txt)`);
}

const app = startApp({ config, log, serverOptions: { dir: config.bdsDir } });

let stopping = false;
async function shutdown() {
  if (stopping) {
    log('ระบบ', 'ปิดทันที');
    app.server.kill();
    process.exit(1);
  }
  stopping = true;
  log('ระบบ', app.server.running ? 'กำลังปิด... รอเซิร์ฟบันทึกโลกสักครู่' : 'กำลังปิดบอท...');
  await app.stop();
  process.exit(0);
}

// A wrong token can't fix itself; without a server to keep up, stop so start.bat shows the message.
app.discord.on('fatal', () => {
  if (!app.server.running) shutdown();
});

app.server.on('exit', (code) => {
  if (stopping) return;
  stopping = true;
  log('เกม', `เซิร์ฟ Minecraft ปิดแล้ว (code ${code}) ปิดบอทด้วย`);
  app.stop().finally(() => process.exit(0));
});

const input = readline.createInterface({ input: process.stdin, terminal: false });
input.on('line', (line) => {
  const command = line.trim();
  if (!command) return;
  if (/^(stop|exit|quit)$/i.test(command)) return void shutdown();
  if (!app.server.running) return log('ระบบ', 'เซิร์ฟ Minecraft ไม่ได้เปิดอยู่ พิมพ์ stop เพื่อปิดบอท');
  app.server.send(command);
});

for (const signal of ['SIGINT', 'SIGBREAK', 'SIGHUP', 'SIGTERM']) process.on(signal, shutdown);
process.on('exit', () => app.server.kill()); // never leave a hidden server running behind
process.on('uncaughtException', (e) => log('ผิดพลาด', e.stack ?? String(e)));
process.on('unhandledRejection', (e) => log('ผิดพลาด', e?.stack ?? String(e)));
