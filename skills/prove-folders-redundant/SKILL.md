---
name: prove-folders-redundant
description: Prove whether one folder is fully contained in another before anyone reclaims its space. Builds a path-and-size comparison, splits live work from cold, hashes the matches, accounts for every file that exists on one side only, and ends in an exact removal proposal for the owner. Use when disk is short, when the same workspace exists in two or three places, when someone asks what is safe to delete, what is taking the space, or whether a mirror or backup is complete. It never deletes. Skip for a local file against its cloud copy, which is the verify-local-against-cloud skill.
---

# Prove two folders are redundant before reclaiming space

"It is a copy" is a claim. This skill turns it into numbers the owner can say yes or no to. Bundled tools: `scripts/disk_report.sh` and `scripts/compare_trees.py`. Both are read-only.

## When to use

- Free space is near a floor and a large folder looks like a duplicate.
- A mirror, preservation copy or backup needs to be shown complete.
- Before proposing any deletion to the owner.

## Steps

1. **See where the space is.** `bash scripts/disk_report.sh ROOT --floor GIB`. It prints free space, the largest items, and anything it could not size in time. It has its own time limit.
2. **Name the two sides.** A is the candidate to remove. B is the copy that stays. Write down why B is trusted: where it lives, who made it, when it was last updated, and whether its own save job is still running.
3. **Line the roots up.** `python3 scripts/compare_trees.py A B --by-top`. If almost nothing matches, check whether one side sits a folder deeper before concluding they differ.
4. **Split live from cold.** The tool counts files in A changed in the last two days. Also check for processes with paths inside A, lock files, and work folders other agents made there today. Live folders are out of scope however well they match.
5. **Hash.** `--hash-sample N` gives a first reading and exits 3: consistent, not proven. Anything that will be proposed for removal gets `--hash-all` on that folder and must exit 0. Matching size and time is not proof of content.
6. **Account for every file that is only in A.** Use `--out DIR` to write the lists. Each such file is either copied to B first, or named in the proposal as a loss the owner accepts.
7. **Work out what removal really frees.** Listed bytes are not freed bytes when files share blocks. Use a tool that reports each file's private (unshared) size if you have one, and say so if you do not. Count hidden stores separately (a `.git` folder can be as large as the files), and remember that a history store may have no other copy even when every current file does.
8. **Check what depends on A.** Launch scripts with fixed paths, renders that write into an old workspace, symlinks, and anything that reads A at start.
9. **Write the proposal, delete nothing.** The exact folder list, bytes each, proof level each (full hash, sample, size only), what is excluded as live, the lists of losses, and the command that would do it as a dry run. One yes/no question for the owner.

## Traps already hit

These are lessons from earlier jobs. None is a fact about the job in front of you.

- **Several copies of one workspace,** one with its own large history store, on a nearly full disk.
- **"Redundant" mostly true and not safe.** Most files matched by path and size, yet some existed only in the copy to be removed, some differed, and part of it was in use that day. Report how much is proven by hash, not how much looks alike.
- **Same size, different content.** A size match is not a content match, and a time mismatch is where to look first.
- **A sample is not proof.** A file is proven redundant only when its every byte has been hashed against the other copy. Hence exit 3 for a sample.
- **Live work inside the "old" folder.** Old scripts were still writing into it.
- **A stale lock that was only a copied file.** Report it; follow the folder's own rules about clearing it.
- **A mirror that had stopped mirroring.** Check the save job's last successful run.
- **Roots one level apart** make two equal trees look unrelated.
- **Free space moves by itself.** Measure at decision time.
- **Rebuildable is not redundant.** Dependency folders and render frames are a separate question for the owner.

## What needs the owner's yes

Every deletion, by name, with the exact list in front of the owner; emptying caches; moving the kept copy; and anything that touches a synced folder. Measuring, comparing and hashing need none. Split the destructive step: the worker prepares the list and the dry run, the lead checks it against the evidence, the owner says yes, and only then does anyone remove anything.

## Related

`verify-local-against-cloud` when side B is in the cloud.
