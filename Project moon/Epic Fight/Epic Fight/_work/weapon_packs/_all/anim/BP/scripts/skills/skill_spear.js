import { world, system, EquipmentSlot } from "@minecraft/server";
import { defineSkill, stillCasting } from "../core";
import { V, fx, sfx, enemiesAround, hit, pushOut, shake, mv, stopwatch, waitUntil, wait, detach, reachUntilBlock } from "../util";

/**
 * Dark Spear (mb:dark_spear) — 30 ก.ย. 2026
 * ตัวเลขจาก "E:\Project moon\Epic Fight\Epic Fight\skill + prompt" (ดาบ.docx / แบบสกิล 1 / แบบสกิล 2 / แบบสกิลอันติ)
 *
 *   ถือ: ดาเมจตีปกติ ~10 (BP/items/dark_spear.json) + บัพตลอดเวลาที่ถือ resistance 1 / speed 1 / jump_boost 1 ไม่ถือ = หยุด
 *   สกิล 1 คลื่นอเวจี     Sneak + Click  คลื่นม่วงดำ 3 ลูก ไกล 22 (เดิม 12) กว้าง 9 สูง 10  ดาเมจ 40 ครั้งเดียว (12 ต.ค. เดิม 20)  CD 3
 *   สกิล 2 ตาข่ายเงาดาบ   Sneak + Hold   รอยดาบรอบตัว กว้าง 10 สูง 5  ดาเมจ 10 x 5 รอบ            CD 10
 *   อัลติ  อสนีอเวจี      Sneak + Jump   สายฟ้าม่วงดำพุ่งไปข้างหน้า 30 (ชนบล็อกหยุด / เดิม 10) สูง 10  ดาเมจ 100 ครั้งเดียว  CD 30
 *                                        (2 ต.ค.) + ก่อนปล่อย สายฟ้าผ่าลงตัว ดาเมจรอบตัว 15 x 2 + slowness
 *
 * (2 ต.ค.) ท่าสกิลหอกของตัวเองแล้ว: Skill-Spear-1/2 = ท่าต้นแบบ (tools/spear_skill_proto.py) / Skill-Spear-3 = ท่าของผู้ใช้
 *   เวลาทุกตัวใน CFG = วินาทีในคลิป Skill-Spear-N — แก้ท่าแล้วจังหวะเปลี่ยน ต้องแก้ตรงนี้ตาม
 * particle: shadow:void_* / shadow:lattice_* / shadow:bolt_* (มาจาก zip ในโจทย์ อ่าน variable.dir_x/y/z เป็นทิศ)
 * เสียง:   mb.ds.wave / mb.ds.slash  (RP/sounds/sound_definitions.json)
 *          (2 ต.ค.) สกิล 3 = ไฟล์ผู้ใช้ทั้งท่า เล่นจาก mb_fx (fx_skill_12 วิ 0) ไม่ใช่สคริปต์ / ตีธรรมดา 3 ไม้ = mb_fx (evo1 / evo2 / thrust3)
 */
