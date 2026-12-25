import { Container, ItemStack } from './items.js';
import { LocationOutOfWorldBoundariesError } from './errors.js';

export class BlockType {
  constructor(id) { this.id = id; }
  get canBeWaterlogged() { return false; }
}

export const BlockTypes = {
  _known: new Set(['minecraft:air', 'minecraft:stone', 'minecraft:dirt', 'minecraft:grass_block', 'minecraft:bedrock']),
  get(id) {
    if (!id) return undefined;
    return new BlockType(id.includes(':') ? id : `minecraft:${id}`);
  },
  getAll() { return [...this._known].map((id) => new BlockType(id)); },
  register(id) { this._known.add(id); },
};

export class BlockPermutation {
  constructor(typeId, states = {}) {
    this._typeId = typeId.includes(':') ? typeId : `minecraft:${typeId}`;
    this._states = { ...states };
  }

  static resolve(typeId, states = {}) { return new BlockPermutation(typeId, states); }

  get type() { return new BlockType(this._typeId); }
  getAllStates() { return { ...this._states }; }
  getState(name) { return this._states[name]; }
  withState(name, value) {
    return new BlockPermutation(this._typeId, { ...this._states, [name]: value });
  }
  matches(typeId, states) {
    const full = typeId.includes(':') ? typeId : `minecraft:${typeId}`;
    if (this._typeId !== full) return false;
    if (!states) return true;
    return Object.entries(states).every(([k, v]) => this._states[k] === v);
  }
  getItemStack(amount = 1) {
    return this._typeId === 'minecraft:air' ? undefined : new ItemStack(this._typeId, amount);
  }
  getTags() { return []; }
  hasTag() { return false; }
  clone() { return new BlockPermutation(this._typeId, this._states); }
  toJSON() { return { typeId: this._typeId, states: this._states }; }
}

const LIQUIDS = new Set(['minecraft:water', 'minecraft:flowing_water', 'minecraft:lava', 'minecraft:flowing_lava']);
const CONTAINERS = new Map([
  ['minecraft:chest', 27], ['minecraft:trapped_chest', 27], ['minecraft:barrel', 27],
  ['minecraft:hopper', 5], ['minecraft:dispenser', 9], ['minecraft:dropper', 9],
  ['minecraft:shulker_box', 27], ['minecraft:furnace', 3], ['minecraft:blast_furnace', 3],
]);

export class Block {
  constructor(dimension, pos) {
    this.dimension = dimension;
    this.x = pos.x; this.y = pos.y; this.z = pos.z;
  }

  get location() { return { x: this.x, y: this.y, z: this.z }; }
  center() { return { x: this.x + 0.5, y: this.y + 0.5, z: this.z + 0.5 }; }
  bottomCenter() { return { x: this.x + 0.5, y: this.y, z: this.z + 0.5 }; }
  get isValid() { return this.y >= this.dimension.heightRange.min && this.y < this.dimension.heightRange.max; }

  get permutation() { return this.dimension._getPermutation(this.location); }
  get typeId() { return this.permutation.type.id; }
  get type() { return this.permutation.type; }

  get isAir() { return this.typeId === 'minecraft:air'; }
  get isLiquid() { return LIQUIDS.has(this.typeId); }
  get isWaterlogged() { return false; }
  get isSolid() { return !this.isAir && !this.isLiquid; }

  setType(blockType) {
    const id = typeof blockType === 'string' ? blockType : blockType.id;
    this.setPermutation(BlockPermutation.resolve(id));
  }

  setPermutation(permutation) {
    if (!this.isValid) throw new LocationOutOfWorldBoundariesError(`y=${this.y} อยู่นอกโลก`);
    this.dimension._setPermutation(this.location, permutation);
  }

  offset(d) { return this.dimension.getBlock({ x: this.x + d.x, y: this.y + d.y, z: this.z + d.z }); }
  above(n = 1) { return this.offset({ x: 0, y: n, z: 0 }); }
  below(n = 1) { return this.offset({ x: 0, y: -n, z: 0 }); }
  north(n = 1) { return this.offset({ x: 0, y: 0, z: -n }); }
  south(n = 1) { return this.offset({ x: 0, y: 0, z: n }); }
  east(n = 1) { return this.offset({ x: n, y: 0, z: 0 }); }
  west(n = 1) { return this.offset({ x: -n, y: 0, z: 0 }); }

  getItemStack(amount = 1, withData = false) { return this.permutation.getItemStack(amount); }

  getComponent(id) {
    const key = id.includes(':') ? id : `minecraft:${id}`;
    if (key === 'minecraft:inventory') {
      const size = CONTAINERS.get(this.typeId);
      if (!size) return undefined;
      return { typeId: key, container: this.dimension._blockContainer(this.location, size), block: this };
    }
    if (key === 'minecraft:sign' && this.typeId.includes('sign')) {
      const store = this.dimension._blockData(this.location);
      return {
        typeId: key,
        getText: (side) => store[`sign_${side ?? 'Front'}`] ?? '',
        setText: (text, side) => { store[`sign_${side ?? 'Front'}`] = String(text); },
        setWaxed: (v) => { store.waxed = v; },
        getWaxed: () => !!store.waxed,
      };
    }
    return undefined;
  }
  hasComponent(id) { return this.getComponent(id) !== undefined; }

  getTags() { return []; }
  hasTag() { return false; }
  matches(typeId, states) { return this.permutation.matches(typeId, states); }

  getRedstonePower() { return undefined; }

  toJSON() { return { typeId: this.typeId, x: this.x, y: this.y, z: this.z }; }
}

/**
 * Sparse block storage. Anything never written falls back to generated terrain,
 * so a fresh world still has a floor to stand on without allocating a chunk.
 */
export class BlockStore {
  constructor({ groundLevel = 63 } = {}) {
    this.groundLevel = groundLevel;
    this.map = new Map();
    this.containers = new Map();
    this.data = new Map();
  }

  static key(p) { return `${p.x},${p.y},${p.z}`; }

  generated(p) {
    if (p.y < -60) return 'minecraft:bedrock';
    if (p.y < this.groundLevel - 4) return 'minecraft:stone';
    if (p.y < this.groundLevel - 1) return 'minecraft:dirt';
    if (p.y < this.groundLevel) return 'minecraft:grass_block';
    return 'minecraft:air';
  }

  get(p) {
    const k = BlockStore.key(p);
    const stored = this.map.get(k);
    if (stored) return stored;
    return new BlockPermutation(this.generated(p));
  }

  set(p, permutation) {
    this.map.set(BlockStore.key(p), permutation);
  }

  container(p, size) {
    const k = BlockStore.key(p);
    if (!this.containers.has(k)) this.containers.set(k, new Container(size, null));
    return this.containers.get(k);
  }

  blockData(p) {
    const k = BlockStore.key(p);
    if (!this.data.has(k)) this.data.set(k, {});
    return this.data.get(k);
  }

  /** Simulator helper: every block explicitly placed or broken so far. */
  changes() {
    return [...this.map.entries()].map(([k, perm]) => {
      const [x, y, z] = k.split(',').map(Number);
      return { x, y, z, typeId: perm.type.id, states: perm.getAllStates() };
    });
  }
}
