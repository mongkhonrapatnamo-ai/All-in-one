// ⚡ สร้างเร็ว — แบบฟอร์มสร้างไอเทมโดยไม่ใช้ AI (ใช้ตัวแปร/ฟังก์ชันกลางจาก app.js: $, api, post, esc, S, toast, modal
// และตัวต่อพลังจาก steps.js: stList, stNew, stExpand, stDuration, resultChip …)
const Q = {
  presets: null, where: {}, sounds: [], particles: [], data: null, slug: null, saveTimer: null,
  triggers: {}, compat: {}, groups: {}, sets: {}, eventWhen: {}, chargeAnims: [], mine: [], result: null, openTl: new Set(),
};

const KINDS = { weapon: "⚔️ อาวุธ", skill: "✨ ไอเทมสกิล", wearable: "👒 ของสวมใส่", menu: "📜 เมนู", tool: "⛏ เครื่องมือ", misc: "🧩 อื่น ๆ" };
const SLOTS = { head: "หัว", chest: "ตัว", legs: "ขา", feet: "เท้า", offhand: "มือซ้าย" };
const HAND_TRIGGERS = ["on_hit", "use", "charge", "while_held", "on_kill", "on_hurt", "on_jump", "on_sneak", "low_hp"];
const ABILITY_WHERE = { weapon: HAND_TRIGGERS, tool: HAND_TRIGGERS,
  wearable: ["while_worn", "on_hurt", "on_jump", "on_sneak", "low_hp", "on_kill", "use"],
  misc: ["use", "charge", "while_held", "on_kill", "on_hurt", "on_jump", "on_sneak", "low_hp"],
  skill: ["on_hit", "while_held", "on_kill", "on_hurt", "on_jump", "on_sneak", "low_hp"], menu: [] };
const CUSTOM = "__custom";
const CHARGE_TH = { bow: "ง้างธนู", spear: "ง้างหอก", crossbow: "หน้าไม้", block: "ยกโล่", brush: "แปรง", spyglass: "กล้องส่อง", none: "ไม่มีท่า" };

async function loadLibrary() {
  Q.mine = (await api("library")).mine || [];
}

async function loadPresets() {
  if (Q.presets) return;
  const [r] = await Promise.all([api("presets"), loadCatalog(), loadLibrary()]);
  Object.assign(Q, { presets: r.presets, where: r.where, sounds: r.sounds, particles: r.particles, triggers: r.triggers,
    compat: r.compat, groups: r.groups, sets: r.sets, eventWhen: r.event_when, chargeAnims: r.charge_anims });
}

function filesOf(kind) {
  const f = (S.project?.files || []);
  if (kind === "image") return f.filter((x) => /\.(png|tga|jpe?g)$/i.test(x.name)).map((x) => x.name);
  if (kind === "model") return f.filter((x) => x.role === "model").map((x) => x.name);
  return [];
}
function animNames() {
  return (S.project?.files || []).flatMap((f) => (f.info?.animations || []).map((a) => a.name));
}
function opt(list, cur, empty = "— ไม่ใช้ —") {
  return `<option value="">${empty}</option>` + list.map((v) => `<option ${v === cur ? "selected" : ""} value="${esc(v)}">${esc(v)}</option>`).join("");
}
const num = (label, path, v, ph) =>
  `<label>${esc(label)}<input type="number" step="any" data-path="${path}" value="${esc(v ?? "")}" placeholder="${esc(ph ?? "")}"></label>`;
const hasTarget = (where) => !!Q.triggers[where]?.target;
const whereShort = (w) => String(Q.where[w] || w).replace(/…$/, "").replace(/แล้ว$/, "");

/** ความสามารถสำเร็จรูปที่ใช้กับตัวเริ่มนี้ได้ */
function presetsFor(where) {
  const ok = Q.compat[where] || [where];
  return Object.entries(Q.presets).filter(([, p]) => p.where.some((w) => ok.includes(w)));
}
/** พลังในคลังของฉันที่ใช้ตรงนี้ได้ (พลังที่ใช้ "ตัวที่โดน" ใช้ได้เฉพาะที่มีตัวที่โดน) */
function minesFor(where) {
  return Q.mine.filter((m) => !(m.where || []).some(hasTarget) || hasTarget(where));
}

/* ---------- ช่องปรับค่าของความสามารถสำเร็จรูป ---------- */
function paramInputs(presetId, params, path) {
  const p = Q.presets[presetId];
  if (!p) return "";
  const custom = S.project?.custom || {};
  return Object.entries(p.params).map(([k, d]) => {
    const v = params?.[k] ?? "";
    const attr = `data-path="${path}.params.${k}"`;
    if (d.type === "sound") {
      const list = [...(custom.sounds || []), ...Q.sounds];
      return `<label>${esc(d.th)}<select ${attr}>${opt(list, v || d.default, `ค่าเริ่ม (${d.default})`)}</select></label>`;
    }
    if (d.type === "particle") {
      const list = [...(custom.particles || []), ...Q.particles];
      return `<label>${esc(d.th)}<select ${attr}>${opt(list, v || d.default, `ค่าเริ่ม (${d.default})`)}</select></label>`;
    }
    if (d.type === "animation") {
      return `<label>${esc(d.th)}<select ${attr}>${opt(animNames(), v, "— เลือกท่า —")}</select></label>`;
    }
    if (d.type === "text") return `<label>${esc(d.th)}<input class="q-text" ${attr} value="${esc(v)}" placeholder="${esc(d.default)}"></label>`;
    if (d.type === "item") return `<label>${esc(d.th)}<input class="q-text" list="dl-items" ${attr} value="${esc(v)}" placeholder="${esc(d.default)}"></label>`;
    return `<label>${esc(d.th)}<input type="number" step="any" ${attr} value="${esc(v)}" placeholder="${d.default}" min="${d.min ?? ""}" max="${d.max ?? ""}"></label>`;
  }).join("");
}