const CFG = {
    s1: {
        cooldown: 3,
        animLen: 2.1,       // ความยาวคลิป Skill-Spear-1 (2 ต.ค. ท่าต้นแบบ tools/spear_skill_proto.py: ฟันกวาดขวา->ซ้าย)
        soundAt: 1.0,       // เสียงคลื่น — (2 ต.ค.) ผู้ใช้: "สกิล 1 ให้เล่นตอนวิที่ 1" = พร้อมคลื่น (เดิม 0.8)
        at: 1.0,            // ปล่อยคลื่น = หอกกวาดผ่านตรงหน้าพอดี
        damage: 40,         // (12 ต.ค.) ผู้ใช้: "ปรับดาเมจหอกม่วง สกิลหนึ่ง 20 เป็น 40" / เดิม "ดาเมจประมาณ 20 สร้างดาเมจทีเดียว"
        range: 22,          // เดิม "ไปข้างหน้า 12 บล็อค" -> (1 ต.ค.) ผู้ใช้ขอไกลอีก 10
        width: 9,           // เดิม 7 / (2 ต.ค.) คลื่น 3 ลูกหันหน้าไปข้างหน้า กว้างลูกละ 4.4 (size 2.2) ห่าง 2.6 -> ภาพกว้าง ~9.6 = ดาเมจกว้างเท่าที่เห็น
        height: 10,         // "สูงประมาณ 10 บล็อค"
        // หน้าคลื่น = ฟิสิกส์ของ shadow:void_wave จริง (ต้องตรงกับไฟล์ particle) ดาเมจจะได้โดนตอนภาพคลื่นถึงตัวพอดี
        //   ออกตัวห่าง 0.9 / ความเร็ว 27.1 / linear_drag 0.5 / อายุ 1.0 วิ -> วิ่งได้ ~22 บล็อก
        startAt: 0.9,
        speed: 27.1,
        drag: 0.5,
        lead: 0.5,          // (2 ต.ค.) คลื่นเป็นแผ่นหันหน้าไปข้างหน้าแล้ว (direction_z) ไม่มีความยาวตามทาง — เผื่อแค่ตัวม็อบ
        travelSec: 1.0,     // = max_lifetime ของ void_wave
        trail: { at: 0.4, dist: 11 },   // ฝุ่น/ประกายชุด 2 ตอนคลื่นถึงกลางทาง (ชุดแรกพุ่งได้แค่ ~11 บล็อก)
        // (2 ต.ค.) ผู้ใช้: "คลื่นไม่อยู่ตรงกลาง เพิ่มเป็น 3 คลื่น ตอนแรกมี 2" — เดิม 5 เลนเป็นแผ่นตั้งเรียงตามทาง (direction_x)
        //   มองจากหลังเห็นแค่แผ่นริมซ้ายขวา -> ตอนนี้ 3 เลน ซ้าย/กลาง/ขวา หันหน้าไปทางที่วิ่ง (void_wave direction_z)
        lanes: 3,
        laneGap: 2.6,
    },
    s2: {
        cooldown: 10,
        animLen: 3.0,       // ความยาวคลิป Skill-Spear-2 — (2 ต.ค. ดึก) ผู้ใช้ทำท่าเอง: ตัวหาย (PRoot scale 0) 0.03-3.0
                            //   ท่าจบ/ปลดล็อกที่ 3.0 (ตาข่ายฟันครบ 5 รอบก่อนนั้น)
        fxAt: 0.3,          // ปล่อยตาข่ายรอยดาบ = ฟันแรก particle อยู่ได้ ~3 วิ
        beats: [0.3, 0.8, 1.3, 1.8, 2.3],   // ดาเมจ + เสียงฟัน "ซ้ำหลายรอบ" ห่าง 10 tick (ถี่กว่านี้เกมกลืนดาเมจ)
        damage: 10,         // "ดาเมจประมาณ 10 สร้างดาเมจ 5 รอบ"
        radius: 20,         // (7 ต.ค.) ผู้ใช้: "สกิลสองระยะ 20 บล็อก" (เดิม 5 = "กว้างประมาณ 10 บล็อค") — ภาพตาข่ายขยายตาม tools/scale_spear2_fx.py
        height: 5,          // "สูงประมาณ 5 บล็อค"
    },
    s3: {
        cooldown: 30,
        animLen: 4.3,       // ความยาวคลิป Skill-Spear-3 ของผู้ใช้ (2 ต.ค.): 0.6-1.6 ชูหอกชี้ฟ้า / 1.8 ย่อง้าง / 2.0-4.0 ค้างท่าแทง
        sparkAt: [0.2, 0.4],    // ประกายสายฟ้ารอบตัวตอนง้าง
        // ผู้ใช้: "วิที่ 0.6-1.4 ให้ particle สายฟ้าพุ่งลงใส่ตัว แล้วโดนดาเมจรอบตัวด้วย แล้วก็ติดสโลเล็กน้อย"
        strikeAt: [0.6, 0.8, 1.0, 1.2, 1.4],  // สายฟ้าผ่าลงตัว (shadow:bolt_strike)
        auraAt: [0.6, 1.1],     // ดาเมจรอบตัว — ห่างกัน >= 10 tick ไม่งั้นเกมกลืนครั้งที่สอง
        auraDamage: 15,
        auraRadius: 4,
        auraHeight: 4,
        slow: { amplifier: 1, seconds: 2 },   // "สโลเล็กน้อย" = slowness II 2 วิ
        // ผู้ใช้: "วิที่ 2 ถึง 4 จะปล่อยพลังสกิลที่ทำ แล้วก็จบ"
        at: 2.0,            // ปล่อยลำสายฟ้า = ท่าแทงสุดทาง
        pulseAt: [2.45, 2.9, 3.35], // ลำสายฟ้าซ้ำระหว่างค้างท่าแทง (ลำละ ~1.3 วิ -> ต่อกันถึง ~4.0)
        beamUntil: 4.0,     // ใครเข้าลำสายฟ้าก่อน 4.0 โดน (ครั้งเดียวต่อตัว)
        damage: 100,        // "ดาเมจประมาณ 100 สร้างดาเมจทีเดียว"
        // (2 ต.ค.) ผู้ใช้: "ลำแสงให้ใหญ่กว่านี้ / ไกลขึ้น 20 บล็อก หรือถ้าโดนบล็อกก็หยุด ผ่านหญ้าได้"
        range: 30,          // ไกลสุด (เดิม 10 + 20) — ชนบล็อกตันก่อนก็หยุดตรงนั้น (ลำแสง + ดาเมจ)
        clearAt: [1, 2],    // ความสูงจากเท้าที่ลำต้องโล่ง (ระดับอก / ระดับลำแสง) — หญ้า ดอกไม้ บล็อกไม่ตัน ทะลุได้
        thick: 2.5,         // ตัวคูณความหนาลำ (bolt_beam / bolt_lance_glow) 1 = ขนาดเดิม — (2 ต.ค.) ผู้ใช้ขอ 2.5 เท่า
                            //   ควันรอบลำ (bolt_core) ไม่ขยายตาม + จำนวนเหลือครึ่ง ("ลดควันรอบ ๆ ลงครึ่งนึง")
        halfWidth: 3,       // ลำสายฟ้า + วงรอบ ๆ กว้างราว 6 บล็อก
        height: 10,         // "สูงประมาณ 10 บล็อค"
        travelSec: 0.45,    // หน้าลำวิ่งถึงปลายใน 0.45 วิเสมอ (particle คูณความเร็วตามระยะ — tools/patch_bolt_reach.py)
        // (2 ต.ค.) ผู้ใช้: วงบนฟ้าตอนชาร์จ "ใหญ่ประมาณ 10-15 บล็อค วงแนวนอนสามวงไล่เล็กมา ตอนสายฟ้าลงมาที่ตัว"
        //   [สูงจากเท้า, ครึ่งความกว้าง (size = ครึ่ง), องศาหมุน/วิ] — วงใหญ่สุดบนสุด เล็กลงเข้าหาตัว (เป็นกรวยรับสายฟ้า)
        skyRings: [[16, 7.5, 35], [13.5, 6.25, -35], [11, 5, 35]],
        skyRingAt: 0.6,     // = สายฟ้าลูกแรก
        skyRingLife: 1.0,   // อยู่ถึง ~1.6 (จบท่าชูหอก)
        // "ตอนปล่อยพลัง วงแนวตั้ง 3 อัน ห่าง 1.5 บล็อค จากใหญ่ไปเล็ก จากตัวออกไป อยู่ตรงลำแสง" — ออกทุกครั้งที่ยิงลำ (2.0 + pulseAt)
        burstRings: [[1.5, 3.5], [3.0, 2.75], [4.5, 2.0]],   // [ห่างตัว, ครึ่งความกว้าง] (กว้างจริง 7 / 5.5 / 4)
        beamY: 2,           // ความสูงแกนลำแสง (offset y ของ bolt_beam)
    },
};

