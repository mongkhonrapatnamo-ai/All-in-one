// สนามทดลอง: โหลดแพ็ก → ตัวจำลอง @minecraft/server (ชุดเดียวกับตัวตรวจแพ็ก) → สคริปต์จริงของแพ็ก → เล่นได้ 20 tick/วิ
import { fsUrl, loadPack } from "./pack.js";
import { createHud } from "./hud.js";
import { createAudio } from "./audio.js";
import { createView } from "./view.js";
import { createSim } from "./world.js";

const $ = (s) => document.querySelector(s);
const slug = new URLSearchParams(location.search).get("project");

const DEFAULTS = { mobMode: "dummy", respawn: true, god: false, sound: true, soundLabels: false, sens: 0.15, fov: 70 };
const settings = (() => {
  try { return { ...DEFAULTS, ...JSON.parse(localStorage.getItem("arena.settings") || "{}") }; } catch { return { ...DEFAULTS }; }
})();
const saveSettings = () => { try { localStorage.setItem("arena.settings", JSON.stringify(settings)); } catch { } };

// ตัวจำลองอ่าน globalThis.__GEN_ARENA ตอนโหลดโมดูล → ต้องตั้งก่อน import("@minecraft/server")
const ARENA = {};
globalThis.__GEN_ARENA = ARENA;

let hud = null, sim = null, view = null, audio = null, M = null;
const early = [];
const report = (level, text) => (hud ? hud.problem(level, text) : early.push([level, text]));

// console ของสคริปต์ → แผงบันทึก (แบบ ContentLog)
for (const lvl of ["log", "info", "warn", "error"]) {
  const orig = console[lvl].bind(console);
  console[lvl] = (...a) => {
    orig(...a);
    const s = a.map((x) => (typeof x === "string" ? x : x?.stack ?? (() => { try { return JSON.stringify(x); } catch { return String(x); } })())).join(" ");
    hud?.log(lvl === "error" ? "error" : lvl === "warn" ? "warn" : "info", s);
    if (lvl === "error" || lvl === "warn") report(lvl === "error" ? "error" : "warn", `console.${lvl}: ${s}`);
  };
}
window.addEventListener("error", (e) => report("error", `${e.message} (${(e.filename || "").split("/").pop()}:${e.lineno})`));
window.addEventListener("unhandledrejection", (e) => report("error", `promise: ${e.reason?.stack ?? e.reason}`));

const status = (t) => { $("#ov-status").textContent = t; };

/* ---------------- อินพุต ---------------- */
const keys = new Set();
const input = { fwd: 0, strafe: 0, jump: false, sneak: false, sprint: false, yaw: 0, pitch: 0 };
const pending = [];                  // คลิก/กดปุ่ม → ทำตอนต้น tick ถัดไป (ตรงจังหวะเกม)
let locked = false, wantPause = true, chatOpen = false, lastW = 0, sprintTap = false;

function updateMove() {
  input.fwd = (keys.has("KeyW") ? 1 : 0) - (keys.has("KeyS") ? 1 : 0);
  input.strafe = (keys.has("KeyD") ? 1 : 0) - (keys.has("KeyA") ? 1 : 0);
  input.jump = keys.has("Space");
  input.sneak = keys.has("ShiftLeft") || keys.has("ShiftRight");
  if (input.fwd <= 0) sprintTap = false;
  input.sprint = (keys.has("KeyC") || sprintTap) && input.fwd > 0;
}

function lock() {
  if (!sim || hud.formOpen || sim.S.dead) return;
  audio?.unlock();
  view.canvas.requestPointerLock?.();
}
/** ออกจาก pointer lock โดยตั้งใจ (แชท/ฟอร์ม/ตาย) — ไม่ต้องขึ้นหน้าหยุดเกม */
function release() { wantPause = false; document.exitPointerLock?.(); }

document.addEventListener("pointerlockchange", () => {
  locked = document.pointerLockElement === view?.canvas;
  if (locked) { wantPause = true; showOverlay(false); return; }
  keys.clear(); updateMove();
  pending.push(() => sim?.useUp());
  if (wantPause && !chatOpen && !hud?.formOpen && !sim?.S.dead) showOverlay(true);
});