/* ---------- ช่อง "ความสามารถ": สำเร็จรูป / คลังของฉัน / ต่อเอง ---------- */
function isCustom(obj) {
  return obj.preset === CUSTOM || (!obj.preset && obj.steps?.length);
}

function powerSelect(obj, P, where) {
  const cur = isCustom(obj) ? CUSTOM : obj.preset || "";
  let h = `<label>ความสามารถ<select data-path="${P}.preset"><option value="">— เลือก —</option>
    <option value="${CUSTOM}" ${cur === CUSTOM ? "selected" : ""}>🧱 ต่อเอง (ตัวต่อพลัง)</option>`;
  const mine = minesFor(where);
  if (mine.length) h += `<optgroup label="⭐ คลังของฉัน">` + mine.map((m) => `<option value="my:${esc(m.id)}">${esc(m.name)}</option>`).join("") + `</optgroup>`;
  const byGroup = {};
  for (const [id, p] of presetsFor(where)) (byGroup[p.group || "misc"] ||= []).push([id, p]);
  for (const [g, gname] of Object.entries(Q.groups)) {
    if (!byGroup[g]) continue;
    h += `<optgroup label="${esc(gname)}">` + byGroup[g].map(([id, p]) => `<option value="${id}" ${id === cur ? "selected" : ""}>${esc(p.th)}</option>`).join("") + `</optgroup>`;
  }
  return h + `</select></label>`;
}

/** คืน {head, body}: head = ช่องเลือก + ค่าปรับ, body = ตัวต่อพลัง (เต็มความกว้าง) */
function powerEditor(obj, P, where) {
  const custom = isCustom(obj);
  let head = powerSelect(obj, P, where);
  if (!custom) head += paramInputs(obj.preset, obj.params, P);
  if (obj.preset && !custom) head += `<button class="ghost small" data-edit="${P}" title="เปิดเป็นบล็อก แก้ได้ทุกอย่าง">✏️ แก้ละเอียด</button>`;
  if (custom) head += `<button class="ghost small" data-save="${P}" data-where="${where}" title="เก็บไว้ใช้ซ้ำทุกโปรเจกต์">💾 เก็บเข้าคลัง</button>`;
  const dur = stDuration(custom ? obj.steps : obj.preset ? stExpand(obj.preset, obj.params) : []);
  if (dur > 0.05) head += `<span class="muted small" title="เวลาที่พลังนี้ทำงานโดยประมาณ">⏱ ~${dur.toFixed(1)} วิ</span>`;
  const body = custom ? `<div class="st-wrap">${stList(obj.steps || [], `${P}.steps`, hasTarget(where))}</div>` : "";
  return { head, body };
}

/** ช่องตั้งค่าเฉพาะของตัวเริ่มแต่ละแบบ (คูลดาวน์ / ทุกกี่วิ / เลือดกี่ % / ชาร์จ) */
function triggerInputs(ab, A, where) {
  const T = Q.triggers[where] || {};
  let h = "";
  if (where === "while_held" || where === "while_worn") h += num("ทำทุกกี่วิ", `${A}.every`, ab.every, 1);
  else if (T.cooldown !== null && T.cooldown !== undefined) h += num("คูลดาวน์ (วิ)", `${A}.cooldown`, ab.cooldown, T.cooldown);
  if (where === "low_hp") h += num("เลือดต่ำกว่า %", `${A}.percent`, ab.percent, 30);
  if (where === "charge") {
    h += num("ชาร์จเต็มกี่วิ", `${A}.charge_full`, ab.charge_full, 1.5) + num("ต้องกดค้างอย่างน้อย (วิ)", `${A}.charge_min`, ab.charge_min, 0.2)
      + `<label>ท่าตอนกดค้าง<select data-path="${A}.anim">${Q.chargeAnims.map((a) =>
        `<option value="${a}" ${a === (ab.anim || "bow") ? "selected" : ""}>${CHARGE_TH[a] || a}</option>`).join("")}</select></label>`
      + num("เดินช้าลงเหลือ (0-1)", `${A}.slow`, ab.slow, 0.5)
      + `<span class="muted small">ดาเมจ / ฮีล / แรงผลัก คูณตามเวลาที่กดค้าง (ต่ำสุด 20%)</span>`;
  }
  return h;
}

