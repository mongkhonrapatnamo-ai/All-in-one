// แผงล่าง (ปัญหา / OUTPUT / เกมจำลอง) + มุมมองข้าง (ค้นหา / สร้าง / ทดสอบ / ส่วนเสริม / ตั้งค่า)
const Pn = { tab: "problems", out: [], search: { q: "", regex: false, case: false, word: false, res: null }, openTl: new Set() };

/* ================= แผงล่าง ================= */
function showPanel(name, open = true) {
  Pn.tab = name;
  if (open) $("#center").classList.remove("no-panel");
  $$("#panel-tabs [data-panel]").forEach((b) => b.classList.toggle("active", b.dataset.panel === name));
  renderPanel();
}
function renderPanel() {
  const body = $("#panel-body");
  if (Pn.tab === "problems") body.innerHTML = problemsHtml();
  else if (Pn.tab === "output") { body.innerHTML = Pn.out.map(outLine).join(""); body.scrollTop = 1e9; }
  else if (Pn.tab === "sim") body.innerHTML = simHtml();
}

/* ---------- ปัญหา ---------- */
function collectProblems() {
  const list = [];
  const S = monaco?.MarkerSeverity;
  if (S) {
    for (const mk of monaco.editor.getModelMarkers({})) {
      const path = decodeURIComponent(mk.resource.path.slice(1));
      if (path.startsWith("node_modules") || mk.resource.scheme === "aistream") continue;
      list.push({ level: mk.severity >= S.Error ? "error" : mk.severity >= S.Warning ? "warn" : "info", path, line: mk.startLineNumber,
        col: mk.startColumn, msg: mk.message.split("\n")[0], src: mk.owner === "json" ? "schema" : mk.owner });
    }
  }
  for (const i of App.project?.issues || []) {
    if (i.level === "info") continue;
    const path = String(i.file || "").split(" ")[0];
    list.push({ level: i.level, path: App.tree.some((f) => f.path === path) ? path : i.file, msg: i.msg + (i.fix ? ` → ${i.fix}` : ""), src: "ตัวตรวจแพ็ก",
      autofix: AUTOFIX[i.autofix] && App.tree.some((f) => f.path === path) ? i.autofix : "" });
  }
  return list;
}
function problemsHtml() {
  const list = collectProblems();
  updateProblemCount(list);
  if (!list.length) return `<div class="muted" style="padding:8px">✅ ไม่มีปัญหา — ตัวตรวจแพ็กรันตอนกด ▶ สร้าง + ทดสอบ · ไฟล์ที่เปิดอยู่ตรวจตาม schema ทันทีขณะพิมพ์</div>`;
  const by = new Map();
  for (const p of list) (by.get(p.path) || by.set(p.path, []).get(p.path)).push(p);
  const fixable = list.filter((p) => p.autofix).length;
  let h = fixable > 1 ? `<div class="pb-fixall"><button data-fix="*">🔧 แก้ให้ทั้งหมด (${fixable})</button> <span class="muted small">แก้เฉพาะอันที่มีปุ่ม 🔧 · ย้อนได้ด้วย Ctrl+Z ในไฟล์</span></div>` : "";
  for (const [path, items] of by) {
    h += `<div class="pb-file" data-open="${esc(path)}">${fileIcon(path || "")} ${esc(path || "(ทั้งแพ็ก)")} <span class="badge">${items.length}</span></div>`;
    for (const p of items) {
      h += `<div class="pb-row" data-open="${esc(p.path)}" data-line="${p.line || ""}" data-col="${p.col || ""}">
        <span class="${p.level === "error" ? "err" : p.level === "warn" ? "warn" : "muted"}">${p.level === "error" ? "⛔" : p.level === "warn" ? "⚠" : "ℹ"}</span>
        <span>${esc(p.msg)}${p.autofix ? ` <button class="pb-fix" data-fix="${p.autofix}" data-file="${esc(p.path)}">🔧 แก้ให้</button>` : ""}</span>
        <span class="loc">${p.src ? esc(p.src) : ""}${p.line ? ` [${p.line}, ${p.col}]` : ""}</span></div>`;
    }
  }
  return h;
}

