// upgrade_test_stepin.js - (R2-S) tests for BP/scripts/upgrade/stepin.js + hit PRESET (same harness as upgrade_test.js)
//   node tools/upgrade_test_stepin.js [pack]        exit 1 if a test fails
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
  const S = CFG.STEPIN;
  let loadErr;
  try { await import(url('main.js')); } catch (e) { loadErr = e; }
  await test('main.js (all skills + upgrade + stepin) loads on the mock', () => { if (loadErr) throw loadErr; });
  if (loadErr) return finish();
  const SI = await import(url('upgrade/stepin.js'));
  const core = await import(url('core.js'));
  const util = await import(url('util.js'));
  const dim = makeDim();
  const P = makePlayer(dim, 'mb:axe');
  MC.players.push(P);
  await MC.tick(3);

  let mobs = [];
  dim.getEntities = () => mobs;
  const mob = (x, z, o = {}) => { const m = makeEntity(dim, o.type ?? 'minecraft:zombie', { x, y: o.y ?? 64, z }); if (o.hp !== undefined) m.hp = o.hp; return m; };
  const swing = (src = 'Attack') => MC.emit('playerSwingStart', { player: P, swingSource: src });
  const reset = async () => {
    mobs = []; P.vel = { x: 0, y: 0, z: 0 }; P.location = { x: 0, y: 64, z: 0 }; P.item = 'mb:axe';
    P.isSneaking = false; P.isOnGround = true; P.tags.clear(); dim.particles.length = 0; dim.solid = () => false;
    P.getViewDirection = () => ({ x: 0, y: 0, z: 1 });
    await MC.tick(S.EVERY + 1);
  };
  const push = () => Math.hypot(P.vel.x, P.vel.z);
  const GROUND = (l) => l.y < 64;

  await test('preset switch: "clear" is the default and carries the requested values', () => {
    eq(CFG.PRESET, 'clear');
    ok(CFG.HIT.PARTICLES.every((id) => id.endsWith('_big')), 'big particles');
    eq(CFG.HIT.HEAVY_PARTICLES[0], 'mb_u:hit_ring');
    eq(CFG.HIT.SHAKE.light[0], 0.03); eq(CFG.HIT.SHAKE.heavy[0], 0.12); eq(CFG.HIT.SHAKE.crit[0], 0.16);
    eq(CFG.HITSTOP.TICKS.light, 3); eq(CFG.HITSTOP.TICKS.heavy, 5); eq(CFG.HITSTOP.TICKS.crit, 5);
    for (const k of ['light', 'heavy', 'crit', 'skill']) ok(CFG.HIT.SOUND[k].volume <= 1, 'script volume never adds gain');
  });
  await test('pickTarget: nearest inside the 70-degree cone, range / height limits, straight-up view', () => {
    const o = { x: 0, y: 64, z: 0 }, v = { x: 0, y: 0, z: 1 };
    const c = (id, x, y, z) => ({ id, location: { x, y, z } });
    eq(SI.pickTarget(o, v, [c('far', 0, 64, 3), c('near', 0, 64, 2)], S).entity.id, 'near');
    eq(SI.pickTarget(o, v, [c('side', 3, 64, 3)], S), undefined, '45 deg is outside 35');
    eq(SI.pickTarget(o, v, [c('edge', 1.4, 64, 2.4)], S).entity.id, 'edge', '30 deg is inside');
    eq(SI.pickTarget(o, v, [c('behind', 0, 64, -2)], S), undefined);
    eq(SI.pickTarget(o, v, [c('out', 0, 64, 5)], S), undefined, 'beyond 4.5');
    eq(SI.pickTarget(o, v, [c('high', 0, 67, 2)], S), undefined, 'dy 3');
    eq(SI.pickTarget(o, { x: 0, y: 1, z: 0 }, [c('a', 0, 64, 2)], S), undefined, 'looking straight up');
    near(SI.pickTarget(o, { x: 0, y: -0.7, z: 0.7 }, [c('a', 0, 64, 2)], S).dir.z, 1, 'pitch ignored');
  });
  await test('stepDistance / stepForce: stops 1.2 short, 0.5 normally, nothing when already close', () => {
    near(SI.stepDistance(3, S), 0.5); near(SI.stepDistance(1.5, S), 0.3); eq(SI.stepDistance(1.3, S), 0, 'below MIN_ADVANCE');
    eq(SI.stepDistance(1.0, S), 0); near(SI.stepDistance(3, S, 1.1), 0.55); near(SI.stepDistance(3, S, 0.8), 0.4);
    near(SI.stepForce(0.5, S), 0.5 / S.BLOCKS_PER_FORCE); eq(SI.stepForce(50, S), S.MAX_FORCE);
    ok(S.ADVANCE >= 0.35 && S.ADVANCE <= 0.6);
  });
  await test('swing with a target 3 blocks ahead: forward push, dust at the feet, no vertical push', async () => {
    await reset(); mobs = [mob(0, 3)]; dim.solid = GROUND;
    swing();
    near(P.vel.z, 0.5 / S.BLOCKS_PER_FORCE, 'push toward the target'); near(P.vel.x, 0); near(P.vel.y, 0);
    eq(dim.particles.filter((p) => p.id === S.DUST).length, 1, 'dust puff');
  });
  await test('target diagonal: push points at it, not along the view', async () => {
    await reset(); mobs = [mob(1.2, 2.4)]; dim.solid = GROUND; swing();
    ok(P.vel.x > 0 && P.vel.z > P.vel.x, JSON.stringify(P.vel));
  });
  await test('minimum distance: 1.3 blocks = no step; 1.5 = only 0.3', async () => {
    await reset(); mobs = [mob(0, 1.3)]; dim.solid = GROUND; swing(); near(push(), 0);
    await reset(); mobs = [mob(0, 1.5)]; dim.solid = GROUND; swing(); near(push(), 0.3 / S.BLOCKS_PER_FORCE);
  });
  await test('no target / outside cone / out of range / dead / armor stand / player / item -> nothing', async () => {
    await reset(); dim.solid = GROUND;
    for (const m of [mob(0, -3), mob(3, 3), mob(0, 6), mob(0, 3, { hp: 0 }), mob(0, 3, { type: 'minecraft:armor_stand' }),
      mob(0, 3, { type: 'minecraft:player' }), mob(0, 3, { type: 'minecraft:item' })]) {
      mobs = [m]; swing(); near(push(), 0, m.typeId); await MC.tick(S.EVERY + 1);
    }
    mobs = []; swing(); near(push(), 0);
  });
  await test('wall / ledge (drop 2) / void = no step; drop of 1 = step', async () => {
    const at = async () => { await reset(); P.location = { x: 0, y: 64, z: 0.7 }; mobs = [mob(0, 3.7)]; };
    await at(); dim.solid = (l) => l.y < 64 || (l.z >= 1 && l.y >= 64 && l.y < 66);
    swing(); near(push(), 0, 'wall');
    await at(); dim.solid = (l) => (l.z < 1 ? l.y < 64 : l.y < 62);
    swing(); near(push(), 0, 'ledge');
    await at(); dim.solid = (l) => (l.z < 1 ? l.y < 64 : l.y < 63);
    swing(); near(push(), 0.5 / S.BLOCKS_PER_FORCE, 'drop of 1');
    await at(); dim.solid = () => false;
    swing(); near(push(), 0, 'void');
  });
  await test('rate limit: once per 6 ticks; a swing that does not step does not use the budget', async () => {
    await reset(); mobs = [mob(0, 3)]; dim.solid = GROUND;
    swing(); const first = push(); ok(first > 0);
    P.vel = { x: 0, y: 0, z: 0 }; await MC.tick(S.EVERY - 1); swing(); near(push(), 0, 'inside 6 ticks');
    await MC.tick(1); swing(); near(push(), first, 'after 6 ticks');
    await reset(); dim.solid = GROUND; mobs = []; swing(); mobs = [mob(0, 3)]; swing(); ok(push() > 0, 'empty swing did not consume');
  });
  await test('blocked: sneaking, airborne, riding, water, skill tag, bare hand, vanilla sword, bow, mining swing, disabled, casting', async () => {
    const tryIt = async (setup, undo, why) => { await reset(); mobs = [mob(0, 3)]; dim.solid = GROUND; setup(); swing(); near(push(), 0, why); if (undo) undo(); };
    await tryIt(() => { P.isSneaking = true; }, undefined, 'sneaking');
    await tryIt(() => { P.isOnGround = false; }, undefined, 'airborne');
    const gc = P.getComponent;
    await tryIt(() => { P.getComponent = (n) => (/riding$/.test(n) ? {} : gc(n)); }, () => { P.getComponent = gc; }, 'riding');
    await tryIt(() => { P.isInWater = true; }, () => { P.isInWater = false; }, 'in water');
    await tryIt(() => { P.tags.add('mbc_axe1'); }, undefined, 'skill tag pending');
    await tryIt(() => { P.item = ''; }, undefined, 'bare hand');
    await tryIt(() => { P.item = 'minecraft:diamond_sword'; }, undefined, 'vanilla sword');
    await tryIt(() => { P.item = 'mb:bow'; }, undefined, 'bow multiplier 0');
    await reset(); mobs = [mob(0, 3)]; dim.solid = GROUND; swing('Mine'); near(push(), 0, 'mining swing');
    await reset(); mobs = [mob(0, 3)]; dim.solid = GROUND; S.ENABLED = false; swing(); S.ENABLED = true; near(push(), 0, 'disabled');
    await reset(); mobs = [mob(0, 3)]; dim.solid = GROUND;
    core.defineSkill('stlong', { name: 'Long', cooldown: 1, lock: false, run: async () => { await util.wait(1); } });
    P.tags.add('mbc_stlong'); await MC.tick(2); ok(core.isCasting(P), 'casting'); P.vel = { x: 0, y: 0, z: 0 }; P.tags.clear();
    swing(); near(push(), 0, 'casting'); await MC.tick(60);
  });
  await test('weapon multiplier: dagger 1.1x, shield 0.8x', async () => {
    await reset(); mobs = [mob(0, 3)]; dim.solid = GROUND; P.item = 'mb:dagger'; swing(); near(push(), 0.55 / S.BLOCKS_PER_FORCE);
    await reset(); mobs = [mob(0, 3)]; dim.solid = GROUND; P.item = 'mb:aegis_shield'; swing(); near(push(), 0.4 / S.BLOCKS_PER_FORCE);
  });
  await test('cleanup: no exception on the mock loop', async () => {
    P.isValid = false; MC.emit('playerLeave', { playerId: P.id, playerName: 'Tester' }); await MC.tick(5);
    eq(MC.errors.length, 0, MC.errors.map(String).join(' | '));
  });
  finish();
})().catch((e) => { console.error(e); failed++; finish(); });

function finish() {
  console.log(results.join('\n'));
  try { fs.rmSync(TMP, { recursive: true, force: true }); } catch { }
  console.log(failed ? `\nupgrade_test_stepin: ${failed} FAILED of ${results.length}` : `\nupgrade_test_stepin: all ${results.length} tests passed`);
  process.exit(failed ? 1 : 0);
}
