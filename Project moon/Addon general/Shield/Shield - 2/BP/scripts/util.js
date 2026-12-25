import { world, system, EquipmentSlot } from "@minecraft/server";
import {
  ITEM, DAMAGE_MODE, ENEMY_FAMILIES, ENEMY_TYPES, EXCLUDE_TYPES,
  DEBUG, HOTBAR_COOLDOWN, CLEANSE,
} from "./config.js";

export function dbg(msg) { if (DEBUG) { try { world.sendMessage("§7[dbg] " + msg); } catch {} } }

// isValid เป็น method ในโมดูลเก่า และเป็น property ในโมดูลใหม่ — รองรับทั้งคู่
export function valid(e) {
  try {
    if (!e) return false;
    return typeof e.isValid === "function" ? e.isValid() : !!e.isValid;
  } catch { return false; }
}

export function isDead(p) {
  try {
    const h = p.getComponent("minecraft:health");
    return h ? h.currentValue <= 0 : false;
  } catch { return true; }
}

// ---- โล่ที่ถืออยู่ ----
// คืน ItemStack ของโล่ถ้าถืออยู่ ไม่งั้นคืน undefined
// mainhandOnly = true -> นับเฉพาะมือขวา (ปุ่มสกิลใช้แบบนี้ ดูคอมเมนต์ใน mb_shield.ac.json)
export function heldShield(p, mainhandOnly = false) {
  try {
    const eq = p.getComponent("minecraft:equippable");
    if (!eq) return undefined;
    const main = eq.getEquipment(EquipmentSlot.Mainhand);
    if (main?.typeId === ITEM) return main;
    if (mainhandOnly) return undefined;
    const off = eq.getEquipment(EquipmentSlot.Offhand);
    if (off?.typeId === ITEM) return off;
  } catch {}
  return undefined;
}

// ศัตรูในรัศมี (family ต้องมีครบทุกตัวที่ระบุ + ประเภทที่เพิ่มเอง)
export function queryEnemies(dim, loc, radius) {
  const out = new Map();
  const add = (list) => {
    for (const e of list) {
      if (e.typeId === "minecraft:player") continue;
      if (EXCLUDE_TYPES.includes(e.typeId)) continue;
      out.set(e.id, e);
    }
  };
  try { if (ENEMY_FAMILIES.length) add(dim.getEntities({ location: loc, maxDistance: radius, families: ENEMY_FAMILIES })); } catch {}
  for (const t of ENEMY_TYPES) {
    try { add(dim.getEntities({ location: loc, maxDistance: radius, type: t })); } catch {}
  }
  return [...out.values()];
}

export function fx(entity, id, seconds, amp, particles = false) {
  try { entity.addEffect(id, Math.max(1, Math.round(seconds * 20)), { amplifier: amp, showParticles: particles }); } catch {}
}

// list = [{id, level, particles?}] level 1 = amplifier 0
export function applyFx(entity, list, seconds) {
  for (const e of list) fx(entity, e.id, seconds, e.level - 1, !!e.particles);
}

// ล้างดีบัพทุกแบบตาม CLEANSE.effects (keep = effect ที่ไม่ล้าง เช่น slowness ข้อเสียของ Soul)
export function cleanse(p, keep = []) {
  if (!CLEANSE.enabled || !valid(p)) return;
  for (const id of CLEANSE.effects) {
    if (keep.includes(id)) continue;
    try { p.removeEffect(id); } catch {}
  }
}

export function dealDamage(target, amount, source) {
  if (!(amount > 0)) return;
  const tries = DAMAGE_MODE === "credit"
    ? [{ cause: "entityAttack", damagingEntity: source }, { cause: "void" }, null]
    : [{ cause: "void" }, null];
  for (const opt of tries) {
    try {
      if (opt) target.applyDamage(amount, opt); else target.applyDamage(amount);
      return;
    } catch {}
  }
}

