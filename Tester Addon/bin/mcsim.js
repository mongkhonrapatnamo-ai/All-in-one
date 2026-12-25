#!/usr/bin/env node
/**
 * MCSim entry point.
 *
 * Addon scripts are real ESM modules, so we evaluate them with vm.SourceTextModule.
 * That API only exists when node runs with --experimental-vm-modules, so if the flag
 * is missing we re-exec ourselves once with it instead of making the user remember.
 */
import vm from 'node:vm';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const self = fileURLToPath(import.meta.url);

if (typeof vm.SourceTextModule !== 'function') {
  const res = spawnSync(
    process.execPath,
    ['--experimental-vm-modules', '--no-warnings', self, ...process.argv.slice(2)],
    { stdio: 'inherit' }
  );
  process.exit(res.status ?? 1);
}

const { main } = await import('../src/cli.js');
await main(process.argv.slice(2));
