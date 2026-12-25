// 2.7.3: the file room becomes a private forum. The bot makes the forum (where the old file room was), sets it as
// the file room, then moves every file the bot keeps in the old room into the forum's posts: product files into
// their category's post, payment QR, panel pictures and category covers into the shop files post. Every reference
// to a moved file is changed (in every server, since the 2.6 upgrade copied some of them), and the old message is
// deleted only after that. The old room is deleted when nothing is left in it, else it is kept and renamed.
const { AttachmentBuilder } = require('discord.js');
const db = require('../db.js');
const I = require('../i18n.js');
const T = require('../theme.js');
const CAT = require('../categories.js');
const forum = require('./forum.js');

const refuse = (errorKey, vars = null) => ({ errorKey, vars });
const st = (k, v) => I.t(k, v, I.shopLang());

// every reference to a message in room `roomId`, grouped by message: { messageId: { ref, key, saves: [fn], products: [id] } }
function refsIn(roomId) {
  const jobs = new Map();
  const add = (ref, key, save, productId = null) => {
    if (!ref || ref.channelId !== roomId || !ref.messageId) return;
    if (!jobs.has(ref.messageId)) jobs.set(ref.messageId, { ref, key: forum.SHOP_FILES, saves: [], products: [] });
    const job = jobs.get(ref.messageId);
    if (productId) { job.key = key; job.products.push(productId); }
    job.saves.push(save);
  };
  for (const p of db.listProducts()) add(p.file, p.category, ref => db.updateProduct(p.id, { file: ref }), p.id);
  for (const gid of db.guildIds()) {
    const s = db.getSettings(gid);
    for (const m of s.payMethods || []) {
      add(m.file, null, ref => db.updateSettings({
        payMethods: (db.getSettings(gid).payMethods || []).map(x => (x.name === m.name ? { ...x, file: ref } : x))
      }, gid));
    }
    for (const [kind, img] of Object.entries(s.panelImages || {})) {
      add(img, null, ref => db.updateSettings({ panelImages: { ...(db.getSettings(gid).panelImages || {}), [kind]: ref } }, gid));
    }
  }
  for (const c of CAT.list()) add(c.image, null, ref => CAT.setImage(c.key, ref));
  return jobs;
}

// answers { channel, moved, missing, failed: [text], oldLeft, oldRemoved } or a refusal
async function switchToForum(client, guild, userId, { pause = 1200 } = {}) {
  const s = db.getSettings(guild.id);
  const old = s.storageChannelId ? await client.channels.fetch(s.storageChannelId).catch(() => null) : null;
  if (forum.isForum(old)) return refuse('st.err.already', { ch: old.id });
  const made = await forum.createStorageForum(guild, { parent: old && old.parentId ? old.parentId : null, reason: st('st.reason', { id: userId }) });
  if (!made.channel) return made;
  const f = made.channel;
  db.updateSettings({ storageChannelId: f.id }, guild.id); // new files go into the forum from now on
  const out = { channel: f, moved: 0, missing: 0, failed: [], oldLeft: false, oldRemoved: false };
  if (!old || !old.messages) return out;

  let first = true;
  for (const [messageId, job] of refsIn(old.id)) {
    const msg = await old.messages.fetch(messageId).catch(() => null);
    const atts = msg ? [...msg.attachments.values()] : [];
    const att = atts.find(a => a.name === job.ref.name) || atts[0];
    if (!att) { out.missing++; continue; }
    if (pause && !first) await new Promise(r => setTimeout(r, pause)); // stay below Discord's rate limit
    first = false;
    const post = await forum.storageThread(client, guild, f, job.key);
    if (!post.thread) { out.failed.push(`${job.ref.name}: ${st(post.errorKey, post.vars || undefined)}`); continue; }
    let sent;
    try {
      sent = await post.thread.send({
        content: (msg.content || job.ref.name || '').slice(0, 2000),
        files: [new AttachmentBuilder(att.url, { name: job.ref.name || att.name })],
        allowedMentions: { parse: [] }
      });
    } catch (err) {
      out.failed.push(`${job.ref.name}: ${err.message}`);
      continue;
    }
    const ref = { ...job.ref, channelId: post.thread.id, messageId: sent.id };
    for (const save of job.saves) save(ref);
    for (const id of job.products) await require('./shop.js').labelFile(client, db.getProduct(id));
    await msg.delete().catch(() => {});
    out.moved++;
  }

  // the old room: removed when empty, else kept under another name so it is not taken for the file room
  const rest = await old.messages.fetch({ limit: 1 }).catch(() => null);
  if (rest && rest.size === 0 && typeof old.delete === 'function') {
    out.oldRemoved = await old.delete(st('st.reason', { id: userId })).then(() => true, () => false);
  }
  if (!out.oldRemoved) {
    out.oldLeft = true;
    if (typeof old.setName === 'function') await old.setName(st('rm.name.storageOld')).catch(() => {});
  }
  T.sendLog(client, st('st.log', { id: userId, ch: f.id, n: out.moved }));
  return out;
}

module.exports = { switchToForum };
