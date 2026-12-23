---
name: independent-check
description: Check one finished job once, by someone who did not make it, and end in a verdict the lead can act on - use as is, use after these fixes, or do not use. Picks the three to five claims everything rests on, works each out again from its source, tries once to break it, and gives exact fixes. Use when a brief says "check job N", "double check this", "is this result right", "verify their numbers", "second pair of eyes", "before I install it", "before it goes to the owner", or "check the records", and for any result about to be installed, published, put on a card or built on. Skip for a finished video (review-video-without-playback), a code diff, files against their cloud copy (verify-local-against-cloud), and for asking whether the work should exist (question-then-improve).
---

# Independent check

One check for each result, never a check of a check, and it ends in something the lead can do.

You did not make it. If you helped, say so and hand it back. The report is a claim, not a fact.

## Steps
1. Read the job's `RESULT.md` and the files your brief names. Read its Gaps too: the worst gap is often there already and did not reach the card.
2. **Choose three to five claims that everything else rests on:** numbers, "passes", "matches", "live", "nothing was changed", "he said yes". Write them down before you look for evidence, so you do not choose the easy ones.
3. **Work each out again from its source, not from the report's own files.**

| Claim | Do this |
|---|---|
| A count or a total | Recount from the raw list with your own few lines. Then ask what was left out |
| "Tests pass" | Run them on a fresh copy |
| "It's live" | Open it signed out, at phone width. Write down the address you end on |
| "He said yes" | Find the ledger line: his words, the question they answered, the time |
| "Nothing was changed" | Compare hashes or modified times, before and after |
| A web fact | Open the cited page. A search result is not opening it |
| A label or judgement | Look at a sample yourself, and include the ones marked "sure" |

4. **Try once to break it,** with an input the maker did not try. For instructions, follow them exactly on the example they give.
5. If it asks the owner something, check the question: can both options be done, is the best case against it on the card, and has he already answered?
6. Write `CHECK.md` in your own folder.

```text
# Check of job N, "<title>"                                <time from `date`>
**VERDICT: USE AS IS | USE AFTER THESE FIXES | DO NOT USE.** One sentence why.
## Fixes, in order        exact old words, exact new words, which file. Who makes each
## Claims                 confirmed | wrong (right value) | could not check (why)
## Break attempt          what you tried, what happened
## Could not check
## Next for the lead      exact commands, where there are any
```

Report in five lines, verdict first.

## What makes a verdict usable
- "Confirmed, but misleading" is a result. A right sum can still support the wrong question.
- Fix the words for them: write the corrected card, row or line in full.
- Separate your judgement from what you measured.
- Small faults that change nothing go in one line at the end, or nowhere.
- Stop when the verdict is settled. Do not do the whole job again.

## What checks have found so far
| Found |
|---|
| The sums held but the question was false: both options could be done at once. The card also hid the best case against the pick |
| An example in a how-to card passed its own test with a wrong number in it |
| Two items marked "sure" were wrong. Opening all eleven took minutes |
| 37 of 40 web facts held; three were wrong or too loose, all in one file. The check wrote a clean page for people to use instead |
| A page called live showed visitors a login screen |

## Traps
- Running the maker's tool inside the maker's folder can overwrite its output. Copy the tool and its input to your own folder first.
- If the check turns up something private, name the file or row number, never what it says.
- The world moves: a claim can be stale and not wrong. Give the time of both readings.
- If the owner answered the card while you were checking, leave the card alone and tell the lead.

## Needs a yes
You write only in your own folder. You change nothing in the job, on a dashboard or on a live site. The lead makes the fixes, or sends them to the maker. A person has to watch a film: a check never accepts one.
