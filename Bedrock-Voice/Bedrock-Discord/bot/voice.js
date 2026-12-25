// Voice Zones logic: links Discord users to gamertags and moves each linked player into the voice channel tied to
// their zone, in whichever Discord server they are in voice. The bot never creates channels. In each server:
//   command channel  settings panel. Two ways to tie a zone to an existing voice channel (admins only):
//                    pick a zone then a channel, or pick a channel and get a 4-digit code to type in game.
//                    Every new zone made in game also gets its own message there with a channel menu.
//   check channel    a table of every zone: tied or not, which channel, coordinates, who is inside
//   log channel      what happened: zones made in game, links, moves, joins
// Those text channels are found by name (command/คำสั่ง, ตรวจสอบ/check, log/บันทึก) or picked with /setup.
// Until a zone is tied to a channel, a voice channel with exactly the zone's name is used.
import fs from 'node:fs';
import path from 'node:path';

const TEXT = 0;
const VOICE = 2;
const ANNOUNCEMENT = 5;
const CODE_TTL = 10 * 60 * 1000;
const PERMISSION_ERRORS = [50001, 50013]; // missing access / missing permissions
const NOT_IN_VOICE = 40032;
const UNKNOWN_MESSAGE = 10008;
const RETRY_AFTER_DENIED = 2 * 60 * 1000; // don't keep hammering Discord with requests it will refuse
const POST_EVERY = 3000; // log and alert lines are sent in batches so a busy game can't hit Discord's rate limits
const LINKS_ACK_MS = 5000; // the game confirms the channel lists it got; they are sent again when it doesn't
const MANAGE_GUILD = 1n << 5n;
const ADMINISTRATOR = 1n << 3n;
const PAGE = 24; // zones per page in the panel menu (Discord allows 25 options; one may be "outside every zone")
const PROMPTS_AT_ONCE = 20;
const OVERWORLD = 'minecraft:overworld';

const ROLES = {
  command: { name: 'ห้องคำสั่ง', pattern: /(^|[^a-z])(commands?|cmds?|settings?|setup)($|[^a-z])|คำสั่ง|ตั้งค่า/ },
  check: { name: 'ห้องตรวจสอบ', pattern: /(^|[^a-z])(check|status|monitor)($|[^a-z])|ตรวจสอบ|สถานะ/ },
  log: { name: 'ห้อง log', pattern: /(^|[^a-z])logs?($|[^a-z])|บันทึก|ล็อก/ },
};

const norm = (name) => String(name ?? '').normalize('NFC').trim().toLowerCase();
const displayName = (user) => user.global_name || user.username;
const mention = (userId) => `<@${userId}>`;
const channelMention = (channelId) => `<#${channelId}>`;
const dimName = (dim) => ({ [OVERWORLD]: 'โลกปกติ', 'minecraft:nether': 'เนเธอร์', 'minecraft:the_end': 'ดิเอนด์' })[dim] ?? dim;

function hash(text) {
  let h = 2166136261;
  for (const ch of String(text)) h = Math.imul(h ^ ch.codePointAt(0), 16777619) >>> 0;
  return h.toString(36);
}

const zoneKey = (name) => 'z' + hash(name);

export function coords(zone) {
  const cx = Math.floor((zone.x1 + zone.x2) / 2);
  const cz = Math.floor((zone.z1 + zone.z2) / 2);
  const height = zone.y1 !== undefined ? `Y ${zone.y1} ถึง ${zone.y2}` : 'สูงตลอด';
  const dim = zone.dim && zone.dim !== OVERWORLD ? ` · ${dimName(zone.dim)}` : '';
  return `X ${zone.x1} ถึง ${zone.x2} · Z ${zone.z1} ถึง ${zone.z2} · ${height} · กลาง ${cx}, ${cz}${dim}`;
}

const COMMANDS = [
  {
    name: 'join',
    type: 1,
    description: 'ขอเข้าเซิร์ฟ Minecraft: ใส่ชื่อในเกม บอทเพิ่มให้เข้าได้ + บอกวิธีเข้า + รหัสเชื่อมบัญชี',
    options: [{ type: 3, name: 'gamertag', description: 'ชื่อในเกม (Xbox Gamertag) ดูได้มุมขวาบนของหน้าเมนู Minecraft', required: true, max_length: 32 }],
  },
  { name: 'link', type: 1, description: 'เชื่อมบัญชี Discord กับชื่อในเกม Minecraft (ได้รหัสไปพิมพ์ /vz:link ในเกม)' },
  { name: 'unlink', type: 1, description: 'ยกเลิกการเชื่อมกับชื่อในเกม' },
  { name: 'status', type: 1, description: 'ดูการเชื่อม โซนที่อยู่ และคนที่อยู่ในเกม' },
  {
    name: 'setup',
    type: 1,
    description: 'ใช้ห้องนี้เป็นห้องคำสั่ง / ห้องตรวจสอบ / ห้อง log ของบอท (แอดมิน)',
    default_member_permissions: String(MANAGE_GUILD),
    options: [
      {
        type: 3,
        name: 'role',
        description: 'ห้องนี้ใช้ทำอะไร',
        required: true,
        choices: [
          { name: 'ห้องคำสั่ง: แผงผูกโซนกับห้องเสียง', value: 'command' },
          { name: 'ห้องตรวจสอบ: ตารางโซน พิกัด และสถานะการผูก', value: 'check' },
          { name: 'ห้อง log: บันทึกเหตุการณ์', value: 'log' },
        ],
      },
    ],
  },
];

// Joins lines into messages that fit Discord's 2000-character limit.
function batches(lines, max = 1900) {
  const out = [];
  let current = '';
  for (const line of lines) {
    const piece = line.slice(0, max);
    if (current && current.length + 1 + piece.length > max) {
      out.push(current);
      current = '';
    }
    current = current ? current + '\n' + piece : piece;
  }
  if (current) out.push(current);
  return out;
}

// As many items as fit in max characters (joined with sep), then a note about the rest.
function fitLines(lines, max, more, sep = '\n') {
  let text = '';
  for (const [i, line] of lines.entries()) {
    if (text && text.length + sep.length + line.length > max) return text + sep + more(lines.length - i);
    text += (text ? sep : '') + line;
  }
  return text;
}

export class VoiceZones {
  // access (optional): { allow(gamertag) → { name, changed }, addresses() → { port, addresses } } for /join
  constructor({ discord, server, config, log, access = null }) {
    this.discord = discord;
    this.server = server;
    this.config = config;
    this.log = log;
    this.access = access;
    this.zoneParts = [];
    this.announceZones = false; // the zone list that follows "hello" is always reported
    this.players = new Map(); // gamertag -> { zone } for players in the game; zone undefined until first reported
    this.pending = new Map(); // account link code -> { userId, guildId, token, display, expires }
    this.pairs = new Map(); // zone link code -> { guildId, channelId, userId, display, token, expires }
    this.prompts = new Map(); // "guild id|zone name" -> { channel, id }: the channel menu posted for a new zone
    this.timers = new Map(); // gamertag -> pending move
    this.tasks = new Map(); // key -> scheduled panel/board/game update
    this.chains = new Map(); // key -> running update, so two updates of one message never overlap
    this.denied = new Map(); // "guild id:action" -> time until which we don't try that action again
    this.warned = new Set();
    this.greeted = new Set();
    this.postQueue = new Map(); // "guild id|role" -> lines waiting to be posted
    this.postTimer = null;
    this.linksId = 0; // number of the last channel list sent to the game
    this.linksAck = 0; // number of the last one the game confirmed
    this.linksTimer = null;
    this.linksLogged = false;
    this.linksFile = path.join(config.dataDir, 'links.json');
    this.settingsFile = path.join(config.dataDir, 'guilds.json');
    this.zonesFile = path.join(config.dataDir, 'zones.json');
    this.links = new Map(Object.entries(this.readJson(this.linksFile)).map(([id, name]) => [id, String(name)])); // Discord user id -> gamertag
    // guild id -> { command, check, log: text channel ids, panel, board, panelPage, lobby, zones: { zone name: voice channel id | null } }
    this.settings = this.readJson(this.settingsFile);
    // zone objects from the addon: { name, dim, x1, z1, x2, z2, y1?, y2?, tp?, by? }. The last list is kept on disk,
    // so the panel shows the zones (and they can be tied) while the Minecraft server is off.
    const saved = this.readJson(this.zonesFile).zones;
    this.zones = Array.isArray(saved) ? saved.filter((zone) => typeof zone?.name === 'string') : [];
  }

