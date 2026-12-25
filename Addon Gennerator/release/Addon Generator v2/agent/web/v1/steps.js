// 🧱 ตัวต่อพลัง — แก้ "steps" แบบบล็อก ไม่ต้องพิมพ์โค้ด (ใช้ $, esc, S จาก app.js · Q จาก quick.js)
// ทุกช่องผูกกับข้อมูลด้วย data-path (ตัวจัดการ input/click อยู่ใน quick.js) — ไฟล์นี้แค่วาด HTML
const ST = { actions: {}, points: {}, targets: {}, lists: {} };

const ST_GROUPS = [
  ["attack", "⚔️ โจมตี", ["damage", "dot", "fire", "lightning", "explosion"]],
  ["buff", "🧪 บัฟ / ฮีล", ["effect", "heal", "shield"]],
  ["move", "💨 เคลื่อนที่", ["dash", "blink", "knockback", "pull", "launch"]],
  ["shoot", "🎯 ยิง / พื้นที่", ["projectile", "beam", "aoe"]],
  ["fx", "✨ ภาพ / เสียง / จอ", ["particle", "sound", "shake", "fog", "title", "actionbar", "message", "animation"]],
  ["time", "⏱ เวลา / เงื่อนไข", ["delay", "repeat", "sequence", "cooldown", "chance", "if"]],
  ["count", "🔢 ตัวนับ / มานา", ["counter", "mana"]],
  ["spawn", "🐺 เรียก / วาง / ให้", ["summon", "place_blocks", "give_item"]],
  ["sys", "👗 ระบบ", ["wardrobe_set", "open_wardrobe", "use_durability", "command"]],
];
const ST_GROUP_OF = Object.fromEntries(ST_GROUPS.flatMap(([g, , list]) => list.map((a) => [a, g])));

const ACT_TH = {
  damage: "ทำดาเมจ", dot: "ดาเมจต่อเนื่อง", fire: "จุดไฟเผา", lightning: "ฟ้าผ่า", explosion: "ระเบิด",
  effect: "ใส่เอฟเฟกต์", heal: "ฮีลเลือด", shield: "โล่ดูดซับ",
  dash: "พุ่งไปข้างหน้า", blink: "วาร์ปไปข้างหน้า", knockback: "ผลักกระเด็น", pull: "ดูดเข้าหา", launch: "ดีดลอยขึ้นฟ้า",
  projectile: "ยิงลูกพลัง", beam: "ลำแสง", aoe: "ทำกับทุกตัวในวง",
  particle: "พาร์ติเคิล", sound: "เสียง", shake: "จอสั่น", fog: "หมอกทับจอ", title: "ข้อความกลางจอ",
  actionbar: "ข้อความเหนือแถบไอเทม", message: "ข้อความในแชท", animation: "เล่นท่า (อนิเมชัน)",
  delay: "รอ แล้วค่อยทำ", repeat: "ทำซ้ำหลายรอบ", sequence: "ทำทีละขั้น (เว้นช่วง)", cooldown: "คูลดาวน์ในบล็อก",
  chance: "สุ่มโอกาส %", if: "ถ้า… ถึงจะทำ",
  counter: "ตัวนับ / คอมโบ", mana: "เพิ่ม/ลดมานา",
  summon: "เรียกมอน", place_blocks: "วางบล็อกชั่วคราว", give_item: "ให้ไอเทม",
  wardrobe_set: "เปลี่ยนชุด (แปลงร่าง)", open_wardrobe: "เปิดตู้เสื้อผ้า", use_durability: "ลดความทนทานไอเทม", command: "คำสั่ง /",
};

