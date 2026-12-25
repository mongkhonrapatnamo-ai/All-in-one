// Addon Studio v2 — เริ่มโปรแกรม · มุมมอง · โปรเจกต์ · แถบคำสั่ง · ปุ่มลัด · สร้าง/ทดสอบ · ซิงก์เข้าเกม
App.view = "explorer";

const VIEWS = { explorer: () => renderExplorer(), search: () => renderSearch(), create: () => renderCreate(), build: () => renderBuild(),
  extensions: () => renderExtensions(), settings: () => renderSettings() };

function showView(v, toggle = false) {
  const main = $("#main");
  if (toggle && App.view === v && !main.classList.contains("no-side")) { main.classList.add("no-side"); return; }
  main.classList.remove("no-side");
  App.view = v;
  $$("#activity [data-view]").forEach((b) => b.classList.toggle("active", b.dataset.view === v));
  VIEWS[v]?.();
}

/* ---------- โปรเจกต์ ---------- */
async function openProject(slug, restore = true) {
  if (App.slug && Ed.tabs.some((t) => t.dirty)) await saveAll();
  disposeAllModels();
  App.slug = slug;
  store("last", slug);
  history.replaceState(null, "", `?project=${enc(slug)}`);
  await refreshProject();
  await loadTree();
  App.ids = await api(P("/ids")).catch(() => null);
  preloadScripts();
  const tabs = restore ? store("tabs:" + slug) || [] : [];
  for (const path of tabs) if (App.tree.some((f) => f.path === path)) await openFile(path, { preview: false });
  if (!Ed.tabs.length) showWelcome();
  $("#tb-project-name").textContent = App.project?.name || slug;
  document.title = `${App.project?.name || slug} — Addon Studio v2`;
  updateProjectStatus();
  showView(App.view === "settings" || App.view === "extensions" ? "explorer" : App.view);
}

async function refreshProject() {
  if (!App.slug) return;
  App.project = await api(P(""));
  updateProjectStatus();
  if (Pn.tab === "problems" || Pn.tab === "sim") renderPanel(); else updateProblemCount();
}

function updateProjectStatus() {
  const p = App.project;
  $("#sb-project").textContent = p ? `📁 ${p.name} · ${App.mode === "code" ? "แก้โค้ดเอง" : "สร้างจากฟอร์ม/AI"}` : "—";
}

async function projectMenu() {
  const list = await api("projects");
  const rows = list.map((p) => `<button data-slug="${esc(p.slug)}" style="text-align:left">${p.slug === App.slug ? "▶ " : ""}${esc(p.name)} <span class="muted small">· ${p.items} ไอเทม · ${p.files} ไฟล์</span></button>`).join("");
  const done = modal("📁 โปรเจกต์", `<div class="btn-list">
      <button data-act="new" class="primary">➕ โปรเจกต์ใหม่ (ฟอร์ม / AI)</button><button data-act="empty">📝 โปรเจกต์เปล่า (เขียนโค้ดเอง)</button>
      <button data-act="file">📦 เปิดแอดออน (.mcaddon / .mcpack / .zip)</button><button data-act="folder">📂 เปิดโฟลเดอร์แอดออนในเครื่อง</button></div>
    <h4 style="margin:14px 0 6px">ล่าสุด</h4><div class="btn-list" style="max-height:44vh;overflow:auto">${rows || `<span class="muted">ยังไม่มี</span>`}</div>`,
  [{ text: "ปิด", value: null }], { wide: false });
  let act = null;
  $("#modal-body").onclick = (e) => {
    const b = e.target.closest("[data-slug],[data-act]");
    if (!b) return;
    act = b.dataset.slug ? ["open", b.dataset.slug] : [b.dataset.act];
    $("#modal-buttons button").click();
  };
  await done;
  $("#modal-body").onclick = null;
  if (!act) return;
  if (act[0] === "open") return openProject(act[1]);
  if (act[0] === "new") return newProject(false);
  if (act[0] === "empty") return newProject(true);
  if (act[0] === "file") return importAddonFile();
  if (act[0] === "folder") return importAddonFolder();
}