/** อยู่ใน "เลน" ข้างหน้าไหม: ระยะหน้า 0..fwd / ข้างละ halfW / สูงจากเท้า -1.5..height */
function inLane(origin, dir, loc, fwd, halfW, height) {
    const rx = loc.x - origin.x, rz = loc.z - origin.z, ry = loc.y - origin.y;
    const f = rx * dir.x + rz * dir.z;
    const s = rx * dir.z - rz * dir.x;
    return f >= -0.5 && f <= fwd && Math.abs(s) <= halfW && ry >= -1.5 && ry <= height;
}

/**
 * หน้าคลื่นอยู่ห่างจุดปล่อยกี่บล็อก ตอนวินาทีที่ t หลังปล่อย
 *   มี c.speed = ตามฟิสิกส์ particle (ช้าลงตาม linear_drag) + ขอบหน้าภาพคลื่น c.lead
 *   ไม่มี      = วิ่งเส้นตรงถึง c.range ใน c.travelSec
 */
function waveFront(c, t) {
    if (!c.speed) return c.range * Math.min(1, t / c.travelSec);
    const center = c.startAt + (c.speed * (1 - Math.exp(-c.drag * t))) / c.drag;
    return Math.min(center, c.range) + c.lead;
}

/**
 * ดาเมจวิ่งตามหน้าคลื่น: ทุก 2 tick ขยายระยะหน้าออกไป -> ใครอยู่ในเลนโดนครั้งเดียว
 * (ให้โดนตอนเห็นคลื่นถึงตัวจริง ๆ ไม่ใช่โดนทั้งแถบทันทีที่กด)
 * holdSec > 0 = วิ่งสุดแล้วเลนยังทำงานต่ออีก holdSec วิ (ลำสายฟ้าค้าง: ใครเดินเข้ามาทีหลังก็โดน ครั้งเดียวต่อตัว)
 */
