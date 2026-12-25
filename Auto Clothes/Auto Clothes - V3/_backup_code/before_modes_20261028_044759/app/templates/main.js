/**
 * main.js — สคริปต์ของแอดออน (โปรแกรม AddonWeb ก๊อปไฟล์นี้ใส่ให้อัตโนมัติ)
 * ห้ามแก้ไฟล์ใน output — ให้แก้ค่าใน <ชื่อ>.item.json แล้วกด build ใหม่
 *
 *  [1] ทุก 1 วินาที: ให้บัพกับคนที่ถือ/ใส่ไอเทม (effects_while_held / effects_while_worn)
 *  [2] ตอนตีโดน:      ดีบัพ / เผา / ดูดเลือด / ฟ้าผ่า / คำสั่ง  (on_hit)
 *  [3] ตอนโดนตี:      บัพตัวเอง / ดีบัพคนตี / คำสั่ง  (when_hurt)
 *  [4] โล่:           ย่อตัว/กดคลิกขวาค้าง = ยกโล่ กันการโจมตีจากด้านหน้า (block)
 * ทุกคำสั่งห่อด้วย try/catch — ถ้าอะไรผิด เกมจะไม่ค้าง แค่ข้ามไป
 */
import { world, system, EquipmentSlot } from "@minecraft/server";
import { ITEMS } from "./items_data.js";

const HAND_SLOTS = [EquipmentSlot.Mainhand, EquipmentSlot.Offhand];
const ARMOR_SLOTS = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet];

function tryRun(fn) {
  try {
    return fn();
  } catch (e) {
    return undefined;
  }
}

function itemIn(entity, slot) {
  return tryRun(() => entity.getComponent("minecraft:equippable").getEquipment(slot));
}

// ใส่บัพแบบต่อเวลา: ถ้ายังเหลือเวลาเยอะ ไม่ต้องใส่ซ้ำ (บัพฟื้นเลือดจะทำงานปกติ)
function keepEffects(entity, list) {
  for (const e of list) {
    const long = e.effect === "night_vision";             // night vision ต่ำกว่า 10 วิ จอจะกระพริบ
    const give = long ? 400 : 80;
    const refresh = long ? 220 : 40;
    const cur = tryRun(() => entity.getEffect(e.effect));
    if (cur && (cur.amplifier > e.amplifier || cur.duration > refresh)) continue;
    tryRun(() => entity.addEffect(e.effect, give, { amplifier: e.amplifier, showParticles: false }));
  }
}

function giveTimed(entity, list) {
  for (const e of list) {
    tryRun(() => entity.addEffect(e.effect, e.ticks, { amplifier: e.amplifier, showParticles: true }));
  }
}

function runAll(entity, commands) {
  for (const c of commands) tryRun(() => entity.runCommand(c));
}

function lucky(chance) {
  return chance >= 100 || Math.random() * 100 < chance;
}

// ── [1] บัพตอนถือ/ใส่ ─────────────────────────────────────────
system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    for (const slot of HAND_SLOTS) {
      const item = itemIn(player, slot);
      const cfg = item && ITEMS[item.typeId];
      if (!cfg || !cfg.held.length) continue;
      if (slot === EquipmentSlot.Offhand && !cfg.offhand) continue;
      keepEffects(player, cfg.held);
    }
    for (const slot of ARMOR_SLOTS) {
      const item = itemIn(player, slot);
      const cfg = item && ITEMS[item.typeId];
      if (cfg && cfg.worn.length) keepEffects(player, cfg.worn);
    }
  }
}, 20);

// ── [2] ตอนตีโดน ──────────────────────────────────────────────
world.afterEvents.entityHitEntity.subscribe((ev) => {
  const attacker = ev.damagingEntity;
  const target = ev.hitEntity;
  if (!attacker || !target) return;
  const item = itemIn(attacker, EquipmentSlot.Mainhand);
  const cfg = item && ITEMS[item.typeId];
  if (!cfg || !cfg.hit || !lucky(cfg.hit.chance)) return;
  const h = cfg.hit;
  giveTimed(target, h.effects);
  if (h.fire > 0) tryRun(() => target.setOnFire(h.fire, true));
  if (h.heal > 0) {
    tryRun(() => {
      const hp = attacker.getComponent("minecraft:health");
      hp.setCurrentValue(Math.min(hp.effectiveMax, hp.currentValue + h.heal));
    });
  }
  if (h.lightning) tryRun(() => target.dimension.spawnEntity("minecraft:lightning_bolt", target.location));
  runAll(attacker, h.commands);
  runAll(target, h.target_commands);
});

// ── [4] โล่ ───────────────────────────────────────────────────
// จำว่าใครกำลังกดคลิกขวาค้างกับโล่ของเรา (ถือมือหลัก)
const usingShield = new Map();
function onUseStart(ev) {
  const id = tryRun(() => ev.itemStack.typeId);
  const cfg = id && ITEMS[id];
  if (cfg && cfg.block) usingShield.set(ev.source.id, id);
}
function onUseEnd(ev) {
  tryRun(() => usingShield.delete(ev.source.id));
}
tryRun(() => world.afterEvents.itemStartUse.subscribe(onUseStart));
tryRun(() => world.afterEvents.itemStopUse.subscribe(onUseEnd));
tryRun(() => world.afterEvents.itemReleaseUse.subscribe(onUseEnd));
tryRun(() => world.afterEvents.itemCompleteUse.subscribe(onUseEnd));

