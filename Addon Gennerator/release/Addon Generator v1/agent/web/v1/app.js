// Addon Generator — หน้าเว็บ (ไม่มี framework)
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const S = { status: null, project: null, slug: null, view: "home", roles: {}, categories: {} };

const ROLE_TH = { planner: "🧠 นักวางแผน", reviewer: "🔍 ผู้ตรวจ", validator: "✅ ตัวตรวจกฎ", builder: "🔨 ช่างสร้าง", research: "🌐 ค้นเว็บ", system: "⚙ ระบบ", user: "🙋 คุณ" };
const STATUS_TH = { new: "ยังไม่สร้าง", working: "AI กำลังทำ…", ok: "สร้างผ่าน ✓", error: "มีปัญหา" };

async function api(path, opts = {}) {
  const r = await fetch("/api/" + path, opts);
  const ct = r.headers.get("content-type") || "";
  const data = ct.includes("json") ? await r.json() : await r.text();
  if (!r.ok) throw new Error((data && data.error) || r.statusText);
  return data;
}
const post = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const mc = (s) => esc(s).replace(/§./g, "");   // ตัดโค้ดสีของมายคราฟ

function toast(msg, ms = 2600) {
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
    for (const b of buttons) {
      const el = document.createElement("button");
      el.textContent = b.text;
      if (b.primary) el.className = "primary";
      el.onclick = () => { m.classList.add("hidden"); resolve(b.value ?? b.text); };
      bx.appendChild(el);
    }
    m.classList.remove("hidden");
    const first = $("input, textarea, select", $("#modal-body"));
    if (first) setTimeout(() => first.focus(), 30);
  });
}

/* ------------------------------------------------------------------ */
/* สถานะ + รายการ                                                      */
/* ------------------------------------------------------------------ */
async function loadStatus() {
  try {
    const s = await api("status");
    S.status = s; S.roles = s.roles; S.categories = s.categories;
    const po = $("#pill-ollama");
    po.textContent = s.ollama ? `Ollama ● ${s.models.length} โมเดล` : "Ollama ✕ ยังไม่เปิด";
    po.className = "pill " + (s.ollama ? "on" : "off");
    const loaded = (name) => s.running.some((r) => r.name === name) ? " ●" : "";
    $("#pill-planner").textContent = `🧠 ${s.config.planner}${loaded(s.config.planner)}`;
    $("#pill-reviewer").textContent = `🔍 ${s.config.reviewer}${loaded(s.config.reviewer)}`;
    const b = $("#pill-busy");
    b.textContent = s.busy ? `ทำงาน: ${s.busy.kind}${s.busy.slug ? " · " + s.busy.slug : ""}` : "ว่าง";
    b.className = "pill " + (s.busy ? "busy" : "idle");
    $("#opt-web").checked = !!s.config.allow_web;
    if (!$("#categories").children.length) renderCategories();
  } catch (e) {
    $("#pill-ollama").textContent = "เซิร์ฟเวอร์ไม่ตอบ";
    $("#pill-ollama").className = "pill off";
  }
}

function renderCategories() {
  const box = $("#categories");
  box.innerHTML = "";
  for (const [id, c] of Object.entries(S.categories)) {
    const b = document.createElement("button");
    b.className = "cat";
    b.innerHTML = `<span class="ic">${c.icon}</span><span class="t">${esc(c.th)}</span><span class="d">${esc(c.desc)}</span>`;
    b.onclick = () => newProject(id);
    box.appendChild(b);
  }
}

async function loadProjects() {
  const list = await api("projects");
  $("#proj-count").textContent = list.length ? `(${list.length})` : "";
  const box = $("#projects");
  box.innerHTML = list.length ? "" : `<div class="muted small" style="padding:4px 8px">ยังไม่มี — เลือกหมวดด้านบน</div>`;
  for (const p of list) {
    const b = document.createElement("button");
    b.className = "proj" + (p.slug === S.slug ? " active" : "");
    const cat = S.categories[p.category] || {};
    b.innerHTML = `<span class="dot ${p.status}"></span><span>${cat.icon || "🧩"}</span><span class="n">${esc(p.name)}</span>`;
    b.title = `${p.items} ไอเทม · ${p.files} ไฟล์`;
    b.onclick = () => openProject(p.slug);
    box.appendChild(b);
  }
}

