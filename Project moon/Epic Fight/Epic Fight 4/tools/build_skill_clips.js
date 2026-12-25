// แยกคลิปสกิลของผู้ใช้ออกเป็น 2 ชุด  ->  RP/animations/mb_skill_*.animation.json
//
//     node tools/build_skill_clips.js
//
//   ชุด "player"  = เฉพาะกระดูกของคนมายคราฟ (root/waist/body/head/แขน/ขา)
//                   ติด override_previous_animation: true เพื่อ "ล้างท่าเดิน/ท่ายืนของเกม"
//                   ก่อนทับ ไม่งั้น Bedrock จะเอาค่ามาบวกกัน = แขนเบี้ยว
//   ชุด "weapon"  = กระดูกที่เหลือทั้งหมด = กระดูกอาวุธ
//                   ไม่ติด override เพราะต้องบวกทับท่าถือของ attachable
//
// ทำไมไม่แก้ไฟล์ของผู้ใช้ตรง ๆ: Blockbench เขียนทับทั้งไฟล์ทุกครั้งที่ export
// -> export เสร็จให้รันไฟล์นี้ใหม่ทุกครั้ง
//
// =============================================================================
//  ผู้ใช้ต้องทำอะไร
// =============================================================================
//  1. เปิด โมเดลที่ใช้ทำอนเมชั่น.geo.json ใน Blockbench (มีทั้งโครงคนและจุดวางอาวุธ)
//  2. คีย์ท่า แล้วตั้งชื่อคลิปให้ลงท้ายตามนี้ (คำนำหน้าเป็นอะไรก็ได้ สคริปต์หาให้เอง)
//        axe-skill-1     axe-skill-2     axe-skill-3
//        dagger-skill-1  dagger-skill-2  dagger-skill-3
//        katana-skill-1  katana-skill-2  katana-skill-3
//  3. export animation ทับไฟล์
//        RP/animations/axe-skill.animation.json
//        RP/animations/dagger-skill.animation.json
//        RP/animations/katana-skill.animation.json
//  4. รัน node tools/build_skill_clips.js แล้ว python tools/check.py
//
//  คลิปไหนยังไม่ได้คีย์ก็ไม่เป็นไร สคริปต์ใส่ท่าเปล่าให้ก่อน เกมจะไม่ error
const fs = require('fs');
const path = require('path');

const ROOT = path.dirname(__dirname);
const ANIM = path.join(ROOT, 'Epic Fight', 'RP', 'animations');

// กระดูกของโมเดลผู้เล่น vanilla (geometry.humanoid.custom) — ที่เหลือถือว่าเป็นกระดูกอาวุธ
const PLAYER_BONES = new Set([
    'root', 'waist', 'body', 'head', 'hat', 'cape', 'jacket',
    'leftarm', 'rightarm', 'leftsleeve', 'rightsleeve', 'leftitem', 'rightitem',
    'leftleg', 'rightleg', 'leftpants', 'rightpants',
]);

// [ไฟล์ต้นทาง, ชื่อคลิปที่ผู้ใช้ตั้ง (ท้ายชื่อ), ชื่อที่จะใช้ในแพ็ก]
const WANT = [
    ['axe-skill.animation.json', 'axe-skill-1', 'axe_skill_1'],
    ['axe-skill.animation.json', 'axe-skill-2', 'axe_skill_2'],
    ['axe-skill.animation.json', 'axe-skill-3', 'axe_skill_3'],
    ['dagger-skill.animation.json', 'dagger-skill-1', 'dagger_skill_1'],
    ['dagger-skill.animation.json', 'dagger-skill-2', 'dagger_skill_2'],
    ['dagger-skill.animation.json', 'dagger-skill-3', 'dagger_skill_3'],
    ['katana-skill.animation.json', 'katana-skill-1', 'katana_skill_1'],
    ['katana-skill.animation.json', 'katana-skill-2', 'katana_skill_2'],
    ['katana-skill.animation.json', 'katana-skill-3', 'katana_skill_3'],
];

