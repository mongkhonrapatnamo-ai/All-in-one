// เติมคำเฉพาะแอดออน (แบบ bridge.): schema ทางการตามชนิดไฟล์ + ชื่อที่มีจริงในแพ็ก/เกม + Molang + สคริปต์
// ไม่ใช้ AI — ทำงานทันทีขณะพิมพ์

/* ---------- ชนิดไฟล์ JSON → schema ---------- */
function stripJsonComments(t) {
  return t.replace(/("(?:[^"\\]|\\.)*")|\/\/[^\n]*|\/\*[\s\S]*?\*\//g, (m, s) => s ?? "").replace(/,(\s*[}\]])/g, "$1");
}

/** เดาชนิดไฟล์จากเนื้อหา (ก่อน) แล้วค่อยจาก path — คืน {kind, fv} */
function detectKind(path, text) {
  let root = null;
  try { root = JSON.parse(stripJsonComments(text)); } catch { }
  const fv = root && typeof root === "object" ? String(root.format_version ?? "") : "";
  const keys = root && typeof root === "object" && !Array.isArray(root) ? Object.keys(root) : [];
  const has = (k) => keys.includes(k);
  if (has("minecraft:item")) return { kind: "item", fv };
  if (has("minecraft:entity")) return { kind: "entity", fv };
  if (has("minecraft:attachable")) return { kind: "attachable", fv };
  if (has("minecraft:client_entity")) return { kind: "client_entity", fv };
  if (has("minecraft:block")) return { kind: "block", fv };
  if (has("minecraft:geometry")) return { kind: "geometry", fv };
  if (has("particle_effect")) return { kind: "particle", fv };
  if (has("animation_controllers")) return { kind: "animation_controller", fv };
  if (has("animations")) return { kind: "animation", fv };
  if (has("render_controllers")) return { kind: "render_controller", fv };
  if (has("header") && has("modules")) return { kind: "manifest", fv };
  if (has("texture_data")) return { kind: "atlas", fv };
  if (has("sound_definitions")) return { kind: "sound_definitions", fv };
  if (keys.some((k) => k.startsWith("minecraft:recipe"))) return { kind: "recipe", fv };
  if (has("pools")) return { kind: "loot_table", fv };
  const p = path.toLowerCase();
  const byPath = [[/^bp\/items\//, "item"], [/^bp\/entities\//, "entity"], [/^bp\/blocks\//, "block"], [/^rp\/attachables\//, "attachable"],
    [/^rp\/entity\//, "client_entity"], [/animation_controllers\//, "animation_controller"], [/^rp\/animations\//, "animation"],
    [/^rp\/render_controllers\//, "render_controller"], [/^rp\/models\//, "geometry"], [/^rp\/particles\//, "particle"],
    [/(^|\/)manifest\.json$/, "manifest"], [/(item|terrain)_texture\.json$/, "atlas"], [/sound_definitions\.json$/, "sound_definitions"],
    [/^bp\/recipes\//, "recipe"], [/^bp\/loot_tables\//, "loot_table"]];
  for (const [re, kind] of byPath) if (re.test(p)) return { kind, fv };
  return { kind: "", fv };
}
const KIND_TH = { item: "ไอเทม", entity: "เอนทิตี้", attachable: "Attachable", client_entity: "เอนทิตี้ (RP)", block: "บล็อก",
  geometry: "โมเดล", particle: "พาร์ติเคิล", animation_controller: "Animation controller", animation: "อนิเมชัน",
  render_controller: "Render controller", manifest: "manifest", atlas: "Texture atlas", sound_definitions: "เสียง",
  recipe: "สูตรคราฟต์", loot_table: "ของดรอป" };

function schemaUrl(kind, fv) {
  if (!kind) return null;
  const v = kind === "item" || kind === "entity" ? (fv || "1.21.120") : "";
  return `${location.origin}/api/ide/schema?kind=${enc(kind)}${v ? "&fv=" + enc(v) : ""}`;
}

/* ---------- ตำแหน่งเคอร์เซอร์ใน JSON: path ของคีย์ + อยู่ในชื่อคีย์หรือค่า ---------- */
function jsonContext(text, offset) {
  const stack = [];
  let i = 0;
  const top = () => stack[stack.length - 1];
  while (i < offset) {
    const c = text[i];
    if (c === '"') {
      let j = i + 1, s = "";
      while (j < text.length && text[j] !== '"' && text[j] !== "\n") {
        if (text[j] === "\\") { s += text[j + 1] ?? ""; j += 2; continue; }
        s += text[j++];
      }
      if (j >= offset) {
        const t = top();
        return { path: pathOf(stack), inKey: !!(t && t.type === "obj" && t.expectKey), inString: true, partial: text.slice(i + 1, offset) };
      }
      const t = top();
      if (t && t.type === "obj" && t.expectKey) t.key = s;
      i = j + 1;
      continue;
    }
    if (c === "/" && text[i + 1] === "/") { const n = text.indexOf("\n", i); i = n < 0 ? offset : n; continue; }
    if (c === "/" && text[i + 1] === "*") { const n = text.indexOf("*/", i + 2); i = n < 0 ? offset : n + 2; continue; }
    if (c === "{") stack.push({ type: "obj", key: null, expectKey: true });
    else if (c === "[") stack.push({ type: "arr", index: 0 });
    else if (c === "}" || c === "]") stack.pop();
    else if (c === ":") { const t = top(); if (t?.type === "obj") t.expectKey = false; }
    else if (c === ",") { const t = top(); if (t?.type === "obj") { t.expectKey = true; t.key = null; } else if (t) t.index++; }
    i++;
  }
  const t = top();
  return { path: pathOf(stack), inKey: !!(t && t.type === "obj" && t.expectKey), inString: false, partial: "" };
}
function pathOf(stack) {
  return stack.map((f) => (f.type === "obj" ? f.key : f.index)).filter((x) => x !== null && x !== undefined);
}

/* ---------- รายชื่อที่เอามาเติม ---------- */
const BUILTIN = {
  materials: ["entity", "entity_alphatest", "entity_alphatest_glint", "entity_alphablend", "entity_emissive", "entity_emissive_alpha",
    "entity_nocull", "entity_alphatest_change_color", "entity_change_color", "armor", "armor_enchanted", "armor_leather",
    "entity_custom", "item_in_hand", "opaque_block", "alpha_block", "particles_alpha", "particles_blend", "particles_add"],
  render_controllers: ["controller.render.default", "controller.render.item_default", "controller.render.armor",
    "controller.render.player.first_person", "controller.render.player.third_person"],
  components: ["minecraft:health", "minecraft:inventory", "minecraft:equippable", "minecraft:movement", "minecraft:rideable",
    "minecraft:tameable", "minecraft:projectile", "minecraft:variant", "minecraft:mark_variant", "minecraft:skin_id",
    "minecraft:durability", "minecraft:enchantable", "minecraft:cooldown", "minecraft:food", "minecraft:type_family",
    "minecraft:is_baby", "minecraft:onfire", "minecraft:leashable", "minecraft:breathable", "minecraft:scale"],
  context: ["item_slot", "is_first_person", "owning_entity", "other", "player_offhand_arm_height", "item_slot_to_bone_name"],
  math: ["abs", "acos", "asin", "atan", "atan2", "ceil", "clamp", "cos", "die_roll", "die_roll_integer", "exp", "floor", "hermite_blend",
    "lerp", "lerprotate", "ln", "max", "min", "min_angle", "mod", "pi", "pow", "random", "random_integer", "round", "sin", "sqrt",
    "trunc", "ease_in_out_sine", "ease_in_quad", "ease_out_quad", "ease_in_out_quad", "ease_in_cubic", "ease_out_cubic",
    "ease_in_elastic", "ease_out_bounce", "sign", "copy_sign", "inverse_lerp"],
};
const MOLANG_TH = {
  anim_time: "เวลาที่อนิเมชันนี้เล่นมาแล้ว (วิ)", life_time: "อายุของเอนทิตี้ (วิ)", is_sneaking: "กำลังย่อ", is_moving: "กำลังเดิน",
  is_on_ground: "ยืนบนพื้น", is_in_water: "อยู่ในน้ำ", is_sprinting: "กำลังวิ่ง", is_swimming: "กำลังว่าย", is_riding: "กำลังขี่",
  is_first_person: "มุมมองบุคคลที่ 1", item_slot_to_bone_name: "ช่องไอเทม → ชื่อ bone (ใช้กับ binding)", is_item_equipped: "ถือ/ใส่ไอเทมอยู่",
  is_item_name_any: "ไอเทมในช่องเป็นชื่อใดชื่อหนึ่ง", get_equipped_item_name: "ชื่อไอเทมที่ถือ", modified_move_speed: "ความเร็วเดิน",
  ground_speed: "ความเร็วบนพื้น", health: "เลือดตอนนี้", max_health: "เลือดสูงสุด", is_alive: "ยังไม่ตาย", all_animations_finished: "อนิเมชันทั้งหมดเล่นจบแล้ว",
  any_animation_finished: "มีอนิเมชันเล่นจบ", property: "ค่า property ของเอนทิตี้ เช่น q.property('mb:wd_hair')", time_of_day: "เวลาในวัน (0-1)",
  is_using_item: "กำลังใช้ไอเทม (กดค้าง)", main_hand_item_use_duration: "กดค้างมานานเท่าไหร่", head_x_rotation: "ก้ม/เงยหัว",
  head_y_rotation: "หันหัว", body_y_rotation: "หันตัว", vertical_speed: "ความเร็วแนวดิ่ง", is_gliding: "กำลังร่อน (elytra)",
  is_emoting: "กำลังเล่นท่าทาง", is_jumping: "กำลังกระโดด", variant: "ค่า variant", mark_variant: "ค่า mark_variant",
  skin_id: "ค่า skin_id", is_baby: "เป็นลูก", is_tamed: "เชื่องแล้ว", is_saddled: "ใส่อานแล้ว", delta_time: "เวลาระหว่างเฟรม",
};

/** namespace ที่แพ็กนี้ใช้มากสุด (ไม่นับ minecraft) → ไม่มีก็ใช้ค่าตั้งของโปรแกรม */
function packNamespace() {
  const own = (App.ids?.namespaces || []).filter((n) => n !== "minecraft");
  return own[0] || App.status?.config?.namespace || "mb";
}

function idsFor(kind, ctx, filePath = "") {
  const V = App.vanilla || {}, I = App.ids || {};
  const path = ctx.path, last = path[path.length - 1], parent = path[path.length - 2];
  const L = (label, ...lists) => ({ label, items: [...new Set(lists.flat().filter(Boolean))] });
  const inIcon = path.includes("minecraft:icon");
  if (inIcon && !ctx.inKey) return L("ไอคอน (item_texture)", I.item_textures, V.item_icons);
  // menu_category.group → กลุ่มในหน้าสร้างสรรค์ของเกม (schema บังคับมี namespace → minecraft:itemGroup.name.xxx)
  if (last === "group" && parent === "menu_category") return L("กลุ่มในหน้าสร้างสรรค์", (V.item_groups || []).map((g) => "minecraft:" + g));
  // identifier → ชื่อจากไฟล์ + ชื่อของคู่กันในแพ็ก (attachable ↔ ไอเทม, เอนทิตี้ BP ↔ RP) แบบ bridge.
  if (last === "identifier" && parent === "description") {
    const stem = baseName(filePath).replace(/\..*$/, "");
    const pair = { attachable: I.item_defs, item: I.attachables, client_entity: I.entity_defs, entity: I.client_entities }[kind];
    return L("ชื่อ (namespace:ชื่อ)", pair, stem ? `${packNamespace()}:${stem}` : null);
  }
  if (["attachable", "client_entity"].includes(kind) && path.includes("description")) {
    if (parent === "textures" || last === "textures") return L("รูป", I.textures, V.textures);
    if (parent === "geometry") return L("โมเดล", I.geometries, V.geometries);
    if (parent === "animations") return L("อนิเมชัน", I.animations, I.controllers, V.animations);
    if (last === "render_controllers" || parent === "render_controllers") return L("render controller", I.render_controllers, BUILTIN.render_controllers);
    if (parent === "materials") return L("material", BUILTIN.materials);
    if (parent === "particle_effects") return L("พาร์ติเคิล", I.particles, V.particles);
    if (parent === "sound_effects") return L("เสียง", I.sounds, V.sounds);
    if (last === "animate" || parent === "animate") return null;
  }
  if (kind === "atlas" && path.includes("textures")) return L("รูป", I.textures, V.textures);
  if (kind === "particle" && last === "texture") return L("รูป", I.textures, V.textures);
  if (kind === "sound_definitions" && (last === "name" || (path.includes("sounds") && typeof last === "number"))) {
    const files = (App.tree || []).filter((f) => !f.dir && /^RP\/sounds\/.+\.(ogg|wav|fsb)$/i.test(f.path)).map((f) => f.path.slice(3).replace(/\.[^.]+$/, ""));
    return L("ไฟล์เสียง", files);
  }
  if (kind === "animation" && (parent === "sound_effects" || last === "effect") && path.includes("sound_effects")) return L("เสียง", I.sounds, V.sounds);
  if ((kind === "animation" || kind === "animation_controller") && path.includes("particle_effects")) return L("พาร์ติเคิล", I.particles, V.particles);
  if (kind === "animation_controller" && path.includes("animations")) return L("อนิเมชัน", I.animations, I.controllers, V.animations);
  if (["item", "name", "result", "output", "input", "items"].includes(last) || ["key", "ingredients"].includes(parent) || parent === "items") {
    if (["recipe", "loot_table"].includes(kind) || last === "item" || last === "items" || parent === "items") return L("ไอเทม", I.items, V.items);
  }
  if (last === "effect" || parent === "effects") return L("เอฟเฟกต์", V.effects);
  if (["entity_type", "entity", "spawn_entity"].includes(last)) return L("เอนทิตี้", I.entities, V.entities);
  if (last === "table" && path.includes("minecraft:loot")) {
    return L("ตารางของดรอป", (App.tree || []).filter((f) => !f.dir && f.path.startsWith("BP/loot_tables/")).map((f) => f.path.slice(3)));
  }
  return null;
}

function molangItems(partial, model) {
  const m = partial.match(/(?:^|[^\w.])(q|query|v|variable|c|context|t|temp|math)\.(\w*)$/i);
  if (!m) return null;
  const ns = m[1].toLowerCase();
  let list = [];
  if (ns === "q" || ns === "query") list = (App.vanilla?.molang || []).map((n) => ({ n, d: MOLANG_TH[n] }));
  else if (ns === "math") list = BUILTIN.math.map((n) => ({ n }));
  else if (ns === "c" || ns === "context") list = BUILTIN.context.map((n) => ({ n }));
  else {
    const seen = new Set();
    for (const mm of model.getValue().matchAll(/\b(?:v|variable|t|temp)\.(\w+)/g)) seen.add(mm[1]);
    list = [...seen].map((n) => ({ n }));
  }
  return { typed: m[2], ns, list };
}

/* ---------- ลงทะเบียนกับ Monaco ---------- */
function registerIntellisense() {
  const K = monaco.languages.CompletionItemKind;

  monaco.languages.registerCompletionItemProvider("json", {
    triggerCharacters: ['"', ".", ":", "/"],
    provideCompletionItems(model, pos) {
      if (!Settings.ext.addonIds && !Settings.ext.molang) return { suggestions: [] };
      const text = model.getValue();
      const ctx = jsonContext(text, model.getOffsetAt(pos));
      if (!ctx.inString) return { suggestions: [] };
      const lineStart = { lineNumber: pos.lineNumber, column: pos.column - ctx.partial.length };
      // Molang ในค่าที่เป็นข้อความ
      if (Settings.ext.molang && !ctx.inKey) {
        const mo = molangItems(ctx.partial, model);
        if (mo) {
          const range = new monaco.Range(pos.lineNumber, pos.column - mo.typed.length, pos.lineNumber, pos.column);
          return { suggestions: mo.list.slice(0, 600).map((x, i) => ({
            label: x.n, kind: mo.ns.startsWith("math") ? K.Function : mo.ns.startsWith("q") ? K.Property : K.Variable,
            insertText: x.n, range, detail: `Molang ${mo.ns}.${x.n}`, documentation: x.d || "", sortText: String(i).padStart(4, "0"),
          })) };
        }
      }
      if (!Settings.ext.addonIds || ctx.inKey) return { suggestions: [] };
      const { kind } = detectKind(model.uri.path.slice(1), text);
      const got = idsFor(kind, ctx, model.uri.path);
      if (!got || !got.items.length) return { suggestions: [] };
      const range = new monaco.Range(lineStart.lineNumber, lineStart.column, pos.lineNumber, pos.column);
      const mine = new Set([...(App.ids ? Object.values(App.ids).flat() : [])]);
      return { suggestions: got.items.slice(0, 3000).map((v) => ({
        label: v, kind: mine.has(v) ? K.Reference : K.Value, insertText: v, range, filterText: v,
        detail: `${got.label} · ${mine.has(v) ? "ในแพ็กนี้" : "ของเกม"}`, sortText: (mine.has(v) ? "0" : "1") + v,
      })) };
    },
  });

  // สคริปต์: ชื่อในข้อความตามฟังก์ชันที่เรียก (spawnParticle("…"), playSound("…"), addEffect("…") ฯลฯ)
  const JS_ARGS = {
    spawnParticle: ["พาร์ติเคิล", (V, I) => [I.particles, V.particles]], playSound: ["เสียง", (V, I) => [I.sounds, V.sounds]],
    addEffect: ["เอฟเฟกต์", (V) => [V.effects]], removeEffect: ["เอฟเฟกต์", (V) => [V.effects]], getEffect: ["เอฟเฟกต์", (V) => [V.effects]],
    spawnEntity: ["เอนทิตี้", (V, I) => [I.entities, V.entities]], ItemStack: ["ไอเทม", (V, I) => [I.items, V.items]],
    spawnItem: ["ไอเทม", (V, I) => [I.items, V.items]], getComponent: ["คอมโพเนนต์", () => [BUILTIN.components]],
    hasComponent: ["คอมโพเนนต์", () => [BUILTIN.components]], playAnimation: ["อนิเมชัน", (V, I) => [I.animations, V.animations]],
    setType: ["บล็อก", (V, I) => [I.blocks, V.blocks]], hasTag: ["แท็ก", () => [[]]],
  };
  for (const lang of ["javascript", "typescript"]) {
    monaco.languages.registerCompletionItemProvider(lang, {
      triggerCharacters: ['"', "'", "`"],
      provideCompletionItems(model, pos) {
        if (!Settings.ext.addonIds) return { suggestions: [] };
        const line = model.getLineContent(pos.lineNumber).slice(0, pos.column - 1);
        let m = line.match(/(\w+)\s*\(\s*["'`]([^"'`]*)$/);
        let label, lists;
        if (m && JS_ARGS[m[1]]) {
          [label, lists] = [JS_ARGS[m[1]][0], JS_ARGS[m[1]][1](App.vanilla || {}, App.ids || {})];
        } else if ((m = line.match(/typeId\s*[!=]==?\s*["'`]([^"'`]*)$/))) {
          label = "ชนิด"; lists = [App.ids?.items, App.ids?.entities, App.ids?.blocks, App.vanilla?.items, App.vanilla?.entities];
          m = [null, null, m[1]];
        } else return { suggestions: [] };
        const partial = m[2];
        const range = new monaco.Range(pos.lineNumber, pos.column - partial.length, pos.lineNumber, pos.column);
        const items = [...new Set(lists.flat().filter(Boolean))];
        return { suggestions: items.slice(0, 3000).map((v) => ({ label: v, kind: K.Value, insertText: v, range, detail: label })) };
      },
    });
  }
}
