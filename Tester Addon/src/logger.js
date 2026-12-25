/**
 * Central log bus. Everything the simulator observes (script console output, chat,
 * commands, events, errors) flows through here so the CLI, the JSONL file sink and
 * the web dashboard all see the same stream.
 */
import { EventEmitter } from 'node:events';
import fs from 'node:fs';
import path from 'node:path';

export const LEVEL_ORDER = {
  trace: 5,
  debug: 10,
  event: 15,
  cmd: 15,
  chat: 18,
  info: 20,
  warn: 30,
  error: 40,
};

const COLOR = {
  trace: '\x1b[90m',
  debug: '\x1b[90m',
  event: '\x1b[36m',
  cmd: '\x1b[35m',
  chat: '\x1b[32m',
  info: '\x1b[37m',
  warn: '\x1b[33m',
  error: '\x1b[31m',
};
const RESET = '\x1b[0m';
const DIM = '\x1b[2m';

const LABEL = {
  trace: 'TRACE',
  debug: 'DEBUG',
  event: 'EVENT',
  cmd: 'CMD  ',
  chat: 'CHAT ',
  info: 'INFO ',
  warn: 'WARN ',
  error: 'ERROR',
};

let seq = 0;

export class Logger extends EventEmitter {
  constructor({ level = 'debug', color = true, quiet = false, bufferSize = 5000 } = {}) {
    super();
    this.setMaxListeners(0);
    this.minLevel = LEVEL_ORDER[level] ?? 10;
    this.color = color && process.stdout.isTTY !== false;
    this.quiet = quiet;
    this.bufferSize = bufferSize;
    this.records = [];
    this.tick = 0;
    this.counts = { warn: 0, error: 0 };
    this._stream = null;
  }

  setTick(tick) { this.tick = tick; }

  /** Mirrors every record into a JSONL file for later inspection. */
  attachFile(file) {
    fs.mkdirSync(path.dirname(file), { recursive: true });
    this._stream = fs.createWriteStream(file, { flags: 'w' });
    this.logFile = file;
    return file;
  }

  close() {
    if (this._stream) { this._stream.end(); this._stream = null; }
  }

  log(level, source, message, data) {
    const rec = {
      id: ++seq,
      time: Date.now(),
      tick: this.tick,
      level,
      source: source || 'sim',
      message: typeof message === 'string' ? message : formatValue(message),
      data: data ?? undefined,
    };
    if (level === 'warn') this.counts.warn++;
    if (level === 'error') this.counts.error++;

    this.records.push(rec);
    if (this.records.length > this.bufferSize) this.records.splice(0, this.records.length - this.bufferSize);

    if (this._stream) this._stream.write(JSON.stringify(rec) + '\n');
    this.emit('record', rec);

    // Everything goes to stdout so ordering stays intact; the JSONL sink keeps levels.
    if (!this.quiet && (LEVEL_ORDER[level] ?? 20) >= this.minLevel) {
      process.stdout.write(this.format(rec) + '\n');
    }
    return rec;
  }

  format(rec) {
    const tick = String(rec.tick).padStart(5, ' ');
    const label = LABEL[rec.level] ?? rec.level.toUpperCase();
    if (!this.color) return `[t${tick}] ${label} [${rec.source}] ${rec.message}`;
    const c = COLOR[rec.level] ?? '';
    return `${DIM}[t${tick}]${RESET} ${c}${label}${RESET} ${DIM}[${rec.source}]${RESET} ${c}${rec.message}${RESET}`;
  }

  trace(src, m, d) { return this.log('trace', src, m, d); }
  debug(src, m, d) { return this.log('debug', src, m, d); }
  info(src, m, d) { return this.log('info', src, m, d); }
  warn(src, m, d) { return this.log('warn', src, m, d); }
  error(src, m, d) { return this.log('error', src, m, d); }
  chat(src, m, d) { return this.log('chat', src, m, d); }
  event(src, m, d) { return this.log('event', src, m, d); }
  cmd(src, m, d) { return this.log('cmd', src, m, d); }

  /** Logs a thrown value the way a player would see it in the content log. */
  exception(source, err, context) {
    const head = context ? `${context}: ` : '';
    if (err && err.stack) {
      const [first, ...rest] = String(err.stack).split('\n');
      this.error(source, head + first, { stack: rest.map((l) => l.trim()) });
      for (const line of rest.slice(0, 8)) this.log('trace', source, '  ' + line.trim());
    } else {
      this.error(source, head + formatValue(err));
    }
  }

  snapshot(limit = 500) {
    return this.records.slice(-limit);
  }
}

export function formatValue(v, depth = 0) {
  if (typeof v === 'string') return v;
  if (v === null) return 'null';
  if (v === undefined) return 'undefined';
  if (typeof v === 'bigint') return `${v}n`;
  if (typeof v === 'function') return `[Function ${v.name || 'anonymous'}]`;
  if (typeof v !== 'object') return String(v);
  if (v instanceof Error) return v.stack || `${v.name}: ${v.message}`;
  if (depth > 3) return '[Object]';
  try {
    if (Array.isArray(v)) return '[' + v.map((x) => formatValue(x, depth + 1)).join(', ') + ']';
    const name = v.constructor && v.constructor.name;
    const body = Object.entries(v)
      .slice(0, 20)
      .map(([k, val]) => `${k}: ${formatValue(val, depth + 1)}`)
      .join(', ');
    return (name && name !== 'Object' ? name + ' ' : '') + '{ ' + body + ' }';
  } catch {
    return String(v);
  }
}
