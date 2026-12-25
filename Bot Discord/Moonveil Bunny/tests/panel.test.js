// 2.6 control panel (/แผงควบคุม): private screens of buttons, menus and pop-ups for staff.
// Each click goes through panel.handle inside the clicked server's context, like the router does.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { MessageFlags } = require('discord.js');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-panel-')), 'db.json');
process.env.OWNER_IDS = '100000000000000001';
const OWNER = '100000000000000001';
const db = require('../src/db.js');
const context = require('../src/context.js');
db.applyGuildSplit({ guilds: { G: {}, G2: {} }, mainGuildId: 'G' });
const P = require('../src/perms.js');
const I = require('../src/i18n.js');
const TPL = require('../src/templates.js');
const panel = require('../src/features/panel.js');
const CAT = require('../src/categories.js');

// ---------- a small fake Discord ----------
function channel(id, gid = 'G') {
  const ch = {
    id, guildId: gid, name: id, type: 0, got: [], isTextBased: () => true,
    permissionsFor: () => ({ has: () => true }),
    send: async payload => { ch.got.push(payload); return { id: `${id}-m`, url: `https://discord.com/channels/${gid}/${id}/1`, edit: async () => {}, delete: async () => {} }; },
    messages: { fetch: async () => null }
  };
  return ch;
}
const chans = new Map([['L1', channel('L1')], ['L2', channel('L2')], ['SHOP', channel('SHOP')], ['STORE', channel('STORE')]]);
const roles = new Map([['RP', { id: 'RP', name: 'Panels', managed: false, members: { size: 2 } }], ['RA', { id: 'RA', name: 'All', managed: false, members: { size: 1 } }]]);
const me = { id: 'BOT', nickname: null, permissions: { has: () => true }, setNickname: async () => {} };
const guild = {
  id: 'G', name: 'Moonveil', ownerId: 'CROWN', premiumTier: 0, members: { me },
  channels: { cache: chans, fetch: async id => chans.get(id) || null },
  roles: { cache: roles, everyone: { id: 'G' } },
  emojis: { fetch: async () => new Map() }
};
const client = {
  user: { id: 'BOT', username: 'bunny', setUsername: async () => {}, setAvatar: async () => {}, setPresence: () => {} },
  guilds: { cache: new Map([['G', guild]]) },
  channels: { fetch: async id => chans.get(id) || null }
};
guild.client = client;
context.run('G', () => db.updateSettings({ staffRoles: { RP: ['panels'], RA: ['all'] }, storageChannelId: 'STORE' }));

// one click / menu pick / pop-up: kind = button | menu | chmenu | rolemenu | modal
function act(customId, { user = OWNER, roleIds = [], kind = 'button', values = [], fields = {}, files = {}, inPanel = true } = {}) {
  const calls = [];
  const i = {
    customId, values, client, guild, guildId: 'G', channelId: 'C', locale: 'th',
    user: { id: user, username: `u${user}`, tag: `u${user}` },
    member: { roles: { cache: new Map(roleIds.map(r => [r, roles.get(r)])) } },
    message: { flags: { has: f => inPanel && f === MessageFlags.Ephemeral } },
    deferred: false, replied: false,
    isButton: () => kind === 'button',
    isModalSubmit: () => kind === 'modal',
    isAnySelectMenu: () => kind.endsWith('menu'),
    isStringSelectMenu: () => kind === 'menu',
    isChannelSelectMenu: () => kind === 'chmenu',
    isRoleSelectMenu: () => kind === 'rolemenu',
    isMessageComponent: () => kind !== 'modal',
    isFromMessage: () => true,
    isChatInputCommand: () => false,
    isRepliable: () => true,
    inGuild: () => true,
    fields: {
      getTextInputValue: id => { if (!(id in fields)) throw new Error(`no field ${id}`); return fields[id]; },
      getStringSelectValues: id => fields[id] || [],
      getUploadedFiles: id => (files[id] ? new Map(files[id].map((f, n) => [String(n), f])) : null)
    },
    reply: async p => { i.replied = true; calls.push(['reply', p]); },
    update: async p => { i.replied = true; calls.push(['update', p]); },
    showModal: async m => { calls.push(['modal', m]); },
    deferUpdate: async () => { i.deferred = true; calls.push(['deferUpdate']); },
    deferReply: async () => { i.deferred = true; calls.push(['deferReply']); },
    editReply: async p => { calls.push(['edit', p]); },
    followUp: async p => { calls.push(['followUp', p]); }
  };
  i.calls = calls;
  return i;
}
const run = async i => { await context.run('G', () => panel.handle(i)); return i; };
// the last screen or message the click answered with
const answer = i => [...i.calls].reverse().find(c => c[0] !== 'deferUpdate' && c[0] !== 'deferReply');
const json = x => (x && typeof x.toJSON === 'function' ? x.toJSON() : x);
// every component (buttons, menus, pop-up fields) inside a payload or a modal, as API JSON
function parts(payload) {
  const out = [];
  const walk = c => {
    if (!c) return;
    c = json(c);
    if (c.custom_id) out.push(c);
    for (const k of ['components', 'component']) {
      const v = c[k];
      if (Array.isArray(v)) v.forEach(walk); else if (v) walk(v);
    }
  };
  (payload.components || []).forEach(walk);
  return out;
}
const ids = payload => parts(payload).map(c => c.custom_id);
const field = (modal, id) => parts(json(modal)).find(c => c.custom_id === id);
const text = p => [p.content || '', ...(p.embeds || []).map(e => JSON.stringify(json(e)))].join('\n');
const image = (name = 'qr.png', size = 1000) => ({ url: `https://cdn.example/${name}`, name, size, contentType: 'image/png' });

