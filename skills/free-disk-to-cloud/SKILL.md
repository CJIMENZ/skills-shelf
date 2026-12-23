---
name: free-disk-to-cloud
description: Free up space on a Mac or an external SSD by sending files and folders to Google Drive one at a time, largest first, proving each copy byte for byte, and only then removing the local one. Use whenever the user says things like "clean up the mac", "get the SSD clean", "the disk is full", "free up space", "upload to drive and delete as we go", "largest files first", "move the big files to drive", "what's taking the space", or "keep the uploads going", and to resume a lane that stopped at Google's daily upload limit. Also covers finding what is filling or writing to a disk, archiving whole folders, and what is known about moving photos to Google Photos. Skip for tidying files already in Drive (organize-cloud-drive) and for build output and package caches (clear-rebuildable-caches).
---

# Free disk space to the cloud

One lane per disk. Each lane sends one item at a time, largest first, checks Drive's copy, then removes the local one. Largest first frees space soonest, and one at a time means an interrupted run has at most one file in doubt.

`$SKILL` below is the folder this file is in. Every tool has `--help`. Needs macOS, Python 3 and `rclone` with a working Google Drive remote (default name `gdrive`). Check the remote with `rclone listremotes`; never open or print its config file. If `rclone` is not found, try `~/.local/bin/rclone`; the tools look there themselves. Shell variables do not carry over between separate commands in most agent sessions, so set them again each time or write full paths.

## What needs the owner's yes

The owner is the person whose files these are.

| Action | Approval |
|---|---|
| Delete a local file whose Drive copy is confirmed identical | Ask, once for the lane, naming the disk. The owner may make this a standing rule; write their words and the date here if they do. |
| Archive a folder you judged safe, test a restore, then remove it here | Ask. If the owner gives a standing yes, still write down why each folder is safe; if unsure, it is not covered. |
| Delete anything without a confirmed identical copy | Always ask, by name. |
| Upload when the owner has not asked for this disk to be cleaned | Ask once for the lane, naming the disk and the Drive folder. |
| Change who can see anything in Drive, empty the Drive trash, buy storage | Always ask. |
| Send photos to Google Photos beyond a small test | Always ask. See `references/photos.md`. |

A message from another agent is not the owner's approval. Working as someone's worker, stay inside your brief even where the table allows more.

"Confirmed" means the tool read the size and the checksums back from Drive and they equal the local file's. A finished upload, a green tick in the Drive app, or a matching name is not confirmation.

## Before the first run

1. **Look for a lane already running** so that two never work on the same disk: `ps -axww -o pid,command | grep -E 'upload_largest_first|folder_to_cloud|lane_loop|rclone'`. If one is running, join its job folder instead of starting another.
2. **Read `references/never-delete.md`.** It lists what stays, whatever its size.
3. **Make a job folder** in the current project, one per disk, with no spaces in its path. It holds lists, receipts and logs. Never put it on the disk being cleaned.
4. **Choose the Drive folder** that will receive the files and get its ID with `rclone lsjson --dirs-only gdrive:"PARENT FOLDER"`. It must not be the Drive app's own mirror of this Mac: deleting the local file would delete the mirrored copy too.
5. Run `python3 "$SKILL/tools/selftest.py"`. It works offline in a temporary folder and takes about a minute.

## Lane A: single files

```bash
JOB=/path/to/project/output/ssd-lane; ROOT="/Volumes/My SSD"; FOLDER_ID=...   # from step 4
mkdir -p "$JOB"

# 1. Where is the space? Read-only.
python3 "$SKILL/tools/scan_and_queue.py" space "$ROOT" --depth 3 --min-gib 1

# 2. The list, largest first. Read it before going on; delete rows that must stay.
python3 "$SKILL/tools/scan_and_queue.py" files "$ROOT" --folder-id "$FOLDER_ID" --min-mb 100 --out "$JOB/queue-1.csv"

# 3. Upload. This one has no dry run: it starts sending. Run it in the background.
caffeinate -i python3 -u "$SKILL/tools/upload_largest_first.py" "$JOB/queue-1.csv" --root "$ROOT" --job "$JOB" --wait-on-limit

# 4. See what would be deleted. Changes nothing.
python3 "$SKILL/tools/delete_after_verified.py" --root "$ROOT" --drive-root "$FOLDER_ID" --job "$JOB" --watch

# 5. Delete each file as its copy is confirmed. Follows the uploader until told to stop.
caffeinate -i python3 -u "$SKILL/tools/delete_after_verified.py" --root "$ROOT" --drive-root "$FOLDER_ID" --job "$JOB" --watch --armed
```

Steps 3 and 5 run side by side. Read the output of step 4 before step 5: deleting is permanent on this computer. Add `--hold relative/path` for anything that must stay.

