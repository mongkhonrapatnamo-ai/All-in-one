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
  function renderList(st) {
    W.cats = st.wardrobe_cats || {};
    const list = st.wardrobe || [];
    $("wdBadge").textContent = list.length;
    const box = $("wdList");
    // (V3) สวิตช์: ใส่ตู้เสื้อผ้าในแอดออนไหม (ไม่ใช้ตู้ = ไม่ต้องเอาตู้เข้าแอดออนเลย)
    const use = st.use_wardrobe !== false;
    const head = `<label class="chk wd-use" title="ไม่ติ๊ก = แอดออนไม่มีตู้เสื้อผ้า (ไม่มีไอเทมตู้/เมนู) — ชุดในรายการยังเก็บไว้ เปิดกลับได้ตลอด">
        <input type="checkbox" id="wdUse" ${use ? "checked" : ""}> ใส่ตู้เสื้อผ้าในแอดออน</label>` +
      `<div class="btnrow" style="padding:0 12px"><button id="wdFxAll" title="ทุกชุดในหมวดหัว: ตาเรืองแสง + ตากระพริบ (บอทหาตาให้) + ผมฟิสิกส์ (ผมที่ห้อยต่ำกว่าคาง -> ผมหน้า/ผมหลังแกว่ง ไม่ทะลุตัว)">🪄 ตาเรืองแสง + ตากระพริบ + ผมฟิสิกส์ ทุกชุดหัว</button></div>` +
      (use ? "" : `<div class="scanwarn">ปิดตู้เสื้อผ้าอยู่ — ชุดข้างล่างไม่ได้ใส่ในแอดออน (ไม่มีไอเทมตู้ในเกม)</div>`);
    const bindUse = () => {
      if ($("wdFxAll")) $("wdFxAll").onclick = (e) => run(e.target, async () => {
        if (!confirm("เปิด ตาเรืองแสง + ตากระพริบ + ผมฟิสิกส์ ให้ทุกชุดในหมวดหัว?\n(ปิดทีละชุดได้ที่แท็บ ตา / ตั้งค่า ของแต่ละชุด)")) return;
        const r = await api("/api/wd_bulk_fx", { cats: ["head"], glow: true, blink: true, hair: true });
        await api("/api/wd_bulk_fx", { cats: ["skin"], glow: true, blink: true });
        toast(`ตั้งให้ ${r.changed} ชุดแล้ว` + (r.no_eyes.length ? `\nบอทหาตาไม่เจอ ${r.no_eyes.length} ชุด (กำหนดเองได้ที่แท็บ ตา): ${r.no_eyes.slice(0, 5).join(", ")}` : ""));
        window.AW.summaryToast(r.summary);
        await window.AW.poll();
      });
      $("wdUse").onchange = (e) => run(null, async () => {
        const r = await api("/api/settings", { use_wardrobe: e.target.checked });
        toast(e.target.checked ? "ใส่ตู้เสื้อผ้าในแอดออนแล้ว" : "เอาตู้เสื้อผ้าออกจากแอดออนแล้ว (ชุดยังเก็บไว้)");
        window.AW.summaryToast(r.summary);
        await window.AW.poll();
      });
    };
    if (!list.length) {
      box.innerHTML = head + `<div class="emptylist">ตู้เสื้อผ้ายังว่าง — เลือก "ใส่ในโฟลเดอร์" เป็น <b>wardrobe/...</b> แล้วลากไฟล์มาวาง<br>
        <span class="muted">skin = สกิน HD (.png) · head = ของบนหัว · body = ชุด · back = ผ้าคลุม/ปีก (ลากโฟลเดอร์ Figura ได้) · extra = อื่น ๆ</span></div>`;
      bindUse();
      return;
    }
    let html = head, cur = null;
    for (const r of list) {
      if (r.cat !== cur) { cur = r.cat; html += `<div class="group-title">${esc(W.cats[cur] || cur)}</div>`; }
      html += `<div class="item${r.id === W.sel ? " sel" : ""}" data-wid="${esc(r.id)}" title="${esc(r.rel)}">
        <img src="/api/wd_icon?id=${encodeURIComponent(r.id)}&t=${st.summary ? st.summary.time : 0}" alt="" onerror="this.style.visibility='hidden'">
        <div><div class="nm">${esc(r.name)}${(r.owners || []).length ? ' <span title="ล็อกให้: ' + esc(r.owners.join(", ")) + '">🔒</span>' : ""}</div><div class="sub">${esc(r.cat_label)}</div></div>
        <span class="dot ${esc(r.status)}" title="${esc(statusText(r.status))}"></span></div>`;
    }
    box.innerHTML = html;
    box.querySelectorAll(".item").forEach((el) => el.addEventListener("click", () => select(el.dataset.wid)));
    bindUse();
  }

  window.AW.hooks.state.push(async (st, changed) => {
    if (W.lastBuild === null) setMode(W.mode);        // ตัวเลือกโฟลเดอร์อัปโหลดเพิ่งโหลดเสร็จ
    if (!changed && W.lastBuild !== null) return;
    W.lastBuild = st.summary ? st.summary.time : 0;
    renderList(st);
    if (W.sel) {
      if ((st.wardrobe || []).some((r) => r.id === W.sel)) await select(W.sel, true);
      else W.sel = null;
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
      `<p class="muted" style="font-size:12px">ในเกม: ใช้ไอเทม "ตู้เสื้อผ้า" หรือพิมพ์ <code>/${esc((window.AW.S.state || {}).namespace || "venom")}:wardrobe</code> แล้วเลือกชุด</p>`;
  }

  function renderSet(d) {
    const s = d.settings || {};
    const skin = isSkin(d);
    $("wd-set").innerHTML = `<div class="form">
        <label>ชื่อในเมนูตู้เสื้อผ้า (ไทยได้)<input id="wsName" maxlength="60" value="${esc(s.name)}"></label>
        <label class="chk"><input type="checkbox" id="wsEnabled" ${s.enabled !== false ? "checked" : ""}> ใส่ในตู้เสื้อผ้า</label>
        <label>🔒 ล็อกให้เฉพาะคน (ชื่อ Xbox — บรรทัดละคน หรือคั่นด้วย ,) <span class="muted">ว่าง = ทุกคนใส่ได้ / tag wd_admin เห็นทุกชุด</span>
          <textarea id="wsOwners" rows="2" placeholder="เช่น XxSHARKxXs">${esc((s.owners || []).join("\n"))}</textarea></label>
        ${skin ? `<label>แบบแขน<select id="wsModel">
            <option value="auto">อัตโนมัติ (ดูจากรูป)</option><option value="classic">แขนปกติ (Steve)</option><option value="slim">แขนเล็ก (Alex)</option></select></label>
          <label>ใส่แบบไหน<select id="wsMode">
            <option value="auto">อัตโนมัติ (วาดไม่ครบตัว = ใส่ทับสกินจริง)</option>
            <option value="full">เปลี่ยนสกินทั้งตัว</option>
            <option value="overlay">ใส่ทับสกินจริง</option></select></label>` : ""}
        <label>ย่อรูปที่ใหญ่กว่า (px) — ประหยัดแรม<select id="wsMax">
          ${[256, 512, 1024, 2048, 4096].map((v) => `<option value="${v}" ${v === s.max_texture ? "selected" : ""}>${v}</option>`).join("")}</select></label>
        ${skin ? "" : `<label>ฟิสิกส์ (ผ้า/ผม/หางแกว่ง)<select id="wsPhys">
            <option value="auto">อัตโนมัติ (Figura .lua / ชื่อ bone)</option><option value="off">ปิด</option></select></label>
          <label>แรงแกว่ง <span id="wsStrV" class="muted"></span><input type="range" id="wsStr" min="0" max="3" step="0.1" value="${s.physics_strength ?? 1}"></label>`}
      </div>
      <div class="btnrow"><button class="primary" id="wsSave">💾 บันทึก</button>
        <button id="wsCode">✎ แก้ใน VS Code</button><button id="wsFolder">📁 เปิดโฟลเดอร์</button>
        ${!skin && window.AW.bbButtons ? window.AW.bbButtons("wd", d.id, /\.bbmodel$/i.test(d.rel || "")) : ""}
        <button id="wsDel" class="danger" title="ลบชุดนี้ (สำรองไว้ก่อน ย้อนกลับได้ที่แท็บ Backup)">🗑 ลบชุดนี้</button></div>
      ${skin ? "" : moveToItemForm(d)}
      ${skin ? "" : window.AW.glowForm(!!s.glow_alpha)}
      ${skin ? "" : window.AW.motionForm(s, d.chain)}
      ${!skin && d.preview && d.preview.skin_bones ? window.AW.armorForm(s.follow_armor !== false) : ""}
      ${window.AW.hideForm(s.hide_parts || [])}
      ${d.smooth_ok ? window.AW.smoothForm(s.smooth_head || {}) : ""}`;
    window.AW.bindHideForm((hp) => api("/api/wd_save", { id: d.id, changes: { hide_parts: hp } }));
    if (!skin) window.AW.bindGlowForm((on) => api("/api/wd_save", { id: d.id, changes: { glow_alpha: on } }));
    if ($("afSave")) window.AW.bindArmorForm((on) => api("/api/wd_save", { id: d.id, changes: { follow_armor: on } }));
    if (!skin) window.AW.bindMotionForm((hair, blink) => api("/api/wd_save", { id: d.id, changes: { hair_physics: hair, blink } }),
      () => api("/api/inject_template", { kind: "wardrobe", id: d.id }));
    if (skin) { $("wsModel").value = s.model || "auto"; $("wsMode").value = s.mode || "auto"; }
    if (d.smooth_ok) window.AW.bindSmoothForm((sh) => api("/api/wd_save", { id: d.id, changes: { smooth_head: sh } }));
    $("wsDel").onclick = (e) => run(e.target, () => window.AW.deleteModel("wardrobe", d.id, d.name));
    if (!skin) {
      $("wsPhys").value = Array.isArray(s.physics) ? "auto" : (s.physics || "auto");
      const upd = () => { $("wsStrV").textContent = "x" + (+$("wsStr").value).toFixed(1); };
      $("wsStr").addEventListener("input", upd); upd();
    }
    $("wsSave").onclick = (e) => run(e.target, async () => {
      const all = { name: $("wsName").value, enabled: $("wsEnabled").checked, max_texture: +$("wsMax").value,
        owners: $("wsOwners").value };
      if (skin) { all.model = $("wsModel").value; all.mode = $("wsMode").value; }
      else { all.physics = $("wsPhys").value; all.physics_strength = +$("wsStr").value; }
      // ส่งเฉพาะช่องที่เปลี่ยนในเว็บ (ค่าที่แก้ใน VS Code ไม่โดนทับ)
      const was = { ...s, owners: (Array.isArray(s.owners) ? s.owners : []).join(", ") };
      const norm = (k, v) => (k === "owners" ? String(v || "").split(/[,\n]/).map((x) => x.trim()).filter(Boolean).join(", ") : JSON.stringify(v));
      const ch = {};
      for (const [k, v] of Object.entries(all)) if (norm(k, v) !== norm(k, was[k])) ch[k] = v;
      if (!Object.keys(ch).length) { toast("ไม่มีอะไรเปลี่ยน"); return; }
      const r = await api("/api/wd_save", { id: d.id, changes: ch });
      window.AW.summaryToast(r.summary);
      await window.AW.poll();
    });
    $("wsCode").onclick = (e) => run(e.target, () => api("/api/open", { target: "wd_item", id: d.id }));
    $("wsFolder").onclick = (e) => run(e.target, () => api("/api/open", { target: "wd_folder", id: d.id }));
    if (window.AW.bindBB) window.AW.bindBB();
    if ($("btnMvItem")) $("btnMvItem").onclick = (e) => run(e.target, async () => {
      const target = $("mvTarget").value;
      if (!confirm(`ย้าย "${d.name}" จากตู้เสื้อผ้าไปเป็นไอเทม (${target})?\nย้ายกลับเข้าตู้ได้ทีหลัง (ค่าชุดเดิมเก็บไว้)`)) return;
      const r = await api("/api/move_to_item", { id: d.id, target });
      toast(`ย้ายไปเป็นไอเทมแล้ว: ${r.folder}`);
      document.querySelector('#modeTabs button[data-m="items"]').click();
      await window.AW.poll();
    });
  }

  // (V3) ย้ายชุดในตู้ไปเป็นไอเทม (ใส่ช่องเกราะ / กดแล้วใส่เลย / อาวุธ)
  function moveToItemForm(d) {
    const st = window.AW.S.state || {};
    const targets = (st.upload_targets || []).filter((t) => !t.startsWith("wardrobe/"));
    const def = ((st.move_defaults || {}).cat_to_target || {})[d.cat] || "hat";
    return `<div class="btnrow move-row"><span class="muted">ย้ายไปเป็นไอเทม ชนิด</span>
      <select id="mvTarget">${targets.map((t) => `<option value="${esc(t)}" ${t === def ? "selected" : ""}>${esc(t)}</option>`).join("")}</select>
      <button id="btnMvItem" title="ย้ายชุดนี้ไปเป็นไอเทม — ใส่ช่องเกราะ หรือตั้งเป็น 'กดแล้วใส่เลย' ได้ (ย้ายกลับได้)">🗡 ย้ายไปเป็นไอเทม</button></div>`;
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
  const E = { img: null, glow: null, regions: [], src: [0, 0, 1, 1], drag: null, face: false };
  function renderEyes(d) {
    const e = (d.settings && d.settings.eyes) || {};
    const skin = isSkin(d);
    E.regions = (d.preview && d.preview.regions && d.preview.regions.length ? d.preview.regions : (e.regions || [])).map((r) => r.slice());
    // สกิน / หัวโมเดลที่ใช้ผังสกิน (กรอบตาอยู่บนหน้า x,y 8-16) -> ซูมที่หน้า
    const inFace = (r) => r[0] >= 8 / 64 - 1e-4 && r[0] + r[2] <= 16 / 64 + 1e-4 && r[1] >= 8 / 64 - 1e-4 && r[1] + r[3] <= 16 / 64 + 1e-4;
    E.face = skin || (E.regions.length > 0 && E.regions.every(inFace));
    E.src = E.face ? [8 / 64, 8 / 64, 8 / 64, 8 / 64] : [0, 0, 1, 1];
    const eyeMsgs = (d.report || []).filter((x) => /ตาเรืองแสง|ตากระพริบ/.test(x.msg));
    const regions0 = JSON.stringify(E.regions);           // ไว้ดูว่าผู้ใช้แก้กรอบตาในเว็บไหม
    $("wd-eyes").innerHTML = `
      <p class="muted" style="font-size:12px;margin-top:0">${skin ? "รูปหน้าของสกิน" : "รูปของโมเดล"} — <b>ลากเป็นกรอบ</b>ครอบตาแต่ละข้าง · คลิกกรอบเพื่อลบ</p>
      <canvas id="eyeCanvas" width="320" height="320" class="eye-canvas"></canvas>
      <div class="btnrow">
        <button id="eyBot">🤖 บอทหาตาให้</button>
        <button id="eyClear">ล้างกรอบ</button>
        <span class="muted" id="eyCount"></span>
      </div>
      <label class="chk"><input type="checkbox" id="eyIris" checked> แสดง<b style="color:#00c8e6">ตาดำ</b>ที่บอทเลือก (สีฟ้า = จุดที่จะลบด้วยยางลบ/เรืองแสง)</label>
      ${eyeMsgs.map((x) => `<p class="muted" style="font-size:12px;margin:4px 0;${x.level === "warn" ? "color:var(--warn)" : ""}">${esc(x.msg)}</p>`).join("")}
      <div class="form">
        <label class="chk"><input type="checkbox" id="eyGlow" ${e.glow ? "checked" : ""}> ✨ ตาเรืองแสง (เห็นชัดในที่มืด)</label>
        ${d.cat === "skin"
          ? `<label>ความสว่าง <span class="muted" id="eyGlowV"></span><input type="range" id="eyGlowS" min="0" max="100" value="${e.glow_strength ?? 70}"></label>`
          : `<label>ระดับเรืองแสง (เหมือนยางลบ opacity ตรงตา) <b id="eyGlowV"></b>
              <span class="muted">ยิ่งมากยิ่งสว่าง · สูงสุด 150 (เกินนี้ตาจางเกิน) · วัสดุ emissive ให้เอง</span>
              <input type="range" id="eyGlowS" min="20" max="150" step="5" value="${Math.min(150, e.glow_level ?? 140)}"></label>`}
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
    E.glow = new Image();                                  // ตาดำที่บอทเลือก (ไม่มี = 404 ก็ไม่เป็นไร)
    E.glow.onload = drawEyes;
    E.glow.src = `/api/wd_tex?id=${encodeURIComponent(d.id)}&kind=glow&t=${W.lastBuild || 0}`;
    $("eyIris").addEventListener("change", drawEyes);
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
      const eyes = { regions: E.regions, glow: $("eyGlow").checked,
        ...(d.cat === "skin" ? { glow_strength: +$("eyGlowS").value } : { glow_level: Math.min(150, +$("eyGlowS").value) }),
        blink: $("eyBlink").checked, blink_every: +$("eyEvery").value || 4, blink_time: +$("eyTime").value || 0.15 };
      if ((eyes.glow || eyes.blink) && !eyes.regions.length) { toast("ลากกรอบตาก่อน (หรือกดบอทหาตา)", true); return; }
      // ส่งเฉพาะค่าที่เปลี่ยนในเว็บ — ค่าที่แก้ใน VS Code (ไฟล์ตั้งค่า) ไม่โดนทับ (ผู้ใช้: แก้ใน VS Code แล้วโดนทับ)
      const DEF = { glow: false, glow_level: 140, glow_strength: 70, blink: false, blink_every: 4, blink_time: 0.15 };
      const ch = {};
      for (const [k, v] of Object.entries(eyes)) {
        if (k === "regions") { if (JSON.stringify(v) !== regions0) ch.regions = v; continue; }
        if (JSON.stringify(v) !== JSON.stringify(e[k] ?? DEF[k])) ch[k] = v;
      }
      if (!Object.keys(ch).length) { toast("ไม่มีอะไรเปลี่ยน"); return; }
      const r = await api("/api/wd_save", { id: d.id, changes: { eyes: ch } });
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
    if (W.data && E.face) {            // ชั้นหมวกทับหน้า (ให้เห็นเหมือนในเกม)
      c.drawImage(E.img, sx + W2 * 0.5, sy, sw, sh, 0, 0, cv.width, cv.height);
    }
    if (E.glow && E.glow.complete && E.glow.naturalWidth && $("eyIris") && $("eyIris").checked) {
      const off = document.createElement("canvas");
      off.width = cv.width; off.height = cv.height;
      const o = off.getContext("2d");
      o.imageSmoothingEnabled = false;
      o.drawImage(E.glow, sx, sy, sw, sh, 0, 0, cv.width, cv.height);
      if (E.face) o.drawImage(E.glow, sx + W2 * 0.5, sy, sw, sh, 0, 0, cv.width, cv.height);
      o.globalCompositeOperation = "source-in";
      o.fillStyle = "#00e5ff";
      o.fillRect(0, 0, off.width, off.height);
      c.globalAlpha = 0.7;
      c.drawImage(off, 0, 0);
      c.globalAlpha = 1;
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
})();
