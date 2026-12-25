import { system, world } from "@minecraft/server";
import { PlayerStateManager } from "../../../SSGVudXy9lE2u3/gwPco0EdyVGQHX/evRNWxq1lLqJGx/Lk8DW2SQXoceJt";
import { RevivalHandler } from "../../../9fsOPgtCfzirTf/s34qGSlbo0vJkn/eFRGnzbjLNbiHh/niFmL5qjAQfQT4";
class RevivalCore {
  constructor() {
    this.stateManager = new PlayerStateManager();
    this.revivalHandler = new RevivalHandler(this.stateManager, this);
  }
  isInWaterOrLava(player) {
    try {
      const blockAtFeet = player.dimension.getBlock(player.location);
      if (blockAtFeet) {
        const feetType = blockAtFeet.typeId;
        if (feetType === "minecraft:lava" || feetType === "minecraft:flowing_lava") {
          return true;
        }
      }
      const headLocation = {
        x: player.location.x,
        y: player.location.y + 1,
        z: player.location.z
      };
      const blockAtHead = player.dimension.getBlock(headLocation);
      if (blockAtHead) {
        const headType = blockAtHead.typeId;
        if (headType === "minecraft:water" || headType === "minecraft:flowing_water") {
          return true;
        }
      }
      return false;
    } catch (e) {
      return false;
    }
  }
  initialize() {
    try {
      const ow = world.getDimension("overworld");
      ow.runCommand("gamerule doimmediaterespawn true");
      ow.runCommand("gamerule showdeathmessages false");
    } catch (e) {}
    world.afterEvents.entityDie.subscribe(({
      deadEntity,
      damageSource
    }) => {
      if (deadEntity.typeId !== "minecraft:player" || deadEntity.hasTag("revival_timer_death") || deadEntity.hasTag("revival_incapacitated")) {
        if (deadEntity.hasTag("revival_timer_death")) {
          deadEntity.removeTag("revival_timer_death");
        }
        return;
      }
      if (this.isInWaterOrLava(deadEntity)) {
        deadEntity.addTag("revival_skip_system");
        return;
      }
      const killer = damageSource.damagingEntity;
      const cause = damageSource.cause;
      let deathMessage;
      if (killer?.typeId === "minecraft:player") {
        deathMessage = `${deadEntity.name} §7got knocked down by §f${killer.name}`;
      } else if (cause === "fall") {
        deathMessage = `${deadEntity.name} §7got knocked down by §ffall damage`;
      } else if (killer?.typeId) {
        deathMessage = `${deadEntity.name} §7got knocked down by §f${killer.typeId.replace("minecraft:", "")}`;
      } else {
        deathMessage = `${deadEntity.name} §7got knocked down`;
      }
      world.sendMessage(deathMessage);
      this.stateManager.setDeathContext(deadEntity.name, {
        location: deadEntity.location,
        dimension: deadEntity.dimension,
        killer,
        cause
      });
    });
    world.afterEvents.playerSpawn.subscribe(({
      player,
      initialSpawn
    }) => {
      if (initialSpawn) {
        return;
      }
      if (player.hasTag("revival_skip_system")) {
        player.removeTag("revival_skip_system");
        this.stateManager.clearDeathContext(player.name);
        return;
      }
      const ctx = this.stateManager.getDeathContext(player.name);
      if (!ctx) {
        return;
      }
      try {
        player.teleport(ctx.location, {
          dimension: ctx.dimension,
          keepVelocity: false
        });
        this.revivalHandler.incapacitatePlayer(player);
      } catch (e) {}
    });
    world.beforeEvents.playerLeave.subscribe(({
      player
    }) => {
      this.revivalHandler.cleanupPlayer(player.name);
      this.stateManager.clearDeathContext(player.name);
    });
    system.runInterval(() => {
      world.getPlayers().forEach(player => {
        this.revivalHandler.processPlayerTick(player);
        this.stateManager.updatePlayerDisplay(player, this.revivalHandler.determinePlayerDisplayContext(player));
      });
    }, 1);
  }
}
system.run(() => new RevivalCore().initialize());
null;
undefined;
null;
9990;
undefined;