// ---------- the tests ----------
test('home lists only allowed sections', async () => {
  const staffI = await run(act('cp:home', { user: 'u-panels', roleIds: ['RP'] }));
  const secs = ids(answer(staffI)[1]).filter(x => x.startsWith('cp:sec:')).sort();
  assert.deepEqual(secs, ['cp:sec:find', 'cp:sec:post', 'cp:sec:text']);
  const ownerI = await run(act('cp:home'));
  assert.equal(ids(answer(ownerI)[1]).filter(x => x.startsWith('cp:sec:')).length, 8);
});

test('the pinned button opens a new private panel; inside a private panel it updates in place', async () => {
  const pinned = await run(act('cp:home', { inPanel: false }));
  const [how, payload] = answer(pinned);
  assert.equal(how, 'reply');
  assert.equal(payload.flags, MessageFlags.Ephemeral);
  const inside = await run(act('cp:home'));
  assert.equal(answer(inside)[0], 'update');
  const pin = panel.pinnedMessage('th');
  assert.deepEqual(ids(pin), ['cp:home']);
});

test('every cp id the panel builds is a staff id', async () => {
  const p = context.run('G', () => db.createProduct({ name: 'Pack', price: 25, category: 'addon', mode: 'repeat', description: 'd', link: 'https://x.y/f' }));
  const screens = [
    act('cp:home'), act('cp:sec:text'), act('cp:text:pick', { kind: 'menu', values: ['shop'] }), act('cp:text:view:product:en'),
    act('cp:sec:find'), act('cp:find:pick', { kind: 'menu', values: ['se.notSet'] }), act('cp:sec:rooms'), act('cp:rooms:p:2'),
    act('cp:sec:pay'), act('cp:sec:prod'), act(`cp:prod:view:${p.id}`), act(`cp:prod:del:${p.id}`), act('cp:sec:post'),
    act('cp:post:kind', { kind: 'menu', values: ['shop'] }), act('cp:sec:roles'), act('cp:role:pick', { kind: 'rolemenu', values: ['RP'] }),
    act('cp:sec:shop'), act('cp:shop:main'), act('cp:text:edit:receipt:th'), act('cp:text:img:shop'), act('cp:find:ask'),
    act('cp:find:edit:se.notSet:th'), act('cp:pay:add'), act(`cp:prod:edit:${p.id}`), act(`cp:prod:file:${p.id}`), act('cp:prod:new'),
    act('cp:shop:names'), act('cp:shop:cap'), act('cp:cat:home'), act('cp:cat:view:skin'), act('cp:cat:add'),
    act('cp:cat:name:skin'), act('cp:cat:img:skin'), act('cp:shop:wipe'),
    act('cp:shop:pts'), act('cp:shop:ptspick', { kind: 'usermenu', values: ['300000000000000009'] }), act('cp:shop:ptsadd:300000000000000009')
  ];
  const seen = [];
  for (const i of screens) {
    await run(i);
    const [how, payload] = answer(i);
    assert.ok(how !== 'reply' || payload.flags === MessageFlags.Ephemeral, `${i.customId} answered in public`);
    const kind = how === 'modal' ? 'modal' : null;
    const list = kind ? [json(payload).custom_id] : parts(payload).map(c => c.custom_id);
    assert.equal(new Set(list).size, list.length, `${i.customId}: two components share an id`);
    for (const id of list) {
      assert.ok(id.length <= 100, id);
      seen.push([kind || 'screen', id]);
    }
  }
  assert.ok(seen.length > 60, `saw ${seen.length}`);
  for (const [kind, id] of seen) {
    assert.match(id, /^cp:/, id);
    if (kind === 'modal') assert.ok(P.STAFF_IDS.modal.test(id), id);
    else assert.ok(P.STAFF_IDS.button.test(id) && P.STAFF_IDS.menu.test(id), id);
  }
});

test('text edit opens a pop-up pre-filled with the current text', async () => {
  context.run('G', () => TPL.set('receipt', 'ขอบคุณ {สินค้า}', 'th'));
  const i = await run(act('cp:text:edit:receipt:th'));
  const [how, modal] = answer(i);
  assert.equal(how, 'modal');
  assert.equal(json(modal).custom_id, 'cp:text:save:receipt:th');
  assert.equal(field(modal, 'f_text').value, 'ขอบคุณ {สินค้า}');
});

test('text save stores per server and answers with a preview', async () => {
  const i = await run(act('cp:text:save:shop:th', { kind: 'modal', fields: { f_text: 'ยินดีต้อนรับสู่ {ร้าน} {แปลก}' } }));
  const [how, payload] = answer(i);
  assert.equal(how, 'edit');
  assert.equal(context.run('G', () => TPL.get('shop', 'th')), 'ยินดีต้อนรับสู่ {ร้าน} {แปลก}');
  assert.notEqual(context.run('G2', () => TPL.get('shop', 'th')), 'ยินดีต้อนรับสู่ {ร้าน} {แปลก}');
  assert.match(text(payload), /ยินดีต้อนรับสู่/);
  assert.match(payload.content, /\{แปลก\}/);
});

test('find: query pop-up → menu of matches', async () => {
  const ask = await run(act('cp:find:ask'));
  assert.equal(json(answer(ask)[1]).custom_id, 'cp:find:q');
  const q = I.fileText('se.notSet', 'th').replace(/\*/g, '');
  const i = await run(act('cp:find:q', { kind: 'modal', fields: { f_q: q } }));
  const menu = parts(answer(i)[1]).find(c => c.custom_id === 'cp:find:pick');
  assert.ok(menu, 'no menu of matches');
  assert.ok(menu.options.some(o => o.value === 'se.notSet'));
  assert.ok(menu.options.length <= 25);
});

