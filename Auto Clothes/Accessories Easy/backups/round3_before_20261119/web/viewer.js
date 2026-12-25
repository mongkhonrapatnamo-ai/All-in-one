/* viewer.js — ตัวดูโมเดล 3D (three.js)
 * ================================================================
 *  [1] Molang ย่อ ๆ   คำนวณค่าในอนิเมชั่น เช่น "math.sin(q.anim_time * 90) * 10"
 *  [2] อนิเมชั่น       อ่าน keyframe (linear / catmullrom / step) แบบเดียวกับเกม
 *  [3] สร้างลูกบาศก์   แปลง cube ของ Bedrock เป็น mesh + uv (คลี่กล่องแบบ Minecraft)
 *  [4] ตัวละครต้นแบบ  หุ่นผู้เล่น (head/body/arms/legs) — โมเดลไอเทมจะติดกับส่วนเดียวกับในเกม
 *  [5] ท่าทาง          ยืน / เดิน / หันหัว  -> ดูว่าชิ้นส่วนขยับตามตัวถูกไหม
 *  [6] Viewer          กล้องหมุน/ซูม, ไฮไลต์ bone, จุดมีปัญหา, ถ่ายไอคอน
 *
 * แกน: Bedrock หน้า = -Z, three.js หน้า = +Z -> กลับแกน Z ตอนแปลง (x, y, -z)
 * หลังกลับแกนแล้ว การหมุนของ bone/cube ใช้ Euler(rx, ry, rz, 'ZYX') ได้ตรง ๆ
 */
