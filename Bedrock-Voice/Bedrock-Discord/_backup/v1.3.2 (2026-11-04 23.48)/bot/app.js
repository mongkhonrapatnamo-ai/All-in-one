// Wires the pieces together: Discord client + Minecraft server + Voice Zones logic. The bot keeps running while
// the server is started, stopped or restarted (from the web page or the console). main.js runs this.
import fs from 'node:fs';
import path from 'node:path';
import { DiscordClient } from './discord-client.js';
import { BedrockServer, allowList, checkFirewall, cleanGamertag, editAllowlist, installPacks, networkAddresses, prepareProperties, readProperty, serverExe } from './bds.js';
import { VoiceZones } from './voice.js';

const HELLO_WAIT_MS = 60000;
const LOG_LINES = 800;

export function startApp({ config, discordOptions, serverOptions, log, print = console.log, autoStart = true }) {
  const lines = []; // recent console lines for the web page: { n, t, kind, text }
  let seq = 0;
  const remember = (text, kind) => {
    lines.push({ n: ++seq, t: Date.now(), kind, text });
    if (lines.length > LOG_LINES) lines.shift();
  };
  const say = (tag, text) => {
    log(tag, text);
    remember(`[${tag}] ${text}`, 'bot');
  };

  const discord = new DiscordClient(config.token, discordOptions);
  const server = new BedrockServer(serverOptions ?? { dir: config.bdsDir });
  const zones = new VoiceZones({ discord, server, config, log: say, access: { allow: (name) => allow(name), addresses: () => joinInfo() } });
  let state = 'stopped'; // stopped | starting | running | stopping
  let wanted = false; // the server should be running: an exit we didn't ask for is a crash
  let startedAt = null;
  let restartNeeded = false;
  let helloSeen = false;
  let helloTimer = null;
  const pendingOps = new Map(); // lower-case gamertag -> gamertag, made op when they join
  let firewall = null; // { allowed, blocked }: whether other devices may connect (Windows Firewall), checked now and then
  const checkWall = async () => {
    firewall = await checkFirewall(path.resolve(serverExe(config.bdsDir)));
    return firewall;
  };
  checkWall();
  const wallTimer = setInterval(checkWall, 5 * 60 * 1000);

  discord.on('ready', (count) => {
    say('ดิส', `บอท ${discord.user.username} ออนไลน์แล้ว อยู่ใน ${count} เซิร์ฟ`);
    say('ดิส', `ลิงก์เชิญบอทเข้าเซิร์ฟ (ใช้ได้หลายเซิร์ฟ): ${discord.inviteUrl()}`);
    if (!count) say('ดิส', 'บอทยังไม่ได้อยู่ในเซิร์ฟไหน เปิดลิงก์ด้านบนแล้วเลือกเซิร์ฟ Discord');
  });
  discord.on('guild', (guild) => {
    say('ดิส', `พร้อมใช้ในเซิร์ฟ: ${guild.name}`);
    zones.onGuild(guild);
  });
  discord.on('guildRemoved', (guild) => zones.onGuildRemoved(guild));
  discord.on('channel', (event) => zones.onChannel(event));
  discord.on('voice', (event) => zones.onVoice(event));
  discord.on('interaction', (interaction) => zones.onInteraction(interaction));
  discord.on('disconnect', (code, delay) => say('ดิส', `หลุดจาก Discord (${code}) จะต่อใหม่ใน ${Math.round(delay / 1000)} วินาที`));
  discord.on('fatal', (code, why) => say('ดิส', `เชื่อม Discord ไม่ได้: ${why} (${code})`));

  server.on('output', (line) => {
    print(line);
    remember(line, /\bERROR\b/.test(line) ? 'error' : /\bWARN\b/.test(line) ? 'warn' : 'server');
  });
  server.on('vz', (msg) => {
    if (msg.t === 'hello') {
      helloSeen = true;
      clearTimeout(helloTimer);
    }
    if (msg.t === 'join' && pendingOps.has(String(msg.name).toLowerCase())) {
      pendingOps.delete(String(msg.name).toLowerCase());
      server.send(`op "${msg.name}"`);
      say('เกม', `ให้ ${msg.name} เป็นแอดมิน (op) แล้ว`);
    }
    zones.onAddon(msg);
  });
  server.on('started', () => {
    state = 'running';
    startedAt = Date.now();
    zones.syncGame(); // the console takes commands now; earlier channel lists may have been typed too soon
    if (helloSeen) return;
    helloTimer = setTimeout(() => {
      say('เกม', 'ยังไม่เห็นสัญญาณจาก addon Voice Zones: ดูว่ามีข้อความ error ของ [Scripting] ด้านบนไหม และเซิร์ฟเป็นเวอร์ชัน 1.21.100 ขึ้นไป');
    }, HELLO_WAIT_MS);
  });
  server.on('failed', (error) => {
    state = 'stopped';
    wanted = false;
    say('เกม', `เปิดเซิร์ฟ Minecraft ไม่ได้: ${error.message}`);
  });
  server.on('exit', (code) => {
    clearTimeout(helloTimer);
    const crashed = wanted;
    state = 'stopped';
    wanted = false;
    startedAt = null;
    zones.serverStopped();
    if (crashed) {
      say('เกม', `เซิร์ฟ Minecraft ดับเอง (code ${code}) — กดเปิดใหม่ในหน้าเว็บ หรือพิมพ์ start`);
      zones.report(null, `💥 เซิร์ฟ Minecraft ดับเอง (code ${code})`);
    } else {
      say('เกม', 'เซิร์ฟ Minecraft ปิดแล้ว (บอทยังทำงานอยู่ เปิดใหม่ได้จากหน้าเว็บ หรือพิมพ์ start)');
    }
  });

  // Puts the Voice Zones packs into the world and sets the server.properties the addon needs.
  function prepare() {
    if (config.addonDir && fs.existsSync(config.addonDir)) {
      const { level, changed } = installPacks({ addonDir: config.addonDir, bdsDir: config.bdsDir });
      say('เกม', changed.length ? `อัปเดต addon Voice Zones (${changed.join(', ')}) ให้โลก "${level}" แล้ว` : `โลก "${level}" มี addon Voice Zones รุ่นล่าสุดอยู่แล้ว`);
    }
    if (!fs.existsSync(path.join(config.bdsDir, 'server.properties'))) return;
    const set = prepareProperties(config.bdsDir);
    if (set.length) say('เกม', `ตั้งค่าใน server.properties ให้แล้ว: ${set.map((key) => key + '=true').join(', ')} (addon ต้องใช้)`);
  }

  function startServer() {
    if (state !== 'stopped') return { ok: false, message: 'เซิร์ฟเปิดอยู่แล้ว' };
    if (!server.installed) return { ok: false, message: `ไม่พบ Bedrock Dedicated Server ใน ${config.bdsDir}` };
    try {
      prepare();
    } catch (e) {
      say('ผิดพลาด', `เตรียมเซิร์ฟไม่สำเร็จ: ${e.message}`);
      return { ok: false, message: e.message };
    }
    helloSeen = false;
    restartNeeded = false;
    state = 'starting';
    wanted = true;
    say('เกม', 'กำลังเปิดเซิร์ฟ Minecraft...');
    server.start();
    return { ok: true };
  }

  async function stopServer() {
    if (state === 'stopped') return { ok: false, message: 'เซิร์ฟปิดอยู่แล้ว' };
    wanted = false;
    state = 'stopping';
    say('เกม', 'กำลังปิดเซิร์ฟ Minecraft (บันทึกโลกก่อน)...');
    await server.stop();
    return { ok: true };
  }

  async function restartServer() {
    if (state !== 'stopped') await stopServer();
    return startServer();
  }

  // allowlist.json + reload, so the change works without a restart.
  function allow(name, add = true) {
    const clean = cleanGamertag(name);
    if (!clean) throw new Error('ชื่อในเกมไม่ถูกต้อง (ห้ามมีเครื่องหมายคำพูด ยาวไม่เกิน 32 ตัว)');
    const changed = editAllowlist(config.bdsDir, clean, add);
    if (changed && server.running) server.send('allowlist reload');
    if (changed) say('เกม', `${add ? 'เพิ่ม' : 'เอา'} ${clean} ${add ? 'เข้า' : 'ออกจาก'} allowlist แล้ว`);
    return { name: clean, changed };
  }

  // op works on players who are in the game; anyone else becomes op when they join.
  function op(name) {
    const clean = cleanGamertag(name);
    if (!clean) throw new Error('ชื่อในเกมไม่ถูกต้อง');
    const online = [...zones.players.keys()].find((p) => p.toLowerCase() === clean.toLowerCase());
    if (online && server.running) {
      server.send(`op "${online}"`);
      say('เกม', `ให้ ${online} เป็นแอดมิน (op) แล้ว`);
      return { name: online, now: true };
    }
    pendingOps.set(clean.toLowerCase(), clean);
    say('เกม', `${clean} จะได้เป็นแอดมิน (op) ตอนเข้าเกม`);
    return { name: clean, now: false };
  }

  function command(text) {
    const line = String(text ?? '').replace(/[\r\n]+/g, ' ').trim();
    if (!line) return { ok: false, message: 'พิมพ์คำสั่งก่อน' };
    if (!server.running) return { ok: false, message: 'เซิร์ฟปิดอยู่' };
    remember('> ' + line, 'input');
    server.send(line);
    return { ok: true };
  }

  function joinInfo() {
    return { port: readProperty(config.bdsDir, 'server-port') || '19132', addresses: networkAddresses() };
  }

  function snapshot(since = 0) {
    const guilds = [...discord.guilds.values()];
    return {
      server: { state, startedAt, installed: server.installed, restartNeeded, firewall, ...joinInfo() },
      discord: {
        online: Boolean(discord.user) && discord.ws?.readyState === 1,
        user: discord.user?.username ?? null,
        guilds: guilds.map((g) => ({ name: g.name, voice: zones.voiceChannels(g).length })),
      },
      zones: { count: zones.zones.length, linked: zones.zones.filter((z) => guilds.some((g) => zones.zoneChannel(g, z.name))).length },
      players: [...zones.players].map(([name, p]) => ({ name, zone: p.zone ?? null, linked: Boolean(zones.userOf(name)) })),
      allowlist: allowList(config.bdsDir),
      pendingOps: [...pendingOps.values()],
      logs: lines.filter((l) => l.n > since),
    };
  }

  async function quit() {
    clearTimeout(helloTimer);
    clearInterval(wallTimer);
    wanted = false;
    if (state !== 'stopped') await stopServer();
    await zones.stop(); // posts the last log lines while Discord is still connected
    discord.close();
  }

  discord.connect();
  if (autoStart && server.installed) startServer();

  return {
    discord,
    server,
    zones,
    say, // log a line in this window and on the web page
    get state() {
      return state;
    },
    startServer,
    stopServer,
    restartServer,
    allow,
    op,
    command,
    snapshot,
    markRestartNeeded() {
      if (state !== 'stopped') restartNeeded = true;
    },
    checkFirewall: checkWall,
    quit,
    stop: quit,
  };
}
