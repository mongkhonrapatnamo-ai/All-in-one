// =====================================================================
//  CONFIG — ตัวเลขทั้งหมดปรับได้ที่ไฟล์นี้ไฟล์เดียว
//  level = ระดับตามชื่อเอฟเฟกต์ใน Minecraft (V = 5) สคริปต์แปลงเป็น amplifier ให้เอง
// =====================================================================

// ไอเทมเดียวจบ — รวม Aegis / Sanctuary / Soul มาไว้ในโล่อันนี้แล้ว
// (ต้องตรงกับ BP/items/mb_shield.json และ RP/attachables/mb_shield.entity.json)
export const ITEM = "mb:mb_shield";

// ---------------------------------------------------------------------
//  ปุ่มกด -> สกิล
//  ตัวจับปุ่มอยู่ที่ BP/animation_controllers/mb_shield.ac.json (ติด tag mbs_k1..k3)
//    skill1 = ย่อ + ตี
//    skill2 = ย่อ + กดใช้ค้าง (คลิกขวาค้าง)
//    skill3 = ย่อ + กระโดด
//  อยากสลับสกิลก็สลับค่าในตารางนี้ได้เลย ค่าที่ใส่ได้: "aegis" / "sanctuary" / "soul"
//  (ใส่ null = ปิดปุ่มนั้น)
// ---------------------------------------------------------------------
export const BINDINGS = {
  skill1: "aegis",
  skill2: "sanctuary",
  skill3: "soul",
};

// ---------------------------------------------------------------------
//  กางโล่ = "ย่อค้างไว้ขณะถือโล่"
//  กันดาเมจจริงด้วย world.beforeEvents.entityHurt (ยกเลิกดาเมจตรง ๆ)
//  ไม่ใช่ Resistance เลย -> กันได้ 100% จริง และไม่ไปกวนเอฟเฟกต์ของสกิล
//  (ต้องใช้ @minecraft/server 2.x ขึ้นไป — ดู dependencies ใน manifest.json)
// ---------------------------------------------------------------------
export const GUARD = {
  enabled: true,       // เปิดระบบกัน (ไม่มีอนิเมชันกางโล่แล้ว)

  // ท่ากางโล่ — เปิดได้ทั้งสองแบบพร้อมกัน
  bySneak: true,       // ย่อค้าง = กางโล่
  byUse: true,         // คลิกขวาค้าง = กางโล่ (เหมือนโล่ vanilla เป๊ะ ๆ)

  reduction: 1.0,      // 1.0 = กันหมด / 0.6 = กันได้ 60% แล้วโดน 40%
  frontOnly: true,     // true = กันเฉพาะที่มาจากด้านหน้า (เหมือนโล่จริง) / false = กันรอบตัว
  frontDot: 0.0,       // ความกว้างของ "ด้านหน้า": 0 = 180 องศา, 0.5 = 120, 0.71 = 90
  warmupSec: 0.25,     // ต้องกางค้างนานเท่านี้ก่อนโล่ถึงจะกันได้ (โล่ vanilla = 0.25)
  mainhandOnly: false, // false = ถือโล่มือไหนก็กางได้ / true = ต้องอยู่มือขวาเท่านั้น
  slow: 0,             // Slowness ระดับ... ตอนกางโล่ (0 = ไม่ช้าลง — คลิกขวาค้างก็ช้าอยู่แล้วจาก use_modifiers)

  negateKnockback: true, // กันได้แล้วไม่กระเด็น (โล่จริงยืนนิ่ง)
  extinguish: true,      // กันสำเร็จแล้วดับไฟที่ติดตัวด้วย
  sound: "item.shield.block",
  pushAttacker: 0.4,     // ผลักคนที่เข้ามาตีตอนกางโล่ (0 = ปิด)

  // ---------------------------------------------------------------
  //  ดาเมจที่ "โล่จริงกันได้" เท่านั้น — นอกลิสต์นี้ทะลุโล่หมด
  //  ตกที่สูง / ไฟ / ลาวา / จมน้ำ / หนาม / ฟ้าผ่า / ยาพิษ / เสียงกรีดของ warden
  //  ล้วนทะลุโล่ใน Minecraft จริง ถ้าไม่กรองตรงนี้จะกลายเป็นชุดเกราะอมตะ
  //  ชื่อทั้งหมดมาจาก enum EntityDamageCause
  // ---------------------------------------------------------------
  blockable: [
    "entityAttack",     // ตีประชิด
    "projectile",       // ธนู ตรีศูล ลูกไฟ หิมะ
    "entityExplosion",  // ครีปเปอร์ / ghast
    "blockExplosion",   // TNT / bed
    "ramAttack",        // แพะพุ่งชน
    "charging",         // มอนพุ่งใส่
  ],

  // ตัวที่ "ทุบโล่หลุด" — กันไม่ให้กางค้างแล้วอมตะ (เหมือนขวานงัดโล่ใน vanilla)
  breaker: {
    enabled: true,
    axe: true,         // คนถือขวานตีใส่ = โล่หลุด
    types: ["minecraft:vindicator", "minecraft:piglin_brute", "minecraft:warden"],
    downSec: 5,        // โล่กางไม่ได้กี่วินาทีหลังหลุด
    sound: "random.break",
  },
};