async function sweepLane(player, origin, dir, c, halfW, onHit, holdSec = 0) {
    const dim = player.dimension;
    const already = new Set();
    const steps = Math.max(1, Math.round((c.travelSec * 20) / 2));
    // รัศมีค้นหาต้องคลุมมุมไกลสุดของเลน (หน้าสุด + ข้าง + สูง) ไม่งั้นตัวที่อยู่สูง/ปลายเลนหลุด
    const radius = Math.hypot(waveFront(c, c.travelSec), halfW, c.height) + 1;
    const check = (front) => {
        for (const e of enemiesAround(dim, origin, radius, player.id)) {
            if (already.has(e.id)) continue;
            if (!inLane(origin, dir, e.location, front, halfW, c.height)) continue;
            already.add(e.id);
            onHit(e);
        }
    };
    for (let i = 0; i <= steps; i++) {
        if (!player.isValid) return;
        check(waveFront(c, (c.travelSec * i) / steps));
        await wait(2 / 20);
    }
    const until = system.currentTick + Math.round(holdSec * 20);
    while (system.currentTick < until) {
        if (!player.isValid) return;
        check(waveFront(c, c.travelSec));
        await wait(2 / 20);
    }
}

// ============ สกิล 1: คลื่นอเวจี (ย่อ + ตี) ============
//  ไทม์ไลน์ (คลิป Skill-Spear-1 2.1): 1.0 เสียง + ปล่อยคลื่น 3 ลูก (ซ้าย/กลาง/ขวา) + ฝุ่น/ประกาย -> 1.4 ฝุ่นชุด 2 กลางทาง
//                                     -> ดาเมจตามหน้าคลื่นถึง 22 บล็อก (1.0..2.0) -> ค้างท่าจน 2.1
defineSkill("spear1", {
    name: "คลื่นอเวจี",
    variant: 10,
    cooldown: CFG.s1.cooldown,
    lock: true,
    async run(player) {
        const dim = player.dimension;
        const c = CFG.s1;
        const T = stopwatch();

        await waitUntil(T, c.soundAt);
        if (!stillCasting(player, "spear1")) return;
        sfx(dim, "mb.ds.wave", player.location, { volume: 1 });

        await waitUntil(T, c.at);
        if (!stillCasting(player, "spear1")) return;
        const dir = V.flat(player.getViewDirection());
        const origin = player.location;
        // คลื่น 3 ลูกเรียงหน้ากระดาน: ส่ง lane 1..3 ให้ทีละ emitter = ครบ 3 เลนแน่นอน (lane 2 = ตรงกลาง / ไม่ส่ง lane = สุ่มเลนซ้ำกันได้)
        for (let lane = 1; lane <= c.lanes; lane++) {
            fx(dim, "shadow:void_wave", origin, mv({ dir_x: dir.x, dir_y: 0, dir_z: dir.z, lane, spacing: c.laneGap }));
        }
        const dv = mv({ dir_x: dir.x, dir_y: 0, dir_z: dir.z });
        fx(dim, "shadow:void_dust", origin, dv);
        fx(dim, "shadow:void_sparks", origin, dv);
        shake(player, 0.25, 0.35);
        detach(async () => {
            await waitUntil(T, c.at + c.trail.at);
            if (!player.isValid) return;
            const mid = V.add(origin, V.mul(dir, c.trail.dist));
            fx(dim, "shadow:void_dust", mid, dv);
            fx(dim, "shadow:void_sparks", mid, dv);
        });

        await sweepLane(player, origin, dir, c, c.width / 2, (e) => {
            hit(player, e, c.damage);
            pushOut(e, origin, 0.5, 0.2);
        });

        await waitUntil(T, c.animLen);
    },
});

