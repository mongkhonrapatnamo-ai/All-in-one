/**
 * The simulator itself: owns the world, the tick loop, and the "what a player on a
 * phone just did" actions that drive events into the addon's scripts.
 */
import fs from 'node:fs';
import path from 'node:path';
import { EventEmitter } from 'node:events';

import { Logger } from '../logger.js';
import { World } from './world.js';
import { Player } from './player.js';
import { ItemStack, ItemTypes } from './items.js';
import { BlockPermutation, BlockTypes } from './blocks.js';
import { SystemScheduler } from './system.js';
import { CommandRunner } from './commands.js';
import { FormManager } from './forms.js';
import { Sandbox } from './sandbox.js';
import {
  makeSignals, WORLD_AFTER_EVENTS, WORLD_BEFORE_EVENTS, SYSTEM_AFTER_EVENTS, SYSTEM_BEFORE_EVENTS,
} from './events.js';
import { Direction, EntityDamageCause, GameMode } from './enums.js';
import { vec } from './vector.js';
import { readJson } from '../util/fsx.js';

export class Simulator extends EventEmitter {
  constructor({ packs, logger, options = {} }) {
    super();
    this.setMaxListeners(0);
    this.packs = packs;
    this.options = options;
    this.running = false;
    this.loopHandle = null;
    this.startedAt = null;

    const ctx = {
      logger: logger ?? new Logger(),
      options,
      packs,
      stats: {
        messages: 0, commands: 0, handlerErrors: 0, loadErrors: 0,
        entitiesSpawned: 0, slowTicks: 0, actions: 0,
        unsupportedCommands: new Set(),
      },
      registry: { entities: new Set(), items: new Set(), blocks: new Set() },
      customComponents: { item: new Map(), block: new Map() },
      customCommands: new Map(),
      cooldowns: new Map(),
      lang: new Map(),
      ui: { push: (msg) => this.emit('ui', msg) },
    };
    this.ctx = ctx;

    ctx.events = {
      world: {
        afterEvents: makeSignals(WORLD_AFTER_EVENTS.map((n) => n), ctx),
        beforeEvents: makeSignals(WORLD_BEFORE_EVENTS, ctx, { before: true }),
      },
      system: {
        afterEvents: makeSignals(SYSTEM_AFTER_EVENTS, ctx),
        beforeEvents: makeSignals(SYSTEM_BEFORE_EVENTS, ctx, { before: true }),
      },
    };
    ctx.system = new SystemScheduler(ctx);
    ctx.world = new World(ctx);
    ctx.world.afterEvents = ctx.events.world.afterEvents;
    ctx.world.beforeEvents = ctx.events.world.beforeEvents;
    ctx.commands = new CommandRunner(ctx);
    ctx.forms = new FormManager(ctx);
    ctx.forms.autoRespond = !!options.autoRespondForms;

    this._indexPacks();
    this.sandbox = new Sandbox(ctx);
  }

  get logger() { return this.ctx.logger; }
  get world() { return this.ctx.world; }

  /* ----------------------------------------------------------- pack index */

  _indexPacks() {
    const ctx = this.ctx;
    for (const pack of this.packs) {
      for (const [dir, key, bucket] of [
        ['entities/', 'minecraft:entity', 'entities'],
        ['items/', 'minecraft:item', 'items'],
        ['blocks/', 'minecraft:block', 'blocks'],
      ]) {
        for (const rel of pack.files.filter((f) => f.startsWith(dir) && f.endsWith('.json'))) {
          const res = readJson(path.join(pack.root, rel));
          if (!res.ok) continue;
          const body = res.value[key];
          const id = body?.description?.identifier;
          if (!id) continue;
          ctx.registry[bucket].add(id);
          if (bucket === 'items') {
            ItemTypes.register(id);
            const custom = body.components?.['minecraft:custom_components'];
            if (Array.isArray(custom)) ctx.customComponents.item.set(id, custom);
          }
          if (bucket === 'blocks') {
            BlockTypes.register(id);
            const custom = body.components?.['minecraft:custom_components'];
            if (Array.isArray(custom)) ctx.customComponents.block.set(id, custom);
          }
        }
      }

      for (const rel of pack.files.filter((f) => f.startsWith('texts/') && f.endsWith('.lang'))) {
        const text = fs.readFileSync(path.join(pack.root, rel), 'utf8');
        for (const line of text.split(/\r?\n/)) {
          const t = line.trim();
          if (!t || t.startsWith('#')) continue;
          const eq = t.indexOf('=');
          if (eq > 0) ctx.lang.set(t.slice(0, eq).trim(), t.slice(eq + 1).split('\t#')[0].trim());
        }
      }
    }
    ctx.commands.registerFunctions(this.packs);

    const r = ctx.registry;
    if (r.entities.size || r.items.size || r.blocks.size) {
      ctx.logger.info('sim', `พบนิยามในแพ็ก: entity ${r.entities.size}, item ${r.items.size}, block ${r.blocks.size}`);
    }
  }

