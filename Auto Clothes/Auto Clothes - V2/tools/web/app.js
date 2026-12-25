/* app.js — หน้าเว็บ Wardrobe Studio (คุยกับ wardrobe_web.py ผ่าน /api/...) */
(function () {
  "use strict";

  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const stripMc = (s) => String(s ?? "").replace(/§./g, "");

  const MC_COLORS = [
    ["ขาว §f", "§f"], ["เทาอ่อน §7", "§7"], ["เทาเข้ม §8", "§8"], ["ดำ §0", "§0"],
    ["แดง §4", "§4"], ["แดงอ่อน §c", "§c"], ["ส้ม §6", "§6"], ["เหลือง §e", "§e"],
    ["เขียว §2", "§2"], ["เขียวอ่อน §a", "§a"], ["ฟ้า §b", "§b"], ["น้ำเงิน §9", "§9"],
    ["ม่วง §5", "§5"], ["ชมพู §d", "§d"],
  ];
  const SLOT_LABEL = { variant: "variant (ช่องที่ 1)", mark_variant: "mark_variant (ช่องที่ 2)", skin_id: "skin_id (ช่องที่ 3)" };
  const KIND_TH = (k) => (k === "skin" ? "เปลี่ยนลายทั้งตัว" : "โมเดล 3D");
  const KIND_LONG = (k) => (k === "skin" ? "เปลี่ยนลายทั้งตัว (ไฟล์ png สกินทั้งตัว ไม่มีโมเดล)" : "โมเดล 3D ซ้อนบนตัวผู้เล่น (ผม / หน้าอก / ปีก — มี .geo.json)");

  const S = {
    state: null, config: null, comMojang: "",
    stage: { model: null, texture: null, icon: null },     // item จาก inbox หรือ {rp|geometry}
    selCat: null, selOpt: null, selModel: null,
    viewMode: "3d", mannequin: true, playerSkin: false,
    lib: { root: "", models: [], textures: [], filter: "all", search: "", viewModel: null, viewTexture: null },
    viewers: {}, webgl: true, texCache: new Map(), jsonCache: new Map(),
  };

  // ── เครื่องมือทั่วไป ────────────────────────────────────────────────────

  async function api(path, body) {
    const res = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
    const data = await res.json().catch(() => ({ ok: false, error: "เซิร์ฟเวอร์ตอบกลับไม่ถูกต้อง" }));
    if (data.log) logLines(data.log);
    if (data.state) applyState(data.state);
    return data;
  }
  async function apiGet(path) {
    const res = await fetch(path);
    return res.json();
  }

  function log(kind, msg) {
    const box = $("#log");
    const div = document.createElement("div");
    div.className = kind;
    const t = new Date().toTimeString().slice(0, 8);
    div.textContent = `[${t}] ${msg}`;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
  }
  function logLines(lines) { for (const l of lines) { const div = document.createElement("div"); div.className = l.kind; div.textContent = `[${l.t}] ${l.msg}`; $("#log").appendChild(div); } $("#log").scrollTop = 1e9; }
  function setStatus(text, cls) { const s = $("#status"); s.textContent = text; s.className = "status " + (cls || "ok"); }

  function modal(opts) {
    return new Promise((resolve) => {
      const m = $("#modal");
      m.querySelector(".modal-box").classList.toggle("wide", !!opts.wide);   // ตารางหลายคอลัมน์ใช้กล่องกว้าง
      $("#modal-title").textContent = opts.title || "";
      const body = $("#modal-body");
      body.innerHTML = "";
      if (opts.html) body.innerHTML = opts.html; else body.textContent = opts.body || "";
      const inp = $("#modal-input");
      inp.hidden = !opts.input;
      if (opts.input) { inp.value = opts.input.value || ""; inp.placeholder = opts.input.placeholder || ""; }
      const bb = $("#modal-buttons");
      bb.innerHTML = "";
      const close = (v) => { m.hidden = true; document.removeEventListener("keydown", onKey); resolve(v); };
      const onKey = (e) => { if (e.key === "Escape") close(null); if (e.key === "Enter" && opts.input) close({ value: inp.value, button: (opts.buttons.find((b) => b.primary) || opts.buttons[0]).value }); };
      for (const b of opts.buttons || [{ label: "ตกลง", value: true, primary: true }]) {
        const btn = document.createElement("button");
        btn.className = "btn" + (b.primary ? " primary" : "") + (b.danger ? " danger" : "");
        btn.textContent = b.label;
        btn.onclick = () => close(opts.input ? { value: inp.value, button: b.value } : b.value);
        bb.appendChild(btn);
      }
      m.hidden = false;
      document.addEventListener("keydown", onKey);
      if (opts.input) setTimeout(() => { inp.focus(); inp.select(); }, 50);
    });
  }
  const confirmBox = async (title, body, okLabel, danger) => (await modal({ title, body, buttons: [{ label: "ยกเลิก", value: false }, { label: okLabel || "ตกลง", value: true, primary: !danger, danger }] })) === true;
  const promptBox = async (title, body, value, placeholder) => { const r = await modal({ title, body, input: { value, placeholder }, buttons: [{ label: "ยกเลิก", value: false }, { label: "ตกลง", value: true, primary: true }] }); return r && r.button ? r.value.trim() : null; };

  // ── state ────────────────────────────────────────────────────────────────

  function applyState(state) {
    S.state = state;
    const cats = state.data.categories;
    if (!cats.find((c) => c.id === S.selCat)) S.selCat = cats[0] ? cats[0].id : null;
    if (S.selModel && !state.data.models[S.selModel]) S.selModel = null;
    renderAll();
  }
  const cat = (id) => S.state && S.state.data.categories.find((c) => c.id === id);
  const curCat = () => cat(S.selCat);
  const optOf = (cid, oid) => { const c = cat(cid); return c && c.options.find((o) => o.id === oid); };
  const stagedUrl = (item) => `/api/staged/${item.id}`;
  const rpUrl = (rp, ext) => `/api/rp/${rp}${ext || ""}`;

  // แต่ละโปรเจกต์ได้สีประจำตัวจาก path -> เห็นปุ๊บรู้ว่ากำลังอยู่โฟลเดอร์ไหน
  function projectHue(path) {
    let h = 0;
    for (const ch of String(path).toLowerCase()) h = (h * 31 + ch.charCodeAt(0)) % 360;
    return h;
  }
  function renderProjectBar(st, total) {
    const bar = $("#projectbar");
    if (!bar) return;
    const hue = projectHue(st.workspace.path);
    bar.style.setProperty("--pb-color", `hsl(${hue} 70% 62%)`);
    $("#pb-dot").textContent = (st.workspace.name || "?").trim().charAt(0).toUpperCase();
    $("#pb-name").textContent = st.workspace.name;
    $("#pb-count").textContent = `· ${st.data.categories.length} หมวด · ${total} ชุด`;
    const p = $("#ws-path");
    p.textContent = st.workspace.path;
    p.title = st.workspace.path + "\n(คลิกเพื่อคัดลอก)";
    const n = st.unused_files || 0;
    for (const id of ["#btn-prune2", "#btn-prune"]) {
      const b = $(id);
      if (!b) continue;
      b.textContent = n ? `🧹 ลบไฟล์ที่ไม่ได้ใช้ (${n})` : "🧹 ลบไฟล์ที่ไม่ได้ใช้";
      b.classList.toggle("danger", n > 0);
      b.title = n ? `โฟลเดอร์นี้มีไฟล์ที่ไม่มีชุดไหนใช้อยู่ ${n} ไฟล์\n${st.workspace.path}`
                  : "ไม่มีไฟล์ค้างในโฟลเดอร์นี้";
    }
  }
  $("#ws-path").addEventListener("click", () => {
    const t = $("#ws-path").textContent;
    (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(
      () => log("ok", "คัดลอก path แล้ว: " + t), () => log("warn", t));
  });

  function renderAll() {
    const st = S.state;
    const total = st.data.categories.reduce((n, c) => n + c.options.length, 0);
    renderProjectBar(st, total);
    $("#tab-count").textContent = total;
    document.title = `${st.workspace.name} — Wardrobe Studio`;
    const hb = $("#host-badge"); hb.hidden = !st.host; if (st.host) hb.title = (st.host.reasons || []).join("\n");
    const cb = $("#companion-badge"); if (cb) { cb.hidden = !st.companion; if (st.companion) {
      // (24 ก.ย.) โหมดแอดออนเดียว: Epic Fight + ตู้เสื้อผ้าอยู่ในแพ็กเดียวกัน (เช่น EpicFight-Wardrobe)
      if (st.companion.single) { cb.textContent = "แอดออนเดียว (Epic Fight + ตู้)"; cb.title = "Epic Fight และตู้เสื้อผ้าอยู่ในแพ็กนี้แพ็กเดียว\nในเกมเปิดแค่ BP + RP ของแพ็กนี้ — ห้ามเปิด Epic Fight / Wardrobe-EpicFight / Clothes คู่กัน"; }
      else { cb.textContent = "คู่ Epic Fight (แพ็กแยก)"; cb.title = "แพ็กแยกที่ใช้คู่กับ Epic Fight: " + (st.companion.epicfight || "") + "\nไม่มีไฟล์ผู้เล่นในแพ็กนี้ — วาง RP เหนือ Epic Fight ในโลก"; }
    } }
    const ww = $("#ward-where"); if (ww) ww.textContent = "ในโฟลเดอร์ " + st.workspace.path;
    renderCatSelect();
    renderCatInfo();
    renderLibSelects();
    renderAttachSelect();
    renderNamePreview();
    renderWardrobe();
    renderModels();
    renderStats();
    if (st.validation.errors.length) setStatus(`มีข้อผิดพลาด ${st.validation.errors.length} ข้อ`, "err");
    else setStatus("พร้อม", "ok");
  }

  // ── แท็บ ─────────────────────────────────────────────────────────────────

  function showTab(name) {
    $$(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
    $$(".pane").forEach((p) => p.classList.toggle("active", p.id === "tab-" + name));
    if (name === "add") ensureViewer("add", "#viewer");
    if (name === "wardrobe") { ensureViewer("detail", "#detail-viewer"); showDetail(); }
    if (name === "library") { ensureViewer("lib", "#lib-viewer"); if (!S.lib.models.length && !S.lib.textures.length) libScan(); }
    if (name === "compat") { loadCompat(); loadVanilla(); }
    Object.values(S.viewers).forEach((v) => v && v.resize && v.resize());
  }
  $$(".tab").forEach((t) => t.addEventListener("click", () => showTab(t.dataset.tab)));

  function ensureViewer(key, sel) {
    if (S.viewers[key] !== undefined) return S.viewers[key];
    try {
      if (!window.THREE || !window.GeoViewer) throw new Error("three.js ไม่โหลด");
      S.viewers[key] = new GeoViewer.Viewer($(sel));
    } catch (err) {
      S.viewers[key] = null;
      S.webgl = false;
      log("warn", "เบราว์เซอร์นี้เปิด 3D ไม่ได้ (" + err.message + ") — จะใช้รูปที่เรนเดอร์จากเซิร์ฟเวอร์แทน");
    }
    return S.viewers[key];
  }

  // ── โหลดโมเดล/texture ให้ตัวดู ─────────────────────────────────────────

  async function fetchJson(url) {
    if (S.jsonCache.has(url)) return S.jsonCache.get(url);
    const res = await fetch(url);
    if (!res.ok) throw new Error("โหลดโมเดลไม่ได้: " + url);
    const j = await res.json();
    if (S.jsonCache.size > 30) S.jsonCache.clear();
    S.jsonCache.set(url, j);
    return j;
  }
  async function fetchTexture(url) {
    if (!url) return null;
    if (S.texCache.has(url)) return S.texCache.get(url);
    const t = await GeoViewer.loadTexture(url);
    if (S.texCache.size > 30) S.texCache.clear();
    S.texCache.set(url, t);
    return t;
  }
  /** แสดงใน viewer: modelUrl (null = ตัวผู้เล่น), texUrl, mannequin */
  async function showIn(viewerKey, msgSel, modelUrl, texUrl, mannequin, fallbackRefs) {
    const v = S.viewers[viewerKey];
    const msg = $(msgSel);
    const imgEl = viewerKey === "add" ? $("#preview-img") : null;
    if (imgEl) imgEl.hidden = true;
    if (!modelUrl && !texUrl) { if (v) v.clear(); msg.hidden = false; msg.textContent = "ลากโมเดลหรือสกินมาวางเพื่อดูตัวอย่าง"; return; }
    if (!v) return fallbackImage(viewerKey, msgSel, fallbackRefs, mannequin);
    try {
      const tex = await fetchTexture(texUrl);
      let model, extra = null;
      if (modelUrl) {
        const json = await fetchJson(modelUrl);
        model = GeoViewer.buildModel(json, tex, tex ? {} : { color: 0xd8b4fe });
        if (!model.userData.faces) { v.clear(); msg.hidden = false; msg.textContent = "โมเดลนี้ไม่มีรูปทรงที่วาดได้\n(ไฟล์อาจเป็นโมเดลเปล่า หรือใช้รูปแบบที่ยังไม่รองรับ)"; return; }
        if (mannequin) extra = GeoViewer.buildModel(GeoViewer.HUMANOID, null);
      } else {
        model = GeoViewer.buildModel(GeoViewer.HUMANOID, tex);
      }
      msg.hidden = true;
      v.show(model, extra);
    } catch (err) {
      if (v) v.clear();
      msg.hidden = false; msg.textContent = "แสดงตัวอย่างไม่ได้: " + err.message;
      log("err", "แสดงตัวอย่างไม่ได้: " + err.message);
    }
  }
  async function fallbackImage(viewerKey, msgSel, refs, mannequin) {
    const msg = $(msgSel);
    if (!refs) { msg.hidden = false; msg.textContent = "ไม่มี 3D ในเบราว์เซอร์นี้"; return; }
    msg.hidden = false; msg.textContent = "กำลังเรนเดอร์…";
    try {
      const res = await fetch("/api/render", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...refs, mannequin, size: 360 }) });
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const holder = $(viewerKey === "add" ? "#viewer" : viewerKey === "detail" ? "#detail-viewer" : "#lib-viewer");
      holder.innerHTML = `<img src="${url}" class="preview-img" style="position:absolute">`;
      msg.hidden = true;
    } catch (err) { msg.textContent = "เรนเดอร์ไม่ได้: " + err.message; }
  }

  // ── แท็บเพิ่มชุด: ช่องไฟล์ ───────────────────────────────────────────────

  const PLAYER_SKIN = () => (S.state && S.state.player_skin) || "@player";
  const PLAYER_SKIN_LABEL = "สกินของผู้เล่นในเกม";
  const PLAYER_OUTFIT = () => (S.state && S.state.player_outfit) || "@outfit";
  const PLAYER_OUTFIT_LABEL = "ตามชุดในตู้ + สกินผู้เล่น";
  const texLabelOf = (t) => (t === PLAYER_SKIN() ? "🧍 " + PLAYER_SKIN_LABEL : t === PLAYER_OUTFIT() ? "👗 " + PLAYER_OUTFIT_LABEL : t);
  function stageRefs() {
    const m = S.stage.model, t = S.stage.texture, i = S.stage.icon;
    return {
      model: m ? (m.geometry && !m.id ? { geometry: m.geometry } : { staged: m.id }) : null,
      texture: S.texMode === "outfit" ? { outfit: true } : S.playerSkin ? { player: true } : (t ? (t.rp ? { rp: t.rp } : { staged: t.id }) : null),
      icon: i ? (i.png ? { png: i.png } : { staged: i.id }) : null,
    };
  }
  function itemUrl(item, ext) {
    if (!item) return null;
    if (item.png) return item.png;
    if (item.rp) return rpUrl(item.rp, ".png");
    if (item.file) return rpUrl(item.file);
    return stagedUrl(item);
  }
  function currentGeometry() {
    const m = S.stage.model;
    if (!m) return null;
    if (m.geometry) return m.geometry;
    return (m.geometries && m.geometries[0]) || null;
  }

  function renderSlot(kind) {
    const el = $("#slot-" + kind);
    const item = S.stage[kind];
    const thumb = $(".slot-thumb", el), name = $(".slot-name", el), status = $(".slot-status", el);
    if (kind === "texture" && S.playerSkin) {
      const outfit = S.texMode === "outfit";
      thumb.innerHTML = outfit ? "👗" : "🧍"; name.textContent = outfit ? PLAYER_OUTFIT_LABEL + " — โมเดลใช้ลายเดียวกับชุดที่ใส่อยู่" : PLAYER_SKIN_LABEL + " — โมเดลจะใช้ลายสกินที่ผู้เล่นใส่อยู่";
      name.classList.remove("muted"); status.textContent = "ใช้สกินผู้เล่น"; status.classList.add("ready");
      el.style.opacity = "0.75";
      return;
    }
    el.style.opacity = "";
    if (!item) {
      thumb.innerHTML = "＋"; name.textContent = { model: "ไฟล์ .geo.json — ถ้าชุดนี้เป็นสกินล้วนไม่ต้องใส่ก็ได้", texture: "ไฟล์ .png ที่แปะบนโมเดล / บนตัวผู้เล่น", icon: "รูปเล็กที่โชว์ในเมนู — เว้นไว้ให้สร้างอัตโนมัติได้" }[kind];
      name.classList.add("muted"); status.textContent = "ว่าง"; status.classList.remove("ready");
      return;
    }
    name.classList.remove("muted"); status.textContent = "พร้อม"; status.classList.add("ready");
    if (kind === "model") {
      thumb.innerHTML = "◼";
      name.textContent = item.name || item.geometry || "";
      if (item.geometries && item.geometries.length) name.textContent += `  →  ${item.geometries[0]}`;
    } else {
      const url = itemUrl(item);
      thumb.innerHTML = `<img src="${url}" alt="">`;
      name.textContent = item.name || item.rp || "ไอคอนจากมุมที่เลือก";
      if (item.image_size) name.textContent += `  (${item.image_size[0]}×${item.image_size[1]})`;
    }
  }
  function setStage(kind, item) { S.stage[kind] = item; renderSlot(kind); }
  function clearForm() {
    S.stage = { model: null, texture: null, icon: null };
    S.playerSkin = false; S.texMode = "file"; $("#player-skin-check").checked = false; $("#tex-mode").value = "file";
    ["model", "texture", "icon"].forEach(renderSlot);
    $("#name-input").value = "";
    $("#lib-model").value = ""; $("#lib-texture").value = "";
    $("#attach-select").value = "";
    if ($("#chest-check")) $("#chest-check").checked = false;
    renderNamePreview(); renderCatInfo(); syncPairing(); refreshPreview();
  }

  async function stageFiles(files, prefer) {
    files = Array.from(files || []);
    if (!files.length) return;
    setStatus("กำลังรับไฟล์…", "busy");
    const items = [];
    for (const f of files) {
      try {
        const res = await fetch("/api/stage?name=" + encodeURIComponent(f.name), { method: "POST", body: f });
        const data = await res.json();
        if (!data.ok) { log("err", `${f.name}: ${data.error}`); continue; }
        if (data.item.type === "bbmodel") {
          // (25 ก.ย.) โปรเจกต์ Blockbench: ใช้โมเดล + รูปที่แปลงออกมาแทน
          items.push(...(data.extra || []).filter(Boolean));
          log("ok", `${f.name}: แปลงจาก .bbmodel เป็นโมเดล + รูป ${(data.extra || []).length - 1} รูป` + ((data.warnings || []).length ? ` (${data.warnings.join(" / ")})` : ""));
        } else items.push(data.item);
      } catch (err) { log("err", `${f.name}: ${err.message}`); }
    }
    if (!items.length) { setStatus("พร้อม"); return; }
    const cls = await api("/api/classify", { ids: items.map((i) => i.id), prefer: prefer || null, texture_filled: !!S.stage.texture });
    const got = [];
    for (const a of cls.assignments || []) {
      setStage(a.kind, a.item);
      got.push({ model: "โมเดล", texture: "สกิน", icon: "ไอคอน" }[a.kind] + " ← " + a.item.name);
      if (a.kind !== "icon") autoName(a.item.name);
    }
    if (!got.length) log("warn", "ไม่รู้จักไฟล์ที่วางมา (รับ .geo.json / .bbmodel และรูปภาพ)");
    else log("ok", "รับไฟล์: " + got.join(", "));
    autoSwitchCategory();
    syncPairing(); renderCatInfo(); refreshPreview();
    setStatus("พร้อม");
  }
  function autoName(filename) {
    const inp = $("#name-input");
    if (inp.value.trim()) return;
    let stem = filename.replace(/\.geo\.json$/i, "").replace(/\.(json|png|tga|jpe?g|webp|bmp)$/i, "");
    inp.value = stem.replace(/_/g, " ").trim().replace(/\b\w/g, (c) => c.toUpperCase());
    renderNamePreview();
  }
  function autoSwitchCategory() {
    if (!S.stage.model) return;
    const c = curCat();
    if (!c || c.kind === "overlay") return;
    const target = S.state.data.categories.find((x) => x.kind === "overlay");
    if (!target) return;
    S.selCat = target.id;
    renderCatSelect(); renderCatInfo();
    log("info", `ไฟล์นี้มีโมเดลด้วย เลยย้ายไปหมวด «${stripMc(target.name)}» ให้ (เปลี่ยนเองได้ที่ช่องหมวด)`);
  }

  // ── นำเข้าทีละหลายชุด (zip / โฟลเดอร์) ─────────────────────────────────

  async function readDropEntries(dataTransfer) {
    /* คืน [{file, rel}] จากการลาก - รองรับโฟลเดอร์ผ่าน webkitGetAsEntry */
    const out = [];
    const items = dataTransfer.items ? Array.from(dataTransfer.items) : [];
    const entries = items.map((it) => (it.webkitGetAsEntry ? it.webkitGetAsEntry() : null));
    if (!entries.some((e) => e)) {
      for (const f of Array.from(dataTransfer.files || [])) out.push({ file: f, rel: f.webkitRelativePath || f.name });
      return out;
    }
    const walk = (entry, prefix) => new Promise((resolve) => {
      if (entry.isFile) entry.file((f) => { out.push({ file: f, rel: prefix + f.name }); resolve(); }, () => resolve());
      else if (entry.isDirectory) {
        const reader = entry.createReader();
        const all = [];
        const readMore = () => reader.readEntries(async (batch) => {
          if (!batch.length) { for (const e of all) await walk(e, prefix + entry.name + "/"); resolve(); }
          else { all.push(...batch); readMore(); }
        }, () => resolve());
        readMore();
      } else resolve();
    });
    for (const e of entries) if (e) await walk(e, "");
    return out;
  }
  function isBulkDrop(list) {
    const files = list.map((x) => x.file);
    if (files.some((f) => /\.zip$/i.test(f.name))) return true;
    if (list.some((x) => x.rel.includes("/"))) return true;
    const models = files.filter((f) => /\.json$/i.test(f.name)).length;
    const images = files.filter((f) => /\.(png|tga|jpe?g|webp|bmp)$/i.test(f.name)).length;
    return models >= 2 || images >= 3;
  }
  async function bulkFromList(list, mode) {
    setStatus("กำลังรับไฟล์…", "busy");
    const staged = [];
    for (const { file, rel } of list) {
      // .zip ที่เลือกเองทีละไฟล์ = แตกแล้วนำเข้า / .zip/.mcaddon ที่อยู่ในโฟลเดอร์ของผู้เล่น = แอดออน (แยกไว้ทำทีหลัง)
      if (/\.zip$/i.test(file.name) && !rel.includes("/")) {
        const r = await fetch("/api/stage_zip", { method: "POST", body: file }).then((r) => r.json()).catch(() => ({ ok: false }));
        if (r.ok) staged.push(...r.items); else log("err", `${file.name}: ${r.error || "อ่าน zip ไม่ได้"}`);
        continue;
      }
      if (!/\.(json|png|tga|jpe?g|webp|bmp|bbmodel|docx|zip|mcaddon|mcpack)$/i.test(file.name)) continue;
      const r = await fetch("/api/stage?name=" + encodeURIComponent(file.name), { method: "POST", body: file }).then((r) => r.json()).catch(() => ({ ok: false }));
      if (r.ok) staged.push({ id: r.item.id, rel });
    }
    setStatus("พร้อม");
    if (!staged.length) { log("warn", "ไม่มีไฟล์ที่ใช้ได้ใน zip/โฟลเดอร์ (ต้องเป็น .geo.json หรือรูป)"); return; }
    const plan = await api("/api/bulk/analyze", { items: staged, mode });
    if (!plan.ok) return modal({ title: "วิเคราะห์ไม่ได้", body: plan.error });
    plan.staged = staged;               // เผื่อกด «นำเข้าแบบปกติ» ในหน้าตรวจโฟลเดอร์ชื่อ Xbox
    if (!plan.items.length) return modal({ title: "ไม่เจอชุดที่เพิ่มได้", body: (plan.notes || []).join("\n") || "ไม่มีโมเดล/รูปที่ใช้ได้" });
    plan.mode === "owners" ? ownerReview(plan) : bulkReview(plan);
  }

  // ── (25 ก.ย.) ล็อกชุดให้เฉพาะคน (ชื่อ Xbox) ─────────────────────────────
  /** "a, b ; c" -> ["a","b","c"] */
  const ownersOf = (text) => String(text || "").split(/[,;\n]+/).map((s) => s.trim()).filter(Boolean);
  const ownersLabel = (o) => (o.owners && o.owners.length ? "👤 " + o.owners.join(", ") : "");

  /** หน้าตรวจก่อนนำเข้าโฟลเดอร์ชื่อ Xbox: แก้ชื่อ / เจ้าของ / หมวด ได้ทีละแถว */
  async function ownerReview(plan) {
    const cats = S.state.data.categories;
    const catKey = (it) => it.category || "new:" + it.kind + ":" + it.cat_name;
    // หมวดที่เลือกได้ของแต่ละชนิด: หมวดเดิมในตู้ + หมวดใหม่ตามชื่อโฟลเดอร์
    const choices = (kind) => [
      ...cats.filter((c) => c.kind === kind).map((c) => ({ v: c.id, t: stripMc(c.name) + "  (มีอยู่แล้ว " + c.options.length + " ชุด)" })),
      ...(plan.new_categories || []).filter((n) => n.kind === kind && !(kind === "skin" && cats.some((c) => c.kind === "skin")))
        .map((n) => ({ v: "new:" + n.kind + ":" + n.name, t: "＋ หมวดใหม่ «" + n.name + "»" })),
    ];
    const kindTag = (it) => (it.chest ? "อก" : it.std_head ? "สกินหัว (ซ้อน)" : it.head_only ? "โมเดลหัว" : "");
    const rows = plan.items.map((it, i) => `<tr data-i="${i}"${it.chest ? ' style="background:rgba(255,200,120,.07)"' : ""}>
        <td><input type="checkbox" class="bk-on" checked></td>
        <td class="bk-thumb">${it.texture && it.tex_mode === "file" ? `<img src="/api/staged/${it.texture}" style="width:36px;height:36px;object-fit:contain;image-rendering:pixelated">` : (it.chest ? "🫁" : "◼")}</td>
        <td><input class="input bk-name" value="${esc(it.name)}" style="padding:3px 6px;width:150px" ${it.chest ? "disabled" : ""}><div class="small muted">${esc(kindTag(it))}${it.folder ? " · " + esc(it.folder) : ""}</div></td>
        <td><input class="input bk-owner" value="${esc(it.owner || "")}" style="padding:3px 6px;width:110px"></td>
        <td>${it.chest ? `<select class="select bk-chest" style="padding:2px 6px;font-size:11px" title="แบบอก (ยังไม่มีชุดของแบบนั้น = สร้างให้ในหมวด «อก»)">${chestStyles().filter((s) => s.ready).map((s) => `<option value="${esc(s.id)}" ${s.id === (it.chest_style || "std") ? "selected" : ""}>🫁 ${esc(s.label)}${s.option ? "" : " (สร้างใหม่)"}</option>`).join("")}</select>`
          : `<select class="select bk-cat" style="padding:2px 6px;font-size:11px">${choices(it.kind).map((c) => `<option value="${esc(c.v)}" ${c.v === catKey(it) ? "selected" : ""}>${esc(c.t)}</option>`).join("")}</select>`}</td>
        <td class="small muted bk-src" title="${esc(it.src)}">${esc(it.src.split("/").slice(-2).join("/"))}</td>
        <td>${it.model ? `<select class="select bk-mode" style="padding:2px 6px;font-size:11px">
            <option value="file" ${it.tex_mode === "file" ? "selected" : ""} ${it.texture ? "" : "disabled"}>ไฟล์สกิน</option>
            <option value="outfit" ${it.tex_mode === "outfit" ? "selected" : ""}>👗 ตามชุด + สกินผู้เล่น</option>
            <option value="player" ${it.tex_mode === "player" ? "selected" : ""}>🧍 สกินผู้เล่นเท่านั้น</option></select>` : (it.chest ? "ตามชุด + สกินผู้เล่น" : "สกินทั้งตัว")}</td>
      </tr>`).join("");
    const notes = (plan.notes || []).map((n) => `<div class="${n.startsWith("⚠") || n.startsWith("แยกไว้") ? "warn" : "muted"} small">${esc(n)}</div>`).join("");
    const profiles = plan.layout === "profiles";
    const heads = plan.items.filter((it) => !it.chest).length, chests = plan.items.filter((it) => it.chest).length;
    const r = await modal({
      wide: true,
      title: profiles ? `นำเข้าโฟลเดอร์ผู้เล่น (docx) — หัว ${heads} ชิ้น${chests ? ` + อก ${chests} คน` : ""}` : `นำเข้าโฟลเดอร์ชื่อ Xbox — ${plan.items.length} ชุด`,
      html: `<div class="small" style="margin-bottom:6px">เจอ ${plan.owners.length} คน: <b>${plan.owners.map(esc).join(", ")}</b> — ชุดทั้งหมดจะ <b>เห็น/ใส่ได้เฉพาะคนชื่อนั้น</b> (ชื่อต้องตรงกับชื่อ Xbox ในเกม ตัวพิมพ์เล็ก/ใหญ่ไม่สำคัญ)<br>
          <span class="muted">${profiles
            ? "ชื่อ Xbox / ชื่อชุด (ชื่อตัวโรล) / เอาอกไหม อ่านจาก .docx · เลขนำหน้าโฟลเดอร์ (1) 2) …) ไม่ใช่ชื่อ · สกินหัว = ซ้อนบนหัวจริง · โมเดลหัว = แทนหัวจริง (ตัดตัว/แขน/ขาออกให้แล้ว)"
            : "หมวด = ชื่อโฟลเดอร์ย่อย (head / accessories …) · รูปที่วางตรง ๆ ในโฟลเดอร์ชื่อ Xbox = สกินทั้งตัว"}</span></div>${notes}
        <div class="row wrap small" style="margin-top:6px"><span>ชื่อขึ้นต้น</span><input id="bk-prefix" class="input" style="width:90px" placeholder="เช่น สกิน"><span>เริ่มนับที่</span><input id="bk-start" class="input" type="number" value="1" style="width:56px">
          <button id="bk-renum" class="btn xs">ตั้งชื่อเป็นตัวเลขทั้งหมด</button><button id="bk-filenames" class="btn xs">ใช้ชื่อไฟล์</button></div>
        <div style="max-height:46vh;overflow:auto;margin-top:6px"><table style="width:100%;border-collapse:collapse;font-size:12px">
          <tr class="muted small"><th></th><th></th><th style="text-align:left">ชื่อในเกม</th><th style="text-align:left">👤 ชื่อ Xbox</th><th style="text-align:left">หมวด</th><th style="text-align:left">ไฟล์</th><th style="text-align:left">ลายที่ใช้</th></tr>${rows}</table></div>`,
      buttons: [{ label: "ยกเลิก", value: false }, { label: "นำเข้าแบบปกติแทน (ไม่ล็อก)", value: "plain" }, { label: "✨ เพิ่มทั้งหมด", value: true, primary: true }],
    });
    if (r === "plain") return bulkFromList.again(plan, "normal");
    if (!r) return;
    const items = [];
    $$("#modal-body tr[data-i]").forEach((tr) => {
      if (!tr.querySelector(".bk-on").checked) return;
      const it = { ...plan.items[+tr.dataset.i] };
      const modeSel = tr.querySelector(".bk-mode");
      const catSel = tr.querySelector(".bk-cat");
      it.name = tr.querySelector(".bk-name").value.trim() || it.name;
      it.owners = ownersOf(tr.querySelector(".bk-owner").value);
      it.tex_mode = modeSel ? modeSel.value : it.tex_mode;
      const chestSel = tr.querySelector(".bk-chest");
      if (chestSel) it.chest_style = chestSel.value;
      if (catSel) {
        const cat = catSel.value;
        if (cat.startsWith("new:")) { const [, kind, ...rest] = cat.split(":"); it.category = ""; it.new_category = { kind, name: rest.join(":") }; }
        else { it.category = cat; delete it.new_category; }
      }
      items.push(it);
    });
    if (!items.length) return;
    const unlocked = items.filter((it) => !it.owners.length).length;
    if (unlocked && !(await confirmBox("บางชุดไม่มีชื่อ Xbox", `${unlocked} ชุดไม่ได้ใส่ชื่อ Xbox — ชุดพวกนี้ทุกคนจะเห็น\nเพิ่มต่อไหม?`, "เพิ่มต่อ"))) return;
    setStatus(`กำลังเพิ่ม ${items.length} ชุด…`, "busy");
    const res = await api("/api/bulk/commit", { items, color: $("#color-select").value, bold: $("#bold-check").checked });
    if (!res.ok) return modal({ title: "นำเข้าไม่สำเร็จ", body: res.error || "?" });
    const failed = (res.failed || []).length;
    const errs = ((S.state && S.state.validation && S.state.validation.errors) || []).length;
    const aside = (plan.aside || []).map((a) => `  • ${a.folder} (${a.owner}) — ${a.files.join(", ")}`).join("\n");
    modal({ title: "นำเข้าเรียบร้อย", body: `เพิ่ม ${res.added} ชุด (ล็อกให้ ${new Set(items.flatMap((it) => it.owners)).size} คน)${(res.chest || []).length ? `\nใส่ชื่อเข้าชุดอก ${res.chest.length} คน` : ""}${failed ? `\nข้าม ${failed} ชุด (ดูในบันทึกด้านล่าง)` : ""}${errs ? `\n⚠ build ยังไม่ผ่าน ${errs} ข้อ — ดูในบันทึกด้านล่าง` : ""}${aside ? `\n\nแยกไว้ทำทีหลัง (มีไฟล์แอดออน ยังไม่ได้นำเข้า):\n${aside}` : ""}\n\nเปิดแท็บ «ตู้เสื้อผ้า» เพื่อดู/แก้ชื่อ/เปลี่ยนเจ้าของได้` });
  }
  /** วิเคราะห์ไฟล์ชุดเดิมใหม่ด้วยโหมดอื่น (ไม่ต้องอัปโหลดซ้ำ) */
  bulkFromList.again = async (plan, mode) => {
    const again = await api("/api/bulk/analyze", { items: plan.staged, mode });
    if (!again.ok) return modal({ title: "วิเคราะห์ไม่ได้", body: again.error });
    again.staged = plan.staged;
    again.mode === "owners" ? ownerReview(again) : bulkReview(again);
  };
  const MODE_TH = { skins: "มีแต่รูปสกิน → ทุกรูปเป็นชุด «เปลี่ยนลายทั้งตัว» ชื่อ 1, 2, 3…", heads: "มีแต่รูปสกินหัว (ตัว/แขน/ขาโปร่งใส) → หัวซ้อนบนตัว เห็นสกินตัวด้วย", models: "มีแต่โมเดล → โมเดลละชุด ใช้ลายตามชุดในตู้ + สกินผู้เล่น", model_folders: "โฟลเดอร์ละชุด → โมเดล + สกินของโมเดลนั้น" };
  const ARMS_TH = { classic: "แขนใหญ่ (Steve)", slim: "แขนเล็ก (Alex)" };
  // (29 ก.ย.) หมวดหัว: ชื่อ/ไอดีมีคำว่า head/hair/หัว/ผม (ตรงกับ _headlike ฝั่ง server)
  const isHeadCat = (c) => /head|hair|หัว|ผม/i.test(c.id + " " + stripMc(c.name));
  async function bulkReview(plan) {
    const cats = S.state.data.categories;
    const wantSkin = plan.mode === "skins";
    const wantHead = plan.mode === "heads";
    const pick = () => {
      const all = S.state.data.categories.filter((c) => (wantSkin ? c.kind === "skin" : c.kind === "overlay"));
      return wantHead ? [...all.filter(isHeadCat), ...all.filter((c) => !isHeadCat(c))] : all;
    };
    let fit = pick();
    if (!fit.length || (wantHead && !fit.some(isHeadCat))) {
      // ไม่มีหมวดชนิดที่ต้องการ - สร้างให้เลย (รูปสกินหัว -> หมวด Head ไม่ใช่ "ชุดโมเดล")
      const name = wantSkin ? "§0§lชุด (Outfit)" : wantHead ? "§0§lHead" : "§0§lชุดโมเดล (Models)";
      const r = await api("/api/category/add", { name, kind: wantSkin ? "skin" : "overlay", slot: "" });
      if (!r.ok) return modal({ title: "สร้างหมวดไม่ได้", body: r.error });
      fit = pick();
    }
    const nHead = plan.items.filter((it) => it.std_head).length;
    const headNote = wantSkin && nHead
      ? `<div class="small" style="margin-top:4px;color:var(--warn)">⚠ ${nHead} รูปเป็นสกินหัวล้วน → ใส่เป็น <b>หัวซ้อนในหมวดหัว</b> ให้เอง (ถ้าใส่เป็นสกินทั้งตัว ตัวจะหาย เห็นแต่หัว)</div>` : "";
    const rows = plan.items.map((it, i) => `<tr data-i="${i}">
        <td><input type="checkbox" class="bk-on" checked></td>
        <td class="bk-thumb">${it.texture && it.tex_mode === "file" ? `<img src="/api/staged/${it.texture}" style="width:36px;height:36px;object-fit:contain;image-rendering:pixelated">` : (it.model ? "◼" : "🖼")}</td>
        <td><input class="input bk-name" value="${esc(it.name)}" style="padding:3px 6px"></td>
        <td class="small muted bk-src">${esc(it.src)}${it.std_head && wantSkin ? ` <b style="color:var(--warn)">→ หมวดหัว (ซ้อน)</b>` : ""}</td>
        <td>${it.model ? `<select class="select bk-mode" style="padding:2px 6px;font-size:11px">
            <option value="file" ${it.tex_mode === "file" ? "selected" : ""} ${it.texture ? "" : "disabled"}>ไฟล์สกิน</option>
            <option value="outfit" ${it.tex_mode === "outfit" ? "selected" : ""}>👗 ตามชุด + สกินผู้เล่น</option>
            <option value="player" ${it.tex_mode === "player" ? "selected" : ""}>🧍 สกินผู้เล่นเท่านั้น</option></select>` : "สกินทั้งตัว"}</td>
      </tr>`).join("");
    const r = await modal({
      wide: true,
      title: `นำเข้าทีเดียว ${plan.items.length} ชุด`,
      html: `<div class="small" style="margin-bottom:6px">ตรวจพบ: <b>${esc(MODE_TH[plan.mode] || plan.mode)}</b> (โมเดล ${plan.counts.models} · รูป ${plan.counts.images})</div>${headNote}
        <div class="row wrap small"><span>ใส่หมวด</span><select id="bk-cat" class="select">${fit.map((c) => `<option value="${c.id}">${esc(stripMc(c.name))}</option>`).join("")}</select>
          <span>ชื่อขึ้นต้น</span><input id="bk-prefix" class="input" style="width:110px" placeholder="เช่น ชุด"><span>เริ่มนับที่</span><input id="bk-start" class="input" type="number" value="1" style="width:64px">
          <button id="bk-renum" class="btn xs">ตั้งชื่อเป็นตัวเลขทั้งหมด</button><button id="bk-filenames" class="btn xs">ใช้ชื่อไฟล์</button></div>
        <div class="row wrap small" style="margin-top:4px"><span>👤 ล็อกให้เฉพาะ (ชื่อ Xbox)</span><input id="bk-owners" class="input" style="width:220px" placeholder="เว้นว่าง = ทุกคนเห็น / หลายคนคั่นด้วย ,"></div>
        <div style="max-height:46vh;overflow:auto;margin-top:6px"><table style="width:100%;border-collapse:collapse;font-size:12px">
          <tr class="muted small"><th></th><th></th><th style="text-align:left">ชื่อในเกม (แก้ได้)</th><th style="text-align:left">ไฟล์</th><th style="text-align:left">ลายที่ใช้</th></tr>${rows}</table></div>`,
      buttons: [{ label: "ยกเลิก", value: false }, { label: `✨ เพิ่มทั้งหมด`, value: true, primary: true }],
    });
    // (ปุ่มใน modal ทำงานผ่าน delegation ด้านล่าง ค่าถูกอ่านตอนกดตกลง)
    if (!r) return;
    const items = [];
    $$("#modal-body tr[data-i]").forEach((tr) => {
      if (!tr.querySelector(".bk-on").checked) return;
      const it = plan.items[+tr.dataset.i];
      const modeSel = tr.querySelector(".bk-mode");
      items.push({ ...it, name: tr.querySelector(".bk-name").value.trim() || it.name, tex_mode: modeSel ? modeSel.value : it.tex_mode });
    });
    const category = $("#bk-cat").value;
    const owners = ownersOf(($("#bk-owners") || {}).value);
    if (!items.length) return;
    setStatus(`กำลังเพิ่ม ${items.length} ชุด…`, "busy");
    const res = await api("/api/bulk/commit", { category, items, owners, color: $("#color-select").value, bold: $("#bold-check").checked });
    if (!res.ok) return modal({ title: "นำเข้าไม่สำเร็จ", body: res.error || "?" });
    const failed = (res.failed || []).length;
    modal({ title: "นำเข้าเรียบร้อย", body: `เพิ่ม ${res.added} ชุด${failed ? `\nข้าม ${failed} ชุด (ดูในบันทึกด้านล่าง)` : ""}\nเปิดแท็บ «ตู้เสื้อผ้า» เพื่อดู/แก้ชื่อได้` });
  }
  // ปุ่มช่วยตั้งชื่อใน modal (delegation เพราะ modal สร้างใหม่ทุกครั้ง)
  document.addEventListener("click", (e) => {
    if (e.target.id === "bk-renum" || e.target.id === "bk-filenames") {
      e.preventDefault();
      const prefix = ($("#bk-prefix") || {}).value || "";
      let n = parseInt(($("#bk-start") || {}).value || "1", 10) || 1;
      $$("#modal-body tr[data-i]").forEach((tr) => {
        const inp = tr.querySelector(".bk-name");
        if (e.target.id === "bk-renum") inp.value = (prefix ? prefix + " " : "") + (n++);
        else inp.value = (prefix ? prefix + " " : "") + (tr.querySelector(".bk-src") || tr.children[3]).textContent.split("/").pop().replace(/\.geo\.json$|\.json$|\.(png|tga|jpe?g|webp|bmp)$/i, "");
      });
    }
  });
  $("#btn-bulk-zip").addEventListener("click", () => $("#bulk-zip-input").click());
  $("#bulk-zip-input").addEventListener("change", (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) bulkFromList([{ file: f, rel: f.name }]); });
  $("#btn-bulk-folder").addEventListener("click", () => $("#bulk-folder-input").click());
  $("#bulk-folder-input").addEventListener("change", (e) => { const list = Array.from(e.target.files).map((f) => ({ file: f, rel: f.webkitRelativePath || f.name })); e.target.value = ""; if (list.length) bulkFromList(list); });
  $("#btn-bulk-owner").addEventListener("click", () => $("#bulk-owner-input").click());
  $("#bulk-owner-input").addEventListener("change", (e) => { const list = Array.from(e.target.files).map((f) => ({ file: f, rel: f.webkitRelativePath || f.name })); e.target.value = ""; if (list.length) bulkFromList(list, "owners"); });

  // drag & drop
  function bindDrop(el, handler) {
    ["dragenter", "dragover"].forEach((ev) => el.addEventListener(ev, (e) => { e.preventDefault(); e.stopPropagation(); el.classList.add("over"); }));
    ["dragleave", "drop"].forEach((ev) => el.addEventListener(ev, (e) => { e.preventDefault(); e.stopPropagation(); el.classList.remove("over"); }));
    el.addEventListener("drop", (e) => handler(e.dataTransfer.files, e.dataTransfer));
  }
  async function smartDrop(files, dt) {
    const list = dt ? await readDropEntries(dt) : Array.from(files).map((f) => ({ file: f, rel: f.name }));
    if (isBulkDrop(list)) return bulkFromList(list);
    stageFiles(list.map((x) => x.file));
  }
  bindDrop($("#dropzone"), (files, dt) => smartDrop(files, dt));
  $("#dropzone").addEventListener("click", () => $("#dz-input").click());
  $("#dz-input").addEventListener("change", (e) => { smartDrop(e.target.files, null); e.target.value = ""; });
  for (const kind of ["model", "texture", "icon"]) {
    const el = $("#slot-" + kind);
    bindDrop(el, (files) => stageFiles(files, kind === "model" ? null : kind));
    $(".slot-browse", el).addEventListener("click", () => $(".slot-input", el).click());
    $(".slot-input", el).addEventListener("change", (e) => { stageFiles(e.target.files, kind === "model" ? null : kind); e.target.value = ""; });
    $(".slot-clear", el).addEventListener("click", () => { setStage(kind, null); if (kind === "model") $("#lib-model").value = ""; if (kind === "texture") $("#lib-texture").value = ""; syncPairing(); renderCatInfo(); refreshPreview(); });
  }
  function setTexMode(mode) {
    S.texMode = mode; S.playerSkin = mode !== "file";
    $("#tex-mode").value = mode; $("#player-skin-check").checked = S.playerSkin;
    renderSlot("texture"); renderCatInfo(); refreshPreview();
  }
  $("#tex-mode").addEventListener("change", (e) => {
    setTexMode(e.target.value);
    if (S.texMode !== "file") log("info", "ชุดนี้จะใช้" + (S.texMode === "outfit" ? PLAYER_OUTFIT_LABEL : PLAYER_SKIN_LABEL) + " — ใช้ได้กับหมวดแบบโมเดล 3D เท่านั้น");
  });
  $("#player-skin-check").addEventListener("change", (e) => setTexMode(e.target.checked ? "player" : "file"));
  // วางไฟล์ตรงไหนของหน้าก็รับ (กันเบราว์เซอร์เปิดไฟล์แทน)
  window.addEventListener("dragover", (e) => e.preventDefault());
  window.addEventListener("drop", (e) => { e.preventDefault(); if ($("#tab-add").classList.contains("active")) smartDrop(e.dataTransfer.files, e.dataTransfer); });

  // ── แท็บเพิ่มชุด: ฟอร์ม ─────────────────────────────────────────────────

  function renderCatSelect() {
    const sel = $("#cat-select");
    sel.innerHTML = "";
    for (const c of S.state.data.categories) {
      const o = document.createElement("option");
      o.value = c.id; o.textContent = `${stripMc(c.name)}  ·  ${KIND_TH(c.kind)} · ${c.options.length} ชุด`;
      sel.appendChild(o);
    }
    if (!S.state.data.categories.length) sel.innerHTML = '<option value="">- ยังไม่มีหมวด -</option>';
    sel.value = S.selCat || "";
  }
  $("#cat-select").addEventListener("change", (e) => { S.selCat = e.target.value; S.selOpt = null; renderCatInfo(); renderLibSelects(); });

  function renderCatInfo() {
    const c = curCat(), el = $("#cat-info");
    el.className = "small muted";
    if (!c) { el.textContent = "ยังไม่มีหมวด - กด «＋ หมวดใหม่» ก่อนนะคะ"; return; }
    if (c.kind === "skin") {
      if (S.playerSkin) { el.className = "small warn"; el.textContent = "⚠ «" + PLAYER_SKIN_LABEL + "» ใช้กับหมวดแบบ «สกิน» ไม่ได้ (หมวดนี้คือตัวเปลี่ยนสกินเอง) → ย้ายไปหมวดแบบ «โมเดลซ้อน»"; el.style.whiteSpace = "pre-line"; return; }
      if (S.stage.model) { el.className = "small warn"; el.textContent = "⚠ มีโมเดลอยู่ในช่อง แต่หมวดนี้เป็นแบบ «เปลี่ยนลายทั้งตัว» ที่ไม่ใช้โมเดล\nกดเพิ่มได้เลย โปรแกรมจะเสนอเปลี่ยนหมวดนี้เป็นแบบ «โมเดล 3D» ให้ (ถ้าหมวดยังว่าง)"; }
      else el.textContent = `หมวดแบบ «เปลี่ยนลายทั้งตัว» = ใส่ไฟล์ png สกินทั้งตัว ไม่มีโมเดล — ใช้ช่อง ${SLOT_LABEL[c.slot]}`;
    } else el.textContent = `หมวดแบบ «โมเดล 3D» = ชิ้นส่วนซ้อนบนตัวผู้เล่น ต้องมี .geo.json + (ไฟล์สกิน หรือ ติ๊กใช้สกินผู้เล่น) — ใช้ช่อง ${SLOT_LABEL[c.slot]}`;
    el.style.whiteSpace = "pre-line";
  }

  (function initColors() {
    const sel = $("#color-select");
    for (const [label, code] of MC_COLORS) { const o = document.createElement("option"); o.value = code; o.textContent = label; sel.appendChild(o); }
    sel.value = "§5";
  })();
  const prefix = () => $("#color-select").value + ($("#bold-check").checked ? "§l" : "");
  function renderNamePreview() {
    const raw = $("#name-input").value.trim();
    $("#name-preview").textContent = `ในเกมจะขึ้นว่า:  ${raw || "(ยังไม่ได้ใส่ชื่อ)"}    ·    เก็บจริงเป็น  ${prefix()}${raw}`;
  }
  $("#name-input").addEventListener("input", renderNamePreview);
  $("#color-select").addEventListener("change", renderNamePreview);
  $("#bold-check").addEventListener("change", renderNamePreview);

  function renderLibSelects() {
    const models = Object.keys(S.state.data.models).sort();
    const lm = $("#lib-model");
    lm.innerHTML = '<option value="">- ไม่ใช้ -</option>' + models.map((g) => `<option value="${esc(g)}">${esc(g)}</option>`).join("");
    const lt = $("#lib-texture");
    const geo = currentGeometry();
    const allowed = allowedTextures(geo);
    const known = (allowed || Array.from(new Set([...Object.keys(S.state.data.textures), ...Object.keys(S.state.used_textures || {})])).sort()).filter((t) => t !== PLAYER_SKIN() && t !== PLAYER_OUTFIT());
    lt.innerHTML = '<option value="">- ไม่ใช้ -</option>' + known.map((t) => `<option value="${esc(t)}">${esc(t)}</option>`).join("");
    if (S.stage.model && S.stage.model.geometry && !S.stage.model.id) lm.value = S.stage.model.geometry;
    if (S.stage.texture && S.stage.texture.rp) lt.value = S.stage.texture.rp;
  }
  function allowedTextures(geo) {
    const e = geo && S.state.data.models[geo];
    if (!e || !e.locked) return null;
    return (e.textures || []).slice();
  }
  $("#lib-model").addEventListener("change", (e) => {
    const g = e.target.value;
    if (!g) setStage("model", null);
    else { const entry = S.state.data.models[g]; setStage("model", { geometry: g, file: entry.file, name: entry.file.split("/").pop() }); autoSwitchCategory(); $("#attach-select").value = entry.attach_part || ""; }
    syncPairing(); renderCatInfo(); refreshPreview();
  });
  $("#lib-texture").addEventListener("change", (e) => {
    const t = e.target.value;
    setStage("texture", t ? { rp: t, name: t.split("/").pop() + ".png" } : null);
    refreshPreview();
  });
  function syncPairing() {
    const geo = currentGeometry(), el = $("#pair-note");
    renderLibSelects();
    if (!geo) { el.textContent = ""; return; }
    const allowed = allowedTextures(geo);
    if (allowed === null) { el.textContent = S.state.data.models[geo] ? `โมเดล ${geo} ยังไม่ได้ล็อกคู่ - ใช้กับ texture ไหนก็ได้` : ""; return; }
    el.textContent = `⚠ โมเดล ${geo} ถูกล็อกให้ใช้ได้เฉพาะ:\n` + (allowed.map((a) => "   • " + a).join("\n") || "   (ยังไม่ได้เลือกไว้เลย)");
    el.style.whiteSpace = "pre-line";
    if (allowed.length && !S.stage.texture) { setStage("texture", { rp: allowed[0], name: allowed[0].split("/").pop() + ".png" }); $("#lib-texture").value = allowed[0]; }
  }

  // ── พรีวิว ───────────────────────────────────────────────────────────────

  $$("#view-mode button").forEach((b) => b.addEventListener("click", () => { $$("#view-mode button").forEach((x) => x.classList.toggle("active", x === b)); S.viewMode = b.dataset.mode; refreshPreview(); }));
  $("#mannequin-check").addEventListener("change", (e) => { S.mannequin = e.target.checked; refreshPreview(); if ($("#tab-wardrobe").classList.contains("active")) showDetail(); });
  $("#btn-reset-view").addEventListener("click", () => S.viewers.add && S.viewers.add.resetView());

  async function refreshPreview() {
    ensureViewer("add", "#viewer");
    const img = $("#preview-img"), msg = $("#preview-msg"), v = S.viewers.add;
    const canvas = $("#viewer");
    if (S.viewMode !== "3d") {
      const item = S.viewMode === "skin" ? (S.playerSkin ? null : S.stage.texture) : S.stage.icon;
      canvas.style.visibility = "hidden";
      if (S.viewMode === "skin" && S.playerSkin) { img.hidden = true; msg.hidden = false; msg.textContent = PLAYER_SKIN_LABEL + "\n(ในเกมจะใช้ลายสกินที่ผู้เล่นใส่อยู่ตอนนั้น)"; return; }
      if (!item) { img.hidden = true; msg.hidden = false; msg.textContent = S.viewMode === "skin" ? "ยังไม่ได้ใส่ไฟล์สกิน" : "ยังไม่มีไอคอน\n(กด «ใช้มุมนี้ทำไอคอน» ให้สร้างจากโมเดลได้)"; return; }
      msg.hidden = true; img.hidden = false; img.src = itemUrl(item);
      return;
    }
    canvas.style.visibility = "visible"; img.hidden = true;
    const modelUrl = S.stage.model ? itemUrl(S.stage.model) : null;
    const texUrl = S.playerSkin ? null : (S.stage.texture ? itemUrl(S.stage.texture) : null);
    const refs = stageRefs();
    if (!modelUrl && S.playerSkin) { if (S.viewers.add) S.viewers.add.clear(); msg.hidden = false; msg.textContent = "ใส่โมเดลด้วยนะคะ — โมเดลจะถูกแปะด้วยสกินของผู้เล่นในเกม"; return; }
    await showIn("add", "#preview-msg", modelUrl, texUrl, S.mannequin, { model: refs.model, texture: refs.texture });
  }

  $("#btn-snapshot").addEventListener("click", () => {
    const v = S.viewers.add;
    if (!v || !v.model) { log("warn", "ยังไม่มีโมเดล/สกินให้ถ่ายรูป"); return; }
    const png = v.snapshot(256);
    setStage("icon", { png, name: "ไอคอนจากมุมที่เลือก" });
    $$("#view-mode button").forEach((x) => x.classList.toggle("active", x.dataset.mode === "icon"));
    S.viewMode = "icon"; refreshPreview();
    log("ok", "สร้างไอคอนจากมุมที่เห็นแล้ว");
  });

  // ── เพิ่มเข้าตู้ ────────────────────────────────────────────────────────

  $("#btn-add").addEventListener("click", () => addOutfit(false));
  $("#btn-clear").addEventListener("click", clearForm);

  async function addOutfit(force) {
    // (8 ต.ค.) ติ๊ก «🫁 นี่คืออก» = ไม่ต้องเลือกหมวด (เซิร์ฟเวอร์ใส่หมวดอกให้ / สร้างให้ถ้ายังไม่มี)
    const chest = !!($("#chest-check") || {}).checked;
    const c = chest ? { kind: "overlay", name: "อก" } : curCat();
    if (!c) return modal({ title: "ยังไม่มีหมวด", body: "สร้างหมวดก่อนนะคะ (ปุ่ม ＋ หมวดใหม่)" });
    const name = $("#name-input").value.trim();
    if (!name) return modal({ title: "ยังไม่ได้ตั้งชื่อ", body: "ใส่ชื่อชุดก่อนนะคะ" });
    if (!S.stage.texture && !S.playerSkin) {
      if (!S.stage.model) return modal({ title: "ยังไม่มีสกิน", body: "ชุดหนึ่งชุดต้องมีไฟล์ texture (.png)" });
      // มีโมเดลแต่ไม่มี png = เกือบแน่ว่าจะให้ใช้สกินผู้เล่น เสนอให้เลย
      // (25 ก.ย.) ตั้ง «ตามชุด + สกินผู้เล่น» เป็นปุ่มหลัก — โมเดลที่ใช้ลายสกิน (อก/ตัว/แขน) ต้องตามตัวทั้งสองกรณี
      const pick = await modal({ title: "ไม่มีไฟล์สกิน", body: `โมเดล ${S.stage.model.name || currentGeometry()} ยังไม่มีไฟล์สกิน (.png)\n\nจะให้โมเดลนี้ใช้ลายอะไร?\n👗 ตามชุด + สกินผู้เล่น (แนะนำ) = ใส่ชุดในตู้อยู่ใช้ลายชุดนั้น ไม่ใส่ก็ใช้สกินผู้เล่น → ลายตรงกับตัวเสมอ\n🧍 สกินผู้เล่นเท่านั้น = ใช้ลายสกินที่ผู้เล่นใส่อยู่ในเกม ใส่ชุดในตู้แล้วโมเดลนี้ไม่เปลี่ยนตาม`, buttons: [{ label: "ยกเลิก", value: false }, { label: "🧍 สกินผู้เล่นเท่านั้น", value: "player" }, { label: "👗 ตามชุด + สกินผู้เล่น", value: "outfit", primary: true }] });
      if (!pick) return;
      setTexMode(pick);
    }
    if (c.kind === "skin" && (S.playerSkin || S.stage.model)) {
      const r = await resolveWrongKind(c, !!S.stage.model);
      if (!r) return;
      return addOutfit(r === "force");
    }
    if (c.kind === "overlay" && !S.stage.model) return modal({ title: "ยังไม่มีโมเดล", body: `หมวด «${stripMc(c.name)}» เป็นแบบโมเดล 3D ต้องมีไฟล์ .geo.json ด้วย` });
    setStatus("กำลังเพิ่ม…", "busy");
    const refs = stageRefs();
    const owners = ownersOf($("#owners-input").value);
    const res = await api("/api/outfit/add", { category: chest ? "" : S.selCat, chest, name, color: $("#color-select").value, bold: $("#bold-check").checked, owners, ...refs, attach: $("#attach-select").value || "", force_skin: !!force });
    if (res.ok) { clearForm(); S.selOpt = res.option; return; }
    if (res.needs === "skin_model_conflict") {
      setStatus("พร้อม");
      const r = await resolveWrongKind(curCat(), true);
      if (!r) return;
      return addOutfit(r === "force");
    }
    setStatus("เพิ่มไม่สำเร็จ", "err");
    log("err", "เพิ่มชุดไม่สำเร็จ: " + (res.error || "?"));
    modal({ title: "เพิ่มชุดไม่สำเร็จ", body: res.error || "?" });
  }

  /** หมวดที่เลือกเป็นแบบ «เปลี่ยนลายทั้งตัว» แต่ชุดนี้มีโมเดล/ใช้สกินผู้เล่น
   *  คืน "retry" (แก้หมวดแล้ว ลองเพิ่มใหม่), "force" (ยอมทิ้งโมเดล), null (ยกเลิก) */
  async function resolveWrongKind(c, hasModel) {
    const empty = !c.options.length;
    const overlays = S.state.data.categories.filter((x) => x.kind === "overlay");
    const what = hasModel ? `โมเดล ${(S.stage.model && S.stage.model.name) || currentGeometry()}` : PLAYER_SKIN_LABEL;
    const buttons = [{ label: "ยกเลิก", value: null }];
    if (hasModel && !S.playerSkin) buttons.push({ label: "ทิ้งโมเดล เพิ่มเป็นลายทั้งตัว", value: "force" });
    for (const o of overlays.slice(0, 2)) buttons.push({ label: `ย้ายไปหมวด «${stripMc(o.name)}»`, value: "move:" + o.id, primary: !empty && o === overlays[0] });
    if (empty) buttons.push({ label: `เปลี่ยนหมวด «${stripMc(c.name)}» เป็นแบบโมเดล 3D`, value: "convert", primary: true });
    buttons.push({ label: "สร้างหมวดใหม่แบบโมเดล 3D", value: "new" });
    const choice = await modal({
      title: "หมวดนี้เป็นแบบ «เปลี่ยนลายทั้งตัว»",
      body: `หมวด «${stripMc(c.name)}» ถูกสร้างเป็นแบบ «เปลี่ยนลายทั้งตัว» (รับแค่ไฟล์ png สกินทั้งตัว)\nแต่ชุดนี้ใช้ ${what} → ต้องอยู่ในหมวดแบบ «โมเดล 3D»\n\n` +
        (empty ? "หมวดนี้ยังว่าง เปลี่ยนชนิดหมวดได้เลย" : "หมวดนี้มีชุดอยู่แล้ว เปลี่ยนชนิดไม่ได้ ให้ย้ายไปหมวดอื่นหรือสร้างหมวดใหม่"),
      buttons,
    });
    if (!choice) return null;
    if (choice === "force") return "force";
    if (choice === "convert") {
      const r = await api("/api/category/kind", { category: c.id, kind: "overlay" });
      if (!r.ok) { modal({ title: "เปลี่ยนไม่ได้", body: r.error }); return null; }
      renderCatSelect(); renderCatInfo();
      return "retry";
    }
    if (choice.startsWith("move:")) { S.selCat = choice.slice(5); renderCatSelect(); renderCatInfo(); return "retry"; }
    if (choice === "new") { await newCategory(); return curCat() && curCat().kind === "overlay" ? "retry" : null; }
    return null;
  }

  // ── หมวด ────────────────────────────────────────────────────────────────

  async function newCategory() {
    const r = await modal({
      title: "สร้างหมวดใหม่",
      html: `<div class="field">หมวดคือกลุ่มของชุด เช่น ชุด / ทรงผม / ปีก</div>
        <div class="field"><label class="lbl">ชื่อหมวด</label><input id="nc-name" class="input" placeholder="เช่น §0§lปีก (Wings)"></div>
        <div class="field"><label class="lbl">ชนิด</label>
          <label class="check"><input type="radio" name="nc-kind" value="overlay" checked> <b>โมเดล 3D</b> — ชิ้นส่วนซ้อนบนตัวผู้เล่น (ผม / หน้าอก / ปีก) มี .geo.json ใช้ไฟล์สกินหรือสกินผู้เล่นก็ได้</label><br>
          <label class="check"><input type="radio" name="nc-kind" value="skin"> <b>เปลี่ยนลายทั้งตัว</b> — ไฟล์ png สกินทั้งตัว ไม่มีโมเดล (มีได้หมวดเดียว)</label>
          <div class="muted small" style="margin-top:4px">ถ้าไฟล์ของชุดมี .geo.json ให้เลือก «โมเดล 3D» เสมอ</div></div>
        <div class="field"><label class="lbl">ช่องเก็บค่าในเกม</label>
          <select id="nc-slot" class="select"><option value="">เลือกให้อัตโนมัติ</option>${Object.entries(SLOT_LABEL).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select>
          <div class="muted small">เกมมี 3 ช่อง ถ้าใช้ครบแล้วหมวดใหม่จะไปแชร์ช่องเดิม ระบบคำนวณให้เอง</div></div>`,
      buttons: [{ label: "ยกเลิก", value: false }, { label: "สร้างหมวด", value: true, primary: true }],
    });
    // อ่านค่าก่อน modal ถูกล้าง (modal ล้าง body ตอนเปิดครั้งถัดไป)
    if (!r) return;
    const name = ($("#nc-name") || {}).value || "";
    const kind = ($('input[name="nc-kind"]:checked') || {}).value || "overlay";
    const slot = ($("#nc-slot") || {}).value || "";
    if (!name.trim()) return modal({ title: "ยังไม่ได้ตั้งชื่อ", body: "ใส่ชื่อหมวดก่อนนะคะ" });
    const res = await api("/api/category/add", { name: name.trim(), kind, slot });
    if (!res.ok) return modal({ title: "สร้างหมวดไม่ได้", body: res.error });
    const cats = S.state.data.categories;
    S.selCat = cats[cats.length - 1].id; renderCatSelect(); renderCatInfo();
  }
  $("#btn-cat-new").addEventListener("click", newCategory);
  $("#btn-cat-new2").addEventListener("click", newCategory);

  // ── ตู้เสื้อผ้า ───────────────────────────────────────────────────────

  // (16 ต.ค.) ลากวางชุดข้ามหมวด — ผู้ใช้: "อยากให้แต่ละอันจับลากเลื่อนแต่ละอันไปหมวดหมู่อื่นได้"
  //   ลากแถวชุด -> วางบนแถวชุดอื่น (ก่อน/หลัง) / บนหัวหมวด (ต่อท้าย) / ช่องว่างของหมวดว่าง
  //   ข้ามชนิดหมวดไม่ได้ («เปลี่ยนลายทั้งตัว» <-> «โมเดล 3D») -> ขึ้นกรอบแดง วางไม่ลง
  const DROP_CLASSES = ["drop-before", "drop-after", "drop-into", "drop-no"];
  function dragCleanup() {
    S.drag = null;
    document.querySelectorAll(".dragging, .drop-before, .drop-after, .drop-into, .drop-no").forEach((el) => el.classList.remove("dragging", ...DROP_CLASSES));
    const l = $("#ward-list");
    if (l) l.classList.remove("drag-on");
  }
  /** el = จุดวางของหมวด c / indexOf(e) = ลำดับที่จะวาง / classOf(e) = กรอบที่โชว์ (ไม่ใส่ = drop-into) */
  function dropTarget(el, c, indexOf, classOf) {
    const mark = (e) => {
      el.classList.remove(...DROP_CLASSES);
      if (!S.drag) return false;
      if (S.drag.kind !== c.kind) { el.classList.add("drop-no"); return false; }
      el.classList.add(classOf ? classOf(e) : "drop-into");
      return true;
    };
    el.addEventListener("dragenter", (e) => { if (mark(e)) e.preventDefault(); });
    el.addEventListener("dragover", (e) => {
      if (!mark(e)) { if (e.dataTransfer) e.dataTransfer.dropEffect = "none"; return; }
      e.preventDefault();
      e.dataTransfer.dropEffect = "move";
    });
    el.addEventListener("dragleave", (e) => { if (!el.contains(e.relatedTarget)) el.classList.remove(...DROP_CLASSES); });
    el.addEventListener("drop", (e) => {
      e.preventDefault();
      e.stopPropagation();
      const d = S.drag;
      const index = indexOf(e);
      dragCleanup();
      if (!d) return;
      if (d.kind !== c.kind) {
        return modal({ title: "ย้ายข้ามชนิดหมวดไม่ได้", body: `หมวด «${stripMc(c.name)}» เป็นแบบ «${KIND_TH(c.kind)}»\nชุดที่ลากมาเป็นแบบ «${KIND_TH(d.kind)}» — เก็บชุดคนละแบบ (สกินทั้งตัวไม่มีโมเดล / โมเดล 3D ต้องมีโมเดล)` });
      }
      if (d.cat === c.id && (index === d.index || index === d.index + 1)) return;      // ปล่อยที่เดิม
      moveOutfitTo(d, c, index);
    });
  }
  async function moveOutfitTo(d, c, index) {
    const r = await api("/api/outfit/move_to", { category: d.cat, option: d.opt, to_category: c.id, index });
    if (!r.ok) return modal({ title: "ย้ายไม่ได้", body: r.error || "ไม่ทราบสาเหตุ" });
    if (S.selOpt === d.opt) { S.selCat = c.id; renderWardrobe(); showDetail(); }
  }
  // ลากใกล้ขอบบน/ล่างของรายการ = เลื่อนรายการให้เอง (รายการยาวลากข้ามหมวดได้)
  (function autoScrollWhileDragging() {
    const l = $("#ward-list");
    if (!l) return;
    l.addEventListener("dragover", (e) => {
      if (!S.drag) return;
      const r = l.getBoundingClientRect(), edge = 48;
      if (e.clientY < r.top + edge) l.scrollTop -= Math.ceil((r.top + edge - e.clientY) / 3);
      else if (e.clientY > r.bottom - edge) l.scrollTop += Math.ceil((e.clientY - (r.bottom - edge)) / 3);
    });
  })();

  function renderWardrobe() {
    const list = $("#ward-list");
    const total = S.state.data.categories.reduce((n, c) => n + c.options.length, 0);
    $("#ward-title").textContent = `ชุดทั้งหมดในตู้  (${total} ชุด)`;
    list.innerHTML = "";
    if (!S.state.data.categories.length) { list.innerHTML = '<div class="empty">ยังไม่มีหมวดเลย - กด «＋ หมวดใหม่» เพื่อเริ่ม</div>'; return; }
    for (const c of S.state.data.categories) {
      const head = document.createElement("div");
      head.className = "cat-head";
      head.innerHTML = `<span class="name">${esc(stripMc(c.name))}</span><span class="meta">${KIND_TH(c.kind)} · ${SLOT_LABEL[c.slot]} · ${c.options.length} ชุด</span>
        <span class="push"></span>
        <button class="btn xs" data-act="rename" title="เปลี่ยนชื่อหมวด">✎</button>
        <button class="btn xs" data-act="kind" title="เปลี่ยนชนิดหมวด (ได้เฉพาะหมวดว่าง)">${c.kind === "skin" ? "→ โมเดล 3D" : "→ ลายทั้งตัว"}</button>
        <button class="btn xs" data-act="slot" title="ย้ายช่องเก็บค่า">⇄</button>
        <button class="btn xs" data-act="delete" title="ลบหมวด">🗑</button>`;
      head.querySelector('[data-act="rename"]').onclick = async () => { const n = await promptBox("เปลี่ยนชื่อหมวด", "ชื่อหมวดที่จะโชว์ในเมนู (ใส่โค้ดสีเองได้ เช่น §0§lไดโนเสาร์)", c.name); if (n && n !== c.name) api("/api/category/rename", { category: c.id, name: n }); };
      head.querySelector('[data-act="kind"]').onclick = async () => {
        const to = c.kind === "skin" ? "overlay" : "skin";
        if (c.options.length) return modal({ title: "เปลี่ยนชนิดไม่ได้", body: `หมวด «${stripMc(c.name)}» มีชุดอยู่ ${c.options.length} ชุด\nเปลี่ยนชนิดได้เฉพาะหมวดที่ว่าง (ลบชุดออกก่อน หรือสร้างหมวดใหม่)` });
        if (!(await confirmBox("เปลี่ยนชนิดหมวด", `เปลี่ยน «${stripMc(c.name)}» จาก «${KIND_TH(c.kind)}» เป็น «${KIND_TH(to)}»?\n${KIND_LONG(to)}`, "เปลี่ยน"))) return;
        const r = await api("/api/category/kind", { category: c.id, kind: to });
        if (!r.ok) modal({ title: "เปลี่ยนไม่ได้", body: r.error });
      };
      head.querySelector('[data-act="slot"]').onclick = async () => {
        const r = await modal({ title: "ย้ายช่องเก็บค่า", html: `<div>หมวด «${esc(stripMc(c.name))}» ตอนนี้ใช้ ${SLOT_LABEL[c.slot]}</div><select id="mv-slot" class="select" style="margin-top:8px">${Object.entries(SLOT_LABEL).map(([k, v]) => `<option value="${k}" ${k === c.slot ? "selected" : ""}>${v}</option>`).join("")}</select><div class="muted small" style="margin-top:6px">ผู้เล่นที่ใส่ชุดของหมวดนี้อยู่จะต้องเลือกใหม่หลังย้ายช่อง</div>`, buttons: [{ label: "ยกเลิก", value: false }, { label: "ย้าย", value: true, primary: true }] });
        const slot = ($("#mv-slot") || {}).value;
        if (r && slot && slot !== c.slot) api("/api/category/slot", { category: c.id, slot });
      };
      head.querySelector('[data-act="delete"]').onclick = () => deleteCategory(c);
      dropTarget(head, c, () => c.options.length);           // วางบนหัวหมวด = ต่อท้ายหมวดนั้น
      list.appendChild(head);
      if (!c.options.length) {
        const e = document.createElement("div"); e.className = "empty"; e.textContent = "(ยังไม่มีชุดในหมวดนี้ — ลากชุดมาวางตรงนี้ได้)";
        dropTarget(e, c, () => 0);
        list.appendChild(e);
        continue;
      }
      c.options.forEach((o, i) => {
        const row = document.createElement("div");
        row.className = "opt-row" + (S.selCat === c.id && S.selOpt === o.id ? " selected" : "");
        // (16 ต.ค.) ลากชุดไปวางหมวดอื่น / ตำแหน่งอื่น — ครึ่งบนของแถว = วางก่อน / ครึ่งล่าง = วางหลัง
        row.draggable = true;
        row.title = "ลากไปวางที่หมวดอื่น หรือสลับลำดับได้";
        row.addEventListener("dragstart", (e) => {
          S.drag = { cat: c.id, opt: o.id, kind: c.kind, index: i };
          e.dataTransfer.effectAllowed = "move";
          try { e.dataTransfer.setData("text/plain", o.id); } catch (_) { /* บางเบราว์เซอร์ */ }
          row.classList.add("dragging");
          $("#ward-list").classList.add("drag-on");
        });
        row.addEventListener("dragend", dragCleanup);
        dropTarget(row, c, (e) => {
          const r = row.getBoundingClientRect();
          return e.clientY < r.top + r.height / 2 ? i : i + 1;
        }, (e) => {
          const r = row.getBoundingClientRect();
          return e.clientY < r.top + r.height / 2 ? "drop-before" : "drop-after";
        });
        const icon = o.icon ? `<img src="${rpUrl(o.icon, ".png")}?v=${Date.now() % 1e6}" alt="">` : "?";
        const texLabel = (o.texture === PLAYER_SKIN() || o.texture === PLAYER_OUTFIT()) ? texLabelOf(o.texture) : o.texture.split("/").pop();
        row.innerHTML = `<div class="opt-thumb">${icon}</div>
          <div class="opt-body"><div class="opt-name">${i + 1}. ${esc(stripMc(o.name))}</div>
          <div class="opt-meta">${esc(texLabel)}  ·  ${esc(o.model || "ใช้ตัวผู้เล่น (สกินล้วน)")}${o.arms ? `  ·  💪 ${ARMS_TH[o.arms] || o.arms}` : ""}${attachText(o.model) ? `  ·  🔗 ${esc(attachText(o.model))}` : ""}${o.owners && o.owners.length ? `  ·  <b title="เห็น/ใส่ได้เฉพาะคนนี้">${esc(ownersLabel(o))}</b>` : ""}</div></div>
          <div class="opt-acts">
            <button class="btn xs" data-o="rename" title="เปลี่ยนชื่อชุดนี้">✎</button>
            <button class="btn xs danger" data-o="del" title="ลบชุดนี้ + ลบไฟล์ของมันทิ้ง">🗑</button>
          </div>`;
        row.onclick = () => { S.selCat = c.id; S.selOpt = o.id; renderWardrobe(); showDetail(); };
        row.querySelector('[data-o="rename"]').onclick = async (e) => {
          e.stopPropagation();
          const n = await promptBox("เปลี่ยนชื่อชุด", "ชื่อชุดที่จะโชว์ในเมนู (ใส่โค้ดสีเองได้ เช่น §5§lชุดเมด)", o.name);
          if (n && n !== o.name) api("/api/outfit/rename", { category: c.id, option: o.id, name: n });
        };
        row.querySelector('[data-o="del"]').onclick = (e) => { e.stopPropagation(); deleteOutfit(c, o); };
        list.appendChild(row);
      });
    }
  }

  // ── ลบชุด / ลบหมวด (ลบไฟล์ที่ตู้ก๊อปเข้ามาให้ทิ้งด้วย) ────────────────────

  function filesOf(opts) {
    const out = [];
    for (const o of opts) {
      if (o.texture && o.texture !== PLAYER_SKIN() && o.texture !== PLAYER_OUTFIT()) out.push("RP/" + o.texture + ".png");
      if (o.icon) out.push("RP/" + o.icon + ".png");
      const m = o.model && S.state.data.models[o.model];
      if (m && m.file) out.push("RP/" + m.file);
    }
    return Array.from(new Set(out));
  }
  const filesNote = (opts) => {
    const f = filesOf(opts);
    if (!f.length) return "";
    return `\n\nไฟล์ที่จะถูกลบไปด้วย (ถ้าไม่มีชุดอื่นใช้อยู่):\n` +
      f.slice(0, 12).map((x) => "  • " + x).join("\n") + (f.length > 12 ? `\n  … อีก ${f.length - 12} ไฟล์` : "") +
      "\n\n♻ ย้ายไปถังขยะ ไม่ได้ลบถาวร — กู้คืนได้ที่ปุ่ม «ถังขยะ» แท็บ «สร้าง / ส่งออก»";
  };

  async function deleteOutfit(c, o) {
    if (!(await confirmBox("ลบชุด", `ลบ «${stripMc(o.name)}» ออกจากหมวด «${stripMc(c.name)}»?` + filesNote([o]), "ลบ", true))) return;
    await api("/api/outfit/delete", { category: c.id, option: o.id });
    if (S.selOpt === o.id) { S.selOpt = null; showDetail(); }
  }
  async function deleteCategory(c) {
    if (!(await confirmBox("ลบหมวด", `ลบหมวด «${stripMc(c.name)}» และชุดข้างในทั้ง ${c.options.length} ชุด?` + filesNote(c.options), "ลบหมวด", true))) return;
    await api("/api/category/delete", { category: c.id });
    if (S.selCat === c.id) { S.selCat = null; S.selOpt = null; showDetail(); }
  }

  async function showDetail() {
    ensureViewer("detail", "#detail-viewer");
    const o = optOf(S.selCat, S.selOpt), c = curCat();
    const info = $("#detail-info");
    if (!o) { info.textContent = "ยังไม่ได้เลือกชุด"; if (S.viewers.detail) S.viewers.detail.clear(); $("#detail-msg").hidden = false; $("#detail-msg").textContent = "เลือกชุดจากรายการทางซ้าย"; return; }
    const idx = c.options.indexOf(o) + 1;
    const isPlayer = o.texture === PLAYER_SKIN() || o.texture === PLAYER_OUTFIT();
    info.textContent = `ชื่อในเกม : ${stripMc(o.name)}\nหมวด      : ${stripMc(c.name)}\nค่าในเกม  : ${c.slot} = ${idx}\nสกิน      : ${isPlayer ? texLabelOf(o.texture) : o.texture}\nโมเดล     : ${o.model || "- ใช้ตัวผู้เล่น -"}${c.kind === "overlay" && o.model ? `\nเชื่อม     : 🔗 ${attachText(o.model) || "อัตโนมัติ (binding / ชื่อ / ตำแหน่ง)"}` : ""}${c.kind === "skin" ? `\nแขน       : ${o.arms ? ARMS_TH[o.arms] : "ตามสกินของผู้เล่น"}` : ""}\nไอคอน     : ${o.icon || "- ใช้ของหมวด -"}\nเจ้าของ    : ${o.owners && o.owners.length ? "👤 " + o.owners.join(", ") + " (คนอื่นไม่เห็น)" : "ทุกคนเห็น"}`;
    const entry = o.model && S.state.data.models[o.model];
    const modelUrl = entry ? rpUrl(entry.file) : null;
    await showIn("detail", "#detail-msg", modelUrl, isPlayer ? null : rpUrl(o.texture, ".png"), S.mannequin, { model: o.model ? { geometry: o.model } : null, texture: isPlayer ? { player: true } : { rp: o.texture } });
  }
  $("#btn-opt-up").addEventListener("click", () => S.selOpt && api("/api/outfit/move", { category: S.selCat, option: S.selOpt, delta: -1 }));
  $("#btn-opt-down").addEventListener("click", () => S.selOpt && api("/api/outfit/move", { category: S.selCat, option: S.selOpt, delta: 1 }));
  $("#btn-opt-rename").addEventListener("click", async () => { const o = optOf(S.selCat, S.selOpt); if (!o) return; const n = await promptBox("เปลี่ยนชื่อชุด", "ชื่อชุดที่จะโชว์ในเมนู (ใส่โค้ดสีเองได้ เช่น §5§lชุดเมด)", o.name); if (n && n !== o.name) api("/api/outfit/rename", { category: S.selCat, option: S.selOpt, name: n }); });
  $("#btn-opt-delete").addEventListener("click", () => {
    const o = optOf(S.selCat, S.selOpt), c = curCat();
    if (!o || !c) return modal({ title: "ยังไม่ได้เลือกชุด", body: "คลิกชุดในรายการทางซ้ายก่อน แล้วค่อยกดลบ\n(หรือกดปุ่ม 🗑 ที่ท้ายแถวของชุดนั้นได้เลย)" });
    deleteOutfit(c, o);
  });
  $("#btn-opt-texture").addEventListener("click", async () => {
    const o = optOf(S.selCat, S.selOpt), c = curCat();
    if (!o) return;
    if (c.kind !== "overlay") return modal({ title: "ใช้กับหมวดนี้ไม่ได้", body: "หมวดแบบสกินคือตัวเปลี่ยนสกินเอง สลับไม่ได้" });
    // (25 ก.ย.) เดิมเช็กแค่ @player -> ชิ้นที่เป็น @outfit ขึ้น "ตอนนี้: @outfit" + ติ๊กช่อง "ไฟล์สกิน" ไว้
    //  กด «สลับ» เฉย ๆ เลยกลายเป็นไฟล์ตัวแรกในรายการ (และ @outfit โผล่ในรายการไฟล์)
    const isSpecial = o.texture === PLAYER_SKIN() || o.texture === PLAYER_OUTFIT();
    const known = Array.from(new Set([...Object.keys(S.state.data.textures), ...Object.keys(S.state.used_textures || {})])).filter((t) => t !== PLAYER_SKIN() && t !== PLAYER_OUTFIT()).sort();
    const allowed = allowedTextures(o.model);
    const choices = (allowed || known);
    const r = await modal({
      title: "สลับสกินของชุดนี้",
      html: `<div>ตอนนี้: <b>${esc(isSpecial ? texLabelOf(o.texture) : o.texture)}</b></div>
        <div class="field" style="margin-top:8px"><label class="check"><input type="radio" name="sw" value="outfit" ${o.texture === PLAYER_OUTFIT() ? "checked" : ""}> 👗 ${PLAYER_OUTFIT_LABEL} — ใส่ชุดในตู้อยู่ = ลายชุดนั้น / ไม่ใส่ = สกินผู้เล่น (แนะนำสำหรับอก/ตัว/แขน)</label></div>
        <div class="field"><label class="check"><input type="radio" name="sw" value="player" ${o.texture === PLAYER_SKIN() ? "checked" : ""}> 🧍 ${PLAYER_SKIN_LABEL} เท่านั้น (ใส่ชุดในตู้แล้วโมเดลนี้ไม่เปลี่ยนตาม)</label></div>
        <div class="field"><label class="check"><input type="radio" name="sw" value="file" ${isSpecial ? "" : "checked"}> ใช้ไฟล์สกินในแอดออน:</label>
          <select id="sw-rp" class="select" style="margin-left:24px;margin-top:4px">${choices.map((t) => `<option value="${esc(t)}" ${t === o.texture ? "selected" : ""}>${esc(t)}</option>`).join("")}</select></div>`,
      buttons: [{ label: "ยกเลิก", value: false }, { label: "สลับ", value: true, primary: true }],
    });
    const mode = ($('input[name="sw"]:checked') || {}).value, rp = ($("#sw-rp") || {}).value;
    if (!r) return;
    if (mode === "player") { if (o.texture !== PLAYER_SKIN()) await api("/api/outfit/texture", { category: S.selCat, option: S.selOpt, player: true }); }
    else if (mode === "outfit") { if (o.texture !== PLAYER_OUTFIT()) await api("/api/outfit/texture", { category: S.selCat, option: S.selOpt, outfit: true }); }
    else if (rp && rp !== o.texture) await api("/api/outfit/texture", { category: S.selCat, option: S.selOpt, rp });
    showDetail();
  });
  $("#btn-opt-owners").addEventListener("click", async () => {
    const o = optOf(S.selCat, S.selOpt);
    if (!o) return modal({ title: "ยังไม่ได้เลือกชุด", body: "คลิกชุดในรายการทางซ้ายก่อน" });
    const r = await modal({
      title: "👤 ล็อกให้เฉพาะคน",
      body: `«${stripMc(o.name)}» จะเห็น/ใส่ได้เฉพาะผู้เล่นชื่อ Xbox ที่ใส่ไว้ (หลายคนคั่นด้วย , )\nเว้นว่าง = ทุกคนเห็น\n\nชื่อต้องตรงกับชื่อในเกม (ตัวพิมพ์เล็ก/ใหญ่ เว้นวรรค ไม่สำคัญ)\nทดสอบในเกมโดยไม่ต้องเป็นคนนั้น: /tag @s add wd_admin (เห็นทุกชุด)`,
      input: { value: (o.owners || []).join(", "), placeholder: "เช่น XxSHARKxXs" },
      buttons: [{ label: "ยกเลิก", value: false }, { label: "ปลดล็อก (ทุกคนเห็น)", value: "clear" }, { label: "บันทึก", value: true, primary: true }],
    });
    if (!r || !r.button) return;
    const owners = r.button === "clear" ? [] : ownersOf(r.value);
    await api("/api/outfit/owners", { category: S.selCat, option: S.selOpt, owners });
    showDetail();
  });
  // (29 ก.ย.) แขนใหญ่/แขนเล็กของชุดสกินทั้งตัว (ตู้ธรรมดา) — ตอนเพิ่มชุด ระบบตรวจจากรูปให้เองแล้ว ปุ่มนี้ไว้แก้
  $("#btn-opt-arms").addEventListener("click", async () => {
    const o = optOf(S.selCat, S.selOpt), c = curCat();
    if (!o || !c) return modal({ title: "ยังไม่ได้เลือกชุด", body: "คลิกชุดในรายการทางซ้ายก่อน" });
    if (c.kind !== "skin") return modal({ title: "ใช้กับหมวดนี้ไม่ได้", body: "ตั้งแขนได้เฉพาะชุดในหมวด «เปลี่ยนลายทั้งตัว» (สกินทั้งตัว)\nหัว/อก/เครื่องประดับ ใช้โมเดลของตัวเอง ไม่เกี่ยวกับแขน" });
    if (S.state.companion && S.state.companion.single) return modal({ title: "แพ็ก Epic Fight", body: "แพ็กนี้ใช้โมเดลตัวของ Epic Fight ซึ่งแขนกว้าง 3 ช่อง (แขนเล็ก) ตายตัว\nตั้งแขนใหญ่/แขนเล็กได้เฉพาะตู้ธรรมดา (Clothes)" });
    const cur = o.arms || "auto";
    const opt = (v, label, note) => `<div class="field"><label class="check"><input type="radio" name="arms" value="${v}" ${cur === v ? "checked" : ""}> ${label}<div class="small muted" style="margin-left:24px">${note}</div></label></div>`;
    const r = await modal({
      title: `💪 แขนของ «${stripMc(o.name)}»`,
      html: opt("classic", "💪 แขนใหญ่ (Steve 4 ช่อง)", "ใครใส่ชุดนี้ก็ได้แขนใหญ่ ไม่ว่าสกินเดิมเป็นแบบไหน")
        + opt("slim", "🤏 แขนเล็ก (Alex 3 ช่อง)", "ใครใส่ชุดนี้ก็ได้แขนเล็ก")
        + opt("auto", "🧍 ตามสกินของผู้เล่น", "แบบเดิม — ถ้าชุดวาดมาคนละแบบกับสกินของคนใส่ แขนจะเพี้ยน (ขาด/เกินหนึ่งแถว)"),
      buttons: [{ label: "ยกเลิก", value: false }, { label: "บันทึก", value: true, primary: true }],
    });
    const arms = ($('input[name="arms"]:checked') || {}).value;
    if (!r || !arms || arms === cur) return;
    await api("/api/outfit/arms", { category: S.selCat, option: S.selOpt, arms });
    showDetail();
  });
  // (3 ต.ค.) 🔗 แต่ละชิ้นของโมเดล 3D เชื่อม (ขยับตาม) ส่วนไหนของตัว — ผู้ใช้: "อันนี้เชื่อมส่วนนี้"
  //   ตั้งที่ทะเบียนโมเดล (ทุกชุดที่ใช้โมเดลเดียวกันได้ค่าเดียวกัน) / อัตโนมัติ = binding (ตัวพิมพ์ใหญ่ก็ได้) > ชื่อ bone > ตำแหน่ง
  const sideOf = (x) => (x < -0.5 ? "ฝั่งขวาของตัว" : x > 0.5 ? "ฝั่งซ้ายของตัว" : "ตรงกลาง");
  $("#btn-opt-attach").addEventListener("click", async () => {
    const o = optOf(S.selCat, S.selOpt), c = curCat();
    if (!o || !c) return modal({ title: "ยังไม่ได้เลือกชุด", body: "คลิกชุดในรายการทางซ้ายก่อน" });
    if (c.kind !== "overlay" || !o.model) return modal({ title: "ใช้กับชุดนี้ไม่ได้", body: "ตั้งได้เฉพาะชุดในหมวดแบบโมเดล 3D (มีไฟล์ .geo.json)\nชุดสกินทั้งตัวเป็นลายบนตัวผู้เล่นอยู่แล้ว ไม่ต้องเชื่อม" });
    const info = await api("/api/model/pieces", { geometry: o.model });
    if (!info.ok) return modal({ title: "อ่านโมเดลไม่ได้", body: info.error || "?" });
    const used = (S.state.used_models || {})[o.model] || 0;
    const partOpts = (sel, first) => first + info.parts.map((p) => `<option value="${esc(p.id)}" ${p.id === sel ? "selected" : ""}>${esc(p.label)}</option>`).join("");
    const td = 'style="text-align:left;padding:4px 6px;border-top:1px solid var(--line,#333);vertical-align:top"';
    const rows = info.pieces.map((p, i) => `<tr data-i="${i}">
        <td ${td}><b>${esc(p.name)}</b><div class="small muted">${p.cubes} ลูกบาศก์ · สูง ${p.center[1]} · ${sideOf(p.center[0])}</div></td>
        <td ${td}>${esc(p.auto_label)}<div class="small muted">${esc(p.why)}</div></td>
        <td ${td}><select class="select at-bone" style="padding:2px 6px;font-size:12px">${partOpts(p.choice, '<option value="">ตามช่อง «ทั้งชิ้น»</option>')}</select></td></tr>`).join("");
    const r = await modal({
      wide: true,
      title: `🔗 «${stripMc(o.name)}» เชื่อมกับส่วนไหนของตัว`,
      html: `<div class="small muted">ตำแหน่งในเกมเหมือนในโมเดล — ที่เลือกคือ <b>ขยับตามส่วนไหน</b> ตอนเดิน / ตี / ก้ม / หันหัว · ขวา/ซ้าย = ของตัวละคร (หันหน้าหาเรา = ฝั่งซ้ายจอ)<br>
          โหมด: ${esc(info.mode)}${info.applies ? "" : ' — <span class="warn">⚠ โหมดนี้ใช้โมเดลตรง ๆ ไม่ได้แขวนบนโครง ค่าที่เลือกยังไม่มีผล</span>'}${used > 1 ? `<br>⚠ โมเดลนี้ใช้อยู่ ${used} ชุด — เปลี่ยนแล้วทุกชุดที่ใช้โมเดลนี้เปลี่ยนตาม` : ""}</div>
        <div class="row" style="margin-top:8px"><span class="lbl inline">ทั้งชิ้น</span><select id="at-whole" class="select grow">${partOpts(info.attach_part, '<option value="">อัตโนมัติ (แต่ละชิ้นดูจาก binding / ชื่อ / ตำแหน่ง)</option>')}</select></div>
        <div style="max-height:46vh;overflow:auto;margin-top:8px"><table style="width:100%;border-collapse:collapse;font-size:12px">
          <tr class="muted small"><th ${td}>ชิ้น (group บนสุดในโมเดล)</th><th ${td}>อัตโนมัติ</th><th ${td}>เลือกเองทีละชิ้น</th></tr>${rows || `<tr><td ${td} colspan="3">(โมเดลนี้ไม่มีชิ้นให้เลือก)</td></tr>`}</table></div>
        <div class="small muted" style="margin-top:6px">binding ใน Blockbench (ช่อง Binding ของ group) ตัวพิมพ์ใหญ่/เล็กอะไรก็ได้ เช่น 'RightArm' / 'rightarm' / 'PBody2' — ตู้แปลงเป็นการแขวนให้เอง<br>
          ชิ้นที่อยู่ใน group เดียวกันขยับไปด้วยกัน — อยากให้แยกกัน (เช่นกำไลซ้าย/ขวา) ให้แยกเป็นคนละ group ใน Blockbench</div>`,
      buttons: [{ label: "ยกเลิก", value: false }, { label: "↺ อัตโนมัติทั้งหมด", value: "reset" }, { label: "บันทึก", value: true, primary: true }],
    });
    if (!r) return;
    let part = ($("#at-whole") || {}).value || "";
    const bones = {};
    if (r === "reset") part = "";
    else $$("#modal-body tr[data-i]").forEach((tr) => { const v = tr.querySelector(".at-bone").value; if (v) bones[info.pieces[+tr.dataset.i].name] = v; });
    await api("/api/model/attach", { geometry: o.model, part, bones });
    showDetail();
  });
  // (4 ต.ค.) 🫁 อก: เลือกแบบ + ชื่อ Xbox ของคนที่ใส่ — แต่ละแบบ = ชุดเดียวในหมวด «อก» ล็อกเฉพาะคน (Clothes / Epic Fight เหมือนกัน)
  const chestStyles = () => (S.state && S.state.chest_styles) || [];
  async function chestDialog(preset) {
    const styles = chestStyles();
    if (!styles.length) return modal({ title: "ไม่มีแบบอก", body: "ไม่เจอไฟล์แม่แบบอกใน tools/templates" });
    const who = (s) => (s.public ? "เปิดให้ทุกคนใส่ (ไม่ได้ล็อก)" : s.owners.length ? "👤 " + s.owners.join(", ") : "ยังไม่มีใครใส่ (ใส่ชื่อแล้วสร้างชุดให้)");
    const first = (styles.find((s) => s.ready) || {}).id;
    const cards = styles.map((s, i) => `<label class="check" style="display:flex;gap:10px;align-items:center;padding:6px 8px;border:1px solid var(--line,#444);border-radius:8px;margin-top:6px;${s.ready ? "" : "opacity:.5"}">
        <input type="radio" name="chest-style" value="${esc(s.id)}" ${s.id === first ? "checked" : ""} ${s.ready ? "" : "disabled"}>
        <img data-chest-img="${i}" alt="" style="width:110px;height:110px;object-fit:contain;background:rgba(255,255,255,.05);border-radius:6px">
        <div><b>${esc(s.label)}</b><div class="small muted">${esc(who(s))}</div>${s.ready ? "" : '<div class="small warn">ไม่เจอไฟล์แม่แบบ</div>'}</div></label>`).join("");
    const p = modal({
      title: "🫁 อก — เลือกแบบ แล้วใส่ชื่อ Xbox ของคนที่ใส่",
      html: `<div class="small muted">แต่ละแบบ = ชุดเดียวในหมวด «อก» เห็น/ใส่ได้เฉพาะชื่อที่ใส่ไว้ · ลายตามชุดในตู้ + สกินผู้เล่น · ใช้ได้ทั้งตู้ธรรมดาและ Epic Fight</div>${cards}
        <label class="check small" style="margin-top:8px;display:block"><input type="checkbox" id="chest-excl" checked> เอาชื่อนี้ออกจากอกแบบอื่น (คนหนึ่งใส่แบบเดียว — แบบที่ไม่เหลือใครจะถูกลบชุดทิ้ง)</label>
        <div class="small" style="margin-top:8px">👤 ชื่อ Xbox (หลายคนคั่นด้วย , — ตัวพิมพ์เล็ก/ใหญ่ เว้นวรรค ไม่สำคัญ)</div>`,
      input: { value: preset || "", placeholder: "เช่น XxSHARKxXs, Kloy123" },
      buttons: [{ label: "ยกเลิก", value: false }, { label: "🫁 บันทึก", value: true, primary: true }],
    });
    styles.forEach(async (s, i) => {
      if (!s.ready) return;
      try {
        const res = await fetch("/api/render", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ model: { path: s.path }, texture: { player: true }, mannequin: true, size: 220, yaw: 40, pitch: -8, zoom: 1.6 }) });
        const img = $(`[data-chest-img="${i}"]`);
        if (img && res.ok) img.src = URL.createObjectURL(await res.blob());
      } catch (e) { /* ไม่มีรูปก็เลือกได้ */ }
    });
    const r = await p;
    if (!r || !r.button) return;
    const style = ($('input[name="chest-style"]:checked') || {}).value;
    const owners = ownersOf(r.value);
    if (!style) return;
    if (!owners.length) return modal({ title: "ยังไม่ได้ใส่ชื่อ", body: "ใส่ชื่อ Xbox ของคนที่จะใส่อกก่อนนะคะ" });
    const res = await api("/api/chest/assign", { style, owners, exclusive: !!($("#chest-excl") || {}).checked });
    if (!res.ok) return modal({ title: "ใส่อกไม่สำเร็จ", body: res.error || "?" });
    const s = chestStyles().find((x) => x.id === style);
    if (s && s.option) { S.selCat = s.category; S.selOpt = s.option; renderWardrobe(); if ($("#tab-wardrobe").classList.contains("active")) showDetail(); }
    setStatus("ใส่อกเรียบร้อย");
  }
  $("#btn-chest").addEventListener("click", () => chestDialog(""));
  $("#btn-chest-add").addEventListener("click", () => chestDialog($("#owners-input").value));
  const attachParts = () => (S.state && S.state.attach_parts) || [];
  const attachLabel = (id) => { const p = attachParts().find((x) => x.id === id); return p ? p.label : id; };
  function attachText(geo) {
    const e = geo && S.state.data.models[geo];
    if (!e) return "";
    const n = Object.keys(e.attach_bones || {}).length;
    if (!e.attach_part && !n) return "";
    return (e.attach_part ? attachLabel(e.attach_part) : "อัตโนมัติ") + (n ? ` + เลือกเอง ${n} ชิ้น` : "");
  }
  function renderAttachSelect() {
    const sel = $("#attach-select");
    if (!sel) return;
    const cur = sel.value;
    sel.innerHTML = '<option value="">อัตโนมัติ (ดูจาก binding / ชื่อ bone / ตำแหน่ง)</option>'
      + attachParts().map((p) => `<option value="${esc(p.id)}">${esc(p.label)}</option>`).join("");
    sel.value = cur;
    sel.disabled = !S.state.attach_applies;
    sel.title = S.state.attach_applies ? "" : "โหมดแทรก: ใช้ไฟล์โมเดลตรง ๆ ไม่ได้แขวนบนโครง — ตั้งไม่ได้";
  }
  $("#btn-opt-icon").addEventListener("click", () => S.selOpt && $("#opt-icon-file").click());
  $("#opt-icon-file").addEventListener("change", async (e) => {
    const f = e.target.files[0]; e.target.value = "";
    if (!f || !S.selOpt) return;
    const res = await fetch("/api/stage?name=" + encodeURIComponent(f.name), { method: "POST", body: f });
    const data = await res.json();
    if (data.ok) await api("/api/outfit/icon", { category: S.selCat, option: S.selOpt, icon: { staged: data.item.id } });
  });
  $("#btn-opt-icon-snap").addEventListener("click", async () => { const v = S.viewers.detail; if (!v || !v.model || !S.selOpt) return; await api("/api/outfit/icon", { category: S.selCat, option: S.selOpt, icon: { png: v.snapshot(256) } }); });

  // ── โมเดล & สกิน ───────────────────────────────────────────────────────

  function renderModels() {
    const list = $("#model-list"), models = S.state.data.models, used = S.state.used_models || {};
    list.innerHTML = "";
    const keys = Object.keys(models).sort();
    if (!keys.length) list.innerHTML = '<div class="empty">ยังไม่มีโมเดลในแอดออน<br>เพิ่มชุดที่มีไฟล์ .geo.json ก่อนนะคะ</div>';
    for (const g of keys) {
      const e = models[g];
      const row = document.createElement("div");
      row.className = "model-row" + (S.selModel === g ? " selected" : "");
      row.innerHTML = `<div><b>${esc(g)}</b></div><div class="meta">${esc(e.file || "?")}\n${e.locked ? "🔒 ล็อกคู่ไว้" : "🔓 ใช้ได้ทุก texture"}  ·  ใช้อยู่ ${used[g] || 0} ชุด${attachText(g) ? `  ·  🔗 ${esc(attachText(g))}` : ""}</div>`;
      row.onclick = () => { S.selModel = g; renderModels(); };
      list.appendChild(row);
    }
    const bl = $("#bind-list"), lock = $("#bind-lock");
    bl.innerHTML = "";
    if (!S.selModel) { $("#bind-title").textContent = "เลือกโมเดลทางซ้ายก่อน"; lock.disabled = true; lock.checked = false; return; }
    const e = models[S.selModel];
    $("#bind-title").textContent = S.selModel;
    lock.disabled = false; lock.checked = !!e.locked;
    const known = Array.from(new Set([...Object.keys(S.state.data.textures), ...Object.keys(S.state.used_textures || {}), ...(e.textures || [])])).filter((t) => t !== PLAYER_SKIN() && t !== PLAYER_OUTFIT()).sort();
    if (!known.length) bl.innerHTML = '<div class="empty">ยังไม่มี texture ในแอดออน</div>';
    for (const t of known) {
      const lab = document.createElement("label");
      lab.className = "check bind-item";
      lab.innerHTML = `<input type="checkbox" ${e.textures && e.textures.includes(t) ? "checked" : ""}> ${esc(t)}`;
      lab.querySelector("input").onchange = saveBinding;
      bl.appendChild(lab);
    }
  }
  function saveBinding() {
    if (!S.selModel) return;
    const textures = $$("#bind-list input:checked").map((i) => i.parentElement.textContent.trim());
    api("/api/binding", { geometry: S.selModel, textures, locked: $("#bind-lock").checked });
  }
  $("#bind-lock").addEventListener("change", saveBinding);

  // ── คลังจากโฟลเดอร์อื่น ────────────────────────────────────────────────

  async function libScan(root) {
    root = root || $("#lib-root").value.trim() || $("#lib-root-select").value || "";
    setStatus("กำลังค้นหาไฟล์…", "busy");
    $("#lib-count").textContent = "กำลังค้นหา… (โฟลเดอร์ใหญ่อาจใช้เวลาสักครู่)";
    const seq = (S.lib.seq = (S.lib.seq || 0) + 1);   // กันผลของการค้นรอบเก่ามาทับรอบใหม่
    try {
      const data = await apiGet("/api/library/scan?root=" + encodeURIComponent(root));
      if (seq !== S.lib.seq) return;
      if (!data.ok) throw new Error(data.error);
      S.lib.root = data.root; S.lib.models = data.models; S.lib.textures = data.textures;
      $("#lib-root").value = data.root;
      log("info", `คลัง ${data.root}: โมเดล ${data.models.length} · รูป ${data.textures.length}`);
    } catch (err) { log("err", "ค้นหาไม่ได้: " + err.message); }
    renderLibrary();
    setStatus("พร้อม");
  }
  function renderLibrary() {
    const grid = $("#lib-grid");
    grid.innerHTML = "";
    const q = S.lib.search.toLowerCase();
    const f = S.lib.filter;
    const items = [];
    if (f === "all" || f === "model") for (const m of S.lib.models) items.push({ ...m, type: "model" });
    if (f !== "model") for (const t of S.lib.textures) { if (f === "all" || (f === "texture" && t.kind === "texture") || (f === "icon" && t.kind !== "texture")) items.push({ ...t, type: "texture" }); }
    const shown = items.filter((i) => !q || i.name.toLowerCase().includes(q) || (i.addon || "").toLowerCase().includes(q) || (i.geometry || "").toLowerCase().includes(q));
    $("#lib-count").textContent = `แสดง ${shown.length} จาก ${items.length} รายการ ใน ${S.lib.root || "-"}`;
    const frag = document.createDocumentFragment();
    for (const it of shown.slice(0, 600)) {
      const card = document.createElement("div");
      card.className = "asset";
      if (it.type === "model") {
        card.innerHTML = `<div class="thumb">◼</div><div class="aname">${esc(it.name)}</div><div class="ameta">${esc(it.geometry)}<br>📁 ${esc(it.addon)}</div>
          <div class="arow"><button class="btn xs" data-a="view">👁 ดู</button><button class="btn xs" data-a="model">ใช้เป็นโมเดล</button></div>`;
        card.querySelector('[data-a="view"]').onclick = () => { S.lib.viewModel = it; libPreview(); };
        card.querySelector('[data-a="model"]').onclick = () => libUse(it, "model");
      } else {
        card.innerHTML = `<div class="thumb"><img loading="lazy" src="/api/thumb?path=${encodeURIComponent(it.path)}&size=120" alt=""></div><div class="aname">${esc(it.name)}</div><div class="ameta">${it.size[0]}×${it.size[1]} <span class="tag">${it.kind}</span><br>📁 ${esc(it.addon)}</div>
          <div class="arow"><button class="btn xs" data-a="view">👁 ดู</button><button class="btn xs" data-a="texture">ใช้เป็นสกิน</button><button class="btn xs" data-a="icon">ไอคอน</button></div>`;
        card.querySelector('[data-a="view"]').onclick = () => { S.lib.viewTexture = it; libPreview(); };
        card.querySelector('[data-a="texture"]').onclick = () => libUse(it, "texture");
        card.querySelector('[data-a="icon"]').onclick = () => libUse(it, "icon");
      }
      frag.appendChild(card);
    }
    grid.appendChild(frag);
  }
  async function libPreview() {
    ensureViewer("lib", "#lib-viewer");
    const m = S.lib.viewModel, t = S.lib.viewTexture;
    $("#lib-detail").textContent = `โมเดล : ${m ? m.path : "-"}\nรูป   : ${t ? t.path : "-"}`;
    $("#btn-lib-use-model").disabled = !m; $("#btn-lib-use-texture").disabled = !t; $("#btn-lib-use-icon").disabled = !t;
    const modelUrl = m ? "/api/file?path=" + encodeURIComponent(m.path) : null;
    const texUrl = t ? "/api/file?path=" + encodeURIComponent(t.path) : null;
    await showIn("lib", "#lib-msg", modelUrl, texUrl, S.mannequin && !!m, { model: m ? { path: m.path } : null, texture: t ? { path: t.path } : null });
  }
  async function libUse(it, kind) {
    const res = await api("/api/library/use", { path: it.path });
    if (!res.ok) return modal({ title: "หยิบไฟล์ไม่ได้", body: res.error });
    setStage(kind, res.item);
    if (kind !== "icon") autoName(it.name);
    autoSwitchCategory(); syncPairing(); renderCatInfo();
    log("ok", `หยิบ ${it.name} จากคลังมาใส่ช่อง${{ model: "โมเดล", texture: "สกิน", icon: "ไอคอน" }[kind]}แล้ว`);
    showTab("add"); refreshPreview();
  }
  $("#btn-lib-scan").addEventListener("click", () => libScan());
  $("#lib-root").addEventListener("keydown", (e) => { if (e.key === "Enter") libScan(); });
  $("#lib-root-select").addEventListener("change", (e) => { $("#lib-root").value = e.target.value; libScan(e.target.value); });
  $("#lib-search").addEventListener("input", (e) => { S.lib.search = e.target.value; renderLibrary(); });
  $$("#lib-filter button").forEach((b) => b.addEventListener("click", () => { $$("#lib-filter button").forEach((x) => x.classList.toggle("active", x === b)); S.lib.filter = b.dataset.f; renderLibrary(); }));
  $("#btn-lib-use-model").addEventListener("click", () => S.lib.viewModel && libUse(S.lib.viewModel, "model"));
  $("#btn-lib-use-texture").addEventListener("click", () => S.lib.viewTexture && libUse(S.lib.viewTexture, "texture"));
  $("#btn-lib-use-icon").addEventListener("click", () => S.lib.viewTexture && libUse(S.lib.viewTexture, "icon"));

  // ── ใช้ร่วมกับแอดออนอื่น ────────────────────────────────────────────────

  async function loadCompat() {
    const list = $("#compat-list");
    if (S.state && S.state.companion && S.state.companion.single) { list.innerHTML = '<div class="empty">โหมดแอดออนเดียว: Epic Fight + ตู้เสื้อผ้าอยู่ในแพ็กนี้แพ็กเดียว ไม่ต้องรวมกับใคร — การใช้ร่วมกับแอดออนอื่น (อีโมท / Revival / สกินหัว) อยู่ใน BP/scripts/compat.js ของแพ็กนี้</div>'; return; }
    if (S.state && S.state.companion) { list.innerHTML = '<div class="empty">โหมดคู่ Epic Fight (แพ็กแยก): แพ็กนี้ไม่มีไฟล์ผู้เล่น ไม่ต้องรวมกับใคร — ในโลกให้วาง RP ของตู้เสื้อผ้าเหนือ Epic Fight และเปิด BP ทั้งสอง</div>'; return; }
    if (S.state && S.state.host) { list.innerHTML = '<div class="empty">โหมดแทรก: ตู้เสื้อผ้าถูกแทรกอยู่ในแอดออนนี้แล้ว ไม่ต้องรวมกับแอดออนอื่น (ไฟล์ผู้เล่นเป็นของแอดออนนี้เอง)</div>'; return; }
    list.innerHTML = '<div class="empty">กำลังสแกน…</div>';
    const data = await apiGet("/api/merge/candidates");
    if (!data.ok) { list.innerHTML = `<div class="empty">สแกนไม่ได้: ${esc(data.error)}</div>`; return; }
    list.innerHTML = "";
    if (!data.list.length) list.innerHTML = '<div class="empty">ไม่เจอแอดออนอื่นเลย (ตั้งโฟลเดอร์ที่ให้ค้นได้ในแท็บ สร้าง/ส่งออก → ตั้งค่าโฟลเดอร์)</div>';
    for (const c of data.list) {
      const row = document.createElement("label");
      row.className = "model-row check" + (c.touches_player ? "" : " muted");
      row.style.display = "flex";
      const flags = [];
      if (c.rp_entity) flags.push("แก้ player.entity.json (RP)");
      if (c.bp_player) flags.push("แก้ player.json (BP)");
      if (c.uses_slots.length) flags.push("⚠ ใช้ช่อง " + c.uses_slots.join(", ") + " ด้วย");
      if (!c.touches_player) flags.push("ไม่แตะผู้เล่น — ไม่ต้องรวม");
      if (c.suggested) flags.push("★ แนะนำ: อยู่ในโลกเดียวกับตู้เสื้อผ้า");
      row.innerHTML = `<input type="checkbox" data-path="${esc(c.path)}" ${c.selected || c.suggested ? "checked" : ""} ${c.touches_player ? "" : "disabled"} style="margin-right:10px">
        <div style="flex:1"><b>${esc(c.name)}</b> <span class="tag">${esc(c.source)}</span><div class="meta">${esc(c.path)}\n${esc(flags.join("  ·  "))}</div></div>`;
      list.appendChild(row);
    }
  }
  async function loadVanilla() {
    const d = await apiGet("/api/vanilla");
    if (!d.ok) return;
    const v = d.vanilla;
    const files = Object.entries(v.files).map(([k, ok]) => `${ok ? "✓" : "✗"} ${k}`).join("\n");
    $("#vanilla-info").textContent = (v.version || "ยังไม่มีไฟล์ฐาน — กดดึงจากเกม") + "\n" + files;
  }
  $("#btn-compat-refresh").addEventListener("click", loadCompat);
  $("#btn-companion-on").addEventListener("click", async () => {
    const cur = (S.state && S.state.companion && S.state.companion.epicfight) || "E:\\Project moon\\Epic Fight\\Epic Fight\\EpicFight - 4 Axe";
    const path = prompt("โฟลเดอร์ EpicFight (ที่มี wardrobe_protocol.json — ได้จาก python tools/build_wardrobe_host.py ฝั่ง Epic Fight)", cur);
    if (!path) return;
    setStatus("กำลังสร้างไฟล์…", "busy");
    const r = await api("/api/companion", { epicfight: path });
    if (r.ok) { loadCompat(); modal({ title: "เปิดโหมดคู่ Epic Fight แล้ว", body: "แพ็กนี้ไม่มีไฟล์ผู้เล่นแล้ว สร้างไฟล์ตามช่องของ Epic Fight ให้แล้ว\n\nในเกม: เปิดทั้ง Epic Fight และตู้เสื้อผ้า (BP+RP) แล้วลาก RP ของตู้เสื้อผ้าให้อยู่เหนือ Epic Fight" }); }
    else modal({ title: "เปิดไม่ได้", body: r.error || "?" });
  });
  $("#btn-companion-off").addEventListener("click", async () => {
    if (!(await confirmBox("ปิดโหมดคู่ Epic Fight", "จะกลับไปสร้างเป็นแพ็กตู้เสื้อผ้าแบบปกติ (มีไฟล์ผู้เล่นของตัวเอง ฐาน vanilla)"))) return;
    const r = await api("/api/companion", { epicfight: null });
    if (r.ok) loadCompat();
  });
  $("#btn-compat-save").addEventListener("click", async () => {
    const paths = $$("#compat-list input[type=checkbox]:checked").map((i) => i.dataset.path);
    setStatus("กำลังรวม…", "busy");
    const r = await api("/api/merge", { paths });
    if (r.ok) { loadCompat(); modal({ title: "รวมแล้ว", body: `รวมกับ ${paths.length} แพ็ค และสร้างไฟล์ใหม่แล้ว\n\nอย่าลืม: ในเกมวางแพ็ค Wardrobe ไว้บนสุดของรายการ` }); }
  });
  $("#btn-vanilla-sync").addEventListener("click", async () => {
    setStatus("กำลังดึงไฟล์จากเกม…", "busy");
    const r = await api("/api/vanilla/sync", {});
    loadVanilla();
    if (!r.ok) modal({ title: "ดึงไม่ได้", body: r.error || "?" });
    else modal({ title: "อัปเดตไฟล์ฐานแล้ว", body: `ใช้ไฟล์ผู้เล่นจากเกมเวอร์ชัน ${r.version} และสร้างไฟล์ตู้เสื้อผ้าใหม่แล้ว` });
  });

  // ── สร้าง / ส่งออก ─────────────────────────────────────────────────────

  function renderStats() {
    const st = S.state;
    const lines = [`โฟลเดอร์แอดออน : ${st.workspace.path}`, `ไฟล์ข้อมูล      : ${st.workspace.data_file}`, ""];
    for (const c of st.data.categories) lines.push(`  • ${stripMc(c.name)}  -  ${KIND_TH(c.kind)}, ${SLOT_LABEL[c.slot]}, ${c.options.length} ชุด`);
    const free = Object.keys(SLOT_LABEL).filter((s) => !st.slots[s].categories.length);
    lines.push("", "ช่องที่ยังว่าง : " + (free.length ? free.join(", ") : "ไม่เหลือแล้ว (หมวดใหม่จะไปแชร์ช่องเดิม ระบบคำนวณให้เอง)"));
    if (st.validation.errors.length) lines.push("", "ผิดพลาด:", ...st.validation.errors.map((e) => "  ✗ " + e));
    if (st.validation.warnings.length) lines.push("", "เตือน:", ...st.validation.warnings.map((e) => "  ! " + e));
    $("#stats").textContent = lines.join("\n");
  }
  const doBuild = async () => { setStatus("กำลังสร้าง…", "busy"); await api("/api/build"); };

  // ── โลกทดสอบ / เข้าเกม ──────────────────────────────────────────────────
  S.game = null;
  function renderGame(g) {
    if (!g) return;
    S.game = g;
    const on = !!g.config.auto_inject;
    const b = $("#btn-game-auto");
    b.textContent = on ? "🔁 อัตโนมัติ: เปิด" : "🔁 อัตโนมัติ: ปิด";
    b.style.background = on ? "#f59e0b" : "";
    b.style.color = on ? "#000" : "";
    if ($("#game-world") && document.activeElement !== $("#game-world")) $("#game-world").value = g.config.world_template || "";
    if ($("#game-map") && document.activeElement !== $("#game-map")) $("#game-map").value = g.config.map_dir || "";
    if ($("#game-extra") && document.activeElement !== $("#game-extra")) $("#game-extra").value = (g.config.extra_addons || []).join("\n");
    $("#game-bump").checked = !!g.config.bump_version;
    $("#game-close").checked = !!g.config.close_minecraft;
    $("#game-addons").textContent = "แพ็กที่จะยัดเข้าโลก (บนสุดก่อน):\n" + g.addons.map((a, i) => `  ${i + 1}. ${a}`).join("\n")
      + (g.template_ok ? "" : "\n⚠ ยังไม่มีโลกแม่แบบ (level.dat) ที่ " + g.config.world_template)
      + (g.mcworld ? "\nไฟล์ล่าสุด: " + g.mcworld : "");
    renderEpicFight(g.epicfight);
  }

  // ── Epic Fight: ต้นฉบับ (อ่านอย่างเดียว) -> มิเรอร์ใน Auto Clothes ──────
  function renderEpicFight(ef) {
    const bar = $("#pb-ef"), box = $("#ef-info");
    if (ef && ef.single) {
      // (24 ก.ย.) โหมดแอดออนเดียว: Epic Fight คือแพ็กนี้เอง ไม่มีต้นฉบับแยก ไม่ต้องมิเรอร์
      if (bar) bar.hidden = true;
      if (box) box.textContent = "โหมดแอดออนเดียว — Epic Fight อยู่ในแพ็กนี้เอง ไม่มีต้นฉบับแยก/มิเรอร์ (เข้าเกมจะยัดแพ็กนี้แพ็กเดียว)";
      return;
    }
    if (!ef || !ef.companion) {
      if (bar) bar.hidden = true;
      if (box) box.textContent = "ยังไม่ได้เปิดโหมดคู่ Epic Fight — เปิดได้ที่แท็บ «🤝 ใช้ร่วมกับแอดออนอื่น»";
      return;
    }
    S.ef = ef;
    const fresh = ef.in_sync === true;
    const stateTxt = !ef.source_ok ? "⚠ หาโปรเจกต์ต้นฉบับไม่เจอ"
      : !ef.exists ? "⚠ ยังไม่เคยดึงมา — กด «⟳ ดึงไฟล์…» หรือกดเข้าเกมหนึ่งที"
      : fresh ? "✔ ตรงกับต้นฉบับแล้ว" : "↻ ต้นฉบับมีของใหม่ (จะดึงให้เองตอนเข้าเกม)";
    if (bar) {
      bar.hidden = false;
      bar.innerHTML = `Epic Fight — ต้นฉบับ (อ่านอย่างเดียว): <b>${esc(ef.source || "-")}</b>`
        + `<br>&nbsp;&nbsp;&nbsp;&nbsp;มิเรอร์ที่ใช้เข้าเกม: <b>${esc(ef.mirror)}</b>`
        + (ef.version ? ` v${esc(ef.version)}` : "")
        + ` <span class="${fresh ? "fresh" : "stale"}">${esc(stateTxt)}</span>`;
    }
    if (box) {
      box.textContent = `ต้นฉบับ (ไม่ถูกแตะ) : ${ef.source || "-"}\n`
        + `มิเรอร์ (ใช้เข้าเกม) : ${ef.mirror}\n`
        + `เวอร์ชันมิเรอร์      : ${ef.version || "-"}\n`
        + `จำนวนไฟล์           : ${ef.files || 0}\n`
        + `สถานะ               : ${stateTxt}`;
    }
  }
  $("#btn-ef-sync").addEventListener("click", async () => {
    setStatus("กำลังดึง Epic Fight…", "busy");
    const r = await api("/api/epicfight/sync", {});
    setStatus(r.ok ? "พร้อม" : "ผิดพลาด", r.ok ? "ok" : "err");
    if (!r.ok) return modal({ title: "ดึงไม่สำเร็จ", body: r.error || "?" });
    renderGame(r.game);
    modal({ title: "ดึงมาแล้ว", body: `ก๊อปใหม่ ${r.info.copied} ไฟล์ · เหมือนเดิม ${r.info.skipped_same} · ลบทิ้ง ${r.info.deleted}\n\nมิเรอร์: ${r.info.mirror}\nต้นฉบับ: ${r.info.src}  (ไม่ถูกแก้)` });
  });
  $("#btn-ef-open").addEventListener("click", () => api("/api/open", { path: S.ef ? S.ef.mirror : "" }));
  async function refreshGame() { const r = await api("/api/game/status"); if (r.ok) renderGame(r.game); }
  $("#btn-game-auto").addEventListener("click", async () => {
    const on = !(S.game && S.game.config.auto_inject);
    setStatus(on ? "กำลังยัดเข้าโลก…" : "…", "busy");
    const r = await api("/api/game/auto", { on });
    if (r.ok) renderGame(r.game);
  });
  $("#btn-game-enter").addEventListener("click", async () => {
    let close = S.game ? !!S.game.config.close_minecraft : true;
    const st = await api("/api/game/status");
    if (st.ok) renderGame(st.game);
    if (st.ok && st.game.minecraft_running) {
      close = await confirmBox("Minecraft เปิดอยู่", "ปิด Minecraft ก่อนเข้าโลกใหม่ไหม? (แนะนำ — ไม่งั้นบางทีเกมไม่ import โลกใหม่ให้)\n\n⚠ ของที่ยังไม่ได้เซฟในเกมอาจหาย", "ปิดแล้วเข้าเกม", true);
    }
    setStatus("กำลังยัดเข้าโลก + เปิดเกม…", "busy");
    const r = await api("/api/game/enter", { close });
    if (r.ok) { renderGame(r.game); setStatus("เปิดเกมแล้ว", "ok"); }
    else modal({ title: "เข้าเกมไม่ได้", body: r.error || "?" });
  });
  $("#btn-game-pack").addEventListener("click", async () => {
    setStatus("กำลังแพ็ค…", "busy");
    const r = await api("/api/game/pack", {});
    if (r.ok) modal({ title: "แพ็คเป็น .mcaddon แล้ว", body: r.path + "\n\n(ดับเบิลคลิกไฟล์นี้ = ติดตั้งเข้าเกม / ส่งให้คนอื่นได้)" });
    else modal({ title: "แพ็คไม่ได้", body: r.error || "?" });
  });
  $("#btn-game-inject").addEventListener("click", async () => {
    setStatus("กำลังยัดเข้าโลก…", "busy");
    const r = await api("/api/game/inject", {});
    if (r.ok) { renderGame(r.game); modal({ title: "ยัดเข้าโลกแล้ว", body: "World.mcworld พร้อม:\n" + r.path + "\n\nกด 🎮 เข้าเกม เพื่อเปิดเข้า Minecraft" }); }
  });
  $("#btn-game-cfg").addEventListener("click", async () => {
    const r = await api("/api/game/config", {
      world_template: $("#game-world").value.trim(), map_dir: $("#game-map").value.trim(),
      extra_addons: $("#game-extra").value.split("\n").map((x) => x.trim()).filter(Boolean),
      bump_version: $("#game-bump").checked, close_minecraft: $("#game-close").checked,
    });
    if (r.ok) { renderGame(r.game); log("ok", "บันทึกตั้งค่าโลกทดสอบแล้ว"); }
  });
  $("#btn-game-map").addEventListener("click", () => api("/api/open", { path: S.game ? S.game.config.map_dir : "" }));
  $("#btn-build").addEventListener("click", doBuild);
  $("#btn-build2").addEventListener("click", doBuild);
  $("#btn-check").addEventListener("click", async () => { const r = await api("/api/check"); if (r.ok && !r.errors.length && !r.warnings.length) modal({ title: "ตรวจสอบแล้ว", body: "เรียบร้อยดี ไม่มีปัญหาค่ะ" }); });
  async function doPrune() {
    const r = await api("/api/prune", {});
    const where = r.workspace || (S.state && S.state.workspace.path) || "";
    if (r.forgot) log("info", `ล้างทะเบียนไฟล์ที่หายไปแล้ว ${r.forgot} รายการ`);
    if (!r.removed || !r.removed.length) {
      return modal({
        title: "ไม่มีอะไรต้องลบ",
        body: `ในโฟลเดอร์นี้ ไฟล์ทุกอันมีชุดใช้อยู่\n\n📁 ${where}\n\n`
          + "ถ้าของเก่าที่อยากลบไม่ได้อยู่ในโฟลเดอร์นี้ ให้สลับโปรเจกต์ที่แถบด้านบนก่อน แล้วกดใหม่",
      });
    }
    const ok = await confirmBox("ลบไฟล์ที่ไม่ได้ใช้",
      `📁 ${where}\n\nจะลบ ${r.removed.length} ไฟล์:\n\n` + r.removed.slice(0, 30).map((x) => "  • RP/" + x).join("\n")
      + (r.removed.length > 30 ? `\n  … อีก ${r.removed.length - 30} ไฟล์` : "")
      + `\n\n♻ ไม่ได้ลบถาวร — ไฟล์ถูกย้ายไปถังขยะ\n${(S.state && S.state.trash_dir) || ""}\nลากกลับมาเองได้ถ้าเปลี่ยนใจ`, "ลบเลย", true);
    if (ok) { setStatus("กำลังลบ…", "busy"); await api("/api/prune", { confirm: true }); setStatus("พร้อม", "ok"); }
  }
  $("#btn-prune").addEventListener("click", doPrune);
  $("#btn-prune2").addEventListener("click", doPrune);
  $("#btn-trash").addEventListener("click", () => api("/api/open", { path: (S.state && S.state.trash_dir) || "" }));
  $("#btn-reload").addEventListener("click", () => api("/api/reload"));
  $("#btn-shutdown").addEventListener("click", async () => {
    if (!(await confirmBox("ปิดโปรแกรม", "ปิดเซิร์ฟเวอร์ Wardrobe Studio? (ข้อมูลบันทึกไว้หมดแล้ว เปิดใหม่ได้ตลอด)", "ปิด", true))) return;
    await api("/api/shutdown").catch(() => {});
    document.body.innerHTML = '<div style="padding:40px;text-align:center;color:#8b8398;font-size:15px">ปิดเซิร์ฟเวอร์แล้ว — ปิดแท็บนี้ได้เลย<br><small>เปิดใหม่ด้วย START_WEB.vbs หรือ เปิดเว็บ.bat</small></div>';
  });
  $("#btn-open").addEventListener("click", () => api("/api/open", {}));
  $("#btn-open2").addEventListener("click", () => api("/api/open", {}));
  $("#btn-open-data").addEventListener("click", () => api("/api/open", { path: S.state.workspace.data_file }));
  $("#btn-export").addEventListener("click", async () => {
    const def = S.state.workspace.path.replace(/[\\/][^\\/]+$/, "") + "\\" + S.state.workspace.name + ".mcaddon";
    const p = await promptBox("ส่งออกเป็น .mcaddon", "บันทึกไว้ที่ (path เต็ม)", def);
    if (!p) return;
    const r = await api("/api/export", { path: p });
    if (r.ok) modal({ title: "ส่งออกเรียบร้อย", body: r.path }); else modal({ title: "ส่งออกไม่ได้", body: r.error });
  });
  $("#btn-install").addEventListener("click", async () => {
    const r = await api("/api/install", {});
    if (!r.ok) return modal({ title: "ติดตั้งไม่ได้", body: r.error });
    if (r.needs === "confirm") {
      if (!(await confirmBox("ติดตั้งลงเกม", "จะคัดลอกทับโฟลเดอร์นี้ในเกม:\n\n" + r.targets.join("\n") + "\n\nดำเนินการต่อไหม?", "ติดตั้ง"))) return;
      const r2 = await api("/api/install", { confirm: true });
      if (r2.ok) modal({ title: "ติดตั้งแล้ว", body: "เปิดเกมแล้วเลือกแพ็คในโลกได้เลย\n(ถ้าเกมเปิดอยู่ ต้องออกจากโลกแล้วเข้าใหม่)" }); else modal({ title: "ติดตั้งไม่ได้", body: r2.error });
    }
  });
  $("#btn-cfg-save").addEventListener("click", async () => {
    const roots = $("#cfg-roots").value.split("\n").map((s) => s.trim()).filter(Boolean);
    const lib = $("#cfg-lib-roots").value.split("\n").map((s) => s.trim()).filter(Boolean);
    const r = await api("/api/config", { roots, library_roots: lib });
    if (r.ok) { S.config = r.config; log("ok", "บันทึกการตั้งค่าแล้ว"); loadWorkspaces(); renderLibRoots(); }
  });
  $("#btn-ws-create").addEventListener("click", async () => {
    const parent = $("#ws-new-parent").value.trim(), name = $("#ws-new-name").value.trim();
    if (!name) return modal({ title: "ยังไม่ได้ตั้งชื่อ", body: "ใส่ชื่อโปรเจกต์ก่อนนะคะ" });
    const r = await api("/api/workspace/new", { parent, name });
    if (!r.ok) return modal({ title: "สร้างไม่ได้", body: r.error });
    $("#ws-new-name").value = ""; clearForm(); loadWorkspaces();
  });

  // ── workspace (โหมดหลายแอดออน) ─────────────────────────────────────────

  async function loadWorkspaces() {
    const data = await apiGet("/api/workspaces");
    const sel = $("#ws-select");
    sel.innerHTML = "";
    // แยกเป็นสองกลุ่ม: ตู้ที่ตั้งค่าไว้แล้ว vs แอดออนอื่นที่ยังไม่เคยใช้กับโปรแกรมนี้
    const mine = data.list.filter((a) => a.has_data);
    const others = data.list.filter((a) => !a.has_data);
    const addGroup = (label, items) => {
      if (!items.length) return;
      const g = document.createElement("optgroup"); g.label = label;
      for (const a of items) {
        const o = document.createElement("option");
        const tags = [];
        if (a.is_template) tags.push("แม่แบบ");
        if (!a.has_data) tags.push("ยังไม่เคยใช้");
        if (a.unused) tags.push(`🧹 ไฟล์ค้าง ${a.unused}`);
        o.value = a.path; o.textContent = `📁 ${a.name}${tags.length ? "  · " + tags.join(" · ") : ""}`;
        o.title = a.path + (a.unused ? `\nมีไฟล์ที่ไม่มีชุดไหนใช้อยู่ ${a.unused} ไฟล์` : "");
        g.appendChild(o);
      }
      sel.appendChild(g);
    };
    addGroup(`ตู้เสื้อผ้าของเรา (${mine.length})`, mine);
    addGroup(`แอดออนอื่นที่เจอในโฟลเดอร์ที่ตั้งไว้ (${others.length})`, others);
    const custom = document.createElement("option"); custom.value = "__custom__"; custom.textContent = "พิมพ์ path เอง…"; sel.appendChild(custom);
    sel.value = data.current;
    if (sel.value !== data.current) { const o = document.createElement("option"); o.value = data.current; o.textContent = data.current; sel.insertBefore(o, sel.firstChild); sel.value = data.current; }
  }
  $("#btn-ws-refresh").addEventListener("click", loadWorkspaces);
  $("#ws-select").addEventListener("change", async (e) => {
    let path = e.target.value;
    if (path === "__custom__") { path = await promptBox("เปิดแอดออนอื่น", "path ของโฟลเดอร์แอดออน (ต้องมี BP/ และ RP/)", ""); if (!path) return loadWorkspaces(); }
    await switchWorkspace(path);
  });
  async function switchWorkspace(path, create) {
    const r = await api("/api/workspace", { path, create: !!create });
    if (r.ok) { S.selOpt = null; S.selModel = null; clearForm(); loadWorkspaces(); refreshGame().catch(() => {}); return; }
    if (r.needs === "create_data") {
      const hostNote = r.host ? `\n\n🟠 แอดออนนี้มีระบบผู้เล่นของตัวเอง (${(r.host.reasons || []).join(", ")})\nจะเปิดแบบ «โหมดแทรก»: แทรกเฉพาะส่วนตู้เสื้อผ้า ไม่ทับไฟล์ผู้เล่นของเขา${r.host.has_old_wardrobe ? "\nและจะนำเข้าชุดที่มีอยู่แล้วในแอดออนนั้นมาให้ด้วย" : ""}` : "";
      if (await confirmBox("โฟลเดอร์นี้ยังไม่เคยใช้กับ Wardrobe Studio", `จะสร้างไฟล์ wardrobe.json ในโฟลเดอร์นี้${r.host ? "" : " และเขียนไฟล์ตู้เสื้อผ้าทับไฟล์เดิมของแอดออนนั้น"}:\n${r.path}${hostNote}\n\nถ้าเป็นแอดออนตัวอย่างที่ไม่อยากให้แก้ ให้กดยกเลิก แล้วใช้แท็บ «คลังจากโฟลเดอร์อื่น» หยิบไฟล์มาแทน`, "สร้างและเปิด")) return switchWorkspace(path, true);
      return loadWorkspaces();
    }
    modal({ title: "เปิดไม่ได้", body: r.error || "?" });
    loadWorkspaces();
  }
  $("#btn-ws-new").addEventListener("click", () => { showTab("build"); $("#ws-new-name").focus(); });

  function renderLibRoots() {
    const sel = $("#lib-root-select");
    const roots = (S.config && S.config.library_roots) || [];
    sel.innerHTML = roots.map((r) => `<option value="${esc(r)}">${esc(r)}</option>`).join("");
    if (!$("#lib-root").value && roots.length) $("#lib-root").value = roots[0];
  }

  $("#btn-log-clear").addEventListener("click", () => { $("#log").innerHTML = ""; });

  // ── เริ่ม ─────────────────────────────────────────────────────────────────

  async function init() {
    const data = await apiGet("/api/state");
    S.config = data.config; S.comMojang = data.com_mojang;
    $("#cfg-roots").value = (data.config.roots || []).join("\n");
    $("#cfg-lib-roots").value = (data.config.library_roots || []).join("\n");
    $("#ws-new-parent").value = data.root;
    applyState(data.state);
    renderLibRoots();
    loadWorkspaces();
    ensureViewer("add", "#viewer");
    log("info", `แอดออน: ${data.state.workspace.path}`);
    log("info", `ข้อมูลตู้เสื้อผ้า: ${data.state.workspace.data_file}`);
    refreshPreview();
    refreshGame().catch(() => {});
  }
  init().catch((err) => { log("err", "เริ่มไม่ได้: " + err.message); setStatus("ผิดพลาด", "err"); });
})();
