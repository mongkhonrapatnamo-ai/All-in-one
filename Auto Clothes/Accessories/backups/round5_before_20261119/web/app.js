/* app.js — การทำงานของหน้าเว็บ AddonWeb
 * ================================================================
 *  [1] เครื่องมือ: เรียก API, แจ้งเตือน, จำค่าในเบราว์เซอร์
 *  [2] สถานะ: ถามเซิร์ฟเวอร์ทุก 2 วินาที (build ใหม่ -> รีเฟรชรายการ + โมเดลเอง)
 *  [3] รายการไอเทมทางซ้าย
 *  [4] เลือกไอเทม -> โหลด 3D + แท็บ ตรวจสอบ / ค่าไอเทม / Bones
 *  [5] แถบเครื่องมือ 3D + อนิเมชั่น + ถ่ายไอคอน
 *  [6] อัปโหลดไฟล์
 *  [7] ปุ่มด้านบน
 *  [8] Log + Backup
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // ─────────────────────────────────────────────────────────────
  // [1] เครื่องมือ
  // ─────────────────────────────────────────────────────────────
  async function api(path, body) {
    const opt = body === undefined ? {} : {
      method: "POST", headers: { "Content-Type": "application/json", "X-AddonWeb": "1" }, body: JSON.stringify(body),
    };
    const r = await fetch(path, opt);
    let data = {};
    try { data = await r.json(); } catch (e) { /* ไม่ใช่ json */ }
    if (r.status === 401 && window.AW_PUBLIC) { location.href = "/auth"; throw new Error("กรุณาเข้าสู่ระบบ"); }
    if (r.status === 503 && window.AW_PUBLIC) { location.href = "/auth"; throw new Error(data.error || "เว็บปิดปรับปรุงชั่วคราว"); }
    if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
    return data;
  }
  // เว็บสาธารณะ (เปิดผ่านลิงก์ที่แชร์): ซ่อนปุ่มที่ใช้ได้เฉพาะบนเครื่องเจ้าของ (เปิดเกม/โฟลเดอร์/VS Code/ที่อยู่ไฟล์)
  if (window.AW_PUBLIC) document.body.classList.add("public");
  // มือถือ/ไอแพด: หน้าต่างเลือกไฟล์ของ iPhone/iPad ไม่รู้จัก .bbmodel (กดเลือกไม่ได้) -> เปิดให้เลือกได้ทุกไฟล์ เซิร์ฟเวอร์ตรวจชนิดไฟล์ให้อยู่แล้ว
  if (window.matchMedia && window.matchMedia("(pointer: coarse)").matches) {
    document.addEventListener("DOMContentLoaded", () => { const i = $("upInput"); if (i) i.removeAttribute("accept"); });
    const i = $("upInput"); if (i) i.removeAttribute("accept");
  }
  // มือถือ: ปุ่ม ⬆ กลับขึ้นบนสุด (โผล่เมื่อเลื่อนลงมาไกล)
  {
    const t = $("toTop");
    if (t) {
      const sync = () => t.classList.toggle("show", window.scrollY > 500);
      window.addEventListener("scroll", sync, { passive: true });
      t.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
      sync();
    }
  }
  let toastTimer = null;
  function toast(msg, isErr) {
    const t = $("toast");
    t.textContent = msg;
    t.className = "toast" + (isErr ? " err" : "");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.classList.add("hidden"), isErr ? 7000 : 3500);
  }
  const store = {
    get(k, d) { try { const v = localStorage.getItem("aw_" + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem("aw_" + k, JSON.stringify(v)); } catch (e) { /* ปิด storage */ } },
  };
  async function run(btn, fn) {
    if (btn) btn.disabled = true;
    try { return await fn(); } catch (e) { toast(e.message, true); } finally { if (btn) btn.disabled = false; }
  }
  function summaryToast(s) {
    if (!s) return;
    if (s.ok) { toast(`สร้างแอดออนเสร็จ v${s.version.join(".")} — ใส่ได้ ${s.built}/${s.items} ชิ้น`); window.AW?.celebrate?.(); }
    else toast("สร้างไม่สำเร็จ (แอดออนเดิมยังอยู่):\n" + (s.errors || []).join("\n"), true);
  }

  // ─────────────────────────────────────────────────────────────
  // [2] สถานะ
  // ─────────────────────────────────────────────────────────────
  const S = { state: null, sel: store.get("sel", null), item: null, lastBuild: null, mirror: false };
  const viewer = new AddonViewer.Viewer($("view"));
  AddonViewer.instance = viewer;          // ไว้ดีบักในคอนโซลเบราว์เซอร์

  const hooks = { state: [], itemSelected: [] };     // ให้ wardrobe_ui.js / fx.js มาเกาะ

  async function poll() {
    try {
      const st = await api("/api/state");
      S.state = st;
      renderTop(st);
      const bt = st.summary ? st.summary.time : 0;
      const changed = bt !== S.lastBuild;
      if (changed) {
        S.lastBuild = bt;
        renderList(st);
        if (S.sel && st.items.some((i) => i.id === S.sel)) await selectItem(S.sel, true);
        else if (S.sel) { S.sel = null; clearItem(); }
        // เข้าเว็บครั้งแรก ยังไม่ได้เลือกอะไร -> เปิดตัวอย่างหัวสมูทให้ดูเลย (ท่าหันหัว)
        const example = st.items.find((i) => i.smooth && i.status !== "error");
        if (!S.sel && !S.wdCurrent && !S.autoPicked && example && store.get("mode", "items") !== "wardrobe") {
          S.autoPicked = true;
          setSeg("poseSeg", "look"); viewer.pose = "look";
          await selectItem(example.id);
        }
      }
      for (const h of hooks.state) { try { await h(st, changed); } catch (e) { console.warn(e); } }
    } catch (e) {
      $("buildStatus").textContent = "ติดต่อโปรแกรมไม่ได้ — หน้าต่างดำ (START.bat) ปิดไปหรือเปล่า?";
      $("buildStatus").className = "status err";
    }
  }

  function renderTop(st) {
    $("addonName").textContent = `· ${st.addon_name} (${st.namespace}:)`;
    const el = $("buildStatus");
    const s = st.summary;
    if (st.building) { el.textContent = "กำลังสร้างแอดออน..."; el.className = "status busy"; }
    else if (!s) { el.textContent = "ยังไม่ได้สร้าง"; el.className = "status muted"; }
    else if (s.ok) {
      const c = s.counts || {};
      el.textContent = `สร้างล่าสุด ${new Date(s.time * 1000).toLocaleTimeString()} · v${s.version.join(".")} · ใส่ได้ ${s.built}/${s.items} ชิ้น` +
        (c.warn ? ` · เตือน ${c.warn}` : "") + (c.error ? ` · พัง ${c.error}` : "") + (st.auto_build ? " · สร้างอัตโนมัติเปิดอยู่" : "");
      el.className = "status " + (c.error ? "err" : "ok");
    } else { el.textContent = "สร้างล่าสุดไม่สำเร็จ — ดู Log ด้านล่าง (แอดออนเดิมยังอยู่)"; el.className = "status err"; }
    const noGame = !(st.paths && st.paths.com_mojang && st.paths.com_mojang.length);
    $("btnGame").disabled = noGame || st.building;
    if (noGame) $("btnGame").title = "ไม่พบโฟลเดอร์ของ Minecraft ในเครื่องนี้";
    renderPaths(st);
    // ตัวเลือกโฟลเดอร์อัปโหลด
    const sel = $("upFolder");
    const cur = sel.value || store.get("upFolder", "hat");
    // ตู้เสื้อผ้า: โชว์ชื่อหมวดที่ตั้งเองต่อท้าย เช่น "wardrobe/head2 — ทรงผม"
    const wdLabel = {};
    for (const c of st.wardrobe_cat_list || []) wdLabel["wardrobe/" + c.folder] = c.label;
    wdLabel["chest_model"] = "🍒 อก (ตู้เสื้อผ้า หมวด อก + ไอเทมอก)";
    const want = st.upload_targets.join("|") + "|" + JSON.stringify(wdLabel);
    if (sel.dataset.v !== want) {
      sel.dataset.v = want;
      sel.innerHTML = st.upload_targets.map((t) => `<option value="${esc(t)}">${esc(t)}${wdLabel[t] ? " — " + esc(wdLabel[t]) : ""}</option>`).join("");
      sel.value = st.upload_targets.includes(cur) ? cur : "hat";
    }
  }

  // ─────────────────────────────────────────────────────────────
  // [3] รายการไอเทม
  // ─────────────────────────────────────────────────────────────
  const GROUPS = [["helmet", "หมวก (hat)"], ["chestplate", "เสื้อ (chest)"], ["leggings", "กางเกง (pants)"], ["boots", "รองเท้า (boots)"],
    ["offhand", "ชุดช่องโล่ (shield / offhand)"]];
  function iconUrl(it) {
    if (it.icon_source === "file") return `/api/texture?kind=icon&id=${encodeURIComponent(it.id)}&t=${S.lastBuild}`;
    if (it.icon_source === "auto") return `/api/icon_file?id=${encodeURIComponent(it.id)}&t=${S.lastBuild}`;
    return null;
  }
  function renderList(st) {
    const box = $("itemList");
    $("countBadge").textContent = st.items.length;
    const warns = (st.summary && st.summary.scan_warnings) || [];
    $("scanWarnings").innerHTML = warns.map((w) => `<div class="scanwarn">${esc(w)}</div>`).join("");
    if (!st.items.length) {
      box.innerHTML = `<div class="emptylist">ตู้นี้ยังไม่มีไอเทม — ลากไฟล์มาวางที่ <b>เพิ่มโมเดลใหม่</b> ด้านล่าง หรือก๊อปใส่โฟลเดอร์<br><code>${esc(st.models_folder)}</code>
        <br><span class="muted">🍒 กล่องโมเดลอกด้านบน = ใส่ "อก" อย่างเดียว · ของอยู่ตู้อื่น? เลือกตู้ที่แถบสีด้านบน หรือปุ่ม "เปิดตู้ ..." ในกล่อง 🍒</span></div>`;
      return;
    }
    const sections = [];
    for (const [kind, label] of GROUPS) sections.push([label, st.items.filter((i) => i.kind === kind)]);
    const weapons = st.items.filter((i) => i.group === "weapon");
    const types = [...new Set(weapons.map((i) => i.type_label))];
    for (const t of types) sections.push([`อาวุธ · ${t}`, weapons.filter((i) => i.type_label === t)]);
    let html = "";
    for (const [label, list] of sections) {
      if (!list.length) continue;
      html += `<div class="group-title">${esc(label)}</div>`;
      for (const it of list) {
        const ic = iconUrl(it);
        html += `<div class="item${it.id === S.sel ? " sel" : ""}" data-id="${esc(it.id)}" title="${esc(it.rel)}">
          ${ic ? `<img src="${ic}" alt="">` : `<span style="width:24px"></span>`}
          <div><div class="nm">${esc(it.name)}</div><div class="sub">${esc(it.full_id)} · ${esc(it.kind_label)}</div></div>
          <span class="dot ${esc(it.status)}" title="${esc(statusText(it.status))}"></span>
          <button class="rowdel" data-id="${esc(it.id)}" data-name="${esc(it.name)}" title="ลบเฉพาะชิ้นนี้ (สำรองไว้ก่อน ย้อนกลับได้ที่แท็บ Backup)">🗑</button></div>`;
      }
    }
    box.innerHTML = html;
    box.querySelectorAll(".item").forEach((el) => el.addEventListener("click", () => selectItem(el.dataset.id)));
    box.querySelectorAll(".rowdel").forEach((b) => b.addEventListener("click", (ev) => {
      ev.stopPropagation();                         // ไม่ให้เปิดชิ้นนี้ตอนกดลบ
      run(b, () => deleteModel("item", b.dataset.id, b.dataset.name));
    }));
  }
  const statusText = (s) => ({ ok: "พร้อมใช้", warn: "ใช้ได้ แต่มีข้อเตือน", error: "พัง — ไม่ได้ใส่ในแอดออน", disabled: "ปิดไว้" }[s] || s);

  // ─────────────────────────────────────────────────────────────
  // [4] เลือกไอเทม
  // ─────────────────────────────────────────────────────────────
  const EMPTY_TEXT = $("emptyView").textContent;    // ข้อความเดิมของจอว่าง (เว็บ 1 / เว็บ 2 ไม่เหมือนกัน)
  function clearItem() {
    viewer.clearItem();
    viewer.resetCamera();                          // ไม่ค้างมุมซูมของชิ้นเดิม (ผู้ใช้ 19 พ.ย. 2026: เพิ่มโบว์แล้วจอเห็นตัวใหญ่เต็มจอ)
    $("emptyView").textContent = EMPTY_TEXT;
    $("emptyView").classList.remove("hidden", "top");
    $("itemHead").innerHTML = "ยังไม่ได้เลือกไอเทม";
    $("itemHead").className = "item-head muted";
    for (const t of ["check", "stats", "bones"]) $("tab-" + t).innerHTML = "";
    $("animSel").innerHTML = "";
  }

  async function selectItem(id, keepView) {
    S.sel = id;
    S.wdCurrent = null;
    store.set("sel", id);
    $("itemPanel").classList.remove("hidden");
    $("wdPanel").classList.add("hidden");
    $("wd-set").innerHTML = "";                    // ฟอร์มของตู้เสื้อผ้า (id ซ้ำกับของไอเทม)
    for (const h of hooks.itemSelected) h();
    document.querySelectorAll(".item").forEach((el) => el.classList.toggle("sel", el.dataset.id === id));
    let data;
    try { data = await api("/api/item?id=" + encodeURIComponent(id)); } catch (e) { toast(e.message, true); return; }
    S.item = data;
    const prevAnim = keepView ? $("animSel").value : null;
    const canMirror = !!(data.preview && data.preview.mirror);
    if (!canMirror) S.mirror = false;
    $("handSeg").classList.toggle("hidden", data.group !== "weapon");
    setSeg("handSeg", S.mirror ? "1" : "0");
    await viewer.loadItem(data, `/api/texture?id=${encodeURIComponent(id)}&t=${S.lastBuild}`, S.mirror);
    updateSmoothUI(data);
    $("emptyView").classList.toggle("hidden", !!data.preview);
    if (!data.preview) {
      $("emptyView").textContent = "ชิ้นนี้ยังใช้ไม่ได้ — ดูผลตรวจทางขวา";
      $("emptyView").classList.add("top");
      viewer.resetCamera();
    } else { $("emptyView").textContent = EMPTY_TEXT; $("emptyView").classList.remove("top"); }
    // อนิเมชั่น
    const names = data.preview ? Object.keys(data.preview.animations) : [];
    $("animSel").innerHTML = `<option value="">(ไม่มีอนิเมชั่น)</option>` + names.map((n) => `<option>${esc(n)}</option>`).join("");
    const pick = prevAnim && names.includes(prevAnim) ? prevAnim : names[0] || "";
    $("animSel").value = pick;
    viewer.setAnimation(pick);
    updateAnimMode();
    renderHead(data);
    renderCheck(data);
    renderStats(data);
    renderBones(data);
    // ยังไม่มีไอคอน -> ถ่ายให้อัตโนมัติ 1 ครั้ง
    if (data.icon_source === "fallback" && data.preview && data.preview.texture && data.status !== "error" && !S.autoIconTried?.[id]) {
      S.autoIconTried = S.autoIconTried || {};
      S.autoIconTried[id] = true;
      setTimeout(() => { if (S.sel === id) saveIcon(true); }, 700);
    }
  }

  // 🌀 หัวสมูท: ปุ่มเทียบ เปิด/ปิด + ป้ายบอกค่า บนจอ 3D
  function updateSmoothUI(d) {
    const sh = d && d.preview && d.preview.smooth_head;
    $("smoothBox").classList.toggle("hidden", !sh);
    viewer.smoothOff = !!sh && !$("chkSmooth").checked;
    const info = $("smoothInfo");
    info.classList.toggle("hidden", !sh);
    if (sh) {
      const what = d.preview.smooth_whole ? "ทั้งหัว" : "หมวก";
      info.innerHTML = `🌀 หัวสมูท · ${what}หันตาม ${Math.round(sh.strength * 100)}% · หน่วง ${sh.delay}` +
        (["look", "mouse"].includes(viewer.pose) ? "" : `<br><span class="muted">กดท่า <b>หันหัว</b> หรือ <b>มองตามเมาส์</b> เพื่อดู</span>`);
    }
  }
  $("chkSmooth").addEventListener("change", () => updateSmoothUI(S.item || S.wdCurrent));

  function renderHead(d) {
    const h = $("itemHead");
    h.className = "item-head";
    h.innerHTML = `<div class="big">${esc(d.name)}</div>
      <div class="muted">${esc(d.full_id)} · ${esc(d.kind_label)}${d.group === "weapon" ? " · โฟลเดอร์ " + esc(d.type_label) : ""}</div>
      <div class="muted mono">${esc(d.rel)}</div>
      <div style="margin-top:4px"><span class="dot ${esc(d.status)}" style="display:inline-block;margin:0 4px 0 0"></span>${esc(statusText(d.status))}</div>`;
  }

  const LV = { error: ["error", "พัง"], warn: ["warn", "เตือน"], fix: ["fix", "แก้ให้แล้ว"], info: ["info", "ข้อมูล"] };
  function renderCheck(d) {
    const order = ["error", "warn", "fix", "info"];
    const rep = [...d.report].sort((a, b) => order.indexOf(a.level) - order.indexOf(b.level));
    const bad = rep.filter((r) => r.level === "error" || r.level === "warn").length;
    let html = bad ? "" : `<div class="allgood">✔ ไม่พบปัญหา — โมเดลนี้พร้อมใช้ในเกม</div>`;
    if (d.preview) html += `<div class="muted" style="margin:4px 0 8px">${d.preview.cubes} ลูกบาศก์ · ${d.preview.bones_count} bones · รูป ${d.preview.texture_width}x${d.preview.texture_height}${d.anim_files && d.anim_files.length ? " · อนิเมชั่นจาก " + esc(d.anim_files.join(", ")) : ""}</div>`;
    html += rep.map((r) => `<div class="rep"><span class="lv ${LV[r.level][0]}">${LV[r.level][1]}</span><span>${esc(r.msg)}</span></div>`).join("");
    html += window.AW_CHESTFIT ? window.AW_CHESTFIT.toChestBox(d) : "";
    html += `<p class="muted" style="font-size:12px">"แก้ให้แล้ว" = โปรแกรมแก้ในแอดออนให้เอง (ไฟล์ต้นฉบับของคุณไม่ถูกแตะ) · กรอบแดงในจอ 3D = ลูกบาศก์ที่ UV มีปัญหา</p>`;
    $("tab-check").innerHTML = html;
    if (window.AW_CHESTFIT) window.AW_CHESTFIT.bindToChest(d, "item");
  }

  const fx = (list) => (list && list.length ? list.map((e) => `${e.effect} ${e.amplifier + 1}${e.ticks ? ` (${(e.ticks / 20).toFixed(1)} วิ)` : ""}`).join(", ") : "-");
  function renderStats(d) {
    const s = d.settings || {};
    const rows = [["ชื่อในเกม", esc(s.name)], ["ID (ใช้กับคำสั่ง /give)", `<code>${esc(d.full_id)}</code>`], ["ชนิด", esc(d.kind_label)]];
    if (d.group === "armor") {
      rows.push(["ป้องกัน", esc(s.protection)], ["บัพตอนใส่", esc(fx(s.effects_while_worn))]);
      const h = s.when_hurt || {};
      rows.push(["ตอนโดนตี", esc(`ตัวเอง: ${fx(h.effects_to_self)} / คนตี: ${fx(h.effects_to_attacker)}${h.commands && h.commands.length ? ` / คำสั่ง ${h.commands.length}` : ""}`)]);
      rows.push(["ซ่อนชั้นสกิน", s.hide_skin_layer ? "ใช่" : "ไม่"], ["โชว์ตอนถือในมือ", s.show_in_hand ? "ใช่" : "ไม่ (ซ่อน)"],
        ["แขนมุมบุคคลที่ 1", s.first_person_arms === false ? "แขนสกิน" : "แขนของโมเดล"]);
    } else {
      rows.push(["ดาเมจ", esc(s.damage)], ["ถือมือซ้ายได้", s.offhand ? "ได้" : "ไม่ได้"], ["บัพตอนถือ", esc(fx(s.effects_while_held))]);
      const o = s.on_hit || {};
      const extra = [];
      if (o.set_fire_seconds) extra.push(`เผา ${o.set_fire_seconds} วิ`);
      if (o.heal_attacker) extra.push(`ดูดเลือด ${o.heal_attacker}`);
      if (o.lightning) extra.push("ฟ้าผ่า");
      if (o.commands && o.commands.length) extra.push(`คำสั่ง ${o.commands.length}`);
      if (o.commands_on_target && o.commands_on_target.length) extra.push(`คำสั่งใส่ศัตรู ${o.commands_on_target.length}`);
      rows.push(["ตอนตีโดน", esc(`${fx(o.effects)}${extra.length ? " · " + extra.join(" · ") : ""} (โอกาส ${o.chance}%)`)]);
      if (s.shoot) rows.push(["ยิง", esc(`${s.shoot.ammo} · ง้าง ${s.shoot.draw_seconds} วิ`)]);
      if (d.designed_hand) rows.push(["ออกแบบไว้ที่", d.designed_hand === "rightArm" ? "แขนขวา (มือหลัก)" : "แขนซ้าย (มือรอง)"]);
    }
    rows.push(["ความทน", s.durability ? esc(s.durability) : "ไม่มีวันพัง"], ["ซ่อมด้วย", esc((s.repair_items || []).join(", ") || "-")],
      ["เอนชานต์ได้", s.enchantable ? "ได้" : "ไม่ได้"], ["เรืองแสง", s.glint ? "ใช่" : "ไม่"], ["สีชื่อ", esc(s.name_color || "ปกติ")]);
    if (s.block && s.block.enabled) {
      const w = { sneak: "ย่อตัว (Shift)", use: "กดคลิกขวาค้าง", both: "ย่อตัว หรือ กดคลิกขวาค้าง" }[s.block.when] || s.block.when;
      rows.splice(4, 0, ["กันแบบโล่", esc(`${w} · กันด้านหน้า ${s.block.angle}° · กัน ${s.block.block_percent}%`)]);
    }
    $("tab-stats").innerHTML = `<div class="rename">
        <label>ชื่อในเกม (ไทยได้)<span class="row"><input id="inName" maxlength="60" value="${esc(s.name)}"><button id="btnName">บันทึก</button></span></label>
        <label>ID / ชื่อไฟล์ (a-z 0-9 _)<span class="row"><input id="inId" maxlength="40" value="${esc(d.id)}"><button id="btnId">เปลี่ยน</button></span></label>
      </div>
      ${d.group === "armor" && window.AW_CHESTFIT ? window.AW_CHESTFIT.fitForm(s.chest_fit, d.chest_fit) : ""}
      ${d.group === "armor" && window.AW_CHESTFIT ? window.AW_CHESTFIT.neckForm(s.neck_follow, d.neck) : ""}
      ${d.group === "armor" && window.AW_CHESTFIT ? window.AW_CHESTFIT.armorHideForm(s.hide_under_armor, d.armor_hide_info) : ""}
      ${valuesForm(d, s)}
      ${d.group === "armor" ? smoothForm(s.smooth_head || {}) : ""}
      ${d.group === "armor" && d.preview && (d.preview.skin_bones || d.preview.cover) ? armorForm(s.skin_follow_armor !== false, s.skin_follow_items || [], s.fit_body) : ""}
      ${hiddenForm(s, d.rel)}
      ${glowForm(!!s.glow_alpha)}
      ${motionForm(s, d.chain)}
      ${d.group === "armor" && window.AW_CHEST ? window.AW_CHEST.chestForm(s.chest_bounce || {}, d.chest || {}) : ""}
      ${d.group === "armor" ? hideForm(s.hide_parts || []) : ""}
      ${d.group === "armor" ? ownerForm(s.owner_lock || {}) : ""}
      <div class="btnrow">
        <button class="primary" id="btnEdit">✎ แก้ค่าใน VS Code</button>
        <button id="btnFolder">📁 เปิดโฟลเดอร์</button>
        <button id="btnDel" class="danger" title="ลบไฟล์ของชิ้นนี้ (สำรองไว้ก่อน ย้อนกลับได้ที่แท็บ Backup)">🗑 ลบชิ้นนี้</button></div>
      <table class="stats">${rows.map(([a, b]) => `<tr><td>${a}</td><td>${b}</td></tr>`).join("")}</table>
      <p class="muted" style="font-size:12px">ไฟล์ตั้งค่า: <code>${esc(d.config)}</code><br>แก้แล้วกด Ctrl+S — เว็บจะสร้างแอดออนใหม่และอัปเดตหน้านี้เอง
      <br>ทดสอบในเกม: <code>/give @s ${esc(d.full_id)}</code></p>`;
    if (d.group === "armor") bindSmoothForm((sh) => api("/api/item_set", { id: d.id, smooth_head: sh }));
    if (d.group === "armor" && window.AW_CHESTFIT)          // 🍒 ฟิกกับโมเดลอก (ช่องโมเดลอกด้านบนซ้าย)
      window.AW_CHESTFIT.bindFitForm((m) => api("/api/item_set", { id: d.id, values: { chest_fit: m } }), s.chest_fit);
    if (d.group === "armor" && window.AW_CHESTFIT)
      window.AW_CHESTFIT.bindNeckForm((m) => api("/api/item_set", { id: d.id, values: { neck_follow: m } }), s.neck_follow);
    if (d.group === "armor" && window.AW_CHESTFIT)
      window.AW_CHESTFIT.bindArmorHideForm((m) => api("/api/item_set", { id: d.id, values: { hide_under_armor: m } }), s.hide_under_armor);
    if (d.group === "armor") bindHideForm((hp) => api("/api/item_set", { id: d.id, hide_parts: hp }));
    if (d.group === "armor") bindOwnerForm((ol) => api("/api/item_set", { id: d.id, values: { owner_lock: ol } }));
    if (d.group === "armor" && window.AW_CHEST && $("cbSave"))
      window.AW_CHEST.bindChestForm((cb) => api("/api/item_set", { id: d.id, values: { chest_bounce: cb } }));
    bindGlowForm((on) => api("/api/item_set", { id: d.id, glow_alpha: on }));
    bindHiddenForm((on, keep) => api("/api/item_set", { id: d.id, values: { include_hidden: on, keep_hidden: keep } }));
    bindValuesForm(d, s, (values) => api("/api/item_set", { id: d.id, values }));
    if ($("afSave")) bindArmorForm((on, ext, fit) => api("/api/item_set", { id: d.id, values: { skin_follow_armor: on, fit_body: fit, ...(ext ? { skin_follow_items: ext } : {}) } }));
    bindMotionForm((hair, blink, look) => api("/api/item_set", { id: d.id, hair_physics: hair, blink, eye_look: look }),
      (part) => api("/api/inject_template", { kind: "item", id: d.id, part }));
    $("btnDel").onclick = (e) => run(e.target, () => deleteModel("item", d.id, d.name));
    $("btnEdit").onclick = (e) => run(e.target, () => api("/api/open", { target: "item", id: d.id }).then(() => toast("เปิด VS Code แล้ว")));
    $("btnFolder").onclick = (e) => run(e.target, () => api("/api/open", { target: "item_folder", id: d.id }));
    $("btnName").onclick = (e) => run(e.target, async () => {
      const name = $("inName").value.trim();
      if (!name || name === s.name) return;
      await api("/api/rename", { id: d.id, name });
      toast(`เปลี่ยนชื่อเป็น "${name}" แล้ว — สร้างแอดออนใหม่ให้แล้ว`);
      await poll();
    });
    $("inName").addEventListener("keydown", (ev) => { if (ev.key === "Enter") $("btnName").click(); });
    $("btnId").onclick = (e) => run(e.target, async () => {
      const nid = $("inId").value.trim().toLowerCase();
      if (!nid || nid === d.id) return;
      if (!confirm(`เปลี่ยน ID ${d.full_id} -> ${d.full_id.split(":")[0]}:${nid} ?\n\nไฟล์โมเดล/รูป/อนิเมชั่น/ตั้งค่า จะถูกเปลี่ยนชื่อตาม (สำรองไว้ให้ก่อน)\nของชิ้นเดิมที่อยู่ในโลกเก่าจะหายไป เพราะเป็นไอเทมคนละ ID`)) return;
      const r = await api("/api/rename", { id: d.id, new_id: nid });
      S.sel = r.id;
      store.set("sel", r.id);
      S.lastBuild = null;
      toast(`เปลี่ยน ID เป็น ${r.id} แล้ว`);
      await poll();
    });
  }

  // ฟอร์มหัวสมูท — ทุกช่อง (หมวก/เสื้อ/กางเกง/รองเท้า/ชุดช่องโล่) + ตู้เสื้อผ้าทุกหมวด · วางไว้บนสุดให้หาเจอง่าย
  function smoothForm(sh) {
    return `<div class="smooth-form">
      <label class="chk"><input type="checkbox" id="shOn" ${sh.enabled ? "checked" : ""}> 🌀 หัวสมูท (หัวค่อย ๆ หันตามมุมมอง แบบ Figura)</label>
      <div class="muted" style="font-size:12px">ใช้ได้ทุกช่อง + ตู้เสื้อผ้า · โมเดลมี bone <code>head</code> = หัวของโมเดลหัน / ไม่มี = ทั้งหัวของตัวละครหัน ·
        ใส่หลายชิ้นที่เปิดพร้อมกัน = ใช้ชิ้นแรก ไม่หมุนซ้ำ</div>
      <label>หันตาม <span class="muted" id="shStrV"></span><input type="range" id="shStr" min="0.2" max="1" step="0.05" value="${sh.strength ?? 0.6}"></label>
      <label>หน่วง (ยิ่งมากยิ่งช้า) <span class="muted" id="shDelV"></span><input type="range" id="shDel" min="2" max="40" step="1" value="${sh.delay ?? 20}"></label>
      <label>เอียงคอตอนหัน <span class="muted" id="shTiltV"></span><input type="range" id="shTilt" min="0" max="0.6" step="0.05" value="${sh.tilt ?? 0.2}"></label>
      <div class="btnrow"><button class="primary" id="shSave">💾 บันทึกหัวสมูท</button>
        <span class="muted" style="font-size:12px">ดูผลในจอ 3D: ท่า "หันหัว" / "มองตามเมาส์"</span></div></div>`;
  }
  function bindSmoothForm(save) {
    const upd = () => {
      $("shStrV").textContent = Math.round($("shStr").value * 100) + "%";
      $("shDelV").textContent = $("shDel").value;
      $("shTiltV").textContent = (+$("shTilt").value).toFixed(2);
    };
    for (const k of ["shStr", "shDel", "shTilt"]) $(k).addEventListener("input", upd);
    upd();
    $("shSave").onclick = (e) => run(e.target, async () => {
      const r = await save({ enabled: $("shOn").checked, strength: +$("shStr").value, delay: +$("shDel").value, tilt: +$("shTilt").value });
      summaryToast(r.summary);
      if (!["look", "mouse"].includes(viewer.pose) && $("shOn").checked) { setSeg("poseSeg", "mouse"); viewer.pose = "mouse"; store.set("pose", "mouse"); }
      await poll();
    });
  }

  // ✨ เรืองแสงแบบเทมเพลต — ใส่แค่โค้ด (วัสดุ entity_emissive_alpha) ตรงไหนเรืองแสง ผู้ใช้ลบใน Texture เอง
  function glowForm(on) {
    return `<div class="smooth-form">
      <label class="chk"><input type="checkbox" id="gaOn" ${on ? "checked" : ""}> ✨ ตา/ลายเรืองแสง (entity_emissive_alpha แบบเทมเพลต)</label>
      <div class="muted" style="font-size:12px">ทำในรูปเอง (แบบในคลิป): Blockbench > ยางลบ ตั้ง <b>Opacity ~239</b> (ไม่ใช่ 255) แล้วลบตรงตา
        = จางนิดเดียว สียังอยู่ -> เรืองแสงด้วยสีตัวเอง · ลบด้วย 255 = สีหาย เป็นรูเฉย ๆ · ดูผลตอนกลางคืน
        · มีไฟล์ <code>ชื่อ_mer.png</code> ข้างรูป = เรืองแสงในโหมด RTX/Vibrant Visuals ด้วย · ดูในเว็บ: ติ๊ก 🌙 มืด</div>
      <div class="btnrow"><button class="primary" id="gaSave">💾 บันทึก</button></div></div>`;
  }
  // 🎮 ล็อกเจ้าของ (ชื่อผู้เล่น Xbox): คนอื่นใส่ไม่ได้ — ใส่แล้วสคริปต์ถอดออกเอง
  function ownerForm(ol) {
    return `<div class="smooth-form">
      <label class="chk"><input type="checkbox" id="olOn" ${ol.enabled ? "checked" : ""}> 🎮 ล็อกเจ้าของ (Xbox) — ใส่ได้เฉพาะชื่อที่ใส่ไว้</label>
      <label>ชื่อผู้เล่น Xbox (gamertag) หลายชื่อคั่นด้วย ,<input id="olNames" maxlength="300" placeholder="ว่าง = ใช้ชื่อจาก ⚙ ตั้งค่าแอดออน" value="${esc((ol.owners || []).join(", "))}"></label>
      <div class="muted" style="font-size:12px">คนอื่นใส่ชิ้นนี้ -> ถอดออกคืนเข้ากระเป๋าทันที + ขึ้นข้อความ 🔒 ·
        ตัวพิมพ์เล็ก/ใหญ่ ช่องว่าง และ # ไม่มีผล (Name#1234 = Name1234) · ล็อกทุกชิ้นพร้อมกันได้ที่ ⚙ ตั้งค่าแอดออน</div>
      <div class="btnrow"><button class="primary" id="olSave">💾 บันทึก</button></div></div>`;
  }
  function bindOwnerForm(save) {
    $("olSave").onclick = (e) => run(e.target, async () => {
      const owners = $("olNames").value.split(",").map((x) => x.trim()).filter(Boolean);
      const r = await save({ enabled: $("olOn").checked, owners });
      summaryToast(r.summary);
      await poll();
    });
  }
  function bindGlowForm(save) {
    $("gaSave").onclick = (e) => run(e.target, async () => {
      const r = await save($("gaOn").checked);
      summaryToast(r.summary);
      if ($("gaOn").checked && !$("chkDark").checked) { $("chkDark").checked = true; viewer.setDark(true); }
      await poll();
    });
  }

  // ⚙ ค่าไอเทม: ติ๊ก = เปิดใช้ค่านั้น / ไม่ติ๊ก = ปิด (บันทึกลง .item.json ให้ ไม่ต้องเปิดโค้ด)
  const NAME_COLORS = ["", "gold", "yellow", "green", "aqua", "red", "light_purple", "white", "gray", "dark_red", "dark_green", "dark_aqua", "dark_blue", "dark_purple", "blue"];
  const effText = (list, time) => (list || []).map((e) => `${e.effect} ${e.amplifier + 1}${time && e.ticks ? " " + +(e.ticks / 20).toFixed(2) : ""}`).join("\n");
  function parseEffects(txt, time) {
    const out = [];
    for (const line of String(txt || "").split("\n")) {
      const p = line.trim().split(/\s+/).filter(Boolean);
      if (!p.length) continue;
      const e = { effect: p[0].replace(/^minecraft:/, "").toLowerCase(), level: Math.max(1, parseInt(p[1], 10) || 1) };
      if (time) e.seconds = Math.max(0.05, parseFloat(p[2]) || 5);
      out.push(e);
    }
    return out;
  }
  const lines = (txt) => String(txt || "").split("\n").map((x) => x.trim()).filter(Boolean);
  function valuesForm(d, s) {
    const armor = d.group === "armor";
    const ck = (id, on) => `<input type="checkbox" id="${id}" ${on ? "checked" : ""}>`;
    const nu = (id, v, mn, mx, st) => `<input type="number" id="${id}" value="${v}" min="${mn}" max="${mx}" step="${st || 1}" style="width:76px">`;
    const ta = (id, v, ph) => `<textarea id="${id}" rows="2" placeholder="${esc(ph)}" style="width:100%">${esc(v)}</textarea>`;
    const row = (inner) => `<div class="vrow">${inner}</div>`;
    const h = s.when_hurt || {}, o = s.on_hit || {}, b = s.block || {};
    let html = `<details class="smooth-form" open><summary><b>⚙ ค่าไอเทม</b> <span class="muted" style="font-size:12px">ติ๊ก = เปิดใช้ · ไม่ติ๊ก = ปิด</span></summary>`;
    if (armor) html += row(`<label class="chk">${ck("vProt", s.protection > 0)} ค่าป้องกัน</label> ${nu("vProtN", s.protection || 3, 0, 1000)}`);
    else html += row(`<label class="chk">${ck("vDmg", s.damage > 0)} ดาเมจตอนตี</label> ${nu("vDmgN", s.damage || 7, 0, 100000)}`);
    html += row(`<label class="chk">${ck("vDur", s.durability > 0)} มีความทน (ปิด = ไม่มีวันพัง)</label> ${nu("vDurN", s.durability || 500, 0, 1000000)}`);
    html += row(`<label class="chk">${ck("vRep", (s.repair_items || []).length)} ซ่อมในทั่งได้ด้วย</label> <input id="vRepT" value="${esc((s.repair_items || []).join(", ") || "minecraft:diamond")}" style="width:60%">`);
    html += row(`<label class="chk">${ck("vEnch", s.enchantable)} ลงเอนชานต์ได้</label> <label class="chk">${ck("vGlint", s.glint)} เรืองวิบวับตลอด</label>` +
      (armor ? ` <label class="chk">${ck("vInHand", s.show_in_hand)} โชว์ตอนถือในมือ</label> <label class="chk">${ck("vSkinL", s.hide_skin_layer)} ซ่อนชั้นนอกสกิน</label>` : ` <label class="chk">${ck("vOff", s.offhand)} ถือมือซ้ายได้</label>`));
    if (armor) html += row(`<label class="chk" title="เกมไม่วาดแขนของชุดในมุมบุคคลที่ 1 — เปิดไว้ = ตัวผู้เล่นวาดแขนโมเดลให้ (ต้องมี bone rightArm/leftArm) · ตั้งซ่อนแขนไว้ด้วย = เหลือแต่แขนโมเดล">${ck("vFpArm", s.first_person_arms !== false)} 🖐 มุมบุคคลที่ 1 เห็นแขนของโมเดล (แทนแขนสกิน)</label>`);
    html += row(`<label>สีชื่อ <select id="vColor">${NAME_COLORS.map((c) => `<option value="${c}" ${c === (s.name_color || "") ? "selected" : ""}>${c || "ปกติ"}</option>`).join("")}</select></label>`);
    if (armor) {
      html += row(`<label class="chk">${ck("vWornOn", (s.effects_while_worn || []).length)} บัพตอนใส่</label>`) + ta("vWorn", effText(s.effects_while_worn, false), "บรรทัดละบัพ: ชื่อ ระดับ  เช่น  speed 2");
      html += row(`<label class="chk">${ck("vHurtOn", (h.effects_to_self || []).length || (h.effects_to_attacker || []).length || (h.commands || []).length)} ตอนโดนตี</label> โอกาส ${nu("vHurtCh", h.chance ?? 100, 0, 100)}%`);
      html += ta("vHurtSelf", effText(h.effects_to_self, true), "บัพให้ตัวเอง: ชื่อ ระดับ วินาที  เช่น  regeneration 1 3") +
        ta("vHurtAtk", effText(h.effects_to_attacker, true), "ดีบัพใส่คนตี: ชื่อ ระดับ วินาที  เช่น  poison 1 5") +
        ta("vHurtCmd", (h.commands || []).join("\n"), "คำสั่ง (รันในนามคนใส่) บรรทัดละคำสั่ง");
    } else {
      html += row(`<label class="chk">${ck("vHeldOn", (s.effects_while_held || []).length)} บัพตอนถือ</label>`) + ta("vHeld", effText(s.effects_while_held, false), "บรรทัดละบัพ: ชื่อ ระดับ  เช่น  strength 1");
      html += row(`<label class="chk">${ck("vHitOn", (o.effects || []).length || o.set_fire_seconds || o.heal_attacker || o.lightning || (o.commands || []).length || (o.commands_on_target || []).length)} ตอนตีโดนศัตรู</label> โอกาส ${nu("vHitCh", o.chance ?? 100, 0, 100)}%`);
      html += ta("vHitFx", effText(o.effects, true), "ดีบัพใส่ศัตรู: ชื่อ ระดับ วินาที  เช่น  poison 2 5");
      html += row(`<label class="chk">${ck("vFire", o.set_fire_seconds > 0)} เผา</label> ${nu("vFireN", o.set_fire_seconds || 3, 0, 10000)} วิ
        <label class="chk">${ck("vHeal", o.heal_attacker > 0)} ดูดเลือด</label> ${nu("vHealN", o.heal_attacker || 2, 0, 10000)}
        <label class="chk">${ck("vLight", o.lightning)} ฟ้าผ่า</label>`);
      html += ta("vHitCmd", (o.commands || []).join("\n"), "คำสั่ง (รันในนามคนตี) บรรทัดละคำสั่ง") + ta("vHitTgt", (o.commands_on_target || []).join("\n"), "คำสั่ง (รันในนามศัตรู) บรรทัดละคำสั่ง");
      if (s.block) {
        html += row(`<label class="chk">${ck("vBlk", b.enabled)} กันดาเมจแบบโล่</label> <select id="vBlkWhen">${[["sneak", "ย่อตัว"], ["use", "คลิกขวาค้าง"], ["both", "ทั้งสอง"]].map(([v, t]) => `<option value="${v}" ${v === b.when ? "selected" : ""}>${t}</option>`).join("")}</select>
          กัน ${nu("vBlkP", b.block_percent ?? 100, 0, 100)}% มุม ${nu("vBlkA", b.angle ?? 90, 1, 180)}°`);
      }
    }
    return html + `<div class="btnrow"><button class="primary" id="vSave">💾 บันทึกค่าไอเทม</button></div></details>`;
  }
  function bindValuesForm(d, s, save) {
    const on = (id) => $(id).checked, val = (id) => +$(id).value;
    $("vSave").onclick = (e) => run(e.target, async () => {
      const armor = d.group === "armor";
      const v = {
        durability: on("vDur") ? val("vDurN") : 0,
        repair_items: on("vRep") ? $("vRepT").value.split(",").map((x) => x.trim()).filter(Boolean) : [],
        enchantable: on("vEnch"), glint: on("vGlint"), name_color: $("vColor").value,
      };
      if (armor) {
        Object.assign(v, {
          protection: on("vProt") ? val("vProtN") : 0, show_in_hand: on("vInHand"), hide_skin_layer: on("vSkinL"),
          first_person_arms: on("vFpArm"),
          effects_while_worn: on("vWornOn") ? parseEffects($("vWorn").value, false) : [],
          when_hurt: on("vHurtOn") ? { chance: val("vHurtCh"), effects_to_self: parseEffects($("vHurtSelf").value, true),
            effects_to_attacker: parseEffects($("vHurtAtk").value, true), commands: lines($("vHurtCmd").value) }
            : { chance: 100, effects_to_self: [], effects_to_attacker: [], commands: [] },
        });
      } else {
        const hit = on("vHitOn");
        Object.assign(v, {
          damage: on("vDmg") ? val("vDmgN") : 0, offhand: on("vOff"),
          effects_while_held: on("vHeldOn") ? parseEffects($("vHeld").value, false) : [],
          on_hit: { chance: val("vHitCh"), effects: hit ? parseEffects($("vHitFx").value, true) : [],
            set_fire_seconds: hit && on("vFire") ? val("vFireN") : 0, heal_attacker: hit && on("vHeal") ? val("vHealN") : 0,
            lightning: hit && on("vLight"), commands: hit ? lines($("vHitCmd").value) : [], commands_on_target: hit ? lines($("vHitTgt").value) : [] },
        });
        if ($("vBlk")) v.block = { ...(s.block || {}), enabled: on("vBlk"), when: $("vBlkWhen").value, block_percent: val("vBlkP"), angle: val("vBlkA") };
      }
      const r = await save(v);
      summaryToast(r.summary);
      await poll();
    });
  }

  // 🛡 ชิ้นที่ใช้สกินผู้เล่น (ไม่มีรูปใน Blockbench เช่นหน้าอก mesh) — ใส่เกราะของเกมทับแล้วเปลี่ยนเป็นลายเกราะ
  function armorForm(on, ext, fit) {
    const lines = (ext || []).map((o) => `${o.item} ${o.tex || o.texture} ${String(o.slot).replace("slot.armor.", "")}`
      + (o.layout === "armor" ? " armor" : "")).join("\n");
    return `<div class="smooth-form">
      <label class="chk"><input type="checkbox" id="afFit" ${fit !== false ? "checked" : ""}> 🧩 หน้าอกพอดีตัว: ไม่โผล่ทะลุไหล่/หลัง/ข้างตัว และลายไม่ซ้อน</label>
      <div class="muted" style="font-size:12px">ปรับตอนสร้างแอดออน ไฟล์ Blockbench ไม่ถูกแก้ · ใช้กับหน้าอก mesh ที่ไม่มีรูปของตัวเอง (ใช้สกินผู้เล่น) · ไม่ติ๊ก = ใช้รูปทรงและ UV ตามไฟล์เป๊ะ</div>
      <label class="chk"><input type="checkbox" id="afOn" ${on ? "checked" : ""}> 🛡 หน้าอก/ชิ้นที่นูนออกมา: เปลี่ยนตามชุด/เกราะที่ใส่ทับ</label>
      <div class="muted" style="font-size:12px">ใส่ชุดที่วาดแบบสกิน (เช่นเสื้อในแอดออนนี้ที่ใช้รูปสกิน — หาให้เอง) หรือเกราะของเกม (หนัง โซ่ เหล็ก ทอง เพชร เนเธอไรต์ ทองแดง)
        → ชิ้นที่นูนออกมา (เช่นหน้าอก) เปลี่ยนเป็นลายชุด/เกราะนั้น ไม่โผล่ทะลุ · ใช้ได้ทั้งชิ้นที่ใช้สกินผู้เล่น และหน้าอกที่อยู่ในชุดเอง (เช่นชุดช่องรองเท้า + เสื้อเกราะทับ) · ไม่ติ๊ก = ลายเดิมตลอด</div>
      ${ext !== undefined ? `<label>ชุด/เกราะจากแอดออนอื่น (บรรทัดละชิ้น: <code>ID ที่อยู่รูป ช่อง</code> และใส่ <code>armor</code> ท้ายบรรทัดถ้าเป็นรูปแบบเกราะ 64x32)
        <textarea id="afExt" rows="3" placeholder="other:shirt textures/other/shirt chest&#10;other:knight_chestplate textures/models/armor/knight_1 chest armor">${esc(lines)}</textarea></label>
        <div class="muted" style="font-size:12px">ช่อง = head / chest / legs / feet · ไม่ใส่ armor = ชุดวาดแบบสกิน · แอดออนนั้นต้องเปิดในโลกด้วย
          · ที่อยู่รูปดูได้ในไฟล์ attachables ของแอดออนนั้น (ช่อง "textures" → "default")</div>` : ""}
      <div class="btnrow"><button class="primary" id="afSave">💾 บันทึก</button></div></div>`;
  }
  function bindArmorForm(save) {
    $("afSave").onclick = (e) => run(e.target, async () => {
      const ext = $("afExt") ? $("afExt").value.split("\n").map((l) => l.trim().split(/\s+/)).filter((p) => p[0])
        .map(([item, texture, slot, layout]) => ({ item, texture: texture || "", slot: slot || "chest",
          layout: /^armor$/i.test(layout || "") ? "armor" : "skin" })) : undefined;
      const r = await save($("afOn").checked, ext, $("afFit").checked);
      summaryToast(r.summary);
      await poll();
    });
  }

  // 💇 ผมฟิสิกส์ (โซ่ bone) + 👁 ตากระพริบ — แบบเทมเพลตใหม่ ใส่แค่โค้ด ผู้ใช้ตั้งชื่อ group ใน Blockbench เอง
  function motionForm(s, chain) {
    const hp = s.hair_physics || {}, bl = s.blink || {}, lk = s.eye_look || {};
    chain = chain || {};
    const found = (n, what) => (n ? `<span class="ok-t">พบ ${what}</span>` : `<span class="muted">ยังไม่พบ ${what} ในโมเดลนี้</span>`);
    return `<div class="smooth-form">
      <label class="chk"><input type="checkbox" id="mpHair" ${hp.enabled !== false ? "checked" : ""}> 💇 ผมฟิสิกส์ (ผมพริ้วตามการเดิน/หันตัว)</label>
      <div class="seg" id="mpVer" role="radiogroup" aria-label="เวอร์ชันผมฟิสิกส์">
        <button type="button" data-v="v1" class="${(hp.version || "v1") === "v1" ? "on" : ""}" title="เทมเพลตแอดออนเดิม ssr_tk81 (หน้าskin / หลังskin) ตัวจริง">V1 · เทมเพลตเดิม</button>
        <button type="button" data-v="v2" class="${hp.version === "v2" ? "on" : ""}" title="สปริงแบบ Dragonnixshop: หันหัวแล้วผมหลังเหวี่ยงแล้วแกว่งกลับ, ก้ม/เงยผมตาม (ผมหน้า/ตายังเป็น V1)">V2 · สปริง (Dragonnix)</button>
        <button type="button" data-v="v3" class="${hp.version === "v3" ? "on" : ""}" title="ผมสไลซ์ (แผ่นผมหั่นเป็นแถว แถวละ bone): ทุกปล้องหน่วงตามกัน ปลายผมตามช้ากว่าโคน — เดินกาง+คลื่น, หันแล้วเหวี่ยงกลับ, ตกแล้วลอย, ก้ม/เงยห้อยตาม">V3 · ผมสไลซ์</button>
      </div>
      <div class="muted" style="font-size:12px" id="mpVerNote"></div>
      <div id="mpV3Box" class="${hp.version === "v3" ? "" : "hidden"}">
        <div style="font-size:13px;margin-top:4px">V3 ใช้สูตรขยับแบบไหน</div>
        <div class="seg" id="mpStyle" role="radiogroup" aria-label="สูตรขยับของ V3">
          <button type="button" data-s="v3" class="${(hp.style || "v3") === "v3" ? "on" : ""}" title="หน่วงทีละปล้อง ปลายผมตามช้ากว่าโคน: เดินกาง+คลื่น, หันแล้วเหวี่ยงกลับ, ตกแล้วลอย">แบบ 3 · หน่วงทีละปล้อง</button>
          <button type="button" data-s="v1" class="${hp.style === "v1" ? "on" : ""}" title="สูตรเทมเพลต ssr_tk81 (V1) บนผมสไลซ์">แบบ 1 · เทมเพลต</button>
          <button type="button" data-s="v2" class="${hp.style === "v2" ? "on" : ""}" title="สปริงแบบ Dragonnixshop (V2) บนผมสไลซ์: หันหัวแล้วเหวี่ยงแล้วแกว่งกลับ">แบบ 2 · สปริง</button>
        </div>
        <label>ความหน่วง (มาก = ผมขยับช้า/นุ่ม) <span class="muted" id="mpLagV"></span><input type="range" id="mpLag" min="0.3" max="4" step="0.1" value="${hp.lag ?? 1}"></label>
      </div>
      <div class="muted" style="font-size:12px">${found(chain.hair, `${chain.hair || 0} กลุ่ม ${chain.links || 0} ปล้อง`)} ·
        ใน Blockbench ตั้งชื่อ group รากว่า <code>hair…</code> / <code>physics…</code> / <code>cape…</code> / <code>tail…</code> แล้วซ้อนปล้องผม (part1 &gt; part2 &gt; ...) ไว้ข้างใน</div>
      <label>กางตามความเร็วเดิน <span class="muted" id="mpFlareV"></span><input type="range" id="mpFlare" min="0" max="70" step="1" value="${hp.flare ?? 30}"></label>
      <label>คลื่นตามปล้อง <span class="muted" id="mpWaveV"></span><input type="range" id="mpWave" min="0" max="40" step="1" value="${hp.wave ?? 13}"></label>
      <label>แกว่งตอนหันตัว <span class="muted" id="mpSwayV"></span><input type="range" id="mpSway" min="0" max="25" step="1" value="${hp.sway ?? 7}"></label>
      <label class="chk"><input type="checkbox" id="mpBlink" ${bl.enabled !== false ? "checked" : ""}> 👁 ตากระพริบ (หนังตาเลื่อนลงแล้วกลับ)</label>
      <div class="muted" style="font-size:12px">${found(chain.blink, `${chain.blink || 0} ชิ้นตา`)} ·
        ใน Blockbench ตั้งชื่อ group หนังตาว่า <code>blink</code> / <code>eyelid</code> / <code>eye</code> (วางหนังตาไว้เหนือตา)</div>
      <label>กระพริบทุก <span class="muted" id="mpEveryV"></span><input type="range" id="mpEvery" min="1" max="10" step="0.1" value="${bl.every ?? 3.3}"></label>
      <label class="chk"><input type="checkbox" id="mpLook" ${lk.enabled !== false ? "checked" : ""}> 👀 ตามองตาม (หันหัว/เมาส์ไปทางไหน ตาดำเลื่อนตาม — แบบ Figura)</label>
      <div class="muted" style="font-size:12px">${found(chain.look, `${chain.look || 0} ชิ้นตาดำ`)} ·
        ใน Blockbench ตั้งชื่อ group ตาดำว่า <code>pupil</code> / <code>iris</code> / <code>eyeball</code> / <code>eye2</code></div>
      <label>ตาดำเลื่อนได้สุด <span class="muted" id="mpLookV"></span><input type="range" id="mpLookD" min="0.1" max="2" step="0.05" value="${Math.max(lk.left ?? 0.5, lk.right ?? 0.5)}"></label>
      <label class="chk"><input type="checkbox" id="mpLookFlip" ${lk.flip ? "checked" : ""}> ↔ กลับซ้าย-ขวา (ถ้าตาไปผิดทาง)</label>
      ${chain.look ? "" : `<div class="btnrow"><button id="mpInjectLook" title="เติมแผ่นตาดำ (group eye2) หน้าหน้า + ตำแหน่ง UV ว่างมุมซ้ายบนของรูป ให้วาดตาดำลงไป — สำรองไฟล์ไว้ก่อน">➕ เติมโครงตามองตาม (แผ่นตาดำ eye2)</button></div>`}
      <div class="btnrow"><button class="primary" id="mpSave">💾 บันทึก</button>
        <span class="muted" style="font-size:12px">ดูในจอ 3D: ท่า "เดิน" = ผมกาง · ตากระพริบเล่นเองตลอด</span></div>
      <div class="muted" style="font-size:12px;margin-top:6px">${(chain.template || []).length
        ? `✔ โมเดลนี้มีโครงของเทมเพลตแล้ว (${(chain.template || []).length} bone) — ใช้อนิเมชั่นตัวจริงของเทมเพลตแอดออน`
        : "ยังไม่มีโครงของเทมเพลตในโมเดล — กดปุ่มข้างล่างเพื่อเติม (ได้ bone ชื่อ eye / capessrtk81 / capessrtk812 + ปล้อง part1-15 พร้อม UV ไม่มีรูป)"}</div>
      <div class="btnrow"><button id="mpInject" data-tpl="${(chain.template || []).length}" title="เติม bone ผม+ตา ของเทมเพลตลงไฟล์โมเดลนี้ (ไม่เอารูปมา แค่ตำแหน่ง UV) — สำรองไฟล์ไว้ก่อน ย้อนกลับได้ที่แท็บ Backup">➕ เติมโครงผม+ตาจากเทมเพลตลงโมเดล</button></div></div>`;
  }
  function bindMotionForm(save, inject) {
    const doInject = async (ask) => {
      if (!confirm(ask)) return false;
      const r = await inject();
      if (!r.added) { toast("โมเดลนี้มีโครงของเทมเพลตครบอยู่แล้ว"); return false; }
      toast(`เติมแล้ว ${r.added} bone ลง ${r.file} — เปิดไฟล์ใน Blockbench แล้ววาดรูปลงตำแหน่ง UV`);
      summaryToast(r.summary);
      await poll();
      return true;
    };
    const ASK = "เติมโครงผม+ตาของเทมเพลตลงไฟล์โมเดลนี้?\n\nได้ bone: eye / capessrtk81 / capessrtk812 + ปล้อง part1-15 (ไม่มีรูป มีแค่ตำแหน่ง UV ให้วาดลงไป)\nโปรแกรมสำรองไฟล์เดิมไว้ให้ก่อน — ย้อนกลับได้ที่แท็บ Backup";
    if (inject) $("mpInject").onclick = (e) => run(e.target, () => doInject(ASK));
    if (inject && $("mpInjectLook")) $("mpInjectLook").onclick = (e) => run(e.target, async () => {
      if (!confirm("เติมโครงตามองตามลงไฟล์โมเดลนี้?\n\nได้ group eye2 = แผ่นตาดำคาดหน้า (หลังหนังตา) ตำแหน่ง UV อยู่มุมซ้ายบนของรูป (ช่องว่างของสกิน)\nเปิดใน Blockbench วาดตาดำลงตรงนั้น ที่เหลือปล่อยใส\nโปรแกรมสำรองไฟล์เดิมไว้ก่อน — ย้อนกลับได้ที่แท็บ Backup")) return;
      const r = await inject("look");
      if (!r.added) { toast("โมเดลนี้มีตาดำ (pupil / iris / eye2) อยู่แล้ว"); return; }
      toast(`เติมแผ่นตาดำ eye2 ลง ${r.file} แล้ว — วาดตาดำใน Blockbench ตรงมุมซ้ายบนของรูป`);
      summaryToast(r.summary);
      await poll();
    });
    const upd = () => {
      $("mpFlareV").textContent = $("mpFlare").value + "°"; $("mpWaveV").textContent = $("mpWave").value + "°";
      $("mpSwayV").textContent = $("mpSway").value + "°"; $("mpEveryV").textContent = (+$("mpEvery").value).toFixed(1) + " วิ";
      $("mpLookV").textContent = (+$("mpLookD").value).toFixed(2) + " หน่วย (1 = 1 พิกเซลของสกิน 64)";
      $("mpLagV").textContent = "x" + (+$("mpLag").value).toFixed(1) + " (1 = ปกติ · ใช้กับแบบ 3)";
    };
    for (const k of ["mpFlare", "mpWave", "mpSway", "mpEvery", "mpLookD", "mpLag"]) $(k).addEventListener("input", upd);
    const sty = () => $("mpStyle").querySelector(".on")?.dataset.s || "v3";
    $("mpStyle").onclick = (e) => {
      const b = e.target.closest("button[data-s]");
      if (!b) return;
      $("mpStyle").querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b));
    };
    upd();
    const VER_NOTE = {
      v1: "V1: อนิเมชั่นเทมเพลตตัวจริง · แผ่นผมยืดให้ซ้อนปล้องแบบเทมเพลตเอง (งอแล้วไม่ขาด) · สไลเดอร์ข้างล่างใช้กับโมเดลที่ตั้งชื่อ group เอง",
      v2: "V2: ผมหลัง = สปริงแบบ Dragonnixshop (โครง capessrtk812 หรือ group hair > back, back2…) + ผมหน้า f_h_l · ผมหน้า/ตาของเทมเพลตยังเป็น V1 · สไลเดอร์ไม่มีผล",
      v3: "V3: ผมสไลซ์ (group hair… > part1 > part2 … ปล้องละแถว แผ่นยืดซ้อนปล้องถัดไป) · เลือกสูตรขยับได้ 3 แบบข้างล่าง · ย่อแล้วผมกางหลบไม่ทะลุตัว · สไลเดอร์ กาง/คลื่น/แกว่ง ใช้ได้",
    };
    const ver = () => $("mpVer").querySelector(".on")?.dataset.v || "v1";
    const updVer = () => { $("mpVerNote").textContent = VER_NOTE[ver()]; $("mpV3Box").classList.toggle("hidden", ver() !== "v3"); };
    $("mpVer").onclick = (e) => {
      const b = e.target.closest("button[data-v]");
      if (!b) return;
      $("mpVer").querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b));
      updVer();
    };
    updVer();
    $("mpSave").onclick = (e) => run(e.target, async () => {
      const ld = +$("mpLookD").value;
      const r = await save({ enabled: $("mpHair").checked, version: ver(), flare: +$("mpFlare").value, wave: +$("mpWave").value, sway: +$("mpSway").value,
                     style: sty(), lag: +$("mpLag").value },
        { enabled: $("mpBlink").checked, every: +$("mpEvery").value },
        { enabled: $("mpLook").checked, left: ld, right: ld, up: ld, down: ld, flip: $("mpLookFlip").checked });
      summaryToast(r.summary);
      await poll();
      // ติ๊กผม/ตาแล้ว แต่โมเดลยังไม่มีโครงของเทมเพลต -> ถามว่าจะเติมให้เลยไหม (ได้อนิเมชั่นตัวจริงของเทมเพลต)
      const tick = $("mpHair")?.checked || $("mpBlink")?.checked;
      if (inject && tick && $("mpInject") && !+$("mpInject").dataset.tpl && !(r.summary && r.summary.errors && r.summary.errors.length)) {
        await doInject("ติ๊กผมฟิสิกส์/ตากระพริบแล้ว แต่โมเดลนี้ยังไม่มีโครงของเทมเพลต\n\n" + ASK);
      }
    });
  }

  // ฟอร์มซ่อนส่วนของตัวผู้เล่นตอนใส่ (ใช้ทั้งไอเทมที่ใส่ และตู้เสื้อผ้า)
  const HIDE = [["head", "หัว"], ["body", "ตัว"], ["arms", "แขน"], ["legs", "ขา"]];
  function hideForm(parts) {
    return `<div class="smooth-form">
      <div><b>🙈 ซ่อนส่วนของตัวผู้เล่นตอนใส่</b> <span class="muted" style="font-size:12px">(ถอดแล้วกลับมาเอง)</span></div>
      <div class="row">${HIDE.map(([k, t]) => `<label class="chk"><input type="checkbox" class="hpChk" value="${k}" ${parts.includes(k) ? "checked" : ""}> ${t}</label>`).join("")}</div>
      <div class="btnrow"><button class="primary" id="hpSave">💾 บันทึก</button>
        <span class="muted" style="font-size:12px">เช่น หัวโมเดลใหญ่ -> ติ๊ก "หัว" หัวจริงจะไม่โผล่</span></div></div>`;
  }
  function bindHideForm(save) {
    $("hpSave").onclick = (e) => run(e.target, async () => {
      const parts = [...document.querySelectorAll(".hpChk")].filter((c) => c.checked).map((c) => c.value);
      const r = await save(parts);
      summaryToast(r.summary);
      await poll();
    });
  }

  // 🗑 ลบโมเดล 1 ชิ้น / 🧹 ล้างทั้งหมด (สำรองไว้ก่อนเสมอ)
  async function deleteModel(kind, id, name) {
    if (!confirm(`ลบ "${name}" ออกจากโฟลเดอร์โมเดล?\n\nโปรแกรมสำรองไว้ให้ก่อน — กดย้อนกลับได้ที่แท็บ Backup (ด้านล่าง)`)) return;
    const r = await api("/api/delete", { kind, id });
    toast(`ลบแล้ว ${r.deleted} ไฟล์ — สำรองไว้ที่ Backup`);
    S.lastBuild = null;
    await poll();
  }
  $("btnClearAll").addEventListener("click", (e) => run(e.target, async () => {
    const st = S.state || {};
    const n = (st.items || []).length + (st.wardrobe || []).length;
    if (!n) { toast("โฟลเดอร์โมเดลว่างอยู่แล้ว"); return; }
    if (!confirm(`ล้างโมเดลทั้งหมด ${n} ชิ้น (ไอเทม + ตู้เสื้อผ้า)?\n\nโฟลเดอร์โมเดลจะว่าง พร้อมใส่โมเดลชุดใหม่\nโปรแกรมสำรองไว้ให้ก่อน — ย้อนกลับได้ที่แท็บ Backup`)) return;
    const r = await api("/api/clear_models", {});
    toast(`ล้างแล้ว — สำรองไว้ที่ ${r.backup}`);
    S.sel = null; store.set("sel", null); clearItem();
    S.lastBuild = null;
    await poll();
  }));

  function renderPaths(st) {
    const p = st.paths || {};
    const line = (k, v) => `<div><span class="muted">${esc(k)}:</span> ${esc(v)}</div>`;
    $("pathsBox").innerHTML = line("โปรแกรม", p.program || "-") + line("โมเดล", p.models || "-") + line("แอดออนที่สร้าง", p.output || "-") +
      (p.com_mojang || []).map((x) => line("โฟลเดอร์เกม", x)).join("") +
      (p.worlds || []).map((x) => line("โลกในเกม", x)).join("") +
      (!(p.com_mojang || []).length ? `<div class="muted">ไม่พบ Minecraft — ตั้งที่อยู่เองใน config.json ช่อง minecraft_folder</div>` : "") +
      `<div class="muted" style="margin-top:6px">หาใหม่ทุกครั้งที่เปิดโปรแกรม (ย้ายโฟลเดอร์ก็ยังใช้ได้)</div>`;
  }

  function renderBones(d) {
    const bones = d.preview ? (S.mirror && d.preview.mirror ? d.preview.mirror : d.preview.bones) : [];
    const STD = ["root", "waist", "body", "head", "rightArm", "leftArm", "rightItem", "leftItem", "rightLeg", "leftLeg"];
    const kids = {};
    for (const b of bones) (kids[b.parent || ""] = kids[b.parent || ""] || []).push(b);
    const lines = [];
    const walk = (p, depth) => {
      for (const b of kids[p] || []) {
        if (depth > 40) return;
        lines.push(`<div class="bone" data-b="${esc(b.name)}" style="padding-left:${6 + depth * 14}px">${esc(b.name)}
          ${STD.includes(b.name) ? '<span class="std">ตัวละคร</span>' : ""} <span class="muted">${(b.cubes || []).length ? (b.cubes || []).length + " ลูกบาศก์" : ""}</span></div>`);
        walk(b.name, depth + 1);
      }
    };
    walk("", 0);
    $("tab-bones").innerHTML = `<p class="muted" style="font-size:12px;margin-top:0">สีเขียว "ตัวละคร" = ชิ้นที่ขยับตามตัวผู้เล่นในเกม · คลิกชื่อเพื่อไฮไลต์</p>` + lines.join("");
    $("tab-bones").querySelectorAll(".bone").forEach((el) => el.addEventListener("click", () => {
      const on = !el.classList.contains("on");
      $("tab-bones").querySelectorAll(".bone").forEach((x) => x.classList.remove("on"));
      el.classList.toggle("on", on);
      viewer.highlight(on ? el.dataset.b : null);
    }));
  }

  document.querySelectorAll("#rightTabs button").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll("#rightTabs button").forEach((x) => x.classList.toggle("on", x === b));
    for (const t of ["check", "stats", "bones"]) $("tab-" + t).classList.toggle("hidden", t !== b.dataset.t);
  }));

  // ─────────────────────────────────────────────────────────────
  // [5] เครื่องมือ 3D
  // ─────────────────────────────────────────────────────────────
  function setSeg(id, v) { $(id).querySelectorAll("button").forEach((b) => b.classList.toggle("on", b.dataset.v === v)); }
  function seg(id, fn, key) {
    const saved = key ? store.get(key, null) : null;
    $(id).querySelectorAll("button").forEach((b) => b.addEventListener("click", () => { setSeg(id, b.dataset.v); if (key) store.set(key, b.dataset.v); fn(b.dataset.v); }));
    if (saved) { setSeg(id, saved); fn(saved); }
  }
  seg("poseSeg", (v) => {
    viewer.pose = v === "block" ? "stand" : v;
    updateSmoothUI(S.item || S.wdCurrent);
    if (v === "block") {                         // ท่ายกโล่ = เล่นอนิเมชั่น aw_block ที่โปรแกรมสร้าง
      const has = S.item && S.item.preview && S.item.preview.animations.aw_block;
      if (!has) { if (S.item) toast("ไอเทมนี้ไม่มีการกันแบบโล่ (ตั้ง \"block\" ใน .item.json)", true); return; }
      $("animSel").value = "aw_block";
      viewer.setAnimation("aw_block");
      updateAnimMode();
    }
  }, "pose");
  seg("bodySeg", (v) => viewer.setBodyMode(v), "body");
  seg("handSeg", async (v) => {
    S.mirror = v === "1";
    if (S.item) {
      if (S.mirror && !(S.item.preview && S.item.preview.mirror)) { S.mirror = false; setSeg("handSeg", "0"); toast("โมเดลนี้สลับมือไม่ได้", true); return; }
      const anim = $("animSel").value;
      await viewer.loadItem(S.item, `/api/texture?id=${encodeURIComponent(S.item.id)}&t=${S.lastBuild}`, S.mirror);
      viewer.setAnimation(anim);
      renderBones(S.item);
    }
  });
  $("chkProblems").addEventListener("change", (e) => viewer.setProblems(e.target.checked));
  $("btnCam").addEventListener("click", () => viewer.resetCamera());
  $("animSel").addEventListener("change", (e) => { viewer.setAnimation(e.target.value); updateAnimMode(); });
  $("btnPlay").addEventListener("click", () => { viewer.playing = !viewer.playing; $("btnPlay").textContent = viewer.playing ? "⏸" : "▶"; });
  $("animSpeed").addEventListener("change", (e) => { viewer.speed = parseFloat(e.target.value) || 1; });
  let scrubbing = false;
  $("animTime").addEventListener("input", (e) => {
    scrubbing = true;
    if (viewer.anim && viewer.anim.length > 0) viewer.animTime = (e.target.value / 1000) * viewer.anim.length;
  });
  $("animTime").addEventListener("change", () => { scrubbing = false; });
  let frameN = 0;
  viewer.onFrame = (v) => {
    if (++frameN % 6) return;               // อัปเดตแถบเวลาแค่บางเฟรม (ประหยัดเครื่อง)
    if (!v.anim) { $("animClock").textContent = "-"; $("animTime").value = 0; return; }
    const L = v.anim.length || 0;
    $("animClock").textContent = `${(v.animT || 0).toFixed(2)} / ${L.toFixed(2)}s`;
    if (!scrubbing && L > 0) $("animTime").value = Math.round(((v.animT || 0) / L) * 1000);
  };
  function updateAnimMode() {
    const n = $("animSel").value;
    const cur = S.item || S.wdCurrent;             // ไอเทม หรือ ชุดในตู้เสื้อผ้า
    const m = cur && cur.preview && n ? (cur.preview.anim_modes || {})[n] : null;
    $("animMode").textContent = m ? `ในเกม: ${m}` : "";
    $("animMode").classList.toggle("hidden", !m);
  }
  async function saveIcon(auto) {
    const cur = S.item || S.wdCurrent;             // ไอเทม หรือ ชุดในตู้เสื้อผ้า
    if (!cur) return;
    const png = viewer.snapshot(64, auto);
    if (!png) { if (!auto) toast("ถ่ายไอคอนไม่ได้ (โมเดลว่าง?)", true); return; }
    try {
      await api("/api/icon", { id: cur.id, png });
      if (!auto) toast("บันทึกไอคอนแล้ว — สร้างแอดออนใหม่ให้แล้ว");
      await poll();
    } catch (e) { toast(e.message, true); }
  }
  $("btnIcon").addEventListener("click", () => saveIcon(false));
  // 🖼 ไอคอนจากรูปในเครื่อง: ย่อให้พอดี 64x64 (รักษาสัดส่วน พื้นใส) แล้วบันทึกเหมือนไอคอนที่ถ่าย
  $("btnIconFile").addEventListener("click", () => {
    if (!(S.item || S.wdCurrent)) { toast("เลือกไอเทมหรือชุดก่อน", true); return; }
    $("iconInput").value = "";
    $("iconInput").click();
  });
  $("iconInput").addEventListener("change", async (e) => {
    const f = e.target.files && e.target.files[0];
    const cur = S.item || S.wdCurrent;
    if (!f || !cur) return;
    try {
      const url = URL.createObjectURL(f);
      const img = await new Promise((ok, no) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => no(new Error("เปิดรูปนี้ไม่ได้")); im.src = url; });
      const c = document.createElement("canvas");
      c.width = c.height = 64;
      const g = c.getContext("2d");
      g.imageSmoothingEnabled = img.width > 64 || img.height > 64;       // รูปพิกเซลอาร์ตเล็ก ๆ ไม่ทำให้เบลอ
      const k = Math.min(64 / img.width, 64 / img.height);
      const w = Math.max(1, Math.round(img.width * k)), h = Math.max(1, Math.round(img.height * k));
      g.drawImage(img, Math.round((64 - w) / 2), Math.round((64 - h) / 2), w, h);
      URL.revokeObjectURL(url);
      await api("/api/icon", { id: cur.id, png: c.toDataURL("image/png") });
      toast(`ใช้รูป "${f.name}" เป็นไอคอนแล้ว — สร้างแอดออนใหม่ให้แล้ว`);
      await poll();
    } catch (err) { toast(err.message, true); }
  });

  // ─────────────────────────────────────────────────────────────
  // [6] อัปโหลด
  // ─────────────────────────────────────────────────────────────
  const drop = $("drop");
  drop.addEventListener("click", () => $("upInput").click());
  drop.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") $("upInput").click(); });
  ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
  // ลากโฟลเดอร์มาได้: เดินเข้าไปเก็บทุกไฟล์พร้อมที่อยู่ย่อย (เช่น coveringclothblue/model.bbmodel)
  async function collectDropped(dt) {
    const out = [];
    const walk = (entry, prefix) => new Promise((resolve) => {
      if (entry.isFile) entry.file((f) => { out.push({ file: f, path: prefix + f.name }); resolve(); }, () => resolve());
      else if (entry.isDirectory) {
        const reader = entry.createReader();
        const all = [];
        const more = () => reader.readEntries(async (ents) => {
          if (!ents.length) { for (const e of all) await walk(e, prefix + entry.name + "/"); resolve(); }
          else { all.push(...ents); more(); }
        }, () => resolve());
        more();
      } else resolve();
    });
    const entries = [...(dt.items || [])].map((i) => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean);
    if (!entries.length) return [...dt.files].map((f) => ({ file: f, path: f.name }));
    for (const e of entries) await walk(e, "");
    return out;
  }
  drop.addEventListener("drop", async (e) => upload(await collectDropped(e.dataTransfer)));
  $("upInput").addEventListener("change", (e) => { upload([...e.target.files].map((f) => ({ file: f, path: f.name }))); e.target.value = ""; });
  $("upFolder").addEventListener("change", (e) => store.set("upFolder", e.target.value));
  const readFile = (f) => new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(r.result); r.onerror = rej; r.readAsDataURL(f); });
  async function upload(list) {
    const files = list.filter((x) => /\.(json|png|bbmodel|lua)$/i.test(x.file.name));
    if (!files.length) { toast("รับเฉพาะไฟล์ .json .png .bbmodel .lua", true); return; }
    const folder = $("upFolder").value;
    const sub = $("upSub").value.trim();
    toast(`กำลังอัปโหลด ${files.length} ไฟล์...`);
    await run(null, async () => {
      const payload = [];
      for (const x of files) payload.push({ name: x.file.name, path: x.path, data: await readFile(x.file) });
      const r = await api("/api/upload", { folder, subfolder: sub, files: payload });
      const rd = r.redirected;
      toast(rd ? `${rd.files.join(", ")} ไม่ใช่สกินทั้งตัว — หมวด "${rd.from_label || rd.from}" ใช้กับสกินเท่านั้น -> ใส่ในหมวด "${rd.to_label || rd.to}" ให้แทนแล้ว`
        : `เพิ่มแล้ว: ${r.saved.join(", ")}`);
      $("upSub").value = "";
      await poll();
      await openSaved(r.saved || []);
    });
  }

  // อัปโหลดเสร็จ -> เปิดชิ้นที่เพิ่งเพิ่มให้เลย + กล้องกลับมุมปกติ (เดิมจอค้างของเก่า/ว่าง ผู้ใช้นึกว่าโมเดลไม่ขึ้น)
  async function openSaved(saved) {
    const st = S.state || {};
    for (const rel of saved) {
      const it = (st.items || []).find((i) => i.rel === rel);
      if (it) { window.AW_WD?.setMode?.("items"); viewer.resetCamera(); await selectItem(it.id); return; }
      const w = (st.wardrobe || []).find((x) => "wardrobe/" + x.rel === rel);
      if (w && window.AW_WD) { viewer.resetCamera(); await window.AW_WD.open(w.id); return; }
    }
  }

  // ➕ โมเดลเปล่า: ไฟล์ Blockbench ที่มีแต่โครงตัวละคร ไว้ใส่ชิ้นต่อเอง
  $("btnBlank").addEventListener("click", (e) => run(e.target, async () => {
    const folder = $("upFolder").value;
    const name = (prompt(`ตั้งชื่อโมเดลเปล่า (จะอยู่ในโฟลเดอร์ ${folder})`) || "").trim();
    if (!name) return;
    const r = await api("/api/new_blank", { folder, name });
    toast(`สร้างโมเดลเปล่าแล้ว: ${r.saved}\nเปิดใน Blockbench ใส่ชิ้นแล้วเซฟ — ยังไม่เข้าแอดออนจนกว่าจะมีชิ้น`);
    S.lastBuild = null;
    await poll();
  }));

  // ─────────────────────────────────────────────────────────────
  // [7] ปุ่มด้านบน
  // ─────────────────────────────────────────────────────────────
  $("btnBuild").addEventListener("click", (e) => run(e.target, async () => { const r = await api("/api/build", {}); summaryToast(r.summary); await poll(); }));
  $("btnImport").addEventListener("click", (e) => run(e.target, async () => {
    await api("/api/import", {});
    toast("เปิดไฟล์ .mcaddon แล้ว — Minecraft จะเปิดขึ้นมานำเข้าเอง\nจากนั้นเปิดแพ็กในตั้งค่าโลก (Behavior + Resource)");
  }));
  $("btnGame").addEventListener("click", (e) => run(e.target, async () => {
    const g = await api("/api/game");
    const msg = "ทดสอบในเกม:\n1) สร้างแอดออนใหม่\n" + (g.running ? "2) ปิด Minecraft ที่เปิดอยู่ (เซฟ/ออกจากโลกก่อนนะ!)\n" : "2) -\n") +
      "3) ลบโลกทดสอบเก่า + แอดออนตัวนี้ที่ติดตั้งค้างไว้ (โลกอื่นของคุณไม่โดน)\n4) สร้างโลกใหม่ที่มีแอดออนล่าสุด แล้วเปิดเกม\n\nทำเลยไหม?";
    if (!confirm(msg)) return;
    toast("กำลังเตรียมโลกทดสอบ...");
    const r = await api("/api/play", { close_game: true });
    toast(`เปิดเกมแล้ว — ในเกมกด Play แล้วเลือกโลก "${r.world}" (อยู่บนสุด)` +
      (r.removed.length ? `\nลบของเก่า ${r.removed.length} อย่าง` : ""));
    await poll();
  }));
  $("btnDownload").addEventListener("click", (e) => run(e.target, async () => {
    // โหลดเป็นไฟล์ก่อน (ไม่มีไฟล์ = แจ้งเป็นข้อความไทย แทนหน้าเปล่า) แล้วค่อยบันทึกลงเครื่อง
    const r = await fetch("/api/download");
    if (r.status === 401 && window.AW_PUBLIC) { location.href = "/auth"; return; }
    if (!r.ok) { const j = await r.json().catch(() => ({})); throw new Error(j.error || `HTTP ${r.status}`); }
    const cd = r.headers.get("Content-Disposition") || "";
    const m = cd.match(/filename\*=UTF-8''([^;]+)/);
    const url = URL.createObjectURL(await r.blob());
    const a = document.createElement("a");
    a.href = url;
    a.download = m ? decodeURIComponent(m[1]) : "addon.mcaddon";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
    toast("กำลังดาวน์โหลด .mcaddon — เปิดไฟล์ในเครื่องที่มี Minecraft แล้วเกมจะนำเข้าเอง");
  }));
  $("btnModels").addEventListener("click", (e) => run(e.target, () => api("/api/open", { target: "models" })));
  $("btnCode").addEventListener("click", (e) => run(e.target, () => api("/api/open", { target: "vscode" }).then(() => toast("เปิด VS Code แล้ว"))));

  // ─────────────────────────────────────────────────────────────
  // [8] Log + Backup
  // ─────────────────────────────────────────────────────────────
  let bottomTab = "log";
  document.querySelectorAll("#bottomTabs button[data-t]").forEach((b) => b.addEventListener("click", () => {
    bottomTab = b.dataset.t;
    document.querySelectorAll("#bottomTabs button[data-t]").forEach((x) => x.classList.toggle("on", x === b));
    $("tab-log").classList.toggle("hidden", bottomTab !== "log");
    $("tab-backup").classList.toggle("hidden", bottomTab !== "backup");
    $("tab-paths").classList.toggle("hidden", bottomTab !== "paths");
    $("bottom").classList.remove("collapsed");
    if (bottomTab === "backup") loadBackups(); else loadLog();
  }));
  $("btnCollapse").addEventListener("click", () => {
    const c = $("bottom").classList.toggle("collapsed");
    $("btnCollapse").textContent = c ? "▴" : "▾";
    store.set("collapsed", c);
  });
  if (store.get("collapsed", false)) { $("bottom").classList.add("collapsed"); $("btnCollapse").textContent = "▴"; }

  let lastLog = "";
  async function loadLog() {
    if ($("bottom").classList.contains("collapsed") || bottomTab !== "log") return;
    try {
      const r = await api("/api/log?n=250");
      const text = r.lines.join("\n");
      if (text === lastLog) return;
      lastLog = text;
      const box = $("logBox");
      const atBottom = box.parentElement.scrollTop + box.parentElement.clientHeight >= box.parentElement.scrollHeight - 30;
      box.innerHTML = r.lines.map((l) => `<span class="${/\[(ERROR|CRITICAL)\]/.test(l) ? "e" : /\[WARNING\]/.test(l) ? "w" : ""}">${esc(l)}</span>`).join("\n");
      if (atBottom) box.parentElement.scrollTop = box.parentElement.scrollHeight;
    } catch (e) { /* เงียบไว้ */ }
  }
  const REASON = { auto: "อัตโนมัติ (ไฟล์เปลี่ยน)", manual: "กดเอง", startup: "ตอนเปิดโปรแกรม", upload: "อัปโหลด", before_upload: "ก่อนอัปโหลดทับ",
    before_restore: "ก่อนย้อนกลับ", restore: "หลังย้อนกลับ", icon: "เปลี่ยนไอคอน", test: "ทดสอบ",
    before_rename: "ก่อนเปลี่ยน ID", rename: "เปลี่ยนชื่อ", play: "ทดสอบในเกม", before_delete: "ก่อนลบโมเดล",
    before_template: "ก่อนเติมโครงผม/ตา", template: "เติมโครงผม/ตา", before_clear: "ก่อนล้างโมเดลทั้งหมด", delete: "ลบโมเดล", clear: "ล้างโมเดล", settings: "ตั้งค่า", wardrobe: "ตู้เสื้อผ้า" };
  async function loadBackups() {
    try {
      const r = await api("/api/backups");
      $("backupList").innerHTML = r.backups.length ? r.backups.map((b) => `<div class="bk">
          <span class="when">${esc(new Date(b.time * 1000).toLocaleString())}</span>
          <span>${esc(REASON[b.reason] || b.reason)}</span><span class="muted">${b.files} ไฟล์</span>
          <button data-n="${esc(b.name)}" style="margin-left:auto">↶ ย้อนกลับไปจุดนี้</button></div>`).join("")
        : `<div class="muted">ยังไม่มี backup</div>`;
      $("backupList").querySelectorAll("button[data-n]").forEach((btn) => btn.addEventListener("click", () => run(btn, async () => {
        if (!confirm("ย้อนโฟลเดอร์โมเดลกลับไปเป็นแบบในจุดนี้?\n(ของตอนนี้จะถูกสำรองไว้ก่อน ย้อนกลับมาได้อีก)")) return;
        const res = await api("/api/restore", { name: btn.dataset.n });
        summaryToast(res.summary);
        await loadBackups();
        await poll();
      })));
    } catch (e) { toast(e.message, true); }
  }
  $("btnBackup").addEventListener("click", (e) => run(e.target, async () => {
    const r = await api("/api/backup", {});
    toast(r.name ? "สำรองแล้ว: " + r.name : "สำรองไม่สำเร็จ");
    await loadBackups();
  }));
  $("btnBackupFolder").addEventListener("click", (e) => run(e.target, () => api("/api/open", { target: "backups" })));

  // ให้ settings.js ใช้เครื่องมือเดียวกัน
  // 👁 ชิ้นที่ปิดตา (Visibility) ไว้ใน Blockbench: ใส่ในเกมด้วยไหม (บางคนปิดไว้แค่ตอนแก้งาน)
  function hiddenForm(s, rel) {
    if (!/\.bbmodel$/i.test(rel || "")) return "";
    return `<details class="smooth-form"${s.include_hidden ? " open" : ""}><summary><b>👁 ชิ้นที่ปิดตาไว้ใน Blockbench</b></summary>
      <div class="vrow"><label class="chk"><input type="checkbox" id="hfOn" ${s.include_hidden ? "checked" : ""}> ใส่ชิ้นที่ปิดตาไว้ด้วย (ซ่อนไว้แค่ตอนแก้งาน)</label></div>
      <div class="vrow"><label style="width:100%">ยังให้ซ่อนต่อ (ชื่อกลุ่ม คั่นด้วย ,)<input id="hfKeep" style="width:100%" placeholder="เช่น theqr, test" value="${esc((s.keep_hidden || []).join(", "))}"></label></div>
      <div class="btnrow"><button class="primary" id="hfSave">💾 บันทึก</button></div></details>`;
  }
  function bindHiddenForm(save) {
    if (!$("hfSave")) return;
    $("hfSave").onclick = (e) => run(e.target, async () => {
      const keep = $("hfKeep").value.split(",").map((x) => x.trim()).filter(Boolean);
      const r = await save($("hfOn").checked, keep);
      summaryToast(r.summary);
      await poll();
    });
  }
  window.AW = { api, toast, run, esc, store, poll: () => poll(), viewer, currentItem: () => S.item || S.wdCurrent,
    summaryToast, hooks, S, hiddenForm, bindHiddenForm, updateAnimMode, updateSmoothUI, smoothForm, bindSmoothForm, deleteModel, hideForm, bindHideForm, glowForm, bindGlowForm, motionForm, bindMotionForm, armorForm, bindArmorForm,
    clearItemSelection() {                       // ตู้เสื้อผ้าถูกเลือก -> ยกเลิกการเลือกไอเทม
      S.sel = null; S.item = null; store.set("sel", null);
      $("tab-stats").innerHTML = "";               // ฟอร์มหัวสมูทของไอเทม (id ซ้ำกับของตู้เสื้อผ้า)
      document.querySelectorAll("#itemList .item").forEach((el) => el.classList.remove("sel"));
      $("itemPanel").classList.add("hidden");
      $("wdPanel").classList.remove("hidden");
    },
  };

  // เริ่ม
  poll();
  setInterval(poll, 2000);
  setInterval(loadLog, 3000);
  loadLog();
})();
