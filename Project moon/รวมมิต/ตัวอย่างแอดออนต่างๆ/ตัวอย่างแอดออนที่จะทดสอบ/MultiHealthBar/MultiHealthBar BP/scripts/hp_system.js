/**
 * MultiHealthBar — HP Bar System
 * Custom health bar UI with low HP warning + number display.
 */

import { world, system } from "@minecraft/server";
const HP_UPDATE_INTERVAL = 1;
const LOW_HP_THRESHOLD = 20;
const FLICKER_RATE = 8;
let globalTick = 0;

/**
 * Main HP update function - runs every tick
 * Alternates between sending bar value and number text
 */
function updatePlayerHP() {
  globalTick++;
  const phase = globalTick % 2;
  for (const player of world.getAllPlayers()) {
    const health = player.getComponent("health");
    if (!health) {
      continue;
    }
    const pct = Math.floor(health.currentValue / health.effectiveMax * 100);
    const cur = Math.round(health.currentValue * 10) / 10;
    const max = Math.round(health.effectiveMax * 10) / 10;
    if (phase === 0) {
      let displayPct = pct;

      // Low HP flicker
      if (pct <= LOW_HP_THRESHOLD && pct > 0) {
        if (Math.floor(globalTick / FLICKER_RATE) % 2 === 0) {
          displayPct = 0;
        }
      }
      player.onScreenDisplay.setTitle(`hp:${displayPct}`);
    } else {
      player.onScreenDisplay.setTitle(`hpn:${cur}/${max}`);
    }
  }
}

/**
 * Initialize HUD for a player
 */
function initializePlayerHUD(player) {
  try {
    player.runCommand("hud @s hide health");
  } catch {}
  const health = player.getComponent("health");
  const pct = health ? Math.floor(health.currentValue / health.effectiveMax * 100) : 100;
  system.run(() => {
    player.onScreenDisplay.setTitle(`hp:${pct}`);
  });
  system.runTimeout(() => {
    const cur = health ? Math.round(health.currentValue * 10) / 10 : 20;
    const max = health ? Math.round(health.effectiveMax * 10) / 10 : 20;
    player.onScreenDisplay.setTitle(`hpn:${cur}/${max}`);
  }, 1);
}

/**
 * Main entry point
 */
export function initializeHPSystem() {
  // Start HP update loop
  system.runInterval(updatePlayerHP, HP_UPDATE_INTERVAL);

  // Initialize HUD for players when they spawn
  world.afterEvents.playerSpawn.subscribe(event => {
    if (event.player) {
      initializePlayerHUD(event.player);
    }
  });

  // Also initialize for players already online (after /reload)
  system.runTimeout(() => {
    for (const player of world.getAllPlayers()) {
      initializePlayerHUD(player);
    }
  }, 20);
}