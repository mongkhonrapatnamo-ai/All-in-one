/**
 * DEMON Spell — สกิล "Fear" (หวาดกลัว)  (7 ต.ค. 2026)
 * ---------------------------------------------------------
 * ยกมาจากแอดออน "Demon Spear" (E:\Project moon\Addon general\Demon Spear\BP\scripts\demon_spear.js — อ่านอย่างเดียว)
 *   ผู้ใช้: "เอาแค่ demon_Spell พอนะ ไม่ต้องเอาอาวุธด้วยเพราะมันเป็นหอก เอาแค่ไอเท็ม demon_Spell พอ
 *            ใส่ใน epicfight เลย ทั้งไม่มีอนิเมชั่นกับมีอนิเมชั่น"
 *   ต่างจากต้นฉบับ:
 *     - ไม่มี mb:demon_spear (บัพตอนถือ = demon_spell อย่างเดียว)
 *     - แพ็กนี้ใช้ @minecraft/server 2.7.0: afterEvents.itemUseOn ถูกถอดใน 2.x (subscribe ตรง ๆ = สคริปต์ทั้งแพ็กพังตอนโหลด)
 *       -> ใช้ playerInteractWithBlock แทน (มีตัวไหนใช้ตัวนั้น)
 *     - particle เปลี่ยน id เป็น mb: (กันชนกับแอดออนอื่น) — ภาพเหมือนเดิมทุกอย่าง:
 *         custom:layer_3                     -> mb:demon_spell_charge  วงพลังหมุนตอนร่าย
 *         custom:particle_effect             -> mb:demon_spell_beam    ลำแสงพุ่งขึ้นตอนเริ่มร่าย
 *         snowstorm:fireball_core_projectile -> mb:demon_spell_burst   คลื่นออร่าตอนปล่อย
 *     - ค่าอื่นเหมือนต้นฉบับ (คูลดาวน์ / รัศมี 100 / ดีบัฟ / บัพตอนถือ / จอสั่น / ข้อความ)
 *
 *  - กดใช้ไอเทม (คลิกขวา) = ร่าย ~1 วิ (ล็อกตัว + จอสั่นเบา) -> ปล่อยออร่า (เสียง mb.demon_spell + จอสั่นแรงยาวเท่าเสียง)
 *  - รัศมี 100 บล็อก: Slowness II 10 วิ / Weakness 10 วิ / Nausea 2 วิ / ผู้เล่นเห็น "หวาดกลัว" สีแดงกลางจอ
 *  - ถือ demon_spell มือไหนก็ได้: Strength II, Regeneration I, Speed I, Resistance II (ไม่โชว์ฟองยา)
 * ---------------------------------------------------------
 */

import { world, system, EquipmentSlot } from "@minecraft/server";

const ITEM_ID = "mb:demon_spell";

// --- ค่าเดียวกับต้นฉบับ ---
const COOLDOWN_TICKS = 3 * 20 * 60;     // คูลดาวน์ (ต้นฉบับเขียนคอมเมนต์ว่า 30 วิ แต่ค่าจริง = 3 นาที — คงค่าจริงไว้)
const CHARGE_TICKS = 20;                // เวลาร่ายพลังก่อนปล่อย (1 วิ)
const RELEASE_DURATION_SECONDS = 7.9;   // ความยาวเสียง demon_spell.ogg (7.89 วิ) = จอสั่น + particle ต่อเนื่องยาวเท่านี้

const CHARGE_PARTICLE_INTERVAL = 4;
const EFFECT_RADIUS = 100;
const EFFECT_DURATION_TICKS = 200;      // Slowness/Weakness 10 วิ
const NAUSEA_DURATION_TICKS = 40;       // Nausea 2 วิ
const FEAR_TITLE_STAY_TICKS = 50;

const CHARGE_ROOT_AMPLIFIER = 6;
const CHARGE_SHAKE_INTENSITY = 0.15;
const RELEASE_SHAKE_INTENSITY = 0.8;
const RELEASE_SOUND_ID = "mb.demon_spell";

const PARTICLE_CHARGE = "mb:demon_spell_charge";
const PARTICLE_BEAM = "mb:demon_spell_beam";
const PARTICLE_BURST = "mb:demon_spell_burst";

const RELEASE_DURATION_TICKS = Math.round(RELEASE_DURATION_SECONDS * 20);
const RELEASE_SHAKE_SECONDS = RELEASE_DURATION_TICKS / 20;
const RELEASE_PARTICLE_INTERVAL = 40;

