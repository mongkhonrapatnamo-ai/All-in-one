// ของเกมที่สนามต้องมีเอง (ไม่มีไฟล์เกมให้โหลด): โครงผู้เล่น geometry.humanoid.custom · สกินวาดเอง · อนิเมชันผู้เล่นแบบเกม
// ตัวเลข/สูตรถอดจาก resource_pack ทางการ (models/entity/humanoid.custom.geo.json, animations/player*.animation.json)
// ย่อเหลือส่วนที่เห็นผลในสนาม — แอตแทชเอเบิลของแพ็กผูกกระดูกชื่อเดียวกัน (rightArm/rightItem/head/leftLeg …) จึงขยับตามแบบในเกม

const cube = (origin, size, uv, inflate) => ({ origin, size, uv, ...(inflate ? { inflate } : {}) });

export const HUMANOID = {
  id: "geometry.humanoid.custom", tw: 64, th: 64,
  bones: [
    { name: "root", pivot: [0, 0, 0] },
    { name: "waist", parent: "root", pivot: [0, 12, 0] },
    { name: "body", parent: "waist", pivot: [0, 24, 0], cubes: [cube([-4, 12, -2], [8, 12, 4], [16, 16])] },
    { name: "jacket", parent: "body", pivot: [0, 24, 0], cubes: [cube([-4, 12, -2], [8, 12, 4], [16, 32], 0.25)] },
    { name: "cape", parent: "body", pivot: [0, 24, 3] },
    { name: "head", parent: "body", pivot: [0, 24, 0], cubes: [cube([-4, 24, -4], [8, 8, 8], [0, 0])] },
    { name: "hat", parent: "head", pivot: [0, 24, 0], cubes: [cube([-4, 24, -4], [8, 8, 8], [32, 0], 0.5)] },
    { name: "rightArm", parent: "body", pivot: [-5, 22, 0], cubes: [cube([-8, 12, -2], [4, 12, 4], [40, 16])] },
    { name: "rightSleeve", parent: "rightArm", pivot: [-5, 22, 0], cubes: [cube([-8, 12, -2], [4, 12, 4], [40, 32], 0.25)] },
    { name: "rightItem", parent: "rightArm", pivot: [-6, 15, 1] },
    { name: "leftArm", parent: "body", pivot: [5, 22, 0], cubes: [cube([4, 12, -2], [4, 12, 4], [32, 48])] },
    { name: "leftSleeve", parent: "leftArm", pivot: [5, 22, 0], cubes: [cube([4, 12, -2], [4, 12, 4], [48, 48], 0.25)] },
    { name: "leftItem", parent: "leftArm", pivot: [6, 15, 1] },
    { name: "rightLeg", parent: "root", pivot: [-1.9, 12, 0], cubes: [cube([-3.9, 0, -2], [4, 12, 4], [0, 16])] },
    { name: "rightPants", parent: "rightLeg", pivot: [-1.9, 12, 0], cubes: [cube([-3.9, 0, -2], [4, 12, 4], [0, 32], 0.25)] },
    { name: "leftLeg", parent: "root", pivot: [1.9, 12, 0], cubes: [cube([-0.1, 0, -2], [4, 12, 4], [16, 48])] },
    { name: "leftPants", parent: "leftLeg", pivot: [1.9, 12, 0], cubes: [cube([-0.1, 0, -2], [4, 12, 4], [0, 48], 0.25)] },
  ],
};

