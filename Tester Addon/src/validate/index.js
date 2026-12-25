/**
 * Static checks that run before (and independently of) the simulation.
 * These catch the class of mistakes that make a pack simply not show up in-game:
 * bad manifest, duplicate UUIDs, broken JSON, missing entry file, dangling texture refs.
 */
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { exists, readJson, relative, stripJsonc } from '../util/fsx.js';
import { packJson } from '../pack/loader.js';

const UUID_RE = /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/;
const ID_RE = /^[a-z0-9_]+:[a-z0-9_.\-/]+$/;

const KNOWN_SCRIPT_MODULES = new Set([
  '@minecraft/server',
  '@minecraft/server-ui',
  '@minecraft/server-gametest',
  '@minecraft/server-net',
  '@minecraft/server-admin',
  '@minecraft/server-editor',
  '@minecraft/debug-utilities',
  '@minecraft/vanilla-data',
  '@minecraft/math',
]);

class Report {
  constructor() { this.issues = []; }
  add(level, code, message, opts = {}) {
    this.issues.push({ level, code, message, file: opts.file ?? null, line: opts.line ?? null, hint: opts.hint ?? null, pack: opts.pack ?? null });
  }
  error(code, message, opts) { this.add('error', code, message, opts); }
  warn(code, message, opts) { this.add('warn', code, message, opts); }
  info(code, message, opts) { this.add('info', code, message, opts); }
  get errorCount() { return this.issues.filter((i) => i.level === 'error').length; }
  get warnCount() { return this.issues.filter((i) => i.level === 'warn').length; }
}

function isVersion(v) {
  if (typeof v === 'string') return /^\d+\.\d+\.\d+(-[\w.]+)?$/.test(v);
  return Array.isArray(v) && v.length === 3 && v.every((n) => Number.isInteger(n) && n >= 0);
}

function verStr(v) {
  return Array.isArray(v) ? v.join('.') : String(v ?? '?');
}

/* ------------------------------------------------------------------ manifest */

