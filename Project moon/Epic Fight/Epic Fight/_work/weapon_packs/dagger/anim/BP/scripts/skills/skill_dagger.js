import { defineSkill, stillCasting, say } from "../core";
import { V, wait, ahead, fx, sfx, enemiesAround, enemiesInBox, hit, hitGate, hearts, pushOut, shake, dash, detach, dirVars, stopwatch, waitUntil } from "../util";

/**
 * มีดคู่ — ตัวเลขมาจาก model-particle-sound/มีดคู่/สกิลมีดคู่.txt
 * (อ้างอิงอาวุธ Shadow Kunai ของ [RPG]Elemental Weapon)
 *
 * 18 ก.ย. ค่ำ — "ทุกสกิลสัมพันธ์กับอนิเมชั่น" (นาฬิกา stopwatch()/waitUntil() = วินาทีในคลิป)
 *   สกิล 1: คลิป Skill-Dagger-1 ของผู้ใช้ 1.88 วิ — พุ่งเร็ว 0.6 -> 0.95 แล้วค้างท่าจนจบคลิป
 *   สกิล 2: คลิป Skill-Dagger-2 1.0 วิ — "เล่นสกิลตอน 0.42 ถึง 1" ยกขึ้น/ค้าง/ปล่อย ในช่วงนั้น (ไม่ล่องหนแล้ว ผู้ใช้ทำในคลิป)
 *   สกิล 3: คลิป Skill-Dagger-3 4.93 วิ — "ลดเวลาสกิลกับ particle ให้อยู่ระหว่าง 0.6 ถึง 4.1" (ท่าจบ 4.1 -> 4.93)
 *   เวลาใน CFG.s2/s3 = วินาทีในคลิป (สัมบูรณ์) ทั้งหมด
 */