/* ---------- แก้ให้ในคลิกเดียว (ตัวตรวจแพ็กบอกชนิดมาใน issue.autofix) ---------- */
const AUTOFIX = {
  attachable_enchanted: {
    th: "เติม enchanted ให้ attachable",
    run: (d) => {
      const a = d?.["minecraft:attachable"]?.description;
      if (!a) return false;
      a.materials ||= {};
      a.textures ||= {};
      let ch = false;
      if (!a.materials.enchanted) { a.materials.enchanted = "entity_alphatest_glint"; ch = true; }
      if (!a.textures.enchanted) { a.textures.enchanted = "textures/misc/enchanted_item_glint"; ch = true; }
      return ch;
    },
  },
};
async function applyAutofix(kind, path, quiet) {
  const fx = AUTOFIX[kind];
  if (!fx) return false;
  const tab = Ed.tabs.find((t) => t.path === path);
  if (tab?.dirty) await saveTab(tab);                       // มีที่พิมพ์ค้างไว้ → บันทึกก่อน ไม่งั้นหาย
  const text = await (await fetch(fsUrl(path))).text();
  let d;
  try { d = parseJsonc(text); } catch { toast(`${path} เป็น JSON ที่อ่านไม่ออก — แก้เองก่อน`, 5000); return false; }
  const done = fx.run(d);
  if (done) {
    const indent = /\n\t+"/.test(text) ? "\t" : (text.match(/\n( +)"/)?.[1].length || 2);   // คงการย่อหน้าเดิมของไฟล์
    await putFile(path, JSON.stringify(d, null, indent) + "\n");
    await reloadOpenFiles();
  }
  App.project.issues = (App.project.issues || []).filter((i) => !(i.autofix === kind && String(i.file).split(" ")[0] === path));
  renderPanel();
  if (!quiet) toast(done ? `🔧 ${fx.th}: ${baseName(path)} แล้ว — กด F5 ตรวจใหม่ได้` : "ไฟล์นี้แก้ไปแล้ว");
  return done;
}
async function autofixAll() {
  const list = collectProblems().filter((p) => p.autofix);
  let n = 0;
  for (const p of list) if (await applyAutofix(p.autofix, p.path, true)) n++;
  toast(`🔧 แก้ให้แล้ว ${n} ไฟล์ — กด F5 ตรวจใหม่ได้`);
}
function updateProblemCount(list = collectProblems()) {
  const e = list.filter((p) => p.level === "error").length, w = list.filter((p) => p.level === "warn").length;
  $("#sb-problems").textContent = `⛔ ${e} ⚠ ${w}`;
  $("#pb-count").textContent = e + w || "";
}

/* ---------- OUTPUT ---------- */
function outLine(ev) {
  const ts = new Date((ev.t || Date.now() / 1000) * 1000).toLocaleTimeString("th-TH", { hour12: false });
  const who = ev.role && ev.kind === "say" ? `[${ev.role}] ` : "";
  return `<div class="out-line ${ev.kind || ""}"><span class="ts">${ts}</span>${esc(who + String(ev.text || "").replace(/§./g, ""))}</div>`;
}
function pushOutput(ev) {
  if (ev.kind === "token" || ev.kind === "status" || ev.kind === "stream") return;
  if (ev.kind === "file") {
    const last = Pn.out[Pn.out.length - 1];
    if (last?.kind === "files") { last.n++; last.text = `🔨 เขียนไฟล์ ${last.n} ไฟล์ · ล่าสุด ${String(ev.text).replace(/^เขียน /, "")}`; }
    else Pn.out.push({ kind: "files", n: 1, t: ev.t, text: `🔨 เขียนไฟล์ 1 ไฟล์ · ${ev.text}` });
  } else Pn.out.push(ev);
  if (Pn.out.length > 800) Pn.out.splice(0, Pn.out.length - 800);
  if (Pn.tab === "output" && !$("#center").classList.contains("no-panel")) {
    const body = $("#panel-body");
    const near = body.scrollHeight - body.scrollTop - body.clientHeight < 60;
    body.innerHTML = Pn.out.map(outLine).join("");
    if (near) body.scrollTop = 1e9;
  }
}

/* ---------- เกมจำลอง ---------- */
const RES = { damage_total: "💥 ดาเมจ", heals: "💚 ฮีล", effects: "🧪 เอฟเฟกต์", particles: "✨ พาร์ติเคิล", sounds: "🔊 เสียง", knockback: "💨 ผลัก",
  impulse: "💨 ดีด", teleports: "🌀 วาร์ป", spawnEntity: "🐺 เสก", explosions: "💣 ระเบิด", fire: "🔥 ติดไฟ", animations: "🕺 ท่า", commands: "⌨ คำสั่ง",
  blocks_set: "🧱 บล็อก", titles: "🔤 ข้อความ", forms: "📜 เมนู", messages: "💬 แชท", properties_set: "👗 เปลี่ยนชุด", items_given: "🎁 ไอเทม",
  durability_used: "🔧 ความทนทาน−", hits: "ตี(ที)" };
const TRIG_TH = { use: "กดใช้", on_hit: "ตีโดน", charge: "ชาร์จ", while_held: "ถือไว้", while_worn: "ใส่ไว้", on_kill: "ฆ่าได้", on_hurt: "โดนตี",
  on_jump: "กระโดด", on_sneak: "ย่อ", low_hp: "เลือดต่ำ" };
