import fs from 'node:fs';
import path from 'node:path';
import { Logger } from './logger.js';
import { loadPacks, describePack } from './pack/loader.js';
import { validatePacks, printReport } from './validate/index.js';
import { Simulator } from './runtime/engine.js';
import { loadScenario, runScenario } from './scenario/runner.js';
import { startDashboard } from './server/dashboard.js';
import { ensureDir, isDir } from './util/fsx.js';

const HELP = `
MCSim — เครื่องจำลอง Minecraft Bedrock (มือถือ) สำหรับทดสอบแอดออน

ใช้งาน:
  mcsim validate <path>            ตรวจไฟล์แพ็กแบบไม่ต้องรัน (manifest, JSON, texture, script)
  mcsim run <path> [--ticks N]     โหลดแอดออนเข้าโลกจำลองแล้วรัน เก็บ log
  mcsim test <path> [--scenario S] รัน scenario แล้วบอกผ่าน/ไม่ผ่าน (exit code ใช้กับ CI ได้)
  mcsim serve <path> [--port P]    เปิดหน้าจอทดสอบแบบมือถือในเบราว์เซอร์

<path> = โฟลเดอร์แอดออน, โฟลเดอร์ที่มี BP/RP, หรือไฟล์ .mcaddon / .mcpack / .zip

ตัวเลือก:
  --ticks N          จำนวน tick ที่จะรัน (ค่าเริ่มต้น 100 ; 20 tick = 1 วินาทีในเกม)
  --tps N            ความเร็ว tick loop ของโหมด serve (ค่าเริ่มต้น 20)
  --players a,b      ชื่อผู้เล่นที่ให้เข้าเกม (ค่าเริ่มต้น Steve)
  --scenario S       ไฟล์ .json หรือโฟลเดอร์ scenario (ค่าเริ่มต้น ./scenarios)
  --port P           พอร์ตของ dashboard (ค่าเริ่มต้น 8123)
  --log FILE         ที่เก็บ log แบบ JSONL (ค่าเริ่มต้น .mcsim/logs/<time>.jsonl)
  --report FILE      เขียนผลเทสต์เป็น JSON
  --level L          ระดับ log ที่โชว์: trace|debug|info|warn|error (ค่าเริ่มต้น debug)
  --auto-forms       ตอบฟอร์ม UI อัตโนมัติ (เลือกปุ่มแรก) เวลารันแบบ headless
  --no-validate      ข้ามการตรวจไฟล์ก่อนรัน
  --quiet            ไม่พิมพ์ log ลงหน้าจอ (ยังเขียนไฟล์)
  --no-color         ปิดสี
`;

function parseArgs(argv) {
  const opts = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const key = a.slice(2);
      const next = argv[i + 1];
      if (next === undefined || next.startsWith('--')) opts[key] = true;
      else { opts[key] = next; i++; }
    } else opts._.push(a);
  }
  return opts;
}

function makeLogger(opts) {
  const logger = new Logger({
    level: typeof opts.level === 'string' ? opts.level : 'debug',
    color: !opts['no-color'],
    quiet: !!opts.quiet,
  });
  const file = typeof opts.log === 'string'
    ? opts.log
    : path.join('.mcsim', 'logs', `${new Date().toISOString().replace(/[:.]/g, '-')}.jsonl`);
  logger.attachFile(file);
  return logger;
}

function openPacks(target, logger) {
  const { packs, root, extractedFrom, notes } = loadPacks(target);
  for (const n of notes) logger.debug('loader', n);
  logger.info('loader', `พบ ${packs.length} แพ็กใน ${extractedFrom ?? root}`);
  for (const p of packs) logger.info('loader', `  • ${describePack(p)} (${p.files.length} ไฟล์)`);
  return { packs, root };
}