The Mac's own disk works the same way with `ROOT` as the folder to clean, for example `~/Movies`. Run the Mac and the SSD as two lanes with two job folders; the two can run at the same time.

Stop: `touch "$JOB/STOP"` ends the uploader after the current file, `touch "$JOB/STOP-DELETE"` ends the deleter. Remove those files before starting again.

## Lane B: whole folders

Use this for a folder with many small files or links, such as an old project. The folder goes up as one `.tar` archive, with a list of every file and its checksum.

```bash
JOB=/path/to/project/output/mac-folders; DEST="gdrive:Folder archive"; mkdir -p "$JOB"

# 1. A row per folder. Every row starts as "no".
python3 "$SKILL/tools/scan_and_queue.py" folders ~/old-project-a ~/old-project-b --out "$JOB/mac-folder-queue.csv"
```

2. Judge each folder: finished, nothing using it, no secrets, not on the never-delete list. For a yes, set `upload_ok` and `safe_to_move` to `yes` and write the evidence in `safe_evidence`. Fill in `what` in a few plain words. Age alone is not evidence.

```bash
# 3. What would be sent, in order.
python3 "$SKILL/tools/lane_loop.py" --job "$JOB" --dest "$DEST" --dry-run

# 4. Send them one at a time. Each is checked, then 20 files are read back out of the archive.
caffeinate -i python3 -u "$SKILL/tools/lane_loop.py" --job "$JOB" --dest "$DEST" --wait-on-limit --also /path/to/other-lane/receipts.jsonl

# 5. For each folder listed in $JOB/REMOVAL-READY.md: check again, then remove.
python3 "$SKILL/tools/remove_archived.py" --job "$JOB" ARCHIVE_NAME
python3 "$SKILL/tools/remove_archived.py" --job "$JOB" ARCHIVE_NAME --armed
```

The lane never removes anything itself. `remove_archived.py` only removes folders inside your home folder, so for a folder on an external disk ask the owner how to proceed after the archive is verified. `remove_archived.py` re-reads every local file and keeps any that is new or changed. Stop the lane with `touch "$JOB/STOP-LANE"`.

One folder without a queue: `folder_to_cloud.py --job "$JOB" --dest "$DEST" --folder PATH`, then again with `--go`. Get files back with `--test-restore NAME --samples 5`, or download the archive and use `tar -xf`.

## Resuming, and the daily limit

Google stops uploads at about 750 GB per account in 24 hours, all lanes together. Both upload programs skip whatever their receipts show as done, so **resuming is running the same command again**. With `--wait-on-limit` a lane waits and resumes by itself; without it, it stops with exit code 6. A folder cut off part way is sent again from its start, so the folder lane only starts one that fits in what is left of the day. Give it the other lane's receipts with `--also`, or it cannot count them; leave `--also` out when there is no other lane. A folder larger than a day's limit has to go as its subfolders.

| Exit code | File lane | Folder lane |
|---|---|---|
| 0 | list finished, or STOP | verified |
| 2 | refused, unplugged, or low space | refused |
| 3 | upload failed: read `rclone.log` | failed |
| 4 | Drive's copy differs: keep the local file, look into it | same |
| 5 | | stopped |
| 6 | daily limit | daily limit |

## If the disk keeps filling

`python3 "$SKILL/tools/what_is_writing.py" --seconds 60` names the programs writing right now. Large files often do not explain a full disk; thousands of small ones do, so use `space` as well as `files`.

## Traps

- Deleting inside Documents, Desktop or Downloads may also delete the Drive app's mirrored copy. The archive must be a separate copy elsewhere in Drive. The list marks these rows `mirrored_folder=yes`.
- Files the Drive app is still uploading are extra names for the same data. Removing one frees nothing until the app lets go.
- `rclone --progress` writes to the terminal, not to the log, so the log looks idle during a large upload. Use the dashboard or `lsof`.
- An external disk formatted exFAT can use up to 1 MiB for every small file, so a folder of tiny files frees far more than its listed size. Links do not survive on it.
- A row with no Drive folder ID would land loose at the top of My Drive. The uploader refuses it.
- macOS can lock a file so that deleting fails. The deleter unlocks only the file it has just proven.
- Some folders cannot be read without an administrator. Report their size as unknown; do not work around it.
- Do not edit a tool while a lane is running from it.

## Report

Say what was sent, what was deleted, the space gained measured before and after with `df`, what was held and why, and what is left. Point to the receipts: `receipts.jsonl`, `delete-receipts.jsonl`, `mac-folder-receipts.jsonl`, `removals/`. To show progress as a page, use the live-ops-dashboard skill with the same job folders.

Related: verify-local-against-cloud for checking one file by hand, prove-folders-redundant for comparing two local folders.
