const fs = require('fs').promises;
const path = require('path');
const { ChannelType, PermissionsBitField, EmbedBuilder } = require('discord.js');
const { logAction } = require('../utils/logger');

const serverBackup = new Map();
const raidDetected = new Map();
const lockdownMode = new Map();

// ตรวจสอบการโจมตีเซิร์ฟเวอร์
function isServerUnderAttack(guild) {
  try {
    const channelNames = {};

    guild.channels.cache.forEach(channel => {
      const name = channel.name.toLowerCase();
      channelNames[name] = (channelNames[name] || 0) + 1;
    });

    for (const [name, count] of Object.entries(channelNames)) {
      if (count >= 5) {
        logAction(`🚨 ตรวจพบการโจมตี: ช่อง '${name}' ซ้ำ ${count} ครั้งใน ${guild.name}`);
        return true;
      }
    }

    if (guild.channels.cache.size > 200) {
      logAction(`🚨 ตรวจพบการโจมตี: ช่องมากเกินไป (${guild.channels.cache.size}) ใน ${guild.name}`);
      return true;
    }

    return false;
  } catch (error) {
    logAction(`⚠️ ข้อผิดพลาดในการตรวจสอบ: ${error}`);
    return false;
  }
}

// บันทึก Backup
async function saveBackupAsync(guildId, data) {
  try {
    await fs.mkdir('backups', { recursive: true });
    
    // เก็บ 3 backup ล่าสุด
    const backups = [];
    for (let i = 1; i <= 3; i++) {
      const filepath = path.join('backups', `${guildId}_${i}.json`);
      try {
        const exists = await fs.access(filepath).then(() => true).catch(() => false);
        if (exists) {
          const content = await fs.readFile(filepath, 'utf-8');
          const backup = JSON.parse(content);
          backups.push({ filepath, backup, index: i });
        }
      } catch {}
    }

    // เลื่อน backup เก่าลง
    backups.sort((a, b) => b.index - a.index);
    for (const { filepath, backup, index } of backups) {
      if (index < 3) {
        const newFilepath = path.join('backups', `${guildId}_${index + 1}.json`);
        await fs.writeFile(newFilepath, JSON.stringify(backup, null, 2), 'utf-8');
      }
    }

    // บันทึก backup ใหม่
    const filepath = path.join('backups', `${guildId}_1.json`);
    await fs.writeFile(filepath, JSON.stringify(data, null, 2), 'utf-8');
    logAction(`💾 บันทึก backup: ${filepath}`);
  } catch (error) {
    logAction(`❌ ไม่สามารถบันทึก backup: ${error}`);
  }
}

// โหลด Backup
async function loadBackupAsync(guildId, version = 1) {
  const filepath = path.join('backups', `${guildId}_${version}.json`);
  try {
    const content = await fs.readFile(filepath, 'utf-8');
    const data = JSON.parse(content);
    logAction(`📂 โหลด backup: ${filepath}`);
    return data;
  } catch (error) {
    logAction(`❌ ไม่พบ backup หรือเกิดข้อผิดพลาด: ${filepath}`);
    return null;
  }
}

