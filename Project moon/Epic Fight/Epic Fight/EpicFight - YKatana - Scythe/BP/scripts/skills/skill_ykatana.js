import { world, system, EquipmentSlot } from "@minecraft/server";
import { defineSkill, stillCasting } from "../core";
import { V, fx, enemiesAround, hit, pushOut, shake, mv, stopwatch, waitUntil, wait, detach } from "../util";

/**
 * Yume Katana (mb:yume_katana) — 4 ต.ค. 2026 (tools/build_yume.py)
 * โจทย์: "E:\Project moon\Epic Fight\Epic Fight\yume + prompt\แบบพาทติเคิล.docx" — ใช้ตัวเลขชุด "อันใหม่"
 *   (5 ต.ค.) ชุดท่าของตัวเอง (YKatana-Move / YKatana-Nomal-Attack ถืออาวุธตลอด ไม่มีชุด 2) / คอมโบ/เสียงฟัน = คาตานะเดิม — ตีธรรมดา 20
 *   ถือดาบ: ติด hunger II + mining fatigue I ตลอด (ไม่ถือ = ถอด)
 *   สกิล 1 ปราณจันทรา ท่า 7    Sneak + Click  ฟันไปข้างหน้า 5 แฉก กว้าง 15 ยาว 15  ดาเมจ 25           CD 5
 *   สกิล 2 ปราณจันทรา ท่า 14   Sneak + Hold   ฟันรอบตัว ระยะ 20                      ดาเมจ 40           CD 20
 *   อัลติ  จันทร์ร่วง          Sneak + Jump   ชักดาบฟันรอบตัว 10 ครั้ง ครั้งละ 10 ระยะ 30
 *                                            แล้วได้บัพเบอร์เซิร์ก speed IV 6 วิ / jump boost V 10 วิ / strength I 20 วิ
 *                                            หลังใช้ติดมึนหัว (nausea) 5 วิ                                  CD 75
 *
 * ท่าสกิล = Skill-YKatana-1..3 (mb:skill 13/14/15) — (5 ต.ค.) ท่าต้นแบบของ Claude (tools/ykatana_skill_proto.py) ทำตามจังหวะข้างล่าง:
 *   ท่า 7: ง้างเหนือไหล่ขวา 0.25-1.2 -> 1.4 ก้าวพุ่งฟันลงตรงหน้า / ท่า 14: 0.45-0.75 หมุนฟันรอบตัว (0.6 วงแผ่) + ฟันรัว 4 ครั้งถึง 2.06
 *   อัลติ (รุ่น 3, 6 ต.ค.): 0.15-0.53 จับด้ามที่ปากฝัก -> 0.6 ชักฟันมือเดียว -> ฟันสองมือทุก 0.5 วิ หันรอบตัว (หน้า/ขวา/หลัง/หมุน/...)
 *     ถึง 5.1 ฟันลงปิด -> สะบัดดาบ มือซ้ายกลับจับฝัก (ฝักเหน็บเอวตลอด) — แก้ท่าต่อใน ykatana-model.bbmodel ได้
 *   เวลาทุกตัวใน CFG = วินาทีในคลิป Skill-YKatana-N — ทำท่าใหม่แล้วจังหวะเปลี่ยน ต้องแก้ตรงนี้ตาม (animLen = ความยาวคลิป)
 * เสียง: เลเยอร์ mb_fx (tools/build_fx.py: yk_s1..3 เล่นวิ 0 ของท่า) — จังหวะปล่อยท่าด้านล่างตั้งตรงจุดดังของไฟล์เสียง
 * particle: shadow:yakkyo_* (ท่า 7) / shadow:tenman_* (ท่า 14) / shadow:rakugetsu_* (อัลติ) จาก zip ในโจทย์
 *   yakkyo อ่าน variable.dir_x/dir_z = ทิศ + variable.lane 1..5 = แฉกที่ 1..5 (ไม่ส่ง lane = สุ่มแฉก) แผ่ออกไป 28 บล็อก/วิ ถึง 15
 *   tenman วงแผ่รอบตัว 28 บล็อก/วิ ถึง 20 (ปรับจาก 15 ให้ตรงระยะใหม่ — build_yume.py PARTICLE_PATCH)
 *   rakugetsu_slash / wisps อ่าน variable.slash 1..10 = รอยฟันที่ 1..10 (มุมไม่ซ้ำกัน)
 */
