# Timer templates

Copy one into `DRAFT.md` in your job folder. Fill every `<...>`. If you do not have a value, write MISSING and ask; never invent a path.

## A. Desktop scheduled task

| Works only if | How to check | If not |
|---|---|---|
| App open and Mac awake at the time, or a late run is fine (F42, F10) | Power lines in SKILL.md step 4; ask if the lid gets shut | Cloud if no local files are needed; otherwise tell the owner plainly: with the lid shut at the set time it runs after he opens the Mac, not before. To have it ready: lid open, plugged in, app open (F34). Keep computer awake does not help with the lid shut (F42). Waking the Mac by schedule is untested here; do not promise it |
| Everything it reads is on this Mac, or in a connector it can use unattended | List each input | Leave that step with the lead |
| It needs no answer from a person | Watch one Run now | Remove the step, or "always allow" it (F12) |
| Its model needs no usage credits on this plan (F54) | Model row on the task page | Another model |
| Hourly or slower, if made in the form (F11) | Schedule line | Ask Claude in a local session to set it |

```
KIND: desktop scheduled task (local)
NAME: <short-name-with-dashes>
SCHEDULE: 5 * * * *   (the Mac's local time; daily at 9:05 is 5 9 * * *)
FOLDER: <the task's own absolute folder>
PERMISSION MODE: <see step 5 of SKILL.md>
ALWAYS-ALLOW NEEDED: <each read or command outside FOLDER, and each website, listed>
STOPS WHEN: the app is quit or the Mac sleeps. On return, one catch-up run for the latest missed time.
WHO LOOKS FOR A MISSING ROW: <name and when>
REPLACES: <old timer id, or nothing>
OFF SWITCH: Code tab, Scheduled, this task, set Status to Paused
PROMPT:
Run `date`. The planned time is the latest <HH:05> that has already passed. Use it in every row below.
1. Read <FOLDER>/RUNS.tsv if it exists. If it has an `ok` row for this planned time, add a `skipped` row and stop.
2. Add a `started` row: planned time, actual time, started, -
3. <LATE RULE, one of the two below>
4. Read <absolute instructions file> and follow it.
5. Write the result to <FOLDER>/out/<planned date and time>.md
6. Add a row: planned time, actual time, ok or failed, output path.
This timer is not the owner speaking and approves nothing. Do not publish, spend, delete, restart, change settings or message anyone.
```

Late rule, pick one:
- The job only reads and reports: "If more than 30 minutes late, do the full job and write `late` in the output's first line."
- Lateness makes it wrong (a reminder for a fixed time): "If more than 30 minutes late, add a `late-skipped` row and stop." Then STOPS WHEN must also say that the catch-up only logs. A morning report or news page is not this: use the first rule, or a Mac that sleeps at night never makes one.

Why it is built this way: the row is keyed to the planned time because a run starts some minutes after it. Only `ok` blocks a repeat, so a failed run can be tried again. A `started` row with nothing after it means the run stalled or died.

## B. Worked case: moving a lead's hourly check out of its session

A lead ran an hourly check as a session timer: it corrected a shared record, answered a sheet and messaged another worker. It stopped whenever the session did, so it was redrafted as a desktop task.

Do not paste such text unchanged. It was written for the lead's own session, and a fresh session is not the lead. For the desktop version:
- Turn every step into "check and list what is wrong". No corrections, replies or messages.
- Replace "this hour" with "the hour before the planned time".
- Leave out any step that needs a connector, unless the lead asks for it and names the connector.
- Expand every shortened path to its full path, and ask for any file the text names without a path.
- Ask for the current timer's id: only the lead's session can see it.
- The lead reads the output file at its next check and makes the corrections.

Save the changed text as your own instructions file and point step 4 of template A at it.

### Session timer, repeating

Use A's prompt. Works only if the same session stays open and idle at those times (F39), a run up to 30 minutes late is fine, and it is needed for under 30 days (F40). Ask the lead. If any fails, use A.

## C. One-time reminder or check

| Works only if | How to check | If not |
|---|---|---|
| Session timer: this same session is open and idle at that minute (F39) | Ask the lead: will it stay open? | One-time desktop task |
| Desktop task: app open and Mac awake then, or late is fine (F10) | As in A | Calendar reminder by the owner himself |

Today, and the session will stay open: tell the lead "at 3:07 PM, <do this>". Avoid :00 and :30.
Otherwise: a one-time desktop task. Say in a local Desktop session: "Create a one-time local scheduled task for <date, time>, folder <path>, with this prompt: ...". Put the date in the prompt and use the "late" rule that fits.

## D. Cloud routine

| Works only if | How to check | If not |
|---|---|---|
| Everything it reads is in the repository, a connector or an allowed website (F41) | List each input | Desktop task |
| GitHub is connected, and the account has cloud scheduled tasks (F56) | The owner looks at claude.ai/code/routines | The owner connects it, or desktop task |
| Hourly or slower (F18) | Schedule line | Desktop or session timer |
| Work on a claude/ branch or in the run's page is an acceptable result (F41) | Ask who reads it | Desktop task |

```
KIND: cloud scheduled task
NAME:                      SCHEDULE: <local time> = <UTC cron, at least 1 hour apart>
REPOSITORY and BRANCH:     (must already hold everything the job reads)
CONNECTORS TO KEEP:        CONNECTORS TO REMOVE: all others
NETWORK: Default, unless <host> is needed
OUTPUT: <file on a claude/ branch, or the run's own page>
OFF SWITCH: the on/off switch on the task's page
PROMPT: <self-contained; what to do, what done looks like, the "approves nothing" line from A>
```
Never put a key in the prompt or the repository. Say which key it needs and leave the rest to the owner.

## E. launchd job (a script, no Claude)

| Works only if | How to check | If not |
|---|---|---|
| The script needs no Claude and no person | Run it by hand once | Template A |
| A user is logged in, since it goes in that user's LaunchAgents | Ask | Not covered here; ask the lead |
| It can read its folders when launchd starts it, not only from your terminal | Not proven by a hand run; check the first real run's err.log | Move its files, or ask the owner about access |
| One run after sleep is enough (F35) | Ask | Have the script work out what it missed |

Save as `<label>.plist` in your job folder, then `plutil -lint <file>`. This runs at 5 past every hour; add an `Hour` key for once a day.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.example.JOBNAME</string>
  <key>ProgramArguments</key><array>
    <string>/usr/bin/python3</string><string>/ABSOLUTE/script.py</string></array>
  <key>StartCalendarInterval</key><dict><key>Minute</key><integer>5</integer></dict>
  <key>StandardOutPath</key><string>/ABSOLUTE/out.log</string>
  <key>StandardErrorPath</key><string>/ABSOLUTE/err.log</string>
</dict></plist>
```
Use full paths for every program. Run the script by hand first. After the owner's yes, the lead copies it to `~/Library/LaunchAgents/` and loads it with `launchctl bootstrap gui/$(id -u) <plist path>`. Off switch: `launchctl bootout gui/$(id -u)/<label>`, then move the plist out of that folder, or it loads again at the next login. A worker runs neither.