  async stop() {
    for (const timer of [...this.timers.values(), ...this.tasks.values()]) clearTimeout(timer);
    clearTimeout(this.linksTimer);
    this.timers.clear();
    this.tasks.clear();
    await this.flushPosts();
  }

  zoneNames() {
    return this.zones.map((zone) => zone.name);
  }

  get remote() {
    return this.config.host === 'mc4' || this.config.host === 'falix';
  }

  // Which server the players must be on, for messages.
  get serverPlace() {
    return this.remote ? `เซิร์ฟบน ${this.config.host === 'falix' ? 'Falix' : 'MC4'}` : 'เซิร์ฟที่เปิดจาก start.bat';
  }

  // ---- messages from the addon ----

  onAddon(msg) {
    switch (msg.t) {
      case 'hello':
        this.announceZones = true;
        this.log('เกม', msg.again ? 'addon Voice Zones ตอบแล้ว (เซิร์ฟเปิดอยู่ก่อนบอทมา)' : 'addon Voice Zones ทำงานแล้ว');
        this.report(null, msg.again ? '🔗 บอทเชื่อมกับเซิร์ฟ Minecraft แล้ว' : '🟢 เซิร์ฟ Minecraft เปิดแล้ว');
        break;
      case 'zones':
        this.receiveZones(msg);
        break;
      case 'zev':
        this.onZoneEvent(msg);
        break;
      case 'map':
        this.gameMap(msg);
        break;
      case 'need':
        this.syncGame(100);
        break;
      case 'got':
        this.linksReceived(msg);
        break;
      case 'join':
        if (!this.players.has(msg.name)) this.players.set(msg.name, { zone: undefined });
        this.log('เกม', `${msg.name} เข้าเกม${this.userOf(msg.name) ? '' : ' (ยังไม่ได้เชื่อม Discord)'}`);
        this.report(null, `🎮 ${msg.name} เข้าเกม`);
        break;
      case 'leave':
        this.leave(msg.name);
        break;
      case 'zone':
        this.setZone(msg.name, msg.zone ?? null);
        break;
      case 'sync':
        this.sync(Array.isArray(msg.players) ? msg.players : []);
        break;
      case 'link': {
        // /vz:link takes both kinds of codes: a zone code (from picking a voice channel) or an account code (/link)
        const code = String(msg.code);
        if (this.pairs.has(code)) this.finishPair(msg.name, code, msg.zone ?? null, msg.op === true);
        else this.finishLink(msg.name, code);
        break;
      }
      case 'pair':
        this.gamePair(msg);
        break;
    }
  }

  // The zone list can come in several lines (part 1 of 3, ...).
  receiveZones(msg) {
    if (!msg.part || msg.part === 1) this.zoneParts = [];
    this.zoneParts.push(...(msg.list ?? []).map((zone) => (typeof zone === 'string' ? { name: zone } : zone)));
    if (msg.part && msg.part !== msg.of) return;
    const list = this.zoneParts;
    this.zoneParts = [];
    const changed = JSON.stringify(list) !== JSON.stringify(this.zones);
    this.zones = list;
    if (changed) this.writeJson(this.zonesFile, { zones: list });
    if (!changed && !this.announceZones) return;
    if (this.announceZones) {
      this.announceZones = false;
      const text = list.length ? `โซนในโลก (${list.length}): ${this.zoneNames().join(', ')}` : 'ยังไม่มีโซนในโลก (แอดมินพิมพ์ /vz:tools ในเกมเพื่อรับไม้สร้างโซน)';
      this.log('เกม', text);
      this.report(null, '🗺️ ' + text);
    }
    this.refreshAll();
  }

  onZoneEvent({ kind, name, from, by, zone }) {
    if (kind === 'rename' || kind === 'delete') {
      for (const settings of Object.values(this.settings)) {
        if (!settings.zones || !Object.hasOwn(settings.zones, kind === 'rename' ? from : name)) continue;
        if (kind === 'rename') settings.zones[name] = settings.zones[from];
        delete settings.zones[kind === 'rename' ? from : name];
      }
      this.saveSettings();
      for (const guild of this.discord.guilds.values()) {
        if (kind === 'rename') this.movePrompt(guild, from, name);
        else this.closePrompt(guild, name, `🗑️ โซน **${name}** ถูกลบในเกมแล้ว`);
      }
    }
    const where = zone ? coords(zone) : '';
    const what = {
      new: `🆕 ${by} สร้างโซน **${name}**`,
      edit: `✏️ ${by} แก้ขอบเขตโซน **${name}**`,
      rename: `🏷️ ${by} เปลี่ยนชื่อโซน **${from}** เป็น **${name}**`,
      delete: `🗑️ ${by} ลบโซน **${name}**`,
    }[kind];
    if (!what) return;
    this.log('เกม', what.replace(/\*\*/g, ''));
    this.report(null, where && kind !== 'delete' ? `${what} · 📍 ${where}` : what);
    for (const guild of this.discord.guilds.values()) {
      if (kind === 'delete') {
        this.alert(guild, what);
        continue;
      }
      const state = this.zoneState(guild, name);
      const command = this.roleChannel(guild, 'command');
      const hint = state.channel ? '' : ` → เลือกห้องเสียงได้เลยที่ ${command ? channelMention(command.id) : 'ห้องคำสั่ง'} หรือใส่รหัสในไอเท็มตั้งค่าโซน`;
      this.alert(guild, `${what} — ${this.stateText(state)}${hint}${where ? `\n└ 📍 ${where}` : ''}`);
      if (kind === 'new' && !state.channel && zone) this.promptZone(guild, zone, by);
    }
  }

  serverStopped() {
    clearTimeout(this.linksTimer);
    this.linksLogged = false;
    if (this.players.size) this.report(null, `👋 ทุกคนหลุดจากเกม (${[...this.players.keys()].join(', ')})`);
    this.players.clear();
    this.report(null, '🔴 เซิร์ฟ Minecraft ปิดแล้ว');
    this.refreshAll();
  }

  leave(name) {
    if (!this.players.delete(name)) return;
    this.log('เกม', `${name} ออกจากเกม`);
    this.report(null, `👋 ${name} ออกจากเกม`);
    this.refreshBoards();
    if (this.config.lobbyOnLeave) this.schedule(name, 0);
  }

  setZone(name, zone) {
    const player = this.players.get(name) ?? {};
    const changed = player.zone !== zone;
    player.zone = zone;
    this.players.set(name, player);
    if (!changed) return;
    player.zoneAt = Date.now(); // for the "how long did the move take" note
    this.log('โซน', `${name} → ${zone ?? this.config.lobbyName}`);
    this.refreshBoards();
    this.schedule(name);
  }

  sync(list) {
    const online = new Set(list.map((p) => p.name));
    for (const name of [...this.players.keys()]) if (!online.has(name)) this.leave(name);
    for (const p of list) {
      if (!this.players.has(p.name)) this.players.set(p.name, { zone: undefined });
      if ('zone' in p) this.setZone(p.name, p.zone ?? null);
    }
  }

  // ---- which channel a zone uses ----

  voice(guild, id) {
    const channel = guild.channels.get(id);
    return channel?.type === VOICE ? channel : null;
  }

  voiceByName(guild, name) {
    const key = norm(name);
    for (const channel of guild.channels.values()) if (channel.type === VOICE && norm(channel.name) === key) return channel;
    return null;
  }

  voiceChannels(guild) {
    return [...guild.channels.values()].filter((c) => c.type === VOICE).sort((a, b) => (a.position ?? 0) - (b.position ?? 0));
  }

  // { channel, how }: how = picked (in the panel), name (same-name channel), off (picked "don't move"),
  // missing (the picked channel was deleted) or none.
  stateFor(guild, picked, hasPick, name) {
    if (hasPick) {
      if (picked === null) return { channel: null, how: 'off' };
      const channel = this.voice(guild, picked);
      return channel ? { channel, how: 'picked' } : { channel: null, how: 'missing' };
    }
    const channel = this.voiceByName(guild, name);
    return channel ? { channel, how: 'name' } : { channel: null, how: 'none' };
  }

