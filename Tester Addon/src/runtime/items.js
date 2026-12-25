import { ItemLockMode } from './enums.js';
import { InvalidContainerSlotError } from './errors.js';

/** Vanilla items that do not stack to 64 — enough to catch stacking bugs. */
const MAX_AMOUNT = new Map([
  ['minecraft:diamond_sword', 1], ['minecraft:iron_sword', 1], ['minecraft:stone_sword', 1],
  ['minecraft:wooden_sword', 1], ['minecraft:golden_sword', 1], ['minecraft:netherite_sword', 1],
  ['minecraft:diamond_pickaxe', 1], ['minecraft:iron_pickaxe', 1], ['minecraft:bow', 1],
  ['minecraft:crossbow', 1], ['minecraft:shield', 1], ['minecraft:trident', 1],
  ['minecraft:diamond_helmet', 1], ['minecraft:diamond_chestplate', 1], ['minecraft:diamond_leggings',
  1], ['minecraft:diamond_boots', 1], ['minecraft:elytra', 1], ['minecraft:totem_of_undying', 1],
  ['minecraft:ender_pearl', 16], ['minecraft:snowball', 16], ['minecraft:egg', 16],
  ['minecraft:bucket', 16], ['minecraft:water_bucket', 1], ['minecraft:lava_bucket', 1],
  ['minecraft:potion', 1], ['minecraft:written_book', 1], ['minecraft:cake', 1],
]);

export class ItemType {
  constructor(id) { this.id = id; }
}

export class ItemStack {
  constructor(itemType, amount = 1) {
    const id = typeof itemType === 'string' ? itemType : itemType?.id;
    if (!id) throw new TypeError('ItemStack ต้องระบุ typeId เช่น "minecraft:diamond"');
    this.typeId = id.includes(':') ? id : `minecraft:${id}`;
    const max = MAX_AMOUNT.get(this.typeId) ?? 64;
    if (amount < 1 || amount > max) {
      throw new RangeError(`amount ${amount} เกินขีดจำกัดของ ${this.typeId} (1-${max})`);
    }
    this.amount = amount;
    this.nameTag = undefined;
    this._lore = [];
    this._dynamic = new Map();
    this._components = new Map();
    this.keepOnDeath = false;
    this.lockMode = ItemLockMode.none;
    this._canDestroy = [];
    this._canPlaceOn = [];
    this._tags = new Set();
  }

  get type() { return new ItemType(this.typeId); }
  get maxAmount() { return MAX_AMOUNT.get(this.typeId) ?? 64; }
  get isStackable() { return this.maxAmount > 1; }
  get isValid() { return true; }

  getLore() { return [...this._lore]; }
  setLore(lore = []) { this._lore = [...lore]; }

  getTags() { return [...this._tags]; }
  hasTag(tag) { return this._tags.has(tag); }

  getCanDestroy() { return [...this._canDestroy]; }
  setCanDestroy(list = []) { this._canDestroy = [...list]; }
  getCanPlaceOn() { return [...this._canPlaceOn]; }
  setCanPlaceOn(list = []) { this._canPlaceOn = [...list]; }

  setDynamicProperty(id, value) {
    if (value === undefined) this._dynamic.delete(id);
    else this._dynamic.set(id, value);
  }
  getDynamicProperty(id) { return this._dynamic.get(id); }
  getDynamicPropertyIds() { return [...this._dynamic.keys()]; }
  clearDynamicProperties() { this._dynamic.clear(); }

  getComponent(id) {
    const key = id.includes(':') ? id : `minecraft:${id}`;
    if (this._components.has(key)) return this._components.get(key);
    if (key === 'minecraft:durability' && /sword|pickaxe|axe|shovel|hoe|bow|helmet|chestplate|leggings|boots/.test(this.typeId)) {
      const comp = { typeId: key, maxDurability: 250, damage: 0, getDamageChanceRange: () => ({ min: 0, max: 100 }), getDamageChance: () => 100 };
      this._components.set(key, comp);
      return comp;
    }
    return undefined;
  }
  getComponents() { return [...this._components.values()]; }
  hasComponent(id) { return this.getComponent(id) !== undefined; }

  isStackableWith(other) {
    return !!other && other.typeId === this.typeId && other.nameTag === this.nameTag
      && JSON.stringify(other._lore) === JSON.stringify(this._lore);
  }

  clone() {
    const c = new ItemStack(this.typeId, this.amount);
    c.nameTag = this.nameTag;
    c._lore = [...this._lore];
    c._dynamic = new Map(this._dynamic);
    c.keepOnDeath = this.keepOnDeath;
    c.lockMode = this.lockMode;
    c._canDestroy = [...this._canDestroy];
    c._canPlaceOn = [...this._canPlaceOn];
    c._tags = new Set(this._tags);
    return c;
  }

  toJSON() {
    return { typeId: this.typeId, amount: this.amount, nameTag: this.nameTag, lore: this._lore };
  }
}

