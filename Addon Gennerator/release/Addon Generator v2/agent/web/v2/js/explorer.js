// ต้นไม้ไฟล์ (แบบ VS Code): เปิด · สร้าง · เปลี่ยนชื่อ · ลบ · ทำซ้ำ · ลากไฟล์มาวาง · เทมเพลต · ปุ่มลัด (Del / Ctrl+C X V D Z / F2 / ลูกศร)
const Ex = {
  open: new Set(["BP", "RP"]),
  sel: null,             // ตัวที่โฟกัสอยู่ (ลูกศรขยับตัวนี้)
  multi: new Set(),      // ที่เลือกไว้ทั้งหมด (Ctrl+คลิก / Shift+คลิก / Shift+ลูกศร)
  anchor: null,          // จุดเริ่มของ Shift+เลือกช่วง
  rows: [],              // path ที่เห็นในต้นไม้ตามลำดับ
  clip: null,            // { mode: "copy" | "cut", paths, slug }
  undo: [],              // ย้อนได้ (Ctrl+Z): delete / move / create
  typed: "", typedT: 0,  // พิมพ์ตัวอักษรกระโดดไปไฟล์
};
function selectOnly(path) { Ex.sel = Ex.anchor = path; Ex.multi = new Set(path ? [path] : []); }

async function loadTree() {
  if (!App.slug) return;
  const r = await api(P("/tree"));
  App.tree = r.files;
  App.mode = r.mode;
  App.packName = r.pack_name;
  App.hasSpec = r.has_spec;
  const saved = store("open:" + App.slug);
  if (saved) Ex.open = new Set(saved);
  if (App.view === "explorer") renderExplorer();
  emit("tree");
}

function buildTree() {
  const root = { name: "", path: "", dir: true, kids: new Map() };
  for (const f of App.tree) {
    const parts = f.path.split("/");
    let node = root;
    parts.forEach((part, i) => {
      const path = parts.slice(0, i + 1).join("/");
      if (!node.kids.has(part)) node.kids.set(part, { name: part, path, dir: i < parts.length - 1 || !!f.dir, kids: new Map() });
      node = node.kids.get(part);
      if (i === parts.length - 1) Object.assign(node, { size: f.size, manual: f.manual, dir: !!f.dir });
    });
  }
  return root;
}

const ROOT_TH = { BP: "BP · Behavior pack", RP: "RP · Resource pack", input: "input · ไฟล์ที่โยนมา (วัตถุดิบ)" };

function renderExplorer() {
  const box = $("#side-body");
  if (!App.slug) {
    box.innerHTML = `<div class="side-head"><b>Explorer</b></div><div class="side-sec"><p class="muted">ยังไม่ได้เปิดโปรเจกต์</p>
      <div class="btn-list"><button onclick="projectMenu()">📁 เปิด / สร้างโปรเจกต์</button><button onclick="importAddonFile()">📦 เปิดแอดออน (.mcaddon/.mcpack)</button></div></div>`;
    return;
  }
  const tree = buildTree();
  if (typeof Live !== "undefined" && Live.follow) {       // ตามดู AI: เปิดโฟลเดอร์ที่มีไฟล์เพิ่งถูกเขียน ให้เห็นไฟล์โผล่มา
    for (const [p, t] of Live.fresh) {
      if (Date.now() - t > 4000) continue;
      const parts = p.split("/");
      for (let i = 1; i < parts.length; i++) Ex.open.add(parts.slice(0, i).join("/"));
    }
  }
  box.innerHTML = `<div class="side-head"><b title="${esc(App.packName)}">${esc(App.packName || App.slug)}</b>
    <button class="icon" title="ไฟล์ใหม่ (Alt+N)" onclick="newFile()">📄</button><button class="icon" title="โฟลเดอร์ใหม่" onclick="newFolder()">📁</button>
    <button class="icon" title="สร้างจากเทมเพลต" onclick="newFromTemplate()">🧩</button><button class="icon" title="โยนไฟล์ / ทั้งโฟลเดอร์เข้า (ลากมาวางในต้นไม้ก็ได้)" onclick="uploadMenu(event)">⬆</button>
    <button class="icon" title="รีเฟรช" onclick="loadTree()">⟳</button><button class="icon" title="ยุบทั้งหมด" onclick="Ex.open=new Set();renderExplorer()">⊟</button>
    <button class="icon" title="ปุ่มลัด" onclick="showShortcuts('explorer')">⌨</button></div>
    <div class="tree" id="tree" tabindex="0"></div>`;
  const el = $("#tree");
  const order = ["BP", "RP", "input"];
  const roots = [...tree.kids.values()].sort((a, b) => order.indexOf(a.name) - order.indexOf(b.name));
  const rows = [];
  Ex.rows = [];
  const exists = new Set(App.tree.map((f) => f.path));
  Ex.multi = new Set([...Ex.multi].filter((p) => exists.has(p)));     // ไฟล์ที่หายไปแล้ว (ลบ/ย้าย) ไม่ค้างในที่เลือก
  const walk = (n, depth) => {
    rows.push(nodeHtml(n, depth));
    Ex.rows.push(n.path);
    if (n.dir && Ex.open.has(n.path)) {
      const kids = [...n.kids.values()].sort((a, b) => (b.dir - a.dir) || a.name.localeCompare(b.name));
      for (const k of kids) walk(k, depth + 1);
      if (!kids.length) rows.push(`<div class="empty" style="padding-left:${(depth + 1) * 12 + 22}px">(ว่าง)</div>`);
    }
  };
  for (const r of roots) walk(r, 0);
  el.innerHTML = rows.join("");
  bindTree(el);
  if (Ex.refocus) { Ex.refocus = false; el.focus({ preventScroll: true }); }
}

