import unittest

from app.services.recommendations import rank_movies


def film(mid, genre="剧情", text="", checked=True, status=1):
    return dict(movie_id=mid, title=f"影片{mid}", category=genre, description=text,
                last_check=1 if checked else None, status=status)


class RecommendationTests(unittest.TestCase):
    def test_cold_start_and_unchecked(self):
        for history in ([], [film(2, checked=False)]):
            self.assertEqual(rank_movies([film(1)], history, {1: 10}), [])

    def test_only_unpurchased_available_and_related(self):
        options = [film(1), film(2), film(3), film(4, status=0), film(5, "运动"), film(6)]
        history = [film(1), film(2, checked=False)]
        result = rank_movies(options, history, {i: 10 for i in [1, 2, 4, 5, 6]})
        self.assertEqual([r["movie"]["movie_id"] for r in result], [6])

    def test_cross_genre_reason(self):
        result = rank_movies([film(2, "悬疑", "邮差在雨夜接到最后一封信。")],
                             [film(1, text="一封迟到十年的信。")], {2: 1})
        self.assertEqual(result[0]["reason"], "共同主题 · 书信")
        self.assertEqual(result[0]["source"], "影片1")

    def test_story_clues_beat_incidental_landscape(self):
        watched = [film(1, text="列车穿过群山，车窗外有一封迟到十年的信。")]
        options = [
            film(2, "冒险", "探险队走进雨林"),
            film(3, "悬疑", "邮差收到一封信，寄信人十年前失踪。"),
        ]
        result = rank_movies(options, watched, {2: 1, 3: 2})
        self.assertEqual([r["movie"]["movie_id"] for r in result], [3, 2])
        self.assertIn("书信", result[0]["reason"])
        self.assertNotIn("自然风光", result[1]["reason"])

    def test_recent_first_and_limit(self):
        options = [film(10), film(11), film(12), film(13, "科幻/冒险")]
        result = rank_movies(options, [film(1, "科幻"), film(2)], {10: 4, 11: 3, 12: 2, 13: 6})
        self.assertEqual([r["movie"]["movie_id"] for r in result], [13, 12, 11])

    def test_older_films_excluded_but_do_not_vote(self):
        history = [film(i, "动作") for i in range(10)] + [film(10), film(11, "动作")]
        self.assertEqual(rank_movies([film(12), film(11, "动作")], history, {12: 2, 11: 3}), [])
