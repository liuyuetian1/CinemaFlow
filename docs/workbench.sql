-- CinemaFlow 查询练习。只读，默认连接本机 3306。
-- 可以全选运行，也可以将光标放到任意一条 SELECT 中，按 Ctrl+Enter。
USE cinemaflow;

-- 1. 确认连接和数据库名称
SELECT DATABASE() AS current_database, @@port AS mysql_port;
SHOW FULL TABLES FROM cinemaflow;

-- 2. 查看影片。最新添加的排在前面，编辑已有影片不会改变编号。
SELECT movie_id, movie_code, title, category, duration_min,
       IF(status = 1, '已上架', '已下架') AS movie_status,
       poster_url
FROM cinemaflow.t_movie
ORDER BY movie_id DESC;

-- 3. 影片、影厅与排片。上架但还没有排片的影片也会显示。
SELECT m.movie_id, m.title, h.hall_name, s.session_id, s.start_time,
       s.base_price, s.status, v.available, v.locked, v.sold
FROM cinemaflow.t_movie AS m
LEFT JOIN cinemaflow.t_session AS s ON s.movie_id = m.movie_id
LEFT JOIN cinemaflow.t_hall AS h ON h.hall_id = s.hall_id
LEFT JOIN cinemaflow.v_session_ticket AS v ON v.session_id = s.session_id
ORDER BY m.movie_id DESC, s.start_time DESC;

-- 4. 最近的订单、实付与手续费
SELECT o.order_id, m.title, o.status, o.ticket_count, o.total_amount,
       o.discount_amount, o.pay_amount, o.refund_fee, o.create_time
FROM cinemaflow.t_order AS o
JOIN cinemaflow.t_session AS s ON s.session_id = o.session_id
JOIN cinemaflow.t_movie AS m ON m.movie_id = s.movie_id
ORDER BY o.order_id DESC LIMIT 50;

-- 5. 影票与核销状态
SELECT ticket_id, order_id, session_id, seat_id, check_status, check_time
FROM cinemaflow.t_ticket ORDER BY ticket_id DESC LIMIT 50;
