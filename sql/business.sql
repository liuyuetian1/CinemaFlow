CREATE OR REPLACE VIEW v_session_ticket AS
SELECT s.session_id,s.start_time,s.movie_id,s.hall_id,COUNT(ss.ss_id) capacity,
 COUNT(IF(ss.status='available',1,NULL)) available,COUNT(IF(ss.status='locked',1,NULL)) locked,
 COUNT(IF(ss.status='sold',1,NULL)) sold,
 COALESCE(ROUND(100*COUNT(IF(ss.status='sold',1,NULL))/NULLIF(COUNT(ss.ss_id),0),1),0) occupancy
FROM t_session s LEFT JOIN t_session_seat ss USING(session_id) GROUP BY s.session_id;

CREATE OR REPLACE VIEW v_movie_boxoffice AS
SELECT m.movie_id,m.title,COUNT(DISTINCT s.session_id) shows,
 COALESCE(SUM(o.ticket_count),0) admissions,COALESCE(SUM(o.pay_amount),0) revenue,
 COALESCE(ROUND(SUM(o.ticket_count)/NULLIF(COUNT(DISTINCT s.session_id),0),2),0) avg_admissions
FROM t_movie m LEFT JOIN t_session s USING(movie_id)
LEFT JOIN t_order o ON o.session_id=s.session_id AND o.status='paid' GROUP BY m.movie_id;

CREATE OR REPLACE VIEW v_member_consume AS
SELECT u.user_id,u.username,u.member_level,u.points,COALESCE(SUM(o.pay_amount),0) spending,MAX(o.pay_time) last_purchase
FROM t_user u LEFT JOIN t_order o ON o.user_id=u.user_id AND o.status='paid'
WHERE u.member_level>0 GROUP BY u.user_id;

CREATE OR REPLACE VIEW v_daily_report AS
SELECT day,SUM(orders) orders,SUM(tickets) tickets,SUM(receipts) receipts,SUM(returns_count) returns_count,
 SUM(refunds) refunds,SUM(fees) fees,SUM(receipts-refunds) net
FROM (
 SELECT DATE(pay_time) day,1 orders,ticket_count tickets,pay_amount receipts,0 returns_count,0 refunds,0 fees
 FROM t_order WHERE pay_time IS NOT NULL AND status IN ('paid','refunded')
 UNION ALL
 SELECT DATE(refund_time),0,0,0,1,pay_amount-refund_fee,refund_fee FROM t_order WHERE status='refunded'
) ledger GROUP BY day;

DELIMITER $$
CREATE TRIGGER IF NOT EXISTS trg_ticket_before_insert BEFORE INSERT ON t_ticket FOR EACH ROW
BEGIN
 IF NEW.check_status<>'unchecked' OR NOT EXISTS(
 SELECT 1 FROM t_session_seat WHERE session_id=NEW.session_id AND seat_id=NEW.seat_id
 AND status='locked' AND order_id=NEW.order_id AND price=NEW.price) THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='出票失败，座位未被本单锁定'; END IF;
END$$

CREATE TRIGGER IF NOT EXISTS trg_ticket_after_insert AFTER INSERT ON t_ticket FOR EACH ROW
BEGIN
 UPDATE t_session_seat SET status='sold', lock_time=NULL WHERE session_id=NEW.session_id AND seat_id=NEW.seat_id;
END$$

CREATE TRIGGER IF NOT EXISTS trg_coupon_used AFTER UPDATE ON t_order FOR EACH ROW
BEGIN
 IF NEW.status='paid' AND OLD.status='pending' AND NEW.coupon_id IS NOT NULL THEN
 UPDATE t_coupon SET status='used',used_order_id=NEW.order_id WHERE coupon_id=NEW.coupon_id
 AND user_id=NEW.user_id AND status='unused' AND expire_time>NOW();
 IF ROW_COUNT()<>1 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='优惠券无法使用'; END IF;
 END IF;
END$$

CREATE TRIGGER IF NOT EXISTS trg_order_refund AFTER UPDATE ON t_order FOR EACH ROW
BEGIN
 IF (NEW.status='refunded' AND OLD.status='paid') OR (NEW.status='cancelled' AND OLD.status='pending') THEN
 UPDATE t_session_seat SET status='available',order_id=NULL,lock_time=NULL WHERE order_id=NEW.order_id;
 IF NEW.status='refunded' THEN
 IF EXISTS(SELECT 1 FROM t_ticket WHERE order_id=NEW.order_id AND check_status='checked') THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='已检票，无法退款'; END IF;
 UPDATE t_ticket SET check_status='refunded' WHERE order_id=NEW.order_id;
 UPDATE t_coupon SET status=IF(expire_time>NOW(),'unused','expired'),used_order_id=NULL WHERE used_order_id=NEW.order_id;
 END IF;
 END IF;
