/* fx.js — ตกแต่งหน้าเว็บ (ปุ่ม ✨ ตกแต่ง)
 * ================================================================
 *  [1] หัวใจ / กะโหลกน่ารัก วิ่งตามเมาส์ (ปิดได้)
 *  [2] แมวตัวเล็กเด้งออกมาตอนกดแท็บ/ปุ่มสลับ (ปิดได้)
 *  [3] พื้นหลังเป็นรูป / GIF / คลิปวิดีโอ (เก็บใน data/ ของโปรแกรม)
 * ทุกอย่างเบาเครื่อง: จำกัดจำนวน, หยุดเองตอนสลับไปหน้าต่างอื่น
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const { api, toast, run, store } = window.AW;

  // รูปเล็ก ๆ (SVG ในไฟล์ ไม่ต้องโหลดจากเน็ต)
  const svg = (s) => "data:image/svg+xml;charset=utf-8," + encodeURIComponent(s);
  const HEART = svg(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><path d="M16 29 3.5 16.5A7.5 7.5 0 0 1 16 6.6a7.5 7.5 0 0 1 12.5 9.9z" fill="#e0123a" stroke="#5a0010" stroke-width="1.5"/><ellipse cx="10" cy="11" rx="2.6" ry="1.8" fill="#ff9aac" transform="rotate(-30 10 11)"/></svg>`);
  const SKULL = svg(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><path d="M16 3C8.8 3 4 8 4 14.5c0 4 2 6.6 4.5 8V27c0 1 .8 2 2 2h11c1.2 0 2-1 2-2v-4.5c2.5-1.4 4.5-4 4.5-8C28 8 23.2 3 16 3z" fill="#fff4f6" stroke="#3a0a12" stroke-width="1.5"/><ellipse cx="11" cy="15" rx="3.4" ry="3.8" fill="#2a0810"/><ellipse cx="21" cy="15" rx="3.4" ry="3.8" fill="#2a0810"/><circle cx="12" cy="13.8" r="1.1" fill="#fff"/><circle cx="22" cy="13.8" r="1.1" fill="#fff"/><path d="M14.6 21.5 16 19.6l1.4 1.9z" fill="#2a0810"/><path d="M12.5 25v3M16 25v3M19.5 25v3" stroke="#3a0a12" stroke-width="1.2"/><ellipse cx="7.5" cy="20" rx="2" ry="1.2" fill="#ffb3c1"/><ellipse cx="24.5" cy="20" rx="2" ry="1.2" fill="#ffb3c1"/></svg>`);
  const CAT = svg(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" shape-rendering="crispEdges"><path d="M2 2h2v1h1v1h6V3h1V2h2v9h-1v2H3v-2H2z" fill="#1b1b1f"/><path d="M3 4h1v1h1v1h6V5h1V4h1v6h-1v2H4v-2H3z" fill="#2d2d33"/><path d="M5 7h2v2H5zM9 7h2v2H9z" fill="#ffd23f"/><path d="M6 7h1v2H6zM10 7h1v2h-1z" fill="#111"/><path d="M7 10h2v1H7z" fill="#ff7aa2"/><path d="M4 10h1v1H4zM11 10h1v1h-1z" fill="#ff4d6d" opacity=".55"/><path d="M13 12h1v-1h1v2h-2z" fill="#1b1b1f"/></svg>`);

  const P = {
    trail: store.get("fxTrail", "hearts"),
    cat: store.get("fxCat", "on"),
    ember: store.get("fxEmber", "on"),
    opacity: store.get("fxBgOpacity", 60),
  };

  // ── panel ────────────────────────────────────────────────────
  $("btnFx").addEventListener("click", (e) => { e.stopPropagation(); $("fxPanel").classList.toggle("hidden"); });
  document.addEventListener("click", (e) => {
    if (!$("fxPanel").classList.contains("hidden") && !$("fxPanel").contains(e.target) && e.target !== $("btnFx")) $("fxPanel").classList.add("hidden");
  });
  function seg(id, key, val, fn) {
    const box = $(id);
    const set = (v) => { box.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b.dataset.v === v)); };
    set(val);
    box.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => { set(b.dataset.v); store.set(key, b.dataset.v); fn(b.dataset.v); }));
  }
  seg("fxTrail", "fxTrail", P.trail, (v) => { P.trail = v; });
  seg("fxCat", "fxCat", P.cat, (v) => { P.cat = v; });
  seg("fxEmber", "fxEmber", P.ember, (v) => { P.ember = v; });

  // ── [4] ระลอกตอนกดปุ่ม ───────────────────────────────────────
  document.addEventListener("pointerdown", (e) => {
    const b = e.target.closest("button");
    if (!b || b.disabled || reduce) return;
    const r = b.getBoundingClientRect(), size = Math.max(r.width, r.height);
    const el = document.createElement("span");
    el.className = "fx-ripple";
    el.style.width = el.style.height = size + "px";
    el.style.left = e.clientX - r.left - size / 2 + "px";
    el.style.top = e.clientY - r.top - size / 2 + "px";
    b.appendChild(el);
    setTimeout(() => el.remove(), 560);
  });

  // ── [5] ประกายไฟลอยขึ้นในจอโมเดล (เบา: ทีละดวง, หยุดตอนซ่อนหน้า) ──
  const vp = document.querySelector(".viewport");
  setInterval(() => {
    if (P.ember !== "on" || reduce || document.hidden || !vp) return;
    if (vp.querySelectorAll(".fx-ember").length > 14) return;
    const el = document.createElement("span");
    el.className = "fx-ember";
    const life = 3.5 + Math.random() * 3;
    el.style.left = (5 + Math.random() * 90).toFixed(1) + "%";
    el.style.setProperty("--dx", (Math.random() * 60 - 30).toFixed(0) + "px");
    el.style.setProperty("--h", (vp.clientHeight * (0.5 + Math.random() * 0.5)).toFixed(0) + "px");
    el.style.animationDuration = life.toFixed(2) + "s";
    el.style.opacity = (0.35 + Math.random() * 0.5).toFixed(2);
    const s = 2 + Math.random() * 3;
    el.style.width = el.style.height = s.toFixed(1) + "px";
    vp.appendChild(el);
    setTimeout(() => el.remove(), life * 1000);
  }, 420);

  // ── [6] ฉลองเบา ๆ ตอนสร้างแอดออนสำเร็จ (หัวใจกระจายจากปุ่มสร้าง) ──
  window.AW.hooks = window.AW.hooks || {};
  window.AW.celebrate = () => {
    if (reduce) return;
    const btn = $("btnBuild");
    if (!btn) return;
    const r = btn.getBoundingClientRect();
    for (let i = 0; i < 14; i++) {
      const el = document.createElement("span");
      el.className = "fx-burst";
      el.style.backgroundImage = `url("${i % 3 ? HEART : SKULL}")`;
      el.style.left = r.left + r.width / 2 - 7 + "px";
      el.style.top = r.top + r.height / 2 - 7 + "px";
      const a = (Math.PI * 2 * i) / 14, d = 50 + Math.random() * 40;
      el.style.setProperty("--dx", (Math.cos(a) * d).toFixed(0) + "px");
      el.style.setProperty("--dy", (Math.sin(a) * d + 20).toFixed(0) + "px");
      el.style.setProperty("--rot", (Math.random() * 120 - 60).toFixed(0) + "deg");
      document.body.appendChild(el);
      setTimeout(() => el.remove(), 950);
    }
  };

  // ── [1] ตามเมาส์ ─────────────────────────────────────────────
  const live = [];
  let lastSpawn = 0;
  const reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.addEventListener("pointermove", (e) => {
    if (P.trail === "off" || reduce || e.pointerType === "touch") return;
    const now = performance.now();
    if (now - lastSpawn < 55 || live.length > 28) return;
    lastSpawn = now;
    const kind = P.trail === "both" ? (Math.random() < 0.5 ? HEART : SKULL) : (P.trail === "skulls" ? SKULL : HEART);
    const el = document.createElement("span");
    el.className = "fx-trail";
    el.style.backgroundImage = `url("${kind}")`;
    const size = 12 + Math.random() * 10;
    el.style.width = el.style.height = size + "px";
    el.style.left = e.clientX - size / 2 + "px";
    el.style.top = e.clientY - size / 2 + "px";
    el.style.setProperty("--dx", (Math.random() * 40 - 20).toFixed(1) + "px");
    el.style.setProperty("--rot", (Math.random() * 60 - 30).toFixed(0) + "deg");
    document.body.appendChild(el);
    live.push(el);
    setTimeout(() => { el.remove(); live.splice(live.indexOf(el), 1); }, 900);
  }, { passive: true });

  // ── [2] แมวเด้ง ───────────────────────────────────────────────
  document.addEventListener("click", (e) => {
    if (P.cat !== "on" || reduce) return;
    const b = e.target.closest(".tabs button, .seg button, #modeTabs button");
    if (!b) return;
    const r = b.getBoundingClientRect();
    const el = document.createElement("span");
    el.className = "fx-cat";
    el.style.backgroundImage = `url("${CAT}")`;
    el.style.left = r.left + r.width / 2 - 14 + "px";
    el.style.top = r.top - 6 + "px";
    document.body.appendChild(el);
    setTimeout(() => el.remove(), 950);
  });

  // ── [3] พื้นหลัง ─────────────────────────────────────────────
  const layer = $("bgLayer");
  async function loadBg() {
    layer.innerHTML = "";
    let r;
    try { r = await fetch("/api/bg?t=" + Date.now()); } catch (e) { return; }
    if (!r.ok) { document.body.classList.remove("has-bg"); return; }
    const type = r.headers.get("Content-Type") || "";
    const url = URL.createObjectURL(await r.blob());
    const el = type.startsWith("video/") ? document.createElement("video") : document.createElement("img");
    el.src = url;
    if (el.tagName === "VIDEO") { el.muted = true; el.loop = true; el.autoplay = true; el.playsInline = true; el.play().catch(() => {}); }
    el.alt = "";
    layer.appendChild(el);
    layer.style.opacity = P.opacity / 100;
    document.body.classList.add("has-bg");
  }
  document.addEventListener("visibilitychange", () => {
    const v = layer.querySelector("video");
    if (v) { if (document.hidden) v.pause(); else v.play().catch(() => {}); }
  });
  $("fxBgOpacity").value = P.opacity;
  $("fxBgOpacity").addEventListener("input", (e) => { P.opacity = +e.target.value; layer.style.opacity = P.opacity / 100; store.set("fxBgOpacity", P.opacity); });
  $("fxBgPick").addEventListener("click", () => $("fxBgFile").click());
  $("fxBgFile").addEventListener("change", (e) => {
    const f = e.target.files[0];
    e.target.value = "";
    if (!f) return;
    if (f.size > 40 * 1024 * 1024) { toast("ไฟล์ใหญ่เกิน 40MB", true); return; }
    const rd = new FileReader();
    rd.onload = () => run(null, async () => {
      await api("/api/bg", { name: f.name, data: rd.result });
      await loadBg();
      toast("ตั้งพื้นหลังแล้ว");
    });
    rd.readAsDataURL(f);
  });
  $("fxBgClear").addEventListener("click", (e) => run(e.target, async () => { await api("/api/bg", { clear: true }); await loadBg(); toast("ลบพื้นหลังแล้ว"); }));
  loadBg();
})();
