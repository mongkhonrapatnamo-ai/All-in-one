import { Entity } from './entity.js';
import { Container, ItemStack } from './items.js';
import { GameMode, InputPermissionCategory } from './enums.js';

/** Renders a RawMessage the way the client would, so logs match what a player sees. */
export function formatMessage(message, ctx) {
  if (message == null) return '';
  if (typeof message === 'string') return message;
  if (Array.isArray(message)) return message.map((m) => formatMessage(m, ctx)).join('');
  if (message.rawtext) return message.rawtext.map((m) => formatMessage(m, ctx)).join('');
  if (message.text !== undefined) return String(message.text);
  if (message.translate !== undefined) {
    const args = (message.with?.rawtext ?? message.with ?? []).map((w) => formatMessage(w, ctx));
    const translated = ctx?.lang?.get(message.translate);
    if (translated) return translated.replace(/%(\d)/g, (_, i) => args[Number(i) - 1] ?? '');
    return args.length ? `${message.translate}[${args.join(', ')}]` : message.translate;
  }
  if (message.score) return `score(${message.score.name}:${message.score.objective})`;
  if (message.selector) return `@${message.selector}`;
  return JSON.stringify(message);
}

class ScreenDisplay {
  constructor(player) { this.player = player; this.isValid = true; }
  setTitle(title, options) {
    const text = formatMessage(title, this.player.ctx);
    this.player.ctx.logger.chat('title', `[${this.player.name}] TITLE: ${text}`);
    this.player._screen.title = text;
    if (options?.subtitle) this.updateSubtitle(options.subtitle);
    this.player.ctx.ui.push({ kind: 'title', player: this.player.name, text, subtitle: this.player._screen.subtitle });
  }
  updateSubtitle(subtitle) {
    const text = formatMessage(subtitle, this.player.ctx);
    this.player._screen.subtitle = text;
    this.player.ctx.logger.chat('title', `[${this.player.name}] SUBTITLE: ${text}`);
  }
  setActionBar(text) {
    const s = formatMessage(text, this.player.ctx);
    this.player._screen.actionBar = s;
    this.player.ctx.logger.chat('actionbar', `[${this.player.name}] ${s}`);
    this.player.ctx.ui.push({ kind: 'actionbar', player: this.player.name, text: s });
  }
  clearTitle() { this.player._screen = {}; }
  getHiddenHudElements() { return []; }
  hideAllExcept() {}
  isForcedHidden() { return false; }
  resetHudElements() {}
  setHudVisibility() {}
}

export class Player extends Entity {
  constructor(ctx, options = {}) {
    super(ctx, 'minecraft:player', { ...options, inventorySize: 36 });
    this.name = options.name ?? `Player${this.id}`;
    this.nameTag = this.name;
    this._gameMode = options.gameMode ?? GameMode.survival;
    this.selectedSlotIndex = 0;
    this.level = 0;
    this.xpEarnedAtCurrentLevel = 0;
    this.totalXpNeededForNextLevel = 7;
    this.isEmoting = false;
    this.isFlying = false;
    this.isGliding = false;
    this.isJumping = false;
    this.isOp_ = options.op ?? true;
    this.clientSystemInfo = {
      maxRenderDistance: 12,
      platformType: options.platform ?? 'Mobile',
      memoryTier: options.memoryTier ?? 'Low',
    };
    this.inputInfo = { lastInputModeUsed: 'Touch', touchOnlyAffectsHotbar: false };
    this._screen = {};
    this.onScreenDisplay = new ScreenDisplay(this);
    this._spawnPoint = { x: 0, y: 64, z: 0, dimension: this.dimension };
    this._inputPermissions = new Map();
    this.camera = {
      setCamera: (preset, options) => ctx.logger.trace('player', `${this.name} camera.setCamera(${preset})`),
      clear: () => ctx.logger.trace('player', `${this.name} camera.clear()`),
      fade: () => {},
    };
    this.inputPermissions = {
      isPermissionCategoryEnabled: (c) => this._inputPermissions.get(c) ?? true,
      setPermissionCategory: (c, v) => {
        this._inputPermissions.set(c, v);
        ctx.logger.trace('player', `${this.name} input ${c} = ${v}`);
      },
    };
  }

