import { Container, ItemStack } from './items.js';
import { InvalidEntityError } from './errors.js';
import { vec, viewDirection, Vector3Utils } from './vector.js';
import { EntityDamageCause, EquipmentSlot } from './enums.js';

let nextId = 1;

/** Default health per entity type; anything unknown gets 20 like a player. */
const DEFAULT_HEALTH = new Map([
  ['minecraft:player', 20], ['minecraft:zombie', 20], ['minecraft:skeleton', 20],
  ['minecraft:creeper', 20], ['minecraft:cow', 10], ['minecraft:pig', 10],
  ['minecraft:chicken', 4], ['minecraft:sheep', 8], ['minecraft:villager', 20],
  ['minecraft:ender_dragon', 200], ['minecraft:wither', 300], ['minecraft:iron_golem', 100],
  ['minecraft:armor_stand', 6], ['minecraft:item', 5],
]);

const FAMILIES = new Map([
  ['minecraft:player', ['player', 'mob']],
  ['minecraft:zombie', ['zombie', 'undead', 'monster', 'mob']],
  ['minecraft:skeleton', ['skeleton', 'undead', 'monster', 'mob']],
  ['minecraft:creeper', ['creeper', 'monster', 'mob']],
  ['minecraft:cow', ['cow', 'animal', 'mob']],
  ['minecraft:pig', ['pig', 'animal', 'mob']],
  ['minecraft:sheep', ['sheep', 'animal', 'mob']],
  ['minecraft:chicken', ['chicken', 'animal', 'mob']],
  ['minecraft:villager', ['villager', 'mob']],
]);

class HealthComponent {
  constructor(entity, max) {
    this.typeId = 'minecraft:health';
    this.entity = entity;
    this.defaultValue = max;
    this.effectiveMax = max;
    this.effectiveMin = 0;
    this._value = max;
  }
  get currentValue() { return this._value; }
  get isValid() { return this.entity.isValid; }
  setCurrentValue(v) {
    const clamped = Math.max(this.effectiveMin, Math.min(this.effectiveMax, v));
    const old = this._value;
    this._value = clamped;
    if (clamped !== old) this.entity._onHealthChanged(old, clamped);
    return true;
  }
  resetToDefaultValue() { this.setCurrentValue(this.defaultValue); }
  resetToMaxValue() { this.setCurrentValue(this.effectiveMax); }
  resetToMinValue() { this.setCurrentValue(this.effectiveMin); }
}

class EquippableComponent {
  constructor(entity) {
    this.typeId = 'minecraft:equippable';
    this.entity = entity;
    this._slots = new Map();
  }
  getEquipment(slot) { const i = this._slots.get(slot); return i ? i.clone() : undefined; }
  setEquipment(slot, item) {
    if (item) this._slots.set(slot, item.clone());
    else this._slots.delete(slot);
    return true;
  }
  getEquipmentSlot(slot) {
    const self = this;
    return {
      slotIndex: slot,
      hasItem: () => !!self._slots.get(slot),
      getItem: () => self.getEquipment(slot),
      setItem: (i) => self.setEquipment(slot, i),
      get typeId() { return self._slots.get(slot)?.typeId; },
      get amount() { return self._slots.get(slot)?.amount ?? 0; },
      get nameTag() { return self._slots.get(slot)?.nameTag; },
    };
  }
  contents() {
    return [...this._slots.entries()].map(([slot, item]) => ({ slot, ...item.toJSON() }));
  }
}

class SimpleValueComponent {
  constructor(typeId, value) { this.typeId = typeId; this.value = value; this.currentValue = value; }
}

