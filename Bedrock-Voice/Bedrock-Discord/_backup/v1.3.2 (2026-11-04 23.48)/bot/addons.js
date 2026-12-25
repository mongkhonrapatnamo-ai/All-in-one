// Addons for the world the server runs: install .mcaddon / .mcpack / .zip uploads, list them, switch them on and off.
// The server only reads packs when it starts, so changes need a restart. Packs that ship with the server are hidden.
import fs from 'node:fs';
import path from 'node:path';
import { unzipAll } from './zip.js';
import { disablePack, enablePack, readProperty } from './bds.js';

const KIND = {
  behavior: { folder: 'behavior_packs', list: 'world_behavior_packs.json', label: 'Behavior' },
  resource: { folder: 'resource_packs', list: 'world_resource_packs.json', label: 'Resource' },
};
const BUILT_IN = /^(vanilla|chemistry|experimental_|editor$|server_(editor_|ui_)?library$)/i;
export const OUR_PACKS = new Set(['e1768426-bcf4-4e7d-89fe-b0d0519ac848', 'ab3fb595-05f7-4f05-9875-9beb42a9e3a4']);

// JSON as Minecraft reads it: a leading BOM, // and /* */ comments and trailing commas are tolerated.
export function parseJsonLoose(text) {
  let s = String(text);
  if (s.charCodeAt(0) === 0xfeff) s = s.slice(1);
  try {
    return JSON.parse(s);
  } catch {
    // strip comments outside strings, then trailing commas
  }
  let out = '';
  let inString = false;
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (inString) {
      out += c;
      if (c === '\\') out += s[++i] ?? '';
      else if (c === '"') inString = false;
    } else if (c === '"') {
      inString = true;
      out += c;
    } else if (c === '/' && s[i + 1] === '/') {
      while (i < s.length && s[i] !== '\n') i++;
      out += '\n';
    } else if (c === '/' && s[i + 1] === '*') {
      i += 2;
      while (i < s.length && !(s[i] === '*' && s[i + 1] === '/')) i++;
      i++;
    } else {
      out += c;
    }
  }
  return JSON.parse(out.replace(/,(\s*[}\]])/g, '$1'));
}

const toVersion = (v) => (Array.isArray(v) ? v.slice(0, 3).map((n) => Number(n) || 0) : String(v ?? '1.0.0').split(/[.-]/).slice(0, 3).map((n) => Number.parseInt(n, 10) || 0));
const cleanName = (name) => String(name ?? '').replace(/§./g, '').trim();

function packKind(manifest) {
  const types = (manifest.modules ?? []).map((m) => m.type);
  if (types.includes('resources')) return 'resource';
  if (types.some((t) => ['data', 'script', 'javascript', 'client_data'].includes(t))) return 'behavior';
  return null; // skin packs, world templates
}

const usesBetaApis = (manifest) => (manifest.dependencies ?? []).some((d) => String(d.module_name ?? '').startsWith('@minecraft/') && /beta/i.test(String(d.version)));

function readManifest(folder) {
  try {
    return parseJsonLoose(fs.readFileSync(path.join(folder, 'manifest.json'), 'utf8'));
  } catch {
    return null;
  }
}

function readList(file) {
  try {
    const list = parseJsonLoose(fs.readFileSync(file, 'utf8'));
    return Array.isArray(list) ? list : [];
  } catch {
    return [];
  }
}

const folders = (base) => {
  try {
    return fs.readdirSync(base, { withFileTypes: true }).filter((d) => d.isDirectory()).map((d) => d.name);
  } catch {
    return [];
  }
};

function findPackFolder(base, uuid) {
  for (const dir of folders(base)) if (!BUILT_IN.test(dir) && readManifest(path.join(base, dir))?.header?.uuid === uuid) return path.join(base, dir);
  return null;
}

// Folder names stay plain ASCII (the server is happiest that way); the uuid start keeps them unique.
const folderName = (name, uuid) => `${name.replace(/[^A-Za-z0-9 _.-]/g, '').trim().replace(/\s+/g, '_').slice(0, 40) || 'addon'}_${uuid.slice(0, 8)}`;

const worldDir = (bdsDir) => path.join(bdsDir, 'worlds', readProperty(bdsDir, 'level-name') || 'Bedrock level');

