-- CinemaFlow · MySQL 8.0.46。由初始化程序在目标库执行。
SET NAMES utf8mb4;

-- 基础档案
CREATE TABLE IF NOT EXISTS t_user (
    user_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(40) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    real_name VARCHAR(60),
    phone VARCHAR(20) UNIQUE,
    role ENUM('customer', 'cashier', 'admin') NOT NULL DEFAULT 'customer',
    member_level TINYINT UNSIGNED NOT NULL DEFAULT 0,
    points INT UNSIGNED NOT NULL DEFAULT 0,
    balance DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (balance >= 0),
    status TINYINT UNSIGNED NOT NULL DEFAULT 1 CHECK (status IN (0, 1))
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS t_movie (
    movie_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    movie_code VARCHAR(20) NOT NULL UNIQUE,
    title VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    duration_min SMALLINT UNSIGNED NOT NULL CHECK (duration_min > 0),
    director VARCHAR(100),
    actors VARCHAR(255),
    release_date DATE,
    poster_url VARCHAR(500),
    description TEXT,
    status TINYINT UNSIGNED NOT NULL DEFAULT 0 CHECK (status IN (0, 1))
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS t_hall (
    hall_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    hall_name VARCHAR(60) NOT NULL UNIQUE,
    hall_type ENUM('2D', '3D', 'IMAX', '4DX') NOT NULL DEFAULT '2D',
    row_count SMALLINT UNSIGNED NOT NULL CHECK (row_count > 0),
    col_count SMALLINT UNSIGNED NOT NULL CHECK (col_count > 0),
    seat_total INT UNSIGNED GENERATED ALWAYS AS (row_count * col_count) STORED,
    status TINYINT UNSIGNED NOT NULL DEFAULT 1 CHECK (status IN (0, 1))
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS t_seat (
    seat_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    hall_id INT UNSIGNED NOT NULL,
    row_no SMALLINT UNSIGNED NOT NULL CHECK (row_no > 0),
    col_no SMALLINT UNSIGNED NOT NULL CHECK (col_no > 0),
    seat_type ENUM('standard', 'couple', 'accessible') NOT NULL DEFAULT 'standard',
    status TINYINT UNSIGNED NOT NULL DEFAULT 1 CHECK (status IN (0, 1)),
    CONSTRAINT uq_seat_position UNIQUE (hall_id, row_no, col_no),
    CONSTRAINT fk_seat_hall FOREIGN KEY (hall_id) REFERENCES t_hall (hall_id)
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS t_session (
    session_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_no VARCHAR(24) NOT NULL UNIQUE,
    movie_id INT UNSIGNED NOT NULL,
    hall_id INT UNSIGNED NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    base_price DECIMAL(8,2) NOT NULL CHECK (base_price >= 0),
    language_version VARCHAR(40) NOT NULL,
    status ENUM('scheduled', 'on_sale', 'ended', 'cancelled') NOT NULL DEFAULT 'scheduled',
    CONSTRAINT uq_session_hall_start UNIQUE (hall_id, start_time),
    CONSTRAINT chk_session_time CHECK (end_time > start_time),
    CONSTRAINT fk_session_movie FOREIGN KEY (movie_id) REFERENCES t_movie (movie_id),
    CONSTRAINT fk_session_hall FOREIGN KEY (hall_id) REFERENCES t_hall (hall_id)
) ENGINE = InnoDB;

-- 优惠券先建表。建完订单表再添加 used_order_id 的外键。
CREATE TABLE IF NOT EXISTS t_coupon (
    coupon_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id INT UNSIGNED NOT NULL,
    coupon_name VARCHAR(80) NOT NULL,
    coupon_type ENUM('fixed', 'percentage') NOT NULL,
    threshold_amount DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (threshold_amount >= 0),
    discount_value DECIMAL(8,2) NOT NULL CHECK (discount_value > 0),
    status ENUM('unused', 'used', 'expired') NOT NULL DEFAULT 'unused',
    receive_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expire_time DATETIME NOT NULL,
    used_order_id INT UNSIGNED UNIQUE,
    CONSTRAINT chk_coupon_dates CHECK (expire_time > receive_time),
    CONSTRAINT chk_coupon_percent CHECK (coupon_type <> 'percentage' OR discount_value <= 100),
    CONSTRAINT fk_coupon_user FOREIGN KEY (user_id) REFERENCES t_user (user_id)
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS t_order (
    order_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    order_no VARCHAR(30) NOT NULL UNIQUE,
    user_id INT UNSIGNED NOT NULL,
    session_id INT UNSIGNED NOT NULL,
    ticket_count SMALLINT UNSIGNED NOT NULL CHECK (ticket_count > 0),
    total_amount DECIMAL(10,2) NOT NULL CHECK (total_amount >= 0),
    discount_amount DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (discount_amount >= 0),
    pay_amount DECIMAL(10,2) NOT NULL CHECK (pay_amount >= 0),
    coupon_id INT UNSIGNED,
    status ENUM('pending', 'paid', 'cancelled', 'refunded') NOT NULL DEFAULT 'pending',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    pay_time DATETIME,
    cancel_time DATETIME,
    refund_time DATETIME,
    refund_fee DECIMAL(10,2) NOT NULL DEFAULT 0,
    CONSTRAINT uq_order_session UNIQUE (order_id, session_id),
    CONSTRAINT chk_order_payment CHECK (pay_amount = total_amount - discount_amount),
    CONSTRAINT chk_order_refund_fee CHECK (refund_fee BETWEEN 0 AND pay_amount),
    CONSTRAINT fk_order_user FOREIGN KEY (user_id) REFERENCES t_user (user_id),
    CONSTRAINT fk_order_session FOREIGN KEY (session_id) REFERENCES t_session (session_id),
    CONSTRAINT fk_order_coupon FOREIGN KEY (coupon_id) REFERENCES t_coupon (coupon_id)
) ENGINE = InnoDB;

SET @cinema_coupon_fk = IF(
    EXISTS (
        SELECT 1
        FROM information_schema.REFERENTIAL_CONSTRAINTS
        WHERE CONSTRAINT_SCHEMA = DATABASE()
          AND TABLE_NAME = 't_coupon'
          AND CONSTRAINT_NAME = 'fk_coupon_order'
    ),
    'DO 0',
    'ALTER TABLE t_coupon ADD CONSTRAINT fk_coupon_order FOREIGN KEY (used_order_id) REFERENCES t_order (order_id)'
);
PREPARE cinema_coupon_fk FROM @cinema_coupon_fk;
EXECUTE cinema_coupon_fk;
DEALLOCATE PREPARE cinema_coupon_fk;

CREATE TABLE IF NOT EXISTS t_session_seat (
    ss_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_id INT UNSIGNED NOT NULL,
    seat_id INT UNSIGNED NOT NULL,
    price DECIMAL(8,2) NOT NULL CHECK (price >= 0),
    status ENUM('available', 'locked', 'sold') NOT NULL DEFAULT 'available',
    order_id INT UNSIGNED,
    lock_time DATETIME,
    CONSTRAINT uq_session_seat UNIQUE (session_id, seat_id),
    KEY ix_session_seat_status (session_id, status),
    CONSTRAINT chk_session_seat_state CHECK (
        (status = 'available' AND order_id IS NULL AND lock_time IS NULL)
        OR (status = 'locked' AND order_id IS NOT NULL AND lock_time IS NOT NULL)
        OR (status = 'sold' AND order_id IS NOT NULL AND lock_time IS NULL)
    ),
    CONSTRAINT fk_session_seat_session FOREIGN KEY (session_id) REFERENCES t_session (session_id),
    CONSTRAINT fk_session_seat_seat FOREIGN KEY (seat_id) REFERENCES t_seat (seat_id),
    CONSTRAINT fk_session_seat_order FOREIGN KEY (order_id, session_id)
        REFERENCES t_order (order_id, session_id)
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS t_ticket (
    ticket_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    ticket_code VARCHAR(30) NOT NULL UNIQUE,
    order_id INT UNSIGNED NOT NULL,
    session_id INT UNSIGNED NOT NULL,
    seat_id INT UNSIGNED NOT NULL,
    price DECIMAL(8,2) NOT NULL CHECK (price >= 0),
    check_status ENUM('unchecked', 'checked', 'refunded') NOT NULL DEFAULT 'unchecked',
    check_time DATETIME,
    -- 保留退票历史。只有有效票参与同场同座的唯一性检查。
    active_seat_id INT UNSIGNED GENERATED ALWAYS AS (
        CASE WHEN check_status <> 'refunded' THEN seat_id END
    ) STORED,
    CONSTRAINT uq_ticket_active_seat UNIQUE (session_id, active_seat_id),
    CONSTRAINT chk_ticket_check_time CHECK (
        (check_status = 'checked' AND check_time IS NOT NULL)
        OR (check_status <> 'checked' AND check_time IS NULL)
    ),
    CONSTRAINT fk_ticket_order FOREIGN KEY (order_id, session_id)
        REFERENCES t_order (order_id, session_id),
    CONSTRAINT fk_ticket_session_seat FOREIGN KEY (session_id, seat_id)
        REFERENCES t_session_seat (session_id, seat_id)
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS t_sys_log (
    log_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id INT UNSIGNED,
    module VARCHAR(40) NOT NULL,
    action VARCHAR(40) NOT NULL,
    target_id INT UNSIGNED,
    detail VARCHAR(500),
    ip VARCHAR(45),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY ix_log_created_at (created_at),
    KEY ix_log_user_created_at (user_id, created_at),
    CONSTRAINT fk_log_user FOREIGN KEY (user_id) REFERENCES t_user (user_id)
) ENGINE = InnoDB;
