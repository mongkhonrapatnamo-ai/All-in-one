// Voice Zones (Bedrock-Discord): tells the Discord bot which zone every player is in, and gives admins two items:
//   ไม้สร้างโซน (vz:zone_wand)  tap two corners (floor + ceiling, or two floor corners and the ceiling is found),
//                               or find the room you stand in, then name the zone. Zones are locked to their heights.
//   ตั้งค่าโซน (vz:zone_tool)   zone list with Discord link status, teleport, link (a code from Discord or the channel
//                               list), height (Y), rename, delete, borders on/off
// The bot runs bedrock_server.exe and reads console lines that start with [VZ]. It answers with
// "scriptevent vz:tell {...}" (a chat line for one player) and "scriptevent vz:links {...}" (link status and channels).
// That only works on the server start.bat runs: in any other world nobody is reading the console.
import * as mc from '@minecraft/server';
import * as ui from '@minecraft/server-ui';
import {
  makeZone, readHeights, heightGap, pickZone, findZone, contains, distanceToZone, floodRoom, outlinePoints, zoneCorners, zoneColor,
  asciiJson, chunkByJson,
} from './zones.js';

const { world, system } = mc;

const WAND = 'vz:zone_wand';
const TOOL = 'vz:zone_tool';
const PARTICLE = 'vz:border';
const ZONES_KEY = 'vz:zones';
const CHECK_EVERY = 4; // ticks: 5 times a second (zone changes reach the bot quickly)
const SYNC_EVERY = 600; // ticks: every 30 seconds send the whole player list, in case the bot missed something
const DRAW_EVERY = 10; // ticks between border redraws; each particle lives a little longer, so lines look solid
const DRAW_RADIUS = 32;
const DRAW_HEIGHT = 16; // room zones further above or below than this (other floors) aren't drawn
const PARTICLE_BUDGET = 600; // per player per redraw
const LINE_MAX = 1500; // longest [VZ] line; longer data is split over several lines
const ROOM_SCAN = 16; // how far up to look for the ceiling when both corners are on one floor
const REPLY_WAIT = 120; // ticks to wait for the bot before telling the player it isn't answering

const HOW_TO_JOIN =
  '§7addon ต้องทำงานใน "เซิร์ฟ" ที่บอทดูแล (เซิร์ฟที่ start.bat เปิดในคอม หรือเซิร์ฟบน MC4) — ถ้า import addon (.mcaddon) เข้าโลกของตัวเอง จะใช้กับ Discord ไม่ได้\n' +
  '§7อยู่ในเซิร์ฟนั้นแล้ว: แอดมินต้องเปิด start.bat ค้างไว้ที่คอม (บอทอยู่ในนั้น) · IP ของเซิร์ฟดูได้ในหน้าควบคุม หรือพิมพ์ /join ใน Discord';
const NO_BOT = '§cยังไม่ได้เชื่อมกับบอท Discord\n' + HOW_TO_JOIN;
const HEIGHT_MODES = ['ล็อกแกน Y ตามที่ตั้ง (ห้อง ชั้นในตึก)', 'สูงตลอด ไม่ล็อกแกน Y (ลาน เมือง ป่า)'];

// Blocks a room search passes through besides air: things on floors and walls. Walls, doors, glass and fences stop it.
const OPEN_BLOCKS = /carpet|torch|lantern|button|pressure_plate|rail|sign|banner|flower|sapling|short_grass|tall_grass|fern|vine|ladder|snow_layer|redstone_wire|lever|tripwire|candle|skull|_head$|frame|lichen|cobweb|dead_bush|petals|leaf_litter|^minecraft:(grass|light_block|structure_void)$/;

// [name, x1, z1, x2, z2] relative to the admin who runs /vz:demo. East is +x.
const DEMO_ZONES = [
  ['ลานกลาง', -12, -12, 12, 12],
  ['ตลาด', 30, -15, 60, 15],
  ['ป่า', -60, -15, -30, 15],
];

let zones = null; // read on the first tick: world storage can't be read during early execution
const lastZone = new Map(); // player name -> zone name, '' when outside every zone
const picks = new Map(); // player id -> { a, b } corners picked with the wand or /vz:pos1 /vz:pos2
const showing = new Set(); // player ids with the border display switched on
const lastTap = new Map(); // player id -> tick of the last wand/tool tap on a block
const menuOpen = new Set(); // player ids with one of our menus open (or waiting to open)
const colors = new Map(); // particle colour per zone
const waiting = new Map(); // player name -> tick they started waiting for an answer from the bot
let links = { online: false, id: 0, zones: new Map(), lobby: '', guilds: [] }; // from the bot
let incoming = null; // links being received
let seq = 0;
let lastNeed = -1000;

// ---- talking to the bot ----

function emit(data) {
  data.n = ++seq; // keeps every line unique
  console.warn('[VZ]' + asciiJson(data));
}

const compact = (zone) => {
  const out = { name: zone.name, dim: zone.dim, x1: zone.x1, z1: zone.z1, x2: zone.x2, z2: zone.z2 };
  if (zone.y1 !== undefined) Object.assign(out, { y1: zone.y1, y2: zone.y2 });
  if (zone.tp) out.tp = zone.tp;
  if (zone.by) out.by = zone.by;
  return out;
};

function emitZones() {
  const parts = chunkByJson(zones.map(compact), LINE_MAX);
  parts.forEach((list, i) => emit({ t: 'zones', part: i + 1, of: parts.length, list }));
}

function zoneEvent(kind, zone, by, from) {
  emit({ t: 'zev', kind, name: zone.name, by, from, zone: compact(zone) });
}

// Asks the bot for the channel lists again (at most every 5 seconds).
function need() {
  if (system.currentTick - lastNeed < 100) return;
  lastNeed = system.currentTick;
  emit({ t: 'need' });
}

// Tells the player when the bot doesn't answer: usually this world isn't the server start.bat runs.
function expectReply(player) {
  const name = player.name;
  const since = system.currentTick;
  waiting.set(name, since);
  system.runTimeout(() => {
    if (waiting.get(name) !== since) return;
    waiting.delete(name);
    world.getAllPlayers().find((p) => p.name === name)?.sendMessage('§cบอทไม่ตอบ\n' + HOW_TO_JOIN);
  }, REPLY_WAIT);
}

function ready() {
  if (zones) return;
  try {
    const raw = world.getDynamicProperty(ZONES_KEY);
    zones = typeof raw === 'string' ? JSON.parse(raw) : [];
  } catch (e) {
    console.warn('[Voice Zones] zone data could not be read, starting with no zones: ' + e);
  }
  if (!Array.isArray(zones)) zones = [];
  emit({ t: 'hello', v: 3 });
  emitZones();
}

