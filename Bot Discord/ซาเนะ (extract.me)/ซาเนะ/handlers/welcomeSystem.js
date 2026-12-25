const { 
  SlashCommandBuilder, 
  EmbedBuilder, 
  PermissionFlagsBits,
  StringSelectMenuBuilder,
  ActionRowBuilder,
  ButtonBuilder,
  ButtonStyle,
  Events,
  ChannelType,
  ModalBuilder,
  TextInputBuilder,
  TextInputStyle
} = require('discord.js');
const { logAction } = require('../utils/logger');
const fs = require('fs').promises;
const path = require('path');

const welcomeSettings = new Map();
const testMessageIds = new Map(); // เก็บ ID ของข้อความทดสอบ { guildId: { join: messageId, leave: messageId } }
let isSettingsLoaded = false;

async function loadWelcomeSettings() {
  try {
    const data = await fs.readFile(path.join('data', 'welcome.json'), 'utf8');
    const settings = JSON.parse(data);
    welcomeSettings.clear();
    for (const [guildId, config] of Object.entries(settings)) {
      welcomeSettings.set(guildId, config);
    }
    isSettingsLoaded = true;
    console.log(`[WELCOME] ✅ โหลดการตั้งค่าสำเร็จ (${welcomeSettings.size} เซิร์ฟ)`);
    logAction(`✅ โหลดการตั้งค่าระบบต้อนรับสำเร็จ (${welcomeSettings.size} เซิร์ฟ)`);
  } catch (error) {
    if (error.code === 'ENOENT') {
      console.log('[WELCOME] 📝 สร้างไฟล์ welcome.json ใหม่');
      await fs.mkdir('data', { recursive: true });
      await saveWelcomeSettings();
      isSettingsLoaded = true;
    } else {
      console.error('[WELCOME] ❌ เกิดข้อผิดพลาด:', error);
    }
  }
}

async function saveWelcomeSettings() {
  try {
    const settings = Object.fromEntries(welcomeSettings);
    await fs.writeFile(
      path.join('data', 'welcome.json'),
      JSON.stringify(settings, null, 2)
    );
    console.log(`[WELCOME] 💾 บันทึกการตั้งค่าแล้ว`);
  } catch (error) {
    console.error('[WELCOME] ❌ ไม่สามารถบันทึก:', error);
  }
}

function replaceVariables(text, member, guild) {
  if (!text) return text;
  return text
    .replace(/{user}/g, `<@${member.id}>`)
    .replace(/{username}/g, member.user.username)
    .replace(/{tag}/g, member.user.tag)
    .replace(/{server}/g, guild.name)
    .replace(/{membercount}/g, guild.memberCount.toString())
    .replace(/{mention}/g, `<@${member.id}>`)
    .replace(/{id}/g, member.id);
}

const welcomeCommand = new SlashCommandBuilder()
  .setName('welcome')
  .setDescription('🎀 ตั้งค่าระบบต้อนรับ/ลาก่อนสมาชิก')
  .setDefaultMemberPermissions(PermissionFlagsBits.Administrator);

async function showWelcomeDashboard(interaction, isUpdate = false) {
  const guildId = interaction.guild.id;
  const settings = welcomeSettings.get(guildId) || {};

  const embed = new EmbedBuilder()
    .setTitle('🎀 ระบบต้อนรับ/ลาก่อนสมาชิก')
    .setDescription(
      '╭─────────────────────╮\n' +
      '│  🌟 Dashboard หลัก  │\n' +
      '╰─────────────────────╯\n\n' +
      '**📊 สถานะปัจจุบัน:**\n' +
      `┊ 👋 ข้อความต้อนรับ: ${settings.join ? '✅ เปิดใช้งาน' : '❌ ปิด'}\n` +
      `┊ 😢 ข้อความลาก่อน: ${settings.leave ? '✅ เปิดใช้งาน' : '❌ ปิด'}\n` +
      (settings.join ? `┊ 📢 ช่องต้อนรับ: <#${settings.join.channelId}>\n` : '') +
      (settings.leave ? `┊ 📢 ช่องลาก่อน: <#${settings.leave.channelId}>\n` : '')
    )
    .setColor(0xFF69B4)
    .setThumbnail(interaction.guild.iconURL())
    .setFooter({ text: 'ShieldCore Protection • ซาเนะ 💕' })
    .setTimestamp();

  const selectMenu = new StringSelectMenuBuilder()
    .setCustomId('welcome_settings_menu')
    .setPlaceholder('⚙️ เลือกการตั้งค่า...')
    .addOptions([
      {
        label: '1. ตั้งค่าข้อความต้อนรับ',
        description: 'แก้ไข Embed ข้อความต้อนรับสมาชิกใหม่',
        value: 'edit_join',
        emoji: '👋'
      },
      {
        label: '2. ตั้งค่าข้อความลาก่อน',
        description: 'แก้ไข Embed ข้อความลาก่อน',
        value: 'edit_leave',
        emoji: '😢'
      },
      {
        label: '3. เลือกช่องต้อนรับ',
        description: 'เปลี่ยนช่องแสดงข้อความต้อนรับ',
        value: 'select_join_channel',
        emoji: '📢'
      },
      {
        label: '4. เลือกช่องลาก่อน',
        description: 'เปลี่ยนช่องแสดงข้อความลาก่อน',
        value: 'select_leave_channel',
        emoji: '📢'
      },
      {
        label: '🔄 รีเฟรช Dashboard',
        description: 'อัปเดตข้อมูลล่าสุด',
        value: 'refresh',
        emoji: '🔄'
      }
    ]);

  const row1 = new ActionRowBuilder().addComponents(selectMenu);

  const buttons = new ActionRowBuilder().addComponents(
    new ButtonBuilder()
      .setCustomId('welcome_toggle_join')
      .setLabel(settings.join ? 'ปิดต้อนรับ' : 'เปิดต้อนรับ')
      .setStyle(settings.join ? ButtonStyle.Danger : ButtonStyle.Success)
      .setEmoji(settings.join ? '❌' : '✅'),
    new ButtonBuilder()
      .setCustomId('welcome_toggle_leave')
      .setLabel(settings.leave ? 'ปิดลาก่อน' : 'เปิดลาก่อน')
      .setStyle(settings.leave ? ButtonStyle.Danger : ButtonStyle.Success)
      .setEmoji(settings.leave ? '❌' : '✅'),
    new ButtonBuilder()
      .setCustomId('welcome_reset_all')
      .setLabel('🗑️ รีเซ็ตทั้งหมด')
      .setStyle(ButtonStyle.Danger)
      .setEmoji('⚠️')
  );

  if (isUpdate) {
    await interaction.update({
      embeds: [embed],
      components: [row1, buttons]
    });
  } else {
    await interaction.reply({
      embeds: [embed],
      components: [row1, buttons],
      ephemeral: true
    });
  }
}

