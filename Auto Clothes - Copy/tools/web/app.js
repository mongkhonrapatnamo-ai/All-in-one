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

  function renderAll() {
    const st = S.state;
    const total = st.data.categories.reduce((n, c) => n + c.options.length, 0);
    $("#ws-path").textContent = `${st.workspace.path}   |   ${st.data.categories.length} หมวด · ${total} ชุด`;
    $("#tab-count").textContent = total;
    document.title = `Wardrobe Studio — ${st.workspace.name}`;
    const hb = $("#host-badge"); hb.hidden = !st.host; if (st.host) hb.title = (st.host.reasons || []).join("\n");
    $("#btn-host-off").hidden = !st.host;
    renderCatSelect();
    renderCatInfo();
    renderLibSelects();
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
  const PLAYER_SKIN_LABEL = "ตามสกินผู้เล่น / ชุดที่ใส่ในตู้";
  const PLAYER_OUTFIT = () => (S.state && S.state.player_outfit) || "@outfit";
  const PLAYER_OUTFIT_LABEL = PLAYER_SKIN_LABEL;
  const texLabelOf = (t) => (t === PLAYER_SKIN() || t === PLAYER_OUTFIT() ? "🧍 " + PLAYER_SKIN_LABEL : t);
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
        if (data.ok) items.push(data.item); else log("err", `${f.name}: ${data.error}`);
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
    if (!got.length) log("warn", "ไม่รู้จักไฟล์ที่วางมา (รับเฉพาะ .geo.json และรูปภาพ)");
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
  async function bulkFromList(list) {
    setStatus("กำลังรับไฟล์…", "busy");
    const staged = [];
    for (const { file, rel } of list) {
      if (/\.zip$/i.test(file.name)) {
        const r = await fetch("/api/stage_zip", { method: "POST", body: file }).then((r) => r.json()).catch(() => ({ ok: false }));
        if (r.ok) staged.push(...r.items); else log("err", `${file.name}: ${r.error || "อ่าน zip ไม่ได้"}`);
        continue;
      }
      if (!/\.(json|png|tga|jpe?g|webp|bmp)$/i.test(file.name)) continue;
      const r = await fetch("/api/stage?name=" + encodeURIComponent(file.name), { method: "POST", body: file }).then((r) => r.json()).catch(() => ({ ok: false }));
      if (r.ok) staged.push({ id: r.item.id, rel });
    }
    setStatus("พร้อม");
    if (!staged.length) { log("warn", "ไม่มีไฟล์ที่ใช้ได้ใน zip/โฟลเดอร์ (ต้องเป็น .geo.json หรือรูป)"); return; }
    const plan = await api("/api/bulk/analyze", { items: staged });
    if (!plan.ok) return modal({ title: "วิเคราะห์ไม่ได้", body: plan.error });
    bulkReview(plan);
  }
  const MODE_TH = { skins: "มีแต่รูปสกิน → ทุกรูปเป็นชุด «เปลี่ยนลายทั้งตัว» ชื่อ 1, 2, 3…", models: "มีแต่โมเดล → โมเดลละชุด ใช้สกินของผู้เล่นในเกม", model_folders: "โฟลเดอร์ละชุด → โมเดล + สกินของโมเดลนั้น" };
  async function bulkReview(plan) {
    const cats = S.state.data.categories;
    const wantSkin = plan.mode === "skins";
    let fit = cats.filter((c) => (wantSkin ? c.kind === "skin" : c.kind === "overlay"));
    if (!fit.length) {
      // ไม่มีหมวดชนิดที่ต้องการ - สร้างให้เลย
      const name = wantSkin ? "§0§lชุด (Outfit)" : "§0§lชุดโมเดล (Models)";
      const r = await api("/api/category/add", { name, kind: wantSkin ? "skin" : "overlay", slot: "" });
      if (!r.ok) return modal({ title: "สร้างหมวดไม่ได้", body: r.error });
      fit = S.state.data.categories.filter((c) => (wantSkin ? c.kind === "skin" : c.kind === "overlay"));
    }
    const rows = plan.items.map((it, i) => `<tr data-i="${i}">
        <td><input type="checkbox" class="bk-on" checked></td>
        <td class="bk-thumb">${it.texture && it.tex_mode === "file" ? `<img src="/api/staged/${it.texture}" style="width:36px;height:36px;object-fit:contain;image-rendering:pixelated">` : (it.model ? "◼" : "🖼")}</td>
        <td><input class="input bk-name" value="${esc(it.name)}" style="padding:3px 6px"></td>
        <td class="small muted">${esc(it.src)}${it.model ? "" : ""}</td>
        <td>${it.model ? `<select class="select bk-mode" style="padding:2px 6px;font-size:11px">
            <option value="file" ${it.tex_mode === "file" ? "selected" : ""} ${it.texture ? "" : "disabled"}>ไฟล์สกิน</option>
            <option value="player" ${it.tex_mode === "player" ? "selected" : ""}>🧍 สกินผู้เล่น</option>
            <option value="outfit" ${it.tex_mode === "outfit" ? "selected" : ""}>👗 ตามชุด</option></select>` : "สกินทั้งตัว"}</td>
      </tr>`).join("");
    const r = await modal({
      title: `นำเข้าทีเดียว ${plan.items.length} ชุด`,
      html: `<div class="small" style="margin-bottom:6px">ตรวจพบ: <b>${esc(MODE_TH[plan.mode] || plan.mode)}</b> (โมเดล ${plan.counts.models} · รูป ${plan.counts.images})</div>
        <div class="row wrap small"><span>ใส่หมวด</span><select id="bk-cat" class="select">${fit.map((c) => `<option value="${c.id}">${esc(stripMc(c.name))}</option>`).join("")}</select>
          <span>ชื่อขึ้นต้น</span><input id="bk-prefix" class="input" style="width:110px" placeholder="เช่น ชุด"><span>เริ่มนับที่</span><input id="bk-start" class="input" type="number" value="1" style="width:64px">
          <button id="bk-renum" class="btn xs">ตั้งชื่อเป็นตัวเลขทั้งหมด</button><button id="bk-filenames" class="btn xs">ใช้ชื่อไฟล์</button></div>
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
    if (!items.length) return;
    setStatus(`กำลังเพิ่ม ${items.length} ชุด…`, "busy");
    const res = await api("/api/bulk/commit", { category, items, color: $("#color-select").value, bold: $("#bold-check").checked });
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
        else inp.value = (prefix ? prefix + " " : "") + tr.children[3].textContent.split("/").pop().replace(/\.geo\.json$|\.json$|\.(png|tga|jpe?g|webp|bmp)$/i, "");
      });
    }
  });
  $("#btn-bulk-zip").addEventListener("click", () => $("#bulk-zip-input").click());
  $("#bulk-zip-input").addEventListener("change", (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) bulkFromList([{ file: f, rel: f.name }]); });
  $("#btn-bulk-folder").addEventListener("click", () => $("#bulk-folder-input").click());
  $("#bulk-folder-input").addEventListener("change", (e) => { const list = Array.from(e.target.files).map((f) => ({ file: f, rel: f.webkitRelativePath || f.name })); e.target.value = ""; if (list.length) bulkFromList(list); });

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
    else { const entry = S.state.data.models[g]; setStage("model", { geometry: g, file: entry.file, name: entry.file.split("/").pop() }); autoSwitchCategory(); }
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
    const c = curCat();
    if (!c) return modal({ title: "ยังไม่มีหมวด", body: "สร้างหมวดก่อนนะคะ (ปุ่ม ＋ หมวดใหม่)" });
    const name = $("#name-input").value.trim();
    if (!name) return modal({ title: "ยังไม่ได้ตั้งชื่อ", body: "ใส่ชื่อชุดก่อนนะคะ" });
    if (!S.stage.texture && !S.playerSkin) {
      if (!S.stage.model) return modal({ title: "ยังไม่มีสกิน", body: "ชุดหนึ่งชุดต้องมีไฟล์ texture (.png)" });
      // มีโมเดลแต่ไม่มี png = เกือบแน่ว่าจะให้ใช้สกินผู้เล่น เสนอให้เลย
      const pick = await modal({ title: "ไม่มีไฟล์สกิน", body: `โมเดล ${S.stage.model.name || currentGeometry()} ยังไม่มีไฟล์สกิน (.png)

ให้โมเดลนี้ใช้ลายเดียวกับตัวผู้เล่นไหม?
🧍 ใส่ชุดในตู้อยู่ = ได้ลายชุดนั้น  ·  ไม่ได้ใส่ = ได้สกินจริงของผู้เล่น
(เปลี่ยนชุดในตู้ทีหลัง โมเดลนี้เปลี่ยนตามให้เอง)`, buttons: [{ label: "ยกเลิก", value: false }, { label: "🧍 ใช้ลายเดียวกับตัวผู้เล่น", value: "outfit", primary: true }] });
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
    const res = await api("/api/outfit/add", { category: S.selCat, name, color: $("#color-select").value, bold: $("#bold-check").checked, ...refs, force_skin: !!force });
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
      head.querySelector('[data-act="delete"]').onclick = async () => { if (await confirmBox("ลบหมวด", `ลบหมวด «${stripMc(c.name)}» และชุดข้างในทั้ง ${c.options.length} ชุด?\n(ไฟล์รูปยังอยู่ ลบทีหลังได้ที่ปุ่ม «ลบไฟล์ที่ไม่มีชุดไหนใช้»)`, "ลบหมวด", true)) api("/api/category/delete", { category: c.id }); };
      list.appendChild(head);
      if (!c.options.length) { const e = document.createElement("div"); e.className = "empty"; e.textContent = "(ยังไม่มีชุดในหมวดนี้)"; list.appendChild(e); continue; }
      c.options.forEach((o, i) => {
        const row = document.createElement("div");
        row.className = "opt-row" + (S.selCat === c.id && S.selOpt === o.id ? " selected" : "");
        const icon = o.icon ? `<img src="${rpUrl(o.icon, ".png")}?v=${Date.now() % 1e6}" alt="">` : "?";
        const texLabel = (o.texture === PLAYER_SKIN() || o.texture === PLAYER_OUTFIT()) ? texLabelOf(o.texture) : o.texture.split("/").pop();
        row.innerHTML = `<div class="opt-thumb">${icon}</div><div><div class="opt-name">${i + 1}. ${esc(stripMc(o.name))}</div><div class="opt-meta">${esc(texLabel)}  ·  ${esc(o.model || "ใช้ตัวผู้เล่น (สกินล้วน)")}</div></div>`;
        row.onclick = () => { S.selCat = c.id; S.selOpt = o.id; renderWardrobe(); showDetail(); };
        list.appendChild(row);
      });
    }
  }

  async function showDetail() {
    ensureViewer("detail", "#detail-viewer");
    const o = optOf(S.selCat, S.selOpt), c = curCat();
    const info = $("#detail-info");
    if (!o) { info.textContent = "ยังไม่ได้เลือกชุด"; if (S.viewers.detail) S.viewers.detail.clear(); $("#detail-msg").hidden = false; $("#detail-msg").textContent = "เลือกชุดจากรายการทางซ้าย"; return; }
    const idx = c.options.indexOf(o) + 1;
    const isPlayer = o.texture === PLAYER_SKIN() || o.texture === PLAYER_OUTFIT();
    info.textContent = `ชื่อในเกม : ${stripMc(o.name)}\nหมวด      : ${stripMc(c.name)}\nค่าในเกม  : ${c.slot} = ${idx}\nสกิน      : ${isPlayer ? texLabelOf(o.texture) : o.texture}\nโมเดล     : ${o.model || "- ใช้ตัวผู้เล่น -"}\nไอคอน     : ${o.icon || "- ใช้ของหมวด -"}`;
    const entry = o.model && S.state.data.models[o.model];
    const modelUrl = entry ? rpUrl(entry.file) : null;
    await showIn("detail", "#detail-msg", modelUrl, isPlayer ? null : rpUrl(o.texture, ".png"), S.mannequin, { model: o.model ? { geometry: o.model } : null, texture: isPlayer ? { player: true } : { rp: o.texture } });
  }
  $("#btn-opt-up").addEventListener("click", () => S.selOpt && api("/api/outfit/move", { category: S.selCat, option: S.selOpt, delta: -1 }));
  $("#btn-opt-down").addEventListener("click", () => S.selOpt && api("/api/outfit/move", { category: S.selCat, option: S.selOpt, delta: 1 }));
  $("#btn-opt-rename").addEventListener("click", async () => { const o = optOf(S.selCat, S.selOpt); if (!o) return; const n = await promptBox("เปลี่ยนชื่อชุด", "ชื่อชุดที่จะโชว์ในเมนู (ใส่โค้ดสีเองได้ เช่น §5§lชุดเมด)", o.name); if (n && n !== o.name) api("/api/outfit/rename", { category: S.selCat, option: S.selOpt, name: n }); });
  $("#btn-opt-delete").addEventListener("click", async () => { const o = optOf(S.selCat, S.selOpt); if (!o) return; if (await confirmBox("ลบชุด", `ลบ «${stripMc(o.name)}» ออกจากตู้?`, "ลบ", true)) { await api("/api/outfit/delete", { category: S.selCat, option: S.selOpt }); S.selOpt = null; showDetail(); } });
  $("#btn-opt-texture").addEventListener("click", async () => {
    const o = optOf(S.selCat, S.selOpt), c = curCat();
    if (!o) return;
    if (c.kind !== "overlay") return modal({ title: "ใช้กับหมวดนี้ไม่ได้", body: "หมวดแบบสกินคือตัวเปลี่ยนสกินเอง สลับไม่ได้" });
    const isPlayer = o.texture === PLAYER_SKIN();
    const known = Array.from(new Set([...Object.keys(S.state.data.textures), ...Object.keys(S.state.used_textures || {})])).filter((t) => t !== PLAYER_SKIN()).sort();
    const allowed = allowedTextures(o.model);
    const choices = (allowed || known);
    const r = await modal({
      title: "สลับสกินของชุดนี้",
      html: `<div>ตอนนี้: <b>${esc(isPlayer ? PLAYER_SKIN_LABEL : o.texture)}</b></div>
        <div class="field" style="margin-top:8px"><label class="check"><input type="radio" name="sw" value="player" ${o.texture === PLAYER_SKIN() ? "checked" : ""}> 🧍 ${PLAYER_SKIN_LABEL} (โมเดลใช้ลายสกินที่ผู้เล่นใส่อยู่)</label></div>
        <div class="field"><label class="check"><input type="radio" name="sw" value="outfit" ${o.texture === PLAYER_OUTFIT() ? "checked" : ""}> 👗 ${PLAYER_OUTFIT_LABEL}</label></div>
        <div class="field"><label class="check"><input type="radio" name="sw" value="file" ${isPlayer ? "" : "checked"}> ใช้ไฟล์สกินในแอดออน:</label>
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
      const at = (S.state.attach || {})[g] || {};
      const arm = (armsState().models || {})[g] || {};
      const part = at.attach ? partLabel(at.attach) : (at.detected ? "ยังไม่ได้ตั้ง (เดาได้ว่า " + partLabel(at.detected) + ")" : "⚠ ยังไม่ได้เลือกส่วนของร่างกาย");
      const roleTxt = at.attach ? (at.role === "main" ? "  ·  ชิ้นหลัก (แทนที่)" : "  ·  ของตกแต่ง") : "";
      row.innerHTML = `<div><b>${esc(g)}</b></div><div class="meta">${esc(e.file || "?")}
${e.locked ? "🔒 ล็อกคู่ไว้" : "🔓 ใช้ได้ทุก texture"}  ·  ใช้อยู่ ${used[g] || 0} ชุด
เกาะ: ${esc(part)}${roleTxt}${arm.slim ? "  ·  💪 มีรุ่นแขนเล็ก" : ""}</div>`;
      row.onclick = () => { S.selModel = g; renderModels(); };
      list.appendChild(row);
    }
    renderAttach();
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
  // ── เชื่อมโมเดลกับส่วนของร่างกาย + แทนที่ส่วนนั้น ────────────────────────

  const PARTS = () => (S.state && S.state.parts) || [];
  const partLabel = (id) => { const p = PARTS().find((x) => x.id === id); return p ? p.label : id; };
  const noHide = (id) => ((S.state && S.state.no_hide_parts) || []).includes(id);

  const ROLES = () => (S.state && S.state.roles) || [];
  const armsState = () => (S.state && S.state.arms) || { enabled: false, models: {} };

  function renderAttach() {
    const sel = $("#attach-part"), role = $("#attach-role"), slim = $("#attach-slim"), btn = $("#btn-attach-save");
    const at = S.selModel ? (S.state.attach || {})[S.selModel] : null;
    const arm = S.selModel ? (armsState().models || {})[S.selModel] || {} : {};
    sel.innerHTML = '<option value="">— ไม่เชื่อม (ลอยอิสระตามไฟล์เดิม) —</option>'
      + PARTS().map((p) => `<option value="${p.id}">${esc(p.label)}</option>`).join("");
    role.innerHTML = ROLES().map((r) => `<option value="${r.id}">${esc(r.label)}</option>`).join("");
    sel.disabled = role.disabled = btn.disabled = !at;
    $("#arms-enable").checked = !!armsState().enabled;
    $("#arms-info").textContent = armsState().enabled
      ? `เปิดอยู่ — หมวด «แขน» ใช้ช่อง ${armsState().slot}
โมเดลที่มีรุ่นแขนเล็กแล้ว: `
        + (Object.entries(armsState().models || {}).filter(([, v]) => v.slim).map(([k]) => k).join(", ") || "— ยังไม่มี —")
      : "ปิดอยู่ — ทุกโมเดลใช้รุ่นแขนใหญ่อย่างเดียว";
    if (!at) {
      $("#attach-detect").textContent = "เลือกโมเดลทางซ้ายก่อน";
      $("#attach-info").textContent = "";
      sel.value = ""; role.value = "accessory";
      slim.checked = false; slim.disabled = true;
      return;
    }
    sel.value = at.attach || (at.detected || "");
    role.value = at.role || "accessory";
    role.disabled = !sel.value || noHide(sel.value);
    slim.checked = !!arm.slim;
    slim.disabled = !arm.has_arms && !arm.slim;
    const src = { file: "ไฟล์โมเดลบอกไว้เอง", auto: "ดูจากกระดูกในไฟล์", manual: "เราสานโครงให้" }[at.attach_source] || "";
    $("#attach-detect").textContent = at.error ? "⚠ " + at.error
      : at.detected ? `ไฟล์นี้บอกว่าเกาะ «${partLabel(at.detected)}» — ${at.detected_detail}`
        : "⚠ ไฟล์นี้ไม่ได้บอกว่าเกาะกระดูกไหน — เลือกส่วนของร่างกายเอง แล้วโปรแกรมจะสานโครงกระดูกให้";
    $("#attach-info").textContent = [
      at.attach ? `ตั้งไว้: ${partLabel(at.attach)}${src ? " (" + src + ")" : ""}` : "ยังไม่ได้ตั้งค่า",
      at.woven ? "ไฟล์โมเดลถูกสานโครงแล้ว (ต้นฉบับอยู่ที่ <แอดออน>/_wardrobe_src/)" : "",
      arm.slim ? `รุ่นแขนเล็ก: RP/${arm.slim_file}${arm.auto ? "  (สร้างอัตโนมัติ — แก้เองใน Blockbench ได้)" : ""}`
        : arm.has_arms ? "โมเดลนี้มีเมชอยู่บนแขน — ทำรุ่นแขนเล็กได้" : "โมเดลนี้ไม่มีเมชบนแขน — ไม่ต้องทำรุ่นแขนเล็ก",
      (at.loose || []).length ? "⚠ กระดูกที่ยังไม่เกาะอะไร (ไม่ขยับตามตัว): " + at.loose.join(", ") + "\n   เลือกส่วนของร่างกายแล้วกดบันทึก โปรแกรมจะสานให้" : "",
      at.bones.length ? "กระดูกที่มีเมช: " + at.bones.join(", ") : "",
    ].filter(Boolean).join("\n");
  }
  $("#attach-part").addEventListener("change", () => {
    const v = $("#attach-part").value;
    $("#attach-role").disabled = !v || noHide(v);
    if (!v || noHide(v)) $("#attach-role").value = "accessory";
  });
  $("#attach-slim").addEventListener("change", async () => {
    if (!S.selModel) return;
    setStatus("กำลังทำรุ่นแขนเล็ก…", "busy");
    const r = await api("/api/slim", { geometry: S.selModel, enabled: $("#attach-slim").checked });
    if (!r.ok) modal({ title: "ทำรุ่นแขนเล็กไม่ได้", body: r.error || "?" });
  });
  $("#arms-enable").addEventListener("change", async () => {
    const r = await api("/api/arms", { enabled: $("#arms-enable").checked });
    if (!r.ok) modal({ title: "เปลี่ยนโหมดแขนไม่ได้", body: r.error || "?" });
  });
  $("#btn-attach-save").addEventListener("click", async () => {
    if (!S.selModel) return;
    setStatus("กำลังบันทึก…", "busy");
    const r = await api("/api/attach", { geometry: S.selModel, attach: $("#attach-part").value, role: $("#attach-role").value });
    if (!r.ok) modal({ title: "บันทึกไม่ได้", body: r.error || "?" });
  });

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
      if (c.missing) flags.push("⚠ โฟลเดอร์นี้ถูกย้าย/ลบไปแล้ว — ติ๊กออกแล้วกดบันทึก เพื่อเลิกเตือนทุกครั้งที่สร้าง");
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
  let building = false;
  // ปุ่มเขียวด้านบน = ครบวงจร: บันทึก → สร้างไฟล์ → แพ็ค .mcaddon → ยัดเข้าโลก → เปิดเกม
  // (ถ้าปิด «เข้าเกมอัตโนมัติ» หรือหา injector ไม่เจอ จะทำแค่สร้างไฟล์เหมือนเดิม)
  const doBuild = async (opts) => {
    const wantPlay = (opts && opts.play) || (opts && opts.play !== false && S.injector && S.injector.ok && S.injector.auto_play);
    if (building) return;
    building = true;
    const btns = [$("#btn-build"), $("#btn-build2"), $("#btn-play")];
    const old = btns.map((b) => b.textContent);
    btns.forEach((b) => { b.disabled = true; });
    $("#btn-build").textContent = wantPlay ? "⏳ กำลังเข้าเกม…" : "⏳ กำลังสร้าง…";
    setStatus(wantPlay ? "กำลังแพ็ค & เข้าเกม…" : "กำลังสร้าง…", "busy");
    let r;
    try {
      r = wantPlay ? await api("/api/play", { play: true }) : await api("/api/build");
    } catch (err) {
      r = { ok: false, error: String(err) };
    } finally {
      building = false;
      btns.forEach((b, i) => { b.disabled = false; b.textContent = old[i]; });
    }
    if (r && r.ok) {
      const body = [
        r.summary || "",
        "",
        ...(r.written || []).map((f) => "✓ " + f),
        ...(r.notes || []).map((n) => "› " + n),
        ...(r.warnings || []).map((n) => "! " + n),
        ...(wantPlay ? ["", "📦 " + (r.mcaddon || ""), "🌍 " + (r.mcworld || ""), "", "เปิด Minecraft ให้แล้ว — ในเกมเลือกโลกที่เพิ่ง import เข้ามาได้เลย"] : []),
      ].join("\n");
      setStatus(wantPlay ? "เข้าเกมแล้ว" : "สร้างไฟล์แล้ว", "ok");
      modal({ title: wantPlay ? "แพ็ค & เข้าเกมเรียบร้อย" : "สร้างไฟล์แอดออนเรียบร้อย", body: body.trim() || "ไม่มีอะไรต้องเขียนใหม่" });
      if (wantPlay) loadInjector();
    } else {
      setStatus(wantPlay ? "เข้าเกมไม่สำเร็จ" : "สร้างไม่สำเร็จ", "err");
      const title = r && r.step === "injector" ? "ยังเข้าเกมอัตโนมัติไม่ได้" : wantPlay ? "เข้าเกมไม่สำเร็จ" : "สร้างไฟล์ไม่สำเร็จ";
      modal({
        title,
        body: (((r && r.errors) || []).map((e) => "✗ " + e).join("\n") || (r && r.error) || "ดูรายละเอียดในบันทึกการทำงานด้านล่าง")
          + (r && r.step === "injector" ? "\n\nตั้ง path ของ auto_addon_injector.py เองได้ที่แท็บ «🛠 สร้าง / ส่งออก» → «เข้าเกมอัตโนมัติ»" : ""),
      });
    }
  };
  $("#btn-build").addEventListener("click", () => doBuild());
  $("#btn-build2").addEventListener("click", () => doBuild({ play: false }));
  $("#btn-play").addEventListener("click", () => doBuild({ play: true }));

  // ── เข้าเกมอัตโนมัติ (Auto Addon Injector) ──────────────────────────────

  async function loadInjector() {
    const d = await api("/api/injector", {}).catch(() => null);
    if (!d || !d.ok) return;
    S.injector = d.injector;
    const i = d.injector;
    $("#inj-info").textContent = i.ok
      ? `✓ ${i.path}\n   โลก : ${i.world}${i.world_ok ? "" : "   ⚠ ไม่มี level.dat"}\n   ไฟล์โลกที่จะเปิด : ${i.mcworld}${i.mcworld_ok ? `  (${Math.round(i.mcworld_size / 1024)} KB)` : "  — ยังไม่มี จะถูกสร้างตอนแพ็คครั้งแรก"}`
      : "⚠ " + (i.error || "หา auto_addon_injector.py ไม่เจอ");
    if (!$("#cfg-injector").matches(":focus")) $("#cfg-injector").value = S.config.injector || "";
    $("#cfg-auto-play").checked = !!i.auto_play;
    $("#cfg-close-mc").checked = !!i.close_mc;
    $("#btn-play").disabled = !i.ok;
  }
  $("#btn-inj-save").addEventListener("click", async () => {
    const r = await api("/api/config", {
      injector: $("#cfg-injector").value.trim(),
      auto_play: $("#cfg-auto-play").checked,
      close_mc: $("#cfg-close-mc").checked,
    });
    if (r.ok) { S.config = r.config; S.injector = r.injector; log("ok", "บันทึกการตั้งค่าเข้าเกมแล้ว"); loadInjector(); }
  });
  $("#btn-uuid").addEventListener("click", async () => {
    const pre = await api("/api/uuid", {});
    if (!pre.ok) return modal({ title: "สุ่ม UUID ไม่ได้", body: pre.error || "?" });
    const now = Object.entries(pre.before || {}).map(([k, v]) => `${k}: ${v.uuid}  v${(v.version || []).join(".")}`).join("\n");
    const ok = await modal({
      title: "สุ่ม UUID ใหม่ให้แพ็ค",
      html: `<div>ตอนนี้:</div><pre class="mono small" style="white-space:pre-wrap">${esc(now)}</pre>
        <div>สุ่มใหม่แล้วเกมจะมองว่าเป็นแพ็ค<b>คนละตัว</b>กับของเดิม — โลกที่ใส่แพ็คเก่าไว้จะหาแพ็คไม่เจอ
        ใช้ตอนจะ import เข้าโลกใหม่ / แจกเป็นแพ็คแยก</div>
        <label class="check" style="margin-top:8px"><input type="checkbox" id="uuid-bump" checked> บวกเลขเวอร์ชันให้ด้วย (+0.0.1)</label>`,
      buttons: [{ label: "ยกเลิก", value: false }, { label: "สุ่มใหม่", value: true, primary: true }],
    });
    const bump = !$("#uuid-bump") || $("#uuid-bump").checked;   // อ่านก่อนเปิด modal ตัวถัดไป
    if (!ok) return;
    const r = await api("/api/uuid", { confirm: true, bump_version: bump });
    if (!r.ok) return modal({ title: "สุ่ม UUID ไม่ได้", body: r.error || "?" });
    modal({ title: "สุ่ม UUID ใหม่แล้ว", body: `BP: ${r.bp}\nRP: ${r.rp}` + (r.bumped && r.bumped.length ? "\n\nเวอร์ชันใหม่: " + r.bumped.join(", ") : "") });
  });
  $("#btn-check").addEventListener("click", async () => { const r = await api("/api/check"); if (r.ok && !r.errors.length && !r.warnings.length) modal({ title: "ตรวจสอบแล้ว", body: "เรียบร้อยดี ไม่มีปัญหาค่ะ" }); });
  $("#btn-prune").addEventListener("click", async () => {
    const r = await api("/api/prune", {});
    if (!r.removed || !r.removed.length) return modal({ title: "ไม่มีอะไรต้องลบ", body: "ไฟล์ทุกอันมีชุดใช้อยู่ค่ะ" });
    if (await confirmBox("ลบไฟล์ที่ไม่ได้ใช้", `จะลบ ${r.removed.length} ไฟล์ต่อไปนี้:\n\n` + r.removed.slice(0, 30).join("\n") + (r.removed.length > 30 ? "\n…" : ""), "ลบ", true)) api("/api/prune", { confirm: true });
  });
  $("#btn-host-off").addEventListener("click", async () => {
    const pre = await api("/api/host/off", {});
    if (!pre.ok) return modal({ title: "ทำไม่ได้", body: pre.error || "?" });
    const ok = await confirmBox("ถอนตู้เสื้อผ้าออกจากแอดออนนี้",
      `จะเอาตู้เสื้อผ้าออกจาก:\n${pre.addon}\n\n`
      + "• คืนสคริปต์/render controller เดิมของเขา (เท่าที่สำรองไว้)\n"
      + "• เอา component group / event / alias ของตู้ออก\n"
      + "• เลิกใช้โฟลเดอร์นี้เป็นตู้เสื้อผ้า (เก็บข้อมูลไว้เป็น wardrobe.json.off)\n\n"
      + "ไฟล์โมเดล/รูปที่เคยนำเข้าไม่ถูกลบ (ลบเองทีหลังได้)\n"
      + "หลังจากนี้ให้ใช้ตู้เสื้อผ้าเป็นแอดออนแยก แล้วตั้ง «รวมแอดออน» ชี้มาที่แอดออนนี้แทน",
      "ถอนออก", true);
    if (!ok) return;
    const r = await api("/api/host/off", { confirm: true });
    if (!r.ok) return modal({ title: "ถอนไม่สำเร็จ", body: r.error || "?" });
    modal({ title: "ถอนตู้เสื้อผ้าออกแล้ว", body: (r.done || []).join("\n") });
  });
  $("#btn-reload").addEventListener("click", () => api("/api/reload"));
  $("#btn-shutdown").addEventListener("click", async () => {
    if (!(await confirmBox("ปิดโปรแกรม", "ปิดเซิร์ฟเวอร์ Wardrobe Studio? (ข้อมูลบันทึกไว้หมดแล้ว เปิดใหม่ได้ตลอด)", "ปิด", true))) return;
    shuttingDown = true;
    await api("/api/shutdown").catch(() => {});
    document.body.innerHTML = '<div style="padding:40px;text-align:center;color:#8b8398;font-size:15px">ปิดเซิร์ฟเวอร์แล้ว — ปิดแท็บนี้ได้เลย<br><small>เปิดใหม่ด้วย START_WEB.vbs หรือ เปิดเว็บ.bat</small></div>';
  });
  // ── บอกเซิร์ฟเวอร์ว่าหน้านี้ยังเปิดอยู่ ─────────────────────────────────
  // ปิดแท็บแล้ว python ต้องปิดตามด้วย ไม่ใช่ค้างอยู่เบื้องหลังจนต้องไปฆ่าใน Task Manager
  let shuttingDown = false;
  const beat = () => { if (!shuttingDown) fetch("/api/ping", { method: "POST", body: "{}", keepalive: true }).catch(() => {}); };
  beat();
  setInterval(beat, 3000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) beat(); });
  for (const ev of ["pagehide", "beforeunload"]) {
    window.addEventListener(ev, () => {
      if (shuttingDown) return;
      try { navigator.sendBeacon("/api/bye", new Blob(["{}"], { type: "application/json" })); } catch (e) { /* ปิดอยู่แล้ว ไม่เป็นไร */ }
    });
  }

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
    for (const a of data.list) {
      const o = document.createElement("option");
      o.value = a.path; o.textContent = `${a.name}${a.has_data ? "" : "  · ยังไม่ได้ตั้งค่า"}`;
      o.title = a.path;
      sel.appendChild(o);
    }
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
    if (r.ok) { S.selOpt = null; S.selModel = null; clearForm(); loadWorkspaces(); return; }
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
    loadInjector();
    ensureViewer("add", "#viewer");
    log("info", `แอดออน: ${data.state.workspace.path}`);
    log("info", `ข้อมูลตู้เสื้อผ้า: ${data.state.workspace.data_file}`);
    refreshPreview();
  }
  init().catch((err) => { log("err", "เริ่มไม่ได้: " + err.message); setStatus("ผิดพลาด", "err"); });
})();
