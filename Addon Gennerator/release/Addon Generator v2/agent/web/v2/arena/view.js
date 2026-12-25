// ภาพ 3 มิติของสนามทดลอง (three.js): พื้นหญ้า · ผู้เล่น (โครง humanoid แบบเกม) · มอบของเกมแบบกล่อง · มอบ/ไอเทมของแพ็กจากโมเดลจริง
// (RP/models + entity + attachables + animations) · ของในมือ · พาร์ติเคิล · บล็อกที่สกิลวาง · ระเบิด/ฟ้าผ่า
import * as THREE from "three";
import { GROUND } from "./world.js";
import { Actor, createRuntime } from "./models.js";
import { createPackParticles } from "./particles.js";
import { compile, num, truthy } from "./molang.js";
import { FIRST_PERSON_EYE, PLAYER_ANIMS, PLAYER_SCRIPTS } from "./vanilla.js";

const PX = (c) => new THREE.Color(c);

/** สีพาร์ติเคิลของเกมตามชื่อ (ไม่มีรูปของเกมให้ใช้ — ประมาณจากชื่อ) */
const PSTYLE = [
  [/soul|blue_flame|sculk_soul/, { c: ["#5ee6ff", "#2fa8ff"], up: 0.03, life: 0.8, size: 0.16 }],
  [/flame|fire|lava|mobflame|campfire/, { c: ["#ffb02e", "#ff6a00", "#ffe08a"], up: 0.04, life: 0.6, size: 0.15 }],
  [/heart/, { c: ["#ff3b5c"], up: 0.04, life: 1.0, size: 0.28 }],
  [/crit|enchant/, { c: ["#ffffff", "#ffe066", "#9fd3ff"], spread: 0.12, life: 0.5, size: 0.1 }],
  [/villager_happy|happy|green|slime|spore_blossom/, { c: ["#5dff5d", "#2ecc40"], up: 0.02, life: 0.8, size: 0.13 }],
  [/totem/, { c: ["#f7e436", "#7be36b"], spread: 0.15, life: 1.0, size: 0.14 }],
  [/end_rod|endrod|glow|electric|spark|wax/, { c: ["#ffffff", "#fff6c2", "#bfe8ff"], spread: 0.05, life: 0.9, size: 0.1 }],
  [/explosion|explode/, { c: ["#ffffff", "#d9d9d9", "#ffb36b"], spread: 0.25, life: 0.6, size: 0.6, n: 6 }],
  [/smoke|ash|poof|cloud|dust_plume|campfire_smoke/, { c: ["#9a9a9a", "#d0d0d0"], up: 0.02, life: 1.0, size: 0.25 }],
  [/water|splash|bubble|rain|drip_water|dolphin/, { c: ["#3f8cff", "#a8d4ff"], grav: 0.01, life: 0.6, size: 0.1 }],
  [/snow|ice|frost/, { c: ["#ffffff", "#dff3ff"], grav: 0.003, life: 1.2, size: 0.1 }],
  [/portal|dragon|ender|purple|witch|reverse_portal|nectar|sonic/, { c: ["#c06bff", "#7b2cff", "#ff7bff"], spread: 0.08, life: 0.9, size: 0.12 }],
  [/redstone|red_dust/, { c: ["#ff2020", "#a00000"], life: 0.8, size: 0.1 }],
  [/note/, { c: ["#ff4d4d", "#4dff4d", "#4d79ff", "#ffd24d", "#ff4dff"], up: 0.03, life: 0.9, size: 0.18 }],
  [/ink|squid|black|dark/, { c: ["#1a1a1a", "#333333"], life: 0.8, size: 0.15 }],
  [/honey|yellow|gold|lightning/, { c: ["#ffd23f"], life: 0.8, size: 0.1 }],
  [/knockback|roar|wind|breeze|gust/, { c: ["#e6f3ff", "#c9dcff"], spread: 0.2, life: 0.5, size: 0.3, n: 4 }],
];

function hashColor(s) {
  let h = 0;
  for (const ch of String(s)) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return new THREE.Color().setHSL((h % 360) / 360, 0.75, 0.6);
}

const BLOCK_COLOR = [
  [/blue_ice|packed_ice|ice/, "#9cc8ff", 0.85], [/glass/, "#dff5ff", 0.35], [/web/, "#f0f0f0", 0.55], [/water/, "#3f76e4", 0.6],
  [/lava|magma/, "#ff5a00", 1], [/soul_fire/, "#3fe0ff", 0.8], [/fire/, "#ff8a00", 0.8], [/obsidian/, "#1b1030", 1],
  [/bedrock/, "#444444", 1], [/stone|cobble|andesite|deepslate|tuff/, "#8a8a8a", 1], [/dirt|mud|podzol/, "#8b5a2b", 1],
  [/grass/, "#5d9b3a", 1], [/sand/, "#e3d59a", 1], [/log|wood|planks|stripped/, "#a07040", 1], [/leaves/, "#3f7f2f", 0.9],
  [/gold/, "#f5d342", 1], [/diamond/, "#6be3e3", 1], [/iron/, "#d8d8d8", 1], [/emerald/, "#3ad16b", 1], [/redstone/, "#b02020", 1],
  [/amethyst/, "#9a6ad6", 1], [/snow|powder/, "#ffffff", 1], [/barrier/, "#ff4040", 0.25], [/light_block/, "#fff7b0", 0.2],
];

function grassTexture() {
  const c = document.createElement("canvas");
  c.width = c.height = 16;
  const g = c.getContext("2d");
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) {
    const n = Math.random();
    g.fillStyle = n > 0.85 ? "#79b84a" : n > 0.5 ? "#6aa83f" : n > 0.2 ? "#5f9b38" : "#56902f";
    g.fillRect(x, y, 1, 1);
  }
  g.fillStyle = "rgba(0,0,0,0.07)";
  g.fillRect(0, 15, 16, 1); g.fillRect(15, 0, 1, 16);
  const t = new THREE.CanvasTexture(c);
  t.magFilter = THREE.NearestFilter;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function textSprite(text, color = "#fff", bg = "rgba(0,0,0,0.45)", scale = 0.5) {
  const c = document.createElement("canvas");
  const g = c.getContext("2d");
  g.font = "bold 40px Segoe UI, Leelawadee UI, sans-serif";
  const w = Math.ceil(g.measureText(text).width) + 24;
  c.width = w; c.height = 56;
  g.font = "bold 40px Segoe UI, Leelawadee UI, sans-serif";
  g.fillStyle = bg; g.fillRect(0, 0, w, 56);
  g.fillStyle = color; g.textBaseline = "middle"; g.fillText(text, 12, 30);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, depthWrite: false }));
  s.scale.set((w / 56) * scale, scale, 1);
  return s;
}

