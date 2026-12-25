import { world } from "@minecraft/server";

world.afterEvents.playerSpawn.subscribe((ev) => {
    if (ev.initialSpawn) ev.player.sendMessage("§dDark Spear §fพร้อมใช้งาน");
});
