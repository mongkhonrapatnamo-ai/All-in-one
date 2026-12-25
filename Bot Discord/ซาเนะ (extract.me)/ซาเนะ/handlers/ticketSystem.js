// handlers/ticketSystem.js
const { EmbedBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle, SlashCommandBuilder, ChannelType, PermissionFlagsBits, StringSelectMenuBuilder, ModalBuilder, TextInputBuilder, TextInputStyle } = require('discord.js');
const fs = require('fs');
const path = require('path');

const dataDir = './data/tickets';

if (!fs.existsSync(dataDir)) {
    fs.mkdirSync(dataDir, { recursive: true });
}

// ============= Data Functions =============
function getTicketConfig(guildId) {
    const configPath = path.join(dataDir, `config_${guildId}.json`);
    if (!fs.existsSync(configPath)) {
        return null;
    }
    try {
        const data = fs.readFileSync(configPath, 'utf8');
        return JSON.parse(data);
    } catch (error) {
        console.error(`[TICKET] ❌ Error reading config for ${guildId}:`, error);
        return null;
    }
}

function saveTicketConfig(guildId, config) {
    const configPath = path.join(dataDir, `config_${guildId}.json`);
    try {
        fs.writeFileSync(configPath, JSON.stringify(config, null, 2));
        return true;
    } catch (error) {
        console.error(`[TICKET] ❌ Error saving config for ${guildId}:`, error);
        return false;
    }
}

// ============= UI Functions =============
function createTicketEmbed(config) {
    return new EmbedBuilder()
        .setTitle('🎫 ระบบ Ticket Support')
        .setDescription(
            config?.description || 
            '**ยินดีต้อนรับสู่ระบบ Ticket**\n\n' +
            'หากต้องการความช่วยเหลือหรือติดต่อทีมงาน\n' +
            'กรุณากดปุ่มด้านล่างเพื่อสร้าง Ticket\n\n' +
            '🕒 ทีมงานจะตอบกลับโดยเร็วที่สุด'
        )
        .setColor(0x2f3136)
        .setThumbnail(config?.thumbnail || null)
        .setImage('https://cdn.discordapp.com/attachments/1080484328481497190/1455654705761095741/file_0000000013a87206a88a7a524ac7a206.png?ex=69558396&is=69543216&hm=e9e1e07b73e6e2d2e5bd53d99c95d4cc0033e4a93d8aec2b5768fb1e5af3c17d&');
}

function createTicketButtons() {
    return new ActionRowBuilder()
        .addComponents(
            new ButtonBuilder()
                .setCustomId('create_ticket')
                .setLabel('เปิด Ticket')
                .setStyle(ButtonStyle.Success)
                .setEmoji('🎫')
        );
}

function createCloseTicketButton() {
    return new ActionRowBuilder()
        .addComponents(
            new ButtonBuilder()
                .setCustomId('close_ticket')
                .setLabel('ปิด Ticket')
                .setStyle(ButtonStyle.Danger)
                .setEmoji('🔒')
        );
}

function createTicketChannelEmbed(user, config) {
    const supportMention = config?.supportRoleId ? `<@&${config.supportRoleId}>` : '@Staff';
    
    return new EmbedBuilder()
        .setTitle('🎫 Ticket Support')
        .setDescription(
            `${supportMention}\n\n` +
            '**รอทีมงานมาตอบนะครับ**\n' +
            'ถ้าเกิน **24 ชั่วโมง** แล้วสามารถ\n' +
            'แท็กเรียกทีมงานได้เลยครับ 🙇🏻'
        )
        .setColor(0x2f3136)
        .setThumbnail(user.displayAvatarURL({ dynamic: true }))
        .setTimestamp();
}

// ============= Command Handlers =============
function registerTicketCommands() {
    const commands = [
        new SlashCommandBuilder()
            .setName('ticket_setup')
            .setDescription('🎫 ตั้งค่าระบบ Ticket')
            .addSubcommand(subcommand =>
                subcommand
                    .setName('panel')
                    .setDescription('ส่งแผงเปิด Ticket')
                    .addChannelOption(option =>
                        option
                            .setName('channel')
                            .setDescription('ช่องที่จะส่งแผง Ticket')
                            .setRequired(true)
                            .addChannelTypes(ChannelType.GuildText)
                    )
            )
            .addSubcommand(subcommand =>
                subcommand
                    .setName('config')
                    .setDescription('ตั้งค่าระบบ Ticket')
                    .addRoleOption(option =>
                        option
                            .setName('support_role')
                            .setDescription('ยศที่จะได้รับการแท็กเมื่อมี Ticket ใหม่')
                            .setRequired(false)
                    )
                    .addChannelOption(option =>
                        option
                            .setName('category')
                            .setDescription('หมวดหมู่ที่จะสร้าง Ticket')
                            .setRequired(false)
                            .addChannelTypes(ChannelType.GuildCategory)
                    )
                    .addChannelOption(option =>
                        option
                            .setName('log_channel')
                            .setDescription('ช่อง Log สำหรับบันทึก Ticket')
                            .setRequired(false)
                            .addChannelTypes(ChannelType.GuildText)
                    )
            )
            .setDefaultMemberPermissions(PermissionFlagsBits.Administrator)
    ];

    return commands;
}