const CFG = {
    s1: {
        cooldown: 8,
        animLen: 1.88,      // ความยาวคลิป Skill-Dagger-1 (ค้างท่าจนจบ)
        at: 0.6,            // "เล่นสกิลตอนวิที่ 0.6" = เสียง + particle + เริ่มพุ่ง
        dashTo: 0.95,       // "พุ่งเร็ว ตั้งแต่ 0.6 ถึง 0.95"
        dash: 6,            // ระยะพุ่ง — ผู้ใช้สั่งให้เป็น 8 บล็อก (16 ก.ย.)
        trailSec: 2,        // "เอฟเฟค particle อยู่นาน 2 วิ"
        tickEvery: 10,      // "3 หัวใจ ต่อ 10 tick"
        damage: hearts(3),
        fxPoints: 3,        // ปล่อย particle กี่จุดตลอดทางพุ่ง (ปักไว้กับที่ ไม่ตามตัว)
                            //   1 = ปล่อยจุดเดียวตรงที่เริ่มพุ่ง
        half: { x: 1, y: 1, z: 1 },  // "ระยะประมาณ 2*2*2 บล็อค"
    },
    s2: {
        // "โจมตีเป้าหมายเดี่ยว" — ต้องโดนคนหรือสัตว์ถึงจะทำงาน ไม่โดนก็ไม่กินคูลดาวน์
        cooldown: 12,       // (12 ต.ค.) ผู้ใช้: "มีด สกิล 2 คูลดาวน์ 12" (เดิม 15)
        lockRange: 4,       // หาเป้าข้างหน้าไกลแค่ไหน (6 -> 16 -> 4 ตามที่ผู้ใช้สั่ง 16 ก.ย.)
        animLen: 1.0,       // ความยาวคลิป Skill-Dagger-2
        at: 0.42,           // "เล่นสกิลตอน 0.42" = เริ่มยกขึ้น
        releaseAt: 1.0,     // "ถึง 1" = ปล่อย (ดาเมจปิด + กระเด็น)
        lift: 5,            // "ลอยขึ้นสูง 5 บล็อค" (ทั้งเราและศัตรู)
        liftSec: 0.25,      // ใช้เวลายกขึ้นกี่วินาที (ที่เหลือจนถึง releaseAt = ค้างบนฟ้า)
        tickEvery: 5,       // ปล่อย particle / กินดาเมจ ทุกกี่ tick
        tickDamage: hearts(3),
        finalDamage: hearts(10),
        invisible: false,   // (18 ก.ย. ค่ำ) ผู้ใช้เอาล่องหนออก — ทำ "หายตัว" ในคลิปเองแล้ว
        blastOut: 1.8,      // แรงที่ศัตรูกระเด็นไปข้างหน้า
        selfBlast: 1.2,     // แรงที่เราถอยกลับไปข้างหลัง
        selfUp: 0.35,       // เราลอยขึ้นนิดหน่อยตอนถอย จะได้ไม่ครูดพื้น
        guardSec: 2,        // บัพกันดาเมจหลังจบสกิลกี่วินาที (ผู้ใช้ขอ 1-2 วิ 16 ก.ย.)
                            //   (7 ต.ค.) ผู้ใช้: "สกิลสองปรับเป็นอมตะ 40" / "เป็นแค่รับดาเมจ" -> ลดดาเมจ 40% (resistance ระดับ 2)
                            //   เดิมระดับ 5 = ลดดาเมจ 100% (อมตะ)
        guardAmplifier: 1,  // resistance amplifier: 0 = ระดับ 1 (-20%) / 1 = ระดับ 2 (-40%) / 4 = ระดับ 5 (-100%)
    },
    s3: {
        cooldown: 45,
        // (18 ก.ย. ค่ำ) "ลดเวลาสกิล 3 กับ particle ให้อยู่ระหว่างวิที่ 0.6 ถึง 4.1" — ย่อไทม์ไลน์เดิม (0.5-5.79) ลงในช่วงนี้
        //  ทุกเลขข้างล่าง = วินาทีในคลิป (สัมบูรณ์)
        animLen: 4.93,      // ความยาวคลิป Skill-Dagger-3 (4.1 -> 4.93 = ท่าจบ ค้างล็อกจนคลิปจบ)
        at: 0.6,            // เปิดฉาก: ควัน + โดเมน + เสียง
        end: 4.1,           // เอฟเฟกต์ทั้งหมดต้องจบก่อนตรงนี้
        radius: 12,         // เท่าขอบเขต particle (shadow:dance_domain รัศมี 15 / dance_panes 12)
        stormAt: 0.9,       // พายุรอบตัว (เดิม 0.5 - 4.75 ของ 5.79)
        stormUntil: 3.5,
        hitFrom: 1.5,       // ดาเมจเป็นงวด (เดิม 1.5 - 4.75)
        hitTo: 3.5,
        hitTimes: 16,       // "5 หัวใจ ทำหมด 16 ครั้ง"
        hitDamage: hearts(5),
        burstAt: 4.0,       // ระเบิดปิดท้าย (เดิม 5.38) = คีย์ท่าปล่อยที่ 4.0 ในคลิป
        burstDamage: hearts(20),
        afterSmokeSec: 0,   // ควันจาง ๆ หลังจบ (เดิม 3 วิ) — ปิด เพราะ particle ต้องอยู่ใน 0.6-4.1; อยากได้คืนใส่เลขวินาที
        // ---- มุมกล้องตอนร่ายอัลติ ----
        //  ท้ายคำสั่ง /camera ของเกม (core.js เติม "camera @s " ให้ข้างหน้า และสั่ง clear ให้ตอนจบ)
        //    pos ~ ~15 ~   = ลอยเหนือหัวตัวเอง 15 บล็อก (~ = อิงตำแหน่งผู้เล่นตอนกดสกิล)
        //    facing @s     = ก้มมองตัวเรา
        //    ease 0.6 out_sine = ค่อย ๆ เลื่อนไป 0.6 วิ ไม่กระชาก
        //  อยากได้สูงกว่านี้ / เอียงกว่านี้ แก้บรรทัดนี้บรรทัดเดียว
        //  เช่น เฉียงข้าง: "set minecraft:free ease 0.6 out_sine pos ^ ^3 ^-8 facing @s"
        camera: "set minecraft:free ease 0.6 out_sine pos ~ ~15 ~ facing @s",
        // ---- เสียง ----
        //  ไฟล์ sounds/mb/dagger1.ogg ยาว 3.92 วิ เล่นที่ 0.6 -> จบ 4.52 (ช่วงเอฟเฟกต์ 3.5 วิ สั้นกว่าเสียง ไม่ต้องวนแล้ว)
        //  core.js สั่ง /stopsound ตัดตอนสกิลจบ (4.93)
        sound: "mb.dagger1",
    },
};