/* ---------- วาดแบบฟอร์ม ---------- */
function renderQuick() {
  const box = $("#q-items");
  if (!box || !Q.presets) return;
  stRefreshProjectLists();
  const q = Q.data || { items: [] };
  $("#q-pack").value = q.pack_name || S.project?.name || "";
  $("#q-mana").checked = !!q.mana?.enabled;
  $("#q-mana-max").value = q.mana?.max ?? 100;
  const images = filesOf("image"), models = filesOf("model"), anims = animNames();
  box.innerHTML = q.items.length ? "" : `<div class="muted">ยังไม่มีไอเทม — โยนไฟล์แล้วกด 🧩 จัดไฟล์อัตโนมัติ หรือกด ＋ ไอเทม</div>`;
  q.items.forEach((it, i) => {
    const P = `items.${i}`;
    const kind = it.kind || "misc";
    const icon = it.icon ? `/api/projects/${encodeURIComponent(S.slug)}/input/${encodeURIComponent(it.icon)}` : "";
    let h = `<div class="q-head"><div class="q-thumb" style="${icon ? `background-image:url('${icon}')` : ""}"></div>
      <input class="q-name" data-path="${P}.name" value="${esc(it.name || "")}" placeholder="ชื่อไอเทม (ไทยได้)">
      <select data-path="${P}.kind" data-rerender="1">${Object.entries(KINDS).map(([k, v]) => `<option value="${k}" ${k === kind ? "selected" : ""}>${v}</option>`).join("")}</select>
      ${kind !== "menu" ? `<button class="ghost small" data-applyset="${i}" title="ใส่พลังทั้งชุดทีเดียว (ธาตุไฟ นักฆ่า ผู้พิทักษ์ …)">🎁 เซ็ตพลัง</button>` : ""}
      <button class="ghost small" data-del="${P}" title="ลบไอเทม">✕</button></div>`;
    h += `<div class="q-grid">
      <label>ไอคอน<select data-path="${P}.icon">${opt(images, it.icon)}</select></label>
      <label>โมเดล<select data-path="${P}.model">${opt(models, it.model)}</select></label>
      <label>เท็กซ์เจอร์โมเดล<select data-path="${P}.texture">${opt(images, it.texture)}</select></label>`;
    if (kind === "weapon" || kind === "tool") h += `<label>ดาเมจ<input type="number" data-path="${P}.damage" value="${esc(it.damage ?? 7)}"></label>`;
    if (kind === "wearable") h += `<label>ใส่ที่<select data-path="${P}.slot">${Object.entries(SLOTS).map(([k, v]) => `<option value="${k}" ${k === (it.slot || "head") ? "selected" : ""}>${v}</option>`).join("")}</select></label>`;
    if (kind !== "menu") h += num("ความทนทาน (ว่าง = ไม่พัง)", `${P}.durability`, it.durability, "ไม่พัง");
    if (it.model && kind !== "wearable") {
      h += `<label>ท่าถือ (บุคคลที่ 3)<select data-path="${P}.animations.third_person">${opt(anims, it.animations?.third_person)}</select></label>
            <label>ท่าถือ (บุคคลที่ 1)<select data-path="${P}.animations.first_person">${opt(anims, it.animations?.first_person)}</select></label>`;
    }
    h += `<label class="check" style="grid-auto-flow:column;justify-content:start"><input type="checkbox" data-path="${P}.glint" ${it.glint ? "checked" : ""}> เรืองแสง</label></div>`;

    // ความสามารถ (เมื่อไหร่ → ทำอะไร)
    const wheres = ABILITY_WHERE[kind] || [];
    if (wheres.length) {
      h += `<div class="q-sub"><div class="q-sub-title">ความสามารถ (เมื่อไหร่ → ทำอะไร) <button class="ghost small" data-add="${P}.abilities">＋ เพิ่ม</button></div>`;
      (it.abilities || []).forEach((ab, j) => {
        const A = `${P}.abilities.${j}`;
        const w = wheres.includes(ab.where) ? ab.where : wheres[0];
        if (ab.where !== w) {            // เปลี่ยนชนิดไอเทมแล้ว "เมื่อ…" เดิมใช้ไม่ได้ → แก้ข้อมูลให้ตรงกับที่แสดง
          ab.where = w;
          if (ab.preset && ab.preset !== CUSTOM && !presetsFor(w).some(([id]) => id === ab.preset)) { ab.preset = ""; ab.params = {}; }
        }
        const pe = powerEditor(ab, A, w);
        h += `<div class="q-row"><label>เมื่อ<select data-path="${A}.where" data-rerender="1">${wheres.map((x) =>
          `<option value="${x}" ${x === w ? "selected" : ""}>${esc(Q.where[x] || x)}</option>`).join("")}</select></label>
          ${pe.head}${triggerInputs(ab, A, w)}<button class="ghost small danger" data-del="${A}" title="ลบ">✕</button>${pe.body}</div>`;
      });
      h += itemResults(i) + `</div>`;
    }
    // สกิล (ไอเทมสกิล: กดใช้ = ร่าย, ย่อ+กด = สลับ)
    if (kind === "skill") {
      h += `<div class="q-sub"><div class="q-sub-title">สกิล (กดใช้ = ร่าย · ย่อ+กด = สลับสกิล) <button class="ghost small" data-add="${P}.skills">＋ สกิล</button></div>`;
      (it.skills || []).forEach((sk, j) => {
        const K = `${P}.skills.${j}`;
        const pe = powerEditor(sk, K, "skill");
        const sid = Q.result?.map?.skills?.[`${i}.${j}`];
        h += `<div class="q-row"><label>ชื่อสกิล<input class="q-text" data-path="${K}.name" value="${esc(sk.name || "")}"></label>
          ${pe.head}${num("คูลดาวน์", `${K}.cooldown`, sk.cooldown ?? 5)}${num("มานา", `${K}.mana`, sk.mana ?? 0)}
          <button class="ghost small danger" data-del="${K}" title="ลบ">✕</button>${pe.body}
          ${sid ? resultChip(Q.result.playtest?.skills?.[sid], `skill|${sid}`, "ผลสกิลนี้", [sk]) : ""}</div>`;
      });
      h += `</div>`;
    }
    // เมนู (ปุ่มละความสามารถ) หรือเปิดตู้เสื้อผ้า
    if (kind === "menu") {
      h += `<div class="q-sub"><div class="q-sub-title"><label class="check"><input type="checkbox" data-path="${P}.wardrobe" data-rerender="1" ${it.wardrobe ? "checked" : ""}> ไอเทมนี้เปิดตู้เสื้อผ้า</label>
        ${it.wardrobe ? "" : `<button class="ghost small" data-add="${P}.buttons">＋ ปุ่ม</button>`}</div>`;
      if (!it.wardrobe) {
        (it.buttons || []).forEach((b, j) => {
          const B = `${P}.buttons.${j}`;
          const pe = powerEditor(b, B, "button");
          const mk = Q.result?.map?.buttons?.[`${i}.${j}`];
          h += `<div class="q-row"><label>ข้อความปุ่ม<input class="q-text" data-path="${B}.text" value="${esc(b.text || "")}"></label>
            ${pe.head}<button class="ghost small danger" data-del="${B}" title="ลบ">✕</button>${pe.body}
            ${mk ? resultChip(Q.result.playtest?.menus?.[mk], `menu|${mk}`, "ผลปุ่มนี้", [b]) : ""}</div>`;
        });
      }
      h += `</div>`;
    }
    const el = document.createElement("div");
    el.className = "q-item";
    el.innerHTML = h;
    box.appendChild(el);
  });
  renderWardrobe(images, models);
  renderPackSection();
}

