// หน้าจอซ้อนบนเกม: หัวใจ · ช่องของ · เกราะ · เอฟเฟกต์ · action bar · title · แชท · ตัวเลขดาเมจ · ป้ายเลือดมอบ · ฟอร์ม (server-ui) · แผงบันทึก
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const MC_COLOR = { 0: "#000000", 1: "#0000AA", 2: "#00AA00", 3: "#00AAAA", 4: "#AA0000", 5: "#AA00AA", 6: "#FFAA00", 7: "#AAAAAA",
  8: "#555555", 9: "#5555FF", a: "#55FF55", b: "#55FFFF", c: "#FF5555", d: "#FF55FF", e: "#FFFF55", f: "#FFFFFF", g: "#DDD605",
  h: "#E3D4D1", i: "#CECACA", j: "#443A3B", m: "#971607", n: "#B4684D", p: "#DEB12D", q: "#47A036", s: "#2CBAA8", t: "#21497B",
  u: "#9A5CC6", v: "#EB7114" };
/** ข้อความมี §สี → HTML */
export function mcText(text) {
  let out = "", color = null, bold = false, italic = false, buf = "";
  const push = () => {
    if (!buf) return;
    const st = [color && `color:${color}`, bold && "font-weight:800", italic && "font-style:italic"].filter(Boolean).join(";");
    out += st ? `<span style="${st}">${esc(buf)}</span>` : esc(buf);
    buf = "";
  };
  const s = String(text ?? "");
  for (let i = 0; i < s.length; i++) {
    if (s[i] === "§" && i + 1 < s.length) {
      push();
      const k = s[++i].toLowerCase();
      if (MC_COLOR[k]) { color = MC_COLOR[k]; bold = false; italic = false; }
      else if (k === "l") bold = true;
      else if (k === "o") italic = true;
      else if (k === "r") { color = null; bold = false; italic = false; }
      continue;
    }
    if (s[i] === "\n") { push(); out += "<br>"; continue; }
    buf += s[i];
  }
  push();
  return out;
}

const EFFECT_TH = { speed: ["ความเร็ว", "💨"], slowness: ["ช้าลง", "🐢"], haste: ["ขุดเร็ว", "⛏"], mining_fatigue: ["ขุดช้า", "🥱"],
  strength: ["พลังโจมตี", "💪"], instant_health: ["ฮีลทันที", "❤"], instant_damage: ["ดาเมจทันที", "💔"], jump_boost: ["กระโดดสูง", "🦘"],
  nausea: ["เวียนหัว", "😵"], regeneration: ["ฟื้นเลือด", "💗"], resistance: ["ต้านทาน", "🛡"], fire_resistance: ["กันไฟ", "🧯"],
  water_breathing: ["หายใจใต้น้ำ", "🫧"], invisibility: ["ล่องหน", "👻"], blindness: ["ตาบอด", "🕶"], night_vision: ["มองกลางคืน", "🌙"],
  hunger: ["หิว", "🍖"], weakness: ["อ่อนแรง", "🥀"], poison: ["พิษ", "☠"], wither: ["เหี่ยว", "🖤"], health_boost: ["เลือดเพิ่ม", "➕"],
  absorption: ["ดูดซับ", "💛"], saturation: ["อิ่ม", "🍗"], levitation: ["ลอย", "🎈"], fatal_poison: ["พิษร้าย", "☠"],
  slow_falling: ["ตกช้า", "🪶"], conduit_power: ["พลังคอนดูอิต", "🔱"], darkness: ["มืด", "🌑"], bad_omen: ["ลางร้าย", "🚩"],
  village_hero: ["ฮีโร่หมู่บ้าน", "🏅"], wind_charged: ["ลมสะสม", "🌪"], weaving: ["ใยแมงมุม", "🕸"], oozing: ["เมือก", "🟢"],
  infested: ["ตัวอ่อน", "🐛"], trial_omen: ["ลางทดสอบ", "🗝"], raid_omen: ["ลางบุก", "⚔"] };
const ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"];
const SLOT_TH = { Head: "หัว", Chest: "ตัว", Legs: "ขา", Feet: "เท้า", Offhand: "มือรอง" };
const EV_TH = { damage: "ดาเมจ", heal: "ฮีล", kill: "ตาย", give: "ให้ของ", wear: "ใส่", animation: "อนิเมชัน", command: "คำสั่ง", info: "" };

export function createHud({ pack, onRespawn, onUnequip }) {
  const floats = [];
  const labels = new Map();
  const problems = { error: 0, warn: 0 };
  let actionTimer = 0, titleTimer = 0, hintTimer = 0, nameTimer = 0;
  let formOpen = null;

  /* ---------- แถบล่าง ---------- */
  function hearts(P) {
    const max = Math.max(2, P.hp.max), cur = Math.max(0, P.hp.current), abs = P._absorb ?? 0;
    let html = "";
    for (let i = 0; i < Math.ceil(max / 2); i++) {
      const v = cur - i * 2;
      html += `<i class="ht ${v >= 2 ? "full" : v >= 1 ? "half" : "empty"}${P.effects.has("poison") ? " poison" : ""}${P.effects.has("wither") ? " wither" : ""}"></i>`;
    }
    for (let i = 0; i < Math.ceil(abs / 2); i++) html += `<i class="ht gold ${abs - i * 2 >= 2 ? "full" : "half"}"></i>`;
    $("#hearts").innerHTML = html;
    $("#hearts").title = `เลือด ${+cur.toFixed(1)} / ${max}${abs ? ` + ดูดซับ ${abs}` : ""}`;
  }
  function slotHtml(st, extra = "") {
    if (!st) return `<div class="slot ${extra}"></div>`;
    const info = pack.items.get(st.typeId);
    const name = info?.name ?? st.typeId;
    const img = info?.icon ? `<img src="${esc(info.icon)}" alt="">` : `<b class="letter">${esc(st.typeId.replace(/^.*:/, "").slice(0, 2))}</b>`;
    return `<div class="slot ${extra}${info?.glint ? " glint" : ""}" title="${esc(name.replace(/§./g, ""))}">${img}${st.amount > 1 ? `<span class="cnt">${st.amount}</span>` : ""}<span class="cd"></span></div>`;
  }
  function hotbar(bar, sel, cooldownLeft) {
    $("#hotbar").innerHTML = bar.map((st, i) => slotHtml(st, i === sel ? "sel" : "").replace('class="slot', `data-i="${i}" class="slot`)).join("");
    hotbar._cd = cooldownLeft;
  }
  function cooldowns(bar, cooldownLeft) {
    bar.forEach((st, i) => {
      const el = document.querySelector(`#hotbar .slot[data-i="${i}"] .cd`);
      if (!el) return;
      const info = st && pack.items.get(st.typeId);
      const cd = info?.cooldown;
      const left = cd ? cooldownLeft(cd.category) : 0;
      el.style.height = left > 0 && cd.ticks ? `${Math.min(100, (left / cd.ticks) * 100)}%` : "0";
    });
  }
  function armor(equip) {
    $("#armor").innerHTML = ["Head", "Chest", "Legs", "Feet", "Offhand"].map((s) => {
      const st = equip[s];
      return st ? slotHtml(st, "small").replace('class="slot', `data-slot="${s}" title="${SLOT_TH[s]} — คลิกเพื่อถอด" class="slot`) : `<div class="slot small empty" title="${SLOT_TH[s]}">${SLOT_TH[s]}</div>`;
    }).join("");
  }
  $("#armor").addEventListener("click", (e) => { const s = e.target.closest("[data-slot]")?.dataset.slot; if (s) onUnequip(s); });

  function effects(P) {
    const list = [...P.effects.entries()];
    $("#effects").innerHTML = list.map(([k, ef]) => {
      const [th, ic] = EFFECT_TH[k] ?? [k, "✨"];
      const s = Math.ceil(ef.duration / 20);
      const time = ef.duration > 20 * 60 * 60 ? "∞" : `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
      return `<div class="eff"><span>${ic}</span><b>${esc(th)} ${ROMAN[ef.amplifier + 1] ?? ef.amplifier + 1}</b><i>${time}</i></div>`;
    }).join("");
  }

  /* ---------- ข้อความ ---------- */
  function actionBar(t) {
    const el = $("#actionbar");
    el.innerHTML = mcText(t);
    el.classList.add("on");
    clearTimeout(actionTimer);
    actionTimer = setTimeout(() => el.classList.remove("on"), 3000);
  }
  function title(t, opts) {
    const el = $("#title");
    if (!t) { el.classList.remove("on"); return; }
    $("#title-main").innerHTML = mcText(t);
    if (opts?.subtitle !== undefined) $("#title-sub").innerHTML = mcText(opts.subtitle);
    el.classList.add("on");
    clearTimeout(titleTimer);
    const stay = ((opts?.fadeInDuration ?? 10) + (opts?.stayDuration ?? 70)) * 50;
    titleTimer = setTimeout(() => { el.classList.remove("on"); $("#title-sub").innerHTML = ""; }, stay);
  }
  function subtitle(t) { $("#title-sub").innerHTML = mcText(t); }
  function chat(text) {
    const box = $("#chat");
    const line = document.createElement("div");
    line.className = "line";
    line.innerHTML = mcText(text);
    box.appendChild(line);
    while (box.children.length > 60) box.firstChild.remove();
    setTimeout(() => line.classList.add("old"), 10000);
    log("chat", String(text).replace(/§./g, ""));
  }
  function hint(text, ms = 3000) {
    const el = $("#hint");
    el.textContent = text;
    el.classList.add("on");
    clearTimeout(hintTimer);
    hintTimer = setTimeout(() => el.classList.remove("on"), ms);
  }
  function itemName(name) {
    const el = $("#itemname");
    el.innerHTML = mcText(name);
    el.classList.add("on");
    clearTimeout(nameTimer);
    nameTimer = setTimeout(() => el.classList.remove("on"), 1800);
  }
  function fade(opts) {
    const el = $("#fade");
    const c = opts?.fadeColor;
    el.style.background = c ? `rgb(${Math.round(c.red * 255)},${Math.round(c.green * 255)},${Math.round(c.blue * 255)})` : "#000";
    const t = opts?.fadeTime ?? { fadeInTime: 0.5, holdTime: 0.5, fadeOutTime: 0.5 };
    el.style.transition = `opacity ${t.fadeInTime}s`;
    el.style.opacity = "1";
    setTimeout(() => { el.style.transition = `opacity ${t.fadeOutTime}s`; el.style.opacity = "0"; }, (t.fadeInTime + t.holdTime) * 1000);
  }

  /* ---------- ตัวเลขลอย / ป้ายเลือด ---------- */
  function floatText(pos, text, cls = "") {
    const el = document.createElement("div");
    el.className = "float " + cls;
    el.textContent = text;
    $("#labels").appendChild(el);
    floats.push({ el, pos: { x: pos.x + (Math.random() - 0.5) * 0.4, y: pos.y + 0.6, z: pos.z + (Math.random() - 0.5) * 0.4 }, t: 0 });
  }
  function frame(view, list, P, dt) {
    for (let i = floats.length - 1; i >= 0; i--) {
      const f = floats[i];
      f.t += dt;
      f.pos.y += dt * 0.8;
      const s = view.project(f.pos);
      f.el.style.transform = `translate(${s.x}px, ${s.y}px) translate(-50%, -50%)`;
      f.el.style.opacity = s.visible ? String(Math.max(0, 1 - f.t / 1.2)) : "0";
      if (f.t > 1.2) { f.el.remove(); floats.splice(i, 1); }
    }
    const seen = new Set();
    for (const e of list) {
      if (!e._setup || !e.isValid || !e._living || e === P || e._dead) continue;
      const d = Math.hypot(e.location.x - P.location.x, e.location.z - P.location.z);
      if (d > 28) continue;
      const s = view.project({ x: e.location.x, y: e.location.y + (e._h ?? 1.8) + 0.45, z: e.location.z });
      if (!s.visible) continue;
      seen.add(e);
      let el = labels.get(e);
      if (!el) {
        el = document.createElement("div");
        el.className = "plate";
        el.innerHTML = `<div class="nm"></div><div class="bar"><i></i></div>`;
        $("#labels").appendChild(el);
        labels.set(e, el);
      }
      const pct = Math.max(0, Math.min(100, (e.hp.current / e.hp.max) * 100));
      el.querySelector(".nm").textContent = `${e.nameTag || e._name} ${+e.hp.current.toFixed(1)}/${e.hp.max}`;
      el.querySelector(".bar i").style.width = pct + "%";
      el.querySelector(".bar i").style.background = pct > 50 ? "#4ade80" : pct > 25 ? "#facc15" : "#f87171";
      el.style.transform = `translate(${s.x}px, ${s.y}px) translate(-50%, -100%)`;
      el.style.opacity = String(Math.max(0.35, 1 - d / 30));
    }
    for (const [e, el] of labels) if (!seen.has(e)) { el.remove(); labels.delete(e); }
  }

  /* ---------- แผงข้าง: บันทึก / ปัญหา ---------- */
  function log(level, text) {
    const box = $("#log-list");
    const row = document.createElement("div");
    row.className = "row " + level;
    row.textContent = text;
    box.appendChild(row);
    while (box.children.length > 400) box.firstChild.remove();
    if ($("#side").classList.contains("open")) box.scrollTop = box.scrollHeight;
  }
  const seenProblems = new Set();
  function problem(level, text) {
    const key = level + text;
    if (seenProblems.has(key)) return;
    seenProblems.add(key);
    problems[level] = (problems[level] ?? 0) + 1;
    const row = document.createElement("div");
    row.className = "row " + level;
    row.textContent = text;
    $("#prob-list").appendChild(row);
    const b = $("#prob-badge");
    b.textContent = problems.error ? `⛔ ${problems.error}` : `⚠ ${problems.warn}`;
    b.className = "badge " + (problems.error ? "error" : "warn");
    if (level === "error") toast(`⛔ สคริปต์ error: ${text.split("\n")[0].slice(0, 140)}`, "error");
  }
  function toast(text, cls = "") {
    const el = document.createElement("div");
    el.className = "toast " + cls;
    el.textContent = text;
    $("#toasts").appendChild(el);
    setTimeout(() => el.remove(), 6000);
    while ($("#toasts").children.length > 4) $("#toasts").firstChild.remove();
  }
  let evAgg = null;
  function event(kind, text) {
    log("ev", `${EV_TH[kind] ? EV_TH[kind] + ": " : ""}${text}`);
  }
  /** สรุปไทม์ไลน์ของตัวจำลอง (REPORT.timeline) ทีละ tick: พาร์ติเคิล ×20 … */
  function timeline(entries, tick) {
    if (!entries.length) return;
    const agg = new Map();
    for (const e of entries) {
      if (["damage", "heal", "actionbar", "kill", "give", "message", "title", "command"].includes(e.k)) continue;   // แสดงจากที่อื่นแล้ว
      const key = `${e.k}|${e.d}`;
      agg.set(key, (agg.get(key) ?? 0) + (e.n ?? 1));
    }
    const TH = { particle: "พาร์ติเคิล", sound: "เสียง", effect: "เอฟเฟกต์", push: "ผลัก", teleport: "วาร์ป", spawn: "เรียก", explosion: "ระเบิด",
      fire: "ติดไฟ", animation: "อนิเมชัน", block: "วางบล็อก", property: "property", durability: "ลดความทนทาน", drop: "ดรอป" };
    for (const [key, n] of agg) {
      const [k, d] = key.split("|");
      log("tl", `t${tick} ${TH[k] ?? k} ${d}${n > 1 ? ` ×${+n.toFixed(1)}` : ""}`);
    }
    void evAgg;
  }

  /* ---------- ตาย ---------- */
  function showDeath(by) {
    $("#dead-by").textContent = by || "";
    $("#dead").classList.add("on");
    document.exitPointerLock?.();
  }
  function hideDeath() { $("#dead").classList.remove("on"); }
  $("#dead-btn").onclick = () => onRespawn();

  /* ---------- ฟอร์มของ @minecraft/server-ui (ผู้เล่นกดเองได้) ---------- */
  function showForm(form) {
    if (formOpen) return Promise.resolve({ canceled: true, cancelationReason: "UserBusy" });
    document.exitPointerLock?.();
    const type = form.constructor.name;
    const box = $("#form-body");
    $("#form-title").innerHTML = mcText(form._title || "");
    const body = form._body ? `<div class="fbody">${mcText(form._body)}</div>` : "";
    return new Promise((resolve) => {
      const done = (r) => { $("#form").classList.remove("on"); formOpen = null; resolve(r); };
      formOpen = done;
      if (type === "ActionFormData") {
        box.innerHTML = body + form._items.map((t, i) => {
          const icon = form._icons?.[i] ? pack.texUrl(form._icons[i]) : null;
          return `<button class="fbtn" data-i="${i}">${icon ? `<img src="${esc(icon)}">` : ""}<span>${mcText(t)}</span></button>`;
        }).join("") + (form._items.length ? "" : `<div class="muted">(ไม่มีปุ่ม)</div>`);
        box.onclick = (e) => { const b = e.target.closest(".fbtn"); if (b) done({ canceled: false, selection: +b.dataset.i }); };
      } else if (type === "MessageFormData") {
        box.innerHTML = body + form._items.map((t, i) => `<button class="fbtn" data-i="${i}"><span>${mcText(t)}</span></button>`).join("");
        box.onclick = (e) => { const b = e.target.closest(".fbtn"); if (b) done({ canceled: false, selection: +b.dataset.i }); };
      } else {
        box.innerHTML = body + form._items.map(([kind, def, label, x], i) => {
          const lb = `<div class="flabel">${mcText(label ?? "")}</div>`;
          if (kind === "text") return `<label class="frow">${lb}<input data-i="${i}" type="text" value="${esc(def)}" placeholder="${esc(x?.placeholder ?? "")}"></label>`;
          if (kind === "toggle") return `<label class="frow toggle"><input data-i="${i}" type="checkbox" ${def ? "checked" : ""}>${lb}</label>`;
          if (kind === "slider") return `<label class="frow">${lb}<input data-i="${i}" type="range" min="${x?.min ?? 0}" max="${x?.max ?? 10}" step="${x?.step ?? 1}" value="${def}" oninput="this.nextElementSibling.textContent=this.value"><b>${def}</b></label>`;
          if (kind === "dropdown") return `<label class="frow">${lb}<select data-i="${i}">${(x?.options ?? []).map((o, k) => `<option value="${k}" ${k === def ? "selected" : ""}>${esc(String(o).replace(/§./g, ""))}</option>`).join("")}</select></label>`;
          return "";
        }).join("") + `<button class="fbtn submit">${mcText(form._submit || "ตกลง")}</button>`;
        box.onclick = (e) => {
          if (!e.target.closest(".submit")) return;
          const values = form._items.map(([kind, def], i) => {
            const el = box.querySelector(`[data-i="${i}"]`);
            if (!el) return def;
            if (kind === "toggle") return el.checked;
            if (kind === "slider") return +el.value;
            if (kind === "dropdown") return +el.value;
            return el.value;
          });
          done({ canceled: false, formValues: values });
        };
      }
      $("#form").classList.add("on");
    });
  }
  $("#form-x").onclick = () => formOpen?.({ canceled: true, cancelationReason: "UserClosed" });

  return {
    hearts, hotbar, cooldowns, armor, effects, actionBar, title, subtitle, chat, hint, itemName, fade, floatText, frame,
    log, problem, toast, event, timeline, showDeath, hideDeath, showForm,
    get formOpen() { return !!formOpen; },
    closeForm() { formOpen?.({ canceled: true, cancelationReason: "UserClosed" }); },
  };
}