// ============ สกิล 2: ตาข่ายเงาดาบ (ย่อ + กดค้าง) ============
//  ไทม์ไลน์ (คลิป Skill-Spear-2 2.0): 0.3 ตาข่ายรอยดาบรอบตัว + ฟันครั้งแรก -> 0.8 / 1.3 ฟัน -> 1.8 ฟัน
//                                    -> 2.3 ฟัน -> 3.0 ท่าจบ ตัวกลับมา ปลดล็อก (ท่าผู้ใช้: ตัวหาย 0.03-3.0) — ดาเมจ 10 + เสียงทุกครั้ง
//  ตาข่ายอยู่กับที่ (particle ไม่ตามตัว) -> ดาเมจนับจากจุดที่ปล่อย ไม่ตามตัวผู้เล่น
defineSkill("spear2", {
    name: "ตาข่ายเงาดาบ",
    variant: 11,
    cooldown: CFG.s2.cooldown,
    lock: true,
    async run(player) {
        const dim = player.dimension;
        const c = CFG.s2;
        const T = stopwatch();

        await waitUntil(T, c.fxAt);
        if (!stillCasting(player, "spear2")) return;
        const center = player.location;
        for (const id of ["shadow:lattice_ring", "shadow:lattice_slash", "shadow:lattice_ink"]) {
            fx(dim, id, center);
        }

        // ฟันครบ 5 รอบแม้ท่าจบไปแล้ว (detach = ไม่ค้างท่า/ไม่ล็อกเดินต่อ)
        detach(async () => {
            for (const beat of c.beats) {
                await waitUntil(T, beat);
                if (!player.isValid) return;
                sfx(dim, "mb.ds.slash", center, { volume: 0.9, pitch: 0.9 + Math.random() * 0.2 });
                if (T() <= c.animLen) shake(player, 0.08, 0.15);
                for (const e of enemiesAround(dim, center, c.radius + 0.5, player.id)) {
                    const dy = e.location.y - center.y;
                    if (dy < -1.5 || dy > c.height) continue;
                    if (Math.hypot(e.location.x - center.x, e.location.z - center.z) > c.radius) continue;
                    hit(player, e, c.damage);
                }
            }
        });

        await waitUntil(T, c.animLen);
    },
});

