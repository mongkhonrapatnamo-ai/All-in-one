import { world, system, EquipmentSlot } from "@minecraft/server";
import { ITEM, GUARD, PARTICLE } from "./config.js";
import { heldShield, fx, valid, say, dbg } from "./util.js";

// =====================================================================
//  กางโล่ให้เหมือนโล่จริงของเกม
//
//  ท่ากาง : ย่อค้าง (GUARD.bySneak) หรือ คลิกขวาค้าง (GUARD.byUse)
//  กันจริง : world.beforeEvents.entityHurt -> cancel ดาเมจทิ้งได้ตรง ๆ
//            (แนวเดียวกับ scripts/shield_manager.js ของแพ็ก Bunny)
//
//  กฎที่ยกมาจากโล่ vanilla:
//    - กันเฉพาะดาเมจที่มาจากด้านหน้า
//    - กันได้เฉพาะบางประเภท (GUARD.blockable) — ตกที่สูง ไฟ หนาม ฟ้าผ่า sonicBoom ทะลุหมด
//    - มีช่วงยกโล่ 0.25 วิ ก่อนถึงจะกันได้
//    - กันแล้วไม่กระเด็น
//    - โดนขวาน (หรือ warden / vindicator / piglin brute) = โล่หลุด กางไม่ได้ชั่วคราว
//
//  ข้อสำคัญ: ใน before event ห้ามแตะโลก (เล่นเสียง / ปล่อยพาร์ติเคิล / แก้ของ)
//  ต้องโยนไปทำใน system.run() เสมอ ไม่งั้นสคริปต์จะพังทั้งก้อน
// =====================================================================

// playerId -> { since, brokenUntil }
//   since       = tick ที่เริ่มกางโล่ (0 = ไม่ได้กาง) ใช้คิด warmup
//   brokenUntil = tick ที่โล่กลับมาใช้ได้ หลังโดนทุบหลุด
const state = new Map();

// ผู้เล่นที่กำลังคลิกขวาค้างอยู่กับโล่
const usingShield = new Set();

export function guardForget(id) {
  state.delete(id);
  usingShield.delete(id);
}

export function isGuarding(p) {
  try { return guardActive(p); } catch { return false; }
}

// ---- จับ "คลิกขวาค้าง" ----
world.afterEvents.itemStartUse.subscribe((ev) => {
  if (ev.itemStack?.typeId !== ITEM) return;
  if (ev.source?.typeId !== "minecraft:player") return;
  usingShield.add(ev.source.id);
});
const stopUsing = (ev) => { if (ev.source?.id) usingShield.delete(ev.source.id); };
world.afterEvents.itemStopUse.subscribe(stopUsing);
world.afterEvents.itemReleaseUse.subscribe(stopUsing);
world.afterEvents.itemCompleteUse.subscribe(stopUsing);

// อยากกางโล่อยู่ไหม (ยังไม่สนว่ากางเสร็จหรือยัง)
function wantsGuard(p) {
  if (GUARD.bySneak) { try { if (p.isSneaking) return true; } catch {} }
  if (GUARD.byUse && usingShield.has(p.id)) return true;
  return false;
}

// ---------------------------------------------------------------------
//  เช็กสด ๆ ตอนโดนตี — อ่านค่าจากผู้เล่นได้ปกติใน before event (แค่ห้ามเขียน)
// ---------------------------------------------------------------------
function guardActive(p) {
  if (!GUARD.enabled) return false;

  const s = state.get(p.id);
  if (!s || !s.since) return false;

  const now = system.currentTick;
  if (now < s.brokenUntil) return false;                              // โล่หลุดอยู่
  if (now - s.since < Math.round(GUARD.warmupSec * 20)) return false; // ยังยกไม่ขึ้น

  if (!wantsGuard(p)) return false;
  return !!heldShield(p, GUARD.mainhandOnly);
}

// ศัตรูอยู่ "ด้านหน้า" เราไหม (เทียบทิศที่มองกับทิศที่ดาเมจมา ระนาบแนวนอน)
function facing(p, src) {
  const loc = src?.damagingProjectile?.location ?? src?.damagingEntity?.location;
  if (!loc) return false;

  const me = p.location;
  let dx = loc.x - me.x, dz = loc.z - me.z;
  const len = Math.hypot(dx, dz);
  if (len < 0.001) return true; // ทับตัวกันพอดี ถือว่าหน้า
  dx /= len; dz /= len;

  const v = p.getViewDirection();
  const vl = Math.hypot(v.x, v.z) || 1;
  return (v.x / vl) * dx + (v.z / vl) * dz >= GUARD.frontDot;
}

