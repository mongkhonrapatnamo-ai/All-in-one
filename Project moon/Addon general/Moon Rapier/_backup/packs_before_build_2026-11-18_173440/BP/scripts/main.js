// Moon Rapier - plays the third-person body animations (from "Rapier ท่า idle + attack.bbmodel") on players
// holding moon:rapier. Made by _tools/build_rapier.py (edit the build script, not this file).
// No player.entity.json: playAnimation works next to any other pack's player files.
import { world, system, EquipmentSlot } from "@minecraft/server";

const ITEM = "moon:rapier";
const IDLE = "animation.moon_rapier.idle";
const ATTACK = "animation.moon_rapier.attack";
const IDLE_TICKS = 40;     // idle length; replayed every loop so it comes back after F5 / first person
const ATTACK_TICKS = 7; // attack length
const CONTROLLER = "moon_rapier";      // one controller: a new attack replaces the idle and the other way round
const HOLDING = "q.is_item_name_any('slot.weapon.mainhand', 'moon:rapier')";
// stop in first person (the item's own first-person animations take over) and when the rapier leaves the hand
const IDLE_STOP = "variable.is_first_person || !" + HOLDING;
const ATTACK_STOP = "q.any_animation_finished || variable.is_first_person || !" + HOLDING;

const state = new Map(); // player id -> { idleAt, attackAt }

function holding(player) {
  try {
    return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId === ITEM;
  } catch {
    return false;
  }
}

function play(player, animation, stop) {
  try {
    player.playAnimation(animation, { controller: CONTROLLER, stopExpression: stop, blendOutTime: 0 });
  } catch {}
}

system.runInterval(() => {
  const now = system.currentTick;
  for (const player of world.getAllPlayers()) {
    if (!holding(player)) {
      state.delete(player.id);
      continue;
    }
    let s = state.get(player.id);
    if (!s) {
      s = { idleAt: -100000, attackAt: -100000 };
      state.set(player.id, s);
    }
    if (now - s.attackAt < ATTACK_TICKS) continue;
    if (now - s.idleAt >= IDLE_TICKS || s.idleAt < s.attackAt) {
      play(player, IDLE, IDLE_STOP);
      s.idleAt = now;
    }
  }
}, 2);

// every attack swing (also at air), with the rapier in hand
world.afterEvents.playerSwingStart.subscribe((event) => {
  if (event.swingSource !== "Attack" && event.swingSource !== "Mine") return;
  if (event.heldItemStack?.typeId !== ITEM) return;
  const now = system.currentTick;
  let s = state.get(event.player.id);
  if (!s) {
    s = { idleAt: -100000, attackAt: -100000 };
    state.set(event.player.id, s);
  }
  if (now - s.attackAt < 3) return; // the same swing reported twice
  play(event.player, ATTACK, ATTACK_STOP);
  s.attackAt = now;
});

world.afterEvents.playerLeave.subscribe((event) => state.delete(event.playerId));
