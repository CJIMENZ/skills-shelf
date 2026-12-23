---
name: hand-over-a-worker
description: Hand a running job from one worker to a fresh one without losing anything - a checkpoint that stands alone, the moment to say "replace me", and how the lead swaps workers without two of them on one job. Use when a brief says keep a checkpoint, when your context is filling (about 24 pictures or 64 commands, or 250,000 tokens), when the lead says "hand over", "wrap up", "write your checkpoint" or "you're nearly full", when a worker is slow, stopped or cut off, and when anyone is about to replace, resume or take over from a worker, including one that keeps a queue or a shared record. Skip for a job that is finished (write RESULT.md) and for writing a first brief (brief-temporary-worker).
---

# Hand over a worker

The next worker knows only what the page says. A full worker pays about 125,000 tokens to start (our measurement), so every fact it has to find again is paid twice. A good page lets it run the next command within minutes.

## For the worker: keep room
You cannot see your own number, so count in the checkpoint. What fills a worker is pictures and printed files, not the brief.
- 30 pictures and 80 commands in all is our budget; set your own from your model's limit. A full 1920x1080 picture is about 2,700 tokens: small sheet first, then crop. Never open one twice.
- `wc -c FILE` before opening. Over 10,000 bytes, use `grep -n WORD FILE | cut -c1-200 | head -10` and `sed -n '40,70p'`.
- Long output to a log, then `tail -5`. Wait with one background wait on the result file; do not poll.
- After each finding, one line in `CHECKPOINT.md`. A cut-off then costs a step, not the job.

## When to say it
- **At 24 pictures or 64 commands, or when the lead says 250,000:** rewrite the checkpoint, then finish only the step in hand.
- **At 30 or 80, or 300,000:** send the lead "replace me" with the checkpoint's path, and stop. If less than one small step is left, finish it first.
- Do not skip a required look to save room. Do part of it, write down which part, hand over the rest.
- Not at the first sign of length: a swap costs a full start. Several workers were replaced while they still had room.

## The page
Rewrite `CHECKPOINT.md` in your job folder; do not add below old text. Aim for 1,000 words. Move history to `CHECKPOINT-HISTORY.md` and say it need not be read.

```text
# CHECKPOINT <job>, <worker number>, <day and time from `date`>. Stands alone.
**The job:** one line, and the owner's own words if there are any.
**State:** one line. What is true now.
## Done, with what was seen       "frame 12320: cheek has colour", not "faces OK"
## Held or not allowed            and who said so, and when
## Frozen                         files a running or filed job still reads
## Next                           three steps as exact commands, with what good looks like for each
## Where things are               full paths; short names defined once
## Running                        what, id or pid, how to stop it. "Nothing of mine is running" if so
## Not proven, guesses, my mistakes   say which is which
## Owed to the lead
## What filled my context         and which of those files the next worker does not need
```

Then run `python3 <this skill's folder>/scripts/check_handover.py CHECKPOINT.md`. It checks the parts and that every full path exists. FIX lines must go; LOOK lines are for you to judge.

Two things that saved the next worker most: the expected result beside each command, and an honest list of mistakes. One page warned "expect 17960 to fail: my mistake", with the line to change; the next worker fixed it in one round.

Stop your own watchers, browsers and test sites, except one the next worker needs until it has its own. Tell the lead in five lines or fewer.

## For the lead: replacing one
1. Read only the checkpoint. If you could not do the next step from it, send it back once while the old worker still has room.
2. Launch the new worker with a short brief: "Take over job N. Read its CHECKPOINT.md first; it is enough. Finish line: ... Skills: ..." and its model. Name the skills; workers rarely find them unasked.
3. **One writer at a time.** The old worker makes no more changes once the new one starts. For a watch or a queue: the new one starts its watchers, sends the old one the ids, the old one stops its own, then the new one tells you it has the job.
4. Tell the workers who send messages to the old one who has the job now.
5. A worker that stopped without a page: start from its last checkpoint and the files it changed (`ls -lt`), and treat what is not written down as not done.
6. Ask what filled it. If two workers in a row name the same thing, change the skill or the brief, not the worker.
