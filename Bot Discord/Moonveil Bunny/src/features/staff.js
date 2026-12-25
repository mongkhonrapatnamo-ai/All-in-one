// Owner tools: /สิทธิ์ (which special role may do what) and /โปรไฟล์บอท (shop name, bot name, avatar)
const db = require('../db.js');
const T = require('../theme.js');
const P = require('../perms.js');
const guard = require('../guard.js');
const I = require('../i18n.js');

const st = (k, v) => I.t(k, v, I.shopLang());

function staffEmbed(guild, lang = 'th') {
  const tt = (k, v) => I.t(k, v, lang);
  const s = db.getSettings();
  const entries = Object.entries(s.staffRoles || {});
  const lines = entries.map(([rid, list]) => {
    const role = guild && guild.roles.cache.get(rid);
    const name = role ? `<@&${rid}>` : tt('sf.deletedRole', { id: rid });
    const what = list.includes('all') ? `**${P.permLabel('all', lang)}**` : list.map(p => P.permLabel(p, lang)).join(' · ');
    return `${name}\n-# ${what || tt('sf.none')}`;
  });
  return T.embed(T.COLORS.berry).setTitle(tt('sf.title'))
    .setDescription((
      tt('sf.ownerInfo') + '\n\n' +
      (lines.length ? lines.join('\n\n') : tt('sf.noRoles')) +
      '\n\n' + tt('sf.capLine', { pts: T.pts(s.moneyCap, lang) })
    ).slice(0, 4096))
    .addFields({ name: tt('sf.allPerms'), value: P.PERM_KEYS.filter(k => k !== 'all').map(k => `\`${k}\` ${P.permLabel(k, lang)}`).join('\n').slice(0, 1024) });
}

// What one role of the current server may do. 'all' stands alone; unknown names are ignored; [] removes the role.
function setRolePerms(roleId, perms) {
  const wanted = [...new Set((perms || []).filter(p => p === 'all' || P.PERM_KEYS.includes(p)))];
  const list = wanted.includes('all') ? ['all'] : wanted;
  const staff = { ...(db.getSettings().staffRoles || {}) };
  if (list.length) staff[roleId] = list; else delete staff[roleId];
  db.updateSettings({ staffRoles: staff });
  return list;
}

async function staffCommand(i) {
  const tt = I.tr(i);
  const L = tt.lang;
  const sub = i.options.getSubcommand();
  if (sub === 'ดู') return i.reply({ embeds: [staffEmbed(i.guild, L)], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });

  if (sub === 'วงเงิน') {
    const n = i.options.getInteger('จำนวน');
    db.updateSettings({ moneyCap: n });
    T.sendLog(i.client, st('sf.logCap', { id: i.user.id, pts: T.pts(n, I.shopLang()) }));
    return i.reply({ content: tt('sf.capSet', { pts: T.pts(n, L) }), flags: T.EPHEMERAL });
  }

  const role = i.options.getRole('ยศ');
  if (!role) return i.reply({ content: tt('sf.pickRole'), flags: T.EPHEMERAL });
  if (role.id === i.guildId) return i.reply({ content: tt('sf.noEveryone'), flags: T.EPHEMERAL });
  if (role.managed) return i.reply({ content: tt('sf.managed'), flags: T.EPHEMERAL });

  const staff = { ...(db.getSettings().staffRoles || {}) };
  const perm = i.options.getString('สิทธิ์');
  let list = new Set(staff[role.id] || []);

  if (sub === 'ให้') {
    if (perm === 'all') list = new Set(['all']);
    else { list.delete('all'); list.add(perm); }
  } else if (sub === 'ถอน') {
    if (perm === 'all' || list.has('all')) {
      if (perm === 'all') list.clear();
      else { list = new Set(P.PERM_KEYS.filter(k => k !== 'all')); list.delete(perm); }
    } else list.delete(perm);
  }

  setRolePerms(role.id, [...list]);
  const memberCount = role.members ? role.members.size : null;
  const grant = sub === 'ให้';
  const permText = lang => (perm === 'all' ? I.t('sf.permAll', null, lang) : P.permLabel(perm, lang));
  const sl = I.shopLang();
  T.sendLog(i.client, T.embed(T.COLORS.warn).setTitle(st('sf.logTitle'))
    .setDescription(st(grant ? 'sf.logGrant' : 'sf.logRevoke', { id: i.user.id, perm: permText(sl), role: role.id })).setTimestamp());
  return i.reply({
    content: tt(grant ? 'sf.granted' : 'sf.revoked', { perm: permText(L), role: role.id }) +
      (memberCount != null && memberCount > 20 ? tt('sf.bigRole', { n: memberCount }) : ''),
    embeds: [staffEmbed(i.guild, L)], flags: T.EPHEMERAL, allowedMentions: { parse: [] }
  });
}