function checkManifest(pack, report, ctx) {
  const at = { pack: pack.name, file: relative(ctx.root, pack.manifestFile) };

  if (pack.manifestError) {
    report.error('MANIFEST_PARSE', `manifest.json อ่านไม่ผ่าน: ${pack.manifestError.error}`, {
      ...at, line: pack.manifestError.line,
      hint: 'ตรวจ comma เกิน วงเล็บไม่ครบ หรือ encoding ไม่ใช่ UTF-8',
    });
    return;
  }
  const m = pack.manifest;
  if (!m || typeof m !== 'object') {
    report.error('MANIFEST_EMPTY', 'manifest.json ว่างหรือไม่ใช่ object', at);
    return;
  }

  if (m.format_version === undefined) {
    report.error('MANIFEST_FORMAT_VERSION', 'ไม่มี format_version ใน manifest', { ...at, hint: 'ใส่ "format_version": 2' });
  } else if (Number(m.format_version) < 2) {
    report.warn('MANIFEST_FORMAT_OLD', `format_version = ${m.format_version} เก่ามาก แนะนำ 2`, at);
  }

  const h = m.header;
  if (!h) {
    report.error('MANIFEST_NO_HEADER', 'ไม่มี header ใน manifest', at);
  } else {
    if (!h.name) report.warn('HEADER_NO_NAME', 'header.name ว่าง — ในเกมจะไม่เห็นชื่อแพ็ก', at);
    if (!h.uuid) report.error('HEADER_NO_UUID', 'header.uuid ว่าง', at);
    else if (!UUID_RE.test(h.uuid)) report.error('HEADER_BAD_UUID', `header.uuid ไม่ใช่ UUID v4: "${h.uuid}"`, at);
    if (!isVersion(h.version)) {
      report.error('HEADER_BAD_VERSION', `header.version ต้องเป็น [major,minor,patch] (ได้ ${JSON.stringify(h.version)})`, at);
    }
    if (pack.type !== 'skin_pack') {
      if (!isVersion(h.min_engine_version)) {
        report.error('HEADER_MIN_ENGINE', 'header.min_engine_version ต้องเป็น [major,minor,patch]', {
          ...at, hint: 'เช่น [1, 21, 0] — ถ้าสูงกว่าเวอร์ชันเกมในมือถือ แพ็กจะไม่ขึ้นในรายการ',
        });
      } else {
        const [maj, min] = h.min_engine_version;
        if (maj !== 1) report.error('HEADER_MIN_ENGINE_MAJOR', `min_engine_version major ควรเป็น 1 (ได้ ${maj})`, at);
        else if (min < 13) report.warn('HEADER_MIN_ENGINE_OLD', `min_engine_version ${verStr(h.min_engine_version)} เก่ามาก`, at);
      }
    }
  }

  const modules = m.modules;
  if (!Array.isArray(modules) || modules.length === 0) {
    report.error('MANIFEST_NO_MODULES', 'ไม่มี modules — เกมจะไม่รู้ว่าแพ็กนี้เป็นชนิดไหน', at);
  } else {
    modules.forEach((mod, i) => {
      const where = `modules[${i}]`;
      if (!mod || typeof mod !== 'object') { report.error('MODULE_BAD', `${where} ไม่ใช่ object`, at); return; }
      if (!mod.type) report.error('MODULE_NO_TYPE', `${where}.type ว่าง`, at);
      if (!mod.uuid) report.error('MODULE_NO_UUID', `${where}.uuid ว่าง`, at);
      else if (!UUID_RE.test(mod.uuid)) report.error('MODULE_BAD_UUID', `${where}.uuid ไม่ใช่ UUID: "${mod.uuid}"`, at);
      else if (h?.uuid && mod.uuid === h.uuid) {
        report.error('MODULE_UUID_SAME_AS_HEADER', `${where}.uuid ซ้ำกับ header.uuid — Minecraft จะปฏิเสธแพ็ก`, at);
      }
      if (!isVersion(mod.version)) report.error('MODULE_BAD_VERSION', `${where}.version ต้องเป็น [major,minor,patch]`, at);

      if (mod.type === 'script' || mod.type === 'javascript') {
        if (mod.type === 'javascript') {
          report.warn('MODULE_JS_LEGACY', 'module type "javascript" เป็นของ GameTest รุ่นเก่า — ใช้ "script" แทน', at);
        }
        if (mod.language && mod.language !== 'javascript') {
          report.error('MODULE_LANGUAGE', `${where}.language ต้องเป็น "javascript"`, at);
        }
        if (!mod.entry) {
          report.error('MODULE_NO_ENTRY', `${where}.entry ว่าง — ต้องชี้ไฟล์ เช่น "scripts/main.js"`, at);
        } else if (!exists(path.join(pack.root, mod.entry))) {
          report.error('MODULE_ENTRY_MISSING', `ไม่พบไฟล์ entry "${mod.entry}"`, {
            ...at, hint: 'path ต้องอิงจากรากแพ็ก และตัวพิมพ์เล็ก/ใหญ่ต้องตรง (Android แยกตัวพิมพ์)',
          });
        }
      }
    });
  }

  if (m.dependencies !== undefined && !Array.isArray(m.dependencies)) {
    report.error('DEPS_NOT_ARRAY', 'dependencies ต้องเป็น array', at);
  }
  for (const dep of m.dependencies ?? []) {
    if (!dep || typeof dep !== 'object') continue;
    const label = dep.module_name ?? dep.uuid ?? '(ไม่ระบุ)';
    if (dep.module_name) {
      if (!KNOWN_SCRIPT_MODULES.has(dep.module_name)) {
        report.warn('DEP_UNKNOWN_MODULE', `dependency "${dep.module_name}" ไม่ใช่โมดูลสคริปต์ที่รู้จัก`, at);
      }
      if (typeof dep.version !== 'string') {
        report.error('DEP_MODULE_VERSION', `dependency "${label}" ต้องระบุ version เป็น string เช่น "1.13.0" หรือ "1.13.0-beta"`, at);
      }
    } else if (dep.uuid) {
      if (!UUID_RE.test(dep.uuid)) report.error('DEP_BAD_UUID', `dependency uuid ไม่ถูกต้อง: "${dep.uuid}"`, at);
      if (!isVersion(dep.version)) report.error('DEP_BAD_VERSION', `dependency ${label} version ต้องเป็น [x,y,z]`, at);
    } else {
      report.error('DEP_EMPTY', 'dependency ต้องมี uuid หรือ module_name', at);
    }
  }
}