function nodeHtml(n, depth) {
  const isRoot = depth === 0;
  const open = Ex.open.has(n.path);
  const label = isRoot ? ROOT_TH[n.name] || n.name : n.name;
  const wrote = typeof Live !== "undefined" && Live.fresh.get(n.path);
  const fresh = wrote && Date.now() - wrote < 3000;
  const tag = (n.manual && App.hasSpec ? `<span class="tag man" title="แก้เองแล้ว — สร้างใหม่จากฟอร์ม/AI จะไม่ทับไฟล์นี้">✎</span>` : "") +
    (fresh ? `<span class="tag new" title="เพิ่งถูกเขียน">●</span>` : "");
  const cls = (Ex.multi.has(n.path) ? " sel" : "") + (Ex.sel === n.path ? " cur" : "") + (fresh ? " fresh" : "") +
    (Ex.clip?.mode === "cut" && Ex.clip.slug === App.slug && Ex.clip.paths.includes(n.path) ? " cut" : "");
  return `<div class="node${isRoot ? " root" : ""}${cls}" data-path="${esc(n.path)}" data-dir="${n.dir ? 1 : 0}" draggable="${!isRoot}"
    style="padding-left:${depth * 12 + 6}px"><span class="tw">${n.dir ? (open ? "▾" : "▸") : ""}</span>${n.dir ? `<span class="fi other">${open ? "📂" : "📁"}</span>` : fileIcon(n.path)}
    <span class="nm">${esc(label)}</span>${tag}</div>`;
}

const isDirPath = (p) => !p.includes("/") || !!App.tree.find((f) => f.path === p)?.dir;
/** ที่เลือกไว้ (ตัดลูกที่อยู่ในโฟลเดอร์ที่เลือกด้วยออก + ไม่เอาราก BP/RP/input) */
function selTop() {
  const list = [...Ex.multi].filter((p) => p.includes("/"));
  return list.filter((p) => !list.some((q) => q !== p && p.startsWith(q + "/")));
}
/** วาดแค่ไฮไลต์ (ไม่วาดต้นไม้ใหม่ทั้งหมด — ลูกศรกดรัว ๆ ได้ลื่น) */
function paintSel(scroll = true) {
  const el = $("#tree");
  if (!el) return;
  for (const n of $$(".node", el)) {
    n.classList.toggle("sel", Ex.multi.has(n.dataset.path));
    n.classList.toggle("cur", n.dataset.path === Ex.sel);
  }
  if (scroll) $(".node.cur", el)?.scrollIntoView({ block: "nearest" });
}
function toggleFolder(path, open = !Ex.open.has(path)) {
  open ? Ex.open.add(path) : Ex.open.delete(path);
  store("open:" + App.slug, [...Ex.open]);
  Ex.refocus = document.activeElement?.id === "tree";
  renderExplorer();
}

