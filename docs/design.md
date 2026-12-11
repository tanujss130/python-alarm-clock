# Alarm clock design and build plan

## Requirements

- Set one alarm with `at HH:MM` using the machine's local 24-hour time, or with `in SECONDS` using a positive whole number from 1 to 86,400.
- Confirm the schedule immediately. At the deadline, emit one terminal bell and a visible message, then exit successfully.
- Report invalid input through CLI help and exit 2. Ctrl+C cancels the alarm and exits 130.
- Keep the CLI dependency-free and foreground-only. The process must stay open and cannot wake a sleeping computer.

## Design decision

A relative timer alone is quick to build and demo, but setting an alarm for a specific time is the core use case. Supporting both modes adds a fast demo while keeping one scheduling loop. A persistent scheduler would add storage, restarts, and background process management. That scope does not fit the exercise.

Resolve calendar input to the next real occurrence of that minute. At or after its start, choose the next occurrence, which can be tomorrow. On a daylight-saving gap, skip that date. When a minute repeats, use the earliest occurrence still ahead. Wait against Unix time for calendar alarms, and against monotonic time for timers so clock adjustments do not change their duration.

Keep argument parsing, scheduling, and the entry point in one module. Inject the clock and sleeper into the wait loop so tests can advance time deterministically. Recheck every second at most to notice wall-clock corrections. The terminal controls whether its bell makes a sound.

## Implementation plan

1. Write tests for the next occurrence, day rollover, DST transitions, and the wait loop. Use fixed timestamps and a fake clock. Implement these functions in `alarm.py`.
2. Write CLI tests for invalid input, arming, ringing, clock selection, and cancellation. Add the `argparse` entry point and visible output.
3. Run the complete test suite and a real short alarm. Document setup, usage, time semantics, and limitations in the README. Use the commits to walk through the build.
