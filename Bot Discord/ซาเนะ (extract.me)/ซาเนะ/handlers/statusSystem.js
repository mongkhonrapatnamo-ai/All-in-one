// handlers/statusSystem.js
const { EmbedBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle, StringSelectMenuBuilder, SlashCommandBuilder } = require('discord.js');
const { handleStatusButtons } = require('./statusButtons');
const { handleStatusModals } = require('./statusModals');

const SUCCESS = '#00ff00';
const FAILED = '#ff0000';

// ⚡ Cooldown System - ป้องกันกดเร็วเกิน 3 วินาที
const cooldowns = new Map();
const COOLDOWN_TIME = 3000; // 3 วินาที

function checkCooldown(userId, interactionId) {
    const key = `${userId}-${interactionId}`;
    const now = Date.now();
    
    if (cooldowns.has(key)) {
        const expiresAt = cooldowns.get(key);
        if (now < expiresAt) {
            const timeLeft = Math.ceil((expiresAt - now) / 1000);
            return { onCooldown: true, timeLeft };
        }
    }
    
    cooldowns.set(key, now + COOLDOWN_TIME);
    setTimeout(() => cooldowns.delete(key), COOLDOWN_TIME);
    
    return { onCooldown: false };
}

// UI Components
const UI = {
    mainEmbed: () => new EmbedBuilder()
        .setTitle('``꒰🍀꒱`` บริการทำสถานะอัตโนมัติ (ฟรี)')
        .setDescription(
            '**``꒰🌿꒱`` ทำสถานะสตรีมมิ่งที่หน้าโปรไฟล์ผ่านบอท\n' +
            '``꒰☘️꒱`` ระบบทำสถานะอัตโนมัติ 24 ชั่วโมง ฟรี!\n' +
            '``꒰🌲꒱`` สถานะจะออนตลอดไม่ดับถึงแม้ว่าจะออฟไลน์\n' +
            '``꒰🌴꒱`` ตั้งค่าชื่อสถานะได้ตามใจ ประทับใจแน่นอน**'
        )
        .setImage('https://cdn.discordapp.com/attachments/1373550875435470869/1403150070483783844/20250808_055344_0000.png')
        .setColor('#FFD700'),

    mainButtons: () => [
        new ActionRowBuilder()
        .addComponents(
            new ButtonBuilder()
            .setCustomId('status_menu')
            .setLabel('꒰ เปิดทำสถานะ ꒱')
            .setEmoji('🟢')
            .setStyle(ButtonStyle.Success),
            new ButtonBuilder()
            .setCustomId('disable_status')
            .setLabel('꒰ ปิดทำสถานะ ꒱')
            .setEmoji('🔴')
            .setStyle(ButtonStyle.Danger)
        )
    ],

    freeSelect: () => new ActionRowBuilder().addComponents(
        new StringSelectMenuBuilder()
            .setCustomId('free_options')
            .setPlaceholder('|︲🍀 ตัวเลือกเพิ่มเติม︲|')
            .addOptions([
                { 
                    label: '>>> ปิดใช้งานสถานะ <<<',
                    description: '[ ตัวเลือกพิเศษทางลัดปิดสถานะ ]',
                    emoji: '🔴',
                    value: 'direct_disable'
                },
                { 
                    label: 'ล้างตัวเลือกใหม่',
                    value: 'refresh_embed',
                    emoji: '🔄' 
                }
            ])
    ),

    statusMenuButtons: () => [
        new ActionRowBuilder()
        .addComponents(
            new ButtonBuilder()
            .setCustomId('set_token')
            .setLabel('✅ ตั้งค่าข้อมูล')
            .setStyle(ButtonStyle.Secondary),
            new ButtonBuilder()
            .setCustomId('set_status_page1')
            .setLabel('💬 ตั้งสถานะหน้าแรก')
            .setStyle(ButtonStyle.Secondary),
            new ButtonBuilder()
            .setCustomId('set_status_page2')
            .setLabel('💬 ตั้งสถานะหน้าสอง')
            .setStyle(ButtonStyle.Secondary)
        ),
        new ActionRowBuilder()
        .addComponents(
            new ButtonBuilder()
            .setCustomId('set_buttons')
            .setLabel('🔥 ตั้งค่าปุ่มสถานะ')
            .setStyle(ButtonStyle.Secondary),
            new ButtonBuilder()
            .setCustomId('set_stream')
            .setLabel('🟣 ตั้งค่าลิงค์สตรีม')
            .setStyle(ButtonStyle.Secondary)
        )
    ],

    cooldownEmbed: (timeLeft) => new EmbedBuilder()
        .setTitle('``꒰⏰꒱`` กรุณารอสักครู่')
        .setDescription(`**\`\`\`กรุณารออีก ${timeLeft} วินาที ก่อนใช้งานอีกครั้ง\`\`\`**`)
        .setColor(FAILED)
};

// Register Status System Commands
function registerStatusCommands(client) {
    const commands = [
        new SlashCommandBuilder()
            .setName('setup_status')
            .setDescription('🌲 ตั้งค่าระบบสถานะสตรีมมิ่ง')
            .addChannelOption(option =>
                option.setName('channel')
                    .setDescription('🌿 เลือกช่องที่จะส่งเมนูทำสถานะ')
                    .setRequired(true)
                    .addChannelTypes(0)
            )
    ];

    return commands;
}

