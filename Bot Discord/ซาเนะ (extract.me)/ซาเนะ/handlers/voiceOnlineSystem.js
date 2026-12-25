// handlers/voiceOnlineSystem.js - แก้ Unknown Interaction + WebSocket
const { EmbedBuilder, ActionRowBuilder, ButtonBuilder, ButtonStyle, StringSelectMenuBuilder, SlashCommandBuilder, ModalBuilder, TextInputBuilder, TextInputStyle, ChannelType } = require('discord.js');
const fs = require('fs');
const path = require('path');
const WebSocket = require('ws');

const dataDir = './data/voiceOnline';
const activeVoiceConnections = new Map();
const reconnectTimers = new Map();
const voiceReconnectData = new Map();

// Interaction timeout
const INTERACTION_TIMEOUT = 2 * 60 * 1000; // 2 นาที

if (!fs.existsSync(dataDir)) {
    fs.mkdirSync(dataDir, { recursive: true });
}

// ============= UI Functions =============
function createMainEmbed() {
    const embed = new EmbedBuilder()
        .setTitle('<a:Ribbon_Green:1387150881992216628> : ระบบออนช่องเสียง Discord')
        .setColor(0x66FF66)
        .setDescription(`
**╭・<a:greenpoofheart:1387148116591120568> : ตั้งค่าข้อมูลการออนช่องเสียง
︱・<a:green_butterfly:1387145825607745628> : จัดการการออนช่องเสียง
╰・<a:green_wand:1387150750865555507> : กด เริ่มออน เพื่อเริ่มออนช่องเสียง**
`)
        .setImage('https://cdn.discordapp.com/attachments/1373361712123740405/1407015471261159586/Register_-_Login.gif')
        .setFooter({
            text: `・ระบบออนช่องเสียง Discord`, 
            iconURL: 'https://img.icons8.com/dusk/64/furry-discord.png'
        });

    const buttonRow = new ActionRowBuilder()
        .addComponents(
            new ButtonBuilder()
                .setCustomId('manage_voice')
                .setLabel('꒰ จัดการออนช่องเสียง ꒱')
                .setStyle(ButtonStyle.Success)
                .setEmoji('<a:Ribbon_Green:1387150881992216628>'),
            new ButtonBuilder()
                .setCustomId('setup_voice_config')
                .setLabel('꒰ ตั้งค่าข้อมูล ꒱')
                .setStyle(ButtonStyle.Primary)
                .setEmoji('<a:greenpoofheart:1387148116591120568>')
        );

    const selectRow = new ActionRowBuilder()
        .addComponents(
            new StringSelectMenuBuilder()
                .setCustomId('voice_options')
                .setPlaceholder('[ 💬 เลือกตัวเลือกเพิ่มเติม ]')
                .addOptions([
                    {
                        label: '>>> ล้างข้อมูลทั้งหมดของคุณ <<<',
                        description: 'ลบข้อมูลการตั้งค่าทั้งหมดของคุณ',
                        value: 'clear_data',
                        emoji: '🔴'
                    },
                    {
                        label: 'ล้างตัวเลือกใหม่',
                        value: 'refresh_selection',
                        emoji: '🔄'
                    }
                ])
        );

    return { embeds: [embed], components: [selectRow, buttonRow] };
}

function createVoiceManagementUI(userId, user) {
    const isConnected = activeVoiceConnections.has(userId);
    
    const embed = new EmbedBuilder()
        .setTitle('<a:greenpoofheart:1387148116591120568> : จัดการออนช่องเสียง')
        .setDescription(
            `**\`\`\`สถานะปัจจุบัน: ${isConnected ? '✅ เชื่อมต่ออยู่' : '❌ ไม่ได้เชื่อมต่อ'}\`\`\`**`
        )
        .setColor(isConnected ? 0x00FF00 : 0xFF0000)
        .setThumbnail(user.displayAvatarURL({ dynamic: true }))
        .setImage('https://cdn.discordapp.com/attachments/1373550875435470869/1387011628993744959/animated-line-image-0124.gif');

    const row = new ActionRowBuilder()
        .addComponents(
            new ButtonBuilder()
                .setCustomId('start_voice')
                .setLabel('꒰ เริ่มออน ꒱')
                .setStyle(ButtonStyle.Success)
                .setEmoji('🟢')
                .setDisabled(isConnected),
            new ButtonBuilder()
                .setCustomId('stop_voice')
                .setLabel('꒰ หยุดออน ꒱')
                .setStyle(ButtonStyle.Danger)
                .setEmoji('🔴')
                .setDisabled(!isConnected)
        );

    return { embeds: [embed], components: [row] };
}