async function updateTestMessage(interaction, guildId, type) {
  const testMessages = testMessageIds.get(guildId);
  if (!testMessages || !testMessages[type]) return;

  try {
    const message = await interaction.channel.messages.fetch(testMessages[type]);
    const settings = welcomeSettings.get(guildId);
    
    if (!settings || !settings[type]) return;

    const config = settings[type];
    const embed = createPreviewEmbed(config, interaction.member, interaction.guild, type);

    await message.edit({
      content: `🧪 **ตัวอย่างข้อความ${type === 'join' ? 'ต้อนรับ' : 'ลาก่อน'} (อัปเดตเรียลไทม์)**\n\n` +
               '⚠️ นี่เป็นเพียงตัวอย่างแสดงด้วยข้อมูลของคุณ\n' +
               '💡 เมื่อมีสมาชิกเข้า/ออกจริง ข้อมูลจะเป็นของสมาชิกคนนั้น\n' +
               '🔄 **ข้อความนี้จะอัปเดตเรียลไทม์เมื่อคุณแก้ไขการตั้งค่า**',
      embeds: [embed]
    });
  } catch (error) {
    console.error(`[WELCOME] ⚠️ ไม่สามารถอัปเดตข้อความทดสอบ: ${error.message}`);
  }
}

async function handleWelcomeSelectMenu(interaction) {
  const value = interaction.values[0];
  const guildId = interaction.guild.id;
  let settings = welcomeSettings.get(guildId) || {};

  if (value === 'refresh') {
    await showWelcomeDashboard(interaction, true);
    return;
  }

  if (value === 'edit_join' || value === 'edit_leave') {
    const type = value.split('_')[1]; // 'join' หรือ 'leave'
    
    if (!settings[type]) {
      settings[type] = {
        enabled: true,
        channelId: null,
        title: type === 'join' ? '🎉 ยินดีต้อนรับ!' : '😢 ลาก่อน',
        description: type === 'join' 
          ? 'สวัสดี {user}!\nคุณคือสมาชิกคนที่ **{membercount}** ของเซิร์ฟเวอร์\n\nยินดีต้อนรับสู่ **{server}** 🎊'
          : '**{username}** ได้ออกจากเซิร์ฟเวอร์แล้ว\nเหลือสมาชิก **{membercount}** คน\n\nหวังว่าจะได้เจอกันอีกนะ 👋',
        color: type === 'join' ? 0x00FF00 : 0xFF0000,
        image: null,
        thumbnail: '{avatar}',
        footer: null,
        author: null
      };
      welcomeSettings.set(guildId, settings);
      await saveWelcomeSettings();
    }

    const config = settings[type];
    const embed = createPreviewEmbed(config, interaction.member, interaction.guild, type);

    const editMenu = new StringSelectMenuBuilder()
      .setCustomId(`welcome_edit_field_${type}`)
      .setPlaceholder('🎨 เลือกส่วนที่ต้องการแก้ไข')
      .addOptions([
        { label: 'แก้ไขหัวข้อ (Title)', value: 'title', emoji: '📌' },
        { label: 'แก้ไขข้อความ (Description)', value: 'description', emoji: '📝' },
        { label: 'เปลี่ยนสี Embed', value: 'color', emoji: '🎨' },
        { label: 'เปลี่ยนรูปแบนเนอร์ใหญ่ (Image)', value: 'image', emoji: '🖼️' },
        { label: 'เปลี่ยนรูปไอคอนเล็ก (Thumbnail)', value: 'thumbnail', emoji: '🖼️' },
        { label: 'แก้ไข Footer ล่างสุด', value: 'footer', emoji: '📄' },
        { label: 'แก้ไข Author ด้านบน', value: 'author', emoji: '👤' },
        { label: 'ลบรูปภาพทั้งหมด', value: 'clear_images', emoji: '🗑️' }
      ]);

    const row1 = new ActionRowBuilder().addComponents(editMenu);
    const buttons = new ActionRowBuilder().addComponents(
      new ButtonBuilder()
        .setCustomId(`welcome_save_${type}`)
        .setLabel('💾 บันทึก')
        .setStyle(ButtonStyle.Success),
      new ButtonBuilder()
        .setCustomId(`welcome_reset_${type}`)
        .setLabel('🔄 รีเซ็ต Embed')
        .setStyle(ButtonStyle.Danger),
      new ButtonBuilder()
        .setCustomId('welcome_back_dashboard')
        .setLabel('🔙 กลับ')
        .setStyle(ButtonStyle.Secondary)
    );

    await interaction.update({
      content: `✨ **ตัวอย่าง Embed ${type === 'join' ? 'ต้อนรับ' : 'ลาก่อน'}**\n\n` +
               '📝 เลือกส่วนที่ต้องการแก้ไขด้านล่าง\n' +
               '💡 **ตัวแปรที่ใช้ได้:** `{user}` `{username}` `{tag}` `{server}` `{membercount}` `{mention}` `{id}` `{avatar}`\n' +
               '🎨 สามารถปรับแต่งได้ทุกอย่างตามต้องการ!\n' +
               '🔄 **ข้อความทดสอบจะอัปเดตเรียลไทม์**',
      embeds: [embed],
      components: [row1, buttons]
    });

  } else if (value === 'select_join_channel' || value === 'select_leave_channel') {
    const type = value.includes('join') ? 'join' : 'leave';
    
    const textChannels = interaction.guild.channels.cache
      .filter(c => c.type === ChannelType.GuildText)
      .sort((a, b) => a.position - b.position);

    if (textChannels.size === 0) {
      return interaction.update({
        content: '❌ ไม่พบช่องข้อความในเซิร์ฟเวอร์',
        components: []
      });
    }

    const channelArray = Array.from(textChannels.values());
    const totalChannels = channelArray.length;
    const channelsPerMenu = 25;
    const menuCount = Math.ceil(totalChannels / channelsPerMenu);

    const rows = [];
    
    for (let i = 0; i < menuCount; i++) {
      const start = i * channelsPerMenu;
      const end = Math.min(start + channelsPerMenu, totalChannels);
      const channelSlice = channelArray.slice(start, end);

      const channelMenu = new StringSelectMenuBuilder()
        .setCustomId(`welcome_select_channel_${type}_${i}`)
        .setPlaceholder(`📢 เลือกช่อง (${start + 1}-${end} จาก ${totalChannels})`)
        .addOptions(
          channelSlice.map(c => ({
            label: `#${c.name}`,
            value: c.id,
            description: `ID: ${c.id}`
          }))
        );

      rows.push(new ActionRowBuilder().addComponents(channelMenu));
    }

    const backButton = new ActionRowBuilder().addComponents(
      new ButtonBuilder()
        .setCustomId('welcome_back_dashboard')
        .setLabel('🔙 กลับ')
        .setStyle(ButtonStyle.Secondary)
    );
    rows.push(backButton);

    await interaction.update({
      content: `**📢 เลือกช่องสำหรับข้อความ${type === 'join' ? 'ต้อนรับ' : 'ลาก่อน'}**\n\nพบ ${totalChannels} ช่องทั้งหมด`,
      embeds: [],
      components: rows
    });
  }
}

