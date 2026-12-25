// The voice page: plain http on WEB_PORT (the microphone works there only on this computer, as 127.0.0.1) and https
// on HTTPS_PORT with this computer's Tailscale certificate (for friends: browsers allow the microphone only on https).
// Both serve the same page and the same /ws voice connection.
import fs from 'node:fs';
import http from 'node:http';
import https from 'node:https';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { acceptUpgrade } from './ws.js';

const WEB = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'web');
const FILES = {
  '/': ['index.html', 'text/html; charset=utf-8'],
  '/client.js': ['client.js', 'text/javascript; charset=utf-8'],
  '/worklet.js': ['worklet.js', 'text/javascript; charset=utf-8'],
};
const HEADERS = {
  'Cache-Control': 'no-store',
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'no-referrer',
  'X-Frame-Options': 'DENY',
  'Permissions-Policy': 'microphone=(self), camera=()',
  'Content-Security-Policy': "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self' ws: wss:; img-src 'self' data:; media-src 'self' blob:; worker-src 'self' blob:; frame-ancestors 'none'",
};

function handler(info) {
  return (req, res) => {
    const url = new URL(req.url, 'http://x');
    if (req.method === 'GET' && url.pathname === '/api/info') {
      res.writeHead(200, { ...HEADERS, 'Content-Type': 'application/json; charset=utf-8' });
      return res.end(JSON.stringify(info()));
    }
    const file = req.method === 'GET' ? FILES[url.pathname] : null;
    if (!file) {
      res.writeHead(404, { ...HEADERS, 'Content-Type': 'text/plain; charset=utf-8' });
      return res.end('ไม่พบหน้านี้');
    }
    res.writeHead(200, { ...HEADERS, 'Content-Type': file[1] });
    res.end(fs.readFileSync(path.join(WEB, file[0])));
  };
}

const listen = (server, port, host) =>
  new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(port, host, () => resolve(server.address().port));
  });

// info() -> what /api/info answers (the https address for other devices) · onSocket(ws, { address })
export async function startWeb({ port = 8790, httpsPort = 8791, host = '0.0.0.0', tls = null, info, onSocket }) {
  const servers = [];
  const upgrade = (req, socket) => {
    if (new URL(req.url, 'http://x').pathname !== '/ws') return socket.destroy();
    const ws = acceptUpgrade(req, socket);
    if (ws) onSocket(ws, { address: String(req.socket.remoteAddress ?? '').replace(/^::ffff:/, '') });
  };
  const plain = http.createServer(handler(info));
  plain.on('upgrade', upgrade);
  servers.push(plain);
  const ports = { http: await listen(plain, port, host), https: null };
  if (tls) {
    const secure = https.createServer({ key: tls.key, cert: tls.cert }, handler(info));
    secure.on('upgrade', upgrade);
    servers.push(secure);
    ports.https = await listen(secure, httpsPort, host);
  }
  return { ports, close: () => servers.forEach((s) => s.close()) };
}
