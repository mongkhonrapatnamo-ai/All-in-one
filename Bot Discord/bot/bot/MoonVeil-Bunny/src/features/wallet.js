// Wallet: /เช็คเงิน, /เติมเงิน (TrueMoney gift voucher), /เงิน (admin)
const {
  ActionRowBuilder, ButtonBuilder, ButtonStyle, ModalBuilder, TextInputBuilder, TextInputStyle
} = require('discord.js');
const db = require('../db.js');
const T = require('../theme.js');

let tmw = null;
function voucherLib() {
  if (!tmw) tmw = require('@riiixch/tmw-voucher');
  return tmw;
}

const VOUCHER_ERRORS = {
  TARGET_USER_REDEEMED: 'ซองนี้ถูกรับเข้าร้านไปแล้วค่ะ',
  VOUCHER_OUT_OF_STOCK: 'ซองนี้มีคนรับไปหมดแล้วค่ะ',
  VOUCHER_EXPIRED: 'ซองนี้หมดอายุแล้ว (เกิน 72 ชั่วโมง)',
  VOUCHER_NOT_FOUND: 'ไม่พบซองนี้ ลองเช็คลิงก์อีกครั้งน้า',
  CANNOT_GET_OWN_VOUCHER: 'ซองนี้สร้างจากเบอร์ของร้านเอง รับไม่ได้ค่ะ',
  INTERNAL_ERROR: 'ระบบ TrueMoney ขัดข้องชั่วคราว ลองใหม่อีกครั้งน้า'
};

// ---------- customer: balance ----------
function balanceEmbed(user, { forAdmin = false } = {}) {
  const w = db.getWallet(user.id);
  const recent = db.getLedger({ userId: user.id, limit: forAdmin ? 15 : 5 });
  const e = T.embed()
    .setAuthor({ name: user.displayName || user.username, iconURL: user.displayAvatarURL() })
    .setTitle(forAdmin ? 'กระเป๋าของสมาชิก' : 'กระเป๋าของฉัน')
    .addFields(
      { name: 'พอยต์คงเหลือ', value: `**${T.pts(w.points)}**`, inline: true },
      { name: 'เติมสะสม', value: `${w.deposited.toLocaleString('en-US')} บาท`, inline: true },
      { name: 'ใช้ไปแล้ว', value: T.pts(w.spent), inline: true },
      { name: forAdmin ? 'ประวัติล่าสุด' : 'รายการล่าสุด', value: recent.length ? recent.map(r => T.ledgerLine(r)).join('\n') : '-# ยังไม่มีรายการ' }
    );
  if (!forAdmin) e.setDescription('-# เติมพอยต์ได้ที่ /เติมเงิน · 1 บาท = 1 พอยต์');
  return e;
}

// ---------- customer: top-up ----------
function topupEmbed() {
  return T.embed()
    .setTitle('เติมพอยต์ด้วยซอง TrueMoney')
    .setDescription(
      'พอยต์เข้ากระเป๋าทันที ไม่ต้องรอแอดมินค่ะ\n\n' +
      '**1.** เปิดแอป TrueMoney แล้วสร้างซองของขวัญ แบ่งให้ **1 คน**\n' +
      '**2.** คัดลอกลิงก์ซอง\n' +
      '**3.** กดปุ่ม **ใส่ลิงก์ซอง** ด้านล่าง แล้ววางลิงก์\n\n' +
      '-# 1 บาท = 1 พอยต์ · ลิงก์ซองใช้ได้ครั้งเดียว อย่าส่งให้คนอื่นน้า'
    );
}

function topupButtons() {
  return [new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId('topup:open').setLabel('ใส่ลิงก์ซอง').setStyle(ButtonStyle.Primary),
    new ButtonBuilder().setCustomId('wallet:me').setLabel('เช็คเงิน').setStyle(ButtonStyle.Secondary)
  )];
}