/** โล่ที่ยกอยู่ตอนนี้ -> { slot, cfg } หรือ null */
function raisedShield(player) {
  for (const slot of HAND_SLOTS) {
    const item = itemIn(player, slot);
    const cfg = item && ITEMS[item.typeId];
    if (!cfg || !cfg.block) continue;
    if (slot === EquipmentSlot.Offhand && !cfg.offhand) continue;
    const b = cfg.block;
    const sneak = (b.when === "sneak" || b.when === "both") && tryRun(() => player.isSneaking);
    const use = (b.when === "use" || b.when === "both") && slot === EquipmentSlot.Mainhand &&
      usingShield.get(player.id) === item.typeId;
    if (sneak || use) return { slot, cfg };
  }
  return null;
}

/** ตัวที่ตีมาจากด้านหน้าไหม (ดูจากทิศที่ผู้เล่นหัน) */
function fromFront(player, source, cos) {
  const v = tryRun(() => player.getViewDirection());
  const p = player.location, s = tryRun(() => source.location);
  if (!v || !s) return false;
  let dx = s.x - p.x, dz = s.z - p.z;
  const dl = Math.hypot(dx, dz), vl = Math.hypot(v.x, v.z);
  if (dl < 0.01 || vl < 0.01) return true;          // อยู่ตรงตัวพอดี / มองตรงขึ้นลง -> นับว่ากันได้
  return (dx * v.x + dz * v.z) / (dl * vl) >= cos;
}

function afterBlock(player, attacker, slot, cfg) {
  const b = cfg.block;
  if (b.sound) tryRun(() => player.dimension.playSound("item.shield.block", player.location));
  if (b.push && attacker && attacker.id !== player.id) {
    tryRun(() => {
      const dx = attacker.location.x - player.location.x, dz = attacker.location.z - player.location.z;
      const l = Math.hypot(dx, dz) || 1;
      attacker.applyKnockback({ x: (dx / l) * 0.6, z: (dz / l) * 0.6 }, 0.25);
    });
  }
  if (b.cost > 0) {
    tryRun(() => {
      const eq = player.getComponent("minecraft:equippable");
      const item = eq.getEquipment(slot);
      const dur = item && item.getComponent("minecraft:durability");
      if (!dur) return;
      if (dur.damage + b.cost >= dur.maxDurability) {
        eq.setEquipment(slot, undefined);                  // โล่พัง
        player.dimension.playSound("random.break", player.location);
      } else {
        dur.damage += b.cost;
        eq.setEquipment(slot, item);
      }
    });
  }
}

// ดีบัก: พิมพ์ในเกม  /scriptevent aw:debug on  (ปิด: /scriptevent aw:debug off) -> บอกทุกครั้งที่โดนตีว่าโล่เห็นอะไร
let DEBUG = false;
function debugSay(player, text) {
  if (DEBUG) system.run(() => tryRun(() => player.sendMessage("§7[AutoClothes] " + text)));
}

const hurtBefore = tryRun(() => world.beforeEvents.entityHurt);   // มีตั้งแต่ @minecraft/server 2.6.0
if (hurtBefore) {
  hurtBefore.subscribe((ev) => {
    const player = ev.hurtEntity;
    if (!player || player.typeId !== "minecraft:player") return;
    const shield = raisedShield(player);
    if (!shield) {
      debugSay(player, `โดนตี ${ev.damage} แต่ไม่ได้ยกโล่ (sneak=${tryRun(() => player.isSneaking)})`);
      return;
    }
    const src = ev.damageSource;
    const projectile = tryRun(() => src.damagingProjectile);
    const attacker = tryRun(() => src.damagingEntity);
    const from = projectile || attacker;
    if (!from || !fromFront(player, from, shield.cfg.block.cos)) {      // ตกจากที่สูง/ไฟ/โดนข้างหลัง -> กันไม่ได้
      debugSay(player, `ยกโล่อยู่ แต่กันไม่ได้ (${from ? "มาจากด้านหลัง/ข้าง" : "ไม่มีตัวตี: " + tryRun(() => src.cause)})`);
      return;
    }
    debugSay(player, `กันได้! (${ev.damage} ดาเมจ)`);
    const pct = shield.cfg.block.percent;
    if (pct >= 100) ev.cancel = true;
    else ev.damage = ev.damage * (1 - pct / 100);
    system.run(() => afterBlock(player, attacker, shield.slot, shield.cfg));   // ตอนนี้แก้โลกไม่ได้ -> ทำเฟรมถัดไป
  });
}

tryRun(() => system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id !== "aw:debug") return;
  DEBUG = ev.message.trim() !== "off";
  const p = ev.sourceEntity;
  if (p) tryRun(() => p.sendMessage(`§7[AutoClothes] debug ${DEBUG ? "เปิด" : "ปิด"} · ระบบกันโล่: ${hurtBefore ? "พร้อม" : "ใช้ไม่ได้ (เกมเก่าเกินไป)"} · ไอเทมในสคริปต์ ${Object.keys(ITEMS).length} ชิ้น`));
}));

// ── [3] ตอนโดนตี (ใส่เกราะอยู่) ───────────────────────────────
world.afterEvents.entityHurt.subscribe((ev) => {
  const victim = ev.hurtEntity;
  if (!victim || victim.typeId !== "minecraft:player") return;
  const attacker = tryRun(() => ev.damageSource.damagingEntity);
  for (const slot of ARMOR_SLOTS) {
    const item = itemIn(victim, slot);
    const cfg = item && ITEMS[item.typeId];
    if (!cfg || !cfg.hurt || !lucky(cfg.hurt.chance)) continue;
    giveTimed(victim, cfg.hurt.self);
    if (attacker && attacker.id !== victim.id) giveTimed(attacker, cfg.hurt.attacker);
    runAll(victim, cfg.hurt.commands);
  }
});
