/**
 * Scenario runner — scripted "a player did X, then Y" sessions with assertions,
 * so "แอดออนใช้งานได้ไหม" becomes a pass/fail answer instead of a vibe.
 */
import fs from 'node:fs';
import { readJson } from '../util/fsx.js';

const ACTIONS = {
  chat: (sim, s) => sim.chat(s.player, s.message),
  command: (sim, s) => sim.runCommand(s.command, s.player),
  runCommand: (sim, s) => sim.runCommand(s.command, s.player),
  scriptEvent: (sim, s) => sim.scriptEvent(s.id, s.message, s.player),
  useItem: (sim, s) => sim.useItem(s.player, s.item),
  useItemOnBlock: (sim, s) => sim.useItemOnBlock(s.player, s.location, { itemTypeId: s.item, face: s.face }),
  breakBlock: (sim, s) => sim.breakBlock(s.player, s.location),
  placeBlock: (sim, s) => sim.placeBlock(s.player, s.location, s.block),
  hitBlock: (sim, s) => sim.hitBlock(s.player, s.location),
  attack: (sim, s) => sim.attackEntity(s.player, s.target, s.damage ?? 2),
  interactEntity: (sim, s) => sim.interactEntity(s.player, s.target),
  giveItem: (sim, s) => sim.giveItem(s.player, s.item, s.amount ?? 1),
  setHeldItem: (sim, s) => sim.setHeldItem(s.player, s.item, s.amount ?? 1),
  spawnEntity: (sim, s) => sim.spawnEntity(s.entity, s.location, s.dimension),
  move: (sim, s) => sim.move(s.player, s.location),
  sneak: (sim, s) => sim.sneak(s.player, s.value ?? true),
  join: (sim, s) => sim.addPlayer({ name: s.player, gameMode: s.gameMode, location: s.location }),
  leave: (sim, s) => sim.removePlayer(s.player),
  setBlock: (sim, s) => sim.ctx.world.getDimension(s.dimension ?? 'overworld').setBlockType(s.location, s.block),
  answerForm: (sim, s) => {
    const pending = sim.ctx.forms.list();
    const target = s.formId ? Number(s.formId) : pending[0]?.id;
    if (!target) throw new Error('ไม่มีฟอร์มค้างอยู่ให้ตอบ');
    return sim.respondForm(target, { selection: s.selection, formValues: s.formValues, canceled: s.canceled });
  },
  queueFormAnswer: (sim, s) => sim.ctx.forms.queueResponse(s.player, {
    selection: s.selection, formValues: s.formValues, canceled: s.canceled,
  }),
  setGameMode: (sim, s) => sim.getPlayer(s.player)?.setGameMode(s.gameMode),
  setTime: (sim, s) => sim.ctx.world.setTimeOfDay(s.value),
  setWeather: (sim, s) => sim.ctx.world._setWeather(s.value),
  log: (sim, s) => sim.ctx.logger.info('scenario', s.message),
};

export function loadScenario(file) {
  const res = readJson(file);
  if (!res.ok) throw new Error(`อ่าน scenario ไม่ได้ (${file}): ${res.error}`);
  return res.value;
}