export class ContainerSlot {
  constructor(container, index) {
    this._c = container;
    this.slotIndex = index;
  }
  get _item() { return this._c._items[this.slotIndex]; }
  get isValid() { return this.slotIndex >= 0 && this.slotIndex < this._c.size; }
  hasItem() { return !!this._item; }
  getItem() { return this._item ? this._item.clone() : undefined; }
  setItem(item) { this._c.setItem(this.slotIndex, item); }

  get typeId() { return this._item?.typeId; }
  get amount() { return this._item?.amount ?? 0; }
  set amount(v) { this._require().amount = v; }
  get nameTag() { return this._item?.nameTag; }
  set nameTag(v) { this._require().nameTag = v; }
  get maxAmount() { return this._require().maxAmount; }
  get isStackable() { return this._require().isStackable; }
  get keepOnDeath() { return this._require().keepOnDeath; }
  set keepOnDeath(v) { this._require().keepOnDeath = v; }
  get lockMode() { return this._require().lockMode; }
  set lockMode(v) { this._require().lockMode = v; }

  getLore() { return this._require().getLore(); }
  setLore(l) { this._require().setLore(l); }
  getTags() { return this._require().getTags(); }
  hasTag(t) { return this._require().hasTag(t); }
  isStackableWith(o) { return this._item ? this._item.isStackableWith(o) : false; }
  setDynamicProperty(id, v) { this._require().setDynamicProperty(id, v); }
  getDynamicProperty(id) { return this._require().getDynamicProperty(id); }

  _require() {
    const it = this._item;
    if (!it) throw new InvalidContainerSlotError(`ช่อง ${this.slotIndex} ว่าง — เช็ค hasItem() ก่อน`);
    return it;
  }
}

export class Container {
  constructor(size, owner) {
    this.size = size;
    this._items = new Array(size).fill(undefined);
    this.owner = owner;
  }

  get emptySlotsCount() { return this._items.filter((i) => !i).length; }
  get isValid() { return true; }

  getItem(slot) {
    this._check(slot);
    return this._items[slot] ? this._items[slot].clone() : undefined;
  }

  setItem(slot, item) {
    this._check(slot);
    this._items[slot] = item ? item.clone() : undefined;
  }

  getSlot(slot) {
    this._check(slot);
    return new ContainerSlot(this, slot);
  }

  /** Returns leftovers (undefined when everything fit), like the real API. */
  addItem(item) {
    if (!item) return undefined;
    let remaining = item.amount;
    for (let i = 0; i < this.size && remaining > 0; i++) {
      const cur = this._items[i];
      if (cur && cur.isStackableWith(item) && cur.amount < cur.maxAmount) {
        const space = cur.maxAmount - cur.amount;
        const take = Math.min(space, remaining);
        cur.amount += take;
        remaining -= take;
      }
    }
    for (let i = 0; i < this.size && remaining > 0; i++) {
      if (!this._items[i]) {
        const stack = item.clone();
        stack.amount = Math.min(remaining, stack.maxAmount);
        this._items[i] = stack;
        remaining -= stack.amount;
      }
    }
    if (remaining <= 0) return undefined;
    const left = item.clone();
    left.amount = remaining;
    return left;
  }

  swapItems(slot, otherSlot, otherContainer) {
    const target = otherContainer ?? this;
    this._check(slot); target._check(otherSlot);
    const a = this._items[slot];
    this._items[slot] = target._items[otherSlot];
    target._items[otherSlot] = a;
    return true;
  }

  moveItem(fromSlot, toSlot, toContainer) {
    const target = toContainer ?? this;
    this._check(fromSlot); target._check(toSlot);
    target._items[toSlot] = this._items[fromSlot];
    this._items[fromSlot] = undefined;
  }

  transferItem(fromSlot, toContainer) {
    this._check(fromSlot);
    const item = this._items[fromSlot];
    if (!item) return undefined;
    const left = toContainer.addItem(item);
    this._items[fromSlot] = left;
    return left;
  }

  clearAll() { this._items.fill(undefined); }

  /** Simulator helper, not part of the Bedrock API. */
  contents() {
    return this._items.map((it, slot) => (it ? { slot, ...it.toJSON() } : null)).filter(Boolean);
  }

  countOf(typeId) {
    return this._items.reduce((n, it) => n + (it && it.typeId === typeId ? it.amount : 0), 0);
  }

  _check(slot) {
    if (!Number.isInteger(slot) || slot < 0 || slot >= this.size) {
      throw new InvalidContainerSlotError(`slot ${slot} อยู่นอกช่วง 0-${this.size - 1}`);
    }
  }
}

export const ItemTypes = {
  _known: new Set(),
  get(id) {
    if (!id) return undefined;
    const full = id.includes(':') ? id : `minecraft:${id}`;
    return new ItemType(full);
  },
  getAll() { return [...this._known].map((id) => new ItemType(id)); },
  register(id) { this._known.add(id); },
};
