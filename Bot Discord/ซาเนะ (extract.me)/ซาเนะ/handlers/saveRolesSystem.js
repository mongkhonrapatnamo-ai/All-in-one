const {
  EmbedBuilder,
  ActionRowBuilder,
  ButtonBuilder,
  ButtonStyle,
  PermissionFlagsBits,
  SlashCommandBuilder,
  ChannelType
} = require('discord.js');
const fs = require('fs');
const path = require('path');

// สร้างโฟลเดอร์เก็บข้อมูล
const DATA_DIR = path.join(__dirname, '../data/saveroles');
const REVIEW_DIR = path.join(__dirname, '../data/reviews');

if (!fs.existsSync(DATA_DIR)) {
  fs.mkdirSync(DATA_DIR, { recursive: true });
}
if (!fs.existsSync(REVIEW_DIR)) {
  fs.mkdirSync(REVIEW_DIR, { recursive: true });
}

// Cooldown Map
const cooldowns = new Map();

// ฟังก์ชันบันทึกยศ
async function saveUserRoles(guildId, userId, roles) {
  const filePath = path.join(DATA_DIR, `${guildId}_${userId}.json`);
  const data = {
    guildId,
    userId,
    roles,
    savedAt: new Date().toISOString()
  };
  
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf-8');
  return data;
}

// ฟังก์ชันโหลดยศ
function loadUserRoles(guildId, userId) {
  const filePath = path.join(DATA_DIR, `${guildId}_${userId}.json`);
  
  if (!fs.existsSync(filePath)) {
    return null;
  }
  
  try {
    const data = fs.readFileSync(filePath, 'utf-8');
    return JSON.parse(data);
  } catch (error) {
    console.error(`Error loading roles: ${error.message}`);
    return null;
  }
}

// ฟังก์ชันบันทึกรีวิว
function saveReview(guildId, userId) {
  const filePath = path.join(REVIEW_DIR, `${guildId}_${userId}.json`);
  
  if (fs.existsSync(filePath)) {
    return false; // รีวิวแล้ว
  }
  
  const data = {
    guildId,
    userId,
    reviewedAt: new Date().toISOString()
  };
  
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf-8');
  return true;
}

// ตรวจสอบ Cooldown
function checkCooldown(userId) {
  if (!cooldowns.has(userId)) {
    cooldowns.set(userId, Date.now());
    return null;
  }
  
  const lastUsed = cooldowns.get(userId);
  const cooldownTime = 6000; // 6 วินาที
  const timePassed = Date.now() - lastUsed;
  
  if (timePassed < cooldownTime) {
    return (cooldownTime - timePassed) / 1000; // คืนค่าเวลาที่เหลือ (วินาที)
  }
  
  cooldowns.set(userId, Date.now());
  return null;
}

// สร้าง Buttons
function createSaveRolesButtons() {
  return new ActionRowBuilder()
    .addComponents(
      new ButtonBuilder()
        .setCustomId('saveroles_save')
        .setLabel('เซฟยศ')
        .setEmoji('✅')
        .setStyle(ButtonStyle.Primary),
      new ButtonBuilder()
        .setCustomId('saveroles_restore')
        .setLabel('รับยศคืน')
        .setEmoji('🔄')
        .setStyle(ButtonStyle.Success),
      new ButtonBuilder()
        .setCustomId('saveroles_info')
        .setLabel('ดูข้อมูลผู้ใช้')
        .setEmoji('👤')
        .setStyle(ButtonStyle.Secondary),
      new ButtonBuilder()
        .setCustomId('saveroles_review')
        .setLabel('รีวิว')
        .setEmoji('⭐')
        .setStyle(ButtonStyle.Danger)
    );
}