  get selectedSlot() { return this.selectedSlotIndex; }
  set selectedSlot(v) {
    const old = this.selectedSlotIndex;
    this.selectedSlotIndex = v;
    this.ctx.events.world.afterEvents.playerHotbarSelectedSlotChange.emit({ player: this, previousSlotSelected: old, newSlotSelected: v });
  }

  getGameMode() { return this._gameMode; }
  setGameMode(mode) {
    const from = this._gameMode;
    this._gameMode = mode ?? GameMode.survival;
    this.ctx.logger.info('player', `${this.name} เปลี่ยนโหมด ${from} → ${this._gameMode}`);
    this.ctx.events.world.afterEvents.playerGameModeChange.emit({
      player: this, fromGameMode: from, toGameMode: this._gameMode,
    });
  }

  sendMessage(message) {
    const text = formatMessage(message, this.ctx);
    this.ctx.logger.chat('message', `→ ${this.name}: ${text}`);
    this.ctx.ui.push({ kind: 'message', player: this.name, text });
    this.ctx.stats.messages++;
  }

  playSound(soundId, options) {
    this.ctx.logger.trace('sound', `${this.name} playSound ${soundId}`);
    this.ctx.ui.push({ kind: 'sound', player: this.name, soundId });
  }
  playMusic(trackId) { this.ctx.logger.trace('sound', `${this.name} playMusic ${trackId}`); }
  queueMusic(trackId) { this.ctx.logger.trace('sound', `${this.name} queueMusic ${trackId}`); }
  stopMusic() {}

  /** Returns the ItemStack currently held, or undefined. */
  getHeldItem() {
    const inv = this.getComponent('minecraft:inventory');
    return inv?.container.getItem(this.selectedSlotIndex);
  }

  setHeldItem(item) {
    const inv = this.getComponent('minecraft:inventory');
    inv?.container.setItem(this.selectedSlotIndex, item);
  }

  giveItem(typeIdOrStack, amount = 1) {
    const stack = typeIdOrStack instanceof ItemStack ? typeIdOrStack : new ItemStack(typeIdOrStack, amount);
    const inv = this.getComponent('minecraft:inventory');
    const leftover = inv.container.addItem(stack);
    this.ctx.events.world.afterEvents.playerInventoryItemChange.emit({
      player: this, itemStack: stack, slot: 0, beforeItemStack: undefined,
    });
    return leftover;
  }

  addExperience(amount) { this.xpEarnedAtCurrentLevel += amount; return this.xpEarnedAtCurrentLevel; }
  addLevels(amount) { this.level += amount; return this.level; }
  getTotalXp() { return this.level * 7 + this.xpEarnedAtCurrentLevel; }
  resetLevel() { this.level = 0; this.xpEarnedAtCurrentLevel = 0; }
  calculateTotalXpNeededForNextLevel() { return this.totalXpNeededForNextLevel; }

  getSpawnPoint() { return { ...this._spawnPoint }; }
  setSpawnPoint(point) { this._spawnPoint = point ? { ...point } : this._spawnPoint; }

  getItemCooldown(category) { return this.ctx.cooldowns.get(`${this.id}:${category}`) ?? 0; }
  startItemCooldown(category, ticks) { this.ctx.cooldowns.set(`${this.id}:${category}`, ticks); }

  postClientMessage(id, value) {
    this.ctx.logger.trace('player', `${this.name} postClientMessage ${id}=${value}`);
  }

  get isOp() { return this.isOp_; }
  isOperator() { return this.isOp_; }

  spawnParticle(effectName, location) {
    this.ctx.logger.trace('particle', `${this.name} spawnParticle ${effectName}`);
  }

  kick(reason) {
    this.ctx.logger.warn('player', `${this.name} ถูกเตะออก: ${formatMessage(reason, this.ctx)}`);
    this.ctx.world._playerLeave(this);
  }

  toJSON() {
    const inv = this.getComponent('minecraft:inventory');
    return {
      ...super.toJSON(),
      name: this.name,
      gameMode: this._gameMode,
      selectedSlot: this.selectedSlotIndex,
      level: this.level,
      platform: this.clientSystemInfo.platformType,
      screen: this._screen,
      inventory: inv ? inv.container.contents() : [],
      equipment: this.getComponent('minecraft:equippable')?.contents?.() ?? [],
    };
  }
}
