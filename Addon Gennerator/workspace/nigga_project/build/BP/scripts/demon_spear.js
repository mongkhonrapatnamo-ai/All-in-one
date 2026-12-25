/**
 * DEMON Spell — สกิล "Fear"
 * ---------------------------------------------------------
 * สเปคจากบรีฟ:
 *  - กดใช้ไอเทม (ขวาคลิก / ปุ่ม Use) เพื่อปล่อยสกิล, คูลดาวน์ 30 วิ
 *  - ตอนกดใช้: เอฟเฟกต์ "รวบรวมพลัง" ที่ตัวผู้ใช้ ~2 วิ
 *  - ผ่านไป ~2 วิ: ปล่อยเป็นออร่ารอบตัวผู้ใช้ (เล่นเสียง mb.demon_spell)
 *  - รัศมี 100 บล็อค: เป้าหมายในระยะติด Slowness II (10 วิ), Weakness (10 วิ), Nausea (2 วิ)
 *  - ผู้เล่นในระยะเห็นข้อความ "Fear" สีแดงกลางจอ ~3 วิ
 *  - ระหว่างร่ายพลัง (charge) ผู้ใช้จะขยับตัวแทบไม่ได้ (root) + หน้าจอสั่นเบาๆ
 *  - ตอนปล่อยพลัง (release) หน้าจอสั่นแรงๆ ทีเดียว
 *
 * DEMON Spear / DEMON Spell — บัพติดตัวเวลาถือ (เหมือนกันทั้งคู่)
 *  - ถือสปีเออร์ หรือ สเปลล์ อยู่ในมือไหนก็ได้ (ขวาหรือซ้าย/main hand หรือ off hand): Strength II, Regeneration I, Speed I, Resistance II
 *    (รีเฟรชอัตโนมัติทุกวินาทีที่ยังถืออยู่ ตัดทันทีเมื่อสลับไอเทมอื่น)
 *
 * พาร์ติเคิล (อยู่ใน RP/particles/):
 *      custom:layer_3                     -> วงพลังหมุนตอนร่าย (charge)
 *      custom:particle_effect             -> ลำแสงพุ่งขึ้นตอนเริ่มร่าย
 *      snowstorm:fireball_core_projectile -> คลื่นออร่าตอนปล่อย (release)
 *
 * เสียง (อยู่ใน RP/sounds/):
 *      mb.demon_spell -> เสียงตอนปล่อยพลัง (release)
 * ---------------------------------------------------------
 */

import { world, system, EquipmentSlot } from "@minecraft/server";

const ITEM_ID = "mb:demon_spell";
const SPEAR_ITEM_ID = "mb:demon_spear";

// --- ปรับค่าตรงนี้ได้ตามต้องการ ---
const COOLDOWN_TICKS = 3 * 20 * 60;     // คูลดาวน์ 30 วินาที
const CHARGE_TICKS = 20;            // เวลาร่ายพลัง (~2 วินาที) ก่อนจะปล่อยพลัง

// 👉 ระยะเวลาสกิลตอนปล่อยพลัง (วินาที) — ปรับตัวเลขนี้จุดเดียว
//    ทุกอย่างที่เกิดตอน "ปล่อยพลัง" (หน้าจอสั่น + พาร์ติเคิลต่อเนื่อง) จะยาวเท่ากับค่านี้โดยอัตโนมัติ
//    ถ้าเปลี่ยนไฟล์เสียง mb.demon_spell เป็นความยาวอื่น ให้แก้เลขตรงนี้ให้ตรงกับความยาวเสียงใหม่
const RELEASE_DURATION_SECONDS = 7.9; // ความยาวปัจจุบันของไฟล์เสียง demon_spell.ogg (วัดได้ ~7.89 วิ)

const CHARGE_PARTICLE_INTERVAL = 4; // สปอนวงพลังทุกๆกี่ tick ระหว่างร่าย
const EFFECT_RADIUS = 100;          // รัศมีที่มีผล (บล็อค)
const EFFECT_DURATION_TICKS = 200;  // ระยะเวลาบัพลบ Slowness/Weakness (10 วินาที)
const NAUSEA_DURATION_TICKS = 40;   // ระยะเวลา Nausea โดยเฉพาะ (2 วินาที)
const FEAR_TITLE_STAY_TICKS = 50;   // ข้อความ "Fear" ค้างจอ (รวม ~3 วินาที)