export class Entity {
  constructor(ctx, typeId, options = {}) {
    this.ctx = ctx;
    this.id = String(options.id ?? nextId++);
    this.typeId = typeId.includes(':') ? typeId : `minecraft:${typeId}`;
    this.dimension = options.dimension ?? ctx.world.getDimension('overworld');
    this._location = vec(options.location ?? { x: 0, y: 64, z: 0 });
    this._rotation = { x: 0, y: 0 };
    this.nameTag = options.nameTag ?? '';
    this.isSneaking = false;
    this.isOnGround = true;
    this.isSprinting = false;
    this.isSwimming = false;
    this.isClimbing = false;
    this.isFalling = false;
    this.isInWater = false;
    this.fallDistance = 0;
    this.target = undefined;
    this.lifetimeState = 'Loaded';
    this._valid = true;
    this._velocity = { x: 0, y: 0, z: 0 };
    this._tags = new Set(options.tags ?? []);
    this._dynamic = new Map();
    this._effects = new Map();
    this._components = new Map();
    this._properties = new Map();
    this._scale = 1;

    const maxHealth = options.health ?? DEFAULT_HEALTH.get(this.typeId) ?? 20;
    this._components.set('minecraft:health', new HealthComponent(this, maxHealth));
    this._components.set('minecraft:equippable', new EquippableComponent(this));
    if (options.inventorySize) {
      this._components.set('minecraft:inventory', {
        typeId: 'minecraft:inventory',
        container: new Container(options.inventorySize, this),
        additionalSlotsPerStrength: 0,
        canBeSiphonedFrom: false,
        containerType: 'inventory',
        inventorySize: options.inventorySize,
        private: false,
        restrictToOwner: false,
      });
    }
    this._components.set('minecraft:type_family', {
      typeId: 'minecraft:type_family',
      getTypeFamilies: () => FAMILIES.get(this.typeId) ?? ['mob'],
      hasTypeFamily: (f) => (FAMILIES.get(this.typeId) ?? ['mob']).includes(f),
    });
    this._components.set('minecraft:movement', new SimpleValueComponent('minecraft:movement', 0.25));
    this._components.set('minecraft:scale', new SimpleValueComponent('minecraft:scale', 1));
  }

  /* ----------------------------------------------------------- identity */

  get isValid() { return this._valid; }
  get location() { return { ...this._location }; }
  getRotation() { return { ...this._rotation }; }
  setRotation(rot) { this._rotation = { x: rot.x ?? 0, y: rot.y ?? 0 }; }
  getHeadLocation() { return { ...this._location, y: this._location.y + (this.typeId === 'minecraft:player' ? 1.62 : 1.0) }; }
  getViewDirection() { return viewDirection(this._rotation); }
  getVelocity() { return { ...this._velocity }; }
  applyImpulse(v) { this._velocity = Vector3Utils.add(this._velocity, v); }
  applyKnockback(a, b, c, d) {
    // Both the old (hx, hz, hStrength, vStrength) and new (VectorXZ, v) signatures.
    if (typeof a === 'object') this.applyImpulse({ x: a.x, y: b ?? 0, z: a.z });
    else this.applyImpulse({ x: a * (c ?? 1), y: d ?? 0, z: (b ?? 0) * (c ?? 1) });
  }
  clearVelocity() { this._velocity = { x: 0, y: 0, z: 0 }; }

  get dimensionId() { return this.dimension.id; }

  /* ------------------------------------------------------------ movement */

  teleport(location, options = {}) {
    this._assertValid();
    const from = this.location;
    this._location = vec(location);
    if (options.dimension) this.dimension = options.dimension;
    if (options.rotation) this.setRotation(options.rotation);
    this.ctx.logger.trace('entity', `${this.describe()} teleport ${fmt(from)} → ${fmt(this._location)}`);
    return true;
  }

  tryTeleport(location, options) {
    try { return this.teleport(location, options); } catch { return false; }
  }

  /* ---------------------------------------------------------- components */

  getComponent(id) {
    this._assertValid();
    const key = id.includes(':') ? id : `minecraft:${id}`;
    return this._components.get(key);
  }
  hasComponent(id) { return this.getComponent(id) !== undefined; }
  getComponents() { return [...this._components.values()]; }

  /* ----------------------------------------------------------- lifecycle */

