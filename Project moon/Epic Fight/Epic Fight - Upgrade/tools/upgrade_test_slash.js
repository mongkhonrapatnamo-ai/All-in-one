// upgrade_test_slash.js - (R2-S) tests for BP/scripts/upgrade/slash.js (same harness as upgrade_test.js)
//   node tools/upgrade_test_slash.js [pack]        exit 1 if a test fails
// Copy of BP/scripts with a mocked @minecraft/server; the real main.js is loaded.
// written next to it (and adds ".js" to the relative imports so Node can load them), then imports the REAL
// main.js — so core.js / combo.js / lore.js / util.js and the upgrade modules run exactly as shipped.
// The mock drives ticks by hand: mc.tick(n) runs the runInterval callbacks and resolves waitTicks.
// Nothing is written inside the pack; the temp copy is removed at the end.
const fs = require('fs');
const os = require('os');
const path = require('path');
const { pathToFileURL } = require('url');

const PACK = (process.argv[2] || path.join(__dirname, '..', 'EpicFight - YKatana - Scythe'));
const SRC = path.join(PACK, 'BP', 'scripts');
const TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'mbu_test_'));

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
const KNOWN = ['world', 'system', 'EquipmentSlot', 'EntityDamageCause', 'MolangVariableMap', 'InputPermissionCategory'];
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
  tickNow: 0, intervals: [], waits: [], after: {}, before: {}, players: [], errors: [],
  emit(name, ev) { for (const fn of mc.after[name] ?? []) fn(ev); },
  async tick(n = 1) {
    for (let i = 0; i < n; i++) {
      mc.tickNow++;
      for (const it of [...mc.intervals]) {
        if ((mc.tickNow - it.from) % it.every !== 0) continue;
        try { it.fn(); } catch (e) { mc.errors.push(e); }
      }
      for (const w of mc.waits.filter((x) => x.at <= mc.tickNow)) { mc.waits.splice(mc.waits.indexOf(w), 1); w.done(); }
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
  afterEvents: bus({}), beforeEvents: bus({}),
};
export const world = {
  afterEvents: bus(mc.after), beforeEvents: bus(mc.before),
  getPlayers: () => mc.players.filter((p) => p.isValid), getAllPlayers: () => mc.players.filter((p) => p.isValid),
  getDimension: () => undefined, getDynamicProperty: () => undefined, setDynamicProperty() {}, sendMessage() {},
};
export const EquipmentSlot = { Mainhand: 'Mainhand', Offhand: 'Offhand', Head: 'Head', Chest: 'Chest', Legs: 'Legs', Feet: 'Feet' };
export const EntityDamageCause = new Proxy({}, { get: (_, k) => String(k) });
export const InputPermissionCategory = { Movement: 'Movement', Camera: 'Camera' };
export class MolangVariableMap { constructor() { this.vars = {}; } setFloat(k, v) { this.vars[k] = v; } setVector3(k, v) { this.vars[k] = v; } setColorRGB(k, v) { this.vars[k] = v; } setColorRGBA(k, v) { this.vars[k] = v; } setSpeedAndDirection(k, s, d) { this.vars[k] = [s, d]; } }
${extra.map((n) => `export const ${n} = stub(${JSON.stringify(n)});`).join('\n')}
`);

// ---------------------------------------------------------------- 3. fake world objects
let uid = 0;
/** unknown members answer with a no-op function, so the real skill loops can poke at the fake without crashing */
function lenient(obj) {
  return new Proxy(obj, { get: (t, k) => (k in t ? t[k] : (typeof k === 'symbol' || k === 'then' ? undefined : () => undefined)) });
}
function makeDim() {
  const dim = {
    id: 'minecraft:overworld', particles: [], sounds: [], solid: () => false,
    spawnParticle(id, loc, vars) { dim.particles.push({ id, loc, vars: vars?.vars }); },
    playSound(id, loc, opt) { dim.sounds.push({ id, loc, opt }); },
    getEntities: () => [], getPlayers: () => [],
    getBlock: (l) => (dim.solid(l) ? { isAir: false, isLiquid: false, isSolid: true } : { isAir: true, isLiquid: false, isSolid: false }),
  };
  return lenient(dim);
}
function makeEntity(dim, typeId, loc) {
  const e = {
    id: `e${++uid}`, typeId, isValid: true, dimension: dim, location: { ...loc },
    vel: { x: 0, y: 0, z: 0 }, hp: 20, impulses: [], cleared: 0, tags: new Set(), dyn: new Map(), effects: [],
    getVelocity: () => ({ ...e.vel }),
    clearVelocity() { e.vel = { x: 0, y: 0, z: 0 }; e.cleared++; },
    applyImpulse(v) { e.impulses.push({ ...v }); e.vel = { x: e.vel.x + v.x, y: e.vel.y + v.y, z: e.vel.z + v.z }; },
    applyKnockback(h, up) { e.vel = { x: e.vel.x + h.x, y: e.vel.y + up, z: e.vel.z + h.z }; },
    applyDamage() { return true; },
    getHeadLocation: () => ({ x: e.location.x, y: e.location.y + 1.6, z: e.location.z }),
    getComponent: (n) => (/health$/.test(n) ? { currentValue: e.hp } : undefined),
    hasTag: (t) => e.tags.has(t), addTag: (t) => { e.tags.add(t); return true; }, removeTag: (t) => e.tags.delete(t), getTags: () => [...e.tags],
    getDynamicProperty: (k) => e.dyn.get(k), setDynamicProperty: (k, v) => (v === undefined ? e.dyn.delete(k) : e.dyn.set(k, v)),
    addEffect(id, t, o) { e.effects.push({ id, t, o }); }, getEffect: () => undefined, removeEffect() {},
  };
  return e;
}
function makePlayer(dim, item) {
  const p = makeEntity(dim, 'minecraft:player', { x: 0, y: 64, z: 0 });
  Object.assign(p, {
    name: 'Tester', item, bars: [], commands: [], teleports: [], props: {},
    isSneaking: false, isSprinting: false, isOnGround: true, isJumping: false, isFalling: false, isInWater: false,
    isClimbing: false, isFlying: false, isGliding: false, isSwimming: false,
    getComponent(n) {
      if (/equippable$/.test(n)) return { getEquipment: (slot) => (slot === 'Mainhand' && p.item ? { typeId: p.item, getLore: () => [], setLore() {} } : undefined), setEquipment() {} };
      if (/health$/.test(n)) return { currentValue: p.hp };
      return undefined;   // inventory, riding, ...
    },
    onScreenDisplay: { setActionBar: (t) => p.bars.push({ tick: MC.tickNow, text: t }), setTitle() {}, updateSubtitle() {} },
    inputPermissions: { setPermissionCategory() {} },
    runCommand(c) { p.commands.push(c); return { successCount: 1 }; },
    getViewDirection: () => ({ x: 0, y: 0, z: 1 }), getRotation: () => ({ x: 0, y: 0 }),
    setProperty(k, v) { p.props[k] = v; }, getProperty: (k) => p.props[k],
    teleport(loc) { p.teleports.push({ ...loc }); p.location = { ...loc }; },
    playSound() {},
  });
  return lenient(p);
}

// ---------------------------------------------------------------- 4. tiny test runner
let MC;
const results = [];
let failed = 0;
async function test(name, fn) {
  try { await fn(); results.push(`  ok    ${name}`); }
  catch (e) { failed++; results.push(`  FAIL  ${name}\n        ${String(e && e.stack || e).split('\n').slice(0, 4).join('\n        ')}`); }
}
function eq(a, b, msg) { if (a !== b) throw new Error(`${msg ?? 'eq'}: got ${JSON.stringify(a)}, want ${JSON.stringify(b)}`); }
function near(a, b, msg, eps = 1e-6) { if (Math.abs(a - b) > eps) throw new Error(`${msg ?? 'near'}: got ${a}, want ${b}`); }
function ok(v, msg) { if (!v) throw new Error(msg ?? 'expected truthy'); }
const url = (rel) => pathToFileURL(path.join(TMP, rel)).href;

(async () => {
  MC = (await import(url('mc_mock.js'))).mc;
  const { CFG } = await import(url('upgrade/config.js'));
  const C = CFG.SLASH;
  let loadErr;
  try { await import(url('main.js')); } catch (e) { loadErr = e; }
  await test('main.js (all skills + upgrade + slash) loads on the mock', () => { if (loadErr) throw loadErr; });
  if (loadErr) return finish();
  const SL = await import(url('upgrade/slash.js'));
  const core = await import(url('core.js'));
  const util = await import(url('util.js'));
  const dim = makeDim();
  const P = makePlayer(dim, 'mb:onimaru_kunitsuna');
  MC.players.push(P);
  await MC.tick(3);
  const arcs = () => dim.particles.filter((p) => p.id === C.ARC);
  const swing = (src = 'Attack') => MC.emit('playerSwingStart', { player: P, swingSource: src });
  const reset = async (item = 'mb:onimaru_kunitsuna') => {
    P.item = item; P.tags.clear(); dim.particles.length = 0; P.location = { x: 0, y: 64, z: 0 };
    P.getViewDirection = () => ({ x: 0, y: 0, z: 1 });
    await MC.tick(C.CHAIN_WINDOW + 5);
  };

  await test('planArc: table lookup, null hits, clamp, flip normalised, unknown / bow weapons', () => {
    eq(SL.planArc('mb:axe', 3, C), undefined, 'axe 3 has its own trail');
    eq(SL.planArc('mb:guitasyckle', 3, C), undefined); eq(SL.planArc('mb:dark_spear', 3, C), undefined); eq(SL.planArc('mb:aegis_shield', 3, C), undefined);
    eq(SL.planArc('mb:bow', 1, C), undefined); eq(SL.planArc('minecraft:diamond_sword', 1, C), undefined);
    const a = SL.planArc('mb:axe', 1, C); eq(a.d, 7); eq(a.flip, 1); near(a.scale, 1.15); near(a.forward, 1.4); near(a.height, 1.2);
    eq(SL.planArc('mb:axe', 2, C).flip, -1);
    eq(SL.planArc('mb:dagger', 4, C).d, 6); eq(SL.planArc('mb:dagger', 9, C).d, 6, 'clamped to the last hit');
    for (const [w, v] of Object.entries(C.WEAPONS)) for (const h of v.hits) if (h) ok(h.d >= 0 && h.d <= 12 && (h.flip === 1 || h.flip === -1), w);
  });
  await test('chainNext: 1..max, wraps, idle window resets', () => {
    let c = SL.chainNext(undefined, 0, 24, 3); eq(c.count, 1);
    c = SL.chainNext(c, 10, 24, 3); eq(c.count, 2); c = SL.chainNext(c, 20, 24, 3); eq(c.count, 3);
    c = SL.chainNext(c, 30, 24, 3); eq(c.count, 1, 'wrap'); c = SL.chainNext(c, 80, 24, 3); eq(c.count, 1, 'idle reset');
  });
  await test('arcPoint: 1.4 in front along the horizontal view, chest height; straight-up view falls back to +z', () => {
    const p = SL.arcPoint({ x: 1, y: 64, z: 1 }, { x: 0, y: -0.5, z: 2 }, 1.4, 1.2); near(p.x, 1); near(p.z, 2.4); near(p.y, 65.2);
    near(SL.arcPoint({ x: 0, y: 0, z: 0 }, { x: 0, y: 1, z: 0 }, 1, 0).z, 1);
  });
  await test('katana swing: arc spawns d ticks later, weapon colour, roll / flip / scale vars, facing read at spawn time, motes too', async () => {
    await reset();
    swing(); eq(arcs().length, 0, 'not at once');
    P.getViewDirection = () => ({ x: 1, y: 0, z: 0 });
    await MC.tick(1); eq(arcs().length, 0, 'delay is 2');
    await MC.tick(1); eq(arcs().length, 1, 'katana hit 1 delay 2');
    const a = arcs()[0], col = CFG.WEAPON_COLOR['mb:onimaru_kunitsuna'];
    near(a.vars.cr, col[0]); near(a.vars.cb, col[2]); eq(a.vars.rot, -20); eq(a.vars.flip, 1); near(a.vars.s, 1);
    near(a.loc.x, 1.4); near(a.loc.z, 0); near(a.loc.y, 65.2);
    eq(dim.particles.filter((p) => p.id === C.MOTE).length, 1, 'motes');
  });
  await test('own chain: katana hits 1-2-3-1 get their own roll / flip; dagger has 4 hits', async () => {
    await reset(); const seen = [];
    for (let i = 0; i < 4; i++) { dim.particles.length = 0; swing(); await MC.tick(12); seen.push(arcs()[0]?.vars); await MC.tick(1); }
    eq(seen.map((v) => v.rot).join(), '-20,25,-70,-20'); eq(seen.map((v) => v.flip).join(), '1,-1,1,1');
    await reset('mb:dagger'); const d = [];
    for (let i = 0; i < 5; i++) { dim.particles.length = 0; swing(); await MC.tick(12); d.push(arcs()[0]?.vars.rot); await MC.tick(1); }
    eq(d.join(), '-30,30,-60,0,-30');
  });
  await test('delay table matches the config (dagger hit 4 = 6 ticks)', async () => {
    await reset('mb:dagger');
    for (let i = 0; i < 3; i++) { swing(); await MC.tick(12); }
    dim.particles.length = 0; swing(); await MC.tick(5); eq(arcs().length, 0, 'not yet at 5'); await MC.tick(1); eq(arcs().length, 1, 'at 6');
  });
  await test('rate limit: one arc per 3 ticks per player', async () => {
    await reset(); swing(); swing(); await MC.tick(12); eq(arcs().length, 1, 'two swings on one tick');
    dim.particles.length = 0; swing(); await MC.tick(1); swing(); await MC.tick(1); swing(); await MC.tick(1); swing(); await MC.tick(12);
    eq(arcs().length, 2, 'swings at 0, 1, 2 blocked; 3 allowed');
  });
  await test('axe: hit 1 and 2 get arcs, hit 3 (combo.js counted) does not', async () => {
    await reset('mb:axe'); const n = [];
    for (let i = 0; i < 3; i++) { dim.particles.length = 0; swing(); await MC.tick(12); n.push(arcs().length); await MC.tick(2); }
    eq(n.join(), '1,1,0');
  });
  await test('excluded: Mine, bow, bare hand, vanilla sword, mbc_ tag, casting, disabled, weapon swapped before the spawn', async () => {
    await reset(); swing('Mine'); await MC.tick(12); eq(arcs().length, 0, 'Mine');
    await reset('mb:bow'); swing(); await MC.tick(12); eq(arcs().length, 0, 'bow');
    await reset(''); swing(); await MC.tick(12); eq(arcs().length, 0, 'bare hand');
    await reset('minecraft:diamond_sword'); swing(); await MC.tick(12); eq(arcs().length, 0, 'vanilla');
    await reset(); P.tags.add('mbc_x'); swing(); await MC.tick(12); eq(arcs().length, 0, 'skill tag'); P.tags.clear();
    await reset(); C.ENABLED = false; swing(); await MC.tick(12); C.ENABLED = true; eq(arcs().length, 0, 'disabled');
    await reset(); swing(); P.item = 'mb:axe'; await MC.tick(12); eq(arcs().length, 0, 'swapped weapon');
    await reset(); core.defineSkill('slong', { name: 'L', cooldown: 1, lock: false, run: async () => { await util.wait(1); } });
    P.tags.add('mbc_slong'); await MC.tick(2); ok(core.isCasting(P)); P.tags.clear(); dim.particles.length = 0;
    swing(); await MC.tick(12); eq(arcs().length, 0, 'casting'); await MC.tick(60);
  });
  await test('cleanup: no exception on the mock loop', async () => {
    P.isValid = false; MC.emit('playerLeave', { playerId: P.id, playerName: 'Tester' }); await MC.tick(30);
    eq(MC.errors.length, 0, MC.errors.map(String).join(' | '));
  });
  finish();
})().catch((e) => { console.error(e); failed++; finish(); });

function finish() {
  console.log(results.join('\n'));
  try { fs.rmSync(TMP, { recursive: true, force: true }); } catch { }
  console.log(failed ? `\nupgrade_test_slash: ${failed} FAILED of ${results.length}` : `\nupgrade_test_slash: all ${results.length} tests passed`);
  process.exit(failed ? 1 : 0);
}