// ผลักออกจากจุด origin
//  @minecraft/server 2.x = applyKnockback({x,z}, แรงแนวตั้ง)
//  แบบสี่ตัวแปรของ 1.x เก็บไว้เป็นตัวสำรอง เผื่อย้อนเวอร์ชัน
export function knockFrom(entity, origin, h, v) {
  let dx = entity.location.x - origin.x, dz = entity.location.z - origin.z;
  let len = Math.hypot(dx, dz);
  if (len < 0.01) { const a = Math.random() * Math.PI * 2; dx = Math.cos(a); dz = Math.sin(a); len = 1; }
  const nx = dx / len, nz = dz / len;
  try { entity.applyKnockback({ x: nx * h, z: nz * h }, v); return; } catch {}
  try { entity.applyKnockback(nx, nz, h, v); return; } catch {}
  try { entity.applyImpulse({ x: nx * h * 0.5, y: v, z: nz * h * 0.5 }); } catch {}
}

export function ring(dim, c, radius, particle, points = 24, y = 0.15) {
  try {
    for (let i = 0; i < points; i++) {
      const a = (i / points) * Math.PI * 2;
      dim.spawnParticle(particle, { x: c.x + Math.cos(a) * radius, y: c.y + y, z: c.z + Math.sin(a) * radius });
    }
  } catch {}
}

export function line(dim, a, b, particle, maxPoints = 12) {
  try {
    const dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z;
    const n = Math.max(2, Math.min(maxPoints, Math.ceil(Math.hypot(dx, dy, dz))));
    for (let i = 0; i <= n; i++) {
      const t = i / n;
      dim.spawnParticle(particle, { x: a.x + dx * t, y: a.y + 1 + dy * t, z: a.z + dz * t });
    }
  } catch {}
}

export function sfx(player, id) { try { player.playSound(id); } catch {} }

// ---- ข้อความบน action bar ----
// เก็บใส่คิวไว้ก่อน แล้วให้ hud.js เป็นคนวาด — ไม่งั้น HUD คูลดาวน์จะวาดทับทันที
const banner = new Map(); // playerId -> { text, until }

export function say(p, msg, seconds = 1.5) {
  try { banner.set(p.id, { text: msg, until: system.currentTick + Math.round(seconds * 20) }); } catch {}
}

export function takeBanner(p) {
  const b = banner.get(p.id);
  if (!b) return undefined;
  if (system.currentTick > b.until) { banner.delete(p.id); return undefined; }
  return b.text;
}

// ---- คูลดาวน์ (ตัวจริงอยู่ในสคริปต์ / แถบบน hotbar แสดงเป็นภาพถ้า HOTBAR_COOLDOWN = true) ----
const CATEGORY = { aegis: "mb_shield_aegis", sanctuary: "mb_shield_sanctuary", soul: "mb_shield_soul" };
const ready = new Map(); // key -> { end }

export function cdRemaining(p, key) {
  const s = ready.get(p.id + "|" + key);
  return s ? Math.max(0, s.end - system.currentTick) : 0;
}

function hotbar(p, key, item, first) {
  if (!HOTBAR_COOLDOWN) return;
  try {
    if (typeof p.startItemCooldown === "function") { p.startItemCooldown(CATEGORY[key], cdRemaining(p, key)); return; }
  } catch {}
  if (first) { try { item?.getComponent("minecraft:cooldown")?.startCooldown(p); } catch {} }
}

export function cdStart(p, key, sec, item) {
  ready.set(p.id + "|" + key, { end: system.currentTick + sec * 20 });
  hotbar(p, key, item, true);
}

export function notifyCooldown(p, name, ticks) { say(p, `§c${name} cooldown: ${Math.ceil(ticks / 20)}s`); }

export function forgetPlayer(id) {
  banner.delete(id);
  for (const k of [...ready.keys()]) if (k.startsWith(id + "|")) ready.delete(k);
}