  applyDamage(amount, options = {}) {
    this._assertValid();
    const health = this.getComponent('minecraft:health');
    if (!health) return false;
    const before = health.currentValue;
    health.setCurrentValue(before - amount);
    const cause = options.cause ?? EntityDamageCause.entityAttack;
    const damagingEntity = options.damagingEntity;
    this.ctx.events.world.afterEvents.entityHurt.emit({
      hurtEntity: this,
      damage: amount,
      damageSource: { cause, damagingEntity, damagingProjectile: options.damagingProjectile },
    });
    if (health.currentValue <= 0) this._die({ cause, damagingEntity });
    return true;
  }

  kill() {
    this._assertValid();
    const health = this.getComponent('minecraft:health');
    if (health) health.setCurrentValue(0);
    this._die({ cause: EntityDamageCause.selfDestruct });
    return true;
  }

  _die(damageSource) {
    if (!this._valid) return;
    this.ctx.logger.info('entity', `${this.describe()} ตาย (${damageSource?.cause ?? 'unknown'})`);
    this.ctx.events.world.afterEvents.entityDie.emit({ deadEntity: this, damageSource });
    if (this.typeId !== 'minecraft:player') this.remove();
  }

  remove() {
    if (!this._valid) return;
    const snapshot = { id: this.id, typeId: this.typeId };
    this.ctx.world._removeEntity(this);
    this._valid = false;
    this.ctx.events.world.afterEvents.entityRemove.emit({ removedEntityId: snapshot.id, typeId: snapshot.typeId });
  }

  _onHealthChanged(oldValue, newValue) {
    this.ctx.events.world.afterEvents.entityHealthChanged.emit({ entity: this, oldValue, newValue });
  }

  /* ---------------------------------------------------------------- tags */

  addTag(tag) { this._assertValid(); if (this._tags.has(tag)) return false; this._tags.add(tag); return true; }
  removeTag(tag) { this._assertValid(); return this._tags.delete(tag); }
  hasTag(tag) { this._assertValid(); return this._tags.has(tag); }
  getTags() { this._assertValid(); return [...this._tags]; }

  /* ---------------------------------------------------- dynamic properties */

  setDynamicProperty(id, value) {
    this._assertValid();
    if (value === undefined) this._dynamic.delete(id);
    else this._dynamic.set(id, value);
  }
  getDynamicProperty(id) { this._assertValid(); return this._dynamic.get(id); }
  getDynamicPropertyIds() { return [...this._dynamic.keys()]; }
  getDynamicPropertyTotalByteCount() {
    return [...this._dynamic.entries()].reduce((n, [k, v]) => n + k.length + JSON.stringify(v ?? null).length, 0);
  }
  clearDynamicProperties() { this._dynamic.clear(); }

  /* -------------------------------------------------- entity properties */

  getProperty(id) { return this._properties.get(id); }
  setProperty(id, value) { this._properties.set(id, value); }
  resetProperty(id) { this._properties.delete(id); }

  /* -------------------------------------------------------------- effects */

  addEffect(effectType, duration, options = {}) {
    const id = typeof effectType === 'string' ? effectType : effectType?.getName?.() ?? String(effectType);
    const effect = {
      typeId: id.includes(':') ? id : `minecraft:${id}`,
      displayName: id,
      duration,
      amplifier: options.amplifier ?? 0,
      isValid: true,
    };
    this._effects.set(effect.typeId, effect);
    this.ctx.logger.trace('entity', `${this.describe()} ได้รับ effect ${effect.typeId} lvl${effect.amplifier + 1} ${duration}t`);
    this.ctx.events.world.afterEvents.effectAdd.emit({ entity: this, effect });
    return effect;
  }
  getEffect(effectType) {
    const id = typeof effectType === 'string' ? effectType : effectType?.getName?.();
    return this._effects.get(id?.includes(':') ? id : `minecraft:${id}`);
  }
  getEffects() { return [...this._effects.values()]; }
  removeEffect(effectType) {
    const id = typeof effectType === 'string' ? effectType : effectType?.getName?.();
    return this._effects.delete(id?.includes(':') ? id : `minecraft:${id}`);
  }

