from datetime import datetime

from flask import abort, flash, redirect, render_template, request, url_for

from app.common import SHOWS, field, logged, money, number, roles
from app.database import query, transaction
from app.services.posters import discard_poster, save_poster


def update_movie(action, target):
    removing = action == "delete"
    if removing and not target:
        raise ValueError("未指定影片。")
    new_url = None
    old_url = None
    if not removing:
        values = (
            field("title"),
            field("category", 50),
            number("duration", 1, 600),
            request.form.get("description", "")[:4000],
            number("status", 0, 1),
        )
        code = None if target else field("code", 20)
        new_url = save_poster(request.files.get("poster"))
    try:
        with transaction() as cur:
            if target:
                cur.execute(
                    "SELECT poster_url FROM t_movie WHERE movie_id=%s FOR UPDATE", (target,)
                )
                current = cur.fetchone()
                if not current:
                    raise ValueError("该影片不存在，请刷新后重试。")
                old_url = current["poster_url"]
            if removing:
                cur.execute("DELETE FROM t_movie WHERE movie_id=%s", (target,))
            elif target:
                cur.execute(
                    """UPDATE t_movie SET title=%s,category=%s,duration_min=%s,
                    description=%s,status=%s,poster_url=%s WHERE movie_id=%s""",
                    values + (new_url or old_url, target),
                )
            else:
                cur.execute(
                    """INSERT INTO t_movie(movie_code,title,category,duration_min,description,status,poster_url)
                    VALUES(%s,%s,%s,%s,%s,%s,%s)""",
                    (code,) + values + (new_url,),
                )
                target = cur.lastrowid
            logged(cur, "movies", action, target)
    except Exception:
        discard_poster(new_url)
        raise
    # 仅在数据库事务提交后移除旧文件，避免更新失败时丢图。
    if removing or new_url:
        discard_poster(old_url)


