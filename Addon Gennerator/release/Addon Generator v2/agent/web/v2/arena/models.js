// โมเดลของแพ็กในสนามทดลอง: geometry (.geo.json) → three.js · อนิเมชัน + คอนโทรลเลอร์ (Molang) · ตัวแสดง (client_entity / attachable)
//
// ระบบพิกัด: ไฟล์ geometry ของ Bedrock หันหน้าไปทาง -Z และแขนขวาอยู่ฝั่ง -X (กลับซ้ายขวากับ three.js)
// → สร้างโมเดลในพิกัดแบบ Blockbench (B = ไฟล์ที่กลับแกน X: pivot [-x,y,z] · หมุน [-rx,-ry,rz] ลำดับ ZYX) หน่วย = พิกเซล (1/16 บล็อก)
//   แล้วผู้เรียกหมุนกลุ่มนอกสุด 180° รอบแกน Y ให้หันไปทาง +Z (ทิศหน้าของเอนทิตี้ในสนาม) และย่อ 1/16
import * as THREE from "three";
import { compile, constant, num, run, truthy } from "./molang.js";
import { HUMANOID, PLAYER_ANIMS, skinCanvas } from "./vanilla.js";

const D2R = Math.PI / 180;
const vec = (a, d = 0) => (Array.isArray(a) ? [num(a[0] ?? d), num(a[1] ?? d), num(a[2] ?? d)] : typeof a === "number" ? [a, a, a] : [d, d, d]);
const lc = (s) => String(s ?? "").toLowerCase();

/* ================= ไฟล์ geometry ================= */
/** .geo.json (1.12+ "minecraft:geometry" หรือแบบเก่า 1.8/1.10 "geometry.x[:parent]") → [{id, parent, tw, th, bones}] */
export function readGeometryFile(doc) {
  const out = [];
  if (!doc || typeof doc !== "object") return out;
  for (const g of Array.isArray(doc["minecraft:geometry"]) ? doc["minecraft:geometry"] : []) {
    const d = g?.description || {};
    if (d.identifier) out.push({ id: lc(d.identifier), tw: num(d.texture_width) || 64, th: num(d.texture_height) || 64, bones: Array.isArray(g.bones) ? g.bones : [] });
  }
  for (const [k, g] of Object.entries(doc)) {
    if (!/^geometry\./i.test(k) || !g || typeof g !== "object") continue;
    const [id, parent] = k.split(":").map((s) => lc(s.trim()));
    out.push({ id, parent: parent || null, tw: num(g.texturewidth) || 64, th: num(g.textureheight) || 64, bones: Array.isArray(g.bones) ? g.bones : [], legacy: true });
  }
  return out;
}
/** แบบเก่า "geometry.ลูก:geometry.แม่" → รวมกระดูกของแม่ (ลูกทับชื่อเดียวกัน) */
export function resolveInheritance(map) {
  const done = new Set();
  const res = (g, depth = 0) => {
    if (!g.parent || done.has(g) || depth > 8) return g;
    done.add(g);
    const par = map.get(g.parent) ?? (g.parent === "geometry.humanoid" || g.parent === "geometry.humanoid.custom" ? HUMANOID : null);
    if (par) {
      res(par, depth + 1);
      const mine = new Set(g.bones.map((b) => lc(b.name)));
      g.bones = [...par.bones.filter((b) => !mine.has(lc(b.name))), ...g.bones];
      if (!g.tw) g.tw = par.tw;
    }
    return g;
  };
  for (const g of map.values()) res(g);
}