END$$

CREATE PROCEDURE IF NOT EXISTS sp_lock_seat(IN buyer INT UNSIGNED, IN showing INT UNSIGNED, IN seats JSON)
BEGIN
 DECLARE n,idx,current_seat,previous_seat,oid INT UNSIGNED DEFAULT 0;
 DECLARE st VARCHAR(20);
 DECLARE amount,unit_price DECIMAL(10,2) DEFAULT 0;
 DECLARE seat_cursor CURSOR FOR SELECT id FROM JSON_TABLE(seats,'$[*]' COLUMNS(id INT PATH '$' ERROR ON ERROR)) j ORDER BY id;
 DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
 START TRANSACTION;
 SET n=JSON_LENGTH(seats);
 IF seats IS NULL OR JSON_TYPE(seats)<>'ARRAY' OR n NOT BETWEEN 1 AND 12 THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='请选择 1 至 12 个座位'; END IF;
 IF NOT EXISTS(SELECT 1 FROM t_session WHERE session_id=showing AND status='on_sale' AND start_time>NOW() FOR SHARE)
 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='场次已停止售票'; END IF;
 OPEN seat_cursor;
 WHILE idx<n DO
 FETCH seat_cursor INTO current_seat;
 SET st=NULL;
 SELECT status,price INTO st,unit_price FROM t_session_seat
 WHERE session_id=showing AND seat_id=current_seat FOR UPDATE;
 IF st IS NULL OR st<>'available' OR current_seat=previous_seat THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='所选座位已被占用、重复或无效，请重新选座'; END IF;
 SET amount=amount+unit_price,idx=idx+1,previous_seat=current_seat;
 END WHILE;
 CLOSE seat_cursor;
 INSERT INTO t_order(order_no,user_id,session_id,ticket_count,total_amount,pay_amount)
 VALUES(CONCAT('O',LEFT(REPLACE(UUID(),'-',''),28)),buyer,showing,n,amount,amount);
 SET oid=LAST_INSERT_ID();
 UPDATE t_session_seat ss JOIN JSON_TABLE(seats,'$[*]' COLUMNS(id INT PATH '$')) j ON j.id=ss.seat_id
 SET ss.order_id=oid,ss.lock_time=NOW(),ss.status='locked' WHERE ss.session_id=showing;
 INSERT INTO t_sys_log(user_id,module,action,target_id) VALUES(buyer,'order','lock',oid);
 COMMIT;
 SELECT oid order_id;
END$$

CREATE PROCEDURE IF NOT EXISTS sp_pay_order(IN buyer INT UNSIGNED,IN oid INT UNSIGNED,IN voucher INT UNSIGNED)
BEGIN
 DECLARE st,ctype VARCHAR(20);
 DECLARE showing,n,sid,done,issued INT DEFAULT 0;
 DECLARE amount,discount,discount_value_in,unit_price DECIMAL(10,2) DEFAULT 0;
 DECLARE created DATETIME;
 DECLARE seat_cursor CURSOR FOR SELECT seat_id,price FROM t_session_seat WHERE order_id=oid AND status='locked' ORDER BY seat_id FOR UPDATE;
 DECLARE CONTINUE HANDLER FOR NOT FOUND SET done=1;
 DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
 START TRANSACTION;
 SELECT status,create_time,session_id,total_amount,ticket_count INTO st,created,showing,amount,n
 FROM t_order WHERE order_id=oid AND user_id=buyer FOR UPDATE;
 IF st IS NULL OR st<>'pending' THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='订单无法重复支付'; END IF;
 IF created<=NOW()-INTERVAL 15 MINUTE OR NOT EXISTS(SELECT 1 FROM t_session WHERE session_id=showing AND start_time>NOW() AND status='on_sale' FOR SHARE)
 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='锁座超时或场次已停售'; END IF;
 IF voucher IS NOT NULL THEN
 SELECT coupon_type,discount_value INTO ctype,discount_value_in FROM t_coupon
 WHERE coupon_id=voucher AND user_id=buyer AND status='unused' AND expire_time>NOW() AND threshold_amount<=amount FOR UPDATE;
 IF ctype IS NULL THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='优惠券不适用于此订单'; END IF;
 SET discount=LEAST(amount,IF(ctype='fixed',discount_value_in,ROUND(amount*discount_value_in/100,2)));
 END IF;
 UPDATE t_user SET balance=balance-(amount-discount),points=points+FLOOR(amount-discount)
 WHERE user_id=buyer AND status=1 AND balance>=amount-discount;
 IF NOT EXISTS (SELECT 1 FROM t_user WHERE user_id=buyer AND status=1) OR (ROW_COUNT()<>1 AND amount>discount) THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='模拟余额不足或账号不可用'; END IF;
 OPEN seat_cursor;
 issue_loop: LOOP
 FETCH seat_cursor INTO sid,unit_price;
 IF done THEN LEAVE issue_loop; END IF;
 INSERT INTO t_ticket(ticket_code,order_id,session_id,seat_id,price)
 VALUES(CONCAT('T',LEFT(REPLACE(UUID(),'-',''),28)),oid,showing,sid,unit_price);
 SET issued=issued+1;
 END LOOP;
 CLOSE seat_cursor;
 IF issued<>n THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='锁定座位数量与订单不符'; END IF;
 UPDATE t_order SET coupon_id=voucher,discount_amount=discount,pay_amount=amount-discount,status='paid',pay_time=NOW() WHERE order_id=oid;
 INSERT INTO t_sys_log(user_id,module,action,target_id) VALUES(buyer,'order','pay',oid);
 COMMIT;
