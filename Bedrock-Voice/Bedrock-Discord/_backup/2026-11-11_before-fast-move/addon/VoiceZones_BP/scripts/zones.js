// Zone geometry for Voice Zones. No Minecraft imports, so the same file can be tested in Node.
// A zone is an x/z rectangle in one dimension, locked to the heights y1..y2 (a room or one floor of a building).
// A zone without y1/y2 covers every height (a town, a forest).

// Blocks you must step past a zone's edge before you count as having left it, so standing on the border doesn't flicker.
export const EXIT_MARGIN = 1;

// Height used to compare full-height zones with rooms (overworld is 384 blocks tall).
const WORLD_HEIGHT = 384;

export const normName = (name) => String(name).normalize('NFC').trim().toLowerCase();

// a and b are opposite corners (block positions). With useHeight the zone only covers the heights between them
// (y1 = the layer players stand in, y2 = the highest layer), at least minHeight blocks.
export function makeZone(name, dim, a, b, useHeight = false, minHeight = 4) {
  const zone = {
    name,
    dim,
    x1: Math.floor(Math.min(a.x, b.x)),
    z1: Math.floor(Math.min(a.z, b.z)),
    x2: Math.floor(Math.max(a.x, b.x)),
    z2: Math.floor(Math.max(a.z, b.z)),
  };
  if (useHeight) {
    zone.y1 = Math.floor(Math.min(a.y, b.y));
    zone.y2 = Math.max(Math.floor(Math.max(a.y, b.y)), zone.y1 + minHeight - 1);
  }
  return zone;
}

// Reads the two height boxes of the zone forms: { y1, y2 } (at least 2 blocks apart so a player fits) or { error }.
export function readHeights(lowText, highText) {
  const parse = (text) => (/^\s*-?\d+\s*$/.test(String(text ?? '')) ? Number.parseInt(text, 10) : NaN);
  const low = parse(lowText);
  const high = parse(highText);
  if (!Number.isFinite(low) || !Number.isFinite(high)) return { error: 'ใส่ค่า Y เป็นตัวเลข เช่น 64' };
  const y1 = Math.min(low, high);
  const y2 = Math.max(low, high, y1 + 1);
  if (y1 < -64 || y2 > 320) return { error: 'ค่า Y ต้องอยู่ระหว่าง -64 ถึง 320' };
  return { y1, y2 };
}

// Blocks between height y and the zone's heights (0 inside them; always 0 for a zone that covers every height).
export function heightGap(zone, y) {
  if (zone.y1 === undefined) return 0;
  return Math.max(zone.y1 - y, 0, y - (zone.y2 + 1));
}

export function zoneSize(zone) {
  const height = zone.y1 === undefined ? WORLD_HEIGHT : zone.y2 - zone.y1 + 1;
  return (zone.x2 - zone.x1 + 1) * (zone.z2 - zone.z1 + 1) * height;
}

export function contains(zone, dim, pos, margin = 0) {
  if (zone.dim !== dim) return false;
  if (pos.x < zone.x1 - margin || pos.x >= zone.x2 + 1 + margin) return false;
  if (pos.z < zone.z1 - margin || pos.z >= zone.z2 + 1 + margin) return false;
  if (zone.y1 !== undefined && (pos.y < zone.y1 - margin || pos.y >= zone.y2 + 1 + margin)) return false;
  return true;
}

// Name of the zone at pos, or null when outside every zone. The smallest zone wins, so zones can be nested
// (a tavern inside a town). `current` is the zone from the last check: the player stays in it until they are
// EXIT_MARGIN blocks outside, unless they walk into a smaller zone.
export function pickZone(zones, dim, pos, current) {
  let best = null;
  for (const zone of zones) {
    if (contains(zone, dim, pos) && (!best || zoneSize(zone) < zoneSize(best))) best = zone;
  }
  const stay = current ? zones.find((zone) => zone.name === current) : undefined;
  if (stay && stay !== best && contains(stay, dim, pos, EXIT_MARGIN) && !(best && zoneSize(best) < zoneSize(stay))) {
    return stay.name;
  }
  return best ? best.name : null;
}

export function findZone(zones, name) {
  const key = normName(name);
  return zones.find((zone) => normName(zone.name) === key);
}

// Distance on the x/z plane from pos to the zone's rectangle (0 when inside).
export function distanceToZone(zone, pos) {
  const dx = Math.max(zone.x1 - pos.x, 0, pos.x - (zone.x2 + 1));
  const dz = Math.max(zone.z1 - pos.z, 0, pos.z - (zone.z2 + 1));
  return Math.sqrt(dx * dx + dz * dz);
}

