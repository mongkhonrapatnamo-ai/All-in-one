import { Block, BlockPermutation, BlockStore } from './blocks.js';
import { Entity } from './entity.js';
import { Player, formatMessage } from './player.js';
import { blockPos, vec, Vector3Utils } from './vector.js';
import { WeatherType } from './enums.js';

const DIMENSION_RANGES = {
  'minecraft:overworld': { min: -64, max: 320 },
  'minecraft:nether': { min: 0, max: 128 },
  'minecraft:the_end': { min: 0, max: 256 },
};

export class Dimension {
  constructor(ctx, id) {
    this.ctx = ctx;
    this.id = id;
    this.heightRange = DIMENSION_RANGES[id] ?? { min: -64, max: 320 };
    this.store = new BlockStore({ groundLevel: id === 'minecraft:overworld' ? 63 : 32 });
  }

  _getPermutation(loc) { return this.store.get(blockPos(loc)); }
  _setPermutation(loc, perm) { this.store.set(blockPos(loc), perm); }
  _blockContainer(loc, size) { return this.store.container(blockPos(loc), size); }
  _blockData(loc) { return this.store.blockData(blockPos(loc)); }

  getBlock(location) {
    const p = blockPos(location);
    if (p.y < this.heightRange.min || p.y >= this.heightRange.max) return undefined;
    return new Block(this, p);
  }

  getBlockAbove(location, options) { return this.getBlock({ ...blockPos(location), y: blockPos(location).y + 1 }); }
  getBlockBelow(location) { return this.getBlock({ ...blockPos(location), y: blockPos(location).y - 1 }); }

  getTopmostBlock(locationXZ, minHeight = this.heightRange.min) {
    for (let y = this.heightRange.max - 1; y >= minHeight; y--) {
      const b = this.getBlock({ x: locationXZ.x, y, z: locationXZ.z });
      if (b && !b.isAir) return b;
    }
    return undefined;
  }

  setBlockType(location, blockType) { this.getBlock(location)?.setType(blockType); }
  setBlockPermutation(location, permutation) { this.getBlock(location)?.setPermutation(permutation); }

  fillBlocks(from, to, block) {
    const perm = block instanceof BlockPermutation ? block : BlockPermutation.resolve(typeof block === 'string' ? block : block.id);
    const a = blockPos(from), b = blockPos(to);
    let count = 0;
    for (let x = Math.min(a.x, b.x); x <= Math.max(a.x, b.x); x++) {
      for (let y = Math.min(a.y, b.y); y <= Math.max(a.y, b.y); y++) {
        for (let z = Math.min(a.z, b.z); z <= Math.max(a.z, b.z); z++) {
          if (y < this.heightRange.min || y >= this.heightRange.max) continue;
          this.store.set({ x, y, z }, perm);
          count++;
        }
      }
    }
    return { getBlockCount: () => count, getBlocks: () => [] };
  }

  spawnEntity(identifier, location, options = {}) {
    const typeId = String(identifier).includes(':') ? String(identifier) : `minecraft:${identifier}`;
    const entity = new Entity(this.ctx, typeId, { location: vec(location), dimension: this });
    this.ctx.world._addEntity(entity);
    this.ctx.logger.info('spawn', `spawn ${entity.describe()} ที่ ${fmt(entity.location)}`);
    this.ctx.events.world.afterEvents.entitySpawn.emit({ entity, cause: 'Spawned' });
    return entity;
  }

  spawnItem(itemStack, location) {
    const entity = new Entity(this.ctx, 'minecraft:item', { location: vec(location), dimension: this });
    entity._itemStack = itemStack;
    entity.getComponent = (id) => {
      if (id === 'minecraft:item' || id === 'item') return { typeId: 'minecraft:item', itemStack };
      return Entity.prototype.getComponent.call(entity, id);
    };
    this.ctx.world._addEntity(entity);
    this.ctx.logger.info('spawn', `drop ไอเทม ${itemStack.typeId} x${itemStack.amount} ที่ ${fmt(entity.location)}`);
    this.ctx.events.world.afterEvents.entitySpawn.emit({ entity, cause: 'Spawned' });
    return entity;
  }

  spawnParticle(effectName, location, molangVariables) {
    this.ctx.logger.trace('particle', `${effectName} ที่ ${fmt(location)}`);
  }