function bindTree(el) {
  el.onmousedown = () => { Ex.refocus = false; };
  el.onclick = (e) => {
    const n = e.target.closest(".node");
    el.focus({ preventScroll: true });                        // คลิกแล้วต้นไม้รับปุ่มลัดได้ (Del / Ctrl+C …)
    if (!n) return;
    const path = n.dataset.path;
    if (e.ctrlKey || e.metaKey) {                             // Ctrl+คลิก = เลือกเพิ่ม/เอาออก
      Ex.multi.has(path) ? Ex.multi.delete(path) : Ex.multi.add(path);
      Ex.sel = Ex.anchor = path;
      return paintSel(false);
    }
    if (e.shiftKey && Ex.anchor) {                            // Shift+คลิก = เลือกเป็นช่วง
      const a = Ex.rows.indexOf(Ex.anchor), b = Ex.rows.indexOf(path);
      if (a >= 0 && b >= 0) Ex.multi = new Set(Ex.rows.slice(Math.min(a, b), Math.max(a, b) + 1));
      Ex.sel = path;
      return paintSel(false);
    }
    selectOnly(path);
    if (n.dataset.dir === "1") toggleFolder(path);
    else { paintSel(false); openFile(path, { preview: true }); }
  };
  el.ondblclick = (e) => {
    const n = e.target.closest(".node");
    if (n && n.dataset.dir !== "1") openFile(n.dataset.path, { preview: false });
  };
  el.oncontextmenu = (e) => {
    e.preventDefault();
    const n = e.target.closest(".node");
    const path = n?.dataset.path || "BP";
    if (!Ex.multi.has(path)) selectOnly(path);               // คลิกขวานอกที่เลือกไว้ = เลือกตัวนั้นตัวเดียว
    else Ex.sel = path;
    paintSel(false);
    el.focus({ preventScroll: true });
    const isDir = !n || n.dataset.dir === "1";
    const folder = isDir ? path : dirName(path);
    const isRoot = !path.includes("/");
    const many = selTop().length > 1;
    const clip = Ex.clip?.slug === App.slug ? Ex.clip : null;
    menu(e.clientX, e.clientY, [
      { label: "📄 ไฟล์ใหม่…", key: "Alt+N", run: () => newFile(folder) }, { label: "📁 โฟลเดอร์ใหม่…", run: () => newFolder(folder) },
      { label: "🧩 สร้างจากเทมเพลต…", run: () => newFromTemplate(folder) }, { label: "⬆ โยนไฟล์เข้ามาที่นี่…", run: () => pickUpload(folder) },
      { label: "📂 โยนทั้งโฟลเดอร์เข้ามาที่นี่…", run: () => pickUpload(folder, true) },
      { label: `📦 manifest ของ ${/^(BP|RP)/.test(folder) ? folder.split("/")[0] : "แพ็ก"}…`, disabled: !/^(BP|RP)/.test(folder), run: () => newManifest(folder) }, "-",
      { label: "เปิด", key: "Enter", disabled: isDir, run: () => openFile(path, { preview: false }) },
      { label: many ? `คัดลอก ${selTop().length} รายการ` : "คัดลอก", key: "Ctrl+C", disabled: isRoot, run: () => clipSel("copy") },
      { label: many ? `ตัด ${selTop().length} รายการ` : "ตัด", key: "Ctrl+X", disabled: isRoot, run: () => clipSel("cut") },
      { label: clip ? `วาง (${clip.paths.length} รายการ)` : "วาง", key: "Ctrl+V", disabled: !clip, run: () => pasteClip(folder) },
      { label: "ทำซ้ำ", key: "Ctrl+D", disabled: isRoot, run: () => duplicateSel() },
      { label: "เปลี่ยนชื่อ…", key: "F2", disabled: isRoot || many, run: () => renameNode(path) },
      { label: many ? `ลบ ${selTop().length} รายการ` : "ลบ", key: "Del", disabled: isRoot, run: () => deleteSel() },
      { label: Ex.undo.length ? `ย้อนกลับ: ${Ex.undo[Ex.undo.length - 1].th}` : "ย้อนกลับ", key: "Ctrl+Z", disabled: !Ex.undo.length, run: () => undoFs() }, "-",
      { label: "คัดลอก path", key: "Shift+Alt+C", run: () => copyPaths() },
      { label: "ดาวน์โหลด", disabled: isDir, run: () => { const a = document.createElement("a"); a.href = fsUrl(path); a.download = baseName(path); a.click(); } },
    ]);
  };
  el.onkeydown = treeKey;
  // ลากย้ายไฟล์ในต้นไม้ (ลากตัวที่เลือกไว้หลายตัวได้) / ลากไฟล์จากเครื่องมาวาง
  el.ondragstart = (e) => {
    const n = e.target.closest(".node");
    if (!n) return;
    if (!Ex.multi.has(n.dataset.path)) { selectOnly(n.dataset.path); paintSel(false); }
    e.dataTransfer.setData("text/studio-path", JSON.stringify(selTop()));
  };
  el.ondragover = (e) => {
    const n = e.target.closest(".node");
    e.preventDefault();
    $$(".node.drop", el).forEach((x) => x.classList.remove("drop"));
    if (n) (n.dataset.dir === "1" ? n : el.querySelector(`.node[data-path="${CSS.escape(dirName(n.dataset.path))}"]`))?.classList.add("drop");
  };
  el.ondragleave = () => $$(".node.drop", el).forEach((x) => x.classList.remove("drop"));
  el.ondrop = async (e) => {
    e.preventDefault();
    e.stopPropagation();
    $$(".node.drop", el).forEach((x) => x.classList.remove("drop"));
    const n = e.target.closest(".node");
    const folder = n ? (n.dataset.dir === "1" ? n.dataset.path : dirName(n.dataset.path)) : "input";
    const moved = e.dataTransfer.getData("text/studio-path");
    if (moved) return moveTo(JSON.parse(moved), folder, "ย้าย");
    if (e.dataTransfer.files.length) uploadTo(folder, await dropItems(e.dataTransfer));
  };
}

function revealInTree(path, keepMulti = false) {
  const parts = path.split("/");
  for (let i = 1; i < parts.length; i++) Ex.open.add(parts.slice(0, i).join("/"));
  if (keepMulti) Ex.sel = path; else selectOnly(path);
  store("open:" + App.slug, [...Ex.open]);
  showView("explorer");
  setTimeout(() => $(`.node[data-path="${CSS.escape(path)}"]`)?.scrollIntoView({ block: "center" }), 30);
}

