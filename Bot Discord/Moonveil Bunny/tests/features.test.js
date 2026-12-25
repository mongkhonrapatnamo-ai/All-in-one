// Feature texts in both languages: every key the code uses exists, English has no left-over Thai,
// guide pages, per-language templates, tickets, admin embeds and Discord's size limits
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');

process.env.MOONVEIL_DB_PATH = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'mv-feat-')), 'db.json');
const db = require('../src/db.js');
// 2.6: settings live per server; with no server context they belong to the main server 'G'
db.applyGuildSplit({ guilds: {}, mainGuildId: 'G' });
const I = require('../src/i18n.js');
const TPL = require('../src/templates.js');
const th = require('../locales/th.json');
const en = require('../locales/en.json');

const SRC = path.join(__dirname, '..', 'src');
const srcFiles = fs.readdirSync(SRC, { recursive: true }).filter(f => f.endsWith('.js')).map(f => path.join(SRC, f));
const asText = v => (Array.isArray(v) ? v.join('\n') : String(v));

test('every locale key written in the code exists in th.json', () => {
  const missing = [];
  for (const f of srcFiles) {
    const s = fs.readFileSync(f, 'utf8');
    for (const m of s.matchAll(/'([a-z][A-Za-z0-9_]*\.[A-Za-z0-9_.]*[A-Za-z0-9_])'/g)) {
      const k = m[1];
      if (/\.(js|json|md|exe|png|gif|jpg|webp|com|app)$/.test(k) || k === 'a.b.c') continue; // file names, comments
      if (th[k] === undefined) missing.push(`${path.basename(f)}: ${k}`);
    }
  }
  assert.deepEqual(missing, []);
});

test('English texts have no Thai left (except {ตัวแปร} names and guide file names)', () => {
  const left = Object.entries(en).filter(([, v]) => {
    const s = asText(v).replace(/\{[^{}\s]+\}/g, '').replace(/วิธีติดตั้ง\.md|เริ่มต้นใช้งาน\.md/g, '');
    return /[฀-๿]/.test(s);
  }).map(([k]) => k);
  assert.deepEqual(left, []);
});

test('pop-up (modal) titles and labels fit Discord (45 characters)', () => {
  const keys = ['tk.title', 'tk.f.kind', 'tk.f.detail', 'tk.f.budget', 'tk.f.deadline', 'tk.priceTitle', 'tk.priceLabel',
    'ct.fHeading', 'ct.fBody', 'ct.annTitle', 'ct.editTitle', 'ct.tplField', 'lock.title', 'lock.label'];
  for (const lang of I.LANGS) {
    for (const k of keys) assert.ok(I.t(k, null, lang).length <= 45, `${lang} ${k} is longer than 45`);
    for (const kind of TPL.KINDS) {
      const title = I.t('ct.editTplTitle', { label: I.t('tpl.' + kind, null, lang), lang: I.t('lang.' + lang, null, lang) }, lang);
      assert.ok(title.length > 0); // the code cuts it to 45
    }
  }
});

test('guide: every page in both languages fits an embed, the menu fits a select', () => {
  const { guidePage, PAGES } = require('../src/features/guide.js');
  assert.ok(Object.keys(PAGES).length <= 25);
  for (const lang of I.LANGS) {
    for (const key of Object.keys(PAGES)) {
      const page = guidePage(key, lang);
      const e = page.embeds[0].toJSON();
      assert.ok(e.description.length > 50 && e.description.length <= 4096, `${lang} ${key}`);
      assert.ok(!e.description.includes('{brand}'), 'brand filled in');
      assert.ok(e.title.length <= 256);
      const opts = page.components[0].toJSON().components[0].options;
      for (const o of opts) assert.ok(o.label.length <= 100 && o.description.length <= 100);
    }
    // unknown page falls back to the first one
    assert.equal(guidePage('nope', lang).embeds[0].toJSON().title, guidePage('start', lang).embeds[0].toJSON().title);
  }
  assert.match(guidePage('start', 'en').embeds[0].toJSON().description, /\/balance/);
  assert.match(guidePage('start', 'th').embeds[0].toJSON().description, /\/เช็คเงิน/);
});

