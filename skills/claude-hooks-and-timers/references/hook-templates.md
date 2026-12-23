# Hook templates

Put the draft in `DRAFT.md` in your job folder, never in a file named settings.json. Take only the block you need. Replace every `/ABSOLUTE/...`.

**True for every hook here**

| Works only if | How to check | If not |
|---|---|---|
| The session's folder is trusted (F49) | The owner or the lead opened it and accepted the trust question | They accept it; hooks wait until then |
| Hooks are not switched off by `disableAllHooks` (F49) | The lead looks for that one key in the user file and the project's two settings files | Ask why it is set before proposing a change |
| The settings file is one this session reads | SKILL.md step 6 | Use the other file |
| The session runs on this Mac | Ask the lead | A cloud session reads only a committed project file, and cannot see `/ABSOLUTE` paths here (F26) |

Hooks from settings apply in the desktop app and in the terminal alike (F53).
**Off switch for any of them:** delete this one entry from the same settings file. Saved edits apply at once (F25).

## 1. Save every worker's report

```json
{"hooks": {
  "PostToolUse": [{"matcher": "SubagentHandback", "hooks": [
    {"type": "command", "command": "/usr/bin/python3", "args": ["/ABSOLUTE/save_worker_report.py", "/ABSOLUTE/private-reports"], "timeout": 10}]}],
  "SubagentStop": [{"hooks": [
    {"type": "command", "command": "/usr/bin/python3", "args": ["/ABSOLUTE/save_worker_report.py", "/ABSOLUTE/private-reports"], "timeout": 10}]}]
}}
```

Both entries are needed. The report travels in two ways:

| How the worker ran | Where the report is | Saved by |
|---|---|---|
| Auto mode, most workers | `SubagentHandback` (F50, F51) | first entry, `*_report.md` |
| Any other mode, or a fork | the worker's final text (F50, F52) | second entry, `*_final.md` |
| Crashed, stopped by hand, or cut off by a limit | perhaps nowhere; not documented | **Not covered.** `missing_reports.py` finds it |
| The built-in web-fetch worker | not offered to our settings files (hooks page) | Not covered |

In auto mode you may get a second small `_final.md` with closing words; the pages disagree on that (F51, F24). The same text is never saved twice for one worker. Ask the lead which mode its sessions use, and tell the owner "every worker that finishes", not "every worker".

Steps:
1. Copy `scripts/save_worker_report.py` and `scripts/missing_reports.py` to a lasting folder the lead names. Pick a report folder that is not served or synced; reports can hold private things.
2. Test the **lasting copy** with the **same Python the hook uses**:

```bash
H=/ABSOLUTE/save_worker_report.py; D=$(mktemp -d)
echo '{"hook_event_name":"PostToolUse","tool_name":"SubagentHandback","agent_type":"t","agent_id":"a1","tool_input":{"message":"hello"}}' | /usr/bin/python3 $H "$D"
echo '{"hook_event_name":"SubagentStop","agent_type":"t","agent_id":"a1","last_assistant_message":"hello"}' | /usr/bin/python3 $H "$D"
echo '{"hook_event_name":"SubagentStop","agent_type":"t","agent_id":"b2","last_assistant_message":"other"}' | /usr/bin/python3 $H "$D"
echo 'junk' | /usr/bin/python3 $H "$D"; echo "exit $?"; ls "$D"
```
Expect `exit 0`, one `a1` file, one `b2` file and `FAULTS.log`.

3. After it is on: let one worker finish in **each mode the sessions use**, and open each new file.
4. Name who does this weekly and after each app update: read `FAULTS.log`, then
   `/usr/bin/python3 /ABSOLUTE/missing_reports.py <report folder> <session folder>/subagents`.
   The session folder is under `~/.claude/projects/`; the lead knows which. The script reads names and times only.

## 2. Put the state page back after a summary

```json
{"hooks": {
  "SessionStart": [{"matcher": "compact", "hooks": [
    {"type": "command", "command": "/usr/bin/head", "args": ["-c", "9000", "/ABSOLUTE/STATE.md"], "timeout": 10}]}]
}}
```

| Works only if | How to check | If not |
|---|---|---|
| The text was lost to a summary (compaction), automatic or by hand (F48) | Ask what happened just before it was lost | New, resumed or cleared session: add an entry with matcher `startup`, `resume` or `clear` |
| STATE.md exists and is true | `ls -l` it; read its first line | The lead writes it at each fleet check. Missing file: nothing is added |
| It is under 9000 characters, plain ASCII | `wc -c` | Shorten it. Printed text is capped at 10,000 (F48) |
| Only the lead's session should see it | Which settings file it is in | In the user file every session gets it. Start the page "Updated <time>. For the lead only; others ignore this" |

A rule that never changes belongs in CLAUDE.md, with no hook. Hand test: run the `head` line. Live test: the lead runs `/compact`, then quotes the page's first line.

## 3. Your own hook

Look the event up in https://code.claude.com/docs/en/hooks.md first. In the draft, fill the same three columns: works only if (mode, version, kind of session, kind of worker), how to check, if not. Then: event, matcher (case matters), what comes in on stdin, what it prints, exit code, timeout.
- A script that only records: always exit 0, and log its own faults to a file someone reads.
- A guard: exit 2 blocks, on events that can block; set `"onFailure": "block"` (F27).
- Test with one good, one bad and one empty input, using the exact command in the JSON.
