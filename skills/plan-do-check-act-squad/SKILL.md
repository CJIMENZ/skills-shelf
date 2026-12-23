---
name: plan-do-check-act-squad
description: Run one piece of work as a squad lead with a few helpers - you plan and split it, helpers build in separate places, a different helper checks, and you join the passing parts into one thing the lead can open. Use when a brief says "you are the squad lead", "plan, do, check, act", "with helpers", "you may launch workers", "manager of its builders", "split this between a few agents", or gives one job with several separate parts and one combined result. Skip for a whole new enterprise with many streams (build-enterprise), for writing a single worker's brief (brief-temporary-worker), for a task one worker can finish in one sitting, and for swapping one worker for another (hand-over-a-worker).
---

# A squad: plan, do, check, act

A squad is worth it when the parts are separate and the joining is real work. If the parts touch the same files, or one worker could finish in an hour, do it alone: each helper costs a full start, and you read every report.

You are the lead: you plan, split, join and report. You do not disappear into one part.

## Plan (about 15 minutes, written down)
1. **Look at the newest thing first.** Read the last jobs' `RESULT.md` and open the thing itself. List everything the owner asked for and mark each: done, half, not done.
2. Choose at most **five** parts: the ones he or a first-time visitor would notice. Write why the others wait.
3. Give each part its own place: own folder, own branch, or own zone. Write which files each helper may touch. No two lists overlap.
4. Write the **shared contract** once: sizes, names, limits, look, and the checker everyone must pass. Make one small working example first. One of our jobs made the kit and an example before launching five builders, and every part passed.
5. Put the plan and the split in `CHECKPOINT.md`.

## Do
- One `TEAM-BRIEF.md` for the shared rules, and a short `<part>/BRIEF.md` for each helper. Every brief has: one job, one folder, what to read (three files at most), a `Skills:` line, a finish line with a check that can fail, and "do not launch other workers".
- At most four at once, or the number in your brief. Send independent ones together. Give each `model` as your brief says.
- Helper type: a narrow type for files and scripts, one for looking and scoring, one for the web, and the full catch-all only when a helper needs skills, a browser or connectors (`claude-worker-types` shows how to write them). A narrow type may not be able to load skills: give it the path of the SKILL.md to read.
- Heavy steps (renders, encodes, builds, headless browsers) go through one shared limit, two or three at a time. Your helpers share one machine with everyone.
- Write each helper's id, folder and start time in `LAUNCHES.md`. If you are replaced, that list is how the next lead finds them.
- While they work, build the joining step. Do not redo a helper's part.

## Check (somebody who did not build it)
1. A fresh helper gets the contract, the part and a clean copy. Not the builder's report, and not your opinion.
2. It runs the checker, opens the thing at 1440 and 390 wide, and uses it as a beginner from start to finish. It lists faults; it does not fix them.
3. A fault goes back to its builder once, with the exact line. If it fails again, leave the part out and say so.
4. A builder's "done" is a claim. Its numbers may be from before its last rebuild: run the checker again on the final files.

## Act
1. Join only the parts that passed: one branch, one folder or one patch.
2. **Test the joined thing.** Parts that each pass can still fail together, or slow each other down.
3. Put it where the lead can open it: a page on 127.0.0.1, one folder, one `APPLY.md` or `PUBLISH-READY.md`. One result to say yes to, not five.
4. `RESULT.md`: a table of parts (what, who built it, passed or left out), what the checker found, gaps, how to open it, the undo, at most one question.
5. Stop the helpers, test sites and watchers you started. Report under 150 words: the parts, what the checker found, where to open it.

## Traps already hit
| Trap |
|---|
| All 17 zones passed alone, but the joined house fell to 51 frames a second at phone width, under the target of 60 |
| Four website fixes merged cleanly and passed 132 tests, but nobody had built or clicked them together |
| Helpers' own numbers were from before the last rebuild |
| One checker expected the wrong name for every folder. Tell helpers about a known false alarm in the brief |
| Six reporters used 159,000 to 181,000 tokens each for about three minutes of work. Fewer helpers with bigger parts should cost less (not measured) |

## Needs a yes
- A yes given to you does not pass to helpers. Each brief states its own limits: nothing published, pushed, sent, spent or deleted, and no secrets opened.
- **Lead above you:** more helpers than your brief allows, a second shift, anything put into a live folder.
- **The owner:** publishing, spending, deleting. You prepare one card (`put-a-card-to-the-owner`); you never answer it.
