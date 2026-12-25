import { world, system } from "@minecraft/server";

import { characterOf } from "./skills";

/**
 * ระบบบิน - ยกมาจากแอดออน Equippable Wings ทั้งดุ้น แต่ตัดเรื่องปีก/ไอเทมออก
 * ตัวละครที่ตั้ง canFly ไว้ (ราเวลลา) บินได้เลยตั้งแต่ใส่โมเดล ไม่ต้องมีปีก ไม่มีโมเดลอะไรเพิ่ม
 *
 *   กระโดดสองครั้งรัว ๆ            = เริ่มบิน (โหมดร่อน)
 *   ย่อระหว่างร่อน                 = สลับเป็นโหมดลอยตัว
 *   โหมดลอยตัว: กดกระโดด = ลอยขึ้น / ย่อ = ลอยลง / ปล่อยมือ = ลอยนิ่ง
 *   โหมดลอยตัว: กระโดดสองครั้ง     = กลับไปโหมดร่อน
 *   โหมดลอยตัว: ย่อสองครั้ง        = ลงจอด
 *   แตะพื้น / ลงน้ำ                = ลงจอด
 */

const MAX_SPEED = 0.8;        // ความเร็วร่อนสูงสุด (บล็อกต่อ tick)
const MAX_FORCE = 0.15;       // เร่ง/เลี้ยวได้เร็วแค่ไหนต่อ tick
const HOVER_SPEED = 1.2;      // ตัวคูณความเร็วแนวราบตอนลอยตัว
const DOUBLE_TAP_JUMP = 12;   // กระโดดสองครั้งต้องห่างกันไม่เกินกี่ tick
const DOUBLE_TAP_SNEAK = 10;  // ย่อสองครั้ง (ตอนลอยตัว) ห่างกันไม่เกินกี่ tick
const SHOW_PARTICLES = false;

/** playerId -> สถานะการบิน */
const states = new Map();

function state(player) {
    let st = states.get(player.id);
    if (!st) {
        states.set(player.id, (st = {
            mode: "off",        // off | fly | hover
            vel: { x: 0, y: 0, z: 0 },
            hoverY: 0,
            kamikaze: 0,
            jumpTick: -99,
            hasJumped: false,
            sneakTick: -99,
            hasSneaked: false,
            lastFlap: 0,
            lastWind: 0,
            effectAt: {},       // id เอฟเฟกต์ -> tick ที่ใส่ล่าสุด
        }));
    }
    return st;
}

/* ------------------------------------------------------------------ */
/* เวกเตอร์                                                            */
/* ------------------------------------------------------------------ */

const len = (v) => Math.hypot(v.x, v.y, v.z);

function limit(v, max) {
    const l = len(v);
    if (l <= max || l === 0) return { ...v };
    const k = max / l;
    return { x: v.x * k, y: v.y * k, z: v.z * k };
}

function setMag(v, mag) {
    const l = len(v) || 1;
    return { x: (v.x / l) * mag, y: (v.y / l) * mag, z: (v.z / l) * mag };
}

/** map ค่าจากช่วงหนึ่งไปอีกช่วง - เหมือนของแอดออนต้นแบบ */
function map(value, inMin, inMax, outMin, outMax) {
    return outMin + ((value - inMin) * (outMax - outMin)) / (inMax - inMin);
}

/** ดันตัวผู้เล่น - รองรับทั้ง API เก่าและใหม่ */
let knockbackStyle = "new";   // ลองครั้งเดียวแล้วจำไว้ ไม่ต้อง try/catch ทุก tick

function push(player, x, z, horizontal, vertical) {
    if (![x, z, horizontal, vertical].every(Number.isFinite)) return;
    if (knockbackStyle === "new") {
        try {
            player.applyKnockback({ x: x * horizontal, z: z * horizontal }, vertical);
            return;
        } catch {
            knockbackStyle = "old";
        }
    }
    try {
        player.applyKnockback(x, z, horizontal, vertical);
    } catch { }
}

function inLiquid(player) {
    try {
        return !!player.dimension.getBlock(player.location)?.isLiquid;
    } catch {
        return false;
    }
}

function velocityOf(player) {
    try {
        return player.getVelocity();
    } catch {
        return { x: 0, y: 0, z: 0 };
    }
}

function rotationOf(player) {
    try {
        return player.getRotation();
    } catch {
        return { x: 0, y: 0 };
    }
}

function effect(player, id, ticks, amplifier = 0) {
    try {
        player.addEffect(id, ticks, { amplifier, showParticles: SHOW_PARTICLES });
    } catch { }
}

/**
 * เอฟเฟกต์ที่ต้องมีค้างไว้ - ต่ออายุใหม่เมื่อใกล้หมด ไม่ใช่ยิงซ้ำทุก tick
 * การสั่ง addEffect ซ้ำทุก tick ทำให้แพ็กเกตท่วมหนักมาก และกวนสคริปต์ของแอดออนอื่น
 */