// Every non-built-in pack in the server folders, plus world entries whose pack folder is gone.
export function listAddons(bdsDir) {
  const world = worldDir(bdsDir);
  const packs = [];
  for (const [kind, k] of Object.entries(KIND)) {
    const enabled = readList(path.join(world, k.list));
    const base = path.join(bdsDir, k.folder);
    const seen = new Set();
    for (const dir of folders(base)) {
      if (BUILT_IN.test(dir)) continue;
      const manifest = readManifest(path.join(base, dir));
      const uuid = manifest?.header?.uuid;
      if (!uuid || seen.has(uuid)) continue;
      seen.add(uuid);
      packs.push({
        kind,
        uuid,
        name: cleanName(manifest.header.name) || dir,
        description: cleanName(manifest.header.description).slice(0, 160),
        version: toVersion(manifest.header.version).join('.'),
        folder: dir,
        enabled: enabled.some((p) => p.pack_id === uuid),
        ours: OUR_PACKS.has(uuid),
        betaApis: usesBetaApis(manifest),
      });
    }
    for (const p of enabled) {
      if (!seen.has(p.pack_id)) packs.push({ kind, uuid: p.pack_id, name: '(ไม่พบไฟล์ของแพ็กนี้)', version: toVersion(p.version).join('.'), folder: '', enabled: true, missing: true });
    }
  }
  return { world: path.basename(world), packs };
}

export function setAddonEnabled(bdsDir, uuid, enabled) {
  const pack = listAddons(bdsDir).packs.find((p) => p.uuid === uuid);
  if (!pack) throw new Error('ไม่พบแพ็กนี้');
  if (pack.ours && !enabled) throw new Error('แพ็กของ Voice Zones ปิดไม่ได้ (บอทใช้คุยกับเกม)');
  const list = path.join(worldDir(bdsDir), KIND[pack.kind].list);
  if (enabled) enablePack(list, uuid, toVersion(pack.version));
  else disablePack(list, uuid);
  return { ...pack, enabled };
}

// Installs every pack found in an uploaded .mcaddon / .mcpack / .zip and switches it on for the world.
// A pack that is already installed (same uuid) is updated; its old folder is kept in server\_replaced_packs.
export function installAddon({ bdsDir, buffer, fileName = 'addon' }) {
  const files = unzipAll(buffer);
  const roots = [...files.keys()].filter((f) => /(^|\/)manifest\.json$/i.test(f)).map((f) => f.slice(0, -'manifest.json'.length));
  if (!roots.length) throw new Error('ไม่พบ manifest.json ในไฟล์ — ไม่ใช่แอดออนของ Minecraft Bedrock');
  const world = worldDir(bdsDir);
  const installed = [];
  const skipped = [];
  const warnings = [];
  for (const root of roots) {
    const where = root.replace(/\/$/, '') || fileName;
    let manifest;
    try {
      manifest = parseJsonLoose(files.get(root + 'manifest.json').toString('utf8'));
    } catch {
      skipped.push(`${where}: อ่าน manifest.json ไม่ได้`);
      continue;
    }
    const kind = packKind(manifest);
    const uuid = String(manifest.header?.uuid ?? '');
    if (!kind || !/^[0-9a-f-]{32,36}$/i.test(uuid)) {
      skipped.push(`${where}: ไม่ใช่ behavior/resource pack (ข้าม)`);
      continue;
    }
    if (OUR_PACKS.has(uuid)) {
      skipped.push(`${where}: แพ็กของ Voice Zones อัปเดตเองทุกครั้งที่เปิดเซิร์ฟ`);
      continue;
    }
    const name = cleanName(manifest.header.name) || path.basename(where);
    const version = toVersion(manifest.header.version);
    const base = path.join(bdsDir, KIND[kind].folder);
    const existing = findPackFolder(base, uuid);
    const folder = existing ?? path.join(base, folderName(name, uuid));
    if (existing) {
      const keep = path.join(bdsDir, '_replaced_packs');
      fs.mkdirSync(keep, { recursive: true });
      fs.renameSync(existing, path.join(keep, `${path.basename(existing)}-${Date.now()}`));
    }
    for (const [file, data] of files) {
      if (!file.startsWith(root)) continue;
      const dest = path.resolve(folder, file.slice(root.length));
      if (!dest.startsWith(path.resolve(folder) + path.sep)) continue; // never outside the pack folder
      fs.mkdirSync(path.dirname(dest), { recursive: true });
      fs.writeFileSync(dest, data);
    }
    enablePack(path.join(world, KIND[kind].list), uuid, version);
    if (usesBetaApis(manifest)) warnings.push(`${name}: ใช้ Script API รุ่น beta — ต้องเปิด "Beta APIs" ในโลก ไม่งั้นสคริปต์ของแพ็กนี้จะไม่ทำงาน`);
    installed.push({ name, kind, uuid, version: version.join('.'), folder: path.basename(folder), updated: Boolean(existing) });
  }
  if (!installed.length && !skipped.length) throw new Error('ไม่พบแพ็กที่ติดตั้งได้ในไฟล์นี้');
  return { installed, skipped, warnings };
}
