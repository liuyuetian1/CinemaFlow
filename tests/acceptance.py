"""End-to-end acceptance through the running HTTP server, with independent MySQL assertions."""

import re
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import timedelta
from decimal import Decimal
from http.cookiejar import CookieJar
from io import BytesIO
from pathlib import Path
from threading import Barrier
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener

from werkzeug.test import EnvironBuilder

from app.database import connect, one, query


class Browser:
    def __init__(self, base, username, password=None):
        self.base = base
        register = password is None
        self.http = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))
        # 新注册的测试观众需要满足注册页的 8 位密码下限。
        password = uuid.uuid4().hex if register else password
        self.post(
            "/login",
            {
                "username": username,
                "password": password,
                "action": "register" if register else "login",
            },
        )

    def get(self, path):
        with self.http.open(self.base + path, timeout=15) as resp:
            return resp.read().decode("utf8")

    def post(self, path, form, expected=200):
        html = self.get(path)
        token = re.search(r'name="csrf" value="([^"]+)"', html)[1]
        with closing(EnvironBuilder(method="POST", data=dict(form, csrf=token))) as builder:
            env = builder.get_environ()
            req = Request(
                self.base + path,
                env["wsgi.input"].read(),
                {"Content-Type": env["CONTENT_TYPE"]},
            )
        try:
            response = self.http.open(req, timeout=15)
        except HTTPError as error:
            response = error
        with response:
            body = response.read().decode("utf8")
            if response.status != expected:
                raise AssertionError(
                    f"{path}: expected {expected}, got {response.status}: {body[-1000:]}"
                )
            return response.url.removeprefix(self.base), body


