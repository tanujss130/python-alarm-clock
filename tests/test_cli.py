import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from threading import Event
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
            patch("sys.stdin", io.StringIO("2\n")),
            patch.object(alarm, "play_alarm"),
            patch.object(alarm, "monotonic", side_effect=[50, 50, 51, 52]),
            patch.object(alarm, "wall_time", side_effect=AssertionError),
            patch.object(alarm, "sleep"),
        ):
            self.assertEqual(alarm.main(["in", "2"]), 0)
        self.assertIn("2 seconds", output.getvalue().splitlines()[0])
        self.assertEqual(output.getvalue().count("Alarm!"), 1)
        self.assertIn("Alarm stopped.", output.getvalue())

    def test_calendar_alarm_announces_date_and_uses_wall_time(self):
        now = datetime(2026, 1, 15, 23, 59, 59).timestamp()
        output = io.StringIO()
        with (
            redirect_stdout(output),
            patch("sys.stdin", io.StringIO("2\n")),
            patch.object(alarm, "play_alarm"),
            patch.object(alarm, "wall_time", side_effect=[now, now, now + 1]),
            patch.object(alarm, "monotonic", side_effect=AssertionError),
            patch.object(alarm, "sleep"),
        ):
            self.assertEqual(alarm.main(["at", "00:00"]), 0)
        self.assertIn("2026-01-16 00:00", output.getvalue())
        self.assertIn("Alarm!", output.getvalue())

    def test_snooze_rings_again_after_five_minutes(self):
        now = 50.0

        def sleep(seconds):
            nonlocal now
            now += seconds

        output = io.StringIO()
        with (
            redirect_stdout(output),
            patch("sys.stdin", io.StringIO("1\n2\n")),
            patch.object(alarm, "play_alarm"),
            patch.object(alarm, "monotonic", side_effect=lambda: now),
            patch.object(alarm, "sleep", side_effect=sleep),
        ):
            self.assertEqual(alarm.main(["in", "2"]), 0)
        self.assertEqual(now, 352.0)
        self.assertEqual(output.getvalue().count("Alarm!"), 2)
        self.assertIn("Snoozed for 5 minutes.", output.getvalue())

    def test_invalid_choice_reprompts(self):
        output = io.StringIO()
        with (
            redirect_stdout(output),
            patch("sys.stdin", io.StringIO("no\n2\n")),
            patch.object(alarm, "play_alarm"),
            patch.object(alarm, "monotonic", side_effect=[50, 52]),
        ):
            self.assertEqual(alarm.main(["in", "2"]), 0)
        self.assertEqual(output.getvalue().count("Snooze for 5 minutes"), 2)
        self.assertIn("Alarm stopped.", output.getvalue())

    def test_closed_input_keeps_alarm_active_until_ctrl_c(self):
        output = io.StringIO()
        error = io.StringIO()
        with (
            redirect_stdout(output),
            redirect_stderr(error),
            patch("sys.stdin", io.StringIO()),
            patch.object(alarm, "play_alarm"),
            patch.object(alarm, "monotonic", side_effect=[50, 52]),
            patch.object(alarm, "sleep", side_effect=KeyboardInterrupt),
        ):
            self.assertEqual(alarm.main(["in", "2"]), 130)
        self.assertIn("Input closed", output.getvalue())
        self.assertNotIn("Alarm stopped.", output.getvalue())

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


class SoundTests(unittest.TestCase):
    def test_macos_replays_the_system_sound_until_stopped(self):
        stop = Event()
        commands = []

        def play(command, **options):
            commands.append(command)
            if len(commands) == 2:
                stop.set()

        with (
            patch.object(alarm.sys, "platform", "darwin"),
            patch.object(alarm.subprocess, "run", side_effect=play),
            patch.object(stop, "wait"),
        ):
            alarm.play_alarm(stop)
        self.assertEqual(commands, [["/usr/bin/afplay", alarm.MACOS_SOUND]] * 2)

    def test_macos_audio_failure_falls_back_to_terminal_bell(self):
        stop = Event()
        output = io.StringIO()
        with (
            redirect_stdout(output),
            patch.object(alarm.sys, "platform", "darwin"),
            patch.object(alarm.subprocess, "run", side_effect=OSError),
            patch.object(stop, "wait", side_effect=lambda _: stop.set()),
        ):
            alarm.play_alarm(stop)
        self.assertEqual(output.getvalue(), "\a")