test('templates: Thai and English are edited and reset separately', async () => {
  db.updateSettings({ templates: {} });
  const thDefault = TPL.get('shop', 'th');
  const enDefault = TPL.get('shop', 'en');
  assert.notEqual(thDefault, enDefault);
  TPL.set('shop', 'Hello {ร้าน}', 'en');
  assert.equal(TPL.get('shop', 'en'), 'Hello {ร้าน}');
  assert.equal(TPL.get('shop', 'th'), thDefault, 'Thai text did not change');
  assert.equal(TPL.isCustom('shop', 'en'), true);
  assert.equal(TPL.isCustom('shop', 'th'), false);
  // older versions saved Thai text under the plain kind name: still read as Thai
  assert.deepEqual(Object.keys(db.getSettings().templates), ['en:shop']);
  const out = await TPL.render('shop', null, {}, 'en');
  assert.equal(out, `Hello ${db.getSettings().brand || 'Moonveil bunny'}`);
  TPL.set('shop', null, 'en');
  assert.equal(TPL.get('shop', 'en'), enDefault);
  for (const lang of I.LANGS) {
    for (const kind of TPL.KINDS) assert.ok(TPL.defaultText(kind, lang).length <= 4096, `${lang} ${kind}`);
  }
});

test('tickets: status texts, panel and pop-up in both languages', () => {
  const tk = require('../src/features/tickets.js');
  const states = [
    { closed: true }, { done: true, paid: true, price: 5 }, { done: true, price: 5 }, { paid: true, price: 5 }, { price: 5 }, {}
  ];
  for (const lang of I.LANGS) {
    const texts = states.map(s => tk.statusText(s, lang));
    assert.equal(new Set(texts).size, states.length, 'every state has its own text');
  }
  assert.equal(tk.statusText({}, 'en'), 'Waiting for a quote');
  assert.equal(tk.panelRow('en')[0].toJSON().components[0].label, 'Open a custom work ticket');
  assert.equal(tk.panelRow('th')[0].toJSON().components[0].label, 'เปิดตั๋วสั่งทำงาน');
  const modal = tk.openModal('en').toJSON();
  assert.equal(modal.title, 'Custom work');
  assert.equal(modal.components.length, 4);
});

test('admin embeds build in both languages without missing text', () => {
  const admin = require('../src/features/admin.js');
  const staff = require('../src/features/staff.js');
  for (const lang of I.LANGS) {
    for (const range of ['today', 'week', 'month', 'all']) {
      const e = admin.salesReport(range, lang).toJSON();
      assert.ok(e.fields.length === 6, `${lang} ${range}`);
      for (const f of e.fields) assert.ok(f.name && f.value && !/\b[a-z]{2}\.[a-zA-Z]+\b/.test(f.name), `${lang} field ${f.name}`);
    }
    const s = admin.settingsEmbed(lang).toJSON();
    assert.ok(s.fields.length >= 10);
    const se = staff.staffEmbed(null, lang).toJSON();
    assert.ok(se.description.length <= 4096 && se.fields[0].value.length <= 1024);
  }
  assert.equal(admin.salesReport('today', 'en').toJSON().title, 'Sales · Today');
  assert.equal(admin.salesReport('today', 'th').toJSON().title, 'ยอดขาย · วันนี้');
});

test('ledger notes saved by the bot are the same in every language', () => {
  const src = fs.readFileSync(path.join(SRC, 'db.js'), 'utf8');
  const notes = [...src.matchAll(/note:\s*([^,}]+)/g)].map(m => m[1]);
  for (const n of notes) assert.ok(!/[฀-๿]/.test(n), `Thai in saved note: ${n}`);
});

test('backups for Discord are sealed and restore reads sealed and old plain files', () => {
  const admin = require('../src/features/admin.js');
  const vault = require('../src/vault.js');
  const crypto = require('crypto');
  const snapshot = { wallets: { b1: { points: 33 } }, ledger: [], products: {} };
  const sealed = vault.seal(JSON.stringify(snapshot));
  assert.equal(admin.parseBackup(sealed).wallets.b1.points, 33);
  assert.equal(admin.parseBackup(JSON.stringify(snapshot)).wallets.b1.points, 33, 'old plain backups still restore');
  assert.throws(() => admin.parseBackup(vault.seal(JSON.stringify(snapshot), crypto.randomBytes(32))), /WRONG_KEY/);
  assert.throws(() => admin.parseBackup('{"hello":1}'), /BAD/);
  assert.throws(() => admin.parseBackup('not json'), /BAD/);
  // the file that goes to the backup room is sealed
  const file = admin.backupFile();
  assert.match(file.name, /\.sealed\.json$/);
  assert.ok(vault.isSealed(file.attachment.toString('utf8')));
});

