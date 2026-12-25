// The storefront: one channel linked with /ตั้งค่า ห้องหน้าร้าน. The bot looks after the shop panel there:
// it is edited when the text, language, emoji, picture or shop name change, and posted again if someone deletes it.
// Checked on start, every 5 minutes, and right after staff change a text. Nothing is sent when nothing changed.
// Each server has its own storefront: settings.storefront = { channelId, messageId, hash } of that server.
// 2.7.5: every other panel the bot posted (/โพสต์แผง, the control panel) is kept up to date the same way:
// settings.panels = [{ channelId, messageId, kind, lang, hash }]. A deleted one is forgotten, never posted again.
// A panel from an older version is found the first time someone clicks one of its buttons (adopt).
// 2.7.6: the control panel's "Update all panels" button (refresh) also looks for older panels in the recent messages
// of every room, edits every panel even when nothing changed, and says how each one went. A failed edit is logged.
const crypto = require('crypto');
const db = require('../db.js');
const context = require('../context.js');
const I = require('../i18n.js');
const content = require('./content.js');

const CHECK_MS = 5 * 60e3;
const UNKNOWN_MESSAGE = 10008;
const GONE = new Set([10003, 10008, 50001]); // unknown channel, unknown message, no access: stop looking after it
const MAX_PANELS = 50;
const KINDS = ['shop', 'topup', 'ticket', 'addon'];
const ADDON_ID = 'calc:start:'; // one button per add-on kind: the kinds may have changed since the panel was posted
const SCAN_TYPES = new Set([0, 5]); // text and announcement rooms
const SCAN_LIMIT = 50; // recent messages looked at in each room
const VERSION = require('../../package.json').version;

// what the panel looks like, so an unchanged panel is never edited (an edit uploads the picture again)
function fingerprint(payload, imageRef) {
  const plain = x => (x && typeof x.toJSON === 'function' ? x.toJSON() : x);
  return crypto.createHash('sha256').update(JSON.stringify({
    embeds: payload.embeds.map(plain), components: payload.components.map(plain), image: imageRef || null
  })).digest('hex').slice(0, 16);
}

async function syncFront(client, gid, force = false) {
  const s = db.getSettings(gid);
  const sf = s.storefront;
  if (!sf || !sf.channelId) return { state: 'off' };
  const ch = await client.channels.fetch(sf.channelId).catch(() => null);
  if (!ch || !ch.isTextBased()) return { state: 'noChannel' };
  const payload = await content.panelMessage(client, ch.guild, 'shop', I.shopLang());
  const hash = fingerprint(payload, (s.panelImages || {}).shop);
  let msg = null;
  if (sf.messageId) {
    try {
      msg = await ch.messages.fetch(sf.messageId);
    } catch (err) {
      // only a panel Discord says is gone is posted again; any other trouble waits for the next check
      if (!err || err.code !== UNKNOWN_MESSAGE) return { state: 'error', error: err };
    }
  }
  if (msg) {
    if (!force && sf.hash === hash) return { state: 'same', url: msg.url };
    await msg.edit({ ...payload, attachments: [] });
    db.updateSettings({ storefront: { ...sf, hash } }, gid);
    return { state: 'edited', url: msg.url };
  }
  const sent = await ch.send(payload);
  db.updateSettings({ storefront: { channelId: ch.id, messageId: sent.id, hash } }, gid);
  return { state: 'posted', url: sent.url };
}

// ---------- 2.7.5: the other panels posted in this server ----------
const panelsOf = gid => (db.getSettings(gid).panels || []).slice();

// changes is { messageId: entry | null }: saved against the list as it is now, so a panel posted meanwhile stays
function savePanels(gid, changes) {
  const list = panelsOf(gid)
    .map(p => (p.messageId in changes ? changes[p.messageId] : p))
    .filter(Boolean);
  db.updateSettings({ panels: list }, gid);
}

