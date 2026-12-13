"""Offline desktop contract for incomplete timetable responses."""

from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "windows"))
import qiangke_web as app


CFG = {"username": "demo", "password": "demo", "batch": "test"}
ARRANGED = {"courseName": "数据结构", "dayOfWeek": "1", "beginSection": 1, "endSection": 2}


def response(data, status=200):
    reply = Mock(status_code=status)
    if isinstance(data, Exception):
        reply.json.side_effect = data
    else:
        reply.json.return_value = data
    return reply


def rows(items):
    return response({"code": "1", "dataList": items})


class TimetableTests(unittest.TestCase):
    def setUp(self):
        self.api = app.Api()
        self.engine = self.api.engine
        self.engine.ensure_login = Mock(return_value=True)
        self.engine.session = Mock()

    def query(self, second):
        self.engine.session.get.side_effect = [rows([ARRANGED]), second]
        data, err = self.engine.query_timetable(CFG)
        self.assertIsNone(err)
        self.assertEqual([c["name"] for c in data["classes"]], ["数据结构"])
        return data

    def test_explicit_empty_or_successful_list_has_no_warning(self):
        self.assertEqual(self.query(rows([]))["noArranged"], [])
        item = {"courseName": "实验课", "teacherName": "教师甲", "credit": 2}
        data = self.query(rows([item]))
        self.assertNotIn("noArrangedError", data)
        self.assertEqual(data["noArranged"], [{"name": "实验课", "teacher": "教师甲", "credit": 2}])

    def test_http_error_wins_over_success_shaped_body_and_retry_clears_warning(self):
        data = self.query(response({"code": 1, "dataList": []}, status=503))
        self.assertIn("503", data["noArrangedError"])
        self.assertIn("刷新", data["noArrangedError"])
        self.assertNotIn("noArrangedError", self.query(rows([])))

    def test_failed_or_incomplete_second_response_never_reports_zero(self):
        cases = {
            "timeout": TimeoutError("synthetic detail"),
            "non_json": response(ValueError("synthetic detail")),
            "service_error": response({"code": "-1", "dataList": []}),
            "not_object": response([]),
            "missing_code": response({"dataList": []}),
            "missing_list": response({"code": 1}),
            "null_list": rows(None),
            "wrong_type": rows({}),
            "invalid_row": rows([None]),
            "partial_row": rows([{"courseName": "实验课"}, {}]),
            "blank_name": rows([{"courseName": "   "}]),
        }
        for name, reply in cases.items():
            with self.subTest(name=name):
                data = self.query(reply)
                self.assertEqual(data["noArranged"], [])
                warning = data["noArrangedError"]
                self.assertIn("未排", warning)
                self.assertIn("刷新", warning)
                self.assertNotIn("synthetic detail", warning)

    def test_primary_failure_does_not_return_a_partial_success(self):
        self.engine.session.get.side_effect = [response({"code": 1, "dataList": []}, 503)]
        data, error = self.engine.query_timetable(CFG)
        self.assertIsNone(data)
        self.assertIn("503", error)
        self.engine.session.get.assert_called_once()

    def test_api_preserves_warning_and_logs_only_confirmed_counts(self):
        self.api._log = Mock()
        self.api._push = Mock()
        self.engine.session.get.side_effect = [rows([ARRANGED]), response({}, 503)]
        with patch.object(app, "requests", object()), patch.object(app, "lite_ocr", object()), \
                patch.object(app.threading, "Thread") as thread:
            self.api.get_timetable(CFG)
            thread.call_args.kwargs["target"]()
        event, data = self.api._push.call_args.args
        self.assertEqual(event, "onTimetable")
        self.assertEqual(data["classes"][0]["name"], "数据结构")
        log = self.api._log.call_args.args[0]
        self.assertIn(data["noArrangedError"], log)
        self.assertNotIn("0 门未排时间", log)


if __name__ == "__main__":
    unittest.main()
