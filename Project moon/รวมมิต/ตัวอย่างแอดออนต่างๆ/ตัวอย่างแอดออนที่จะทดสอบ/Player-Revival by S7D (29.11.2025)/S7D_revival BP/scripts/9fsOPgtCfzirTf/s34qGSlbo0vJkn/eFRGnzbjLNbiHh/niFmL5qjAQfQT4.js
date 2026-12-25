import { world, GameMode, system } from "@minecraft/server";
import { Utils } from "../../../6TZYz7MegTBMNz/ADI9nrLgGsT4ip/abl4mcM6MJPtoS/rrbAtu9KC9Hejg";
export class RevivalHandler {
  constructor(stateManager, core) {
    this.stateManager = stateManager;
    this.core = core;
    this.utils = new Utils();
    this.deathTimers = new Map();
    this.crawlBlocks = new Map();
    this.cameraStates = new Map();
    this.cameraLocks = new Map();
  }
  processPlayerTick(player) {
    const playerData = this.stateManager.initializePlayerData(player.name);
    if (player.hasTag("revival_incapacitated")) {
      this.handleIncapacitated(player, playerData);
    } else {
      this.handleActive(player);
    }
  }
  updateCrawlBlock(player) {
    const headPos = {
      x: Math.floor(player.location.x),
      y: Math.floor(player.location.y + 1),
      z: Math.floor(player.location.z)
    };
    const oldBlock = this.crawlBlocks.get(player.name);
    if (!oldBlock || oldBlock.x !== headPos.x || oldBlock.y !== headPos.y || oldBlock.z !== headPos.z) {
      if (oldBlock) {
        try {
          player.dimension.getBlock(oldBlock).setType("minecraft:air");
        } catch (e) {}
      }
      try {
        player.dimension.getBlock(headPos).setType("minecraft:invisiblebedrock");
        this.crawlBlocks.set(player.name, headPos);
      } catch (e) {}
    }
    this.applyKnockbackAboveBlock(player, headPos);
  }
  applyKnockbackAboveBlock(player, blockPos) {
    player.dimension.getEntities({
      location: {
        x: blockPos.x + 0.5,
        y: blockPos.y + 0.5,
        z: blockPos.z + 0.5
      },
      maxDistance: 1.5,
      excludeNames: [player.name]
    }).forEach(entity => {
      const dx = entity.location.x - (blockPos.x + 0.5);
      const dz = entity.location.z - (blockPos.z + 0.5);
      const dist = Math.sqrt(dx * dx + dz * dz);
      if (dist < 0.1) {
        return;
      }
      try {
        entity.applyImpulse({
          x: dx / dist * 0.15,
          y: 0,
          z: dz / dist * 0.15
        });
      } catch (e) {}
    });
  }
  removeCrawlBlock(player) {
    const blockPos = this.crawlBlocks.get(player.name);
    if (blockPos) {
      try {
        player.dimension.getBlock(blockPos).setType("minecraft:air");
      } catch (e) {}
      this.crawlBlocks.delete(player.name);
    }
  }
  handleIncapacitated(player, playerData) {
    player.addEffect("weakness", 40, {
      amplifier: 255,
      showParticles: false
    });
    player.addEffect("slowness", 40, {
      amplifier: 1,
      showParticles: false
    });
    player.runCommand("effect @s resistance 2 255 true");
    this.updateCrawlBlock(player);
    if (system.currentTick % 30 === 0) {
      player.addEffect("darkness", 40);
    }
    if (player.hasTag("revival_receiving_help")) {
      const revivers = this.stateManager.findPlayersInRadius(player, 50, {
        include: ["revival_providing_help"],
        exclude: ["revival_incapacitated"]
      });
      if (!revivers.length) {
        player.removeTag("revival_receiving_help");
        return;
      }
      const progress = playerData.revivalProgress + 1;
      const percentage = Math.floor(progress / 140 * 100);
      if (progress >= 140) {
        [player, ...revivers].forEach(p => p.onScreenDisplay.setActionBar(`§7Getting Revived §a${percentage}%`));
        this.completeRevival(player);
      } else {
        this.stateManager.updateRevivalProgress(player.name, progress);
        [player, ...revivers].forEach(p => p.onScreenDisplay.setActionBar(`§7Getting Revived §a${percentage}%`));
      }
    } else {
      const drainRate = player.isJumping ? 1 : 0.05;
      let timeLeft = (this.deathTimers.get(player.name) ?? 60) - drainRate;
      if (timeLeft <= 0) {
        this.killPlayer(player);
        return;
      }
      this.deathTimers.set(player.name, timeLeft);
      player.onScreenDisplay.setActionBar(`§7Hold Jump to Give Up §c${Math.floor(timeLeft / 60 * 100)}%`);
      this.stateManager.resetRevivalProgress(player.name);
    }
  }
  handleActive(player) {
    if (this.cameraLocks.has(player.name)) {
      return;
    }
    const nearby = this.stateManager.findPlayersInRadius(player, 2, {
      include: ["revival_incapacitated"]
    })[0];
    if (nearby && player.isSneaking && this.utils.isWithinRadius(player.location, nearby.location, 2)) {
      if (!this.isPlayerFacing(player, nearby)) {
        if (player.hasTag("revival_providing_help")) {
          this.cancelRevival(player);
        }
        return;
      }
      if (!player.hasTag("revival_providing_help")) {
        player.addTag("revival_providing_help");
        nearby.addTag("revival_receiving_help");
        player.playAnimation("animation.s7d.cpr", {
          blendOutTime: 0.2
        });
        player.dimension.playSound("random.orb", player.location, {
          volume: 0.3,
          pitch: 1.2
        });
        player.runCommand("hud @s hide status_effects");
        this.startRevivalCamera(player, nearby);
      } else {
        this.updateRevivalCamera(player, nearby);
      }
      if (system.currentTick % 1 === 0) {
        player.addEffect("slowness", 2, {
          amplifier: 10,
          showParticles: false
        });
      }
    } else if (player.hasTag("revival_providing_help")) {
      this.cancelRevival(player);
    }
  }
  isPlayerFacing(player, target) {
    const viewDir = player.getViewDirection();
    const toTarget = {
      x: target.location.x - player.location.x,
      y: target.location.y - player.location.y,
      z: target.location.z - player.location.z
    };
    const length = Math.sqrt(toTarget.x ** 2 + toTarget.y ** 2 + toTarget.z ** 2);
    toTarget.x /= length;
    toTarget.y /= length;
    toTarget.z /= length;
    return viewDir.x * toTarget.x + viewDir.y * toTarget.y + viewDir.z * toTarget.z > 0.5;
  }
  determinePlayerDisplayContext(player) {
    if (player.hasTag("revival_incapacitated")) {
      if (player.hasTag("revival_receiving_help")) {
        return "being_revived";
      } else {
        return "incapacitated";
      }
    }
    const nearby = this.stateManager.findPlayersInRadius(player, 2, {
      include: ["revival_incapacitated"]
    })[0];
    if (nearby) {
      if (player.hasTag("revival_providing_help")) {
        return "reviving_other";
      } else {
        return "can_revive";
      }
    } else {
      return "normal";
    }
  }
  completeRevival(player) {
    this.stateManager.findPlayersInRadius(player, 50, {
      include: ["revival_providing_help"]
    }).forEach(helper => {
      this.endRevivalCamera(helper);
      helper.removeTag("revival_providing_help");
      helper.playAnimation("animation.s7d.cpr.cancel", {
        blendOutTime: 0.2
      });
      helper.onScreenDisplay.setActionBar("");
      helper.runCommand("hud @s reset status_effects");
    });
    this.restorePlayer(player);
    player.dimension.playSound("random.levelup", player.location, {
      volume: 0.5,
      pitch: 1
    });
    try {
      const baseY = player.location.y + 0.5;
      for (let i = 0; i < 10; i++) {
        const angle = Math.PI * 2 * i / 10;
        const radius = 0.8 + Math.random() * 0.2;
        player.dimension.spawnParticle("revival:revived_particle", {
          x: player.location.x + Math.cos(angle) * radius,
          y: baseY + Math.random() * 0.2,
          z: player.location.z + Math.sin(angle) * radius
        });
      }
      for (let i = 0; i < 20; i++) {
        const angle = Math.random() * Math.PI * 2;
        const radius = Math.random() * 1.2;
        player.dimension.spawnParticle("revival:revived_small_particle", {
          x: player.location.x + Math.cos(angle) * radius,
          y: baseY + Math.random() * 0.4,
          z: player.location.z + Math.sin(angle) * radius
        });
      }
    } catch (e) {}
    world.sendMessage(`§a${player.name} §7has been revived!`);
  }
  incapacitatePlayer(player) {
    if (player.getGameMode() === GameMode.spectator) {
      return;
    }
    player.addTag("revival_incapacitated");
    this.deathTimers.set(player.name, 60);
    this.toggleState(player, true);
    try {
      player.getComponent("minecraft:health").setCurrentValue(3);
    } catch (e) {}
    player.runCommand("hud @s hide status_effects");
    this.stateManager.updatePlayerData(player.name, {
      revivalProgress: 0,
      isIncapacitated: true
    });
  }
  restorePlayer(player) {
    if (player.hasTag("revival_incapacitated")) {
      ["darkness", "weakness", "resistance", "slowness"].forEach(e => player.removeEffect(e));
      player.removeTag("revival_incapacitated");
      this.deathTimers.delete(player.name);
      this.removeCrawlBlock(player);
      this.toggleState(player, false);
      this.stateManager.updatePlayerData(player.name, {
        revivalProgress: 0,
        isIncapacitated: false
      });
      player.runCommand("hud @s reset status_effects");
      player.onScreenDisplay.setActionBar("");
    }
    player.removeTag("revival_receiving_help");
  }
  killPlayer(player) {
    player.addTag("revival_timer_death");
    this.removeCrawlBlock(player);
    const deathContext = this.stateManager.getDeathContext(player.name);
    this.deathTimers.delete(player.name);
    ["revival_incapacitated", "revival_receiving_help", "revival_visual_state"].forEach(tag => player.removeTag(tag));
    ["darkness", "weakness", "resistance", "slowness"].forEach(e => player.removeEffect(e));
    this.stateManager.findPlayersInRadius(player, 50, {
      include: ["revival_providing_help"]
    }).forEach(helper => {
      helper.removeTag("revival_providing_help");
      helper.playAnimation("animation.s7d.cpr.cancel", {
        blendOutTime: 0.2
      });
      helper.onScreenDisplay.setActionBar("");
      helper.runCommand("hud @s reset status_effects");
      this.endRevivalCamera(helper);
    });
    player.onScreenDisplay.setActionBar("");
    player.runCommand("hud @s reset status_effects");
    this.stateManager.updatePlayerData(player.name, {
      revivalProgress: 0,
      isIncapacitated: false
    });
    player.kill();
    if (deathContext?.killer) {
      const killer = deathContext.killer;
      world.sendMessage(killer.typeId === "minecraft:player" ? `§c${player.name} §7was killed by §c${killer.name}` : `§c${player.name} §7died from §c${killer.typeId.replace("minecraft:", "")}`);
    } else if (deathContext?.cause === "fall") {
      world.sendMessage(`§c${player.name} §7died from fall damage`);
    } else {
      world.sendMessage(`§c${player.name} §7died from their injuries`);
    }
    this.stateManager.clearDeathContext(player.name);
  }
  toggleState(player, incap) {
    player[incap ? "addTag" : "removeTag"]("revival_incapacitated");
    player[incap ? "addTag" : "removeTag"]("revival_visual_state");
  }
  startRevivalCamera(player, target) {
    this.cameraStates.set(player.name, {
      ticks: 0,
      targetName: target.name
    });
    try {
      player.camera.setCamera("minecraft:free", {
        easeOptions: {
          easeTime: 0.5,
          easeType: "InOutSine"
        },
        location: {
          x: target.location.x,
          y: target.location.y + 2,
          z: target.location.z
        },
        rotation: {
          x: 45,
          y: 0
        },
        facingLocation: target.location
      });
    } catch (e) {}
  }
  updateRevivalCamera(player, target) {
    const state = this.cameraStates.get(player.name);
    if (!state) {
      return;
    }
    state.ticks++;
    const yOffset = 2 + Math.min(state.ticks / 140, 1);
    try {
      player.camera.setCamera("minecraft:free", {
        easeOptions: {
          easeTime: 0.1,
          easeType: "Linear"
        },
        location: {
          x: target.location.x,
          y: target.location.y + yOffset,
          z: target.location.z
        },
        rotation: {
          x: 45,
          y: 0
        },
        facingLocation: target.location
      });
    } catch (e) {}
  }
  endRevivalCamera(player) {
    this.cameraStates.delete(player.name);
    this.cameraLocks.set(player.name, true);
    try {
      player.camera.clear();
    } catch (e) {}
    system.runTimeout(() => {
      try {
        player.camera.clear();
      } catch (e) {}
      system.runTimeout(() => this.cameraLocks.delete(player.name), 5);
    }, 2);
  }
  cancelRevival(player) {
    player.removeTag("revival_providing_help");
    player.playAnimation("animation.s7d.cpr.cancel", {
      blendOutTime: 0.2
    });
    player.onScreenDisplay.setActionBar("");
    player.runCommand("hud @s reset status_effects");
    this.endRevivalCamera(player);
  }
  cleanupPlayer(playerName) {
    this.deathTimers.delete(playerName);
    this.cameraStates.delete(playerName);
    this.cameraLocks.delete(playerName);
    const blockPos = this.crawlBlocks.get(playerName);
    if (blockPos) {
      try {
        const players = world.getAllPlayers();
        if (players.length > 0) {
          players[0].dimension.getBlock(blockPos).setType("minecraft:air");
        }
      } catch (e) {}
      this.crawlBlocks.delete(playerName);
    }
  }
}