function checkCrossPack(packs, report, ctx) {
  const seen = new Map();
  for (const p of packs) {
    const slots = [
      ...(p.uuid ? [[p.uuid, `${p.name} › header.uuid`]] : []),
      ...(p.manifest?.modules ?? []).map((m, i) => [m?.uuid, `${p.name} › modules[${i}].uuid`]),
    ].filter(([uuid]) => uuid);
    for (const [uuid, where] of slots) {
      const key = uuid.toLowerCase();
      if (seen.has(key)) {
        report.error('UUID_DUPLICATE', `UUID ${uuid} ถูกใช้ซ้ำที่ ${seen.get(key)} และ ${where}`, {
          pack: p.name, hint: 'ทุก UUID ต้องไม่ซ้ำกันเลย ไม่งั้นเกมจะโหลดแค่แพ็กเดียว',
        });
      } else seen.set(key, where);
    }
  }

  // Behavior packs that depend on a pack UUID we did not load.
  const byUuid = new Map(packs.filter((p) => p.uuid).map((p) => [p.uuid.toLowerCase(), p]));
  for (const p of packs) {
    for (const dep of p.manifest?.dependencies ?? []) {
      if (!dep?.uuid || !UUID_RE.test(dep.uuid)) continue;
      if (!byUuid.has(dep.uuid.toLowerCase())) {
        report.warn('DEP_PACK_MISSING', `"${p.name}" ประกาศ dependency ${dep.uuid} แต่ไม่พบแพ็กนั้นในชุดนี้`, {
          pack: p.name, hint: 'ถ้า BP ต้องคู่กับ RP ให้ใส่ทั้งสองแพ็กไว้ในโฟลเดอร์เดียวกัน',
        });
      }
    }
  }

  const bps = packs.filter((p) => p.type === 'behavior');
  const rps = packs.filter((p) => p.type === 'resource');
  if (bps.length && !rps.length) {
    report.info('NO_RESOURCE_PACK', 'มีแต่ Behavior Pack — ถ้าแอดออนมีไอเทม/บล็อกใหม่ จะไม่มีเท็กซ์เจอร์', { pack: bps[0].name });
  }
}

/* ------------------------------------------------------------------- content */

function allJsonFiles(pack) {
  return pack.files.filter((f) => f.toLowerCase().endsWith('.json'));
}

function checkJsonSyntax(pack, report, ctx) {
  for (const rel of allJsonFiles(pack)) {
    if (rel === 'manifest.json') continue;
    const res = readJson(path.join(pack.root, rel));
    if (!res.ok) {
      report.error('JSON_PARSE', `JSON เสีย: ${res.error}`, {
        pack: pack.name, file: rel, line: res.line,
        hint: 'ส่วนใหญ่เกิดจาก comma เกินท้าย object หรือ quote ไม่ปิด',
      });
    } else {
      pack.json.set(rel, res);
    }
  }
}

