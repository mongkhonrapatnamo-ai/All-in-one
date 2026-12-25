// เทมเพลตไฟล์ใหม่ (รูปแบบเดียวกับที่ใช้ได้จริงในเกม / ตัวสร้างของโปรแกรม) — แยกหมวด BP / RP
// แต่ละอัน: pack = BP | RP | both · folder = โฟลเดอร์ค่าเริ่ม · file(n, ns) = ชื่อไฟล์ · fixed = ไฟล์ชื่อตายตัว (ไม่ต้องตั้งชื่อ)
//   เนื้อไฟล์: make(n, ns) → JSON | text(n, ns) → ข้อความ | png: [กว้าง, สูง] → รูปว่าง (ตารางหมากรุก ไว้วาดทับ)
//   needs(n, ns) = ส่วนที่ต้องใช้คู่กัน — ที่ยังไม่มีจะถูกติ๊กให้สร้างด้วย (ไล่ต่อเป็นทอด ๆ เช่น เอนทิตี้ → หน้าตา → โมเดล + รูป)
//     { tpl, name } = เทมเพลตอื่น · { atlas, key, texture } = เพิ่มใน item/terrain_texture.json · { png, size } = รูปว่าง
//     { lang, value } = ชื่อที่แสดงในเกม (.lang) · { languages } = languages.json · { script } = ให้สคริปต์หลักโหลดไฟล์นี้
const TEMPLATE_GROUPS = [
  { id: "both", th: "ทั้งแพ็ก" },
  { id: "BP", th: "Behavior pack — ระบบ / พฤติกรรม / ข้อมูล" },
  { id: "RP", th: "Resource pack — หน้าตา / รูป / โมเดล / ข้อความ" },
];
const tplTitle = (n) => n.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

