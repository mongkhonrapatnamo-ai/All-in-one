// handlers/hypesquadBadgeSystem.js
const { EmbedBuilder, ActionRowBuilder, StringSelectMenuBuilder, SlashCommandBuilder, ModalBuilder, TextInputBuilder, TextInputStyle, ButtonBuilder, ButtonStyle, ChannelType } = require('discord.js');
const axios = require('axios');

const green = 0x00ff00;
const red = 0xff0000;
const blue = 0x0099ff;

// ============= UI Functions =============
function createBadgeMenuEmbed() {
    return new EmbedBuilder()
        .setTitle('``🏆`` ระบบรับตรา HypeSquad Badges')
        .setDescription('<:Hypesquad_Bravery:1386992784417886248> **Bravery** - สำหรับผู้กล้าหาญ\n<:Hypesquad_Brilliance:1386992779229401149> **Brilliance** - สำหรับผู้ฉลาด\n<:Hypesquad_Balance:1386992773848371251> **Balance** - สำหรับผู้สมดุล')
        .setImage('https://cdn.discordapp.com/attachments/1373550875435470869/1415999280262676492/e5b3508e-ccc8-43f9-a693-276517c1cc47.gif');
}

function createBadgeSelectMenu() {
    return new ActionRowBuilder()
        .addComponents(
            new StringSelectMenuBuilder()
                .setCustomId('badge_menu')
                .setPlaceholder('[ 🏆 เลือกบ้าน HypeSquad ที่ต้องการ ]')
                .addOptions([
                    {
                        label: 'HypeSquad Bravery',
                        description: '🔥 • สมัครเข้าบ้านผู้กล้าหาญ',
                        value: 'bravery',
                        emoji: '<:Hypesquad_Bravery:1386992784417886248>'
                    },
                    {
                        label: 'HypeSquad Brilliance',
                        description: '⚡ • สมัครเข้าบ้านผู้ฉลาด',
                        value: 'brilliance',
                        emoji: '<:Hypesquad_Brilliance:1386992779229401149>'
                    },
                    {
                        label: 'HypeSquad Balance',
                        description: '🌟 • สมัครเข้าบ้านผู้สมดุล',
                        value: 'balance',
                        emoji: '<:Hypesquad_Balance:1386992773848371251>'
                    },
                    {
                        label: 'ล้างตัวเลือกใหม่',
                        value: 'refresh_menu',
                        emoji: '🔄'
                    }
                ])
        );
}

function createBadgeButtons() {
    return new ActionRowBuilder()
        .addComponents(
            new ButtonBuilder()
                .setCustomId('info_badge')
                .setLabel('꒰ HypeSquad คืออะไร? ꒱')
                .setStyle(ButtonStyle.Primary)
                .setEmoji('🟢'),
            new ButtonBuilder()
                .setCustomId('remove_badge')
                .setLabel('꒰ ลบตราออก ꒱')
                .setStyle(ButtonStyle.Danger)
                .setEmoji('🔴')
        );
}

function createBadgeInfoEmbed() {
    return new EmbedBuilder()
        .setTitle('``📖`` ตรา HypeSquad คืออะไร?')
        .setDescription('**HypeSquad** เป็นโปรแกรมชุมชนของ Discord ที่แบ่งออกเป็น 3 บ้าน:\n\n' +
            '<:Hypesquad_Bravery:1386992784417886248> **HypeSquad Bravery (กล้าหาญ)**\n' +
            '• สำหรับผู้ที่ชอบการผจญภัยและท้าทาย\n' +
            '• มีสีแดงเป็นสัญลักษณ์\n\n' +
            '<:Hypesquad_Brilliance:1386992779229401149> **HypeSquad Brilliance (ฉลาด)**\n' +
            '• สำหรับผู้ที่ชอบแก้ปัญหาและคิดเชิงกลยุทธ์\n' +
            '• มีสีม่วงเป็นสัญลักษณ์\n\n' +
            '<:Hypesquad_Balance:1386992773848371251> **HypeSquad Balance (สมดุล)**\n' +
            '• สำหรับผู้ที่ชอบสร้างสมดุลและความสงบ\n' +
            '• มีสีเขียวเป็นสัญลักษณ์\n\n' +
            '``🍀`` **เมื่อเข้าร่วม HypeSquad จะได้ป้ายพิเศษบนโปรไฟล์ และสิทธิ์ร่วมกิจกรรมพิเศษจาก Discord**'
        )
        .setColor(blue)
        .setImage('https://cdn.discordapp.com/attachments/1373550875435470869/1416002048725352481/images.png');
}

