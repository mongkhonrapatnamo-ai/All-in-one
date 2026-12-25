// Moon Rapier - third-person body animations (from "Rapier ท่า idle + attack.bbmodel") for players holding
// moon:rapier. Made by _tools/build_rapier.py from the animation names in the bbmodel (edit the build, not this file).
// No player.entity.json: playAnimation works next to any other pack's player files.
//   standing still : idle (loop); after IDLE2_EVERY ticks standing still, idle2 once (starts on an idle loop
//                    boundary - same pose), then idle again
//   moving / flying / swimming / riding : idle3 (no leg keys, so the legs keep the game's walk)
//   attack swings  : hit 1 -> hit 2 -> hit 3 ...; a click during a hit queues the next one, which starts when that
//                    hit ends (the poses join). No click: the hit's -end recovery, then idle. A click during a
//                    recovery goes on with the next hit. While moving the hits use their _move copies (no legs).
//   Everything runs on one playAnimation controller, so each change fades over BLEND seconds (no snapping).
//   All stop in first person (the item's own first-person animations take over) and when the rapier leaves the hand.
import { world, system, EquipmentSlot } from "@minecraft/server";

const ITEM = "moon:rapier";
const PLAN = {"idle": {"name": "animation.moon_rapier.idle", "ticks": 40}, "hits": [{"name": "animation.moon_rapier.attack-1", "move": "animation.moon_rapier.attack-1_move", "ticks": 8, "end": "animation.moon_rapier.attack-1-end", "end_move": "animation.moon_rapier.attack-1-end_move", "end_ticks": 8}, {"name": "animation.moon_rapier.attack-2", "move": "animation.moon_rapier.attack-2_move", "ticks": 8, "end": "animation.moon_rapier.attack-2-end", "end_move": "animation.moon_rapier.attack-2-end_move", "end_ticks": 3}, {"name": "animation.moon_rapier.attack-3", "move": "animation.moon_rapier.attack-3_move", "ticks": 7, "end": "animation.moon_rapier.attack-3-end", "end_move": "animation.moon_rapier.attack-3-end_move", "end_ticks": 8}], "idle2": {"name": "animation.moon_rapier.idle2", "ticks": 51}, "idle3": {"name": "animation.moon_rapier.idle3", "ticks": 40}, "idle2_every": 200};
const CONTROLLER = "moon_rapier";
const HOLDING = "q.is_item_name_any('slot.weapon.mainhand', 'moon:rapier')";
const STOP = "variable.is_first_person || !" + HOLDING;
const BLEND = { idle: 0.2, idle2: 0.2, idle3: 0.15, hit: 0.08, end: 0.12 }; // fade when this kind is replaced
const MOVE_SPEED = 0.04; // blocks per tick (sneaking is ~0.065)
const HITS = PLAN.hits;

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
    s = { mode: "none", step: 0, phase: "", until: 0, queued: false, still: system.currentTick, loopAt: 0,
          last: undefined, moveHold: 0, moving: false, lastSwing: -100 };
    state.set(player.id, s);
  }
  return s;
}

function play(player, s, name, kind) {
  try {
    player.playAnimation(name, { controller: CONTROLLER, stopExpression: STOP, blendOutTime: BLEND[kind] });
  } catch {}
  s.kind = kind;
}

function startHit(player, s, n) {
  const h = HITS[n - 1];
  s.mode = "atk"; s.phase = "hit"; s.step = n; s.queued = false;
  s.until = system.currentTick + h.ticks;
  play(player, s, s.moving ? h.move : h.name, "hit");
}

function startEnd(player, s) {
  const h = HITS[s.step - 1];
  s.queued = false;
  if (!h.end) { s.mode = "none"; return; }
  s.phase = "end";
  s.until = system.currentTick + h.end_ticks;
  play(player, s, s.moving ? h.end_move : h.end, "end");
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

    if (s.mode === "atk") {
      if (now < s.until) continue;
      if (s.phase === "hit") {
        if (s.queued && s.step < HITS.length) startHit(player, s, s.step + 1);
        else startEnd(player, s);
      } else if (s.queued) {
        startHit(player, s, 1); // clicked during the last recovery: a new combo
      } else {
        s.mode = "none";
      }
      if (s.mode === "atk") continue;
    }

    if (s.moving && PLAN.idle3) {
      if (s.mode !== "move" || now - s.loopAt >= PLAN.idle3.ticks) {
        play(player, s, PLAN.idle3.name, "idle3");
        s.mode = "move";
        s.loopAt = now;
      }
      s.still = now;
      continue;
    }
    if (s.mode === "idle2") {
      if (now < s.until) continue;
      s.mode = "none";
    }
    if (s.mode !== "idle") {
      play(player, s, PLAN.idle.name, "idle");
      s.mode = "idle";
      s.loopAt = now;
      s.still = now;
      continue;
    }
    if (now - s.loopAt >= PLAN.idle.ticks) { // idle loop boundary
      if (PLAN.idle2 && now - s.still >= PLAN.idle2_every) {
        play(player, s, PLAN.idle2.name, "idle2");
        s.mode = "idle2";
        s.until = now + PLAN.idle2.ticks;
      } else {
        play(player, s, PLAN.idle.name, "idle"); // replay each loop: comes back after F5 / first person
      }
      s.loopAt = now;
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
  if (s.mode !== "atk") startHit(player, s, 1);
  else if (s.phase === "hit") { if (s.step < HITS.length) s.queued = true; }
  else if (s.step < HITS.length) startHit(player, s, s.step + 1); // click during a recovery: go on
  else s.queued = true; // during the last recovery: new combo when it ends
});

world.afterEvents.playerLeave.subscribe((event) => state.delete(event.playerId));
