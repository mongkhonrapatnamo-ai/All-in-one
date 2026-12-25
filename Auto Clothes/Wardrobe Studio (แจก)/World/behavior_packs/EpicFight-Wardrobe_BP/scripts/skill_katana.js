import { defineSkill, stillCasting } from "./core";
import { V, wait, ahead, fx, sfx, enemiesAround, enemiesInBox, hit, hitGate, hearts, pushOut, shake, dash, detach, yawVars, dirVars, mv, stopwatch, waitUntil, burst } from "./util";

/**
 * ดาบยาว — ตัวเลขมาจาก model-particle-sound/ดาบยาว/สกิลดาบ.txt
 *
 * 18 ก.ย. — ผู้ใช้ทำคลิปสกิล Skill-Katana-1..3 แล้ว "ทุกสกิลสัมพันธ์กับอนิเมชั่น"
 *   เวลาทุกตัวใน CFG = วินาทีในคลิป (นาฬิกา stopwatch() เริ่มพร้อมกับที่ฝั่ง client เริ่มเล่นคลิป)
 *   animLen = ความยาวคลิป -> ท่าสกิลค้างจนครบคลิปแล้วค่อยปลดล็อก (finish() ตั้ง mb:skill = 0)
 *   ฝั่ง RP: state "skill" ห้ามถูกขัดโดยตี/โดนตี ออกเมื่อ mb:skill = 0 เท่านั้น
 *   close = "particle ปิด" + ดาเมจรัวใส่ทุกตัวที่โดนสกิลนี้ไปแล้ว + ชะงัก (ดู burst() ใน util.js)
 */
const CFG = {
    s1: {
        cooldown: 9,
        damage: 10,          // "ดาเมจ 5" ต่อตัว ระหว่างพุ่ง (ตัวเดิมโดนซ้ำได้ทุก 10 tick)
        animLen: 2.1,       // ความยาวคลิป Skill-Katana-1
        // ผู้ใช้แก้ (18 ก.ย. ค่ำ): "เวลาพุ่งแค่ 0.5 วิ ตั้งแต่วิที่ 1 ถึง 1.5" -> พุ่ง 8 บล็อกใน 0.5 วิ
        //   (0.62 ที่บอกตอนแรก = จังหวะเริ่มท่า ยังไม่มีอะไรออก — ถ้ามีเสียงค่อยใส่ตรงนั้น)
        at: 1.0,            // เริ่มพุ่ง
        dashTo: 1.5,        // พุ่งถึง (ระยะ dash บล็อก ใช้เวลา dashTo - at)
        fxFrom: 0.8,        // particle ฟัน (mb:katana_slash_x + ควัน) "0.8 ถึง 1.5"
        fxTo: 1.5,          //   -> emitter ตัวข้างหน้า + รอยตามทาง ทุกตัวหมดอายุพอดี 1.5 (ส่ง variable.fx_life ให้ไฟล์ particle)
        fxAhead: 3,         // "เล่น particle ไปข้างหน้าก่อน 3 บล็อค"
        dash: 8,            // "พุงไปข้างหน้า 6 บล็อค" -> 8 (ผู้ใช้สั่ง)
        hitRadius: 2.5,     // กวาดโดนอะไรระหว่างพุ่ง
        close: {            // ปิดท้าย: "particle ปิดตอน 2.1 ใช้ mb:katana_slash + ดาเมจรัว 1 x 5 ครั้ง + ชะงัก"
            at: 2.1,
            fx: "mb:katana_slash",
            hits: 5, damage: 1,     // (7 ต.ค.) ผู้ใช้: "สกิลแรก ดาเมจตามหลังปรับจาก 5 เป็น 1"
            every: 10,      // tick ระหว่างแต่ละครั้ง (ต่ำกว่า 10 เกมกลืนดาเมจ — ดู burst())
            stun: 0.6,      // ชะงักกี่วินาที
        },
    },
    s2: {
        cooldown: 13,
        animLen: 1.6,       // ความยาวคลิป Skill-Katana-2
        wave1At: 0.3,       // "particle แรกตอน 0.3"
        wave2At: 0.6,       // "อันสองตอน 0.6"
        // 8 -> 18 (ผู้ใช้สั่งเพิ่มอีก 10 บล็อก 16 ก.ย.)
        // ⚠ ต้องเท่ากับเลขตัวแรกของ patch_wave() ใน Epic Fight 4/tools/build_particles.py
        //   ไม่งั้นคลื่นที่เห็นกับกล่องดาเมจจะวิ่งไปคนละระยะ
        range: 18,
        // คลื่นวิ่งจนสุดใช้เวลาเท่าไร — ต้องตรงกับ patch_wave(8, 0.8) ใน build_particles.py
        travelSec: 0.8,
        wave1Damage: 15,         // (7 ต.ค.) ผู้ใช้: "สกิลสองเป็น 15 จาก 30" (เดิม hearts(15) = 30) / เดิม "ช่วงแรก ... 10 หัวใจ"
        wave2Damage: 20,         // "ช่วงสอง ... ดาเมจ10"  (ในไฟล์เขียนเป็นแต้ม ไม่ใช่หัวใจ)
        waveRadius: 2.5,
    },
    s3: {
        cooldown: 50,       // "คูลดาวน์ 20 วินาที"
        damage: 30,         // (7 ต.ค.) ผู้ใช้: "อันติ 40 เหลือ 30" / เดิม "ดาเมจ 20" (ต่อศัตรูหนึ่งตัวต่อรอบสแกน)
        animLen: 2.7,       // ความยาวคลิป Skill-Katana-3
        at: 0.6,            // "เล่นสกิลตอนวิที่ 0.60" = เสียง + เริ่มกล่องดาเมจ
        fxFrom: 0.8,        // particle ชุด rush "0.8 ถึง 2.0" (active_time ในไฟล์ shadow_rush_* = fxTo - fxFrom = 1.2)
        fxTo: 2.0,          //   กล่องดาเมจก็หยุดตรงนี้
        box: 8,             // "ข้างหน้า 8*8*8 บล็อค" (กว้าง x สูง x ลึก)
        scanEvery: 0.25,    // สแกนศัตรูในกล่องทุกกี่วินาที
        // ผู้ใช้สั่งให้ดาเมจต่อเนื่อง (16 ก.ย.) — ศัตรูที่ยืนอยู่ในกล่องโดนซ้ำทุกรอบสแกน
        //  รอบสแกนทุก 0.25 วิ แต่เกมมีช่วงอมตะ ~10 tick หลังโดนตี = จริง ๆ โดน 2 ครั้ง/วินาที
        repeat: true,
        close: {            // "particle ปิดตอน 2.2 ใช้ mb:katana_slash + ดาเมจรัว 4 หัวใจ x 5 ครั้ง + ชะงัก"
            at: 2.2,
            fx: "mb:katana_slash",
            hits: 5, damage: 1,     // (7 ต.ค.) ผู้ใช้: "ไอเป็น 20 เหลือทีละหนึ่ง" (เดิม hearts(10) = 20 ต่อครั้ง)
            every: 10,
            stun: 0.6,
        },
    },
};