function saveZones() {
  world.setDynamicProperty(ZONES_KEY, JSON.stringify(zones));
  emitZones();
}

function putZone(zone) {
  const old = findZone(zones, zone.name);
  if (old) zones.splice(zones.indexOf(old), 1, zone);
  else zones.push(zone);
  return old;
}

function receiveLinks(d) {
  if (d.k === 'begin') incoming = { online: true, id: d.id ?? 0, zones: new Map(), lobby: '', guilds: [] };
  else if (!incoming) return;
  else if (d.k === 'zone') for (const [name, label] of d.z ?? []) incoming.zones.set(name, label);
  else if (d.k === 'guild') {
    let guild = incoming.guilds.find((g) => g.id === d.id);
    if (!guild) incoming.guilds.push((guild = { id: d.id, name: d.name, channels: [] }));
    guild.channels.push(...(d.ch ?? []));
  } else if (d.k === 'end') {
    incoming.lobby = d.lobby ?? '';
    links = incoming;
    incoming = null;
    // receipt, so the bot knows the lists arrived (it sends again otherwise)
    emit({ t: 'got', id: links.id, zones: links.zones.size, channels: links.guilds.reduce((n, g) => n + g.channels.length, 0) });
  }
}

// ---- text for players ----

const xyz = (p) => `${p.x} ${p.y} ${p.z}`;
const dimName = (dim) => ({ 'minecraft:overworld': 'โลกปกติ', 'minecraft:nether': 'เนเธอร์', 'minecraft:the_end': 'ดิเอนด์' })[dim] ?? dim;
const heightText = (zone) => (zone.y1 !== undefined ? `Y ${zone.y1} ถึง ${zone.y2}` : 'สูงตลอด');

function describe(zone) {
  const dim = zone.dim !== 'minecraft:overworld' ? ', ' + dimName(zone.dim) : '';
  return `(X ${zone.x1} ถึง ${zone.x2}, Z ${zone.z1} ถึง ${zone.z2}, ${heightText(zone)}${dim})`;
}

const linkLabel = (name) => links.zones.get(name) ?? '';
const linkText = (name) => (linkLabel(name) ? `§a[ผูก: ${linkLabel(name)}]§r` : links.online ? '§c[ยังไม่ผูกห้อง]§r' : '§7[ยังไม่ได้ข้อมูลจากบอท]§r');

function reply(player, text) {
  if (player) player.sendMessage(text);
  else console.warn('[Voice Zones] ' + text.replace(/§./g, ''));
}

// ---- admin items ----

const isAdmin = (player) => player.playerPermissionLevel === mc.PlayerPermissionLevel.Operator;

function guard(player) {
  if (isAdmin(player)) return true;
  player.sendMessage('§cไอเท็มนี้ใช้ได้เฉพาะแอดมิน (op)');
  return false;
}

function heldItem(player) {
  try {
    return player.getComponent('minecraft:inventory')?.container?.getItem(player.selectedSlotIndex)?.typeId;
  } catch {
    return undefined;
  }
}

function giveTools(player) {
  const inventory = player.getComponent('minecraft:inventory')?.container;
  for (const id of [WAND, TOOL]) {
    const left = inventory ? inventory.addItem(new mc.ItemStack(id, 1)) : new mc.ItemStack(id, 1);
    if (left) player.dimension.spawnItem(left, player.location);
  }
  player.sendMessage(
    '§aได้รับ §fไม้สร้างโซน§a กับ §fตั้งค่าโซน§a แล้ว\n' +
      '§7ไม้สร้างโซน: แตะพื้นมุมหนึ่ง แล้วแตะพื้น (หรือใต้เพดาน) มุมตรงข้าม จากนั้นแตะกลางอากาศเพื่อตั้งชื่อ — โซนล็อกแกน Y ตามที่แตะ\n' +
      '§7ตั้งค่าโซน: แตะเพื่อเปิดเมนู (ผูกห้องเสียง วาร์ป ความสูง เปลี่ยนชื่อ ลบ)',
  );
}

const sleepTicks = (ticks) => new Promise((resolve) => system.runTimeout(resolve, ticks));

// One of our menus at a time per player: a second one asked for meanwhile is dropped, so menus never pile up.
// Forms can't open while the player has another screen open (chat, inventory), so keep trying for a while.
async function show(player, form) {
  const id = player.id;
  if (menuOpen.has(id)) return { canceled: true };
  menuOpen.add(id);
  try {
    for (let i = 0; i < 40; i++) {
      if (!player.isValid) return { canceled: true };
      const response = await form.show(player);
      if (response.cancelationReason !== ui.FormCancelationReason.UserBusy) return response;
      if (i === 0) player.sendMessage('§7ปิดหน้าแชทหรือหน้าต่างอื่นก่อน เมนูจะเปิดเอง');
      await sleepTicks(10);
    }
    return { canceled: true };
  } finally {
    menuOpen.delete(id);
  }
}

async function confirm(player, title, body, yes, no) {
  const response = await show(player, new ui.ActionFormData().title(title).body(body).button(yes).button(no));
  return !response.canceled && response.selection === 0;
}

async function choose(player, title, body, buttons) {
  const form = new ui.ActionFormData().title(title).body(body);
  for (const [text] of buttons) form.button(text);
  const response = await show(player, form);
  if (!response.canceled) await buttons[response.selection]?.[1]();
}

const cleanName = (name) => String(name ?? '').replace(/§./g, '').trim();

function nameProblem(name) {
  if (!name) return '§cต้องตั้งชื่อโซน';
  if (name.length > 90) return '§cชื่อโซนต้องยาวไม่เกิน 90 ตัวอักษร';
  return null;
}

// ---- heights ----

function isOpenAt(dimension, pos) {
  try {
    const block = dimension.getBlock(pos);
    if (!block) return undefined; // chunk not loaded
    return block.isAir || OPEN_BLOCKS.test(block.typeId);
  } catch {
    return false; // above or below the world
  }
}

// The highest open layer above floor level y before a ceiling, sampled in the middle and near the corners of the
// area (one piece of furniture or a wall doesn't decide it). null when there is no ceiling within ROOM_SCAN blocks.
function roomTop(dimension, area, y) {
  const inner = (a, b) => (b - a >= 2 ? [a + 1, b - 1] : [a, b]);
  const [x1, x2] = inner(area.x1, area.x2);
  const [z1, z2] = inner(area.z1, area.z2);
  const spots = [[Math.floor((x1 + x2) / 2), Math.floor((z1 + z2) / 2)], [x1, z1], [x2, z1], [x1, z2], [x2, z2]];
  const tops = [];
  for (const [x, z] of spots) {
    for (let up = 1; up <= ROOM_SCAN; up++) {
      const open = isOpenAt(dimension, { x, y: y + up, z });
      if (open === undefined) break;
      if (!open) {
        if (up > 1) tops.push(y + up - 1);
        break;
      }
    }
  }
  if (!tops.length) return null;
  tops.sort((a, b) => a - b);
  return tops[Math.floor(tops.length / 2)];
}

