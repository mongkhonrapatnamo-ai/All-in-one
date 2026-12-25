// loki - mb:loki "ค้อนดำทำเป็นเท่". Made by _tools/build_loki.py + _tools/loki_anim.py from
// "ค้อนดำ ท่า idle + walk + attack.bbmodel" (edit those, not this file). No player.entity.json: no clash with other packs.
//  1. Speed + Jump Boost while mb:loki is in the off hand (shield slot) or the main hand (renewed every second for
//     3 s, so they stop about 3 s after putting it away).
//  2. Third-person body animations while it is in either hand:
//       standing: idle            moving: walk-start (0.35 s) -> walk            stopping: walk-end (0.35 s) -> idle
//     Every clip starts on the pose the last one ended on (the user's clips join). Stopping mid-walk plays
//     walk-end.from.walk.<phase> (from the walk pose at that moment); turning back during walk-start / walk-end plays
//     the matching .from clip. One-shots never "finish" (see loki_anim.py). First person, swimming, gliding,
//     sneaking and riding: the clip ends on the client (STOP) and the game's own pose is shown; it comes back by
//     itself (idle / walk are replayed on a whole number of their loops, so the replay does not jump).
import { world, system, EquipmentSlot } from "@minecraft/server";

const ITEM = "mb:loki";
const SPEED = 1;  // amplifier: 0 = level I, 1 = level II
const JUMP = 1;
const PLAN = {"idle": 20, "walk": 46, "start": 7, "end": 7, "rest": 5, "walk_step": 2, "clips": ["animation.loki.body.idle", "animation.loki.body.idle.from.rest", "animation.loki.body.walk", "animation.loki.body.walk-end", "animation.loki.body.walk-end.from.start.1", "animation.loki.body.walk-end.from.start.2", "animation.loki.body.walk-end.from.start.3", "animation.loki.body.walk-end.from.start.4", "animation.loki.body.walk-end.from.start.5", "animation.loki.body.walk-end.from.start.6", "animation.loki.body.walk-end.from.walk.10", "animation.loki.body.walk-end.from.walk.12", "animation.loki.body.walk-end.from.walk.14", "animation.loki.body.walk-end.from.walk.16", "animation.loki.body.walk-end.from.walk.18", "animation.loki.body.walk-end.from.walk.2", "animation.loki.body.walk-end.from.walk.20", "animation.loki.body.walk-end.from.walk.22", "animation.loki.body.walk-end.from.walk.24", "animation.loki.body.walk-end.from.walk.26", "animation.loki.body.walk-end.from.walk.28", "animation.loki.body.walk-end.from.walk.30", "animation.loki.body.walk-end.from.walk.32", "animation.loki.body.walk-end.from.walk.34", "animation.loki.body.walk-end.from.walk.36", "animation.loki.body.walk-end.from.walk.38", "animation.loki.body.walk-end.from.walk.4", "animation.loki.body.walk-end.from.walk.40", "animation.loki.body.walk-end.from.walk.42", "animation.loki.body.walk-end.from.walk.44", "animation.loki.body.walk-end.from.walk.6", "animation.loki.body.walk-end.from.walk.8", "animation.loki.body.walk-start", "animation.loki.body.walk-start.from.end.1", "animation.loki.body.walk-start.from.end.2", "animation.loki.body.walk-start.from.end.3", "animation.loki.body.walk-start.from.end.4", "animation.loki.body.walk-start.from.end.5", "animation.loki.body.walk-start.from.end.6", "animation.loki.body.walk-start.from.rest"]};
const PA = "animation.loki.body.";
const CONTROLLER = "loki_body";
const HOLDING = "(q.is_item_name_any('slot.weapon.mainhand', 'mb:loki') || q.is_item_name_any('slot.weapon.offhand', 'mb:loki'))";
const STOP = "variable.is_first_person || !" + HOLDING + " || q.is_swimming || q.is_gliding || q.is_sneaking || q.is_riding";
const CLIPS = new Set(PLAN.clips);
const DEBUG_TAG = "loki_debug"; // /tag @s add loki_debug -> the actionbar shows the state and the clip
const MOVE_ON = 0.035;  // blocks per tick: faster counts as moving ...
const MOVE_OFF = 0.02;  // ... slower as standing (in between: no change)
const MOVE_ENTER = 2;   // ticks moving before walk-start
const MOVE_EXIT = 4;    // ticks standing before walk-end
const IDLE_REPLAY = PLAN.idle * 2;  // whole loops: the replay lands on the same pose
const WALK_REPLAY = PLAN.walk;

