// Client for a game host's Pterodactyl panel (MC4.in runs one at https://panel.mc4.in) with an account API key from
// "Account → API Credentials": the account's servers, power, files, uploads, and the token for the console websocket.
// The key works like a password for the whole hosting account: it is only ever sent to the panel itself (over https),
// never logged and never shown on the web page.

const UA = 'Bedrock-Discord-VoiceZones/1.4';
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const enc = encodeURIComponent;
const short = (text, max = 200) => {
  const s = String(text ?? '').replace(/\s+/g, ' ').trim();
  return s.length > max ? s.slice(0, max) + '…' : s;
};

export class PanelError extends Error {
  constructor(message, status = 0, detail = '') {
    super(message);
    this.status = status;
    this.detail = detail;
  }
}

export const DEFAULT_PANEL = 'https://panel.mc4.in';

// Client API keys look like ptlc_ + 43 letters (older panels: 48 letters without the prefix).
export const looksLikeKey = (key) => /^[A-Za-z0-9_.-]{24,200}$/.test(String(key ?? '').trim());

// The panel's address as https://host (http only for a panel on this computer, which the tests use), or null.
export function panelUrl(raw) {
  let text = String(raw ?? '').trim();
  if (!text) return null;
  if (!/^[a-z]+:\/\//i.test(text)) text = 'https://' + text;
  try {
    const url = new URL(text);
    const local = ['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname);
    if (url.protocol !== 'https:' && !(local && url.protocol === 'http:')) return null;
    return url.origin;
  } catch {
    return null;
  }
}

function explain(status, detail, host) {
  const more = detail ? ` (${short(detail)})` : '';
  if (status === 401) return new PanelError('API key ใช้ไม่ได้ (ผิด ถูกลบ หรือหมดอายุ) — สร้างใหม่ที่ panel → Account → API Credentials', status, detail);
  if (status === 403) return new PanelError('API key นี้ไม่มีสิทธิ์ทำสิ่งนี้' + more, status, detail);
  if (status === 404) return new PanelError('ไม่พบ' + more, status, detail);
  if (status === 409) return new PanelError('เซิร์ฟยังไม่พร้อม: กำลังติดตั้ง ย้ายเครื่อง กู้ backup หรือถูกระงับอยู่' + more, status, detail);
  if (status === 429) return new PanelError('เรียก API ของ panel ถี่เกินไป รอสักครู่แล้วลองใหม่', status, detail);
  if (status === 502) return new PanelError('เครื่องที่รันเซิร์ฟของโฮสต์ไม่ตอบ หรือเซิร์ฟปิดอยู่' + more, status, detail);
  return new PanelError(`${host} ตอบ ${status}${more}`, status, detail);
}

// What the bot needs to know about one server of the account.
function serverInfo(a) {
  const allocations = (a.relationships?.allocations?.data ?? []).map((item) => item.attributes ?? {});
  const main = allocations.find((x) => x.is_default) ?? allocations[0] ?? null;
  const egg = String(a.relationships?.egg?.attributes?.name ?? '');
  const invocation = String(a.invocation ?? '');
  const host = main ? main.ip_alias || (main.ip && main.ip !== '0.0.0.0' ? main.ip : a.sftp_details?.ip) : null;
  return {
    id: String(a.identifier ?? ''),
    uuid: String(a.uuid ?? ''),
    name: String(a.name ?? a.identifier ?? ''),
    node: String(a.node ?? ''),
    egg,
    // Bedrock Dedicated Server runs Script API addons; PocketMine / Nukkit are other programs that don't
    bedrock: !/pocketmine|nukkit|geyser|java/i.test(egg) && (/bedrock|\bbds\b|\bmcbe/i.test(egg) || /bedrock_server/i.test(invocation)),
    address: host ? { host: String(host), port: Number(main.port) } : null,
    status: a.status ?? null, // installing | install_failed | suspended | restoring_backup | null
    suspended: Boolean(a.is_suspended),
    installing: Boolean(a.is_installing) || a.status === 'installing',
    memory: Number(a.limits?.memory) || null,
  };
}

export class Panel {
  constructor({ url = DEFAULT_PANEL, key, fetchImpl = globalThis.fetch } = {}) {
    this.url = panelUrl(url);
    if (!this.url) throw new PanelError('ที่อยู่ panel ไม่ถูกต้อง (ต้องเป็น https://...)');
    this.host = new URL(this.url).host;
    this.label = 'MC4';
    this.key = String(key ?? '').trim();
    this.fetch = fetchImpl;
  }

  async request(method, route, { query, json, body, type, raw = false, missing = false, timeout = 30000 } = {}) {
    if (!this.key) throw new PanelError('ยังไม่ได้ใส่ API key ของโฮสต์', 401);
    const url = new URL(this.url + '/api/client' + route);
    for (const [k, v] of Object.entries(query ?? {})) if (v !== undefined && v !== null) url.searchParams.set(k, String(v));
    const headers = { Authorization: `Bearer ${this.key}`, Accept: 'application/json', 'User-Agent': UA };
    let payload;
    if (json !== undefined) {
      headers['Content-Type'] = 'application/json';
      payload = JSON.stringify(json);
    } else if (body !== undefined) {
      headers['Content-Type'] = type ?? 'text/plain';
      payload = body;
    }
    let res;
    for (let attempt = 0; ; attempt++) {
      try {
        res = await this.fetch(url, { method, headers, body: payload, redirect: 'error', signal: AbortSignal.timeout(timeout) });
      } catch (e) {
        if (attempt < 2 && method === 'GET') {
          await sleep(1500 * (attempt + 1));
          continue;
        }
        throw new PanelError(`ติดต่อ ${this.host} ไม่ได้ (${e.cause?.code ?? e.name ?? e.message})`, 0);
      }
      const busy = res.status === 429 || (method === 'GET' && (res.status === 503 || res.status === 504));
      if (busy && attempt < 3) {
        const wait = Number(res.headers.get('retry-after')) * 1000 || 2000 * (attempt + 1);
        await res.arrayBuffer().catch(() => {});
        await sleep(Math.min(wait, 15000));
        continue;
      }
      break;
    }
    if (!res.ok) {
      const text = await res.text().catch(() => '');
      let detail = '';
      try {
        const data = JSON.parse(text);
        detail = (data.errors ?? []).map((e) => e.detail ?? e.code).filter(Boolean).join(' · ') || data.error || '';
      } catch {
        detail = /<html/i.test(text) ? '' : short(text);
      }
      if (missing && (res.status === 404 || /not.?found|does not exist|no such file/i.test(detail))) return null;
      throw explain(res.status, detail, this.host);
    }
    if (raw) return Buffer.from(await res.arrayBuffer());
    const text = await res.text();
    if (!text) return null;
    try {
      return JSON.parse(text);
    } catch {
      throw new PanelError(`${this.host} ตอบกลับมาเป็นหน้าเว็บแทนข้อมูล (ที่อยู่ panel ถูกไหม หรือโดนหน้ากันบอทของเว็บ)`, res.status);
    }
  }

  // Every server this key can use (its own and ones shared with it).
  async servers() {
    const list = [];
    let include = 'egg';
    for (let page = 1; page <= 10; page++) {
      let data;
      try {
        data = await this.request('GET', '', { query: { page, per_page: 50, include } });
      } catch (e) {
        if (include && e.status === 400) {
          include = undefined; // an older panel without egg details
          page--;
          continue;
        }
        throw e;
      }
      for (const item of data?.data ?? []) list.push(serverInfo(item.attributes ?? {}));
      if (page >= (data?.meta?.pagination?.total_pages ?? 1)) break;
    }
    return list;
  }

  async server(id) {
    let data;
    try {
      data = await this.request('GET', `/servers/${enc(id)}`, { query: { include: 'egg' } });
    } catch (e) {
      if (e.status !== 400) throw e;
      data = await this.request('GET', `/servers/${enc(id)}`);
    }
    return serverInfo(data?.attributes ?? {});
  }

  // { current_state: offline | starting | running | stopping, resources: { uptime, ... } }
  async resources(id) {
    return (await this.request('GET', `/servers/${enc(id)}/resources`))?.attributes ?? {};
  }

  // { token, socket }: the console websocket of the server (the token lasts about 10 minutes)
  async socket(id) {
    const data = (await this.request('GET', `/servers/${enc(id)}/websocket`))?.data;
    if (!data?.token || !data?.socket) throw new PanelError('panel ไม่ให้ที่อยู่คอนโซล (websocket)');
    return data;
  }

  power(id, signal) {
    return this.request('POST', `/servers/${enc(id)}/power`, { json: { signal } });
  }

  command(id, command) {
    return this.request('POST', `/servers/${enc(id)}/command`, { json: { command } });
  }

  // ---- files: paths start at the server folder, like "/server.properties" ----

  readFile(id, file) {
    return this.request('GET', `/servers/${enc(id)}/files/contents`, { query: { file }, raw: true, missing: true });
  }

  writeFile(id, file, data) {
    return this.request('POST', `/servers/${enc(id)}/files/write`, { query: { file }, body: data, type: 'text/plain' });
  }

  async listFiles(id, directory) {
    const data = await this.request('GET', `/servers/${enc(id)}/files/list`, { query: { directory }, missing: true });
    return (data?.data ?? []).map(({ attributes: a = {} }) => ({ name: String(a.name ?? ''), dir: a.is_file === false, size: Number(a.size) || 0 })).filter((f) => f.name);
  }

  rename(id, root, files) {
    return this.request('PUT', `/servers/${enc(id)}/files/rename`, { json: { root, files } });
  }

  decompress(id, root, file) {
    return this.request('POST', `/servers/${enc(id)}/files/decompress`, { json: { root, file }, timeout: 180000 });
  }

  deleteFiles(id, root, files) {
    return this.request('POST', `/servers/${enc(id)}/files/delete`, { json: { root, files } });
  }

  // Uploads files into one folder of the server: the panel hands out a one-time upload link on the machine that
  // runs the server, and the files go there directly.
  async upload(id, directory, files) {
    const link = (await this.request('GET', `/servers/${enc(id)}/files/upload`))?.attributes?.url;
    if (!link) throw new PanelError('panel ไม่ให้ลิงก์อัปโหลดไฟล์');
    const target = new URL(link);
    target.searchParams.set('directory', directory);
    const form = new FormData();
    for (const { name, data } of files) form.append('files', new Blob([data]), name);
    let res;
    try {
      res = await this.fetch(target, { method: 'POST', body: form, headers: { 'User-Agent': UA }, redirect: 'error', signal: AbortSignal.timeout(600000) });
    } catch (e) {
      throw new PanelError(`อัปโหลดไฟล์ไป ${target.host} ไม่ได้ (${e.cause?.code ?? e.name ?? e.message})`);
    }
    if (!res.ok) {
      const text = await res.text().catch(() => '');
      let detail = text;
      try {
        detail = JSON.parse(text).error ?? text;
      } catch {
        // plain text
      }
      throw new PanelError(res.status === 413 ? 'ไฟล์ใหญ่เกินที่โฮสต์ให้อัปโหลดต่อครั้ง' : `อัปโหลดไฟล์ไม่สำเร็จ (${res.status}) ${short(detail)}`, res.status, detail);
    }
    await res.arrayBuffer().catch(() => {});
  }
}