// ---------- /โปรไฟล์บอท ----------
async function profileCommand(i) {
  const tt = I.tr(i);
  const o = i.options;
  const shopName = (o.getString('ชื่อร้าน') || '').trim();
  const botName = (o.getString('ชื่อบอท') || '').trim();
  const nick = o.getString('ชื่อในเซิร์ฟ');
  const avatar = o.getAttachment('รูป');
  if (!shopName && !botName && nick == null && !avatar) {
    const me = i.guild.members.me;
    return i.reply({
      embeds: [T.embed(T.COLORS.berry).setTitle(tt('pf.title')).addFields(
        { name: tt('pf.fShop'), value: T.brand(), inline: false },
        { name: tt('pf.fAccount'), value: i.client.user.username, inline: true },
        { name: tt('pf.fNick'), value: (me && me.nickname) || tt('pf.nickNone'), inline: true }
      ).setDescription(tt('pf.desc'))],
      flags: T.EPHEMERAL
    });
  }
  if (avatar && !T.isImageAtt(avatar)) return i.reply({ content: tt('pf.imgType'), flags: T.EPHEMERAL });
  if (avatar && avatar.size > 8 * T.MB) return i.reply({ content: tt('pf.imgSize'), flags: T.EPHEMERAL });
  await i.deferReply({ flags: T.EPHEMERAL });
  const r = await applyProfile(i.client, i.guild, i.user.id, { shopName, botName, nickname: nick, avatarAtt: avatar, byName: i.user.username }, tt.lang);
  return i.editReply(r.errorKey ? tt(r.errorKey, r.vars) : r.lines.join('\n'));
}

// core (slash command and control panel). nickname: null = unchanged, '-' or '' = remove.
// Answers in `lang`; the log line is in the shop language.
async function applyProfile(client, guild, userId, { shopName = '', botName = '', nickname = null, avatarAtt = null, byName = '' }, lang = 'th') {
  shopName = String(shopName || '').trim();
  botName = String(botName || '').trim();
  if (avatarAtt && !T.isImageAtt(avatarAtt)) return { errorKey: 'pf.imgType' };
  if (avatarAtt && avatarAtt.size > 8 * T.MB) return { errorKey: 'pf.imgSize' };
  const wait = guard.cooldown('profile', 60e3);
  if (wait) return { errorKey: 'pf.wait', vars: { s: Math.ceil(wait / 1000) } };
  const out = [], log = [];
  const say = (k, v) => { out.push(I.t(k, v, lang)); log.push(st(k, v)); };
  if (shopName) {
    db.updateSettings({ brand: shopName.slice(0, 60) });
    require('./storefront.js').sync(client, null); // every server's storefront panel shows the shop name
    say('pf.shop', { name: shopName.slice(0, 60) });
  }
  if (botName) {
    try {
      await client.user.setUsername(botName.slice(0, 32));
      db.updateSettings({ botName: botName.slice(0, 32) });
      say('pf.account', { name: botName.slice(0, 32) });
    } catch (err) {
      say('pf.accountFail', { err: err.message });
    }
  }
  if (nickname != null && guild && guild.members && guild.members.me) {
    const n = !nickname.trim() || nickname.trim() === '-' ? null : nickname.trim().slice(0, 32);
    try {
      await guild.members.me.setNickname(n, st('pf.nickReason', { name: byName || userId }));
      if (n) say('pf.nick', { name: n }); else say('pf.nickCleared');
    } catch (err) {
      say('pf.nickFail', { err: err.message });
    }
  }
  if (avatarAtt) {
    try {
      await client.user.setAvatar(avatarAtt.url);
      say('pf.avatar');
    } catch (err) {
      say('pf.avatarFail', { err: err.message });
    }
  }
  if (log.length) T.sendLog(client, st('pf.log', { id: userId, lines: log.join('\n') }));
  return { lines: out };
}

module.exports = { staffCommand, staffEmbed, profileCommand, setRolePerms, applyProfile };
