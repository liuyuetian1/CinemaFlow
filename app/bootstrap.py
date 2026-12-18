import getpass
import os
import sys
from pathlib import Path

import pymysql
from werkzeug.security import generate_password_hash

from . import database as db

ROOT = Path(__file__).resolve().parents[1]
ACCOUNTS = {
    "screen_guest": "customer",
    "screen_staff": "cashier",
    "screen_admin": "admin",
}


def statements(path):
    delimiter, lines = ";", []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip() or line.lstrip().startswith("--"):
            continue
        if line.startswith("DELIMITER "):
            delimiter = line.split()[1]
            continue
        lines.append(line)
        if line.rstrip().endswith(delimiter):
            yield "\n".join(lines).rstrip()[: -len(delimiter)]
            lines = []
    if lines:
        raise ValueError("SQL 文件包含未结束的语句")


def inventory(cur):
    cur.execute("SHOW FULL TABLES WHERE Table_type='BASE TABLE'")
    tables = [next(iter(row.values())) for row in cur.fetchall()]
    counts = {}
    for name in tables:
        cur.execute("SELECT COUNT(*) n FROM `" + name.replace("`", "``") + "`")
        counts[name] = cur.fetchone()["n"]
    return counts


def startup_connection(server_only=False):
    """Keep interactive login errors separate from SQL initialization errors."""
    interactive = db.PASSWORD is None and sys.stdin is not None and sys.stdin.isatty()
    while True:
        if db.PASSWORD is None:
            db.PASSWORD = getpass.getpass(
                f"MySQL {db.OPTIONS['user']}@127.0.0.1:{db.OPTIONS['port']} 数据库密码（输入隐藏）: "
            )
        try:
            return db.connect(server_only=server_only)
        except pymysql.OperationalError as exc:
            if exc.args[0] != 1045:
                raise
            message = "MySQL 登录失败（1045）。请使用 Workbench 的数据库账号和密码，网页账号仅用于网页登录。"
            if not interactive:
                raise SystemExit(message) from None
            print(message, file=sys.stderr)
            db.PASSWORD = None
            account = input(
                f"MySQL 账号（回车沿用 {db.OPTIONS['user']}，输入 /q 退出）: "
            ).strip()
            if account == "/q":
                raise SystemExit(0)
            if account:
                db.OPTIONS["user"] = account


def initialize(*, test_password=None):
    name = db.OPTIONS["database"]
    if name != ("cinemaflow_test" if test_password else "cinemaflow"):
        raise ValueError("初始化目标库不正确")
    with startup_connection(server_only=True) as conn, conn.cursor() as cur:
        cur.execute("SELECT GET_LOCK(%s,15) acquired", (name + ".init",))
        if not cur.fetchone()["acquired"]:
            raise RuntimeError("另一进程正在初始化")
        try:
            conn.select_db(name)
        except pymysql.OperationalError as exc:
            if exc.args[0] != 1049:
                raise
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4")
            conn.select_db(name)
        for sql in statements(ROOT / "sql/base.sql"):
            cur.execute(sql)
        # 演示档案只为新库创建，不在以后启动时复活已删除的记录。
        cur.execute("SELECT COUNT(*) AS n FROM t_user")
        if cur.fetchone()["n"] == 0:
            for sql in statements(ROOT / "sql/seed.sql"):
                cur.execute(sql)
        for sql in statements(ROOT / "sql/business.sql"):
            cur.execute(sql)
        supplied = test_password or os.environ.pop("CINEMAFLOW_DEMO_PASSWORD", None)
        conn.begin()
        for username, role in ACCOUNTS.items():
            cur.execute("SELECT role FROM t_user WHERE username=%s", (username,))
            row = cur.fetchone()
            if row:
                if row["role"] != role:
                    raise RuntimeError(f"{username} 已存在且角色冲突")
                if test_password:
                    cur.execute(
                        "UPDATE t_user SET password_hash=%s WHERE username=%s",
                        (generate_password_hash(test_password), username),
                    )
                continue
            if supplied is None:
                supplied = getpass.getpass(
                    "为本地演示账号设置一个新密码（8 至 128 位，输入隐藏）: "
                )
            if not 8 <= len(supplied) <= 128:
                raise SystemExit("首次设置的演示密码需要 8 至 128 位。")
            cur.execute(
                "INSERT INTO t_user(username,password_hash,role,balance,member_level) VALUES(%s,%s,%s,1000,1)",
                (username, generate_password_hash(supplied), role),
            )
            if role == "customer":
                cur.execute(
                    """INSERT INTO t_coupon(user_id,coupon_name,coupon_type,threshold_amount,discount_value,expire_time)
                            VALUES(%s,'观影礼券','fixed',30,5,NOW()+INTERVAL 90 DAY)""",
                    (cur.lastrowid,),
                )
        conn.commit()
        print(name, inventory(cur), flush=True)