// คนตีถือขวาน / เป็นมอนในลิสต์ = ทุบโล่หลุด
function breaksGuard(src) {
  const b = GUARD.breaker;
  if (!b?.enabled) return false;
  const a = src?.damagingEntity;
  if (!a) return false;
  if (b.types.includes(a.typeId)) return true;
  if (!b.axe) return false;
  try {
    const item = a.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
    return !!item?.hasTag("minecraft:is_axe");
  } catch { return false; }
}

// ---------------------------------------------------------------------
//  ลูปจับสถานะกางโล่ (ไม่ได้ทำดาเมจอะไร แค่จับเวลา warmup)
// ---------------------------------------------------------------------
system.runInterval(() => {
  if (!GUARD.enabled) return;
  for (const p of world.getAllPlayers()) {
    if (!valid(p)) continue;

    // วางโล่ลง / สลับช่อง = ล้างสถานะกดค้างค้างคา กันสถานะค้างถาวร
    const holding = !!heldShield(p, GUARD.mainhandOnly);
    if (!holding) usingShield.delete(p.id);

    let s = state.get(p.id);
    if (!s) { s = { since: 0, brokenUntil: 0 }; state.set(p.id, s); }

    if (!holding || !wantsGuard(p)) { s.since = 0; continue; } // เลิกกาง = นับ warmup ใหม่รอบหน้า
    if (!s.since) s.since = system.currentTick;

    if (GUARD.slow > 0 && guardActive(p)) fx(p, "slowness", 0.3, GUARD.slow - 1, false);
  }
}, 2);

// ---------------------------------------------------------------------
//  กันดาเมจ
// ---------------------------------------------------------------------
world.beforeEvents.entityHurt.subscribe((ev) => {
  const p = ev.hurtEntity;
  if (p?.typeId !== "minecraft:player") return;

  const src = ev.damageSource;
  // โล่จริงกันได้แค่บางประเภท — นอกลิสต์ทะลุหมด
  if (!GUARD.blockable.includes(src?.cause)) return;
  // ไม่รู้ว่าดาเมจมาจากไหน = เล็งโล่ไปกันไม่ได้
  if (!src?.damagingEntity && !src?.damagingProjectile) return;

  if (!guardActive(p)) return;
  if (GUARD.frontOnly && !facing(p, src)) return;

  if (GUARD.reduction >= 1) ev.cancel = true;
  else ev.damage = Math.max(0, ev.damage * (1 - GUARD.reduction));

  const attacker = src.damagingEntity;
  const broke = breaksGuard(src);
  const s = state.get(p.id);

  // ทุกอย่างที่ "แตะโลก" ต้องรอออกจาก before event ก่อน
  system.run(() => {
    if (!valid(p)) return;

    try { p.playSound(GUARD.sound); } catch {}
    try {
      const l = p.location;
      p.dimension.spawnParticle(PARTICLE.guard, { x: l.x, y: l.y + 1.0, z: l.z });
    } catch {}
    if (GUARD.negateKnockback) { try { p.clearVelocity(); } catch {} }
    if (GUARD.extinguish) { try { p.extinguishFire(); } catch {} }

    if (GUARD.pushAttacker > 0 && attacker && valid(attacker) && attacker.id !== p.id) {
      pushBack(p, attacker, GUARD.pushAttacker);
    }

    if (broke && s) {
      s.brokenUntil = system.currentTick + Math.round(GUARD.breaker.downSec * 20);
      s.since = 0;
      try { p.dimension.playSound(GUARD.breaker.sound, p.location); } catch {}
      say(p, `§cโล่หลุด! §7${GUARD.breaker.downSec}s`, GUARD.breaker.downSec);
      dbg(`${p.name} โล่หลุด ${GUARD.breaker.downSec}s`);
    }
  });
});

// ผลักคนตีออกจากตัวเรา (2.x รับแค่แบบ VectorXZ + แรงแนวตั้ง)
function pushBack(p, attacker, force) {
  const me = p.location, a = attacker.location;
  let dx = a.x - me.x, dz = a.z - me.z;
  const len = Math.hypot(dx, dz);
  if (len < 0.01) return;
  try { attacker.applyKnockback({ x: (dx / len) * force, z: (dz / len) * force }, 0.15); } catch {}
}