/**
 * ปล่อย "คลื่น" ไปข้างหน้า
 *
 * particle mb:wave_fire_* คีย์ทิศไว้ตายตัวในไฟล์ (-1,0,0 = ทิศตะวันตก) และ /particle
 * สร้าง emitter ลอย ๆ ที่ไม่มี entity ให้เกาะ -> emitter_local_space.rotation ไม่ช่วย
 * ตอนนี้ไฟล์ particle คำนวณทิศจาก variable.yaw แทน (sin(-yaw) / cos(-yaw))
 * เลยปล่อย emitter เดียวพอ แล้วส่งมุมหันของผู้เล่นไปให้ มันจะวิ่งไปข้างหน้าเองถูกทาง
 *
 * กล่องดาเมจเดินตามคลื่นไปทีละก้าว เพื่อให้โดนตอนคลื่นวิ่งถึงตัวจริง ๆ
 */
async function sendWave(player, id, damage, cfg) {
    const dim = player.dimension;
    const dir = V.flat(player.getViewDirection());
    const origin = player.location;

    fx(dim, id, origin, yawVars(player));

    const steps = Math.max(1, Math.round((cfg.travelSec * 20) / 2));
    const already = new Set();
    for (let i = 1; i <= steps; i++) {
        if (!player.isValid) return;
        const p = ahead(origin, dir, (cfg.range * i) / steps, 1.0);
        for (const e of enemiesAround(dim, p, cfg.waveRadius, player.id)) {
            if (already.has(e.id)) continue;
            already.add(e.id);
            hit(player, e, damage);
            pushOut(e, origin, 0.6, 0.2);
        }
        await wait(2 / 20);
    }
}