const TEMPLATES = [
  // ---------------- ทั้งแพ็ก ----------------
  // manifest ทำที่เซิร์ฟเวอร์ (uuid ใหม่ + ผูก BP↔RP + รูปแบบ Moonveil) → newManifest() ใน explorer.js
  { id: "manifest", pack: "both", th: "manifest (หัวแพ็ก BP + RP)", icon: "📦", folder: "BP", special: true },

  // ---------------- BP ----------------
  { id: "item", pack: "BP", th: "ไอเทม", icon: "⚔️", folder: "BP/items", file: (n) => `${n}.json`, pairs: "รูปไอคอน + item_texture.json (RP)",
    make: (n, ns) => ({
      format_version: "1.21.120",
      "minecraft:item": {
        description: { identifier: `${ns}:${n}`, menu_category: { category: "equipment", group: "minecraft:itemGroup.name.sword" } },
        components: {
          "minecraft:icon": `${ns}_${n}`, "minecraft:display_name": { value: tplTitle(n) }, "minecraft:max_stack_size": 1,
          "minecraft:hand_equipped": true, "minecraft:damage": { value: 7 }, "minecraft:allow_off_hand": true,
          "minecraft:can_destroy_in_creative": false,
        },
      },
    }),
    needs: (n, ns) => [
      { atlas: "item_texture", key: `${ns}_${n}`, texture: `textures/items/${ns}_${n}`, pack: "RP", th: `ชื่อไอคอน "${ns}_${n}" ใน item_texture.json`, why: "minecraft:icon ชี้มาที่ชื่อนี้" },
      { png: `RP/textures/items/${ns}_${n}.png`, size: [16, 16], pack: "RP", th: "รูปไอคอน 16×16 (ว่าง ไว้วาดทับ)" },
    ] },
  { id: "entity", pack: "BP", th: "เอนทิตี้ / มอน", icon: "🐺", folder: "BP/entities", file: (n) => `${n}.json`, pairs: "หน้าตาเอนทิตี้ + โมเดล + รูป + ชื่อ (RP)",
    make: (n, ns) => ({
      format_version: "1.21.80",
      "minecraft:entity": {
        description: { identifier: `${ns}:${n}`, is_spawnable: true, is_summonable: true },
        components: {
          "minecraft:type_family": { family: [n, "mob"] }, "minecraft:health": { value: 20, max: 20 },
          "minecraft:collision_box": { width: 0.6, height: 1.8 }, "minecraft:physics": {}, "minecraft:pushable_by_entity": {}, "minecraft:pushable_by_block": {},
          "minecraft:movement": { value: 0.25 }, "minecraft:movement.basic": {}, "minecraft:jump.static": {},
          "minecraft:navigation.walk": { can_path_over_water: true, avoid_damage_blocks: true },
          "minecraft:behavior.float": { priority: 0 }, "minecraft:behavior.random_stroll": { priority: 6, speed_multiplier: 1 },
          "minecraft:behavior.look_at_player": { priority: 7, look_distance: 6 }, "minecraft:behavior.random_look_around": { priority: 8 },
        },
        component_groups: {}, events: {},
      },
    }),
    needs: (n, ns) => [
      { tpl: "client_entity", name: n, why: "ไม่มี = มองไม่เห็นตัวในเกม" },
      { lang: `entity.${ns}:${n}.name`, value: tplTitle(n), pack: "RP", th: "ชื่อที่แสดงในเกม (.lang)" },
      { lang: `item.spawn_egg.entity.${ns}:${n}.name`, value: `Spawn ${tplTitle(n)}`, pack: "RP", th: "ชื่อไข่เสก (.lang)" },
    ] },
  { id: "block", pack: "BP", th: "บล็อก", icon: "🧱", folder: "BP/blocks", file: (n) => `${n}.json`, pairs: "รูปบล็อก + terrain_texture.json + ชื่อ (RP)",
    make: (n, ns) => ({
      format_version: "1.21.80",
      "minecraft:block": {
        description: { identifier: `${ns}:${n}`, menu_category: { category: "construction" } },
        components: { "minecraft:destructible_by_mining": { seconds_to_destroy: 1 }, "minecraft:light_emission": 0,
          "minecraft:material_instances": { "*": { texture: `${ns}_${n}`, render_method: "opaque" } } },
      },
    }),
    needs: (n, ns) => [
      { atlas: "terrain_texture", key: `${ns}_${n}`, texture: `textures/blocks/${ns}_${n}`, pack: "RP", th: `ชื่อรูป "${ns}_${n}" ใน terrain_texture.json`, why: "material_instances ชี้มาที่ชื่อนี้" },
      { png: `RP/textures/blocks/${ns}_${n}.png`, size: [16, 16], pack: "RP", th: "รูปบล็อก 16×16 (ว่าง ไว้วาดทับ)" },
      { lang: `tile.${ns}:${n}.name`, value: tplTitle(n), pack: "RP", th: "ชื่อที่แสดงในเกม (.lang)" },
    ] },
  { id: "recipe", pack: "BP", th: "สูตรคราฟต์", icon: "🛠", folder: "BP/recipes", file: (n) => `${n}.json`, pairs: "ไอเทมที่ได้ (ถ้ายังไม่มี)",
    make: (n, ns) => ({
      format_version: "1.20.10",
      "minecraft:recipe_shaped": {
        description: { identifier: `${ns}:${n}` }, tags: ["crafting_table"], pattern: ["#", "#", "|"],
        key: { "#": { item: "minecraft:iron_ingot" }, "|": { item: "minecraft:stick" } }, result: { item: `${ns}:${n}` },
        unlock: [{ item: "minecraft:iron_ingot" }],
      },
    }),
    needs: (n) => [{ tpl: "item", name: n, why: `ผลลัพธ์ของสูตรนี้` }] },
  { id: "loot", pack: "BP", th: "ของดรอป (loot table)", icon: "💰", folder: "BP/loot_tables/entities", file: (n) => `${n}.json`, make: () => ({
    pools: [{ rolls: 1, entries: [{ type: "item", name: "minecraft:diamond", weight: 1, functions: [{ function: "set_count", count: { min: 1, max: 2 } }] }] }],
  }) },
  { id: "script", pack: "BP", th: "สคริปต์ (@minecraft/server)", icon: "📜", folder: "BP/scripts", file: (n) => `${n}.js`, pairs: "manifest โมดูลสคริปต์ + import ใน main.js",
    text: (n, ns) =>
`import { world, system } from "@minecraft/server";

// กดใช้ไอเทมแล้วทำอะไรสักอย่าง
world.afterEvents.itemUse.subscribe((ev) => {
    const player = ev.source;
    if (ev.itemStack?.typeId !== "${ns}:example") return;
    player.sendMessage("§aใช้ไอเทมแล้ว!");
});

system.runInterval(() => {
    // ทำทุก 1 วินาที (20 tick)
}, 20);
`,
    needs: (n) => [{ script: `BP/scripts/${n}.js`, pack: "BP", th: "ให้สคริปต์หลักโหลดไฟล์นี้", why: "เพิ่ม import ใน main.js + โมดูลสคริปต์ใน manifest ถ้ายังไม่มี" }] },

  // ---------------- RP ----------------
  { id: "client_entity", pack: "RP", th: "หน้าตาเอนทิตี้", icon: "🎭", folder: "RP/entity", file: (n) => `${n}.entity.json`, pairs: "เอนทิตี้ (BP) + โมเดล + รูป",
    make: (n, ns) => ({
      format_version: "1.10.0",
      "minecraft:client_entity": { description: {
        identifier: `${ns}:${n}`, materials: { default: "entity_alphatest" }, textures: { default: `textures/entity/${n}` },
        geometry: { default: `geometry.${n}` }, render_controllers: ["controller.render.default"],
        spawn_egg: { base_color: "#1d4ed8", overlay_color: "#93c5fd" },
      } },
    }),
    needs: (n) => [
      { tpl: "entity", name: n, why: "ตัวจริงของมอน (พฤติกรรม/เลือด)" },
      { tpl: "geometry", name: n, why: `geometry.${n}` },
      { png: `RP/textures/entity/${n}.png`, size: [64, 64], pack: "RP", th: "รูปเอนทิตี้ 64×64 (ว่าง ไว้วาดทับ)", why: `textures/entity/${n}` },
    ] },
  { id: "attachable", pack: "RP", th: "Attachable (ของถือ/ใส่ที่เห็นบนตัว)", icon: "🗡", folder: "RP/attachables", file: (n) => `${n}.attachable.json`, pairs: "ไอเทม (BP) + โมเดล + รูป",
    make: (n, ns) => ({
      format_version: "1.10.0",
      "minecraft:attachable": { description: {
        identifier: `${ns}:${n}`, materials: { default: "entity_alphatest", enchanted: "entity_alphatest_glint" },
        textures: { default: `textures/attachables/${ns}_${n}`, enchanted: "textures/misc/enchanted_item_glint" },
        geometry: { default: `geometry.${ns}_${n}` }, render_controllers: ["controller.render.item_default"],
      } },
    }),
    needs: (n, ns) => [
      { tpl: "item", name: n, why: "attachable ต้องมีไอเทมชื่อเดียวกัน" },
      { tpl: "geometry", name: `${ns}_${n}`, why: `geometry.${ns}_${n}` },
      { png: `RP/textures/attachables/${ns}_${n}.png`, size: [64, 64], pack: "RP", th: "รูปของถือ 64×64 (ว่าง ไว้วาดทับ)" },
    ] },
  { id: "geometry", pack: "RP", th: "โมเดล (.geo.json)", icon: "🧊", folder: "RP/models/entity", file: (n) => `${n}.geo.json`, make: (n) => ({
    format_version: "1.12.0",
    "minecraft:geometry": [{
      description: { identifier: `geometry.${n}`, texture_width: 64, texture_height: 64,
        visible_bounds_width: 2, visible_bounds_height: 2.5, visible_bounds_offset: [0, 0.75, 0] },
      bones: [{ name: "root", pivot: [0, 0, 0] },
        { name: "body", parent: "root", pivot: [0, 6, 0], cubes: [{ origin: [-4, 0, -4], size: [8, 12, 8], uv: [0, 0] }] }],
    }],
  }) },
  { id: "texture_item", pack: "RP", th: "รูปไอคอนไอเทม 16×16", icon: "🖼", folder: "RP/textures/items", file: (n, ns) => `${ns}_${n}.png`, png: [16, 16], pairs: "item_texture.json",
    needs: (n, ns) => [{ atlas: "item_texture", key: `${ns}_${n}`, texture: `textures/items/${ns}_${n}`, pack: "RP", th: `ชื่อไอคอน "${ns}_${n}" ใน item_texture.json`, why: `ใส่ "minecraft:icon": "${ns}_${n}" ในไอเทม` }] },
  { id: "texture_block", pack: "RP", th: "รูปบล็อก 16×16", icon: "🟫", folder: "RP/textures/blocks", file: (n, ns) => `${ns}_${n}.png`, png: [16, 16], pairs: "terrain_texture.json",
    needs: (n, ns) => [{ atlas: "terrain_texture", key: `${ns}_${n}`, texture: `textures/blocks/${ns}_${n}`, pack: "RP", th: `ชื่อรูป "${ns}_${n}" ใน terrain_texture.json`, why: `ใส่ texture: "${ns}_${n}" ใน material_instances` }] },
  { id: "texture_entity", pack: "RP", th: "รูปเอนทิตี้ / ของสวมใส่ 64×64", icon: "🎨", folder: "RP/textures/entity", file: (n) => `${n}.png`, png: [64, 64] },
  { id: "item_texture", pack: "RP", th: "item_texture.json (รวมรูปไอคอนไอเทม)", icon: "🗂", fixed: "RP/textures/item_texture.json",
    make: () => ({ resource_pack_name: App.packName || "pack", texture_name: "atlas.items", texture_data: {} }) },
  { id: "terrain_texture", pack: "RP", th: "terrain_texture.json (รวมรูปบล็อก)", icon: "🗂", fixed: "RP/textures/terrain_texture.json",
    make: () => ({ resource_pack_name: App.packName || "pack", texture_name: "atlas.terrain", padding: 8, num_mip_levels: 4, texture_data: {} }) },
  { id: "flipbook", pack: "RP", th: "flipbook_textures.json (รูปบล็อกขยับ)", icon: "🎞", fixed: "RP/textures/flipbook_textures.json", make: () => [] },
  { id: "animation", pack: "RP", th: "อนิเมชัน", icon: "🎬", folder: "RP/animations", file: (n) => `${n}.animation.json`, make: (n) => ({
    format_version: "1.8.0",
    animations: { [`animation.${n}.idle`]: { loop: true, animation_length: 2, bones: { body: { rotation: ["math.sin(q.anim_time * 180) * 5", 0, 0] } } } },
  }) },
  { id: "animation_controller", pack: "RP", th: "Animation controller", icon: "🔀", folder: "RP/animation_controllers", file: (n) => `${n}.controller.json`, make: (n) => ({
    format_version: "1.10.0",
    animation_controllers: { [`controller.animation.${n}`]: { initial_state: "default", states: {
      default: { transitions: [{ attack: "v.attack_time > 0" }] },
      attack: { animations: ["attack"], transitions: [{ default: "q.all_animations_finished" }] },
    } } },
  }) },
  { id: "render_controller", pack: "RP", th: "Render controller", icon: "🖌", folder: "RP/render_controllers", file: (n) => `${n}.render_controllers.json`, make: (n) => ({
    format_version: "1.8.0",
    render_controllers: { [`controller.render.${n}`]: { geometry: "Geometry.default", materials: [{ "*": "Material.default" }], textures: ["Texture.default"] } },
  }) },
  { id: "particle", pack: "RP", th: "พาร์ติเคิล", icon: "✨", folder: "RP/particles", file: (n) => `${n}.particle.json`, make: (n, ns) => ({
    format_version: "1.10.0",
    particle_effect: {
      description: { identifier: `${ns}:${n}`, basic_render_parameters: { material: "particles_blend", texture: "textures/particle/particles" } },
      components: {
        "minecraft:emitter_rate_instant": { num_particles: 12 }, "minecraft:emitter_lifetime_once": { active_time: 0.1 },
        "minecraft:emitter_shape_sphere": { radius: 0.5, direction: "outwards" }, "minecraft:particle_lifetime_expression": { max_lifetime: 0.8 },
        "minecraft:particle_initial_speed": 2, "minecraft:particle_motion_dynamic": { linear_drag_coefficient: 2 },
        "minecraft:particle_appearance_billboard": { size: [0.12, 0.12], facing_camera_mode: "lookat_xyz",
          uv: { texture_width: 128, texture_height: 128, uv: [0, 88], uv_size: [8, 8] } },
        "minecraft:particle_appearance_tinting": { color: [0.4, 0.7, 1, 1] },
      },
    },
  }) },
  { id: "lang", pack: "RP", th: "ข้อความภาษา (.lang)", icon: "🌐", folder: "RP/texts", file: (n) => `${n}.lang`, defName: "th_TH", nameHint: "รหัสภาษา เช่น th_TH / en_US",
    pairs: "languages.json", text: (n, ns) => `item.${ns}:example.name=ไอเทมตัวอย่าง\n`,
    needs: (n) => [{ languages: n, pack: "RP", th: `เพิ่ม "${n}" ใน languages.json`, why: "ไม่มีในรายการ = เกมไม่อ่านไฟล์นี้" }] },
];