/** (12 ต.ค.) ไม่โดนดาเมจระหว่างสกิล: Resistance V (amplifier 4 = -100%) ยาวเท่าสกิล (+2 tick เผื่อจังหวะ) */
function guardFull(player, seconds) {
    try { player.addEffect("resistance", Math.ceil(seconds * 20) + 2, { amplifier: 4, showParticles: false }); } catch { }
}

// ================= สกิล 1: พุ่งทะลุ (ย่อ + ตี) =================
defineSkill("dagger1", {
    name: "มีดคู่ — พุ่งเงา",
    variant: 4,
    cooldown: CFG.s1.cooldown,
    lock: true,
    async run(player) {
        const dim = player.dimension;
        const T = stopwatch();
        await waitUntil(T, CFG.s1.at);
        if (!stillCasting(player, "dagger1")) return;
        const path = [];
        const dir = V.flat(player.getViewDirection());
        // particle พุ่ง "ไปข้างหลัง" ตามที่ผู้ใช้สั่ง (16 ก.ย.) — ให้เป็นรอยที่ทิ้งไว้ ไม่ใช่ยิงนำหน้า
        // ไฟล์ shadow:slash_forward ยิงตาม variable.dir_* ที่เราส่งไป เลยแค่กลับเครื่องหมาย
        const dv = dirVars({ x: -dir.x, y: -dir.y, z: -dir.z });
        const from = player.location;
        sfx(dim, "mb.dagger1", from, { volume: 1 });

        // ---- particle ปักอยู่กับที่ ไม่วิ่งตามตัว ----
        //  เดิมปล่อยที่ "ตำแหน่งผู้เล่นตอนนั้น" ทุก 3 tick -> เอฟเฟคเลยติดหนึบไปกับตัว
        //  ตอนนี้คำนวณจุดไว้ล่วงหน้าจาก "จุดที่เริ่มพุ่ง + ทิศตอนกดสกิล" แล้วปล่อยทีเดียว
        //  = ค้างอยู่ตรงที่เราพุ่งออกไป ไม่ขยับตามกล้องหรือตัวเรา
        //  ใช้ particle ตัวเดียวคือ shadow:slash_forward (ผู้ใช้สั่งเอา shadow:ascend_ring ออก)
        for (let k = 0; k < CFG.s1.fxPoints; k++) {
            const at = ahead(from, dir, (CFG.s1.dash * k) / CFG.s1.fxPoints, 1.0);
            fx(dim, "shadow:slash_forward", at, dv);
        }

        // ระหว่างพุ่งก็กวาดดาเมจไปด้วย (ต่อเนื่อง) ไม่ใช่รอให้รอยเก็บอย่างเดียว
        const canHit = hitGate();
        await dash(player, CFG.s1.dash, CFG.s1.dashTo - CFG.s1.at, (pos) => {
            const p = { x: pos.x, y: pos.y + 1.0, z: pos.z };
            path.push(p);
            for (const e of enemiesInBox(dim, p, CFG.s1.half, player.id)) {
                if (canHit(e.id)) hit(player, e, CFG.s1.damage);
            }
        });

        // ---- ทางที่พุ่งผ่านยังกินดาเมจต่ออีก 2 วิ ----
        //  ปล่อยทำงานเบื้องหลัง ท่ากับการล็อกเดินจะได้จบพร้อมคลิป (0.5 วิ) ไม่ค้าง 2 วิ
        detach(async () => {
            const rounds = Math.round((CFG.s1.trailSec * 20) / CFG.s1.tickEvery);
            for (let r = 0; r < rounds; r++) {
                if (!player.isValid) return;
                for (const p of path) {
                    for (const e of enemiesInBox(dim, p, CFG.s1.half, player.id)) {
                        if (canHit(e.id)) hit(player, e, CFG.s1.damage);
                    }
                }
                await wait(CFG.s1.tickEvery / 20);
            }
        });

        await waitUntil(T, CFG.s1.animLen);   // ค้างท่าจนจบคลิป
    },
});

