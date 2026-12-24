# SPDX-License-Identifier: GPL-3.0-only
import unittest
from unittest.mock import Mock

from live import LocalSession, Retry, options, run


class LiveTest(unittest.TestCase):
    def simulate(self, flags, deliver):
        args = options(["--reader", "r", "--checkpoint", "west", "--username", "operator",
                        "--interval", "1", *flags, "--miss", "2", "--repeat", "2", "00aa", "FF"])
        self.now = 0

        def sleep(seconds):
            self.now += seconds

        run(args, deliver, lambda: self.now, sleep, lambda message: None)

    def test_disconnect_and_delayed_drain(self):
        seen = []
        self.simulate(["--count", "4", "--delay", "0.5", "--offline-every", "3",
                       "--offline-for", "2"], lambda event: seen.append((self.now, event)))
        self.assertEqual([t for t, _ in seen], [0.5, 1.5, 4, 4])
        self.assertEqual(len({e["passageId"] for _, e in seen}), 4)
        self.assertTrue(all(e["reads"] == ["00AA", "00AA"] for _, e in seen))

    def test_lost_response_retries_same_event_before_later_windows(self):
        sent = []

        def deliver(event):
            sent.append(event.copy())
            if len(sent) < 3:
                raise Retry("offline")

        self.simulate(["--count", "2"], deliver)
        self.assertEqual(sent[:3], [sent[0]] * 3)
        self.assertNotEqual(sent[3]["passageId"], sent[0]["passageId"])
        self.assertEqual(self.now, 3)

    def test_full_queue_resumes_without_dropping_windows(self):
        seen = set()

        def deliver(event):
            if self.now < 70:
                raise Retry("offline")
            seen.add(event["passageId"])

        self.simulate(["--count", "66"], deliver)
        self.assertEqual(len(seen), 66)

    def test_session_refresh_and_duplicate_acknowledgment(self):
        session = LocalSession(8080, "operator", "example")
        session.cookie = "rr_session=expired"
        session.request = Mock(side_effect=[(401, ""), (200, "rr_session=new; HttpOnly"), (200, "")])
        event = {"passageId": "original"}
        self.assertEqual(session.deliver(event), "already recorded")
        self.assertEqual(session.cookie, "rr_session=new")
        self.assertEqual(session.request.call_args_list[0], session.request.call_args_list[2])

    def test_permanent_rejection_stops(self):
        session = LocalSession(8080, "operator", "example")
        session.cookie = "rr_session=valid"
        session.request = Mock(return_value=(409, ""))
        with self.assertRaisesRegex(ValueError, "409"):
            self.simulate(["--count", "2"], session.deliver)
        session.request.assert_called_once()
