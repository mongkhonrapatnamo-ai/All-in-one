import { world, system, EquipmentSlot } from "@minecraft/server";
import { defineSkill, stillCasting } from "../core";
import { fx, sfx, enemiesAround, hit, pushOut, shake, stopwatch, waitUntil, wait, detach } from "../util";

/**
 * Gothic Sword (mb:gothic_sword) — 8 ต.ค. 2026 (tools/build_weapons5.py)
 * โจทย์: weapons5 + prompt/3/.../เก็บไว้ข้างหลังตรงช่องโล่.docx ("เก็บไว้ข้างลำตัว ช่องโล่" = ใส่มือซ้าย -> เหน็บเอวซ้าย)
 *   ชุดท่า = ของผู้ใช้ (Gothic-Move / Gothic-Attack) / ตีธรรมดา 20 (12 ต.ค. เดิม 15)
 *   (12 ต.ค.) ผู้ใช้ปรับ "สกิลของหมู": สกิล 1 Regen 10 วิ CD 20 / สกิล 2 Slowness + Strength 10 วิ / อันติ CD 60
 *   สกิล 1 พรแห่งรัตติกาล  Sneak + Click  ฟื้นเลือด 5 หัวใจ + Regeneration II 10 วิ ล้าง Poison / Wither / บัพลบ      CD 20
 *   สกิล 2 คลื่นพลังรอบตัว Sneak + Hold   โจมตีรอบตัว 50 + ศัตรู Slowness I 10 วิ / ผู้ใช้ Strength I 10 วิ        CD 25
 *   สกิล 3 พันธะแห่งวงเวท  Sneak + Jump   วงพลังใหญ่รอบตัว ตี 5 ครั้ง ครั้งละ 20 ห่าง ~2 วิ (รวม 100)
 *                                       ผู้ใช้ Resistance I + Regeneration I 10 วิ                                   CD 60
 * ท่าสกิล = Skill-Gothic-1..3 (mb:skill 22/23/24) — ตั้งต้นเป็นสำเนาท่าสกิลคาตานะ/คาตานะ Yume (ผู้ใช้ทำท่าเองใน gothic-model.bbmodel)
 *   เวลาทุกตัวใน CFG = วินาทีในคลิป — ทำท่าใหม่แล้วจังหวะเปลี่ยน ต้องแก้ตรงนี้ตาม
 * particle (zip ในโจทย์): shadow:pink_* (สกิล 1 วงรัศมี ~7 ไพ่/กากบาท/หัวใจ/หมู) / shadow:wave_* (สกิล 2 สนามคลื่น ~15 —
 *   ค้าง 10 วิเท่า slowness = ค่าเดิมใน zip — 12 ต.ค. คืนจาก 5) / shadow:pact_* (สกิล 3 วงเวท ~14 — ปรับค้าง 45 -> 10 วิ เท่าสกิล)
 * (19 ต.ค. ดึก) ผู้ใช้: "แก้เสียงของอาวุธพวกนี้ให้หน่อย แล้วก็ปรับให้ลดเสียงครึ่งนึง" -> เสียงสกิล = ไฟล์ของผู้ใช้ทั้งท่า (ดัง 0.5)
 *   เล่นจากท่า (RP mb_fx state fx_skill_N วิ 0 — tools/build_fx.py) — เสียงเกม (sfx) ในสกิลเอาออกแล้ว
 * (21 ต.ค.) ผู้ใช้: "ทำดาบหมูเสร็จแล้ว skill 1 3 ... ต้องปรับ particle ใหม่" (ท่าใหม่ใน gothic-model.bbmodel + zip s1pig / s3pig)
 *   สกิล 1: particle ชุดใหม่ shadow:xfount_circle (วงบนพื้น ~5.8) / xfount_pig (หมูลอยเหนือจุด 2.45) / xfount_orbit (ไพ่หมุนรอบ 3-7 บล็อก)
 *     ค้าง 8.4 วิ — xfount_orbit ในไฟล์ผู้ใช้ชื่อ rakugetsu_orbit ชนกับของคาตานะ Yume เลยเปลี่ยนชื่อ (tools/install_particles.py --rename)
 *     ท่าใหม่: ยกแขน 0.15-0.4 -> ปล่อยที่ 0.4 (เท่าเดิม)
 *   สกิล 3: pact_* ชุดใหม่ของผู้ใช้ (ไพ่/โดม/ละออง/หมู วงกว้างขึ้น ~10) ค้าง 10 วิเท่าเดิม / ท่าใหม่เข้าท่าเสร็จ 0.35 (เดิม 0.5)
 */