  zoneState(guild, zoneName) {
    const picked = this.settings[guild.id]?.zones;
    return this.stateFor(guild, picked?.[zoneName], Boolean(picked && Object.hasOwn(picked, zoneName)), zoneName);
  }

  lobbyState(guild) {
    const settings = this.settings[guild.id];
    return this.stateFor(guild, settings?.lobby, Boolean(settings && Object.hasOwn(settings, 'lobby')), this.config.lobbyName);
  }

  // The "outside every zone" line is only shown while it does something (or its channel went missing).
  lobbyShown(state) {
    return state.how !== 'off' && state.how !== 'none';
  }

  zoneChannel(guild, zoneName) {
    return this.zoneState(guild, zoneName).channel;
  }

  lobbyChannel(guild) {
    return this.lobbyState(guild).channel;
  }

  // Names of the zones that use this voice channel.
  zonesUsing(guild, channelId) {
    return this.zones.filter((zone) => this.zoneChannel(guild, zone.name)?.id === channelId).map((zone) => zone.name);
  }

  stateIcon(state) {
    return { picked: '✅', name: '☑️', off: '⛔', missing: '⚠️', none: '❌' }[state.how];
  }

  stateText(state, plain = false) {
    const where = state.channel && (plain ? `🔊 ${state.channel.name}` : channelMention(state.channel.id));
    return {
      picked: where,
      name: `${where} (ชื่อตรงกัน)`,
      off: '⛔ ไม่ย้าย',
      missing: '⚠️ ห้องที่ผูกไว้ถูกลบแล้ว',
      none: '❌ ยังไม่ผูกห้อง',
    }[state.how];
  }

  isManaged(guild, channelId) {
    const channel = guild.channels.get(channelId);
    if (!channel || channel.type !== VOICE || channelId === guild.afk) return false;
    if (this.config.moveFromAny) return true;
    if (this.lobbyChannel(guild)?.id === channelId) return true;
    return this.zones.some((zone) => this.zoneChannel(guild, zone.name)?.id === channelId);
  }

  // ---- moving people ----

  // Moves wait a moment, so walking across the corner of a zone ends up as one move instead of three.
  schedule(name, delay = this.config.moveDelayMs) {
    clearTimeout(this.timers.get(name));
    this.timers.set(
      name,
      setTimeout(() => {
        this.timers.delete(name);
        this.apply(name).catch((e) => this.log('ผิดพลาด', `ย้ายห้อง ${name}: ${e.message}`));
      }, delay),
    );
  }

  async apply(name) {
    const userId = this.userOf(name);
    if (!userId) return;
    const here = this.discord.findVoice(userId);
    if (!here) return; // not in voice
    const player = this.players.get(name);
    if (!this.isManaged(here.guild, here.channelId)) {
      // a channel we leave alone (to talk outside the game): say so once, so "it doesn't move me" has an answer
      if (player?.zone && this.zoneChannel(here.guild, player.zone)) {
        const channel = here.guild.channels.get(here.channelId);
        this.warnOnce(
          `${here.guild.id}:unmanaged:${name}:${here.channelId}`,
          here.guild,
          `${name} อยู่ในห้องเสียง 🔊 ${channel?.name ?? '?'} ซึ่งไม่ได้ผูกกับโซนไหน บอทจึงไม่ย้าย (ห้องแบบนี้ไว้คุยนอกเกม) — เข้าห้องเสียงของโซนสักห้องก่อน แล้วบอทจะย้ายตามโซนให้เอง (หรือตั้ง MOVE_FROM=any ใน config.env ให้ย้ายจากทุกห้อง)`,
          'check',
        );
      }
      return;
    }
    if (!player && !this.config.lobbyOnLeave) return;
    if (player && player.zone === undefined) return; // the addon reports their zone within a second
    const zone = player ? player.zone : null;
    const target = zone ? this.zoneChannel(here.guild, zone) : this.lobbyChannel(here.guild);
    if (!target) {
      if (zone) this.warnOnce(`${here.guild.id}:unlinked:${zone}`, here.guild, `โซน **${zone}** ยังไม่ได้ผูกห้องเสียงในเซิร์ฟนี้ (${name} เข้าไปในโซนนี้) — ผูกได้ที่ห้องคำสั่ง`, 'check');
      return;
    }
    if (target.id === this.discord.findVoice(userId)?.channelId || this.isDenied(here.guild, 'ย้ายห้อง')) return;
    try {
      await this.discord.moveMember(here.guild.id, userId, target.id, `Voice Zones: ${name} → ${target.name}`);
      const took = player?.zoneAt ? ` · ${((Date.now() - player.zoneAt) / 1000).toFixed(1)} วิหลังเข้าโซน` : '';
      this.log('ย้าย', `${name} → ${target.name} (${here.guild.name})${took}`);
      this.report(here.guild, `🔀 ${mention(userId)} (${name}) → ${channelMention(target.id)}`);
    } catch (e) {
      this.explain(e, here.guild, 'ย้ายห้อง');
    }
  }

  explain(e, guild, what) {
    if (e.code === NOT_IN_VOICE) return; // they left voice just before the move
    if (PERMISSION_ERRORS.includes(e.code)) {
      this.denied.set(`${guild.id}:${what}`, Date.now() + RETRY_AFTER_DENIED);
      this.warnOnce(
        `${guild.id}:perm:${what}`,
        what === 'ส่งข้อความ' ? null : guild,
        `บอทไม่มีสิทธิ์${what}ในเซิร์ฟ "${guild.name}" — ให้บทบาทของบอทมีสิทธิ์ View Channels, Send Messages, Embed Links, Connect, Move Members บอทจะลองใหม่ทุก 2 นาที`,
      );
      return;
    }
    this.log('ผิดพลาด', `${what}ในเซิร์ฟ ${guild.name}: ${e.message}`);
  }

  isDenied(guild, what) {
    return (this.denied.get(`${guild.id}:${what}`) ?? 0) > Date.now();
  }

  warnOnce(key, guild, text, role = 'log') {
    if (this.warned.has(key)) return;
    this.warned.add(key);
    this.log('ดิส', text.replace(/\*\*/g, ''));
    if (guild) this.post(guild, role, '⚠️ ' + text);
  }

  // ---- text channels: log, alerts, settings panel, check table ----

  roleChannel(guild, role) {
    const chosen = guild.channels.get(this.settings[guild.id]?.[role]);
    if (chosen) return chosen;
    for (const channel of guild.channels.values()) {
      if ((channel.type === TEXT || channel.type === ANNOUNCEMENT) && ROLES[role].pattern.test(norm(channel.name))) return channel;
    }
    return null;
  }

  guildSettings(guild) {
    this.settings[guild.id] ??= {};
    return this.settings[guild.id];
  }

  saveSettings() {
    this.writeJson(this.settingsFile, this.settings);
  }

  report(guild, line) {
    this.post(guild, 'log', line);
  }

  alert(guild, line) {
    this.post(guild, 'check', line);
  }

  // Queues a line for one server's channel of that role, or every server's when guild is null.
  post(guild, role, line) {
    for (const target of guild ? [guild] : this.discord.guilds.values()) {
      const key = `${target.id}|${role}`;
      if (!this.postQueue.has(key)) this.postQueue.set(key, []);
      this.postQueue.get(key).push(line);
    }
    this.postTimer ??= setTimeout(() => this.flushPosts(), POST_EVERY);
  }

  async flushPosts() {
    clearTimeout(this.postTimer);
    this.postTimer = null;
    const queued = [...this.postQueue];
    this.postQueue.clear();
    await Promise.all(
      queued.map(async ([key, lines]) => {
        const [guildId, role] = key.split('|');
        const guild = this.discord.guilds.get(guildId);
        const channel = guild && this.roleChannel(guild, role);
        if (!channel || this.isDenied(guild, 'ส่งข้อความ')) return;
        for (const content of batches(lines)) {
          try {
            await this.discord.sendMessage(channel.id, content);
          } catch (e) {
            this.explain(e, guild, 'ส่งข้อความ');
            return;
          }
        }
      }),
    );
  }

