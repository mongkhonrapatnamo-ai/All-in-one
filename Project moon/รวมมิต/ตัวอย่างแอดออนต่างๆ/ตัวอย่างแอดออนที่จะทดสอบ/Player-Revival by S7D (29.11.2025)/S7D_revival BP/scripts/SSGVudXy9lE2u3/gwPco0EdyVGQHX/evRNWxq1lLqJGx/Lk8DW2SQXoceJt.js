import { Utils, DISPLAY_MESSAGES } from "../../../6TZYz7MegTBMNz/ADI9nrLgGsT4ip/abl4mcM6MJPtoS/rrbAtu9KC9Hejg";
export class PlayerStateManager {
  constructor() {
    this.playerDataRegistry = new Map();
    this.deathContexts = new Map();
    this.healthDirections = new Map();
    this.totemProtection = new Map();
    this.utils = new Utils();
  }
  initializePlayerData(playerName) {
    if (!this.playerDataRegistry.has(playerName)) {
      this.playerDataRegistry.set(playerName, {
        revivalProgress: 0,
        isIncapacitated: false,
        isProvidingHelp: false
      });
    }
    return this.playerDataRegistry.get(playerName);
  }
  updatePlayerData(playerName, updates) {
    return Object.assign(this.initializePlayerData(playerName), updates);
  }
  setDeathContext(playerName, context) {
    this.deathContexts.set(playerName, context);
  }
  getDeathContext(playerName) {
    return this.deathContexts.get(playerName);
  }
  clearDeathContext(playerName) {
    this.deathContexts.delete(playerName);
  }
  setHealthChangeDirection(playerName, isPositive) {
    this.healthDirections.set(playerName, isPositive);
  }
  getHealthChangeDirection(playerName) {
    return this.healthDirections.get(playerName) ?? true;
  }
  setTotemProtection(playerName, hasTotem) {
    this.totemProtection.set(playerName, hasTotem);
  }
  getTotemProtection(playerName) {
    return this.totemProtection.get(playerName) ?? false;
  }
  findPlayersInRadius(player, maxDistance, filterTags = {}) {
    const {
      include = [],
      exclude = []
    } = filterTags;
    return this.utils.getPlayersInRadius(player.location, maxDistance, player.dimension).filter(p => p.name !== player.name && include.every(tag => p.hasTag(tag)) && exclude.every(tag => !p.hasTag(tag)));
  }
  updatePlayerDisplay(player, context) {
    if (player.hasTag("revival_incapacitated")) {
      return;
    }
    const message = this.generateDisplayMessage(player, context);
    if (message) {
      this.utils.sendActionBar(player, message);
    }
  }
  generateDisplayMessage(player, context) {
    if (context === "incapacitated" || context === "being_revived") {
      return "";
    }
    const nearby = this.findPlayersInRadius(player, 3, {
      include: ["revival_incapacitated"]
    })[0];
    if (nearby && context === "can_revive" && !player.hasTag("revival_providing_help")) {
      return `${DISPLAY_MESSAGES.can_revive} ${nearby.name}`;
    } else {
      return "";
    }
  }
  getRevivalProgress(playerName) {
    return this.initializePlayerData(playerName).revivalProgress;
  }
  updateRevivalProgress(playerName, progress) {
    this.updatePlayerData(playerName, {
      revivalProgress: progress
    });
  }
  resetRevivalProgress(playerName) {
    this.updatePlayerData(playerName, {
      revivalProgress: 0
    });
  }
  getPlayerData(playerName) {
    return this.playerDataRegistry.get(playerName);
  }
}