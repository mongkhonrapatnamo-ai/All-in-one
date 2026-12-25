// upgrade_test.js — (upgrade 12 Nov) test harness for BP/scripts/upgrade/* (workstream C: combat feel)
//   node tools/upgrade_test.js [pack]        exit 1 if a test fails
// How: copies BP/scripts to a temp folder, points every `import ... from "@minecraft/server"` at a small mock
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
  const L = await import(url('upgrade/logic.js'));
  const { CFG } = await import(url('upgrade/config.js'));
  const G = CFG.GAUGE, D = CFG.DODGE;

  // ================= pure logic =================
  await test('gauge: gains + clamp + becameFull only on the crossing hit', () => {
    let r = L.gaugeAdd(0, G.GAIN.light, G.MAX); eq(r.value, 6); eq(r.becameFull, false);
    r = L.gaugeAdd(r.value, G.GAIN.heavy, G.MAX); eq(r.value, 16);
    r = L.gaugeAdd(r.value, G.GAIN.skill, G.MAX); eq(r.value, 19);
    r = L.gaugeAdd(95, G.GAIN.crit, G.MAX); eq(r.value, 100); eq(r.becameFull, true);
    r = L.gaugeAdd(100, 6, G.MAX); eq(r.value, 100); eq(r.becameFull, false);
    eq(L.gaugeAdd(3, -50, G.MAX).value, 0);
  });
  await test('gauge: no decay for 8 s, then -5/s, never below 0', () => {
    const g = { ...G, DECAY_WHEN_FULL: true };
    eq(L.gaugeDecay(50, 160, 5, g), 50, 'at exactly 8 s');
    near(L.gaugeDecay(50, 165, 5, g), 48.75, 'first 5 ticks past 8 s');
    near(L.gaugeDecay(50, 162, 5, g), 49.5, 'only the 2 ticks past the threshold count');
    let v = 50; for (let idle = 165; idle <= 160 + 20; idle += 5) v = L.gaugeDecay(v, idle, 5, g);
    near(v, 45, 'one full second = -5');
    eq(L.gaugeDecay(0.5, 400, 5, g), 0);
    eq(L.gaugeDecay(100, 400, 5, { ...G, DECAY_WHEN_FULL: false }), 100, 'full gauge can be kept');
  });
  await test('rate limiter: once per N ticks per key, peek / forget / prune', () => {
    const lim = L.makeLimiter(4);
    ok(lim('a', 10)); ok(!lim('a', 11)); ok(!lim('a', 13)); ok(lim('a', 14));
    ok(lim('b', 11), 'other key is independent');
    ok(!lim.peek('a', 15)); ok(lim.peek('a', 18));
    lim.prune(100); eq(lim.size(), 0);
    ok(lim('a', 100)); lim.forget('a'); ok(lim('a', 100));
  });
  await test('global per-tick cap', () => {
    const cap = L.makeTickCap(3);
    eq([1, 2, 3, 4, 5].filter(() => cap(7)).length, 3);
    ok(cap(8), 'budget refills next tick');
  });
  await test('hit kind: skill > crit > 3rd hit > light; fallback chain wraps after the heavy hit', () => {
    eq(L.classifyHit({ skill: true, crit: true, comboHit: 3, heavyAt: 3 }), 'skill');
    eq(L.classifyHit({ skill: false, crit: true, comboHit: 1, heavyAt: 3 }), 'crit');
    eq(L.classifyHit({ skill: false, crit: false, comboHit: 3, heavyAt: 3 }), 'heavy');
    eq(L.classifyHit({ skill: false, crit: false, comboHit: 2, heavyAt: 3 }), 'light');
    let c = L.chainStep(undefined, 0, 30, 3); eq(c.count, 1);
    c = L.chainStep(c, 10, 30, 3); eq(c.count, 2);
    c = L.chainStep(c, 20, 30, 3); eq(c.count, 3);
    c = L.chainStep(c, 30, 30, 3); eq(c.count, 1, 'wraps');
    c = L.chainStep({ count: 2, tick: 0 }, 31, 30, 3); eq(c.count, 1, 'window expired');
  });
  await test('ultimate gate: bypass / require / display', () => {
    const base = { ult: true, value: 100, max: 100, name: 'X', resetCooldown: false };
    eq(L.gateDecision({ ...base, mode: 'bypass', full: true, leftTicks: 400 }).bypass, true);
    eq(L.gateDecision({ ...base, mode: 'bypass', full: true, leftTicks: 400 }).consume, true);
    eq(L.gateDecision({ ...base, mode: 'bypass', full: true, leftTicks: 0 }), undefined, 'ready anyway: gauge is kept');
    eq(L.gateDecision({ ...base, mode: 'bypass', full: false, value: 99, leftTicks: 400 }), undefined, 'not full: normal cooldown');
    eq(L.gateDecision({ ...base, mode: 'bypass', ult: false, full: true, leftTicks: 400 }), undefined, 'skill 1/2 never bypass');
    eq(L.gateDecision({ ...base, mode: 'require', full: false, value: 45, leftTicks: 0 }).block, true);
    ok(/45\/100/.test(L.gateDecision({ ...base, mode: 'require', full: false, value: 45, leftTicks: 0 }).message));
    eq(L.gateDecision({ ...base, mode: 'require', full: true, leftTicks: 0 }).consume, true);
    eq(L.gateDecision({ ...base, mode: 'require', full: true, leftTicks: 50 }), undefined, 'full but on cooldown: gauge kept');
    eq(L.gateDecision({ ...base, mode: 'display', full: true, leftTicks: 400 }), undefined);
    ok(L.isUltimate('axe3', {}, G)); ok(!L.isUltimate('axe1', {}, G)); ok(!L.isUltimate('axe3', { ultimate: false }, G)); ok(L.isUltimate('bow2', { ultimate: true }, G));
  });
  await test('action bar text: one line, cooldowns with one decimal', () => {
    eq(L.formatCooldown('S3', 24, false), '§cS3 24.0');
    eq(L.formatCooldown('S2', 3.44, false), '§cS2 3.4');
    eq(L.formatCooldown('S1', 0, false), '§aS1●');
    eq(L.formatCooldown('S3', 24, true), '§6S3★');
    const line = L.formatBar({ gauge: L.formatGauge(45.9, G), head: 'Axe', parts: [L.formatCooldown('S1', 0), L.formatCooldown('S3', 24, false)] });
    ok(line.includes(`${G.ICON} §f45§7/100`), line); ok(line.includes('S3 24.0'), line); ok(!line.includes('\n'));
    ok(L.formatGauge(100, G).includes('MAX'));
    const b = L.formatBar({ gauge: 'G', banner: 'BANNER', head: 'Axe', parts: ['x'] });
    eq(b, 'G  §8|  BANNER', 'banner replaces the cooldown part, gauge stays');
  });

  // ---- dodge input: feed a per-tick script of inputs ----
  const idle = { sneaking: false, sprinting: false, onGround: true, jumping: false, clicked: false, using: false, busy: false };
  function runTap(frames) {
    const st = L.newTapState(); let fired = -1;
    frames.forEach((f, i) => { if (L.tapStep(st, { ...idle, ...f }, 100 + i, D)) fired = i; });
    return fired;
  }
  const run = { sprinting: true }, sn = { sneaking: true };
  await test('dodge input: sprint + sneak tap (2 ticks) fires on the release', () => {
    eq(runTap([run, run, sn, sn, {}]), 4);
  });
  await test('dodge input: tap at the limit fires, one tick longer does not (Sneak+Hold)', () => {
    eq(runTap([run, run, ...Array(D.TAP_MAX).fill(sn), {}]), 2 + D.TAP_MAX, `held ${D.TAP_MAX} ticks`);
    eq(runTap([run, run, ...Array(D.TAP_MAX + 1).fill(sn), {}]), -1, 'held too long');
    eq(runTap([run, run, ...Array(40).fill(sn), {}]), -1, 'long hold');
    eq(runTap([run, run, sn, { ...sn, using: true }, {}]), -1, 'right-click held during the sneak');
    eq(runTap([run, { ...run, using: true }, { ...sn, using: true }, sn, {}]), -1, 'already using when pressed');
  });
  await test('dodge input: Sneak+Click never dodges (click during, at release, or just before the press)', () => {
    eq(runTap([run, run, sn, { ...sn, clicked: true }, {}]), -1, 'click during');
    eq(runTap([run, run, { ...sn, clicked: true }, sn, {}]), -1, 'click on the press tick');
    eq(runTap([run, run, sn, sn, { clicked: true }]), -1, 'click on the release tick');
    eq(runTap([run, { ...run, clicked: true }, run, sn, sn, {}]), -1, 'click 2 ticks before the press (arm still swinging)');
    eq(runTap([{ ...run, clicked: true }, ...Array(D.TAP_MAX + 3).fill(run), sn, sn, {}]), D.TAP_MAX + 6, 'old click no longer matters');
  });
  await test('dodge input: Sneak+Jump never dodges; must be on the ground; must be sprinting', () => {
    eq(runTap([run, run, sn, { ...sn, jumping: true }, {}]), -1, 'jump during');
    eq(runTap([run, run, { ...sn, onGround: false }, sn, {}]), -1, 'pressed in the air');
    eq(runTap([{}, {}, sn, sn, {}]), -1, 'not sprinting');
    eq(runTap([run, ...Array(D.SPRINT_GRACE + 1).fill({}), sn, sn, {}]), -1, 'sprint ended too long ago');
    eq(runTap([run, ...Array(D.SPRINT_GRACE - 1).fill({}), sn, sn, {}]), D.SPRINT_GRACE + 2, 'inside the sprint grace');
  });
  await test('dodge input: casting / riding (busy) blocks, and one tap fires only once', () => {
    eq(runTap([run, run, { ...sn, busy: true }, sn, {}]), -1);
    eq(runTap([run, run, sn, sn, { busy: true }]), -1);
    const st = L.newTapState(); let n = 0;
    [run, run, sn, {}, {}, {}, sn, {}].forEach((f, i) => { if (L.tapStep(st, { ...idle, ...f }, i, D)) n++; });
    eq(n, 1, 'second tap without sprinting does not fire');
  });
  await test('dodge direction + hit-stop velocity bank', () => {
    const d = L.moveDir({ x: 0.3, z: -0.4 }, { x: 0, y: 0, z: 1 }); near(d.x, 0.6); near(d.z, -0.8);
    const v = L.moveDir({ x: 0, z: 0.01 }, { x: 1, y: -0.5, z: 0 }); near(v.x, 1); near(v.z, 0);
    let bank = L.absorbVelocity({ x: 0, y: 0, z: 0 }, { x: 0.4, y: 0.36, z: 0 });
    bank = L.absorbVelocity(bank, { x: 0, y: -0.08, z: 0 });        // gravity only: ignored
    bank = L.absorbVelocity(bank, { x: 0.3, y: 0.2, z: 0.1 });       // a pushOut() during the hold: kept
    near(bank.x, 0.7); near(bank.y, 0.56); near(bank.z, 0.1);
    near(Math.hypot(...Object.values(L.clampSpeed({ x: 10, y: 0, z: 0 }, 3))), 3);
  });

  // ================= the real scripts on the mock =================
  let loadErr;
  try { await import(url('main.js')); } catch (e) { loadErr = e; }
  await test('main.js (all skills + upgrade) loads on the mock', () => { if (loadErr) throw loadErr; });
  if (loadErr) return finish();

  const core = await import(url('core.js'));
  const util = await import(url('util.js'));
  const gauge = await import(url('upgrade/gauge.js'));
  const dim = makeDim();
  const P = makePlayer(dim, 'mb:axe');
  MC.players.push(P);
  await MC.tick(3);
  const hurt = (target, cause = 'entityAttack') => MC.emit('entityHurt', { hurtEntity: target, damage: 5, damageSource: { cause, damagingEntity: P } });
  const count = (list, id) => list.filter((x) => x.id === id).length;

  await test('melee hit: spark + flash + debris in the weapon colour, light sound <= 1.0, gauge +6', () => {
    const mob = makeEntity(dim, 'minecraft:zombie', { x: 0, y: 64, z: 2 });
    mob.vel = { x: 0, y: 0.36, z: 0.4 };
    hurt(mob);
    for (const id of CFG.HIT.PARTICLES) eq(count(dim.particles, id), 1, id);
    const sp = dim.particles.find((x) => x.id === CFG.HIT.PARTICLES[0]);
    near(sp.vars.cr, CFG.WEAPON_COLOR['mb:axe'][0]); near(sp.vars.cb, CFG.WEAPON_COLOR['mb:axe'][2]);
    ok(sp.loc.z < 2 && sp.loc.z > 1.4, 'on the side facing the attacker'); ok(sp.loc.y > 64.5 && sp.loc.y < 66);
    eq(count(dim.sounds, 'mb.u.hit_light'), 1); ok(dim.sounds.every((s) => s.opt.volume <= 1));
    eq(gauge.gaugeOf(P), 6);
    eq(P.commands.filter((c) => c.startsWith('camerashake')).length, CFG.HIT.SHAKE.light ? 1 : 0, 'light shake only when the preset has one');   // (R2-S) preset
    P._mob = mob;
  });
  await test('hit-stop: target held, knockback (+ a push during the hold) released afterwards in one impulse', async () => {
    const mob = P._mob;
    eq(mob.vel.z, 0, 'velocity taken away at once'); eq(mob.impulses.length, 0);
    mob.applyKnockback({ x: 0.5, z: 0 }, 0);                         // e.g. pushOut() right after hit(), while it is held
    await MC.tick(1); eq(mob.vel.x, 0, 'still held'); eq(mob.impulses.length, 0);
    await MC.tick(CFG.HITSTOP.TICKS.light - 1);
    eq(mob.impulses.length, 1, 'released once');
    near(mob.impulses[0].z, 0.4, 'original knockback'); near(mob.impulses[0].y, 0.36); near(mob.impulses[0].x, 0.5, 'late push kept');
    await MC.tick(5); eq(mob.impulses.length, 1, 'not touched again');
  });
  await test('3rd landed hit in a row = heavy sound + shake + gauge +10; dead target gets no hit-stop', async () => {
    P.item = 'mb:onimaru_kunitsuna';                                 // a weapon combo.js does not count -> fallback chain
    dim.sounds.length = 0; P.commands.length = 0;
    const g0 = gauge.gaugeOf(P);
    const mob = makeEntity(dim, 'minecraft:zombie', { x: 1, y: 64, z: 1 });
    hurt(mob); await MC.tick(10); hurt(mob); await MC.tick(10);
    mob.hp = 0; mob.vel = { x: 1, y: 0, z: 0 };
    hurt(mob);
    eq(count(dim.sounds, 'mb.u.hit_heavy'), 1); eq(count(dim.sounds, 'mb.u.hit_light'), 2);
    eq(P.commands.filter((c) => c.startsWith('camerashake')).length, (CFG.HIT.SHAKE.light ? 2 : 0) + 1);   // (R2-S) 2 light (preset) + 1 heavy
    eq(gauge.gaugeOf(P), g0 + 6 + 6 + 10);
    eq(mob.vel.x, 1, 'dying target keeps its knockback');
    P.item = 'mb:axe';
  });
  await test('falling crit: crit sound + gauge +10; bare hand / arrows give nothing', async () => {
    await MC.tick(40); dim.sounds.length = 0; dim.particles.length = 0;
    const g0 = gauge.gaugeOf(P);
    const mob = makeEntity(dim, 'minecraft:zombie', { x: 1, y: 64, z: 1 });
    P.isFalling = true; P.isOnGround = false; hurt(mob); P.isFalling = false; P.isOnGround = true;
    eq(count(dim.sounds, 'mb.u.hit_crit'), 1); eq(gauge.gaugeOf(P), g0 + 10);
    await MC.tick(10); dim.particles.length = 0;
    hurt(makeEntity(dim, 'minecraft:zombie', { x: 1, y: 64, z: 1 }), 'projectile');
    P.item = ''; hurt(makeEntity(dim, 'minecraft:zombie', { x: 1, y: 64, z: 1 })); P.item = 'mb:axe';
    eq(dim.particles.length, 0); eq(gauge.gaugeOf(P), g0 + 10);
  });
  await test('skill hits (util.hit): <= 1 burst per target per 4 ticks, global cap per tick, gauge +3 rate-limited', async () => {
    await MC.tick(40); dim.particles.length = 0; dim.sounds.length = 0;
    const g0 = gauge.gaugeOf(P);
    const mobs = Array.from({ length: 10 }, (_, i) => makeEntity(dim, 'minecraft:zombie', { x: i, y: 64, z: 3 }));
    for (const m of mobs) { util.hit(P, m, 5); hurt(m); }          // one AoE tick: 10 targets
    eq(count(dim.particles, CFG.HIT.PARTICLES[0]), CFG.HIT.MAX_PER_TICK, 'global cap');
    eq(dim.sounds.length, 1, 'one sound per attacker per 2 ticks');
    eq(gauge.gaugeOf(P), g0 + 3, 'one skill gain per 4 ticks');
    dim.particles.length = 0;
    for (let i = 0; i < 8; i++) { await MC.tick(1); util.hit(P, mobs[0], 5); hurt(mobs[0]); }   // same target every tick
    eq(count(dim.particles, CFG.HIT.PARTICLES[0]), 2, '8 ticks -> 2 bursts on one target');
    eq(gauge.gaugeOf(P), g0 + 3 + 6);
  });

  // ---- cooldown bypass through the real core.cast() ----
  let casts = 0;
  core.defineSkill('test3', { name: 'TestUlt', cooldown: 30, lock: false, run: async () => { casts++; } });
  core.defineSkill('test1', { name: 'TestS1', cooldown: 30, lock: false, run: async () => { casts++; } });
  const press = async (id) => { P.addTag(`mbc_${id}`); await MC.tick(2); };
  await test('core.cast: ultimate start = charge + ult sound, title times/flash, white fade, reset later', async () => {
    dim.sounds.length = 0; P.commands.length = 0; gauge.setGauge(P, 0);
    await press('test3');
    eq(casts, 1); ok(core.cooldownLeft(P, 'test3') > 29);
    eq(count(dim.sounds, 'mb.u.skill_charge'), 1); eq(count(dim.sounds, 'mb.u.ult'), 1);
    const i1 = P.commands.indexOf('title @s times 0 12 4'), i2 = P.commands.indexOf('title @s title mbu_flash');
    ok(i1 >= 0 && i2 > i1, 'times before title'); ok(P.commands.some((c) => c.startsWith('camera @s fade time')), 'fade');
    ok(!P.commands.includes('title @s reset'));
    await MC.tick(CFG.SKILL.ULT_TITLE_RESET + 1); ok(P.commands.includes('title @s reset'), 'title reset');
  });
  await test('core.cast: on cooldown + gauge not full -> refused (old behaviour)', async () => {
    gauge.setGauge(P, 99);
    await press('test3');
    eq(casts, 1); eq(gauge.gaugeOf(P) > 90, true);
  });
  await test('core.cast: on cooldown + gauge FULL -> ultimate casts, gauge consumed, running cooldown untouched', async () => {
    gauge.setGauge(P, 100);
    const before = P.dyn.get('mb:cd_test3');
    await press('test3');
    eq(casts, 2, 'bypassed'); eq(gauge.gaugeOf(P), 0, 'consumed'); eq(P.dyn.get('mb:cd_test3'), before, 'cooldown not restarted');
    await press('test3'); eq(casts, 2, 'second press: back on cooldown');
  });
  await test('core.cast: skill 1 never bypasses; ready ultimate keeps the gauge', async () => {
    gauge.setGauge(P, 100);
    await press('test1'); eq(casts, 3);
    await press('test1'); eq(casts, 3, 'skill 1 on cooldown stays refused with a full gauge'); eq(gauge.gaugeOf(P), 100);
    P.dyn.delete('mb:cd_test3');
    await press('test3'); eq(casts, 4); eq(gauge.gaugeOf(P), 100, 'cooldown was ready: gauge kept');
  });
  await test('core.cast: canCast refusing does not consume the gauge; "require" mode needs a full gauge', async () => {
    core.defineSkill('nope3', { name: 'Nope', cooldown: 30, lock: false, canCast: () => undefined, run: async () => { casts++; } });
    P.dyn.set('mb:cd_nope3', MC.tickNow + 500); gauge.setGauge(P, 100);
    await press('nope3'); eq(gauge.gaugeOf(P), 100);
    G.MODE = 'require';
    P.dyn.delete('mb:cd_test3'); gauge.setGauge(P, 40);
    await press('test3'); eq(casts, 4, 'blocked without a full gauge');
    gauge.setGauge(P, 100); await press('test3'); eq(casts, 5); eq(gauge.gaugeOf(P), 0);
    G.MODE = 'bypass';
  });

  // ---- action bar: one writer, merged line ----
  await test('action bar: exactly one write per 5 ticks, gauge + cooldowns in the same line', async () => {
    P.item = 'mb:axe'; gauge.setGauge(P, 45); P.dyn.set('mb:cd_axe3', MC.tickNow + 480);
    await MC.tick(40); P.bars.length = 0;
    await MC.tick(20);
    eq(P.bars.length, 4, 'writes in 20 ticks');
    const t = P.bars[P.bars.length - 1].text;
    ok(t.includes(G.ICON) && t.includes('45') && t.includes('/100'), t); ok(/S3 2\d\.\d/.test(t), t); ok(t.includes('S1●'), t);
    gauge.setGauge(P, 100); await MC.tick(5);
    ok(P.bars[P.bars.length - 1].text.includes('S3★'), 'bypass-ready star');
  });
  await test('action bar: weapon without skills (lance) still shows the gauge, also once per 5 ticks', async () => {
    P.item = 'mb:lance'; gauge.setGauge(P, 12); await MC.tick(10); P.bars.length = 0;
    await MC.tick(20);
    eq(P.bars.length, 4); ok(P.bars[0].text.includes('12'), P.bars[0].text);
    P.item = ''; await MC.tick(10); P.bars.length = 0; await MC.tick(20); eq(P.bars.length, 0, 'no weapon: bar left alone');
    P.item = 'mb:axe';
  });
  await test('gauge: decays after 8 s idle, saved to the dynamic property, reset on death', async () => {
    const mob = makeEntity(dim, 'minecraft:zombie', { x: 0, y: 64, z: 1 });
    gauge.setGauge(P, 50); hurt(mob);                                // dealing damage restarts the idle clock
    const v0 = gauge.gaugeOf(P);
    await MC.tick(155); eq(gauge.gaugeOf(P), v0, 'no decay inside 8 s');
    await MC.tick(45); const v1 = gauge.gaugeOf(P);
    ok(v1 < v0 - 8 && v1 > v0 - 12, `after ~2 s of decay: ${v0} -> ${v1}`);
    await MC.tick(20); near(P.dyn.get(G.PROPERTY), gauge.gaugeOf(P), 'saved (at most 1 s behind)', G.DECAY_PER_SECOND + 0.1);
    MC.emit('entityDie', { deadEntity: P }); eq(gauge.gaugeOf(P), 0); eq(P.dyn.get(G.PROPERTY), 0);
  });
  await test('gauge full: sound + one aura burst at the feet', async () => {
    dim.sounds.length = 0; dim.particles.length = 0; await MC.tick(20); gauge.setGauge(P, 97);
    hurt(makeEntity(dim, 'minecraft:zombie', { x: 0, y: 64, z: 1 }));
    eq(count(dim.sounds, 'mb.u.gauge_full'), 1); eq(count(dim.particles, 'mb_u:skill_aura'), 1);
    eq(dim.particles.find((x) => x.id === 'mb_u:skill_aura').loc.y, P.location.y);
  });

  // ---- dodge on the real loop (R2 26 Nov: double-tap sneak / hotbar button, momentum push + friction) ----
  // the mock has no physics: phys() moves the player by its velocity and applies ground friction before each tick
  async function phys(n = 1) {
    for (let i = 0; i < n; i++) {
      P.location = { x: P.location.x + P.vel.x, y: P.location.y, z: P.location.z + P.vel.z };
      P.vel = { x: P.vel.x * D.FRICTION, y: 0, z: P.vel.z * D.FRICTION };
      await MC.tick(1);
    }
  }
  async function frames(list) {
    for (const f of list) {
      Object.assign(P, { isSneaking: false, isSprinting: false, isJumping: false, isOnGround: true }, f);
      if (f.click) MC.emit('playerSwingStart', { player: P, swingSource: 'Attack' });
      await phys(1);
    }
  }
  const sneak = { isSneaking: true };
  const dodges = () => count(dim.sounds, 'mb.u.dodge');
  const anims = []; P.playAnimation = (id) => anims.push(id);
  async function fresh() {
    Object.assign(P, { isSneaking: false, isJumping: false, isOnGround: true }); await phys(60);
    P.vel = { x: 0, y: 0, z: 0 }; P.location = { x: 0, y: 64, z: 0 };
    P.teleports.length = 0; P.commands.length = 0; dim.sounds.length = 0; dim.particles.length = 0; anims.length = 0;
  }
  await test('dodge: double-tap sneak fires ON the 2nd press -> one push, eases out to ~3.5 blocks, no teleport', async () => {
    gauge.setGauge(P, 0); await fresh();
    await frames([sneak, {}]);
    eq(dodges(), 0, 'first tap alone does nothing');
    await frames([sneak]);
    eq(dodges(), 1, 'fires on the 2nd press'); ok(P.hasTag('mbs_guard'), 'i-frames on');
    ok(P.vel.z > 1.2, `strong first push (vel ${P.vel.z.toFixed(2)})`);
    eq(anims[0], 'animation.mb.dodge_f', 'lean clip forward');
    ok(P.commands.some((c) => c.startsWith('camera @s fov_set')), 'FOV punch');
    const steps = []; let last = P.location.z;
    for (let i = 0; i < 12; i++) { await phys(1); steps.push(P.location.z - last); last = P.location.z; }
    near(P.location.z, D.DISTANCE, 'distance', 0.45);
    ok(steps[0] > steps[1] && steps[1] > steps[2] && steps[2] > steps[3], 'ease-out: every step shorter than the last');
    eq(P.teleports.length, 0, 'momentum, not teleport');
    ok(count(dim.particles, 'mb_u:dodge_ghost') >= 4, 'ghosts along the path'); ok(count(dim.particles, 'mb_u:dodge_wind') >= 2, 'wind lines');
    ok(count(dim.particles, 'mb_u:dodge_dust') >= 1, 'dust at the stop');
    ok(!P.hasTag('mbs_guard'), 'i-frames over');
    await frames([sneak, {}, sneak]); eq(dodges(), 1, 'cooldown');
    await phys(D.COOLDOWN); await frames([{}, sneak, {}, sneak]); eq(dodges(), 2, 'ready again');
  });
  await test('dodge: hooks.requestDodge (hotbar button) starts at once, refuses during cooldown, reports cooldown ticks', async () => {
    await fresh();
    const { hooks } = await import(url('upgrade/hooks.js'));
    eq(hooks.requestDodge(P), true); eq(dodges(), 1);
    eq(hooks.requestDodge(P), false, 'busy / cooldown');
    ok(hooks.dodgeCooldownLeft(P) > 0);
    await phys(D.COOLDOWN + 2); eq(hooks.dodgeCooldownLeft(P), 0);
  });
  await test('dodge: single long sneak / Sneak+Click / Sneak+Jump / no weapon / casting / pending skill tag do not dodge', async () => {
    await fresh();
    await frames([...Array(12).fill(sneak), {}]);                                   // Sneak+Hold
    await frames([sneak, {}, { ...sneak, click: true }, {}]);                     // tap, then Sneak+Click
    await frames([sneak, { ...sneak, click: true }, {}, sneak, {}]);              // click during the 1st tap
    await frames([sneak, {}, { ...sneak, isJumping: true }, {}]);                  // tap, then Sneak+Jump
    await phys(20);
    P.item = ''; await frames([sneak, {}, sneak, {}]); P.item = 'mb:axe';
    core.defineSkill('long2', { name: 'Long', cooldown: 1, lock: false, run: async () => { await util.wait(1); } });
    P.addTag('mbc_long2'); await phys(2); ok(core.isCasting(P));
    await frames([sneak, {}, sneak, {}]);
    eq(dodges(), 0, 'none of them dodged');
    await phys(40); ok(!core.isCasting(P));
    P.tags.add('mbc_pending'); await frames([sneak, {}, sneak, {}]); eq(dodges(), 0, 'pending skill tag wins'); P.tags.delete('mbc_pending');
  });
  await test('dodge: no cast during the i-frames; a wall shortens the dash', async () => {
    await fresh();
    const c0 = casts; P.dyn.delete('mb:cd_test1');
    await frames([sneak, {}, sneak]); ok(P.hasTag('mbs_guard'), 'dodging');
    await press('test1'); eq(casts, c0, 'cast blocked while dodging');
    await phys(D.IFRAME + 4); await press('test1'); eq(casts, c0 + 1, 'cast works again'); ok(!P.hasTag('mbs_guard'));
    await fresh();
    dim.solid = (l) => l.z >= 2;                                                   // wall 2 blocks ahead
    await frames([sneak, {}, sneak]); await phys(14);
    ok(P.location.z < 2 && P.location.z > 0.8, `stopped before the wall at z=${P.location.z.toFixed(2)}`);
    dim.solid = () => false;
  });
  await test('dodge: a push that moves nothing falls back to teleport steps', async () => {
    await fresh();
    const kb = P.applyKnockback; P.applyKnockback = () => {};
    await frames([sneak, {}, sneak]); await phys(D.WAIT + D.DASH_TICKS + 2);
    ok(P.teleports.length > 0, 'teleport fallback'); near(P.location.z, D.DISTANCE, 'still the full distance', 0.3);
    P.applyKnockback = kb;
  });
  await test('cleanup: leave drops all per-player state; the mock loop never saw an exception', async () => {
    P.isValid = false; MC.emit('playerLeave', { playerId: P.id, playerName: 'Tester' });
    await MC.tick(10);
    eq(MC.errors.length, 0, MC.errors.map(String).join(' | '));
  });
  finish();
})().catch((e) => { console.error(e); failed++; finish(); });

function finish() {
  console.log(results.join('\n'));
  try { fs.rmSync(TMP, { recursive: true, force: true }); } catch { }
  console.log(failed ? `\nupgrade_test: ${failed} FAILED of ${results.length}` : `\nupgrade_test: all ${results.length} tests passed`);
  process.exit(failed ? 1 : 0);
}
