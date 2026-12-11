# Python Alarm Clock

A foreground terminal alarm with two scheduling modes. It starts ringing at the deadline and waits for you to snooze or stop it.

## Run

Requires Python 3.10 or newer. There are no dependencies to install. From the repository root:

```sh
python3 alarm.py in 3
python3 alarm.py at 07:30
python3 alarm.py --help
```

- `in SECONDS` accepts whole seconds from 1 to 86,400 and uses a monotonic clock.
- `at HH:MM` uses the next occurrence of that minute in your machine's local time. If today's occurrence has started or passed, the alarm moves to the next available occurrence. During daylight-saving transitions, it skips a nonexistent minute and chooses the earliest future occurrence of a repeated minute. The confirmation includes the date and UTC offset.
- At the prompt, enter `1` to silence the alarm for five minutes. It rings again when the snooze ends. Enter `2` to stop and exit.
- Ctrl+C cancels the alarm and exits with code 130. Invalid arguments exit with code 2.

Keep the process running and the machine awake. On macOS, the alarm repeats a built-in sound at your system output volume. If playback fails or you're on another platform, it repeats the terminal bell. Audible playback depends on your output device, volume, and terminal bell settings. If input closes, the alarm keeps ringing until you press Ctrl+C or end the process.

## Verify

```sh
python3 -m unittest discover -s tests -v
python3 alarm.py in 2
python3 alarm.py at 25:00
```

The tests cover clock changes, CLI validation, audio fallback, repeated ringing, five-minute snooze, and cancellation. In the real timer demo, enter `2` after it rings to continue to the invalid-input check.

See [design and build plan](docs/design.md) for the decisions made before coding and [live walkthrough](docs/walkthrough.md) for the demo sequence.
