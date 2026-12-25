// handlers/statusButtons.js
const { EmbedBuilder, ActionRowBuilder, ModalBuilder, TextInputBuilder, TextInputStyle } = require('discord.js');
const { stopSelfbot } = require('../utils/statusSelfbot');
const { loadUserData, getDefaultStatusSettings } = require('../utils/statusData');

const SUCCESS = '#00ff00';
const FAILED = '#ff0000';

async function handleStatusButtons(interaction, UI) {
    const { customId, user } = interaction;

    try {
        if (customId === 'status_menu') {
            await interaction.deferReply({ ephemeral: true });
            const embed = new EmbedBuilder()
                .setTitle("``⚙️`` ตั้งค่าสตรีมมิ่งบนโปรไฟล์")
                .addFields(
                    { name: "``✅`` ตั้งข้อมูล", value: "**```ใส่โทเค่นเพื่อเริ่มใช้งาน```**", inline: true },
                    { name: "``💬`` ชื่อสถานะ", value: "**```ข้อความสลับหน้า```**", inline: true },
                    { name: "``📖`` เพิ่มรูปภาพ", value: "**```รูปภาพสลับหน้า```**", inline: true },
                    { name: "``🔥`` ตั้งค่าปุ่มสตรีม", value: "**```ชื่อปุ่มและลิงก์```**", inline: true },
                    { name: "``🟣`` ตั้งลิงค์สตรีม", value: "**```URL การสตรีม```**", inline: true }
                )
                .setColor("#FFD700");

            const components = UI.statusMenuButtons();

            await interaction.editReply({
                embeds: [embed],
                components: components,
                ephemeral: true
            });
        }

        else if (customId === 'disable_status') {
            await interaction.deferReply({ ephemeral: true });

            const { selfbotClients } = require('../utils/statusSelfbot');
            const selfbot = selfbotClients.get(user.id);

            if (!selfbot) {
                const notEnable = new EmbedBuilder()
                    .setTitle('``꒰❌꒱`` คุณยังไม่ได้เปิดใช้งานสถานะ')
                    .setColor(FAILED);
                await interaction.editReply({
                    embeds: [notEnable]
                });
                return;
            }

            await stopSelfbot(user.id);
            const disabled = new EmbedBuilder()
                .setTitle('``꒰✅꒱`` ปิดการใช้งานสถานะแล้ว')
                .setColor(SUCCESS);
            await interaction.editReply({
                embeds: [disabled]
            });
            console.log(`[STATUS] 🔴 สถานะสตรีมปิดใช้งานแล้วสำหรับ USER ID: ${user.id}`)
        }

        else if (customId === 'set_token') {
            const modal = new ModalBuilder()
                .setCustomId('token_modal')
                .setTitle('ตั้งค่าโทเค่น');

            const tokenInput = new TextInputBuilder()
                .setCustomId('token_input')
                .setLabel('โทเค่นผู้ใช้งาน')
                .setStyle(TextInputStyle.Short)
                .setPlaceholder('TOKEN ควรเก็บเป็นความลับรู้เพียงคุณเท่านั้น')
                .setRequired(true);

            const tokenData = await loadUserData(user.id, 'userToken');
            if (tokenData.token) {
                tokenInput.setValue(tokenData.token);
            }

            modal.addComponents(new ActionRowBuilder().addComponents(tokenInput));
            await interaction.showModal(modal);
        }

        else if (customId === 'set_status_page1' || customId === 'set_status_page2') {
            const isPage1 = customId === 'set_status_page1';

            const modal = new ModalBuilder()
                .setCustomId(isPage1 ? 'status_page1_modal' : 'status_page2_modal')
                .setTitle(isPage1 ? 'ตั้งสถานะหน้าแรก' : 'ตั้งสถานะหน้าสอง');

            const configData = await loadUserData(user.id, 'userConfig');
            const pageData = isPage1 ? (configData.page1 || {}) : (configData.page2 || {});

            const defaultSettings = getDefaultStatusSettings();
            const currentPage = isPage1 ? 'page1' : 'page2';
            const defaults = defaultSettings[currentPage];

            const line1 = new TextInputBuilder()
                .setCustomId('line1')
                .setLabel('บรรทัดแรก')
                .setStyle(TextInputStyle.Short)
                .setPlaceholder('-')
                .setValue(pageData.line1 || defaults.line1)
                .setRequired(false);

            const line2 = new TextInputBuilder()
                .setCustomId('line2')
                .setLabel('บรรทัดสอง')
                .setStyle(TextInputStyle.Short)
                .setPlaceholder('-')
                .setValue(pageData.line2 || defaults.line2)
                .setRequired(false);

            const line3 = new TextInputBuilder()
                .setCustomId('line3')
                .setLabel('บรรทัดสาม')
                .setStyle(TextInputStyle.Short)
                .setPlaceholder('-')
                .setValue(pageData.line3 || defaults.line3)
                .setRequired(false);

            const largeImage = new TextInputBuilder()
                .setCustomId('large_image')
                .setLabel('ภาพใหญ่')
                .setStyle(TextInputStyle.Short)
                .setPlaceholder('-')
                .setValue(pageData.largeImage || defaults.largeImage)
                .setRequired(false);

            const smallImage = new TextInputBuilder()
                .setCustomId('small_image')
                .setLabel('ภาพเล็ก')
                .setStyle(TextInputStyle.Short)
                .setPlaceholder('-')
                .setValue(pageData.smallImage || defaults.smallImage)
                .setRequired(false);

            modal.addComponents(
                new ActionRowBuilder().addComponents(line1),
                new ActionRowBuilder().addComponents(line2),
                new ActionRowBuilder().addComponents(line3),
                new ActionRowBuilder().addComponents(largeImage),
                new ActionRowBuilder().addComponents(smallImage)
            );

            await interaction.showModal(modal);
        }

        else if (customId === 'set_buttons') {
            const modal = new ModalBuilder()
                .setCustomId('buttons_modal')
                .setTitle('ตั้งค่าปุ่มกดสถานะ');

            const configData = await loadUserData(user.id, 'userConfig');
            const buttons = configData.buttons || {};

            const button1Name = new TextInputBuilder()
                .setCustomId('button1_name')
                .setLabel('ชื่อปุ่ม 1')
                .setStyle(TextInputStyle.Short)
                .setPlaceholder('ชื่อปุ่มแรก')
                .setValue(buttons.button1Name || '')
                .setRequired(false);

            const button1Link = new TextInputBuilder()
                .setCustomId('button1_link')
                .setLabel('ลิงค์ปุ่ม 1')
                .setStyle(TextInputStyle.Short)
                .setPlaceholder('https://example.com')
                .setValue(buttons.button1Link || '')
                .setRequired(false);

            const button2Name = new TextInputBuilder()
                .setCustomId('button2_name')
                .setLabel('ชื่อปุ่ม 2')
                .setStyle(TextInputStyle.Short)
                .setPlaceholder('ชื่อปุ่มสอง')
                .setValue(buttons.button2Name || '')
                .setRequired(false);

            const button2Link = new TextInputBuilder()
                .setCustomId('button2_link')
                .setLabel('ลิงค์ปุ่ม 2')
                .setStyle(TextInputStyle.Short)
                .setPlaceholder('https://example.com')
                .setValue(buttons.button2Link || '')
                .setRequired(false);

            modal.addComponents(
                new ActionRowBuilder().addComponents(button1Name),
                new ActionRowBuilder().addComponents(button1Link),
                new ActionRowBuilder().addComponents(button2Name),
                new ActionRowBuilder().addComponents(button2Link)
            );

            await interaction.showModal(modal);
        }

        else if (customId === 'set_stream') {
            const modal = new ModalBuilder()
                .setCustomId('stream_modal')
                .setTitle('ตั้งค่าลิงค์สตรีม');

            const configData = await loadUserData(user.id, 'userConfig');

            const streamName = new TextInputBuilder()
                .setCustomId('stream_name')
                .setLabel('ชื่อสตรีม')
                .setStyle(TextInputStyle.Short)
                .setPlaceholder('ชื่อสตรีมของคุณ')
                .setValue(configData.streamName || 'Twitch')
                .setRequired(false);

            const streamUrl = new TextInputBuilder()
                .setCustomId('stream_url')
                .setLabel('URL สตรีม')
                .setStyle(TextInputStyle.Short)
                .setPlaceholder('https://twitch.tv/username')
                .setValue(configData.streamUrl || 'https://twitch.tv/twitch')
                .setRequired(false);

            modal.addComponents(
                new ActionRowBuilder().addComponents(streamName),
                new ActionRowBuilder().addComponents(streamUrl)
            );

            await interaction.showModal(modal);
        }
    } catch (error) {
        console.error('[STATUS] ❌ Button Error:', error);
        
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
            // Ignore
        }
    }
}

module.exports = { handleStatusButtons };