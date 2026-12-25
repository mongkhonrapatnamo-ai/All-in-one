// Moon Rapier - third-person body animations for players holding moon:rapier. Made by _tools/build_rapier.py +
// _tools/smooth.py from "Rapier ท่า idle + attack.bbmodel" (edit those, not this file). No player.entity.json, so it
// sits next to any other pack's player files (Epic Fight, wardrobe, XyHeight ...).
//
// Smooth like an animation controller, decided on the client (19 Nov 2026):
//   - idle / idle3 are procedural loops locked to the player's own clock (q.life_time): replaying them never pops.
//   - every switch between two different poses plays "<target>.from.<source>": the target clip with its first
//     0.12-0.25 s eased (plain number keyframes, no Molang) from the source pose. Where the poses already join
//     (hit -> hit, hit -> recovery, recovery -> idle, idle -> hit 1) the clip itself plays.
//   - hits / recoveries / idle2 hold their last pose until the next clip (they never "finish" and fall back to
//     vanilla); the next clip starts from that same pose (the user's clips join).
//   - first person, swimming and elytra gliding: the clip fades out on the client (stopExpression) - vanilla takes
//     over; the server fades back in afterwards.
//   standing still : idle; after PLAN.idle2_every ticks standing still, idle2 once
//   moving / flying / riding : idle3 (no leg keys: the game's walk)
//   attack swings : hit 1 -> 2 -> 3 (a click during a hit, or within PLAN.hold ticks after it); no click -> the
//                   hit's -end recovery -> idle. A click during the last hit / a recovery starts hit 1 right after it.
import { world, system, EquipmentSlot } from "@minecraft/server";

const ITEM = "moon:rapier";
const PLAN = {"idle": {"name": "animation.moon_rapier.idle", "ticks": 40}, "idle2": {"name": "animation.moon_rapier.idle2", "ticks": 52}, "idle3": {"name": "animation.moon_rapier.idle3", "ticks": 40}, "hits": [{"name": "animation.moon_rapier.attack-1", "move": "animation.moon_rapier.attack-1_move", "ticks": 8, "end": "animation.moon_rapier.attack-1-end", "end_move": "animation.moon_rapier.attack-1-end_move", "end_ticks": 8}, {"name": "animation.moon_rapier.attack-2", "move": "animation.moon_rapier.attack-2_move", "ticks": 8, "end": "animation.moon_rapier.attack-2-end", "end_move": "animation.moon_rapier.attack-2-end_move", "end_ticks": 3}, {"name": "animation.moon_rapier.attack-3", "move": "animation.moon_rapier.attack-3_move", "ticks": 7, "end": "animation.moon_rapier.attack-3-end", "end_move": "animation.moon_rapier.attack-3-end_move", "end_ticks": 8}], "idle2_every": 200, "slack": 2, "hold": 6, "replay": 30, "fade_ticks": 6, "variants": {}, "clips": ["animation.moon_rapier.idle", "animation.moon_rapier.idle3", "animation.moon_rapier.attack-1", "animation.moon_rapier.attack-1_move", "animation.moon_rapier.attack-2", "animation.moon_rapier.attack-2_move", "animation.moon_rapier.attack-3", "animation.moon_rapier.attack-3_move", "animation.moon_rapier.attack-1-end", "animation.moon_rapier.attack-1-end_move", "animation.moon_rapier.attack-2-end", "animation.moon_rapier.attack-2-end_move", "animation.moon_rapier.attack-3-end", "animation.moon_rapier.attack-3-end_move", "animation.moon_rapier.idle2", "animation.moon_rapier.idle.from.rest", "animation.moon_rapier.idle.from.idle3", "animation.moon_rapier.idle3.from.rest", "animation.moon_rapier.idle3.from.idle", "animation.moon_rapier.idle3.from.attack-1-end", "animation.moon_rapier.idle3.from.attack-1-end_move", "animation.moon_rapier.idle3.from.attack-2-end", "animation.moon_rapier.idle3.from.attack-2-end_move", "animation.moon_rapier.idle3.from.attack-3-end", "animation.moon_rapier.idle3.from.attack-3-end_move", "animation.moon_rapier.idle3.from.idle2", "animation.moon_rapier.attack-1.from.idle3", "animation.moon_rapier.attack-1_move.from.idle3", "animation.moon_rapier.idle3.from.idle2.0", "animation.moon_rapier.attack-1.from.idle2.5", "animation.moon_rapier.attack-1_move.from.idle2.5", "animation.moon_rapier.idle.from.idle2.5", "animation.moon_rapier.idle3.from.idle2.5", "animation.moon_rapier.attack-1.from.idle2.10", "animation.moon_rapier.attack-1_move.from.idle2.10", "animation.moon_rapier.idle.from.idle2.10", "animation.moon_rapier.idle3.from.idle2.10", "animation.moon_rapier.attack-1.from.idle2.15", "animation.moon_rapier.attack-1_move.from.idle2.15", "animation.moon_rapier.idle.from.idle2.15", "animation.moon_rapier.idle3.from.idle2.15", "animation.moon_rapier.attack-1.from.idle2.20", "animation.moon_rapier.attack-1_move.from.idle2.20", "animation.moon_rapier.idle.from.idle2.20", "animation.moon_rapier.idle3.from.idle2.20", "animation.moon_rapier.attack-1.from.idle2.25", "animation.moon_rapier.attack-1_move.from.idle2.25", "animation.moon_rapier.idle.from.idle2.25", "animation.moon_rapier.idle3.from.idle2.25", "animation.moon_rapier.attack-1.from.idle2.30", "animation.moon_rapier.attack-1_move.from.idle2.30", "animation.moon_rapier.idle.from.idle2.30", "animation.moon_rapier.idle3.from.idle2.30", "animation.moon_rapier.attack-1.from.idle2.35", "animation.moon_rapier.attack-1_move.from.idle2.35", "animation.moon_rapier.idle.from.idle2.35", "animation.moon_rapier.idle3.from.idle2.35", "animation.moon_rapier.attack-1.from.idle2.40", "animation.moon_rapier.attack-1_move.from.idle2.40", "animation.moon_rapier.idle.from.idle2.40", "animation.moon_rapier.idle3.from.idle2.40", "animation.moon_rapier.attack-1.from.idle2.45", "animation.moon_rapier.attack-1_move.from.idle2.45", "animation.moon_rapier.idle.from.idle2.45", "animation.moon_rapier.idle3.from.idle2.45", "animation.moon_rapier.attack-1.from.idle2.50", "animation.moon_rapier.attack-1_move.from.idle2.50", "animation.moon_rapier.idle.from.idle2.50", "animation.moon_rapier.idle3.from.idle2.50"], "i2_step": 5};
const PA = "animation.moon_rapier.";
const CONTROLLER = "moon_rapier";
const HOLDING = "q.is_item_name_any('slot.weapon.mainhand', 'moon:rapier')";
const STOP = "variable.is_first_person || !" + HOLDING + " || q.is_swimming || q.is_gliding || q.is_sneaking";
// 0 (8 Dec): with 0.2 the user's videos showed the arms dropping to the plain straight pose for 0.1-0.4 s whenever
// a DIFFERENT clip replaced the running one (re-playing the same clip never did) - the old clip fading out
const BLEND_OUT = 0;
const DEBUG_TAG = "rapier_debug"; // /tag @s add rapier_debug -> actionbar shows the state and the clip played
const CLIPS = new Set(PLAN.clips);
const HITS = PLAN.hits;
const MOVE_ON = 0.035;   // blocks per tick: faster than this counts as moving ...
const MOVE_OFF = 0.02;   // ... slower than this as standing (in between: no change)
const MOVE_ENTER = 2;    // ticks moving before idle3
const MOVE_EXIT = 8;     // ticks standing before idle (no flicker when walking slowly / in water)
const short = (full) => full.slice(PA.length);