async function newProject(category) {
  const c = S.categories[category];
  const v = await modal(`${c.icon} สร้าง${c.th}ใหม่`,
    `<div class="form"><label>ชื่อโปรเจกต์<input id="np-name" placeholder="เช่น ดาบน้ำแข็ง"></label>
     <div class="muted small">${esc(c.desc)}</div></div>`,
    [{ text: "ยกเลิก", value: null }, { text: "สร้าง", value: "ok", primary: true }]);
  if (v !== "ok") return;
  const name = ($("#np-name").value || c.th).trim();
  const p = await post("projects", { name, category });
  await loadProjects();
  openProject(p.slug);
}

/* ------------------------------------------------------------------ */
/* หน้าโปรเจกต์                                                         */
/* ------------------------------------------------------------------ */
function showView(v) {
  S.view = v;
  $$(".view").forEach((el) => el.classList.add("hidden"));
  $(`#view-${v}`).classList.remove("hidden");
  if (v !== "project") { S.slug = null; $$(".proj").forEach((b) => b.classList.remove("active")); }
  if (v === "research") loadNotes();
  if (v === "tests") loadTests();
  if (v === "knowledge") loadKnowledge();
}

async function openProject(slug) {
  S.slug = slug;
  showView("project");
  S.slug = slug;
  await refreshProject();
  loadProjects();
}

async function refreshProject() {
  if (!S.slug) return;
  const p = await api(`projects/${encodeURIComponent(S.slug)}`);
  S.project = p;
  const cat = S.categories[p.category] || {};
  if (document.activeElement !== $("#p-name")) $("#p-name").value = p.name;
  $("#p-cat").textContent = `${cat.icon || ""} ${cat.th || p.category}`;
  const st = $("#p-status");
  st.textContent = STATUS_TH[p.status] || p.status;
  st.className = "chip " + p.status;
  if (document.activeElement !== $("#p-request") && !$("#p-request").dataset.dirty) $("#p-request").value = p.request || "";
  renderFiles(p);
  $("#p-summary").textContent = p.summary || "ยังไม่ได้สร้าง — พิมพ์ว่าอยากได้อะไรแล้วกด ▶ ให้ AI สร้าง";
  $("#btn-download").disabled = !p.mcaddon;
  $("#btn-install").disabled = !p.mcaddon;
  $("#btn-rebuild").disabled = !p.spec;
  if (document.activeElement !== $("#spec-editor")) $("#spec-editor").value = p.spec ? JSON.stringify(p.spec, null, 2) : "";
  renderUnsupported(p);
  renderPlaytest(p);
  renderIssues(p);
  renderTree(p);
  renderHistory(p);
  // แบบฟอร์มสร้างเร็ว: ไฟล์เปลี่ยน (อัป/ลบ/เปลี่ยนหน้าที่) → จัดไฟล์อัตโนมัติใหม่ ถ้ายังไม่ได้แก้เอง
  S._files = S._files || {};
  const sig = p.files.map((f) => f.name + ":" + f.role).join("|");
  const changed = S._files[p.slug] !== undefined && S._files[p.slug] !== sig;
  S._files[p.slug] = sig;
  if (typeof quickOnProject === "function") quickOnProject(p, changed);
}

function renderUnsupported(p) {
  const ns = (p.spec && p.spec.not_supported) || [];
  $("#p-unsupported").innerHTML = ns.length ? `<div class="box warn"><h4>⚠ ส่วนที่ระบบยังทำให้ไม่ได้ (AI บอกตรง ๆ)</h4><ul>${ns.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>` : "";
}

