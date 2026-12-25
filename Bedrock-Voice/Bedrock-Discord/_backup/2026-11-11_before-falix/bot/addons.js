// What lives in the server folder, for both kinds of server (`files` from files.js: server\ on this computer, or the
// server at a game host): server.properties, the Voice Zones packs, other addons (install .mcaddon / .mcpack / .zip
// uploads, list them, switch them on and off) and the allowlist. The server only reads packs when it starts, so pack
// changes need a restart. Packs that ship with the server are hidden.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { propertyIn } from './bds.js';
import { unzipAll } from './zip.js';

const KIND = {
  behavior: { folder: 'behavior_packs', list: 'world_behavior_packs.json', label: 'Behavior' },
  resource: { folder: 'resource_packs', list: 'world_resource_packs.json', label: 'Resource' },
};
const BUILT_IN = /^(vanilla|chemistry|experimental_|editor$|server_(editor_|ui_)?library$)/i;
const OURS = [
  { folder: 'VoiceZones_BP', kind: 'behavior', uuid: 'e1768426-bcf4-4e7d-89fe-b0d0519ac848' },
  { folder: 'VoiceZones_RP', kind: 'resource', uuid: 'ab3fb595-05f7-4f05-9875-9beb42a9e3a4' },
];
export const OUR_PACKS = new Set(OURS.map((p) => p.uuid));
// Copies of our packs under another uuid (an old .mcaddon uploaded as an addon): two copies run the scripts twice.
const OUR_NAME = /^Bedrock-Discord Voice Zones\b/i;
const HASH_FILE = '.vz-hash'; // inside our pack folders: which files were sent last, to skip sending them again
export const WANTED_PROPERTIES = { 'content-log-console-output-enabled': 'true', 'texturepack-required': 'true' };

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
const text = async (files, rel) => {
  const data = await files.read(rel);
  return data === null ? null : data.toString('utf8');
};
const stamp = () => new Date().toISOString().replace(/[-:]/g, '').replace('T', '-').slice(0, 15);

// ---- server.properties ----

export async function levelName(files) {
  return propertyIn(await text(files, 'server.properties'), 'level-name') || 'Bedrock level';
}

const worldDir = async (files) => `worlds/${await levelName(files)}`;

// Returns the text with the settings changed, and which keys had to change.
export function applyProperties(source, wanted) {
  const eol = source.includes('\r\n') ? '\r\n' : '\n';
  const lines = source.split(/\r?\n/);
  const changed = [];
  for (const [key, value] of Object.entries(wanted)) {
    const at = lines.findIndex((line) => !line.trimStart().startsWith('#') && line.split('=')[0].trim() === key);
    if (at >= 0 && lines[at].split('=').slice(1).join('=').trim() === value) continue;
    if (at >= 0) lines[at] = `${key}=${value}`;
    else lines.splice(lines.at(-1) === '' ? lines.length - 1 : lines.length, 0, `${key}=${value}`);
    changed.push(key);
  }
  return { text: lines.join(eol), changed };
}

// Settings the system needs in server.properties:
//   content-log-console-output-enabled  the addon talks to the bot through the content log, printed only when on
//   texturepack-required                players need the item icons and border particles from the resource pack
// Returns the keys that had to change (the original file is kept once as server.properties.bak).
export async function prepareProperties(files, wanted = WANTED_PROPERTIES) {
  const source = await text(files, 'server.properties');
  if (source === null) throw new Error('ไม่พบไฟล์ server.properties ในเซิร์ฟ (เซิร์ฟอาจยังติดตั้งไม่เสร็จ — เปิดเซิร์ฟสักครั้งก่อน)');
  const { text: next, changed } = applyProperties(source, wanted);
  if (!changed.length) return changed;
  if ((await files.read('server.properties.bak')) === null) await files.write('server.properties.bak', source);
  await files.write('server.properties', next);
  return changed;
}

// ---- world pack lists ----

