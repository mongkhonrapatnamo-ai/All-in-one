/**
 * EventSignal implementation shared by every world/system event.
 * Subscriber errors are caught and logged instead of killing the tick, which is
 * what Bedrock does too — and it is exactly the log line addon authors need.
 */

export class EventSignal {
  constructor(name, ctx, { before = false } = {}) {
    this.name = name;
    this.ctx = ctx;
    this.before = before;
    this.listeners = [];
  }

  subscribe(callback, options) {
    if (typeof callback !== 'function') throw new TypeError(`${this.name}.subscribe ต้องรับ function`);
    this.listeners.push({ callback, options });
    this.ctx?.logger?.trace('events', `subscribe ${this.name} (รวม ${this.listeners.length} ตัว)`);
    return callback;
  }

  unsubscribe(callback) {
    const i = this.listeners.findIndex((l) => l.callback === callback);
    if (i >= 0) this.listeners.splice(i, 1);
    return callback;
  }

  get subscriberCount() { return this.listeners.length; }

  /** Dispatches to all listeners. Returns the event object (possibly cancelled). */
  emit(eventArg) {
    if (this.listeners.length === 0) return eventArg;
    const ctx = this.ctx;
    ctx?.logger?.event(this.name, describeEvent(this.name, eventArg));
    for (const { callback, options } of [...this.listeners]) {
      if (!passesFilter(options, eventArg)) continue;
      const started = Date.now();
      try {
        callback(eventArg);
      } catch (err) {
        ctx?.logger?.exception(`handler:${this.name}`, err, 'สคริปต์พังใน event handler');
        ctx?.stats && ctx.stats.handlerErrors++;
      }
      const ms = Date.now() - started;
      if (ms > 50) ctx?.logger?.warn('watchdog', `handler ของ ${this.name} ใช้เวลา ${ms}ms (>1 tick) — เกมจะกระตุกบนมือถือ`);
    }
    return eventArg;
  }
}

function passesFilter(options, ev) {
  if (!options) return true;
  if (options.entityTypes && ev.entity && !options.entityTypes.includes(ev.entity.typeId)) return false;
  if (options.entityType && ev.entity && ev.entity.typeId !== options.entityType) return false;
  if (options.namespaces && ev.id && !options.namespaces.includes(String(ev.id).split(':')[0])) return false;
  return true;
}

function describeEvent(name, ev) {
  try {
    const bits = [];
    if (ev?.player?.name) bits.push(`player=${ev.player.name}`);
    else if (ev?.source?.name) bits.push(`source=${ev.source.name}`);
    else if (ev?.source?.typeId) bits.push(`source=${ev.source.typeId}`);
    if (ev?.entity?.typeId) bits.push(`entity=${ev.entity.typeId}`);
    if (ev?.itemStack?.typeId) bits.push(`item=${ev.itemStack.typeId}`);
    if (ev?.block?.typeId) bits.push(`block=${ev.block.typeId}`);
    if (ev?.message !== undefined) bits.push(`message=${JSON.stringify(ev.message)}`);
    if (ev?.id) bits.push(`id=${ev.id}`);
    if (ev?.damage !== undefined) bits.push(`damage=${ev.damage}`);
    return bits.length ? `${name} ${bits.join(' ')}` : name;
  } catch {
    return name;
  }
}

/** Creates a {name: EventSignal} bag from a list of event names. */
export function makeSignals(names, ctx, opts) {
  const bag = Object.create(null);
  for (const n of names) bag[n] = new EventSignal(n, ctx, opts);
  return bag;
}

export const WORLD_AFTER_EVENTS = [
  'blockExplode', 'buttonPush', 'chatSend', 'dataDrivenEntityTrigger', 'effectAdd', 'entityDie',
  'entityHealthChanged', 'entityHitBlock', 'entityHitEntity', 'entityHurt', 'entityLoad', 'entityRemove',
  'entitySpawn', 'explosion', 'gameRuleChange', 'itemCompleteUse', 'itemReleaseUse', 'itemStartUse',
  'itemStartUseOn', 'itemStopUse', 'itemStopUseOn', 'itemUse', 'itemUseOn', 'leverAction',
  'messageReceive', 'pistonActivate', 'playerBreakBlock', 'playerButtonInput', 'playerDimensionChange',
  'playerEmote', 'playerGameModeChange', 'playerHotbarSelectedSlotChange', 'playerInputModeChange',
  'playerInputPermissionCategoryChange', 'playerInteractWithBlock', 'playerInteractWithEntity',
  'playerInventoryItemChange', 'playerJoin', 'playerLeave', 'playerPlaceBlock', 'playerSpawn',
  'pressurePlatePop', 'pressurePlatePush', 'projectileHitBlock', 'projectileHitEntity',
  'targetBlockHit', 'tripWireTrip', 'weatherChange', 'worldInitialize', 'worldLoad',
];

export const WORLD_BEFORE_EVENTS = [
  'chatSend', 'effectAdd', 'entityRemove', 'explosion', 'itemUse', 'itemUseOn',
  'playerBreakBlock', 'playerGameModeChange', 'playerInteractWithBlock', 'playerInteractWithEntity',
  'playerLeave', 'playerPlaceBlock', 'weatherChange', 'worldInitialize',
];

export const SYSTEM_AFTER_EVENTS = ['scriptEventReceive'];
export const SYSTEM_BEFORE_EVENTS = ['watchdogTerminate', 'startup', 'shutdown'];
