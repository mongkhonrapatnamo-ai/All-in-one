// The voice room: which web page belongs to which player, where every player is (sent by the addon), and who hears
// whom. Audio comes in from a page as small binary messages ([codec][data]) and goes out to every page that can hear
// that player as [codec][speaker slot][data]. The pages place each voice around the listener by position.
//
// Who hears whom (both players linked, in the game, in the same dimension):
//   - rooms on (ROOMS=true) and either player is inside a zone: only players in the same zone, at full volume
//   - otherwise: players within RANGE blocks, quieter with distance (the page does the fading)
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';

const TICK_MS = 200; // how often each page gets everyone's position
const STALE_MS = 6000; // a player the addon hasn't reported for this long is taken as gone
const CODE_DIGITS = 4;
const MAX_BUFFERED = 96 * 1024; // a page this far behind gets no more audio until it catches up
const TALK_MS = 350;
const CODEC = { opus: 1, pcm: 2 };

const round1 = (n) => Math.round(n * 10) / 10;
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);

export class VoiceHub {
  // tell(name, text): a chat line for one player in the game · allow(name): puts a gamertag on the allowlist
  constructor({ range = 48, rooms = true, dataDir, log = () => {}, tell = () => {}, allow = null, pageUrl = () => null }) {
    this.range = range;
    this.rooms = rooms;
    this.log = log;
    this.tell = tell;
    this.allow = allow;
    this.pageUrl = pageUrl;
    this.file = dataDir ? path.join(dataDir, 'web-links.json') : null;
    this.players = new Map(); // name -> { name, dim, x, y, z, yaw, zone, at }
    this.clients = new Set();
    this.codes = new Map(); // code -> client waiting to be linked
    this.tokens = this.load(); // token -> { name, at }: pages that were linked before (kept in the browser)
    this.timer = setInterval(() => this.tick(), TICK_MS);
    this.heartbeat = setInterval(() => this.beat(), 20000);
  }

  load() {
    try {
      const data = JSON.parse(fs.readFileSync(this.file, 'utf8'));
      return new Map(Object.entries(data.tokens ?? {}));
    } catch {
      return new Map();
    }
  }

  save() {
    if (!this.file) return;
    const old = Date.now() - 180 * 86400000;
    for (const [token, entry] of this.tokens) if ((entry.at ?? 0) < old) this.tokens.delete(token);
    fs.mkdirSync(path.dirname(this.file), { recursive: true });
    fs.writeFileSync(this.file + '.tmp', JSON.stringify({ tokens: Object.fromEntries(this.tokens) }, null, 2));
    fs.renameSync(this.file + '.tmp', this.file);
  }

  // ---- pages ----

  addClient(ws, { address = '' } = {}) {
    const slot = this.freeSlot();
    if (!slot) {
      ws.sendJson({ t: 'full' });
      ws.close(1013, 'full');
      return null;
    }
    const client = { id: crypto.randomBytes(6).toString('hex'), ws, address, slot, name: null, code: null, caps: { enc: false, dec: false }, muted: false, deaf: false, echo: false, codec: 'pcm', audible: new Set(), talkUntil: 0, asks: 0, hello: false };
    this.clients.add(client);
    ws.on('message', (data, binary) => {
      try {
        if (binary) this.onAudio(client, data);
        else this.onText(client, JSON.parse(data));
      } catch {
        // a broken message from one page doesn't stop the others
      }
    });
    ws.on('close', () => this.drop(client));
    return client;
  }

  freeSlot() {
    const used = new Set([...this.clients].map((c) => c.slot));
    for (let slot = 1; slot < 250; slot++) if (!used.has(slot)) return slot;
    return 0;
  }

  drop(client) {
    if (!this.clients.delete(client)) return;
    if (client.code) this.codes.delete(client.code);
    for (const other of this.clients) other.audible.delete(client);
  }

  newCode(client) {
    if (client.code) this.codes.delete(client.code);
    let code;
    do code = String(crypto.randomInt(10 ** (CODE_DIGITS - 1), 10 ** CODE_DIGITS));
    while (this.codes.has(code));
    client.code = code;
    this.codes.set(code, client);
    client.ws.sendJson({ t: 'code', code, command: `/vz:link ${code}` });
  }