function checkDefinitions(pack, report) {
  const ids = { entity: new Set(), item: new Set(), block: new Set() };
  const groups = [
    { dir: 'entities/', key: 'minecraft:entity', kind: 'entity', minFmt: '1.16.0' },
    { dir: 'items/', key: 'minecraft:item', kind: 'item', minFmt: '1.16.100' },
    { dir: 'blocks/', key: 'minecraft:block', kind: 'block', minFmt: '1.16.100' },
  ];

  for (const g of groups) {
    for (const rel of pack.files.filter((f) => f.startsWith(g.dir) && f.endsWith('.json'))) {
      const res = pack.json.get(rel) ?? readJson(path.join(pack.root, rel));
      if (!res.ok) continue;
      const doc = res.value;
      const at = { pack: pack.name, file: rel };

      if (doc.format_version === undefined) {
        report.error('DEF_NO_FORMAT_VERSION', `ไม่มี format_version ใน ${g.kind} definition`, at);
      }
      const body = doc[g.key];
      if (!body) {
        report.error('DEF_NO_BODY', `ไม่มี key "${g.key}" ในไฟล์นี้`, { ...at, hint: `ไฟล์ใน ${g.dir} ต้องมี ${g.key}` });
        continue;
      }
      const id = body.description?.identifier;
      if (!id) {
        report.error('DEF_NO_IDENTIFIER', 'ไม่มี description.identifier', at);
      } else {
        if (!ID_RE.test(id)) {
          report.error('DEF_BAD_IDENTIFIER', `identifier "${id}" ผิดรูปแบบ`, {
            ...at, hint: 'ต้องเป็น namespace:name ตัวพิมพ์เล็ก เช่น myaddon:super_sword',
          });
        }
        if (id.startsWith('minecraft:')) {
          report.warn('DEF_VANILLA_NAMESPACE', `ใช้ namespace "minecraft:" กับ ${g.kind} "${id}" — จะไปทับของ vanilla`, at);
        }
        if (ids[g.kind].has(id)) {
          report.error('DEF_DUPLICATE_ID', `identifier ซ้ำ: ${id}`, at);
        }
        ids[g.kind].add(id);
      }

      if (g.kind === 'entity') {
        if (!body.components) report.warn('ENTITY_NO_COMPONENTS', `entity "${id}" ไม่มี components`, at);
        if (body.description?.is_spawnable === undefined) {
          report.info('ENTITY_NO_SPAWNABLE', `entity "${id}" ไม่ระบุ is_spawnable`, at);
        }
      }
      if (g.kind === 'item' && !body.components) {
        report.warn('ITEM_NO_COMPONENTS', `item "${id}" ไม่มี components`, at);
      }
      if (g.kind === 'block' && !body.components) {
        report.warn('BLOCK_NO_COMPONENTS', `block "${id}" ไม่มี components`, at);
      }
    }
  }
  pack.definitions = ids;
}

function checkResources(pack, report) {
  const lower = new Set(pack.files.map((f) => f.toLowerCase()));
  const hasTexture = (p) => {
    const base = p.toLowerCase().replace(/\.(png|tga|jpg|jpeg)$/, '');
    return ['.png', '.tga', '.jpg', '.jpeg'].some((ext) => lower.has(base + ext));
  };

  for (const rel of ['textures/item_texture.json', 'textures/terrain_texture.json']) {
    const res = pack.json.get(rel) ?? (pack.files.includes(rel) ? readJson(path.join(pack.root, rel)) : null);
    if (!res?.ok) continue;
    const data = res.value.texture_data ?? {};
    for (const [key, entry] of Object.entries(data)) {
      const textures = entry?.textures;
      const list = Array.isArray(textures) ? textures : textures ? [textures] : [];
      for (const t of list) {
        const p = typeof t === 'string' ? t : t?.path;
        if (!p) continue;
        if (!hasTexture(p)) {
          report.error('TEXTURE_MISSING', `เท็กซ์เจอร์หาย: "${p}" (อ้างจาก "${key}")`, {
            pack: pack.name, file: rel,
            hint: 'ในมือถือ/Android ชื่อไฟล์แยกตัวพิมพ์เล็กใหญ่ — pig.PNG ≠ pig.png',
          });
        }
      }
    }
  }

  for (const rel of pack.files.filter((f) => f.startsWith('entity/') && f.endsWith('.json'))) {
    const res = pack.json.get(rel) ?? readJson(path.join(pack.root, rel));
    if (!res.ok) continue;
    const desc = res.value['minecraft:client_entity']?.description;
    if (!desc) continue;
    for (const [name, p] of Object.entries(desc.textures ?? {})) {
      if (typeof p === 'string' && !hasTexture(p)) {
        report.error('TEXTURE_MISSING', `client_entity "${desc.identifier}" อ้างเท็กซ์เจอร์ที่ไม่มี: "${p}" (${name})`, { pack: pack.name, file: rel });
      }
    }
    if (!desc.geometry || Object.keys(desc.geometry).length === 0) {
      report.warn('CLIENT_ENTITY_NO_GEOMETRY', `client_entity "${desc.identifier}" ไม่มี geometry`, { pack: pack.name, file: rel });
    }
  }

  const langFiles = pack.files.filter((f) => f.startsWith('texts/') && f.endsWith('.lang'));
  if (pack.type === 'resource' && langFiles.length === 0) {
    report.info('NO_LANG', 'ไม่มีไฟล์ texts/*.lang — ชื่อไอเทม/บล็อกจะโชว์เป็น key ดิบ', { pack: pack.name });
  }
  pack.langKeys = new Set();
  for (const rel of langFiles) {
    const text = fs.readFileSync(path.join(pack.root, rel), 'utf8');
    for (const line of text.split(/\r?\n/)) {
      const t = line.trim();
      if (!t || t.startsWith('#')) continue;
      const eq = t.indexOf('=');
      if (eq > 0) pack.langKeys.add(t.slice(0, eq).trim());
    }
  }
}

