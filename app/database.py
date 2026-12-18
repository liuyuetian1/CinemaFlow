import os
from contextlib import contextmanager

import pymysql

OPTIONS = dict(
    host="127.0.0.1",
    port=int(os.getenv("CINEMAFLOW_DB_PORT", "3306")),
    user=os.getenv("CINEMAFLOW_DB_USER", "root"),
    database="cinemaflow",
    charset="utf8mb4",
    cursorclass=pymysql.cursors.DictCursor,
    init_command="SET time_zone='+08:00'",
    connect_timeout=5,
)
PASSWORD = os.environ.pop("CINEMAFLOW_DB_PASSWORD", None)


def connect(*, server_only=False):
    options = OPTIONS.copy()
    if server_only:
        options.pop("database")
    return pymysql.connect(**options, password=PASSWORD or "", autocommit=True)


@contextmanager
def transaction():
    with connect() as db:
        db.begin()
        try:
            with db.cursor() as cur:
                yield cur
            db.commit()
        except Exception:
            db.rollback()
            raise


def query(sql, args=None):
    with connect() as db, db.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchall()


def one(sql, args=None):
    rows = query(sql, args)
    return rows[0] if rows else None


def expire():
    query(
        "UPDATE t_order SET status='cancelled',cancel_time=NOW() WHERE status='pending' "
        "AND create_time<=NOW()-INTERVAL 15 MINUTE"
    )