// Heights for a wand selection: the picked range, or — when both corners are on one floor — from that floor up to
// the ceiling found above it (4 blocks when there is no ceiling, e.g. outdoors).
function pickHeights(pick) {
  const y1 = Math.min(pick.a.y, pick.b.y);
  const y2 = Math.max(pick.a.y, pick.b.y);
  if (y2 - y1 > 1) return { y1, y2 };
  const area = { x1: Math.min(pick.a.x, pick.b.x), x2: Math.max(pick.a.x, pick.b.x), z1: Math.min(pick.a.z, pick.b.z), z2: Math.max(pick.a.z, pick.b.z) };
  let top = null;
  try {
    top = roomTop(world.getDimension(pick.a.dim), area, y1);
  } catch {
    // unknown dimension
  }
  return { y1, y2: top ?? y1 + 3 };
}

// Suggested heights for a zone that covers every height: the floor the admin stands on (or the zone's middle) up to
// the ceiling above it.
function heightsAround(player, zone) {
  const inside = player.dimension.id === zone.dim && contains(zone, zone.dim, player.location);
  const x = Math.floor(inside ? player.location.x : (zone.x1 + zone.x2) / 2);
  const z = Math.floor(inside ? player.location.z : (zone.z1 + zone.z2) / 2);
  const y1 = Math.floor(player.location.y);
  let top = null;
  try {
    top = roomTop(world.getDimension(zone.dim), { x1: x - 1, x2: x + 1, z1: z - 1, z2: z + 1 }, y1);
  } catch {
    // unknown dimension
  }
  return { y1, y2: top ?? y1 + 3 };
}

// The name/height form for making or reshaping a zone. Returns { name, full, y1, y2 } or null.
async function askShape(player, { title, name, heights, full = false, submit }) {
  const form = new ui.ModalFormData().title(title);
  if (name !== undefined) form.textField('ชื่อโซน', 'เช่น ห้องนอน, ร้านเหล้า, ตลาด', { defaultValue: name });
  form
    .dropdown('แกน Y (ความสูงของโซน)', HEIGHT_MODES, { defaultValueIndex: full ? 1 : 0 })
    .textField('Y ล่างสุด = ระดับเท้าตอนยืนบนพื้น', String(heights.y1), { defaultValue: String(heights.y1) })
    .textField('Y บนสุด = ช่องว่างชั้นบนสุดใต้เพดาน', String(heights.y2), { defaultValue: String(heights.y2) })
    .submitButton(submit);
  const response = await show(player, form);
  if (response.canceled) return null;
  const values = [...response.formValues];
  const shape = { name: name !== undefined ? cleanName(values.shift()) : undefined };
  const [mode, low, high] = values;
  shape.full = mode === 1;
  if (!shape.full) {
    const h = readHeights(low, high);
    if (h.error) {
      player.sendMessage('§c' + h.error);
      return null;
    }
    Object.assign(shape, h);
  }
  return shape;
}

// The zone over the picked corners on x/z, with the heights from the form (or every height).
function shapeZone(name, pick, shape) {
  if (shape.full) return makeZone(name, pick.a.dim, pick.a, pick.b);
  return makeZone(name, pick.a.dim, { ...pick.a, y: shape.y1 }, { ...pick.b, y: shape.y2 }, true, 2);
}

// A spot inside a room zone where a player fits (two open blocks over a solid one), searched outward from the middle.
function standSpot(dimension, zone, cx, cz) {
  const top = Math.min(zone.y2, zone.y1 + 8);
  for (let r = 0; r <= 4; r++) {
    for (let dx = -r; dx <= r; dx++) {
      for (let dz = -r; dz <= r; dz++) {
        if (Math.max(Math.abs(dx), Math.abs(dz)) !== r) continue;
        const x = cx + dx;
        const z = cz + dz;
        if (x < zone.x1 || x > zone.x2 || z < zone.z1 || z > zone.z2) continue;
        for (let y = zone.y1; y < top; y++) {
          if (isOpenAt(dimension, { x, y, z }) && isOpenAt(dimension, { x, y: y + 1, z }) && isOpenAt(dimension, { x, y: y - 1, z }) === false) return [x + 0.5, y, z + 0.5];
        }
      }
    }
  }
  return null;
}

// Where "teleport" puts you: where the zone was made if that is inside it, else a free spot in the middle.
function spotFor(zone, player) {
  const { x, y, z } = player.location;
  if (player.dimension.id === zone.dim && contains(zone, zone.dim, player.location)) return [Math.floor(x) + 0.5, Math.floor(y), Math.floor(z) + 0.5];
  const cx = Math.floor((zone.x1 + zone.x2) / 2);
  const cz = Math.floor((zone.z1 + zone.z2) / 2);
  try {
    const dimension = world.getDimension(zone.dim);
    if (zone.y1 !== undefined) return standSpot(dimension, zone, cx, cz) ?? [cx + 0.5, zone.y1, cz + 0.5];
    const top = dimension.getTopmostBlock({ x: cx, z: cz });
    if (top) return [cx + 0.5, top.location.y + 1, cz + 0.5];
  } catch {
    // not loaded
  }
  return [cx + 0.5, zone.y1 ?? Math.floor(y), cz + 0.5];
}

// Keeps the teleport spot inside the zone after its shape changed.
function fixWarp(zone, player) {
  const tp = zone.tp;
  if (tp && contains(zone, zone.dim, { x: tp[0], y: tp[1], z: tp[2] })) return;
  zone.tp = spotFor(zone, player);
}

// ---- making zones ----

async function saveNewZone(player, zone) {
  const problem = nameProblem(zone.name);
  if (problem) {
    player.sendMessage(problem);
    return false;
  }
  const old = findZone(zones, zone.name);
  if (old && !(await confirm(player, 'มีโซนชื่อนี้แล้ว', `โซน "${old.name}" มีอยู่แล้ว ${describe(old)}\nแทนที่ด้วยพื้นที่ใหม่ไหม`, 'แทนที่', 'ยกเลิก'))) return false;
  zone.tp = spotFor(zone, player);
  zone.by = player.name;
  putZone(zone);
  saveZones();
  zoneEvent(old ? 'edit' : 'new', zone, player.name);
  showing.add(player.id);
  player.sendMessage(
    `§a${old ? 'แก้' : 'สร้าง'}โซน §f${zone.name}§a แล้ว ${describe(zone)}\n` +
      '§7เปิดแสดงขอบให้แล้ว · ผูกห้องเสียงได้ที่ห้องคำสั่งใน Discord (บอทส่งโซนนี้ไปให้เลือกแล้ว) หรือในเกม: ตั้งค่าโซน → เลือกโซน → ใส่รหัสจาก Discord',
  );
  return true;
}

