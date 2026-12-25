// services/delivery.js
// เก็บไฟล์สินค้าในห้องเก็บไฟล์ และส่งให้ลูกค้าทาง DM
const { env } = require('../config/env');
const { ShopError } = require('../utils/errors');
const { receiptEmbed } = require('../utils/embeds');
const { logAction } = require('../utils/logger');

async function storeFileInVault(client, { url, name, size, productCode }) {
  const maxBytes = env.MAX_UPLOAD_MB * 1024 * 1024;
  if (size > maxBytes) {
    throw new ShopError('FILE_TOO_LARGE', `ไฟล์ใหญ่เกิน ${env.MAX_UPLOAD_MB} MB (ปรับได้ที่ MAX_UPLOAD_MB)`);
  }

  const channel = await client.channels.fetch(env.FILE_VAULT_CHANNEL_ID);
  const message = await channel.send({
    content: `สินค้า ${productCode}`,
    files: [{ attachment: url, name }],
  });

  // เก็บแค่ ID ของข้อความ ลิงก์ดาวน์โหลดจะดึงใหม่ทุกครั้งที่ส่ง (ลิงก์ของ Discord หมดอายุได้)
  return { channelId: channel.id, messageId: message.id, fileName: name };
}

async function loadVaultFiles(client, vault) {
  if (!vault || !vault.channelId || !vault.messageId) {
    throw new Error('สินค้านี้ยังไม่มีไฟล์ในห้องเก็บไฟล์');
  }
  const channel = await client.channels.fetch(vault.channelId);
  const message = await channel.messages.fetch(vault.messageId);
  const files = [...message.attachments.values()].map((file) => ({
    attachment: file.url,
    name: file.name,
  }));
  if (files.length === 0) {
    throw new Error('ไม่พบไฟล์ของสินค้านี้ในห้องเก็บไฟล์');
  }
  return files;
}

function describeDeliveryError(err) {
  if (err.code === 50007) return 'DM ของคุณปิดอยู่หรือบอทถูกบล็อก';
  if (err.code === 40005) return 'ไฟล์ใหญ่เกินขนาดที่ Discord รับส่งได้';
  return err.message || 'ส่งไม่สำเร็จ';
}

/** ส่งใบเสร็จพร้อมไฟล์ (หรือลิงก์) เข้า DM ของลูกค้า */
async function deliverProduct(client, { userId, product, orderCode, balance, price = product.price }) {
  try {
    const payload = {
      embeds: [
        receiptEmbed({
          productName: product.name,
          orderCode,
          productRights: product.productRights,
          price,
          balance,
          buyerRights: product.buyerRights,
        }),
      ],
    };

    if (product.delivery === 'file') {
      payload.files = await loadVaultFiles(client, product.vault);
    } else {
      payload.content = `ลิงก์ไฟล์ของคุณ: ${product.link}`;
    }

    const user = await client.users.fetch(userId);
    await user.send(payload);
    return { ok: true };
  } catch (err) {
    logAction(`ส่งสินค้า ${orderCode} ทาง DM ไม่สำเร็จ: ${err.message}`, 'ERROR');
    return { ok: false, error: describeDeliveryError(err) };
  }
}

module.exports = { storeFileInVault, loadVaultFiles, deliverProduct, describeDeliveryError };
