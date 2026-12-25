import { world, system, EquipmentSlot, MolangVariableMap } from "@minecraft/server";

// ─────────────────────────────────────────────────────────────────────────────
// CONSTANTS
// ─────────────────────────────────────────────────────────────────────────────
const ITEM_ID = "mb:magic_bunny";

// Passive buffs while holding the item (amplifier = level - 1)
const PASSIVE_BUFFS = [
    { id: "speed",        amp: 1  },   // Speed II
    { id: "night_vision", amp: 0  },   // Night Vision I
];

const buffedPlayers = new Set(); // ติดตามว่าใครเคยได้รับ passive buff แล้ว

const SMOKE_SCALE = 1.4; // ขนาดควัน (smoke_wall/endrod_ground)

// ─────────────────────────────────────────────────────────────────────────────
// HELPERS
// ─────────────────────────────────────────────────────────────────────────────
function bar(player, text) {
    try { player.onScreenDisplay.setActionBar(text); } catch (_) {}
}

function getHeldItem(player) {
    try {
        return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
    } catch (_) { return undefined; }
}

// ─────────────────────────────────────────────────────────────────────────────
// SKILL — บัลลังก์แห่งวันพิพากษา (Throne of Final Judgment)  ★ ปรับค่าได้ที่นี่ ★
// ไอเทม mb:magic_bunny — กด Use เพื่อร่าย 3 วิ
// ─────────────────────────────────────────────────────────────────────────────
const SKILL_NAME          = "บัลลังก์แห่งวันพิพากษา";
const CAST_HOLD_TICKS     = 180;   // 9 วิ — ระยะเวลาล็อกตำแหน่งอัตโนมัติหลังกด Use (ขยับไม่ได้ระหว่างนี้) — วงเวทแต่ละวงห่างกัน 3 วิ (60/120/180 ticks)
const JUDGEMENT_DURATION  = 400;   // 20 วิ — วงเวท/particle ทำงานหลังร่ายเสร็จ (รวมกับ 9 วิร่าย = 29 วิ หายก่อนเพลงจบ ~2.36 วิ)
const JUDGEMENT_COOLDOWN  = 600;     // คูลดาวน์ 30 วิ — เริ่มนับหลังเพลงประกอบเล่นจบ (ไม่ใช่หลังวงเวทดับ)
const MUSIC_DURATION_TICKS = 627;  // 31.36 วิ — ความยาวเพลงประกอบ judgement_music.ogg (นับจากวินาทีที่กด Use)
const CANCEL_COOLDOWN_TICKS = 200; // 10 วิ — คูลดาวน์ถ้าเผลอสลับไอเทมออกระหว่างร่าย/วงเวททำงาน (สั้นกว่าคูลดาวน์ปกติ 30 วิ)
const JUDGEMENT_RADIUS    = 23;    // รัศมีสกิล (บล็อก)
const JUDGEMENT_DMG_TICK  = 10;    // ดาเมจทุก 10 tick = 0.5 วิ
const JUDGEMENT_DAMAGE    = 10;    // ดาเมจต่อครั้ง (5 หัวใจ)
const JUDGEMENT_HEAL_AMP  = 1;     // amplifier ของ regeneration ที่ผู้ร่ายได้รับตลอด 20 วิ
const EYE_HEIGHT          = 95;    // ความสูงดวงตาปีศาจเหนือจุดร่าย (บล็อก)
const BARRIER_HEIGHTS       = [0.2, 1.5, 3, 4.5]; // ไล่ความสูงให้กำแพงหนา ครอบคลุม ~5 บล็อก

// วงเวท/ดวงตา/กำแพง/ควัน/ฝน — ทุกตัวตั้ง active_time ของ particle เองให้ตรงกับ JUDGEMENT_DURATION (วินาที)
// ยิงจากสคริปต์แค่ครั้งเดียวตอนเปิดวง แล้วปล่อยให้ particle เกิดขึ้นเองต่อเนื่องจนครบสกิล ไม่ต้อง refresh ซ้ำอีก
// ★ ถ้าปรับ JUDGEMENT_DURATION ใหม่ ต้องไปแก้ active_time ในไฟล์ particle (rain/smoke_wall/eye/endrod_ground) กับ max_lifetime ของวงเวท (ring1/2/3) ให้ตรงกันด้วย ไม่งั้นจะโผล่/หายไม่ตรงจังหวะ

const magicBunnyCharge   = new Map(); // player.id -> { startTick, origin }
const magicBunnyActive   = new Map(); // player.id -> { zoneIntervalId }
const magicBunnyCooldown = new Map(); // player.id -> tick อ้างอิงคูลดาวน์