const TL_IC = { damage: "💥", heal: "💚", effect: "🧪", particle: "✨", sound: "🔊", spawn: "🐺", push: "💨", teleport: "🌀", explosion: "💣",
  fire: "🔥", animation: "🕺", command: "⌨", block: "🧱", title: "🔤", message: "💬", property: "👗", give: "🎁", drop: "🎁", kill: "☠",
  actionbar: "📝", durability: "🔧" };

function simRow(label, d, key) {
  if (!d) return "";
  const bits = Object.entries(d).filter(([k]) => RES[k]).map(([k, v]) => `${RES[k]} ${v}`);
  const rows = App.project?.playtest?.timeline?.[key] || [];
  const open = Pn.openTl.has(key);
  let h = `<div class="sim-row ${bits.length ? "" : "bad"}"><span class="lbl">${esc(label)}</span><span class="val">${bits.join(" · ") || "⚠ ไม่เกิดอะไร"}</span>
    ${rows.length ? `<button class="icon" data-tl="${esc(key)}">${open ? "▾ ไทม์ไลน์" : "▸ ไทม์ไลน์"}</button>` : ""}</div>`;
  if (open) {
    const by = new Map();
    for (const r of rows) (by.get(r.t) || by.set(r.t, []).get(r.t)).push(r);
    h += `<div class="tl">${[...by].map(([t, list]) => `<div class="tl-row"><span class="tl-t">${(t / 20).toFixed(2)} วิ</span><span>${list.map((r) =>
      `${TL_IC[r.k] || "•"} ${esc(r.d)}${r.k === "damage" ? ` −${r.n}` : r.k === "heal" ? ` +${r.n}` : r.n > 1 ? ` ×${r.n}` : ""}`).join(" · ")}</span></div>`).join("")}</div>`;
  }
  return h;
}
function simHtml() {
  const pt = App.project?.playtest;
  if (!pt) return `<div class="muted" style="padding:8px">ยังไม่ได้ทดลอง — กด ▶ สร้าง + ทดสอบ (F5) ระบบจะกดทุกไอเทม/สกิลในเกมจำลองให้ แล้วโชว์ผลตรงนี้</div>`;
  let h = "";
  for (const [id, d] of Object.entries(pt.items || {})) {
    const trig = Object.keys(TRIG_TH).filter((t) => d[t]);
    if (!trig.length) continue;
    h += `<div class="sim-item"><b>${esc(id)}</b>${trig.map((t) => simRow(TRIG_TH[t], d[t], `${id}|${t}`)).join("")}</div>`;
  }
  const sk = Object.entries(pt.skills || {}), mn = Object.entries(pt.menus || {});
  if (sk.length) h += `<div class="sim-item"><b>สกิล</b>${sk.map(([id, d]) => simRow(id, d, `skill|${id}`)).join("")}</div>`;
  if (mn.length) h += `<div class="sim-item"><b>เมนู</b>${mn.map(([id, d]) => simRow(id, d, `menu|${id}`)).join("")}</div>`;
  const ev = Object.entries(pt.events || {}), st = Object.entries(pt.sets || {});
  if (ev.length) h += `<div class="sim-item"><b>เหตุการณ์ทั้งแพ็ก</b>${ev.map(([i, d]) => simRow(`#${+i + 1}`, d, `event|${i}`)).join("")}</div>`;
  if (st.length) h += `<div class="sim-item"><b>โบนัสเซ็ต</b>${st.map(([i, d]) => simRow(`#${+i + 1}`, d, `set|${i}`)).join("")}</div>`;
  const errs = pt.errors || [];
  if (errs.length) h += `<div class="sim-item"><b class="err">สคริปต์พังในเกมจำลอง</b>${errs.map((e) => `<div class="err small">${esc(e)}</div>`).join("")}</div>`;
  return h || `<div class="muted" style="padding:8px">แพ็กนี้ไม่มีสคริปต์ให้ทดลอง (หรือไม่มีความสามารถที่กดได้)</div>`;
}

