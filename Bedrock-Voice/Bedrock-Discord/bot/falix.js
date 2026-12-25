// Client for FalixNodes' public API (https://client.falixnodes.net/api/v2) with an account API key from
// "Account → API Keys" (flx_live_…): the account's servers, power, files, uploads, and the token for the console
// websocket (which speaks the same language as Pterodactyl's). It has the same methods as Panel (panel.js), so
// RemoteServer and hostFiles work with either host.
// The key works like a password for the whole Falix account: it is only ever sent to Falix itself (over https),
// never logged and never shown on the web page.
import { isUtf8 } from 'node:buffer';
import path from 'node:path';
import { PanelError } from './panel.js';

const UA = 'Bedrock-Discord-VoiceZones/1.5';
const INLINE_MAX = 60 * 1024; // Falix takes inline file writes up to 64 KB; bigger files go up as an upload
const READ_MAX = 2097152; // the most one read returns
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const enc = encodeURIComponent;
const short = (text, max = 200) => {
  const s = String(text ?? '').replace(/\s+/g, ' ').trim();
  return s.length > max ? s.slice(0, max) + '…' : s;
};

export const FALIX_API = 'https://client.falixnodes.net/api/v2';

// Falix takes 60 calls a minute per key. Every client using the same key (the bot, a key check on the web page) shares
// one count, and a call waits for room instead of being turned away.
const BUDGET = 55;
const WINDOW_MS = 60000;
const callTimes = new Map(); // key -> times of its calls in the last minute
async function slot(key) {
  const times = callTimes.get(key) ?? [];
  callTimes.set(key, times);
  for (;;) {
    const now = Date.now();
    while (times.length && times[0] <= now - WINDOW_MS) times.shift();
    if (times.length < BUDGET) {
      times.push(now);
      return;
    }
    await sleep(times[0] + WINDOW_MS - now + 50);
  }
}

// Falix keys start with flx_ (flx_live_…).
export const looksLikeFalixKey = (key) => /^flx_[A-Za-z0-9_.-]{16,300}$/.test(String(key ?? '').trim());

// The API's base address (https only; http only for one on this computer, which the tests use), or null.
export function falixApiUrl(raw) {
  const text = String(raw ?? '').trim();
  if (!text) return null;
  try {
    const url = new URL(text);
    const local = ['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname);
    if (url.protocol !== 'https:' && !(local && url.protocol === 'http:')) return null;
    return url.origin + url.pathname.replace(/\/+$/, '');
  } catch {
    return null;
  }
}

// A link from Falix that the page may show as a button (the "prove you're human" page for free servers).
export function safeLink(raw) {
  try {
    const url = new URL(String(raw ?? ''));
    const local = ['127.0.0.1', 'localhost'].includes(url.hostname);
    return url.protocol === 'https:' || (local && url.protocol === 'http:') ? url.href : null;
  } catch {
    return null;
  }
}

// Paths at Falix are absolute: "/server.properties".
const join = (root, name) => path.posix.join('/', String(root ?? '/'), String(name ?? ''));

function explain(status, code, detail, actionUrl) {
  const more = detail ? ` (${short(detail)})` : '';
  let message;
  if (code === 'verification_required' || (status === 403 && actionUrl)) {
    message = `Falix ให้ยืนยันว่าเป็นคนก่อนเปิดเซิร์ฟฟรี: เปิดลิงก์ ${actionUrl ?? 'ในเว็บ Falix'} แล้วกดยืนยัน จากนั้นกดเปิดเซิร์ฟอีกครั้งภายใน 5 นาที (หรือกด Start ในเว็บ Falix เองก็ได้)`;
  } else if (status === 401) message = 'API key ของ Falix ใช้ไม่ได้ (ผิด ถูกลบ หรือหมดอายุ) — สร้างใหม่ที่ client.falixnodes.net → Account → API Keys';
  else if (status === 402) message = 'แพ็กเกจฟรีของ Falix ทำสิ่งนี้ผ่าน API ไม่ได้' + more;
  else if (status === 403) message = 'API key นี้ไม่มีสิทธิ์ทำสิ่งนี้ — ตอนสร้าง key ให้เลือกสิทธิ์ของเซิร์ฟให้ครบ (console, command, power, files)' + more;
  else if (status === 404) message = 'ไม่พบ' + more;
  else if (status === 409) message = 'เซิร์ฟบน Falix ยังไม่พร้อม: ปิดอยู่และไฟล์ถูกเก็บไว้ กำลังติดตั้ง หรือกำลังย้ายเครื่อง (เปิดเซิร์ฟก่อน แล้วบอทจะจัดการต่อ)' + more;
  else if (status === 413) message = 'ไฟล์ใหญ่เกินที่ Falix รับต่อครั้ง';
  else if (status === 429) message = 'เรียก API ของ Falix ถี่เกินไป รอสักครู่แล้วลองใหม่';
  else if (status >= 500) message = 'Falix หรือเครื่องที่รันเซิร์ฟไม่ตอบตอนนี้' + more;
  else message = `client.falixnodes.net ตอบ ${status}${more}`;
  const error = new PanelError(message, status, detail);
  error.code = code || null;
  error.actionUrl = safeLink(actionUrl);
  return error;
}

// Falix's server states in the words the bot uses (Pterodactyl's).
export function normalState(raw) {
  const s = String(raw ?? '').toLowerCase();
  if (s === 'online') return 'running';
  if (s === 'stopped') return 'offline';
  return s;
}

function addressOf(a) {
  if (!a) return null;
  const shown = /^\[?([^\]\s]+?)\]?:(\d+)$/.exec(String(a.display_address ?? '').trim());
  const host = shown?.[1] || a.ip_alias || (a.ip && a.ip !== '0.0.0.0' ? a.ip : null);
  const port = Number(a.port) || Number(shown?.[2]) || null;
  return host && port ? { host: String(host), port } : null;
}

