// announceBanner.js - แก้ไข Error 404 และปรับปรุงการจัดการ
const { 
  SlashCommandBuilder, 
  EmbedBuilder, 
  PermissionFlagsBits, 
  ChannelType,
  AttachmentBuilder 
} = require('discord.js');
const https = require('https');
const http = require('http');

// ใช้ URL ที่ stable หรือเก็บไว้ในเซิร์ฟเวอร์เอง
const BANNER_URL = 'https://cdn.discordapp.com/attachments/1080484328481497190/1455659120375107684/file_00000000535071fa8782237e4a803751.png?ex=695587b3&is=69543633&hm=800cee1ff38b07c0a7135f9cf19c71a6262a5eb03322b85696d4d119b6d8ec24&';

/**
 * ดาวน์โหลดแบนเนอร์พร้อม Error Handling
 */
async function getAnnounceBanner() {
  return new Promise((resolve, reject) => {
    try {
      console.log('📥 กำลังดาวน์โหลดแบนเนอร์...');
      
      const protocol = BANNER_URL.startsWith('https') ? https : http;
      
      const request = protocol.get(BANNER_URL, (response) => {
        // จัดการ redirect
        if (response.statusCode === 301 || response.statusCode === 302) {
          if (response.headers.location) {
            console.log('🔄 Redirecting to:', response.headers.location);
            getAnnounceBanner.call(this, response.headers.location)
              .then(resolve)
              .catch(reject);
            return;
          }
        }

        if (response.statusCode !== 200) {
          reject(new Error(`HTTP ${response.statusCode}: ไม่สามารถดาวน์โหลดแบนเนอร์ได้`));
          return;
        }

        const chunks = [];
        
        response.on('data', (chunk) => {
          chunks.push(chunk);
        });
        
        response.on('end', () => {
          const buffer = Buffer.concat(chunks);
          
          if (buffer.length === 0) {
            reject(new Error('แบนเนอร์ว่างเปล่า'));
            return;
          }
          
          console.log(`✅ ดาวน์โหลดแบนเนอร์สำเร็จ! (${(buffer.length / 1024).toFixed(2)} KB)`);
          resolve(buffer);
        });
        
        response.on('error', (error) => {
          reject(error);
        });
        
      });

      request.on('error', (error) => {
        reject(error);
      });

      // Timeout 10 วินาที
      request.setTimeout(10000, () => {
        request.destroy();
        reject(new Error('Timeout: ดาวน์โหลดแบนเนอร์ใช้เวลานานเกินไป'));
      });
      
    } catch (error) {
      console.error('❌ Error downloading banner:', error);
      reject(error);
    }
  });
}

const announceCommand = new SlashCommandBuilder()
  .setName('ประกาศ')
  .setDescription('ประกาศข้อความแบบสวยงามพร้อมแบนเนอร์')
  .addChannelOption(option =>
    option
      .setName('ห้อง')
      .setDescription('เลือกห้องที่จะประกาศ')
      .addChannelTypes(ChannelType.GuildText)
      .setRequired(true)
  )
  .addStringOption(option =>
    option
      .setName('หัวข้อ')
      .setDescription('หัวข้อประกาศ')
      .setRequired(true)
  )
  .addStringOption(option =>
    option
      .setName('ข้อความ')
      .setDescription('ข้อความที่ต้องการประกาศ')
      .setRequired(true)
  )
  .addStringOption(option =>
    option
      .setName('สี')
      .setDescription('สีของประกาศ')
      .setRequired(false)
      .addChoices(
        { name: '🔴 แดง', value: 'แดง' },
        { name: '🔵 น้ำเงิน', value: 'น้ำเงิน' },
        { name: '🟢 เขียว', value: 'เขียว' },
        { name: '🟡 ทอง', value: 'ทอง' },
        { name: '🟣 ม่วง', value: 'ม่วง' },
        { name: '🟠 ส้ม', value: 'ส้ม' },
        { name: '🩷 ชมพู', value: 'ชมพู' },
        { name: '🟨 เหลือง', value: 'เหลือง' }
      )
  )
  .addStringOption(option =>
    option
      .setName('รูปภาพ')
      .setDescription('URL ของรูปภาพเพิ่มเติม (ถ้ามี)')
      .setRequired(false)
  )
  .addBooleanOption(option =>
    option
      .setName('แจ้งเตือนทุกคน')
      .setDescription('แจ้งเตือน @everyone หรือไม่')
      .setRequired(false)
  )
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageMessages);