// The wand: each tap on a block sets the next corner. Tapping the top of a block picks the space above it, tapping
// the underside picks the space below, so a floor tap and a ceiling tap give exactly the room's heights.
function wandTap(player, block, face) {
  const y = face === mc.Direction.Up ? block.y + 1 : face === mc.Direction.Down ? block.y - 1 : block.y;
  const corner = { x: block.x, y, z: block.z, dim: player.dimension.id };
  const pick = picks.get(player.id);
  if (!pick?.a || pick.b || pick.a.dim !== corner.dim) {
    picks.set(player.id, { a: corner });
    player.sendMessage(`§aจุดที่ 1: ${xyz(corner)} §7— แตะอีกมุม (พื้น หรือใต้เพดาน) เพื่อเลือกจุดที่ 2`);
    return;
  }
  picks.set(player.id, { a: pick.a, b: corner });
  const w = Math.abs(pick.a.x - corner.x) + 1;
  const d = Math.abs(pick.a.z - corner.z) + 1;
  player.sendMessage(`§aจุดที่ 2: ${xyz(corner)} §7— พื้นที่ ${w}x${d} · Y ${Math.min(pick.a.y, y)} ถึง ${Math.max(pick.a.y, y)} · แตะกลางอากาศ หรือย่อตัวแล้วแตะบล็อก เพื่อสร้างโซน`);
}

async function wandMenu(player) {
  const pick = picks.get(player.id);
  const both = pick?.a && pick?.b;
  const body = both
    ? `พื้นที่ที่เลือก: ${xyz(pick.a)} ถึง ${xyz(pick.b)}\nโซนจะล็อกแกน Y ตามนี้ (แก้ตัวเลขได้ตอนตั้งชื่อ)`
    : pick?.a
      ? `จุดที่ 1: ${xyz(pick.a)}\nแตะบล็อกอีกมุมเพื่อเลือกจุดที่ 2`
      : 'แตะพื้นที่มุมหนึ่ง แล้วแตะพื้น (หรือใต้เพดาน) อีกมุม เพื่อเลือกพื้นที่\nหรือให้หาห้องที่ยืนอยู่ให้อัตโนมัติ';
  const buttons = [];
  if (both) buttons.push(['§2สร้างโซนจากพื้นที่ที่เลือก', () => createFromPick(player, pick)]);
  buttons.push(['สร้างจากห้องที่ยืนอยู่\n§8หาผนัง พื้น เพดานให้เอง', () => createRoom(player)]);
  if (both && zones.length) buttons.push(['แก้ขอบเขตโซนเดิมให้เท่าพื้นที่ที่เลือก', () => reshape(player, pick)]);
  if (pick?.a) buttons.push(['§cล้างจุดที่เลือก', () => { picks.delete(player.id); player.sendMessage('§7ล้างจุดที่เลือกแล้ว'); }]);
  await choose(player, 'ไม้สร้างโซน', body, buttons);
}

async function createFromPick(player, pick) {
  const shape = await askShape(player, { title: 'สร้างโซน', name: '', heights: pickHeights(pick), submit: 'สร้างโซน' });
  if (!shape) return;
  if (await saveNewZone(player, shapeZone(shape.name, pick, shape))) picks.delete(player.id);
}

async function createRoom(player) {
  const response = await show(player, new ui.ModalFormData().title('สร้างโซนจากห้อง').textField('ชื่อห้อง', 'เช่น ห้องนอน, ร้านเหล้า').submitButton('หาขอบห้อง'));
  if (response.canceled) return;
  const name = cleanName(response.formValues[0]);
  const problem = nameProblem(name);
  if (problem) return player.sendMessage(problem);
  findRoom(player, (zone) => saveNewZone(player, zone), name);
}

async function reshape(player, pick) {
  let target = null;
  await choose(player, 'แก้ขอบเขตโซน', `ใช้พื้นที่ ${xyz(pick.a)} ถึง ${xyz(pick.b)} กับโซนไหน`, zones.map((zone) => [zone.name, () => { target = zone; }]));
  if (!target) return;
  const shape = await askShape(player, { title: `ขอบเขตใหม่ของ ${target.name}`, heights: pickHeights(pick), submit: 'บันทึก' });
  if (!shape) return;
  const next = { ...shapeZone(target.name, pick, shape), tp: target.tp, by: target.by };
  fixWarp(next, player);
  putZone(next);
  saveZones();
  zoneEvent('edit', next, player.name);
  picks.delete(player.id);
  showing.add(player.id);
  player.sendMessage(`§aแก้ขอบเขตโซน §f${target.name}§a แล้ว ${describe(next)}`);
}

async function editHeight(player, zone) {
  const full = zone.y1 === undefined;
  const heights = full ? heightsAround(player, zone) : { y1: zone.y1, y2: zone.y2 };
  const shape = await askShape(player, { title: `แกน Y ของโซน ${zone.name}`, heights, full, submit: 'บันทึก' });
  if (!shape) return;
  const stored = current(player, zone);
  if (!stored) return;
  const next = { ...stored };
  delete next.y1;
  delete next.y2;
  if (!shape.full) Object.assign(next, { y1: shape.y1, y2: shape.y2 });
  fixWarp(next, player);
  putZone(next);
  saveZones();
  zoneEvent('edit', next, player.name);
  showing.add(player.id);
  player.sendMessage(`§aตั้งแกน Y ของโซน §f${zone.name}§a แล้ว: ${heightText(next)} §7(เปิดแสดงขอบให้ดูแล้ว)`);
}

// ---- the zone tool ----

