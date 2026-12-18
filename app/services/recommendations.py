"""按当前观众的检票记录推荐可购影片。只读取本地数据。"""

import re

from app.database import query

# 修改词表即可扩展题材。只匹配明确的词组，避免按单个汉字误配。
THEMES = {
    "书信": ("来信", "信件", "书信", "明信片", "邮差", "信封", "寄信"),
    "海岛": ("海岛", "小岛", "海上", "灯塔"),
    "远行": ("旅行", "列车", "探险", "旅途", "远行", "公路", "摩托"),
    "探索未知": ("宇航员", "飞船", "星球", "探险", "遗迹", "外星"),
    "自然风光": ("山川", "雨林", "河流", "森林", "海岛"),
    "岁月变迁": ("十年", "多年后", "阔别多年", "物是人非", "时过境迁"),
    "寻找线索": ("失踪", "失联", "失落", "谜团", "线索", "推理"),
    "危急时刻": ("倒计时", "呼救", "最后一局", "暴风雨", "生死时速"),
}


def features(movie):
    genres = {g for g in re.split(r"[、,，/|\s]+", movie["category"].strip()) if g}
    text = movie["title"] + " " + (movie["description"] or "")
    themes = {name for name, words in THEMES.items() if any(word in text for word in words)}
    if re.search(r"封[^。！？]{0,12}信(?!号|息|任|用)", text):
        themes.add("书信")
    return genres, themes


def rank_movies(items, history, showtimes):
    """history 按最近检票时间倒序，每部已付款影片一行。"""
    purchased = {m["movie_id"] for m in history}
    watched = [m for m in history if m["last_check"]][:10]
    profile = [(m, *features(m)) for m in watched]
    ranked = []
    for movie in items:
        mid = movie["movie_id"]
        if mid in purchased or mid not in showtimes or not movie["status"]:
            continue
        genres, themes = features(movie)
        total, best = 0, 0
        source = reason = ""
        for index, (previous, old_genres, old_themes) in enumerate(profile):
            common = sorted(genres & old_genres)
            shared = sorted(themes & old_themes)
            points = (4 if common else 0) + min(2, len(shared)) * 2
            if not points:
                continue
            score = points * (10 - index)
            total += score
            if score > best:
                best = score
                source = previous["title"]
                reason = f"相同类型 · {common[0]}" if common else "共同主题 · " + "、".join(shared[:2])
        if total:
            ranked.append(
                dict(movie=movie, score=total, source=source, reason=reason, starts=showtimes[mid])
            )
    ranked.sort(key=lambda r: (-r["score"], r["starts"], r["movie"]["movie_id"]))
    return ranked[:3]


def for_viewer(user_id, items):
    history = query(
        """SELECT m.movie_id,m.title,m.category,m.description,
                  MAX(CASE WHEN t.check_status='checked' THEN t.check_time END) last_check
           FROM t_order o JOIN t_session s ON s.session_id=o.session_id
           JOIN t_movie m ON m.movie_id=s.movie_id
           JOIN t_ticket t ON t.order_id=o.order_id
           WHERE o.user_id=%s AND o.status='paid'
           GROUP BY m.movie_id ORDER BY last_check DESC,m.movie_id DESC""",
        (user_id,),
    )
    if not history or not history[0]["last_check"]:
        return []
    showtimes = query(
        """SELECT s.movie_id,MIN(s.start_time) starts FROM t_session s
           WHERE s.status='on_sale' AND s.start_time>NOW() AND EXISTS (
               SELECT 1 FROM t_session_seat ss
               WHERE ss.session_id=s.session_id AND ss.status='available'
           ) GROUP BY s.movie_id"""
    )
    return rank_movies(items, history, {s["movie_id"]: s["starts"] for s in showtimes})