  getEntities(options = {}) {
    let list = this.ctx.world._entities.filter((e) => e.dimension === this && e.isValid);
    list = list.filter((e) => e.matches(options));
    if (options.closest || options.farthest) {
      const origin = options.location ?? { x: 0, y: 0, z: 0 };
      list.sort((a, b) => Vector3Utils.distance(a.location, origin) - Vector3Utils.distance(b.location, origin));
      if (options.closest) list = list.slice(0, options.closest);
      if (options.farthest) list = list.slice(-options.farthest);
    }
    return list;
  }

  getEntitiesAtBlockLocation(location) {
    const p = blockPos(location);
    return this.getEntities().filter((e) => {
      const q = blockPos(e.location);
      return q.x === p.x && q.y === p.y && q.z === p.z;
    });
  }

  getPlayers(options = {}) {
    return this.getEntities({ ...options, type: 'minecraft:player' });
  }

  getEntitiesFromRay() { return []; }
  getBlockFromRay(location, direction, options = {}) {
    const max = options.maxDistance ?? 12;
    for (let t = 0; t <= max; t += 0.2) {
      const p = { x: location.x + direction.x * t, y: location.y + direction.y * t, z: location.z + direction.z * t };
      const b = this.getBlock(p);
      if (b && !b.isAir) return { block: b, face: 'Up', faceLocation: { x: 0.5, y: 0.5, z: 0.5 } };
    }
    return undefined;
  }

  createExplosion(location, radius, options = {}) {
    this.ctx.logger.info('explosion', `ระเบิดรัศมี ${radius} ที่ ${fmt(location)}`);
    const ev = { dimension: this, source: options.source, getImpactedBlocks: () => [] };
    const before = this.ctx.events.world.beforeEvents.explosion.emit({ ...ev, cancel: false, setImpactedBlocks: () => {} });
    if (before.cancel) {
      this.ctx.logger.info('explosion', 'ถูกยกเลิกโดยสคริปต์ (beforeEvents.explosion)');
      return false;
    }
    if (options.breaksBlocks !== false) {
      const c = blockPos(location);
      const r = Math.ceil(radius);
      for (let x = -r; x <= r; x++) for (let y = -r; y <= r; y++) for (let z = -r; z <= r; z++) {
        if (Math.hypot(x, y, z) > radius) continue;
        const b = this.getBlock({ x: c.x + x, y: c.y + y, z: c.z + z });
        if (b && !b.isAir && b.typeId !== 'minecraft:bedrock') b.setType('minecraft:air');
      }
    }
    this.ctx.events.world.afterEvents.explosion.emit(ev);
    return true;
  }

  playSound(soundId, location, options) {
    this.ctx.logger.trace('sound', `dimension playSound ${soundId} ที่ ${fmt(location)}`);
  }

  runCommand(command) {
    return this.ctx.commands.run(command, { dimension: this, location: { x: 0, y: 64, z: 0 } });
  }
  async runCommandAsync(command) { return this.runCommand(command); }

  getWeather() { return this.ctx.world._weather; }
  setWeather(weatherType, duration) { this.ctx.world._setWeather(weatherType, duration); }

  containsBlock() { return false; }
  getBlocks() { return { getBlockLocationIterator: () => [] }; }
}

/* ------------------------------------------------------------ scoreboard */

class ScoreboardObjective {
  constructor(scoreboard, id, displayName) {
    this._sb = scoreboard;
    this.id = id;
    this.displayName = displayName ?? id;
    this.scores = new Map();
    this.isValid = true;
  }
  _key(participant) {
    if (typeof participant === 'string') return participant;
    if (participant?.displayName) return participant.displayName;
    if (participant?.name) return participant.name;
    if (participant?.id) return `entity:${participant.id}`;
    return String(participant);
  }
  getScore(participant) { return this.scores.get(this._key(participant)); }
  setScore(participant, score) { this.scores.set(this._key(participant), score); }
  addScore(participant, delta) {
    const k = this._key(participant);
    const next = (this.scores.get(k) ?? 0) + delta;
    this.scores.set(k, next);
    return next;
  }
  removeParticipant(participant) { return this.scores.delete(this._key(participant)); }
  hasParticipant(participant) { return this.scores.has(this._key(participant)); }
  getParticipants() {
    return [...this.scores.keys()].map((name) => ({ displayName: name, type: 'FakePlayer', getEntity: () => undefined }));
  }
  getScores() {
    return [...this.scores.entries()].map(([name, score]) => ({
      participant: { displayName: name, type: 'FakePlayer' }, score,
    }));
  }
}

