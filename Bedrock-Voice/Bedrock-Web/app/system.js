// Wires Bedrock-Web together: the Minecraft server (with the Voice Zones addon reporting where everyone is), the
// voice room, and the web page. main.js runs this; the tests run it with a stand-in server.
import { asciiJson, BedrockServer, cleanGamertag } from './bds.js';
import { editAllowlist, installPacks, prepareProperties } from './addons.js';
import { localFiles } from './files.js';
import { VoiceHub } from './voice.js';
import { startWeb } from './web.js';

// tls: { key, cert } for https · links: { https, http } addresses to show players · serverOptions: for the tests
export async function startSystem({ config, log, print = console.log, tls = null, links = {}, serverOptions, host = '0.0.0.0' }) {
  const files = localFiles(config.bdsDir);
  const server = new BedrockServer(serverOptions ?? { dir: config.bdsDir });

  async function allow(raw) {
    const name = cleanGamertag(raw);
    if (!name) throw new Error('ชื่อในเกมไม่ถูกต้อง (ห้ามมีเครื่องหมายคำพูด ยาวไม่เกิน 32 ตัว)');
    const changed = await editAllowlist(files, name, true);
    if (changed) {
      if (server.running) server.send('allowlist reload');
      log('เกม', `เพิ่ม ${name} เข้า allowlist แล้ว (ขอจากหน้าเว็บ)`);
    }
    return name;
  }

  const hub = new VoiceHub({
    range: config.range,
    rooms: config.rooms,
    dataDir: config.dataDir,
    log,
    tell: (name, text) => server.tell(name, text),
    allow: config.allowFromWeb ? allow : null,
    pageUrl: () => links.https ?? links.http ?? null,
  });

  // The addon waits for a "bot" to answer before it says it is connected; this server answers like one with no
  // Discord channels, then asks for everyone's position.
  const handshake = () => {
    if (!server.running) return;
    server.sendLinks({ id: 1, zones: [], guilds: [], lobby: '' });
    server.send('scriptevent vz:pos ' + asciiJson({ every: config.posEvery }));
  };
  let helloSeen = false;
  server.on('vz', (msg) => {
    if (msg.t === 'hello') {
      if (!helloSeen) log('เกม', 'addon Voice Zones ทำงานแล้ว (ส่งตำแหน่งผู้เล่นให้หน้าเว็บเสียง)');
      helloSeen = true;
      handshake();
    }
    if (msg.t === 'join') log('เกม', `${msg.name} เข้าเกม`);
    if (msg.t === 'leave') log('เกม', `${msg.name} ออกจากเกม`);
    if (msg.t === 'zev' && msg.kind === 'add') log('เกม', `${msg.by ?? '?'} สร้างโซน ${msg.name}`);
    hub.onAddon(msg);
  });
  server.on('output', (line) => print(line));
  server.on('started', () => {
    log('เกม', 'เซิร์ฟ Minecraft เปิดแล้ว');
    handshake();
    setTimeout(() => {
      if (!helloSeen) log('เกม', 'ยังไม่เห็นสัญญาณจาก addon Voice Zones: ดูว่ามีข้อความ error ของ [Scripting] ด้านบนไหม');
    }, 60000).unref();
  });
  server.on('failed', (e) => log('เกม', `เปิดเซิร์ฟ Minecraft ไม่ได้: ${e.message}`));
  server.on('exit', (code) => log('เกม', `เซิร์ฟ Minecraft ปิดแล้ว (code ${code})`));

  if (config.addonDir) {
    const { level, changed, retired } = await installPacks({ files, addonDir: config.addonDir });
    log('เกม', changed.length ? `อัปเดต addon Voice Zones (${changed.join(', ')}) ให้โลก "${level}" แล้ว` : `โลก "${level}" มี addon Voice Zones รุ่นล่าสุดอยู่แล้ว`);
    if (retired.length) log('เกม', `ปิด Voice Zones ชุดที่ซ้ำในโลกแล้ว: ${retired.join(', ')}`);
    const set = await prepareProperties(files);
    if (set.length) log('เกม', `ตั้งค่าใน server.properties ให้แล้ว: ${set.map((k) => k + '=true').join(', ')}`);
  }

  const web = await startWeb({
    port: config.webPort,
    httpsPort: config.httpsPort,
    host,
    tls,
    info: () => ({ https: links.https ?? null, range: config.range, rooms: config.rooms }),
    onSocket: (ws, meta) => hub.addClient(ws, meta),
  });

  if (server.installed) {
    log('เกม', 'กำลังเปิดเซิร์ฟ Minecraft...');
    server.start();
  } else {
    log('เกม', `ไม่พบ bedrock_server.exe ใน ${config.bdsDir}`);
  }

  return {
    server,
    hub,
    web,
    allow,
    command: (line) => server.send(line),
    async stop() {
      hub.close();
      web.close();
      await server.stop();
    },
  };
}