async function openTool(player) {
  if (!links.online) need();
  const here = lastZone.get(player.name) || '';
  const unlinked = zones.filter((zone) => !linkLabel(zone.name));
  const channels = links.guilds.reduce((n, g) => n + g.channels.length, 0);
  const body = [
    `ตอนนี้อยู่: ${here ? `§b${here}§r ${linkText(here)}` : '§7นอกโซน§r'}`,
    links.online
      ? `Discord: §aเชื่อมกับบอทแล้ว§r (ห้องเสียง ${channels} ห้อง)`
      : '§cDiscord: ยังไม่ได้เชื่อมกับบอท§r\n§7ถ้านี่เป็นโลกที่ import addon เข้าเกมเอง จะใช้กับ Discord ไม่ได้ ต้องเข้าเซิร์ฟที่บอทดูแล (เซิร์ฟที่ start.bat เปิด หรือเซิร์ฟบน MC4) · ถ้าอยู่ในเซิร์ฟนั้นแล้ว แอดมินต้องเปิด start.bat ค้างไว้ที่คอม§r',
    `โซนทั้งหมด ${zones.length} · ยังไม่ผูกห้อง ${links.online ? unlinked.length : '?'}`,
    '§7ผูกห้อง: เลือกโซน → ใส่รหัสจาก Discord (ห้องคำสั่ง → เมนูเลือกห้องเสียง)§r',
  ].join('\n');
  const buttons = [
    [showing.has(player.id) ? 'แสดงขอบโซน: §2เปิด§r\n§8แตะเพื่อปิด' : 'แสดงขอบโซน: §4ปิด§r\n§8แตะเพื่อเปิด', () => toggleShow(player)],
    [`รายชื่อโซนทั้งหมด (${zones.length})`, () => zoneList(player, zones, 'โซนทั้งหมด')],
    [`โซนที่ยังไม่ผูกห้อง (${links.online ? unlinked.length : '?'})`, () => zoneList(player, unlinked, 'โซนที่ยังไม่ผูกห้อง')],
  ];
  if (here) buttons.push([`โซนตรงที่ยืน: ${here}`, () => zoneDetail(player, findZone(zones, here))]);
  buttons.push([`ห้องเสียงใน Discord (${links.online ? channels : '?'})`, () => channelList(player)]);
  await choose(player, 'ตั้งค่าโซน', body, buttons);
}

function toggleShow(player) {
  if (showing.delete(player.id)) player.sendMessage('§7ปิดแสดงขอบโซนแล้ว');
  else {
    showing.add(player.id);
    player.sendMessage('§aเปิดแสดงขอบโซนแล้ว (เห็นคนเดียว) โซนในระยะ 32 บล็อกจะมีเส้นสีของแต่ละโซน ที่พื้นและเพดานของโซน');
  }
}

async function zoneList(player, list, title) {
  if (!list.length) return player.sendMessage(`§7${title}: ไม่มี`);
  await choose(
    player,
    title,
    `${list.length} โซน · สีเขียว = ผูกห้องเสียงแล้ว, สีแดง = ยังไม่ผูก`,
    list.map((zone) => [
      `${linkLabel(zone.name) ? '§2' : '§4'}${zone.name}§r\n§8${linkLabel(zone.name) ? 'ผูก: ' + linkLabel(zone.name) : 'ยังไม่ผูกห้อง'} · ${heightText(zone)}`,
      () => zoneDetail(player, zone),
    ]),
  );
}

async function zoneDetail(player, zone) {
  if (!zone) return;
  const inside = [...lastZone].filter(([, z]) => z === zone.name).map(([name]) => name);
  const body = [
    `ชื่อ: §f${zone.name}§r`,
    `Discord: ${linkText(zone.name)}`,
    `พิกัด: X ${zone.x1} ถึง ${zone.x2}, Z ${zone.z1} ถึง ${zone.z2} (${zone.x2 - zone.x1 + 1}x${zone.z2 - zone.z1 + 1} บล็อก)`,
    `แกน Y: ${zone.y1 !== undefined ? `ล็อก ${zone.y1} ถึง ${zone.y2} (สูง ${zone.y2 - zone.y1 + 1})` : 'สูงตลอด ไม่ล็อก'} · ${dimName(zone.dim)}`,
    zone.by ? `สร้างโดย: ${zone.by}` : '',
    `คนที่อยู่ในโซนนี้: ${inside.length ? inside.join(', ') : '-'}`,
  ].filter(Boolean).join('\n');
  const buttons = [
    ['วาร์ปไปที่โซนนี้', () => warp(player, zone)],
    ['ผูกห้องเสียง: ใส่รหัสจาก Discord\n§8ห้องคำสั่ง → เลือกห้องเสียง → ได้รหัส', () => enterCode(player, zone)],
  ];
  if (links.online && links.guilds.some((g) => g.channels.length)) buttons.push(['ผูกห้องเสียง: เลือกจากรายชื่อห้อง', () => linkFromGame(player, zone)]);
  buttons.push(
    ['แกน Y (ความสูงของโซน)', () => editHeight(player, zone)],
    [showing.has(player.id) ? 'ปิดแสดงขอบโซน' : 'เปิดแสดงขอบโซน', () => toggleShow(player)],
    ['เปลี่ยนชื่อ', () => renameZone(player, zone)],
    ['§cลบโซน', () => deleteZone(player, zone)],
  );
  await choose(player, zone.name, body, buttons);
}

function warp(player, zone) {
  const spot = zone.tp ?? spotFor(zone, player);
  player.teleport({ x: spot[0], y: spot[1], z: spot[2] }, { dimension: world.getDimension(zone.dim) });
  showing.add(player.id);
  player.sendMessage(`§aวาร์ปไปโซน §f${zone.name}§a แล้ว (เปิดแสดงขอบให้)`);
}

// The code an admin got in Discord by picking a voice channel: the bot ties this zone to that channel.
async function enterCode(player, zone) {
  const response = await show(
    player,
    new ui.ModalFormData()
      .title(`ผูกโซน ${zone.name}`)
      .textField('รหัส 4 หลักจาก Discord\n(ห้องคำสั่ง → เมนูเลือกห้องเสียง → บอทส่งรหัสให้)', 'เช่น 4821')
      .submitButton('ผูกห้อง'),
  );
  if (response.canceled) return;
  const code = String(response.formValues[0] ?? '').replace(/\s/g, '');
  if (!/^\d{4}$/.test(code)) return player.sendMessage('§cรหัสต้องเป็นตัวเลข 4 หลัก');
  emit({ t: 'pair', code, zone: zone.name, by: player.name });
  player.sendMessage(`§eส่งรหัส ${code} ให้บอทแล้ว รอข้อความยืนยัน...`);
  expectReply(player);
}

