// Staff password lock. The password itself is never stored: .env keeps only its scrypt hash
// (ADMIN_PASSWORD_HASH, written by `npm run setup`). A staff member types the password in a Discord pop-up
// and stays unlocked for 24 hours (2.7.2; was 30 minutes). 5 wrong tries lock that person out for 15 minutes.
// The same file is used by the Guard Bot (utils/adminLock.js).
const crypto = require('crypto');
const { promisify } = require('util');

const scrypt = promisify(crypto.scrypt);
const ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789'; // no I O l 0 1
const N = 16384, R = 8, P = 1, KEYLEN = 32;
const HASH_RE = /^scrypt\$(\d+)\$(\d+)\$(\d+)\$([A-Za-z0-9+/]+={0,2})\$([A-Za-z0-9+/]+={0,2})$/;

// 6 groups of 4 (about 140 bits): easy to copy, impossible to guess
function generatePassword() {
  const groups = [];
  for (let g = 0; g < 6; g++) {
    let s = '';
    for (let i = 0; i < 4; i++) s += ALPHABET[crypto.randomInt(ALPHABET.length)];
    groups.push(s);
  }
  return groups.join('-');
}

async function hashPassword(password) {
  const salt = crypto.randomBytes(16);
  const hash = await scrypt(String(password), salt, KEYLEN, { N, r: R, p: P });
  return `scrypt$${N}$${R}$${P}$${salt.toString('base64')}$${hash.toString('base64')}`;
}

function isValidHash(stored) {
  const m = HASH_RE.exec(String(stored || '').trim());
  return !!m && Buffer.from(m[5], 'base64').length === KEYLEN && Number(m[1]) >= 16384;
}

async function verifyPassword(password, stored) {
  const m = HASH_RE.exec(String(stored || '').trim());
  if (!m || !password) return false;
  const want = Buffer.from(m[5], 'base64');
  const got = await scrypt(String(password), Buffer.from(m[4], 'base64'), want.length, { N: Number(m[1]), r: Number(m[2]), p: Number(m[3]) });
  return want.length === got.length && crypto.timingSafeEqual(want, got);
}

function createLock({ hash, unlockMs = 24 * 3600e3, maxTries = 5, lockoutMs = 15 * 60e3, now = Date.now }) {
  const people = new Map(); // userId -> { until, fails: [time], lockedUntil }
  const of = uid => {
    if (!people.has(uid)) people.set(uid, { until: 0, fails: [], lockedUntil: 0 });
    return people.get(uid);
  };

  function isUnlocked(uid) {
    const p = people.get(uid);
    return !!p && p.until > now();
  }

  async function tryUnlock(uid, password) {
    const p = of(uid);
    if (p.lockedUntil > now()) return { ok: false, left: 0, lockedForMs: p.lockedUntil - now() };
    if (await verifyPassword(password, hash)) {
      p.until = now() + unlockMs;
      p.fails = [];
      return { ok: true, left: maxTries, lockedForMs: 0 };
    }
    p.fails = p.fails.filter(t => now() - t < lockoutMs);
    p.fails.push(now());
    if (p.fails.length >= maxTries) {
      p.fails = [];
      p.until = 0;
      p.lockedUntil = now() + lockoutMs;
      return { ok: false, left: 0, lockedForMs: lockoutMs };
    }
    return { ok: false, left: maxTries - p.fails.length, lockedForMs: 0 };
  }

  function lockNow(uid) {
    const p = people.get(uid);
    if (p) p.until = 0;
  }

  return { isUnlocked, tryUnlock, lockNow, unlockMs, maxTries, lockoutMs };
}

// ---------- .env editing (used by the setup script) ----------
function envLines(text) {
  const lines = String(text || '').split(/\r?\n/);
  if (lines[lines.length - 1] === '') lines.pop();
  return lines;
}
const keyRe = key => new RegExp(`^\\s*${key}\\s*=`);

function envHas(text, key) {
  return envLines(text).some(l => keyRe(key).test(l) && l.slice(l.indexOf('=') + 1).trim() !== '');
}

// value of KEY ('' when the line is there but empty), or null when there is no such line; quotes are taken off
function envGet(text, key) {
  const line = envLines(text).find(l => keyRe(key).test(l));
  if (line === undefined) return null;
  return line.slice(line.indexOf('=') + 1).trim().replace(/^(["'])(.*)\1$/, '$2');
}

// sets KEY=value, replacing the line if KEY is there, otherwise adding it at the end; keeps \r\n files as \r\n
function upsertEnv(text, key, value) {
  const eol = String(text || '').includes('\r\n') ? '\r\n' : '\n';
  const lines = envLines(text);
  const i = lines.findIndex(l => keyRe(key).test(l));
  if (i >= 0) lines[i] = `${key}=${value}`;
  else lines.push(`${key}=${value}`);
  return lines.join(eol) + eol;
}

module.exports = { generatePassword, hashPassword, verifyPassword, isValidHash, createLock, envHas, envGet, upsertEnv };
