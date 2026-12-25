// utils/links.js
// Checks links in a message: invites, links that copy a brand, and blocked domains (pure functions, easy to test)
const guardConfig = require('../config/guard');

const URL_PATTERN = /https?:\/\/[^\s<>"']+/gi;
const INVITE_PATTERN = /(?:discord\.gg|discord(?:app)?\.com\/invite)\/([A-Za-z0-9-]+)/gi;

function extractHosts(text) {
  const hosts = [];
  for (const match of String(text || '').matchAll(URL_PATTERN)) {
    try {
      hosts.push(new URL(match[0]).hostname.toLowerCase());
    } catch {
      // not a complete URL, skip it
    }
  }
  return hosts;
}

function matchesDomain(host, domain) {
  return host === domain || host.endsWith(`.${domain}`);
}

function isOfficialHost(host) {
  return guardConfig.officialDomains.some((domain) => matchesDomain(host, domain));
}

/** the suspicious domains in a message (blocked, or copying a brand without being official) */
function findSuspiciousHosts(text) {
  return extractHosts(text).filter((host) => {
    if (guardConfig.blockedDomains.some((domain) => matchesDomain(host, domain))) return true;
    if (isOfficialHost(host)) return false;
    return guardConfig.brandTokens.some((token) => host.includes(token));
  });
}

/** every invite code in a message, without duplicates */
function extractInviteCodes(text) {
  const codes = new Set();
  for (const match of String(text || '').matchAll(INVITE_PATTERN)) {
    codes.add(match[1]);
  }
  return [...codes];
}

module.exports = { extractHosts, isOfficialHost, findSuspiciousHosts, extractInviteCodes };