  onText(client, msg) {
    switch (msg.t) {
      case 'hello': {
        client.hello = true;
        client.caps = { enc: Boolean(msg.caps?.opusEnc), dec: Boolean(msg.caps?.opusDec) };
        const entry = typeof msg.token === 'string' ? this.tokens.get(msg.token) : null;
        client.ws.sendJson({ t: 'welcome', range: this.range, rooms: this.rooms });
        if (entry) this.link(client, entry.name, msg.token);
        else this.newCode(client);
        break;
      }
      case 'mute':
        client.muted = Boolean(msg.on);
        break;
      case 'deaf':
        client.deaf = Boolean(msg.on);
        break;
      case 'echo': // mic test: your own voice comes back to you through this computer (as speaker slot 0)
        client.echo = Boolean(msg.on);
        break;
      case 'unlink':
        for (const [token, entry] of this.tokens) if (token === msg.token && entry.name === client.name) this.tokens.delete(token);
        this.save();
        if (client.name) this.log('เสียง', `${client.name} เลิกเชื่อมหน้าเว็บ`);
        client.name = null;
        client.ws.sendJson({ t: 'unlinked' });
        this.newCode(client);
        break;
      case 'allow':
        this.askToJoin(client, msg.name);
        break;
      default:
        break;
    }
  }

  async askToJoin(client, raw) {
    if (!this.allow) return client.ws.sendJson({ t: 'allowed', ok: false, message: 'เซิร์ฟนี้ไม่ได้เปิดให้ขอเข้าจากหน้าเว็บ' });
    if (++client.asks > 3) return client.ws.sendJson({ t: 'allowed', ok: false, message: 'ขอบ่อยเกินไป ลองใหม่ภายหลัง' });
    try {
      const name = await this.allow(raw);
      client.ws.sendJson({ t: 'allowed', ok: true, name });
    } catch (e) {
      client.ws.sendJson({ t: 'allowed', ok: false, message: e.message });
    }
  }

  // Ties a page to a player. One page per player: a newer page replaces the older one.
  link(client, name, token = null) {
    for (const other of this.clients) {
      if (other !== client && other.name === name) {
        other.name = null;
        other.ws.sendJson({ t: 'replaced' });
        other.ws.close(4000, 'replaced');
      }
    }
    if (client.code) this.codes.delete(client.code);
    client.code = null;
    client.name = name;
    let key = token;
    if (!key) {
      key = crypto.randomBytes(18).toString('base64url');
    }
    this.tokens.set(key, { name, at: Date.now() });
    this.save();
    client.ws.sendJson({ t: 'linked', name, token: key });
    return key;
  }

  // ---- the addon ----

  onAddon(msg) {
    switch (msg.t) {
      case 'pos': {
        const now = Date.now();
        for (const p of msg.p ?? []) {
          const [name, dim, x, y, z, yaw, zone] = p;
          if (typeof name !== 'string') continue;
          this.players.set(name, { name, dim: String(dim), x: Number(x) || 0, y: Number(y) || 0, z: Number(z) || 0, yaw: Number(yaw) || 0, zone: zone || null, at: now });
        }
        break;
      }
      case 'zone': {
        const player = this.players.get(msg.name);
        if (player) player.zone = msg.zone || null;
        break;
      }
      case 'join':
        setTimeout(() => {
          if ([...this.clients].some((c) => c.name === msg.name)) return;
          const url = this.pageUrl();
          this.tell(msg.name, `§bคุยเสียงตามระยะ: เปิด ${url ?? 'หน้าเว็บเสียง'} ในมือถือหรือคอม แล้วพิมพ์ §f/vz:link รหัส§b ตามที่หน้าเว็บบอก`);
        }, 4000);
        break;
      case 'leave':
        this.players.delete(msg.name);
        break;
      case 'link': {
        const client = this.codes.get(String(msg.code));
        if (!client) {
          this.tell(msg.name, '§cรหัสนี้ใช้ไม่ได้ — เปิดหน้าเว็บเสียงแล้วใช้รหัสที่ขึ้นในหน้านั้น (รหัสเปลี่ยนทุกครั้งที่เปิดหน้าใหม่)');
          break;
        }
        this.link(client, msg.name);
        this.log('เสียง', `${msg.name} เชื่อมหน้าเว็บแล้ว (${client.address || 'เครื่องนี้'})`);
        this.tell(msg.name, '§a✅ เชื่อมเสียงกับหน้าเว็บแล้ว — เดินไปใกล้คนอื่นแล้วคุยได้เลย (ใส่หูฟังจะดีที่สุด)');
        break;
      }
      default:
        break;
    }
  }

