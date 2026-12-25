// Voice page: ties this browser to a player in the game (with /vz:link), sends the microphone to the server and plays
// the players the server says you can hear, placed around you by their position in the game (near = loud, far = quiet).
'use strict';

const $ = (id) => document.getElementById(id);
const OPUS = 1;
const PCM = 2; // μ-law, 16 kHz: for browsers without an Opus encoder / decoder
const RATE = 48000;
const TOKEN_KEY = 'vz-voice-token';
const CONSENT_KEY = 'vz-voice-consent';

const store = {
  get(key) {
    try {
      return localStorage.getItem(key);
    } catch {
      return null;
    }
  },
  set(key, value) {
    try {
      if (value === null) localStorage.removeItem(key);
      else localStorage.setItem(key, value);
    } catch {
      // private window: nothing is remembered
    }
  },
};

let ws = null;
let ctx = null;
let master = null;
let linked = null;
let replaced = false;
let codec = 'pcm';
let encoder = null;
let encTs = 0;
let muted = false;
let deaf = false;
let echo = false; // mic test: hear yourself back through the server
let gate = 0.012;
let gateUntil = 0;
let level = 0;
let range = 48;
let me = null;
let peers = [];
let caps = { opusEnc: false, opusDec: false };
const voices = new Map(); // speaker slot -> { node, gain, panner, decoder, ts, last }
const localMute = new Set(); // names muted on this device only

function show(id) {
  for (const s of document.querySelectorAll('section')) s.classList.toggle('on', s.id === id);
}
function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  for (const c of children) if (c != null) node.append(c);
  return node;
}
function fail(text) {
  $('failText').textContent = text;
  show('failed');
}

// ---- sound helpers ----

function resample(input, from, to) {
  if (from === to) return input;
  const out = new Float32Array(Math.round((input.length * to) / from));
  const step = from / to;
  for (let i = 0; i < out.length; i++) {
    const pos = i * step;
    const k = Math.floor(pos);
    const a = input[k] ?? 0;
    const b = input[k + 1] ?? a;
    out[i] = a + (b - a) * (pos - k);
  }
  return out;
}

function toUlaw(sample) {
  let s = Math.max(-32635, Math.min(32635, Math.round(sample * 32767)));
  const sign = s < 0 ? 0x80 : 0;
  if (sign) s = -s;
  s += 0x84;
  let exponent = 7;
  for (let mask = 0x4000; (s & mask) === 0 && exponent > 0; exponent--, mask >>= 1);
  const mantissa = (s >> (exponent + 3)) & 0x0f;
  return ~(sign | (exponent << 4) | mantissa) & 0xff;
}
function fromUlaw(byte) {
  const u = ~byte & 0xff;
  const exponent = (u >> 4) & 0x07;
  const sample = ((((u & 0x0f) << 3) + 0x84) << exponent) - 0x84;
  return (u & 0x80 ? -sample : sample) / 32768;
}

// 48 kHz frame -> [PCM, 320 μ-law bytes at 16 kHz]
function encodePcm(frame) {
  const n = Math.floor(frame.length / 3);
  const out = new Uint8Array(n + 1);
  out[0] = PCM;
  for (let i = 0; i < n; i++) out[i + 1] = toUlaw((frame[3 * i] + frame[3 * i + 1] + frame[3 * i + 2]) / 3);
  return out;
}
function decodePcm(bytes) {
  const f = new Float32Array(bytes.length);
  for (let i = 0; i < bytes.length; i++) f[i] = fromUlaw(bytes[i]);
  return resample(f, 16000, ctx.sampleRate);
}

async function detectCaps() {
  const config = { codec: 'opus', sampleRate: RATE, numberOfChannels: 1 };
  const out = { opusEnc: false, opusDec: false };
  try {
    out.opusEnc = 'AudioEncoder' in window && (await AudioEncoder.isConfigSupported({ ...config, bitrate: 24000 })).supported;
  } catch {
    // no
  }
  try {
    out.opusDec = 'AudioDecoder' in window && (await AudioDecoder.isConfigSupported(config)).supported;
  } catch {
    // no
  }
  return out;
}

function setupEncoder() {
  if (codec !== 'opus' || !caps.opusEnc || encoder) return;
  try {
    encoder = new AudioEncoder({
      output: (chunk) => {
        const out = new Uint8Array(chunk.byteLength + 1);
        out[0] = OPUS;
        chunk.copyTo(out.subarray(1));
        send(out);
      },
      error: () => {
        encoder = null;
        codec = 'pcm';
      },
    });
    const base = { codec: 'opus', sampleRate: RATE, numberOfChannels: 1, bitrate: 24000 };
    try {
      encoder.configure({ ...base, opus: { frameDuration: 20000, useinbandfec: true } });
    } catch {
      encoder.configure(base);
    }
  } catch {
    encoder = null;
  }
}

