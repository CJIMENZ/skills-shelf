# Resources: disk and plan usage

Both are guarded from the first minute and checked before every wave. Run two hit its disk floor (54.1 GiB free against 55) before any money line, and a usage stop cut nine workers at once.

## Disk

**Default floor when the owner is silent:** the larger of 10 GiB or 10% of the volume, always free. The owner may set a higher one (run two used 55 GiB because a game-engine install was planned).

**Need before staffing.** The reality check lists every planned install, build, render, model download and clone with an estimated size: vendor's stated size plus half again for caches and build output (for example an IDE with one device simulator, an engine, a video render at final resolution). Need = sum of those + the enterprise's own budget (default 5 GB for working files).

**Decision rule.** If free disk minus need is below the floor:
1. Do not start the division that needs the space. Others go ahead.
2. Look for a route that fits (no install if a tool is already present, one simulator runtime not all, render at final size only, no repo clones, a portable tool instead of a full suite). If one fits, plan on it and say so in STATE.md.
3. If none fits, put it to the owner before starting, with numbers: "need about N GB, free M GB, floor F GB; options: you free space, approve route X, or drop deliverable Y". Their answer is recorded in decisions.md.
4. Never delete to make room. Cleaning caches outside the enterprise folder (IDE build data, old simulators, package caches) is a split destructive step: worker lists paths and sizes, head verifies, owner says yes.

**The enterprise's own footprint counts.** Exclude `.venv*`, `node_modules`, model weights, frame sequences and clones from any mirror or backup. One worker owns the disk budget in full mode.

**Check:** `df -h <volume>` and `du -sh <enterprise>` before each wave and after each install.

## Plan usage

**Default stop rules when the owner is silent:** above 60% of the five-hour window used, hire two or three at a time; above 80%, no new wave (checkpoint and tell the owner); weekly allowance above 90%, same stop.

**Reading it.** The plan's usage meter is the owner's view (the `/usage` command in Claude Code); the head cannot run it from a tool call. Ask the owner to paste its line at intake and at each gate, and keep the reading with its time in STATE.md.

**Proxy between readings.** A token budget stated at intake, checked against the tokens actually used: a `lean-builder` script (at `haiku`) sums per-call usage from the session transcript files (JSONL under `~/.claude/projects/<project>/`, workers included), or, if those are not found, the token totals shown in workers' completion notices. Track fresh tokens (input, output, cache writes) separately from cache reads. Treat the proxy as a trend, not the meter; when it says the budget is 80% used, ask the owner for a fresh reading before the next wave.

## Added in v1.5

- **Disk can bind before usage does.** In a later run free space (about 48 GiB, pause line 45 GiB) stopped work, not the plan meter. Put a temp-file ceiling and delete-when-done in every brief, and check `df` each wave.
- **Judge the floor against concurrent jobs.** A floor above what is free would have made the archive wait on an install that was waiting on the archive. Before setting or raising a floor, list what else needs space at the same time; if two jobs deadlock on it, the owner decides which goes first.
- **Sync folders: "created" is not "uploaded", and uploaded is not freed.** Check the uploaded flag, then release the local copy explicitly, then poll free space ([cloud-archive.md](cloud-archive.md)).