function createTokenModal(customId, title) {
    const modal = new ModalBuilder()
        .setCustomId(customId)
        .setTitle(title);

    const tokenInput = new TextInputBuilder()
        .setCustomId('user_token')
        .setLabel('🔑 : User Token')
        .setStyle(TextInputStyle.Short)
        .setPlaceholder('โทเค่นผู้ใช้งานของคุณ')
        .setRequired(true)
        .setMaxLength(200);

    const actionRow = new ActionRowBuilder().addComponents(tokenInput);
    modal.addComponents(actionRow);

    return modal;
}

// ============= API Functions =============
async function hypesquadAPI(userToken, action, houseId = null) {
    try {
        const headers = {
            'Authorization': userToken,
            'Content-Type': 'application/json'
        };

        let response;
        if (action === 'join') {
            response = await axios.post('https://discord.com/api/v9/hypesquad/online', {
                house_id: houseId
            }, { headers });
        } else if (action === 'remove') {
            response = await axios.delete('https://discord.com/api/v9/hypesquad/online', { headers });
        }
        
        return { success: true, data: response.data };
    } catch (error) {
        return { success: false, error: error.response?.data || error.message };
    }
}

// ============= Command & Interaction Handlers =============
function registerHypesquadBadgeCommands() {
    const commands = [
        new SlashCommandBuilder()
            .setName('setup_hypesquad')
            .setDescription('🏆 ตั้งค่าเมนูรับตรา HypeSquad Badges')
            .addChannelOption(option =>
                option.setName('channel')
                    .setDescription('📌 เลือกช่องที่จะส่งเมนู')
                    .setRequired(true)
                    .addChannelTypes(ChannelType.GuildText)
            )
    ];

    return commands;
}

