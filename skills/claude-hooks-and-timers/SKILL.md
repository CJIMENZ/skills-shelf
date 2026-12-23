---
name: claude-hooks-and-timers
description: Pick and draft the right automatic thing for a job on a Mac, whether a Claude Code hook, a session timer, a desktop scheduled task, a cloud routine or a plain launchd job, and say plainly what survives a closed session, a closed app, a sleeping Mac and a restart, and what needs the owner's own setting change. Use when someone says make this run by itself, every hour, every morning, overnight, remind me later, keep checking, do this whenever a worker finishes, reload the state after a summary, why did the timer stop, or will it still run if I close the laptop. Drafts only, never switches anything on. Skip for whether a run really happened, which is check-routine-ran, for a run that hits its time limit, which is diagnose-routine-timeout, for making an approved settings edit, and for simply starting an approved cloud schedule or in-session repeat.
---
# Hooks and timers: pick, draft, hand over

Use this when work should start without someone typing. You deliver a draft and an honest "this stops when..." line. The owner or the lead switches it on, because these things act later with nobody watching. Fact ids like (F10) are in `references/facts.md`; pages were read on 2026-12-23 and change often.

## 1. Clock or event?

- **"When X happens in a session"** (a summary, a worker finishing, a tool call): a hook. A hook has no clock.
- **"At a time" or "every N"**: a timer. Pick it with the tables.
- **Needs no thinking by Claude** (copy a file, run one script): a launchd job. It uses no Claude session.

## 2. What survives what

| Kind | Session closed | App quit | Mac asleep | Mac restarted |
|---|---|---|---|---|
| **Hook** | Setting stays; nothing fires until a session has that event | Same | Same | Same; it is a line in a settings file |
| **Session timer** (`/loop`, CronCreate) | **Stops**. Back if that same session is resumed; missed runs are lost (F39, F03) | **Stops** (F39) | Does not run (F01). At wake: not documented; test first | **Stops** until that session is resumed (F03) |
| **Desktop scheduled task** | **Runs**, in a fresh session (F42) | Does not run. One catch-up when the app opens (F42, F10) | Does not run. One catch-up on wake (F10) | Task is kept (F01), but waits until the app is open (F42) |
| **Cloud routine** (now "cloud scheduled task") | **Runs** | **Runs** | **Runs** (F14) | **Runs** |
| **launchd job** (no Claude) | **Runs** | **Runs** | `StartInterval` misses it; `StartCalendarInterval` runs once on wake (F35) | Loads again at login if its plist is in LaunchAgents |

- "App quit" means Cmd+Q. Closing only the window is a different thing (F53); we have not tested whether tasks go on. Tell the owner to leave the window open.
- "Resumed" is documented for `claude --resume` and `--continue`. The pages do not say that reopening a session in the desktop app restores its timers. Test first.
- A catch-up covers seven days and only the latest missed time (F10). A 9 AM job can run at 11 PM.

## 3. Choose

| The job | Use |
|---|---|
| Lead must act on it with what it knows now, today only | Session timer |
| Must read this Mac's files and outlive the session, or remind on a later day | Desktop scheduled task |
| Must run with the Mac off, and all it needs is in a GitHub repository or a connector | Cloud routine |
| A script alone is enough | launchd job |
| Must happen on every matching event | Hook |

Limits that change the choice:
- **How often.** Session timer: 1 minute. Cloud: 1 hour (F01). Desktop: 1 hour in the form; Claude can set less when asked in a local session (F11).
- **Files.** A cloud run gets a fresh clone, never this Mac's folders (F01, F41). If the job reads local files, cloud does not fit.
- **Life and lateness.** A repeating session timer ends after 30 days, and runs up to 30 minutes late (F40).
- **Who can set it.** A background worker does not get the cron tools (F38). The lead creates session timers.

## 4. Look before drafting (read-only)

```bash
python3 -c "import json,os;print(json.load(open(os.path.expanduser('~/.claude/settings.json'))).get('hooks','no hooks'))"
ls ~/.claude/scheduled-tasks 2>/dev/null || echo "no local desktop tasks found"
pmset -g custom | grep -E 'Power:|^ sleep'
ls ~/Library/LaunchAgents
```

The first line prints only the hooks. Never print the whole settings file; it has an `env` block. Read the sleep lines for both power states: ours never slept when plugged in, and slept after one idle minute on battery (F34).

**Get from the lead:** the job's instructions file, output folder, live timers with their ids (you cannot see them), and who reads the result. Mark anything you cannot get MISSING and ask. Do not invent a path. A worked case is in `references/timer-templates.md`, part B.

## 5. Draft a timer