function letterTexture(text, color) {
  const c = document.createElement("canvas");
  c.width = c.height = 32;
  const g = c.getContext("2d");
  g.fillStyle = color; g.fillRect(2, 2, 28, 28);
  g.fillStyle = "#fff"; g.font = "bold 20px sans-serif"; g.textAlign = "center"; g.textBaseline = "middle";
  g.fillText(text.slice(0, 1).toUpperCase(), 16, 17);
  const t = new THREE.CanvasTexture(c);
  t.magFilter = THREE.NearestFilter;
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

/* ---------------- โมเดลกล่องแบบมายคราฟต์ ---------------- */
function boxMesh(w, h, d, color, opts = {}) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshLambertMaterial({ color, transparent: true, ...opts }));
  return m;
}
function limb(w, h, d, color, x, y, z) {
  const pivot = new THREE.Group();
  pivot.position.set(x, y, z);
  const m = boxMesh(w, h, d, color);
  m.position.y = -h / 2;
  pivot.add(m);
  return pivot;
}
const SKINS = {
  "minecraft:player": { head: "#c69c6d", body: "#00a8a8", arm: "#c69c6d", leg: "#3b3bbd", eyes: "#3b2a8a" },
  "minecraft:zombie": { head: "#5a8f3e", body: "#2fa3a3", arm: "#5a8f3e", leg: "#3c3c9a", eyes: "#111111", zombie: true },
  "minecraft:husk": { head: "#a08c5c", body: "#6b5a3a", arm: "#a08c5c", leg: "#4a3f2a", eyes: "#111", zombie: true },
  "minecraft:drowned": { head: "#5aa6a0", body: "#3f7f7a", arm: "#5aa6a0", leg: "#2f5f5a", eyes: "#7fffff", zombie: true },
  "minecraft:skeleton": { head: "#d8d8d8", body: "#c8c8c8", arm: "#c8c8c8", leg: "#bdbdbd", eyes: "#222", thin: true },
  "minecraft:stray": { head: "#b8c8cc", body: "#8fa6ab", arm: "#b8c8cc", leg: "#8fa6ab", eyes: "#222", thin: true },
  "minecraft:villager_v2": { head: "#b98a62", body: "#7a5a3a", arm: "#b98a62", leg: "#7a5a3a", eyes: "#3a7a3a" },
  "minecraft:villager": { head: "#b98a62", body: "#7a5a3a", arm: "#b98a62", leg: "#7a5a3a", eyes: "#3a7a3a" },
  "minecraft:pillager": { head: "#9b9b8f", body: "#4b4b6b", arm: "#9b9b8f", leg: "#3a3a3a", eyes: "#222" },
  "minecraft:vindicator": { head: "#9b9b8f", body: "#3a3a4a", arm: "#9b9b8f", leg: "#3a3a3a", eyes: "#222" },
  "minecraft:enderman": { head: "#161616", body: "#161616", arm: "#161616", leg: "#161616", eyes: "#d06bff", thin: true },
  "minecraft:creeper": { head: "#4fa83a", body: "#4fa83a", arm: null, leg: "#3f8f2f", eyes: "#111" },
  "minecraft:piglin": { head: "#e6a08a", body: "#7a4a2a", arm: "#e6a08a", leg: "#5a3a1a", eyes: "#222" },
};
const QUAD = { "minecraft:cow": "#4a3424", "minecraft:pig": "#f0a5a2", "minecraft:sheep": "#f2f2f2", "minecraft:wolf": "#d8d0c8",
  "minecraft:horse": "#8a5a32", "minecraft:fox": "#e07a2a", "minecraft:cat": "#c8a060" };

function humanoid(type, w, h) {
  const k = SKINS[type] ?? { head: "#b0b0b0", body: hashColor(type).getStyle(), arm: "#b0b0b0", leg: "#555", eyes: "#111" };
  const s = h / 1.8;
  const g = new THREE.Group();
  const inner = new THREE.Group();
  inner.scale.set(s, s, s);
  g.add(inner);
  const t = k.thin ? 0.125 : 0.25;
  const body = boxMesh(0.5, 0.75, 0.25, k.body); body.position.y = 1.125;
  const headG = new THREE.Group(); headG.position.y = 1.5;
  const head = boxMesh(0.5, 0.5, 0.5, k.head); head.position.y = 0.25;
  const eyeL = boxMesh(0.1, 0.06, 0.02, k.eyes); eyeL.position.set(0.11, 0.27, 0.26);
  const eyeR = eyeL.clone(); eyeR.position.x = -0.11;
  headG.add(head, eyeL, eyeR);
  const legL = limb(t, 0.75, t, k.leg, 0.125, 0.75, 0), legR = limb(t, 0.75, t, k.leg, -0.125, 0.75, 0);
  inner.add(body, headG, legL, legR);
  let armL = null, armR = null;
  if (k.arm) {
    armL = limb(t, 0.75, t, k.arm, 0.25 + t / 2, 1.5, 0);
    armR = limb(t, 0.75, t, k.arm, -0.25 - t / 2, 1.5, 0);
    inner.add(armL, armR);
  }
  const hand = new THREE.Group();          // ตำแหน่งของในมือขวา
  hand.position.set(0, -0.7, 0.12);
  armR?.add(hand);
  return { group: g, kind: "human", head: headG, armL, armR, legL, legR, hand, zombie: !!k.zombie, mats: collectMats(g) };
}
function quadruped(type, w, h) {
  const col = QUAD[type] ?? hashColor(type).getStyle();
  const g = new THREE.Group();
  const legH = h * 0.4, bodyH = h * 0.45;
  const body = boxMesh(w * 0.7, bodyH, w * 1.2, col); body.position.y = legH + bodyH / 2;
  const headG = new THREE.Group(); headG.position.set(0, legH + bodyH * 0.9, w * 0.65);
  const head = boxMesh(w * 0.5, w * 0.5, w * 0.45, col); head.position.z = w * 0.15;
  headG.add(head);
  const legs = [];
  for (const [x, z] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) {
    const l = limb(w * 0.2, legH, w * 0.2, col, (x * w) / 4, legH, (z * w) / 2.2);
    legs.push(l);
    g.add(l);
  }
  g.add(body, headG);
  return { group: g, kind: "quad", head: headG, legs, mats: collectMats(g) };
}
function collectMats(g) {
  const out = [];
  g.traverse((o) => { if (o.material) out.push(o.material); });
  return out;
}

