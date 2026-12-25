// Moon Rapier - third-person body animations (from "Rapier ท่า idle + attack.bbmodel") for players holding
// moon:rapier. Made by _tools/build_rapier.py from the animation names in the bbmodel (edit the build, not this file).
// No player.entity.json: playAnimation works next to any other pack's player files.
//
// playAnimation replaces the running clip at once (no cross-fade), so this script only switches clips where the poses
// join, or plays a transition copy of the next clip that eases in from the pose shown right now (PLAN.variants: built
// for every source clip and tick where the poses differ).
//   standing still : idle (loop); after PLAN.idle2_every ticks standing still, idle2 once on an idle loop boundary
//   moving / flying / swimming / riding : idle3 (no leg keys, so the legs keep the game's walk)
//   attack swings  : hit 1 -> hit 2 -> hit 3 ...; a click during a hit, or within PLAN.hold ticks after it (the last
//                    pose is held), goes on with the next hit (the poses join). No click: the hit's -end recovery,
//                    then idle. The last hit always goes on to its -end. A click during a recovery starts a new combo.
//                    While moving the hits use their _move copies (no legs).
//   Everything stops in first person (the item's own first-person animations take over) and when the rapier leaves
//   the hand.
import { world, system, EquipmentSlot } from "@minecraft/server";