/* ---------- ปุ่มลัดในต้นไม้ไฟล์ (ต้องคลิกที่ต้นไม้ก่อน — ในตัวแก้โค้ด Ctrl+C/V/Z เป็นของข้อความตามปกติ) ---------- */
function treeKey(e) {
  if (e.target.id !== "tree") return;
  const k = keyOf(e), c = e.ctrlKey || e.metaKey;
  const stop = () => { e.preventDefault(); e.stopPropagation(); };
  const rows = Ex.rows, i = rows.indexOf(Ex.sel);
  const cur = i >= 0 ? Ex.sel : null, dir = cur && isDirPath(cur);
  const go = (j, extend) => {
    j = Math.max(0, Math.min(rows.length - 1, j));
    const p = rows[j];
    if (!p) return;
    Ex.sel = p;
    if (extend && Ex.anchor && rows.includes(Ex.anchor)) {
      const a = rows.indexOf(Ex.anchor);
      Ex.multi = new Set(rows.slice(Math.min(a, j), Math.max(a, j) + 1));
    } else { Ex.anchor = p; Ex.multi = new Set([p]); }
    paintSel();
  };
  if (k === "arrowdown") { stop(); return go(i + 1, e.shiftKey); }
  if (k === "arrowup") { stop(); return go(i < 0 ? 0 : i - 1, e.shiftKey); }
  if (k === "home") { stop(); return go(0, e.shiftKey); }
  if (k === "end") { stop(); return go(rows.length - 1, e.shiftKey); }
  if (k === "pagedown" || k === "pageup") { stop(); return go(i + (k === "pagedown" ? 15 : -15), e.shiftKey); }
  if (k === "arrowright") { stop(); if (dir) Ex.open.has(cur) ? go(i + 1) : toggleFolder(cur, true); return; }
  if (k === "arrowleft") {
    stop();
    if (dir && Ex.open.has(cur)) toggleFolder(cur, false);
    else if (cur?.includes("/")) { selectOnly(dirName(cur)); paintSel(); }
    return;
  }
  if (k === "enter") { stop(); if (cur) dir ? toggleFolder(cur) : openFile(cur, { preview: false }); return; }
  if (k === " ") { stop(); if (cur) dir ? toggleFolder(cur) : openFile(cur, { preview: true }); return; }
  if (k === "f2") { stop(); if (cur?.includes("/")) renameNode(cur); return; }
  if (k === "delete" || (e.metaKey && k === "backspace")) { stop(); return deleteSel(); }
  if (e.shiftKey && e.altKey && k === "c") { stop(); return copyPaths(); }
  if (c && !e.shiftKey && !e.altKey) {
    if (k === "c") { stop(); return clipSel("copy"); }
    if (k === "x") { stop(); return clipSel("cut"); }
    if (k === "v") { stop(); return pasteClip(); }
    if (k === "d") { stop(); return duplicateSel(); }
    if (k === "z") { stop(); return undoFs(); }
    if (k === "a") { stop(); Ex.multi = new Set(rows.filter((p) => p.includes("/"))); return paintSel(false); }
  }
  if (k === "escape") {
    stop();
    if (Ex.clip) { Ex.clip = null; Ex.refocus = true; renderExplorer(); }
    Ex.multi = new Set(cur ? [cur] : []);
    return paintSel(false);
  }
  // พิมพ์ตัวอักษร = กระโดดไปไฟล์/โฟลเดอร์ที่ชื่อขึ้นต้นด้วยตัวนั้น (พิมพ์ต่อกันเร็ว ๆ = หลายตัวอักษร)
  if (e.key.length === 1 && !c && !e.altKey && /\S/.test(e.key)) {
    stop();
    const now = Date.now();
    Ex.typed = (now - Ex.typedT < 700 ? Ex.typed : "") + e.key.toLowerCase();
    Ex.typedT = now;
    const from = Ex.typed.length > 1 ? Math.max(i, 0) : i + 1;
    for (let d = 0; d < rows.length; d++) {
      const j = (from + d) % rows.length;
      if (baseName(rows[j]).toLowerCase().startsWith(Ex.typed)) return go(j);
    }
  }
}

