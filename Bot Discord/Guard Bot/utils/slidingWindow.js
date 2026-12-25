// utils/slidingWindow.js
// Counts events per key inside a sliding time window (in memory)

function createSlidingCounter(windowMs) {
  const hits = new Map();

  function prune(now) {
    for (const [key, times] of hits) {
      const kept = times.filter((time) => now - time < windowMs);
      if (kept.length === 0) hits.delete(key);
      else hits.set(key, kept);
    }
  }

  return {
    /** records one hit and returns how many hits are inside the current window */
    hit(key, now = Date.now()) {
      const times = (hits.get(key) || []).filter((time) => now - time < windowMs);
      times.push(now);
      hits.set(key, times);

      if (hits.size > 10000) prune(now);
      return times.length;
    },

    count(key, now = Date.now()) {
      return (hits.get(key) || []).filter((time) => now - time < windowMs).length;
    },

    reset(key) {
      hits.delete(key);
    },
  };
}

module.exports = { createSlidingCounter };