test('find: saving a text longer than its slot is refused', async () => {
  const long = 'x'.repeat(300);
  const i = await run(act('cp:find:save:se.notSet:th', { kind: 'modal', fields: { f_text: long } }));
  assert.match(answer(i)[1].content, /⚠️/);
  assert.equal(context.run('G', () => I.t('se.notSet', null, 'th')), I.fileText('se.notSet', 'th'));
  const ok = await run(act('cp:find:save:se.notSet:th', { kind: 'modal', fields: { f_text: 'ยังไม่ได้ตั้งเลย' } }));
  assert.match(answer(ok)[1].content, /✅/);
  assert.equal(context.run('G', () => I.t('se.notSet', null, 'th')), 'ยังไม่ได้ตั้งเลย');
  assert.equal(context.run('G2', () => I.t('se.notSet', null, 'th')), I.fileText('se.notSet', 'th'));
});

test("rooms page shows this server's current rooms as defaults", async () => {
  context.run('G', () => db.updateSettings({ logChannelId: 'L1' }));
  const i = await run(act('cp:sec:rooms'));
  const sel = parts(answer(i)[1]).find(c => c.custom_id === 'cp:room:set:logChannelId');
  assert.deepEqual(sel.default_values, [{ id: 'L1', type: 'channel' }]);
  assert.equal(sel.min_values, 0);
});

test('picking a room saves it for this server only; picking none clears it', async () => {
  await run(act('cp:room:set:reviewChannelId', { kind: 'chmenu', values: ['L2'] }));
  assert.equal(context.run('G', () => db.getSettings().reviewChannelId), 'L2');
  assert.equal(context.run('G2', () => db.getSettings().reviewChannelId), null);
  await run(act('cp:room:set:reviewChannelId', { kind: 'chmenu', values: [] }));
  assert.equal(context.run('G', () => db.getSettings().reviewChannelId), null);
});

test('pay add with 5 methods is refused', async () => {
  const five = [1, 2, 3, 4, 5].map(n => ({ name: `M${n}`, detail: null, file: { channelId: 'STORE', messageId: `m${n}`, name: 'qr.png' } }));
  context.run('G', () => db.updateSettings({ payMethods: five }));
  const i = await run(act('cp:pay:addm', { kind: 'modal', fields: { f_name: 'ใหม่', f_detail: '' }, files: { f_file: [image()] } }));
  assert.match(answer(i)[1].content, new RegExp(I.t('pm.max', null, 'th').slice(0, 12)));
  assert.equal(context.run('G', () => db.getSettings().payMethods.length), 5);
});

test('roles section refused for non-owner', async () => {
  const i = await run(act('cp:sec:roles', { user: 'u-all', roleIds: ['RA'] }));
  const [how, payload] = answer(i);
  assert.equal(how, 'reply');
  assert.ok(!ids(payload).includes('cp:role:pick'));
  const set = await run(act('cp:role:set:RP', { user: 'u-all', roleIds: ['RA'], kind: 'menu', values: ['all'] }));
  assert.equal(answer(set)[0], 'reply');
  assert.deepEqual(context.run('G', () => db.getSettings().staffRoles.RP), ['panels']);
});

test('the owner sets a role permission from the menu, current ones pre-selected', async () => {
  const pick = await run(act('cp:role:pick', { kind: 'rolemenu', values: ['RP'] }));
  const menu = parts(answer(pick)[1]).find(c => c.custom_id === 'cp:role:set:RP');
  assert.deepEqual(menu.options.filter(o => o.default).map(o => o.value), ['panels']);
  await run(act('cp:role:set:RP', { kind: 'menu', values: ['panels', 'products'] }));
  assert.deepEqual(context.run('G', () => db.getSettings().staffRoles.RP), ['panels', 'products']);
});

test('product edit pop-up pre-filled', async () => {
  const p = context.run('G', () => db.createProduct({ name: 'Skin A', price: 40, category: 'skin', mode: 'repeat', description: 'สวย', version: '1.21', link: 'https://x.y/a' }));
  const i = await run(act(`cp:prod:edit:${p.id}`));
  const modal = answer(i)[1];
  assert.equal(json(modal).custom_id, `cp:prod:editm:${p.id}`);
  assert.equal(field(modal, 'f_name').value, 'Skin A');
  assert.equal(field(modal, 'f_price').value, '40');
  assert.equal(field(modal, 'f_desc').value, 'สวย');
  assert.equal(field(modal, 'f_version').value, '1.21');
});

test('price must be a whole number 0..1000000', async () => {
  const p = context.run('G', () => db.createProduct({ name: 'Model B', price: 10, category: 'model', mode: 'repeat', description: '', link: 'https://x.y/b' }));
  const send = price => run(act(`cp:prod:editm:${p.id}`, { kind: 'modal', fields: { f_name: 'Model B', f_price: price, f_desc: '', f_version: '', f_rights: '' } }));
  for (const bad of ['12.5', '-1', '1000001', 'abc', '']) {
    const i = await send(bad);
    assert.match(answer(i)[1].content, /⚠️/, bad);
    assert.equal(db.getProduct(p.id).price, 10, bad);
  }
  await send('0');
  assert.equal(db.getProduct(p.id).price, 0);
  await send('1000000');
  assert.equal(db.getProduct(p.id).price, 1000000);
});