class Scoreboard {
  constructor(ctx) { this.ctx = ctx; this.objectives = new Map(); this.displaySlots = new Map(); }
  addObjective(objectiveId, displayName) {
    if (this.objectives.has(objectiveId)) throw new Error(`objective "${objectiveId}" มีอยู่แล้ว`);
    const obj = new ScoreboardObjective(this, objectiveId, displayName);
    this.objectives.set(objectiveId, obj);
    this.ctx.logger.trace('scoreboard', `สร้าง objective ${objectiveId}`);
    return obj;
  }
  getObjective(objectiveId) { return this.objectives.get(objectiveId); }
  getObjectives() { return [...this.objectives.values()]; }
  removeObjective(objective) {
    const id = typeof objective === 'string' ? objective : objective.id;
    return this.objectives.delete(id);
  }
  setObjectiveAtDisplaySlot(slot, options) {
    const obj = options?.objective;
    this.displaySlots.set(slot, obj);
    return obj;
  }
  getObjectiveAtDisplaySlot(slot) {
    const objective = this.displaySlots.get(slot);
    return objective ? { objective, sortOrder: 'Descending' } : undefined;
  }
  clearObjectiveAtDisplaySlot(slot) { const o = this.displaySlots.get(slot); this.displaySlots.delete(slot); return o; }
  getParticipants() {
    const all = new Set();
    for (const o of this.objectives.values()) for (const p of o.scores.keys()) all.add(p);
    return [...all].map((displayName) => ({ displayName, type: 'FakePlayer' }));
  }
}

/* ----------------------------------------------------------------- world */

export class World {
  constructor(ctx) {
    this.ctx = ctx;
    this._dimensions = new Map();
    for (const id of Object.keys(DIMENSION_RANGES)) this._dimensions.set(id, new Dimension(ctx, id));
    this._entities = [];
    this._dynamic = new Map();
    this.scoreboard = new Scoreboard(ctx);
    this._absoluteTime = 0;
    this._timeOfDay = 1000;
    this._weather = WeatherType.Clear;
    this._defaultSpawn = { x: 0, y: 64, z: 0 };
    this.isHardcore = false;
    this.gameRules = makeGameRules(ctx);
    this.structureManager = {
      createFromWorld: () => { throw new Error('structureManager ยังไม่รองรับใน MCSim'); },
      get: () => undefined,
      getIds: () => [],
      place: () => { ctx.logger.warn('world', 'structureManager.place() ถูกข้ามใน MCSim'); },
      delete: () => false,
    };
  }

  /* --------------------------------------------------------- dimensions */

  getDimension(dimensionId) {
    const id = String(dimensionId).includes(':') ? String(dimensionId) : `minecraft:${dimensionId}`;
    const dim = this._dimensions.get(id);
    if (!dim) throw new Error(`ไม่มีมิติ "${dimensionId}" (ใช้ได้: overworld, nether, the_end)`);
    return dim;
  }

  /* ------------------------------------------------------------ players */

  getAllPlayers() { return this._entities.filter((e) => e instanceof Player && e.isValid); }
  getPlayers(options = {}) { return this.getAllPlayers().filter((p) => p.matches(options)); }
  getEntity(id) { return this._entities.find((e) => e.id === String(id) && e.isValid); }

  sendMessage(message) {
    const text = formatMessage(message, this.ctx);
    this.ctx.logger.chat('broadcast', text);
    this.ctx.ui.push({ kind: 'broadcast', text });
    this.ctx.stats.messages++;
  }

  playSound(soundId, location, options) { this.ctx.logger.trace('sound', `world playSound ${soundId}`); }
  playMusic() {}
  queueMusic() {}
  stopMusic() {}

  /* -------------------------------------------------- dynamic properties */

  setDynamicProperty(identifier, value) {
    if (value === undefined) this._dynamic.delete(identifier);
    else this._dynamic.set(identifier, value);
    this.ctx.logger.trace('dynprop', `world.${identifier} = ${JSON.stringify(value)}`);
  }
  getDynamicProperty(identifier) { return this._dynamic.get(identifier); }
  getDynamicPropertyIds() { return [...this._dynamic.keys()]; }
  getDynamicPropertyTotalByteCount() {
    return [...this._dynamic.entries()].reduce((n, [k, v]) => n + k.length + JSON.stringify(v ?? null).length, 0);
  }
  clearDynamicProperties() { this._dynamic.clear(); }

