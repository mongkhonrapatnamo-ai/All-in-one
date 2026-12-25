import { system } from "@minecraft/server";

/**
 * เสียงสกิลที่แพ็ก Epic Fight เล่นผ่านเลเยอร์อนิเมชั่น (RP mb_fx) — แพ็กนี้ไม่มีอนิเมชั่น -> เล่นจากสคริปต์ เวลาเดียวกัน
 * ตาราง = SKILL ใน tools/build_fx.py ของแพ็ก Epic Fight (เลขท่าสกิล -> [[วินาทีหลังเริ่ม, id เสียง]])  สร้างโดย tools/build_noanim.py
 * สกิลถูกตัดกลางคัน (ตาย/ออก/จบก่อน) -> เสียงที่ยังไม่ถึงเวลาไม่เล่น
 */
const SKILL_SOUNDS = {"1": [[0.0, "mb.s.slish2"], [0.0, "mb.s.darknslash3"]], "7": [[0.0, "mb.s.kat0916"], [0.2, "mb.s.katdash"], [0.75, "mb.s.kat1"]], "8": [[0.0, "mb.s.kat1"], [0.3, "mb.s.kat2_2"]], "9": [[0.0, "mb.s.kat_slish2"], [1.4, "mb.s.sheathe"]], "12": [[0.0, "mb.na.ds_s3"]], "13": [[0.0, "mb.na.yk_s1"]], "14": [[0.0, "mb.na.yk_s2"]], "15": [[0.0, "mb.na.yk_s3"]], "19": [[0.0, "mb.na.gt_s1"]], "20": [[0.0, "mb.na.gt_s2"]], "21": [[0.0, "mb.na.gt_s3"]], "22": [[0.0, "mb.na.gs_s1"]], "23": [[0.0, "mb.na.gs_s2"]], "24": [[0.0, "mb.na.gs_s3"]], "25": [[0.0, "mb.na.sh_s1"]], "26": [[0.0, "mb.na.sh_s2"]], "27": [[0.0, "mb.s.sh_s3"], [1.45, "mb.s.sh_boom"]]};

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