function runValidation(packs, root, logger) {
  const report = validatePacks(packs, { root });
  printReport(report, logger);
  const verdict = report.errorCount === 0
    ? `ตรวจไฟล์ผ่าน — ${report.warnCount} คำเตือน`
    : `ตรวจไฟล์ไม่ผ่าน — ${report.errorCount} ข้อผิดพลาด, ${report.warnCount} คำเตือน`;
  logger.log(report.errorCount ? 'error' : 'info', 'validate', verdict);
  return report;
}

function summarize(sim, logger) {
  const s = sim.ctx.stats;
  const subs = sim.subscriptionSummary();
  logger.info('สรุป', '─'.repeat(46));
  logger.info('สรุป', `tick ที่รัน        : ${sim.ctx.system.currentTick}`);
  logger.info('สรุป', `สคริปต์โหลดพัง     : ${s.loadErrors}`);
  logger.info('สรุป', `error ใน handler   : ${s.handlerErrors}`);
  logger.info('สรุป', `ข้อความถึงผู้เล่น  : ${s.messages}`);
  logger.info('สรุป', `คำสั่งที่รัน       : ${s.commands}`);
  logger.info('สรุป', `เอนทิตีที่เกิด     : ${s.entitiesSpawned}`);
  logger.info('สรุป', `tick ที่ช้ากว่า 50ms: ${s.slowTicks}`);
  logger.info('สรุป', `error/warn ทั้งหมด : ${logger.counts.error} / ${logger.counts.warn}`);
  if (subs.length) {
    logger.info('สรุป', `event ที่สคริปต์ดักไว้: ${subs.map((x) => `${x.event}×${x.subscribers}`).join(', ')}`);
  } else {
    logger.warn('สรุป', 'สคริปต์ไม่ได้ subscribe event ใดเลย — แอดออนอาจไม่ตอบสนองอะไรในเกม');
  }
  if (s.unsupportedCommands.size) {
    logger.warn('สรุป', `คำสั่งที่ MCSim ไม่จำลอง: ${[...s.unsupportedCommands].join(', ')}`);
  }
  const verdict = s.loadErrors === 0 && s.handlerErrors === 0
    ? '✔ แอดออนรันได้ ไม่มี error จากสคริปต์'
    : '✘ แอดออนมีปัญหา — ดู error ด้านบน';
  logger.log(s.loadErrors || s.handlerErrors ? 'error' : 'info', 'สรุป', verdict);
  logger.info('สรุป', `log เต็ม: ${logger.logFile}`);
  return s.loadErrors === 0 && s.handlerErrors === 0;
}

/* ------------------------------------------------------------- commands */

async function cmdValidate(opts, logger) {
  const target = opts._[0] ?? '.';
  const { packs, root } = openPacks(target, logger);
  const report = runValidation(packs, root, logger);
  if (typeof opts.report === 'string') {
    ensureDir(path.dirname(path.resolve(opts.report)));
    fs.writeFileSync(opts.report, JSON.stringify(report.issues, null, 2), 'utf8');
    logger.info('validate', `เขียนรายงานที่ ${opts.report}`);
  }
  return report.errorCount === 0 ? 0 : 1;
}

async function cmdRun(opts, logger) {
  const target = opts._[0] ?? '.';
  const { packs, root } = openPacks(target, logger);
  if (!opts['no-validate']) runValidation(packs, root, logger);

  const players = String(opts.players ?? 'Steve').split(',').map((n) => ({ name: n.trim() }));
  const sim = new Simulator({ packs, logger, options: { autoRespondForms: opts['auto-forms'] !== undefined } });
  await sim.start({ players });
  const ticks = Number(opts.ticks ?? 100);
  logger.info('sim', `รัน ${ticks} tick (${(ticks / 20).toFixed(1)} วินาทีในเกม)`);
  await sim.runTicks(ticks);
  sim.stop();
  const ok = summarize(sim, logger);
  logger.close();
  return ok ? 0 : 1;
}

