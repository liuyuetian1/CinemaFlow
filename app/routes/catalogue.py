from flask import abort, g, render_template, request

from app.common import SHOWS, roles
from app.database import one, query
from app.services.recommendations import for_viewer


def register(app):
    @app.get("/")
    def movies():
        category = request.args.get("category", "")
        status = request.args.get("status", "1")
        search = request.args.get("q", "").strip()[:100]
        items = query(
            """SELECT m.*,COUNT(s.session_id) shows,MIN(s.start_time) next_show
        FROM t_movie m LEFT JOIN t_session s ON s.movie_id=m.movie_id AND s.status='on_sale' AND s.start_time>NOW()
        WHERE (%s='' OR m.category=%s) AND m.status=%s AND LOCATE(%s,m.title)>0 GROUP BY m.movie_id ORDER BY ISNULL(next_show),next_show,m.movie_id""",
            (category, category, 0 if status == "0" else 1, search),
        )
        picks = []
        browsing = status != "0" and not category and not search
        if browsing and items and g.user and g.user["role"] == "customer":
            picks = for_viewer(g.user["user_id"], items)
        return render_template(
            "movies.html",
            picks=picks,
            items=items,
            search=search,
            categories=query("SELECT DISTINCT category FROM t_movie ORDER BY category"),
        )

    @app.get("/movie/<int:mid>")
    def movie(mid):
        item = one("SELECT * FROM t_movie WHERE movie_id=%s", (mid,))
        if not item:
            abort(404)
        shows = query(
            SHOWS
            + " WHERE s.movie_id=%s AND s.status='on_sale' AND s.start_time>NOW() ORDER BY s.start_time",
            (mid,),
        )
        return render_template("movie.html", item=item, shows=shows)

    @app.get("/desk")
    @roles("cashier")
    def desk():
        return render_template(
            "desk.html",
            shows=query(
                SHOWS + " WHERE s.status='on_sale' AND s.start_time>NOW() ORDER BY s.start_time"
            ),
        )
