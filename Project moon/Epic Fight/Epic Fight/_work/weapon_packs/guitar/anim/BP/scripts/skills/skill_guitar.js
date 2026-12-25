import { system } from "@minecraft/server";
import { defineSkill, stillCasting } from "../core";
import { V, fx, sfx, enemiesAround, hit, pushOut, shake, mv, stopwatch, waitUntil, wait, detach } from "../util";

/**
 * Guitasyckle (mb:guitasyckle) — กีตาร์เคียว ของ Milana Fleur Duboiris — 8 ต.ค. 2026 (tools/build_weapons5.py)
 * โจทย์: weapons5 + prompt/2/.../soulhope__.docx
 *   ชุดท่า = ขวาน (Guitar-Move / Guitar-Attack สำเนาท่าขวาน — ไม้ 3 ฟาดพื้นแบบขวาน combo.js) / ตีธรรมดา 20
 *   สกิล 1 ริฟฟ์วงโค้ง   Sneak + Click  ฟาดเป็นวงโค้งข้างหน้า                     ดาเมจ 35            CD 25
 *   สกิล 2 เบสกระแทก     Sneak + Hold   ตัวอักษรเบส (ตัวโน้ต) กระแทกพื้น 5 วิ   ตัวโน้ตละ 25        CD 25
 *   สกิล 3 คลื่นเสียง    Sneak + Jump   เหวี่ยงเคียวเป็นวงกว้าง ปล่อยคลื่นเสียง 4 วิ  คลื่นละ 25    CD 45
 * ท่าสกิล = Skill-Guitar-1..3 (mb:skill 19/20/21) — ตั้งต้นเป็นสำเนาท่าสกิลขวาน (ผู้ใช้ทำท่าเองใน guitar-model.bbmodel)
 *   เวลาทุกตัวใน CFG = วินาทีในคลิป — ทำท่าใหม่แล้วจังหวะเปลี่ยน ต้องแก้ตรงนี้ตาม (animLen = ความยาวคลิป)
 * particle (zip ในโจทย์): shadow:riff_ink_* (สกิล 1 รอยหมึกวงโค้ง ±80° รัศมี ~7 อ่าน dir_x/dir_z)
 *   shadow:riff_sigil_* (สกิล 2 ตราตัวโน้ตกระแทกพื้น ขนาด ~10) / shadow:riff_spec_* (สกิล 3 แท่งคลื่นเสียง + โน้ต + รอยเหวี่ยง)
 * เสียง: ยังไม่มีไฟล์ในโจทย์ -> ใช้เสียงโน้ตของเกม (note.bass / note.guitar / note.bassattack)
 *   (18 ต.ค.) ผู้ใช้: "ลดเสียงเคียวกีต้าลงมา 50%" -> volume ทุกตัวในไฟล์นี้ครึ่งเดียว / เสียงตีปกติ = fx_gt_* (tools/build_fx.py)
 * (19 ต.ค. ดึก) ลองใช้เสียงสกิลของผู้ใช้ (ชุด snow) -> (20 ต.ค.) ผู้ใช้: "ส่วนกีต้า เอาเสียงเดิมกลับมาหน่อย ไม่ต้องใช้เสียงใหม่"
 *   -> เสียงโน้ตของเกมแบบเดิม (ดังครึ่งเดียวตาม 18 ต.ค.) เล่นตรงจังหวะดีดของท่าใหม่ / mb_fx fx_skill_19-21 ไม่มีเสียงแล้ว
 * (19 ต.ค. ดึก) ท่าสกิลใหม่ของผู้ใช้ (guitar-model.bbmodel): สกิล 1 หมุนตัวฟาด 0.7 / สกิล 2 ยืนดีดกีตาร์ตัวที่ 2 (bone) 5 ครั้ง /
 *   สกิล 3 หันหน้าดีด 4 ครั้ง — ดีดที่ 0.35 + ทุก 1 วิ / สกิล 2-3 ล็อกอยู่กับที่จนจบท่า / particle ขาวเพิ่ม (tools/build_guitar_fx.py)
 *   กีตาร์ตัวที่ 2 (bone ใต้ PBody1) โชว์เฉพาะสกิล 2-3 (RC part_visibility — tools/build_weapons5.py PART_VIS)
 */