const FIELD_TH = {
  amount: "จำนวน", target: "ใส่ใคร", cause: "ชนิดดาเมจ", radius: "รัศมี (บล็อก)", center: "จุดกลางวง", range: "ระยะเล็ง",
  hit_players: "โดนผู้เล่นด้วย", effect: "เอฟเฟกต์", seconds: "นานกี่วิ", level: "ระดับ", particles: "โชว์ฟองยา",
  damage_per_second: "ดาเมจ/วิ", strength: "แรง", up: "แรงขึ้นฟ้า", from: "ผลักออกจาก", to: "ไปที่", distance: "ระยะ (บล็อก)",
  at: "ที่ไหน", power: "แรงระเบิด", break_blocks: "พังบล็อก", speed: "ความเร็ว", pierce: "ทะลุหลายตัว",
  steer: "เลี้ยวตามสายตา (0-1)", gravity: "ตกลง (0-0.2)", trail: "หางพาร์ติเคิล", particle: "พาร์ติเคิล", limit: "สูงสุดกี่ตัว",
  id: "ชื่อ", pattern: "รูปทรง", points: "จำนวนจุด", volume: "ดัง", pitch: "แหลม", times: "กี่ครั้ง", interval: "ทุกกี่วิ",
  ticks: "รอกี่วิ", percent: "โอกาส %", intensity: "ความแรง", text: "ข้อความ", subtitle: "บรรทัดล่าง", entity: "มอน / เอนทิตี้",
  count: "จำนวน", name: "ชื่อ", blend_out: "ค่อย ๆ หยุด (วิ)", command: "คำสั่ง", block: "บล็อก", shape: "รูปทรง", menu: "เมนู",
  while_holding: "หยุดถ้าเปลี่ยนของในมือ", check: "เงื่อนไข", who: "เช็คใคร", value: "ค่า", counter: "ชื่อตัวนับ",
  op: "ทำอะไร", reset_after: "ไม่ขยับกี่วิแล้วรีเซ็ต", show: "โชว์บนจอ", item: "ไอเทม", category: "หมวดในตู้",
  option: "แบบที่ (0 = ถอด)", gap: "ห่างกันขั้นละ (วิ)",
};
const FIELD_TH_ACT = {
  "damage.amount": "ดาเมจ", "heal.amount": "เลือด (2 = 1 หัวใจ)", "shield.amount": "เลือดโล่", "mana.amount": "มานา (+ เพิ่ม / − ลด)",
  "counter.value": "ค่า", "sound.id": "เสียง", "particle.id": "พาร์ติเคิล", "fog.id": "หมอก", "animation.name": "ท่า",
  "counter.name": "ชื่อตัวนับ", "summon.name": "ชื่อบนหัว", "summon.seconds": "อยู่กี่วิแล้วหาย", "place_blocks.seconds": "อยู่กี่วิแล้วคืน",
  "fire.seconds": "ไหม้กี่วิ", "knockback.from": "ผลักออกจาก", "explosion.fire": "มีไฟ",
};
const STEPS_TH = {
  "projectile.on_hit": "🎯 เมื่อลูกโดนตัว (ตัวที่โดน = เป้าหมาย)", "projectile.on_end": "💥 เมื่อลูกจบ (ชนบล็อก / สุดระยะ)",
  "beam.on_each": "🎯 กับทุกตัวที่ลำแสงโดน", "aoe.on_each": "🎯 กับแต่ละตัวในวง", "repeat.steps": "🔁 แต่ละรอบทำ",
  "delay.steps": "⏱ ครบเวลาแล้วทำ", "chance.steps": "🎲 ถ้าสุ่มติดทำ", "if.steps": "✅ ถ้าใช่ ทำ", "if.else": "❌ ถ้าไม่ใช่ ทำ",
  "cooldown.steps": "⏳ ทำ (ไม่บ่อยกว่าที่ตั้ง)", "sequence.steps": "🪜 ทำทีละขั้นตามลำดับ",
};
// ช่องเวลาที่เก็บเป็น tick (20 = 1 วิ) แต่ให้คนกรอกเป็นวินาที
const TICK_FIELDS = { "delay.ticks": 20, "repeat.interval": 20 };
const ENUM_TH = {
  cause: { entityAttack: "โจมตีปกติ", magic: "เวทมนตร์", fire: "ไฟ", lightning: "สายฟ้า", freezing: "น้ำแข็ง", projectile: "ลูกยิง",
    sonicBoom: "โซนิคบูม", thorns: "หนาม", wither: "เหี่ยวเฉา" },
  pattern: { point: "จุดเดียว", ring: "วงแหวน", line: "เส้นตรง", sphere: "ทรงกลม", spiral: "เกลียว" },
  shape: { wall: "กำแพง", ring: "วงล้อม", floor: "พื้น", cage: "กรง" },
  op: { add: "บวกเพิ่ม", set: "ตั้งค่าเป็น" },
  who: { self: "ตัวเอง", target: "ตัวที่โดน" },
  check: { sneaking: "กำลังย่อ", sprinting: "กำลังวิ่ง", on_ground: "ยืนบนพื้น", in_air: "ลอยกลางอากาศ", in_water: "อยู่ในน้ำ",
    day: "กลางวัน", night: "กลางคืน", hp_below: "เลือดต่ำกว่า %", hp_above: "เลือดมากกว่า %", has_effect: "มีเอฟเฟกต์",
    is_type: "เป็นมอนชนิด", is_player: "เป็นผู้เล่น", counter_at_least: "ตัวนับถึง", mana_at_least: "มานามีอย่างน้อย" },
};
const TARGET_TH = { self: "ตัวเอง", target: "ตัวที่โดน", look: "ตัวที่เล็ง", enemies: "ศัตรูรอบ ๆ", allies: "เพื่อนรอบ ๆ (รวมตัวเอง)" };
const POINT_TH = { self: "ตัวเอง", eyes: "ระดับสายตา", origin: "จุดที่เริ่มร่าย", target: "ตัวที่โดน", pos: "จุดที่เกิดเหตุ", look: "จุดที่เล็ง", front: "ข้างหน้า" };
const EFFECT_TH = {
  speed: "วิ่งเร็ว", slowness: "ช้าลง", haste: "ขุดเร็ว", mining_fatigue: "ขุดช้า", strength: "พลังโจมตี", instant_health: "ฮีลทันที",
  instant_damage: "ดาเมจทันที", jump_boost: "กระโดดสูง", nausea: "มึนงง", regeneration: "ฟื้นเลือด", resistance: "ทนดาเมจ",
  fire_resistance: "กันไฟ", water_breathing: "หายใจใต้น้ำ", invisibility: "ล่องหน", blindness: "ตาบอด", night_vision: "มองในที่มืด",
  hunger: "หิว", weakness: "อ่อนแอ", poison: "พิษ", wither: "เหี่ยวเฉา", health_boost: "เลือดสูงสุดเพิ่ม", absorption: "โล่ดูดซับ",
  saturation: "อิ่ม", levitation: "ลอยขึ้น", fatal_poison: "พิษถึงตาย", conduit_power: "พลังคอนดูอิท", slow_falling: "ตกช้า",
  bad_omen: "ลางร้าย", village_hero: "ฮีโร่หมู่บ้าน", darkness: "มืดมิด", trial_omen: "ลางทดสอบ", wind_charged: "ลมอัด",
  weaving: "ใยแมงมุม", oozing: "เมือก", infested: "ตัวอ่อน", raid_omen: "ลางบุก",
};
// ค่าเริ่มของช่องที่ต้องกรอก ตอนเพิ่มบล็อกใหม่
const ST_DEFAULTS = {
  damage: { amount: 4 }, heal: { amount: 4 }, shield: { amount: 8 }, dot: { damage_per_second: 1 }, effect: { effect: "speed", seconds: 5 },
  particle: { id: "minecraft:basic_flame_particle" }, sound: { id: "random.orb" }, repeat: { times: 3, interval: 10 }, delay: { ticks: 20 },
  chance: { percent: 50 }, title: { text: "ข้อความ" }, actionbar: { text: "ข้อความ" }, message: { text: "ข้อความ" },
  summon: { entity: "minecraft:wolf" }, place_blocks: { block: "minecraft:packed_ice" }, fog: { id: "minecraft:fog_hell" },
  animation: { name: "" }, command: { command: "say สวัสดี" }, if: { check: "sneaking" }, counter: { name: "combo" },
  mana: { amount: -10 }, give_item: { item: "minecraft:apple" }, cooldown: { seconds: 3 }, projectile: { on_hit: [] },
};

