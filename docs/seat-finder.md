# 把同行选座用到自己的项目里

[在线体验](https://liuyuetian1.github.io/CinemaFlow/)或解压后双击 [examples/seats.html](../examples/seats.html)。两者共用一套模拟数据和选座逻辑。场景切换时重新绘制座位图，刷新后恢复初始状态。网页本身不需要 Node.js。

## 先改一排座位

打开示例的 `layouts`，每个字符串表示从左往右的一排。点号是普通空座，空格是过道，`X` 表示已售，`L` 表示锁定，`A` 表示无障碍座。

试着把一排改成 `.. ..`，把其余几排都改为 `XXXXX`。选 3 人时系统不会跨过道凑出 3 个座位。删除中间的空格后，这一排就能提供两个不同的三连座方案。

## 只用算法

复制 [seat-finder.js](../static/seat-finder.js)，在页面加载这个普通脚本就能调用 `findGroups`。在 Node.js 里也能直接运行以下例子，工作目录为项目根目录。

```js
const { findGroups } = require('./static/seat-finder.js');
const seats = [1, 2, 3, 4].map(col => ({
  row: 1, col, available: true, type: 'standard'
}));
const groups = findGroups(seats, 2, 'middle');
console.log(groups.map(g => g.block.map(s => s.col)));
// [[1, 2], [3, 4], [2, 3]]
```

输入整厅座位，排号和列号从 1 起，第一排靠近银幕。每个位置唯一。保留已售及锁定座位，标记为 `available: false`，这样计算中线时仍能知道影厅宽度。过道要留空列，两个区域不能把列号紧挨着编。人数为 1 到 12 的整数，偏好可用 `front`、`middle`、`back`。结果为空时保留手选座位。

## 为什么两个人坐四连座时优先靠边

只看同排相邻的可售普通座。假设整厅只有一排四座，选中间两席后，左右两边会各留一个单座。选左两席或右两席能给另一对观众留下连座。

每组的分数越小，排序越靠前。分数由三部分相加得到。

| 项目 | 计算方式 |
| --- | --- |
| 前后位置 | 与目标排的距离除以总排数。目标在第一排到末排之间的 18%、56% 或 86% 处 |
| 左右位置 | 组合中心与影厅中线的距离除以总列数 |
| 新增单座 | 选完后，左右紧邻处每多出一个孤立的可售普通座，加 0.18 |

在四座例子中，选边上两席的横向分为 0.25。选中间两席的横向分为 0，但新增单座加分为 0.36。并列时按排号、起始列号排序。你可以修改 `targets` 和 `0.18 * singles` 后观察变化。这是对座位布局的简单估计，没有使用真实视角、银幕尺寸或音响测量数据。

## 连接界面和订单

- [seating.js](../static/seating.js) 从复选框读取位置、座型、可售性和价格，控制换组、手选、清空与金额预览。[seating.css](../static/seating.css) 和 [cinema.css](../static/cinema.css) 提供样式。
- [seats.html](../templates/seats.html) 使用数据库里的场次座位。无障碍座和情侣座可手选，自动推荐只使用普通座。页面打开期间，其他人可能已经买走同一个座位。
- 点击锁座才向 [ticketing.py](../app/routes/ticketing.py) 提交座位编号。价格与库存由 [MySQL](../sql/business.sql) 校验，推荐结果没有预留效力。继续阅读[购票事务](booking.md)。
- 项目根目录运行 `node --test tests/seats.test.cjs` 可运行算法测试。复用源码时请保留 [MIT 许可](../LICENSE)。
