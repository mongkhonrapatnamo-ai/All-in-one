// Reads config.env (KEY=VALUE lines, # starts a comment) into the settings Bedrock-Web uses.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const DEFAULTS = {
  BDS_DIR: 'server',
  WEB_PORT: '8790',
  HTTPS_PORT: '8791',
  RANGE: '48',
  ROOMS: 'true',
  TAILSCALE_HTTPS: 'true',
  POS_EVERY: '4',
  ALLOW_FROM_WEB: 'true',
};

const bool = (value, fallback) => (/^(true|yes|1|on)$/i.test(value) ? true : /^(false|no|0|off)$/i.test(value) ? false : fallback);
const int = (value, min, max, fallback) => {
  const n = Number.parseInt(value, 10);
  return Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : fallback;
};

export function readEnvFile(file) {
  const values = {};
  if (!fs.existsSync(file)) return values;
  let text = fs.readFileSync(file, 'utf8');
  if (text.charCodeAt(0) === 0xfeff) text = text.slice(1);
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
    bdsDir: path.resolve(ROOT, v.BDS_DIR || DEFAULTS.BDS_DIR),
    dataDir: path.join(ROOT, 'data'),
    addonDir: path.join(ROOT, 'addon'),
    webPort: int(v.WEB_PORT, 1024, 65535, 8790),
    httpsPort: int(v.HTTPS_PORT, 1024, 65535, 8791),
    range: int(v.RANGE, 4, 256, 48),
    rooms: bool(v.ROOMS, true),
    tailscaleHttps: bool(v.TAILSCALE_HTTPS, true),
    posEvery: int(v.POS_EVERY, 1, 40, 4),
    allowFromWeb: bool(v.ALLOW_FROM_WEB, true),
  };
}