// สำรองข้อมูลเซิร์ฟเวอร์
async function backupServer(guild, skipCheck = false) {
  try {
    logAction(`💾 เริ่มสำรองข้อมูล: ${guild.name} (ID: ${guild.id})`);

    // ตรวจสอบว่าเซิร์ฟเวอร์โดนยิงหรือไม่
    if (!skipCheck && isServerUnderAttack(guild)) {
      logAction(`⛔ ยกเลิกการสำรอง: เซิร์ฟเวอร์กำลังถูกโจมตี - ${guild.name}`);
      logAction(`💡 เซิร์ฟนี้มีช่องผิดปกติ ไม่แนะนำให้สำรอง`);
      return false;
    }

    const backupData = {
      guild_name: guild.name,
      guild_id: guild.id,
      backup_time: new Date().toISOString(),
      server_settings: {
        verification_level: guild.verificationLevel,
        explicit_content_filter: guild.explicitContentFilter,
        default_message_notifications: guild.defaultMessageNotifications,
        afk_channel: guild.afkChannelId,
        afk_timeout: guild.afkTimeout,
        system_channel: guild.systemChannelId,
        rules_channel: guild.rulesChannelId,
        vanity_url: guild.vanityURLCode
      },
      categories: [],
      text_channels: [],
      voice_channels: [],
      roles: [],
      emojis: [],
      stickers: []
    };

    // บันทึกยศ
    guild.roles.cache.forEach(role => {
      if (role.name !== '@everyone' && !role.managed) {
        const roleMembers = role.members.map(member => member.id);
        backupData.roles.push({
          id: role.id,
          name: role.name,
          permissions: role.permissions.bitfield.toString(),
          color: role.color,
          hoist: role.hoist,
          mentionable: role.mentionable,
          position: role.position,
          members: roleMembers
        });
      }
    });

    // บันทึกหมวดหมู่
    guild.channels.cache.forEach(channel => {
      if (channel.type === ChannelType.GuildCategory) {
        const permissions = [];

        channel.permissionOverwrites.cache.forEach((overwrite, id) => {
          const target = guild.roles.cache.get(id) || guild.members.cache.get(id);
          if (target) {
            permissions.push({
              id: id,
              type: target.constructor.name === 'Role' ? 'role' : 'member',
              allow: overwrite.allow.bitfield.toString(),
              deny: overwrite.deny.bitfield.toString()
            });
          }
        });

        backupData.categories.push({
          id: channel.id,
          name: channel.name,
          position: channel.position,
          permissions
        });
      }
    });

    // บันทึกช่องข้อความ
    guild.channels.cache.forEach(channel => {
      if (channel.type === ChannelType.GuildText) {
        const permissions = [];

        channel.permissionOverwrites.cache.forEach((overwrite, id) => {
          const target = guild.roles.cache.get(id) || guild.members.cache.get(id);
          if (target) {
            permissions.push({
              id: id,
              type: target.constructor.name === 'Role' ? 'role' : 'member',
              allow: overwrite.allow.bitfield.toString(),
              deny: overwrite.deny.bitfield.toString()
            });
          }
        });

        backupData.text_channels.push({
          id: channel.id,
          name: channel.name,
          category_id: channel.parentId,
          position: channel.position,
          topic: channel.topic,
          slowmode_delay: channel.rateLimitPerUser,
          nsfw: channel.nsfw,
          permissions
        });
      }
    });

    // บันทึกช่องเสียง
    guild.channels.cache.forEach(channel => {
      if (channel.type === ChannelType.GuildVoice) {
        const permissions = [];

        channel.permissionOverwrites.cache.forEach((overwrite, id) => {
          const target = guild.roles.cache.get(id) || guild.members.cache.get(id);
          if (target) {
            permissions.push({
              id: id,
              type: target.constructor.name === 'Role' ? 'role' : 'member',
              allow: overwrite.allow.bitfield.toString(),
              deny: overwrite.deny.bitfield.toString()
            });
          }
        });

        backupData.voice_channels.push({
          id: channel.id,
          name: channel.name,
          category_id: channel.parentId,
          position: channel.position,
          bitrate: channel.bitrate,
          user_limit: channel.userLimit,
          permissions
        });
      }
    });

    // บันทึก Emoji
    guild.emojis.cache.forEach(emoji => {
      backupData.emojis.push({
        id: emoji.id,
        name: emoji.name,
        url: emoji.url,
        animated: emoji.animated
      });
    });

    // บันทึก Sticker
    guild.stickers.cache.forEach(sticker => {
      backupData.stickers.push({
        id: sticker.id,
        name: sticker.name,
        description: sticker.description,
        tags: sticker.tags
      });
    });

    serverBackup.set(guild.id, backupData);
    await saveBackupAsync(guild.id, backupData);

    logAction(`✅ สำรองข้อมูลสำเร็จ: ${guild.name}`);
    logAction(`   📊 สถิติ: ${backupData.roles.length} ยศ, ${backupData.categories.length} หมวด, ${backupData.text_channels.length} ช่องข้อความ, ${backupData.voice_channels.length} ช่องเสียง`);
    return true;
  } catch (error) {
    logAction(`❌ การสำรองข้อมูลล้มเหลว: ${error}`);
    return false;
  }
}

// แปลง permissions สำหรับการกู้คืน
function convertPermissions(permissionsArray, roleMapping) {
  const permissionOverwrites = [];
  
  for (const perm of permissionsArray) {
    let targetId = perm.id;
    
    // ถ้าเป็น role ให้แปลง ID เป็น role ใหม่
    if (perm.type === 'role') {
      const newRole = roleMapping.get(perm.id);
      if (newRole) {
        targetId = newRole.id;
      } else {
        continue; // ข้าม role ที่หาไม่เจอ
      }
    }
    
    permissionOverwrites.push({
      id: targetId,
      allow: BigInt(perm.allow),
      deny: BigInt(perm.deny)
    });
  }
  
  return permissionOverwrites;
}