function isMagicBunnyOnCooldown(player) {
    const last = magicBunnyCooldown.get(player.id) ?? 0;
    return (system.currentTick - last) < JUDGEMENT_COOLDOWN;
}

function removeJudgementEffects(entity) {
    try { entity.removeEffect("slowness"); } catch (_) {}
    try { entity.removeEffect("weakness"); } catch (_) {}
}

function getSmokeMolang() {
    const molang = new MolangVariableMap();
    molang.setFloat("smoke_scale", SMOKE_SCALE);
    return molang;
}

// วงเวทแต่ละชั้นยิงแค่ครั้งเดียว (particle หมุนต่อเนื่องเองผ่าน rotation_rate ในไฟล์ particle อยู่แล้ว)
function spawnRing1(dim, origin) {
    try { dim.spawnParticle("mb:judgement_ring1", { x: origin.x, y: origin.y + 0.5, z: origin.z }); } catch (_) {}
}
function spawnRing2(dim, origin) {
    try { dim.spawnParticle("mb:judgement_ring2", { x: origin.x, y: origin.y + 0.25, z: origin.z }); } catch (_) {}
}
function spawnRing3(dim, origin) {
    try { dim.spawnParticle("mb:judgement_ring3", { x: origin.x, y: origin.y + 0.1, z: origin.z }); } catch (_) {}
}

function spawnImpactBurst(dim, player, origin) {
    // ตอนร่ายเสร็จ/วงเวทเปิด — เขย่าจอ + เสียงระเบิด + คลื่นกระแทกตบพื้นสีแดงดำ
    try { dim.spawnParticle("mb:judgement_impact_burst", { x: origin.x, y: origin.y + 0.1, z: origin.z }); } catch (_) {}
    try { dim.playSound("random.explode", origin, { volume: 1, pitch: 0.8 }); } catch (_) {}
    try { player.runCommand("camerashake add @s 0.7 0.6 positional"); } catch (_) {}
}

function spawnEyeVisual(dim, origin) {
    try { dim.spawnParticle("mb:judgement_eye", { x: origin.x, y: origin.y + EYE_HEIGHT, z: origin.z -35 }); } catch (_) {}
}

function spawnJudgementBarrier(dim, origin) {
    // กำแพงควัน mb:judgement_smoke_wall — emitter วงแหวนในตัว (disc รอบจุดร่าย) ยิงจากจุดศูนย์กลางครั้งเดียวต่อชั้นความสูง
    // ก็ครบทั้งวงพอดี ไม่ต้องวนจุดเองแบบเดิม — ขนาดควันคุมด้วย SMOKE_SCALE
    const molang = getSmokeMolang();
    for (const h of BARRIER_HEIGHTS) {
        try { dim.spawnParticle("mb:judgement_smoke_wall", { x: origin.x, y: origin.y  + h, z: origin.z }, molang); } catch (_) {}
    }
}

function spawnCircleSmoke(dim, origin) {
    // mb:judgement_endrod_ground พุ่งออกจากจุดศูนย์กลางจุดเดียว ยิงครั้งเดียว (active_time ในตัว particle คุม 20 วิเอง)
    const molang = getSmokeMolang();
    try { dim.spawnParticle("mb:judgement_endrod_ground", { x: origin.x, y: origin.y + 0.2, z: origin.z }, molang); } catch (_) {}
}

const PERSONAL_AURA_TICKS = 10; // รีเฟรชออร่ารอบตัวผู้ร่ายทุก 0.5 วิ (ต้องยิงซ้ำเพราะตำแหน่งขยับตามตัว ไม่ใช่จุดตายตัว)

function spawnPersonalAura(dim, loc) {
    // mb:judgement_aura2 — ควันเล็กๆ สุ่มวนรอบตัวผู้ร่ายตลอดเวลา (สไตล์เดียวกับ smoke_wall แต่ย่อส่วน)
    try { dim.spawnParticle("mb:judgement_aura2", { x: loc.x, y: loc.y, z: loc.z }); } catch (_) {}
}

// ฝนพิพากษาสีแดง — สุ่มตำแหน่งทั่ววง ตกจากด้านบนลงมาตลอดเวลา (แทนเข็ม/เศษดาว)
const RAIN_HEIGHT = 30;  // ความสูงจุดเกิดเหนือจุดร่าย (บล็อก)

