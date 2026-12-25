// Reads config.env (KEY=VALUE lines, # starts a comment) into the settings the bot uses.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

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
  };
}

// A short reason when the token can't be a bot token, or null when it looks fine.
export function tokenProblem(token) {
  if (!token) return 'ยังไม่ได้ใส่ DISCORD_TOKEN ในไฟล์ config.env';
  if (token.split('.').length !== 3) {
    return 'DISCORD_TOKEN ไม่ใช่ Bot Token (Bot Token มีจุดคั่น 2 จุด) อาจเผลอใส่ Client Secret หรือ Application ID — ไปที่หน้า Bot แล้วกด Reset Token';
  }
  return null;
}
