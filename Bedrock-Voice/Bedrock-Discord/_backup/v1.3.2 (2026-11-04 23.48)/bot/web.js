// The control page at http://127.0.0.1:PORT — server on / off / restart, console, allowlist, players, addons.
// It listens on 127.0.0.1 only, so only this computer can open it. Websites open in the same browser can't use it:
// every API call needs a custom header (a cross-site request with one is stopped by the browser, as this server
// sends no CORS headers), the Host header must be this address (blocks DNS rebinding), and the page can't be framed.
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { installAddon, listAddons, setAddonEnabled } from './addons.js';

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

export function startWeb({ app, config, log, port = 8780, onQuit = () => {} }) {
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

    if (route === 'GET /api/state') return send(res, 200, app.snapshot(Number(url.searchParams.get('since')) || 0));
    if (route === 'GET /api/addons') return send(res, 200, listAddons(config.bdsDir));
    if (route === 'POST /api/server') {
      const { action } = await json(req);
      if (action === 'start') return send(res, 200, app.startServer());
      if (action === 'stop' || action === 'restart') {
        if (app.state === 'stopped' && action === 'stop') return send(res, 200, { ok: false, message: 'เซิร์ฟปิดอยู่แล้ว' });
        (action === 'stop' ? app.stopServer() : app.restartServer()).catch((e) => log('ผิดพลาด', e.message));
        return send(res, 200, { ok: true });
      }
      return send(res, 400, { error: 'ไม่รู้จักคำสั่งนี้' });
    }
    if (route === 'POST /api/command') return send(res, 200, app.command((await json(req)).command));
    if (route === 'POST /api/allowlist') {
      const { action, name } = await json(req);
      return send(res, 200, app.allow(name, action !== 'remove'));
    }
    if (route === 'POST /api/op') return send(res, 200, app.op((await json(req)).name));
    if (route === 'POST /api/firewall') return send(res, 200, { firewall: await app.checkFirewall() });
    if (route === 'POST /api/addons/upload') {
      const fileName = decodeURIComponent(String(req.headers['x-file-name'] ?? 'addon'));
      const result = installAddon({ bdsDir: config.bdsDir, buffer: await readBody(req, MAX_UPLOAD), fileName });
      if (result.installed.length) {
        app.markRestartNeeded();
        log('เกม', `ติดตั้งแอดออนจาก ${fileName}: ${result.installed.map((p) => `${p.name} (${p.kind === 'behavior' ? 'BP' : 'RP'} ${p.version})`).join(', ')}`);
      }
      return send(res, 200, result);
    }
    if (route === 'POST /api/addons/toggle') {
      const { uuid, enabled } = await json(req);
      const pack = setAddonEnabled(config.bdsDir, String(uuid), Boolean(enabled));
      app.markRestartNeeded();
      log('เกม', `${enabled ? 'เปิด' : 'ปิด'}แอดออน ${pack.name} ในโลก`);
      return send(res, 200, pack);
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
