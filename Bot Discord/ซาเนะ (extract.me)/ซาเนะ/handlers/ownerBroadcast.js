const { EmbedBuilder, PermissionFlagsBits } = require('discord.js');
const { logAction } = require('../utils/logger');

// รายชื่อ Owner IDs - เพิ่ม ID ได้ที่นี่
const OWNER_IDS = [
  '1038673636049047633', // Owner คนแรก
  '1160940822775222305',
  // 'ID_OWNER_คนที่_3',
];

// ฟังก์ชันจัดการคำสั่ง broadcast (ประกาศจากผู้พัฒนาไปทุกเซิร์ฟเวอร์)
async function handleBroadcast(interaction, client) {
  // ตรวจสอบว่าเป็น Owner หรือไม่
  if (!OWNER_IDS.includes(interaction.user.id)) {
    return interaction.reply({
      content: '❌ คำสั่งนี้สามารถใช้ได้เฉพาะผู้พัฒนาบอทเท่านั้นค่ะ',
      ephemeral: true
    });
  }

  const message = interaction.options.getString('message');
  const type = interaction.options.getString('type');

  await interaction.deferReply({ ephemeral: true });

  // กำหนดสีและไอคอนตามประเภท
  let color, icon, title;
  switch (type) {
    case 'announce':
      color = 0x5865F2; // Discord Blue
      icon = '📢';
      title = 'ประกาศทั่วไป';
      break;
    case 'update':
      color = 0x57F287; // Green
      icon = '🔧';
      title = 'อัปเดต/ปรับปรุงระบบ';
      break;
    case 'warning':
      color = 0xED4245; // Red
      icon = '⚠️';
      title = 'แจ้งเตือนสำคัญ';
      break;
    case 'feature':
      color = 0xFEE75C; // Yellow
      icon = '✨';
      title = 'ฟีเจอร์ใหม่';
      break;
    case 'maintenance':
      color = 0xEB459E; // Pink
      icon = '🛠️';
      title = 'ปิดปรับปรุงระบบ';
      break;
    default:
      color = 0x5865F2;
      icon = '📢';
      title = 'ประกาศ';
  }

  const imageUrl = 'https://cdn.discordapp.com/attachments/1080484328481497190/1454311314666295386/file_0000000013387208a455a6ca911b7eaa.png?ex=6950a075&is=694f4ef5&hm=7ff02d67ff39c2508956f12a9f9620188031a0cff5dd996145a2f159c72b0c57&';

  let successCount = 0;
  let failCount = 0;
  const failedServers = [];

  logAction(`\n🔔 [OWNER BROADCAST] เริ่มส่งข้อความแจ้งเตือนไปยัง ${client.guilds.cache.size} เซิร์ฟเวอร์...`);

  // ส่งรายงานเริ่มต้นก่อน
  try {
    await interaction.editReply({
      content: `⏳ **[ระบบประกาศผู้พัฒนา]**\nกำลังส่งข้อความไปยัง **${client.guilds.cache.size}** เซิร์ฟเวอร์...\nกรุณารอสักครู่ค่ะ\n\n🎯 ประเภท: **${title}**`
    });
  } catch (error) {
    logAction(`⚠️ ไม่สามารถอัปเดต interaction ได้: ${error.message}`);
    return;
  }

  let lastUpdate = Date.now();
  let processedCount = 0;
  let interactionValid = true;

  for (const guild of client.guilds.cache.values()) {
    try {
      // สร้าง Embed สำหรับ Owner Broadcast (สไตล์ต่างจาก announceBanner)
      const embed = new EmbedBuilder()
        .setTitle(`${icon} แจ้งเตือนจากผู้พัฒนา`)
        .setDescription(
          `╔══════════════════════════╗\n` +
          `║   🔔 **ข้อความจากผู้พัฒนาบอท**   ║\n` +
          `╚══════════════════════════╝\n\n` +
          `*ขออภัยที่ต้องแจ้งเตือนมายังห้องนี้*\n\n` +
          `**【 ${title} 】**\n` +
          `${message}\n\n` +
          `━━━━━━━━━━━━━━━━━━━━━━━━`
        )
        .setColor(color)
        .addFields(
          { 
            name: '👤 ผู้ประกาศ', 
            value: `${interaction.user}\n\`${interaction.user.tag}\``, 
            inline: true 
          },
          { 
            name: '🆔 User ID', 
            value: `\`${interaction.user.id}\``, 
            inline: true 
          },
          { 
            name: '📊 สถานะ', 
            value: `\`${type.toUpperCase()}\``, 
            inline: true 
          }
        )
        .setAuthor({
          name: `🔧 Developer Announcement • ${interaction.user.tag}`,
          iconURL: interaction.user.displayAvatarURL({ dynamic: true, size: 256 })
        })
        .setThumbnail(interaction.user.displayAvatarURL({ dynamic: true, size: 256 }))
        .setImage(imageUrl)
        .setFooter({ 
          text: `ShieldCore Bot • Developer Broadcast System | ขอบคุณที่ใช้บริการค่ะ 💙`,
          iconURL: interaction.user.displayAvatarURL({ dynamic: true })
        })
        .setTimestamp();

      // ลองส่งไปยังช่องต่างๆ ตามลำดับความสำคัญ
      let sent = false;

      // 1. ลองหาช่องที่มีคำว่า "announce" หรือ "ประกาศ"
      const announceChannel = guild.channels.cache.find(
        ch => ch.isTextBased() && 
        (ch.name.includes('announce') || ch.name.includes('ประกาศ') || 
         ch.name.includes('log') || ch.name.includes('bot'))
      );

      if (announceChannel && announceChannel.permissionsFor(guild.members.me).has(PermissionFlagsBits.SendMessages)) {
        await announceChannel.send({ 
          content: `🔔 **[แจ้งเตือนจากผู้พัฒนาบอท]** ${icon}\n<@${guild.ownerId}> ขอแจ้งเตือนจากผู้พัฒนาค่ะ`,
          embeds: [embed] 
        });
        sent = true;
      }

      // 2. ถ้าไม่มี ลองหา system channel
      if (!sent && guild.systemChannel && guild.systemChannel.permissionsFor(guild.members.me).has(PermissionFlagsBits.SendMessages)) {
        await guild.systemChannel.send({ 
          content: `🔔 **[แจ้งเตือนจากผู้พัฒนาบอท]** ${icon}\n<@${guild.ownerId}> ขอแจ้งเตือนจากผู้พัฒนาค่ะ`,
          embeds: [embed] 
        });
        sent = true;
      }

      // 3. ถ้ายังไม่ได้ ลองหาช่องแรกที่ส่งได้
      if (!sent) {
        const firstChannel = guild.channels.cache
          .filter(ch => ch.isTextBased() && ch.permissionsFor(guild.members.me).has(PermissionFlagsBits.SendMessages))
          .sort((a, b) => a.position - b.position)
          .first();

        if (firstChannel) {
          await firstChannel.send({ 
            content: `🔔 **[แจ้งเตือนจากผู้พัฒนาบอท]** ${icon}\n<@${guild.ownerId}> ขอแจ้งเตือนจากผู้พัฒนาค่ะ`,
            embeds: [embed] 
          });
          sent = true;
        }
      }

      // 4. ถ้ายังส่งไม่ได้เลย ลอง DM เจ้าของเซิร์ฟ
      if (!sent) {
        try {
          const owner = await guild.fetchOwner();
          await owner.send({ 
            content: `🔔 **[แจ้งเตือนจากผู้พัฒนาบอท]** ${icon}\nส่งไปยัง DM เพราะไม่สามารถส่งในเซิร์ฟเวอร์ **${guild.name}** ได้`,
            embeds: [embed] 
          });
          sent = true;
        } catch (dmError) {
          // ไม่สามารถส่ง DM ได้
        }
      }

      if (sent) {
        successCount++;
        logAction(`   ✅ ${guild.name}`);
      }
    } catch (error) {
      failCount++;
      failedServers.push(guild.name);
      logAction(`   ❌ ${guild.name}: ${error.message}`);
    }

    processedCount++;

    // อัปเดตสถานะทุกๆ 10 เซิร์ฟเวอร์ หรือทุกๆ 5 วินาที
    if (interactionValid && (processedCount % 10 === 0 || Date.now() - lastUpdate > 5000)) {
      try {
        await interaction.editReply({
          content: `⏳ **[ระบบประกาศผู้พัฒนา]**\nกำลังส่งข้อความ... **(${processedCount}/${client.guilds.cache.size})**\n\n✅ สำเร็จ: **${successCount}** | ❌ ล้มเหลว: **${failCount}**\n🎯 ประเภท: **${title}**`
        });
        lastUpdate = Date.now();
      } catch (editError) {
        logAction(`⚠️ Interaction หมดอายุ: ${editError.message}`);
        interactionValid = false;
      }
    }

    // หน่วงเวลาเล็กน้อยเพื่อไม่ให้โดน rate limit
    await new Promise(resolve => setTimeout(resolve, 1000));
  }

  logAction(`\n✅ [OWNER BROADCAST] ส่งข้อความแจ้งเตือนเสร็จสิ้น`);
  logAction(`   📊 สำเร็จ: ${successCount}/${client.guilds.cache.size}`);
  if (failCount > 0) {
    logAction(`   ❌ ล้มเหลว: ${failCount}`);
  }

  // สร้างรายงานสำหรับ Owner (สไตล์เฉพาะของ Owner Broadcast)
  const reportEmbed = new EmbedBuilder()
    .setTitle('📊 รายงานการส่งข้อความแจ้งเตือนผู้พัฒนา')
    .setDescription(`**【 ระบบประกาศผู้พัฒนา 】**\n\nการส่งข้อความประเภท **${title}** เสร็จสิ้นแล้วค่ะ`)
    .setColor(color)
    .addFields(
      { name: '✅ ส่งสำเร็จ', value: `**${successCount}** เซิร์ฟเวอร์`, inline: true },
      { name: '❌ ส่งล้มเหลว', value: `**${failCount}** เซิร์ฟเวอร์`, inline: true },
      { name: '📊 ทั้งหมด', value: `**${client.guilds.cache.size}** เซิร์ฟเวอร์`, inline: true },
      { name: '🎯 ประเภท', value: `\`${type.toUpperCase()}\``, inline: true },
      { name: '👤 ผู้ส่ง', value: `${interaction.user}`, inline: true },
      { name: '⏰ เวลา', value: `<t:${Math.floor(Date.now() / 1000)}:F>`, inline: true },
      { name: '📝 ข้อความ', value: message.length > 100 ? message.substring(0, 100) + '...' : message, inline: false }
    )
    .setThumbnail(interaction.user.displayAvatarURL({ dynamic: true }))
    .setFooter({ text: 'ShieldCore Bot • Developer Broadcast System' })
    .setTimestamp();

  if (failedServers.length > 0 && failedServers.length <= 10) {
    reportEmbed.addFields({
      name: '⚠️ เซิร์ฟเวอร์ที่ส่งไม่สำเร็จ',
      value: failedServers.join('\n').substring(0, 1024),
      inline: false
    });
  } else if (failedServers.length > 10) {
    reportEmbed.addFields({
      name: '⚠️ เซิร์ฟเวอร์ที่ส่งไม่สำเร็จ',
      value: `${failedServers.slice(0, 10).join('\n')}\n...และอีก **${failedServers.length - 10}** เซิร์ฟเวอร์`,
      inline: false
    });
  }

  // ส่งรายงานสรุป
  if (interactionValid) {
    try {
      await interaction.editReply({
        content: `✅ **[ระบบประกาศผู้พัฒนา]**\nส่งข้อความแจ้งเตือนเสร็จสิ้น **(${successCount}/${client.guilds.cache.size})**`,
        embeds: [reportEmbed]
      });
      logAction(`✅ ส่งรายงานผ่าน interaction สำเร็จ`);
    } catch (finalError) {
      logAction(`⚠️ ไม่สามารถอัปเดต interaction ได้: ${finalError.message}`);
      interactionValid = false;
    }
  }
  
  // ถ้า interaction หมดอายุ ส่งข้อความใหม่ไปหา owner ทาง DM
  if (!interactionValid) {
    logAction(`📨 [OWNER BROADCAST] กำลังส่งรายงานไปยัง DM ของ Owner...`);
    try {
      const owner = await client.users.fetch(interaction.user.id);
      await owner.send({
        content: `✅ **[ระบบประกาศผู้พัฒนา]**\nส่งข้อความแจ้งเตือนเสร็จสิ้น **(${successCount}/${client.guilds.cache.size})**`,
        embeds: [reportEmbed]
      });
      logAction(`✅ ส่งรายงานไปยัง DM สำเร็จ`);
    } catch (dmError) {
      logAction(`❌ ไม่สามารถส่ง DM ได้: ${dmError.message}`);
    }
  }
}

module.exports = {
  handleBroadcast
};