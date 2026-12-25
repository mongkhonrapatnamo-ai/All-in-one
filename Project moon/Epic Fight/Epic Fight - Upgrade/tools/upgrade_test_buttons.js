// upgrade_test_buttons.js — (R2-P, 13 Nov) test harness for BP/scripts/upgrade/buttons.js (hotbar slots = skill buttons)
//   node tools/upgrade_test_buttons.js [pack]        exit 1 if a test fails
// Same idea as tools/upgrade_test.js: BP/scripts is copied to a temp folder, "@minecraft/server" is swapped for a
// mock (here with a real-ish inventory: ItemStack, container, selectedSlotIndex, slot-change after-event) and the
// REAL main.js is loaded, so a button press travels through the shipped core.js cast() path.
// Nothing is written inside the pack; the temp copy is removed at the end.
// The mock only proves the logic — it says nothing about how the real client draws / times a slot change.
const fs = require('fs');
const os = require('os');
const path = require('path');
const { pathToFileURL } = require('url');

const PACK = (process.argv[2] || path.join(__dirname, '..', 'EpicFight - YKatana - Scythe'));
const SRC = path.join(PACK, 'BP', 'scripts');
const TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'mbu_btn_'));

// ---------------------------------------------------------------- helpers for the pack's JSON-with-comments
function strip(s) {
  let out = '', i = 0, inStr = false, esc = false;
  while (i < s.length) {
    const c = s[i];
    if (inStr) { out += c; if (esc) esc = false; else if (c === '\\') esc = true; else if (c === '"') inStr = false; i++; continue; }
    if (c === '"') { inStr = true; out += c; i++; continue; }
    if (c === '/' && s[i + 1] === '/') { while (i < s.length && s[i] !== '\n') i++; continue; }
    if (c === '/' && s[i + 1] === '*') { i += 2; while (i < s.length && !(s[i] === '*' && s[i + 1] === '/')) i++; i += 2; continue; }
    out += c; i++;
  }
  return out;
}
const readJson = (f) => JSON.parse(strip(fs.readFileSync(f, 'utf8').replace(/^﻿/, '')));
function walk(dir, ext, out = []) {
  if (!fs.existsSync(dir)) return out;
  for (const d of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, d.name);
    if (d.isDirectory()) walk(p, ext, out); else if (d.name.endsWith(ext)) out.push(p);
  }
  return out;
}
/** every item the behaviour pack registers: id -> components */
const ITEMS = {};
for (const f of walk(path.join(PACK, 'BP', 'items'), '.json')) {
  const it = readJson(f)['minecraft:item'];
  if (it) ITEMS[it.description.identifier] = { file: f, description: it.description, components: it.components ?? {} };
}