const CFG = {
    s1: {
        cooldown: 25,
        animLen: 1.45,      // ความยาวคลิป Skill-Guitar-1 (19 ต.ค. ท่าใหม่ของผู้ใช้: หมุนตัวรอบ 0.2-0.8 / ตวัดแรงสุด 0.7-0.8) — (21 ต.ค.) ผู้ใช้ตัดท้าย 2.0 -> 1.45 (เดิมค้าง 0.55 วิ)
        swirlAt: 0.2,       // เริ่มหมุนตัว -> ละอองขาวหมุนรอบตัว (mb:gt_s1_swirl / mist)
        at: 0.7,            // ฟาด (ตวัดแรงสุดในท่า / เสียงกระแทกในไฟล์ 0.68) — เดิม 0.55
        damage: 35,
        radius: 7.5,        // รอยหมึก riff_ink_stroke รัศมี 7.1
        arc: 80,            // ±80° ข้างหน้า (เท่ารอยหมึก)
        height: 4,
    },
    s2: {
        cooldown: 25,
        animLen: 5.45,      // ความยาวคลิป Skill-Guitar-2 (19 ต.ค. ท่าใหม่: ยืนดีดกีตาร์ตัวที่ 2 "bone" 5 ครั้ง) — ล็อกอยู่กับที่จนจบท่า
        at: 0.35,           // ดีดครั้งแรก (แขนตีลงสุดในท่า 0.35 / 1.35 / 2.35 / 3.35 / 4.35) — เดิม 0.5
        notes: 5,           // "ระยะเวลา 5 วิ" = ตัวโน้ตทุก 1 วิ 5 ครั้ง
        every: 1.0,
        damage: 25,         // "damage (ตัวโน้ตละ) 25"
        radius: 8,          // ตราตัวโน้ตกว้าง ~10 (riff_sigil_stamp)
        height: 4,
    },
    s3: {
        cooldown: 45,
        animLen: 4.45,      // ความยาวคลิป Skill-Guitar-3 (19 ต.ค. ท่าใหม่: หันหน้า แล้วดีด 4 ครั้ง) — ล็อกอยู่กับที่ หันกล้องได้
        at: 0.35,           // ดีดครั้งแรก (0.35 / 1.35 / 2.35 / 3.35) — เดิม 0.5
        waves: 4,           // "ระยะเวลา 4 วิ" = คลื่นทุก 1 วิ 4 ครั้ง
        every: 1.0,
        damage: 25,         // "damage (คลื่นละ) 25"
        reach: 12,
        arc: 70,            // เหวี่ยงวงกว้าง ±70°
        height: 5,
    },
};

/** อยู่ในพัดข้างหน้าไหม (มุม ±arc องศา รัศมี r) */
function inArc(origin, dir, loc, r, arc, height) {
    const dx = loc.x - origin.x, dz = loc.z - origin.z, dy = loc.y - origin.y;
    const d = Math.hypot(dx, dz);
    if (d > r || dy < -2 || dy > height) return false;
    if (d < 1.2) return true;
    const cos = (dx * dir.x + dz * dir.z) / d;
    return cos >= Math.cos(arc * Math.PI / 180);
}

// (20 ต.ค. บ่าย) ผู้ใช้: "ปรับแต่งเสียงของสกิล 2 3 ของกีต้าให้หน่อย" — ยังเป็นเสียงโน้ตของเกม (ผู้ใช้ไม่เอาเสียงใหม่) แต่เล่นเป็นเพลง:
//   เดิม pitch 0.5 + i*0.12 ไม่ตรงโน้ต (เพี้ยน) -> ตั้งตามครึ่งเสียงแบบ note block (n 0-24 = pitch 0.5-2.0, n 12 = 1.0)
//   สกิล 2 เบสกระแทก: เบส power chord (ราก + คู่ 5 + ตีกลองเบส note.bd) ไล่ A A C D แล้วจบ A สูงหนักสุด
//   สกิล 3 คลื่นเสียง: ตีคอร์ดกีตาร์แบบกวาด (โน้ต 3 ตัวห่างกัน 1 tick) Am - F - C - G + เบสราก / คลื่นสุดท้ายมีเสียงระฆังใส
//   ดังไม่เกิน 0.45 ต่อเสียง (กีตาร์ลดครึ่งตามที่ผู้ใช้สั่ง 18 ต.ค.) — แก้โน้ต/ความดังได้ที่ RIFF_S2 / CHORD_S3
// (23 ต.ค.) เสียงสกิลชุดใหม่ (ไฟล์ของผู้ใช้ เรียงตรงจังหวะท่า) เล่นจาก mb_fx fx_skill_19-21 -> ปิดเสียงโน้ตของเกม (true = กลับไปใช้แบบเดิม)
const NOTE_SFX = false;
const NOTE = (n) => Math.pow(2, (Math.max(0, Math.min(24, n)) - 12) / 12);   // n ครึ่งเสียงแบบ note block 0-24 (0 = F#, 3 = A, 6 = C, 8 = D, 11 = F, 13 = G)
const RIFF_S2 = [3, 3, 6, 8, 15];                            // ราก 5 จังหวะ: A A C D A(สูง)
const CHORD_S3 = [                                           // [ราก, โน้ตคอร์ด 3 ตัว (กวาดขึ้น)]
    [3, [3, 6, 10]],      // Am  (A C E)
    [11, [6, 11, 15]],    // F   (C F A)
    [6, [6, 10, 13]],     // C   (C E G)
    [13, [5, 8, 13]],     // G   (B D G)
];

