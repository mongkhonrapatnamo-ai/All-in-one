// services/auditLog.js
// Finds who did something, from the server's audit log
// Normal events rarely say who did it, and the audit log can lag a little behind the event, so we retry
const guardConfig = require('../config/guard');
const { logAction } = require('../utils/logger');

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/**
 * Returns { entry, executor, error }
 * - entry: the audit log entry that matches the target and time (or null if none)
 * - executor: who did it (User), or null if unknown
 * - error: a message if the audit log could not be read (for example no View Audit Log permission)
 */
async function findAuditEntry(guild, { type, targetId = null }) {
  const { auditAttempts, auditRetryDelayMs, auditMaxAgeMs } = guardConfig.nuke;

  for (let attempt = 1; attempt <= auditAttempts; attempt += 1) {
    let logs;
    try {
      logs = await guild.fetchAuditLogs({ type, limit: 10 });
    } catch (err) {
      logAction(`Could not read the audit log: ${err.message}`, 'ERROR');
      return { entry: null, executor: null, error: err.message };
    }

    const now = Date.now();
    const entry = logs.entries.find(
      (item) => (targetId === null || item.targetId === targetId) && now - item.createdTimestamp <= auditMaxAgeMs
    );

    if (entry) {
      return { entry, executor: entry.executor || null, error: null };
    }
    if (attempt < auditAttempts) await sleep(auditRetryDelayMs);
  }

  return { entry: null, executor: null, error: null };
}

module.exports = { findAuditEntry };
