// Owner tools: /สิทธิ์ (which special role may do what) and /โปรไฟล์บอท (shop name, bot name, avatar)
const db = require('../db.js');
const T = require('../theme.js');
const P = require('../perms.js');
const guard = require('../guard.js');

function staffEmbed(guild) {
  const s = db.getSettings();
  const entries = Object.entries(s.staffRoles || {});
  const lines = entries.map(([rid, list]) => {
    const role = guild && guild.roles.cache.get(rid);
    const name = role ? `<@&${rid}>` : `~~ยศที่ถูกลบ ${rid}~~`;
    const what = list.includes('all') ? '**ทุกอย่าง** (ยกเว้นงานของเจ้าของร้าน)' : list.map(p => P.PERMS[p] || p).join(' · ');
    return `${name}\n-# ${what || 'ไม่มีสิทธิ์'}`;
  });
  return T.embed(T.COLORS.berry).setTitle('สิทธิ์ทีมงาน')
    .setDescription(
      '**เจ้าของร้าน** (เจ้าของเซิร์ฟ + OWNER_IDS ใน .env) ใช้ได้ทุกอย่าง\n' +
      'งานที่เฉพาะเจ้าของร้าน: ให้/ถอนสิทธิ์ · กู้คืนข้อมูล · ยืนยันยอดเกินวงเงิน\n\n' +
      (lines.length ? lines.join('\n\n') : '-# ยังไม่ได้ให้สิทธิ์ยศไหนเลย ใช้ `/สิทธิ์ ให้`') +
      `\n\n**วงเงินทีมงาน** เพิ่ม/หัก/ยืนยันเติมเงินได้ครั้งละไม่เกิน **${T.pts(s.moneyCap)}**`
    )
    .addFields({ name: 'สิทธิ์ทั้งหมดที่ให้ได้', value: Object.entries(P.PERMS).map(([k, v]) => `\`${k}\` ${v}`).join('\n') });
}

async function staffCommand(i) {
  const sub = i.options.getSubcommand();
  if (sub === 'ดู') return i.reply({ embeds: [staffEmbed(i.guild)], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });

  if (sub === 'วงเงิน') {
    const n = i.options.getInteger('จำนวน');
    db.updateSettings({ moneyCap: n });
    T.sendLog(i.client, `<@${i.user.id}> ตั้งวงเงินทีมงานเป็น ${T.pts(n)}`);
    return i.reply({ content: `ทีมงานเพิ่ม/หัก/ยืนยันเติมเงินได้ครั้งละไม่เกิน **${T.pts(n)}** แล้วค่ะ`, flags: T.EPHEMERAL });
  }

  const role = i.options.getRole('ยศ');
  if (!role) return i.reply({ content: 'เลือกยศด้วยค่ะ', flags: T.EPHEMERAL });
  if (role.id === i.guildId) return i.reply({ content: 'ให้สิทธิ์กับ @everyone ไม่ได้ค่ะ ทุกคนในเซิร์ฟจะคุมร้านได้', flags: T.EPHEMERAL });
  if (role.managed) return i.reply({ content: 'ยศนี้เป็นยศของบอทหรือระบบ ให้สิทธิ์ไม่ได้ค่ะ', flags: T.EPHEMERAL });

  const staff = { ...(db.getSettings().staffRoles || {}) };
  const perm = i.options.getString('สิทธิ์');
  let list = new Set(staff[role.id] || []);

  if (sub === 'ให้') {
    if (perm === 'all') list = new Set(['all']);
    else { list.delete('all'); list.add(perm); }
  } else if (sub === 'ถอน') {
    if (perm === 'all' || list.has('all')) {
      if (perm === 'all') list.clear();
      else { list = new Set(Object.keys(P.PERMS)); list.delete(perm); }
    } else list.delete(perm);
  }

  if (list.size) staff[role.id] = [...list]; else delete staff[role.id];
  db.updateSettings({ staffRoles: staff });
  const memberCount = role.members ? role.members.size : null;
  T.sendLog(i.client, T.embed(T.COLORS.warn).setTitle('เปลี่ยนสิทธิ์ทีมงาน')
    .setDescription(`<@${i.user.id}> ${sub} **${perm === 'all' ? 'ทุกสิทธิ์' : P.PERMS[perm]}** ${sub === 'ให้' ? 'ให้' : 'จาก'} <@&${role.id}>`).setTimestamp());
  return i.reply({
    content: `${sub}สิทธิ์ **${perm === 'all' ? 'ทั้งหมด' : P.PERMS[perm]}** ${sub === 'ให้' ? 'ให้' : 'จาก'} <@&${role.id}> แล้วค่ะ` +
      (sub === 'ให้' ? '\n-# ถ้าคนในยศนี้ยังมองไม่เห็นคำสั่ง ไปที่ ตั้งค่าเซิร์ฟเวอร์ > การเชื่อมต่อ > บอทนี้ แล้วเพิ่มยศนี้ให้คำสั่งที่ต้องใช้ (ดูวิธีติดตั้ง.md)' : '') +
      (memberCount != null && memberCount > 20 ? `\n**ระวัง** ยศนี้มี ${memberCount} คน แน่ใจนะว่าทุกคนควรได้สิทธิ์นี้` : ''),
    embeds: [staffEmbed(i.guild)], flags: T.EPHEMERAL, allowedMentions: { parse: [] }
  });
}

