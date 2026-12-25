// handlers/webhookManager.js - แก้ Unknown Interaction Error
const { EmbedBuilder, ActionRowBuilder, StringSelectMenuBuilder, SlashCommandBuilder, ModalBuilder, TextInputBuilder, TextInputStyle, ButtonBuilder, ButtonStyle } = require('discord.js');
const axios = require('axios');

const DISCORD_COLOR = 0x5865F2;
const SUCCESS_COLOR = 0x00ff00;
const ERROR_COLOR = 0xff0000;
const WARNING_COLOR = 0xffaa00;
const INFO_COLOR = 0x00bfff;
const PURPLE_COLOR = 0x9b59b6;

// เก็บ interaction timeout
const INTERACTION_TIMEOUT = 2 * 60 * 1000; // 2 นาที

// ============= UI Functions =============
function createWebhookMainEmbed(botUser, userName) {
    return new EmbedBuilder()
        .setTitle('🎯 Webhook Manager')
        .setDescription('จัดการ Webhook ของคุณแบบง่ายๆ ไม่ต้องเข้าเว็บ!\nใช้ **Select Menu** ด้านล่างเพื่อเลือกการจัดการ')
        .setColor(DISCORD_COLOR)
        .addFields([
            { name: '📝 สร้าง', value: 'สร้าง webhook ใหม่', inline: true },
            { name: '🗑️ ลบ', value: 'ลบ webhook', inline: true },
            { name: '✏️ เปลี่ยนชื่อ', value: 'เปลี่ยนชื่อ webhook', inline: true },
            { name: '🖼️ เปลี่ยนรูป', value: 'เปลี่ยนรูปโปรไฟล์', inline: true },
            { name: '📋 ดูรายการ', value: 'แสดง webhook ทั้งหมด', inline: true },
            { name: '🌙 Powered by', value: 'ShieldCore Bot', inline: true }
        ])
        .setThumbnail(botUser.displayAvatarURL())
        .setFooter({ text: `ใช้งานโดย ${userName}` })
        .setTimestamp();
}

function createWebhookSelectMenu() {
    return new ActionRowBuilder()
        .addComponents(
            new StringSelectMenuBuilder()
                .setCustomId('webhook_action')
                .setPlaceholder('🎯 เลือกการจัดการ Webhook...')
                .addOptions([
                    {
                        label: '📝 สร้าง Webhook',
                        description: 'สร้าง webhook ใหม่ในช่องนี้',
                        value: 'create',
                        emoji: '📝'
                    },
                    {
                        label: '🗑️ ลบ Webhook',
                        description: 'ลบ webhook ที่มีอยู่',
                        value: 'delete',
                        emoji: '🗑️'
                    },
                    {
                        label: '✏️ เปลี่ยนชื่อ',
                        description: 'เปลี่ยนชื่อ webhook',
                        value: 'rename',
                        emoji: '✏️'
                    },
                    {
                        label: '🖼️ เปลี่ยนรูป',
                        description: 'เปลี่ยนรูปโปรไฟล์ webhook',
                        value: 'avatar',
                        emoji: '🖼️'
                    },
                    {
                        label: '📋 ดูรายการ',
                        description: 'แสดง webhook ทั้งหมดในช่องนี้',
                        value: 'list',
                        emoji: '📋'
                    }
                ])
        );
}

// ============= Modal Functions =============
function createWebhookNameModal() {
    const modal = new ModalBuilder()
        .setCustomId('create_webhook_modal')
        .setTitle('📝 สร้าง Webhook');

    const nameInput = new TextInputBuilder()
        .setCustomId('webhook_name')
        .setLabel('ชื่อ Webhook')
        .setStyle(TextInputStyle.Short)
        .setPlaceholder('ใส่ชื่อ webhook ที่ต้องการ...')
        .setRequired(true)
        .setMaxLength(80);

    modal.addComponents(new ActionRowBuilder().addComponents(nameInput));
    return modal;
}

