// Voice Zones (Bedrock-Discord): tells the Discord bot which zone every player is in, and gives admins two items:
//   ไม้สร้างโซน (vz:zone_wand)  tap two corners, or find the room you stand in, then name the zone
//   ตั้งค่าโซน (vz:zone_tool)   zone list with Discord link status, teleport, link, rename, delete, borders on/off
// The bot runs bedrock_server.exe and reads console lines that start with [VZ]. It answers with
// "scriptevent vz:tell {...}" (a chat line for one player) and "scriptevent vz:links {...}" (link status and channels).
import * as mc from '@minecraft/server';
import * as ui from '@minecraft/server-ui';
import {
  makeZone, pickZone, findZone, contains, distanceToZone, floodRoom, outlinePoints, zoneCorners, zoneColor, asciiJson, chunkByJson,
} from './zones.js';

const { world, system } = mc;

const WAND = 'vz:zone_wand';
const TOOL = 'vz:zone_tool';
const PARTICLE = 'vz:border';
const ZONES_KEY = 'vz:zones';
const CHECK_EVERY = 20; // ticks: once a second
const SYNC_EVERY = 600; // ticks: every 30 seconds send the whole player list, in case the bot missed something
const DRAW_EVERY = 10; // ticks between border redraws; each particle lives a little longer, so lines look solid
const DRAW_RADIUS = 32;
const PARTICLE_BUDGET = 600; // per player per redraw
const LINE_MAX = 1500; // longest [VZ] line; longer data is split over several lines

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
const colors = new Map(); // particle colour per zone
let links = { online: false, zones: new Map(), lobby: '', guilds: [] }; // from the bot
let incoming = null; // links being received
let seq = 0;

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

function ready() {
  if (zones) return;
  try {
    const raw = world.getDynamicProperty(ZONES_KEY);
    zones = typeof raw === 'string' ? JSON.parse(raw) : [];
  } catch (e) {
    console.warn('[Voice Zones] zone data could not be read, starting with no zones: ' + e);
  }
  if (!Array.isArray(zones)) zones = [];
  emit({ t: 'hello', v: 2 });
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
  if (d.k === 'begin') incoming = { online: true, zones: new Map(), lobby: '', guilds: [] };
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
  }
}

// ---- text for players ----

const xyz = (p) => `${p.x} ${p.y} ${p.z}`;
const dimName = (dim) => ({ 'minecraft:overworld': 'โลกปกติ', 'minecraft:nether': 'เนเธอร์', 'minecraft:the_end': 'ดิเอนด์' })[dim] ?? dim;

function describe(zone) {
  const height = zone.y1 !== undefined ? `, ความสูง ${zone.y1}-${zone.y2}` : '';
  const dim = zone.dim !== 'minecraft:overworld' ? ', ' + dimName(zone.dim) : '';
  return `(${zone.x1} ${zone.z1} ถึง ${zone.x2} ${zone.z2}${height}${dim})`;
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
  player.sendMessage('§aได้รับ §fไม้สร้างโซน§a กับ §fตั้งค่าโซน§a แล้ว\n§7ไม้สร้างโซน: แตะบล็อก 2 มุม แล้วแตะกลางอากาศ (หรือย่อตัวแตะบล็อก) เพื่อสร้าง\n§7ตั้งค่าโซน: แตะเพื่อเปิดเมนู');
}

const sleepTicks = (ticks) => new Promise((resolve) => system.runTimeout(resolve, ticks));