async function newProject(empty) {
  const cats = App.status?.categories || {};
  const v = await modal(empty ? "📝 โปรเจกต์เปล่า" : "➕ โปรเจกต์ใหม่", `<label>ชื่อแอดออน<input id="np-name" placeholder="เช่น Moon Blade"></label>
    ${empty ? `<p class="muted small">ได้ BP + RP พร้อม manifest (ชื่อ "(ชื่อ) BP/RP", description Moonveil bunny, pack_icon) + สคริปต์เริ่มต้น</p>`
      : `<label>หมวด<select id="np-cat">${Object.entries(cats).map(([k, c]) => `<option value="${k}">${c.icon} ${esc(c.th)}</option>`).join("")}</select></label>`}`,
  [{ text: "ยกเลิก", value: null }, { text: "สร้าง", value: "ok", primary: true }]);
  if (v !== "ok") return;
  const name = $("#np-name").value.trim() || "แอดออนใหม่";
  const p = await post("projects", { name, category: empty ? "misc" : $("#np-cat").value });
  if (empty) await post(`projects/${enc(p.slug)}/scaffold`, {});
  await openProject(p.slug, false);
  if (!empty) { showView("create"); openQuickForm(); }
}

async function importAddonFile() {
  const inp = $("#file-pick");
  inp.onchange = async () => {
    const f = inp.files[0];
    inp.value = "";
    if (!f) return;
    const p = await post("projects", { name: f.name.replace(/\.(mcaddon|mcpack|zip)$/i, ""), category: "misc" });
    try {
      const r = await api(`projects/${enc(p.slug)}/import-pack`, { method: "POST", headers: { "X-Filename": enc(f.name) }, body: await f.arrayBuffer() });
      toast(`เปิดแล้ว: ${Object.keys(r.packs).join(" + ")}${r.skipped.length ? ` (ข้าม ${r.skipped.length} แพ็กที่ซ้ำชนิด)` : ""}`, 4000);
      await openProject(p.slug, false);
      Ex.open = new Set(["BP", "RP"]);
      renderExplorer();
    } catch (e) {
      toast("❌ " + e.message, 5000);
      await api(`projects/${enc(p.slug)}`, { method: "DELETE" }).catch(() => { });
    }
  };
  inp.click();
}

async function importAddonFolder() {
  const path = await ask("📂 เปิดโฟลเดอร์แอดออน", "path ของโฟลเดอร์ (ที่มี BP/RP หรือ manifest.json อยู่ข้างใน) — ก๊อปมาแก้ ต้นฉบับไม่ถูกแตะ", "", "เช่น E:\\Project moon\\Weapon\\...");
  if (!path) return;
  try {
    const r = await post("projects/import-folder", { path });
    toast(`เปิดแล้ว: ${Object.keys(r.packs).join(" + ")}`, 4000);
    await openProject(r.slug, false);
  } catch (e) { toast("❌ " + e.message, 6000); }
}

/* ---------- สร้าง + ทดสอบ ---------- */
async function runBuild() {
  if (!App.slug) return toast("เปิดโปรเจกต์ก่อน");
  const n = await saveAll();
  if (n) pushOutput({ kind: "info", text: `บันทึก ${n} ไฟล์ก่อนสร้าง` });
  setBusy("กำลังสร้าง + ตรวจ + ทดลองในเกมจำลอง…");
  showPanel("output");
  try {
    const r = await post(P("/check"), {});
    await refreshProject();
    await loadTree();
    await reloadOpenFiles();
    App.ids = await api(P("/ids")).catch(() => App.ids);
    const errs = (r.issues || []).filter((i) => i.level === "error").length;
    toast(r.ok ? "✅ ผ่าน — ดูผลเกมจำลองที่แผงล่าง" : `⛔ มี error ${errs} อย่าง — ดูที่แผง "ปัญหา"`, 4000);
    showPanel(r.ok ? "sim" : "problems");
    if (App.view === "build") renderBuild();
    if (r.ok && Settings.ext.liveSync) liveSyncNow();
  } catch (e) { toast("❌ " + e.message, 5000); }
  setBusy("");
}

function setBusy(text) {
  $("#sb-busy").textContent = text ? "⏳ " + text : "";
  $("#statusbar").classList.toggle("busy", !!text);
}

