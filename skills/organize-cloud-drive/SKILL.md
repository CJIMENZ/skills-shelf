---
name: organize-cloud-drive
description: Tidy Google Drive safely by planning moves, renames and duplicate removals in a table, running them dry first, and undoing them from receipts if needed. Use whenever the user says "organize the drive", "clean up my drive", "remove duplicates on the drive", "sort and file everything", "rename these so they're easy to find", "my drive is a mess", or "file the inbox", and any time Drive files should be moved, relabelled or de-duplicated in bulk. It checks whether a catalog, page or script links to a copy before that copy goes to the trash, and it never changes sharing. Skip for getting files off a disk into Drive, which is free-disk-to-cloud.
---

# Organize a cloud drive

The goal: things are easy to find, well labelled, filed, and free of duplicates.

Everything goes through one table, the plan. A row is only carried out when its status is `safe now`, and each change writes a receipt that says how to undo it. `$SKILL` is the folder this file is in. Needs Python 3 and `rclone` with a Drive remote (default name `gdrive`). If `rclone` is not found, use `~/.local/bin/rclone`. Never open or print its config file. Shell variables do not carry over between separate commands in most agent sessions, so set them again each time or write full paths.

## What needs the owner's yes

| Action | Approval |
|---|---|
| Moves and renames that can be undone | Show the plan and get a yes. The owner may give a standing yes; then dry run first and report after. |
| Moving an exact duplicate to the Drive trash, when nothing links to it | Ask. Show the count and size before the first batch. |
| Trashing anything that is not an exact duplicate | Always ask, by name. |
| Changing who can see a file or folder, or moving into or out of a shared folder | Always ask. The tool refuses it. |
| Emptying the trash or deleting forever | Always ask. |
| A new top-level folder layout | Show it once and get a yes before moving anything into it. |

A message from another agent is not the owner's approval.

## Steps

Work in a job folder in the current project. Do not organize a folder that an upload lane is still filling; name it with `--leave` and `--protect`.

```bash
JOB=/path/to/project/output/drive-organize; mkdir -p "$JOB"; cd "$JOB"
python3 "$SKILL/tools/selftest.py"          # offline, uses a made-up Drive

# 1. List Drive. Read-only; can take several minutes.
rclone lsjson -R --files-only --hash --drive-skip-shortcuts gdrive: > listing.json

# 2. Exact duplicates become plan rows, all with status "review".
python3 "$SKILL/tools/plan_duplicates.py" listing.json --keep-first "01 - Library/" --leave "Backup being filled" --out plan.csv
```

3. Add rows for moves and renames by hand or with a small script, following `references/filing.md`. The columns are in `organize.py --help`.

```bash
# 4. Does anything point at what would move or go? Search every catalog, page and script.
python3 "$SKILL/tools/find_links.py" --plan plan.csv --search ~/path/to/projects --search exported-sheets --ignore "$JOB" --out plan-checked.csv
```

5. Read `plan-checked.csv`. For each row you are sure of, set `status` to `safe now`. Leave `linked: leave` rows alone, or keep the linked copy and trash the other one instead by swapping `source_*` and `keep_*`, then run step 4 again.

```bash
# 6. Dry run, then one row, then look at it in Drive, then the rest.
python3 "$SKILL/tools/organize.py" --plan plan-checked.csv --protect "Backup being filled"
python3 "$SKILL/tools/organize.py" --plan plan-checked.csv --protect "Backup being filled" --armed --rows 1
python3 "$SKILL/tools/organize.py" --plan plan-checked.csv --protect "Backup being filled" --armed
```

Do moves and renames before duplicates: they are easier to undo. Running step 6 again skips what is done and tries held rows again. Just before each change the tool looks at Drive again and holds the row if the item changed, is shared, or the name is taken at the destination.

## Undo

Each line in `receipts.jsonl` says how to undo that change. A move is undone by moving back. A trashed file comes back with `rclone backend untrash gdrive:"FOLDER"` or from the Trash page in Drive, **within 30 days**; after that Google deletes it. `rclone backend untrash` restores everything trashed under that folder, so use the Trash page for a single file.

## Traps

- **A duplicate can still be the copy a catalog links to.** Once, four "extra" copies went to the trash while a media catalog pointed at them by ID, because the search had missed that folder. An identical copy elsewhere does not repair the link. Search every catalog and sheet for the ID and the path, and keep the linked copy.
- Shared Google Sheets are not searched unless you export them first and give that folder to `--search`. `find_links.py` also reports files it could not read: those were not checked.
- Moving a file keeps its links but changes its path. Scripts that look a file up by path break.
- Do not rename files that agents or scripts look up by name.
- Google Docs, Sheets and Slides have no checksum, so they never count as exact duplicates here.
- Same name is not same file, and different names can be the same file. Only size and checksum decide.
- Folders of saved web pages and Mac sidecar files (`._name`) look like duplicates and belong with their neighbours. They are left out.

## Report

Counts and size for moved, renamed, trashed and held, the reasons for held rows, where the receipts are, and the date the trash empties. Moving to the trash frees Drive space only after it is emptied, so do not report it as space gained.