function createRenameModal(currentName) {
    const modal = new ModalBuilder()
        .setCustomId('rename_webhook_modal')
        .setTitle('✏️ เปลี่ยนชื่อ Webhook');

    const nameInput = new TextInputBuilder()
        .setCustomId('new_webhook_name')
        .setLabel('ชื่อใหม่')
        .setStyle(TextInputStyle.Short)
        .setPlaceholder('ใส่ชื่อใหม่...')
        .setRequired(true)
        .setMaxLength(80)
        .setValue(currentName);

    modal.addComponents(new ActionRowBuilder().addComponents(nameInput));
    return modal;
}

function createAvatarModal() {
    const modal = new ModalBuilder()
        .setCustomId('avatar_webhook_modal')
        .setTitle('🖼️ เปลี่ยนรูป Webhook');

    const urlInput = new TextInputBuilder()
        .setCustomId('avatar_url')
        .setLabel('URL รูปภาพ')
        .setStyle(TextInputStyle.Short)
        .setPlaceholder('https://example.com/image.png')
        .setRequired(true);

    modal.addComponents(new ActionRowBuilder().addComponents(urlInput));
    return modal;
}

// ============= Select Menu for Webhooks =============
function createWebhookListSelect(webhooks, action) {
    const options = webhooks.slice(0, 25).map(wh => ({
        label: wh.name.substring(0, 100),
        value: wh.id,
        description: `ID: ${wh.id.substring(0, 50)}`
    }));

    return new ActionRowBuilder()
        .addComponents(
            new StringSelectMenuBuilder()
                .setCustomId(`webhook_${action}_select`)
                .setPlaceholder(`เลือก webhook ที่ต้องการ${action === 'delete' ? 'ลบ' : action === 'rename' ? 'เปลี่ยนชื่อ' : 'เปลี่ยนรูป'}...`)
                .addOptions(options)
        );
}

// ============= Command Handlers =============
function registerWebhookCommands() {
    const commands = [
        new SlashCommandBuilder()
            .setName('webhook')
            .setDescription('🌙 จัดการ Webhook แบบง่ายๆ!')
    ];

    return commands;
}