/* ---------- ซิงก์เข้าเกม ---------- */
function updateLiveBadge() {
  const b = $("#sb-live");
  b.textContent = Settings.ext.liveSync ? "🔴 Live เปิด" : "⚪ Live ปิด";
  b.style.color = Settings.ext.liveSync ? "#fca5a5" : "";
}
async function liveSyncNow(verbose) {
  if (!App.slug) return;
  try {
    const r = await post(P("/livesync"), {});
    const msg = `ซิงก์แล้ว ${new Date().toLocaleTimeString("th-TH")}`;
    if ($("#bd-live-msg")) $("#bd-live-msg").textContent = msg;
    $("#sb-live").title = Object.values(r.paths).join("\n");
    if (verbose) toast("🔴 ซิงก์เข้าเกมแล้ว — ในเกมพิมพ์ /reload");
  } catch (e) { if (verbose) toast("❌ " + e.message, 6000); else pushOutput({ kind: "warn", text: "Live Sync: " + e.message }); }
}

/* ---------- หน้าต้อนรับ ---------- */
/* ---------- ปุ่มลัดทั้งหมด (Ctrl+K / ปุ่ม ⌨ ในต้นไม้ไฟล์) ---------- */
const SHORTCUTS = {
  explorer: ["📁 ต้นไม้ไฟล์ — คลิกที่ต้นไม้ก่อน", [
    ["Delete", "ลบ (ไปถังขยะของโปรเจกต์ — Ctrl+Z ย้อนได้ 7 วัน)"], ["Ctrl+C / Ctrl+X", "คัดลอก / ตัด"],
    ["Ctrl+V", "วางในโฟลเดอร์ที่เลือก (ชื่อซ้ำ = ต่อท้าย _copy ไม่ทับ)"], ["Ctrl+D", "ทำซ้ำ"], ["F2", "เปลี่ยนชื่อ"],
    ["Ctrl+Z", "ย้อน ลบ / ย้าย / วาง / ทำซ้ำ / สร้าง / เปลี่ยนชื่อ"], ["↑ ↓ · Home End · PgUp PgDn", "เลื่อนตัวที่เลือก"],
    ["→ / ←", "เปิด / ปิดโฟลเดอร์"], ["Enter / Space", "เปิดไฟล์ / ดูแบบแท็บชั่วคราว"], ["Ctrl+คลิก · Shift+คลิก · Shift+↑↓", "เลือกหลายตัว / เป็นช่วง"],
    ["Ctrl+A", "เลือกทั้งหมด"], ["Esc", "ยกเลิกที่เลือก / ยกเลิกตัด"], ["Shift+Alt+C", "คัดลอก path"],
    ["พิมพ์ตัวอักษร", "กระโดดไปไฟล์ที่ชื่อขึ้นต้นด้วยตัวนั้น"], ["ลากวาง", "ย้ายไฟล์ (ลากหลายตัวพร้อมกันได้)"]]],
  general: ["⚙️ ทั่วไป", [
    ["Ctrl+P", "เปิดไฟล์ด่วน"], ["Ctrl+Shift+P", "คำสั่งทั้งหมด"], ["Ctrl+S", "บันทึก"], ["F5", "สร้าง + ทดสอบ"],
    ["Ctrl+Shift+E", "ไปที่ต้นไม้ไฟล์"], ["Ctrl+Shift+F", "ค้นหาในทุกไฟล์"], ["Ctrl+B / Ctrl+J", "ซ่อน/โชว์แผงข้าง / แผงล่าง"],
    ["Alt+N", "ไฟล์ใหม่"], ["Alt+W", "ปิดแท็บ"], ["Alt+1…9 · Alt+PgUp/PgDn", "สลับแท็บ"], ["Ctrl+,", "ตั้งค่า"], ["Ctrl+K", "ปุ่มลัดทั้งหมด (หน้านี้)"]]],
  editor: ["📝 ตัวแก้โค้ด (แบบ VS Code)", [
    ["Ctrl+Space", "ดูคำแนะนำ (เติมคำ)"], ["Ctrl+F / Ctrl+H", "ค้นหา / แทนที่ในไฟล์"], ["Ctrl+G", "ไปบรรทัด"], ["Ctrl+/", "คอมเมนต์ / เอาคอมเมนต์ออก"],
    ["Alt+↑ / Alt+↓", "ย้ายบรรทัดขึ้น / ลง"], ["Shift+Alt+↓", "ก๊อปบรรทัดลงมา"], ["Ctrl+Shift+K", "ลบบรรทัด"], ["Ctrl+D", "เลือกคำเดียวกันถัดไป"],
    ["Alt+คลิก", "หลายเคอร์เซอร์"], ["Shift+Alt+F", "จัดรูปแบบไฟล์"], ["F2", "เปลี่ยนชื่อ (ในโค้ด)"], ["Ctrl+Z / Ctrl+Y", "ย้อน / ทำซ้ำ"], ["F1", "คำสั่งของตัวแก้โค้ด"]]],
  ai: ["🤖 AI / Copilot", [
    ["Tab / Ctrl+→", "รับคำแนะนำ (ทั้งหมด / ทีละคำ)"], ["Alt+] / Alt+[", "คำแนะนำถัดไป / ก่อนหน้า"], ["Alt+\\", "เรียกคำแนะนำเอง"],
    ["Ctrl+I", "สั่งแก้ด้วยคำพูด"], ["Ctrl+L", "AI แชท"]]],
};
function shortcutTable(id) {
  const [title, rows] = SHORTCUTS[id];
  return `<div class="sc-sec"><h3>${esc(title)}</h3><table>${rows.map(([k, t]) => `<tr><td>${k.split(" / ").map((x) => `<kbd>${esc(x)}</kbd>`).join(" / ")}</td><td>${esc(t)}</td></tr>`).join("")}</table></div>`;
}
function showShortcuts(first = "explorer") {
  const order = [first, ...Object.keys(SHORTCUTS).filter((k) => k !== first)];
  modal("⌨ ปุ่มลัดทั้งหมด", `<div class="sc-grid">${order.map(shortcutTable).join("")}</div>
    <p class="muted small">คีย์บอร์ดภาษาไทยก็กดได้ (ดูจากปุ่มจริง) · ในตัวแก้โค้ด Ctrl+C / V / Z เป็นของข้อความตามปกติ — ของไฟล์ต้องคลิกที่ต้นไม้ก่อน</p>`,
  [{ text: "ปิด", value: null, primary: true }], { wide: true });
}