// Slash Command
const saveRolesCommand = new SlashCommandBuilder()
  .setName('setupsaveroles')
  .setDescription('🔧 ตั้งค่าระบบเซฟยศ (Admin Only)')
  .addChannelOption(option =>
    option
      .setName('channel')
      .setDescription('เลือกห้องที่จะส่งข้อความ')
      .addChannelTypes(ChannelType.GuildText)
      .setRequired(true)
  )
  .addChannelOption(option =>
    option
      .setName('log_channel')
      .setDescription('เลือกห้องสำหรับ Log การเซฟยศ')
      .addChannelTypes(ChannelType.GuildText)
      .setRequired(false)
  )
  .addChannelOption(option =>
    option
      .setName('review_log')
      .setDescription('เลือกห้องสำหรับ Log รีวิว')
      .addChannelTypes(ChannelType.GuildText)
      .setRequired(false)
  )
  .setDefaultMemberPermissions(PermissionFlagsBits.Administrator);

// จัดการ Slash Command
async function handleSetupCommand(interaction) {
  try {
    // Defer ทันที
    await interaction.deferReply({ ephemeral: true });
    
    const channel = interaction.options.getChannel('channel');
    const logChannel = interaction.options.getChannel('log_channel');
    const reviewLog = interaction.options.getChannel('review_log');
    
    // บันทึกการตั้งค่า Log Channels
    const configPath = path.join(__dirname, '../data/saveroles_config.json');
    let config = {};
    
    if (fs.existsSync(configPath)) {
      config = JSON.parse(fs.readFileSync(configPath, 'utf-8'));
    }
    
    config[interaction.guild.id] = {
      logChannel: logChannel?.id || null,
      reviewLog: reviewLog?.id || null
    };
    
    fs.writeFileSync(configPath, JSON.stringify(config, null, 2), 'utf-8');
    
    // สร้าง Embed
    const embed = new EmbedBuilder()
      .setTitle('💾 บอทเซฟยศอัตโนมัติ กันหลุดดิส')
      .setColor(0xff2c2c)
      .setAuthor({ 
        name: 'SaveRoles System', 
        iconURL: interaction.client.user.displayAvatarURL() 
      })
      .addFields(
        { 
          name: '`🟢` คนยังไม่เคยเซฟ `🟢`', 
          value: '```diff\n+ ให้กดปุ่ม (เซฟยศ) เพื่อทำการเก็บข้อมูล\n```', 
          inline: true 
        },
        { 
          name: '`🟢` คนมาเอายศคืน `🟢`', 
          value: '```diff\n+ ให้กดปุ่ม (รับยศคืน) เพื่อรับยศคืน\n+ ในกรณีดิสบิน เผลอออกดิส\n+ หรือดิสหลุด หรืออยากออกเข้าใหม่\n```', 
          inline: true 
        },
        { 
          name: '`❗` ข้อความจากแอดมิน `❗`', 
          value: '```diff\n- ❗ : บอทมีปัญหาโปรดแจ้งแอดมินโดยทันที\n```', 
          inline: false 
        }
      )
      .setImage('https://media.discordapp.net/attachments/1168490971990851645/1168892040562610278/standard.gif')
      .setFooter({ text: `เซิร์ฟเวอร์: ${interaction.guild.name}` })
      .setTimestamp();
    
    // ส่งข้อความไปที่ห้องที่เลือก
    await channel.send({
      embeds: [embed],
      components: [createSaveRolesButtons()]
    });
    
    // ตอบกลับผู้ใช้
    let responseMsg = `✅ ได้สร้างคำสั่งในห้อง ${channel} เรียบร้อยแล้ว`;
    if (logChannel) responseMsg += `\n📝 Log การเซฟยศ: ${logChannel}`;
    if (reviewLog) responseMsg += `\n⭐ Log รีวิว: ${reviewLog}`;
    
    await interaction.editReply({ content: responseMsg });
    
  } catch (error) {
    console.error('Error in setupsaveroles:', error);
    
    if (interaction.deferred) {
      await interaction.editReply({ 
        content: '❌ เกิดข้อผิดพลาดในการตั้งค่า' 
      }).catch(() => {});
    } else {
      await interaction.reply({ 
        content: '❌ เกิดข้อผิดพลาดในการตั้งค่า', 
        ephemeral: true 
      }).catch(() => {});
    }
  }
}

