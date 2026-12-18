-- 演示数据：10 部影片、10 个影厅，每个影厅 4 排 8 座。
-- 每部影片有一场演示排片和一笔已支付订单，账户仅用于数据库演示。
DROP TEMPORARY TABLE IF EXISTS tmp_cinema_demo_movies;
CREATE TEMPORARY TABLE tmp_cinema_demo_movies (
    n TINYINT UNSIGNED PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    duration_min SMALLINT UNSIGNED NOT NULL
) ENGINE = InnoDB;

INSERT INTO tmp_cinema_demo_movies (n, title, category, duration_min) VALUES
    (1, '月光列车', '剧情', 103),
    (2, '风从海上来', '爱情', 112),
    (3, '深空回声', '科幻', 126),
    (4, '被遗忘的邮差', '悬疑', 109),
    (5, '小猫去旅行', '动画', 88),
    (6, '江河以北', '纪录片', 97),
    (7, '最后一局', '运动', 115),
    (8, '城南奇遇', '喜剧', 94),
    (9, '山顶的灯', '剧情', 105),
    (10, '失落的坐标', '冒险', 119);

START TRANSACTION;

INSERT INTO t_user (username, password_hash, real_name, member_level, points, status)
SELECT CONCAT('demo_cinema_', LPAD(d.n, 2, '0')), '!demo-account-disabled',
       CONCAT('演示观众', d.n), 1, 35, 0
FROM tmp_cinema_demo_movies AS d
WHERE NOT EXISTS (
    SELECT 1 FROM t_user AS u WHERE u.username = CONCAT('demo_cinema_', LPAD(d.n, 2, '0'))
);

INSERT INTO t_movie (movie_code, title, category, duration_min, poster_url, description, status)
SELECT CONCAT('DEMO-M', LPAD(d.n, 2, '0')), d.title, d.category, d.duration_min,
       CONCAT('/static/art/',LPAD(d.n,2,'0'),'.webp'), CASE d.n
       WHEN 1 THEN '末班列车穿过群山，车窗外的月光照亮了一封迟到十年的信。'
       WHEN 2 THEN '海风吹动旧船帆。阔别多年的两个人在小岛的最后一个夏天再次相遇。'
       WHEN 3 THEN '一段来自失联飞船的呼救信号，将一名宇航员引向陌生行星。'
       WHEN 4 THEN '邮差在雨夜接到最后一封信，收件人却是十年前失踪的自己。'
       WHEN 5 THEN '小橘猫背上行囊，循着一张明信片寻找传说中的云朵小镇。'
       WHEN 6 THEN '沿着河流向北，记录渔民与四季更迭中的山川。'
       WHEN 7 THEN '倒计时还剩三秒，年轻的控球后卫必须做出选择。'
       WHEN 8 THEN '两个路痴骑着一辆旧摩托，在陌生城市里寻找婚礼现场。'
       WHEN 9 THEN '守塔人准备离开海岛，暴风雨却送来一位意想不到的客人。'
       WHEN 10 THEN '一份没有终点的地图，将探险队带入雨林深处的失落遗迹。'
       END, 1
FROM tmp_cinema_demo_movies AS d
WHERE NOT EXISTS (
    SELECT 1 FROM t_movie AS m WHERE m.movie_code = CONCAT('DEMO-M', LPAD(d.n, 2, '0'))
);

INSERT INTO t_hall (hall_name, hall_type, row_count, col_count)
SELECT CONCAT('光幕厅 ', LPAD(d.n, 2, '0')),
       CASE WHEN d.n = 3 THEN 'IMAX' WHEN d.n = 5 THEN '3D' ELSE '2D' END,
       4, 8
FROM tmp_cinema_demo_movies AS d
WHERE NOT EXISTS (
    SELECT 1 FROM t_hall AS h WHERE h.hall_name = CONCAT('光幕厅 ', LPAD(d.n, 2, '0'))
);

INSERT INTO t_seat (hall_id, row_no, col_no, seat_type)
SELECT h.hall_id, layout.row_no, layout.col_no,
       CASE WHEN layout.row_no = 2 AND layout.col_no = 5 THEN 'accessible' ELSE 'standard' END
FROM tmp_cinema_demo_movies AS d
JOIN t_hall AS h ON h.hall_name = CONCAT('光幕厅 ', LPAD(d.n, 2, '0'))
CROSS JOIN (
    SELECT r.row_no,c.col_no FROM (SELECT 1 AS row_no UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4) r
    CROSS JOIN (SELECT 1 AS col_no UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8) c
) AS layout
WHERE NOT EXISTS (
    SELECT 1 FROM t_seat AS existing
    WHERE existing.hall_id = h.hall_id
      AND existing.row_no = layout.row_no AND existing.col_no = layout.col_no
);

INSERT INTO t_session (
    session_no, movie_id, hall_id, start_time, end_time, base_price, language_version, status
)
SELECT CONCAT('DEMO-S', LPAD(d.n, 2, '0')), m.movie_id, h.hall_id,
       TIMESTAMP(DATE_ADD(CURRENT_DATE, INTERVAL (FLOOR((d.n-1)/3)+1) DAY), '19:30:00'),
       DATE_ADD(
           TIMESTAMP(DATE_ADD(CURRENT_DATE, INTERVAL (FLOOR((d.n-1)/3)+1) DAY), '19:30:00'),
           INTERVAL m.duration_min MINUTE
       ),
       40.00, '国语', 'on_sale'
