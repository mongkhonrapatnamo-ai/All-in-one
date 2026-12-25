// Wires the pieces together: Discord client + Minecraft server + Voice Zones logic. The server is either the one in
// server\ on this computer (BedrockServer, a child process) or one at a game host, MC4.in or FalixNodes (RemoteServer,
// through the host's API). The bot keeps running while the server is started, stopped or restarted (from the web page,
// the console, or the host's own page). main.js runs this.
import fs from 'node:fs';
import path from 'node:path';
import { DiscordClient } from './discord-client.js';
import { BedrockServer, checkFirewall, cleanGamertag, networkAddresses, readProperty, serverExe } from './bds.js';
import { allowList, editAllowlist, installAddon, installPacks, listAddons, prepareProperties, setAddonEnabled } from './addons.js';
import { Falix, safeLink } from './falix.js';
import { hostFiles, localFiles } from './files.js';
import { Panel } from './panel.js';
import { RemoteServer } from './remote.js';
import { VoiceZones } from './voice.js';

const HELLO_WAIT_MS = 60000;

// Recent lines for the web page: { n, t, kind, text }. main.js keeps one for the whole run, so the page's console
// carries on when the app is started again (after switching between this computer and MC4).
export function createLogbook(max = 800) {
  const lines = [];
  let seq = 0;
  return {
    add(text, kind) {
      lines.push({ n: ++seq, t: Date.now(), kind, text });
      if (lines.length > max) lines.shift();
    },
    since: (n) => lines.filter((line) => line.n > n),
  };
}

function makeHost({ config, serverOptions, hostOptions = {} }) {
  if (config.host === 'mc4' || config.host === 'falix') {
    const falix = config.host === 'falix';
    const panel = falix
      ? new Falix({ api: config.falix?.api, key: config.falix?.key, fetchImpl: hostOptions.fetch })
      : new Panel({ url: config.mc4?.panel, key: config.mc4?.key, fetchImpl: hostOptions.fetch });
    const serverId = falix ? config.falix?.server : config.mc4?.server;
    const server = new RemoteServer({ panel, serverId, WebSocketImpl: hostOptions.WebSocket, sendGapMs: hostOptions.sendGapMs });
    return { kind: config.host, label: panel.label, panel, server, files: hostFiles(panel, () => server.id) };
  }
  return { kind: 'local', label: '', panel: null, server: new BedrockServer(serverOptions ?? { dir: config.bdsDir }), files: localFiles(config.bdsDir) };
}

