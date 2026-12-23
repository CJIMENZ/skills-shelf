---
name: review-video-without-playback
description: Review a finished video when the reviewer cannot hear audio or watch motion. Measure the file, pull stills at full size and phone width, log what was found, and hand a person a short watch list. Use when asked to review, check or QA a cut, to close a playback gap, or to say whether a video is ready, and this session has no audio or video input. It never ends in acceptance. Skip when a person is doing the watching and only wants a card to fill in.
---

# Review a video you cannot play

An AI reviewer can measure a file and look at stills. It cannot hear the mix or see motion. This skill turns that limit into a useful product: evidence, a log, and a two-minute card for the one person who can close the gap. Bundled tools are in `scripts/` beside this file.

## When to use

- A cut needs a review and no person has played it yet.
- A handoff says "independent review" and the reviewers are all agents.
- Before a cut goes to the owner, so the owner's two minutes go to the right timecodes.

## Steps

1. **Say what you cannot do, first.** Open the result with: this reviewer cannot hear audio and cannot watch continuous motion; nothing here is a listening pass, a viewing pass or an acceptance.
2. **Pin the exact file.** `python3 scripts/verify_file.py FILE --expect HASH` against the hash in the handoff. A different render or a re-export is a different file. If the tool prints `PLACEHOLDER`, the file is an online-only cloud copy: do not open it, find the local master.
3. **Reuse before measuring.** Look for an existing receipt for the same hash (review JSON, QC log, an earlier playback result). Do not re-measure what a matching receipt already holds.
4. **Run the preflight once.** If the project has a preflight tool (identity, full decode, black and frozen stretches, loudness, true peak, quiet passages, start and end of sound), run it on this file. If it has none, say which of these were not checked. Every hold or warning line becomes a line on the card.
5. **Pull stills.** `bash scripts/stills_for_review.sh FILE NEW_FOLDER --every 1` gives timecode-named stills, five frames around every cut, and 390 px copies. Look at the phone-width copies, not only the full-size ones.
6. **Look for what meters miss.** Review-only marks burned into the picture; text too small at phone width (measure its height in pixels); a payoff that depends on a small detail; single-frame jumps at line starts and cuts; captions that arrive before their picture; more words on screen than the time allows.
7. **Compare with the previous version** if one is local: what changed, what did not, whether an earlier defect is gone. Check which version old notes were written about before applying them.
8. **Log every finding** in `review-log.csv`: reviewer, version with hash, evidence type, timecode, defect, smallest fix, pass-or-hold. Evidence types are kept apart: meter, sampled frame, phone simulation. Two verdicts only: "no defect found in what was measured" and "hold for human check".
9. **Write the watch list**: ten lines at most. Hash at the top. "Nobody has listened to or watched this cut yet." Each line: timecode, look or listen, the question, what a pass is.
   **Never recommend release from technical checks.** A recommendation to release also needs, for the same file hash, a recorded unaided cold read of the writing and delivery by a fresh reader (what they predicted, where interest dropped, whether the payoff landed). Without it the verdict stays "hold for human check".
10. **Report**: capability statement, top findings, artifacts, tests actually run, tests not run, assumptions (label any threshold you invented), remaining gaps, one next action with its owner.

## Traps already hit

These are lessons from earlier jobs. None is a fact about the job in front of you. Never report one unless you saw or measured it this time.

- **"Independent review" that was only stills plus meters.** If nobody heard the audio, say so in the first line, or the review is read as a pass.
- **A hard line start a meter cannot judge.** An abrupt jump from room tone to speech is a "hold" for ears, not a "defect" and not a "pass".
- **Single-frame jumps** that no sparse still shows. Sample around cuts and line starts, not only at a fixed interval.
- **A payoff that vanished at phone width.** Measure the detail the story turns on in the phone-size copy.
- **Music under the voice that a phone speaker cannot reproduce.** A level meter alone does not show it; hold it for someone to listen.
- **A review-only plate burned into every frame** of a cut that was then approved. Looking for it is step 6.
- **A synced copy that was an online-only placeholder.** Leave it alone and use the local master.
- **A news story ages.** Re-read the source on the day of delivery.
- **Keep four kinds of evidence apart:** sampled frames, listening, synchronised playback and a real phone.

## What needs the owner's yes

Nothing in this skill: it reads one file and writes into its own folder. These stay with the owner and are never implied by a clean review: accepting the exact cut, any re-render that draws on a launch budget, and any upload or publication, drafts included.

## Related

`prepare-video-for-upload` for what happens after the owner approves a cut. Where a finding repeats across cuts, turn it into a scripted check in the project's preflight.