// What the bot needs to know about one server of the account (same fields as Panel's).
function serverInfo(d) {
  const software = [d.software?.name, d.software?.version].filter(Boolean).join(' ');
  const status = d.status ?? null;
  return {
    id: String(d.id ?? ''),
    uuid: String(d.uuid ?? ''),
    name: String(d.name ?? d.id ?? ''),
    node: '',
    egg: software,
    // null: Falix didn't say which software the server runs
    bedrock: software ? /bedrock|\bbds\b/i.test(software) && !/geyser|pocketmine|nukkit|cloudburst|java|paper|spigot|fabric|forge/i.test(software) : null,
    preview: /preview/i.test(software), // Bedrock Preview: only the Minecraft Preview app can join it
    address: addressOf(d.allocation),
    status,
    suspended: /suspend/i.test(status ?? ''),
    installing: /install|provision|restor|transfer/i.test(status ?? '') || Boolean(d.provisioning?.status && d.provisioning.status !== 'ready'),
    memory: Number(d.limits?.memory_mib) || null,
  };
}

export class Falix {
  constructor({ api = FALIX_API, key, fetchImpl = globalThis.fetch } = {}) {
    this.api = falixApiUrl(api);
    if (!this.api) throw new PanelError('ที่อยู่ API ของ Falix ไม่ถูกต้อง');
    this.url = new URL(this.api).origin; // the console is opened "from" Falix's own site
    this.host = new URL(this.api).host;
    this.label = 'Falix';
    this.key = String(key ?? '').trim();
    this.fetch = fetchImpl;
  }

