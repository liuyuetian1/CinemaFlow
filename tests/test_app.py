"""在没有 MySQL 服务的环境下验证路由、输入与 SQL 脚本。"""

import socket
import unittest
from unittest.mock import patch

from app import create_app
from app.bootstrap import ROOT, statements
from app.services import booking
from run import serve


class StartupTests(unittest.TestCase):
    def test_busy_port_stops_before_database_setup(self):
        with socket.create_server(("127.0.0.1", 0)) as first, patch("run.initialize") as setup:
            port = first.getsockname()[1]
            with self.assertRaisesRegex(SystemExit, str(port)):
                serve(port)
            setup.assert_not_called()


class WebTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    def test_login_form(self):
        result = self.client.get("/login")
        self.assertEqual(result.status_code, 200)
        self.assertIn(b'name="csrf"', result.data)

    def test_invalid_token(self):
        for data in [{}, {"csrf": "无效"}]:
            self.assertEqual(self.client.post("/login", data=data).status_code, 400)

    def test_guest_keeps_selected_session(self):
        self.assertEqual(self.client.get("/show/42").location, "/login?show=42")

    def test_admin_access(self):
        with self.client.session_transaction() as session:
            session["uid"] = 1
        with patch("app.one", return_value={"role": "customer"}):
            self.assertEqual(self.client.get("/manage").status_code, 403)

    def test_admin_movie_upload_field(self):
        with self.client.session_transaction() as session:
            session["uid"] = 1
        with (
            patch("app.one", return_value={"role": "admin", "username": "screen_admin"}),
            patch("app.routes.management.query", return_value=[]),
        ):
            result = self.client.get("/manage?tab=movies")
        self.assertEqual(result.status_code, 200)
        self.assertIn(b'enctype="multipart/form-data"', result.data)
        self.assertIn(b'type="file" name="poster"', result.data)

    def test_invalid_basket_never_locks(self):
        with patch("app.services.booking.one") as db:
            for basket in [[], ["1", "01"], ["0"], ["-1"], ["bad"], list(range(1, 14))]:
                with self.assertRaises(ValueError):
                    booking.hold(1, 2, basket)
            db.assert_not_called()

    def test_hold_binds_parameters(self):
        with patch("app.services.booking.one", return_value={"order_id": 42}) as db:
            self.assertEqual(booking.hold(1, 2, ["3", "4"]), 42)
            db.assert_called_once_with("CALL sp_lock_seat(%s,%s,%s)", (1, 2, "[3, 4]"))

    def test_schema_is_connection_scoped(self):
        for path in (ROOT / "sql").glob("*.sql"):
            for sql in statements(path):
                self.assertFalse(
                    sql.upper().startswith(("USE ", "CREATE DATABASE", "DROP DATABASE"))
                )

    def test_business_script(self):
        sql = list(statements(ROOT / "sql" / "business.sql"))
        for kind, count in [
            ("OR REPLACE VIEW", 4),
            ("TRIGGER", 4),
            ("PROCEDURE", 4),
            ("EVENT", 1),
        ]:
            self.assertEqual(sum(s.startswith("CREATE " + kind) for s in sql), count)


if __name__ == "__main__":
    unittest.main()