  // Runs fn after `ms`, at most once per key at a time; the latest state is used when it runs.
  later(key, ms, fn) {
    if (this.tasks.has(key)) return;
    this.tasks.set(
      key,
      setTimeout(() => {
        this.tasks.delete(key);
        const run = (this.chains.get(key) ?? Promise.resolve()).then(fn).catch((e) => this.log('ผิดพลาด', `${key}: ${e.message}`));
        this.chains.set(key, run);
      }, ms),
    );
  }

  refresh(guild) {
    this.later(`${guild.id}:panel`, 1200, () => this.updatePanel(guild));
    this.later(`${guild.id}:board`, 2500, () => this.updateBoard(guild));
  }

  refreshBoards() {
    for (const guild of this.discord.guilds.values()) this.later(`${guild.id}:board`, 2500, () => this.updateBoard(guild));
  }

  refreshAll() {
    for (const guild of this.discord.guilds.values()) this.refresh(guild);
    this.syncGame();
  }

  // Menu options for zones: a page of them for the panel, or the untied ones first for a channel's code message.
  zoneOptions(guild, { page = 0, untiedFirst = false } = {}) {
    let states = this.zones.map((zone) => [zone, this.zoneState(guild, zone.name)]);
    if (untiedFirst) states = [...states.filter(([, s]) => !s.channel), ...states.filter(([, s]) => s.channel)];
    return states.slice(page * PAGE, page * PAGE + (untiedFirst ? 25 : PAGE)).map(([zone, state]) => ({
      label: `${this.stateIcon(state)} ${zone.name}`.slice(0, 100),
      value: zoneKey(zone.name),
      description: this.stateText(state, true).slice(0, 100),
    }));
  }

  renderPanel(guild, page = 0) {
    const pages = Math.max(1, Math.ceil(this.zones.length / PAGE));
    page = Math.min(Math.max(0, page), pages - 1);
    const lobby = this.lobbyState(guild);
    const showLobby = this.lobbyShown(lobby);
    const states = this.zones.map((zone) => [zone, this.zoneState(guild, zone.name)]);
    const linked = states.filter(([, state]) => state.channel).length;
    const untied = states.filter(([, state]) => state.how === 'none' || state.how === 'missing').length;
    const lines = states.map(([zone, state]) => `${this.stateIcon(state)} **${zone.name}** → ${this.stateText(state)}`);
    if (showLobby) lines.push(`🏠 **นอกโซน** (ไม่อยู่ในโซนไหนเลย) → ${this.stateText(lobby)}`);
    const zoneList = lines.length
      ? fitLines(lines, 2200, (left) => `…และอีก ${left} รายการ (ดูทั้งหมดในห้องตรวจสอบ)`)
      : `ยังไม่มีโซน — แอดมินพิมพ์ \`/vz:tools\` ในเกม (${this.serverPlace}) แล้วใช้ไม้สร้างโซน โซนใหม่จะขึ้นที่นี่เองพร้อมเมนูเลือกห้องเสียง`;
    const usedBy = new Map();
    for (const [zone, state] of states) if (state.channel) usedBy.set(state.channel.id, [...(usedBy.get(state.channel.id) ?? []), zone.name]);
    const voices = this.voiceChannels(guild).map((c) => (usedBy.has(c.id) ? `${channelMention(c.id)} ← ${usedBy.get(c.id).join(', ')}` : channelMention(c.id)));
    const description = [
      '**ผูกโซนกับห้องเสียงได้ 2 แบบ** (เฉพาะแอดมิน)',
      '🗺️ **ใน Discord:** เลือกโซนจากเมนู 🗺️ แล้วเลือกห้องเสียง',
      '🔑 **ใช้รหัส:** เลือกห้องเสียงจากเมนู 🔊 → ได้รหัส 4 หลัก → ในเกมถือ **ตั้งค่าโซน** → เลือกโซน → ใส่รหัส (หรือยืนในโซนแล้วพิมพ์ `/vz:link รหัส`)',
      '',
      ...(this.server.running ? [] : ['⚠️ ตอนนี้เซิร์ฟ Minecraft ไม่ได้เปิด — รายชื่อโซนด้านล่างเป็นรายชื่อล่าสุดที่บอทจำไว้', '']),
      `**โซนในเกม (${this.zones.length})**`,
      zoneList,
      '',
      `**ห้องเสียงในเซิร์ฟ (${voices.length})**`,
      fitLines(voices, 1100, (left) => `…และอีก ${left} ห้อง`, ' · ') || '(ไม่มีห้องเสียง)',
    ].join('\n').slice(0, 4000);
    const zoneOptions = this.zoneOptions(guild, { page });
    if (showLobby) zoneOptions.unshift({ label: '🏠 นอกโซน (ตอนไม่อยู่ในโซนไหนเลย)', value: 'lobby', description: this.stateText(lobby, true).slice(0, 100) });
    const rows = [];
    if (zoneOptions.length) rows.push({ type: 1, components: [{ type: 3, custom_id: `vz:zone:${page}`, placeholder: '🗺️ เลือกโซน → แล้วเลือกห้องเสียงให้โซนนั้น', options: zoneOptions }] });
    rows.push({ type: 1, components: [{ type: 8, custom_id: 'vz:ch', channel_types: [VOICE], placeholder: '🔊 เลือกห้องเสียง → รับรหัสไปใส่ในเกม', min_values: 1, max_values: 1 }] });
    const buttons = [];
    if (pages > 1) {
      buttons.push(
        { type: 2, style: 2, label: '◀', custom_id: `vz:page:${page - 1}`, disabled: page === 0 },
        { type: 2, style: 2, label: `หน้า ${page + 1}/${pages}`, custom_id: 'vz:noop', disabled: true },
        { type: 2, style: 2, label: '▶', custom_id: `vz:page:${page + 1}`, disabled: page === pages - 1 },
      );
    }
    buttons.push({ type: 2, style: 2, label: '🔄 รีเฟรช', custom_id: `vz:page:${page}` });
    if (untied) buttons.push({ type: 2, style: 1, label: `📨 ส่งเมนูของโซนที่ยังไม่ผูก (${untied})`, custom_id: 'vz:prompts' });
    rows.push({ type: 1, components: buttons });
    return {
      content: '',
      embeds: [
        {
          title: '⚙️ ผูกโซนในเกมกับห้องเสียง Discord',
          description,
          color: this.zones.length && linked === this.zones.length ? 0x2ecc71 : 0xf39c12,
          footer: { text: `ผูกแล้ว ${linked}/${this.zones.length} โซน · ✅ ผูกแล้ว ☑️ ใช้ห้องชื่อเดียวกัน ❌ ยังไม่ผูก ⛔ ไม่ย้าย` },
        },
      ],
      components: rows,
    };
  }

  renderBoard(guild) {
    const states = this.zones.map((zone) => [zone, this.zoneState(guild, zone.name)]);
    const linked = states.filter(([, state]) => state.channel).length;
    const inside = (name) => [...this.players].filter(([, p]) => p.zone === name).map(([player]) => player);
    const lobby = this.lobbyState(guild);
    const used = new Set([lobby.channel?.id, ...states.map(([, state]) => state.channel?.id)].filter(Boolean));
    const blocks = [];
    if (this.lobbyShown(lobby)) blocks.push(`🏠 **นอกโซน** → ${this.stateText(lobby)}${inside(null).length ? `\n└ 👥 ${inside(null).join(', ')}` : ''}`);
    else if (inside(null).length) blocks.push(`🚶 นอกโซน (ไม่ย้ายห้อง): ${inside(null).join(', ')}`);
    for (const [zone, state] of states) {
      const people = inside(zone.name);
      blocks.push(`${this.stateIcon(state)} **${zone.name}** → ${this.stateText(state)}\n└ 📍 ${coords(zone)}${people.length ? `\n└ 👥 ${people.join(', ')}` : ''}`);
    }
    const spare = this.voiceChannels(guild).filter((c) => !used.has(c.id));
    if (spare.length) blocks.push(`🔈 ห้องเสียงที่ยังไม่ได้ผูกกับโซน: ${spare.map((c) => channelMention(c.id)).join(' ')}`);
    if (!this.zones.length) blocks.push(this.server.running ? 'ยังไม่มีโซน — แอดมินใช้ไม้สร้างโซนในเกม (/vz:tools)' : '⚠️ เซิร์ฟ Minecraft ยังไม่เปิด หรือยังไม่ได้ส่งรายชื่อโซน');
    const pages = [];
    for (const block of blocks) {
      if (!pages.length || pages.at(-1).length + block.length + 2 > 3800) pages.push(block);
      else pages[pages.length - 1] += '\n\n' + block;
    }
    const color = !this.zones.length ? 0x95a5a6 : linked === this.zones.length ? 0x2ecc71 : 0xe67e22;
    return pages.map((description, i) => ({
      content: '',
      embeds: [
        {
          title: i === 0 ? `📋 ตรวจสอบโซน — ผูกห้องแล้ว ${linked}/${this.zones.length} โซน` : '📋 ตรวจสอบโซน (ต่อ)',
          description,
          color,
          footer: { text: 'อัปเดตเอง · ผูก/เปลี่ยนห้องได้ที่ห้องคำสั่ง หรือใส่รหัสในไอเท็มตั้งค่าโซนในเกม' },
          timestamp: new Date().toISOString(),
        },
      ],
    }));
  }

