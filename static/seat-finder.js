// 独立算法。传入整张座位图（含不可售座位），不读取 DOM，不修改输入。
function findGroups(seats, count, zone = 'middle') {
  const targets = { front: 0.18, middle: 0.56, back: 0.86 };
  if (!Number.isInteger(count) || count < 1 || count > 12 ||
      !Object.hasOwn(targets, zone) || !seats.length) return [];

  const rows = new Map();
  let height = 0, width = 0;
  for (const seat of seats) {
    height = Math.max(height, seat.row);
    width = Math.max(width, seat.col);
    if (!seat.available || seat.type !== 'standard') continue;
    if (!rows.has(seat.row)) rows.set(seat.row, new Map());
    rows.get(seat.row).set(seat.col, seat);
  }

  const groups = [];
  for (const [row, line] of rows) {
    for (const start of line.keys()) {
      const block = [];
      for (let col = start; col < start + count && line.has(col); col++) {
        block.push(line.get(col));
      }
      if (block.length !== count) continue;
      const end = start + count - 1;
      // 左右各剩一个独立的普通空座时，分别记一次。过道、特殊座位都是边界。
      const singles = Number(line.has(start - 1) && !line.has(start - 2)) +
                      Number(line.has(end + 1) && !line.has(end + 2));
      const offset = (start + end - width - 1) / 2;
      const depth = Math.abs(row - (1 + (height - 1) * targets[zone]));
      const score = depth / height + Math.abs(offset) / width + 0.18 * singles;
      groups.push({ block, row, start, end, singles, offset, score });
    }
  }
  return groups.sort((a, b) => a.score - b.score || a.row - b.row || a.start - b.start);
}

if (typeof module !== 'undefined') module.exports = { findGroups };
