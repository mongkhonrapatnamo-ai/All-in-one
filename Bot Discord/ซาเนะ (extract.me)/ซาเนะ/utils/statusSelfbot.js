// utils/statusSelfbot.js
const { Client: SelfbotClient } = require('discord.js-selfbot-v13');
const GetImage = require('./getImage');
const KeyDynamic = require('./keyDynamic');
const { loadUserData } = require('./statusData');

const selfbotClients = new Map();

async function validateTokenWithRetry(token, userId, maxRetries = 3) {
    const axios = require('axios');

    for (let attempt = 1; attempt <= maxRetries; attempt++) {
        try {
            const response = await axios.get('https://discord.com/api/v10/users/@me', {
                headers: {
                    'Authorization': token,
                    'Content-Type': 'application/json',
                    'User-Agent': 'DiscordBot (https://discord.com, 1.0.0)'
                },
                timeout: 10000
            });

            const userData = response.data;

            if (!userData.id || !userData.username) {
                throw new Error('Invalid user data received');
            }

            return userData;

        } catch (error) {
            if (error.response && (error.response.status === 401 || error.response.status === 403)) {
                throw new Error('Token ไม่ถูกต้องหรือหมดอายุ');
            }

            if (attempt === maxRetries) {
                if (error.code === 'ECONNABORTED') {
                    throw new Error('เชื่อมต่อ Discord API หมดเวลา กรุณาลองใหม่อีกครั้ง');
                } else if (error.response && error.response.status === 429) {
                    throw new Error('Discord API Rate Limited กรุณารอสักครู่แล้วลองใหม่');
                } else {
                    throw new Error('ไม่สามารถเชื่อมต่อ Discord API ได้ กรุณาตรวจสอบการเชื่อมต่ออินเทอร์เน็ต');
                }
            }

            await new Promise(resolve => setTimeout(resolve, 2000));
        }
    }
}

async function stopSelfbot(userId) {
    const selfbot = selfbotClients.get(userId);
    if (selfbot) {
        try {
            if (selfbot.statusInterval) {
                clearInterval(selfbot.statusInterval);
                selfbot.statusInterval = null;
            }

            if (selfbot.user) {
                try {
                    await selfbot.user.setPresence({
                        activities: [],
                        status: 'offline'
                    });
                } catch (presenceError) {
                    // Ignore
                }
            }

            await selfbot.destroy();
            selfbotClients.delete(userId);

        } catch (error) {
            selfbotClients.delete(userId);
        }
    }
}

