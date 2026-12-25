// handlers/catalog.js
// ดูสินค้า: เลือกหมวด -> รายการสินค้า (แบ่งหน้า) -> รายละเอียด -> ปุ่มซื้อ
const {
  ActionRowBuilder,
  ButtonStyle,
  StringSelectMenuBuilder,
} = require('discord.js');
const shop = require('../config/shop');
const { listActiveProducts, findActiveProduct } = require('../services/products');
const { productDetailEmbed } = require('../utils/embeds');
const { button } = require('../utils/components');
const { replyEphemeral, replyError } = require('../utils/reply');
const { startAddonFlow } = require('./addonCalculator');

function categoryByKey(key) {
  return shop.categories.find((category) => category.key === key);
}

function categoryMenuPayload() {
  const menu = new StringSelectMenuBuilder()
    .setCustomId('catalog:category')
    .setPlaceholder('เลือกหมวดหมู่สินค้า')
    .addOptions(
      shop.categories.map((category) => ({
        label: category.label,
        value: category.key,
        description: category.kind === 'product' ? 'สินค้าสำเร็จรูป' : 'สั่งทำตามออปชัน',
      }))
    );

  return {
    content: '🛍️ เลือกหมวดหมู่ที่ต้องการดูค่ะ',
    components: [new ActionRowBuilder().addComponents(menu)],
  };
}

async function renderProductPage(categoryKey, requestedPage) {
  const category = categoryByKey(categoryKey);
  const products = await listActiveProducts(categoryKey);

  if (products.length === 0) {
    return { content: `หมวด ${category.label} ยังไม่มีสินค้าในตอนนี้ค่ะ`, components: [] };
  }

  const totalPages = Math.ceil(products.length / shop.pageSize);
  const page = Math.min(Math.max(requestedPage, 0), totalPages - 1);
  const slice = products.slice(page * shop.pageSize, page * shop.pageSize + shop.pageSize);

  const menu = new StringSelectMenuBuilder()
    .setCustomId('catalog:product')
    .setPlaceholder('เลือกสินค้าเพื่อดูรายละเอียด')
    .addOptions(
      slice.map((product) => ({
        label: product.name.slice(0, 100),
        description: `${product.price} พอยต์`,
        value: product.code,
      }))
    );

  const nav = new ActionRowBuilder().addComponents(
    button({
      id: `catalog:page:${categoryKey}:${page - 1}`,
      label: 'ก่อนหน้า',
      style: ButtonStyle.Secondary,
      disabled: page === 0,
    }),
    button({
      id: `catalog:page:${categoryKey}:${page + 1}`,
      label: 'ถัดไป',
      style: ButtonStyle.Secondary,
      disabled: page >= totalPages - 1,
    })
  );

  return {
    content: `**${category.label}** • หน้า ${page + 1}/${totalPages} • ทั้งหมด ${products.length} รายการ`,
    components: [new ActionRowBuilder().addComponents(menu), nav],
  };
}

async function handleInteraction(interaction) {
  if (interaction.isButton()) {
    if (interaction.customId === 'shop:browse') {
      await replyEphemeral(interaction, categoryMenuPayload());
      return true;
    }

    if (interaction.customId.startsWith('catalog:page:')) {
      const [, , categoryKey, page] = interaction.customId.split(':');
      await interaction.update(await renderProductPage(categoryKey, Number(page)));
      return true;
    }
    return false;
  }

  if (interaction.isStringSelectMenu()) {
    if (interaction.customId === 'catalog:category') {
      const category = categoryByKey(interaction.values[0]);
      if (!category) {
        await replyError(interaction, 'ไม่พบหมวดหมู่นี้');
        return true;
      }

      if (category.kind !== 'product') {
        await startAddonFlow(interaction, category);
        return true;
      }

      await replyEphemeral(interaction, await renderProductPage(category.key, 0));
      return true;
    }

    if (interaction.customId === 'catalog:product') {
      const product = await findActiveProduct(interaction.values[0]);
      if (!product) {
        await replyError(interaction, 'สินค้านี้ไม่พร้อมขายแล้วค่ะ');
        return true;
      }

      const category = categoryByKey(product.category);
      await replyEphemeral(interaction, {
        embeds: [
          productDetailEmbed({
            product,
            categoryLabel: category ? category.label : product.category,
          }),
        ],
        components: [
          new ActionRowBuilder().addComponents(
            button({
              id: `purchase:buy:${product.code}`,
              label: `ซื้อ ${product.price} พอยต์`,
              style: ButtonStyle.Success,
            })
          ),
        ],
      });
      return true;
    }
  }

  return false;
}

module.exports = { handleInteraction };