function spawnJudgementRain(dim, origin) {
    // ฝนคลุมทั้งวง (รัศมี 20 ในตัว particle เอง) ยิงจากจุดศูนย์กลางจุดเดียวพอ
    try { dim.spawnParticle("mb:judgement_rain", { x: origin.x, y: origin.y + RAIN_HEIGHT, z: origin.z }); } catch (_) {}
}

function startJudgementZone(player, origin) {
    const dim = player.dimension;

    // ring1/ring2 ยิงไปแล้วระหว่างร่าย — ที่เหลือยิงครั้งเดียวตอนเปิดวง
    // particle ทุกตัวตั้ง active_time เท่ากับ JUDGEMENT_DURATION ในตัวเอง จึงอยู่ครบสกิลโดยไม่ต้องยิงซ้ำ
    spawnRing3(dim, origin);
    spawnImpactBurst(dim, player, origin); // ร่ายเสร็จ วงเวทเปิด — เขย่าจอ + ระเบิด + คลื่นกระแทก
    spawnEyeVisual(dim, origin);
    spawnJudgementBarrier(dim, origin);
    spawnCircleSmoke(dim, origin);
    spawnJudgementRain(dim, origin);
    spawnPersonalAura(dim, player.location); // ออร่ารอบตัวเกาะติดผู้ร่าย ต้องรีเฟรชในลูปด้านล่างตามตำแหน่งที่ขยับ

    // ผู้ร่ายไม่โดนดาเมจ/บัพลบเอง แต่ได้ฮีลตลอด 20 วิ ไม่ว่าจะอยู่จุดไหน
    try { player.addEffect("regeneration", JUDGEMENT_DURATION, { amplifier: JUDGEMENT_HEAL_AMP, showParticles: false }); } catch (_) {}

    // session เป็น object กลาง เก็บ insideSet/ticks ไว้ให้ cancelMagicBunny() เข้าถึงจากนอกลูปได้
    // (เผื่อผู้เล่นสลับไอเทมออกระหว่างวงเวททำงาน จะได้เคลียร์เอฟเฟกต์ของคนที่โดนอยู่ได้ถูกต้อง)
    const session = { insideSet: new Set(), ticks: 0 };

    const zoneId = system.runInterval(() => {
        session.ticks += 2;

        if (session.ticks > JUDGEMENT_DURATION) {
            try { dim.spawnParticle("mb:judgement_outro_smoke", { x: origin.x, y: origin.y + 0.2, z: origin.z }); } catch (_) {} // ควันสลายตัวพุ่งขึ้นฟ้าก่อนวงเวทดับ
            // คูลดาวน์ตั้งไว้ล่วงหน้าแล้วตอนกด Use (นับจากตอนเพลงจบ ไม่ใช่ตอนนี้)
            endJudgementZone(player);
            return;
        }

        // รีเฟรชออร่ารอบตัว — ยิงตามตำแหน่งปัจจุบันของผู้ร่าย (ขยับได้ ไม่ใช่จุดร่ายตายตัว)
        if (session.ticks % PERSONAL_AURA_TICKS < 2) {
            try { spawnPersonalAura(dim, player.location); } catch (_) {}
        }

        // ดาเมจ/บัพทุก 0.5 วิ — คำนวณผู้ที่อยู่ในรัศมีใหม่ทุกครั้ง (ออกจากวง = หยุดโดนทันที)
        if (session.ticks % JUDGEMENT_DMG_TICK < 2) {
            const nowInside = new Set();
            try {
                const entities = dim.getEntities({
                    location: origin,
                    maxDistance: JUDGEMENT_RADIUS,
                    excludeTypes: ["minecraft:item"],
                });
                for (const e of entities) {
                    try {
                        if (!e.isValid() || e.id === player.id) continue; // ผู้ร่ายไม่โดนเอง
                        nowInside.add(e.id);
                        e.applyDamage(JUDGEMENT_DAMAGE, { cause: "entityAttack" });
                        try { dim.spawnParticle("mb:judgement_hit_mark", e.getHeadLocation()); } catch (_) {} // รอยฟันสีแดงตรงหัวศัตรูทุกครั้งที่โดนดาเมจ
                        try { e.addEffect("slowness",   15, { amplifier: 1, showParticles: true }); } catch (_) {}
                        try { e.addEffect("weakness",   15, { amplifier: 1, showParticles: true }); } catch (_) {}
                    } catch (_) {}
                }
            } catch (_) {}

            // ใครออกจากวงไปแล้ว (เคยโดนรอบก่อนแต่รอบนี้ไม่อยู่ในรัศมี) → ลบเอฟเฟกต์ทันที
            for (const eid of session.insideSet) {
                if (!nowInside.has(eid)) {
                    const ent = world.getEntity(eid);
                    if (ent && ent.isValid()) removeJudgementEffects(ent);
                }
            }
            session.insideSet = nowInside;
        }
    }, 2);

    magicBunnyActive.set(player.id, { zoneIntervalId: zoneId, session });
}