test('new product: two pop-ups, then a room, then it is posted', async () => {
  const one = await run(act('cp:prod:new1', { kind: 'modal', fields: { f_name: 'Particle C', f_price: '15', f_version: '', f_cat: ['particle'], f_mode: ['repeat'] } }));
  assert.ok(ids(answer(one)[1]).includes('cp:prod:new2'));
  const two = await run(act('cp:prod:new2', {}));
  assert.equal(json(answer(two)[1]).custom_id, 'cp:prod:new2m');
  const three = await run(act('cp:prod:new2m', { kind: 'modal', fields: { f_desc: 'เอฟเฟกต์', f_rights: '', f_link: 'https://x.y/c' } }));
  assert.ok(ids(answer(three)[1]).includes('cp:prod:newch'));
  const before = chans.get('SHOP').got.length;
  const post = await run(act('cp:prod:newch', { kind: 'chmenu', values: ['SHOP'] }));
  assert.equal(chans.get('SHOP').got.length, before + 1);
  const made = db.listProducts().find(x => x.name === 'Particle C');
  assert.ok(made);
  assert.equal(made.price, 15);
  assert.equal(made.category, 'particle');
  assert.match(answer(post)[1].content, /✅/);
});

test('picking a new bot-command room posts the panel button there once', async () => {
  chans.set('CMD', channel('CMD'));
  await run(act('cp:room:set:commandChannelId', { kind: 'chmenu', values: ['CMD'] }));
  assert.equal(context.run('G', () => db.getSettings().commandChannelId), 'CMD');
  assert.equal(chans.get('CMD').got.length, 1);
  assert.deepEqual(ids(chans.get('CMD').got[0]), ['cp:home']);
  await run(act('cp:room:set:commandChannelId', { kind: 'chmenu', values: ['CMD'] }));
  assert.equal(chans.get('CMD').got.length, 1, 'picking the same room again posts nothing');
});

test('a product with no category or sale type still opens', async () => {
  const p = context.run('G', () => db.createProduct({ name: 'Old', price: 1, link: 'https://x.y/o' }));
  const i = await run(act(`cp:prod:view:${p.id}`));
  const [how, payload] = answer(i);
  assert.equal(how, 'update');
  assert.ok(payload.embeds[0].toJSON().fields.every(f => typeof f.value === 'string' && f.value.length > 0));
});

test('someone with no staff permission is told so in words, not "STAFF"', async () => {
  const replies = [];
  const i = { user: { id: 'nobody' }, locale: 'th', deferred: false, replied: false, reply: async p => replies.push(p), followUp: async p => replies.push(p) };
  await P.denied(i, P.STAFF);
  assert.ok(!replies[0].content.includes('STAFF'), replies[0].content);
});

// ---------- 2.7: categories ----------
test('categories: the product list opens the category screen, which lists every category', async () => {
  const list = await run(act('cp:sec:prod'));
  assert.ok(ids(answer(list)[1]).includes('cp:cat:home'));
  const i = await run(act('cp:cat:home'));
  const payload = answer(i)[1];
  assert.match(text(payload), /สกิน/);
  const menu = parts(payload).find(c => c.custom_id === 'cp:cat:pick');
  assert.equal(menu.options.length, CAT.keys().length);
});

test('categories: add with a pop-up, then rename, then delete', async () => {
  const modal = answer(await run(act('cp:cat:add')))[1];
  assert.equal(json(modal).custom_id, 'cp:cat:addm');
  assert.ok(field(modal, 'f_th') && field(modal, 'f_en'));
  const added = await run(act('cp:cat:addm', { kind: 'modal', fields: { f_th: 'งานหมา', f_en: '' } }));
  const key = CAT.keys().find(k => CAT.label(k, 'th') === 'งานหมา');
  assert.ok(key, 'the category was added');
  assert.match(text(answer(added)[1]), /งานหมา/);
  const renameModal = answer(await run(act(`cp:cat:name:${key}`)))[1];
  assert.equal(field(renameModal, 'f_th').value, 'งานหมา');
  await run(act(`cp:cat:namem:${key}`, { kind: 'modal', fields: { f_th: 'คลังงานหมา', f_en: 'Dog works' } }));
  assert.equal(CAT.label(key, 'en'), 'Dog works');
  await run(act(`cp:cat:del:${key}`));
  assert.equal(CAT.has(key), false);
});

test('categories: a bad name is refused and nothing is added', async () => {
  const before = CAT.keys().length;
  const i = await run(act('cp:cat:addm', { kind: 'modal', fields: { f_th: '   ', f_en: '' } }));
  assert.equal(CAT.keys().length, before);
  assert.match(answer(i)[1].content, /⚠️/);
});

test('categories: one with products cannot be deleted (button off, click refused)', async () => {
  const p = context.run('G', () => db.createProduct({ name: 'Fig', price: 5, category: 'figure', mode: 'repeat', link: 'https://x.y/f' }));
  const view = answer(await run(act('cp:cat:view:figure')))[1];
  assert.equal(parts(view).find(c => c.custom_id === 'cp:cat:del:figure').disabled, true);
  const i = await run(act('cp:cat:del:figure'));
  assert.equal(CAT.has('figure'), true);
  assert.match(answer(i)[1].content, /⚠️/);
  context.run('G', () => db.deleteProduct(p.id));
});

test('categories: a cover picture is kept in the storage room', async () => {
  const before = chans.get('STORE').got.length;
  await run(act('cp:cat:imgm:particle', { kind: 'modal', files: { f_file: [image('cover.png')] } }));
  assert.equal(chans.get('STORE').got.length, before + 1);
  assert.equal(CAT.get('particle').image.name, 'cover.png');
  await run(act('cp:cat:noimg:particle'));
  assert.equal(CAT.get('particle').image, null);
});

