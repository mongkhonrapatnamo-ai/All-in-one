// utils/whitelist.js
// Trusted users and bots (kept in data/whitelist.json)
// A broken file throws when the bot starts (never an empty list in silence: that would punish everyone, the shop bot included)
const fs = require('fs');
const path = require('path');

function createWhitelist(filePath, initialIds = []) {
  const ids = new Set(initialIds.map(String));

  if (fs.existsSync(filePath)) {
    let data;
    try {
      data = JSON.parse(fs.readFileSync(filePath, 'utf8'));
    } catch (err) {
      throw new Error(`Cannot read the whitelist (${filePath}): ${err.message}`);
    }
    for (const id of data.userIds || []) ids.add(String(id));
  }

  function save() {
    fs.mkdirSync(path.dirname(filePath), { recursive: true });
    const tmp = `${filePath}.tmp`;
    fs.writeFileSync(tmp, JSON.stringify({ userIds: [...ids].sort() }, null, 2), 'utf8');
    fs.renameSync(tmp, filePath);
  }

  return {
    has(userId) {
      return ids.has(String(userId));
    },

    /** true if added (false = already there) */
    add(userId) {
      const id = String(userId);
      if (ids.has(id)) return false;
      ids.add(id);
      save();
      return true;
    },

    /** true if removed (false = was not there) */
    remove(userId) {
      const id = String(userId);
      if (!ids.has(id)) return false;
      ids.delete(id);
      save();
      return true;
    },

    list() {
      return [...ids].sort();
    },
  };
}

module.exports = { createWhitelist };