/* ================= รูป / วัสดุ ================= */
const loader = new THREE.TextureLoader();
const texCache = new Map();
function pixelTex(t) {
  t.magFilter = THREE.NearestFilter;
  t.minFilter = THREE.NearestMipmapLinearFilter;
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
let missingTex = null, skinTex = null;
export function missingTexture() {
  if (missingTex) return missingTex;
  const c = document.createElement("canvas");
  c.width = c.height = 16;
  const g = c.getContext("2d");
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { g.fillStyle = ((x >> 2) + (y >> 2)) % 2 ? "#f800f8" : "#000000"; g.fillRect(x, y, 1, 1); }
  return (missingTex = pixelTex(new THREE.CanvasTexture(c)));
}
export function playerSkin() { return (skinTex ??= pixelTex(new THREE.CanvasTexture(skinCanvas()))); }
export function loadTexture(url) {
  if (!url) return missingTexture();
  if (url === "arena:skin") return playerSkin();
  let t = texCache.get(url);
  if (!t) { t = pixelTex(loader.load(url)); texCache.set(url, t); }
  return t;
}
/** ชื่อวัสดุของเกม → วัสดุ three.js โดยประมาณ (โปร่งแบบตัดขอบ / ผสมสี / เรืองแสง) */
export function makeMaterial(kind, tex) {
  const k = lc(kind || "entity_alphatest");
  const blend = /blend|translucent|transparent|beacon|ghost|glint_alpha/.test(k);
  const emissive = /emissive|beam|glow|eyes/.test(k);
  const culled = /^(entity|entity_static|entity_custom|entity_change_color|entity_multitexture)$/.test(k);
  const opts = {
    map: tex, transparent: blend, alphaTest: blend ? 0.02 : /^entity_emissive$|^entity$/.test(k) ? 0 : 0.5,
    depthWrite: !blend, side: culled ? THREE.FrontSide : THREE.DoubleSide,
  };
  const m = emissive ? new THREE.MeshBasicMaterial(opts) : new THREE.MeshLambertMaterial(opts);
  m.userData.kind = k;
  m.userData.blend = blend;
  return m;
}

/* ================= กระดูก → BufferGeometry ================= */
// มุมของแต่ละหน้า (from=f, to=t ในพิกัด B) เรียงเป็น (u1,v1) (u2,v1) (u2,v2) (u1,v2) — ทิศ uv แบบ Blockbench
const FACES = {
  north: { n: [0, 0, -1], c: (f, t) => [[t[0], t[1], f[2]], [f[0], t[1], f[2]], [f[0], f[1], f[2]], [t[0], f[1], f[2]]] },
  south: { n: [0, 0, 1], c: (f, t) => [[f[0], t[1], t[2]], [t[0], t[1], t[2]], [t[0], f[1], t[2]], [f[0], f[1], t[2]]] },
  east: { n: [1, 0, 0], c: (f, t) => [[t[0], t[1], t[2]], [t[0], t[1], f[2]], [t[0], f[1], f[2]], [t[0], f[1], t[2]]] },
  west: { n: [-1, 0, 0], c: (f, t) => [[f[0], t[1], f[2]], [f[0], t[1], t[2]], [f[0], f[1], t[2]], [f[0], f[1], f[2]]] },
  up: { n: [0, 1, 0], c: (f, t) => [[f[0], t[1], f[2]], [t[0], t[1], f[2]], [t[0], t[1], t[2]], [f[0], t[1], t[2]]] },
  down: { n: [0, -1, 0], c: (f, t) => [[f[0], f[1], f[2]], [t[0], f[1], f[2]], [t[0], f[1], t[2]], [f[0], f[1], t[2]]] },
};

/** uv ของ 6 หน้า [u1,v1,u2,v2] (พิกเซล) — กล่อง (box uv) หรือแยกหน้า (per-face) */
function faceRects(c, size, mirror) {
  const uv = c.uv;
  const out = {};
  if (uv && !Array.isArray(uv) && typeof uv === "object") {
    for (const [name, fd] of Object.entries(uv)) {
      if (!FACES[name] || !fd || !Array.isArray(fd.uv)) continue;
      const [u, v] = vec(fd.uv), [w, h] = Array.isArray(fd.uv_size) ? [num(fd.uv_size[0]), num(fd.uv_size[1])] : [0, 0];
      out[name] = { r: name === "up" || name === "down" ? [u + w, v + h, u, v] : [u, v, u + w, v + h], rot: num(fd.uv_rotation) };
    }
    return out;
  }
  const [u0, v0] = Array.isArray(uv) ? [num(uv[0]), num(uv[1])] : [0, 0];
  const [w, h, d] = size.map((s) => Math.floor(Math.abs(s) + 1e-4));
  const r = {
    east: [u0, v0 + d, u0 + d, v0 + d + h], west: [u0 + d + w, v0 + d, u0 + 2 * d + w, v0 + d + h],
    up: [u0 + d + w, v0 + d, u0 + d, v0], down: [u0 + d + 2 * w, v0, u0 + d + w, v0 + d],
    south: [u0 + 2 * d + w, v0 + d, u0 + 2 * d + 2 * w, v0 + d + h], north: [u0 + d, v0 + d, u0 + d + w, v0 + d + h],
  };
  if (mirror) {
    for (const k of Object.keys(r)) r[k] = [r[k][2], r[k][1], r[k][0], r[k][3]];
    [r.east, r.west] = [r.west, r.east];
  }
  for (const k of Object.keys(r)) out[k] = { r: r[k], rot: 0 };
  return out;
}

const _v = new THREE.Vector3(), _n = new THREE.Vector3();
function cubeInto(buf, c, bone, P, tw, th) {
  const o = vec(c.origin), s = vec(c.size);
  const inf = num(c.inflate ?? bone.inflate ?? 0);
  const mirror = !!(c.mirror ?? bone.mirror);
  const f = [-(o[0] + s[0]) - inf, o[1] - inf, o[2] - inf], t = [-o[0] + inf, o[1] + s[1] + inf, o[2] + s[2] + inf];
  let M = null;
  if (Array.isArray(c.rotation) && c.rotation.some((x) => num(x))) {
    const r = vec(c.rotation);
    const cp = Array.isArray(c.pivot) ? [-num(c.pivot[0]), num(c.pivot[1]), num(c.pivot[2])] : [(f[0] + t[0]) / 2, (f[1] + t[1]) / 2, (f[2] + t[2]) / 2];
    M = new THREE.Matrix4().makeTranslation(cp[0], cp[1], cp[2])
      .multiply(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(-r[0] * D2R, -r[1] * D2R, r[2] * D2R, "ZYX")))
      .multiply(new THREE.Matrix4().makeTranslation(-cp[0], -cp[1], -cp[2]));
  }
  const N3 = M ? new THREE.Matrix3().setFromMatrix4(M) : null;
  const rects = faceRects(c, s, mirror);
  for (const [name, F] of Object.entries(FACES)) {
    const fr = rects[name];
    if (!fr) continue;
    const [u1, v1, u2, v2] = fr.r;
    if (u1 === u2 && v1 === v2) continue;
    let uvs = [[u1, v1], [u2, v1], [u2, v2], [u1, v2]];
    const k = ((Math.round(fr.rot / 90) % 4) + 4) % 4;
    if (k) uvs = uvs.map((_, i) => uvs[(i + k) % 4]);
    const corners = F.c(f, t).map((p) => { _v.set(p[0], p[1], p[2]); if (M) _v.applyMatrix4(M); return [_v.x - P.x, _v.y - P.y, _v.z - P.z]; });
    _n.set(...F.n);
    if (N3) _n.applyMatrix3(N3).normalize();
    const base = buf.pos.length / 3;
    corners.forEach((p, i) => {
      buf.pos.push(p[0], p[1], p[2]);
      buf.nor.push(_n.x, _n.y, _n.z);
      buf.uv.push(uvs[i][0] / tw, 1 - uvs[i][1] / th);
    });
    // หันด้านหน้าออกนอกกล่อง (ทวนเข็มเมื่อมองจากนอก)
    const a = corners[0], b = corners[1], d = corners[2];
    const cx = (b[1] - a[1]) * (d[2] - a[2]) - (b[2] - a[2]) * (d[1] - a[1]);
    const cy = (b[2] - a[2]) * (d[0] - a[0]) - (b[0] - a[0]) * (d[2] - a[2]);
    const cz = (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]);
    if (cx * _n.x + cy * _n.y + cz * _n.z >= 0) buf.idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
    else buf.idx.push(base, base + 2, base + 1, base, base + 3, base + 2);
  }
}