function keepEffect(player, st, id, ticks, amplifier = 0, every = 10) {
    const last = st.effectAt[id] ?? -99;
    if (system.currentTick - last < every) return;
    st.effectAt[id] = system.currentTick;
    effect(player, id, ticks, amplifier);
}

/** เสียงกระพือปีก - เล่นตอนเงยหน้าขึ้น (ไต่ระดับ) */
function flapSound(player, st) {
    if (system.currentTick - st.lastFlap < 8) return;
    st.lastFlap = system.currentTick;
    try {
        player.dimension.playSound("mob.bat.takeoff", player.location, { volume: 0.25, pitch: 1.1 });
    } catch { }
}

/* ------------------------------------------------------------------ */
/* เริ่ม / เลิกบิน                                                      */
/* ------------------------------------------------------------------ */

function takeOff(player, st, mode = "fly") {
    st.mode = mode;
    st.hasJumped = false;
    st.hasSneaked = false;
    st.jumpTick = -99;
    st.sneakTick = -99;
    st.hoverY = 0;
    st.kamikaze = 0;
    st.vel = velocityOf(player);
    try {
        player.dimension.playSound("mob.bat.takeoff", player.location, { volume: 0.7, pitch: 0.8 });
        player.onScreenDisplay.setActionBar(
            mode === "fly"
                ? "§b§lกำลังร่อน §7§l| เล็งไปทางที่อยากไป · ย่อ = ลอยตัว"
                : "§b§lกำลังลอยตัว §7§l| กระโดด = ขึ้น · ย่อ = ลง · ย่อสองครั้ง = ลง"
        );
    } catch { }
}

/** ลงจอด - เรียกจากที่อื่นได้ด้วย (เช่นตอนถอดโมเดล) */
export function land(player) {
    const st = states.get(player.id);
    if (!st || st.mode === "off") return;
    st.mode = "off";
    st.vel = { x: 0, y: 0, z: 0 };
    st.hoverY = 0;
    st.kamikaze = 0;
    st.hasJumped = false;
    st.hasSneaked = false;
    effect(player, "slow_falling", 20, 10);   // กันตกตายเหมือนต้นฉบับ
    try {
        player.removeEffect("levitation");
    } catch { }
}

/** เปิด/ปิดการบินตรง ๆ - ใช้กับคำสั่ง !fly เผื่อดับเบิลกระโดดไม่ถนัด */
export function toggleFlight(player) {
    if (!player?.isValid) return;
    if (characterOf(player)?.canFly !== true) {
        try {
            player.onScreenDisplay.setActionBar("§4§lตัวละครนี้บินไม่ได้ §7ใส่โมเดลราเวลลาก่อน");
        } catch { }
        return;
    }
    const st = state(player);
    if (st.mode !== "off") {
        land(player);
        try {
            player.onScreenDisplay.setActionBar("§7§lเลิกบินแล้ว");
        } catch { }
    } else {
        takeOff(player, st);
    }
}

/* ------------------------------------------------------------------ */
/* โหมดร่อน                                                            */
/* ------------------------------------------------------------------ */

function flyTick(player, st) {
    if (system.currentTick - st.lastWind >= 190) {
        st.lastWind = system.currentTick;
        try {
            player.playSound("ambient.cave", { volume: 0.15, pitch: 1.6 });
        } catch { }
    }

    let speed = MAX_SPEED;
    if (player.isSprinting) speed *= 1.2;

    const target = setMag(player.getViewDirection(), speed);
    const vel = limit(st.vel, speed);
    const steering = limit({ x: target.x - vel.x, y: target.y - vel.y, z: target.z - vel.z }, MAX_FORCE);

    const mag = Math.hypot(vel.x, vel.z);
    let pitch = vel.y * 0.75;

    // ก้มหัวดิ่งลง = เร่งความเร็วเพิ่ม (kamikaze ของต้นฉบับ)
    const rot = rotationOf(player);
    if (rot.x > 45) st.kamikaze += map(rot.x - 45, 0, 45, 0, 0.01);
    else st.kamikaze *= 0.95;

    let amplifier = 0;
    if (vel.y > 0) amplifier = ~~(vel.y * (8 + (player.isSprinting ? 10 : 0))) + 1;
    else pitch = vel.y * 0.4;
    if (amplifier > 0) keepEffect(player, st, "hunger", 20, amplifier, 20);   // ไต่ขึ้นกินพลังงาน

    push(player, vel.x, vel.z, mag, pitch - st.kamikaze);

    if (player.isOnGround || inLiquid(player)) return land(player);
    if (player.isSneaking) return takeOff(player, st, "hover");

    st.vel = { x: vel.x + steering.x, y: vel.y + steering.y, z: vel.z + steering.z };

    if (rot.x < -2) flapSound(player, st);
}