/**
 * วงแหวน (bolt_rings_texture) — ปล่อยคู่หันหน้าสลับกัน (flip ±1) กันกรณีเกมไม่วาดด้านหลังของแผ่น
 *   ถ้าเกมวาดสองด้านอยู่แล้ว สองแผ่นทับที่เดียวกันเป๊ะ (alpha test) หน้าตาไม่ต่าง
 */
function ringPair(dim, id, loc, vars) {
    for (const flip of [1, -1]) fx(dim, id, loc, mv({ ...vars, flip }));
}

/** ตอนชาร์จ: วงแนวนอน 3 วงบนฟ้า ใหญ่บน -> เล็กลงเข้าหาตัว (หน้าวงหันลงหาผู้เล่น) */
function skyRings(dim, l, c) {
    for (const [h, rs, spin] of c.skyRings) {
        ringPair(dim, "mb:spear_s3_sky_ring", { x: l.x, y: l.y + h, z: l.z }, { rs, spin, life: c.skyRingLife });
    }
}

/** ตอนปล่อยพลัง: วงแนวตั้ง 3 วงตามลำแสง ห่าง 1.5 จากใหญ่ไปเล็ก + เส้นพลังรอบลำ (mb:spear_thrust_lines-s3 ของผู้ใช้) */
function burst(dim, origin, dir, reach, c) {
    for (const [d, rs] of c.burstRings) {
        if (d > reach) break;                                   // ลำชนกำแพงก่อน = ไม่วางวงทะลุกำแพง
        const p = { x: origin.x + dir.x * d, y: origin.y + c.beamY, z: origin.z + dir.z * d };
        ringPair(dim, "mb:spear_s3_burst_ring", p, { dir_x: dir.x, dir_z: dir.z, rs });
    }
    fx(dim, "mb:spear_thrust_lines-s3", { x: origin.x, y: origin.y + c.beamY, z: origin.z },
        mv({ dir_x: dir.x, dir_y: 0, dir_z: dir.z, len: reach }));
}

