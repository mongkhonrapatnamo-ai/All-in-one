// /คู่มือ - how to use the bot, one page per topic picked from a menu
// Page text lives in locales/<lang>.json under guide.<page>.label / guide.<page>.body
const { ActionRowBuilder, StringSelectMenuBuilder } = require('discord.js');
const T = require('../theme.js');
const I = require('../i18n.js');

// page key -> who it is for (admin pages get the darker colour)
const PAGES = {
  start: 'all', topup: 'all', buy: 'all', library: 'all', ticket: 'all', addon: 'all',
  a_setup: 'admin', a_rooms: 'admin', a_staff: 'admin', a_content: 'admin', a_post: 'admin', a_money: 'admin', a_other: 'admin'
};

function guideMenu(selected = 'start', lang = 'th') {
  const tt = (k, v) => I.t(k, v, lang);
  return new ActionRowBuilder().addComponents(
    new StringSelectMenuBuilder().setCustomId('guide:page').setPlaceholder(tt('guide.placeholder'))
      .addOptions(Object.entries(PAGES).map(([value, who]) => ({
        label: tt(`guide.${value}.label`).slice(0, 100),
        value,
        description: tt('guide.for', { who: tt(`guide.who.${who}`) }).slice(0, 100),
        default: value === selected
      })))
  );
}

function guidePage(key = 'start', lang = 'th') {
  const k = key in PAGES ? key : 'start';
  const tt = (x, v) => I.t(x, v, lang);
  return {
    embeds: [T.embed(PAGES[k] === 'admin' ? T.COLORS.berry : T.COLORS.pink)
      .setTitle(tt('guide.title', { label: tt(`guide.${k}.label`) }))
      .setDescription(tt(`guide.${k}.body`, { brand: T.BRAND }).slice(0, 4096))],
    components: [guideMenu(k, lang)]
  };
}

module.exports = { guidePage, PAGES };
