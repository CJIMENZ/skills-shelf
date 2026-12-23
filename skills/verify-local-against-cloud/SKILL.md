---
name: verify-local-against-cloud
description: Prove that a local file and its cloud copy are the same file before either one is removed, evicted or marked done. Records name, path, byte count and checksum on both sides and keeps the record with the work. Use when files were moved or uploaded to a cloud drive, when someone asks whether an upload finished, whether a local copy can go, or to reconcile a transfer that another agent reported, and before any step that frees space by removing a copy. Skip for comparing two local folders, which is the prove-folders-redundant skill.
---

# Verify a local file against its cloud copy

A transfer is only finished when someone can say, per file, what went where and that both ends match. Until then nothing is removed from either side. Bundled tool: `scripts/verify_file.py`.

## When to use

- Before a local copy is deleted or set online-only because "it is in the cloud now".
- Before a cloud copy is deleted because "we have it locally".
- When a ticket says files were moved and the list of files is missing.
- When marking a delivered video or archive as verified in a library or index.

## Steps

1. **Write the transfer record before anything moves.** One line per file: name, source path, bytes, SHA-256 and MD5, intended destination. `python3 scripts/verify_file.py FILE [FILE ...] --md5` prints exactly that line (cloud drives report MD5, so record both). A move with no list cannot be reconciled later.
2. **Check what kind of file the local one is.** If `verify_file.py` prints `PLACEHOLDER`, the "local file" is already the cloud copy shown in a synced folder. It has no local bytes. Deleting it deletes the cloud file. Never delete a synced placeholder to free space.
3. **Read the cloud side through the connector, metadata only.** For each file get the file ID, byte count, created and modified times, and a checksum if the service returns one. Compare with `verify_file.py FILE --expect-md5 HASH --expect-size BYTES`. Size equal and checksum equal is a match. Size equal with no checksum available is "size matched, content not proven": say so in those words, and say where any cloud-side checksum came from.
4. **Ask whether the cloud copy is independent.** A file inside a folder that the sync client mirrors from this Mac is not a second copy: deleting the local file sends the cloud one to trash. Only a copy that lives outside the mirrored folders counts as a backup.
5. **Check the order of events.** The evidence of the upload must be observed after the upload, and after the go-ahead for it. A receipt whose time is earlier than the approval cannot be evidence of the move.
6. **Check access, not just presence.** Open the cloud file's metadata as the account that will need it. A sync marker in a local folder means created, not uploaded and not released.
7. **Check what depends on the local path.** Edit lists, project files, launch scripts and other agents' work folders may point at it. Search before proposing removal.
8. **For an archive, test restoration.** Fetch one part or one sampled file back to a scratch folder, hash it, and compare with the record. An archive nobody has restored from is not yet a backup.
9. **Record the result where it persists**: the per-file table in the workstream's folder and one line on the shared board with the evidence time. Then put the removal to the owner as one yes/no question with the exact list.

## Traps already hit

These are lessons from earlier jobs. None is a fact about the job in front of you.

- **A move with no list.** A transfer was approved and "started"; later no record named a single file, size or destination, and only the agent that did the move could clear it. That is why step 1 comes first.
- **Evidence dated before the approval.** A receipt cited an earlier queue report as if it showed the move.
- **One batch under several names** in several places. Name files, not batches.
- **A lookalike batch.** Uploads found later did not match in count or time: list them as a lead, not as the match.
- **A cloud copy that was only the mirror** of the same folder. Deleting the local file would have removed both.
- **A connector that returned no checksum.** If the value comes from the sync client's local records, say so: it is not a second read from the service.
- **Size alone called verified.** Report separately: checksum match with an independent copy, match but mirror only, and cloud matching the record with no local file left.
- **An eviction tool with no upload check.** Confirm the upload yourself before anything removes a local copy.
- **Sizes, times and a hash sample are preliminary.** Full hashes, remote access, dependency checks and a restore test come before proposing a release.

## What needs the owner's yes

Each of these, by name, each time: uploading anything (private uploads included), deleting a local or cloud copy, setting local files online-only, and sharing a link. Hashing local files and reading cloud metadata need none. Do not open the contents of private cloud folders to "check": metadata is enough for this job.

## Related

`prove-folders-redundant` for two local folders. Before marking a copy verified, check private access, file ID, byte size and checksum.