// กู้คืนเซิร์ฟเวอร์
async function restoreServer(guild, version = 1) {
  const guildId = guild.id;

  if (raidDetected.get(guildId)) {
    logAction(`⚠️ การกู้คืนกำลังดำเนินการอยู่: ${guild.name}`);
    return false;
  }

  raidDetected.set(guildId, true);
  const backupData = await loadBackupAsync(guild.id, version);

  if (!backupData) {
    raidDetected.set(guildId, false);
    return false;
  }

  logAction(`🔄 เริ่มกู้คืนเซิร์ฟเวอร์: ${guild.name}`);
  logAction(`📅 Backup จากวันที่: ${backupData.backup_time}`);

  try {
    // ลบช่องเก่า
    logAction(`🗑️ กำลังลบช่องเก่า...`);
    const deletePromises = guild.channels.cache.map(channel =>
      channel.delete('[ShieldCore] กู้คืนเซิร์ฟเวอร์').catch(() => { })
    );
    await Promise.all(deletePromises);
    await new Promise(resolve => setTimeout(resolve, 1000));

    // สร้างยศ
    logAction(`🎭 กำลังสร้างยศ (${backupData.roles.length} ยศ)...`);
    const roleMapping = new Map();
    for (const roleData of backupData.roles) {
      try {
        const newRole = await guild.roles.create({
          name: roleData.name,
          permissions: BigInt(roleData.permissions),
          color: roleData.color,
          hoist: roleData.hoist,
          mentionable: roleData.mentionable,
          reason: '[ShieldCore] กู้คืนจาก backup'
        });
        roleMapping.set(roleData.id, newRole);
        logAction(`   ✅ สร้างยศ: ${roleData.name}`);
        await new Promise(resolve => setTimeout(resolve, 300));
      } catch (error) {
        logAction(`   ❌ ไม่สามารถสร้างยศ ${roleData.name}: ${error.message}`);
      }
    }

    // สร้างหมวดหมู่ (พร้อม permissions)
    logAction(`📁 กำลังสร้างหมวดหมู่ (${backupData.categories.length} หมวด)...`);
    const categoryMapping = new Map();
    for (const catData of backupData.categories) {
      try {
        const permissionOverwrites = convertPermissions(catData.permissions || [], roleMapping);
        
        const newCategory = await guild.channels.create({
          name: catData.name,
          type: ChannelType.GuildCategory,
          position: catData.position,
          permissionOverwrites: permissionOverwrites
        });
        categoryMapping.set(catData.id, newCategory);
        logAction(`   ✅ สร้างหมวด: ${catData.name} (${permissionOverwrites.length} สิทธิ์)`);
        await new Promise(resolve => setTimeout(resolve, 300));
      } catch (error) {
        logAction(`   ❌ ไม่สามารถสร้างหมวดหมู่ ${catData.name}: ${error.message}`);
      }
    }

    // สร้างช่องข้อความ (พร้อม permissions)
    logAction(`💬 กำลังสร้างช่องข้อความ (${backupData.text_channels.length} ช่อง)...`);
    for (const chData of backupData.text_channels) {
      try {
        const category = categoryMapping.get(chData.category_id);
        const permissionOverwrites = convertPermissions(chData.permissions || [], roleMapping);
        
        await guild.channels.create({
          name: chData.name,
          type: ChannelType.GuildText,
          parent: category,
          topic: chData.topic || undefined,
          rateLimitPerUser: chData.slowmode_delay,
          nsfw: chData.nsfw,
          permissionOverwrites: permissionOverwrites
        });
        logAction(`   ✅ สร้างช่อง: ${chData.name} (${permissionOverwrites.length} สิทธิ์)`);
        await new Promise(resolve => setTimeout(resolve, 300));
      } catch (error) {
        logAction(`   ❌ ไม่สามารถสร้างช่องข้อความ ${chData.name}: ${error.message}`);
      }
    }

    // สร้างช่องเสียง (พร้อม permissions)
    logAction(`🔊 กำลังสร้างช่องเสียง (${backupData.voice_channels.length} ช่อง)...`);
    for (const vcData of backupData.voice_channels) {
      try {
        const category = categoryMapping.get(vcData.category_id);
        const permissionOverwrites = convertPermissions(vcData.permissions || [], roleMapping);
        
        await guild.channels.create({
          name: vcData.name,
          type: ChannelType.GuildVoice,
          parent: category,
          bitrate: vcData.bitrate,
          userLimit: vcData.user_limit,
          permissionOverwrites: permissionOverwrites
        });
        logAction(`   ✅ สร้างช่องเสียง: ${vcData.name} (${permissionOverwrites.length} สิทธิ์)`);
        await new Promise(resolve => setTimeout(resolve, 300));
      } catch (error) {
        logAction(`   ❌ ไม่สามารถสร้างช่องเสียง ${vcData.name}: ${error.message}`);
      }
    }

    logAction(`✅ กู้คืนสำเร็จ: ${guild.name}`);
    logAction(`📊 สรุป: ${roleMapping.size} ยศ, ${categoryMapping.size} หมวด, ${backupData.text_channels.length} ช่องข้อความ, ${backupData.voice_channels.length} ช่องเสียง`);
    
    raidDetected.set(guildId, false);
    lockdownMode.set(guildId, false);
    return true;
  } catch (error) {
    logAction(`❌ การกู้คืนล้มเหลว: ${error.message}`);
    raidDetected.set(guildId, false);
    return false;
  }
}

function isLockdownMode(guildId) {
  return lockdownMode.get(guildId) || false;
}

function setLockdownMode(guildId, status) {
  lockdownMode.set(guildId, status);
}

module.exports = {
  backupServer,
  restoreServer,
  isLockdownMode,
  setLockdownMode,
  isServerUnderAttack
};