def verify(BASE, password):
    tag = uuid.uuid4().hex[:8]

    def passed(line):
        print("PASS", line, flush=True)

    info = one("SELECT @@port port,VERSION() version,NOW() now")
    print("HTTP", BASE, "MySQL", info, "批次", tag, flush=True)
    admin = Browser(BASE, "screen_admin", password)
    staff = Browser(BASE, "screen_staff", password)
    names = ["qa_a_" + tag, "qa_b_" + tag]
    a, b = [Browser(BASE, n) for n in names]
    uid = one("SELECT user_id FROM t_user WHERE username=%s", (names[0],))["user_id"]
    code = "QA-" + tag
    title = "验收专场 · " + tag
    movie = dict(
        tab="movies",
        code=code,
        title=title,
        category="验收-" + tag,
        duration=80,
        description="端到端验收记录",
        status=1,
    )
    art = Path(__file__).resolve().parents[1] / "static/art"

    def poster(filename):
        return (BytesIO((art / filename).read_bytes()), filename)

    admin.post("/manage", dict(movie, poster=poster("01.webp")))
    row = one("SELECT movie_id,poster_url FROM t_movie WHERE movie_code=%s", (code,))
    mid = row["movie_id"]
    old = row["poster_url"]
    assert old.startswith("/static/uploads/posters/") and old in a.get("/")
    with a.http.open(BASE + old, timeout=15) as response:
        assert response.read(12)[8:] == b"WEBP"
    edited = dict(movie, id=mid)
    admin.post("/manage", edited)
    assert old in a.get(f"/movie/{mid}")
    admin.post("/manage", dict(edited, poster=(BytesIO(b"invalid"), "bad.png")), 409)
    assert old in a.get(f"/movie/{mid}")
    admin.post("/manage", dict(edited, poster=poster("02.webp")))
    new = one("SELECT poster_url FROM t_movie WHERE movie_id=%s", (mid,))["poster_url"]
    assert old != new and new in a.get(f"/movie/{mid}") and new in a.get("/")
    with a.http.open(BASE + new, timeout=15) as response:
        assert response.headers.get_content_type() == "image/webp"
    passed("新增影片上传海报、无图编辑保留、错误文件拒绝、替换及前台展示通过")
    admin.post("/manage?tab=halls", dict(tab="halls", name=code, type="2D", rows=2, cols=3))
    hid = one("SELECT hall_id FROM t_hall WHERE hall_name=%s", (code,))["hall_id"]

    def schedule(starts):
        return dict(
            tab="sessions",
            movie=mid,
            hall=hid,
            start=starts.strftime("%Y-%m-%dT%H:%M"),
            price=40,
            language="国语",
        )

    late = schedule(info["now"] + timedelta(days=2))
    soon = schedule(info["now"] + timedelta(minutes=70))
    admin.post("/manage?tab=sessions", late)
    admin.post("/manage?tab=sessions", soon)
    assert "时段冲突" in admin.post("/manage?tab=sessions", late, 409)[1]
    shows = query(
        "SELECT session_id FROM t_session WHERE movie_id=%s ORDER BY start_time DESC",
        (mid,),
    )
    sid, near = [row["session_id"] for row in shows]
    seats = [
        r["seat_id"]
        for r in query(
            "SELECT seat_id FROM t_seat WHERE hall_id=%s ORDER BY row_no,col_no", (hid,)
        )
    ]
    assert len(seats) == 6 and title in a.get(f"/movie/{mid}")
    passed(f"管理员建影片 {mid}、新厅 {hid}、场次 {sid} / {near}，生成 6 座；重复排片被拒绝")
    admin.post(
        "/manage?tab=members",
        dict(
            tab="members",
            id=uid,
            action="coupon",
            name=code,
            kind="fixed",
            threshold=30,
            value=5,
            days=3,
        ),
    )
    coupon = one(
        "SELECT coupon_id FROM t_coupon WHERE user_id=%s AND coupon_name=%s",
        (uid, code),
    )["coupon_id"]

    def lock(browser, show, chosen, **extra):
        return browser.post(f"/show/{show}", dict(seat=chosen, **extra))[0]

    def state(oid):
        return one("SELECT * FROM t_order WHERE order_id=%s", (oid,))

    path = lock(a, sid, seats[:2])
    oid = int(path.split("/")[-1])
    assert state(oid)["status"] == "pending"
    a.post(path, dict(action="pay", coupon=coupon))
    paid = state(oid)
    assert (paid["status"], paid["pay_amount"]) == ("paid", Decimal(75))

    def cash():
        return one("SELECT balance,points FROM t_user WHERE user_id=%s", (uid,))

    assert cash() == dict(balance=Decimal(225), points=75)
    assert one("SELECT status FROM t_coupon WHERE coupon_id=%s", (coupon,))["status"] == "used"
    assert len(query("SELECT * FROM t_ticket WHERE order_id=%s", (oid,))) == 2
    a.post(path, dict(action="pay"), 409)
    passed(
        f"订单 {oid} 双座 ¥80，券减 ¥5，实付 ¥75；余额、积分、核券与两张票一致，重复支付被拒"
    )
    # Use a connection-local clock to exercise the opening-time boundary without rewriting show history.
    with connect() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT UNIX_TIMESTAMP(start_time) ts FROM t_session WHERE session_id=%s",
            (sid,),
        )
        cur.execute("SET timestamp=%s", (int(cur.fetchone()["ts"]),))
        import pymysql

        try:
            cur.execute("CALL sp_refund_order(%s,%s)", (uid, oid))
        except pymysql.MySQLError as error:
            assert error.args[0] == 1644 and "已开场" in str(error)
        else:
            raise AssertionError("开场后仍可退票")
    a.post(path, dict(action="refund"))
    assert state(oid)["refund_fee"] == Decimal("7.50")
    assert cash() == dict(balance=Decimal("292.50"), points=0)
    assert (
        one("SELECT status FROM t_coupon WHERE coupon_id=%s", (coupon,))["status"] == "unused"
    )
    assert (
        one(
            "SELECT COUNT(*) n FROM t_session_seat WHERE session_id=%s AND status='available'",
            (sid,),
        )["n"]
        == 6
    )
    passed(
        f"订单 {oid} 开场前 ≥2 小时退 ¥67.50，手续费 ¥7.50；积分撤回、券退回、座位全部释放；开场后拒退"
    )
    path2 = lock(b, sid, [seats[0]])
    b.post(path2, dict(action="pay"))
    related_code = code + "-R"
    admin.post("/manage", dict(movie, code=related_code, title="同类型新片 " + tag))
    related = one("SELECT movie_id FROM t_movie WHERE movie_code=%s", (related_code,))["movie_id"]
    extra = schedule(info["now"] + timedelta(days=3))
    admin.post("/manage?tab=sessions", dict(extra, movie=related))
    marker = 'id="picks-title"'
    assert marker not in b.get("/")
    oid2 = int(path2.split("/")[-1])
    ticket = one("SELECT ticket_code FROM t_ticket WHERE order_id=%s", (oid2,))["ticket_code"]
    assert "核销成功" in staff.post("/check", dict(code=ticket))[1]
    staff.post("/check", dict(code=ticket), 409)
    assert "已检票" in b.post(path2, dict(action="refund"), 409)[1]
    history = query(
        "SELECT check_status FROM t_ticket WHERE session_id=%s AND seat_id=%s ORDER BY ticket_id",
        (sid, seats[0]),
    )
    assert [r["check_status"] for r in history] == ["refunded", "checked"]
    passed(
        f"同座重售订单 {oid2} 已检票，重复核销与已检票退款被拒；原票 refunded、新票 checked 同时保留"
    )
    home = b.get("/")
    assert marker in home and f"看过《{title}》" in home
    assert f'class="pick" href="/movie/{related}"' in home
    assert f'class="pick" href="/movie/{mid}"' not in home
    assert all(marker not in browser.get("/") for browser in (a, staff, admin))
    assert all(marker not in b.get(path) for path in ("/?q=" + tag, "/?status=0", "/?category=" + tag))
    passed("仅检票后推荐同类型新片，退票观众和其他角色不显示，搜索及筛选保持独立")

    barrier = Barrier(2)

    def compete(browser):
        # Each browser has a separate cookie jar and account. Synchronize immediately before HTTP POST.
        url = f"/show/{sid}"
        token = re.search(r'name="csrf" value="([^"]+)"', browser.get(url))[1]
        payload = urlencode(dict(csrf=token, seat=seats[2])).encode()
        barrier.wait(timeout=10)
        try:
            resp = browser.http.open(BASE + url, payload, timeout=15)
        except HTTPError as exc:
            resp = exc
        with resp:
            return resp.status, resp.read().decode("utf8")

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(compete, [a, b]))
    assert sorted(x[0] for x in outcomes) == [200, 409], [
        (s, txt[-500:]) for s, txt in outcomes
    ]
    assert any("已被占用" in txt for _, txt in outcomes)
    seat = one(
        "SELECT status,order_id FROM t_session_seat WHERE session_id=%s AND seat_id=%s",
        (sid, seats[2]),
    )
    assert seat["status"] == "locked" and state(seat["order_id"])["status"] == "pending"
    assert (
        one(
            "SELECT COUNT(*) n FROM t_order WHERE session_id=%s AND status='pending'",
            (sid,),
        )["n"]
        == 1
    )
    # Mix an available seat and a locked one; the whole basket must roll back.
    a.post(f"/show/{sid}", dict(seat=[seats[1], seats[2]]), 409)
    assert (
        one(
            "SELECT status FROM t_session_seat WHERE session_id=%s AND seat_id=%s",
            (sid, seats[1]),
        )["status"]
        == "available"
    )
    passed(
        f"两个独立 HTTP 登录会话同时抢 {sid} 场座位 {seats[2]}，结果 HTTP 200/409，仅订单 {seat['order_id']} 锁定；混合座位失败整体回滚"
    )
    # Age only this run's own pending order; the web fallback uses the same trigger as the event.
    query(
        "UPDATE t_order SET create_time=NOW()-INTERVAL 16 MINUTE WHERE order_id=%s",
        (seat["order_id"],),
    )
    a.get("/orders")
    assert state(seat["order_id"])["status"] == "cancelled"
    assert (
        one(
            "SELECT status FROM t_session_seat WHERE session_id=%s AND seat_id=%s",
            (sid, seats[2]),
        )["status"]
        == "available"
    )
    near_path = lock(staff, near, [seats[3]], buyer=names[0])
    staff.post(near_path, dict(action="pay"))
    a.post(near_path, dict(action="refund"))
    assert state(int(near_path.split("/")[-1]))["refund_fee"] == 20
    passed("超时待付订单取消并释放；柜台代购、观众整单退款成功，开场前 2 小时内 ¥40 退 ¥20")
    assert "会员消费" in admin.get("/reports")
    assert (
        one("SELECT revenue FROM v_movie_boxoffice WHERE movie_id=%s", (mid,))["revenue"] == 40
    )
    assert one("SELECT sold FROM v_session_ticket WHERE session_id=%s", (sid,))["sold"] == 1
    for url, expected in [("/manage", 403), (path2, 404)]:
        try:
            a.get(url)
        except HTTPError as error:
            assert error.code == expected
        else:
            raise AssertionError("角色或订单访问边界无效")
    passed("报表页面、票房 ¥40、已售 1 座、角色权限与订单归属验证通过")
