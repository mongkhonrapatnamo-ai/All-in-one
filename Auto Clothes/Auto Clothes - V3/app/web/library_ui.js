/* library_ui.js — (V3 28 ต.ค.) 📚 คลัง + 📦 นำเข้าทีละเยอะ + 🧊 เปิดใน Blockbench
 * ================================================================
 *  [1] แท็บ 📚 คลัง: .bbmodel ที่แยกไฟล์แล้ว / แอดออนที่นำเข้า (แยกกัน) -> โมเดลแต่ละตัว + รูป + อนิเมชั่นที่เชื่อมกัน
 *      ปุ่ม 🧊 เปิดใน Blockbench (ได้ทั้งโมเดล + รูป + อนิเมชั่น) / ➕ ทำเป็นไอเทม (ชนิด = ช่อง "ใส่ในโฟลเดอร์")
 *  [2] 📦 นำเข้าทีละเยอะ: โฟลเดอร์ในเครื่อง / zip / หลายไฟล์ -> แยกให้เอง (app/bulkimport.py)
 *  [3] ปุ่ม 🧊 ในหน้าไอเทม/ชุดในตู้ (window.AW.bbButtons)
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const { api, toast, run, esc, store } = window.AW;
  const readFile = (f) => new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = rej; r.readAsDataURL(f); });
  let loaded = false;

  // ─────────────────────────────────────────────────────────────
  // [1] คลัง
  // ─────────────────────────────────────────────────────────────
  async function load() {
    const box = $("libList");
    let L;
    try { L = await api("/api/lib"); } catch (e) { box.innerHTML = `<div class="emptylist">${esc(e.message)}</div>`; return; }
    loaded = true;
    const nAd = L.addons.reduce((a, x) => a + x.entries.length, 0);
    $("libBadge").textContent = L.bbmodel.length + nAd;
    let html = `<div class="lib-import">
        <div id="libDrop" class="drop" tabindex="0">ลาก <b>แอดออน</b> (.mcaddon .mcpack .zip) หรือ <b>.bbmodel</b> มาวาง = เก็บเข้าคลัง<br>
          <span class="muted">แอดออนเก็บแยกกันคนละโฟลเดอร์ · โมเดลเชื่อมกับรูป/อนิเมชั่นให้เอง · ยังไม่ใส่ในแอดออนจนกว่าจะกด ➕</span></div>
        <div class="btnrow"><button id="libPick">📂 เลือกโฟลเดอร์แอดออนในเครื่อง</button><button id="libOpenDir">📁 เปิดโฟลเดอร์คลัง</button></div>
        <input id="libInput" type="file" multiple accept=".zip,.mcaddon,.mcpack,.bbmodel,.json,.png" hidden>
      </div>`;
    const acts = (id, del) => `<span class="lib-acts"><button data-a="open" data-id="${esc(id)}" title="เปิดใน Blockbench (โมเดล + รูป + อนิเมชั่น)">🧊</button>` +
      `<button data-a="make" data-id="${esc(id)}" title="ทำเป็นไอเทม/ชุด (ชนิดตามช่อง 'ใส่ในโฟลเดอร์' ด้านล่าง)">➕</button>` +
      (del ? `<button data-a="del" data-id="${esc(id)}" title="ลบออกจากคลัง (ไปถังขยะ)">🗑</button>` : "") + `</span>`;
    html += `<div class="group-title">จาก .bbmodel (${L.bbmodel.length}) — แยกเป็นโมเดล / รูป / อนิเมชั่น ให้เอง</div>`;
    if (!L.bbmodel.length) html += `<div class="emptylist">ยังไม่มี — .bbmodel ที่เพิ่มเป็นไอเทม/ชุด หรือลากมาวางข้างบน จะมาอยู่ตรงนี้</div>`;
    for (const b of L.bbmodel) {
      const sub = b.error ? `⚠ ${esc(b.error)}` :
        `${b.textures.length ? "🖼 " + b.textures.length : "ไม่มีรูป"} · ${b.animations.length ? "🎞 " + b.animations.length : "ไม่มีอนิเมชั่น"} · ${b.in_library ? "อยู่ในคลัง" : b.source_ok ? "ของไอเทม/ชุด" : "ต้นฉบับถูกลบแล้ว"}`;
      html += `<div class="item lib-row" title="${esc(b.source)}"><div class="lib-txt"><div class="nm">${esc(b.name)}</div><div class="sub">${sub}</div></div>${acts(b.id, b.in_library || !b.source_ok)}</div>`;
    }
    for (const a of L.addons) {
      const c = a.counts || {};
      html += `<div class="group-title lib-addon">แอดออน: ${esc(a.name)} <span class="muted">(โมเดล ${c.models || 0} · อนิเมชั่น ${c.animations || 0} · รูป ${c.textures || 0})</span>
        <button data-a="folder" data-id="${esc(a.id)}" title="เปิดโฟลเดอร์ของแอดออนนี้">📁</button><button data-a="del" data-id="${esc(a.id)}" title="ลบแอดออนนี้ออกจากคลัง (ไปถังขยะ)">🗑</button></div>`;
      if (!a.entries.length) html += `<div class="emptylist">ไม่พบโมเดลในแอดออนนี้</div>`;
      for (const e of a.entries) {
        const short = e.geo.replace(/^geometry\./, "");
        html += `<div class="item lib-row" title="${esc(e.file)}"><div class="lib-txt"><div class="nm">${esc(short)}</div>
          <div class="sub">${e.owners.length ? esc(e.owners.join(", ")) + " · " : ""}${e.textures.length ? "🖼 " + e.textures.length : "ไม่มีรูป"} · ${e.animations ? "🎞 " + e.animations : "ไม่มีอนิเมชั่น"} · ${e.cubes} ลูกบาศก์</div></div>${acts(e.id, false)}</div>`;
      }
    }
    box.innerHTML = html;
    bindImport();
    box.querySelectorAll("button[data-a]").forEach((b) => b.addEventListener("click", (ev) => {
      ev.stopPropagation();
      const id = b.dataset.id;
      if (b.dataset.a === "open") run(b, async () => { const r = await api("/api/lib/open", { id }); toast("เปิดใน Blockbench แล้ว" + (r.notes && r.notes.length ? "\n" + r.notes.join("\n") : "")); });
      if (b.dataset.a === "folder") run(b, () => api("/api/lib/folder", { id }));
      if (b.dataset.a === "make") run(b, async () => {
        const target = $("upFolder").value;
        if (!confirm(`ทำเป็นไอเทม/ชุดในโฟลเดอร์ "${target}" ?\n(เปลี่ยนชนิดได้ที่ช่อง "ใส่ในโฟลเดอร์" ด้านล่าง)`)) return;
        const r = await api("/api/lib/make_item", { id, target });
        toast(`เพิ่มแล้ว: ${r.folder}`);
        await window.AW.poll();
      });
      if (b.dataset.a === "del") run(b, async () => {
        if (!confirm("ลบออกจากคลัง? (ย้ายไปถังขยะ กู้คืนได้)")) return;
        await api("/api/lib/delete", { id });
        toast("ลบแล้ว (อยู่ในถังขยะ)");
        await load();
      });
    }));
  }

  async function libImport(payload, label) {
    toast(`กำลังเก็บเข้าคลัง ${label}...`);
    await run(null, async () => {
      const r = await api("/api/lib/import", payload);
      toast(`เก็บเข้าคลังแล้ว: ${[...r.addons.map((a) => `แอดออน ${a.name} (${a.models} โมเดล)`), ...r.bbmodel.map((b) => `.bbmodel ${b}`)].join(", ")}`);
      await load();
    });
  }
  function bindImport() {
    const drop = $("libDrop");
    drop.addEventListener("click", () => $("libInput").click());
    ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
    ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
    drop.addEventListener("drop", async (e) => libImport({ files: await packFiles(await window.AW.collectDropped(e.dataTransfer)) }, "ไฟล์ที่ลากมา"));
    $("libInput").addEventListener("change", async (e) => { const l = [...e.target.files].map((f) => ({ file: f, path: f.name })); e.target.value = ""; libImport({ files: await packFiles(l) }, `${l.length} ไฟล์`); });
    $("libPick").onclick = (e) => run(e.target, async () => {
      const r = await api("/api/pick_folder", { title: "เลือกโฟลเดอร์แอดออนที่จะเก็บเข้าคลัง" });
      if (r.path) await libImport({ path: r.path }, r.path);
    });
    $("libOpenDir").onclick = (e) => run(e.target, () => api("/api/lib/folder", { id: "" }));
  }
  async function packFiles(list) {
    const out = [];
    for (const x of list) out.push({ name: x.file.name, path: x.path, data: await readFile(x.file) });
    return out;
  }

  // แท็บซ้าย: 🗡 ไอเทม / 👗 ตู้เสื้อผ้า / 📚 คลัง (wardrobe_ui.js สลับสองอันแรก)
  function showLib(on) {
    $("libList").classList.toggle("hidden", !on);
    if (on) load();
  }
  document.querySelectorAll("#modeTabs button").forEach((b) => b.addEventListener("click", () => showLib(b.dataset.m === "library")));
  if (store.get("mode", "items") === "library") {
    document.querySelectorAll("#modeTabs button").forEach((b) => b.classList.toggle("on", b.dataset.m === "library"));
    $("itemList").classList.add("hidden");
    $("wdList").classList.add("hidden");
    showLib(true);
  }

  // ─────────────────────────────────────────────────────────────
  // [2] 📦 นำเข้าทีละเยอะ
  // ─────────────────────────────────────────────────────────────
  function bulkReport(r) {
    const p = r.report;
    const lines = [];
    if (p.players.length) lines.push(`👗 โฟลเดอร์ผู้เล่น ${p.players.length} คน -> ตู้เสื้อผ้า (ล็อกชื่อ Xbox ${p.locked} ชุด)`);
    if (p.items.length) lines.push(`🗡 ไอเทม/ชุด ${p.items.length} ชิ้น`);
    if (p.addons.length) lines.push(`📚 แอดออน -> คลัง: ${p.addons.map((a) => `${a.name} (${a.models} โมเดล)`).join(", ")}`);
    if (p.skipped_count) lines.push(`ข้าม ${p.skipped_count} ไฟล์ที่ไม่ใช่โมเดล/รูป`);
    lines.push(...(p.notes || []).slice(0, 6));
    return lines.join("\n");
  }
  async function bulk(payload, label) {
    toast(`กำลังนำเข้า ${label}... (หลายไฟล์อาจใช้เวลาสักครู่)`);
    await run(null, async () => {
      const r = await api("/api/bulk_import", { ...payload, target: $("upFolder").value });
      toast("นำเข้าเสร็จ\n" + bulkReport(r));
      $("bulkLast").textContent = bulkReport(r);
      await window.AW.poll();
      if (loaded) load();
    });
  }
  window.AW.bulk = async (list) => bulk({ files: await packFiles(list) }, `${list.length} ไฟล์`);
  $("bulkPick").onclick = (e) => run(e.target, async () => {
    const r = await api("/api/pick_folder", { title: "เลือกโฟลเดอร์ที่จะนำเข้า (โฟลเดอร์ผู้เล่น / โมเดล / แอดออน)" });
    if (r.path) await bulk({ path: r.path }, r.path);
  });
  $("bulkFiles").onclick = () => $("bulkInput").click();
  $("bulkInput").addEventListener("change", async (e) => { const l = [...e.target.files].map((f) => ({ file: f, path: f.webkitRelativePath || f.name })); e.target.value = ""; window.AW.bulk(l); });

  // ─────────────────────────────────────────────────────────────
  // [3] 🧊 เปิดใน Blockbench (หน้าไอเทม / ชุดในตู้)
  // ─────────────────────────────────────────────────────────────
  // (V3 31 ต.ค.) ชุดในตู้: ปุ่มหลัก = ไฟล์รวมของที่โปรแกรมทำให้ (ผมฟิสิกส์ ตากระพริบ ตาเรืองแสง) แก้รูปแล้วเซฟ = ใช้ให้ทันที
  //   ปุ่ม 📄 = เปิดไฟล์ต้นฉบับ (ไว้แก้โมเดล/อนิเมชั่นของตัวเอง)
  window.AW.bbButtons = (kind, id, isBB) => (kind === "wd"
    ? `<button id="bbOpen" data-kind="${kind}" data-id="${esc(id)}" title="เปิดใน Blockbench: รวมผมฟิสิกส์ (อนิเมชั่น) + ตากระพริบ (รูปที่ 2) + ตาเรืองแสง ที่โปรแกรมทำให้ — แก้รูปแล้วเซฟ = ใช้ให้ทันที">🧊 เปิดใน Blockbench (รวมที่โปรแกรมทำ)</button>` +
      `<button id="bbOpenSrc" data-kind="${kind}" data-id="${esc(id)}" title="เปิดไฟล์ต้นฉบับของชุดนี้ (แก้โมเดล/อนิเมชั่นของตัวเอง)">📄 ไฟล์ต้นฉบับ</button>`
    : `<button id="bbOpen" data-kind="${kind}" data-id="${esc(id)}" title="เปิดใน Blockbench พร้อมรูป + อนิเมชั่นของชิ้นนี้">🧊 เปิดใน Blockbench</button>`) +
    (isBB ? "" : `<button id="bbAdopt" class="hidden" data-kind="${kind}" data-id="${esc(id)}" title="เอาไฟล์ที่แก้แล้วเซฟใน Blockbench มาใช้แทนโมเดลเดิม (ไฟล์เดิมเก็บไว้ในโฟลเดอร์ _ก่อนแก้ใน_Blockbench)">⬅ ใช้งานที่แก้ใน Blockbench</button>`);
  window.AW.bindBB = async () => {
    const b = $("bbOpen");
    if (!b) return;
    const q = { kind: b.dataset.kind, id: b.dataset.id };
    b.onclick = () => run(b, async () => {
      const r = await api("/api/bb_open", q);
      toast("เปิดใน Blockbench แล้ว" + (r.notes && r.notes.length ? "\n" + r.notes.join("\n") : ""));
      if (r.edited && $("bbAdopt")) $("bbAdopt").classList.remove("hidden");
    });
    const s = $("bbOpenSrc");
    if (s) s.onclick = () => run(s, async () => {
      const r = await api("/api/bb_open", { ...q, source: true });
      toast("เปิดไฟล์ต้นฉบับแล้ว" + (r.notes && r.notes.length ? "\n" + r.notes.join("\n") : ""));
    });
    const a = $("bbAdopt");
    if (!a) return;
    a.onclick = () => run(a, async () => {
      if (!confirm("เอาไฟล์ที่แก้ใน Blockbench มาใช้แทนโมเดลเดิม?\n(ไฟล์เดิมย้ายไปโฟลเดอร์ _ก่อนแก้ใน_Blockbench ไม่ได้ลบ)")) return;
      const r = await api("/api/bb_adopt", q);
      toast("ใช้งานที่แก้แล้ว: " + r.model);
      await window.AW.poll();
    });
    try { if ((await api(`/api/bb_status?kind=${q.kind}&id=${encodeURIComponent(q.id)}`)).edited) a.classList.remove("hidden"); } catch (e) { /* ไม่เป็นไร */ }
  };
})();