// คลิปที่ "bones ว่าง" เกมตีว่าไฟล์เสีย ("Required child ... not found")
// แล้วจะทิ้งคลิปอื่นในไฟล์เดียวกันทั้งหมดด้วย -> ใส่กระดูกหลอกที่ไม่มีอยู่ในโมเดลไหนเลย
const FILLER = { '__mb_none': { rotation: [0, 0, 0] } };
const empty = (o) => Object.keys(o).length === 0;

const players = {};
const weapons = {};
const report = [];

// ---- ซ่อมคลิปว่างในไฟล์ต้นทางก่อน (Blockbench สร้างคลิปเปล่าออกมาเป็น "bones": {}) ----
for (const file of new Set(WANT.map((w) => w[0]))) {
    const p = path.join(ANIM, file);
    if (!fs.existsSync(p)) continue;
    const raw = JSON.parse(fs.readFileSync(p, 'utf8'));
    let fixed = 0;
    for (const [id, clip] of Object.entries(raw.animations || {})) {
        if (clip && typeof clip === 'object' && empty(clip.bones || {})) {
            clip.bones = JSON.parse(JSON.stringify(FILLER));
            fixed++;
            report.push(`ซ่อม ${file} -> ${id} (คลิปว่าง จะทำให้คลิปอื่นในไฟล์หายทั้งหมด)`);
        }
    }
    if (fixed) fs.writeFileSync(p, JSON.stringify(raw, null, 2) + String.fromCharCode(10));
}

for (const [file, suffix, name] of WANT) {
    const p = path.join(ANIM, file);
    let clip = null;
    if (fs.existsSync(p)) {
        const src = JSON.parse(fs.readFileSync(p, 'utf8')).animations || {};
        // ชื่อคลิปที่ Blockbench ตั้งขึ้นกับชื่อโมเดล (animation.player.x / animation.unknown.x ...)
        // -> หาแบบ "ลงท้ายด้วย" แทน จะได้ไม่ต้องสนคำนำหน้า
        const key = Object.keys(src).find((k) => k === suffix || k.endsWith('.' + suffix));
        if (key) clip = src[key];
        else report.push(`   ${name.padEnd(16)} ยังไม่มีคลิปชื่อลงท้าย "${suffix}" ใน ${file}`);
    } else {
        report.push(`   ${name.padEnd(16)} ยังไม่มีไฟล์ ${file}`);
    }

    const pb = {}, wb = {};
    for (const [bone, track] of Object.entries((clip && clip.bones) || {})) {
        (PLAYER_BONES.has(bone.toLowerCase()) ? pb : wb)[bone] = track;
    }
    const base = {};
    if (clip && clip.animation_length !== undefined) base.animation_length = clip.animation_length;
    const loop = clip && clip.loop !== undefined ? clip.loop : 'hold_on_last_frame';

    const pdef = Object.assign({}, base, { loop, bones: empty(pb) ? FILLER : pb });
    if (!empty(pb)) pdef.override_previous_animation = true;
    players[`animation.mb.${name}`] = pdef;
    weapons[`animation.mb.${name}_w`] = Object.assign({}, base, {
        loop,
        bones: empty(wb) ? FILLER : wb,
    });

    const n = Object.keys(pb).length, m = Object.keys(wb).length;
    if (clip) {
        report.push(`   ${name.padEnd(16)} คน ${String(n).padStart(2)} bone   อาวุธ ${String(m).padStart(2)} bone` +
            (n + m === 0 ? '   <-- คลิปยังว่าง ยังไม่ได้คีย์อะไรเลย' : ''));
    }
}

const head = { format_version: '1.8.0' };
fs.writeFileSync(path.join(ANIM, 'mb_skill_player.animation.json'),
    JSON.stringify(Object.assign({}, head, { animations: players }), null, 2) + '\n');
fs.writeFileSync(path.join(ANIM, 'mb_skill_weapon.animation.json'),
    JSON.stringify(Object.assign({}, head, { animations: weapons }), null, 2) + '\n');

console.log(report.join('\n'));
console.log(`\nเขียน mb_skill_player (${Object.keys(players).length} คลิป) + mb_skill_weapon (${Object.keys(weapons).length} คลิป)`);
