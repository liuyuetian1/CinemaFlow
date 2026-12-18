import secrets

from flask import redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.common import field
from app.database import one, query


def register(app):
    @app.route("/login", methods=["GET", "POST"])
    def login():
        sid = request.args.get("show", type=int)
        if request.method == "POST":
            username = field("username", 40)
            password = request.form.get("password", "")
            if request.form.get("action") == "register":
                if not 8 <= len(password) <= 128:
                    raise ValueError("密码长度须为 8 至 128 位")
                query(
                    "INSERT INTO t_user(username,password_hash,balance) VALUES(%s,%s,300)",
                    (username, generate_password_hash(password)),
                )
            row = one("SELECT * FROM t_user WHERE username=%s AND status=1", (username,))
            if not row or not check_password_hash(row["password_hash"], password):
                return render_template("login.html", error="账号或密码不正确"), 401
            session.clear()
            session.update(uid=row["user_id"], csrf=secrets.token_urlsafe(24))
            if sid and row["role"] in ("customer", "cashier"):
                return redirect(url_for("seats", sid=sid))
            return redirect(
                url_for(
                    {"admin": "manage", "cashier": "desk", "customer": "movies"}[row["role"]]
                )
            )
        return render_template("login.html")

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("movies"))