  /* ------------------------------------------------------------- commands */

  runCommand(command) {
    this._assertValid();
    return this.ctx.commands.run(command, { entity: this, dimension: this.dimension, location: this.location });
  }
  async runCommandAsync(command) { return this.runCommand(command); }

  triggerEvent(eventName) {
    this.ctx.logger.event('entity', `${this.describe()} triggerEvent ${eventName}`);
    this.ctx.events.world.afterEvents.dataDrivenEntityTrigger.emit({
      entity: this, eventId: eventName, getModifiers: () => [],
    });
  }

  /* --------------------------------------------------------------- misc */

  matches(options = {}) {
    if (options.type && this.typeId !== normalizeType(options.type)) return false;
    if (options.excludeTypes?.some((t) => normalizeType(t) === this.typeId)) return false;
    if (options.name && this.nameTag !== options.name && this.name !== options.name) return false;
    if (options.tags?.some((t) => !this._tags.has(t))) return false;
    if (options.excludeTags?.some((t) => this._tags.has(t))) return false;
    if (options.families?.some((f) => !this.getComponent('minecraft:type_family').hasTypeFamily(f))) return false;
    if (options.excludeFamilies?.some((f) => this.getComponent('minecraft:type_family').hasTypeFamily(f))) return false;
    if (options.location && (options.maxDistance !== undefined || options.minDistance !== undefined)) {
      const d = Vector3Utils.distance(this._location, options.location);
      if (options.maxDistance !== undefined && d > options.maxDistance) return false;
      if (options.minDistance !== undefined && d < options.minDistance) return false;
    }
    return true;
  }

  getBlockFromViewDirection() {
    const dir = this.getViewDirection();
    const head = this.getHeadLocation();
    for (let t = 0; t < 8; t += 0.25) {
      const p = { x: head.x + dir.x * t, y: head.y + dir.y * t, z: head.z + dir.z * t };
      const block = this.dimension.getBlock(p);
      if (block && !block.isAir) return { block, face: 'Up', faceLocation: { x: 0.5, y: 0.5, z: 0.5 } };
    }
    return undefined;
  }
  getEntitiesFromViewDirection() { return []; }

  playAnimation(name) { this.ctx.logger.trace('entity', `${this.describe()} playAnimation ${name}`); }
  setOnFire(seconds) { this._onFireTicks = seconds * 20; return true; }
  extinguishFire() { this._onFireTicks = 0; return true; }
  getRideTarget() { return undefined; }
  teleportFacing() { return true; }

  describe() {
    return this.nameTag ? `${this.typeId}("${this.nameTag}")#${this.id}` : `${this.typeId}#${this.id}`;
  }

  _assertValid() {
    if (!this._valid) {
      throw new InvalidEntityError(`เอนทิตี ${this.typeId}#${this.id} ถูกลบไปแล้ว — ใช้ entity.isValid เช็คก่อน`);
    }
  }

  toJSON() {
    return {
      id: this.id,
      typeId: this.typeId,
      nameTag: this.nameTag,
      location: roundLoc(this._location),
      dimension: this.dimension.id,
      health: this.getComponent('minecraft:health')?.currentValue,
      maxHealth: this.getComponent('minecraft:health')?.effectiveMax,
      tags: [...this._tags],
      effects: [...this._effects.values()].map((e) => ({ typeId: e.typeId, amplifier: e.amplifier, duration: e.duration })),
      dynamicProperties: Object.fromEntries(this._dynamic),
      isPlayer: this.typeId === 'minecraft:player',
    };
  }
}

function normalizeType(t) { return t.includes(':') ? t : `minecraft:${t}`; }
function fmt(v) { return `${v.x.toFixed(1)},${v.y.toFixed(1)},${v.z.toFixed(1)}`; }
function roundLoc(v) { return { x: round2(v.x), y: round2(v.y), z: round2(v.z) }; }
function round2(n) { return Math.round(n * 100) / 100; }