// ================= สกิล 2: ยกเป้าขึ้นฟ้า (ย่อ + กดค้าง) =================
//  เป็นสกิล "โจมตีเป้าหมายเดี่ยว"
//    ไม่โดนคนหรือสัตว์ = ไม่เกิดอะไรขึ้น และคืนคูลดาวน์ให้ด้วย
//    โดนแล้ว -> ลอยขึ้น 5 บล็อกทั้งคู่ ค้างไว้ เล่น particle ที่ตัวศัตรู
//    จบแล้ว -> เรากระเด็นถอยหลัง ศัตรูกระเด็นไปอีกฝั่ง
defineSkill("dagger2", {
    name: "มีดคู่ — ยกเป้าขึ้นฟ้า",
    variant: 5,
    cooldown: CFG.s2.cooldown,
    lock: true,
    // ---- หาเป้าข้างหน้าที่ใกล้ที่สุด "ก่อน" ร่าย (core.js) ----
    //  ไม่เจอ = ไม่ร่ายเลย: ไม่กินคูลดาวน์ ไม่ตั้งท่า (ท่าสกิลฝั่ง RP ห้าม skip ถ้าตั้งท่าไปแล้วจะเล่นเต็มคลิปทั้งที่ไม่มีอะไรเกิด)
    canCast(player) {
        const dir = V.flat(player.getViewDirection());
        const front = ahead(player.location, dir, CFG.s2.lockRange * 0.5, 1.0);
        let target, best = Infinity;
        for (const e of enemiesAround(player.dimension, front, CFG.s2.lockRange, player.id)) {
            const d = V.len(V.sub(e.location, player.location));
            if (d < best) { best = d; target = e; }
        }
        if (!target) say(player, "§8ไม่โดนเป้าหมาย");
        return target;
    },
    async run(player, target) {
        const dim = player.dimension;
        const dir = V.flat(player.getViewDirection());
        // (12 ต.ค.) ผู้ใช้: "สกิล 2 ... ไม่โดนดาเมจ (ใส่ resistance 5 ตอนกดใช้)" -> Resistance V ตั้งแต่กดจนจบสกิล
        guardFull(player, CFG.s2.animLen);

        // เป้าถูกเลือกไว้แล้วตอนกดสกิล (canCast) -> รอถึงจังหวะยกในคลิป
        const T = stopwatch();
        await waitUntil(T, CFG.s2.at);
        if (!stillCasting(player, "dagger2") || !target.isValid) return;

        const up2 = dirVars({ x: 0, y: 1, z: 0 });
        const topY = target.location.y + CFG.s2.lift;
        sfx(dim, "mb.dagger2", player.location, { volume: 1 });
        fx(dim, "shadow:ascend_ring", target.location);
        fx(dim, "shadow:ascend_bloom", target.location);

        const lift = (e, y) => {
            if (!e?.isValid) return;
            const l = e.location;
            try { e.teleport({ x: l.x, y, z: l.z }, { keepVelocity: false }); } catch { }
        };

        // ---- ยกขึ้น แล้วค้างไว้ จนถึง releaseAt ----
        const upSteps = Math.max(1, Math.round((CFG.s2.liftSec * 20) / CFG.s2.tickEvery));
        const holdSec = Math.max(0, CFG.s2.releaseAt - CFG.s2.at - CFG.s2.liftSec);
        const holdSteps = Math.max(1, Math.round((holdSec * 20) / CFG.s2.tickEvery));
        const startY = target.location.y;

        // ---- หายตัวตลอดช่วงลอย ----
        //  ตั้งอายุยาวกว่าสกิลนิดหน่อยเผื่อโดนขัด แล้วค่อยถอดตอนจบ
        //  (ถ้าโดนขัดจริง เอฟเฟกต์จะหมดเองในไม่กี่วิ ไม่ค้างถาวร)
        if (CFG.s2.invisible) {
            const ticks = Math.round((CFG.s2.liftSec + holdSec + 1) * 20);
            try { player.addEffect("invisibility", ticks, { amplifier: 0, showParticles: false }); } catch { }
        }

        for (let i = 0; i < upSteps + holdSteps; i++) {
            if (!stillCasting(player, "dagger2")) return;
            if (!target.isValid) break;

            // ช่วงแรกไต่ขึ้นทีละขั้น ช่วงหลังตรึงไว้ที่เพดาน (ตรึงทุกรอบไม่ให้ร่วง)
            const y = i < upSteps ? startY + (CFG.s2.lift * (i + 1)) / upSteps : topY;
            lift(target, y);
            lift(player, y);

            // particle เล่นที่ "ตัวศัตรู" ตามที่ผู้ใช้สั่ง
            const t = target.location;
            fx(dim, "shadow:ascend_storm", { x: t.x, y: t.y + 1.0, z: t.z }, up2);
            if (i % 2 === 0) fx(dim, "shadow:ascend_arc", { x: t.x, y: t.y + 1.0, z: t.z });

            hit(player, target, CFG.s2.tickDamage);
            await wait(CFG.s2.tickEvery / 20);
        }

        // ---- ปิดท้าย: เรากระเด็นถอยหลัง ศัตรูกระเด็นไปอีกฝั่ง ----
        if (target.isValid) {
            hit(player, target, CFG.s2.finalDamage);
            fx(dim, "shadow:ascend_ring", target.location);
            fx(dim, "shadow:ascend_impact", target.location);
            pushOut(target, player.location, CFG.s2.blastOut, 0.6);
        }
        if (CFG.s2.invisible) {
            try { player.removeEffect("invisibility"); } catch { }
        }
        // ดีดถอยหลังแล้วต้องตกลงพื้นแน่ ๆ -> ให้บัพกันดาเมจสั้น ๆ คลุมช่วงที่ตกลงมา
        //  (12 ต.ค.) ถอด Resistance V ของช่วงสกิลออกก่อน ไม่งั้นบัพเบากว่าใส่ทับไม่ได้ แล้ว V หมดพอดีตอนตก = ไม่มีบัพคลุม
        try { player.removeEffect("resistance"); } catch { }
        try {
            player.addEffect("resistance", Math.round(CFG.s2.guardSec * 20),
                { amplifier: CFG.s2.guardAmplifier, showParticles: false });
        } catch { }
        try {
            player.applyKnockback(
                { x: -dir.x * CFG.s2.selfBlast, z: -dir.z * CFG.s2.selfBlast }, CFG.s2.selfUp);
        } catch { }
        shake(player, 0.4, 0.4);
        sfx(dim, "mb.dagger2", player.location, { volume: 1 });
        await waitUntil(T, CFG.s2.animLen);   // ค้างท่าจนจบคลิป
    },
});

