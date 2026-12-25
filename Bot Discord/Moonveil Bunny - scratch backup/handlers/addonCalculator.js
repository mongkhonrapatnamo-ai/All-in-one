// handlers/addonCalculator.js
// เครื่องคิดราคาแอดออน: เลือกออปชัน -> กรอกจำนวน -> เลือกประเภทงาน -> ยืนยันสั่งทำ
const {
  ActionRowBuilder,
  ButtonStyle,
  EmbedBuilder,
  ModalBuilder,
  StringSelectMenuBuilder,
  TextInputBuilder,
  TextInputStyle,
} = require('discord.js');
const shop = require('../config/shop');
const texts = require('../config/texts');
const { Draft } = require('../models');
const { computeAddonPrice, requiredQuantityKeys } = require('../services/pricing');
const { placeAddonOrder } = require('../services/addonOrders');
const { postOrderToQueue, refundOrder } = require('./orders');
const { button } = require('../utils/components');
const { checkCooldown } = require('../utils/cooldown');
const { formatPoints } = require('../utils/format');
const { replyEphemeral, replyError } = require('../utils/reply');
const { ShopError } = require('../utils/errors');
const { logAction } = require('../utils/logger');

const DRAFT_TTL_MS = shop.draftTtlMinutes * 60 * 1000;
const NO_MULTIPLIER = [{ key: 'none', label: 'ไม่คูณ', value: 1 }];

function rulesFor(categoryKey) {
  if (categoryKey === 'addon') return shop.addon;
  if (categoryKey === 'addon_plus') return shop.addonPlus;
  throw new ShopError('UNKNOWN_CATEGORY', 'ไม่รู้จักหมวดแอดออนนี้');
}

function labelOf(categoryKey) {
  const category = shop.categories.find((item) => item.key === categoryKey);
  return category ? category.label : categoryKey;
}

function pickDraft(draft) {
  return {
    userId: draft.userId,
    categoryKey: draft.categoryKey,
    selections: draft.selections,
    multiplier: draft.multiplier,
    quantities: draft.quantities,
  };
}

async function loadDraft(userId) {
  const draft = await Draft.findOne({ userId }).lean();
  if (!draft || draft.expiresAt.getTime() <= Date.now()) return null;
  return draft;
}

async function saveDraft(fields) {
  return Draft.findOneAndUpdate(
    { userId: fields.userId },
    { ...fields, expiresAt: new Date(Date.now() + DRAFT_TTL_MS) },
    { upsert: true, new: true, setDefaultsOnInsert: true }
  ).lean();
}

async function restoreDraft(draft) {
  await saveDraft(pickDraft(draft));
}

async function loadActiveDraft(interaction) {
  const draft = await loadDraft(interaction.user.id);
  if (!draft) {
    await replyError(interaction, 'หมดเวลาแล้วค่ะ กรุณาเริ่มเลือกใหม่จากหน้าร้าน');
    return null;
  }
  return draft;
}

function missingQuantityKeys(draft) {
  const rules = rulesFor(draft.categoryKey);
  return requiredQuantityKeys(rules.options, draft.selections).filter(
    (key) => draft.quantities[key] === undefined || draft.quantities[key] === null
  );
}

function priceFor(draft) {
  const rules = rulesFor(draft.categoryKey);
  const multipliers = rules.multipliers || NO_MULTIPLIER;
  const multiplier = multipliers.find((item) => item.key === draft.multiplier) || multipliers[0];

  const result = computeAddonPrice({
    basePrice: rules.basePrice,
    options: rules.options,
    selectedKeys: draft.selections,
    quantities: draft.quantities,
    multiplier: multiplier.value,
    quantityMin: rules.quantityMin,
    quantityMax: rules.quantityMax,
  });
  return { ...result, multiplierLabel: multiplier.label };
}

function describePrice(draft) {
  if (missingQuantityKeys(draft).length > 0) {
    return { ready: false, text: 'กรอกจำนวนให้ครบก่อนนะคะ (กดปุ่ม "กรอกจำนวน")' };
  }

  try {
    const price = priceFor(draft);
    const lines = price.lines.map(
      (line) => `• ${line.label}${line.quantity > 1 ? ` x${line.quantity}` : ''} = ${formatPoints(line.subtotal)}`
    );
    if (price.multiplier !== 1) lines.push(`• ประเภทงาน: ${price.multiplierLabel}`);
    return { ready: true, price, text: lines.join('\n') };
  } catch (err) {
    return { ready: false, text: err.message };
  }
}