function topupModal() {
  return new ModalBuilder().setCustomId('topup:modal').setTitle('เติมพอยต์ด้วยซอง TrueMoney').addComponents(
    new ActionRowBuilder().addComponents(
      new TextInputBuilder().setCustomId('url').setLabel('ลิงก์ซองของขวัญ')
        .setPlaceholder('https://gift.truemoney.com/campaign/?v=...').setStyle(TextInputStyle.Short).setRequired(true)
    )
  );
}

const busy = new Set(); // one redeem at a time per user

async function redeem(interaction, url) {
  const user = interaction.user;
  if (busy.has(user.id)) {
    return interaction.editReply({ content: 'กำลังตรวจซองก่อนหน้าอยู่ รอสักครู่น้า' });
  }
  const phone = String(process.env.TRUEMONEY_PHONE || '').replace(/[^0-9]/g, '');
  if (phone.length !== 10) {
    return interaction.editReply({ content: 'ร้านยังไม่ได้ตั้งเบอร์รับเงิน ติดต่อแอดมินก่อนน้า' });
  }
  const { redeemVoucher, extractVoucherCode } = voucherLib();
  const code = extractVoucherCode(String(url || '').trim());
  if (!code) {
    return interaction.editReply({ content: 'ลิงก์ซองไม่ถูกต้องค่ะ ตัวอย่าง `https://gift.truemoney.com/campaign/?v=...`' });
  }

  busy.add(user.id);
  try {
    let res;
    try {
      res = await redeemVoucher(phone, code);
    } catch (err) {
      const lib = voucherLib();
      let msg = VOUCHER_ERRORS[err.code] || err.message;
      if (err instanceof lib.TmwMaintenanceError) msg = 'ระบบซอง TrueMoney ปิดปรับปรุงชั่วคราว ลองใหม่ภายหลังน้า';
      else if (err instanceof lib.TmwNetworkError) msg = 'เชื่อมต่อ TrueMoney ไม่ได้ ลองใหม่อีกครั้งน้า';
      else if (err instanceof lib.TmwInvalidUrlError || err instanceof lib.TmwValidationError) msg = 'ลิงก์ซองไม่ถูกต้องค่ะ';
      throw new Error(msg);
    }
    if (!res || !res.success) {
      throw new Error(VOUCHER_ERRORS[res && res.code] || (res && res.message) || 'รับเงินจากซองนี้ไม่ได้ค่ะ');
    }
    const baht = Number(res.amountBaht ?? (res.amountSatang ? res.amountSatang / 100 : 0));
    const amount = Math.floor(baht);
    if (!(amount > 0)) throw new Error('ยอดเงินในซองไม่ถูกต้องค่ะ');

    const tx = db.changePoints(user.id, amount, 'topup', { note: 'ซอง TrueMoney', ref: code });
    console.log(`[TOPUP] ${user.tag} +${amount} -> ${tx.balanceAfter}`);
    T.sendLog(interaction.client, T.embed(T.COLORS.ok).setTitle('เติมเงินเข้า')
      .setDescription(`<@${user.id}> เติม **${amount.toLocaleString('en-US')} บาท** ผ่านซอง TrueMoney\nคงเหลือ ${T.pts(tx.balanceAfter)} · \`${tx.id}\``).setTimestamp());

    return interaction.editReply({
      embeds: [T.embed(T.COLORS.ok).setTitle('เติมพอยต์สำเร็จ')
        .setDescription(`ได้รับ **+${T.pts(amount)}** แล้วค่ะ ขอบคุณน้า\nคงเหลือ **${T.pts(tx.balanceAfter)}**\n-# รหัสรายการ \`${tx.id}\``)]
    });
  } catch (err) {
    console.warn(`[TOPUP FAILED] ${user.tag}: ${err.message}`);
    return interaction.editReply({
      content: `เติมเงินไม่สำเร็จ: ${err.message}\n-# ถ้ายังไม่ได้ เปิดตั๋วแล้วแนบลิงก์ซองให้แอดมินช่วยดูได้เลยค่ะ`
    });
  } finally {
    busy.delete(user.id);
  }
}