/**
 * ท่าปิดของสกิล 1/3: particle ปิด (mb:katana_slash) เล่น "บนตัวศัตรูที่โดนสกิลไปแล้ว" เท่านั้น
 * ไม่มีใครโดน = ไม่มี particle ไม่มีดาเมจ (ผู้ใช้ย้ำ 18 ก.ย.)
 * แล้วดาเมจรัว + ชะงัก แบบไม่รอ (detach) เพราะ 5 ครั้ง x every tick ยาวกว่าที่เหลือของคลิป
 */
function closeSkill(player, hitMap, close) {
    const dim = player.dimension;
    const targets = [...hitMap.values()].filter((e) => e && e.isValid);
    if (!targets.length) return;
    for (const e of targets) {
        const l = e.location;
        fx(dim, close.fx, { x: l.x, y: l.y + 1.0, z: l.z });
    }
    detach(() => burst(player, targets, close));
}

// ============ สกิล 1 (ย่อ + ตี) ============
//  ไทม์ไลน์ (คลิป 2.1 วิ): 0.8 particle ตัวข้างหน้า 3 บล็อก -> 1.0-1.5 พุ่ง 8 บล็อก + รอยฟันตามทาง (particle ทุกตัวหมด 1.5)
//                        -> 2.1 particle ปิด + รัว 1 ดาเมจ 5 ครั้งใส่ทุกตัวที่โดน + ชะงัก
defineSkill("katana1", {
    name: "ดาบยาว — สกิล 1",
    variant: 7,
    cooldown: CFG.s1.cooldown,
    lock: true,
    async run(player) {
        const dim = player.dimension;
        const c = CFG.s1;
        const T = stopwatch();
        // เสียงของสกิลนี้ (0916 ที่ 0.6 / dash ที่ 1.0 / 1.ogg ที่ 1.55) อยู่ฝั่ง RP: เลเยอร์ mb_fx (tools/build_fx.py ตาราง SKILL[7])

        // ---- particle ตัวข้างหน้า 3 บล็อก ที่ 0.8 (ตัวจับเวลาแยก — มาก่อนเริ่มพุ่งที่ 1.0) ----
        detach(async () => {
            await waitUntil(T, c.fxFrom);
            if (!stillCasting(player, "katana1")) return;
            const dir = V.flat(player.getViewDirection());
            const spot = ahead(player.location, dir, c.fxAhead, 1.0);
            fx(dim, "mb:katana_slash_x", spot, mv({ fx_life: c.fxTo - c.fxFrom }));
            fx(dim, "mb:katana_slash_smoke", spot);
        });

        // ---- พุ่งไปข้างหน้า 1.0-1.5 พร้อมกวาดดาเมจตามทาง (ต่อเนื่อง ไม่ใช่ตัวละครั้ง) ----
        await waitUntil(T, c.at);
        if (!stillCasting(player, "katana1")) return;
        const hitMap = new Map();   // ใครโดนบ้าง (id -> entity) ไว้ให้ท่าปิดรัวต่อ
        const canHit = hitGate();
        await dash(player, c.dash, c.dashTo - c.at, (pos, i) => {
            const t = T();
            // รอยฟันตามทาง ทุก 5 tick เฉพาะช่วง fxFrom-fxTo และให้แต่ละตัวหมดอายุพอดี fxTo
            if (t >= c.fxFrom && t < c.fxTo && i % 5 === 0) {
                fx(dim, "mb:katana_slash_x", { x: pos.x, y: pos.y + 1.0, z: pos.z }, mv({ fx_life: c.fxTo - t }));
            }
            for (const e of enemiesAround(dim, pos, c.hitRadius, player.id)) {
                if (!canHit(e.id)) continue;
                hit(player, e, c.damage);
                hitMap.set(e.id, e);
            }
        });

        // ---- ท่าปิด ----
        await waitUntil(T, c.close.at);
        if (!stillCasting(player, "katana1")) return;
        closeSkill(player, hitMap, c.close);

        await waitUntil(T, c.animLen);
    },
});