/** สกินผู้เล่น 64×64 วาดเอง (ผิว/เสื้อฟ้า/กางเกงน้ำเงิน · ชั้นนอกโปร่ง) — ไม่ใช้รูปสตีฟของเกม */
export function skinCanvas() {
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const g = c.getContext("2d");
  const box = (u, v, w, h, d, col, shade = true) => {
    const faces = [[u + d, v, w, d, 1.1], [u + d + w, v, w, d, 0.75], [u, v + d, d, h, 0.85], [u + d, v + d, w, h, 1], [u + d + w, v + d, d, h, 0.85], [u + 2 * d + w, v + d, w, h, 0.8]];
    for (const [x, y, ww, hh, k] of faces) {
      g.fillStyle = col;
      g.fillRect(x, y, ww, hh);
      if (shade && k !== 1) { g.fillStyle = k > 1 ? "rgba(255,255,255,0.12)" : `rgba(0,0,0,${(1 - k).toFixed(2)})`; g.fillRect(x, y, ww, hh); }
      for (let i = 0; i < ww * hh * 0.18; i++) {                      // จุดเล็ก ๆ ให้มีพื้นผิว
        g.fillStyle = Math.random() > 0.5 ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.07)";
        g.fillRect(x + ((Math.random() * ww) | 0), y + ((Math.random() * hh) | 0), 1, 1);
      }
    }
  };
  const SKIN = "#c69c6d", SHIRT = "#00a8a8", PANTS = "#3b3bbd", SHOE = "#5a5a5a", HAIR = "#3b2614";
  box(0, 0, 8, 8, 8, SKIN);                                            // หัว
  g.fillStyle = HAIR; g.fillRect(8, 0, 8, 8); g.fillRect(0, 8, 32, 2); g.fillRect(24, 8, 8, 8);   // ผม
  g.fillStyle = HAIR; g.fillRect(8, 8, 8, 2);
  g.fillStyle = "#ffffff"; g.fillRect(9, 12, 2, 1); g.fillRect(13, 12, 2, 1);                       // ตา
  g.fillStyle = "#3b2a8a"; g.fillRect(10, 12, 1, 1); g.fillRect(13, 12, 1, 1);
  g.fillStyle = "#8a5a3a"; g.fillRect(11, 14, 2, 1);                                              // จมูก/ปาก
  g.fillStyle = "#6b3d2a"; g.fillRect(10, 15, 4, 1);
  box(16, 16, 8, 12, 4, SHIRT);                                        // ตัว
  box(40, 16, 4, 12, 4, SKIN); g.fillStyle = SHIRT; g.fillRect(40, 20, 16, 4); g.fillRect(44, 16, 4, 4);   // แขนขวา (แขนเสื้อสั้น)
  box(32, 48, 4, 12, 4, SKIN); g.fillStyle = SHIRT; g.fillRect(32, 52, 16, 4); g.fillRect(36, 48, 4, 4);   // แขนซ้าย
  box(0, 16, 4, 12, 4, PANTS); g.fillStyle = SHOE; g.fillRect(0, 29, 16, 3); g.fillRect(8, 16, 4, 4);       // ขาขวา
  box(16, 48, 4, 12, 4, PANTS); g.fillStyle = SHOE; g.fillRect(16, 61, 16, 3); g.fillRect(24, 48, 4, 4);   // ขาซ้าย
  return c;
}

/* อนิเมชันผู้เล่น — รูปแบบเดียวกับไฟล์ animation ของเกม (ตัวแปร v.* ตั้งใน PLAYER_SCRIPTS / ค่าจากตัวเกม ENGINE_VARS) */
export const PLAYER_ANIMS = {
  "animation.arena.player.look_at_target": { loop: true, bones: { head: { rotation: ["query.target_x_rotation", "query.target_y_rotation", 0] } } },
  "animation.arena.player.move.arms": { loop: true, bones: { leftarm: { rotation: ["variable.tcos0", 0, 0] }, rightarm: { rotation: ["-variable.tcos0", 0, 0] } } },
  "animation.arena.player.move.legs": { loop: true, bones: { leftleg: { rotation: ["variable.tcos0 * -1.4", -0.1, -0.1] }, rightleg: { rotation: ["variable.tcos0 * 1.4", 0.1, 0.1] } } },
  "animation.arena.player.holding": { loop: true, bones: {
    leftarm: { rotation: ["variable.is_holding_left ? (-this * 0.5 - 18.0) : 0.0", 0, 0] },
    rightarm: { rotation: ["variable.is_holding_right ? (-this * 0.5 - 18.0) : 0.0", 0, 0] } } },
  "animation.arena.player.sneaking": { loop: true, bones: {
    body: { position: [0, -2, 0] }, head: { position: [0, -1, 0] }, leftarm: { rotation: [-5.7, 0, 0] }, rightarm: { rotation: [-5.7, 0, 0] },
    leftleg: { rotation: [-28, -0.1, -0.1] }, rightleg: { rotation: [-28, 0.1, 0.1] }, root: { position: [0, 1.25, 9], rotation: ["28.0 - this", 0, 0] } } },
  "animation.arena.player.bob": { loop: true, bones: {
    leftarm: { rotation: [0, 0, "-((math.cos(query.life_time * 103.2) * 2.865) + 2.865)"] },
    rightarm: { rotation: [0, 0, "(math.cos(query.life_time * 103.2) * 2.865) + 2.865"] } } },
  "animation.arena.player.attack.rotations": { loop: true, bones: {
    body: { rotation: [0, "variable.attack_body_rot_y", 0] },
    leftarm: { rotation: ["-(math.sin((1 - math.pow((1 - variable.attack_time), 4)) * 180) * 1.2 + math.sin(variable.attack_time * 180)) * 10.0", 0, 0] },
    rightarm: { rotation: ["-(math.sin((1 - math.pow((1 - variable.attack_time), 4)) * 180) * 1.2 + math.sin(variable.attack_time * 180)) * 30.0",
      "-(math.sin((1 - math.pow((1 - variable.attack_time), 4)) * 180) ? (-90.0 * math.sin((1 - math.pow((1 - variable.attack_time), 4)) * 180)) + 30.0 : 0.0)", 0] } } },
  "animation.arena.player.use_item": { loop: true, bones: { rightarm: { rotation: ["-30 - math.sin(q.life_time * 900) * 3", "-15", 0] } } },
  // มุมมองตา (ตามเกม: player_firstperson.animation.json)
  "animation.arena.player.first_person.empty_hand": { loop: true, bones: {
    rightarm: { position: [13.5, -10, 12], rotation: [95, -45, 115] },
    rightitem: { position: [0, "q.get_default_bone_pivot('rightarm', 1) - q.get_default_bone_pivot('rightitem', 1) - 7.0", "-q.get_default_bone_pivot('rightitem', 2)"] },
    leftitem: { position: [0, "q.get_default_bone_pivot('leftarm', 1) - q.get_default_bone_pivot('leftitem', 1) - 7.0", "-q.get_default_bone_pivot('leftitem', 2)"] } } },
  "animation.arena.player.first_person.attack_rotation": { loop: true, bones: {
    rightarm: {
      position: ["math.clamp(-15.5 * math.sin(variable.first_person_item_rotation_factor * variable.attack_time * 112.0), -7.0, 999.0) * math.sin(variable.first_person_item_rotation_factor * variable.attack_time * 112.0)",
        "math.sin(variable.first_person_item_rotation_factor * (1.0 - variable.attack_time) * (1.0 - variable.attack_time) * 200.0) * 7.5 - variable.first_person_item_rotation_factor * variable.attack_time * 15.0",
        "math.sin(variable.first_person_item_rotation_factor * variable.attack_time * 120.0) * 1.75"],
      rotation: ["math.sin(variable.first_person_item_rotation_factor * (1.0 - variable.attack_time) * (1.0 - variable.attack_time) * 280.0) * -60.0",
        "math.sin(variable.first_person_item_rotation_factor * (1.0 - variable.attack_time) * (1.0 - variable.attack_time) * 280.0) * 40.0",
        "math.sin(variable.first_person_item_rotation_factor * (1.0 - variable.attack_time) * (1.0 - variable.attack_time) * 280.0) * 20.0"] } } },
  "animation.arena.player.first_person.walk": { loop: true, bones: {
    rightarm: { position: ["math.sin(-query.walk_distance * 180.0) * variable.hand_bob * 9.75", "-math.abs(math.cos(-query.walk_distance * 180.0)) * variable.hand_bob * 15.0", 0] } } },
  "animation.arena.player.first_person.breathing_bob": { loop: true, bones: { rightitem: { position: [0, "math.sin(q.life_time * 45.0) * 0.5", 0] } } },
  "animation.arena.player.first_person.swap_item": { loop: true, bones: { rightarm: { position: [0, "-10.0 * (1.0 - variable.player_arm_height)", 0] } } },
  "animation.arena.player.first_person.use_item": { loop: true, bones: { rightarm: { position: ["-4 + math.sin(q.life_time * 1200) * 0.3", 2, -2], rotation: [-10, 20, -15] } } },
};

