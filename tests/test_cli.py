import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from unittest.mock import patch

import alarm


class CliTests(unittest.TestCase):
    def test_rejects_invalid_arguments(self):
        cases = [
            ([], "required"),
            (["at", "9:05"], "HH:MM"),
            (["at", "24:00"], "HH:MM"),
            (["at", "12:60"], "HH:MM"),
            (["in", "0"], "1 to 86400"),
            (["in", "-1"], "1 to 86400"),
            (["in", "86401"], "1 to 86400"),
            (["in", "1.5"], "1 to 86400"),
            (["in", "1_000"], "1 to 86400"),
            (["in", "9" * 5000], "1 to 86400"),
        ]
        for arguments, message in cases:
            error = io.StringIO()
            with self.subTest(arguments=arguments[:1]), redirect_stderr(error):
                with self.assertRaises(SystemExit) as raised:
                    alarm.main(arguments)
                self.assertEqual(raised.exception.code, 2)
                self.assertIn(message, error.getvalue())

    def test_timer_uses_monotonic_time_and_rings_once(self):
        output = io.StringIO()
        with (
            redirect_stdout(output),
            patch.object(alarm, "monotonic", side_effect=[50, 50, 51, 52]),
            patch.object(alarm, "wall_time", side_effect=AssertionError),
            patch.object(alarm, "sleep"),
        ):
            self.assertEqual(alarm.main(["in", "2"]), 0)
        self.assertIn("2 seconds", output.getvalue().splitlines()[0])
        self.assertEqual(output.getvalue().count("\a"), 1)
        self.assertIn("Alarm!", output.getvalue().splitlines()[-1])

    def test_calendar_alarm_announces_date_and_uses_wall_time(self):
        now = datetime(2026, 1, 15, 23, 59, 59).timestamp()
        output = io.StringIO()
        with (
            redirect_stdout(output),
            patch.object(alarm, "wall_time", side_effect=[now, now, now + 1]),
            patch.object(alarm, "monotonic", side_effect=AssertionError),
            patch.object(alarm, "sleep"),
        ):
            self.assertEqual(alarm.main(["at", "00:00"]), 0)
        self.assertIn("2026-01-16 00:00", output.getvalue())
        self.assertIn("Alarm!", output.getvalue())

    def test_ctrl_c_cancels_without_ringing(self):
        output = io.StringIO()
        error = io.StringIO()
        with (
            redirect_stdout(output),
            redirect_stderr(error),
            patch.object(alarm, "sleep", side_effect=KeyboardInterrupt),
        ):
            self.assertEqual(alarm.main(["in", "60"]), 130)
        self.assertNotIn("\a", output.getvalue())
        self.assertIn("cancelled", error.getvalue())
