import { defineSkill, stillCasting } from "../core";
import { V, wait, ahead, fx, sfx, enemiesAround, hit, hitGate, pushOut, shake, groundCrack, stopwatch, waitUntil } from "../util";

/**
 * ขวาน — ปุ่มปรับทั้งหมดอยู่ใน CFG ก้อนนี้
 * ตัวเลขดาเมจ/คูลดาวน์/ระยะ มาจาก model-particle-sound/ขวาน/สกิล/สกิลขวาน.txt
 *
 * 18 ก.ย. — ผู้ใช้ทำคลิปสกิล Skill-Axe-1..3 แล้ว "ทุกสกิลสัมพันธ์กับอนิเมชั่น"
 *   at      = วินาทีในคลิปที่สกิลออกฤทธิ์ (ผู้ใช้กำหนด: 0.62 / 0.3 / 0.60)
 *   animLen = ความยาวคลิป -> ท่าค้างจนครบคลิปแล้วค่อยปลดล็อก (finish() ตั้ง mb:skill = 0)
 *   นาฬิกา stopwatch()/waitUntil() ใน util.js เริ่มพร้อมกับที่ client เริ่มเล่นคลิป (โดยประมาณ)
 *   (15 ก.ย. เคยถอดเวลารอออกหมดเพราะไม่มีอนิเมชั่น — กลับมาใช้แล้ว)
 *
 * particle ชุดใหม่ ชื่อตรงกับสกิลตรง ๆ (ดู AXE ใน tools/build_particles.py)
 *   mb:axe_skill_1   mb:axe_skill_2   mb:axe_skill_3_1 / _3_2 / _3_3
 */
const CFG = {
    s1: {
        cooldown: 12,       // (12 ต.ค.) ผู้ใช้: "ขวาน สกิล 1 คูลดาวน์ 12" (เดิม 7)
        animLen: 1.25,      // ความยาวคลิป Skill-Axe-1
        at: 0.62,           // "สกิล 1 เล่นสกิลตอนวิที่ 0.62"
        radius: 8,          // 5 -> 8 (ผู้ใช้สั่งให้กว้าง 8 บล็อกเท่า particle 16 ก.ย.)
        damage: 25,         // "ดาเมจ 25"
        coreDamage: 32,     // "หากโดนตรงกลาง เพิ่มเป็น 32"
        coreRadius: 2,      // ตรงกลาง = ห่างจากจุดฟันไม่เกินกี่บล็อก
        reach: 2.5,         // จุดฟันอยู่ข้างหน้าตัวกี่บล็อก
    },
    s2: {
        cooldown: 20,       // (7 ต.ค.) ผู้ใช้: "สกิลสองคูลดาว 20 วิ" (เดิม 12)
        animLen: 1.9,       // ความยาวคลิป Skill-Axe-2
        at: 0.3,            // "สกิล 2 เล่นสกิลตอนวิที่ 0.3" = เริ่มหมุน
        radius: 8,          // 12 -> 22 -> 8 (ผู้ใช้สั่งให้กว้าง 8 บล็อกเท่า particle)
        damage: 10,         // (12 ต.ค.) ผู้ใช้: "ดาเมจ 10 / ดอกละ 10+10+10+10+10 = 50" (เดิม 18 โดนได้ ~4 ครั้ง)
        hits: 5,            //   ตัวละไม่เกิน 5 ดอก ห่างกัน 0.5 วิ (เกมอมตะ ~10 tick หลังโดนตี)
        knockback: 0.7,     // "ศัตรูถูกผลักออกเล็กน้อย"
        duration: 1.6,      // หมุนกี่วินาที = จนจบคลิป (animLen - at) — เดิม 3 ตอนยังไม่มีคลิป
        // 5 ดอก x 0.5 วิ ต้องใช้ 2.0 วิ แต่ท่าหมุนยาว 1.6 -> วงดาเมจ (และวง particle) ตามตัวต่ออีกจนครบ ~2.05 วิ
        //   (ผู้ใช้เลือก "ยืดดาเมจให้ครบ 5 ดอก" 12 ต.ค.)
        damageFor: 2.05,
    },
    s3: {
        cooldown: 50,       // (7 ต.ค.) ผู้ใช้: "สกิลสามคูลดาว 50 วิ" (เดิม 25)
        animLen: 1.5,       // ความยาวคลิป Skill-Axe-3
        at: 0.6,            // "สกิล 3 เล่นสกิลตอนวิที่ 0.60" = ฟาดถึงพื้น
        radius: 12,
        damage: 45,
        coreDamage: 55,     // "ศัตรูที่อยู่ตรงจุดฟาดจะได้รับ 55"
        coreRadius: 3,
    },
};