  /* ---------------------------------------------------------------- time */

  getAbsoluteTime() { return this._absoluteTime; }
  setAbsoluteTime(t) { this._absoluteTime = t; this._timeOfDay = t % 24000; }
  getTimeOfDay() { return this._timeOfDay; }
  setTimeOfDay(t) { this._timeOfDay = typeof t === 'number' ? t % 24000 : 1000; }
  getDay() { return Math.floor(this._absoluteTime / 24000); }
  getMoonPhase() { return this.getDay() % 8; }
  setDefaultSpawnLocation(loc) { this._defaultSpawn = { ...loc }; }
  getDefaultSpawnLocation() { return { ...this._defaultSpawn }; }

  _setWeather(weatherType, duration) {
    const previous = this._weather;
    if (previous === weatherType) return;
    const before = this.ctx.events.world.beforeEvents.weatherChange.emit({
      dimension: 'minecraft:overworld', previousWeather: previous, newWeather: weatherType, duration, cancel: false,
    });
    if (before.cancel) return;
    this._weather = weatherType;
    this.ctx.logger.info('world', `สภาพอากาศ ${previous} → ${weatherType}`);
    this.ctx.events.world.afterEvents.weatherChange.emit({
      dimension: 'minecraft:overworld', previousWeather: previous, newWeather: weatherType,
    });
  }

  /* ------------------------------------------------------ entity registry */

  _addEntity(entity) {
    this._entities.push(entity);
    this.ctx.stats.entitiesSpawned++;
    if (this._entities.length > 500) {
      this.ctx.logger.warn('world', `จำนวนเอนทิตี ${this._entities.length} ตัว — บนมือถืออาจกระตุกหนัก`);
    }
  }

  _removeEntity(entity) {
    const i = this._entities.indexOf(entity);
    if (i >= 0) this._entities.splice(i, 1);
  }

  _playerJoin(player) {
    this._addEntity(player);
    this.ctx.logger.info('world', `${player.name} เข้าเกม (${player.clientSystemInfo.platformType})`);
    this.ctx.events.world.afterEvents.playerJoin.emit({ playerId: player.id, playerName: player.name });
    this.ctx.events.world.afterEvents.playerSpawn.emit({ player, initialSpawn: true });
  }

  _playerLeave(player) {
    this.ctx.events.world.beforeEvents.playerLeave.emit({ player });
    this.ctx.logger.info('world', `${player.name} ออกจากเกม`);
    this.ctx.events.world.afterEvents.playerLeave.emit({ playerId: player.id, playerName: player.name });
    this._removeEntity(player);
    player._valid = false;
  }

  toJSON() {
    return {
      time: this._timeOfDay,
      day: this.getDay(),
      weather: this._weather,
      entityCount: this._entities.length,
      players: this.getAllPlayers().map((p) => p.toJSON()),
      entities: this._entities.filter((e) => !(e instanceof Player)).slice(0, 100).map((e) => e.toJSON()),
      dynamicProperties: Object.fromEntries(this._dynamic),
      scoreboard: this.scoreboard.getObjectives().map((o) => ({
        id: o.id, displayName: o.displayName, scores: Object.fromEntries(o.scores),
      })),
      blockChanges: this.getDimension('overworld').store.changes().slice(0, 200),
    };
  }
}

function makeGameRules(ctx) {
  const store = {
    commandBlockOutput: true, doDayLightCycle: true, doEntityDrops: true, doFireTick: true,
    doImmediateRespawn: false, doInsomnia: true, doMobLoot: true, doMobSpawning: true,
    doTileDrops: true, doWeatherCycle: true, drowningDamage: true, fallDamage: true,
    fireDamage: true, keepInventory: false, mobGriefing: true, pvp: true, randomTickSpeed: 1,
    sendCommandFeedback: true, showCoordinates: false, showDeathMessages: true, showTags: true,
    tntExplodes: true,
  };
  return new Proxy(store, {
    set(target, prop, value) {
      const old = target[prop];
      target[prop] = value;
      ctx.logger.trace('gamerule', `${String(prop)}: ${old} → ${value}`);
      ctx.events?.world?.afterEvents?.gameRuleChange?.emit({ rule: String(prop), value });
      return true;
    },
  });
}

function fmt(v) { return `${Math.round(v.x)},${Math.round(v.y)},${Math.round(v.z)}`; }
