// Seals the shop data and its backups with AES-256-GCM.
// The key is DATA_KEY in .env (base64 of 32 random bytes, made by `npm run setup`).
// Without that key the sealed files cannot be read, so keep a copy of .env somewhere safe.
const crypto = require('crypto');

const AAD = Buffer.from('moonveil:v1');

function newKey() {
  return crypto.randomBytes(32).toString('base64');
}

function keyFromEnv() {
  const raw = String(process.env.DATA_KEY || '').trim();
  if (!raw) throw new Error('DATA_KEY_MISSING');
  const key = Buffer.from(raw, 'base64');
  if (key.length !== 32) throw new Error('DATA_KEY_BAD');
  return key;
}

function seal(text, key = keyFromEnv()) {
  const iv = crypto.randomBytes(12);
  const c = crypto.createCipheriv('aes-256-gcm', key, iv);
  c.setAAD(AAD);
  const data = Buffer.concat([c.update(String(text), 'utf8'), c.final()]);
  return JSON.stringify({
    moonveil: 'sealed', v: 1,
    iv: iv.toString('base64'), tag: c.getAuthTag().toString('base64'), data: data.toString('base64')
  });
}

function envelope(text) {
  try {
    const j = JSON.parse(text);
    return j && j.moonveil === 'sealed' && j.v === 1 && j.iv && j.tag && typeof j.data === 'string' ? j : null;
  } catch {
    return null;
  }
}

function isSealed(text) {
  return envelope(text) !== null;
}

function open(text, key = keyFromEnv()) {
  const j = envelope(text);
  if (!j) throw new Error('NOT_SEALED');
  try {
    const d = crypto.createDecipheriv('aes-256-gcm', key, Buffer.from(j.iv, 'base64'));
    d.setAAD(AAD);
    d.setAuthTag(Buffer.from(j.tag, 'base64'));
    return Buffer.concat([d.update(Buffer.from(j.data, 'base64')), d.final()]).toString('utf8');
  } catch {
    throw new Error('WRONG_KEY_OR_DAMAGED');
  }
}

module.exports = { newKey, keyFromEnv, seal, open, isSealed };