function templateText(t, name, ns) {
  return t.text ? t.text(name, ns) : JSON.stringify(t.make(name, ns), null, 2) + "\n";
}

/* ---------------- วางแผน: ไฟล์หลัก + ส่วนที่ต้องใช้คู่กันที่ยังขาด ---------------- */
function tplPath(t, n, ns, folder) {
  if (t.fixed) return t.fixed;
  const where = folder && folder.startsWith(t.folder) ? folder : t.folder;
  return `${where}/${t.file(n, ns)}`;
}
function tplExists(t, n, ns, ids, have) {
  if (have.has(tplPath(t, n, ns))) return true;
  const own = { item: "item_defs", entity: "entity_defs", client_entity: "client_entities", attachable: "attachables", block: "blocks" }[t.id];
  if (own && (ids[own] || []).includes(`${ns}:${n}`)) return true;
  return t.id === "geometry" && (ids.geometries || []).includes(`geometry.${n}`);
}
function templatePlan(t, n, ns, folder, ids, have) {
  // uid = ตัวระบุแถว (ติ๊ก/ไม่ติ๊ก) — แยกจาก d.key ที่เป็นชื่อใน item/terrain_texture.json
  const main = { uid: "main", th: `${t.icon} ${t.th}`, pack: t.pack, path: tplPath(t, n, ns, folder), tpl: t, n, have: have.has(tplPath(t, n, ns, folder)) };
  const needs = [];
  const seen = new Set([`${t.id}:${n}`]);
  const walk = (tt, nn) => {
    for (const d of tt.needs?.(nn, ns) || []) {
      if (d.tpl) {
        const sub = TEMPLATES.find((x) => x.id === d.tpl);
        const uid = `${d.tpl}:${d.name}`;
        if (seen.has(uid)) continue;
        seen.add(uid);
        const ok = tplExists(sub, d.name, ns, ids, have);
        needs.push({ uid, th: `${sub.icon} ${sub.th}`, why: d.why, pack: sub.pack, path: tplPath(sub, d.name, ns), tpl: sub, n: d.name, have: ok });
        if (!ok) walk(sub, d.name);                       // ส่วนที่ขาดของส่วนที่ขาด (เช่น หน้าตาเอนทิตี้ → โมเดล + รูป)
      } else {
        const uid = JSON.stringify(d);
        if (seen.has(uid)) continue;
        seen.add(uid);
        const ok = d.atlas ? (ids[d.atlas === "item_texture" ? "item_textures" : "terrain_textures"] || []).includes(d.key) : d.png ? have.has(d.png) : false;
        needs.push({ ...d, uid, path: d.png || (d.atlas ? `RP/textures/${d.atlas}.json` : d.lang ? "RP/texts/*.lang" : d.languages ? "RP/texts/languages.json" : d.script ? "BP/scripts/main.js" : ""), have: ok });
      }
    }
  };
  walk(t, n);
  // แพ็กที่จะมีไฟล์ใหม่แต่ยังไม่มี manifest → ทำ manifest ให้ด้วย (ไม่มี = เกมไม่รู้จักแพ็ก)
  const packs = new Set([main, ...needs.filter((x) => !x.have)].map((x) => x.pack).filter((p) => p === "BP" || p === "RP"));
  for (const pk of packs) {
    if (!have.has(`${pk}/manifest.json`)) needs.push({ uid: "manifest:" + pk, manifest: pk, pack: pk, th: `📦 manifest ของ ${pk}`, path: `${pk}/manifest.json`, why: "ไม่มี = เกมไม่รู้จักแพ็ก", have: false });
  }
  return { main, needs };
}