// Ties the zone to a voice channel from the list the bot sent; the bot saves it like the Discord settings panel does.
async function linkFromGame(player, zone) {
  if (!links.online || !links.guilds.length) {
    need();
    return player.sendMessage(NO_BOT);
  }
  let guild = links.guilds[0];
  if (links.guilds.length > 1) {
    guild = null;
    await choose(player, 'เลือกเซิร์ฟ Discord', `ผูกโซน ${zone.name} ในเซิร์ฟไหน`, links.guilds.map((g) => [g.name, () => { guild = g; }]));
    if (!guild) return;
  }
  const options = ['ไม่ผูก (ไม่ย้ายใคร)', 'ใช้ห้องที่ชื่อเดียวกับโซน (ถ้ามี)', ...guild.channels.map(([, name, used]) => (used ? `${name} (ใช้กับ: ${used})` : name))];
  const response = await show(player, new ui.ModalFormData().title(`ผูกโซน ${zone.name}`).dropdown(`ห้องเสียงในเซิร์ฟ ${guild.name}`, options, { defaultValueIndex: 0 }).submitButton('ผูกห้อง'));
  if (response.canceled) return;
  const index = response.formValues[0];
  const channel = index === 0 ? null : index === 1 ? 'auto' : guild.channels[index - 2][0];
  emit({ t: 'map', zone: zone.name, guild: guild.id, channel, by: player.name });
  player.sendMessage('§7ส่งให้บอทแล้ว รอข้อความยืนยัน...');
  expectReply(player);
}

// The stored zone with this zone's name (menus hold on to a copy that an edit may have replaced meanwhile).
function current(player, zone) {
  const found = findZone(zones, zone.name);
  if (!found) player.sendMessage(`§cไม่พบโซน ${zone.name} แล้ว (อาจถูกลบหรือเปลี่ยนชื่อ)`);
  return found;
}

async function renameZone(player, zone) {
  const response = await show(player, new ui.ModalFormData().title('เปลี่ยนชื่อโซน').textField('ชื่อใหม่', zone.name, { defaultValue: zone.name }).submitButton('เปลี่ยนชื่อ'));
  if (response.canceled) return;
  const name = cleanName(response.formValues[0]);
  const problem = nameProblem(name);
  if (problem) return player.sendMessage(problem);
  const target = current(player, zone);
  if (!target || name === target.name) return;
  const other = findZone(zones, name);
  if (other && other !== target) return player.sendMessage(`§cมีโซนชื่อ ${name} อยู่แล้ว`);
  const from = target.name;
  target.name = name;
  saveZones();
  zoneEvent('rename', target, player.name, from);
  player.sendMessage(`§aเปลี่ยนชื่อโซน §f${from}§a เป็น §f${name}§a แล้ว (การผูกห้องย้ายตามไปด้วย)`);
}

async function deleteZone(player, zone) {
  if (!(await confirm(player, 'ลบโซน', `ลบโซน "${zone.name}" ${describe(zone)} ไหม\nห้องเสียงใน Discord ไม่ถูกลบ`, 'ลบ', 'ยกเลิก'))) return;
  const target = current(player, zone);
  if (!target) return;
  zones.splice(zones.indexOf(target), 1);
  saveZones();
  zoneEvent('delete', target, player.name);
  player.sendMessage(`§aลบโซน ${target.name} แล้ว`);
}

async function channelList(player) {
  if (!links.online) {
    need();
    return player.sendMessage(NO_BOT);
  }
  const lines = [];
  for (const guild of links.guilds) {
    lines.push(`§l${guild.name}§r`);
    for (const [, name, used] of guild.channels) lines.push(used ? `§2${name}§r §8→ ${used}` : `§7${name} (ยังไม่ผูกกับโซน)§r`);
  }
  if (links.lobby) lines.push('', `นอกโซน → ${links.lobby}`);
  await choose(player, 'ห้องเสียงใน Discord', lines.join('\n') || 'ไม่มีห้องเสียง', [['ปิด', () => {}]]);
}

// /vz:room and the wand's room button: the zone becomes the closed space the admin stands in.
function findRoom(player, done, name) {
  const dimension = player.dimension;
  const feet = { x: Math.floor(player.location.x), y: Math.floor(player.location.y), z: Math.floor(player.location.z) };
  const start = isOpenAt(dimension, feet) ? feet : { ...feet, y: feet.y + 1 }; // standing on a carpet or slab
  player.sendMessage('§7กำลังหาขอบห้อง...');
  system.runJob(
    (function* () {
      const result = yield* floodRoom(start, (pos) => isOpenAt(dimension, pos));
      if (!player.isValid) return;
      if (result.error) {
        const why = {
          open: '§cห้องนี้ไม่ปิดมิด (ช่องประตูไม่มีบานประตู หน้าต่างเปิด หรือเพดานโหว่) หรือกว้างเกิน 64 บล็อก — ปิดช่องก่อน หรือใช้ไม้สร้างโซนแตะ 2 มุมแทน',
          unloaded: '§cห้องกว้างไปถึงส่วนของโลกที่ยังไม่โหลด ลองยืนกลางห้องแล้วทำใหม่',
          blocked: '§cตรงที่ยืนไม่มีที่ว่าง ลองขยับไปยืนกลางห้อง',
        };
        player.sendMessage(why[result.error]);
        return;
      }
      const { box } = result;
      const zone = makeZone(name, dimension.id, { x: box.x1, y: box.y1, z: box.z1 }, { x: box.x2, y: box.y2, z: box.z2 }, true, 2);
      Promise.resolve(done(zone)).catch((e) => player.sendMessage('§cผิดพลาด: ' + e));
    })(),
  );
}

// ---- drawing borders (only the admin who switched it on sees them) ----

function colorVars(key, rgb) {
  let vars = colors.get(key);
  if (!vars) {
    vars = new mc.MolangVariableMap();
    vars.setColorRGB('variable.color', rgb);
    colors.set(key, vars);
  }
  return vars;
}

function drawFor(player) {
  const pick = heldItem(player) === WAND ? picks.get(player.id) : undefined;
  const on = showing.has(player.id);
  if (!on && !pick?.a) return;
  const at = player.location;
  let budget = PARTICLE_BUDGET;
  const dot = (x, y, z, vars) => {
    if (budget-- <= 0) return;
    try {
      player.spawnParticle(PARTICLE, { x, y, z }, vars);
    } catch {
      // chunk not loaded
    }
  };
  const box = (zone, heights, top, vars) => {
    for (const y of heights) for (const p of outlinePoints(zone, y, at, 24)) dot(p.x, p.y, p.z, vars);
    for (const [x, z] of zoneCorners(zone)) {
      if ((x - at.x) ** 2 + (z - at.z) ** 2 > DRAW_RADIUS ** 2) continue;
      for (let y = heights[0]; y <= top; y += 0.4) dot(x, y, z, vars);
    }
  };
  if (pick?.a && pick.a.dim === player.dimension.id) {
    const b = pick.b ?? pick.a;
    const sel = { x1: Math.min(pick.a.x, b.x), x2: Math.max(pick.a.x, b.x), z1: Math.min(pick.a.z, b.z), z2: Math.max(pick.a.z, b.z) };
    const low = Math.min(pick.a.y, b.y);
    const high = Math.max(pick.a.y, b.y) + 1;
    box(sel, [low + 0.05, high - 0.05], high, colorVars('#pick', { red: 1, green: 1, blue: 1 }));
  }
  if (!on) return;
  for (const zone of zones) {
    if (zone.dim !== player.dimension.id || distanceToZone(zone, at) > DRAW_RADIUS || heightGap(zone, at.y) > DRAW_HEIGHT) continue;
    const vars = colorVars(zone.name, zoneColor(zone.name));
    if (zone.y1 !== undefined) box(zone, [zone.y1 + 0.05, zone.y2 + 0.95], zone.y2 + 0.95, vars);
    else box(zone, [at.y + 0.1, at.y + 1.6], at.y + 3, vars); // every height: drawn around the player
  }
}

