# Live walkthrough

Open the repository in an editor with a terminal. Run each block while pointing to the output or the referenced code. The sequence takes about four minutes.

## 1. Show the decisions and the commit history

```sh
git log --reverse --oneline
git show "$(git rev-list --max-parents=0 HEAD):docs/design.md"
```

Open the design commit and explain which behaviors fit the exercise. Talk through the two clock choices, why the alarm stays in the foreground, and which parts of the AI-proposed plan you reviewed or changed.

## 2. Exercise the actual CLI

```sh
python3 alarm.py --help
python3 alarm.py in 2
python3 alarm.py at 25:00
echo $?
python3 alarm.py at 07:30
```

Show immediate arming and the alert after two seconds. Let it ring, then enter `2` to stop and continue. In a second run, enter `1` to show the five-minute snooze confirmation and use Ctrl+C to end the demo. Point out the argument error and exit code 2. For the valid calendar alarm, show the date and offset in the confirmation, then press Ctrl+C and run `echo $?` to show 130.

## 3. Walk through the code and validate

```sh
python3 -m unittest discover -s tests -v
git log --stat --oneline
```

Open `alarm.py` and trace `main` into `next_alarm` and `wait_until`. Show how the timestamp round trip distinguishes missing and repeated local times. Open `tests/test_scheduling.py` and show a fake-clock test alongside a time-zone test. Explain what the unit tests establish and what the real CLI demo adds.

## 4. Reproduce the review fix live

On macOS or Linux, use a temporary copy containing the original scheduler and the regression test added in the rollback fix:

```sh
git show e20c54c
alarm_demo=$(mktemp -d)
mkdir "$alarm_demo/tests"
git show e20c54c^:alarm.py > "$alarm_demo/alarm.py"
git show e20c54c:tests/test_scheduling.py > "$alarm_demo/tests/test_scheduling.py"
printf '%s\n' "$alarm_demo/alarm.py"
(cd "$alarm_demo" && python3 -m unittest discover -s tests -k test_rollback_can_repeat_a_minute_from_the_previous_date -v)
```

Explain the failure. The scheduler starts at today's local date, but a rollback can revisit yesterday. In the temporary copy, change the first assignment in `next_alarm` to subtract `timedelta(days=1)`. Rerun the same command to show it passing.

When recording, describe the decisions and checks you actually made. This walkthrough can be used after the build to demonstrate the result and review the commit history.
