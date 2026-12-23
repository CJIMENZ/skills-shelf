# Cloud archive: freeing disk by moving folders to a synced drive

Tooling: [tools/cloud-archive/](tools/cloud-archive/README.md). Proven on macOS with Google Drive File Provider, 2 to 4 GiB parts, about 2 GiB/min.

## Rules (each with its reason)
1. **Ask the owner first.** Disk is usually held by things outside the enterprise's folders (old workspaces, caches). They belong to the owner: the owner names what goes and where, and confirms each permanent deletion separately. Reason: a yes to archiving is not a yes to deleting, and the head cannot know what is irreplaceable.
2. **Never build the archive locally when space is tight.** Stream `tar` into fixed-size parts, written one at a time into the synced folder. Reason: a local archive needs the whole size free; a stream needs one part.
3. **"Created" is not "uploaded".** The item-id xattr appears at creation. Wait for the provider flag: `fileproviderctl evaluate PATH` shows isUploaded = 1 and isUploading = 0 (require two consecutive reads, and no conflicts or trash). Reason: moving on early risks a part that never lands.
4. **Uploaded does not mean freed.** Parts stay fully on local disk until released. Release each with `FileManager.evictUbiquitousItem` (tools/cloud-archive/evict.swift; fileproviderctl has no evict), then poll st_blocks. Blocks drop lazily: an immediate check gives false failures, so poll up to about two minutes and retry the evict.
5. **Check the sync app is running** (process list) before starting. Reason: without it nothing uploads and the script just waits.
6. **The worker prepares and never deletes.** The head verifies independently, through a separate channel (the cloud connector, not the local mount): every part present at exact byte size; file count matches; tar stderr empty and exit 0; manifest and file listing uploaded. The head states what was NOT verified (for example checksums the connector does not expose; md5s in the manifest are of the stream, not re-read from the cloud). Then it gets the owner's yes per source, deletes, and logs time, what, and evidence in DELETIONS.log.
7. **Set the free-space floor against real transient need** (one part plus a margin), not a comfortable number. A floor too high deadlocks against a concurrent install that eats space. Revisit it when another consumer starts. Here a 45 then 40 GiB floor stalled; 10 GiB worked.
8. **Make runs resumable.** Write a progress file after every finished part (name, bytes, md5). A failed run (for example evict failure) keeps its record, so a rerun re-streams, verifies the md5 of finished parts and skips them rather than re-uploading. A mismatch means the source changed: stop.
9. **Route note first.** Record the route (mount path, signals that worked, rates, floor) in a ROUTE.md and keep CHECKPOINT.md current; a chain script can run several sources and log failures.

## Sequence
Owner names sources and destination; check app and free space; route note; run one source; head verifies; owner confirms; delete and log; next source.