/** ชื่อว่างสำหรับวาง/ทำซ้ำ/ย้าย — ไม่ทับของเดิม: copy → ชื่อ_copy, ชื่อ_copy2 … · move → ชื่อ_2, ชื่อ_3 … */
function freeName(path, taken, tag = "copy") {
  if (!taken.has(path)) return path;
  const d = dirName(path), [stem, ex] = splitName(baseName(path));
  for (let i = tag === "copy" ? 1 : 2; ; i++) {
    const p = `${d}/${stem}${tag === "copy" ? `_copy${i > 1 ? i : ""}` : `_${i}`}${ex}`;
    if (!taken.has(p)) return p;
  }
}
/** จบชุดคำสั่งไฟล์: จดไว้ให้ Ctrl+Z ย้อน · โหลดต้นไม้ · เลือกไฟล์ผลลัพธ์ */
async function finishOps(paths, entry, msg) {
  if (entry && entry.undo.length) {
    Ex.undo.push({ ...entry, slug: App.slug });
    if (Ex.undo.length > 50) Ex.undo.shift();
  }
  await loadTree();
  if (paths.length) {
    Ex.multi = new Set(paths);
    revealInTree(paths[0], true);
    Ex.anchor = paths[0];
  }
  Ex.refocus = true;
  renderExplorer();
  if (msg) toast(msg, 3500);
  emit("files-changed");
}
function clipSel(mode) {
  const paths = selTop();
  if (!paths.length) return toast("เลือกไฟล์ก่อน (ราก BP / RP / input คัดลอกไม่ได้)");
  Ex.clip = { mode, paths, slug: App.slug };
  Ex.refocus = true;
  renderExplorer();
  toast(`${mode === "cut" ? "✂ ตัด" : "📋 คัดลอก"} ${paths.length === 1 ? baseName(paths[0]) : paths.length + " รายการ"} — เลือกโฟลเดอร์ปลายทางแล้วกด Ctrl+V`);
}
async function pasteClip(folder = selFolder()) {
  const c = Ex.clip;
  if (!c) return toast("ยังไม่ได้คัดลอกอะไร — เลือกไฟล์แล้วกด Ctrl+C หรือ Ctrl+X ก่อน");
  if (c.slug !== App.slug) return toast("วางข้ามโปรเจกต์ยังไม่ได้ — ใช้ ⬆ โยนไฟล์เข้าแทน");
  if (c.mode === "cut") { Ex.clip = null; return moveTo(c.paths, folder, "ย้าย"); }
  const taken = new Set(App.tree.map((f) => f.path));
  const done = [];
  for (const p of c.paths) {
    if (folder === p || folder.startsWith(p + "/")) { toast(`วาง ${baseName(p)} ลงในตัวมันเองไม่ได้`); continue; }
    const to = freeName(`${folder}/${baseName(p)}`, taken);
    taken.add(to);
    if (await fsop("copy", p, to, false)) done.push(to);
  }
  finishOps(done, { th: `วาง ${done.length} รายการ`, undo: done.map((to) => ({ op: "delete", path: to })) },
    done.length ? `📋 วาง ${done.length} รายการใน ${folder}/` + (done.some((d) => /_copy\d*(\.|$)/.test(baseName(d))) ? " (ชื่อซ้ำ = ต่อท้าย _copy ไม่ทับของเดิม)" : "") : "");
}
async function moveTo(paths, folder, verb = "ย้าย") {
  const taken = new Set(App.tree.map((f) => f.path));
  const moves = [];
  for (const p of paths) {
    if (!p.includes("/") || dirName(p) === folder) continue;
    if (folder === p || folder.startsWith(p + "/")) { toast(`ย้าย ${baseName(p)} เข้าไปในตัวมันเองไม่ได้`); continue; }
    const to = freeName(`${folder}/${baseName(p)}`, taken, "move");
    taken.add(to);
    if (await fsop("rename", p, to, false)) moves.push({ from: p, to });
  }
  finishOps(moves.map((m) => m.to), { th: `${verb} ${moves.length} รายการ`, undo: moves.map((m) => ({ op: "rename", path: m.to, to: m.from })).reverse() },
    moves.length ? `${verb} ${moves.length} รายการไป ${folder}/ — Ctrl+Z ย้อนได้` : "");
}
async function duplicateSel() {
  const taken = new Set(App.tree.map((f) => f.path));
  const done = [];
  for (const p of selTop()) {
    const to = freeName(p, taken);
    taken.add(to);
    if (await fsop("copy", p, to, false)) done.push(to);
  }
  if (!done.length) return toast("เลือกไฟล์ที่จะทำซ้ำก่อน");
  finishOps(done, { th: `ทำซ้ำ ${done.length} รายการ`, undo: done.map((to) => ({ op: "delete", path: to })) }, `ทำซ้ำแล้ว: ${done.map(baseName).join(", ")}`);
}
async function deleteSel() {
  const list = selTop();
  if (!list.length) return toast("เลือกไฟล์ที่จะลบก่อน (ราก BP / RP / input ลบไม่ได้)");
  const what = list.length === 1 ? `<b>${esc(list[0])}</b>${isDirPath(list[0]) ? " ทั้งโฟลเดอร์" : ""}` :
    `<b>${list.length} รายการ</b><br><span class="muted small">${list.slice(0, 8).map(esc).join("<br>")}${list.length > 8 ? "<br>…" : ""}</span>`;
  if (!await confirmBox("ลบ?", `<p>ลบ ${what}</p><p class="muted small">↩ ย้อนได้ด้วย Ctrl+Z (ย้ายไปถังขยะของโปรเจกต์ เก็บไว้ 7 วัน)</p>`, "ลบ")) return;
  const next = Ex.rows[Ex.rows.indexOf(list[list.length - 1]) + 1];
  const undo = [];
  for (const p of list) {
    const r = await fsop("delete", p, null, false);
    if (r?.trash) undo.push({ op: "restore", tid: r.trash, path: p });
  }
  const after = next && !list.some((p) => next === p || next.startsWith(p + "/")) ? next : dirName(list[0]);
  await finishOps([], { th: `ลบ ${undo.length} รายการ`, undo: undo.reverse() }, `🗑 ลบ ${undo.length} รายการ — Ctrl+Z ย้อนได้`);
  selectOnly(after);
  paintSel();
}
async function undoFs() {
  const u = Ex.undo.pop();
  if (!u) return toast("ไม่มีอะไรให้ย้อน");
  if (u.slug !== App.slug) { Ex.undo = []; return toast("ประวัติย้อนกลับเป็นของโปรเจกต์อื่น — ล้างแล้ว"); }
  const back = [];
  for (const s of u.undo) {
    if (s.op === "restore") { const r = await fsop("restore", s.tid, null, false); if (r) back.push(r.path); }
    else if (s.op === "rename") { if (await fsop("rename", s.path, s.to, false)) back.push(s.to); }
    else if (s.op === "delete") await fsop("delete", s.path, null, false);
  }
  finishOps(back, null, `↩ ย้อนแล้ว: ${u.th}`);
}
function copyPaths() {
  const list = Ex.multi.size ? [...Ex.multi] : Ex.sel ? [Ex.sel] : [];
  if (!list.length) return;
  navigator.clipboard.writeText(list.join("\n")).then(() => toast(`คัดลอก path แล้ว (${list.length})`), () => toast("คัดลอกไม่ได้"));
}

