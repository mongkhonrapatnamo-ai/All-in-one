/**
 * Zero-dependency dashboard: static files + Server-Sent Events for the live log,
 * plus a tiny action API the phone-shaped UI posts to.
 */
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const WEB_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../web');

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
};

export function startDashboard(sim, { port = 8123, host = '127.0.0.1' } = {}) {
  const clients = new Set();

  const broadcast = (event, data) => {
    const payload = `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
    for (const res of clients) {
      try { res.write(payload); } catch { clients.delete(res); }
    }
  };

  sim.logger.on('record', (rec) => broadcast('log', rec));
  sim.on('ui', (msg) => broadcast('ui', msg));
  sim.on('tick', (tick) => {
    if (tick % 10 === 0) broadcast('tick', { tick, ...sim.ctx.system.stats() });
  });

  const server = http.createServer(async (req, res) => {
    const url = new URL(req.url, `http://${req.headers.host}`);

    if (url.pathname === '/api/stream') {
      res.writeHead(200, {
        'Content-Type': 'text/event-stream',
        'Cache-Control': 'no-cache',
        Connection: 'keep-alive',
      });
      res.write(': connected\n\n');
      // Replay recent history so a late-opened tab is not empty.
      for (const rec of sim.logger.snapshot(200)) {
        res.write(`event: log\ndata: ${JSON.stringify(rec)}\n\n`);
      }
      res.write(`event: state\ndata: ${JSON.stringify(sim.snapshot())}\n\n`);
      clients.add(res);
      req.on('close', () => clients.delete(res));
      return;
    }

    if (url.pathname === '/api/state') return json(res, sim.snapshot());

    if (url.pathname === '/api/action' && req.method === 'POST') {
      let body = '';
      req.on('data', (c) => { body += c; if (body.length > 1e6) req.destroy(); });
      req.on('end', () => {
        let payload;
        try { payload = JSON.parse(body || '{}'); } catch { return json(res, { ok: false, error: 'JSON ไม่ถูกต้อง' }, 400); }
        try {
          const result = dispatch(sim, payload);
          broadcast('state', sim.snapshot());
          json(res, { ok: true, result: safe(result) });
        } catch (err) {
          sim.logger.error('dashboard', `action ${payload.type} ล้มเหลว: ${err.message}`);
          json(res, { ok: false, error: err.message }, 400);
        }
      });
      return;
    }

    // Static files
    const rel = url.pathname === '/' ? 'index.html' : url.pathname.replace(/^\//, '');
    const file = path.resolve(WEB_ROOT, rel);
    if (!file.startsWith(WEB_ROOT) || !fs.existsSync(file)) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      return res.end('ไม่พบไฟล์');
    }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(file)] ?? 'application/octet-stream' });
    fs.createReadStream(file).pipe(res);
  });

  return new Promise((resolve) => {
    server.listen(port, host, () => {
      const address = `http://${host}:${port}`;
      sim.logger.info('dashboard', `เปิดหน้าทดสอบที่ ${address}`);
      resolve({ server, address, close: () => { for (const c of clients) c.end(); server.close(); } });
    });
  });
}

function dispatch(sim, p) {
  switch (p.type) {
    case 'chat': return sim.chat(p.player, p.message);
    case 'command': return sim.runCommand(p.command, p.player);
    case 'scriptEvent': return sim.scriptEvent(p.id, p.message, p.player);
    case 'useItem': return sim.useItem(p.player, p.item);
    case 'useItemOnBlock': return sim.useItemOnBlock(p.player, p.location, { itemTypeId: p.item });
    case 'breakBlock': return sim.breakBlock(p.player, p.location);
    case 'placeBlock': return sim.placeBlock(p.player, p.location, p.block);
    case 'hitBlock': return sim.hitBlock(p.player, p.location);
    case 'attack': return sim.attackEntity(p.player, p.target, p.damage ?? 2);
    case 'interactEntity': return sim.interactEntity(p.player, p.target);
    case 'giveItem': return sim.giveItem(p.player, p.item, p.amount ?? 1);
    case 'setHeldItem': return sim.setHeldItem(p.player, p.item, p.amount ?? 1);
    case 'spawnEntity': return sim.spawnEntity(p.entity, p.location);
    case 'sneak': return sim.sneak(p.player, p.value);
    case 'move': return sim.move(p.player, p.location);
    case 'join': return sim.addPlayer({ name: p.player, gameMode: p.gameMode });
    case 'leave': return sim.removePlayer(p.player);
    case 'setGameMode': return sim.getPlayer(p.player)?.setGameMode(p.gameMode);
    case 'respondForm': return sim.respondForm(p.formId, { selection: p.selection, formValues: p.formValues, canceled: p.canceled });
    case 'pause': sim.stop(); return { running: false };
    case 'resume': sim.running = true; sim.startLoop(p.tps ?? 20); return { running: true };
    case 'step': sim.tick(); return { tick: sim.ctx.system.currentTick };
    default: throw new Error(`ไม่รู้จัก action "${p.type}"`);
  }
}

function json(res, data, status = 200) {
  const body = JSON.stringify(data);
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(body);
}

function safe(v) {
  try { JSON.stringify(v); return v; } catch { return String(v); }
}
