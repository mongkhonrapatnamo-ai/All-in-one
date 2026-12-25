/* chest_ui.js — 🍒 ช่องโมเดลอก (แยกจากไอเทม/ตู้เสื้อผ้า) ด้านบนซ้ายของเว็บ
 * ================================================================
 *  ใส่โมเดลอกที่นี่ที่เดียว -> ไอเทมทุกช่อง + ชุดในตู้ทุกหมวด + เกราะ + สกิน (64 ถึง 4096) ฟิกตามอกเอง (app/chestfit.py)
 *  [1] การ์ดด้านบนซ้าย: ตู้ที่เปิดอยู่ / สถานะ / ลากไฟล์มาวาง / 👁 ดูบนหุ่น 3D / ⚙ ตั้งค่า + ผลตรวจ / 🗑 เอาออก (สำรองไว้ก่อน)
 *      ไฟล์ที่ไม่เหมือนโมเดลอก (โบว์/สร้อย/ผม — ผู้ใช้เคยใส่ผิดช่อง 18 พ.ย. 2026) = ยังไม่ใช้ + ปุ่ม ➡ ย้ายไปเป็นชิ้นปกติ
 *  [2] ฟอร์ม "🍒 ฟิกกับโมเดลอก" ของแต่ละชิ้น (ค่าไอเทม / ตั้งค่าชุดในตู้): auto / wrap / own / off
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
      + (rejected ? `<div class="chest-reject">⚠ ไฟล์นี้ไม่เหมือนโมเดลอก: ${esc((d.not_chest || []).join(" · "))}<br>
          ช่องนี้ใส่ได้เฉพาะ <b>โมเดลอก</b> — โบว์ / สร้อย / ชุด / ผม ให้ใส่ที่ <b>"เพิ่มโมเดลใหม่"</b> ด้านล่าง
          <div class="btnrow"><button class="primary" id="chestMove">➡ ย้ายไปเป็นชิ้นปกติ (โฟลเดอร์ ${esc(upTarget())})</button>
          <button id="chestForce" title="ยืนยันว่าไฟล์นี้คือโมเดลอกจริง ๆ">ใช้เป็นโมเดลอกอยู่ดี</button></div></div>` : "");
    $("chestView").disabled = !d.preview;
    $("chestDel").disabled = !(d.files && d.files.length);
    document.querySelectorAll(".chest-goto").forEach((b) => b.addEventListener("click", () => {
      if (window.AW_PROJECTS) window.AW_PROJECTS.switchTo(b.dataset.pid);
    }));
    if (rejected) {
      $("chestMove").onclick = (e) => run(e.target, () => moveOut());
      $("chestForce").onclick = (e) => run(e.target, async () => {
        if (!confirm(`ใช้ ${d.file} เป็นโมเดลอก?\n\nตัวตรวจบอกว่าไม่เหมือนอก: ${(d.not_chest || []).join(" · ")}\nถ้าเป็นเครื่องประดับ ในเกมจะถูกวาดเป็น "อก" สีผิว`)) return;
        const r = await api("/api/chest_set", { values: { force_file: d.file } });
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
      };
      const r = await api("/api/chest_set", { values });
      window.AW.summaryToast(r.summary);
      await window.AW.poll();
      C.shown = false;
      await refresh();
    });
  }

  // ไฟล์ที่ใส่ผิดช่อง -> ย้ายไปเป็นชิ้นปกติ (โฟลเดอร์ที่เลือกในช่อง "ใส่ในโฟลเดอร์" ใต้ เพิ่มโมเดลใหม่) — สำรองไว้ก่อน
  async function moveOut() {
    const folder = upTarget();
    if (!confirm(`ย้าย ${C.data.file} ออกจากช่องโมเดลอก ไปเป็นชิ้นปกติในโฟลเดอร์ "${folder}"?\n\n(เปลี่ยนโฟลเดอร์ได้ที่ช่อง "ใส่ในโฟลเดอร์" ใต้ เพิ่มโมเดลใหม่ — ไฟล์สำรองไว้ก่อน)`)) return;
    const r = await api("/api/chest_move", { folder });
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
    if (C.data && C.data.file && !confirm(`ใส่ ${f.name} แทน ${C.data.file} ?\n\nไฟล์เดิมถูกสำรองไว้ — ย้อนกลับได้ที่แท็บ Backup`)) return;
    toast(`กำลังใส่โมเดลอก ${f.name}...`);
    await run(null, async () => {
      await api("/api/upload", { folder: C.data ? C.data.folder || "chest_model" : "chest_model",
        files: [{ name: f.name, path: f.name, data: await readFile(f) }] });
      await window.AW.poll();
      C.shown = false;
      await refresh();
      if (C.data && C.data.status === "rejected") {
        // ใส่ผิดช่อง (เช่นโบว์/สร้อย) -> ถามทันทีว่าจะย้ายไปเป็นชิ้นปกติไหม
        await show(true);
        if (confirm(`${f.name} ไม่เหมือนโมเดลอก (${(C.data.not_chest || []).join(" · ")})\n\nช่อง 🍒 ใส่ได้เฉพาะโมเดลอก — โบว์/สร้อย/ชุด/ผม ต้องใส่ที่ "เพิ่มโมเดลใหม่"\n\nกด ตกลง = ย้ายไปเป็นชิ้นปกติในโฟลเดอร์ "${upTarget()}" ให้เลย\nกด ยกเลิก = เก็บไว้ในช่องนี้ (ยังไม่ใช้)`)) await moveOut();
        return;
      }
      toast(`ใส่โมเดลอกแล้ว: ${f.name} — ทุกชิ้นฟิกตามอกนี้แล้ว`);
      if (C.data && C.data.preview) await show();
    });
  }
  drop.addEventListener("click", () => input.click());
  drop.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } });
  drop.addEventListener("dragover", (e) => { e.preventDefault(); e.stopPropagation(); drop.classList.add("over"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("over"));
  drop.addEventListener("drop", (e) => { e.preventDefault(); e.stopPropagation(); drop.classList.remove("over"); upload(e.dataTransfer.files); });
  input.addEventListener("change", (e) => { upload(e.target.files); e.target.value = ""; });

  // 👁 ดูโมเดลอกบนหุ่น — ลายสกิน = สีชมพู (ในเกมเป็นลายสกิน/ชุด/เกราะที่ใส่อยู่) / ลายของโมเดล = รูปจริง
  async function show(quiet) {
    if (!C.data || !C.data.preview) return;
    C.shown = true;
    await viewer.loadItem({ preview: { bones: [], texture_width: 64, texture_height: 64, texture: false, animations: {},
      anim_modes: {}, hide_parts: [], chest_mesh: C.data.preview, chest_tex: C.data.preview_tex || null } }, null, false);
    viewer.setAnimation("");
    $("animSel").innerHTML = "";
    $("emptyView").classList.add("hidden");
    if (!quiet) {
      toast(C.data.status === "rejected" ? "นี่คือไฟล์ในช่องโมเดลอก (ยังไม่ใช้ เพราะไม่เหมือนอก)"
        : C.data.preview_tex ? "🍒 โมเดลอก (ลายจากรูปในไฟล์)"
        : viewer.previewSkin ? "🍒 โมเดลอก ใช้ลาย 🧍 สกินหุ่นที่เลือก (ในเกมเป็นลายสกินที่ใส่อยู่ / สกิน HD ในตู้)"
        : "🍒 สีชมพู = โมเดลอก · เลือก 🧍 สกินหุ่น ด้านบนเพื่อดูเป็นลายสกิน (ในเกมเป็นลายสกินที่ใส่อยู่)");
    }
  }
  $("chestView").addEventListener("click", (e) => run(e.target, () => show()));
  $("chestDel").addEventListener("click", (e) => run(e.target, async () => {
    if (!confirm("เอาไฟล์ออกจากช่องโมเดลอก?\n\nไฟล์ถูกสำรองไว้ก่อน — ย้อนกลับได้ที่แท็บ Backup\nชุด/accessories จะกลับไปทำงานแบบเดิม (ไม่ดันตามอก)")) return;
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
  window.AW_CHESTFIT = { fitForm, bindFitForm, refresh, data: () => C.data,
    show: (d) => { C.data = d; render(); } };                 // show: ไว้ทดสอบหน้าตากล่องด้วยข้อมูลตัวอย่าง
  refresh();
})();