async function loadCatalog() {
  if (ST.loaded) return;
  const c = await api("catalog");
  ST.actions = c.actions.actions;
  ST.points = c.actions.points;
  ST.targets = c.actions.targets;
  ST.lists = c;
  const dl = (id, list) => {
    let el = document.getElementById(id);
    if (!el) { el = document.createElement("datalist"); el.id = id; document.body.appendChild(el); }
    el.innerHTML = list.map((v) => `<option value="${esc(v)}">`).join("");
  };
  dl("dl-entities", c.entities);
  dl("dl-blocks", c.blocks);
  dl("dl-items", c.items);
  dl("dl-fogs", c.fogs);
  ST.loaded = true;
}

/** รายชื่อที่ต้องรวมของในแพ็กด้วย (อัปเดตทุกครั้งที่วาด เพราะไฟล์ที่โยนเปลี่ยนได้) */
function stRefreshProjectLists() {
  const custom = S.project?.custom || {};
  const set = (id, list) => {
    let el = document.getElementById(id);
    if (!el) { el = document.createElement("datalist"); el.id = id; document.body.appendChild(el); }
    const html = list.map((v) => `<option value="${esc(v)}">`).join("");
    if (el._html !== html) { el.innerHTML = html; el._html = html; }
  };
  const packAnims = (S.project?.files || []).flatMap((f) => (f.info?.animations || []).map((a) => a.name));
  set("dl-anims", [...new Set([...packAnims, ...(custom.animations || []), ...(ST.lists.animations || [])])]);
  set("dl-sounds-all", [...new Set([...(custom.sounds || []), ...(ST.lists.popular_sounds || []), ...(ST.lists.sounds || [])])]);
  const ns = S.project?.spec?.namespace || "mb";
  const packItems = (Q.result?.map?.items || []).map((id) => `${ns}:${id}`);
  set("dl-items", [...packItems, ...(ST.lists.items || [])]);
}

