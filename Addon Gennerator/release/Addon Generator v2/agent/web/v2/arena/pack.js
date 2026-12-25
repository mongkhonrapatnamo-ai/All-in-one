// อ่านแพ็กของโปรเจกต์จากเซิร์ฟเวอร์ (ไอเทม / ไอคอน / ชื่อ / เสียง / เอนทิตี้ / พาร์ติเคิล / โมเดล / อนิเมชัน) — สนามทดลองเอาไปวาดและตั้งค่าเกม
import { readGeometryFile, resolveInheritance } from "./models.js";

export const enc = encodeURIComponent;
export const fsUrl = (slug, path) => `/api/projects/${enc(slug)}/fs/${path.split("/").map(enc).join("/")}`;

export function jsonc(text) {
  text = String(text).replace(/^﻿/, "");
  try { return JSON.parse(text); } catch { }
  return JSON.parse(text.replace(/("(?:[^"\\]|\\.)*")|\/\/[^\n]*|\/\*[\s\S]*?\*\//g, (m, s) => s ?? "").replace(/,(\s*[}\]])/g, "$1"));
}

function parseLang(text) {
  const out = {};
  for (const ln of text.split(/\r?\n/)) {
    const m = ln.match(/^([^#=\s][^=]*)=(.*)$/);
    if (m) out[m[1].trim()] = m[2].replace(/\t+#.*$/, "").replace(/\s+##.*$/, "").trim();
  }
  return out;
}

const num = (v) => (typeof v === "number" ? v : typeof v === "string" && /^-?\d+(\.\d+)?$/.test(v.trim()) ? parseFloat(v) : null);
const SLOT = { "slot.armor.head": "Head", "slot.armor.chest": "Chest", "slot.armor.legs": "Legs", "slot.armor.feet": "Feet",
  "slot.weapon.offhand": "Offhand", "slot.armor.body": "Body" };

/** สีของพาร์ติเคิลในแพ็ก (ถ้าตั้งเป็นค่าคงที่) */
function tintOf(c) {
  const t = c?.["minecraft:particle_appearance_tinting"]?.color;
  if (Array.isArray(t) && t.length >= 3 && t.every((x) => typeof x === "number")) {
    const k = t.some((x) => x > 1) ? 1 : 255;
    return `rgb(${Math.round(t[0] * k)},${Math.round(t[1] * k)},${Math.round(t[2] * k)})`;
  }
  if (typeof t === "string" && /^#[0-9a-f]{6,8}$/i.test(t)) return "#" + t.slice(-6);
  return null;
}

export async function loadPack(slug) {
  const tree = await fetch(`/api/projects/${enc(slug)}/tree`).then((r) => {
    if (!r.ok) throw new Error(`ไม่พบโปรเจกต์ ${slug}`);
    return r.json();
  });
  const files = new Set((tree.files || []).filter((f) => !f.dir).map((f) => f.path));
  const problems = [];
  const text = async (p) => {
    const r = await fetch(fsUrl(slug, p));
    if (!r.ok) throw new Error(`${r.status}`);
    return r.text();
  };
  const tryJson = async (p) => {
    if (!files.has(p)) return null;
    try { return jsonc(await text(p)); } catch (e) { problems.push(`อ่าน ${p} ไม่ได้: ${e.message}`); return null; }
  };
  const list = (re) => [...files].filter((p) => re.test(p)).sort();

  const manifest = await tryJson("BP/manifest.json");
  const scriptMod = (manifest?.modules || []).find((m) => m.type === "script");

  let lang = {};
  for (const l of ["RP/texts/en_US.lang", "RP/texts/th_TH.lang"]) {          // ไทยทับอังกฤษ (ผู้ใช้เล่นภาษาไทย)
    if (files.has(l)) lang = { ...lang, ...parseLang(await text(l).catch(() => "")) };
  }

  const texUrl = (path) => {
    if (!path || typeof path !== "string") return null;
    const base = path.replace(/\\/g, "/").replace(/^\//, "").replace(/\.(png|tga|jpe?g)$/i, "");
    for (const ext of [".png", ".jpg", ".jpeg"]) if (files.has(`RP/${base}${ext}`)) return fsUrl(slug, `RP/${base}${ext}`);
    return null;
  };
  const itemTex = (await tryJson("RP/textures/item_texture.json"))?.texture_data || {};
  const iconUrl = (name) => {
    if (!name) return null;
    const d = itemTex[name]?.textures;
    const p = Array.isArray(d) ? (typeof d[0] === "string" ? d[0] : d[0]?.path) : d && typeof d === "object" ? d.path : d;
    return texUrl(p) || texUrl(name);
  };

  // ไอเทมแบบเก่า: ไอคอนอยู่ใน RP/items
  const legacyIcon = {};
  for (const p of list(/^RP\/items\/.+\.json$/i)) {
    const d = (await tryJson(p))?.["minecraft:item"];
    const id = d?.description?.identifier, ic = d?.components?.["minecraft:icon"];
    if (id && ic) legacyIcon[id] = typeof ic === "string" ? ic : ic.texture;
  }

  const items = new Map();
  for (const p of list(/^BP\/items\/.+\.json$/i)) {
    const doc = await tryJson(p);
    const d = doc?.["minecraft:item"];
    const id = d?.description?.identifier;
    if (!id) continue;
    const c = d.components || {};
    const ic = c["minecraft:icon"];
    const iconName = typeof ic === "string" ? ic : ic?.textures?.default ?? ic?.texture ?? legacyIcon[id];
    const dn = typeof c["minecraft:display_name"] === "object" ? c["minecraft:display_name"].value : c["minecraft:display_name"];
    const name = (dn && (lang[dn] ?? dn)) || lang[`item.${id}.name`] || lang[`item.${id}`] || id;
    const dmg = c["minecraft:damage"];
    const um = c["minecraft:use_modifiers"];
    const food = c["minecraft:food"];
    const custom = {};
    for (const [k, v] of Object.entries(c)) if (!k.startsWith("minecraft:")) custom[k] = v;
    for (const k of c["minecraft:custom_components"] || []) custom[k] ??= {};
    const cd = c["minecraft:cooldown"];
    const wear = c["minecraft:wearable"];
    const useSec = num(um?.use_duration) ?? (food ? 1.6 : 0);
    items.set(id, {
      id, name, file: p, icon: iconUrl(iconName), iconName,
      damage: num(typeof dmg === "object" ? dmg?.value : dmg),
      wear: SLOT[wear?.slot] || null, protection: num(wear?.protection) ?? 0,
      useMods: !!um, food: !!food, canAlwaysEat: !!food?.can_always_eat,
      useTicks: Math.min(2e6, Math.round(useSec * 20)), moveMod: num(um?.movement_modifier),
      custom, cooldown: cd ? { category: cd.category || id, ticks: Math.round((num(cd.duration) ?? 0) * 20) } : null,
      glint: !!c["minecraft:glint"], maxStack: num(typeof c["minecraft:max_stack_size"] === "object" ? c["minecraft:max_stack_size"].value : c["minecraft:max_stack_size"]) ?? 64,
      fv: String(doc.format_version || ""),
    });
  }

  const entities = new Map();
  for (const p of list(/^BP\/entities\/.+\.json$/i)) {
    const d = (await tryJson(p))?.["minecraft:entity"];
    const id = d?.description?.identifier;
    if (!id) continue;
    const c = d.components || {};
    const hp = c["minecraft:health"], cb = c["minecraft:collision_box"];
    const props = {};
    for (const [k, v] of Object.entries(d.description?.properties || {})) props[k] = v?.default ?? (v?.type === "bool" ? false : v?.type === "enum" ? v.values?.[0] : v?.range?.[0] ?? 0);
    entities.set(id, {
      id, name: lang[`entity.${id}.name`] || id,
      health: num(hp?.max) ?? num(hp?.value) ?? num(hp?.value?.range_max) ?? 20,
      width: num(cb?.width) ?? 0.6, height: num(cb?.height) ?? 1.8,
      families: c["minecraft:type_family"]?.family || [],
      scale: num(c["minecraft:scale"]?.value) ?? 1, props,
    });
  }

  // ---- โมเดล / อนิเมชัน / แอตแทชเอเบิล / client entity (RP) — อ่านพร้อมกันหลายไฟล์ ----
  const many = async (re, fn) => {
    const ps = list(re);
    const out = new Array(ps.length);
    let i = 0;
    await Promise.all(Array.from({ length: Math.min(8, ps.length) }, async () => {
      while (i < ps.length) { const k = i++; out[k] = [ps[k], await tryJson(ps[k])]; }
    }));
    for (const [p, doc] of out) if (doc && typeof doc === "object") fn(doc, p);
  };
  const geometries = new Map(), animations = new Map(), controllers = new Map(), renderControllers = new Map();
  const attachables = new Map(), clientEntities = new Map();
  await Promise.all([
    many(/^RP\/models\/.+\.json$/i, (doc, p) => { for (const g of readGeometryFile(doc)) { g.file = p; geometries.set(g.id, g); } }),
    many(/^RP\/animations\/.+\.json$/i, (doc) => { for (const [k, v] of Object.entries(doc.animations || {})) if (v && typeof v === "object") animations.set(k.toLowerCase(), v); }),
    many(/^RP\/animation_controllers\/.+\.json$/i, (doc) => { for (const [k, v] of Object.entries(doc.animation_controllers || {})) if (v && typeof v === "object") controllers.set(k.toLowerCase(), v); }),
    many(/^RP\/render_controllers\/.+\.json$/i, (doc) => { for (const [k, v] of Object.entries(doc.render_controllers || {})) if (v && typeof v === "object") renderControllers.set(k.toLowerCase(), v); }),
    many(/^RP\/(attachables|entity)\/.+\.json$/i, (doc, p) => {
      const a = doc["minecraft:attachable"]?.description, e = doc["minecraft:client_entity"]?.description;
      // แอตแทชเอเบิล: identifier ตรง ๆ หรือ "item": { "<ไอเทม>": "<เงื่อนไข>" }
      for (const [k, cond] of [[a?.identifier, null], ...Object.entries(a?.item && typeof a.item === "object" ? a.item : {})]) {
        if (!k) continue;
        if (!attachables.has(k)) attachables.set(k, []);
        attachables.get(k).push({ ...a, file: p, condition: cond });
      }
      if (e?.identifier) clientEntities.set(e.identifier, { ...e, file: p });
    }),
  ]);
  resolveInheritance(geometries);

  const sounds = new Map();
  const sd = await tryJson("RP/sounds/sound_definitions.json");
  const soundUrl = (name) => {
    for (const ext of [".ogg", ".wav", ".mp3"]) if (files.has(`RP/${name}${ext}`)) return fsUrl(slug, `RP/${name}${ext}`);
    return files.has(`RP/${name}`) ? fsUrl(slug, `RP/${name}`) : null;
  };
  for (const [k, v] of Object.entries(sd?.sound_definitions || sd || {})) {
    if (k === "format_version" || !v || typeof v !== "object") continue;
    const list2 = (v.sounds || []).map((s) => (typeof s === "string" ? { name: s } : s)).map((s) => ({ ...s, url: soundUrl(s.name) })).filter((s) => s.url);
    if (list2.length) sounds.set(k, list2);
  }

  const particles = new Map();
  for (const p of list(/^RP\/particles\/.+\.json$/i)) {
    const pe = (await tryJson(p))?.particle_effect;
    const id = pe?.description?.identifier;
    if (!id) continue;
    const c = pe.components || {};
    const size = c["minecraft:particle_appearance_billboard"]?.size;
    particles.set(id, {
      id, color: tintOf(c),
      count: num(c["minecraft:emitter_rate_instant"]?.num_particles),
      life: num(c["minecraft:particle_lifetime_expression"]?.max_lifetime),
      size: Array.isArray(size) ? num(size[0]) : null,
      speed: num(c["minecraft:particle_initial_speed"]),
      texture: texUrl(pe.description.basic_render_parameters?.texture),
      material: pe.description.basic_render_parameters?.material || "",
      raw: pe,
    });
  }

  return {
    slug, name: tree.pack_name || slug, entry: scriptMod?.entry || null, items, entities, sounds, particles, lang, problems, files, texUrl,
    geometries, animations, controllers, renderControllers, attachables, clientEntities,
  };
}