const CHARGE_ROOT_AMPLIFIER = 6;    // Slowness ระดับสูงมาก กันขยับตัวระหว่างร่าย (ไม่ทำให้ตายเพราะ slowness ไม่มีดาเมจ)
const CHARGE_SHAKE_INTENSITY = 0.15; // ความแรงจอสั่นตอนกำลังร่าย (0-1)
const RELEASE_SHAKE_INTENSITY = 0.8; // ความแรงจอสั่นตอนปล่อยพลัง (0-1)
const RELEASE_SOUND_ID = "mb.demon_spell"; // เสียงตอนปล่อยพลัง (custom sound)

// --- คำนวณอัตโนมัติจาก RELEASE_DURATION_SECONDS ด้านบน ไม่ต้องแก้ตรงนี้ ---
const RELEASE_DURATION_TICKS = Math.round(RELEASE_DURATION_SECONDS * 20); // ให้ particle + หน้าจอสั่นยาวเท่าเสียงตอนปล่อยพลังพอดี
const RELEASE_SHAKE_SECONDS = RELEASE_DURATION_TICKS / 20; // จอสั่นยาวเท่าเสียง แล้วหยุดพร้อมกับเสียงจบ
const RELEASE_PARTICLE_INTERVAL = 40; // สปอนพาร์ติเคิลซ้ำทุกๆกี่ tick ระหว่างปล่อยพลัง (2 วิ/ครั้ง ให้ต่อเนื่องจนเสียงจบ)

// --- บัพตอนถือสปีเออร์หรือสเปลล์อยู่ในมือ (เหมือนกันทั้งคู่) ---
const BUFF_HELD_ITEM_IDS = [SPEAR_ITEM_ID, ITEM_ID]; // ถืออันไหนในนี้ก็ได้บัพ
const SPEAR_BUFF_CHECK_TICKS = 20;   // เช็คทุกๆ 1 วินาทีว่ายังถืออยู่ไหม
const SPEAR_BUFF_DURATION_TICKS = 40; // ให้บัพนานกว่าช่วงเช็ค 1 รอบ กันบัพกระพริบ
const SPEAR_STRENGTH_AMPLIFIER = 1;    // Strength II
const SPEAR_REGENERATION_AMPLIFIER = 0; // Regeneration I
const SPEAR_SPEED_AMPLIFIER = 0;        // Speed I
const SPEAR_RESISTANCE_AMPLIFIER = 1;   // Resistance II

// ข้อความดีบั๊ก — พอทุกอย่างโอเคแล้วเปลี่ยนเป็น false ได้
const DEBUG = true;

const cooldowns = new Map();  // player.id -> tick ที่ใช้ล่าสุด
const lastTrigger = new Map(); // กันอีเวนต์ยิงซ้ำในการกดครั้งเดียว


/* =========================================================
 *  2) ดักการกดใช้ไอเทม
 *     itemUse   = กดใช้ตอนเล็งที่อากาศ
 *     itemUseOn = กดใช้ตอนเล็งอยู่บนบล็อค (ต้องมีคู่กัน ไม่งั้นบางมุมกดแล้วไม่ติด)
 * ========================================================= */
world.afterEvents.itemUse.subscribe((ev) => dispatch(ev.source, ev.itemStack?.typeId));
world.afterEvents.itemUseOn.subscribe((ev) => dispatch(ev.source, ev.itemStack?.typeId));

function dispatch(player, itemId) {
    if (!player || itemId !== ITEM_ID) return;

    // กันอีเวนต์ซ้ำจาก itemUse + itemUseOn ในการกดครั้งเดียว
    const now = system.currentTick;
    if (now - (lastTrigger.get(player.id) ?? -99) < 5) return;
    lastTrigger.set(player.id, now);

    // เช็คคูลดาวน์
    const last = cooldowns.get(player.id) ?? -99999;
    const diff = now - last;
    if (diff < COOLDOWN_TICKS) {
        const remain = ((COOLDOWN_TICKS - diff) / 20).toFixed(1);
        bar(player, `§c⏳ Demon Spell คูลดาวน์ ${remain}s`);
        return;
    }
    cooldowns.set(player.id, now);

    if (DEBUG) player.sendMessage("§5[Demon Spell] §dเริ่มร่ายพลัง §r§4§lหวาดกลัว...");

    castFearSkill(player);
}

