// Reads config.env (KEY=VALUE lines, # starts a comment) into the settings the bot uses.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { FALIX_API, falixApiUrl } from './falix.js';
import { DEFAULT_PANEL, panelUrl } from './panel.js';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

// Where the server runs, as the messages name it.
export const HOST_LABEL = { local: 'เครื่องนี้', mc4: 'MC4', falix: 'Falix' };

const DEFAULTS = {
  DISCORD_TOKEN: '',
  LOBBY_NAME: 'นอกโซน',
  MOVE_FROM: 'zones',
  LOBBY_ON_LEAVE: 'true',
  MOVE_DELAY_MS: '1200',
  BDS_DIR: 'server',
  WEB_PORT: '8780',
  OPEN_BROWSER: 'true',
  AUTO_START: 'true',
  JOIN_FROM_DISCORD: 'everyone',
  SERVER_HOST: 'local', // local = server\ on this computer, mc4 = a server rented at MC4.in, falix = one at FalixNodes
  MC4_PANEL: DEFAULT_PANEL,
  MC4_API_KEY: '',
  MC4_SERVER: '',
  FALIX_API_KEY: '',
  FALIX_SERVER: '',
  FALIX_API: FALIX_API,
};

const bool = (value, fallback) => (/^(true|yes|1|on)$/i.test(value) ? true : /^(false|no|0|off)$/i.test(value) ? false : fallback);

function int(value, min, max, fallback) {
  const n = Number.parseInt(value, 10);
  return Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : fallback;
}

export function readEnvFile(file) {
  const values = {};
  if (!fs.existsSync(file)) return values;
  let text = fs.readFileSync(file, 'utf8');
  if (text.charCodeAt(0) === 0xfeff) text = text.slice(1); // Notepad may save with a BOM
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith('#')) continue;
    const eq = line.indexOf('=');
    if (eq < 1) continue;
    values[line.slice(0, eq).trim().toUpperCase()] = line.slice(eq + 1).trim().replace(/^(['"])(.*)\1$/, '$2');
  }
  return values;
}

export function loadConfig(file = path.join(ROOT, 'config.env')) {
  const v = { ...DEFAULTS, ...readEnvFile(file) };
  return {
    file,
    token: v.DISCORD_TOKEN.replace(/^Bot\s+/i, ''),
    lobbyName: v.LOBBY_NAME || DEFAULTS.LOBBY_NAME,
    moveFromAny: /^any$/i.test(v.MOVE_FROM),
    lobbyOnLeave: bool(v.LOBBY_ON_LEAVE, true),
    moveDelayMs: int(v.MOVE_DELAY_MS, 0, 10000, 1200),
    bdsDir: path.resolve(ROOT, v.BDS_DIR || DEFAULTS.BDS_DIR),
    dataDir: path.join(ROOT, 'data'),
    addonDir: path.join(ROOT, 'addon'),
    webPort: int(v.WEB_PORT, 1024, 65535, 8780),
    openBrowser: bool(v.OPEN_BROWSER, true),
    autoStart: bool(v.AUTO_START, true),
    joinFromDiscord: /^(everyone|admins|off)$/i.test(v.JOIN_FROM_DISCORD) ? v.JOIN_FROM_DISCORD.toLowerCase() : 'everyone',
    host: /^(mc4|falix)$/i.test(v.SERVER_HOST) ? v.SERVER_HOST.toLowerCase() : 'local',
    mc4: { panel: panelUrl(v.MC4_PANEL) ?? DEFAULT_PANEL, key: v.MC4_API_KEY, server: v.MC4_SERVER.replace(/[^A-Za-z0-9-]/g, '') },
    falix: { api: falixApiUrl(v.FALIX_API) ?? FALIX_API, key: v.FALIX_API_KEY, server: v.FALIX_SERVER.replace(/[^0-9]/g, '') },
  };
}

// Sets KEY=VALUE lines in config.env: a line that is there is replaced, a new one goes at the end. Every other line
// (the Discord token, comments, blank lines) stays exactly as it was. Written to a temporary file first, so a
// crash halfway can't leave config.env cut short.
export function saveEnvValues(file, values) {
  let text = fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : '';
  const bom = text.charCodeAt(0) === 0xfeff ? '﻿' : '';
  if (bom) text = text.slice(1);
  const eol = text.includes('\r\n') ? '\r\n' : '\n';
  const lines = text.length ? text.split(/\r?\n/) : [];
  for (const [key, raw] of Object.entries(values)) {
    const value = String(raw ?? '');
    if (!/^[A-Z0-9_]+$/.test(key) || /[\r\n]/.test(value)) throw new Error(`ค่า ${key} ใส่ใน config.env ไม่ได้`);
    const at = lines.findIndex((line) => {
      const t = line.trim();
      const eq = t.indexOf('=');
      return !t.startsWith('#') && eq > 0 && t.slice(0, eq).trim().toUpperCase() === key;
    });
    if (at >= 0) lines[at] = `${key}=${value}`;
    else if (lines.length && lines.at(-1) === '') lines.splice(lines.length - 1, 0, `${key}=${value}`);
    else lines.push(`${key}=${value}`);
  }
  const temp = file + '.tmp';
  fs.writeFileSync(temp, bom + lines.join(eol));
  fs.renameSync(temp, file);
}

// A short reason when the token can't be a bot token, or null when it looks fine.
export function tokenProblem(token) {
  if (!token) return 'ยังไม่ได้ใส่ DISCORD_TOKEN ในไฟล์ config.env';
  if (token.split('.').length !== 3) {
    return 'DISCORD_TOKEN ไม่ใช่ Bot Token (Bot Token มีจุดคั่น 2 จุด) อาจเผลอใส่ Client Secret หรือ Application ID — ไปที่หน้า Bot แล้วกด Reset Token';
  }
  return null;
}
