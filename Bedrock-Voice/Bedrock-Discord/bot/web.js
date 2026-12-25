// The control page at http://127.0.0.1:PORT — server on / off / restart, console, allowlist, players, addons, and
// where the server runs (this computer, FalixNodes or MC4.in).
// It listens on 127.0.0.1 only, so only this computer can open it. Websites open in the same browser can't use it:
// every API call needs a custom header (a cross-site request with one is stopped by the browser, as this server
// sends no CORS headers), the Host header must be this address (blocks DNS rebinding), and the page can't be framed.
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { Falix, looksLikeFalixKey } from './falix.js';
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

// The servers a host's key can use, for the page (nothing secret in it). host: mc4 | falix
async function hostServers({ host, key, panel, api, fetchImpl }) {
  let list;
  if (host === 'falix') {
    if (!looksLikeFalixKey(key)) throw new Error('API key ดูไม่ถูกต้อง — คัดลอกมาทั้งหมด (ขึ้นต้นด้วย flx_) จากหน้า API Keys ของ Falix');
    list = await new Falix({ api, key, fetchImpl }).servers();
  } else {
    if (!looksLikeKey(key)) throw new Error('API key ดูไม่ถูกต้อง — คัดลอกมาทั้งหมด (ขึ้นต้นด้วย ptlc_) จากหน้า API Credentials');
    list = await new Panel({ url: panel, key, fetchImpl }).servers();
  }
  return list.map(({ id, name, egg, bedrock, preview = false, address, status, suspended, installing, memory }) => ({ id, name, egg, bedrock, preview, address, status, suspended, installing, memory }));
}

// getApp() gives the running app (main.js makes a new one after switching where the server runs), getConfig() the
// settings, onSwitch(change) switches: { host: 'mc4', panel, key, server }, { host: 'falix', key, server },
// { host: 'local' }, or forgets a saved key: { host, forget: 'mc4' | 'falix' }.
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
      return send(res, 200, {
        host: c.host,
        mc4: { panel: c.mc4?.panel ?? null, server: c.mc4?.server || null, keySaved: Boolean(c.mc4?.key) },
        falix: { server: c.falix?.server || null, keySaved: Boolean(c.falix?.key) },
      });
    }
    // which host a request is about, and the key to use: typed on the page, or the one saved in config.env
    const which = (body) => (body.host === 'falix' ? 'falix' : 'mc4');
    const auth = (body) => {
      const c = settings();
      const host = which(body);
      return {
        host,
        key: body.useSaved ? c[host]?.key : String(body.key ?? '').trim(),
        panel: host === 'mc4' ? panelUrl(body.panel) ?? c.mc4?.panel : null,
        api: c.falix?.api,
        fetchImpl,
      };
    };
    if (route === 'POST /api/host/check') {
      const a = auth(await json(req));
      return send(res, 200, { host: a.host, panel: a.panel, servers: await hostServers(a) });
    }
    if (route === 'POST /api/host/use') {
      if (!onSwitch) return send(res, 400, { error: 'สลับเซิร์ฟจากหน้านี้ไม่ได้' });
      const body = await json(req);
      const a = auth(body);
      const chosen = (await hostServers(a)).find((s) => s.id === String(body.server ?? ''));
      if (!chosen) return send(res, 400, { error: 'ไม่พบเซิร์ฟนี้ในบัญชีของ key นี้' });
      send(res, 200, { ok: true, name: chosen.name });
      const change = a.host === 'falix' ? { host: 'falix', key: a.key, server: chosen.id } : { host: 'mc4', panel: a.panel, key: a.key, server: chosen.id };
      setTimeout(() => onSwitch(change).catch((e) => getApp().say('ผิดพลาด', `สลับไปใช้เซิร์ฟบน ${a.host === 'falix' ? 'Falix' : 'MC4'} ไม่สำเร็จ: ${e.message}`)), 50);
      return;
    }
    if (route === 'POST /api/host/local') {
      if (!onSwitch) return send(res, 400, { error: 'สลับเซิร์ฟจากหน้านี้ไม่ได้' });
      send(res, 200, { ok: true });
      setTimeout(() => onSwitch({ host: 'local' }).catch((e) => getApp().say('ผิดพลาด', `สลับกลับมาใช้เซิร์ฟในเครื่องไม่สำเร็จ: ${e.message}`)), 50);
      return;
    }
    if (route === 'POST /api/host/forget') {
      if (!onSwitch) return send(res, 400, { error: 'สลับเซิร์ฟจากหน้านี้ไม่ได้' });
      const body = await json(req);
      const c = settings();
      const forget = body.host === 'falix' || body.host === 'mc4' ? body.host : c.host !== 'local' ? c.host : 'mc4';
      send(res, 200, { ok: true });
      // forgetting the key of the server in use goes back to this computer
      const change = { host: c.host === forget ? 'local' : c.host, forget };
      setTimeout(() => onSwitch(change).catch((e) => getApp().say('ผิดพลาด', `ลบ key ไม่สำเร็จ: ${e.message}`)), 50);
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
