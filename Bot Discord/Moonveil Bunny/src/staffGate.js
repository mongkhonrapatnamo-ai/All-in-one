// Staff password gate, run by the router for every interaction after the spam guard.
// Customers are never stopped. Staff are asked for the password (adminLock.js) before any staff action,
// and the password button (lock:open) and pop-up (lock:modal) are answered here.
const { ActionRowBuilder, ButtonBuilder, ButtonStyle, ModalBuilder, TextInputBuilder, TextInputStyle } = require('discord.js');
const T = require('./theme.js');
const P = require('./perms.js');
const I = require('./i18n.js');
const S = require('./syslog.js');

// staff logs use the shop's language
const st = (key, vars) => I.t(key, vars, I.shopLang());

function lockModal(lang) {
  const t = I.tr(lang);
  return new ModalBuilder().setCustomId('lock:modal').setTitle(t('lock.title')).addComponents(
    new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('pw').setLabel(t('lock.label'))
      .setPlaceholder('xxxx-xxxx-xxxx-xxxx-xxxx-xxxx').setStyle(TextInputStyle.Short).setRequired(true).setMaxLength(100)));
}

function createStaffGate(staffLock) {
  async function onLockModal(i) {
    const t = I.tr(i);
    const r = await staffLock.tryUnlock(i.user.id, i.fields.getTextInputValue('pw').trim());
    if (r.ok) {
      S.info(st('lock.logOk'), st('lock.logOkDesc', { id: i.user.id, min: staffLock.unlockMs / 60e3, hours: staffLock.unlockMs / 3600e3 }), `unlock:${i.user.id}:${Date.now()}`);
      return i.reply({ content: t('lock.ok', { min: staffLock.unlockMs / 60e3, hours: staffLock.unlockMs / 3600e3 }), flags: T.EPHEMERAL });
    }
    if (r.lockedForMs > 0) {
      const min = Math.ceil(r.lockedForMs / 60e3);
      console.warn(`[LOCK] ${i.user.tag} is locked for ${min} minutes (too many wrong passwords)`);
      S.warn(st('lock.logLocked'), st('lock.logLockedDesc', { id: i.user.id, tag: i.user.tag, n: staffLock.maxTries, min }), `locked:${i.user.id}`);
      return i.reply({ content: t('lock.locked', { min }), flags: T.EPHEMERAL });
    }
    console.warn(`[LOCK] ${i.user.tag} entered a wrong staff password (${r.left} tries left)`);
    S.warn(st('lock.logWrong'), st('lock.logWrongDesc', { id: i.user.id, tag: i.user.tag, left: r.left }), `lockwrong:${i.user.id}:${r.left}`);
    return i.reply({ content: t('lock.wrong', { left: r.left }), flags: T.EPHEMERAL });
  }

  // true when the gate answered the interaction (the router stops there), false to carry on to the feature
  async function handle(i) {
    if (i.isButton() && i.customId === 'lock:open') { await i.showModal(lockModal(I.langOf(i))); return true; }
    if (i.isModalSubmit() && i.customId === 'lock:modal') { await onLockModal(i); return true; }
    if (!(P.isStaffAction(i) && P.isStaff(i) && !staffLock.isUnlocked(i.user.id))) return false;
    // a pop-up can't open another pop-up, so a timed-out amount/reason form gets a button instead
    if (i.isModalSubmit()) {
      await i.reply({
        content: I.tr(i)('lock.expired'), flags: T.EPHEMERAL,
        components: [new ActionRowBuilder().addComponents(
          new ButtonBuilder().setCustomId('lock:open').setLabel(I.tr(i)('lock.btn')).setStyle(ButtonStyle.Primary))]
      });
      return true;
    }
    await i.showModal(lockModal(I.langOf(i)));
    return true;
  }

  return { handle };
}

module.exports = { createStaffGate, lockModal };