// ปิดวงเวทตามปกติ (ครบเวลา) — ใช้ร่วมกับ cancelMagicBunny ตอนถูกยกเลิกกลางคัน
function endJudgementZone(player) {
    const state = magicBunnyActive.get(player.id);
    if (!state) return;
    try { system.clearRun(state.zoneIntervalId); } catch (_) {}
    magicBunnyActive.delete(player.id);
    for (const eid of state.session.insideSet) {
        const ent = world.getEntity(eid);
        if (ent && ent.isValid()) removeJudgementEffects(ent);
    }
}

// ป้องกันเผลอสลับไอเทมออกระหว่างร่าย/วงเวททำงาน — หยุดทุกอย่างทันที (รวมเสียง) + เตือน + คูลดาวน์สั้นลงเหลือ 10 วิ
function cancelMagicBunny(player, reasonText) {
    const wasCharging = magicBunnyCharge.has(player.id);
    const wasActive   = magicBunnyActive.has(player.id);
    if (!wasCharging && !wasActive) return;

    if (wasCharging) magicBunnyCharge.delete(player.id);
    if (wasActive) endJudgementZone(player);

    // หยุดเพลงประกอบที่เล่นค้างอยู่
    try { player.runCommand("stopsound @s mb.judgement_music"); } catch (_) {}

    // คูลดาวน์ใหม่ 10 วิจากตอนนี้ (แทนที่คูลดาวน์เดิมที่ตั้งไว้ล่วงหน้า)
    magicBunnyCooldown.set(player.id, system.currentTick + CANCEL_COOLDOWN_TICKS);

    try {
        player.onScreenDisplay.setTitle("§c✘ สกิลถูกยกเลิก", {
            subtitle: `§7${reasonText}`,
            fadeInDuration: 0,
            stayDuration: 40,   // 2 วิ (หน่วยเป็น tick)
            fadeOutDuration: 10, // 0.5 วิ
        });
    } catch (_) {}
}

// กด Use (คลิกขวา) เพื่อเริ่มลำดับการร่าย 3 วิ (ล็อกตำแหน่งอัตโนมัติจนครบเวลา)
// หมายเหตุ: Bedrock scripting API ไม่มี InputButton สำหรับปุ่ม Use/Attack (มีแค่ Jump/Sneak)
// จึงใช้การกดครั้งเดียวเพื่อ "เริ่ม" ลำดับการล็อก 3 วิแทนการอ่านค่าปุ่มค้างจริง ๆ
function handleMagicBunnyUse(player) {
    if (magicBunnyCharge.has(player.id)) return;   // กำลังร่ายอยู่แล้ว
    if (magicBunnyActive.has(player.id)) return;    // วงเวทกำลังทำงานอยู่
    if (isMagicBunnyOnCooldown(player)) return;     // ติดคูลดาวน์ (โชว์ผ่าน HUD อยู่แล้ว)

    const origin = { ...player.location };
    magicBunnyCharge.set(player.id, {
        startTick: system.currentTick,
        origin,
        ring1Spawned: false,
        ring2Spawned: false,
    });
    // เพลงประกอบสกิล — เล่นแบบ "ติดหู" ให้ทุกคนที่อยู่ในรัศมีสกิล ณ ตอนร่าย (player.playSound ไม่มีลดตามระยะห่างเหมือน dim.playSound)
    // เลยดังเท่ากันหมดไม่ว่าใครจะอยู่ตรงไหนในวง แทนที่จะเบาลงเมื่อห่างจากจุดร่าย
    try {
        const nearbyPlayers = player.dimension.getPlayers({ location: origin, maxDistance: JUDGEMENT_RADIUS });
        for (const p of nearbyPlayers) {
            try { p.playSound("mb.judgement_music", { volume: 100 }); } catch (_) {}
        }
    } catch (_) {}
    // คูลดาวน์เริ่มนับหลังเพลงจบ (ไม่ใช่หลังวงเวท/particle ดับ) — ตั้งไว้ล่วงหน้าตั้งแต่กด Use เลย
    // เพราะรู้อยู่แล้วว่าเพลงจะจบตอนไหน (นับจาก startTick + MUSIC_DURATION_TICKS)
    magicBunnyCooldown.set(player.id, system.currentTick + MUSIC_DURATION_TICKS);
    bar(player, "§5กำลังร่าย... §f0%");
}

