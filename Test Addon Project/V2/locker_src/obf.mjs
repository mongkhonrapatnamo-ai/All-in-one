// Layer 3: javascript-obfuscator, run with Node.js.
// argv: obf.mjs jobs.json node_modules [light|medium|heavy]
// jobs.json: [{ src, dst, options? }]
import { readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import path from 'node:path';

const jobsPath = process.argv[2];
const modulesPath = process.argv[3];
const presetName = process.argv[4] || 'medium';
if (!jobsPath || !modulesPath) {
  console.error('Usage: node obf.mjs jobs.json node_modules [preset]');
  process.exit(2);
}
const require = createRequire(path.join(path.resolve(modulesPath), '..', 'package.json'));
const imported = require('javascript-obfuscator');
const obfuscator = imported.default || imported;

const PRESETS = {
  light: {
    compact: true, stringArray: true, stringArrayEncoding: ['rc4'],
    stringArrayThreshold: 1, renameGlobals: false,
    identifierNamesGenerator: 'hexadecimal', selfDefending: false,
  },
  medium: {
    compact: true, target: 'browser-no-eval',
    identifierNamesGenerator: 'hexadecimal', renameGlobals: false,
    selfDefending: false, simplify: true, splitStrings: true,
    splitStringsChunkLength: 6, stringArray: true,
    stringArrayEncoding: ['rc4'], stringArrayThreshold: 1,
    stringArrayRotate: true, stringArrayShuffle: true,
    stringArrayIndexShift: true, stringArrayWrappersCount: 2,
    stringArrayWrappersChainedCalls: true, stringArrayWrappersType: 'function',
    stringArrayWrappersParametersMaxCount: 4, transformObjectKeys: true,
    numbersToExpressions: false, controlFlowFlattening: false,
    deadCodeInjection: false,
  },
  heavy: {
    compact: true, target: 'browser-no-eval',
    identifierNamesGenerator: 'hexadecimal', renameGlobals: false,
    selfDefending: false, simplify: true, splitStrings: true,
    splitStringsChunkLength: 5, stringArray: true,
    stringArrayEncoding: ['rc4'], stringArrayThreshold: 1,
    stringArrayRotate: true, stringArrayShuffle: true,
    stringArrayIndexShift: true, stringArrayWrappersCount: 3,
    stringArrayWrappersChainedCalls: true, stringArrayWrappersType: 'function',
    stringArrayWrappersParametersMaxCount: 5, transformObjectKeys: true,
    numbersToExpressions: true, controlFlowFlattening: true,
    controlFlowFlatteningThreshold: 0.5, deadCodeInjection: true,
    deadCodeInjectionThreshold: 0.2,
  },
};
const preset = PRESETS[presetName] || PRESETS.medium;
const jobs = JSON.parse(await readFile(jobsPath, 'utf8'));
let bad = 0;
for (const job of jobs) {
  try {
    const source = await readFile(job.src, 'utf8');
    const options = {
      ...preset,
      ...(job.options || {}),
      seed: Math.floor(Math.random() * 1e9),
    };
    const result = obfuscator.obfuscate(source, options).getObfuscatedCode();
    await writeFile(job.dst, result, 'utf8');
  } catch (error) {
    bad++;
    console.error('OBF_FAIL ' + job.src + ' :: ' + (error?.message || error));
  }
}
console.log(`OBF_DONE ${jobs.length - bad}/${jobs.length}`);
if (bad) process.exitCode = 1;