// ---------- admin: /เงิน ----------
async function adminMoney(interaction) {
  const sub = interaction.options.getSubcommand();
  const target = interaction.options.getUser('สมาชิก');

  if (sub === 'เช็ค') {
    return interaction.reply({ embeds: [balanceEmbed(target, { forAdmin: true })], flags: T.EPHEMERAL });
  }

  if (sub === 'เพิ่ม' || sub === 'หัก') {
    const amount = interaction.options.getInteger('จำนวน');
    const reason = interaction.options.getString('เหตุผล') || '';
    const asDeposit = sub === 'เพิ่ม' && interaction.options.getBoolean('นับเป็นยอดเติม') === true;
    if (target.bot) return interaction.reply({ content: 'ให้พอยต์บอทไม่ได้ค่ะ', flags: T.EPHEMERAL });
    let tx;
    try {
      tx = db.changePoints(target.id, sub === 'เพิ่ม' ? amount : -amount,
        asDeposit ? 'topup' : (sub === 'เพิ่ม' ? 'admin_add' : 'admin_remove'),
        { note: reason || (asDeposit ? 'แอดมินเติมให้' : ''), by: interaction.user.id });
    } catch (err) {
      if (err.message === 'INSUFFICIENT_FUNDS') {
        return interaction.reply({ content: `หักไม่ได้ <@${target.id}> มีแค่ ${T.pts(err.current)} ค่ะ`, flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
      }
      throw err;
    }
    const verb = sub === 'เพิ่ม' ? 'เพิ่ม' : 'หัก';
    T.sendLog(interaction.client, T.embed(T.COLORS.berry).setTitle(`แอดมิน${verb}พอยต์`)
      .setDescription(`<@${interaction.user.id}> ${verb} **${T.pts(amount)}** ${sub === 'เพิ่ม' ? 'ให้' : 'จาก'} <@${target.id}>` +
        `${asDeposit ? ' (นับเป็นยอดเติม)' : ''}\nเหตุผล: ${reason || '-'}\nคงเหลือ ${T.pts(tx.balanceAfter)} · \`${tx.id}\``).setTimestamp());
    return interaction.reply({
      content: `${verb} **${T.pts(amount)}** ${sub === 'เพิ่ม' ? 'ให้' : 'จาก'} <@${target.id}> แล้ว · คงเหลือ **${T.pts(tx.balanceAfter)}**`,
      flags: T.EPHEMERAL, allowedMentions: { parse: [] }
    });
  }

  if (sub === 'ตรวจสอบ') {
    const type = interaction.options.getString('ประเภท');
    const limit = interaction.options.getInteger('จำนวนรายการ') || 15;
    const rows = db.getLedger({ type, limit });
    const e = T.embed(T.COLORS.berry).setTitle(type ? `รายการ${T.TX_LABEL[type]}ล่าสุด` : 'เงินเข้าออกล่าสุดทั้งร้าน')
      .setDescription(rows.length ? rows.map(r => `${T.ledgerLine(r, true)}${r.by ? ` · โดย <@${r.by}>` : ''} · \`${r.id}\``).join('\n').slice(0, 4000) : 'ยังไม่มีรายการค่ะ');
    return interaction.reply({ embeds: [e], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
  }

  if (sub === 'อันดับ') {
    const top = Object.entries(db.raw().wallets).sort((a, b) => b[1].points - a[1].points).slice(0, 15);
    const total = Object.values(db.raw().wallets).reduce((s, w) => s + w.points, 0);
    const e = T.embed(T.COLORS.berry).setTitle('พอยต์คงค้างในร้าน')
      .setDescription(
        `รวมทุกคน **${T.pts(total)}**\n\n` +
        (top.length ? top.map(([id, w], i) => `\`${String(i + 1).padStart(2)}\` <@${id}> · ${T.pts(w.points)}`).join('\n') : 'ยังไม่มีใครมีพอยต์')
      );
    return interaction.reply({ embeds: [e], flags: T.EPHEMERAL, allowedMentions: { parse: [] } });
  }
}

module.exports = { balanceEmbed, topupEmbed, topupButtons, topupModal, redeem, adminMoney };