test('restoring a backup brings back its shop settings; only rooms (and staff roles when set) of the running server stay', () => {
  const admin = require('../src/features/admin.js');
  const before = db.getSettings();
  // running server: a fresh install with its own review room and no staff roles yet
  db.updateSettings({ reviewChannelId: 'ROOM-NOW', logChannelId: null, staffRoles: {}, payMethods: [], templates: {}, topupMode: 'manual', moneyCap: 5000, brand: 'Moonveil bunny' });
  const backup = {
    wallets: { rs1: { points: 77, deposited: 77, spent: 0 } }, ledger: [], products: {},
    settings: {
      reviewChannelId: 'ROOM-OLD', logChannelId: 'LOG-OLD',
      staffRoles: { R1: ['all'] }, payMethods: [{ name: 'KBank' }], templates: { topup: { th: 'x' } },
      topupMode: 'auto', moneyCap: 9000, brand: 'Bunny Shop'
    }
  };
  admin.applyRestore(backup);
  const s = db.getSettings();
  assert.equal(db.getWallet('rs1').points, 77);
  assert.equal(s.reviewChannelId, 'ROOM-NOW', 'a room set on this server stays');
  assert.equal(s.logChannelId, 'LOG-OLD', 'a room not set here comes from the backup');
  assert.deepEqual(s.staffRoles, { R1: ['all'] }, 'empty staff roles here: the backup roles come back');
  assert.equal(s.payMethods.length, 1);
  assert.deepEqual(s.templates, { topup: { th: 'x' } });
  assert.equal(s.topupMode, 'auto');
  assert.equal(s.moneyCap, 9000);
  assert.equal(s.brand, 'Bunny Shop');
  // staff roles already set on this server win over the file's
  db.updateSettings({ staffRoles: { R9: ['products'] } });
  admin.applyRestore(backup);
  assert.deepEqual(db.getSettings().staffRoles, { R9: ['products'] });
  // 2.7: the forum posts the bot made here are real Discord posts: a restore keeps them (no second post per category)
  db.updateSettings({ forumPosts: { FORUM: { skin: 'TH-NOW' } } });
  admin.applyRestore(backup);
  assert.deepEqual(db.getSettings().forumPosts, { FORUM: { skin: 'TH-NOW' } });
  // 2.7.1: and the product forum set on this server
  db.updateSettings({ productForumId: 'PF-NOW' });
  admin.applyRestore(backup);
  assert.equal(db.getSettings().productForumId, 'PF-NOW');
  db.updateSettings(before);
});

test('automatic vouchers: recorded before TrueMoney is asked, credited once, recovered after a crash', async () => {
  const wallet = require('../src/features/wallet.js');
  const r = db.createRequest({ userId: 'v1', method: 'truemoney', voucher: 'CODEabc123', link: 'x', amount: null, status: 'redeeming' });
  assert.equal(r.status, 'redeeming');
  assert.equal(db.voucherSeen('CODEabc123'), true, 'the same voucher cannot be sent again while it is being redeemed');
  assert.deepEqual(db.redeemingRequests().map(x => x.id), [r.id]);
  const { tx, request } = db.finishRedeem(r.id, 50, 'auto');
  assert.equal(tx.type, 'topup');
  assert.equal(tx.amount, 50);
  assert.equal(request.status, 'approved');
  assert.equal(request.by, 'auto');
  assert.equal(db.getWallet('v1').points, 50);
  assert.throws(() => db.finishRedeem(r.id, 50, 'auto'), /NOT_REDEEMING/);
  assert.equal(db.getWallet('v1').points, 50, 'credited once');
  // a voucher left half-done by a crash goes to staff when the bot starts again
  const r2 = db.createRequest({ userId: 'v2', method: 'truemoney', voucher: 'CODEdef456', link: 'y', amount: null, status: 'redeeming' });
  const fakeClient = { channels: { fetch: async () => null }, users: { fetch: async () => { throw new Error('no dm'); } } };
  assert.equal(await wallet.recoverRedeeming(fakeClient, [r2.id]), 1);
  const after = db.getRequest(r2.id);
  assert.equal(after.status, 'pending');
  assert.ok(after.reason && after.reason.length > 0, 'staff see why');
  assert.equal(db.redeemingRequests().length, 0);
  assert.equal(db.getWallet('v2').points, 0, 'no points until staff confirm');
});