const ITEM = "moon:rapier";
const PLAN = {"idle": {"name": "animation.moon_rapier.idle", "ticks": 40}, "hits": [{"name": "animation.moon_rapier.attack-1", "move": "animation.moon_rapier.attack-1_move", "ticks": 8, "end": "animation.moon_rapier.attack-1-end", "end_move": "animation.moon_rapier.attack-1-end_move", "end_ticks": 8}, {"name": "animation.moon_rapier.attack-2", "move": "animation.moon_rapier.attack-2_move", "ticks": 8, "end": "animation.moon_rapier.attack-2-end", "end_move": "animation.moon_rapier.attack-2-end_move", "end_ticks": 3}, {"name": "animation.moon_rapier.attack-3", "move": "animation.moon_rapier.attack-3_move", "ticks": 7, "end": "animation.moon_rapier.attack-3-end", "end_move": "animation.moon_rapier.attack-3-end_move", "end_ticks": 8}], "idle2": {"name": "animation.moon_rapier.idle2", "ticks": 51}, "idle3": {"name": "animation.moon_rapier.idle3", "ticks": 40}, "idle2_every": 200, "slack": 1, "hold": 6, "variants": {"attack-1": {"idle": {"loop": 40, "len": 40, "step": 5, "ticks": {"15": "animation.moon_rapier.attack-1.from.idle.15", "20": "animation.moon_rapier.attack-1.from.idle.20", "25": "animation.moon_rapier.attack-1.from.idle.25"}}, "idle2": {"loop": 0, "len": 51, "step": 5, "ticks": {"5": "animation.moon_rapier.attack-1.from.idle2.5", "10": "animation.moon_rapier.attack-1.from.idle2.10", "15": "animation.moon_rapier.attack-1.from.idle2.15", "20": "animation.moon_rapier.attack-1.from.idle2.20", "25": "animation.moon_rapier.attack-1.from.idle2.25", "30": "animation.moon_rapier.attack-1.from.idle2.30", "35": "animation.moon_rapier.attack-1.from.idle2.35", "40": "animation.moon_rapier.attack-1.from.idle2.40", "45": "animation.moon_rapier.attack-1.from.idle2.45", "50": "animation.moon_rapier.attack-1.from.idle2.50"}}, "idle3": {"loop": 40, "len": 40, "step": 5, "ticks": {"0": "animation.moon_rapier.attack-1.from.idle3.0", "5": "animation.moon_rapier.attack-1.from.idle3.5", "10": "animation.moon_rapier.attack-1.from.idle3.10", "15": "animation.moon_rapier.attack-1.from.idle3.15", "20": "animation.moon_rapier.attack-1.from.idle3.20", "25": "animation.moon_rapier.attack-1.from.idle3.25", "30": "animation.moon_rapier.attack-1.from.idle3.30", "35": "animation.moon_rapier.attack-1.from.idle3.35"}}, "attack-1-end_move": {"loop": 0, "len": 8, "step": 1, "ticks": {"0": "animation.moon_rapier.attack-1.from.attack-1-end_move.0", "1": "animation.moon_rapier.attack-1.from.attack-1-end_move.1", "2": "animation.moon_rapier.attack-1.from.attack-1-end_move.2", "3": "animation.moon_rapier.attack-1.from.attack-1-end_move.3", "4": "animation.moon_rapier.attack-1.from.attack-1-end_move.4", "5": "animation.moon_rapier.attack-1.from.attack-1-end_move.5", "6": "animation.moon_rapier.attack-1.from.attack-1-end_move.6", "7": "animation.moon_rapier.attack-1.from.attack-1-end_move.7"}}, "attack-1-end": {"loop": 0, "len": 8, "step": 1, "ticks": {"0": "animation.moon_rapier.attack-1.from.attack-1-end.0", "1": "animation.moon_rapier.attack-1.from.attack-1-end.1", "2": "animation.moon_rapier.attack-1.from.attack-1-end.2", "3": "animation.moon_rapier.attack-1.from.attack-1-end.3", "4": "animation.moon_rapier.attack-1.from.attack-1-end.4", "5": "animation.moon_rapier.attack-1.from.attack-1-end.5", "6": "animation.moon_rapier.attack-1.from.attack-1-end.6", "7": "animation.moon_rapier.attack-1.from.attack-1-end.7"}}, "attack-2-end_move": {"loop": 0, "len": 3, "step": 1, "ticks": {"0": "animation.moon_rapier.attack-1.from.attack-2-end_move.0", "1": "animation.moon_rapier.attack-1.from.attack-2-end_move.1", "2": "animation.moon_rapier.attack-1.from.attack-2-end_move.2"}}, "attack-2-end": {"loop": 0, "len": 3, "step": 1, "ticks": {"0": "animation.moon_rapier.attack-1.from.attack-2-end.0", "1": "animation.moon_rapier.attack-1.from.attack-2-end.1", "2": "animation.moon_rapier.attack-1.from.attack-2-end.2"}}, "attack-3-end_move": {"loop": 0, "len": 8, "step": 1, "ticks": {"0": "animation.moon_rapier.attack-1.from.attack-3-end_move.0", "1": "animation.moon_rapier.attack-1.from.attack-3-end_move.1", "2": "animation.moon_rapier.attack-1.from.attack-3-end_move.2", "3": "animation.moon_rapier.attack-1.from.attack-3-end_move.3", "4": "animation.moon_rapier.attack-1.from.attack-3-end_move.4", "5": "animation.moon_rapier.attack-1.from.attack-3-end_move.5", "6": "animation.moon_rapier.attack-1.from.attack-3-end_move.6", "7": "animation.moon_rapier.attack-1.from.attack-3-end_move.7"}}, "attack-3-end": {"loop": 0, "len": 8, "step": 1, "ticks": {"0": "animation.moon_rapier.attack-1.from.attack-3-end.0", "1": "animation.moon_rapier.attack-1.from.attack-3-end.1", "2": "animation.moon_rapier.attack-1.from.attack-3-end.2", "3": "animation.moon_rapier.attack-1.from.attack-3-end.3", "4": "animation.moon_rapier.attack-1.from.attack-3-end.4", "5": "animation.moon_rapier.attack-1.from.attack-3-end.5", "6": "animation.moon_rapier.attack-1.from.attack-3-end.6", "7": "animation.moon_rapier.attack-1.from.attack-3-end.7"}}}, "attack-1_move": {"idle": {"loop": 40, "len": 40, "step": 5, "ticks": {"15": "animation.moon_rapier.attack-1_move.from.idle.15", "20": "animation.moon_rapier.attack-1_move.from.idle.20", "25": "animation.moon_rapier.attack-1_move.from.idle.25"}}, "idle2": {"loop": 0, "len": 51, "step": 5, "ticks": {"5": "animation.moon_rapier.attack-1_move.from.idle2.5", "10": "animation.moon_rapier.attack-1_move.from.idle2.10", "15": "animation.moon_rapier.attack-1_move.from.idle2.15", "20": "animation.moon_rapier.attack-1_move.from.idle2.20", "25": "animation.moon_rapier.attack-1_move.from.idle2.25", "30": "animation.moon_rapier.attack-1_move.from.idle2.30", "35": "animation.moon_rapier.attack-1_move.from.idle2.35", "40": "animation.moon_rapier.attack-1_move.from.idle2.40", "45": "animation.moon_rapier.attack-1_move.from.idle2.45", "50": "animation.moon_rapier.attack-1_move.from.idle2.50"}}, "idle3": {"loop": 40, "len": 40, "step": 5, "ticks": {"0": "animation.moon_rapier.attack-1_move.from.idle3.0", "5": "animation.moon_rapier.attack-1_move.from.idle3.5", "10": "animation.moon_rapier.attack-1_move.from.idle3.10", "15": "animation.moon_rapier.attack-1_move.from.idle3.15", "20": "animation.moon_rapier.attack-1_move.from.idle3.20", "25": "animation.moon_rapier.attack-1_move.from.idle3.25", "30": "animation.moon_rapier.attack-1_move.from.idle3.30", "35": "animation.moon_rapier.attack-1_move.from.idle3.35"}}, "attack-1-end_move": {"loop": 0, "len": 8, "step": 1, "ticks": {"0": "animation.moon_rapier.attack-1_move.from.attack-1-end_move.0", "1": "animation.moon_rapier.attack-1_move.from.attack-1-end_move.1", "2": "animation.moon_rapier.attack-1_move.from.attack-1-end_move.2", "3": "animation.moon_rapier.attack-1_move.from.attack-1-end_move.3", "4": "animation.moon_rapier.attack-1_move.from.attack-1-end_move.4", "5": "animation.moon_rapier.attack-1_move.from.attack-1-end_move.5", "6": "animation.moon_rapier.attack-1_move.from.attack-1-end_move.6", "7": "animation.moon_rapier.attack-1_move.from.attack-1-end_move.7"}}, "attack-1-end": {"loop": 0, "len": 8, "step": 1, "ticks": {"0": "animation.moon_rapier.attack-1_move.from.attack-1-end.0", "1": "animation.moon_rapier.attack-1_move.from.attack-1-end.1", "2": "animation.moon_rapier.attack-1_move.from.attack-1-end.2", "3": "animation.moon_rapier.attack-1_move.from.attack-1-end.3", "4": "animation.moon_rapier.attack-1_move.from.attack-1-end.4", "5": "animation.moon_rapier.attack-1_move.from.attack-1-end.5", "6": "animation.moon_rapier.attack-1_move.from.attack-1-end.6", "7": "animation.moon_rapier.attack-1_move.from.attack-1-end.7"}}, "attack-2-end_move": {"loop": 0, "len": 3, "step": 1, "ticks": {"0": "animation.moon_rapier.attack-1_move.from.attack-2-end_move.0", "1": "animation.moon_rapier.attack-1_move.from.attack-2-end_move.1", "2": "animation.moon_rapier.attack-1_move.from.attack-2-end_move.2"}}, "attack-2-end": {"loop": 0, "len": 3, "step": 1, "ticks": {"0": "animation.moon_rapier.attack-1_move.from.attack-2-end.0", "1": "animation.moon_rapier.attack-1_move.from.attack-2-end.1", "2": "animation.moon_rapier.attack-1_move.from.attack-2-end.2"}}, "attack-3-end_move": {"loop": 0, "len": 8, "step": 1, "ticks": {"0": "animation.moon_rapier.attack-1_move.from.attack-3-end_move.0", "1": "animation.moon_rapier.attack-1_move.from.attack-3-end_move.1", "2": "animation.moon_rapier.attack-1_move.from.attack-3-end_move.2", "3": "animation.moon_rapier.attack-1_move.from.attack-3-end_move.3", "4": "animation.moon_rapier.attack-1_move.from.attack-3-end_move.4", "5": "animation.moon_rapier.attack-1_move.from.attack-3-end_move.5", "6": "animation.moon_rapier.attack-1_move.from.attack-3-end_move.6", "7": "animation.moon_rapier.attack-1_move.from.attack-3-end_move.7"}}, "attack-3-end": {"loop": 0, "len": 8, "step": 1, "ticks": {"0": "animation.moon_rapier.attack-1_move.from.attack-3-end.0", "1": "animation.moon_rapier.attack-1_move.from.attack-3-end.1", "2": "animation.moon_rapier.attack-1_move.from.attack-3-end.2", "3": "animation.moon_rapier.attack-1_move.from.attack-3-end.3", "4": "animation.moon_rapier.attack-1_move.from.attack-3-end.4", "5": "animation.moon_rapier.attack-1_move.from.attack-3-end.5", "6": "animation.moon_rapier.attack-1_move.from.attack-3-end.6", "7": "animation.moon_rapier.attack-1_move.from.attack-3-end.7"}}}, "idle3": {"attack-1-end_move": {"loop": 0, "len": 8, "step": 1, "ticks": {"8": "animation.moon_rapier.idle3.from.attack-1-end_move.8"}}, "attack-1-end": {"loop": 0, "len": 8, "step": 1, "ticks": {"8": "animation.moon_rapier.idle3.from.attack-1-end.8"}}, "attack-2-end_move": {"loop": 0, "len": 3, "step": 1, "ticks": {"3": "animation.moon_rapier.idle3.from.attack-2-end_move.3"}}, "attack-2-end": {"loop": 0, "len": 3, "step": 1, "ticks": {"3": "animation.moon_rapier.idle3.from.attack-2-end.3"}}, "attack-3-end_move": {"loop": 0, "len": 8, "step": 1, "ticks": {"8": "animation.moon_rapier.idle3.from.attack-3-end_move.8"}}, "attack-3-end": {"loop": 0, "len": 8, "step": 1, "ticks": {"8": "animation.moon_rapier.idle3.from.attack-3-end.8"}}, "idle": {"loop": 40, "len": 40, "step": 5, "ticks": {"0": "animation.moon_rapier.idle3.from.idle.0", "5": "animation.moon_rapier.idle3.from.idle.5", "10": "animation.moon_rapier.idle3.from.idle.10", "15": "animation.moon_rapier.idle3.from.idle.15", "20": "animation.moon_rapier.idle3.from.idle.20", "25": "animation.moon_rapier.idle3.from.idle.25", "30": "animation.moon_rapier.idle3.from.idle.30", "35": "animation.moon_rapier.idle3.from.idle.35"}}, "idle2": {"loop": 0, "len": 51, "step": 5, "ticks": {"0": "animation.moon_rapier.idle3.from.idle2.0", "5": "animation.moon_rapier.idle3.from.idle2.5", "10": "animation.moon_rapier.idle3.from.idle2.10", "15": "animation.moon_rapier.idle3.from.idle2.15", "20": "animation.moon_rapier.idle3.from.idle2.20", "25": "animation.moon_rapier.idle3.from.idle2.25", "30": "animation.moon_rapier.idle3.from.idle2.30", "35": "animation.moon_rapier.idle3.from.idle2.35", "40": "animation.moon_rapier.idle3.from.idle2.40", "45": "animation.moon_rapier.idle3.from.idle2.45", "50": "animation.moon_rapier.idle3.from.idle2.50", "51": "animation.moon_rapier.idle3.from.idle2.51"}}}, "idle": {"idle3": {"loop": 40, "len": 40, "step": 5, "ticks": {"0": "animation.moon_rapier.idle.from.idle3.0", "5": "animation.moon_rapier.idle.from.idle3.5", "10": "animation.moon_rapier.idle.from.idle3.10", "15": "animation.moon_rapier.idle.from.idle3.15", "20": "animation.moon_rapier.idle.from.idle3.20", "25": "animation.moon_rapier.idle.from.idle3.25", "30": "animation.moon_rapier.idle.from.idle3.30", "35": "animation.moon_rapier.idle.from.idle3.35"}}}, "idle2": {"idle": {"loop": 40, "len": 40, "step": 5, "ticks": {"15": "animation.moon_rapier.idle2.from.idle.15", "20": "animation.moon_rapier.idle2.from.idle.20", "25": "animation.moon_rapier.idle2.from.idle.25"}}}}};
const PA = "animation.moon_rapier.";
const CONTROLLER = "moon_rapier";
const HOLDING = "q.is_item_name_any('slot.weapon.mainhand', 'moon:rapier')";
const STOP = "variable.is_first_person || !" + HOLDING;
const BLEND_OUT = 0.2; // only used when a clip stops (first person / rapier put away)
const MOVE_SPEED = 0.04; // blocks per tick (sneaking is ~0.065)
const HITS = PLAN.hits;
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
    s = { mode: "none", step: 0, until: 0, queued: false, still: system.currentTick, cur: "", curStart: 0,
          last: undefined, moveHold: 0, moving: false, lastSwing: -100 };
    state.set(player.id, s);
  }
  return s;
}

