"""Regression tests for desktop write recovery. All transports are test doubles."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, quote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "windows"))
import qiangke_web as app


def reply(status=200, **payload):
    return SimpleNamespace(status_code=status, json=lambda: payload)


class SelectionRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.cfg = dict(username="demo", password="fixture", batch="B", mode="custom",
                        email_user="demo@example.invalid", email_auth="mock")
        self.course = dict(name="课程", id="T1", type="X", batch="A")
        self.cfg["courses"] = [self.course]
        self.done = threading.Event()
        self.api = app.Api()
        self.engine = self.api.engine
        self.engine.log = Mock()
        self.engine.event = Mock()
        self.engine.session = self.session = Mock()
        self.engine.token = "fixture"
        self.engine._session_user = "demo"
        self.engine.send_success = Mock()
        self.session.post.return_value = reply(code=1)
        self.row = dict(teachingClassID="T1", electiveBatchCode="A", studentCode="demo")
        self.session.get.return_value = reply(code=1, dataList=[self.row])
        deps = patch.multiple(app, requests=SimpleNamespace(utils=SimpleNamespace(quote=quote)),
                              lite_ocr=object())
        deps.start()
        self.addCleanup(deps.stop)

    def fire(self):
        self.engine.fire_once(self.course, self.cfg, self.done)

    def test_lost_receipt_uses_course_batch_and_commits_once(self):
        self.session.post.side_effect = TimeoutError()
        self.fire()
        self.engine.fire_once(self.course, self.cfg, threading.Event())
        self.assertTrue(self.done.is_set())
        self.session.post.assert_called_once()
        self.assertFalse(self.session.post.call_args.kwargs["allow_redirects"])
        self.session.get.assert_called_once()
        url = urlsplit(self.session.get.call_args.args[0])
        self.assertEqual(parse_qs(url.query)["electiveBatchCode"], ["A"])
        self.engine.send_success.assert_called_once()

    def test_unknown_stays_paused_until_correct_manual_refresh(self):
        self.session.post.return_value = reply(503)
        self.session.get.return_value = reply(code=1, dataList=[], totalCount=3)
        self.fire()
        self.assertTrue(self.engine.stop_flag.is_set())
        self.assertFalse(self.done.is_set())
        self.assertFalse(self.api.start(self.cfg)["ok"])
        self.session.get.return_value = reply(code=1, dataList=[])
        self.engine.review_selected(self.cfg)
        self.assertEqual(self.engine.has_pending_target(self.cfg), "T1")
        self.session.get.return_value = reply(code=1, dataList=[self.row])
        for _ in range(2):
            self.engine.review_selected(dict(self.cfg, batch="A"))
        self.assertIsNone(self.engine.has_pending_target(self.cfg))
        self.session.post.assert_called_once()
        self.engine.send_success.assert_called_once()
        self.assertTrue(self.engine.stop_flag.is_set())

    def test_delayed_confirmation_does_not_opt_user_into_email(self):
        self.session.post.side_effect = TimeoutError()
        self.session.get.side_effect = [reply(503), reply(code=1, dataList=[self.row])]
        self.engine.fire_once(self.course, dict(self.cfg, email_auth=""), self.done)
        self.engine.review_selected(dict(self.cfg, batch="A"))
        self.engine.send_success.assert_not_called()

    def test_partial_or_unrelated_snapshot_cannot_confirm_withdrawal(self):
        invalid = [reply(503), reply(code=1), reply(code=1, dataList=None),
                   reply(code=1, dataList=[], totalCount=1), reply(code=1, dataList=[{}]),
                   reply(code=1, dataList=[dict(self.row, studentCode="other")]),
                   reply(code=1, dataList=[dict(self.row, electiveBatchCode="B")])]
        for i, snapshot in enumerate(invalid):
            with self.subTest(case=i):
                cfg = dict(self.cfg, batch="A")
                self.session.get.side_effect = [TimeoutError(), snapshot]
                target = "absent-" + str(i)
                for _ in range(2):
                    self.assertIsNone(self.engine.withdraw_course(cfg, target)[0])
                self.assertEqual(self.session.get.call_count, 2)
                self.session.get.reset_mock()

    def test_expired_session_only_retries_login_and_read(self):
        self.engine.login = Mock(return_value=("new", "fixture", "fixture"))
        self.session.get.side_effect = [reply(401), reply(code="1", dataList=[])]
        for _ in range(2):
            self.assertTrue(self.engine.withdraw_course(self.cfg, "T1")[0])
        self.assertEqual(self.session.get.call_count, 2)
        write, read = self.session.get.call_args_list
        self.assertIn("deleteVolunteer.do?", write.args[0])
        self.assertFalse(write.kwargs["allow_redirects"])
        self.assertIn("courseResult.do?", read.args[0])
        self.engine.login.assert_called_once()

    def test_commit_precedes_slow_email_and_blocks_overlapping_workers(self):
        entered, release = threading.Event(), threading.Event()

        def notify(*args):
            entered.set()
            self.assertTrue(release.wait(5))

        self.engine.send_success.side_effect = notify
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(self.fire)
            try:
                self.assertTrue(entered.wait(5))
                self.assertTrue(self.done.is_set())
                pool.submit(self.engine.fire_once, self.course, self.cfg,
                            threading.Event()).result(timeout=3)
            finally:
                release.set()
            first.result(timeout=5)
        self.session.post.assert_called_once()
        self.engine.send_success.assert_called_once()

    def test_same_name_or_id_in_different_batch_is_independent(self):
        for course in (self.course, dict(self.course, id="T2"), dict(self.course, batch="B")):
            self.engine.fire_once(course, self.cfg, threading.Event())
        self.assertEqual(self.session.post.call_count, 3)
        self.assertEqual(self.engine.send_success.call_count, 3)

    def test_wrong_cached_account_cannot_send_request(self):
        self.engine._session_user = "other"
        self.fire()
        self.session.post.assert_not_called()
        self.assertFalse(self.done.is_set())

    def test_manual_check_before_start_recognizes_already_selected(self):
        self.engine.review_selected(dict(self.cfg, batch="A"))
        self.fire()
        self.assertTrue(self.done.is_set())
        self.session.post.assert_not_called()
        self.engine.send_success.assert_not_called()

    def test_older_refresh_cannot_overwrite_newer_selection(self):
        cfg = dict(self.cfg, batch="A")
        started, release = threading.Event(), threading.Event()

        def slow_read(*args, **kwargs):
            started.set()
            self.assertTrue(release.wait(5))
            return reply(code=1, dataList=[])

        with ThreadPoolExecutor(max_workers=1) as pool:
            self.session.get.side_effect = slow_read
            older = pool.submit(self.engine.review_selected, cfg)
            try:
                self.assertTrue(started.wait(5))
                self.session.get.side_effect = None
                self.assertIsNone(self.engine.review_selected(cfg)[1])
            finally:
                release.set()
            self.assertIsNone(older.result(timeout=5)[0])
        self.fire()
        self.assertTrue(self.done.is_set())
        self.session.post.assert_not_called()

    def test_stop_during_login_prevents_post(self):
        def stop(*args):
            self.engine.stop()
            return True

        self.engine.ensure_login = stop
        self.fire()
        self.session.post.assert_not_called()
        self.assertEqual(self.engine.total_count, 0)

    def test_stop_before_worker_runs_is_honored(self):
        with patch.object(app.threading, "Thread") as thread:
            self.assertTrue(self.api.start(self.cfg)["ok"])
            self.engine.stop()
            worker = thread.call_args.kwargs
            worker["target"](*worker["args"], **worker["kwargs"])
        self.session.post.assert_not_called()
        self.session.get.assert_not_called()
        self.assertTrue(self.engine.stop_flag.is_set())

    def test_explicit_rejection_never_notifies(self):
        self.session.post.return_value = reply(code="0", msg="未选中")
        self.fire()
        self.assertFalse(self.done.is_set())
        self.assertIsNone(self.engine.has_pending_target(self.cfg))
        self.engine.send_success.assert_not_called()

    def test_write_adapters_disable_http_replays(self):
        fake = Mock()
        with patch.object(app, "requests", fake), patch.object(app, "Retry", Mock()), \
                patch.object(app, "HTTPAdapter", side_effect=lambda **opts: opts):
            session = self.engine.build_session()
        mounts = {url.rsplit("/", 1)[-1]: options
                  for (url, options), _ in session.mount.call_args_list}
        for action in ("deleteVolunteer.do", "volunteer.do"):
            self.assertEqual(mounts[action]["max_retries"], 0)

    def test_ui_callback_returns_only_request_identifier(self):
        self.api._push = Mock()
        self.api.get_selected(dict(self.cfg, batch="", _selectedRequest=49))
        name, payload = self.api._push.call_args.args
        self.assertEqual(name, "onSelected")
        self.assertEqual(set(payload), {"requestId", "error"})
        self.assertEqual(payload["requestId"], 49)


if __name__ == "__main__":
    unittest.main()