async function cmdTest(opts, logger) {
  const target = opts._[0] ?? '.';
  const { packs, root } = openPacks(target, logger);
  const validation = opts['no-validate'] ? null : runValidation(packs, root, logger);

  const scenarioArg = typeof opts.scenario === 'string' ? opts.scenario : 'scenarios';
  let files = [];
  if (isDir(scenarioArg)) {
    files = fs.readdirSync(scenarioArg).filter((f) => f.endsWith('.json')).map((f) => path.join(scenarioArg, f));
  } else if (fs.existsSync(scenarioArg)) {
    files = [scenarioArg];
  }
  if (files.length === 0) {
    logger.error('test', `ไม่พบ scenario ที่ "${scenarioArg}" — สร้างไฟล์ .json ตามตัวอย่างใน scenarios/`);
    return 2;
  }

  const results = [];
  for (const file of files) {
    const scenario = loadScenario(file);
    const sim = new Simulator({
      packs, logger,
      options: { autoRespondForms: scenario.autoRespondForms ?? true },
    });
    await sim.start({ players: scenario.players ?? [{ name: 'Steve' }] });
    const result = await runScenario(sim, scenario, { logger });
    sim.stop();
    results.push({ file, ...result });
  }

  const passed = results.filter((r) => r.passed).length;
  logger.info('test', '─'.repeat(46));
  for (const r of results) {
    logger.log(r.passed ? 'info' : 'error', 'test', `${r.passed ? '✔' : '✘'} ${r.name} (${path.basename(r.file)})`);
    for (const f of r.failures) logger.error('test', `    ${f.where}: ${f.message}`);
  }
  logger.log(passed === results.length ? 'info' : 'error', 'test', `ผ่าน ${passed}/${results.length} scenario`);

  if (typeof opts.report === 'string') {
    ensureDir(path.dirname(path.resolve(opts.report)));
    fs.writeFileSync(opts.report, JSON.stringify({ validation: validation?.issues ?? [], results }, null, 2), 'utf8');
    logger.info('test', `เขียนรายงานที่ ${opts.report}`);
  }
  logger.close();
  return passed === results.length && (!validation || validation.errorCount === 0) ? 0 : 1;
}

async function cmdServe(opts, logger) {
  const target = opts._[0] ?? '.';
  const { packs, root } = openPacks(target, logger);
  if (!opts['no-validate']) runValidation(packs, root, logger);

  const players = String(opts.players ?? 'Steve').split(',').map((n) => ({ name: n.trim() }));
  const sim = new Simulator({ packs, logger, options: {} });
  await sim.start({ players });
  sim.startLoop(Number(opts.tps ?? 20));

  const { address, close } = await startDashboard(sim, { port: Number(opts.port ?? 8123) });
  logger.info('serve', `เปิดเบราว์เซอร์ไปที่ ${address} แล้วกดปุ่มเพื่อทดสอบ (Ctrl+C เพื่อหยุด)`);

  await new Promise((resolve) => {
    const shutdown = () => {
      sim.stop();
      summarize(sim, logger);
      close();
      logger.close();
      resolve();
    };
    process.on('SIGINT', shutdown);
    process.on('SIGTERM', shutdown);
  });
  return 0;
}

/* ----------------------------------------------------------------- entry */

export async function main(argv) {
  const opts = parseArgs(argv);
  const command = opts._.shift();

  if (!command || command === 'help' || opts.help) {
    process.stdout.write(HELP);
    return;
  }

  const logger = makeLogger(opts);
  const handlers = { validate: cmdValidate, run: cmdRun, test: cmdTest, serve: cmdServe };
  const handler = handlers[command];
  if (!handler) {
    logger.error('cli', `ไม่รู้จักคำสั่ง "${command}"`);
    process.stdout.write(HELP);
    process.exitCode = 2;
    return;
  }

  try {
    process.exitCode = (await handler(opts, logger)) ?? 0;
  } catch (err) {
    logger.exception('cli', err, 'ทำงานไม่สำเร็จ');
    logger.close();
    process.exitCode = 2;
  }
}