function renderPanel(draft) {
  const rules = rulesFor(draft.categoryKey);
  const status = describePrice(draft);

  const embed = new EmbedBuilder()
    .setTitle(`🧾 เครื่องคิดราคา • ${labelOf(draft.categoryKey)}`)
    .setDescription(`${texts.addonIntro}\n\n${status.text}`)
    .setColor(0xf7a8d8)
    .addFields({
      name: 'ยอดรวม',
      value: status.ready ? formatPoints(status.price.total) : '-',
      inline: true,
    });

  const rows = [
    new ActionRowBuilder().addComponents(
      new StringSelectMenuBuilder()
        .setCustomId('addon:opts')
        .setPlaceholder('เลือกออปชัน (เลือกได้หลายอย่าง)')
        .setMinValues(0)
        .setMaxValues(rules.options.length)
        .addOptions(
          rules.options.map((option) => ({
            label: option.label.slice(0, 100),
            value: option.key,
            description: option.quantity
              ? `${option.price} พอยต์ต่อชิ้น (ต้องกรอกจำนวน)`
              : `${option.price} พอยต์`,
            default: draft.selections.includes(option.key),
          }))
        )
    ),
  ];

  if (rules.multipliers) {
    rows.push(
      new ActionRowBuilder().addComponents(
        new StringSelectMenuBuilder()
          .setCustomId('addon:mult')
          .setPlaceholder('เลือกประเภทงาน')
          .addOptions(
            rules.multipliers.map((item) => ({
              label: item.label,
              value: item.key,
              default: item.key === draft.multiplier,
            }))
          )
      )
    );
  }

  const hasQuantityChoices = rules.options.some((option) => option.quantity);
  const hasQuantitySelected = requiredQuantityKeys(rules.options, draft.selections).length > 0;
  const actions = [];
  if (hasQuantityChoices) {
    actions.push(
      button({ id: 'addon:qty', label: 'กรอกจำนวน', style: ButtonStyle.Secondary, disabled: !hasQuantitySelected })
    );
  }
  actions.push(
    button({ id: 'addon:confirm', label: 'ยืนยันสั่งทำ', style: ButtonStyle.Success, disabled: !status.ready }),
    button({ id: 'addon:cancel', label: 'ยกเลิก', style: ButtonStyle.Danger })
  );
  rows.push(new ActionRowBuilder().addComponents(...actions));

  return { embeds: [embed], components: rows };
}

async function refreshPanel(interaction, draft) {
  const payload = renderPanel(draft);
  try {
    await interaction.update(payload);
  } catch (err) {
    logAction(`อัปเดตหน้าคิดราคาไม่ได้ ส่งหน้าใหม่แทน: ${err.message}`);
    await replyEphemeral(interaction, payload);
  }
}

function buildSummary(price, categoryLabel) {
  const lines = price.lines.map(
    (line) => `${line.label}${line.quantity > 1 ? ` x${line.quantity}` : ''} = ${line.subtotal}`
  );
  lines.push(`ยอดก่อนคูณ = ${price.subtotal}`);
  if (price.multiplier !== 1) lines.push(`ประเภทงาน: ${price.multiplierLabel} (x${price.multiplier})`);
  lines.push(`ยอดรวม = ${price.total} พอยต์`);
  return `หมวด: ${categoryLabel}\n${lines.join('\n')}`;
}

async function startAddonFlow(interaction, category) {
  const draft = await saveDraft({
    userId: interaction.user.id,
    categoryKey: category.key,
    selections: [],
    multiplier: 'none',
    quantities: {},
  });
  await replyEphemeral(interaction, renderPanel(draft));
}

async function onOptionsChange(interaction) {
  const draft = await loadActiveDraft(interaction);
  if (!draft) return;

  const rules = rulesFor(draft.categoryKey);
  const validKeys = new Set(rules.options.map((option) => option.key));
  // "ไม่มีออปชัน" ใช้เป็นค่าว่าง จึงตัดออกถ้าเลือกมาพร้อมออปชันอื่น
  const selections = interaction.values.filter((key) => key !== 'none' && validKeys.has(key));

  const quantityKeys = new Set(requiredQuantityKeys(rules.options, selections));
  const quantities = Object.fromEntries(
    Object.entries(draft.quantities || {}).filter(([key]) => quantityKeys.has(key))
  );

  const saved = await saveDraft({ ...pickDraft(draft), selections, quantities });
  await refreshPanel(interaction, saved);
}

