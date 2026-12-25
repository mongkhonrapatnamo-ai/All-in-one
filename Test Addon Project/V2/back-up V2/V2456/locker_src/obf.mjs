// Layer 3: javascript-obfuscator (run with Deno, like the original program):
//   deno run --allow-read --allow-write --allow-env --no-check obf.mjs jobs.json npm:javascript-obfuscator@5.7.0 [preset]
// jobs.json: [{ src, dst, options? }] — options override the preset. "browser-no-eval" keeps eval out of the
// output (Minecraft's script engine doesn't allow it).
const PRESETS = {
  light: {
    compact: true,
    stringArray: true,
    stringArrayEncoding: ['rc4'],
    stringArrayThreshold: 1,
    renameGlobals: false,
    identifierNamesGenerator: 'hexadecimal',
    selfDefending: false,
  },
  medium: {
    compact: true,
    target: 'browser-no-eval',
    identifierNamesGenerator: 'hexadecimal',
    renameGlobals: false,
    selfDefending: false,
    simplify: true,
    splitStrings: true,
    splitStringsChunkLength: 6,
    stringArray: true,
    stringArrayEncoding: ['rc4'],
    stringArrayThreshold: 1,
    stringArrayRotate: true,
    stringArrayShuffle: true,
    stringArrayIndexShift: true,
    stringArrayWrappersCount: 2,
    stringArrayWrappersChainedCalls: true,
    stringArrayWrappersType: 'function',
    stringArrayWrappersParametersMaxCount: 4,
    transformObjectKeys: true,
    numbersToExpressions: false,
    controlFlowFlattening: false,
    deadCodeInjection: false,
  },
  heavy: {
    compact: true,
    target: 'browser-no-eval',
    identifierNamesGenerator: 'hexadecimal',
    renameGlobals: false,
    selfDefending: false,
    simplify: true,
    splitStrings: true,
    splitStringsChunkLength: 5,
    stringArray: true,
    stringArrayEncoding: ['rc4'],
    stringArrayThreshold: 1,
    stringArrayRotate: true,
    stringArrayShuffle: true,
    stringArrayIndexShift: true,
    stringArrayWrappersCount: 3,
    stringArrayWrappersChainedCalls: true,
    stringArrayWrappersType: 'function',
    stringArrayWrappersParametersMaxCount: 5,
    transformObjectKeys: true,
    numbersToExpressions: true,
    controlFlowFlattening: true,
    controlFlowFlatteningThreshold: 0.5,
    deadCodeInjection: true,
    deadCodeInjectionThreshold: 0.2,
  },
};

const mod = await import(Deno.args[1]);
const ob = mod.default || mod;
const preset = PRESETS[Deno.args[2] || 'heavy'] ?? PRESETS.heavy;
const jobs = JSON.parse(await Deno.readTextFile(Deno.args[0]));
let bad = 0;
for (const j of jobs) {
  try {
    const src = await Deno.readTextFile(j.src);
    const options = { ...preset, ...(j.options || {}), seed: Math.floor(Math.random() * 1e9) };
    await Deno.writeTextFile(j.dst, ob.obfuscate(src, options).getObfuscatedCode());
  } catch (e) {
    bad++;
    console.error('OBF_FAIL ' + j.src + ' :: ' + ((e && e.message) || e));
  }
}
console.log('OBF_DONE ' + (jobs.length - bad) + '/' + jobs.length);
