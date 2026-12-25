// A small Discord bot client built on Node's own WebSocket and fetch (Node 22+), so nothing has to be installed.
// It covers what Voice Zones needs: the gateway (servers, channels, voice states, slash commands) and a few REST calls.
import { EventEmitter } from 'node:events';

const API = 'https://discord.com/api/v10';
const GATEWAY = 'wss://gateway.discord.gg';
const INTENTS = (1 << 0) | (1 << 7); // GUILDS + GUILD_VOICE_STATES; neither needs a switch in the Developer Portal
// View Channels + Send Messages + Embed Links (panel, log, check table) + Connect + Move Members
export const PERMISSIONS = (1 << 10) + (1 << 11) + (1 << 14) + (1 << 20) + (1 << 24);

const FATAL_CLOSE = {
  4004: 'Bot Token ไม่ถูกต้อง — ไปหน้า Bot กด Reset Token แล้วใส่ token ใหม่ใน config.env',
  4010: 'shard ไม่ถูกต้อง',
  4011: 'บอทอยู่ในเซิร์ฟเยอะเกินจนต้องใช้ sharding',
  4012: 'เวอร์ชัน API ไม่ถูกต้อง',
  4013: 'intents ไม่ถูกต้อง',
  4014: 'intents ที่ขอไม่ได้รับอนุญาต',
};

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export class DiscordClient extends EventEmitter {
  constructor(token, { api = API, gateway = GATEWAY } = {}) {
    super();
    this.token = token;
    this.api = api;
    this.gatewayUrl = gateway;
    this.guilds = new Map(); // id -> { id, name, afk, channels: Map<id, channel>, voice: Map<userId, channelId> }
    this.user = null;
    this.appId = null;
    this.session = null;
    this.resumeUrl = null;
    this.seq = null;
    this.ws = null;
    this.beat = null;
    this.acked = true;
    this.closed = false;
    this.retries = 0;
  }

  connect() {
    this.closed = false;
    this.open(false);
  }

  close() {
    this.closed = true;
    this.stopHeartbeat();
    try {
      this.ws?.close(1000);
    } catch {
      // already closed
    }
  }

  open(resume) {
    const base = resume && this.resumeUrl ? this.resumeUrl : this.gatewayUrl;
    const ws = new WebSocket(base + '/?v=10&encoding=json');
    this.ws = ws;
    ws.onmessage = (event) => this.onPayload(JSON.parse(event.data), resume);
    ws.onclose = (event) => this.onClose(event.code);
    ws.onerror = () => {}; // onclose always follows and handles it
  }

  send(op, d) {
    if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify({ op, d }));
  }

  // Drop the current connection and open a new one after `delay` (resuming the session when possible).
  reconnect(resume, delay = 500) {
    this.stopHeartbeat();
    const ws = this.ws;
    this.ws = null;
    if (ws) {
      ws.onclose = null;
      ws.onmessage = null;
      try {
        ws.close(4000); // any 4xxx code keeps the session resumable
      } catch {
        // already closed
      }
    }
    this.openLater(resume, delay);
  }

  openLater(resume, delay) {
    setTimeout(() => {
      if (!this.closed && !this.ws) this.open(resume && Boolean(this.session));
    }, delay);
  }

  onClose(code) {
    this.stopHeartbeat();
    this.ws = null;
    if (this.closed) return;
    if (FATAL_CLOSE[code]) {
      this.closed = true;
      this.emit('fatal', code, FATAL_CLOSE[code]);
      return;
    }
    if (code === 4007 || code === 4009) this.session = null; // session can't be resumed
    const delay = Math.min(30000, 1000 * 2 ** this.retries++);
    this.emit('disconnect', code, delay);
    this.openLater(true, delay);
  }

  startHeartbeat(interval) {
    this.stopHeartbeat();
    this.acked = true;
    const beat = () => {
      if (!this.acked) return this.reconnect(true); // no reply to the last heartbeat: the connection is dead
      this.acked = false;
      this.send(1, this.seq);
    };
    this.beat = setTimeout(() => {
      beat();
      this.beat = setInterval(beat, interval);
    }, interval * Math.random());
  }

  stopHeartbeat() {
    clearTimeout(this.beat);
    clearInterval(this.beat);
    this.beat = null;
  }

  onPayload(payload, resuming) {
    if (payload.s != null) this.seq = payload.s;
    switch (payload.op) {
      case 10: // hello
        this.startHeartbeat(payload.d.heartbeat_interval);
        if (resuming && this.session) this.send(6, { token: this.token, session_id: this.session, seq: this.seq });
        else this.send(2, { token: this.token, intents: INTENTS, properties: { os: process.platform, browser: 'bedrock-discord', device: 'bedrock-discord' } });
        break;
      case 11:
        this.acked = true;
        break;
      case 1:
        this.send(1, this.seq);
        break;
      case 7: // Discord asks us to reconnect
        this.reconnect(true);
        break;
      case 9: // invalid session; d tells whether it can be resumed
        if (!payload.d) this.session = null;
        this.reconnect(Boolean(payload.d), 1000 + Math.random() * 4000);
        break;
      case 0:
        this.onDispatch(payload.t, payload.d);
        break;
    }
  }

  onDispatch(type, d) {
    switch (type) {
      case 'READY':
        this.session = d.session_id;
        this.resumeUrl = d.resume_gateway_url;
        this.user = d.user;
        this.appId = d.application.id;
        this.retries = 0;
        this.emit('ready', d.guilds.length);
        break;
      case 'RESUMED':
        this.retries = 0;
        this.emit('resumed');
        break;
      case 'GUILD_CREATE': {
        if (d.unavailable) break;
        const guild = { id: d.id, name: d.name, afk: d.afk_channel_id, channels: new Map(), voice: new Map() };
        for (const channel of d.channels ?? []) guild.channels.set(channel.id, { ...channel, guild_id: d.id });
        for (const state of d.voice_states ?? []) if (state.channel_id) guild.voice.set(state.user_id, state.channel_id);
        this.guilds.set(d.id, guild);
        this.emit('guild', guild);
        break;
      }
      case 'GUILD_UPDATE': {
        const guild = this.guilds.get(d.id);
        if (guild) Object.assign(guild, { name: d.name, afk: d.afk_channel_id });
        break;
      }
      case 'GUILD_DELETE':
        if (!d.unavailable) {
          const guild = this.guilds.get(d.id);
          this.guilds.delete(d.id);
          this.emit('guildRemoved', guild ?? { id: d.id, name: d.id });
        }
        break;
      case 'CHANNEL_CREATE':
      case 'CHANNEL_UPDATE':
      case 'CHANNEL_DELETE': {
        const guild = this.guilds.get(d.guild_id);
        if (!guild) break;
        if (type === 'CHANNEL_DELETE') guild.channels.delete(d.id);
        else guild.channels.set(d.id, d);
        this.emit('channel', { guild, channel: d, deleted: type === 'CHANNEL_DELETE' });
        break;
      }
      case 'VOICE_STATE_UPDATE': {
        const guild = this.guilds.get(d.guild_id);
        if (!guild) break;
        const before = guild.voice.get(d.user_id) ?? null;
        if (d.channel_id) guild.voice.set(d.user_id, d.channel_id);
        else guild.voice.delete(d.user_id);
        if (before !== d.channel_id) this.emit('voice', { guild, userId: d.user_id, channelId: d.channel_id, before });
        break;
      }
      case 'INTERACTION_CREATE':
        this.emit('interaction', d);
        break;
    }
  }

  // The server and voice channel a user is in right now (a user can only be in one voice channel at a time).
  findVoice(userId) {
    for (const guild of this.guilds.values()) {
      const channelId = guild.voice.get(userId);
      if (channelId) return { guild, channelId };
    }
    return null;
  }

  async request(method, route, body, { reason, auth = true } = {}) {
    const headers = { 'User-Agent': 'DiscordBot (https://discord.com/developers, 1.0) bedrock-discord' };
    if (auth) headers.Authorization = 'Bot ' + this.token;
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    if (reason) headers['X-Audit-Log-Reason'] = encodeURIComponent(reason);
    for (let attempt = 1; ; attempt++) {
      let res;
      try {
        res = await fetch(this.api + route, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
      } catch (e) {
        if (attempt < 3) {
          await sleep(1000 * attempt);
          continue;
        }
        throw e;
      }
      if (res.status === 429 && attempt < 5) {
        const info = await res.json().catch(() => ({}));
        await sleep(Math.ceil((info.retry_after ?? 1) * 1000) + 50);
        continue;
      }
      const text = await res.text();
      let data = null;
      try {
        data = text ? JSON.parse(text) : null;
      } catch {
        data = text;
      }
      if (!res.ok) {
        const error = new Error(`${method} ${route}: ${res.status} ${data?.message ?? text}`);
        error.status = res.status;
        error.code = data?.code;
        throw error;
      }
      return data;
    }
  }

  moveMember(guildId, userId, channelId, reason) {
    return this.request('PATCH', `/guilds/${guildId}/members/${userId}`, { channel_id: channelId }, { reason });
  }

  async createChannel(guildId, data, reason) {
    const channel = await this.request('POST', `/guilds/${guildId}/channels`, data, { reason });
    this.guilds.get(guildId)?.channels.set(channel.id, channel); // don't wait for the gateway event, or we'd make it twice
    return channel;
  }

  postMessage(channelId, body) {
    return this.request('POST', `/channels/${channelId}/messages`, { allowed_mentions: { parse: [] }, ...body });
  }

  editMessage(channelId, messageId, body) {
    return this.request('PATCH', `/channels/${channelId}/messages/${messageId}`, { allowed_mentions: { parse: [] }, ...body });
  }

  sendMessage(channelId, content) {
    return this.postMessage(channelId, { content });
  }

  // Interaction callback: 4 = reply, 7 = update the message the button/menu is on.
  respond(interaction, type, data) {
    return this.request('POST', `/interactions/${interaction.id}/${interaction.token}/callback`, { type, data }, { auth: false });
  }

  setGuildCommands(guildId, commands) {
    return this.request('PUT', `/applications/${this.appId}/guilds/${guildId}/commands`, commands);
  }

  // Private reply (only the person who used the command sees it).
  reply(interaction, content, extra = {}) {
    return this.respond(interaction, 4, { content, flags: 64, allowed_mentions: { parse: [] }, ...extra });
  }

  // One more message after the interaction was answered (flags 64 = only that person sees it). Returns the message.
  followup(token, body) {
    return this.request('POST', `/webhooks/${this.appId}/${token}?wait=true`, { allowed_mentions: { parse: [] }, ...body }, { auth: false });
  }

  editFollowup(token, messageId, body) {
    return this.request('PATCH', `/webhooks/${this.appId}/${token}/messages/${messageId}`, { allowed_mentions: { parse: [] }, ...body }, { auth: false });
  }

  // Changes the bot's reply to an interaction (works for 15 minutes, private replies included).
  editReply(token, content, extra = {}) {
    return this.request('PATCH', `/webhooks/${this.appId}/${token}/messages/@original`, { content, allowed_mentions: { parse: [] }, ...extra }, { auth: false });
  }

  inviteUrl() {
    return `https://discord.com/oauth2/authorize?client_id=${this.appId}&scope=bot%20applications.commands&permissions=${PERMISSIONS}`;
  }
}
