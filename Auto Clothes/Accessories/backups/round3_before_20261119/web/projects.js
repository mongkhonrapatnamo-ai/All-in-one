/* projects.js — แถบตู้ (หลายโปรเจกต์ แต่ละตู้ = แอดออนแยก) แบบแถบโปรเจกต์ของ Wardrobe Studio
 *  สลับตู้: เซิร์ฟเวอร์บันทึกแล้วเริ่มโปรแกรมใหม่ (1-2 วินาที) -> หน้านี้รอจนกลับมาแล้วรีโหลดเอง
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const bar = $("projectBar");
  if (!bar || window.AW_PUBLIC) return;

  async function call(body) {
    const opt = body === undefined ? {} : {
      method: "POST", headers: { "Content-Type": "application/json", "X-AddonWeb": "1" }, body: JSON.stringify(body),
    };
    const r = await fetch("/api/projects", opt);
    let d = {};
    try { d = await r.json(); } catch (e) { /* ไม่ใช่ json */ }
    if (!r.ok) throw new Error(d.error || `HTTP ${r.status}`);
    return d;
  }
  function say(msg, err) {
    const t = $("toast");
    if (!t) { alert(msg); return; }
    t.textContent = msg;
    t.className = "toast" + (err ? " err" : "");
    setTimeout(() => t.classList.add("hidden"), err ? 7000 : 3500);
  }

  let data = null;
  function render(d) {
    data = d;
    if (!d.enabled) { bar.classList.add("hidden"); return; }
    bar.classList.remove("hidden");
    const cur = d.list.find((p) => p.id === d.active) || d.list[0];
    const idx = d.list.indexOf(cur) + 1;
    bar.style.setProperty("--pb-color", cur.color);
    $("pbDot").textContent = idx;
    $("pbName").textContent = cur.name;
    $("pbSub").textContent = `${cur.id === "main" ? "ตู้หลัก" : "ตู้ " + idx} · ID ไอเทม ${cur.namespace}: · มีทั้งหมด ${d.list.length} ตู้ · ${cur.root}`;
    const sel = $("pbSelect");
    sel.innerHTML = "";
    d.list.forEach((p, i) => {
      const o = document.createElement("option");
      o.value = p.id;
      o.textContent = `${i + 1}. ${p.name}${p.id === d.active ? "  (เปิดอยู่)" : ""}`;
      o.selected = p.id === d.active;
      sel.appendChild(o);
    });
    $("pbDelete").disabled = cur.id === "main";
    $("pbDelete").title = cur.id === "main" ? "ตู้หลักลบไม่ได้" : "ย้ายตู้นี้ไปถังขยะ (projects_trash) กู้คืนได้";
  }

  function busy(text) {
    const o = document.createElement("div");
    o.className = "pb-busy";
    o.textContent = text;
    document.body.appendChild(o);
    return o;
  }
  // รอโปรแกรมเปิดใหม่ (ตู้ใหม่) แล้วรีโหลดหน้า
  async function waitBack(pid) {
    const t0 = Date.now();
    await new Promise((r) => setTimeout(r, 1200));
    while (Date.now() - t0 < 60000) {
      try {
        const d = await call();
        if (d.active === pid) { location.reload(); return; }
      } catch (e) { /* ยังเปิดไม่เสร็จ */ }
      await new Promise((r) => setTimeout(r, 700));
    }
    location.reload();
  }
  async function switchTo(pid) {
    busy("กำลังสลับตู้... (โปรแกรมเริ่มใหม่ 1-2 วินาที)");
    try { await call({ action: "switch", id: pid }); } catch (e) { /* โปรแกรมปิดตัวก่อนตอบก็ได้ */ }
    waitBack(pid);
  }

  $("pbSelect").addEventListener("change", (e) => {
    const pid = e.target.value;
    if (!data || pid === data.active) return;
    switchTo(pid);
  });
  $("pbNew").addEventListener("click", async () => {
    const name = prompt("ชื่อตู้ใหม่ (= ชื่อแอดออนใหม่) เช่น ตู้ชุดนักเรียน");
    if (!name || !name.trim()) return;
    try {
      const d = await call({ action: "create", name: name.trim() });
      render(d);
      if (confirm(`สร้างตู้ "${name.trim()}" แล้ว (ไอดี ${d.id}:) — เปิดตู้นี้เลยไหม?`)) switchTo(d.id);
    } catch (e) { say(e.message, true); }
  });
  $("pbRename").addEventListener("click", async () => {
    const cur = data.list.find((p) => p.id === data.active);
    const name = prompt("ชื่อใหม่ของตู้นี้ (ชื่อแอดออนในเกมเปลี่ยนตาม)", cur ? cur.name : "");
    if (!name || !name.trim()) return;
    try { render(await call({ action: "rename", id: data.active, name: name.trim() })); say("เปลี่ยนชื่อแล้ว — กด ⟳ สร้างแอดออน เพื่อให้ชื่อในเกมเปลี่ยน"); }
    catch (e) { say(e.message, true); }
  });
  $("pbDelete").addEventListener("click", async () => {
    // ลบได้เฉพาะตู้ที่ไม่ได้เปิดอยู่ -> เลือกจากรายการ
    const others = data.list.filter((p) => p.id !== "main" && p.id !== data.active);
    if (!others.length) { say("ไม่มีตู้อื่นให้ลบ (ตู้หลัก/ตู้ที่เปิดอยู่ลบไม่ได้ — สลับไปตู้อื่นก่อน)", true); return; }
    const list = others.map((p, i) => `${i + 1}. ${p.name}`).join("\n");
    const n = parseInt(prompt(`ลบตู้ไหน? พิมพ์เลข (ย้ายไปถังขยะ projects_trash กู้คืนได้)\n${list}`) || "", 10);
    const p = others[n - 1];
    if (!p) return;
    if (!confirm(`ย้ายตู้ "${p.name}" ไปถังขยะ?`)) return;
    try { render(await call({ action: "delete", id: p.id })); say(`ย้าย "${p.name}" ไปถังขยะแล้ว`); }
    catch (e) { say(e.message, true); }
  });

  call().then(render).catch(() => bar.classList.add("hidden"));
  window.AW_PROJECTS = { switchTo, get: () => data };    // ให้กล่อง 🍒 โมเดลอก พาไปตู้ทดสอบได้
})();
