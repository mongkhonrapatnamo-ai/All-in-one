const {
  SlashCommandBuilder,
  ModalBuilder,
  TextInputBuilder,
  TextInputStyle,
  ActionRowBuilder,
  EmbedBuilder,
  ButtonBuilder,
  ButtonStyle,
  PermissionFlagsBits
} = require('discord.js');
const { logAction } = require('../utils/logger');

// รายชื่อผู้พัฒนา
const DEVELOPER_IDS = [
  '1038673636049047633', // Developer 1
  '1160940822775222305'  // Developer 2
];

// เก็บข้อมูลการแจ้งปัญหา (ใช้ Map เพื่อเก็บข้อมูลชั่วคราว)
const reportData = new Map();

// สร้างคำสั่ง /แจ้งปัญหา
const reportCommand = new SlashCommandBuilder()
  .setName('แจ้งปัญหา')
  .setDescription('แจ้งปัญหา/บัคของบอทให้ผู้พัฒนาทราบ')
  .setDefaultMemberPermissions(PermissionFlagsBits.Administrator);

// จัดการคำสั่ง /แจ้งปัญหา
async function handleReportCommand(interaction) {
  try {
    // สร้าง Modal
    const modal = new ModalBuilder()
      .setCustomId('report_modal')
      .setTitle('📝 แจ้งปัญหา/บัคของบอท');

    // สร้าง Text Input สำหรับหัวข้อ
    const titleInput = new TextInputBuilder()
      .setCustomId('report_title')
      .setLabel('📌 หัวข้อปัญหา')
      .setStyle(TextInputStyle.Short)
      .setPlaceholder('เช่น: บอทไม่ตอบสนองคำสั่ง')
      .setRequired(true)
      .setMaxLength(100);

    // สร้าง Text Input สำหรับรายละเอียด
    const descriptionInput = new TextInputBuilder()
      .setCustomId('report_description')
      .setLabel('📋 รายละเอียดปัญหา/บัคที่พบ')
      .setStyle(TextInputStyle.Paragraph)
      .setPlaceholder('อธิบายปัญหาที่พบเจอโดยละเอียด')
      .setRequired(true)
      .setMinLength(10)
      .setMaxLength(1000);

    // สร้าง Text Input สำหรับลิงก์เชิญ
    const inviteInput = new TextInputBuilder()
      .setCustomId('report_invite')
      .setLabel('🔗 ลิงก์เชิญเซิร์ฟเวอร์')
      .setStyle(TextInputStyle.Short)
      .setPlaceholder('https://discord.gg/xxxxx')
      .setRequired(true)
      .setMinLength(10);

    // สร้าง Action Rows
    const row1 = new ActionRowBuilder().addComponents(titleInput);
    const row2 = new ActionRowBuilder().addComponents(descriptionInput);
    const row3 = new ActionRowBuilder().addComponents(inviteInput);

    modal.addComponents(row1, row2, row3);

    await interaction.showModal(modal);
  } catch (error) {
    logAction(`❌ Error showing modal: ${error.message}`);
    console.error('Full error:', error);
    if (!interaction.replied) {
      await interaction.reply({
        content: '❌ เกิดข้อผิดพลาดในการเปิด Modal',
        ephemeral: true
      }).catch(() => {});
    }
  }
}