export async function runScenario(sim, scenario, { logger = sim.logger } = {}) {
  const failures = [];
  const checks = [];

  logger.info('scenario', `▶ ${scenario.name ?? 'scenario'}${scenario.description ? ` — ${scenario.description}` : ''}`);

  const steps = scenario.steps ?? [];
  for (let i = 0; i < steps.length; i++) {
    const step = steps[i];
    const label = `step ${i + 1}${step.action ? ` (${step.action})` : ''}`;

    if (step.at !== undefined) {
      const target = Number(step.at);
      const delta = target - sim.ctx.system.currentTick;
      if (delta > 0) await sim.runTicks(delta);
    }
    if (step.wait) await sim.runTicks(Number(step.wait));

    if (step.assert || step.expect) {
      const res = checkExpectations(sim, step.assert ?? step.expect, logger, label);
      checks.push(...res.checks);
      failures.push(...res.failures);
      continue;
    }

    if (!step.action) continue;
    const fn = ACTIONS[step.action];
    if (!fn) {
      failures.push({ where: label, message: `ไม่รู้จัก action "${step.action}" (มี: ${Object.keys(ACTIONS).join(', ')})` });
      continue;
    }
    try {
      await fn(sim, step);
      // Give the addon a tick to react unless the scenario says otherwise.
      await sim.runTicks(step.settle ?? 1);
    } catch (err) {
      failures.push({ where: label, message: err.message });
      logger.error('scenario', `${label} ล้มเหลว: ${err.message}`);
    }
  }

  const trailing = scenario.duration ?? 20;
  if (trailing > 0) await sim.runTicks(trailing);

  if (scenario.expect) {
    const res = checkExpectations(sim, scenario.expect, logger, 'expect');
    checks.push(...res.checks);
    failures.push(...res.failures);
  }

  const passed = failures.length === 0;
  logger.log(passed ? 'info' : 'error', 'scenario',
    passed ? `✔ ผ่าน (${checks.length} เงื่อนไข)` : `✘ ไม่ผ่าน ${failures.length} เงื่อนไข`);
  return { passed, failures, checks, name: scenario.name ?? 'scenario' };
}

