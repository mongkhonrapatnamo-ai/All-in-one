// The Minecraft server at a game host (MC4.in or FalixNodes): works like BedrockServer, with the same events and
// commands, but through the host's API (`panel`: Panel from panel.js or Falix from falix.js, same methods). The console
// comes over the host's websocket, and start / stop are power signals. The bot runs on this computer and the server
// runs at the host, so closing the bot leaves the server running there (players can still play; only the voice
// moving stops).
//
// Events: output, vz, started ({ attached }), exit (code, { requested, unseen }), failed (error),
//         state (next, prev), link (true / false), info (server info), problem (text), fatal (error)
import { ConsoleServer } from './bds.js';
import { PanelError } from './panel.js';

const ANSI = /\u001b\[[0-9;?]*[ -/]*[@-~]|\u001b[@-_]/g;
const STATES = new Set(['offline', 'starting', 'running', 'stopping']);
const RETRY = [1000, 2000, 5000, 10000, 20000, 30000];
const QUEUE_MAX = 500;
const QUEUE_TTL = 30000; // commands waiting longer than this for the console (connection lost) are dropped
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export class RemoteServer extends ConsoleServer {
  constructor({ panel, serverId = '', WebSocketImpl = globalThis.WebSocket, sendGapMs = 120 }) {
    super();
    this.panel = panel;
    this.label = panel.label ?? 'MC4'; // the host's name in messages
    this.id = String(serverId ?? '').trim();
    this.WebSocket = WebSocketImpl;
    this.gap = sendGapMs;
    this.info = null; // the server at the host: { name, address, ... }
    this.state = 'unknown'; // offline | starting | running | stopping, unknown while the console isn't connected
    this.lastKnown = 'unknown';
    this.uptime = 0; // ms, from the host's stats
    this.ws = null;
    this.authed = false;
    this.closed = false;
    this.tries = 0;
    this.timer = null;
    this.queue = [];
    this.pumping = false;
    this.problem = null; // why the server can't be reached right now, in Thai (shown on the web page)
    this.startedThisRun = false;
  }

  get installed() {
    return true; // the host keeps the server installed; trouble shows up as `problem`
  }

  get ready() {
    return Boolean(this.info);
  }

  get linked() {
    return this.authed;
  }

  get current() {
    return this.state === 'unknown' ? this.lastKnown : this.state;
  }

  get running() {
    return this.current === 'starting' || this.current === 'running';
  }

  // Finds the server at the host, then keeps its console connected until close().
  async attach() {
    this.closed = false;
    clearTimeout(this.timer);
    try {
      if (!this.id) this.id = await this.pickServer();
      this.info = await this.panel.server(this.id);
      this.emit('info', this.info);
      if (this.info.installing) throw new PanelError(`เซิร์ฟบน ${this.label} ยังติดตั้งไม่เสร็จ รอสักครู่`, 409);
      if (this.info.suspended) throw new PanelError(`เซิร์ฟบน ${this.label} ถูกระงับอยู่ (เครดิตหมดหรือหมดอายุ?) — ดูในเว็บ ${this.label}`, 409);
    } catch (e) {
      return this.trouble(e, () => this.attach());
    }
    return this.connect();
  }

  // The only Bedrock server of the account, when the server wasn't chosen.
  async pickServer() {
    const list = await this.panel.servers();
    const bedrock = list.filter((s) => s.bedrock);
    const pool = bedrock.length ? bedrock : list;
    if (pool.length === 1) return pool[0].id;
    const error = new PanelError(pool.length
      ? `บัญชีนี้มี ${pool.length} เซิร์ฟ — เลือกเซิร์ฟที่จะใช้ในหน้าควบคุม (การ์ด "เซิร์ฟอยู่ที่ไหน")`
      : `บัญชีนี้ยังไม่มีเซิร์ฟ — สร้างเซิร์ฟ Minecraft Bedrock ในเว็บ ${this.label} ก่อน`, 404);
    error.choose = true;
    throw error;
  }

  async connect() {
    if (this.closed) return;
    let auth;
    try {
      auth = await this.panel.socket(this.id);
    } catch (e) {
      // Not ready for a console (a free Falix server that is off keeps its files in storage): the state can still
      // be asked for, so the app knows the server is off (and may start it).
      if (e.status === 409 && this.state === 'unknown' && !this.polled) {
        this.polled = true;
        try {
          const state = (await this.panel.resources(this.id)).current_state;
          if (STATES.has(state)) {
            this.setState(state);
            this.state = 'unknown'; // still no console: its first status counts as attaching (the addon is asked again)
          }
        } catch {
          // not even that
        }
      }
      return this.trouble(e, () => this.connect());
    }
    if (this.closed) return;
    let ws;
    try {
      // The machine running the server only takes consoles opened "from" the host's own page.
      ws = new this.WebSocket(auth.socket, { headers: { Origin: this.panel.url } });
    } catch (e) {
      return this.trouble(new PanelError(`เปิดคอนโซลไม่ได้ (${e.message})`), () => this.connect());
    }
    this.ws = ws;
    ws.addEventListener('open', () => this.sendEvent('auth', auth.token));
    ws.addEventListener('message', (event) => this.onMessage(event.data));
    ws.addEventListener('close', () => this.onClose(ws));
    ws.addEventListener('error', () => {}); // close follows
  }

  trouble(error, retry) {
    this.problem = error.message;
    this.emit('problem', error.message);
    if (this.closed) return;
    // a wrong key, a server that is gone or a choice to make doesn't fix itself
    if (error instanceof PanelError && (error.status === 401 || error.status === 403 || error.status === 404)) {
      this.emit('fatal', error);
      return;
    }
    const delay = error.status === 409 ? 30000 : RETRY[Math.min(this.tries++, RETRY.length - 1)];
    this.timer = setTimeout(retry, delay);
  }

  onMessage(data) {
    let msg;
    try {
      msg = JSON.parse(typeof data === 'string' ? data : Buffer.from(data).toString('utf8'));
    } catch {
      return;
    }
    const first = msg.args?.[0];
    switch (msg.event) {
      case 'auth success': {
        const renewed = this.authed; // a fresh token on the same connection (every ~10 minutes)
        this.authed = true;
        this.tries = 0;
        this.polled = false;
        this.problem = null;
        if (!renewed) this.emit('link', true);
        this.pump();
        break;
      }
      case 'status':
        this.setState(String(first));
        break;
      case 'console output':
        for (const line of String(first ?? '').split('\n')) this.onRemoteLine(line);
        break;
      case 'stats':
        try {
          const stats = JSON.parse(first);
          if (Number.isFinite(stats.uptime)) this.uptime = stats.uptime;
          if (stats.state) this.setState(String(stats.state));
        } catch {
          // not stats after all
        }
        break;
      case 'token expiring':
        this.reauth(false);
        break;
      case 'token expired':
        this.reauth(true);
        break;
      case 'jwt error':
        this.ws?.close(); // reconnects with a fresh token
        break;
      case 'daemon message':
      case 'daemon error':
      case 'install output': {
        const line = String(first ?? '').replace(ANSI, '').trim();
        if (line) this.emit('output', `[${this.label}] ${line}`);
        break;
      }
      default:
        break;
    }
  }

  onRemoteLine(raw) {
    const line = String(raw).replace(ANSI, '').replace(/\r/g, '').trimEnd();
    if (!line.trim()) return;
    if (/^(>\s*)?scriptevent vz:/.test(line.trim())) return; // our own commands, echoed by the host's terminal
    this.onLine(line);
  }

  serverStarted() {
    if (this.startedThisRun) return;
    this.startedThisRun = true;
    this.emit('started', { attached: false });
  }

  setState(next) {
    if (!STATES.has(next) || next === this.state) return;
    const prev = this.state;
    const before = prev === 'unknown' ? this.lastKnown : prev;
    this.state = next;
    this.lastKnown = next;
    if (next === 'starting') this.startedThisRun = false;
    this.emit('state', next, prev);
    if (next === 'running' && !this.startedThisRun) {
      // the console connected to a server that was already up (or the host saw it start before we did)
      this.startedThisRun = true;
      this.emit('started', { attached: prev === 'unknown' });
    } else if (next === 'running' && prev === 'unknown') {
      this.emit('started', { attached: true }); // back after a lost connection: the addon may have restarted
    }
    if (next === 'offline' && (before === 'starting' || before === 'running' || before === 'stopping')) {
      this.startedThisRun = false;
      this.emit('exit', null, { requested: before === 'stopping', unseen: prev === 'unknown' });
    }
  }

  async reauth(expired) {
    try {
      const { token } = await this.panel.socket(this.id);
      this.sendEvent('auth', token);
    } catch {
      if (expired) this.ws?.close();
    }
  }

  onClose(ws) {
    if (ws !== this.ws) return;
    this.ws = null;
    const was = this.authed;
    this.authed = false;
    if (this.state !== 'unknown') {
      this.lastKnown = this.state;
      this.state = 'unknown';
    }
    if (was) this.emit('link', false);
    if (this.closed) return;
    const delay = RETRY[Math.min(this.tries++, RETRY.length - 1)];
    if (!was && this.tries >= 3) {
      this.problem = `ต่อคอนโซลของเซิร์ฟบน ${this.label} ไม่ติด (เครื่องของโฮสต์ไม่ตอบหรือปฏิเสธ) กำลังลองใหม่...`;
      this.emit('problem', this.problem);
    }
    this.timer = setTimeout(() => this.connect(), delay);
  }

  sendEvent(event, ...args) {
    if (this.ws?.readyState === 1) this.ws.send(JSON.stringify({ event, args }));
  }

  // Commands go out one by one with a short gap (the host limits how fast a console takes messages), and wait for
  // the console when its connection is being made again.
  send(command) {
    if (!this.running) return;
    this.queue.push({ command: String(command), at: Date.now() });
    if (this.queue.length > QUEUE_MAX) this.queue.splice(0, this.queue.length - QUEUE_MAX);
    this.pump();
  }

  async pump() {
    if (this.pumping) return;
    this.pumping = true;
    try {
      while (this.queue.length && this.authed && this.ws?.readyState === 1) {
        const { command, at } = this.queue.shift();
        if (Date.now() - at > QUEUE_TTL) continue;
        this.sendEvent('send command', command);
        if (this.queue.length) await sleep(this.gap);
      }
    } finally {
      this.pumping = false;
    }
  }

  // How many players are in the game (asks the server with "list"), or null when it doesn't answer.
  playerCount(timeoutMs = 6000) {
    if (!this.running || !this.authed) return Promise.resolve(null);
    return new Promise((resolve) => {
      const done = (value) => {
        clearTimeout(timer);
        this.off('output', look);
        resolve(value);
      };
      const look = (line) => {
        const m = /There are (\d+)\/\d+ players online/i.exec(line);
        if (m) done(Number(m[1]));
      };
      const timer = setTimeout(() => done(null), timeoutMs);
      this.on('output', look);
      this.send('list');
    });
  }

  async start() {
    let result;
    try {
      result = await this.panel.power(this.id, 'start');
    } catch (e) {
      this.emit('failed', e);
      return;
    }
    // Free Falix servers may wait in a queue before they start.
    const queue = result?.queue;
    if (result?.state === 'queued' && queue) this.emit('output', `[${this.label}] อยู่ในคิวเปิดเซิร์ฟ ลำดับที่ ${queue.position}/${queue.length} รอสักครู่...`);
    // A console that couldn't connect while the server was off is tried again soon, not at the next slow retry.
    if (!this.ws && !this.closed) {
      clearTimeout(this.timer);
      this.timer = setTimeout(() => this.connect(), 4000);
    }
  }

  // Resolves once the host reports the server offline. "stop" saves the world first; a hang gets killed.
  async stop(timeoutMs = 90000) {
    if (this.current === 'offline') return;
    await this.panel.power(this.id, 'stop');
    if (await this.waitFor('offline', timeoutMs)) return;
    await this.panel.power(this.id, 'kill').catch(() => {});
    await this.waitFor('offline', 20000);
  }

  // Waits for a state from the console, or asks the panel now and then when the console isn't connected.
  waitFor(want, timeoutMs) {
    return new Promise((resolve) => {
      const end = Date.now() + timeoutMs;
      const finish = (value) => {
        clearInterval(poll);
        this.off('state', onState);
        resolve(value);
      };
      const onState = (next) => next === want && finish(true);
      const poll = setInterval(async () => {
        if (Date.now() > end) return finish(false);
        if (this.authed) return;
        try {
          const state = (await this.panel.resources(this.id)).current_state;
          if (!this.authed && STATES.has(state)) this.setState(state); // tells the app too
          if (state === want) finish(true);
        } catch {
          // try again next time
        }
      }, 3000);
      this.on('state', onState);
      if (this.current === want) finish(true);
    });
  }

  kill() {} // never kills the server at the host (the bot closing doesn't stop the game there)

  close() {
    this.closed = true;
    clearTimeout(this.timer);
    this.queue = [];
    const ws = this.ws;
    this.ws = null;
    this.authed = false;
    try {
      ws?.close();
    } catch {
      // already closed
    }
  }
}
