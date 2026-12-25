// utils/components.js
// ตัวช่วยสร้างปุ่ม (ใส่อีโมจิเฉพาะเมื่อมีค่าเท่านั้น เพื่อกัน error)
const { ButtonBuilder } = require('discord.js');
const { emo } = require('./emojis');

function button({ id, label, style, emoji, disabled = false }) {
  const builder = new ButtonBuilder()
    .setCustomId(id)
    .setLabel(label)
    .setStyle(style)
    .setDisabled(disabled);

  const symbol = emoji ? emo(emoji) : '';
  if (symbol) builder.setEmoji(symbol);

  return builder;
}

module.exports = { button };
