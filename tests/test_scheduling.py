import os
import time
import unittest
from datetime import datetime, time as clock_time, timezone
from unittest.mock import patch

import alarm


class NextAlarmTests(unittest.TestCase):
    def test_later_today(self):
        now = datetime(2026, 1, 15, 12, 0, 59).timestamp()
        expected = datetime(2026, 1, 15, 12, 1).timestamp()
        self.assertEqual(alarm.next_alarm(clock_time(12, 1), now), expected)

    def test_at_start_of_requested_minute_rolls_to_tomorrow(self):
        now = datetime(2026, 1, 15, 12, 1).timestamp()
        expected = datetime(2026, 1, 16, 12, 1).timestamp()
        self.assertEqual(alarm.next_alarm(clock_time(12, 1), now), expected)

    def test_midnight_rolls_into_next_year(self):
        now = datetime(2026, 12, 31, 23, 59, 59).timestamp()
        expected = datetime(2027, 1, 1).timestamp()
        self.assertEqual(alarm.next_alarm(clock_time(0, 0), now), expected)


@unittest.skipUnless(hasattr(time, "tzset"), "requires per-process TZ support")
class DaylightSavingTests(unittest.TestCase):
    def set_timezone(self, zone="EST5EDT,M3.2.0/2,M11.1.0/2"):
        self.addCleanup(time.tzset)
        tz = patch.dict(os.environ, {"TZ": zone})
        tz.start()
        self.addCleanup(tz.stop)
        time.tzset()

    def test_skips_a_minute_that_does_not_exist(self):
        self.set_timezone()
        # March 8 jumps from 01:59 EST to 03:00 EDT.
        now = datetime(2026, 3, 8, 6, 59, tzinfo=timezone.utc).timestamp()
        expected = datetime(2026, 3, 9, 6, 30, tzinfo=timezone.utc).timestamp()
        self.assertEqual(alarm.next_alarm(clock_time(2, 30), now), expected)

    def test_selects_earliest_future_occurrence_of_repeated_minute(self):
        self.set_timezone()
        first = datetime(2026, 11, 1, 5, 30, tzinfo=timezone.utc).timestamp()
        second = datetime(2026, 11, 1, 6, 30, tzinfo=timezone.utc).timestamp()
        for now, expected in [(first - 60, first), (first + 60, second)]:
            with self.subTest(now=now):
                self.assertEqual(alarm.next_alarm(clock_time(1, 30), now), expected)

    def test_rollback_can_repeat_a_minute_from_the_previous_date(self):
        self.set_timezone("NST3:30NDT,M3.2.0/0:01,M11.1.0/0:01")
        # At Nov 1 00:01, the clock turns back to Oct 31 23:01.
        now = datetime(2026, 11, 1, 2, 30, 30, tzinfo=timezone.utc).timestamp()
        expected = datetime(2026, 11, 1, 3, 0, tzinfo=timezone.utc).timestamp()
        self.assertEqual(alarm.next_alarm(clock_time(23, 30), now), expected)


class WaitTests(unittest.TestCase):
    def test_waits_until_deadline_and_rechecks_at_least_once_per_second(self):
        now = 10.0
        sleeps = []

        def sleep(seconds):
            nonlocal now
            sleeps.append(seconds)
            now += seconds

        alarm.wait_until(12.25, lambda: now, sleep)
        self.assertEqual(now, 12.25)
        self.assertTrue(all(0 < seconds <= 1 for seconds in sleeps))

    def test_forward_clock_jump_does_not_require_an_extra_sleep(self):
        clock = iter([10.0, 60.0])
        sleeps = []
        alarm.wait_until(20.0, lambda: next(clock), sleeps.append)
        self.assertEqual(sleeps, [1.0])
