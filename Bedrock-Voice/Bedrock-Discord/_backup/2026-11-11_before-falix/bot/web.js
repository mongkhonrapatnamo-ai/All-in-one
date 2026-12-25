// The control page at http://127.0.0.1:PORT — server on / off / restart, console, allowlist, players, addons, and
// where the server runs (this computer or MC4.in).
// It listens on 127.0.0.1 only, so only this computer can open it. Websites open in the same browser can't use it:
// every API call needs a custom header (a cross-site request with one is stopped by the browser, as this server
// sends no CORS headers), the Host header must be this address (blocks DNS rebinding), and the page can't be framed.
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { Panel, looksLikeKey, panelUrl } from './panel.js';

const PAGE = path.join(path.dirname(fileURLToPath(import.meta.url)), 'web', 'index.html');
const MAX_UPLOAD = 300 * 1024 * 1024;
const MAX_JSON = 64 * 1024;

function readBody(req, limit) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    req.on('data', (chunk) => {
      size += chunk.length;
      if (size > limit) {
        reject(new Error(`ไฟล์ใหญ่เกิน ${Math.round(limit / 1024 / 1024)} MB`));
        req.destroy();
      } else chunks.push(chunk);
    });
    req.on('end', () => resolve(Buffer.concat(chunks)));
    req.on('error', reject);
  });
}

