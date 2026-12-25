/** Error types that @minecraft/server throws, so addon try/catch behaves the same. */

function makeError(name) {
  return class extends Error {
    constructor(message) {
      super(message);
      this.name = name;
    }
  };
}

export const InvalidEntityError = makeError('InvalidEntityError');
export const InvalidContainerSlotError = makeError('InvalidContainerSlotError');
export const LocationInUnloadedChunkError = makeError('LocationInUnloadedChunkError');
export const LocationOutOfWorldBoundariesError = makeError('LocationOutOfWorldBoundariesError');
export const UnloadedChunksError = makeError('UnloadedChunksError');
export const CommandError = makeError('CommandError');
export const ItemCustomComponentAlreadyRegisteredError = makeError('ItemCustomComponentAlreadyRegisteredError');
export const NamespaceNameError = makeError('NamespaceNameError');
export const RawMessageError = makeError('RawMessageError');
export const PropertyOutOfBoundsError = makeError('PropertyOutOfBoundsError');
export const InvalidStructureError = makeError('InvalidStructureError');
export const EnchantmentLevelOutOfBoundsError = makeError('EnchantmentLevelOutOfBoundsError');
export const EnchantmentTypeNotCompatibleError = makeError('EnchantmentTypeNotCompatibleError');

/** Thrown by the simulator itself (never by real Minecraft) to flag unsupported usage. */
export class SimulatorUnsupportedError extends Error {
  constructor(what, hint) {
    super(`MCSim ยังไม่รองรับ: ${what}${hint ? ` — ${hint}` : ''}`);
    this.name = 'SimulatorUnsupportedError';
    this.simulated = true;
  }
}