/* ------------------------------------------------------------------ */
/* โหมดลอยตัว                                                          */
/* ------------------------------------------------------------------ */

function hoverTick(player, st) {
    const vel = velocityOf(player);
    let yy = st.hoverY || 0;
    let multiplier = 1;
    let amplifier = 1;

    if (player.isJumping) {
        // กระโดดสองครั้ง = กลับไปร่อน
        if (!st.hasJumped && system.currentTick - st.jumpTick < DOUBLE_TAP_JUMP) {
            return takeOff(player, st, "fly");
        }
        st.jumpTick = system.currentTick;
        st.hasJumped = true;
        st.hasSneaked = false;
        yy = Math.min(yy + 0.02, 0.2);
        amplifier = 4;
    } else if (player.isSneaking) {
        // ย่อสองครั้ง = ลงจอด
        if (!st.hasSneaked && system.currentTick - st.sneakTick < DOUBLE_TAP_SNEAK) {
            return land(player);
        }
        st.sneakTick = system.currentTick;
        st.hasSneaked = true;
        st.hasJumped = false;
        yy = Math.max(yy - 0.01, -0.1);
    } else {
        st.hasJumped = false;
        st.hasSneaked = false;
        yy *= 0.8;
        keepEffect(player, st, "levitation", 40, 0);   // ลอยนิ่งอยู่กับที่
    }

    if (player.isSprinting) {
        multiplier *= 1.3;
        amplifier *= 2;
    }
    if (amplifier > 0) keepEffect(player, st, "hunger", 20, amplifier, 20);

    let mag = Math.min(Math.hypot(vel.x, vel.z), 0.2158 * multiplier);
    if (mag < 0.01) mag = 0;

    push(player, vel.x, vel.z, mag * HOVER_SPEED * multiplier, yy);
    st.hoverY = yy;

    if ((player.isOnGround && velocityOf(player).y === 0) || inLiquid(player)) land(player);
}

/* ------------------------------------------------------------------ */
/* ลูปหลัก                                                            */
/*                                                                    */
/* การบินต้องคำนวณทุก tick ถึงจะลื่น แต่ "ใครบินได้บ้าง" ไม่จำเป็น  */
/* ต้องเช็คถี่ขนาดนั้น - สแกนทุกครึ่งวินาทีพอ ถ้าไม่มีใครบินได้ */
/* ก็จบตั้งแต่ต้น ไม่ไปกินเวลาของแอดออนอื่นที่ทำงานอยู่                */
/* ------------------------------------------------------------------ */

const SCAN_EVERY = 10;        // สแกนว่าใครบินได้ทุกกี่ tick

/** ผู้เล่นที่ใส่โมเดลที่บินได้อยู่ตอนนี้ */
let flyers = [];
let scanAt = -99;

function rescan() {
    scanAt = system.currentTick;
    flyers = [];
    const able = new Set();
    for (const player of world.getAllPlayers()) {
        if (!player?.isValid) continue;
        if (characterOf(player)?.canFly !== true) continue;
        flyers.push(player);
        able.add(player.id);
    }

    // ถอดโมเดลกลางอากาศ / ออกจากเกม -> เลิกบินให้เอง
    for (const [id, st] of states) {
        if (st.mode === "off" || able.has(id)) continue;
        const player = world.getAllPlayers().find((p) => p.id === id);
        if (player?.isValid) land(player);
        else st.mode = "off";
    }
}

system.runInterval(() => {
    if (system.currentTick - scanAt >= SCAN_EVERY) rescan();
    if (flyers.length === 0) return;   // ไม่มีใครบินได้ = จบตั้งแต่ต้น

    for (const player of flyers) {
        if (!player?.isValid) continue;
        const st = state(player);

        try {
            if (st.mode === "off") {
                // จับจังหวะกระโดดสองครั้ง - วิธีเดียวกับแอดออนต้นแบบ
                if (player.isJumping) {
                    if (!st.hasJumped && system.currentTick - st.jumpTick < DOUBLE_TAP_JUMP) {
                        // ย่อค้างไว้ตอนกดครั้งที่สอง = เข้าโหมดลอยตัวเลย
                        takeOff(player, st, player.isSneaking ? "hover" : "fly");
                    }
                    st.jumpTick = system.currentTick;
                    st.hasJumped = true;
                } else {
                    st.hasJumped = false;
                }
                continue;
            }

            keepEffect(player, st, "slow_falling", 40, 0);   // บินอยู่ก็ไม่ตกเจ็บ

            if (st.mode === "fly") flyTick(player, st);
            else hoverTick(player, st);
        } catch (err) {
            land(player);
            console.warn(`[Flight] ${err}`);
        }
    }
}, 1);

/* ล้างสถานะของคนที่ออกจากเกม */
world.afterEvents.playerLeave.subscribe((e) => {
    states.delete(e.playerId);
});