function createLoadingUI(user) {
    const embed = new EmbedBuilder()
        .setTitle('<a:greenpoofheart:1387148116591120568> : จัดการออนช่องเสียง')
        .setDescription('**```สถานะปัจจุบัน: 🔄 กำลังเชื่อมต่อ...```**')
        .setColor(0xFFFF00)
        .setThumbnail(user.displayAvatarURL({ dynamic: true }))
        .setImage('https://cdn.discordapp.com/attachments/1373550875435470869/1387011628993744959/animated-line-image-0124.gif');
    
    const row = new ActionRowBuilder()
        .addComponents(
            new ButtonBuilder()
                .setCustomId('start_voice')
                .setLabel('꒰ เริ่มออน ꒱')
                .setStyle(ButtonStyle.Success)
                .setEmoji('🟢')
                .setDisabled(true),
            new ButtonBuilder()
                .setCustomId('stop_voice')
                .setLabel('꒰ หยุดออน ꒱')
                .setStyle(ButtonStyle.Danger)
                .setEmoji('🔴')
                .setDisabled(true)
        );

    return { embeds: [embed], components: [row] };
}

// ============= Data Functions =============
function getUserConfig(userId) {
    const configPath = path.join(dataDir, `userConfig_${userId}.json`);
    if (!fs.existsSync(configPath)) {
        return null;
    }
    try {
        const data = fs.readFileSync(configPath, 'utf8');
        return JSON.parse(data);
    } catch (error) {
        console.error(`[VOICE ONLINE] ❌ Error reading user config for ${userId}:`, error);
        return null;
    }
}

function saveUserConfig(userId, config) {
    const configPath = path.join(dataDir, `userConfig_${userId}.json`);
    try {
        fs.writeFileSync(configPath, JSON.stringify(config, null, 2));
        return true;
    } catch (error) {
        console.error(`[VOICE ONLINE] ❌ Error saving user config for ${userId}:`, error);
        return false;
    }
}

function clearUserData(userId) {
    const configPath = path.join(dataDir, `userConfig_${userId}.json`);
    try {
        if (fs.existsSync(configPath)) {
            fs.unlinkSync(configPath);
            return true;
        }
        return false;
    } catch (error) {
        console.error(`[VOICE ONLINE] ❌ Error clearing user data for ${userId}:`, error);
        return false;
    }
}

async function validateDiscordToken(token) {
    try {
        if (!token || typeof token !== 'string') {
            return { valid: false, error: 'โทเค่นไม่ถูกต้อง' };
        }

        const tokenPattern = /^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/;
        if (!tokenPattern.test(token) || token.length < 50) {
            return { valid: false, error: 'รูปแบบโทเค่นไม่ถูกต้อง' };
        }

        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 10000);

        const response = await fetch('https://discord.com/api/v10/users/@me', {
            headers: {
                'Authorization': token,
                'Content-Type': 'application/json'
            },
            signal: controller.signal
        });

        clearTimeout(timeout);

        if (response.status === 200) {
            const userData = await response.json();
            return { 
                valid: true, 
                username: userData.username,
                id: userData.id
            };
        } else {
            return { valid: false, error: 'โทเค่นไม่ถูกต้องหรือหมดอายุ' };
        }
    } catch (error) {
        if (error.name === 'AbortError') {
            return { valid: false, error: 'การตรวจสอบโทเค่นใช้เวลานานเกินไป' };
        }
        return { valid: false, error: 'ไม่สามารถตรวจสอบโทเค่นได้' };
    }
}

