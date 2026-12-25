// A small WebSocket server side (RFC 6455) for the voice page: text messages (JSON) and binary messages (audio),
// ping / pong and close. No extensions, no compression. Node has a WebSocket client built in but no server.
import crypto from 'node:crypto';
import { EventEmitter } from 'node:events';

const GUID = '258EAFA5-E914-47DA-95CA-C5AB0DC85B11';

// Answers an HTTP upgrade request. Returns a WsConnection, or null when it isn't a WebSocket request (the socket is
// closed then).
export function acceptUpgrade(req, socket, { maxPayload = 256 * 1024 } = {}) {
  const key = req.headers['sec-websocket-key'];
  if (!key || String(req.headers.upgrade).toLowerCase() !== 'websocket' || req.headers['sec-websocket-version'] !== '13') {
    socket.end('HTTP/1.1 400 Bad Request\r\nConnection: close\r\nContent-Length: 0\r\n\r\n');
    return null;
  }
  const accept = crypto.createHash('sha1').update(key + GUID).digest('base64');
  socket.write(`HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: ${accept}\r\n\r\n`);
  socket.setNoDelay(true);
  return new WsConnection(socket, maxPayload);
}

export class WsConnection extends EventEmitter {
  constructor(socket, maxPayload) {
    super();
    this.socket = socket;
    this.maxPayload = maxPayload;
    this.buffer = Buffer.alloc(0);
    this.parts = null; // fragments of a message in progress: { binary, chunks, size }
    this.closed = false;
    this.alive = true;
    socket.on('data', (data) => this.onData(data));
    socket.on('close', () => this.finish());
    socket.on('error', () => this.finish());
  }

  // Bytes waiting to go out (a slow listener gets audio dropped instead of piling up).
  get bufferedAmount() {
    return this.socket.writableLength;
  }

  onData(data) {
    this.buffer = this.buffer.length ? Buffer.concat([this.buffer, data]) : data;
    for (;;) {
      const frame = this.parse();
      if (!frame) return;
      if (frame === 'bad') return this.close(1002, 'protocol error');
      if (frame === 'big') return this.close(1009, 'too big');
      this.onFrame(frame);
      if (this.closed) return;
    }
  }

  parse() {
    const buf = this.buffer;
    if (buf.length < 2) return null;
    const fin = Boolean(buf[0] & 0x80);
    const op = buf[0] & 0x0f;
    const masked = Boolean(buf[1] & 0x80);
    let len = buf[1] & 0x7f;
    let at = 2;
    if (len === 126) {
      if (buf.length < 4) return null;
      len = buf.readUInt16BE(2);
      at = 4;
    } else if (len === 127) {
      if (buf.length < 10) return null;
      const big = buf.readBigUInt64BE(2);
      if (big > BigInt(this.maxPayload)) return 'big';
      len = Number(big);
      at = 10;
    }
    if (!masked) return 'bad'; // browsers always mask what they send
    if (len > this.maxPayload) return 'big';
    if (buf.length < at + 4 + len) return null;
    const mask = buf.subarray(at, at + 4);
    const payload = Buffer.from(buf.subarray(at + 4, at + 4 + len));
    for (let i = 0; i < len; i++) payload[i] ^= mask[i & 3];
    this.buffer = buf.subarray(at + 4 + len);
    return { fin, op, payload };
  }

  onFrame({ fin, op, payload }) {
    if (op === 0x8) {
      const code = payload.length >= 2 ? payload.readUInt16BE(0) : 1000;
      return this.close(code === 1005 || code === 1006 ? 1000 : code);
    }
    if (op === 0x9) return this.frame(0xa, payload);
    if (op === 0xa) {
      this.alive = true;
      return;
    }
    if (op === 0x1 || op === 0x2) {
      if (this.parts) return this.close(1002, 'protocol error');
      if (fin) return this.deliver(op === 0x2, payload);
      this.parts = { binary: op === 0x2, chunks: [payload], size: payload.length };
      return;
    }
    if (op === 0x0) {
      if (!this.parts) return this.close(1002, 'protocol error');
      this.parts.chunks.push(payload);
      this.parts.size += payload.length;
      if (this.parts.size > this.maxPayload) return this.close(1009, 'too big');
      if (!fin) return;
      const { binary, chunks } = this.parts;
      this.parts = null;
      return this.deliver(binary, Buffer.concat(chunks));
    }
    this.close(1002, 'protocol error');
  }

  deliver(binary, data) {
    this.alive = true;
    this.emit('message', binary ? data : data.toString('utf8'), binary);
  }

  frame(op, payload) {
    if (this.closed || this.socket.destroyed) return;
    const len = payload.length;
    let head;
    if (len < 126) head = Buffer.from([0x80 | op, len]);
    else if (len < 65536) {
      head = Buffer.alloc(4);
      head[0] = 0x80 | op;
      head[1] = 126;
      head.writeUInt16BE(len, 2);
    } else {
      head = Buffer.alloc(10);
      head[0] = 0x80 | op;
      head[1] = 127;
      head.writeBigUInt64BE(BigInt(len), 2);
    }
    this.socket.write(Buffer.concat([head, payload]));
  }

  send(data) {
    if (Buffer.isBuffer(data) || data instanceof Uint8Array) this.frame(0x2, Buffer.from(data));
    else this.frame(0x1, Buffer.from(String(data), 'utf8'));
  }

  sendJson(value) {
    this.send(JSON.stringify(value));
  }

  ping() {
    this.frame(0x9, Buffer.alloc(0));
  }

  close(code = 1000, reason = '') {
    if (this.closed) return;
    const body = Buffer.alloc(2 + Buffer.byteLength(reason));
    body.writeUInt16BE(code, 0);
    body.write(reason, 2);
    this.frame(0x8, body);
    this.closed = true;
    this.socket.end();
    setTimeout(() => this.socket.destroy(), 1000).unref();
    this.emit('close', code);
  }

  finish() {
    if (this.closed) return;
    this.closed = true;
    this.socket.destroy();
    this.emit('close', 1006);
  }
}
