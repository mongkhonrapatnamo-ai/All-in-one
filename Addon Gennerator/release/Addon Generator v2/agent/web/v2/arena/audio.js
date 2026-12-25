// เสียง: เสียงในแพ็ก (RP/sounds + sound_definitions.json) เล่นจริง · เสียงของเกมไม่มีไฟล์ให้ → เสียงสังเคราะห์สั้น ๆ + ป้าย 🔊 ชื่อเสียง
export function createAudio(pack, hud, getListener, settings) {
  let ctx = null;
  const buffers = new Map();
  const ensure = () => (ctx ??= new (window.AudioContext || window.webkitAudioContext)());

  async function buffer(url) {
    if (buffers.has(url)) return buffers.get(url);
    const p = fetch(url).then((r) => r.arrayBuffer()).then((b) => ensure().decodeAudioData(b)).catch(() => null);
    buffers.set(url, p);
    return p;
  }

  function blip(pitch, vol) {
    const c = ensure();
    const o = c.createOscillator(), g = c.createGain();
    o.type = "triangle";
    o.frequency.value = 440 * Math.max(0.3, Math.min(3, pitch || 1));
    g.gain.setValueAtTime(0.05 * vol, c.currentTime);
    g.gain.exponentialRampToValueAtTime(0.0001, c.currentTime + 0.12);
    o.connect(g).connect(c.destination);
    o.start();
    o.stop(c.currentTime + 0.13);
  }

  async function play(id, loc, opts = {}) {
    if (!id) return;
    const L = getListener();
    const range = 16 * Math.max(1, opts.volume ?? 1);
    const d = loc && L ? Math.hypot(loc.x - L.x, loc.y - L.y, loc.z - L.z) : 0;
    const vol = Math.max(0, Math.min(1, (opts.volume ?? 1) * (1 - d / range)));
    if (settings.soundLabels && loc) hud.floatText(loc, `🔊 ${id}`, "snd");
    if (!settings.sound || vol <= 0.01) return;
    const list = pack.sounds.get(id);
    if (!list) { blip(opts.pitch, vol); return; }
    const pick = list[(Math.random() * list.length) | 0];
    const buf = await buffer(pick.url);
    if (!buf) return blip(opts.pitch, vol);
    const c = ensure();
    const src = c.createBufferSource(), g = c.createGain();
    src.buffer = buf;
    src.playbackRate.value = (opts.pitch ?? 1) * (pick.pitch ?? 1);
    g.gain.value = vol * (pick.volume ?? 1);
    src.connect(g).connect(c.destination);
    src.start();
  }

  return { play, unlock: () => ensure().resume?.() };
}