/** ผลทดลองของไอเทม i แยกตามตัวเริ่ม (จากการสร้างครั้งล่าสุด) */
function itemResults(i) {
  const R = Q.result;
  const id = R?.map?.items?.[i];
  if (!id || !R.playtest) return "";
  const key = `${R.map.ns || "mb"}:${id}`;
  const d = R.playtest.items?.[key];
  if (!d) return "";
  const chips = Object.keys(Q.triggers).filter((t) => d[t]).map((t) => resultChip(d[t], `${key}|${t}`, whereShort(t), (Q.data.items[i]?.abilities || []).filter((a) => a.where === t)));
  return chips.length ? `<div class="q-results">${chips.join("")}</div>` : "";
}

function renderWardrobe(images, models) {
  const box = $("#q-wardrobe");
  const wd = Q.data?.wardrobe;
  if (!wd?.categories?.length) { box.innerHTML = ""; return; }
  let h = `<div class="q-item"><div class="q-head"><b>👗 ตู้เสื้อผ้า</b><input class="q-name" data-path="wardrobe.title" value="${esc(wd.title || "ตู้เสื้อผ้า")}">
    <button class="ghost small" data-add="wardrobe.categories">＋ หมวด</button></div>`;
  wd.categories.forEach((c, i) => {
    const C = `wardrobe.categories.${i}`;
    h += `<div class="q-sub"><div class="q-sub-title"><input class="q-text" data-path="${C}.name" value="${esc(c.name || "")}">
      <span class="muted small">id: ${esc(c.id)}</span>
      <button class="ghost small" data-add="${C}.options">＋ แบบ</button><button class="ghost small" data-del="${C}">✕ หมวด</button></div>`;
    (c.options || []).forEach((o, j) => {
      const O = `${C}.options.${j}`;
      h += `<div class="q-row"><label>ชื่อแบบ<input class="q-text" data-path="${O}.name" value="${esc(o.name || "")}"></label>
        <label>โมเดล<select data-path="${O}.model">${opt(models, o.model)}</select></label>
        <label>เท็กซ์เจอร์<select data-path="${O}.texture">${opt(images, o.texture)}</select></label>
        <label>รูปปุ่ม<select data-path="${O}.icon">${opt(images, o.icon)}</select></label>
        <span class="muted small">แบบที่ ${j + 1}</span>
        <button class="ghost small" data-del="${O}">✕</button></div>`;
    });
    h += `</div>`;
  });
  box.innerHTML = h + `</div>`;
}

/** ทั้งแพ็ก: เหตุการณ์ (เข้าเกม / เกิดใหม่ / ทุก X วิ) + โบนัสใส่ครบเซ็ต */
function renderPackSection() {
  const box = $("#q-pack-sec");
  const q = Q.data;
  if (!box) return;
  if (!q) { box.innerHTML = ""; return; }
  const items = q.items || [];
  const R = Q.result;
  let h = `<div class="q-item"><div class="q-head"><b>⏱ ทั้งแพ็ก</b><span class="muted small">ไม่ผูกกับไอเทม — ทำกับผู้เล่นทุกคน</span><div class="grow"></div>
    <button class="ghost small" data-add="events">＋ เหตุการณ์</button><button class="ghost small" data-add="sets">＋ โบนัสใส่ครบเซ็ต</button></div>`;
  (q.events || []).forEach((e, i) => {
    const E = `events.${i}`;
    const pe = powerEditor(e, E, "event");
    const k = R?.map?.events?.[String(i)];
    h += `<div class="q-row"><label>เมื่อ<select data-path="${E}.when" data-rerender="1">${Object.entries(Q.eventWhen).map(([w, t]) =>
      `<option value="${w}" ${w === (e.when || "join") ? "selected" : ""}>${esc(t)}</option>`).join("")}</select></label>
      ${e.when === "every" ? num("ทุกกี่วิ", `${E}.seconds`, e.seconds, 10) : ""}${pe.head}
      <button class="ghost small danger" data-del="${E}" title="ลบ">✕</button>${pe.body}
      ${k !== undefined ? resultChip(R.playtest?.events?.[k], `event|${k}`, "ผล", [e]) : ""}</div>`;
  });
  (q.sets || []).forEach((s, i) => {
    const T = `sets.${i}`;
    const pe = powerEditor(s, T, "set");
    const k = R?.map?.sets?.[String(i)];
    const boxes = items.map((it, n) => `<label class="st-chk"><input type="checkbox" data-setitem="${T}" data-idx="${n}" ${(s.items || []).includes(n) ? "checked" : ""}> ${esc(it.name || `ไอเทม ${n + 1}`)}</label>`).join("");
    h += `<div class="q-row"><label>ชื่อเซ็ต<input class="q-text" data-path="${T}.name" value="${esc(s.name || "")}" placeholder="เช่น ชุดอัศวิน"></label>
      <div class="q-setitems"><span class="muted small">ใส่/ถือครบ:</span>${boxes || `<span class="muted small">ยังไม่มีไอเทม</span>`}</div>
      ${num("ทำทุกกี่วิ", `${T}.every`, s.every, 1)}${pe.head}<button class="ghost small danger" data-del="${T}" title="ลบ">✕</button>${pe.body}
      ${k !== undefined ? resultChip(R.playtest?.sets?.[k], `set|${k}`, "ผล", [s]) : ""}</div>`;
  });
  if (!(q.events || []).length && !(q.sets || []).length) {
    h += `<div class="muted small">เช่น เข้าเกมแล้วโชว์ข้อความ + ให้ไอเทม · ทุก 10 วิ ฮีลทุกคน · ใส่หมวก + รองเท้าครบเซ็ตแล้ววิ่งเร็ว</div>`;
  }
  box.innerHTML = h + `</div>`;
}