  // Keeps one panel message in the command channel up to date (posts it if it isn't there).
  async updatePanel(guild) {
    const channel = this.roleChannel(guild, 'command');
    if (!channel || !this.discord.guilds.has(guild.id)) return;
    const settings = this.guildSettings(guild);
    const body = this.renderPanel(guild, settings.panelPage ?? 0);
    if (settings.panel?.id && settings.panel.channel === channel.id) {
      try {
        await this.discord.editMessage(channel.id, settings.panel.id, body);
        return;
      } catch (e) {
        if (e.code !== UNKNOWN_MESSAGE) return this.explain(e, guild, 'แก้แผงตั้งค่า');
      }
    } else if (settings.panel?.id) {
      // the command channel changed: leave a pointer on the old panel
      await this.discord.editMessage(settings.panel.channel, settings.panel.id, { content: `⚙️ แผงตั้งค่าย้ายไปที่ ${channelMention(channel.id)}`, embeds: [], components: [] }).catch(() => {});
    }
    if (this.isDenied(guild, 'ส่งข้อความ')) return;
    try {
      const message = await this.discord.postMessage(channel.id, body);
      settings.panel = { channel: channel.id, id: message.id };
      this.saveSettings();
    } catch (e) {
      this.explain(e, guild, 'ส่งข้อความ');
    }
  }

  // Keeps the check table (one or more messages) in the check channel up to date.
  async updateBoard(guild) {
    const channel = this.roleChannel(guild, 'check');
    if (!channel || !this.discord.guilds.has(guild.id)) return;
    const settings = this.guildSettings(guild);
    const pages = this.renderBoard(guild);
    const ids = settings.board?.channel === channel.id ? [...settings.board.ids] : [];
    const count = Math.max(pages.length, ids.length);
    for (let i = 0; i < count; i++) {
      const body = pages[i] ?? { content: '(ว่าง)', embeds: [] }; // spare message from a longer table; reused later
      if (ids[i]) {
        try {
          await this.discord.editMessage(channel.id, ids[i], body);
          continue;
        } catch (e) {
          if (e.code !== UNKNOWN_MESSAGE) return this.explain(e, guild, 'แก้ตารางตรวจสอบ');
        }
      }
      if (!pages[i]) {
        ids.length = i;
        break;
      }
      if (this.isDenied(guild, 'ส่งข้อความ')) return;
      try {
        ids[i] = (await this.discord.postMessage(channel.id, body)).id;
      } catch (e) {
        return this.explain(e, guild, 'ส่งข้อความ');
      }
    }
    settings.board = { channel: channel.id, ids };
    this.saveSettings();
  }

  // ---- a channel menu per new zone in the command channel ----

  async promptZone(guild, zone, by) {
    const channel = this.roleChannel(guild, 'command');
    if (!channel || this.isDenied(guild, 'ส่งข้อความ')) return;
    const key = zoneKey(zone.name);
    try {
      const message = await this.discord.postMessage(channel.id, {
        content: `🆕 โซน **${zone.name}**${by ? ` (สร้างโดย ${by})` : ''}\n📍 ${coords(zone)}\nเลือกห้องเสียงให้โซนนี้ได้เลย (เฉพาะแอดมิน):`,
        components: [
          { type: 1, components: [{ type: 8, custom_id: `vz:pick:${key}`, channel_types: [VOICE], placeholder: '🔊 เลือกห้องเสียงที่มีอยู่ให้โซนนี้', min_values: 1, max_values: 1 }] },
          { type: 1, components: [{ type: 2, style: 2, label: 'ไม่ย้าย (ไม่ผูกห้อง)', custom_id: `vz:none:${key}` }] },
        ],
      });
      this.prompts.set(`${guild.id}|${zone.name}`, { channel: channel.id, id: message.id });
    } catch (e) {
      this.explain(e, guild, 'ส่งข้อความ');
    }
  }

  // The zone was settled some other way: its menu message becomes a plain line.
  closePrompt(guild, zoneName, content, fromMessage) {
    const key = `${guild.id}|${zoneName}`;
    const prompt = this.prompts.get(key);
    if (!prompt) return;
    this.prompts.delete(key);
    if (prompt.id === fromMessage) return; // the click on that very message updates it
    this.discord.editMessage(prompt.channel, prompt.id, { content, components: [] }).catch(() => {});
  }

  movePrompt(guild, from, to) {
    const prompt = this.prompts.get(`${guild.id}|${from}`);
    if (!prompt) return;
    this.prompts.delete(`${guild.id}|${from}`);
    this.prompts.set(`${guild.id}|${to}`, prompt);
  }

  // ---- telling the addon about channels ----

  syncGame(delay = 800) {
    this.later('game:links', delay, () => this.sendLinks());
  }

  // Sends link status and channel lists; the addon answers "got" with the same number, else it is sent again.
  sendLinks(attempt = 1) {
    clearTimeout(this.linksTimer);
    this.linksTimer = null;
    if (!this.server.running) return;
    const id = ++this.linksId;
    const guilds = [...this.discord.guilds.values()];
    const label = (guild, channel) => (guilds.length > 1 ? `${channel.name} (${guild.name})` : channel.name);
    const labels = (pick) => guilds.map((guild) => pick(guild) && label(guild, pick(guild))).filter(Boolean).join(', ');
    this.server.sendLinks({
      id,
      zones: this.zones.map((zone) => [zone.name, labels((guild) => this.zoneChannel(guild, zone.name))]),
      lobby: labels((guild) => this.lobbyChannel(guild)),
      guilds: guilds.map((guild) => ({
        id: guild.id,
        name: guild.name,
        channels: this.voiceChannels(guild).map((channel) => [channel.id, channel.name, this.zonesUsing(guild, channel.id).join(', ')]),
      })),
    });
    this.linksTimer = setTimeout(() => {
      this.linksTimer = null;
      if (this.linksAck >= id || !this.server.running) return;
      if (attempt < 3) this.sendLinks(attempt + 1);
      else this.log('เกม', 'เกมไม่ตอบรับรายชื่อห้องเสียงจากบอท (ส่งไป 3 ครั้งแล้ว) — ดูว่ามี error ของ [Scripting] ด้านบนไหม');
    }, this.config.linksAckMs ?? LINKS_ACK_MS);
  }

  linksReceived({ id, channels }) {
    this.linksAck = Math.max(this.linksAck, Number(id) || 0);
    if (this.linksLogged) return;
    this.linksLogged = true;
    this.log('เกม', `ส่งรายชื่อห้องเสียงให้เกมแล้ว (${channels ?? 0} ห้อง)`);
  }

  // ---- tying zones to channels ----

  targetFromKey(key) {
    if (key === 'lobby') return { lobby: true };
    const zone = this.zones.find((z) => zoneKey(z.name) === key);
    return zone ? { zone: zone.name } : null;
  }