function polyInto(buf, pm, P, tw, th) {
  const pos = Array.isArray(pm.positions) ? pm.positions : [], nor = Array.isArray(pm.normals) ? pm.normals : [], uvs = Array.isArray(pm.uvs) ? pm.uvs : [];
  let polys = pm.polys;
  if (typeof polys === "string") {
    const n = polys === "quad_list" ? 4 : 3, out = [];
    for (let i = 0; i + n <= pos.length; i += n) out.push(Array.from({ length: n }, (_, k) => [i + k, i + k, i + k]));
    polys = out;
  }
  if (!Array.isArray(polys)) return;
  const norm = !!pm.normalized_uvs;
  for (const poly of polys) {
    if (!Array.isArray(poly)) continue;
    const vs = [];
    for (const vx of poly) {
      if (!Array.isArray(vx)) continue;
      const p = pos[vx[0]], n = nor[vx[1]], t = uvs[vx[2]];
      if (!p) continue;
      if (vs.length && vx[0] === poly[0][0] && vx[1] === poly[0][1] && vx[2] === poly[0][2]) continue;    // สามเหลี่ยมที่เขียนเป็น 4 จุด (จุดแรกซ้ำ)
      vs.push({ p: [-num(p[0]) - P.x, num(p[1]) - P.y, num(p[2]) - P.z], n: n ? [-num(n[0]), num(n[1]), num(n[2])] : null, t: t ? (norm ? [num(t[0]), num(t[1])] : [num(t[0]) / tw, num(t[1]) / th]) : [0, 0] });
    }
    for (let i = 1; i + 1 < vs.length; i++) {
      const tri = [vs[0], vs[i], vs[i + 1]];
      const a = tri[0].p, b = tri[1].p, c = tri[2].p;
      const g = [(b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]), (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]), (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])];
      const avg = tri.reduce((s, v) => (v.n ? [s[0] + v.n[0], s[1] + v.n[1], s[2] + v.n[2]] : s), [0, 0, 0]);
      const order = g[0] * avg[0] + g[1] * avg[1] + g[2] * avg[2] < 0 ? [0, 2, 1] : [0, 1, 2];   // ให้ด้านหน้าตรงกับ normal ของไฟล์
      const gl = Math.hypot(...g) || 1;
      for (const k of order) {
        const v = tri[k];
        buf.idx.push(buf.pos.length / 3);
        buf.pos.push(...v.p);
        buf.nor.push(...(v.n ?? [g[0] / gl, g[1] / gl, g[2] / gl]));
        buf.uv.push(v.t[0], v.t[1]);
      }
    }
  }
}

const boneGeoCache = new WeakMap();
function boneGeometry(geo, bone, P) {
  let m = boneGeoCache.get(geo);
  if (!m) boneGeoCache.set(geo, (m = new Map()));
  const key = lc(bone.name);
  if (m.has(key)) return m.get(key);
  const buf = { pos: [], nor: [], uv: [], idx: [] };
  for (const c of Array.isArray(bone.cubes) ? bone.cubes : []) if (c && typeof c === "object") cubeInto(buf, c, bone, P, geo.tw, geo.th);
  if (bone.poly_mesh && typeof bone.poly_mesh === "object") polyInto(buf, bone.poly_mesh, P, geo.tw, geo.th);
  let g = null;
  if (buf.idx.length) {
    g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(buf.pos, 3));
    g.setAttribute("normal", new THREE.Float32BufferAttribute(buf.nor, 3));
    g.setAttribute("uv", new THREE.Float32BufferAttribute(buf.uv, 2));
    g.setIndex(buf.idx);
    g.computeBoundingSphere();
  }
  m.set(key, g);
  return g;
}