const noRoomClient = { channels: { fetch: async () => null }, users: { fetch: async () => { throw new Error('no dm'); } } };

test('startup recovery only takes vouchers cut off before this start, never one being redeemed right now', async () => {
  const wallet = require('../src/features/wallet.js');
  const cut = db.createRequest({ userId: 'c1', method: 'truemoney', voucher: 'CUToff00001', link: 'x', amount: null, status: 'redeeming' });
  const live = db.createRequest({ userId: 'c2', method: 'truemoney', voucher: 'LIVEnow0002', link: 'y', amount: null, status: 'redeeming' });
  assert.equal(await wallet.recoverRedeeming(noRoomClient, [cut.id]), 1);
  assert.equal(db.getRequest(cut.id).status, 'pending');
  assert.equal(db.getRequest(live.id).status, 'redeeming', 'the voucher in flight is left alone');
  db.finishRedeem(live.id, 20, 'auto');
  assert.equal(db.getWallet('c2').points, 20, 'and is credited when TrueMoney answers');
});

test('a voucher TrueMoney paid that the bot can no longer credit goes to staff with the amount, and is never reopened once approved', async () => {
  const wallet = require('../src/features/wallet.js');
  const tmw = require('../src/tmw.js');
  const saved = { extractCode: tmw.extractCode, redeem: tmw.redeem, phone: process.env.TRUEMONEY_PHONE, mode: db.getSettings().topupMode };
  process.env.TRUEMONEY_PHONE = '0800000000';
  db.updateSettings({ topupMode: 'auto' });
  const fakeI = id => ({ user: { id, tag: id }, client: noRoomClient, locale: 'th', editReply: async x => x });
  const byVoucher = code => Object.values(db.raw().requests).find(x => x.voucher === code);
  // TrueMoney pays, but meanwhile something else changes the request
  const paysAfter = (code, amount, change) => {
    tmw.extractCode = () => code;
    tmw.redeem = async () => { change(byVoucher(code)); return { success: true, amountBaht: amount }; };
  };
  try {
    paysAfter('PAIDcode0001', 40, r => db.updateRequest(r.id, { status: 'pending' }));
    await wallet.redeem(fakeI('f1'), 'link');
    const r1 = byVoucher('PAIDcode0001');
    assert.equal(r1.status, 'pending');
    assert.equal(r1.amount, 40, 'staff see what TrueMoney paid');
    assert.match(r1.reason, /40/);
    assert.equal(db.getWallet('f1').points, 0, 'nothing credited by itself');

    paysAfter('PAIDcode0002', 40, r => { db.updateRequest(r.id, { status: 'pending' }); db.approveRequest(r.id, 'staff', 40, 'x'); });
    await wallet.redeem(fakeI('f2'), 'link');
    assert.equal(byVoucher('PAIDcode0002').status, 'approved', 'an approved request is never put back to pending');
    assert.equal(db.getWallet('f2').points, 40, 'credited once');

    paysAfter('PAIDcode0003', 25, r => { delete db.raw().requests[r.id]; });
    await wallet.redeem(fakeI('f3'), 'link');
    const r3 = byVoucher('PAIDcode0003');
    assert.ok(r3, 'the voucher is still on record after its request vanished (e.g. a restore)');
    assert.equal(r3.status, 'pending');
    assert.equal(r3.amount, 25);
  } finally {
    Object.assign(tmw, { extractCode: saved.extractCode, redeem: saved.redeem });
    if (saved.phone === undefined) delete process.env.TRUEMONEY_PHONE; else process.env.TRUEMONEY_PHONE = saved.phone;
    db.updateSettings({ topupMode: saved.mode });
  }
});

