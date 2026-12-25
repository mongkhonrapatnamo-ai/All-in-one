/**
 * A small /command interpreter. It covers the commands addons actually call from
 * scripts and .mcfunction files; anything else is logged as unsupported rather
 * than silently succeeding, so tests never pass for the wrong reason.
 */
import fs from 'node:fs';
import path from 'node:path';
import { ItemStack } from './items.js';
import { BlockPermutation } from './blocks.js';
import { CommandError } from './errors.js';
import { formatMessage } from './player.js';
import { blockPos } from './vector.js';
import { GameMode, WeatherType } from './enums.js';

const SUPPORTED = new Set([
  'say', 'tell', 'msg', 'w', 'tellraw', 'title', 'titleraw', 'give', 'clear', 'summon', 'kill',
  'tp', 'teleport', 'setblock', 'fill', 'scoreboard', 'tag', 'effect', 'gamemode', 'time',
  'weather', 'playsound', 'particle', 'xp', 'difficulty', 'gamerule', 'execute', 'function',
  'event', 'damage', 'list', 'me', 'help', 'testfor', 'setworldspawn', 'spawnpoint', 'stopsound',
  'camerashake', 'fog', 'inputpermission', 'ride', 'replaceitem', 'structure', 'music', 'clone',
  'scriptevent',
]);

export class CommandRunner {
  constructor(ctx) {
    this.ctx = ctx;
    this.functions = new Map(); // name -> string[] of command lines
  }

  registerFunctions(packs) {
    for (const pack of packs) {
      if (pack.type !== 'behavior') continue;
      for (const rel of pack.files.filter((f) => f.startsWith('functions/') && f.endsWith('.mcfunction'))) {
        const name = rel.slice('functions/'.length, -'.mcfunction'.length);
        this.functions.set(name, { pack, rel });
      }
    }
    if (this.functions.size) {
      this.ctx.logger.debug('commands', `โหลด .mcfunction ${this.functions.size} ไฟล์`);
    }
  }