async function handleAnnounceCommand(interaction) {
  if (!interaction.member.permissions.has(PermissionFlagsBits.ManageMessages)) {
    return interaction.reply({
      content: '❌ คุณไม่มีสิทธิ์ใช้คำสั่งนี้ (ต้องมีสิทธิ์จัดการข้อความ)',
      ephemeral: true
    });
  }

  await interaction.deferReply({ ephemeral: true });

  const channel = interaction.options.getChannel('ห้อง');
  const title = interaction.options.getString('หัวข้อ');
  const message = interaction.options.getString('ข้อความ');
  const colorInput = interaction.options.getString('สี') || 'น้ำเงิน';
  const imageUrl = interaction.options.getString('รูปภาพ');
  const mentionEveryone = interaction.options.getBoolean('แจ้งเตือนทุกคน') || false;

  const colors = {
    'แดง': 0xef4444,
    'น้ำเงิน': 0x3b82f6,
    'เขียว': 0x22c55e,
    'ทอง': 0xfbbf24,
    'ม่วง': 0xa855f7,
    'ส้ม': 0xfb923c,
    'ชมพู': 0xec4899,
    'เหลือง': 0xfde047
  };

  const colorEmojis = {
    'แดง': '🔴',
    'น้ำเงิน': '🔵',
    'เขียว': '🟢',
    'ทอง': '🟡',
    'ม่วง': '🟣',
    'ส้ม': '🟠',
    'ชมพู': '🩷',
    'เหลือง': '🟨'
  };

  const color = colors[colorInput] || 0x5865F2;
  const colorEmoji = colorEmojis[colorInput] || '📢';

  try {
    console.log('🚀 เริ่มสร้างประกาศ...');
    
    // พยายามดาวน์โหลดแบนเนอร์ แต่ถ้าไม่ได้ก็ยังส่งประกาศได้
    let bannerBuffer = null;
    let bannerAttachment = null;
    
    try {
      bannerBuffer = await getAnnounceBanner();
      bannerAttachment = new AttachmentBuilder(bannerBuffer, { name: 'announce-banner.png' });
    } catch (bannerError) {
      console.warn('⚠️ ไม่สามารถดาวน์โหลดแบนเนอร์ได้:', bannerError.message);
      console.log('ℹ️ จะส่งประกาศโดยไม่มีแบนเนอร์');
    }

    // สร้าง Embed
    const embed = new EmbedBuilder()
      .setColor(color)
      .setTitle(`${colorEmoji} ${title}`)
      .setDescription(`
╭━━━━━━━━━━━━━━━━━━━━━━━╮
│ **📋 รายละเอียด**
╰━━━━━━━━━━━━━━━━━━━━━━━╯

${message}

╭━━━━━━━━━━━━━━━━━━━━━━━╮
│ **ℹ️ ข้อมูลเพิ่มเติม**
╰━━━━━━━━━━━━━━━━━━━━━━━╯
`)
      .addFields(
        { 
          name: '👤 ผู้ประกาศ', 
          value: `${interaction.user}`, 
          inline: true 
        },
        { 
          name: '🏷️ แท็ก', 
          value: `\`${interaction.user.tag}\``, 
          inline: true 
        },
        { 
          name: '🎨 สีธีม', 
          value: `${colorEmoji} ${colorInput}`, 
          inline: true 
        },
        { 
          name: '🏠 เซิร์ฟเวอร์', 
          value: `**${interaction.guild.name}**`, 
          inline: true 
        },
        { 
          name: '👥 จำนวนสมาชิก', 
          value: `\`${interaction.guild.memberCount.toLocaleString('th-TH')}\` คน`, 
          inline: true 
        },
        { 
          name: '📺 จำนวนช่อง', 
          value: `\`${interaction.guild.channels.cache.size}\` ช่อง`, 
          inline: true 
        }
      )
      .setThumbnail(interaction.guild.iconURL({ dynamic: true, size: 256 }))
      .setFooter({
        text: `ประกาศโดย ${interaction.user.tag} • ${interaction.guild.name}`,
        iconURL: interaction.user.displayAvatarURL({ dynamic: true })
      })
      .setTimestamp();

    // ถ้ามีแบนเนอร์ให้เพิ่มเข้าไป
    if (bannerAttachment) {
      embed.setImage('attachment://announce-banner.png');
    }

    // เพิ่มรูปภาพเพิ่มเติมถ้ามี
    if (imageUrl) {
      embed.addFields({ 
        name: '📎 รูปภาพเพิ่มเติม', 
        value: `[คลิกเพื่อดูรูปภาพ](${imageUrl})` 
      });
    }

    const files = [];
    if (bannerAttachment) {
      files.push(bannerAttachment);
    }

    // ส่งประกาศ
    const content = mentionEveryone 
      ? '||@everyone||\n\n━━━━━━━━━━━━━━━━━━━━━━━\n✨ **ประกาศสำคัญจากทีมงาน** ✨\n━━━━━━━━━━━━━━━━━━━━━━━' 
      : '━━━━━━━━━━━━━━━━━━━━━━━\n✨ **ประกาศสำคัญจากทีมงาน** ✨\n━━━━━━━━━━━━━━━━━━━━━━━';
    
    await channel.send({
      content: content,
      embeds: [embed],
      files: files
    });

    // ส่งข้อความยืนยัน
    const confirmEmbed = new EmbedBuilder()
      .setColor(0x00ff00)
      .setTitle('✅ ประกาศสำเร็จ!')
      .setDescription(`
ประกาศของคุณถูกส่งไปที่ ${channel} เรียบร้อยแล้ว

**📊 สรุปข้อมูล:**
• หัวข้อ: **${title}**
• สี: ${colorEmoji} ${colorInput}
• แจ้งเตือน: ${mentionEveryone ? '✅ เปิด (@everyone)' : '❌ ปิด'}
• แบนเนอร์: ${bannerAttachment ? '✅ มี' : '⚠️ ไม่มี'}
• เวลา: <t:${Math.floor(Date.now() / 1000)}:F>
      `)
      .setThumbnail(interaction.guild.iconURL({ dynamic: true }))
      .setTimestamp();

    await interaction.editReply({
      embeds: [confirmEmbed]
    });

  } catch (error) {
    console.error('❌ Error in announce command:', error);
    
    const errorEmbed = new EmbedBuilder()
      .setColor(0xff0000)
      .setTitle('❌ เกิดข้อผิดพลาด')
      .setDescription(`
ไม่สามารถส่งประกาศได้ กรุณาลองใหม่อีกครั้ง

**รายละเอียดข้อผิดพลาด:**
\`\`\`
${error.message}
\`\`\`

**💡 คำแนะนำ:**
• ตรวจสอบว่าบอทมีสิทธิ์ส่งข้อความในช่องนั้น
• ตรวจสอบการเชื่อมต่ออินเทอร์เน็ต
• ลองใช้คำสั่งใหม่อีกครั้ง
      `)
      .setTimestamp();

    await interaction.editReply({
      embeds: [errorEmbed]
    });
  }
}

module.exports = {
  announceCommand,
  handleAnnounceCommand,
  getAnnounceBanner
};