// จัดการ Modal Submit
async function handleReportModalSubmit(interaction) {
  try {
    const title = interaction.fields.getTextInputValue('report_title');
    const description = interaction.fields.getTextInputValue('report_description');
    const invite = interaction.fields.getTextInputValue('report_invite');

    // Defer ทันที (สำคัญมาก!)
    await interaction.deferReply({ ephemeral: true });

    const guild = interaction.guild;
    const user = interaction.user;
    const channel = interaction.channel;

    // สร้าง Report ID
    const reportId = `${Date.now()}_${guild.id}`;

    // เก็บข้อมูลการแจ้งปัญหา
    reportData.set(reportId, {
      title,
      description,
      invite,
      guildId: guild.id,
      guildName: guild.name,
      channelId: channel.id,
      userId: user.id,
      userTag: user.tag,
      timestamp: Date.now()
    });

    // สร้าง Embed สำหรับผู้พัฒนา
    const devEmbed = new EmbedBuilder()
      .setTitle('🚨 มีการแจ้งปัญหาใหม่!')
      .setDescription(`**หัวข้อ:** ${title}`)
      .setColor(0xED4245)
      .addFields(
        {
          name: '📝 รายละเอียดปัญหา',
          value: description.length > 1024 ? description.substring(0, 1021) + '...' : description,
          inline: false
        },
        {
          name: '🏠 เซิร์ฟเวอร์',
          value: `**${guild.name}**\n\`${guild.id}\``,
          inline: true
        },
        {
          name: '👤 ผู้แจ้ง',
          value: `${user}\n\`${user.tag}\``,
          inline: true
        },
        {
          name: '👥 สมาชิก',
          value: `${guild.memberCount} คน`,
          inline: true
        },
        {
          name: '🔗 ลิงก์เชิญเซิร์ฟ',
          value: invite,
          inline: false
        },
        {
          name: '📊 ข้อมูลเพิ่มเติม',
          value: `**ช่องที่แจ้ง:** <#${channel.id}>\n**เวลา:** <t:${Math.floor(Date.now() / 1000)}:F>`,
          inline: false
        }
      )
      .setThumbnail(guild.iconURL({ size: 256 }) || 'https://cdn.discordapp.com/embed/avatars/0.png')
      .setFooter({ 
        text: `Report ID: ${reportId} | ShieldCore Report System`, 
        iconURL: user.displayAvatarURL({ size: 64 }) 
      })
      .setTimestamp();

    // สร้างปุ่ม
    const replyButton = new ButtonBuilder()
      .setCustomId(`report_reply_${reportId}`)
      .setLabel('💬 ตอบกลับ')
      .setStyle(ButtonStyle.Primary)
      .setEmoji('💬');

    const resolveButton = new ButtonBuilder()
      .setCustomId(`report_resolve_${reportId}`)
      .setLabel('✅ ปล่อยผ่าน')
      .setStyle(ButtonStyle.Success)
      .setEmoji('✅');

    const row = new ActionRowBuilder().addComponents(replyButton, resolveButton);

    // ส่ง DM ไปหาผู้พัฒนาทั้งหมด
    let sentCount = 0;
    const failedDevs = [];

    for (const devId of DEVELOPER_IDS) {
      try {
        const developer = await interaction.client.users.fetch(devId);
        await developer.send({
          content: `🔔 **[แจ้งปัญหาจากเซิร์ฟเวอร์]**\nมีการแจ้งปัญหาใหม่จาก **${guild.name}**`,
          embeds: [devEmbed],
          components: [row]
        });
        sentCount++;
        logAction(`✅ ส่ง DM แจ้งปัญหาไปยัง ${developer.tag} สำเร็จ`);
      } catch (error) {
        failedDevs.push(devId);
        logAction(`❌ ไม่สามารถส่ง DM ไปยัง ${devId}: ${error.message}`);
      }
    }

    // ตอบกลับผู้แจ้ง
    const successEmbed = new EmbedBuilder()
      .setTitle('✅ ส่งรายงานปัญหาสำเร็จ!')
      .setDescription('ขอบคุณที่แจ้งปัญหาค่ะ ผู้พัฒนาได้รับการแจ้งเตือนแล้ว')
      .setColor(0x57F287)
      .addFields(
        {
          name: '📝 หัวข้อที่แจ้ง',
          value: title,
          inline: false
        },
        {
          name: '📊 สถานะ',
          value: `✅ ส่งแจ้งเตือนไปยังผู้พัฒนา ${sentCount}/${DEVELOPER_IDS.length} คน`,
          inline: false
        },
        {
          name: '⏰ ระยะเวลาตอบกลับโดยประมาณ',
          value: '• โดยทั่วไปภายใน **24-48 ชั่วโมง**\n• กรณีเร่งด่วนจะได้รับการติดต่อกลับเร็วขึ้น',
          inline: false
        },
        {
          name: '💡 หมายเหตุ',
          value: '• ผู้พัฒนาจะตอบกลับมาที่ห้องนี้\n• กรุณาเปิด DM เผื่อผู้พัฒนาติดต่อโดยตรง\n• หาก 3 วันยังไม่มีการตอบกลับ กรุณาแจ้งใหม่อีกครั้งค่ะ',
          inline: false
        }
      )
      .setFooter({ 
        text: `Report ID: ${reportId} | เก็บไว้เพื่อติดตามสถานะ`, 
        iconURL: interaction.client.user.displayAvatarURL({ size: 64 })
      })
      .setTimestamp();

    await interaction.editReply({ embeds: [successEmbed] });

    logAction(`📨 [REPORT SYSTEM] ${user.tag} แจ้งปัญหาจาก ${guild.name}: ${title}`);
  } catch (error) {
    logAction(`❌ Error in modal submit: ${error.message}`);
    if (interaction.deferred) {
      await interaction.editReply({
        content: '❌ เกิดข้อผิดพลาดในการส่งรายงาน กรุณาลองใหม่อีกครั้ง'
      }).catch(() => {});
    }
  }
}