test('categories: staff without the products permission are refused', async () => {
  roles.set('RV', { id: 'RV', name: 'Viewer', managed: false, members: { size: 1 } });
  context.run('G', () => db.updateSettings({ staffRoles: { ...db.getSettings().staffRoles, RV: ['panels'] } }));
  const before = CAT.keys().length;
  for (const id of ['cp:cat:home', 'cp:cat:add', 'cp:cat:del:cmh']) {
    const i = await run(act(id, { user: 'u-viewer', roleIds: ['RV'] }));
    const [how, payload] = answer(i);
    assert.notEqual(how, 'modal', id);
    assert.ok(!ids(payload).some(x => x.startsWith('cp:cat:')), id);
    assert.match(payload.content, new RegExp(I.t('perm.denied', { what: '' }, 'th').trim().slice(0, 8)), id);
  }
  assert.equal(CAT.keys().length, before);
  assert.equal(CAT.has('cmh'), true);
});

test('the new-product pop-up lists the categories the owner made', async () => {
  const r = context.run('G', () => CAT.add({ th: 'ปลาตีนอ่อน' }));
  const modal = answer(await run(act('cp:prod:new')))[1];
  const menu = field(modal, 'f_cat');
  assert.ok(menu.options.some(o => o.value === r.key && o.label === 'ปลาตีนอ่อน'));
  context.run('G', () => CAT.remove(r.key));
});

// ---------- 2.7: forum rooms ----------
const { ChannelType } = require('discord.js');
test('the new-product room picker also offers forum rooms', async () => {
  await run(act('cp:prod:new1', { kind: 'modal', fields: { f_name: 'Forum item', f_price: '5', f_version: '', f_cat: ['skin'], f_mode: ['repeat'] } }));
  const screen = answer(await run(act('cp:prod:new2m', { kind: 'modal', fields: { f_desc: '', f_rights: '', f_link: 'https://x.y/z' } })))[1];
  const pick = parts(screen).find(c => c.custom_id === 'cp:prod:newch');
  assert.ok(pick.channel_types.includes(ChannelType.GuildForum));
  assert.ok(pick.channel_types.includes(ChannelType.GuildText));
});

test('renaming a category in the panel renames the forum posts made for it', async () => {
  const thread = {
    id: 'TH1', parentId: 'FORUM', name: 'สกิน', archived: false,
    setArchived: async v => { thread.archived = v; }, setName: async v => { thread.name = v; },
    fetchStarterMessage: async () => ({ edit: async () => {} })
  };
  chans.set('TH1', thread);
  context.run('G', () => db.updateSettings({ forumPosts: { FORUM: { skin: 'TH1' } } }));
  const i = await run(act('cp:cat:namem:skin', { kind: 'modal', fields: { f_th: 'สกินใหม่', f_en: '' } }));
  assert.equal(thread.name, 'สกินใหม่');
  assert.match(answer(i)[1].content, /✅/);
  chans.delete('TH1');
});

test('deleting a category in the panel forgets its forum posts', async () => {
  const r = context.run('G', () => require('../src/categories.js').add({ th: 'ชั่วคราว' }));
  context.run('G', () => db.updateSettings({ forumPosts: { FORUM: { [r.key]: 'THX' } } }));
  await run(act(`cp:cat:del:${r.key}`));
  assert.equal(context.run('G', () => db.getSettings().forumPosts).FORUM[r.key], undefined);
});

// ---------- 2.7: clearing a member ----------
test('clearing a member: pick → what will be removed → confirm, then it is gone', async () => {
  db.changePoints('u-test', 40, 'admin_add');
  const shopScreen = answer(await run(act('cp:sec:shop')))[1];
  assert.ok(ids(shopScreen).includes('cp:shop:wipe'));
  const pickScreen = answer(await run(act('cp:shop:wipe')))[1];
  const picker = parts(pickScreen).find(c => c.custom_id === 'cp:shop:wipepick');
  assert.equal(picker.type, 5, 'a member picker');
  const confirm = answer(await run(act('cp:shop:wipepick', { kind: 'usermenu', values: ['u-test'] })))[1];
  assert.match(text(confirm), /40/);
  assert.ok(ids(confirm).includes('cp:shop:wipeok:u-test'));
  assert.equal(db.getWallet('u-test').points, 40, 'nothing removed before the confirm');
  const done = await run(act('cp:shop:wipeok:u-test'));
  assert.equal(db.getWallet('u-test').points, 0);
  assert.equal(db.getLedger({ userId: 'u-test' }).length, 0);
  assert.match(answer(done)[1].content, /✅/);
});

test('clearing a member is for the shop owner only, even with the "all" staff role', async () => {
  db.changePoints('u-keep', 9, 'admin_add');
  for (const id of ['cp:shop:wipe', 'cp:shop:wipeok:u-keep']) {
    const i = await run(act(id, { user: 'u-all', roleIds: ['RA'] }));
    assert.ok(!ids(answer(i)[1]).includes('cp:shop:wipepick'), id);
  }
  assert.equal(db.getWallet('u-keep').points, 9);
  const own = answer(await run(act('cp:sec:shop', { user: 'u-all', roleIds: ['RA'] })))[1];
  assert.equal(parts(own).find(c => c.custom_id === 'cp:shop:wipe').disabled, true);
});

test('picking a member with nothing to clear says so and offers no confirm', async () => {
  const i = await run(act('cp:shop:wipepick', { kind: 'usermenu', values: ['u-empty'] }));
  assert.ok(!ids(answer(i)[1]).includes('cp:shop:wipeok:u-empty'));
});

// ---------- 2.7: where the buyer-rights lines come from ----------
test('a text using {สิทธิ์ผู้ซื้อ} links to the buyer-rights text and says where those lines come from', async () => {
  const receipt = answer(await run(act('cp:text:view:receipt:th')))[1];
  assert.ok(ids(receipt).includes('cp:text:view:rights:th'));
  assert.match(text(receipt), new RegExp(I.t('cp.t.rightsFrom', null, 'th').slice(0, 12)));
  const rights = answer(await run(act('cp:text:view:rights:th')))[1];
  assert.ok(!ids(rights).includes('cp:text:view:rights:th'));
  const en = answer(await run(act('cp:text:view:shop:en')))[1];
  assert.ok(ids(en).includes('cp:text:view:rights:en'), 'the link keeps the language');
});