def register(app):

    @app.route("/manage", methods=["GET", "POST"])
    @roles("admin")
    def manage():
        tab = request.values.get("tab", "movies")
        if tab not in {"movies", "halls", "sessions", "members"}:
            abort(404)
        if request.method == "POST":
            action = request.form.get("action", "save")
            target = request.form.get("id", type=int)
            if tab == "movies":
                update_movie(action, target)
                flash("影片已删除" if action == "delete" else "影片已保存")
                return redirect(url_for("manage", tab=tab))
            with transaction() as cur:
                if tab == "halls":
                    if action == "seat":
                        cur.execute(
                            "UPDATE t_seat SET status=%s,seat_type=%s WHERE seat_id=%s AND hall_id=%s",
                            (
                                number("status", 0, 1),
                                field("seat_type", 16),
                                number("seat_id", 1, 2**32 - 1),
                                target,
                            ),
                        )
                    elif action == "delete":
                        cur.execute(
                            "SELECT hall_id FROM t_hall WHERE hall_id=%s FOR UPDATE",
                            (target,),
                        )
                        cur.execute(
                            "SELECT 1 FROM t_session WHERE hall_id=%s LIMIT 1",
                            (target,),
                        )
                        if cur.fetchone():
                            raise ValueError("已有排片记录的影厅须保留")
                        cur.execute("DELETE FROM t_seat WHERE hall_id=%s", (target,))
                        cur.execute("DELETE FROM t_hall WHERE hall_id=%s", (target,))
                    elif target:
                        cur.execute(
                            "UPDATE t_hall SET hall_name=%s,hall_type=%s,status=%s WHERE hall_id=%s",
                            (
                                field("name", 60),
                                field("type", 8),
                                number("status", 0, 1),
                                target,
                            ),
                        )
                    else:
                        rows, cols = number("rows", 1, 40), number("cols", 1, 50)
                        cur.execute(
                            "INSERT INTO t_hall(hall_name,hall_type,row_count,col_count) VALUES(%s,%s,%s,%s)",
                            (field("name", 60), field("type", 8), rows, cols),
                        )
                        target = cur.lastrowid
                        cur.executemany(
                            "INSERT INTO t_seat(hall_id,row_no,col_no) VALUES(%s,%s,%s)",
                            [
                                (target, r, c)
                                for r in range(1, rows + 1)
                                for c in range(1, cols + 1)
                            ],
                        )
                elif tab == "sessions":
                    if action == "cancel":
                        cur.execute(
                            "SELECT session_id FROM t_session WHERE session_id=%s FOR UPDATE",
                            (target,),
                        )
                        cur.execute(
                            "SELECT 1 FROM t_order WHERE session_id=%s AND status IN ('pending','paid') LIMIT 1",
                            (target,),
                        )
                        if cur.fetchone():
                            raise ValueError("场次尚有待支付或已出票订单")
                        cur.execute(
                            "UPDATE t_session SET status='cancelled' WHERE session_id=%s",
                            (target,),
                        )
                    else:
                        mid, hid = (
                            number("movie", 1, 2**32 - 1),
                            number("hall", 1, 2**32 - 1),
                        )
                        starts = datetime.fromisoformat(field("start", 30))
                        cur.execute(
                            "SELECT hall_id FROM t_hall WHERE hall_id=%s AND status=1 FOR UPDATE",
                            (hid,),
                        )
                        if not cur.fetchone():
                            raise ValueError("影厅不可用")
                        cur.execute(
                            "SELECT DATE_ADD(%s, INTERVAL duration_min MINUTE) finish FROM t_movie WHERE movie_id=%s AND status=1 AND %s>NOW() FOR SHARE",
                            (starts, mid, starts),
                        )
                        movie = cur.fetchone()
                        if not movie:
                            raise ValueError("请选择已上架影片和未来开场时间")
                        cur.execute(
                            "SELECT session_id FROM t_session WHERE hall_id=%s AND status<>'cancelled' AND start_time<%s AND end_time>%s FOR UPDATE",
                            (hid, movie["finish"], starts),
                        )
                        if cur.fetchone():
                            raise ValueError("同影厅的排片时段冲突")
                        price = money("price")
                        cur.execute(
                            """INSERT INTO t_session(session_no,movie_id,hall_id,start_time,end_time,base_price,language_version,status)
                        VALUES(CONCAT('S',LEFT(REPLACE(UUID(),'-',''),22)),%s,%s,%s,%s,%s,%s,'on_sale')""",
                            (
                                mid,
                                hid,
                                starts,
                                movie["finish"],
                                price,
                                field("language", 40),
                            ),
                        )
                        target = cur.lastrowid
                        cur.execute(
                            "INSERT INTO t_session_seat(session_id,seat_id,price) SELECT %s,seat_id,%s FROM t_seat WHERE hall_id=%s AND status=1",
                            (target, price, hid),
                        )
                        if not cur.rowcount:
                            raise ValueError("影厅没有启用的座位")
                else:
                    cur.execute(
                        "SELECT user_id FROM t_user WHERE user_id=%s AND role='customer' AND status=1 FOR UPDATE",
                        (target,),
                    )
                    if not cur.fetchone():
                        raise ValueError("观众账号不可用")
                    if action == "coupon":
                        kind = field("kind", 12)
                        value = money("value")
                        if (
                            value <= 0
                            or kind not in ("fixed", "percentage")
                            or (kind == "percentage" and value > 100)
                        ):
                            raise ValueError("优惠面额或比例无效")
                        cur.execute(
                            """INSERT INTO t_coupon(user_id,coupon_name,coupon_type,threshold_amount,discount_value,expire_time)
                        VALUES(%s,%s,%s,%s,%s,NOW()+INTERVAL %s DAY)""",
                            (
                                target,
                                field("name", 80),
                                kind,
                                money("threshold"),
                                value,
                                number("days", 1, 365),
                            ),
                        )
                    else:
                        cur.execute(
                            "UPDATE t_user SET member_level=%s,balance=balance+%s WHERE user_id=%s",
                            (number("level", 0, 9), money("credit"), target),
                        )
                logged(cur, tab, action, target)
            flash("已保存")
            return redirect(url_for("manage", tab=tab))
        movies = query("SELECT * FROM t_movie ORDER BY movie_id DESC")
        halls = query("SELECT * FROM t_hall ORDER BY hall_id DESC")
        edit_id = request.args.get("edit", type=int)
        editing = next(
            (
                x
                for x in (movies if tab == "movies" else halls)
                if x.get("movie_id", x.get("hall_id")) == edit_id
            ),
            None,
        )
        layout = (
            query(
                "SELECT * FROM t_seat WHERE hall_id=%s ORDER BY row_no,col_no",
                (edit_id,),
            )
            if tab == "halls" and editing
            else []
        )
        return render_template(
            "manage.html",
            tab=tab,
            movies=movies,
            halls=halls,
            edit=editing,
            layout=layout,
            shows=query(SHOWS + " ORDER BY s.start_time DESC") if tab == "sessions" else [],
            members=query(
                "SELECT user_id,username,member_level,balance,points FROM t_user WHERE role='customer' AND status=1"
            )
            if tab == "members"
            else [],
        )

    @app.get("/reports")
    @roles("admin")
    def reports():
        start = request.args.get("start") or "2000-01-01"
        end = request.args.get("end") or "2099-12-31"
        if datetime.fromisoformat(start) > datetime.fromisoformat(end):
            raise ValueError("起始日期须早于截止日期")
        return render_template(
            "reports.html",
            daily=query("CALL sp_daily_report(%s,%s)", (start, end)),
            movies=query("SELECT * FROM v_movie_boxoffice ORDER BY revenue DESC"),
            members=query("SELECT * FROM v_member_consume ORDER BY spending DESC"),
            shows=query(SHOWS + " ORDER BY s.start_time DESC"),
        )