async function startSelfbot(userId) {
    try {
        const tokenData = await loadUserData(userId, 'userToken');
        let configData = await loadUserData(userId, 'userConfig');

        if (!tokenData.token) {
            throw new Error('ไม่พบโทเค่น');
        }

        if (!configData.page1) {
            throw new Error('ไม่พบข้อมูลสถานะ');
        }

        await stopSelfbot(userId);

        const selfbot = new SelfbotClient();
        const getImage = new GetImage(selfbot);
        const keyDynamic = new KeyDynamic();

        let currentPage = 1;
        let statusInterval;

        selfbot.updateConfig = (newConfig) => {
            configData = { ...configData, ...newConfig };
            console.log(`[STATUS CONFIG] 🔄 อัพเดทการตั้งค่าสำหรับ USER ID: ${userId}`);
        };

        selfbot.on('ready', async () => {
            console.log(`[STATUS] 🟢 สถานะสตรีมเปิดใช้งานแล้วสำหรับ USER ID: ${userId}`);

            const updateStatus = async () => {
                try {
                    if (!selfbot.user || selfbot.readyAt === null) {
                        console.log(`[STATUS WARNING] ⚠️ ระบบสตรีมไม่พร้อมใช้งานสำหรับ USER ID: ${userId}`);
                        if (statusInterval) {
                            clearInterval(statusInterval);
                            statusInterval = null;
                        }
                        selfbotClients.delete(userId);
                        return;
                    }

                    let pageData;
                    const hasPage2 = configData.page2 && configData.page2.line1;

                    if (hasPage2) {
                        pageData = currentPage === 1 ? configData.page1 : configData.page2;
                        currentPage = currentPage === 1 ? 2 : 1;
                    } else {
                        pageData = configData.page1;
                    }

                    const processedLine1 = pageData.line1 ? keyDynamic.processText(pageData.line1) : undefined;
                    const processedLine2 = pageData.line2 ? keyDynamic.processText(pageData.line2) : undefined;
                    const processedLine3 = pageData.line3 ? keyDynamic.processText(pageData.line3) : undefined;

                    let largeImage = pageData.largeImage;
                    let smallImage = pageData.smallImage;

                    const hasLargeImage = largeImage && largeImage.trim() !== '';
                    const hasSmallImage = smallImage && smallImage.trim() !== '';

                    if (hasLargeImage || hasSmallImage) {
                        try {
                            const imageResult = await getImage.get(
                                hasLargeImage ? largeImage : null, 
                                hasSmallImage ? smallImage : null
                            );
                            largeImage = imageResult.bigImage;
                            smallImage = imageResult.smallImage;
                        } catch (error) {
                            largeImage = null;
                            smallImage = null;
                        }
                    } else {
                        largeImage = null;
                        smallImage = null;
                    }

                    const presenceButtons = [];
                    if (configData.buttons?.button1Name && configData.buttons?.button1Link) {
                        presenceButtons.push(keyDynamic.processText(configData.buttons.button1Name));
                    }
                    if (configData.buttons?.button2Name && configData.buttons?.button2Link) {
                        presenceButtons.push(keyDynamic.processText(configData.buttons.button2Name));
                    }

                    const activityData = {
                        name: configData.streamName || 'Twitch',
                        type: 1,
                        url: configData.streamUrl || 'https://twitch.tv/twitch',
                        details: processedLine1 || ' ',
                        state: processedLine2 || ' '
                    };

                    if (largeImage || smallImage || processedLine3) {
                        activityData.assets = {};

                        if (largeImage) {
                            activityData.assets.large_image = largeImage;
                        }

                        if (processedLine3) {
                            activityData.assets.large_text = processedLine3;
                        }

                        if (smallImage) {
                            activityData.assets.small_image = smallImage;
                        }
                    }

                    if (presenceButtons.length > 0) {
                        activityData.buttons = presenceButtons;
                    }

                    const presence = {
                        activities: [activityData],
                        status: 'online'
                    };

                    await selfbot.user.setPresence(presence);
                } catch (error) {
                    // Ignore
                }
            };

            await updateStatus();
            statusInterval = setInterval(updateStatus, 7000);
            selfbot.statusInterval = statusInterval;
        });

        selfbot.on('disconnect', () => {
            if (statusInterval) {
                clearInterval(statusInterval);
            }
            console.log(`[STATUS WARNING] ⚠️ สถานะสตรีมขาดการเชื่อมต่อสำหรับ USER ID: ${userId}`);
        });

        selfbot.on('error', (error) => {
            if (error.code === 40001 || error.code === 40002 || error.code === 40003 || 
                error.message.includes('Unauthorized') || error.message.includes('Invalid token') ||
                error.message.includes('401') || error.message.includes('403')) {

                console.log(`[STATUS AUTH ERROR] 🚨 Auth error สำหรับ USER ID: ${userId} - โทเค่นโดนรีเซ็ต`);

                if (statusInterval) {
                    clearInterval(statusInterval);
                    statusInterval = null;
                }

                selfbotClients.delete(userId);

                try {
                    selfbot.destroy();
                } catch (destroyError) {
                    // Ignore
                }

                return;
            }
        });

        await selfbot.login(tokenData.token);
        selfbotClients.set(userId, selfbot);

        return true;
    } catch (error) {
        console.error(`[STATUS ERROR] ❌ ไม่สามารถเปิดใช้งานสถานะสำหรับ USER ID: ${userId}`);
        return false;
    }
}

module.exports = {
    selfbotClients,
    validateTokenWithRetry,
    stopSelfbot,
    startSelfbot
};