/** โครงกระดูก 1 ชุด (1 geometry + 1 วัสดุ) */
export class Rig {
  constructor(geo, material) {
    this.geo = geo;
    this.material = material;
    this.root = new THREE.Group();
    this.bones = new Map();
    for (const b of geo.bones) {
      if (!b || typeof b.name !== "string" || this.bones.has(lc(b.name))) continue;
      const pv = vec(b.pivot), r = vec(b.rotation);
      const group = new THREE.Group();
      group.rotation.order = "ZYX";
      this.bones.set(lc(b.name), {
        name: b.name, lc: lc(b.name), def: b, group, parent: b.parent ? lc(b.parent) : null, filePivot: pv,
        P: new THREE.Vector3(-pv[0], pv[1], pv[2]), restRot: new THREE.Euler(-r[0] * D2R, -r[1] * D2R, r[2] * D2R, "ZYX"),
        restPos: new THREE.Vector3(), mesh: null, locators: {},
      });
    }
    for (const n of this.bones.values()) {
      let par = n.parent && n.parent !== n.lc ? this.bones.get(n.parent) : null;
      for (let up = par, i = 0; up && i < 64; up = up.parent ? this.bones.get(up.parent) : null, i++) if (up === n) { par = null; break; }   // กันกระดูกวนเป็นวง
      n.parentNode = par;
      (par ? par.group : this.root).add(n.group);
      n.restPos.copy(n.P);
      if (par) n.restPos.sub(par.P);
      n.group.position.copy(n.restPos);
      n.group.rotation.copy(n.restRot);
      const g = boneGeometry(geo, n.def, n.P);
      if (g && !n.def.neverRender) {
        n.mesh = new THREE.Mesh(g, material);
        n.group.add(n.mesh);
      }
      for (const [name, l] of Object.entries(n.def.locators || {})) {
        const p = vec(Array.isArray(l) ? l : l?.offset);
        n.locators[lc(name)] = new THREE.Vector3(-p[0] - n.P.x, p[1] - n.P.y, p[2] - n.P.z);
      }
    }
  }
  /** ท่า (จากอนิเมชัน) → ตำแหน่ง/มุมของกระดูก — pose: Map(ชื่อเล็ก → {p,r,s}) หน่วยแบบไฟล์ (พิกเซล/องศา) */
  applyPose(pose) {
    for (const b of this.bones.values()) {
      const q = pose.get(b.lc);
      if (q) {
        b.group.position.set(b.restPos.x - q.p[0], b.restPos.y + q.p[1], b.restPos.z + q.p[2]);
        b.group.rotation.set(b.restRot.x - q.r[0] * D2R, b.restRot.y - q.r[1] * D2R, b.restRot.z + q.r[2] * D2R, "ZYX");
        b.group.scale.set(q.s[0] || 1e-4, q.s[1] || 1e-4, q.s[2] || 1e-4);
      } else {
        b.group.position.copy(b.restPos);
        b.group.rotation.copy(b.restRot);
        b.group.scale.set(1, 1, 1);
      }
    }
  }
  setMaterial(m) {
    this.material = m;
    for (const b of this.bones.values()) if (b.mesh) b.mesh.material = m;
  }
  locator(name) {
    const k = lc(name);
    for (const b of this.bones.values()) if (b.locators[k]) return b.group.localToWorld(b.locators[k].clone());
    return null;
  }
  dispose() { this.root.removeFromParent(); for (const b of this.bones.values()) b.group.removeFromParent(); }
}

/* ================= อนิเมชัน ================= */
function compileVec(v, scale) {
  if (v == null) return null;
  if (!Array.isArray(v)) v = scale ? [v, v, v] : [v, v, v];
  return [0, 1, 2].map((i) => { const x = v[i] ?? (scale ? 1 : 0); const c = constant(x); return c ?? compile(x); });
}
function compileChannel(ch, scale) {
  if (ch == null) return null;
  if (typeof ch === "number" || typeof ch === "string" || Array.isArray(ch)) return { vec: compileVec(ch, scale) };
  if (typeof ch !== "object") return null;
  if ("vector" in ch) return compileChannel(ch.vector, scale);
  const keys = [];
  for (const [t, kv] of Object.entries(ch)) {
    const time = parseFloat(t);
    if (!Number.isFinite(time) || kv == null) continue;
    if (typeof kv === "object" && !Array.isArray(kv)) {
      const pre = kv.pre ?? kv.post, post = kv.post ?? kv.pre;
      keys.push({ t: time, pre: compileVec(Array.isArray(pre) || typeof pre !== "object" ? pre : pre?.vector, scale), post: compileVec(Array.isArray(post) || typeof post !== "object" ? post : post?.vector, scale), lerp: lc(kv.lerp_mode || "linear") });
    } else keys.push({ t: time, pre: compileVec(kv, scale), post: compileVec(kv, scale), lerp: "linear" });
  }
  keys.sort((a, b) => a.t - b.t);
  return keys.length ? { keys } : null;
}
const evalVec = (vf, ctx, cur, out) => {
  for (let i = 0; i < 3; i++) {
    const f = vf[i];
    if (typeof f === "number") { out[i] = f; continue; }
    ctx.this = cur ? cur[i] : 0;
    out[i] = num(f(ctx));
  }
  return out;
};
const _a = [0, 0, 0], _b = [0, 0, 0], _c = [0, 0, 0], _d = [0, 0, 0];
function sample(ch, t, ctx, cur, out) {
  if (ch.vec) return evalVec(ch.vec, ctx, cur, out);
  const k = ch.keys;
  if (t <= k[0].t || k.length === 1) return evalVec(k[0].pre, ctx, cur, out);
  const last = k[k.length - 1];
  if (t >= last.t) return evalVec(last.post, ctx, cur, out);
  let i = 0;
  while (i < k.length - 2 && k[i + 1].t <= t) i++;
  const A = k[i], B = k[i + 1];
  if (A.lerp === "step") return evalVec(A.post, ctx, cur, out);
  const x = (t - A.t) / Math.max(1e-6, B.t - A.t);
  evalVec(A.post, ctx, cur, _b);
  evalVec(B.pre, ctx, cur, _c);
  if (A.lerp === "catmullrom" || B.lerp === "catmullrom") {
    k[i - 1] ? evalVec(k[i - 1].post, ctx, cur, _a) : _a.splice(0, 3, ..._b);
    k[i + 2] ? evalVec(k[i + 2].pre, ctx, cur, _d) : _d.splice(0, 3, ..._c);
    const x2 = x * x, x3 = x2 * x;
    for (let j = 0; j < 3; j++) {
      out[j] = 0.5 * (2 * _b[j] + (-_a[j] + _c[j]) * x + (2 * _a[j] - 5 * _b[j] + 4 * _c[j] - _d[j]) * x2 + (-_a[j] + 3 * _b[j] - 3 * _c[j] + _d[j]) * x3);
    }
    return out;
  }
  for (let j = 0; j < 3; j++) out[j] = _b[j] + (_c[j] - _b[j]) * x;
  return out;
}
function timedList(obj) {
  const out = [];
  for (const [t, v] of Object.entries(obj || {})) {
    const time = parseFloat(t);
    if (!Number.isFinite(time)) continue;
    for (const x of Array.isArray(v) ? v : [v]) if (x != null) out.push({ t: time, v: x });
  }
  return out.sort((a, b) => a.t - b.t);
}