// ============ สกิล 1: ขวานดาวผ่า (ย่อ + ตี) ============
//  "สามารถขยับเปลี่ยนทิศทางได้" -> ไม่ล็อกการเดิน
defineSkill("axe1", {
    name: "ขวานดาวผ่า",
    variant: 1,
    cooldown: CFG.s1.cooldown,
    lock: false,
    async run(player) {
        const dim = player.dimension;
        const T = stopwatch();
        await waitUntil(T, CFG.s1.at);
        if (!stillCasting(player, "axe1")) return;
        const dir = V.flat(player.getViewDirection());
        const point = ahead(player.location, dir, CFG.s1.reach);

        fx(dim, "mb:axe_skill_2", { x: point.x, y: point.y + 0.2, z: point.z });
        groundCrack(dim, point, CFG.s1.radius * 0.5);
        shake(player, 0.25, 0.35);
        sfx(dim, "mb.axe1", point, { volume: 1 });

        for (const e of enemiesAround(dim, point, CFG.s1.radius, player.id)) {
            const d = V.len(V.sub(e.location, point));
            hit(player, e, d <= CFG.s1.coreRadius ? CFG.s1.coreDamage : CFG.s1.damage);
        }
        await waitUntil(T, CFG.s1.animLen);   // ค้างท่าจนจบคลิป
    },
});

// ============ สกิล 2: วงล้อดารา (ย่อ + กดค้าง) ============
//  "สามารถเดินได้ด้วย" -> ไม่ล็อกการเดิน
defineSkill("axe2", {
    name: "วงล้อดารา",
    variant: 2,
    cooldown: CFG.s2.cooldown,
    lock: false,
    async run(player) {
        const dim = player.dimension;
        const T = stopwatch();
        await waitUntil(T, CFG.s2.at);
        // ดาเมจต่อเนื่อง: ศัตรูที่ยืนอยู่ในวงโดนซ้ำได้เรื่อย ๆ (เดิมโดนตัวละครั้งเดียว)
        const canHit = hitGate();
        const count = new Map();                               // ดอกที่แต่ละตัวโดนไปแล้ว (ไม่เกิน CFG.s2.hits)
        // เต้นทุก 5 tick (เดิม 4): ประตูกันซ้ำ 10 tick ลงจังหวะพอดี -> ดอกที่ 0 / 0.5 / 1.0 / 1.5 / 2.0 วิ
        const STEP = 5;
        const steps = Math.floor((Math.max(CFG.s2.duration, CFG.s2.damageFor) * 20) / STEP) + 1;

        // ยังไม่มีเสียง: ไฟล์ที่ผู้ใช้ส่งมา (ขวานหมุน.mp3) เป็น .mp3 ซึ่ง Bedrock เล่นไม่ได้
        // ขอเป็น .ogg แล้วเพิ่มบรรทัดใน SOUNDS ของ tools/build_sounds.py

        for (let i = 0; i < steps; i++) {
            if (!stillCasting(player, "axe2")) return;
            const here = player.location;
            fx(dim, "mb:axe_skill_1", { x: here.x, y: here.y + 0.2, z: here.z });
            sfx(dim, "mb.axe2", here, { volume: 1 });
            for (const e of enemiesAround(dim, here, CFG.s2.radius, player.id)) {
                if ((count.get(e.id) ?? 0) >= CFG.s2.hits || !canHit(e.id)) continue;
                count.set(e.id, (count.get(e.id) ?? 0) + 1);
                hit(player, e, CFG.s2.damage);
                pushOut(e, here, CFG.s2.knockback, 0.15);
            }
            if (i < steps - 1) await wait(STEP / 20);
        }
        await waitUntil(T, CFG.s2.animLen);   // ค้างท่าจนจบคลิป (ปกติหมุนจบพอดีคลิปอยู่แล้ว)
    },
});

// ============ สกิล 3: ดาวถล่มพิภพ (ย่อ + กระโดด) ============
//  "ขยับเปลี่ยนทิศทางไม่ได้" -> ล็อกทั้งการเดินและกล้อง (ล็อกสั้น ๆ แค่ตอนฟาด)
//  ฟาดลงพื้นตรงที่ยืนอยู่ ตอนวินาทีที่ 0.6 ของคลิป
defineSkill("axe3", {
    name: "ดาวถล่มพิภพ",
    variant: 3,
    cooldown: CFG.s3.cooldown,
    lock: true,
    lockCamera: true,
    async run(player) {
        const dim = player.dimension;
        const T = stopwatch();
        await waitUntil(T, CFG.s3.at);
        if (!stillCasting(player, "axe3")) return;
        const point = player.location;

        // สามชั้นซ้อนกัน: วงหมุน + คลื่นแผ่ + ผงพุ่งออกจากจาน
        fx(dim, "mb:axe_skill_3_1", { x: point.x, y: point.y + 0.1, z: point.z });
        fx(dim, "mb:axe_skill_3_2", { x: point.x, y: point.y + 0.1, z: point.z });
        fx(dim, "mb:axe_skill_3_3", { x: point.x, y: point.y + 0.1, z: point.z });
        sfx(dim, "mb.axe1", point, { volume: 1 });
        groundCrack(dim, point, CFG.s3.radius * 0.45, 32);
        groundCrack(dim, point, CFG.s3.radius * 0.8, 40);
        shake(player, 0.8, 0.8);
        sfx(dim, "mb.axe3", point, { volume: 1 });

        for (const e of enemiesAround(dim, point, CFG.s3.radius, player.id)) {
            const d = V.len(V.sub(e.location, point));
            hit(player, e, d <= CFG.s3.coreRadius ? CFG.s3.coreDamage : CFG.s3.damage);
            pushOut(e, point, 1.2, 0.5);
        }

        // ค้างท่าจนจบคลิป (ล็อกเดิน+กล้องอยู่ตลอดคลิป)
        await waitUntil(T, CFG.s3.animLen);
    },
});
