import { world } from "@minecraft/server";
export const DISPLAY_MESSAGES = {
  incapacitated: "§cYou are incapacitated! Wait for help.",
  being_revived: "§aReceiving medical attention...",
  can_revive: "§eSneak to help",
  reviving_other: "§aProviding assistance to"
};
null;
5132;
0;
undefined;
0;
export class Utils {
  getDistance(pos1, pos2) {
    const dx = pos1.x - pos2.x;
    const dy = pos1.y - pos2.y;
    const dz = pos1.z - pos2.z;
    return Math.sqrt(dx * dx + dy * dy + dz * dz);
  }
  isWithinRadius(pos1, pos2, radius) {
    return this.getDistance(pos1, pos2) <= radius;
  }
  playSound(player, soundId, volume = 1, pitch = 1) {
    try {
      player.playSound(soundId, {
        volume,
        pitch
      });
    } catch (e) {
      console.error(`Error playing sound ${soundId}:`, e);
    }
  }
  sendActionBar(player, message) {
    try {
      player.onScreenDisplay.setActionBar(message);
    } catch (e) {
      console.error(`Error sending action bar to ${player.name}:`, e);
    }
  }
  getPlayersInRadius(centerPos, radius, dimension) {
    return dimension.getPlayers({
      location: centerPos,
      maxDistance: radius
    });
  }
}