test('renaming a built-in category shows its English name, so saving the Thai name keeps it', async () => {
  const modal = answer(await run(act('cp:cat:name:cmh')))[1];
  assert.equal(field(modal, 'f_th').value, 'คมช');
  assert.equal(field(modal, 'f_en').value, 'CMH');
  await run(act('cp:cat:namem:cmh', { kind: 'modal', fields: { f_th: 'คมช ใหม่', f_en: field(modal, 'f_en').value } }));
  assert.equal(CAT.label('cmh', 'en'), 'CMH');
  const own = context.run('G', () => CAT.add({ th: 'ไทยล้วน' }));
  const m2 = answer(await run(act(`cp:cat:name:${own.key}`)))[1];
  assert.equal(field(m2, 'f_en').value, undefined, 'no English name of its own: the box stays empty');
});

// ---------- 2.7.1: the product forum of a server ----------
// a forum room: threads.create makes a category post that keeps what is sent to it
function forumChan(id) {
  const f = {
    id, guildId: 'G', name: id, type: ChannelType.GuildForum, availableTags: [], flags: { has: () => false },
    isTextBased: () => false, permissionsFor: () => ({ has: () => true }), posts: [],
    threads: {
      create: async opts => {
        const th = channel(`${id}-T${f.posts.length + 1}`);
        th.parentId = id; th.isThread = () => true; th.name = opts.name;
        await th.send(opts.message);
        f.posts.push(th);
        chans.set(th.id, th);
        return th;
      }
    }
  };
  chans.set(id, f);
  return f;
}
const newDraft = name => run(act('cp:prod:new1', { kind: 'modal', fields: { f_name: name, f_price: '5', f_version: '', f_cat: ['skin'], f_mode: ['repeat'] } }))
  .then(() => run(act('cp:prod:new2m', { kind: 'modal', fields: { f_desc: '', f_rights: '', f_link: 'https://x.y/z' } })));
const setForum = id => context.run('G', () => db.updateSettings({ productForumId: id }));

test('with a product forum set, step 3 asks nothing: one button posts into the category post', async () => {
  const f = forumChan('PF1');
  setForum('PF1');
  const screen = answer(await newDraft('Forum A'))[1];
  assert.ok(ids(screen).includes('cp:prod:newgo'));
  assert.ok(!ids(screen).includes('cp:prod:newch'), 'no room to pick');
  assert.match(text(screen), /PF1/, 'says where it goes');
  const done = answer(await run(act('cp:prod:newgo')))[1];
  assert.match(done.content, /✅/);
  const made = db.listProducts().find(x => x.name === 'Forum A');
  assert.equal(made.post.channelId, f.posts[0].id);
  assert.equal(f.posts[0].got.length, 2, 'category header + the product');
});

test('with no product forum, a forum picked in step 3 is remembered for next time', async () => {
  setForum(null);
  const screen = answer(await newDraft('Forum B'))[1];
  assert.ok(ids(screen).includes('cp:prod:newch'));
  assert.ok(ids(screen).includes('cp:rooms:forum:prod'), 'offers to make the forum');
  forumChan('PF2');
  await run(act('cp:prod:newch', { kind: 'chmenu', values: ['PF2'] }));
  assert.equal(context.run('G', () => db.getSettings().productForumId), 'PF2');
  setForum(null);
  await newDraft('Plain C');
  await run(act('cp:prod:newch', { kind: 'chmenu', values: ['SHOP'] }));
  assert.equal(context.run('G', () => db.getSettings().productForumId), null, 'a normal room is not remembered');
});

test('the bot makes the product forum from step 3, then step 3 has the one button', async () => {
  setForum(null);
  await newDraft('Forum D');
  guild.channels.create = async () => forumChan('PF3');
  const i = await run(act('cp:rooms:forum:prod'));
  assert.equal(context.run('G', () => db.getSettings().productForumId), 'PF3');
  assert.ok(ids(answer(i)[1]).includes('cp:prod:newgo'));
  delete guild.channels.create;
});

test('rooms page 3: the product forum picker takes forum rooms only, and can make one', async () => {
  const page = answer(await run(act('cp:rooms:p:3')))[1];
  const pick = parts(page).find(c => c.custom_id === 'cp:room:set:productForumId');
  assert.deepEqual(pick.channel_types, [ChannelType.GuildForum]);
  assert.ok(ids(page).includes('cp:rooms:forum'));
  forumChan('PF4');
  await run(act('cp:room:set:productForumId', { kind: 'chmenu', values: ['PF4'] }));
  assert.equal(context.run('G', () => db.getSettings().productForumId), 'PF4');
});

test('a product posted in a normal room can be moved into the product forum', async () => {
  const f = forumChan('PF5');
  setForum('PF5');
  const p = db.listProducts().find(x => x.name === 'Plain C');
  const view = answer(await run(act(`cp:prod:view:${p.id}`)))[1];
  assert.ok(ids(view).includes(`cp:prod:move:${p.id}`));
  const moved = answer(await run(act(`cp:prod:move:${p.id}`)))[1];
  assert.match(moved.content, /✅/);
  assert.equal(db.getProduct(p.id).post.channelId, f.posts[0].id);
  setForum(null);
  const none = answer(await run(act(`cp:prod:view:${p.id}`)))[1];
  assert.ok(!ids(none).includes(`cp:prod:move:${p.id}`), 'no product forum: no move button');
});

