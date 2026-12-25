// Spam guard: one person pressing buttons / commands too fast gets ignored for a moment,
// so nobody can flood the bot, the log channel or Discord's rate limits.
const WINDOW_MS = 10e3;
const LIMIT = 6;          // actions per 10 seconds per person
const hits = new Map();   // userId -> { n, reset, warned }

function check(userId) {
  const now = Date.now();
  let h = hits.get(userId);
  if (!h || now > h.reset) {
    h = { n: 0, reset: now + WINDOW_MS, warned: false };
    hits.set(userId, h);
  }
  h.n++;
  if (h.n <= LIMIT) return 'ok';
  if (!h.warned) { h.warned = true; return 'warn'; }
  return 'drop';
}

// simple named cooldowns, e.g. one panel post per 30 s per staff member
const cooldowns = new Map();
function cooldown(key, ms) {
  const now = Date.now();
  const until = cooldowns.get(key) || 0;
  if (until > now) return until - now;
  cooldowns.set(key, now + ms);
  return 0;
}

setInterval(() => {
  const now = Date.now();
  for (const [k, v] of hits) if (now > v.reset) hits.delete(k);
  for (const [k, v] of cooldowns) if (now > v) cooldowns.delete(k);
}, 60e3).unref();

module.exports = { check, cooldown };
