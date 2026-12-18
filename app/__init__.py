"""构造 Flask 应用。导入时不连接数据库。"""

import secrets
from decimal import InvalidOperation
from pathlib import Path

import pymysql
from flask import Flask, abort, g, render_template, request, session

from .database import one
from .routes import auth, catalogue, management, ticketing
from .services.posters import MAX_BYTES

ROLE = {"customer": "观众", "cashier": "售票员", "admin": "管理员"}
STATUS = dict(
    available="可售",
    locked="锁定",
    sold="已售",
    pending="待支付",
    paid="已支付",
    refunded="已退款",
    cancelled="已取消",
    unchecked="待检票",
    checked="已检票",
    on_sale="售票中",
    ended="已结束",
    scheduled="待售",
    unused="未使用",
    used="已使用",
    expired="已过期",
    standard="普通",
    couple="情侣",
    accessible="无障碍",
)


def create_app():
    root = Path(__file__).resolve().parents[1]
    app = Flask(
        __name__,
        template_folder=str(root / "templates"),
        static_folder=str(root / "static"),
    )
    app.config.update(
        SECRET_KEY=secrets.token_bytes(32),
        SESSION_COOKIE_NAME="cinemaflow_session",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=128 * 1024,
    )
    app.jinja_env.globals.update(roles=ROLE, states=STATUS)
    for module in (auth, catalogue, ticketing, management):
        module.register(app)

    @app.before_request
    def identity():
        if request.endpoint == "static":
            return
        if request.endpoint == "manage" and request.mimetype == "multipart/form-data":
            request.max_content_length = MAX_BYTES + 128 * 1024
        session.setdefault("csrf", secrets.token_urlsafe(24))
        g.user = (
            one(
                "SELECT user_id,username,role,balance,points,member_level FROM t_user WHERE user_id=%s AND status=1",
                (session["uid"],),
            )
            if "uid" in session
            else None
        )
        if request.method == "POST" and not secrets.compare_digest(
            session["csrf"].encode(), request.form.get("csrf", "").encode()
        ):
            abort(400, "页面已过期，请刷新重试")

    @app.errorhandler(413)
    def oversized(error):
        return render_template(
            "error.html", message="上传内容过大，海报请控制在 5 MB 以内。"
        ), 413

    @app.errorhandler(ValueError)
    @app.errorhandler(InvalidOperation)
    @app.errorhandler(pymysql.MySQLError)
    def business_error(err):
        if isinstance(err, pymysql.MySQLError):
            code = err.args[0]
            msg = (
                err.args[1]
                if code == 1644
                else {
                    1062: "名称、编号或时段重复",
                    1451: "已有业务记录引用，无法删除",
                    1213: "其他会话正在处理，请重试",
                    1205: "座位正在处理中，请重试",
                    3819: "输入值超出范围",
                }.get(code)
            )
            if not msg:
                app.logger.exception("数据库错误")
                return render_template(
                    "error.html", message="数据库操作失败，请查看服务日志"
                ), 500
        else:
            msg = str(err) if isinstance(err, ValueError) else "请输入有效金额"
        return render_template("error.html", message=msg), 409

    return app
