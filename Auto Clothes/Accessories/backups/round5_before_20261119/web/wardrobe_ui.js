/* wardrobe_ui.js — หมวด "ตู้เสื้อผ้า" ในหน้าเว็บ (หน้าเดียวกัน ไม่เปิดหน้าต่างใหม่)
 * ================================================================
 *  [1] สลับรายการซ้าย: ไอเทม <-> ตู้เสื้อผ้า
 *  [2] รายการชุดในตู้ (แยกตามหมวด: สกิน HD / หัว / ชุด / หลัง / อื่น ๆ)
 *  [3] เลือกชุด -> ดู 3D (สกิน HD บนตัว, ผ้าคลุมแกว่งตามฟิสิกส์, ตากระพริบ/เรืองแสง)
 *  [4] แท็บขวา: ตรวจสอบ / ตั้งค่า / 👁 ตา (ลากกรอบตา + บอทหาตา) / Bones
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const { api, toast, run, esc, store, viewer } = window.AW;
  const EMPTY_TEXT = document.getElementById("emptyView").textContent;   // ข้อความเดิมของจอว่าง
  const S = window.AW.S;
  const W = { sel: null, data: null, mode: store.get("mode", "items"), cats: {}, lastBuild: null };
  // เป็นไฟล์สกิน (.png) ไหม — สกิน HD ที่วาดแค่หัว/แค่ชุด ถูกย้ายไปหมวด หัว/ชุด แต่ยังเป็นสกินอยู่
  const isSkin = (d) => (d.skin_png !== undefined ? !!d.skin_png : d.cat === "skin");

  // ─────────────────────────────────────────────────────────────
  // [1] สลับรายการ
  // ─────────────────────────────────────────────────────────────
  function setMode(m) {
    W.mode = m;
    store.set("mode", m);
    document.querySelectorAll("#modeTabs button").forEach((b) => b.classList.toggle("on", b.dataset.m === m));
    $("itemList").classList.toggle("hidden", m !== "items");
    $("wdList").classList.toggle("hidden", m !== "wardrobe");
    $("wdMenuIcon").classList.toggle("hidden", m !== "wardrobe");
    $("wdCats").classList.toggle("hidden", m !== "wardrobe");
    // อัปโหลด: ตั้งโฟลเดอร์ปลายทางให้ตรงหมวด
    const sel = $("upFolder");
    if (m === "wardrobe" && !sel.value.startsWith("wardrobe/")) {
      const want = store.get("wdUpFolder", "wardrobe/skin");
      if ([...sel.options].some((o) => o.value === want)) sel.value = want;
    } else if (m === "items" && sel.value.startsWith("wardrobe/")) {
      const want = store.get("upFolder", "hat");
      if ([...sel.options].some((o) => o.value === want) && !want.startsWith("wardrobe/")) sel.value = want;
      else sel.value = "hat";
    }
  }
  document.querySelectorAll("#modeTabs button").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.m)));
  $("upFolder").addEventListener("change", (e) => { if (e.target.value.startsWith("wardrobe/")) store.set("wdUpFolder", e.target.value); });

  // ─────────────────────────────────────────────────────────────
  // [2] รายการชุด
  // ─────────────────────────────────────────────────────────────
  const statusText = (s) => ({ ok: "พร้อมใช้", warn: "ใช้ได้ แต่มีข้อเตือน", error: "พัง — ไม่ได้ใส่ในตู้", disabled: "ปิดไว้" }[s] || s);
  // ─────────────────────────────────────────────────────────────
  // [2.1] หมวดในตู้: ตั้งชื่อเอง / เพิ่ม / ชนิด / เลื่อนลำดับ / ลบ
  // ─────────────────────────────────────────────────────────────
  async function catAction(btn, body, msg) {
    await run(btn, async () => {
      const r = await api("/api/wd_cats", body);
      toast(msg + " — สร้างแอดออนใหม่ให้แล้ว");
      if (window.AW.poll) await window.AW.poll();
      renderCats({ wardrobe_cat_list: r.categories.map((c) => ({ id: c.id, label: c.label, type: c.type, folder: c.folder })),
        wardrobe_types: W.types, wardrobe: W.lastList });
    });
  }
  function renderCats(st) {
    const list = st.wardrobe_cat_list || [];
    W.types = st.wardrobe_types || W.types || {};
    const count = {};
    for (const r of st.wardrobe || W.lastList || []) count[r.cat] = (count[r.cat] || 0) + 1;
    const typeSel = (cur, id) => `<select data-cid="${esc(id)}" class="wdCatT">${Object.entries(W.types).map(([k, v]) =>
      `<option value="${esc(k)}" ${k === cur ? "selected" : ""}>${esc(v)}</option>`).join("")}</select>`;
    $("wdCatRows").innerHTML = list.map((c, i) => `<div class="wd-cat-row">
        <input class="wdCatL" data-cid="${esc(c.id)}" value="${esc(c.label)}" maxlength="40" title="ชื่อหมวดที่เห็นในเมนูตู้เสื้อผ้าในเกม (พิมพ์แล้วกด Enter)">
        ${typeSel(c.type, c.id)}
        <span class="muted" title="โฟลเดอร์ wardrobe/${esc(c.folder)}">${count[c.id] || 0} ชุด</span>
        <button class="wdCatUp" data-cid="${esc(c.id)}" ${i === 0 ? "disabled" : ""} title="เลื่อนขึ้น (ลำดับในเมนูในเกม)">▲</button>
        <button class="wdCatDn" data-cid="${esc(c.id)}" ${i === list.length - 1 ? "disabled" : ""} title="เลื่อนลง">▼</button>
        <button class="wdCatDel" data-cid="${esc(c.id)}" data-n="${count[c.id] || 0}" title="ลบหมวด (ต้องไม่มีชุดอยู่)">🗑</button></div>`).join("");
    if (!$("wdCatType").options.length) {
      $("wdCatType").innerHTML = Object.entries(W.types).filter(([k]) => k !== "skin")
        .map(([k, v]) => `<option value="${esc(k)}">${esc(v)}</option>`).join("");
    }
    const box = $("wdCatRows");
    box.querySelectorAll(".wdCatL").forEach((el) => {
      const save = () => {
        const v = el.value.trim();
        const old = (list.find((c) => c.id === el.dataset.cid) || {}).label;
        if (!v || v === old) { el.value = old || v; return; }
        catAction(el, { action: "rename", id: el.dataset.cid, label: v }, `เปลี่ยนชื่อหมวดเป็น "${v}"`);
      };
      el.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); el.blur(); } });
      el.addEventListener("change", save);
    });
    box.querySelectorAll(".wdCatT").forEach((el) => el.addEventListener("change", () =>
      catAction(el, { action: "type", id: el.dataset.cid, type: el.value }, "เปลี่ยนชนิดหมวดแล้ว")));
    box.querySelectorAll(".wdCatUp").forEach((b) => b.addEventListener("click", () => catAction(b, { action: "move", id: b.dataset.cid, dir: -1 }, "เลื่อนหมวดแล้ว")));
    box.querySelectorAll(".wdCatDn").forEach((b) => b.addEventListener("click", () => catAction(b, { action: "move", id: b.dataset.cid, dir: 1 }, "เลื่อนหมวดแล้ว")));
    box.querySelectorAll(".wdCatDel").forEach((b) => b.addEventListener("click", () => {
      if (+b.dataset.n > 0) { toast("หมวดนี้ยังมีชุดอยู่ — ลบชุดในหมวดนี้ก่อน (กด 🗑 ที่ชุด)", true); return; }
      if (!confirm("ลบหมวดนี้?")) return;
      catAction(b, { action: "delete", id: b.dataset.cid }, "ลบหมวดแล้ว");
    }));
  }
  $("wdCatAdd").addEventListener("click", (e) => {
    const label = $("wdCatName").value.trim();
    if (!label) { toast("ตั้งชื่อหมวดก่อน", true); $("wdCatName").focus(); return; }
    catAction(e.target, { action: "add", label, type: $("wdCatType").value }, `เพิ่มหมวด "${label}" แล้ว`).then(() => { $("wdCatName").value = ""; });
  });
  $("wdCatName").addEventListener("keydown", (e) => { if (e.key === "Enter") $("wdCatAdd").click(); });

  function renderList(st) {
    W.cats = st.wardrobe_cats || {};
    W.lastList = st.wardrobe || [];
    renderCats(st);
    const list = st.wardrobe || [];
    $("wdBadge").textContent = list.length;
    const box = $("wdList");
    if (!list.length) {
      box.innerHTML = `<div class="emptylist">ตู้เสื้อผ้ายังว่าง — เลือก "ใส่ในโฟลเดอร์" เป็น <b>wardrobe/...</b> แล้วลากไฟล์มาวาง<br>
        <span class="muted">skin = สกิน HD (.png) · head = ของบนหัว · body = ชุด · back = ผ้าคลุม/ปีก (ลากโฟลเดอร์ Figura ได้) · extra = อื่น ๆ</span></div>`;
      return;
    }
    let html = "", cur = null;
    for (const r of list) {
      if (r.cat !== cur) { cur = r.cat; html += `<div class="group-title">${esc(W.cats[cur] || cur)}</div>`; }
      html += `<div class="item${r.id === W.sel ? " sel" : ""}" data-wid="${esc(r.id)}" title="${esc(r.rel)}">
        <img src="/api/wd_icon?id=${encodeURIComponent(r.id)}&t=${st.summary ? st.summary.time : 0}" alt="" onerror="this.style.visibility='hidden'">
        <div><div class="nm">${esc(r.name)}</div><div class="sub">${esc(r.cat_label)}</div></div>
        <span class="dot ${esc(r.status)}" title="${esc(statusText(r.status))}"></span>
        <button class="rowdel" data-wid="${esc(r.id)}" data-name="${esc(r.name)}" title="ลบชุดนี้ (สำรองไว้ก่อน ย้อนกลับได้ที่แท็บ Backup)">🗑</button></div>`;
    }
    box.innerHTML = html;
    box.querySelectorAll(".item").forEach((el) => el.addEventListener("click", () => select(el.dataset.wid)));
    box.querySelectorAll(".rowdel").forEach((b) => b.addEventListener("click", (ev) => {
      ev.stopPropagation();                         // ไม่ให้เปิดชุดนี้ตอนกดลบ
      run(b, () => window.AW.deleteModel("wardrobe", b.dataset.wid, b.dataset.name));
    }));
  }

  // ไอคอนของไอเทม "ตู้เสื้อผ้า" ในเกม: เลือกรูปจากเครื่อง ย่อลงจัตุรัส 128 (รักษาสัดส่วน พื้นใส)
  const menuIconUrl = () => "/api/wardrobe_icon_file?t=" + Date.now();
  $("wdMenuPreview").src = menuIconUrl();
  $("wdMenuPick").addEventListener("click", () => $("wdMenuFile").click());
  $("wdMenuFile").addEventListener("change", async (e) => {
    const f = e.target.files[0];
    e.target.value = "";
    if (!f) return;
    await run(null, async () => {
      const url = URL.createObjectURL(f);
      const img = await new Promise((ok, no) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => no(new Error("เปิดรูปนี้ไม่ได้")); im.src = url; });
      const c = document.createElement("canvas");
      c.width = c.height = 128;
      const g = c.getContext("2d");
      g.imageSmoothingEnabled = img.width > 128 || img.height > 128;     // พิกเซลอาร์ตเล็ก ๆ ไม่ทำให้เบลอ
      const k = Math.min(128 / img.width, 128 / img.height);
      const w = Math.max(1, Math.round(img.width * k)), h = Math.max(1, Math.round(img.height * k));
      g.drawImage(img, Math.round((128 - w) / 2), Math.round((128 - h) / 2), w, h);
      URL.revokeObjectURL(url);
      await api("/api/wardrobe_icon", { png: c.toDataURL("image/png") });
      $("wdMenuPreview").src = menuIconUrl();
      toast("เปลี่ยนไอคอนตู้เสื้อผ้าแล้ว — สร้างแอดออนใหม่ให้แล้ว");
    });
  });
  $("wdMenuReset").addEventListener("click", (e) => run(e.target, async () => {
    await api("/api/wardrobe_icon", { reset: true });
    $("wdMenuPreview").src = menuIconUrl();
    toast("ไอคอนตู้เสื้อผ้ากลับเป็นแบบเริ่มต้นแล้ว");
  }));

  window.AW.hooks.state.push(async (st, changed) => {
    if (W.lastBuild === null) setMode(W.mode);        // ตัวเลือกโฟลเดอร์อัปโหลดเพิ่งโหลดเสร็จ
    if (!changed && W.lastBuild !== null) return;
    W.lastBuild = st.summary ? st.summary.time : 0;
    renderList(st);
    if (W.sel) {
      if ((st.wardrobe || []).some((r) => r.id === W.sel)) await select(W.sel, true);
      else {                                         // ชุดที่เปิดอยู่ถูกลบ -> ล้างจอ 3D และแท็บขวา
        W.sel = null; W.data = null; S.wdCurrent = null;
        viewer.clearItem();
        viewer.resetCamera();
        $("emptyView").textContent = EMPTY_TEXT;
        $("emptyView").classList.remove("hidden", "top");
        $("wdHead").className = "item-head muted";
        $("wdHead").textContent = "เลือกชุดในตู้เสื้อผ้าทางซ้าย";
        for (const x of ["check", "set", "eyes", "bones"]) $("wd-" + x).innerHTML = "";
      }
    }
  });
  window.AW.hooks.itemSelected.push(() => {
    W.sel = null;
    document.querySelectorAll("#wdList .item").forEach((el) => el.classList.remove("sel"));
  });

  // ─────────────────────────────────────────────────────────────
  // [3] เลือกชุด
  // ─────────────────────────────────────────────────────────────
  async function select(id, keep) {
    let d;
    try { d = await api("/api/wd_item?id=" + encodeURIComponent(id)); } catch (e) { toast(e.message, true); return; }
    W.sel = id; W.data = d;
    window.AW.clearItemSelection();
    S.wdCurrent = d;
    store.set("wdSel", id);
    document.querySelectorAll("#wdList .item").forEach((el) => el.classList.toggle("sel", el.dataset.wid === id));
    const t = W.lastBuild || Date.now();
    const prevAnim = keep ? $("animSel").value : null;
    await viewer.loadItem(d, `/api/wd_tex?id=${encodeURIComponent(id)}&t=${t}`, false);
    window.AW.updateSmoothUI(d);
    $("emptyView").classList.toggle("hidden", !!d.preview);
    if (!d.preview) {                                  // ชุดที่ใช้ไม่ได้: บอกให้ดูผลตรวจ + กล้องกลับมุมปกติ (ไม่ค้างซูม)
      $("emptyView").textContent = "ชุดนี้ยังใช้ไม่ได้ — ดูผลตรวจทางขวา";
      $("emptyView").classList.add("top");
      viewer.resetCamera();
    } else { $("emptyView").textContent = EMPTY_TEXT; $("emptyView").classList.remove("top"); }
    if (d.preview) {
      const tx = d.preview.textures || {};
      if (tx.blink || tx.glow) {
        await viewer.setEyes({ blinkUrl: tx.blink ? `/api/wd_tex?id=${encodeURIComponent(id)}&kind=blink&t=${t}` : null,
          glowUrl: tx.glow ? `/api/wd_tex?id=${encodeURIComponent(id)}&kind=glow&t=${t}` : null,
          every: d.preview.eyes.blink_every, time: d.preview.eyes.blink_time });
      }
      const names = Object.keys(d.preview.animations);
      $("animSel").innerHTML = `<option value="">(ไม่มีอนิเมชั่น)</option>` + names.map((n) => `<option>${esc(n)}</option>`).join("");
      const pick = prevAnim && names.includes(prevAnim) ? prevAnim : (names.includes("physics") ? "physics" : names[0] || "");
      $("animSel").value = pick;
      viewer.setAnimation(pick);
      window.AW.updateAnimMode();
    }
    $("handSeg").classList.add("hidden");
    renderHead(d); renderCheck(d); renderSet(d); renderEyes(d); renderBones(d);
  }

  // ─────────────────────────────────────────────────────────────
  // [4] แท็บขวา
  // ─────────────────────────────────────────────────────────────
  document.querySelectorAll("#wdTabs button").forEach((b) => b.addEventListener("click", () => showTab(b.dataset.t)));
  function showTab(t) {
    document.querySelectorAll("#wdTabs button").forEach((x) => x.classList.toggle("on", x.dataset.t === t));
    for (const x of ["check", "set", "eyes", "bones"]) $("wd-" + x).classList.toggle("hidden", x !== t);
    if (t === "eyes") drawEyes();
  }

  function renderHead(d) {
    $("wdHead").className = "item-head";
    $("wdHead").innerHTML = `<div class="big">${esc(d.name)}</div>
      <div class="muted">ตู้เสื้อผ้า · ${esc(d.cat_label)} · ไม่มีค่าเกราะ (ของตกแต่ง)</div>
      <div class="muted mono">${esc(d.rel)}</div>
      <div style="margin-top:4px"><span class="dot ${esc(d.status)}" style="display:inline-block;margin:0 4px 0 0"></span>${esc(statusText(d.status))}</div>`;
  }

  const LV = { error: ["error", "พัง"], warn: ["warn", "เตือน"], fix: ["fix", "แก้ให้แล้ว"], info: ["info", "ข้อมูล"] };
  function renderCheck(d) {
    const order = ["error", "warn", "fix", "info"];
    const rep = [...d.report].sort((a, b) => order.indexOf(a.level) - order.indexOf(b.level));
    const bad = rep.some((r) => r.level === "error" || r.level === "warn");
    $("wd-check").innerHTML = (bad ? "" : `<div class="allgood">✔ พร้อมใส่ในตู้เสื้อผ้า</div>`) +
      rep.map((r) => `<div class="rep"><span class="lv ${LV[r.level][0]}">${LV[r.level][1]}</span><span>${esc(r.msg)}</span></div>`).join("") +
      moveBox(d) + (window.AW_CHESTFIT ? window.AW_CHESTFIT.toChestBox(d) : "") +
      `<p class="muted" style="font-size:12px">ในเกม: ใช้ไอเทม "ตู้เสื้อผ้า" หรือพิมพ์ <code>/${esc((window.AW.S.state || {}).namespace || "moonveil_bunny")}:wardrobe</code> แล้วเลือกชุด</p>`;
    if (window.AW_CHESTFIT) window.AW_CHESTFIT.bindToChest(d, "wardrobe");
    const mv = $("wdMoveBtn");
    if (mv) mv.addEventListener("click", (e) => run(e.target, async () => {
      const folder = $("wdMoveTo").value;
      const r = await api("/api/wd_move", { id: d.id, folder });
      toast(`ย้ายไปหมวด ${r.cat_label} แล้ว (สำรองไฟล์เดิมไว้ก่อน)`);
      W.sel = null;
      await window.AW.poll();
      if ((window.AW.S.state.wardrobe || []).some((x) => x.id === r.id)) await select(r.id);
    }));
  }
  // ➡ ไฟล์ที่ไม่ใช่สกินทั้งตัว แต่อยู่หมวดสกิน HD -> ปุ่มย้ายไปหมวดอื่น (เลือกหมวดได้)
  function moveBox(d) {
    if (!d.not_skin) return "";
    const cats = ((window.AW.S.state || {}).wardrobe_cat_list || []).filter((c) => c.type !== "skin");
    if (!cats.length) return "";
    const pick = cats.find((c) => c.type === "body") || cats[0];
    return `<div class="chest-reject">➡ ย้ายไฟล์นี้ไปหมวด
      <select id="wdMoveTo">${cats.map((c) => `<option value="${esc(c.folder)}" ${c === pick ? "selected" : ""}>${esc(c.label)}</option>`).join("")}</select>
      <button class="primary" id="wdMoveBtn">ย้าย</button>
      <div class="muted" style="font-size:12px">สำรองไฟล์ไว้ก่อน · ย้ายแล้วเว็บเปิดชิ้นนั้นให้ดูเลย</div></div>`;
  }

  function renderSet(d) {
    const s = d.settings || {};
    const skin = isSkin(d);
    $("wd-set").innerHTML = `<div class="form">
        <label>ชื่อในเมนูตู้เสื้อผ้า (ไทยได้)<input id="wsName" maxlength="60" value="${esc(s.name)}"></label>
        <label class="chk"><input type="checkbox" id="wsEnabled" ${s.enabled !== false ? "checked" : ""}> ใส่ในตู้เสื้อผ้า</label>
        ${skin ? `<label>แบบแขน<select id="wsModel">
            <option value="auto">อัตโนมัติ (ดูจากรูป)</option><option value="classic">แขนปกติ (Steve)</option><option value="slim">แขนเล็ก (Alex)</option></select></label>
          <label>ใส่แบบไหน<select id="wsMode">
            <option value="auto">อัตโนมัติ (วาดไม่ครบตัว = ใส่ทับสกินจริง)</option>
            <option value="full">เปลี่ยนสกินทั้งตัว</option>
            <option value="overlay">ใส่ทับสกินจริง</option></select></label>` : ""}
        <label title="สกิน HD ใส่ได้ถึง 4096 (ค่าเริ่มต้นของสกิน = 4096 ไม่ย่อ) · รูปใหญ่กินแรมการ์ดจอ ถ้ามือถือค้างลดลง">ย่อรูปที่ใหญ่กว่า (px) — ประหยัดแรม${skin ? " · สกินได้ถึง 4096" : ""}<select id="wsMax">
          ${[256, 512, 1024, 2048, 4096].map((v) => `<option value="${v}" ${v === s.max_texture ? "selected" : ""}>${v}</option>`).join("")}</select></label>
        ${skin ? "" : `<label>ฟิสิกส์ (ผ้า/ผม/หางแกว่ง)<select id="wsPhys">
            <option value="auto">อัตโนมัติ (Figura .lua / ชื่อ bone)</option><option value="off">ปิด</option></select></label>
          <label>แรงแกว่ง <span id="wsStrV" class="muted"></span><input type="range" id="wsStr" min="0" max="3" step="0.1" value="${s.physics_strength ?? 1}"></label>`}
      </div>
      <div class="btnrow"><button class="primary" id="wsSave">💾 บันทึก</button>
        <button id="wsCode">✎ แก้ใน VS Code</button><button id="wsFolder">📁 เปิดโฟลเดอร์</button>
        <button id="wsDel" class="danger" title="ลบชุดนี้ (สำรองไว้ก่อน ย้อนกลับได้ที่แท็บ Backup)">🗑 ลบชุดนี้</button></div>
      ${(!skin || (d.preview && d.preview.overlay)) && window.AW_CHESTFIT ? window.AW_CHESTFIT.fitForm(s.chest_fit, d.chest_fit) : ""}
      ${window.AW_CHESTFIT ? window.AW_CHESTFIT.neckForm(s.neck_follow, d.neck) : ""}
      ${!skin && window.AW_CHESTFIT ? window.AW_CHESTFIT.armorHideForm(s.hide_under_armor, d.armor_hide_info) : ""}
      ${window.AW.smoothForm(s.smooth_head || {})}
      ${skin ? "" : window.AW.hiddenForm(s, d.rel)}
      ${skin ? "" : window.AW.glowForm(!!s.glow_alpha)}
      ${skin ? "" : window.AW.motionForm(s, d.chain)}
      ${skin ? "" : chestForm(s.chest_bounce || {}, d.chest || {})}
      ${!skin && d.preview && (d.preview.skin_bones || d.preview.cover) ? window.AW.armorForm(s.follow_armor !== false, s.skin_follow_items || [], s.fit_body) : ""}
      ${window.AW.hideForm(s.hide_parts || [])}`;
    window.AW.bindHideForm((hp) => api("/api/wd_save", { id: d.id, changes: { hide_parts: hp } }));
    if (window.AW_CHESTFIT)                                 // 🍒 ฟิกกับโมเดลอก (ช่องโมเดลอกด้านบนซ้าย)
      window.AW_CHESTFIT.bindFitForm((m) => api("/api/wd_save", { id: d.id, changes: { chest_fit: m } }), s.chest_fit);
    if (window.AW_CHESTFIT)
      window.AW_CHESTFIT.bindNeckForm((m) => api("/api/wd_save", { id: d.id, changes: { neck_follow: m } }), s.neck_follow);
    if (!skin && window.AW_CHESTFIT)
      window.AW_CHESTFIT.bindArmorHideForm((m) => api("/api/wd_save", { id: d.id, changes: { hide_under_armor: m } }), s.hide_under_armor);
    if (!skin) window.AW.bindGlowForm((on) => api("/api/wd_save", { id: d.id, changes: { glow_alpha: on } }));
    if (!skin) window.AW.bindHiddenForm((on, keep) => api("/api/wd_save", { id: d.id, changes: { include_hidden: on, keep_hidden: keep } }));
    if ($("afSave")) window.AW.bindArmorForm((on, ext, fit) => api("/api/wd_save", { id: d.id, changes: { follow_armor: on, fit_body: fit, ...(ext ? { skin_follow_items: ext } : {}) } }));
    if (!skin) window.AW.bindMotionForm((hair, blink, look) => api("/api/wd_save", { id: d.id, changes: { hair_physics: hair, blink, eye_look: look } }),
      (part) => api("/api/inject_template", { kind: "wardrobe", id: d.id, part }));
    if (!skin) bindChestForm((cb) => api("/api/wd_save", { id: d.id, changes: { chest_bounce: cb } }));
    if (skin) { $("wsModel").value = s.model || "auto"; $("wsMode").value = s.mode || "auto"; }
    window.AW.bindSmoothForm((sh) => api("/api/wd_save", { id: d.id, changes: { smooth_head: sh } }));
    $("wsDel").onclick = (e) => run(e.target, () => window.AW.deleteModel("wardrobe", d.id, d.name));
    if (!skin) {
      $("wsPhys").value = Array.isArray(s.physics) ? "auto" : (s.physics || "auto");
      const upd = () => { $("wsStrV").textContent = "x" + (+$("wsStr").value).toFixed(1); };
      $("wsStr").addEventListener("input", upd); upd();
    }
    $("wsSave").onclick = (e) => run(e.target, async () => {
      const ch = { name: $("wsName").value, enabled: $("wsEnabled").checked, max_texture: +$("wsMax").value };
      if (skin) { ch.model = $("wsModel").value; ch.mode = $("wsMode").value; }
      else { ch.physics = $("wsPhys").value; ch.physics_strength = +$("wsStr").value; }
      const r = await api("/api/wd_save", { id: d.id, changes: ch });
      window.AW.summaryToast(r.summary);
      await window.AW.poll();
    });
    $("wsCode").onclick = (e) => run(e.target, () => api("/api/open", { target: "wd_item", id: d.id }));
    $("wsFolder").onclick = (e) => run(e.target, () => api("/api/open", { target: "wd_folder", id: d.id }));
  }

  // 🍒 หน้าอกเด้ง (แบบ Figura squapi.bewb) — ค่าเริ่ม: แรง 2 · แข็ง 0.025 · เด้ง 0.06 · หายใจ
  function chestForm(cb, found) {
    const names = found.names || [];
    const note = names.length
      ? `<span class="ok-t">พบหน้าอก: ${names.map(esc).join(", ")}</span> <span class="muted">(${esc(found.why || "")})</span>`
      : (cb.enabled === false ? `<span class="muted">ปิดอยู่</span>`
        : `<span class="muted">ยังไม่พบหน้าอกในโมเดลนี้ — ตั้งชื่อ group ว่า <code>boob</code> / <code>breast</code> / <code>bust</code> หรือให้ชิ้นอกนูนออกหน้าลำตัว</span>`);
    return `<div class="smooth-form">
      <label class="chk"><input type="checkbox" id="cbOn" ${cb.enabled !== false ? "checked" : ""}> 🍒 หน้าอกเด้ง (แบบ Figura squapi.bewb)</label>
      <div class="muted" style="font-size:12px">${note}</div>
      <label class="chk"><input type="checkbox" id="cbIdle" ${cb.idle !== false ? "checked" : ""}> ขยับเบา ๆ ตอนยืนเฉย (เหมือนหายใจ)</label>
      <label>แรงเด้ง (เดิน/กระโดด/ย่อ) <span class="muted" id="cbBendV"></span><input type="range" id="cbBend" min="0" max="10" step="0.25" value="${cb.bend ?? 2}"></label>
      <label>ความแข็ง (มาก = กลับที่เร็ว) <span class="muted" id="cbStiffV"></span><input type="range" id="cbStiff" min="0.005" max="0.2" step="0.005" value="${cb.stiff ?? 0.025}"></label>
      <label>ความเด้งดึ๋ง <span class="muted" id="cbBounceV"></span><input type="range" id="cbBounce" min="0" max="0.3" step="0.01" value="${cb.bounce ?? 0.06}"></label>
      <div class="btnrow"><button class="primary" id="cbSave">💾 บันทึกหน้าอกเด้ง</button>
        <button id="cbReset" title="กลับเป็นค่าแนะนำของ SquAPI">↺ ค่าแนะนำ</button>
        <span class="muted" style="font-size:12px">ดูผลในเกม (จอ 3D ในเว็บยังไม่จำลองการเด้ง)</span></div></div>`;
  }
  function bindChestForm(save) {
    const upd = () => {
      $("cbBendV").textContent = (+$("cbBend").value).toFixed(2) + " (แนะนำ 2)";
      $("cbStiffV").textContent = (+$("cbStiff").value).toFixed(3) + " (แนะนำ 0.025)";
      $("cbBounceV").textContent = (+$("cbBounce").value).toFixed(2) + " (แนะนำ 0.06)";
    };
    for (const k of ["cbBend", "cbStiff", "cbBounce"]) $(k).addEventListener("input", upd);
    upd();
    $("cbReset").onclick = () => {
      $("cbBend").value = 2; $("cbStiff").value = 0.025; $("cbBounce").value = 0.06; $("cbIdle").checked = true; upd();
    };
    $("cbSave").onclick = (e) => run(e.target, async () => {
      const r = await save({ enabled: $("cbOn").checked, idle: $("cbIdle").checked, bend: +$("cbBend").value,
                             stiff: +$("cbStiff").value, bounce: +$("cbBounce").value });
      window.AW.summaryToast(r.summary);
      await window.AW.poll();
    });
  }

  function renderBones(d) {
    const bones = d.preview ? d.preview.bones : [];
    const STD = ["root", "waist", "body", "head", "rightArm", "leftArm", "rightItem", "leftItem", "rightLeg", "leftLeg"];
    const phys = d.preview && d.preview.animations.physics ? Object.keys(d.preview.animations.physics.bones || {}) : [];
    $("wd-bones").innerHTML = `<p class="muted" style="font-size:12px;margin-top:0">สีเขียว = ขยับตามตัว · 〰 = มีฟิสิกส์แกว่ง</p>` +
      bones.map((b) => `<div class="bone" data-b="${esc(b.name)}">${esc(b.name)} ${STD.includes(b.name) ? '<span class="std">ตัวละคร</span>' : ""}
        ${phys.includes(b.name) ? "〰" : ""} <span class="muted">${b.poly_mesh ? "mesh" : (b.cubes || []).length ? (b.cubes || []).length + " ลูกบาศก์" : ""}</span></div>`).join("");
    $("wd-bones").querySelectorAll(".bone").forEach((el) => el.addEventListener("click", () => {
      const on = !el.classList.contains("on");
      $("wd-bones").querySelectorAll(".bone").forEach((x) => x.classList.remove("on"));
      el.classList.toggle("on", on);
      viewer.highlight(on ? el.dataset.b : null);
    }));
  }

  // ─────────────────────────────────────────────────────────────
  // 👁 ตา: ลากกรอบตาบนรูป + บอทหาตา + ตาเรืองแสง/กระพริบ
  // ─────────────────────────────────────────────────────────────
  const E = { img: null, regions: [], src: [0, 0, 1, 1], drag: null };
  function renderEyes(d) {
    const e = (d.settings && d.settings.eyes) || {};
    const skin = isSkin(d);
    E.regions = (d.preview && d.preview.regions && d.preview.regions.length ? d.preview.regions : (e.regions || [])).map((r) => r.slice());
    E.src = skin ? [8 / 64, 8 / 64, 8 / 64, 8 / 64] : [0, 0, 1, 1];        // สกิน: ซูมที่หน้า
    $("wd-eyes").innerHTML = `
      <p class="muted" style="font-size:12px;margin-top:0">${skin ? "รูปหน้าของสกิน" : "รูปของโมเดล"} — <b>ลากเป็นกรอบ</b>ครอบตาแต่ละข้าง · คลิกกรอบเพื่อลบ</p>
      <canvas id="eyeCanvas" width="320" height="320" class="eye-canvas"></canvas>
      <div class="btnrow">
        ${skin ? '<button id="eyBot">🤖 บอทหาตาให้</button>' : ""}
        <button id="eyClear">ล้างกรอบ</button>
        <span class="muted" id="eyCount"></span>
      </div>
      <div class="form">
        <label class="chk"><input type="checkbox" id="eyGlow" ${e.glow ? "checked" : ""}> ✨ ตาเรืองแสง (เห็นชัดในที่มืด)</label>
        <label>ความสว่าง <span class="muted" id="eyGlowV"></span><input type="range" id="eyGlowS" min="0" max="100" value="${e.glow_strength ?? 70}"></label>
        <label class="chk"><input type="checkbox" id="eyBlink" ${e.blink ? "checked" : ""}> 😉 กระพริบตา</label>
        <div class="row">
          <label>ทุก (วินาที)<input id="eyEvery" type="number" min="0.5" max="60" step="0.5" value="${e.blink_every ?? 4}"></label>
          <label>หลับนาน (วินาที)<input id="eyTime" type="number" min="0.05" max="2" step="0.05" value="${e.blink_time ?? 0.15}"></label>
        </div>
      </div>
      <div class="btnrow"><button class="primary" id="eySave">💾 บันทึกตา</button></div>
      <p class="muted" style="font-size:12px">ดูผลในจอ 3D ได้เลยหลังบันทึก · ติ๊ก 🌙 มืด ด้านบนเพื่อดูตาเรืองแสง</p>`;
    const cv = $("eyeCanvas");
    E.img = new Image();
    E.img.onload = drawEyes;
    E.img.src = `/api/wd_tex?id=${encodeURIComponent(d.id)}&t=${W.lastBuild || 0}`;
    const pos = (ev) => {
      const r = cv.getBoundingClientRect();
      return [Math.min(1, Math.max(0, (ev.clientX - r.left) / r.width)), Math.min(1, Math.max(0, (ev.clientY - r.top) / r.height))];
    };
    const toTex = (p) => [E.src[0] + p[0] * E.src[2], E.src[1] + p[1] * E.src[3]];
    cv.addEventListener("pointerdown", (ev) => {
      const p = toTex(pos(ev));
      const hit = E.regions.findIndex((r) => p[0] >= r[0] && p[0] <= r[0] + r[2] && p[1] >= r[1] && p[1] <= r[1] + r[3]);
      if (hit >= 0) { E.regions.splice(hit, 1); drawEyes(); return; }
      E.drag = { a: p, b: p };
      cv.setPointerCapture(ev.pointerId);
    });
    cv.addEventListener("pointermove", (ev) => { if (E.drag) { E.drag.b = toTex(pos(ev)); drawEyes(); } });
    cv.addEventListener("pointerup", () => {
      if (!E.drag) return;
      const [a, b] = [E.drag.a, E.drag.b];
      E.drag = null;
      const r = [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1])];
      if (r[2] > 0.002 && r[3] > 0.002) E.regions.push(r.map((x) => +x.toFixed(5)));
      drawEyes();
    });
    if ($("eyBot")) $("eyBot").onclick = (ev) => run(ev.target, async () => {
      const r = await api("/api/wd_detect", { id: d.id });
      E.regions = r.regions;
      drawEyes();
      toast(`บอทเจอตา ${r.regions.length} จุด — ปรับได้ แล้วกดบันทึก`);
    });
    $("eyClear").onclick = () => { E.regions = []; drawEyes(); };
    const gv = () => { $("eyGlowV").textContent = $("eyGlowS").value; };
    $("eyGlowS").addEventListener("input", gv); gv();
    $("eySave").onclick = (ev) => run(ev.target, async () => {
      const eyes = { regions: E.regions, glow: $("eyGlow").checked, glow_strength: +$("eyGlowS").value,
        blink: $("eyBlink").checked, blink_every: +$("eyEvery").value || 4, blink_time: +$("eyTime").value || 0.15 };
      if ((eyes.glow || eyes.blink) && !eyes.regions.length) { toast("ลากกรอบตาก่อน (หรือกดบอทหาตา)", true); return; }
      const r = await api("/api/wd_save", { id: d.id, changes: { eyes } });
      window.AW.summaryToast(r.summary);
      await window.AW.poll();
    });
  }

  function drawEyes() {
    const cv = $("eyeCanvas");
    if (!cv || !E.img || !E.img.complete || !E.img.naturalWidth) return;
    const c = cv.getContext("2d");
    const W2 = E.img.naturalWidth, H2 = E.img.naturalHeight;
    c.imageSmoothingEnabled = false;
    c.clearRect(0, 0, cv.width, cv.height);
    const [sx, sy, sw, sh] = [E.src[0] * W2, E.src[1] * H2, E.src[2] * W2, E.src[3] * H2];
    c.drawImage(E.img, sx, sy, sw, sh, 0, 0, cv.width, cv.height);
    if (W.data && isSkin(W.data)) {    // ชั้นหมวกทับหน้า (ให้เห็นเหมือนในเกม)
      c.drawImage(E.img, sx + W2 * 0.5, sy, sw, sh, 0, 0, cv.width, cv.height);
    }
    const draw = (r, color) => {
      const x = (r[0] - E.src[0]) / E.src[2] * cv.width, y = (r[1] - E.src[1]) / E.src[3] * cv.height;
      const w = r[2] / E.src[2] * cv.width, h = r[3] / E.src[3] * cv.height;
      c.strokeStyle = color; c.lineWidth = 2; c.strokeRect(x, y, w, h);
      c.fillStyle = color + "33"; c.fillRect(x, y, w, h);
    };
    for (const r of E.regions) draw(r, "#ff3b5c");
    if (E.drag) {
      const a = E.drag.a, b = E.drag.b;
      draw([Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1])], "#ffd166");
    }
    if ($("eyCount")) $("eyCount").textContent = `${E.regions.length} กรอบ`;
  }

  // 🌙 มืด
  $("chkDark").addEventListener("change", (e) => viewer.setDark(e.target.checked));

  setMode(W.mode);
  // 🍒 ฟอร์มหน้าอกเด้งใช้ร่วมกับหน้าไอเทม (app.js แท็บ ค่าไอเทม)
  window.AW_CHEST = { chestForm, bindChestForm };
  // ให้ app.js เปิดชุดที่เพิ่งอัปโหลด / สลับโหมดรายการได้
  window.AW_WD = { setMode, open: async (id) => { setMode("wardrobe"); await select(id); } };
})();