function bindPanel() {
  $$("#panel-tabs [data-panel]").forEach((b) => (b.onclick = () => showPanel(b.dataset.panel)));
  $("#panel-close").onclick = () => $("#center").classList.add("no-panel");
  $("#panel-clear").onclick = () => { if (Pn.tab === "output") { Pn.out = []; renderPanel(); } };
  $("#panel-body").addEventListener("click", (e) => {
    const fx = e.target.closest("[data-fix]");
    if (fx) return fx.dataset.fix === "*" ? autofixAll() : applyAutofix(fx.dataset.fix, fx.dataset.file);
    const tl = e.target.closest("[data-tl]");
    if (tl) { Pn.openTl.has(tl.dataset.tl) ? Pn.openTl.delete(tl.dataset.tl) : Pn.openTl.add(tl.dataset.tl); return renderPanel(); }
    const o = e.target.closest("[data-open]");
    if (o && App.tree.some((f) => f.path === o.dataset.open)) openFile(o.dataset.open, { line: +o.dataset.line || undefined, col: +o.dataset.col || 1, preview: false });
  });
  $("#sb-problems").onclick = () => showPanel("problems");
  on("markers", () => { clearTimeout(Pn._mk); Pn._mk = setTimeout(() => (Pn.tab === "problems" ? renderPanel() : updateProblemCount()), 250); });
  on("output", pushOutput);
}

/* ================= มุมมองข้าง ================= */
function renderSearch() {
  const s = Pn.search;
  $("#side-body").innerHTML = `<div class="side-head"><b>ค้นหาในไฟล์</b></div><div class="side-sec">
    <div class="row"><input id="sr-q" class="grow" placeholder="ค้นหา (Enter)" value="${esc(s.q)}">
      <button class="icon ${s.case ? "on" : ""}" id="sr-case" title="ตรงตัวพิมพ์ใหญ่เล็ก">Aa</button><button class="icon ${s.word ? "on" : ""}" id="sr-word" title="ทั้งคำ">ab</button>
      <button class="icon ${s.regex ? "on" : ""}" id="sr-regex" title="Regex">.*</button></div>
    <div class="row"><input id="sr-rep" class="grow" placeholder="แทนที่ด้วย…"><button id="sr-repall" title="แทนที่ทั้งหมดในผลที่เจอ">แทนที่ทั้งหมด</button></div>
    <div id="sr-res" class="small"></div></div>`;
  for (const k of ["case", "word", "regex"]) {
    const b = $(`#sr-${k}`);
    b.style.color = s[k] ? "var(--accent2)" : "";
    b.onclick = () => { s[k] = !s[k]; renderSearch(); runSearch(); };
  }
  const q = $("#sr-q");
  q.onkeydown = (e) => { if (e.key === "Enter") { s.q = q.value; runSearch(); } };
  q.focus();
  $("#sr-repall").onclick = replaceAll;
  if (s.res) drawSearch();
}
async function runSearch() {
  const s = Pn.search;
  if (!App.slug || !s.q) return;
  try {
    s.res = await api(P(`/search?q=${enc(s.q)}&regex=${s.regex ? 1 : 0}&case=${s.case ? 1 : 0}&word=${s.word ? 1 : 0}`));
  } catch (e) { $("#sr-res").innerHTML = `<div class="err">${esc(e.message)}</div>`; return; }
  drawSearch();
}
function drawSearch() {
  const r = Pn.search.res;
  const box = $("#sr-res");
  if (!box) return;
  if (!r.matches.length) { box.innerHTML = `<div class="muted">ไม่เจอ</div>`; return; }
  const by = new Map();
  for (const m of r.matches) (by.get(m.path) || by.set(m.path, []).get(m.path)).push(m);
  box.innerHTML = `<div class="muted">เจอ ${r.matches.length} ที่ ใน ${by.size} ไฟล์${r.truncated ? " (แสดงแค่ส่วนแรก)" : ""}</div>` +
    [...by].map(([path, ms]) => `<div class="pb-file" data-open="${esc(path)}">${fileIcon(path)} ${esc(baseName(path))} <span class="muted">${esc(dirName(path))}</span> <span class="badge">${ms.length}</span></div>` +
      ms.map((m) => `<div class="pb-row" data-open="${esc(path)}" data-line="${m.line}" data-col="${m.col}"><span class="loc">${m.line}</span><span>${esc(m.text)}</span></div>`).join("")).join("");
  box.onclick = (e) => {
    const o = e.target.closest("[data-open]");
    if (o) openFile(o.dataset.open, { line: +o.dataset.line || undefined, col: +o.dataset.col || 1, preview: true });
  };
}
async function replaceAll() {
  const s = Pn.search, rep = $("#sr-rep").value;
  if (!s.res?.matches.length) return toast("ค้นหาก่อน");
  const files = [...new Set(s.res.matches.map((m) => m.path))];
  if (!await confirmBox("แทนที่ทั้งหมด?", `<p>แทนที่ "${esc(s.q)}" → "${esc(rep)}" ใน ${files.length} ไฟล์</p>`, "แทนที่")) return;
  const flags = (s.case ? "" : "i") + "g";
  const rx = new RegExp(s.word ? `\\b(?:${s.regex ? s.q : s.q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})\\b` : s.regex ? s.q : s.q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), flags);
  for (const path of files) {
    const model = await ensureModel(path);
    model.pushEditOperations([], [{ range: model.getFullModelRange(), text: model.getValue().replace(rx, rep) }], () => null);
    const tab = Ed.tabs.find((t) => t.path === path) || { path, model, savedVersion: -1, dirty: true, kind: "text" };
    tab.dirty = true;
    await saveTab(tab);
  }
  toast(`แทนที่แล้วใน ${files.length} ไฟล์`);
  runSearch();
}

