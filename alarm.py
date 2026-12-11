"""A one-shot foreground alarm clock."""

import argparse
import re
import sys
from collections.abc import Callable
from datetime import datetime, time, timedelta
from time import monotonic, sleep
from time import time as wall_time


def next_alarm(requested: time, now: float) -> float:
    """Return the earliest real occurrence of the requested local minute."""
    # A rollback across midnight can make yesterday's date occur again.
    day = datetime.fromtimestamp(now).date() - timedelta(days=1)
    while True:
        local = datetime.combine(day, requested)
        candidates = []
        for fold in (0, 1):
            # A repeated minute maps to two timestamps. A missing minute
            # maps back to a different local time and is discarded.
            timestamp = local.replace(fold=fold).timestamp()
            if timestamp > now and datetime.fromtimestamp(timestamp) == local:
                candidates.append(timestamp)
        if candidates:
            return min(candidates)
        day += timedelta(days=1)


def wait_until(
    deadline: float,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> None:
    """Wait for a deadline measured by the supplied clock."""
    while (remaining := deadline - clock()) > 0:
        sleep(min(remaining, 1.0))


def parse_local_time(value: str) -> time:
    if re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value) is None:
        raise argparse.ArgumentTypeError("use a 24-hour time in HH:MM format")
    return time.fromisoformat(value)


def parse_seconds(value: str) -> int:
    digits = value.lstrip("0")
    if re.fullmatch(r"[0-9]{1,5}", digits):
        seconds = int(digits)
        if 1 <= seconds <= 86400:
            return seconds
    raise argparse.ArgumentTypeError("use a whole number from 1 to 86400")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Set a one-shot terminal alarm.")
    modes = parser.add_subparsers(dest="mode", required=True)

    calendar = modes.add_parser("at", help="ring at the next local HH:MM")
    calendar.add_argument("time", metavar="HH:MM", type=parse_local_time)

    timer = modes.add_parser("in", help="ring after 1 to 86400 seconds")
    timer.add_argument("seconds", metavar="SECONDS", type=parse_seconds)

    args = parser.parse_args(argv)
    try:
        if args.mode == "at":
            clock = wall_time
            deadline = next_alarm(args.time, clock())
            scheduled = datetime.fromtimestamp(deadline).astimezone()
            print(f"Alarm set for {scheduled:%Y-%m-%d %H:%M %z}.", flush=True)
        else:
            clock = monotonic
            deadline = clock() + args.seconds
            unit = "second" if args.seconds == 1 else "seconds"
            print(f"Alarm set for {args.seconds} {unit} from now.", flush=True)

        wait_until(deadline, clock, sleep)
    except KeyboardInterrupt:
        print("\nAlarm cancelled.", file=sys.stderr)
        return 130

    print("\aAlarm!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