// จัดการปุ่มตอบกลับ
async function handleReportReply(interaction) {
  try {
    const reportId = interaction.customId.replace('report_reply_', '');
    const data = reportData.get(reportId);

    if (!data) {
      return interaction.reply({
        content: '❌ ไม่พบข้อมูลการแจ้งปัญหานี้ หรือข้อมูลหมดอายุแล้ว',
        ephemeral: true
      });
    }

    // สร้าง Modal สำหรับตอบกลับ
    const modal = new ModalBuilder()
      .setCustomId(`report_reply_modal_${reportId}`)
      .setTitle('💬 ตอบกลับการแจ้งปัญหา');

    const replyInput = new TextInputBuilder()
      .setCustomId('reply_message')
      .setLabel('💬 ข้อความตอบกลับ')
      .setStyle(TextInputStyle.Paragraph)
      .setPlaceholder('เขียนข้อความตอบกลับ')
      .setRequired(true)
      .setMinLength(10)
      .setMaxLength(1000);

    const row = new ActionRowBuilder().addComponents(replyInput);
    modal.addComponents(row);

    await interaction.showModal(modal);
  } catch (error) {
    logAction(`❌ Error in reply button: ${error.message}`);
    if (!interaction.replied) {
      await interaction.reply({
        content: '❌ เกิดข้อผิดพลาด',
        ephemeral: true
      }).catch(() => {});
    }
  }
}

// จัดการ Modal ตอบกลับ
async function handleReplyModalSubmit(interaction) {
  try {
    const reportId = interaction.customId.replace('report_reply_modal_', '');
    const replyMessage = interaction.fields.getTextInputValue('reply_message');
    const data = reportData.get(reportId);

    if (!data) {
      return interaction.reply({
        content: '❌ ไม่พบข้อมูลการแจ้งปัญหานี้',
        ephemeral: true
      });
    }

    // Defer ทันที
    await interaction.deferReply({ ephemeral: true });

    const guild = await interaction.client.guilds.fetch(data.guildId);
    const channel = await guild.channels.fetch(data.channelId);
    const user = await interaction.client.users.fetch(data.userId);

    // สร้าง Embed สำหรับตอบกลับในเซิร์ฟ
    const replyEmbed = new EmbedBuilder()
      .setTitle('💬 ผู้พัฒนาตอบกลับปัญหาของคุณแล้ว!')
      .setDescription('ผู้พัฒนาได้ตรวจสอบและตอบกลับเกี่ยวกับปัญหาที่คุณแจ้งมาแล้วค่ะ')
      .setColor(0x5865F2)
      .addFields(
        {
          name: '📝 หัวข้อที่แจ้ง',
          value: data.title,
          inline: false
        },
        {
          name: '💬 คำตอบจากผู้พัฒนา',
          value: replyMessage,
          inline: false
        },
        {
          name: '👤 ตอบกลับโดย',
          value: `${interaction.user}\n\`${interaction.user.tag}\``,
          inline: true
        },
        {
          name: '⏰ เวลา',
          value: `<t:${Math.floor(Date.now() / 1000)}:F>`,
          inline: true
        }
      )
      .setThumbnail(interaction.user.displayAvatarURL({ size: 256 }))
      .setFooter({ 
        text: `Report ID: ${reportId} | ShieldCore Report System`, 
        iconURL: interaction.client.user.displayAvatarURL({ size: 64 })
      })
      .setTimestamp();

    // ส่งข้อความในเซิร์ฟ
    await channel.send({
      content: `🔔 <@${data.userId}> มีการตอบกลับปัญหาที่คุณแจ้งมาค่ะ`,
      embeds: [replyEmbed]
    });

    // ส่ง DM ให้ผู้แจ้งด้วย (ถ้าเปิด DM)
    try {
      await user.send({
        content: `🔔 **[การตอบกลับจากผู้พัฒนา]**\nผู้พัฒนาได้ตอบกลับเกี่ยวกับปัญหาที่คุณแจ้งมาในเซิร์ฟ **${data.guildName}** แล้วค่ะ`,
        embeds: [replyEmbed]
      });
    } catch (dmError) {
      logAction(`⚠️ ไม่สามารถส่ง DM ไปยัง ${user.tag}: ${dmError.message}`);
    }

    // ตอบกลับผู้พัฒนา
    const confirmEmbed = new EmbedBuilder()
      .setTitle('✅ ส่งคำตอบสำเร็จ!')
      .setDescription(`คำตอบของคุณถูกส่งไปยัง **${data.guildName}** แล้วค่ะ`)
      .setColor(0x57F287)
      .addFields(
        {
          name: '📊 สถานะ',
          value: '✅ ส่งข้อความในเซิร์ฟเวอร์สำเร็จ\n✅ แจ้งเตือนผู้แจ้งปัญหาแล้ว',
          inline: false
        },
        {
          name: '💬 ข้อความที่ส่ง',
          value: replyMessage.length > 200 ? replyMessage.substring(0, 197) + '...' : replyMessage,
          inline: false
        }
      )
      .setFooter({ text: 'ShieldCore Report System' })
      .setTimestamp();

    await interaction.editReply({ embeds: [confirmEmbed] });

    logAction(`💬 [REPORT SYSTEM] ${interaction.user.tag} ตอบกลับรายงาน ${reportId}`);

  } catch (error) {
    logAction(`❌ ไม่สามารถส่งคำตอบ: ${error.message}`);
    if (interaction.deferred) {
      await interaction.editReply({
        content: `❌ เกิดข้อผิดพลาด: ${error.message}\nอาจเป็นเพราะ:\n• บอทถูกเตะออกจากเซิร์ฟ\n• ไม่มีสิทธิ์ส่งข้อความในช่องนั้น\n• ช่องถูกลบไปแล้ว`
      }).catch(() => {});
    }
  }
}