async function handleEditField(interaction) {
  const [, , field, type] = interaction.customId.split('_');
  const guildId = interaction.guild.id;
  const settings = welcomeSettings.get(guildId);

  if (field === 'clear' && interaction.values[0] === 'clear_images') {
    if (!settings || !settings[type]) return;
    settings[type].image = null;
    settings[type].thumbnail = null;
    welcomeSettings.set(guildId, settings);
    await saveWelcomeSettings();
    
    await updateTestMessage(interaction, guildId, type);
    
    await interaction.update({
      content: '✅ ลบรูปภาพทั้งหมดแล้ว! ข้อความทดสอบถูกอัปเดตแล้ว',
      components: []
    });
    return;
  }

  const fieldValue = interaction.values[0];

  if (fieldValue === 'clear_images') {
    if (!settings || !settings[type]) return;
    settings[type].image = null;
    settings[type].thumbnail = null;
    welcomeSettings.set(guildId, settings);
    await saveWelcomeSettings();
    
    await updateTestMessage(interaction, guildId, type);
    
    await interaction.update({
      content: '✅ ลบรูปภาพทั้งหมดแล้ว! ข้อความทดสอบถูกอัปเดตแล้ว',
      components: []
    });
    return;
  }

  if (fieldValue === 'color') {
    const colorMenu = new StringSelectMenuBuilder()
      .setCustomId(`welcome_select_color_${type}`)
      .setPlaceholder('🎨 เลือกสี Embed')
      .addOptions([
        { label: '💚 สีเขียว (ต้อนรับ)', value: '0x00FF00', emoji: '💚' },
        { label: '❤️ สีแดง (ลาก่อน)', value: '0xFF0000', emoji: '❤️' },
        { label: '💖 สีชมพู', value: '0xFF69B4', emoji: '💖' },
        { label: '💙 สีน้ำเงิน', value: '0x0099FF', emoji: '💙' },
        { label: '💜 สีม่วง', value: '0x9B59B6', emoji: '💜' },
        { label: '⭐ สีทอง', value: '0xFFD700', emoji: '⭐' },
        { label: '🧡 สีส้ม', value: '0xFF8800', emoji: '🧡' },
        { label: '🖤 สีดำ', value: '0x000000', emoji: '🖤' },
        { label: '🤍 สีขาว', value: '0xFFFFFF', emoji: '🤍' },
        { label: '🩵 สีฟ้าอ่อน', value: '0x87CEEB', emoji: '🩵' }
      ]);

    const row = new ActionRowBuilder().addComponents(colorMenu);
    await interaction.update({ 
      content: '🎨 **เลือกสีสำหรับ Embed**\n\nสีที่เลือกจะปรากฏที่ขอบด้านซ้ายของ Embed',
      components: [row] 
    });
    return;
  }

  const modal = new ModalBuilder()
    .setCustomId(`welcome_modal_${fieldValue}_${type}`)
    .setTitle(`✏️ แก้ไข ${getFieldName(fieldValue)}`);

  const input = new TextInputBuilder()
    .setCustomId(fieldValue)
    .setLabel(getFieldLabel(fieldValue))
    .setStyle(fieldValue === 'description' ? TextInputStyle.Paragraph : TextInputStyle.Short)
    .setPlaceholder(getFieldPlaceholder(fieldValue, type))
    .setRequired(false);

  if (settings && settings[type] && settings[type][fieldValue]) {
    input.setValue(settings[type][fieldValue]);
  }

  modal.addComponents(new ActionRowBuilder().addComponents(input));
  await interaction.showModal(modal);
}