/* ---------------- พาร์ติเคิล: จุดลอยแบบมีสี/ขนาด/จางหาย (shader เล็ก ๆ) ---------------- */
class Particles {
  constructor(scene, max = 5000) {
    this.max = max;
    this.n = 0;
    this.pos = new Float32Array(max * 3);
    this.col = new Float32Array(max * 4);
    this.size = new Float32Array(max);
    this.p = [];
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(this.pos, 3).setUsage(THREE.DynamicDrawUsage));
    geo.setAttribute("rgba", new THREE.BufferAttribute(this.col, 4).setUsage(THREE.DynamicDrawUsage));
    geo.setAttribute("size", new THREE.BufferAttribute(this.size, 1).setUsage(THREE.DynamicDrawUsage));
    this.geo = geo;
    const mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false,
      uniforms: { scale: { value: 600 } },
      vertexShader: `attribute float size; attribute vec4 rgba; varying vec4 vC; uniform float scale;
        void main(){ vC = rgba; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_PointSize = size * scale / max(0.1, -mv.z); gl_Position = projectionMatrix * mv; }`,
      fragmentShader: `varying vec4 vC; void main(){ vec2 c = gl_PointCoord - 0.5; float d = length(c); if (d > 0.5) discard;
        gl_FragColor = vec4(vC.rgb, vC.a * smoothstep(0.5, 0.25, d)); }`,
    });
    this.points = new THREE.Points(geo, mat);
    this.points.frustumCulled = false;
    scene.add(this.points);
  }
  add(x, y, z, vx, vy, vz, color, size, life, grav = 0) {
    if (this.p.length >= this.max) this.p.shift();
    this.p.push({ x, y, z, vx, vy, vz, c: color, size, life, max: life, grav });
  }
  update(dt) {
    const keep = [];
    for (const q of this.p) {
      q.life -= dt;
      if (q.life <= 0) continue;
      q.vy -= q.grav * dt * 20;
      q.x += q.vx * dt * 20; q.y += q.vy * dt * 20; q.z += q.vz * dt * 20;
      keep.push(q);
    }
    this.p = keep;
    const n = Math.min(this.max, keep.length);
    for (let i = 0; i < n; i++) {
      const q = keep[i];
      this.pos[i * 3] = q.x; this.pos[i * 3 + 1] = q.y; this.pos[i * 3 + 2] = q.z;
      this.col[i * 4] = q.c.r; this.col[i * 4 + 1] = q.c.g; this.col[i * 4 + 2] = q.c.b;
      this.col[i * 4 + 3] = Math.min(1, (q.life / q.max) * 1.6);
      this.size[i] = q.size * (0.6 + 0.4 * (q.life / q.max));
    }
    this.geo.setDrawRange(0, n);
    this.geo.attributes.position.needsUpdate = true;
    this.geo.attributes.rgba.needsUpdate = true;
    this.geo.attributes.size.needsUpdate = true;
  }
}

const lcs = (s) => String(s ?? "").toLowerCase();
const SLOTS = [["Mainhand", "main_hand"], ["Offhand", "off_hand"], ["Head", "head"], ["Chest", "chest"], ["Legs", "legs"], ["Feet", "feet"]];
const SLOT_OF = { "slot.weapon.mainhand": "Mainhand", "slot.weapon.offhand": "Offhand", "slot.armor.head": "Head", "slot.armor.chest": "Chest",
  "slot.armor.legs": "Legs", "slot.armor.feet": "Feet", main_hand: "Mainhand", off_hand: "Offhand", head: "Head", chest: "Chest", legs: "Legs", feet: "Feet" };
const SLOT_BONE = { main_hand: "rightItem", off_hand: "leftItem", head: "head", chest: "body", legs: "body", feet: "body" };