async function handleTicketInteraction(interaction) {
    // Handle Command
    if (interaction.isCommand() && interaction.commandName === 'ticket_setup') {
        if (!interaction.member.permissions.has('Administrator')) {
            const embed = new EmbedBuilder()
                .setTitle('❌ ไม่มีสิทธิ์')
                .setDescription('คุณต้องมีสิทธิ์ **Administrator** เท่านั้น')
                .setColor(0xff0000);
            return interaction.reply({ embeds: [embed], ephemeral: true });
        }

        const subcommand = interaction.options.getSubcommand();

        if (subcommand === 'panel') {
            const channel = interaction.options.getChannel('channel');
            const config = getTicketConfig(interaction.guildId);

            const embed = createTicketEmbed(config);
            const buttons = createTicketButtons();

            try {
                await channel.send({ embeds: [embed], components: [buttons] });
                
                const successEmbed = new EmbedBuilder()
                    .setTitle('✅ ส่งแผง Ticket สำเร็จ')
                    .setDescription(`ส่งแผงไปที่ ${channel} เรียบร้อยแล้ว`)
                    .setColor(0x00ff00);
                
                await interaction.reply({ embeds: [successEmbed], ephemeral: true });
            } catch (error) {
                const errorEmbed = new EmbedBuilder()
                    .setTitle('❌ ส่งแผงไม่สำเร็จ')
                    .setDescription('กรุณาตรวจสอบสิทธิ์ของบอท')
                    .setColor(0xff0000);
                
                await interaction.reply({ embeds: [errorEmbed], ephemeral: true });
            }
            return;
        }

        if (subcommand === 'config') {
            const supportRole = interaction.options.getRole('support_role');
            const category = interaction.options.getChannel('category');
            const logChannel = interaction.options.getChannel('log_channel');

            let config = getTicketConfig(interaction.guildId) || {};

            if (supportRole) config.supportRoleId = supportRole.id;
            if (category) config.categoryId = category.id;
            if (logChannel) config.logChannelId = logChannel.id;

            saveTicketConfig(interaction.guildId, config);

            const fields = [];
            if (supportRole) {
                fields.push({
                    name: '👥 ยศ Support',
                    value: supportRole.toString(),
                    inline: true
                });
            }
            if (category) {
                fields.push({
                    name: '📂 หมวดหมู่',
                    value: category.toString(),
                    inline: true
                });
            }
            if (logChannel) {
                fields.push({
                    name: '📋 ช่อง Log',
                    value: logChannel.toString(),
                    inline: true
                });
            }

            const embed = new EmbedBuilder()
                .setTitle('✅ ตั้งค่าสำเร็จ')
                .setDescription('บันทึกการตั้งค่าระบบ Ticket เรียบร้อยแล้ว')
                .addFields(fields)
                .setColor(0x00ff00)
                .setTimestamp();

            await interaction.reply({ embeds: [embed], ephemeral: true });
            return;
        }
    }

    // Handle Buttons
    if (interaction.isButton()) {
        if (interaction.customId === 'create_ticket') {
            await interaction.deferReply({ ephemeral: true });

            const config = getTicketConfig(interaction.guildId);
            const guild = interaction.guild;
            const user = interaction.user;

            // เช็คว่ามี ticket อยู่แล้วหรือไม่
            const existingTicket = guild.channels.cache.find(
                ch => ch.name === `ticket-${user.username.toLowerCase()}` && ch.type === ChannelType.GuildText
            );

            if (existingTicket) {
                const embed = new EmbedBuilder()
                    .setTitle('❌ คุณมี Ticket อยู่แล้ว')
                    .setDescription(`กรุณาไปที่ ${existingTicket} แทน`)
                    .setColor(0xff0000);
                
                return interaction.editReply({ embeds: [embed] });
            }

            try {
                // หา category
                let category = null;
                if (config?.categoryId) {
                    category = guild.channels.cache.get(config.categoryId);
                }

                // สร้าง overwrites
                const overwrites = [
                    {
                        id: guild.id,
                        deny: [PermissionFlagsBits.ViewChannel]
                    },
                    {
                        id: user.id,
                        allow: [
                            PermissionFlagsBits.ViewChannel,
                            PermissionFlagsBits.SendMessages,
                            PermissionFlagsBits.ReadMessageHistory
                        ]
                    },
                    {
                        id: interaction.client.user.id,
                        allow: [
                            PermissionFlagsBits.ViewChannel,
                            PermissionFlagsBits.SendMessages,
                            PermissionFlagsBits.ManageChannels
                        ]
                    }
                ];

                // เพิ่มสิทธิ์ให้ support role
                if (config?.supportRoleId) {
                    overwrites.push({
                        id: config.supportRoleId,
                        allow: [
                            PermissionFlagsBits.ViewChannel,
                            PermissionFlagsBits.SendMessages,
                            PermissionFlagsBits.ReadMessageHistory
                        ]
                    });
                }

                // สร้างช่อง
                const ticketChannel = await guild.channels.create({
                    name: `ticket-${user.username}`,
                    type: ChannelType.GuildText,
                    parent: category?.id || null,
                    permissionOverwrites: overwrites
                });

                // ส่งข้อความในช่อง ticket
                const ticketEmbed = createTicketChannelEmbed(user, config);
                const closeButton = createCloseTicketButton();

                const mention = config?.supportRoleId ? `<@&${config.supportRoleId}>` : '';
                await ticketChannel.send({
                    content: mention,
                    embeds: [ticketEmbed],
                    components: [closeButton]
                });

                // ส่ง log
                if (config?.logChannelId) {
                    const logChannel = guild.channels.cache.get(config.logChannelId);
                    if (logChannel) {
                        const now = new Date();
                        const thaiDate = now.toLocaleDateString('th-TH', { 
                            year: 'numeric', 
                            month: 'long', 
                            day: 'numeric' 
                        });
                        const thaiTime = now.toLocaleTimeString('th-TH', { 
                            hour: '2-digit', 
                            minute: '2-digit' 
                        });

                        const logEmbed = new EmbedBuilder()
                            .setTitle('📌 มีการเปิด Ticket ใหม่')
                            .setDescription(
                                `**ผู้เปิด:** ${user} (${user.id})\n` +
                                `**Ticket:** ${ticketChannel}\n` +
                                `**เวลา:** ${thaiDate} เวลา ${thaiTime}\n\n` +
                                `**วันนี้ เวลา ${thaiTime}**`
                            )
                            .setColor(0x00ff00)
                            .setThumbnail(user.displayAvatarURL({ dynamic: true }));

                        await logChannel.send({ embeds: [logEmbed] });
                    }
                }

                // ตอบกลับผู้ใช้
                const successEmbed = new EmbedBuilder()
                    .setTitle('✅ เปิด Ticket สำเร็จ')
                    .setDescription(`สร้าง Ticket ของคุณที่ ${ticketChannel} แล้ว`)
                    .setColor(0x00ff00);

                await interaction.editReply({ embeds: [successEmbed] });

                console.log(`[TICKET] 🎫 ${user.tag} เปิด Ticket ใน ${guild.name}`);

            } catch (error) {
                console.error('[TICKET] ❌ Error creating ticket:', error);
                
                const errorEmbed = new EmbedBuilder()
                    .setTitle('❌ เกิดข้อผิดพลาด')
                    .setDescription('ไม่สามารถสร้าง Ticket ได้ กรุณาติดต่อแอดมิน')
                    .setColor(0xff0000);

                await interaction.editReply({ embeds: [errorEmbed] });
            }
            return;
        }

        if (interaction.customId === 'close_ticket') {
            const config = getTicketConfig(interaction.guildId);
            
            // เช็คสิทธิ์
            const canClose = interaction.member.permissions.has('ManageChannels') ||
                           (config?.supportRoleId && interaction.member.roles.cache.has(config.supportRoleId));

            if (!canClose) {
                const embed = new EmbedBuilder()
                    .setTitle('❌ ไม่มีสิทธิ์')
                    .setDescription('เฉพาะทีมงานเท่านั้นที่สามารถปิด Ticket ได้')
                    .setColor(0xff0000);
                
                return interaction.reply({ embeds: [embed], ephemeral: true });
            }

            await interaction.deferReply();

            const embed = new EmbedBuilder()
                .setTitle('🔒 กำลังปิด Ticket...')
                .setDescription('Ticket นี้จะถูกลบใน 5 วินาที')
                .setColor(0xff0000);

            await interaction.editReply({ embeds: [embed] });

            setTimeout(async () => {
                try {
                    // เช็คก่อนว่าห้องยังอยู่ไหม (เผื่อมีคนลบมือไปก่อน)
                    if (interaction.channel) {
                        const channelName = interaction.channel.name; // เก็บชื่อไว้ก่อน
                        await interaction.channel.delete(); // ค่อยลบ
                        console.log(`[TICKET] 🔒 ปิด Ticket: ${channelName}`); 
                    }
                } catch (error) {
                }
            }, 5000);

            return;
        }
    }
}

function registerTicketSystem(client) {
    console.log('[TICKET] 🎫 กำลังโหลดระบบ Ticket...');
    
    client.on('interactionCreate', async (interaction) => {
        if (interaction.isCommand() && interaction.commandName === 'ticket_setup') {
            await handleTicketInteraction(interaction);
        } else if (interaction.isButton() && 
                   ['create_ticket', 'close_ticket'].includes(interaction.customId)) {
            await handleTicketInteraction(interaction);
        }
    });

    console.log('[TICKET] ✅ ระบบ Ticket พร้อมใช้งาน');
    
    return registerTicketCommands();
}

module.exports = {
    registerTicketSystem,
    registerTicketCommands
};