export function compileAnimation(id, a) {
  const bones = [];
  let len = 0;
  for (const [bn, ch] of Object.entries(a?.bones || {})) {
    if (!ch || typeof ch !== "object") continue;
    const b = { lc: lc(bn), rotation: compileChannel(ch.rotation), position: compileChannel(ch.position), scale: compileChannel(ch.scale, true) };
    for (const c of [b.rotation, b.position, b.scale]) if (c?.keys) len = Math.max(len, c.keys[c.keys.length - 1].t);
    if (b.rotation || b.position || b.scale) bones.push(b);
  }
  const fx = { particles: timedList(a?.particle_effects), sounds: timedList(a?.sound_effects), timeline: timedList(a?.timeline) };
  for (const l of Object.values(fx)) if (l.length) len = Math.max(len, l[l.length - 1].t);
  const L = num(constant(a?.animation_length) ?? 0) || len;
  return {
    id, kind: "anim", bones, length: L, fx,
    loop: a?.loop === true || a?.loop === "true" ? true : a?.loop === "hold_on_last_frame" ? "hold" : false,
    timeUpdate: a?.anim_time_update != null ? compile(a.anim_time_update) : null,
    blend: a?.blend_weight != null ? compile(a.blend_weight) : null,
    override: !!a?.override_previous_animation,
  };
}

/** อนิเมชันที่กำลังเล่น 1 ตัว */
class AnimPlay {
  constructor(def) { this.def = def; this.reset(); }
  reset() { this.t = 0; this.started = false; this.finished = false; this.loops = 0; }
  get done() { return this.finished; }
  update(dt, actor, ctx, w) {
    const d = this.def;
    const prev = this.started ? this.t : -1e-6;
    if (!this.started) { this.started = true; this.t = 0; }
    else if (d.timeUpdate) { ctx.animTime = this.t; ctx.deltaTime = dt; this.t = num(d.timeUpdate(ctx)); }
    else this.t += dt;
    const L = d.length;
    if (L > 0 && this.t >= L) {
      if (d.loop === true) {
        actor.fx(d, prev, L);
        this.t %= L;
        this.loops++;
        this.finished = true;
        actor.fx(d, -1e-6, this.t);
      } else {
        if (!this.finished) actor.fx(d, prev, L);
        this.finished = true;
      }
    } else actor.fx(d, prev, this.t);
    if (this.finished && d.loop === false && L > 0) return;          // จบแล้ว (ไม่วน) → กระดูกกลับท่าเดิม
    if (d.blend) { ctx.animTime = this.t; w *= num(d.blend(ctx)); }
    if (w <= 0) return;
    const t = L > 0 ? Math.min(this.t, L) : this.t;
    ctx.animTime = t;
    const tmp = [0, 0, 0];
    for (const b of d.bones) {
      const q = actor.bone(b.lc);
      if (d.override) { q.p.fill(0); q.r.fill(0); q.s.fill(1); }
      if (b.rotation) { sample(b.rotation, t, ctx, q.r, tmp); for (let i = 0; i < 3; i++) q.r[i] += tmp[i] * w; }
      if (b.position) { sample(b.position, t, ctx, q.p, tmp); for (let i = 0; i < 3; i++) q.p[i] += tmp[i] * w; }
      if (b.scale) { sample(b.scale, t, ctx, q.s, tmp); for (let i = 0; i < 3; i++) q.s[i] *= 1 + (tmp[i] - 1) * w; }
    }
  }
}

/** คอนโทรลเลอร์อนิเมชัน (state machine) */
class ControllerPlay {
  constructor(id, def) { this.id = id; this.def = def || {}; this.reset(); }
  reset() { this.state = null; this.cur = null; this.plays = []; this.fade = null; }
  get done() { return this.plays.length > 0 && this.plays.every((p) => p.play.done); }
  enter(name, actor, ctx) {
    const st = this.def.states?.[name];
    if (!st) return false;
    if (this.cur) {
      run(this.cur.on_exit, ctx);
      const bt = num(constant(this.cur.blend_transition) ?? (typeof this.cur.blend_transition === "object" ? 0 : 0));
      this.fade = bt > 0 ? { plays: this.plays, t: 0, dur: bt } : null;
    }
    this.state = name;
    this.cur = st;
    this.plays = [];
    for (const e of Array.isArray(st.animations) ? st.animations : []) {
      const [n, blend] = typeof e === "string" ? [e, null] : Object.entries(e || {})[0] ?? [];
      const play = n && actor.makePlay(n);
      if (play) this.plays.push({ play, blend: blend != null ? compile(blend) : null });
    }
    run(st.on_entry, ctx);
    for (const p of [].concat(st.particle_effects || [])) if (p?.effect) { run(p.pre_effect_script, ctx); actor.emitParticle(p.effect, p.locator); }
    for (const s of [].concat(st.sound_effects || [])) if (s?.effect) actor.emitSound(s.effect);
    return true;
  }
  update(dt, actor, ctx, w) {
    if (!this.state) {
      const states = Object.keys(this.def.states || {});
      if (!states.length || !this.enter(this.def.initial_state && this.def.states[this.def.initial_state] ? this.def.initial_state : states.includes("default") ? "default" : states[0], actor, ctx)) return;
    }
    const k = this.fade ? Math.min(1, this.fade.t / this.fade.dur) : 1;
    const tick = (list, weight) => {
      for (const e of list) {
        const bw = e.blend ? num(e.blend(ctx)) : 1;
        if (bw <= 0) { e.play.reset(); continue; }
        e.play.update(dt, actor, ctx, weight * bw);
      }
    };
    tick(this.plays, w * k);
    if (this.fade) { tick(this.fade.plays, w * (1 - k)); this.fade.t += dt; if (k >= 1) this.fade = null; }
    // เปลี่ยนสถานะ (ตัวแรกที่จริง)
    ctx.allFinished = this.plays.length === 0 || this.plays.every((p) => p.play.done);
    ctx.anyFinished = this.plays.some((p) => p.play.done);
    for (const tr of Array.isArray(this.cur.transitions) ? this.cur.transitions : []) {
      const [to, ex] = Object.entries(tr || {})[0] ?? [];
      if (to && to !== this.state && truthy(compile(ex)(ctx))) { this.enter(to, actor, ctx); break; }
    }
    ctx.allFinished = ctx.anyFinished = 0;
  }
}