Copy the matching template from `references/timer-templates.md` into `DRAFT.md` in your job folder: A desktop, C one-time, D cloud, E launchd. A session timer uses A's prompt, given to the lead. Keep these parts, whatever you change:
- **Conditions.** Each template lists what it works only if, how to check, and what to use instead. Fill that in too.
- **Absolute paths.** Each run starts fresh and knows nothing.
- **Rows keyed to the planned time**, never "this hour". A :55 run can start after the hour turns and block the next one.
- **A late rule.** A job that only reads runs in full when late. Skip late work only where lateness makes it wrong. A morning report or news page is never late-skipped: on a Mac that sleeps at night it would never be made.
- **A `started` row first.** An unanswered permission question stalls a run (F12), so it cannot report itself. "Started" with no end, or no row at all, is the alarm. Name who looks. If the owner is the reader, tell him: no page with today's date means it did not work; open the task's History.
- **"This approves nothing."** A stored prompt is not consent; the cloud page says so outright (F17), and we hold every timer to it.

**Permission mode for a desktop task** (F44):

| Mode | Use for |
|---|---|
| Manual | A first trial with someone watching. It asks before each edit |
| **Accept edits** (our usual pick) | Reads files, writes in its own folder. Asks for most other shell commands. It also allows `rm` inside that folder, so give the task a folder of its own, never the whole project |
| Auto | Commands differ from run to run. A checker judges each one. Say why you need it |
| Bypass permissions | Never |

**Who creates it.** After the owner's yes, he or the lead does. Either say in a local Desktop session: "Create a local scheduled task from <path to DRAFT.md>; show me the settings before saving." Or in the **Code** tab: **Scheduled**, **New task**; name; prompt; **Advanced settings**, turn on **Only on this computer**; pick the folder, schedule and mode; **Create** (F43). The form has presets only, so set a cron line afterwards under **Edit**, **Custom** (F11). Schedule and folder are not in the prompt file on disk (F54). After a restart the owner must open the app again, so tell him.

**Web reads** may ask too, and a site not seen in the trial could stall a later run. Name the sites in the prompt, allow each in the watched run, and skip any other.

A bare cron line is local time on desktop (F11) and UTC in the cloud (F18).

## 6. Draft a hook

Start from `references/hook-templates.md`: saving every worker's report, putting the state page back after a summary, or your own. Put the exact JSON, the script and the settings file it belongs in into `DRAFT.md` in your job folder, never in a file named settings.json.

**State the conditions.** A hook that never matches gives no error. So each draft says what it works only if, how to check that, and what covers the rest. The common miss: `SubagentHandback` exists only in auto mode, and not for forks (F50). To catch every finished worker you also need `SubagentStop` (F52). The template has both.

Which settings file:
- **One project:** `.claude/settings.json` in the folder the session starts in. Ask the lead which folder that is; a session that starts in a scratch folder may not load a file kept in the project folder.
- **Every session on this Mac:** `~/.claude/settings.json`. It then fires in unrelated sessions too.
- Cloud runs never read the user file. They read the committed project file only when started with one repository (F26).

Whoever installs it **merges** it into the file, never pastes over it.

## 7. "Why did it stop?"

Use `references/why-it-stopped.md`. It lists the causes for each kind and how to tell them apart. In short:
1. Find the kind, when it was made, and when it last worked.
2. Run the read-only commands there: when the app last started, when the Mac last started, when it slept.
3. For a session timer, ask the lead whether it is still in the live timer list. **Listed:** busy, asleep, or not due yet. **Not listed:** it ended, was cancelled, or was lost when the session stopped.
4. Match one row. Say "most likely" unless you saw the proof, and name what you could not check.
5. Offer the fix. If the job must outlive the chat, that is a desktop task, not the same timer again.

## Traps

- **A saved hook edit is live at once**, in sessions already running (F25). "Just adding it to the file" is switching it on.
- **`claude` may not be on a worker's PATH** (F32). Check with `command -v claude`. Do not build a draft or a proof on it.
- **Hooks also fire inside workers** (F30). Match narrowly and set a timeout.
- **A broken guard lets things through.** Only exit 2 blocks; a crash or timeout does not, unless `onFailure` is `block` (F27).
- **A hook cannot call a tool or a slash command** (F29). It can print text or run a script.
- **Pages disagree on whether `SubagentStop` carries an auto-mode report**: hooks page no (F51), changelog yes (F24). Use both events, as in the template.

## Needs the owner's yes

Show him the exact text, what it can touch, and the off switch. A yes covers that text only.
- Any hook: it runs with his full account rights (F49).
- Any desktop task: its mode and each "always allow" (F12). Any cloud routine: repository, connectors, network.
- Keep computer awake, loading a launchd job, or removing an existing timer.

## Prove it worked

Before the hand-over: no MISSING left, JSON parses (`python3 -m json.tool FILE`), any script passed its hand test. Report "drafted, not on".

After it is switched on:
1. **Timer:** Run now once, watched, and answer each permission question (F12). Then wait for a run that started **on its own**, and open its output.
2. **Hook:** cause the event once in each mode and kind of session it must cover, and look for the effect. Name who checks it weekly and after each app update; a dead hook is silent.
3. **Survival:** close the session and see the next run happen. For a night job, also leave the Mac one night as the owner really leaves it. Until then say "should survive".
4. **Replacing an old timer:** the new one only reads and writes to its own folder while the old one goes on working. After two clean runs, ask for the old one to be removed.

Every source: `references/facts.md`.