// ---- game loop ----

system.runInterval(() => {
  ready();
  for (const player of world.getAllPlayers()) {
    try {
      const prev = lastZone.get(player.name);
      const next = pickZone(zones, player.dimension.id, player.location, prev || null) ?? '';
      if (next === prev) continue;
      lastZone.set(player.name, next);
      emit({ t: 'zone', name: player.name, zone: next || null });
      player.onScreenDisplay.setActionBar(next ? '§bโซน: §f' + next : '§7นอกโซน');
    } catch {
      // The player is probably leaving right now; they are checked again next second.
    }
  }
}, CHECK_EVERY);

system.runInterval(() => {
  if (!zones) return;
  for (const player of world.getAllPlayers()) {
    try {
      drawFor(player);
    } catch {
      // leaving
    }
  }
}, DRAW_EVERY);

// Who is in the game and in which zone (now and then, so the bot recovers from missed lines).
function emitSync() {
  if (!zones) return;
  const players = world.getAllPlayers().map((player) => {
    const known = lastZone.has(player.name);
    return known ? { name: player.name, zone: lastZone.get(player.name) || null } : { name: player.name };
  });
  emit({ t: 'sync', players });
}
system.runInterval(emitSync, SYNC_EVERY);

// Where every player is, for the web voice server (Bedrock-Web: hear others by distance). Off until that server asks
// with "scriptevent vz:pos {"every":4}" (ticks between reports); the Discord bot never asks, so nothing changes there.
// Each player: [name, dimension, x, head y, z, yaw, zone ('' outside every zone)].
let posTimer = null;
const r1 = (n) => Math.round(n * 10) / 10;
function emitPositions() {
  const list = [];
  for (const player of world.getAllPlayers()) {
    try {
      const { x, y, z } = player.location;
      let yaw = 0;
      try {
        yaw = player.getRotation().y;
      } catch {
        // no rotation (leaving)
      }
      list.push([player.name, player.dimension.id.replace('minecraft:', ''), r1(x), r1(y + 1.6), r1(z), Math.round(yaw), lastZone.get(player.name) || '']);
    } catch {
      // leaving
    }
  }
  for (const p of chunkByJson(list, LINE_MAX)) emit({ t: 'pos', p });
}
function setPositions(every) {
  if (posTimer !== null) system.clearRun(posTimer);
  posTimer = every > 0 ? system.runInterval(emitPositions, every) : null;
}

world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (initialSpawn) emit({ t: 'join', name: player.name });
});

world.afterEvents.playerLeave.subscribe(({ playerId, playerName }) => {
  lastZone.delete(playerName);
  showing.delete(playerId);
  picks.delete(playerId);
  waiting.delete(playerName);
  emit({ t: 'leave', name: playerName });
});

system.afterEvents.scriptEventReceive.subscribe(({ id, message }) => {
  if (id === 'vz:hello') {
    // The bot connected to a server that was already running (a hosted server, or after a lost connection):
    // tell it everything again.
    const fresh = !zones;
    ready();
    if (!fresh) {
      emit({ t: 'hello', v: 3, again: true });
      emitZones();
    }
    emitSync();
    return;
  }
  if (id === 'vz:pos') {
    let every = 0;
    try {
      every = Number(JSON.parse(message).every) || 0;
    } catch {
      // off
    }
    setPositions(Math.max(0, Math.min(40, Math.round(every))));
    return;
  }
  if (id !== 'vz:tell' && id !== 'vz:links') return;
  let data;
  try {
    data = JSON.parse(message);
  } catch {
    console.warn(`[Voice Zones] ${id}: unreadable message (${String(message).length} chars)`);
    return;
  }
  if (id === 'vz:links') return receiveLinks(data);
  waiting.delete(data.name);
  for (const player of world.getAllPlayers()) if (player.name === data.name) player.sendMessage(String(data.text));
});

// Tapping a block with a tool: the wand picks a corner (or opens its menu when sneaking), the tool opens its menu.
// The same tap also fires the item-use event below, so the tap is noted at once (holding the tap repeats it).
world.beforeEvents.playerInteractWithBlock.subscribe((event) => {
  const id = event.itemStack?.typeId;
  if (id !== WAND && id !== TOOL) return;
  event.cancel = true; // don't open doors or chests with the tools
  const { player, blockFace } = event;
  lastTap.set(player.id, system.currentTick);
  if (!event.isFirstEvent) return;
  const block = { ...event.block.location };
  const sneaking = player.isSneaking;
  system.run(() => {
    if (!guard(player)) return;
    ready();
    if (id === TOOL) openTool(player);
    else if (sneaking) wandMenu(player);
    else wandTap(player, block, blockFace);
  });
});

// Using a tool in the air opens its menu. A tap on a block fires this too, before or after the block event, so wait
// a few ticks and skip it when there was a block tap at about the same time.
world.afterEvents.itemUse.subscribe(({ source: player, itemStack }) => {
  const typeId = itemStack.typeId;
  if (typeId !== WAND && typeId !== TOOL) return;
  const usedAt = system.currentTick;
  system.runTimeout(() => {
    if (!player.isValid || Math.abs((lastTap.get(player.id) ?? -100) - usedAt) <= 3) return;
    if (!guard(player)) return;
    ready();
    if (typeId === WAND) wandMenu(player);
    else openTool(player);
  }, 4);
});

// ---- commands ----