const CFG = {
    s1: {
        cooldown: 5,
        animLen: 2.35,      // ความยาวคลิป Skill-YKatana-1 (ท่าของผู้ใช้ 6 ต.ค.)
        at: 1.4,            // ปล่อยฟัน 5 แฉก = จุดดังหลักของเสียง (1moon.ogg ดังที่ 1.44)
        damage: 25,
        length: 15,         // "ยาว 15"
        width: 15,          // "กว้าง 15"
        height: 5,
        speed: 28,          // แฉกพุ่งออก 28 บล็อก/วิ (ตรงกับ yakkyo_*: emitter_age * 28 ถึง 15)
        lanes: 5,
    },
    s2: {
        cooldown: 20,
        animLen: 3.0,       // ความยาวคลิป Skill-YKatana-2 (2.ogg ยาว 3.4 ฟันรัวถึง ~2.5)
        at: 0.6,            // ปล่อยวงฟันรอบตัว (2.ogg ดังที่ 0.61)
        damage: 40,
        radius: 20,         // "ระยะ 20"
        height: 6,
        speed: 28,          // วงแผ่ 28 บล็อก/วิ (tenman_wave ที่ปรับแล้ว)
    },
    s3: {
        cooldown: 75,
        animLen: 5.83,      // ความยาวคลิป Skill-YKatana-3 (ท่าของผู้ใช้ 6 ต.ค. / อันติ.ogg ยาว 5.0)
        auraAt: 0.0,        // ออร่า/พระจันทร์/กลีบ รอบตัวตั้งแต่เริ่ม (rakugetsu_aura / orbit / petals / haze อยู่ ~5.5 วิ)
        // "ฟันด้วยความเร็วรอบ ๆ ตัว ฟัน 10 ครั้ง ครั้งละ 10" — ห่างกัน 0.5 วิ (= 10 tick: ถี่กว่านี้เกมกลืนดาเมจ ม็อบอมตะหลังโดนตี)
        slashAt: [0.6, 1.1, 1.6, 2.1, 2.6, 3.1, 3.6, 4.1, 4.6, 5.1],
        damage: 10,
        radius: 30,         // "ระยะ 30 บล็อก"
        height: 10,
        // บัพเบอร์เซิร์ก [id, amplifier (0 = ระดับ 1), วินาที] — ได้หลังฟันครบ
        buffs: [["speed", 3, 6], ["jump_boost", 4, 10], ["strength", 0, 20]],
        nausea: 5,          // "หลังใช้จะติดเอฟเฟกต์มึนหัว 5 วิ"
    },
    // "เวลาถือดาบ จะติดเอฟเฟกต์ hunger 2, Mining Fatigue 1" [id, amplifier]
    hold: [["hunger", 1], ["mining_fatigue", 0]],
};

/** อยู่ในกล่องข้างหน้าไหม: ระยะหน้า 0..fwd / ข้างละ halfW / สูงจากเท้า -1.5..height */
function inFront(origin, dir, loc, fwd, halfW, height) {
    const rx = loc.x - origin.x, rz = loc.z - origin.z, ry = loc.y - origin.y;
    const f = rx * dir.x + rz * dir.z;
    const s = rx * dir.z - rz * dir.x;
    return f >= -0.5 && f <= fwd && Math.abs(s) <= halfW && ry >= -1.5 && ry <= height;
}