/* ---------- อ่าน/เขียนค่าตาม data-path ---------- */
function getAt(obj, path) {
  return path.split(".").reduce((o, k) => (o == null ? o : o[k]), obj);
}
function setAt(obj, path, value) {
  const keys = path.split(".");
  let o = obj;
  keys.slice(0, -1).forEach((k, i) => {
    if (o[k] == null) o[k] = /^\d+$/.test(keys[i + 1]) ? [] : {};
    o = o[k];
  });
  o[keys[keys.length - 1]] = value;
}
function parentOf(path) {
  const keys = path.split(".");
  const idx = Number(keys.pop());
  return { list: getAt(Q.data, keys.join(".")), idx };
}
const clone = (x) => JSON.parse(JSON.stringify(x));

function changed(rerender = true) {
  Q.data._auto = false;
  if (rerender) renderQuick();
  scheduleSave();
}

/** เลือกความสามารถ: สำเร็จรูป / จากคลังของฉัน / ต่อเอง (ถ้าเลือกสำเร็จรูปไว้ก่อน → แปลงเป็นบล็อกให้แก้ต่อ) */
function choosePower(base, value) {
  const obj = getAt(Q.data, base) || {};
  const prev = obj.preset;
  if (String(value).startsWith("my:")) {
    const m = Q.mine.find((x) => `my:${x.id}` === value);
    obj.preset = CUSTOM;
    obj.steps = clone(m?.steps || []);
    obj.params = {};
    if ("name" in obj && !obj.name && m) obj.name = m.name;
    if ("text" in obj && !obj.text && m) obj.text = m.name;
  } else if (value === CUSTOM) {
    obj.steps = prev && prev !== CUSTOM ? stExpand(prev, obj.params) : (obj.steps || []);
    obj.preset = CUSTOM;
    obj.params = {};
  } else {
    obj.preset = value;
    obj.params = {};
    delete obj.steps;
    const pc = Q.presets[value]?.cooldown;
    if (pc !== undefined && (obj.cooldown === undefined || obj.cooldown === "")) obj.cooldown = pc;
  }
  setAt(Q.data, base, obj);
}

function onInput(e) {
  const el = e.target;
  if (!Q.data) return;
  if (el.dataset.setitem) {                 // ชิ้นในเซ็ต (เก็บเป็นลำดับไอเทม)
    const s = getAt(Q.data, el.dataset.setitem);
    const n = Number(el.dataset.idx);
    s.items = (s.items || []).filter((x) => x !== n);
    if (el.checked) s.items.push(n);
    return changed(false);
  }
  const path = el.dataset.path;
  if (!path) return;
  let v = el.type === "checkbox" ? el.checked : el.value;
  if (el.type === "number") {
    v = el.value === "" ? "" : Number(el.value);
    if (v !== "" && el.dataset.scale) v = Math.round(v * Number(el.dataset.scale));
    else if (v !== "" && el.dataset.int) v = Math.round(v);
  }
  if (el.dataset.stepdo) {                  // เปลี่ยนคำสั่งของบล็อก → บล็อกใหม่พร้อมค่าเริ่ม (ขั้นข้างในเก็บไว้ถ้าใช้ต่อได้)
    const sp = path.replace(/\.do$/, "");
    const old = getAt(Q.data, sp) || {};
    const fresh = stNew(v, el.dataset.ht === "1");
    if (Array.isArray(old.steps) && old.steps.length && "steps" in fresh) fresh.steps = old.steps;
    setAt(Q.data, sp, fresh);
    return changed();
  }
  if (path.endsWith(".preset")) {
    choosePower(path.replace(/\.preset$/, ""), v);
    return changed();
  }
  setAt(Q.data, path, v);
  changed(!!el.dataset.rerender);
}

function onClick(e) {
  const t = e.target.closest("[data-add],[data-del],[data-addstep],[data-move],[data-dup],[data-fold],[data-edit],[data-save],[data-tl],[data-applyset]");
  if (!t || !Q.data) return;
  const d = t.dataset;
  if (d.tl !== undefined) {                 // เปิด/ปิดไทม์ไลน์ (ไม่ต้องบันทึก)
    Q.openTl.has(d.tl) ? Q.openTl.delete(d.tl) : Q.openTl.add(d.tl);
    return renderQuick();
  }
  if (d.applyset !== undefined) return openSetPicker(Number(d.applyset));
  if (d.save) return savePower(d.save, d.where);
  if (d.add) {
    const path = d.add;
    const list = getAt(Q.data, path) || [];
    const fresh = path.endsWith("abilities") ? { where: "", preset: "", params: {} }
      : path.endsWith("skills") ? { name: "", preset: "", params: {}, cooldown: 5, mana: 0 }
      : path.endsWith("buttons") ? { text: "", preset: "", params: {} }
      : path.endsWith("categories") ? { id: `cat${list.length + 1}`, name: "หมวดใหม่", options: [] }
      : path.endsWith("options") ? { name: "", model: "", texture: "", icon: null }
      : path === "events" ? { when: "join", preset: "", params: {} }
      : path === "sets" ? { name: "", items: [], preset: "", params: {} } : {};
    list.push(fresh);
    setAt(Q.data, path, list);
  } else if (d.del) {
    const { list, idx } = parentOf(d.del);
    if (Array.isArray(list)) list.splice(idx, 1);
    if (/^items\.\d+$/.test(d.del)) {       // ลบไอเทม → ลำดับในเซ็ตเลื่อนตาม
      for (const s of Q.data.sets || []) s.items = (s.items || []).filter((n) => n !== idx).map((n) => (n > idx ? n - 1 : n));
    }
  } else if (d.addstep) {
    const list = getAt(Q.data, d.addstep) || [];
    list.push({ do: "" });
    setAt(Q.data, d.addstep, list);
  } else if (d.move) {
    const { list, idx } = parentOf(d.move);
    const to = idx + Number(d.dir);
    if (!Array.isArray(list) || to < 0 || to >= list.length) return;
    [list[idx], list[to]] = [list[to], list[idx]];
  } else if (d.dup) {
    const { list, idx } = parentOf(d.dup);
    list.splice(idx + 1, 0, clone(list[idx]));
  } else if (d.fold) {
    const s = getAt(Q.data, d.fold);
    s._c = !s._c;
  } else if (d.edit) {
    const obj = getAt(Q.data, d.edit);
    obj.steps = stExpand(obj.preset, obj.params);
    obj.preset = CUSTOM;
    obj.params = {};
  }
  changed();
}