// Finds the room around `start` by spreading through open blocks (walls, doors, glass and fences stop it).
// isOpen(pos) returns true/false, or undefined for an unloaded chunk. It is a generator so the game can spread the
// work over several ticks; the result is { box, cells } or { error: 'open' | 'unloaded' | 'blocked' }.
export function* floodRoom(start, isOpen, { maxCells = 6000, maxSpan = 64, maxHeight = 32, perStep = 400 } = {}) {
  const seen = new Set();
  const stack = [start];
  const box = { x1: start.x, x2: start.x, y1: start.y, y2: start.y, z1: start.z, z2: start.z };
  let cells = 0;
  let steps = 0;
  while (stack.length) {
    const p = stack.pop();
    const key = p.x + ',' + p.y + ',' + p.z;
    if (seen.has(key)) continue;
    seen.add(key);
    if (Math.abs(p.x - start.x) > maxSpan || Math.abs(p.z - start.z) > maxSpan || Math.abs(p.y - start.y) > maxHeight) return { error: 'open' };
    if (++steps % perStep === 0) yield;
    const open = isOpen(p);
    if (open === undefined) return { error: 'unloaded' };
    if (!open) continue;
    if (++cells > maxCells) return { error: 'open' };
    box.x1 = Math.min(box.x1, p.x);
    box.x2 = Math.max(box.x2, p.x);
    box.y1 = Math.min(box.y1, p.y);
    box.y2 = Math.max(box.y2, p.y);
    box.z1 = Math.min(box.z1, p.z);
    box.z2 = Math.max(box.z2, p.z);
    stack.push(
      { x: p.x + 1, y: p.y, z: p.z }, { x: p.x - 1, y: p.y, z: p.z },
      { x: p.x, y: p.y + 1, z: p.z }, { x: p.x, y: p.y - 1, z: p.z },
      { x: p.x, y: p.y, z: p.z + 1 }, { x: p.x, y: p.y, z: p.z - 1 },
    );
  }
  return cells ? { box, cells } : { error: 'blocked' };
}

// Points along the zone's outline at height y, `step` blocks apart, keeping only those within `radius` of `near`
// (a big town's whole border would be thousands of particles).
export function outlinePoints(zone, y, near, radius = 24, step = 1) {
  const points = [];
  const xEnd = zone.x2 + 1;
  const zEnd = zone.z2 + 1;
  const keep = (x, z) => {
    if ((x - near.x) ** 2 + (z - near.z) ** 2 <= radius * radius) points.push({ x, y, z });
  };
  for (let x = zone.x1; x <= xEnd; x += step) {
    keep(x, zone.z1);
    keep(x, zEnd);
  }
  for (let z = zone.z1 + step; z < zEnd; z += step) {
    keep(zone.x1, z);
    keep(xEnd, z);
  }
  return points;
}

export const zoneCorners = (zone) => [
  [zone.x1, zone.z1],
  [zone.x2 + 1, zone.z1],
  [zone.x1, zone.z2 + 1],
  [zone.x2 + 1, zone.z2 + 1],
];

// A steady, bright colour per zone name, so neighbouring zones are easy to tell apart.
export function zoneColor(name) {
  let hash = 2166136261;
  for (const ch of String(name)) hash = Math.imul(hash ^ ch.codePointAt(0), 16777619) >>> 0;
  const h = (hash % 360) / 60;
  const x = 1 - Math.abs((h % 2) - 1);
  const [r, g, b] = h < 1 ? [1, x, 0] : h < 2 ? [x, 1, 0] : h < 3 ? [0, 1, x] : h < 4 ? [0, x, 1] : h < 5 ? [x, 0, 1] : [1, 0, x];
  return { red: 0.3 + r * 0.7, green: 0.3 + g * 0.7, blue: 0.3 + b * 0.7 };
}

// JSON with every non-ASCII character escaped, so Thai text passes through the server console unchanged.
export const asciiJson = (value) => JSON.stringify(value).replace(/[^\x00-\x7e]/g, (c) => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0'));

// Splits items into groups whose ASCII JSON stays under maxChars, so no console line gets too long. Always at least one group.
export function chunkByJson(items, maxChars) {
  const groups = [[]];
  let size = 2;
  for (const item of items) {
    const length = asciiJson(item).length + 1;
    if (groups.at(-1).length && size + length > maxChars) {
      groups.push([]);
      size = 2;
    }
    groups.at(-1).push(item);
    size += length;
  }
  return groups;
}
