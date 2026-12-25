// กลไกเกมของสนามทดลอง: ฟิสิกส์ · ต่อสู้ · เอฟเฟกต์ · มอบ · ยิงเหตุการณ์ของ @minecraft/server ตามจังหวะเกมจริง
// ตัวเลขยึดของ Minecraft: 20 tick/วิ · เดิน 0.2158 บล็อก/tick · โดดขึ้น 0.42 · แรงโน้มถ่วง 0.08 · แรงเสียดทานพื้น 0.546
export const GROUND = 60;          // ผิวดิน (บล็อก y < 60 = หิน เหมือนตัวจำลองเดิม getTopmostBlock = 59)
const REACH = 3;                   // ระยะตีของโหมดเอาชีวิตรอด

const LIVING_HP = {
  "minecraft:player": 20, "minecraft:zombie": 20, "minecraft:husk": 20, "minecraft:drowned": 20, "minecraft:zombie_villager_v2": 20,
  "minecraft:skeleton": 20, "minecraft:stray": 20, "minecraft:wither_skeleton": 20, "minecraft:creeper": 20, "minecraft:spider": 16,
  "minecraft:cave_spider": 12, "minecraft:enderman": 40, "minecraft:witch": 26, "minecraft:pillager": 24, "minecraft:vindicator": 24,
  "minecraft:evoker": 24, "minecraft:iron_golem": 100, "minecraft:villager": 20, "minecraft:villager_v2": 20, "minecraft:cow": 10,
  "minecraft:pig": 10, "minecraft:sheep": 8, "minecraft:chicken": 4, "minecraft:wolf": 8, "minecraft:cat": 10, "minecraft:horse": 22,
  "minecraft:blaze": 20, "minecraft:slime": 16, "minecraft:warden": 500, "minecraft:piglin": 16, "minecraft:allay": 20,
  "minecraft:armor_stand": 6, "minecraft:fox": 10, "minecraft:bee": 10, "minecraft:phantom": 20, "minecraft:ravager": 100,
};
const SIZE = {
  "minecraft:cow": [0.9, 1.3], "minecraft:pig": [0.9, 0.9], "minecraft:sheep": [0.9, 1.3], "minecraft:chicken": [0.4, 0.7],
  "minecraft:spider": [1.4, 0.9], "minecraft:cave_spider": [0.7, 0.5], "minecraft:creeper": [0.6, 1.7], "minecraft:enderman": [0.6, 2.9],
  "minecraft:iron_golem": [1.4, 2.9], "minecraft:slime": [1.04, 1.04], "minecraft:wolf": [0.6, 0.85], "minecraft:horse": [1.4, 1.6],
  "minecraft:warden": [0.9, 2.9], "minecraft:ravager": [1.95, 2.2], "minecraft:bee": [0.55, 0.5], "minecraft:fox": [0.6, 0.7],
  "minecraft:item": [0.25, 0.25], "minecraft:xp_orb": [0.25, 0.25], "minecraft:arrow": [0.25, 0.25], "minecraft:snowball": [0.25, 0.25],
  "minecraft:egg": [0.25, 0.25], "minecraft:fireball": [1, 1], "minecraft:small_fireball": [0.31, 0.31], "minecraft:tnt": [0.98, 0.98],
  "minecraft:wind_charge_projectile": [0.31, 0.31], "minecraft:lightning_bolt": [0, 0], "minecraft:evocation_fang": [0.5, 0.8],
};
// ไม่มีเลือด ตีไม่ได้ (ตรงกับ NOT_A_TARGET ใน gen_fx.js + ของชั่วคราว)
const NOT_LIVING = new Set(["minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:snowball", "minecraft:egg",
  "minecraft:fireball", "minecraft:small_fireball", "minecraft:thrown_trident", "minecraft:painting", "minecraft:item_frame",
  "minecraft:boat", "minecraft:chest_boat", "minecraft:minecart", "minecraft:tnt", "minecraft:leash_knot", "minecraft:fishing_hook",
  "minecraft:lightning_bolt", "minecraft:area_effect_cloud", "minecraft:eye_of_ender_signal", "minecraft:ender_pearl",
  "minecraft:splash_potion", "minecraft:lingering_potion", "minecraft:wind_charge_projectile", "minecraft:evocation_fang",
  "minecraft:xp_bottle", "minecraft:falling_block", "minecraft:fireworks_rocket"]);
const PROJECTILE_G = { "minecraft:arrow": 0.05, "minecraft:snowball": 0.03, "minecraft:egg": 0.03, "minecraft:splash_potion": 0.05,
  "minecraft:thrown_trident": 0.05, "minecraft:ender_pearl": 0.03, "minecraft:fireball": 0, "minecraft:small_fireball": 0,
  "minecraft:wind_charge_projectile": 0 };
const PASSABLE = /(^|:)(air|fire|soul_fire|water|flowing_water|lava|flowing_lava|short_grass|tall_grass|tallgrass|deadbush|web|light_block\w*|structure_void|snow_layer|torch|soul_torch|redstone_torch|lever|\w+_button|\w+_pressure_plate|\w*carpet|\w*sign|\w*flower\w*|dandelion|poppy|vine|ladder|rail|\w+_rail|sapling|\w+_sapling)$/;

const v3 = (x = 0, y = 0, z = 0) => ({ x, y, z });
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
const norm = (a) => { const l = Math.hypot(a.x, a.y, a.z) || 1; return v3(a.x / l, a.y / l, a.z / l); };