/* ---------------- ลงมือสร้าง ---------------- */
/** รูปว่างลายตารางหมากรุก (น้ำเงิน) + ขอบฟ้า — ให้เห็นว่ายังเป็นรูปชั่วคราว */
function makePng(w, h) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const g = c.getContext("2d");
  const s = Math.max(1, Math.floor(w / 8));
  for (let y = 0; y < h; y += s) for (let x = 0; x < w; x += s) { g.fillStyle = ((x + y) / s) % 2 ? "#2b3b5c" : "#3b5078"; g.fillRect(x, y, s, s); }
  g.strokeStyle = "#93c5fd";
  g.strokeRect(0.5, 0.5, w - 1, h - 1);
  return new Promise((ok) => c.toBlob((b) => b.arrayBuffer().then(ok), "image/png"));
}
/** JSON ที่มีคอมเมนต์ / คอมม่าท้าย (แบบที่เกมอ่านได้) */
function parseJsonc(s) {
  let out = "", str = false;
  for (let i = 0; i < s.length; i++) {
    const c = s[i], d = s[i + 1];
    if (str) { out += c; if (c === "\\") { out += d ?? ""; i++; } else if (c === '"') str = false; continue; }
    if (c === '"') { str = true; out += c; continue; }
    if (c === "/" && d === "/") { while (i < s.length && s[i] !== "\n") i++; out += "\n"; continue; }
    if (c === "/" && d === "*") { const e = s.indexOf("*/", i + 2); i = e < 0 ? s.length : e + 1; continue; }
    out += c;
  }
  return JSON.parse(out.replace(/^﻿/, "").replace(/,(\s*[}\]])/g, "$1"));
}
async function putFile(path, body) {
  return api(P("/fs/" + path.split("/").map(enc).join("/")), { method: "PUT", body });
}
/** อ่าน JSON ในแพ็ก (ไม่มี = เริ่มจาก base) → edit(obj) คืน true ถ้าแก้ → บันทึก · อ่านไม่ออก = ไม่แตะของผู้ใช้ */
async function mergeJson(path, base, edit) {
  const r = await fetch(fsUrl(path));
  let obj = base;
  if (r.ok) {
    try { obj = parseJsonc(await r.text()); } catch { throw new Error(`${path} เป็น JSON ที่อ่านไม่ออก — ไม่แตะ แก้ไฟล์นั้นก่อน`); }
  }
  if (!edit(obj)) return false;
  await putFile(path, JSON.stringify(obj, null, 2) + "\n");
  return true;
}
const ATLAS_BASE = {
  item_texture: () => ({ resource_pack_name: App.packName || "pack", texture_name: "atlas.items", texture_data: {} }),
  terrain_texture: () => ({ resource_pack_name: App.packName || "pack", texture_name: "atlas.terrain", padding: 8, num_mip_levels: 4, texture_data: {} }),
};
async function addLang(key, value, made) {
  let files = App.tree.filter((f) => /^RP\/texts\/[^/]+\.lang$/i.test(f.path)).map((f) => f.path);
  files = [...new Set([...files, ...made.filter((p) => /^RP\/texts\/[^/]+\.lang$/i.test(p))])];
  if (!files.length) {                                     // ยังไม่มีไฟล์ภาษาเลย → en_US + languages.json
    files = ["RP/texts/en_US.lang"];
    if (await mergeJson("RP/texts/languages.json", [], (a) => Array.isArray(a) && !a.includes("en_US") && a.push("en_US"))) made.push("RP/texts/languages.json");
  }
  const re = new RegExp("^" + key.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "=", "m");
  for (const f of files) {
    const r = await fetch(fsUrl(f));
    const text = r.ok ? await r.text() : "";
    if (re.test(text)) continue;
    await putFile(f, (text.replace(/\s+$/, "") + (text.trim() ? "\n" : "")) + `${key}=${value}\n`);
    made.push(f);
  }
}
async function runTemplatePlan(plan, ns, pick) {
  const made = [];
  const steps = [plan.main, ...plan.needs.filter((x) => !x.have && pick.has(x.uid))].filter((x) => !x.have);
  for (const x of steps) {
    try {
      if (x.tpl) { await putFile(x.path, x.tpl.png ? await makePng(...x.tpl.png) : templateText(x.tpl, x.n, ns)); made.push(x.path); }
      else if (x.png) { await putFile(x.png, await makePng(...x.size)); made.push(x.png); }
      else if (x.atlas) {
        const p = `RP/textures/${x.atlas}.json`;
        const ok = await mergeJson(p, ATLAS_BASE[x.atlas](), (o) => {
          if (!o || typeof o !== "object") return false;
          o.texture_data ||= {};
          if (o.texture_data[x.key]) return false;
          o.texture_data[x.key] = { textures: x.texture };
          return true;
        });
        if (ok) made.push(p);
      } else if (x.lang) await addLang(x.lang, x.value, made);
      else if (x.languages) { if (await mergeJson("RP/texts/languages.json", [], (a) => Array.isArray(a) && !a.includes(x.languages) && a.push(x.languages))) made.push("RP/texts/languages.json"); }
      else if (x.script) made.push(...(await post(P("/link-script"), { path: x.script })).changed);
      else if (x.manifest) made.push(...(await post(P("/manifest"), { packs: [x.manifest] })).made);
    } catch (e) { toast(`❌ ${x.th}: ${e.message}`, 6000); }
  }
  return [...new Set(made)];
}