/* ---------- คำสั่งไฟล์ ---------- */
async function fsop(op, path, to, reload = true) {
  let res;
  try {
    res = await post(P("/fsop"), { op, path, to });
  } catch (e) { toast("❌ " + e.message, 4000); return false; }
  if (op === "rename" || op === "delete") {
    for (const t of [...Ed.tabs]) {
      if (t.path === path || t.path.startsWith(path + "/")) {
        if (op === "rename") {
          const np = to + t.path.slice(path.length);
          const text = t.model?.getValue();
          await closeTab(t, true);
          await openFile(np);
          if (text !== undefined && t.dirty) Ed.active.model.setValue(text);
        } else await closeTab(t, true);
      }
    }
  }
  if (reload) {
    await loadTree();
    if (op === "rename" && to) revealInTree(to);
    emit("files-changed");
  }
  return res || {};
}

function selFolder() {
  const s = Ex.sel || "BP";
  const node = App.tree.find((f) => f.path === s);
  return node?.dir ? s : s.includes("/") ? dirName(s) : s;
}

async function newFile(folder = selFolder()) {
  const name = await ask("ไฟล์ใหม่", `ชื่อไฟล์ (ใน ${folder}/) — ใส่ / เพื่อสร้างโฟลเดอร์ด้วย`, "", "เช่น items/my_sword.json");
  if (!name) return;
  const path = `${folder}/${name}`.replace(/\/+/g, "/");
  if (App.tree.some((f) => f.path === path)) { openFile(path, { preview: false }); return toast("มีไฟล์ชื่อนี้อยู่แล้ว — เปิดของเดิมให้"); }
  try {
    await api(P("/fs/" + path.split("/").map(enc).join("/")), { method: "PUT", body: name.endsWith(".json") ? "{\n  \n}\n" : "" });
  } catch (e) { return toast("❌ " + e.message); }
  Ex.undo.push({ th: `สร้าง ${baseName(path)}`, undo: [{ op: "delete", path }], slug: App.slug });
  await loadTree();
  revealInTree(path);
  openFile(path, { preview: false });
}

async function newFolder(folder = selFolder()) {
  const name = await ask("โฟลเดอร์ใหม่", `ชื่อโฟลเดอร์ (ใน ${folder}/)`, "");
  if (!name) return;
  const path = `${folder}/${name}`.replace(/\/+/g, "/");
  if (await fsop("mkdir", path, null, false)) Ex.undo.push({ th: `สร้างโฟลเดอร์ ${name}`, undo: [{ op: "delete", path }], slug: App.slug });
  Ex.open.add(path);
  store("open:" + App.slug, [...Ex.open]);
  await loadTree();
  revealInTree(path);
}

async function renameNode(path) {
  const name = await ask("เปลี่ยนชื่อ", "ชื่อใหม่", baseName(path));
  if (!name || name === baseName(path)) return;
  const to = `${dirName(path)}/${name}`;
  if (App.tree.some((f) => f.path === to)) return toast(`มี ${name} อยู่แล้ว — ตั้งชื่ออื่น`);
  if (await fsop("rename", path, to)) {
    Ex.undo.push({ th: `เปลี่ยนชื่อ ${baseName(path)} → ${name}`, undo: [{ op: "rename", path: to, to: path }], slug: App.slug });
    Ex.refocus = true;
    renderExplorer();
  }
}

