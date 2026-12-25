// Staff commands are visible to everyone in Discord, so perms.js is the only lock. These tests make sure
// every staff command has a permission, members' commands need none, and roles get only what they were given.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-perms-')), 'db.json');
delete process.env.OWNER_IDS;
const db = require('../src/db.js');
// 2.6: settings live per server; with no server context they belong to the main server 'G'
db.applyGuildSplit({ guilds: {}, mainGuildId: 'G' });
const P = require('../src/perms.js');
const { commandJSON } = require('../src/commands.js');

const MEMBER = ['คู่มือ', 'เช็คเงิน', 'เติมเงิน', 'แจ้งสลิป', 'ร้านค้า', 'คลังของฉัน', 'คิดราคา', 'ออเดอร์ของฉัน'];
const fake = (userId, roles = [], ownerId = 'owner1') => ({ user: { id: userId }, guild: { ownerId }, member: { roles } });

test('no command is hidden by Discord permissions any more', () => {
  for (const c of commandJSON()) assert.equal(c.default_member_permissions ?? null, null, c.name);
});

test('every non-member command (and every subcommand) needs a permission', () => {
  for (const c of commandJSON()) {
    if (MEMBER.includes(c.name)) { assert.equal(P.needFor(c.name, null), null, c.name); continue; }
    const subs = (c.options || []).filter(o => o.type === 1).map(o => o.name);
    for (const sub of subs.length ? subs : [null]) {
      const need = P.needFor(c.name, sub);
      assert.ok(need === P.OWNER || need === P.STAFF || P.PERMS[need], `${c.name} ${sub || ''} has no permission`);
    }
  }
  assert.equal(P.needFor('เงิน', 'เพิ่ม'), 'money_edit');
  assert.equal(P.needFor('เงิน', 'เช็ค'), 'money_view');
  assert.equal(P.needFor('สำรองข้อมูล', 'กู้คืน'), P.OWNER);
  assert.equal(P.needFor('สิทธิ์', 'ให้'), P.OWNER);
  assert.equal(P.needFor('ไม่มีคำสั่งนี้', null), null);
});

test('members without a role get nothing, roles get only what was granted, owner gets all', () => {
  db.updateSettings({ staffRoles: { r1: ['products'], r2: ['all'] } });
  const member = fake('u1');
  assert.equal(P.isStaff(member), false);
  assert.equal(P.can(member, 'settings'), false);
  const seller = fake('u2', ['r1']);
  assert.equal(P.can(seller, 'products'), true);
  assert.equal(P.can(seller, 'money_edit'), false);
  assert.equal(P.can(seller, P.OWNER), false);
  const manager = fake('u3', ['r2']);
  assert.equal(P.can(manager, 'money_edit'), true);
  assert.equal(P.can(manager, P.OWNER), false, '"all" never includes owner-only tasks');
  const owner = fake('owner1');
  assert.equal(P.can(owner, P.OWNER), true);
  assert.equal(P.can(owner, 'backup'), true);
});

test('top-up mode: new shops start manual, a shop that chose auto keeps it', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'mv-topup-'));
  const run = (file) => require('child_process').execFileSync(process.execPath, ['-e',
    "const db=require('./src/db.js');process.stdout.write(db.getSettings().topupMode)"],
  { cwd: path.join(__dirname, '..'), env: { ...process.env, MOONVEIL_DB_PATH: file } }).toString();
  assert.equal(run(path.join(dir, 'new.json')), 'manual');
  const old = path.join(dir, 'old.json');
  fs.writeFileSync(old, JSON.stringify({ settings: { topupMode: 'auto' }, wallets: {}, ledger: [] }));
  assert.equal(run(old), 'auto');
  const noMode = path.join(dir, 'nomode.json');
  fs.writeFileSync(noMode, JSON.stringify({ settings: {}, wallets: {}, ledger: [] }));
  assert.equal(run(noMode), 'manual');
});

test('/ตรวจระบบ verdict for automatic gift links', () => {
  const { autoVerdict } = require('../src/features/admin.js');
  assert.equal(autoVerdict(false, { ok: true, code: 'SUCCESS' }), 'check.auto.noPhone');
  assert.equal(autoVerdict(true, { ok: false }), 'check.auto.noNet');
  assert.equal(autoVerdict(true, { ok: true, code: 'MAINTENANCE' }), 'check.auto.down');
  assert.equal(autoVerdict(true, { ok: true, code: 'SUCCESS' }), 'check.auto.ok');
});