// ============= Voice Connection Functions =============
function createVoiceConnection(userId, userConfig) {
    return new Promise((resolve, reject) => {
        const maxTimeout = 15000;
        const { userToken, serverId, voiceChannelId, selfDeaf, selfMute } = userConfig;

        if (activeVoiceConnections.has(userId)) {
            const oldWs = activeVoiceConnections.get(userId);
            try {
                oldWs.close();
            } catch (e) {
                console.warn('[VOICE ONLINE] Warning closing old connection:', e);
            }
            activeVoiceConnections.delete(userId);
        }

        let ws;
        try {
            ws = new WebSocket('wss://gateway.discord.gg/?v=10&encoding=json');
        } catch (error) {
            reject(new Error('ไม่สามารถสร้าง WebSocket ได้'));
            return;
        }

        let heartbeatInterval;
        let isAuthenticated = false;
        let lastHeartbeatAck = Date.now();
        let hasResolved = false;

        const connectionTimeout = setTimeout(() => {
            if (!hasResolved) {
                console.log(`[VOICE ONLINE] ⏰ Connection timeout for user ${userId}`);
                ws.close();
                reject(new Error('Connection timeout'));
            }
        }, maxTimeout);

        ws.on('open', () => {
            console.log(`[VOICE ONLINE] 🔗 เปิด WebSocket สำหรับผู้ใช้ ${userId}`);
        });

        ws.on('message', (data) => {
            try {
                const message = JSON.parse(data);
                const { op, d, t } = message;

                if (op === 11) {
                    lastHeartbeatAck = Date.now();
                }

                if (op === 10) {
                    clearTimeout(connectionTimeout);
                    heartbeatInterval = setInterval(() => {
                        if (ws.readyState === WebSocket.OPEN) {
                            ws.send(JSON.stringify({ op: 1, d: null }));
                            
                            // เช็ค heartbeat timeout
                            if (Date.now() - lastHeartbeatAck > d.heartbeat_interval * 2) {
                                console.warn(`[VOICE ONLINE] ⚠️ Heartbeat timeout for user ${userId}`);
                                ws.close();
                            }
                        }
                    }, d.heartbeat_interval);

                    ws.send(JSON.stringify({
                        op: 2,
                        d: {
                            token: userToken,
                            properties: {
                                $os: 'linux',
                                $browser: 'discord.js',
                                $device: 'discord.js'
                            },
                            intents: 1 << 7
                        }
                    }));
                }

                if (op === 0 && t === 'READY') {
                    isAuthenticated = true;
                    console.log(`[VOICE ONLINE] ✅ ยืนยันตัวตนสำเร็จสำหรับผู้ใช้ ${userId}`);

                    voiceReconnectData.set(userId, userConfig);

                    ws.send(JSON.stringify({
                        op: 4,
                        d: {
                            guild_id: serverId,
                            channel_id: voiceChannelId,
                            self_mute: selfMute === 'true',
                            self_deaf: selfDeaf === 'true'
                        }
                    }));

                    if (!hasResolved) {
                        hasResolved = true;
                        resolve(ws);
                    }
                }

                if (op === 9) {
                    console.error(`[VOICE ONLINE] ❌ เซสชั่นไม่ถูกต้องสำหรับผู้ใช้ ${userId}`);
                    ws.close();
                    if (!hasResolved) {
                        hasResolved = true;
                        reject(new Error('Token ไม่ถูกต้องหรือหมดอายุ'));
                    }
                }

            } catch (error) {
                console.error(`[VOICE ONLINE] ❌ Error parsing message for user ${userId}:`, error);
            }
        });

        ws.on('close', (code, reason) => {
            clearTimeout(connectionTimeout);
            if (heartbeatInterval) clearInterval(heartbeatInterval);

            console.log(`[VOICE ONLINE] ❌ การเชื่อมต่อปิดสำหรับผู้ใช้ ${userId} - Code: ${code}`);
            activeVoiceConnections.delete(userId);

            if ((code === 1000 || code === 1001 || code === 1005 || code === 1006) && 
                isAuthenticated && voiceReconnectData.has(userId)) {
                console.log(`[VOICE ONLINE] 🔄 กำลังเชื่อมต่อใหม่สำหรับผู้ใช้ ${userId}`);
                scheduleVoiceReconnect(userId, userConfig);
            } else if (!isAuthenticated && code !== 4004 && !hasResolved) {
                hasResolved = true;
                reject(new Error(`การเชื่อมต่อปิด - Code: ${code}`));
            }
        });

        ws.on('error', (error) => {
            clearTimeout(connectionTimeout);
            console.error(`[VOICE ONLINE] ❌ WebSocket error for user ${userId}:`, error);
            if (!hasResolved) {
                hasResolved = true;
                reject(error);
            }
        });

        activeVoiceConnections.set(userId, ws);
    });
}