// จัดการ Button Interactions
async function handleButtonInteraction(interaction) {
  try {
    const { customId, user, guild, member } = interaction;
    
    // Defer ทันที (สำคัญมาก!)
    await interaction.deferReply({ ephemeral: true });
    
    // โหลด config
    const configPath = path.join(__dirname, '../data/saveroles_config.json');
    let config = {};
    if (fs.existsSync(configPath)) {
      config = JSON.parse(fs.readFileSync(configPath, 'utf-8'));
    }
    const guildConfig = config[guild.id] || {};
    
    switch (customId) {
      case 'saveroles_save': {
        // ตรวจสอบ Cooldown
        const cooldownLeft = checkCooldown(user.id);
        if (cooldownLeft !== null) {
          return await interaction.editReply({
            content: `> 📊 ท่านสามารถกดได้อีกรอบใน ${cooldownLeft.toFixed(1)} วินาที !!`
          });
        }
        
        // ดึงยศของผู้ใช้
        const roles = member.roles.cache
          .filter(role => role.name !== '@everyone')
          .map(role => ({ id: role.id, name: role.name }));
        
        // บันทึกยศ
        await saveUserRoles(guild.id, user.id, roles);
        
        // สร้าง Embed ตอบกลับ
        const embed = new EmbedBuilder()
          .setTitle('บันทึกยศที่เซฟ')
          .setColor(0xdddddd)
          .setThumbnail(user.displayAvatarURL({ dynamic: true }))
          .setAuthor({ 
            name: 'SaveRoles System', 
            iconURL: interaction.client.user.displayAvatarURL() 
          })
          .addFields({
            name: 'ยศที่เซฟเสร็จสิ้น',
            value: roles.length > 0 
              ? '```\n' + roles.map(r => r.name).slice(0, 20).join('\n') + (roles.length > 20 ? '\n...' : '') + '\n```'
              : '```\nไม่มียศ\n```',
            inline: false
          })
          .setTimestamp();
        
        await interaction.editReply({ embeds: [embed] });
        
        // ส่ง Log (ถ้ามี)
        if (guildConfig.logChannel) {
          const logChannel = guild.channels.cache.get(guildConfig.logChannel);
          if (logChannel) {
            const logEmbed = new EmbedBuilder()
              .setTitle('บันทึกเรียบร้อย 📝')
              .setColor(0xdddddd)
              .setAuthor({ 
                name: 'SaveRoles System', 
                iconURL: interaction.client.user.displayAvatarURL() 
              })
              .addFields(
                {
                  name: 'ยศที่เซฟ',
                  value: roles.length > 0 
                    ? '```\n' + roles.map(r => r.name).slice(0, 15).join('\n') + (roles.length > 15 ? '\n...' : '') + '\n```'
                    : '```\nไม่มียศ\n```',
                  inline: false
                },
                {
                  name: 'วันที่เซฟ',
                  value: `<t:${Math.floor(Date.now() / 1000)}:F>`,
                  inline: false
                }
              )
              .setFooter({ text: `📝 ${user.tag} ได้ทำการบันทึกยศเรียบร้อยแล้ว` })
              .setTimestamp();
            
            await logChannel.send({ embeds: [logEmbed] }).catch(() => {});
          }
        }
        break;
      }
      
      case 'saveroles_restore': {
        // โหลดยศที่บันทึกไว้
        const savedData = loadUserRoles(guild.id, user.id);
        
        if (!savedData) {
          return await interaction.editReply({
            content: '```diff\n- ขออภัยไม่มีข้อมูลของคุณ\n```'
          });
        }
        
        // คืนยศ
        let restoredCount = 0;
        const failedRoles = [];
        
        for (const roleData of savedData.roles) {
          const role = guild.roles.cache.get(roleData.id);
          if (role) {
            try {
              await member.roles.add(role);
              restoredCount++;
            } catch (error) {
              console.error(`Cannot add role ${roleData.name}:`, error.message);
              failedRoles.push(roleData.name);
            }
          } else {
            failedRoles.push(roleData.name);
          }
        }
        
        if (restoredCount > 0) {
          let msg = '```diff\n+ คืนยศให้คุณเรียบร้อยแล้ว\n```';
          if (failedRoles.length > 0) {
            msg += `\n⚠️ ยศที่คืนไม่ได้ (${failedRoles.length}): อาจถูกลบหรือบอทไม่มีสิทธิ์`;
          }
          await interaction.editReply({ content: msg });
        } else {
          await interaction.editReply({
            content: '```diff\n- ไม่พบยศที่ต้องการคืน หรือบอทไม่มีสิทธิ์\n```'
          });
        }
        break;
      }
      
      case 'saveroles_info': {
        const createdDays = Math.floor((Date.now() - user.createdTimestamp) / (1000 * 60 * 60 * 24));
        
        const infoEmbed = new EmbedBuilder()
          .setTitle(`ข้อมูลของ ${user.displayName}`)
          .setColor(0x5865F2)
          .setThumbnail(user.displayAvatarURL({ dynamic: true }))
          .addFields(
            { name: 'ID Discord', value: user.id, inline: false },
            { name: 'วันที่สร้างบัญชี', value: `${createdDays} วันที่ผ่านมา`, inline: false }
          )
          .setTimestamp();
        
        if (member.roles.cache.size > 1) {
          const roles = member.roles.cache
            .filter(role => role.name !== '@everyone')
            .map(role => role.toString())
            .slice(0, 20)
            .join(', ');
          infoEmbed.addFields({ 
            name: 'บทบาท', 
            value: roles || 'ไม่มี', 
            inline: false 
          });
        }
        
        if (member.premiumSince) {
          infoEmbed.addFields({ 
            name: 'Nitro Boost', 
            value: `เป็น Nitro Boost ตั้งแต่: <t:${Math.floor(member.premiumSinceTimestamp / 1000)}:D>`, 
            inline: false 
          });
        }
        
        await interaction.editReply({ embeds: [infoEmbed] });
        break;
      }
      
      case 'saveroles_review': {
        const isNew = saveReview(guild.id, user.id);
        
        if (isNew) {
          await interaction.editReply({
            content: '⭐ ขอบคุณสำหรับการรีวิว!'
          });
          
          // ส่ง Log (ถ้ามี)
          if (guildConfig.reviewLog) {
            const logChannel = guild.channels.cache.get(guildConfig.reviewLog);
            if (logChannel) {
              const logEmbed = new EmbedBuilder()
                .setTitle('**Review Logged**')
                .setDescription(`>>> 🙏 ขอบคุณเครดิตจากคุณ ${user} ที่รีวิว`)
                .setColor(0x7289da)
                .setFooter({ text: `ใช้งานเมื่อ ${new Date().toLocaleString('th-TH')}` })
                .setTimestamp();
              
              await logChannel.send({ embeds: [logEmbed] }).catch(() => {});
            }
          }
        } else {
          await interaction.editReply({
            content: '⭐ คุณรีวิวไปแล้วครับ!'
          });
        }
        break;
      }
    }
    
  } catch (error) {
    console.error('Error in button interaction:', error);
    
    if (interaction.deferred) {
      await interaction.editReply({
        content: '❌ เกิดข้อผิดพลาด กรุณาลองใหม่อีกครั้ง'
      }).catch(() => {});
    } else if (!interaction.replied) {
      await interaction.reply({
        content: '❌ เกิดข้อผิดพลาด',
        ephemeral: true
      }).catch(() => {});
    }
  }
}

// ลงทะเบียนระบบ
function registerSaveRolesSystem(client) {
  // ฟัง Button Interactions
  client.on('interactionCreate', async (interaction) => {
    if (!interaction.isButton()) return;
    
    if (interaction.customId.startsWith('saveroles_')) {
      await handleButtonInteraction(interaction);
    }
  });
  
  // ฟัง Slash Commands
  client.on('interactionCreate', async (interaction) => {
    if (!interaction.isChatInputCommand()) return;
    
    if (interaction.commandName === 'setupsaveroles') {
      await handleSetupCommand(interaction);
    }
  });
  
  console.log('\x1b[32m✅ ลงทะเบียนระบบ Save Roles สำเร็จ\x1b[0m');
}

// Export Commands
function registerSaveRolesCommands() {
  return [saveRolesCommand.toJSON()];
}

module.exports = {
  registerSaveRolesSystem,
  registerSaveRolesCommands,
  handleSetupCommand,
  handleButtonInteraction
};