const { test } = require('node:test');
const assert = require('node:assert/strict');
const { findGroups } = require('../static/seat-finder.js');

function line(pattern, row = 1) {
  return [...pattern].map((ch, i) => ({
    row, col: i + 1, available: ch !== 'X',
    type: ch === 'A' ? 'accessible' : ch === 'C' ? 'couple' : 'standard'
  })).filter((_, i) => pattern[i] !== ' ');
}
test('空厅优先中线，结果与输入顺序无关', () => {
  const seats = line('........');
  const groups = findGroups(seats, 2);
  assert.equal(groups.length, 7);
  assert.equal(groups[0].start, 4);
  assert.deepEqual(groups, findGroups([...seats].reverse(), 2));
});
test('不跨排、过道、不可售座或特殊座', () => {
  for (const gap of [' ', 'X', 'A', 'C']) {
    assert.deepEqual(findGroups(line('..' + gap + '..'), 3), []);
  }
  assert.deepEqual(findGroups([...line('..'), ...line('  ..', 2)], 3), []);
});
test('偏好区域影响推荐', () => {
  const seats = Array.from({length: 5}, (_, i) => line('....', i + 1)).flat();
  assert.deepEqual(['front','middle','back'].map(zone => findGroups(seats,2,zone)[0].row), [2,3,4]);
});
test('避免把四连座中间抽走后留下两个单座', () => {
  const choices = findGroups(line('....'), 2);
  assert.equal(choices[0].singles, 0);
  assert.equal(choices[2].singles, 2);
});
test('支持单人及 12 人上限，拒绝非法输入', () => {
  const seats = line('.'.repeat(13));
  assert.equal(findGroups(seats, 1).length, 13);
  assert.equal(findGroups(seats, 12).length, 2);
  for (const n of [0, -1, 1.5, 13]) assert.deepEqual(findGroups(seats, n), []);
  assert.deepEqual(findGroups([], 1), []);
});
