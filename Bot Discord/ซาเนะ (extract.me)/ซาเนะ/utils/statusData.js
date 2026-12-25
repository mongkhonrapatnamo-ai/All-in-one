// utils/statusData.js
const fs = require('fs').promises;
const path = require('path');

function getDefaultStatusSettings() {
    return {
        page1: {
            line1: '꒰ time:t ꒱ ✦ ꒰ date:n ꒱',
            line2: '【 𝟏 / 𝟐 】👒ꔛ☆★☆★☆★☆★ꔛ',
            line3: '⋆꒰ 🌡️ temp:c °𝐂 ꒱ εїз ꒰🍃 ping:ms 𝗸𝗺/𝘀 ꒱⋆',
            largeImage: 'https://i.ibb.co/bMTskyck/3e9e158f-4701-4fac-8e9e-c2b16188a21f.gif',
            smallImage: 'https://i.ibb.co/bMTskyck/3e9e158f-4701-4fac-8e9e-c2b16188a21f.gif'
        },
        page2: {
            line1: '꒰ day:th ꒱ ✦ ꒰ day:eg ꒱',
            line2: '【 𝟐 / 𝟐 】👒ꔛ★☆★☆★☆★☆ꔛ',
            line3: '⋆꒰ 🌡️ temp:c °𝐂 ꒱ εїз ꒰🍃 ping:ms 𝗸𝗺/𝘀 ꒱⋆',
            largeImage: 'https://i.ibb.co/bMTskyck/3e9e158f-4701-4fac-8e9e-c2b16188a21f.gif',
            smallImage: 'https://i.ibb.co/bMTskyck/3e9e158f-4701-4fac-8e9e-c2b16188a21f.gif'
        },
        streamName: 'Twitch',
        streamUrl: 'https://twitch.tv/twitch'
    };
}

async function loadUserData(userId, type) {
    try {
        const folderPath = path.join('./data/status', type);
        const filePath = path.join(folderPath, `${type}_${userId}.json`);
        const data = await fs.readFile(filePath, 'utf8');
        return JSON.parse(data);
    } catch (error) {
        return {};
    }
}

async function saveUserData(userId, type, data) {
    try {
        const folderPath = path.join('./data/status', type);
        await fs.mkdir(folderPath, { recursive: true });
        const filePath = path.join(folderPath, `${type}_${userId}.json`);
        await fs.writeFile(filePath, JSON.stringify(data, null, 2), 'utf8');
    } catch (error) {
        console.error('[STATUS ERROR] ❌ ไม่สามารถบันทึกข้อมูลได้');
    }
}

module.exports = {
    getDefaultStatusSettings,
    loadUserData,
    saveUserData
};