function stCustomParticles() {
  return [...(S.project?.custom?.particles || [])];
}

/* ------------------------------------------------------------------ */
function stLabel(act, fname, s) {
  if (act === "if" && fname === "value") {
    return { hp_below: "เลือดต่ำกว่า (%)", hp_above: "เลือดมากกว่า (%)", counter_at_least: "อย่างน้อย", mana_at_least: "อย่างน้อย" }[s.check] || "ค่า";
  }
  return FIELD_TH_ACT[`${act}.${fname}`] || FIELD_TH[fname] || fname;
}

function stVisible(act, fname, s) {
  const A = ST.actions[act]?.fields || {};
  const tgt = s.target ?? A.target?.default;
  const pts = ["at", "center", "to", "from"].filter((k) => A[k]).map((k) => s[k] ?? A[k].default);
  if (act === "if") {
    const c = s.check;
    if (fname === "value") return ["hp_below", "hp_above", "counter_at_least", "mana_at_least"].includes(c);
    if (fname === "effect") return c === "has_effect";
    if (fname === "entity") return c === "is_type";
    if (fname === "counter") return c === "counter_at_least";
    if (fname === "who") return !["day", "night", "counter_at_least", "mana_at_least"].includes(c);
    return true;
  }
  if (act === "particle") {
    const pat = s.pattern ?? "point";
    if (fname === "radius" || fname === "points") return ["ring", "sphere", "spiral"].includes(pat);
    if (fname === "to") return pat === "line";
    if (fname === "range") return (s.at ?? "self") === "look" || (pat === "line" && (s.to ?? "look") === "look");
    return true;
  }
  if (A.target && (fname === "radius" || fname === "center")) return ["enemies", "allies"].includes(tgt);
  if (A.target && fname === "hit_players") return ["enemies", "look"].includes(tgt);
  if (fname === "range" && (A.target || pts.length)) return tgt === "look" || pts.includes("look");
  if (fname === "distance" && pts.length) return pts.includes("front");
  return true;
}

// ช่องที่เปลี่ยนแล้วช่องอื่นโผล่/หาย → วาดใหม่
const ST_RERENDER = new Set(["target", "at", "center", "to", "from", "pattern", "check"]);

function stOpt(list, cur, labels = {}, empty) {
  const vals = [...list];
  if (cur && !vals.includes(cur)) vals.unshift(cur);
  return (empty !== undefined ? `<option value="">${esc(empty)}</option>` : "") +
    vals.map((v) => `<option value="${esc(v)}" ${v === cur ? "selected" : ""}>${esc(labels[v] ? `${labels[v]}` : v)}${list.includes(v) ? "" : " ⚠"}</option>`).join("");
}