/** link = { report(level, text), sound(id, loc) } — ช่องทางส่งปัญหา/เสียงกลับไปที่ HUD */
export function createView(root, pack, link = {}) {
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  root.appendChild(renderer.domElement);
  const scene = new THREE.Scene();
  const SKY = new THREE.Color("#8fc0f5");
  scene.background = SKY.clone();
  scene.fog = new THREE.Fog(SKY.clone(), 45, 150);
  const camera = new THREE.PerspectiveCamera(70, 1, 0.05, 400);
  camera.rotation.order = "YXZ";
  scene.add(camera);
  const hemi = new THREE.HemisphereLight("#dcefff", "#4f6f3a", 1.6);
  const sun = new THREE.DirectionalLight("#ffffff", 1.6);
  sun.position.set(30, 80, 20);
  scene.add(hemi, sun);

  // พื้น
  const gt = grassTexture();
  gt.repeat.set(240, 240);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(240, 240), new THREE.MeshLambertMaterial({ map: gt }));
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = GROUND;
  scene.add(ground);
  // หลักบอกระยะ (5, 10, 15 … บล็อกจากจุดเกิดไปข้างหน้า) — ไว้กะระยะสกิล
  for (let d = 5; d <= 40; d += 5) {
    const post = boxMesh(0.3, 1.2, 0.3, d % 10 ? "#e8e8e8" : "#ffcc33");
    post.position.set(-2, GROUND + 0.6, 0.5 + d);
    const lbl = textSprite(`${d} บล็อก`, "#fff", "rgba(0,0,0,0.5)", 0.4);
    lbl.position.set(-2, GROUND + 1.6, 0.5 + d);
    scene.add(post, lbl);
  }

  const particles = new Particles(scene);
  const packParticles = createPackParticles(scene, pack);      // พาร์ติเคิลของแพ็กที่มีรูป
  const meshes = new Map();          // entity -> model
  const blocks = new Map();          // "x,y,z" -> mesh
  const fx = [];                     // ระเบิด / ฟ้าผ่า ชั่วคราว
  const texCache = new Map();
  const loader = new THREE.TextureLoader();
  let shake = { until: 0, power: 0 };
  let mode = 0;                      // 0 = มุมมองตา · 1 = หลังตัว · 2 = หน้าตัว
  let swingT = 0, swingKind = "attack", heldUsing = false;

  function texture(url, fallbackText) {
    const key = url || "letter:" + fallbackText;
    if (texCache.has(key)) return texCache.get(key);
    let t;
    if (url) {
      t = loader.load(url);
      t.magFilter = THREE.NearestFilter;
      t.colorSpace = THREE.SRGBColorSpace;
    } else t = letterTexture(fallbackText || "?", hashColor(fallbackText).getStyle());
    texCache.set(key, t);
    return t;
  }

  /* ---------- โมเดลของแพ็ก (models.js) ---------- */
  const rt = createRuntime(pack, { particle: (id, loc) => particle(id, loc), sound: (id, loc) => link.sound?.(id, loc) });
  const reported = new Set();
  function flushProblems(actor, who) {
    if (!actor?.problems.size) return;
    for (const p of actor.problems) {
      const msg = `${who}: ${p}`;
      if (!reported.has(msg)) { reported.add(msg); link.report?.("warn", msg); }
    }
    actor.problems.clear();
  }
  let curP = null, curTick = 0, curAlpha = 1, curUsing = null;
  const held = { stack: null, info: null, id: null, attachable: false };
  let armHeight = 1;                 // ยกแขนขึ้นตอนเปลี่ยนของในมือ (variable.player_arm_height)

  // มุมมองตา: วาดแขน/ของในมือในฉากแยก ทับบนภาพโลก (ไม่จมกำแพง แสงคงที่แบบเกม)
  const fpScene = new THREE.Scene();
  const fpCam = new THREE.PerspectiveCamera(70, 1, 0.01, 20);
  fpScene.add(fpCam, new THREE.HemisphereLight("#e6f2ff", "#7a7f6a", 1.9));
  const fpSun = new THREE.DirectionalLight("#ffffff", 1.2);
  fpSun.position.set(-0.3, 1, 0.8);
  fpScene.add(fpSun);

  // ของในมือ (มุมมองตา) ที่ไม่มีแอตแทชเอเบิล: แผ่นรูปไอคอนมุมขวาล่าง
  const heldGroup = new THREE.Group();
  fpCam.add(heldGroup);
  const heldMat = new THREE.MeshBasicMaterial({ transparent: true, alphaTest: 0.4, side: THREE.DoubleSide });
  const heldPlane = new THREE.Mesh(new THREE.PlaneGeometry(0.3, 0.3), heldMat);
  heldGroup.add(heldPlane);
  function setHeld(info, stack) {
    const id = stack?.typeId ?? null;
    if (id !== held.id) armHeight = 0;
    Object.assign(held, { stack: stack ?? null, info: info ?? null, id, attachable: !!(id && pack.attachables?.get(id)?.length) });
    if (!stack) { heldPlane.visible = false; return; }
    heldMat.map = texture(info?.icon, (info?.name || stack.typeId).replace(/^.*:/, ""));
    heldMat.needsUpdate = true;
    heldPlane.visible = !held.attachable;
  }

  /* ---------- ผู้เล่น: โครง humanoid แบบเกม + ของจาก player.entity.json ของแพ็ก (ถ้ามี) ---------- */
  const playerCE = pack.clientEntities?.get("minecraft:player") ?? null;
  const playerDesc = (() => {
    const ce = playerCE ?? {};
    const animations = { ...(ce.animations || {}) };
    for (const k of Object.keys(PLAYER_ANIMS)) animations[k] = k;
    const inPack = (n) => { const id = lcs(animations[n] ?? n); return pack.animations?.has(id) || pack.controllers?.has(id); };
    const nameOf = (e) => (typeof e === "string" ? e : Object.keys(e || {})[0]);
    const packAnimate = (Array.isArray(ce.scripts?.animate) ? ce.scripts.animate : []).filter((e) => inPack(nameOf(e)));
    const textures = { ...(ce.textures || {}) };
    if (!rt.texture(textures.default)) textures.default = "arena:skin";
    const gdef = ce.geometry?.default;
    return {
      ...ce, identifier: "minecraft:player", animations, textures,
      geometry: { ...(ce.geometry || {}), default: gdef && pack.geometries?.has(lcs(gdef)) ? gdef : "geometry.humanoid.custom" },
      materials: { default: "entity_alphatest", ...(ce.materials || {}) },
      scripts: { initialize: ce.scripts?.initialize, pre_animation: PLAYER_SCRIPTS.pre_animation, scale: ce.scripts?.scale ?? "0.9375" },
      packAnimate, packPre: ce.scripts?.pre_animation,
    };
  })();
  function playerEngine(fp) {
    return (a) => {
      const v = a.v;
      v.attack_time = swingT > 0 ? 1 - swingT : 0;
      v.is_holding_right = held.stack ? 1 : 0;
      v.is_holding_left = curP?.equip?.Offhand ? 1 : 0;
      v.is_first_person = fp ? 1 : 0;
      v.bob_animation = 1;
      v.first_person_item_rotation_factor = 1;
      v.gliding_speed_value = 1;
      v.player_arm_height = armHeight;
      v.arena_has_attachable = held.attachable ? 1 : 0;
      v.player_x_rotation = curP?.rotation.x ?? 0;
      v.is_paperdoll = 0; v.map_face_icon = 0; v.swim_amount = 0;
    };
  }
  function playerActor(fp, rec) {
    const a = new Actor(rt, playerDesc, {
      query: rec.query, animate: [...(fp ? PLAYER_SCRIPTS.first : PLAYER_SCRIPTS.third), ...playerDesc.packAnimate],
      prePack: playerDesc.packPre, engine: playerEngine(fp), context: { is_first_person: fp ? 1 : 0 },
    });
    // มุมมองตา (ตามเรนเดอร์คอนโทรลเลอร์ของเกม): เห็นแค่แขนขวา และเฉพาะตอนมือว่าง
    if (fp) a.layers = a.layers.map((L) => ({ ...L, when: null, visible: (b) => (b === "rightarm" || b === "rightsleeve") && !held.stack }));
    return a;
  }

  /* ---------- คิวรีของเอนทิตี้ (query.*) จากสถานะในสนาม ---------- */
  function newState() { return { dist: 0, walk: 0, ms: 0, life: 0, speed: 0, pd: [0, 0, 0] }; }
  function track(rec, e, dt) {
    const es = rec.es;
    const pr = e._prev ?? e.location, L = e.location;
    es.pd = [L.x - pr.x, L.y - pr.y, L.z - pr.z];
    es.speed = Math.hypot(es.pd[0], es.pd[2]);
    es.ms += (Math.min(1, es.speed * 4) - es.ms) * Math.min(1, dt * 8);
    es.dist += es.ms * dt * 20;
    es.walk += es.speed * 0.6 * dt * 20;
    es.life = ((e === curP ? curTick : e._age ?? 0) + curAlpha) / 20;
  }
  function equipOf(e, slot) { return slot === "Mainhand" && e === curP ? held.stack : e.equip?.[slot]; }
  function entityQuery(e, rec) {
    return (n, a) => {
      const es = rec.es;
      switch (n) {
        case "life_time": return es.life;
        case "is_sneaking": return e.isSneaking ? 1 : 0;
        case "is_sprinting": return e.isSprinting ? 1 : 0;
        case "is_moving": return es.speed > 0.01 ? 1 : 0;
        case "modified_move_speed": return es.ms;
        case "modified_distance_moved": return es.dist;
        case "walk_distance": case "distance_moved": return es.walk;
        case "ground_speed": return es.speed * 20;
        case "vertical_speed": return es.pd[1] * 20;
        case "position_delta": return es.pd[Math.max(0, Math.min(2, num(a[0]) | 0))];
        case "position": return [e.location.x, e.location.y, e.location.z][Math.max(0, Math.min(2, num(a[0]) | 0))];
        case "is_on_ground": return e.isOnGround ? 1 : 0;
        case "is_alive": return e._dead ? 0 : 1;
        case "is_jumping": return e.isJumping || (!e.isOnGround && (e.velocity?.y ?? 0) > 0) ? 1 : 0;
        case "is_falling": return !e.isOnGround && (e.velocity?.y ?? 0) < 0 ? 1 : 0;
        case "health": return e.hp?.current ?? 0;
        case "max_health": return e.hp?.max ?? 0;
        case "target_x_rotation": case "head_x_rotation": case "body_x_rotation": return n === "body_x_rotation" ? 0 : e.rotation.x;
        case "target_y_rotation": case "head_y_rotation": return 0;
        case "body_y_rotation": return e.rotation.y;
        case "camera_rotation": return num(a[0]) ? e.rotation.y : e.rotation.x;
        case "is_first_person": return e === curP && mode === 0 ? 1 : 0;
        case "is_using_item": return e === curP && curUsing ? 1 : 0;
        case "main_hand_item_use_duration": return e === curP && curUsing ? (curTick - curUsing.start) / 20 : 0;
        case "main_hand_item_max_duration": return e === curP && curUsing ? curUsing.dur / 20 : 0;
        case "property": case "has_property": {
          let v = e.props?.get?.(a[0]);
          if (v === undefined) v = pack.entities.get(e.typeId)?.props?.[a[0]];
          if (n === "has_property") return v === undefined ? 0 : 1;
          return typeof v === "boolean" ? +v : v ?? 0;
        }
        case "get_equipped_item_name": {
          const it = equipOf(e, num(a[0]) === 1 || a[0] === "off_hand" ? "Offhand" : "Mainhand");
          return it ? it.typeId.replace(/^.*:/, "") : "";
        }
        case "is_item_name_any": {
          const slot = SLOT_OF[lcs(a[0])] ?? "Mainhand", names = a.slice(typeof a[1] === "number" ? 2 : 1).map((s) => (String(s).includes(":") ? s : `minecraft:${s}`));
          const it = equipOf(e, slot);
          return it && names.includes(it.typeId) ? 1 : 0;
        }
        case "is_item_equipped": return equipOf(e, num(a[0]) === 1 ? "Offhand" : "Mainhand") ? 1 : 0;
        case "has_head_gear": return e.equip?.Head ? 1 : 0;
        case "item_slot_to_bone_name": return SLOT_BONE[lcs(a[0])] ?? "rightItem";
        case "owner_identifier": return e.typeId;
        case "is_invisible": return e.effects?.has?.("invisibility") ? 1 : 0;
        case "hurt_time": return e._hurt ?? 0;
        case "is_on_fire": return (e._fire ?? 0) > 0 ? 1 : 0;
        case "is_delayed_attacking": return (e._swing ?? 0) > 0 ? 1 : 0;
        case "frame_alpha": return curAlpha;
        case "get_name": return e.nameTag || "";
        case "is_name_any": return a.includes(e.nameTag) ? 1 : 0;
        case "has_any_family": case "is_family_any": { const f = pack.entities.get(e.typeId)?.families ?? (e === curP ? ["player"] : []); return a.some((x) => f.includes(x)) ? 1 : 0; }
        case "is_owner_identifier_any": return a.includes(e.typeId) ? 1 : 0;
        case "time_stamp": return curTick;
      }
      return 0;
    };
  }

  /* ---------- แอตแทชเอเบิล: ของในมือ/ที่ใส่ → โมเดลเกาะกระดูกเจ้าของ ---------- */
  function pickAttachable(id, e, rec) {
    for (const d of pack.attachables?.get(id) ?? []) {
      if (d.condition == null) return d;
      const f = compile(d.condition);
      if (truthy(f({ v: {}, t: {}, c: {}, q: (n, a) => (n === "owner_identifier" ? e.typeId : rec.query(n, a)) }))) return d;
    }
    return null;
  }
  function syncAttachables(rec, e, fp, dt) {
    for (const [slot, cs] of SLOTS) {
      if (fp && slot !== "Mainhand") continue;          // มุมมองตาเห็นแค่ของในมือหลัก
      const id = equipOf(e, slot)?.typeId ?? null;
      let cur = rec.attach.get(slot);
      if ((cur?.id ?? null) !== id) {
        cur?.actor?.dispose();
        rec.attach.delete(slot);
        cur = null;
        const def = id && pickAttachable(id, e, rec);
        if (id) {
          cur = { id, actor: def ? new Actor(rt, def, { holder: rec.actor, query: rec.query, context: { item_slot: cs, is_first_person: fp ? 1 : 0 } }) : null };
          rec.attach.set(slot, cur);
        }
      }
      if (cur?.actor) { cur.actor.update(dt); flushProblems(cur.actor, cur.id); }
    }
  }

  /** เอนทิตี้ที่มีโมเดลจากแพ็ก (หรือผู้เล่น) → กลุ่มในโลก: หมุน 180° (ไฟล์หันหน้า -Z) + ย่อพิกเซลเป็นบล็อก */
  function actorRecord(e, actor, rec) {
    const g = new THREE.Group(), inner = new THREE.Group();
    inner.rotation.y = Math.PI;
    inner.add(actor.group);
    g.add(inner);
    return Object.assign(rec, { group: g, inner, kind: "actor", actor, mats: actor.materials, attach: rec.attach ?? new Map(),
      scaleFn: compile(actor.desc.scripts?.scale ?? 1), bpScale: pack.entities.get(e.typeId)?.scale ?? 1 });
  }
  function playerRecord(e) {
    const rec = { es: newState(), attach: new Map() };
    rec.query = entityQuery(e, rec);
    actorRecord(e, playerActor(false, rec), rec);
    rec.held = new THREE.Mesh(new THREE.PlaneGeometry(9, 9), heldMat);       // ไอคอนในมือ (มองจากข้างนอก) ถ้าไม่มีแอตแทชเอเบิล
    rec.held.rotation.set(0, Math.PI / 2, Math.PI / 4);
    rec.held.position.set(0, -1, -4);
    return rec;
  }
  function entityRecord(e, ce) {
    const rec = { es: newState(), attach: new Map() };
    rec.query = entityQuery(e, rec);
    const actor = new Actor(rt, ce, { query: rec.query, engine: (a) => { a.v.attack_time = (e._swing ?? 0) > 0 ? (8 - e._swing) / 8 : 0; } });
    actorRecord(e, actor, rec);
    actor.update(0);
    flushProblems(actor, e.typeId);
    if (!actor.shown?.length) { actor.dispose(); return null; }      // วาดไม่ได้ (ไม่มี geometry ในแพ็ก) → ใช้กล่องแทน
    return rec;
  }
  function updateActor(rec, e, dt) {
    track(rec, e, dt);
    rec.inner.scale.setScalar((Math.max(0.001, num(rec.scaleFn(rec.actor.ctx))) * rec.bpScale) / 16);
    rec.actor.update(dt);
    flushProblems(rec.actor, e.typeId);
    syncAttachables(rec, e, false, dt);
    if (rec.held) {
      const ri = rec.actor.primary?.bones.get("rightitem");
      if (ri && rec.held.parent !== ri.group) ri.group.add(rec.held);
      rec.held.visible = !!held.stack && !held.attachable;
    }
  }

  // มุมมองตา: โมเดลผู้เล่นชุดที่ 2 (แขนขวา) ผูกกับกล้อง — จุดหมุนคอ (0,24,0) อยู่ที่กล้อง แกน +Z ของโมเดลไปทางที่มอง
  const fpWrap = new THREE.Group();
  fpWrap.rotation.y = Math.PI;
  fpCam.add(fpWrap);
  let fp = null;
  function updateFirstPerson(P, dt) {
    const rec3 = meshes.get(P);
    if (!rec3?.actor) return;
    if (!fp) {
      fp = { es: rec3.es, query: rec3.query, attach: new Map() };
      fp.actor = playerActor(true, fp);
      fpWrap.add(fp.actor.group);
    }
    const s = Math.max(0.001, num(rec3.scaleFn(rec3.actor.ctx))) / 16;
    fpWrap.scale.setScalar(s);
    fpWrap.position.set(0, -FIRST_PERSON_EYE[1] * s, 0);
    fp.actor.update(dt);
    syncAttachables(fp, P, true, dt);
  }

  function modelFor(e, P) {
    const w = e._w ?? 0.6, h = e._h ?? 1.8;
    if (e === P) return playerRecord(e);
    const ce = e.typeId !== "minecraft:player" && pack.clientEntities?.get(e.typeId);
    if (ce) { const rec = entityRecord(e, ce); if (rec) return rec; }
    if (e.typeId === "minecraft:item") {
      const info = pack.items.get(e._item?.typeId);
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture(info?.icon ?? e._icon, (e._item?.typeId ?? "item").replace(/^.*:/, "")), alphaTest: 0.4 }));
      s.scale.set(0.35, 0.35, 1);
      const g = new THREE.Group(); s.position.y = 0.25; g.add(s);
      return { group: g, kind: "item", mats: [] };
    }
    if (e.typeId === "minecraft:lightning_bolt") return { group: new THREE.Group(), kind: "none", mats: [] };
    if (e._living === false) {
      const m = boxMesh(Math.max(0.2, w), Math.max(0.2, h), Math.max(0.2, w), e.typeId === "minecraft:tnt" ? "#d83a2a" : hashColor(e.typeId), { emissive: e._projectile ? hashColor(e.typeId) : "#000" });
      m.position.y = Math.max(0.2, h) / 2;
      const g = new THREE.Group(); g.add(m);
      return { group: g, kind: "box", mats: [m.material] };
    }
    if (SKINS[e.typeId] || (h >= 1.4 && w <= 1 && !QUAD[e.typeId])) return humanoid(e.typeId, w, h);
    if (QUAD[e.typeId] || w > h) return quadruped(e.typeId, w, h);
    const m = boxMesh(w, h, w, hashColor(e.typeId)); m.position.y = h / 2;
    const g = new THREE.Group(); g.add(m);
    return { group: g, kind: "box", mats: [m.material] };
  }

  const lerp = (a, b, t) => a + (b - a) * t;
  const playOn = (m, name, opts) => (m?.kind === "actor" ? m.actor.playRuntime(name, opts) : false);

  function syncEntities(list, alpha, P, tick, dt) {
    const seen = new Set();
    for (const e of list) {
      if (!e._setup || !e.isValid) continue;
      seen.add(e);
      let m = meshes.get(e);
      if (!m) {
        m = modelFor(e, P);
        meshes.set(e, m);
        scene.add(m.group);
        for (const [n, o] of e._animQueue?.splice(0) ?? []) playOn(m, n, o);
      }
      m.group.visible = !(e === P && mode === 0);            // มุมมองตา: ตัวเองไม่วาด (แต่ยังขยับท่าต่อ)
      const pr = e._prev ?? e.location, L = e.location;
      m.group.position.set(lerp(pr.x, L.x, alpha), lerp(pr.y, L.y, alpha), lerp(pr.z, L.z, alpha));
      m.group.rotation.y = (-e.rotation.y * Math.PI) / 180;
      if (m.kind === "item") { m.group.rotation.y = tick * 0.05; continue; }
      if (m.kind === "actor") updateActor(m, e, dt);
      const speed = Math.hypot(L.x - pr.x, L.z - pr.z);
      m.walk = (m.walk ?? 0) + speed * 3.2;
      const sw = Math.sin(m.walk) * Math.min(1, speed * 7) * 0.9;
      if (m.kind === "human") {
        m.legL.rotation.x = sw; m.legR.rotation.x = -sw;
        const atk = (e._swing ?? 0) > 0 ? Math.sin(((8 - e._swing) / 8) * Math.PI) * 1.2 : 0;
        if (m.zombie) { m.armL.rotation.x = -Math.PI / 2 - atk * 0.5; m.armR.rotation.x = -Math.PI / 2 - atk * 0.5; }
        else if (m.armL) {
          m.armL.rotation.x = -sw;
          m.armR.rotation.x = sw - (e === P && swingT > 0 ? Math.sin(swingT * Math.PI) * 1.4 : 0) - atk;
        }
        m.head.rotation.x = (e.rotation.x * Math.PI) / 180;
        if (e === P && m.held) m.held.visible = heldPlane.visible;
        m.group.position.y -= e.isSneaking ? 0.12 : 0;
      } else if (m.kind === "quad") {
        m.legs.forEach((l, i) => (l.rotation.x = i % 3 === 0 ? sw : -sw));
      }
      // โดนตี = แดง · ล่องหน = จาง · ตาย = ล้มตะแคง
      const hurt = (e._hurt ?? 0) > 0;
      const inv = e.effects?.has?.("invisibility");
      const mats = m.kind === "actor" ? [...m.mats, ...[...m.attach.values()].flatMap((x) => x.actor?.materials ?? [])] : m.mats;
      for (const mat of mats) {
        if (mat.emissive) mat.emissive.set(hurt ? "#aa0000" : e._projectile ? mat.emissive : "#000000");
        mat.opacity = inv ? 0.18 : 1;
        if (m.kind === "actor") mat.transparent = !!inv || !!mat.userData.blend;
      }
      m.group.rotation.z = e._dead ? Math.min(Math.PI / 2, ((tick - e._deathTick + alpha) / 20) * Math.PI) : 0;
    }
    for (const [e, m] of meshes) {
      if (seen.has(e)) continue;
      scene.remove(m.group);
      meshes.delete(e);
      if (m.kind === "actor") { for (const a of m.attach.values()) a.actor?.dispose(); m.actor.dispose(); }
    }
  }

  function setBlock(loc, type) {
    const key = `${loc.x},${loc.y},${loc.z}`;
    const old = blocks.get(key);
    if (old) { scene.remove(old); blocks.delete(key); }
    const air = /(^|:)air$/.test(type);
    if (air && loc.y < GROUND) {                  // ขุดพื้น → หลุมดำ
      if (loc.y !== GROUND - 1) return;
      const hole = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ color: "#14100c" }));
      hole.rotation.x = -Math.PI / 2;
      hole.position.set(loc.x + 0.5, GROUND + 0.005, loc.z + 0.5);
      blocks.set(key, hole); scene.add(hole);
      return;
    }
    if (air || loc.y < GROUND) return;
    const hit = BLOCK_COLOR.find(([re]) => re.test(type));
    const fire = /fire/.test(type);
    const m = boxMesh(fire ? 0.8 : 1, fire ? 0.6 : 1, fire ? 0.8 : 1, hit ? hit[1] : hashColor(type), {
      opacity: hit ? hit[2] : 1, emissive: /lava|fire|magma|light/.test(type) ? (hit?.[1] ?? "#000") : "#000", depthWrite: !hit || hit[2] >= 1,
    });
    m.position.set(loc.x + 0.5, loc.y + (fire ? 0.3 : 0.5), loc.z + 0.5);
    blocks.set(key, m); scene.add(m);
  }

  function burstStyle(id) {
    const custom = pack.particles.get(id);
    if (custom) {
      const c = custom.color ? [custom.color] : [hashColor(id).getStyle()];
      return { c, life: Math.min(3, custom.life ?? 0.8), size: Math.min(1, custom.size ? custom.size * 2 : 0.14), n: Math.min(12, Math.max(1, custom.count ?? 2)), spread: Math.min(0.3, (custom.speed ?? 1) * 0.03) };
    }
    const low = id.toLowerCase();
    return PSTYLE.find(([re]) => re.test(low))?.[1] ?? { c: [hashColor(id).getStyle()], life: 0.8, size: 0.13 };
  }
  /** n = จำนวน (ตัวเลข) หรือ MolangVariableMap ของ spawnParticle */
  function particle(id, loc, n) {
    if (typeof n !== "number") {
      if (packParticles.emit(String(id), loc, n)) return;
      n = undefined;
    }
    const st = burstStyle(String(id));
    const count = n ?? st.n ?? 2;
    for (let i = 0; i < count; i++) {
      const sp = st.spread ?? 0.02;
      particles.add(loc.x + (Math.random() - 0.5) * 0.15, loc.y + (Math.random() - 0.5) * 0.15, loc.z + (Math.random() - 0.5) * 0.15,
        (Math.random() - 0.5) * sp, (st.up ?? 0) + (Math.random() - 0.5) * sp, (Math.random() - 0.5) * sp,
        PX(st.c[(Math.random() * st.c.length) | 0]), st.size ?? 0.13, (st.life ?? 0.8) * (0.7 + Math.random() * 0.6), st.grav ?? 0);
    }
  }

  function explosion(loc, r) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), new THREE.MeshBasicMaterial({ color: "#ffd08a", transparent: true, opacity: 0.8, depthWrite: false }));
    m.position.set(loc.x, loc.y, loc.z);
    scene.add(m);
    fx.push({ obj: m, t: 0, dur: 0.45, kind: "boom", r: Math.max(1, r) });
    particle("minecraft:huge_explosion_emitter", loc, Math.min(60, 10 + r * 8));
    shakeCam(Math.min(1.5, r * 0.25), 0.4);
  }
  function lightning(loc) {
    const m = boxMesh(0.25, 40, 0.25, "#e8f4ff", { emissive: "#bfe0ff" });
    m.position.set(loc.x, loc.y + 20, loc.z);
    scene.add(m);
    fx.push({ obj: m, t: 0, dur: 0.5, kind: "bolt" });
    shakeCam(0.4, 0.3);
  }
  function shakeCam(power, seconds) { shake = { until: performance.now() + seconds * 1000, power }; }

  function camOffsets() {
    if (performance.now() > shake.until) return [0, 0];
    const p = shake.power * 0.05;
    return [(Math.random() - 0.5) * p, (Math.random() - 0.5) * p];
  }

  function render(P, alpha, tick, dt, list, using) {
    heldUsing = !!using;
    curP = P; curTick = tick; curAlpha = alpha; curUsing = using ?? null;
    if (swingT > 0) swingT = Math.max(0, swingT - dt / 0.3);           // แกว่งมือ 6 tick แบบเกม (variable.attack_time 0 → 1)
    armHeight = Math.min(1, armHeight + dt * 6);
    syncEntities(list, alpha, P, tick, dt);
    updateFirstPerson(P, dt);
    const pr = P._prev ?? P.location, L = P.location;
    const eye = P.isSneaking ? 1.27 : 1.62;
    const pos = new THREE.Vector3(lerp(pr.x, L.x, alpha), lerp(pr.y, L.y, alpha) + (P._dead ? 0.3 : eye), lerp(pr.z, L.z, alpha));
    const yaw = (P.rotation.y * Math.PI) / 180, pitch = (P.rotation.x * Math.PI) / 180;
    const [sx, sy] = camOffsets();
    if (mode === 0) {
      camera.position.copy(pos);
      camera.rotation.set(-pitch + sy, Math.PI - yaw + sx, 0);
    } else {
      const dir = new THREE.Vector3(-Math.sin(yaw) * Math.cos(pitch), -Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
      const back = mode === 1 ? -4 : 4;
      camera.position.copy(pos).addScaledVector(dir, back);
      camera.position.y = Math.max(GROUND + 0.3, camera.position.y);
      camera.lookAt(pos);
    }
    heldGroup.visible = mode === 0 && heldPlane.visible;
    fpWrap.visible = mode === 0 && !P._dead;
    // แกว่งมือ / กดค้างใช้ (ไอคอนในมือที่ไม่มีแอตแทชเอเบิล)
    const s = Math.sin(swingT * Math.PI);
    const bob = Math.sin(performance.now() / 160) * (Math.hypot(L.x - pr.x, L.z - pr.z) > 0.01 ? 0.015 : 0);
    if (heldUsing) {
      heldGroup.position.set(0.28 + Math.sin(performance.now() / 40) * 0.006, -0.32, -0.62);
      heldGroup.rotation.set(0.2, -0.2, 0.5);
    } else {
      heldGroup.position.set(0.5 - s * 0.22, -0.4 + bob + s * 0.1, -0.95 + s * 0.2);
      heldGroup.rotation.set(-s * (swingKind === "attack" ? 1.2 : 0.4), -0.5, s * 0.6);
    }
    heldGroup.position.y -= (1 - armHeight) * 0.35;
    // ระเบิด / ฟ้าผ่า
    for (let i = fx.length - 1; i >= 0; i--) {
      const f = fx[i];
      f.t += dt;
      const k = f.t / f.dur;
      if (f.kind === "boom") { f.obj.scale.setScalar(f.r * (0.3 + k)); f.obj.material.opacity = 0.8 * (1 - k); }
      else f.obj.visible = Math.random() > 0.3;
      if (k >= 1) { scene.remove(f.obj); fx.splice(i, 1); }
    }
    const flash = fx.some((f) => f.kind === "bolt");
    scene.background.copy(SKY).lerp(new THREE.Color("#ffffff"), flash ? 0.5 : 0);
    particles.update(dt);
    packParticles.update(dt);
    renderer.render(scene, camera);
    if (mode === 0) {                                  // แขน/ของในมือ ทับบนสุด
      renderer.autoClear = false;
      renderer.clearDepth();
      renderer.render(fpScene, fpCam);
      renderer.autoClear = true;
    }
  }

  function resize() {
    const w = root.clientWidth, h = root.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / Math.max(1, h);
    camera.updateProjectionMatrix();
    fpCam.aspect = camera.aspect;
    fpCam.updateProjectionMatrix();
    particles.points.material.uniforms.scale.value = h * 0.9;
    packParticles.setScale(h * 0.9);
  }
  window.addEventListener("resize", resize);
  resize();

  /** ตำแหน่งในโลก → จุดบนจอ (ไว้วางป้ายชื่อ/ตัวเลขดาเมจ) */
  function project(p) {
    const v = new THREE.Vector3(p.x, p.y, p.z).project(camera);
    const behind = v.z > 1;
    return { x: (v.x * 0.5 + 0.5) * root.clientWidth, y: (-v.y * 0.5 + 0.5) * root.clientHeight, visible: !behind && Math.abs(v.x) < 1.2 && Math.abs(v.y) < 1.2 };
  }

  return {
    render, setHeld, setBlock, particle, explosion, lightning, project, canvas: renderer.domElement,
    burst: (id, loc, n) => particle(id, loc, n),
    swing(kind) { swingT = 1; swingKind = kind; },
    shake: shakeCam,
    /** Entity.playAnimation / /playanimation → true = เล่น · false = ไม่มีในแพ็ก · null = รอโมเดลโผล่ */
    animate(e, name, opts = {}) {
      const m = meshes.get(e);
      if (!m) { (e._animQueue ??= []).push([name, opts]); return null; }
      const ok = playOn(m, name, opts);
      if (e === curP && fp) fp.actor.playRuntime(name, opts);
      return ok;
    },
    /** ไว้ทดสอบ: ตัวแสดงของเอนทิตี้ (ผู้เล่น = มุมมองนอก · fp = มุมมองตา) */
    actorOf: (e) => meshes.get(e)?.actor ?? null,
    get firstPerson() { return fp; },
    records: meshes,
    _three: { THREE, scene, camera, renderer, fpScene, fpCam, rt },
    cycleMode() { mode = (mode + 1) % 3; return mode; },
    get mode() { return mode; },
    setFov(f) { camera.fov = f; camera.updateProjectionMatrix(); },
  };
}