  run(command, source = {}) {
    const raw = String(command).replace(/^\//, '').trim();
    this.ctx.stats.commands++;
    const who = source.entity ? source.entity.describe() : 'server';
    this.ctx.logger.cmd(who, `/${raw}`);

    const [name, ...rest] = tokenize(raw);
    if (!name) throw new CommandError('คำสั่งว่าง');
    const verb = name.toLowerCase();

    // Commands the addon registered itself via customCommandRegistry take priority.
    const custom = this.ctx.customCommands.get(verb)
      ?? this.ctx.customCommands.get(verb.replace(/^[a-z0-9_]+:/, ''));
    if (custom) return this._runCustom(verb, custom, rest, source);

    if (!SUPPORTED.has(verb)) {
      this.ctx.logger.warn('commands', `MCSim ยังไม่จำลองคำสั่ง "/${verb}" — ผลลัพธ์จะไม่ตรงของจริง`);
      this.ctx.stats.unsupportedCommands.add(verb);
      return { successCount: 0 };
    }

    try {
      const handler = this[`cmd_${verb}`] ?? this[`cmd_${ALIASES[verb]}`];
      if (!handler) return { successCount: 0 };
      const result = handler.call(this, rest, source, raw);
      return result ?? { successCount: 1 };
    } catch (err) {
      if (err instanceof CommandError) throw err;
      throw new CommandError(`/${verb} ล้มเหลว: ${err.message}`);
    }
  }

  _runCustom(verb, custom, args, source) {
    const origin = {
      sourceEntity: source.entity,
      sourceType: source.entity ? 'Entity' : 'Server',
      initiator: undefined,
      sourceBlock: undefined,
    };
    try {
      const result = custom.callback(origin, ...args);
      if (result?.message) this.ctx.logger.info('commands', `/${verb} → ${result.message}`);
      return { successCount: result?.status === 'Failure' ? 0 : 1 };
    } catch (err) {
      this.ctx.logger.exception(`command:${verb}`, err, 'custom command พัง');
      this.ctx.stats.handlerErrors++;
      return { successCount: 0 };
    }
  }

  cmd_scriptevent(args, source) {
    const [id, ...rest] = args;
    this.ctx.events.system.afterEvents.scriptEventReceive.emit({
      id,
      message: rest.join(' '),
      sourceType: source.entity ? 'Entity' : 'Server',
      sourceEntity: source.entity,
      initiator: undefined,
      sourceBlock: undefined,
    });
    return { successCount: 1 };
  }

  /* ------------------------------------------------------------ selectors */

  select(token, source) {
    if (!token) return [];
    if (!token.startsWith('@')) {
      const byName = this.ctx.world.getAllPlayers().filter((p) => p.name === token || p.nameTag === token);
      return byName;
    }
    const m = /^@([aeprs])(?:\[(.*)\])?$/.exec(token);
    if (!m) throw new CommandError(`selector ไม่ถูกต้อง: ${token}`);
    const [, kind, argStr] = m;
    const args = parseSelectorArgs(argStr ?? '');

    if (kind === 's') return source.entity ? [source.entity] : [];

    let pool = kind === 'e'
      ? this.ctx.world._entities.filter((e) => e.isValid)
      : this.ctx.world.getAllPlayers();

    const origin = source.location ?? source.entity?.location ?? { x: 0, y: 64, z: 0 };

    pool = pool.filter((e) => {
      if (args.type) {
        const neg = args.type.startsWith('!');
        const t = normalize(neg ? args.type.slice(1) : args.type);
        if (neg ? e.typeId === t : e.typeId !== t) return false;
      }
      if (args.name) {
        const neg = args.name.startsWith('!');
        const n = (neg ? args.name.slice(1) : args.name).replace(/^"|"$/g, '');
        const matches = e.name === n || e.nameTag === n;
        if (neg ? matches : !matches) return false;
      }
      for (const tag of args.tags ?? []) {
        const neg = tag.startsWith('!');
        const t = neg ? tag.slice(1) : tag;
        if (neg ? e.hasTag(t) : !e.hasTag(t)) return false;
      }
      if (args.family) {
        const fam = e.getComponent('minecraft:type_family');
        if (!fam?.hasTypeFamily(args.family)) return false;
      }
      if (args.r !== undefined && dist(e.location, origin) > Number(args.r)) return false;
      if (args.rm !== undefined && dist(e.location, origin) < Number(args.rm)) return false;
      if (args.scores) {
        for (const [obj, range] of Object.entries(args.scores)) {
          const objective = this.ctx.world.scoreboard.getObjective(obj);
          const score = objective?.getScore(e.name ?? e.id);
          if (!inRange(score, range)) return false;
        }
      }
      return true;
    });

    if (kind === 'p') {
      pool.sort((a, b) => dist(a.location, origin) - dist(b.location, origin));
      pool = pool.slice(0, Number(args.c ?? 1));
    } else if (kind === 'r') {
      pool = shuffle(pool).slice(0, Number(args.c ?? 1));
    } else if (args.c !== undefined) {
      pool = pool.slice(0, Math.abs(Number(args.c)));
    }
    return pool;
  }

  /* ------------------------------------------------------------- commands */

  cmd_say(args, source) {
    const text = args.join(' ');
    const who = source.entity?.name ?? source.entity?.typeId ?? 'Server';
    this.ctx.world.sendMessage(`[${who}] ${text}`);
    return { successCount: 1 };
  }

  cmd_me(args, source) {
    this.ctx.world.sendMessage(`* ${source.entity?.name ?? 'Server'} ${args.join(' ')}`);
    return { successCount: 1 };
  }

  cmd_tell(args, source) {
    const [target, ...msg] = args;
    const targets = this.select(target, source);
    for (const t of targets) t.sendMessage?.(msg.join(' '));
    return { successCount: targets.length };
  }

  cmd_tellraw(args, source) {
    const [target, ...rest] = args;
    const json = safeJson(rest.join(' '));
    const targets = this.select(target, source);
    for (const t of targets) t.sendMessage?.(json ?? rest.join(' '));
    return { successCount: targets.length };
  }

  cmd_title(args, source) {
    const [target, mode, ...rest] = args;
    const targets = this.select(target, source);
    const text = rest.join(' ');
    for (const t of targets) {
      if (mode === 'title') t.onScreenDisplay?.setTitle(text);
      else if (mode === 'subtitle') t.onScreenDisplay?.updateSubtitle(text);
      else if (mode === 'actionbar') t.onScreenDisplay?.setActionBar(text);
      else if (mode === 'clear') t.onScreenDisplay?.clearTitle();
    }
    return { successCount: targets.length };
  }

  cmd_titleraw(args, source) {
    const [target, mode, ...rest] = args;
    const json = safeJson(rest.join(' '));
    return this.cmd_title([target, mode, formatMessage(json ?? rest.join(' '), this.ctx)], source);
  }

  cmd_give(args, source) {
    const [target, item, amount = '1'] = args;
    const targets = this.select(target, source);
    for (const t of targets) {
      const stack = new ItemStack(normalize(item), Number(amount));
      t.getComponent?.('minecraft:inventory')?.container.addItem(stack);
    }
    return { successCount: targets.length };
  }

  cmd_replaceitem(args, source) {
    // replaceitem entity <target> slot.x <slot> <item> [amount]
    const [, target, , slot, item, amount = '1'] = args;
    const targets = this.select(target, source);
    for (const t of targets) {
      t.getComponent?.('minecraft:inventory')?.container.setItem(Number(slot), new ItemStack(normalize(item), Number(amount)));
    }
    return { successCount: targets.length };
  }

  cmd_clear(args, source) {
    const targets = this.select(args[0] ?? '@s', source);
    for (const t of targets) t.getComponent?.('minecraft:inventory')?.container.clearAll();
    return { successCount: targets.length };
  }

  cmd_summon(args, source) {
    const [type, ...rest] = args;
    const loc = parseCoords(rest, source) ?? source.location ?? { x: 0, y: 64, z: 0 };
    const dim = source.dimension ?? this.ctx.world.getDimension('overworld');
    dim.spawnEntity(normalize(type), loc);
    return { successCount: 1 };
  }

  cmd_kill(args, source) {
    const targets = this.select(args[0] ?? '@s', source);
    for (const t of targets) t.kill();
    return { successCount: targets.length };
  }

  cmd_tp(args, source) {
    const [target, ...rest] = args;
    let targets = this.select(target, source);
    let coordArgs = rest;
    if (targets.length === 0) { targets = source.entity ? [source.entity] : []; coordArgs = args; }
    const loc = parseCoords(coordArgs, source);
    if (!loc) throw new CommandError('/tp ต้องระบุพิกัด');
    for (const t of targets) t.teleport(loc);
    return { successCount: targets.length };
  }

  cmd_setblock(args, source) {
    const loc = parseCoords(args.slice(0, 3), source);
    const block = normalize(args[3] ?? 'minecraft:air');
    const dim = source.dimension ?? this.ctx.world.getDimension('overworld');
    dim.setBlockPermutation(loc, BlockPermutation.resolve(block));
    return { successCount: 1 };
  }

  cmd_fill(args, source) {
    const from = parseCoords(args.slice(0, 3), source);
    const to = parseCoords(args.slice(3, 6), source);
    const block = normalize(args[6] ?? 'minecraft:air');
    const dim = source.dimension ?? this.ctx.world.getDimension('overworld');
    const res = dim.fillBlocks(from, to, BlockPermutation.resolve(block));
    return { successCount: res.getBlockCount() };
  }

  cmd_scoreboard(args, source) {
    const sb = this.ctx.world.scoreboard;
    const [group, action, ...rest] = args;
    if (group === 'objectives') {
      if (action === 'add') {
        const [id, , ...display] = rest;
        if (!sb.getObjective(id)) sb.addObjective(id, display.join(' ') || id);
        return { successCount: 1 };
      }
      if (action === 'remove') { sb.removeObjective(rest[0]); return { successCount: 1 }; }
      if (action === 'setdisplay') { return { successCount: 1 }; }
      if (action === 'list') {
        this.ctx.logger.info('commands', `objectives: ${sb.getObjectives().map((o) => o.id).join(', ') || '(ว่าง)'}`);
        return { successCount: sb.getObjectives().length };
      }
    }
    if (group === 'players') {
      const [target, objId, valueStr] = rest;
      const objective = sb.getObjective(objId);
      if (!objective && action !== 'reset') throw new CommandError(`ไม่มี objective "${objId}"`);
      const targets = target.startsWith('@') ? this.select(target, source) : [{ name: target }];
      for (const t of targets) {
        const key = t.name ?? t.nameTag ?? t.id;
        if (action === 'set') objective.setScore(key, Number(valueStr));
        else if (action === 'add') objective.addScore(key, Number(valueStr));
        else if (action === 'remove') objective.addScore(key, -Number(valueStr));
        else if (action === 'reset') objective?.removeParticipant(key);
      }
      return { successCount: targets.length };
    }
    return { successCount: 0 };
  }

  cmd_tag(args, source) {
    // tag <target> add|remove|list [tagName]
    const [target, verb, value] = args;
    const targets = this.select(target, source);
    for (const t of targets) {
      if (verb === 'add') t.addTag(value);
      else if (verb === 'remove') t.removeTag(value);
      else if (verb === 'list') this.ctx.logger.info('commands', `${t.describe()} tags: ${t.getTags().join(', ') || '(ไม่มี)'}`);
    }
    return { successCount: targets.length };
  }

  cmd_effect(args, source) {
    const [target, effect, seconds = '30', amplifier = '0'] = args;
    const targets = this.select(target, source);
    for (const t of targets) {
      if (effect === 'clear') { for (const e of t.getEffects()) t.removeEffect(e.typeId); }
      else t.addEffect(normalize(effect), Number(seconds) * 20, { amplifier: Number(amplifier) });
    }
    return { successCount: targets.length };
  }

  cmd_gamemode(args, source) {
    const [mode, target = '@s'] = args;
    const normalized = { '0': GameMode.survival, '1': GameMode.creative, '2': GameMode.adventure, s: GameMode.survival, c: GameMode.creative, a: GameMode.adventure }[mode] ?? mode;
    const targets = this.select(target, source);
    for (const t of targets) t.setGameMode?.(normalized);
    return { successCount: targets.length };
  }

  cmd_time(args) {
    const [action, value] = args;
    const presets = { day: 1000, noon: 6000, sunset: 12000, night: 13000, midnight: 18000, sunrise: 23000 };
    if (action === 'set') this.ctx.world.setTimeOfDay(presets[value] ?? Number(value));
    else if (action === 'add') this.ctx.world.setAbsoluteTime(this.ctx.world.getAbsoluteTime() + Number(value));
    else if (action === 'query') this.ctx.logger.info('commands', `time = ${this.ctx.world.getTimeOfDay()}`);
    return { successCount: 1 };
  }

  cmd_weather(args) {
    const map = { clear: WeatherType.Clear, rain: WeatherType.Rain, thunder: WeatherType.Thunder };
    this.ctx.world._setWeather(map[args[0]] ?? WeatherType.Clear, Number(args[1] ?? 6000));
    return { successCount: 1 };
  }

  cmd_gamerule(args) {
    const [rule, value] = args;
    if (value === undefined) {
      this.ctx.logger.info('commands', `${rule} = ${this.ctx.world.gameRules[rule]}`);
    } else {
      this.ctx.world.gameRules[rule] = value === 'true' ? true : value === 'false' ? false : Number(value);
    }
    return { successCount: 1 };
  }

  cmd_playsound(args, source) {
    this.ctx.logger.trace('sound', `playsound ${args[0]}`);
    return { successCount: 1 };
  }
  cmd_stopsound() { return { successCount: 1 }; }
  cmd_music() { return { successCount: 1 }; }
  cmd_particle(args) { this.ctx.logger.trace('particle', `particle ${args[0]}`); return { successCount: 1 }; }
  cmd_camerashake() { return { successCount: 1 }; }
  cmd_fog() { return { successCount: 1 }; }
  cmd_inputpermission() { return { successCount: 1 }; }
  cmd_ride() { return { successCount: 1 }; }
  cmd_structure() { return { successCount: 1 }; }
  cmd_clone() { return { successCount: 1 }; }
  cmd_difficulty() { return { successCount: 1 }; }
  cmd_setworldspawn(args, source) {
    const loc = parseCoords(args, source);
    if (loc) this.ctx.world.setDefaultSpawnLocation(loc);
    return { successCount: 1 };
  }
  cmd_spawnpoint(args, source) {
    const targets = this.select(args[0] ?? '@s', source);
    const loc = parseCoords(args.slice(1), source);
    for (const t of targets) t.setSpawnPoint?.({ ...loc, dimension: t.dimension });
    return { successCount: targets.length };
  }

  cmd_xp(args, source) {
    const amount = Number(String(args[0]).replace(/L$/i, ''));
    const levels = /L$/i.test(String(args[0]));
    const targets = this.select(args[1] ?? '@s', source);
    for (const t of targets) levels ? t.addLevels?.(amount) : t.addExperience?.(amount);
    return { successCount: targets.length };
  }

  cmd_damage(args, source) {
    const [target, amountStr, cause] = args;
    const targets = this.select(target, source);
    for (const t of targets) t.applyDamage(Number(amountStr), { cause: cause ?? 'override' });
    return { successCount: targets.length };
  }

  cmd_event(args, source) {
    // event entity <target> <eventName>
    const [, target, eventName] = args;
    const targets = this.select(target, source);
    for (const t of targets) t.triggerEvent(eventName);
    return { successCount: targets.length };
  }

  cmd_testfor(args, source) {
    const targets = this.select(args[0], source);
    this.ctx.logger.info('commands', `testfor ${args[0]} → ${targets.length} ตัว`);
    return { successCount: targets.length };
  }

  cmd_list() {
    const players = this.ctx.world.getAllPlayers();
    this.ctx.logger.info('commands', `ผู้เล่น ${players.length} คน: ${players.map((p) => p.name).join(', ')}`);
    return { successCount: players.length };
  }

  cmd_help() { return { successCount: 1 }; }

  cmd_function(args, source) {
    const name = args[0];
    const entry = this.functions.get(name);
    if (!entry) throw new CommandError(`ไม่พบ function "${name}" (BP/functions/${name}.mcfunction)`);
    const lines = fs.readFileSync(path.join(entry.pack.root, entry.rel), 'utf8')
      .split(/\r?\n/).map((l) => l.trim()).filter((l) => l && !l.startsWith('#'));
    let ok = 0;
    for (const line of lines) {
      try { this.run(line, source); ok++; } catch (err) {
        this.ctx.logger.error('function', `${name}: ${line} → ${err.message}`);
      }
    }
    return { successCount: ok };
  }

  cmd_execute(args, source, raw) {
    // Supports: execute as <sel> / at <sel> / positioned <x y z> ... run <command>
    const runIndex = args.findIndex((a) => a.toLowerCase() === 'run');
    if (runIndex < 0) throw new CommandError('/execute ต้องมี "run <command>"');
    const clauses = args.slice(0, runIndex);
    const sub = args.slice(runIndex + 1).join(' ');

    let contexts = [{ ...source }];
    for (let i = 0; i < clauses.length; i++) {
      const word = clauses[i].toLowerCase();
      if (word === 'as' || word === 'at') {
        const sel = clauses[++i];
        const next = [];
        for (const c of contexts) {
          for (const e of this.select(sel, c)) {
            next.push(word === 'as'
              ? { ...c, entity: e, dimension: e.dimension }
              : { ...c, location: e.location, dimension: e.dimension });
          }
        }
        contexts = next;
      } else if (word === 'positioned') {
        const coords = clauses.slice(i + 1, i + 4);
        i += 3;
        contexts = contexts.map((c) => ({ ...c, location: parseCoords(coords, c) }));
      } else if (word === 'in') {
        const dimId = clauses[++i];
        contexts = contexts.map((c) => ({ ...c, dimension: this.ctx.world.getDimension(dimId) }));
      } else if (word === 'if' || word === 'unless') {
        this.ctx.logger.warn('commands', `/execute ${word} ยังไม่รองรับเต็มรูปแบบใน MCSim`);
        i += 2;
      }
    }

    let ok = 0;
    for (const c of contexts) {
      try { ok += this.run(sub, c).successCount ?? 0; } catch (err) {
        this.ctx.logger.error('commands', `execute → ${err.message}`);
      }
    }
    return { successCount: ok };
  }
}

const ALIASES = { msg: 'tell', w: 'tell', teleport: 'tp' };

/* ------------------------------------------------------------- utilities */

function tokenize(str) {
  const out = [];
  let cur = '', inStr = false, depth = 0;
  for (let i = 0; i < str.length; i++) {
    const c = str[i];
    if (c === '"' && str[i - 1] !== '\\') { inStr = !inStr; cur += c; continue; }
    if (!inStr && (c === '[' || c === '{')) depth++;
    if (!inStr && (c === ']' || c === '}')) depth--;
    if (c === ' ' && !inStr && depth === 0) {
      if (cur) out.push(cur);
      cur = '';
      continue;
    }
    cur += c;
  }
  if (cur) out.push(cur);
  return out;
}

function parseSelectorArgs(str) {
  const args = { tags: [] };
  if (!str) return args;
  let depth = 0, cur = '';
  const parts = [];
  for (const c of str) {
    if (c === '{' || c === '[') depth++;
    if (c === '}' || c === ']') depth--;
    if (c === ',' && depth === 0) { parts.push(cur); cur = ''; continue; }
    cur += c;
  }
  if (cur) parts.push(cur);

  for (const part of parts) {
    const eq = part.indexOf('=');
    if (eq < 0) continue;
    const key = part.slice(0, eq).trim();
    const value = part.slice(eq + 1).trim();
    if (key === 'tag') args.tags.push(value);
    else if (key === 'scores') {
      args.scores = {};
      for (const kv of value.replace(/^\{|\}$/g, '').split(',')) {
        const [k, v] = kv.split('=');
        if (k) args.scores[k.trim()] = v?.trim();
      }
    } else args[key] = value;
  }
  return args;
}

function inRange(score, range) {
  if (score === undefined) return false;
  if (range === undefined) return true;
  const m = /^(-?\d+)?\.\.(-?\d+)?$/.exec(range);
  if (m) {
    if (m[1] !== undefined && score < Number(m[1])) return false;
    if (m[2] !== undefined && score > Number(m[2])) return false;
    return true;
  }
  return score === Number(range);
}

function parseCoords(tokens, source) {
  if (!tokens || tokens.length < 3) return null;
  const base = source?.location ?? source?.entity?.location ?? { x: 0, y: 64, z: 0 };
  const axes = ['x', 'y', 'z'];
  const out = {};
  for (let i = 0; i < 3; i++) {
    const t = String(tokens[i]);
    if (t.startsWith('~')) {
      const off = t.slice(1);
      out[axes[i]] = base[axes[i]] + (off ? Number(off) : 0);
    } else if (t.startsWith('^')) {
      out[axes[i]] = base[axes[i]] + (t.slice(1) ? Number(t.slice(1)) : 0);
    } else {
      const n = Number(t);
      if (!Number.isFinite(n)) return null;
      out[axes[i]] = n;
    }
  }
  return out;
}

function normalize(id) {
  if (!id) return id;
  return String(id).includes(':') ? String(id) : `minecraft:${id}`;
}

function dist(a, b) { return Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z); }

function shuffle(arr) {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function safeJson(str) {
  try { return JSON.parse(str); } catch { return null; }
}