document.addEventListener("mousemove", (e) => {
  if (!locked) return;
  input.yaw = (input.yaw + e.movementX * settings.sens) % 360;
  input.pitch = Math.max(-90, Math.min(90, input.pitch + e.movementY * settings.sens));
});
document.addEventListener("mousedown", (e) => {
  if (!sim || e.target.closest("#side, #topbar, #form, #dead, #chatbox, #armor")) return;
  if (!locked) { if (!$("#overlay").classList.contains("on") || !$("#ov-play").classList.contains("hidden")) lock(); return; }
  if (e.button === 0) pending.push(() => sim.attack());
  if (e.button === 2) pending.push(() => sim.useDown());
});
document.addEventListener("mouseup", (e) => { if (e.button === 2 && sim) pending.push(() => sim.useUp()); });
document.addEventListener("contextmenu", (e) => e.preventDefault());
document.addEventListener("wheel", (e) => { if (locked && sim) sim.selectSlot(sim.S.slot + Math.sign(e.deltaY)); }, { passive: true });

document.addEventListener("keydown", (e) => {
  if (!sim) return;
  const k = e.code;
  if (chatOpen) { if (k === "Escape") closeChat(); return; }
  if (hud.formOpen) { if (k === "Escape") hud.closeForm(); return; }
  if (k === "Tab") { e.preventDefault(); togglePanel(); return; }
  if (k === "F5" || (k === "KeyV" && locked)) { e.preventDefault(); view.cycleMode(); return; }
  if (!locked) {
    if (k === "KeyR" && $("#overlay").classList.contains("on")) location.reload();
    return;
  }
  if (["Space", "Slash", "Quote"].includes(k)) e.preventDefault();
  if (keys.has(k)) return;
  keys.add(k);
  if (k === "KeyW") { if (performance.now() - lastW < 300) sprintTap = true; lastW = performance.now(); }
  updateMove();
  if (k === "Space") pending.push(() => sim.buttonInput("Jump", "Pressed"));
  if (k === "ShiftLeft" || k === "ShiftRight") pending.push(() => sim.buttonInput("Sneak", "Pressed"));
  if (/^Digit[1-9]$/.test(k)) sim.selectSlot(+k.slice(5) - 1);
  if (k === "KeyE") pending.push(() => sim.toggleWear());
  if (k === "KeyT" || k === "Slash" || k === "Enter") { e.preventDefault(); openChat(k === "Slash" ? "/" : ""); }
});
document.addEventListener("keyup", (e) => {
  const k = e.code;
  if (!keys.has(k)) return;
  keys.delete(k);
  updateMove();
  if (k === "Space") pending.push(() => sim.buttonInput("Jump", "Released"));
  if (k === "ShiftLeft" || k === "ShiftRight") pending.push(() => sim.buttonInput("Sneak", "Released"));
});
window.addEventListener("blur", () => { keys.clear(); updateMove(); });

/* ---------------- แชท ---------------- */
function openChat(prefix) {
  chatOpen = true;
  release();
  $("#chatbox").classList.add("on");
  $("#chat").classList.add("open");
  const inp = $("#chat-input");
  inp.value = prefix;
  setTimeout(() => inp.focus(), 0);
}
function closeChat() {
  chatOpen = false;
  $("#chatbox").classList.remove("on");
  $("#chat").classList.remove("open");
  $("#chat-input").blur();
  lock();
}
$("#chat-input").addEventListener("keydown", (e) => {
  if (e.key !== "Enter") return;
  const t = e.target.value.trim();
  closeChat();
  if (t) pending.push(() => sim.chat(t));
});