function showWelcome() {
  const keys = [["Ctrl+P", "เปิดไฟล์ด่วน"], ["Ctrl+Shift+P", "คำสั่งทั้งหมด"], ["Ctrl+S", "บันทึก"], ["F5", "สร้าง + ทดสอบ"], ["Ctrl+Space", "ดูคำแนะนำ (เติมคำ)"],
    ["Delete · F2", "ลบ · เปลี่ยนชื่อ (ในต้นไม้ไฟล์)"], ["Ctrl+C / X / V / D", "คัดลอก / ตัด / วาง / ทำซ้ำ ไฟล์"], ["Ctrl+Z", "ย้อน (ในต้นไม้ไฟล์ = ย้อนลบ/ย้าย)"],
    ["Ctrl+I", "Copilot: สั่งแก้ด้วยคำพูด"], ["Tab / Ctrl+→", "รับคำแนะนำ Copilot"], ["Ctrl+L", "AI แชท"], ["Ctrl+K", "ปุ่มลัดทั้งหมด"]];
  const html = `<div class="welcome"><h1>🐰 Addon Studio <span style="color:var(--accent2)">v2</span></h1>
    <div class="muted">ตัวแก้แอดออน Bedrock แบบ VS Code — เติมคำตาม schema ทางการ · เกมจำลองทดสอบสกิล · AI ช่วยเขียน (เปิด/ปิดได้)</div>
    <div class="cols"><div><h3>เริ่ม</h3>
      <a class="link" onclick="newProject(false)">➕ โปรเจกต์ใหม่ (ฟอร์มไม่ใช้ AI / ให้ AI ออกแบบ)</a>
      <a class="link" onclick="newProject(true)">📝 โปรเจกต์เปล่า (เขียนโค้ดเอง)</a>
      <a class="link" onclick="importAddonFile()">📦 เปิดแอดออน .mcaddon / .mcpack</a>
      <a class="link" onclick="importAddonFolder()">📂 เปิดโฟลเดอร์แอดออนในเครื่อง</a>
      <a class="link" onclick="projectMenu()">📁 โปรเจกต์ทั้งหมด…</a>
      <a class="link ed-switch" href="/v1/">↩ หน้าแบบเดิม (v1)</a>
      <h3 style="margin-top:20px">ล่าสุด</h3><div id="wl-recent" class="muted small">…</div></div>
      <div><h3>ปุ่มลัด</h3><table>${keys.map(([k, t]) => `<tr><td><kbd>${esc(k)}</kbd></td><td>${esc(t)}</td></tr>`).join("")}</table>
      <a class="link" onclick="showShortcuts()">⌨ ดูปุ่มลัดทั้งหมด (Ctrl+K)</a></div></div></div>`;
  openSpecial("welcome", "ยินดีต้อนรับ", html, async () => {
    const list = await api("projects").catch(() => []);
    const el = $("#wl-recent");
    if (el) el.innerHTML = list.slice(0, 8).map((p) => `<a class="link" onclick="openProject('${esc(p.slug)}')">${esc(p.name)}</a>`).join("") || "ยังไม่มี";
  });
}

