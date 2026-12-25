/* modes.js — (V3 28 ต.ค.) สลับโหมดโปรแกรม
 * ================================================================
 *  🎩 ไอเทม/ชุด (AddonWeb)  = หน้านี้ตามเดิม
 *  👕 ตู้ Epic Fight (V2)    = ให้เซิร์ฟเวอร์เปิด Auto Clothes V2 (app/modes.py) แล้วฝังหน้าเว็บของมันใน iframe
 *  จำโหมดล่าสุด (AW.store "app_mode") / Alt+1 Alt+2 สลับ / ไฟเขียวที่ปุ่ม = V2 เปิดอยู่
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const { api, toast, run, store } = window.AW;
  const MODES = ["addon", "v2"];
  let mode = MODES.includes(store.get("app_mode", "addon")) ? store.get("app_mode", "addon") : "addon";
  let st = null;
  let starting = false;
  let failed = null;            // ข้อความตอนเปิด V2 ไม่สำเร็จ
  let autoTried = false;        // เปิด V2 ให้เองแค่ตอนเข้าโหมด — ถ้าปิด V2 ทีหลัง (ปุ่มในหน้า V2) ไม่เปิดกลับเอง

  function render() {
    document.body.classList.toggle("mode-v2", mode === "v2");
    for (const b of $("appModes").querySelectorAll("button")) {
      b.classList.toggle("on", b.dataset.mode === mode);
      b.setAttribute("aria-selected", b.dataset.mode === mode ? "true" : "false");
    }
    const up = !!(st && st.running);
    $("v2Dot").classList.toggle("on", up);
    const fr = $("v2Frame");
    if (up) {
      if (fr.dataset.src !== st.url) { fr.src = st.url; fr.dataset.src = st.url; }
      fr.classList.remove("hidden");
      $("v2Start").classList.add("hidden");
      $("v2Status").textContent = `ตู้ Epic Fight · ${st.url}` + (st.started_by_v3 ? " · ปิด V3 แล้ว V2 ปิดตาม" : " · V2 ที่เปิดแยกไว้");
    } else {
      if (fr.dataset.src) { fr.removeAttribute("src"); delete fr.dataset.src; }
      fr.classList.add("hidden");
      $("v2Start").classList.remove("hidden");
      $("v2Start").classList.toggle("err", !!failed);
      $("v2Msg").textContent = starting ? "กำลังเปิดตู้ Epic Fight (Auto Clothes V2)..." : failed || "V2 ปิดอยู่";
      $("v2Path").textContent = st ? st.folder : "";
      $("v2Run").classList.toggle("hidden", starting);
      $("v2Status").textContent = starting ? "กำลังเปิด V2..." : "V2 ปิดอยู่";
    }
    for (const id of ["v2Reload", "v2Tab", "v2Stop"]) $(id).disabled = !up;
  }

  async function refresh() {
    try { st = await api("/api/v2/status"); } catch (e) { /* เซิร์ฟเวอร์ V3 ปิด */ }
    if (mode === "v2" && st && !st.running && !starting && !autoTried) return start();
    render();
  }

  async function start() {
    if (starting) return;
    starting = true;
    autoTried = true;
    failed = null;
    render();
    try {
      st = await api("/api/v2/start", {});
    } catch (e) {
      failed = e.message;
      toast(e.message, true);
    } finally {
      starting = false;
      render();
    }
  }

  function setMode(m) {
    if (!MODES.includes(m) || m === mode) return;
    mode = m;
    store.set("app_mode", m);
    if (m === "v2") { autoTried = false; refresh(); } else { render(); window.dispatchEvent(new Event("resize")); }
  }

  $("appModes").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-mode]");
    if (b) setMode(b.dataset.mode);
  });
  document.addEventListener("keydown", (e) => {
    if (e.altKey && !e.ctrlKey && (e.key === "1" || e.key === "2")) { e.preventDefault(); setMode(MODES[+e.key - 1]); }
  });
  $("v2Run").addEventListener("click", start);
  $("v2Reload").addEventListener("click", () => { if (st && st.url) $("v2Frame").src = st.url; });
  $("v2Tab").addEventListener("click", () => { if (st && st.url) window.open(st.url, "_blank", "noopener"); });
  $("v2Folder").addEventListener("click", () => run($("v2Folder"), () => api("/api/open", { target: "v2" })));
  $("v2Stop").addEventListener("click", () => run($("v2Stop"), async () => {
    if (!confirm("ปิดโปรแกรม V2? (กดโหมด 👕 อีกครั้งเพื่อเปิดใหม่)")) return;
    failed = "ปิด V2 แล้ว — กด ▶ เปิด V2 เพื่อเปิดใหม่";
    st = await api("/api/v2/stop", {});
    render();
  }));

  render();
  refresh();
  setInterval(() => { if (!starting) refresh(); }, 4000);
})();