  // value: a voice channel id, null for "don't move", undefined for "use the channel with the same name".
  setLink(guild, target, value, by, { fromMessage } = {}) {
    const settings = this.guildSettings(guild);
    if (target.lobby) {
      if (value === undefined) delete settings.lobby;
      else settings.lobby = value;
    } else {
      settings.zones ??= {};
      if (value === undefined) delete settings.zones[target.zone];
      else settings.zones[target.zone] = value;
    }
    this.saveSettings();
    const label = target.lobby ? 'นอกโซน' : target.zone;
    const state = target.lobby ? this.lobbyState(guild) : this.zoneState(guild, target.zone);
    this.log('ดิส', `เซิร์ฟ ${guild.name}: ${label} → ${this.stateText(state, true)} (${by.replace(/<@(\d+)>/, 'Discord $1')})`);
    this.report(guild, `🔗 ${by} ผูก **${label}** → ${this.stateText(state)}`);
    this.alert(guild, `🔗 **${label}** → ${this.stateText(state)} (โดย ${by})`);
    if (!target.lobby) this.closePrompt(guild, target.zone, `✅ **${label}** → ${this.stateText(state)}`, fromMessage);
    this.refreshAll();
    for (const [name, player] of this.players) if (target.lobby ? player.zone === null : player.zone === target.zone) this.schedule(name, 300);
    return { label, state };
  }

  gameMap({ zone, guild: guildId, channel, by }) {
    const guild = this.discord.guilds.get(guildId);
    if (!guild || !this.zones.some((z) => z.name === zone)) return this.server.tell(by, '§cผูกไม่สำเร็จ: ไม่พบเซิร์ฟ Discord หรือโซนนี้แล้ว');
    if (channel && channel !== 'auto' && !this.voice(guild, channel)) return this.server.tell(by, '§cผูกไม่สำเร็จ: ไม่พบห้องเสียงนั้นแล้ว');
    const { label, state } = this.setLink(guild, { zone }, channel === 'auto' ? undefined : channel, `${by} (ในเกม)`);
    this.server.tell(by, `§aผูก §f${label}§a → §f${this.stateText(state, true)}§a แล้ว (เซิร์ฟ ${guild.name})`);
  }

  // A 4-digit code, unused by both kinds of codes (expired ones are dropped first).
  newCode() {
    const now = Date.now();
    for (const codes of [this.pending, this.pairs]) for (const [code, p] of codes) if (p.expires < now) codes.delete(code);
    let code;
    do code = String(1000 + Math.floor(Math.random() * 9000));
    while (this.pending.has(code) || this.pairs.has(code));
    return code;
  }

  // Answers a menu on the panel by drawing the panel again: the menu is empty afterwards, so the same choice can be
  // made again. What the admin asked for then comes as a private follow-up message.
  async redrawPanel(interaction, guild) {
    await this.discord.respond(interaction, 7, this.renderPanel(guild, this.guildSettings(guild).panelPage ?? 0));
  }

  // An admin picked a voice channel in the panel: a code to type in game for the zone, or pick the zone right here.
  async channelPicked(interaction, guild, user) {
    const channelId = interaction.data.values?.[0];
    const channel = this.voice(guild, channelId);
    await this.redrawPanel(interaction, guild);
    if (!channel) return this.discord.followup(interaction.token, { content: 'ต้องเลือกห้องเสียง', flags: 64 });
    const code = this.newCode();
    const pair = { guildId: guild.id, channelId, userId: user.id, display: displayName(user), token: interaction.token, messageId: null, expires: Date.now() + CODE_TTL };
    this.pairs.set(code, pair);
    const using = this.zonesUsing(guild, channelId);
    const lines = [
      `🔑 รหัสผูกโซนกับ ${channelMention(channelId)} คือ **${code}** (ใช้ได้ 10 นาที)`,
      `ในเกม: ถือ **ตั้งค่าโซน** → เลือกโซน → **ผูกห้องเสียง: ใส่รหัสจาก Discord** → พิมพ์ ${code}`,
      `หรือยืนในโซนนั้นแล้วพิมพ์ \`/vz:link ${code}\``,
    ];
    if (using.length) lines.push(`ตอนนี้ห้องนี้ใช้กับโซน: ${using.join(', ')}`);
    if (!this.server.running) lines.push(this.remote ? `⚠️ ${this.serverPlace} ยังไม่เปิด — ให้แอดมินเปิดจากหน้าควบคุม แล้วเข้าเซิร์ฟนั้นก่อนใส่รหัส` :'⚠️ เซิร์ฟ Minecraft ยังไม่เปิด — เปิด start.bat แล้วเข้าเซิร์ฟนั้นก่อนใส่รหัส');
    const components = [];
    const options = this.zoneOptions(guild, { untiedFirst: true });
    if (options.length) components.push({ type: 1, components: [{ type: 3, custom_id: `vz:put:${channelId}:${code}`, placeholder: 'หรือเลือกโซนที่จะใช้ห้องนี้ตรงนี้เลย', options }] });
    components.push({ type: 1, components: [{ type: 2, style: 2, label: '🏠 ใช้ห้องนี้ตอนไม่อยู่ในโซนไหน (นอกโซน)', custom_id: `vz:lobby:${channelId}:${code}` }] });
    const message = await this.discord.followup(interaction.token, { content: lines.join('\n'), flags: 64, components });
    pair.messageId = message?.id ?? null;
  }

  // A zone code typed into the zone tool in game.
  gamePair({ code, zone, by }) {
    code = String(code);
    if (this.pairs.has(code)) return this.finishPair(by, code, zone, true);
    if (this.pending.has(code)) return this.server.tell(by, `§eรหัส ${code} เป็นรหัสเชื่อมบัญชี (จาก /link) ให้พิมพ์ /vz:link ${code} แทน`);
    this.server.tell(by, '§cรหัสไม่ถูกหรือหมดอายุ — ในห้องคำสั่งของ Discord เลือกห้องเสียงจากเมนู 🔊 เพื่อขอรหัสใหม่');
  }

  finishPair(name, code, zoneName, isOp) {
    const pair = this.pairs.get(code);
    if (!pair || pair.expires < Date.now()) {
      this.pairs.delete(code);
      return this.server.tell(name, '§cรหัสหมดอายุแล้ว — ในห้องคำสั่งของ Discord เลือกห้องเสียงจากเมนู 🔊 อีกครั้งเพื่อขอรหัสใหม่');
    }
    if (!isOp) return this.server.tell(name, '§cรหัสนี้ใช้ผูกโซนกับห้องเสียง ต้องเป็นแอดมิน (op) ในเกม');
    if (!zoneName) return this.server.tell(name, '§eรหัสนี้ใช้ผูกโซน: ไปยืนในโซนที่จะผูกแล้วพิมพ์ใหม่ หรือถือ ตั้งค่าโซน → เลือกโซน → ใส่รหัส');
    const guild = this.discord.guilds.get(pair.guildId);
    const channel = guild && this.voice(guild, pair.channelId);
    if (!channel) {
      this.pairs.delete(code);
      return this.server.tell(name, '§cไม่พบห้องเสียงนั้นใน Discord แล้ว ขอรหัสใหม่');
    }
    if (!this.zones.some((z) => z.name === zoneName)) return this.server.tell(name, `§cไม่พบโซน ${zoneName}`);
    this.pairs.delete(code);
    const { label } = this.setLink(guild, { zone: zoneName }, channel.id, `${name} (ในเกม ด้วยรหัสของ ${pair.display})`);
    this.server.tell(name, `§aผูกโซน §f${label}§a กับห้องเสียง §f${channel.name}§a แล้ว (เซิร์ฟ ${guild.name})`);
    if (pair.messageId) {
      this.discord.editFollowup(pair.token, pair.messageId, { content: `✅ ผูกแล้ว: **${label}** → ${channelMention(channel.id)} (${name} ใส่รหัสในเกม)`, components: [] }).catch(() => {});
    }
  }

  // ---- events from Discord ----

  onGuild(guild) {
    this.discord.setGuildCommands(guild.id, COMMANDS).catch((e) => this.log('ผิดพลาด', `ลงคำสั่งในเซิร์ฟ ${guild.name} ไม่ได้: ${e.message}`));
    this.refresh(guild);
    this.syncGame();
    if (this.greeted.has(guild.id)) return;
    this.greeted.add(guild.id);
    const found = Object.keys(ROLES).map((role) => {
      const channel = this.roleChannel(guild, role);
      return `${ROLES[role].name} ${channel ? '#' + channel.name : '(ไม่พบ — ใช้ /setup)'}`;
    });
    this.log('ดิส', `เซิร์ฟ ${guild.name}: ${found.join(', ')} · ห้องเสียง ${this.voiceChannels(guild).length} ห้อง`);
    this.report(guild, `🤖 บอทออนไลน์ · ห้องเสียง ${this.voiceChannels(guild).length} ห้อง · ผูกโซนได้ที่ห้องคำสั่ง`);
  }

