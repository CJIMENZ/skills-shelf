# Why did it stop, or never start?

These are the causes the official pages name, plus some we met ourselves. Work down the table; the first match is likely, not proven. Say "most likely" unless you saw the evidence, and say what you could not check.

## Facts to collect first (read-only)

```bash
date
ps -axo lstart=,comm= | grep 'Claude.app/Contents/MacOS/Claude$'      # when the app last started
sysctl -n kern.boottime                                               # when the Mac last started
pmset -g log | grep -E '^[0-9-]+ [0-9:]+ [-+0-9]+ (Sleep|Wake|DarkWake) ' | cut -c1-110 | tail -20
```
If the app started **after** the timer was made, the app was quit, updated or crashed in between. A session timer set before the app's start time lost its running session then.

Ask the lead: which kind it is, its id, when it was made, when it last fired, repeating or one-time, and what its live timer list shows now.

## Session timer

First question: **is it in the lead's live list?** (Only the session that holds it can look: "what scheduled tasks do I have?")

| In the list? | Cause | How to tell | Then |
|---|---|---|---|
| No | One-time timer already fired; it deletes itself | It was a "remind me" | Nothing is wrong |
| No | One-time timer whose time passed while the session was closed; a resume does not bring it back (F03) | The set time falls in a closed gap | Do it now or set it again |
| No | Session, app or Mac was stopped and the session was not resumed in a way that restores timers (F39, F03) | App or Mac start time is later than the timer | Set it again |
| No | Self-paced loop; a resume does not restore it (F03) | Made with `/loop` and no interval | Start the loop again |
| No | Self-paced loop ended: Esc, Claude judged it done, or a turn set no next one (F55) | Read the last loop turn | Start it again if still wanted |
| No | Thirty days up, or 7 if made before 2.1.330 (F40) | Date made | Make it again |
| No | Someone cancelled it, or chose "Exit and stop tasks" (F55) | Ask | Ask before setting it again |
| Yes | Session is busy; it fires once when idle (F55) | Is a long turn running? | Wait |
| Yes | Mac was asleep at the time (F01) | Sleep lines above | Next run should come; missed ones are not promised |
| Yes | Not due yet: up to 30 minutes late (F40), or a resume skipped the missed runs (F39) | The next run time in the list | Wait |
| Yes | It fires, but its work fails or waits on a permission question | Read the last turn it started | Fix that step |
| Either | The scheduler is switched off by `CLAUDE_CODE_DISABLE_CRON` (F55) | Lead cannot create any timer | Ask who set it |

If it must outlive the chat, setting it again only repeats the problem. Draft a desktop task.

## Desktop scheduled task

Open Code tab, Scheduled, the task. Its History gives the reason for a skipped run (F54).

| Cause | How to tell | Then |
|---|---|---|
| App quit, or Mac asleep or lid shut (F42) | History; app start and sleep lines | One catch-up comes (F10); keep app open and Mac plugged in, lid up |
| Missed by more than seven days (F10) | Dates | Run now |
| Paused, or a one-time task already done | Status; "Include completed" in the list | Resume or make a new one |
| Previous run still going, or other tasks were running (F54) | History reason | Shorten the job or space the times |
| Stuck on a permission question (F12) | Open the last run; `started` row with no end | Answer it, then save "always allow" or change the job |
| Model needs usage credits (F54) | Task page | The owner picks another model or decides on credits |
| Ran, but its own rules skipped it | `skipped` or `late-skipped` row in RUNS.tsv | Check the planned-time and late rules |
| Ran a few minutes late (F42) | Actual time in the row | Normal |
| Folder moved, or task deleted (the prompt file stays behind) (F54) | Task list | Make it again |

## Cloud routine

| Cause | How to tell | Then |
|---|---|---|
| Switched off, or a one-time run that is done | Switch and "Completed" on its page | Turn on |
| Wrong hour: a bare cron line is UTC (F18) | Compare with local time | Fix the line |
| GitHub connection lost; off after 72 hours (F56) | Warning on its page | The owner reconnects, then turns it on |
| Usage limit, paused subscription, or model needing credits (F56) | Warning under History | The owner decides |
| Environment, repository or branch not available | Warning under History | Edit the task |
| Waiting on a question, or blocked host or missing connector | Open the run; "succeeded" does not rule it out (F56) | Fix access |

## Hook

| Cause | How to tell | Then |
|---|---|---|
| Event never happened, or not in this mode or for this kind of worker | Read the event's conditions; for reports, `hook-templates.md` part 1 | Add the event that does fire |
| Matcher does not match; case matters | Compare with the exact tool name | Fix it |
| Wrong settings file for this session, or invalid JSON | `/hooks` typed by the owner or the lead in a terminal session; `python3 -m json.tool` on the draft | Move or fix |
| Folder not trusted, or `disableAllHooks` is on (F49) | See the first table in `hook-templates.md` | As there |
| Script fails, times out, or its path is gone | Hand test the exact command; `FAULTS.log` | Fix the script |
| Cloud session (F26) | Ask where it ran | Use a committed project file |

## launchd job

```bash
launchctl list | grep <label>     # process id, last exit code, label
```

| Cause | How to tell | Then |
|---|---|---|
| Not loaded | The command above prints nothing | Lead loads it, after the owner's yes |
| Loaded, but the script fails | Second column there is the last exit code; not 0 is a fault (127 is what a shell returns when a program was not found) | Run by hand; use full paths |
| Slept through a `StartInterval` time (F35) | Sleep lines above | Use `StartCalendarInterval` |
| Mac was off, or nobody logged in | Start time above | Runs at the next set time after login; test if a missed run matters |