// ---- microphone ----

function onFrame(frame, rms) {
  level = Math.max(rms, level * 0.85);
  const now = performance.now();
  if (rms > gate) gateUntil = now + 350;
  const open = now < gateUntil;
  if (!linked || muted || !open || ws?.readyState !== 1) return;
  if (!echo && (!me?.inGame || !peers.some((p) => p.hear && p.slot))) return; // nobody can hear you right now: send nothing
  const f = ctx.sampleRate === RATE ? frame : resample(frame, ctx.sampleRate, RATE);
  if (codec === 'opus' && encoder?.state === 'configured') {
    if (encoder.encodeQueueSize > 8) return;
    const data = new AudioData({ format: 'f32', sampleRate: RATE, numberOfFrames: f.length, numberOfChannels: 1, timestamp: encTs, data: f });
    encTs += Math.round((f.length / RATE) * 1e6);
    encoder.encode(data);
    data.close();
  } else {
    send(encodePcm(f));
  }
}

function send(data) {
  if (ws?.readyState === 1 && ws.bufferedAmount < 64 * 1024) ws.send(data);
}

// ---- other players' voices ----

function voiceFor(slot) {
  let v = voices.get(slot);
  if (v) return v;
  const node = new AudioWorkletNode(ctx, 'vz-player', { numberOfInputs: 0, numberOfOutputs: 1, outputChannelCount: [1] });
  const gain = ctx.createGain();
  const panner = new PannerNode(ctx, { panningModel: 'HRTF', distanceModel: 'linear', refDistance: 1, maxDistance: range, rolloffFactor: 1, positionZ: -1 });
  node.connect(gain).connect(panner).connect(master);
  v = { node, gain, panner, decoder: null, ts: 0, last: performance.now() };
  voices.set(slot, v);
  return v;
}

function play(v, samples) {
  v.node.port.postMessage(samples, [samples.buffer]);
}

function onAudio(buffer) {
  if (deaf || !ctx) return;
  const bytes = new Uint8Array(buffer);
  const kind = bytes[0];
  const slot = bytes[1];
  const payload = bytes.subarray(2);
  if (slot === 0 && !echo) return;
  const v = voiceFor(slot);
  if (slot === 0) v.gain.gain.value = 1;
  v.last = performance.now();
  if (kind === PCM) return play(v, decodePcm(payload));
  if (kind !== OPUS || !caps.opusDec) return;
  if (!v.decoder) {
    v.decoder = new AudioDecoder({
      output: (data) => {
        const n = data.numberOfFrames;
        let f = new Float32Array(n);
        if (String(data.format).startsWith('f32')) data.copyTo(f, { planeIndex: 0 });
        else {
          const s = new Int16Array(n);
          data.copyTo(s, { planeIndex: 0 });
          for (let i = 0; i < n; i++) f[i] = s[i] / 32768;
        }
        const rate = data.sampleRate;
        data.close();
        if (rate !== ctx.sampleRate) f = resample(f, rate, ctx.sampleRate);
        play(v, f);
      },
      error: () => {
        v.decoder = null;
      },
    });
    v.decoder.configure({ codec: 'opus', sampleRate: RATE, numberOfChannels: 1 });
  }
  if (v.decoder.state !== 'configured') return;
  v.decoder.decode(new EncodedAudioChunk({ type: 'key', timestamp: v.ts, data: payload }));
  v.ts += 20000;
}

// Places every voice around you: the listener stays at the centre facing forward, and each player is put where they
// are relative to where you stand and look in the game. Players in your room (same zone) are kept close: full volume.
function placeVoices() {
  if (!ctx || !me?.inGame) return;
  const t = ctx.currentTime;
  const yaw = (me.yaw * Math.PI) / 180;
  const fwd = [-Math.sin(yaw), Math.cos(yaw)];
  const right = [-Math.cos(yaw), -Math.sin(yaw)];
  const bySlot = new Map(peers.filter((p) => p.slot).map((p) => [p.slot, p]));
  for (const [slot, v] of voices) {
    if (slot === 0) {
      v.gain.gain.setTargetAtTime(echo ? 1 : 0, t, 0.05); // your own voice (mic test), straight ahead
      continue;
    }
    const p = bySlot.get(slot);
    const audible = p && p.hear && !localMute.has(p.name);
    v.gain.gain.setTargetAtTime(audible ? 1 : 0, t, 0.05);
    if (!p) {
      if (performance.now() - v.last > 15000) {
        v.node.disconnect();
        v.panner.disconnect();
        try {
          v.decoder?.close();
        } catch {
          // already closed
        }
        voices.delete(slot);
      }
      continue;
    }
    const dx = p.x - me.x;
    const dy = p.y - me.y;
    const dz = p.z - me.z;
    let x = dx * right[0] + dz * right[1];
    let z = -(dx * fwd[0] + dz * fwd[1]);
    let y = dy;
    if (p.hear === 'room') {
      const d = Math.hypot(x, y, z);
      if (d > 1) {
        x /= d;
        y /= d;
        z /= d;
      }
    }
    v.panner.positionX.setTargetAtTime(x, t, 0.08);
    v.panner.positionY.setTargetAtTime(y, t, 0.08);
    v.panner.positionZ.setTargetAtTime(z, t, 0.08);
  }
}