END$$

CREATE PROCEDURE IF NOT EXISTS sp_refund_order(IN buyer INT UNSIGNED,IN oid INT UNSIGNED)
BEGIN
 DECLARE st VARCHAR(20);
 DECLARE starts DATETIME;
 DECLARE showing INT;
 DECLARE amount,returned DECIMAL(10,2);
 DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
 START TRANSACTION;
 SELECT status,pay_amount,session_id INTO st,amount,showing FROM t_order WHERE order_id=oid AND user_id=buyer FOR UPDATE;
 IF st IS NULL OR st<>'paid' THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='仅已支付的订单可退款'; END IF;
 SELECT start_time INTO starts FROM t_session WHERE session_id=showing;
 IF starts<=NOW() THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='已开场，不能退票'; END IF;
 IF EXISTS(SELECT 1 FROM t_ticket WHERE order_id=oid AND check_status='checked') THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='已检票，无法退款'; END IF;
 SET returned=ROUND(amount*IF(starts>=NOW()+INTERVAL 2 HOUR,0.9,0.5),2);
 UPDATE t_order SET status='refunded',refund_time=NOW(),refund_fee=amount-returned WHERE order_id=oid;
 UPDATE t_user SET balance=balance+returned,points=GREATEST(0,CAST(points AS SIGNED)-FLOOR(amount)) WHERE user_id=buyer;
 INSERT INTO t_sys_log(user_id,module,action,target_id) VALUES(buyer,'order','refund',oid);
 COMMIT;
END$$

CREATE PROCEDURE IF NOT EXISTS sp_daily_report(IN from_day DATE, IN to_day DATE)
BEGIN
 SELECT d.*,COALESCE(o.occupancy,0) occupancy,COALESCE(ROUND(100*r.returned/NULLIF(r.sales,0),1),0) refund_rate
 FROM (SELECT days.day,COALESCE(v.orders,0) orders,COALESCE(v.tickets,0) tickets,COALESCE(v.receipts,0) receipts,
 COALESCE(v.returns_count,0) returns_count,COALESCE(v.refunds,0) refunds,COALESCE(v.fees,0) fees,COALESCE(v.net,0) net
 FROM (SELECT day FROM v_daily_report UNION SELECT DATE(start_time) FROM t_session) days
 LEFT JOIN v_daily_report v USING(day)) d
 LEFT JOIN (SELECT DATE(start_time) day,ROUND(100*SUM(sold)/NULLIF(SUM(capacity),0),1) occupancy FROM v_session_ticket GROUP BY DATE(start_time)) o USING(day)
 LEFT JOIN (SELECT DATE(pay_time) day,COUNT(*) sales,SUM(status='refunded') returned FROM t_order WHERE pay_time IS NOT NULL GROUP BY DATE(pay_time)) r USING(day)
 WHERE d.day BETWEEN from_day AND to_day ORDER BY d.day DESC;
END$$

CREATE EVENT IF NOT EXISTS ev_release_lock ON SCHEDULE EVERY 1 MINUTE DO
 UPDATE t_order SET status='cancelled',cancel_time=NOW() WHERE status='pending' AND create_time<=NOW()-INTERVAL 15 MINUTE$$
DELIMITER ;