/* ---------- สร้าง ---------- */
function renderCreate() {
  const code = App.mode === "code";
  $("#side-body").innerHTML = `<div class="side-head"><b>สร้าง</b></div>
    <div class="side-sec"><h4>⚡ ฟอร์มสร้างเร็ว (ไม่ใช้ AI)</h4>
      <p class="muted small">โยนไฟล์ → จับคู่เป็นไอเทม → เลือกความสามารถ / 🎁 เซ็ตพลัง / 🧱 ตัวต่อพลัง → สร้าง (ไม่กี่วินาที) ไฟล์ที่แก้เองในนี้ไม่ถูกทับ</p>
      <button class="primary" ${!App.slug || code ? "disabled" : ""} onclick="openQuickForm()">เปิดฟอร์มในแท็บ</button>
      ${code ? `<p class="warn small">โปรเจกต์นี้เปิดจากแอดออนเดิม (แก้โค้ดเอง) — ฟอร์มใช้กับโปรเจกต์ที่สร้างในโปรแกรม</p>` : ""}</div>
    <div class="side-sec"><h4>🤖 ให้ AI ออกแบบ</h4>
      <textarea id="cr-req" rows="4" placeholder="เช่น ดาบน้ำแข็ง ดาเมจ 9 ฟันแล้วศัตรูช้าลง 3 วิ มีสกิลยิงลูกน้ำแข็ง"${code ? " disabled" : ""}>${esc(App.project?.request || "")}</textarea>
      <div class="row"><button id="cr-gen" ${!App.slug || code ? "disabled" : ""}>▶ ให้ AI สร้าง</button><button id="cr-chat" ${!App.slug || code ? "disabled" : ""}>💬 สั่งแก้ต่อ</button></div>
      <p class="muted small">ใช้เวลา 2-5 นาที ดูการทำงานที่แผง OUTPUT · ${code ? "โปรเจกต์แก้โค้ดใช้ 🤖 แชทด้านขวาแทน" : "แก้โค้ดตรง ๆ ใช้ 🤖 แชทด้านขวา"}</p></div>
    <div class="side-sec"><h4>🧩 ไฟล์ใหม่จากเทมเพลต <span class="muted small">(🔗 = เติมไฟล์คู่กันที่ขาดให้)</span></h4>${TEMPLATE_GROUPS.map((g) =>
      `<div class="tp-group"><span class="pk ${g.id}">${g.id === "both" ? "BP+RP" : g.id}</span>${esc(g.th.split(" — ")[0])}</div><div class="btn-list">${TEMPLATES.filter((t) => t.pack === g.id).map((t) =>
        `<button data-tp="${t.id}" ${App.slug ? "" : "disabled"} title="${esc(t.pairs ? "คู่กับ: " + t.pairs : "")}">${t.icon} ${esc(t.th)}${t.pairs ? " 🔗" : ""}</button>`).join("")}</div>`).join("")}</div>
    <div class="side-sec"><h4>📦 เปิดแอดออนเดิมมาแก้</h4><div class="btn-list">
      <button onclick="importAddonFile()">เปิดไฟล์ .mcaddon / .mcpack / .zip</button><button onclick="importAddonFolder()">เปิดโฟลเดอร์แพ็กในเครื่อง</button></div>
      <p class="muted small">ก๊อปมาไว้ในโปรเจกต์ใหม่ ต้นฉบับไม่ถูกแก้</p></div>`;
  $$("[data-tp]").forEach((b) => (b.onclick = () => newFromTemplate(undefined, b.dataset.tp)));
  const gen = (kind) => async () => {
    const text = $("#cr-req").value.trim();
    if (!text) return toast("พิมพ์ก่อนว่าอยากได้อะไร");
    try {
      if (kind === "generate") await post(P("/meta"), { request: text });
      await post(P("/" + kind), { text });
      toast("AI เริ่มทำงานแล้ว — ดูที่แผง OUTPUT");
      showPanel("output");
    } catch (e) { toast("❌ " + e.message, 5000); }
  };
  $("#cr-gen").onclick = gen("generate");
  $("#cr-chat").onclick = gen("chat");
}
function openQuickForm() {
  if (!App.slug) return;
  const url = `/v1/?embed=quick&project=${enc(App.slug)}`;
  openSpecial("quick", "⚡ ฟอร์มสร้างเร็ว", `<iframe class="frame" src="${url}"></iframe>`);
}