// right after the bot posts a panel (content.postPanelTo)
function track(gid, channelId, msg, kind, lang, payload) {
  if (!gid || !channelId || !msg || !msg.id) return;
  const imageRef = (db.getSettings(gid).panelImages || {})[kind];
  const entry = { channelId, messageId: msg.id, kind, lang, hash: fingerprint(payload, imageRef) };
  const list = panelsOf(gid).filter(p => p.messageId !== msg.id);
  list.push(entry);
  db.updateSettings({ panels: list.slice(-MAX_PANELS) }, gid);
}

// how each panel went: { channelId, messageId, kind, lang, state: same|edited|gone|error, error }
async function syncPanels(client, gid, force = false) {
  const changes = {};
  const results = [];
  const failed = (p, err) => {
    console.warn(`[STOREFRONT] Could not update the ${p.kind} panel in channel ${p.channelId}:`, err && err.message ? err.message : err);
    results.push({ ...p, state: 'error', error: err && err.message ? err.message : String(err), code: err && err.code });
  };
  for (const p of panelsOf(gid)) {
    let ch;
    try {
      ch = await client.channels.fetch(p.channelId);
    } catch (err) {
      if (err && GONE.has(err.code)) ch = null;
      else { failed(p, err); continue; } // Discord trouble: tried again at the next check
    }
    if (!ch || !ch.messages) { changes[p.messageId] = null; results.push({ ...p, state: 'gone' }); continue; }
    let msg;
    try {
      msg = await ch.messages.fetch(p.messageId);
    } catch (err) {
      if (err && GONE.has(err.code)) { changes[p.messageId] = null; results.push({ ...p, state: 'gone' }); } else failed(p, err);
      continue;
    }
    const payload = await content.panelMessage(client, ch.guild, p.kind, p.lang);
    const hash = fingerprint(payload, (db.getSettings(gid).panelImages || {})[p.kind]);
    if (!force && hash === p.hash) { results.push({ ...p, state: 'same' }); continue; }
    try {
      await msg.edit({ ...payload, attachments: [] });
      changes[p.messageId] = { ...p, hash };
      results.push({ ...p, hash, state: 'edited' });
    } catch (err) {
      if (err && GONE.has(err.code)) { changes[p.messageId] = null; results.push({ ...p, state: 'gone' }); } else failed(p, err);
    }
  }
  if (Object.keys(changes).length) savePanels(gid, changes);
  return results;
}

// the storefront panel first; when it cannot be updated, the other panels still are
async function syncNow(client, gid, force = false) {
  let r;
  try {
    r = await syncFront(client, gid, force);
  } catch (err) {
    console.warn('[STOREFRONT] Could not update the storefront panel:', err && err.message ? err.message : err);
    r = { state: 'error', error: err };
  }
  const panels = await syncPanels(client, gid, force).catch(err => {
    console.warn('[STOREFRONT] Could not update a posted panel:', err.message);
    return [];
  });
  return { ...r, panels };
}

// which panel a message is, from its buttons: { kind, lang } or null
const idOf = c => c.customId || c.custom_id || (c.data && c.data.custom_id) || null;
const labelOf = c => c.label || (c.data && c.data.label) || null;
const buttonsOf = rows => (rows || []).flatMap(r => (r.components || []).map(c => [idOf(c), labelOf(c)]));
// 2.7.6: by its buttons, in any order, so panels of older versions are found too: every button is one this kind of
// panel has (an add-on panel: any add-on kind), and it has the kind's first button. A panel always has an embed.
function panelKindOf(msg) {
  if (!(msg.embeds || []).length) return null;
  const have = buttonsOf(msg.components).filter(b => b[0]);
  const ids = have.map(b => b[0]);
  if (!ids.length) return null;
  for (const kind of KINDS) {
    const byLang = ['th', 'en'].map(lang => [lang, buttonsOf(content.buttonsFor(kind, lang))]);
    const known = new Set(byLang[0][1].map(b => b[0]));
    const fits = kind === 'addon'
      ? ids.some(id => id.startsWith(ADDON_ID)) && ids.every(id => id.startsWith(ADDON_ID) || known.has(id))
      : ids.includes(byLang[0][1][0][0]) && ids.every(id => known.has(id)) && ids.length >= Math.min(2, known.size);
    if (!fits) continue;
    // the language whose labels the buttons have
    const sameLabels = list => { const m = new Map(list); return have.every(([id, label]) => !m.has(id) || m.get(id) === label); };
    const exact = byLang.find(([, list]) => sameLabels(list));
    return { kind, lang: exact ? exact[0] : I.shopLang() };
  }
  return null;
}