async function handleHypesquadBadgeInteraction(interaction) {
    try {
        // Handle Command
        if (interaction.isCommand() && interaction.commandName === 'setup_hypesquad') {
            if (!interaction.member.permissions.has('Administrator')) {
                const noPermission = new EmbedBuilder()
                    .setTitle('``❌`` คุณไม่มีสิทธิ์ใช้คำสั่งนี้')
                    .setColor(red);
                return interaction.reply({ embeds: [noPermission], ephemeral: true });
            }

            const channel = interaction.options.getChannel('channel');

            if (!channel.isTextBased()) {
                const invalidCn = new EmbedBuilder()
                    .setTitle('``❌`` กรุณาเลือกช่องข้อความที่ถูกต้อง')
                    .setColor(red);
                return interaction.reply({ embeds: [invalidCn], ephemeral: true });
            }

            const embed = createBadgeMenuEmbed();
            const selectMenu = createBadgeSelectMenu();
            const buttons = createBadgeButtons();

            try {
                await channel.send({ embeds: [embed], components: [selectMenu, buttons] });
                const sent = new EmbedBuilder()
                    .setTitle('``✅`` ส่งเมนูสำเร็จ')
                    .setColor(green);
                await interaction.reply({ embeds: [sent], ephemeral: true });
            } catch (error) {
                const failed = new EmbedBuilder()
                    .setTitle('``❌`` ส่งเมนูไม่สำเร็จ')
                    .setColor(red);
                await interaction.reply({ embeds: [failed], ephemeral: true });
            }
            return;
        }

        // Handle Select Menu
        if (interaction.isStringSelectMenu() && interaction.customId === 'badge_menu') {
            const selectedValue = interaction.values[0];

            if (selectedValue === 'refresh_menu') {
                const embed = createBadgeMenuEmbed();
                const selectMenu = createBadgeSelectMenu();
                const buttons = createBadgeButtons();
                return interaction.update({ embeds: [embed], components: [selectMenu, buttons] });
            }

            const modal = createTokenModal(`token_modal_${selectedValue}`, '🔑 กรอก User Token');
            await interaction.showModal(modal);
            return;
        }

        // Handle Buttons
        if (interaction.isButton()) {
            if (interaction.customId === 'info_badge') {
                const infoEmbed = createBadgeInfoEmbed();
                return interaction.reply({ embeds: [infoEmbed], ephemeral: true });
            }

            if (interaction.customId === 'remove_badge') {
                const modal = createTokenModal('remove_token_modal', '🗑️ ลบตรา HypeSquad');
                await interaction.showModal(modal);
                return;
            }
        }

        // Handle Modal Submit
        if (interaction.isModalSubmit()) {
            // ⚡ FIX: Defer ทันทีเพื่อป้องกัน Unknown Interaction
            await interaction.deferReply({ ephemeral: true });

            if (interaction.customId === 'remove_token_modal') {
                const userToken = interaction.fields.getTextInputValue('user_token');

                const processingEmbed = new EmbedBuilder()
                    .setTitle('``🗑️`` กำลังลบตราให้คุณ...')
                    .setColor(blue);
                await interaction.editReply({ embeds: [processingEmbed] });

                try {
                    const result = await hypesquadAPI(userToken, 'remove');

                    if (result.success) {
                        const successEmbed = new EmbedBuilder()
                            .setTitle('``✅`` ลบตรา HypeSquad เรียบร้อยแล้ว')
                            .setThumbnail(interaction.user.displayAvatarURL({ dynamic: true }))
                            .setColor(green);

                        await interaction.editReply({ embeds: [successEmbed] });
                        console.log(`[HYPESQUAD] 🗑️ ผู้ใช้: ${interaction.user.id} ลบตราสำเร็จ`);
                    } else {
                        const errorEmbed = new EmbedBuilder()
                            .setTitle('``❌`` เกิดข้อผิดพลาด')
                            .setDescription('**```\n• User Token ไม่ถูกต้อง\n• คุณไม่มีตรา HypeSquad อยู่แล้ว\n• เกิดข้อผิดพลาดจาก Discord API```**')
                            .setColor(red);
                        await interaction.editReply({ embeds: [errorEmbed] });
                    }
                } catch (error) {
                    const errorEmbed = new EmbedBuilder()
                        .setTitle('``❌`` เกิดข้อผิดพลาดของระบบ')
                        .setColor(red);

                    await interaction.editReply({ embeds: [errorEmbed] });
                    console.error('[HYPESQUAD] ❌ Remove API Error:', error);
                }
                return;
            }

            if (interaction.customId.startsWith('token_modal_')) {
                const houseType = interaction.customId.split('_')[2];
                const userToken = interaction.fields.getTextInputValue('user_token');

                const processingEmbed = new EmbedBuilder()
                    .setTitle('``🔃`` กำลังรับตราให้คุณ...')
                    .setColor(blue);
                await interaction.editReply({ embeds: [processingEmbed] });

                const houseMap = {
                    'bravery': 1,
                    'brilliance': 2,
                    'balance': 3
                };

                const houseNames = {
                    'bravery': '<:Hypesquad_Bravery:1386992784417886248> HypeSquad Bravery',
                    'brilliance': '<:Hypesquad_Brilliance:1386992779229401149> HypeSquad Brilliance',
                    'balance': '<:Hypesquad_Balance:1386992773848371251> HypeSquad Balance'
                };

                const houseConsole = {
                    'bravery': '🔥 HypeSquad Bravery',
                    'brilliance': '⚡ HypeSquad Brilliance',
                    'balance': '🌟 HypeSquad Balance'
                };

                const houseConsoleLog = houseConsole[houseType];
                const houseId = houseMap[houseType];
                const houseName = houseNames[houseType];

                try {
                    const result = await hypesquadAPI(userToken, 'join', houseId);

                    if (result.success) {
                        const successEmbed = new EmbedBuilder()
                            .setTitle(`\`\`✅\`\` รับตรา ${houseName} เรียบร้อยแล้ว`)
                            .setThumbnail(interaction.user.displayAvatarURL({ dynamic: true }))
                            .setColor(green);

                        await interaction.editReply({ embeds: [successEmbed] });
                        console.log(`[HYPESQUAD] ✅ ผู้ใช้: ${interaction.user.id} รับตรา ${houseConsoleLog} สำเร็จ`);
                    } else {
                        const errorEmbed = new EmbedBuilder()
                            .setTitle('``❌`` เกิดข้อผิดพลาด')
                            .setDescription('**```\n• User Token ไม่ถูกต้อง\n• เกิดข้อผิดพลาดจาก Discord API```**')
                            .setColor(red);
                        await interaction.editReply({ embeds: [errorEmbed] });
                    }
                } catch (error) {
                    const errorEmbed = new EmbedBuilder()
                        .setTitle('``❌`` เกิดข้อผิดพลาดของระบบ')
                        .setColor(red);

                    await interaction.editReply({ embeds: [errorEmbed] });
                    console.error('[HYPESQUAD] ❌ API Error:', error);
                }
                return;
            }
        }
    } catch (error) {
        console.error('[HYPESQUAD] ❌ Interaction error:', error);
        
        // จัดการ error อย่างปลอดภัย
        try {
            const errorEmbed = new EmbedBuilder()
                .setTitle('``❌`` เกิดข้อผิดพลาด')
                .setDescription('ไม่สามารถดำเนินการได้ กรุณาลองใหม่อีกครั้ง')
                .setColor(red);

            if (interaction.replied || interaction.deferred) {
                await interaction.editReply({ embeds: [errorEmbed] }).catch(() => {});
            } else if (!interaction.isModalSubmit()) {
                await interaction.reply({ embeds: [errorEmbed], ephemeral: true }).catch(() => {});
            }
        } catch (e) {
            // ถ้า error อีกก็ไม่ต้องทำอะไร
        }
    }
}