test('staff actions need the password; customer actions never do', () => {
  const P = require('../src/perms.js');
  const cmd = (name, sub = null) => ({
    isChatInputCommand: () => true, isButton: () => false, isModalSubmit: () => false, isStringSelectMenu: () => false,
    commandName: name, options: { getSubcommand: () => { if (!sub) throw new Error('no sub'); return sub; } }
  });
  const btn = id => ({ isChatInputCommand: () => false, isButton: () => true, isModalSubmit: () => false, isStringSelectMenu: () => false, customId: id });
  const modal = id => ({ isChatInputCommand: () => false, isButton: () => false, isModalSubmit: () => true, isStringSelectMenu: () => false, customId: id });

  for (const i of [cmd('เงิน', 'เช็ค'), cmd('โพสต์งาน'), cmd('สำรองข้อมูล', 'กู้คืน'), cmd('สิทธิ์', 'ให้'),
    btn('rq:ok:R00001'), btn('rq:no:R00001'), btn('restore:ok'), btn('ord:take:AO-0001'), btn('ord:done:AO-0001'), btn('ord:cancel:AO-0001'),
    btn('tk:price'), btn('tk:paid'), btn('tk:done'), btn('tk:close'), btn('tk:closeok'),
    modal('rq:okm:R00001'), modal('rq:nom:R00001'), modal('ord:cancelm:AO-0001'), modal('tk:pricemodal'), modal('ann:post'), modal('ann:edit'), modal('tpl:modal')]) {
    assert.equal(P.isStaffAction(i), true, i.commandName || i.customId);
  }
  for (const i of [cmd('ร้านค้า'), cmd('เติมเงิน'), cmd('แจ้งสลิป'), cmd('คู่มือ'),
    btn('buy:P1'), btn('buyok:P1'), btn('buyno'), btn('tk:pay'), btn('tk:payok:50'), btn('tk:open'), btn('ord:mine'),
    btn('topup:open'), btn('wallet:me'), btn('lib:get:P1'), btn('calc:ok'), btn('lock:open'), btn('slip:open'),
    modal('topup:modal'), modal('tk:modal'), modal('calc:qtym'), modal('lock:modal'), modal('slip:modal')]) {
    assert.equal(P.isStaffAction(i), false, i.commandName || i.customId);
  }
});