// Handle Status System Interactions
async function handleStatusInteraction(interaction) {
    try {
        // Handle Command
        if (interaction.isCommand() && interaction.commandName === 'setup_status') {
            if (!interaction.member.permissions.has('Administrator')) {
                const noPermission = new EmbedBuilder()
                    .setTitle('``꒰❌꒱`` คุณไม่มีสิทธิ์ใช้คำสั่งนี้')
                    .setDescription('**```ต้องมีสิทธิ์ผู้ดูแลระบบเท่านั้น```**')
                    .setColor(FAILED);
                return interaction.reply({
                    embeds: [noPermission],
                    ephemeral: true
                });
            }

            const channel = interaction.options.getChannel('channel');

            const embed = UI.mainEmbed();
            const buttons = UI.mainButtons();
            const selectMenu = UI.freeSelect();

            await channel.send({
                embeds: [embed],
                components: [selectMenu, ...buttons]
            });

            const setupSuccess = new EmbedBuilder()
                .setTitle('``꒰✅꒱`` ส่งแผงเมนูทำสถานะเรียบร้อยแล้ว')
                .setColor(SUCCESS);

            await interaction.reply({
                embeds: [setupSuccess],
                ephemeral: true
            });
            return;
        }

        // Handle Buttons
        if (interaction.isButton()) {
            const cooldownCheck = checkCooldown(interaction.user.id, interaction.customId);
            if (cooldownCheck.onCooldown) {
                const cooldownEmbed = UI.cooldownEmbed(cooldownCheck.timeLeft);
                return interaction.reply({
                    embeds: [cooldownEmbed],
                    ephemeral: true
                });
            }

            await handleStatusButtons(interaction, UI);
            return;
        }

        // Handle Select Menu
        if (interaction.isStringSelectMenu()) {
            const { customId, values } = interaction;

            if (customId === 'free_options') {
                const cooldownCheck = checkCooldown(interaction.user.id, customId);
                if (cooldownCheck.onCooldown) {
                    const cooldownEmbed = UI.cooldownEmbed(cooldownCheck.timeLeft);
                    return interaction.reply({
                        embeds: [cooldownEmbed],
                        ephemeral: true
                    });
                }

                const selectedOption = values[0];

                if (selectedOption === 'refresh_embed') {
                    const embed = UI.mainEmbed();
                    const buttons = UI.mainButtons();
                    const selectMenu = UI.freeSelect();

                    await interaction.update({
                        embeds: [embed],
                        components: [selectMenu, ...buttons]
                    });
                    return;
                }

                if (selectedOption === 'direct_disable') {
                    const { showDirectDisableModal } = require('./statusModals');
                    await showDirectDisableModal(interaction);
                    return;
                }
            }
        }

        // Handle Modals - ⚡ ห้าม defer ที่นี่!
        if (interaction.isModalSubmit()) {
            await handleStatusModals(interaction);
            return;
        }

    } catch (error) {
        console.error('[STATUS] ❌ Interaction error:', error);
        
        try {
            const errorEmbed = new EmbedBuilder()
                .setTitle('``꒰❌꒱`` เกิดข้อผิดพลาด')
                .setDescription('**```ไม่สามารถดำเนินการได้ กรุณาลองใหม่อีกครั้ง```**')
                .setColor(FAILED);

            if (interaction.replied || interaction.deferred) {
                await interaction.editReply({ embeds: [errorEmbed] }).catch(() => {});
            } else if (!interaction.isModalSubmit()) {
                await interaction.reply({ embeds: [errorEmbed], ephemeral: true }).catch(() => {});
            }
        } catch (e) {
            // Ignore
        }
    }
}

// Register Status System
function registerStatusSystem(client) {
    console.log('[STATUS] 🌟 กำลังโหลดระบบทำสถานะอัตโนมัติ...');
    
    const statusCommands = registerStatusCommands(client);
    
    client.on('interactionCreate', async (interaction) => {
        try {
            if (interaction.isCommand() && interaction.commandName === 'setup_status') {
                await handleStatusInteraction(interaction);
            } else if (interaction.isButton() && 
                       ['status_menu', 'disable_status', 'set_token', 'set_status_page1', 
                        'set_status_page2', 'set_buttons', 'set_stream'].includes(interaction.customId)) {
                await handleStatusInteraction(interaction);
            } else if (interaction.isStringSelectMenu() && interaction.customId === 'free_options') {
                await handleStatusInteraction(interaction);
            } else if (interaction.isModalSubmit() && 
                       ['token_modal', 'status_page1_modal', 'status_page2_modal', 
                        'buttons_modal', 'stream_modal', 'direct_disable_modal'].includes(interaction.customId)) {
                await handleStatusInteraction(interaction);
            }
        } catch (error) {
            console.error('[STATUS] ❌ Event handler error:', error);
        }
    });

    console.log('[STATUS] ✅ ระบบทำสถานะพร้อมใช้งาน');
    
    return statusCommands;
}

module.exports = { 
    registerStatusSystem,
    registerStatusCommands
};