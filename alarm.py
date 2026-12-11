"""A foreground alarm clock with snooze."""

import argparse
import re
import subprocess
import sys
from collections.abc import Callable
from datetime import datetime, time, timedelta
from threading import Event, Thread
from time import monotonic, sleep
from time import time as wall_time

SNOOZE_SECONDS = 5 * 60
MACOS_SOUND = "/System/Library/Sounds/Sosumi.aiff"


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


def play_alarm(stop: Event) -> None:
    use_system_sound = sys.platform == "darwin"
    while not stop.is_set():
        if use_system_sound:
            try:
                subprocess.run(
                    ["/usr/bin/afplay", MACOS_SOUND],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=True,
                    timeout=5,
                )
            except (OSError, subprocess.SubprocessError):
                use_system_sound = False
        if not use_system_sound:
            print("\a", end="", flush=True)
        stop.wait(0.75)


def prompt_for_snooze() -> bool:
    print("Alarm!", flush=True)
    stop_sound = Event()
    sound = Thread(target=play_alarm, args=(stop_sound,), daemon=True)
    sound.start()
    try:
        while True:
            print("[1] Snooze for 5 minutes  [2] Stop", flush=True)
            choice = sys.stdin.readline()
            if not choice:
                print("Input closed. Press Ctrl+C to stop.", flush=True)
                while True:
                    sleep(1)
            if choice.strip() == "1":
                return True
            if choice.strip() == "2":
                return False
            print("Enter 1 or 2.", flush=True)
    finally:
        stop_sound.set()
        sound.join()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Set a terminal alarm.")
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

        while True:
            wait_until(deadline, clock, sleep)
            if not prompt_for_snooze():
                print("Alarm stopped.", flush=True)
                return 0
            clock = monotonic
            deadline = clock() + SNOOZE_SECONDS
            print("Snoozed for 5 minutes.", flush=True)
    except KeyboardInterrupt:
        print("\nAlarm cancelled.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