function stField(act, fname, f, s, P, ht) {
  const v = s[fname];
  const d = f.default;
  const label = esc(stLabel(act, fname, s));
  const path = `${P}.${fname}`;
  const rr = ST_RERENDER.has(fname) ? ` data-rerender="1"` : "";
  switch (f.type) {
    case "number": case "int": {
      const scale = TICK_FIELDS[`${act}.${fname}`];
      const shown = v === undefined || v === null || v === "" ? "" : scale ? +(v / scale).toFixed(2) : v;
      const ph = d === undefined ? "" : scale ? d / scale : d;
      const unit = scale ? " (วิ)" : "";
      return `<label>${label}${unit}<input type="number" step="any" data-path="${path}"${scale ? ` data-scale="${scale}" data-int="1"` : f.type === "int" ? ` data-int="1"` : ""} value="${esc(shown)}" placeholder="${esc(ph)}"></label>`;
    }
    case "bool":
      return `<label class="st-chk"><input type="checkbox" data-path="${path}" ${(v ?? d) ? "checked" : ""}> ${label}</label>`;
    case "enum":
      return `<label>${label}<select data-path="${path}"${rr}>${stOpt(f.enum, v ?? d, ENUM_TH[fname] || {})}</select></label>`;
    case "target": {
      const list = Object.keys(ST.targets).filter((t) => ht || t !== "target");
      return `<label>${label}<select data-path="${path}"${rr}>${stOpt(list, v ?? (d === "target" && !ht ? "look" : d), TARGET_TH)}</select></label>`;
    }
    case "point": {
      const list = Object.keys(ST.points).filter((t) => ht || t !== "target");
      return `<label>${label}<select data-path="${path}"${rr}>${stOpt(list, v ?? d, POINT_TH)}</select></label>`;
    }
    case "effect":
      return `<label>${label}<select data-path="${path}">${stOpt(ST.lists.actions.effects, v, EFFECT_TH, "— เลือก —")}</select></label>`;
    case "particle": {
      const list = [...stCustomParticles(), ...(ST.lists.popular_particles || []), ...(ST.lists.particles || [])];
      return `<label>${label}<select data-path="${path}">${stOpt([...new Set(list)], v, {}, f.required ? "— เลือก —" : "— ไม่มี —")}</select></label>`;
    }
    case "sound": return `<label>${label}<input class="st-wide" list="dl-sounds-all" data-path="${path}" value="${esc(v ?? "")}" placeholder="เช่น random.orb"></label>`;
    case "animation": return `<label>${label}<input class="st-wide" list="dl-anims" data-path="${path}" value="${esc(v ?? "")}" placeholder="animation.xxx"></label>`;
    case "entity": return `<label>${label}<input class="st-wide" list="dl-entities" data-path="${path}" value="${esc(v ?? "")}" placeholder="minecraft:wolf"></label>`;
    case "block": return `<label>${label}<input class="st-wide" list="dl-blocks" data-path="${path}" value="${esc(v ?? "")}" placeholder="minecraft:glass"></label>`;
    case "item": return `<label>${label}<input class="st-wide" list="dl-items" data-path="${path}" value="${esc(v ?? "")}" placeholder="minecraft:apple"></label>`;
    case "wardrobe": {
      const cats = (Q.data?.wardrobe?.categories || []);
      return `<label>${label}<select data-path="${path}">${stOpt(cats.map((c) => c.id), v, Object.fromEntries(cats.map((c) => [c.id, c.name])), cats.length ? "— เลือก —" : "— ยังไม่มีตู้เสื้อผ้า —")}</select></label>`;
    }
    case "text": case "command":
      return `<label>${label}<input class="st-wide" data-path="${path}" value="${esc(v ?? "")}" placeholder="${esc(d ?? "")}"></label>`;
    default:
      return "";
  }
}

function stActionSelect(s, P, ht) {
  let h = `<select class="st-do" data-path="${P}.do" data-stepdo="1" data-ht="${ht ? 1 : 0}"><option value="">— เลือกคำสั่ง —</option>`;
  for (const [, g, list] of ST_GROUPS) {
    h += `<optgroup label="${esc(g)}">` + list.filter((a) => ST.actions[a]).map((a) =>
      `<option value="${a}" ${a === s.do ? "selected" : ""}>${esc(ACT_TH[a] || a)}</option>`).join("") + `</optgroup>`;
  }
  return h + `</select>`;
}

