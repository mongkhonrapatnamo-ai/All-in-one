// handlers/loggingCommands.js
const { SlashCommandBuilder, PermissionFlagsBits, EmbedBuilder, ChannelType } = require('discord.js');
const { setLogChannel, removeLogChannel, getLogChannel, saveLogSettings } = require('./advancedLogging');

// สร้างคำสั่ง
function registerLoggingCommands() {
  return [
    new SlashCommandBuilder()
      .setName('logging')
      .setDescription('จัดการระบบบันทึกการกระทำ (Logging)')
      .setDefaultMemberPermissions(PermissionFlagsBits.Administrator)
      .addSubcommand(subcommand =>
        subcommand
          .setName('setup')
          .setDescription('ตั้งค่าช่องสำหรับบันทึกการกระทำ')
          .addChannelOption(option =>
            option
              .setName('channel')
              .setDescription('ช่องที่ต้องการให้แสดง log')
              .addChannelTypes(ChannelType.GuildText)
              .setRequired(true)
          )
      )
      .addSubcommand(subcommand =>
        subcommand
          .setName('disable')
          .setDescription('ปิดระบบบันทึกการกระทำ')
      )
      .addSubcommand(subcommand =>
        subcommand
          .setName('status')
          .setDescription('ดูสถานะระบบบันทึกการกระทำ')
      )
      .toJSON()
  ];
}

// จัดการคำสั่ง
async function handleLoggingCommand(interaction) {
  try {
    // ✅ defer ทันทีเพื่อป้องกัน timeout
    if (!interaction.replied && !interaction.deferred) {
      await interaction.deferReply({ ephemeral: true });
    }
    
    const subcommand = interaction.options.getSubcommand();
    const { guild } = interaction;
    
    if (subcommand === 'setup') {
      const channel = interaction.options.getChannel('channel');
      
      // ตรวจสอบสิทธิ์
      const botPermissions = channel.permissionsFor(guild.members.me);
      if (!botPermissions.has(['ViewChannel', 'SendMessages', 'EmbedLinks'])) {
        return interaction.editReply({
          content: '❌ บอทไม่มีสิทธิ์ในช่องนี้ กรุณาเพิ่มสิทธิ์: `ดูช่อง`, `ส่งข้อความ`, `ฝัง Links`'
        });
      }
      
      // บันทึกการตั้งค่า
      setLogChannel(guild.id, channel.id);
      await saveLogSettings();
      
      // ส่งข้อความยืนยัน
      const embed = new EmbedBuilder()
        .setTitle('✅ ตั้งค่า Logging สำเร็จ')
        .setDescription(`ระบบจะบันทึกการกระทำทั้งหมดที่ <#${channel.id}>`)
        .setColor(0x00FF00)
        .addFields(
          {
            name: '📋 สิ่งที่จะบันทึก',
            value: '• 🗑️ ข้อความถูกลบ\n' +
                   '• ✏️ ข้อความถูกแก้ไข\n' +
                   '• 🔨 สมาชิกถูกแบน/ปลดแบน\n' +
                   '• 👢 สมาชิกถูกเตะ\n' +
                   '• 🔇 สมาชิกถูก Timeout\n' +
                   '• 📛 การเปลี่ยนแปลงยศ\n' +
                   '• 📢 ช่องถูกสร้าง/ลบ',
            inline: false
          },
          {
            name: '💡 หมายเหตุ',
            value: 'บอทต้องมีสิทธิ์ `View Audit Log` เพื่อดูผู้ดำเนินการ',
            inline: false
          }
        )
        .setFooter({ text: 'ShieldCore Advanced Logging' })
        .setTimestamp();
      
      await interaction.editReply({ embeds: [embed] });
      
      // ส่งข้อความทดสอบไปที่ log channel
      const testEmbed = new EmbedBuilder()
        .setTitle('🎉 ระบบ Logging เริ่มทำงานแล้ว')
        .setDescription('ช่องนี้จะแสดงการกระทำทั้งหมดที่เกิดขึ้นในเซิร์ฟเวอร์')
        .setColor(0x00FF00)
        .setTimestamp();
      
      await channel.send({ embeds: [testEmbed] });
      
    } else if (subcommand === 'disable') {
      const currentChannel = getLogChannel(guild.id);
      
      if (!currentChannel) {
        return interaction.editReply({
          content: '❌ ยังไม่ได้ตั้งค่าระบบ Logging'
        });
      }
      
      removeLogChannel(guild.id);
      await saveLogSettings();
      
      const embed = new EmbedBuilder()
        .setTitle('✅ ปิดระบบ Logging แล้ว')
        .setDescription('ระบบจะไม่บันทึกการกระทำอีกต่อไป')
        .setColor(0xFF0000)
        .setTimestamp();
      
      await interaction.editReply({ embeds: [embed] });
      
    } else if (subcommand === 'status') {
      const currentChannel = getLogChannel(guild.id);
      
      if (!currentChannel) {
        const embed = new EmbedBuilder()
          .setTitle('📊 สถานะระบบ Logging')
          .setDescription('❌ ยังไม่ได้เปิดใช้งาน')
          .setColor(0xFF0000)
          .addFields({
            name: '💡 วิธีเปิดใช้งาน',
            value: 'ใช้คำสั่ง `/logging setup` เพื่อตั้งค่า',
            inline: false
          })
          .setTimestamp();
        
        return interaction.editReply({ embeds: [embed] });
      }
      
      const channel = guild.channels.cache.get(currentChannel);
      
      const embed = new EmbedBuilder()
        .setTitle('📊 สถานะระบบ Logging')
        .setColor(0x00FF00)
        .addFields(
          {
            name: '✅ สถานะ',
            value: 'เปิดใช้งาน',
            inline: true
          },
          {
            name: '📁 ช่อง Log',
            value: channel ? `<#${channel.id}>` : '❌ ไม่พบช่อง (อาจถูกลบ)',
            inline: true
          },
          {
            name: '📋 ฟีเจอร์',
            value: '✅ บันทึกข้อความลบ\n' +
                   '✅ บันทึกข้อความแก้ไข\n' +
                   '✅ บันทึกการแบน/เตะ\n' +
                   '✅ บันทึก Timeout\n' +
                   '✅ บันทึกการเปลี่ยนยศ\n' +
                   '✅ บันทึกช่องสร้าง/ลบ',
            inline: false
          }
        )
        .setFooter({ text: 'ShieldCore Advanced Logging' })
        .setTimestamp();
      
      await interaction.editReply({ embeds: [embed] });
    }
    
  } catch (error) {
    console.error('❌ Logging Command Error:', error);
    
    const errorMsg = {
      content: '❌ เกิดข้อผิดพลาดในการดำเนินการ กรุณาลองใหม่อีกครั้ง'
    };
    
    // ส่ง error message อย่างปลอดภัย
    try {
      if (interaction.replied || interaction.deferred) {
        await interaction.editReply(errorMsg);
      } else {
        await interaction.reply({ ...errorMsg, ephemeral: true });
      }
    } catch (replyError) {
      console.error('❌ Cannot send error message:', replyError);
    }
  }
}

module.exports = {
  registerLoggingCommands,
  handleLoggingCommand
};