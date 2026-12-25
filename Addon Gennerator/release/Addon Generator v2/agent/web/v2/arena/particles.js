// พาร์ติเคิลของแพ็กแบบมีรูป (RP/particles + basic_render_parameters.texture) — ย่อจากระบบพาร์ติเคิลของเกม:
// ตัวปล่อย (instant/steady · point/sphere/box/disc) · ความเร็วเริ่ม · แรงเร่ง/แรงหน่วง · อายุ · ขนาด · uv/flipbook · สี (ค่าคงที่/Molang/gradient)
// Molang ในพาร์ติเคิล: v.particle_age, v.particle_lifetime, v.particle_random_1..4, v.emitter_age, v.emitter_random_1..4 + ตัวแปรจาก MolangVariableMap
import * as THREE from "three";
import { compile, constant, num } from "./molang.js";

const C = (x, d = 0) => { if (x == null) return () => d; const k = constant(x); if (k != null) return () => k; const f = compile(x); return (ctx) => num(f(ctx)); };
const C3 = (a, d = 0) => (Array.isArray(a) ? [C(a[0], d), C(a[1], d), C(a[2], d)] : null);

function hexColor(s) {
  const h = String(s).replace("#", "");
  if (h.length === 8) return [parseInt(h.slice(2, 4), 16) / 255, parseInt(h.slice(4, 6), 16) / 255, parseInt(h.slice(6, 8), 16) / 255, parseInt(h.slice(0, 2), 16) / 255];
  if (h.length === 6) return [parseInt(h.slice(0, 2), 16) / 255, parseInt(h.slice(2, 4), 16) / 255, parseInt(h.slice(4, 6), 16) / 255, 1];
  return [1, 1, 1, 1];
}
/** สีของ particle_appearance_tinting → ฟังก์ชัน (ctx) → [r,g,b,a] */
function colorFn(col) {
  if (col == null) return () => [1, 1, 1, 1];
  if (typeof col === "string") { const c = hexColor(col); return () => c; }
  if (Array.isArray(col)) {
    const f = col.map((x, i) => C(x, i === 3 ? 1 : 1));
    const scale = col.every((x) => typeof x !== "number" || x <= 1) ? 1 : 1 / 255;
    return (ctx) => [f[0](ctx) * scale, f[1](ctx) * scale, f[2](ctx) * scale, f[3] ? f[3](ctx) * (col.length > 3 && scale !== 1 ? scale : 1) : 1];
  }
  if (typeof col === "object" && col.gradient) {
    const g = Array.isArray(col.gradient) ? col.gradient.map((c, i, a) => [a.length > 1 ? i / (a.length - 1) : 0, c]) : Object.entries(col.gradient).map(([t, c]) => [parseFloat(t), c]);
    const stops = g.filter(([t]) => Number.isFinite(t)).sort((a, b) => a[0] - b[0]).map(([t, c]) => [t, typeof c === "string" ? hexColor(c) : Array.isArray(c) ? [num(c[0]), num(c[1]), num(c[2]), num(c[3] ?? 1)] : [1, 1, 1, 1]]);
    const it = C(col.interpolant, 0);
    if (!stops.length) return () => [1, 1, 1, 1];
    return (ctx) => {
      const t = it(ctx);
      if (t <= stops[0][0]) return stops[0][1];
      for (let i = 1; i < stops.length; i++) {
        if (t <= stops[i][0]) {
          const [t0, a] = stops[i - 1], [t1, b] = stops[i], k = (t - t0) / Math.max(1e-6, t1 - t0);
          return a.map((x, j) => x + (b[j] - x) * k);
        }
      }
      return stops[stops.length - 1][1];
    };
  }
  return () => [1, 1, 1, 1];
}