function checkExpectations(sim, expect, logger, where) {
  const failures = [];
  const checks = [];
  const records = sim.logger.records;
  const allText = records.map((r) => `${r.source} ${r.message}`).join('\n');

  const ok = (desc) => { checks.push({ where, desc, ok: true }); logger.log('info', 'assert', `✔ ${desc}`); };
  const bad = (desc, detail) => {
    checks.push({ where, desc, ok: false });
    failures.push({ where, message: `${desc}${detail ? ` — ${detail}` : ''}` });
    logger.log('error', 'assert', `✘ ${desc}${detail ? ` — ${detail}` : ''}`);
  };

  if (expect.noErrors) {
    const errors = records.filter((r) => r.level === 'error');
    if (errors.length === 0) ok('ไม่มี error ใน log');
    else bad(`ไม่ควรมี error แต่พบ ${errors.length} รายการ`, errors[0].message.slice(0, 160));
  }

  if (expect.noWarnings) {
    const warns = records.filter((r) => r.level === 'warn');
    warns.length === 0 ? ok('ไม่มี warning') : bad(`พบ warning ${warns.length} รายการ`, warns[0].message.slice(0, 160));
  }

  for (const needle of toArray(expect.logContains)) {
    allText.includes(needle) ? ok(`log มีข้อความ "${needle}"`) : bad(`log ต้องมี "${needle}" แต่ไม่พบ`);
  }
  for (const needle of toArray(expect.logNotContains)) {
    !allText.includes(needle) ? ok(`log ไม่มี "${needle}"`) : bad(`log ต้องไม่มี "${needle}" แต่พบ`);
  }
  for (const pattern of toArray(expect.logMatches)) {
    new RegExp(pattern).test(allText) ? ok(`log ตรง regex /${pattern}/`) : bad(`log ต้องตรง /${pattern}/`);
  }

  if (expect.scriptLoaded !== undefined) {
    const failed = sim.ctx.stats.loadErrors > 0;
    (!failed === !!expect.scriptLoaded) ? ok('สคริปต์โหลดสำเร็จ') : bad('สคริปต์โหลดไม่สำเร็จ');
  }

  if (expect.eventsSubscribed) {
    const subs = new Set(sim.subscriptionSummary().map((s) => s.event.split('.').pop()));
    for (const ev of toArray(expect.eventsSubscribed)) {
      subs.has(ev) ? ok(`มี subscriber ของ event "${ev}"`) : bad(`ไม่มีสคริปต์ subscribe event "${ev}"`);
    }
  }

  for (const [objective, expectedScores] of Object.entries(expect.scoreboard ?? {})) {
    const obj = sim.ctx.world.scoreboard.getObjective(objective);
    if (!obj) { bad(`ต้องมี objective "${objective}"`); continue; }
    for (const [participant, value] of Object.entries(expectedScores)) {
      const actual = obj.getScore(participant);
      actual === value ? ok(`${objective}[${participant}] = ${value}`)
        : bad(`${objective}[${participant}] ควรเป็น ${value}`, `ได้ ${actual}`);
    }
  }

  for (const [key, value] of Object.entries(expect.worldDynamicProperties ?? {})) {
    const actual = sim.ctx.world.getDynamicProperty(key);
    deepEqual(actual, value) ? ok(`world dynamic property ${key} = ${JSON.stringify(value)}`)
      : bad(`world dynamic property ${key} ควรเป็น ${JSON.stringify(value)}`, `ได้ ${JSON.stringify(actual)}`);
  }

  for (const [playerName, tags] of Object.entries(expect.playerTags ?? {})) {
    const p = sim.getPlayer(playerName);
    if (!p) { bad(`ต้องมีผู้เล่น "${playerName}"`); continue; }
    for (const tag of toArray(tags)) {
      p.hasTag(tag) ? ok(`${playerName} มี tag "${tag}"`) : bad(`${playerName} ควรมี tag "${tag}"`, `มี: ${p.getTags().join(', ') || 'ไม่มี'}`);
    }
  }

  for (const [playerName, items] of Object.entries(expect.playerInventory ?? {})) {
    const p = sim.getPlayer(playerName);
    if (!p) { bad(`ต้องมีผู้เล่น "${playerName}"`); continue; }
    const container = p.getComponent('minecraft:inventory').container;
    for (const [itemId, amount] of Object.entries(items)) {
      const have = container.countOf(itemId.includes(':') ? itemId : `minecraft:${itemId}`);
      have === amount ? ok(`${playerName} มี ${itemId} x${amount}`)
        : bad(`${playerName} ควรมี ${itemId} x${amount}`, `มี ${have}`);
    }
  }

  for (const b of toArray(expect.blocks)) {
    const dim = sim.ctx.world.getDimension(b.dimension ?? 'overworld');
    const actual = dim.getBlock(b)?.typeId;
    const want = b.block.includes(':') ? b.block : `minecraft:${b.block}`;
    actual === want ? ok(`บล็อกที่ ${b.x},${b.y},${b.z} เป็น ${want}`)
      : bad(`บล็อกที่ ${b.x},${b.y},${b.z} ควรเป็น ${want}`, `ได้ ${actual}`);
  }

  if (expect.entityCount !== undefined) {
    const n = sim.ctx.world._entities.length;
    n === expect.entityCount ? ok(`มีเอนทิตี ${n} ตัว`) : bad(`ควรมีเอนทิตี ${expect.entityCount} ตัว`, `ได้ ${n}`);
  }

  for (const typeId of toArray(expect.entityExists)) {
    const found = sim.ctx.world._entities.some((e) => e.isValid && e.typeId === (typeId.includes(':') ? typeId : `minecraft:${typeId}`));
    found ? ok(`มีเอนทิตี ${typeId} อยู่ในโลก`) : bad(`ควรมีเอนทิตี ${typeId} แต่ไม่พบ`);
  }

  if (expect.maxHandlerErrors !== undefined) {
    const n = sim.ctx.stats.handlerErrors;
    n <= expect.maxHandlerErrors ? ok(`handler error ${n} ≤ ${expect.maxHandlerErrors}`)
      : bad(`handler error มากเกินไป (${n})`);
  }

  return { failures, checks };
}

function toArray(v) {
  if (v === undefined || v === null) return [];
  return Array.isArray(v) ? v : [v];
}

function deepEqual(a, b) {
  return JSON.stringify(a) === JSON.stringify(b);
}

export function writeReport(results, file) {
  fs.writeFileSync(file, JSON.stringify(results, null, 2), 'utf8');
  return file;
}