function scheduleVoiceReconnect(userId, userConfig, delay = 5000) {
    if (reconnectTimers.has(userId)) {
        clearTimeout(reconnectTimers.get(userId));
    }

    const timer = setTimeout(async () => {
        if (!activeVoiceConnections.has(userId) && voiceReconnectData.has(userId)) {
            const validation = await validateDiscordToken(userConfig.userToken);

            if (!validation.valid) {
                console.log(`[VOICE ONLINE] 🚫 การเชื่อมต่อใหม่ล้มเหลวสำหรับผู้ใช้ ${userId}: ${validation.error}`);
                voiceReconnectData.delete(userId);
                reconnectTimers.delete(userId);
                return;
            }

            try {
                await createVoiceConnection(userId, userConfig);
                console.log(`[VOICE ONLINE] ✅ เชื่อมต่อใหม่สำเร็จสำหรับผู้ใช้ ${userId}`);
            } catch (error) {
                console.error(`[VOICE ONLINE] ❌ การเชื่อมต่อใหม่ล้มเหลวสำหรับผู้ใช้ ${userId}:`, error);
                scheduleVoiceReconnect(userId, userConfig, Math.min(delay * 2, 60000));
            }
        }
        reconnectTimers.delete(userId);
    }, delay);

    reconnectTimers.set(userId, timer);
}

function stopVoiceConnection(userId) {
    if (activeVoiceConnections.has(userId)) {
        const ws = activeVoiceConnections.get(userId);
        try {
            ws.close();
        } catch (e) {
            console.warn('[VOICE ONLINE] Warning closing connection:', e);
        }
        activeVoiceConnections.delete(userId);
    }

    if (reconnectTimers.has(userId)) {
        clearTimeout(reconnectTimers.get(userId));
        reconnectTimers.delete(userId);
    }
    
    voiceReconnectData.delete(userId);
}

// ============= Command & Interaction Handlers =============
function registerVoiceOnlineCommands() {
    const commands = [
        new SlashCommandBuilder()
            .setName('setup_voice_online')
            .setDescription('🌿 ตั้งค่าเมนูออนช่องเสียง')
            .addChannelOption(option =>
                option
                    .setName('channel')
                    .setDescription('☘️ เลือกช่องที่ต้องการส่งเมนูตั้งค่านี้')
                    .setRequired(true)
                    .addChannelTypes(ChannelType.GuildText)
            )
    ];

    return commands;
}