/* =========================================================
 *  3) ลำดับการร่าย: รวบรวมพลัง -> ปล่อยออร่า -> ใส่ผลกับเป้าหมาย
 * ========================================================= */
function castFearSkill(caster) {
    const dimension = caster.dimension;

    bar(caster, "§5§lรวบรวมพลัง...");
    safePlaySound(dimension, "mob.evocation_illager.prepare_summon", above(caster.location, 1), 1, 0.8);
    safeSpawnParticle(dimension, "custom:particle_effect", above(caster.location, 1));

    // ล็อคตัวผู้ร่าย (ขยับแทบไม่ได้) ตลอดช่วงร่ายพลัง — คุมไม่ให้เดินหนี/โจมตีระหว่างชาร์จ
    try {
        caster.addEffect("slowness", CHARGE_TICKS + 5, { amplifier: CHARGE_ROOT_AMPLIFIER, showParticles: false });
    } catch (_) {}

    // หน้าจอสั่นเบาๆ ตลอดช่วงร่าย ให้ความรู้สึกกำลังรวบรวมพลัง
    safeCameraShake(caster, CHARGE_SHAKE_INTENSITY, CHARGE_TICKS / 20, "positional");

    let elapsed = 0;
    const chargeId = system.runInterval(() => {
        if (!isAlive(caster)) {
            system.clearRun(chargeId);
            return;
        }
        safeSpawnParticle(dimension, "custom:layer_3", above(caster.location, 1));
        elapsed += CHARGE_PARTICLE_INTERVAL;
        if (elapsed >= CHARGE_TICKS) system.clearRun(chargeId);
    }, CHARGE_PARTICLE_INTERVAL);

    system.runTimeout(() => {
        if (isAlive(caster)) releaseFearBurst(caster);
    }, CHARGE_TICKS);
}

function releaseFearBurst(caster) {
    const dimension = caster.dimension;
    const center = caster.location;

    bar(caster, "§5§lปลดปล่อยพลังแห่งความหวาดกลัว!");
    safePlaySound(dimension, RELEASE_SOUND_ID, above(center, 1), 1, 1);
    safeSpawnParticle(dimension, "snowstorm:fireball_core_projectile", above(center, 1));

    // ปลดล็อคตัวทันที (ไม่ต้องรอ slowness หมดเอง) + หน้าจอสั่นตลอดช่วงปล่อยพลัง (ยาวเท่าเสียง)
    try { caster.removeEffect("slowness"); } catch (_) {}
    safeCameraShake(caster, RELEASE_SHAKE_INTENSITY, RELEASE_SHAKE_SECONDS, "positional");

    // สปอนพาร์ติเคิลซ้ำต่อเนื่องตลอดช่วงปล่อยพลัง ให้เอฟเฟกต์ไม่ขาดจนกว่าเสียงจะจบพอดี
    let releaseElapsed = 0;
    const releaseParticleId = system.runInterval(() => {
        if (!isAlive(caster)) {
            system.clearRun(releaseParticleId);
            return;
        }
        releaseElapsed += RELEASE_PARTICLE_INTERVAL;
        if (releaseElapsed >= RELEASE_DURATION_TICKS) {
            system.clearRun(releaseParticleId);
            return;
        }
        safeSpawnParticle(dimension, "snowstorm:fireball_core_projectile", above(caster.location, 1));
    }, RELEASE_PARTICLE_INTERVAL);

    let hit = 0;
    try {
        for (const target of dimension.getEntities({ location: center, maxDistance: EFFECT_RADIUS })) {
            if (target.id === caster.id) continue; // ไม่โดนตัวเอง
            if (applyFearDebuffs(target)) hit++;
        }
    } catch (e) {
        console.warn(`[DemonSpell] getEntities failed: ${e}`);
    }

    if (DEBUG) caster.sendMessage(`§5[Demon Spell] §dปล่อยพลัง §r§4§lหวาดกลัว`);
}