function getFieldName(field) {
  const names = {
    'title': 'หัวข้อ (Title)',
    'description': 'ข้อความ (Description)',
    'image': 'รูปแบนเนอร์ใหญ่',
    'thumbnail': 'รูปไอคอนเล็ก',
    'footer': 'ข้อความ Footer',
    'author': 'ชื่อ Author'
  };
  return names[field] || field;
}

function getFieldLabel(field) {
  const labels = {
    'title': 'หัวข้อของ Embed',
    'description': 'ข้อความเนื้อหา (รองรับ Markdown + ตัวแปร)',
    'image': 'URL รูปแบนเนอร์ใหญ่ (.png, .jpg, .gif)',
    'thumbnail': 'URL รูปไอคอนเล็ก (ใส่ {avatar} = รูปสมาชิก)',
    'footer': 'ข้อความ Footer ด้านล่าง',
    'author': 'ชื่อ Author ด้านบน'
  };
  return labels[field] || field;
}

function getFieldPlaceholder(field, type) {
  const placeholders = {
    'title': type === 'join' ? '🎉 ยินดีต้อนรับ!' : '😢 ลาก่อน',
    'description': type === 'join' 
      ? 'สวัสดี {user}!\nคุณคือสมาชิกคนที่ {membercount}'
      : '{username} ได้ออกจากเซิร์ฟเวอร์\nเหลือสมาชิก {membercount} คน',
    'image': 'https://example.com/banner.png',
    'thumbnail': '{avatar} หรือ https://example.com/icon.png',
    'footer': '{server} • Welcome System',
    'author': 'ระบบต้อนรับอัตโนมัติ'
  };
  return placeholders[field] || '';
}

