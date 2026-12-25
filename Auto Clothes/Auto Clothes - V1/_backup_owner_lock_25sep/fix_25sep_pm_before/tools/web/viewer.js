/* viewer.js — แปลง .geo.json (Bedrock) เป็นโมเดล three.js + ตัวดูหมุน/ซูม
 *
 * แกน: Bedrock ใช้ -Z เป็นด้านหน้า  three.js ใช้ +Z เป็นด้านหน้า
 *      เลยกลับแกน Z ตอนแปลง (x, y, -z)  ผลคือมองจากหน้าแล้ว +X อยู่ทางขวา ตรงกับในเกม
 * การหมุนของ bone/cube: หลังกลับแกน Z แล้ว ใช้ Euler(rx, ry, rz, 'ZYX') ตรง ๆ ได้เลย
 * uv: ใช้การคลี่กล่องมาตรฐานของ Minecraft (ตรวจกับไอคอนจริงในเกมแล้ว)
 */
(function (global) {
  "use strict";

  const DEG = Math.PI / 180;

  // (ชื่อ, มุมเริ่ม uv(0,0) เป็น index 0/1 ของ min/max, ทิศ u, ทิศ v, normal)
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
  }

  const HUMANOID = {
    format_version: "1.12.0",
    "minecraft:geometry": [{
      description: { identifier: "geometry.humanoid.custom", texture_width: 64, texture_height: 64 },
      bones: [
        { name: "body", pivot: [0, 24, 0], cubes: [
          { origin: [-4, 12, -2], size: [8, 12, 4], uv: [16, 16] },
          { origin: [-4, 12, -2], size: [8, 12, 4], uv: [16, 32], inflate: 0.25 }] },
        { name: "head", pivot: [0, 24, 0], cubes: [
          { origin: [-4, 24, -4], size: [8, 8, 8], uv: [0, 0] },
          { origin: [-4, 24, -4], size: [8, 8, 8], uv: [32, 0], inflate: 0.5 }] },
        { name: "rightArm", pivot: [-5, 22, 0], cubes: [
          { origin: [-8, 12, -2], size: [4, 12, 4], uv: [40, 16] },
          { origin: [-8, 12, -2], size: [4, 12, 4], uv: [40, 32], inflate: 0.25 }] },
        { name: "leftArm", pivot: [5, 22, 0], cubes: [
          { origin: [4, 12, -2], size: [4, 12, 4], uv: [32, 48] },
          { origin: [4, 12, -2], size: [4, 12, 4], uv: [48, 48], inflate: 0.25 }] },
        { name: "rightLeg", pivot: [-1.9, 12, 0], cubes: [
          { origin: [-4, 0, -2], size: [4, 12, 4], uv: [0, 16] },
          { origin: [-4, 0, -2], size: [4, 12, 4], uv: [0, 32], inflate: 0.25 }] },
        { name: "leftLeg", pivot: [1.9, 12, 0], cubes: [
          { origin: [0, 0, -2], size: [4, 12, 4], uv: [16, 48] },
          { origin: [0, 0, -2], size: [4, 12, 4], uv: [0, 48], inflate: 0.25 }] },
      ],
    }],
  };

  // ── สร้าง geometry ─────────────────────────────────────────────────────

  function parseGeo(json) {
    let block, bones, texW = 64, texH = 64, id = "";
    if (json["minecraft:geometry"]) {
      block = json["minecraft:geometry"][0];
      const d = block.description || {};
      texW = d.texture_width || 64; texH = d.texture_height || 64; id = d.identifier || "";
      bones = block.bones || [];
    } else {
      const key = Object.keys(json).find((k) => k.startsWith("geometry."));
      if (!key) throw new Error("ไม่พบ geometry ในไฟล์นี้");
      block = json[key];
      texW = block.texturewidth || 64; texH = block.textureheight || 64; id = key;
      bones = block.bones || [];
    }
    return { id, texW, texH, bones };
  }

  class MeshBuilder {
    constructor(texW, texH) {
      this.texW = texW; this.texH = texH;
      this.pos = []; this.uv = []; this.count = 0;
    }
    // quad: 4 จุด [x,y,z] (สเปซ bone หลังกลับแกน Z แล้ว) + uv 4 คู่ (พิกัดรูปภาพ v ลง)
    quad(p, uvs) {
      const tri = [0, 1, 2, 0, 2, 3];
      for (const i of tri) {
        this.pos.push(p[i][0], p[i][1], p[i][2]);
        this.uv.push(uvs[i][0] / this.texW, 1 - uvs[i][1] / this.texH);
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

  // หมุนจุด (สเปซ Bedrock) รอบ pivot ด้วยการหมุนแบบ Bedrock: X ก่อน แล้ว Y แล้ว Z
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

  function addCube(mb, cube, bonePivot) {
    const o = cube.origin || [0, 0, 0], sz = cube.size || [0, 0, 0];
    const inf = +(cube.inflate || 0), mirror = !!cube.mirror, uv = cube.uv || [0, 0];
    const x0 = o[0] - inf, y0 = o[1] - inf, z0 = o[2] - inf;
    const x1 = o[0] + sz[0] + inf, y1 = o[1] + sz[1] + inf, z1 = o[2] + sz[2] + inf;
    const mn = [x0, y0, z0], mx = [x1, y1, z1];
    const w = Math.abs(sz[0]), h = Math.abs(sz[1]), d = Math.abs(sz[2]);
    const perFace = uv && !Array.isArray(uv);
    const crot = cube.rotation, cpiv = cube.pivot || [0, 0, 0];
    const flatAxis = sz[0] === 0 ? 0 : sz[1] === 0 ? 1 : sz[2] === 0 ? 2 : -1;

    for (const [name, start, ud, vd, normal] of FACES) {
      let u0, v0, u1, v1;
      if (perFace) {
        const f = uv[name];
        if (!f) continue;
        const fu = f.uv || [0, 0], fs = f.uv_size || [0, 0];
        u0 = +fu[0]; v0 = +fu[1]; u1 = u0 + (+fs[0]); v1 = v0 + (+fs[1]);
      } else {
        const r = boxUV(name, +uv[0], +uv[1], w, h, d);
        if (r[2] === 0 || r[3] === 0) continue;
        u0 = r[0]; v0 = r[1]; u1 = r[0] + r[2]; v1 = r[1] + r[3];
      }
      if (mirror) [u0, u1] = [u1, u0];

      const corner = (du, dv) => {
        const ix = start[0] + ud[0] * du + vd[0] * dv;
        const iy = start[1] + ud[1] * du + vd[1] * dv;
        const iz = start[2] + ud[2] * du + vd[2] * dv;
        return [ix ? mx[0] : mn[0], iy ? mx[1] : mn[1], iz ? mx[2] : mn[2]];
      };
      let pts = [corner(0, 0), corner(1, 0), corner(1, 1), corner(0, 1)];
      // cube แบน: ดันสองด้านที่ซ้อนกันออกจากกันนิดเดียว ไม่ให้กระพริบ
      if (flatAxis >= 0 && normal[flatAxis] !== 0) {
        const off = normal[flatAxis] * 0.01;
        pts = pts.map((p) => { const q = p.slice(); q[flatAxis] += off; return q; });
      }
      if (crot && (crot[0] || crot[1] || crot[2])) pts = pts.map((p) => rotateBedrock(p, crot, cpiv));
      // -> สเปซ bone (ลบ pivot) + กลับแกน Z
      const local = pts.map((p) => [p[0] - bonePivot[0], p[1] - bonePivot[1], -(p[2] - bonePivot[2])]);
      mb.quad(local, [[u0, v0], [u1, v0], [u1, v1], [u0, v1]]);
    }
  }

  function addPolyMesh(mb, mesh, bonePivot) {
    const positions = mesh.positions || [], uvs = mesh.uvs || [];
    let polys = mesh.polys;
    if (!positions.length || polys == null) return;
    const norm = !!mesh.normalized_uvs;
    const uvAt = (i) => {
      const t = uvs[i] || [0, 0];
      // poly_mesh นับ v จากล่างขึ้นบน -> แปลงเป็นพิกัดรูปภาพ (v ลง) ให้เหมือนกล่อง
      return norm ? [t[0] * mb.texW, (1 - t[1]) * mb.texH] : [+t[0], +t[1]];
    };
    if (typeof polys === "string") {
      const step = polys.startsWith("tri") ? 3 : 4;
      const list = [];
      for (let s = 0; s + step <= positions.length; s += step) {
        const poly = [];
        for (let i = s; i < s + step; i++) poly.push([i, i, i]);
        list.push(poly);
      }
      polys = list;
    }
    for (const poly of polys) {
      if (!poly || poly.length < 3) continue;
      const pts = [], uvl = [];
      for (const v of poly.slice(0, 4)) {
        const pi = Array.isArray(v) ? v[0] : v;
        const ui = Array.isArray(v) ? (v.length > 2 ? v[2] : v[0]) : v;
        const p = positions[pi];
        if (!p) { pts.length = 0; break; }
        pts.push([p[0] - bonePivot[0], p[1] - bonePivot[1], -(p[2] - bonePivot[2])]);
        uvl.push(uvAt(ui));
      }
      if (pts.length < 3) continue;
      if (pts.length === 3) { pts.push(pts[2]); uvl.push(uvl[2]); }
      mb.quad(pts, uvl);
    }
  }

  /** สร้าง THREE.Group จาก geo json + texture (THREE.Texture หรือ null = สีเรียบ) */
  function buildModel(json, texture, opts) {
    opts = opts || {};
    const geo = parseGeo(json);
    const root = new THREE.Group();
    root.name = geo.id;
    const groups = {};
    const byName = {};
    geo.bones.forEach((b, i) => { byName[b.name || ("_" + i)] = b; });

    const material = texture
      ? new THREE.MeshLambertMaterial({ map: texture, alphaTest: 0.5, side: THREE.DoubleSide, transparent: false })
      : new THREE.MeshLambertMaterial({ color: opts.color || 0xb9b6c8, side: THREE.DoubleSide });

    let faces = 0;
    const getGroup = (name, depth) => {
      if (groups[name]) return groups[name];
      const b = byName[name];
      const g = new THREE.Group();
      g.name = name;
      const piv = b.pivot || [0, 0, 0];
      const rot = b.rotation || [0, 0, 0];
      g.rotation.set(rot[0] * DEG, rot[1] * DEG, rot[2] * DEG, "ZYX");
      groups[name] = g;
      const parent = b.parent && byName[b.parent] && b.parent !== name && (depth || 0) < 32
        ? getGroup(b.parent, (depth || 0) + 1) : null;
      if (parent) {
        const pp = byName[b.parent].pivot || [0, 0, 0];
        g.position.set(piv[0] - pp[0], piv[1] - pp[1], -(piv[2] - pp[2]));
        parent.add(g);
      } else {
        g.position.set(piv[0], piv[1], -piv[2]);
        root.add(g);
      }
      return g;
    };

    for (const name of Object.keys(byName)) {
      const b = byName[name];
      const g = getGroup(name, 0);
      const piv = b.pivot || [0, 0, 0];
      const mb = new MeshBuilder(geo.texW, geo.texH);
      for (const c of (b.cubes || [])) addCube(mb, c, piv);
      if (b.poly_mesh) addPolyMesh(mb, b.poly_mesh, piv);
      if (mb.count) {
        g.add(new THREE.Mesh(mb.build(), material));
        faces += mb.count / 6;
      }
    }
    root.userData.faces = faces;
    root.userData.texW = geo.texW;
    root.userData.texH = geo.texH;
    return root;
  }

  function loadTexture(url) {
    return new Promise((resolve, reject) => {
      new THREE.TextureLoader().load(url, (tex) => {
        tex.magFilter = THREE.NearestFilter;
        tex.minFilter = THREE.LinearFilter;
        tex.generateMipmaps = false;
        tex.needsUpdate = true;
        resolve(tex);
      }, undefined, (e) => reject(new Error("โหลดรูปไม่ได้: " + url)));
    });
  }

  // ── ตัวดู ───────────────────────────────────────────────────────────────

  class Viewer {
    constructor(container) {
      this.el = container;
      this.scene = new THREE.Scene();
      this.camera = new THREE.PerspectiveCamera(28, 1, 0.1, 2000);
      this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
      this.renderer.setClearColor(0x000000, 0);
      this.renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
      container.appendChild(this.renderer.domElement);

      this.scene.add(new THREE.HemisphereLight(0xffffff, 0x554466, 0.85));
      const sun = new THREE.DirectionalLight(0xffffff, 0.7);
      sun.position.set(-3, 6, 5);
      this.scene.add(sun);
      const back = new THREE.DirectionalLight(0xffffff, 0.25);
      back.position.set(4, 2, -6);
      this.scene.add(back);

      this.holder = new THREE.Group();
      this.scene.add(this.holder);
      this.model = null;
      this.extra = null;
      this.yaw = 26; this.pitch = -12; this.dist = 80; this.baseDist = 80;
      this.center = new THREE.Vector3(0, 16, 0);
      this._drag = null;
      this._bind();
      this._ro = new ResizeObserver(() => this.resize());
      this._ro.observe(container);
      this.resize();
      this._loop = () => { this._frame = requestAnimationFrame(this._loop); if (this._dirty) { this._dirty = false; this.render(); } };
      this._dirty = true;
      this._loop();
    }

    _bind() {
      const c = this.renderer.domElement;
      c.addEventListener("pointerdown", (e) => { this._drag = [e.clientX, e.clientY, this.yaw, this.pitch]; c.setPointerCapture(e.pointerId); });
      c.addEventListener("pointermove", (e) => {
        if (!this._drag) return;
        this.yaw = this._drag[2] + (e.clientX - this._drag[0]) * 0.6;
        this.pitch = Math.max(-89, Math.min(89, this._drag[3] + (e.clientY - this._drag[1]) * 0.5));
        this.invalidate();
      });
      c.addEventListener("pointerup", () => { this._drag = null; });
      c.addEventListener("wheel", (e) => { e.preventDefault(); this.dist *= e.deltaY > 0 ? 1.12 : 0.89; this.dist = Math.max(this.baseDist * 0.25, Math.min(this.baseDist * 4, this.dist)); this.invalidate(); }, { passive: false });
      c.addEventListener("dblclick", () => this.resetView());
    }

    resize() {
      const w = Math.max(10, this.el.clientWidth), h = Math.max(10, this.el.clientHeight);
      this.renderer.setSize(w, h, false);
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
      this.invalidate();
    }

    invalidate() { this._dirty = true; }

    clear() {
      while (this.holder.children.length) this.holder.remove(this.holder.children[0]);
      this.model = null; this.extra = null;
      this.invalidate();
    }

    /** ใส่โมเดลหลัก (+ โมเดลเสริม เช่น หุ่นเทียบขนาด) แล้วจัดกล้องให้พอดี */
    show(model, extra) {
      this.clear();
      this.model = model;
      if (model) this.holder.add(model);
      if (extra) { this.extra = extra; this.holder.add(extra); }
      this.fit();
    }

    fit() {
      const box = new THREE.Box3().setFromObject(this.holder);
      if (box.isEmpty()) { this.center.set(0, 16, 0); this.baseDist = 80; }
      else {
        box.getCenter(this.center);
        const size = new THREE.Vector3(); box.getSize(size);
        const span = Math.max(size.x, size.y, size.z, 1);
        this.baseDist = span / (2 * Math.tan((this.camera.fov * DEG) / 2)) * 1.25;
      }
      this.dist = this.baseDist;
      this.invalidate();
    }

    resetView() { this.yaw = 26; this.pitch = -12; this.dist = this.baseDist; this.invalidate(); }

    render() {
      const y = this.yaw * DEG, p = this.pitch * DEG;
      const cx = this.center.x + this.dist * Math.sin(y) * Math.cos(p);
      const cy = this.center.y - this.dist * Math.sin(p);
      const cz = this.center.z + this.dist * Math.cos(y) * Math.cos(p);
      this.camera.position.set(cx, cy, cz);
      this.camera.lookAt(this.center);
      this.renderer.render(this.scene, this.camera);
    }

    /** ถ่ายมุมที่เห็นอยู่เป็น PNG โปร่ง (ตัดขอบว่างให้) คืน dataURL */
    snapshot(size) {
      size = size || 256;
      const w = this.renderer.domElement.width, h = this.renderer.domElement.height;
      const oldPR = this.renderer.getPixelRatio();
      this.renderer.setPixelRatio(1);
      this.renderer.setSize(size, size, false);
      this.camera.aspect = 1; this.camera.updateProjectionMatrix();
      this.render();
      const src = this.renderer.domElement;
      const cv = document.createElement("canvas");
      cv.width = size; cv.height = size;
      const ctx = cv.getContext("2d");
      ctx.drawImage(src, 0, 0);
      // คืนขนาดเดิม
      this.renderer.setPixelRatio(oldPR);
      this.renderer.setSize(w / oldPR, h / oldPR, false);
      this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
      this.invalidate();
      // ตัดขอบโปร่ง
      const img = ctx.getImageData(0, 0, size, size).data;
      let x0 = size, y0 = size, x1 = -1, y1 = -1;
      for (let yy = 0; yy < size; yy++) for (let xx = 0; xx < size; xx++) {
        if (img[(yy * size + xx) * 4 + 3] > 8) { if (xx < x0) x0 = xx; if (xx > x1) x1 = xx; if (yy < y0) y0 = yy; if (yy > y1) y1 = yy; }
      }
      if (x1 < 0) return cv.toDataURL("image/png");
      const out = document.createElement("canvas");
      out.width = x1 - x0 + 1; out.height = y1 - y0 + 1;
      out.getContext("2d").drawImage(cv, x0, y0, out.width, out.height, 0, 0, out.width, out.height);
      return out.toDataURL("image/png");
    }

    destroy() { cancelAnimationFrame(this._frame); this._ro.disconnect(); this.renderer.dispose(); }
  }

  global.GeoViewer = { buildModel, loadTexture, Viewer, HUMANOID, parseGeo };
})(window);
