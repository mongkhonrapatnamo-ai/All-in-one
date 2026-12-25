/* chest_ui.js — 🍒 ช่องโมเดลอก (แยกจากไอเทม/ตู้เสื้อผ้า) ด้านบนซ้ายของเว็บ
 * ================================================================
 *  ใส่โมเดลอกที่นี่ที่เดียว -> ไอเทมทุกช่อง + ชุดในตู้ทุกหมวด + เกราะ + สกิน (64 ถึง 4096) ฟิกตามอกเอง (app/chestfit.py)
 *  [1] การ์ดด้านบนซ้าย: สถานะ / ลากไฟล์มาวาง / 👁 ดูบนหุ่น 3D / ⚙ ตั้งค่า + ผลตรวจ / 🗑 เอาออก (สำรองไว้ก่อน)
 *  [2] ฟอร์ม "🍒 ฟิกกับโมเดลอก" ของแต่ละชิ้น (ค่าไอเทม / ตั้งค่าชุดในตู้): auto / wrap / own / off
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const { api, toast, run, esc, viewer } = window.AW;
  const C = { data: null, lastBuild: null };
  const LV = { error: ["error", "พัง"], warn: ["warn", "เตือน"], fix: ["fix", "แก้ให้แล้ว"], info: ["info", "ข้อมูล"] };
  const STATUS = {
    none: ["ยังไม่ใส่", ""], pending: ["รอสร้างแอดออน", "warn"], ok: ["ใช้งานอยู่", "ok"],
    warn: ["ใช้งานอยู่ (มีข้อเตือน)", "warn"], error: ["อ่านไม่ได้", "err"], disabled: ["ปิดไว้", ""],
  };
  const active = () => !!C.data && (C.data.status === "ok" || C.data.status === "warn");

  // ─────────────────────────────────────────────────────────────
  // [1] การ์ดด้านบนซ้าย
  // ─────────────────────────────────────────────────────────────
  async function refresh() {
    try { C.data = await api("/api/chest"); } catch (e) { return; }
    render();
  }

  function render() {
    const d = C.data;
    if (!d) return;
    const [label, cls] = STATUS[d.status] || [d.status, ""];
    $("chestBadge").textContent = label;
    $("chestBadge").className = "badge chest-badge " + cls;
    $("chestFile").innerHTML = d.file
      ? `ไฟล์: <code>${esc(d.file)}</code>` + (d.summary ? ` · อกนูนสูงสุด ${esc(d.summary.max_depth)} หน่วย` : "")
      : "ยังไม่มีโมเดลอก — ชุด/accessories ทำงานแบบเดิม";
    $("chestView").disabled = !d.preview;
    $("chestDel").disabled = !(d.files && d.files.length);
    const s = d.settings || {};
    const ck = (id, on) => `<input type="checkbox" id="${id}" ${on ? "checked" : ""}>`;
    $("chestForm").innerHTML = `<div class="smooth-form">
        <label class="chk">${ck("ckOn", s.enabled !== false)} เปิดใช้ช่องโมเดลอก</label>
        <label class="chk" title="ชิ้นที่มีรูปของไอเทมทุกช่อง + ชุดในตู้ทุกหมวด ที่อยู่ตรงหน้าอก จะถูกดันออกไปอยู่บนผิวอก (ไฟล์ Blockbench ไม่ถูกแก้)">${ck("ckWrap", s.wrap !== false)} ดัน accessories / ชุด / เกราะในแอดออนนี้ ให้อยู่บนผิวอก (ไม่โดนอกทับ)</label>
        <label class="chk" title="ใส่เกราะของเกม (หนัง โซ่ เหล็ก ทอง เพชร เนเธอไรต์ ทองแดง) หรือชุดแบบสกิน -> อกเปลี่ยนเป็นลายนั้น">${ck("ckArmor", s.follow_armor !== false)} 🛡 ใส่เกราะ/ชุดแบบสกินทับ → อกเป็นลายเกราะ/ชุด</label>
        <label class="chk" title="ใส่ชิ้นที่มีอกในตัวอยู่แล้ว (เช่นชุด V3 ที่มีหน้าอก mesh) -> ไม่วาดโมเดลอกซ้อนอีกชั้น">${ck("ckOwn", s.hide_with_own_chest !== false)} ใส่ชิ้นที่มีอกของตัวเอง → ซ่อนโมเดลอกนี้</label>
        <label class="chk">${ck("ckFit", s.fit_body !== false)} 🧩 ดึงส่วนที่ทะลุไหล่/หลังกลับเข้าตัว + ลายต่อกับตัวเนียน</label>
        <label>ระยะเว้นจากผิวอก <span class="muted">(กันภาพกระพริบ — 0.1 แนะนำ)</span>
          <input type="number" id="ckGap" min="0" max="2" step="0.05" value="${esc(s.gap ?? 0.1)}"></label>
        <label>ตอนเป็นลายเกราะ ดันอกออก <span class="muted">(เกราะของเกมพองออก 1)</span>
          <input type="number" id="ckPuff" min="0" max="2" step="0.25" value="${esc(s.armor_puff ?? 1)}"></label>
        <div class="btnrow"><button class="primary" id="ckSave">💾 บันทึก</button></div>
      </div>`;
    const order = ["error", "warn", "fix", "info"];
    const rep = [...(d.report || [])].sort((a, b) => order.indexOf(a.level) - order.indexOf(b.level));
    $("chestReport").innerHTML = rep.map((r) => `<div class="rep"><span class="lv ${(LV[r.level] || LV.info)[0]}">${(LV[r.level] || LV.info)[1]}</span><span>${esc(r.msg)}</span></div>`).join("");
    $("ckSave").onclick = (e) => run(e.target, async () => {
      const values = {
        enabled: $("ckOn").checked, wrap: $("ckWrap").checked, follow_armor: $("ckArmor").checked,
        hide_with_own_chest: $("ckOwn").checked, fit_body: $("ckFit").checked,
        gap: Math.min(2, Math.max(0, +$("ckGap").value || 0)), armor_puff: Math.min(2, Math.max(0, +$("ckPuff").value || 0)),
      };
      const r = await api("/api/chest_set", { values });
      window.AW.summaryToast(r.summary);
      await window.AW.poll();
      await refresh();
    });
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
      const r = await api("/api/upload", { folder: C.data ? C.data.folder || "chest_model" : "chest_model",
        files: [{ name: f.name, path: f.name, data: await readFile(f) }] });
      toast(`ใส่โมเดลอกแล้ว: ${r.saved.join(", ")} — ทุกชิ้นฟิกตามอกนี้แล้ว`);
      await window.AW.poll();
      await refresh();
      if (C.data && C.data.preview) show();
    });
  }
  drop.addEventListener("click", () => input.click());
  drop.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } });
  drop.addEventListener("dragover", (e) => { e.preventDefault(); e.stopPropagation(); drop.classList.add("over"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("over"));
  drop.addEventListener("drop", (e) => { e.preventDefault(); e.stopPropagation(); drop.classList.remove("over"); upload(e.dataTransfer.files); });
  input.addEventListener("change", (e) => { upload(e.target.files); e.target.value = ""; });

  // 👁 ดูโมเดลอกบนหุ่น (สีชมพู = โมเดลอก — ในเกมเป็นลายสกิน/ชุด/เกราะที่ใส่อยู่)
  async function show() {
    if (!C.data || !C.data.preview) return;
    await viewer.loadItem({ preview: { bones: [], texture_width: 64, texture_height: 64, texture: false, animations: {},
      anim_modes: {}, hide_parts: [], chest_mesh: C.data.preview } }, null, false);
    viewer.setAnimation("");
    $("animSel").innerHTML = "";
    $("emptyView").classList.add("hidden");
    toast("🍒 สีชมพู = โมเดลอก (ในเกมเป็นลายสกินที่ใส่อยู่) · เปิดไอเทม/ชุดไหนก็เห็นอกนี้บนหุ่นด้วย");
  }
  $("chestView").addEventListener("click", (e) => run(e.target, show));
  $("chestDel").addEventListener("click", (e) => run(e.target, async () => {
    if (!confirm("เอาโมเดลอกออกจากช่อง?\n\nไฟล์ถูกสำรองไว้ก่อน — ย้อนกลับได้ที่แท็บ Backup\nชุด/accessories จะกลับไปทำงานแบบเดิม (ไม่ดันตามอก)")) return;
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
      : st.mode === "wrap" ? ((t.cubes || t.points || t.moved) ? "ตอนนี้: ดันชิ้นที่อยู่หน้าอกออกไปอยู่บนผิวอกแล้ว" : "ตอนนี้: ไม่มีชิ้นไหนอยู่ตรงหน้าอก")
      : st.mode === "off" ? "ตอนนี้: ไม่ยุ่งกับอก" : st.mode === "skin" ? "ตอนนี้: โมเดลอกใช้ลายสกินนี้" : "";
    return `<div class="smooth-form"><b>🍒 ฟิกกับโมเดลอก</b>
      <label><select id="cfMode">
        <option value="auto">อัตโนมัติ (แนะนำ) — ดันชิ้นที่อยู่หน้าอกขึ้นไปบนผิวอก / มีอกของตัวเอง = ไม่ดัน</option>
        <option value="wrap">ดันตามอกเสมอ</option>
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
  window.AW_CHESTFIT = { fitForm, bindFitForm, refresh };
  refresh();
})();