async function onMultiplierChange(interaction) {
  const draft = await loadActiveDraft(interaction);
  if (!draft) return;

  const rules = rulesFor(draft.categoryKey);
  const value = interaction.values[0];
  if (!(rules.multipliers || []).some((item) => item.key === value)) {
    await replyError(interaction, 'ประเภทงานนี้ไม่ถูกต้องค่ะ');
    return;
  }

  const saved = await saveDraft({ ...pickDraft(draft), multiplier: value });
  await refreshPanel(interaction, saved);
}

async function openQuantityModal(interaction) {
  const draft = await loadActiveDraft(interaction);
  if (!draft) return;

  const rules = rulesFor(draft.categoryKey);
  const min = rules.quantityMin ?? 1;
  const max = rules.quantityMax ?? 20;
  const keys = requiredQuantityKeys(rules.options, draft.selections).slice(0, 5);

  if (keys.length === 0) {
    await replyError(interaction, 'ยังไม่ได้เลือกออปชันที่ต้องกรอกจำนวนค่ะ');
    return;
  }

  const rows = keys.map((key) => {
    const option = rules.options.find((item) => item.key === key);
    const input = new TextInputBuilder()
      .setCustomId(key)
      .setLabel(option.label.slice(0, 45))
      .setStyle(TextInputStyle.Short)
      .setRequired(true)
      .setMaxLength(3)
      .setPlaceholder(`ตั้งแต่ ${min} ถึง ${max}`);
    if (draft.quantities[key] !== undefined) input.setValue(String(draft.quantities[key]));
    return new ActionRowBuilder().addComponents(input);
  });

  const modal = new ModalBuilder()
    .setCustomId('addon:qty:submit')
    .setTitle('กรอกจำนวน')
    .addComponents(...rows);
  await interaction.showModal(modal);
}

async function submitQuantities(interaction) {
  const draft = await loadDraft(interaction.user.id);
  if (!draft) {
    await replyError(interaction, 'หมดเวลาแล้วค่ะ กรุณาเริ่มเลือกใหม่จากหน้าร้าน');
    return;
  }

  const rules = rulesFor(draft.categoryKey);
  const min = rules.quantityMin ?? 1;
  const max = rules.quantityMax ?? 20;
  const quantities = { ...(draft.quantities || {}) };

  for (const key of requiredQuantityKeys(rules.options, draft.selections)) {
    let raw = '';
    try {
      raw = interaction.fields.getTextInputValue(key);
    } catch {
      raw = '';
    }

    const number = Number(String(raw).trim());
    if (!Number.isSafeInteger(number) || number < min || number > max) {
      await replyError(interaction, `จำนวนต้องเป็นจำนวนเต็มตั้งแต่ ${min} ถึง ${max} ค่ะ`);
      return;
    }
    quantities[key] = number;
  }

  const saved = await saveDraft({ ...pickDraft(draft), quantities });
  await refreshPanel(interaction, saved);
}

async function cancelFlow(interaction) {
  await Draft.deleteOne({ userId: interaction.user.id });
  await interaction.update({ content: 'ยกเลิกการสั่งทำแล้วค่ะ', embeds: [], components: [] });
}

