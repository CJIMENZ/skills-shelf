---
name: blind-judge-swap
description: Pick between two or more versions with blind, lettered, order-swapped judging by fresh judges. Use when the user says "which version is better", "judge these", "blind test", "compare A and B", "pick a winner", or before adopting any output judged by taste.
---

# Blind lettered judging with order swap

## Why
In a published study (Zheng et al., MT-Bench, section 3.3), LLM judges kept the same verdict after the two answers swapped places only 24-65% of the time. Hiding names did not fix this. A win counts only if it holds in both orders.

## Steps
1. Give each candidate a neutral letter (new letters each round). Keep the key (letter to version) outside the judging folder; judges never get it.
2. Write one fixed judging brief, reused unchanged: 3-4 criteria (sample: accuracy to facts, clarity, completeness, tone), a 1-10 score each, "pick one or say tie", one reason per criterion. Give judges the fixed facts; otherwise they score invention.
3. Build one combined file per judge with the candidates already in that judge's order: `J1.md` holds P then Q, `J2.md` holds Q then P. Each judge reads only its own file. A prompt line saying "read P first" enforces nothing. For text candidates, `make_judging.py` beside this file does steps 1 and 3.
4. Dispatch two fresh judges that built nothing (or one judge twice, once per file).
5. Unblind. A version wins only if it wins in both orders; otherwise tie. On a split, add a third judge (below).
6. Adopt the winner. On a tie keep the current version; with none (first round), the user picks.
7. Log round, key, verdicts, orders, result.

## Verdict file format
Each judge writes `judging/verdict-J<n>.md`: four header lines, then one `REASON` line per criterion.
```
JUDGE: J1
READ ORDER: P then Q
SCORES: accuracy P=7 Q=6 | clarity P=8 Q=8
WINNER: P            (a letter or TIE)
REASON accuracy: Q's price is not in the facts.
REASON clarity: both scan easily.
```

## Tie-break
Lean judges tend to pick the candidate they read first (2 of 2 in a recorded run, 31-30 each way). If each judge picks its first-read candidate, run ONE third judge with a fresh order; three judges is the cap. Still split, or a worker cap blocks it: settle with a checkable test or a human and mark the result "not blind".

## Limits
- A combined file fixes reading order, not how a judge weighs it.
- Stills miss motion and sound: a person must watch anything final.
- Small samples are noisy; judges share blind spots. The user's look outranks verdicts.