test('rooms page 3: one button moves the products posted in this server into the product forum', async () => {
  const shop = require('../src/features/shop.js');
  const room = channel('PLAIN9');
  const sent = new Map();
  room.send = async () => {
    const m = { id: `PLAIN9-${sent.size + 1}`, channelId: 'PLAIN9', attachments: new Map(), url: 'https://discord.com/channels/G/PLAIN9/1' };
    m.edit = async () => m; m.delete = async () => { sent.delete(m.id); };
    sent.set(m.id, m);
    return m;
  };
  room.messages = { fetch: async id => sent.get(id) || null };
  chans.set('PLAIN9', room);
  const made = await context.run('G', () => shop.createAndPost(client, {
    userId: OWNER, guild, channel: room, fields: { name: 'Bulk P', price: 5, category: 'skin', mode: 'repeat', description: 'd' }, link: 'https://x.y/z', lang: 'th'
  }));
  const f = forumChan('PF9');
  setForum(null);
  const btn = page => parts(page).find(c => c.custom_id === 'cp:rooms:moveall');
  assert.ok(btn(answer(await run(act('cp:rooms:p:3')))[1]).disabled, 'no product forum: nothing to move into');
  setForum('PF9');
  assert.ok(!btn(answer(await run(act('cp:rooms:p:3')))[1]).disabled);
  const done = answer(await run(act('cp:rooms:moveall')))[1];
  assert.match(done.content, /✅/);
  assert.equal(db.getProduct(made.product.id).post.channelId, f.posts[0].id);
  setForum(null);
});

test('rooms page 2: the file room picker takes a forum too, and one button moves the file room into a forum', async () => {
  const page = answer(await run(act('cp:rooms:p:2')))[1];
  const pick = parts(page).find(c => c.custom_id === 'cp:room:set:storageChannelId');
  assert.deepEqual([...pick.channel_types].sort(), [ChannelType.GuildText, ChannelType.GuildForum].sort());
  const btn = parts(page).find(c => c.custom_id === 'cp:rooms:storeforum');
  assert.ok(btn && !btn.disabled, 'the file room is a text room: the button can be pressed');
  const sf = forumChan('SFP');
  guild.channels.create = async () => sf;
  guild.roles.everyone = { id: 'G' };
  const done = answer(await run(act('cp:rooms:storeforum')))[1];
  assert.match(done.content, /✅/);
  assert.equal(context.run('G', () => db.getSettings().storageChannelId), 'SFP');
  const after = answer(await run(act('cp:rooms:p:2')))[1];
  assert.ok(parts(after).find(c => c.custom_id === 'cp:rooms:storeforum').disabled, 'already a forum');
  context.run('G', () => db.updateSettings({ storageChannelId: 'STORE' }));
  delete guild.channels.create;
});

test('rooms page 3: picking a category moves the bot rooms there', async () => {
  const page = answer(await run(act('cp:rooms:p:3')))[1];
  const pick = parts(page).find(c => c.custom_id === 'cp:rooms:cat');
  assert.deepEqual(pick.channel_types, [ChannelType.GuildCategory]);
  const cat = channel('CATP');
  cat.type = ChannelType.GuildCategory;
  chans.set('CATP', cat);
  const l1 = chans.get('L1');
  l1.setParent = async (v, o) => { l1.parentId = v; l1.parentOpts = o; return l1; };
  context.run('G', () => db.updateSettings({ logChannelId: 'L1' }));
  const done = answer(await run(act('cp:rooms:cat', { kind: 'chmenu', values: ['CATP'] })))[1];
  assert.match(done.content, /✅/);
  assert.equal(l1.parentId, 'CATP');
  assert.equal(l1.parentOpts.lockPermissions, false);
});

test('a new-product draft belongs to the server it was started in', async () => {
  await run(act('cp:prod:new1', { kind: 'modal', fields: { f_name: 'Draft G', f_price: '5', f_version: '', f_cat: ['skin'], f_mode: ['repeat'] } }));
  const other = act('cp:prod:new2');
  other.guildId = 'G2';
  other.guild = { ...guild, id: 'G2' };
  await context.run('G2', () => panel.handle(other));
  assert.notEqual(answer(other)[0], 'modal', 'the draft from the other server is not picked up');
  assert.match(text(answer(other)[1]), new RegExp(I.t('cp.pr.draftGone', null, 'th').slice(0, 10)));
  const same = await run(act('cp:prod:new2'));
  assert.equal(answer(same)[0], 'modal', 'in its own server the draft is still there');
});

test("saving a text used by command choices updates this server's commands", async () => {
  let sent = null;
  guild.commands = { set: async json => { sent = json; } };
  await run(act('cp:find:save:mode.repeat:th', { kind: 'modal', fields: { f_text: 'ขายได้ตลอด' } }));
  await new Promise(r => setImmediate(r));
  assert.ok(sent, 'the commands were sent again');
  assert.match(JSON.stringify(sent), /ขายได้ตลอด/);
  sent = null;
  await run(act('cp:find:save:shop.btn.home:th', { kind: 'modal', fields: { f_text: 'กลับบ้าน' } }));
  await new Promise(r => setImmediate(r));
  assert.equal(sent, null, 'other texts do not touch the commands');
  delete guild.commands;
});

// ---------- 2.7.6: "update all panels" ----------
test('the panel screen: "update all panels" works with no storefront room and says what it found', async () => {
  context.run('G', () => db.updateSettings({ storefront: null, panels: [] }));
  const screen = await run(act('cp:sec:post'));
  const btn = parts(answer(screen)[1]).find(c => c.custom_id === 'cp:post:sync');
  assert.ok(btn && !btn.disabled, 'the button is on');
  const i = await run(act('cp:post:sync'));
  const said = text(answer(i)[1]);
  assert.match(said, /ไม่เจอแผง/);
  assert.match(said, /บอทเวอร์ชัน \d+\.\d+\.\d+/);
});