test('a button, menu or pop-up not marked as customer counts as staff, and every one in the code is marked', () => {
  const P = require('../src/perms.js');
  const comp = (kind, id) => ({
    isChatInputCommand: () => false, isButton: () => kind === 'button', isModalSubmit: () => kind === 'modal',
    isStringSelectMenu: () => kind === 'menu', isAnySelectMenu: () => kind === 'menu', customId: id
  });
  // a staff button someone adds later and forgets to list still asks staff for the password
  assert.equal(P.isStaffAction(comp('button', 'newthing:do')), true);
  assert.equal(P.isStaffAction(comp('menu', 'newthing:pick')), true);
  assert.equal(P.isStaffAction(comp('modal', 'newthing:form')), true);
  assert.equal(P.isStaffAction(comp('menu', 'shop:cat')), false);

  // every id the code builds must be listed on exactly one side in perms.js
  const KIND = { ButtonBuilder: 'button', ModalBuilder: 'modal', StringSelectMenuBuilder: 'menu' };
  const DYNAMIC = { // ids built from a variable, with the values they take
    'content.js': ['modal:ann:post', 'modal:ann:edit'],
    'shop.js': ['button:shop:pg:all:1', 'button:lib:pg:1']
  };
  const found = [];
  const walk = d => {
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      const f = path.join(d, e.name);
      if (e.isDirectory()) { walk(f); continue; }
      if (!f.endsWith('.js')) continue;
      for (const m of fs.readFileSync(f, 'utf8').matchAll(/new (ButtonBuilder|ModalBuilder|StringSelectMenuBuilder)\(\)\s*\.setCustomId\(([^)]*)\)/g)) {
        const lit = m[2].trim().match(/^['`]([^'`$]*)/);
        if (lit && lit[1]) found.push(`${KIND[m[1]]}:${lit[1]}${m[2].includes('${') ? 'X1' : ''}`);
        else {
          assert.ok(DYNAMIC[e.name], `${e.name}: setCustomId(${m[2]}) is built from a variable: add its ids to DYNAMIC in this test`);
          found.push(...DYNAMIC[e.name]);
        }
      }
    }
  };
  walk(path.join(__dirname, '..', 'src'));
  assert.ok(found.length > 40, `found ${found.length} ids`);
  for (const full of found) {
    const [kind, ...rest] = full.split(':');
    const id = rest.join(':');
    // a pick inside a pop-up is a field of that pop-up, never an interaction of its own
    if (kind === 'menu' && P.FIELD_IDS.test(id)) {
      assert.ok(!P.CUSTOMER_IDS.menu.test(id) && !P.STAFF_IDS.menu.test(id), `pop-up field "${id}" must not look like a menu`);
      continue;
    }
    const customer = P.CUSTOMER_IDS[kind].test(id);
    const staff = P.STAFF_IDS[kind].test(id);
    assert.ok(customer !== staff, `${kind} "${id}" must be in exactly one of CUSTOMER_IDS / STAFF_IDS in perms.js`);
    assert.equal(P.isStaffAction(comp(kind, id)), staff, `${kind} "${id}"`);
  }
});

// ---------- 2.6: shop owner and roles per server ----------
const context = require('../src/context.js');
const staffTools = require('../src/features/staff.js');
// a click by `userId` in server `gid` (owned by `ownerId`); the bot also knows the main server 'G'
const clickIn = (userId, gid, ownerId, roles = [], mainOwner = 'mainOwner') => ({
  user: { id: userId }, guildId: gid, guild: { id: gid, ownerId }, member: { roles },
  client: { guilds: { cache: new Map([['G', { id: 'G', ownerId: mainOwner }], [gid, { id: gid, ownerId }]]) } }
});

test('the owner of a side server is not a shop owner; the main server\'s owner is, everywhere', () => {
  assert.equal(P.isOwner(clickIn('sideOwner', 'SIDE', 'sideOwner')), false);
  assert.equal(P.can(clickIn('sideOwner', 'SIDE', 'sideOwner'), 'money_edit'), false);
  assert.equal(P.isOwner(clickIn('mainOwner', 'SIDE', 'sideOwner')), true);
  assert.equal(P.isOwner(clickIn('mainOwner', 'G', 'mainOwner')), true);
});

test('a person in OWNER_IDS is a shop owner in every server', () => {
  process.env.OWNER_IDS = '123456789012345678';
  try {
    assert.equal(P.isOwner(clickIn('123456789012345678', 'SIDE', 'sideOwner')), true);
  } finally {
    delete process.env.OWNER_IDS;
  }
});

test('no main server known (or the bot left it): the owner of the current server counts', () => {
  db.updateSettings({ shopGuildId: null });
  try {
    assert.equal(P.isOwner(clickIn('sideOwner', 'SIDE', 'sideOwner')), true);
  } finally {
    db.updateSettings({ shopGuildId: 'G' });
  }
  const left = clickIn('sideOwner', 'SIDE', 'sideOwner');
  left.client.guilds.cache.delete('G');
  assert.equal(P.isOwner(left), true, 'the bot is no longer in the main server');
});

test('a role granted in one server gives nothing in another', () => {
  context.run('A', () => db.updateSettings({ staffRoles: { rA: ['all'] } }));
  const inA = clickIn('u9', 'A', 'x', ['rA']);
  const inB = clickIn('u9', 'B', 'x', ['rA']);
  assert.equal(context.run('A', () => P.can(inA, 'settings')), true);
  assert.equal(context.run('B', () => P.can(inB, 'settings')), false);
  assert.deepEqual(context.run('A', () => P.rolesWith('orders')), ['rA']);
  assert.deepEqual(context.run('B', () => P.rolesWith('orders')), []);
});

test('setRolePerms: "all" stands alone, an empty list removes the role, saved in the current server', () => {
  context.run('A', () => {
    assert.deepEqual(staffTools.setRolePerms('r5', ['products', 'all']), ['all']);
    assert.deepEqual(staffTools.setRolePerms('r6', ['sales', 'nope', 'sales']), ['sales']);
    assert.deepEqual(db.getSettings().staffRoles.r6, ['sales']);
    assert.deepEqual(staffTools.setRolePerms('r6', []), []);
    assert.equal(db.getSettings().staffRoles.r6, undefined);
  });
  assert.equal(db.getSettings('B').staffRoles.r5, undefined);
});

test('the control panel needs any staff permission', () => {
  assert.equal(P.needFor('แผงควบคุม', null), P.STAFF);
  assert.equal(P.can(fake('u1'), P.STAFF), false);
  db.updateSettings({ staffRoles: { r1: ['sales'] } });
  assert.equal(P.can(fake('u2', ['r1']), P.STAFF), true);
});