const CFG = {
    s1: {
        cooldown: 20,       // (12 ต.ค.) ผู้ใช้: "คูลดาวน์ 20 วินาที" (เดิม 30)
        animLen: 1.2,       // ความยาวคลิป Skill-Gothic-1 — (21 ต.ค. 23:00) ท่าใหม่ของผู้ใช้ 1.6 -> 1.2 (ปล่อยที่ 0.4 เท่าเดิม)
        at: 0.4,
        heal: 10,           // 5 หัวใจ = 10 แต้ม
        regen: [1, 10],     // Regeneration II 10 วิ [amplifier, วินาที] (12 ต.ค. เดิม 5)
        // "ล้าง Poison และ Wither ล้างบัพ" (บัพลบ)
        cleanse: ["poison", "wither", "fatal_poison", "slowness", "weakness", "mining_fatigue", "nausea",
                  "blindness", "hunger", "darkness", "levitation", "bad_omen", "infested", "oozing", "weaving", "wind_charged"],
    },
    s2: {
        cooldown: 25,
        animLen: 1.45,      // ความยาวคลิป Skill-Gothic-2 — (21 ต.ค.) ท่าใหม่ของผู้ใช้ 1.45 (ยกดาบ 0.15-0.35 ปัก 0.6 ค้าง 1.0) เดิม 3.0 = ค้างท้าย 1.55 วิ
        at: 0.6,
        damage: 50,
        radius: 12,         // สนามคลื่น wave_* (~15)
        height: 6,
        slow: [0, 10],      // ศัตรู Slowness I 10 วิ (12 ต.ค. เดิม 5)
        strength: [0, 10],  // ผู้ใช้ Strength I 10 วิ (12 ต.ค. เดิม 5)
    },
    s3: {
        cooldown: 60,       // (12 ต.ค.) ผู้ใช้: "คูลดาวน์ 60 วินาที" / "แก้คูลดาวน์อันติเป็น 60" (เดิม 90)
        animLen: 3.0,       // ความยาวคลิป Skill-Gothic-3 — (21 ต.ค. 23:00) ท่าใหม่ของผู้ใช้ 5.83 -> 3.0
        at: 0.35,           // วงเวทขึ้น (21 ต.ค. ท่าใหม่: ปักท่าที่ 0.25 นิ่งที่ 0.35 — เดิม 0.5)
        // (21 ต.ค. 23:00) ผู้ใช้: "ให้สกิล 3 ระยะเวลาของสกิลเป็น 6 วิ แล้วดาเมจก็โดนเร็วขึ้น"
        //   วงเวท + บัพ 6 วิ (เดิม 10) / ตีทุก 1 วิ 6 ครั้ง ครั้งละ 20 (เดิม ทุก 2 วิ 5 ครั้ง) — particle pact_* ค้าง 6 วิเท่ากัน
        // (23 ต.ค. 18:44) ผู้ใช้: "ดาบหมู เวลาของอัลตินาน 13 วินะคับ" -> วงเวท + บัพ 13 วิ / ตีทุก 1 วิ 13 ครั้ง ครั้งละ 20 เท่าเดิม (รวม 260)
        //   particle pact_* ค้าง 13 วิเท่ากัน
        // (23 ต.ค. 20:30) ผู้ใช้: "ลดครั้งดีกว่า 10 ครั้ง 13 วิ" -> 10 ครั้ง ห่าง 1.3 วิ (0 ... 11.7) ครั้งละ 20 = รวม 200
        duration: 13,
        hits: 10,
        every: 1.3,
        damage: 20,
        radius: 14,         // วงเวท pact_rim (~14)
        height: 8,
        buffs: [["resistance", 0, 13], ["regeneration", 0, 13]],
    },
};

const T20 = (s) => Math.round(s * 20);

defineSkill("gothic1", {
    name: "พรแห่งรัตติกาล",
    variant: 22,
    cooldown: CFG.s1.cooldown,
    lock: true,
    async run(player) {
        const c = CFG.s1;
        const T = stopwatch();
        await waitUntil(T, c.at);
        if (!stillCasting(player, "gothic1")) return;
        const dim = player.dimension;
        const o = player.location;
        // (21 ต.ค.) particle ชุดใหม่ของผู้ใช้ (s1pig) แทน pink_* เดิม
        for (const id of ["shadow:xfount_circle", "shadow:xfount_pig", "shadow:xfount_orbit"]) fx(dim, id, o);
        for (const id of c.cleanse) {
            try { player.removeEffect(id); } catch { }
        }
        try {
            const hp = player.getComponent("minecraft:health");
            if (hp) hp.setCurrentValue(Math.min(hp.effectiveMax, hp.currentValue + c.heal));
        } catch { }
        try { player.addEffect("regeneration", T20(c.regen[1]), { amplifier: c.regen[0], showParticles: false }); } catch { }
    },
});

