// utils/embeds.js
// ตัวสร้าง embed ที่ใช้ซ้ำหลายที่
const { EmbedBuilder } = require('discord.js');
const texts = require('../config/texts');
const { shopName } = require('../config/shop');
const { emo } = require('./emojis');

function storefrontEmbed() {
  return new EmbedBuilder()
    .setTitle(`${emo('shop')} ${shopName}`)
    .setDescription(texts.storefrontDescription)
    .setColor(0xf7a8d8)
    .setFooter({ text: `${shopName} • ระบบร้านค้าอัตโนมัติ` });
}

function productDetailEmbed({ product, categoryLabel }) {
  return new EmbedBuilder()
    .setTitle(`${emo('note')} รายละเอียดสินค้า`)
    .setDescription(texts.productDetail({ product, categoryLabel }))
    .setColor(0xf7a8d8);
}

function receiptEmbed(data) {
  return new EmbedBuilder()
    .setTitle(`${emo('receipt')} ใบเสร็จ`)
    .setDescription(texts.receipt(data))
    .setColor(0x57f287)
    .setTimestamp();
}

module.exports = {
  storefrontEmbed,
  productDetailEmbed,
  receiptEmbed,
};