// ---- the page ----

function render() {
  $('myName').textContent = linked ?? '';
  const where = !me?.inGame ? ['ยังไม่อยู่ในเกม — เข้าเซิร์ฟ Minecraft ก่อน', 'warn'] : me.zone ? [`อยู่ในโซน ${me.zone} · ได้ยินเฉพาะคนในโซนนี้`, 'good'] : [`อยู่นอกโซน · ได้ยินคนในระยะ ${range} บล็อก`, 'good'];
  $('myWhere').textContent = where[0];
  $('myWhere').className = 'sub ' + where[1];
  const list = peers.map((p) => {
    const why = !p.slot ? 'ยังไม่ได้เปิดเว็บเสียง' : p.hear === 'room' ? 'ห้องเดียวกัน' : p.hear === 'near' ? `${Math.round(p.d)} บล็อก` : (p.zone || me?.zone) && p.zone !== me?.zone ? `คนละห้อง · ${Math.round(p.d)} บล็อก` : `ไกลเกิน · ${Math.round(p.d)} บล็อก`;
    const off = localMute.has(p.name);
    const item = el('li', {},
      el('span', { className: 'dot' + (p.talking && p.hear && !off ? ' talk' : '') }),
      el('span', { className: 'grow' }, p.name + (p.muted ? ' 🔇' : '') + (off ? ' (ปิดเสียงในเครื่องนี้)' : ''), el('br'), el('span', { className: 'tag', textContent: why })));
    item.onclick = () => {
      if (off) localMute.delete(p.name);
      else localMute.add(p.name);
      render();
    };
    return item;
  });
  $('people').replaceChildren(...(list.length ? list : [el('li', { className: 'tag', textContent: me?.inGame ? 'ยังไม่มีใครอยู่ใกล้ๆ' : '—' })]));
  $('peerCount').textContent = `(${peers.filter((p) => p.hear).length} คนที่ได้ยิน)`;
}

function meter() {
  $('meter').style.width = Math.min(100, Math.round(level * 400)) + '%';
  $('meter').style.background = muted ? 'var(--bad)' : performance.now() < gateUntil ? 'var(--good)' : '#4b5567';
  $('myDot').className = 'dot' + (!muted && performance.now() < gateUntil && linked ? ' talk' : '');
  level *= 0.92;
  requestAnimationFrame(meter);
}

function handle(msg) {
  switch (msg.t) {
    case 'welcome':
      range = msg.range ?? range;
      break;
    case 'code':
      linked = null;
      $('codeNum').textContent = msg.code;
      $('codeCmd').textContent = msg.command;
      show('code');
      break;
    case 'linked':
      linked = msg.name;
      store.set(TOKEN_KEY, msg.token);
      show('voice');
      render();
      break;
    case 'unlinked':
      linked = null;
      store.set(TOKEN_KEY, null);
      break;
    case 'replaced':
      replaced = true;
      show('replaced');
      break;
    case 'codec':
      codec = msg.use;
      setupEncoder();
      break;
    case 'state':
      me = msg.me;
      peers = msg.peers ?? [];
      placeVoices();
      render();
      break;
    case 'allowed':
      $('allowResult').textContent = msg.ok ? `✅ เพิ่ม ${msg.name} แล้ว เข้าเซิร์ฟได้เลย` : '❌ ' + msg.message;
      break;
    case 'full':
      fail('ห้องเสียงเต็ม ลองใหม่ภายหลัง');
      break;
    default:
      break;
  }
}

function connect() {
  ws = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws');
  ws.binaryType = 'arraybuffer';
  ws.onopen = () => {
    $('netStatus').textContent = '';
    ws.send(JSON.stringify({ t: 'hello', token: store.get(TOKEN_KEY), caps }));
  };
  ws.onmessage = ({ data }) => {
    if (typeof data === 'string') {
      try {
        handle(JSON.parse(data));
      } catch {
        // ignore a broken message
      }
    } else onAudio(data);
  };
  ws.onclose = () => {
    if (replaced) return;
    $('netStatus').textContent = 'หลุดจากเซิร์ฟ กำลังต่อใหม่…';
    $('netStatus').className = 'sub warn';
    setTimeout(connect, 2000);
  };
}