// newFromTemplate() (เลือกเทมเพลต + ส่วนที่ต้องใช้คู่กัน) อยู่ใน templates.js

/** manifest.json ตามรูปแบบของผู้ใช้ — เซิร์ฟเวอร์ใส่ uuid ใหม่ + ผูก BP↔RP + สคริปต์ (ถ้ามี BP/scripts) + pack_icon
 *  folder = BP… / RP… → ทำแพ็กนั้น · ไม่ระบุ → ทำแพ็กที่ยังไม่มี */
async function newManifest(folder) {
  if (!App.slug) return toast("เปิดโปรเจกต์ก่อน");
  const has = (t) => App.tree.some((f) => f.path === `${t}/manifest.json`);
  const top = String(folder || "").split("/")[0];
  let packs = ["BP", "RP"].includes(top) ? [top] : ["BP", "RP"].filter((t) => !has(t));
  if (!packs.length) packs = ["BP", "RP"];
  const exist = packs.filter(has);
  let force = false;
  if (exist.length) {
    const ok = await confirmBox("📦 มี manifest อยู่แล้ว", `<p><b>${exist.join(" + ")}</b> มี manifest.json แล้ว — เขียนใหม่ตามรูปแบบ Moonveil ทับไหม?</p>
      <p class="muted small">คง uuid + เวอร์ชันเดิมไว้ (โลกที่ใส่แพ็กนี้อยู่แล้วยังจำได้) · ชื่อ / description / modules / dependencies เขียนใหม่ทั้งหมด</p>`, "เขียนใหม่");
    if (!ok) return openFile(`${exist[0]}/manifest.json`, { preview: false });
    force = true;
  }
  let r;
  try { r = await post(P("/manifest"), { packs, force }); } catch (e) { return toast("❌ " + e.message, 4000); }
  await loadTree();
  if (force) await reloadOpenFiles();
  const first = r.made[0] || `${packs[0]}/manifest.json`;
  revealInTree(first);
  openFile(first, { preview: false });
  toast(r.made.length ? `📦 ${r.made.join(" + ")} พร้อมแล้ว — ชื่อ "(ชื่อแอดออน) BP/RP" · uuid ใหม่ · ผูก BP↔RP ให้แล้ว` : "มี manifest ครบแล้ว", 4500);
  emit("files-changed");
}

/* ---------- โยนไฟล์เข้า ---------- */
function pickUpload(folder = selFolder(), dir = false) {
  const inp = $(dir ? "#folder-pick" : "#file-pick");
  inp.onchange = () => { uploadTo(folder, pickedItems(inp.files)); inp.value = ""; };
  inp.click();
}
function uploadMenu(e, folder = selFolder()) {
  const r = e.currentTarget.getBoundingClientRect();
  menu(r.left, r.bottom, [{ label: "📄 เลือกไฟล์…", run: () => pickUpload(folder) }, { label: "📂 เลือกทั้งโฟลเดอร์…", run: () => pickUpload(folder, true) }]);
}

/** โยนไฟล์/โฟลเดอร์เข้า — items = [{file, rel}] (หรือ File[])
 *  BP/RP = คงโครงโฟลเดอร์ย่อยไว้ · input = แบนเป็นชั้นเดียว · ชื่อซ้ำ = ถามก่อน (ค่าเริ่ม: เก็บทั้งคู่ ตั้งชื่อใหม่ _2 ไม่ทับของเดิม) */