function checkLangCoverage(packs, report) {
  const langKeys = new Set();
  for (const p of packs) for (const k of p.langKeys ?? []) langKeys.add(k);
  if (langKeys.size === 0) return;

  for (const p of packs) {
    for (const id of p.definitions?.item ?? []) {
      if (!langKeys.has(`item.${id}`) && !langKeys.has(`item.${id}.name`)) {
        report.warn('LANG_ITEM_MISSING', `ไม่มีคำแปลของไอเทม "${id}"`, {
          pack: p.name, hint: `เพิ่มบรรทัด item.${id}=ชื่อไอเทม ใน RP/texts/en_US.lang`,
        });
      }
    }
    for (const id of p.definitions?.block ?? []) {
      if (!langKeys.has(`tile.${id}.name`)) {
        report.warn('LANG_BLOCK_MISSING', `ไม่มีคำแปลของบล็อก "${id}"`, {
          pack: p.name, hint: `เพิ่มบรรทัด tile.${id}.name=ชื่อบล็อก`,
        });
      }
    }
  }
}

/* -------------------------------------------------------------------- script */

const IMPORT_RE = /(?:^|\n)\s*import\s+(?:[\s\S]*?from\s*)?["']([^"']+)["']/g;

function checkScripts(pack, report) {
  if (!pack.script) return;
  const declared = new Set(
    (pack.manifest?.dependencies ?? []).map((d) => d?.module_name).filter(Boolean)
  );

  const jsFiles = pack.files.filter((f) => /\.(js|mjs)$/i.test(f) && !f.includes('node_modules'));
  if (jsFiles.length === 0) {
    report.error('SCRIPT_NO_FILES', 'ประกาศ script module แต่ไม่มีไฟล์ .js ในแพ็ก', { pack: pack.name });
    return;
  }

  for (const rel of jsFiles) {
    const full = path.join(pack.root, rel);
    let src;
    try { src = fs.readFileSync(full, 'utf8'); } catch { continue; }
    const at = { pack: pack.name, file: rel };

    // Syntax check without executing anything.
    try {
      new vm.SourceTextModule(src, { identifier: full });
    } catch (err) {
      const line = err?.lineNumber ?? null;
      report.error('SCRIPT_SYNTAX', `สคริปต์ syntax error: ${err.message}`, { ...at, line });
      continue;
    }

    IMPORT_RE.lastIndex = 0;
    let m;
    while ((m = IMPORT_RE.exec(src))) {
      const spec = m[1];
      if (spec.startsWith('.') || spec.startsWith('/')) {
        const base = path.resolve(path.dirname(full), spec);
        const found = ['', '.js', '.mjs', '/index.js'].some((ext) => exists(base + ext));
        if (!found) {
          report.error('SCRIPT_IMPORT_MISSING', `import "${spec}" หาไฟล์ไม่เจอ`, {
            ...at, hint: 'Bedrock ต้องใส่นามสกุล .js ให้ครบ เช่น "./utils.js"',
          });
        } else if (!/\.(js|mjs)$/.test(spec)) {
          report.error('SCRIPT_IMPORT_NO_EXT', `import "${spec}" ไม่มีนามสกุลไฟล์`, {
            ...at, hint: 'Bedrock ไม่เดานามสกุลให้ ต้องเขียน "./utils.js"',
          });
        }
        continue;
      }
      if (!KNOWN_SCRIPT_MODULES.has(spec)) {
        report.error('SCRIPT_IMPORT_UNKNOWN', `import "${spec}" ไม่ใช่โมดูลที่ Bedrock มีให้`, {
          ...at, hint: 'Bedrock ไม่มี npm — ใช้ได้แค่ @minecraft/* และไฟล์ในแพ็กเอง',
        });
      } else if (!declared.has(spec)) {
        report.error('SCRIPT_DEP_NOT_DECLARED', `import "${spec}" แต่ไม่ได้ประกาศใน manifest.dependencies`, {
          ...at, hint: `เพิ่ม { "module_name": "${spec}", "version": "1.13.0" } ใน dependencies`,
        });
      }
    }

    // Things the Bedrock script sandbox does not provide.
    for (const [re, name, hint] of [
      [/\bsetTimeout\s*\(/, 'setTimeout', 'ใช้ system.runTimeout(cb, ticks) แทน'],
      [/\bsetInterval\s*\(/, 'setInterval', 'ใช้ system.runInterval(cb, ticks) แทน'],
      [/\bfetch\s*\(/, 'fetch', 'Bedrock ไม่มี fetch — ต้องใช้ @minecraft/server-net (Bedrock Dedicated Server เท่านั้น)'],
      [/\brequire\s*\(/, 'require', 'Bedrock ใช้ ESM import เท่านั้น'],
      [/\bdocument\./, 'document', 'ไม่มี DOM ในเกม'],
      [/\bwindow\./, 'window', 'ไม่มี window ในเกม'],
      [/\blocalStorage\b/, 'localStorage', 'ใช้ world.setDynamicProperty แทน'],
    ]) {
      if (re.test(stripComments(src))) {
        report.error('SCRIPT_UNSUPPORTED_API', `ใช้ ${name}() ซึ่งไม่มีใน Bedrock script sandbox`, { ...at, hint });
      }
    }
  }
}

function stripComments(src) {
  return src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:])\/\/.*$/gm, '$1');
}

/* --------------------------------------------------------------------- entry */

export function validatePacks(packs, ctx = {}) {
  const report = new Report();
  for (const pack of packs) {
    checkManifest(pack, report, ctx);
    if (pack.manifestError) continue;
    checkJsonSyntax(pack, report, ctx);
    checkDefinitions(pack, report);
    checkResources(pack, report);
    checkScripts(pack, report);
  }
  checkCrossPack(packs, report, ctx);
  checkLangCoverage(packs, report);
  return report;
}

export function printReport(report, logger) {
  const byLevel = { error: [], warn: [], info: [] };
  for (const i of report.issues) byLevel[i.level]?.push(i);

  for (const level of ['error', 'warn', 'info']) {
    for (const issue of byLevel[level]) {
      const where = [issue.pack, issue.file && (issue.line ? `${issue.file}:${issue.line}` : issue.file)]
        .filter(Boolean).join(' › ');
      const src = where || 'validate';
      logger.log(level === 'info' ? 'info' : level, src, `[${issue.code}] ${issue.message}`);
      if (issue.hint) logger.log('trace', src, `  ↳ ${issue.hint}`);
    }
  }
  return report;
}
