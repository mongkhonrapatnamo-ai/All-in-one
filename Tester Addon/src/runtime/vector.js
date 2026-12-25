export const Vector3Utils = {
  add: (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z }),
  subtract: (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z }),
  scale: (a, s) => ({ x: a.x * s, y: a.y * s, z: a.z * s }),
  equals: (a, b) => a.x === b.x && a.y === b.y && a.z === b.z,
  magnitude: (a) => Math.hypot(a.x, a.y, a.z),
  distance: (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z),
  normalize(a) {
    const m = Math.hypot(a.x, a.y, a.z) || 1;
    return { x: a.x / m, y: a.y / m, z: a.z / m };
  },
  floor: (a) => ({ x: Math.floor(a.x), y: Math.floor(a.y), z: Math.floor(a.z) }),
  toString: (a) => `${a.x}, ${a.y}, ${a.z}`,
};

export const Vector3Zero = Object.freeze({ x: 0, y: 0, z: 0 });

export function vec(x = 0, y = 0, z = 0) {
  if (typeof x === 'object' && x !== null) return { x: num(x.x), y: num(x.y), z: num(x.z) };
  return { x: num(x), y: num(y), z: num(z) };
}

function num(v) {
  const n = Number(v);
  return Number.isFinite(n) ? n : 0;
}

export function blockPos(loc) {
  return { x: Math.floor(loc.x), y: Math.floor(loc.y), z: Math.floor(loc.z) };
}

export function keyOf(loc) {
  const b = blockPos(loc);
  return `${b.x},${b.y},${b.z}`;
}

/** Converts yaw/pitch (Minecraft rotation) to a unit view direction. */
export function viewDirection(rotation) {
  const yaw = ((rotation.y ?? 0) * Math.PI) / 180;
  const pitch = ((rotation.x ?? 0) * Math.PI) / 180;
  return {
    x: -Math.sin(yaw) * Math.cos(pitch),
    y: -Math.sin(pitch),
    z: Math.cos(yaw) * Math.cos(pitch),
  };
}