/* ---------- ทดสอบ / ส่งเข้าเกม ---------- */
function renderBuild() {
  const p = App.project;
  const last = p ? { ok: p.status === "ok", err: (p.issues || []).filter((i) => i.level === "error").length, warn: (p.issues || []).filter((i) => i.level === "warn").length } : null;
  $("#side-body").innerHTML = `<div class="side-head"><b>สร้าง ทดสอบ ส่งเข้าเกม</b></div>
    <div class="side-sec"><button class="primary" style="width:100%" onclick="runBuild()" ${App.slug ? "" : "disabled"}>▶ สร้าง + ทดสอบ <kbd>F5</kbd></button>
      <p class="muted small">${App.mode === "code" ? "โปรเจกต์แก้โค้ดเอง: ตรวจตามที่เป็น (schema ทางการ + กฎ + กดทุกสกิลในเกมจำลอง) แล้ว zip" : "มีสเปก: สร้างไฟล์จากฟอร์ม/AI (ไฟล์ที่แก้เองไม่ถูกทับ) → ตรวจ → ทดลองเล่น → zip"}</p>
      ${last ? `<div class="card small">ครั้งล่าสุด: ${last.ok ? `<span class="ok">ผ่าน ✓</span>` : p.status === "new" ? "ยังไม่ได้สร้าง" : `<span class="err">มีปัญหา</span>`} · ⛔ ${last.err} · ⚠ ${last.warn}
        <br><a href="#" onclick="showPanel('problems');return false">ดูปัญหา</a> · <a href="#" onclick="showPanel('sim');return false">ดูผลเกมจำลอง</a></div>` : ""}</div>
    <div class="side-sec"><h4>📦 ส่งเข้าเกม</h4><div class="btn-list">
      <button onclick="location.href='/api/'+P('/download')" ${p?.mcaddon ? "" : "disabled"}>⬇ ดาวน์โหลด .mcaddon</button>
      <button onclick="post(P('/install')).then(()=>toast('ส่งให้ Minecraft แล้ว — กดนำเข้าในเกม'))" ${p?.mcaddon ? "" : "disabled"}>🎮 นำเข้า Minecraft (เปิดไฟล์ .mcaddon)</button>
      <button onclick="post(P('/open'))" ${App.slug ? "" : "disabled"}>📂 เปิดโฟลเดอร์โปรเจกต์</button></div></div>
    <div class="side-sec"><h4>🔴 Live Sync (แบบ Live Server)</h4>
      <label class="row"><span class="switch"><input type="checkbox" id="bd-live" ${Settings.ext.liveSync ? "checked" : ""}><span></span></span> ซิงก์เข้าเกมทุกครั้งที่บันทึก/สร้าง</label>
      <p class="muted small">ก๊อปแพ็กไปโฟลเดอร์ development ของเกม — ในเกมเปิดแพ็กในโลกครั้งแรก แล้วต่อไปแก้แล้วพิมพ์ <code>/reload</code> (สคริปต์/ฟังก์ชัน) หรือออกเข้าโลกใหม่ (RP)</p>
      <button onclick="liveSyncNow(true)" ${App.slug ? "" : "disabled"}>⟳ ซิงก์ตอนนี้</button> <span id="bd-live-msg" class="muted small"></span></div>
    <div class="side-sec"><h4>📋 เกมบ่นอะไร (ContentLog)</h4><p class="muted small">หลังเข้าเกมทดสอบแล้ว อ่าน error จากเกมจริง (ต้องเปิด Content Log ใน Settings › Creator)</p>
      <button onclick="readContentLog()" ${App.slug ? "" : "disabled"}>อ่าน ContentLog</button></div>`;
  $("#bd-live").onchange = (e) => { Settings.ext.liveSync = e.target.checked; saveSettings(); updateLiveBadge(); if (e.target.checked) liveSyncNow(true); };
}

async function readContentLog() {
  const r = await api(P("/contentlog"));
  if (!r.file) return toast(r.note || "ไม่เจอ ContentLog", 5000);
  const lines = r.lines || [];
  Pn.out.push({ kind: "step", text: `📋 ContentLog ${r.file} (${new Date(r.modified * 1000).toLocaleString("th-TH")}) — ${lines.length} บรรทัด (⭐ = แพ็กนี้)` });
  for (const l of lines) Pn.out.push({ kind: l.level === "error" ? "error" : "warn", text: `${l.mine ? "⭐ " : ""}[${l.cat}] ${l.msg}` });
  if (!lines.length) Pn.out.push({ kind: "ok", text: "✅ ไม่มี error/warning" });
  showPanel("output");
}

