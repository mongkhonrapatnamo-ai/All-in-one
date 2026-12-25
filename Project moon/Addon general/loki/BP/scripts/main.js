// loki - mb:loki "ค้อนดำทำเป็นเท่" (decoration, no damage). Made by _tools/build_loki.py + _tools/loki_anim.py from
// "ค้อนดำ ท่า idle + walk + attack.bbmodel" (edit those, not this file). No player.entity.json: no clash with other packs.
// Everything below works while mb:loki is in the off hand (shield slot) OR the main hand (12 Dec 21:00: user wants the
// main hand to act like the off hand). The hammer is drawn in the right hand either way (the user's rig).
//  1. Speed + Jump Boost; removed the moment it leaves both hands.
//  2. Third-person body animations:
//       standing: idle      moving: walk-start -> walk      stopping: walk-end -> idle
//     idle / walk run on the player's own clock, so they are replayed every PLAN.replay ticks without a jump: after
//     first person (where the client ends our clip so the first-person arms stay normal) the pose is back at once.
//     walk-start / walk-end slide from the loop they leave into the loop they reach and then stay on it.
//     Sneaking, swimming, gliding, riding: the game's own pose, but the RIGHT ARM keeps the idle pose (clip "arm",
//     user 12 Dec); afterwards the rest fades back in from there.
import { world, system, EquipmentSlot } from "@minecraft/server";

const ITEM = "mb:loki";
const SPEED = 1;  // amplifier: 0 = level I, 1 = level II
const JUMP = 1;
const BUFF_TICKS = 60;    // renewed every 20 ticks while held; removed at once when it leaves both hands
const PLAN = {"start": 7, "end": 7, "rest": 5, "replay": 2, "clips": ["animation.loki.body.arm", "animation.loki.body.idle", "animation.loki.body.idle.from.arm", "animation.loki.body.idle.from.rest", "animation.loki.body.walk", "animation.loki.body.walk-end", "animation.loki.body.walk-end.from.start.1", "animation.loki.body.walk-end.from.start.2", "animation.loki.body.walk-end.from.start.3", "animation.loki.body.walk-end.from.start.4", "animation.loki.body.walk-end.from.start.5", "animation.loki.body.walk-end.from.start.6", "animation.loki.body.walk-start", "animation.loki.body.walk-start.from.arm", "animation.loki.body.walk-start.from.end.1", "animation.loki.body.walk-start.from.end.2", "animation.loki.body.walk-start.from.end.3", "animation.loki.body.walk-start.from.end.4", "animation.loki.body.walk-start.from.end.5", "animation.loki.body.walk-start.from.end.6", "animation.loki.body.walk-start.from.rest"]};
const PA = "animation.loki.body.";
const CONTROLLER = "loki_body";
const HOLDING = "(q.is_item_name_any('slot.weapon.offhand', 'mb:loki') || q.is_item_name_any('slot.weapon.mainhand', 'mb:loki'))";
// first person: the client ends the clip (the first-person arms stay normal); the server switches to "arm" itself
// for sneaking / swimming / gliding / riding (no client stop there, so the right arm never drops for a tick)
const STOP = "variable.is_first_person || !" + HOLDING;
const CLIPS = new Set(PLAN.clips);
const DEBUG_TAG = "loki_debug"; // /tag @s add loki_debug -> the actionbar shows the state and the clip
const MOVE_ON = 0.035;  // blocks per tick: faster counts as moving ...
const MOVE_OFF = 0.02;  // ... slower as standing (in between: no change)
const MOVE_ENTER = 2;   // ticks moving before walk-start
const MOVE_EXIT = 4;    // ticks standing before walk-end

const state = new Map();
const buffed = new Set(); // players who got our effects (only those are removed)

function holding(player) {
  try {
    const eq = player.getComponent("minecraft:equippable");
    return eq?.getEquipment(EquipmentSlot.Offhand)?.typeId === ITEM || eq?.getEquipment(EquipmentSlot.Mainhand)?.typeId === ITEM;
  } catch {
    return undefined;
  }
}

function buff(player) {
  try {
    player.addEffect("speed", BUFF_TICKS, { amplifier: SPEED, showParticles: false });
    player.addEffect("jump_boost", BUFF_TICKS, { amplifier: JUMP, showParticles: false });
    buffed.add(player.id);
  } catch {}
}

function unbuff(player) {
  if (!buffed.delete(player.id)) return;
  for (const [id, amp] of [["speed", SPEED], ["jump_boost", JUMP]]) {
    try {
      const e = player.getEffect(id);
      if (e && e.amplifier === amp && e.duration <= BUFF_TICKS) player.removeEffect(id); // ours, not a potion
    } catch {}
  }
}

