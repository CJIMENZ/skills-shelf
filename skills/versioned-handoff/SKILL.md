---
name: versioned-handoff
description: Write a new numbered handoff file whenever project state changes materially, regenerate STATE.md from measurements, and never overwrite old handoffs. Use when the user says "hand off", "save where we are", "write a handoff", "remember where we left off", "we're about to stop", or when a final version, a blocker or a usage limit changes.
---

# Versioned handoff

## When
A final version changes, a blocker appears or clears, a usage limit or stop is near, or the user asks to save progress.

## Steps
1. Regenerate `STATE.md` with a script that reads real files and command outputs. Do not type state by hand. Format: one line per fact, `<fact> | source: <path or command> | checked: <HH:MM>`. Filled example:
```
# STATE (generated 03:14)
build-A tests: Ran 15 tests, OK | source: final-tests.txt | checked: 03:14
build-B tests: Ran 22 tests, OK | source: python3 -m unittest | checked: 03:13
adopted: build-A (judges split, edge-case test decided, not blind) | source: RECORD.md | checked: 03:14
open items: 0 | source: RECORD.md | checked: 03:14
```
`make_state.sh` beside this file does it: `bash make_state.sh sources.tsv > STATE.md`, where each line of `sources.tsv` is `label<TAB>file<TAB>grep pattern`. It prints the last matching line, or NOT FOUND.
2. Write a **new** file `handoffs/HANDOFF-v<N>-<YYYY-MM-DD>-<slug>.md`:
   - Goal and current best version (path).
   - Verified (how) vs reported.
   - Open items from the work record, each with an owner.
   - User decisions waiting.
   - Next three actions.
   - What no person has looked at yet.
3. Update `handoffs/INDEX.md` to point at the newest handoff and at `STATE.md`. Keep older handoffs unchanged.
4. Redone documents get a new `-v2` file; mark v1 superseded in its first line.
5. Before sending, read the handoff against the log for contradictions.
6. Cold-start test (skip at 4 workers or fewer; optional and recommended after big changes): a brand-new agent reads only `START-HERE.md`, answers "what is the current best version, what is blocked, what next" with sources, and rates findability 1-10.

## Why
A hand-written resume note, an old handoff and the log disagreeing is the usual way a new session starts on stale facts. In the development runs a generated STATE.md plus a fresh numbered handoff raised a cold-start agent's findability rating from 7 to 9 (one test, one rater).

## Limits
Hand-maintained side files (resume notes, decision pages) still go stale; regenerate them or link to STATE.md instead of restating it.
