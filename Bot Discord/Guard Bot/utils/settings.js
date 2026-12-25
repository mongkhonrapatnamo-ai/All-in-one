// utils/settings.js
// Settings made in Discord with /guard (log channel, language), per server, kept in data/settings.json
// A broken file stops the bot at once (settings are never lost in silence)
const fs = require('fs');
const path = require('path');

function createSettings(filePath) {
  let data = {};
  if (fs.existsSync(filePath)) {
    try {
      data = JSON.parse(fs.readFileSync(filePath, 'utf8')) || {};
    } catch (err) {
      throw new Error(`Cannot read the settings file (${filePath}): ${err.message}`);
    }
  }

  function save() {
    fs.mkdirSync(path.dirname(filePath), { recursive: true });
    const tmp = `${filePath}.tmp`;
    fs.writeFileSync(tmp, JSON.stringify(data, null, 2), 'utf8');
    fs.renameSync(tmp, filePath);
  }

  return {
    get(guildId) {
      return { ...(data[guildId] || {}) };
    },
    set(guildId, patch) {
      data[guildId] = { ...(data[guildId] || {}), ...patch };
      save();
      return { ...data[guildId] };
    },
  };
}

module.exports = { createSettings };