// a message the bot sent in a server, seen by everyone (not a private reply)
function mine(client, msg) {
  if (!msg || !msg.guildId || !client.user || !msg.author || msg.author.id !== client.user.id) return false;
  return !(msg.flags && typeof msg.flags.has === 'function' && msg.flags.has(64));
}

// message ids this server already looks after
function keptIds(gid) {
  const sf = db.getSettings(gid).storefront;
  return new Set([...panelsOf(gid).map(p => p.messageId), ...(sf && sf.messageId ? [sf.messageId] : [])]);
}

// a click on a bot message in a server: if it is a panel the bot does not look after yet, it does from now on
async function adopt(client, msg) {
  if (!mine(client, msg)) return false;
  const gid = msg.guildId;
  if (keptIds(gid).has(msg.id)) return false;
  const found = panelKindOf(msg);
  if (!found) return false;
  const list = panelsOf(gid);
  list.push({ channelId: msg.channelId, messageId: msg.id, kind: found.kind, lang: found.lang, hash: null });
  db.updateSettings({ panels: list.slice(-MAX_PANELS) }, gid);
  sync(client, gid); // brought up to date now
  return true;
}

// the recent messages of every room the bot can read: panels it does not look after yet. Returns how many it found.
async function scanGuild(client, guild) {
  const gid = guild.id;
  const me = guild.members && guild.members.me;
  const kept = keptIds(gid);
  const add = [];
  for (const ch of guild.channels.cache.values()) {
    if (!SCAN_TYPES.has(ch.type) || !ch.messages || typeof ch.permissionsFor !== 'function') continue;
    const perms = me ? ch.permissionsFor(me) : null;
    if (!perms || !perms.has(['ViewChannel', 'ReadMessageHistory'])) continue;
    const recent = await ch.messages.fetch({ limit: SCAN_LIMIT }).catch(() => null);
    if (!recent || typeof recent.values !== 'function') continue;
    for (const msg of recent.values()) {
      if (kept.has(msg.id) || !mine(client, msg)) continue;
      const found = panelKindOf(msg);
      if (!found) continue;
      kept.add(msg.id);
      add.push({ channelId: ch.id, messageId: msg.id, kind: found.kind, lang: found.lang, hash: null });
    }
  }
  if (add.length) db.updateSettings({ panels: [...panelsOf(gid), ...add].slice(-MAX_PANELS) }, gid);
  return add.length;
}

// one check at a time, so a timer and a staff command never post two panels
let chain = Promise.resolve();
function syncOne(client, gid) {
  const run = chain.then(() => context.run(gid, () => syncNow(client, gid))).catch(err => {
    console.warn('[STOREFRONT] Could not update the storefront panel:', err.message);
    return { state: 'error', error: err };
  });
  chain = run;
  return run;
}

// "Update all panels" (control panel): find older panels, edit every panel now, and say how each went.
// { found, front: { state, url, error }, panels: [...] }
function refresh(client, guild) {
  const run = chain.then(() => context.run(guild.id, async () => {
    const found = await scanGuild(client, guild);
    const { panels, ...front } = await syncNow(client, guild.id, true);
    return { found, front, panels };
  }));
  chain = run.catch(() => {});
  return run;
}