/* ---------- แถบคำสั่ง (Ctrl+P / Ctrl+Shift+P) ---------- */
const COMMANDS = [
  ["บันทึก", "Ctrl+S", () => saveTab(Ed.active)], ["บันทึกทั้งหมด", "", () => saveAll().then((n) => toast(`บันทึก ${n} ไฟล์`))],
  ["สร้าง + ทดสอบ", "F5", runBuild], ["ไฟล์ใหม่", "Alt+N", () => newFile()], ["ไฟล์ใหม่จากเทมเพลต", "", () => newFromTemplate()],
  ["โฟลเดอร์ใหม่", "", () => newFolder()], ["ปิดแท็บ", "Alt+W", () => Ed.active && closeTab(Ed.active)],
  ["เปิด / สร้างโปรเจกต์", "", projectMenu], ["เปิดแอดออน (.mcaddon)", "", importAddonFile], ["เปิดโฟลเดอร์แอดออน", "", importAddonFolder],
  ["ฟอร์มสร้างเร็ว (ไม่ใช้ AI)", "", openQuickForm], ["ค้นหาในทุกไฟล์", "Ctrl+Shift+F", () => showView("search")],
  ["ซ่อน/โชว์แผงข้าง", "Ctrl+B", () => $("#main").classList.toggle("no-side")], ["ซ่อน/โชว์แผงล่าง", "Ctrl+J", () => $("#center").classList.toggle("no-panel")],
  ["แผงปัญหา", "", () => showPanel("problems")], ["แผง OUTPUT", "", () => showPanel("output")], ["ผลเกมจำลอง", "", () => showPanel("sim")],
  ["AI แชท", "Ctrl+L", () => toggleChat()], ["Copilot: สั่งแก้ด้วยคำพูด", "Ctrl+I", () => inlineEdit()],
  ["🧠 เปิดแท็บนักวางแผนเขียน (สด)", "", () => openLiveTab(true, "planner")], ["🔍 เปิดแท็บผู้ตรวจเขียน (สด)", "", () => openLiveTab(true, "reviewer")], ["👁 ตามดู AI เปิด/ปิด", "", () => setFollow(!Live.follow)],
  ["📜 ประวัติที่ AI เขียน", "", () => showLiveHistory()], ["AI เดาโค้ดต่อ เปิด/ปิด", "", () => { Settings.ext.aiInline = !Settings.ext.aiInline; saveSettings(); refreshAiStatus(); }],
  ["Live Sync เปิด/ปิด", "", () => { Settings.ext.liveSync = !Settings.ext.liveSync; saveSettings(); updateLiveBadge(); }], ["ซิงก์เข้าเกมตอนนี้", "", () => liveSyncNow(true)],
  ["🎮 สนามทดลอง (เล่นแอดออนนี้)", "F6", () => openArena()],
  ["ดาวน์โหลด .mcaddon", "", () => (location.href = "/api/" + P("/download"))], ["นำเข้า Minecraft", "", () => post(P("/install")).then(() => toast("ส่งให้ Minecraft แล้ว"))],
  ["อ่าน ContentLog ของเกม", "", readContentLog], ["จัดรูปแบบไฟล์", "Shift+Alt+F", () => Ed.editor.getAction("editor.action.formatDocument")?.run()],
  ["คำสั่งของตัวแก้โค้ด (F1)", "F1", () => { Ed.editor.focus(); Ed.editor.trigger("studio", "editor.action.quickCommand", {}); }],
  ["ส่วนเสริม", "", () => showView("extensions")], ["ตั้งค่า", "Ctrl+,", () => showView("settings")], ["หน้าต้อนรับ", "", showWelcome],
  ["⌨ ปุ่มลัดทั้งหมด", "Ctrl+K", () => showShortcuts()], ["ย้อนคำสั่งไฟล์ (ลบ/ย้าย/วาง)", "Ctrl+Z ในต้นไม้", () => undoFs()],
  ["หาไฟล์นี้ในต้นไม้", "", () => Ed.active?.path && revealInTree(Ed.active.path)], ["ไป v1 (หน้าแบบเดิม)", "", () => (location.href = "/v1/")],
].filter(([t]) => !(t.startsWith("ไป v1") && splitEdition()));