  /* -------------------------------------------------------------- startup */

  async start({ players = [{ name: 'Steve' }] } = {}) {
    const ctx = this.ctx;
    this.startedAt = Date.now();
    ctx.logger.info('sim', `เริ่มจำลอง — ${this.packs.length} แพ็ก`);

    const scriptPacks = this.packs.filter((p) => p.script?.exists);
    if (scriptPacks.length === 0) {
      ctx.logger.warn('sim', 'ไม่มี script module ในแพ็กนี้ — จำลองได้แค่ฝั่งข้อมูล (JSON)');
    }
    for (const pack of scriptPacks) {
      await this.sandbox.evaluateEntry(pack);
    }

    // Bedrock fires startup after modules evaluate, then the world events.
    this._emitStartup();
    ctx.events.world.beforeEvents.worldInitialize.emit({});
    ctx.events.world.afterEvents.worldInitialize.emit({});
    ctx.events.world.afterEvents.worldLoad.emit({});

    for (const p of players) this.addPlayer(p);

    this.running = true;
    return this;
  }

  _emitStartup() {
    const ctx = this.ctx;
    const arg = {
      blockComponentRegistry: {
        registerCustomComponent: (name, component) => {
          ctx.customComponents.block.set(`@${name}`, component);
          ctx.logger.info('startup', `ลงทะเบียน block custom component "${name}"`);
        },
      },
      itemComponentRegistry: {
        registerCustomComponent: (name, component) => {
          ctx.customComponents.item.set(`@${name}`, component);
          ctx.logger.info('startup', `ลงทะเบียน item custom component "${name}"`);
        },
      },
      customCommandRegistry: {
        registerCommand: (def, callback) => {
          const name = String(def?.name ?? '').replace(/^\//, '');
          ctx.customCommands.set(name, { def, callback });
          ctx.logger.info('startup', `ลงทะเบียนคำสั่ง /${name}`);
        },
        registerEnum: (name, values) => ctx.logger.trace('startup', `registerEnum ${name}`),
      },
    };
    ctx.events.system.beforeEvents.startup.emit(arg);
  }

  /* --------------------------------------------------------------- ticks */

  tick() {
    const ctx = this.ctx;
    ctx.logger.setTick(ctx.system.currentTick + 1);
    ctx.system.tick();
    if (ctx.world.gameRules.doDayLightCycle) {
      ctx.world._absoluteTime++;
      ctx.world._timeOfDay = ctx.world._absoluteTime % 24000;
    }
    for (const [k, v] of ctx.cooldowns) {
      if (v <= 1) ctx.cooldowns.delete(k); else ctx.cooldowns.set(k, v - 1);
    }
    this.emit('tick', ctx.system.currentTick);
  }

  /** Runs n ticks as fast as possible, letting promises settle between ticks. */
  async runTicks(n) {
    for (let i = 0; i < n; i++) {
      this.tick();
      await new Promise((r) => setImmediate(r));
    }
  }

  startLoop(tps = 20) {
    if (this.loopHandle) return;
    const interval = Math.max(1, Math.round(1000 / tps));
    this.loopHandle = setInterval(() => this.tick(), interval);
    this.ctx.logger.info('sim', `เริ่ม tick loop ที่ ${tps} TPS`);
  }

  stop() {
    if (this.loopHandle) clearInterval(this.loopHandle);
    this.loopHandle = null;
    this.running = false;
    this.ctx.forms.cancelAll();
    this.ctx.logger.info('sim', `หยุดจำลองที่ tick ${this.ctx.system.currentTick}`);
  }

  /* ------------------------------------------------------------- players */

  addPlayer({ name, gameMode = GameMode.survival, location = { x: 0, y: 64, z: 0 }, platform = 'Mobile' } = {}) {
    const player = new Player(this.ctx, { name, gameMode, location, platform });
    this.ctx.world._playerJoin(player);
    return player;
  }

  removePlayer(name) {
    const p = this.getPlayer(name);
    if (p) this.ctx.world._playerLeave(p);
    return !!p;
  }

  getPlayer(name) {
    const players = this.ctx.world.getAllPlayers();
    if (!name) return players[0];
    return players.find((p) => p.name === name);
  }

  _requirePlayer(name) {
    const p = this.getPlayer(name);
    if (!p) throw new Error(`ไม่พบผู้เล่น "${name ?? '(คนแรก)'}" — ผู้เล่นในโลก: ${this.ctx.world.getAllPlayers().map((x) => x.name).join(', ') || '(ไม่มี)'}`);
    return p;
  }

  /* ------------------------------------------------------- player actions */

  chat(playerName, message) {
    const ctx = this.ctx;
    const player = this._requirePlayer(playerName);
    ctx.stats.actions++;
    ctx.logger.chat(player.name, message);

    const before = ctx.events.world.beforeEvents.chatSend.emit({
      sender: player, message, cancel: false,
      sendToTargets: false, getTargets: () => ctx.world.getAllPlayers(), setTargets: () => {},
    });
    if (before.cancel) {
      ctx.logger.info('chat', `ข้อความของ ${player.name} ถูกยกเลิกโดยสคริปต์ (beforeEvents.chatSend)`);
      return { canceled: true };
    }
    ctx.events.world.afterEvents.chatSend.emit({ sender: player, message, getTargets: () => ctx.world.getAllPlayers() });
    return { canceled: false };
  }

  useItem(playerName, itemTypeId) {
    const ctx = this.ctx;
    const player = this._requirePlayer(playerName);
    const itemStack = itemTypeId ? new ItemStack(itemTypeId) : player.getHeldItem();
    if (!itemStack) throw new Error(`${player.name} ไม่ได้ถืออะไรอยู่ — ใส่ item ก่อน หรือใช้ action giveItem`);
    ctx.stats.actions++;
    ctx.logger.event('action', `${player.name} ใช้ไอเทม ${itemStack.typeId}`);

    const before = ctx.events.world.beforeEvents.itemUse.emit({ source: player, itemStack, cancel: false });
    if (before.cancel) {
      ctx.logger.info('action', 'itemUse ถูกยกเลิกโดยสคริปต์');
      return { canceled: true };
    }
    ctx.events.world.afterEvents.itemStartUse.emit({ source: player, itemStack, useDuration: 0 });
    ctx.events.world.afterEvents.itemUse.emit({ source: player, itemStack });
    this._runItemCustomComponent(itemStack, 'onUse', { source: player, itemStack });
    return { canceled: false };
  }

  useItemOnBlock(playerName, location, { itemTypeId, face = Direction.Up } = {}) {
    const ctx = this.ctx;
    const player = this._requirePlayer(playerName);
    const block = player.dimension.getBlock(location);
    if (!block) throw new Error(`พิกัด ${JSON.stringify(location)} อยู่นอกโลก`);
    const itemStack = itemTypeId ? new ItemStack(itemTypeId) : player.getHeldItem();
    ctx.stats.actions++;
    ctx.logger.event('action', `${player.name} ใช้ ${itemStack?.typeId ?? 'มือเปล่า'} กับบล็อก ${block.typeId} ที่ ${fmtPos(block)}`);

    const payload = {
      player, block, blockFace: face, faceLocation: { x: 0.5, y: 0.5, z: 0.5 },
      itemStack, isFirstEvent: true, cancel: false,
    };
    const before = ctx.events.world.beforeEvents.playerInteractWithBlock.emit(payload);
    if (before.cancel) {
      ctx.logger.info('action', 'playerInteractWithBlock ถูกยกเลิกโดยสคริปต์');
      return { canceled: true };
    }
    if (itemStack) {
      const b2 = ctx.events.world.beforeEvents.itemUseOn.emit({ source: player, itemStack, block, blockFace: face, faceLocation: payload.faceLocation, cancel: false });
      if (b2.cancel) return { canceled: true };
      ctx.events.world.afterEvents.itemUseOn.emit({ source: player, itemStack, block, blockFace: face, faceLocation: payload.faceLocation, isFirstEvent: true });
      this._runItemCustomComponent(itemStack, 'onUseOn', { source: player, itemStack, block, blockFace: face });
    }
    ctx.events.world.afterEvents.playerInteractWithBlock.emit({ ...payload, cancel: undefined });
    return { canceled: false };
  }

  breakBlock(playerName, location) {
    const ctx = this.ctx;
    const player = this._requirePlayer(playerName);
    const block = player.dimension.getBlock(location);
    if (!block) throw new Error(`พิกัด ${JSON.stringify(location)} อยู่นอกโลก`);
    if (block.isAir) {
      ctx.logger.warn('action', `${player.name} ทุบอากาศที่ ${fmtPos(block)} — ไม่มีอะไรเกิดขึ้น`);
      return { canceled: true };
    }
    ctx.stats.actions++;
    const brokenPermutation = block.permutation;
    const itemStack = player.getHeldItem();
    ctx.logger.event('action', `${player.name} ทุบ ${block.typeId} ที่ ${fmtPos(block)}`);

    const before = ctx.events.world.beforeEvents.playerBreakBlock.emit({
      player, block, dimension: player.dimension, itemStack, cancel: false,
    });
    if (before.cancel) {
      ctx.logger.info('action', 'playerBreakBlock ถูกยกเลิกโดยสคริปต์ (บล็อกไม่แตก)');
      return { canceled: true };
    }
    block.setType('minecraft:air');
    ctx.events.world.afterEvents.playerBreakBlock.emit({
      player, block, dimension: player.dimension,
      brokenBlockPermutation: brokenPermutation,
      itemStackBeforeBreak: itemStack, itemStackAfterBreak: itemStack,
    });
    return { canceled: false, broke: brokenPermutation.type.id };
  }

  placeBlock(playerName, location, blockTypeId) {
    const ctx = this.ctx;
    const player = this._requirePlayer(playerName);
    const block = player.dimension.getBlock(location);
    if (!block) throw new Error(`พิกัด ${JSON.stringify(location)} อยู่นอกโลก`);
    ctx.stats.actions++;
    const permutation = BlockPermutation.resolve(blockTypeId);
    ctx.logger.event('action', `${player.name} วาง ${blockTypeId} ที่ ${fmtPos(block)}`);

    const before = ctx.events.world.beforeEvents.playerPlaceBlock.emit({
      player, block, dimension: player.dimension, face: Direction.Up,
      faceLocation: { x: 0.5, y: 0.5, z: 0.5 }, permutationBeingPlaced: permutation, cancel: false,
    });
    if (before.cancel) {
      ctx.logger.info('action', 'playerPlaceBlock ถูกยกเลิกโดยสคริปต์');
      return { canceled: true };
    }
    block.setPermutation(permutation);
    ctx.events.world.afterEvents.playerPlaceBlock.emit({
      player, block, dimension: player.dimension, face: Direction.Up,
    });
    return { canceled: false };
  }

  attackEntity(playerName, entityId, damage = 2) {
    const ctx = this.ctx;
    const player = this._requirePlayer(playerName);
    const target = ctx.world.getEntity(entityId) ?? ctx.world._entities.find((e) => e.typeId === entityId && e.isValid);
    if (!target) throw new Error(`ไม่พบเอนทิตี "${entityId}"`);
    ctx.stats.actions++;
    ctx.logger.event('action', `${player.name} ตี ${target.describe()} (${damage} dmg)`);
    ctx.events.world.afterEvents.entityHitEntity.emit({ damagingEntity: player, hitEntity: target });
    target.applyDamage(damage, { cause: EntityDamageCause.entityAttack, damagingEntity: player });
    return { ok: true };
  }

  interactEntity(playerName, entityId) {
    const ctx = this.ctx;
    const player = this._requirePlayer(playerName);
    const target = ctx.world.getEntity(entityId) ?? ctx.world._entities.find((e) => e.typeId === entityId && e.isValid);
    if (!target) throw new Error(`ไม่พบเอนทิตี "${entityId}"`);
    ctx.stats.actions++;
    const itemStack = player.getHeldItem();
    const payload = { player, target, itemStack, cancel: false };
    const before = ctx.events.world.beforeEvents.playerInteractWithEntity.emit(payload);
    if (before.cancel) return { canceled: true };
    ctx.events.world.afterEvents.playerInteractWithEntity.emit({ player, target, itemStack });
    return { canceled: false };
  }

  hitBlock(playerName, location) {
    const player = this._requirePlayer(playerName);
    const block = player.dimension.getBlock(location);
    if (!block) throw new Error('พิกัดอยู่นอกโลก');
    this.ctx.events.world.afterEvents.entityHitBlock.emit({
      damagingEntity: player, hitBlock: block, hitBlockPermutation: block.permutation, blockFace: Direction.Up,
    });
    return { ok: true };
  }

  move(playerName, location) {
    const player = this._requirePlayer(playerName);
    player.teleport(vec(location));
    return { ok: true };
  }

  sneak(playerName, value = true) {
    const player = this._requirePlayer(playerName);
    player.isSneaking = !!value;
    this.ctx.logger.event('action', `${player.name} ${value ? 'กด' : 'ปล่อย'} sneak`);
    return { ok: true };
  }

  scriptEvent(id, message, playerName) {
    const ctx = this.ctx;
    const player = playerName ? this.getPlayer(playerName) : undefined;
    ctx.stats.actions++;
    ctx.logger.event('action', `/scriptevent ${id} ${message ?? ''}`);
    ctx.events.system.afterEvents.scriptEventReceive.emit({
      id, message: message ?? '',
      sourceType: player ? 'Entity' : 'Server',
      sourceEntity: player, initiator: undefined, sourceBlock: undefined,
    });
    return { ok: true };
  }

  giveItem(playerName, itemTypeId, amount = 1) {
    const player = this._requirePlayer(playerName);
    const stack = new ItemStack(itemTypeId, amount);
    player.giveItem(stack);
    this.ctx.logger.info('action', `ให้ ${itemTypeId} x${amount} กับ ${player.name}`);
    return { ok: true };
  }

  setHeldItem(playerName, itemTypeId, amount = 1) {
    const player = this._requirePlayer(playerName);
    player.setHeldItem(itemTypeId ? new ItemStack(itemTypeId, amount) : undefined);
    return { ok: true };
  }

  spawnEntity(typeId, location = { x: 0, y: 64, z: 0 }, dimensionId = 'overworld') {
    const dim = this.ctx.world.getDimension(dimensionId);
    return dim.spawnEntity(typeId, location);
  }

  runCommand(command, playerName) {
    const player = playerName ? this.getPlayer(playerName) : undefined;
    if (player) return player.runCommand(command);
    return this.ctx.world.getDimension('overworld').runCommand(command);
  }

  respondForm(formId, answer) {
    return this.ctx.forms.respond(Number(formId), answer);
  }

  _runItemCustomComponent(itemStack, hook, arg) {
    if (!itemStack) return;
    const ctx = this.ctx;
    const declared = ctx.customComponents.item.get(itemStack.typeId);
    if (!Array.isArray(declared)) return;
    for (const name of declared) {
      const impl = ctx.customComponents.item.get(`@${String(name).replace(/^@/, '')}`)
        ?? ctx.customComponents.item.get(`@${name}`);
      const fn = impl?.[hook];
      if (typeof fn !== 'function') continue;
      try {
        ctx.logger.event('component', `เรียก ${name}.${hook} ของ ${itemStack.typeId}`);
        fn(arg);
      } catch (err) {
        ctx.logger.exception(`component:${name}`, err, `${hook} พัง`);
        ctx.stats.handlerErrors++;
      }
    }
  }

  /* -------------------------------------------------------------- report */

  snapshot() {
    const s = this.ctx.stats;
    return {
      tick: this.ctx.system.currentTick,
      running: this.running,
      scheduler: this.ctx.system.stats(),
      world: this.ctx.world.toJSON(),
      forms: this.ctx.forms.list(),
      stats: { ...s, unsupportedCommands: [...s.unsupportedCommands] },
      events: this.subscriptionSummary(),
      registry: {
        entities: [...this.ctx.registry.entities],
        items: [...this.ctx.registry.items],
        blocks: [...this.ctx.registry.blocks],
      },
      customCommands: [...this.ctx.customCommands.keys()],
    };
  }

  subscriptionSummary() {
    const out = [];
    for (const [phase, bag] of [['world.after', this.ctx.events.world.afterEvents], ['world.before', this.ctx.events.world.beforeEvents], ['system.after', this.ctx.events.system.afterEvents], ['system.before', this.ctx.events.system.beforeEvents]]) {
      for (const [name, sig] of Object.entries(bag)) {
        if (sig.subscriberCount > 0) out.push({ event: `${phase}.${name}`, subscribers: sig.subscriberCount });
      }
    }
    return out;
  }
}

function fmtPos(b) { return `${b.x},${b.y},${b.z}`; }