// ---------------------------------------------------------------- 1. temp copy with rewritten imports
const imported = new Set();
function copyTree(from, to) {
  fs.mkdirSync(to, { recursive: true });
  for (const d of fs.readdirSync(from, { withFileTypes: true })) {
    const a = path.join(from, d.name), b = path.join(to, d.name);
    if (d.isDirectory()) { copyTree(a, b); continue; }
    if (!d.name.endsWith('.js')) continue;
    let s = fs.readFileSync(a, 'utf8');
    for (const m of s.matchAll(/import\s*\{([^}]*)\}\s*from\s*["']@minecraft\/server["']/g)) {
      for (const n of m[1].split(',')) { const k = n.trim().split(/\s+as\s+/)[0].trim(); if (k) imported.add(k); }
    }
    const rel = path.relative(path.dirname(b), path.join(TMP, 'mc_mock.js')).replace(/\\/g, '/');
    s = s.replace(/(["'])@minecraft\/server\1/g, `"${rel.startsWith('.') ? rel : './' + rel}"`);
    s = s.replace(/((?:from|import)\s*["'])(\.{1,2}\/[^"']+?)(["'])/g, (all, p, spec, q) => (spec.endsWith('.js') ? all : `${p}${spec}.js${q}`));
    fs.writeFileSync(b, s);
  }
}
copyTree(SRC, TMP);
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}');

// ---------------------------------------------------------------- 2. the @minecraft/server mock
const KNOWN = ['world', 'system', 'EquipmentSlot', 'EntityDamageCause', 'MolangVariableMap', 'InputPermissionCategory', 'ItemStack', 'ItemLockMode'];
const extra = [...imported].filter((n) => !KNOWN.includes(n));
fs.writeFileSync(path.join(TMP, 'mc_mock.js'), `
const stub = (name) => new Proxy(function () {}, {
  get: (t, k) => (k === Symbol.toPrimitive ? () => name : typeof k === 'symbol' ? undefined : String(k)),
  construct: () => ({}), apply: () => undefined,
});
const bus = (store) => new Proxy({}, { get: (_, name) => ({
  subscribe: (fn) => { (store[name] ??= []).push(fn); return fn; },
  unsubscribe: (fn) => { const l = store[name] ?? []; const i = l.indexOf(fn); if (i >= 0) l.splice(i, 1); },
}) });
export const mc = {
  tickNow: 0, intervals: [], waits: [], after: {}, before: {}, sysAfter: {}, players: [], errors: [], queue: [],
  items: new Set(),                       // registered custom item ids (filled by the harness from BP/items)
  emit(name, ev) { for (const fn of mc.after[name] ?? []) fn(ev); },
  emitSys(name, ev) { for (const fn of mc.sysAfter[name] ?? []) fn(ev); },
  async tick(n = 1) {
    for (let i = 0; i < n; i++) {
      mc.tickNow++;
      for (const it of [...mc.intervals]) {
        if ((mc.tickNow - it.from) % it.every !== 0) continue;
        try { it.fn(); } catch (e) { mc.errors.push(e); }
      }
      for (const w of mc.waits.filter((x) => x.at <= mc.tickNow)) { mc.waits.splice(mc.waits.indexOf(w), 1); w.done(); }
      while (mc.queue.length) { const q = mc.queue.shift(); try { mc.emit(q.name, q.ev); } catch (e) { mc.errors.push(e); } }   // late after-events
      await new Promise((r) => setImmediate(r));
    }
  },
};
export const system = {
  get currentTick() { return mc.tickNow; },
  runInterval(fn, every = 1) { const it = { fn, every: Math.max(1, every), from: mc.tickNow }; mc.intervals.push(it); return it; },
  runTimeout(fn, t = 1) { mc.waits.push({ at: mc.tickNow + Math.max(1, t), done: fn }); },
  run(fn) { mc.waits.push({ at: mc.tickNow + 1, done: fn }); },
  clearRun() {},
  waitTicks(t) { return new Promise((done) => mc.waits.push({ at: mc.tickNow + Math.max(1, t), done })); },
  afterEvents: bus(mc.sysAfter), beforeEvents: bus({}),
};
export const world = {
  afterEvents: bus(mc.after), beforeEvents: bus(mc.before),
  getPlayers: () => mc.players.filter((p) => p.isValid), getAllPlayers: () => mc.players.filter((p) => p.isValid),
  getDimension: () => undefined, getDynamicProperty: () => undefined, setDynamicProperty() {}, sendMessage() {},
};
export const EquipmentSlot = { Mainhand: 'Mainhand', Offhand: 'Offhand', Head: 'Head', Chest: 'Chest', Legs: 'Legs', Feet: 'Feet' };
export const EntityDamageCause = new Proxy({}, { get: (_, k) => String(k) });
export const InputPermissionCategory = { Movement: 'Movement', Camera: 'Camera' };
export const ItemLockMode = { none: 'none', inventory: 'inventory', slot: 'slot' };
export class ItemStack {
  constructor(typeId, amount = 1) {
    if (typeof typeId !== 'string' || !(typeId.startsWith('minecraft:') || mc.items.has(typeId))) throw new Error('unknown item ' + typeId);
    this.typeId = typeId; this.amount = amount; this.lockMode = 'none'; this.keepOnDeath = false; this.lore = [];
  }
  get maxAmount() { return mc.maxStack?.[this.typeId] ?? 64; }
  clone() { const c = new ItemStack(this.typeId, this.amount); c.lockMode = this.lockMode; c.keepOnDeath = this.keepOnDeath; c.lore = [...this.lore]; return c; }
  getLore() { return [...this.lore]; }
  setLore(l) { if ((l ?? []).length > 20) throw new Error('lore: too many lines'); this.lore = [...(l ?? [])]; }
}
export class MolangVariableMap { constructor() { this.vars = {}; } setFloat(k, v) { this.vars[k] = v; } setVector3(k, v) { this.vars[k] = v; } setColorRGB(k, v) { this.vars[k] = v; } setColorRGBA(k, v) { this.vars[k] = v; } setSpeedAndDirection(k, s, d) { this.vars[k] = [s, d]; } }
${extra.map((n) => `export const ${n} = stub(${JSON.stringify(n)});`).join('\n')}
`);

// ---------------------------------------------------------------- 3. fake world objects
let uid = 0;
let MC, ItemStack;
function lenient(obj) {
  return new Proxy(obj, { get: (t, k) => (k in t ? t[k] : (typeof k === 'symbol' || k === 'then' ? undefined : () => undefined)) });
}
function makeDim() {
  const dim = {
    id: 'minecraft:overworld', particles: [], sounds: [], solid: () => false,
    spawnParticle(id, loc, vars) { dim.particles.push({ id, loc, vars: vars?.vars }); },
    playSound(id, loc, opt) { dim.sounds.push({ id, loc, opt }); },
    getEntities: () => [], getPlayers: () => [],
    getBlock: () => ({ isAir: true, isLiquid: false, isSolid: false }),
  };
  return lenient(dim);
}
/**
 * player with a 36-slot inventory (0-8 = hotbar). hotbar: { slot: typeId }.
 * p.user(slot)  = the CLIENT selects a slot (tap / number key / wheel step)
 * p.writes      = every container write { slot, before, after } (to prove player items are never overwritten)
 * p.tagLog      = every tag added;  p.swallow = true keeps mbc_* tags away from core.js (the real skill does not run)
 */
function makePlayer(dim, hotbar = {}, sel = 0) {
  const p = {
    id: `p${++uid}`, typeId: 'minecraft:player', name: 'Tester', isValid: true, dimension: dim, location: { x: 0, y: 64, z: 0 },
    hp: 20, tags: new Set(), dyn: new Map(), effects: [], bars: [], commands: [], teleports: [], props: {}, messages: [],
    isSneaking: false, isSprinting: false, isOnGround: true, isJumping: false, isFalling: false, isInWater: false,
    isClimbing: false, isFlying: false, isGliding: false, isSwimming: false,
    inv: new Array(36).fill(undefined), offhand: undefined, _sel: sel, writes: [], selSets: [], tagLog: [], swallow: false,
    inputMode: 'Touch', gameMode: 'Survival',
    getVelocity: () => ({ x: 0, y: 0, z: 0 }), clearVelocity() {}, applyImpulse() {}, applyKnockback() {}, applyDamage: () => true,
    getHeadLocation: () => ({ x: p.location.x, y: p.location.y + 1.6, z: p.location.z }),
    hasTag: (t) => p.tags.has(t),
    addTag: (t) => { p.tagLog.push(t); if (!(p.swallow && t.startsWith('mbc_'))) p.tags.add(t); return true; },
    removeTag: (t) => p.tags.delete(t), getTags: () => [...p.tags],
    getDynamicProperty: (k) => p.dyn.get(k), setDynamicProperty: (k, v) => (v === undefined ? p.dyn.delete(k) : p.dyn.set(k, v)),
    addEffect() {}, getEffect: () => undefined, removeEffect() {},
    getGameMode: () => p.gameMode,
    sendMessage: (m) => p.messages.push(m),
    onScreenDisplay: { setActionBar: (t) => p.bars.push({ tick: MC.tickNow, text: t }), setTitle() {}, updateSubtitle() {} },
    inputPermissions: { setPermissionCategory() {} },
    runCommand(c) { p.commands.push(c); return { successCount: 1 }; },
    getViewDirection: () => ({ x: 0, y: 0, z: 1 }), getRotation: () => ({ x: 0, y: 0 }),
    setProperty(k, v) { p.props[k] = v; }, getProperty: (k) => p.props[k],
    teleport(loc) { p.teleports.push({ ...loc }); p.location = { ...loc }; },
    playSound() {},
    user(slot) { const prev = p._sel; if (prev === slot) return; p._sel = slot; slotEvent(p, prev, slot); },
    hot: () => p.inv.slice(0, 9).map((x) => x?.typeId ?? ''),
    give(slot, typeId, amount = 1) { p.inv[slot] = typeId ? new ItemStack(typeId, amount) : undefined; },
  };
  const cont = {
    get size() { return p.inv.length; },
    get emptySlotsCount() { return p.inv.filter((x) => !x).length; },
    getItem: (i) => p.inv[i]?.clone(),
    setItem(i, it) { p.writes.push({ tick: MC.tickNow, slot: i, before: p.inv[i]?.typeId ?? '', after: it?.typeId ?? '', amount: it?.amount ?? 0 }); p.inv[i] = it ? it.clone() : undefined; },
    addItem(it) { const i = p.inv.findIndex((x) => !x); if (i < 0) return it; p.inv[i] = it.clone(); return undefined; },
  };
  const equip = {
    getEquipment: (slot) => (slot === 'Mainhand' ? p.inv[p._sel]?.clone() : slot === 'Offhand' ? p.offhand?.clone() : undefined),
    setEquipment(slot, it) { if (slot === 'Offhand') p.offhand = it ? it.clone() : undefined; else if (slot === 'Mainhand') cont.setItem(p._sel, it); },
  };
  p.getComponent = (n) => (/inventory$/.test(n) ? { container: cont } : /equippable$/.test(n) ? equip : /health$/.test(n) ? { currentValue: p.hp } : undefined);
  Object.defineProperty(p, 'selectedSlotIndex', {
    get: () => p._sel,
    set: (v) => { const prev = p._sel; p.selSets.push(v); if (prev === v) return; p._sel = v; slotEvent(p, prev, v); },
  });
  Object.defineProperty(p, 'inputInfo', { get: () => ({ lastInputModeUsed: p.inputMode }) });
  for (const [slot, id] of Object.entries(hotbar)) p.give(Number(slot), id);
  const proxy = lenient(p);
  p.self = proxy;
  return proxy;
}
/** how the engine delivers playerHotbarSelectedSlotChange: 'before' the tick's intervals, 'after' them, or 'none' */
let EVENTS = 'before';
function slotEvent(p, prev, cur) {
  if (EVENTS === 'none') return;
  const ev = { player: p.self, previousSlotSelected: prev, newSlotSelected: cur, itemStack: p.inv[cur]?.clone() };
  if (EVENTS === 'before') MC.emit('playerHotbarSelectedSlotChange', ev);
  else MC.queue.push({ name: 'playerHotbarSelectedSlotChange', ev });
}

// ---------------------------------------------------------------- 4. tiny test runner
const results = [];
let failed = 0;
async function test(name, fn) {
  try { await fn(); results.push(`  ok    ${name}`); }
  catch (e) { failed++; results.push(`  FAIL  ${name}\n        ${String(e && e.stack || e).split('\n').slice(0, 4).join('\n        ')}`); }
}
function eq(a, b, msg) { if (a !== b) throw new Error(`${msg ?? 'eq'}: got ${JSON.stringify(a)}, want ${JSON.stringify(b)}`); }
function same(a, b, msg) { const x = JSON.stringify(a), y = JSON.stringify(b); if (x !== y) throw new Error(`${msg ?? 'same'}: got ${x}, want ${y}`); }
function ok(v, msg) { if (!v) throw new Error(msg ?? 'expected truthy'); }
const url = (rel) => pathToFileURL(path.join(TMP, rel)).href;
const warnings = [];
const realWarn = console.warn;
console.warn = (...a) => { warnings.push(a.map(String).join(' ')); };

(async () => {
  const mock = await import(url('mc_mock.js'));
  MC = mock.mc; ItemStack = mock.ItemStack;
  for (const id of Object.keys(ITEMS)) MC.items.add(id);
  for (const id of ['mb:test_weapon', 'mb:test_combo']) MC.items.add(id);
  MC.maxStack = Object.fromEntries(Object.entries(ITEMS).map(([id, it]) => [id, it.components['minecraft:max_stack_size'] ?? 64]));

  const { CFG } = await import(url('upgrade/config.js'));
  const { BTN } = await import(url('upgrade/config_buttons.js'));
  const SHIPPED = JSON.parse(JSON.stringify(BTN.SKILLS));
  // two test weapons (cheap skills defined below) — added BEFORE buttons.js builds its table
  CFG.WEAPON_COLOR['mb:test_weapon'] = [1, 1, 1];
  CFG.WEAPON_COLOR['mb:test_combo'] = [1, 1, 1];
  BTN.SKILLS['mb:test_weapon'] = ['tst1', 'tst2', 'tst3'];
  BTN.SKILLS['mb:test_combo'] = [{ id: 'cmb1', tags: ['cmb_a', 'cmb_b'] }];

  let loadErr;
  try { await import(url('main.js')); } catch (e) { loadErr = e; }
  await test('main.js (all skills + upgrade + buttons) loads on the mock', () => { if (loadErr) throw loadErr; });
  if (loadErr) return finish();

  const core = await import(url('core.js'));
  const gauge = await import(url('upgrade/gauge.js'));
  const { hooks } = await import(url('upgrade/hooks.js'));
  const B = await import(url('upgrade/buttons.js'));
  const casts = [];
  core.defineSkill('tst1', { name: 'T1', cooldown: 12, lock: false, run: async () => { casts.push('tst1'); } });
  core.defineSkill('tst2', { name: 'T2', cooldown: 20, lock: false, run: async () => { casts.push('tst2'); } });
  core.defineSkill('tst3', { name: 'T3', cooldown: 75, lock: false, run: async () => { casts.push('tst3'); } });
  core.defineSkill('cmb1', { name: 'C1', cooldown: 5, lock: false, combo: ['cmb_a', 'cmb_b'], run: async () => { casts.push('cmb1'); } });

  const S = BTN.SLOT, IT = BTN.ITEM, TOK = new Set([...Object.values(IT), BTN.ULT_READY_ITEM]);
  const dim = makeDim();
  const settle = () => MC.tick(BTN.SCAN_EVERY + 2);
  const join = async (hotbar, sel = 0) => { const p = makePlayer(dim, hotbar, sel); MC.players.push(p); await settle(); return p; };
  const leave = async (p) => { p.isValid = false; MC.emit('playerLeave', { playerId: p.id }); await MC.tick(1); };
  const tokens = (p) => Object.fromEntries(p.hot().map((id, i) => [i, id]).filter(([, id]) => TOK.has(id)));
  const noHarm = (p) => p.writes.filter((w) => w.before && !TOK.has(w.before) && w.after !== w.before);
  const mbc = (p) => p.tagLog.filter((t) => t.startsWith('mbc_'));
  const all = [];
  const track = (p) => { all.push(p); return p; };

  // ================= static: files + the weapon -> skill table against the real code =================
  await test('token items: registered, stack 64, hidden from creative, icon + texture + name exist', () => {
    const tex = readJson(path.join(PACK, 'RP', 'textures', 'item_texture.json')).texture_data;
    const lang = fs.readFileSync(path.join(PACK, 'RP', 'texts', 'en_US.lang'), 'utf8');
    for (const id of TOK) {
      const it = ITEMS[id]; ok(it, `${id} missing in BP/items`);
      ok((it.components['minecraft:max_stack_size'] ?? 64) >= BTN.MAX_AMOUNT, `${id} max stack`);
      eq(it.description.menu_category?.category, 'none', `${id} creative category`);
      for (const bad of ['minecraft:block_placer', 'minecraft:digger', 'minecraft:damage', 'minecraft:food', 'minecraft:use_modifiers', 'minecraft:throwable', 'minecraft:entity_placer'])
        ok(!(bad in it.components), `${id} must not have ${bad}`);
      const icon = it.components['minecraft:icon']; const key = typeof icon === 'string' ? icon : icon?.textures?.default ?? icon?.texture;
      ok(tex[key], `${id}: icon ${key} not in item_texture.json`);
      ok(fs.existsSync(path.join(PACK, 'RP', tex[key].textures + '.png')), `${id}: ${tex[key].textures}.png missing`);
      const name = it.components['minecraft:display_name']?.value;
      ok(new RegExp(`^${name.replace(/[.:]/g, '\\$&')}=.+`, 'm').test(lang), `${id}: no "${name}=" line in en_US.lang`);
    }
    eq(ITEMS[BTN.ULT_READY_ITEM].components['minecraft:glint'], true, 'ready ultimate glints');
    for (const lines of Object.values(BTN.LORE)) for (const l of [...lines, ...BTN.LORE_TAIL]) ok(l.replace('%s', '9').length <= 50, `lore line too long: ${l}`);
    eq(new Set(Object.values(S)).size, Object.keys(S).length, 'one slot per button');
  });
  await test('weapon -> skill table = mb_input.ac.json (click / hold / jump order) = lore.js = registered skills', () => {
    const ac = readJson(path.join(PACK, 'BP', 'animation_controllers', 'mb_input.ac.json')).animation_controllers['controller.animation.mb_input'].states;
    const fromAc = {};
    for (const tr of ac.default.transitions) {
      for (const [stateName, cond] of Object.entries(tr)) {
        const tag = (ac[stateName].on_entry ?? []).map((c) => /tag @s add mbc_(\w+)/.exec(c)?.[1]).find(Boolean);
        if (!tag) continue;                                             // sh_block / bw_draw: no skill
        const weapon = /'(mb:[a-z_0-9]+)'\)/.exec(cond)[1];
        const order = /attack_time \?\? 0\.0\) > 0\.0/.test(cond) ? 0 : /(^|[^!])q\.is_using_item/.test(cond) ? 1 : /(^|[^!])q\.is_jumping/.test(cond) ? 2 : -1;
        ok(order >= 0, `unknown input for ${stateName}`);
        (fromAc[weapon] ??= [])[order] = tag;
      }
    }
    const lore = fs.readFileSync(path.join(SRC, 'lore.js'), 'utf8');
    for (const [weapon, list] of Object.entries(SHIPPED)) {
      ok(Object.prototype.hasOwnProperty.call(CFG.WEAPON_COLOR, weapon), `${weapon} is not an Epic Fight weapon (config.js WEAPON_COLOR)`);
      const ids = list.map((e) => (typeof e === 'string' ? e : e.id));
      same(ids, (fromAc[weapon] ?? []).filter(Boolean), `${weapon} vs mb_input.ac.json`);
      const at = lore.indexOf(`["${weapon}", {`);
      let loreIds = [];
      if (at >= 0) {
        const block = lore.slice(at, lore.indexOf('\n    }],', at));
        loreIds = [...block.slice(block.lastIndexOf('skills: [')).matchAll(/id: "(\w+)"/g)].map((m) => m[1]);
      }
      same(ids, loreIds, `${weapon} vs lore.js`);
      for (const id of ids) ok(core.cooldownOf(id) > 0, `${id} is not registered with defineSkill`);
    }
    for (const w of Object.keys(CFG.WEAPON_COLOR)) ok(w in BTN.SKILLS, `${w}: Epic Fight weapon without a row in BTN.SKILLS`);
    for (const w of Object.keys(fromAc)) ok(w in SHIPPED, `${w}: has inputs in mb_input.ac.json but no row in BTN.SKILLS`);
  });

  // ================= tokens in / out =================
  let P;
  await test('placement: only EMPTY button slots, locked in slot + kept on death, player item untouched', async () => {
    P = track(await join({ 0: 'mb:axe', [S.s2]: 'minecraft:dirt', 20: 'minecraft:stone' }));
    same(tokens(P), { [S.s1]: IT.s1, [S.ult]: IT.ult, [S.dodge]: IT.dodge });
    eq(P.inv[S.s2].typeId, 'minecraft:dirt'); eq(P.inv[20].typeId, 'minecraft:stone');
    for (const i of [S.s1, S.ult, S.dodge]) { eq(P.inv[i].lockMode, 'slot'); eq(P.inv[i].keepOnDeath, true); eq(P.inv[i].amount, 1); ok(P.inv[i].lore.length > 0); }
    eq(P.writes.filter((w) => w.slot === S.s2).length, 0, 'the occupied slot was never written');
    P.give(S.s2, undefined); await settle();
    eq(P.inv[S.s2].typeId, IT.s2, 'slot freed by the player -> button appears');
    await leave(P);
  });
  await test('never under the cursor: the selected slot gets its button after the player moves away', async () => {
    const p = track(await join({ 0: 'mb:axe' }, S.s1));
    ok(!(S.s1 in tokens(p)), 'no token under the selection'); eq(Object.keys(tokens(p)).length, 3);
    p.user(0); await settle();
    eq(Object.keys(tokens(p)).length, 4); eq(mbc(p).length, 0, 'nothing fired');
    await leave(p);
  });
  await test('only useful buttons: bow = no ultimate, lance = dodge only, no weapon = none', async () => {
    const bow = track(await join({ 0: 'mb:bow' }));
    same(tokens(bow), { [S.s1]: IT.s1, [S.s2]: IT.s2, [S.dodge]: IT.dodge });
    const lance = track(await join({ 3: 'mb:lance' }));
    same(tokens(lance), { [S.dodge]: IT.dodge });
    const none = track(await join({ 0: 'minecraft:diamond_sword', 1: 'mb:demon_spell' }));
    same(tokens(none), {}); eq(none.writes.length, 0, 'inventory never written');
    lance.give(4, 'mb:axe'); await settle();
    eq(Object.keys(tokens(lance)).length, 4, 'axe added -> all four');
    await leave(bow); await leave(lance); await leave(none);
  });
  await test('weapon leaves the hotbar (moved / dropped / lost on death) -> every token removed, items kept', async () => {
    const p = track(await join({ 0: 'mb:axe', 1: 'minecraft:bread' }));
    eq(Object.keys(tokens(p)).length, 4);
    p.give(0, undefined); p.give(15, 'mb:axe');                       // weapon moved to the backpack
    await settle();
    same(tokens(p), {}); eq(p.inv[1].typeId, 'minecraft:bread'); eq(p.inv[15].typeId, 'mb:axe');
    p.give(2, 'mb:axe'); await settle();
    eq(Object.keys(tokens(p)).length, 4, 'back in the hotbar -> buttons back');
    await leave(p);
  });
  await test('strays / duplicates anywhere (other hotbar slot, backpack, offhand) are removed; spectator gets none', async () => {
    const p = makePlayer(dim, { 0: 'mb:axe', 2: IT.s1, [S.s1]: IT.dodge, 25: IT.ult, 30: BTN.ULT_READY_ITEM }); track(p);
    p.offhand = new ItemStack(IT.s2, 3);
    MC.players.push(p); await MC.tick(BTN.STRAY_EVERY + BTN.SCAN_EVERY + 2);
    same(tokens(p), { [S.s1]: IT.s1, [S.s2]: IT.s2, [S.ult]: IT.ult, [S.dodge]: IT.dodge });
    eq(p.inv[2], undefined); eq(p.inv[25], undefined); eq(p.inv[30], undefined); eq(p.offhand, undefined);
    p.gameMode = 'Spectator'; await settle(); same(tokens(p), {});
    p.gameMode = 'Creative'; await settle(); eq(Object.keys(tokens(p)).length, 4, 'creative keeps the buttons');
    await leave(p);
  });

  // ================= press =================
  /** press a button the way a client does and run the ticks the script may need */
  const press = async (p, kind) => { p.user(S[kind]); await MC.tick(1 + BTN.EVENT_WAIT); await MC.tick(BTN.PRESS_GAP); };
  for (const timing of ['before', 'after', 'none']) {
    await test(`press (slot event ${timing}): bounce back to the weapon + exactly the right tag, for every weapon and button`, async () => {
      EVENTS = timing;
      const keep = BTN.EVENT_WAIT; if (timing === 'none') BTN.EVENT_WAIT = 0;     // = what the script does when the event is missing
      for (const [weapon, list] of Object.entries(SHIPPED)) {
        const p = track(await join({ 1: weapon }, 1)); p.swallow = true;
        for (const [i, kind] of ['s1', 's2', 'ult'].entries()) {
          const want = list[i];
          if (!(S[kind] in tokens(p))) { ok(!want, `${weapon}: button ${kind} missing`); continue; }
          p.tagLog.length = 0;
          p.user(S[kind]);
          await MC.tick(1 + BTN.EVENT_WAIT);
          eq(p._sel, 1, `${weapon} ${kind}: selection back on the weapon`);
          same(mbc(p), want ? [`mbc_${typeof want === 'string' ? want : want.id}`] : [], `${weapon} ${kind}`);
          await MC.tick(BTN.PRESS_GAP);
        }
        eq(noHarm(p).length, 0); await leave(p);
      }
      BTN.EVENT_WAIT = keep; EVENTS = 'before';
    });
  }
  await test('press goes through the real core.cast(): skill runs once, cooldown starts, old tag input still works', async () => {
    P = track(await join({ 0: 'mb:test_weapon', 1: 'minecraft:bread' }));
    casts.length = 0;
    await press(P, 's1'); await MC.tick(2);
    same(casts, ['tst1']); eq(P._sel, 0); ok(core.cooldownLeft(P, 'tst1') > 11);
    await press(P, 's1'); await MC.tick(2);
    same(casts, ['tst1'], 'on cooldown: not cast again');
    P.addTag('mbc_tst2'); await MC.tick(2);                               // = Sneak + Hold through mb_input.ac.json
    same(casts, ['tst1', 'tst2'], 'old input path untouched');
  });
  await test('ignored when the slot selected before holds no Epic Fight weapon: bounce only', async () => {
    P.user(1); await MC.tick(2);                                          // bread in hand
    casts.length = 0; P.tagLog.length = 0;
    await press(P, 'ult');
    eq(P._sel, 1, 'back on the bread'); eq(mbc(P).length, 0); eq(casts.length, 0);
    P.user(4); await MC.tick(2);                                          // empty hand
    await press(P, 'dodge'); eq(P._sel, 4); eq(mbc(P).length, 0);
    P.user(0); await MC.tick(2);
  });
  await test('combo-style entry { id, tags: [a, b] }: both tags in one tick -> core combo path casts it', async () => {
    const p = track(await join({ 0: 'mb:test_combo' }));
    casts.length = 0;
    await press(p, 's1'); await MC.tick(2);
    same(mbc(p), ['mbc_cmb_a', 'mbc_cmb_b']); same(casts, ['cmb1']);
    await leave(p);
  });

  // ================= cooldown numbers =================
  await test('cooldown -> stack amount (ceil seconds, >= 2 while cooling, 1 = ready, capped 64), written only on change', async () => {
    await MC.tick(BTN.AMOUNT_EVERY + 2);
    // the number is refreshed every AMOUNT_EVERY ticks -> it may still show the second that ended up to that long ago
    const shows = (kind, id) => { const left = core.cooldownLeft(P, id), a = P.inv[S[kind]].amount;
      ok(a === Math.ceil(left) || a === Math.ceil(left + BTN.AMOUNT_EVERY / 20), `${kind}: shows ${a}, ${left.toFixed(2)} s left`); };
    shows('s1', 'tst1'); shows('s2', 'tst2'); eq(P.inv[S.ult].amount, 1, 'ultimate ready');
    P.writes.length = 0;
    await MC.tick(100);                                                    // 5 s
    shows('s1', 'tst1');
    const w1 = P.writes.filter((w) => w.slot === S.s1).length;
    ok(w1 >= 4 && w1 <= 6, `one write per second, got ${w1} in 5 s`);
    eq(P.writes.filter((w) => w.slot === S.ult || w.slot === S.dodge).length, 0, 'unchanged buttons are not rewritten');
    P.dyn.set('mb:cd_tst1', MC.tickNow + 12); await MC.tick(BTN.AMOUNT_EVERY + 1);
    eq(P.inv[S.s1].amount, 2, 'last second still shows a number');
    await MC.tick(20); eq(P.inv[S.s1].amount, 1, 'ready: no number');
    casts.length = 0; await press(P, 'ult'); await MC.tick(BTN.AMOUNT_EVERY + 2);
    same(casts, ['tst3']); eq(P.inv[S.ult].amount, BTN.MAX_AMOUNT, '75 s is capped to the stack size');
    eq(P.inv[S.ult].lockMode, 'slot', 'still locked after rewrites'); eq(noHarm(P).length, 0);
  });
  await test('numbers follow the weapon in hand; a token that vanished is not written back over a player item', async () => {
    P.give(3, 'mb:axe'); await settle();
    P.user(3); await MC.tick(BTN.AMOUNT_EVERY * 2 + 2);
    eq(P.inv[S.ult].amount, 1, 'axe3 is ready'); eq(P.inv[S.s2].amount, 1);
    P.user(0); await MC.tick(BTN.AMOUNT_EVERY * 2 + 2);
    eq(P.inv[S.ult].amount, BTN.MAX_AMOUNT, 'back to the test weapon');
    // the token is cleared and the player drops a block there between two scans (e.g. /clear + pick-up)
    P.give(S.s2, 'minecraft:cobblestone', 5); P.dyn.set('mb:cd_tst2', MC.tickNow + 400);
    await MC.tick(BTN.SCAN_EVERY + BTN.AMOUNT_EVERY + 2);
    eq(P.inv[S.s2].typeId, 'minecraft:cobblestone'); eq(P.inv[S.s2].amount, 5); eq(noHarm(P).length, 0);
    P.give(S.s2, undefined); P.give(3, undefined); await settle();
  });
  await test('ultimate: gauge full -> glowing token, castable through the bypass although on cooldown, then normal again', async () => {
    ok(core.cooldownLeft(P, 'tst3') > 60);
    gauge.setGauge(P, CFG.GAUGE.MAX); await MC.tick(BTN.AMOUNT_EVERY + 1);
    eq(P.inv[S.ult].typeId, BTN.ULT_READY_ITEM); eq(P.inv[S.ult].amount, CFG.GAUGE.MODE === 'bypass' ? 1 : BTN.MAX_AMOUNT);
    eq(P.inv[S.ult].lockMode, 'slot');
    casts.length = 0; await press(P, 'ult'); await MC.tick(BTN.AMOUNT_EVERY + 2);
    if (CFG.GAUGE.MODE === 'bypass') { same(casts, ['tst3'], 'bypass cast'); eq(gauge.gaugeOf(P), 0, 'gauge consumed'); }
    eq(P.inv[S.ult].typeId, IT.ult, 'glow gone'); eq(P.inv[S.ult].amount, BTN.MAX_AMOUNT);
    gauge.setGauge(P, CFG.GAUGE.MAX); P.dyn.delete('mb:cd_tst3'); await MC.tick(BTN.AMOUNT_EVERY + 1);
    eq(P.inv[S.ult].typeId, BTN.ULT_READY_ITEM, 'full + ready also glows'); eq(P.inv[S.ult].amount, 1);
    gauge.setGauge(P, 0); await MC.tick(BTN.AMOUNT_EVERY + 1); eq(P.inv[S.ult].typeId, IT.ult);
  });

  // ================= dodge =================
  await test('dodge button: hooks.requestDodge(player) once per press, missing hook = no-op, cooldown number', async () => {
    const before = hooks.requestDodge;
    hooks.requestDodge = undefined;
    await press(P, 'dodge'); eq(P._sel, 0, 'bounced'); eq(P.inv[S.dodge].amount, 1);
    const calls = [];
    hooks.requestDodge = (pl) => { calls.push(pl.id); return true; };
    await press(P, 'dodge');
    same(calls, [P.id]); eq(P._sel, 0);
    await MC.tick(BTN.AMOUNT_EVERY);
    if (hooks.dodgeCooldownLeft === undefined && CFG.DODGE.COOLDOWN > BTN.AMOUNT_EVERY + BTN.PRESS_GAP + 2) eq(P.inv[S.dodge].amount, 2, 'cooling down');
    await MC.tick(CFG.DODGE.COOLDOWN + BTN.AMOUNT_EVERY); eq(P.inv[S.dodge].amount, 1);
    hooks.requestDodge = () => false; await press(P, 'dodge'); await MC.tick(BTN.AMOUNT_EVERY); eq(P.inv[S.dodge].amount, 1, 'refused dodge: no number');
    hooks.requestDodge = () => { throw new Error('boom'); }; await press(P, 'dodge'); eq(P._sel, 0, 'a throwing hook does not break the bounce');
    hooks.requestDodge = before;
    warnings.splice(0, warnings.length, ...warnings.filter((w) => !/requestDodge/.test(w)));
  });

  // ================= wheel / devices =================
  await test('mouse wheel (keyboard+mouse): one step onto a button skips over the block, nothing fires', async () => {
    P.inputMode = 'KeyboardAndMouse';
    P.give(4, 'mb:axe'); await settle();
    P.user(4); await MC.tick(2);
    casts.length = 0; P.tagLog.length = 0;
    P.user(5); await MC.tick(1 + BTN.EVENT_WAIT);                          // wheel down from slot 5 -> 6 (s1)
    eq(P._sel, 0, 'jumped over 6-9 to slot 1'); eq(mbc(P).length, 0);
    P.user(6); await MC.tick(1 + BTN.EVENT_WAIT);                          // client was still scrolling from its old position
    eq(P._sel, 0, 'still skipping while the correction travels'); eq(mbc(P).length, 0);
    await MC.tick(BTN.SETTLE + 2);
    P.user(1); await MC.tick(2); P.user(0); await MC.tick(2);
    P.give(4, undefined); await settle();
  });
  await test('keyboard: number key (a jump of 2+ slots, or 1 <-> 9) presses; two wheel steps in one tick still skip', async () => {
    casts.length = 0; P.dyn.delete('mb:cd_tst2');
    P.user(S.s2); await MC.tick(1 + BTN.EVENT_WAIT); await MC.tick(2);     // key 7 from slot 1
    same(casts, ['tst2']); eq(P._sel, 0);
    const calls = []; const before = hooks.requestDodge; hooks.requestDodge = () => { calls.push(1); return false; };
    await MC.tick(BTN.SETTLE);
    P.user(8); await MC.tick(1 + BTN.EVENT_WAIT);                          // key 9 from slot 1 (wrap) = dodge on PC
    eq(calls.length, 1, 'slot 1 -> key 9 dodges'); eq(P._sel, 0);
    hooks.requestDodge = before;
    P.give(3, 'mb:axe'); await settle(); P.user(3); await MC.tick(2);
    P.tagLog.length = 0;
    P.user(4); P.user(5); await MC.tick(1 + BTN.EVENT_WAIT);               // fast wheel: 4 -> 5 -> 6 inside one tick
    eq(mbc(P).length, 0, 'seen step by step through the slot event'); eq(P._sel, 0);
    await MC.tick(BTN.SETTLE + 2); P.give(3, undefined); await settle(); P.user(0); await MC.tick(2);
  });
  await test('gamepad bumpers always skip (also across 1 <-> 9); touch presses the neighbour slot', async () => {
    P.inputMode = 'Gamepad';
    P.tagLog.length = 0;
    P.user(8); await MC.tick(1 + BTN.EVENT_WAIT);                          // LB from slot 1 wraps onto the dodge button
    eq(P._sel, 4, 'skipped backwards to slot 5'); eq(mbc(P).length, 0);
    await MC.tick(BTN.SETTLE + 2);
    P.inputMode = 'Touch';
    P.give(4, 'mb:test_weapon'); await settle(); P.user(4); await MC.tick(2);
    casts.length = 0; P.dyn.delete('mb:cd_tst1');
    await press(P, 's1'); await MC.tick(2);
    same(casts, ['tst1'], 'tap on the neighbour slot is a press'); eq(P._sel, 4);
    P.give(4, undefined); P.user(0); await settle();
  });

  // ================= on / off =================
  await test('/scriptevent mbu:buttons off | on | toggle: saved per player, tokens taken back, presses dead', async () => {
    const Q = track(await join({ 0: 'mb:axe' }));
    MC.emitSys('scriptEventReceive', { id: BTN.SCRIPT_EVENT, message: 'off', sourceEntity: P });
    same(tokens(P), {}, 'removed in the same tick'); eq(P.dyn.get(BTN.PROPERTY), false);
    eq(Object.keys(tokens(Q)).length, 4, 'other players keep theirs');
    ok(P.messages.length === 1);
    P.tagLog.length = 0; P.user(S.s1); await MC.tick(3);
    eq(P._sel, S.s1, 'a plain empty slot again'); eq(mbc(P).length, 0);
    await settle(); same(tokens(P), {}, 'stays off');
    P.user(0); await MC.tick(1);
    MC.emitSys('scriptEventReceive', { id: BTN.SCRIPT_EVENT, message: 'toggle', sourceEntity: P });
    eq(Object.keys(tokens(P)).length, 4); eq(P.dyn.get(BTN.PROPERTY), true);
    MC.emitSys('scriptEventReceive', { id: 'other:thing', message: 'off', sourceEntity: P });
    eq(Object.keys(tokens(P)).length, 4, 'foreign script events ignored');
    MC.emitSys('scriptEventReceive', { id: BTN.SCRIPT_EVENT, message: 'off' });       // console / command block: everyone
    same(tokens(P), {}); same(tokens(Q), {});
    // relog: the choice is read back from the dynamic property
    const dyn = new Map(Q.dyn); await leave(Q);
    const Q2 = makePlayer(dim, { 0: 'mb:axe' }); track(Q2); for (const [k, v] of dyn) Q2.dyn.set(k, v);
    MC.players.push(Q2); await settle();
    same(tokens(Q2), {}, 'still off after a relog');
    MC.emitSys('scriptEventReceive', { id: BTN.SCRIPT_EVENT, message: 'on' });
    eq(Object.keys(tokens(P)).length, 4); eq(Object.keys(tokens(Q2)).length, 4);
    await leave(Q2);
  });
  await test('joining with the cursor resting on a button (tokens saved from the last session): moved off, nothing fires', async () => {
    const p = makePlayer(dim, { 0: 'mb:test_weapon', [S.s1]: IT.s1, [S.s2]: IT.s2, [S.ult]: IT.ult, [S.dodge]: IT.dodge }, S.s2); track(p);
    MC.players.push(p); casts.length = 0;
    await settle(); await MC.tick(3);
    eq(p._sel, 0, 'moved to the weapon'); eq(mbc(p).length, 0); eq(casts.length, 0);
    eq(Object.keys(tokens(p)).length, 4);
    await leave(p);
  });
  await test('death / respawn: tokens stay (keepOnDeath), no press; weapon lost -> tokens leave', async () => {
    MC.emit('entityDie', { deadEntity: P, damageSource: {} });
    MC.emit('playerSpawn', { player: P, initialSpawn: false });
    await MC.tick(3);
    eq(Object.keys(tokens(P)).length, 4); eq(P._sel, 0);
    P.give(0, undefined);                                                // keepInventory off: the weapon dropped
    MC.emit('playerSpawn', { player: P, initialSpawn: false }); await MC.tick(2);
    same(tokens(P), {}, 'removed right after the respawn scan');
    P.give(0, 'mb:test_weapon'); await settle();
  });

  // ================= safety net =================
  await test('load: no inventory reads between scans; one hotbar scan per SCAN_EVERY, one full sweep per STRAY_EVERY', async () => {
    const cont = P.getComponent('inventory').container; const g = cont.getItem;
    let gets = 0; const perTick = [];
    cont.getItem = (i) => { gets++; return g(i); };
    P.writes.length = 0;
    for (let i = 0; i < 40; i++) { const before = gets; await MC.tick(1); perTick.push(gets - before); }
    cont.getItem = g;
    // lore.js reads all 36 slots once per 40 ticks; buttons: 4 hotbar scans (9 reads) of which 1 is a full sweep (+27),
    // plus ONE re-read of the slot before each number rewrite (never write blind)
    const rewrites = P.writes.filter((w) => TOK.has(w.after)).length;
    ok(gets <= 36 + 4 * 9 + 27 + rewrites, `inventory reads in 40 ticks: ${gets} (rewrites ${rewrites})`);
    const quiet = perTick.filter((n) => n === 0).length;                // busy ticks: 4 scans + 1 lore.js pass + the rewrites
    ok(quiet >= 40 - 5 - rewrites, `ticks without any inventory read: ${quiet} of 40 (rewrites ${rewrites})`);
  });
  await test('no player item was ever replaced or removed; the loops never threw; no buttons warning', async () => {
    for (const p of all) same(noHarm(p), [], `player ${p.id}`);
    await leave(P);
    await MC.tick(5);
    eq(MC.errors.length, 0, MC.errors.map(String).join(' | '));
    const mine = warnings.filter((w) => /buttons/.test(w));
    eq(mine.length, 0, mine.join(' | '));
  });
  finish();
})().catch((e) => { console.error(e); failed++; finish(); });

function finish() {
  console.warn = realWarn;
  console.log(results.join('\n'));
  const other = warnings.filter((w) => !/buttons/.test(w));
  if (other.length) console.log(`\n(${other.length} console.warn from other scripts on the mock, first: ${other[0].split('\n')[0].slice(0, 160)})`);
  try { fs.rmSync(TMP, { recursive: true, force: true }); } catch { }
  console.log(failed ? `\nupgrade_test_buttons: ${failed} FAILED of ${results.length}` : `\nupgrade_test_buttons: all ${results.length} tests passed`);
  process.exit(failed ? 1 : 0);
}
