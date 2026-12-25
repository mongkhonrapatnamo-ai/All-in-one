import { world, system } from "@minecraft/server";

let golem = null;
world.afterEvents.worldLoad.subscribe(() => {
  system.runTimeout(() => {
    const p = world.getAllPlayers()[0];
    if (!p) return;
    golem = p.dimension.spawnEntity("arena:golem", { x: p.location.x + 3, y: p.location.y, z: p.location.z + 4 });
  }, 10);
});

world.afterEvents.itemUse.subscribe(({ source, itemStack }) => {
  if (itemStack.typeId !== "arena:wand") return;
  source.playAnimation("animation.arena_test.dance");
  if (golem?.isValid) {
    golem.playAnimation("animation.golem.wave", { blendOutTime: 0.3 });
    golem.setProperty("arena:glow", golem.getProperty("arena:glow") ? 0 : 1);
  }
  source.dimension.spawnParticle("arena:spark", { x: source.location.x, y: source.location.y + 1.5, z: source.location.z + 1 });
});