// the clip to play for `target` coming from what is on screen now (s.cur, playing for now - s.curStart ticks)
function pick(s, target) {
  const v = PLAN.variants[target] && PLAN.variants[target][s.cur];
  if (!v) return PA + target;
  let k = system.currentTick - s.curStart;
  k = v.loop ? ((k % v.loop) + v.loop) % v.loop : Math.min(k, v.len); // a non-loop clip holds its last frame
  let best = null;
  let bestD = 1e9;
  for (const key of Object.keys(v.ticks)) {
    let d = Math.abs(k - Number(key));
    if (v.loop) d = Math.min(d, v.loop - d);
    if (d < bestD) { bestD = d; best = key; }
  }
  // no transition clip near this tick: the poses already join there, play the clip itself
  if (best === null || bestD > v.step / 2) return PA + target;
  return v.ticks[best];
}

function play(player, s, target) {
  const name = pick(s, target);
  try {
    player.playAnimation(name, { controller: CONTROLLER, stopExpression: STOP, blendOutTime: BLEND_OUT });
  } catch {}
  s.cur = target;
  s.curStart = system.currentTick;
}

const hitName = (s, n) => (s.moving ? short(HITS[n - 1].move) : short(HITS[n - 1].name));

function startHit(player, s, n) {
  const h = HITS[n - 1];
  play(player, s, hitName(s, n));
  s.mode = "hit"; s.step = n; s.queued = false;
  s.until = system.currentTick + h.ticks + PLAN.slack;
}