// ============ อัลติ: อสนีอเวจี (ย่อ + กระโดด) ============
//  ไทม์ไลน์ (คลิป Skill-Spear-3 4.3 ของผู้ใช้):
//    0.2 / 0.4 ประกายรอบตัว (ง้าง)
//    0.6-1.4  ชูหอกชี้ฟ้า: ลำแสงสายฟ้าแนวตั้งผ่าลงใส่ตัว 5 ครั้ง (shadow:bolt_strike) + ดาเมจรอบตัว 0.6 / 1.1 (15 + slowness II 2 วิ)
//             + 0.6 วงแนวนอน 3 วงบนฟ้า (สูง 16/13.5/11 กว้าง 15/12.5/10) หมุนสลับทาง อยู่ถึง ~1.6
//    2.0 + ทุกครั้งที่ยิงลำซ้ำ: วงแนวตั้ง 3 วงตามลำ (ห่าง 1.5/3/4.5 กว้าง 7/5.5/4) + เส้นพลังรอบลำ (mb:spear_thrust_lines-s3)
//    2.0      แทงสุดทาง: ลำสายฟ้า (หนา x1.7) + แกนแสงต่อเนื่องถึง 3.9 พุ่งไป 30 บล็อก หรือหยุดที่บล็อกตันก้อนแรก
//             (หญ้า/ดอกไม้ทะลุ) — ดาเมจ 100 ตามหน้าลำ เลนยาวเท่าลำจริง
//    2.45 / 2.9 / 3.35 ลำสายฟ้าซ้ำ (bolt_beam อย่างเดียว) — ใครเข้าลำก่อน 4.0 โดน 100 (ครั้งเดียวต่อตัว) -> คืนท่าจน 4.3
//  ขอบเขตล็อกตั้งแต่ตอนปล่อย (2.0) = เล็งไว้ตรงไหน ลำสายฟ้าไปตรงนั้น
defineSkill("spear3", {
    name: "อัลติ — อสนีอเวจี",
    variant: 12,
    cooldown: CFG.s3.cooldown,
    lock: true,
    async run(player) {
        const dim = player.dimension;
        const c = CFG.s3;
        const T = stopwatch();

        // dir ขึ้นฟ้า -> particle bolt_* ไม่มีทิศแนวราบ = อยู่ตรงตัวผู้เล่น (flash ยกสูง 1.3 / rings 2 / arcs เป็นเสา)
        const up = mv({ dir_x: 0, dir_y: 1, dir_z: 0 });
        for (const t of c.sparkAt) {
            await waitUntil(T, t);
            if (!stillCasting(player, "spear3")) return;
            fx(dim, "shadow:bolt_flash", player.location, up);
            shake(player, 0.1, 0.2);
        }

        // ---- 0.6-1.4 สายฟ้าผ่าลงใส่ตัว + ดาเมจรอบตัว + สโล ----
        const events = [...c.strikeAt.map((t) => [t, "strike"]), ...c.auraAt.map((t) => [t, "aura"])]
            .sort((a, b) => a[0] - b[0]);
        let skyDone = false;
        for (const [t, kind] of events) {
            await waitUntil(T, t);
            if (!stillCasting(player, "spear3")) return;
            const l = player.location;
            if (!skyDone && T() >= c.skyRingAt - 0.01) {
                skyDone = true;
                skyRings(dim, l, c);
            }
            if (kind === "strike") {
                // ลำแสงแนวตั้งผ่าลงตัว (เยื้องนิดหน่อยทุกครั้ง ไม่ให้ทุกสายลงจุดเดียวเป๊ะ)
                // (2 ต.ค.) ไม่ใส่ bolt_flash / bolt_rings / bolt_arcs ตรงตัวแล้ว — ผู้ใช้: "ดูไม่ใช่ลำแสง เหมือนก้อน"
                const at = { x: l.x + (Math.random() - 0.5) * 0.6, y: l.y, z: l.z + (Math.random() - 0.5) * 0.6 };
                fx(dim, "shadow:bolt_strike", at);
                // (2 ต.ค. ค่ำ) ไม่มีเสียงฟ้าผ่า vanilla แล้ว — เสียงสกิล 3 ไฟล์ใหม่ของผู้ใช้ทำครบทั้งท่า (ชาร์จ 0.2-1.9) เล่นจาก mb_fx วิ 0
                shake(player, 0.15, 0.2);
                continue;
            }
            for (const e of enemiesAround(dim, l, c.auraRadius + 0.5, player.id)) {
                const dy = e.location.y - l.y;
                if (dy < -1.5 || dy > c.auraHeight) continue;
                if (Math.hypot(e.location.x - l.x, e.location.z - l.z) > c.auraRadius) continue;
                hit(player, e, c.auraDamage);
                try {
                    e.addEffect("slowness", Math.round(c.slow.seconds * 20), { amplifier: c.slow.amplifier, showParticles: true });
                } catch { }
            }
        }

        // ---- 2.0 ปล่อยพลัง: ลำสายฟ้าไปข้างหน้า แล้วซ้ำจนถึง 4.0 ----
        await waitUntil(T, c.at);
        if (!stillCasting(player, "spear3")) return;
        const dir = V.flat(player.getViewDirection());
        const origin = player.location;
        // ระยะจริง: ไปได้สุด c.range หรือหยุดที่บล็อกตันก้อนแรก (หญ้า/ดอกไม้ทะลุ) — ส่งให้ particle ทุกตัวยาวเท่ากัน
        //   (len ต้อง > 0.01 ไม่งั้น particle ใช้ค่าเดิม 10 แล้วลำทะลุกำแพงที่อยู่ชิดตัว)
        const reach = Math.max(0.5, reachUntilBlock(dim, origin, dir, c.range, c.clearAt));
        const dv = mv({ dir_x: dir.x, dir_y: 0, dir_z: dir.z, len: reach, thick: c.thick });
        for (const id of ["shadow:bolt_flash", "shadow:bolt_beam", "shadow:bolt_core", "shadow:bolt_arcs", "shadow:bolt_rings",
            "shadow:bolt_lance_glow"]) {       // lance_glow = แกนแสงต่อเนื่องตามแนวลำ 2.0-3.9 (มองจากหลังตัวก็เห็นเป็นลำหนา)
            fx(dim, id, origin, dv);
        }
        burst(dim, origin, dir, reach, c);
        // (2 ต.ค.) เสียงสกิล 3 อยู่ที่เลเยอร์ mb_fx ฝั่ง RP (fx_skill_12 — tools/build_fx.py + patch_fx_spear.py)
        //   ผู้ใช้: เล่นจากสคริปต์ (mb.ds.ult เดิม) แล้ว "ไม่มีเสียงเลย" / เสียงตีธรรมดาที่เล่นผ่าน mb_fx ดังปกติ
        //   (2 ต.ค. ค่ำ) ไฟล์ใหม่ทั้งท่า 4.28 วิ เล่นตั้งแต่วิ 0 (ระเบิดในไฟล์ตรงวิ 2.0 = ตอนนี้พอดี)
        shake(player, 0.6, 0.6);
        // ลำซ้ำ = bolt_beam ตัวเดียว (ไม่ใส่ core/arcs ซ้ำ — ซ้อนหลายรอบแล้วกลายเป็นก้อนเมฆ ไม่เป็นลำ)
        //   + วงแหวนแนวตั้ง 3 วง + เส้นพลังรอบลำ ทุกครั้งที่ยิง ("เหมือนปล่อยพลัง")
        detach(async () => {
            for (const t of c.pulseAt) {
                await waitUntil(T, t);
                if (!stillCasting(player, "spear3")) return;
                fx(dim, "shadow:bolt_beam", origin, dv);
                burst(dim, origin, dir, reach, c);
                // (2 ต.ค.) ไม่มีเสียงฟ้าผ่าซ้ำแล้ว — เสียงสกิล 3 ของผู้ใช้ (mb_fx) คลุมทั้งช่วง 2-4 วิ
                shake(player, 0.2, 0.3);
            }
        });

        await sweepLane(player, origin, dir, { ...c, range: reach }, c.halfWidth, (e) => {
            hit(player, e, c.damage);
            pushOut(e, origin, 1.4, 0.45);
        }, Math.max(0, c.beamUntil - c.at - c.travelSec));

        await waitUntil(T, c.animLen);
    },
});