/* ================= ตัวแสดง (client_entity / attachable / ผู้เล่น) ================= */
const VANILLA_RC = /^controller\.render\.(item_default|armor|default|player\..*|.*_vanilla)$/i;

/**
 * rt = ของกลางทั้งแพ็ก (createRuntime) · desc = description ของ client_entity/attachable
 * opts: { query(name, args, ctx), context: {...c}, holder: Actor (attachable ผูกกระดูกกับเจ้าของ), animate: [...] แทน scripts.animate,
 *         layers: [{geometry, texture, material, visible(boneLc, ctx)}] แทน render controller, engine(actor) ตั้งตัวแปรจากตัวเกมทุกเฟรม }
 */
export class Actor {
  constructor(rt, desc, opts = {}) {
    this.rt = rt;
    this.desc = desc || {};
    this.opts = opts;
    this.v = {};
    this.t = {};
    this.c = { ...(opts.context || {}) };
    this.pose = new Map();
    this.group = new THREE.Group();          // พิกัด B หน่วยพิกเซล — ผู้เรียกวางในโลก (หมุน 180° + ย่อ 1/16)
    this.holder = opts.holder || null;
    this.rigs = new Map();                   // "เลเยอร์|geometry|texture" → Rig
    this.materials = [];
    this.runtime = new Map();                // playAnimation จากสคริปต์ (ชื่อคอนโทรลเลอร์ → เล่นอยู่)
    this.problems = new Set();
    const lmap = (o) => new Map(Object.entries(o && typeof o === "object" ? o : {}).map(([k, v]) => [lc(k), v]));
    this.short = lmap(this.desc.animations);
    this.dmap = { geometry: lmap(this.desc.geometry), textures: lmap(this.desc.textures), materials: lmap(this.desc.materials) };
    const self = this;
    this.ctx = {
      v: this.v, t: this.t, c: this.c, arrays: {},
      q: (n, a) => self.query(n, a),
      arrow: (ref) => (ref && ref.__actor ? ref.__actor.ctx : null),
    };
    if (this.holder) this.c.owning_entity = { __actor: this.holder };
    this.animate = [];
    const list = opts.animate ?? this.desc.scripts?.animate ?? [];
    for (const e of Array.isArray(list) ? list : [list]) {
      const [n, blend] = typeof e === "string" ? [e, null] : Object.entries(e || {})[0] ?? [];
      if (!n) continue;
      const play = this.makePlay(n);
      if (play) this.animate.push({ name: n, play, blend: blend != null ? compile(blend) : null });
      else if (!opts.quiet) {
        const full = this.short.get(lc(n));
        this.problems.add(full && full !== n ? `อนิเมชัน "${n}" (${full}) ไม่มีในแพ็ก` : `อนิเมชัน "${n}" ไม่มีในแพ็ก (ไม่ได้ประกาศใน description.animations)`);
      }
    }
    this.layers = opts.layers ?? this.renderLayers();
    run(this.desc.scripts?.initialize, this.ctx);
    this.age = 0;
  }

  /** ชื่อย่อ (ใน animations ของ entity) หรือชื่อเต็ม → ตัวเล่น */
  makePlay(name) {
    const id = this.short.get(lc(name)) ?? name;
    const def = this.rt.animation(id);
    if (def) return new AnimPlay(def);
    const ctl = this.rt.controller(id);
    if (ctl) return new ControllerPlay(id, ctl);
    return null;
  }