function tickMagicBunny(player) {
    const charging = magicBunnyCharge.get(player.id);

    // ── กำลังร่ายอยู่: ล็อกตำแหน่งไว้ (กล้องหมุนได้ปกติ) + นับเวลา ──
    if (charging) {
        try { player.teleport(charging.origin, { dimension: player.dimension }); } catch (_) {}

        const elapsed = system.currentTick - charging.startTick;

        // ไล่ระดับวงเวทระหว่างร่าย 9 วิ — วงละห่างกัน 3 วิ — ยิงแค่ครั้งเดียวต่อชั้น (particle หมุนเองต่อเนื่องอยู่แล้ว)
        // วงแดง(ring1) โผล่วิ 3, วงทอง(ring2) โผล่วิ 6, วงม่วง(ring3) โผล่ตอนร่ายเสร็จวิ 9 พร้อมวงเวทเต็ม
        if (elapsed >= 60 && !charging.ring1Spawned) {
            charging.ring1Spawned = true;
            spawnRing1(player.dimension, charging.origin);
        }
        if (elapsed >= 120 && !charging.ring2Spawned) {
            charging.ring2Spawned = true;
            spawnRing2(player.dimension, charging.origin);
        }

        if (elapsed >= CAST_HOLD_TICKS) {
            magicBunnyCharge.delete(player.id);
            startJudgementZone(player, charging.origin);
            bar(player, `§5§l⚡ ${SKILL_NAME}`);
            return;
        }

        const pct = Math.floor((elapsed / CAST_HOLD_TICKS) * 100);
        bar(player, `§5กำลังร่าย... §f${pct}%`);
        return;
    }

    // ── กำลัง active อยู่ (วงเวททำงาน 20 วิ) ──
    const active = magicBunnyActive.get(player.id);
    if (active) {
        bar(player, `§5§l${SKILL_NAME} §d(active)`);
        return;
    }

    // ── ปกติ/คูลดาวน์ ──
    if (isMagicBunnyOnCooldown(player)) {
        const last   = magicBunnyCooldown.get(player.id) ?? 0;
        const remain = ((JUDGEMENT_COOLDOWN - (system.currentTick - last)) / 20).toFixed(1);
        bar(player, `§c⏳ คูลดาวน์ ${remain}s`);
        return;
    }

    bar(player, `§7[Use] §f${SKILL_NAME}`);
}

// ─────────────────────────────────────────────────────────────────────────────
// DISPATCH — กด Use เพื่อร่ายสกิล
// ─────────────────────────────────────────────────────────────────────────────
function dispatchMagicBunny(player) {
    if (!player) return;
    try { handleMagicBunnyUse(player); } catch (e) { bar(player, `§c✘ ใช้สกิลไม่ได้: ${e}`); }
}

world.afterEvents.itemUse.subscribe(ev => {
    if (ev.itemStack?.typeId === ITEM_ID) dispatchMagicBunny(ev.source);
});
world.afterEvents.itemUseOn.subscribe(ev => {
    if (ev.itemStack?.typeId === ITEM_ID) dispatchMagicBunny(ev.source);
});

// ─────────────────────────────────────────────────────────────────────────────
// TICK — Passive Buffs + Skill state
// ─────────────────────────────────────────────────────────────────────────────
system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        const item    = getHeldItem(player);
        const holding = item?.typeId === ITEM_ID;

        if (!holding) {
            // ลบ effect เฉพาะคนที่เคยได้รับ buff ไปแล้วเท่านั้น
            if (buffedPlayers.has(player.id)) {
                for (const buff of PASSIVE_BUFFS) {
                    try { player.removeEffect(buff.id); } catch (_) {}
                }
                buffedPlayers.delete(player.id);
            }
            // เผลอสลับไอเทมออกระหว่างร่าย/วงเวททำงาน → ยกเลิกทั้งหมดทันที (รวมเสียง) + เตือน + คูลดาวน์ 10 วิ
            cancelMagicBunny(player, "สลับไอเทมระหว่างใช้สกิล");
            continue;
        }

        // บัฟ passive — ต่ออายุทุก tick (effective infinite)
        for (const buff of PASSIVE_BUFFS) {
            try {
                player.addEffect(buff.id, 999999, { amplifier: buff.amp, showParticles: false });
            } catch (_) {}
        }
        buffedPlayers.add(player.id); // บันทึกว่าคนนี้ได้รับ buff แล้ว

        try { tickMagicBunny(player); } catch (_) {}
    }
}, 1);
