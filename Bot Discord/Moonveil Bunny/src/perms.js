// Who may use which staff tool.
// Owner = user IDs in OWNER_IDS (.env) + the owner of the main server. Owners can do everything.
// The owner of another server the bot is in is not a shop owner: points and products are shared by every server.
// Special roles (CEO, รองCEO, ...) only get what the owner grants with /สิทธิ์ ให้
// Discord's own Administrator permission does NOT unlock the bot by itself.
const db = require('./db.js');
const I = require('./i18n.js');

// permission -> Thai description (English and Thai text live in locales/*.json as perm.<key>)
const PERM_KEYS = ['products', 'money_view', 'money_edit', 'topup_approve', 'sales', 'panels', 'mention', 'tickets', 'orders', 'settings', 'backup', 'profile'];
// 2.7.1: read when used, so a server's own wording shows
const PERMS = Object.defineProperties({}, Object.fromEntries(PERM_KEYS.map(k => [k, { get: () => I.t(`perm.${k}`), enumerable: true }])));
const permLabel = (k, lang) => (I.has(`perm.${k}`) ? I.t(`perm.${k}`, null, lang) : k);

// Every staff slash command and the permission it needs. The command list in Discord is not hidden by
// Discord permissions any more, so this table is the only lock: a command missing here is refused.
const COMMAND_NEED = {
  'โพสต์งาน': 'products',
  'สินค้า': 'products',
  'คิวงาน': 'orders',
  'ยอดขาย': 'sales',
  'โพสต์แผง': 'panels',
  'ประกาศ': 'panels',
  'ข้อความ': 'panels',
  'ตั้งค่า': 'settings',
  'สร้างห้องร้าน': 'settings',
  'ช่องทางโอน': 'settings',
  'ตรวจระบบ': 'settings',
  'ภาษา': 'settings',
  'โปรไฟล์บอท': 'profile',
  'สิทธิ์': 'OWNER',
  'แผงควบคุม': 'STAFF'
};

// permission for one use of a staff command; null = not a staff command (refuse it)
function needFor(commandName, sub) {
  if (commandName === 'เงิน') return sub === 'เพิ่ม' || sub === 'หัก' ? 'money_edit' : 'money_view';
  if (commandName === 'สำรองข้อมูล') return sub === 'กู้คืน' ? 'OWNER' : 'backup';
  return COMMAND_NEED[commandName] || null;
}
const OWNER = 'OWNER';
const STAFF = 'STAFF'; // any staff permission at all (the control panel shows only what each person may do)

// Buttons, menus and pop-ups customers use (buy, pay a ticket, open a ticket, my orders...): never a password.
// Anything else counts as staff, so a staff button added later still asks for the password even if nobody lists it.
// Customers are never stopped either way (the password is only asked of staff). tests/perms.test.js checks that
// every id in the code is in exactly one of CUSTOMER_IDS / STAFF_IDS.
const CUSTOMER_IDS = {
  button: /^(wallet:me$|topup:(panel|open)$|bank:view$|slip:open$|shop:home$|lib:home$|lib:pg:|shop:pg:|buyno$|buy:|buyok:|lib:get:|tk:(open|pay)$|tk:payok:|calc:start:|calc:(qty|ok|no)$|ord:mine$|lock:open$)/,
  menu: /^(guide:page|shop:cat|shop:item|lib:select|calc:opts|calc:mult)$/,
  modal: /^(topup:modal|slip:modal|tk:modal|calc:qtym|lock:modal)$/
};
const STAFF_IDS = {
  // cp: = the control panel (panel.js), its buttons, menus (any kind of select) and pop-ups
  button: /^(cp:|rq:(ok|no):|restore:ok$|ord:(take|done|cancel):|tk:(price|paid|done|close|closeok)$)/,
  menu: /^cp:/,
  modal: /^(cp:|rq:(okm|nom):|ord:cancelm:|tk:pricemodal$|ann:(post|edit)$|tpl:modal$)/
};

// Picks inside a pop-up (slip amount, where it was paid, calculator counts) are fields of that pop-up:
// they never reach the bot by themselves, so they are neither customer nor staff ids. The pop-up itself is listed above.
const FIELD_IDS = /^(amount_pick|via|qty:.+|f_.+)$/; // f_ = fields of the control panel's pop-ups

function componentKind(i) {
  if (i.isButton()) return 'button';
  if (i.isModalSubmit()) return 'modal';
  if (typeof i.isAnySelectMenu === 'function' ? i.isAnySelectMenu() : i.isStringSelectMenu()) return 'menu';
  return null;
}

// true when this interaction is a staff action, which needs the staff password (see adminLock.js)
function isStaffAction(i) {
  if (i.isChatInputCommand()) {
    let sub = null;
    try { sub = i.options.getSubcommand(false); } catch { sub = null; }
    return needFor(i.commandName, sub) !== null;
  }
  const kind = componentKind(i);
  return kind !== null && !CUSTOMER_IDS[kind].test(i.customId);
}

function ownerIds() {
  return String(process.env.OWNER_IDS || '').split(/[,\s]+/).filter(x => /^\d{15,22}$/.test(x));
}

function isOwner(i) {
  const uid = i.user && i.user.id;
  if (!uid) return false;
  if (ownerIds().includes(uid)) return true;
  // the main server's owner; with no main server known (or the bot left it), the owner of this server
  const main = db.mainGuildId();
  const cache = i.client && i.client.guilds && i.client.guilds.cache;
  const g = (main && cache && cache.get(main)) || i.guild;
  return !!(g && g.ownerId === uid);
}

function roleIdsOf(member) {
  if (!member) return [];
  const r = member.roles;
  if (r && r.cache) return [...r.cache.keys()];
  if (Array.isArray(r)) return r;
  return [];
}

function permsOf(i) {
  const out = new Set();
  if (isOwner(i)) { Object.keys(PERMS).forEach(k => out.add(k)); return out; }
  const staff = db.getSettings().staffRoles || {};
  for (const rid of roleIdsOf(i.member)) {
    for (const p of staff[rid] || []) {
      if (p === 'all') Object.keys(PERMS).forEach(k => out.add(k));
      else if (PERMS[p]) out.add(p);
    }
  }
  return out;
}

function can(i, perm) {
  if (perm === OWNER) return isOwner(i);
  if (perm === STAFF) return isStaff(i);
  return permsOf(i).has(perm);
}

function isStaff(i) {
  return permsOf(i).size > 0;
}

// role IDs that hold a permission (used to ping the right people)
function rolesWith(perm) {
  const staff = db.getSettings().staffRoles || {};
  return Object.entries(staff).filter(([, list]) => list.includes('all') || list.includes(perm)).map(([id]) => id);
}

function denied(i, perm) {
  const t = I.tr(i);
  const what = perm === OWNER ? t('perm.denied.owner')
    : perm === STAFF ? t('perm.denied.staff')
      : t('perm.denied.role', { perm: permLabel(perm, t.lang) });
  const msg = { content: t('perm.denied', { what }), flags: 64 };
  if (i.deferred || i.replied) return i.followUp(msg);
  return i.reply(msg);
}

module.exports = { PERMS, PERM_KEYS, COMMAND_NEED, needFor, isStaffAction, CUSTOMER_IDS, STAFF_IDS, FIELD_IDS, permLabel, OWNER, STAFF, isOwner, permsOf, can, isStaff, rolesWith, denied, ownerIds };
