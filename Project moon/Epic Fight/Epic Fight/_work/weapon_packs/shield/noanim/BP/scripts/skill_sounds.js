import { system } from "@minecraft/server";

/**
 * เสียงสกิลที่แพ็ก Epic Fight เล่นผ่านเลเยอร์อนิเมชั่น (RP mb_fx) — แพ็กนี้ไม่มีอนิเมชั่น -> เล่นจากสคริปต์ เวลาเดียวกัน
 * ตาราง = SKILL ใน tools/build_fx.py ของแพ็ก Epic Fight (เลขท่าสกิล -> [[วินาทีหลังเริ่ม, id เสียง]])  สร้างโดย tools/build_noanim.py
 * สกิลถูกตัดกลางคัน (ตาย/ออก/จบก่อน) -> เสียงที่ยังไม่ถึงเวลาไม่เล่น
 */
const SKILL_SOUNDS = {"25": [[0.0, "mb.na.sh_s1"]], "26": [[0.0, "mb.na.sh_s2"]], "27": [[0.0, "mb.s.sh_s3"], [1.45, "mb.s.sh_boom"]]};

export function playSkillSounds(player, variant, stillOn) {
    const cues = SKILL_SOUNDS[variant];
    if (!cues) return;
    for (const [t, id] of cues) {
        const run = () => {
            if (!player.isValid || !stillOn()) return;
            try { player.dimension.playSound(id, player.location); } catch { }
        };
        if (t <= 0) run();
        else system.runTimeout(run, Math.max(1, Math.round(t * 20)));
    }
}
