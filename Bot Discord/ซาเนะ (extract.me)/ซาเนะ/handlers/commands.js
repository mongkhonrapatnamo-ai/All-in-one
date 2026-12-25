const { SlashCommandBuilder, REST, Routes, EmbedBuilder, PermissionFlagsBits, ChannelType } = require('discord.js');
const { backupServer, restoreServer, isLockdownMode, setLockdownMode } = require('./backup');
const { addToWhitelist, removeFromWhitelist, getWhitelist, saveWhitelist } = require('../utils/whitelist');
const { setLogChannel, unsetLogChannel, getLogChannel, saveLogChannels, logAction } = require('../utils/logger');
const { getVoiceConnection, setVoiceConnection, deleteVoiceConnection, connectToVoiceChannel } = require('./voice');
const { verificationCommand } = require('./verification');
const THRESHOLDS = require('../config/thresholds');
const fs = require('fs').promises;
const path = require('path');

const commandCooldowns = new Map();

// ลงทะเบียนคำสั่ง
async function registerCommands(client) {
  try {
    const commands = [
      new SlashCommandBuilder()
        .setName('backup')
        .setDescription('สำรองข้อมูลเซิร์ฟเวอร์')
        .setDefaultMemberPermissions(PermissionFlagsBits.Administrator),
        
      new SlashCommandBuilder()
        .setName('restore')
        .setDescription('กู้คืนเซิร์ฟเวอร์จาก backup')
        .setDefaultMemberPermissions(PermissionFlagsBits.Administrator)
        .addIntegerOption(option =>
          option.setName('version')
            .setDescription('เลือกเวอร์ชัน backup')
            .setRequired(false)
            .addChoices(
              { name: 'Backup ล่าสุด (1)', value: 1 },
              { name: 'Backup รองลงมา (2)', value: 2 },
              { name: 'Backup เก่าสุด (3)', value: 3 }
            )),
            
      new SlashCommandBuilder()
        .setName('whitelist')
        .setDescription('จัดการรายชื่อที่ได้รับยกเว้น')
        .setDefaultMemberPermissions(PermissionFlagsBits.Administrator)
        .addStringOption(option =>
          option.setName('action')
            .setDescription('เลือกการกระทำ')
            .setRequired(true)
            .addChoices(
              { name: 'เพิ่ม', value: 'add' },
              { name: 'ลบ', value: 'remove' },
              { name: 'ดูรายชื่อ', value: 'view' }
            ))
        .addUserOption(option =>
          option.setName('user')
            .setDescription('ผู้ใช้ที่ต้องการเพิ่ม/ลบ')
            .setRequired(false)),
            
      new SlashCommandBuilder()
        .setName('lockdown')
        .setDescription('เปิด/ปิดโหมดล็อคดาวน์')
        .setDefaultMemberPermissions(PermissionFlagsBits.Administrator),
        
      new SlashCommandBuilder()
        .setName('status')
        .setDescription('ดูสถานะระบบป้องกัน')
        .setDefaultMemberPermissions(PermissionFlagsBits.Administrator),
        
      new SlashCommandBuilder()
        .setName('setlog')
        .setDescription('สร้างห้องแจ้งเตือนของซาเนะ')
        .setDefaultMemberPermissions(PermissionFlagsBits.Administrator),
            
      new SlashCommandBuilder()
        .setName('unsetlog')
        .setDescription('ยกเลิกการตั้งค่าห้อง log')
        .setDefaultMemberPermissions(PermissionFlagsBits.Administrator),
        
      new SlashCommandBuilder()
        .setName('voice')
        .setDescription('ให้ซาเนะเข้าช่องเสียงเพื่อแสดงสถานะออนไลน์')
        .setDefaultMemberPermissions(PermissionFlagsBits.Administrator)
        .addSubcommand(subcommand =>
          subcommand
            .setName('join')
            .setDescription('ให้ซาเนะเข้าช่องเสียง')
            .addChannelOption(option =>
              option.setName('channel')
                .setDescription('ช่องเสียงที่ต้องการให้เข้า')
                .addChannelTypes(ChannelType.GuildVoice)
                .setRequired(false)))
        .addSubcommand(subcommand =>
          subcommand
            .setName('leave')
            .setDescription('ให้ซาเนะออกจากช่องเสียง')),
      
      verificationCommand,
      
      new SlashCommandBuilder()
        .setName('broadcast')
        .setDescription('[Owner Only] ส่งข้อความแจ้งเตือนไปยังทุกเซิร์ฟเวอร์')
        .addStringOption(option =>
          option
            .setName('message')
            .setDescription('ข้อความที่ต้องการแจ้งเตือน')
            .setRequired(true)
        )
        .addStringOption(option =>
          option
            .setName('type')
            .setDescription('ประเภทของการแจ้งเตือน')
            .setRequired(true)
            .addChoices(
              { name: '📢 ประกาศทั่วไป', value: 'announce' },
              { name: '🔧 อัปเดต/ปรับปรุง', value: 'update' },
              { name: '⚠️ แจ้งเตือนสำคัญ', value: 'warning' },
              { name: '✨ ฟีเจอร์ใหม่', value: 'feature' },
              { name: '🛠️ ปิดปรับปรุง', value: 'maintenance' }
            ))
    ];

    const rest = new REST({ version: '10' }).setToken(process.env.DISCORD_BOT_TOKEN);

    await rest.put(
      Routes.applicationCommands(client.user.id),
      { body: commands.map(cmd => cmd.toJSON()) }
    );

    logAction(`✅ ลงทะเบียนคำสั่ง ${commands.length} คำสั่งสำเร็จ`);
  } catch (error) {
    logAction(`ไม่สามารถลงทะเบียนคำสั่ง: ${error}`);
  }
}

