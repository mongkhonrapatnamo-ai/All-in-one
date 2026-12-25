// handlers/statusModals.js
const { EmbedBuilder, ModalBuilder, TextInputBuilder, TextInputStyle, ActionRowBuilder } = require('discord.js');
const { saveUserData, loadUserData, getDefaultStatusSettings } = require('../utils/statusData');
const { startSelfbot, stopSelfbot, validateTokenWithRetry } = require('../utils/statusSelfbot');

const SUCCESS = '#00ff00';
const FAILED = '#ff0000';
const WARNING = '#ffff00';

async function showDirectDisableModal(interaction) {
    const modal = new ModalBuilder()
        .setCustomId('direct_disable_modal')
        .setTitle('หากปิดสถานะไม่ได้');

    const tokenInput = new TextInputBuilder()
        .setCustomId('disable_token_input')
        .setLabel('โทเค่นผู้ใช้งาน')
        .setStyle(TextInputStyle.Short)
        .setPlaceholder('TOKEN ควรเก็บเป็นความลับรู้เพียงคุณเท่านั้น')
        .setRequired(true);

    modal.addComponents(new ActionRowBuilder().addComponents(tokenInput));
    await interaction.showModal(modal);
}

async function handleStatusModals(interaction) {
    const { customId, user } = interaction;

    try {
        if (customId === 'token_modal') {
            const token = interaction.fields.getTextInputValue('token_input').trim();

            // ⚡ Defer เฉพาะที่นี่ครั้งเดียว
            if (!interaction.deferred && !interaction.replied) {
                await interaction.deferReply({ ephemeral: true });
            }

            if (!token.includes('.') || token.length < 50) {
                const invalidToken = new EmbedBuilder()
                    .setTitle('``꒰❌꒱`` รูปแบบโทเค่นไม่ถูกต้อง')
                    .setColor(FAILED);
                return await interaction.editReply({
                    embeds: [invalidToken]
                });
            }

            try {
                const userData = await validateTokenWithRetry(token, user.id);

                await saveUserData(user.id, 'userToken', { token });

                let configData = await loadUserData(user.id, 'userConfig');
                if (!configData.page1) {
                    const defaultSettings = getDefaultStatusSettings();
                    configData.page1 = defaultSettings.page1;
                    configData.page2 = defaultSettings.page2;
                    if (!configData.streamName) configData.streamName = defaultSettings.streamName;
                    if (!configData.streamUrl) configData.streamUrl = defaultSettings.streamUrl;
                    await saveUserData(user.id, 'userConfig', configData);
                }

                const { selfbotClients } = require('../utils/statusSelfbot');
                const existingSelfbot = selfbotClients.get(user.id);
                
                if (!existingSelfbot) {
                    const success = await startSelfbot(user.id);

                    if (success) {
                        const saved = new EmbedBuilder()
                            .setTitle('``꒰✅꒱`` เริ่มใช้งานสถานะเรียบร้อยแล้ว')
                            .setDescription('**```สถานะจะอัพเดทอัตโนมัติตามการตั้งค่าของคุณ```**')
                            .setThumbnail(interaction.user.displayAvatarURL({ dynamic: true}))
                            .setColor(SUCCESS);
                        await interaction.editReply({
                            embeds: [saved]
                        });
                        console.log(`[STATUS] 🔑 ผู้ใช้: ${user.id} บันทึกโทเค่นและเริ่มสถานะสำเร็จ`)
                    } else {
                        const saved = new EmbedBuilder()
                            .setTitle('``꒰✅꒱`` บันทึกโทเค่นเรียบร้อยแล้ว')
                            .setDescription('**```แต่ไม่สามารถเริ่มสถานะได้ กรุณาลองใหม่```**')
                            .setThumbnail(interaction.user.displayAvatarURL({ dynamic: true}))
                            .setColor(WARNING);
                        await interaction.editReply({
                            embeds: [saved]
                        });
                        console.log(`[STATUS] 🔑 ผู้ใช้: ${user.id} บันทึกโทเค่นสำเร็จ แต่เริ่มสถานะไม่ได้`)
                    }
                } else {
                    const saved = new EmbedBuilder()
                        .setTitle('``꒰✅꒱`` อัพเดทโทเค่นเรียบร้อยแล้ว')
                        .setDescription('**```สถานะจะอัพเดทด้วยโทเค่นใหม่```**')
                        .setThumbnail(interaction.user.displayAvatarURL({ dynamic: true}))
                        .setColor(SUCCESS);
                    await interaction.editReply({
                        embeds: [saved]
                    });
                    console.log(`[STATUS] 🔑 ผู้ใช้: ${user.id} อัพเดทโทเค่นเรียบร้อยแล้ว`)
                }
            } catch (error) {
                const invalidToken = new EmbedBuilder()
                    .setTitle('``꒰❌꒱`` โทเค่นไม่ถูกต้อง')
                    .setDescription(`**\`\`\`${error.message}\`\`\`**`)
                    .setThumbnail(interaction.user.displayAvatarURL({ dynamic: true }))
                    .setColor(FAILED);
                await interaction.editReply({
                    embeds: [invalidToken]
                });
            }
        }

        else if (customId === 'status_page1_modal' || customId === 'status_page2_modal') {
            const isPage1 = customId === 'status_page1_modal';
            const configData = await loadUserData(user.id, 'userConfig');

            const pageKey = isPage1 ? 'page1' : 'page2';
            configData[pageKey] = {
                line1: interaction.fields.getTextInputValue('line1'),
                line2: interaction.fields.getTextInputValue('line2') || '',
                line3: interaction.fields.getTextInputValue('line3') || '',
                largeImage: interaction.fields.getTextInputValue('large_image') || '',
                smallImage: interaction.fields.getTextInputValue('small_image') || ''
            };

            await saveUserData(user.id, 'userConfig', configData);

            const { selfbotClients } = require('../utils/statusSelfbot');
            const existingSelfbot = selfbotClients.get(user.id);
            if (existingSelfbot && existingSelfbot.updateConfig) {
                existingSelfbot.updateConfig(configData);
            }

            const saved = new EmbedBuilder()
                .setTitle(isPage1 ? '``꒰✅꒱`` บันทึกสถานะหน้าแรกแล้ว' : '``꒰✅꒱`` บันทึกสถานะหน้าสองแล้ว')
                .setDescription('**```ข้อมูลสถานะถูกบันทึกเรียบร้อยแล้ว```**')
                .setThumbnail(interaction.user.displayAvatarURL({ dynamic: true}))
                .setColor(SUCCESS);
            
            // ⚡ ใช้ reply ครั้งเดียวเท่านั้น
            if (!interaction.replied && !interaction.deferred) {
                await interaction.reply({
                    embeds: [saved],
                    ephemeral: true
                });
            } else {
                await interaction.editReply({
                    embeds: [saved]
                });
            }
        }

        else if (customId === 'buttons_modal') {
            const configData = await loadUserData(user.id, 'userConfig');

            configData.buttons = {
                button1Name: interaction.fields.getTextInputValue('button1_name') || '',
                button1Link: interaction.fields.getTextInputValue('button1_link') || '',
                button2Name: interaction.fields.getTextInputValue('button2_name') || '',
                button2Link: interaction.fields.getTextInputValue('button2_link') || ''
            };

            await saveUserData(user.id, 'userConfig', configData);

            const { selfbotClients } = require('../utils/statusSelfbot');
            const existingSelfbot = selfbotClients.get(user.id);
            if (existingSelfbot && existingSelfbot.updateConfig) {
                existingSelfbot.updateConfig(configData);
            }

            const saved = new EmbedBuilder()
                .setTitle('``꒰✅꒱`` บันทึกการตั้งค่าปุ่มแล้ว')
                .setDescription('**```ข้อมูลสถานะถูกบันทึกเรียบร้อยแล้ว```**')
                .setThumbnail(interaction.user.displayAvatarURL({ dynamic: true}))
                .setColor(SUCCESS);
            
            if (!interaction.replied && !interaction.deferred) {
                await interaction.reply({
                    embeds: [saved],
                    ephemeral: true
                });
            } else {
                await interaction.editReply({
                    embeds: [saved]
                });
            }
        }

        else if (customId === 'stream_modal') {
            const configData = await loadUserData(user.id, 'userConfig');

            configData.streamName = interaction.fields.getTextInputValue('stream_name');
            configData.streamUrl = interaction.fields.getTextInputValue('stream_url');

            await saveUserData(user.id, 'userConfig', configData);

            const { selfbotClients } = require('../utils/statusSelfbot');
            const existingSelfbot = selfbotClients.get(user.id);
            if (existingSelfbot && existingSelfbot.updateConfig) {
                existingSelfbot.updateConfig(configData);
            }

            const saved = new EmbedBuilder()
                .setTitle('``꒰✅꒱`` บันทึกการตั้งค่าสตรีมแล้ว')
                .setDescription('**```ข้อมูลสถานะถูกบันทึกเรียบร้อยแล้ว```**')
                .setThumbnail(interaction.user.displayAvatarURL({ dynamic: true}))
                .setColor(SUCCESS);
            
            if (!interaction.replied && !interaction.deferred) {
                await interaction.reply({
                    embeds: [saved],
                    ephemeral: true
                });
            } else {
                await interaction.editReply({
                    embeds: [saved]
                });
            }
        }

        else if (customId === 'direct_disable_modal') {
            const token = interaction.fields.getTextInputValue('disable_token_input').trim();

            if (!interaction.deferred && !interaction.replied) {
                await interaction.deferReply({ ephemeral: true });
            }

            if (!token.includes('.') || token.length < 50) {
                const invalidToken = new EmbedBuilder()
                    .setTitle('``꒰❌꒱`` รูปแบบโทเค่นไม่ถูกต้อง')
                    .setColor(FAILED);
                return await interaction.editReply({
                    embeds: [invalidToken]
                });
            }

            try {
                await validateTokenWithRetry(token, user.id);

                const { selfbotClients } = require('../utils/statusSelfbot');
                const existingSelfbot = selfbotClients.get(user.id);

                if (!existingSelfbot) {
                    const notRunning = new EmbedBuilder()
                        .setTitle('``꒰❌꒱`` คุณไม่ได้เปิดใช้งานสถานะอยู่')
                        .setColor(FAILED);
                    return await interaction.editReply({
                        embeds: [notRunning]
                    });
                }

                await stopSelfbot(user.id);

                const success = new EmbedBuilder()
                    .setTitle('``꒰✅꒱`` ปิดใช้งานสถานะโดยตรงสำเร็จ')
                    .setColor(SUCCESS);

                await interaction.editReply({
                    embeds: [success]
                });
                console.log(`[STATUS] 🔴 สถานะสตรีมปิดใช้งานโดยตรงสำเร็จ สำหรับ USER ID: ${user.id}`)
            } catch (error) {
                const invalidToken = new EmbedBuilder()
                    .setTitle('``꒰❌꒱`` โทเค่นไม่ถูกต้อง')
                    .setDescription(`**\`\`\`${error.message}\`\`\`**`)
                    .setThumbnail(interaction.user.displayAvatarURL({ dynamic: true }))
                    .setColor(FAILED);
                await interaction.editReply({
                    embeds: [invalidToken]
                });
            }
        }
    } catch (error) {
        console.error('[STATUS] ❌ Modal Error:', error);
        
        try {
            const errorEmbed = new EmbedBuilder()
                .setTitle('``꒰❌꒱`` เกิดข้อผิดพลาด')
                .setDescription('**```ไม่สามารถดำเนินการได้ กรุณาลองใหม่อีกครั้ง```**')
                .setColor(FAILED);

            if (interaction.replied || interaction.deferred) {
                await interaction.editReply({ embeds: [errorEmbed] });
            } else {
                await interaction.reply({ embeds: [errorEmbed], ephemeral: true });
            }
        } catch (e) {
            // Ignore ถ้า error อีก
        }
    }
}

module.exports = { 
    handleStatusModals,
    showDirectDisableModal
};