// จัดการปุ่มปล่อยผ่าน
async function handleReportResolve(interaction) {
  try {
    const reportId = interaction.customId.replace('report_resolve_', '');
    const data = reportData.get(reportId);

    if (!data) {
      return interaction.reply({
        content: '❌ ไม่พบข้อมูลการแจ้งปัญหานี้',
        ephemeral: true
      });
    }

    // Defer ทันที
    await interaction.deferReply({ ephemeral: true });

    const guild = await interaction.client.guilds.fetch(data.guildId);
    const channel = await guild.channels.fetch(data.channelId);
    const user = await interaction.client.users.fetch(data.userId);

    // สร้าง Embed สำหรับแจ้งเตือนว่าปล่อยผ่าน
    const resolveEmbed = new EmbedBuilder()
      .setTitle('✅ ผู้พัฒนาได้ตรวจสอบปัญหาแล้ว')
      .setDescription('ขอบคุณที่แจ้งปัญหาค่ะ ผู้พัฒนาได้รับทราบและบันทึกไว้แล้ว')
      .setColor(0x57F287)
      .addFields(
        {
          name: '📝 หัวข้อที่แจ้ง',
          value: data.title,
          inline: false
        },
        {
          name: '📊 สถานะ',
          value: '✅ **รับทราบแล้ว**\nผู้พัฒนาได้รับทราบปัญหาของคุณและจะดำเนินการตรวจสอบค่ะ',
          inline: false
        },
        {
          name: '👤 ตรวจสอบโดย',
          value: `${interaction.user}\n\`${interaction.user.tag}\``,
          inline: true
        },
        {
          name: '⏰ เวลา',
          value: `<t:${Math.floor(Date.now() / 1000)}:F>`,
          inline: true
        },
        {
          name: '💡 หมายเหตุ',
          value: '• ปัญหานี้จะได้รับการตรวจสอบและแก้ไข\n• หากต้องการข้อมูลเพิ่มเติม ผู้พัฒนาจะติดต่อกลับ\n• ขอบคุณที่ช่วยปรับปรุงบอทให้ดีขึ้นค่ะ',
          inline: false
        }
      )
      .setThumbnail(interaction.client.user.displayAvatarURL({ size: 256 }))
      .setFooter({ 
        text: `Report ID: ${reportId} | ShieldCore Report System`, 
        iconURL: interaction.client.user.displayAvatarURL({ size: 64 })
      })
      .setTimestamp();

    // ส่งข้อความในเซิร์ฟ
    await channel.send({
      content: `✅ <@${data.userId}> ผู้พัฒนาได้รับทราบปัญหาที่คุณแจ้งมาแล้วค่ะ`,
      embeds: [resolveEmbed]
    });

    // ส่ง DM ให้ผู้แจ้งด้วย (ถ้าเปิด DM)
    try {
      await user.send({
        content: `✅ **[การตอบกลับจากผู้พัฒนา]**\nผู้พัฒนาได้รับทราบปัญหาที่คุณแจ้งมาในเซิร์ฟ **${data.guildName}** แล้วค่ะ`,
        embeds: [resolveEmbed]
      });
    } catch (dmError) {
      logAction(`⚠️ ไม่สามารถส่ง DM ไปยัง ${user.tag}: ${dmError.message}`);
    }

    // ตอบกลับผู้พัฒนา
    const confirmEmbed = new EmbedBuilder()
      .setTitle('✅ ปล่อยผ่านสำเร็จ!')
      .setDescription(`รายงานจาก **${data.guildName}** ถูกปล่อยผ่านแล้วค่ะ`)
      .setColor(0x57F287)
      .addFields(
        {
          name: '📊 สถานะ',
          value: '✅ แจ้งเตือนผู้แจ้งปัญหาแล้ว\n✅ บันทึกรายงานเรียบร้อย',
          inline: false
        },
        {
          name: '📝 รายงาน',
          value: data.title,
          inline: false
        }
      )
      .setFooter({ text: 'ShieldCore Report System' })
      .setTimestamp();

    await interaction.editReply({ embeds: [confirmEmbed] });

    // ลบข้อมูลการแจ้งปัญหา
    reportData.delete(reportId);

    logAction(`✅ [REPORT SYSTEM] ${interaction.user.tag} ปล่อยผ่านรายงาน ${reportId}`);

  } catch (error) {
    logAction(`❌ ไม่สามารถปล่อยผ่าน: ${error.message}`);
    if (interaction.deferred) {
      await interaction.editReply({
        content: `❌ เกิดข้อผิดพลาด: ${error.message}\nอาจเป็นเพราะ:\n• บอทถูกเตะออกจากเซิร์ฟ\n• ไม่มีสิทธิ์ส่งข้อความในช่องนั้น\n• ช่องถูกลบไปแล้ว`
      }).catch(() => {});
    }
  }
}