// ================= สกิล 3 (อัลติ): ย่อ + กระโดด =================
//  "ขยับไม่ได้เปลี่ยนทิศทางไม่ได้" -> ล็อกทั้งเดินและกล้อง
defineSkill("dagger3", {
    name: "มีดคู่ — อัลติ",
    variant: 6,
    cooldown: CFG.s3.cooldown,
    lock: true,
    lockCamera: true,
    camera: CFG.s3.camera,
    stopSound: CFG.s3.sound,
    async run(player) {
        const dim = player.dimension;
        const c = CFG.s3;
        // (12 ต.ค.) ผู้ใช้: "สกิล 3 ไม่โดนดาเมจ (ใส่ resistance 5 ตอนกดใช้)" -> Resistance V ตั้งแต่กดจนจบสกิล
        guardFull(player, c.animLen);
        const T = stopwatch();
        await waitUntil(T, c.at);
        if (!stillCasting(player, "dagger3")) return;
        const here0 = player.location;

        // ---- เปิดฉาก (ที่ 0.6 ของคลิป): ควันดำ + ทั้งโฟลเดอร์ "อันติ" ----
        fx(dim, "mb:shadow_smoke", here0);
        fx(dim, "shadow:dance_domain", here0);
        fx(dim, "shadow:dance_fog", here0);
        fx(dim, "shadow:dance_panes", here0);
        fx(dim, "shadow:dance_feathers", here0);
        sfx(dim, "mb.dagger3", here0, { volume: 1 });
        sfx(dim, c.sound, here0, { volume: 1 });
        shake(player, 0.3, 1.5);

        const upVars = dirVars({ x: 0, y: 1, z: 0 });

        // ---- ลูปหลัก: เดินตามเวลาในคลิป (0.6 -> 4.1) ทุก 0.1 วิ ----
        let nextHit = c.hitFrom;
        const hitGap = (c.hitTo - c.hitFrom) / c.hitTimes;
        let burst = false;
        let tick = 0;

        while (T() < c.end || !burst) {
            if (!stillCasting(player, "dagger3")) return;
            const t = T();
            const here = player.location;
            tick++;

            // พายุรอบตัว stormAt - stormUntil
            if (t >= c.stormAt && t <= c.stormUntil) {
                fx(dim, "shadow:ascend_storm", { x: here.x, y: here.y + 1.0, z: here.z }, upVars);
                if (tick % 5 === 0) {
                    fx(dim, "shadow:ascend_arc", { x: here.x, y: here.y + 1.0, z: here.z });
                    fx(dim, "shadow:dance_pierce", { x: here.x, y: here.y + 1.0, z: here.z });
                }
            }

            // หลังพายุจนถึงระเบิด: ควันดำเล็ก ๆ คลุมตัว
            if (t > c.stormUntil && t < c.burstAt) {
                if (tick % 3 === 0) fx(dim, "mb:shadow_veil", here);
            }

            // ดาเมจเป็นงวด hitTimes ครั้ง ระหว่าง hitFrom - hitTo
            if (t >= nextHit && nextHit <= c.hitTo) {
                nextHit += hitGap;
                for (const e of enemiesAround(dim, here, c.radius, player.id)) {
                    hit(player, e, c.hitDamage);
                }
            }

            // burstAt: ระเบิดพลัง + ควันรวมเข้ามารอบตัว (ครั้งเดียว แล้วออกจากลูปเมื่อถึง end)
            if (!burst && t >= c.burstAt) {
                burst = true;
                fx(dim, "mb:shadow_burst", here);
                fx(dim, "mb:shadow_gather", here);
                fx(dim, "shadow:ascend_impact", here);
                fx(dim, "shadow:ascend_bloom", here);
                fx(dim, "shadow:dance_pierce", { x: here.x, y: here.y + 1.0, z: here.z });
                shake(player, 0.9, 0.9);
                for (const e of enemiesAround(dim, here, c.radius, player.id)) {
                    hit(player, e, c.burstDamage);
                    pushOut(e, here, 1.4, 0.5);
                }
            }

            await wait(0.1);
        }

        // ---- ควันจาง ๆ หลังจบ (afterSmokeSec > 0 เท่านั้น; ทำงานเบื้องหลัง) ----
        if (c.afterSmokeSec > 0) {
            detach(async () => {
                const puffs = Math.round((c.afterSmokeSec * 20) / 6);
                for (let i = 0; i < puffs; i++) {
                    if (!player.isValid) return;
                    fx(dim, "mb:shadow_veil", player.location);
                    await wait(6 / 20);
                }
            });
        }

        await waitUntil(T, c.animLen);   // ท่าจบ 4.1 -> 4.93 ยังล็อกอยู่จนคลิปจบ
    },
});