/* ---------------- หน้าต่าง ---------------- */
function templateListHtml() {
  const btn = (t) => `<button data-t="${t.id}">${t.icon} ${esc(t.th)} <span class="muted small">→ ${t.special ? "BP/ · RP/" : esc(t.fixed || t.folder + "/")}</span>` +
    (t.pairs ? `<span class="tp-sub">🔗 คู่กับ: ${esc(t.pairs)}</span>` : "") + `</button>`;
  const group = (g) => `<div class="tp-col"><div class="tp-group"><span class="pk ${g.id}">${g.id === "both" ? "BP+RP" : g.id}</span>${esc(g.th)}</div>
    <div class="btn-list">${TEMPLATES.filter((t) => t.pack === g.id).map(btn).join("")}</div></div>`;
  return `${group(TEMPLATE_GROUPS[0])}<div class="tp-cols">${TEMPLATE_GROUPS.slice(1).map(group).join("")}</div>
    <p class="muted small">🔗 = กดแล้วจะติ๊กส่วนที่ต้องใช้คู่กันที่ยังไม่มีให้สร้างด้วย (ไม่ทับไฟล์ที่มีอยู่)</p>`;
}

/** เลือกเทมเพลต (หรือส่ง id มาเลย) → ตั้งชื่อ + ดูว่าจะได้ไฟล์อะไรบ้าง → สร้างไฟล์หลัก + ส่วนที่ขาด */
async function newFromTemplate(folder, id) {
  if (!App.slug) return toast("เปิดโปรเจกต์ก่อน");
  if (!id) {
    const pick = modal("🧩 สร้างไฟล์จากเทมเพลต", templateListHtml(), [{ text: "ยกเลิก", value: null }], { wide: true });
    $("#modal-body").onclick = (e) => { const b = e.target.closest("[data-t]"); if (b) { id = b.dataset.t; $("#modal-buttons button").click(); } };
    await pick;
    $("#modal-body").onclick = null;
  }
  const t = TEMPLATES.find((x) => x.id === id);
  if (!t) return;
  if (t.special) return newManifest(folder);
  const ns = App.status?.config?.namespace || "mb";
  const [ids] = await Promise.all([api(P("/ids")).catch(() => ({})), loadTree()]);
  const have = new Set(App.tree.map((f) => f.path));
  const def = t.defName || "my_" + t.id;
  const name = () => {
    if (t.fixed) return "";
    const v = ($("#tp-name")?.value || "").trim().replace(/[^A-Za-z0-9_]+/g, "_").replace(/^_+|_+$/g, "") || def;
    return t.id === "lang" ? v : v.toLowerCase();                // รหัสภาษาต้องคงตัวใหญ่ (th_TH)
  };
  let plan;
  const draw = () => {
    plan = templatePlan(t, name(), ns, folder, ids, have);
    const m = plan.main;
    const row = (x) => `<label class="tp-need${x.have ? " have" : ""}"><input type="checkbox" data-k="${esc(x.uid)}" ${x.have ? "disabled" : "checked"}>` +
      `<span class="pk ${x.pack}">${x.pack}</span><span>${esc(x.th)}${x.path ? ` <code>${esc(x.path)}</code>` : ""}${x.have ? " <b>✓ มีแล้ว</b>" : ""}` +
      `${x.why ? `<span class="muted small"> — ${esc(x.why)}</span>` : ""}</span></label>`;
    $("#tp-plan").innerHTML = `<div class="tp-main"><span class="pk ${m.pack}">${m.pack}</span> <code>${esc(m.path)}</code>` +
      (m.have ? ` <span class="warn-t">มีไฟล์นี้อยู่แล้ว — ไม่ทับ (เติมเฉพาะส่วนที่ขาด แล้วเปิดไฟล์เดิมให้)</span>` : "") + `</div>` +
      (plan.needs.length ? `<div class="tp-needs"><div class="muted small">🔗 ส่วนที่ต้องใช้คู่กัน — ติ๊กอันที่ให้สร้างด้วย:</div>${plan.needs.map(row).join("")}</div>`
        : `<p class="muted small">ไฟล์นี้ใช้เดี่ยว ๆ ได้ ไม่ต้องมีไฟล์อื่นคู่กัน</p>`);
  };
  const done = modal(`${t.icon} ${t.th}`, (t.fixed ? "" : `<label>${esc(t.nameHint || "ชื่อ (ภาษาอังกฤษ ตัวเล็ก/ขีดล่าง)")}<input id="tp-name" value="${esc(def)}" spellcheck="false"></label>`) +
    `<div id="tp-plan"></div>`, [{ text: "ยกเลิก", value: null }, { text: "สร้าง", value: "ok", primary: true }], { wide: false });
  draw();
  $("#tp-name")?.addEventListener("input", draw);
  if (await done !== "ok") return;
  const pick = new Set($$("#tp-plan input[data-k]:checked").map((c) => c.dataset.k));
  const made = await runTemplatePlan(plan, ns, pick);
  await loadTree();
  revealInTree(plan.main.path);
  openFile(plan.main.path, { preview: false });
  const extra = made.filter((p) => p !== plan.main.path);
  toast(plan.main.have && !extra.length ? `มี ${plan.main.path} อยู่แล้ว และไม่ขาดอะไร` :
    `${plan.main.have ? "เติมส่วนที่ขาด" : `สร้าง ${plan.main.path}`}` + (extra.length ? ` + ${extra.length} ไฟล์คู่กัน (${extra.slice(0, 3).map(baseName).join(", ")}${extra.length > 3 ? " …" : ""})` : ""), 6000);
  emit("files-changed");
}
