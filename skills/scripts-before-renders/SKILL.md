---
name: scripts-before-renders
description: Write video scripts, have blind judges score them, and promote only the best few to test stills, so render time goes to stories that already work on paper. Covers pitches, shot plans, sources, blind copies, three judges a script, checking the judges against the owner's own verdicts, the ranking and what "promote" means. Use for "write six Shorts", "a writers' room", "more scripts", "which of these should we film", "judge the scripts", "score these blind", "what is worth making", and before a new title is given any render time. Skip for shooting or fixing a film, for reviewing a finished cut (review-video-without-playback), and for a title and description (prepare-video-for-upload).
---

# Scripts before renders

A script costs minutes. A film costs hours. So decide on paper which stories are worth filming, and send only those on to video.

`S=<this skill's folder>/scripts`

Stages: **pitch, script, judge, promote, film.** A writer stops after the script. A judge never writes. This skill ends at promote.

## Write
1. Gather checked facts first, each with a source you opened. Do not write from raw trend notes: some lines in ours were wrong.
2. List what exists, so nothing is written twice.
3. Twelve pitches in `PITCHES.md`: one line each, plus the first picture. Keep six, with one line on why each of the others lost.
4. Six scripts, one file each: `scripts/<series>/NN-short-name.md`. A line for each shot: time, picture, caption, sound. 25 to 45 seconds. It must work with the sound off.
5. At the top: series, length, figures and places (existing or new), what could go wrong on screen, what you searched to see if it is already everywhere, and sources. A fact needs two sources opened that day.
6. Change the situation and the ending each episode. The same situation with the same outcome may not earn on YouTube.

## Judge blind
1. A new folder for each round. Put words that give the writer away in `drop.txt`, and names to replace in `swap.tsv`.
   `python3 $S/blind.py <round folder> <script.md>...` It lists every line it removed. Read one copy from top to bottom.
2. **Check the judges first.** Run them on films the owner has already judged. If their order is not his, fix the wording in the brief, then freeze it. Never change it halfway through a round.
3. Three fresh judges for each script, six at a time. Each gets `$S/JUDGE-BRIEF.md`, one file from `blind/`, and one place to write: `sheets/S01-J1.json`. Nothing else: not the key, not another sheet. Fill in its "What has already been made" list first; it ships blank.
4. `python3 $S/tally.py <round folder>`: ranking, spread, lines where judges differ, bad sheets. One idea, payoff and low risk count double.

## Promote
- The top scripts go to a **six-still test**, not to a film. Give the lead the top five with score, weakest moment, new things to build, and the one fix.
- Hold back a high score if its set has never been seen on screen, a fact is in doubt, or it says the same thing as one already promoted.
- Everything else stays on paper with its reason. A rewrite goes in the next round as a new script.
- Read the weakest moment and the "would a stranger stay" votes, not only the total.
- Close scores are a tie. Say so, and choose by cost.

## Traps already hit
| Trap |
|---|
| A loose pattern cut three scripts short; two were judged that way and had to be judged again. `blind.py` now stops above a tenth |
| The first judge brief did not put the owner's own films in his order. Clearer wording did, with the top two tied |
| Judges agreed within about 2 points of 100. They are the same model, so that shows a steady ruler, not a true one |
| All six scripts of one series waited on a set nobody had seen on screen |
| A strong word in a true story did not come from an official source. Use the official words |
| Five of six scripts ended the same way. Do not run them in a row |

## Needs a yes
- **Lead:** promoting to stills, and any render time.
- **The owner:** a voice that costs money, publishing, a story about a private person.