export function startApp({ config, discordOptions, serverOptions, hostOptions, log, print = console.log, autoStart = true, book = createLogbook() }) {
  const say = (tag, text) => {
    log(tag, text);
    book.add(`[${tag}] ${text}`, 'bot');
  };

  const host = makeHost({ config, serverOptions, hostOptions });
  const { server, files } = host;
  const remote = host.kind !== 'local';
  const label = host.label; // MC4 / Falix
  const where = remote ? `เซิร์ฟบน ${label}` : 'เซิร์ฟ Minecraft';
  const discord = new DiscordClient(config.token, discordOptions);
  const zones = new VoiceZones({ discord, server, config, log: say, access: { allow: (name) => allow(name), addresses: () => joinInfo() } });
  let state = 'stopped'; // stopped | starting | running | stopping
  let wanted = false; // the server should be running: an exit we didn't ask for is a crash
  let startedAt = null;
  let restartNeeded = false;
  let helloSeen = false;
  let helloTimer = null;
  let stopping = false; // the bot itself asked the server to stop
  let prepared = false; // the packs and settings were checked for this run of the server
  let preparedAt = 0; // when they were last checked (a host counts API calls: no second check right away)
  let firstStatus = true; // at a host: the first state it reports (the server is started then if it's off)
  let lastProblem = null;
  let verify = null; // { url, at }: Falix wants a human to confirm before a free server starts
  let timer = null; // Falix: when the free server shuts itself down
  const refreshTimer = async () => {
    if (!host.panel?.timer || !server.ready) return;
    try {
      timer = await host.panel.timer(server.id);
    } catch {
      // keep the last one
    }
  };
  const timerTimer = host.panel?.timer ? setInterval(refreshTimer, 60000) : null;
  const pendingOps = new Map(); // lower-case gamertag -> gamertag, made op when they join
  let firewall = null; // { allowed, blocked }: whether other devices may connect (Windows Firewall), checked now and then
  let allowCache = { on: false, names: [] };
  let addonCache = null;

  const checkWall = async () => {
    if (remote) return null;
    firewall = await checkFirewall(path.resolve(serverExe(config.bdsDir)));
    return firewall;
  };
  checkWall();
  const wallTimer = remote ? null : setInterval(checkWall, 5 * 60 * 1000);
  const refreshAllow = async () => {
    if (remote && !server.ready) return allowCache;
    try {
      allowCache = await allowList(files);
    } catch {
      // keep the last one
    }
    return allowCache;
  };
  refreshAllow();
  const allowTimer = setInterval(refreshAllow, !remote ? 5000 : host.kind === 'falix' ? 60000 : 30000); // Falix counts API calls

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
    book.add(line, /\bERROR\b/.test(line) ? 'error' : /\bWARN\b/.test(line) ? 'warn' : 'server');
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
  server.on('started', ({ attached = false } = {}) => {
    const was = state;
    state = 'running';
    wanted = true;
    if (was !== 'running') startedAt = attached && server.uptime ? Date.now() - server.uptime : Date.now();
    zones.syncGame(); // the console takes commands now; earlier channel lists may have been typed too soon
    if (attached) {
      helloSeen = false;
      server.askAddon(); // a server that was already up: its zones and players come again
    }
    if (remote && !prepared) checkHostPacks(); // started from the host's own page, or up before the bot came
    verify = null;
    refreshTimer();
    clearTimeout(helloTimer);
    if (helloSeen) return;
    helloTimer = setTimeout(() => {
      if (helloSeen || restartNeeded || state !== 'running') return;
      say('เกม', remote
        ? `ยังไม่เห็นสัญญาณจาก addon Voice Zones ใน${where} — กดรีสตาร์ทในหน้าเว็บ แล้วดูว่ามีข้อความ error ของ [Scripting] ในคอนโซลไหม และเซิร์ฟเป็นเวอร์ชันล่าสุด`
        : 'ยังไม่เห็นสัญญาณจาก addon Voice Zones: ดูว่ามีข้อความ error ของ [Scripting] ด้านบนไหม และเซิร์ฟเป็นเวอร์ชัน 1.21.100 ขึ้นไป');
    }, HELLO_WAIT_MS);
  });
  server.on('failed', (error) => {
    state = 'stopped';
    wanted = false;
    if (error.actionUrl && safeLink(error.actionUrl)) verify = { url: safeLink(error.actionUrl), at: Date.now() };
    say('เกม', `เปิด${where} ไม่ได้: ${error.message}`);
  });
  server.on('exit', (code, info = {}) => {
    clearTimeout(helloTimer);
    const crashed = wanted && !stopping && !info.requested && !info.unseen;
    state = 'stopped';
    wanted = false;
    startedAt = null;
    prepared = false;
    zones.serverStopped();
    if (info.unseen) {
      say('เกม', `${where}ปิดอยู่ (ปิดไประหว่างที่บอทต่อคอนโซลไม่ได้)`);
    } else if (crashed) {
      say('เกม', remote ? `${where} ดับเอง — โฮสต์อาจเปิดให้ใหม่เอง หรือกดเปิดในหน้าเว็บ` : `เซิร์ฟ Minecraft ดับเอง (code ${code}) — กดเปิดใหม่ในหน้าเว็บ หรือพิมพ์ start`);
      zones.report(null, remote ? `💥 ${where} ดับเอง` : `💥 เซิร์ฟ Minecraft ดับเอง (code ${code})`);
    } else {
      say('เกม', remote ? `${where} ปิดแล้ว (บอทยังทำงานอยู่ เปิดใหม่ได้จากหน้าเว็บ)` : 'เซิร์ฟ Minecraft ปิดแล้ว (บอทยังทำงานอยู่ เปิดใหม่ได้จากหน้าเว็บ หรือพิมพ์ start)');
    }
  });

  if (remote) {
    let shown = false;
    server.on('info', (info) => {
      const warn = info.preview
        ? ` — ⚠️ เป็น Bedrock Preview มือถือที่ใช้เกมปกติเข้าไม่ได้ เปลี่ยนเป็น Vanilla Bedrock ในเว็บ ${label}`
        : info.bedrock === false ? ' — ⚠️ ดูไม่เหมือนเซิร์ฟ Bedrock' : '';
      if (!shown) say('เกม', `พบ${where}: ${info.name}${info.address ? ` (${info.address.host} พอร์ต ${info.address.port})` : ''}${warn}`);
      shown = true;
      refreshAllow();
      refreshTimer();
    });
    server.on('link', (up) => {
      say('เกม', up ? `เชื่อมคอนโซลของ${where} แล้ว` : `หลุดจากคอนโซลของ${where} กำลังต่อใหม่...`);
      if (up) lastProblem = null;
    });
    server.on('problem', (text) => {
      if (text !== lastProblem) say('เกม', `${label}: ${text}`);
      lastProblem = text;
    });
    server.on('fatal', (e) => {
      if (e.message !== lastProblem) say('เกม', `เชื่อม${where} ไม่ได้: ${e.message}`);
      lastProblem = e.message;
    });
    // Someone pressed start / stop on the host's own page (or the host restarted a crashed server).
    server.on('state', (next, prev) => {
      if (next === 'starting' && state === 'stopped') {
        state = 'starting';
        wanted = true;
        helloSeen = false;
        restartNeeded = false;
        if (prev !== 'unknown') say('เกม', `${where} กำลังเปิด...`);
      } else if (next === 'stopping' && state !== 'stopping') {
        state = 'stopping';
        wanted = false;
        if (!stopping) say('เกม', `${where} กำลังปิด (สั่งจากที่อื่น เช่นหน้าเว็บ ${label})`);
      }
      if (prev === 'unknown' && firstStatus) {
        firstStatus = false;
        if (next === 'offline' && autoStart) startServer().then((r) => r.ok || say('เกม', r.message));
      }
    });
  }

  // Puts the Voice Zones packs into the world and sets the server.properties the addon needs.
  // Returns { changed, retired, set }: what had to change.
  async function prepare() {
    const result = { changed: [], retired: [], set: [] };
    if (config.addonDir && fs.existsSync(config.addonDir)) {
      const { level, changed, retired } = await installPacks({ files, addonDir: config.addonDir });
      Object.assign(result, { changed, retired });
      say('เกม', changed.length ? `อัปเดต addon Voice Zones (${changed.join(', ')}) ให้โลก "${level}" แล้ว` : `โลก "${level}" มี addon Voice Zones รุ่นล่าสุดอยู่แล้ว`);
      if (retired.length) say('เกม', `ปิด Voice Zones ชุดที่ซ้ำในโลกแล้ว: ${retired.join(', ')} — ย้ายไปไว้ใน _replaced_packs (2 ชุดทำให้เมนูซ้อนกันและบอทได้ข้อความซ้ำ)`);
      addonCache = null;
    }
    if (!remote && !fs.existsSync(path.join(config.bdsDir, 'server.properties'))) return result;
    result.set = await prepareProperties(files);
    if (result.set.length) say('เกม', `ตั้งค่าใน server.properties ให้แล้ว: ${result.set.map((key) => key + '=true').join(', ')} (addon ต้องใช้)`);
    return result;
  }

  // At a host: the server came up without the bot preparing it. Put the addon in; it loads on the next restart,
  // which happens right away when nobody is playing.
  async function checkHostPacks() {
    prepared = true;
    let result;
    try {
      result = await prepare();
      preparedAt = Date.now();
    } catch (e) {
      say('ผิดพลาด', `ตรวจ addon ใน${where} ไม่สำเร็จ: ${e.message}`);
      return;
    }
    if (!result.changed.length && !result.retired.length && !result.set.length) return;
    restartNeeded = true;
    const count = await server.playerCount();
    if (count === 0 && state === 'running') {
      say('เกม', `ใส่ addon ให้${where} แล้ว ยังไม่มีใครในเกม จึงรีสตาร์ทเซิร์ฟให้เลย (addon จะทำงานหลังรีสตาร์ท)`);
      restartServer().catch((e) => say('ผิดพลาด', e.message));
    } else {
      say('เกม', `ใส่ addon ให้${where} แล้ว — ต้องรีสตาร์ทเซิร์ฟ 1 ครั้งถึงจะทำงาน${count ? ` (มีคนในเกม ${count} คน เลยยังไม่รีสตาร์ทให้)` : ''} กด รีสตาร์ท ในหน้าเว็บได้เลย`);
    }
  }

  async function startServer() {
    if (state !== 'stopped') return { ok: false, message: 'เซิร์ฟเปิดอยู่แล้ว' };
    if (remote && !server.ready) return { ok: false, message: server.problem ?? `ยังเชื่อมกับ${where} ไม่ได้ รอสักครู่` };
    if (!server.installed) return { ok: false, message: `ไม่พบ Bedrock Dedicated Server ใน ${config.bdsDir}` };
    state = 'starting';
    wanted = true;
    helloSeen = false;
    restartNeeded = false;
    const fresh = host.kind === 'falix' && Date.now() - preparedAt < 120000; // Falix counts API calls: just checked (the restart after putting the addon in)
    if (remote && !fresh) say('เกม', `กำลังเตรียม${where} (ตรวจ addon และการตั้งค่า)...`);
    try {
      if (!fresh) {
        await prepare();
        preparedAt = Date.now();
      }
      prepared = true;
    } catch (e) {
      if (remote && e.status === 409) {
        // a free Falix server that is off keeps its files in storage: the addon goes in once it's up
        prepared = false;
        say('เกม', `ยังแก้ไฟล์ของ${where} ตอนนี้ไม่ได้ (เซิร์ฟปิดอยู่) — จะใส่ addon ให้หลังเซิร์ฟเปิด`);
      } else {
        state = 'stopped';
        wanted = false;
        say('ผิดพลาด', `เตรียมเซิร์ฟไม่สำเร็จ: ${e.message}`);
        return { ok: false, message: e.message };
      }
    }
    say('เกม', remote ? `กำลังเปิด${where}...` : 'กำลังเปิดเซิร์ฟ Minecraft...');
    server.start();
    return { ok: true };
  }

  async function stopServer() {
    if (state === 'stopped') return { ok: false, message: 'เซิร์ฟปิดอยู่แล้ว' };
    const before = state;
    wanted = false;
    state = 'stopping';
    stopping = true;
    say('เกม', `กำลังปิด${where} (บันทึกโลกก่อน)...`);
    try {
      await server.stop();
    } catch (e) {
      if (state === 'stopping') {
        state = before;
        wanted = true;
      }
      say('ผิดพลาด', `ปิด${where} ไม่สำเร็จ: ${e.message}`);
      return { ok: false, message: e.message };
    } finally {
      stopping = false;
    }
    return { ok: true };
  }

  async function restartServer() {
    if (state !== 'stopped') {
      const stopped = await stopServer();
      if (!stopped.ok) return stopped;
    }
    return startServer();
  }

  // allowlist.json + reload, so the change works without a restart.
  async function allow(name, add = true) {
    const clean = cleanGamertag(name);
    if (!clean) throw new Error('ชื่อในเกมไม่ถูกต้อง (ห้ามมีเครื่องหมายคำพูด ยาวไม่เกิน 32 ตัว)');
    if (remote && !server.ready) throw new Error(server.problem ?? `ยังเชื่อมกับ${where} ไม่ได้ ลองใหม่อีกสักครู่`);
    const changed = await editAllowlist(files, clean, add);
    if (changed && server.running) server.send('allowlist reload');
    if (changed) say('เกม', `${add ? 'เพิ่ม' : 'เอา'} ${clean} ${add ? 'เข้า' : 'ออกจาก'} allowlist แล้ว`);
    await refreshAllow();
    return { name: clean, changed };
  }

  // allow-list=true / false in server.properties (the server reads it when it starts).
  async function setAllowlistOn(on) {
    if (remote && !server.ready) throw new Error(server.problem ?? `ยังเชื่อมกับ${where} ไม่ได้ ลองใหม่อีกสักครู่`);
    const changed = await prepareProperties(files, { 'allow-list': on ? 'true' : 'false' });
    if (changed.length) {
      markRestartNeeded();
      say('เกม', `${on ? 'เปิด' : 'ปิด'} allow-list ใน server.properties แล้ว — มีผลหลังรีสตาร์ทเซิร์ฟ${on ? ' (เข้าได้เฉพาะคนในรายชื่อ)' : ''}`);
    }
    await refreshAllow();
    return { on, changed: changed.length > 0 };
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
    book.add('> ' + line, 'input');
    server.send(line);
    return { ok: true };
  }

  // How players reach the server: this computer's addresses, or the address the host gave the server.
  function joinInfo() {
    if (remote) {
      const a = server.info?.address;
      return { remote: true, port: a ? String(a.port) : '', addresses: a ? [{ address: a.host, tailscale: false, public: true }] : [] };
    }
    return { remote: false, port: readProperty(config.bdsDir, 'server-port') || '19132', addresses: networkAddresses() };
  }

  function snapshot(since = 0) {
    const guilds = [...discord.guilds.values()];
    return {
      server: {
        host: host.kind,
        state,
        startedAt,
        installed: server.installed,
        restartNeeded,
        firewall,
        hosted: remote ? {
          label,
          panel: host.panel.url,
          id: server.id || null,
          name: server.info?.name ?? null,
          egg: server.info?.egg ?? '',
          preview: Boolean(server.info?.preview),
          linked: server.linked,
          problem: server.problem,
          timer: timer?.active && timer.shutdown_at ? { at: timer.shutdown_at, type: timer.type ?? null } : null,
          verifyUrl: verify && state === 'stopped' && Date.now() - verify.at < 5 * 60000 ? verify.url : null,
        } : null,
        ...joinInfo(),
      },
      discord: {
        online: Boolean(discord.user) && discord.ws?.readyState === 1,
        user: discord.user?.username ?? null,
        guilds: guilds.map((g) => ({ name: g.name, voice: zones.voiceChannels(g).length })),
      },
      zones: { count: zones.zones.length, linked: zones.zones.filter((z) => guilds.some((g) => zones.zoneChannel(g, z.name))).length },
      players: [...zones.players].map(([name, p]) => ({ name, zone: p.zone ?? null, linked: Boolean(zones.userOf(name)) })),
      allowlist: allowCache,
      pendingOps: [...pendingOps.values()],
      logs: book.since(since),
    };
  }

  function markRestartNeeded() {
    if (state !== 'stopped') restartNeeded = true;
  }

  const notReady = () => {
    if (remote && !server.ready) throw new Error(server.problem ?? `ยังเชื่อมกับ${where} ไม่ได้`);
  };

  async function addons() {
    notReady();
    if (addonCache && Date.now() - addonCache.at < (remote ? 60000 : 2000)) return addonCache.data;
    const data = await listAddons(files);
    addonCache = { at: Date.now(), data };
    return data;
  }

  async function uploadAddon(buffer, fileName) {
    notReady();
    const result = await installAddon({ files, buffer, fileName });
    addonCache = null;
    if (result.installed.length) {
      markRestartNeeded();
      say('เกม', `ติดตั้งแอดออนจาก ${fileName}: ${result.installed.map((p) => `${p.name} (${p.kind === 'behavior' ? 'BP' : 'RP'} ${p.version})`).join(', ')}`);
    }
    return result;
  }

  async function toggleAddon(uuid, enabled) {
    notReady();
    const pack = await setAddonEnabled(files, uuid, enabled);
    addonCache = null;
    markRestartNeeded();
    say('เกม', `${enabled ? 'เปิด' : 'ปิด'}แอดออน ${pack.name} ในโลก`);
    return pack;
  }

  // Closes the bot. The server on this computer is stopped first; a server at the host keeps running there.
  async function quit() {
    clearTimeout(helloTimer);
    clearInterval(wallTimer);
    clearInterval(allowTimer);
    clearInterval(timerTimer);
    wanted = false;
    if (!remote && state !== 'stopped') await stopServer();
    server.close();
    await zones.stop(); // posts the last log lines while Discord is still connected
    discord.close();
  }

  discord.connect();
  if (remote) server.attach();
  else if (autoStart && server.installed) startServer();

  return {
    discord,
    server,
    zones,
    host: host.kind,
    label, // MC4 / Falix ('' on this computer)
    say, // log a line in this window and on the web page
    get state() {
      return state;
    },
    startServer,
    stopServer,
    restartServer,
    allow,
    setAllowlistOn,
    op,
    command,
    snapshot,
    addons,
    uploadAddon,
    toggleAddon,
    markRestartNeeded,
    checkFirewall: checkWall,
    quit,
    stop: quit,
  };
}