async function handleColorSelect(interaction) {
  const [, , , type] = interaction.customId.split('_');
  const guildId = interaction.guild.id;
  const colorHex = interaction.values[0];
  const colorInt = parseInt(colorHex, 16);

  let settings = welcomeSettings.get(guildId);
  if (!settings || !settings[type]) return;

  settings[type].color = colorInt;
  welcomeSettings.set(guildId, settings);
  await saveWelcomeSettings();

  await updateTestMessage(interaction, guildId, type);

  const embed = createPreviewEmbed(settings[type], interaction.member, interaction.guild, type);

  const editMenu = new StringSelectMenuBuilder()
    .setCustomId(`welcome_edit_field_${type}`)
    .setPlaceholder('🎨 เลือกส่วนที่ต้องการแก้ไข')
    .addOptions([
      { label: 'แก้ไขหัวข้อ (Title)', value: 'title', emoji: '📌' },
      { label: 'แก้ไขข้อความ (Description)', value: 'description', emoji: '📝' },
      { label: 'เปลี่ยนสี Embed', value: 'color', emoji: '🎨' },
      { label: 'เปลี่ยนรูปแบนเนอร์ใหญ่ (Image)', value: 'image', emoji: '🖼️' },
      { label: 'เปลี่ยนรูปไอคอนเล็ก (Thumbnail)', value: 'thumbnail', emoji: '🖼️' },
      { label: 'แก้ไข Footer ล่างสุด', value: 'footer', emoji: '📄' },
      { label: 'แก้ไข Author ด้านบน', value: 'author', emoji: '👤' },
      { label: 'ลบรูปภาพทั้งหมด', value: 'clear_images', emoji: '🗑️' }
    ]);

  const row1 = new ActionRowBuilder().addComponents(editMenu);
  const buttons = new ActionRowBuilder().addComponents(
    new ButtonBuilder()
      .setCustomId(`welcome_save_${type}`)
      .setLabel('💾 บันทึก')
      .setStyle(ButtonStyle.Success),
    new ButtonBuilder()
      .setCustomId(`welcome_reset_${type}`)
      .setLabel('🔄 รีเซ็ต Embed')
      .setStyle(ButtonStyle.Danger),
    new ButtonBuilder()
      .setCustomId('welcome_back_dashboard')
      .setLabel('🔙 กลับ')
      .setStyle(ButtonStyle.Secondary)
  );

  await interaction.update({
    content: `✅ เปลี่ยนสีเป็น \`${colorHex}\` แล้ว! ข้อความทดสอบอัปเดตแล้ว\n\n` +
             `✨ **ตัวอย่าง Embed ${type === 'join' ? 'ต้อนรับ' : 'ลาก่อน'}**\n\n` +
             '📝 เลือกส่วนที่ต้องการแก้ไขด้านล่าง\n' +
             '💡 **ตัวแปรที่ใช้ได้:** `{user}` `{username}` `{tag}` `{server}` `{membercount}` `{mention}` `{id}` `{avatar}`\n' +
             '🔄 **ข้อความทดสอบจะอัปเดตเรียลไทม์**',
    embeds: [embed],
    components: [row1, buttons]
  });
}

async function handleEditModal(interaction) {
  const parts = interaction.customId.split('_');
  const fieldName = parts[2];
  const type = parts[3];
  const guildId = interaction.guild.id;
  const value = interaction.fields.getTextInputValue(fieldName).trim();

  let settings = welcomeSettings.get(guildId);
  if (!settings || !settings[type]) return;

  if (value === '') {
    delete settings[type][fieldName];
  } else {
    if ((fieldName === 'image' || fieldName === 'thumbnail') && value && value !== '{avatar}') {
      const validExtensions = ['.png', '.jpg', '.jpeg', '.gif', '.webp'];
      const isValidUrl = validExtensions.some(ext => value.toLowerCase().includes(ext));
      
      if (!isValidUrl && !value.startsWith('http')) {
        return interaction.reply({
          content: '❌ **URL ไม่ถูกต้อง!**\n\n' +
                   '💡 กรุณาใส่ URL รูปภาพที่:\n' +
                   '┊ เริ่มต้นด้วย `http://` หรือ `https://`\n' +
                   '┊ ลงท้ายด้วย `.png`, `.jpg`, `.gif` หรือ `.webp`\n' +
                   '┊ หรือใส่ `{avatar}` เพื่อใช้รูปโปรไฟล์สมาชิก\n\n' +
                   '**ตัวอย่าง:**\n' +
                   '`https://i.imgur.com/example.png`\n' +
                   '`{avatar}`',
          ephemeral: true
        });
      }
    }
    
    settings[type][fieldName] = value;
  }

  welcomeSettings.set(guildId, settings);
  await saveWelcomeSettings();

  await updateTestMessage(interaction, guildId, type);

  const fieldNames = {
    'title': 'หัวข้อ',
    'description': 'ข้อความ',
    'image': 'รูปแบนเนอร์',
    'thumbnail': 'รูปไอคอน',
    'footer': 'Footer',
    'author': 'Author'
  };

  await interaction.reply({
    content: value === '' 
      ? `✅ ลบ${fieldNames[fieldName]}แล้ว! ข้อความทดสอบอัปเดตแล้ว` 
      : `✅ อัปเดต${fieldNames[fieldName]}แล้ว! ข้อความทดสอบอัปเดตแล้ว`,
    ephemeral: true
  });
}