async function confirmOrder(interaction) {
  const wait = checkCooldown(interaction.user.id, 'buy', shop.cooldownMs.buy);
  if (wait > 0) {
    await replyError(interaction, `กดช้าๆ หน่อยนะคะ รออีก ${wait} วินาที`);
    return;
  }

  // ดึง draft ออกแบบ atomic เพื่อกันกดยืนยันรัวๆ แล้วสั่งซ้ำ
  const claimed = await Draft.findOneAndDelete({ userId: interaction.user.id }).lean();
  if (!claimed || claimed.expiresAt.getTime() <= Date.now()) {
    await replyError(interaction, 'หมดเวลาหรือไม่พบรายการที่เลือก กรุณาเริ่มเลือกใหม่จากหน้าร้านค่ะ');
    return;
  }

  await interaction.deferUpdate();

  const status = describePrice(claimed);
  if (!status.ready) {
    await restoreDraft(claimed);
    await interaction.editReply({ content: `❌ ${status.text}` });
    return;
  }

  const price = status.price;
  const summary = buildSummary(price, labelOf(claimed.categoryKey));

  let placed;
  try {
    placed = await placeAddonOrder({
      userId: interaction.user.id,
      interactionId: interaction.id,
      categoryKey: claimed.categoryKey,
      summary,
      total: price.total,
    });
  } catch (err) {
    logAction(`สั่งทำแอดออนไม่สำเร็จ: ${err.stack || err.message}`, 'ERROR');
    await restoreDraft(claimed);
    await interaction.editReply({
      content: '❌ เกิดข้อผิดพลาดระหว่างสั่งทำ ระบบยังไม่ได้หักพอยต์ กรุณาลองใหม่อีกครั้งค่ะ',
    });
    return;
  }

  if (placed.duplicate) {
    await interaction.editReply({ content: '⏳ คำสั่งนี้ถูกรับไปแล้วค่ะ', embeds: [], components: [] });
    return;
  }

  if (placed.insufficient) {
    await restoreDraft(claimed);
    const shortage = price.total - placed.balance;
    await interaction.editReply({
      content:
        `❌ พอยต์ไม่พอค่ะ ยอดรวม ${formatPoints(price.total)} ยอดคงเหลือ ${formatPoints(placed.balance)} ` +
        `ขาดอีก ${formatPoints(shortage)}\nกด [เติมเงิน] ที่หน้าร้านได้เลยนะคะ`,
    });
    return;
  }

  try {
    await postOrderToQueue(interaction.client, placed.order);
  } catch (err) {
    logAction(`ส่งคำสั่งเข้าคิวไม่สำเร็จ: ${err.stack || err.message}`, 'ERROR');
    try {
      const refund = await refundOrder(interaction.client, placed.order, {
        actorId: interaction.user.id,
        note: 'ส่งเข้าคิวไม่สำเร็จ คืนพอยต์อัตโนมัติ',
      });
      await interaction.editReply({
        content:
          `❌ ส่งคำสั่งเข้าคิวไม่สำเร็จ ระบบคืนพอยต์ให้แล้วค่ะ (ยอดคงเหลือ ${formatPoints(refund.balance)})\n` +
          'กรุณาลองสั่งใหม่อีกครั้งค่ะ',
        embeds: [],
        components: [],
      });
    } catch (refundErr) {
      logAction(
        `คืนพอยต์ของ ${placed.order.orderCode} ไม่สำเร็จ ต้องตรวจสอบด้วยตนเอง: ${refundErr.message}`,
        'ERROR'
      );
      await interaction.editReply({
        content: `❌ ส่งเข้าคิวไม่สำเร็จ และคืนพอยต์ไม่สำเร็จ กรุณาแจ้งแอดมินพร้อมรหัส ${placed.order.orderCode}`,
        embeds: [],
        components: [],
      });
    }
    return;
  }

  await interaction.editReply({
    content:
      `✅ รับคำสั่งทำแอดออนแล้วค่ะ รหัส ${placed.order.orderCode}\n` +
      `ยอด ${formatPoints(price.total)} • ยอดคงเหลือ ${formatPoints(placed.balance)}\n` +
      'แอดมินจะติดต่อกลับทาง DM เมื่อเสร็จนะคะ',
    embeds: [],
    components: [],
  });
}

async function handleInteraction(interaction) {
  if (interaction.isStringSelectMenu()) {
    if (interaction.customId === 'addon:opts') {
      await onOptionsChange(interaction);
      return true;
    }
    if (interaction.customId === 'addon:mult') {
      await onMultiplierChange(interaction);
      return true;
    }
    return false;
  }

  if (interaction.isButton()) {
    if (interaction.customId === 'addon:qty') {
      await openQuantityModal(interaction);
      return true;
    }
    if (interaction.customId === 'addon:confirm') {
      await confirmOrder(interaction);
      return true;
    }
    if (interaction.customId === 'addon:cancel') {
      await cancelFlow(interaction);
      return true;
    }
    return false;
  }

  if (interaction.isModalSubmit() && interaction.customId === 'addon:qty:submit') {
    await submitQuantities(interaction);
    return true;
  }

  return false;
}

module.exports = { handleInteraction, startAddonFlow };