async function readList(files, rel, strict = true) {
  const source = await text(files, rel);
  if (source === null) return { list: [], exists: false };
  let list;
  try {
    list = parseJsonLoose(source);
  } catch (e) {
    if (!strict) return { list: [], exists: true };
    throw new Error(`อ่าน ${rel} ไม่ได้ (${e.message}) — แก้ไฟล์ให้เป็น JSON ที่ถูกต้องก่อน`);
  }
  if (!Array.isArray(list)) {
    if (!strict) return { list: [], exists: true };
    throw new Error(`${rel} ต้องเป็นรายการ [ ... ]`);
  }
  return { list, exists: true, source };
}

async function writeList(files, rel, list, { exists, source }) {
  if (exists && (await files.read(rel + '.bak')) === null) await files.write(rel + '.bak', source ?? '[]');
  await files.write(rel, JSON.stringify(list, null, 2) + '\n');
}

// Adds one pack to a world pack list file, keeping every other pack. Returns true when the file changed.
export async function enablePack(files, rel, uuid, version) {
  const found = await readList(files, rel);
  const entry = found.list.find((pack) => pack.pack_id === uuid);
  if (entry && JSON.stringify(entry.version) === JSON.stringify(version)) return false;
  if (entry) entry.version = version;
  else found.list.push({ pack_id: uuid, version });
  await writeList(files, rel, found.list, found);
  return true;
}

// Removes one pack from a world pack list file. Returns true when the file changed.
export async function disablePack(files, rel, uuid) {
  const found = await readList(files, rel, false);
  if (!found.list.some((pack) => pack.pack_id === uuid)) return false;
  await writeList(files, rel, found.list.filter((pack) => pack.pack_id !== uuid), found);
  return true;
}

// ---- reading pack folders ----

async function readManifest(files, folder) {
  const source = await text(files, `${folder}/manifest.json`);
  if (source === null) return null;
  try {
    return parseJsonLoose(source);
  } catch {
    return null;
  }
}

const folders = async (files, base) => (await files.list(base)).filter((f) => f.dir).map((f) => f.name);

// Every non-built-in pack folder of one kind: [{ dir, manifest }]
async function packFolders(files, kind) {
  const base = KIND[kind].folder;
  const out = [];
  for (const dir of await folders(files, base)) {
    if (BUILT_IN.test(dir)) continue;
    const manifest = await readManifest(files, `${base}/${dir}`);
    if (manifest?.header?.uuid) out.push({ dir, manifest });
  }
  return out;
}

function packKind(manifest) {
  const types = (manifest.modules ?? []).map((m) => m.type);
  if (types.includes('resources')) return 'resource';
  if (types.some((t) => ['data', 'script', 'javascript', 'client_data'].includes(t))) return 'behavior';
  return null; // skin packs, world templates
}

const usesBetaApis = (manifest) => (manifest.dependencies ?? []).some((d) => String(d.module_name ?? '').startsWith('@minecraft/') && /beta/i.test(String(d.version)));

// ---- the Voice Zones packs ----

// All files of a folder on this computer: Map(relative path -> Buffer)
function readFolder(dir) {
  const out = new Map();
  const walk = (sub) => {
    for (const d of fs.readdirSync(path.join(dir, sub), { withFileTypes: true })) {
      const rel = sub ? `${sub}/${d.name}` : d.name;
      if (d.isDirectory()) walk(rel);
      else if (d.isFile() && d.name !== HASH_FILE) out.set(rel, fs.readFileSync(path.join(dir, rel)));
    }
  };
  walk('');
  return out;
}

function hashFiles(entries) {
  const hash = crypto.createHash('sha256');
  for (const name of [...entries.keys()].sort()) hash.update(name).update('\0').update(entries.get(name)).update('\0');
  return hash.digest('hex');
}

