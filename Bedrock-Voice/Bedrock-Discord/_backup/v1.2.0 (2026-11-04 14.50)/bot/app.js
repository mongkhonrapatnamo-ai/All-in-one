// Wires the pieces together: Discord client + Minecraft server + Voice Zones logic. main.js runs this.
import { DiscordClient } from './discord-client.js';
import { BedrockServer } from './bds.js';
import { VoiceZones } from './voice.js';

const HELLO_WAIT_MS = 60000;

export function startApp({ config, discordOptions, serverOptions, log, print = console.log }) {
  const discord = new DiscordClient(config.token, discordOptions);
  const server = new BedrockServer(serverOptions ?? { dir: config.bdsDir });
  const zones = new VoiceZones({ discord, server, config, log });
  let helloSeen = false;
  let helloTimer = null;

  discord.on('ready', (count) => {
    log('ดิส', `บอท ${discord.user.username} ออนไลน์แล้ว อยู่ใน ${count} เซิร์ฟ`);
    log('ดิส', `ลิงก์เชิญบอทเข้าเซิร์ฟ (ใช้ได้หลายเซิร์ฟ): ${discord.inviteUrl()}`);
    if (!count) log('ดิส', 'บอทยังไม่ได้อยู่ในเซิร์ฟไหน เปิดลิงก์ด้านบนแล้วเลือกเซิร์ฟ Discord');
  });
  discord.on('guild', (guild) => {
    log('ดิส', `พร้อมใช้ในเซิร์ฟ: ${guild.name}`);
    zones.onGuild(guild);
  });
  discord.on('guildRemoved', (guild) => zones.onGuildRemoved(guild));
  discord.on('channel', (event) => zones.onChannel(event));
  discord.on('voice', (event) => zones.onVoice(event));
  discord.on('interaction', (interaction) => zones.onInteraction(interaction));
  discord.on('disconnect', (code, delay) => log('ดิส', `หลุดจาก Discord (${code}) จะต่อใหม่ใน ${Math.round(delay / 1000)} วินาที`));
  discord.on('fatal', (code, why) => log('ดิส', `เชื่อม Discord ไม่ได้: ${why} (${code})`));

  server.on('output', print);
  server.on('vz', (msg) => {
    if (msg.t === 'hello') {
      helloSeen = true;
      clearTimeout(helloTimer);
    }
    zones.onAddon(msg);
  });
  server.on('started', () => {
    if (helloSeen) return;
    helloTimer = setTimeout(() => {
      log('เกม', 'ยังไม่เห็นสัญญาณจาก addon Voice Zones: ดูว่ามีข้อความ error ของ [Scripting] ด้านบนไหม และเซิร์ฟเป็นเวอร์ชัน 1.21.100 ขึ้นไป');
    }, HELLO_WAIT_MS);
  });
  server.on('failed', (error) => log('เกม', `เปิดเซิร์ฟ Minecraft ไม่ได้: ${error.message}`));
  server.on('exit', () => zones.serverStopped());

  discord.connect();
  if (server.installed) server.start();

  return {
    discord,
    server,
    zones,
    async stop() {
      clearTimeout(helloTimer);
      await server.stop();
      await zones.stop(); // posts the last log lines while Discord is still connected
      discord.close();
    },
  };
}