defineSkill("gothic2", {
    name: "คลื่นพลังรอบตัว",
    variant: 23,
    cooldown: CFG.s2.cooldown,
    lock: true,
    async run(player) {
        const c = CFG.s2;
        const T = stopwatch();
        await waitUntil(T, c.at);
        if (!stillCasting(player, "gothic2")) return;
        const dim = player.dimension;
        const o = player.location;
        for (const id of ["shadow:wave_field", "shadow:wave_shock", "shadow:wave_crescent", "shadow:wave_cross",
                          "shadow:wave_comets", "shadow:wave_marks", "shadow:wave_motes", "shadow:wave_pigs", "shadow:wave_trail"]) fx(dim, id, o);
        shake(player, 0.35, 0.4);
        try { player.addEffect("strength", T20(c.strength[1]), { amplifier: c.strength[0], showParticles: false }); } catch { }
        for (const e of enemiesAround(dim, o, c.radius, player.id)) {
            const dy = e.location.y - o.y;
            if (dy < -2 || dy > c.height) continue;
            hit(player, e, c.damage);
            try { e.addEffect("slowness", T20(c.slow[1]), { amplifier: c.slow[0] }); } catch { }
            pushOut(e, o, 0.8, 0.3);
        }
    },
});

defineSkill("gothic3", {
    name: "พันธะแห่งวงเวท",
    variant: 24,
    cooldown: CFG.s3.cooldown,
    lock: true,
    async run(player) {
        const c = CFG.s3;
        const T = stopwatch();
        await waitUntil(T, c.at);
        if (!stillCasting(player, "gothic3")) return;
        const dim = player.dimension;
        const o = player.location;          // วงอยู่กับที่ ตรงที่ร่าย (particle ปล่อยที่จุดเดียว)
        for (const id of ["shadow:pact_rim", "shadow:pact_web", "shadow:pact_dome", "shadow:pact_cards",
                          "shadow:pact_cross", "shadow:pact_motes", "shadow:pact_pigs"]) fx(dim, id, o);
        for (const [id, amp, s] of c.buffs) {
            try { player.addEffect(id, T20(s), { amplifier: amp, showParticles: false }); } catch { }
        }
        // ตี c.hits ครั้ง ห่าง c.every วิ (21 ต.ค. 23:00: 6 ครั้ง ทุก 1 วิ) — ทำงานต่อหลังท่าจบ (ผู้ใช้เดินออกจากวงได้ วงยังอยู่)
        detach(async () => {
            for (let i = 0; i < c.hits; i++) {
                if (!player.isValid) return;
                for (const e of enemiesAround(dim, o, c.radius, player.id)) {
                    const dy = e.location.y - o.y;
                    if (dy < -3 || dy > c.height) continue;
                    hit(player, e, c.damage);
                }
                if (i < c.hits - 1) await wait(c.every);
            }
        });
    },
});

// ============ บัพตอนถือ ============
//  (21 ต.ค. 23:20) ผู้ใช้: "เวลาถือดาบหมูก็จะมีเอฟเฟ Speed 1 ติดตัวด้วย" (แบบเดียวกับ Dark Spear / คาตานะ Yume)
//  เติมทุก 10 tick ครั้งละ 40 tick / เลิกถือ = ถอดเฉพาะของเรา (ระดับตรง + เหลือไม่เกิน 40 tick) -> ยาจากที่อื่นที่ยาวกว่า/แรงกว่าไม่โดนถอด
const HOLD = [["speed", 0]];        // [id, amplifier] — 0 = ระดับ 1
const HOLD_TICKS = 40;
const holding = new Set();

function holdingGothic(player) {
    try {
        return player.getComponent("equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId === "mb:gothic_sword";
    } catch {
        return false;
    }
}

system.runInterval(() => {
    for (const player of world.getPlayers()) {
        if (holdingGothic(player)) {
            for (const [id, amp] of HOLD) {
                try { player.addEffect(id, HOLD_TICKS, { amplifier: amp, showParticles: false }); } catch { }
            }
            holding.add(player.id);
        } else if (holding.has(player.id)) {
            holding.delete(player.id);
            for (const [id, amp] of HOLD) {
                try {
                    const ef = player.getEffect(id);
                    if (ef && ef.amplifier === amp && ef.duration <= HOLD_TICKS) player.removeEffect(id);
                } catch { }
            }
        }
    }
}, 10);

world.afterEvents.playerLeave.subscribe((e) => holding.delete(e.playerId));