// the answer to the button, in the staff member's language
function report(r, lang) {
  const t = (k, v) => I.t(k, v, lang);
  const label = kind => I.t('tpl.' + kind, null, lang);
  const why = p => (p.code === 50013 ? `${t('sf.rep.noPerm')} (${p.error})` : p.error);
  const lines = [];
  if (r.found) lines.push(t('sf.rep.found', { n: r.found }));
  const f = r.front || { state: 'off' };
  const sf = db.getSettings().storefront;
  const frontCh = sf && sf.channelId ? `<#${sf.channelId}>` : '';
  if (['same', 'edited', 'posted'].includes(f.state)) lines.push(t('sf.rep.front', { ch: frontCh }));
  else if (f.state === 'noChannel') lines.push(t('sf.rep.frontGone'));
  else if (f.state === 'error') lines.push(t('sf.rep.frontFail', { ch: frontCh, err: f.error && f.error.message ? f.error.message : String(f.error) }));
  for (const p of r.panels || []) {
    const v = { ch: `<#${p.channelId}>`, label: label(p.kind), lang: t('lang.' + p.lang), err: p.state === 'error' ? why(p) : '' };
    lines.push(t(p.state === 'gone' ? 'sf.rep.gone' : p.state === 'error' ? 'sf.rep.fail' : 'sf.rep.ok', v));
  }
  if (!(r.panels || []).length && f.state === 'off') lines.push(t('sf.rep.none', { n: SCAN_LIMIT }));
  lines.push(t('sf.rep.version', { v: VERSION }));
  return lines.join('\n').slice(0, 1800);
}

// sync(client): every server that has a storefront; sync(client, serverId): that one.
// Inside a click (context.js) with no server given: the server of the click.
function sync(client, gid = undefined) {
  const one = gid !== undefined ? gid : context.guildId();
  if (one) return syncOne(client, one);
  const all = db.guildIds().filter(id => {
    const s = db.getSettings(id);
    return (s.storefront && s.storefront.channelId) || (s.panels || []).length;
  });
  if (!all.length) return syncOne(client, db.mainGuildId());
  return Promise.all(all.map(id => syncOne(client, id))).then(rs => rs.find(r => r.state === 'noChannel') || rs[0]);
}

// /ตั้งค่า ห้องหน้าร้าน: the channel to look after in that server. Moving it removes the panel from the old channel.
// The first server to get a storefront becomes the main server; linking in another server never moves the main one.
function link(client, guild, channel) {
  return context.run(guild.id, async () => {
    const old = db.getSettings(guild.id).storefront;
    const same = old && old.channelId === channel.id;
    db.updateSettings({
      storefront: { channelId: channel.id, messageId: same ? old.messageId : null, hash: same ? old.hash : null },
      ...(db.mainGuildId() ? {} : { shopGuildId: guild.id })
    }, guild.id);
    if (old && old.messageId && !same) {
      const oldCh = await client.channels.fetch(old.channelId).catch(() => null);
      if (oldCh && oldCh.messages) await oldCh.messages.delete(old.messageId).catch(() => {});
    }
    return sync(client, guild.id);
  });
}

// the panel stays where it is, as an ordinary message; the shop server is still remembered for DMs
function unlink(gid = undefined) {
  db.updateSettings({ storefront: null }, gid !== undefined ? gid : context.guildId() || db.mainGuildId());
}

function start(client) {
  context.run(null, () => sync(client)).then(r => {
    if (r.state === 'posted') console.log('[STOREFRONT] Storefront panel posted');
    if (r.state === 'noChannel') console.warn('[STOREFRONT] The storefront channel is gone. Link one again with /ตั้งค่า (English Discord: /settings)');
  });
  setInterval(() => context.run(null, () => sync(client)), CHECK_MS).unref();
}

module.exports = { sync, link, unlink, start, track, adopt, refresh, report, CHECK_MS };