function stSummary(s) {
  const A = ST.actions[s.do];
  if (!A) return "";
  const who = s.target ? TARGET_TH[s.target] || s.target : "";
  const sec = (x) => `${+Number(x).toFixed(2)} วิ`;
  switch (s.do) {
    case "damage": return `${s.amount ?? ""} → ${who || "ตัวที่โดน"}`;
    case "heal": case "shield": return `${s.amount ?? ""} → ${who || "ตัวเอง"}`;
    case "effect": return `${EFFECT_TH[s.effect] || s.effect || ""} ${s.seconds ?? 5} วิ → ${who || "ตัวเอง"}`;
    case "particle": return `${String(s.id || "").replace("minecraft:", "")} (${ENUM_TH.pattern[s.pattern || "point"]})`;
    case "sound": return s.id || "";
    case "repeat": return `${s.times ?? 1} ครั้ง ทุก ${sec((s.interval ?? 10) / 20)} (${(s.steps || []).length} ขั้น)`;
    case "delay": return `${sec((s.ticks ?? 20) / 20)} (${(s.steps || []).length} ขั้น)`;
    case "sequence": return `ห่าง ${sec(s.gap ?? 0.5)} (${(s.steps || []).length} ขั้น)`;
    case "cooldown": return `ทุก ${sec(s.seconds ?? 1)}`;
    case "chance": return `${s.percent ?? 50}%`;
    case "if": return `${ENUM_TH.check[s.check] || s.check || ""}${s.value !== undefined ? " " + s.value : ""}`;
    case "counter": return `${s.name || ""} ${s.op === "set" ? "=" : "+"} ${s.value ?? 1}`;
    case "projectile": return `ความเร็ว ${s.speed ?? 1.2} ระยะ ${s.range ?? 16}${s.pierce ? " ทะลุ" : ""}`;
    case "summon": return `${String(s.entity || "").replace("minecraft:", "")} ×${s.count ?? 1}`;
    case "give_item": return `${String(s.item || "").replace("minecraft:", "")} ×${s.count ?? 1}`;
    default: return who;
  }
}

/** เวลาโดยประมาณของชุดคำสั่ง (วินาที) — ไว้โชว์ว่าพลังนี้กินเวลานานแค่ไหน */
function stDuration(steps) {
  let max = 0;
  for (const s of steps || []) {
    let t = 0;
    switch (s.do) {
      case "delay": t = (s.ticks ?? 20) / 20 + stDuration(s.steps); break;
      case "repeat": t = ((s.times ?? 1) - 1) * (s.interval ?? 10) / 20 + stDuration(s.steps); break;
      case "sequence": t = (s.steps || []).reduce((m, x, i) => Math.max(m, i * (s.gap ?? 0.5) + stDuration([x])), 0); break;
      case "if": t = Math.max(stDuration(s.steps), stDuration(s.else)); break;
      case "chance": case "cooldown": t = stDuration(s.steps); break;
      case "projectile": t = (s.range ?? 16) / Math.max(0.2, s.speed ?? 1.2) / 20 + Math.max(stDuration(s.on_hit), stDuration(s.on_end)); break;
      case "effect": case "dot": case "fire": case "shield": t = s.seconds ?? 5; break;
      case "place_blocks": t = s.seconds ?? 6; break;
      default: t = 0;
    }
    max = Math.max(max, t);
  }
  return max;
}

