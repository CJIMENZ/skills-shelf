---
name: check-routine-ran
description: Find out whether scheduled routines really ran before anyone raises an alarm or reports them healthy. Reads the run ledger for the day, compares it with the schedule, and checks that each run left its output. Use when a status sheet or dashboard looks stale, when someone asks did the routines run, what ran today, what is due next, or why a routine shows no output, and before posting any message that says routines failed or did not run. Skip for one routine that is known to have timed out, which is the diagnose-routine-timeout skill.
---

# Check a scheduled routine really ran

A stale status page is not evidence that nothing ran. A runtime that appends one line to a run ledger after every turn can answer the question from that file: read it, compare it with the schedule, then check the outputs. Bundled tool: `scripts/routine_ledger.py` (Python 3.9+, standard library, read-only). Its `agents/openai.yaml` neighbour only holds the display name and default prompt for tools that list skills; nothing in it changes the steps.

## What you must supply

| Input | How to pass it | Needed for |
|---|---|---|
| Run ledger, one JSON object per line | `--file` or `ROUTINE_LEDGER` | what ran |
| Schedules folder of `<id>.json` files | `--schedules` | due, next due, naming old rows |
| Workspaces folder, one subfolder per id | `--workspaces` (or `--workspace` for one) | output check |
| Runtime state file, if there is one | `--state` | saved replies, on/off switches |
| Time zone (IANA name) | `--tz` or `ROUTINE_TZ` | the day boundary |

If you do not know where these are, find out from the runtime's own documentation before reporting anything. Without `--tz` or `ROUTINE_TZ`, the zone is the schedules folder's `timezone`, else UTC.

### Ledger fields

The tool reads: `ts` (ISO time the turn **ended**, usually UTC), `kind` (`routine` marks a scheduled turn), `vibe_id` (the id of the agent; also its workspace folder name), `turn_id`, `routine` (`<id>/<name>`; **older rows may not have it**), `ok`, `duration_ms` (time the turn ran), `wall_ms` (run time plus startup), `model_requested`, `model_actual` (may read `not available`), `num_turns`, `session_id`. Rows may carry more (tokens, cost, machine). A ledger usually has **no reply text**. If your runtime records something else, read its ledger directly and ask the same questions.

### Schedules format

```json
{"id": "alpha", "routines": [{"name": "morning", "schedule": {"days": ["weekdays"], "time": "09:00"}}]}
```

`days` takes `mon`..`sun`, `daily` (all seven), `weekdays` (mon-fri) or `weekends`. `time` is 24-hour local time. `_defaults.json` may hold `timezone` and `routinesEnabled`. Other schedule kinds (interval, one-off, cron) are reported as not supported: check those by hand. A runtime may also keep schedule overrides elsewhere; this tool does not read them.

A routine is **switched on** by the first of these that says: the state file's `routineEnabled["<id>/<name>"]`, the routine's own `enabled`, the folder's `routinesEnabled`, else on. A runtime-wide kill switch is outside these files.

## Terms

- **Run**: one ledger row for a scheduled turn.
- **Due**: the schedule names that day and the routine is on (or it ran anyway).
- **Ran ok / failed**: the row's `ok`. ok means the turn finished, nothing more.
- **Not yet due**: the scheduled time, plus 15 minutes grace, has not passed. A row is written when a run ends, so a running job has none. A future day with no rows is not a finding.
- **Due, no run**: due, the time has passed, no row. This is the real finding.
- **Unattributed**: a routine row with no `routine` field that could not be named. It is counted and listed as `<id>/(routine)`, never dropped. **Inferred from schedule**: named because exactly one of that id's schedules fits the start time (up to 30 minutes late); it uses today's schedules, so treat old history with care.
- **Startup stall**: wall time exceeds run time by more than 60 s.
- **Run window**: from start (end minus wall time) to end.
- **Proof of output**: a file in the routine's workspace, written inside the run window, at least 2 bytes, that **you opened** and found to be the thing the routine was asked to make. The tool shows the first three conditions only. MEMORY.md, `inbox/` and `items/` do not count (notes, input, tickets).
- **file-in-window / file-outside-window / none**: a counting file was written inside the window; none was, but one was written that day or carries the date in its name; neither.
- **Reply-only routine**: its job is to answer, not to write a file. Its proof is the reply itself, read in full. `none` is then expected; mark it with `--reply-only <id>/<name>`.

## Steps

1. **Read the ledger, not the snapshot.**
   `python3 scripts/routine_ledger.py --file <ledger> --schedules <folder> --state <state file> --tz <zone> --date YYYY-MM-DD --workspaces <folder> --runs`
   It prints what is excluded, how many routine rows have no name, and runs by routine.
2. **Mind the day boundary.** A run late in the local day can carry the next day's UTC date. The tool converts; a hand-rolled `grep` does not.
3. **Compare with what was due.** `python3 scripts/routine_ledger.py due --file <ledger> --schedules <folder> --state <state file> --date YYYY-MM-DD`. For what comes next: `... next --schedules <folder> --state <state file>`. A weekly routine is not missing on the other six days.
4. **Read the reply, then check the output.** For every run that matters, read the reply or transcript: ok with "the tool is not connected" is a job not done. The tool flags such phrases when `--state` holds the saved reply for that turn (often only the latest per routine). `cannot tell` means read the transcript; no flag does not prove the job was done. Then check the output (`--workspaces`, or `output --workspace <dir> --start <iso> --end <iso>`) and open the file.
5. **If the file exists but its time does not match** (`file-outside-window`), do not call it missing and do not credit it to this run. Open it, look for a later run that rewrote it (an afternoon run often touches the morning file), and check the run's transcript for the write. If neither settles it, report "unproven".
6. **For a failure, note the shape.** A run time at a round limit is a deadline kill: go to `diagnose-routine-timeout`. A startup stall means routines that need account connectors may have started without them.
7. **Only then report.** State scheduled, due, ran, ok, failed; name failures with turn IDs; list ok runs whose reply says access was missing; say which outputs you opened. If a wrong alarm already went out, draft the correction for the same thread and ask the owner before posting it.

Each mode has `--help`. `python3 scripts/routine_ledger.py --selftest` checks the tool on made-up data. Tests are in `tests/`.

## Traps already hit

Lessons from earlier jobs, not facts about the job in front of you. Never report one unless you saw it this time.

- **A ledger ok can hide a job that was not done.** A routine came up without its account tools, replied that it could not do the job, and was recorded ok. No output was written.
- **A false alarm from a stale snapshot.** The status page had not refreshed, but the ledger showed the due routines had run.
- **A question raised to the owner for the wrong reason.** The same kind of run asked the owner to restore a connection that was not broken.
- **A file rewritten after its run** looks like no output for the earlier run.
- **History undercounted** because a script kept only rows with a `routine` field.
- **Asking the live runtime** when the ledger answers with no call at all.

## What needs the owner's yes

Reading the ledger, schedules, state file and workspaces needs none. These need the owner's yes by name, each time: re-running a routine, switching one off or on, changing a prompt or a deadline, restarting the runtime, posting or sending any message (a correction too), and deleting leftovers. Do not read tokens, keys, vault files, `.env` files or the runtime log to answer this question.

## Related

`diagnose-routine-timeout` for the run that hit its limit.