async function handleVoiceOnlineInteraction(interaction) {
    try {
        // เช็ค interaction timeout
        if (interaction.createdTimestamp < Date.now() - INTERACTION_TIMEOUT) {
            console.log('[VOICE ONLINE] ⚠️ Interaction expired');
            return;
        }

        const userId = interaction.user.id;

        // Handle Command
        if (interaction.isCommand() && interaction.commandName === 'setup_voice_online') {
            if (!interaction.member.permissions.has('Administrator')) {
                return interaction.reply({ 
                    content: '# `❌ คุณไม่มีสิทธิ์ใช้คำสั่งนี้`', 
                    ephemeral: true 
                });
            }

            const channel = interaction.options.getChannel('channel');
            const mainUI = createMainEmbed();

            await channel.send(mainUI);
            await interaction.reply({
                content: '`✅ ส่งเมนูไปที่ช่องแล้ว`',
                ephemeral: true
            });
            return;
        }

        // Handle Buttons
        if (interaction.isButton()) {
            const { customId } = interaction;

            if (customId === 'setup_voice_config') {
                const userConfig = getUserConfig(userId);

                const modal = new ModalBuilder()
                    .setCustomId('voice_config_modal')
                    .setTitle('ตั้งค่าข้อมูลของคุณก่อนใช้งาน');

                const userTokenInput = new TextInputBuilder()
                    .setCustomId('userToken')
                    .setLabel('User Token')
                    .setPlaceholder('ใส่โทเค่นของคุณ (จำกัด 1 โทเค่น)')
                    .setStyle(TextInputStyle.Short)
                    .setValue(userConfig?.userToken || '')
                    .setRequired(true);

                const serverIdInput = new TextInputBuilder()
                    .setCustomId('serverId')
                    .setLabel('Server ID')
                    .setPlaceholder('ใส่ไอดีเซิฟเวอร์')
                    .setStyle(TextInputStyle.Short)
                    .setValue(userConfig?.serverId || '')
                    .setRequired(true);

                const voiceChannelIdInput = new TextInputBuilder()
                    .setCustomId('voiceChannelId')
                    .setLabel('Voice Channel ID')
                    .setPlaceholder('ใส่ไอดีช่องเสียง')
                    .setStyle(TextInputStyle.Short)
                    .setValue(userConfig?.voiceChannelId || '')
                    .setRequired(true);

                const selfDeafInput = new TextInputBuilder()
                    .setCustomId('selfDeaf')
                    .setLabel('ปิดหูไหม (true/false)')
                    .setPlaceholder('true คือ ปิด')
                    .setStyle(TextInputStyle.Short)
                    .setValue(userConfig?.selfDeaf || 'true')
                    .setRequired(true);

                const selfMuteInput = new TextInputBuilder()
                    .setCustomId('selfMute')
                    .setLabel('ปิดไมค์ไหม (true/false)')
                    .setPlaceholder('false คือ เปิด')
                    .setStyle(TextInputStyle.Short)
                    .setValue(userConfig?.selfMute || 'false')
                    .setRequired(true);

                modal.addComponents(
                    new ActionRowBuilder().addComponents(userTokenInput),
                    new ActionRowBuilder().addComponents(serverIdInput),
                    new ActionRowBuilder().addComponents(voiceChannelIdInput),
                    new ActionRowBuilder().addComponents(selfDeafInput),
                    new ActionRowBuilder().addComponents(selfMuteInput)
                );

                await interaction.showModal(modal);
                return;
            }

            if (customId === 'manage_voice') {
                const userConfig = getUserConfig(userId);

                if (!userConfig) {
                    return interaction.reply({ 
                        content: '# `❌ กรุณาตั้งค่าข้อมูลก่อนใช้งาน`', 
                        ephemeral: true 
                    });
                }

                const uiData = createVoiceManagementUI(userId, interaction.user);
                await interaction.reply({ ...uiData, ephemeral: true });
                return;
            }

            if (customId === 'start_voice') {
                const userConfig = getUserConfig(userId);

                if (!userConfig) {
                    return interaction.reply({ 
                        content: '# `❌ กรุณาตั้งค่าข้อมูลก่อนใช้งาน`', 
                        ephemeral: true 
                    });
                }

                if (activeVoiceConnections.has(userId)) {
                    return interaction.reply({ 
                        content: '# `❌ คุณกำลังเชื่อมต่ออยู่แล้ว`', 
                        ephemeral: true 
                    });
                }

                const loadingUI = createLoadingUI(interaction.user);
                await interaction.update(loadingUI);

                try {
                    await createVoiceConnection(userId, userConfig);

                    const successUI = createVoiceManagementUI(userId, interaction.user);
                    await interaction.editReply(successUI);
                } catch (error) {
                    console.error(`[VOICE ONLINE] ❌ เกิดข้อผิดพลาดในการเริ่มเสียงสำหรับผู้ใช้ ${userId}:`, error);

                    const errorUI = createVoiceManagementUI(userId, interaction.user);
                    await interaction.editReply(errorUI);
                }
                return;
            }

            if (customId === 'stop_voice') {
                if (!activeVoiceConnections.has(userId)) {
                    return interaction.reply({ 
                        content: '# `❌ คุณไม่ได้เชื่อมต่ออยู่`', 
                        ephemeral: true 
                    });
                }

                stopVoiceConnection(userId);

                const stoppedUI = createVoiceManagementUI(userId, interaction.user);
                await interaction.update(stoppedUI);
                return;
            }
        }

        // Handle Select Menu
        if (interaction.isStringSelectMenu() && interaction.customId === 'voice_options') {
            const selectedValue = interaction.values[0];

            if (selectedValue === 'clear_data') {
                const userConfig = getUserConfig(userId);
                
                if (!userConfig) {
                    return interaction.reply({
                        content: '# `❌ ไม่พบข้อมูลที่จะลบ`',
                        ephemeral: true
                    });
                }

                stopVoiceConnection(userId);
                
                const success = clearUserData(userId);
                
                if (success) {
                    await interaction.reply({
                        content: '# `✅ ลบข้อมูลทั้งหมดเรียบร้อยแล้ว`',
                        ephemeral: true
                    });
                } else {
                    await interaction.reply({
                        content: '# `❌ เกิดข้อผิดพลาดในการลบข้อมูล`',
                        ephemeral: true
                    });
                }
                return;
            }

            if (selectedValue === 'refresh_selection') {
                const mainUI = createMainEmbed();
                await interaction.update(mainUI);
                return;
            }
        }

        // Handle Modal Submit
        if (interaction.isModalSubmit() && interaction.customId === 'voice_config_modal') {
            await interaction.deferReply({ ephemeral: true });

            const userToken = interaction.fields.getTextInputValue('userToken');
            const serverId = interaction.fields.getTextInputValue('serverId');
            const voiceChannelId = interaction.fields.getTextInputValue('voiceChannelId');
            const selfDeaf = interaction.fields.getTextInputValue('selfDeaf');
            const selfMute = interaction.fields.getTextInputValue('selfMute');

            if (!['true', 'false'].includes(selfDeaf.toLowerCase()) || !['true', 'false'].includes(selfMute.toLowerCase())) {
                return interaction.editReply({ 
                    content: '# `❌ กรุณากรอก true หรือ false เท่านั้น`'
                });
            }

            const validation = await validateDiscordToken(userToken);
            if (!validation.valid) {
                return interaction.editReply({ 
                    content: `# \`❌ โทเค่นไม่ถูกต้อง: ${validation.error}\``
                });
            }

            const config = {
                userToken,
                serverId,
                voiceChannelId,
                selfDeaf: selfDeaf.toLowerCase(),
                selfMute: selfMute.toLowerCase()
            };

            if (saveUserConfig(userId, config)) {
                await interaction.editReply({ 
                    content: '# `✅ บันทึกข้อมูลสำเร็จ`'
                });
            } else {
                await interaction.editReply({ 
                    content: '# `❌ ไม่สามารถบันทึกข้อมูลได้`'
                });
            }
            return;
        }
    } catch (error) {
        console.error('[VOICE ONLINE] ❌ Error in interaction handler:', error);
        
        try {
            if (!interaction.replied && !interaction.deferred) {
                await interaction.reply({
                    content: '# `❌ เกิดข้อผิดพลาดในการประมวลผล`',
                    ephemeral: true
                }).catch(() => {});
            }
        } catch (e) {
            console.error('[VOICE ONLINE] Failed to send error message:', e);
        }
    }
}