/** สนามทดลอง: แท็บใหม่ของเบราว์เซอร์ (จอเต็ม · ล็อกเมาส์ได้ · แก้โค้ดในนี้ต่อได้โดยเกมไม่รีเซ็ต) — บันทึกไฟล์ที่ค้างก่อน */
async function openArena() {
  if (!App.slug) return toast("เปิดโปรเจกต์ก่อน");
  await saveAll();
  App.arena = window.open(`/v2/arena/?project=${enc(App.slug)}`, "arena_" + App.slug);
  if (!App.arena) toast("เบราว์เซอร์บล็อกหน้าต่างใหม่ — อนุญาต pop-up ให้หน้านี้ก่อน", 5000);
}

function fuzzy(q, s) {
  if (!q) return { score: 0, html: esc(s) };
  const lq = q.toLowerCase(), ls = s.toLowerCase();
  const i = ls.indexOf(lq);
  if (i >= 0) return { score: 1000 - i - s.length * 0.01, html: esc(s.slice(0, i)) + "<b>" + esc(s.slice(i, i + q.length)) + "</b>" + esc(s.slice(i + q.length)) };
  let j = 0, html = "", score = 0;
  for (let k = 0; k < s.length; k++) {
    if (j < lq.length && ls[k] === lq[j]) { html += "<b>" + esc(s[k]) + "</b>"; j++; score += 10 - Math.min(9, k); } else html += esc(s[k]);
  }
  return j === lq.length ? { score, html } : null;
}