system.beforeEvents.startup.subscribe(({ customCommandRegistry }) => {
  const { Any, GameDirectors } = mc.CommandPermissionLevel;
  const { Integer, String: Text, Boolean: Bool } = mc.CustomCommandParamType;

  const add = (name, description, permissionLevel, mandatoryParameters, run, optionalParameters) => {
    customCommandRegistry.registerCommand(
      { name: 'vz:' + name, description, permissionLevel, cheatsRequired: false, mandatoryParameters, optionalParameters },
      (origin, ...args) => {
        const player = origin.sourceEntity?.typeId === 'minecraft:player' ? origin.sourceEntity : undefined;
        // Command callbacks run in read-only mode, so the real work happens on the next tick.
        system.run(() => {
          ready();
          try {
            const result = run(player, ...args);
            if (result instanceof Promise) result.catch((e) => reply(player, '§cผิดพลาด: ' + e));
          } catch (e) {
            reply(player, '§cผิดพลาด: ' + e);
          }
        });
        return { status: mc.CustomCommandStatus.Success };
      },
    );
  };

  const setCorner = (key) => (player) => {
    if (!player) return;
    const { x, y, z } = player.location;
    const corner = { x: Math.floor(x), y: Math.floor(y), z: Math.floor(z), dim: player.dimension.id };
    picks.set(player.id, { ...picks.get(player.id), [key]: corner });
    player.sendMessage(`§aตั้งมุมที่ ${key === 'a' ? 1 : 2} ที่ ${xyz(corner)}`);
  };

  // One code box for both kinds of codes from Discord: /link (your account) and a picked voice channel (the zone
  // you stand in, admins only). The bot knows which kind it gave out.
  add('link', 'ใส่รหัสจาก Discord: เชื่อมบัญชี (/link) หรือผูกโซนที่ยืนอยู่กับห้องเสียง (แอดมิน)', Any, [{ name: 'code', type: Integer }], (player, code) => {
    if (!player) return;
    emit({ t: 'link', name: player.name, code: String(code), zone: lastZone.get(player.name) || null, op: isAdmin(player) });
    player.sendMessage(`§eส่งรหัส ${code} ให้บอทแล้ว รอข้อความยืนยันสักครู่...`);
    expectReply(player);
  });

  add('here', 'ดูว่าตอนนี้อยู่โซนไหน', Any, [], (player) => {
    if (!player) return;
    const zone = lastZone.get(player.name);
    player.sendMessage(zone ? `§bคุณอยู่โซน §f${zone} ${linkText(zone)}` : '§7คุณอยู่นอกโซน');
  });

  add('tools', 'รับไอเท็มไม้สร้างโซนกับตั้งค่าโซน', GameDirectors, [], (player) => {
    if (!player) return;
    giveTools(player);
    if (!links.online) {
      need();
      player.sendMessage(NO_BOT);
    }
  });

  add('menu', 'เปิดเมนูตั้งค่าโซน (เหมือนแตะไอเท็มตั้งค่าโซน)', GameDirectors, [], (player) => {
    if (player) return openTool(player);
  });

  add('show', 'เปิด/ปิดแสดงขอบโซน (เห็นคนเดียว)', GameDirectors, [], (player) => {
    if (player) toggleShow(player);
  });

  add('pos1', 'ตั้งมุมที่ 1 ของโซน ตรงที่ยืนอยู่', GameDirectors, [], setCorner('a'));
  add('pos2', 'ตั้งมุมที่ 2 ของโซน ตรงที่ยืนอยู่', GameDirectors, [], setCorner('b'));

  add(
    'zoneadd',
    'สร้างหรือแก้โซนจากมุม pos1-pos2 (ล็อกแกน Y; ใส่ true ท้ายคำสั่งถ้าจะให้สูงตลอด)',
    GameDirectors,
    [{ name: 'name', type: Text }],
    (player, name, fullHeight) => {
      if (!player) return;
      const pick = picks.get(player.id);
      if (!pick?.a || !pick?.b) return player.sendMessage('§cตั้งมุมก่อน: ยืนมุมหนึ่ง /vz:pos1 แล้วเดินไปมุมตรงข้าม /vz:pos2 (หรือใช้ไม้สร้างโซน)');
      if (pick.a.dim !== pick.b.dim) return player.sendMessage('§cมุมทั้งสองต้องอยู่มิติเดียวกัน');
      const shape = fullHeight === true ? { full: true } : { full: false, ...pickHeights(pick) };
      return saveNewZone(player, shapeZone(cleanName(name), pick, shape));
    },
    [{ name: 'fullheight', type: Bool }],
  );

  add('room', 'ยืนในห้องแล้วสร้างโซนเท่าห้องนั้นพอดี (ประตูต้องมีบาน)', GameDirectors, [{ name: 'name', type: Text }], (player, name) => {
    if (!player) return;
    const clean = cleanName(name);
    const problem = nameProblem(clean);
    if (problem) return player.sendMessage(problem);
    findRoom(player, (zone) => saveNewZone(player, zone), clean);
  });

  add('zonedel', 'ลบโซน (ห้องเสียงใน Discord ไม่ถูกลบ)', GameDirectors, [{ name: 'name', type: Text }], (player, name) => {
    const zone = findZone(zones, name);
    if (!zone) return reply(player, '§cไม่พบโซน ' + name);
    zones.splice(zones.indexOf(zone), 1);
    saveZones();
    zoneEvent('delete', zone, player?.name ?? 'Server');
    reply(player, `§aลบโซน ${zone.name} แล้ว (ห้องเสียงใน Discord ยังอยู่)`);
  });

  add('zones', 'รายชื่อโซนทั้งหมด', GameDirectors, [], (player) => {
    if (!zones.length) return reply(player, '§7ยังไม่มีโซน ใช้ไม้สร้างโซน (/vz:tools) หรือ /vz:demo');
    reply(player, `§bโซนทั้งหมด ${zones.length} โซน:\n` + zones.map((zone) => `§f- ${zone.name} §7${describe(zone)} ${linkText(zone.name)}`).join('\n'));
  });

  add('demo', 'สร้างโซนตัวอย่าง 3 โซนรอบตัว (สูงตลอด)', GameDirectors, [], (player) => {
    if (!player) return;
    const { x, y, z } = player.location;
    const dim = player.dimension.id;
    for (const [name, x1, z1, x2, z2] of DEMO_ZONES) {
      const zone = makeZone(name, dim, { x: x + x1, y, z: z + z1 }, { x: x + x2, y, z: z + z2 });
      zone.tp = spotFor(zone, player);
      zone.by = player.name;
      const old = putZone(zone);
      zoneEvent(old ? 'edit' : 'new', zone, player.name);
    }
    saveZones();
    showing.add(player.id);
    player.sendMessage('§aสร้างโซนตัวอย่างแล้ว: §fลานกลาง§a (ตรงนี้), §fตลาด§a (ทิศตะวันออก 30 บล็อก), §fป่า§a (ทิศตะวันตก 30 บล็อก) เปิดแสดงขอบให้แล้ว');
  });
});