/* ---------- คลังพลัง / เซ็ตพลัง ---------- */
async function savePower(path, where) {
  const obj = getAt(Q.data, path);
  const v = await modal("💾 เก็บเข้าคลังพลังของฉัน", `<div class="form"><label>ชื่อพลัง<input id="lib-name" value="${esc(obj.name || obj.text || "")}" placeholder="เช่น ลูกไฟสามลูก"></label>
    <div class="muted small">ใช้ซ้ำได้ทุกโปรเจกต์ — เลือกจาก "⭐ คลังของฉัน" ในช่องความสามารถ</div></div>`,
  [{ text: "ยกเลิก", value: null }, { text: "เก็บ", value: "ok", primary: true }]);
  if (v !== "ok") return;
  try {
    const r = await post("library", { name: $("#lib-name").value, where: [where], steps: obj.steps });
    Q.mine = r.mine;
    toast(`เก็บ "${r.entry.name}" แล้ว`);
    renderQuick();
  } catch (err) { toast("❌ " + err.message, 4000); }
}

async function openLibrary() {
  await loadLibrary();
  const rows = Q.mine.map((m) => `<li><b>${esc(m.name)}</b> <span class="muted small">(${(m.where || []).map(whereShort).join(", ") || "ทุกที่"} · ${m.steps.length} ขั้น)</span>
    <button class="ghost small danger" data-libdel="${esc(m.id)}">ลบ</button></li>`).join("");
  const sets = Object.values(Q.sets).map((s) => `<li><b>${esc(s.th)}</b> <span class="muted small">${esc(s.desc)}</span></li>`).join("");
  const byGroup = {};
  for (const p of Object.values(Q.presets)) (byGroup[p.group || "misc"] ||= []).push(p.th);
  const pre = Object.entries(Q.groups).filter(([g]) => byGroup[g]).map(([g, name]) => `<li><b>${esc(name)}</b>: ${byGroup[g].map(esc).join(" · ")}</li>`).join("");
  const done = modal("📚 คลังพลัง", `<h4>⭐ ของฉัน (${Q.mine.length})</h4>
    ${rows ? `<ul class="lib-list">${rows}</ul>` : `<p class="muted">ยังไม่มี — เลือก "🧱 ต่อเอง" ต่อบล็อกเสร็จแล้วกด 💾 เก็บเข้าคลัง</p>`}
    <div class="row"><a class="btn" href="/api/library/export" download="moonveil_powers.json">⬇ ส่งออกเป็นไฟล์</a>
      <label class="btn">⬆ นำเข้าไฟล์ .json<input type="file" id="lib-import" accept=".json" hidden></label></div>
    <h4>🎁 เซ็ตพลังสำเร็จรูป</h4><ul>${sets}</ul><p class="muted small">ใส่ให้ไอเทม: กดปุ่ม 🎁 เซ็ตพลัง ที่หัวไอเทม</p>
    <h4>✨ สำเร็จรูป ${Object.keys(Q.presets).length} แบบ</h4><ul>${pre}</ul>`, [{ text: "ปิด" }], { wide: true });
  $("#modal-body").onclick = async (e) => {
    const b = e.target.closest("[data-libdel]");
    if (!b) return;
    const r = await api(`library/${encodeURIComponent(b.dataset.libdel)}`, { method: "DELETE" });
    Q.mine = r.mine;
    b.closest("li").remove();
    toast("ลบแล้ว");
  };
  $("#lib-import").onchange = async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    try {
      const r = await post("library/import", JSON.parse(await f.text()));
      Q.mine = r.mine;
      toast(`นำเข้า ${r.count} พลังแล้ว`);
      $("#modal-buttons button")?.click();
      openLibrary();
    } catch (err) { toast("❌ ไฟล์ไม่ถูกต้อง: " + err.message, 4000); }
  };
  await done;
  $("#modal-body").onclick = null;
  renderQuick();
}

async function openSetPicker(i) {
  const it = Q.data.items[i];
  const cards = Object.entries(Q.sets).map(([id, s]) => `<button class="set-card" data-pick="${id}"><b>${esc(s.th)}</b><span class="muted small">${esc(s.desc)}</span></button>`).join("");
  const done = modal(`🎁 ใส่เซ็ตพลังให้ "${it.name || "ไอเทม"}"`, `<p class="muted small">กดเลือกแล้วระบบใส่ความสามารถให้ครบชุด (ปรับค่าหรือแก้ละเอียดต่อได้)</p><div class="set-list">${cards}</div>`,
    [{ text: "ยกเลิก", value: null }], { wide: true });
  $("#modal-body").onclick = (e) => {
    const b = e.target.closest("[data-pick]");
    if (!b) return;
    applySet(i, b.dataset.pick);
    $("#modal-buttons button")?.click();
  };
  await done;
  $("#modal-body").onclick = null;
}