async function handleChannelSelect(interaction) {
  const parts = interaction.customId.split('_');
  const type = parts[3]; // 'join' หรือ 'leave'
  const guildId = interaction.guild.id;
  const channelId = interaction.values[0];
  
  let settings = welcomeSettings.get(guildId);
  if (!settings) {
    settings = {};
  }
  
  if (!settings[type]) {
    settings[type] = {
      enabled: true,
      title: type === 'join' ? '🎉 ยินดีต้อนรับ!' : '😢 ลาก่อน',
      description: type === 'join' 
        ? 'สวัสดี {user}!\nคุณคือสมาชิกคนที่ **{membercount}**'
        : '{username} ได้ออกจากเซิร์ฟเวอร์\nเหลือสมาชิก **{membercount}** คน',
      color: type === 'join' ? 0x00FF00 : 0xFF0000,
      thumbnail: '{avatar}'
    };
  }
  
  settings[type].channelId = channelId;
  welcomeSettings.set(guildId, settings);
  await saveWelcomeSettings();

  const embed = new EmbedBuilder()
    .setTitle('✅ ตั้งค่าช่องสำเร็จ')
    .setDescription(
      '╭─────────────────────╮\n' +
      '│  📢 ช่องถูกบันทึกแล้ว  │\n' +
      '╰─────────────────────╯\n\n' +
      `**ช่องที่เลือก:** <#${channelId}>\n` +
      `**ประเภท:** ${type === 'join' ? 'ข้อความต้อนรับ' : 'ข้อความลาก่อน'}\n\n` +
      `ข้อความจะถูกส่งไปที่ช่องนี้เมื่อมีสมาชิก${type === 'join' ? 'เข้า' : 'ออก'}`
    )
    .setColor(0x00FF00)
    .setTimestamp();

  const backButton = new ActionRowBuilder().addComponents(
    new ButtonBuilder()
      .setCustomId('welcome_back_dashboard')
      .setLabel('🔙 กลับหน้าหลัก')
      .setStyle(ButtonStyle.Secondary)
  );

  await interaction.update({
    content: null,
    embeds: [embed],
    components: [backButton]
  });

  await updateTestMessage(interaction, guildId, type);
  logAction(`📢 ตั้งค่าช่อง${type === 'join' ? 'ต้อนรับ' : 'ลาก่อน'}: #${interaction.guild.channels.cache.get(channelId)?.name}`);
}

function createPreviewEmbed(config, member, guild, type) {
  const embed = new EmbedBuilder()
    .setColor(config.color || (type === 'join' ? 0x00FF00 : 0xFF0000))
    .setTimestamp();

  if (config.title) {
    embed.setTitle(replaceVariables(config.title, member, guild));
  }

  if (config.description) {
    embed.setDescription(replaceVariables(config.description, member, guild));
  }

  if (config.author) {
    embed.setAuthor({ 
      name: replaceVariables(config.author, member, guild),
      iconURL: guild.iconURL() || undefined
    });
  }

  if (config.footer) {
    embed.setFooter({ text: replaceVariables(config.footer, member, guild) });
  }

  if (config.image) {
    embed.setImage(config.image);
  }

  if (config.thumbnail) {
    if (config.thumbnail === '{avatar}') {
      embed.setThumbnail(member.user.displayAvatarURL({ dynamic: true, size: 256 }));
    } else {
      embed.setThumbnail(config.thumbnail);
    }
  }

  if (!config.title && !config.description) {
    embed.setTitle(type === 'join' ? '🎉 ยินดีต้อนรับ!' : '😢 ลาก่อน')
      .setDescription(
        type === 'join'
          ? 'สวัสดี {user}!\nยินดีต้อนรับสู่ {server} 🎊'
          : '{username} ได้ออกจากเซิร์ฟเวอร์แล้ว 👋'
      );
  }

  return embed;
}