function stBlock(s, P, ht, idx, count) {
  const A = ST.actions[s.do];
  const g = ST_GROUP_OF[s.do] || "none";
  const open = !s._c;
  let h = `<div class="st" data-g="${g}"><div class="st-head">
    <button class="ghost st-fold" data-fold="${P}" title="${open ? "ย่อ" : "ขยาย"}">${open ? "▾" : "▸"}</button>
    ${stActionSelect(s, P, ht)}<span class="st-sum">${esc(stSummary(s))}</span>
    <span class="st-tools"><button class="ghost" data-move="${P}" data-dir="-1" ${idx === 0 ? "disabled" : ""} title="เลื่อนขึ้น">↑</button><button class="ghost" data-move="${P}" data-dir="1" ${idx === count - 1 ? "disabled" : ""} title="เลื่อนลง">↓</button><button class="ghost" data-dup="${P}" title="ทำซ้ำบล็อกนี้">⧉</button><button class="ghost danger" data-del="${P}" title="ลบ">✕</button></span></div>`;
  if (A && open) {
    const fields = Object.entries(A.fields);
    const simple = fields.filter(([k, f]) => f.type !== "steps" && f.type !== "menu" && stVisible(s.do, k, s))
      .map(([k, f]) => stField(s.do, k, f, s, P, ht)).join("");
    if (simple) h += `<div class="st-fields">${simple}</div>`;
    if (A.th && !simple && !fields.some(([, f]) => f.type === "steps")) h += `<div class="muted small">${esc(A.th)}</div>`;
    for (const [k, f] of fields) {
      if (f.type !== "steps") continue;
      const innerHt = ht || (["projectile", "aoe", "beam"].includes(s.do) && ["on_hit", "on_each"].includes(k));
      h += `<div class="st-nest"><div class="st-nest-title">${esc(STEPS_TH[`${s.do}.${k}`] || k)}</div>${stList(s[k] || [], `${P}.${k}`, innerHt)}</div>`;
    }
  }
  return h + `</div>`;
}

function stList(steps, P, ht) {
  const n = steps.length;
  return `<div class="st-list">${steps.map((s, i) => stBlock(s, `${P}.${i}`, ht, i, n)).join("")}
    <button class="ghost small st-add" data-addstep="${P}" data-ht="${ht ? 1 : 0}">＋ เพิ่มขั้น</button></div>`;
}

/** บล็อกใหม่ของคำสั่ง act พร้อมค่าเริ่มที่ใช้ได้เลย */
function stNew(act, ht) {
  const A = ST.actions[act];
  if (!A) return { do: "" };
  const s = { do: act, ...(JSON.parse(JSON.stringify(ST_DEFAULTS[act] || {}))) };
  for (const [k, f] of Object.entries(A.fields)) {
    if (f.type === "steps" && f.required && !s[k]) s[k] = [];
  }
  if (A.fields.target) {
    const d = A.fields.target.default;
    s.target = d === "target" && !ht ? "look" : d;
  }
  if (act === "fog" && ST.lists.fogs?.length && !ST.lists.fogs.includes(s.id)) s.id = ST.lists.fogs[0];
  if (act === "wardrobe_set") s.category = Q.data?.wardrobe?.categories?.[0]?.id || "";
  return s;
}

/** ความสามารถสำเร็จรูป + ค่าที่ปรับ → steps (แบบเดียวกับ quick.expand ฝั่ง Python) — ใช้ตอนกด "แก้ละเอียด" */
function stExpand(presetId, params) {
  const p = Q.presets?.[presetId];
  if (!p) return [];
  const vals = {};
  for (const [k, d] of Object.entries(p.params)) {
    let v = params?.[k];
    if (v === undefined || v === null || v === "") v = d.default;
    if ((d.type === "number" || d.type === "int") && v !== "" && !isNaN(v)) {
      v = Math.max(d.min ?? -Infinity, Math.min(d.max ?? Infinity, Number(v)));
      if (d.type === "int") v = Math.round(v);
    }
    vals[k] = v;
  }
  const sub = (x) => {
    if (typeof x === "string" && x.startsWith("$") && x.slice(1) in vals) return vals[x.slice(1)];
    if (Array.isArray(x)) return x.map(sub);
    if (x && typeof x === "object") return Object.fromEntries(Object.entries(x).map(([k, v]) => [k, sub(v)]));
    return x;
  };
  return sub(JSON.parse(JSON.stringify(p.steps)));
}

/* ---------- ผลทดลองในเกมจำลอง + ไทม์ไลน์ ---------- */
const TL_ICON = { damage: "💥", heal: "💚", effect: "🧪", particle: "✨", sound: "🔊", spawn: "🐺", push: "💨", teleport: "🌀",
  explosion: "💣", fire: "🔥", animation: "🕺", command: "⌨", block: "🧱", title: "🔤", message: "💬", property: "👗", give: "🎁",
  drop: "🎁", kill: "☠", actionbar: "📝", durability: "🔧" };