// Copies the behavior and resource packs into the server (only when their files changed) and adds them to the
// world's pack lists. If the world doesn't exist yet, its folder is made with just the lists, and the server creates
// the world around them. Other copies of Voice Zones (another uuid) are switched off and moved to _replaced_packs.
// Returns { level, changed: [folder names sent or switched on], retired: [pack names moved away] }.
export async function installPacks({ files, addonDir }) {
  const level = await levelName(files);
  const world = `worlds/${level}`;
  const changed = [];
  for (const pack of OURS) {
    const source = path.join(addonDir, pack.folder);
    const entries = readFolder(source);
    const { version } = parseJsonLoose(entries.get('manifest.json').toString('utf8')).header;
    const hash = hashFiles(entries);
    const target = `${KIND[pack.kind].folder}/${pack.folder}`;
    const sent = String((await files.read(`${target}/${HASH_FILE}`)) ?? '').trim();
    let touched = false;
    if (sent !== hash) {
      entries.set(HASH_FILE, Buffer.from(hash + '\n'));
      await files.putFolder(target, entries);
      touched = true;
    }
    if (await enablePack(files, `${world}/${KIND[pack.kind].list}`, pack.uuid, toVersion(version))) touched = true;
    if (touched) changed.push(pack.folder);
  }
  const retired = [];
  for (const kind of Object.keys(KIND)) {
    for (const { dir, manifest } of await packFolders(files, kind)) {
      const uuid = manifest.header.uuid;
      if (OUR_PACKS.has(uuid) || !OUR_NAME.test(cleanName(manifest.header.name))) continue;
      await disablePack(files, `${world}/${KIND[kind].list}`, uuid);
      await files.move(`${KIND[kind].folder}/${dir}`, `_replaced_packs/${dir}-${stamp()}`);
      retired.push(`${cleanName(manifest.header.name)} v${toVersion(manifest.header.version).join('.')} (${kind === 'behavior' ? 'BP' : 'RP'})`);
    }
  }
  return { level, changed, retired };
}

// ---- other addons ----

// Every non-built-in pack in the server folders, plus world entries whose pack folder is gone.
export async function listAddons(files) {
  const world = await worldDir(files);
  const packs = [];
  for (const [kind, k] of Object.entries(KIND)) {
    const { list: enabled } = await readList(files, `${world}/${k.list}`, false);
    const seen = new Set();
    for (const { dir, manifest } of await packFolders(files, kind)) {
      const uuid = manifest.header.uuid;
      if (seen.has(uuid)) continue;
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
        copy: !OUR_PACKS.has(uuid) && OUR_NAME.test(cleanName(manifest.header.name)),
        betaApis: usesBetaApis(manifest),
      });
    }
    for (const p of enabled) {
      if (!seen.has(p.pack_id)) packs.push({ kind, uuid: p.pack_id, name: '(ไม่พบไฟล์ของแพ็กนี้)', version: toVersion(p.version).join('.'), folder: '', enabled: true, missing: true });
    }
  }
  return { world: world.slice('worlds/'.length), packs };
}

export async function setAddonEnabled(files, uuid, enabled) {
  const pack = (await listAddons(files)).packs.find((p) => p.uuid === uuid);
  if (!pack) throw new Error('ไม่พบแพ็กนี้');
  if (pack.ours && !enabled) throw new Error('แพ็กของ Voice Zones ปิดไม่ได้ (บอทใช้คุยกับเกม)');
  const list = `${await worldDir(files)}/${KIND[pack.kind].list}`;
  if (enabled) await enablePack(files, list, uuid, toVersion(pack.version));
  else await disablePack(files, list, uuid);
  return { ...pack, enabled };
}

// Folder names stay plain ASCII (the server is happiest that way); the uuid start keeps them unique.
const folderName = (name, uuid) => `${name.replace(/[^A-Za-z0-9 _.-]/g, '').trim().replace(/\s+/g, '_').slice(0, 40) || 'addon'}_${uuid.slice(0, 8)}`;

