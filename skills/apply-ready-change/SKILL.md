---
name: apply-ready-change
description: Prepare a change to files you may not touch - live routines, settings, worker types, skills, a running tool's code, another job's files - as a tested set that the lead can put in with one command and take out with one command. Holds before and after copies, a check that the live file has not moved, a rehearsal on copies, a dry run, a backup, and an APPLY.md. Use when a brief says "not applied", "deliver it apply-ready", "prepare the patch", "read-only, I will apply it", "give me the exact steps and the undo", and when the lead is about to put such a set in or take it out. Skip for changes to a repository, where a branch and a pull request already do this.
---

# A change that is ready to apply

The person applying it did not make it, is busy, and may do it hours later when the file has moved. So the set has to notice that by itself, and going back has to be as easy as going in.

`T=<this skill's folder>/scripts/apply_set.py`

## Make the set (the worker)
1. **Copy first.** Put the live file in `before/` in your job folder, then edit a second copy in `after/`. Never edit the live file "just to test".
2. **One change, one set.** Two changes that need separate yeses are two sets. If the second sits on the first, say which goes first.
3. Write `set.json`. A new file has `"before": null`.
   ```json
   {"files": [{"live": "/full/path/file.json", "before": "before/file.json", "after": "after/file.json"}]}
   ```
4. **Rehearse:** `python3 $T <set folder> rehearse`. It applies and undoes on copies, compares both steps, and says whether the live files still fit.
5. **Prove it does its job, not only that it copies.** Run the program's own tests or loader on a copy that holds the `after/` files, and save the output. Give one before and after a person can see.
6. **Try to break it once:** a live file that changed, a missing folder, a second apply.
7. Write `APPLY.md`, one page:
   ```text
   # Apply <what>. Nothing here has been applied
   What changes, in plain words, and which files. Whose yes it needs, and whether that yes is on record.
   When: not before / not between / waits for job N
   Check:  python3 <T> <set> check
   Apply:  python3 <T> <set> apply --write        then the restart or reload, if any
   Prove:  one command or one look at the live thing, and what good looks like
   Undo:   python3 <T> <set> undo --write         then the same restart
   Not tested:
   ```

## Put it in (the lead)
1. Read `APPLY.md` and its "Not tested" line. Is the yes on record for this change, not a similar one?
2. `check`, then `apply` without `--write`, then with it. STOP means a file moved: send it back or merge by hand. Do not copy over it.
3. Do the "Prove" line on the live thing. A copied file is not a working change.
4. If the proof fails, undo first and study afterwards.
5. Write `Applied <time from date>` or `Superseded` at the top of `APPLY.md`, so nobody applies it twice.

`undo` refuses if somebody changed a file after the apply, so their work is not lost. It keeps the removed version in the set folder.

## Traps already hit
| Trap |
|---|
| The live file had already been fixed by someone else when the yes came. It was found before copying, and the set was marked superseded |
| Two jobs had fixes for the same page. The apply sheet had to say "wait until the other job is done with the page" |
| The owner may answer a card while the set waits. The apply script reads his answers first and stops |
| Not every loader reads a new file at once. If you did not test the reload, say so |
| "Restart" is not a free step: only one was allowed that day, and a restart logs people out |
| An old yes covered three files; the set had ten. Name what the yes covered |
| The compare printed STOP, but the copy on the next line would still have run. The stop has to stop the copy |

## Needs a yes
- **Lead:** any apply. The worker never applies its own set.
- **The owner:** a set that spends, publishes, deletes, changes a schedule or a security setting, or switches an agent on or off.
- Restarting a live system follows the lead's rule for that day. After one, prove it still works.

The tool refuses names that look like secrets. Do not work round that: a secret is the owner's own step.
