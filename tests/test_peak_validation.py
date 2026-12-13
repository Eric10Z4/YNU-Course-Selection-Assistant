"""Offline tests of desktop peak-minute validation. No network or native UI."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "windows"))
import qiangke_web as app


def peak(start, end, enabled=True):
    return {"enabled": enabled, "startMin": start, "endMin": end}


class PeakWindowTests(unittest.TestCase):
    def active_minutes(self, settings):
        with patch.object(app, "datetime") as clock:
            active = set()
            for minute in range(60):
                clock.now.return_value.minute = minute
                if app.GrabEngine._peak_active(settings):
                    active.add(minute)
            return active

    def test_normal_and_wrapping_windows_are_inclusive(self):
        for start, end, expected in [
            (0, 59, set(range(60))),
            ("43", "45", {43, 44, 45}),
            ("58", "02", {58, 59, 0, 1, 2}),
            (59, 0, {59, 0}),
            ("00", 0, {0}),
            (59, "59", {59}),
        ]:
            with self.subTest(start=start, end=end):
                self.assertEqual(self.active_minutes(peak(start, end)), expected)

    def test_invalid_values_never_activate_even_in_wrapping_windows(self):
        for invalid in (-1, 60, "61", "", None, True, False, 2.9, "3.5", "3e1", " 4 ", [3], {}):
            for settings in [peak(invalid, 2), peak(58, invalid)]:
                with self.subTest(settings=settings):
                    self.assertEqual(self.active_minutes(settings), set())
        for settings in (None, {}, {"enabled": True}, peak(-1, 61), peak(0, 59, False)):
            with self.subTest(settings=settings):
                self.assertEqual(self.active_minutes(settings), set())


class PeakEntryTests(unittest.TestCase):
    def test_api_refuses_to_launch_for_invalid_start_or_end(self):
        api = app.Api()
        with patch.object(app.threading, "Thread") as worker:
            for settings, field in [(peak(-1, 2), "起始"), (peak(58, 60), "结束")]:
                result = api.start({"peak": settings})
                self.assertFalse(result["ok"])
                self.assertIn(field + "分钟", result["msg"])
                self.assertIn("0", result["msg"])
                self.assertIn("59", result["msg"])
            worker.assert_not_called()

    def test_direct_engine_run_refuses_before_opening_session(self):
        log, event = Mock(), Mock()
        engine = app.GrabEngine(log, event)
        with patch.object(app, "keep_awake"), patch.object(engine, "ensure_session") as connect:
            engine.run({"peak": peak("58", "60")})
            connect.assert_not_called()
        self.assertIn("结束分钟", log.call_args[0][0])
        event.assert_called_once_with("finished", {"stopped": False})

    def test_invalid_configuration_is_editable_but_not_written(self):
        api = app.Api()
        cfg = {"peak": peak(None, 10), "courses": [], "note": "保留内容"}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            original = json.dumps(cfg).encode("utf-8")
            path.write_bytes(original)
            with patch.object(app, "default_config_path", return_value=path):
                loaded = api.load_config()
                self.assertTrue(loaded["ok"])
                self.assertEqual(loaded["cfg"], cfg)
                self.assertIn("起始分钟", loaded["warning"])
                result = api.save_config(cfg)
                self.assertFalse(result["ok"])
                self.assertIn("起始分钟", result["msg"])
                self.assertEqual(path.read_bytes(), original)

    def test_disabled_fields_do_not_block_start_or_roundtrip(self):
        api = app.Api()
        cfg = {"peak": peak(-1, 61, False), "username": "demo", "password": "demo",
               "courses": [{"id": "DEMO-01", "name": "示例课程", "type": "TJKC"}]}
        with patch.object(app, "requests", Mock()), patch.object(app, "lite_ocr", Mock()), \
                patch.object(app.threading, "Thread") as worker:
            self.assertTrue(api.start(cfg)["ok"])
            worker.return_value.start.assert_called_once_with()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            with patch.object(app, "default_config_path", return_value=path):
                self.assertTrue(api.save_config(cfg)["ok"])
                loaded = api.load_config()
                self.assertEqual(loaded["cfg"]["peak"], cfg["peak"])
                self.assertFalse(loaded.get("warning"))


if __name__ == "__main__":
    unittest.main()
