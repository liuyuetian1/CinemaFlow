# 从一次购票请求读懂 CinemaFlow

从项目根目录的 [run.py](../run.py) 开始。启动程序先初始化 MySQL，再把 [create_app](../app/__init__.py) 创建的 Flask 应用交给 Waitress。浏览器通过 HTTP 与 Flask 通信，数据库密码仅在服务端使用。

## 在 PyCharm 中跟一次请求

| 网页动作 | 代码入口 | 建议观察 |
| --- | --- | --- |
| 搜索片名 | [catalogue.py](../app/routes/catalogue.py) 的 movies | 查询参数如何绑定到 SQL |
| 点击未登录的场次 | [common.py](../app/common.py) 的 roles 与 [auth.py](../app/routes/auth.py) 的 login | 登录后如何回到原场次 |
| 选择座位 | [ticketing.py](../app/routes/ticketing.py) 的 seats | 表单如何携带多个 seat 值 |
| 确认并锁座 | [booking.py](../app/services/booking.py) 的 hold | 编号列表如何转换为 JSON |
| 支付或退票 | [business.sql](../sql/business.sql) 的 sp_pay_order 和 sp_refund_order | 事务内的金额、票、积分与券 |
| 核销 | [booking.py](../app/services/booking.py) 的 check_in | 行锁和更新行数如何阻止重复检票 |
| 新增场次 | [management.py](../app/routes/management.py) 的 manage | 计算散场时间、拦截重叠、复制启用座位 |

## 两个时间尺度

```mermaid
sequenceDiagram
    participant A as 观众甲
    participant B as 观众乙
    participant DB as MySQL
    A->>DB: 请求场次 S 的座位 X
    DB->>DB: 锁行并确认可售
    B->>DB: 同时请求 S 的 X
    DB->>DB: 甲写入订单和 locked 后提交
    DB-->>A: 返回待支付订单
    DB-->>B: 读到已占用，整单回滚
    A->>DB: 在支付截止时间前提交
    DB->>DB: 验证订单、扣款、逐座出票、核券
    DB-->>A: 返回已支付订单和票码
```

谁先取得锁由数据库调度决定。甲提交后不再持有行锁。之后的 15 分钟内，业务状态仍为 locked。若用户迟迟不付款，定时事件或页面清理会取消订单，触发器随之释放座位。支付时即使清理尚未执行，也会拒绝超时订单。

## 在 Workbench 中查看历史票

在演示站先完成买票、退票、同座重售。下面的只读查询列出同一个座位历次出票的状态，不需要预先猜订单编号。

```sql
USE cinemaflow;
SELECT t.session_id, t.seat_id, t.order_id, t.check_status,
       t.active_seat_id, o.pay_amount, o.refund_fee
FROM t_ticket AS t
JOIN t_order AS o ON o.order_id = t.order_id
WHERE (t.session_id, t.seat_id) IN (
    SELECT session_id, seat_id
    FROM t_ticket
    GROUP BY session_id, seat_id
    HAVING COUNT(*) > 1
)
ORDER BY t.session_id, t.seat_id, t.ticket_id;
```

[base.sql](../sql/base.sql) 中的生成列 active_seat_id 在退票后为 NULL。原始 seat_id 保留，所以旧票仍能查到。同一场次的非空 active_seat_id 受联合唯一键限制。

## 如何判断并发测试有效

[验收脚本](../tests/acceptance.py) 注册两名观众，各自保留 Cookie 和表单令牌，使用 Barrier 同步发起提交。成功请求跟随重定向后返回 200，冲突返回 409。测试随后独立查询库存和订单，检查该场次只有一笔待支付订单，再混合提交一个空座和一个已锁座位，验证空座仍可用。

这个实验覆盖两个会话争用同一记录，无法据此估计大量并发请求下的吞吐量。