const BUFF_CHECK_TICKS = 20;
const BUFF_DURATION_TICKS = 40;
const STRENGTH_AMPLIFIER = 1;      // Strength II
const REGENERATION_AMPLIFIER = 0;  // Regeneration I
const SPEED_AMPLIFIER = 0;         // Speed I
const RESISTANCE_AMPLIFIER = 1;    // Resistance II

const DEBUG = true;                // ข้อความในแชทตอนร่าย/ปล่อย (เหมือนต้นฉบับ) — false = ปิด

const cooldowns = new Map();
const lastTrigger = new Map();

/* ===== ดักการกดใช้ไอเทม (อากาศ / บล็อก) ===== */
world.afterEvents.itemUse.subscribe((ev) => dispatch(ev.source, ev.itemStack?.typeId));
const onBlock = world.afterEvents.itemUseOn ?? world.afterEvents.playerInteractWithBlock;
onBlock?.subscribe((ev) => dispatch(ev.source ?? ev.player, ev.itemStack?.typeId));

function dispatch(player, itemId) {
    if (!player || itemId !== ITEM_ID) return;

    const now = system.currentTick;
    if (now - (lastTrigger.get(player.id) ?? -99) < 5) return;
    lastTrigger.set(player.id, now);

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

/* ===== รวบรวมพลัง -> ปล่อยออร่า -> ใส่ผลกับเป้าหมาย ===== */
function castFearSkill(caster) {
    const dimension = caster.dimension;

    bar(caster, "§5§lรวบรวมพลัง...");
    safePlaySound(dimension, "mob.evocation_illager.prepare_summon", above(caster.location, 1), 1, 0.8);
    safeSpawnParticle(dimension, PARTICLE_BEAM, above(caster.location, 1));

    try {
        caster.addEffect("slowness", CHARGE_TICKS + 5, { amplifier: CHARGE_ROOT_AMPLIFIER, showParticles: false });
    } catch (_) { }
    safeCameraShake(caster, CHARGE_SHAKE_INTENSITY, CHARGE_TICKS / 20, "positional");

    let elapsed = 0;
    const chargeId = system.runInterval(() => {
        if (!isAlive(caster)) {
            system.clearRun(chargeId);
            return;
        }
        safeSpawnParticle(dimension, PARTICLE_CHARGE, above(caster.location, 1));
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
    safeSpawnParticle(dimension, PARTICLE_BURST, above(center, 1));

    try { caster.removeEffect("slowness"); } catch (_) { }
    safeCameraShake(caster, RELEASE_SHAKE_INTENSITY, RELEASE_SHAKE_SECONDS, "positional");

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
        safeSpawnParticle(dimension, PARTICLE_BURST, above(caster.location, 1));
    }, RELEASE_PARTICLE_INTERVAL);

    try {
        for (const target of dimension.getEntities({ location: center, maxDistance: EFFECT_RADIUS })) {
            if (target.id === caster.id) continue;
            applyFearDebuffs(target);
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
        return false;   // ไอเทมดรอป/ลูกธนู ฯลฯ ใส่เอฟเฟกต์ไม่ได้
    }
}

/* ===== บัพตอนถือ demon_spell (มือไหนก็ได้) ===== */
system.runInterval(() => {
    for (const player of world.getPlayers()) {
        try {
            const equippable = player.getComponent("minecraft:equippable");
            const main = equippable?.getEquipment(EquipmentSlot.Mainhand);
            const off = equippable?.getEquipment(EquipmentSlot.Offhand);
            if (main?.typeId !== ITEM_ID && off?.typeId !== ITEM_ID) continue;
            player.addEffect("strength", BUFF_DURATION_TICKS, { amplifier: STRENGTH_AMPLIFIER, showParticles: false });
            player.addEffect("regeneration", BUFF_DURATION_TICKS, { amplifier: REGENERATION_AMPLIFIER, showParticles: false });
            player.addEffect("speed", BUFF_DURATION_TICKS, { amplifier: SPEED_AMPLIFIER, showParticles: false });
            player.addEffect("resistance", BUFF_DURATION_TICKS, { amplifier: RESISTANCE_AMPLIFIER, showParticles: false });
        } catch (e) {
            console.warn(`[DemonSpell] held-item buff failed for ${player?.name}: ${e}`);
        }
    }
}, BUFF_CHECK_TICKS);

/* ===== helpers ===== */
function bar(player, text) {
    try { player.onScreenDisplay.setActionBar(text); } catch (_) { }
}

function above(loc, y) {
    return { x: loc.x, y: loc.y + y, z: loc.z };
}

function isAlive(entity) {
    try {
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
            player.runCommandAsync(cmd).catch(() => { });
        } else {
            player.runCommand(cmd);
        }
    } catch (e) {
        console.warn(`[DemonSpell] camerashake failed: ${e}`);
    }
}