// ---------------------------------------------------------------------
//  แถบข้อความบนหัว (action bar)
//  โชว์คูลดาวน์ของทั้งสามสกิลตอนย่อถือโล่ เพราะไอเทมเดียวโชว์แถบคูลดาวน์บน hotbar ไม่ได้
// ---------------------------------------------------------------------
export const HUD = {
  enabled: true,
  // โชว์ตอนถือโล่ — แค่ชื่อสกิล + คูลดาวน์ (วิธีใช้อยู่ที่ display name ของไอเทม)
  labels: { aegis: "Aegis", sanctuary: "Sanctuary", soul: "Soul" },
};

// วิธีทำดาเมจใส่มอน
//  "bypass" = cause void (ข้ามเกราะ แต่ไม่นับว่าผู้เล่นฆ่า อาจไม่ได้ XP/ดรอปบางอย่าง)
//  "credit" = cause entityAttack + ระบุผู้เล่นเป็นคนทำ (นับ kill แต่โดนเกราะมอนลดดาเมจ)
export const DAMAGE_MODE = "bypass";

// ใครคือ "ศัตรู" ที่สกิลมีผลด้วย
export const ENEMY_FAMILIES = ["monster"]; // family ที่ต้องมี
export const ENEMY_TYPES = [];             // เพิ่มมอนตาม typeId เช่น "minecraft:silverfish" หรือปรสิตของร้าน
export const EXCLUDE_TYPES = [];           // มอนที่ไม่ให้สกิลมีผล เช่น บอส "minecraft:ender_dragon"

export const DEBUG = false; // true = ส่งข้อความ debug เข้าแชท

// แถบคูลดาวน์บน hotbar — ปิดไว้ เพราะตอนนี้เป็นไอเทมเดียวสามสกิล
// แถบเดียวโชว์สามคูลดาวน์พร้อมกันไม่ได้ เลยไปโชว์บน action bar แทน (ดู HUD ข้างบน)
export const HOTBAR_COOLDOWN = false;

// พาร์ติเคิลของเกมเดิม (ใช้ชั่วคราว ถ้าอยากได้สีตรงเป๊ะต้องทำ particle เองใน resource pack)
export const PARTICLE = {
  aegis: "minecraft:basic_flame_particle",
  sanctuary: "minecraft:blue_flame_particle",
  soul: "minecraft:dragon_breath_trail",
  guard: "minecraft:critical_hit_emitter",
};

// ---------------------------------------------------------------------
// ล้าง Debuff ให้ผู้เล่นที่อยู่ใต้สกิล (Aegis / Sanctuary วงใน / Soul)
// ---------------------------------------------------------------------
export const CLEANSE = {
  enabled: true,
  effects: [
    "poison", "fatal_poison", "wither", "weakness", "slowness", "mining_fatigue",
    "blindness", "hunger", "nausea", "levitation", "darkness",
    "bad_omen", "raid_omen", "trial_omen", "infested", "oozing", "weaving", "wind_charged",
  ],
};

// ---------------------------------------------------------------------
export const AEGIS = {
  name: "Aegis Reversal",
  duration: 10,              // วิ ช่วงที่โล่ทำงาน (ล้างดีบัพต่อเนื่อง)
  cooldown: 120,             // วิ
  radius: 5,                 // บล็อก (มอน/ผู้เล่นที่ได้ผลตอนกด ตรวจครั้งเดียว)
  blastRadius: 20,           // ระเบิดผลักตอนจบ (ไม่มีดาเมจ)
  knock: { h: 1.2, v: 0.35 },
  endKnock: { h: 1.6, v: 0.4 },
  playerFx: [{ id: "resistance", level: 5 }],  // ผู้เล่นในวงตอนกด
  playerFxSec: 20,           // Resistance V อยู่ 20 วิ (นานกว่าช่วงสะท้อน 10 วิ)
  mobFx: [{ id: "weakness", level: 2 }, { id: "wither", level: 5, particles: true }], // มอนในวงตอนกด
  mobFxSec: 10,
};

export const SANCTUARY = {
  name: "Temporal Sanctuary",
  duration: 10,
  cooldown: 180,
  inner: 10,
  outer: 15,                 // วงนอก = 10-15 บล็อก
  fxSec: 2,                  // อายุเอฟเฟกต์ที่ให้ซ้ำทุก 1 วิ
  freezeSec: 3,
  // หมายเหตุ: Resistance III ใน Minecraft ลด 60% (II = 40%)
  playerFx: [{ id: "resistance", level: 3 }, { id: "speed", level: 2 }, { id: "haste", level: 2 }],
  innerMobFx: [{ id: "slowness", level: 6 }, { id: "weakness", level: 3 }], // "Slowness Vl (ฟรีซ)" ตีความเป็น VI (ถ้าหมายถึง IV เปลี่ยน level เป็น 4)
  outerMobFx: [{ id: "slowness", level: 3 }],
  freezeFx: [{ id: "slowness", level: 6 }],
};

export const SOUL = {
  name: "Soul Symbiosis",
  duration: 20,
  cooldown: 180,
  radius: 12,
  maxTargets: 6,
  blastRadius: 15,
  blastBase: 50,             // HP คงที่ (50 = 25 หัวใจ)
  blastPerLink: 0,           // HP เพิ่มต่อเพื่อนที่ถูกลิงก์ (0 = ปิด)
  friendFx: [{ id: "resistance", level: 2 }, { id: "regeneration", level: 6 }],
  casterFx: [
    { id: "resistance", level: 2 }, { id: "regeneration", level: 6 },
    { id: "absorption", level: 2 }, { id: "slowness", level: 1 }, // slowness = ข้อเสียของสกิล
  ],
  blastMobFx: [{ id: "wither", level: 5, particles: true }],
  blastMobFxSec: 20,
};