function renderPlaytest(p) {
  const pt = p.playtest;
  if (!pt) { $("#p-playtest").innerHTML = ""; return; }
  const TH = { damage_total: "ดาเมจรวม", damage_calls: "โดน(ครั้ง)", heals: "ฮีล", effects: "เอฟเฟกต์", particles: "พาร์ติเคิล", sounds: "เสียง",
    knockback: "ผลัก", impulse: "ดีด", teleports: "วาร์ป", spawnEntity: "เสก/ฟ้าผ่า", explosions: "ระเบิด", fire: "ติดไฟ", animations: "ท่าทาง",
    commands: "คำสั่ง", blocks_set: "วางบล็อก", titles: "ข้อความจอ", forms: "เมนู", messages: "แชท", properties_set: "เปลี่ยนชุด",
    items_given: "ให้ไอเทม", hits: "ตี(ที)", durability_used: "ความทนทาน−" };
  const TRIG = { use: "กดใช้", on_hit: "ตีโดน", charge: "ชาร์จ", while_held: "ถือไว้", while_worn: "ใส่ไว้", on_kill: "ฆ่าได้",
    on_hurt: "โดนตี", on_jump: "กระโดด", on_sneak: "ย่อ", low_hp: "เลือดต่ำ" };
  const fmt = (d) => Object.entries(d || {}).filter(([k]) => k !== "errors").map(([k, v]) => `${TH[k] || k} ${v}`).join(" · ") || "<span class='lv-error'>ไม่เกิดอะไรเลย</span>";
  const rows = [];
  for (const [id, d] of Object.entries(pt.skills || {})) rows.push(`<li><b>สกิล ${esc(id)}</b>: ${fmt(d)}</li>`);
  for (const [id, d] of Object.entries(pt.menus || {})) rows.push(`<li><b>เมนู ${esc(id)}</b>: ${fmt(d)}</li>`);
  for (const [id, d] of Object.entries(pt.items || {})) {
    const extra = Object.entries(TRIG).filter(([k]) => d[k]).map(([k, th]) => `${th} → ${fmt(d[k])}`);
    if (extra.length) rows.push(`<li><b>${esc(id)}</b>: ${extra.join(" / ")}</li>`);
  }
  for (const [i, d] of Object.entries(pt.events || {})) rows.push(`<li><b>เหตุการณ์ ${+i + 1}</b>: ${fmt(d)}</li>`);
  for (const [i, d] of Object.entries(pt.sets || {})) rows.push(`<li><b>โบนัสเซ็ต ${+i + 1}</b>: ${fmt(d)}</li>`);
  $("#p-playtest").innerHTML = rows.length ? `<div class="box ok"><h4>🎮 ผลทดลองกดในเกมจำลอง (มอบยืนหน้า 4 บล็อก)</h4><ul>${rows.join("")}</ul></div>` : "";
}

function renderIssues(p) {
  const iss = (p.issues || []).filter((i) => i.level !== "info");
  const warns = p.warnings || [];
  let h = "";
  if (iss.length) h += `<div class="box ${iss.some((i) => i.level === "error") ? "err" : "warn"}"><h4>ผลตรวจแพ็ก</h4><ul>${iss.map((i) => `<li class="lv-${i.level}">${esc(i.file)}: ${esc(i.msg)}${i.fix ? " → " + esc(i.fix) : ""}</li>`).join("")}</ul></div>`;
  else if (p.status === "ok") h += `<div class="box ok">✅ ผ่านตัวตรวจทั้งหมด (schema ทางการ + กฎ + ตัวจำลองเกม)</div>`;
  if (warns.length) h += `<div class="box warn"><h4>ข้อสังเกตตอนสร้าง</h4><ul>${warns.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></div>`;
  $("#p-issues").innerHTML = h;
}

