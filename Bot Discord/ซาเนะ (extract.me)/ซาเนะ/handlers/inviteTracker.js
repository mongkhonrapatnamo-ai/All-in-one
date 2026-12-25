// handlers/inviteTracker.js
const { EmbedBuilder, Events, AuditLogEvent } = require('discord.js');
const fs = require('fs').promises;
const path = require('path');

// เก็บข้อมูล invites ของแต่ละเซิร์ฟเวอร์
const inviteCache = new Map();

// โหลด log channels
async function loadLogChannels() {
    try {
        const data = await fs.readFile(path.join('config', 'log_channels.json'), 'utf8');
        return JSON.parse(data);
    } catch (error) {
        console.log('[INVITE] ⚠️ ไม่พบไฟล์ log_channels.json');
        return {};
    }
}

// หา log channel ของเซิร์ฟเวอร์
async function getLogChannel(guild) {
    const logChannels = await loadLogChannels();
    const channelId = logChannels[guild.id];
    
    if (channelId) {
        const channel = guild.channels.cache.get(channelId);
        if (channel) return channel;
    }
    
    // ถ้าไม่มีใน config ให้ลองหาห้อง "🛡️┃ซาเนะ-ล็อก"
    const logChannel = guild.channels.cache.find(
        ch => ch.name === '🛡️┃ซาเนะ-ล็อก' && ch.isTextBased()
    );
    
    return logChannel || null;
}

// สร้าง Embed สวยๆ
function createInviteEmbed(member, inviter, inviteCode, inviteUses) {
    const embed = new EmbedBuilder()
        .setAuthor({
            name: 'ระบบติดตามคำเชิญ',
            iconURL: member.guild.iconURL({ dynamic: true })
        })
        .setTitle('👥 มีสมาชิกใหม่เข้าสู่เซิร์ฟเวอร์')
        .setThumbnail(member.user.displayAvatarURL({ dynamic: true, size: 256 }))
        .setColor(0x00ff88);

    // ข้อมูลสมาชิกใหม่
    embed.addFields({
        name: '👤 สมาชิกใหม่',
        value: `${member.user} (${member.user.tag})\n` +
               `**ID:** \`${member.user.id}\`\n` +
               `**สร้างบัญชีเมื่อ:** <t:${Math.floor(member.user.createdTimestamp / 1000)}:R>`,
        inline: false
    });

    // ข้อมูลผู้เชิญ
    if (inviter) {
        embed.addFields({
            name: '🎫 ถูกเชิญโดย',
            value: `${inviter} (${inviter.tag})\n` +
                   `**ID:** \`${inviter.id}\`\n` +
                   `**รหัสคำเชิญ:** \`${inviteCode}\`\n` +
                   `**ใช้ไปแล้ว:** ${inviteUses} ครั้ง`,
            inline: false
        });
    } else {
        embed.addFields({
            name: '🎫 ข้อมูลคำเชิญ',
            value: '```ไม่สามารถตรวจสอบผู้เชิญได้\n' +
                   'อาจเข้าผ่าน Vanity URL หรือ\n' +
                   'ลิงก์ชั่วคราวที่หมดอายุแล้ว```',
            inline: false
        });
    }

    // ข้อมูลเซิร์ฟเวอร์
    embed.addFields({
        name: '📊 ข้อมูลเซิร์ฟเวอร์',
        value: `**จำนวนสมาชิก:** ${member.guild.memberCount} คน\n` +
               `**ระดับยืนยัน:** ${getVerificationLevel(member.guild.verificationLevel)}\n` +
               `**บูสต์:** ${member.guild.premiumSubscriptionCount || 0} ครั้ง`,
        inline: false
    });

    // เวลา
    const timestamp = Math.floor(Date.now() / 1000);
    embed.addFields({
        name: '🕐 เวลา',
        value: `<t:${timestamp}:F>\n<t:${timestamp}:R>`,
        inline: false
    });

    embed.setFooter({
        text: `${member.guild.name} • Invite Tracker`,
        iconURL: member.guild.iconURL({ dynamic: true })
    });
    
    embed.setTimestamp();

    return embed;
}

// แปลงระดับยืนยัน
function getVerificationLevel(level) {
    const levels = {
        0: '🔓 ไม่มี',
        1: '📧 อีเมล',
        2: '⏱️ 5 นาที',
        3: '⏱️ 10 นาที',
        4: '📱 เบอร์โทร'
    };
    return levels[level] || 'ไม่ทราบ';
}