const RES_TH = { damage_total: ["💥", "ดาเมจ"], heals: ["💚", "ฮีล"], effects: ["🧪", "เอฟเฟกต์"], particles: ["✨", "พาร์ติเคิล"],
  sounds: ["🔊", "เสียง"], knockback: ["💨", "ผลัก"], impulse: ["💨", "ดีด"], teleports: ["🌀", "วาร์ป"], spawnEntity: ["🐺", "เสก"],
  explosions: ["💣", "ระเบิด"], fire: ["🔥", "ติดไฟ"], animations: ["🕺", "ท่า"], commands: ["⌨", "คำสั่ง"], blocks_set: ["🧱", "บล็อก"],
  titles: ["🔤", "ข้อความ"], forms: ["📜", "เมนู"], messages: ["💬", "แชท"], properties_set: ["👗", "เปลี่ยนชุด"], items_given: ["🎁", "ไอเทม"],
  durability_used: ["🔧", "ความทนทาน −"] };

function tlRows(rows) {
  const by = new Map();
  for (const r of rows || []) {
    if (!by.has(r.t)) by.set(r.t, []);
    by.get(r.t).push(r);
  }
  const out = [];
  for (const [t, list] of by) {
    const bits = list.map((r) => {
      const ic = TL_ICON[r.k] || "•";
      if (r.k === "damage") return `${ic} ${esc(r.d)} −${r.n}`;
      if (r.k === "heal") return `${ic} ${esc(r.d)} +${r.n}`;
      if (r.k === "actionbar" || r.k === "title" || r.k === "message") return `${ic} “${esc(r.d)}”`;
      return `${ic} ${esc(r.d)}${r.n > 1 ? ` ×${r.n}` : ""}`;
    });
    out.push(`<div class="tl-row"><span class="tl-t">${(t / 20).toFixed(2)} วิ</span><span>${bits.join(" · ")}</span></div>`);
  }
  return out.join("") || `<div class="muted">ไม่มีเหตุการณ์</div>`;
}

/** ชิปผลทดลองของตัวเริ่มหนึ่งอย่าง (d = ผลรวม, key = ชื่อไทม์ไลน์, powers = ความสามารถที่อยู่ในตัวเริ่มนี้ ไว้บอกเหตุผล) */
function resultChip(d, key, label, powers = []) {
  if (!d) return "";
  const rows = Q.result?.playtest?.timeline?.[key] || [];
  const bits = Object.entries(d).filter(([k]) => RES_TH[k]).map(([k, v]) => `${RES_TH[k][0]} ${RES_TH[k][1]} ${v}`);
  if (d.damage_calls && d.damage_total) bits[0] = `💥 ดาเมจ ${d.damage_total} (${d.damage_calls} ครั้ง)`;
  const real = rows.filter((r) => r.k !== "actionbar");    // แถบข้อความ (คูลดาวน์/ชาร์จ) อัปเดตเองไปเรื่อย ๆ ไม่นับเป็นเวลาของพลัง
  const last = real.length ? real[real.length - 1].t / 20 : 0;
  const only = rows.length && !bits.length;
  const cond = powers.some((p) => /"do":"(if|chance)"/.test(JSON.stringify(p?.steps || (p?.preset && stExpand(p.preset, p.params)) || [])));
  const txt = bits.length ? bits.join(" · ") : only ? "มีแค่ข้อความบนจอ"
    : cond ? "⚠ ไม่เกิดอะไรตอนทดลอง — อาจเพราะเงื่อนไข \"ถ้า…\" / สุ่ม ไม่ผ่านในฉากทดลอง (เลือด 50% ยืนบนพื้น กลางวัน)"
    : "⚠ ไม่เกิดอะไรในเกมจำลอง";
  const open = Q.openTl?.has(key);
  return `<div class="q-res ${bits.length || only ? "" : "bad"}"><span class="q-res-l">🎮 ${esc(label)}</span> ${txt}${d.hits ? ` <span class="muted">(ตี ${d.hits} ที)</span>` : ""}
    ${last ? `<span class="muted">· ใช้เวลา ~${last.toFixed(1)} วิ</span>` : ""}
    ${rows.length ? `<button class="ghost small" data-tl="${esc(key)}">${open ? "ซ่อน" : "ดู"}ไทม์ไลน์</button>` : ""}
    ${open ? `<div class="tl">${tlRows(rows)}</div>` : ""}${d.errors ? `<div class="lv-error">${d.errors.map(esc).join("<br>")}</div>` : ""}</div>`;
}