test('pending requests whose review message never went out are posted again, with the approve / reject buttons', async () => {
  const wallet = require('../src/features/wallet.js');
  const before = db.getSettings().reviewChannelId;
  const r = db.createRequest({ userId: 'rp1', method: 'truemoney', voucher: 'REPOST00001', link: 'z', amount: 30, reason: 'x' });
  const sent = [];
  const room = { id: 'ROOM-R', isTextBased: () => true, send: async m => { sent.push(m); return { id: `M${sent.length}` }; } };
  const client = { channels: { fetch: async id => (id === 'ROOM-R' ? room : null) } };
  db.updateSettings({ reviewChannelId: 'ROOM-R' });
  try {
    assert.ok(await wallet.repostUnreviewed(client) >= 1);
    assert.equal(db.getRequest(r.id).review.channelId, 'ROOM-R');
    assert.ok(sent.every(m => m.components.length === 1), 'each one has its buttons');
    assert.equal(await wallet.repostUnreviewed(client), 0, 'posted once only');
  } finally {
    db.updateSettings({ reviewChannelId: before });
  }
});

test('/แจ้งสลิป end to end: a new slip goes to staff, a repeat is refused, slips sent together never pass the 3-waiting limit', async () => {
  const wallet = require('../src/features/wallet.js');
  const before = db.getSettings().reviewChannelId;
  const realFetch = global.fetch;
  const sent = [];
  const room = { id: 'ROOM-S', isTextBased: () => true, send: async m => { sent.push(m); return { id: `S${sent.length}` }; } };
  const client = { channels: { fetch: async id => (id === 'ROOM-S' ? room : null) } };
  // the slip download takes a moment, like the real Discord CDN
  global.fetch = async url => {
    await new Promise(r => setTimeout(r, 30));
    return { ok: true, status: 200, arrayBuffer: async () => Buffer.from(`slip-bytes-${url}`) };
  };
  const slipI = (uid, file) => ({
    user: { id: uid }, client, locale: 'th',
    options: {
      getInteger: () => 100, getString: () => null,
      getAttachment: () => ({ url: `https://cdn.test/${file}`, name: `${file}.png`, size: 1000, contentType: 'image/png' })
    },
    reply: async p => p, deferReply: async () => {}, editReply: async p => p
  });
  const mine = uid => Object.values(db.raw().requests).filter(r => r.userId === uid);
  db.updateSettings({ reviewChannelId: 'ROOM-S' });
  try {
    await wallet.slip(slipI('sl1', 'a'));
    const [ra] = mine('sl1');
    assert.equal(ra.status, 'pending');
    assert.ok(ra.slipHash, 'the image fingerprint is kept');
    assert.equal(ra.review.channelId, 'ROOM-S', 'posted for staff');
    await wallet.slip(slipI('sl9', 'a'));
    assert.equal(mine('sl9').length, 0, 'the same image from someone else is refused');
    await Promise.all(['b', 'c', 'd', 'e', 'f'].map(f => wallet.slip(slipI('sl2', f))));
    assert.equal(db.pendingRequestsOf('sl2').length, 3, 'five slips at once: only three wait for staff');
  } finally {
    global.fetch = realFetch;
    db.updateSettings({ reviewChannelId: before });
  }
});

test('a slip image already sent (pending or approved) is caught; rejected or failed ones can be sent again', () => {
  const a = db.createRequest({ userId: 's1', method: 'bank', amount: 100, slipHash: 'hash-a' });
  assert.equal(db.slipSeen('hash-a').id, a.id);
  db.approveRequest(a.id, 'staff', 100, 'x');
  assert.equal(db.slipSeen('hash-a').id, a.id, 'approved slips stay caught');
  const b = db.createRequest({ userId: 's1', method: 'bank', amount: 50, slipHash: 'hash-b' });
  db.updateRequest(b.id, { status: 'rejected' });
  assert.equal(db.slipSeen('hash-b'), null);
  const c = db.createRequest({ userId: 's1', method: 'bank', amount: 50, slipHash: 'hash-c' });
  db.updateRequest(c.id, { status: 'failed' });
  assert.equal(db.slipSeen('hash-c'), null);
  assert.equal(db.slipSeen('never-sent'), null);
});