async function uploadTo(folder, items) {
  if (!App.slug) return toast("เปิดโปรเจกต์ก่อน");
  items = items.map((x) => (x instanceof File ? { file: x, rel: x.name } : x));
  const files = items.map((x) => x.file);
  const archives = files.filter((f) => /\.(mcaddon|mcpack|zip)$/i.test(f.name));
  if (archives.length) {
    const v = await modal("โยนแอดออนทั้งก้อน", `<p>${esc(archives.map((f) => f.name).join(", "))}</p>
      <p><b>แพ็กหลักของโปรเจกต์</b> = แทนที่ BP/RP ด้วยแพ็กนี้แล้วแก้โค้ดต่อ<br><b>วัตถุดิบ</b> = แตกเอารูป/โมเดล/เสียงไปไว้ใน input ให้ฟอร์มสร้างเร็วใช้</p>`,
    [{ text: "ยกเลิก", value: null }, { text: "เป็นวัตถุดิบ", value: "input" }, { text: "เป็นแพ็กหลัก", value: "pack", primary: true }]);
    if (!v) return;
    for (const f of archives) {
      if (v === "pack") {
        try {
          const r = await api(P("/import-pack"), { method: "POST", headers: { "X-Filename": enc(f.name) }, body: await f.arrayBuffer() });
          toast(`นำเข้าแล้ว: ${Object.keys(r.packs).join(" + ")}`);
        } catch (e) { toast("❌ " + e.message, 5000); }
      } else await api(P("/upload"), { method: "POST", headers: { "X-Filename": enc(f.name) }, body: await f.arrayBuffer() });
    }
    items = items.filter((x) => !archives.includes(x.file));
  }
  if (!items.length) return loadTree();
  const toInput = folder.startsWith("input");
  // ลากโฟลเดอร์แพ็กทั้งก้อน (มี manifest.json ชั้นบนสุด) มาใส่ = เอาของข้างใน ไม่ซ้อนชื่อโฟลเดอร์แพ็กเข้าไปอีกชั้น
  const packTops = new Set(items.filter((x) => /^[^/]+\/manifest\.json$/i.test(x.rel)).map((x) => x.rel.split("/")[0]));
  const plan = items.map((x) => {
    const parts = x.rel.split("/");
    const rel = packTops.has(parts[0]) ? parts.slice(1).join("/") : x.rel;
    const clean = (s) => s.replace(/[<>:"\\|?*]/g, "_");
    return { ...x, hint: parts.length > 1 ? parts[parts.length - 2] : "",
      dest: toInput ? `input/${clean(baseName(rel))}` : `${folder}/${rel.split("/").map(clean).join("/")}` };
  });
  const have = new Set(App.tree.map((f) => f.path));
  const clash = plan.filter((x) => have.has(x.dest));
  let mode = "rename";
  if (clash.length) {
    mode = await modal("📄 ชื่อไฟล์ซ้ำกับของเดิม", `<p>มี <b>${clash.length}</b> ไฟล์ที่ชื่อซ้ำกับไฟล์ในโปรเจกต์:</p>
      <p class="muted small">${clash.slice(0, 8).map((x) => esc(x.dest)).join("<br>")}${clash.length > 8 ? `<br>… อีก ${clash.length - 8} ไฟล์` : ""}</p>
      <p class="small"><b>เก็บทั้งคู่</b> = ไฟล์ใหม่ได้ชื่อใหม่ เช่น <code>texture_2.png</code> (ไฟล์ไหนเนื้อเหมือนเดิมเป๊ะจะข้ามให้ ไม่ทำสำเนาซ้ำ)</p>`,
    [{ text: "ยกเลิก", value: null }, { text: "ทับของเดิม", value: "replace" }, { text: "ข้ามไฟล์ที่ซ้ำ", value: "skip" }, { text: "เก็บทั้งคู่", value: "rename", primary: true }]);
    if (!mode) return;
  }
  const seen = new Set();
  const done = { add: 0, renamed: [], skipped: 0 };
  $("#sb-busy").textContent = `⬆ กำลังโยน ${plan.length} ไฟล์…`;
  for (const [i, x] of plan.entries()) {
    // ชื่อชนกันเองในชุดที่ลากมา (sword/texture.png กับ shield/texture.png ลง input) = ตั้งชื่อใหม่เสมอ ไม่ทับกันเอง
    const conflict = seen.has(x.dest) ? "rename" : mode;
    seen.add(x.dest);
    try {
      const body = await x.file.arrayBuffer();
      const r = toInput
        ? (await api(P("/upload"), { method: "POST", body, headers: { "X-Filename": enc(baseName(x.dest)), "X-Path": enc(x.rel), "X-Conflict": conflict } })).entry
        : await api(P("/fs/" + x.dest.split("/").map(enc).join("/")) + `?conflict=${conflict}`, { method: "PUT", body });
      if (r?.skipped) done.skipped++;
      else {
        done.add++;
        if (r?.renamed_from) done.renamed.push(`${baseName(x.dest)} → ${r.name || baseName(r.path)}`);
      }
    } catch (e) { toast(`❌ ${x.rel}: ${e.message}`, 4000); }
    if (i % 5 === 4) $("#sb-busy").textContent = `⬆ กำลังโยน ${i + 1}/${plan.length} ไฟล์…`;
  }
  $("#sb-busy").textContent = "";
  toast(`เพิ่ม ${done.add} ไฟล์ใน ${folder}/` + (done.renamed.length ? ` · ชื่อซ้ำตั้งใหม่ ${done.renamed.length} ไฟล์ (${done.renamed.slice(0, 3).join(", ")}${done.renamed.length > 3 ? " …" : ""})` : "")
    + (done.skipped ? ` · ข้าม ${done.skipped} ไฟล์ (มีอยู่แล้ว)` : ""), done.renamed.length ? 7000 : 3500);
  for (const x of plan) {                                   // เปิดโฟลเดอร์ที่ได้ไฟล์ใหม่ให้เห็น
    const parts = x.dest.split("/");
    for (let k = 1; k < Math.min(parts.length, 4); k++) Ex.open.add(parts.slice(0, k).join("/"));
  }
  store("open:" + App.slug, [...Ex.open]);
  await loadTree();
  emit("files-changed");
}