function startEnd(player, s) {
  const h = HITS[s.step - 1];
  s.queued = false;
  if (!h.end) { toRest(player, s); return; }
  play(player, s, s.moving ? short(h.end_move) : short(h.end));
  s.mode = "end";
  s.until = system.currentTick + h.end_ticks + PLAN.slack;
}

function toRest(player, s) {
  const now = system.currentTick;
  if (s.moving && PLAN.idle3) {
    play(player, s, "idle3");
    s.mode = "move";
  } else {
    play(player, s, "idle");
    s.mode = "idle";
    s.still = now;
  }
}

function isMoving(player, s) {
  const loc = player.location;
  let speed = 0;
  if (s.last) speed = Math.hypot(loc.x - s.last.x, loc.z - s.last.z);
  s.last = { x: loc.x, y: loc.y, z: loc.z };
  let riding = false;
  try { riding = !!player.getComponent("minecraft:riding"); } catch {}
  const now = speed > MOVE_SPEED || player.isFlying || player.isGliding || player.isSwimming || riding;
  if (now) s.moveHold = 4; else if (s.moveHold > 0) s.moveHold--;
  return now || s.moveHold > 0; // a few ticks of grace so it does not flicker between steps
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const player of world.getAllPlayers()) {
    if (!holding(player)) {
      state.delete(player.id);
      continue;
    }
    const s = stateOf(player);
    s.moving = isMoving(player, s);

    if (s.mode === "hit") {
      if (now < s.until) continue;
      if (s.queued && s.step < HITS.length) startHit(player, s, s.step + 1);
      else if (s.step >= HITS.length) startEnd(player, s);
      else { s.mode = "hold"; s.until = now + PLAN.hold; }
      continue;
    }
    if (s.mode === "hold") {
      if (now >= s.until) startEnd(player, s);
      continue;
    }
    if (s.mode === "end") {
      if (now >= s.until) toRest(player, s);
      continue;
    }

    if (s.moving && PLAN.idle3) {
      if (s.mode !== "move" || now - s.curStart >= PLAN.idle3.ticks) {
        play(player, s, "idle3");
        s.mode = "move";
      }
      s.still = now;
      continue;
    }
    if (s.mode === "idle2") {
      if (now < s.until) continue;
      play(player, s, "idle");
      s.mode = "idle";
      s.still = now;
      continue;
    }
    if (s.mode !== "idle") {
      play(player, s, "idle");
      s.mode = "idle";
      s.still = now;
      continue;
    }
    if (now - s.curStart >= PLAN.idle.ticks) { // idle loop boundary: same pose as idle's start / idle2's start
      if (PLAN.idle2 && now - s.still >= PLAN.idle2_every) {
        play(player, s, "idle2");
        s.mode = "idle2";
        s.until = now + PLAN.idle2.ticks + PLAN.slack;
      } else {
        play(player, s, "idle"); // replay each loop: comes back after F5 / first person
      }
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
  if (s.mode === "hit") {
    if (s.step < HITS.length) s.queued = true; // goes on when this hit ends
  } else if (s.mode === "hold") {
    startHit(player, s, s.step + 1); // within the combo window: the held pose joins the next hit
  } else {
    startHit(player, s, 1); // from idle / idle2 / idle3 / a recovery (transition clip if the poses differ)
  }
});

world.afterEvents.playerLeave.subscribe((event) => state.delete(event.playerId));