// Installs every pack found in an uploaded .mcaddon / .mcpack / .zip and switches it on for the world.
// A pack that is already installed (same uuid) is updated; its old folder is kept in _replaced_packs.
export async function installAddon({ files, buffer, fileName = 'addon' }) {
  const all = unzipAll(buffer);
  const roots = [...all.keys()].filter((f) => /(^|\/)manifest\.json$/i.test(f)).map((f) => f.slice(0, -'manifest.json'.length));
  if (!roots.length) throw new Error('ไม่พบ manifest.json ในไฟล์ — ไม่ใช่แอดออนของ Minecraft Bedrock');
  const world = await worldDir(files);
  const installed = [];
  const skipped = [];
  const warnings = [];
  const existing = { behavior: null, resource: null }; // folders already there, read once
  for (const root of roots) {
    const where = root.replace(/\/$/, '') || fileName;
    let manifest;
    try {
      manifest = parseJsonLoose(all.get(root + 'manifest.json').toString('utf8'));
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
    const name = cleanName(manifest.header.name) || path.posix.basename(where);
    if (OUR_PACKS.has(uuid) || OUR_NAME.test(name)) {
      skipped.push(`${where}: เป็นแพ็ก Voice Zones — บอทใส่ให้เองทุกครั้งที่เปิดเซิร์ฟ ไม่ต้องอัปโหลด (ใส่ 2 ชุดเมนูจะซ้อนกัน)`);
      continue;
    }
    const version = toVersion(manifest.header.version);
    const base = KIND[kind].folder;
    existing[kind] ??= await packFolders(files, kind);
    const old = existing[kind].find((p) => p.manifest.header.uuid === uuid);
    const folder = `${base}/${old?.dir ?? folderName(name, uuid)}`;
    if (old) {
      await files.move(`${base}/${old.dir}`, `_replaced_packs/${old.dir}-${stamp()}`);
      existing[kind] = existing[kind].filter((p) => p !== old);
    }
    const entries = new Map();
    for (const [file, data] of all) if (file.startsWith(root)) entries.set(file.slice(root.length), data);
    await files.putFolder(folder, entries);
    await enablePack(files, `${world}/${KIND[kind].list}`, uuid, version);
    if (usesBetaApis(manifest)) warnings.push(`${name}: ใช้ Script API รุ่น beta — ต้องเปิด "Beta APIs" ในโลก ไม่งั้นสคริปต์ของแพ็กนี้จะไม่ทำงาน`);
    installed.push({ name, kind, uuid, version: version.join('.'), folder: path.posix.basename(folder), updated: Boolean(old) });
  }
  if (!installed.length && !skipped.length) throw new Error('ไม่พบแพ็กที่ติดตั้งได้ในไฟล์นี้');
  return { installed, skipped, warnings };
}

// ---- allowlist ----

async function readAllowlist(files) {
  try {
    const list = JSON.parse((await text(files, 'allowlist.json')) ?? '[]');
    return Array.isArray(list) ? list : [];
  } catch {
    return [];
  }
}

// New servers often ship with allow-list=true and nobody on it, so nobody can join until names are added.
export async function allowList(files) {
  const on = /^true$/i.test(propertyIn(await text(files, 'server.properties'), 'allow-list') ?? '');
  return { on, names: (await readAllowlist(files)).map((entry) => entry.name).filter(Boolean) };
}

// Adds or removes a name in allowlist.json (gamertags compare without case). The running server picks the change up
// with "allowlist reload". Returns whether the list changed.
export async function editAllowlist(files, name, add) {
  const list = await readAllowlist(files);
  const key = name.toLowerCase();
  const at = list.findIndex((entry) => String(entry.name ?? '').toLowerCase() === key);
  if (add ? at >= 0 : at < 0) return false;
  if (add) list.push({ ignoresPlayerLimit: false, name });
  else list.splice(at, 1);
  await files.write('allowlist.json', JSON.stringify(list, null, 2) + '\n');
  return true;
}