function renderFiles(p) {
  const box = $("#files");
  box.innerHTML = "";
  if (!p.files.length) { box.innerHTML = `<div class="muted small">ยังไม่มีไฟล์ — ไม่มีก็ได้ (AI จะทำไอคอนชั่วคราวให้)</div>`; return; }
  for (const f of p.files) {
    const el = document.createElement("div");
    el.className = "file";
    const isImg = /\.(png|jpe?g)$/i.test(f.name);
    const icon = { geometry: "🧊", animation: "🎞", particle: "✨", sound: "🔊", script: "📜" }[f.kind] || "📄";
    const opts = Object.entries(S.roles).map(([k, v]) => `<option value="${k}" ${k === f.role ? "selected" : ""}>${esc(v)}</option>`).join("");
    el.innerHTML = `
      <div class="thumb" style="${isImg ? `background-image:url('/api/projects/${encodeURIComponent(p.slug)}/input/${encodeURIComponent(f.name)}')` : ""}">${isImg ? "" : icon}</div>
      <div class="fname" title="${esc(f.name)}">${esc(f.name)}</div>
      <button class="ghost small del" title="เอาออก">✕</button>
      <div class="fsum" title="${esc(f.summary)}">${esc(f.summary)}</div>
      <div class="fctl"><select>${opts}</select><input placeholder="ใช้ทำอะไร เช่น เสียงตอนสกิล 2 / ไอคอนดาบ" value="${esc(f.note || "")}"></div>`;
    $("select", el).onchange = (e) => post(`projects/${encodeURIComponent(p.slug)}/file`, { name: f.name, role: e.target.value }).then(() => toast("เปลี่ยนหน้าที่ไฟล์แล้ว"));
    $("input", el).onchange = (e) => post(`projects/${encodeURIComponent(p.slug)}/file`, { name: f.name, note: e.target.value }).then(() => toast("บันทึกแล้ว"));
    $(".del", el).onclick = async () => {
      await api(`projects/${encodeURIComponent(p.slug)}/files/${encodeURIComponent(f.name)}`, { method: "DELETE" });
      refreshProject();
    };
    box.appendChild(el);
  }
}

function renderTree(p) {
  const box = $("#tree");
  box.innerHTML = p.tree.length ? "" : `<div class="muted">ยังไม่ได้สร้าง</div>`;
  for (const f of p.tree) {
    const d = document.createElement("div");
    d.textContent = f;
    d.onclick = async () => {
      if (/\.png$/i.test(f)) {
        $("#tree-view").innerHTML = `<img src="/api/projects/${encodeURIComponent(p.slug)}/file/${f.split("/").map(encodeURIComponent).join("/")}" style="image-rendering:pixelated;width:128px">`;
        return;
      }
      const r = await api(`projects/${encodeURIComponent(p.slug)}/file/${f.split("/").map(encodeURIComponent).join("/")}`);
      $("#tree-view").textContent = r.text;
    };
    box.appendChild(d);
  }
}

function renderHistory(p) {
  $("#history").innerHTML = (p.history || []).map((h) => `<div class="msg ${h.role === "user" ? "user" : "ai"}">${mc(h.text)}</div>`).join("") || `<div class="muted">คุยกับ AI เพื่อแก้ต่อได้ เช่น "เพิ่มสกิลที่ 4 เป็นวาร์ป"</div>`;
  $("#history").scrollTop = 1e9;
}