export function createSim({ MC, M, pack, hud, view, audio, settings }) {
  const { world, system } = MC;
  const dim = M.overworld;
  const AFTER = new Set(MC.EVENTS_2X?.["world.afterEvents"] ?? []);
  const BEFORE = new Set(MC.EVENTS_2X?.["world.beforeEvents"] ?? []);
  const queue = [];
  const S = {
    tick: 0, P: null, slot: 0, hotbar: new Array(9).fill(null), spawn: v3(0.5, GROUND, 0.5), dead: false, using: null,
    cooldowns: new Map(), itemComps: new Map(), commands: new Map(), respawns: [], started: false, warnedUse: new Set(),
  };

  /* ---------------- เหตุการณ์ (after = ส่งท้าย tick แบบเกมจริง · before = ทันที ยกเลิกได้) ---------------- */
  const fire = (name, ev) => { if (AFTER.has(name)) queue.push(() => world.afterEvents[name].fire(ev)); };
  const fireBefore = (name, ev) => { if (BEFORE.has(name)) world.beforeEvents[name].fire(ev); return ev; };
  function flush() {
    let n = 0;
    while (queue.length && n++ < 600) {
      try { queue.shift()(); } catch (e) { hud.problem("error", `เหตุการณ์: ${e?.stack ?? e}`); }
    }
    if (queue.length) {
      queue.length = 0;
      hud.problem("error", "เหตุการณ์วนไม่รู้จบ (เกิน 600 ครั้งใน tick เดียว) — สกิลเรียกกันเองวนซ้ำ ตัดทิ้งแล้ว");
    }
  }

  const alive = (e) => { try { return !!e && e.isValid && !e._dead; } catch { return false; } };
  const living = (e) => alive(e) && e._living;
  const center = (e) => v3(e.location.x, e.location.y + (e._h ?? 1.8) / 2, e.location.z);

  /* ---------------- เอนทิตี้ ---------------- */
  function setup(e) {
    if (e._setup) return e;
    e._setup = true;
    const def = pack.entities.get(e.typeId);
    const [w, h] = def ? [def.width, def.height] : SIZE[e.typeId] ?? [0.6, 1.8];
    e._w = w; e._h = h;
    e._living = !NOT_LIVING.has(e.typeId);
    if (e._living && e.typeId !== "minecraft:player") {
      const hp = def?.health ?? LIVING_HP[e.typeId] ?? 20;
      e.hp.max = hp; e.hp.current = hp;
    }
    e._prev = { ...e.location };
    e._age = 0;
    e._name = def?.name ?? e.typeId.replace(/^minecraft:/, "");
    if (e._projectile === undefined) e._projectile = e.typeId in PROJECTILE_G;
    return e;
  }

  function spawnMob(type = "minecraft:zombie", at) {
    const P = S.P;
    const pos = at ?? (P ? (() => {
      const yaw = (P.rotation.y * Math.PI) / 180;
      return v3(P.location.x - Math.sin(yaw) * 5, GROUND, P.location.z + Math.cos(yaw) * 5);
    })() : v3(0.5, GROUND, 5.5));
    const e = setup(new M.Entity(type, pos, dim));
    e._arena = true;              // มอบของสนาม (มี AI ตามที่ตั้ง + เกิดใหม่เองได้)
    e._home = { ...pos };
    e.rotation = { x: 0, y: 180 };
    fire("entitySpawn", { entity: e, cause: "Spawned" });
    return e;
  }

  /* ---------------- บล็อก + ชน ---------------- */
  function blockAt(x, y, z) {
    const bx = Math.floor(x), by = Math.floor(y), bz = Math.floor(z);
    return dim.blocks.get(`${bx},${by},${bz}`) ?? (by < GROUND ? "minecraft:stone" : "minecraft:air");
  }
  const solid = (x, y, z) => !PASSABLE.test(blockAt(x, y, z));
  function boxHits(e, x, y, z) {
    const hw = Math.max(0.05, e._w / 2), h = Math.max(0.1, e._h);
    for (let bx = Math.floor(x - hw); bx <= Math.floor(x + hw - 1e-7); bx++) {
      for (let bz = Math.floor(z - hw); bz <= Math.floor(z + hw - 1e-7); bz++) {
        for (let by = Math.floor(y); by <= Math.floor(y + h - 1e-7); by++) if (solid(bx, by, bz)) return true;
      }
    }
    return false;
  }

  function move(e) {
    const v = e.velocity, L = e.location;
    if (Math.abs(v.x) > 1e-5) { const nx = L.x + v.x; if (!boxHits(e, nx, L.y, L.z)) L.x = nx; else { v.x = 0; e._bumped = true; } }
    if (Math.abs(v.z) > 1e-5) { const nz = L.z + v.z; if (!boxHits(e, L.x, L.y, nz)) L.z = nz; else { v.z = 0; e._bumped = true; } }
    const ny = L.y + v.y;
    if (!boxHits(e, L.x, ny, L.z)) {
      L.y = ny;
      e.isOnGround = !boxHits(e, L.x, L.y, L.z) && boxHits(e, L.x, L.y - 0.02, L.z) && v.y <= 0;
    } else {
      if (v.y < 0) { L.y = Math.floor(ny) + 1; e.isOnGround = true; }
      v.y = 0;
    }
    L.x = Math.max(-118, Math.min(118, L.x));
    L.z = Math.max(-118, Math.min(118, L.z));
    if (L.y < GROUND - 70) { L.y = GROUND + 1; v.y = 0; }
  }

  function physics(e, wish) {
    const v = e.velocity, onG = e.isOnGround;
    const g = e._projectile ? (PROJECTILE_G[e.typeId] ?? 0.03) : e.typeId === "minecraft:lightning_bolt" ? 0 : e.typeId === "minecraft:item" ? 0.04 : 0.08;
    const lev = e.effects?.get("levitation"), sf = e.effects?.get("slow_falling");
    if (e._projectile) {
      v.y -= g;
      v.x *= 0.99; v.y *= 0.99; v.z *= 0.99;
    } else {
      const fr = onG ? 0.546 : 0.91;
      if (wish) { v.x = v.x * fr + wish.x * (1 - fr); v.z = v.z * fr + wish.z * (1 - fr); }
      else { v.x *= fr; v.z *= fr; }
      if (lev) v.y += (0.05 * (lev.amplifier + 1) - v.y) * 0.2;
      else if (!onG || v.y > 0) v.y = (v.y - (sf && v.y < 0 ? 0.01 : g)) * 0.98;
      if (Math.abs(v.x) < 0.003) v.x = 0;
      if (Math.abs(v.z) < 0.003) v.z = 0;
    }
    const wasG = e.isOnGround;
    e._bumped = false;
    move(e);
    // ตกจากที่สูง (สกิลพุ่ง/ดีดขึ้นฟ้าจะเห็นผลจริง)
    if (!e.isOnGround) e._fallTop = lev ? e.location.y : Math.max(e._fallTop ?? e.location.y, e.location.y);
    else if (!wasG && e._fallTop !== undefined) {
      const d = e._fallTop - e.location.y;
      e._fallTop = undefined;
      const jb = e.effects?.get("jump_boost");
      const dmg = Math.ceil(d - 3 - (jb ? jb.amplifier + 1 : 0));
      if (e._living && !sf && dmg > 0) dealDamage(e, dmg, { cause: "fall" });
    }
  }

  /* ---------------- ดาเมจ / ฮีล / ตาย ---------------- */
  function armorPoints(e) {
    let n = 0;
    for (const slot of ["Head", "Chest", "Legs", "Feet"]) {
      const it = e.equip[slot];
      n += (it && pack.items.get(it.typeId)?.protection) || 0;
    }
    return n;
  }

  function dealDamage(t, amount, opts = {}) {
    if (!living(t) || typeof amount !== "number" || !(amount >= 0)) return false;
    const cause = opts.cause ?? "none";
    const src = { cause, damagingEntity: opts.damagingEntity, damagingProjectile: opts.damagingProjectile };
    const before = fireBefore("entityHurt", { hurtEntity: t, damage: amount, damageSource: src, cancel: false });
    if (before.cancel) return false;
    amount = before.damage;
    if (t === S.P && settings.god) amount = 0;
    if (/fire|lava|campfire|magma/i.test(cause) && t.effects.has("fire_resistance")) return false;
    const res = t.effects.get("resistance");
    if (res && cause !== "void" && cause !== "override") amount *= Math.max(0, 1 - 0.2 * (res.amplifier + 1));
    if (!["fall", "void", "override", "magic", "starve", "fireTick", "wither", "suicide"].includes(cause)) amount *= 1 - Math.min(20, armorPoints(t)) * 0.04;
    amount = Math.max(0, Math.round(amount * 100) / 100);
    if (t._absorb > 0 && amount > 0) { const a = Math.min(t._absorb, amount); t._absorb -= a; amount -= a; }
    const old = t.hp.current;
    t.hp.current = Math.max(0, Math.round((old - amount) * 100) / 100);
    t._hurt = 10;
    hud.floatText(center(t), amount > 0 ? `-${+amount.toFixed(1)}` : "0", amount > 0 ? "dmg" : "dmg zero");
    if (opts.damagingEntity && alive(opts.damagingEntity) && t !== opts.damagingEntity) t._lastAttacker = opts.damagingEntity;
    fire("entityHurt", { hurtEntity: t, damage: amount, damageSource: src });
    if (old !== t.hp.current) fire("entityHealthChanged", { entity: t, oldValue: old, newValue: t.hp.current });
    if (t.hp.current <= 0) die(t, src);
    hud.event("damage", `${t === S.P ? "คุณ" : t._name} โดน ${+amount.toFixed(1)}${cause !== "none" ? ` (${cause})` : ""}`);
    return true;
  }

  function heal(e, n, cause = "regeneration") {
    if (!living(e) || n <= 0) return;
    const old = e.hp.current;
    e.hp.current = Math.min(e.hp.max, old + n);
    if (e.hp.current > old) {
      hud.floatText(center(e), `+${+(e.hp.current - old).toFixed(1)}`, "heal");
      fire("entityHeal", { healedEntity: e, healing: e.hp.current - old, healSource: { cause } });
      fire("entityHealthChanged", { entity: e, oldValue: old, newValue: e.hp.current });
    }
  }

  function die(t, src) {
    if (t._dead) return;
    t._dead = true;
    t._deathTick = S.tick;
    t.velocity.x = 0; t.velocity.z = 0;
    fire("entityDie", { deadEntity: t, damageSource: src ?? { cause: "none" } });
    const by = src?.damagingEntity ? (src.damagingEntity === S.P ? "คุณ" : src.damagingEntity._name ?? src.damagingEntity.typeId) : src?.cause;
    if (t === S.P) {
      S.dead = true;
      stopUsing(false);
      hud.showDeath(by ? `โดน ${by}` : "");
    } else {
      hud.event("kill", `${t._name} ตาย${by ? ` (${by})` : ""}`);
      if (t._arena && settings.respawn) S.respawns.push({ at: S.tick + 60, type: t.typeId, home: t._home });
    }
  }

  function kill(t) {
    if (!alive(t)) return false;
    if (!t._living) { t._valid = false; return true; }
    const old = t.hp.current;
    t.hp.current = 0;
    fire("entityHealthChanged", { entity: t, oldValue: old, newValue: 0 });
    die(t, { cause: "override" });
    return true;
  }

  function respawnPlayer() {
    const P = S.P;
    P.hp.max = P._baseMax ?? 20;
    P.hp.current = P.hp.max;
    P._dead = false; P._absorb = 0; P._fire = 0;
    P.effects.clear();
    P.location = { ...S.spawn };
    P._prev = { ...S.spawn };
    P.velocity = v3();
    P.rotation = { x: 0, y: 0 };
    S.dead = false;
    hud.hideDeath();
    fire("playerSpawn", { player: P, initialSpawn: false });
  }

  function knockFrom(t, from, h = 0.4, up = 0.36) {
    const d = norm(v3(t.location.x - from.x, 0, t.location.z - from.z));
    t.velocity.x += d.x * h; t.velocity.z += d.z * h;
    t.velocity.y = Math.max(t.velocity.y, up);
    t.isOnGround = false;
  }

  function near(loc, r, filter = () => true) {
    return dim.entities.filter((e) => living(e) && filter(e) && dist(center(e), loc) <= r + (e._w ?? 0.6) / 2);
  }

  function explode(loc, r, opts = {}) {
    view.explosion(loc, r);
    audio.play("random.explode", loc, { volume: 1 });
    for (const t of dim.entities) {
      if (!living(t) || t === opts.source) continue;
      const c = center(t), d = dist(c, loc);
      if (d > r * 2) continue;
      const impact = 1 - d / (r * 2);
      const dmg = Math.floor(((impact * impact + impact) / 2) * 7 * r * 2 + 1);
      dealDamage(t, dmg, { cause: opts.source ? "entityExplosion" : "blockExplosion", damagingEntity: opts.source?._living ? opts.source : undefined });
      const dir = norm(v3(c.x - loc.x, c.y - loc.y, c.z - loc.z));
      t.velocity.x += dir.x * impact; t.velocity.z += dir.z * impact;
      t.velocity.y += Math.max(0.15, dir.y * impact);
      t.isOnGround = false;
    }
  }

  /* ---------------- มองตรงไหน (ray) ---------------- */
  function rayBox(o, d, mn, mx) {
    let t0 = 0, t1 = Infinity;
    for (const k of ["x", "y", "z"]) {
      if (Math.abs(d[k]) < 1e-9) { if (o[k] < mn[k] || o[k] > mx[k]) return null; continue; }
      let a = (mn[k] - o[k]) / d[k], b = (mx[k] - o[k]) / d[k];
      if (a > b) [a, b] = [b, a];
      t0 = Math.max(t0, a); t1 = Math.min(t1, b);
      if (t0 > t1) return null;
    }
    return t0;
  }
  /** voxel DDA: บล็อกทึบอันแรกตามแนวสายตา */
  function rayBlock(o, d, max) {
    let x = Math.floor(o.x), y = Math.floor(o.y), z = Math.floor(o.z);
    const sx = Math.sign(d.x), sy = Math.sign(d.y), sz = Math.sign(d.z);
    const tdx = sx ? Math.abs(1 / d.x) : Infinity, tdy = sy ? Math.abs(1 / d.y) : Infinity, tdz = sz ? Math.abs(1 / d.z) : Infinity;
    let tx = sx ? ((sx > 0 ? x + 1 - o.x : o.x - x) * tdx) : Infinity;
    let ty = sy ? ((sy > 0 ? y + 1 - o.y : o.y - y) * tdy) : Infinity;
    let tz = sz ? ((sz > 0 ? z + 1 - o.z : o.z - z) * tdz) : Infinity;
    let face = "Up", t = 0;
    for (let i = 0; i < 400 && t <= max; i++) {
      if (solid(x, y, z)) {
        const p = v3(o.x + d.x * t, o.y + d.y * t, o.z + d.z * t);
        return { block: v3(x, y, z), face, t, faceLocation: v3(p.x - x, p.y - y, p.z - z) };
      }
      if (tx < ty && tx < tz) { x += sx; t = tx; tx += tdx; face = sx > 0 ? "West" : "East"; }
      else if (ty < tz) { y += sy; t = ty; ty += tdy; face = sy > 0 ? "Down" : "Up"; }
      else { z += sz; t = tz; tz += tdz; face = sz > 0 ? "North" : "South"; }
    }
    return null;
  }
  function rayEntities(src, opts = {}) {
    const o = src.getHeadLocation(), d = norm(src.getViewDirection());
    const max = opts.maxDistance ?? 64;
    const wall = opts.ignoreBlockCollision ? null : rayBlock(o, d, max);
    const lim = wall ? Math.min(max, wall.t) : max;
    const out = [];
    for (const e of dim.entities) {
      if (e === src || !alive(e) || (e._living === false && !opts.includeNonLiving)) continue;
      if (opts.type && e.typeId !== opts.type) continue;
      if (opts.excludeTypes?.includes(e.typeId)) continue;
      if (opts.tags && !opts.tags.every((t) => e.tags.has(t))) continue;
      if (opts.excludeTags?.some((t) => e.tags.has(t))) continue;
      const hw = Math.max(0.15, e._w / 2);
      const t = rayBox(o, d, v3(e.location.x - hw, e.location.y, e.location.z - hw), v3(e.location.x + hw, e.location.y + Math.max(0.3, e._h), e.location.z + hw));
      if (t !== null && t <= lim) out.push({ entity: e, distance: t });
    }
    return out.sort((a, b) => a.distance - b.distance);
  }

  /* ---------------- คำสั่ง (runCommand ของสคริปต์ + ช่องแชท) ---------------- */
  function originOf(who) { return who && typeof who === "object" && who.location ? who : S.P; }
  function coords(tokens, who) {
    const o = originOf(who)?.location ?? S.spawn;
    if (tokens.length < 3) return null;
    if (tokens.slice(0, 3).every((t) => t.startsWith("^"))) {
      const [l, u, f] = tokens.slice(0, 3).map((t) => parseFloat(t.slice(1)) || 0);
      const e = originOf(who), yaw = ((e?.rotation.y ?? 0) * Math.PI) / 180;
      return v3(o.x - Math.sin(yaw) * f + Math.cos(yaw) * l, o.y + u, o.z + Math.cos(yaw) * f + Math.sin(yaw) * l);
    }
    const out = ["x", "y", "z"].map((k, i) => {
      const t = tokens[i];
      return t.startsWith("~") ? o[k] + (parseFloat(t.slice(1)) || 0) : parseFloat(t);
    });
    return out.some((n) => !Number.isFinite(n)) ? null : v3(out[0], out[1], out[2]);
  }
  function select(sel, who) {
    const self = who && typeof who === "object" ? who : null;
    if (!sel || sel === "@s") return self ? [self] : [S.P];
    if (["@p", "@a", "@r"].some((x) => sel.startsWith(x))) return [S.P];
    if (sel.startsWith("@e")) {
      const args = Object.fromEntries((sel.match(/\[(.*)\]/)?.[1] ?? "").split(",").filter(Boolean).map((kv) => kv.split("=").map((s) => s.trim())));
      const o = originOf(who).location;
      let list = dim.entities.filter((e) => alive(e));
      if (args.type) {
        const neg = args.type.startsWith("!"), t = args.type.replace(/^!/, ""), full = t.includes(":") ? t : `minecraft:${t}`;
        list = list.filter((e) => (e.typeId === full) !== neg);
      }
      if (args.tag) list = list.filter((e) => (args.tag.startsWith("!") ? !e.tags.has(args.tag.slice(1)) : e.tags.has(args.tag)));
      if (args.name) list = list.filter((e) => e.nameTag === args.name.replace(/"/g, ""));
      if (args.r) list = list.filter((e) => dist(e.location, o) <= parseFloat(args.r));
      if (args.rm) list = list.filter((e) => dist(e.location, o) >= parseFloat(args.rm));
      list.sort((a, b) => dist(a.location, o) - dist(b.location, o));
      if (args.c) list = list.slice(0, Math.abs(parseInt(args.c)));
      return list;
    }
    return sel === S.P?.name ? [S.P] : [];
  }
  function rawText(s) {
    try {
      const j = JSON.parse(s);
      return (j.rawtext ?? [j]).map((p) => p.text ?? (p.translate ? pack.lang[p.translate] ?? p.translate : "")).join("");
    } catch { return s; }
  }
  function runCommand(c, who) {
    const tk = c.match(/"[^"]*"|\{.*\}|\S+/g) ?? [];
    const head = (tk[0] ?? "").toLowerCase();
    const P = S.P;
    const rest = (i) => tk.slice(i).join(" ");
    switch (head) {
      case "execute": {
        const i = tk.findIndex((t) => t === "run");
        if (i > 0) runCommand(rest(i + 1), who);
        return;
      }
      case "say": hud.chat(`[${who?.name ?? who?._name ?? "Server"}] ${rest(1)}`); return;
      case "tell": case "msg": case "w": hud.chat(rest(2)); return;
      case "tellraw": hud.chat(rawText(rest(2))); return;
      case "title": case "titleraw": {
        const mode = tk[2], txt = head === "titleraw" ? rawText(rest(3)) : rest(3).replace(/^"|"$/g, "");
        if (mode === "title") hud.title(txt); else if (mode === "subtitle") hud.subtitle(txt);
        else if (mode === "actionbar") hud.actionBar(txt); else if (mode === "clear" || mode === "reset") hud.title("");
        return;
      }
      case "effect": {
        for (const e of select(tk[1], who)) {
          if (tk[2] === "clear") { e.effects.clear(); continue; }
          const name = (tk[2] ?? "").replace(/^minecraft:/, "");
          try { e.addEffect(name, Math.max(1, Math.round((parseFloat(tk[3]) || 30) * 20)), { amplifier: parseInt(tk[4]) || 0 }); }
          catch (err) { hud.problem("warn", `คำสั่ง effect: ${err.message}`); }
        }
        return;
      }
      case "give": { const id = tk[2]; if (id) giveItem(id.includes(":") ? id : `minecraft:${id}`, parseInt(tk[3]) || 1); return; }
      case "summon": {
        const type = tk[1]?.includes(":") ? tk[1] : `minecraft:${tk[1]}`;
        const at = coords(tk.slice(2), who) ?? originOf(who).location;
        dim.spawnEntity(type, at);
        return;
      }
      case "kill": for (const e of select(tk[1] ?? "@s", who)) kill(e); return;
      case "tp": case "teleport": {
        const hasTarget = tk[1]?.startsWith("@") || (tk.length === 3 && isNaN(parseFloat(tk[1])));
        const targets = hasTarget ? select(tk[1], who) : [originOf(who)];
        const at = coords(tk.slice(hasTarget ? 2 : 1), who) ?? (hasTarget && tk[2] ? select(tk[2], who)[0]?.location : null);
        if (at) for (const e of targets) e.teleport({ ...at });
        return;
      }
      case "damage": for (const e of select(tk[1], who)) dealDamage(e, parseFloat(tk[2]) || 1, { cause: tk[3] ?? "override" }); return;
      case "particle": hooks.particle(tk[1], coords(tk.slice(2), who) ?? originOf(who).location); return;
      case "playsound": audio.play(tk[1], coords(tk.slice(3), who) ?? originOf(who).location, { volume: parseFloat(tk[6]) || 1, pitch: parseFloat(tk[7]) || 1 }); return;
      case "camerashake": if (tk[1] === "add") view.shake(parseFloat(tk[3]) || 0.5, parseFloat(tk[4]) || 1); else view.shake(0, 0); return;
      case "playanimation": {
        // /playanimation <เป้า> <อนิเมชัน> [next_state] [blend_out_time] [stop_expression] [controller]
        const strip = (s) => (s ?? "").replace(/^"|"$/g, "");
        const opts = { nextState: strip(tk[3]) || undefined, blendOutTime: parseFloat(tk[4]) || 0, stopExpression: strip(tk[5]) || undefined, controller: strip(tk[6]) || undefined };
        for (const e of select(tk[1], who)) hooks.animation(e, tk[2], opts);
        return;
      }
      case "tag": for (const e of select(tk[1], who)) (tk[2] === "add" ? e.tags.add(tk[3]) : e.tags.delete(tk[3])); return;
      case "scriptevent": {
        const ev = { id: tk[1], message: rest(2), sourceEntity: originOf(who), sourceType: "Entity" };
        queue.push(() => system.afterEvents.scriptEventReceive?.fire(ev));
        return;
      }
      case "clear": S.hotbar.fill(null); syncHand(); return;
      default: hud.event("command", `/${c} (สนามทดลองไม่ได้จำลองผลของคำสั่งนี้)`);
    }
    void P;
  }

  /* ---------------- ของในมือ / ช่องเก็บของ ---------------- */
  const heldStack = () => S.hotbar[S.slot] ?? null;
  const infoOf = (st) => (st ? pack.items.get(st.typeId) : null);
  function syncHand() {
    const P = S.P;
    if (!P) return;
    const inv = P.getComponent("minecraft:inventory").container;
    for (let i = 0; i < 9; i++) inv.setItem(i, S.hotbar[i] ?? undefined);
    P.selectedSlotIndex = S.slot;
    P.equip.Mainhand = heldStack() ?? undefined;
    hud.hotbar(S.hotbar, S.slot, cooldownLeft);
    hud.armor(P.equip);
    view.setHeld(infoOf(heldStack()), heldStack());
  }
  function selectSlot(i) {
    const P = S.P;
    i = ((i % 9) + 9) % 9;
    if (i === S.slot) return;
    stopUsing(true);
    const prev = S.slot;
    S.slot = i;
    syncHand();
    const st = heldStack();
    if (st) hud.itemName(infoOf(st)?.name ?? st.typeId);
    fire("playerHotbarSelectedSlotChange", { player: P, previousSlotSelected: prev, newSlotSelected: i, itemStack: st ?? undefined });
  }
  function giveItem(id, amount = 1) {
    const st = new M.ItemStack(id, amount);
    const free = S.hotbar.findIndex((x) => !x);
    const i = free >= 0 ? free : S.slot;
    S.hotbar[i] = st;
    syncHand();
    hud.event("give", `ได้ ${pack.items.get(id)?.name ?? id}${amount > 1 ? ` ×${amount}` : ""}`);
  }
  function setSlotItem(i, id) {
    S.hotbar[i] = id ? new M.ItemStack(id) : null;
    syncHand();
  }
  /** ใส่/ถอด: ถือของใส่ได้ = สลับกับช่องเกราะ · มือว่าง = ถอดทั้งหมดกลับเข้าช่องว่าง */
  function toggleWear() {
    const P = S.P, st = heldStack(), info = infoOf(st);
    if (st && info?.wear) {
      const prev = P.equip[info.wear];
      P.equip[info.wear] = st;
      S.hotbar[S.slot] = prev ?? null;
      hud.event("wear", `ใส่ ${info.name} (${info.wear})`);
    } else if (!st) {
      for (const slot of ["Head", "Chest", "Legs", "Feet", "Offhand"]) {
        const it = P.equip[slot];
        if (!it) continue;
        const free = S.hotbar.findIndex((x) => !x);
        if (free < 0) break;
        S.hotbar[free] = it;
        P.equip[slot] = undefined;
      }
    } else hud.hint("ไอเทมนี้ใส่ไม่ได้ (ไม่มี minecraft:wearable)");
    syncHand();
  }
  function unequip(slot) {
    const P = S.P, it = P.equip[slot];
    if (!it) return;
    const free = S.hotbar.findIndex((x) => !x);
    if (free < 0) return hud.hint("ช่องเก็บของเต็ม");
    S.hotbar[free] = it;
    P.equip[slot] = undefined;
    syncHand();
  }

  /* ---------------- คูลดาวน์ของไอเทม (minecraft:cooldown + startItemCooldown) ---------------- */
  function cooldownLeft(cat) { const until = S.cooldowns.get(cat); return until ? Math.max(0, until - S.tick) : 0; }
  function startCooldown(cat, ticks) { if (cat && ticks > 0) S.cooldowns.set(cat, S.tick + ticks); }

  /* ---------------- custom component ของไอเทม (itemComponentRegistry) ---------------- */
  function callComp(info, method, ev) {
    if (!info) return false;
    let any = false;
    for (const [name, params] of Object.entries(info.custom)) {
      const comp = S.itemComps.get(name);
      if (typeof comp?.[method] !== "function") continue;
      any = true;
      try { comp[method](ev, { params }); } catch (e) { hud.problem("error", `${name}.${method}: ${e?.stack ?? e}`); }
    }
    return any;
  }

  /* ---------------- ใช้ไอเทม (คลิกขวา) / ตี (คลิกซ้าย) ---------------- */
  function useDown() {
    const P = S.P, st = heldStack(), info = infoOf(st);
    if (!alive(P) || S.dead) return;
    fire("playerSwingStart", { player: P, heldItemStack: st ?? undefined, swingSource: "Use" });
    if (!st) return;
    if (info?.cooldown && cooldownLeft(info.cooldown.category) > 0) return hud.hint(`คูลดาวน์อีก ${(cooldownLeft(info.cooldown.category) / 20).toFixed(1)} วิ`);
    const hasComp = callComp(info, "onUse", { source: P, itemStack: st });
    const usable = !info || info.useMods || info.food;
    if (!usable) {
      if (!hasComp && !S.warnedUse.has(st.typeId)) {
        S.warnedUse.add(st.typeId);
        hud.hint("⚠ ไอเทมนี้ไม่มี minecraft:use_modifiers — ในเกมจริงคลิกขวาจะไม่ยิง itemUse (สกิลแบบกดใช้ไม่ทำงาน)", 6000);
      }
      return;
    }
    const b = fireBefore("itemUse", { source: P, itemStack: st, cancel: false });
    if (b.cancel) return;
    fire("itemUse", { source: P, itemStack: st });
    if (info?.cooldown) startCooldown(info.cooldown.category, info.cooldown.ticks);
    const dur = info?.useTicks ?? 0;
    if (dur > 0) {
      S.using = { st, info, start: S.tick, dur };
      fire("itemStartUse", { source: P, itemStack: st, useDuration: dur });
    }
    view.swing("use");
  }
  function stopUsing(released) {
    const u = S.using;
    if (!u) return;
    S.using = null;
    const left = Math.max(0, u.dur - (S.tick - u.start));
    if (released) fire("itemReleaseUse", { source: S.P, itemStack: u.st, useDuration: left });
    fire("itemStopUse", { source: S.P, itemStack: u.st, useDuration: left });
  }
  function useUp() { stopUsing(true); }

  function attack() {
    const P = S.P;
    if (!alive(P) || S.dead) return;
    const st = heldStack(), info = infoOf(st);
    view.swing("attack");
    fire("playerSwingStart", { player: P, heldItemStack: st ?? undefined, swingSource: "Attack" });
    const hit = rayEntities(P, { maxDistance: REACH })[0];
    if (!hit) return;
    const t = hit.entity;
    if (!t._living) return;
    let dmg = info?.damage ?? 1;
    const str = P.effects.get("strength"), weak = P.effects.get("weakness");
    if (str) dmg += 3 * (str.amplifier + 1);
    if (weak) dmg -= 4 * (weak.amplifier + 1);
    const crit = !P.isOnGround && P.velocity.y < 0;
    if (crit) dmg *= 1.5;
    dmg = Math.max(0, dmg);
    // ช่วงอมตะหลังโดนตี 10 tick: ตีซ้ำได้แค่ส่วนที่แรงกว่าเดิม (แบบเกม)
    if (t._iframe > 0) dmg = dmg > (t._lastMelee ?? 0) ? dmg - (t._lastMelee ?? 0) : 0;
    fire("entityHitEntity", { damagingEntity: P, hitEntity: t });
    callComp(info, "onHitEntity", { attackingEntity: P, hitEntity: t, itemStack: st ?? undefined, hadEffect: false });
    if (dmg > 0) {
      dealDamage(t, dmg, { cause: "entityAttack", damagingEntity: P });
      if (t._iframe <= 0 || t._iframe === undefined) { t._iframe = 10; t._lastMelee = dmg; } else t._lastMelee += dmg;
      knockFrom(t, P.location, P.isSprinting ? 0.9 : 0.4);
      if (crit) view.burst("minecraft:critical_hit_emitter", center(t), 8);
    }
  }

  /* ---------------- มอบ ---------------- */
  function mobAI(e) {
    const P = S.P;
    if (!e._arena || !alive(P)) return null;
    const dx = P.location.x - e.location.x, dz = P.location.z - e.location.z, d = Math.hypot(dx, dz);
    e.rotation = { x: 0, y: (Math.atan2(-dx, dz) * 180) / Math.PI };
    if (settings.mobMode !== "fight" || S.dead || !e._living) return null;
    let wish = null;
    if (d > 1.0) {
      const sp = 0.115 * speedMult(e);
      wish = v3((dx / d) * sp, 0, (dz / d) * sp);
      if (e._bumped && e.isOnGround) e.velocity.y = 0.42;
    }
    if (d < 1.6 && Math.abs(P.location.y - e.location.y) < 1.6 && S.tick - (e._lastAtk ?? -99) >= 20) {
      e._lastAtk = S.tick;
      e._swing = 8;
      fire("entityHitEntity", { damagingEntity: e, hitEntity: P });
      if (!(P._iframe > 0) && dealDamage(P, 3, { cause: "entityAttack", damagingEntity: e })) {
        P._iframe = 10;
        knockFrom(P, e.location);
      }
    }
    return wish;
  }
  function speedMult(e) {
    const sp = e.effects.get("speed"), sl = e.effects.get("slowness");
    return (sp ? 1 + 0.2 * (sp.amplifier + 1) : 1) * (sl ? Math.max(0, 1 - 0.15 * (sl.amplifier + 1)) : 1);
  }

  /* ---------------- เอฟเฟกต์ / ไฟ / ของชั่วคราว ---------------- */
  function tickEffects(e) {
    for (const [name, ef] of e.effects) {
      ef.duration--;
      if (ef.duration <= 0) {
        e.effects.delete(name);
        if (name === "health_boost") { e.hp.max = e._baseMax ?? 20; e.hp.current = Math.min(e.hp.current, e.hp.max); }
        if (name === "absorption") e._absorb = 0;
        continue;
      }
      const a = ef.amplifier;
      if (name === "regeneration" && S.tick % Math.max(1, 50 >> a) === 0) heal(e, 1);
      else if (name === "poison" && S.tick % Math.max(1, 25 >> a) === 0 && e.hp.current > 1) dealDamage(e, 1, { cause: "magic" });
      else if (name === "fatal_poison" && S.tick % Math.max(1, 25 >> a) === 0) dealDamage(e, 1, { cause: "magic" });
      else if (name === "wither" && S.tick % Math.max(1, 40 >> a) === 0) dealDamage(e, 1, { cause: "wither" });
    }
    if (e._fire > 0) {
      e._fire--;
      if (e._fire % 20 === 0 && !e.effects.has("fire_resistance")) dealDamage(e, 1, { cause: "fireTick" });
      if (S.tick % 3 === 0) view.burst("minecraft:basic_flame_particle", center(e), 1);
    }
  }

  function special(e) {
    switch (e.typeId) {
      case "minecraft:lightning_bolt":
        if (e._age === 1) {
          view.lightning(e.location);
          audio.play("ambient.weather.thunder", e.location, { volume: 1 });
          for (const t of near(e.location, 3)) { dealDamage(t, 5, { cause: "lightning" }); t._fire = Math.max(t._fire ?? 0, 160); }
        }
        if (e._age > 12) e._valid = false;
        return;
      case "minecraft:evocation_fang":
        if (e._age === 14) for (const t of near(e.location, 1.2)) dealDamage(t, 6, { cause: "magic" });
        if (e._age > 22) e._valid = false;
        return;
      case "minecraft:tnt":
        if (e._age >= 80) { e._valid = false; explode(center(e), 4, { source: e }); }
        return;
      case "minecraft:item":
        if (e._age > 1200) e._valid = false;
        return;
      case "minecraft:xp_orb": {
        const P = S.P;
        if (alive(P) && dist(P.location, e.location) < 1.2) e._valid = false;
        return;
      }
      default:
        if (e._projectile) projectileStep(e);
    }
  }
  function projectileStep(e) {
    if (e.isOnGround || e._bumped) {
      if (e.typeId === "minecraft:fireball" || e.typeId === "minecraft:small_fireball") { e._valid = false; explode(center(e), e.typeId === "minecraft:fireball" ? 1 : 0.5); }
      else if (e.typeId === "minecraft:arrow") { e._stuck = (e._stuck ?? 0) + 1; e.velocity = v3(); if (e._stuck > 100) e._valid = false; }
      else e._valid = false;
      return;
    }
    if (e._age < 2) return;
    const t = near(center(e), 0.6, (x) => x !== e._owner)[0];
    if (!t) return;
    const sp = Math.hypot(e.velocity.x, e.velocity.y, e.velocity.z);
    const dmg = { "minecraft:arrow": Math.ceil(sp * 2), "minecraft:small_fireball": 5, "minecraft:fireball": 6, "minecraft:thrown_trident": 8 }[e.typeId] ?? 0;
    if (AFTER.has("projectileHitEntity")) {
      fire("projectileHitEntity", { projectile: e, source: e._owner, dimension: dim, location: { ...e.location }, hitVector: { ...e.velocity },
        getEntityHit: () => ({ entity: t }) });
    }
    dealDamage(t, dmg, { cause: "projectile", damagingProjectile: e, damagingEntity: e._owner });
    knockFrom(t, e.location, e.typeId === "minecraft:wind_charge_projectile" ? 1.2 : 0.3, e.typeId === "minecraft:wind_charge_projectile" ? 0.8 : 0.3);
    if (e.typeId === "minecraft:small_fireball") t._fire = Math.max(t._fire ?? 0, 100);
    e._valid = false;
  }

  /* ---------------- tick ---------------- */
  function playerWish(input) {
    const P = S.P;
    if (S.dead || !alive(P)) return null;
    const yaw = (P.rotation.y * Math.PI) / 180;
    const f = v3(-Math.sin(yaw), 0, Math.cos(yaw)), r = v3(-Math.cos(yaw), 0, -Math.sin(yaw));
    let mx = f.x * input.fwd + r.x * input.strafe, mz = f.z * input.fwd + r.z * input.strafe;
    const l = Math.hypot(mx, mz);
    if (l < 1e-6) return v3();
    let sp = input.sneak ? 0.0655 : input.sprint && input.fwd > 0 ? 0.2806 : 0.2158;
    sp *= speedMult(P);
    if (S.using) sp *= S.using.info?.moveMod ?? 0.2;
    mx = (mx / l) * sp; mz = (mz / l) * sp;
    return v3(mx, 0, mz);
  }

  async function step(input) {
    const P = S.P;
    S.tick++;
    // ผู้เล่น
    P.isSneaking = !!input.sneak && !S.dead;
    P.isSprinting = !!input.sprint && input.fwd > 0 && !input.sneak && !S.using && !S.dead;
    P.rotation = { x: input.pitch, y: input.yaw };
    for (const e of dim.entities) if (e._setup) e._prev = { ...e.location };
    const wish = playerWish(input);
    if (input.jump && P.isOnGround && !S.dead) {
      const jb = P.effects.get("jump_boost");
      P.velocity.y = 0.42 + (jb ? 0.1 * (jb.amplifier + 1) : 0);
      P.isOnGround = false;
      if (P.isSprinting) { const yaw = (P.rotation.y * Math.PI) / 180; P.velocity.x += -Math.sin(yaw) * 0.2; P.velocity.z += Math.cos(yaw) * 0.2; }
    }
    if (!S.dead) physics(P, wish);
    P.isFalling = !P.isOnGround && P.velocity.y < 0;
    P.isJumping = !!input.jump && !P.isOnGround;
    // มอบ + ของอื่น ๆ
    for (const e of [...dim.entities]) {
      if (e === P || !e._setup || !e.isValid) continue;
      e._age++;
      if (e._dead) { if (S.tick - e._deathTick > 20) e._valid = false; continue; }
      const w = e._living ? mobAI(e) : null;
      if (e.typeId !== "minecraft:lightning_bolt" && e.typeId !== "minecraft:evocation_fang") physics(e, w);
      special(e);
      // ไม่ให้ซ้อนทับผู้เล่น
      if (e._living && alive(P)) {
        const dx = e.location.x - P.location.x, dz = e.location.z - P.location.z, d = Math.hypot(dx, dz), min = (e._w + P._w) / 2;
        if (d < min && d > 1e-4 && Math.abs(e.location.y - P.location.y) < 1.5) { e.location.x += (dx / d) * (min - d) * 0.5; e.location.z += (dz / d) * (min - d) * 0.5; }
      }
    }
    // ใช้ไอเทมจนครบเวลา (กิน / ชาร์จที่ use_duration สั้น)
    if (S.using && S.tick - S.using.start >= S.using.dur) {
      const u = S.using;
      S.using = null;
      fire("itemCompleteUse", { source: P, itemStack: u.st, useDuration: 0 });
      fire("itemStopUse", { source: P, itemStack: u.st, useDuration: 0 });
      callComp(u.info, u.info?.food ? "onConsume" : "onCompleteUse", { source: P, itemStack: u.st });
    }
    flush();
    await M.advance(1);                                     // สคริปต์ของแพ็ก (runInterval / runTimeout / system.run)
    flush();
    for (const e of dim.entities) {
      if (!e._setup || !living(e)) continue;
      if (e._hurt > 0) e._hurt--;
      if (e._iframe > 0) e._iframe--;
      if (e._swing > 0) e._swing--;
      tickEffects(e);
    }
    flush();
    // มอบที่ตายแล้วเกิดใหม่
    for (const r of S.respawns.splice(0)) {
      if (r.at > S.tick) { S.respawns.push(r); continue; }
      spawnMob(r.type, r.home);
    }
    if (dim.entities.length > 300) {
      const keep = dim.entities.filter((e) => e.isValid || e === P);
      dim.entities.splice(0, dim.entities.length, ...keep);
    }
  }

  /* ---------------- เริ่มเกม (ลำดับเดียวกับตอนเข้าโลกจริง) ---------------- */
  function start() {
    const reg = {
      customCommandRegistry: {
        registerCommand(def, cb) { if (def?.name) S.commands.set(def.name, { def, cb }); },
        registerEnum() { },
      },
      itemComponentRegistry: { registerCustomComponent(name, comp) { S.itemComps.set(name, comp); } },
      blockComponentRegistry: { registerCustomComponent() { } },
    };
    try { system.beforeEvents.startup.fire(reg); } catch (e) { hud.problem("error", `startup: ${e?.stack ?? e}`); }
    const P = setup(new M.Player("Tester", { ...S.spawn }, dim));
    Object.assign(P, { isJumping: false, isEmoting: false, isFlying: false, isClimbing: false, isSleeping: false, _w: 0.6, _h: 1.8 });
    P._baseMax = 20;
    P._name = "คุณ";
    S.P = P;
    const z = spawnMob("minecraft:zombie", v3(0.5, GROUND, 5.5));
    z.nameTag = "";
    let i = 0;
    for (const id of pack.items.keys()) { if (i < 9) S.hotbar[i++] = new M.ItemStack(id); }
    syncHand();
    fire("worldLoad", {});
    fire("playerJoin", { playerId: P.id, playerName: P.name });
    fire("playerSpawn", { player: P, initialSpawn: true });
    flush();
    S.started = true;
    const unused = [...pack.items.values()].filter((x) => Object.keys(x.custom).length && !Object.keys(x.custom).some((k) => S.itemComps.has(k)));
    for (const it of unused) hud.problem("warn", `${it.id}: มีคอมโพเนนต์ ${Object.keys(it.custom).join(", ")} แต่สคริปต์ไม่ได้ลงทะเบียน (itemComponentRegistry) — ในเกมจริงไอเทมนี้โหลดไม่ผ่าน`);
  }

  /** ช่องแชท: "/" = คำสั่ง (คำสั่งของแพ็กก่อน แล้วค่อยคำสั่งเกม) · อื่น ๆ = ข้อความ */
  function chat(text) {
    const P = S.P;
    if (!text.startsWith("/")) { hud.chat(`<${P.name}> ${text}`); return; }
    const c = text.slice(1).trim();
    const [name, ...args] = c.match(/"[^"]*"|\S+/g) ?? [];
    const cmd = S.commands.get(name) ?? [...S.commands.values()].find((x) => x.def.name.split(":")[1] === name);
    if (cmd) {
      const params = [...(cmd.def.mandatoryParameters ?? []), ...(cmd.def.optionalParameters ?? [])];
      const vals = params.map((p, k) => {
        const a = args[k]?.replace(/^"|"$/g, "");
        if (a === undefined) return undefined;
        const t = String(p.type);
        if (/Integer|^1$/.test(t)) return parseInt(a);
        if (/Float|^2$/.test(t)) return parseFloat(a);
        if (/Boolean|^0$/.test(t)) return a === "true";
        return a;
      });
      try {
        const r = cmd.cb({ sourceEntity: P, initiator: P, sourceType: "Entity" }, ...vals);
        if (r?.message) hud.chat(r.message);
      } catch (e) { hud.problem("error", `คำสั่ง /${name}: ${e?.stack ?? e}`); }
      return;
    }
    try { P.runCommand(c); } catch (e) { hud.chat(`§c${e.message}`); }
  }

  /* ---------------- ตัวเชื่อมกับตัวจำลอง @minecraft/server (globalThis.__GEN_ARENA) ---------------- */
  const hooks = {
    spawn(e) {
      setup(e);
      if (e.typeId === "minecraft:item") e._icon = pack.items.get(e._item?.typeId)?.icon;
      if (S.started) fire("entitySpawn", { entity: e, cause: "Spawned" });
    },
    remove(e) { fire("entityRemove", { removedEntityId: e.id, typeId: e.typeId }); },
    kill: (e) => kill(e),
    damage: (e, amount, opts) => dealDamage(e, amount, opts),
    effect(e, name, dur, amp) {
      if (name === "instant_health") { e.effects.delete(name); heal(e, 4 << amp, "magic"); }
      else if (name === "instant_damage") { e.effects.delete(name); dealDamage(e, 6 << amp, { cause: "magic" }); }
      else if (name === "health_boost") { e._baseMax ??= e.hp.max; e.hp.max = e._baseMax + 4 * (amp + 1); }
      else if (name === "absorption") e._absorb = 4 * (amp + 1);
      if (AFTER.has("effectAdd")) fire("effectAdd", { entity: e, effect: { typeId: name, duration: dur, amplifier: amp, displayName: name } });
    },
    particle(id, loc, vars) { if (loc) view.particle(id, loc, vars); },
    sound(id, loc, opts) { audio.play(id, loc ?? S.P?.location, opts); },
    explosion(loc, r, opts) { explode(loc, r, opts ?? {}); },
    teleport(e) { if (e._prev && dist(e._prev, e.location) > 3) e._prev = { ...e.location }; },
    animation(e, name, opts) {
      const ok = view.animate(e, name, opts ?? {});
      hud.event("animation", `${e._name ?? e.typeId}: ${name}${ok === false ? " (ไม่มีในแพ็ก/โมเดลนี้เล่นไม่ได้ — อนิเมชันของเกมสนามยังไม่มี)" : ""}`);
    },
    actionBar: (t) => hud.actionBar(t),
    title: (t, opts) => hud.title(t, opts),
    subtitle: (t) => hud.subtitle(t),
    message: (m) => hud.chat(m),
    cameraFade: (opts) => hud.fade(opts),
    command: (c, who) => runCommand(c, who),
    block: (loc, type) => view.setBlock(loc, type),
    eyeHeight: (e) => (e.typeId === "minecraft:player" ? (e.isSneaking ? 1.27 : 1.62) : Math.max(0.2, (e._h ?? 1.8) * 0.85)),
    raycastEntities: (e, opts) => rayEntities(e, opts),
    raycastBlock(e, opts) { const r = rayBlock(e.getHeadLocation(), norm(e.getViewDirection()), opts?.maxDistance ?? 64); return r && { block: r.block, face: r.face, faceLocation: r.faceLocation }; },
    getCooldown: (p, cat) => cooldownLeft(cat),
    startCooldown: (p, cat, ticks) => startCooldown(cat, ticks),
    showForm: (form, player) => hud.showForm(form, player),
  };

  return {
    S, hooks, start, step, attack, useDown, useUp, selectSlot, toggleWear, unequip, giveItem, setSlotItem, spawnMob, chat,
    respawnPlayer, alive, kill, heal: (n) => heal(S.P, n), buttonInput(button, state) {
      if (S.P) fire("playerButtonInput", { player: S.P, button, newButtonState: state });
    },
    clearMobs() { for (const e of dim.entities) if (e !== S.P && e._setup && e.isValid) e._valid = false; },
    entities: () => dim.entities,
  };
}
