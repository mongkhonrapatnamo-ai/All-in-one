const { 
  SlashCommandBuilder, 
  EmbedBuilder, 
  ActionRowBuilder, 
  ButtonBuilder, 
  ButtonStyle, 
  ModalBuilder, 
  TextInputBuilder, 
  TextInputStyle,
  StringSelectMenuBuilder,
  RoleSelectMenuBuilder,
  ChannelType,
  PermissionFlagsBits 
} = require('discord.js');
const { logAction } = require('../utils/logger');
const fs = require('fs').promises;
const path = require('path');

const verificationSettings = new Map();
const userVerificationCodes = new Map();
const testMessageIds = new Map(); // เก็บ ID ของข้อความทดสอบ

async function loadVerificationSettings() {
  try {
    const data = await fs.readFile(path.join('data', 'verification.json'), 'utf8');
    const settings = JSON.parse(data);
    for (const [guildId, config] of Object.entries(settings)) {
      verificationSettings.set(guildId, config);
    }
    logAction('✅ โหลดการตั้งค่าระบบยืนยันตัวตนสำเร็จ');
  } catch (error) {
    if (error.code === 'ENOENT') {
      await fs.mkdir('data', { recursive: true });
      await saveVerificationSettings();
    }
  }
}

async function saveVerificationSettings() {
  const settings = Object.fromEntries(verificationSettings);
  await fs.writeFile(
    path.join('data', 'verification.json'),
    JSON.stringify(settings, null, 2)
  );
}

function generateVerificationCode() {
  return Math.floor(100000 + Math.random() * 900000).toString();
}

const verificationCommand = new SlashCommandBuilder()
  .setName('verification')
  .setDescription('🔐 ตั้งค่าระบบยืนยันตัวตน')
  .setDefaultMemberPermissions(PermissionFlagsBits.Administrator);