function registerVoiceOnlineSystem(client) {
    console.log('[VOICE ONLINE] 🌿 กำลังโหลดระบบออนช่องเสียง...');
    
    client.on('interactionCreate', async (interaction) => {
        try {
            if (interaction.isCommand() && interaction.commandName === 'setup_voice_online') {
                await handleVoiceOnlineInteraction(interaction);
            } else if (interaction.isButton() && 
                       ['setup_voice_config', 'manage_voice', 'start_voice', 'stop_voice'].includes(interaction.customId)) {
                await handleVoiceOnlineInteraction(interaction);
            } else if (interaction.isStringSelectMenu() && interaction.customId === 'voice_options') {
                await handleVoiceOnlineInteraction(interaction);
            } else if (interaction.isModalSubmit() && interaction.customId === 'voice_config_modal') {
                await handleVoiceOnlineInteraction(interaction);
            }
        } catch (error) {
            console.error('[VOICE ONLINE] ❌ Event handler error:', error);
        }
    });

    console.log('[VOICE ONLINE] ✅ ระบบออนช่องเสียงพร้อมใช้งาน');
    
    return registerVoiceOnlineCommands();
}

module.exports = { 
    registerVoiceOnlineSystem,
    registerVoiceOnlineCommands,
    activeVoiceConnections
};