function openPalette(prefix = "") {
  const box = $("#palette"), inp = $("#palette-input"), list = $("#palette-list");
  box.classList.remove("hidden");
  inp.value = prefix;
  let sel = 0, items = [];
  const draw = () => {
    const v = inp.value;
    if (v.startsWith(">")) {
      const q = v.slice(1).trim();
      items = COMMANDS.map(([t, k, run]) => ({ f: fuzzy(q, t), t, k, run })).filter((x) => x.f).sort((a, b) => b.f.score - a.f.score);
    } else if (v.startsWith(":")) {
      items = [{ f: { html: `ไปบรรทัด ${esc(v.slice(1))}` }, run: () => { const n = +v.slice(1); if (n) { Ed.editor.revealLineInCenter(n); Ed.editor.setPosition({ lineNumber: n, column: 1 }); Ed.editor.focus(); } } }];
    } else {
      const files = App.tree.filter((f) => !f.dir);
      items = files.map((f) => ({ f: fuzzy(v, baseName(f.path)) || (v && fuzzy(v, f.path)), path: f.path }))
        .filter((x) => x.f).sort((a, b) => b.f.score - a.f.score).slice(0, 80)
        .map((x) => ({ ...x, run: () => openFile(x.path, { preview: false }) }));
      if (!files.length) items = [{ f: { html: "ยังไม่มีไฟล์ — พิมพ์ &gt; เพื่อดูคำสั่ง" }, run: () => { } }];
    }
    sel = Math.min(sel, Math.max(0, items.length - 1));
    list.innerHTML = items.map((x, i) => `<div class="pl-item ${i === sel ? "sel" : ""}" data-i="${i}">${x.path ? fileIcon(x.path) : ""}<span>${x.f.html}</span>
      <span class="sub">${esc(x.k || (x.path ? dirName(x.path) : ""))}</span></div>`).join("");
    list.querySelector(".sel")?.scrollIntoView({ block: "nearest" });
  };
  const close = () => { box.classList.add("hidden"); inp.onkeydown = inp.oninput = null; document.removeEventListener("mousedown", outside, true); };
  const run = (i) => { const x = items[i]; close(); x?.run?.(); };
  const outside = (e) => { if (!e.target.closest("#palette")) close(); };
  inp.oninput = () => { sel = 0; draw(); };
  inp.onkeydown = (e) => {
    if (e.key === "ArrowDown") { sel = Math.min(items.length - 1, sel + 1); draw(); e.preventDefault(); }
    else if (e.key === "ArrowUp") { sel = Math.max(0, sel - 1); draw(); e.preventDefault(); }
    else if (e.key === "Enter") { run(sel); e.preventDefault(); }
    else if (e.key === "Escape") { close(); Ed.editor?.focus(); }
  };
  list.onclick = (e) => { const it = e.target.closest("[data-i]"); if (it) run(+it.dataset.i); };
  document.addEventListener("mousedown", outside, true);
  draw();
  setTimeout(() => inp.focus(), 0);
}

/* ---------- ปุ่มลัด (ปุ่มที่เบราว์เซอร์จองไว้ เช่น Ctrl+W / Ctrl+N ใช้ Alt แทน) ---------- */
function bindKeys() {
  document.addEventListener("keydown", (e) => {
    const k = keyOf(e), c = e.ctrlKey || e.metaKey;
    const stop = () => { e.preventDefault(); e.stopPropagation(); };
    if ($("#modal:not(.hidden)")) return;                   // มีหน้าต่างถามอยู่ = ปุ่มเป็นของหน้าต่างนั้น
    if (c && e.shiftKey && k === "p") { stop(); return openPalette(">"); }
    if (c && !e.shiftKey && k === "p") { stop(); return openPalette(""); }
    if (c && !e.shiftKey && k === "s") { stop(); return saveTab(Ed.active); }
    if (c && e.shiftKey && k === "f") { stop(); return showView("search"); }
    if (c && e.shiftKey && k === "e") { stop(); showView("explorer"); return setTimeout(() => $("#tree")?.focus(), 0); }
    if (c && k === "k" && !e.shiftKey) { stop(); return showShortcuts(); }
    if (c && !e.shiftKey && k === "b") { stop(); return $("#main").classList.toggle("no-side"); }
    if (c && (k === "j" || k === "`")) { stop(); return $("#center").classList.toggle("no-panel"); }
    if (c && k === "l") { stop(); return toggleChat(); }
    if (c && k === ",") { stop(); return showView("settings"); }
    if (k === "f5") { stop(); return runBuild(); }
    if (k === "f6") { stop(); return openArena(); }
    if (e.altKey && k === "w") { stop(); return Ed.active && closeTab(Ed.active); }
    if (e.altKey && k === "n") { stop(); return newFile(); }
    if (e.altKey && (k === "pagedown" || k === "pageup")) {
      stop();
      const i = Ed.tabs.indexOf(Ed.active), n = Ed.tabs.length;
      if (n) activate(Ed.tabs[(i + (k === "pagedown" ? 1 : -1) + n) % n]);
      return;
    }
    if (e.altKey && /^[1-9]$/.test(k)) { const t = Ed.tabs[+k - 1]; if (t) { stop(); activate(t); } return; }
    // Del / F2 / Ctrl+C X V D Z ในต้นไม้ไฟล์ = explorer.js treeKey (ทำงานตอนคลิกที่ต้นไม้อยู่)
  }, true);
}

