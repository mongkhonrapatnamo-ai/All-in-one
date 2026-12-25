/**
 * Runs addon scripts as real ES modules inside a vm context whose globals match
 * the Bedrock script sandbox: console exists, browser and Node APIs do not.
 */
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { buildModules } from './api/index.js';
import { formatValue } from '../logger.js';

export class Sandbox {
  constructor(ctx) {
    this.ctx = ctx;
    this.modules = buildModules(ctx);
    this.cache = new Map(); // absolute path -> vm.SourceTextModule
    this.synthetic = new Map();
    this.context = vm.createContext(this._globals(), {
      name: 'minecraft-script-sandbox',
      codeGeneration: { strings: false, wasm: false },
    });
  }

  _globals() {
    const ctx = this.ctx;
    const mkConsole = (source) => ({
      log: (...a) => ctx.logger.info(source, a.map((x) => formatValue(x)).join(' ')),
      info: (...a) => ctx.logger.info(source, a.map((x) => formatValue(x)).join(' ')),
      warn: (...a) => ctx.logger.warn(source, a.map((x) => formatValue(x)).join(' ')),
      error: (...a) => ctx.logger.error(source, a.map((x) => formatValue(x)).join(' ')),
      debug: (...a) => ctx.logger.debug(source, a.map((x) => formatValue(x)).join(' ')),
      trace: (...a) => ctx.logger.trace(source, a.map((x) => formatValue(x)).join(' ')),
    });
    this._mkConsole = mkConsole;

    const globals = {
      console: mkConsole('script'),
      TextEncoder,
      TextDecoder,
      structuredClone,
      // Bedrock does expose these; everything else is deliberately absent.
    };
    globals.globalThis = globals;
    return globals;
  }

  _resolve(specifier, referencingPath) {
    const base = path.dirname(referencingPath);
    const raw = path.resolve(base, specifier);
    const candidates = [raw, `${raw}.js`, `${raw}.mjs`, path.join(raw, 'index.js')];
    for (const c of candidates) {
      try { if (fs.statSync(c).isFile()) return c; } catch { /* keep looking */ }
    }
    return null;
  }

  _syntheticFor(specifier) {
    if (this.synthetic.has(specifier)) return this.synthetic.get(specifier);
    const ns = this.modules.get(specifier);
    const names = Object.keys(ns);
    const mod = new vm.SyntheticModule(
      [...names, 'default'],
      function () {
        for (const n of names) this.setExport(n, ns[n]);
        this.setExport('default', ns);
      },
      { identifier: specifier, context: this.context }
    );
    this.synthetic.set(specifier, mod);
    return mod;
  }

  async _load(file, packName) {
    const abs = path.resolve(file);
    if (this.cache.has(abs)) return this.cache.get(abs);

    const source = fs.readFileSync(abs, 'utf8');
    const mod = new vm.SourceTextModule(source, {
      identifier: abs,
      context: this.context,
      initializeImportMeta: (meta) => { meta.url = `file://${abs.replace(/\\/g, '/')}`; },
      importModuleDynamically: (specifier, script) => this._linkOne(specifier, abs, packName),
    });
    this.cache.set(abs, mod);
    return mod;
  }

  async _linkOne(specifier, referencingPath, packName) {
    if (this.modules.has(specifier)) {
      // Bedrock refuses to load a script that imports a module the manifest never declared.
      const declared = this._declared;
      if (declared && !declared.has(specifier)) {
        throw new Error(
          `import "${specifier}" ไม่ได้ประกาศใน manifest.dependencies ของแพ็ก "${packName}" — ` +
          `เกมจริงจะไม่โหลดสคริปต์นี้เลย`
        );
      }
      return this._syntheticFor(specifier);
    }

    if (specifier.startsWith('.') || specifier.startsWith('/')) {
      const resolved = this._resolve(specifier, referencingPath);
      if (!resolved) {
        throw new Error(
          `ไม่พบโมดูล "${specifier}" (จาก ${path.basename(referencingPath)}) — ` +
          `Bedrock ต้องใส่นามสกุล .js ให้ครบ เช่น "./utils.js"`
        );
      }
      const mod = await this._load(resolved, packName);
      if (mod.status === 'unlinked') await mod.link((s, ref) => this._linkOne(s, ref.identifier, packName));
      return mod;
    }

    throw new Error(
      `ไม่มีโมดูล "${specifier}" ใน Bedrock script sandbox — ใช้ได้เฉพาะ ` +
      [...this.modules.keys()].join(', ')
    );
  }

  /**
   * Links and evaluates one pack's entry point.
   * @returns {{ok:boolean, error?:Error}}
   */
  async evaluateEntry(pack) {
    const entry = pack.script.entryPath;
    const source = `script:${pack.name}`;
    this.context.console = this._mkConsole(source);
    this._declared = new Set(
      (pack.manifest?.dependencies ?? []).map((d) => d?.module_name).filter(Boolean)
    );

    try {
      const mod = await this._load(entry, pack.name);
      await mod.link((specifier, referencing) => this._linkOne(specifier, referencing.identifier, pack.name));
      await mod.evaluate();
      this.ctx.logger.info('sandbox', `โหลดสคริปต์ "${pack.name}" สำเร็จ (${path.basename(entry)})`);
      return { ok: true, namespace: mod.namespace };
    } catch (err) {
      this.ctx.logger.exception(source, err, 'สคริปต์พังตอนโหลด (addon จะไม่ทำงานเลยในเกม)');
      this.ctx.stats.loadErrors++;
      return { ok: false, error: err };
    }
  }
}
