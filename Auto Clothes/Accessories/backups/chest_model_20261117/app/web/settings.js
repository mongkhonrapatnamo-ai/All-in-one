/* settings.js — หน้าต่าง "ตั้งค่าแอดออน"
 * ================================================================
 *  [1] เปิด/ปิดหน้าต่าง + โหลดค่าจาก /api/settings
 *  [2] แท็บข้อมูลแอดออน: ชื่อ คำอธิบาย ผู้สร้าง namespace
 *  [3] แท็บไอคอนแอดออน: ตัวทำไอคอน (อัปโหลดรูป/ใช้รูปโมเดล, ซูม, ลากเลื่อน, พื้นหลัง, กรอบ, ข้อความ)
 *  [4] แท็บ path: เลือกโฟลเดอร์ด้วยหน้าต่างของ Windows (ไม่ต้องพิมพ์ใน CMD)
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const { api, toast, run, esc } = window.AW;
  let cur = null;

  // ─────────────────────────────────────────────────────────────
  // [1] เปิด/ปิด
  // ─────────────────────────────────────────────────────────────
  const iconUrl = () => "/api/pack_icon_file?t=" + Date.now();
  function refreshLogo() {
    const logo = document.querySelector(".brand .logo, .brand .logo-img");
    const img = document.createElement("img");
    img.className = "logo-img";
    img.alt = "";
    img.src = iconUrl();
    img.onload = () => logo.replaceWith(img);
    $("setIconSmall").src = img.src;
    $("iconNow").src = img.src;
  }

  async function open(tab) {
    try { cur = await api("/api/settings"); } catch (e) { toast(e.message, true); return; }
    dirty = false;
    fill();
    showTab(tab || "info");
    $("setModal").classList.remove("hidden");
    drawIcon();
  }
  // ช่องที่พิมพ์ค้างไว้ยังไม่บันทึก -> ห้ามปิดหน้าต่างเองตอนกดที่ว่าง (เดิม: ลากเลือกข้อความในช่องชื่อแล้วปล่อยเมาส์นอกกล่อง = หน้าต่างปิด ชื่อที่พิมพ์หาย)
  let dirty = false;
  const markDirty = () => { dirty = true; };
  ["fName", "fDesc", "fAuthor", "fNs", "fKeep", "fLock", "pModels", "pOutput", "pGame"].forEach((id) => $(id).addEventListener("input", markDirty));
  function close(force) {
    if (dirty && force !== true && !confirm("มีค่าที่พิมพ์ไว้ยังไม่ได้บันทึก — ปิดหน้าต่างเลยไหม? (ค่าที่พิมพ์จะหาย)")) return;
    dirty = false;
    $("setModal").classList.add("hidden");
  }
  $("btnSettings").addEventListener("click", () => open());
  $("btnEditPaths").addEventListener("click", () => open("paths"));
  $("setClose").addEventListener("click", () => close());
  // ปิดเมื่อ "กดและปล่อย" บนพื้นหลังจริง ๆ เท่านั้น (ลากจากในกล่องออกมาปล่อยข้างนอก ไม่นับ)
  let downOnBackdrop = false;
  $("setModal").addEventListener("pointerdown", (e) => { downOnBackdrop = e.target === $("setModal"); });
  $("setModal").addEventListener("click", (e) => {
    if (e.target !== $("setModal") || !downOnBackdrop) return;
    if (dirty) { toast("ยังไม่ได้บันทึก — กด 💾 บันทึก ก่อน หรือกด ✕ เพื่อปิด"); return; }
    close();
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("setModal").classList.contains("hidden")) close(); });

  function showTab(t) {
    document.querySelectorAll("#setTabs button").forEach((b) => b.classList.toggle("on", b.dataset.t === t));
    for (const x of ["info", "icon", "paths"]) $("set-" + x).classList.toggle("hidden", x !== t);
  }
  document.querySelectorAll("#setTabs button").forEach((b) => b.addEventListener("click", () => { showTab(b.dataset.t); if (b.dataset.t === "icon") drawIcon(); }));

  function fill() {
    $("setSub").textContent = `${cur.addon_name} · ${cur.namespace}:`;
    $("fName").value = cur.addon_name;
    $("fDesc").value = cur.description;
    $("fAuthor").value = cur.author;
    $("fNs").value = cur.namespace;
    $("nsWarn").classList.add("hidden");
    $("fAuto").checked = !!cur.auto_build;
    $("fLock").checked = true;                         // ล็อกทุกครั้ง (บังคับ)
    $("fOwner").checked = !!cur.owner_lock;            // 🎮 ล็อกเจ้าของ (Xbox)
    $("fOwners").value = (cur.owner_names || []).join(", ");
    $("fKeep").value = cur.keep_backups;
    $("pModels").value = cur.models_folder;
    $("pOutput").value = cur.output_folder;
    $("pGame").value = cur.minecraft_folder || "";
    $("pCopy").checked = false;
    if (!$("icText").dataset.touched) $("icText").value = cur.addon_name;
    const line = (k, v) => `<div>${esc(k)}: ${esc(v)}</div>`;
    $("pDetected").innerHTML = line("โปรแกรมอยู่ที่", cur.resolved.program) + line("โมเดลอยู่ที่", cur.resolved.models) +
      line("แอดออนที่สร้างอยู่ที่", cur.resolved.output) +
      (cur.detected_minecraft.length ? cur.detected_minecraft.map((p) => line("เจอโฟลเดอร์เกม", p)).join("")
        : "<div>ไม่เจอ Minecraft อัตโนมัติ — กด 📂 เลือก... แล้วชี้ไปที่โฟลเดอร์ com.mojang</div>");
    refreshLogo();
  }

  async function save(body, btn) {
    return run(btn, async () => {
      const r = await api("/api/settings", body);
      cur = r.settings;
      dirty = false;
      fill();
      for (const n of r.notes || []) toast(n);
      window.AW.summaryToast(r.summary);
      await window.AW.poll();
    });
  }

  // ─────────────────────────────────────────────────────────────
  // [2] ข้อมูลแอดออน
  // ─────────────────────────────────────────────────────────────
  $("fNs").addEventListener("input", () => $("nsWarn").classList.toggle("hidden", $("fNs").value.trim().toLowerCase() === cur.namespace));
  $("saveInfo").addEventListener("click", (e) => {
    const body = { addon_name: $("fName").value, description: $("fDesc").value, author: $("fAuthor").value,
      auto_build: $("fAuto").checked, keep_backups: $("fKeep").value,
      owner_names: $("fOwners").value, owner_lock: $("fOwner").checked };
    const ns = $("fNs").value.trim().toLowerCase();
    if (ns !== cur.namespace) {
      if (!confirm(`เปลี่ยน namespace ${cur.namespace} -> ${ns}?\nID ไอเทมทุกชิ้นจะเปลี่ยน ของเดิมในโลกเก่าจะหายไป`)) return;
      body.namespace = ns;
    }
    save(body, e.target);
  });

  // 🔓 แกะล็อก: ส่งไฟล์ไปแกะด้วยกุญแจของเครื่อง/บัญชีนี้ -> ได้โฟลเดอร์ใหม่ + ดาวน์โหลดเป็น .zip
  $("btnUnlock").addEventListener("click", () => $("unlockFile").click());
  $("unlockFile").addEventListener("change", (e) => {
    const f = e.target.files[0];
    e.target.value = "";
    if (!f) return;
    if (f.size > 40 * 1024 * 1024) { toast("ไฟล์ใหญ่เกิน 40MB", true); return; }
    const rd = new FileReader();
    rd.onload = () => run($("btnUnlock"), async () => {
      const r = await api("/api/unlock", { name: f.name, data: rd.result });
      toast(`แกะล็อกแล้ว — ได้โฟลเดอร์ใหม่ ${r.folder} (ในโฟลเดอร์ output) กำลังดาวน์โหลด .zip`);
      const res = await fetch("/api/unlocked?name=" + encodeURIComponent(r.zip));
      if (!res.ok) throw new Error("ดาวน์โหลดไม่สำเร็จ");
      const url = URL.createObjectURL(await res.blob());
      const a = document.createElement("a");
      a.href = url; a.download = r.zip;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 5000);
    });
    rd.readAsDataURL(f);
  });

  // ─────────────────────────────────────────────────────────────
  // [3] ตัวทำไอคอน
  // ─────────────────────────────────────────────────────────────
  const cv = $("iconCanvas"), ctx = cv.getContext("2d");
  const IC = { img: null, zoom: 1, x: 0, y: 0 };      // x,y = ตำแหน่งกลางรูป (หน่วย pixel ของไอคอน)

  function setImage(img) {
    IC.img = img;
    // ใส่ให้พอดีกรอบ
    const fit = Math.min(220 / img.width, 220 / img.height);
    IC.zoom = fit; IC.x = 0; IC.y = 0;
    $("icZoom").value = Math.round(fit * 100);
    drawIcon();
  }

  function roundRect(c, x, y, w, h, r) {
    c.beginPath();
    c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r);
    c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath();
  }

  function render(c, size) {
    const k = size / 256;
    c.clearRect(0, 0, size, size);
    if (!$("icTransparent").checked) {
      if ($("icGrad").checked) {
        const g = c.createLinearGradient(0, 0, size, size);
        g.addColorStop(0, $("icBg1").value); g.addColorStop(1, $("icBg2").value);
        c.fillStyle = g;
      } else c.fillStyle = $("icBg1").value;
      c.fillRect(0, 0, size, size);
    }
    if (IC.img) {
      const w = IC.img.width * IC.zoom * k, h = IC.img.height * IC.zoom * k;
      c.imageSmoothingEnabled = IC.zoom * k < 1;      // รูปพิกเซลขยายแล้วยังคม
      c.drawImage(IC.img, size / 2 + IC.x * k - w / 2, size / 2 + IC.y * k - h / 2, w, h);
    }
    const text = $("icText").value.trim();
    if (text) {
      const fs = +$("icTextS").value * k;
      c.font = `bold ${fs}px "Leelawadee UI", "Segoe UI", Tahoma, sans-serif`;
      c.textAlign = "center";
      c.textBaseline = "middle";
      const pos = $("icTextPos").value;
      const y = pos === "top" ? fs * 0.75 + 10 * k : pos === "center" ? size / 2 : size - fs * 0.75 - 10 * k;
      c.lineJoin = "round";
      c.lineWidth = Math.max(2, fs / 7);
      c.strokeStyle = "rgba(0,0,0,.75)";
      c.strokeText(text, size / 2, y, size - 16 * k);
      c.fillStyle = $("icTextC").value;
      c.fillText(text, size / 2, y, size - 16 * k);
    }
    if ($("icBorder").checked) {
      c.lineWidth = 8 * k;
      c.strokeStyle = $("icBorderC").value;
      roundRect(c, 4 * k, 4 * k, size - 8 * k, size - 8 * k, 18 * k);
      c.stroke();
    }
  }

  function drawIcon() {
    render(ctx, 256);
    const s = $("iconSmall").getContext("2d");
    s.imageSmoothingEnabled = true;
    s.clearRect(0, 0, 64, 64);
    s.drawImage(cv, 0, 0, 64, 64);
    $("icZoomV").textContent = Math.round(IC.zoom * 100) + "%";
  }

  ["icBg1", "icBg2", "icGrad", "icTransparent", "icBorder", "icBorderC", "icTextC", "icTextPos", "icTextS"].forEach((id) =>
    $(id).addEventListener("input", drawIcon));
  $("icText").addEventListener("input", () => { $("icText").dataset.touched = "1"; drawIcon(); });
  $("icZoom").addEventListener("input", () => { IC.zoom = $("icZoom").value / 100; drawIcon(); });
  cv.addEventListener("wheel", (e) => {
    e.preventDefault();
    IC.zoom = Math.max(0.1, Math.min(4, IC.zoom * (e.deltaY > 0 ? 0.92 : 1.08)));
    $("icZoom").value = Math.round(IC.zoom * 100);
    drawIcon();
  }, { passive: false });
  let drag = null;
  cv.addEventListener("pointerdown", (e) => { drag = { x: e.clientX, y: e.clientY }; cv.setPointerCapture(e.pointerId); });
  cv.addEventListener("pointerup", () => { drag = null; });
  cv.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const r = cv.getBoundingClientRect(), k = 256 / r.width;
    IC.x += (e.clientX - drag.x) * k; IC.y += (e.clientY - drag.y) * k;
    drag = { x: e.clientX, y: e.clientY };
    drawIcon();
  });

  $("icUpload").addEventListener("click", () => $("icFile").click());
  $("icFile").addEventListener("change", (e) => {
    const f = e.target.files[0];
    e.target.value = "";
    if (!f) return;
    const img = new Image();
    img.onload = () => { setImage(img); URL.revokeObjectURL(img.src); };
    img.onerror = () => toast("เปิดรูปนี้ไม่ได้", true);
    img.src = URL.createObjectURL(f);
  });
  $("icModel").addEventListener("click", () => {
    const it = window.AW.currentItem();
    if (!it) { toast("เลือกไอเทมทางซ้ายก่อน แล้วค่อยกดใช้รูปโมเดล", true); return; }
    const url = window.AW.viewer.snapshot(256, true);
    if (!url) { toast("ถ่ายรูปโมเดลไม่ได้", true); return; }
    const img = new Image();
    img.onload = () => setImage(img);
    img.src = url;
  });
  $("icClear").addEventListener("click", () => { IC.img = null; drawIcon(); });

  $("icSave").addEventListener("click", (e) => run(e.target, async () => {
    drawIcon();
    const png = cv.toDataURL("image/png");
    // รูปหน้าปกโลก (jpeg ใสไม่ได้ -> วางบนพื้นสีเข้ม)
    const j = document.createElement("canvas"); j.width = 256; j.height = 256;
    const jc = j.getContext("2d");
    jc.fillStyle = "#1e1d29"; jc.fillRect(0, 0, 256, 256); jc.drawImage(cv, 0, 0);
    const jpg = j.toDataURL("image/jpeg", 0.9);
    const r = await api("/api/pack_icon", { png, jpg });
    refreshLogo();
    window.AW.summaryToast(r.summary);
    toast("บันทึกไอคอนแอดออนแล้ว — ใส่ในแอดออนให้แล้ว");
  }));
  $("icReset").addEventListener("click", (e) => run(e.target, async () => {
    if (!confirm("กลับไปใช้ไอคอนแอดออนแบบเริ่มต้น?")) return;
    await api("/api/pack_icon", { reset: true });
    refreshLogo();
    toast("กลับเป็นไอคอนเริ่มต้นแล้ว");
  }));

  // ─────────────────────────────────────────────────────────────
  // [4] path
  // ─────────────────────────────────────────────────────────────
  document.querySelectorAll("[data-pick]").forEach((b) => b.addEventListener("click", () => run(b, async () => {
    const input = $(b.dataset.pick);
    toast("เปิดหน้าต่างเลือกโฟลเดอร์แล้ว (ถ้าไม่เห็น ดูที่แถบงานด้านล่างจอ)");
    const r = await api("/api/pick_folder", { title: b.dataset.title, initial: input.value });
    if (r.path) input.value = r.path;
  })));
  $("pGameAuto").addEventListener("click", () => { $("pGame").value = ""; });
  $("savePaths").addEventListener("click", (e) => save({
    models_folder: $("pModels").value, output_folder: $("pOutput").value, minecraft_folder: $("pGame").value,
    copy_models: $("pCopy").checked,
  }, e.target));

  refreshLogo();
  drawIcon();
})();
