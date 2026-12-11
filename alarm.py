"""A one-shot foreground alarm clock."""

from collections.abc import Callable
from datetime import datetime, time, timedelta


def next_alarm(requested: time, now: float) -> float:
    """Return the earliest real occurrence of the requested local minute."""
    day = datetime.fromtimestamp(now).date()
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