function play(player, s, clip) {
  if (!CLIPS.has(PA + clip)) return;
  try {
    player.playAnimation(PA + clip, { controller: CONTROLLER, stopExpression: STOP, blendOutTime: 0 });
  } catch {}
  s.clip = clip;
  s.t0 = system.currentTick;
  s.last = s.t0;
}

function replay(player, s, clip) { // same pose (the player's own clock); s.t0 is kept
  try {
    player.playAnimation(PA + clip, { controller: CONTROLLER, stopExpression: STOP, blendOutTime: 0 });
  } catch {}
  s.last = system.currentTick;
}

function updateMoving(player, s) {
  let sp = 0;
  try {
    const v = player.getVelocity();
    sp = Math.hypot(v.x, v.z);
  } catch {}
  const loc = player.location;
  if (s.prev) sp = Math.max(sp, Math.hypot(loc.x - s.prev.x, loc.z - s.prev.z));
  s.prev = { x: loc.x, z: loc.z };
  if (player.isSprinting || sp > MOVE_ON) { s.mvOn++; s.mvOff = 0; }
  else if (sp < MOVE_OFF) { s.mvOff++; s.mvOn = 0; }
  if (!s.moving && s.mvOn >= MOVE_ENTER) return true;
  if (s.moving && s.mvOff >= MOVE_EXIT) return false;
  return s.moving;
}

function riding(player) {
  try { return !!player.getComponent("minecraft:riding"); } catch { return false; }
}

// modes: off / arm -> fadein / start; idle <-> start -> walk <-> end -> idle
function animate(player, s, now) {
  const t = now - s.t0;
  switch (s.mode) {
    case "arm": // back from sneaking / swimming ...: the right arm is already in place
      if (s.moving) { play(player, s, "walk-start.from.arm"); s.mode = "start"; }
      else { play(player, s, "idle.from.arm"); s.mode = "fadein"; }
      break;
    case "off":
      if (s.moving) { play(player, s, "walk-start.from.rest"); s.mode = "start"; }
      else { play(player, s, "idle.from.rest"); s.mode = "fadein"; }
      break;
    case "fadein":
      if (s.moving) { play(player, s, "walk-start"); s.mode = "start"; } // idle.from.rest is near idle by now
      else if (t >= PLAN.rest) { s.mode = "idle"; replay(player, s, "idle"); }
      break;
    case "idle":
      if (s.moving) { play(player, s, "walk-start"); s.mode = "start"; }
      else if (now - s.last >= PLAN.replay) replay(player, s, "idle");
      break;
    case "start": // walk-start ends on the live walk and stays there
      if (!s.moving) { play(player, s, t >= 1 && t < PLAN.start ? "walk-end.from.start." + t : "walk-end"); s.mode = "end"; }
      else if (t >= PLAN.start) { s.mode = "walk"; replay(player, s, "walk"); }
      break;
    case "walk":
      if (!s.moving) { play(player, s, "walk-end"); s.mode = "end"; } // starts on the live walk pose
      else if (now - s.last >= PLAN.replay) replay(player, s, "walk");
      break;
    case "end": // walk-end ends on the live idle and stays there
      if (s.moving) { play(player, s, t >= 1 && t < PLAN.end ? "walk-start.from.end." + t : "walk-start"); s.mode = "start"; }
      else if (t >= PLAN.end) { s.mode = "idle"; replay(player, s, "idle"); }
      break;
  }
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const player of world.getAllPlayers()) {
    const held = holding(player);
    if (held === undefined) continue;
    if (!held) {
      unbuff(player);
      state.delete(player.id); // the clip ends on the client by itself (STOP)
      continue;
    }
    if (now % 20 === 0 || !buffed.has(player.id)) buff(player);
    let s = state.get(player.id);
    if (!s) {
      s = { mode: "off", clip: "-", t0: now, last: now, moving: false, mvOn: 0, mvOff: 0, prev: undefined };
      state.set(player.id, s);
    }
    s.moving = updateMoving(player, s);
    if (player.isSwimming || player.isGliding || player.isSneaking || riding(player)) {
      if (s.mode !== "arm") { play(player, s, "arm"); s.mode = "arm"; } // right arm only; the game does the rest
      else if (now - s.last >= PLAN.replay) replay(player, s, "arm");
    } else {
      animate(player, s, now);
    }
    try {
      if (player.hasTag(DEBUG_TAG)) player.onScreenDisplay.setActionBar(`${s.mode} | ${s.clip} | ${now - s.t0}t`);
    } catch {}
  }
}, 1);

world.afterEvents.playerLeave.subscribe((event) => { state.delete(event.playerId); buffed.delete(event.playerId); });