  // The body Falix answered with ({ data, pagination, ... }), or null for an empty answer / a missing thing.
  async request(method, route, { query, json, missing = false, timeout = 30000 } = {}) {
    if (!this.key) throw new PanelError('ยังไม่ได้ใส่ API key ของ Falix', 401);
    const url = new URL(this.api + route);
    for (const [k, v] of Object.entries(query ?? {})) if (v !== undefined && v !== null) url.searchParams.set(k, String(v));
    const headers = { Authorization: `Bearer ${this.key}`, Accept: 'application/json', 'User-Agent': UA };
    let payload;
    if (json !== undefined) {
      headers['Content-Type'] = 'application/json';
      payload = JSON.stringify(json);
    }
    let res;
    for (let attempt = 0; ; attempt++) {
      await slot(this.key);
      try {
        res = await this.fetch(url, { method, headers, body: payload, redirect: 'error', signal: AbortSignal.timeout(timeout) });
      } catch (e) {
        if (attempt < 2 && method === 'GET') {
          await sleep(1500 * (attempt + 1));
          continue;
        }
        throw new PanelError(`ติดต่อ ${this.host} ไม่ได้ (${e.cause?.code ?? e.name ?? e.message})`, 0);
      }
      const busy = res.status === 429 || (method === 'GET' && (res.status === 502 || res.status === 503 || res.status === 504));
      if (busy && attempt < 3) {
        const wait = Number(res.headers.get('retry-after')) * 1000 || 2000 * (attempt + 1);
        await res.arrayBuffer().catch(() => {});
        await sleep(Math.min(wait, 15000));
        continue;
      }
      break;
    }
    const text = await res.text().catch(() => '');
    let body = null;
    try {
      body = text ? JSON.parse(text) : null;
    } catch {
      if (res.ok) throw new PanelError(`${this.host} ตอบกลับมาเป็นหน้าเว็บแทนข้อมูล (โดนหน้ากันบอทของเว็บ?)`, res.status);
    }
    if (!res.ok) {
      const error = body?.error ?? {};
      const fields = (error.errors ?? []).map((e) => [e.field, e.message].filter(Boolean).join(': ')).filter(Boolean);
      const detail = [error.message, ...fields].filter(Boolean).join(' · ') || (/<html/i.test(text) ? '' : short(text));
      if (missing && (res.status === 404 || /not.?found|does not exist|no such file/i.test(detail))) return null;
      throw explain(res.status, error.code, detail, error.action_url);
    }
    return body;
  }

  // Every server of the account. The list has no software or address, so each server's details are asked for too
  // (accounts have only a few servers).
  async servers() {
    const list = [];
    for (let offset = 0, page = 0; page < 10; page++) {
      const body = await this.request('GET', '/servers', { query: { limit: 100, offset } });
      const items = body?.data ?? [];
      list.push(...items);
      if (!body?.pagination?.has_more || !items.length) break;
      offset += items.length;
    }
    return Promise.all(list.slice(0, 20).map(async (s) => {
      try {
        return await this.server(s.id);
      } catch {
        return serverInfo(s);
      }
    }));
  }

  async server(id) {
    return serverInfo((await this.request('GET', `/servers/${enc(id)}`))?.data ?? {});
  }

  // { current_state: offline | starting | running | stopping, resources: { uptime, ... } }
  async resources(id) {
    const d = (await this.request('GET', `/servers/${enc(id)}/console/status`))?.data ?? {};
    return { current_state: normalState(d.status), node_ready: d.node_ready, resources: d.resources ?? null };
  }

  // { token, socket }: the console websocket of the server (the token lasts about 10 minutes)
  async socket(id) {
    const d = (await this.request('POST', `/servers/${enc(id)}/console/token`))?.data;
    if (!d?.token || !d?.socket) throw new PanelError('Falix ไม่ให้ที่อยู่คอนโซล (websocket)');
    return { token: d.token, socket: d.socket };
  }

  // { signal, state: applied | queued | transferring, queue: { position, length } | null }
  async power(id, signal) {
    return (await this.request('POST', `/servers/${enc(id)}/power`, { json: { signal } }))?.data ?? null;
  }

  command(id, command) {
    return this.request('POST', `/servers/${enc(id)}/commands`, { json: { command } });
  }

  // When a free server shuts itself down: { active, shutdown_at, type }
  async timer(id) {
    return (await this.request('GET', `/servers/${enc(id)}/console/timer`))?.data ?? null;
  }

  // ---- files: paths start at the server folder, like "/server.properties" ----

  async readFile(id, file) {
    const parts = [];
    let offset = 0;
    for (let i = 0; i < 64; i++) {
      const query = offset ? { path: file, offset, length: READ_MAX } : { path: file };
      const body = await this.request('GET', `/servers/${enc(id)}/files/content`, { query, missing: true });
      if (body === null) return null;
      parts.push(Buffer.from(String(body.data?.content ?? ''), 'utf8'));
      const w = body.data?.window;
      if (!w || !(Number(w.end) < Number(w.size)) || Number(w.end) <= offset) break;
      offset = Number(w.end);
    }
    return Buffer.concat(parts);
  }