  onGuildRemoved(guild) {
    this.syncGame();
    this.log('ดิส', `บอทออกจากเซิร์ฟ: ${guild.name}`);
  }

  onChannel({ guild, channel }) {
    if (channel.type === VOICE || channel.type === TEXT || channel.type === ANNOUNCEMENT) this.refresh(guild);
    if (channel.type === VOICE) this.syncGame();
  }

  // Someone joined or switched voice channel: if they are playing, take them to their zone's channel.
  onVoice({ userId, channelId }) {
    const name = this.links.get(userId);
    if (channelId && name && this.players.has(name)) this.schedule(name, 300);
  }

  isAdminMember(interaction) {
    const perms = BigInt(interaction.member?.permissions ?? 0);
    return (perms & (MANAGE_GUILD | ADMINISTRATOR)) !== 0n;
  }

  async onInteraction(interaction) {
    const user = interaction.member?.user ?? interaction.user;
    try {
      if (interaction.type === 3) return await this.onComponent(interaction, user);
      if (interaction.type !== 2) return;
      if (interaction.data.name === 'join') await this.join(interaction, user);
      else if (interaction.data.name === 'link') await this.startLink(interaction, user);
      else if (interaction.data.name === 'unlink') await this.unlink(interaction, user);
      else if (interaction.data.name === 'status') await this.status(interaction, user);
      else if (interaction.data.name === 'setup') await this.setup(interaction);
    } catch (e) {
      this.log('ผิดพลาด', `${interaction.data?.name ?? interaction.data?.custom_id}: ${e.message}`);
    }
  }

  async setup(interaction) {
    const guild = this.discord.guilds.get(interaction.guild_id);
    if (!guild) return this.discord.reply(interaction, 'ใช้คำสั่งนี้ในเซิร์ฟ Discord');
    if (!this.isAdminMember(interaction)) return this.discord.reply(interaction, 'คำสั่งนี้ใช้ได้เฉพาะคนที่จัดการเซิร์ฟได้ (Manage Server)');
    const role = interaction.data.options?.find((option) => option.name === 'role')?.value;
    if (!ROLES[role]) return this.discord.reply(interaction, 'เลือกว่าห้องนี้ใช้ทำอะไร');
    this.guildSettings(guild)[role] = interaction.channel_id;
    this.saveSettings();
    this.log('ดิส', `เซิร์ฟ ${guild.name}: ตั้ง${ROLES[role].name}ใหม่`);
    await this.discord.reply(interaction, `📌 ใช้ห้องนี้เป็น${ROLES[role].name}แล้ว`);
    if (role === 'log') this.report(guild, '📋 ห้องนี้เป็นห้อง log ของ Voice Zones');
    this.refresh(guild);
  }

  async onComponent(interaction) {
    const guild = this.discord.guilds.get(interaction.guild_id);
    const [prefix, action, arg, extra] = String(interaction.data?.custom_id ?? '').split(':');
    if (!guild || prefix !== 'vz') return;
    if (!this.isAdminMember(interaction)) return this.discord.reply(interaction, 'การตั้งค่านี้ใช้ได้เฉพาะคนที่จัดการเซิร์ฟได้ (Manage Server)');
    const user = interaction.member?.user ?? interaction.user;
    if (action === 'page') {
      const settings = this.guildSettings(guild);
      settings.panelPage = Number(arg) || 0;
      this.saveSettings();
      return this.discord.respond(interaction, 7, this.renderPanel(guild, settings.panelPage));
    }
    if (action === 'ch') return this.channelPicked(interaction, guild, user);
    if (action === 'zone') {
      const key = interaction.data.values?.[0];
      const target = this.targetFromKey(key);
      await this.redrawPanel(interaction, guild);
      if (!target) return this.discord.followup(interaction.token, { content: 'ไม่พบโซนนี้แล้ว (อาจถูกลบหรือเปลี่ยนชื่อ)', flags: 64 });
      const label = target.lobby ? 'นอกโซน (ตอนไม่อยู่ในโซนไหน)' : target.zone;
      const state = target.lobby ? this.lobbyState(guild) : this.zoneState(guild, target.zone);
      const zone = target.zone && this.zones.find((z) => z.name === target.zone);
      const select = { type: 8, custom_id: `vz:pick:${key}`, channel_types: [VOICE], placeholder: 'เลือกห้องเสียงที่มีอยู่แล้ว', min_values: 1, max_values: 1 };
      if (state.channel) select.default_values = [{ id: state.channel.id, type: 'channel' }];
      return this.discord.followup(interaction.token, {
        content: `เลือกห้องเสียงสำหรับ **${label}**\nตอนนี้: ${this.stateText(state)}${zone ? `\n📍 ${coords(zone)}` : ''}`,
        flags: 64,
        components: [
          { type: 1, components: [select] },
          {
            type: 1,
            components: [
              { type: 2, style: 4, label: 'ไม่ย้าย (ไม่ผูกห้อง)', custom_id: `vz:none:${key}` },
              { type: 2, style: 2, label: 'ใช้ห้องที่ชื่อเดียวกัน', custom_id: `vz:auto:${key}` },
            ],
          },
        ],
      });
    }
    if (action === 'put' || action === 'lobby') {
      if (this.pairs.get(extra)?.channelId === arg) this.pairs.delete(extra); // the code on that message isn't needed now
      const channel = this.voice(guild, arg);
      if (!channel) return this.discord.respond(interaction, 7, { content: 'ไม่พบห้องเสียงนี้แล้ว', components: [] });
      const target = action === 'lobby' ? { lobby: true } : this.targetFromKey(interaction.data.values?.[0]);
      if (!target) return this.discord.respond(interaction, 7, { content: 'ไม่พบโซนนี้แล้ว (อาจถูกลบหรือเปลี่ยนชื่อ)', components: [] });
      const { label, state } = this.setLink(guild, target, channel.id, mention(user.id));
      return this.discord.respond(interaction, 7, { content: `✅ **${label}** → ${this.stateText(state)}`, components: [] });
    }
    if (action === 'prompts') {
      const todo = this.zones.filter((zone) => ['none', 'missing'].includes(this.zoneState(guild, zone.name).how) && !this.prompts.has(`${guild.id}|${zone.name}`));
      if (!todo.length) return this.discord.reply(interaction, 'ไม่มีโซนที่ต้องส่ง: ทุกโซนผูกห้องแล้ว หรือมีเมนูของโซนนั้นในห้องนี้อยู่แล้ว');
      const now = todo.slice(0, PROMPTS_AT_ONCE);
      await this.discord.reply(interaction, `📨 ส่งเมนูเลือกห้องเสียงของ ${now.length} โซน${todo.length > now.length ? ` (เหลืออีก ${todo.length - now.length} กดปุ่มอีกครั้ง)` : ''}`);
      for (const zone of now) await this.promptZone(guild, zone, zone.by);
      return;
    }
    if (action === 'pick' || action === 'none' || action === 'auto') {
      const target = this.targetFromKey(arg);
      if (!target) return this.discord.respond(interaction, 7, { content: 'ไม่พบโซนนี้แล้ว (อาจถูกลบหรือเปลี่ยนชื่อ)', components: [] });
      const channelId = action === 'pick' ? interaction.data.values?.[0] : null;
      if (action === 'pick' && !this.voice(guild, channelId)) return this.discord.respond(interaction, 7, { content: 'ต้องเลือกห้องเสียง', components: [] });
      const value = action === 'pick' ? channelId : action === 'none' ? null : undefined;
      const { label, state } = this.setLink(guild, target, value, mention(user.id), { fromMessage: interaction.message?.id });
      return this.discord.respond(interaction, 7, { content: `✅ **${label}** → ${this.stateText(state)}`, components: [] });
    }
  }

  // ---- joining the server and linking accounts ----