// ============ สกิล 2 (ย่อ + กดค้าง) ============
//  ไทม์ไลน์ (คลิป 1.6 วิ): 0.3 คลื่นแรก -> 0.6 คลื่นสอง -> ค้างท่าจนครบ 1.6
defineSkill("katana2", {
    name: "ดาบยาว — คลื่นดาบ",
    variant: 8,
    cooldown: CFG.s2.cooldown,
    lock: true,
    async run(player) {
        const dim = player.dimension;
        const c = CFG.s2;
        const T = stopwatch();

        await waitUntil(T, c.wave1At);
        if (!stillCasting(player, "katana2")) return;
        shake(player, 0.2, 0.3);
        sfx(dim, "mb.katana2", player.location, { volume: 1 });
        detach(() => sendWave(player, "mb:wave_fire_1", c.wave1Damage, c));

        await waitUntil(T, c.wave2At);
        if (!stillCasting(player, "katana2")) return;
        shake(player, 0.25, 0.3);
        sfx(dim, "mb.katana2", player.location, { volume: 1 });
        detach(() => sendWave(player, "mb:wave_fire_2", c.wave2Damage, c));

        await waitUntil(T, c.animLen);
    },
});

// ============ สกิล 3 (ย่อ + กระโดด) ============
//  "ใช้สกิลจะขยับไม่ได้" -> ล็อกการเดิน (แต่ยังหันกล้องได้ ไฟล์ไม่ได้ห้ามไว้)
//  ขอบเขตถูกล็อกไว้ตั้งแต่ตอนเริ่มออกฤทธิ์ (0.6) = เล็งไว้ตรงไหน ดาเมจอยู่ตรงนั้น ไม่วิ่งตามสายตา
//  ไทม์ไลน์ (คลิป 2.7 วิ): 0.6 เสียง + กล่องดาเมจ -> 0.8-2.0 particle ชุด rush (กล่องดาเมจหยุด 2.0)
//                        -> 2.2 particle ปิด + รัว 4 หัวใจ 5 ครั้งใส่ทุกตัวที่โดน + ชะงัก -> ค้างท่าจน 2.7
defineSkill("katana3", {
    name: "ดาบยาว — สกิล 3",
    variant: 9,
    cooldown: CFG.s3.cooldown,
    lock: true,
    stopSound: "mb.katana3",    // ไฟล์เสียงยาว 2.16 วิ เริ่มที่ 0.6 -> ตัดตอนคลิปจบ 2.7 ไม่ให้ลากเลย
    async run(player) {
        const dim = player.dimension;
        const c = CFG.s3;
        const T = stopwatch();
        const half = c.box / 2;

        await waitUntil(T, c.at);
        if (!stillCasting(player, "katana3")) return;

        // จุดกึ่งกลางกล่อง: ขยับไปข้างหน้าครึ่งกล่อง -> กล่องกินตั้งแต่ตัวเราไปจนสุด 8 บล็อก
        const dir = V.flat(player.getViewDirection());
        const at0 = player.location;
        const center = {
            x: at0.x + dir.x * half,
            y: at0.y + 1.0,
            z: at0.z + dir.z * half,
        };
        const boxHalf = { x: half, y: half, z: half };

        sfx(dim, "mb.katana3", at0, { volume: 1 });
        shake(player, 0.3, c.fxTo - c.at);

        // ---- particle ชุดสกิล 3 ปล่อย "ครั้งเดียว" ที่ 0.8 ----
        //  emitter ทั้งสี่ตัวยาว 1.2 วิ (active_time ใน RP/particles/shadow_rush_*.particle.json = fxTo - fxFrom)
        //  ปล่อยซ้ำระหว่างทางจะทำให้ particle ลากยาวเกินช่วง — ทั้งสี่ตัวกางตัวเอง 8 บล็อกไปข้างหน้า x 5 กว้าง โดยอ่านทิศจาก variable.dir_*
        const dv = dirVars(dir);
        detach(async () => {
            await waitUntil(T, c.fxFrom);
            if (!stillCasting(player, "katana3")) return;
            for (const id of ["shadow:rush_slash", "shadow:rush_motes",
                              "shadow:rush_spiral", "shadow:rush_burst"]) {
                fx(dim, id, at0, dv);
            }
        });

        // ---- ดาเมจเป็นหมู่ทุกตัวที่อยู่ในกล่อง ตั้งแต่ 0.6 ถึง 2.0 ----
        const hitMap = new Map();
        while (T() < c.fxTo) {
            if (!stillCasting(player, "katana3")) return;
            for (const e of enemiesInBox(dim, center, boxHalf, player.id)) {
                if (!c.repeat && hitMap.has(e.id)) continue;
                hitMap.set(e.id, e);
                hit(player, e, c.damage);
            }
            await wait(c.scanEvery);
        }

        // ---- ท่าปิด ----
        await waitUntil(T, c.close.at);
        if (!stillCasting(player, "katana3")) return;
        closeSkill(player, hitMap, c.close);

        await waitUntil(T, c.animLen);
    },
});
