"""Windows release checks runnable on all CI platforms without account access."""
from http.client import HTTPConnection
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "windows"))
import qiangke_web as app


class DesktopReleaseTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.marker = self.root / "ui" / "tutorial-v1.json"
        control = patch.object(app, "_guide_marker", return_value=self.marker)
        control.start()
        self.addCleanup(control.stop)

    def test_walkthrough_first_visit_and_replay(self):
        html = app._windows_html(app.HTML)
        self.assertIn("const firstVisit = true", html)
        self.assertIn("window.openDesktopGuide", html)
        self.assertIn("data:image/png;base64,", html)
        self.assertNotIn("__DESKTOP_LOGO__", html)
        self.assertFalse(self.marker.exists())
        self.assertTrue(app.Api().finish_guide()["ok"])
        self.assertEqual(json.loads(self.marker.read_text(encoding="utf8")), {"completed": True})
        html = app._windows_html(app.HTML)
        self.assertIn("const firstVisit = false", html)
        self.assertIn("重看教程", html)

    def test_invalid_or_unwritable_marker_is_recoverable(self):
        self.marker.parent.mkdir()
        self.marker.write_text("{", encoding="utf-8")
        self.assertFalse(app._guide_completed())
        with patch.object(Path, "write_text", side_effect=PermissionError):
            self.assertFalse(app.Api().finish_guide()["ok"])
        self.assertFalse(app._guide_completed())

    def test_save_omits_secrets_without_changing_running_account(self):
        api = app.Api()
        cfg = dict(username="fixture", password="test-only", email_auth="example-only",
                   email_user="demo@example.invalid", courses=[{"id": "T1", "type": "XGXK"}])
        with patch.object(app, "default_config_path", return_value=self.root / "plan.json"):
            self.assertTrue(api.save_config(cfg)["ok"])
            saved = api.load_config()["cfg"]
        self.assertEqual(cfg["password"], "test-only")
        self.assertEqual(cfg["email_auth"], "example-only")
        self.assertEqual(saved, {k: v for k, v in cfg.items() if k not in ("password", "email_auth")})

    def test_invalid_course_payload_has_actionable_error(self):
        path = self.root / "plan.json"
        with patch.object(app, "default_config_path", return_value=path):
            for value in ["x", [], {"courses": None}, {"courses": [None]}]:
                path.write_text(json.dumps(value), encoding="utf-8")
                result = app.Api().load_config()
                self.assertFalse(result["ok"])
                self.assertIn("配置文件格式", result["msg"])

    def test_local_page_and_guide_require_session_token(self):
        with patch.object(app, "TOKEN", "fixture"), patch.object(app, "_API", app.Api()):
            server, port = app.start_server()
            try:
                def request(method, path):
                    conn = HTTPConnection("127.0.0.1", port, timeout=4)
                    try:
                        conn.request(method, path, headers={"Connection": "close"})
                        response = conn.getresponse()
                        return response.status, response.read().decode("utf8")
                    finally:
                        conn.close()

                for path in ("/", "/index.html?t=wrong"):
                    self.assertEqual(request("GET", path)[0], 403)
                self.assertEqual(request("POST", "/api/finish_guide?t=wrong")[0], 403)
                self.assertFalse(self.marker.exists())
                status, html = request("GET", "/?t=fixture")
                self.assertEqual(status, 200)
                self.assertIn('id="btnStart"', html)
                self.assertNotIn("__TOKEN__", html)
                self.assertEqual(request("POST", "/api/finish_guide?t=fixture")[0], 200)
                self.assertTrue(app._guide_completed())
            finally:
                server.shutdown()
                server.server_close()

    def test_invalid_and_expired_schedules_cannot_start(self):
        api = app.Api()
        for start in ["not-a-date", "2001-01-01 12:00:00", 42]:
            result = api.start({"start_at": start})
            self.assertFalse(result["ok"])
            self.assertIn("时间", result["msg"])
            self.assertIsNone(api.run_thread)


if __name__ == "__main__":
    unittest.main()
