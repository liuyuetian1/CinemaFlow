"""表单校验、权限装饰器和共用查询。"""

from decimal import Decimal
from functools import wraps

from flask import abort, g, redirect, request, url_for


def roles(*allowed):
    def decorate(view):
        @wraps(view)
        def guarded(*args, **kwargs):
            if not g.user:
                return redirect(url_for("login", show=kwargs.get("sid")))
            if g.user["role"] not in allowed:
                abort(403)
            return view(*args, **kwargs)

        return guarded

    return decorate


def field(key, limit=100):
    value = request.form.get(key, "").strip()
    if not value or len(value) > limit:
        raise ValueError("必填项为空或超出长度限制")
    return value


def number(key, low=1, high=65535):
    try:
        n = int(request.form.get(key, ""))
    except ValueError:
        raise ValueError("请输入有效整数") from None
    if not low <= n <= high:
        raise ValueError(f"数值应在 {low} 至 {high} 之间")
    return n


def money(key):
    n = Decimal(request.form.get(key, ""))
    if not n.is_finite() or not 0 <= n <= 999999 or n != n.quantize(Decimal(".01")):
        raise ValueError("金额须为非负数，最多两位小数")
    return n


def logged(cur, module, action, target):
    cur.execute(
        "INSERT INTO t_sys_log(user_id,module,action,target_id,ip) VALUES(%s,%s,%s,%s,%s)",
        (g.user["user_id"], module, action, target, request.remote_addr),
    )


SHOWS = """SELECT s.*,m.title,h.hall_name,h.hall_type,v.available,v.capacity,v.sold,v.occupancy
FROM t_session s JOIN t_movie m USING(movie_id) JOIN t_hall h USING(hall_id)
JOIN v_session_ticket v USING(session_id)"""