// Forms can't open while the player has another screen open (chat, inventory), so keep trying for a while.
async function show(player, form) {
  for (let i = 0; i < 40; i++) {
    if (!player.isValid) return { canceled: true };
    const response = await form.show(player);
    if (response.cancelationReason !== ui.FormCancelationReason.UserBusy) return response;
    if (i === 0) player.sendMessage('§7ปิดหน้าแชทหรือหน้าต่างอื่นก่อน เมนูจะเปิดเอง');
    await sleepTicks(10);
  }
  return { canceled: true };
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

// Where /vz:tool "teleport" puts you: where the zone was made if that is inside it, else the middle of the zone.
function spotFor(zone, player) {
  const { x, y, z } = player.location;
  if (player.dimension.id === zone.dim && contains(zone, zone.dim, player.location)) return [Math.floor(x) + 0.5, Math.floor(y), Math.floor(z) + 0.5];
  const cx = Math.floor((zone.x1 + zone.x2) / 2) + 0.5;
  const cz = Math.floor((zone.z1 + zone.z2) / 2) + 0.5;
  if (zone.y1 !== undefined) return [cx, zone.y1, cz];
  try {
    const top = world.getDimension(zone.dim).getTopmostBlock({ x: Math.floor(cx), z: Math.floor(cz) });
    if (top) return [cx, top.location.y + 1, cz];
  } catch {
    // not loaded
  }
  return [cx, Math.floor(y), cz];
}

async function saveNewZone(player, zone) {
  const problem = nameProblem(zone.name);
  if (problem) return player.sendMessage(problem);
  const old = findZone(zones, zone.name);
  if (old && !(await confirm(player, 'มีโซนชื่อนี้แล้ว', `โซน "${old.name}" มีอยู่แล้ว ${describe(old)}\nแทนที่ด้วยพื้นที่ใหม่ไหม`, 'แทนที่', 'ยกเลิก'))) return;
  zone.tp = spotFor(zone, player);
  zone.by = player.name;
  putZone(zone);
  saveZones();
  zoneEvent(old ? 'edit' : 'new', zone, player.name);
  showing.add(player.id);
  player.sendMessage(`§a${old ? 'แก้' : 'สร้าง'}โซน §f${zone.name}§a แล้ว ${describe(zone)}\n§7เปิดแสดงขอบให้แล้ว (ปิดได้ที่ไอเท็มตั้งค่าโซน) ต่อไปผูกห้องเสียงในห้องคำสั่งของ Discord หรือในไอเท็มตั้งค่าโซน`);
}

// The wand: each tap on a block sets the next corner. Tapping the top of a block picks the space above it, tapping
// the underside picks the space below, so floor-to-ceiling picks work for rooms.
function wandTap(player, block, face) {
  const y = face === mc.Direction.Up ? block.y + 1 : face === mc.Direction.Down ? block.y - 1 : block.y;
  const corner = { x: block.x, y, z: block.z, dim: player.dimension.id };
  const pick = picks.get(player.id);
  if (!pick?.a || pick.b || pick.a.dim !== corner.dim) {
    picks.set(player.id, { a: corner });
    player.sendMessage(`§aจุดที่ 1: ${xyz(corner)} §7— แตะอีกมุมเพื่อเลือกจุดที่ 2`);
    return;
  }
  picks.set(player.id, { a: pick.a, b: corner });
  const w = Math.abs(pick.a.x - corner.x) + 1;
  const d = Math.abs(pick.a.z - corner.z) + 1;
  const h = Math.abs(pick.a.y - corner.y) + 1;
  player.sendMessage(`§aจุดที่ 2: ${xyz(corner)} §7— พื้นที่ ${w}x${d} สูง ${h} · แตะกลางอากาศ หรือย่อตัวแล้วแตะบล็อก เพื่อสร้างโซน`);
}

async function wandMenu(player) {
  const pick = picks.get(player.id);
  const both = pick?.a && pick?.b;
  const body = both
    ? `พื้นที่ที่เลือก: ${xyz(pick.a)} ถึง ${xyz(pick.b)}`
    : pick?.a
      ? `จุดที่ 1: ${xyz(pick.a)}\nแตะบล็อกอีกมุมเพื่อเลือกจุดที่ 2`
      : 'แตะบล็อกที่มุมหนึ่ง แล้วแตะอีกมุม เพื่อเลือกพื้นที่\nหรือให้หาห้องที่ยืนอยู่ให้อัตโนมัติ';
  const buttons = [];
  if (both) buttons.push(['§2สร้างโซนจากพื้นที่ที่เลือก', () => createFromPick(player, pick)]);
  buttons.push(['สร้างจากห้องที่ยืนอยู่\n§8หาผนัง พื้น เพดานให้เอง', () => createRoom(player)]);
  if (both && zones.length) buttons.push(['แก้ขอบเขตโซนเดิมให้เท่าพื้นที่ที่เลือก', () => reshape(player, pick)]);
  if (pick?.a) buttons.push(['§cล้างจุดที่เลือก', () => { picks.delete(player.id); player.sendMessage('§7ล้างจุดที่เลือกแล้ว'); }]);
  await choose(player, 'ไม้สร้างโซน', body, buttons);
}

async function createFromPick(player, pick) {
  const tall = Math.abs(pick.a.y - pick.b.y) > 1;
  const response = await show(
    player,
    new ui.ModalFormData()
      .title('สร้างโซน')
      .textField('ชื่อโซน (ห้องเสียงใน Discord จะผูกกับชื่อนี้)', 'เช่น ตลาด, ร้านเหล้า, ห้องนอน')
      .dropdown('ความสูงของโซน', ['ทั้งแนวตั้ง ใต้ดินถึงฟ้า (เมือง ลาน ป่า)', 'เฉพาะช่วงความสูงของสองจุด (ห้อง ชั้นในตึก)'], { defaultValueIndex: tall ? 1 : 0 })
      .submitButton('สร้างโซน'),
  );
  if (response.canceled) return;
  const [name, mode] = response.formValues;
  await saveNewZone(player, makeZone(cleanName(name), pick.a.dim, pick.a, pick.b, mode === 1));
  picks.delete(player.id);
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
  await choose(
    player,
    'แก้ขอบเขตโซน',
    `ใช้พื้นที่ ${xyz(pick.a)} ถึง ${xyz(pick.b)} กับโซนไหน`,
    zones.map((zone) => [zone.name, async () => {
      const tall = zone.y1 !== undefined;
      const next = { ...makeZone(zone.name, pick.a.dim, pick.a, pick.b, tall), tp: zone.tp, by: zone.by };
      putZone(next);
      saveZones();
      zoneEvent('edit', next, player.name);
      picks.delete(player.id);
      player.sendMessage(`§aแก้ขอบเขตโซน §f${zone.name}§a แล้ว ${describe(next)}`);
    }]),
  );
}

async function openTool(player) {
  const here = lastZone.get(player.name) || '';
  const unlinked = zones.filter((zone) => !linkLabel(zone.name));
  const channels = links.guilds.reduce((n, g) => n + g.channels.length, 0);
  const body = [
    `ตอนนี้อยู่: ${here ? `§b${here}§r ${linkText(here)}` : '§7นอกโซน§r'}`,
    `Discord: ${links.online ? '§aบอทส่งข้อมูลมาแล้ว' : '§cยังไม่ได้ข้อมูลจากบอท'}§r`,
    `โซนทั้งหมด ${zones.length} · ยังไม่ผูกห้อง ${links.online ? unlinked.length : '?'}`,
  ].join('\n');
  const buttons = [
    [showing.has(player.id) ? 'แสดงขอบโซน: §2เปิด§r\n§8แตะเพื่อปิด' : 'แสดงขอบโซน: §4ปิด§r\n§8แตะเพื่อเปิด', () => toggleShow(player)],
    [`รายชื่อโซนทั้งหมด (${zones.length})`, () => zoneList(player, zones, 'โซนทั้งหมด')],
    [`โซนที่ยังไม่ผูกห้อง (${links.online ? unlinked.length : '?'})`, () => zoneList(player, unlinked, 'โซนที่ยังไม่ผูกห้อง')],
  ];
  if (here) buttons.push([`โซนตรงที่ยืน: ${here}`, () => zoneDetail(player, findZone(zones, here))]);
  buttons.push([`ห้องเสียงใน Discord (${channels})`, () => channelList(player)]);
  await choose(player, 'ตั้งค่าโซน', body, buttons);
}

function toggleShow(player) {
  if (showing.delete(player.id)) player.sendMessage('§7ปิดแสดงขอบโซนแล้ว');
  else {
    showing.add(player.id);
    player.sendMessage('§aเปิดแสดงขอบโซนแล้ว (เห็นคนเดียว) โซนในระยะ 32 บล็อกจะมีเส้นสีของแต่ละโซน');
  }
}

async function zoneList(player, list, title) {
  if (!list.length) return player.sendMessage(`§7${title}: ไม่มี`);
  await choose(
    player,
    title,
    `${list.length} โซน · สีเขียว = ผูกห้องเสียงแล้ว, สีแดง = ยังไม่ผูก`,
    list.map((zone) => [
      `${linkLabel(zone.name) ? '§2' : '§4'}${zone.name}§r\n§8${linkLabel(zone.name) ? 'ผูก: ' + linkLabel(zone.name) : 'ยังไม่ผูกห้อง'}`,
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
    `ความสูง: ${zone.y1 !== undefined ? `${zone.y1} ถึง ${zone.y2}` : 'ทั้งแนวตั้ง'} · ${dimName(zone.dim)}`,
    zone.by ? `สร้างโดย: ${zone.by}` : '',
    `คนที่อยู่ในโซนนี้: ${inside.length ? inside.join(', ') : '-'}`,
  ].filter(Boolean).join('\n');
  await choose(player, zone.name, body, [
    ['วาร์ปไปที่โซนนี้', () => warp(player, zone)],
    ['ผูกห้องเสียง Discord', () => linkFromGame(player, zone)],
    [showing.has(player.id) ? 'ปิดแสดงขอบโซน' : 'เปิดแสดงขอบโซน', () => toggleShow(player)],
    ['เปลี่ยนชื่อ', () => renameZone(player, zone)],
    ['§cลบโซน', () => deleteZone(player, zone)],
  ]);
}

function warp(player, zone) {
  const spot = zone.tp ?? spotFor(zone, player);
  player.teleport({ x: spot[0], y: spot[1], z: spot[2] }, { dimension: world.getDimension(zone.dim) });
  showing.add(player.id);
  player.sendMessage(`§aวาร์ปไปโซน §f${zone.name}§a แล้ว (เปิดแสดงขอบให้)`);
}

// Ties the zone to a voice channel from the list the bot sent; the bot saves it like the Discord settings panel does.
async function linkFromGame(player, zone) {
  if (!links.online || !links.guilds.length) return player.sendMessage('§cยังไม่ได้รายชื่อห้องจากบอท Discord (เปิดบอทอยู่ไหม)');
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
}

async function renameZone(player, zone) {
  const response = await show(player, new ui.ModalFormData().title('เปลี่ยนชื่อโซน').textField('ชื่อใหม่', zone.name, { defaultValue: zone.name }).submitButton('เปลี่ยนชื่อ'));
  if (response.canceled) return;
  const name = cleanName(response.formValues[0]);
  const problem = nameProblem(name);
  if (problem) return player.sendMessage(problem);
  if (name === zone.name) return;
  const other = findZone(zones, name);
  if (other && other !== zone) return player.sendMessage(`§cมีโซนชื่อ ${name} อยู่แล้ว`);
  const from = zone.name;
  zone.name = name;
  saveZones();
  zoneEvent('rename', zone, player.name, from);
  player.sendMessage(`§aเปลี่ยนชื่อโซน §f${from}§a เป็น §f${name}§a แล้ว (การผูกห้องย้ายตามไปด้วย)`);
}

async function deleteZone(player, zone) {
  if (!(await confirm(player, 'ลบโซน', `ลบโซน "${zone.name}" ${describe(zone)} ไหม\nห้องเสียงใน Discord ไม่ถูกลบ`, 'ลบ', 'ยกเลิก'))) return;
  zones.splice(zones.indexOf(zone), 1);
  saveZones();
  zoneEvent('delete', zone, player.name);
  player.sendMessage(`§aลบโซน ${zone.name} แล้ว`);
}

async function channelList(player) {
  if (!links.online) return player.sendMessage('§cยังไม่ได้รายชื่อห้องจากบอท Discord (เปิดบอทอยู่ไหม)');
  const lines = [];
  for (const guild of links.guilds) {
    lines.push(`§l${guild.name}§r`);
    for (const [, name, used] of guild.channels) lines.push(used ? `§2${name}§r §8→ ${used}` : `§7${name} (ยังไม่ผูกกับโซน)§r`);
  }
  if (links.lobby) lines.push('', `นอกโซน → ${links.lobby}`);
  await choose(player, 'ห้องเสียงใน Discord', lines.join('\n') || 'ไม่มีห้องเสียง', [['ปิด', () => {}]]);
}

// /vz:room and the wand's room button: the zone becomes the closed space the admin stands in.
function isOpenAt(dimension, pos) {
  try {
    const block = dimension.getBlock(pos);
    if (!block) return undefined; // chunk not loaded
    return block.isAir || OPEN_BLOCKS.test(block.typeId);
  } catch {
    return false; // above or below the world
  }
}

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
      const zone = makeZone(name, dimension.id, { x: box.x1, y: box.y1, z: box.z1 }, { x: box.x2, y: box.y2, z: box.z2 }, true);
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
    if (zone.dim !== player.dimension.id || distanceToZone(zone, at) > DRAW_RADIUS) continue;
    const vars = colorVars(zone.name, zoneColor(zone.name));
    if (zone.y1 !== undefined) box(zone, [zone.y1 + 0.05, zone.y2 + 0.95], zone.y2 + 0.95, vars);
    else box(zone, [at.y + 0.1, at.y + 1.6], at.y + 3, vars);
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

system.runInterval(() => {
  if (!zones) return;
  const players = world.getAllPlayers().map((player) => {
    const known = lastZone.has(player.name);
    return known ? { name: player.name, zone: lastZone.get(player.name) || null } : { name: player.name };
  });
  emit({ t: 'sync', players });
}, SYNC_EVERY);

world.afterEvents.playerSpawn.subscribe(({ player, initialSpawn }) => {
  if (initialSpawn) emit({ t: 'join', name: player.name });
});

world.afterEvents.playerLeave.subscribe(({ playerId, playerName }) => {
  lastZone.delete(playerName);
  showing.delete(playerId);
  picks.delete(playerId);
  emit({ t: 'leave', name: playerName });
});

system.afterEvents.scriptEventReceive.subscribe(({ id, message }) => {
  if (id !== 'vz:tell' && id !== 'vz:links') return;
  let data;
  try {
    data = JSON.parse(message);
  } catch {
    return;
  }
  if (id === 'vz:links') return receiveLinks(data);
  for (const player of world.getAllPlayers()) if (player.name === data.name) player.sendMessage(String(data.text));
});

// Tapping a block with a tool: the wand picks a corner (or opens its menu when sneaking), the tool opens its menu.
world.beforeEvents.playerInteractWithBlock.subscribe((event) => {
  const id = event.itemStack?.typeId;
  if (id !== WAND && id !== TOOL) return;
  event.cancel = true; // don't open doors or chests with the tools
  if (!event.isFirstEvent) return;
  const { player, blockFace } = event;
  const block = { ...event.block.location };
  const sneaking = player.isSneaking;
  system.run(() => {
    lastTap.set(player.id, system.currentTick);
    if (!guard(player)) return;
    ready();
    if (id === TOOL) openTool(player);
    else if (sneaking) wandMenu(player);
    else wandTap(player, block, blockFace);
  });
});

world.afterEvents.itemUse.subscribe(({ source: player, itemStack }) => {
  if (itemStack.typeId !== WAND && itemStack.typeId !== TOOL) return;
  if (system.currentTick - (lastTap.get(player.id) ?? -100) < 5) return; // the same tap already handled on the block
  if (!guard(player)) return;
  ready();
  if (itemStack.typeId === WAND) wandMenu(player);
  else openTool(player);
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

  add('link', 'เชื่อมชื่อในเกมกับ Discord (ขอรหัสด้วย /link ใน Discord)', Any, [{ name: 'code', type: Integer }], (player, code) => {
    if (!player) return;
    emit({ t: 'link', name: player.name, code: String(code) });
    player.sendMessage(`§eส่งรหัส ${code} ให้บอทแล้ว รอข้อความยืนยันสักครู่...`);
  });

  add('here', 'ดูว่าตอนนี้อยู่โซนไหน', Any, [], (player) => {
    if (!player) return;
    const zone = lastZone.get(player.name);
    player.sendMessage(zone ? `§bคุณอยู่โซน §f${zone} ${linkText(zone)}` : '§7คุณอยู่นอกโซน');
  });

  add('tools', 'รับไอเท็มไม้สร้างโซนกับตั้งค่าโซน', GameDirectors, [], (player) => {
    if (player) giveTools(player);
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
    'สร้างหรือแก้โซนจากมุม pos1-pos2',
    GameDirectors,
    [{ name: 'name', type: Text }],
    (player, name, useHeight) => {
      if (!player) return;
      const pick = picks.get(player.id);
      if (!pick?.a || !pick?.b) return player.sendMessage('§cตั้งมุมก่อน: ยืนมุมหนึ่ง /vz:pos1 แล้วเดินไปมุมตรงข้าม /vz:pos2 (หรือใช้ไม้สร้างโซน)');
      if (pick.a.dim !== pick.b.dim) return player.sendMessage('§cมุมทั้งสองต้องอยู่มิติเดียวกัน');
      return saveNewZone(player, makeZone(cleanName(name), pick.a.dim, pick.a, pick.b, useHeight === true));
    },
    [{ name: 'height', type: Bool }],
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

  add('demo', 'สร้างโซนตัวอย่าง 3 โซนรอบตัว', GameDirectors, [], (player) => {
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