const state = new Map(); // player id -> state

function holding(player) {
  try {
    return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId === ITEM;
  } catch {
    return false;
  }
}

function stateOf(player) {
  let s = state.get(player.id);
  if (!s) {
    s = { mode: "none", src: "rest", step: 0, until: 0, queued: false, restart: false, last: -1000,
          still: system.currentTick, moving: false, mvOn: 0, mvOff: 0, prev: undefined, lastSwing: -100 };
    state.set(player.id, s);
  }
  return s;
}

// plays target; a cross-fade "<target>.from.<from>" when the pack has one (the poses differ there)
// idle2 cut short (walking off / a click): the fade starts from idle2 at the time it has run (sampled clips)
function fromName(s, from, now) {
  if (from === "idle2" && s.i2start !== undefined && now - s.i2start < PLAN.idle2.ticks) {
    const st = PLAN.i2_step;
    return "idle2." + Math.min(Math.round((now - s.i2start) / st) * st, Math.floor(PLAN.idle2.ticks / st) * st);
  }
  return from;
}

function play(player, s, target, from) {
  let name = PA + target;
  if (from) from = fromName(s, from, system.currentTick);
  if (from && CLIPS.has(PA + target + ".from." + from)) name = PA + target + ".from." + from;
  try {
    player.playAnimation(name, { controller: CONTROLLER, stopExpression: STOP, blendOutTime: BLEND_OUT });
  } catch {}
  s.last = system.currentTick;
  s.clip = name.slice(PA.length);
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
  let riding = false;
  try { riding = !!player.getComponent("minecraft:riding"); } catch {}
  const forced = player.isSprinting || player.isFlying || riding;
  if (forced || sp > MOVE_ON) { s.mvOn++; s.mvOff = 0; }
  else if (sp < MOVE_OFF) { s.mvOff++; s.mvOn = 0; }
  if (!s.moving && s.mvOn >= MOVE_ENTER) return true;
  if (s.moving && s.mvOff >= MOVE_EXIT) return false;
  return s.moving;
}

