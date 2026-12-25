// Addon Studio v2 — ของกลางที่ทุกไฟล์ใช้: เรียก API, สถานะ, ค่าตั้ง, เมนู/หน้าต่าง/แจ้งเตือน
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const enc = encodeURIComponent;
/** ชุดแยกเวอร์ชัน (เซิร์ฟเวอร์ใส่ data-edition="v1|v2" ให้) = ไม่มีอีกเวอร์ชันให้สลับไป */
const splitEdition = () => ["v1", "v2"].includes(document.documentElement.dataset.edition);

/** สถานะทั้งแอป */
const App = {
  status: null,          // /api/status
  slug: null,            // โปรเจกต์ที่เปิด
  project: null,         // /api/projects/<slug>
  tree: [],              // ไฟล์ในโปรเจกต์ (แบบแบน)
  mode: "spec",          // spec = สร้างจากฟอร์ม/AI · code = แก้โค้ดเอง
  packName: "",
  ids: null,             // ชื่อที่แพ็กประกาศ (เติมคำ)
  vanilla: null,         // ชื่อของเกม
  events: {},            // ตัวกระจายข่าวภายใน
};

function on(ev, fn) { (App.events[ev] ||= []).push(fn); }
function emit(ev, ...a) { for (const fn of App.events[ev] || []) { try { fn(...a); } catch (e) { console.error(ev, e); } } }

async function api(path, opts = {}) {
  const r = await fetch("/api/" + path, opts);
  const ct = r.headers.get("content-type") || "";
  const data = ct.includes("json") ? await r.json() : await r.text();
  if (!r.ok) throw new Error((data && data.error) || r.statusText);
  return data;
}
const post = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
const P = (rest = "") => `projects/${enc(App.slug)}${rest}`;
const fsUrl = (path) => `/api/${P("/fs/")}${path.split("/").map(enc).join("/")}`;

/* ---------- ไฟล์ที่ลากมาวาง / เลือกมา (รวมทั้งโฟลเดอร์ + โฟลเดอร์ย่อย) → [{file, rel}] ---------- */
const JUNK_FILE = /(^|\/)(desktop\.ini|thumbs\.db|\.ds_store)$/i;
/** เรียกตอนอยู่ใน event drop ก่อน await ใด ๆ (dataTransfer ใช้ได้แค่ตอนนั้น) — rel = path ในสิ่งที่ลากมา เช่น "sword/texture.png" */
function dropItems(dt) {
  const entries = [...(dt.items || [])].filter((i) => i.kind === "file").map((i) => i.webkitGetAsEntry?.()).filter(Boolean);
  if (!entries.length) return Promise.resolve(pickedItems(dt.files));
  return (async () => {
    const out = [];
    const walk = async (en) => {
      if (en.isFile) {
        const file = await new Promise((ok, bad) => en.file(ok, bad));
        const rel = en.fullPath.replace(/^\/+/, "");
        if (!JUNK_FILE.test(rel)) out.push({ file, rel });
      } else if (en.isDirectory) {
        const reader = en.createReader();
        for (;;) {                                          // readEntries ส่งมาทีละชุด (≤100) ต้องอ่านจนหมด
          const batch = await new Promise((ok, bad) => reader.readEntries(ok, bad));
          if (!batch.length) break;
          for (const k of batch) await walk(k);
        }
      }
    };
    for (const en of entries) await walk(en);
    return out;
  })();
}
/** จากช่องเลือกไฟล์ (<input webkitdirectory> ให้ webkitRelativePath มาด้วย) */
function pickedItems(files) {
  return [...files].map((f) => ({ file: f, rel: f.webkitRelativePath || f.name })).filter((x) => !JUNK_FILE.test(x.rel));
}