/** ใส่เซ็ตพลัง: สกิลไปที่สกิล (ไอเทมสกิล) / ปุ่ม (เมนู) / กดใช้ + ชาร์จ (อาวุธ) · ส่วนที่ไอเทมชนิดนี้ใช้ไม่ได้ข้ามไป */
function applySet(i, id) {
  const it = Q.data.items[i];
  const set = Q.sets[id];
  const kind = it.kind || "misc";
  const wheres = ABILITY_WHERE[kind] || [];
  const added = [], skipped = [];
  it.abilities = it.abilities || [];
  it.skills = it.skills || [];
  for (const part of set.parts) {
    const pre = Q.presets[part.preset];
    if (!pre) continue;
    const name = part.name || pre.th;
    let where = part.where === "while" ? (kind === "wearable" ? "while_worn" : "while_held") : part.where;
    if (where === "skill") {
      if (kind === "skill") {
        it.skills.push({ name, preset: part.preset, params: clone(part.params || {}), cooldown: part.cooldown ?? 5, mana: 0 });
        added.push(`สกิล ${name}`);
        continue;
      }
      const used = new Set(it.abilities.map((a) => a.where));
      where = ["use", "charge"].find((w) => wheres.includes(w) && !used.has(w));
      if (!where) { skipped.push(name); continue; }
    }
    if (!wheres.includes(where)) { skipped.push(name); continue; }
    it.abilities.push({ where, preset: part.preset, params: clone(part.params || {}), cooldown: part.cooldown ?? pre.cooldown });
    added.push(`${whereShort(where)} → ${name}`);
  }
  changed();
  toast(`ใส่เซ็ต ${set.th}: ${added.join(" · ")}` + (skipped.length ? ` (ข้าม: ${skipped.join(", ")} — ไอเทมชนิดนี้ใช้ไม่ได้)` : ""), 6000);
}

/* ---------- ข้อความ error เป็นภาษาคน (ตัวตรวจเขียนเป็นอังกฤษไว้ให้ AI อ่าน) ---------- */
const NEST_TH = { steps: "ข้างใน", else: "ถ้าไม่ใช่", on_hit: "เมื่อโดน", on_end: "เมื่อจบ", on_each: "แต่ละตัว" };
const ERR_TH = [
  [/sound '([^']*)' does not exist in game or pack/, "เสียง '$1' ไม่มีในเกม/แพ็ก"],
  [/particle '([^']*)' does not exist in game or pack/, "พาร์ติเคิล '$1' ไม่มีในเกม/แพ็ก"],
  [/effect '([^']*)' does not exist/, "เอฟเฟกต์ '$1' ไม่มีจริง"],
  [/animation '([^']*)' not found\. Use the exact animation name \(starts with 'animation\.'\)/, "ไม่เจอท่า '$1' (ชื่อต้องขึ้นต้นด้วย animation.)"],
  [/entity '([^']*)' (unknown \(use minecraft:zombie style ids\)|does not exist in vanilla)/, "มอน '$1' ไม่มีจริง (ต้องเป็นแบบ minecraft:zombie)"],
  [/block '([^']*)' does not exist/, "บล็อก '$1' ไม่มีจริง"],
  [/item '([^']*)' does not exist/, "ไอเทม '$1' ไม่มีจริง"],
  [/missing required field '(\w+)'/, (_, f) => `ยังไม่ได้กรอกช่อง "${FIELD_TH[f] || f}"`],
  [/unknown action ''.*/, "ยังไม่ได้เลือกคำสั่ง"],
  [/check '(\w+)' needs '(\w+)'.*/, (_, c, f) => `เงื่อนไข "${ENUM_TH.check[c] || c}" ต้องกรอก "${FIELD_TH[f] || f}"`],
  [/target='target' only works.*/, `"ตัวที่โดน" ใช้ได้เฉพาะตอนตีโดน / ลูกโดน / โดนตี — เปลี่ยนเป็น "ตัวที่เล็ง" หรือ "ศัตรูรอบ ๆ"`],
  [/(\w+)='target' needs something that was hit.*/, `"ตัวที่โดน" ใช้ได้เฉพาะตอนตีโดน / ลูกโดน / โดนตี — เปลี่ยนเป็น "จุดที่เล็ง"`],
  [/who='target' only works.*/, `เช็ค "ตัวที่โดน" ได้เฉพาะตอนตีโดน / โดนตี`],
  [/wardrobe category '([^']*)' does not exist.*/, "ไม่มีหมวด '$1' ในตู้เสื้อผ้า"],
  [/has no steps \(does nothing\)/, "ยังไม่มีขั้นตอน (ไม่ทำอะไรเลย)"],
  [/pick which items make up the set/, "ยังไม่ได้ติ๊กชิ้นในเซ็ต"],
  [/too many repetitions.*/, "ทำซ้ำเยอะเกิน (รอบ × ขั้น > 400) เกมจะแลค"],
  [/(\w+) file '([^']*)' was not uploaded.*/, "ไม่มีไฟล์ '$2' ที่โยนมา"],
  [/has a model but no texture file/, "มีโมเดลแต่ยังไม่ได้เลือกเท็กซ์เจอร์"],
  [/ — closest: /, " — ใกล้เคียง: "], [/from uploaded files: /, "ในไฟล์ที่โยนมา: "],
];