function toLoop(player, s, now) {
  const tgt = s.moving && PLAN.idle3 ? "idle3" : "idle";
  play(player, s, tgt, s.src);
  s.mode = tgt === "idle3" ? "move" : "idle";
  s.src = tgt;
  s.still = now;
}

function startHit(player, s, n, now) {
  const h = HITS[n - 1];
  play(player, s, short(s.moving ? h.move : h.name), n === 1 ? s.src : null);
  s.mode = "hit"; s.step = n; s.queued = false; s.restart = false; s.src = null; s.still = now;
  s.until = now + h.ticks + PLAN.slack;
}

function startEnd(player, s, now) {
  const h = HITS[s.step - 1];
  if (!h.end) { toLoop(player, s, now); return; }
  const e = short(s.moving ? h.end_move : h.end);
  play(player, s, e, null);
  s.mode = "end"; s.src = e; s.queued = false; s.still = now;
  s.until = now + h.end_ticks + PLAN.slack;
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const player of world.getAllPlayers()) {
    if (!holding(player)) {
      state.delete(player.id); // the clip fades out on the client by itself (STOP)
      continue;
    }
    const s = stateOf(player);
    s.moving = updateMoving(player, s);
    try {
      if (player.hasTag(DEBUG_TAG)) {
        player.onScreenDisplay.setActionBar(`${s.mode} | ${s.clip || "-"} | ${now - s.last}t${s.queued ? " | next" : ""}${s.restart ? " | restart" : ""}`);
      }
    } catch {}
    if (player.isSwimming || player.isGliding || player.isSneaking) { // + sneaking: the game's own sneak pose // vanilla swim / glide (the client already faded our clip out)
      if (s.mode !== "off") { s.mode = "off"; s.src = "rest"; }
      continue;
    }
    switch (s.mode) {
      case "none":
      case "off":
        toLoop(player, s, now); // fades in from the vanilla pose
        break;
      case "hit":
        if (now < s.until) break;
        if (s.queued && s.step < HITS.length) startHit(player, s, s.step + 1, now);
        else if (s.step >= HITS.length) startEnd(player, s, now);
        else { s.mode = "hold"; s.until = now + PLAN.hold; } // the hit's last pose stays on screen
        break;
      case "hold":
        if (now >= s.until) startEnd(player, s, now);
        break;
      case "end":
        if (now < s.until) break;
        if (s.restart) startHit(player, s, 1, now); // the recovery ends on hit 1's first pose
        else toLoop(player, s, now);
        break;
      case "idle2":
        if (s.moving || now >= s.until) toLoop(player, s, now);
        break;
      case "idle":
        if (s.moving) {
          if (now - s.last >= PLAN.fade_ticks) toLoop(player, s, now);
          break;
        }
        if (PLAN.idle2 && now - s.still >= PLAN.idle2_every && now - s.last >= PLAN.fade_ticks) {
          play(player, s, "idle2", "idle");
          s.mode = "idle2"; s.src = "idle2"; s.i2start = now;
          s.until = now + PLAN.idle2.ticks + PLAN.slack;
          break;
        }
        if (now - s.last >= PLAN.replay) play(player, s, "idle", null); // back after F5 (no pop: procedural)
        break;
      case "move":
        s.still = now;
        if (!s.moving) {
          if (now - s.last >= PLAN.fade_ticks) toLoop(player, s, now);
          break;
        }
        if (now - s.last >= PLAN.replay) play(player, s, "idle3", null);
        break;
    }
  }
}, 1);

// attack swings (also at air) with the rapier in hand
world.afterEvents.playerSwingStart.subscribe((event) => {
  if (event.swingSource !== "Attack" && event.swingSource !== "Mine") return;
  if (event.heldItemStack?.typeId !== ITEM) return;
  const player = event.player;
  const s = stateOf(player);
  const now = system.currentTick;
  if (now - s.lastSwing < 2) return; // the same swing reported twice
  s.lastSwing = now;
  if (s.mode === "off") return;
  if (s.mode === "hit") {
    if (s.step < HITS.length) s.queued = true; else s.restart = true;
  } else if (s.mode === "hold") {
    startHit(player, s, s.step + 1, now); // the held pose is the next hit's first pose
  } else if (s.mode === "end") {
    s.restart = true;                     // right after the recovery (same pose as hit 1's start)
  } else {
    startHit(player, s, 1, now);          // idle / idle2 / idle3: cross-fade from the live pose
  }
});

world.afterEvents.playerLeave.subscribe((event) => state.delete(event.playerId));