/* ---------- ค่าตั้ง (เก็บในเบราว์เซอร์) ---------- */
const DEFAULT_SETTINGS = {
  fontSize: 14, tabSize: 2, wordWrap: "off", minimap: true, stickyScroll: true, lineNumbers: "on", renderWhitespace: "selection",
  autoSave: "afterDelay", autoSaveDelay: 1000, formatOnSave: false, formatOnPaste: false, checkJs: false, smoothScroll: true,
  cursorBlinking: "smooth", fontLigatures: true,
  ext: {                 // ส่วนเสริม (เปิด/ปิด)
    schema: true, addonIds: true, molang: true, scriptTypes: true, errorLens: true, bracketColors: true, indentGuides: true,
    autoCloseTag: true, autoRenameTag: true, autoCommentBlocks: true, autoSaveWindow: true, liveSync: false, imagePreview: true,
    aiInline: false, aiChat: true, templates: true,
  },
};
const Settings = (() => {
  let s;
  try { s = JSON.parse(localStorage.getItem("studio.settings") || "{}"); } catch { s = {}; }
  const merged = { ...DEFAULT_SETTINGS, ...s, ext: { ...DEFAULT_SETTINGS.ext, ...(s.ext || {}) } };
  return merged;
})();
function saveSettings() {
  try { localStorage.setItem("studio.settings", JSON.stringify(Settings)); } catch { }
  emit("settings");
}
function store(key, val) {
  try {
    if (val === undefined) return JSON.parse(localStorage.getItem("studio." + key) || "null");
    localStorage.setItem("studio." + key, JSON.stringify(val));
  } catch { return null; }
}

/* ---------- แจ้งเตือน / หน้าต่าง / เมนู ---------- */
function toast(msg, ms = 2800) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => t.classList.add("hidden"), ms);
}

function modal(title, html, buttons = [{ text: "ปิด" }], opts = {}) {
  return new Promise((resolve) => {
    const m = $("#modal");
    $("#modal-title").textContent = title;
    $("#modal-body").innerHTML = html;
    $(".modal-box", m).classList.toggle("wide", !!opts.wide);
    const bx = $("#modal-buttons");
    bx.innerHTML = "";
    const done = (v) => { m.classList.add("hidden"); document.removeEventListener("keydown", key, true); resolve(v); };
    for (const b of buttons) {
      const el = document.createElement("button");
      el.textContent = b.text;
      if (b.primary) el.className = "primary";
      el.onclick = () => done(b.value ?? b.text);
      bx.appendChild(el);
    }
    const key = (e) => {
      if (e.key === "Escape") { e.stopPropagation(); done(null); }
      if (e.key === "Enter" && !e.shiftKey && e.target.tagName !== "TEXTAREA") {
        const p = buttons.find((b) => b.primary);
        if (p) { e.preventDefault(); e.stopPropagation(); done(p.value ?? p.text); }
      }
    };
    document.addEventListener("keydown", key, true);
    m.classList.remove("hidden");
    const first = $("input, textarea, select", $("#modal-body"));
    if (first) setTimeout(() => { first.focus(); first.select?.(); }, 30);
  });
}

async function ask(title, label, value = "", placeholder = "") {
  const v = await modal(title, `<label>${esc(label)}<input id="ask-v" value="${esc(value)}" placeholder="${esc(placeholder)}"></label>`,
    [{ text: "ยกเลิก", value: null }, { text: "ตกลง", value: "ok", primary: true }]);
  return v === "ok" ? $("#ask-v").value.trim() : null;
}
async function confirmBox(title, html, yes = "ตกลง") {
  return (await modal(title, html, [{ text: "ยกเลิก", value: null }, { text: yes, value: "ok", primary: true }])) === "ok";
}

/** เมนูคลิกขวา: items = [{label, key, run, disabled} | "-"] */
function menu(x, y, items) {
  const m = $("#menu");
  m.innerHTML = "";
  for (const it of items) {
    const el = document.createElement("div");
    if (it === "-") { el.className = "mi sep"; m.appendChild(el); continue; }
    el.className = "mi" + (it.disabled ? " dis" : "");
    el.innerHTML = `<span>${esc(it.label)}</span>${it.key ? `<span class="k">${esc(it.key)}</span>` : ""}`;
    el.onclick = () => { hideMenu(); it.run?.(); };
    m.appendChild(el);
  }
  m.classList.remove("hidden");
  const r = m.getBoundingClientRect();
  m.style.left = Math.min(x, innerWidth - r.width - 6) + "px";
  m.style.top = Math.min(y, innerHeight - r.height - 6) + "px";
}
function hideMenu() { $("#menu").classList.add("hidden"); }
document.addEventListener("mousedown", (e) => { if (!e.target.closest("#menu")) hideMenu(); });

