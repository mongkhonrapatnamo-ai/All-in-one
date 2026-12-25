// tests/slidingWindow.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const { createSlidingCounter } = require('../utils/slidingWindow');

test('counts only hits still inside the window', () => {
  const counter = createSlidingCounter(10000);
  assert.equal(counter.hit('a', 1000), 1);
  assert.equal(counter.hit('a', 5000), 2);
  // the first hit (1000) has expired; 5000 and 11001 are left
  assert.equal(counter.hit('a', 11001), 2);
  assert.equal(counter.count('a', 30000), 0);
});

test('different keys are counted separately', () => {
  const counter = createSlidingCounter(10000);
  counter.hit('a', 1000);
  counter.hit('a', 2000);
  assert.equal(counter.hit('b', 2000), 1);
  assert.equal(counter.count('a', 2000), 2);
});

test('reset clears the count for that key', () => {
  const counter = createSlidingCounter(10000);
  counter.hit('a', 1000);
  counter.reset('a');
  assert.equal(counter.count('a', 1000), 0);
});
