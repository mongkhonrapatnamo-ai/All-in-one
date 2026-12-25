/* chest_ui.js — 🍒 ช่องโมเดลอก (แยกจากไอเทม/ตู้เสื้อผ้า) ด้านบนซ้ายของเว็บ
 * ================================================================
 *  ใส่โมเดลอกที่นี่ที่เดียว -> ไอเทมทุกช่อง + ชุดในตู้ทุกหมวด + เกราะ + สกิน (64 ถึง 4096) ฟิกตามอกเอง (app/chestfit.py)
 *  [1] การ์ดด้านบนซ้าย: ตู้ที่เปิดอยู่ / สถานะ / ลากไฟล์มาวาง / 👁 ดูบนหุ่น 3D / ⚙ ตั้งค่า + ผลตรวจ / 🗑 เอาออก (สำรองไว้ก่อน)
 *      ไฟล์ที่ไม่เหมือนโมเดลอก (โบว์/สร้อย/ผม — ผู้ใช้เคยใส่ผิดช่อง 18 พ.ย. 2026) = ยังไม่ใช้ + ปุ่ม ➡ ย้ายไปเป็นชิ้นปกติ
 *  [2] ฟอร์ม "🍒 ฟิกกับโมเดลอก" ของแต่ละชิ้น (ค่าไอเทม / ตั้งค่าชุดในตู้): auto / wrap / own / off
 *  19 พ.ย. 2026: ใส่อกได้หลายแบบ (สูงสุด 8) — ในเกมเลือก/ปิดอกที่ตู้เสื้อผ้า หมวด "อก" · เว็บตั้งอกตอนเข้าเกม (⭐ / ไม่ใส่อก)
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const { api, toast, run, esc, viewer } = window.AW;
  const S = window.AW.S;
  const C = { data: null, lastBuild: null, shown: false };
  const LV = { error: ["error", "พัง"], warn: ["warn", "เตือน"], fix: ["fix", "แก้ให้แล้ว"], info: ["info", "ข้อมูล"] };
  const STATUS = {
    none: ["ยังไม่ใส่", ""], pending: ["รอสร้างแอดออน", "warn"], ok: ["ใช้งานอยู่", "ok"],
    warn: ["ใช้งานอยู่ (มีข้อเตือน)", "warn"], error: ["อ่านไม่ได้", "err"], disabled: ["ปิดไว้", ""],
    rejected: ["ไม่ใช่โมเดลอก — ยังไม่ใช้", "err"],
  };
  const active = () => !!C.data && (C.data.status === "ok" || C.data.status === "warn");
  // ปลายทางตอนย้ายไฟล์ที่ใส่ผิดช่อง = โฟลเดอร์ที่เลือกในช่อง "ใส่ในโฟลเดอร์" (เพิ่มโมเดลใหม่)
  //   ถ้าเลือกหมวดสกิน HD อยู่ (ของประดับใส่หมวดนี้ไม่ได้) -> ใช้หมวดชนิด "ชุด" ของตู้เสื้อผ้าแทน
  const upTarget = () => {
    const sel = ($("upFolder") && $("upFolder").value) || "hat";
    const cats = (S.state && S.state.wardrobe_cat_list) || [];
    const skin = cats.find((c) => c.type === "skin");
    if (skin && sel === "wardrobe/" + skin.folder) {
      const b = cats.find((c) => c.type === "body") || cats.find((c) => c.type === "extra");
      return b ? "wardrobe/" + b.folder : "hat";
    }
    return sel;
  };

  // ─────────────────────────────────────────────────────────────
  // [1] การ์ดด้านบนซ้าย
  // ─────────────────────────────────────────────────────────────
  async function refresh() {
    try { C.data = await api("/api/chest"); } catch (e) { return; }
    render();
    // อกติดหุ่นไว้ตลอด (ตอนไม่ได้เลือกชิ้น / ชิ้นที่เลือกใช้ไม่ได้) — ใช้เฉพาะไฟล์ที่ผ่านการตรวจว่าเป็นอก
    const useBase = C.data.preview && (C.data.status === "ok" || C.data.status === "warn");
    try { await viewer.setBaseChest(useBase ? C.data.preview : null, useBase ? C.data.preview_tex : null); } catch (e) { /* จอ 3D ยังไม่พร้อม */ }
    // ยังไม่ได้เลือกไอเทม/ชุดไหน -> โชว์โมเดลอกบนหุ่นให้เลย (ไม่งั้นจอว่าง ผู้ใช้นึกว่าโมเดลไม่ขึ้น)
    if (C.data.preview && !S.sel && !S.wdCurrent && !C.shown) await show(true);
  }

  function projectLine(d) {
    // ตู้ที่เปิดอยู่ + ตู้อื่นที่มีชิ้นอยู่ (กดสลับได้เลย) — ผู้ใช้หาชิ้นทดสอบไม่เจอเพราะอยู่อีกตู้
    if (!d.projects || !d.projects.length) return "";
    const cur = d.projects.find((p) => p.id === d.project.id) || { name: d.project.name, models: 0 };
    const others = d.projects.filter((p) => p.id !== d.project.id && p.models > 0);
    const btns = others.map((p) => `<button class="chest-goto${p.id === "chest_test" ? " primary" : ""}" data-pid="${esc(p.id)}"
        title="สลับไปตู้นี้ (โปรแกรมเริ่มใหม่ 1-2 วินาที)">${p.id === "chest_test" ? "🧪 " : ""}เปิดตู้ ${esc(p.name)} (${p.models} ชิ้น)</button>`).join("");
    return `<div class="chest-proj">ตู้ที่เปิดอยู่: <b>${esc(cur.name)}</b> · มีโมเดล ${cur.models} ชิ้น
      ${btns ? `<div class="chest-goto-row">${btns}</div>` : ""}</div>`;
  }

  // รายการอกทุกแบบในช่อง (👁 ดู / ⭐ ใส่ตอนเข้าเกม / 🗑 เอาออก) + อกตอนเข้าเกม
  function chestList(d) {
    const list = d.chests || [];
    if (!list.length) return "";
    const good = list.filter((c) => c.status === "ok" || c.status === "warn");
    const off = ["off", ""].includes((d.settings || {}).default_chest || "");
    const rows = list.map((c) => {
      const [lb, cl] = STATUS[c.status] || [c.status, ""];
      const ok = c.status === "ok" || c.status === "warn";
      return `<div class="chest-row">
        <span class="chest-name" title="${esc(c.file)}">${c.default ? "⭐ " : ""}${esc(c.file)}</span>
        <span class="badge chest-badge ${cl}">${esc(lb)}</span>
        <button data-cv="${esc(c.file)}" title="ดูอกแบบนี้บนหุ่น 3D">👁</button>
        ${ok && !c.default ? `<button data-cd="${esc(c.file)}" title="ใส่อกแบบนี้ตอนเข้าเกม">⭐</button>` : ""}
        <button class="danger" data-cx="${esc(c.file)}" title="เอาอกแบบนี้ออก (สำรองไว้ก่อน ย้อนกลับได้)">🗑</button>
      </div>`;
    }).join("");
    const start = good.length ? `<label class="chest-start">ตอนเข้าเกม
        <select id="chestStart">${good.map((c) => `<option value="${esc(c.file)}" ${!off && c.default ? "selected" : ""}>ใส่ ${esc(c.file)}</option>`).join("")}
          <option value="off" ${off ? "selected" : ""}>ไม่ใส่อก (ใส่เองจากตู้เสื้อผ้า/ไอเทม — แนะนำ)</option></select></label>` : "";
    return `<div class="chest-list">${rows}${start}
      <div class="muted chest-ingame">ในเกม ใส่อกได้ 2 ทาง: ตู้เสื้อผ้า › หมวด <b>อก (โมเดลอก)</b> หรือใส่ไอเทม <b>"อก ${esc(list[0] ? list[0].file.replace(/\.[^.]+$/, "") : "...")}"</b> ที่ช่องเสื้อ ·
        accessories ฟิตตามอกเฉพาะตอนใส่อกอยู่</div></div>`;
  }
  function bindChestList(d) {
    document.querySelectorAll("[data-cv]").forEach((b) => b.addEventListener("click", (e) => run(e.target, () => show(false, b.dataset.cv))));
    document.querySelectorAll("[data-cd]").forEach((b) => b.addEventListener("click", (e) => run(e.target, () => setStart(b.dataset.cd))));
    document.querySelectorAll("[data-cx]").forEach((b) => b.addEventListener("click", (e) => run(e.target, () => removeChest(b.dataset.cx))));
    if ($("chestStart")) $("chestStart").addEventListener("change", (e) => run(null, () => setStart(e.target.value)));
  }
  async function setStart(file) {
    const r = await api("/api/chest_set", { values: { default_chest: file } });
    window.AW.summaryToast(r.summary);
    toast(file === "off" ? "ตอนเข้าเกมไม่ใส่อก — ใส่เองที่ตู้เสื้อผ้า หมวด อก หรือไอเทม \"อก ...\"" : `ตอนเข้าเกมใส่อก ${file} — เปลี่ยน/ปิดได้ที่ตู้เสื้อผ้า หมวด อก`);
    await window.AW.poll();
    C.shown = false;
    await refresh();
  }
  async function removeChest(file) {
    if (!confirm(`เอาอก ${file} ออกจากช่องโมเดลอก?\n\nไฟล์ถูกสำรองไว้ก่อน — ย้อนกลับได้ที่ Backup`)) return;
    const r = await api("/api/chest_delete", { file });
    window.AW.summaryToast(r.summary);
    await window.AW.poll();
    C.shown = false;
    await refresh();
  }

  function render() {
    const d = C.data;
    if (!d) return;
    const [label, cls] = STATUS[d.status] || [d.status, ""];
    $("chestBadge").textContent = label;
    $("chestBadge").className = "badge chest-badge " + cls;
    const rejected = d.status === "rejected";
    $("chestFile").innerHTML = projectLine(d) + (d.file
      ? `ไฟล์ในช่องนี้: <code>${esc(d.file)}</code>` + (d.summary && !rejected ? ` · อกนูนสูงสุด ${esc(d.summary.max_depth)} หน่วย` : "")
      : "ยังไม่มีโมเดลอก — ชุด/accessories ทำงานแบบเดิม")
      + chestList(d)
      + (rejected ? `<div class="chest-reject">⚠ ไฟล์นี้ไม่เหมือนโมเดลอก: ${esc((d.not_chest || []).join(" · "))}<br>
          ช่องนี้ใส่ได้เฉพาะ <b>โมเดลอก</b> — โบว์ / สร้อย / ชุด / ผม ให้ใส่ที่ <b>"เพิ่มโมเดลใหม่"</b> ด้านล่าง
          <div class="btnrow"><button class="primary" id="chestMove">➡ ย้ายไปเป็นชิ้นปกติ (โฟลเดอร์ ${esc(upTarget())})</button>
          <button id="chestForce" title="ยืนยันว่าไฟล์นี้คือโมเดลอกจริง ๆ">ใช้เป็นโมเดลอกอยู่ดี</button></div></div>` : "");
    $("chestView").disabled = !d.preview;
    $("chestDel").disabled = !(d.files && d.files.length);
    bindChestList(d);
    document.querySelectorAll(".chest-goto").forEach((b) => b.addEventListener("click", () => {
      if (window.AW_PROJECTS) window.AW_PROJECTS.switchTo(b.dataset.pid);
    }));
    if (rejected) {
      $("chestMove").onclick = (e) => run(e.target, () => moveOut());
      $("chestForce").onclick = (e) => run(e.target, async () => {
        if (!confirm(`ใช้ ${d.file} เป็นโมเดลอก?\n\nตัวตรวจบอกว่าไม่เหมือนอก: ${(d.not_chest || []).join(" · ")}\nถ้าเป็นเครื่องประดับ ในเกมจะถูกวาดเป็น "อก" สีผิว`)) return;
        const prev = ((d.settings || {}).force_file || "").split("|").filter(Boolean);
        const r = await api("/api/chest_set", { values: { force_file: [...new Set([...prev, d.file])].join("|") } });
        window.AW.summaryToast(r.summary);
        await window.AW.poll();
        await refresh();
      });
    }
    const s = d.settings || {};
    const ck = (id, on) => `<input type="checkbox" id="${id}" ${on ? "checked" : ""}>`;
    $("chestForm").innerHTML = `<div class="smooth-form">
        <label class="chk">${ck("ckOn", s.enabled !== false)} เปิดใช้ช่องโมเดลอก</label>
        <label>ลายของอก<select id="ckTex">
          <option value="skin">สกินที่ใส่อยู่ (แนะนำ — ตามสกินจริง/สกิน HD/ชุด/เกราะ)</option>
          <option value="own">รูปที่ฝังในไฟล์ .bbmodel ของโมเดลอก</option></select></label>
        <label class="chk" title="ชิ้นที่มีรูปของไอเทมทุกช่อง + ชุดในตู้ทุกหมวด ที่อยู่ตรงหน้าอก จะถูกดันออกไปอยู่บนผิวอก (ไฟล์ Blockbench ไม่ถูกแก้)">${ck("ckWrap", s.wrap !== false)} ดัน accessories / ชุด / เกราะในแอดออนนี้ ให้อยู่บนผิวอก (ไม่โดนอกทับ)</label>
        <label class="chk" title="ใส่เกราะของเกม (หนัง โซ่ เหล็ก ทอง เพชร เนเธอไรต์ ทองแดง) หรือชุดแบบสกิน -> อกเปลี่ยนเป็นลายนั้น">${ck("ckArmor", s.follow_armor !== false)} 🛡 ใส่เกราะ/ชุดแบบสกินทับ → อกเป็นลายเกราะ/ชุด</label>
        <label class="chk" title="ใส่ชิ้นที่มีอกในตัวอยู่แล้ว (เช่นชุด V3 ที่มีหน้าอก mesh) -> ไม่วาดโมเดลอกซ้อนอีกชั้น">${ck("ckOwn", s.hide_with_own_chest !== false)} ใส่ชิ้นที่มีอกของตัวเอง → ซ่อนโมเดลอกนี้</label>
        <label class="chk" title="อกที่วาดกว้างกว่าลำตัว (เกิน ±4) จะถูกย่อแนวกว้างเท่ากันทั้งชิ้นให้พอดีตัว — รูปทรงเดิม แค่แคบลง ไฟล์ Blockbench ไม่ถูกแก้">${ck("ckWidth", s.fit_width !== false)} 📏 อกไม่กว้างเกินตัว (ไม่ทับแขน)</label>
        <label class="chk">${ck("ckFit", s.fit_body !== false)} 🧩 ดึงส่วนที่ทะลุไหล่/หลังกลับเข้าตัว + ลายต่อกับตัวเนียน</label>
        <label>ระยะเว้นจากผิวอก <span class="muted">(กันภาพกระพริบ — 0.1 แนะนำ)</span>
          <input type="number" id="ckGap" min="0" max="2" step="0.05" value="${esc(s.gap ?? 0.1)}"></label>
        <label>ตอนเป็นลายเกราะ ดันอกออก <span class="muted">(เกราะของเกมพองออก 1)</span>
          <input type="number" id="ckPuff" min="0" max="2" step="0.25" value="${esc(s.armor_puff ?? 1)}"></label>
        <label class="chk" title="สกินจากตัวสร้างตัวละคร (Character Creator) และสกิน Marketplace: เกมไม่ส่งลายสกินให้โมเดลของแอดออน อกจะล่องหน">${ck("ckPersona", s.persona_fallback !== false)}
          🧍 สกิน Character Creator / Marketplace → อกใช้ "สกินของฉัน" ที่อัปโหลด (🧍 สกินหุ่น) หรือสีนี้</label>
        <label>สีอก (ตอนใช้สกิน Character Creator และยังไม่ได้อัปโหลดสกินของฉัน)
          <input type="color" id="ckPColor" value="${esc(s.persona_color || "#c99d84")}"></label>
        <div class="btnrow"><button class="primary" id="ckSave">💾 บันทึก</button></div>
      </div>`;
    $("ckTex").value = s.texture === "own" ? "own" : "skin";
    const order = ["error", "warn", "fix", "info"];
    const rep = [...(d.report || [])].sort((a, b) => order.indexOf(a.level) - order.indexOf(b.level));
    $("chestReport").innerHTML = rep.map((r) => `<div class="rep"><span class="lv ${(LV[r.level] || LV.info)[0]}">${(LV[r.level] || LV.info)[1]}</span><span>${esc(r.msg)}</span></div>`).join("");
    $("ckSave").onclick = (e) => run(e.target, async () => {
      const values = {
        enabled: $("ckOn").checked, wrap: $("ckWrap").checked, follow_armor: $("ckArmor").checked,
        hide_with_own_chest: $("ckOwn").checked, fit_body: $("ckFit").checked, texture: $("ckTex").value,
        fit_width: $("ckWidth").checked,
        gap: Math.min(2, Math.max(0, +$("ckGap").value || 0)), armor_puff: Math.min(2, Math.max(0, +$("ckPuff").value || 0)),
        persona_fallback: $("ckPersona").checked, persona_color: $("ckPColor").value,
      };
      const r = await api("/api/chest_set", { values });
      window.AW.summaryToast(r.summary);
      await window.AW.poll();
      C.shown = false;
      await refresh();
    });
  }

  // ไฟล์ที่ใส่ผิดช่อง -> ย้ายไปเป็นชิ้นปกติ (โฟลเดอร์ที่เลือกในช่อง "ใส่ในโฟลเดอร์" ใต้ เพิ่มโมเดลใหม่) — สำรองไว้ก่อน
  async function moveOut(file) {
    file = file || C.data.file;
    const folder = upTarget();
    if (!confirm(`ย้าย ${file} ออกจากช่องโมเดลอก ไปเป็นชิ้นปกติในโฟลเดอร์ "${folder}"?\n\n(เปลี่ยนโฟลเดอร์ได้ที่ช่อง "ใส่ในโฟลเดอร์" ใต้ เพิ่มโมเดลใหม่ — ไฟล์สำรองไว้ก่อน)`)) return;
    const r = await api("/api/chest_move", { folder, file });
    toast(`ย้ายแล้ว: ${r.moved} — เลือกในรายการทางซ้ายเพื่อดู`);
    await window.AW.poll();
    C.shown = false;
    await refresh();
  }

  // ลากไฟล์มาวาง / คลิกเลือกไฟล์ — ไฟล์ใหม่แทนไฟล์เดิม (ไฟล์เดิมสำรองไว้ในแท็บ Backup)
  const drop = $("chestDrop"), input = $("chestInput");
  if (window.matchMedia && window.matchMedia("(pointer: coarse)").matches) input.removeAttribute("accept");  // iPhone ไม่รู้จัก .bbmodel
  const readFile = (f) => new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = rej; r.readAsDataURL(f); });
  async function upload(files) {
    const list = [...files].filter((f) => /\.(bbmodel|json)$/i.test(f.name));
    if (list.length !== 1) { toast("ช่องโมเดลอกรับทีละ 1 ไฟล์ (.bbmodel หรือ .geo.json)", true); return; }
    const f = list[0];
    const have = (C.data && C.data.chests) || [];
    if (have.some((c) => c.file === f.name) && !confirm(`มีอก ${f.name} อยู่แล้ว — ใส่ไฟล์ใหม่แทน?\n\nไฟล์เดิมถูกสำรองไว้ — ย้อนกลับได้ที่ Backup`)) return;
    toast(`กำลังใส่โมเดลอก ${f.name}...`);
    await run(null, async () => {
      await api("/api/upload", { folder: C.data ? C.data.folder || "chest_model" : "chest_model",
        files: [{ name: f.name, path: f.name, data: await readFile(f) }] });
      await window.AW.poll();
      C.shown = false;
      await refresh();
      const me = ((C.data && C.data.chests) || []).find((c) => c.file === f.name);
      if (me && me.status === "rejected") {
        // ใส่ผิดช่อง (เช่นโบว์/สร้อย) -> ถามทันทีว่าจะย้ายไปเป็นชิ้นปกติไหม
        await show(true, f.name);
        if (confirm(`${f.name} ไม่เหมือนโมเดลอก (${(me.not_chest || []).join(" · ")})\n\nช่อง 🍒 ใส่ได้เฉพาะโมเดลอก — โบว์/สร้อย/ชุด/ผม ต้องใส่ที่ "เพิ่มโมเดลใหม่"\n\nกด ตกลง = ย้ายไปเป็นชิ้นปกติในโฟลเดอร์ "${upTarget()}" ให้เลย\nกด ยกเลิก = เก็บไว้ในช่องนี้ (ยังไม่ใช้)`)) await moveOut(f.name);
        return;
      }
      const n = ((C.data && C.data.chests) || []).length;
      toast(n > 1 ? `เพิ่มอก ${f.name} แล้ว (มี ${n} แบบ) — ในเกมเลือกที่ตู้เสื้อผ้า หมวด อก · ⭐ = ใส่ตอนเข้าเกม`
        : `ใส่โมเดลอกแล้ว: ${f.name} — ทุกชิ้นฟิกตามอกนี้แล้ว`);
      await show(true, f.name);
    });
  }
  drop.addEventListener("click", () => input.click());
  drop.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } });
  drop.addEventListener("dragover", (e) => { e.preventDefault(); e.stopPropagation(); drop.classList.add("over"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("over"));
  drop.addEventListener("drop", (e) => { e.preventDefault(); e.stopPropagation(); drop.classList.remove("over"); upload(e.dataTransfer.files); });
  input.addEventListener("change", (e) => { upload(e.target.files); e.target.value = ""; });

  // 👁 ดูโมเดลอกบนหุ่น — ลายสกิน = สีชมพู (ในเกมเป็นลายสกิน/ชุด/เกราะที่ใส่อยู่) / ลายของโมเดล = รูปจริง
  async function show(quiet, file) {
    let d = C.data;
    if (file && d && file !== d.file) {
      try { d = await api("/api/chest?file=" + encodeURIComponent(file)); } catch (e) { toast(e.message, true); return; }
    }
    if (!d || !d.preview) return;
    C.shown = true;
    await viewer.loadItem({ preview: { bones: [], texture_width: 64, texture_height: 64, texture: false, animations: {},
      anim_modes: {}, hide_parts: [], chest_mesh: d.preview, chest_tex: d.preview_tex || null } }, null, false);
    viewer.setAnimation("");
    $("animSel").innerHTML = "";
    $("emptyView").classList.add("hidden");
    if (!quiet) {
      toast(d.status === "rejected" ? `${d.file}: ไฟล์นี้ไม่เหมือนอก (ยังไม่ใช้)`
        : d.preview_tex ? `🍒 ${d.file} (ลายจากรูปในไฟล์)`
        : viewer.previewSkin ? "🍒 โมเดลอก ใช้ลาย 🧍 สกินหุ่นที่เลือก (ในเกมเป็นลายสกินที่ใส่อยู่ / สกิน HD ในตู้)"
        : "🍒 สีชมพู = โมเดลอก · เลือก 🧍 สกินหุ่น ด้านบนเพื่อดูเป็นลายสกิน (ในเกมเป็นลายสกินที่ใส่อยู่)");
    }
  }
  $("chestView").addEventListener("click", (e) => run(e.target, () => show()));
  $("chestDel").addEventListener("click", (e) => run(e.target, async () => {
    const many = ((C.data && C.data.chests) || []).length > 1;
    if (!confirm(many ? "เอาอกทุกแบบออกจากช่องโมเดลอก?\n\n(ลบทีละแบบ: กด 🗑 ท้ายชื่อแบบนั้น)\nไฟล์ถูกสำรองไว้ก่อน — ย้อนกลับได้ที่ Backup"
      : "เอาไฟล์ออกจากช่องโมเดลอก?\n\nไฟล์ถูกสำรองไว้ก่อน — ย้อนกลับได้ที่แท็บ Backup\nชุด/accessories จะกลับไปทำงานแบบเดิม (ไม่ดันตามอก)")) return;
    const r = await api("/api/chest_delete", {});
    window.AW.summaryToast(r.summary);
    await window.AW.poll();
    await refresh();
  }));

  window.AW.hooks.state.push(async (st, changed) => {
    if (!changed && C.lastBuild !== null) return;
    C.lastBuild = st.summary ? st.summary.time : 0;
    await refresh();
  });

  // ─────────────────────────────────────────────────────────────
  // [2] ฟอร์มของแต่ละชิ้น (ค่าไอเทม / ตั้งค่าชุดในตู้)
  // ─────────────────────────────────────────────────────────────
  function fitForm(mode, info) {
    const st = info || {};
    const t = st.stat || {};
    const now = !active() ? "ยังไม่ได้ใส่โมเดลอก (ช่อง 🍒 ด้านบนซ้าย) — ตั้งไว้ก่อนได้"
      : st.mode === "own" ? "ตอนนี้: ชิ้นนี้มีอกของตัวเอง → ไม่ดัน และซ่อนโมเดลอกตอนใส่"
      : st.mode === "wrap" ? ((t.cubes || t.points || t.moved || t.rigid || t.hair)
        ? "ตอนนี้: " + [t.rigid ? `ดันทั้งชิ้นไม่ยืด ${t.rigid}` : "", (t.cubes || t.points || t.moved) ? "งอตามอก" : "", t.hair ? `ผมวางบนอก ${t.hair}` : ""].filter(Boolean).join(" · ")
        : "ตอนนี้: ไม่มีชิ้นไหนอยู่ตรงหน้าอก")
      : st.mode === "off" ? "ตอนนี้: ไม่ยุ่งกับอก" : st.mode === "skin" ? "ตอนนี้: โมเดลอกใช้ลายสกินนี้" : "";
    return `<div class="smooth-form"><b>🍒 ฟิกกับโมเดลอก</b>
      <label><select id="cfMode">
        <option value="auto">อัตโนมัติ (แนะนำ) — ชิ้นเล็ก (โบว์/จี้) ดันทั้งชิ้นไม่ยืด · เสื้อ/สร้อยอ้อมคอ งอตามอก · ผมวางบนอก</option>
        <option value="rigid">ดันทั้งชิ้น (ไม่ยืด) — รูปทรงเดิมเป๊ะ เลื่อนไปข้างหน้าจนพ้นอก</option>
        <option value="wrap">ดันแบบงอตามอก (ทุกชิ้น)</option>
        <option value="own">ชิ้นนี้มีอกของตัวเอง (ไม่ดัน + ซ่อนโมเดลอกตอนใส่)</option>
        <option value="off">ไม่ยุ่งกับอก</option></select></label>
      <div class="muted" style="font-size:12px">${esc(now)} · ปรับตอนสร้างแอดออน ไฟล์ Blockbench ไม่ถูกแก้</div>
      <div class="btnrow"><button class="primary" id="cfSave">💾 บันทึก</button></div></div>`;
  }
  function bindFitForm(save, mode) {
    if (!$("cfSave")) return;
    $("cfMode").value = mode || "auto";
    $("cfSave").onclick = (e) => run(e.target, async () => {
      const r = await save($("cfMode").value);
      window.AW.summaryToast(r.summary);
      await window.AW.poll();
    });
  }
  // 🧣 ส่วนที่ห้อยจากหัวลงมาบนตัว (ผ้าพันคอ/ริบบิ้นยาว ใน group หัว): ตามตัว / ตามหัว — ผู้ใช้ 19 พ.ย. 2026
  function neckForm(mode, info) {
    const n = info || {};
    if (!(n.hanging || []).length) return "";
    const moved = n.moved || [];
    return `<div class="smooth-form"><b>🧣 ส่วนที่ห้อยจากหัวลงมาบนตัว</b>
      <div class="muted" style="font-size:12px">ใน group หัว: ${esc(n.hanging.join(", "))}</div>
      <label><select id="nkMode">
        <option value="auto">อัตโนมัติ (แนะนำ) — ผ้าพันคอ/ริบบิ้น/สร้อย/ปกเสื้อ ตามตัว · ผมตามหัว</option>
        <option value="body">ตามตัวทุกชิ้น (หันหัวแล้วไม่แกว่งตาม)</option>
        <option value="head">ตามหัวทุกชิ้น (แบบเดิม)</option></select></label>
      <div class="muted" style="font-size:12px">ตอนนี้: ${moved.length ? "ตามตัว — " + esc(moved.join(", ")) : "ตามหัวทั้งหมด"} · ทำตอนสร้างแอดออน ไฟล์ Blockbench ไม่ถูกแก้</div>
      <div class="btnrow"><button class="primary" id="nkSave">💾 บันทึก</button></div></div>`;
  }
  function bindNeckForm(save, mode) {
    if (!$("nkSave")) return;
    $("nkMode").value = mode || "auto";
    $("nkSave").onclick = (e) => run(e.target, async () => {
      const r = await save($("nkMode").value);
      window.AW.summaryToast(r.summary);
      await window.AW.poll();
    });
  }
  // 🛡 ซ่อนเมื่อใส่เกราะ (accessories อยู่ข้างในเกราะ) — ผู้ใช้ 19 พ.ย. 2026
  function armorHideForm(mode, info) {
    const hidden = (info || {}).hidden || [];
    return `<div class="smooth-form"><b>🛡 ซ่อนเมื่อใส่เกราะ</b>
      <label><select id="ahMode">
        <option value="auto">อัตโนมัติ (แนะนำ) — ของประดับอยู่ข้างในเกราะ · ผม/ผ้าคลุม/ปีก/หาง ยังเห็น</option>
        <option value="hide">ซ่อนทุกส่วนที่เกราะทับ</option>
        <option value="show">แสดงเสมอ (ทับเกราะ)</option></select></label>
      <div class="muted" style="font-size:12px">${hidden.length ? "ใส่เกราะแล้วซ่อน: " + esc(hidden.join(", ")) : "ตอนนี้: ไม่ซ่อนส่วนไหน"}
        · เกราะอก ทับตัว+แขน · กางเกงเกราะ ทับขา · หมวกเกราะ ทับหัว (เกราะของเกม + เกราะแอดออนอื่นที่ตั้งไว้)</div>
      <div class="btnrow"><button class="primary" id="ahSave">💾 บันทึก</button></div></div>`;
  }
  function bindArmorHideForm(save, mode) {
    if (!$("ahSave")) return;
    $("ahMode").value = mode || "auto";
    $("ahSave").onclick = (e) => run(e.target, async () => {
      const r = await save($("ahMode").value);
      window.AW.summaryToast(r.summary);
      await window.AW.poll();
    });
  }
  // ไอเทม/ชุดในตู้ที่เป็นโมเดลอก -> ย้ายไปช่อง 🍒 (ผู้ใช้ 19 พ.ย. 2026 อัปโหลดอกเป็นไอเทม)
  function toChestBox(d) {
    if (!d || !d.looks_chest) return "";
    return `<div class="chest-reject">🍒 ไฟล์นี้หน้าตาเป็นโมเดลอก — ย้ายไปช่อง 🍒 แล้วใช้ได้ทั้ง <b>ตู้เสื้อผ้า หมวด อก</b> และ <b>ไอเทม "อก ..."</b>
      (accessories ฟิตตามอกตอนใส่อกอยู่) <div class="btnrow"><button class="primary" id="toChestBtn">🍒 ย้ายไปเป็นโมเดลอก</button></div></div>`;
  }
  function bindToChest(d, kind) {
    if (!$("toChestBtn")) return;
    $("toChestBtn").onclick = (e) => run(e.target, async () => {
      if (!confirm(`ย้าย ${d.name || d.id} ไปช่อง 🍒 โมเดลอก?\n\nไฟล์ถูกสำรองไว้ก่อน — ย้อนกลับได้ที่ Backup`)) return;
      const r = await api("/api/to_chest", { id: d.id, kind });
      window.AW.summaryToast(r.summary);
      toast(`ย้าย ${r.file} ไปช่อง 🍒 แล้ว — ในเกม: ตู้เสื้อผ้า › อก หรือไอเทม "อก ..."`);
      await window.AW.poll();
      C.shown = false;
      await refresh();
    });
  }
  window.AW_CHESTFIT = { fitForm, bindFitForm, neckForm, bindNeckForm, armorHideForm, bindArmorHideForm, toChestBox, bindToChest, refresh, data: () => C.data,
    show: (d) => { C.data = d; render(); } };                 // show: ไว้ทดสอบหน้าตากล่องด้วยข้อมูลตัวอย่าง
  refresh();
})();