// ============ บัพตอนถือ ============
//  "ถือแล้วจะให้บัพตลอดเวลา ตอนไม่ถือก็จะหยุด" — resistance 1 / speed 1 / jump_boost 1 (amplifier 0 = ระดับ 1)
//  เติมทุก 10 tick ครั้งละ 40 tick / เลิกถือ = ถอดทันที แต่ถอดเฉพาะตัวที่เป็นของเรา (ระดับ 1 เหลือไม่เกิน 40 tick)
//  -> ยาจากที่อื่นที่ยาวกว่า/แรงกว่าไม่โดนถอดไปด้วย
const BUFFS = ["resistance", "speed", "jump_boost"];
const BUFF_TICKS = 40;
const buffed = new Set();

function holdingSpear(player) {
    try {
        return player.getComponent("equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId === "mb:dark_spear";
    } catch {
        return false;
    }
}

system.runInterval(() => {
    for (const player of world.getPlayers()) {
        if (holdingSpear(player)) {
            for (const id of BUFFS) {
                try { player.addEffect(id, BUFF_TICKS, { amplifier: 0, showParticles: false }); } catch { }
            }
            buffed.add(player.id);
        } else if (buffed.has(player.id)) {
            buffed.delete(player.id);
            for (const id of BUFFS) {
                try {
                    const ef = player.getEffect(id);
                    if (ef && ef.amplifier === 0 && ef.duration <= BUFF_TICKS) player.removeEffect(id);
                } catch { }
            }
        }
    }
}, 10);

world.afterEvents.playerLeave.subscribe((e) => buffed.delete(e.playerId));
