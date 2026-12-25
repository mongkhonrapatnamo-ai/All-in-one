// Voice Zones logic: links Discord users to gamertags and moves each linked player into the voice channel tied to
// their zone, in whichever Discord server they are in voice. The bot never creates channels. In each server:
//   command channel  settings panel: pick a zone, then pick one of the existing voice channels for it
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
const MANAGE_GUILD = 1n << 5n;
const ADMINISTRATOR = 1n << 3n;
const PAGE = 24; // zones per page in the panel menu (Discord allows 25 options; one is "outside every zone")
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

export function coords(zone) {
  const cx = Math.floor((zone.x1 + zone.x2) / 2);
  const cz = Math.floor((zone.z1 + zone.z2) / 2);
  const height = zone.y1 !== undefined ? `Y ${zone.y1} ถึง ${zone.y2}` : 'สูงตลอด';
  const dim = zone.dim && zone.dim !== OVERWORLD ? ` · ${dimName(zone.dim)}` : '';
  return `X ${zone.x1} ถึง ${zone.x2} · Z ${zone.z1} ถึง ${zone.z2} · ${height} · กลาง ${cx}, ${cz}${dim}`;
}

const COMMANDS = [
  { name: 'link', type: 1, description: 'เชื่อมบัญชี Discord กับชื่อในเกม Minecraft (ได้รหัสไปพิมพ์ในเกม)' },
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

export class VoiceZones {
  constructor({ discord, server, config, log }) {
    this.discord = discord;
    this.server = server;
    this.config = config;
    this.log = log;
    this.zones = []; // zone objects from the addon: { name, dim, x1, z1, x2, z2, y1?, y2?, tp?, by? }
    this.zoneParts = [];
    this.announceZones = false; // the zone list that follows "hello" is always reported
    this.players = new Map(); // gamertag -> { zone } for players in the game; zone undefined until first reported
    this.pending = new Map(); // link code -> { userId, guildId, token, display, expires }
    this.timers = new Map(); // gamertag -> pending move
    this.tasks = new Map(); // key -> scheduled panel/board/game update
    this.chains = new Map(); // key -> running update, so two updates of one message never overlap
    this.denied = new Map(); // "guild id:action" -> time until which we don't try that action again
    this.warned = new Set();
    this.greeted = new Set();
    this.postQueue = new Map(); // "guild id|role" -> lines waiting to be posted
    this.postTimer = null;
    this.linksFile = path.join(config.dataDir, 'links.json');
    this.settingsFile = path.join(config.dataDir, 'guilds.json');
    this.links = new Map(Object.entries(this.readJson(this.linksFile)).map(([id, name]) => [id, String(name)])); // Discord user id -> gamertag
    // guild id -> { command, check, log: text channel ids, panel, board, panelPage, lobby, zones: { zone name: voice channel id | null } }
    this.settings = this.readJson(this.settingsFile);
  }

  async stop() {
    for (const timer of [...this.timers.values(), ...this.tasks.values()]) clearTimeout(timer);
    this.timers.clear();
    this.tasks.clear();
    await this.flushPosts();
  }

  zoneNames() {
    return this.zones.map((zone) => zone.name);
  }

  // ---- messages from the addon ----

  onAddon(msg) {
    switch (msg.t) {
      case 'hello':
        this.announceZones = true;
        this.log('เกม', 'addon Voice Zones ทำงานแล้ว');
        this.report(null, '🟢 เซิร์ฟ Minecraft เปิดแล้ว');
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
      case 'link':
        this.finishLink(msg.name, String(msg.code));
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
      const hint = state.channel ? '' : ` → ผูกห้องได้ที่ ${command ? channelMention(command.id) : 'ห้องคำสั่ง'} หรือไอเท็มตั้งค่าโซนในเกม`;
      this.alert(guild, `${what} — ${this.stateText(state)}${hint}${where ? `\n└ 📍 ${where}` : ''}`);
    }
  }

  serverStopped() {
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

  zoneChannel(guild, zoneName) {
    return this.zoneState(guild, zoneName).channel;
  }

  lobbyChannel(guild) {
    return this.lobbyState(guild).channel;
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
    if (!here || !this.isManaged(here.guild, here.channelId)) return; // not in voice, or in a channel we leave alone
    const player = this.players.get(name);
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
      this.log('ย้าย', `${name} → ${target.name} (${here.guild.name})`);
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

  renderPanel(guild, page = 0) {
    const pages = Math.max(1, Math.ceil(this.zones.length / PAGE));
    page = Math.min(Math.max(0, page), pages - 1);
    const lobby = this.lobbyState(guild);
    const states = this.zones.map((zone) => [zone, this.zoneState(guild, zone.name)]);
    const linked = states.filter(([, state]) => state.channel).length;
    const lines = [`🏠 **นอกโซน** → ${this.stateText(lobby)}`, ...states.map(([zone, state]) => `${this.stateIcon(state)} **${zone.name}** → ${this.stateText(state)}`)];
    let list = '';
    for (const [i, line] of lines.entries()) {
      if (list.length + line.length > 3300) {
        list += `\n…และอีก ${lines.length - i} รายการ (ดูทั้งหมดในห้องตรวจสอบ)`;
        break;
      }
      list += (list ? '\n' : '') + line;
    }
    const voices = this.voiceChannels(guild).map((c) => channelMention(c.id)).join(' ');
    const description = ['เลือกโซนจากเมนูด้านล่าง แล้วเลือกห้องเสียงที่มีอยู่แล้วให้โซนนั้น (เฉพาะแอดมิน)', '', list, '', `ห้องเสียงในเซิร์ฟนี้: ${voices || '(ไม่มี)'}`].join('\n').slice(0, 4000);
    const short = (state) => this.stateText(state, true).slice(0, 100);
    const options = [
      { label: '🏠 นอกโซน (ตอนไม่อยู่ในโซนไหนเลย)', value: 'lobby', description: short(lobby) },
      ...states.slice(page * PAGE, page * PAGE + PAGE).map(([zone, state]) => ({ label: `${this.stateIcon(state)} ${zone.name}`.slice(0, 100), value: 'z' + hash(zone.name), description: short(state) })),
    ];
    const buttons = [];
    if (pages > 1) {
      buttons.push(
        { type: 2, style: 2, label: '◀', custom_id: `vz:page:${page - 1}`, disabled: page === 0 },
        { type: 2, style: 2, label: `หน้า ${page + 1}/${pages}`, custom_id: 'vz:noop', disabled: true },
        { type: 2, style: 2, label: '▶', custom_id: `vz:page:${page + 1}`, disabled: page === pages - 1 },
      );
    }
    buttons.push({ type: 2, style: 2, label: '🔄 รีเฟรช', custom_id: `vz:page:${page}` });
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
      components: [
        { type: 1, components: [{ type: 3, custom_id: `vz:zone:${page}`, placeholder: 'เลือกโซนที่จะผูก/เปลี่ยนห้องเสียง', options }] },
        { type: 1, components: buttons },
      ],
    };
  }

  renderBoard(guild) {
    const states = this.zones.map((zone) => [zone, this.zoneState(guild, zone.name)]);
    const linked = states.filter(([, state]) => state.channel).length;
    const inside = (name) => [...this.players].filter(([, p]) => p.zone === name).map(([player]) => player);
    const used = new Set([this.lobbyChannel(guild)?.id, ...states.map(([, state]) => state.channel?.id)].filter(Boolean));
    const blocks = [`🏠 **นอกโซน** → ${this.stateText(this.lobbyState(guild))}${inside(null).length ? `\n└ 👥 ${inside(null).join(', ')}` : ''}`];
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
          footer: { text: 'อัปเดตเอง · ผูก/เปลี่ยนห้องได้ที่ห้องคำสั่ง หรือไอเท็มตั้งค่าโซนในเกม' },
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

  // ---- telling the addon about channels ----

  syncGame() {
    this.later('game:links', 800, () => this.sendLinks());
  }

  sendLinks() {
    if (!this.server.running) return;
    const guilds = [...this.discord.guilds.values()];
    const label = (guild, channel) => (guilds.length > 1 ? `${channel.name} (${guild.name})` : channel.name);
    const labels = (pick) => guilds.map((guild) => pick(guild) && label(guild, pick(guild))).filter(Boolean).join(', ');
    this.server.sendLinks({
      zones: this.zones.map((zone) => [zone.name, labels((guild) => this.zoneChannel(guild, zone.name))]),
      lobby: labels((guild) => this.lobbyChannel(guild)),
      guilds: guilds.map((guild) => ({
        id: guild.id,
        name: guild.name,
        channels: this.voiceChannels(guild).map((channel) => [
          channel.id,
          channel.name,
          this.zones.filter((zone) => this.zoneChannel(guild, zone.name)?.id === channel.id).map((zone) => zone.name).join(', '),
        ]),
      })),
    });
  }

  // ---- tying zones to channels ----

  targetFromKey(key) {
    if (key === 'lobby') return { lobby: true };
    const zone = this.zones.find((z) => 'z' + hash(z.name) === key);
    return zone ? { zone: zone.name } : null;
  }

  // value: a voice channel id, null for "don't move", undefined for "use the channel with the same name".
  setLink(guild, target, value, by) {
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
      if (interaction.data.name === 'link') await this.startLink(interaction, user);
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
    const [prefix, action, arg] = String(interaction.data?.custom_id ?? '').split(':');
    if (!guild || prefix !== 'vz') return;
    if (!this.isAdminMember(interaction)) return this.discord.reply(interaction, 'การตั้งค่านี้ใช้ได้เฉพาะคนที่จัดการเซิร์ฟได้ (Manage Server)');
    const user = interaction.member?.user ?? interaction.user;
    if (action === 'page') {
      const settings = this.guildSettings(guild);
      settings.panelPage = Number(arg) || 0;
      this.saveSettings();
      return this.discord.respond(interaction, 7, this.renderPanel(guild, settings.panelPage));
    }
    if (action === 'zone') {
      const key = interaction.data.values?.[0];
      const target = this.targetFromKey(key);
      if (!target) return this.discord.reply(interaction, 'ไม่พบโซนนี้แล้ว (อาจถูกลบหรือเปลี่ยนชื่อ) กด 🔄 รีเฟรชที่แผง');
      const label = target.lobby ? 'นอกโซน (ตอนไม่อยู่ในโซนไหน)' : target.zone;
      const state = target.lobby ? this.lobbyState(guild) : this.zoneState(guild, target.zone);
      const zone = target.zone && this.zones.find((z) => z.name === target.zone);
      const select = { type: 8, custom_id: `vz:pick:${key}`, channel_types: [VOICE], placeholder: 'เลือกห้องเสียงที่มีอยู่แล้ว', min_values: 1, max_values: 1 };
      if (state.channel) select.default_values = [{ id: state.channel.id, type: 'channel' }];
      return this.discord.reply(interaction, `เลือกห้องเสียงสำหรับ **${label}**\nตอนนี้: ${this.stateText(state)}${zone ? `\n📍 ${coords(zone)}` : ''}`, {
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
    if (action === 'pick' || action === 'none' || action === 'auto') {
      const target = this.targetFromKey(arg);
      if (!target) return this.discord.respond(interaction, 7, { content: 'ไม่พบโซนนี้แล้ว (อาจถูกลบหรือเปลี่ยนชื่อ)', components: [] });
      const channelId = action === 'pick' ? interaction.data.values?.[0] : null;
      if (action === 'pick' && !this.voice(guild, channelId)) return this.discord.respond(interaction, 7, { content: 'ต้องเลือกห้องเสียง', components: [] });
      const { label, state } = this.setLink(guild, target, action === 'pick' ? channelId : action === 'none' ? null : undefined, mention(user.id));
      return this.discord.respond(interaction, 7, { content: `✅ **${label}** → ${this.stateText(state)}`, components: [] });
    }
  }

  // ---- linking accounts ----

  async startLink(interaction, user) {
    const now = Date.now();
    for (const [code, p] of this.pending) if (p.userId === user.id || p.expires < now) this.pending.delete(code);
    let code;
    do code = String(1000 + Math.floor(Math.random() * 9000));
    while (this.pending.has(code));
    this.pending.set(code, { userId: user.id, guildId: interaction.guild_id, token: interaction.token, display: displayName(user), expires: now + CODE_TTL });
    await this.discord.reply(interaction, `รหัสของคุณคือ **${code}**\nเข้าเกมแล้วพิมพ์ \`/vz:link ${code}\` ภายใน 10 นาที`);
  }

  finishLink(name, code) {
    const pending = this.pending.get(code);
    if (!pending || pending.expires < Date.now()) {
      this.server.tell(name, '§cรหัสไม่ถูกหรือหมดอายุแล้ว พิมพ์ /link ใน Discord เพื่อขอรหัสใหม่');
      this.report(null, `⛔ ${name} ใส่รหัสเชื่อม Discord ไม่ถูก`);
      return;
    }
    this.pending.delete(code);
    for (const [id, linked] of this.links) if (linked === name && id !== pending.userId) this.links.delete(id);
    this.links.set(pending.userId, name);
    this.writeJson(this.linksFile, Object.fromEntries(this.links));
    this.log('ลิงก์', `${pending.display} ↔ ${name}`);
    const guild = this.discord.guilds.get(pending.guildId);
    if (guild) this.report(guild, `🔗 ${mention(pending.userId)} เชื่อมบัญชีกับ ${name}`);
    this.server.tell(name, `§aเชื่อมกับ Discord ของ §f${pending.display}§a แล้ว เข้าห้องเสียงของโซน (หรือห้องนอกโซน) ได้เลย`);
    this.discord
      .editReply(pending.token, `✅ เชื่อมกับ **${name}** แล้ว\nเข้าห้องเสียงที่ผูกกับโซน (เช่นห้องนอกโซน) แล้วเดินในเกมได้เลย บอทจะย้ายห้องให้เอง`)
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