// ลงทะเบียนระบบ
function registerReportSystem(client) {
  // จัดการ Interaction
  client.on('interactionCreate', async (interaction) => {
    try {
      // Modal Submit สำหรับแจ้งปัญหา
      if (interaction.isModalSubmit() && interaction.customId === 'report_modal') {
        await handleReportModalSubmit(interaction);
      }

      // Modal Submit สำหรับตอบกลับ
      if (interaction.isModalSubmit() && interaction.customId.startsWith('report_reply_modal_')) {
        await handleReplyModalSubmit(interaction);
      }

      // Button สำหรับตอบกลับ
      if (interaction.isButton() && interaction.customId.startsWith('report_reply_')) {
        await handleReportReply(interaction);
      }

      // Button สำหรับปล่อยผ่าน
      if (interaction.isButton() && interaction.customId.startsWith('report_resolve_')) {
        await handleReportResolve(interaction);
      }
    } catch (error) {
      logAction(`❌ [REPORT SYSTEM] Error: ${error.message}`);
      if (!interaction.replied && !interaction.deferred) {
        await interaction.reply({
          content: '❌ เกิดข้อผิดพลาดในระบบแจ้งปัญหา',
          ephemeral: true
        }).catch(() => {});
      }
    }
  });

  logAction('✅ ลงทะเบียนระบบแจ้งปัญหาสำเร็จ');
}

// ลงทะเบียนคำสั่ง
function registerReportCommand() {
  return reportCommand.toJSON();
}

module.exports = {
  registerReportSystem,
  registerReportCommand,
  handleReportCommand,
  reportCommand
};