/* ---------- ไฟล์ ---------- */
const ext = (p) => (p.match(/\.[^./]+$/)?.[0] || "").toLowerCase();
const baseName = (p) => p.split("/").pop();
const dirName = (p) => p.split("/").slice(0, -1).join("/");
/** ปุ่มที่กด (ตัวเล็ก) — ตัวอักษร/ตัวเลขดูจากปุ่มจริงบนคีย์บอร์ด: เปิดภาษาไทยอยู่ Ctrl+C ก็ยังเป็น "c" (e.key จะเป็น "แ") */
function keyOf(e) {
  const m = /^(Key|Digit)(\w)$/.exec(e.code || "");
  return m ? m[2].toLowerCase() : e.code === "Comma" ? "," : e.code === "Backquote" ? "`" : e.code === "Backslash" ? "\\" : (e.key || "").toLowerCase();
}
/** "sword.geo.json" → ["sword", ".geo.json"] (นามสกุลสองชั้นของไฟล์แอดออน) */
function splitName(name) {
  const m = name.match(/(\.(geo|animation|animation_controllers?|controller|render_controllers?|entity|attachable|particle|material|player))?\.[A-Za-z0-9]+$/i);
  return m && m.index > 0 ? [name.slice(0, m.index), m[0]] : [name, ""];
}
const isText = (p) => [".json", ".js", ".mjs", ".ts", ".lang", ".txt", ".md", ".mcfunction", ".material", ".html", ".css", ".xml",
  ".properties", ".ini", ".yml", ".yaml", ".csv", ".fragment", ".vertex", ".py"].includes(ext(p));
const isImage = (p) => [".png", ".jpg", ".jpeg", ".gif", ".webp", ".tga"].includes(ext(p));
const isAudio = (p) => [".ogg", ".wav", ".mp3"].includes(ext(p));

function fileIcon(path) {
  const n = baseName(path).toLowerCase();
  if (n === "manifest.json") return `<span class="fi man">MF</span>`;
  if (n.endsWith(".geo.json") || path.includes("/models/")) return `<span class="fi geo">3D</span>`;
  if (n.endsWith(".animation.json") || path.includes("/animations/") || path.includes("animation_controllers")) return `<span class="fi anim">AN</span>`;
  if (path.includes("/particles/")) return `<span class="fi part">PT</span>`;
  const e = ext(path);
  if (e === ".json") return `<span class="fi json">{}</span>`;
  if (e === ".js" || e === ".mjs" || e === ".ts") return `<span class="fi js">JS</span>`;
  if (isImage(path)) return `<span class="fi img">▣</span>`;
  if (isAudio(path)) return `<span class="fi snd">♪</span>`;
  if (e === ".lang") return `<span class="fi lang">Aa</span>`;
  return `<span class="fi other">·</span>`;
}

function langOf(path) {
  const e = ext(path);
  return { ".json": "json", ".js": "javascript", ".mjs": "javascript", ".ts": "typescript", ".md": "markdown", ".html": "html",
    ".css": "css", ".xml": "xml", ".yml": "yaml", ".yaml": "yaml", ".ini": "ini", ".py": "python", ".lang": "ini",
    ".properties": "ini", ".mcfunction": "shell" }[e] || "plaintext";
}

/** ลากตัวแบ่งช่องเพื่อปรับขนาด */
function makeResizers() {
  for (const g of $$(".gutter")) {
    g.addEventListener("mousedown", (e) => {
      e.preventDefault();
      const kind = g.dataset.resize;
      const start = { x: e.clientX, y: e.clientY, side: Settings.sidebarW || 280, right: Settings.rightW || 380, panel: Settings.panelH || 220 };
      g.classList.add("drag");
      const move = (ev) => {
        if (kind === "sidebar") Settings.sidebarW = Math.max(160, Math.min(600, start.side + ev.clientX - start.x));
        if (kind === "right") Settings.rightW = Math.max(260, Math.min(760, start.right - (ev.clientX - start.x)));
        if (kind === "panel") Settings.panelH = Math.max(80, Math.min(innerHeight - 200, start.panel - (ev.clientY - start.y)));
        applyLayout();
      };
      const up = () => { g.classList.remove("drag"); removeEventListener("mousemove", move); removeEventListener("mouseup", up); saveSettings(); };
      addEventListener("mousemove", move);
      addEventListener("mouseup", up);
    });
  }
}
function applyLayout() {
  const r = document.documentElement.style;
  r.setProperty("--sidebar-w", (Settings.sidebarW || 280) + "px");
  r.setProperty("--right-w", (Settings.rightW || 380) + "px");
  r.setProperty("--panel-h", (Settings.panelH || 220) + "px");
  emit("layout");
}