// ฟังก์ชันช่วยตอบกลับอย่างปลอดภัย
async function safeReply(interaction, options) {
  try {
    if (interaction.deferred) {
      return await interaction.editReply(options);
    } else if (!interaction.replied) {
      return await interaction.reply(options);
    } else {
      return await interaction.followUp(options);
    }
  } catch (error) {
    logAction(`ไม่สามารถตอบกลับ interaction: ${error.message}`);
    return null;
  }
}

// ฟังก์ชันสำหรับ defer interaction ทันที
async function deferIfNeeded(interaction) {
  try {
    if (!interaction.deferred && !interaction.replied) {
      await interaction.deferReply({ ephemeral: true });
    }
  } catch (error) {
    logAction(`ไม่สามารถ defer interaction: ${error.message}`);
  }
}

// จัดการคำสั่ง
async function handleCommand(interaction) {
  if (!interaction.isChatInputCommand()) return;

  const { commandName, guild, user } = interaction;
  if (!guild) return;

  // ตรวจสอบ Cooldown
  const cooldownKey = `${guild.id}_${user.id}_${commandName}`;
  const now = Date.now();

  if (commandCooldowns.has(cooldownKey)) {
    const expirationTime = commandCooldowns.get(cooldownKey) + THRESHOLDS.COMMAND_COOLDOWN;
    if (now < expirationTime) {
      const timeLeft = ((expirationTime - now) / 1000).toFixed(1);
      return safeReply(interaction, { 
        content: `กรุณารอ ${timeLeft} วินาทีก่อนใช้คำสั่งนี้อีกครั้ง`, 
        ephemeral: true
      });
    }
  }

  commandCooldowns.set(cooldownKey, now);
  setTimeout(() => commandCooldowns.delete(cooldownKey), THRESHOLDS.COMMAND_COOLDOWN);

  try {
    switch (commandName) {
      case 'backup': {
        // Defer ทันทีเพื่อป้องกัน timeout
        await deferIfNeeded(interaction);
        
        const { isServerUnderAttack } = require('./backup');
        
        if (isServerUnderAttack(guild)) {
          const embed = new EmbedBuilder()
            .setTitle('ตรวจพบความผิดปกติ')
            .setDescription('เซิร์ฟเวอร์นี้มีความผิดปกติ (ช่องซ้ำหรือมากเกินไป)')
            .setColor(0xFFA500)
            .addFields(
              { name: 'คำแนะนำ', value: 'เซิร์ฟนี้อาจโดนยิงแล้ว ไม่แนะนำให้สำรอง\nหากต้องการสำรองจริงๆ กรุณากดปุ่มด้านล่าง', inline: false }
            )
            .setFooter({ text: 'ShieldCore Protection System' })
            .setTimestamp();

          const { ButtonBuilder, ButtonStyle, ActionRowBuilder } = require('discord.js');
          
          const confirmButton = new ButtonBuilder()
            .setCustomId('backup_confirm')
            .setLabel('ยืนยันสำรอง')
            .setStyle(ButtonStyle.Success);
            
          const cancelButton = new ButtonBuilder()
            .setCustomId('backup_cancel')
            .setLabel('ยกเลิก')
            .setStyle(ButtonStyle.Danger);
            
          const row = new ActionRowBuilder().addComponents(confirmButton, cancelButton);
          
          const response = await safeReply(interaction, { 
            embeds: [embed], 
            components: [row],
            ephemeral: true,
            fetchReply: true 
          });
          
          if (!response) return;
          
          const collectorFilter = i => i.user.id === user.id;
          
          try {
            const confirmation = await response.awaitMessageComponent({ 
              filter: collectorFilter, 
              time: 60000 
            });
            
            if (confirmation.customId === 'backup_confirm') {
              await confirmation.update({ content: 'กำลังสำรองข้อมูล...', embeds: [], components: [] });
              const success = await backupServer(guild, true);
              
              if (success) {
                const successEmbed = new EmbedBuilder()
                  .setTitle('สำรองข้อมูลสำเร็จ')
                  .setDescription('สำรองข้อมูลเซิร์ฟเวอร์เรียบร้อยแล้ว')
                  .setColor(0x00FF00)
                  .addFields(
                    { name: 'ตำแหน่ง', value: 'Backup slot 1 (ล่าสุด)', inline: false },
                    { name: 'หมายเหตุ', value: 'ระบบจะเก็บ backup ล่าสุด 3 เวอร์ชัน', inline: false }
                  )
                  .setTimestamp();
                await confirmation.followUp({ embeds: [successEmbed], ephemeral: true });
              } else {
                await confirmation.followUp({ content: 'การสำรองข้อมูลล้มเหลว', ephemeral: true });
              }
            } else {
              await confirmation.update({ content: 'ยกเลิกการสำรองข้อมูล', embeds: [], components: [] });
            }
          } catch (e) {
            await safeReply(interaction, { content: 'หมดเวลา - ยกเลิกการสำรองข้อมูล', embeds: [], components: [], ephemeral: true });
          }
          
          return;
        }
        
        const success = await backupServer(guild);
        if (success) {
          const embed = new EmbedBuilder()
            .setTitle('สำรองข้อมูลสำเร็จ')
            .setDescription('สำรองข้อมูลเซิร์ฟเวอร์เรียบร้อยแล้ว')
            .setColor(0x00FF00)
            .addFields(
              { name: 'ตำแหน่ง', value: 'Backup slot 1 (ล่าสุด)', inline: false },
              { name: 'หมายเหตุ', value: 'ระบบจะเก็บ backup ล่าสุด 3 เวอร์ชัน', inline: false }
            )
            .setTimestamp();
          await safeReply(interaction, { embeds: [embed], ephemeral: true });
        } else {
          await safeReply(interaction, { content: 'การสำรองข้อมูลล้มเหลว', ephemeral: true });
        }
        break;
      }
      
      case 'broadcast': {
        const { handleBroadcast } = require('./ownerBroadcast');
        await handleBroadcast(interaction, interaction.client);
        break;
      }
      
      case 'voice': {
        await deferIfNeeded(interaction);
        const subcommand = interaction.options.getSubcommand();
        
        if (subcommand === 'join') {
          let voiceChannel = interaction.options.getChannel('channel');
          
          if (!voiceChannel) {
            const member = guild.members.cache.get(user.id);
            if (member?.voice.channel) {
              voiceChannel = member.voice.channel;
            } else {
              return safeReply(interaction, {
                content: 'กรุณาเข้าช่องเสียงก่อน หรือระบุช่องเสียงที่ต้องการให้ซาเนะเข้าค่ะ',
                ephemeral: true
              });
            }
          }
          
          try {
            const connection = connectToVoiceChannel(
              voiceChannel.id,
              guild.id,
              guild.voiceAdapterCreator
            );
            
            setVoiceConnection(guild.id, connection, voiceChannel.id);
            
            const embed = new EmbedBuilder()
              .setTitle('เข้าช่องเสียงแล้วค่ะ')
              .setDescription(`ซาเนะเข้าช่อง <#${voiceChannel.id}> แล้วค่ะ`)
              .setColor(0x00FF00)
              .addFields(
                { 
                  name: 'หมายเหตุ', 
                  value: 'ซาเนะจะอยู่ในช่องนี้เพื่อแสดงสถานะออนไลน์ค่ะ\nใช้ /voice leave เพื่อให้ซาเนะออกจากช่องค่ะ', 
                  inline: false 
                }
              )
              .setFooter({ text: 'ShieldCore Protection • ซาเนะ' })
              .setTimestamp();
              
            await safeReply(interaction, { embeds: [embed], ephemeral: true });
            logAction(`ซาเนะเข้าช่องเสียง #${voiceChannel.name} ใน ${guild.name}`);
            
          } catch (error) {
            logAction(`ไม่สามารถเข้าช่องเสียง: ${error.message}`);
            await safeReply(interaction, {
              content: 'ไม่สามารถเข้าช่องเสียงได้ค่ะ กรุณาตรวจสอบสิทธิ์ของซาเนะค่ะ',
              ephemeral: true
            });
          }
          
        } else if (subcommand === 'leave') {
          const voiceData = getVoiceConnection(guild.id);
          
          if (!voiceData) {
            return safeReply(interaction, {
              content: 'ซาเนะไม่ได้อยู่ในช่องเสียงค่ะ',
              ephemeral: true
            });
          }
          
          try {
            deleteVoiceConnection(guild.id);
            
            const embed = new EmbedBuilder()
              .setTitle('ออกจากช่องเสียงแล้วค่ะ')
              .setDescription('ซาเนะออกจากช่องเสียงแล้วค่ะ')
              .setColor(0xFF69B4)
              .setFooter({ text: 'ShieldCore Protection • ซาเนะ' })
              .setTimestamp();
              
            await safeReply(interaction, { embeds: [embed], ephemeral: true });
            logAction(`ซาเนะออกจากช่องเสียงใน ${guild.name}`);
            
          } catch (error) {
            logAction(`ไม่สามารถออกจากช่องเสียง: ${error.message}`);
            await safeReply(interaction, {
              content: 'เกิดข้อผิดพลาดค่ะ',
              ephemeral: true
            });
          }
        }
        break;
      }

      case 'restore': {
        await deferIfNeeded(interaction);
        const version = interaction.options.getInteger('version') || 1;
        
        const backupExists = await fs.access(path.join('backups', `${guild.id}_${version}.json`))
          .then(() => true)
          .catch(() => false);
        
        if (!backupExists) {
          return safeReply(interaction, {
            content: `ไม่พบ backup เวอร์ชัน ${version}`,
            ephemeral: true
          });
        }
        
        const embed = new EmbedBuilder()
          .setTitle('ยืนยันการกู้คืนเซิร์ฟเวอร์')
          .setDescription(`คุณกำลังจะกู้คืนเซิร์ฟเวอร์จาก **Backup เวอร์ชัน ${version}**`)
          .setColor(0xFF6B00)
          .addFields(
            { 
              name: 'คำเตือนสำคัญ', 
              value: '**การกู้คืนจะทำให้:**\n• ช่องทั้งหมดในเซิร์ฟถูกลบ\n• ยศทั้งหมดถูกสร้างใหม่\n• ข้อมูลปัจจุบันหายไป\n\n**การกระทำนี้ไม่สามารถย้อนกลับได้!**', 
              inline: false 
            },
            {
              name: 'ข้อแนะนำ',
              value: '• แนะนำให้ /backup เซิร์ฟปัจจุบันก่อน\n• ตรวจสอบให้แน่ใจว่าเลือก backup ที่ถูกต้อง\n• อ่านคำเตือนให้เข้าใจก่อนกดยืนยัน',
              inline: false
            }
          )
          .setFooter({ text: 'คุณมีเวลา 60 วินาทีในการตัดสินใจ' })
          .setTimestamp();

        const { ButtonBuilder, ButtonStyle, ActionRowBuilder } = require('discord.js');
        
        const confirmButton = new ButtonBuilder()
          .setCustomId('restore_confirm')
          .setLabel('ยืนยันกู้คืน')
          .setStyle(ButtonStyle.Danger);
          
        const cancelButton = new ButtonBuilder()
          .setCustomId('restore_cancel')
          .setLabel('ยกเลิก')
          .setStyle(ButtonStyle.Secondary);
          
        const row = new ActionRowBuilder().addComponents(confirmButton, cancelButton);
        
        const response = await safeReply(interaction, { 
          embeds: [embed], 
          components: [row],
          ephemeral: true,
          fetchReply: true 
        });
        
        if (!response) return;
        
        const collectorFilter = i => i.user.id === user.id;
        
        try {
          const confirmation = await response.awaitMessageComponent({ 
            filter: collectorFilter, 
            time: 60000 
          });
          
          if (confirmation.customId === 'restore_confirm') {
            await confirmation.update({ 
              content: 'กำลังกู้คืนเซิร์ฟเวอร์... (กรุณารอสักครู่)', 
              embeds: [], 
              components: [] 
            });
            
            const success = await restoreServer(guild, version);
            
            if (success) {
              const successEmbed = new EmbedBuilder()
                .setTitle('กู้คืนเซิร์ฟเวอร์สำเร็จ')
                .setDescription(`กู้คืนเซิร์ฟเวอร์จาก backup เวอร์ชัน ${version} เรียบร้อยแล้ว`)
                .setColor(0x00FF00)
                .addFields(
                  { name: 'สถานะ', value: 'เซิร์ฟเวอร์ถูกกู้คืนเรียบร้อยแล้วค่ะ', inline: false },
                  { name: 'หมายเหตุ', value: 'กรุณาตรวจสอบช่องและสิทธิ์ต่างๆ ว่าถูกต้อง', inline: false }
                )
                .setTimestamp();
              await confirmation.followUp({ embeds: [successEmbed], ephemeral: true });
            } else {
              await confirmation.followUp({ content: 'การกู้คืนล้มเหลว กรุณาตรวจสอบ log', ephemeral: true });
            }
          } else {
            await confirmation.update({ 
              content: 'ยกเลิกการกู้คืนเซิร์ฟเวอร์', 
              embeds: [], 
              components: [] 
            });
          }
        } catch (e) {
          await safeReply(interaction, { 
            content: 'หมดเวลา - ยกเลิกการกู้คืนเซิร์ฟเวอร์', 
            embeds: [], 
            components: [],
            ephemeral: true
          });
        }
        break;
      }

      case 'whitelist': {
        await deferIfNeeded(interaction);
        const action = interaction.options.getString('action', true);
        const targetUser = interaction.options.getUser('user');

        if (action === 'view') {
          const guildWhitelist = getWhitelist(guild.id);
          const members = await Promise.all(
            Array.from(guildWhitelist).map(async (uid) => {
              try {
                const member = await guild.members.fetch(uid);
                return `• ${member.user.tag} (${uid})`;
              } catch {
                return null;
              }
            })
          );

          const memberList = members.filter(Boolean).join('\n');
          const embed = new EmbedBuilder()
            .setTitle('รายชื่อที่ได้รับยกเว้น')
            .setDescription(memberList || 'ไม่มีผู้ใช้ในรายชื่อ')
            .setColor(0x0099FF)
            .setFooter({ text: `จำนวนทั้งหมด: ${guildWhitelist.size} คน` });
          await safeReply(interaction, { embeds: [embed], ephemeral: true });
        } else if (action === 'add' && targetUser) {
          addToWhitelist(guild.id, targetUser.id);
          await saveWhitelist();
          await safeReply(interaction, { content: `เพิ่ม ${targetUser.tag} เข้ารายชื่อยกเว้นแล้ว`, ephemeral: true });
        } else if (action === 'remove' && targetUser) {
          if (targetUser.id === guild.ownerId) {
            return safeReply(interaction, { content: 'ไม่สามารถลบเจ้าของเซิร์ฟเวอร์', ephemeral: true });
          }
          removeFromWhitelist(guild.id, targetUser.id);
          await saveWhitelist();
          await safeReply(interaction, { content: `ลบ ${targetUser.tag} ออกจากรายชื่อยกเว้นแล้ว`, ephemeral: true });
        } else {
          await safeReply(interaction, { content: 'กรุณาระบุผู้ใช้', ephemeral: true });
        }
        break;
      }

      case 'lockdown': {
        await deferIfNeeded(interaction);
        const currentStatus = isLockdownMode(guild.id);
        setLockdownMode(guild.id, !currentStatus);
        const status = isLockdownMode(guild.id) ? 'เปิดใช้งาน' : 'ปิดใช้งาน';
        
        const embed = new EmbedBuilder()
          .setTitle('โหมดล็อคดาวน์')
          .setDescription(`สถานะ: ${status}`)
          .setColor(isLockdownMode(guild.id) ? 0xFF0000 : 0x00FF00)
          .setTimestamp();
          
        await safeReply(interaction, { embeds: [embed], ephemeral: true });
        break;
      }

      case 'status': {
        await deferIfNeeded(interaction);
        const backup1 = await fs.access(path.join('backups', `${guild.id}_1.json`)).then(() => true).catch(() => false);
        const backup2 = await fs.access(path.join('backups', `${guild.id}_2.json`)).then(() => true).catch(() => false);
        const backup3 = await fs.access(path.join('backups', `${guild.id}_3.json`)).then(() => true).catch(() => false);
        
        const wlCount = getWhitelist(guild.id).size;
        const lockdown = isLockdownMode(guild.id) ? 'เปิด' : 'ปิด';
        const logCh = getLogChannel(guild.id);
        const logStatus = logCh ? `<#${logCh}>` : 'ไม่ได้ตั้งค่า';
        const backupStatus = `${backup1 ? '✓' : '✗'} Backup 1\n${backup2 ? '✓' : '✗'} Backup 2\n${backup3 ? '✓' : '✗'} Backup 3`;

        const embed = new EmbedBuilder()
          .setTitle('ShieldCore - สถานะระบบ')
          .setColor(0x0099FF)
          .addFields(
            { name: 'เซิร์ฟเวอร์', value: guild.name, inline: false },
            { name: 'Backup', value: backupStatus, inline: true },
            { name: 'Whitelist', value: `${wlCount} คน`, inline: true },
            { name: 'Lockdown', value: lockdown, inline: true },
            { name: 'Log', value: logStatus, inline: false },
            { name: 'สถิติ', value: `ช่อง: ${guild.channels.cache.size}\nสมาชิก: ${guild.memberCount}`, inline: false }
          )
          .setTimestamp();

        await safeReply(interaction, { embeds: [embed], ephemeral: true });
        break;
      }

      case 'setlog': {
        await deferIfNeeded(interaction);
        const { createLogChannel } = require('../utils/logger');
        
        const logChannel = await createLogChannel(guild);
        
        if (logChannel) {
          const embed = new EmbedBuilder()
            .setTitle('ตั้งค่าห้องแจ้งเตือนสำเร็จค่ะ')
            .setDescription(`ซาเนะได้สร้างห้อง <#${logChannel.id}> สำหรับแจ้งเตือนแล้วค่ะ`)
            .setColor(0xFF69B4)
            .addFields(
              {
                name: 'การแจ้งเตือนที่จะได้รับ',
                value: '• ตรวจพบการโจมตีเซิร์ฟเวอร์\n• ผู้ใช้ถูกแบนจากระบบ\n• บัญชีใหม่เข้าเซิร์ฟเวอร์\n• การเชิญบอทใหม่\n• และอื่นๆ อีกมากมายค่ะ',
                inline: false
              },
              {
                name: 'หมายเหตุ',
                value: 'ถ้าไม่ต้องการแจ้งเตือนแล้ว สามารถลบห้องนี้ได้เลยค่ะ\nหรือใช้คำสั่ง /unsetlog ก็ได้ค่ะ',
                inline: false
              }
            )
            .setFooter({ text: 'ShieldCore Protection System • ซาเนะ' })
            .setTimestamp();

          await safeReply(interaction, { embeds: [embed], ephemeral: true });
          logAction(`ตั้งค่าห้อง log สำหรับ ${guild.name}: #${logChannel.name}`);
        } else {
          await safeReply(interaction, { content: 'ไม่สามารถสร้างห้องแจ้งเตือนได้ค่ะ กรุณาตรวจสอบสิทธิ์ของซาเนะค่ะ', ephemeral: true });
        }
        break;
      }

      case 'unsetlog': {
        await deferIfNeeded(interaction);
        if (getLogChannel(guild.id)) {
          unsetLogChannel(guild.id);
          await saveLogChannels();
          await safeReply(interaction, { content: 'ยกเลิกการตั้งค่าห้อง Log แล้ว', ephemeral: true });
        } else {
          await safeReply(interaction, { content: 'ยังไม่ได้ตั้งค่าห้อง Log', ephemeral: true });
        }
        break;
      }
    }
  } catch (error) {
    logAction(`ข้อผิดพลาด: ${error.message}`);
    await safeReply(interaction, { content: 'เกิดข้อผิดพลาด', ephemeral: true });
  }
}

module.exports = {
  registerCommands,
  handleCommand
};