  // Small text goes inline; anything big (or not text) goes up as an upload.
  async writeFile(id, file, data) {
    const buf = Buffer.isBuffer(data) ? data : Buffer.from(String(data ?? ''), 'utf8');
    if (buf.length > INLINE_MAX || !isUtf8(buf)) {
      return this.upload(id, path.posix.dirname(file), [{ name: path.posix.basename(file), data: buf }]);
    }
    const put = () => this.request('PUT', `/servers/${enc(id)}/files/content`, { json: { path: file, content: buf.toString('utf8') } });
    try {
      await put();
    } catch (e) {
      if (e.status !== 404 && e.status !== 400) throw e;
      await this.makeFolders(id, path.posix.dirname(file)); // its folder isn't there yet
      await put();
    }
  }

  async listFiles(id, directory) {
    const out = [];
    for (let offset = 0, page = 0; page < 50; page++) {
      const body = await this.request('GET', `/servers/${enc(id)}/files`, { query: { directory, limit: 100, offset }, missing: true });
      if (!body) return out;
      const items = body.data ?? [];
      for (const f of items) if (f?.name) out.push({ name: String(f.name), dir: Boolean(f.is_directory), size: Number(f.size) || 0 });
      if (!body.pagination?.has_more || !items.length) break;
      offset += items.length;
    }
    return out;
  }

  // Makes every folder of `dir` that isn't there (one already there is fine).
  async makeFolders(id, dir) {
    let parent = '/';
    for (const name of String(dir).split('/').filter(Boolean)) {
      await this.request('POST', `/servers/${enc(id)}/files/folder`, { json: { path: parent, name } }).catch(() => {});
      parent = join(parent, name);
    }
  }

  async rename(id, root, files) {
    for (const { from, to } of files) {
      const move = () => this.request('POST', `/servers/${enc(id)}/files/rename`, { json: { from: join(root, from), to: join(root, to) } });
      try {
        await move();
      } catch (e) {
        if (e.status !== 404 && e.status !== 400) throw e;
        await this.makeFolders(id, path.posix.dirname(join(root, to))); // the folder it goes into isn't there yet
        await move();
      }
    }
  }

  decompress(id, root, file) {
    return this.request('POST', `/servers/${enc(id)}/files/decompress`, { json: { path: join(root, file), directory: join(root, '') }, timeout: 180000 });
  }

  deleteFiles(id, root, files) {
    return this.request('POST', `/servers/${enc(id)}/files/delete`, { json: { paths: files.map((f) => join(root, f)) } });
  }

  // Uploads files into one folder of the server: Falix hands out a short-lived upload link on the machine that runs
  // the server, and the files go there directly.
  async upload(id, directory, files) {
    const dir = join(directory, '');
    if (dir !== '/') await this.makeFolders(id, dir);
    const link = (await this.request('POST', `/servers/${enc(id)}/files/upload`))?.data;
    if (!link?.url) throw new PanelError('Falix ไม่ให้ลิงก์อัปโหลดไฟล์');
    const target = new URL(link.url);
    target.searchParams.set('directory', dir);
    const form = new FormData();
    for (const { name, data } of files) form.append('files', new Blob([data]), name);
    let res;
    try {
      res = await this.fetch(target, { method: link.method === 'PUT' ? 'PUT' : 'POST', body: form, headers: { 'User-Agent': UA }, redirect: 'error', signal: AbortSignal.timeout(600000) });
    } catch (e) {
      throw new PanelError(`อัปโหลดไฟล์ไป ${target.host} ไม่ได้ (${e.cause?.code ?? e.name ?? e.message})`);
    }
    if (!res.ok) {
      const text = await res.text().catch(() => '');
      let detail = text;
      try {
        const data = JSON.parse(text);
        detail = data.error?.message ?? data.error ?? text;
      } catch {
        // plain text
      }
      throw new PanelError(res.status === 413 ? 'ไฟล์ใหญ่เกินที่ Falix ให้อัปโหลดต่อครั้ง' : `อัปโหลดไฟล์ไม่สำเร็จ (${res.status}) ${short(detail)}`, res.status, detail);
    }
    await res.arrayBuffer().catch(() => {});
  }
}