async function handleWebhookInteraction(interaction) {
    try {
        // เช็ค interaction ว่าหมดอายุหรือไม่
        if (interaction.createdTimestamp < Date.now() - INTERACTION_TIMEOUT) {
            console.log('[WEBHOOK] ⚠️ Interaction expired');
            return;
        }

        // Handle Command
        if (interaction.isCommand() && interaction.commandName === 'webhook') {
            const embed = createWebhookMainEmbed(interaction.client.user, interaction.user.username);
            const selectMenu = createWebhookSelectMenu();

            await interaction.reply({
                embeds: [embed],
                components: [selectMenu],
                ephemeral: true
            });
            return;
        }

        // Handle Select Menu - webhook_action
        if (interaction.isStringSelectMenu() && interaction.customId === 'webhook_action') {
            const action = interaction.values[0];

            // เช็คสิทธิ์
            if (!interaction.member.permissions.has('ManageWebhooks')) {
                const embed = new EmbedBuilder()
                    .setTitle('❌ ไม่มีสิทธิ์')
                    .setDescription('คุณต้องมีสิทธิ์ **Manage Webhooks** ถึงจะใช้ฟีเจอร์นี้ได้')
                    .setColor(ERROR_COLOR);
                
                // ตรวจสอบว่า reply ไปแล้วหรือยัง
                if (!interaction.replied && !interaction.deferred) {
                    return await interaction.reply({ embeds: [embed], ephemeral: true });
                }
                return;
            }

            // สำหรับ 'create' - แสดง Modal
            if (action === 'create') {
                try {
                    const modal = createWebhookNameModal();
                    await interaction.showModal(modal);
                } catch (error) {
                    console.error('[WEBHOOK] Error showing modal:', error);
                }
                return;
            }

            // สำหรับ action อื่นๆ - defer
            if (!interaction.deferred && !interaction.replied) {
                await interaction.deferReply({ ephemeral: true });
            }

            if (action === 'list') {
                const webhooks = await interaction.channel.fetchWebhooks();
                
                if (webhooks.size === 0) {
                    const embed = new EmbedBuilder()
                        .setTitle('❌ ไม่พบ Webhook')
                        .setDescription('ไม่มี webhook ในช่องนี้')
                        .setColor(ERROR_COLOR);
                    return await interaction.editReply({ embeds: [embed] });
                }

                const fields = Array.from(webhooks.values()).map((wh, i) => ({
                    name: `${i + 1}. ${wh.name}`,
                    value: `**ID:** \`${wh.id}\`\n**URL:** ||${wh.url}||`,
                    inline: false
                }));

                const embed = new EmbedBuilder()
                    .setTitle('📋 รายการ Webhook')
                    .setDescription(`พบ **${webhooks.size}** webhook ในช่องนี้`)
                    .setColor(SUCCESS_COLOR)
                    .addFields(fields)
                    .setTimestamp();

                await interaction.editReply({ embeds: [embed] });
                return;
            }

            // สำหรับ delete, rename, avatar
            const webhooks = await interaction.channel.fetchWebhooks();
            
            if (webhooks.size === 0) {
                const embed = new EmbedBuilder()
                    .setTitle('❌ ไม่พบ Webhook')
                    .setDescription('ไม่มี webhook ในช่องนี้')
                    .setColor(ERROR_COLOR);
                return await interaction.editReply({ embeds: [embed] });
            }

            const webhookArray = Array.from(webhooks.values());
            const selectMenu = createWebhookListSelect(webhookArray, action);

            const titles = {
                delete: '🗑️ ลบ Webhook',
                rename: '✏️ เปลี่ยนชื่อ Webhook',
                avatar: '🖼️ เปลี่ยนรูป Webhook'
            };

            const colors = {
                delete: WARNING_COLOR,
                rename: INFO_COLOR,
                avatar: PURPLE_COLOR
            };

            const embed = new EmbedBuilder()
                .setTitle(titles[action])
                .setDescription(`เลือก webhook ที่ต้องการ${action === 'delete' ? 'ลบ' : action === 'rename' ? 'เปลี่ยนชื่อ' : 'เปลี่ยนรูป'}`)
                .setColor(colors[action]);

            await interaction.editReply({
                embeds: [embed],
                components: [selectMenu]
            });
            return;
        }

        // Handle Webhook Selection
        if (interaction.isStringSelectMenu() && interaction.customId.startsWith('webhook_') && 
            interaction.customId.endsWith('_select')) {
            
            const webhookId = interaction.values[0];
            const action = interaction.customId.split('_')[1];

            const webhooks = await interaction.channel.fetchWebhooks();
            const webhook = webhooks.get(webhookId);

            if (!webhook) {
                const embed = new EmbedBuilder()
                    .setTitle('❌ ไม่พบ Webhook')
                    .setDescription('Webhook นี้ไม่มีอยู่แล้ว')
                    .setColor(ERROR_COLOR);
                
                if (!interaction.replied && !interaction.deferred) {
                    return await interaction.reply({ embeds: [embed], ephemeral: true });
                }
                return await interaction.update({ embeds: [embed], components: [] });
            }

            // สำหรับ delete
            if (action === 'delete') {
                try {
                    await webhook.delete();
                    
                    const embed = new EmbedBuilder()
                        .setTitle('✅ ลบ Webhook สำเร็จ!')
                        .setDescription(`ลบ **${webhook.name}** เรียบร้อยแล้ว`)
                        .setColor(SUCCESS_COLOR)
                        .setTimestamp();

                    await interaction.update({ embeds: [embed], components: [] });
                    console.log(`[WEBHOOK] 🗑️ ลบ webhook: ${webhook.name}`);
                } catch (error) {
                    const embed = new EmbedBuilder()
                        .setTitle('❌ เกิดข้อผิดพลาด')
                        .setDescription(`ไม่สามารถลบ webhook ได้\n\`\`\`${error.message}\`\`\``)
                        .setColor(ERROR_COLOR);
                    await interaction.update({ embeds: [embed], components: [] });
                }
                return;
            }

            // สำหรับ rename/avatar - แสดง Modal
            if (action === 'rename') {
                const modal = createRenameModal(webhook.name);
                modal.setCustomId(`rename_webhook_modal_${webhookId}`);
                
                try {
                    await interaction.showModal(modal);
                } catch (error) {
                    console.error('[WEBHOOK] Error showing rename modal:', error);
                }
                return;
            }

            if (action === 'avatar') {
                const modal = createAvatarModal();
                modal.setCustomId(`avatar_webhook_modal_${webhookId}`);
                
                try {
                    await interaction.showModal(modal);
                } catch (error) {
                    console.error('[WEBHOOK] Error showing avatar modal:', error);
                }
                return;
            }
        }

        // Handle Modals
        if (interaction.isModalSubmit()) {
            // Defer modal reply
            if (!interaction.deferred && !interaction.replied) {
                await interaction.deferReply({ ephemeral: true });
            }

            if (interaction.customId === 'create_webhook_modal') {
                const name = interaction.fields.getTextInputValue('webhook_name');

                try {
                    const webhook = await interaction.channel.createWebhook({
                        name: name
                    });

                    const embed = new EmbedBuilder()
                        .setTitle('✅ สร้าง Webhook สำเร็จ!')
                        .setDescription(`สร้าง **${webhook.name}** เรียบร้อยแล้ว`)
                        .setColor(SUCCESS_COLOR)
                        .addFields([
                            { name: '🆔 Webhook ID', value: `\`${webhook.id}\``, inline: true },
                            { name: '📝 ชื่อ', value: `**${webhook.name}**`, inline: true },
                            { name: '🔗 Webhook URL', value: `||${webhook.url}||`, inline: false }
                        ])
                        .setThumbnail(webhook.avatarURL() || interaction.client.user.displayAvatarURL())
                        .setFooter({ text: 'เก็บ URL ไว้ให้ดีนะ!' })
                        .setTimestamp();

                    await interaction.editReply({ embeds: [embed] });
                    console.log(`[WEBHOOK] 📝 สร้าง webhook: ${webhook.name}`);
                } catch (error) {
                    const embed = new EmbedBuilder()
                        .setTitle('❌ เกิดข้อผิดพลาด')
                        .setDescription(`ไม่สามารถสร้าง webhook ได้\n\`\`\`${error.message}\`\`\``)
                        .setColor(ERROR_COLOR);
                    await interaction.editReply({ embeds: [embed] });
                }
                return;
            }

            if (interaction.customId.startsWith('rename_webhook_modal_')) {
                const webhookId = interaction.customId.split('_').pop();
                const newName = interaction.fields.getTextInputValue('new_webhook_name');

                const webhooks = await interaction.channel.fetchWebhooks();
                const webhook = webhooks.get(webhookId);

                if (!webhook) {
                    const embed = new EmbedBuilder()
                        .setTitle('❌ ไม่พบ Webhook')
                        .setDescription('Webhook นี้ไม่มีอยู่แล้ว')
                        .setColor(ERROR_COLOR);
                    return await interaction.editReply({ embeds: [embed] });
                }

                try {
                    const oldName = webhook.name;
                    await webhook.edit({ name: newName });

                    const embed = new EmbedBuilder()
                        .setTitle('✅ เปลี่ยนชื่อสำเร็จ!')
                        .setDescription(`เปลี่ยนชื่อจาก **${oldName}** เป็น **${newName}**`)
                        .setColor(SUCCESS_COLOR)
                        .setTimestamp();

                    await interaction.editReply({ embeds: [embed] });
                    console.log(`[WEBHOOK] ✏️ เปลี่ยนชื่อ: ${oldName} -> ${newName}`);
                } catch (error) {
                    const embed = new EmbedBuilder()
                        .setTitle('❌ เกิดข้อผิดพลาด')
                        .setDescription(`ไม่สามารถเปลี่ยนชื่อได้\n\`\`\`${error.message}\`\`\``)
                        .setColor(ERROR_COLOR);
                    await interaction.editReply({ embeds: [embed] });
                }
                return;
            }

            if (interaction.customId.startsWith('avatar_webhook_modal_')) {
                const webhookId = interaction.customId.split('_').pop();
                const avatarUrl = interaction.fields.getTextInputValue('avatar_url');

                const webhooks = await interaction.channel.fetchWebhooks();
                const webhook = webhooks.get(webhookId);

                if (!webhook) {
                    const embed = new EmbedBuilder()
                        .setTitle('❌ ไม่พบ Webhook')
                        .setDescription('Webhook นี้ไม่มีอยู่แล้ว')
                        .setColor(ERROR_COLOR);
                    return await interaction.editReply({ embeds: [embed] });
                }

                try {
                    const response = await axios.get(avatarUrl, { 
                        responseType: 'arraybuffer',
                        timeout: 10000
                    });
                    await webhook.edit({ avatar: Buffer.from(response.data) });

                    const embed = new EmbedBuilder()
                        .setTitle('✅ เปลี่ยนรูปสำเร็จ!')
                        .setDescription(`เปลี่ยนรูป **${webhook.name}** เรียบร้อยแล้ว`)
                        .setColor(SUCCESS_COLOR)
                        .setThumbnail(webhook.avatarURL())
                        .setTimestamp();

                    await interaction.editReply({ embeds: [embed] });
                    console.log(`[WEBHOOK] 🖼️ เปลี่ยนรูป: ${webhook.name}`);
                } catch (error) {
                    const embed = new EmbedBuilder()
                        .setTitle('❌ เกิดข้อผิดพลาด')
                        .setDescription(`ไม่สามารถเปลี่ยนรูปได้\n\`\`\`${error.message}\`\`\``)
                        .setColor(ERROR_COLOR);
                    await interaction.editReply({ embeds: [embed] });
                }
                return;
            }
        }
    } catch (error) {
        console.error('[WEBHOOK] ❌ Error:', error);
        
        try {
            const errorEmbed = new EmbedBuilder()
                .setTitle('❌ เกิดข้อผิดพลาด')
                .setDescription('ไม่สามารถดำเนินการได้ กรุณาลองใหม่อีกครั้ง')
                .setColor(ERROR_COLOR);

            if (!interaction.replied && !interaction.deferred) {
                await interaction.reply({ embeds: [errorEmbed], ephemeral: true }).catch(() => {});
            } else {
                await interaction.editReply({ embeds: [errorEmbed] }).catch(() => {});
            }
        } catch (e) {
            console.error('[WEBHOOK] Failed to send error message:', e);
        }
    }
}

function registerWebhookManager(client) {
    console.log('[WEBHOOK] 🌙 กำลังโหลดระบบจัดการ Webhook...');
    
    client.on('interactionCreate', async (interaction) => {
        try {
            if (interaction.isCommand() && interaction.commandName === 'webhook') {
                await handleWebhookInteraction(interaction);
            } else if (interaction.isStringSelectMenu() && 
                       (interaction.customId === 'webhook_action' || interaction.customId.startsWith('webhook_'))) {
                await handleWebhookInteraction(interaction);
            } else if (interaction.isModalSubmit() && 
                       (interaction.customId === 'create_webhook_modal' || 
                        interaction.customId.startsWith('rename_webhook_modal_') ||
                        interaction.customId.startsWith('avatar_webhook_modal_'))) {
                await handleWebhookInteraction(interaction);
            }
        } catch (error) {
            console.error('[WEBHOOK] ❌ Event handler error:', error);
        }
    });

    console.log('[WEBHOOK] ✅ ระบบจัดการ Webhook พร้อมใช้งาน');
    
    return registerWebhookCommands();
}

module.exports = {
    registerWebhookManager,
    registerWebhookCommands
};