const state = new Map();

function hands(player) {
  try {
    const eq = player.getComponent("minecraft:equippable");
    return { off: eq?.getEquipment(EquipmentSlot.Offhand)?.typeId, main: eq?.getEquipment(EquipmentSlot.Mainhand)?.typeId };
  } catch {
    return undefined;
  }
}

function play(player, s, clip) {
  const name = CLIPS.has(PA + clip) ? PA + clip : null;
  if (!name) return;
  try {
    player.playAnimation(name, { controller: CONTROLLER, stopExpression: STOP, blendOutTime: 0 });
  } catch {}
  s.clip = clip;
  s.t0 = system.currentTick;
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

function startWalk(player, s, from) { play(player, s, from ? "walk-start.from." + from : "walk-start"); s.mode = "start"; }
function endWalk(player, s, from) { play(player, s, from ? "walk-end.from." + from : "walk-end"); s.mode = "end"; }

function animate(player, s, now) {
  const t = now - s.t0;
  switch (s.mode) {
    case "off":
      if (s.moving) startWalk(player, s, "rest");
      else { play(player, s, "idle.from.rest"); s.mode = "fadein"; }
      break;
    case "fadein":
      if (s.moving) startWalk(player, s, null);
      else if (t >= PLAN.rest) { play(player, s, "idle"); s.mode = "idle"; }
      break;
    case "idle":
      if (s.moving) startWalk(player, s, null);
      else if (t >= IDLE_REPLAY) play(player, s, "idle");
      break;
    case "start":
      if (!s.moving) endWalk(player, s, t >= 1 && t < PLAN.start ? "start." + t : null);
      else if (t >= PLAN.start) { play(player, s, "walk"); s.mode = "walk"; }
      break;
    case "walk":
      if (!s.moving) {
        let k = Math.round((t % PLAN.walk) / PLAN.walk_step) * PLAN.walk_step;
        if (k >= PLAN.walk) k = 0;
        endWalk(player, s, k > 0 ? "walk." + k : null);
      } else if (t >= WALK_REPLAY) play(player, s, "walk");
      break;
    case "end":
      if (s.moving) startWalk(player, s, t >= 1 && t < PLAN.end ? "end." + t : null);
      else if (t >= PLAN.end) { play(player, s, "idle"); s.mode = "idle"; }
      break;
  }
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const player of world.getAllPlayers()) {
    const h = hands(player);
    if (!h) continue;
    if (h.off !== ITEM && h.main !== ITEM) {
      state.delete(player.id); // the clip ends on the client by itself (STOP)
      continue;
    }
    if (now % 20 === 0) {
      try {
        player.addEffect("speed", 60, { amplifier: SPEED, showParticles: false });
        player.addEffect("jump_boost", 60, { amplifier: JUMP, showParticles: false });
      } catch {}
    }
    let s = state.get(player.id);
    if (!s) {
      s = { mode: "off", clip: "-", t0: now, moving: false, mvOn: 0, mvOff: 0, prev: undefined };
      state.set(player.id, s);
    }
    s.moving = updateMoving(player, s);
    if (player.isSwimming || player.isGliding || player.isSneaking || riding(player)) {
      s.mode = "off"; // the client already ended our clip (STOP); fade back in afterwards
    } else {
      animate(player, s, now);
    }
    try {
      if (player.hasTag(DEBUG_TAG)) player.onScreenDisplay.setActionBar(`${s.mode} | ${s.clip} | ${now - s.t0}t`);
    } catch {}
  }
}, 1);

world.afterEvents.playerLeave.subscribe((event) => state.delete(event.playerId));