async function start() {
  $('btnStart').disabled = true;
  $('startError').textContent = '';
  store.set(CONSENT_KEY, '1');
  try {
    try {
      ctx = new AudioContext({ sampleRate: RATE, latencyHint: 'interactive' });
    } catch {
      ctx = new AudioContext({ latencyHint: 'interactive' });
    }
    await ctx.audioWorklet.addModule('/worklet.js');
    const mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } });
    const source = ctx.createMediaStreamSource(mic);
    const capture = new AudioWorkletNode(ctx, 'vz-capture', { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1] });
    const sink = ctx.createGain();
    sink.gain.value = 0;
    source.connect(capture).connect(sink).connect(ctx.destination);
    capture.port.onmessage = ({ data }) => onFrame(data.frame, data.rms);
    master = ctx.createGain();
    master.connect(ctx.destination);
    await ctx.resume();
  } catch (e) {
    $('btnStart').disabled = false;
    $('startError').textContent = /NotAllowed|Permission/i.test(e.name + e.message)
      ? 'ไม่ได้รับอนุญาตให้ใช้ไมค์ — กดรูปกุญแจข้างที่อยู่เว็บ แล้วอนุญาตไมโครโฟน จากนั้นกดอีกครั้ง'
      : 'เริ่มเสียงไม่ได้: ' + e.message;
    return;
  }
  caps = await detectCaps();
  show('wait');
  connect();
  meter();
}

$('btnStart').onclick = start;
$('btnMute').onclick = () => {
  muted = !muted;
  $('btnMute').textContent = muted ? '🎤 เปิดไมค์' : '🎤 ปิดไมค์';
  $('btnMute').classList.toggle('on', muted);
  ws?.readyState === 1 && ws.send(JSON.stringify({ t: 'mute', on: muted }));
};
$('btnDeaf').onclick = () => {
  deaf = !deaf;
  $('btnDeaf').textContent = deaf ? '🔈 เปิดเสียงคนอื่น' : '🔈 ปิดเสียงคนอื่น';
  $('btnDeaf').classList.toggle('on', deaf);
  if (master) master.gain.setTargetAtTime(deaf ? 0 : Number($('volume').value) / 100, ctx.currentTime, 0.05);
  ws?.readyState === 1 && ws.send(JSON.stringify({ t: 'deaf', on: deaf }));
};
$('btnEcho').onclick = () => {
  echo = !echo;
  $('btnEcho').textContent = echo ? '🔁 หยุดทดสอบไมค์' : '🔁 ทดสอบไมค์ (ได้ยินเสียงตัวเอง)';
  $('btnEcho').classList.toggle('on', echo);
  ws?.readyState === 1 && ws.send(JSON.stringify({ t: 'echo', on: echo }));
};
$('volume').oninput = () => {
  if (master && !deaf) master.gain.setTargetAtTime(Number($('volume').value) / 100, ctx.currentTime, 0.05);
};
$('sense').oninput = () => {
  gate = 0.002 + (1 - Number($('sense').value) / 100) * 0.05;
};
$('sense').oninput();
$('btnUnlink').onclick = () => {
  if (!confirm('เลิกเชื่อมหน้านี้กับ ' + linked + '? (จะได้รหัสใหม่ไว้เชื่อมกับชื่ออื่น)')) return;
  ws?.readyState === 1 && ws.send(JSON.stringify({ t: 'unlink', token: store.get(TOKEN_KEY) }));
  store.set(TOKEN_KEY, null);
};
$('allowForm').onsubmit = (e) => {
  e.preventDefault();
  const name = $('allowName').value.trim();
  if (!name || ws?.readyState !== 1) return;
  ws.send(JSON.stringify({ t: 'allow', name }));
  $('allowResult').textContent = 'กำลังขอ…';
};
document.addEventListener('visibilitychange', () => {
  if (ctx && ctx.state !== 'running') ctx.resume().catch(() => {});
});

if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
  show('insecure');
  fetch('/api/info')
    .then((r) => r.json())
    .then((info) => {
      if (info.https) $('httpsLink').replaceChildren('เปิดลิงก์นี้แทน: ', el('a', { href: info.https, textContent: info.https }));
    })
    .catch(() => {});
} else {
  show('intro');
  if (store.get(CONSENT_KEY)) $('btnStart').textContent = 'เริ่มคุย (อนุญาตไมค์)';
}
