import * as enums from '../enums.js';
import * as errors from '../errors.js';
import { ItemStack, ItemTypes, Container, ContainerSlot, ItemType } from '../items.js';
import { Block, BlockPermutation, BlockTypes, BlockType } from '../blocks.js';
import { Entity } from '../entity.js';
import { Player } from '../player.js';
import { World, Dimension } from '../world.js';
import { Vector3Utils } from '../vector.js';

class MolangVariableMap {
  constructor() { this._v = new Map(); }
  setFloat(id, value) { this._v.set(id, value); }
  setColorRGB(id, color) { this._v.set(id, color); }
  setColorRGBA(id, color) { this._v.set(id, color); }
  setSpeedAndDirection(id, speed, direction) { this._v.set(id, { speed, direction }); }
  setVector3(id, vector) { this._v.set(id, vector); }
}

class BlockVolume {
  constructor(from, to) { this.from = from; this.to = to; }
  getMin() {
    return { x: Math.min(this.from.x, this.to.x), y: Math.min(this.from.y, this.to.y), z: Math.min(this.from.z, this.to.z) };
  }
  getMax() {
    return { x: Math.max(this.from.x, this.to.x), y: Math.max(this.from.y, this.to.y), z: Math.max(this.from.z, this.to.z) };
  }
  getSpan() {
    const min = this.getMin(), max = this.getMax();
    return { x: max.x - min.x + 1, y: max.y - min.y + 1, z: max.z - min.z + 1 };
  }
  isInside(loc) {
    const min = this.getMin(), max = this.getMax();
    return loc.x >= min.x && loc.x <= max.x && loc.y >= min.y && loc.y <= max.y && loc.z >= min.z && loc.z <= max.z;
  }
}

/** Builds the @minecraft/server namespace object for one simulator context. */
export function buildServer(ctx) {
  const system = {
    get currentTick() { return ctx.system.currentTick; },
    run: (cb) => ctx.system.run(cb),
    runTimeout: (cb, t) => ctx.system.runTimeout(cb, t),
    runInterval: (cb, t) => ctx.system.runInterval(cb, t),
    clearRun: (id) => ctx.system.clearRun(id),
    runJob: (gen) => ctx.system.runJob(gen),
    clearJob: (id) => ctx.system.clearJob(id),
    waitTicks: (t) => ctx.system.waitTicks(t),
    afterEvents: ctx.events.system.afterEvents,
    beforeEvents: ctx.events.system.beforeEvents,
    serverSystemInfo: { memoryTier: 'Low', platformType: 'Mobile' },
    sendScriptEvent(id, message) {
      ctx.events.system.afterEvents.scriptEventReceive.emit({
        id, message, sourceType: 'Server', initiator: undefined, sourceBlock: undefined, sourceEntity: undefined,
      });
    },
  };

  const EntityTypes = {
    get(id) { return id ? { id: id.includes(':') ? id : `minecraft:${id}` } : undefined; },
    getAll() { return [...ctx.registry.entities].map((id) => ({ id })); },
  };

  const EffectTypes = {
    get(id) { return { getName: () => id }; },
    getAll() { return []; },
  };

  return {
    // singletons
    world: ctx.world,
    system,

    // value classes
    ItemStack,
    BlockPermutation,
    MolangVariableMap,
    BlockVolume,
    BlockLocationIterator: class {},

    // type registries
    ItemTypes,
    BlockTypes,
    EntityTypes,
    EffectTypes,
    ItemType,
    BlockType,

    // reference classes (instanceof checks in addon code)
    Entity,
    Player,
    Block,
    Dimension,
    World,
    Container,
    ContainerSlot,

    // constants
    TicksPerSecond: 20,
    TicksPerDay: 24000,
    MinimumWorldHeight: -64,
    MaximumWorldHeight: 320,
    HudElementsCount: 13,

    // helpers some addons import from @minecraft/server-like helpers
    Vector3Utils,

    // enums
    ...enums,

    // errors
    ...errors,
  };
}