// โหลด invites เข้า cache
async function updateInviteCache(guild) {
    try {
        const invites = await guild.invites.fetch();
        const inviteMap = new Map();
        
        invites.forEach(invite => {
            inviteMap.set(invite.code, invite.uses);
        });
        
        inviteCache.set(guild.id, inviteMap);
        console.log(`[INVITE] 📥 อัพเดท cache สำหรับ ${guild.name} (${invites.size} invites)`);
    } catch (error) {
        console.error(`[INVITE] ❌ ไม่สามารถดึง invites จาก ${guild.name}:`, error.message);
    }
}

// หาว่าใช้ invite code ไหน
async function findUsedInvite(guild) {
    try {
        const newInvites = await guild.invites.fetch();
        const oldInvites = inviteCache.get(guild.id) || new Map();
        
        let usedInvite = null;
        
        for (const [code, invite] of newInvites) {
            const oldUses = oldInvites.get(code) || 0;
            const newUses = invite.uses || 0;
            
            if (newUses > oldUses) {
                usedInvite = {
                    code: code,
                    inviter: invite.inviter,
                    uses: newUses
                };
                break;
            }
        }
        
        // อัพเดท cache
        await updateInviteCache(guild);
        
        return usedInvite;
    } catch (error) {
        console.error(`[INVITE] ❌ Error finding used invite:`, error.message);
        return null;
    }
}

// ส่ง DM ไปหาแอดมิน
async function notifyAdmin(guild, member, inviter, inviteCode, inviteUses) {
    try {
        // หา owner หรือ admin
        const owner = await guild.fetchOwner();
        
        const embed = createInviteEmbed(member, inviter, inviteCode, inviteUses);
        embed.setDescription(
            '⚠️ **ไม่พบห้องล็อกของซาเนะ**\n' +
            'กรุณาสร้างห้องชื่อ `🛡️┃ซาเนะ-ล็อก` หรือตั้งค่าใน `log_channels.json`'
        );
        
        await owner.send({
            content: `🔔 **แจ้งเตือนจากเซิร์ฟเวอร์: ${guild.name}**`,
            embeds: [embed]
        });
        
        console.log(`[INVITE] 📨 ส่ง DM ไปหา ${owner.user.tag} (${guild.name})`);
    } catch (error) {
        console.error(`[INVITE] ❌ ไม่สามารถส่ง DM ให้แอดมิน:`, error.message);
    }
}

// ลงทะเบียนระบบ
function registerInviteTracker(client) {
    console.log('[INVITE] 🎫 กำลังโหลดระบบติดตามคำเชิญ...');

    // เมื่อบอทพร้อม - โหลด invites ทุกเซิร์ฟ
    client.once(Events.ClientReady, async () => {
        console.log('[INVITE] 📥 กำลังโหลด invites cache...');
        
        for (const guild of client.guilds.cache.values()) {
            await updateInviteCache(guild);
        }
        
        console.log('[INVITE] ✅ โหลด invites cache เสร็จสิ้น');
    });

    // เมื่อมีคนเข้าเซิร์ฟ
    client.on(Events.GuildMemberAdd, async (member) => {
        try {
            // หา invite ที่ใช้
            const usedInvite = await findUsedInvite(member.guild);
            
            const inviter = usedInvite?.inviter || null;
            const inviteCode = usedInvite?.code || 'Unknown';
            const inviteUses = usedInvite?.uses || 0;

            // สร้าง embed
            const embed = createInviteEmbed(member, inviter, inviteCode, inviteUses);

            // หาห้องล็อก
            const logChannel = await getLogChannel(member.guild);

            if (logChannel) {
                // ส่งไปห้องล็อก
                await logChannel.send({ embeds: [embed] });
                console.log(`[INVITE] ✅ แจ้งเตือนไปที่ ${logChannel.name} (${member.guild.name})`);
            } else {
                // ส่ง DM หาแอดมิน
                await notifyAdmin(member.guild, member, inviter, inviteCode, inviteUses);
            }

            console.log(
                `[INVITE] 👥 ${member.user.tag} เข้า ${member.guild.name} ` +
                `(เชิญโดย: ${inviter?.tag || 'Unknown'})`
            );

        } catch (error) {
            console.error('[INVITE] ❌ Error tracking invite:', error);
        }
    });

    // เมื่อสร้าง invite ใหม่
    client.on(Events.InviteCreate, async (invite) => {
        await updateInviteCache(invite.guild);
    });

    // เมื่อลบ invite
    client.on(Events.InviteDelete, async (invite) => {
        await updateInviteCache(invite.guild);
    });

    // เมื่อบอทเข้าเซิร์ฟใหม่
    client.on(Events.GuildCreate, async (guild) => {
        await updateInviteCache(guild);
    });

    console.log('[INVITE] ✅ ระบบติดตามคำเชิญพร้อมใช้งาน');
}

module.exports = {
    registerInviteTracker
};