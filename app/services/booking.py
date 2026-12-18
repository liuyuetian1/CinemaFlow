"""锁座、支付与退款由 MySQL 事务处理，检票与退款锁住同一订单。"""

import json

from app.common import logged
from app.database import one, query, transaction


def hold(buyer, showing, values):
    try:
        seats = [int(value) for value in values]
    except ValueError:
        raise ValueError("无效的座位编号") from None
    if (
        not 1 <= len(seats) <= 12
        or len(set(seats)) != len(seats)
        or any(not 1 <= s <= 2**31 - 1 for s in seats)
    ):
        raise ValueError("请选择 1 至 12 个不同的有效座位")
    return one("CALL sp_lock_seat(%s,%s,%s)", (buyer, showing, json.dumps(seats)))["order_id"]


def pay(buyer, oid, voucher):
    query("CALL sp_pay_order(%s,%s,%s)", (buyer, oid, int(voucher) if voucher else None))


def refund(buyer, oid):
    query("CALL sp_refund_order(%s,%s)", (buyer, oid))


def check_in(code):
    with transaction() as cur:
        cur.execute("SELECT order_id FROM t_ticket WHERE ticket_code=%s", (code,))
        match = cur.fetchone()
        if not match:
            raise ValueError("票码不存在")
        cur.execute(
            "SELECT status FROM t_order WHERE order_id=%s FOR UPDATE",
            (match["order_id"],),
        )
        if cur.fetchone()["status"] != "paid":
            raise ValueError("订单未支付或已退款")
        cur.execute(
            "UPDATE t_ticket SET check_status='checked',check_time=NOW() WHERE ticket_code=%s AND check_status='unchecked'",
            (code,),
        )
        if cur.rowcount != 1:
            raise ValueError("该票已核销或已退款")
        logged(cur, "ticket", "check", match["order_id"])