function applyFearDebuffs(target) {
    try {
        target.addEffect("slowness", EFFECT_DURATION_TICKS, { amplifier: 1, showParticles: false });
        target.addEffect("weakness", EFFECT_DURATION_TICKS, { amplifier: 0, showParticles: false });
        target.addEffect("nausea", NAUSEA_DURATION_TICKS, { amplifier: 0, showParticles: false });

        // ข้อความ "Fear" สีแดง ~3 วิ (เฉพาะผู้เล่น)
        if (target.typeId === "minecraft:player") {
            target.onScreenDisplay.setTitle("§4§lหวาดกลัว", {
                fadeInDuration: 4,
                stayDuration: FEAR_TITLE_STAY_TICKS,
                fadeOutDuration: 6,
                subtitle: "",
            });
        }
        return true;
    } catch (_) {
        return false; // ไอเทมดรอป/ลูกธนู ฯลฯ ใส่เอฟเฟกต์ไม่ได้ ข้ามไป
    }
}

/* =========================================================
 *  4) บัพติดตัว — ถือ Demon Spear หรือ Demon Spell อยู่ในมือไหนก็ได้ (ขวาหรือซ้าย) ได้บัพทันที
 * ========================================================= */
system.runInterval(() => {
    for (const player of world.getPlayers()) {
        try {
            const equippable = player.getComponent("minecraft:equippable");
            const mainhand = equippable?.getEquipment(EquipmentSlot.Mainhand);
            const offhand = equippable?.getEquipment(EquipmentSlot.Offhand);
            const holdingBuffItem =
                (mainhand && BUFF_HELD_ITEM_IDS.includes(mainhand.typeId)) ||
                (offhand && BUFF_HELD_ITEM_IDS.includes(offhand.typeId));
            if (!holdingBuffItem) continue;

            player.addEffect("strength", SPEAR_BUFF_DURATION_TICKS, { amplifier: SPEAR_STRENGTH_AMPLIFIER, showParticles: false });
            player.addEffect("regeneration", SPEAR_BUFF_DURATION_TICKS, { amplifier: SPEAR_REGENERATION_AMPLIFIER, showParticles: false });
            player.addEffect("speed", SPEAR_BUFF_DURATION_TICKS, { amplifier: SPEAR_SPEED_AMPLIFIER, showParticles: false });
            player.addEffect("resistance", SPEAR_BUFF_DURATION_TICKS, { amplifier: SPEAR_RESISTANCE_AMPLIFIER, showParticles: false });
        } catch (e) {
            console.warn(`[DemonSpear] held-item buff failed for ${player?.name}: ${e}`);
        }
    }
}, SPEAR_BUFF_CHECK_TICKS);

/* ================= helpers ================= */

function bar(player, text) {
    try { player.onScreenDisplay.setActionBar(text); } catch (_) {}
}

function above(loc, y) {
    return { x: loc.x, y: loc.y + y, z: loc.z };
}

function isAlive(entity) {
    try {
        // API 1.x: isValid() เป็น method | API 2.x: เป็น property
        return typeof entity.isValid === "function" ? entity.isValid() : entity.isValid;
    } catch (_) {
        return false;
    }
}

function safeSpawnParticle(dimension, particleId, location) {
    try {
        dimension.spawnParticle(particleId, location);
    } catch (e) {
        console.warn(`[DemonSpell] spawnParticle "${particleId}" failed: ${e}`);
    }
}

function safePlaySound(dimension, soundId, location, volume, pitch) {
    try {
        dimension.playSound(soundId, location, { volume, pitch });
    } catch (e) {
        console.warn(`[DemonSpell] playSound "${soundId}" failed: ${e}`);
    }
}

function safeCameraShake(player, intensity, seconds, type) {
    try {
        const cmd = `camerashake add @s ${intensity} ${seconds} ${type}`;
        if (typeof player.runCommandAsync === "function") {
            player.runCommandAsync(cmd).catch(() => {});
        } else {
            player.runCommand(cmd);
        }
    } catch (e) {
        console.warn(`[DemonSpell] camerashake failed: ${e}`);
    }
}
