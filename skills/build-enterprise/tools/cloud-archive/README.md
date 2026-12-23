# cloud-archive tools
Generic helpers for archiving a folder to a synced cloud folder on macOS (File Provider) with little free disk. Playbook: ../../cloud-archive.md. Nothing here deletes sources.

Build the helper: `swiftc evict.swift -o evict`

Run (resumable; progress in WORKDIR/NAME.progress.json):
`python3 -I archive_to_drive.py --src-parent /path/to/parent --name FOLDER --dest "/path/to/synced/Archive" --workdir /path/to/work --part-gib 2 --floor-gib 10`

Outputs in the synced folder: NAME.tar.part-NNNN, NAME.MANIFEST.txt (part sizes, md5s, counts, issues), NAME.FILELIST.txt. Locally in workdir: progress.json, tar.stderr, ISSUES.txt if any.
Exit 6 (evict failed) or 3/5 is safe to rerun: finished parts are skipped after the script re-streams and md5-matches them. Exit 4 means the source changed; stop and ask.
Requires macOS, a running sync app, fileproviderctl, python3, tar.