/* ---------------- หน้าหยุด / แผง ---------------- */
function showOverlay(on) {
  $("#overlay").classList.toggle("on", on);
  if (on) {
    $("#ov-status").textContent = "หยุดเกมอยู่ — คลิกเพื่อเล่นต่อ · กด R = เริ่มใหม่ (โหลดสคริปต์ล่าสุด)";
    $("#ov-play").textContent = "▶ เล่นต่อ";
  }
}
$("#ov-play").onclick = () => lock();
function togglePanel(force) {
  const open = $("#side").classList.toggle("open", force);
  if (open) $("#log-list").scrollTop = $("#log-list").scrollHeight;
}
$("#btn-panel").onclick = () => togglePanel();
$("#btn-restart").onclick = () => location.reload();
for (const b of document.querySelectorAll(".tabs button")) {
  b.onclick = () => {
    document.querySelectorAll(".tabs button").forEach((x) => x.classList.toggle("on", x === b));
    document.querySelectorAll(".pane").forEach((p) => p.classList.toggle("on", p.id === "pane-" + b.dataset.tab));
  };
}
window.addEventListener("message", (e) => {
  if (e.origin !== location.origin || e.data?.type !== "arena-files-changed") return;
  const b = $("#banner");
  b.textContent = `ไฟล์เปลี่ยน (${e.data.path ?? ""}) — กด ↻ เริ่มใหม่ เพื่อใช้โค้ดล่าสุด`;
  b.classList.add("on");
});

function fillPanel(pack) {
  const list = $("#item-list");
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  list.innerHTML = [...pack.items.values()].map((it) => {
    const tags = [it.wear && `ใส่: ${it.wear}`, it.damage != null && `ดาเมจ ${it.damage}`, it.useMods ? `use ${it.useTicks > 2e4 ? "ค้างได้" : (it.useTicks / 20).toFixed(1) + " วิ"}` : "ไม่มี use_modifiers",
      it.cooldown && `คูลดาวน์ ${(it.cooldown.ticks / 20).toFixed(1)} วิ`, Object.keys(it.custom).length && `คอมโพเนนต์ ${Object.keys(it.custom).join(", ")}`].filter(Boolean).join(" · ");
    const img = it.icon ? `<img src="${esc(it.icon)}">` : `<span class="letter">${esc(it.id.replace(/^.*:/, "").slice(0, 1).toUpperCase())}</span>`;
    return `<div class="it" data-id="${esc(it.id)}">${img}<div><div>${esc(it.name.replace(/§./g, ""))}</div><div class="meta">${esc(it.id)} · ${esc(tags)}</div></div></div>`;
  }).join("") || `<div class="hint">แพ็กนี้ไม่มีไอเทม (BP/items)</div>`;
  list.onclick = (e) => { const id = e.target.closest(".it")?.dataset.id; if (id) sim.setSlotItem(sim.S.slot, id); };

  const bind = (id, key, kind = "checked") => {
    const el = $(id);
    el[kind] = settings[key];
    el.onchange = () => { settings[key] = kind === "checked" ? el.checked : el.type === "range" ? +el.value : el.value; saveSettings(); apply(); };
  };
  bind("#set-mob", "mobMode", "value");
  bind("#set-respawn", "respawn");
  bind("#set-god", "god");
  bind("#set-sound", "sound");
  bind("#set-labels", "soundLabels");
  bind("#set-sens", "sens", "value");
  bind("#set-fov", "fov", "value");
  const apply = () => view.setFov(+settings.fov);
  apply();
  $("#act-zombie").onclick = () => pending.push(() => sim.spawnMob("minecraft:zombie"));
  $("#act-clear").onclick = () => pending.push(() => sim.clearMobs());
  $("#act-heal").onclick = () => pending.push(() => sim.heal(1000));
  $("#act-noeff").onclick = () => pending.push(() => sim.S.P.effects.clear());
}

/* ---------------- วนเกม: 20 tick/วิ + วาดทุกเฟรม ---------------- */
let acc = 0, last = performance.now(), busy = false, errIdx = 0, warnIdx = 0;

async function tickOnce() {
  for (const f of pending.splice(0)) { try { f(); } catch (e) { report("error", e?.stack ?? String(e)); } }
  await sim.step({ ...input });
  const R = M.REPORT;
  while (errIdx < R.errors.length) report("error", R.errors[errIdx++]);
  while (warnIdx < R.warnings.length) report("warn", R.warnings[warnIdx++]);
  if (R.timeline.length) hud.timeline(R.timeline.splice(0), sim.S.tick);
  const P = sim.S.P;
  hud.hearts(P);
  if (sim.S.tick % 5 === 0) { hud.effects(P); hud.cooldowns(sim.S.hotbar, (c) => (sim.S.cooldowns.get(c) ?? 0) - sim.S.tick); }
}

