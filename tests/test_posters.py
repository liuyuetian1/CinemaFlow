import unittest
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image
from werkzeug.datastructures import FileStorage

from app import create_app
from app.services.posters import MAX_BYTES, discard_poster, poster_dir, save_poster


class PosterTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.app.static_folder = self.temp.name
        self.client = self.app.test_client()

    @staticmethod
    def photo(kind="PNG"):
        data = BytesIO()
        Image.new("RGB", (1000, 1500), "navy").save(data, format=kind)
        data.seek(0)
        return data

    def test_upload_formats_and_safe_filename(self):
        with self.app.app_context():
            for ext, kind in [
                ("jpeg", "JPEG"),
                ("JPG", "JPEG"),
                ("png", "PNG"),
                ("webp", "WEBP"),
            ]:
                url = save_poster(
                    FileStorage(self.photo(kind), filename="../../中文海报." + ext)
                )
                self.assertRegex(url, r"^/static/uploads/posters/[0-9a-f]{32}\.webp$")
                with self.client.get(url) as response:
                    self.assertEqual(response.status_code, 200)
                    with Image.open(BytesIO(response.data)) as result:
                        self.assertEqual(result.format, "WEBP")
                        self.assertEqual(result.size, (800, 1200))
                discard_poster(url)
                self.assertFalse(list(poster_dir().iterdir()))

    def test_invalid_poster(self):
        with self.app.app_context():
            self.assertIsNone(save_poster(None))
            for filename, stream in [
                ("bad.exe", self.photo()),
                ("wrong.jpg", self.photo()),
                ("bad.png", BytesIO(b"invalid")),
                ("big.png", BytesIO(b"x" * (MAX_BYTES + 1))),
            ]:
                with self.assertRaises(ValueError):
                    save_poster(FileStorage(stream, filename=filename))
            self.assertFalse(poster_dir().exists())

    def test_rollback(self):
        with self.client.session_transaction() as session:
            session.update(uid=1, csrf="test")
        with (
            patch("app.one", return_value={"role": "admin", "user_id": 1, "username": "admin"}),
            patch("app.routes.management.transaction", side_effect=ValueError("保存失败")),
        ):
            result = self.client.post(
                "/manage",
                data=dict(
                    tab="movies",
                    csrf="test",
                    title="电影",
                    code="X",
                    category="剧情",
                    duration=90,
                    status=1,
                    poster=(self.photo(), "a.png"),
                ),
            )
        self.assertEqual(result.status_code, 409)
        with self.app.app_context():
            self.assertFalse(list(poster_dir().iterdir()))

    def test_post_size_limit(self):
        response = self.client.post(
            "/manage",
            input_stream=BytesIO(b"x" * (MAX_BYTES + 150000)),
            content_type="multipart/form-data; boundary=poster-test",
        )
        self.assertEqual(response.status_code, 413)