  /** render controller → เลเยอร์ที่ต้องวาด (geometry/texture/material/การซ่อนกระดูก) */
  renderLayers() {
    const d = this.desc;
    const pickDefault = (o) => (o && typeof o === "object" ? ("default" in o ? "default" : Object.keys(o)[0]) : null);
    const def = { geometry: () => pickDefault(d.geometry), texture: () => pickDefault(d.textures), material: () => pickDefault(d.materials), visible: null, when: null };
    const rcs = Array.isArray(d.render_controllers) ? d.render_controllers : d.render_controllers ? [d.render_controllers] : [];
    if (!rcs.length) return [def];
    const out = [];
    for (const e of rcs) {
      const [name, cond] = typeof e === "string" ? [e, null] : Object.entries(e || {})[0] ?? [];
      const rc = name && this.rt.renderController(name);
      if (!rc) { if (!out.includes(def)) out.push(VANILLA_RC.test(name || "") || !name ? def : { ...def, when: cond != null ? compile(cond) : null }); continue; }
      out.push(this.layerFromRc(rc, cond));
    }
    return out.length ? out : [def];
  }
  layerFromRc(rc, cond) {
    const arrays = {};
    for (const kind of ["geometries", "textures", "materials"]) {
      for (const [k, list] of Object.entries(rc.arrays?.[kind] || {})) arrays[lc(k)] = (Array.isArray(list) ? list : []).map((x) => lc(x));
    }
    const strip = (s) => { const m = /^(geometry|texture|material)\.(.+)$/.exec(lc(s)); return m ? m[2] : null; };
    const expr = (s) => { const f = compile(s); return () => { this.ctx.arrays = arrays; return strip(f(this.ctx)); }; };
    const tex = Array.isArray(rc.textures) ? rc.textures[0] : rc.textures;
    const mats = Array.isArray(rc.materials) ? rc.materials : [];
    const matExpr = mats.length ? Object.values(mats[0] || {})[0] : null;
    const vis = [];
    for (const pv of Array.isArray(rc.part_visibility) ? rc.part_visibility : []) {
      for (const [pat, ex] of Object.entries(pv || {})) {
        const re = new RegExp("^" + lc(pat).replace(/[.+?^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*") + "$");
        vis.push([re, typeof ex === "boolean" || typeof ex === "number" ? () => +ex : compile(ex)]);
      }
    }
    return {
      geometry: rc.geometry ? expr(rc.geometry) : () => null, texture: tex ? expr(tex) : () => null, material: matExpr ? expr(matExpr) : () => "default",
      visible: vis.length ? (bone) => { let on = 1; for (const [re, f] of vis) if (re.test(bone)) on = truthy(f(this.ctx)); return on; } : null,
      when: cond != null ? compile(cond) : null,
    };
  }

  /** เลเยอร์ → Rig (สร้างครั้งแรกแล้วเก็บไว้ · geometry ที่ไม่มีในแพ็ก = ข้าม) */
  rigFor(i, L) {
    const gShort = L.geometry(), tShort = L.texture(), mShort = L.material() ?? "default";
    const geoId = typeof L.geometryId === "string" ? L.geometryId : this.dmap.geometry.get(lc(gShort)) ?? (lc(gShort).startsWith("geometry.") ? gShort : null);
    const texPath = typeof L.texturePath === "string" ? L.texturePath : this.dmap.textures.get(lc(tShort)) ?? null;
    const key = `${i}|${geoId}|${texPath}|${mShort}`;
    if (this.rigs.has(key)) return this.rigs.get(key);
    let rig = null;
    const geo = geoId && this.rt.geometry(geoId);
    if (geo) {
      const url = this.rt.texture(texPath);
      if (!url && texPath) this.problems.add(this.rt.isTga(texPath) ? `รูป ${texPath} เป็น .tga — สนามวาดได้แค่ .png (ในเกมใช้ได้)` : `ไม่พบรูป ${texPath}.png ในแพ็ก`);
      const mat = makeMaterial(this.dmap.materials.get(lc(mShort)) ?? mShort, loadTexture(url));
      this.materials.push(mat);
      rig = new Rig(geo, mat);
    } else if (geoId) this.problems.add(`ไม่พบ ${geoId} ในแพ็ก (RP/models)`);
    else if (gShort) this.problems.add(`geometry "${gShort}" ไม่ได้ประกาศใน description.geometry`);
    this.rigs.set(key, rig);
    return rig;
  }

  /** กระดูกในท่าปัจจุบัน (สร้างใหม่ = ท่าเดิม) */
  bone(name) {
    let q = this.pose.get(name);
    if (!q) this.pose.set(name, (q = { p: [0, 0, 0], r: [0, 0, 0], s: [1, 1, 1] }));
    return q;
  }
  /** rig หลัก (เลเยอร์แรกที่วาดได้) — แอตแทชเอเบิลของเจ้าของเกาะกระดูกของ rig นี้ */
  get primary() { return this.shown?.[0] ?? null; }

  query(n, a) {
    switch (n) {
      case "anim_time": return this.ctx.animTime ?? 0;
      case "delta_time": return this.ctx.deltaTime ?? 0;
      case "all_animations_finished": return this.ctx.allFinished ?? 0;
      case "any_animation_finished": return this.ctx.anyFinished ?? 0;
      case "get_default_bone_pivot": {
        const g = this.primary ?? [...this.rigs.values()].find(Boolean);
        const b = g?.bones.get(lc(a[0]));
        return b ? b.filePivot[Math.max(0, Math.min(2, num(a[1])))] : 0;
      }
    }
    return this.opts.query ? this.opts.query(n, a, this) : 0;
  }

  /** เวลาในอนิเมชันข้ามจุดที่มีเอฟเฟกต์ → ยิงพาร์ติเคิล/เสียง/คำสั่ง timeline */
  fx(d, t0, t1) {
    if (t1 <= t0) return;
    for (const e of d.fx.particles) if (e.t > t0 && e.t <= t1 && e.v.effect) { run(e.v.pre_effect_script, this.ctx); this.emitParticle(e.v.effect, e.v.locator); }
    for (const e of d.fx.sounds) if (e.t > t0 && e.t <= t1 && e.v.effect) this.emitSound(e.v.effect);
    for (const e of d.fx.timeline) if (e.t > t0 && e.t <= t1) run(e.v, this.ctx);
  }
  worldPos(locator) {
    const r = this.primary;
    const p = locator && r ? r.locator(locator) : null;
    return p ?? (this.holder ? this.holder.group : this.group).localToWorld(new THREE.Vector3(0, 8, 0));
  }
  emitParticle(short, locator) {
    const id = this.desc.particle_effects?.[short] ?? short;
    const p = this.worldPos(locator);
    this.rt.hooks.particle?.(id, { x: p.x, y: p.y, z: p.z });
  }
  emitSound(short) {
    const id = this.desc.sound_effects?.[short]?.sound_effect ?? this.desc.sound_effects?.[short] ?? short;
    const p = this.worldPos(null);
    this.rt.hooks.sound?.(typeof id === "string" ? id : short, { x: p.x, y: p.y, z: p.z });
  }

  /** Entity.playAnimation / /playanimation */
  playRuntime(name, opts = {}) {
    const play = this.makePlay(name);
    if (!play) return false;
    const ctl = opts.controller || "__runtime_controller";
    this.runtime.set(ctl, {
      play, stop: opts.stopExpression ? compile(opts.stopExpression) : null, blendOut: Math.max(0, num(opts.blendOutTime)), out: -1,
    });
    return true;
  }

  update(dt) {
    this.age += dt;
    const ctx = this.ctx;
    this.rebind();
    for (const k of Object.keys(this.t)) delete this.t[k];
    this.opts.engine?.(this);
    run(this.desc.scripts?.pre_animation, ctx);
    if (this.opts.prePack) run(this.opts.prePack, ctx);
    for (const q of this.pose.values()) { q.p.fill(0); q.r.fill(0); q.s.fill(1); }
    for (const e of this.animate) {
      const w = e.blend ? num(e.blend(ctx)) : 1;
      if (w <= 0) { e.play.reset(); continue; }
      e.play.update(dt, this, ctx, w);
    }
    for (const [k, r] of this.runtime) {
      let w = 1;
      if (r.out >= 0) { r.out += dt; w = r.blendOut > 0 ? Math.max(0, 1 - r.out / r.blendOut) : 0; }
      if (w > 0) r.play.update(dt, this, ctx, w);
      if (r.out < 0) {
        ctx.allFinished = ctx.anyFinished = r.play.done ? 1 : 0;
        const stop = r.stop ? truthy(r.stop(ctx)) : r.play.done;
        ctx.allFinished = ctx.anyFinished = 0;
        if (stop) r.out = 0;
      }
      if (r.out >= 0 && (r.blendOut <= 0 || r.out >= r.blendOut)) this.runtime.delete(k);
    }
    // เลเยอร์ที่วาดเฟรมนี้
    const shown = [];
    this.layers.forEach((L, i) => {
      if (L.when && !truthy(L.when(ctx))) return;
      const rig = this.rigFor(i, L);
      if (rig) shown.push({ rig, L });
    });
    const rigs = shown.map((x) => x.rig);
    for (const r of this.rigs.values()) if (r && !rigs.includes(r)) r.root.visible = false;
    this.shown = rigs;
    for (const { rig, L } of shown) {
      if (!rig.root.parent) this.attach(rig);
      rig.root.visible = true;
      rig.applyPose(this.pose);
      const vis = L.visible;
      for (const b of rig.bones.values()) if (b.mesh) b.mesh.visible = vis ? vis(b.lc) : true;
    }
  }

  /** วางโครงลงฉาก: ตัวเอง = ใต้ group · แอตแทชเอเบิล = กระดูกชื่อเดียวกับเจ้าของเกาะกระดูกเจ้าของ (rightArm, rightItem, head …) */
  attach(rig) {
    const host = this.holder?.primary;
    if (!this.holder) { this.group.add(rig.root); return; }
    (this.holder.group).add(rig.root);
    if (!host) return;
    for (const b of rig.bones.values()) {
      const bind = typeof b.def.binding === "string" ? compile(b.def.binding)(this.ctx) : null;      // "binding": "q.item_slot_to_bone_name(c.item_slot)"
      const hb = (typeof bind === "string" && host.bones.get(lc(bind))) || host.bones.get(b.lc);
      if (!hb) continue;
      hb.group.add(b.group);
      b.restPos.copy(b.P).sub(hb.P);
      b.bound = hb;
    }
    this.boundTo = host;
  }
  /** ถ้าเจ้าของเปลี่ยนโครง (เช่นชุดใหม่) ต้องเกาะใหม่ */
  rebind() {
    if (!this.holder || (this.boundTo ?? null) === (this.holder.primary ?? null)) return;
    for (const r of this.rigs.values()) if (r) r.dispose();
    for (const r of this.rigs.values()) {
      if (!r) continue;
      for (const b of r.bones.values()) {
        b.bound = null;
        (b.parentNode ? b.parentNode.group : r.root).add(b.group);
        b.restPos.copy(b.P);
        if (b.parentNode) b.restPos.sub(b.parentNode.P);
      }
    }
    this.boundTo = null;
  }
  dispose() {
    for (const r of this.rigs.values()) r?.dispose();
    this.group.removeFromParent();
    for (const m of this.materials) m.dispose();
  }
}

/* ================= ของกลางทั้งแพ็ก ================= */
export function createRuntime(pack, hooks = {}) {
  const compiled = new Map();
  const vanilla = new Map(Object.entries(PLAYER_ANIMS).map(([k, v]) => [lc(k), v]));
  return {
    pack, hooks,
    animation(id) {
      const k = lc(id);
      if (compiled.has(k)) return compiled.get(k);
      const raw = pack.animations?.get(k) ?? vanilla.get(k);
      const def = raw ? compileAnimation(k, raw) : null;
      compiled.set(k, def);
      return def;
    },
    controller: (id) => pack.controllers?.get(lc(id)) ?? null,
    renderController: (id) => pack.renderControllers?.get(lc(id)) ?? null,
    geometry: (id) => pack.geometries?.get(lc(id)) ?? (/^geometry\.humanoid(\.custom)?$/i.test(id) ? HUMANOID : null),
    texture: (path) => (path === "arena:skin" ? "arena:skin" : pack.texUrl?.(path) ?? null),
    isTga: (path) => typeof path === "string" && !!pack.files?.has(`RP/${path.replace(/\\/g, "/").replace(/^\//, "").replace(/\.tga$/i, "")}.tga`),
  };
}
