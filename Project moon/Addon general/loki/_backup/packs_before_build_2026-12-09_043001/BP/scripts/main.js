// loki - mb:loki "ค้อนดำทำเป็นเท่": Speed + Jump Boost while it is held in the off hand (shield slot) or the main hand.
// Made by _tools/build_loki.py. Effects are renewed every second for 3 s, so they stop about 3 s after putting it away.
import { world, system, EquipmentSlot } from "@minecraft/server";

const ITEM = "mb:loki";
const SPEED = 1;  // amplifier: 0 = level I, 1 = level II
const JUMP = 1;

system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    let off, main;
    try {
      const eq = player.getComponent("minecraft:equippable");
      off = eq?.getEquipment(EquipmentSlot.Offhand)?.typeId;
      main = eq?.getEquipment(EquipmentSlot.Mainhand)?.typeId;
    } catch {
      continue;
    }
    if (off !== ITEM && main !== ITEM) continue;
    try {
      player.addEffect("speed", 60, { amplifier: SPEED, showParticles: false });
      player.addEffect("jump_boost", 60, { amplifier: JUMP, showParticles: false });
    } catch {}
  }
}, 20);