/* ---------- ส่วนเสริม ---------- */
const EXTENSIONS = [
  { id: "schema", ic: "🧩", nm: "Bedrock Schema (ทางการ)", ds: "เติมคำ + ขีดเส้นแดงตาม schema ของ Mojang ตาม format_version (item / entity / particle) + schema ของไฟล์อื่น ๆ", by: "Mojang schemas · built-in" },
  { id: "addonIds", ic: "🔗", nm: "Addon IntelliSense", ds: "เติมชื่อที่มีจริง: texture, geometry, animation, render controller, เสียง, พาร์ติเคิล, ไอเทม — ทั้งในแพ็กและของเกม", by: "Moonveil Bunny" },
  { id: "molang", ic: "🧮", nm: "Molang IntelliSense", ds: "พิมพ์ q. / v. / c. / math. แล้วขึ้น query ทั้งหมด (จากเอกสารทางการ) พร้อมคำอธิบายไทย", by: "Moonveil Bunny" },
  { id: "scriptTypes", ic: "📘", nm: "Script API Types", ds: "เติมคำ + เช็คชนิดใน .js ด้วย typings ของ @minecraft/server / server-ui (เวอร์ชันเดียวกับที่ใช้)", by: "npm @minecraft/*" },
  { id: "errorLens", ic: "🔎", nm: "Error Lens", ds: "โชว์ข้อความ error/warning ท้ายบรรทัดเลย ไม่ต้องเอาเมาส์ชี้", by: "แบบ usernamehw.errorlens" },
  { id: "bracketColors", ic: "🌈", nm: "Bracket Pair Colorizer", ds: "วงเล็บคู่เดียวกันสีเดียวกัน + เส้นนำ", by: "built-in" },
  { id: "indentGuides", ic: "📏", nm: "Indent Guides", ds: "เส้นย่อหน้า", by: "built-in" },
  { id: "autoCloseTag", ic: "🏷", nm: "Auto Close Tag", ds: "พิมพ์ <tag> แล้วเติม </tag> ให้ (HTML/XML)", by: "แบบ Jun Han" },
  { id: "autoRenameTag", ic: "🔁", nm: "Auto Rename Tag", ds: "แก้ชื่อแท็กเปิด แท็กปิดเปลี่ยนตาม (HTML/XML)", by: "แบบ Jun Han" },
  { id: "autoCommentBlocks", ic: "💬", nm: "Auto Comment Blocks", ds: "พิมพ์ /** แล้ว Enter ได้กล่องคอมเมนต์ + ต่อ // ให้เองตอนขึ้นบรรทัด", by: "แบบ kky" },
  { id: "autoSaveWindow", ic: "💾", nm: "Auto-Save on Window Change", ds: "สลับไปหน้าต่างอื่น (เช่น เข้าเกม) แล้วบันทึกทุกไฟล์ให้เอง", by: "แบบ Yurii Zaporozhchenko" },
  { id: "liveSync", ic: "🔴", nm: "Live Sync (Live Server สำหรับแอดออน)", ds: "บันทึก/สร้างเมื่อไหร่ ก๊อปแพ็กเข้าโฟลเดอร์ development ของเกมให้ทันที แล้วพิมพ์ /reload ในเกม", by: "Moonveil Bunny" },
  { id: "imagePreview", ic: "🖼", nm: "Image Preview", ds: "คลิกรูปแล้วเห็นรูปพร้อมขนาด (ไม่เบลอ แบบพิกเซล)", by: "built-in" },
  { id: "templates", ic: "📦", nm: "Addon Templates", ds: "สร้างไฟล์ใหม่จากเทมเพลตที่ใช้ได้จริง: ไอเทม เอนทิตี้ attachable อนิเมชัน สูตร ของดรอป บล็อก พาร์ติเคิล สคริปต์", by: "Moonveil Bunny" },
  { id: "aiChat", ic: "🤖", nm: "AI Chat (แอดออน)", ds: "แชทถาม/สั่งเขียนโค้ด รู้ไฟล์ที่เปิดอยู่ + ปัญหาที่ตัวตรวจเจอ แทรกโค้ดลงไฟล์ได้ในคลิกเดียว (Ctrl+L)", by: "Ollama · ในเครื่อง" },
  { id: "aiInline", ic: "✨", nm: "AI Inline (แบบ Copilot)", ds: "เดาโค้ดต่อให้ขณะพิมพ์เป็นตัวจาง ๆ กด Tab รับ (ต้องมีโมเดลเล็กสำหรับเขียนโค้ด — ดูในตั้งค่า)", by: "Ollama · ในเครื่อง" },
];
function renderExtensions() {
  $("#side-body").innerHTML = `<div class="side-head"><b>ส่วนเสริม</b><span class="muted">${EXTENSIONS.filter((x) => Settings.ext[x.id]).length}/${EXTENSIONS.length} เปิด</span></div>` +
    EXTENSIONS.map((x) => `<div class="ext ${Settings.ext[x.id] ? "" : "off"}"><div class="ico">${x.ic}</div><div class="nm">${esc(x.nm)}</div>
      <label class="switch" title="เปิด/ปิด"><input type="checkbox" data-ext="${x.id}" ${Settings.ext[x.id] ? "checked" : ""}><span></span></label>
      <div class="ds">${esc(x.ds)}</div><div class="by">${esc(x.by)}</div></div>`).join("");
  $$("[data-ext]").forEach((c) => (c.onchange = () => {
    Settings.ext[c.dataset.ext] = c.checked;
    saveSettings();
    renderExtensions();
    if (c.dataset.ext === "liveSync") { updateLiveBadge(); if (c.checked) liveSyncNow(true); }
    if (c.dataset.ext.startsWith("ai")) emit("ai-settings");
  }));
}