// เกมเดินด้วยตัวจับเวลาของมันเอง (20 tick/วิ) แยกจากการวาด — แท็บถูกซ่อน/จอไม่วาด เกมก็ยังเดินตามเวลาจริง
const paused = () => $("#overlay").classList.contains("on");
function pump() {
  const now = performance.now();
  if (!paused()) acc = Math.min(0.25, acc + (now - last) / 1000);
  last = now;
  if (busy || acc < 0.05) return;
  busy = true;
  acc -= 0.05;
  tickOnce().catch((e) => report("error", e?.stack ?? String(e))).finally(() => { busy = false; });
}
let lastFrame = performance.now();
function frame(now) {
  const dt = Math.min(0.1, (now - lastFrame) / 1000);
  lastFrame = now;
  const P = sim.S.P;
  view.render(P, paused() ? 1 : Math.min(1, acc / 0.05), sim.S.tick, dt, sim.entities(), sim.S.using);
  hud.frame(view, sim.entities(), P, dt);
  requestAnimationFrame(frame);
}

/* ---------------- เริ่ม ---------------- */
async function boot() {
  if (!slug) { status("ไม่มีโปรเจกต์ — เปิดจาก Addon Studio (ปุ่ม 🎮 ทดลองเล่น)"); return; }
  status("กำลังอ่านแพ็ก…");
  const pack = await loadPack(slug);
  document.title = `🎮 ${pack.name} — สนามทดลอง`;
  $("#pack-name").textContent = `🎮 ${pack.name}`;
  $("#ov-title").textContent = `🎮 ${pack.name}`;
  hud = createHud({ pack, onRespawn: () => { pending.push(() => sim.respawnPlayer()); setTimeout(lock, 50); }, onUnequip: (s) => pending.push(() => sim.unequip(s)) });
  for (const [l, t] of early.splice(0)) hud.problem(l, t);
  for (const p of pack.problems) hud.problem("warn", p);

  status("กำลังโหลดตัวจำลองเกม…");
  const [vanilla, commands] = await Promise.all(["vanilla", "commands"].map((n) => fetch(`/mock/knowledge/${n}.json`).then((r) => r.json()).catch(() => ({}))));
  globalThis.__GEN_KNOWLEDGE = { "vanilla.json": vanilla, "commands.json": commands };
  const MC = await import("@minecraft/server");
  M = MC.__mock();
  view = createView($("#game"), pack, { report: (l, t) => hud.problem(l, t), sound: (id, loc) => audio?.play(id, loc) });
  audio = createAudio(pack, hud, () => sim?.S.P?.location, settings);
  sim = createSim({ MC, M, pack, hud, view, audio, settings });
  Object.assign(ARENA, sim.hooks);

  if (pack.entry) {
    status(`กำลังโหลดสคริปต์ ${pack.entry}…`);
    try {
      await import(fsUrl(slug, "BP/" + pack.entry));
      hud.log("ok", `โหลดสคริปต์ ${pack.entry} แล้ว`);
    } catch (e) {
      hud.problem("error", `โหลดสคริปต์ไม่ผ่าน — ในเกมจริงสคริปต์ทั้งแพ็กจะไม่ทำงาน: ${e?.stack ?? e}`);
    }
  } else hud.log("info", "แพ็กนี้ไม่มีสคริปต์ (BP/manifest.json ไม่มีโมดูล script)");

  sim.start();
  window.__arena = { sim, view, hud, settings, pending, input, draw: () => frame(performance.now()) };     // ไว้ดู/ทดสอบจาก DevTools
  fillPanel(pack);
  status(`${pack.items.size} ไอเทม · ${pack.entities.size} เอนทิตี้ · ${pack.sounds.size} เสียง · ${pack.particles.size} พาร์ติเคิลในแพ็ก`);
  $("#ov-play").classList.remove("hidden");
  last = performance.now();
  setInterval(pump, 10);
  requestAnimationFrame(frame);
}

boot().catch((e) => { status(`เปิดสนามไม่ได้: ${e?.message ?? e}`); console.error(e); });