  inGame(name) {
    const p = name ? this.players.get(name) : null;
    return p && Date.now() - p.at < STALE_MS ? p : null;
  }

  // Whether `listener` hears `speaker`, and how: 'room' (same zone, full volume) or 'near' (by distance).
  hearing(speaker, listener) {
    const a = this.inGame(speaker.name);
    const b = this.inGame(listener.name);
    if (!a || !b || a.dim !== b.dim) return null;
    if (this.rooms && (a.zone || b.zone)) return a.zone === b.zone ? 'room' : null;
    return dist(a, b) <= this.range ? 'near' : null;
  }

  // ---- audio ----

  onAudio(client, data) {
    if (!client.name || client.muted || data.length < 2 || data.length > 4096) return;
    const codec = data[0];
    if (codec !== CODEC.opus && codec !== CODEC.pcm) return;
    client.talkUntil = Date.now() + TALK_MS;
    if (client.echo && client.ws.bufferedAmount <= MAX_BUFFERED && (codec !== CODEC.opus || client.caps.dec)) {
      const back = Buffer.allocUnsafe(data.length + 1);
      back[0] = codec;
      back[1] = 0;
      data.copy(back, 2, 1);
      client.ws.send(back);
    }
    if (!client.audible.size) return;
    const out = Buffer.allocUnsafe(data.length + 1);
    out[0] = codec;
    out[1] = client.slot;
    data.copy(out, 2, 1);
    for (const listener of client.audible) {
      if (listener.deaf || listener.ws.closed || listener.ws.bufferedAmount > MAX_BUFFERED) continue;
      if (codec === CODEC.opus && !listener.caps.dec) continue;
      listener.ws.send(out);
    }
  }

  // ---- every 200 ms: who hears whom, and everyone's position for each page ----

  tick() {
    const now = Date.now();
    const linked = [...this.clients].filter((c) => c.name && c.hello);
    for (const speaker of linked) {
      speaker.audible = new Set(linked.filter((l) => l !== speaker && this.hearing(speaker, l)));
      // Opus when the speaker's browser can make it and everyone who hears them can play it; plain audio otherwise
      const use = speaker.caps.enc && [...speaker.audible].every((l) => l.caps.dec) && (!speaker.echo || speaker.caps.dec) ? 'opus' : 'pcm';
      if (use !== speaker.codec) {
        speaker.codec = use;
        speaker.ws.sendJson({ t: 'codec', use });
      }
    }
    const voiceOf = new Map(linked.map((c) => [c.name, c]));
    for (const client of linked) {
      const me = this.inGame(client.name);
      const peers = [];
      if (me) {
        for (const p of this.players.values()) {
          if (p.name === client.name || now - p.at >= STALE_MS || p.dim !== me.dim) continue;
          const d = dist(me, p);
          if (d > this.range * 3 && !(this.rooms && me.zone && p.zone === me.zone)) continue;
          const voice = voiceOf.get(p.name);
          const how = voice ? this.hearing(voice, client) : null;
          peers.push({
            name: p.name,
            slot: voice?.slot ?? 0,
            x: p.x,
            y: p.y,
            z: p.z,
            zone: p.zone,
            d: round1(d),
            hear: how, // 'room' | 'near' | null
            muted: Boolean(voice?.muted),
            talking: Boolean(voice && voice.talkUntil > now && !voice.muted),
          });
        }
        peers.sort((a, b) => a.d - b.d);
      }
      client.ws.sendJson({
        t: 'state',
        me: me ? { name: me.name, inGame: true, dim: me.dim, x: me.x, y: me.y, z: me.z, yaw: me.yaw, zone: me.zone } : { name: client.name, inGame: false },
        peers,
        talking: client.talkUntil > now && !client.muted,
      });
    }
  }

  beat() {
    for (const client of this.clients) {
      if (!client.ws.alive) {
        client.ws.close(1001, 'no answer');
        continue;
      }
      client.ws.alive = false;
      client.ws.ping();
    }
  }

  // For the console window: who is linked and where.
  summary() {
    return [...this.clients].filter((c) => c.name).map((c) => `${c.name}${this.inGame(c.name) ? '' : ' (ไม่อยู่ในเกม)'}${c.muted ? ' 🔇' : ''}`);
  }

  close() {
    clearInterval(this.timer);
    clearInterval(this.heartbeat);
    for (const client of this.clients) client.ws.close(1001, 'closing');
  }
}
