/* easy.js — เว็บ 2 (หน้าตาจัดใหม่ใช้ง่าย) · โหลดหลังสคริปต์อื่นทั้งหมด
 * ================================================================
 *  [1] ☰ เมนูเพิ่มเติม (ปุ่มที่ไม่ค่อยใช้)       [2] ขั้นตอน 1-5: ✓ เสร็จ / กรอบสว่าง = ทำต่อตรงนี้ / กดแล้วพาไป
 *  [3] กล่องวิธีใช้ (ครั้งแรก)                  [4] 📥 ดึงตู้จากเว็บ 1
 *  [5] ค่าเริ่มต้นที่ง่ายกว่า: แถบล่างย่อไว้ / ปิดป๊อปอัปเมื่อคลิกที่อื่น
 *  ไม่แก้ไฟล์ของเว็บ 1 (app.js ฯลฯ) — ใช้ window.AW ที่มีอยู่แล้ว
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const AW = window.AW || {};
  const { api, toast, esc, store } = AW;
  const S = AW.S || {};

  // ─── [1] ☰ เพิ่มเติม ───
  const more = $("morePop"), btnMore = $("btnMore");
  function setMore(open) {
    more.classList.toggle("hidden", !open);
    btnMore.setAttribute("aria-expanded", open ? "true" : "false");
  }
  btnMore.addEventListener("click", (e) => { e.stopPropagation(); setMore(more.classList.contains("hidden")); });
  more.addEventListener("click", (e) => {          // กดปุ่มในเมนูแล้วปิดเมนู (ปุ่มยังทำงานตามเดิม)
    if (e.target.closest("button, a")) setTimeout(() => setMore(false), 0);
  });
  document.addEventListener("click", (e) => {
    if (!e.target.closest("#moreMenu")) setMore(false);
    const vm = $("viewMore");
    if (vm && vm.open && !e.target.closest("#viewMore")) vm.open = false;
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { setMore(false); const vm = $("viewMore"); if (vm) vm.open = false; }
  });

  // ─── [2] ขั้นตอน 1-5 ───
  function flash(el) {
    if (!el) return;
    el.classList.remove("flash");
    void el.offsetWidth;
    el.classList.add("flash");
  }
  document.querySelectorAll("#steps .step").forEach((b) => b.addEventListener("click", () => {
    const id = b.dataset.go;
    const el = $(id);
    if (!el) return;
    if (id === "finish") {
      window.scrollTo({ top: 0, behavior: "smooth" });
      flash($("btnGame")); flash($("btnDownload"));
      return;
    }
    if (id === "projectBar" && el.classList.contains("hidden")) { toast("เว็บนี้มีตู้เดียว (โหมดสาธารณะ)"); return; }
    el.scrollIntoView({ behavior: "smooth", block: "start" });
    flash(el.id === "addBox" ? $("drop") : el);
  }));

  function setStep(n, cls, text) {
    const b = document.querySelector(`#steps .step[data-step="${n}"]`);
    if (!b) return;
    b.classList.remove("done", "next", "optional", "warn");
    for (const c of cls) b.classList.add(c);
    if (text !== undefined) $("st" + n).textContent = text;
  }
  function updateSteps() {
    const st = S.state;
    if (!st) return;
    const projOk = !$("projectBar").classList.contains("hidden");
    const pname = ($("pbName") && $("pbName").textContent) || st.addon_name || "";
    setStep(1, ["done"], projOk ? `ตู้: ${pname}` : st.addon_name || "");
    // ② โมเดลอก
    const cd = window.AW_CHESTFIT && window.AW_CHESTFIT.data && window.AW_CHESTFIT.data();
    const cs = cd ? cd.status : "none";
    if (cs === "ok") setStep(2, ["done"], `ใส่แล้ว: ${cd.file || ""}`);
    else if (cs === "warn") setStep(2, ["done", "warn"], "ใส่แล้ว (มีคำเตือน)");
    else if (cs === "rejected") setStep(2, ["warn"], "⚠ ไฟล์นี้ไม่เหมือนอก");
    else if (cs === "error") setStep(2, ["warn"], "⚠ อ่านไฟล์ไม่ได้");
    else if (cs === "disabled") setStep(2, ["optional"], "ปิดอยู่");
    else setStep(2, ["optional"], "ไม่ใส่ก็ได้");
    // ③ ใส่ของ
    const n = (st.items || []).length + (st.wardrobe || []).length;
    const bad = (st.items || []).filter((i) => i.status === "error").length + (st.wardrobe || []).filter((i) => i.status === "error").length;
    const t3 = n ? `มี ${n} ชิ้น` + (bad ? ` · พัง ${bad}` : "") : "ลากไฟล์มาวาง";
    // ④ ตั้งค่าชิ้น
    const cur = S.item || S.wdCurrent;
    const curName = cur ? (cur.name || cur.id) : "";
    // ⑤ ทดสอบ / ดาวน์โหลด
    const s = st.summary;
    const built = s && s.ok;
    const t5 = st.building ? "กำลังสร้าง..." : built ? `พร้อม v${(s.version || []).join(".")}` : s ? "สร้างไม่สำเร็จ — ดู 📜 บันทึก" : "ยังไม่ได้สร้าง";
    const done3 = n > 0, done4 = !!cur;
    setStep(3, done3 ? ["done"].concat(bad ? ["warn"] : []) : [], t3);
    setStep(4, done4 ? ["done"] : [], done4 ? `กำลังดู: ${curName}` : "คลิกชิ้นในรายการ");
    setStep(5, built ? ["done"] : s && !s.ok ? ["warn"] : [], t5);
    const next = !done3 ? 3 : !done4 ? 4 : 5;
    const nb = document.querySelector(`#steps .step[data-step="${next}"]`);
    if (nb && !(next === 5 && built)) nb.classList.add("next");
  }
  if (AW.hooks) {
    AW.hooks.state.push(() => updateSteps());
    AW.hooks.itemSelected.push(() => setTimeout(updateSteps, 50));
  }
  setInterval(updateSteps, 1500);                  // ตู้เสื้อผ้า/โมเดลอก เปลี่ยนนอกรอบ poll ก็อัปเดต

  // ─── [3] กล่องวิธีใช้ ───
  const guide = $("guide");
  if (!store.get("easyGuideSeen", false)) guide.classList.remove("hidden");
  $("guideOk").addEventListener("click", () => { guide.classList.add("hidden"); store.set("easyGuideSeen", true); });
  $("btnGuide").addEventListener("click", () => { guide.classList.remove("hidden"); guide.scrollIntoView({ behavior: "smooth" }); });

  // ─── [4] 📥 ดึงตู้จากเว็บ 1 ───
  const w1 = $("web1Panel");
  async function loadWeb1() {
    $("web1List").innerHTML = `<div class="muted">กำลังอ่านเว็บ 1...</div>`;
    let d;
    try { d = await api("/api/web1"); } catch (e) { $("web1List").innerHTML = `<div class="warnbox">${esc(e.message)}</div>`; return; }
    $("web1Path").textContent = d.path ? `(${d.path})` : "";
    if (!d.ok) { $("web1List").innerHTML = `<div class="warnbox">${esc(d.error || "อ่านเว็บ 1 ไม่ได้")}</div>`; return; }
    $("web1List").innerHTML = d.list.map((r) => {
      const here = r.in_web2
        ? `เว็บนี้มีแล้ว ${r.web2_models} ไฟล์ (แก้ล่าสุด ${esc(r.web2_changed || "-")})`
        : `<b>ยังไม่มีในเว็บนี้</b> — จะเพิ่มเป็นตู้ใหม่`;
      return `<div class="web1-row">
        <span class="w1-name">${esc(r.name)}</span>
        <span class="w1-info">เว็บ 1: ${r.models} ไฟล์ · แก้ล่าสุด ${esc(r.changed || "-")} · ID ${esc(r.namespace)}:<br>${here}
          ${r.newer_in_web1 ? `<span class="w1-newer"> · เว็บ 1 ใหม่กว่า</span>` : ""}</span>
        <button class="${r.newer_in_web1 || !r.in_web2 ? "primary" : ""}" data-w1="${esc(r.id)}" data-name="${esc(r.name)}" data-has="${r.in_web2 ? 1 : 0}">📥 ดึงมา</button>
      </div>`;
    }).join("") || `<div class="muted">เว็บ 1 ไม่มีตู้</div>`;
    $("web1List").querySelectorAll("button[data-w1]").forEach((b) => b.addEventListener("click", () => importOne(b)));
  }
  async function importOne(b) {
    const name = b.dataset.name, has = b.dataset.has === "1";
    const msg = has
      ? `ดึงตู้ "${name}" จากเว็บ 1 มาแทนของในเว็บนี้?\n\n• ของเดิมในเว็บนี้ถูกย้ายไปเก็บที่ backups\\import_… (ไม่ลบทิ้ง)\n• เว็บ 1 ไม่ถูกแก้\n• ถ้าเป็นตู้ที่เปิดอยู่ โปรแกรมจะเริ่มใหม่ 1-2 วินาที`
      : `เพิ่มตู้ "${name}" จากเว็บ 1 เป็นตู้ใหม่ในเว็บนี้?\n\n(เว็บ 1 ไม่ถูกแก้)`;
    if (!confirm(msg)) return;
    b.disabled = true;
    try {
      const r = await api("/api/web1_import", { id: b.dataset.w1 });
      if (r.restarting) {
        const o = document.createElement("div");
        o.className = "pb-busy";
        o.textContent = "ดึงของจากเว็บ 1 แล้ว — โปรแกรมเริ่มใหม่ 1-2 วินาที...";
        document.body.appendChild(o);
        const t0 = Date.now();
        await new Promise((res) => setTimeout(res, 1500));
        while (Date.now() - t0 < 60000) {
          try { const x = await fetch("/api/state"); if (x.ok) break; } catch (e) { /* ยังไม่กลับมา */ }
          await new Promise((res) => setTimeout(res, 700));
        }
        location.reload();
        return;
      }
      toast(`ดึง "${name}" จากเว็บ 1 แล้ว` + (r.backup ? " (ของเดิมเก็บใน backups)" : "") + " — สลับไปตู้นั้นได้ที่ช่องเลือกตู้");
      location.reload();
    } catch (e) { toast(e.message, true); b.disabled = false; }
  }
  $("pbWeb1").addEventListener("click", () => {
    const open = w1.classList.contains("hidden");
    w1.classList.toggle("hidden", !open);
    if (open) loadWeb1();
  });
  $("web1Close").addEventListener("click", () => w1.classList.add("hidden"));

  // ─── [5] ค่าเริ่มต้น: แถบล่าง (บันทึก/ย้อนกลับ) ย่อไว้ — ผู้ใช้กดขยายเองแล้วจำไว้ ───
  try {
    if (localStorage.getItem("aw_collapsed") === null && !$("bottom").classList.contains("collapsed")) $("btnCollapse").click();
  } catch (e) { /* ปิด storage */ }
  updateSteps();
})();