/**
 * ดาเมจวิ่งตามหน้าคลื่น (ทุก 2 tick ขยายระยะออกไป) — ใครเข้าเขตโดนครั้งเดียว ตอนภาพแผ่ถึงตัวพอดี
 *   reach(front) = เงื่อนไขว่าตัวนี้อยู่ในเขตตอนหน้าคลื่นอยู่ที่ front ไหม
 */
async function sweep(player, origin, maxFront, speed, searchRadius, inside, onHit) {
    const dim = player.dimension;
    const already = new Set();
    const T = stopwatch();
    for (;;) {
        if (!player.isValid) return;
        const front = Math.min(maxFront, T() * speed);
        for (const e of enemiesAround(dim, origin, searchRadius, player.id)) {
            if (already.has(e.id) || !inside(e.location, front)) continue;
            already.add(e.id);
            onHit(e);
        }
        if (front >= maxFront) return;
        await wait(2 / 20);
    }
}

// ============ สกิล 1: ปราณจันทรา ท่า 7 (ย่อ + ตี) ============
//  ไทม์ไลน์: 0 เสียง (mb_fx) -> 1.4 ฟัน 5 แฉกไปข้างหน้า (yakkyo_*) + ดาเมจตามแฉกที่แผ่ออกไปถึง 15 (~0.54 วิ) -> ค้างท่าจน 2.1
defineSkill("ykatana1", {
    name: "ปราณจันทรา ท่า 7",
    variant: 13,
    cooldown: CFG.s1.cooldown,
    lock: true,
    async run(player) {
        const dim = player.dimension;
        const c = CFG.s1;
        const T = stopwatch();

        await waitUntil(T, c.at);
        if (!stillCasting(player, "ykatana1")) return;
        const dir = V.flat(player.getViewDirection());
        const origin = player.location;
        const dv = { dir_x: dir.x, dir_y: 0, dir_z: dir.z };
        for (let lane = 1; lane <= c.lanes; lane++) fx(dim, "shadow:yakkyo_spikes", origin, mv({ ...dv, lane }));
        for (const id of ["shadow:yakkyo_moons", "shadow:yakkyo_rings", "shadow:yakkyo_shards", "shadow:yakkyo_haze"]) {
            fx(dim, id, origin, mv(dv));
        }
        shake(player, 0.25, 0.35);
        const reach = Math.hypot(c.length, c.width / 2, c.height) + 1;
        await sweep(player, origin, c.length, c.speed, reach,
            (loc, front) => inFront(origin, dir, loc, front, c.width / 2, c.height),
            (e) => { hit(player, e, c.damage); pushOut(e, origin, 0.6, 0.2); });

        await waitUntil(T, c.animLen);
    },
});

// ============ สกิล 2: ปราณจันทรา ท่า 14 (ย่อ + กดค้าง) ============
//  ไทม์ไลน์: 0 เสียง -> 0.6 วงฟันรอบตัว (tenman_*) แผ่ถึง 20 ใน ~0.7 วิ ดาเมจ 40 ตอนวงถึงตัว -> ค้างท่าจน 3.0
defineSkill("ykatana2", {
    name: "ปราณจันทรา ท่า 14",
    variant: 14,
    cooldown: CFG.s2.cooldown,
    lock: true,
    async run(player) {
        const dim = player.dimension;
        const c = CFG.s2;
        const T = stopwatch();

        await waitUntil(T, c.at);
        if (!stillCasting(player, "ykatana2")) return;
        const origin = player.location;
        for (const id of ["shadow:tenman_wave", "shadow:tenman_blades", "shadow:tenman_swarm", "shadow:tenman_embers"]) {
            fx(dim, id, origin);
        }
        shake(player, 0.3, 0.4);
        await sweep(player, origin, c.radius, c.speed, c.radius + c.height,
            (loc, front) => {
                const dy = loc.y - origin.y;
                return dy >= -2 && dy <= c.height && Math.hypot(loc.x - origin.x, loc.z - origin.z) <= front;
            },
            (e) => { hit(player, e, c.damage); pushOut(e, origin, 0.9, 0.3); });

        await waitUntil(T, c.animLen);
    },
});

