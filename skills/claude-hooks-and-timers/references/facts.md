# Facts behind claude-hooks-and-timers

Each line: the fact in our words, where it was read, and when. Pages change: read the page again before you rely on a line.

## Session timers
- **F01** Of the three timer kinds only cloud runs without the machine on; only the session timer needs an open session; cloud cannot see local files; cloud's shortest gap is 1 hour, a session timer's 1 minute [page](https://code.claude.com/docs/en/scheduled-tasks.md) read 2026-12-23
- **F03** Resuming with --resume or --continue brings back CronCreate timers, except expired repeating ones and one-shots whose time has passed; a self-paced loop has to be started again [page](https://code.claude.com/docs/en/scheduled-tasks.md) read 2026-12-23
- **F38** A background worker keeps a listed set of built-in tools that does not include the cron tools; most others are removed without an error [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F39** A session timer fires only while Claude Code is running and idle, and stops when the session exits; after a resume a repeating timer does not make up missed runs [page](https://code.claude.com/docs/en/scheduled-tasks.md) read 2026-12-23
- **F40** A repeating session timer ends after 30 days (7 if made before 2.1.330) and, except every-five-minutes ones, runs late by up to half its gap, at most 30 minutes [page](https://code.claude.com/docs/en/scheduled-tasks.md) read 2026-12-23
- **F55** Other ways a session timer ends or waits: cancelled, Esc on a self-paced loop, a loop turn that set no next one, Exit and stop tasks, the cron switch turned off, or a busy session, which fires it once when idle [page](https://code.claude.com/docs/en/scheduled-tasks.md) read 2026-12-23

## Desktop tasks
- **F10** When the app starts or the computer wakes, a task that missed runs in the last seven days gets exactly one catch-up run, for the latest missed time [page](https://code.claude.com/docs/en/desktop-scheduled-tasks.md) read 2026-12-23
- **F11** The form refuses schedules more often than hourly; asking Claude in a local Desktop session is not held to that limit [page](https://code.claude.com/docs/en/desktop-scheduled-tasks.md) read 2026-12-23
- **F12** Each local task has its own permission mode; an unanswered permission prompt stalls the run; a watched Run now lets the user save always-allow answers [page](https://code.claude.com/docs/en/desktop-scheduled-tasks.md) read 2026-12-23
- **F42** With the app running and the Mac awake, Desktop checks every minute and starts a fresh session a few minutes after the set time; Keep computer awake stops idle sleep, but closing the lid still sleeps it [page](https://code.claude.com/docs/en/desktop-scheduled-tasks.md) read 2026-12-23
- **F43** A local task is made in the Code tab under Scheduled, New task, with Only on this computer turned on and a local folder picked, or by describing it to Claude in a local Desktop session, one-time tasks included [page](https://code.claude.com/docs/en/desktop-scheduled-tasks.md) read 2026-12-23
- **F44** Manual asks before edits; Accept edits allows file edits and commands such as mkdir, mv and rm inside the working folder but asks for other non-read-only shell commands; Auto runs nearly everything behind a safety checker [page](https://code.claude.com/docs/en/permission-modes.md) read 2026-12-23
- **F53** Hooks from settings apply in both the desktop app and the CLI; the page also treats closing the window and quitting the app as different things [page](https://code.claude.com/docs/en/desktop.md) read 2026-12-23
- **F54** A task can be paused, or skipped because its model needs usage credits; History lists skipped runs with the reason; the prompt file on disk does not hold schedule or folder and stays after a delete [page](https://code.claude.com/docs/en/desktop-scheduled-tasks.md) read 2026-12-23

## Cloud routines
- **F14** Cloud scheduled tasks, formerly routines, keep working with the laptop closed; for Claude Code they are a research preview and may change [page](https://code.claude.com/docs/en/routines.md) read 2026-12-23
- **F17** A fired prompt is not live user input and cannot count as approval during the run [page](https://code.claude.com/docs/en/routines.md) read 2026-12-23
- **F18** Cloud schedules more often than hourly are refused; a bare five-field cron expression is read in UTC [page](https://code.claude.com/docs/en/routines.md) read 2026-12-23
- **F41** Each run clones the chosen repositories, default branch unless told otherwise, and works on claude/ branches; all connected connectors are included unless removed [page](https://code.claude.com/docs/en/routines.md) read 2026-12-23
- **F56** Succeeded only means the session ended cleanly; runs also stop for a lost GitHub connection (off after 72 hours), a usage limit, a paused subscription, or a model that needs usage credits [page](https://code.claude.com/docs/en/routines.md) read 2026-12-23

## Hooks
- **F24** The changelog says SubagentStop's last_assistant_message now holds the report handed back through SubagentHandback [page](https://code.claude.com/docs/en/changelog.md) read 2026-12-23
- **F25** Most settings edits, hooks included, reach the running session without a restart [page](https://code.claude.com/docs/en/settings.md) read 2026-12-23
- **F26** A cloud session does not read the user or project-local settings files; it reads the committed project settings when it started with one repository [page](https://code.claude.com/docs/en/settings.md) read 2026-12-23
- **F27** Exit 2 blocks on events that can block; other failures and PreToolUse timeouts let the action go ahead unless onFailure is block [page](https://code.claude.com/docs/en/hooks.md) read 2026-12-23
- **F29** Command hooks cannot trigger slash commands or tool calls [page](https://code.claude.com/docs/en/hooks-guide.md) read 2026-12-23
- **F30** Hooks from settings files also run inside subagents, and the input then carries agent_id and agent_type [page](https://code.claude.com/docs/en/hooks.md) read 2026-12-23
- **F48** SessionStart with matcher compact fires after automatic or manual compaction; its plain printed text reaches Claude, capped at 10,000 characters [page](https://code.claude.com/docs/en/hooks.md) read 2026-12-23
- **F49** Command hooks run with the user's full account permissions; settings-file hooks are held back until the folder is trusted; disableAllHooks turns them off [page](https://code.claude.com/docs/en/hooks.md) read 2026-12-23
- **F50** SubagentHandback exists only in auto mode, for most workers but not forks, from Claude Code 2.1.271 [page](https://code.claude.com/docs/en/tools-reference.md) read 2026-12-23
- **F51** A hook on SubagentHandback reads the report as tool_input.message; the hooks page says SubagentStop's last_assistant_message is then only closing text, not the report [page](https://code.claude.com/docs/en/hooks.md) read 2026-12-23
- **F52** SubagentStop fires when a worker has finished responding and gives its final text as last_assistant_message; it also fires for Claude Code's own internal agents, whose agent_type is empty unless the session runs as a named agent [page](https://code.claude.com/docs/en/hooks.md) read 2026-12-23

## Our own Mac
- **F32** Claude desktop is 19.39161.7 and carries Claude Code 2.1.355; the claude command was not found in a worker's shell (our own reading, one Mac) read 2026-12-23
- **F34** Plugged in, idle sleep is off (sleep 0); on battery the Mac sleeps after 1 idle minute (sleep 1) (read in the installed copy: `/usr/bin/pmset`) read 2026-12-23
- **F35** The launchd manual: a StartInterval job misses firings during sleep; a StartCalendarInterval job starts at the next wake (read in the installed copy: `/usr/share/man/man5/launchd.plist.5`) read 2026-12-23