function thaiError(msg, map) {
  const names = Object.fromEntries((map?.items || []).map((id, i) => [id, Q.data?.items?.[i]?.name || id]));
  let s = String(msg)
    .replace(/^item ([\w]+)\.(\w+)/, (_, id, t) => `${names[id] || id} › ${whereShort(t)}`)
    .replace(/^item ([\w]+)/, (_, id) => names[id] || id)
    .replace(/^skill (\w+)/, "สกิล $1")
    .replace(/^menu (\w+)\.button\[(\d+)\]/, (_, m, b) => `เมนู › ปุ่ม ${+b + 1}`)
    .replace(/^event\[(\d+)\] \w+/, (_, i) => `เหตุการณ์ ${+i + 1}`)
    .replace(/^set\[(\d+)\] [^[:]*/, (_, i) => `โบนัสเซ็ต ${+i + 1}`)
    .replace(/\.(steps|else|on_hit|on_end|on_each)\b/g, (_, k) => ` › ${NEST_TH[k]}`)
    .replace(/\[(\d+)\] (\w+)/g, (_, i, a) => ` › ขั้น ${+i + 1} (${ACT_TH[a] || a})`);
  for (const [re, to] of ERR_TH) s = s.replace(re, to);
  return s;
}

/* ---------- บันทึก / สร้าง ---------- */
function scheduleSave() {
  $("#q-saved").textContent = "กำลังบันทึก…";
  clearTimeout(Q.saveTimer);
  Q.saveTimer = setTimeout(() => saveQuick(false), 600);
}

async function saveQuick(build) {
  if (!S.slug || !Q.data) return;
  Q.data.pack_name = $("#q-pack").value.trim();
  Q.data.mana = { enabled: $("#q-mana").checked, max: Number($("#q-mana-max").value) || 100, regen: 2 };
  const r = await post(`projects/${encodeURIComponent(S.slug)}/quick`, { quick: Q.data, build });
  $("#q-saved").textContent = "บันทึกแล้ว";
  const res = $("#q-result");
  if (!r.ok) {
    res.innerHTML = `<div class="box err"><h4>ยังสร้างไม่ได้ — แก้ตรงนี้ก่อน</h4><ul>${r.errors.map((x) =>
      `<li title="${esc(x)}">${esc(thaiError(x, r.map))}</li>`).join("")}</ul></div>`;
  } else if (!build && res.querySelector(".err")) {
    res.innerHTML = `<div class="box ok">✅ ตอนนี้ไม่มีอะไรผิดแล้ว — กด ⚡ สร้าง + ทดลอง ได้เลย</div>`;
  }
  if (build && r.built) {
    Q.result = { map: r.map, playtest: r.playtest };
    const dead = countDead(r.playtest);
    res.innerHTML = r.built.ok
      ? `<div class="box ok">✅ สร้างเสร็จ + ทดลองในเกมจำลองแล้ว (ไม่ใช้ AI) — ผล 🎮 อยู่ใต้แต่ละไอเทม${dead ? ` · <span class="lv-warn">${dead} อย่างไม่เกิดผล</span>` : ""}
         <br><button id="q-dl" class="primary small">⬇ ดาวน์โหลด .mcaddon</button> <button id="q-inst" class="small">🎮 นำเข้า Minecraft</button></div>`
      : `<div class="box err">สร้างแล้วแต่ตัวตรวจเจอปัญหา: ${esc(r.built.error || "ดูแท็บ สรุป / ผลตรวจ")}</div>`;
    $("#q-dl")?.addEventListener("click", () => (location.href = `/api/projects/${encodeURIComponent(S.slug)}/download`));
    $("#q-inst")?.addEventListener("click", () => post(`projects/${encodeURIComponent(S.slug)}/install`).then(() => toast("ส่งให้ Minecraft แล้ว")));
    renderQuick();
    refreshProject();
    if (window.parent !== window) window.parent.postMessage({ type: "v1-built", slug: S.slug }, location.origin);   // v2 รีเฟรชต้นไม้ไฟล์
  }
}

function countDead(pt) {
  if (!pt) return 0;
  let n = 0;
  const empty = (d) => d && !Object.keys(d).some((k) => RES_TH[k]);
  for (const d of Object.values(pt.items || {})) for (const t of Object.keys(Q.triggers)) if (empty(d[t])) n++;
  for (const d of [...Object.values(pt.skills || {}), ...Object.values(pt.events || {}), ...Object.values(pt.sets || {})]) if (empty(d)) n++;
  return n;
}

async function autoDraft(silent) {
  if (!S.slug) return;
  Q.data = await post(`projects/${encodeURIComponent(S.slug)}/autodraft`);
  Q.result = null;
  renderQuick();
  if (!silent) toast(`จัดไฟล์แล้ว: ${Q.data.items.length} ไอเทม`);
}

// เรียกจาก app.js ทุกครั้งที่โหลดโปรเจกต์ใหม่ / อัปไฟล์
async function quickOnProject(p, filesChanged) {
  await loadPresets();
  if (Q.slug !== p.slug) {
    Q.slug = p.slug;
    Q.data = p.quick || null;
    Q.result = p.quick_map && p.playtest ? { map: p.quick_map, playtest: p.playtest } : null;
    Q.openTl = new Set();
    $("#q-result").innerHTML = "";
  }
  if ((!Q.data || (filesChanged && Q.data._auto)) && p.files.length) return autoDraft(true);
  if (!Q.data) Q.data = { pack_name: p.name, items: [], _auto: true };
  if (!document.activeElement || !document.activeElement.closest?.("#tab-quick")) renderQuick();
}

(function bindQuick() {
  const tab = $("#tab-quick");
  tab.addEventListener("change", onInput);
  tab.addEventListener("input", (e) => { if (e.target.matches("input[type=text], input:not([type]), input.q-text, input.q-name")) onInput(e); });
  tab.addEventListener("click", onClick);
  $("#q-auto").onclick = async () => {
    if (Q.data && !Q.data._auto && !confirm("จัดใหม่จะทับที่แก้ไว้ในแบบฟอร์ม ตกลงไหม?")) return;
    autoDraft(false);
  };
  $("#q-add").onclick = () => {
    Q.data = Q.data || { items: [] };
    Q.data.items.push({ name: "ไอเทมใหม่", kind: S.project?.category === "wearable" ? "wearable" : "weapon", damage: 7, abilities: [], skills: [], buttons: [] });
    changed();
  };
  $("#q-lib").onclick = openLibrary;
  $("#q-pack").oninput = scheduleSave;
  $("#q-mana").onchange = scheduleSave;
  $("#q-mana-max").onchange = scheduleSave;
  $("#q-build").onclick = async () => {
    clearTimeout(Q.saveTimer);          // ตัวบันทึกอัตโนมัติที่ค้างอยู่ไม่ต้องรอแล้ว (สร้างก็บันทึกไปพร้อมกัน)
    $("#q-result").innerHTML = `<div class="box">⏳ กำลังสร้าง + ทดลองในเกมจำลอง…</div>`;
    try { await saveQuick(true); } catch (e) { $("#q-result").innerHTML = `<div class="box err">${esc(e.message)}</div>`; }
  };
})();