// ---------- /โปรไฟล์บอท ----------
async function profileCommand(i) {
  const o = i.options;
  const shopName = (o.getString('ชื่อร้าน') || '').trim();
  const botName = (o.getString('ชื่อบอท') || '').trim();
  const nick = o.getString('ชื่อในเซิร์ฟ');
  const avatar = o.getAttachment('รูป');
  if (!shopName && !botName && nick == null && !avatar) {
    const me = i.guild.members.me;
    return i.reply({
      embeds: [T.embed(T.COLORS.berry).setTitle('โปรไฟล์บอท').addFields(
        { name: 'ชื่อร้าน (ในข้อความทั้งหมด)', value: T.brand(), inline: false },
        { name: 'ชื่อบัญชีบอท', value: i.client.user.username, inline: true },
        { name: 'ชื่อในเซิร์ฟนี้', value: (me && me.nickname) || '-# ไม่ได้ตั้ง (ใช้ชื่อบัญชี)', inline: true }
      ).setDescription('-# ชื่อที่ลูกค้าเห็นในเซิร์ฟ = ชื่อในเซิร์ฟ ถ้าตั้งไว้ ไม่งั้นใช้ชื่อบัญชีบอท')],
      flags: T.EPHEMERAL
    });
  }
  if (avatar && !T.isImageAtt(avatar)) return i.reply({ content: 'รูปบอทต้องเป็น png jpg gif หรือ webp ค่ะ', flags: T.EPHEMERAL });
  if (avatar && avatar.size > 8 * T.MB) return i.reply({ content: 'รูปบอทต้องไม่เกิน 8MB ค่ะ', flags: T.EPHEMERAL });
  const wait = guard.cooldown('profile', 60e3);
  if (wait) return i.reply({ content: `เพิ่งเปลี่ยนไป รออีก ${Math.ceil(wait / 1000)} วินาทีน้า`, flags: T.EPHEMERAL });
  await i.deferReply({ flags: T.EPHEMERAL });

  const out = [];
  if (shopName) {
    db.updateSettings({ brand: shopName.slice(0, 60) });
    out.push(`ชื่อร้าน → **${shopName.slice(0, 60)}** (ข้อความใหม่ทุกอันใช้ชื่อนี้ แผงเก่าต้องโพสต์ใหม่)`);
  }
  if (botName) {
    try {
      await i.client.user.setUsername(botName.slice(0, 32));
      db.updateSettings({ botName: botName.slice(0, 32) });
      out.push(`ชื่อบัญชีบอท → **${botName.slice(0, 32)}**`);
    } catch (err) {
      out.push(`เปลี่ยนชื่อบัญชีบอทไม่ได้: ${err.message}\n-# Discord ให้เปลี่ยนชื่อบอทได้ประมาณ 2 ครั้งต่อชั่วโมง หรือเปลี่ยนเองที่ Developer Portal > Bot > Username`);
    }
  }
  if (nick != null) {
    const n = nick.trim() === '-' ? null : nick.trim().slice(0, 32);
    try {
      await i.guild.members.me.setNickname(n, `สั่งโดย ${i.user.username}`);
      out.push(n ? `ชื่อในเซิร์ฟ → **${n}**` : 'ลบชื่อในเซิร์ฟแล้ว (ใช้ชื่อบัญชีบอท)');
    } catch (err) {
      out.push(`เปลี่ยนชื่อในเซิร์ฟไม่ได้: ${err.message} (ให้ยศบอทมีสิทธิ์ เปลี่ยนชื่อเล่น)`);
    }
  }
  if (avatar) {
    try {
      await i.client.user.setAvatar(avatar.url);
      out.push('เปลี่ยนรูปบอทแล้ว');
    } catch (err) {
      out.push(`เปลี่ยนรูปบอทไม่ได้: ${err.message}`);
    }
  }
  T.sendLog(i.client, `<@${i.user.id}> แก้โปรไฟล์บอท:\n${out.join('\n')}`);
  return i.editReply(out.join('\n'));
}

module.exports = { staffCommand, staffEmbed, profileCommand };