/* ไฟล์ที่ลากมา (รวมทั้งโฟลเดอร์ + โฟลเดอร์ย่อย) → [{file, rel}] — เรียกตอนอยู่ใน event drop ก่อน await ใด ๆ */
const JUNK_FILE = /(^|\/)(desktop\.ini|thumbs\.db|\.ds_store)$/i;
function pickedItems(files) {
  return [...files].map((f) => ({ file: f, rel: f.webkitRelativePath || f.name })).filter((x) => !JUNK_FILE.test(x.rel));
}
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
        for (;;) {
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

/** โยนเข้า input — ชื่อซ้ำ = เซิร์ฟเวอร์ตั้งชื่อใหม่ให้ (เช่น sword_texture.png / texture_2.png) ไม่ทับของเดิม · เนื้อเหมือนเดิมเป๊ะ = ข้าม */
async function uploadFiles(items) {
  if (!S.slug || !items.length) return;
  const done = { add: 0, renamed: [], skipped: 0 };
  for (const [i, x] of items.entries()) {
    toast(`⬆ กำลังโยน ${i + 1}/${items.length} ไฟล์…`, 60000);
    try {
      const r = await api(`projects/${encodeURIComponent(S.slug)}/upload`, { method: "POST", body: await x.file.arrayBuffer(),
        headers: { "X-Filename": encodeURIComponent(x.file.name), "X-Path": encodeURIComponent(x.rel) } });
      const e = r.entry || {};
      if (e.skipped) done.skipped++;
      else { done.add++; if (e.renamed_from) done.renamed.push(`${e.renamed_from} → ${e.name}`); }
    } catch (e) { toast(`❌ ${x.rel}: ${e.message}`, 4000); }
  }
  toast(`เพิ่ม ${done.add} ไฟล์แล้ว` + (done.renamed.length ? ` · ชื่อซ้ำตั้งใหม่ ${done.renamed.length} ไฟล์ (${done.renamed.slice(0, 3).join(", ")}${done.renamed.length > 3 ? " …" : ""})` : "")
    + (done.skipped ? ` · ข้าม ${done.skipped} ไฟล์ (มีไฟล์เนื้อเดียวกันอยู่แล้ว)` : ""), done.renamed.length ? 7000 : 3500);
  refreshProject();
}

async function startJob(kind, text) {
  try {
    if (kind === "generate") await post(`projects/${encodeURIComponent(S.slug)}/meta`, { request: text });
    await post(`projects/${encodeURIComponent(S.slug)}/${kind}`, { text });
    $("#p-request").dataset.dirty = "";
    toast("AI เริ่มทำงานแล้ว — ดูแผงขวา");
    loadStatus();
    setTimeout(refreshProject, 400);
  } catch (e) { toast("❌ " + e.message, 4000); }
}

/* ------------------------------------------------------------------ */
/* หน้าจอ AI (SSE)                                                       */
/* ------------------------------------------------------------------ */
const feed = () => $("#feed");
function addEvent(ev) {
  if (ev.kind === "status") {
    loadStatus();
    if (S.slug && (!ev.project || ev.project === S.slug)) refreshProject();
    loadProjects();
    if (ev.text !== "working") $("#typing").classList.add("hidden");
    return;
  }
  if (S.slug && ev.project && ev.project !== S.slug) return;   // ดูเฉพาะโปรเจกต์ที่เปิดอยู่
  if (ev.kind === "token") {
    if (!$("#opt-tokens").checked) return;
    const t = $("#typing");
    t.classList.remove("hidden");
    t.textContent = (t.textContent + ev.text).slice(-4000);
    t.scrollTop = 1e9;
    return;
  }
  const f = feed();
  const nearBottom = f.scrollHeight - f.scrollTop - f.clientHeight < 80;
  const ts = new Date(ev.t * 1000).toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  if (ev.kind === "file") {        // ยุบ "เขียนไฟล์ ..." ทั้งหมดของรอบนี้เป็นบรรทัดเดียวที่อัปเดตตัวเลข
    if (!addEvent.fileLine || !addEvent.fileLine.isConnected) {
      addEvent.fileLine = document.createElement("div");
      addEvent.fileLine.className = "ev file";
      addEvent.fileCount = 0;
      f.appendChild(addEvent.fileLine);
    }
    addEvent.fileCount++;
    addEvent.fileLine.innerHTML = `<span class="ts">${ts}</span><span class="tx">🔨 เขียนไฟล์ ${addEvent.fileCount} ไฟล์ · ล่าสุด ${esc(ev.text.replace(/^เขียน /, ""))}</span>`;
    if (nearBottom) f.scrollTop = 1e9;
    return;
  }
  addEvent.fileLine = null;
  let el;
  if (ev.kind === "say") {
    el = document.createElement("div");
    el.className = `bubble r-${ev.role}`;
    el.innerHTML = `<div class="who">${ROLE_TH[ev.role] || ev.role}</div>${mc(ev.text)}`;
    if (ev.role !== "planner" || !ev.text.startsWith("กำลังคิด")) $("#typing").textContent = "";
  } else {
    el = document.createElement("div");
    el.className = `ev ${ev.kind}`;
    const who = ev.kind === "step" ? (ROLE_TH[ev.role] || "") + " " : "";
    el.innerHTML = `<span class="ts">${ts}</span><span class="tx">${esc(who)}${mc(ev.text)}</span>`;
  }
  f.appendChild(el);
  while (f.children.length > 600) f.firstChild.remove();
  if (nearBottom) f.scrollTop = 1e9;
}

function connectEvents() {
  const es = new EventSource("/api/events");
  es.onmessage = (m) => { try { addEvent(JSON.parse(m.data)); } catch (e) { console.warn(e); } };
  es.onerror = () => { es.close(); setTimeout(connectEvents, 2000); };
}

/* ------------------------------------------------------------------ */
/* ค้นคว้า / ทดสอบ / ความรู้ / ตั้งค่า                                    */
/* ------------------------------------------------------------------ */
async function loadNotes() {
  const notes = await api("notes");
  $("#notes").innerHTML = notes.length ? notes.map((n) => `<div class="note">${esc(n.text)}</div>`).reverse().join("") : `<p class="muted">ยังไม่มีโน้ต</p>`;
}

async function loadTests() {
  const r = await api("tests");
  if (!r.runs) { $("#test-report").innerHTML = `<p class="muted">ยังไม่เคยทดสอบ</p>`; return; }
  const rows = r.runs.map((x) => `<tr><td>${esc(x.round)}</td><td>${esc(x.planner)}<br><span class="muted small">ตรวจ: ${esc(x.reviewer)}</span></td>
    <td><b>${esc(x.id)}</b><br><span class="muted small">${esc(x.request)}</span></td>
    <td class="${x.pass ? "pass" : "fail"}">${x.pass ? "ผ่าน" : "ไม่ผ่าน"}</td><td>${x.seconds}s<br><span class="muted small">วางแผน ${x.planner_calls} · ตรวจ ${x.reviewer_calls}</span></td>
    <td class="small">${(x.checks || []).map((c) => `<div class="${c.ok ? "" : "lv-error"}">${c.ok ? "✓" : "✗"} ${esc(c.name)}</div>`).join("")}${x.error ? `<div class="lv-error">${esc(x.error)}</div>` : ""}</td></tr>`).join("");
  $("#test-report").innerHTML = `<p>ผ่าน <b>${r.passed}/${r.total}</b> · ${esc(r.finished || "")}</p>
    <table class="rep"><tr><th>รอบ</th><th>โมเดล</th><th>โจทย์</th><th>ผล</th><th>เวลา</th><th>ตรวจอะไรบ้าง</th></tr>${rows}</table>`;
}

async function loadKnowledge() {
  const s = await api("status");
  const k = s.knowledge;
  $("#knowledge-body").innerHTML = `<div class="box"><ul>
    <li>เกมในเครื่อง: <b>${esc(k.game)}</b> — ดึงรายชื่อเสียง ${k.sounds} · พาร์ติเคิล ${k.particles} มาจากเกมจริง + bedrock-samples</li>
    <li>แอดออนตัวอย่างที่ศึกษาจาก Project moon: <b>${k.packs}</b> แพ็ก (อ่านอย่างเดียว ไม่แก้)</li>
    <li>schema ทางการของ Mojang: item / entity ตาม format_version</li>
    <li>@minecraft/server 2.7.0 (จาก npm) — ตัวจำลองเกมรู้ว่ามีเมธอด/อีเวนต์อะไรจริง</li>
    <li>โน้ตที่ค้นจากเว็บ: <b>${k.notes}</b></li></ul></div>
    <p class="muted">อัปเดตความรู้: รัน <code>python agent\\knowledge\\indexer.py</code> (Project moon) / <code>extract_samples.py</code> (bedrock-samples) / <code>extract_vanilla.py</code> (เกมในเครื่อง)</p>`;
}

async function openSettings() {
  const s = await api("status");
  const opt = (sel) => s.models.map((m) => `<option ${m === sel ? "selected" : ""}>${esc(m)}</option>`).join("");
  const v = await modal("⚙ ตั้งค่า", `<div class="form">
    <label>🧠 นักวางแผน (ออกแบบสเปก)<select id="cf-planner">${opt(s.config.planner)}</select></label>
    <label>🔍 ผู้ตรวจ (AI ตัวที่สอง)<select id="cf-reviewer">${opt(s.config.reviewer)}</select></label>
    <label>รอบที่ผู้ตรวจส่งกลับให้แก้ได้<input id="cf-rr" type="number" min="0" max="5" value="${s.config.review_rounds}"></label>
    <label>รอบแก้ตามตัวตรวจกฎ<input id="cf-fr" type="number" min="0" max="6" value="${s.config.fix_rounds}"></label>
    <label>namespace ของไอเทม<input id="cf-ns" value="${esc(s.config.namespace)}"></label>
    <label>ชื่อผู้สร้าง<input id="cf-author" value="${esc(s.config.author)}"></label>
    <label class="check"><input type="checkbox" id="cf-web" ${s.config.allow_web ? "checked" : ""}> ให้ AI ค้นเว็บได้</label>
    <div class="muted small">เครื่องนี้ VRAM 6 GB: โมเดล 35B-A3B รันบน RAM เป็นหลัก (~40-50 tok/s) สลับสองตัวไปมาต้องโหลดใหม่ ~20 วิ</div></div>`,
    [{ text: "ยกเลิก", value: null }, { text: "บันทึก", value: "ok", primary: true }]);
  if (v !== "ok") return;
  await post("config", { planner: $("#cf-planner").value, reviewer: $("#cf-reviewer").value, review_rounds: +$("#cf-rr").value,
    fix_rounds: +$("#cf-fr").value, namespace: $("#cf-ns").value, author: $("#cf-author").value, allow_web: $("#cf-web").checked });
  toast("บันทึกแล้ว");
  loadStatus();
}

/* ------------------------------------------------------------------ */
function bind() {
  $("#btn-settings").onclick = openSettings;
  $("#btn-stop").onclick = () => post("stop").then(() => toast("สั่งหยุดแล้ว"));
  $("#btn-clear").onclick = () => { feed().innerHTML = ""; $("#typing").textContent = ""; };
  $$(".tool").forEach((b) => (b.onclick = () => showView(b.dataset.view)));
  $$(".tab").forEach((t) => (t.onclick = () => {
    $$(".tab").forEach((x) => x.classList.toggle("active", x === t));
    $$(".tab-body").forEach((x) => x.classList.add("hidden"));
    $(`#tab-${t.dataset.tab}`).classList.remove("hidden");
  }));
  $("#p-name").onchange = (e) => post(`projects/${encodeURIComponent(S.slug)}/meta`, { name: e.target.value }).then(loadProjects);
  $("#p-request").oninput = (e) => (e.target.dataset.dirty = "1");
  $("#btn-generate").onclick = () => {
    const t = $("#p-request").value.trim();
    if (!t) return toast("พิมพ์ก่อนว่าอยากได้อะไร");
    startJob(S.project && S.project.spec ? "generate" : "generate", t);
  };
  $("#opt-web").onchange = (e) => post("config", { allow_web: e.target.checked });
  $("#btn-chat").onclick = () => { const t = $("#chat-input").value.trim(); if (t) { $("#chat-input").value = ""; startJob("chat", t); } };
  $("#chat-input").onkeydown = (e) => { if (e.key === "Enter") $("#btn-chat").click(); };
  $("#btn-rebuild").onclick = () => startJob("rebuild", "");
  $("#btn-download").onclick = () => (location.href = `/api/projects/${encodeURIComponent(S.slug)}/download`);
  $("#btn-install").onclick = () => post(`projects/${encodeURIComponent(S.slug)}/install`).then(() => toast("ส่งให้ Minecraft แล้ว — กดนำเข้าในเกม"));
  $("#btn-open").onclick = () => post(`projects/${encodeURIComponent(S.slug)}/open`);
  $("#btn-contentlog").onclick = async () => {
    const r = await api(`projects/${encodeURIComponent(S.slug)}/contentlog`);
    if (!r.file) return modal("ContentLog", `<p>${esc(r.note)}</p>`);
    const when = new Date(r.modified * 1000).toLocaleString("th-TH");
    const rows = r.lines.map((l) => `<li class="${l.level === "error" ? "lv-error" : "lv-warn"}">${l.mine ? "⭐ " : ""}[${esc(l.cat)}] ${esc(l.msg)}</li>`).join("");
    const mine = r.lines.filter((l) => l.mine);
    const v = await modal("📋 เกมแจ้งอะไรบ้าง (ContentLog ล่าสุด)",
      `<p class="muted small">${esc(r.file)} · ${when}<br>⭐ = เกี่ยวกับแพ็กนี้</p>${rows ? `<ul>${rows}</ul>` : "<p>✅ ไม่มี error/warning</p>"}`,
      mine.length ? [{ text: "ปิด", value: null }, { text: "ให้ AI แก้ตามนี้", value: "fix", primary: true }] : [{ text: "ปิด" }], { wide: true });
    if (v === "fix") startJob("chat", "เกมจริงแจ้งปัญหานี้ใน ContentLog แก้สเปกให้หายหน่อย:\n" + mine.slice(0, 12).map((l) => `[${l.cat}] ${l.msg}`).join("\n"));
  };
  $("#btn-delete").onclick = async () => {
    const v = await modal("ลบโปรเจกต์?", `<p>ลบ <b>${esc(S.project.name)}</b> ทั้งโฟลเดอร์ (ไฟล์ที่โยนมา + แพ็กที่สร้าง)</p>`,
      [{ text: "ยกเลิก", value: null }, { text: "ลบ", value: "ok", primary: true }]);
    if (v !== "ok") return;
    await api(`projects/${encodeURIComponent(S.slug)}`, { method: "DELETE" });
    showView("home");
    loadProjects();
  };
  const saveSpec = async (build) => {
    let spec;
    try { spec = JSON.parse($("#spec-editor").value); } catch (e) { $("#spec-result").innerHTML = `<div class="box err">JSON ผิด: ${esc(e.message)}</div>`; return; }
    const r = await post(`projects/${encodeURIComponent(S.slug)}/spec`, { spec });
    $("#spec-result").innerHTML = r.ok ? `<div class="box ok">✅ สเปกถูกต้อง</div>` : `<div class="box err"><h4>ยังผิด</h4><ul>${r.errors.map((e) => `<li>${esc(e)}</li>`).join("")}</ul></div>`;
    if (r.ok && build) startJob("rebuild", "");
    refreshProject();
  };
  $("#btn-spec-save").onclick = () => saveSpec(false);
  $("#btn-spec-build").onclick = () => saveSpec(true);
  $("#btn-research").onclick = async () => {
    const t = $("#research-topic").value.trim();
    if (!t) return;
    try { await post("research", { topic: t }); toast("เริ่มค้นแล้ว — ดูแผงขวา"); } catch (e) { toast("❌ " + e.message); }
  };
  $("#btn-tests").onclick = async () => {
    try { await post("tests", { rounds: +$("#test-rounds").value || 1 }); toast("เริ่มทดสอบ — ใช้เวลานาน ดูแผงขวา/หน้าต่าง cmd"); } catch (e) { toast("❌ " + e.message); }
  };
  const drop = $("#drop");
  $("#file-input").onchange = (e) => { uploadFiles(pickedItems(e.target.files)); e.target.value = ""; };
  $("#folder-input").onchange = (e) => { uploadFiles(pickedItems(e.target.files)); e.target.value = ""; };
  $("#btn-folder").onclick = () => $("#folder-input").click();
  ["dragenter", "dragover"].forEach((n) => drop.addEventListener(n, (e) => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((n) => drop.addEventListener(n, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", (e) => dropItems(e.dataTransfer).then(uploadFiles));
  document.addEventListener("dragover", (e) => e.preventDefault());
  document.addEventListener("drop", (e) => { e.preventDefault(); if (S.view === "project" && e.target.closest(".drop") === null) dropItems(e.dataTransfer).then(uploadFiles); });
}

(async function init() {
  bind();
  // ?embed=quick&project=<slug> = เปิดแค่ฟอร์มสร้างเร็วในแท็บของ v2 (Addon Studio)
  const qs = new URLSearchParams(location.search);
  if (qs.get("embed")) document.body.classList.add("embed");
  await loadStatus();
  await loadProjects();
  connectEvents();
  setInterval(loadStatus, 8000);
  if (qs.get("project")) await openProject(qs.get("project"));
})();