/* ---------- ตั้งค่า ---------- */
function renderSettings() {
  const S = Settings;
  const sel = (id, v, opts) => `<select data-set="${id}">${opts.map(([k, t]) => `<option value="${k}" ${String(v) === String(k) ? "selected" : ""}>${esc(t)}</option>`).join("")}</select>`;
  const chk = (id, v, t) => `<label class="row"><span class="switch"><input type="checkbox" data-set="${id}" ${v ? "checked" : ""}><span></span></span> ${esc(t)}</label>`;
  $("#side-body").innerHTML = `<div class="side-head"><b>ตั้งค่า</b></div><div class="side-sec">
    <h4>ตัวแก้โค้ด</h4>
    <div class="set-row"><label>ขนาดตัวอักษร</label><input type="number" data-set="fontSize" value="${S.fontSize}" min="9" max="32"></div>
    <div class="set-row"><label>ย่อหน้า (ช่องว่าง)</label>${sel("tabSize", S.tabSize, [[2, "2"], [4, "4"]])}</div>
    <div class="set-row"><label>ตัดบรรทัด</label>${sel("wordWrap", S.wordWrap, [["off", "ไม่ตัด"], ["on", "ตัดตามจอ"], ["bounded", "ตัดที่ 80"]])}</div>
    <div class="set-row"><label>เลขบรรทัด</label>${sel("lineNumbers", S.lineNumbers, [["on", "ปกติ"], ["relative", "นับจากเคอร์เซอร์"], ["off", "ไม่แสดง"]])}</div>
    ${chk("minimap", S.minimap, "แผนที่ย่อ (minimap)")}${chk("stickyScroll", S.stickyScroll, "หัวข้อค้างด้านบน (sticky scroll)")}
    ${chk("fontLigatures", S.fontLigatures, "ตัวอักษรเชื่อม (=> !==)")}${chk("smoothScroll", S.smoothScroll, "เลื่อนนุ่ม")}
    <h4>บันทึก</h4>
    <div class="set-row"><label>บันทึกอัตโนมัติ</label>${sel("autoSave", S.autoSave, [["afterDelay", "หลังหยุดพิมพ์"], ["onFocusChange", "เมื่อออกจากตัวแก้"], ["onWindowChange", "เมื่อสลับหน้าต่าง"], ["off", "ปิด (Ctrl+S เอง)"]])}</div>
    <div class="set-row"><label>หยุดพิมพ์กี่มิลลิวินาทีแล้วบันทึก</label><input type="number" data-set="autoSaveDelay" value="${S.autoSaveDelay}" min="200" max="10000" step="100"></div>
    ${chk("formatOnSave", S.formatOnSave, "จัดรูปแบบตอนบันทึก (Ctrl+S)")}${chk("formatOnPaste", S.formatOnPaste, "จัดรูปแบบตอนวาง")}
    <h4>สคริปต์</h4>${chk("checkJs", S.checkJs, "เช็คชนิดใน .js แบบเข้ม (ขีดเส้นใต้เมื่อเรียก API ผิด — เหมือนใส่ // @ts-check ใน VS Code)")}
    <h4>AI</h4><div id="set-ai" class="small muted">กำลังเช็ค Ollama…</div></div>`;
  $$("[data-set]").forEach((el) => (el.onchange = () => {
    const k = el.dataset.set;
    Settings[k] = el.type === "checkbox" ? el.checked : el.type === "number" ? Number(el.value) : isNaN(el.value) || k === "wordWrap" ? el.value : Number(el.value);
    saveSettings();
  }));
  renderAiSettings();
}