FROM tmp_cinema_demo_movies AS d
JOIN t_movie AS m ON m.movie_code = CONCAT('DEMO-M', LPAD(d.n, 2, '0'))
JOIN t_hall AS h ON h.hall_name = CONCAT('光幕厅 ', LPAD(d.n, 2, '0'))
WHERE NOT EXISTS (
    SELECT 1 FROM t_session AS s WHERE s.session_no = CONCAT('DEMO-S', LPAD(d.n, 2, '0'))
);

INSERT INTO t_coupon (
    user_id, coupon_name, coupon_type, threshold_amount, discount_value, expire_time
)
SELECT u.user_id, 'DEMO 满30减5', 'fixed', 30.00, 5.00, CURRENT_TIMESTAMP + INTERVAL 30 DAY
FROM tmp_cinema_demo_movies AS d
JOIN t_user AS u ON u.username = CONCAT('demo_cinema_', LPAD(d.n, 2, '0'))
WHERE NOT EXISTS (
    SELECT 1 FROM t_coupon AS c WHERE c.user_id = u.user_id AND c.coupon_name = 'DEMO 满30减5'
);

INSERT INTO t_order (
    order_no, user_id, session_id, ticket_count,
    total_amount, discount_amount, pay_amount, coupon_id, status, pay_time
)
SELECT CONCAT('DEMO-O', LPAD(d.n, 2, '0')), u.user_id, s.session_id, 1,
       40.00, 5.00, 35.00, c.coupon_id, 'paid', CURRENT_TIMESTAMP
FROM tmp_cinema_demo_movies AS d
JOIN t_user AS u ON u.username = CONCAT('demo_cinema_', LPAD(d.n, 2, '0'))
JOIN t_session AS s ON s.session_no = CONCAT('DEMO-S', LPAD(d.n, 2, '0'))
JOIN t_coupon AS c ON c.user_id = u.user_id AND c.coupon_name = 'DEMO 满30减5'
WHERE NOT EXISTS (
    SELECT 1 FROM t_order AS o WHERE o.order_no = CONCAT('DEMO-O', LPAD(d.n, 2, '0'))
);

UPDATE t_coupon AS c
JOIN t_order AS o ON o.coupon_id = c.coupon_id AND o.user_id = c.user_id
JOIN tmp_cinema_demo_movies AS d ON o.order_no = CONCAT('DEMO-O', LPAD(d.n, 2, '0'))
SET c.status = 'used', c.used_order_id = o.order_id
WHERE c.coupon_id > 0 AND o.status = 'paid' AND c.status = 'unused';

INSERT INTO t_session_seat (session_id, seat_id, price, status, order_id)
SELECT s.session_id, seat.seat_id, s.base_price,
       IF(o.order_id IS NULL, 'available', 'sold'), o.order_id
FROM tmp_cinema_demo_movies AS d
JOIN t_session AS s ON s.session_no = CONCAT('DEMO-S', LPAD(d.n, 2, '0'))
JOIN t_seat AS seat ON seat.hall_id = s.hall_id
LEFT JOIN t_order AS o ON o.order_no = CONCAT('DEMO-O', LPAD(d.n, 2, '0'))
    AND o.session_id = s.session_id AND o.status = 'paid'
    AND seat.row_no = 1 AND seat.col_no = 1
WHERE NOT EXISTS (
    SELECT 1 FROM t_session_seat AS ss WHERE ss.session_id = s.session_id AND ss.seat_id = seat.seat_id
);

INSERT INTO t_ticket (ticket_code, order_id, session_id, seat_id, price)
SELECT CONCAT('DEMO-T', LPAD(d.n, 2, '0')), o.order_id, o.session_id, ss.seat_id, ss.price
FROM tmp_cinema_demo_movies AS d
JOIN t_order AS o ON o.order_no = CONCAT('DEMO-O', LPAD(d.n, 2, '0')) AND o.status = 'paid'
JOIN t_session_seat AS ss ON ss.session_id = o.session_id AND ss.order_id = o.order_id
WHERE NOT EXISTS (
    SELECT 1 FROM t_ticket AS t WHERE t.ticket_code = CONCAT('DEMO-T', LPAD(d.n, 2, '0'))
);

INSERT INTO t_sys_log (user_id, module, action, target_id, detail, ip)
SELECT o.user_id, 'order', 'demo_paid', o.order_id, CONCAT('演示订单已支付：', o.order_no), '127.0.0.1'
FROM tmp_cinema_demo_movies AS d
JOIN t_order AS o ON o.order_no = CONCAT('DEMO-O', LPAD(d.n, 2, '0'))
WHERE NOT EXISTS (
    SELECT 1 FROM t_sys_log AS l WHERE l.action = 'demo_paid' AND l.target_id = o.order_id
);

COMMIT;
DROP TEMPORARY TABLE tmp_cinema_demo_movies;