/* ---------- ข่าวจากเซิร์ฟเวอร์ (log การทำงาน AI / ตัวสร้าง) ---------- */
function connectEvents() {
  const es = new EventSource("/api/events");
  es.onmessage = (m) => {
    let ev;
    try { ev = JSON.parse(m.data); } catch { return; }
    if (ev.project && App.slug && ev.project !== App.slug) return;
    emit("ev", ev);                                   // แท็บ 🔴 AI กำลังเขียน (live.js)
    if (ev.kind === "status") {
      if (ev.text === "working") setBusy("AI / ตัวสร้างกำลังทำงาน…");
      else if (["ok", "error", "idle"].includes(ev.text)) {
        setBusy("");
        clearTimeout(connectEvents._t);
        connectEvents._t = setTimeout(async () => { await refreshProject(); await loadTree(); await reloadOpenFiles(); }, 300);
      }
      return;
    }
    pushOutput(ev);
  };
  es.onerror = () => { es.close(); setTimeout(connectEvents, 2000); };
}

/* ---------- เริ่ม ---------- */
async function boot() {
  applyLayout();
  makeResizers();
  bindKeys();
  bindPanel();
  $$("#activity [data-view]").forEach((b) => (b.onclick = () => showView(b.dataset.view, true)));
  $("#tb-project").onclick = projectMenu;
  $("#tb-search").onclick = () => openPalette("");
  $("#tb-build").onclick = runBuild;
  $("#tb-ai").onclick = () => toggleChat();
  $("#tb-arena").onclick = openArena;
  $("#sb-live").onclick = () => showView("build");
  $("#main").classList.add("no-right");
  document.addEventListener("dragover", (e) => e.preventDefault());
  document.addEventListener("drop", (e) => {
    e.preventDefault();
    if (e.dataTransfer.files.length && App.slug && !e.target.closest("#tree")) dropItems(e.dataTransfer).then((items) => uploadTo("input", items));
  });
  // จากฟอร์มสร้างเร็ว (iframe v1) — สร้างเสร็จแล้วรีเฟรชต้นไม้/ผล
  window.addEventListener("message", async (e) => {
    if (e.data?.type === "v1-built" && e.data.slug === App.slug) { await refreshProject(); await loadTree(); await reloadOpenFiles(); App.ids = await api(P("/ids")).catch(() => App.ids); }
  });
  on("saved", (t, opts) => {
    if (Settings.ext.liveSync) { clearTimeout(App._ls); App._ls = setTimeout(() => liveSyncNow(false), 600); }
    if (/\.json$/.test(t.path)) { clearTimeout(App._ids); App._ids = setTimeout(async () => { App.ids = await api(P("/ids")).catch(() => App.ids); }, 800); }
    if (t.path.startsWith("input/") || !App.tree.some((f) => f.path === t.path)) loadTree();
    if (App.arena && !App.arena.closed && /^(BP|RP)\//.test(t.path)) App.arena.postMessage({ type: "arena-files-changed", path: t.path }, location.origin);
  });
  on("settings", () => { updateLiveBadge(); refreshAiStatus(); if (Ai.status) renderChatIfOpen(); });
  updateLiveBadge();

  try { App.status = await api("status"); } catch { toast("เซิร์ฟเวอร์ไม่ตอบ", 5000); }
  App.vanilla = await api("ide/vanilla").catch(() => ({}));
  require.config({ paths: { vs: "/vendor/monaco/vs" } });
  await new Promise((res) => require(["vs/editor/editor.main"], res));
  await initEditor();
  registerInline();
  initLive();
  refreshAiStatus();
  setInterval(refreshAiStatus, 30000);
  connectEvents();
  const want = new URLSearchParams(location.search).get("project") || store("last");
  const list = await api("projects").catch(() => []);
  if (want && (list.some((p) => p.slug === want) || want.startsWith("_"))) await openProject(want).catch(() => showWelcome());
  else { showView("explorer"); showWelcome(); }
}
function renderChatIfOpen() { if (!$("#right").classList.contains("hidden")) renderChat(); }

boot();