async function showVerificationDashboard(interaction, isUpdate = false) {
  const guildId = interaction.guild.id;
  const settings = verificationSettings.get(guildId);

  const embed = new EmbedBuilder()
    .setTitle('🔐 ระบบยืนยันตัวตน')
    .setDescription(
      '╭─────────────────────╮\n' +
      '│  🛡️ ShieldCore Protection  │\n' +
      '╰─────────────────────╯\n\n' +
      '**📊 สถานะปัจจุบัน:**\n' +
      (settings 
        ? `┊ ✅ สถานะ: เปิดใช้งาน\n` +
          `┊ 🔐 โหมด: ${settings.type === 'code' ? 'รหัสยืนยัน' : 'ปุ่มด่วน'}\n` +
          `┊ 📢 ช่อง: ${settings.channelId ? `<#${settings.channelId}>` : '❌ ยังไม่ได้ตั้ง'}\n` +
          `┊ 🎭 ยศ: ${settings.roleId ? `<@&${settings.roleId}>` : '❌ ยังไม่ได้ตั้ง'}`
        : '┊ ❌ ยังไม่ได้ตั้งค่า'
      )
    )
    .setColor(0xFF69B4)
    .setThumbnail(interaction.guild.iconURL())
    .setFooter({ text: 'ShieldCore Protection • ซาเนะ 💕' })
    .setTimestamp();

  const selectMenu = new StringSelectMenuBuilder()
    .setCustomId('verification_settings_menu')
    .setPlaceholder('⚙️ เลือกการตั้งค่า...')
    .addOptions([
      {
        label: '1. ตั้งค่ายศ',
        description: 'เลือกยศที่จะให้เมื่อยืนยันตัวตนสำเร็จ',
        value: 'set_role',
        emoji: '🎭'
      },
      {
        label: '2. เลือกช่องยืนยันตัวตน',
        description: 'เปลี่ยนช่องยืนยันตัวตน',
        value: 'select_channel',
        emoji: '📢'
      },
      {
        label: '3. เปลี่ยนโหมด (Instant/Code)',
        description: 'เลือกโหมดยืนยันตัวตน',
        value: 'change_mode',
        emoji: '⚙️'
      },
      {
        label: '4. แก้ไข Embed',
        description: 'แก้ไขข้อความ/สี/รูปภาพ',
        value: 'edit_embed',
        emoji: '📝'
      },
      {
        label: '5. แก้ไขข้อความธรรมดา',
        description: 'แก้ไขเฉพาะข้อความ (ไม่ใช้ Embed)',
        value: 'edit_plain',
        emoji: '💬'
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
      .setCustomId('verification_send')
      .setLabel('📤 ส่งข้อความยืนยัน')
      .setStyle(ButtonStyle.Success)
      .setEmoji('✅')
      .setDisabled(!settings || !settings.channelId || !settings.roleId),
    new ButtonBuilder()
      .setCustomId('verification_delete')
      .setLabel('🗑️ ลบการตั้งค่า')
      .setStyle(ButtonStyle.Danger)
      .setEmoji('❌')
      .setDisabled(!settings)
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

async function updateTestMessage(interaction, guildId) {
  const testMessageId = testMessageIds.get(guildId);
  if (!testMessageId) return;

  try {
    const message = await interaction.channel.messages.fetch(testMessageId);
    const settings = verificationSettings.get(guildId);
    
    if (!settings) return;

    const embed = createVerificationPreview(settings, interaction.guild);
    const button = new ButtonBuilder()
      .setCustomId(`verify_test_${guildId}`)
      .setLabel(settings.type === 'code' ? '🔐 ยืนยันตัวตน' : '✨ ยืนยันตัวตนเลย!')
      .setStyle(settings.type === 'code' ? ButtonStyle.Primary : ButtonStyle.Success)
      .setDisabled(true);

    const row = new ActionRowBuilder().addComponents(button);

    await message.edit({
      content: '🧪 **ตัวอย่างข้อความยืนยันตัวตน (อัปเดตเรียลไทม์)**\n\n' +
               '⚠️ นี่เป็นเพียงตัวอย่าง ปุ่มนี้ไม่ทำงานจริง\n' +
               '💡 ใช้ปุ่ม "📤 ส่งข้อความยืนยัน" เพื่อส่งข้อความจริง',
      embeds: [embed],
      components: [row]
    });
  } catch (error) {
    logAction(`⚠️ ไม่สามารถอัปเดตข้อความทดสอบ: ${error.message}`);
  }
}

async function handleVerificationSelectMenu(interaction) {
  const value = interaction.values[0];
  const guildId = interaction.guild.id;
  let settings = verificationSettings.get(guildId);

  if (value === 'refresh') {
    await showVerificationDashboard(interaction, true);
    return;
  }

  if (value === 'set_role') {
    const roleMenu = new RoleSelectMenuBuilder()
      .setCustomId('verification_select_role')
      .setPlaceholder('🎭 เลือกยศที่จะให้เมื่อยืนยันตัวตนสำเร็จ')
      .setMaxValues(1);

    const row = new ActionRowBuilder().addComponents(roleMenu);
    await interaction.update({
      content: '**🎭 เลือกยศสำหรับผู้ผ่านการยืนยันตัวตน**\n\n' +
               '┊ เลือกยศที่ต้องการให้กับสมาชิกที่ยืนยันตัวตนสำเร็จ\n' +
               '┊ ยศนี้จะถูกมอบให้อัตโนมัติเมื่อยืนยันตัวตนแล้ว',
      embeds: [],
      components: [row]
    });

  } else if (value === 'select_channel') {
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
        .setCustomId(`verification_select_channel_${i}`)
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
        .setCustomId('verification_back_dashboard')
        .setLabel('🔙 กลับ')
        .setStyle(ButtonStyle.Secondary)
    );
    rows.push(backButton);

    await interaction.update({
      content: `**📢 เลือกช่องสำหรับส่งข้อความยืนยันตัวตน**\n\nพบ ${totalChannels} ช่องทั้งหมด`,
      embeds: [],
      components: rows
    });

  } else if (value === 'change_mode') {
    const modeMenu = new StringSelectMenuBuilder()
      .setCustomId('verification_change_mode')
      .setPlaceholder('⚙️ เลือกโหมดยืนยันตัวตน')
      .addOptions([
        {
          label: '🔐 รหัสยืนยัน (Code)',
          description: 'ต้องกรอกรหัสที่สุ่มให้',
          value: 'code',
          emoji: '🔐'
        },
        {
          label: '✨ ปุ่มด่วน (Instant)',
          description: 'กดปุ่มเดียวเสร็จ',
          value: 'instant',
          emoji: '✨'
        }
      ]);

    const row = new ActionRowBuilder().addComponents(modeMenu);
    await interaction.update({ 
      content: '**⚙️ เลือกโหมดการยืนยันตัวตน**\n\n' +
               '┊ 🔐 **รหัสยืนยัน**: ปลอดภัยสูง ต้องกรอกรหัส 6 หลัก\n' +
               '┊ ✨ **ปุ่มด่วน**: สะดวกรวดเร็ว กดปุ่มเดียวจบ',
      embeds: [],
      components: [row] 
    });

  } else if (value === 'edit_embed') {
    if (!settings) {
      settings = {
        type: 'code',
        title: '',
        description: '',
        color: 0xFF69B4,
        image: null,
        thumbnail: null,
        footer: '',
        author: ''
      };
      verificationSettings.set(guildId, settings);
    }

    const embed = createVerificationPreview(settings, interaction.guild);

    const editMenu = new StringSelectMenuBuilder()
      .setCustomId('verification_edit_field')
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
        .setCustomId('verification_save')
        .setLabel('💾 บันทึก')
        .setStyle(ButtonStyle.Success),
      new ButtonBuilder()
        .setCustomId('verification_reset_embed')
        .setLabel('🔄 รีเซ็ต Embed')
        .setStyle(ButtonStyle.Danger),
      new ButtonBuilder()
        .setCustomId('verification_back_dashboard')
        .setLabel('🔙 กลับ')
        .setStyle(ButtonStyle.Secondary)
    );

    await interaction.update({
      content: '✨ **ตัวอย่าง Embed ยืนยันตัวตน**\n\n' +
               '📝 เลือกส่วนที่ต้องการแก้ไขด้านล่าง\n' +
               '💡 **เคล็ดลับ:** ใส่ URL รูปภาพที่ลงท้ายด้วย .png, .jpg, .gif\n' +
               '🎨 สามารถปรับแต่งได้ทุกอย่างตามต้องการ!\n' +
               '🔄 **ข้อความทดสอบจะอัปเดตเรียลไทม์**',
      embeds: [embed],
      components: [row1, buttons]
    });

  } else if (value === 'edit_plain') {
    const modal = new ModalBuilder()
      .setCustomId('verification_plain_text_modal')
      .setTitle('แก้ไขข้อความธรรมดา');

    const textInput = new TextInputBuilder()
      .setCustomId('plain_text')
      .setLabel('ข้อความยืนยันตัวตน (ไม่ใช้ Embed)')
      .setStyle(TextInputStyle.Paragraph)
      .setPlaceholder('กรุณากดปุ่มด้านล่างเพื่อยืนยันตัวตน...')
      .setValue(settings?.plainText || '')
      .setRequired(true);

    modal.addComponents(new ActionRowBuilder().addComponents(textInput));
    await interaction.showModal(modal);
  }
}

async function handleRoleSelect(interaction) {
  const guildId = interaction.guild.id;
  const roleId = interaction.values[0];
  
  let settings = verificationSettings.get(guildId);
  if (!settings) {
    settings = {
      type: 'code',
      title: '🛡️ ระบบยืนยันตัวตน',
      description: '**กดปุ่มด้านล่างเพื่อรับรหัสยืนยันตัวตนค่ะ**',
      color: 0xFF69B4
    };
  }
  
  settings.roleId = roleId;
  verificationSettings.set(guildId, settings);
  await saveVerificationSettings();

  const role = interaction.guild.roles.cache.get(roleId);
  const embed = new EmbedBuilder()
    .setTitle('✅ ตั้งค่ายศสำเร็จ')
    .setDescription(
      '╭─────────────────────╮\n' +
      '│  🎭 ยศถูกบันทึกแล้ว  │\n' +
      '╰─────────────────────╯\n\n' +
      `**ยศที่เลือก:** <@&${roleId}>\n` +
      `**ชื่อยศ:** ${role.name}\n\n` +
      `สมาชิกที่ยืนยันตัวตนสำเร็จจะได้รับยศนี้อัตโนมัติ`
    )
    .setColor(0x00FF00)
    .setTimestamp();

  const backButton = new ActionRowBuilder().addComponents(
    new ButtonBuilder()
      .setCustomId('verification_back_dashboard')
      .setLabel('🔙 กลับหน้าหลัก')
      .setStyle(ButtonStyle.Secondary)
  );

  await interaction.update({
    content: null,
    embeds: [embed],
    components: [backButton]
  });

  await updateTestMessage(interaction, guildId);
  logAction(`🎭 ตั้งค่ายศยืนยันตัวตน: ${role.name} ใน ${interaction.guild.name}`);
}

async function handleChannelSelect(interaction) {
  const guildId = interaction.guild.id;
  const channelId = interaction.values[0];
  
  let settings = verificationSettings.get(guildId);
  if (!settings) {
    settings = {
      type: 'code',
      title: '🛡️ ระบบยืนยันตัวตน',
      description: '**กดปุ่มด้านล่างเพื่อรับรหัสยืนยันตัวตนค่ะ**',
      color: 0xFF69B4
    };
  }
  
  settings.channelId = channelId;
  verificationSettings.set(guildId, settings);
  await saveVerificationSettings();

  const embed = new EmbedBuilder()
    .setTitle('✅ ตั้งค่าช่องสำเร็จ')
    .setDescription(
      '╭─────────────────────╮\n' +
      '│  📢 ช่องถูกบันทึกแล้ว  │\n' +
      '╰─────────────────────╯\n\n' +
      `**ช่องที่เลือก:** <#${channelId}>\n\n` +
      `ข้อความยืนยันตัวตนจะถูกส่งไปที่ช่องนี้`
    )
    .setColor(0x00FF00)
    .setTimestamp();

  const backButton = new ActionRowBuilder().addComponents(
    new ButtonBuilder()
      .setCustomId('verification_back_dashboard')
      .setLabel('🔙 กลับหน้าหลัก')
      .setStyle(ButtonStyle.Secondary)
  );

  await interaction.update({
    content: null,
    embeds: [embed],
    components: [backButton]
  });

  await updateTestMessage(interaction, guildId);
  logAction(`📢 ตั้งค่าช่องยืนยันตัวตน: #${interaction.guild.channels.cache.get(channelId)?.name}`);
}

async function handleModeChange(interaction) {
  const guildId = interaction.guild.id;
  const mode = interaction.values[0];
  
  let settings = verificationSettings.get(guildId);
  if (!settings) {
    settings = {
      title: '🛡️ ระบบยืนยันตัวตน',
      description: '**กดปุ่มด้านล่างเพื่อยืนยันตัวตน**',
      color: 0xFF69B4
    };
  }
  
  settings.type = mode;
  verificationSettings.set(guildId, settings);
  await saveVerificationSettings();

  const modeText = mode === 'code' ? '🔐 รหัสยืนยัน (Code)' : '✨ ปุ่มด่วน (Instant)';
  
  const embed = new EmbedBuilder()
    .setTitle('✅ เปลี่ยนโหมดสำเร็จ')
    .setDescription(
      '╭─────────────────────╮\n' +
      '│  ⚙️ โหมดถูกเปลี่ยนแล้ว  │\n' +
      '╰─────────────────────╯\n\n' +
      `**โหมดปัจจุบัน:** ${modeText}\n\n` +
      `${mode === 'code' 
        ? '🔐 ผู้ใช้จะต้องกรอกรหัส 6 หลักเพื่อยืนยันตัวตน' 
        : '✨ ผู้ใช้สามารถกดปุ่มเดียวเพื่อยืนยันตัวตนได้ทันที'}`
    )
    .setColor(0x00FF00)
    .setTimestamp();

  const backButton = new ActionRowBuilder().addComponents(
    new ButtonBuilder()
      .setCustomId('verification_back_dashboard')
      .setLabel('🔙 กลับหน้าหลัก')
      .setStyle(ButtonStyle.Secondary)
  );

  await interaction.update({
    content: null,
    embeds: [embed],
    components: [backButton]
  });

  await updateTestMessage(interaction, guildId);
  logAction(`⚙️ เปลี่ยนโหมดยืนยันตัวตนเป็น: ${mode}`);
}

async function handleEditField(interaction) {
  const field = interaction.values[0];
  const guildId = interaction.guild.id;
  const settings = verificationSettings.get(guildId);

  if (field === 'clear_images') {
    if (!settings) return;
    settings.image = null;
    settings.thumbnail = null;
    verificationSettings.set(guildId, settings);
    await saveVerificationSettings();
    
    await updateTestMessage(interaction, guildId);
    
    await interaction.update({
      content: '✅ ลบรูปภาพทั้งหมดแล้ว! ข้อความทดสอบถูกอัปเดตแล้ว',
      components: []
    });
    return;
  }

  if (field === 'color') {
    const colorMenu = new StringSelectMenuBuilder()
      .setCustomId('verification_select_color')
      .setPlaceholder('🎨 เลือกสี Embed')
      .addOptions([
        { label: '💖 สีชมพู (ค่าเริ่มต้น)', value: '0xFF69B4', emoji: '💖' },
        { label: '❤️ สีแดง', value: '0xFF0000', emoji: '❤️' },
        { label: '💙 สีน้ำเงิน', value: '0x0099FF', emoji: '💙' },
        { label: '💚 สีเขียว', value: '0x00FF00', emoji: '💚' },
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
    .setCustomId(`verification_modal_${field}`)
    .setTitle(`✏️ แก้ไข ${getFieldName(field)}`);

  const input = new TextInputBuilder()
    .setCustomId(field)
    .setLabel(getFieldLabel(field))
    .setStyle(field === 'description' ? TextInputStyle.Paragraph : TextInputStyle.Short)
    .setPlaceholder(getFieldPlaceholder(field))
    .setRequired(false);

  if (settings && settings[field]) {
    input.setValue(settings[field]);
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
    'description': 'ข้อความเนื้อหา (รองรับ Markdown)',
    'image': 'URL รูปแบนเนอร์ใหญ่ (.png, .jpg, .gif)',
    'thumbnail': 'URL รูปไอคอนเล็ก (.png, .jpg, .gif)',
    'footer': 'ข้อความ Footer ด้านล่าง',
    'author': 'ชื่อ Author ด้านบน'
  };
  return labels[field] || field;
}

function getFieldPlaceholder(field) {
  const placeholders = {
    'title': '🛡️ ระบบยืนยันตัวตน',
    'description': '**กดปุ่มด้านล่างเพื่อยืนยันตัวตน**\n✅ รองรับ Markdown\n💡 ใส่อิโมจิได้',
    'image': 'https://example.com/banner.png',
    'thumbnail': 'https://example.com/icon.png',
    'footer': 'ShieldCore Protection System',
    'author': 'ระบบรักษาความปลอดภัย'
  };
  return placeholders[field] || '';
}

async function handleColorSelect(interaction) {
  const guildId = interaction.guild.id;
  const colorHex = interaction.values[0];
  const colorInt = parseInt(colorHex, 16);

  let settings = verificationSettings.get(guildId);
  if (!settings) {
    settings = {};
  }

  settings.color = colorInt;
  verificationSettings.set(guildId, settings);
  await saveVerificationSettings();

  await updateTestMessage(interaction, guildId);

  const embed = createVerificationPreview(settings, interaction.guild);

  const editMenu = new StringSelectMenuBuilder()
    .setCustomId('verification_edit_field')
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
      .setCustomId('verification_save')
      .setLabel('💾 บันทึก')
      .setStyle(ButtonStyle.Success),
    new ButtonBuilder()
      .setCustomId('verification_reset_embed')
      .setLabel('🔄 รีเซ็ต Embed')
      .setStyle(ButtonStyle.Danger),
    new ButtonBuilder()
      .setCustomId('verification_back_dashboard')
      .setLabel('🔙 กลับ')
      .setStyle(ButtonStyle.Secondary)
  );

  await interaction.update({
    content: `✅ เปลี่ยนสีเป็น \`${colorHex}\` แล้ว! ข้อความทดสอบอัปเดตแล้ว\n\n` +
             '✨ **ตัวอย่าง Embed ยืนยันตัวตน**\n\n' +
             '📝 เลือกส่วนที่ต้องการแก้ไขด้านล่าง\n' +
             '💡 **เคล็ดลับ:** ใส่ URL รูปภาพที่ลงท้ายด้วย .png, .jpg, .gif\n' +
             '🎨 สามารถปรับแต่งได้ทุกอย่างตามต้องการ!\n' +
             '🔄 **ข้อความทดสอบจะอัปเดตเรียลไทม์**',
    embeds: [embed],
    components: [row1, buttons]
  });
}

async function handleEditModal(interaction) {
  const guildId = interaction.guild.id;
  const fieldName = interaction.customId.replace('verification_modal_', '');
  const value = interaction.fields.getTextInputValue(fieldName).trim();

  let settings = verificationSettings.get(guildId);
  if (!settings) {
    settings = {
      type: 'code',
      color: 0xFF69B4
    };
  }

  if (value === '') {
    delete settings[fieldName];
  } else {
    if ((fieldName === 'image' || fieldName === 'thumbnail') && value) {
      const validExtensions = ['.png', '.jpg', '.jpeg', '.gif', '.webp'];
      const isValidUrl = validExtensions.some(ext => value.toLowerCase().includes(ext));
      
      if (!isValidUrl && !value.startsWith('http')) {
        return interaction.reply({
          content: '❌ **URL ไม่ถูกต้อง!**\n\n' +
                   '💡 กรุณาใส่ URL รูปภาพที่:\n' +
                   '┊ เริ่มต้นด้วย `http://` หรือ `https://`\n' +
                   '┊ ลงท้ายด้วย `.png`, `.jpg`, `.gif` หรือ `.webp`\n\n' +
                   '**ตัวอย่าง:**\n' +
                   '`https://i.imgur.com/example.png`\n' +
                   '`https://cdn.discordapp.com/attachments/.../image.jpg`',
          ephemeral: true
        });
      }
    }
    
    settings[fieldName] = value;
  }

  verificationSettings.set(guildId, settings);
  await saveVerificationSettings();

  await updateTestMessage(interaction, guildId);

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

function createVerificationPreview(config, guild) {
  const embed = new EmbedBuilder()
    .setColor(config.color || 0xFF69B4)
    .setTimestamp();

  if (config.title) {
    embed.setTitle(config.title);
  }

  if (config.description) {
    embed.setDescription(config.description);
  }

  if (config.author) {
    embed.setAuthor({ 
      name: config.author,
      iconURL: guild.iconURL() || undefined
    });
  }

  if (config.footer) {
    embed.setFooter({ text: config.footer });
  }

  if (config.image) {
    embed.setImage(config.image);
  }

  if (config.thumbnail) {
    embed.setThumbnail(config.thumbnail);
  }

  if (!config.title && !config.description) {
    embed.setTitle('🛡️ ระบบยืนยันตัวตน')
      .setDescription('กดปุ่มด้านล่างเพื่อยืนยันตัวตน\n\n💡 **เคล็ดลับ:** ไปที่เมนูแก้ไข Embed เพื่อปรับแต่ง!');
  }

  return embed;
}

async function handleVerificationButton(interaction) {
  const action = interaction.customId.split('_')[1];
  const guildId = interaction.guild.id;
  const settings = verificationSettings.get(guildId);

  if (action === 'send') {
    if (!settings || !settings.channelId || !settings.roleId) {
      return interaction.reply({
        content: '❌ กรุณาตั้งค่าช่องและยศก่อน',
        ephemeral: true
      });
    }

    const channel = interaction.guild.channels.cache.get(settings.channelId);
    if (!channel) {
      return interaction.reply({
        content: '❌ ไม่พบช่องที่ตั้งค่าไว้',
        ephemeral: true
      });
    }

    const embed = createVerificationPreview(settings, interaction.guild);
    const button = new ButtonBuilder()
      .setCustomId(`verify_${guildId}`)
      .setLabel(settings.type === 'code' ? '🔐 ยืนยันตัวตน' : '✨ ยืนยันตัวตนเลย!')
      .setStyle(settings.type === 'code' ? ButtonStyle.Primary : ButtonStyle.Success);

    const row = new ActionRowBuilder().addComponents(button);

    await channel.send({ embeds: [embed], components: [row] });
    await interaction.reply({
      content: `✅ ส่งข้อความยืนยันตัวตนไปที่ <#${channel.id}> แล้ว`,
      ephemeral: true
    });
    logAction(`📤 ส่งข้อความยืนยันตัวตนใน ${interaction.guild.name}`);

  } else if (action === 'delete') {
    verificationSettings.delete(guildId);
    testMessageIds.delete(guildId);
    await saveVerificationSettings();
    await interaction.update({
      content: '🗑️ ลบการตั้งค่าและข้อความทดสอบแล้ว',
      embeds: [],
      components: []
    });
    logAction(`🗑️ ลบการตั้งค่าระบบยืนยันตัวตนใน ${interaction.guild.name}`);

  } else if (action === 'save') {
    await saveVerificationSettings();
    await interaction.reply({
      content: '✅ บันทึกการตั้งค่าแล้ว',
      ephemeral: true
    });

  } else if (action === 'back') {
    await showVerificationDashboard(interaction, true);

  } else if (action === 'reset') {
    const guildId = interaction.guild.id;
    let settings = verificationSettings.get(guildId);
    if (settings) {
      delete settings.title;
      delete settings.description;
      delete settings.image;
      delete settings.thumbnail;
      delete settings.footer;
      delete settings.author;
      settings.color = 0xFF69B4;
      
      verificationSettings.set(guildId, settings);
      await saveVerificationSettings();
      
      await updateTestMessage(interaction, guildId);
      
      await interaction.update({
        content: '🔄 **รีเซ็ต Embed สำเร็จ!**\n\nค่าทั้งหมดถูกรีเซ็ตเป็นค่าเริ่มต้น ข้อความทดสอบอัปเดตแล้ว',
        embeds: [],
        components: []
      });
    }
  }
}

async function handleVerifyButton(interaction) {
  const guildId = interaction.guild.id;
  const settings = verificationSettings.get(guildId);

  if (!settings) {
    return interaction.reply({
      content: '❌ ไม่พบการตั้งค่าระบบยืนยันตัวตน',
      ephemeral: true
    });
  }

  const member = interaction.member;
  const role = interaction.guild.roles.cache.get(settings.roleId);

  if (!role) {
    return interaction.reply({
      content: '❌ ไม่พบยศที่ตั้งค่าไว้ กรุณาติดต่อแอดมิน',
      ephemeral: true
    });
  }

  if (member.roles.cache.has(role.id)) {
    return interaction.reply({
      content: '✅ คุณยืนยันตัวตนแล้ว!',
      ephemeral: true
    });
  }

  if (settings.type === 'code') {
    const verificationCode = generateVerificationCode();
    const userKey = `${guildId}_${member.id}`;
    userVerificationCodes.set(userKey, verificationCode);

    setTimeout(() => {
      userVerificationCodes.delete(userKey);
    }, 3 * 60 * 1000);

    const modal = new ModalBuilder()
      .setCustomId(`verify_input_code_${guildId}`)
      .setTitle('ยืนยันตัวตน - CAPTCHA');

    const codeDisplay = new TextInputBuilder()
      .setCustomId('code_display')
      .setLabel(`รหัสของคุณ (อายุใช้: 3 นาที)`)
      .setStyle(TextInputStyle.Short)
      .setValue(verificationCode)
      .setRequired(true);

    const codeInput = new TextInputBuilder()
      .setCustomId('verification_code')
      .setLabel('กรอกรหัสด้านบนให้ถูกต้องภายใน 3 นาที')
      .setStyle(TextInputStyle.Short)
      .setPlaceholder('กรอกรหัสเดียวกันตามบน')
      .setRequired(true)
      .setMinLength(6)
      .setMaxLength(6);

    modal.addComponents(
      new ActionRowBuilder().addComponents(codeDisplay),
      new ActionRowBuilder().addComponents(codeInput)
    );

    await interaction.showModal(modal);
    logAction(`🎲 สุ่มรหัส ${verificationCode} ให้ ${member.user.tag}`);

  } else {
    try {
      await member.roles.add(role);

      const embed = new EmbedBuilder()
        .setTitle('✨ ยืนยันตัวตนสำเร็จ!')
        .setColor(0x00FF00)
        .setDescription('╭─────────────────────╮\n│  🎉 ยินดีต้อนรับค่ะ!  │\n╰─────────────────────╯')
        .addFields({
          name: '📋 รายละเอียด',
          value: `╭┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈╮\n` +
                 `┊ 👤 ผู้ใช้ : ${member.user.tag}\n` +
                 `┊ ✅ สถานะ : ยืนยันตัวตนแล้ว\n` +
                 `┊ 🎭 ยศที่ได้รับ : <@&${role.id}>\n` +
                 `┊ 📅 เวลา : <t:${Math.floor(Date.now() / 1000)}:f>\n` +
                 `╰┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈╯`
        })
        .setFooter({ text: 'ShieldCore Protection • ซาเนะ 💕' })
        .setTimestamp()
        .setThumbnail(member.user.displayAvatarURL());

      await interaction.reply({ embeds: [embed], ephemeral: true });
      logAction(`✅ ${member.user.tag} ยืนยันตัวตนสำเร็จ (แบบด่วน)`);

    } catch (error) {
      logAction(`❌ ไม่สามารถให้ยศ: ${error.message}`);
      await interaction.reply({
        content: '❌ เกิดข้อผิดพลาด กรุณาติดต่อแอดมิน',
        ephemeral: true
      });
    }
  }
}

async function handleInputCodeModal(interaction) {
  const guildId = interaction.guild.id;
  const settings = verificationSettings.get(guildId);
  const member = interaction.member;
  const inputCode = interaction.fields.getTextInputValue('verification_code');
  const userKey = `${guildId}_${member.id}`;
  const correctCode = userVerificationCodes.get(userKey);

  if (!correctCode) {
    return interaction.reply({
      content: '❌ รหัสหมดอายุแล้ว (3 นาที) กรุณากดปุ่มใหม่อีกครั้ง',
      ephemeral: true
    });
  }

  if (inputCode !== correctCode) {
    const errorEmbed = new EmbedBuilder()
      .setTitle('❌ รหัสยืนยันไม่ถูกต้อง')
      .setDescription('╭─────────────────────╮\n│  🔐 รหัสผิดค่ะ  │\n╰─────────────────────╯')
      .addFields({
        name: '📝 รายละเอียด',
        value: `┊ 👤 ผู้ใช้ : ${interaction.user.tag}\n` +
               `┊ ❌ รหัสที่กรอก : \`${inputCode}\`\n` +
               `┊ 💡 กรุณาลองใหม่อีกครั้ง`
      })
      .setColor(0xFF0000)
      .setTimestamp();

    await interaction.reply({ embeds: [errorEmbed], ephemeral: true });
    logAction(`❌ ${interaction.user.tag} กรอกรหัสผิด: ${inputCode}`);
    return;
  }

  const role = interaction.guild.roles.cache.get(settings.roleId);
  if (!role) {
    return interaction.reply({
      content: '❌ ไม่พบยศที่ตั้งค่าไว้',
      ephemeral: true
    });
  }

  try {
    await member.roles.add(role);
    userVerificationCodes.delete(userKey);

    const embed = new EmbedBuilder()
      .setTitle('✅ ยืนยันตัวตนสำเร็จ!')
      .setColor(0x00FF00)
      .setDescription('╭─────────────────────╮\n│  🎉 ยินดีต้อนรับค่ะ!  │\n╰─────────────────────╯')
      .addFields({
        name: '📋 รายละเอียด',
        value: `╭┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈╮\n` +
               `┊ 👤 ผู้ใช้ : ${member.user.tag}\n` +
               `┊ ✅ รหัส : \`${inputCode}\` (ถูกต้อง)\n` +
               `┊ 🎭 ยศที่ได้รับ : <@&${role.id}>\n` +
               `┊ 📅 เวลา : <t:${Math.floor(Date.now() / 1000)}:f>\n` +
               `╰┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈╯`
      })
      .setFooter({ text: 'ShieldCore Protection • ซาเนะ 💕' })
      .setTimestamp()
      .setThumbnail(member.user.displayAvatarURL());

    await interaction.reply({ embeds: [embed], ephemeral: true });
    logAction(`✅ ${member.user.tag} ยืนยันตัวตนสำเร็จด้วยรหัส: ${inputCode}`);

  } catch (error) {
    logAction(`❌ ไม่สามารถให้ยศ: ${error.message}`);
    await interaction.reply({
      content: '❌ เกิดข้อผิดพลาด กรุณาติดต่อแอดมิน',
      ephemeral: true
    });
  }
}

function registerVerificationHandlers(client) {
  loadVerificationSettings();

  client.on('interactionCreate', async (interaction) => {
    try {
      if (interaction.isChatInputCommand() && interaction.commandName === 'verification') {
        await showVerificationDashboard(interaction);
        
        // ส่งข้อความทดสอบอัตโนมัติ
        const guildId = interaction.guild.id;
        const settings = verificationSettings.get(guildId) || {
          type: 'code',
          title: '🛡️ ระบบยืนยันตัวตน',
          description: '**กดปุ่มด้านล่างเพื่อรับรหัสยืนยันตัวตนค่ะ**',
          color: 0xFF69B4
        };

        const embed = createVerificationPreview(settings, interaction.guild);
        const button = new ButtonBuilder()
          .setCustomId(`verify_test_${guildId}`)
          .setLabel(settings.type === 'code' ? '🔐 ยืนยันตัวตน' : '✨ ยืนยันตัวตนเลย!')
          .setStyle(settings.type === 'code' ? ButtonStyle.Primary : ButtonStyle.Success)
          .setDisabled(true);

        const row = new ActionRowBuilder().addComponents(button);

        const testMessage = await interaction.channel.send({
          content: '🧪 **ตัวอย่างข้อความยืนยันตัวตน (อัปเดตเรียลไทม์)**\n\n' +
                   '⚠️ นี่เป็นเพียงตัวอย่าง ปุ่มนี้ไม่ทำงานจริง\n' +
                   '💡 ใช้ปุ่ม "📤 ส่งข้อความยืนยัน" ใน Dashboard เพื่อส่งข้อความจริง\n' +
                   '🔄 **ข้อความนี้จะอัปเดตเรียลไทม์เมื่อคุณแก้ไขการตั้งค่า**',
          embeds: [embed],
          components: [row]
        });

        testMessageIds.set(guildId, testMessage.id);
      } 
      else if (interaction.isStringSelectMenu()) {
        if (interaction.customId === 'verification_settings_menu') {
          await handleVerificationSelectMenu(interaction);
        } else if (interaction.customId.startsWith('verification_select_channel_')) {
          await handleChannelSelect(interaction);
        } else if (interaction.customId === 'verification_change_mode') {
          await handleModeChange(interaction);
        } else if (interaction.customId === 'verification_edit_field') {
          await handleEditField(interaction);
        } else if (interaction.customId === 'verification_select_color') {
          await handleColorSelect(interaction);
        }
      }
      else if (interaction.isRoleSelectMenu() && interaction.customId === 'verification_select_role') {
        await handleRoleSelect(interaction);
      }
      else if (interaction.isButton()) {
        if (interaction.customId.startsWith('verification_')) {
          await handleVerificationButton(interaction);
        } else if (interaction.customId.startsWith('verify_') && !interaction.customId.includes('test')) {
          await handleVerifyButton(interaction);
        }
      } 
      else if (interaction.isModalSubmit()) {
        if (interaction.customId.startsWith('verify_input_code_')) {
          await handleInputCodeModal(interaction);
        } else if (interaction.customId.startsWith('verification_modal_')) {
          await handleEditModal(interaction);
        } else if (interaction.customId === 'verification_plain_text_modal') {
          const plainText = interaction.fields.getTextInputValue('plain_text');
          const guildId = interaction.guild.id;
          let settings = verificationSettings.get(guildId);
          if (!settings) settings = {};
          settings.plainText = plainText;
          verificationSettings.set(guildId, settings);
          await saveVerificationSettings();
          await interaction.reply({
            content: '✅ บันทึกข้อความธรรมดาแล้ว',
            ephemeral: true
          });
        }
      }
    } catch (error) {
      logAction(`❌ Error in verification: ${error.message}`);
      console.error(error);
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
  verificationCommand,
  registerVerificationHandlers
};