/** particle_effect (JSON) → คำอธิบายที่คำนวณเร็ว */
function compileEffect(pe, texUrl) {
  const c = pe.components || {};
  const g = (k) => c[`minecraft:${k}`];
  const shapeKey = ["sphere", "box", "disc", "point", "entity_aabb", "custom"].find((k) => g(`emitter_shape_${k}`)) ?? "point";
  const sh = g(`emitter_shape_${shapeKey}`) || {};
  const bb = g("particle_appearance_billboard") || {};
  const uv = bb.uv || {};
  const fb = uv.flipbook;
  const tw = num(uv.texture_width) || 1, th = num(uv.texture_height) || 1;
  const mat = String(pe.description?.basic_render_parameters?.material || "particles_alpha");
  const steady = g("emitter_rate_steady");
  const once = g("emitter_lifetime_once"), loop = g("emitter_lifetime_looping"), lexpr = g("emitter_lifetime_expression");
  const motion = g("particle_motion_dynamic") || {};
  return {
    texture: texUrl(pe.description?.basic_render_parameters?.texture),
    blend: /add/.test(mat) ? "add" : /blend/.test(mat) ? "blend" : "alpha",
    instant: g("emitter_rate_instant") ? C(g("emitter_rate_instant").num_particles, 10) : null,
    rate: steady ? C(steady.spawn_rate, 1) : null, maxP: steady ? C(steady.max_particles, 50) : null,
    active: once ? C(once.active_time, 10) : loop ? C(loop.active_time, 10) : lexpr ? () => 1 : () => (steady ? 1 : 0.05),
    shape: shapeKey, radius: C(sh.radius, 0), offset: C3(sh.offset), halfDims: C3(sh.half_dimensions), dir: sh.direction ?? "outwards",
    dirFn: Array.isArray(sh.direction) ? C3(sh.direction) : null, surface: !!sh.surface_only, normal: C3(sh.plane_normal),
    life: C(g("particle_lifetime_expression")?.max_lifetime, 1),
    speed: C(g("particle_initial_speed"), 0),
    accel: C3(motion.linear_acceleration), drag: C(motion.linear_drag_coefficient, 0),
    size: Array.isArray(bb.size) ? [C(bb.size[0], 0.1), C(bb.size[1], 0.1)] : [C(bb.size ?? 0.1, 0.1), C(bb.size ?? 0.1, 0.1)],
    uv: fb ? null : [C(uv.uv?.[0], 0), C(uv.uv?.[1], 0), C(uv.uv_size?.[0], tw), C(uv.uv_size?.[1], th)],
    flip: fb ? { base: [C(fb.base_UV?.[0]), C(fb.base_UV?.[1])], size: [num(fb.size_UV?.[0]) || tw, num(fb.size_UV?.[1]) || th], step: [num(fb.step_UV?.[0]), num(fb.step_UV?.[1])],
      fps: num(fb.frames_per_second) || 8, max: C(fb.max_frame, 1), stretch: !!fb.stretch_to_lifetime, loop: !!fb.loop } : null,
    tw, th,
    color: colorFn(g("particle_appearance_tinting")?.color),
  };
}

const VS = `attribute float size; attribute vec4 rgba; attribute vec4 uvr; varying vec4 vC; varying vec4 vU; uniform float scale;
  void main(){ vC = rgba; vU = uvr; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_PointSize = size * scale / max(0.05, -mv.z); gl_Position = projectionMatrix * mv; }`;
const FS = `uniform sampler2D map; uniform float cut; varying vec4 vC; varying vec4 vU;
  void main(){ vec2 p = gl_PointCoord; vec2 uv = vec2(vU.x + p.x * vU.z, 1.0 - (vU.y + p.y * vU.w)); vec4 t = texture2D(map, uv) * vC;
    if (t.a < cut) discard; gl_FragColor = t; }`;

/** 1 รูป + 1 แบบผสมสี = Points 1 ก้อน */
class Batch {
  constructor(scene, tex, blend, max = 3000) {
    this.max = max;
    this.p = [];
    this.pos = new Float32Array(max * 3); this.col = new Float32Array(max * 4); this.uvr = new Float32Array(max * 4); this.size = new Float32Array(max);
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(this.pos, 3).setUsage(THREE.DynamicDrawUsage));
    geo.setAttribute("rgba", new THREE.BufferAttribute(this.col, 4).setUsage(THREE.DynamicDrawUsage));
    geo.setAttribute("uvr", new THREE.BufferAttribute(this.uvr, 4).setUsage(THREE.DynamicDrawUsage));
    geo.setAttribute("size", new THREE.BufferAttribute(this.size, 1).setUsage(THREE.DynamicDrawUsage));
    this.geo = geo;
    this.mat = new THREE.ShaderMaterial({
      uniforms: { map: { value: tex }, scale: { value: 600 }, cut: { value: blend === "alpha" ? 0.1 : 0.01 } }, vertexShader: VS, fragmentShader: FS,
      transparent: blend !== "alpha", depthWrite: blend === "alpha", blending: blend === "add" ? THREE.AdditiveBlending : THREE.NormalBlending,
    });
    this.points = new THREE.Points(geo, this.mat);
    this.points.frustumCulled = false;
    scene.add(this.points);
  }
}

