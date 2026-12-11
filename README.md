# Python Alarm Clock

A one-shot terminal alarm with two modes. It prints when it is armed, then emits a terminal bell and prints `Alarm!` when the deadline arrives.

## Run

Requires Python 3.10 or newer. There are no dependencies to install. From the repository root:

```sh
python3 alarm.py in 3
python3 alarm.py at 07:30
python3 alarm.py --help
```

- `in SECONDS` accepts whole seconds from 1 to 86,400 and uses a monotonic clock.
- `at HH:MM` uses the next occurrence of that minute in your machine's local time. If today's occurrence has started or passed, the alarm moves to the next available occurrence. During daylight-saving transitions, it skips a nonexistent minute and chooses the earliest future occurrence of a repeated minute. The confirmation includes the date and UTC offset.
- Ctrl+C cancels the alarm and exits with code 130. Invalid arguments exit with code 2.

Keep the process running and the machine awake. The terminal controls whether the bell is audible. The visible alert works with the bell muted.

## Verify

```sh
python3 -m unittest discover -s tests -v
python3 alarm.py in 2
python3 alarm.py at 25:00
```

The unit tests cover day rollover, daylight-saving transitions on platforms with `tzset`, clock changes, CLI validation, ringing, and cancellation. The two CLI commands exercise a real wait and argument rejection.

See [design and build plan](docs/design.md) for the decisions made before coding and [live walkthrough](docs/walkthrough.md) for the demo sequence.