const headers = { 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer' };

function send(res, status, data) {
  res.writeHead(status, { ...headers, 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(data));
}

function sendPage(res, status, html) {
  res.writeHead(status, {
    ...headers,
    'Content-Type': 'text/html; charset=utf-8',
    'X-Frame-Options': 'DENY',
    'Content-Security-Policy': "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'",
  });
  res.end(html);
}

// The servers an MC4 key can use, for the page (nothing secret in it).
async function hostServers({ key, panel, fetchImpl }) {
  if (!looksLikeKey(key)) throw new Error('API key ดูไม่ถูกต้อง — คัดลอกมาทั้งหมด (ขึ้นต้นด้วย ptlc_) จากหน้า API Credentials');
  const list = await new Panel({ url: panel, key, fetchImpl }).servers();
  return list.map(({ id, name, egg, bedrock, address, status, suspended, installing, memory }) => ({ id, name, egg, bedrock, address, status, suspended, installing, memory }));
}

// getApp() gives the running app (main.js makes a new one after switching where the server runs), getConfig() the
// settings, onSwitch(change) switches: { host: 'mc4', panel, key, server } or { host: 'local' } or { forget: true }.
export function startWeb({ app, getApp = () => app, getConfig, config, log, port = 8780, onQuit = () => {}, onSwitch = null, fetchImpl }) {
  const settings = () => getConfig?.() ?? config;
  let actual = port;
  const hostOk = (host) => host === `127.0.0.1:${actual}` || host === `localhost:${actual}`; // blocks DNS rebinding
  const json = async (req) => {
    const text = (await readBody(req, MAX_JSON)).toString('utf8');
    return text ? JSON.parse(text) : {};
  };

  async function handle(req, res) {
    if (!hostOk(req.headers.host)) return send(res, 403, { error: 'forbidden' });
    const url = new URL(req.url, `http://${req.headers.host}`);
    if (req.method === 'GET' && url.pathname === '/') return sendPage(res, 200, fs.readFileSync(PAGE, 'utf8'));
    if (!url.pathname.startsWith('/api/')) return send(res, 404, { error: 'ไม่พบหน้านี้' });
    if (req.headers['x-vz'] !== '1') return send(res, 401, { error: 'ใช้ได้จากหน้าควบคุมเท่านั้น' });
    const route = `${req.method} ${url.pathname}`;
    const current = getApp();
    const log = (tag, text) => current.say(tag, text);

    if (route === 'GET /api/state') return send(res, 200, current.snapshot(Number(url.searchParams.get('since')) || 0));
    if (route === 'GET /api/addons') return send(res, 200, await current.addons());
    if (route === 'POST /api/server') {
      const { action } = await json(req);
      if (action === 'start') return send(res, 200, await current.startServer());
      if (action === 'stop' || action === 'restart') {
        if (current.state === 'stopped' && action === 'stop') return send(res, 200, { ok: false, message: 'เซิร์ฟปิดอยู่แล้ว' });
        (action === 'stop' ? current.stopServer() : current.restartServer()).catch((e) => log('ผิดพลาด', e.message));
        return send(res, 200, { ok: true });
      }
      return send(res, 400, { error: 'ไม่รู้จักคำสั่งนี้' });
    }
    if (route === 'POST /api/command') return send(res, 200, current.command((await json(req)).command));
    if (route === 'POST /api/allowlist') {
      const { action, name } = await json(req);
      if (action === 'on' || action === 'off') return send(res, 200, await current.setAllowlistOn(action === 'on'));
      return send(res, 200, await current.allow(name, action !== 'remove'));
    }
    if (route === 'POST /api/op') return send(res, 200, current.op((await json(req)).name));
    if (route === 'POST /api/firewall') return send(res, 200, { firewall: await current.checkFirewall() });
    if (route === 'POST /api/addons/upload') {
      const fileName = decodeURIComponent(String(req.headers['x-file-name'] ?? 'addon'));
      return send(res, 200, await current.uploadAddon(await readBody(req, MAX_UPLOAD), fileName));
    }
    if (route === 'POST /api/addons/toggle') {
      const { uuid, enabled } = await json(req);
      return send(res, 200, await current.toggleAddon(String(uuid), Boolean(enabled)));
    }

    // ---- where the server runs ----
    if (route === 'GET /api/host') {
      const c = settings();
      return send(res, 200, { host: c.host, panel: c.mc4?.panel ?? null, server: c.mc4?.server || null, keySaved: Boolean(c.mc4?.key) });
    }
    if (route === 'POST /api/host/check') {
      const body = await json(req);
      const c = settings();
      const key = body.useSaved ? c.mc4?.key : String(body.key ?? '').trim();
      const panel = panelUrl(body.panel) ?? c.mc4?.panel;
      return send(res, 200, { panel, servers: await hostServers({ key, panel, fetchImpl }) });
    }
    if (route === 'POST /api/host/use') {
      if (!onSwitch) return send(res, 400, { error: 'สลับเซิร์ฟจากหน้านี้ไม่ได้' });
      const body = await json(req);
      const c = settings();
      const key = body.useSaved ? c.mc4?.key : String(body.key ?? '').trim();
      const panel = panelUrl(body.panel) ?? c.mc4?.panel;
      const chosen = (await hostServers({ key, panel, fetchImpl })).find((s) => s.id === String(body.server ?? ''));
      if (!chosen) return send(res, 400, { error: 'ไม่พบเซิร์ฟนี้ในบัญชีของ key นี้' });
      send(res, 200, { ok: true, name: chosen.name });
      setTimeout(() => onSwitch({ host: 'mc4', panel, key, server: chosen.id }).catch((e) => getApp().say('ผิดพลาด', `สลับไปใช้เซิร์ฟบน MC4 ไม่สำเร็จ: ${e.message}`)), 50);
      return;
    }
    if (route === 'POST /api/host/local' || route === 'POST /api/host/forget') {
      if (!onSwitch) return send(res, 400, { error: 'สลับเซิร์ฟจากหน้านี้ไม่ได้' });
      send(res, 200, { ok: true });
      const change = route.endsWith('forget') ? { host: 'local', forget: true } : { host: 'local' };
      setTimeout(() => onSwitch(change).catch((e) => getApp().say('ผิดพลาด', `สลับกลับมาใช้เซิร์ฟในเครื่องไม่สำเร็จ: ${e.message}`)), 50);
      return;
    }

    if (route === 'POST /api/quit') {
      send(res, 200, { ok: true });
      setTimeout(onQuit, 100);
      return;
    }
    return send(res, 404, { error: 'ไม่พบคำสั่งนี้' });
  }

  const server = http.createServer((req, res) => {
    handle(req, res).catch((e) => {
      if (!res.headersSent) send(res, e instanceof SyntaxError ? 400 : 500, { error: e.message });
    });
  });

  // The first free port from `port` up.
  const listen = () =>
    new Promise((resolve, reject) => {
      const tryPort = (p) => {
        server.once('error', (e) => (e.code === 'EADDRINUSE' && p < port + 10 ? tryPort(p + 1) : reject(e)));
        server.listen(p, '127.0.0.1', () => {
          actual = server.address().port;
          resolve(actual);
        });
      };
      tryPort(port);
    });

  return {
    ready: listen().then((p) => ({ port: p, url: `http://127.0.0.1:${p}` })),
    close: () => server.close(),
  };
}
