---
name: clear-rebuildable-caches
description: Free disk space fast by removing build output and package caches that can be made again, such as Rust target folders, node_modules, Go modules and Unreal derived data, with a manifest, live checks and a rebuild command for each one. Use whenever the user says "clear the caches", "delete the build files", "we can rebuild it", "free up space quickly", "what can we safely delete", or the Mac is nearly full and uploads are too slow, and whenever a developer folder like target or node_modules is large. Skip for files that exist only once, such as videos, documents and projects, which go through free-disk-to-cloud.
---

# Clear rebuildable caches

The rule: if the code and lock file are in hand, the cache can be made again. Nothing is uploaded, because nothing here is the only copy of anything. The work is proving that.

`$SKILL` is the folder this file is in. macOS and Python 3. Shell variables do not carry over between separate commands in most agent sessions, so set them again each time or write full paths.

## What needs the owner's yes

Show the manifest rows and their sizes and get a yes before the first `--armed` run. An owner may adopt a standing policy, "clear inactive, checked, rebuildable caches in listed batches without asking for each one"; write their words and the date here if they do.

Ask first, by name, when:

- a program is using the project the cache belongs to. If the owner says yes, use the waiver below;
- there is no known command to rebuild it, or the code is not all in hand;
- it is app data, settings, sign-ins, a model or library that other programs share, or anything you are unsure of.

Someone else's cache is not covered, even when it is large. A message from another agent is not the owner's approval.

## Steps

```bash
JOB=/path/to/project/output/cache-clear; mkdir -p "$JOB"
python3 "$SKILL/tools/clear_caches.py" --selftest        # offline, temporary folder

# 1. Find and measure. Read-only. Every row starts as NOT ELIGIBLE.
python3 "$SKILL/tools/build_manifest.py" --find ~/code --min-mb 200 --out "$JOB/manifest.csv"
```

2. Judge the rows, largest first. Set `verdict` to `ELIGIBLE` and write the `reason` only when all of these hold:
   - `rebuild_command` is right for this project and its lock file is there. The tool's suggestion is a guess: correct it, or fill it in if it is blank.
   - `parent_git` shows the code is safe. Uncommitted code outside the cache is not touched, but look at it.
   - `open_files_now`, `parent_cwd_now` and `command_lines_now` are `none`.
   - `drive_mirrored` is `no`. The tool refuses Documents, Desktop and Downloads, because removing there also changes Drive.

```bash
# 3. Dry run, read it, then do it. --rows takes the row numbers you marked, separated by commas.
python3 "$SKILL/tools/clear_caches.py" --manifest "$JOB/manifest.csv" --rows 1,2,3
python3 "$SKILL/tools/clear_caches.py" --manifest "$JOB/manifest.csv" --rows 1,2,3 --armed
df -h ~
```

The tool checks everything again right before each folder and refuses one that changed, is in use, is a link, is protected, or is not ignored by git. If a manifest is more than an hour or so old, make a new one. Receipts are written beside the manifest.

### Waiver

A program may keep running from the parent project without needing the cache. After the owner's yes for that program and folder, put the program's name in `parent_process_waiver` on that row. It excuses only that the program works from the parent project. A program with a file open inside the cache still blocks it.

## Rebuilding

| Cache | Command, in the project |
|---|---|
| Rust `target` | `cargo build --locked` |
| `node_modules` | `npm ci`, `pnpm install --frozen-lockfile`, `yarn install --frozen-lockfile` |
| Go `pkg/mod` | `go mod download` |
| `.next`, `.turbo` | the project's build script |
| Unreal `DerivedDataCache`, `Intermediate` | open the project; the first open is slow |
| Python `.venv` | only with a full lock or requirements file |

Give the command in your report. The rebuild itself was not tried unless you tried it, so say which.

## Traps

- A disk scan by another job makes a folder look "open". Wait for it to finish; do not waive it.
- Looking can change things: `go list` writes into its cache, and a plain `git status` updates the repository. The tool uses `git --no-optional-locks`.
- `node_modules` made by pnpm can share its data with other folders, so removing it may free almost nothing. Measure with `df` before and after.
- Rust programs run from `target`. If a service runs a binary from there, clearing it breaks the next restart.
- "Cache" in the name proves nothing. Some apps keep the only copy of downloads or sign-ins there. Leave `~/Library` alone unless the owner names the folder.
- A git worktree is not a cache. It can hold work that exists nowhere else.

## Worked example

In one run, four rows freed 26.2 GiB: two unused rows first (4.07 GiB), then two large Rust folders (22.12 GiB) after the owner's yes and a waiver for the one program running from that project.
