// TrueMoney gift voucher redeeming, with clear reasons when it can't connect.
// @riiixch/tmw-voucher runs the system "curl" program. Many hosts (Discloud included) may not have
// curl installed, which used to end as "เชื่อมต่อ TrueMoney ไม่ได้". When curl is missing this file
// falls back to Node's own fetch, and it remembers the last real reason for /ตรวจระบบ.
const { execFile } = require('child_process');

let lib = null;
function L() {
  if (!lib) lib = require('@riiixch/tmw-voucher');
  return lib;
}

let curlMissing = false;
let last = null; // { at, kind, detail }

const HEADERS = {
  'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
  Accept: 'application/json',
  'Accept-Language': 'th-TH,th;q=0.9,en-US;q=0.8,en;q=0.7',
  Referer: 'https://gift.truemoney.com/'
};

// hide phone numbers and voucher codes before anything reaches a log
function mask(s) {
  return String(s || '')
    .replace(/\b0\d{9}\b/g, '0*********')
    .replace(/\b66\d{9}\b/g, '66*********')
    .replace(/[A-Za-z0-9]{20,64}/g, '***');
}

function note(kind, detail) {
  last = { at: new Date().toISOString(), kind, detail: mask(detail).slice(0, 300) };
  console.warn(`[TMW] ${kind}: ${last.detail}`);
}

function parseBody(text, status) {
  const t = String(text || '').trim();
  if (!t) { note('empty', `HTTP ${status || '?'}: empty response`); throw new Error('EMPTY_RESPONSE'); }
  try {
    return JSON.parse(t);
  } catch {
    const blocked = status === 403 || /cloudflare|cf-ray|just a moment|attention required|access denied|cf-chl/i.test(t);
    note(blocked ? 'blocked' : 'not_json', `HTTP ${status || '?'} ${t.slice(0, 120)}`);
    throw new Error(blocked ? 'BLOCKED' : 'NOT_JSON');
  }
}

async function fetchRequester(url, opts = {}) {
  const { method = 'GET', body, headers = {}, timeout = 20000 } = opts;
  let res;
  try {
    res = await fetch(url, {
      method,
      headers,
      body: body == null ? undefined : (typeof body === 'string' ? body : JSON.stringify(body)),
      signal: AbortSignal.timeout(timeout),
      redirect: 'follow'
    });
  } catch (err) {
    note('network', `fetch: ${err.name} ${(err.cause && (err.cause.code || err.cause.message)) || err.message}`);
    throw err;
  }
  return parseBody(await res.text(), res.status);
}

async function smartRequester(url, opts = {}) {
  if (!curlMissing) {
    try {
      return await L().defaultCurlRequester(url, opts);
    } catch (err) {
      const m = `${(err && err.code) || ''} ${(err && err.message) || err}`;
      if (/ENOENT|not recognized|command not found|spawn curl/i.test(m)) {
        curlMissing = true;
        console.warn('[TMW] curl is not installed on this computer; using Node fetch instead');
      } else {
        const blocked = /cloudflare|just a moment|attention required|<html|<!doctype/i.test(m);
        note(blocked ? 'blocked' : 'network', `curl: ${m}`);
        throw err;
      }
    }
  }
  return fetchRequester(url, opts);
}

function extractCode(url) {
  try { return L().extractVoucherCode(String(url || '').trim()) || null; } catch { return null; }
}

// no automatic retry: a retry after a lost reply would look like "already redeemed"
function redeem(phone, code) {
  return L().redeemVoucher(phone, code, {
    requester: smartRequester,
    timeout: 20000,
    retryOptions: { retries: 0, minTimeout: 1000, factor: 2 }
  });
}

function curlVersion() {
  return new Promise(resolve => {
    execFile(process.platform === 'win32' ? 'curl.exe' : 'curl', ['--version'], { timeout: 5000 }, (err, out) => {
      resolve(err ? null : String(out).split('\n')[0].slice(0, 80));
    });
  });
}

// used by /ตรวจระบบ
async function diagnose() {
  const out = { curl: await curlVersion(), test: null, last };
  try {
    const j = await smartRequester('https://gift.truemoney.com/campaign/vouchers/configuration', {
      method: 'GET', headers: HEADERS, timeout: 15000, retryOptions: { retries: 0, minTimeout: 1000, factor: 2 }
    });
    out.test = { ok: true, code: j && j.status ? j.status.code : '(no status)' };
  } catch (err) {
    out.test = { ok: false, error: mask(err && err.message).slice(0, 200) };
  }
  out.last = last;
  out.usingFetch = curlMissing;
  return out;
}

module.exports = { redeem, extractCode, diagnose, mask, lib: L, lastProblem: () => last };