test('a panel text screen has a button that updates the posted panels; other texts do not', async () => {
  const view = await run(act('cp:text:view:shop:th'));
  assert.ok(ids(answer(view)[1]).includes('cp:text:panels:shop'));
  const receipt = await run(act('cp:text:view:receipt:th'));
  assert.ok(!ids(answer(receipt)[1]).some(id => id.startsWith('cp:text:panels')));
  const i = await run(act('cp:text:panels:shop', { user: '100000000000000777', roleIds: ['RA'] }));
  const [how, payload] = answer(i);
  assert.notEqual(how, 'modal');
  assert.match(text(payload), /บอทเวอร์ชัน/);
  assert.ok(ids(payload).includes('cp:text:edit:shop:th'), 'back on the text screen');
});

// ---------- 2.7.6: add / deduct a member's points from the settings screen (instead of the staff cap button) ----------
const pointsOf = uid => context.run('G', () => db.getWallet(uid).points);

test('settings: the staff-cap button is replaced by add/deduct points', async () => {
  const p = answer(await run(act('cp:sec:shop')))[1];
  assert.ok(ids(p).includes('cp:shop:pts'));
  assert.ok(!ids(p).includes('cp:shop:cap'));
  assert.doesNotMatch(text(p), /วงเงินทีมงานต่อครั้ง/);
});

test('add/deduct points: pick a member, see the points, add and deduct with a pop-up; never below zero', async () => {
  const U = '300000000000000001';
  const pick = answer(await run(act('cp:shop:pts')))[1];
  assert.ok(ids(pick).includes('cp:shop:ptspick'));
  const view = answer(await run(act('cp:shop:ptspick', { kind: 'usermenu', values: [U] })))[1];
  assert.ok(ids(view).includes(`cp:shop:ptsadd:${U}`) && ids(view).includes(`cp:shop:ptsdel:${U}`));
  assert.match(text(view), new RegExp(`<@${U}>`));
  const modal = answer(await run(act(`cp:shop:ptsadd:${U}`)))[1];
  assert.ok(field(modal, 'f_amount') && field(modal, 'f_reason'));

  const added = answer(await run(act(`cp:shop:ptsaddm:${U}`, { kind: 'modal', fields: { f_amount: '150', f_reason: 'แจกของขวัญ' } })))[1];
  assert.equal(pointsOf(U), 150);
  assert.match(text(added), /150/);
  assert.ok(ids(added).includes(`cp:shop:ptsdel:${U}`), 'still on the member screen');
  await run(act(`cp:shop:ptsdelm:${U}`, { kind: 'modal', fields: { f_amount: '50', f_reason: '' } }));
  assert.equal(pointsOf(U), 100);
  const poor = answer(await run(act(`cp:shop:ptsdelm:${U}`, { kind: 'modal', fields: { f_amount: '500', f_reason: '' } })))[1];
  assert.equal(pointsOf(U), 100, 'not taken below zero');
  assert.match(text(poor), /หักไม่ได้/);
  const bad = answer(await run(act(`cp:shop:ptsaddm:${U}`, { kind: 'modal', fields: { f_amount: 'abc', f_reason: '' } })))[1];
  assert.equal(pointsOf(U), 100);
  assert.ok(ids(bad).includes(`cp:shop:ptsadd:${U}`));
  const ledger = context.run('G', () => db.getLedger({ limit: 5 })).filter(r => r.userId === U || r.user === U);
  assert.ok(ledger.length >= 2, 'written to the points history like /เงิน');
});

test('add/deduct points: staff with only the points permission can use it, within the limit and not on themselves', async () => {
  roles.set('RM', { id: 'RM', name: 'Points', managed: false, members: { size: 1 } });
  context.run('G', () => db.updateSettings({ staffRoles: { RP: ['panels'], RA: ['all'], RM: ['money_edit'] }, moneyCap: 1000 }));
  const STAFF = '100000000000000555';
  const U = '300000000000000002';
  const home = answer(await run(act('cp:home', { user: STAFF, roleIds: ['RM'] })))[1];
  assert.ok(ids(home).includes('cp:sec:shop'), 'the settings section is shown to them');
  await run(act(`cp:shop:ptsaddm:${U}`, { user: STAFF, roleIds: ['RM'], kind: 'modal', fields: { f_amount: '1000', f_reason: '' } }));
  assert.equal(pointsOf(U), 1000);
  const over = answer(await run(act(`cp:shop:ptsaddm:${U}`, { user: STAFF, roleIds: ['RM'], kind: 'modal', fields: { f_amount: '1001', f_reason: '' } })))[1];
  assert.equal(pointsOf(U), 1000);
  assert.match(text(over), /ครั้งละไม่เกิน/);
  await run(act(`cp:shop:ptsaddm:${STAFF}`, { user: STAFF, roleIds: ['RM'], kind: 'modal', fields: { f_amount: '10', f_reason: '' } }));
  assert.equal(pointsOf(STAFF), 0, 'not on themselves');
  // staff without the permission
  const no = await run(act(`cp:shop:ptsaddm:${U}`, { user: '100000000000000666', roleIds: ['RP'], kind: 'modal', fields: { f_amount: '5', f_reason: '' } }));
  assert.equal(pointsOf(U), 1000);
  assert.notEqual(answer(no)[0], 'update');
  context.run('G', () => db.updateSettings({ staffRoles: { RP: ['panels'], RA: ['all'] }, moneyCap: 5000 }));
});
