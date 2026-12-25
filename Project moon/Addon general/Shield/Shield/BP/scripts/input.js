import { world, system } from "@minecraft/server";
import { ITEM, BINDINGS } from "./config.js";
import { heldShield, dbg } from "./util.js";
import { useAegis } from "./aegis.js";
import { useSanctuary } from "./sanctuary.js";
import { useSoul } from "./soul.js";

// =====================================================================
//  ตัวจับปุ่มสกิลของโล่
//    skill1 = ย่อ + ตี        -> entityHitEntity / entityHitBlock
//    skill2 = ย่อ + กดใช้ค้าง -> itemStartUse
//    skill3 = ย่อ + กระโดด    -> เช็ก isSneaking + isJumping ทุก tick
//
//  ทำไมไม่ใช้ animation controller แบบแพ็ก Epic Fight:
//    วิธีนั้นต้องทับ entity minecraft:player ซึ่งในโฟลเดอร์ Addon general
//    มีแพ็กที่ทับอยู่แล้วหลายตัว (Clothes / Clothes-Ex / Wardrobe / _t0xbun / Epic Fight)
//    ทับกันได้แค่แพ็กเดียว แพ็กที่เหลือพังหมด -> แพ็กโล่เลยตรวจปุ่มเองด้วยสคริปต์ จะได้ไม่ชนกับใคร
//
//  ข้อต่างเดียว: "ย่อ + ตี" ต้องตีโดนมอนหรือโดนบล็อก — ฟันลมเปล่า ๆ ไม่นับ
//  (สคริปต์อ่านการเหวี่ยงแขนลอย ๆ เองไม่ได้ ต้องพึ่ง animation controller เท่านั้น)
//  ถ้าอยากได้ฟันลมด้วย ดูวิธีเปิดที่ BP/animation_controllers/mb_shield.ac.json
//  (ไฟล์นั้นยังอยู่ พร้อมใช้ แค่ยังไม่ถูกผูกกับ player เพราะจะไปชนแพ็กอื่น)
// =====================================================================

const SKILLS = {
  aegis: useAegis,
  sanctuary: useSanctuary,
  soul: useSoul,
};

// tag ที่ animation controller จะติดให้ ถ้าวันหลังเอาไปผูกกับ player.json
const TAGS = { skill1: "mbs_k1", skill2: "mbs_k2", skill3: "mbs_k3" };

// กันยิงซ้ำ เวลาปุ่มเดียวถูกจับได้สองทาง (tag + สคริปต์) หรือกดค้างแล้ว event ยิงรัว
const DEBOUNCE = 10; // tick
const lastFire = new Map(); // "playerId|slot" -> tick
const airborne = new Set(); // ผู้เล่นที่ isJumping อยู่ตอนนี้ (ใช้จับ "ขอบขาขึ้น")

export function inputForget(id) {
  airborne.delete(id);
  for (const k of [...lastFire.keys()]) if (k.startsWith(id + "|")) lastFire.delete(k);
}

function sneaking(p) { try { return !!p.isSneaking; } catch { return false; } }

function fire(p, slot) {
  const skill = BINDINGS[slot];
  const run = skill ? SKILLS[skill] : undefined;
  if (!run) return;

  const key = p.id + "|" + slot;
  const now = system.currentTick;
  if (now - (lastFire.get(key) ?? -100000) < DEBOUNCE) return;

  // ต้องถือโล่มือขวาเท่านั้น — ไม่งั้นถือดาบ+โล่มือซ้ายแล้วย่อตีมอนปกติจะยิงสกิลทิ้งทุกครั้ง
  const item = heldShield(p, true);
  if (!item) return;

  lastFire.set(key, now);
  try { run(p, item); }
  catch (e) { console.warn(`[Shield] สกิล ${skill} พัง: ${e}\n${e?.stack ?? ""}`); }
  dbg(`${p.name} -> ${slot} (${skill})`);
}

// ---- skill1: ย่อ + ตี ----
function onHit(attacker) {
  if (attacker?.typeId !== "minecraft:player") return;
  if (!sneaking(attacker)) return;
  fire(attacker, "skill1");
}
world.afterEvents.entityHitEntity.subscribe((ev) => onHit(ev.damagingEntity));
world.afterEvents.entityHitBlock.subscribe((ev) => onHit(ev.damagingEntity));

// ---- skill2: ย่อ + กดใช้ค้าง ----
// itemStartUse จะยิงก็ต่อเมื่อไอเทม "ใช้ได้" — คุมด้วย use_modifiers + food ใน items/mb_shield.json
world.afterEvents.itemStartUse.subscribe((ev) => {
  const p = ev.source;
  if (p?.typeId !== "minecraft:player") return;
  if (ev.itemStack?.typeId !== ITEM) return;
  if (!sneaking(p)) return;
  fire(p, "skill2");
});

// ---- skill3: ย่อ + กระโดด (+ อ่าน tag จาก animation controller ถ้ามี) ----
system.runInterval(() => {
  for (const p of world.getAllPlayers()) {
    // จับเฉพาะ "จังหวะที่เพิ่งเริ่มกระโดด" ไม่งั้นค้างอยู่กลางอากาศจะยิงรัว
    let jumping = false;
    try { jumping = !!p.isJumping; } catch {}
    if (jumping && !airborne.has(p.id)) {
      airborne.add(p.id);
      if (sneaking(p)) fire(p, "skill3");
    } else if (!jumping) {
      airborne.delete(p.id);
    }

    // เผื่อวันหลังเอา animation controller ไปผูกกับ player.json เอง
    for (const slot of Object.keys(TAGS)) {
      const tag = TAGS[slot];
      let has = false;
      try { has = p.hasTag(tag); } catch { continue; }
      if (!has) continue;
      try { p.removeTag(tag); } catch {}
      fire(p, slot);
    }
  }
}, 1);