/** เล่นเสียงตอนนี้ หรือหน่วงไว้ d tick (ตำแหน่งเดิม) */
function note(dim, o, id, volume, n, d = 0) {
    const play = () => sfx(dim, id, o, { volume, pitch: NOTE(n) });
    if (d > 0) {
        try { system.runTimeout(play, d); } catch { play(); }
    } else play();
}

function soundS2(dim, o, i, last) {
    const r = RIFF_S2[i % RIFF_S2.length];
    note(dim, o, "note.bass", 0.45, r);                   // ราก
    note(dim, o, "note.bass", 0.3, r + 7);                // คู่ 5 (power chord)
    note(dim, o, "note.bd", last ? 0.45 : 0.35, 6);       // กลองเบส = เสียงกระแทกพื้น
    note(dim, o, "note.bassattack", 0.3, r + 12, 1);      // ดีดตามนิดนึง (เสียงเดิมของสกิลนี้)
    if (last) {
        note(dim, o, "note.bass", 0.35, r - 12 >= 0 ? r - 12 : r, 0);   // จังหวะสุดท้าย: เบสต่ำเพิ่มให้หนัก
        note(dim, o, "note.snare", 0.3, 12, 2);
    }
}

function soundS3(dim, o, i, last) {
    const [root, chord] = CHORD_S3[i % CHORD_S3.length];
    note(dim, o, "note.bass", 0.4, root);                 // เบสราก
    chord.forEach((n, k) => note(dim, o, "note.guitar", 0.42, n, k));   // กวาดคอร์ด 3 ตัว ห่างกัน 1 tick
    note(dim, o, "note.hat", 0.2, 12, 0);                 // เสียงดีดสาย (หัวจังหวะ)
    if (last) note(dim, o, "note.chime", 0.3, chord[2] + 12 <= 24 ? chord[2] + 12 : chord[2], 3);
}

// (19 ต.ค. ดึก) particle สีขาวเพิ่ม (tools/build_guitar_fx.py) — ปล่อยที่จุดในโลก = อยู่กับที่ ไม่ตามตัว
const FX_S1_SPIN = ["mb:gt_s1_swirl", "mb:gt_s1_mist"];                       // ละอองขาวหมุนรอบตัวตอนเริ่มหมุน
const FX_S1_HIT = ["mb:gt_s1_dust", "mb:gt_s1_glint"];                        // ละอองขาวแตกออกตอนฟาด
const FX_AURA = ["mb:gt_aura_ring", "mb:gt_aura_rise", "mb:gt_aura_flash"];   // สกิล 2: aura ขาวพุ่งออกรอบตัว ทุกจังหวะดีด
const FX_AURA_DIR = ["mb:gt_aura_flash", "mb:gt_aura_wave", "mb:gt_aura_cone"]; // สกิล 3: aura ขาวพุ่งไปทางที่หัน (dir_x / dir_z)

defineSkill("guitar1", {
    name: "ริฟฟ์วงโค้ง",
    variant: 19,
    cooldown: CFG.s1.cooldown,
    lock: true,
    async run(player) {
        const dim = player.dimension;
        const c = CFG.s1;
        const T = stopwatch();
        await waitUntil(T, c.swirlAt);
        if (!stillCasting(player, "guitar1")) return;
        for (const id of FX_S1_SPIN) fx(dim, id, player.location);
        await waitUntil(T, c.at);
        if (!stillCasting(player, "guitar1")) return;
        const dir = V.flat(player.getViewDirection());
        const o = player.location;
        const dv = mv({ dir_x: dir.x, dir_z: dir.z });
        for (const id of ["shadow:riff_ink_stroke", "shadow:riff_ink_drops", "shadow:riff_ink_pools"]) fx(dim, id, o, dv);
        for (const id of FX_S1_HIT) fx(dim, id, o);
        if (NOTE_SFX) sfx(dim, "note.bassattack", o, { volume: 0.5, pitch: 0.8 });     // (20 ต.ค.) เสียงเดิมกลับมา (ผู้ใช้: ไม่ต้องใช้เสียงใหม่)
        if (NOTE_SFX) sfx(dim, "note.guitar", o, { volume: 0.5, pitch: 0.6 });
        shake(player, 0.25, 0.3);
        for (const e of enemiesAround(dim, o, c.radius + 1, player.id)) {
            if (!inArc(o, dir, e.location, c.radius, c.arc, c.height)) continue;
            hit(player, e, c.damage);
            pushOut(e, o, 0.7, 0.25);
        }
    },
});