async function handleWelcomeButton(interaction) {
  const action = interaction.customId.replace('welcome_', '');
  const guildId = interaction.guild.id;
  let settings = welcomeSettings.get(guildId) || {};

  if (action === 'toggle_join') {
    if (!settings.join) {
      settings.join = {
        enabled: true,
        channelId: null,
        title: '🎉 ยินดีต้อนรับ!',
        description: 'สวัสดี {user}!\nคุณคือสมาชิกคนที่ **{membercount}** ของเซิร์ฟเวอร์\n\nยินดีต้อนรับสู่ **{server}** 🎊',
        color: 0x00FF00,
        thumbnail: '{avatar}'
      };
      welcomeSettings.set(guildId, settings);
      await saveWelcomeSettings();
      
      await interaction.reply({
        content: '✅ เปิดระบบต้อนรับแล้ว! กรุณาตั้งค่าช่องต้อนรับ',
        ephemeral: true
      });
    } else {
      delete settings.join;
      welcomeSettings.set(guildId, settings);
      await saveWelcomeSettings();
      
      const testMessages = testMessageIds.get(guildId);
      if (testMessages?.join) {
        try {
          const message = await interaction.channel.messages.fetch(testMessages.join);
          await message.delete();
        } catch (error) {
          console.error('[WELCOME] ไม่สามารถลบข้อความทดสอบ:', error);
        }
        delete testMessages.join;
      }
      
      await interaction.reply({
        content: '❌ ปิดระบบต้อนรับแล้ว',
        ephemeral: true
      });
    }
    await showWelcomeDashboard(interaction, false);

  } else if (action === 'toggle_leave') {
    if (!settings.leave) {
      settings.leave = {
        enabled: true,
        channelId: null,
        title: '😢 ลาก่อน',
        description: '**{username}** ได้ออกจากเซิร์ฟเวอร์แล้ว\nเหลือสมาชิก **{membercount}** คน\n\nหวังว่าจะได้เจอกันอีกนะ 👋',
        color: 0xFF0000,
        thumbnail: '{avatar}'
      };
      welcomeSettings.set(guildId, settings);
      await saveWelcomeSettings();
      
      await interaction.reply({
        content: '✅ เปิดระบบลาก่อนแล้ว! กรุณาตั้งค่าช่องลาก่อน',
        ephemeral: true
      });
    } else {
      delete settings.leave;
      welcomeSettings.set(guildId, settings);
      await saveWelcomeSettings();
      
      const testMessages = testMessageIds.get(guildId);
      if (testMessages?.leave) {
        try {
          const message = await interaction.channel.messages.fetch(testMessages.leave);
          await message.delete();
        } catch (error) {
          console.error('[WELCOME] ไม่สามารถลบข้อความทดสอบ:', error);
        }
        delete testMessages.leave;
      }
      
      await interaction.reply({
        content: '❌ ปิดระบบลาก่อนแล้ว',
        ephemeral: true
      });
    }
    await showWelcomeDashboard(interaction, false);

  } else if (action === 'reset_all') {
    welcomeSettings.delete(guildId);
    testMessageIds.delete(guildId);
    await saveWelcomeSettings();
    
    await interaction.update({
      content: '🗑️ **รีเซ็ตการตั้งค่าทั้งหมดแล้ว**\n\nระบบต้อนรับและลาก่อนถูกปิดทั้งหมด',
      embeds: [],
      components: []
    });
    logAction(`🗑️ รีเซ็ตระบบต้อนรับทั้งหมดใน ${interaction.guild.name}`);

  } else if (action.startsWith('save_')) {
    const type = action.split('_')[1];
    await saveWelcomeSettings();
    await interaction.reply({
      content: `✅ บันทึกการตั้งค่า${type === 'join' ? 'ต้อนรับ' : 'ลาก่อน'}แล้ว`,
      ephemeral: true
    });

  } else if (action === 'back_dashboard') {
    await showWelcomeDashboard(interaction, true);

  } else if (action.startsWith('reset_')) {
    const type = action.split('_')[1];
    let settings = welcomeSettings.get(guildId);
    if (settings && settings[type]) {
      settings[type] = {
        enabled: true,
        channelId: settings[type].channelId,
        title: type === 'join' ? '🎉 ยินดีต้อนรับ!' : '😢 ลาก่อน',
        description: type === 'join' 
          ? 'สวัสดี {user}!\nคุณคือสมาชิกคนที่ **{membercount}** ของเซิร์ฟเวอร์\n\nยินดีต้อนรับสู่ **{server}** 🎊'
          : '**{username}** ได้ออกจากเซิร์ฟเวอร์แล้ว\nเหลือสมาชิก **{membercount}** คน\n\nหวังว่าจะได้เจอกันอีกนะ 👋',
        color: type === 'join' ? 0x00FF00 : 0xFF0000,
        thumbnail: '{avatar}',
        image: null,
        footer: null,
        author: null
      };
      
      welcomeSettings.set(guildId, settings);
      await saveWelcomeSettings();
      
      await updateTestMessage(interaction, guildId, type);
      
      await interaction.update({
        content: `🔄 **รีเซ็ต Embed ${type === 'join' ? 'ต้อนรับ' : 'ลาก่อน'}สำเร็จ!**\n\nค่าทั้งหมดถูกรีเซ็ตเป็นค่าเริ่มต้น ข้อความทดสอบอัปเดตแล้ว`,
        embeds: [],
        components: []
      });
    }
  }
}

