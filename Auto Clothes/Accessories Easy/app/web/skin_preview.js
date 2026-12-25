/* skin_preview.js — 🧍 สกินหุ่นในเว็บ (ดูอย่างเดียว ไม่ใส่ในแอดออน)
 * ================================================================
 *  ผู้ใช้ 18 พ.ย. 2026: "อกไม่เป็นสกิน ตามสกินในระบบ หรือสกินตามเกม" — ในเว็บหุ่นเป็นสีพื้น อกเป็นสีชมพู
 *  -> เลือกสกินให้หุ่น: สกิน HD ในตู้ (สกินในระบบ) / สกินของฉัน (อัปโหลดรูปสกินที่ใช้ในเกม) / สีพื้น
 *     หุ่น + อกในช่อง 🍒 วาดด้วยลายสกินนั้น (UV เดียวกับในเกม) — จำที่เลือกไว้แยกตามตู้
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const { api, toast, esc, store, viewer } = window.AW;
  const S = window.AW.S;
  const sel = $("skinPick"), file = $("skinPickFile"), slimBox = $("skinSlim");
  if (!sel) return;
  const P = { list: [], has: false, key: "skinPick:main", applied: null, sig: null };
  const isHd = (st, r) => r.skin_png && r.status !== "error"
    && (st.wardrobe_cat_list || []).some((c) => c.id === r.cat && c.type === "skin");
  // รายการเปลี่ยนเมื่อ: เปลี่ยนตู้ / อัปโหลดหรือลบสกินของฉัน / เพิ่มหรือลบสกิน HD ในตู้
  const sig = (st) => [st.project || "main", !!st.preview_skin, ...(st.wardrobe || []).filter((r) => isHd(st, r)).map((r) => r.id)].join("|");

  function options(st, force) {
    P.key = "skinPick:" + (st.project || "main");
    P.has = !!st.preview_skin;
    // สกิน HD ในตู้เสื้อผ้า = ชุดในหมวดชนิดสกิน ที่เป็นรูป .png (ไม่ใช่แบบวาดแค่หัว/แค่ชุด)
    P.list = (st.wardrobe || []).filter((r) => isHd(st, r));
    const cur = sel.value || store.get(P.key, "");
    sel.innerHTML = `<option value="none">สีพื้น (เดิม)</option>`
      + P.list.map((r) => `<option value="wd:${esc(r.id)}">สกิน HD: ${esc(r.name)}</option>`).join("")
      + (P.has ? `<option value="mine">สกินของฉัน</option>` : "")
      + `<option value="upload">⬆ อัปโหลดสกินของฉัน (รูปสกิน ขนาดไหนก็ได้)…</option>`
      + (P.has ? `<option value="clear">✖ ลบสกินของฉันออกจากหุ่น</option>` : "");
    const want = store.get(P.key, "") || (P.list[0] ? "wd:" + P.list[0].id : P.has ? "mine" : "none");
    sel.value = [...sel.options].some((o) => o.value === want) ? want : "none";
    if (force || cur !== sel.value || P.applied === null) apply();
  }

  async function apply() {
    const v = sel.value;
    let url = null, slim = slimBox.checked;
    if (v === "mine") url = `/api/preview_skin_file?t=${Date.now()}`;
    else if (v.startsWith("wd:")) {
      const id = v.slice(3);
      url = `/api/wd_tex?id=${encodeURIComponent(id)}&t=${S.lastBuild || Date.now()}`;
      try {                                           // แขนเล็ก/ปกติ ตามที่เว็บอ่านจากสกินนั้น
        const d = await api("/api/wd_item?id=" + encodeURIComponent(id));
        if (d.preview && typeof d.preview.slim === "boolean") { slim = d.preview.slim; slimBox.checked = slim; }
      } catch (e) { /* ใช้ค่าที่ติ๊กไว้ */ }
    }
    P.applied = v;
    store.set(P.key, v);
    store.set(P.key + ":slim", slimBox.checked);
    const ok = await viewer.setPreviewSkin(url, slim);
    if (url && !ok) toast("โหลดรูปสกินไม่ได้", true);
  }

  sel.addEventListener("change", async () => {
    if (sel.value === "upload") { sel.value = P.applied || "none"; file.click(); return; }
    if (sel.value === "clear") {
      if (!confirm("เอาสกินของฉันออกจากหุ่นในเว็บ? (ไม่กระทบแอดออน)")) { sel.value = P.applied || "none"; return; }
      await api("/api/preview_skin", { data: "" });
      store.set(P.key, "none");
      await window.AW.poll();
      options(S.state || {});
      sel.value = "none";
      await apply();
      return;
    }
    await apply();
  });
  slimBox.addEventListener("change", apply);
  file.addEventListener("change", async (e) => {
    const f = e.target.files[0];
    e.target.value = "";
    if (!f) return;
    const data = await new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = rej; r.readAsDataURL(f); });
    let res = {};
    try {
      res = await api("/api/preview_skin", { data });
    } catch (err) { toast(err.message, true); return; }
    store.set(P.key, "mine");
    if (S.state) S.state.preview_skin = true;
    options({ ...(S.state || {}), preview_skin: true });
    sel.value = "mine";
    await apply();
    toast("🧍 หุ่นใช้สกินของคุณแล้ว — อกในช่อง 🍒 ก็ใช้ลายนี้ (ในเกมใช้สกินที่ใส่อยู่จริง)"
      + ((res.notes || []).length ? " · " + res.notes.join(" · ") : ""));
  });

  window.AW.hooks.state.push(async (st, changed) => {
    const g = sig(st);
    if (g === P.sig && !changed) return;
    const newProject = !P.sig || P.sig.split("|")[0] !== g.split("|")[0];
    P.sig = g;
    if (newProject) slimBox.checked = !!store.get("skinPick:" + (st.project || "main") + ":slim", false);
    options(st, changed && String(P.applied || "").startsWith("wd:"));   // สร้างใหม่ = รูปสกิน HD อาจเปลี่ยน
  });
})();