function registerHypesquadBadgeSystem(client) {
    console.log('[HYPESQUAD] 🏆 กำลังโหลดระบบรับตรา HypeSquad...');
    
    // Handle interactions
    client.on('interactionCreate', async (interaction) => {
        try {
            // เช็คว่าเป็น interaction ที่เกี่ยวกับระบบ HypeSquad หรือไม่
            if (interaction.isCommand() && interaction.commandName === 'setup_hypesquad') {
                await handleHypesquadBadgeInteraction(interaction);
            } else if (interaction.isStringSelectMenu() && interaction.customId === 'badge_menu') {
                await handleHypesquadBadgeInteraction(interaction);
            } else if (interaction.isButton() && 
                       ['info_badge', 'remove_badge'].includes(interaction.customId)) {
                await handleHypesquadBadgeInteraction(interaction);
            } else if (interaction.isModalSubmit() && 
                       (interaction.customId === 'remove_token_modal' || 
                        interaction.customId.startsWith('token_modal_'))) {
                await handleHypesquadBadgeInteraction(interaction);
            }
        } catch (error) {
            console.error('[HYPESQUAD] ❌ Event handler error:', error);
        }
    });

    console.log('[HYPESQUAD] ✅ ระบบรับตรา HypeSquad พร้อมใช้งาน');
    
    return registerHypesquadBadgeCommands();
}

module.exports = { 
    registerHypesquadBadgeSystem,
    registerHypesquadBadgeCommands
};