defineSkill("guitar2", {
    name: "เบสกระแทก",
    variant: 20,
    cooldown: CFG.s2.cooldown,
    lock: true,
    async run(player) {
        const c = CFG.s2;
        const T = stopwatch();
        await waitUntil(T, c.at);
        if (!stillCasting(player, "guitar2")) return;
        // (18 ต.ค.) ผู้ใช้: "สกิลสอง มันจะไม่ตามตัว ให้ particle อยู่ตรงนั้นเลย" -> จุด/ทิศจำไว้ตอนดีดครั้งแรก ทุกครั้งตกที่เดิม (ดาเมจด้วย)
        // (19 ต.ค. ดึก) ท่าใหม่ยืนดีด 5 ครั้ง "ให้อยู่กับที่" -> ล็อกจนจบท่า (เดิมปลดล็อกหลังโน้ตแรก) + aura ขาวทุกจังหวะดีด
        const dim = player.dimension;
        const o = player.location;
        const dir = V.flat(player.getViewDirection());
        const dv = mv({ dir_x: dir.x, dir_z: dir.z });
        for (let i = 0; i < c.notes; i++) {
            if (i > 0) {
                await waitUntil(T, c.at + i * c.every);
                if (!stillCasting(player, "guitar2")) return;
            }
            for (const id of ["shadow:riff_sigil_stamp", "shadow:riff_sigil_burst", "shadow:riff_sigil_eq"]) fx(dim, id, o, dv);
            for (const id of FX_AURA) fx(dim, id, o);
            if (NOTE_SFX) soundS2(dim, o, i, i === c.notes - 1);   // (20 ต.ค. บ่าย) เบส power chord ตามโน้ต (RIFF_S2)
            for (const e of enemiesAround(dim, o, c.radius, player.id)) {
                const dy = e.location.y - o.y;
                if (dy < -2 || dy > c.height) continue;
                hit(player, e, c.damage);
                pushOut(e, o, 0.4, 0.35);
            }
        }
        await waitUntil(T, c.animLen);       // ยืนดีดจนจบท่า
    },
});

defineSkill("guitar3", {
    name: "คลื่นเสียง",
    variant: 21,
    cooldown: CFG.s3.cooldown,
    lock: true,
    async run(player) {
        const c = CFG.s3;
        const T = stopwatch();
        await waitUntil(T, c.at);
        if (!stillCasting(player, "guitar3")) return;
        // (19 ต.ค. ดึก) ผู้ใช้: "เหมือนสกิล 2 เลย แต่แค่หันหน้าแล้วปล่อย particle ไปตามที่หันได้" -> ทุกครั้งที่ดีด ใช้ทิศที่หันตอนนั้น
        //   ล็อกเดินจนจบท่า (หันกล้องได้)
        for (let i = 0; i < c.waves; i++) {
            if (i > 0) {
                await waitUntil(T, c.at + i * c.every);
                if (!stillCasting(player, "guitar3")) return;
            }
            const dim = player.dimension;
            const o = player.location;
            const dir = V.flat(player.getViewDirection());
            const dv = mv({ dir_x: dir.x, dir_z: dir.z });
            for (const id of ["shadow:riff_spec_swing", "shadow:riff_spec_bars", "shadow:riff_spec_notes"]) fx(dim, id, o, dv);
            for (const id of FX_AURA_DIR) fx(dim, id, o, dv);
            if (NOTE_SFX) soundS3(dim, o, i, i === c.waves - 1);   // (20 ต.ค. บ่าย) กวาดคอร์ด Am F C G (CHORD_S3)
            if (i === 0) shake(player, 0.3, 0.4);
            for (const e of enemiesAround(dim, o, c.reach + 1, player.id)) {
                if (!inArc(o, dir, e.location, c.reach, c.arc, c.height)) continue;
                hit(player, e, c.damage);
                pushOut(e, o, 0.6, 0.2);
            }
        }
        await waitUntil(T, c.animLen);       // ดีดจนจบท่า
    },
});
