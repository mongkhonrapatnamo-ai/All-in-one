/**
 * Finds and loads Minecraft packs from a folder, a pack folder, or a
 * .mcaddon / .mcpack / .zip archive.
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { extractZip, isArchive } from '../util/zip.js';
import { exists, isDir, readJson, relative, walk, ensureDir } from '../util/fsx.js';

const MODULE_TO_TYPE = {
  data: 'behavior',
  script: 'behavior',
  resources: 'resource',
  client_data: 'resource',
  interface: 'resource',
  world_template: 'world_template',
  skin_pack: 'skin_pack',
  javascript: 'behavior',
};

/**
 * @typedef {Object} Pack
 * @property {'behavior'|'resource'|'skin_pack'|'world_template'|'unknown'} type
 * @property {string} root            absolute path of the pack folder
 * @property {string} name
 * @property {string} uuid
 * @property {number[]} version
 * @property {any} manifest
 * @property {string[]} files         pack-relative file list
 * @property {{entry:string, entryPath:string}|null} script
 */

function packTypeFromManifest(manifest) {
  const modules = Array.isArray(manifest?.modules) ? manifest.modules : [];
  for (const m of modules) {
    const t = MODULE_TO_TYPE[m?.type];
    if (t && t !== 'behavior') return t;
  }
  for (const m of modules) {
    if (MODULE_TO_TYPE[m?.type] === 'behavior') return 'behavior';
  }
  return 'unknown';
}

function buildPack(manifestFile) {
  const root = path.dirname(manifestFile);
  const parsed = readJson(manifestFile);
  const manifest = parsed.ok ? parsed.value : null;
  const files = walk(root).map((f) => relative(root, f));

  const scriptModule = (manifest?.modules || []).find((m) => m?.type === 'script' || m?.type === 'javascript');
  let script = null;
  if (scriptModule?.entry) {
    const entryPath = path.join(root, scriptModule.entry);
    script = { entry: scriptModule.entry, entryPath, exists: exists(entryPath) };
  }

  return {
    type: packTypeFromManifest(manifest),
    root,
    manifestFile,
    manifestError: parsed.ok ? null : parsed,
    manifest,
    name: manifest?.header?.name ?? path.basename(root),
    uuid: manifest?.header?.uuid ?? null,
    version: manifest?.header?.version ?? null,
    minEngineVersion: manifest?.header?.min_engine_version ?? null,
    files,
    script,
    // Filled in by the validator/engine as needed.
    json: new Map(),
  };
}

/** Reads and caches a pack-relative json file. */
export function packJson(pack, rel) {
  if (pack.json.has(rel)) return pack.json.get(rel);
  const full = path.join(pack.root, rel);
  const res = exists(full) ? readJson(full) : { ok: false, error: 'ไม่พบไฟล์', line: 0, column: 0 };
  pack.json.set(rel, res);
  return res;
}

function findManifests(root, depth = 0, acc = []) {
  if (depth > 6 || !isDir(root)) return acc;
  const direct = path.join(root, 'manifest.json');
  if (exists(direct)) {
    acc.push(direct);
    return acc; // a pack never nests another pack inside itself
  }
  let entries = [];
  try { entries = fs.readdirSync(root, { withFileTypes: true }); } catch { return acc; }
  for (const e of entries) {
    if (!e.isDirectory()) continue;
    if (e.name === 'node_modules' || e.name.startsWith('.')) continue;
    findManifests(path.join(root, e.name), depth + 1, acc);
  }
  return acc;
}

export function cacheDir(target) {
  const base = path.join(os.tmpdir(), 'mcsim-extract');
  const key = Buffer.from(path.resolve(target)).toString('hex').slice(-24);
  return ensureDir(path.join(base, `${path.basename(target).replace(/\W+/g, '_')}-${key}`));
}

/**
 * @param {string} target path to a folder or archive
 * @returns {{packs: Pack[], root: string, extractedFrom: string|null, notes: string[]}}
 */
export function loadPacks(target) {
  const notes = [];
  let root = path.resolve(target);
  let extractedFrom = null;

  if (!exists(root)) throw new Error(`ไม่พบ path: ${root}`);

  if (!isDir(root)) {
    if (!isArchive(root)) throw new Error(`ไฟล์นี้ไม่ใช่โฟลเดอร์หรือ .mcaddon/.mcpack/.zip: ${root}`);
    extractedFrom = root;
    const dest = cacheDir(root);
    fs.rmSync(dest, { recursive: true, force: true });
    extractZip(root, dest);
    notes.push(`แตกไฟล์ ${path.basename(root)} ไปที่ ${dest}`);
    root = dest;
  }

  const manifests = findManifests(root);
  if (manifests.length === 0) {
    throw new Error(`ไม่พบ manifest.json ใต้ ${root} — ชี้ไปที่โฟลเดอร์แอดออน หรือไฟล์ .mcaddon/.mcpack`);
  }

  const packs = manifests.map(buildPack);
  return { packs, root, extractedFrom, notes };
}

export function describePack(pack) {
  const v = Array.isArray(pack.version) ? pack.version.join('.') : String(pack.version ?? '?');
  const kind = { behavior: 'BP', resource: 'RP', skin_pack: 'SKIN', world_template: 'WT' }[pack.type] ?? '??';
  return `${kind} ${pack.name} v${v}`;
}