function registerWelcomeSystem(client) {
  console.log('[WELCOME] 🌟 กำลังโหลดระบบ...');
  
  loadWelcomeSettings().then(() => {
    console.log('[WELCOME] ✅ ระบบพร้อมใช้งาน');
  });

  // สมาชิกเข้าเซิร์ฟ
  client.on(Events.GuildMemberAdd, async (member) => {
    try {
      if (!isSettingsLoaded) {
        await loadWelcomeSettings();
      }

      const settings = welcomeSettings.get(member.guild.id);
      if (!settings || !settings.join || !settings.join.channelId) return;

      const config = settings.join;
      const channel = member.guild.channels.cache.get(config.channelId);
      if (!channel) return;

      const embed = createPreviewEmbed(config, member, member.guild, 'join');
      await channel.send({ embeds: [embed] });
      
      console.log(`[WELCOME] 👋 ส่งข้อความต้อนรับให้ ${member.user.tag}`);
      logAction(`👋 ส่งข้อความต้อนรับให้ ${member.user.tag} ใน ${member.guild.name}`);
    } catch (error) {
      console.error('[WELCOME] ❌ Error:', error);
      logAction(`❌ Error (Join): ${error.message}`);
    }
  });

  // สมาชิกออกจากเซิร์ฟ
  client.on(Events.GuildMemberRemove, async (member) => {
    try {
      if (!isSettingsLoaded) {
        await loadWelcomeSettings();
      }

      const settings = welcomeSettings.get(member.guild.id);
      if (!settings || !settings.leave || !settings.leave.channelId) return;

      const config = settings.leave;
      const channel = member.guild.channels.cache.get(config.channelId);
      if (!channel) return;

      const embed = createPreviewEmbed(config, member, member.guild, 'leave');
      await channel.send({ embeds: [embed] });
      
      console.log(`[WELCOME] 👋 ส่งข้อความลาก่อนให้ ${member.user.tag}`);
      logAction(`👋 ส่งข้อความลาก่อนให้ ${member.user.tag} ใน ${member.guild.name}`);
    } catch (error) {
      console.error('[WELCOME] ❌ Error:', error);
      logAction(`❌ Error (Leave): ${error.message}`);
    }
  });

  // จัดการ Interaction
  client.on('interactionCreate', async (interaction) => {
    try {
      if (interaction.isChatInputCommand() && interaction.commandName === 'welcome') {
        await showWelcomeDashboard(interaction);
        
        // ส่งข้อความทดสอบอัตโนมัติ
        const guildId = interaction.guild.id;
        const settings = welcomeSettings.get(guildId) || {};
        
        const testMessages = {};
        
        // ส่งข้อความทดสอบต้อนรับ
        if (settings.join) {
          const joinEmbed = createPreviewEmbed(settings.join, interaction.member, interaction.guild, 'join');
          const joinMessage = await interaction.channel.send({
            content: '🧪 **ตัวอย่างข้อความต้อนรับ (อัปเดตเรียลไทม์)**\n\n' +
                     '⚠️ นี่เป็นเพียงตัวอย่างแสดงด้วยข้อมูลของคุณ\n' +
                     '💡 เมื่อมีสมาชิกเข้าจริง ข้อมูลจะเป็นของสมาชิกคนนั้น\n' +
                     '🔄 **ข้อความนี้จะอัปเดตเรียลไทม์เมื่อคุณแก้ไขการตั้งค่า**',
            embeds: [joinEmbed]
          });
          testMessages.join = joinMessage.id;
        }
        
        // ส่งข้อความทดสอบลาก่อน
        if (settings.leave) {
          const leaveEmbed = createPreviewEmbed(settings.leave, interaction.member, interaction.guild, 'leave');
          const leaveMessage = await interaction.channel.send({
            content: '🧪 **ตัวอย่างข้อความลาก่อน (อัปเดตเรียลไทม์)**\n\n' +
                     '⚠️ นี่เป็นเพียงตัวอย่างแสดงด้วยข้อมูลของคุณ\n' +
                     '💡 เมื่อมีสมาชิกออกจริง ข้อมูลจะเป็นของสมาชิกคนนั้น\n' +
                     '🔄 **ข้อความนี้จะอัปเดตเรียลไทม์เมื่อคุณแก้ไขการตั้งค่า**',
            embeds: [leaveEmbed]
          });
          testMessages.leave = leaveMessage.id;
        }
        
        if (Object.keys(testMessages).length > 0) {
          testMessageIds.set(guildId, testMessages);
        }
      } 
      else if (interaction.isStringSelectMenu()) {
        if (interaction.customId === 'welcome_settings_menu') {
          await handleWelcomeSelectMenu(interaction);
        } else if (interaction.customId.startsWith('welcome_edit_field_')) {
          await handleEditField(interaction);
        } else if (interaction.customId.startsWith('welcome_select_color_')) {
          await handleColorSelect(interaction);
        } else if (interaction.customId.startsWith('welcome_select_channel_')) {
          await handleChannelSelect(interaction);
        }
      }
      else if (interaction.isButton() && interaction.customId.startsWith('welcome_')) {
        await handleWelcomeButton(interaction);
      }
      else if (interaction.isModalSubmit() && interaction.customId.startsWith('welcome_modal_')) {
        await handleEditModal(interaction);
      }
    } catch (error) {
      console.error('[WELCOME] ❌ Error:', error);
      logAction(`❌ Error in welcome: ${error.message}`);
      
      if (!interaction.replied && !interaction.deferred) {
        await interaction.reply({
          content: '❌ เกิดข้อผิดพลาด กรุณาลองใหม่อีกครั้ง',
          ephemeral: true
        }).catch(() => {});
      }
    }
  });
}

module.exports = {
  welcomeCommand,
  registerWelcomeSystem,
  loadWelcomeSettings
};