// config/texts.js
// ข้อความที่บอทส่งให้ลูกค้าและแอดมิน แก้ถ้อยคำได้ที่นี่
const { emo } = require('../utils/emojis');
const { commandNames } = require('./shop');

const storefrontDescription = [
  'ร้านค้าสำเร็จ Moonveil bunny 🐰 จะได้รับงานใน DM ส่วนตัวของลูกค้าเลยค่ะ',
  '',
  '**วิธีการซื้อสินค้า**',
  '• กด [ดูสินค้า] เพื่อเลือกหมวดหมู่',
  '• เช็ครายละเอียดสินค้าดีๆ ก่อนซื้อนะ',
  '• กด [เติมเงิน] ซอง TrueMoney เข้าทันทีเลย (1 บาท = 1 พอยต์)',
  '• กด [เช็คเงิน] เพื่อดูยอดที่เหลือ',
  '• หากใช้ธนาคารกดตั๋วมาแจ้งสลิปรับพอยต์ก่อนน้าา',
  `• กด [คลังของฉัน] เพื่อรับไฟล์ที่เคยซื้ออีกครั้ง ! ! หากไม่ขึ้นกดตั๋วแจ้งได้เลย`,
  '',
  `${emo('warn')} คำเตือน: "หากไม่ใช่งานที่สามารถแจกได้ห้ามส่งต่อ นะ" ทางเราไม่คืนเงินนะคะถ้าเติมยอดเกิน ขออภัยด้วยจริงๆค่ะ ${emo('wing2')} ${emo('ribbon')} ขอบคุณที่ใช้บริการนะคะ ${emo('ribbon')} ${emo('wing1')}`,
].join('\n');

const addonIntro = 'ขอบคุณที่เลือกค่ะ โปรดระบุรูปแบบที่ต้องการได้เลยนะคะ';

function productDetail({ product, categoryLabel }) {
  return [
    `${product.name} ${emo('note')} ราคา ${product.price} พอยต์ ${emo('fire')} สิทธิ์สินค้า : ${product.productRights} ${emo('pinned')} หมวดหมู่ : ${categoryLabel}`,
    `ส่งงานทาง DM เท่านั้นนะคะ ${emo('moon')} รับงานได้ตลอดเพียงแค่ /${commandNames.inventory} สิทธิ์ผู้ซื้อ : ${product.buyerRights}`,
  ].join('\n');
}

function receipt({ productName, orderCode, productRights, price, balance, buyerRights }) {
  return [
    `ใบเสร็จ 🧾 : ${productName} ${emo('note')}`,
    'ขอบคุณที่อุดหนุน Moonveil bunny นะคะ 🐰',
    `${emo('pinned')} รหัสสินค้า ${orderCode} เก็บรหัสดีๆ นะคะ ${emo('note')}`,
    `สินค้าเป็น ${productRights} ราคา ${price} พอยต์`,
    `ยอดคงเหลือ : ${balance} ${emo('fire')}`,
    `สิทธิ์ของผู้ซื้อ ${emo('hourglass')}`,
    `${buyerRights}`,
    `ไฟล์หายหาไม่เจอ /${commandNames.inventory} ได้เลย ${emo('bunny')}`,
  ].join('\n');
}

module.exports = {
  storefrontDescription,
  addonIntro,
  productDetail,
  receipt,
};