// ============ อัลติ: จันทร์ร่วง (ย่อ + กระโดด) ============
//  ไทม์ไลน์: 0 เสียง + ออร่า/พระจันทร์/กลีบรอบตัว -> 0.6..5.1 ฟัน 10 ครั้ง (rakugetsu_slash/wisps slash 1..10)
//            ทุกครั้งโดนทุกตัวในระยะ 30 ดาเมจ 10 -> 5.5 จบท่า: บัพเบอร์เซิร์ก + มึนหัว 5 วิ
defineSkill("ykatana3", {
    name: "จันทร์ร่วง",
    variant: 15,
    cooldown: CFG.s3.cooldown,
    lock: true,
    async run(player) {
        const dim = player.dimension;
        const c = CFG.s3;
        const T = stopwatch();

        await waitUntil(T, c.auraAt);
        if (!stillCasting(player, "ykatana3")) return;
        const origin = player.location;
        for (const id of ["shadow:rakugetsu_aura", "shadow:rakugetsu_orbit", "shadow:rakugetsu_petals", "shadow:rakugetsu_haze"]) {
            fx(dim, id, origin);
        }
        for (let i = 0; i < c.slashAt.length; i++) {
            await waitUntil(T, c.slashAt[i]);
            if (!stillCasting(player, "ykatana3")) return;
            const here = player.location;
            fx(dim, "shadow:rakugetsu_slash", here, mv({ slash: i + 1 }));
            fx(dim, "shadow:rakugetsu_wisps", here, mv({ slash: i + 1 }));
            for (const e of enemiesAround(dim, here, c.radius, player.id)) {
                const dy = e.location.y - here.y;
                if (dy < -3 || dy > c.height) continue;
                hit(player, e, c.damage);
            }
            shake(player, 0.12, 0.2);
        }

        await waitUntil(T, c.animLen);
        if (!player.isValid) return;
        for (const [id, amp, sec] of c.buffs) {
            // (7 ต.ค.) ผู้ใช้: ปรับ effect particle ของบัพยา -> ไม่โชว์ฟองยาวนรอบตัว (บัพยังได้ครบ ไอคอนยังขึ้นมุมจอ)
            try { player.addEffect(id, Math.round(sec * 20), { amplifier: amp, showParticles: false }); } catch { }
        }
        try { player.addEffect("nausea", Math.round(c.nausea * 20), { amplifier: 0, showParticles: false }); } catch { }
    },
});

// ============ ติดผลตอนถือ ============
//  hunger II + mining fatigue I เติมทุก 10 tick ครั้งละ 40 tick / เลิกถือ = ถอดเฉพาะของเรา (ระดับตรง + เหลือไม่เกิน 40 tick)
//  -> ยาจากที่อื่นที่ยาวกว่า/แรงกว่าไม่โดนถอดไปด้วย
const HOLD_TICKS = 40;
const holding = new Set();

function holdingKatana(player) {
    try {
        return player.getComponent("equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId === "mb:yume_katana";
    } catch {
        return false;
    }
}

system.runInterval(() => {
    for (const player of world.getPlayers()) {
        if (holdingKatana(player)) {
            for (const [id, amp] of CFG.hold) {
                try { player.addEffect(id, HOLD_TICKS, { amplifier: amp, showParticles: false }); } catch { }
            }
            holding.add(player.id);
        } else if (holding.has(player.id)) {
            holding.delete(player.id);
            for (const [id, amp] of CFG.hold) {
                try {
                    const ef = player.getEffect(id);
                    if (ef && ef.amplifier === amp && ef.duration <= HOLD_TICKS) player.removeEffect(id);
                } catch { }
            }
        }
    }
}, 10);

world.afterEvents.playerLeave.subscribe((e) => holding.delete(e.playerId));