(function (global) {
  "use strict";
  const DEG = Math.PI / 180;

  // ─────────────────────────────────────────────────────────────
  // [1] Molang (รองรับเลข, + - * /, เทียบค่า, ?:, && ||, math.*, q.anim_time)
  // ─────────────────────────────────────────────────────────────
  const MATH = {
    sin: (d) => Math.sin(d * DEG), cos: (d) => Math.cos(d * DEG), abs: Math.abs, sqrt: Math.sqrt,
    floor: Math.floor, ceil: Math.ceil, round: Math.round, trunc: Math.trunc, exp: Math.exp, ln: Math.log,
    pow: Math.pow, min: Math.min, max: Math.max, mod: (a, b) => a % b, pi: Math.PI,
    clamp: (v, a, b) => Math.min(Math.max(v, a), b), lerp: (a, b, t) => a + (b - a) * t,
    asin: (v) => Math.asin(v) / DEG, acos: (v) => Math.acos(v) / DEG, atan: (v) => Math.atan(v) / DEG,
    atan2: (y, x) => Math.atan2(y, x) / DEG, sign: Math.sign, random: (a, b) => a + Math.random() * (b - a),
    hermite_blend: (t) => 3 * t * t - 2 * t * t * t, lerprotate: (a, b, t) => a + (b - a) * t,
    die_roll: (n, a, b) => n * (a + b) / 2, random_integer: (a, b) => Math.round(a + Math.random() * (b - a)),
  };
  const molangCache = new Map();

  function compileMolang(src) {
    const s = String(src).toLowerCase();
    if (molangCache.has(s)) return molangCache.get(s);
    let i = 0;
    const toks = [];
    while (i < s.length) {
      const c = s[i];
      if (/\s/.test(c)) { i++; continue; }
      if (/[0-9.]/.test(c)) {
        let j = i; while (j < s.length && /[0-9.]/.test(s[j])) j++;
        if (s[j] === "f") j++;
        toks.push({ t: "n", v: parseFloat(s.slice(i, j)) }); i = j; continue;
      }
      if (/[a-z_]/.test(c)) {
        let j = i; while (j < s.length && /[a-z0-9_.]/.test(s[j])) j++;
        toks.push({ t: "id", v: s.slice(i, j) }); i = j; continue;
      }
      if (c === "'") { let j = s.indexOf("'", i + 1); if (j < 0) j = s.length; toks.push({ t: "n", v: 0 }); i = j + 1; continue; }
      const two = s.slice(i, i + 2);
      if (["&&", "||", "==", "!=", "<=", ">=", "??", "->"].includes(two)) { toks.push({ t: "op", v: two }); i += 2; continue; }
      if ("+-*/()?:<>!,;".includes(c)) { toks.push({ t: "op", v: c }); i++; continue; }
      i++; // ตัวอักษรแปลก -> ข้าม
    }
    let p = 0;
    const peek = () => toks[p], eat = (v) => { if (toks[p] && toks[p].v === v) { p++; return true; } return false; };
    function primary() {
      const tk = toks[p++];
      if (!tk) return () => 0;
      if (tk.t === "n") { const v = tk.v; return () => v; }
      if (tk.v === "(") { const e = ternary(); eat(")"); return e; }
      if (tk.v === "-") { const e = unary(); return (c) => -e(c); }
      if (tk.v === "!") { const e = unary(); return (c) => (e(c) ? 0 : 1); }
      if (tk.t === "id") {
        const name = tk.v;
        if (eat("(")) {
          const args = [];
          if (!eat(")")) { do { args.push(ternary()); } while (eat(",")); eat(")"); }
          const fn = name.startsWith("math.") ? MATH[name.slice(5)] : null;
          if (!fn && /^(q|query)\.head_y_rotation$/.test(name)) return (c) => c.turn || 0;   // ผมฟิสิกส์: หันตัว/หัว
          return (c) => (fn ? fn(...args.map((a) => a(c))) : 0);
        }
        if (name === "math.pi") return () => Math.PI;
        if (name === "true") return () => 1;
        if (name === "false") return () => 0;
        if (/^(q|query)\.(anim_time|life_time)$/.test(name)) return (c) => c.t;
        if (/^(q|query)\.modified_move_speed$/.test(name)) return (c) => c.speed || 0;
        if (/^(q|query)\.modified_distance_moved$/.test(name)) return (c) => (c.t * 4 * (c.speed || 0));
        if (/^(q|query)\.is_moving$/.test(name)) return (c) => ((c.speed || 0) > 0.1 ? 1 : 0);
        if (/^(q|query)\.cape_flap_amount$/.test(name)) return (c) => c.flap || 0;      // ผมฟิสิกส์: ตัวแปรเทมเพลต
        if (/^(q|query)\.body_y_rotation$/.test(name)) return () => 0;
        if (/^(q|query)\.target_x_rotation$/.test(name)) return (c) => c.tx || 0;    // ตามองตาม: มุมก้ม-เงย
        if (/^(q|query)\.target_y_rotation$/.test(name)) return (c) => c.ty || 0;    // ตามองตาม: มุมหันซ้าย-ขวา
        if (/^(v|variable)\./.test(name)) {        // ตัวแปรที่เว็บจำลองให้ (ฟิสิกส์ตู้เสื้อผ้า: v.aw_spd ...)
          const key = name.slice(name.indexOf(".") + 1);
          if (/_hs_flap$/.test(key)) return (c) => c.flap || 0;       // ผมฟิสิกส์ (ค่าที่หน่วงแล้ว) — เว็บใช้ค่าตรงจากท่า
          if (/_hs_lat$/.test(key)) return (c) => c.lat || 0;
          return (c) => (c.vars && c.vars[key]) || 0;
        }
        return () => 0; // ตัวแปรอื่นในเว็บไม่รู้ค่า -> 0
      }
      return () => 0;
    }
    function unary() { return primary(); }
    function bin(next, ops, fn) {
      return function () {
        let l = next();
        while (peek() && peek().t === "op" && ops.includes(peek().v)) {
          const op = toks[p++].v, r = next(), a = l;
          l = (c) => fn(op, a(c), r(c));
        }
        return l;
      };
    }
    const mul = bin(unary, ["*", "/"], (o, a, b) => (o === "*" ? a * b : (b === 0 ? 0 : a / b)));
    const add = bin(mul, ["+", "-"], (o, a, b) => (o === "+" ? a + b : a - b));
    const cmp = bin(add, ["<", ">", "<=", ">="], (o, a, b) => (o === "<" ? a < b : o === ">" ? a > b : o === "<=" ? a <= b : a >= b) ? 1 : 0);
    const eq = bin(cmp, ["==", "!="], (o, a, b) => ((o === "==") === (a === b) ? 1 : 0));
    const and = bin(eq, ["&&"], (o, a, b) => (a && b ? 1 : 0));
    const or = bin(and, ["||"], (o, a, b) => (a || b ? 1 : 0));
    const coal = bin(or, ["??"], (o, a, b) => a || b);
    function ternary() {
      const c0 = coal();
      if (eat("?")) {
        const a = ternary();
        if (eat(":")) { const b = ternary(); return (c) => (c0(c) ? a(c) : b(c)); }
        return (c) => (c0(c) ? a(c) : 0);
      }
      return c0;
    }
    let fn;
    try {
      const body = ternary();
      fn = (c) => { const v = body(c); return Number.isFinite(v) ? v : 0; };
      fn.ok = true;
    } catch (e) {
      fn = () => 0; fn.ok = false;
    }
    molangCache.set(s, fn);
    return fn;
  }

  function num(v, ctx) {
    if (typeof v === "number") return v;
    if (typeof v === "string") {
      const s = v.replace(/^.*return\s+/i, "").replace(/;\s*$/, "");
      return compileMolang(s)(ctx);
    }
    return 0;
  }

  // ─────────────────────────────────────────────────────────────
  // [2] อนิเมชั่น
  // ─────────────────────────────────────────────────────────────
  function vec(v, ctx) {
    if (Array.isArray(v)) {
      if (v.length === 1) { const a = num(v[0], ctx); return [a, a, a]; }
      return [num(v[0], ctx), num(v[1], ctx), num(v[2], ctx)];
    }
    const a = num(v, ctx);
    return [a, a, a];
  }

  function prepChannel(ch) {
    if (ch === null || ch === undefined) return null;
    if (Array.isArray(ch) || typeof ch !== "object") return { constant: ch };
    const keys = Object.keys(ch).map((k) => ({ t: parseFloat(k), v: ch[k] })).filter((k) => Number.isFinite(k.t));
    keys.sort((a, b) => a.t - b.t);
    return { keys };
  }

  const pre = (kf) => (kf && typeof kf === "object" && !Array.isArray(kf) ? (kf.pre !== undefined ? kf.pre : kf.post) : kf);
  const post = (kf) => (kf && typeof kf === "object" && !Array.isArray(kf) ? (kf.post !== undefined ? kf.post : kf.pre) : kf);
  const mode = (kf) => (kf && typeof kf === "object" && !Array.isArray(kf) ? kf.lerp_mode || "linear" : "linear");

  function catmull(p0, p1, p2, p3, t) {
    const t2 = t * t, t3 = t2 * t;
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3);
  }

  function sampleChannel(c, t, ctx) {
    if (!c) return null;
    if (c.constant !== undefined) return vec(c.constant, ctx);
    const k = c.keys;
    if (!k.length) return null;
    if (t <= k[0].t) return vec(pre(k[0].v), ctx);
    const last = k[k.length - 1];
    if (t >= last.t) return vec(post(last.v), ctx);
    let i = 0;
    while (i < k.length - 1 && !(t >= k[i].t && t < k[i + 1].t)) i++;
    const a = k[i], b = k[i + 1];
    const alpha = (t - a.t) / Math.max(1e-6, b.t - a.t);
    const va = vec(post(a.v), ctx), vb = vec(pre(b.v), ctx);
    if (mode(a.v) === "step") return va;
    if (mode(a.v) === "catmullrom" || mode(b.v) === "catmullrom") {
      const v0 = i > 0 ? vec(post(k[i - 1].v), ctx) : va;
      const v3 = i + 2 < k.length ? vec(pre(k[i + 2].v), ctx) : vb;
      return [0, 1, 2].map((j) => catmull(v0[j], va[j], vb[j], v3[j], alpha));
    }
    return [0, 1, 2].map((j) => va[j] + (vb[j] - va[j]) * alpha);
  }

  function prepAnimation(a) {
    const bones = {};
    let maxT = 0;
    for (const [name, bd] of Object.entries(a.bones || {})) {
      bones[name] = {};
      for (const ch of ["rotation", "position", "scale"]) {
        const c = prepChannel(bd[ch]);
        if (c) {
          bones[name][ch] = c;
          if (c.keys && c.keys.length) maxT = Math.max(maxT, c.keys[c.keys.length - 1].t);
        }
      }
    }
    const length = typeof a.animation_length === "number" && a.animation_length > 0 ? a.animation_length : maxT;
    // หน่วงก่อนเริ่ม / หน่วงก่อนวนรอบใหม่ (ตั้งใน Blockbench) — เล่นให้เหมือนในเกม (ค่าที่เป็น molang ถือว่า 0)
    const sec = (v) => (typeof v === "number" && v > 0 ? v : 0);
    return { bones, length, loop: a.loop, startDelay: sec(a.start_delay), loopDelay: sec(a.loop_delay) };
  }

  // ─────────────────────────────────────────────────────────────
  // [3] สร้างลูกบาศก์
  // ─────────────────────────────────────────────────────────────
  // (ชื่อหน้า, มุมเริ่ม (0=min 1=max), ทิศ u, ทิศ v)  — สเปซ Bedrock ก่อนกลับแกน
  const FACES = [
    ["north", [0, 1, 0], [1, 0, 0], [0, -1, 0], [0, 0, -1]],
    ["south", [1, 1, 1], [-1, 0, 0], [0, -1, 0], [0, 0, 1]],
    ["west", [0, 1, 1], [0, 0, -1], [0, -1, 0], [-1, 0, 0]],
    ["east", [1, 1, 0], [0, 0, 1], [0, -1, 0], [1, 0, 0]],
    ["up", [0, 1, 1], [1, 0, 0], [0, 0, -1], [0, 1, 0]],
    ["down", [0, 0, 0], [1, 0, 0], [0, 0, 1], [0, -1, 0]],
  ];

  function boxUV(face, u, v, w, h, d) {
    switch (face) {
      case "up": return [u + d, v, w, d];
      case "down": return [u + d + w, v, w, d];
      case "west": return [u, v + d, d, h];
      case "north": return [u + d, v + d, w, h];
      case "east": return [u + d + w, v + d, d, h];
      case "south": return [u + d + w + d, v + d, w, h];
    }
    return [0, 0, 0, 0];
  }

  function rotateBedrock(p, rot, pivot) {
    const rx = -rot[0] * DEG, ry = -rot[1] * DEG, rz = rot[2] * DEG;
    let x = p[0] - pivot[0], y = p[1] - pivot[1], z = p[2] - pivot[2];
    let c = Math.cos(rx), s = Math.sin(rx);
    [y, z] = [y * c - z * s, y * s + z * c];
    c = Math.cos(ry); s = Math.sin(ry);
    [x, z] = [x * c + z * s, -x * s + z * c];
    c = Math.cos(rz); s = Math.sin(rz);
    [x, y] = [x * c - y * s, x * s + y * c];
    return [x + pivot[0], y + pivot[1], z + pivot[2]];
  }

  /** UV ของลูกบาศก์เกินขอบรูปไหม (ตรงกับที่ฝั่ง Python ตรวจ) */
  function uvProblem(c, tw, th) {
    // หน้าขนาด 0 (ข้างของแผ่นแบน) มองไม่เห็น -> ไม่นับ
    const bad = (u0, v0, u1, v1) => Math.abs(u1 - u0) > 1e-6 && Math.abs(v1 - v0) > 1e-6 &&
      (Math.min(u0, u1) < -0.01 || Math.min(v0, v1) < -0.01 || Math.max(u0, u1) > tw + 0.01 || Math.max(v0, v1) > th + 0.01);
    if (Array.isArray(c.uv)) {
      const [w, h, d] = c.size.map((x) => (x > 0 ? Math.floor(x) : 0));
      if (!w && !h && !d) return false;
      const [u, v] = c.uv;                         // Box UV แยกรายหน้า: บน ล่าง / ข้าง หน้า ข้าง หลัง
      return bad(u + d, v, u + d + w, v + d) || bad(u + d + w, v, u + d + 2 * w, v + d) ||
        bad(u, v + d, u + d, v + d + h) || bad(u + d, v + d, u + d + w, v + d + h) ||
        bad(u + d + w, v + d, u + 2 * d + w, v + d + h) || bad(u + 2 * d + w, v + d, u + 2 * (d + w), v + d + h);
    }
    for (const fd of Object.values(c.uv || {})) {
      const [u, v] = fd.uv, [w, h] = fd.uv_size || [0, 0];
      if (bad(u, v, u + w, v + h)) return true;
    }
    return false;
  }

  class MeshBuilder {
    constructor(tw, th) { this.tw = tw; this.th = th; this.pos = []; this.uv = []; this.count = 0; }
    quad(p, uvs) {
      for (const i of [0, 1, 2, 0, 2, 3]) {
        this.pos.push(p[i][0], p[i][1], p[i][2]);
        this.uv.push(uvs[i][0] / this.tw, 1 - uvs[i][1] / this.th);
      }
      this.count += 6;
    }
    build() {
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.Float32BufferAttribute(this.pos, 3));
      g.setAttribute("uv", new THREE.Float32BufferAttribute(this.uv, 2));
      g.computeVertexNormals();
      return g;
    }
  }

  function cubeCorners(c) {
    const o = c.origin, sz = c.size, inf = +(c.inflate || 0);
    return [[o[0] - inf, o[1] - inf, o[2] - inf], [o[0] + sz[0] + inf, o[1] + sz[1] + inf, o[2] + sz[2] + inf]];
  }

  function addCube(mb, c, piv) {
    const [mn, mx] = cubeCorners(c);
    const sz = c.size;
    const w = Math.abs(sz[0]), h = Math.abs(sz[1]), d = Math.abs(sz[2]);
    const perFace = c.uv && !Array.isArray(c.uv);
    const flat = sz[0] === 0 ? 0 : sz[1] === 0 ? 1 : sz[2] === 0 ? 2 : -1;
    for (const [name, start, ud, vd, normal] of FACES) {
      let u0, v0, u1, v1;
      if (perFace) {
        const f = c.uv[name];
        if (!f) continue;
        const fs = f.uv_size || [0, 0];
        u0 = +f.uv[0]; v0 = +f.uv[1]; u1 = u0 + +fs[0]; v1 = v0 + +fs[1];
      } else {
        const uv = c.uv || [0, 0];
        const r = boxUV(name, +uv[0], +uv[1], w, h, d);
        if (r[2] === 0 && r[3] === 0) continue;
        u0 = r[0]; v0 = r[1]; u1 = r[0] + r[2]; v1 = r[1] + r[3];
      }
      if (c.mirror && !perFace) [u0, u1] = [u1, u0];
      const corner = (du, dv) => {
        const ix = start[0] + ud[0] * du + vd[0] * dv, iy = start[1] + ud[1] * du + vd[1] * dv, iz = start[2] + ud[2] * du + vd[2] * dv;
        return [ix ? mx[0] : mn[0], iy ? mx[1] : mn[1], iz ? mx[2] : mn[2]];
      };
      let pts = [corner(0, 0), corner(1, 0), corner(1, 1), corner(0, 1)];
      if (flat >= 0 && normal[flat] !== 0) {          // ระนาบบาง: ดันสองหน้าออกนิดเดียวกันกระพริบ
        pts = pts.map((p) => { const q = p.slice(); q[flat] += normal[flat] * 0.01; return q; });
      }
      if (c.rotation && (c.rotation[0] || c.rotation[1] || c.rotation[2])) pts = pts.map((p) => rotateBedrock(p, c.rotation, c.pivot || [0, 0, 0]));
      mb.quad(pts.map((p) => [p[0] - piv[0], p[1] - piv[1], -(p[2] - piv[2])]), [[u0, v0], [u1, v0], [u1, v1], [u0, v1]]);
    }
  }

  /** เส้นกรอบสีแดงรอบลูกบาศก์ที่มีปัญหา */
  function problemLines(cubes, piv) {
    const pts = [];
    for (const c of cubes) {
      const [mn, mx] = cubeCorners(c);
      const corners = [];
      for (let i = 0; i < 8; i++) {
        let p = [i & 1 ? mx[0] : mn[0], i & 2 ? mx[1] : mn[1], i & 4 ? mx[2] : mn[2]];
        if (c.rotation) p = rotateBedrock(p, c.rotation, c.pivot || [0, 0, 0]);
        corners.push([p[0] - piv[0], p[1] - piv[1], -(p[2] - piv[2])]);
      }
      for (const [a, b] of [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]]) {
        pts.push(...corners[a], ...corners[b]);
      }
    }
    if (!pts.length) return null;
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
    return new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0xff3355, depthTest: false, transparent: true }));
  }

  /** poly_mesh (โมเดลรูปทรงอิสระ เช่นผ้าคลุม Figura) -> เพิ่มลง MeshBuilder */
  function addPolyMesh(mb, pm, piv) {
    const pos = pm.positions || [], uvs = pm.uvs || [];
    const norm = !!pm.normalized_uvs;
    const uvAt = (i) => {
      const t = uvs[i] || [0, 0];
      return norm ? [t[0] * mb.tw, (1 - t[1]) * mb.th] : [+t[0], +t[1]];   // v นับจากล่าง -> พิกัดรูป
    };
    for (const poly of pm.polys || []) {
      if (!poly || poly.length < 3) continue;
      const pts = [], uvl = [];
      for (const v of poly.slice(0, 4)) {
        const p = pos[v[0]];
        if (!p) { pts.length = 0; break; }
        pts.push([p[0] - piv[0], p[1] - piv[1], -(p[2] - piv[2])]);
        uvl.push(uvAt(v[2]));
      }
      if (pts.length < 3) continue;
      if (pts.length === 3) { pts.push(pts[2]); uvl.push(uvl[2]); }
      mb.quad(pts, uvl);
    }
  }

  // ─────────────────────────────────────────────────────────────
  // [4] ตัวละครต้นแบบ (โครงเดียวกับ geometry.humanoid.custom ของเกม)
  // ─────────────────────────────────────────────────────────────
  const RIG = [
    ["root", null, [0, 0, 0]], ["waist", "root", [0, 12, 0]], ["body", "waist", [0, 24, 0]],
    ["head", "body", [0, 24, 0]], ["rightArm", "body", [-5, 22, 0]], ["leftArm", "body", [5, 22, 0]],
    ["rightItem", "rightArm", [-6, 15, 1]], ["leftItem", "leftArm", [6, 15, 1]],
    ["rightLeg", "root", [-1.9, 12, 0]], ["leftLeg", "root", [1.9, 12, 0]],
  ];
  const DUMMY = {
    head: [[-4, 24, -4], [8, 8, 8], 0xd9a066], body: [[-4, 12, -2], [8, 12, 4], 0x3fa7c4],
    rightArm: [[-8, 12, -2], [4, 12, 4], 0xd9a066], leftArm: [[4, 12, -2], [4, 12, 4], 0xd9a066],
    rightLeg: [[-4, 0, -2], [4, 12, 4], 0x4b4fb8], leftLeg: [[0, 0, -2], [4, 12, 4], 0x4b4fb8],
  };
  const PIVOT = Object.fromEntries(RIG.map((r) => [r[0], r[2]]));
  // หุ่นแบบมีสกิน (เลือก "สกินหุ่น" ในเว็บ): ลูกบาศก์ตัวละครแบบเดียวกับ geometry.humanoid.custom ของเกม — ชั้นใน + ชั้นนอก
  //   [ส่วน, origin, size, uv กล่อง, พองออก] — uv หน่วย 64 (ใช้กับสกิน 64 ถึง 4096 ได้ เพราะแปลงเป็นสัดส่วน)
  const SKIN_CUBES = (slim) => [
    ["head", [-4, 24, -4], [8, 8, 8], [0, 0], 0], ["head", [-4, 24, -4], [8, 8, 8], [32, 0], 0.5],
    ["body", [-4, 12, -2], [8, 12, 4], [16, 16], 0], ["body", [-4, 12, -2], [8, 12, 4], [16, 32], 0.25],
    ["rightArm", [slim ? -7 : -8, 12, -2], [slim ? 3 : 4, 12, 4], [40, 16], 0],
    ["rightArm", [slim ? -7 : -8, 12, -2], [slim ? 3 : 4, 12, 4], [40, 32], 0.25],
    ["leftArm", [4, 12, -2], [slim ? 3 : 4, 12, 4], [32, 48], 0], ["leftArm", [4, 12, -2], [slim ? 3 : 4, 12, 4], [48, 48], 0.25],
    ["rightLeg", [-3.9, 0, -2], [4, 12, 4], [0, 16], 0], ["rightLeg", [-3.9, 0, -2], [4, 12, 4], [0, 32], 0.25],
    ["leftLeg", [-0.1, 0, -2], [4, 12, 4], [16, 48], 0], ["leftLeg", [-0.1, 0, -2], [4, 12, 4], [0, 48], 0.25],
  ];

  // ─────────────────────────────────────────────────────────────
  // [6] Viewer
  // ─────────────────────────────────────────────────────────────
  class Viewer {
    constructor(canvas) {
      this.canvas = canvas;
      this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: false });
      this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));   // จำกัดความละเอียด = ประหยัดแรม/การ์ดจอ
      this.scene = new THREE.Scene();
      this.camera = new THREE.PerspectiveCamera(40, 1, 0.5, 2000);
      this.ambient = new THREE.AmbientLight(0xffffff, 0.72);
      this.scene.add(this.ambient);
      const sun = new THREE.DirectionalLight(0xffffff, 0.55);
      sun.position.set(30, 60, 50);
      this.scene.add(sun);
      this.sun = sun;
      this.eyes = null;
      const grid = new THREE.GridHelper(64, 16, 0x8a2a3a, 0x3a1218);
      grid.material.transparent = true; grid.material.opacity = 0.5;
      this.scene.add(grid);
      this.grid = grid;
      this.orbit = { yaw: 0.6, pitch: 0.25, dist: 70, target: new THREE.Vector3(0, 16, 0) };
      this.pose = "stand"; this.bodyMode = "solid"; this.showProblems = true;
      this.speed = 1; this.playing = true; this.animTime = 0; this.clock = 0;
      this.anim = null; this.animName = null; this.item = null; this.disposables = [];
      this.onFrame = null;
      this._buildRig();
      this._controls();
      this._resize();
      new ResizeObserver(() => this._resize()).observe(canvas.parentElement);
      let last = performance.now();
      const loop = (now) => {
        const dt = Math.min(0.1, (now - last) / 1000); last = now;
        this._tick(dt);
        requestAnimationFrame(loop);
      };
      requestAnimationFrame(loop);
    }

    // ----- กล้อง -----
    _controls() {
      const c = this.canvas;
      let drag = null;
      // จอสัมผัส (มือถือ/ไอแพด): นิ้วเดียว = หมุน / สองนิ้ว = ถ่างซูม + ลากเลื่อนกล้อง
      const touches = new Map();
      let pinch = null;
      const twoFinger = () => {
        const [a, b] = [...touches.values()];
        return { d: Math.hypot(a.x - b.x, a.y - b.y), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
      };
      c.addEventListener("contextmenu", (e) => e.preventDefault());
      c.addEventListener("pointerdown", (e) => {
        c.setPointerCapture(e.pointerId);
        if (e.pointerType === "touch") {
          touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
          if (touches.size === 2) { drag = null; pinch = twoFinger(); return; }
        }
        drag = { x: e.clientX, y: e.clientY, b: e.button, shift: e.shiftKey };
      });
      const up = (e) => { touches.delete(e.pointerId); if (touches.size < 2) pinch = null; drag = null; };
      c.addEventListener("pointerup", up);
      c.addEventListener("pointercancel", up);
      c.addEventListener("pointermove", (e) => {
        const r = c.getBoundingClientRect();          // ตำแหน่งเมาส์ (ท่า "มองตามเมาส์")
        this.mouse = { x: ((e.clientX - r.left) / r.width) * 2 - 1, y: ((e.clientY - r.top) / r.height) * 2 - 1 };
        if (e.pointerType === "touch" && touches.has(e.pointerId)) {
          touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
          if (pinch && touches.size === 2) {
            const now = twoFinger();
            if (now.d > 0 && pinch.d > 0) this.orbit.dist = Math.max(8, Math.min(400, this.orbit.dist * (pinch.d / now.d)));
            const s = this.orbit.dist / 400;
            const right = new THREE.Vector3(Math.cos(this.orbit.yaw), 0, -Math.sin(this.orbit.yaw));
            this.orbit.target.addScaledVector(right, -(now.x - pinch.x) * s);
            this.orbit.target.y += (now.y - pinch.y) * s;
            pinch = now;
            return;
          }
        }
        if (!drag) return;
        const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
        drag.x = e.clientX; drag.y = e.clientY;
        if (drag.b === 2 || drag.b === 1 || drag.shift) {          // เลื่อนกล้อง
          const s = this.orbit.dist / 400;
          const right = new THREE.Vector3(Math.cos(this.orbit.yaw), 0, -Math.sin(this.orbit.yaw));
          this.orbit.target.addScaledVector(right, -dx * s);
          this.orbit.target.y += dy * s;
        } else {                                                     // หมุน
          this.orbit.yaw -= dx * 0.01;
          // จอสัมผัสในมือถือ: ปัดขึ้น-ลง = เลื่อนหน้าเว็บ (touch-action: pan-y) -> นิ้วเดียวหมุนแค่ซ้าย-ขวา
          const panY = e.pointerType === "touch" && getComputedStyle(c).touchAction === "pan-y";
          if (!panY) this.orbit.pitch = Math.max(-1.45, Math.min(1.45, this.orbit.pitch + dy * 0.01));
        }
      });
      c.addEventListener("wheel", (e) => {
        e.preventDefault();
        this.orbit.dist = Math.max(8, Math.min(400, this.orbit.dist * (e.deltaY > 0 ? 1.1 : 0.9)));
      }, { passive: false });
    }
    resetCamera() { this.orbit = { yaw: 0.6, pitch: 0.25, dist: 70, target: new THREE.Vector3(0, 16, 0) }; }
    _resize() {
      const p = this.canvas.parentElement;
      const w = Math.max(50, p.clientWidth), h = Math.max(50, p.clientHeight);
      this.renderer.setSize(w, h, false);
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
    }

    // ----- [4] หุ่นผู้เล่น -----
    _buildRig() {
      this.rig = {};
      this.rigRoot = new THREE.Group();
      this.scene.add(this.rigRoot);
      this.dummyMeshes = [];
      for (const [name, parent, piv] of RIG) {
        const g = new THREE.Group();
        g.name = name;
        if (parent) {
          const pp = PIVOT[parent];
          g.position.set(piv[0] - pp[0], piv[1] - pp[1], -(piv[2] - pp[2]));
          this.rig[parent].add(g);
        } else {
          g.position.set(piv[0], piv[1], -piv[2]);
          this.rigRoot.add(g);
        }
        this.rig[name] = g;
      }
      this._buildDummy();
    }
    /** หุ่น: สีพื้น (ค่าเดิม) หรือสกินที่เลือก (this.previewSkin) — สร้างใหม่ทุกครั้งที่เปลี่ยนสกิน */
    _buildDummy() {
      for (const m of this.dummyMeshes || []) {
        if (m.parent) m.parent.remove(m);
        if (m.geometry) m.geometry.dispose();
        if (m.material) m.material.dispose();
      }
      this.dummyMeshes = [];
      if (this.previewSkin) {
        const by = {};
        for (const [part, o, sz, uv, inf] of SKIN_CUBES(this.previewSlim)) (by[part] = by[part] || []).push({ origin: o, size: sz, uv, inflate: inf });
        for (const [part, cubes] of Object.entries(by)) {
          const mb = new MeshBuilder(64, 64);
          for (const c of cubes) addCube(mb, c, PIVOT[part]);
          const m = new THREE.Mesh(mb.build(), new THREE.MeshLambertMaterial({ map: this.previewSkin, alphaTest: 0.1,
            transparent: true, opacity: 1, side: THREE.DoubleSide }));
          m.renderOrder = -1;
          m.userData.part = part;
          this.rig[part].add(m);
          this.dummyMeshes.push(m);
        }
      } else {
        for (const [name] of RIG) {
          const dm = DUMMY[name];
          if (!dm) continue;
          const piv = PIVOT[name];
          const [o, s, color] = dm;
          const geo = new THREE.BoxGeometry(s[0], s[1], s[2]);
          const mat = new THREE.MeshLambertMaterial({ color, transparent: true, opacity: 1 });
          const m = new THREE.Mesh(geo, mat);
          m.position.set(o[0] + s[0] / 2 - piv[0], o[1] + s[1] / 2 - piv[1], -(o[2] + s[2] / 2 - piv[2]));
          m.renderOrder = -1;
          m.userData.part = name;
          this.rig[name].add(m);
          this.dummyMeshes.push(m);
          if (name === "head") {          // หน้า (ให้รู้ว่าหันไปทางไหน)
            const eye = new THREE.Mesh(new THREE.BoxGeometry(6, 1.2, 0.2), new THREE.MeshBasicMaterial({ color: 0x222233 }));
            eye.position.set(0, 4, 4.11);
            eye.userData.part = "head";
            this.rig[name].add(eye);
            this.dummyMeshes.push(eye);
          }
        }
      }
      this.setBodyMode(this.bodyMode);
    }
    /** 🧍 สกินหุ่น: url ของรูปสกิน (64 ถึง 4096) หรือ null = กลับเป็นหุ่นสีพื้น — อกในช่อง 🍒 ใช้สกินนี้ด้วย (เหมือนในเกม) */
    async setPreviewSkin(url, slim) {
      let t = null;
      if (url) {
        t = await new Promise((res) => new THREE.TextureLoader().load(url, res, undefined, () => res(null)));
        if (t) { t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; }
      }
      if (this.previewSkin) this.previewSkin.dispose();
      this.previewSkin = t;
      this.previewSlim = !!slim;
      this._buildDummy();
      if (this.chestMesh && !this.chestMesh.userData.own) {
        this.chestMesh.material.dispose();
        this.chestMesh.material = this._chestMaterial(null);
        this._chestCaption(null);
      }
      if (this.baseChest && !this.baseChest.userData.own) {
        this.baseChest.material.dispose();
        this.baseChest.material = this._chestMaterial(null);
      }
      this._syncBaseChest();
      return !!t;
    }
    /** 🍒 อกจากช่องโมเดลอก ที่ติดหุ่นไว้ตลอด — โชว์ตอนชิ้นที่เลือกไม่มีอกของตัวเองบนจอ
     *  (ยังไม่ได้เลือกชิ้น / ชิ้นที่เลือกใช้ไม่ได้) — ผู้ใช้ 19 พ.ย. 2026: เพิ่มโบว์แล้วจอ 3D ว่าง ไม่มีอก */
    async setBaseChest(mesh, texUrl) {
      if (this.baseChest) {
        if (this.baseChest.parent) this.baseChest.parent.remove(this.baseChest);
        this.baseChest.geometry.dispose();
        this.baseChest.material.dispose();
      }
      if (this.baseChestTex) this.baseChestTex.dispose();
      this.baseChest = null; this.baseChestTex = null;
      if (mesh && this.rig && this.rig.body) {
        const mb = new MeshBuilder(64, 64);
        addPolyMesh(mb, mesh, PIVOT.body);
        if (mb.count) {
          let ct = null;
          if (texUrl) {
            ct = await new Promise((res) => new THREE.TextureLoader().load(texUrl, res, undefined, () => res(null)));
            if (ct) { ct.magFilter = THREE.NearestFilter; ct.minFilter = THREE.NearestFilter; ct.generateMipmaps = false; }
          }
          this.baseChestTex = ct;
          const m = new THREE.Mesh(mb.build(), this._chestMaterial(ct));
          m.userData.own = !!ct;
          m.renderOrder = -1;
          this.rig.body.add(m);
          this.baseChest = m;
        }
      }
      this._syncBaseChest();
    }
    _syncBaseChest() {
      if (this.baseChest) this.baseChest.visible = !this.chestMesh && !this.mirror;
      const ci = document.getElementById("chestInfo");
      if (ci && !this.chestMesh) {
        const on = !!(this.baseChest && this.baseChest.visible);
        ci.classList.toggle("hidden", !on);
        if (on) this._chestCaption(this.baseChest.userData.own ? this.baseChestTex : null, true);
      }
    }
    _chestMaterial(ownTex) {
      const tex = ownTex || this.previewSkin;
      return tex ? new THREE.MeshLambertMaterial({ map: tex, alphaTest: 0.05, side: THREE.DoubleSide })
        : new THREE.MeshLambertMaterial({ color: 0xf0a3b5, side: THREE.DoubleSide });
    }
    _chestCaption(ownTex, base) {
      const ci = document.getElementById("chestInfo");
      if (!ci) return;
      ci.classList.toggle("hidden", !this.chestMesh && !base);
      ci.textContent = ownTex ? "🍒 อกใช้รูปที่ฝังในไฟล์โมเดล"
        : this.previewSkin ? "🍒 อกใช้ลายสกินหุ่นที่เลือก (ในเกม = สกินที่ใส่อยู่จริง / สกิน HD ในตู้)"
        : "🍒 สีชมพู = โมเดลอก · เลือก 🧍 สกินหุ่น ด้านบน เพื่อดูอกเป็นลายสกิน (ในเกมเป็นลายสกินที่ใส่อยู่)";
    }
    /** โหมดมืด (ดูตาเรืองแสง) */
    setDark(on) {
      this.dark = !!on;
      this.ambient.intensity = on ? 0.12 : 0.72;
      this.sun.intensity = on ? 0.08 : 0.55;
    }
    setBodyMode(mode) {
      this.bodyMode = mode;
      // ไอเทมที่ตั้ง hide_parts -> ซ่อนส่วนนั้นของหุ่น (เหมือนในเกม: ใส่แล้วหัวจริงหาย)
      const PART = { head: "head", body: "body", rightArm: "arms", leftArm: "arms", rightLeg: "legs", leftLeg: "legs" };
      const hp = this.hideParts || [];
      for (const m of this.dummyMeshes) {
        m.visible = mode !== "hidden" && !this.skinMode && !hp.includes(PART[m.userData.part]);   // ดูสกิน = ซ่อนหุ่น
        m.material.opacity = mode === "ghost" ? 0.28 : 1;
        m.material.depthWrite = mode !== "ghost";
      }
    }

    // ----- [5] ท่าทาง -----
    _applyPose(t) {
      for (const n of Object.keys(this.rig)) this.rig[n].rotation.set(0, 0, 0);
      const r = this.rig;
      if (this.pose === "walk") {
        const s = Math.sin(t * 6) * 40 * DEG;
        r.rightArm.rotation.x = s; r.leftArm.rotation.x = -s;
        r.rightLeg.rotation.x = -s; r.leftLeg.rotation.x = s;
      } else if (this.pose === "look") {
        if (this.smooth) {
          // มีหัวสมูท: หันแบบกระชาก (หยุดค้างเป็นช่วง ๆ) ให้เห็นชัดว่าหัวค่อย ๆ ตามไปไหม
          const k = Math.floor(t / 1.2), steps = [[0, 0], [10, 55], [-15, -55], [25, 20], [-20, 0], [5, -35]];
          const [px, py] = steps[k % steps.length];
          r.head.rotation.set(px * DEG, py * DEG, 0, "ZYX");
        } else {
          r.head.rotation.set(Math.sin(t * 1.3) * 25 * DEG, Math.sin(t * 0.9) * 50 * DEG, 0, "ZYX");
        }
      } else if (this.pose === "mouse") {
        // หัวมองมาทางกล้อง + ตามเมาส์ (มุมเป็นแบบเดียวกับ q.target_x/y_rotation ของเกม)
        const m = this.mouse || { x: 0, y: 0 };
        let yaw = ((this.orbit.yaw / DEG + 180) % 360 + 360) % 360 - 180;
        yaw = Math.max(-80, Math.min(80, yaw + m.x * 60));
        const pitch = Math.max(-70, Math.min(70, -this.orbit.pitch / DEG + m.y * 55));
        r.head.rotation.set(pitch * DEG, yaw * DEG, 0, "ZYX");
      } else if (this.pose === "hold") {
        r.rightArm.rotation.x = -40 * DEG; r.leftArm.rotation.x = -40 * DEG;
      } else if (this.pose === "attack") {
        const k = (t * 1.6) % 1, sw = k < 0.35 ? Math.sin(k / 0.35 * Math.PI) : 0;
        r.rightArm.rotation.set(-sw * 110 * DEG, 0, sw * 20 * DEG, "ZYX");
        r.body.rotation.y = sw * 15 * DEG;
      }
    }

    // ----- โหลดไอเทม -----
    clearItem() {
      const ci = document.getElementById("chestInfo");       // ป้ายบอกว่าสีชมพูคืออะไร (ซ่อนตอนไม่มีโมเดลอกบนจอ)
      if (ci) ci.classList.add("hidden");
      if (this.chestMesh) { if (this.chestMesh.material) this.chestMesh.material.dispose(); this.chestMesh = null; }
      for (const d of this.disposables) { if (d.dispose) d.dispose(); }
      this.disposables = [];
      if (this.item) {
        for (const g of this.item.groups) if (g.parent) g.parent.remove(g);
      }
      this.item = null; this.anim = null; this.animName = null; this.eyes = null; this.smooth = null;
      if (this.skinMode || (this.hideParts && this.hideParts.length)) {
        this.skinMode = false; this.hideParts = []; this.setBodyMode(this.bodyMode);
      }
      this.mirror = false;
      this._syncBaseChest();
    }

    /** ตากระพริบ / ตาเรืองแสงในเว็บ: {blinkUrl, glowUrl, every, time} */
    async setEyes(opt) {
      if (!this.item) return;
      const load = (url) => new Promise((res) => (url ? new THREE.TextureLoader().load(url, res, undefined, () => res(null)) : res(null)));
      const [bt, gt] = await Promise.all([load(opt.blinkUrl), load(opt.glowUrl)]);
      for (const t of [bt, gt]) if (t) { t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; this.disposables.push(t); }
      const eyes = { every: opt.every || 4, time: opt.time || 0.15, blinkTex: bt, glow: [] };
      if (gt) {
        const gm = new THREE.MeshBasicMaterial({ map: gt, transparent: true, alphaTest: 0.01, side: THREE.DoubleSide,
          blending: THREE.AdditiveBlending, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 });
        this.disposables.push(gm);
        for (const m of Object.values(this.item.meshes)) {
          const o = new THREE.Mesh(m.geometry, gm);
          o.renderOrder = 5;
          m.parent.add(o);
          eyes.glow.push(o);
        }
      }
      this.eyes = eyes;
    }

    /** data = preview จาก /api/item, texUrl = url ของรูป, mirror = ใช้แบบกลับด้าน */
    async loadItem(data, texUrl, mirror) {
      this.clearItem();
      const pv = data.preview;
      if (!pv) return;
      const bonesSrc = mirror && pv.mirror ? pv.mirror : pv.bones;
      let tex = null;
      if (texUrl && pv.texture) {
        tex = await new Promise((res) => new THREE.TextureLoader().load(texUrl, res, undefined, () => res(null)));
        if (tex) { tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.NearestFilter; tex.generateMipmaps = false; this.disposables.push(tex); }
      }
      // ✨ เรืองแสงแบบ entity_emissive_alpha: พิกเซลกึ่งใสในรูป = เรืองแสง (ในเว็บ: ทำให้ทึบ + ใส่เป็นแสง)
      //    (เซิร์ฟเวอร์ทำรูปให้ — ทำในเบราว์เซอร์สีจะเพี้ยนตรงพิกเซลที่ใสมาก ๆ)
      let emissiveMap = null;
      if (tex && pv.emissive && texUrl) {
        const load = (u) => new Promise((res) => new THREE.TextureLoader().load(u, res, undefined, () => res(null)));
        const [fix, em] = await Promise.all([load(texUrl + "&glow=fix"), load(texUrl + "&glow=map")]);
        if (fix && em) {
          tex = fix; emissiveMap = em;
          for (const t of [fix, em]) { t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; this.disposables.push(t); }
        }
      }
      const mat = tex
        ? new THREE.MeshLambertMaterial({ map: tex, alphaTest: 0.05, side: THREE.DoubleSide,
          ...(emissiveMap ? { emissiveMap, emissive: new THREE.Color(0xffffff) } : {}) })
        : new THREE.MeshLambertMaterial({ color: 0xff44aa, side: THREE.DoubleSide });
      this.disposables.push(mat);
      const item = { groups: [], bones: {}, rest: {}, meshes: {}, problems: [], root: new THREE.Group(), count: 0 };
      const byName = Object.fromEntries(bonesSrc.map((b) => [b.name, b]));
      const tw = pv.texture_width, th = pv.texture_height;
      const getGroup = (name, depth) => {
        if (item.bones[name]) return item.bones[name];
        const b = byName[name];
        const g = new THREE.Group();
        g.name = name;
        item.bones[name] = g;
        if (this.rig[name]) {                          // bone มาตรฐาน -> ติดกับหุ่น (ขยับตามท่า)
          this.rig[name].add(g);
          item.rest[name] = { pos: [0, 0, 0], rot: [0, 0, 0] };
        } else {
          const piv = b.pivot || [0, 0, 0];
          const parentName = b.parent && byName[b.parent] && depth < 64 ? b.parent : null;
          const pp = parentName ? byName[parentName].pivot || [0, 0, 0] : [0, 0, 0];
          const pos = [piv[0] - pp[0], piv[1] - pp[1], -(piv[2] - pp[2])];
          const parentGroup = parentName ? getGroup(parentName, depth + 1) : this.rigRoot;
          parentGroup.add(g);
          g.position.set(...pos);
          const rot = b.rotation || [0, 0, 0];
          g.rotation.set(rot[0] * DEG, rot[1] * DEG, rot[2] * DEG, "ZYX");
          item.rest[name] = { pos, rot };
        }
        item.groups.push(g);
        return g;
      };
      this.skinMode = !!pv.skin && !pv.overlay;        // สกินแบบใส่ทับ = ยังเห็นหุ่น (สกินจริง) ข้างใต้
      this.hideParts = pv.hide_parts || [];
      this.setBodyMode(this.bodyMode);
      // หัวสมูท: เหมือนในเกม (smoothhead.py) — whole = ทั้งหัวหันช้า (ตู้เสื้อผ้า) / ไม่ใช่ = แค่หมวกหันช้า หัวจริงหันทันที
      this.smooth = pv.smooth_head ? { ...pv.smooth_head, whole: !!pv.smooth_whole, mx: null, my: 0 } : null;
      for (const b of bonesSrc) {
        const g = getGroup(b.name, 0);
        const piv = b.pivot || [0, 0, 0];
        const cubes = b.cubes || [];
        if (cubes.length || b.poly_mesh) {
          const mb = new MeshBuilder(tw, th);
          for (const c of cubes) addCube(mb, c, piv);
          if (b.poly_mesh) addPolyMesh(mb, b.poly_mesh, piv);
          if (mb.count) {
            const geo = mb.build();
            this.disposables.push(geo);
            const m = new THREE.Mesh(geo, mat);
            g.add(m);
            item.meshes[b.name] = m;
            item.count += cubes.length;
          }
          const bad = cubes.filter((c) => uvProblem(c, tw, th));
          const lines = problemLines(bad, piv);
          if (lines) {
            lines.renderOrder = 10;
            lines.visible = this.showProblems;
            g.add(lines);
            this.disposables.push(lines.geometry, lines.material);
            item.problems.push(lines);
          }
        }
      }
      // ชิ้นที่ไม่มีรูป = ใช้สกินผู้เล่น -> ในเว็บระบายสีเดียวกับส่วนของหุ่นที่ติดอยู่ (ในเกมจะเป็นลายสกินจริง)
      const STDCOL = { head: 0xd9a066, body: 0x3fa7c4, rightArm: 0xd9a066, leftArm: 0xd9a066, rightLeg: 0x4b4fb8, leftLeg: 0x4b4fb8 };
      for (const b of (!mirror && pv.skin_bones) || []) {
        if (!(b.cubes && b.cubes.length) && !b.poly_mesh) continue;
        let p = b.name, col = 0x3fa7c4;
        for (let k = 0; k < 64 && p; k++) { if (STDCOL[p] !== undefined) { col = STDCOL[p]; break; } p = byName[p] && byName[p].parent; }
        const mb = new MeshBuilder(64, 64);
        const piv = b.pivot || [0, 0, 0];
        for (const c of b.cubes || []) addCube(mb, c, piv);
        if (b.poly_mesh) addPolyMesh(mb, b.poly_mesh, piv);
        if (!mb.count) continue;
        const geo = mb.build(), sm = new THREE.MeshLambertMaterial({ color: col, side: THREE.DoubleSide });
        this.disposables.push(geo, sm);
        getGroup(b.name, 0).add(new THREE.Mesh(geo, sm));
      }
      // 🍒 ช่องโมเดลอก: วาดอกบนหุ่น (ติดลำตัว) ให้เห็นว่าชุด/accessories อยู่บนผิวอกพอดี — สีชมพู (ในเกมเป็นลายสกิน/ชุด/เกราะ)
      if (pv.chest_mesh && !mirror) {
        const mb = new MeshBuilder(64, 64);
        addPolyMesh(mb, pv.chest_mesh, PIVOT.body);
        if (mb.count) {
          // ตั้ง "ลายของอก = รูปในไฟล์" -> ใช้รูปจริง / ลายสกิน -> สีชมพู (ในเกมเป็นลายสกินที่ใส่อยู่)
          let ct = null;
          if (pv.chest_tex) {
            ct = await new Promise((res) => new THREE.TextureLoader().load(pv.chest_tex, res, undefined, () => res(null)));
            if (ct) { ct.magFilter = THREE.NearestFilter; ct.minFilter = THREE.NearestFilter; ct.generateMipmaps = false; this.disposables.push(ct); }
          }
          const geo = mb.build(), sm = this._chestMaterial(ct);
          this.disposables.push(geo);
          const cm = new THREE.Mesh(geo, sm);
          cm.userData.own = !!ct;
          this.chestMesh = cm;
          getGroup("body", 0).add(cm);
          this._chestCaption(ct);
        }
      }
      this.item = item;
      this.itemData = data;
      this.mirror = !!mirror;
      this.highlight(null);
      this._syncBaseChest();
    }

    setAnimation(name) {
      const pv = this.itemData && this.itemData.preview;
      this.animName = name || null;
      this.anim = name && pv && pv.animations[name] ? prepAnimation(pv.animations[name]) : null;
      if (this.anim && this.mirror && pv.mirror) this.anim = prepAnimation(mirrorAnim(pv.animations[name]));
      this.animTime = 0;
      // ผมฟิสิกส์ / ตากระพริบ (อัตโนมัติ) เล่นคู่ไปด้วยเสมอ (ไม่ต้องเลือกในรายการ)
      this.autoLayers = pv ? ["aw_hair", "aw_blink", "aw_cape", "aw_cape2", "aw_eye", "aw_look"].filter((n) => n !== name && pv.animations[n]).map((n) => prepAnimation(pv.animations[n])) : [];
    }
    _applyAnim(anim, t, ctx) {
      for (const [n, chs] of Object.entries(anim.bones)) {
        const g = this.item.bones[n];
        if (!g) continue;
        const rest = this.item.rest[n];
        const r = sampleChannel(chs.rotation, t, ctx);
        if (r) g.rotation.set((rest.rot[0] + r[0]) * DEG, (rest.rot[1] + r[1]) * DEG, (rest.rot[2] + r[2]) * DEG, "ZYX");
        const p = sampleChannel(chs.position, t, ctx);
        if (p) g.position.set(rest.pos[0] - p[0], rest.pos[1] + p[1], rest.pos[2] - p[2]);
        const s = sampleChannel(chs.scale, t, ctx);
        if (s) g.scale.set(s[0] || 0.0001, s[1] || 0.0001, s[2] || 0.0001);
      }
    }
    setProblems(on) { this.showProblems = on; if (this.item) for (const l of this.item.problems) l.visible = on; }
    highlight(name) {
      if (!this.item) return;
      for (const [n, m] of Object.entries(this.item.meshes)) {
        m.material = m.userData.baseMat || m.material;
        m.userData.baseMat = m.material;
        if (name && n === name) {
          const hm = m.material.clone();
          hm.emissive = new THREE.Color(0x7755ff);
          hm.emissiveIntensity = 0.8;
          this.disposables.push(hm);
          m.material = hm;
        }
      }
    }

    // ----- ทุกเฟรม -----
    _tick(dt) {
      this.clock += dt;
      this._applyPose(this.clock);
      if (this.item) {
        for (const [n, rest] of Object.entries(this.item.rest)) {
          const g = this.item.bones[n];
          g.position.set(...rest.pos);
          g.rotation.set(rest.rot[0] * DEG, rest.rot[1] * DEG, rest.rot[2] * DEG, "ZYX");
          g.scale.set(1, 1, 1);
        }
        const walk0 = this.pose === "walk";
        const hr = this.rig.head.rotation;                 // มุมที่มอง (เกม: q.target_x/y_rotation) -> ตามองตาม
        const look = { tx: hr.x / DEG, ty: hr.y / DEG };
        for (const la of this.autoLayers || []) {         // ผมฟิสิกส์ / ตากระพริบ / ตามองตาม เล่นตลอด
          const t = la.length > 0 ? (this.clock * this.speed) % la.length : 0;
          this._applyAnim(la, t, { t: this.clock, speed: walk0 ? 0.3 : 0, flap: walk0 ? 0.8 : 0, turn: 0, vars: {}, ...look });
        }
        if (this.anim) {
          if (this.playing) this.animTime += dt * this.speed;
          const L = this.anim.length;
          let t = Math.max(0, this.animTime - this.anim.startDelay);
          if (L > 0) {
            if (this.anim.loop === true) t = Math.min(t % (L + this.anim.loopDelay), L);
            else if (t > L + 0.6) { this.animTime = 0; t = 0; }   // เล่นครั้งเดียว -> เว้นแล้ววนใหม่ในเว็บ
            else t = Math.min(t, L);
          }
          this.animT = t;
          // ค่าจำลองสำหรับฟิสิกส์ของตู้เสื้อผ้า (ในเกมมาจากความเร็ว/การหมุนตัวจริง)
          const walk = this.pose === "walk";
          const vars = { aw_spd: walk ? 0.7 : 0, aw_turn: this.pose === "look" ? Math.cos(this.clock * 0.9) * 8 : 0,
            aw_fall: 0, aw_bseed: 0 };
          const ctx = { t, speed: walk ? 0.3 : 0, flap: walk ? 0.8 : 0, turn: 0, vars, ...look };
          this._applyAnim(this.anim, t, ctx);
        }
      }
      this._smoothHead(dt);
      if (this.eyes && this.item) {                    // กระพริบตา: สลับรูปเป็นรูปหลับตาช่วงสั้น ๆ
        const closed = !!this.eyes.blinkTex && (this.clock % this.eyes.every) < this.eyes.time;
        for (const m of Object.values(this.item.meshes)) {
          const mat = m.userData.baseMat || m.material;
          if (!mat.userData.openMap) mat.userData.openMap = mat.map;
          const want = closed ? this.eyes.blinkTex : mat.userData.openMap;
          if (mat.map !== want) { mat.map = want; mat.needsUpdate = true; }
        }
        for (const gl of this.eyes.glow) gl.visible = !closed;
      }
      const o = this.orbit;
      this.camera.position.set(
        o.target.x + o.dist * Math.cos(o.pitch) * Math.sin(o.yaw),
        o.target.y + o.dist * Math.sin(o.pitch),
        o.target.z + o.dist * Math.cos(o.pitch) * Math.cos(o.yaw));
      this.camera.lookAt(o.target);
      this.renderer.render(this.scene, this.camera);
      if (this.onFrame) this.onFrame(this);
    }

    // ----- หัวสมูท (สูตรเดียวกับในเกม: m += (มุมมอง - m) * อัตรา, หัว = m * strength + เอียงคอ) -----
    _smoothHead(dt) {
      const s = this.smooth;
      if (!s || !this.item || this.smoothOff) return;
      const head = this.rig.head;
      const tx = head.rotation.x / DEG, ty = head.rotation.y / DEG;   // มุมที่ "มอง" (เกม: q.target_x/y_rotation)
      if (s.mx === null) { s.mx = tx; s.my = ty; }
      const rate = 1 - Math.pow(1 - 1 / s.delay, Math.min(dt, 0.1) * 60);
      s.mx += (tx - s.mx) * rate;
      s.my += (ty - s.my) * rate;
      const T = new THREE.Quaternion().setFromEuler(new THREE.Euler(s.strength * s.mx * DEG, s.strength * s.my * DEG,
        -s.strength * s.tilt * s.my * DEG, "ZYX"));
      if (s.whole) {                                   // ทั้งหัว (ตู้เสื้อผ้า): หัวจริงหันช้าด้วย
        head.quaternion.copy(T);
        return;
      }
      const g = this.item.bones.head;                  // หมวก: หัวจริงหันทันที หมวกหันช้า -> ใส่ Δ = Rv^-1 · T
      if (!g) return;
      const delta = head.quaternion.clone().invert().multiply(T);
      g.quaternion.premultiply(delta);
    }

    // ----- ถ่ายไอคอน (เฉพาะโมเดล ไม่เอาหุ่น พื้นใส) -----
    /** useDefaultAngle = มุมมาตรฐาน (หน้า-เฉียง) แทนมุมกล้องตอนนี้ */
    snapshot(size, useDefaultAngle) {
      if (!this.item) return null;
      size = size || 64;
      // ท่ายืนนิ่ง + ไม่มีอนิเมชั่น แล้วอัปเดตตำแหน่งทันที (ไม่ต้องรอเฟรมถัดไป — แท็บที่ซ่อนอยู่ไม่วาดเฟรม)
      const pose = this.pose;
      this.pose = "stand";
      this._applyPose(0);
      for (const [n, rest] of Object.entries(this.item.rest)) {
        const g = this.item.bones[n];
        g.position.set(...rest.pos);
        g.rotation.set(rest.rot[0] * DEG, rest.rot[1] * DEG, rest.rot[2] * DEG, "ZYX");
        g.scale.set(1, 1, 1);
      }
      this.pose = pose;
      this.scene.updateMatrixWorld(true);
      const hidden = [];
      for (const m of this.dummyMeshes) { hidden.push([m, m.visible]); m.visible = false; }
      this.grid.visible = false;
      for (const l of this.item.problems) l.visible = false;
      const box = new THREE.Box3();
      for (const m of Object.values(this.item.meshes)) box.expandByObject(m);
      if (box.isEmpty()) {
        for (const [m, v] of hidden) m.visible = v;
        this.grid.visible = true;
        return null;
      }
      const center = box.getCenter(new THREE.Vector3());
      const radius = Math.max(1, box.getSize(new THREE.Vector3()).length() / 2);
      const cam = new THREE.PerspectiveCamera(30, 1, 0.1, 2000);
      const yaw = useDefaultAngle ? 0.6 : this.orbit.yaw, pitch = useDefaultAngle ? 0.35 : this.orbit.pitch;
      const dir = new THREE.Vector3(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
      cam.position.copy(center).addScaledVector(dir, radius / Math.sin(15 * DEG) * 1.02);
      cam.lookAt(center);
      const big = size * 4;
      const rt = new THREE.WebGLRenderTarget(big, big);
      this.renderer.setRenderTarget(rt);
      this.renderer.setClearColor(0x000000, 0);
      this.renderer.clear();
      this.renderer.render(this.scene, cam);
      const px = new Uint8Array(big * big * 4);
      this.renderer.readRenderTargetPixels(rt, 0, 0, big, big, px);
      this.renderer.setRenderTarget(null);
      rt.dispose();
      for (const [m, v] of hidden) m.visible = v;
      this.grid.visible = true;
      for (const l of this.item.problems) l.visible = this.showProblems;
      // พลิกภาพ + ย่อลง
      const c1 = document.createElement("canvas"); c1.width = big; c1.height = big;
      const ctx1 = c1.getContext("2d");
      const img = ctx1.createImageData(big, big);
      for (let y = 0; y < big; y++) img.data.set(px.subarray((big - 1 - y) * big * 4, (big - y) * big * 4), y * big * 4);
      ctx1.putImageData(img, 0, 0);
      const c2 = document.createElement("canvas"); c2.width = size; c2.height = size;
      const ctx2 = c2.getContext("2d");
      ctx2.imageSmoothingEnabled = true;
      ctx2.drawImage(c1, 0, 0, size, size);
      return c2.toDataURL("image/png");
    }
  }

  function mirrorAnim(a) {
    const MN = { rightArm: "leftArm", leftArm: "rightArm", rightLeg: "leftLeg", leftLeg: "rightLeg", rightItem: "leftItem", leftItem: "rightItem" };
    const neg = (v) => (typeof v === "number" ? -v : typeof v === "string" ? `-(${v})` : v);
    const mv = (v, ch) => {
      if (ch === "scale" || !Array.isArray(v)) return v;
      const x = [...v, 0, 0, 0].slice(0, 3);
      return ch === "rotation" ? [x[0], neg(x[1]), neg(x[2])] : [neg(x[0]), x[1], x[2]];
    };
    const out = { ...a, bones: {} };
    for (const [bn, bd] of Object.entries(a.bones || {})) {
      const nb = {};
      for (const [ch, val] of Object.entries(bd)) {
        if (val && typeof val === "object" && !Array.isArray(val)) {
          nb[ch] = {};
          for (const [t, kf] of Object.entries(val)) {
            if (kf && typeof kf === "object" && !Array.isArray(kf)) {
              const nk = { ...kf };
              if ("pre" in nk) nk.pre = mv(nk.pre, ch);
              if ("post" in nk) nk.post = mv(nk.post, ch);
              nb[ch][t] = nk;
            } else nb[ch][t] = mv(kf, ch);
          }
        } else nb[ch] = mv(val, ch);
      }
      out.bones[MN[bn] || bn] = nb;
    }
    return out;
  }

  global.AddonViewer = { Viewer, compileMolang };
})(window);