  // /join: puts the gamertag on the server's allowlist, says how to connect, and gives the account link code.
  async join(interaction, user) {
    const who = this.config.joinFromDiscord ?? 'everyone';
    if (who === 'off' || !this.access?.allow) return this.discord.reply(interaction, 'การขอเข้าเซิร์ฟผ่าน Discord ปิดอยู่ — ติดต่อแอดมินของเซิร์ฟ');
    if (who === 'admins' && !this.isAdminMember(interaction)) return this.discord.reply(interaction, 'เฉพาะแอดมินเพิ่มคนเข้าเซิร์ฟได้ — ขอให้แอดมินพิมพ์ /join ชื่อของคุณ');
    let result;
    try {
      result = await this.access.allow(interaction.data.options?.find((option) => option.name === 'gamertag')?.value);
    } catch (e) {
      return this.discord.reply(interaction, `❌ ${e.message}`);
    }
    for (const [code, p] of this.pending) if (p.userId === user.id) this.pending.delete(code);
    const code = this.newCode();
    this.pending.set(code, { userId: user.id, guildId: interaction.guild_id, token: interaction.token, display: displayName(user), expires: Date.now() + CODE_TTL });
    const { port = '19132', addresses = [], remote = false } = this.access.addresses?.() ?? {};
    const lan = addresses.filter((a) => !a.tailscale);
    const tailscale = addresses.filter((a) => a.tailscale);
    const where = remote
      ? addresses.map((a) => `• IP \`${a.address}\` (เข้าได้จากทุกที่ ไม่ต้องใช้ Wi-Fi เดียวกัน)`)
      : [
          ...tailscale.map((a) => `• อยู่ต่างบ้าน (เปิดแอป Tailscale ก่อน): IP \`${a.address}\``),
          ...(tailscale.length ? [] : ['• อยู่ต่างบ้าน: แอดมินต้องตั้ง Tailscale ก่อน (บอกแอดมินได้เลย)']),
          ...lan.map((a) => `• ใช้ Wi-Fi เดียวกับเครื่องเซิร์ฟ: IP \`${a.address}\``),
        ];
    const lines = [
      result.changed ? `✅ เพิ่ม **${result.name}** ให้เข้าเซิร์ฟได้แล้ว` : `✅ **${result.name}** เข้าเซิร์ฟได้อยู่แล้ว`,
      'วิธีเข้า: Minecraft → Play → Servers → Add Server แล้วใส่',
      ...(where.length ? where : ['• IP: ถามแอดมิน (บอทยังไม่รู้ที่อยู่ของเซิร์ฟ)']),
      `พอร์ต \`${port || '(ถามแอดมิน)'}\``,
      `🔑 เข้าเกมแล้วพิมพ์ \`/vz:link ${code}\` (ภายใน 10 นาที) บอทจะย้ายห้องเสียงตามโซนให้`,
    ];
    if (!this.server.running) lines.push('⚠️ ตอนนี้เซิร์ฟยังไม่เปิด รอแอดมินเปิดก่อน');
    await this.discord.reply(interaction, lines.join('\n'));
    const guild = this.discord.guilds.get(interaction.guild_id);
    if (guild) this.report(guild, `📝 ${mention(user.id)} ขอเข้าเซิร์ฟในชื่อ **${result.name}**${result.changed ? '' : ' (มีชื่ออยู่แล้ว)'}`);
  }

  async startLink(interaction, user) {
    for (const [code, p] of this.pending) if (p.userId === user.id) this.pending.delete(code);
    const code = this.newCode();
    this.pending.set(code, { userId: user.id, guildId: interaction.guild_id, token: interaction.token, display: displayName(user), expires: Date.now() + CODE_TTL });
    await this.discord.reply(interaction, `รหัสของคุณคือ **${code}**\nเข้าเกม (${this.serverPlace}) แล้วพิมพ์ \`/vz:link ${code}\` ภายใน 10 นาที`);
  }

  finishLink(name, code) {
    const pending = this.pending.get(code);
    if (!pending || pending.expires < Date.now()) {
      this.pending.delete(code);
      this.server.tell(name, '§cรหัสไม่ถูกหรือหมดอายุแล้ว — เชื่อมบัญชี: พิมพ์ /link ใน Discord · ผูกโซน: เลือกห้องเสียงที่แผงในห้องคำสั่ง');
      this.report(null, `⛔ ${name} ใส่รหัสจาก Discord ไม่ถูก`);
      return;
    }
    this.pending.delete(code);
    for (const [id, linked] of this.links) if (linked === name && id !== pending.userId) this.links.delete(id);
    this.links.set(pending.userId, name);
    this.writeJson(this.linksFile, Object.fromEntries(this.links));
    this.log('ลิงก์', `${pending.display} ↔ ${name}`);
    const guild = this.discord.guilds.get(pending.guildId);
    if (guild) this.report(guild, `🔗 ${mention(pending.userId)} เชื่อมบัญชีกับ ${name}`);
    this.server.tell(name, `§aเชื่อมกับ Discord ของ §f${pending.display}§a แล้ว เข้าห้องเสียงที่ผูกกับโซนได้เลย`);
    this.discord
      .editReply(pending.token, `✅ เชื่อมกับ **${name}** แล้ว\nเข้าห้องเสียงที่ผูกกับโซนแล้วเดินในเกมได้เลย บอทจะย้ายห้องให้เอง`)
      .catch(() => {});
    this.schedule(name, 300);
  }

  async unlink(interaction, user) {
    const name = this.links.get(user.id);
    if (name) {
      this.links.delete(user.id);
      this.writeJson(this.linksFile, Object.fromEntries(this.links));
      this.log('ลิงก์', `${displayName(user)} ยกเลิกการเชื่อมกับ ${name}`);
      const guild = this.discord.guilds.get(interaction.guild_id);
      if (guild) this.report(guild, `✂️ ${mention(user.id)} ยกเลิกการเชื่อมกับ ${name}`);
    }
    await this.discord.reply(interaction, name ? `ยกเลิกการเชื่อมกับ **${name}** แล้ว` : 'คุณยังไม่ได้เชื่อมกับชื่อในเกม ใช้ /link');
  }

  async status(interaction, user) {
    const guild = this.discord.guilds.get(interaction.guild_id);
    const lines = [];
    const name = this.links.get(user.id);
    if (name) {
      const player = this.players.get(name);
      if (!player) lines.push(`ชื่อในเกม: **${name}** — ไม่ได้อยู่ในเกม`);
      else {
        const zone = player.zone ?? null;
        const state = guild && (zone ? this.zoneState(guild, zone) : this.lobbyState(guild));
        lines.push(`ชื่อในเกม: **${name}** — อยู่โซน **${zone ?? 'นอกโซน'}**${state ? ` → ${this.stateText(state)}` : ''}`);
      }
    } else {
      lines.push('ยังไม่ได้เชื่อมกับชื่อในเกม ใช้ /link');
    }
    const here = this.discord.findVoice(user.id);
    if (!here) lines.push('ยังไม่ได้เข้าห้องเสียง');
    else {
      const note = this.isManaged(here.guild, here.channelId) ? '' : ' — ห้องนี้ไม่ได้ผูกกับโซน บอทจะไม่ย้ายคนในห้องนี้';
      lines.push(`ห้องเสียงตอนนี้: ${channelMention(here.channelId)} (${here.guild.name})${note}`);
    }
    const online = [...this.players].map(([player, p]) => `${player} (${p.zone ?? 'นอกโซน'})`);
    lines.push(`ในเกมตอนนี้ ${online.length} คน${online.length ? ': ' + online.join(', ') : ''}`);
    if (!this.server.running) lines.push('⚠️ ตอนนี้เซิร์ฟ Minecraft ไม่ได้เปิดอยู่');
    await this.discord.reply(interaction, lines.join('\n').slice(0, 1900));
  }

  userOf(name) {
    for (const [id, linked] of this.links) if (linked === name) return id;
    return null;
  }

  readJson(file) {
    let text;
    try {
      text = fs.readFileSync(file, 'utf8');
    } catch {
      return {}; // first run
    }
    try {
      const data = JSON.parse(text);
      return data && typeof data === 'object' ? data : {};
    } catch (e) {
      // Keep the broken file instead of overwriting it on the next save.
      const keep = file.replace(/\.json$/, `.broken-${Date.now()}.json`);
      fs.renameSync(file, keep);
      this.log('ผิดพลาด', `อ่าน ${path.basename(file)} ไม่ได้ (${e.message}) เก็บไฟล์เดิมไว้ที่ ${keep}`);
      return {};
    }
  }

  writeJson(file, data) {
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file + '.tmp', JSON.stringify(data, null, 2) + '\n');
    fs.renameSync(file + '.tmp', file);
  }
}