/** สคริปต์ของผู้เล่น (แบบ scripts ใน player.entity.json) — third = มองจากข้างนอก · first = มุมมองตา */
export const PLAYER_SCRIPTS = {
  pre_animation: [
    "variable.attack_body_rot_y = Math.sin(360 * Math.sqrt(variable.attack_time)) * 5.0;",
    "variable.tcos0 = (math.cos(query.modified_distance_moved * 38.17) * query.modified_move_speed) * 57.3;",
    "variable.hand_bob = query.life_time < 0.01 ? 0.0 : variable.hand_bob + ((query.is_on_ground && query.is_alive ? math.clamp(math.sqrt(math.pow(query.position_delta(0), 2.0) + math.pow(query.position_delta(2), 2.0)), 0.0, 0.1) : 0.0) - variable.hand_bob) * 0.02;",
  ],
  third: [
    "animation.arena.player.look_at_target", "animation.arena.player.move.arms", "animation.arena.player.move.legs",
    "animation.arena.player.holding", { "animation.arena.player.sneaking": "query.is_sneaking" }, "animation.arena.player.bob",
    { "animation.arena.player.use_item": "query.is_using_item && !variable.arena_has_attachable" },
    "animation.arena.player.attack.rotations",
  ],
  first: [
    "animation.arena.player.first_person.breathing_bob", "animation.arena.player.first_person.swap_item",
    { "animation.arena.player.first_person.attack_rotation": "variable.attack_time > 0.0" },
    "animation.arena.player.first_person.empty_hand", "animation.arena.player.first_person.walk",
    { "animation.arena.player.first_person.use_item": "query.is_using_item && !variable.arena_has_attachable" },
  ],
};

/** มุมมองตา: วางโมเดลผู้เล่นให้จุดหมุนคอ (0,24,0) อยู่ที่กล้อง หันแกน +Z ของโมเดลไปทางที่กล้องมอง */
export const FIRST_PERSON_EYE = [0, 24, 0];