export function createPackParticles(scene, pack) {
  const defs = new Map(), batches = new Map(), emitters = [];
  const loader = new THREE.TextureLoader();
  let scale = 600;
  function def(id) {
    if (defs.has(id)) return defs.get(id);
    const p = pack.particles.get(id);
    let d = null;
    if (p?.raw && p.texture) { try { d = compileEffect(p.raw.particle_effect ?? p.raw, pack.texUrl); } catch { d = null; } }
    defs.set(id, d);
    return d;
  }
  function batch(d) {
    const key = d.texture + "|" + d.blend;
    let b = batches.get(key);
    if (!b) {
      const t = loader.load(d.texture);
      t.magFilter = THREE.NearestFilter;
      t.colorSpace = THREE.SRGBColorSpace;
      b = new Batch(scene, t, d.blend);
      b.mat.uniforms.scale.value = scale;
      batches.set(key, b);
    }
    return b;
  }
  /** MolangVariableMap ({"variable.x": 1, "variable.dir": {x,y,z}}) → ตัวแปร v.* */
  function varsOf(vars) {
    const v = {};
    for (const [k, x] of Object.entries(vars || {})) {
      const name = k.replace(/^(variable|v)\./i, "").toLowerCase();
      if (x && typeof x === "object") for (const [kk, xx] of Object.entries(x)) v[`${name}.${kk}`] = num(xx);
      else v[name] = x;
    }
    return v;
  }
  function spawnOne(d, em, b) {
    const v = { ...em.v, particle_random_1: Math.random(), particle_random_2: Math.random(), particle_random_3: Math.random(), particle_random_4: Math.random(), particle_age: 0 };
    const ctx = { v, t: {}, c: {}, q: () => 0 };
    v.particle_lifetime = Math.max(0.05, d.life(ctx));
    // จุดเกิด + ทิศ
    const off = d.offset ? d.offset.map((f) => f(ctx)) : [0, 0, 0];
    let p = [0, 0, 0];
    const r = d.radius(ctx);
    if (d.shape === "sphere") {
      const u = Math.random() * 2 - 1, th = Math.random() * Math.PI * 2, s = Math.sqrt(1 - u * u), rr = d.surface ? r : r * Math.cbrt(Math.random());
      p = [s * Math.cos(th) * rr, u * rr, s * Math.sin(th) * rr];
    } else if (d.shape === "box" && d.halfDims) {
      p = d.halfDims.map((f) => (Math.random() * 2 - 1) * f(ctx));
    } else if (d.shape === "disc") {
      const n = new THREE.Vector3(...(d.normal ? d.normal.map((f) => f(ctx)) : [0, 1, 0]));
      if (n.lengthSq() < 1e-6) n.set(0, 1, 0);
      n.normalize();
      const a = new THREE.Vector3(1, 0, 0);
      if (Math.abs(n.dot(a)) > 0.9) a.set(0, 0, 1);
      const t1 = a.clone().cross(n).normalize(), t2 = n.clone().cross(t1);
      const ang = Math.random() * Math.PI * 2, rr = d.surface ? r : r * Math.sqrt(Math.random());
      p = t1.multiplyScalar(Math.cos(ang) * rr).add(t2.multiplyScalar(Math.sin(ang) * rr)).toArray();
    }
    let dir;
    if (d.dirFn) dir = d.dirFn.map((f) => f(ctx));
    else if (d.dir === "inwards") dir = [-p[0], -p[1], -p[2]];
    else dir = Math.hypot(...p) > 1e-6 ? p.slice() : [Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5];
    const dl = Math.hypot(...dir) || 1;
    const sp = d.speed(ctx);
    b.p.push({ d, ctx, x: em.x + p[0] + off[0], y: em.y + p[1] + off[1], z: em.z + p[2] + off[2], vx: (dir[0] / dl) * sp, vy: (dir[1] / dl) * sp, vz: (dir[2] / dl) * sp });
    if (b.p.length > b.max) b.p.shift();
  }
  /** true = แพ็กมีพาร์ติเคิลนี้แบบมีรูป (วาดเอง) · false = ให้ระบบจุดสีเดิมวาด */
  function emit(id, loc, vars) {
    const d = def(id);
    if (!d?.texture) return false;
    const em = { d, x: loc.x, y: loc.y, z: loc.z, age: 0, acc: 0, n: 0, v: { ...varsOf(vars), emitter_random_1: Math.random(), emitter_random_2: Math.random(), emitter_random_3: Math.random(), emitter_random_4: Math.random(), emitter_age: 0 } };
    const ctx = { v: em.v, t: {}, c: {}, q: () => 0 };
    em.active = Math.min(5, Math.max(0.01, d.active(ctx)));
    const b = batch(d);
    if (d.instant) for (let i = 0, n = Math.min(400, Math.max(0, Math.round(d.instant(ctx)))); i < n; i++) spawnOne(d, em, b);
    if (d.rate) { em.rate = d.rate(ctx); em.max = Math.min(400, d.maxP(ctx)); emitters.push(em); }
    return true;
  }
  function update(dt) {
    for (let i = emitters.length - 1; i >= 0; i--) {
      const em = emitters[i];
      em.age += dt;
      em.v.emitter_age = em.age;
      const b = batch(em.d);
      em.acc += em.rate * dt;
      while (em.acc >= 1 && em.n < em.max) { em.acc -= 1; em.n++; spawnOne(em.d, em, b); }
      if (em.age >= em.active) emitters.splice(i, 1);
    }
    for (const b of batches.values()) {
      const keep = [];
      for (const q of b.p) {
        const v = q.ctx.v, d = q.d;
        v.particle_age += dt;
        if (v.particle_age >= v.particle_lifetime) continue;
        const a = d.accel ? d.accel.map((f) => f(q.ctx)) : [0, 0, 0], drag = d.drag(q.ctx);
        q.vx += (a[0] - drag * q.vx) * dt; q.vy += (a[1] - drag * q.vy) * dt; q.vz += (a[2] - drag * q.vz) * dt;
        q.x += q.vx * dt; q.y += q.vy * dt; q.z += q.vz * dt;
        keep.push(q);
      }
      b.p = keep;
      const n = Math.min(b.max, keep.length);
      for (let i = 0; i < n; i++) {
        const q = keep[i], d = q.d, ctx = q.ctx;
        b.pos[i * 3] = q.x; b.pos[i * 3 + 1] = q.y; b.pos[i * 3 + 2] = q.z;
        const c = d.color(ctx);
        b.col.set([c[0], c[1], c[2], c[3] ?? 1], i * 4);
        b.size[i] = Math.max(Math.abs(d.size[0](ctx)), Math.abs(d.size[1](ctx))) * 2;           // ขนาดของเกม = ครึ่งความกว้าง
        let u, w, vv, h;
        if (d.flip) {
          const f = d.flip, max = Math.max(1, f.max(ctx));
          const frame = f.stretch ? Math.min(max - 1, Math.floor((ctx.v.particle_age / ctx.v.particle_lifetime) * max))
            : f.loop ? Math.floor(ctx.v.particle_age * f.fps) % max : Math.min(max - 1, Math.floor(ctx.v.particle_age * f.fps));
          u = f.base[0](ctx) + f.step[0] * frame; vv = f.base[1](ctx) + f.step[1] * frame; w = f.size[0]; h = f.size[1];
        } else [u, vv, w, h] = d.uv.map((fn) => fn(ctx));
        b.uvr.set([u / d.tw, vv / d.th, w / d.tw, h / d.th], i * 4);
      }
      b.geo.setDrawRange(0, n);
      for (const k of ["position", "rgba", "uvr", "size"]) b.geo.attributes[k].needsUpdate = true;
    }
  }
  return {
    emit, update,
    setScale(s) { scale = s; for (const b of batches.values()) b.mat.uniforms.scale.value = s; },
    get count() { let n = 0; for (const b of batches.values()) n += b.p.length; return n; },
  };
}
