from flask import abort, flash, g, redirect, render_template, request, url_for

from app.common import SHOWS, field, roles
from app.database import expire, one, query
from app.services import booking


def register(app):
    @app.route("/show/<int:sid>", methods=["GET", "POST"])
    @roles("customer", "cashier")
    def seats(sid):
        expire()
        showing = one(SHOWS + " WHERE s.session_id=%s", (sid,))
        if not showing:
            abort(404)
        if request.method == "POST":
            uid = g.user["user_id"]
            if g.user["role"] == "cashier" and request.form.get("buyer", "").strip():
                customer = one(
                    "SELECT user_id FROM t_user WHERE username=%s AND status=1 AND role='customer'",
                    (request.form["buyer"].strip(),),
                )
                if not customer:
                    raise ValueError("未找到该观众账号")
                uid = customer["user_id"]
            oid = booking.hold(uid, sid, request.form.getlist("seat"))
            return redirect(url_for("order_detail", oid=oid))
        rows = query(
            """SELECT ss.*,p.row_no,p.col_no,p.seat_type FROM t_session_seat ss
                   JOIN t_seat p USING(seat_id) WHERE session_id=%s ORDER BY row_no,col_no""",
            (sid,),
        )
        return render_template("seats.html", show=showing, seats=rows)

    ORDERS = """SELECT o.*,GREATEST(0,TIMESTAMPDIFF(SECOND,NOW(),LEAST(s.start_time,o.create_time + INTERVAL 15 MINUTE))) seconds_left,m.title,h.hall_name,s.start_time,u.username,
     CASE WHEN s.start_time<=NOW() THEN 0 WHEN s.start_time>=NOW()+INTERVAL 2 HOUR THEN .9 ELSE .5 END refund_ratio
     FROM t_order o JOIN t_session s USING(session_id) JOIN t_movie m USING(movie_id)
     JOIN t_hall h USING(hall_id) JOIN t_user u USING(user_id)"""

    @app.get("/orders")
    @roles("customer", "cashier")
    def orders():
        expire()
        return render_template(
            "orders.html",
            items=query(
                ORDERS + " WHERE o.user_id=%s ORDER BY o.order_id DESC",
                (g.user["user_id"],),
            ),
        )

    @app.route("/order/<int:oid>", methods=["GET", "POST"])
    @roles("customer", "cashier")
    def order_detail(oid):
        expire()
        order = one(ORDERS + " WHERE o.order_id=%s", (oid,))
        if not order or (g.user["role"] != "cashier" and order["user_id"] != g.user["user_id"]):
            abort(404)
        if request.method == "POST":
            if request.form.get("action") == "pay":
                voucher = request.form.get("coupon")
                booking.pay(order["user_id"], oid, voucher)
                flash("支付成功，影票已出票")
            elif request.form.get("action") == "refund":
                booking.refund(order["user_id"], oid)
                flash("已退款，座位已释放")
            else:
                abort(400)
            return redirect(url_for("order_detail", oid=oid))
        tickets = query(
            """SELECT t.*,p.row_no,p.col_no FROM t_ticket t JOIN t_seat p USING(seat_id)
                      WHERE order_id=%s ORDER BY row_no,col_no""",
            (oid,),
        )
        held = query(
            "SELECT row_no,col_no FROM t_session_seat JOIN t_seat USING(seat_id) WHERE order_id=%s ORDER BY row_no,col_no",
            (oid,),
        )
        coupons = query(
            "SELECT * FROM t_coupon WHERE user_id=%s AND status='unused' AND expire_time>NOW() AND threshold_amount<=%s",
            (order["user_id"], order["total_amount"]),
        )
        return render_template(
            "order.html", o=order, tickets=tickets, held=held, coupons=coupons
        )

    @app.route("/check", methods=["GET", "POST"])
    @roles("cashier")
    def check():
        ticket = None
        if request.method == "POST":
            code = field("code", 30)
            booking.check_in(code)
            ticket = one(
                """SELECT t.ticket_code,m.title,p.row_no,p.col_no,h.hall_name,t.check_time FROM t_ticket t
             JOIN t_session s USING(session_id) JOIN t_movie m USING(movie_id) JOIN t_hall h USING(hall_id)
             JOIN t_seat p ON p.seat_id=t.seat_id WHERE ticket_code=%s""",
                (code,),
            )
        return render_template("check.html", ticket=ticket)
